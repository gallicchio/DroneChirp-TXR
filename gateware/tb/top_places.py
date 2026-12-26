#!/usr/bin/env python3
"""top_places.py - the real sw/dctx.py against the pod's whole top level in simulation: after every transmitter reset both lanes'
patterns must leave at the same place of the PPS tagger's frame, whichever of the five places each word clock came back in.

    python3 tb/top_places.py [--rtl DIR] [--sw DIR] [--resets-only] [--icarus]

--rtl and --sw take another state of the design (for example version 2, which fails).  Judged is the serial line
(tb_top_places.v, command c), not a register.  Verilator 5 if it is there (about 2 minutes), else Icarus Verilog (much longer).
"""
import argparse
import glob
import importlib
import io
import os
import sys

import cosim

HERE = os.path.dirname(os.path.abspath(__file__))
GW = os.path.dirname(HERE)
ap = argparse.ArgumentParser()
ap.add_argument("--rtl", default=os.path.join(GW, "rtl"))
ap.add_argument("--sw", default=os.path.join(GW, "sw"))
ap.add_argument("--resets-only", action="store_true")
ap.add_argument("--icarus", action="store_true")
ap.add_argument("-v", action="store_true")
args = ap.parse_args()
sys.path.insert(0, os.path.abspath(args.sw))
dctx = importlib.import_module("dctx")
dp = importlib.import_module("dctx_pattern")
b = cosim.Board([os.path.join(GW, "bringup", "brain1_bare", "tb", f) for f in ("stubs.v", "gtp_stub.v")] + sorted(glob.glob(os.path.join(args.rtl, "*.v"))),
                icarus=args.icarus)
leaves = b.leaves
dctx.time = b
dctx.METER_SLIPS = dctx.METER_SLIPS_MIN = 150          # 400 frames here: 0.15 bit rms, at most 0.35 (computed)
dctx.METER_PPM = 1000                                   # FCLK0 in stubs.v is 950 ppm off, to make the measurements short
dctx.PLACES_FILE = b.out + "/places.json"
dctx.LOCK_FILE = b.out + "/lock"
regs = dctx.Regs(mmio=b)
regs.check_id()
lanes = [dctx.Lane(regs, 0), dctx.Lane(regs, 1)]
pats = [dp.prbs15_bits(0x7FFF), dp.prbs15_bits(0x1234)]
fails = 0


def check(ok, text):
    global fails
    fails += not ok
    print("%s %s" % ("ok  " if ok else "FAIL", text))
    sys.stdout.flush()


class A(object):
    unplaced = pod = show = False


def run(fn, **kw):
    """One dctx.py command: (exit code or message, what it printed)"""
    a, old = A(), sys.stdout
    for k, v in kw.items():
        setattr(a, k, v)
    sys.stdout = io.StringIO()
    try:
        rc = fn(regs, lanes, a)
    except SystemExit as e:
        rc = str(e)
    finally:
        text, sys.stdout = sys.stdout.getvalue(), old
    if args.v:
        print(text)
    return rc, text


def line(text):
    return [x for x in text.splitlines() if x.startswith("pattern start")][:1]


# ---------------------------------------------------------------- all five places on each lane
def apart(a, b, m=dp.BITS):                     # the test's own: nothing here may lean on what the tested dctx.py has or lacks
    return abs((a - b + m // 2) % m - m // 2)


seen, ends = [], []
for p in ((0, 0), (1, 3), (2, 1), (3, 4), (4, 2), (0, 2)):
    b.ask("p %x %x" % p)
    rc, text = run(dctx.cmd_start)
    ends.append(rc)
    seen.append((leaves(0, pats[0]), leaves(1, pats[1])))
    print("     places %d, %d: exit %s, bit 0 leaves at %s, %s of the frame  %s" % (p + (rc,) + seen[-1] + (line(text),)))
check(not any(ends), "dctx.py start ends well each time")
whole = None not in sum(seen, ())
check(whole, "both patterns leave whole")
check(len(set(s[0] for s in seen)) == 1, "lane 0's pattern leaves at one place after every reset")
check(len(set(s[1] for s in seen)) == 1, "lane 1's pattern leaves at one place after every reset")
gaps = [apart(*s) for s in seen] if whole else None
check(whole and max(gaps) < 2, "the lanes start together after every reset, within half a step of 4 bits: %s bits apart" % gaps)
home = seen[0]
if not args.resets_only:
    # ------------------------------------------------------------ the rest of dctx.py on placed patterns
    x, y = dp.prbs15_bits(0x2222), dp.prbs15_bits(0x0ABC)
    dctx.load_pattern(regs, 0, x)
    check(leaves(0, x) == home[0], "a new pattern 0 leaves at the same place")
    dctx.load_pattern(regs, 1, y)
    check(leaves(1, y) == home[1], "a new pattern 1 too")
    dctx.set_pattern_ctrl(regs, 1, 1, 1)
    check(leaves(1, x) == home[1], "share: lane 1 plays pattern 0 at its own place")
    dctx.set_pattern_ctrl(regs, 0, 0, 0)
    check((leaves(0, pats[0]), leaves(1, pats[1])) == home, "the old banks, switched back to")
    dctx.set_pattern_ctrl(regs, 1, 1, 0)
    # the checkers, on the pod's loopback: every bit right, and the eye search's step works
    dctx.fpga_tx_en(regs, True)
    eye = importlib.import_module("eye_search")
    eye.time = b
    r = eye.measure(lanes, 0.0, 0.01, 0.5)
    check(all(c["good"] for c in r), "both checkers lock through the pod and count no error: %s" % [(c["words"], c["err_bits"]) for c in r])
    check([c["align"] for c in eye.measure(lanes, 0.0, 0.01, 0.5)] == [c["align"] for c in r], "both alignments stay when the checkers search again")
    # another reset, by gtloop: the loaded patterns come back to their place
    b.ask("p 3 0")
    rc, text = run(dctx.cmd_loopmode, mode="pma")
    check(rc == 0 and (leaves(0, x), leaves(1, y)) == home, "gtloop: loaded patterns, both banks, back in their place %s" % line(text))
    check([l.gt_get("loopback") for l in lanes] == [2, 2], "and the loopback is the one asked for")
    # a reset that nobody told dctx.py about
    b.ask("p 1 4")
    regs.wr(dctx.CTRL, 1); b.sleep(0.01); regs.wr(dctx.CTRL, 0); b.sleep(0.02)
    check(dctx.known_turns(regs) is None and "UNKNOWN" in dctx.places_text(regs), "a reset by hand: the places are unknown, and it says so")
    rc, text = run(dctx.cmd_pattern, action="prbs", pattern=0, no_switch=False, arg=None)
    check("UNKNOWN" in text and leaves(0, pats[0]) is not None, "a pattern can still be loaded, with a warning")
    rc, text = run(dctx.cmd_place)
    check(rc == 0 and (leaves(0, pats[0]), leaves(1, y)) == home, "place: back without a reset %s" % line(text))
    # a pattern that repeats after 3000 bits
    h = dp.prbs15_bits(0x0F0F, 3000) * 2
    dctx.load_pattern(regs, 0, h)
    b.ask("p 4 4")
    rc, text = run(dctx.cmd_reset)
    a = leaves(0, h)
    check(rc == 0 and a is not None and (a - home[0]) % 3000 == 0, "a pattern of 3000 bits, twice: in its place after a reset")
    # what must stop it: one word changed in one copy, as a bad read clock does it
    def damage(copy, bank):
        regs.wr(dctx.PAT_ADDR, ((15 & ~(1 << copy)) << 12) | (bank << 9) | 5)
        regs.wr(dctx.PAT_DATA, 0x12345)
    now = dctx.pat_setting(regs)["bank0"]
    for copy in range(4):
        damage(copy, now)
        rc, text = run(dctx.cmd_start)
        check("copies of pattern 0" in str(rc) and dctx.known_turns(regs) is None, "copy %d damaged: %s" % (copy, rc))
        dctx.load_pattern(regs, 0, x)
        now ^= 1
    rc, text = run(dctx.cmd_start)
    check(rc == 0 and leaves(0, x) == home[0] and "does not play, differ" in text, "loaded again it starts, and the damaged bank is named")
    dctx.load_pattern(regs, 0, x)
    book = dctx.read_places_file()
    for k in book:
        book[k]["zero"][0] += 2
    dctx.write_places_file(book)
    rc, text = run(dctx.cmd_start)
    check("off every one" in str(rc), "another build's zero: %s" % rc)
    for k in book:
        book[k]["zero"][0] -= 2
        book[k]["trim"][1] = 7
    dctx.write_places_file(book)
    rc, text = run(dctx.cmd_start)
    check(rc == 0 and leaves(1, y) == home[1] + 7 and leaves(0, x) == home[0], "a trim of 7 bits moves lane 1 by 7 bits")
    # ------------------------------------------------------------ the reference goes away for 1 ms, and comes back with other places
    book[k]["trim"][1] = 0
    dctx.write_places_file(book)

    def lose(pa, pb):
        b.ask("p %x %x" % (pa, pb))
        b.ask("l 1")
        b.sleep(0.001)
        away = dctx.loss_text(regs) or "-"
        b.ask("l 0")
        b.sleep(0.02)
        return away

    def silent():
        return leaves(0, x) is None and leaves(1, y) is None

    dctx.set_pattern_ctrl(regs, dctx.pat_setting(regs)["bank0"], 1, 0)
    rc, text = run(dctx.cmd_start)
    check(rc == 0 and (leaves(0, x), leaves(1, y)) == home and dctx.loss_text(regs) is None, "before it: both in their place, no loss noted")
    away = lose(2, 0)
    check("is still away" in away and "came back" in (dctx.loss_text(regs) or ""), "the loss is noted, and that it is over: %s" % dctx.loss_text(regs))
    check(silent(), "the memories stay shut although the reference is back: neither pattern leaves")
    rc, text = run(dctx.cmd_info)
    check("clock loss    : the reference WENT AWAY" in text and "NO PATTERN IS SENT" in text, "info says it in plain words")
    regs.wr(dctx.CTRL, dctx.CTRL_COMPARED)
    b.sleep(0.02)
    rc, text = run(dctx.cmd_place)
    check("have not been reset since" in str(rc) and silent(), "place refuses without a reset, the bare word opens nothing: %s" % rc)
    regs.wr(dctx.CTRL, 1); b.sleep(0.01); regs.wr(dctx.CTRL, 0); b.sleep(0.02)
    check(silent() and "`dctx.py place`" in (dctx.loss_text(regs) or ""), "a reset by hand alone opens nothing, and it says what is missing")
    rc, text = run(dctx.cmd_place)
    check(rc == 0 and (leaves(0, x), leaves(1, y)) == home and dctx.loss_text(regs) is None, "then place: compared, open, in their place %s" % line(text))
    lose(4, 1)
    rc, text = run(dctx.cmd_start)
    check(rc == 0 and (leaves(0, x), leaves(1, y)) == home and "Before, the reference went away" in text and dctx.loss_text(regs) is None, "start alone does all of it")
    lose(1, 1)
    damage(2, dctx.pat_setting(regs)["bank0"])              # a checker's copy, as on the Brain-1
    rc, text = run(dctx.cmd_start)
    check("copies of pattern 0" in str(rc) and silent() and dctx.loss_text(regs), "a damaged copy: they stay shut: %s" % rc)
    dctx.load_pattern(regs, 0, x)
    rc, text = run(dctx.cmd_place)
    check(rc == 0 and (leaves(0, x), leaves(1, y)) == home, "loaded again and placed: back")
    lose(3, 2)
    rc, text = run(dctx.cmd_reset, unplaced=True)
    b.sleep(0.02)                                           # 40 us here: they open 16 us after the word
    check(rc == 0 and leaves(0, x) is not None and leaves(1, y) is not None and dctx.loss_text(regs) is None, "with --unplaced they are compared and opened too")
    rc, text = run(dctx.cmd_start)
    check(rc == 0 and (leaves(0, x), leaves(1, y)) == home, "start: back in their place")

    # one transmit clock loses its lock, the reference stays
    def unlock(pa, pb, which):
        b.ask("p %x %x" % (pa, pb))
        b.ask("k %x" % which)
        b.sleep(0.02)

    for which, pa, pb in ((2, 3, 1), (1, 0, 4)):
        unlock(pa, pb, which)
        text = dctx.loss_text(regs) or ""
        check("a transmit clock LOST ITS LOCK while the reference was there" in text and silent(), "lane %d's transmit clock lost its lock: a mark of its own, both lanes silent" % (which - 1))
        rc, text = run(dctx.cmd_start)
        check(rc == 0 and (leaves(0, x), leaves(1, y)) == home and "Before, a transmit clock lost its lock" in text, "  start: back in their place")

    # ------------------------------------------------------------ dctx.py watch, on both
    class Flight(object):                                   # dctx.py's clock, with a script of things that happen at a time
        time = b.time

        def __init__(self, script):
            self.t0, self.script = b.time(), list(script)

        def sleep(self, s):
            end = b.time() + s
            while self.script and self.t0 + self.script[0][0] <= end:
                t, what = self.script.pop(0)
                b.sleep(max(0, self.t0 + t - b.time()))
                what()
            b.sleep(max(0, end - b.time()))

    def watched(script, until, tx_en, **k):
        """`watch` on a script of losses: (exit code, its lines, whether TX_EN's request or pin was ever anything but tx_en when well)"""
        dctx.fpga_tx_en(regs, tx_en)
        b.sleep(0.01)
        wrote, write, old = [], b.write, sys.stdout
        b.write = lambda off, v: (wrote.append(off), write(off, v))[1]
        w = dctx.Watch(regs, lanes, **k)
        dctx.time = Flight(script + [(until, lambda: setattr(w, "stop", "SIGTERM"))])
        sys.stdout = io.StringIO()
        try:
            rc = w.run()
        finally:
            text, sys.stdout = sys.stdout.getvalue(), old
            b.write, dctx.time = write, b
        pin = bool(regs.rd(dctx.STATUS) & 0x10)
        return rc, text.splitlines(), dctx.IO_CTRL not in wrote and pin == tx_en

    away = [(0.5, lambda: (b.ask("p 4 3"), b.ask("l 1"))), (0.9, lambda: b.ask("l 0"))]
    rc, out, kept = watched(away, 4.0, False)
    check(rc == 0 and len(out) == 3 and (leaves(0, x), leaves(1, y)) == home and "THE REFERENCE WENT AWAY: no pattern for" in out[1],
          "watch: a reference away for 0.4 s, and both patterns are back in their place by themselves: %s" % out[1:2])
    check(kept, "  TX_EN was off, was never written and stays off")
    rc, out, kept = watched([(0.5, lambda: (b.ask("p 2 2"), b.ask("k 1"))), (2.5, lambda: (b.ask("p 1 0"), b.ask("l 1"))), (2.51, lambda: b.ask("l 0"))], 5.0, True)
    check(rc == 0 and len(out) == 4 and (leaves(0, x), leaves(1, y)) == home and "A TRANSMIT CLOCK LOST ITS LOCK: no" in out[1] and "THE REFERENCE WENT AWAY: no" in out[2],
          "watch: a transmit clock, then a reference away for 10 ms: told apart, both mended")
    check(kept, "  TX_EN was on, was never written and is on")
    now = dctx.pat_setting(regs)["bank0"]
    rc, out, kept = watched([(0.5, lambda: (b.ask("l 1"), damage(2, now))), (0.6, lambda: b.ask("l 0"))], 5.0, False)
    check(rc == 3 and "GAVE UP after 1 try" in out[-1] and "copies of pattern 0" in out[-1] and silent(), "watch: a damaged copy: it gives up and says so, no pattern leaves: %s" % out[-1:])
    dctx.load_pattern(regs, 0, x)
    rc, text = run(dctx.cmd_start)
    check(rc == 0 and (leaves(0, x), leaves(1, y)) == home, "loaded again and started: back")
    for f in (dctx.PLACES_FILE,):
        os.remove(f)
    dctx.PLACES_FILE = b.out + "/nowhere/places.json"
    rc, text = run(dctx.cmd_start)
    check("cannot be kept" in str(rc), "no place to keep the zero: %s" % str(rc)[:100])
n_rst, n_tx, n_rx = [int(x) for x in b.ask("m").split()]
check(n_tx == 0 and n_rx == 0, "%d transmitter resets: %d found a sent copy's memory open, %d a checker's" % (n_rst, n_tx, n_rx))
b.end()
print("ALL TESTS PASSED" if not fails else "%d FAILED" % fails)
sys.exit(1 if fails else 0)
