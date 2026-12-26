#!/usr/bin/env python3
"""watch_silence.py - how long is no pattern sent when a clock is lost and `dctx.py watch` is running?  On the board; the bench build
"BAR6", `five` form.

    python3 watch_silence.py OUT.json TIMES [reload]

`dctx.py watch` runs as its own program.  This one takes a clock away TIMES times, in turn the reference for 1 ms, 100 ms and 1 s and lane
1's transmit clock for 1 ms, and reads from FCLK0's counters how long the memories were shut (0x480), how soon after the loss that began (0x47C), and how long TX_EN was held low
(0x48C), which ends when the watcher has seen the patterns at their place.  Every other time TX_EN is requested (here it is a register, no pin).
Afterwards: both checkers count no error, TX_EN as it was, the watcher's line says a time that fits.  A pattern that the loss damaged makes the
watcher give up; then the patterns are written again.  With `reload` the watcher has the patterns' files (--reload), and at every loss this program
damages one word of one copy: each time the line must say so, and all copies must hold what the files hold."""
import json
import os
import random
import re
import signal
import subprocess
import sys
import time

import bare_run as b
import dctx
import dctx_pattern as dp

HERE = os.path.dirname(os.path.abspath(__file__))
KINDS = (("reference, 1 ms", 0x1000, 0.001), ("reference, 100 ms", 0x1000, 0.1), ("reference, 1 s", 0x1000, 1.0), ("transmit clock, 1 ms", 0x2000, 0.001))
LOG = os.path.join(HERE, "watch.log")
FILES = [(os.path.join(HERE, "prbs_%s.txt" % n), dp.prbs15_bits(x)) for n, x in (("A", 0x7FFF), ("B", 0x1234))]
LIMIT = 15.0
FCLK = 125e6


class Watcher(object):
    """dctx.py watch as a program of its own"""

    def __init__(self, reload):
        more = ["--reload"] + [f for f, _ in FILES] if reload else []
        self.p = subprocess.Popen([sys.executable, os.path.join(HERE, "dctx.py"), "--no-preflight", "watch", "--log", LOG] + more,
                                  stdout=subprocess.DEVNULL, env=dict(os.environ, DCTX_PLACES=dctx.PLACES_FILE))

    def ended(self):
        return self.p.poll()

    def end(self):
        if self.p.poll() is None:
            self.p.send_signal(signal.SIGTERM)
        return self.p.wait()


def lines():
    try:
        with open(LOG) as f:
            return f.read().splitlines()
    except (IOError, OSError):
        return []


def well(r):
    return not r.rd(dctx.STATUS) & dctx.ST_LOST and dctx.known_turns(r) is not None


def damage(r):
    """one bit of one word of one copy of a pattern that plays: (pattern, bank)"""
    copy = random.randrange(4)
    p = 1 if copy in (1, 3) and random.random() < 0.5 else 0
    bank, word = dctx.pat_setting(r)["bank%d" % p], random.randrange(dp.WORDS)
    v = dp.pack(dctx.read_copy(r, copy, p, bank))[word]
    r.wr(dctx.PAT_ADDR, (15 & ~(1 << copy)) << 12 | p << 10 | bank << 9 | word)
    r.wr(dctx.PAT_DATA, v ^ 1 << random.randrange(20))
    r.wr(dctx.PAT_ADDR, 0)
    return p, bank


def begin(r, lanes, reload=False):
    """both patterns written anew, started, and a watcher that has said its first line"""
    for p, x in ((0, 0x7FFF), (1, 0x1234)):
        for bank in (0, 1):
            dctx.write_copies(r, p, bank, 0, dp.pack(dp.prbs15_bits(x)))
    if not dctx.soft_reset(r, lanes):
        raise SystemExit("the transceivers' reset does not finish")
    print("     " + dctx.place_patterns(r, lanes))
    dctx.checkers_anew(lanes)
    n, w, t0 = len(lines()), Watcher(reload), time.time()
    while len(lines()) == n:
        if time.time() - t0 > LIMIT or w.ended() is not None:
            raise SystemExit("the watcher does not begin")
        time.sleep(0.05)
    return w


def one(r, lanes, w, ctl, away, tx_en):
    """one loss: what was measured of it"""
    dctx.fpga_tx_en(r, tx_en)
    time.sleep(0.05 + 0.2 * random.random())                    # anywhere between two looks of the watcher
    n, said, io, loud = r.rd(b.T_SHUTS), len(lines()), r.rd(dctx.IO_CTRL), r.rd(b.T_LOUD)
    r.wr(b.T_CTL, ctl)
    time.sleep(away)
    r.wr(b.T_CTL, 0)
    t0 = time.time()
    while (r.rd(b.T_SHUTS) == n or not well(r) or len(lines()) == said) and time.time() - t0 < LIMIT and w.ended() is None:
        time.sleep(0.05)                                        # seldom: the board has one processor for both programs
    x = {"shut": r.rd(b.T_SHUT) / FCLK, "mute": r.rd(b.T_MUTE) / FCLK, "mark": r.rd(b.T_SIGNS + 12) / FCLK, "away": r.rd(b.T_AWAY) / FCLK, "marks": r.rd(b.T_SHUTS) - n,
         "well": well(r), "said": (lines()[said:] or [""])[0], "ended": w.ended()}
    x["tx_en"] = r.rd(dctx.IO_CTRL) == io and r.rd(b.T_LOUD) == loud and bool(r.rd(dctx.STATUS) & 0x10) == (tx_en and x["well"])
    if x["well"]:
        time.sleep(0.1)                                         # the watcher's last step sets the checkers off again
        for l in lanes:
            l.lb_clear()
        time.sleep(0.05)
        x["errors"] = [l.lb()["err_bits"] if l.lb()["locked"] else -1 for l in lanes]
    m = re.search(r"no pattern for ([0-9.]+) to ([0-9.]+) s", x["said"])
    x["fits"] = bool(m) and float(m.group(1)) - 0.02 <= x["mute"] <= float(m.group(2)) + 0.02
    return x


def main():
    if b.users_of_devmem():
        raise SystemExit("another program has /dev/mem open: %s" % b.users_of_devmem())
    r = dctx.Regs()
    r.check_id()
    if r.rd(b.T_ID) not in b.BARE[5:]:
        raise SystemExit("needs the bench build BAR6: 0x400 reads 0x%08x" % r.rd(b.T_ID))
    dctx.PLACES_FILE = LOG[:-4] + "_places.json"                # a zero of this run's own
    for f in (LOG, dctx.PLACES_FILE):
        if os.path.exists(f):
            os.remove(f)
    reload = "reload" in sys.argv[3:]
    for f, bits in FILES if reload else ():
        with open(f, "w") as fh:
            fh.write(bits + "\n")
    lanes = [dctx.Lane(r, 0), dctx.Lane(r, 1)]
    out, fails, codes, t0, w = dict((k[0], []) for k in KINDS), 0, [], time.time(), None
    try:
        r.wr(b.T_CTL, 0)
        for l in lanes:
            l.gt(loopback=dctx.LOOPBACK["pma"])
        w = begin(r, lanes, reload)
        for i in range(int(sys.argv[2])):
            name, ctl, away = KINDS[i % len(KINDS)]
            where = damage(r) if reload else None
            x = one(r, lanes, w, ctl, away, bool(i // len(KINDS) % 2))
            out[name].append(x)
            damaged = x["ended"] == 3 and "differ" in lines()[-1]
            good = x["well"] and x["marks"] == 1 and x["tx_en"] and x["fits"] and x.get("errors") == [0, 0]
            if reload:
                held = [dctx.copies_that_hold(r, p, dctx.pat_setting(r)["bank%d" % p], bits)[0] for p, (_, bits) in enumerate(FILES)]
                good = good and "pattern %d, bank %d, in " % where in x["said"] and "WRITTEN AGAIN" in x["said"] and [len(c) for c in held] == [4, 2]
                damaged = False
            if not good:
                fails += not damaged
                print("%s  loss %d (%s): %s" % ("info" if damaged else "FAIL", i, name, "a pattern was damaged, the watcher gave up: " + lines()[-1] if damaged else x))
            if w.ended() is not None:
                codes.append(w.end())
                w = begin(r, lanes, reload)
    finally:
        if w:
            codes.append(w.end())
        b.quiet(r)
        with open(sys.argv[1], "w") as f:
            json.dump(out, f)
    if codes[-1] != 0 or "stopped by SIGTERM" not in lines()[-1]:
        fails += 1
        print("FAIL  the watcher did not end cleanly: code %s, %s" % (codes[-1], lines()[-1]))
    for name, _, _ in KINDS:
        for key, what in (("mute", "no pattern on the air for"), ("shut", "of that, memories shut")):
            v = sorted(x[key] for x in out[name] if x["well"])
            if v:
                print("%-22s %3d times: %-26s %.3f, %.3f, %.3f s (least, middle, most)" % (name, len(v), what, v[0], v[len(v) // 2], v[-1]))
    print("%s; %d watchers ended, codes %s; %.0f s" % ("ALL PASSED" if not fails else "%d FAILED" % fails, len(codes), codes, time.time() - t0))
    return fails


if __name__ == "__main__":
    sys.exit(main() != 0)
