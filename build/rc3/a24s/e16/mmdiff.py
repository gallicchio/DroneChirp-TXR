#!/usr/bin/env python3
"""mmdiff.py BASELINE_TSV TEST_TSV [BOXES] (E16, pod agent 24): the removals (local_plan_removed.tsv) of a held build with
a change (TEST) against those of the no-change held build (BASELINE, test 2).  With no change, a pass run on the base's
final copper still lays some things otherwise (its own result already stands where it would go): those MISMATCHes are
the passes' own state-dependence, not the change's.  The change's ripple is TEST's MISMATCH rows that BASELINE lacks.
Prints per pass: MISMATCH in TEST, in BASELINE, only in TEST (the change's), only in BASELINE; then the rows only in TEST,
with the distance of each from the nearest box when BOXES ("x0,y0,x1,y1;...", KiCad mm) is given."""
import collections, math, re, sys


def rows(p):
    out = []
    for l in open(p):
        f = l.rstrip("\n").split("\t")
        if len(f) == 6 and f[0] != "pass":
            out.append(tuple(f))
    return out


def dist(where, boxes):
    pts = [(float(a), float(b)) for a, b in re.findall(r"\(([-0-9.]+), ([-0-9.]+)\)", where)]
    if not pts or not boxes:
        return None
    best = 1e9
    for x, y in pts:
        for b in boxes:
            dx = max(b[0] - x, 0, x - b[2])
            dy = max(b[1] - y, 0, y - b[3])
            best = min(best, math.hypot(dx, dy))
    return best


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    A, B = rows(sys.argv[1]), rows(sys.argv[2])
    if not A or not B:
        print("an empty list")
        return 2
    boxes = []
    if len(sys.argv) > 3:
        for s in sys.argv[3].split(";"):
            if s.strip():
                x0, y0, x1, y1 = map(float, s.split(","))
                boxes.append((min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
    key = lambda r: (r[0], r[2], r[3], r[4], r[5])
    ma = collections.Counter(key(r) for r in A if r[1] == "MISMATCH")
    mb = collections.Counter(key(r) for r in B if r[1] == "MISMATCH")
    only_b, only_a = mb - ma, ma - mb
    passes = sorted({k[0] for k in ma} | {k[0] for k in mb})
    print("removals: baseline %d (%d MISMATCH), test %d (%d MISMATCH); MISMATCH only in test %d, only in baseline %d" % (
        len(A), sum(ma.values()), len(B), sum(mb.values()), sum(only_b.values()), sum(only_a.values())))
    print("%-22s %8s %8s %10s %10s" % ("pass", "test", "baseline", "only test", "only base"))
    for p in passes:
        f = lambda c: sum(n for k, n in c.items() if k[0] == p)
        print("%-22s %8d %8d %10d %10d" % (p, f(mb), f(ma), f(only_b), f(only_a)))
    print("MISMATCH rows only in the test (the change's ripple outside the boxes):")
    for k in sorted(only_b.elements(), key=lambda k: (k[0], k[3], k[4])):
        d = dist(k[4], boxes)
        print("  %-18s %-4s %-5s %-24s %s%s" % (k[0], k[1], k[2], k[3].split("/")[-1][:24], k[4],
                                               "" if d is None else "  [%.1f mm from a box]" % d))
    return 0


if __name__ == "__main__":
    sys.exit(main())
