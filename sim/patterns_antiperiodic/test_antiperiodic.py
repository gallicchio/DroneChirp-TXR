#!/usr/bin/env python3
"""sim/patterns_antiperiodic/test_antiperiodic.py - what every file in this folder must be, and what metrics.json says.

Part 1, the files alone (numpy only; its own reader, no code of the designer's):
  chars       nothing but the characters 0 and 1
  length      2M bits; a multiple of 400 (the in-flight monitor's rule: whole 40-bit words and whole decimation
              groups) and of 160 (so every harmonic of 62.5 MHz is an EVEN multiple of fb / 2M); 40 to 163,759 bits
              (the 25F's pattern RAM; the 45F holds 409,559)
  inverse     the second half is the first half inverted, bit for bit (folded on M bits it sums to exactly zero)
  even terms  the duty-cycle term x[n] x[n-1] repeats after M bits, bit for bit; in the spectrum it has nothing on an
              odd line and the pattern nothing on an even one, so no line of the term lands on a comb line
  clocks      no harmonic of 62.5 MHz up to fb / 2 is a line of the pattern
  pair        D_5_anti8000 played twice shares no line with D_5_anti16000
Part 2, planted faults: each of five wrong patterns must be caught by the check named for it, or this test fails.
Part 3, the numbers (needs build/integrated_filters_curves.npz, here or in the sister repository):
  metrics.json is what metrics.py computes now; the shipped patterns' numbers agree with a stored
  build/pattern_gen.json where one is at hand; each candidate's cost J is at or under the shipped pattern's of its
  row; none of its M paired flips lowers J; the designer's fast move agrees with the cost computed from scratch; the
  effective fraction by measure() agrees with the one in the cost.

    ~/.local/micromamba/envs/em/bin/python sim/patterns_antiperiodic/test_antiperiodic.py
    ... --structure-only          parts 1 and 2 (no filter curves needed)
Exit status 1 if anything fails.  Without --structure-only, missing filter curves are a failure, not a skip.
"""
import glob
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.dirname(HERE)
FB = 5.0e9
CLOCK_HZ = 62.5e6
RAM_25F, RAM_45F = 163759, 409559           # gateware/soc.py PATTERN_DEPTH: 40 (depth - 2) + 39 bits
fails = []
count = 0


def check(what, ok, detail=""):
    global count
    count += 1
    if not ok:
        fails.append(what)
    print("%s  %s%s" % ("ok  " if ok else "FAIL", what, (": " + detail) if detail else ""))


def structure(text):
    """Every structural check of one file's text.  {name: (passed, detail)}."""
    r = {}
    bad = sorted(set(text) - {"0", "1"})
    r["chars"] = (not bad, "other characters: %r" % bad if bad else "%d characters, all 0 or 1" % len(text))
    x = np.array([1 if c == "1" else -1 for c in text if c in "01"], dtype=np.int64)
    n = len(x)
    M = n // 2
    r["length"] = (n % 2 == 0 and n % 400 == 0 and n % 160 == 0 and 40 <= n <= RAM_25F,
                   "%d bits (%% 400 = %d, %% 160 = %d)" % (n, n % 400, n % 160))
    if n < 4 or n % 2:
        for k in ("inverse", "even terms", "clocks"):
            r[k] = (False, "no two halves")
        return r, x
    wrong = int(np.count_nonzero(x[M:] != -x[:M]))
    r["inverse"] = (wrong == 0, "%d of %d bits of the second half are not the first half's inverted" % (wrong, M))
    s = x * np.roll(x, 1)                                   # the duty-cycle term: +1 no edge, -1 an edge
    X, S = np.fft.fft(x), np.fft.fft(s)
    k = np.arange(n)
    odd = k % 2 == 1
    s_rep = int(np.count_nonzero(s[M:] != s[:M]))
    both = int(np.count_nonzero((np.abs(X) > 1e-6 * n) & (np.abs(S) > 1e-6 * n) & (k > 0)))
    r["even terms"] = (s_rep == 0 and np.abs(S[odd]).max() <= 1e-9 * n and np.abs(X[~odd]).max() <= 1e-9 * n
                       and both == 0,
                       "term not repeating at %d bits; largest term on an odd line %.1e, largest pattern line on an "
                       "even one %.1e (of %d); lines holding both: %d" % (s_rep, np.abs(S[odd]).max(),
                                                                         np.abs(X[~odd]).max(), n, both))
    hmax = int((FB / 2) // CLOCK_HZ)
    on = []
    for h in range(1, hmax + 1):
        kk = h * CLOCK_HZ * n / FB                          # the line's number, if it is one
        if abs(kk - round(kk)) < 1e-9 and abs(X[int(round(kk)) % n]) > 1e-6 * n:
            on.append(h)
    r["clocks"] = (not on, "%d of %d harmonics of 62.5 MHz up to %.0f MHz are lines of the pattern" % (
        len(on), hmax, FB / 2e6))
    return r, x


def read(path):
    with open(path) as fh:
        return fh.read()


# ---- part 1: the files ----------------------------------------------------------------------------------------------
print("part 1: the files")
files = sorted(glob.glob(os.path.join(HERE, "*.txt")))
check("there are pattern files in this folder", len(files) > 0, "%d" % len(files))
xs = {}
for path in files:
    name = os.path.basename(path)[:-4]
    r, xs[name] = structure(read(path))
    for k, (ok, detail) in r.items():
        check("%s: %s" % (name, k), ok, detail)
if "D_5_anti16000" in xs and "D_5_anti8000" in xs:
    X = np.fft.fft(xs["D_5_anti16000"])
    Y = np.fft.fft(np.tile(xs["D_5_anti8000"], 2))
    n = len(X)
    shared = int(np.count_nonzero((np.abs(X) > 1e-6 * n) & (np.abs(Y) > 1e-6 * n)))
    check("pair: D_5_anti8000 played twice shares no line with D_5_anti16000", shared == 0 and len(Y) == n,
          "%d lines hold both; the one has %d lines, the other %d" % (
              shared, np.count_nonzero(np.abs(X) > 1e-6 * n), np.count_nonzero(np.abs(Y) > 1e-6 * n)))
else:
    check("pair: D_5_anti16000 and D_5_anti8000 are both here", False)

# ---- part 2: planted faults -----------------------------------------------------------------------------------------
print("part 2: planted faults (each must be caught)")
rng = np.random.default_rng(7)
good = read(files[0]) if files else "01" * 200


def planted(what, text, must_fail):
    r, _ = structure(text)
    caught = [k for k in must_fail if not r[k][0]]
    check("planted: %s is caught by %s" % (what, ", ".join(must_fail)), caught == list(must_fail),
          "; ".join("%s: %s" % (k, r[k][1]) for k in must_fail))


i = int(rng.integers(len(good)))
planted("one flipped bit (bit %d of %s)" % (i, os.path.basename(files[0]) if files else "-"),
        good[:i] + ("1" if good[i] == "0" else "0") + good[i + 1:], ("inverse", "even terms"))
planted("the shipped D_5.txt, an ordinary pattern", read(os.path.join(SIM, "patterns_edge", "D_5.txt")).strip(),
        ("inverse", "even terms", "clocks"))
half = good[:len(good) // 2]
planted("a half played twice, [q, q]", half + half, ("inverse", "even terms", "clocks"))
q = "".join(rng.choice(["0", "1"], size=4040))
planted("[q, -q] of 8080 bits, not a multiple of 160", q + "".join("1" if c == "0" else "0" for c in q),
        ("length", "clocks"))
planted("a file with a line break inside", good[:100] + "\n" + good[100:], ("chars",))
r, _ = structure(q[:4000] + "".join("1" if c == "0" else "0" for c in q[:4000]))
check("planted the other way: a random [q, -q] of 8000 bits passes every check", all(v[0] for v in r.values()),
      ", ".join(k for k, v in r.items() if not v[0]))

# ---- part 3: the numbers --------------------------------------------------------------------------------------------
if "--structure-only" in sys.argv:
    print("part 3 not run (--structure-only): metrics.json is not compared with a fresh computation")
else:
    print("part 3: the numbers")
    sys.path.insert(0, HERE)
    try:
        import metrics as MT
        D = MT.D
        res = json.loads(json.dumps(MT.compute()))
    except SystemExit as exc:                               # no filter curves
        res = None
        check("the rows' filter curves are at hand", False, str(exc))
    if res is not None:
        check("the files here are the candidates of metrics.py, no more and no fewer",
              sorted(xs) == sorted(MT.CANDIDATES), "%s against %s" % (sorted(xs), sorted(MT.CANDIDATES)))
        with open(MT.OUT) as fh:
            stored = json.load(fh)
        d = MT.differences(stored, res)
        check("metrics.json is what metrics.py computes now (to %.0e)" % MT.TOL, not d, "; ".join(d[:4]))
        twisted = json.loads(json.dumps(stored))
        twisted["candidates"]["D_5_anti16000"]["measure"]["notch_db"]["L5"] += 1e-6
        check("planted: metrics.json with one number changed by 1e-6 is caught", len(MT.differences(twisted, res)) == 1)
        rows = MT.stored_comparison(res)
        full = [os.path.relpath(p, os.path.dirname(D.ROOT)) for p, same, differ in rows if not differ]
        if rows:
            check("shipped patterns: pattern_gen.measure() and the cost give what a stored build/pattern_gen.json holds",
                  bool(full), "agrees with %s; looked at %s" % (full or "none", ", ".join(
                      "%s (%d of %d rows)" % (os.path.relpath(p, os.path.dirname(D.ROOT)), len(s_), len(s_) + len(d_))
                      for p, s_, d_ in rows)))
        else:
            print("      no build/pattern_gen.json at hand: the shipped numbers are held against metrics.json alone")
        for name, c in res["candidates"].items():
            sh = res["shipped"][c["row"] + "_5"]
            check("%s: cost J at or under the shipped %s_5's" % (name, c["row"]), c["J"] <= sh["J"],
                  "%.4f against %.4f" % (c["J"], sh["J"]))
            check("%s: none of its %d paired flips lowers J" % (name, c["bits"] // 2), c["improving_moves"] == 0,
                  "%d do" % c["improving_moves"])
            check("%s: effective fraction by measure() and by the cost agree" % name,
                  abs(c["measure"]["effective_fraction"] * c["inv_eff"] - 1) < 1e-9,
                  "%.9f against %.9f" % (c["measure"]["effective_fraction"], 1 / c["inv_eff"]))
            x = D.load_bits(os.path.join(HERE, name + ".txt"))
            P = D.Search(c["row"], c["bits"])
            st, J, worst = D.State(P, x.copy()), P.cost(x), 0.0
            for j in rng.choice(P.M, 20, replace=False):
                y = x.copy()
                y[j], y[j + P.M] = -y[j], -y[j + P.M]
                worst = max(worst, abs(st.delta(int(j))[0] - (P.cost(y) - J)))
            check("%s: the designer's fast move agrees with the cost from scratch (20 moves)" % name, worst < 1e-9,
                  "largest difference %.1e" % worst)
        for name, c in res["shipped"].items():
            check("%s (shipped): effective fraction by measure() and by the cost agree" % name,
                  abs(c["measure"]["effective_fraction"] * c["inv_eff"] - 1) < 1e-9)

print("%d checks, %d failed%s" % (count, len(fails), "" if not fails else ": " + "; ".join(fails)))
sys.exit(1 if fails else 0)
