#!/usr/bin/env python3
"""test_sw.py - tests of the Linux tools that need no hardware.

    python3 sw/test_sw.py

Covers the pattern format, the eye search's choice of window, the pod's I2C
byte layout, the band select against a model of the pMCU's BAND register, and
dctx.load_pattern against a model of the pattern registers.
"""
import os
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
        self.reads = []

    def read_sub(self, sub, n):
        off = ((bytearray(sub)[0] << 8) | bytearray(sub)[1]) - podi2c.POD_BASE
        self.reads.append((off, n))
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

    def __init__(self):
        FakePatternRegs.__init__(self)
        self.lb = {0x100: 1, 0x200: 1}
        self.ioc = 0
        self.pps_seq = 3

    def cnt(self, hz):
        return int(hz * self.GATE / 125e6)

    freq = dctx.Regs.__dict__["freq"]

    def rd(self, off):
        g = {dctx.ID: dctx.EXPECTED_ID, dctx.INFO: (1 << 24) | (1 << 23) | (1 << 20) | (1 << 16) | 3750,
             dctx.STATUS: 0x31D | 0x20, dctx.IO_CTRL: self.ioc, dctx.ALERT_COUNT: 2,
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
        if off == dctx.IO_CTRL:
            self.ioc = val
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
        self.assertIn("+100 ppb", dctx.fmt_refmon(10e6, 10000001, True, True))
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


if __name__ == "__main__":
    unittest.main(verbosity=1)
