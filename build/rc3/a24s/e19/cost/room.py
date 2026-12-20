"""room.py PAIRGAP_ANY.json DUMP.json [GAP] (E19 cost estimate; system python + numpy; reads only).
For each run pairgap.py found (run it with --min 0 for every length), the room its net A has on the side away from
net B: along the run (samples every 0.05 mm on A's tracks inside the run's box, outside 2 mm of A's own pads), the
edge-to-edge distance from A's track to the nearest copper of any third net (not A's group, not B's group) on the
same layer whose direction is away from B (tracks and vias from the dump; pads as 0.25 mm discs on F/B, whose sizes the
dump lacks).  Needed: the shift GAP - gap; room left after it = far-side distance - 0.16 (the grid's clearance) - shift.
Prints per run: layer, A, B, length, gap, shift, min / median far-side room; "local" when the median room covers the
shift, else "TIGHT"."""
import sys, json, math, collections
import numpy as np
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import pairgap as PG
runs_doc, dump = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
GAP = float(sys.argv[3]) if len(sys.argv) > 3 else 0.5
n2g = {n: g for g, ns in PG.G.items() for n in ns}
byL = collections.defaultdict(list)
for n, L, a, b, hw in dump["tracks"]:
    byL[L].append((n, a, b, hw))
vias = [(n, p, w / 2) for n, p, w in dump["vias"]]
pads = collections.defaultdict(list)
for n, ref, p in dump["pads"]:
    pads[n].append(p)
def pts_of(n, L, box):
    out = []
    for m, a, b, hw in byL[L]:
        if m != n: continue
        ln = math.hypot(b[0] - a[0], b[1] - a[1]); k = max(1, int(ln / 0.05))
        for t in (np.arange(k) + 0.5) / k:
            x, y = a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])
            if box[0] - 0.06 <= x <= box[2] + 0.06 and box[1] - 0.06 <= y <= box[3] + 0.06:
                if all(math.hypot(x - px, y - py) > 2.0 for px, py in pads.get(n, [])):
                    out.append((x, y, hw))
    return out
def segpt(px, py, a, b):
    ax, ay = b[0] - a[0], b[1] - a[1]; L2 = ax * ax + ay * ay
    t = 0 if L2 == 0 else max(0, min(1, ((px - a[0]) * ax + (py - a[1]) * ay) / L2))
    return a[0] + t * ax, a[1] + t * ay
r = runs_doc[0]
print("== %s  (shift to %.2f mm)" % (sys.argv[2], GAP))
tot = collections.Counter()
for p in r["pairs"]:
    for w in p["worst"]:
        L, A, Bs, gA, gB = w["layer"], w["netA"], w["netB"], w["gA"], w["gB"]
        S = pts_of(A, L, w["box"])
        if not S: continue
        third = [(m, a, b, hw) for m, a, b, hw in byL[L] if n2g.get(m) not in (gA, gB)]
        ta = np.array([t[1] for t in third]); tb = np.array([t[2] for t in third]); th = np.array([t[3] for t in third])
        vt = [(p_, rr) for m, p_, rr in vias if n2g.get(m) not in (gA, gB)]
        if L in ("F.Cu", "B.Cu"):
            vt += [(p_, 0.25) for m, ps in pads.items() if n2g.get(m) not in (gA, gB) for p_ in ps]
        va = np.array([v[0] for v in vt]); vr = np.array([v[1] for v in vt])
        Bseg = [(a, b, hw) for m, a, b, hw in byL[L] if m in Bs]
        room = []
        for x, y, hw in S:
            # direction to B
            best = None
            for a, b, hb in Bseg:
                qx, qy = segpt(x, y, a, b); d = math.hypot(qx - x, qy - y)
                if best is None or d < best[0]: best = (d, qx - x, qy - y)
            ux, uy = best[1] / (best[0] or 1), best[2] / (best[0] or 1)
            dmin = 9.0
            if len(ta):
                dx, dy = tb[:, 0] - ta[:, 0], tb[:, 1] - ta[:, 1]; L2 = dx * dx + dy * dy
                t = np.clip(np.where(L2 > 0, ((x - ta[:, 0]) * dx + (y - ta[:, 1]) * dy) / np.where(L2 > 0, L2, 1), 0), 0, 1)
                qx, qy = ta[:, 0] + t * dx - x, ta[:, 1] + t * dy - y
                d = np.hypot(qx, qy) - th - hw
                away = (qx * ux + qy * uy) < 0
                if away.any(): dmin = min(dmin, float(d[away].min()))
            if len(va):
                qx, qy = va[:, 0] - x, va[:, 1] - y
                d = np.hypot(qx, qy) - vr - hw
                away = (qx * ux + qy * uy) < 0
                if away.any(): dmin = min(dmin, float(d[away].min()))
            room.append(dmin)
        shift = max(0.0, GAP - w["gap"])
        left = np.array(room) - 0.16 - shift
        verdict = "local" if np.median(left) >= 0 else "TIGHT"
        tot[verdict] += w["length"]
        print("  %-7s %-18s vs %-24s %6.2f mm  gap %.3f  shift %.3f  far side %.2f..%.2f (median %.2f)  room after shift: min %+.2f median %+.2f  %s" % (
            L, A, ",".join(Bs)[:24], w["length"], w["gap"], shift, min(room), max(room), float(np.median(room)), left.min(), float(np.median(left)), verdict))
print("  total: %s" % ", ".join("%s %.1f mm" % kv for kv in sorted(tot.items())))
