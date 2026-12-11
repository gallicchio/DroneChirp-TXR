#!/usr/bin/env python3
"""cut_refused.py SLOW_IN SLOW_OUT RUN_LOG [--keep NET,...] [--json OUT]
-- (Pod layout agent 23, 2026-12-10; the 9f/g10 line) the plan items a planned build refused, taken out of the plan
it was built on: each "SLOW ROW REFUSED: NET on LAYER (x0, y0)-(x1, y1): ..." line of RUN_LOG removes that segment
from NET's line row on LAYER (a polyline row is split round it, its other segments kept as rows of their own), and
each "SLOW ROW REFUSED: via NET at (x, y): ..." removes NET's via row there.  Matching is to 0.012 mm, either way
round.  What is left of a cut net then goes to a plan trial (DRONECHIRP_TRIAL_PLAN), whose rejoin folds back with
tools/rc3/fold_stages.py --append, as for tools/rc3/cut_box.py's box cut.  Prints each net's items before and after
and any refusal it could not match (a row of another plan, or a stage the log names differently)."""
import json, math, re, sys

LAYERS = {"F.Cu": 0, "In2.Cu": 1, "B.Cu": 2, "In3.Cu": 3}
TOL = 0.012
SEG = re.compile(r"SLOW ROW REFUSED: (\S+) on (\S+) \(([-0-9.]+), ([-0-9.]+)\)-\(([-0-9.]+), ([-0-9.]+)\)")
VIA = re.compile(r"SLOW ROW REFUSED: via (\S+) at \(([-0-9.]+), ([-0-9.]+)\)")


def near(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1]) <= TOL


def main(a):
    opt = {}
    for k in ("--keep", "--json"):
        if k in a:
            i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    src, dst, log = a
    keep = set(opt.get("--keep", "").split(",")) - {""}
    d = json.load(open(src))
    full = {n.split("/")[-1]: n for n in d["nets"]}
    full.update({n: n for n in d["nets"]})
    segs, vias = [], []
    for line in open(log, errors="replace"):
        m = SEG.search(line)
        if m:
            segs.append((m.group(1), m.group(2), (float(m.group(3)), float(m.group(4))), (float(m.group(5)), float(m.group(6)))))
            continue
        m = VIA.search(line)
        if m:
            vias.append((m.group(1), (float(m.group(2)), float(m.group(3)))))
    before = {n: len(v["rows"]) for n, v in d["nets"].items()}
    unmatched, cut = [], {}
    for net, lay, p, q in segs:
        n = full.get(net)
        if n is None or net in keep or n in keep:
            unmatched.append("%s %s (%.2f, %.2f)-(%.2f, %.2f)%s" % (net, lay, p[0], p[1], q[0], q[1], " (kept)" if n else ""))
            continue
        L = LAYERS.get(lay)
        rows, hit = [], False
        for r in d["nets"][n]["rows"]:
            if hit or r[0] != "line" or r[2] != L:
                rows.append(r); continue
            pts = r[3]
            k = next((i for i in range(len(pts) - 1) if (near(pts[i], p) and near(pts[i + 1], q)) or
                      (near(pts[i], q) and near(pts[i + 1], p))), None)
            if k is None:
                rows.append(r); continue
            hit = True
            for part in (pts[:k + 1], pts[k + 1:]):
                if len(part) >= 2:
                    rows.append(["line", r[1], r[2], part, r[4]] + r[5:])
            cut.setdefault(n, []).append("%s (%.2f, %.2f)-(%.2f, %.2f)" % (lay, p[0], p[1], q[0], q[1]))
        if not hit:
            unmatched.append("%s %s (%.2f, %.2f)-(%.2f, %.2f)" % (net, lay, p[0], p[1], q[0], q[1]))
        d["nets"][n]["rows"] = rows
    for net, p in vias:
        n = full.get(net)
        if n is None or net in keep or n in keep:
            unmatched.append("via %s (%.2f, %.2f)" % (net, p[0], p[1])); continue
        rows = d["nets"][n]["rows"]
        k = next((i for i, r in enumerate(rows) if r[0] == "via" and near(r[2], p)), None)
        if k is None:
            unmatched.append("via %s (%.2f, %.2f)" % (net, p[0], p[1])); continue
        del rows[k]
        cut.setdefault(n, []).append("via (%.2f, %.2f)" % p)
    d.setdefault("_cuts", []).append("tools/rc3/cut_refused.py: %s's refusals (%d segments, %d vias): %d nets" % (
        log, len(segs), len(vias), len(cut)))
    json.dump(d, open(dst, "w"), indent=0)
    for n in sorted(cut, key=lambda s: s.split("/")[-1]):
        print("cut %-32s %4d -> %4d rows  (%d items: %s)" % (n.split("/")[-1], before[n], len(d["nets"][n]["rows"]),
              len(cut[n]), "; ".join(cut[n][:5]) + (" ..." if len(cut[n]) > 5 else "")))
    for u in unmatched:
        print("NOT MATCHED: " + u)
    if "--json" in opt:
        json.dump({n: {"before": before[n], "after": len(d["nets"][n]["rows"]), "cut": c} for n, c in cut.items()},
                  open(opt["--json"], "w"), indent=1)
    print("cut_refused: %d nets cut, %d refusals not matched -> %s" % (len(cut), len(unmatched), dst))


if __name__ == "__main__":
    main(sys.argv[1:])
