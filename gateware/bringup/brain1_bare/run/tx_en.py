#!/usr/bin/env python3
"""tx_en.py - does TX_EN fall when a clock is lost, stay low until the patterns are back in their place, and return?  On the board; the bench
build "BAR6", `five` form.

    python3 tx_en.py OUT.json TIMES

Here S4 is an SFP line and stays an input, so the TRIG pad (P6, no SFP line) carries what the pod's S4 pin would (0x404[14]), and that pad is
read back.  TIMES losses with TX_EN requested, in turn the reference and lane 1's transmit clock for 1 ms, each mended by dctx.py's own code; then
one with TX_EN not requested, and one with the override."""
import json
import os
import sys
import time

import bare_run as b
import dctx
import dctx_pattern as dp

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = (("reference", 0x1000), ("transmit clock", 0x2000))
FCLK = 125e6
PAD = 1 | b.TX_ON_TRIG
fails = 0


def check(ok, text):
    global fails
    fails += not ok
    print("%s  %s" % ("PASS" if ok else "FAIL", text))
    return ok


def pad(r):
    return (r.rd(b.T_PINS) >> 17) & 1


def look(r):
    """(the pad, STATUS[4], muted, request)"""
    st = r.rd(dctx.STATUS)
    return pad(r), (st >> 4) & 1, (st >> 14) & 1, r.rd(dctx.IO_CTRL) & 1


def lose(r, ctl):
    r.wr(b.T_CTL, PAD | ctl)
    time.sleep(0.001)
    r.wr(b.T_CTL, PAD)
    time.sleep(0.05)


def mend(r, lanes):
    """what `dctx.py start` does. Returns what the pad was while the places were checked, and whether the loss had damaged a pattern"""
    seen, hurt, real = [], False, dctx.echo_starts

    def echo(regs, ls):
        seen.append(pad(regs))
        try:
            return real(regs, ls)
        finally:
            seen.append(pad(regs))
    dctx.echo_starts = echo
    try:
        if not dctx.soft_reset(r, lanes):
            raise SystemExit("the transceivers' reset does not finish")
        try:
            dctx.place_patterns(r, lanes)
        except dctx.CopiesDiffer as e:
            hurt = True
            print("info  %s; written again" % e)
            for p, x in ((0, 0x7FFF), (1, 0x1234)):
                for bank in (0, 1):
                    dctx.write_copies(r, p, bank, 0, dp.pack(dp.prbs15_bits(x)))
            dctx.place_patterns(r, lanes)
    finally:
        dctx.echo_starts = real
    time.sleep(0.001)
    return seen, hurt


def main():
    if b.users_of_devmem():
        raise SystemExit("another program has /dev/mem open: %s" % b.users_of_devmem())
    r = dctx.Regs()
    r.check_id()
    if r.rd(b.T_ID) not in b.BARE[5:]:
        raise SystemExit("needs the bench build BAR6: 0x400 reads 0x%08x" % r.rd(b.T_ID))
    dctx.PLACES_FILE = os.path.splitext(sys.argv[1])[0] + "_places.json"
    if os.path.exists(dctx.PLACES_FILE):
        os.remove(dctx.PLACES_FILE)
    lanes = [dctx.Lane(r, 0), dctx.Lane(r, 1)]
    out = {"pins": r.rd(b.T_PINS) & 0x3FFF, "losses": []}
    try:
        for l in lanes:
            l.gt(loopback=dctx.LOOPBACK["pma"])
        r.wr(b.T_CTL, PAD)
        for p, x in ((0, 0x7FFF), (1, 0x1234)):
            for bank in (0, 1):
                dctx.write_copies(r, p, bank, 0, dp.pack(dp.prbs15_bits(x)))
        mend(r, lanes)
        check(look(r) == (0, 0, 0, 0), "not requested: pad, STATUS[4], mute, request %s" % (look(r),))
        dctx.fpga_tx_en(r, True)
        time.sleep(0.01)
        check(look(r) == (1, 1, 0, 1), "requested: %s" % (look(r),))
        loud, bad = r.rd(b.T_LOUD), 0
        for i in range(int(sys.argv[2])):
            name, ctl = KINDS[i % 2]
            before = look(r)
            lose(r, ctl)
            during = look(r)
            t = {"kind": name, "fell_us": r.rd(b.T_FELL) / FCLK * 1e6, "mark_us": r.rd(b.T_SIGNS + 12) / FCLK * 1e6}
            seen, t["damaged"] = mend(r, lanes)
            t["low_s"] = r.rd(b.T_MUTE) / FCLK
            t["looks"] = [before, during, seen, look(r)]
            out["losses"].append(t)
            good = before == (1, 1, 0, 1) and during == (0, 0, 1, 1) and seen and not any(seen) and look(r) == (1, 1, 0, 1) and t["fell_us"] < 1000
            if not good:
                bad += 1
                print("FAIL  loss %d: %s" % (i, t))
        check(not bad and r.rd(b.T_LOUD) == loud, "%d losses: the pad fell, the request stayed, low while the places were checked, up again after; driven "
              "high under the mute in %d clocks" % (len(out["losses"]), r.rd(b.T_LOUD) - loud))
        for name, _ in KINDS:
            for key, what in (("fell_us", "the pad low after the loss, us"), ("mark_us", "the mark after the loss, us"), ("low_s", "TX_EN held low, s")):
                v = sorted(t[key] for t in out["losses"] if t["kind"] == name)
                if v:
                    print("      %-15s %-32s %.3f, %.3f, %.3f (least, middle, most)" % (name, what, v[0], v[len(v) // 2], v[-1]))
        lose(r, 0x1000)
        dctx.fpga_tx_en(r, True, force=True)
        time.sleep(0.01)
        forced = look(r)
        dctx.fpga_tx_en(r, True)
        time.sleep(0.01)
        back = look(r)
        check(forced == (1, 1, 1, 1) and back == (0, 0, 1, 1), "under the mute the override raises it: %s; without it low again: %s" % (forced, back))
        dctx.fpga_tx_en(r, False)
        mend(r, lanes)
        check(look(r) == (0, 0, 0, 0), "request taken back under the mute: it stays low when the mute ends: %s" % (look(r),))
        check(r.rd(b.T_PINS) & 0x3FFF == out["pins"], "the 14 SFP lines read as before (0x%04x)" % out["pins"])
    finally:
        b.quiet(r)
        with open(sys.argv[1], "w") as f:
            json.dump(out, f)
    print("ALL PASSED" if not fails else "%d FAILED" % fails)
    return fails


if __name__ == "__main__":
    sys.exit(main() != 0)
