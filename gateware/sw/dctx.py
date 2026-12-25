#!/usr/bin/python3
"""dctx.py - drive the DroneChirp-TXR gateware from Linux on the Brain-1.

    python3 dctx.py info                       # everything at a glance
    python3 dctx.py start                      # reset the transceivers, restart both patterns
    python3 dctx.py pattern load sim/pattern_A.txt -p 0    # load and switch at a pattern boundary
    python3 dctx.py pattern share on           # lane 1 plays pattern 0 too
    python3 dctx.py txen on --pod              # TX_EN high, and the pod's own output enable
    python3 dctx.py rxsel gnss                 # S7 high (LNAs on), then S9 high (RX muxes to the samplers), RX reset
    python3 dctx.py rxsel loopback             # S9 low (RX muxes to the loopback taps), RX reset, checkers re-acquire
    python3 dctx.py gnss on --pod              # S7 alone: +2V8_GNSS (the LNAs' LDO) on; --pod reads the rail back
    python3 dctx.py loopback -t 10             # clear, wait 10 s, report each lane's errors
    python3 dctx.py pps -n 5                   # the next five PPS tags, with the pattern's phase
    python3 dctx.py eyescan -l 0 -o eye0.csv   # the receiver's eye on lane 0's loopback
    python3 dctx.py band A A                   # the pod's channel A on row A, 10-350 MHz (I2C only)
    python3 dctx.py band both D                # rows A 10-350, B 200-1100, C 900-1875, D 200-1875 MHz (rev B)
    python3 dctx.py pod                        # the pod's telemetry: rails, currents, +2V8_GNSS, power, temperatures
    python3 dctx.py pod heaters on             # the heaters (pod setpoint 65 first; off again: pod heaters off)
    python3 dctx.py pod atten both 0           # the attenuators, 0-31.75 dB in 0.25 dB steps (A, B or both)
    python3 dctx.py info --pod                 # the FPGA's status and the pod's

Runs on the stock Opal Kelly image (Python 3.5, numpy), so no f-strings. It
talks to the register file through /dev/mem at 0x43C0_0000. The register map
is in gateware/README.md; the constants below are the executable version.

The access layer, the DRP routines and the eye scan come from the bench
design's sw/board/gtp.py (Quantum-FPGA/Brain-1_Jason), with this design's
register offsets.
"""
from __future__ import print_function

import argparse
import glob
import os
import struct
import sys
import time

try:
    import mmap
except ImportError:            # some images have neither mmap nor ctypes: use memio
    mmap = None
try:
    import numpy as np
except ImportError:
    np = None

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dctx_pattern as dp      # noqa: E402
import podi2c                  # noqa: E402

BASE = 0x43C00000
SPAN = 0x1000
EXPECTED_ID = 0x44435458       # "DCTX"
P2C_HZ = 117187500.0           # the pod's P2C_CLK and REFCLK
WORD_HZ = 187500000.0          # transmit word clock at 3.75 Gb/s / 20

# ---- global registers
ID, INFO, CTRL, STATUS, IO_CTRL, ALERT_COUNT = 0x000, 0x004, 0x008, 0x00C, 0x010, 0x014
# IO_CTRL's bits (rtl/dctx_top.v). Every writer changes only its own bits (io_ctrl_update, a read-modify-write), so
# `txen` and eye_search.py keep the RX mode and the LNAs, and `rxsel` and `gnss` keep TX_EN.  The S lines named here
# are RC3's (netlist rc3_9; RC2.1 had TX_EN on S0, RX_SEL on S2, GNSS_EN on S3: docs/INTERFACES.md section 1).
IO_TX_EN = 1 << 0              # S4 TX_EN request (0 after configuration)
IO_TX_FORCE = 1 << 1           # drive TX_EN without the TX-ready interlock
IO_ALERT_CLR = 1 << 8          # W1: clear the ALERT_N flag (reads back 0)
IO_RX_SEL = 1 << 16            # S9 S_RX_SEL: 1 = the pod's RX muxes on the GNSS samplers, 0 = loopback (after config.)
IO_GNSS_EN = 1 << 17           # S7 S_GNSS_EN: 1 = +2V8_GNSS on (the LNAs' LP5907, U901), 0 = off (after configuration)
IO_PULSES = IO_ALERT_CLR       # write-1 bits: never written back by a read-modify-write
# S_GNSS_EN high to the LNAs' gain settled: the LP5907's turn-on, 80 us typical and 150 us at most (lp5907.pdf, tON),
# then the BGA524N6's 8 us (bga524n6.pdf, tS); 2 ms leaves room for the rail's filter capacitors.
GNSS_EN_SETTLE_S = 0.002
FREQ_TX0, FREQ_TX1, FREQ_RX0, FREQ_RX1, FREQ_P2C, FREQ_GATE, FCLK_HZ = \
    0x018, 0x01C, 0x020, 0x024, 0x028, 0x02C, 0x030
PAT_CTRL, PAT_STAT, PAT_INFO, PAT_ADDR, PAT_DATA = 0x040, 0x044, 0x048, 0x04C, 0x050
# version 2 (round seven): TRIG OUT on S12, REF_MON on S8 (RC2.1: S5, S4; rtl/refmon_trig.v)
TRIG_CTRL, FREQ_REFMON = 0x034, 0x038
TRIG_SOURCES = {"level": 0, "start": 1, "pps": 2, "eyescan": 3}
REFMON_HZ = 125e6              # the drone's LBE-1421 (2026-12-01); a lab reference may be 10 MHz: refmon_nominal()
REFMON_NOMINALS = (125e6, 10e6)

# ---- per lane, at 0x100 (lane 0) and 0x200 (lane 1)
LANE_BASE = (0x100, 0x200)
GT_CTRL, GT_STAT, DRP_CMD, DRP_STAT = 0x00, 0x04, 0x08, 0x0C
LB_CTRL, LB_STAT, LB_ERR, LB_WORDS_LO, LB_WORDS_HI, LB_ERRWORDS, LB_EVENTS = \
    0x10, 0x14, 0x18, 0x1C, 0x20, 0x24, 0x28
RX_LIVE, PRBSERR_WORDS, TX_STAT, TX_COUNT = 0x2C, 0x30, 0x34, 0x38

# ---- PPS, at 0x300
PPS_CTRL, PPS_STAT, PPS_SEQ, PPS_TAG_LO, PPS_TAG_HI, PPS_DELTA = 0x300, 0x304, 0x308, 0x30C, 0x310, 0x314
PPS_NOW_LO, PPS_NOW_HI, PPS_TX0, PPS_TX0_COUNT, PPS_TX1, PPS_TX1_COUNT = \
    0x318, 0x31C, 0x320, 0x324, 0x328, 0x32C
PPS_REFMON, PPS_REFMON_TOTAL = 0x330, 0x334     # REF_MON edges between the last two PPS edges; its running count
# words between the PPS edge and the transmit-side capture, from tb/tb_pps_tagger.v
PPS_CAPTURE_WORDS = 8

LB_STATES = ["idle", "hold", "capture", "search", "align", "verify", "locked", "?"]

GT_FIELDS = {
    "loopback": (0, 3), "txprbssel": (3, 3), "rxprbssel": (6, 3),
    "txprbsforceerr": (9, 1), "rxprbscntreset": (10, 1),
    "txpolarity": (11, 1), "rxpolarity": (12, 1),
    "rxpmareset": (13, 1), "eyescanreset": (14, 1),
    "txdiffctrl": (16, 4), "txpostcursor": (20, 5), "txprecursor": (25, 5),
}
# The pod (rev B RC2 on) swaps each lane's P and N, TX at its DC blocks and RX at its mux's common pins, so the lanes run
# as coupled pairs with no crossing (2026-11-26; docs/INTERFACES.md).  The GTP inverts both back: GT_CTRL_RESET in
# rtl/dctx_top.v sets these bits, and `start` sets them again for a bitstream built before that.
POD_POLARITY = {"txpolarity": 1, "rxpolarity": 1}
TXDIFF_MV = [253, 316, 377, 439, 499, 561, 621, 682, 743, 799, 857, 909, 959, 1002, 1043, 1074]
LOOPBACK = {"off": 0, "pcs": 1, "pma": 2, "far-pma": 4, "far-pcs": 6}

# GTPE2_CHANNEL DRP addresses (UG482 appendix D)
DRP_ES_QUAL_MASK = 0x031
DRP_ES_SDATA_MASK = 0x036
DRP_ES_PRESCALE_VERT = 0x03B
DRP_ES_HORZ = 0x03C
DRP_ES_CONTROL = 0x03D
DRP_ES_ERROR_COUNT = 0x151
DRP_ES_SAMPLE_COUNT = 0x152
DRP_ES_STATUS = 0x153

# ---- Zynq PS registers read (only read) by the preflight checks
SLCR = 0xF8000000
SLCR_IO_PLL_CTRL = 0x108
SLCR_FPGA0_CLK_CTRL = 0x170
SLCR_FPGA0_THR_CNT = 0x178     # bit 0: Linux's clock gate for FCLK0 (1 = stopped)
SLCR_LVL_SHFTR_EN = 0x900
PS_CLK_HZ = 50e6               # the Brain-1's PS oscillator (Opal Kelly's PS settings)


# --------------------------------------------------------------------- safety before the first access
def _devmem_read(addr):
    """One 32-bit read of a PS register through /dev/mem (read-only map)."""
    if mmap is None:
        return None
    page = addr & ~0xFFF
    fd = os.open("/dev/mem", os.O_RDONLY | os.O_SYNC)
    try:
        mm = mmap.mmap(fd, 0x1000, mmap.MAP_SHARED, mmap.PROT_READ, offset=page)
        try:
            return struct.unpack("<I", mm[addr - page:addr - page + 4])[0]
        finally:
            mm.close()
    finally:
        os.close(fd)


def _first(patterns):
    for p in patterns:
        hits = glob.glob(p)
        if hits:
            return hits[0]
    return None


def preflight(verbose=False):
    """Make sure an access to the fabric cannot hang the processor: the PL is
    configured, the PS-PL level shifters are on, and FCLK0 (the register
    file's clock) is running. The bench design's lesson: an AXI access to a
    fabric slave whose clock Linux has gated hangs the whole board.
    Returns a list of notes; raises SystemExit when an access would be unsafe."""
    notes = []
    devcfg = _first(["/sys/devices/soc0/amba/f8007000.devcfg", "/sys/devices/soc0/*/f8007000.devcfg",
                     "/sys/devices/*/f8007000.devcfg", "/sys/devices/platform/*/f8007000.devcfg"])
    # 1. PL configured?
    done = None
    if devcfg and os.path.exists(os.path.join(devcfg, "prog_done")):
        done = open(os.path.join(devcfg, "prog_done")).read().strip() == "1"
    elif os.path.exists("/sys/class/fpga_manager/fpga0/state"):
        done = open("/sys/class/fpga_manager/fpga0/state").read().strip() == "operating"
    if done is False:
        raise SystemExit("the FPGA is not configured: cat dctx_3g75.bit > /dev/xdevcfg first")
    notes.append("PL configured: %s" % ("yes" if done else "unknown (no devcfg status in sysfs)"))
    # 2. FCLK0 enabled, through the Xilinx devcfg driver when it is there
    fclk = None
    if devcfg:
        fdir = os.path.join(devcfg, "fclk", "fclk0")
        if not os.path.isdir(fdir) and os.path.exists(os.path.join(devcfg, "fclk_export")):
            try:
                open(os.path.join(devcfg, "fclk_export"), "w").write("fclk0")
            except IOError:
                pass
        if os.path.isdir(fdir):
            en = open(os.path.join(fdir, "enable")).read().strip()
            if en != "1":
                open(os.path.join(fdir, "enable"), "w").write("1")
                notes.append("FCLK0 was disabled: enabled it through %s" % fdir)
            rate = None
            for f in ("set_rate", "round_rate"):
                if os.path.exists(os.path.join(fdir, f)):
                    try:
                        rate = int(open(os.path.join(fdir, f)).read().strip().split()[0])
                        break
                    except (IOError, ValueError, IndexError):
                        pass
            fclk = True
            notes.append("FCLK0 enabled (sysfs)%s" % ((", %.3f MHz" % (rate / 1e6)) if rate else ""))
    # 3. the PS registers (read only)
    try:
        lvl = _devmem_read(SLCR + SLCR_LVL_SHFTR_EN)
        gate = _devmem_read(SLCR + SLCR_FPGA0_THR_CNT)
        ctl = _devmem_read(SLCR + SLCR_FPGA0_CLK_CTRL)
        pll = _devmem_read(SLCR + SLCR_IO_PLL_CTRL)
    except (OSError, IOError):
        lvl = gate = ctl = pll = None
    if lvl is not None:
        if lvl & 0xF != 0xF:
            raise SystemExit("PS-PL level shifters are off (LVL_SHFTR_EN = 0x%x): a fabric access "
                             "would hang. Load the bitstream through /dev/xdevcfg, which turns them on" % lvl)
        if gate & 1 and not fclk:
            raise SystemExit("FCLK0 is stopped (SLCR FPGA0_THR_CNT bit 0 set: Linux has gated it) and "
                             "there is no devcfg fclk interface to enable it. An access would hang. "
                             "Enable fclk0 (clk_prepare_enable from a driver, or the image's fclk sysfs) first")
        div0 = (ctl >> 8) & 0x3F
        div1 = (ctl >> 20) & 0x3F
        src = (ctl >> 4) & 3
        if src < 2 and div0 and div1:
            f = PS_CLK_HZ * ((pll >> 12) & 0x7F) / (div0 * div1)
            notes.append("FCLK0 from the IO PLL: %.3f MHz (SLCR)" % (f / 1e6))
    if verbose:
        for n in notes:
            print("preflight     : " + n)
    return notes


# --------------------------------------------------------------------- register access
class Regs(object):
    """32-bit register access: maps /dev/mem itself, or uses the memio helper
    when Python has no mmap, or a pynq.MMIO(BASE, SPAN) passed as mmio."""

    def __init__(self, base=BASE, span=SPAN, mmio=None):
        self.mmio = mmio
        if mmio is None and mmap is None:
            import subprocess
            helper = os.path.join(HERE, "memio")
            self.proc = subprocess.Popen([helper, hex(base), hex(span)], stdin=subprocess.PIPE,
                                         stdout=subprocess.PIPE, universal_newlines=True, bufsize=1)
            self.mmio = self
        elif mmio is None:
            self.fd = os.open("/dev/mem", os.O_RDWR | os.O_SYNC)
            self.mm = mmap.mmap(self.fd, span, mmap.MAP_SHARED,
                                mmap.PROT_READ | mmap.PROT_WRITE, offset=base)
            if np is not None:
                self.w = np.frombuffer(self.mm, dtype=np.uint32)
            else:
                self.w = memoryview(self.mm).cast("I")

    def read(self, off):            # memio pipe
        self.proc.stdin.write("r %x\n" % off)
        return int(self.proc.stdout.readline(), 16)

    def write(self, off, val):
        self.proc.stdin.write("w %x %x\n" % (off, val))
        self.proc.stdout.readline()

    def rd(self, off):
        if self.mmio is not None:
            return int(self.mmio.read(off))
        return int(self.w[off >> 2])

    def wr(self, off, val):
        if self.mmio is not None:
            self.mmio.write(off, int(val & 0xFFFFFFFF))
        else:
            self.w[off >> 2] = np.uint32(val & 0xFFFFFFFF) if np is not None else (val & 0xFFFFFFFF)

    def check_id(self):
        got = self.rd(ID)
        if got != EXPECTED_ID:
            raise SystemExit("ID register reads 0x%08x, expected 0x%08x (DCTX): is the "
                             "dctx bitstream loaded?" % (got, EXPECTED_ID))

    def freq(self, off):
        return self.rd(off) * float(self.rd(FCLK_HZ)) / self.rd(FREQ_GATE)


class Lane(object):
    def __init__(self, regs, n):
        self.r, self.n, self.b = regs, n, LANE_BASE[n]

    def rd(self, off):
        return self.r.rd(self.b + off)

    def wr(self, off, val):
        self.r.wr(self.b + off, val)

    def gt(self, **fields):
        v = self.rd(GT_CTRL)
        for name, val in fields.items():
            lsb, width = GT_FIELDS[name]
            mask = ((1 << width) - 1) << lsb
            v = (v & ~mask) | ((int(val) << lsb) & mask)
        self.wr(GT_CTRL, v)

    def gt_get(self, name):
        lsb, width = GT_FIELDS[name]
        return (self.rd(GT_CTRL) >> lsb) & ((1 << width) - 1)

    def status(self):
        s = self.rd(GT_STAT)
        return {"tx_fsm_done": s & 1, "rx_fsm_done": (s >> 1) & 1,
                "txresetdone": (s >> 2) & 1, "rxresetdone": (s >> 3) & 1,
                "rxbufstatus": (s >> 4) & 7, "txbufstatus": (s >> 7) & 3}

    # ---- DRP
    def _drp_wait(self):
        for _ in range(2000):
            s = self.rd(DRP_STAT)
            if not s & 0x80000000:
                if s & 0x40000000:
                    raise IOError("lane %d: DRP timeout (GT in reset?)" % self.n)
                return s & 0xFFFF
        raise IOError("lane %d: DRP bridge stuck busy" % self.n)

    def drp_read(self, addr):
        self.wr(DRP_CMD, (addr & 0x1FF) << 16)
        return self._drp_wait()

    def drp_write(self, addr, val):
        self.wr(DRP_CMD, 0x80000000 | ((addr & 0x1FF) << 16) | (val & 0xFFFF))
        self._drp_wait()

    # ---- loopback checker
    def lb_relock(self):
        self.wr(LB_CTRL, (self.rd(LB_CTRL) & 1) | 0x10)

    def lb_clear(self):
        self.wr(LB_CTRL, (self.rd(LB_CTRL) & 1) | 0x20)

    def lb_enable(self, on):
        self.wr(LB_CTRL, 1 if on else 0)

    def lb(self):
        s = self.rd(LB_STAT)
        ev = self.rd(LB_EVENTS)
        align = (s >> 16) & 0x1FFF
        return {"state": LB_STATES[s & 7], "locked": (s >> 3) & 1, "inverted": (s >> 4) & 1,
                "unlocked_since_clear": (s >> 5) & 1, "rx_ready": (s >> 6) & 1,
                "matches": (s >> 8) & 0xFF, "align": align, "rotation": align % 20, "word": align // 20,
                "err_bits": self.rd(LB_ERR), "err_words": self.rd(LB_ERRWORDS),
                "words": self.rd(LB_WORDS_LO) | (self.rd(LB_WORDS_HI) << 32),
                "losses": ev & 0xFFFF, "attempts": ev >> 16}

    def wait_lock(self, timeout=0.2):
        t0 = time.time()
        while time.time() - t0 < timeout:
            if self.rd(LB_STAT) & 0x8:
                return True
            time.sleep(0.001)
        return False

    def tx_stat(self):
        s = self.rd(TX_STAT)
        return {"word": s & 0x1FF, "bank": (s >> 10) & 1, "pattern": (s >> 11) & 1,
                "setting": (s >> 12) & 7, "pending": (s >> 15) & 1, "count": self.rd(TX_COUNT)}


def open_design(args=None):
    if not (args is not None and getattr(args, "no_preflight", False)):
        preflight(verbose=args is not None and getattr(args, "verbose", False))
    regs = Regs()
    regs.check_id()
    return regs, [Lane(regs, 0), Lane(regs, 1)]


# --------------------------------------------------------------------- helpers
def ber_limit(errors, bits):
    """Point estimate, or the 95 % upper bound when no error was seen."""
    if bits <= 0:
        return None, "no bits checked"
    if errors == 0:
        return 3.0 / bits, "< %.1e (95%% confidence, zero errors)" % (3.0 / bits)
    return errors / float(bits), "= %.2e" % (errors / float(bits))


def soft_reset(regs, lanes, timeout=3.0):
    """Pulse the wizard's TX and RX soft resets and wait for its FSMs."""
    regs.wr(CTRL, 3)
    time.sleep(0.01)
    regs.wr(CTRL, 2)
    time.sleep(0.05)
    regs.wr(CTRL, 0)
    t0 = time.time()
    while time.time() - t0 < timeout:
        if all(l.status()["tx_fsm_done"] and l.status()["rx_fsm_done"] for l in lanes):
            return True
        time.sleep(0.01)
    return False


def pat_setting(regs):
    v = regs.rd(PAT_CTRL)
    return {"bank0": v & 1, "bank1": (v >> 1) & 1, "shared": (v >> 2) & 1}


def wait_setting(regs, timeout=0.1):
    """Wait until both lanes play the requested setting (it is applied at the
    next pattern boundary, 1.6 us at most after lane 0 latches it)."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        if not regs.rd(PAT_STAT) & 0x100:
            return True
        time.sleep(0.001)
    return False


def set_pattern_ctrl(regs, bank0, bank1, shared):
    regs.wr(PAT_CTRL, (bank0 & 1) | ((bank1 & 1) << 1) | ((shared & 1) << 2))
    return wait_setting(regs)


def load_pattern(regs, pattern, bits, switch=True):
    """Write a 6000-bit pattern into the bank that is not playing and, if
    switch, play it from the next pattern boundary. Returns the new bank."""
    words = dp.pack(bits)
    if not wait_setting(regs):
        raise IOError("a pattern switch is still pending")
    s = pat_setting(regs)
    cur = s["bank%d" % pattern]
    new = 1 - cur
    regs.wr(PAT_ADDR, (pattern << 10) | (new << 9))
    for v in words:
        regs.wr(PAT_DATA, v)
    if switch:
        s["bank%d" % pattern] = new
        if not set_pattern_ctrl(regs, s["bank0"], s["bank1"], s["shared"]):
            raise IOError("the switch to bank %d was not applied within 100 ms" % new)
    return new


def io_ctrl_update(regs, mask, value):
    """Set the IO_CTRL bits in `mask` to those of `value` and keep every other bit as it reads back (the write-1 pulse
    bits read 0 and are never sent again). Returns IO_CTRL as read back after the write."""
    regs.wr(IO_CTRL, (regs.rd(IO_CTRL) & ~(mask | IO_PULSES)) | (value & mask))
    return regs.rd(IO_CTRL)


def fpga_tx_en(regs, on, force=False):
    """TX_EN's request (IO_CTRL[0]) and its interlock override ([1]); the RX mode and the LNAs ([16], [17]) are kept."""
    io_ctrl_update(regs, IO_TX_EN | IO_TX_FORCE, (IO_TX_EN if on else 0) | (IO_TX_FORCE if force else 0))


def rx_soft_reset(regs, lanes, timeout=3.0):
    """Pulse the wizard's RX soft reset (CTRL[1]) alone, on both lanes, and wait for its RX FSMs. The transmit side is
    left alone: with TX and RX both on PLL0 the wizard's RX FSM does not reset the PLL, and it has no MMCM to reset
    (the RX buffer is on), so TX_EN, the patterns and the transmit word phase stay as they are."""
    c = regs.rd(CTRL) & ~3
    regs.wr(CTRL, c | 2)
    time.sleep(0.01)
    regs.wr(CTRL, c)
    t0 = time.time()
    while time.time() - t0 < timeout:
        if all(l.status()["rx_fsm_done"] for l in lanes):
            return True
        time.sleep(0.01)
    return False


def io_check(io, mask, value, what):
    """Stop if IO_CTRL did not take a setting: a bitstream built before S_RX_SEL and S_GNSS_EN were driven reads [16]
    and [17] as 0."""
    if (io ^ value) & mask:
        raise SystemExit("%s: IO_CTRL reads back 0x%08x, the setting did not take. Is this the bitstream of 2026-11-22 "
                         "or older, from before S_RX_SEL and S_GNSS_EN were driven? (gateware/README.md section 4)"
                         % (what, io))


def rx_select(regs, lanes, gnss, gnss_en=True):
    """docs/gnss_timing/GATEWARE.md 1.1, step 2, and its reverse.
    To the samplers (gnss): S_GNSS_EN high first (unless gnss_en is False, or it is already high) and GNSS_EN_SETTLE_S
    for +2V8_GNSS and the LNAs, then S_RX_SEL high. To the loopback: S_RX_SEL low; S_GNSS_EN is left as it is.
    Then an RX soft reset of both lanes, since the source behind the muxes changed: the CDR relocks and the receive
    word boundary is new. Back on the loopback, both checkers search again and are cleared.
    Returns (the RX FSMs finished, IO_CTRL as read back)."""
    if gnss and gnss_en and not regs.rd(IO_CTRL) & IO_GNSS_EN:
        io_check(io_ctrl_update(regs, IO_GNSS_EN, IO_GNSS_EN), IO_GNSS_EN, IO_GNSS_EN, "S_GNSS_EN high")
        time.sleep(GNSS_EN_SETTLE_S)
    want = IO_RX_SEL if gnss else 0
    io = io_ctrl_update(regs, IO_RX_SEL, want)
    io_check(io, IO_RX_SEL, want, "S_RX_SEL %s" % ("high" if gnss else "low"))
    ok = rx_soft_reset(regs, lanes)
    if not gnss:
        for l in lanes:
            l.lb_relock()
        time.sleep(0.05)
        for l in lanes:
            l.lb_clear()
    return ok, regs.rd(IO_CTRL)


def io_state_text(io):
    """S_RX_SEL (S9) and S_GNSS_EN (S7) as IO_CTRL says they are driven."""
    return ("RX muxes (S9) : %s;  GNSS LNAs (S7): %s"
            % ("GNSS samplers (the loopback checkers see sampler bits and do not lock)" if io & IO_RX_SEL
               else "loopback", "on" if io & IO_GNSS_EN else "off"))


# --------------------------------------------------------------------- commands
def cmd_info(regs, lanes, args):
    info = regs.rd(INFO)
    st = regs.rd(STATUS)
    print("design        : dctx v%d, %.3f Gb/s, %s, PPS fine timing %s"
          % (info >> 24, (info & 0xFFFF) / 1000.0,
             "TX buffer bypassed" if info & (1 << 20) else "TX buffer on",
             "8x ISERDES (1.07 ns)" if info & (1 << 23) else "off (8.5 ns)"))
    print("GTP PLL0      : %s%s;  TX MMCMs locked: lane 0 %d, lane 1 %d"
          % ("LOCKED" if st & 1 else "not locked", ", REFCLK LOST" if st & 2 else "",
             (st >> 8) & 1, (st >> 9) & 1))
    p2c = regs.freq(FREQ_P2C)
    print("P2C_CLK       : %s, %.4f MHz [expect 117.1875]"
          % ("MMCM locked" if st & 4 else "MMCM NOT LOCKED (no P2C_CLK?)", p2c / 1e6))
    for n in range(2):
        tx = regs.freq((FREQ_TX0, FREQ_TX1)[n])
        rx = regs.freq((FREQ_RX0, FREQ_RX1)[n])
        print("lane %d clocks : TXUSRCLK %.4f MHz, RXUSRCLK (recovered) %.4f MHz  [expect 187.5000]"
              % (n, tx / 1e6, rx / 1e6))
    if p2c > 1e6:
        tx0 = regs.freq(FREQ_TX0)
        print("clock check   : TXUSRCLK / P2C_CLK = %.6f [expect 1.600000]; FCLK0 is %.4f MHz if "
              "P2C_CLK is 117.1875" % (tx0 / p2c, regs.rd(FCLK_HZ) / 1e6 * P2C_HZ / p2c))
    for l in lanes:
        s = l.status()
        print("lane %d GT     : tx_fsm_done=%d rx_fsm_done=%d txresetdone=%d rxresetdone=%d "
              "rxbufstatus=%d  loopback=%d txpol=%d rxpol=%d swing %d mVppd"
              % (l.n, s["tx_fsm_done"], s["rx_fsm_done"], s["txresetdone"], s["rxresetdone"],
                 s["rxbufstatus"], l.gt_get("loopback"), l.gt_get("txpolarity"),
                 l.gt_get("rxpolarity"), TXDIFF_MV[l.gt_get("txdiffctrl")]))
        w = l.rd(RX_LIVE)
        print("lane %d rx word: %s (first bit on the wire at the left)%s"
              % (l.n, "".join("1" if (w >> i) & 1 else "0" for i in range(20)),
                 "  all zeros: flip-flop muted (TX_EN or the pod's enable off)?" if w == 0 else ""))
    io = regs.rd(IO_CTRL)
    print("TX_EN (S4)    : pin %s; requested %s%s; TX ready %s"
          % ("HIGH" if st & 0x10 else "low", "on" if io & 1 else "off",
             " (interlock overridden)" if io & 2 else "", "yes" if st & 8 else "NO"))
    print(io_state_text(io))
    print("ALERT_N (S2)  : %s; seen low since cleared: %s; falling edges %d;  S11 = %d"
          % ("high" if st & 0x20 else "LOW (pod wants attention)", "YES" if st & 0x40 else "no",
             regs.rd(ALERT_COUNT) & 0xFFFF, (st >> 7) & 1))
    cmd_pattern_status(regs, lanes, args)
    cmd_loopback_status(regs, lanes)
    pst = regs.rd(PPS_STAT)
    print("PPS (S6)      : line %d, %d edges since clear, last interval %s"
          % (pst & 1, regs.rd(PPS_SEQ), fmt_interval(regs.rd(PPS_DELTA))))
    if info >> 24 >= 2:
        print(fmt_refmon(regs.freq(FREQ_REFMON), regs.rd(PPS_REFMON), bool(st & (1 << 10)), regs.rd(PPS_SEQ) > 1))
        tc = regs.rd(TRIG_CTRL)
        name = [k for k, v in TRIG_SOURCES.items() if v == tc & 7]
        print("TRIG OUT (S12): %s%s, %d words wide" % (name[0] if name else tc & 7, ", inverted" if tc & 0x20 else "",
                                                       max(1, tc >> 16)))
    if getattr(args, "pod", False):
        try:
            cmd_pod(regs, lanes, args)
        except (IOError, OSError) as e:
            print("pod           : not reachable over I2C (%s)" % e)


def fmt_interval(d):
    if d == 0:
        return "-"
    s = d / 8.0 / P2C_HZ
    return "%.9f s (%+.1f ns from 1 s)" % (s, (s - 1.0) * 1e9)


def refmon_nominal(hz):
    """The reference REF_MON should be: whichever of REFMON_NOMINALS is nearest the measured rate."""
    return min(REFMON_NOMINALS, key=lambda n: abs(hz - n))


def fmt_refmon(hz_fclk, pps_count, present, have_pps):
    """REF_MON (S8): Hz against FCLK0, and against the GPSDO PPS in ppb (+-100 ppb a second: one count)."""
    if not present:
        return "REF_MON (S8)  : absent (no edges in the last gate; a pod before round seven has none)"
    nom = refmon_nominal(pps_count if have_pps and pps_count else hz_fclk)
    ppb = (pps_count - nom) / nom * 1e9 if have_pps and pps_count else None
    return "REF_MON (S8)  : %.4f MHz against FCLK0%s" % (
        hz_fclk / 1e6, (", %d edges between PPS edges: %+.0f ppb" % (pps_count, ppb)) if ppb is not None else
        ", no PPS to gate it")


def cmd_trig(regs, lanes, args):
    v = TRIG_SOURCES[args.source] | (0x10 if args.level else 0) | (0x20 if args.invert else 0) | (args.width << 16)
    regs.wr(TRIG_CTRL, v)
    print("TRIG OUT (S12): %s%s, %d words (5.33 ns each)"
          % (args.source, " inverted" if args.invert else "", args.width))


def cmd_pattern_status(regs, lanes, args=None):
    s = pat_setting(regs)
    ps = regs.rd(PAT_STAT)
    print("patterns      : requested pattern 0 bank %d, pattern 1 bank %d, lane 1 %s%s"
          % (s["bank0"], s["bank1"], "SHARES pattern 0" if s["shared"] else "plays pattern 1",
             "  (switch pending)" if ps & 0x100 else ""))
    for l in lanes:
        t = l.tx_stat()
        print("lane %d TX     : playing pattern %d bank %d, word %3d now, %d words sent"
              % (l.n, t["pattern"], t["bank"], t["word"], t["count"]))


def cmd_loopback_status(regs, lanes, quiet_header=False):
    for l in lanes:
        c = l.lb()
        bits = c["words"] * 20
        _, text = ber_limit(c["err_bits"], bits)
        print("lane %d loop   : %-7s%s align %4d (word %3d, rotation %2d), %d match%s; "
              "%.3e bits, %d errors in %d words, BER %s; losses %d, attempts %d%s"
              % (l.n, c["state"], " INVERTED" if c["inverted"] else "", c["align"], c["word"],
                 c["rotation"], c["matches"], "" if c["matches"] == 1 else "es", bits, c["err_bits"],
                 c["err_words"], text, c["losses"], c["attempts"],
                 "  (not locked throughout)" if c["unlocked_since_clear"] else ""))


def set_pod_polarity(lanes):
    """The pod's lane polarity (POD_POLARITY) on every lane."""
    for l in lanes:
        l.gt(**POD_POLARITY)


def cmd_start(regs, lanes, args):
    set_pod_polarity(lanes)
    ok = soft_reset(regs, lanes)
    print("soft reset    : %s" % ("transceivers ready" if ok else "TIMEOUT waiting for the reset FSMs"))
    regs.wr(PAT_CTRL, regs.rd(PAT_CTRL) | 0x100)        # restart both lanes at word 0
    time.sleep(0.01)
    for l in lanes:
        l.lb_relock()
    time.sleep(0.05)
    for l in lanes:
        l.lb_clear()
    cmd_info(regs, lanes, args)
    return 0 if ok else 1


def cmd_reset(regs, lanes, args):
    ok = soft_reset(regs, lanes)
    print("soft reset: %s" % ("done" if ok else "TIMEOUT"))
    return 0 if ok else 1


def cmd_pattern(regs, lanes, args):
    if args.action == "status":
        cmd_pattern_status(regs, lanes)
        return 0
    if args.action == "share":
        s = pat_setting(regs)
        on = args.arg == "on"
        ok = set_pattern_ctrl(regs, s["bank0"], s["bank1"], 1 if on else 0)
        print("lane 1 %s from the next pattern boundary%s"
              % ("plays pattern 0" if on else "plays pattern 1", "" if ok else " (NOT APPLIED)"))
        return 0 if ok else 1
    if args.action == "load":
        bits = dp.read_pattern(args.arg)
    elif args.action == "prbs":
        bits = dp.prbs15_bits(0x7FFF if args.pattern == 0 else 0x1234)
    else:
        raise SystemExit("pattern load FILE | prbs | share on|off | status")
    r = dp.window_report(bits)
    t0 = time.time()
    bank = load_pattern(regs, args.pattern, bits, switch=not args.no_switch)
    print("pattern %d: %d bits (%d ones) written to bank %d in %.2f s%s"
          % (args.pattern, len(bits), bits.count("1"), bank, time.time() - t0,
             "" if args.no_switch else "; playing from the next pattern boundary"))
    for line in pattern_notes(r):
        print("  note: " + line)
    return 0


# The bench design verified this transceiver configuration with PRBS-31 (tcl/gtp_core.tcl), whose runs reach 31
# bits; DS187 Table 93 gives the receiver's run length (CID) as 512 UI at most.
BENCH_RUN_BITS = 31


def pattern_notes(r):
    """What dctx_pattern.window_report() means for the loopback checker and the receiver."""
    out = []
    n = r["rotations"]
    if r["period"] < n:
        out.append("the pattern repeats every %d bits: %d of the %d rotations share their 60-bit window, so the "
                   "loopback alignment is ambiguous by %d; error counting is not affected"
                   % (r["period"], r["repeated_windows"], n, r["period"]))
    elif r["repeated_windows"]:
        out.append("%d of the %d rotations have a 60-bit window that also occurs elsewhere: a capture there can "
                   "match the wrong place first, fail VERIFY and be taken again, so a lock can take a few attempts "
                   "(LB_EVENTS); once locked, the alignment and the error count are right"
                   % (r["repeated_windows"], n))
    if r["antiperiod"] is not None:
        out.append("the pattern is its own inverse shifted by %d bits: an inverted loopback shows as a shifted "
                   "alignment instead of INVERTED" % r["antiperiod"])
    elif r["inverse_windows"]:
        out.append("%d rotations' inverted windows occur in the pattern: through an inverted loopback those "
                   "captures match wrongly first and are taken again" % r["inverse_windows"])
    if r["longest_run"] > BENCH_RUN_BITS:
        out.append("longest run %d bits, %d transitions in %d bits (the bench verified the receiver with PRBS-31, "
                   "runs up to %d): the CDR sees few edges, as with a low-band pattern. Acquire and run the eye "
                   "search on a PRBS or a high-band pattern; the loopback count on this one is advisory until the "
                   "gateware can hold the CDR (gateware/README.md section 9, item 10)"
                   % (r["longest_run"], r["transitions"], n, BENCH_RUN_BITS))
    return out


def cmd_txen(regs, lanes, args):
    on = args.state == "on"
    fpga_tx_en(regs, on, args.force)
    time.sleep(0.01)
    st = regs.rd(STATUS)
    print("TX_EN request %s: pin %s%s" % ("on" if on else "off", "HIGH" if st & 0x10 else "low",
                                         "" if (st & 0x10) or not on else
                                         " (held low by the interlock: transceivers not ready)"))
    if args.pod:
        import podi2c
        pod = podi2c.Pod(bus=args.bus, addr=args.addr)
        pod.check_id()
        pod.set_output_enable(on)
        time.sleep(0.01)
        print("pod output enable %s; pod status: %s" % ("on" if on else "off", pod.status_text()))
    return 0


# The pMCU reads its INA3221s every 250 ms (INTERFACES.md 3.6): wait two cycles before reading the new +2V8_GNSS.
POD_TELEMETRY_WAIT_S = 0.6


def print_gnss_rail(args):
    """+2V8_GNSS from the pod's telemetry over I2C (GNSS_MV, GNSS_MA; U411's third channel)."""
    pod = podi2c.Pod(bus=args.bus, addr=args.addr)
    pod.check_id()
    time.sleep(POD_TELEMETRY_WAIT_S)
    mv, ma = podi2c.na(pod.read("GNSS_MV")), podi2c.na(pod.read("GNSS_MA"))
    pod.close()
    print("+2V8_GNSS     : %s  [expect 0 V, 0 mA off; 2.7-2.9 V, 37-40 mA with the eight LNAs on]"
          % ("no reading" if mv is None else "%d mV, %s" % (mv, "no current reading" if ma is None else "%d mA" % ma)))


def cmd_park(regs, lanes, args):
    """Parked (docs/BRINGUP.md): TX_EN low, S_RX_SEL low (loopback), S_GNSS_EN low (the LNAs off) on the FPGA's side;
    CONTROL[0] and [1] clear and both attenuators at 31.75 dB on the pMCU's.  Then HEAT_STATE[7] must read 1."""
    fpga_tx_en(regs, False)
    io_ctrl_update(regs, IO_RX_SEL | IO_GNSS_EN, 0)
    pod = podi2c.Pod(bus=args.bus, addr=args.addr)
    pod.check_id()
    parked = pod.park()
    pod.close()
    print("parked        : %s (TX_EN, RX_SEL, GNSS_EN low; CONTROL[0], [1] clear; ATTEN 127, 127)"
          % ("yes" if parked else "NO: HEAT_STATE[7] still reads 0"))
    return 0 if parked else 1


def cmd_rxsel(regs, lanes, args):
    """S9 (S_RX_SEL): the pod's four RX muxes (U711 and its tap switch U712 on lane 0, U811 and U812 on lane 1) on the
    loopback taps or on the GNSS samplers, in GATEWARE.md 1.1's order (rx_select). TX_EN is kept."""
    if args.mode is None:
        print(io_state_text(regs.rd(IO_CTRL)))
        return 0
    gnss = args.mode == "gnss"
    ok, io = rx_select(regs, lanes, gnss, gnss_en=not args.no_gnss_en)
    print(io_state_text(io))
    print("RX soft reset : %s" % ("both receivers ready" if ok else "TIMEOUT waiting for the RX reset FSMs"))
    if gnss:
        print("note          : the TX side is untouched; the receive word boundary is new, so take a new fold "
              "(GATEWARE.md 1.1, step 3)")
    else:
        cmd_loopback_status(regs, lanes)
    return 0 if ok else 1


def cmd_gnss(regs, lanes, args):
    """S7 (S_GNSS_EN) alone: +2V8_GNSS, the LP5907 (U901) that powers the eight LNAs, on or off. The RX muxes and TX_EN
    are kept. `rxsel gnss` turns it on by itself."""
    if args.state is not None:
        want = IO_GNSS_EN if args.state == "on" else 0
        io_check(io_ctrl_update(regs, IO_GNSS_EN, want), IO_GNSS_EN, want, "S_GNSS_EN %s" % args.state)
        time.sleep(GNSS_EN_SETTLE_S)
    io = regs.rd(IO_CTRL)
    print(io_state_text(io))
    if io & IO_RX_SEL and not io & IO_GNSS_EN:
        print("note          : samplers selected with the LNAs off: each sampler sees only its injection "
              "(FRONTEND.md I3, I7)")
    if args.pod:
        print_gnss_rail(args)
    return 0


def cmd_pod(regs, lanes, args):
    """Everything the pMCU reports (INTERFACES.md 3.2 and 3.6), from one snapshot of its registers over I2C: every
    rail's voltage and current, +2V8_GNSS, the input power, the temperatures, the 85 C cut-off's state (TMP117_EEPROM), the
    heaters and their state, the detectors, the PLL, the bands, and STATUS, FAULTS and ALERT_LATCH decoded; then the
    sensors' block (SENS_FAULTS, SENS_INFO, SENS_ALARM, Vtune, DET_REF, DET_CLK, U514, U515).  Needs no FPGA design.  With
    an action first: heaters on|off, setpoint C (outputs off), atten A|B|both dB, autostart on|off [C] (stored in the CAL
    block), identify (RC3: the LOCK LED flashes 10 s), fire-watchdog (bring-up 3.9: the pMCU resets 500 ms later), park-pod (the pMCU's half of parked:
    CONTROL[0] and [1] clear, both attenuators at 31.75 dB; `dctx.py park` does the FPGA's half as well)."""
    pod = podi2c.Pod(bus=args.bus, addr=args.addr)
    pod.check_id()
    act, arg, arg2 = (getattr(args, k, None) for k in ("action", "arg", "arg2"))   # (callers that only read)
    if act == "heaters":
        if arg not in ("on", "off"):
            raise SystemExit("pod heaters on|off")
        pod.set_heaters(arg == "on")
    elif act == "setpoint":
        pod.set_setpoint(float(arg))
    elif act == "atten":
        ch = {"a": "A", "b": "B", "both": "AB"}.get((arg or "").lower())
        if ch is None or arg2 is None:
            raise SystemExit("pod atten A|B|both dB (0 to 31.75 in steps of 0.25)")
        pod.set_atten(ch, float(arg2))
    elif act == "autostart":
        if arg not in ("on", "off"):
            raise SystemExit("pod autostart on|off [set point C]")
        pod.set_autostart(arg == "on", float(arg2) if arg2 else None)
    elif act == "identify":
        pod.identify()
    elif act == "fire-watchdog":
        pod.fire_watchdog()
        print("pMCU: watchdog test sent; it resets in about 0.5 s and returns with RESET_CAUSE 4")
        pod.close()
        return 0
    elif act == "park-pod":
        pod.park()
    for line in podi2c.format_telemetry(pod.telemetry()) + podi2c.format_sens(pod.sensors()):
        print(line)
    pod.close()
    return 0


def cmd_band(regs, lanes, args):
    """The pod's band select over I2C (INTERFACES.md 3.1 and 3.6, BAND at 0x5A, BAND_DRIVEN at 0x5C): show it, or
    move a channel. Needs no FPGA design: the pMCU mutes the channel, switches and unmutes it by itself."""
    if args.channel is not None and args.band is None:
        raise SystemExit("band A|B|both A|B|C|D (rows; or no arguments to show the bands)")
    pod = podi2c.Pod(bus=args.bus, addr=args.addr)
    pod.check_id()
    chans = ()
    if args.band is not None:
        chans = podi2c.CHANNELS if args.channel.lower() == "both" else (args.channel.upper(),)
        pod.set_band(chans, args.band)
    asked, driven = pod.band(), pod.band_driven()
    st = pod.read("STATUS")
    for ch in podi2c.CHANNELS:
        print("channel %s     : row %s, %s%s"
              % (ch, driven[ch], podi2c.BAND_RANGE[driven[ch]],
                 "" if driven[ch] == asked[ch] else "  (BAND asks for %s: not applied yet)" % asked[ch]))
    print("pod outputs   : %s" % ("enabled (STATUS bit 4)" if st & (1 << 4) else "not enabled (STATUS bit 4 low)"))
    if chans:
        print("loopback      : the changed lane%s was muted for about 100 us and re-acquires; clear before counting "
              "(dctx.py loopback --relock --clear)" % ("s" if len(chans) > 1 else ""))
        if podi2c.band_name(args.band) == "A":         # row A reaches down to 10 MHz
            print("note          : the band does not change what the receiver sees, the pattern does; a pattern "
                  "with content down to 10 MHz has long runs (gateware/README.md section 9, item 10)")
    pod.close()
    return 0


def cmd_loopback(regs, lanes, args):
    sel = lanes if args.lane is None else [lanes[args.lane]]
    if args.relock:
        for l in sel:
            l.lb_relock()
        for l in sel:
            print("lane %d: %s" % (l.n, "locked" if l.wait_lock(0.5) else "NOT LOCKED after 0.5 s"))
    if args.clear or args.seconds:
        for l in sel:
            l.lb_clear()
    if args.seconds:
        time.sleep(args.seconds)
    cmd_loopback_status(regs, sel)
    return 0 if all(l.lb()["locked"] for l in sel) else 1


def pps_read(regs):
    """A coherent set of PPS registers: re-read until the sequence number is
    the same before and after."""
    for _ in range(10):
        seq = regs.rd(PPS_SEQ)
        v = {"seq": seq, "tag": regs.rd(PPS_TAG_LO) | (regs.rd(PPS_TAG_HI) << 32),
             "delta": regs.rd(PPS_DELTA)}
        for n in range(2):
            a = regs.rd((PPS_TX0, PPS_TX1)[n])
            v["tx%d" % n] = {"word": a & 0x1FF, "bank": (a >> 12) & 1, "pattern": (a >> 13) & 1,
                             "n": a >> 28, "count": regs.rd((PPS_TX0_COUNT, PPS_TX1_COUNT)[n])}
        if regs.rd(PPS_SEQ) == seq:
            return v
    raise IOError("PPS registers kept changing")


def cmd_pps(regs, lanes, args):
    if args.falling is not None:
        regs.wr(PPS_CTRL, 1 if args.falling else 0)
    if args.clear:
        regs.wr(PPS_CTRL, (regs.rd(PPS_CTRL) & 1) | 0x100)
    last = pps_read(regs)
    print("PPS: %d edges so far; waiting for %d more (Ctrl-C to stop)" % (last["seq"], args.count))
    got = 0
    t0 = time.time()
    while got < args.count:
        time.sleep(0.05)
        v = pps_read(regs)
        if v["seq"] == last["seq"]:
            if time.time() - t0 > 3.0:
                print("no PPS edge for 3 s (PPS_STAT = 0x%x)" % regs.rd(PPS_STAT))
                return 1
            continue
        t0 = time.time()
        if v["seq"] != last["seq"] + 1:
            print("  (missed %d edges between reads)" % (v["seq"] - last["seq"] - 1))
        cyc, eighth = v["tag"] >> 3, v["tag"] & 7
        # where the edge is in a pattern period, measured in the P2C_CLK frame:
        # 32 bits per cycle, 4 bits per eighth (a pattern period is 187.5 cycles)
        frame_ui = (32 * (cyc % 375) + 4 * eighth) % dp.BITS
        line = "edge %d: %d.%d cycles (%.6f s), interval %s; P2C frame phase %4d UI" % (
            v["seq"], cyc, eighth, v["tag"] / 8.0 / P2C_HZ, fmt_interval(v["delta"]), frame_ui)
        for n in range(2):
            c = v["tx%d" % n]
            at_edge = (c["word"] - PPS_CAPTURE_WORDS) % dp.WORDS
            dcount = (c["count"] - last["tx%d" % n]["count"]) & 0xFFFFFFFF
            line += "; lane %d word %3d (~%3d at the edge, bit ~%4d)%s" % (
                n, c["word"], at_edge, at_edge * dp.WORD_BITS,
                (", %d words since the last edge" % dcount) if v["seq"] == last["seq"] + 1 else "")
        print(line)
        last = v
        got += 1
    return 0


def cmd_tx(regs, lanes, args):
    for l in (lanes if args.lane is None else [lanes[args.lane]]):
        f = {}
        if args.diff is not None:
            f["txdiffctrl"] = args.diff
        if args.post is not None:
            f["txpostcursor"] = args.post
        if args.pre is not None:
            f["txprecursor"] = args.pre
        if args.txpol is not None:
            f["txpolarity"] = args.txpol
        if args.rxpol is not None:
            f["rxpolarity"] = args.rxpol
        if f:
            l.gt(**f)
        print("lane %d TX: swing %d mVppd (txdiffctrl %d), txpostcursor %d, txprecursor %d, "
              "txpolarity %d, rxpolarity %d"
              % (l.n, TXDIFF_MV[l.gt_get("txdiffctrl")], l.gt_get("txdiffctrl"), l.gt_get("txpostcursor"),
                 l.gt_get("txprecursor"), l.gt_get("txpolarity"), l.gt_get("rxpolarity")))


def cmd_loopmode(regs, lanes, args):
    for l in lanes:
        l.gt(loopback=LOOPBACK[args.mode])
    time.sleep(0.05)
    ok = soft_reset(regs, lanes)
    print("GTP loopback %s, reset %s" % (args.mode, "done" if ok else "TIMEOUT"))
    return 0 if ok else 1


# --------------------------------------------------------------------- eye scan (from gtp.py)
def pma_reset(lane, timeout=2.0):
    lane.gt(rxpmareset=1)
    time.sleep(0.01)
    lane.gt(rxpmareset=0)
    t0 = time.time()
    while time.time() - t0 < timeout:
        if lane.status()["rxresetdone"]:
            time.sleep(0.05)
            return True
        time.sleep(0.01)
    return False


def es_setup(lane):
    ctl = lane.drp_read(DRP_ES_CONTROL)
    if (ctl & 0x300) != 0x300:
        lane.drp_write(DRP_ES_CONTROL, (ctl | 0x300) & ~0x3F)
        if not pma_reset(lane):
            raise IOError("lane %d: RX did not come back after PMA reset" % lane.n)
    else:
        lane.drp_write(DRP_ES_CONTROL, ctl & ~0x3F)
    for i, w in enumerate((0xFFFF, 0x000F, 0xFF00, 0xFFFF, 0xFFFF)):   # {40'1, 20'0, 20'1}
        lane.drp_write(DRP_ES_SDATA_MASK + i, w)
    for i in range(5):
        lane.drp_write(DRP_ES_QUAL_MASK + i, 0xFFFF)
    return lane.drp_read(DRP_ES_CONTROL) & ~0x3F


def es_point(lane, ctl, h, v, prescale, timeout):
    vcode = (abs(v) & 0x7F) | (0x80 if v < 0 else 0)
    lane.drp_write(DRP_ES_PRESCALE_VERT, (prescale << 11) | vcode)
    lane.drp_write(DRP_ES_HORZ, (h & 0x7FF) | (0x800 if h < 0 else 0))
    lane.drp_write(DRP_ES_CONTROL, ctl | 1)
    t0 = time.time()
    while True:
        st = lane.drp_read(DRP_ES_STATUS)
        if (st & 0xF) == 0x5:
            break
        if time.time() - t0 > timeout:
            lane.drp_write(DRP_ES_CONTROL, ctl)
            return None
    err = lane.drp_read(DRP_ES_ERROR_COUNT)
    samp = lane.drp_read(DRP_ES_SAMPLE_COUNT)
    lane.drp_write(DRP_ES_CONTROL, ctl)
    return err, samp


def cmd_eyescan(regs, lanes, args):
    """Statistical eye of one lane's receiver, on whatever the pod returns
    (that lane's own pattern, retimed): UG482 RX margin analysis over the DRP.
    One UI is 64 horizontal steps at 3.75 Gb/s (output divider 1)."""
    lane = lanes[args.lane]
    rate = 3.75e9
    ctl = es_setup(lane)
    hs = list(range(-32, 33, args.hstep))
    vmax = 127 - 127 % args.vstep
    vs = list(range(-vmax, vmax + 1, args.vstep))
    bits_per_sample = 20 * (1 << (1 + args.prescale))
    max_bits = 65535 * bits_per_sample
    timeout = 5 * max_bits / rate + 0.5
    print("eye scan lane %d: %d x %d points, up to %.2e bits per point, about %.0f s"
          % (lane.n, len(hs), len(vs), max_bits, len(hs) * len(vs) * (max_bits / rate + 0.0015)),
          file=sys.stderr)
    out = open(args.out, "w") if args.out else sys.stdout
    out.write("# dctx eye scan (loopback through the pod's flip-flop)\n")
    out.write("# lane=%d line_rate_bps=%d rxout_div=1 prescale=%d bits_per_sample=%d ui_taps=64 gt=gtp\n"
              % (lane.n, rate, args.prescale, bits_per_sample))
    out.write("# txdiffctrl=%d txpostcursor=%d txprecursor=%d\n"
              % (lane.gt_get("txdiffctrl"), lane.gt_get("txpostcursor"), lane.gt_get("txprecursor")))
    out.write("h_taps,v_code,errors,samples,ber\n")
    failed = 0
    t0 = time.time()
    for i, h in enumerate(hs):
        for v in vs:
            r = es_point(lane, ctl, h, v, args.prescale, timeout)
            if r is None or r[1] == 0:
                failed += 1
                out.write("%d,%d,,,\n" % (h, v))
                continue
            out.write("%d,%d,%d,%d,%.4e\n" % (h, v, r[0], r[1], r[0] / float(r[1] * bits_per_sample)))
        print("\r  column %d/%d  %.0f s" % (i + 1, len(hs), time.time() - t0), end="", file=sys.stderr)
        sys.stderr.flush()
    print("", file=sys.stderr)
    lane.drp_write(DRP_ES_HORZ, 0)
    lane.drp_write(DRP_ES_PRESCALE_VERT, 0)
    if args.out:
        out.close()
    return 0 if failed == 0 else 1


def cmd_drp(regs, lanes, args):
    l = lanes[args.lane]
    addr = int(args.addr, 0)
    if args.value is not None:
        l.drp_write(addr, int(args.value, 0))
    print("lane %d DRP[0x%03x] = 0x%04x" % (l.n, addr, l.drp_read(addr)))


def cmd_rd(regs, lanes, args):
    print("0x%08x" % regs.rd(int(args.offset, 0)))


def cmd_wr(regs, lanes, args):
    regs.wr(int(args.offset, 0), int(args.value, 0))


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--no-preflight", action="store_true",
                    help="skip the checks that FCLK0 runs and the PL is configured")
    ap.add_argument("-v", "--verbose", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    sub.required = True
    p = sub.add_parser("info", help="the FPGA's status; --pod adds the pod's telemetry over I2C")
    p.add_argument("--pod", action="store_true")
    p.add_argument("--bus", type=int, default=1)
    p.add_argument("--addr", type=lambda x: int(x, 0), default=0x31)
    p.set_defaults(fn=cmd_info)
    p = sub.add_parser("pod", help="the pod's telemetry: rails, currents, power, temperatures, heaters, status; "
                                   "or heaters on|off, setpoint C, atten A|B|both dB, autostart on|off [C], identify, fire-watchdog, "
                                   "park-pod (I2C only, no FPGA needed)")
    p.add_argument("action", nargs="?", choices=["heaters", "setpoint", "atten", "autostart", "identify", "fire-watchdog",
                                                 "park-pod"])
    p.add_argument("arg", nargs="?")
    p.add_argument("arg2", nargs="?")
    p.add_argument("--bus", type=int, default=1)
    p.add_argument("--addr", type=lambda x: int(x, 0), default=0x31)
    p.set_defaults(fn=cmd_pod, fabric=False)
    sub.add_parser("start").set_defaults(fn=cmd_start)
    sub.add_parser("reset").set_defaults(fn=cmd_reset)

    p = sub.add_parser("pattern", help="load FILE | prbs | share on|off | status")
    p.add_argument("action", choices=["load", "prbs", "share", "status"])
    p.add_argument("arg", nargs="?", help="pattern file (load) or on/off (share)")
    p.add_argument("-p", "--pattern", type=int, default=0, choices=[0, 1],
                   help="0: lane 0's (and lane 1's when shared), 1: lane 1's")
    p.add_argument("--no-switch", action="store_true", help="write the idle bank but keep playing")
    p.set_defaults(fn=cmd_pattern)

    p = sub.add_parser("txen", help="TX_EN on|off")
    p.add_argument("state", choices=["on", "off"])
    p.add_argument("--force", action="store_true", help="drive TX_EN even if the transceivers are not ready")
    p.add_argument("--pod", action="store_true", help="also set the pod's own output enable over I2C")
    p.add_argument("--bus", type=int, default=1)
    p.add_argument("--addr", type=lambda x: int(x, 0), default=0x31)
    p.set_defaults(fn=cmd_txen)

    p = sub.add_parser("park", help="the parked state: TX_EN, RX_SEL, GNSS_EN low; the pod's outputs and heaters off, "
                                    "attenuators at maximum")
    p.add_argument("--bus", type=int, default=1)
    p.add_argument("--addr", type=lambda x: int(x, 0), default=0x31)
    p.set_defaults(fn=cmd_park)
    p = sub.add_parser("rxsel", help="S9 (RX_SEL): the pod's RX muxes on the loopback taps or the GNSS samplers "
                                     "(no argument: show S9 and S7)")
    p.add_argument("mode", nargs="?", choices=["loopback", "gnss"])
    p.add_argument("--no-gnss-en", action="store_true",
                   help="gnss: leave S7 (GNSS_EN, the LNAs) as it is instead of turning it on first")
    p.set_defaults(fn=cmd_rxsel)

    p = sub.add_parser("gnss", help="S7 (GNSS_EN): +2V8_GNSS, the GNSS LNAs' supply, on|off "
                                    "(no argument: show S9 and S7)")
    p.add_argument("state", nargs="?", choices=["on", "off"])
    p.add_argument("--pod", action="store_true", help="then read +2V8_GNSS from the pod's telemetry over I2C")
    p.add_argument("--bus", type=int, default=1)
    p.add_argument("--addr", type=lambda x: int(x, 0), default=0x31)
    p.set_defaults(fn=cmd_gnss)

    p = sub.add_parser("band", help="the pod's band select: [A|B|both A|B|C|D] (rows; I2C only, no FPGA needed)")
    p.add_argument("channel", nargs="?", choices=["A", "B", "both", "a", "b"])
    p.add_argument("band", nargs="?", type=podi2c.band_name, metavar="{A,B,C,D}",
                   help="the row: " + ", ".join("%s %s" % kv for kv in sorted(podi2c.BAND_RANGE.items())))
    p.add_argument("--bus", type=int, default=1)
    p.add_argument("--addr", type=lambda x: int(x, 0), default=0x31)
    p.set_defaults(fn=cmd_band, fabric=False)

    p = sub.add_parser("loopback", help="the loopback checkers")
    p.add_argument("-l", "--lane", type=int, choices=[0, 1])
    p.add_argument("-t", "--seconds", type=float, default=0.0, help="clear, wait, report")
    p.add_argument("--clear", action="store_true")
    p.add_argument("--relock", action="store_true")
    p.set_defaults(fn=cmd_loopback)

    p = sub.add_parser("pps", help="PPS time tags")
    p.add_argument("-n", "--count", type=int, default=5)
    p.add_argument("--falling", type=int, choices=[0, 1])
    p.add_argument("--clear", action="store_true")
    p.set_defaults(fn=cmd_pps)

    p = sub.add_parser("tx", help="per-lane TX swing, emphasis, polarity")
    p.add_argument("-l", "--lane", type=int, choices=[0, 1])
    p.add_argument("--diff", type=int, help="TXDIFFCTRL 0-15 (253-1074 mVppd)")
    p.add_argument("--post", type=int, help="TXPOSTCURSOR 0-31")
    p.add_argument("--pre", type=int, help="TXPRECURSOR 0-31")
    p.add_argument("--txpol", type=int, choices=[0, 1])
    p.add_argument("--rxpol", type=int, choices=[0, 1])
    p.set_defaults(fn=cmd_tx)

    p = sub.add_parser("gtloop", help="the GTP's internal loopback modes (resets the transceivers)")
    p.add_argument("mode", choices=sorted(LOOPBACK))
    p.set_defaults(fn=cmd_loopmode)

    p = sub.add_parser("eyescan")
    p.add_argument("-l", "--lane", type=int, default=0, choices=[0, 1])
    p.add_argument("-o", "--out")
    p.add_argument("--prescale", type=int, default=4)
    p.add_argument("--hstep", type=int, default=2, help="1/64 UI steps")
    p.add_argument("--vstep", type=int, default=6)
    p.set_defaults(fn=cmd_eyescan)

    p = sub.add_parser("drp")
    p.add_argument("-l", "--lane", type=int, default=0, choices=[0, 1])
    p.add_argument("addr")
    p.add_argument("value", nargs="?")
    p.set_defaults(fn=cmd_drp)
    p = sub.add_parser("trig", help="TRIG OUT on S12: level | start (lane 0's pattern start) | pps | eyescan")
    p.add_argument("source", choices=list(TRIG_SOURCES))
    p.add_argument("--level", type=int, default=0)
    p.add_argument("--invert", action="store_true")
    p.add_argument("--width", type=int, default=32, help="pulse width in transmit words (5.33 ns)")
    p.set_defaults(fn=cmd_trig)
    p = sub.add_parser("rd")
    p.add_argument("offset")
    p.set_defaults(fn=cmd_rd)
    p = sub.add_parser("wr")
    p.add_argument("offset")
    p.add_argument("value")
    p.set_defaults(fn=cmd_wr)

    args = ap.parse_args()
    if getattr(args, "fabric", True):
        regs, lanes = open_design(args)
    else:                              # the pod's I2C only: no access to the fabric, no preflight
        regs, lanes = None, None
    sys.exit(args.fn(regs, lanes, args) or 0)


if __name__ == "__main__":
    main()
