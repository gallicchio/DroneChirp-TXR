#!/usr/bin/env python3
"""word_hold.py - does a transmitter reset, or a reference that goes away, damage the pattern memories?  With the gate (mem_gate.v) or
with the memories always enabled (0x404[8]), and with the word clocks' buffers waiting for a lock or not (0x404[9], `five` build).
On the board; the third bench build or a later one.

    python3 word_hold.py OUT.json BURSTS [20]     # for each of the four settings BURSTS times 20 (or so many) transmitter resets, in 8 rounds
    python3 word_hold.py OUT.json TIMES reference # the gate on and off, no hold: TIMES times the reference stops for 1 ms and comes back,
                                                  # unannounced; then a reset, the comparison, and the word that opens the memories
                                                  # (from the fourth build on: it also times how soon each sign of the loss came)

Every burst and every loss begins with both checkers locked: only then do the addresses of the reference copies move.  After it every
copy is read back through its write port and compared bit for bit; what is wrong is written down and written again."""
import json
import sys
import time

import bare_run as b
import dctx
import dctx_pattern as dp

UNGATE, HOLD, REF_OFF = 0x100, 0x200, 0x1000
MODES = (("no gate, no hold", UNGATE), ("no gate, hold", UNGATE | HOLD), ("gate, no hold", 0), ("gate and hold", HOLD))
COPIES = [(c, p, bank) for c in range(4) for p in ((0,) if c in (0, 2) else (0, 1)) for bank in (0, 1)]
SIGNS = ("reference lost", "a transmit MMCM's lock", "the PLL's lock", "the memories' mark")
NEVER = 0xFFFFFF


def raw_copy(r, c, p, bank):
    """dctx.read_copy without the turn into bits: the board's processor is slow"""
    r.wr(dctx.PAT_ADDR, (c << 16) | (15 << 12) | (p << 10) | (bank << 9))
    return [r.rd(dctx.PAT_DATA) & 0xFFFFF for _ in range(dp.WORDS)]


def main():
    if b.users_of_devmem():
        raise SystemExit("another program has /dev/mem open: %s" % b.users_of_devmem())
    r = dctx.Regs()
    r.check_id()
    lose = sys.argv[3:4] == ["reference"]
    if r.rd(b.T_ID) not in b.BARE[3 if lose else 2:]:
        raise SystemExit("needs a later bench build: 0x400 reads 0x%08x" % r.rd(b.T_ID))
    lanes = [dctx.Lane(r, 0), dctx.Lane(r, 1)]
    for l in lanes:
        l.gt(loopback=dctx.LOOPBACK["pma"])
    want = [dp.pack(dp.prbs15_bits(x)) for x in (0x7FFF, 0x1234)]
    modes = [m for m in MODES if not (lose and m[1] & HOLD)]
    out = dict((m, {"resets": 0, "looks": 0, "slow": 0, "s": 0.0, "bad": [], "nolock": 0, "mark": 0, "shut": 0, "signs": []}) for m, _ in modes)
    bursts, each = int(sys.argv[2]), 1 if lose else int(sys.argv[3]) if len(sys.argv) > 3 else 20
    t0 = time.time()
    try:
        r.wr(b.T_CTL, 0)
        dctx.soft_reset(r, lanes)
        for p in (0, 1):
            for bank in (0, 1):
                dctx.write_copies(r, p, bank, 0, want[p])
        dctx.open_after_loss(r)
        for rnd in range(8):
            for name, ctl in modes:
                m = out[name]
                for _ in range(max(1, bursts // 8)):
                    r.wr(b.T_CTL, 0)
                    dctx.rx_soft_reset(r, lanes)
                    for l in lanes:
                        l.lb_relock()
                    m["nolock"] += sum(not l.wait_lock(0.2) for l in lanes)
                    r.wr(b.T_CTL, ctl)
                    if lose:
                        r.wr(b.T_CTL, ctl | REF_OFF)
                        time.sleep(0.001)
                        r.wr(b.T_CTL, ctl)
                        time.sleep(0.003)
                        m["signs"].append([r.rd(b.T_SIGNS + 4 * k) for k in range(4)] + [r.rd(b.T_AWAY)])
                        r.wr(b.T_CTL, 0)                                    # from here on with the gate, whatever the setting was
                        m["slow"] += not dctx.soft_reset(r, lanes)
                        m["resets"] += 1
                    for _ in range(0 if lose else each):
                        r.wr(dctx.CTRL, 1)
                        time.sleep(0.0002)
                        r.wr(dctx.CTRL, 0)
                        t = time.time()
                        time.sleep(0.0003)
                        while time.time() - t < 0.5 and not all(l.status()["tx_fsm_done"] for l in lanes):
                            pass
                        dt = time.time() - t
                        m["slow"] += dt > 0.4
                        m["s"] += dt
                        m["resets"] += 1
                        time.sleep(0.0003)              # the memories are read again before the next one
                    m["looks"] += 1
                    for c, p, bank in COPIES:
                        got = raw_copy(r, c, p, bank)
                        if got != want[p]:
                            m["bad"] += [(m["looks"], c, p, bank, w, want[p][w], got[w]) for w in range(dp.WORDS) if got[w] != want[p][w]]
                            dctx.write_copies(r, p, bank, 15 & ~(1 << c), want[p])
                    r.wr(dctx.PAT_ADDR, 0)
                    m["mark"] += bool(r.rd(dctx.STATUS) & dctx.ST_LOST)
                    try:
                        dctx.open_after_loss(r)
                    except dctx.PlaceError:
                        m["shut"] += 1
    finally:
        b.quiet(r)
        with open(sys.argv[1], "w") as f:
            json.dump(out, f)
    names = ("lane 0 sent", "lane 1 sent", "lane 0 reference", "lane 1 reference")
    for name, _ in modes:
        m = out[name]
        print("%-17s: %5d %s, damage found at %d of %d looks, %3d words (%s); %d resets not finished in time%s; %d times no lock before; "
              "\"reference lost\" noted %d times, not to be cleared %d times" % (
                  name, m["resets"], "lost references" if lose else "resets", len(set(x[0] for x in m["bad"])), m["looks"], len(m["bad"]),
                  ", ".join("%s %d" % (names[c], sum(x[1] == c for x in m["bad"])) for c in range(4)), m["slow"],
                  "" if lose else ", %.2f ms each" % (1e3 * m["s"] / max(1, m["resets"])), m["nolock"], m["mark"], m["shut"]))
        for k, what in enumerate(SIGNS if lose else ()):
            v = sorted(x[k] for x in m["signs"] if x[k] != NEVER)
            print("                    %-24s in %d of %d%s" % (what, len(v), len(m["signs"]), ", after %.3f, %.3f, %.3f us (least, middle, most)" % tuple(
                x * 0.008 for x in (v[0], v[len(v) // 2], v[-1])) if v else ""))
    if lose:
        gone = [x[4] * 0.008 for n in out for x in out[n]["signs"]]
        print("                    the reference was away for %.0f to %.0f us" % (min(gone), max(gone)))
    print("%.0f s, %.2f s a look" % (time.time() - t0, (time.time() - t0) / sum(m["looks"] for m in out.values())))


if __name__ == "__main__":
    main()
