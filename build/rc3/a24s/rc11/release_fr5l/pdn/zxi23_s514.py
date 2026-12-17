# zxi23_s514.py (agent 24, 2026-12-16): a copy of agent 23's build/rc3/a23/r10/gates501/pdn/zxi.py, unchanged but for
# the pdn json, which is argv[1] (default s514's release copy) instead of s501's.
# zxi.py (23f, 2026-12-16; DECISIONS e8550b8 item 5): pdn's three failing ports on s501 judged by Z x I: each port's
# voltage = sum over the rail's ports j of |Z_port,j(f)| x dI_j (magnitudes added: an upper bound), per band, against
# a bar of 1 % of the rail.  R815 (a pull-up, passive) also by the pair's differential, Q and QB stepping opposite.
import json, sys, os, numpy as np
R = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))
sys.path.insert(0, os.path.join(R, "sim", "pi"))
import cases_pod as cs
D = {r["rail"]: r for r in json.load(open(os.path.join(R, sys.argv[1] if len(sys.argv) > 1 else "build/pi/pdn_pod_rc3_silk_r10s514.json")))}
C = {c["rail"]: c for c in cs.cases(R)}
f = np.array(D["+5V"]["freqs"])
B = [(1e3, 1e4), (1e4, 1e5), (1e5, 1e6), (1e6, 1e7), (1e7, 1e8), (1e8, 1e9)]
def sinks(rail):
    return {s[0]: s for s in C[rail]["sinks"]}
def zz(r, a, b):
    i = [p.split()[0] for p in r["ports"]].index(a); j = [p.split()[0] for p in r["ports"]].index(b)
    return np.array(r["z"][i][j])
def show(name, v, bar):
    print("  %-34s" % name + " ".join("%8.2f" % (1e3 * v[(f >= a) & (f <= b * 1.0001)].max()) for a, b in B) +
          "   bar %.1f mV" % (1e3 * bar))
print("mV by band:" + " " * 26 + " ".join("%8s" % ("%g-%g" % (a, b)).replace("e+0", "e") for a, b in B))
# ---- U501 on +5V
r = D["+5V"]; sk = sinks("+5V"); bar = 0.01 * 5.0
show("+5V: U501's own 16.6 mA", zz(r, "U501", "U501") * 0.0166, bar)
for h in ("R522", "R533", "R547"):
    show("+5V: heater %s 0.50 A" % h, zz(r, "U501", h) * 0.50, bar)
show("+5V: LDO inputs (50 + 46 mA)", zz(r, "U501", "U404") * 0.050 + zz(r, "U501", "U405") * 0.0461, bar)
tot = zz(r, "U501", "U501") * 0.0166 + max((zz(r, "U501", h) for h in ("R522", "R533", "R547")), key=lambda z: z[0]) * 0.5 + \
      zz(r, "U501", "U404") * 0.050 + zz(r, "U501", "U405") * 0.0461
show("+5V: U501 all (one heater)", tot, bar)
tot3 = tot + sum(zz(r, "U501", h) for h in ("R522", "R533", "R547")) * 0.5 - max((zz(r, "U501", h) for h in ("R522", "R533", "R547")), key=lambda z: z[0]) * 0.5
show("+5V: U501 all (three heaters)", tot3, bar)
print("  (+5V Z at 1 kHz: U501 self %.3f, to R522/R533/R547 %s, to U404/U405 %.3f/%.3f ohm)" % (
    zz(r, "U501", "U501")[0], "/".join("%.3f" % zz(r, "U501", h)[0] for h in ("R522", "R533", "R547")),
    zz(r, "U501", "U404")[0], zz(r, "U501", "U405")[0]))
# ---- U812 on +3V3_RF
r = D["+3V3_RF"]; sk = sinks("+3V3_RF"); bar = 0.01 * 3.293
dI = {}
for p in r["ports"]:
    u = p.split()[0]; amps = sk[u][2]
    # LMK1D1204 (current steering) 10 %; an ADL5904 from its 3.5 mA quiescent to its operating current (cases_pod's adl,
    # the data sheet's Figure 40); everything else (CMOS, the switches' supply) 50 % of its current
    dI[u] = 0.1 * amps if "LMK" in p else (amps - 0.0035 if "ADL5904" in p else 0.5 * amps)
adls = sorted([p.split()[0] for p in r["ports"] if "ADL5904" in p], key=lambda u: -zz(r, "U812", u).max())
for u, i in sorted(dI.items(), key=lambda kv: -(zz(r, "U812", kv[0]) * kv[1]).max()):
    v = zz(r, "U812", u) * i
    if v.max() > 2e-4: show("+3V3_RF: %s %.2f mA" % (u, 1e3 * i), v, bar)
dI18 = dict(dI); dI18.update({u: 0.018 for u in adls[:2]})
show("+3V3_RF: U812 all, target's +18 mA", sum(zz(r, "U812", u) * i for u, i in dI18.items()), bar)
tot = sum(zz(r, "U812", u) * i for u, i in dI.items())
show("+3V3_RF: U812 all (sum of |Z| dI)", tot, bar)
print("  (dI mA: %s; the two stepping ADL5904s: %s)" % (", ".join("%s %.2f" % (u, 1e3 * i) for u, i in dI.items()), " ".join(adls[:2])))
# ---- R815 on +2V5_CML
r = D["+2V5_CML"]; bar = 0.01 * 2.505; d = 0.016
z11, z22, z12 = zz(r, "R815", "R815"), zz(r, "R816", "R816"), zz(r, "R815", "R816")
show("+2V5_CML: R815 pad, own 16 mA step", z11 * d, bar)
show("+2V5_CML: R815 common (Q, QB opposite)", np.abs(z11 - z12) * d, bar)
show("+2V5_CML: Q-QB diff, phases equal", np.abs(z11 + z22 - 2 * z12) * d, bar)
show("+2V5_CML: Q-QB diff, upper bound", (z11 + z22 + 2 * z12) * d, bar)
for p in ("R715", "R716"):
    pass
print("  (|Z| ohm at 100 MHz / 1 GHz: R815 %.3f/%.2f, R816 %.3f/%.2f, R815-R816 %.3f/%.2f; phase R815 %.0f/%.0f deg, R816 %.0f/%.0f)" % (
    np.interp(1e8, f, z11), z11[-1], np.interp(1e8, f, z22), z22[-1], np.interp(1e8, f, z12), z12[-1],
    np.degrees(np.interp(1e8, f, r["phase"][r["ports"].index([p for p in r["ports"] if p.startswith("R815")][0])])),
    np.degrees(r["phase"][[p.split()[0] for p in r["ports"]].index("R815")][-1]),
    np.degrees(np.interp(1e8, f, r["phase"][[p.split()[0] for p in r["ports"]].index("R816")])),
    np.degrees(r["phase"][[p.split()[0] for p in r["ports"]].index("R816")][-1])))
# the same pair on G0 (R715, R716) for scale
z11, z22, z12 = zz(r, "R715", "R715"), zz(r, "R716", "R716"), zz(r, "R715", "R716")
show("+2V5_CML: G0's pair diff, phases equal", np.abs(z11 + z22 - 2 * z12) * d, bar)
# ---- the same pull-up pairs on RC2.1 (build/pi/pdn_pod_rc21_ref.json) for scale
try:
    D2 = {x["rail"]: x for x in json.load(open(os.path.join(R, "build/pi/pdn_pod_rc21_ref.json")))}
    r2 = D2["+2V5_CML"]
    for a, b in (("R815", "R816"), ("R715", "R716")):
        z11, z22, z12 = zz(r2, a, a), zz(r2, b, b), zz(r2, a, b)
        show("RC2.1 %s pad, own 16 mA" % a, z11 * d, bar)
        show("RC2.1 %s-%s diff, phases equal" % (a, b), np.abs(z11 + z22 - 2 * z12) * d, bar)
except Exception as e:
    print("RC2.1:", e)
# ---- R815/R816: the rail noise from the other loads, as a Q-QB difference (phases equal) and as a sum (upper bound)
r = D["+2V5_CML"]; sk = sinks("+2V5_CML")
def dIc(p):
    u = p.split()[0]; a = sk[u][2]
    if u in ("R815", "R816"): return 0.0
    if "pull-up" in p or "output feed" in p: return 0.016       # a CML leg: its full tail current steers
    if "VT bias" in p or "LVC1G08" in p: return 0.5 * a
    return 0.1 * a                                               # ADCLK944, NB7V52M ICC: current steering, 10 %
diff = sum(np.abs(zz(r, "R815", p.split()[0]) - zz(r, "R816", p.split()[0])) * dIc(p) for p in r["ports"])
both = sum((zz(r, "R815", p.split()[0]) + zz(r, "R816", p.split()[0])) * dIc(p) for p in r["ports"])
show("+2V5_CML: others, Q-QB diff (phases eq)", diff, bar)
show("+2V5_CML: others, Q-QB upper bound", both, bar)
