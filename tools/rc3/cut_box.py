#!/usr/bin/env python3
"""cut_box.py SLOW_IN SLOW_OUT --box x0,y0,x1,y1[;x0,y0,x1,y1...] [--nets A,B | --all] [--layers 2] [--margin 0.3]
   [--keep NET,...] [--json OUT]
-- (Pod layout agent 23, 2026-12-10; the 9f/g10 line) plan rows taken out of a gen/rc3_slow.json-form plan where a
moved part or a new pour needs the room: every row item of the named nets (or --all nets but --keep) that comes within
--margin mm of one of the boxes (board frame, the file's own frame: rc3_slow.json is grown), lines only on the router
layers in --layers (default every layer; 0 F.Cu, 1 In2.Cu, 2 B.Cu, 3 In3.Cu), vias always (a via passes every layer).
A line's distance is its centre line's less half its width; a via's, its centre's less its pad radius.  Prints each
net's items before and after and what was cut; the cut nets' rows then go to a plan trial (DRONECHIRP_TRIAL_PLAN for a
net cut whole or nearly, the trial's rejoin folded back by tools/rc3/fold_stages.py --append for a partial cut), as
tools/rc3/cut_rows.py's pad-radius cut does round a walled pad.  Unlike cut_rows.py it needs no board: the boxes are
given."""
import json, math, sys


def seg_box(a, b, box):
    """Distance from segment a-b to an axis-aligned box (0 inside)."""
    x0, y0, x1, y1 = box

    def pt(p):
        dx = max(x0 - p[0], 0.0, p[0] - x1)
        dy = max(y0 - p[1], 0.0, p[1] - y1)
        return math.hypot(dx, dy)
    n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.02))
    return min(pt((a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)) for i in range(n + 1))


def main(a):
    opt = {}
    for k in ("--box", "--nets", "--layers", "--margin", "--keep", "--json"):
        if k in a:
            i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    allnets = "--all" in a
    if allnets:
        a.remove("--all")
    src, dst = a
    boxes = [tuple(float(v) for v in b.split(",")) for b in opt["--box"].split(";") if b]
    layers = set(int(v) for v in opt["--layers"].split(",")) if "--layers" in opt else None
    m = float(opt.get("--margin", "0.3"))
    keep = set(opt.get("--keep", "").split(",")) - {""}
    want = set(opt.get("--nets", "").split(",")) - {""}
    d = json.load(open(src))
    cut = {}
    for net, v in d["nets"].items():
        short = net.split("/")[-1]
        if short in keep or net in keep:
            continue
        if not allnets and short not in want and net not in want:
            continue
        rows = []
        gone = []
        for r in v["rows"]:
            hit = False
            if r[0] == "via":
                rad = (r[3][0] if len(r) > 3 and isinstance(r[3], list) else 0.45) / 2
                hit = any(seg_box(r[2], r[2], b) - rad < m for b in boxes)
            elif r[0] == "line":
                if layers is None or r[2] in layers:
                    w = r[4] / 2
                    pts = r[3]
                    hit = any(seg_box(p, q, b) - w < m for p, q in zip(pts, pts[1:]) for b in boxes)
            (gone if hit else rows).append(r)
        if gone:
            cut[net] = {"before": len(v["rows"]), "after": len(rows), "cut": gone}
            v["rows"] = rows
    d.setdefault("_cuts", []).append("tools/rc3/cut_box.py: boxes %s margin %.2f layers %s: %d nets" %
                                     (opt["--box"], m, sorted(layers) if layers else "all", len(cut)))
    json.dump(d, open(dst, "w"), indent=0)
    for net, c in sorted(cut.items(), key=lambda kv: kv[0].split("/")[-1]):
        print("cut %-32s %4d -> %4d items  (%s)" % (net.split("/")[-1], c["before"], c["after"],
              ", ".join("%s L%s" % (r[0], r[2]) if r[0] == "line" else "via (%.2f, %.2f)" % tuple(r[2]) for r in c["cut"][:6])
              + (" ..." if len(c["cut"]) > 6 else "")))
    if "--json" in opt:
        json.dump({n: {k: c[k] for k in ("before", "after")} for n, c in cut.items()}, open(opt["--json"], "w"), indent=1)
    print("cut_box: %d nets cut -> %s" % (len(cut), dst))


if __name__ == "__main__":
    main(sys.argv[1:])
