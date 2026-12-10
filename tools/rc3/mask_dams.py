#!/usr/bin/env python3
"""mask_dams.py BOARD [--min 0.10] [--json OUT] [--top N] -- (Pod layout agent 19, 2026-12-09; the coordinator's finish
item (c), CostasLink-FMC rev B's lesson "KiCad's solder-mask bridge check finds only openings that overlap": with the
board's solder_mask_min_width at 0 a thin dam passes DRC)

Every pair of pads of different nets (a netless pad counts as its own net) whose copper lies on the same outer face:
the dam is the copper shapes' distance less both pads' solder-mask expansion on that face (KiCad's own effective
expansion: the pad's, else its footprint's, else the board's).  The copper distance is found by bisection on SHAPE
Collide (to 0.001 mm).  Fails under --min (JLCPCB green: 0.10 mm; other colours 0.13).  Prints the narrowest dams and
the count under the limit; exit 1 if any.  KiCad's Python (re-execs itself)."""
import collections, json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(os.path.dirname(os.path.dirname(HERE)), "gen")]
if "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:]))
sys.argv.remove("--inside")
import pcbnew                                                           # noqa: E402
import board_info as BI                                                 # noqa: E402

F, mm = pcbnew.FromMM, pcbnew.ToMM
REACH = 0.6           # mm: pairs farther apart than this (copper bounding boxes) cannot make a dam under the limit


def dist(sa, sb, hi=REACH + 0.2):
    """Copper distance (mm) of two SHAPE_POLY_SETs, by bisection on Collide."""
    if sa.Collide(sb, 0):
        return 0.0
    lo = 0.0
    if not sa.Collide(sb, F(hi)):
        return hi
    for _ in range(12):
        mid = (lo + hi) / 2
        if sa.Collide(sb, F(mid)):
            hi = mid
        else:
            lo = mid
    return hi


def main(a):
    opt = {}
    for k in ("--min", "--json", "--top"):
        if k in a:
            i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    lim = float(opt.get("--min", 0.10)); top = int(opt.get("--top", 15))
    b = pcbnew.LoadBoard(a[0])
    ox, oy = BI.ORIGIN
    rows = []
    for L, mL in ((pcbnew.F_Cu, pcbnew.F_Mask), (pcbnew.B_Cu, pcbnew.B_Mask)):
        pads = []
        for f in b.GetFootprints():
            for p in f.Pads():
                if not p.IsOnLayer(L) or not p.IsOnLayer(mL):
                    continue
                sh = p.GetEffectivePolygon(L, pcbnew.ERROR_INSIDE)
                if sh.OutlineCount() == 0:
                    continue
                bb = sh.BBox()
                exp = mm(p.GetSolderMaskExpansion(mL))
                net = p.GetNetname() or ("<%s.%s>" % (f.GetReference(), p.GetNumber()))
                pads.append((p, f.GetReference(), net, sh, (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()),
                                                            mm(bb.GetBottom())), exp))
        grid = collections.defaultdict(list)
        for i, q in enumerate(pads):
            x0, y0, x1, y1 = q[4]
            for gx in range(int(x0 // 1), int(x1 // 1) + 1):
                for gy in range(int(y0 // 1), int(y1 // 1) + 1):
                    grid[(gx, gy)].append(i)
        seen = set()
        for cell, ids in grid.items():
            near = set()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    near.update(grid.get((cell[0] + dx, cell[1] + dy), ()))
            for i in ids:
                for j in near:
                    if j <= i or (i, j) in seen:
                        continue
                    seen.add((i, j))
                    A, B = pads[i], pads[j]
                    if A[2] == B[2]:
                        continue
                    ba, bb_ = A[4], B[4]
                    gap = max(ba[0] - bb_[2], bb_[0] - ba[2], ba[1] - bb_[3], bb_[1] - ba[3], 0.0)
                    if gap > REACH:
                        continue
                    d = dist(A[3], B[3])
                    dam = d - A[5] - B[5]
                    if dam < lim + 0.05:
                        c = A[0].GetPosition()
                        rows.append(dict(face=b.GetLayerName(L), a="%s.%s" % (A[1], A[0].GetNumber()), b="%s.%s" % (
                            B[1], B[0].GetNumber()), net_a=A[2].split("/")[-1], net_b=B[2].split("/")[-1],
                            copper=round(d, 3), exp_a=round(A[5], 4), exp_b=round(B[5], 4), dam=round(dam, 3),
                            at=(round(mm(c.x) - ox, 2), round(mm(c.y) - oy, 2))))
    rows.sort(key=lambda r: r["dam"])
    bad = [r for r in rows if r["dam"] < lim - 1e-9]
    for r in rows[:top]:
        print("%s %s %-10s %-10s copper %.3f, mask %+.4f / %+.4f -> dam %.3f mm  (%s / %s) at (%.2f, %.2f)" % (
            "FAIL" if r in bad else "    ", r["face"], r["a"], r["b"], r["copper"], r["exp_a"], r["exp_b"], r["dam"],
            r["net_a"], r["net_b"], r["at"][0], r["at"][1]))
    print("mask_dams: %d pad pairs of different nets with a dam under %.2f mm (of %d under %.2f listed)" % (
        len(bad), lim, len(rows), lim + 0.05))
    if "--json" in opt:
        json.dump(rows, open(opt["--json"], "w"), indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
