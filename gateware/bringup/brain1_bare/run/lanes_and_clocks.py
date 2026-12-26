#!/usr/bin/env python3
"""lanes_and_clocks.py - two questions the first run on a Brain-1 left open.  On the board, beside bare_run.py; needs the
second or third bench build (0x400 reads "BAR2", "BAR3").  Raw data to a JSON file; analyse_beats.py reads it on the PC.

    python3 lanes_and_clocks.py clocks OUT.json    # PPS tags and the beat of the two oscillators over the same second, 8 times
    python3 lanes_and_clocks.py lanes OUT.json [resets] [both|tx|none]
                                                   # each lane's word clock, bits and pattern start after every reset
    python3 lanes_and_clocks.py wanted OUT.json [trials] [five]
                                                   # a cure: reset the transmitters until both lanes stand where they should
"""
import cmath
import json
import sys
import time

import bare_run as b
import dctx

T_TTSEQ, T_TTLO, T_TTHI, T_TTCLR, L_CTL, L_ADDR, L_DATA = 0x440, 0x444, 0x448, 0x44C, 0x450, 0x454, 0x458
REF, TX0, TX1, RX0, RX1, P2C, PPS = 1, 2, 4, 8, 16, 32, 64


def log_read(r, n):
    out = []
    for i in range(n):
        r.wr(L_ADDR, i)
        out.append(r.rd(L_DATA))
    return out


def tag_of(r, seq, lo, hi):
    while True:
        s = r.rd(seq)
        v = r.rd(lo) | (r.rd(hi) << 32)
        if r.rd(seq) == s:
            return s, v


def start_tag(r):
    """The pattern starts come every 1.6 us, faster than two reads: the high half standing still is enough."""
    while True:
        h = r.rd(T_TTHI)
        v = r.rd(T_TTLO)
        if r.rd(T_TTHI) == h:
            return v | (h << 32)


def clocks(r, lanes):
    """The PPS every 2.0001 ms and the reference's beat, logged by the same counter; tags read as they come."""
    period, runs = 250013, []
    r.wr(b.T_PERIOD, period)
    for _ in range(8):
        r.wr(b.T_CTL, b.OE)                         # PPS stopped
        time.sleep(0.01)
        r.wr(dctx.PPS_CTRL, 0x100)                  # the tagger forgets
        time.sleep(0.01)
        r.wr(L_CTL, REF | TX0 | PPS)
        r.wr(b.T_CTL, b.OE | b.PPS_RUN)             # the first PPS is entry 1 of the log and edge 1 of the tagger
        tags, last, t0 = [], 0, time.time()
        while r.rd(L_CTL) < 16384 and time.time() - t0 < 4:
            s = r.rd(dctx.PPS_SEQ)
            if s != last:
                s, v = tag_of(r, dctx.PPS_SEQ, dctx.PPS_TAG_LO, dctx.PPS_TAG_HI)
                tags.append((s, v))
                last = s
        runs.append({"period": period, "tags": tags, "log": log_read(r, min(16384, r.rd(L_CTL)))})
        print("%d tags, %d entries" % (len(tags), len(runs[-1]["log"])))
    return runs


def lanes_after(r, lanes, n, how, quiet=False):
    """After each reset: the beats of the reference, of both transmit and both receive word clocks for 25 ms, each checker's
    rotation, and the pattern start's tag in the P2C frame."""
    for l in lanes:
        l.gt(loopback=dctx.LOOPBACK["pma"])
    if not quiet:
        dctx.soft_reset(r, lanes)
    r.wr(dctx.TRIG_CTRL, 0x00200001)
    r.wr(b.T_CTL, b.OE)
    out = []
    for i in range(n):
        t0 = time.time()
        if how in ("tx", "receivers"):               # the receivers must be reset after the transmitters
            for bit in ((1, 2) if how == "tx" else (2,)):
                r.wr(dctx.CTRL, bit)
                time.sleep(0.001)
                r.wr(dctx.CTRL, 0)
                time.sleep(0.03)
            ok = all(l.status()["tx_fsm_done"] and l.status()["rx_fsm_done"] for l in lanes)
        elif how == "none":
            ok = True
        else:
            ok = dctx.soft_reset(r, lanes)
        r.wr(dctx.PAT_CTRL, r.rd(dctx.PAT_CTRL) | 0x100)        # both patterns from word 0
        time.sleep(0.01)
        lock = b.lock_all(r, lanes)
        r.wr(T_TTCLR, 1)
        r.wr(L_CTL, REF | TX0 | TX1 | RX0 | RX1 | P2C)
        time.sleep(0.025)
        lg = log_read(r, r.rd(L_CTL))
        tt = [start_tag(r) for _ in range(20)]
        lb = [l.lb() for l in lanes]
        out.append({"ok": bool(ok), "lock": bool(lock), "s": time.time() - t0, "log": lg, "starts": tt,
                    "align": [x["align"] for x in lb], "inv": [x["inverted"] for x in lb], "err": [x["err_bits"] for x in lb]})
    if not quiet:
        print("%d resets, %d finished, %d locked" % (n, sum(x["ok"] for x in out), sum(x["lock"] for x in out)))
    return out


def start_place(r):
    """Where in the word lane 0's pattern starts, in eighths of a P2C cycle, 0 to 5: a mean on the circle of 15 tags, because an
    edge close to a sample's border reads as either of two eighths."""
    r.wr(T_TTCLR, 1)
    time.sleep(0.0005)
    z = sum(cmath.exp(2j * cmath.pi * (start_tag(r) % 5) / 5) for _ in range(15))
    return cmath.phase(z) / (2 * cmath.pi) * 5 % 5


def place(r, want, five):
    """Lane 0's pattern start stands where wanted, and lane 1's word clock is with lane 0's.  The places are 2.5 eighths and half
    a period apart, or in the `five` build 1 eighth and a fifth.  Which eighth a place reads as is fixed by the build's wiring."""
    off = (start_place(r) - want + 2.5) % 5 - 2.5
    return abs(off) < (0.5 if five else 1.2) and b.phase(r)[0] < (0.1 if five else 0.15)


def wanted(r, lanes, n, five=False, limit=200):
    """Each trial resets until both lanes are in their wanted place, then records them as `lanes` does."""
    for l in lanes:
        l.gt(loopback=dctx.LOOPBACK["pma"])
    dctx.soft_reset(r, lanes)
    r.wr(dctx.TRIG_CTRL, 0x00200001)
    r.wr(b.T_CTL, b.OE)
    out, tries = [], []
    time.sleep(0.001)
    want = start_place(r)                           # where it stands now, to be found again each time
    for i in range(n):
        t0 = time.time()
        for k in range(1, limit + 1):
            r.wr(dctx.CTRL, 1)
            time.sleep(0.0005)
            r.wr(dctx.CTRL, 0)
            t1 = time.time()
            while time.time() - t1 < 0.5 and not all(l.status()["tx_fsm_done"] for l in lanes):
                pass
            time.sleep(0.001)
            if place(r, want, five):
                break
        tries.append((k, time.time() - t0))
        out += lanes_after(r, lanes, 1, "receivers", quiet=True)
    print("wanted eighth %.1f; %d trials: resets needed %s; mean %.1f, most %d; longest %.2f s" % (want, n, [k for k, _ in tries], sum(k for k, _ in tries) / float(n),
                                                                           max(k for k, _ in tries), max(t for _, t in tries)))
    return out


def main():
    if b.users_of_devmem():                 # two programs reset each other's transceivers, and it looks like a bad link
        raise SystemExit("another program has /dev/mem open: %s" % b.users_of_devmem())
    r = dctx.Regs()
    r.check_id()
    if r.rd(b.T_ID) not in b.BARE[1:]:
        raise SystemExit("needs the second bench build or a later one: 0x400 reads 0x%08x" % r.rd(b.T_ID))
    lanes = [dctx.Lane(r, 0), dctx.Lane(r, 1)]
    r.wr(dctx.CTRL, 0)
    dctx.soft_reset(r, lanes)
    time.sleep(0.1)
    try:
        if sys.argv[1] == "clocks":
            d = clocks(r, lanes)
        elif sys.argv[1] == "wanted":
            d = wanted(r, lanes, int(sys.argv[3]) if len(sys.argv) > 3 else 40, "five" in sys.argv[4:])
        else:
            d = lanes_after(r, lanes, int(sys.argv[3]) if len(sys.argv) > 3 else 60, sys.argv[4] if len(sys.argv) > 4 else "both")
    finally:
        b.quiet(r)
    json.dump(d, open(sys.argv[2], "w"))


main()
