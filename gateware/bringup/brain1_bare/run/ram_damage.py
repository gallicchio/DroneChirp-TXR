#!/usr/bin/env python3
"""ram_damage.py - does a reset of the transceivers damage the pattern memories?  On the board, beside bare_run.py.

    python3 ram_damage.py OUT.json RESETS [gated|ungated [transmitters|bursts]]
                       # bursts: RESETS times 20 transmitter resets as fast as they finish, the pattern looked at after each 20

First as found: is a lane that fails healed by writing its pattern again, and which words were wrong?  Then resets of three
kinds; after each the errors of a clean loopback are counted for 20 ms.  A lane with errors is given its pattern again: if
that ends them, the memory was wrong, not the link."""
import json
import sys
import time

import bare_run as b
import dctx
import dctx_pattern as dp


def words(r, pat, bank, first, data):
    for i, w in enumerate(data):
        r.wr(dctx.PAT_ADDR, (pat << 10) | (bank << 9) | (first + i))
        r.wr(dctx.PAT_DATA, w)


def prbs(p):
    s, out = 0x7FFF if p == 0 else 0x1234, []
    for _ in range(300):
        w = 0
        for j in range(20):
            k = ((s >> 14) ^ (s >> 13)) & 1
            w |= k << j
            s = ((s << 1) | k) & 0x7FFF
        out.append(w)
    return out


PRBS = [prbs(0), prbs(1)]


def errors(r, l, seconds=0.02):
    l.lb_relock()
    ok = l.wait_lock(0.1)
    if not ok:
        return -1
    l.lb_clear()
    time.sleep(seconds)
    x = l.lb()
    return round(x["err_bits"] * 300.0 / max(1, x["words"]), 2)           # wrong bits in one pass of the pattern


def heal(r, l, n):
    """which words were wrong: write them back in halves until the errors end"""
    bank = (r.rd(dctx.PAT_CTRL) >> n) & 1
    before, bad = errors(r, l), []
    for a in range(0, 300, 10):
        words(r, n, bank, a, PRBS[n][a:a + 10])
        e = errors(r, l)
        if e != before:
            bad.append((a, before, e))
            before = e
        if e == 0:
            break
    return bad


def main():
    if b.users_of_devmem():                 # two programs reset each other's transceivers, and it looks like a bad link
        raise SystemExit("another program has /dev/mem open: %s" % b.users_of_devmem())
    r = dctx.Regs()
    r.check_id()
    lanes = [dctx.Lane(r, 0), dctx.Lane(r, 1)]
    if r.rd(b.T_ID) in b.BARE[1:] and len(sys.argv) > 3:
        r.wr(b.T_CTL, 0x100 if sys.argv[3] == "ungated" else 0)          # the second bench build with mem_gate.v
    for l in lanes:
        l.gt(loopback=dctx.LOOPBACK["pma"])
    dctx.soft_reset(r, lanes)
    time.sleep(0.05)
    out = {"found": [errors(r, l) for l in lanes], "kinds": {}}
    out["healed"] = [heal(r, l, n) if out["found"][n] else [] for n, l in enumerate(lanes)]
    print("as found, wrong bits a pass (-1 no lock):", out["found"], " words written back in tens (first word, before, after):", out["healed"])
    try:
        for kind, bit in (("receivers only", 2), ("transmitters only", 1), ("both", 3), ("bursts of 20, transmitters", 1)):
            if len(sys.argv) > 4 and not kind.startswith(sys.argv[4]):
                continue
            hits, slow, t1 = [], 0, time.time()
            for i in range(int(sys.argv[2])):
                for k in range(19 if kind.startswith("bursts") else 0):
                    r.wr(dctx.CTRL, 1)
                    time.sleep(0.0002)
                    r.wr(dctx.CTRL, 0)
                    t0 = time.time()
                    time.sleep(0.0003)
                    while time.time() - t0 < 0.5 and not all(l.status()["tx_fsm_done"] for l in lanes):
                        pass
                    time.sleep(0.0003)              # the memories are read again before the next one
                r.wr(dctx.CTRL, bit)
                time.sleep(0.001)
                r.wr(dctx.CTRL, 0)
                time.sleep(0.02)
                if bit == 1:                        # the receivers do not find the bits again by themselves
                    r.wr(dctx.CTRL, 2)
                    time.sleep(0.001)
                    r.wr(dctx.CTRL, 0)
                time.sleep(0.02)
                t0 = time.time()
                while time.time() - t0 < 1 and not all(l.status()["rx_fsm_done"] and l.status()["tx_fsm_done"] for l in lanes):
                    time.sleep(0.002)
                slow += time.time() - t0 > 0.9
                for n, l in enumerate(lanes):
                    e = errors(r, l)
                    if e:
                        h = heal(r, l, n)
                        hits.append((i, n, e, h, errors(r, l)))
                        print("   reset %d, lane %d: %s wrong bits a pass; words written back: %s; then %s" % hits[-1])
            out["kinds"][kind] = hits
            print("%s: %s resets, %d times a lane with errors after it; %d resets not finished in 1 s; %.0f s"
                  % (kind, sys.argv[2], len(hits), slow, time.time() - t1))
    finally:
        b.quiet(r)
    json.dump(out, open(sys.argv[1], "w"))


main()
