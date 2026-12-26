#!/usr/bin/env python3
"""places.py - does `dctx.py start` put both patterns in the same place after every reset?  On the board, beside bare_run.py; the
third bench build or a later one (0x400 reads "BAR3" to "BAR6"), `five` form.

    python3 places.py OUT.json RESETS [nolog]

Each turn: dctx.py's own start (reset, measure, turn, check), every second time new patterns for both lanes, and then a look by a
path that dctx.py does not use: 40 bits of each pattern are found again in the raw received bits (content_tag.v), the TRIG pad
carries the moment, an ISERDES tags it in the PPS tagger's frame, and the beat log says where the receive word clocks stand to
some ps.  analyse_places.py reads the file on the PC."""
import cmath
import io
import json
import os
import sys
import time

import bare_run as b
import dctx
import dctx_pattern as dp

T_TTLO, T_TTHI, T_TTCLR, L_CTL, L_ADDR, L_DATA = 0x444, 0x448, 0x44C, 0x450, 0x454, 0x458
P_LO, P_HI, P_FOUND = 0x460, 0x464, 0x468
FROM_DESIGN, FROM_BITS0, FROM_BITS1, FROM_WORD1 = 0 << 10, 1 << 10, 2 << 10, 3 << 10
HOLD = 1 << 9
sleep = time.sleep


def start_tag(r):
    while True:
        h = r.rd(T_TTHI)
        v = r.rd(T_TTLO)
        if r.rd(T_TTHI) == h:
            return v | (h << 32)


def tags(r, source, hold=0, n=15):
    """eighths of a P2C cycle modulo one pattern (1500): a mean on the circle, because an edge close to a sample's border reads as
    either of two; and how far the n tags lay apart"""
    r.wr(b.T_CTL, b.OE | source | hold)
    sleep(0.002)                            # some patterns, in the simulation too, whose clock runs slower: no tag of the source before
    r.wr(T_TTCLR, 1)
    sleep(0.002)
    t = [start_tag(r) % 1500 for _ in range(n)]
    z = sum(cmath.exp(2j * cmath.pi * x / 1500) for x in t)
    m = cmath.phase(z) / (2 * cmath.pi) * 1500 % 1500
    return m, max((x - m + 750) % 1500 for x in t) - min((x - m + 750) % 1500 for x in t)


def bits_place(r, lane, bits):
    """where bit 0 of the pattern comes in, found in the raw bits: (tag, its spread, bit of the word)"""
    v = [sum(1 << i for i in range(20) if bits[20 * k + i] == "1") for k in (0, 1)]
    r.wr(P_LO, v[0])
    r.wr(P_HI, v[1])
    m, s = tags(r, (FROM_BITS0, FROM_BITS1)[lane])
    f0 = r.rd(P_FOUND) >> (16 * lane) & 0xFFFF
    sleep(0.002)
    f1 = r.rd(P_FOUND) >> (16 * lane) & 0xFFFF
    return m, s, f1 & 31, (f1 >> 5) != (f0 >> 5) and (f1 & 31) == (f0 & 31)


def log_read(r):
    out = []
    for i in range(min(16384, r.rd(L_CTL))):
        r.wr(L_ADDR, i)
        out.append(r.rd(L_DATA))
    return out


class A(object):
    pod = unplaced = False


def run(r, lanes, n, log=True, note=print):
    for l in lanes:
        l.gt(loopback=dctx.LOOPBACK["pma"])
    r.wr(dctx.TRIG_CTRL, 0x00200001)
    if os.path.exists(dctx.PLACES_FILE):
        os.remove(dctx.PLACES_FILE)
    pats, out = [dp.prbs15_bits(0x7FFF), dp.prbs15_bits(0x1234)], []
    for lane in (0, 1):
        dctx.load_pattern(r, lane, pats[lane])
    for i in range(n):
        t0, old = time.time(), sys.stdout
        sys.stdout = io.StringIO()
        try:
            rc = dctx.cmd_start(r, lanes, A())
        except SystemExit as e:
            rc = str(e)
        finally:
            text, sys.stdout = sys.stdout.getvalue(), old
        said = [x for x in text.splitlines() if x.startswith("pattern start")]
        t1 = time.time()
        if rc:
            note("reset %d: %s" % (i, rc))
            out.append({"ok": False, "said": str(rc)})
            continue
        if i % 2:
            pats = [dp.prbs15_bits(1 + 37 * i), dp.prbs15_bits(5000 + 41 * i)]
            for lane in (0, 1):
                dctx.load_pattern(r, lane, pats[lane])
        turns = dctx.known_turns(r)
        x = {"ok": True, "said": said[0] if said else "", "s": t1 - t0, "turns": turns, "bits": [bits_place(r, k, pats[k]) for k in (0, 1)],
             "word0": [tags(r, FROM_DESIGN), tags(r, FROM_WORD1)]}
        for l in lanes:
            l.lb_relock()
        x["lock"] = [l.wait_lock(0.1) for l in lanes]
        for l in lanes:
            l.lb_clear()
        r.wr(b.T_CTL, b.OE)
        if log:
            r.wr(L_CTL, 0x3F)
            sleep(0.025)
            x["log"] = log_read(r)
        x["err"] = [l.lb()["err_bits"] for l in lanes]
        out.append(x)
        if i < 3 or i % 20 == 0:
            note("reset %d: %s" % (i, x["said"]))
    n_lost = sum("Before, " in x["said"] for x in out)
    note("resets after which a lost clock was noted, and none was taken away: %d of %d" % (n_lost, n))
    return out


def main():
    if b.users_of_devmem():                 # two programs reset each other's transceivers, and it looks like a bad link
        raise SystemExit("another program has /dev/mem open: %s" % b.users_of_devmem())
    r = dctx.Regs()
    r.check_id()
    if r.rd(b.T_ID) not in b.BARE[2:]:
        raise SystemExit("needs the third bench build or a later one: 0x400 reads 0x%08x" % r.rd(b.T_ID))
    dctx.PLACES_FILE = os.path.join(b.HERE, "places.json")
    lanes = [dctx.Lane(r, 0), dctx.Lane(r, 1)]
    t0 = time.time()
    try:
        d = run(r, lanes, int(sys.argv[2]), "nolog" not in sys.argv[3:])
    finally:
        b.quiet(r)
    with open(sys.argv[1], "w") as f:
        json.dump(d, f)
    print("%d resets, %d placed by dctx.py's own word, %.0f s" % (len(d), sum(x["ok"] for x in d), time.time() - t0))


if __name__ == "__main__":
    main()
