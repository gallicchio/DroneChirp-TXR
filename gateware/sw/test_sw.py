#!/usr/bin/env python3
"""test_sw.py - tests of the Linux tools that need no hardware.

    python3 sw/test_sw.py

Covers the pattern format, the eye search's choice of window, the pod's I2C
byte layout, the band select against a model of the pMCU's BAND register, and
dctx.load_pattern against a model of the pattern registers.
"""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dctx            # noqa: E402
import dctx_pattern as dp   # noqa: E402
import eye_search      # noqa: E402
import podi2c          # noqa: E402

SIM = os.path.normpath(os.path.join(HERE, "..", "..", "sim"))
BUILD = os.path.normpath(os.path.join(HERE, "..", "..", "build"))


class PatternFormat(unittest.TestCase):
    def test_parse_ignores_comments_and_spaces(self):
        text = "# a comment 0101\n01 10\n1 # trailing 000\n0\n"
        self.assertEqual(dp.parse_bits(text), "011010")

    def test_pack_bit_order(self):
        bits = "1" + "0" * (dp.BITS - 1)
        self.assertEqual(dp.pack(bits)[0], 1)                 # bit 0 of the file -> TXDATA[0]
        bits = "0" * 19 + "1" + "0" * (dp.BITS - 20)
        self.assertEqual(dp.pack(bits)[0], 1 << 19)
        bits = "0" * 20 + "1" + "0" * (dp.BITS - 21)
        self.assertEqual(dp.pack(bits)[1], 1)                 # bit 20 -> word 1, bit 0

    def test_roundtrip_designed(self):
        path = os.path.join(SIM, "designed_6000.txt")
        if not os.path.exists(path):
            self.skipTest("sim/designed_6000.txt not here")
        bits = dp.read_pattern(path)
        self.assertEqual(dp.unpack(dp.pack(bits)), bits)

    def test_wrong_length(self):
        with self.assertRaises(ValueError):
            dp.pack("01" * 100)

    def test_prbs_default_unique_windows(self):
        r = dp.window_report(dp.prbs15_bits(0x7FFF))
        self.assertEqual(r["repeated_windows"], 0)
        self.assertEqual(r["inverse_windows"], 0)

    def test_periodic_pattern_reported(self):
        half = dp.prbs15_bits(0x0F0F, dp.BITS // 2)
        r = dp.window_report(half + half)
        self.assertEqual(r["repeated_windows"], dp.BITS)
        self.assertEqual(r["period"], dp.BITS // 2)
        self.assertIn("repeats every 3000 bits", dctx.pattern_notes(r)[0])

    def test_runs_wrap_round(self):
        self.assertEqual(dp.runs("0011"), (2, 2))
        self.assertEqual(dp.runs("0111"), (3, 2))
        self.assertEqual(dp.runs("000111000"), (6, 2))      # the zeros wrap from the end to the start
        self.assertEqual(dp.runs("0000"), (4, 0))

    def test_low_band_pattern(self):
        # build/pattern_lb_6000.txt (sim/LOW_BAND.md section 7: 10-250 MHz, longest run 59 bits): the tools
        # load and pack it like any other; it is not periodic, but some windows recur
        path = os.path.join(BUILD, "pattern_lb_6000.txt")
        if not os.path.exists(path):
            self.skipTest("build/pattern_lb_6000.txt not here")
        bits = dp.read_pattern(path)
        self.assertEqual(dp.unpack(dp.pack(bits)), bits)
        r = dp.window_report(bits)
        self.assertEqual((r["period"], r["antiperiod"]), (dp.BITS, None))
        self.assertEqual((r["longest_run"], r["transitions"]), (59, 430))
        self.assertGreater(r["repeated_windows"], 0)
        notes = " ".join(dctx.pattern_notes(r))
        self.assertIn("fail VERIFY", notes)
        self.assertIn("advisory", notes)
        self.assertNotIn("repeats every", notes)

    def test_high_band_patterns_have_no_run_note(self):
        for fn in ("pattern_A.txt", "pattern_B.txt", "designed_6000.txt"):
            path = os.path.join(SIM, fn)
            if os.path.exists(path):
                r = dp.window_report(dp.read_pattern(path))
                self.assertLessEqual(r["longest_run"], dctx.BENCH_RUN_BITS)
                self.assertNotIn("advisory", " ".join(dctx.pattern_notes(r)))


class EyeWindows(unittest.TestCase):
    def test_runs(self):
        g = [False, True, True, False, True, True, True, False]
        self.assertEqual(eye_search.find_windows(g), [(1, 2), (4, 6)])
        self.assertEqual(eye_search.find_windows([True, True]), [(0, 1)])
        self.assertEqual(eye_search.find_windows([False]), [])

    def test_choose_widest_middle(self):
        steps = list(range(0, 201))
        good = [False] * 201
        for d in range(10, 25):      # 15 steps
            good[d] = True
        for d in range(60, 81):      # 21 steps: the widest
            good[d] = True
        for d in range(150, 160):
            good[d] = True
        best, (lo, hi) = eye_search.choose(steps, good)
        self.assertEqual((lo, hi, best), (60, 80, 70))

    def test_choose_with_step(self):
        steps = list(range(0, 201, 5))
        good = [s in (100, 105, 110, 115) for s in steps]
        best, (lo, hi) = eye_search.choose(steps, good)
        self.assertEqual((lo, hi), (100, 115))
        self.assertIn(best, (105, 110))

    def test_choose_none(self):
        self.assertEqual(eye_search.choose([0, 1, 2], [False] * 3), (None, None))


class PodBytes(unittest.TestCase):
    def test_sub_address_high_byte_first(self):
        off, n = podi2c.REGS["SYSREF_DELAY"]
        self.assertEqual(bytearray(podi2c.sub_address(off)), bytearray([0x40, 0x0E]))
        self.assertEqual(n, 2)

    def test_little_endian(self):
        self.assertEqual(bytearray(podi2c.le_bytes(0x1234, 2)), bytearray([0x34, 0x12]))
        self.assertEqual(podi2c.le_value(bytearray([0x52, 0x48, 0x43, 0x44])), podi2c.POD_ID)

    def test_register_table_matches_interfaces(self):
        # INTERFACES.md section 3.2, spot checks
        self.assertEqual(podi2c.REGS["STATUS"], (0x06, 2))
        self.assertEqual(podi2c.REGS["REF_HZ"], (0x0A, 4))
        self.assertEqual(podi2c.REGS["RAIL_VIO"], (0x3E, 2))
        self.assertEqual(podi2c.REGS["LOCK_LOSSES"], (0x48, 2))
        # section 3.6: BAND and BAND_DRIVEN, and STATUS's bits up to [12] ([15:13] free)
        self.assertEqual(podi2c.REGS["BAND"], (0x5A, 2))
        self.assertEqual(podi2c.REGS["BAND_DRIVEN"], (0x5C, 2))
        # four heater loops: HEATER_MW[0..3] at 0x28-0x2F, HEATER_MA[0..2] at 0x4A-0x4F and group 4's at 0x5E
        self.assertEqual(podi2c.REGS["HEATER_MW3"], (0x2E, 2))
        self.assertEqual(podi2c.REGS["HEATER_MA3"], (0x5E, 2))
        # telemetry (INTERFACES.md 3.6): U410 measures +3V3_PLL and +3V3_RF again; the new block at 0x60-0x75
        self.assertEqual(podi2c.REGS["RAIL_3V3_PLL"], (0x36, 2))
        self.assertEqual(podi2c.REGS["RAIL_MA0"], (0x60, 2))
        self.assertEqual(podi2c.REGS["RAIL_MA4"], (0x68, 2))
        self.assertEqual(podi2c.REGS["GNSS_MV"], (0x6A, 2))        # rev B (rev A: NEG3V3_MV)
        self.assertEqual(podi2c.REGS["GNSS_MA"], (0x76, 2))
        self.assertEqual(podi2c.REGS["POWER_IN_MW"], (0x6C, 2))
        self.assertEqual(podi2c.REGS["TEMP_X3"], (0x74, 2))
        self.assertEqual(podi2c.REGS["FAULTS"], (0x50, 2))
        self.assertEqual(podi2c.STATUS_BITS[13], "reserved (rev A: -3V3)")
        self.assertEqual(len(podi2c.STATUS_BITS), 16)         # rev B: [15] +2V8_GNSS
        self.assertEqual(len(podi2c.FAULT_BITS), 16)
        self.assertTrue(podi2c.FAULT_BITS[11].startswith("U411"))
        self.assertEqual(bytearray(podi2c.sub_address(0x5A)), bytearray([0x40, 0x5A]))
        self.assertEqual(podi2c.STATUS_BITS[12], "THERM_N low")

    def test_band_names(self):
        # INTERFACES.md 3.6 (rev B): 0-3 = rows A-D; A in [1:0], B in [3:2]
        self.assertEqual(podi2c.BANDS, ("A", "B", "C", "D"))
        for typed, name in (("A", "A"), ("b", "B"), ("row C", "C"), ("Row-D", "D"), ("d", "D")):
            self.assertEqual(podi2c.band_name(typed), name)
        for bad in ("mid", "", "high", "E", "low"):
            with self.assertRaises(ValueError):
                podi2c.band_name(bad)

    def test_band_values(self):
        self.assertEqual(podi2c.band_names(podi2c.BAND_DEFAULT), {"A": "C", "B": "D"})    # the pulls (gen/bank.PULL)
        self.assertEqual(podi2c.BAND_DEFAULT, 0x000E)
        for code, name in enumerate(podi2c.BANDS):
            self.assertEqual(podi2c.band_names(code), {"A": name, "B": "A"})
            self.assertEqual(podi2c.band_names(code << 2), {"A": "A", "B": name})
            self.assertEqual(podi2c.band_value(0x0, ["A"], name), code)
            self.assertEqual(podi2c.band_value(0x0, ["b"], name), code << 2)
            self.assertEqual(podi2c.band_value(0x0, ["A", "B"], name), code | (code << 2))
        self.assertEqual(podi2c.band_value(0xF, ["A"], "B"), 0xD)          # B (row D) kept
        self.assertEqual(podi2c.band_value(0xFFF6, ["B"], "A"), 0x2)       # bits [15:4] never written
        with self.assertRaises(ValueError):
            podi2c.band_value(0x0, ["A"], "mid")


class FakeBandPod(podi2c.Pod):
    """podi2c.Pod on a model of the pMCU's registers at the byte level: BAND (0x5A) keeps [3:0] of what is
    written, and BAND_DRIVEN (0x5C) follows it (the firmware moves the lines within a main-loop pass)."""

    def __init__(self, follows=True):           # no /dev/i2c-N
        self.addr, self.path, self.repeated_start = 0x31, "fake", True
        self.mem = bytearray(256)
        self.mem[0:4] = podi2c.le_bytes(podi2c.POD_ID, 4)
        self.mem[0x06:0x08] = podi2c.le_bytes(1 << 4, 2)          # STATUS: outputs enabled
        self.mem[0x5A] = self.mem[0x5C] = podi2c.BAND_DEFAULT
        self.follows = follows
        self.writes = []

    def read_sub(self, sub, n):
        off = ((bytearray(sub)[0] << 8) | bytearray(sub)[1]) - podi2c.POD_BASE
        return bytes(self.mem[off:off + n])

    def write_sub(self, sub, payload):
        self.writes.append(bytearray(sub) + bytearray(payload))
        off = ((bytearray(sub)[0] << 8) | bytearray(sub)[1]) - podi2c.POD_BASE
        if off == 0x5A:
            v = podi2c.le_value(bytearray(payload)) & 0xF
            self.mem[0x5A:0x5C] = podi2c.le_bytes(v, 2)
            if self.follows:
                self.mem[0x5C:0x5E] = podi2c.le_bytes(v, 2)

    def close(self):
        pass


class Band(unittest.TestCase):
    def test_set_band_each_name(self):
        pod = FakeBandPod()
        self.assertEqual(pod.band(), {"A": "C", "B": "D"})
        self.assertEqual(pod.band_driven(), {"A": "C", "B": "D"})
        for code, name in enumerate(podi2c.BANDS):
            self.assertEqual(pod.set_band(["A"], name), {"A": name, "B": "D"})
            self.assertEqual(pod.writes[-1], bytearray([0x40, 0x5A, code | 0x0C, 0x00]))   # two bytes, little-endian
        self.assertEqual(pod.set_band(["B"], "C"), {"A": "D", "B": "C"})
        self.assertEqual(pod.writes[-1], bytearray([0x40, 0x5A, 0x0B, 0x00]))
        self.assertEqual(pod.set_band(["A", "B"], "A"), {"A": "A", "B": "A"})
        self.assertEqual(pod.writes[-1], bytearray([0x40, 0x5A, 0x00, 0x00]))

    def test_set_band_lines_not_following(self):
        pod = FakeBandPod(follows=False)
        with self.assertRaises(IOError):
            pod.set_band(["A"], "A", timeout=0.005)

    def test_cmd_band(self):
        import io
        pod = FakeBandPod()

        class A(object):
            channel, band, bus, addr = "a", "A", 1, 0x31
        old = (podi2c.Pod, sys.stdout)
        try:
            podi2c.Pod = lambda bus, addr: pod
            sys.stdout = io.StringIO()
            rc = dctx.cmd_band(None, None, A())         # no FPGA design: regs and lanes are None
            text = sys.stdout.getvalue()
            A.channel, A.band = "both", "C"
            dctx.cmd_band(None, None, A())
            both = sys.stdout.getvalue()[len(text):]
            A.channel, A.band = None, None
            dctx.cmd_band(None, None, A())
            shown = sys.stdout.getvalue()[len(text) + len(both):]
        finally:
            podi2c.Pod, sys.stdout = old
        self.assertEqual(rc, 0)
        self.assertIn("channel A     : row A, 10-350 MHz", text)
        self.assertIn("channel B     : row D, 200-1875 MHz", text)
        self.assertIn("re-acquires", text)
        self.assertIn("long runs", text)                  # row A reaches 10 MHz
        self.assertIn("channel A     : row C, 900-1875 MHz", both)
        self.assertIn("channel B     : row C", both)
        self.assertNotIn("long runs", both)
        self.assertEqual(pod.band(), {"A": "C", "B": "C"})
        self.assertIn("channel B     : row C", shown)
        self.assertNotIn("re-acquires", shown)


def pod_image(over=None):
    """The pod's registers 0x00-0x7F as the firmware fills them (test/sim.c's defaults, heaters at the set point)."""
    m = bytearray(128)

    def w16(off, v):
        m[off:off + 2] = podi2c.le_bytes(v & 0xFFFF, 2)

    def w32(off, v):
        m[off:off + 4] = podi2c.le_bytes(v, 4)
    w32(0x00, podi2c.POD_ID)
    m[0x04], m[0x05] = 1, 0
    w16(0x06, 0x001F)
    w16(0x08, 0x0307)
    w32(0x0A, 10000000)
    w16(0x0E, 100)
    w16(0x10, 40)
    w16(0x12, 127)
    w16(0x14, 6500)
    w16(0x16, 6500)
    for k, t in enumerate((6500, 6499, 6501, 6500)):
        w16(0x20 + 2 * k, t)
    for k, p in enumerate((1707, 1360, 1997, 1436)):
        w16(0x28 + 2 * k, p)
    for k in range(3):
        w16(0x4A + 2 * k, (341, 272, 399)[k])
    w16(0x5E, 287)
    w16(0x30, -6935)
    w16(0x32, -6935)
    for k, mv in enumerate((5000, 3304, 3304, 2504, 3304, 3296)):
        w16(0x34 + 2 * k, mv)
    w32(0x40, 3600)
    w32(0x44, 3600)
    w16(0x48, 1)
    w16(0x54, 4 | (0 << 8))
    w16(0x5C, 0x0006)
    for k, ma in enumerate((1622, 70, 120, 350, 350)):
        w16(0x60 + 2 * k, ma)
    w16(0x6A, 2801)
    w16(0x76, 37)
    w16(0x6C, 9266)
    for k, t in enumerate((3000, 6200, 6300, 2800)):
        w16(0x6E + 2 * k, t)
    for off, v in (over or {}).items():
        w16(off, v)
    return m


class FakeImagePod(podi2c.Pod):
    """podi2c.Pod on a fixed register image; records each read's sub-address and length."""

    def __init__(self, image):
        self.addr, self.path, self.repeated_start = 0x31, "fake", True
        self.mem = image
        self.sens = bytearray(podi2c.SENS_SIZE)         # the block at 0x4200, chips answering, Vtune 1423 mV
        self.sens[0x04:0x06] = podi2c.le_bytes(0x0206, 2)
        self.sens[0x20:0x22] = podi2c.le_bytes(1423, 2)
        self.reads = []

    def read_sub(self, sub, n):
        off = ((bytearray(sub)[0] << 8) | bytearray(sub)[1]) - podi2c.POD_BASE
        self.reads.append((off, n))
        if off >= 0x200:
            return bytes(self.sens[off - 0x200:off - 0x200 + n])
        return bytes(self.mem[off:off + n])

    def write_sub(self, sub, payload):
        pass

    def close(self):
        pass


class Telemetry(unittest.TestCase):
    def test_snapshot_reads_aligned_chunks(self):
        pod = FakeImagePod(pod_image())
        snap = pod.snapshot()
        self.assertEqual(len(snap), 128)
        self.assertEqual(pod.reads, [(0x00, 32), (0x20, 32), (0x40, 32), (0x60, 32)])

    def test_decode(self):
        d = FakeImagePod(pod_image()).telemetry()
        self.assertEqual(d["id"], podi2c.POD_ID)
        self.assertEqual(d["rail_mv"], [5000, 3304, 3304, 2504, 3304, 3296])
        self.assertEqual(d["rail_ma"], [1622, 70, 120, 350, 350])
        self.assertEqual(d["gnss_mv"], 2801)                     # rev B: +2V8_GNSS
        self.assertEqual(d["gnss_ma"], 37)
        self.assertEqual(d["power_in_mw"], 9266)
        self.assertEqual(d["temps_x_c"], [30.0, 62.0, 63.0, 28.0])
        self.assertEqual(d["temps_c"][2], 65.01)
        self.assertEqual(d["heater_ma"], [341, 272, 399, 287])   # group 4's at 0x5E
        self.assertEqual(d["det_dbm"], [-69.35, -69.35])
        self.assertEqual(d["atten_db"], [10.0, 31.75])
        self.assertEqual(d["bands"], {"A": "C", "B": "B"})

    def test_missing_chip_reads_none(self):
        img = pod_image({0x60: podi2c.NA, 0x68: podi2c.NA, 0x6A: podi2c.NA, 0x6C: podi2c.NA, 0x70: podi2c.NA,
                         0x50: (1 << 11) | (1 << 13), 0x06: 0x401F})
        d = podi2c.decode(img)
        self.assertEqual(d["rail_ma"][0], None)
        self.assertEqual(d["gnss_mv"], None)
        self.assertEqual(d["power_in_mw"], None)
        self.assertEqual(d["temps_x_c"][1], None)
        text = "\n".join(podi2c.format_telemetry(d))
        self.assertIn("U411 INA3221 missing or failed", text)
        self.assertIn("U511 TMP1075 missing or failed", text)
        self.assertIn("a telemetry chip missing or failed", text)
        self.assertIn("+2V8_GNSS     : no reading", text)
        self.assertIn("input power   : no reading", text)
        self.assertIn("bank A (U511) no reading", text)
        self.assertIn("(no current reading)", text)

    def test_format(self):
        text = "\n".join(podi2c.format_telemetry(podi2c.decode(pod_image())))
        for want in ("rail +3V3_PLL :  3304 mV      70 mA", "rail VIO      :  3296 mV", "+2V8_GNSS     : 2801 mV, 37 mA",
                     "input power   : 9266 mW", "cold end (U510) 30.00 C", "far end (U513) 28.00 C",
                     "loop 3 65.01 C", "4: 1436 mW 287 mA", "PLL           : running, plan 0, REF_HZ 10000000",
                     "bands         : A C, B B", "PLL locked, reference present, VIO good"):
            self.assertIn(want, text)

    def test_cmd_pod_and_info(self):
        import io
        pod = FakeImagePod(pod_image())

        class A(object):
            bus, addr, pod = 1, 0x31, True
        old = (podi2c.Pod, sys.stdout)
        try:
            podi2c.Pod = lambda bus, addr: pod
            sys.stdout = io.StringIO()
            rc = dctx.cmd_pod(None, None, A())               # no FPGA design needed
            text = sys.stdout.getvalue()
            r = FakeDesign()
            dctx.cmd_info(r, [dctx.Lane(r, 0), dctx.Lane(r, 1)], A())
            info = sys.stdout.getvalue()[len(text):]
        finally:
            podi2c.Pod, sys.stdout = old
        self.assertEqual(rc, 0)
        self.assertIn("rail +5V      :  5000 mV    1622 mA", text)
        self.assertIn("TMP1075s", text)
        self.assertIn("SENS_FAULTS   : 0x0000: none", text)
        self.assertIn("Vtune         : 1423 mV", text)
        self.assertIn("cut-off       : TMP117_EEPROM", text)
        self.assertIn("117.1875", info)                       # the FPGA's part
        self.assertIn("input power   : 9266 mW", info)        # and the pod's


class FakePatternRegs(object):
    """The pattern registers of dctx_top.v, applied at once (no boundary wait)."""

    def __init__(self):
        self.mem = {}
        self.addr = 0
        self.ctrl = 0

    def rd(self, off):
        if off == dctx.PAT_CTRL:
            return self.ctrl
        if off == dctx.PAT_STAT:
            c = self.ctrl & 7
            return c | (c << 4)                  # both lanes play the request; nothing pending
        if off == dctx.PAT_ADDR:
            return self.addr
        return 0

    def wr(self, off, val):
        if off == dctx.PAT_CTRL:
            self.ctrl = val & 7
        elif off == dctx.PAT_ADDR:
            self.addr = val & 0x7FF
        elif off == dctx.PAT_DATA:
            self.mem[self.addr] = val & 0xFFFFF
            self.addr = (self.addr + 1) & 0x7FF


class LoadPattern(unittest.TestCase):
    def test_writes_idle_bank_then_switches(self):
        r = FakePatternRegs()
        bits = dp.prbs15_bits(0x2222)
        bank = dctx.load_pattern(r, 0, bits)
        self.assertEqual(bank, 1)
        self.assertEqual(r.ctrl & 1, 1)
        got = [r.mem[(0 << 10) | (1 << 9) | w] for w in range(dp.WORDS)]
        self.assertEqual(dp.unpack(got), bits)
        # the second load goes back to bank 0 and leaves pattern 1 alone
        bank = dctx.load_pattern(r, 0, dp.prbs15_bits(0x3333))
        self.assertEqual(bank, 0)
        self.assertEqual(r.ctrl, 0)

    def test_pattern1_keeps_shared_and_bank0(self):
        r = FakePatternRegs()
        r.ctrl = 0b101                           # shared, pattern 0 in bank 1
        dctx.load_pattern(r, 1, dp.prbs15_bits(0x4444))
        self.assertEqual(r.ctrl, 0b111)
        self.assertIn((1 << 10) | (1 << 9) | 299, r.mem)


class FakeDesign(FakePatternRegs):
    """Plausible values for every register, so each command's code runs."""
    GATE = 1 << 26

    # IO_CTRL as rtl/dctx_top.v stores and reads it back: [0] [1] [16] [17]; [8] is a pulse that reads 0
    IO_RW = dctx.IO_TX_EN | dctx.IO_TX_FORCE | dctx.IO_RX_SEL | dctx.IO_GNSS_EN

    def __init__(self):
        FakePatternRegs.__init__(self)
        self.lb = {0x100: 1, 0x200: 1}
        self.ioc = 0
        self.gctrl = 0                           # CTRL: [0] TX soft reset, [1] RX soft reset, [4] P2C MMCM reset
        self.alert_clears = 0
        self.log = []                            # every write, in order: (offset, value)
        self.pps_seq = 3

    def cnt(self, hz):
        return int(hz * self.GATE / 125e6)

    freq = dctx.Regs.__dict__["freq"]

    def rd(self, off):
        g = {dctx.ID: dctx.EXPECTED_ID, dctx.INFO: (1 << 24) | (1 << 23) | (1 << 20) | (1 << 16) | 3750,
             dctx.STATUS: 0x31D | 0x20, dctx.IO_CTRL: self.ioc, dctx.CTRL: self.gctrl, dctx.ALERT_COUNT: 2,
             dctx.FREQ_TX0: self.cnt(187.5e6), dctx.FREQ_TX1: self.cnt(187.5e6),
             dctx.FREQ_RX0: self.cnt(187.5e6), dctx.FREQ_RX1: self.cnt(187.5e6),
             dctx.FREQ_P2C: self.cnt(117.1875e6), dctx.FREQ_GATE: self.GATE, dctx.FCLK_HZ: 125000000,
             dctx.PPS_STAT: 7, dctx.PPS_SEQ: self.pps_seq, dctx.PPS_TAG_LO: 937500003 * 3,
             dctx.PPS_TAG_HI: 0, dctx.PPS_DELTA: 937500001,
             dctx.PPS_TX0: (3 << 28) | 123, dctx.PPS_TX0_COUNT: 562500000,
             dctx.PPS_TX1: (3 << 28) | 124, dctx.PPS_TX1_COUNT: 562500001}
        if off in g:
            return g[off]
        if off in (dctx.PAT_CTRL, dctx.PAT_STAT, dctx.PAT_ADDR):
            return FakePatternRegs.rd(self, off)
        base, o = off & 0xF00, off & 0xFF
        if base in (0x100, 0x200):
            lane = {dctx.GT_CTRL: 0x00080000, dctx.GT_STAT: 0xF, dctx.LB_CTRL: self.lb[base],
                    dctx.LB_STAT: (4321 << 16) | (1 << 8) | (1 << 6) | (1 << 3) | 6,
                    dctx.LB_ERR: 0, dctx.LB_WORDS_LO: 1000000, dctx.LB_WORDS_HI: 0,
                    dctx.LB_ERRWORDS: 0, dctx.LB_EVENTS: (1 << 16), dctx.TX_STAT: (1 << 11) | 77,
                    dctx.TX_COUNT: 99}
            return lane.get(o, 0)
        return 0

    def wr(self, off, val):
        self.log.append((off, val))
        if off == dctx.IO_CTRL:
            self.ioc = val & self.IO_RW
            if val & dctx.IO_ALERT_CLR:
                self.alert_clears += 1
        elif off == dctx.CTRL:
            self.gctrl = val & 0x13
        elif off in (0x110, 0x210):
            self.lb[off & 0xF00] = val & 1
        else:
            FakePatternRegs.wr(self, off, val)


class Commands(unittest.TestCase):
    def setUp(self):
        import io
        self.out = io.StringIO()
        self._stdout = sys.stdout
        sys.stdout = self.out
        self.r = FakeDesign()
        self.lanes = [dctx.Lane(self.r, 0), dctx.Lane(self.r, 1)]

    def tearDown(self):
        sys.stdout = self._stdout

    def test_info_and_status(self):
        class A(object):
            pass
        dctx.cmd_info(self.r, self.lanes, A())
        text = self.out.getvalue()
        self.assertIn("117.1875", text)
        self.assertIn("align 4321 (word 216, rotation  1)", text)
        self.assertIn("clock check   : TXUSRCLK / P2C_CLK = 1.6000", text)

    def test_loopback_txen_pattern(self):
        class A(object):
            lane = None
            relock = False
            clear = True
            seconds = 0.0
            state = "on"
            force = False
            pod = False
            action = "share"
            arg = "on"
            pattern = 0
            no_switch = False
        self.assertEqual(dctx.cmd_loopback(self.r, self.lanes, A()), 0)
        dctx.cmd_txen(self.r, self.lanes, A())
        self.assertEqual(self.r.ioc, 1)
        self.assertEqual(dctx.cmd_pattern(self.r, self.lanes, A()), 0)
        self.assertEqual(self.r.ctrl & 4, 4)

    def test_pps_read(self):
        v = dctx.pps_read(self.r)
        self.assertEqual(v["tx0"]["word"], 123)
        self.assertEqual(v["tx1"]["n"], 3)


class FakePod(object):
    """A pod whose loopback is error-free for some SYSREF_DELAY values."""
    def __init__(self):
        self.delay = 100
        self.repeated_start = True

    def check_id(self):
        return podi2c.POD_ID

    def status_text(self, st=None):
        return "PLL locked, outputs enabled"

    def read(self, name):
        return {"STATUS": 0x1F, "SYSREF_DELAY": self.delay}[name]

    def write(self, name, value):
        assert name == "SYSREF_DELAY" and 0 <= value <= 200
        self.delay = value

    def set_output_enable(self, on):
        pass


class FakeLoopLane(object):
    def __init__(self, n, pod, windows):
        self.n, self.pod, self.windows = n, pod, windows

    def good(self):
        return any(a <= self.pod.delay <= b for a, b in self.windows)

    def lb_relock(self):
        pass

    def lb_clear(self):
        pass

    def wait_lock(self, timeout):
        return True

    def lb(self):
        g = self.good()
        return {"locked": 1, "unlocked_since_clear": 0, "words": 1000, "err_bits": 0 if g else 57,
                "align": 1000 + self.pod.delay // 40}


class EyeSearchRun(unittest.TestCase):
    def test_whole_search_sets_the_middle_of_the_common_window(self):
        import io
        pod = FakePod()
        lanes = [FakeLoopLane(0, pod, [(40, 56), (110, 127)]), FakeLoopLane(1, pod, [(44, 60), (112, 125)])]

        class R(object):
            def rd(self, off):
                return 0x10                     # STATUS: TX_EN high
        old = (dctx.open_design, podi2c.Pod, sys.argv, sys.stdout, sys.stderr)
        try:
            dctx.open_design = lambda args: (R(), lanes)
            podi2c.Pod = lambda bus, addr: pod
            sys.argv = ["eye_search.py", "--dwell", "0", "--settle", "0", "--verify", "0", "--no-preflight"]
            sys.stdout = io.StringIO()
            sys.stderr = io.StringIO()
            rc = eye_search.main()
            text = sys.stdout.getvalue()
        finally:
            dctx.open_design, podi2c.Pod, sys.argv, sys.stdout, sys.stderr = old
        self.assertEqual(rc, 0)
        self.assertEqual(pod.delay, 118)        # 112-125 (14 steps) beats 44-56 (13 steps)
        self.assertIn("112-125 (14 steps", text)



class TestRefmon(unittest.TestCase):
    """round seven: REF_MON's decoding (rtl/refmon_trig.v; tb/tb_refmon_trig.v tests the RTL)."""
    def test_fmt_refmon(self):
        import dctx
        self.assertIn("+100 ppb", dctx.fmt_refmon(10e6, 10000001, True, True))           # a lab 10 MHz
        self.assertIn("+8 ppb", dctx.fmt_refmon(125e6, 125000001, True, True))           # the drone's 125 MHz
        self.assertIn("absent", dctx.fmt_refmon(0, 0, False, True))
        self.assertIn("no PPS", dctx.fmt_refmon(10e6, 0, True, False))
        self.assertEqual(dctx.TRIG_SOURCES["pps"], 2)

class LanePolarity(unittest.TestCase):
    """The pod swaps each lane's P and N (2026-11-26): the GTP's TXPOLARITY and RXPOLARITY must be set, in the
    bitstream's reset value and by `start`."""
    def test_reset_value_sets_both(self):
        import re
        src = open(os.path.join(HERE, "..", "rtl", "dctx_top.v")).read()
        m = re.search(r"localparam \[31:0\] GT_CTRL_RESET = 32'h([0-9A-Fa-f_]+);", src)
        v = int(m.group(1).replace("_", ""), 16)
        for name, (lsb, width) in (("txpolarity", dctx.GT_FIELDS["txpolarity"]),
                                   ("rxpolarity", dctx.GT_FIELDS["rxpolarity"])):
            self.assertEqual((v >> lsb) & 1, dctx.POD_POLARITY[name], name)
        self.assertEqual((v >> 16) & 0xF, 8)                     # TXDIFFCTRL unchanged

    def test_start_sets_both(self):
        class L(object):
            def __init__(self):
                self.f = {}

            def gt(self, **fields):
                self.f.update(fields)
        lanes = [L(), L()]
        dctx.set_pod_polarity(lanes)
        for l in lanes:
            self.assertEqual(l.f, {"txpolarity": 1, "rxpolarity": 1})


class FakeMeter(FakePatternRegs):
    """rtl/start_meter.v and the four copies of the pattern memories as rtl/dctx_top.v has them; no lanes behind them (the whole
    of it, on the real gateware, is tb/top_places.py)."""

    def __init__(self, at, ppm=20.0, dead=(), frame=True):
        FakePatternRegs.__init__(self)
        self.at, self.per, self.dead, self.frame = at, 400 * (1 + ppm * 1e-6), dead, frame       # places in bits, samples a frame
        self.t, self.n0, self.lat, self.place, self.sel = 0.0, 4294960000, None, 0, 0
        self.copies = [{} for _ in range(4)]

    def sleep(self, s):
        self.t += s

    def time(self):
        return self.t

    def rd(self, off):
        if off == dctx.INFO:
            return 3 << 24
        if off == dctx.PLACE:
            return self.place
        if off == dctx.METER:
            self.t += 1e-3
            return 0 if self.frame else 1
        if off == dctx.PAT_DATA:
            v = self.copies[self.sel >> 16 & 3].get(self.sel & 0x7FF, 0)
            self.sel = self.sel & ~0x7FF | (self.sel + 1) & 0x7FF
            return v
        if dctx.METER_FRAMES <= off < dctx.METER_CH + 0x40:
            n = int(self.t * 125e6 / self.per)
            if off == dctx.METER_FRAMES:
                return (self.n0 + n) & 0xFFFFFFFF
            if off == dctx.METER_T:
                return (self.n0 * 400 + int(n * self.per)) & 0xFFFFFFFF
            c, what = (off - dctx.METER_CH) >> 4, off & 0xF
            if c in self.dead:
                return 5
            k = [(self.at[c] / 12000.0 * self.per + h * self.per) % self.per for h in (0, 0.5)]    # the rise and the fall
            return int({0: k[0] * n, 4: k[1] * n, 8: 2 * n}[what] + 4294900000) & 0xFFFFFFFF
        return FakePatternRegs.rd(self, off)

    def wr(self, off, val):
        if off == dctx.PAT_ADDR:
            self.sel = val
        elif off == dctx.PLACE:
            self.place = val
        elif off == dctx.PAT_DATA:
            for c in range(4):
                if not self.sel >> (12 + c) & 1:
                    self.copies[c][self.sel & 0x7FF] = val
            self.sel = self.sel & ~0x7FF | (self.sel + 1) & 0x7FF
        else:
            FakePatternRegs.wr(self, off, val)


class Places(unittest.TestCase):
    def setUp(self):
        self.time = dctx.time

    def tearDown(self):
        dctx.time = self.time

    def starts(self, *a, **k):
        r = dctx.time = FakeMeter(*a, **k)
        return dctx.read_starts(r)

    def test_a_place_anywhere_reads_right(self):
        # near the frame's beginning, its middle and its end, across the counters' turn at 2^32
        for x in (0.0, 0.3, 5999.7, 1500.0, 3000.0, 4500.4, 2999.9):
            for y in self.starts([x, x + 6000, x, x]):
                self.assertLess(abs(dctx.signed(y - x, dp.BITS)), 0.05)

    def test_it_waits_for_the_slip(self):
        r = dctx.time = FakeMeter([0, 0, 0, 0], ppm=20.0)
        dctx.read_starts(r)
        quick = r.t
        r = dctx.time = FakeMeter([0, 0, 0, 0], ppm=0.5)
        dctx.read_starts(r)
        self.assertLess(quick, 0.1)
        self.assertGreater(r.t, 0.9)

    def test_clocks_too_close_to_a_whole_ratio_are_refused(self):
        with self.assertRaisesRegex(dctx.PlaceError, "whole ratio"):
            self.starts([0, 0, 0, 0], ppm=0.02)

    def test_a_wrong_clock_is_refused(self):
        for ppm in (500.0, -500.0, -62500.0):
            with self.assertRaisesRegex(dctx.PlaceError, "off their ratio"):
                self.starts([0, 0, 0, 0], ppm=ppm)

    def test_a_dead_clock(self):
        self.assertEqual([x is None for x in self.starts([0, 8, 0, 0], dead=(1,))], [False, True, False, False])
        with self.assertRaisesRegex(dctx.PlaceError, "P2C_CLK"):
            self.starts([0, 0, 0, 0], frame=False)

    def test_turn(self):
        bits = dp.prbs15_bits(0x2222)
        self.assertEqual(dp.turn(bits, 4)[4:], bits[:-4])
        self.assertEqual(dp.turn(dp.turn(bits, 4), dp.BITS - 4), bits)
        self.assertEqual(dp.turn(bits, 0), bits)
        self.assertEqual(dp.period(bits), dp.BITS)
        self.assertEqual(dp.period(dp.prbs15_bits(0x0F0F, 3000) * 2), 3000)

    def test_load_turns_what_is_sent_only(self):
        r = FakeMeter([0, 0, 0, 0])
        r.place = dctx.PLACE_OK | (8 << 16) | (dp.BITS - 4)
        bits = dp.prbs15_bits(0x2222)
        self.assertEqual(dctx.load_pattern(r, 0, bits), 1)
        self.assertEqual([dctx.read_copy(r, c, 0, 1) for c in range(4)], [dp.turn(bits, -4), dp.turn(bits, 8), bits, bits])
        dctx.load_pattern(r, 1, bits)
        self.assertEqual([dctx.read_copy(r, c, 1, 1) for c in (1, 3)], [dp.turn(bits, 8), bits])
        self.assertEqual(r.sel, 0)                      # a write by hand goes to every copy again

    def test_load_with_the_places_unknown_turns_nothing(self):
        r = FakeMeter([0, 0, 0, 0])
        bits = dp.prbs15_bits(0x2222)
        dctx.load_pattern(r, 0, bits)
        self.assertEqual([dctx.read_copy(r, c, 0, 1) for c in range(4)], [bits] * 4)
        self.assertIn("UNKNOWN", dctx.places_text(r))

    def test_an_older_bitstream_says_so_and_goes_on(self):
        r = FakeDesign()                                # version 1
        self.assertIn("cannot measure", dctx.places_text(r))
        with self.assertRaisesRegex(dctx.PlaceError, "version 1"):
            dctx.place_patterns(r, [])


class FakeLoss(FakeMeter):
    """rtl/mem_gate.v's marks: STATUS[11] a lost reference, [13] a lost transmit clock, [12] no transmitter reset since, [1] still
    away; CTRL[8] the word that opens. STATUS[14] rises with either mark and holds TX_EN, [4], low until CTRL[9]."""
    asked = False                       # TX_EN's request

    def __init__(self, st=0, **k):
        FakeMeter.__init__(self, [0, 0, 0, 0], **k)
        self.st, self.words, self.outs = st | (dctx.ST_MUTE if st & dctx.ST_LOST else 0), 0, 0
        for p, x in ((0, 0x7FFF), (1, 0x1234)):
            for bank in (0, 1):
                dctx.write_copies(self, p, bank, 0, dp.pack(dp.prbs15_bits(x)))

    def rd(self, off):
        if off == dctx.STATUS:
            return self.st | (0x10 if self.asked and not self.st & dctx.ST_MUTE else 0)
        return FakeMeter.rd(self, off)

    def wr(self, off, val):
        if off == dctx.CTRL:
            if val & 1:
                self.st &= ~dctx.ST_LOST_NO_RESET
            if val & dctx.CTRL_COMPARED:
                self.words += 1
                if not self.st & (dctx.ST_LOST_NO_RESET | dctx.ST_REF_AWAY):
                    self.st &= ~dctx.ST_LOST
            elif val & dctx.CTRL_LET_OUT:           # in the write that also opens it would come too early
                self.outs += 1
                if not self.st & dctx.ST_LOST:
                    self.st &= ~dctx.ST_MUTE
        else:
            FakeMeter.wr(self, off, val)


class LostReference(unittest.TestCase):
    LOST = dctx.ST_LOST_REF | dctx.ST_LOST_NO_RESET

    def setUp(self):
        self.time = dctx.time

    def tearDown(self):
        dctx.time = self.time

    def regs(self, *a, **k):
        r = dctx.time = FakeLoss(*a, **k)
        return r

    def test_bits_match_the_rtl(self):
        import re
        with open(os.path.join(HERE, "..", "rtl", "dctx_top.v")) as fh:
            src = fh.read()
        fields = [x.strip() for x in re.search(r"8'h0C: rd_data = \{(.*?)\};", src, re.S).group(1).split(",")]
        self.assertEqual(fields[:4], ["17'd0", "mem_mute", "mem_lost_tx", "mem_stale"])
        self.assertEqual((dctx.ST_MUTE, dctx.ST_LOST_TX, dctx.ST_LOST_NO_RESET, dctx.ST_LOST_REF), (1 << 14, 1 << 13, 1 << 12, 1 << 11))
        self.assertEqual(fields[-2:], ["mmcm_st[0]", "pll_st[1:0]"])
        self.assertEqual((dctx.ST_P2C, dctx.ST_REF_AWAY), (1 << 2, 1 << 1))
        self.assertIn("p_lost_clr <= wr_data[8]", re.search(r"8'h08: begin(.*?)end", src).group(1))
        self.assertIn("p_let_out <= wr_data[9]", re.search(r"8'h08: begin(.*?)end", src).group(1))
        self.assertEqual((dctx.CTRL_COMPARED, dctx.CTRL_LET_OUT), (1 << 8, 1 << 9))
        self.assertIn("tx_en_q <= r_tx_en & (r_tx_force | (tx_ready & ~mem_mute));", src)

    def test_nothing_lost_nothing_said_nothing_written(self):
        r = self.regs(0x32D)
        self.assertIsNone(dctx.loss_text(r))
        dctx.open_after_loss(r)
        self.assertEqual(r.words, 0)

    def test_what_it_says(self):
        self.assertIn("still away", dctx.loss_text(self.regs(self.LOST | dctx.ST_REF_AWAY)))
        self.assertIn("came back", dctx.loss_text(self.regs(self.LOST)))
        self.assertIn("`dctx.py start`", dctx.loss_text(self.regs(self.LOST)))
        self.assertIn("`dctx.py place`", dctx.loss_text(self.regs(dctx.ST_LOST)))
        self.assertIn("NO PATTERN IS SENT: the reference went away", dctx.places_text(self.regs(self.LOST)))

    def test_the_two_marks_are_told_apart(self):
        tx = dctx.ST_LOST_TX | dctx.ST_LOST_NO_RESET
        for st, says in ((tx, "a transmit clock LOST ITS LOCK while the reference was there"), (tx | self.LOST, "the reference WENT AWAY and came back"),
                         (self.LOST, "the reference WENT AWAY and came back")):
            self.assertTrue(dctx.loss_text(self.regs(st)).startswith(says), says)
        r = self.regs(tx)
        self.assertIn("NO PATTERN IS SENT: a transmit clock lost its lock", dctx.places_text(r))
        with self.assertRaisesRegex(dctx.PlaceError, "a transmit clock lost its lock and .* not been reset"):
            dctx.place_patterns(r, [])
        r.wr(dctx.CTRL, 1)
        dctx.open_after_loss(r)
        self.assertIsNone(dctx.loss_text(r))

    def test_tx_en_stays_low_until_the_second_word(self):
        r = self.regs(self.LOST)
        r.asked = True
        self.assertFalse(r.rd(dctx.STATUS) & 0x10)
        with self.assertRaisesRegex(dctx.PlaceError, "lost again: TX_EN stays low"):
            dctx.let_out(r)                         # a mark stands
        r.wr(dctx.CTRL, 1)
        dctx.open_after_loss(r)
        self.assertFalse(r.rd(dctx.STATUS) & 0x10)
        dctx.let_out(r)
        self.assertTrue(r.rd(dctx.STATUS) & 0x10)
        dctx.let_out(r)                             # nothing muted, nothing written
        self.assertEqual(r.outs, 2)

    def test_unplaced_lets_it_out_too(self):
        for st in (dctx.ST_LOST, dctx.ST_MUTE):     # after a loss; and when an earlier try had opened the memories
            r = self.regs(st)
            dctx.restart_unplaced(r)
            self.assertEqual(r.rd(dctx.STATUS) & (dctx.ST_MUTE | dctx.ST_LOST), 0)

    def test_txen_says_why_the_pin_is_low(self):
        import contextlib
        import io

        class A(object):
            state, force, pod = "on", False, False
        r, out = self.regs(self.LOST), io.StringIO()
        r.asked = True
        with contextlib.redirect_stdout(out):
            dctx.cmd_txen(r, [], A())
        self.assertIn("pin low (MUTED since a clock was lost", out.getvalue())

    def test_no_reset_no_word(self):
        r = self.regs(self.LOST)
        with self.assertRaisesRegex(dctx.PlaceError, "not been reset"):
            dctx.open_after_loss(r)
        with self.assertRaisesRegex(dctx.PlaceError, "not been reset"):
            dctx.place_patterns(r, [])
        self.assertEqual(r.words, 0)

    def test_after_a_reset_the_word_opens(self):
        r = self.regs(self.LOST)
        r.wr(dctx.CTRL, 1)
        dctx.open_after_loss(r)
        self.assertEqual((r.words, dctx.loss_text(r)), (1, None))

    def test_still_away_stays_shut(self):
        r = self.regs(dctx.ST_LOST | dctx.ST_REF_AWAY)
        with self.assertRaisesRegex(dctx.PlaceError, "stay shut"):
            dctx.open_after_loss(r)

    def test_a_damaged_copy_is_found_and_no_word_is_given(self):
        for copy, pattern, bank, plays in ((2, 0, 0, True), (3, 1, 0, True), (0, 0, 0, True), (3, 0, 1, False), (1, 1, 1, False)):
            r = self.regs(dctx.ST_LOST)
            r.copies[copy][(pattern << 10) | (bank << 9) | 20] ^= 0x4000            # one bit, as on the Brain-1
            if plays:
                with self.assertRaisesRegex(dctx.PlaceError, "pattern %d, bank %d.*load that pattern again, then `dctx.py place`" % (pattern, bank)):
                    dctx.compare_copies(r)
                with self.assertRaises(SystemExit) as e:
                    dctx.after_tx_reset(r, [], True, unplaced=True)
                self.assertIn("STAY SHUT", str(e.exception))
                self.assertEqual(r.words, 0)
            else:
                self.assertEqual(dctx.compare_copies(r)[1], ["pattern %d, bank %d" % (pattern, bank)])

    def test_turned_copies_compare_equal(self):
        r = self.regs(0)
        p = dp.prbs15_bits(0x7FFF)
        dctx.write_copies(r, 0, 0, 15 & ~1, dp.pack(dp.turn(p, 8)))
        dctx.write_copies(r, 0, 0, 15 & ~2, dp.pack(dp.turn(p, -4)))
        pats, bad = dctx.compare_copies(r)
        self.assertEqual((pats[0, 0], len(pats), bad), (p, 4, []))


class FakeFlight(FakeLoss):
    """FakeLoss with a script: things that happen at a time. Both lanes' resets end well unless `sick`."""

    def __init__(self, script=(), sick=False):
        self.script, self.sick, self.resets, self.io_writes = sorted(script, key=lambda x: x[0]), sick, [], 0
        FakeLoss.__init__(self, 0x32D)
        self.place = dctx.PLACE_OK

    def sleep(self, s):
        end = self.t + s
        while self.script and self.script[0][0] <= end:
            self.t, what = self.script[0][0], self.script.pop(0)[1]
            what(self)
        self.t = end

    def lose(self, *_):
        self.st |= dctx.ST_LOST_REF | dctx.ST_LOST_TX | dctx.ST_LOST_NO_RESET | dctx.ST_REF_AWAY | dctx.ST_MUTE
        self.place = 0

    def lose_tx(self, *_):
        self.st |= dctx.ST_LOST_TX | dctx.ST_LOST_NO_RESET | dctx.ST_MUTE
        self.place = 0

    def back(self, *_):
        self.st &= ~dctx.ST_REF_AWAY

    def wr(self, off, val):
        self.io_writes += off == dctx.IO_CTRL
        if off == dctx.CTRL:
            self.ctrl = val
            if val & 1:
                self.resets.append((self.t, bool(self.st & dctx.ST_REF_AWAY)))
                self.place = 0
        FakeLoss.wr(self, off, val)


class Watcher(unittest.TestCase):
    """dctx.py watch on scripted losses. place_patterns is the real one; only the way through the transceivers (echo_starts) is a stand-in:
    the whole of it, on the real gateware, is in tb/top_places.py."""

    class Lane(object):
        def __init__(self, r):
            self.r = r

        def status(self):
            return {"tx_fsm_done": not self.r.sick, "rx_fsm_done": not self.r.sick}

        def lb_relock(self):
            pass
        lb_clear = lb_relock

    def setUp(self):
        import io
        import shutil
        import tempfile
        self.keep = (dctx.time, dctx.echo_starts, dctx.PLACES_FILE, dctx.LOCK_FILE, sys.stdout)
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        dctx.PLACES_FILE, dctx.LOCK_FILE = self.dir + "/places.json", self.dir + "/lock"
        dctx.echo_starts = lambda regs, lanes: (dctx.read_starts(regs), [0.0, 0.0])
        self.r, self.out = None, io.StringIO()
        sys.stdout = self.out

    def tearDown(self):
        dctx.time, dctx.echo_starts, dctx.PLACES_FILE, dctx.LOCK_FILE, sys.stdout = self.keep
        if self.r:
            self.assertEqual(self.r.io_writes, 0)               # TX_EN's register is never written, in none of these

    def watch(self, script, until, sick=False, **k):
        """run() on a script of (time, method's name or function), ended by a signal's word at `until`: (exit code, its lines)"""
        s = [(t, getattr(FakeFlight, f) if isinstance(f, str) else f) for t, f in script]
        r = self.r = dctx.time = FakeFlight(s + [(until, lambda r: setattr(self.w, "stop", "SIGTERM"))], sick)
        self.w = dctx.Watch(r, [self.Lane(r), self.Lane(r)], **k)
        rc = self.w.run()
        return rc, self.out.getvalue().splitlines()

    def test_a_lost_reference_is_mended_and_logged_in_one_line(self):
        log = self.dir + "/watch.log"
        rc, out = self.watch([(10.03, "lose"), (12.0, "back")], 20, log=log)
        self.assertEqual((rc, len(out)), (0, 3), out)
        self.assertRegex(out[1], r"^20\d\d-\d\d-\d\dT\d\d:\d\d:\d\dZ  up [\d.?]+ s  THE REFERENCE WENT AWAY: no pattern for .*; in its place on both lanes: .*"
                                 r"every pattern that plays compared equal, and the memories are open again.*; try 1$")
        a, b = [float(x) for x in re.search(r"for ([\d.]+) to ([\d.]+) s;", out[1]).groups()]
        true = self.r.heard - 10.03
        self.assertTrue(a <= true + 0.006 and true <= b + 0.006 and b - a < 0.25, (a, true, b))
        self.assertEqual(self.r.st & (dctx.ST_LOST | dctx.ST_LOST_NO_RESET), 0)
        self.assertIsNotNone(dctx.known_turns(self.r))
        with open(log) as fh:
            self.assertEqual(fh.read().splitlines(), out)

    def test_tx_en_is_low_until_the_place_is_checked(self):
        good, seen = dctx.echo_starts, []

        def check(regs, lanes):
            seen.append(regs.rd(dctx.STATUS) & (0x10 | dctx.ST_LOST))
            return good(regs, lanes)
        dctx.echo_starts = check
        for asked in (True, False):
            rc, out = self.watch([(4.9, lambda r: setattr(r, "asked", asked)), (5.0, "lose"), (5.5, "back")], 20)
            self.assertEqual((rc, seen.pop(), seen), (0, 0, []))            # during the check: memories open, TX_EN low
            self.assertEqual(self.r.rd(dctx.STATUS) & (0x10 | dctx.ST_MUTE), 0x10 if asked else 0)
            self.assertGreater(self.r.heard, self.r.opened)

    def test_a_place_that_does_not_check_is_never_let_out(self):
        good, n = dctx.echo_starts, [0]

        def second(regs, lanes):
            n[0] += 1
            self.assertFalse(regs.rd(dctx.STATUS) & 0x10)
            if n[0] == 1:
                raise dctx.PlaceError("lane 0's checker does not find it")
            return good(regs, lanes)
        dctx.echo_starts = second
        rc, out = self.watch([(4.9, lambda r: setattr(r, "asked", True)), (5.0, "lose"), (5.5, "back")], 20)
        self.assertEqual((rc, n[0], self.r.outs), (0, 2, 1))
        self.assertTrue(self.r.rd(dctx.STATUS) & 0x10)
        self.assertIn("try 2", out[1])

    # ---- --reload
    A, B = dp.prbs15_bits(0x7FFF), dp.prbs15_bits(0x1234)
    FILES = [("a.txt", A), ("b.txt", B)]

    @staticmethod
    def hurt(*where):
        def f(r):
            r.lose()
            for copy, pattern, bank in where:
                r.copies[copy][(pattern << 10) | (bank << 9) | 20] ^= 0x4000
        return f

    def whole(self, r):
        return all(dctx.copies_that_hold(r, p, bank, x)[0] == ([2, 3, 0, 1] if p == 0 else [3, 1]) for p, x in ((0, self.A), (1, self.B)) for bank in (0, 1))

    def test_a_damaged_pattern_is_written_again_and_the_line_says_so(self):
        for where, says in (([(2, 0, 0)], "THE LOSS DAMAGED A PATTERN: pattern 0, bank 0, in 1 of its 4 copies, WRITTEN AGAIN from a.txt; in its place"),
                            ([(1, 1, 0)], "THE LOSS DAMAGED A PATTERN: pattern 1, bank 0, in 1 of its 2 copies, WRITTEN AGAIN from b.txt; in its place"),
                            ([(0, 0, 0), (1, 0, 0), (3, 1, 0)], "in 2 of its 4 copies, WRITTEN AGAIN from a.txt, and pattern 1, bank 0, in 1 of its 2 copies")):
            rc, out = self.watch([(5.0, self.hurt(*where)), (5.5, "back")], 20, reload=self.FILES)
            self.assertEqual((rc, len(self.r.resets)), (0, 1))
            self.assertIn(says, out[-2])
            self.assertTrue(out[-2].endswith("try 1"), out[-2])
            self.assertTrue(self.whole(self.r))
            self.assertIsNotNone(dctx.known_turns(self.r))

    def test_without_the_option_nothing_is_written(self):
        rc, out = self.watch([(5.0, self.hurt((2, 0, 0))), (5.5, "back")], 20)
        self.assertEqual((rc, self.whole(self.r)), (3, False))

    def test_an_undamaged_loss_reloads_nothing(self):
        rc, out = self.watch([(5.0, "lose"), (5.5, "back")], 20, reload=self.FILES)
        self.assertEqual(rc, 0)
        self.assertNotIn("DAMAGED", out[1])

    def test_a_pattern_that_does_not_play_is_named_and_left(self):
        rc, out = self.watch([(5.0, self.hurt((2, 0, 1))), (5.5, "back")], 20, reload=self.FILES)
        self.assertEqual((rc, self.whole(self.r)), (0, False))
        self.assertIn("The copies of pattern 0, bank 1, which does not play, differ", out[1])

    def test_once_a_loss(self):
        def again(regs, lanes):                                 # lost again during the check, and damaged again
            if not regs.outs and not again.n:
                again.n = 1
                self.hurt((3, 0, 0))(regs)
                regs.script.insert(0, (regs.t + 0.1, FakeFlight.back))
                raise dctx.PlaceError("lost")
            return good(regs, lanes)
        good, again.n = dctx.echo_starts, 0
        dctx.echo_starts = again
        rc, out = self.watch([(5.0, self.hurt((2, 0, 0))), (5.5, "back")], 50, reload=self.FILES)
        self.assertEqual(rc, 3)
        self.assertRegex(out[-1], "GAVE UP after 1 try: the reference went away; the loss damaged a pattern: pattern 0, bank 0, .* WRITTEN AGAIN from a.txt; "
                                  "and then: the copies of pattern 0, bank 0, differ")
        dctx.echo_starts = good                                 # another loss, another damage: mended again
        rc, out = self.watch([(5.0, self.hurt((2, 0, 0))), (5.5, "back"), (15, self.hurt((0, 0, 0))), (15.5, "back")], 30, reload=self.FILES)
        self.assertEqual((rc, sum("WRITTEN AGAIN" in x for x in out[-3:])), (0, 2))

    def test_a_file_that_is_not_the_pattern_is_not_written(self):
        other = [("c.txt", dp.prbs15_bits(0x0777)), ("b.txt", self.B)]
        rc, out = self.watch([(5.0, self.hurt((2, 0, 0))), (5.5, "back")], 20, reload=other)
        self.assertEqual((rc, self.r.words), (3, 0))
        self.assertIn("none of them holds what c.txt holds, so it was not loaded", out[-1])
        self.assertEqual(dctx.copies_that_hold(self.r, 0, 0, self.A)[0], [3, 0, 1])

    def test_reload_unplaced(self):
        rc, out = self.watch([(5.0, self.hurt((2, 0, 0))), (5.5, "back")], 20, reload=self.FILES, unplaced=True)
        self.assertEqual((rc, self.whole(self.r)), (0, True))
        self.assertIn("WRITTEN AGAIN from a.txt; before, the reference went away", out[1])

    def test_the_files_are_looked_at_before_it_begins(self):
        import signal
        names = [self.dir + "/" + x for x in ("a", "b", "short")]
        for name, x in zip(names, (self.A, self.B, self.A[:3000])):
            with open(name, "w") as fh:
                fh.write(x)
        keep = [(s, signal.getsignal(s)) for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)]

        class A(object):
            every, steady, tries, unplaced, log = 0.2, 0.25, 5, False, None
        r = self.r = dctx.time = FakeFlight([(5.0, self.hurt((2, 0, 0))), (5.5, FakeFlight.back), (9, lambda r: os.kill(os.getpid(), signal.SIGTERM))])
        try:
            for files, why in (((names[1], names[0]), "b is not what pattern 0 plays now .bank 0."), ((names[0], names[2]), "holds 3000 bits"),
                               ((names[0], self.dir + "/none"), "No such file")):
                A.reload = files
                with self.assertRaisesRegex(SystemExit, "--reload: .*" + why):
                    dctx.cmd_watch(r, [], A())
            A.reload = names[:2]
            self.assertEqual(dctx.cmd_watch(r, [self.Lane(r), self.Lane(r)], A()), 0)
        finally:
            for s, h in keep:
                signal.signal(s, h)
        out = self.out.getvalue().splitlines()
        self.assertIn("a damaged pattern will be written again from a or b", out[0])
        self.assertIn("WRITTEN AGAIN from a;", out[1])

    def test_no_reset_before_the_reference_is_back_and_steady(self):
        flaps = [(10.0, "lose"), (11.0, "back"), (11.1, "lose"), (11.3, "back"), (11.5, "lose"), (12.0, "back")]
        rc, out = self.watch(flaps, 20)
        self.assertEqual(len(self.r.resets), 1)
        self.assertTrue(12.25 <= self.r.resets[0][0] < 12.35, self.r.resets)
        self.assertEqual(sum("WENT AWAY" in x for x in out), 1)

    def test_a_transmit_clock_is_told_from_a_reference(self):
        rc, out = self.watch([(10.0, "lose_tx"), (15.0, "lose"), (15.5, "back")], 20)
        self.assertEqual([re.search(r"s  ([A-Z ]+): no pattern", x).group(1) for x in out[1:3]], ["A TRANSMIT CLOCK LOST ITS LOCK", "THE REFERENCE WENT AWAY"])
        self.assertIn("Before, a transmit clock lost its lock: every pattern that plays compared equal", out[1])

    def test_it_gives_up_and_says_so(self):
        for tries in (1, 3):
            rc, out = self.watch([(5.0, "lose"), (5.5, "back")], 100, sick=True, tries=tries)
            self.assertEqual((rc, len(self.r.resets)), (3, tries))
            self.assertRegex(out[-1], r"GAVE UP after %d tr.*reset did not finish.*NO PATTERN IS SENT since" % tries)
            self.assertTrue(self.r.st & dctx.ST_LOST and self.r.words == 0)         # the memories are still shut

    def test_a_damaged_pattern_is_not_tried_again(self):
        def hurt(r):
            r.lose()
            r.copies[2][20] ^= 0x4000
        rc, out = self.watch([(5.0, hurt), (5.5, "back")], 100)
        self.assertEqual((rc, len(self.r.resets), self.r.words), (3, 1, 0))
        self.assertRegex(out[-1], "GAVE UP after 1 try: .*copies of pattern 0, bank 0, differ: load that pattern again")

    def test_a_damaged_pattern_that_does_not_play_is_named(self):
        def hurt(r):
            r.lose()
            r.copies[3][(1 << 10) | (1 << 9) | 20] ^= 0x4000
        rc, out = self.watch([(5.0, hurt), (5.5, "back")], 20)
        self.assertEqual(rc, 0)
        self.assertIn("The copies of pattern 1, bank 1, which does not play, differ", out[1])

    def test_no_pattern_rather_than_one_at_an_unknown_place(self):
        def bad(regs, lanes):
            raise dctx.PlaceError("lane 1's checker does not find it")
        dctx.echo_starts = bad                                  # fails after the memories have opened
        rc, out = self.watch([(5.0, "lose"), (5.5, "back")], 100, tries=2)
        self.assertEqual((rc, self.r.words), (3, 1))            # one word: the second try found no loss, and was made all the same
        self.assertEqual(self.r.ctrl & 1, 1)
        self.assertRegex(out[-1], "GAVE UP after 2 tries: .*held in reset")

    def test_a_loss_during_a_try_is_not_a_failure(self):
        good, n = dctx.echo_starts, [0]

        def again(regs, lanes):
            n[0] += 1
            if n[0] < 4:
                regs.lose()
                regs.script.insert(0, (regs.t + 0.1, FakeFlight.back))
                raise dctx.PlaceError("lost")
            return good(regs, lanes)
        dctx.echo_starts = again
        rc, out = self.watch([(5.0, "lose"), (5.5, "back")], 50, tries=1)
        self.assertEqual(rc, 0)
        self.assertRegex(out[1], "try 1, and lost 3 more times meanwhile$")

    def test_somebody_else_was_quicker(self):
        def other(r):
            r.wr(dctx.CTRL, 1)
            r.wr(dctx.CTRL, dctx.CTRL_COMPARED)
            r.place = dctx.PLACE_OK
        rc, out = self.watch([(5.0, "lose"), (6.0, "back"), (6.1, other)], 20)
        self.assertEqual(len(self.r.resets), 1)
        self.assertIn("somebody else has started the patterns again", out[1])

    def test_it_waits_for_a_command_by_hand(self):
        other = dctx.OnlyOne()
        self.assertTrue(other.take())
        self.assertFalse(dctx.OnlyOne().take())
        rc, out = self.watch([(5.0, "lose"), (5.5, "back"), (9.0, lambda r: other.give())], 20)
        self.assertEqual(rc, 0)
        self.assertGreaterEqual(self.r.resets[0][0], 9.0)

    def test_a_long_loss_is_reported_while_it_lasts_and_a_signal_ends_it(self):
        rc, out = self.watch([(5.0, "lose")], 150)
        self.assertEqual((rc, len(out), self.r.resets), (0, 4, []))
        self.assertRegex(out[1], "still waiting for the reference, no pattern for 10 s so far")
        self.assertRegex(out[2], "no pattern for 100 s so far")
        self.assertRegex(out[3], "stopped by SIGTERM; NO PATTERN IS SENT")

    def test_places_lost_without_a_clock_are_said_once_and_left_alone(self):
        rc, out = self.watch([(5.0, lambda r: setattr(r, "place", 0))], 30)
        self.assertEqual((rc, len(out), self.r.resets), (0, 3, []))
        self.assertIn("PLACES UNKNOWN, and no clock loss is noted", out[1])

    def test_a_loss_from_before_it_began(self):
        rc, out = self.watch([(0.0, "lose"), (0.1, "back")], 10)
        self.w.stop = None
        r = self.r = dctx.time = FakeFlight([(10, lambda r: setattr(self.w, "stop", "SIGINT"))])
        r.lose()
        r.back()
        self.w = dctx.Watch(r, [self.Lane(r), self.Lane(r)])
        self.w.run()
        self.assertIn("no pattern for more than ", self.out.getvalue().splitlines()[-2])

    def test_signals_end_it_cleanly_and_a_try_is_finished_first(self):
        import signal
        keep = [(s, signal.getsignal(s)) for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)]

        class A(object):
            every, steady, tries, unplaced, log, reload = 0.2, 0.25, 5, False, None, None
        try:
            for sig, name in ((signal.SIGINT, "SIGINT"), (signal.SIGTERM, "SIGTERM")):
                good = dctx.echo_starts

                def during(regs, lanes):                        # in the middle of a try
                    os.kill(os.getpid(), sig)
                    return good(regs, lanes)
                dctx.echo_starts = during
                r = self.r = dctx.time = FakeFlight([(5.0, FakeFlight.lose), (5.5, FakeFlight.back)])
                self.assertEqual(dctx.cmd_watch(r, [self.Lane(r), self.Lane(r)], A()), 0)
                dctx.echo_starts = good
                out = self.out.getvalue().splitlines()
                self.assertIn("in its place on both lanes", out[-2])
                self.assertTrue(out[-1].endswith("stopped by " + name), out[-1])
                self.assertIsNotNone(dctx.known_turns(r))
        finally:
            for s, h in keep:
                signal.signal(s, h)

    def test_one_watcher_and_only_on_a_bitstream_that_notices(self):
        one = dctx.OnlyOne(name=".watch")
        one.take()
        r = self.r = dctx.time = FakeFlight()

        class A(object):
            every, steady, tries, unplaced, log, reload = 0.2, 0.25, 5, False, None, None
        import signal
        keep = [(s, signal.getsignal(s)) for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)]
        try:
            with self.assertRaisesRegex(SystemExit, "another `dctx.py watch`"):
                dctx.cmd_watch(r, [], A())
        finally:
            one.give()
            for s, h in keep:
                signal.signal(s, h)
        with self.assertRaisesRegex(SystemExit, "version 1"):
            dctx.cmd_watch(FakeDesign(), [], A())


class IoCtrl(unittest.TestCase):
    """IO_CTRL holds TX_EN [0], its override [1], S_RX_SEL [16] and S_GNSS_EN [17]. Every writer must change only its
    own bits: `txen` and eye_search.py once wrote the whole register and cleared S_RX_SEL and S_GNSS_EN (2026-12-01)."""
    RX_GNSS = dctx.IO_RX_SEL | dctx.IO_GNSS_EN
    loss = staticmethod(lambda: 0)                      # STATUS bits of a lost reference

    def setUp(self):
        import io
        self.out = io.StringIO()
        self._stdout = sys.stdout
        sys.stdout = self.out
        self.r = FakeDesign()
        self.lanes = [dctx.Lane(self.r, 0), dctx.Lane(self.r, 1)]

    def tearDown(self):
        sys.stdout = self._stdout

    def io_writes(self):
        return [v for off, v in self.r.log if off == dctx.IO_CTRL]

    def test_bits_match_the_rtl(self):
        import re
        with open(os.path.join(HERE, "..", "rtl", "dctx_top.v")) as fh:
            src = fh.read()
        dec = re.search(r"8'h10: begin(.*?)end", src, re.S).group(1)
        bit = dict((n, int(b)) for n, b in re.findall(r"(\w+)\s*<=\s*wr_data\[(\d+)\]", dec))
        self.assertEqual(bit, {"r_tx_en": 0, "r_tx_force": 1, "p_alert_clr": 8, "r_rx_sel": 16, "r_gnss_en": 17})
        for name, mask in (("r_tx_en", dctx.IO_TX_EN), ("r_tx_force", dctx.IO_TX_FORCE),
                           ("p_alert_clr", dctx.IO_ALERT_CLR), ("r_rx_sel", dctx.IO_RX_SEL),
                           ("r_gnss_en", dctx.IO_GNSS_EN)):
            self.assertEqual(1 << bit[name], mask, name)
        # the readback: what a read-modify-write gets back, the fake's model of it, and no pulse bit in it
        rd = re.search(r"8'h10: rd_data = \{([^}]*)\};", src).group(1)
        pos, back = 32, {}
        for f in [x.strip() for x in rd.split(",")]:
            m = re.match(r"(\d+)'d0$", f)
            pos -= int(m.group(1)) if m else 1
            if not m:
                back[f] = pos
        self.assertEqual(pos, 0)
        self.assertEqual(back, {"r_gnss_en": 17, "r_rx_sel": 16, "r_tx_force": 1, "r_tx_en": 0})
        self.assertEqual(sum(1 << b for b in back.values()), FakeDesign.IO_RW)
        self.assertFalse(FakeDesign.IO_RW & dctx.IO_PULSES)

    def test_txen_keeps_s2_and_s3(self):
        class A(object):
            state, force, pod = "on", False, False
        for start in (self.RX_GNSS, dctx.IO_RX_SEL, dctx.IO_GNSS_EN, 0):
            self.r.ioc = start
            A.state, A.force = "on", False
            dctx.cmd_txen(self.r, self.lanes, A())
            self.assertEqual(self.r.ioc, start | dctx.IO_TX_EN)
            A.force = True
            dctx.cmd_txen(self.r, self.lanes, A())
            self.assertEqual(self.r.ioc, start | dctx.IO_TX_EN | dctx.IO_TX_FORCE)
            A.state, A.force = "off", False
            dctx.cmd_txen(self.r, self.lanes, A())
            self.assertEqual(self.r.ioc, start)
        self.assertTrue(all(v & self.RX_GNSS == self.RX_GNSS for v in self.io_writes()[:3]))

    def test_no_write_repeats_the_alert_pulse(self):
        rd = self.r.rd
        self.r.rd = lambda off: rd(off) | (dctx.IO_ALERT_CLR if off == dctx.IO_CTRL else 0)   # even if it read 1
        dctx.fpga_tx_en(self.r, True)
        dctx.io_ctrl_update(self.r, dctx.IO_GNSS_EN, dctx.IO_GNSS_EN)
        self.assertEqual(self.r.alert_clears, 0)
        self.assertEqual(self.r.ioc, dctx.IO_TX_EN | dctx.IO_GNSS_EN)

    def run_eye_search(self, argv):
        import io
        pod = FakePod()
        lanes = [FakeLoopLane(0, pod, [(40, 56)]), FakeLoopLane(1, pod, [(44, 60)])]
        r = self.r
        rd = r.rd
        r.rd = lambda off: (0x10 if r.ioc & dctx.IO_TX_EN else 0) | self.loss() if off == dctx.STATUS else rd(off)
        old = (dctx.open_design, podi2c.Pod, sys.argv, sys.stdout, sys.stderr)
        try:
            dctx.open_design = lambda args: (r, lanes)
            podi2c.Pod = lambda bus, addr: pod
            sys.argv = ["eye_search.py", "--dwell", "0", "--settle", "0", "--verify", "0", "--no-preflight"] + argv
            sys.stdout = io.StringIO()
            sys.stderr = io.StringIO()
            rc = eye_search.main()
        finally:
            dctx.open_design, podi2c.Pod, sys.argv, sys.stdout, sys.stderr = old
        return rc, pod

    def test_eye_search_enable_keeps_s2_and_s3(self):
        self.r.ioc = dctx.IO_GNSS_EN              # the LNAs on, the muxes on the loopback: the search may run
        rc, pod = self.run_eye_search(["--enable"])
        self.assertEqual(rc, 0)
        self.assertEqual(pod.delay, 50)
        self.assertEqual(self.r.ioc, dctx.IO_GNSS_EN | dctx.IO_TX_EN)
        self.assertEqual(self.io_writes(), [dctx.IO_GNSS_EN | dctx.IO_TX_EN])

    def test_eye_search_refuses_on_the_samplers(self):
        self.r.ioc = self.RX_GNSS
        with self.assertRaises(SystemExit) as e:
            self.run_eye_search(["--enable"])
        self.assertIn("rxsel loopback", str(e.exception))
        self.assertEqual(self.io_writes(), [])
        self.assertEqual(self.r.ioc, self.RX_GNSS)

    def test_eye_search_stops_when_the_reference_goes_away(self):
        for after, words in ((0, "clock loss: the reference WENT AWAY"), (9, "set back to")):
            n, self.r.ioc = [0], dctx.IO_TX_EN

            def loss():                                 # from some reading of STATUS on
                n[0] += 1
                return dctx.ST_LOST_REF | dctx.ST_LOST_NO_RESET if n[0] > after else 0
            self.loss = loss
            with self.assertRaises(SystemExit) as e:
                self.run_eye_search(["--enable"])
            self.assertIn(words, str(e.exception))
            self.assertIn("`dctx.py start`", str(e.exception))

    def test_rxsel_gnss_lnas_first_then_the_muxes_then_an_rx_reset(self):
        class A(object):
            mode, no_gnss_en = "gnss", False
        self.r.ioc = dctx.IO_TX_EN
        self.assertEqual(dctx.cmd_rxsel(self.r, self.lanes, A()), 0)
        self.assertEqual(self.io_writes(), [dctx.IO_TX_EN | dctx.IO_GNSS_EN,
                                            dctx.IO_TX_EN | dctx.IO_GNSS_EN | dctx.IO_RX_SEL])
        ctrl = [v for off, v in self.r.log if off == dctx.CTRL]
        self.assertEqual(ctrl, [2, 0])            # RX soft reset alone: the TX side is never reset
        last_io = max(i for i, (off, v) in enumerate(self.r.log) if off == dctx.IO_CTRL)
        first_ctrl = min(i for i, (off, v) in enumerate(self.r.log) if off == dctx.CTRL)
        self.assertLess(last_io, first_ctrl)      # the reset follows the switch
        self.assertIn("RX muxes (S9) : GNSS samplers", self.out.getvalue())

    def test_rxsel_gnss_without_the_lnas(self):
        class A(object):
            mode, no_gnss_en = "gnss", True
        dctx.cmd_rxsel(self.r, self.lanes, A())
        self.assertEqual(self.r.ioc, dctx.IO_RX_SEL)

    def test_rxsel_loopback_keeps_gnss_en_and_tx_en_and_reacquires(self):
        class A(object):
            mode, no_gnss_en = "loopback", False
        self.r.ioc = self.RX_GNSS | dctx.IO_TX_EN
        self.assertEqual(dctx.cmd_rxsel(self.r, self.lanes, A()), 0)
        self.assertEqual(self.r.ioc, dctx.IO_GNSS_EN | dctx.IO_TX_EN)
        self.assertEqual([v for off, v in self.r.log if off == dctx.CTRL], [2, 0])
        lb = [(off, v) for off, v in self.r.log if off in (0x110, 0x210)]
        self.assertEqual(lb, [(0x110, 0x11), (0x210, 0x11), (0x110, 0x21), (0x210, 0x21)])   # search again, clear

    def test_gnss_on_off_keeps_rx_sel_and_tx_en(self):
        class A(object):
            state, pod = "on", False
        self.r.ioc = dctx.IO_RX_SEL | dctx.IO_TX_EN
        dctx.cmd_gnss(self.r, self.lanes, A())
        self.assertEqual(self.r.ioc, self.RX_GNSS | dctx.IO_TX_EN)
        A.state = "off"
        dctx.cmd_gnss(self.r, self.lanes, A())
        self.assertEqual(self.r.ioc, dctx.IO_RX_SEL | dctx.IO_TX_EN)
        self.assertIn("only its injection", self.out.getvalue())

    def test_a_bitstream_without_rx_sel_gnss_en_is_caught(self):
        rd = self.r.rd
        self.r.rd = lambda off: rd(off) & ~self.RX_GNSS if off == dctx.IO_CTRL else rd(off)   # the 2026-11-22 build

        class A(object):
            state, pod, mode, no_gnss_en = "on", False, "gnss", False
        with self.assertRaises(SystemExit):
            dctx.cmd_gnss(self.r, self.lanes, A())
        with self.assertRaises(SystemExit):
            dctx.cmd_rxsel(self.r, self.lanes, A())

    def test_info_shows_rx_sel_and_gnss_en(self):
        class A(object):
            pass
        self.r.ioc = self.RX_GNSS
        dctx.cmd_info(self.r, self.lanes, A())
        self.assertIn("RX muxes (S9) : GNSS samplers", self.out.getvalue())
        self.assertIn("GNSS LNAs (S7): on", self.out.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=1)
