# zxi8.py (agent 24, 2026-12-16; DECISIONS 2026-12-16 21:51, ruling 1): Z x I rows for pdn's 8 passive +2V5_CML ports
# with no per-port number on the release candidate s514: L388, R201/R301/R710/R810 and R715/R716/R816 (R815 is
# agent 23's, re-run on s514 by zxi23_s514.py).  Method and bar as agent 23's zxi.py (DECISIONS 2026-12-16 09:14, the
# pdn ruling): the voltage at a port's pad = sum over the rail's ports j of |Z_port,j(f)| x dI_j, each load at its own
# step, magnitudes added (an upper bound), by band, against 1 % of the rail (25.05 mV).
#   dI (zxi.py's dIc): a CML leg (feed choke, pull-up) 16 mA, its tail current steering, the pair partner opposite;
#   VT bias 50 % of its 12.7 mA; LVC1G08 50 %; ADCLK944 and NB7V52M ICC 10 % (current steering).
# Each port also gets its |Z| against the rail target, 0.268 ohm (cases_pod.TARGETS "+2V5_CML", the S3 PDN spec of
# SIMULATION_PLAN.md 5, approved 2026-11-26: 1 % x 2.505 V / 93.5 mA, judged to 10 MHz on the LDO-fed clock rails),
# and against its own Z x I target, 25.05 mV / its own dI.
# usage: DRONECHIRP_REV=rc3 python zxi8.py [pdn json] [netlist]
import json, sys, os, re, numpy as np
R = os.path.abspath(os.path.join(os.path.dirname(__file__), *[".."] * 6))
sys.path.insert(0, os.path.join(R, "sim", "pi"))
import cases_pod as cs
JS = sys.argv[1] if len(sys.argv) > 1 else "build/pi/pdn_pod_rc3_silk_r10s514.json"
NL = sys.argv[2] if len(sys.argv) > 2 else "build/rc3/frozen_hw_rc3_11/checks/netlist.net"
D = {r["rail"]: r for r in json.load(open(os.path.join(R, JS)))}
r = D["+2V5_CML"]
C = {c["rail"]: c for c in cs.cases(R)}["+2V5_CML"]
sk = {s[0]: s for s in C["sinks"]}
f = np.array(r["freqs"])
P = [p.split()[0] for p in r["ports"]]
Z = np.array(r["z"])
B = [(1e3, 1e4), (1e4, 1e5), (1e5, 1e6), (1e6, 1e7), (1e7, 1e8), (1e8, 1e9)]
V = 2.505; BAR = 0.01 * V; ZT = r["target_ohm"]
cl, ct = cs.TARGETS["+2V5_CML"][1], cs.TARGETS["+2V5_CML"][2]
assert abs(ZT - round(0.01 * V / cl, 4)) < 1e-4, (ZT, cl)
FM = cs.TARGET_FMAX["+2V5_CML"]


def dIc(p):                     # agent 23's zxi.py dIc, for every port (own and others)
    u = p.split()[0]; a = sk[u][2]
    if "pull-up" in p or "output feed" in p: return 0.016
    if "VT bias" in p or "LVC1G08" in p: return 0.5 * a
    return 0.1 * a


dI = {p.split()[0]: dIc(p) for p in r["ports"]}
zz = lambda a, b: Z[P.index(a), P.index(b)]
PAIR = {"L388": "L391", "L391": "L388", "R715": "R716", "R716": "R715", "R815": "R816", "R816": "R815"}

# netlist values for the VT nodes' divider and cap (R_top to the rail, R_bot to GND, C on the VT node)
t = open(os.path.join(R, NL)).read()
val = {}
for m in re.finditer(r'\(ref "([^"]+)"\)\s*\(value "([^"]*)"', t): val.setdefault(m.group(1), m.group(2))
def num(s):
    m = re.match(r"([0-9.]+)\s*([pnumkK]?)", s); k = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "m": 1e-3, "k": 1e3, "K": 1e3, "": 1}
    return float(m.group(1)) * k[m.group(2)]
VTNET = {"R201": ("R202", "C207"), "R301": ("R302", "C307"), "R710": ("R711", "C722"), "R810": ("R811", "C822")}
ESL, ESR = 0.4e-9, 0.02          # a 0402 100 nF's mount, for the VT node's shunt (an estimate, stated)


def bands(v):
    return [v[(f >= a) & (f <= b * 1.0001)].max() for a, b in B]


def show(name, v, bar=BAR):
    print("    %-40s" % name + " ".join("%8.2f" % (1e3 * x) for x in bands(v)) + "   bar %.2f mV" % (1e3 * bar))
    return bands(v)


out = dict(json=JS, rail="+2V5_CML", target_ohm=ZT, target_source="cases_pod.TARGETS['+2V5_CML'] (%s); SIMULATION_PLAN.md 5 "
           "S3 PDN specs, approved 2026-11-26; judged to %g Hz (TARGET_FMAX)" % (ct, FM), bar_mV=1e3 * BAR,
           bar_source="DECISIONS 2026-12-16 09:14 (pdn: agent 23's zxi.py, 1 % of the rail)", bands=["%g-%g" % b for b in B],
           ports={})
print("+2V5_CML Z x I rows on %s" % JS)
print("  rail target %.4f ohm: %s.  Source: cases_pod.TARGETS, SIMULATION_PLAN.md 5 (S3, approved 2026-11-26), judged to %g Hz."
      % (ZT, ct, FM))
print("  bar %.2f mV (1 %% of %.3f V): DECISIONS 2026-12-16 09:14, agent 23's zxi.py method." % (1e3 * BAR, V))
print("  mV by band:" + " " * 32 + " ".join("%8s" % ("%g-%g" % b).replace("e+0", "e") for b in B))
for u in ("L388", "R201", "R301", "R710", "R810", "R715", "R716", "R816", "R815"):
    p = r["ports"][P.index(u)]
    zs = zz(u, u); d = dI[u]
    s10 = f <= FM * 1.0001; s100 = f <= 1e8 * 1.0001
    k10 = int(np.argmax(zs[s10])); k100 = int(np.argmax(zs[s100]))
    zpt = BAR / d
    rec = dict(port=p, own_dI_mA=1e3 * d, z_worst_to_10MHz=[round(float(zs[s10][k10]), 4), float(f[s10][k10])],
               z_worst_to_100MHz=[round(float(zs[s100][k100]), 4), float(f[s100][k100])],
               margin_rail_target_dB_to_10MHz=round(20 * np.log10(ZT / zs[s10].max()), 1),
               margin_rail_target_dB_to_100MHz=round(20 * np.log10(ZT / zs[s100].max()), 1),
               port_target_ohm=round(zpt, 3), margin_port_target_dB_to_100MHz=round(20 * np.log10(zpt / zs[s100].max()), 1))
    print("\n  %s (%s), own dI %.2f mA" % (u, p.split(" ", 1)[1], 1e3 * d))
    print("    |Z| worst to 10 MHz %.3f ohm at %.3g Hz (%+.1f dB on the rail target %.3f); to 100 MHz %.3f ohm at %.3g Hz (%+.1f dB)"
          % (zs[s10][k10], f[s10][k10], rec["margin_rail_target_dB_to_10MHz"], ZT, zs[s100][k100], f[s100][k100],
             rec["margin_rail_target_dB_to_100MHz"]))
    print("    own Z x I target %.3f ohm (%.2f mV / %.2f mA): %+.1f dB to 100 MHz" % (zpt, 1e3 * BAR, 1e3 * d,
          rec["margin_port_target_dB_to_100MHz"]))
    pr = PAIR.get(u)
    if pr:
        own = np.abs(zs - zz(u, pr)) * d
        rec["own_pair_opposite"] = show("own leg, partner %s opposite" % pr, own)
        rec["own_pair_upper"] = show("own leg + partner, upper bound", (zs + zz(u, pr)) * d)
        excl = (u, pr)
    else:
        own = zs * d
        rec["own"] = show("own step", own)
        excl = (u,)
    oth = sum(zz(u, j) * dI[j] for j in P if j not in excl)
    rec["others_upper"] = show("the other %d ports, upper bound" % (len(P) - len(excl)), oth)
    allv = own + oth
    rec["all"] = show("all at the pad", allv)
    if pr:
        rec["pair_diff_phases_equal"] = show("Q-QB diff, own pair, phases equal", np.abs(zs + zz(pr, pr) - 2 * zz(u, pr)) * d)
        rec["pair_diff_others"] = show("Q-QB diff, the others (phases equal)",
                                       sum(np.abs(zz(u, j) - zz(pr, j)) * dI[j] for j in P if j not in excl))
    if u in VTNET:
        rb, cv = VTNET[u]
        R1, R2, Cc = num(val[u]), num(val[rb]), num(val[cv])
        w = 2 * np.pi * f
        zc = ESR + 1j * (w * ESL - 1 / (w * Cc)); zp = 1 / (1 / R2 + 1 / zc)
        h = np.abs(zp / (R1 + zp))
        rec["vt_divider"] = dict(R_top=R1, R_bot=R2, C=Cc, cap=cv, esl_nH=ESL * 1e9, h_1kHz=round(float(h[0]), 4),
                                 h_1MHz=round(float(np.interp(1e6, f, h)), 5), h_10MHz=round(float(np.interp(1e7, f, h)), 5))
        rec["at_vt_node"] = show("reaching the VT node (%s %s / %s %s, %s %s)" % (u, val[u], rb, val[rb], cv, val[cv]), allv * h)
    al = rec["all"]
    rec["pass_to_10MHz"] = bool(max(al[:4]) <= BAR); rec["pass_10_100MHz"] = bool(al[4] <= BAR)
    print("    -> all at the pad, worst to 10 MHz %.2f mV, 10-100 MHz %.2f mV, against %.2f mV: %s / %s" % (
        1e3 * max(al[:4]), 1e3 * al[4], 1e3 * BAR, "PASS" if rec["pass_to_10MHz"] else "FAIL",
        "PASS" if rec["pass_10_100MHz"] else "over"))
    out["ports"][u] = rec
# for scale: the same "all at the pad" sum at active ports that pass the rail target (the rail-wide low-frequency level)
print("\n  for scale, the same sum at active ports that pass the rail target:")
out["scale"] = {}
for u in ("U103", "U201", "U710", "U810"):
    v = sum(zz(u, j) * dI[j] for j in P)
    out["scale"][u] = show("%s all at its supply pin" % u, v)
nb = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zxi8.json")
json.dump(out, open(nb, "w"), indent=1, default=float)
print("\n-> %s" % nb)
