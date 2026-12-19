"""qgeom.py OUT.json [k=v ...] (E17 Q2 pair corridor, agent 23f; system python): Q2 lane 1's pair as a centreline offset +-S/2
(P on the left normal: west going south, as E11), down a west column XW from YTW (E11's diagonal joins there), a U-turn at YB (45 degree chamfers C),
up an east column XE to YX, where N crosses over P on F.Cu (via at P - DV, bridge at 45 degrees, via at P + DV), then
both north to YTE (E11 turns north-east there) at E11's east column (P 52.0, N 52.4 when XE = 51.8).  Width W (E11's 0.17), S 0.4 (E11's)."""
import sys, json, math
A = dict(XW=47.35, YTW=74.7, YTE=79.4, YB=96.9, XE=51.8, C=0.6, YX=95.6, DV=0.5, S=0.4, W=0.17, VIA=0.45)
for kv in sys.argv[2:]:
    k, v = kv.split("=", 1); A[k] = v if k in ("BL", "PUSH") else float(v)
XW, YTW, YTE, YB, XE, C, YX, DV, S, W = (A[k] for k in ("XW", "YTW", "YTE", "YB", "XE", "C", "YX", "DV", "S", "W"))
cl = [(XW, YTW), (XW, YB - C), (XW + C, YB), (XE - C, YB), (XE, YB - C), (XE, YTE)]
def offset(pts, d):
    out = []
    for k, p in enumerate(pts):
        ns = []
        for a, b in ((pts[k - 1], p) if k > 0 else (None, None), (p, pts[k + 1]) if k + 1 < len(pts) else (None, None)):
            if a is None: continue
            dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy); ns.append((-dy / L, dx / L))
        if len(ns) == 1: n = ns[0]; f = 1.0
        else:
            n = (ns[0][0] + ns[1][0], ns[0][1] + ns[1][1]); m = math.hypot(*n); n = (n[0] / m, n[1] / m)
            f = 1.0 / (ns[0][0] * n[0] + ns[0][1] * n[1])
        out.append((round(p[0] + d * f * n[0], 3), round(p[1] + d * f * n[1], 3)))
    return out
P = offset(cl, S / 2); N = offset(cl, -S / 2)
# the east column: P at XE + S/2 throughout; N (XE - S/2) crosses at YX: via at (P - DV, YX), F bridge at 45 degrees to (P + DV,
# YX - 2 DV), then In2 to (P + S, ...) and north
px = XE + S / 2
Nlow = N[:-1] + [(N[-2][0], YX + (XE - S / 2 - (px - DV)))]          # up the column to the jog's start
v1 = (round(px - DV, 3), YX); v2 = (round(px + DV, 3), round(YX - 2 * DV, 3))
Nlow = Nlow + [v1]
Nhigh = [v2, (round(px + S, 3), round(v2[1] - (px + DV - (px + S)), 3)), (round(px + S, 3), YTE)]
geom = {"tracks": [["Net-(U103-Q2)", "In2.Cu", P, W], ["Net-(U103-Q2_N)", "In2.Cu", Nlow, W],
                   ["Net-(U103-Q2_N)", A.get("BL", "F.Cu"), [v1, v2], W], ["Net-(U103-Q2_N)", "In2.Cu", Nhigh, W]],
        "vias": [["Net-(U103-Q2_N)", v1[0], v1[1], A["VIA"]], ["Net-(U103-Q2_N)", v2[0], v2[1], A["VIA"]]],
        "params": A, "push": [kv for kv in A.get("PUSH", "").split(";") if kv] if isinstance(A.get("PUSH"), str) else []}
json.dump(geom, open(sys.argv[1], "w"), indent=1)
print("P", P); print("N", Nlow, "| F", [v1, v2], "|", Nhigh)
