#!/usr/bin/env python3
"""analyse_places.py FILE.json - what places.py recorded, on the PC (numpy).  Exit 0 when every reset put both patterns in one place."""
import collections
import json
import sys

import numpy as np

import analyse_beats as ab

UI, EIGHTH = ab.UI, 4 * ab.UI           # ps
HALF_BIT = UI / 2


def wrap(x, m):
    return (np.asarray(x, dtype=float) + m / 2.0) % m - m / 2.0


def middle(x, m):
    return np.angle(np.exp(2j * np.pi * np.asarray(x, dtype=float) / m).mean()) / (2 * np.pi) * m


def about(x, m):
    """each value's distance from their middle, on a circle: twice, because a few far ones pull the first middle"""
    d = wrap(np.asarray(x) - middle(x, m), m)
    return wrap(d - np.median(d), m)


def after_p2c(p2c, rx):
    """by how many ps the receive word clock's edges come after P2C_CLK's, modulo an eighth of P2C_CLK's period.  Eight word clocks are five
    of P2C_CLK, so against one another their edges take eight places an eighth apart: the eighth harmonic is what stands still."""
    j = np.searchsorted(p2c, rx) - 1
    per = np.median(np.diff(p2c))
    d = [(t - p2c[i]) / (p2c[i + 1] - p2c[i]) for t, i in zip(rx, j) if 0 <= i < len(p2c) - 1 and p2c[i + 1] - p2c[i] < 1.5 * per]
    return -np.angle(np.exp(2j * np.pi * 8 * np.array(d)).mean()) / (2 * np.pi) % 1 * EIGHTH


def main(path):
    d = json.load(open(path))
    good = [x for x in d if x["ok"]]
    bad = 0

    def say(ok, text):
        nonlocal bad
        bad += not ok
        print("%s %s" % ("PASS" if ok else "FAIL", text))
    say(len(good) == len(d) and len(d) > 0, "%d of %d resets: dctx.py start ended well (%.2f s each)" % (len(good), len(d), np.mean([x["s"] for x in good]) if good else 0))
    say(all(all(x["lock"]) and not any(x["err"]) for x in good), "both checkers locked and without an error after each")
    say(all(b[3] for x in good for b in x["bits"]), "each pattern's first 40 bits found again in the raw bits, always at one bit of the word")
    for n in (0, 1):
        p = [round(v) % 5 for v in (x["word0"][n][0] for x in good)]
        print("     lane %d: its word 0 stood in places %s (eighths modulo one word): what the turning has to cure" % (n, dict(collections.Counter(p))))
        w = about([4 * x["word0"][n][0] + x["turns"][n] for x in good], 6000)        # the pad's edge is tagged to 4 bits
        say(abs(w).max() < 2, "lane %d, sent: word 0 at the TRIG pad and the turn, together: within %.1f bits of one place (limit 2, half a step)" % (n, abs(w).max()))
    for n in (0, 1):
        v = np.array([4 * x["bits"][n][0] + x["bits"][n][2] for x in good])
        k = about(v, 6000)
        words = np.round(k / 20.0)
        # a tag has steps of 4 bits, so tag plus bit of the word reads up to 4 bits early, by an amount that only the bit modulo 4 decides:
        # compare resets of one such class with each other, and the classes' middles with 4 bits
        k -= 20 * words
        cls = np.array([x["bits"][n][2] % 4 for x in good])
        mid = {c: np.median(k[cls == c]) for c in set(cls)}
        off = np.array([v - mid[c] for v, c in zip(k, cls)])
        window = max(mid.values()) - min(mid.values())
        print("     lane %d, received: whole words more or less, from the receiver's buffer: %s" % (n, dict(collections.Counter(int(w) for w in words))))
        say(abs(off).max() < 2 and window < 4.5, "lane %d, received: bit 0 within %.1f bits of one place (limit 2, half a step), %d of 4 classes seen, "
            "%.1f bits apart (limit 4.5: one tag)" % (n, abs(off).max(), len(mid), window))
    if all("log" in x for x in good) and good:
        fine, rel = [[], []], []
        for x in good:
            c = ab.channels(x["log"])
            rot = [x["bits"][n][2] for n in (0, 1)]
            r = [ab.lead(c[1], c[3 + n])[0] + rot[n] * UI for n in (0, 1)]
            rel.append(r[1] - r[0])
            for n in (0, 1):
                fine[n].append(after_p2c(c[5], c[3 + n]) + rot[n] * UI)
        s = about(rel, ab.WORD)
        say(abs(s).max() < HALF_BIT, "lane 1's bits after lane 0's: rms %.0f ps, at most %.0f ps from their middle, all %d resets (limit %.0f, half a bit; the "
            "places are 1067 apart)" % (s.std(), abs(s).max(), len(s), HALF_BIT))
        for n in (0, 1):
            s = about(fine[n], EIGHTH)
            say(abs(s).max() < HALF_BIT, "lane %d's bits against P2C_CLK, modulo 4 bits: rms %.0f ps, at most %.0f ps (limit %.0f)" % (n, s.std(), abs(s).max(), HALF_BIT))
    print("ALL PASSED" if not bad else "%d FAILED" % bad)
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
