#!/usr/bin/env python3
"""word_hold.py - what keeps a transmitter reset from damaging the pattern memories: the gate (mem_gate.v), a word clock whose
buffer waits for its MMCM's lock (0x404[9], `five` build), or either?  On the board; the third bench build.

    python3 word_hold.py OUT.json BURSTS [20]  # for each of the four settings BURSTS times 20 (or so many) transmitter resets, in 8 rounds
    python3 word_hold.py OUT.json TIMES reference [BIT]   # instead of a burst of resets the reference goes away for 1 ms and comes back,
                                               # unannounced; then a reset with the gate on, whatever the setting was.  BIT of 0x404 takes
                                               # it away: 4 in the build that eco_reference.tcl makes

After each burst every copy of the pattern memories is read back through its write port and compared bit for bit; what is wrong is
written down and written again."""
import json
import sys
import time

import bare_run as b
import dctx
import dctx_pattern as dp

UNGATE, HOLD = 0x100, 0x200
MODES = (("no gate, no hold", UNGATE), ("no gate, hold", UNGATE | HOLD), ("gate, no hold", 0), ("gate and hold", HOLD))
COPIES = [(c, p, bank) for c in range(4) for p in ((0,) if c in (0, 2) else (0, 1)) for bank in (0, 1)]


def main():
    if b.users_of_devmem():
        raise SystemExit("another program has /dev/mem open: %s" % b.users_of_devmem())
    r = dctx.Regs()
    r.check_id()
    if r.rd(b.T_ID) != 0x42415233:
        raise SystemExit("needs the third bench build: 0x400 reads 0x%08x" % r.rd(b.T_ID))
    lanes = [dctx.Lane(r, 0), dctx.Lane(r, 1)]
    for l in lanes:
        l.gt(loopback=dctx.LOOPBACK["pma"])
    pats = [dp.prbs15_bits(0x7FFF), dp.prbs15_bits(0x1234)]
    want = [dp.pack(p) for p in pats]
    out = {m: {"resets": 0, "slow": 0, "s": 0.0, "bad": [], "nolock": 0} for m, _ in MODES}
    lose = sys.argv[3:4] == ["reference"]
    ref_off = int(sys.argv[4], 0) if len(sys.argv) > 4 else 4
    bursts, each = int(sys.argv[2]), 1 if lose else int(sys.argv[3]) if len(sys.argv) > 3 else 20
    try:
        r.wr(b.T_CTL, 0)
        dctx.soft_reset(r, lanes)
        for p in (0, 1):
            for bank in (0, 1):
                dctx.write_copies(r, p, bank, 0, want[p])
        for rnd in range(8):
            for name, ctl in MODES:
                m = out[name]
                for _ in range(max(1, bursts // 8)):
                    # each burst begins with both checkers locked: only then do the reference copies' addresses move (seen in the first runs:
                    # a second reset without this finds the checker standing still, and does nothing to them)
                    r.wr(b.T_CTL, 0)
                    dctx.rx_soft_reset(r, lanes)
                    for l in lanes:
                        l.lb_relock()
                    m["nolock"] += sum(not l.wait_lock(0.2) for l in lanes)
                    r.wr(b.T_CTL, ctl)
                    if lose:
                        r.wr(b.T_CTL, ctl | ref_off)
                        time.sleep(0.001)
                        m["seen"] = m.get("seen", 0) + (not r.rd(dctx.STATUS) & 1)       # did the PLL notice?
                        r.wr(b.T_CTL, ctl)
                        time.sleep(0.003)
                        r.wr(b.T_CTL, ctl & ~UNGATE)
                        time.sleep(0.0002)
                        m["slow"] += not dctx.soft_reset(r, lanes)
                        m["resets"] += 1
                        time.sleep(0.001)
                    for _ in range(0 if lose else each):
                        r.wr(dctx.CTRL, 1)
                        time.sleep(0.0002)
                        r.wr(dctx.CTRL, 0)
                        t0 = time.time()
                        time.sleep(0.0003)
                        while time.time() - t0 < 0.5 and not all(l.status()["tx_fsm_done"] for l in lanes):
                            pass
                        dt = time.time() - t0
                        m["slow"] += dt > 0.4
                        m["s"] += dt
                        m["resets"] += 1
                        time.sleep(0.0003)              # the memories are read again before the next one
                    for c, p, bank in COPIES:
                        got = dp.pack(dctx.read_copy(r, c, p, bank))
                        for w in range(300):
                            if got[w] != want[p][w]:
                                m["bad"].append((m["resets"], c, p, bank, w, want[p][w], got[w]))
                        if got != want[p]:
                            dctx.write_copies(r, p, bank, 15 & ~(1 << c), want[p])
    finally:
        b.quiet(r)
        json.dump(out, open(sys.argv[1], "w"))
    names = ("lane 0 sent", "lane 1 sent", "lane 0 reference", "lane 1 reference")
    for name, _ in MODES:
        m = out[name]
        print("%-17s: %5d resets, damage found after %d of %d bursts, %3d words (%s); %d resets not finished in 0.4 s, %.2f ms each; %d times no lock before" % (
            name, m["resets"], len(set(x[0] for x in m["bad"])), m["resets"] // each, len(m["bad"]), ", ".join("%s %d" % (names[c], sum(x[1] == c for x in m["bad"])) for c in range(4)),
            m["slow"], 1e3 * m["s"] / max(1, m["resets"]), m["nolock"]))
        if lose:
            print("                    the PLL said \"no lock\" while the reference was away: %d of %d" % (m.get("seen", 0), m["resets"]))


if __name__ == "__main__":
    main()
