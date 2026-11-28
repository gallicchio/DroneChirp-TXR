"""heater_tj.py DUMP.json PLATE_5V0.json PLATE_5V5.json [--json OUT] [--add Q50x:x,y;x,y;... ...]
(Pod fix agent 7, 2026-11-27, RC2.1) The heater pass transistors' junction temperature on the routed board: the
standing Tj gate (the coordinator's, after DroneChirp-ECP5's docs/THERMAL.md 11.1 and the Pod release agent's
build/podrel/heater/q_local.py and pod_tj.py).

Tj = the board under the transistor + P x theta.
- The board under it: tools/podfix/heater_tj_plate.py's plate (sim/thermal_layout as the P2f gate: placed, zone h 3.84,
  the nominal h and the cover's four variants, the board's measured bridges), the max over the Q's 5 x 5 mm patch.
  - steady: each case's solved powers, the transistor at its solved power;
  - the hot-day bound: one group held at the worst linear point I* = V / (2 x 11 ohm) (0.568 W at 5.0 V, 0.688 W at
    5.5 V), the others as solved.  A closed loop cannot sit there, so it is conservative.
- theta = Rth(j-sp) 16 K/W (Nexperia BCP56 rev 9, Table 7) + the tab's path into the planes, from a three-sheet model
  of the board's own collector copper on B.Cu (heater_tj_dump.py: pads, tracks, zone fills), on a 0.1 mm grid in a
  30 mm window: B.Cu where the collector copper is, In4 (solid ground, 0.0152 mm, 0.2104 mm of 7628 above B.Cu), the
  rest of the sheet lumped (sim/thermal.sheet() less B.Cu's and In4's shares) through the 0.40 mm core, edges held at 0
  at 14 mm; less the plate model's own rise over the patch.  k(FR4) 0.30 W/(m K) is the gate; 0.54 is shown (it also
  stands in for the fringing the model leaves out).
- The gate: Tj <= 125 C in the hot-day bound at 5.5 V (and so at 5.0 V and steady), k 0.30.
--add Q50x:"x,y;x,y;..." adds a polygon of copper by hand (a what-if, before the pour is laid); --only Q50x,.. limits
the run to those transistors."""
import json, sys
import numpy as np, scipy.sparse as sp, scipy.sparse.linalg as spla
from matplotlib.path import Path

args = sys.argv[1:]
OUT = None
ADD = {}
if "--json" in args:
    i = args.index("--json"); OUT = args[i + 1]; del args[i:i + 2]
ONLY = None
if "--only" in args:
    i = args.index("--only"); ONLY = args[i + 1].split(","); del args[i:i + 2]
while "--add" in args:
    i = args.index("--add"); q, poly = args[i + 1].split(":"); del args[i:i + 2]
    ADD.setdefault(q, []).append([tuple(map(float, p.split(","))) for p in poly.split(";")])
Q = json.load(open(args[0]))
PLATE = {5.0: json.load(open(args[1])), 5.5: json.load(open(args[2]))}
RJSP, LIMIT = 16.0, 125.0
K_CU, OZ1, OZ05 = 390.0, 35e-6, 15.2e-6
SHEET = 0.0364224                                   # sim/thermal.sheet(), the pod's six layers
gA, gB = K_CU * OZ1, K_CU * OZ05 * 1.0
gC = SHEET - K_CU * OZ1 * 0.6 - gB
D, L, R_EDGE = 0.1e-3, 30e-3, 14e-3
N = int(round(L / D))
mm = 1e-3


def raster(polys, XX, YY):
    pts = np.c_[XX.ravel(), YY.ravel()]
    m = np.zeros(XX.size, bool)
    for p in polys:
        inside = Path(p["outer"]).contains_points(pts)
        for h in p["holes"]:
            inside &= ~Path(h).contains_points(pts)
        m |= inside
    return m.reshape(XX.shape)


def theta_local(q, k_fr4, extra=()):
    hAB, hBC = k_fr4 / 0.2104e-3, k_fr4 / 0.40e-3
    pads = [p for p in q["pads"] if p["layer"] == "B.Cu"]
    tabp = max(pads, key=lambda p: (p["x1"] - p["x0"]) * (p["y1"] - p["y0"]))
    cx, cy = q["x"], q["y"]                          # the window on the footprint, as q_local.py
    X = (np.arange(N) - N / 2 + 0.5) * D / mm + cx
    Y = (np.arange(N) - N / 2 + 0.5) * D / mm + cy
    XX, YY = np.meshgrid(X, Y, indexing="ij")
    rect = lambda x0, x1, y0, y1: (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)
    tab = rect(tabp["x0"], tabp["x1"], tabp["y0"], tabp["y1"])
    cu = tab.copy()
    for p in pads:
        if p["net"] == q["cnet"]:
            cu |= rect(p["x0"], p["x1"], p["y0"], p["y1"])
    for c in q["copper"]:
        cu |= raster(c["polys"], XX, YY)
    for poly in extra:
        cu |= raster([{"outer": poly, "holes": []}], XX, YY)
    edge = np.hypot((XX - cx) * mm, (YY - cy) * mm) >= R_EDGE
    full = np.ones((N, N), bool)

    def solve(sheets, couple, src):
        idx, n = [], 0
        for g, m in sheets:
            a = -np.ones((N, N), int)
            live = m & ~edge
            a[live] = np.arange(n, n + live.sum()); n += live.sum(); idx.append(a)
        rows, cols, vals = [], [], []
        diag = np.zeros(n); b = np.zeros(n)
        for s, (g, m) in enumerate(sheets):
            a = idx[s]
            for di, dj in ((1, 0), (0, 1)):
                p = a[:N - di, :N - dj]; qq = a[di:, dj:]
                mp = m[:N - di, :N - dj] & m[di:, dj:]
                both = (p >= 0) & (qq >= 0) & mp
                pe = (p >= 0) & mp & (qq < 0) & edge[di:, dj:]
                qe = (qq >= 0) & mp & (p < 0) & edge[:N - di, :N - dj]
                rows += list(p[both]) + list(qq[both]); cols += list(qq[both]) + list(p[both]); vals += [-g] * (2 * both.sum())
                np.add.at(diag, p[both], g); np.add.at(diag, qq[both], g)
                np.add.at(diag, p[pe], g); np.add.at(diag, qq[qe], g)
        for i, j, h in couple:
            ai, aj = idx[i], idx[j]
            ok = (ai >= 0) & (aj >= 0)
            G = h * D * D
            rows += list(ai[ok]) + list(aj[ok]); cols += list(aj[ok]) + list(ai[ok]); vals += [-G] * (2 * ok.sum())
            np.add.at(diag, ai[ok], G); np.add.at(diag, aj[ok], G)
        for s, qf in src:
            a = idx[s]; ok = a >= 0
            np.add.at(b, a[ok], qf[ok])
        A = sp.csr_matrix((vals + list(diag), (rows + list(range(n)), cols + list(range(n)))), shape=(n, n))
        x = spla.spsolve(A.tocsc(), b)
        out = []
        for a in idx:
            T = np.full((N, N), np.nan); T[a >= 0] = x[a[a >= 0]]; out.append(T)
        return out

    qtab = np.where(tab, 1.0 / tab.sum(), 0.0)
    TA, TB, TC = solve([(gA, cu), (gB, full), (gC, full)], [(0, 1, hAB), (1, 2, hBC)], [(0, qtab)])
    patch = rect(cx - 2.5, cx + 2.5, cy - 2.5, cy + 2.5)
    (TP,) = solve([(SHEET, full)], [], [(0, np.where(patch, 1.0 / patch.sum(), 0.0))])
    # the copper that conducts: the collector's B.Cu joined to the tab (a sliver cut off by the fill is not counted)
    return float(np.nanmean(TA[tab])), float(np.nanmax(TP[patch])), float((cu & ~edge).sum() * 0.01)


res = {}
print("Q     k     B.Cu collector copper   tab rise  plate patch  -> theta = 16 + diff   steady   bound 5.0 V   bound 5.5 V")
ok_all = True
for r in sorted(Q):
    if ONLY and r not in ONLY:
        continue
    q = Q[r]
    g = int(r[-1])
    for k in (0.30, 0.54):
        t_tab, t_plate, area = theta_local(q, k, ADD.get(r, ()))
        th = RJSP + t_tab - t_plate
        rows5 = [x for x in PLATE[5.0] if x["group"] == g]
        rows55 = [x for x in PLATE[5.5] if x["group"] == g]
        st = max(rows5, key=lambda x: x["T"] + x["pq"] * th)
        b5 = max(rows5, key=lambda x: x["Tstar"] + x["pqstar"] * th)
        b55 = max(rows55, key=lambda x: x["Tstar"] + x["pqstar"] * th)
        T_st, T_b5, T_b55 = st["T"] + st["pq"] * th, b5["Tstar"] + b5["pqstar"] * th, b55["Tstar"] + b55["pqstar"] * th
        res["%s|%.2f" % (r, k)] = dict(theta=round(th, 1), copper_mm2=round(area, 1), tab_rise=round(t_tab, 1),
                                        steady=round(T_st, 1), steady_at=[st["case"], st["variant"], st["T"], st["pq"]],
                                        bound50=round(T_b5, 1), bound55=round(T_b55, 1),
                                        bound_at=[b55["case"], b55["variant"], b5["Tstar"], b55["Tstar"]])
        gate = T_b55 <= LIMIT
        if k == 0.30:
            ok_all &= gate
        print("%s  %.2f  %6.1f mm2 in window   %5.1f K/W  %5.1f K/W  -> %5.1f K/W         %5.1f C  %5.1f C       %5.1f C %s" % (
            r, k, area, t_tab, t_plate, th, T_st, T_b5, T_b55, ("PASS" if gate else "FAIL") if k == 0.30 else "(info)"),
            flush=True)
        if k == 0.30:
            need = min((LIMIT - x["Tstar"]) / x["pqstar"] for x in rows55)
            res["%s|need" % r] = round(need, 1)
            print("      theta for 125 C in the 5.5 V bound: at most %.1f K/W (its worst: %s, %s, board %.1f C)" % (
                need, b55["case"], b55["variant"], b55["Tstar"]))
for r in sorted(Q):
    for z in Q[r]["zones"]:
        print("%s's pour %s: %.1f mm2 filled in %d piece(s)" % (r, z["name"], z["fill_area_mm2"], z["pieces"]))
print("heater Tj gate (hot-day bound at 5.5 V, k 0.30, <= %.0f C): %s" % (LIMIT, "PASS" if ok_all else "FAIL"))
if OUT:
    json.dump(res, open(OUT, "w"), indent=1)
sys.exit(0 if ok_all else 1)
