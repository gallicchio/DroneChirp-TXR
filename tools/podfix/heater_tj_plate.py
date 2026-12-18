"""heater_tj_plate.py V OUT.json -- tools/podfix/heater_tj.py's plate input (moved here from build/podrel/heater/pod_tj.py by
Pod fix agent 7, 2026-11-27; $THERMAL_PLACEMENT and $THERMAL_BRIDGES as sim/thermal.py reads them).
The board's temperature under each of the pod's BCP56s on RC2 (the Pod release agent, 2026-11-27; after
DroneChirp-ECP5's build/la10/heater/bcp_tj.py): sim/thermal_layout's plate, the Q's 5 x 5 mm patch (max), steady and
with that group held at the transistor's worst point I* = V / (2 (R_string + 1 ohm)), the other groups as solved.
As RC2's P2f gate: placed, zone h 3.84 lab and flight, the nominal h and the cover's four variants, RC2's measured
bridges ($THERMAL_BRIDGES).  Run from the pod's root:  python3 pod_tj.py V OUT.json
RC3 (Thermal agent T2, 2026-12-01): DRONECHIRP_REV=rc3 gives sim/thermal's 1.5 ohm strings and a 0.5 ohm sense; TSET
(default 65) sets the loops' set point, R_SENSE the sense, LAYOUT=file:which a saved heater layout in place of the
placement's.  Without them it is RC2.1's, unchanged."""
import os, sys, json
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # (pod agent 24, 2026-12-18;
# docs/HANDOFF.md 3.8) this file's own repository: it was ~/pcbs/DroneChirp-TXR, so a copy of the repository read
# main's sim/ and gen/, and main's gen/rev.py switch with them
sys.path.insert(0, os.path.join(ROOT, "sim")); sys.path.insert(0, os.path.join(ROOT, "gen"))
import thermal_layout as TL
TH = TL.TH
V = float(sys.argv[1])
R_TOT = TL.R_STRING + float(os.environ.get("R_SENSE", "0.5" if TL.R_STRING < 10.0 else "1.0"))
if os.environ.get("LAYOUT"):
    _f, _, _w = os.environ["LAYOUT"].partition(":")
    _lay, nodes = TL.layout_from_dict(json.load(open(_f))["layouts"][int(_w or 0)])
    el = _lay.el
    ng = 1 + max(e[4] for e in el)
else:
    el = TL.placed_elems()
    ng = 1 + max(e[4] for e in el)
    snap_y = getattr(TL, "snap_y", TL.snap)
    nodes = [(snap_y(TH.PLACE[r][1]), TL.snap(TH.PLACE[r][0] - TL.XM)) for r in TL.SENSOR_REFS[:ng]]   # (TL.XM: the west bulge's X_MIN, 0.0 unbulged)
for c in TL.CASES:
    TL.BASE[c] = dict(TL.BASE.get(c, {}), h_zone=3.84)
variants = [("nominal", {})] + [(lb, TL.variant_by_label(lb)) for lb in
                                ("lab zone h -25 %", "lab zone h +25 %", "flight zone h -10 %", "flight zone h +10 %")]
qs = [(I, J, g) for kind, rot, I, J, g in el if kind == "Q"]
hi = TL.PATCH["Q"][0] // 2
fq = lambda P: P - TL.KR * P * P                  # the Q patch's heat in the model: BCP56 + its 1 ohm sense
pq = lambda P: (P / TL.V_HEAT) * (TL.V_HEAT - (P / TL.V_HEAT) * R_TOT)    # the BCP56 alone
Istar = V / (2 * R_TOT)
out = []
for vlab, var in variants:
    res = TL.direct(el, nodes, float(os.environ.get("TSET", "65")), "current", variant=var)
    for case in TL.CASES:
        r = res[case]
        p = r["plate"]
        T = r["T"].reshape(TL.NXM, TL.NYM)
        for (I, J, g) in qs:
            qR = np.zeros(TL.NXM * TL.NYM); qQ = np.zeros(TL.NXM * TL.NYM)
            for kind, rot, Ii, Jj, gg in el:
                if gg != g:
                    continue
                v = TL.patch_vector(TL.KMAP[(kind, rot)], Ii, Jj)
                if kind == "R":
                    qR += v / TL.N_R
                else:
                    qQ += v
            fR = p.solve(qR).reshape(TL.NXM, TL.NYM); fQ = p.solve(qQ).reshape(TL.NXM, TL.NYM)
            P = float(r["P"][g])
            pr_s, Ps = Istar ** 2 * TL.R_STRING, V * Istar
            d = (pr_s - TL.KR * P * P) * fR + ((Ps - pr_s) - fq(P)) * fQ
            sl = (slice(I - hi, I + hi), slice(J - hi, J + hi))
            out.append(dict(variant=vlab, case=case, group=g + 1, P=round(P, 3), pq=round(pq(P), 3), T=round(float(T[sl].max()), 2),
                            Tstar=round(float((T + d)[sl].max()), 2), pqstar=round(Istar * (V - Istar * R_TOT), 3),
                            held=r.get("held"), total=round(float(np.sum(r["P"])), 2)))
json.dump(out, open(sys.argv[2], "w"), indent=1)
print("V %.2f: I* %.3f A, BCP56 at I* %.3f W" % (V, Istar, Istar * (V - Istar * R_TOT)))
for x in out:
    if x["variant"] == "nominal":
        print("  %-24s %-9s g%d: P %.2f W (BCP56 %.2f W), plate %.1f C; at I*: %.1f C; total %.2f W held %s" % (
            x["case"][:24], x["variant"], x["group"], x["P"], x["pq"], x["T"], x["Tstar"], x["total"], x["held"]))
