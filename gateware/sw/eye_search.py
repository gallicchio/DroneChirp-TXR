#!/usr/bin/python3
"""eye_search.py - centre the pod's flip-flops on the GTP's bits.

Steps the pod's SYSREF_DELAY register (INTERFACES.md section 3.2, offset 0x0E:
the 117.1875 MHz reference's delay against the 3.75 GHz bit clock, ~5 ps a
step) from 0 to 200 over I2C. At each step it re-acquires each lane's
loopback checker, clears its counters, waits, and reads the bit errors. A
step is good for a lane when the checker stayed locked for the whole dwell,
checked words, and counted no errors. The delay is then set to the middle of
the widest run of steps that are good on every selected lane, and that point
is checked once more with a longer dwell.

    python3 eye_search.py                 # both lanes, 0..200, 0.1 s a step
    python3 eye_search.py --lanes 0 --dwell 0.5 --csv eye_lane0.csv
    python3 eye_search.py --enable        # set TX_EN and the pod's output enable first
    python3 eye_search.py --dry-run       # measure only; put the delay back as it was

The loopback only sees bits when the flip-flops run: TX_EN from the FPGA and
the pMCU's own output enable (pod STATUS bit 4). The attenuators do not
matter: the loopback is tapped before them. On rev B the pod's RX muxes must
be on the loopback taps (S_RX_SEL low, `dctx.py rxsel loopback`); the search
refuses to run on the GNSS samplers. --enable sets only TX_EN's bits of
IO_CTRL, so S_RX_SEL and S_GNSS_EN stay as they were.

Python 3.5 compatible (the Brain-1's stock image).
"""
from __future__ import print_function

import argparse
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dctx       # noqa: E402
import podi2c     # noqa: E402


def find_windows(good):
    """Runs of True in a list: [(first index, last index), ...]."""
    runs, start = [], None
    for i, g in enumerate(good):
        if g and start is None:
            start = i
        if not g and start is not None:
            runs.append((start, i - 1))
            start = None
    if start is not None:
        runs.append((start, len(good) - 1))
    return runs


def choose(steps, good_all):
    """The middle of the widest run of good steps (ties: the first). Returns
    (delay, (first delay, last delay)) or (None, None)."""
    runs = find_windows(good_all)
    if not runs:
        return None, None
    a, b = max(runs, key=lambda r: (r[1] - r[0], -r[0]))
    return steps[(a + b) // 2], (steps[a], steps[b])


def measure(lanes, settle, dwell, lock_timeout):
    """Re-acquire, clear, dwell, read. Returns per-lane results."""
    for l in lanes:
        l.lb_relock()
    locked = [l.wait_lock(lock_timeout) for l in lanes]
    for l in lanes:
        l.lb_clear()
    time.sleep(dwell)
    out = []
    for l, lk in zip(lanes, locked):
        c = l.lb()
        c["acquired"] = lk
        c["good"] = bool(lk and c["locked"] and not c["unlocked_since_clear"]
                         and c["words"] > 0 and c["err_bits"] == 0)
        c["mark"] = "." if c["good"] else ("x" if lk and c["locked"] else "?")
        out.append(c)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--lanes", default="0,1", help="lanes that must be error-free (default 0,1)")
    ap.add_argument("--start", type=int, default=0)
    ap.add_argument("--stop", type=int, default=podi2c.SYSREF_DELAY_MAX)
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--settle", type=float, default=0.02, help="s after each delay change")
    ap.add_argument("--dwell", type=float, default=0.1, help="s of error counting per step")
    ap.add_argument("--lock-timeout", type=float, default=0.05)
    ap.add_argument("--verify", type=float, default=2.0, help="s of counting at the chosen delay")
    ap.add_argument("--bus", type=int, default=1, help="/dev/i2c-N (the SYZYGY bus)")
    ap.add_argument("--addr", type=lambda x: int(x, 0), default=podi2c.POD_ADDR)
    ap.add_argument("--enable", action="store_true", help="turn TX_EN and the pod's output enable on")
    ap.add_argument("--dry-run", action="store_true", help="restore the starting delay at the end")
    ap.add_argument("--csv", help="write every step's counts here")
    ap.add_argument("--no-preflight", action="store_true")
    args = ap.parse_args()

    regs, all_lanes = dctx.open_design(args)
    if regs.rd(dctx.IO_CTRL) & dctx.IO_RX_SEL:
        raise SystemExit("the pod's RX muxes are on the GNSS samplers (S_RX_SEL high), so the checkers see no "
                         "loopback: `dctx.py rxsel loopback` first")
    if dctx.loss_text(regs):
        raise SystemExit("clock loss: " + dctx.loss_text(regs))
    lanes = [all_lanes[int(x)] for x in args.lanes.split(",")]
    pod = podi2c.Pod(bus=args.bus, addr=args.addr)
    pod.check_id()
    print("pod: %s%s" % (pod.status_text(), "" if pod.repeated_start else
                         "  (no ctypes: reads use a stop between sub-address and data)"))

    st = pod.read("STATUS")
    if not st & 1:
        raise SystemExit("the pod's PLL is not locked (STATUS 0x%04x): no reference, no bits" % st)
    if args.enable:
        dctx.fpga_tx_en(regs, True)
        pod.set_output_enable(True)
        time.sleep(0.05)
        st = pod.read("STATUS")
    if regs.rd(dctx.STATUS) & (0x10 | dctx.ST_MUTE) == dctx.ST_MUTE:
        raise SystemExit("TX_EN is low, muted since a clock was lost: `dctx.py start` first")
    if not regs.rd(dctx.STATUS) & 0x10:
        raise SystemExit("TX_EN is low: the flip-flops are held in reset. Use --enable or "
                         "`dctx.py txen on --pod`")
    if not st & (1 << 4):
        raise SystemExit("the pod reports its outputs disabled (STATUS 0x%04x: %s). Use --enable, or "
                         "wait for the warm-up" % (st, pod.status_text(st)))

    d0 = pod.read("SYSREF_DELAY")
    steps = list(range(args.start, args.stop + 1, args.step))
    print("SYSREF_DELAY now %d; stepping %d..%d by %d, %.2f s a step (%.0f s in all)"
          % (d0, steps[0], steps[-1], args.step, args.dwell,
             len(steps) * (args.dwell + args.settle + 0.02)))
    rows = []
    marks = [[] for _ in lanes]
    try:
        for d in steps:
            pod.write("SYSREF_DELAY", d)
            if pod.read("SYSREF_DELAY") != d:
                raise IOError("the pod did not take SYSREF_DELAY = %d" % d)
            time.sleep(args.settle)
            res = measure(lanes, args.settle, args.dwell, args.lock_timeout)
            if dctx.loss_text(regs):                # then no later step locks either, and the window found would be too narrow
                pod.write("SYSREF_DELAY", d0)
                raise SystemExit("\nby SYSREF_DELAY %d (set back to %d) %s" % (d, d0, dctx.loss_text(regs)))
            rows.append((d, res))
            for k, c in enumerate(res):
                marks[k].append(c["mark"])
            sys.stderr.write("\r  delay %3d  %s" % (d, "  ".join(
                "lane %d %s %6d err align %4d" % (l.n, c["mark"], c["err_bits"], c["align"])
                for l, c in zip(lanes, res))))
            sys.stderr.flush()
    except KeyboardInterrupt:
        print("\ninterrupted", file=sys.stderr)
    sys.stderr.write("\n")
    done = [d for d, _ in rows]
    if not done:
        pod.write("SYSREF_DELAY", d0)
        return 1

    print("steps (one character each, '.' no errors, 'x' errors, '?' not locked):")
    for k, l in enumerate(lanes):
        print("  lane %d  %s" % (l.n, "".join(marks[k])))
        runs = find_windows([m == "." for m in marks[k]])
        print("          error-free windows: %s" % (", ".join("%d-%d (%d steps)" % (
            done[a], done[b], b - a + 1) for a, b in runs) or "none"))
        # the alignment moves by one bit across each eye edge
        al = sorted(set(c["align"] for (d, res) in rows for c in [res[k]] if c["mark"] == "."))
        if al:
            print("          alignments seen where error-free: %s" % ", ".join(str(a) for a in al))
    good_all = [all(res[k]["good"] for k in range(len(lanes))) for d, res in rows]
    best, (lo, hi) = choose(done, good_all)
    if args.csv:
        with open(args.csv, "w") as fh:
            fh.write("delay," + ",".join("lane%d_%s" % (l.n, f) for l in lanes
                                         for f in ("good", "errors", "words", "locked", "align")) + "\n")
            for d, res in rows:
                fh.write("%d," % d + ",".join("%d,%d,%d,%d,%d" % (c["good"], c["err_bits"], c["words"],
                                                               c["locked"], c["align"]) for c in res) + "\n")
        print("wrote %s" % args.csv)

    if best is None:
        print("no delay is error-free on lane(s) %s: restoring SYSREF_DELAY = %d" % (args.lanes, d0))
        pod.write("SYSREF_DELAY", d0)
        return 1
    print("widest window on lane(s) %s: %d-%d (%d steps, about %d ps); middle %d"
          % (args.lanes, lo, hi, hi - lo + 1, 5 * (hi - lo + 1), best))
    final = d0 if args.dry_run else best
    pod.write("SYSREF_DELAY", final)
    time.sleep(args.settle)
    res = measure(lanes, args.settle, args.verify, args.lock_timeout)
    for l, c in zip(lanes, res):
        _, text = dctx.ber_limit(c["err_bits"], c["words"] * 20)
        print("SYSREF_DELAY %d, lane %d: %s, %d errors in %.2e bits, BER %s"
              % (final, l.n, "locked" if c["locked"] else "NOT LOCKED", c["err_bits"],
                 c["words"] * 20.0, text))
    return 0 if all(c["good"] for c in res) or args.dry_run else 1


if __name__ == "__main__":
    with dctx.OnlyOne(wait=10.0):
        rc = main()
    sys.exit(rc)
