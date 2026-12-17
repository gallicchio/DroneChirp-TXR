"""model.py PIECES.json (23f lanemix study): pair_skew's delay model for the lane-match row by category, per lane (data minus
clock, the mean of P and N): outer uncoupled mm (eo), outer coupled mm (odd mode, sqrt(3.0 eo / 3.15)), inner mm (ei), via
span mm (ei), part pitch mm (eo).  The four eps corners (eo 3.00/3.30, ei 4.20/4.70); the signed lane 0 - lane 1 at each,
its spread, half-spread (the best aim's worst corner), and what-ifs."""
import json, math, sys, itertools
sys.path.insert(0, __import__("os").path.expanduser("~/pcbs/DroneChirp-TXR/sim"))
import em_region as ER
C = 0.299792458
EO, EI, EODD = 3.15, 4.4, 3.0
EOR, EIR = (3.0, 3.3), (4.2, 4.7)
OUT = ("F.Cu", "B.Cu")
def cats(leg):
    c = dict(ou=0.0, oc=0.0, inn=0.0, via=0.0, part=0.0, nvia=0)
    for q in leg["pieces"]:
        if "part" in q: c["part"] += q["pitch"]
        elif "via" in q:
            c["via"] += abs(ER.Z[q["via"][0]] - ER.Z[q["via"][1]]); c["nvia"] += 1
        elif q["layer"] in OUT:
            c["oc"] += q["coupled"]; c["ou"] += q["len"] - q["coupled"]
        else:
            c["inn"] += q["len"]
    return c
def mean(a, b): return {k: (a[k] + b[k]) / 2 for k in a}
def sub(a, b): return {k: a[k] - b[k] for k in a}
def t(c, eo=EO, ei=EI):
    return ((c["ou"] + c["part"]) * math.sqrt(eo) + c["oc"] * math.sqrt(EODD * eo / EO) + (c["inn"] + c["via"]) * math.sqrt(ei)) / C
def report(lanes, label, out=print):
    d = sub(lanes["lane 0"], lanes["lane 1"])
    nom = t(d)
    cs = {(eo, ei): t(d, eo, ei) for eo in EOR for ei in EIR}
    sp = max(cs.values()) - min(cs.values()); mid = (max(cs.values()) + min(cs.values())) / 2
    out("%-58s nominal %+6.2f ps; corners %s; |max| %.2f; spread %.2f, half %.2f (best aim: worst corner %.2f, margin %.2f of 5.0)" % (
        label, nom, " ".join("%+.2f" % v for v in cs.values()), max(abs(v) for v in cs.values()), sp, sp / 2, sp / 2, 5.0 - sp / 2))
    return d, sp / 2
if __name__ == "__main__":
    P = json.load(open(sys.argv[1]))
    rows = {}
    for name, legs in P.items():
        rows[name] = mean(cats(legs["P"]), cats(legs["N"]))
    D0, C0 = rows["GTP TX0 (J1 to U201 D)"], rows["TX clock, lane 0 (ADCLK944 Q0 to U201 CLK)"]
    D1, C1 = rows["GTP TX1 (J1 to U301 D)"], rows["TX clock, lane 1 (Q2 to U301 CLK)"]
    print("per pair (mean of P and N), mm: outer uncoupled / outer coupled / inner / via span (count) / part pitch; ps nominal")
    for n, c in (("lane 0 data GTP TX0", D0), ("lane 0 clock Q0", C0), ("lane 1 data GTP TX1", D1), ("lane 1 clock Q2", C1)):
        print("  %-22s %7.2f / %7.2f / %7.2f / %5.3f (%d) / %4.2f   %7.2f ps" % (n, c["ou"], c["oc"], c["inn"], c["via"], c["nvia"], c["part"], t(c)))
    L = {"lane 0": sub(D0, C0), "lane 1": sub(D1, C1)}
    for k, c in L.items():
        print("  %-22s %7.2f / %7.2f / %7.2f / %5.3f (%+d) / %4.2f   %7.2f ps (data - clock)" % (k, c["ou"], c["oc"], c["inn"], c["via"], c["nvia"], c["part"], t(c)))
    d = sub(L["lane 0"], L["lane 1"])
    print("  %-22s %7.2f / %7.2f / %7.2f / %5.3f (%+d) / %4.2f   %7.2f ps (lane 0 - lane 1)" % ("difference", d["ou"], d["oc"], d["inn"], d["via"], d["nvia"], d["part"], t(d)))
    print("ps/mm nominal [corners]: outer %.3f [%.3f, %.3f], outer coupled (odd) %.3f [%.3f, %.3f], inner %.3f [%.3f, %.3f]" % (
        math.sqrt(EO) / C, math.sqrt(EOR[0]) / C, math.sqrt(EOR[1]) / C, math.sqrt(EODD) / C, math.sqrt(EODD * EOR[0] / EO) / C,
        math.sqrt(EODD * EOR[1] / EO) / C, math.sqrt(EI) / C, math.sqrt(EIR[0]) / C, math.sqrt(EIR[1]) / C))
    report(L, "as laid")
    json.dump(dict(L=L, rows=rows), open(sys.argv[1].replace(".json", "_cats.json"), "w"), indent=1)
