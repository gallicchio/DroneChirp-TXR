#!/usr/bin/python3
"""dctx.py - drive the DroneChirp-TXR gateware from Linux on the Brain-1.

    python3 dctx.py info                       # everything at a glance
    python3 dctx.py start                      # reset the transceivers, restart both patterns, put them in their place
    python3 dctx.py place                      # the last part of `start` alone: measure, turn, check (--show: measure only)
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
    python3 dctx.py watch --log watch.log      # stays: does what `start` does whenever a clock was lost, and logs it

Runs on the stock Opal Kelly image (Python 3.5, numpy), so no f-strings. It
talks to the register file through /dev/mem at 0x43C0_0000. The register map
is in gateware/README.md; the constants below are the executable version.

The access layer, the DRP routines and the eye scan come from the bench
design's sw/board/gtp.py (Quantum-FPGA/Brain-1_Jason), with this design's
register offsets.
"""
from __future__ import print_function

import argparse
import datetime
import glob
import json
import os
import signal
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
try:
    import fcntl
except ImportError:            # then nothing keeps two of these programs apart (OnlyOne)
    fcntl = None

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
# the pattern memories after a clock that was lost (rtl/mem_gate.v): shut until a transmitter reset and this program's word that it has
# compared the copies
ST_REF_AWAY = 1 << 1           # STATUS: the transceivers' PLL misses its reference now
ST_P2C = 1 << 2                # P2C_CLK's MMCM is locked
ST_LOST_REF = 1 << 11          # the reference went away while the memories were in use; they are shut
ST_LOST_NO_RESET = 1 << 12     # ... and the transmitters have not been reset since
ST_LOST_TX = 1 << 13           # a transmit clock lost its lock while they were in use; alone: the reference did not go away
ST_LOST = ST_LOST_REF | ST_LOST_TX
ST_MUTE = 1 << 14              # one of the two was lost, and CTRL_LET_OUT has not followed: TX_EN is held low
CTRL_LET_OUT = 1 << 9          # CTRL, W1 (reads 0): forget ST_MUTE; while a clock's mark stands it does nothing
CTRL_COMPARED = 1 << 8         # CTRL, W1 (reads 0): forget ST_LOST; without that reset it does nothing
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
TRIG_SOURCES = {"level": 0, "start": 1, "pps": 2, "eyescan": 3, "frame": 4}
# version 3: where each lane's pattern starts (rtl/start_meter.v; README section 5)
PLACE, BUILD, METER, METER_FRAMES, METER_T, METER_CH = 0x054, 0x058, 0x060, 0x064, 0x068, 0x070
PLACE_OK = 1 << 31             # PLACE: the turns hold; the gateware clears it at any reset or restart of a transmitter
PAT_RESTART = 1 << 8           # PAT_CTRL: both patterns from word 0, now
PAT_RESTART_FRAME = 1 << 9     # ... or at the PPS tagger's next frame
FRAME_BITS = 12000             # that frame: two patterns, 375 cycles of P2C_CLK
STEP_BITS = 4                  # the places are this far apart
SKIP_SENT, SKIP_REF = 3, 12    # PAT_ADDR[15:12]: copies that a write leaves alone (bit n: copy n)
FRAME_SAMPLES = 400            # nominal FCLK0 samples in it
METER_PPM = 150                # further off their ratio, FCLK0 or P2C_CLK is not the right clock, and the meter can err by 3.2 ps a ppm
METER_SLIPS = 64               # FCLK0 samples slipped in one measurement: error about 2 ns / 64
METER_SLIPS_MIN = 16           # accepted when the time is over: 0.13 ns, half a bit
PLACES_FILE = os.environ.get("DCTX_PLACES", os.path.join(HERE, "dctx_places.json"))
LOCK_FILE = os.environ.get("DCTX_LOCK", "/tmp/dctx.lock")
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
    switch, play it from the next pattern boundary. Returns the new bank.
    What the lanes send is turned as PLACE says (place_patterns); what the
    checkers compare with is not. With the places unknown nothing is turned."""
    words = dp.pack(bits)
    turns = known_turns(regs)
    if not wait_setting(regs):
        raise IOError("a pattern switch is still pending")
    s = pat_setting(regs)
    cur = s["bank%d" % pattern]
    new = 1 - cur
    if turns is None:
        write_copies(regs, pattern, new, 0, words)
    else:
        write_copies(regs, pattern, new, SKIP_SENT, words)
        for n in ((0, 1) if pattern == 0 else (1,)):
            write_copies(regs, pattern, new, 15 & ~(1 << n), dp.pack(dp.turn(bits, turns[n])))
        if known_turns(regs) != turns:
            raise IOError("a transmitter was reset meanwhile: `dctx.py start`, then load the pattern again")
    if switch:
        s["bank%d" % pattern] = new
        if not set_pattern_ctrl(regs, s["bank0"], s["bank1"], s["shared"]):
            raise IOError("the switch to bank %d was not applied within 100 ms" % new)
    return new


def write_copies(regs, pattern, bank, skip, words):
    regs.wr(PAT_ADDR, (skip << 12) | (pattern << 10) | (bank << 9))
    for v in words:
        regs.wr(PAT_DATA, v)
    if skip:
        regs.wr(PAT_ADDR, 0)                # a write by hand goes to every copy, as ever


def read_copy(regs, copy, pattern, bank):
    """One copy as the FPGA holds it: 0, 1 what lane 0, 1 sends; 2, 3 what lane 0's, 1's checker compares with."""
    regs.wr(PAT_ADDR, (copy << 16) | (15 << 12) | (pattern << 10) | (bank << 9))
    words = [regs.rd(PAT_DATA) & 0xFFFFF for _ in range(dp.WORDS)]
    regs.wr(PAT_ADDR, 0)
    return dp.unpack(words)


# --------------------------------------------------------------------- where the patterns start
class PlaceError(Exception):
    """The patterns could not be put in their place, or the check says that they are not there."""


class CopiesDiffer(PlaceError):
    """A pattern that plays is damaged. No reset mends that. `which`: [(pattern, bank)]."""

    def __init__(self, text, which=()):
        PlaceError.__init__(self, text)
        self.which = list(which)


def can_place(regs):
    return regs.rd(INFO) >> 24 >= 3


def known_turns(regs):
    """Bits by which each lane's sent copies are turned, or None: never placed, or a transmitter was reset since."""
    v = regs.rd(PLACE) if can_place(regs) else 0
    return (v & 0x1FFF, (v >> 16) & 0x1FFF) if v & PLACE_OK else None


def places_text(regs):
    if not can_place(regs):
        return "places unknown (this bitstream cannot measure them; they change at every transmitter reset)"
    t = known_turns(regs)
    if loss_text(regs):
        return "PLACES UNKNOWN, AND NO PATTERN IS SENT: %s (`dctx.py info`)" % loss_name(regs.rd(STATUS))
    if t is None:
        return "PLACES UNKNOWN since the last transmitter reset: `dctx.py start`, or `place`"
    return "in its place on both lanes (turned by %d and %d bits)" % tuple(signed(x, dp.BITS) for x in t)


def loss_name(st):
    """The two marks apart. A reference that goes away usually takes the transmit clocks' locks with it, so it is named first."""
    return "the reference went away" if st & ST_LOST_REF else "a transmit clock lost its lock"


def loss_text(regs):
    """None, or what is known of a clock that was lost. Whether that damaged a pattern is not known: only a comparison tells."""
    st = regs.rd(STATUS)
    if not st & ST_LOST:
        return None
    return "%s. A pattern may be damaged. %s" % (
        "the reference WENT AWAY and is still away. All pattern memories are shut" if st & ST_REF_AWAY else
        "%s. All pattern memories are shut, and each lane sends one word over and over"
        % ("the reference WENT AWAY and came back" if st & ST_LOST_REF else "a transmit clock LOST ITS LOCK while the reference was there"),
        "`dctx.py start` resets, compares the patterns and opens the memories" if st & ST_LOST_NO_RESET else
        "The transmitters were reset since: `dctx.py place` compares the patterns and opens the memories")


def compare_copies(regs):
    """Read every copy of every pattern and compare: turned or not, they must hold the same. Returns the patterns as they were loaded,
    {(pattern, bank): bits}, and the names of those that differ and do not play; CopiesDiffer when one that plays differs.
    It is not known which copy is wrong."""
    pats, bad, hurt = {}, [], []
    s = pat_setting(regs)
    for pattern, bank, ref_copy, others in ((0, 0, 2, (3, 0, 1)), (0, 1, 2, (3, 0, 1)), (1, 0, 3, (1,)), (1, 1, 3, (1,))):
        p = read_copy(regs, ref_copy, pattern, bank)
        if any((p + p).find(read_copy(regs, c, pattern, bank)) < 0 for c in others):
            if bank == s["bank%d" % pattern]:
                hurt.append((pattern, bank))
            else:
                bad.append("pattern %d, bank %d" % (pattern, bank))
            continue
        pats[pattern, bank] = p
    if hurt:
        raise CopiesDiffer("the copies of %s, differ: load %s again%s" % (
            ", and of ".join("pattern %d, bank %d" % x for x in hurt), "that pattern" if len(hurt) == 1 else "both patterns",
            ", then `dctx.py place`" if loss_text(regs) else ""), hurt)
    return pats, bad


def copies_that_hold(regs, pattern, bank, bits):
    """Those of a pattern's copies that hold `bits`, turned or not, and how many copies it has."""
    copies = (2, 3, 0, 1) if pattern == 0 else (3, 1)
    return [c for c in copies if (bits + bits).find(read_copy(regs, c, pattern, bank)) >= 0], len(copies)


def write_again(regs, pattern, bank, bits, name):
    """A damaged pattern from its file `name`, into the bank where it is, not turned (place_patterns does that). Only when a copy still
    holds what the file holds: nothing else shows that it is the pattern that played. Returns what was done."""
    held, n = copies_that_hold(regs, pattern, bank, bits)
    if not held:
        raise CopiesDiffer("the copies of pattern %d, bank %d, differ, and none of them holds what %s holds, so it was not loaded: load the right "
                           "pattern, then `dctx.py place`" % (pattern, bank, name), [(pattern, bank)])
    write_copies(regs, pattern, bank, 0, dp.pack(bits))
    if copies_that_hold(regs, pattern, bank, bits)[0] != ([2, 3, 0, 1] if pattern == 0 else [3, 1]):
        raise CopiesDiffer("pattern %d, bank %d, does not read back as written from %s" % (pattern, bank, name), [(pattern, bank)])
    return "pattern %d, bank %d, in %d of its %d copies, WRITTEN AGAIN from %s" % (pattern, bank, n - len(held), n, name)


def open_after_loss(regs):
    """To be called when the copies have been compared: the memories that a lost clock shut open again. Nothing to do without one.
    regs.opened is when that was (now())."""
    st = regs.rd(STATUS)
    if not st & ST_LOST:
        return
    if st & ST_LOST_NO_RESET:
        raise PlaceError("%s and the transmitters have not been reset since: `dctx.py start`" % loss_name(st))
    regs.wr(CTRL, (regs.rd(CTRL) & ~3) | CTRL_COMPARED)
    regs.opened = now()
    time.sleep(0.001)
    if regs.rd(STATUS) & (ST_LOST | ST_REF_AWAY):
        raise PlaceError("the reference is away, or a transmit clock is not ready: the pattern memories stay shut")


def let_out(regs):
    """To be called when the patterns are where they belong (or wherever they are, when nobody wants more): the gateware has held TX_EN low since
    a clock was lost, whatever the request says, and lets it go up again. regs.heard is when that was (now())."""
    muted = regs.rd(STATUS) & ST_MUTE
    if muted:
        regs.wr(CTRL, (regs.rd(CTRL) & ~3) | CTRL_LET_OUT)
    regs.heard = now()
    if muted:
        time.sleep(0.001)
        if regs.rd(STATUS) & ST_MUTE:
            raise PlaceError("a clock was lost again: TX_EN stays low")


def now():
    """Seconds that no correction of the system's clock moves."""
    return getattr(time, "monotonic", time.time)()


def signed(x, mod):
    """x on a circle of length mod, -mod/2 to mod/2."""
    return (x + mod / 2.0) % mod - mod / 2.0


def meter_latch(regs):
    regs.wr(METER, 1)
    t0 = time.time()
    while regs.rd(METER) & 1:
        if time.time() - t0 > 0.1:
            raise PlaceError("the PPS tagger's frame stands still: is there a P2C_CLK?")
    return [regs.rd(METER_FRAMES), regs.rd(METER_T)] + [regs.rd(METER_CH + 0x10 * c + o) for c in range(4) for o in (0, 4, 8)]


def read_starts(regs, timeout=3.0):
    """When, in bits after a frame of the PPS tagger begins and modulo one pattern: lane 0's and lane 1's word 0, and the 0 of
    lane 0's and lane 1's receive counter. None for a clock that does not run. FCLK0 counts, and only its slip against the
    frame makes the mean finer than its 8 ns, so this waits for METER_SLIPS samples of slip."""
    a, t0 = meter_latch(regs), time.time()
    while True:
        time.sleep(0.02)
        late = time.time() - t0 > timeout
        d = [(y - x) & 0xFFFFFFFF for x, y in zip(a, meter_latch(regs))]
        frames, t = d[0], d[1]
        ppm = 1e6 * (t / float(frames) / FRAME_SAMPLES - 1) if frames else 0
        if abs(ppm) > METER_PPM:
            raise PlaceError("FCLK0 and P2C_CLK are %.0f ppm off their ratio, %d at most: one of them is not the clock it should be" % (ppm, METER_PPM))
        slip = abs(t - frames * FRAME_SAMPLES)
        if slip >= METER_SLIPS or (late and slip >= METER_SLIPS_MIN):
            break
        if late:
            raise PlaceError("FCLK0 slipped by %d samples against P2C_CLK in %.1f s, %d are needed: the two are within %.2f ppm of a "
                             "whole ratio. Try again when the board is warmer" % (slip, timeout, METER_SLIPS_MIN, 1e6 * slip / max(1, t)))
    samples, out = t / float(frames), []
    for c in range(4):
        up, down, edges = d[2 + 3 * c:5 + 3 * c]
        if abs(edges - 2 * frames) > 2:
            out.append(None)
            continue
        k = min((up / float(frames), down / float(frames)), key=lambda v: abs(v - samples / 2))    # far from the frame's own edge
        out.append(k / samples * FRAME_BITS % dp.BITS)
    return out


def read_places_file():
    try:
        with open(PLACES_FILE) as fh:
            return json.load(fh)
    except (IOError, OSError, ValueError):
        return {}


def write_places_file(d):
    with open(PLACES_FILE + ".new", "w") as fh:
        json.dump(d, fh, indent=1, sort_keys=True)
        fh.write("\n")
        fh.flush()
        os.fsync(fh.fileno())
    os.rename(PLACES_FILE + ".new", PLACES_FILE)


def loop_state(regs, lanes, fields):
    """Loopback mode of each lane, an RX reset and a new search."""
    for l, f in zip(lanes, fields):
        l.gt(loopback=f)
    ok = rx_soft_reset(regs, lanes)
    for l in lanes:
        l.lb_relock()
    return ok


def echo_starts(regs, lanes):
    """When each pattern's bit 0 comes back, in bits of the frame: every bit through the serializer, the GTP's own loopback, the
    receiver and the checker, whose copy of the pattern is not turned. TX_EN may be off. Resets the receivers twice."""
    was = [l.gt_get("loopback") for l in lanes]
    on = [l.rd(LB_CTRL) & 1 for l in lanes]
    try:
        for l in lanes:
            l.lb_enable(True)
        if not loop_state(regs, lanes, [LOOPBACK["pma"]] * 2):
            raise PlaceError("the receivers' reset did not finish")
        for l in lanes:
            if not l.wait_lock(0.5):
                raise PlaceError("lane %d's checker does not find the lane's own pattern in what the lane sends" % l.n)
        first = [l.lb() for l in lanes]
        at = read_starts(regs)
        for l, c in zip(lanes, first):
            now = l.lb()
            if not now["locked"] or now["align"] != c["align"] or now["losses"] != c["losses"] or at[2 + l.n] is None:
                raise PlaceError("lane %d's checker lost the pattern during the check" % l.n)
        return at, [(at[2 + l.n] - c["align"]) % dp.BITS for l, c in zip(lanes, first)]
    finally:
        loop_state(regs, lanes, was)
        for l, e in zip(lanes, on):
            l.lb_enable(e)


def place_patterns(regs, lanes, restart=True):
    """Put both lanes' patterns where they stood after every earlier start of this build, and check it. A transmitter reset
    leaves each word clock in one of five places, 4 bits apart. So: restart both patterns at the PPS tagger's frame, measure
    where each one's word 0 leaves, turn what each lane sends so that the pattern's bit 0 leaves at the frame's beginning, and
    then see where the bits really are (echo_starts). What the checkers compare with is never turned: it is the pattern as it
    was loaded. Returns the line that says what was done; PlaceError when anything is not as it should be."""
    if not can_place(regs):
        raise PlaceError("this bitstream is version %d and cannot measure the lanes' places (3 can)" % (regs.rd(INFO) >> 24))
    if regs.rd(STATUS) & ST_LOST_NO_RESET:
        raise PlaceError("%s and the transmitters have not been reset since: `dctx.py start`" % loss_name(regs.rd(STATUS)))
    if restart:
        regs.wr(PAT_CTRL, (regs.rd(PAT_CTRL) & 7) | PAT_RESTART_FRAME)
        time.sleep(0.01)
    at = read_starts(regs)
    for n in (0, 1):
        if at[n] is None:
            raise PlaceError("lane %d's transmit word clock does not run" % n)
    book, key = read_places_file(), "%08x" % regs.rd(BUILD)
    ref = book.get(key)
    new = ref is None
    if new:
        # the wiring of the meter gives each lane a fraction of a step, the same for a build: from now on it is the zero
        z0 = signed(at[0], STEP_BITS)
        ref = {"zero": [z0, z0 + signed(at[1] - z0, STEP_BITS)], "trim": [0, 0]}
    turns = []
    for n in (0, 1):
        off = signed(at[n] - ref["zero"][n], dp.BITS)
        steps = int(round(off / STEP_BITS))
        if abs(off - steps * STEP_BITS) > 0.35 * STEP_BITS:
            raise PlaceError("lane %d starts %.1f bits off every one of its places as %s has them for this build: another "
                             "board, or a line of that file to be taken out" % (n, abs(off - steps * STEP_BITS), PLACES_FILE))
        turns.append((ref["trim"][n] - steps * STEP_BITS) % dp.BITS)
    s = pat_setting(regs)
    pats, bad = compare_copies(regs)
    for (pattern, bank), p in sorted(pats.items()):
        for n in ((0, 1) if pattern == 0 else (1,)):
            want = dp.turn(p, turns[n])
            write_copies(regs, pattern, bank, 15 & ~(1 << n), dp.pack(want))
            if read_copy(regs, n, pattern, bank) != want:
                raise PlaceError("lane %d's copy of pattern %d, bank %d, does not read back as written" % (n, pattern, bank))
    lost = regs.rd(STATUS)
    open_after_loss(regs)
    regs.wr(PLACE, PLACE_OK | (turns[1] << 16) | turns[0])
    try:
        now, echo = echo_starts(regs, lanes)
        off = []
        for n in (0, 1):
            t = signed(now[n] + turns[n] - ref["trim"][n] - ref["zero"][n], dp.BITS) if now[n] is not None else 9999
            if abs(t) > 0.35 * STEP_BITS:
                raise PlaceError("lane %d's pattern starts %.1f bits from its place after turning" % (n, t))
            off.append(t)
        if new:
            ref["echo"] = [signed(echo[n] - ref["trim"][n] - ref["zero"][n], dp.BITS) for n in (0, 1)]
        for n in (0, 1):
            pattern = 0 if n == 0 or s["shared"] else 1
            e = signed(echo[n] - ref["trim"][n] - ref["zero"][n] - ref["echo"][n], dp.period(pats[pattern, s["bank%d" % pattern]]))
            words = int(round(e / dp.WORD_BITS))                # the receiver's buffer may give a word more or less
            if abs(e - words * dp.WORD_BITS) > 0.35 * STEP_BITS or abs(words) > 2:
                raise PlaceError("lane %d's bits come back %.1f bits from where they should" % (n, e))
            off.append(e - words * dp.WORD_BITS)
        if known_turns(regs) != tuple(turns):
            raise PlaceError("a transmitter lost its clock during the check")
    except PlaceError:
        regs.wr(PLACE, 0)
        raise
    line = "in its place on both lanes: turned by %d and %d bits; measured %+.1f and %+.1f bits from it, the bits themselves %+.1f and %+.1f" \
        % (tuple(signed(t, dp.BITS) for t in turns) + tuple(off))
    if bad:
        line += ". The copies of %s, which does not play, differ: load it before you switch to it" % " and of ".join(bad)
    if lost & ST_LOST:
        line += ". Before, %s: every pattern that plays compared equal, and the memories are open again" % loss_name(lost)
    if new:
        book[key] = ref
        try:
            write_places_file(book)
            line += ". FIRST START OF THIS BUILD (%s): this place is its zero from now on, kept in %s" % (key, PLACES_FILE)
        except (IOError, OSError) as e:
            regs.wr(PLACE, 0)
            raise PlaceError("the zero of this build cannot be kept (%s): the next start would not know this place" % e)
    let_out(regs)                                               # not before: until here nobody knew where the pattern leaves
    return line


def restart_unplaced(regs):
    """Both patterns from word 0, wherever the reset left the word clocks; after a lost clock the copies are compared first. Returns
    what the comparison said, or None when none was needed."""
    st = regs.rd(STATUS)
    regs.wr(PAT_CTRL, (regs.rd(PAT_CTRL) & 7) | PAT_RESTART)
    time.sleep(0.01)
    if not st & ST_LOST:
        let_out(regs)
        return None
    bad = compare_copies(regs)[1]
    open_after_loss(regs)
    let_out(regs)
    return "before, %s: every pattern that plays compared equal, and the memories are open again%s" % (
        loss_name(st), ". The copies of %s differ" % " and of ".join(bad) if bad else "")


def after_tx_reset(regs, lanes, ok, unplaced=False):
    """What every command does that has reset the transmitters. Ends the program when the patterns are not in their place."""
    if not ok:
        print("pattern start : PLACES UNKNOWN: the transceivers' reset did not finish")
        return False
    if unplaced or not can_place(regs):
        try:
            line = restart_unplaced(regs)
        except PlaceError as e:
            raise SystemExit("patterns      : THE MEMORIES STAY SHUT: %s" % e)
        if line:
            print("patterns      : " + line)
        print("pattern start : " + places_text(regs))
        return True
    try:
        print("pattern start : " + place_patterns(regs, lanes))
    except PlaceError as e:
        raise SystemExit("pattern start : NOT IN ITS PLACE: %s" % e)
    return True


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
    if loss_text(regs):
        print("clock loss    : " + loss_text(regs))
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
    print("TX_EN (S4)    : pin %s; requested %s%s; TX ready %s%s"
          % ("HIGH" if st & 0x10 else "low", "on" if io & 1 else "off",
             " (interlock overridden)" if io & 2 else "", "yes" if st & 8 else "NO",
             "; MUTED since a clock was lost, until `dctx.py start` or `place` has seen the patterns in their place" if st & ST_MUTE else ""))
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
    print("patterns      : requested pattern 0 bank %d, pattern 1 bank %d, lane 1 %s%s"
          % (s["bank0"], s["bank1"], "SHARES pattern 0" if s["shared"] else "plays pattern 1",
             "" if wait_setting(regs) else "  (switch pending)"))       # bit 8 is also set in half of every pattern, with nothing to switch
    print("pattern start : " + places_text(regs))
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


def checkers_anew(lanes):
    for l in lanes:
        l.lb_relock()
    time.sleep(0.05)
    for l in lanes:
        l.lb_clear()


def cmd_start(regs, lanes, args):
    set_pod_polarity(lanes)
    ok = soft_reset(regs, lanes)
    print("soft reset    : %s" % ("transceivers ready" if ok else "TIMEOUT waiting for the reset FSMs"))
    after_tx_reset(regs, lanes, ok, getattr(args, "unplaced", False))
    checkers_anew(lanes)
    cmd_info(regs, lanes, args)
    return 0 if ok else 1


# --------------------------------------------------------------------- one program at a time, and the one that watches
class OnlyOne(object):
    """Held by every command that resets a transceiver or writes a pattern (LOCK_FILE), so that `watch` and a command by hand never do
    it at the same time. wait: seconds to wait for another program, which then is told to stop first."""

    def __init__(self, wait=0.0, name=""):
        self.wait, self.path, self.fh = wait, LOCK_FILE + name, None

    def take(self):
        if fcntl is None:
            return True
        fh, t0 = open(self.path, "a"), now()
        while True:
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                self.fh = fh
                return True
            except (IOError, OSError):
                if now() - t0 >= self.wait:
                    fh.close()
                    return False
                time.sleep(0.05)

    def give(self):
        if self.fh:
            self.fh.close()             # and the lock with it
        self.fh = None

    def __enter__(self):
        if not self.take():
            raise SystemExit("another program (dctx.py or eye_search.py) has had the transceivers for %.0f s: let it finish, or end it" % self.wait)
        return self

    def __exit__(self, *exc):
        self.give()


class Watch(object):
    """`dctx.py watch`: looks at STATUS every `every` seconds. After a lost clock the memories are shut and no pattern is sent. This waits
    until the reference has been back for `steady` seconds, does what `start` does, with the banks, the loopback, the polarity, and
    the swing as they are in the registers, and writes one line. It never writes IO_CTRL: TX_EN's request stays what it was.
    The gateware holds the pin low from the loss until the patterns have been seen in their place.
    After `tries` failures it gives up (run() returns 3). A loss during a try is not a failure of it.
    `reload`: what patterns 0 and 1 hold, [(file's name, bits)] * 2. With it a damaged pattern is written again, once a loss."""

    def __init__(self, regs, lanes, every=0.2, steady=0.25, tries=5, unplaced=False, log=None, reload=None):
        self.regs, self.lanes, self.every, self.steady, self.tries = regs, lanes, every, steady, tries
        self.unplaced, self.log, self.stop, self.reload, self.mended = unplaced, log, None, reload, None

    def say(self, text):
        """One line: UTC as this system has it, and the time since its start, for a board whose clock nobody has set."""
        try:
            with open("/proc/uptime") as fh:
                up = fh.read().split()[0]
        except (IOError, OSError):
            up = "?"
        line = "%s  up %s s  %s" % (datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), up, text)
        for write in (lambda: print(line), sys.stdout.flush, self.keep(line)):
            try:
                write()
            except (IOError, OSError, ValueError):      # a full disk or a closed terminal must not end the watch
                pass

    def keep(self, line):
        def write():
            if self.log:
                with open(self.log, "a") as fh:
                    fh.write(line + "\n")
        return write

    def run(self):
        io = self.regs.rd(IO_CTRL)
        self.say("watching, every %g s; TX_EN is requested %s and stays so; pattern start: %s%s" % (
            self.every, "on" if io & IO_TX_EN else "off", places_text(self.regs),
            "; a damaged pattern will be written again from %s or %s" % tuple(name for name, _ in self.reload) if self.reload else ""))
        well, known, since = None, known_turns(self.regs) is not None, None        # when all was last seen well
        while not self.stop:
            t = now()
            if self.regs.rd(STATUS) & ST_LOST:
                if not self.recover(well, t):
                    return 3
                well, known, since = None, known_turns(self.regs) is not None, None
                continue
            well = t
            # the places can go without a loss: P2C_CLK's MMCM alone, or somebody's reset. The patterns play on, so nothing is done
            if known_turns(self.regs) is not None:
                known, since = True, None
            elif known:
                since = t if since is None else since
                if t - since > 2:
                    self.say("PLACES UNKNOWN, and no clock loss is noted: P2C_CLK's MMCM lost its lock, or somebody reset a transmitter. The patterns "
                             "play on, where is not known. Nothing done: `dctx.py start`")
                    known = False
            time.sleep(self.every)
        self.say("stopped by %s%s" % (self.stop, "; NO PATTERN IS SENT: `dctx.py start`" if self.regs.rd(STATUS) & ST_LOST else ""))
        return 0

    def ready(self, st):
        return not st & ST_REF_AWAY and (self.unplaced or bool(st & ST_P2C))

    def recover(self, well, seen):
        """From a loss seen at `seen` until the patterns play again (True, also when somebody else did it or a signal came) or the last try
        failed (False). `well`: when all was last seen well, None when this program found the loss as it began."""
        regs, failed, again, tell, since, first = self.regs, 0, 0, 10.0, None, True
        self.mended = None
        name = loss_name(regs.rd(STATUS))
        while not self.stop:
            t, st = now(), regs.rd(STATUS)
            if st & ST_LOST_REF:
                name = loss_name(st)
            if not st & ST_LOST and (first or known_turns(regs) is not None):
                self.say("%s: somebody else has started the patterns again; no pattern for %s" % (name.upper(), self.span(well, seen, t)))
                return True
            since = (t if since is None else since) if self.ready(st) else None
            if since is None or t - since < self.steady:
                if t - seen > tell:
                    self.say("%s: %s, no pattern for %.0f s so far" % (name.upper(), "it is there now" if since is not None else "still waiting for %s" % (
                        "the reference" if st & ST_REF_AWAY else "P2C_CLK"), t - seen))
                    tell *= 10
                time.sleep(min(self.every, 0.02))
                continue
            only = OnlyOne()
            if not only.take():                         # a command by hand is at work: it may do all of this itself
                time.sleep(min(self.every, 0.05))
                continue
            first, since = False, None
            try:
                line = self.once()
            except PlaceError as e:
                st = regs.rd(STATUS)
                if st & (ST_REF_AWAY | ST_LOST_NO_RESET):
                    again += 1                          # lost again meanwhile: wait anew
                    continue
                failed += 1
                if failed >= self.tries or isinstance(e, CopiesDiffer):
                    self.give_up(name, failed, seen, e)
                    return False
                continue
            finally:
                only.give()
            self.say("%s: no pattern for %s; %s%s; try %d%s" % (
                name.upper(), self.span(well, seen, regs.heard), "THE LOSS DAMAGED A PATTERN: %s; " % self.mended if self.mended else "", line, failed + 1,
                ", and lost %d more times meanwhile" % again if again else ""))
            return True
        return True

    def once(self):
        if not soft_reset(self.regs, self.lanes):
            raise PlaceError("the transceivers' reset did not finish")
        try:
            line = self.place()
        except CopiesDiffer as e:
            if not self.reload or self.mended is not None:
                raise
            self.mended = ""                                    # once a loss, also when it does not work
            self.mended = ", and ".join([write_again(self.regs, p, b, self.reload[p][1], self.reload[p][0]) for p, b in e.which])
            line = self.place()
        checkers_anew(self.lanes)
        return line

    def place(self):
        return restart_unplaced(self.regs) if self.unplaced else place_patterns(self.regs, self.lanes)

    @staticmethod
    def span(well, seen, end):
        """How long no pattern was sent: the loss came between the last good look and the one that saw it."""
        return "more than %.2f s" % (end - seen) if well is None else "%.2f to %.2f s" % (end - seen, end - well)

    def give_up(self, name, failed, seen, e):
        """No pattern is better than one at an unknown place: if the last try had opened the memories, the transmitters are held in reset."""
        held = ""
        if not self.unplaced and not self.regs.rd(STATUS) & ST_LOST:
            self.regs.wr(CTRL, self.regs.rd(CTRL) & ~3 | 1)
            held = ", the transmitters are held in reset"
        self.say("GAVE UP after %d tr%s: %s; %s%s. NO PATTERN IS SENT since %.1f s%s. `dctx.py start` when that is mended, then `watch` again"
                 % (failed, "y" if failed == 1 else "ies", name, "the loss damaged a pattern: %s; and then: " % self.mended if self.mended else "",
                    e, now() - seen, held))


def cmd_watch(regs, lanes, args):
    if not can_place(regs):
        raise SystemExit("this bitstream is version %d: it does not notice a lost clock (3 does)" % (regs.rd(INFO) >> 24))
    files = None
    if args.reload:
        try:
            files = [(os.path.basename(f), dp.read_pattern(f)) for f in args.reload]
        except (IOError, OSError, ValueError) as e:
            raise SystemExit("--reload: %s" % e)
        with OnlyOne(wait=10.0):
            for p, (name, bits) in enumerate(files):
                bank = pat_setting(regs)["bank%d" % p]
                if not copies_that_hold(regs, p, bank, bits)[0]:
                    raise SystemExit("--reload: %s is not what pattern %d plays now (bank %d): it would put another pattern on the air. `pattern load` it "
                                     "first, or name the file that is loaded" % (name, p, bank))
    w = Watch(regs, lanes, args.every, args.steady, args.tries, args.unplaced, args.log, files)

    def end(number, frame):
        w.stop = {signal.SIGINT: "SIGINT", signal.SIGTERM: "SIGTERM"}.get(number, "signal %d" % number)
    signal.signal(signal.SIGINT, end)               # a try that has begun is finished first: a few seconds at most
    signal.signal(signal.SIGTERM, end)
    if hasattr(signal, "SIGHUP") and signal.getsignal(signal.SIGHUP) != signal.SIG_IGN:
        signal.signal(signal.SIGHUP, end)
    one = OnlyOne(name=".watch")
    if not one.take():
        raise SystemExit("another `dctx.py watch` is running")
    try:
        return w.run()
    finally:
        one.give()


def cmd_reset(regs, lanes, args):
    ok = soft_reset(regs, lanes)
    print("soft reset: %s" % ("done" if ok else "TIMEOUT"))
    after_tx_reset(regs, lanes, ok, getattr(args, "unplaced", False))
    return 0 if ok else 1


def cmd_place(regs, lanes, args):
    """Measure, turn and check without a reset; with --show only measure."""
    if args.show:
        print("pattern start : " + places_text(regs))
        if can_place(regs):
            try:
                at = read_starts(regs)
            except PlaceError as e:
                raise SystemExit("not measured  : %s" % e)
            t = known_turns(regs) or (0, 0)
            print("measured      : word 0 of what is sent leaves %s bits after the PPS tagger's frame begins, the pattern's bit 0 %s"
                  % (" and ".join("-" if x is None else "%+.2f" % signed(x, dp.BITS) for x in at[:2]),
                     " and ".join("-" if x is None else "%+.2f" % signed(x + n, dp.BITS) for x, n in zip(at, t))))
        return 0
    after_tx_reset(regs, lanes, True)
    for l in lanes:
        l.wait_lock(0.1)
        l.lb_clear()
    return 0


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
    print("  start: " + places_text(regs))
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
                                         " (MUTED since a clock was lost: `dctx.py start`)" if st & ST_MUTE else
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
    last, turns = pps_read(regs), known_turns(regs) or (0, 0)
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
                n, c["word"], at_edge, (at_edge * dp.WORD_BITS - turns[n]) % dp.BITS,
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
    after_tx_reset(regs, lanes, ok, getattr(args, "unplaced", False))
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
    p = sub.add_parser("start", help="reset the transceivers, restart both patterns and put them in their place")
    p.add_argument("--unplaced", action="store_true", help="leave the patterns wherever the reset put them")
    p.set_defaults(fn=cmd_start)
    p = sub.add_parser("reset", help="as start, without the report")
    p.add_argument("--unplaced", action="store_true")
    p.set_defaults(fn=cmd_reset)
    p = sub.add_parser("place", help="put both patterns in their place without a reset")
    p.add_argument("--show", action="store_true", help="only say where they are")
    p.set_defaults(fn=cmd_place)

    p = sub.add_parser("watch", help="stays, and after every lost clock does what `start` does; one line an event; SIGINT or SIGTERM ends it")
    p.add_argument("--every", type=float, default=0.2, help="s between two looks at STATUS")
    p.add_argument("--steady", type=float, default=0.25, help="s that the reference must have been back")
    p.add_argument("--tries", type=int, default=5, help="failed tries after which it gives up (exit code 3)")
    p.add_argument("--unplaced", action="store_true", help="leave the patterns wherever the reset put them")
    p.add_argument("--log", help="append the lines to this file too")
    p.add_argument("--reload", nargs=2, metavar=("FILE_A", "FILE_B"), help="the files that patterns 0 and 1 were loaded from: a pattern that a loss "
                   "damaged is written again from its file, once a loss. Without this it gives up then")
    p.set_defaults(fn=cmd_watch)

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
    p.add_argument("--unplaced", action="store_true", help="leave the patterns wherever the reset put them")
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
    p = sub.add_parser("trig", help="TRIG OUT on S12: level | start (word 0 of lane 0's memory) | pps | eyescan | frame (stands still "
                                    "against the pattern from one start to the next)")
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
    if args.fn in (cmd_start, cmd_reset, cmd_place, cmd_pattern, cmd_loopmode, cmd_rxsel, cmd_eyescan):
        with OnlyOne(wait=10.0):
            rc = args.fn(regs, lanes, args)
    else:
        rc = args.fn(regs, lanes, args)
    sys.exit(rc or 0)


if __name__ == "__main__":
    main()
