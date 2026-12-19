"""judge.py (E15b seed check, pod agent 24, 2026-12-19): the coordinator's pass rule, pair by pair, e15 seeds 4-6 against
agent 23's batch campaign (e12) seeds 4-6, both measured the same way (measure_seed.sh against e13p's pieces, collect.sh,
netpieces_all on the final board).  Rule: (1) route_drc_gate 0 on every seed; (2) ETH_RXD1 and ETH_RXD2 each joined on
>= 2 of 3; (3) median links and median nets in pieces no worse than the batch's; (4) U1405.14, U1404.14, U303.14 (in
+3V3_RF's main piece) and AIN3 (whole) each joined on no fewer seeds than in the batch; FT_RTS_N joined on every seed
where the batch joins it; C732.2 in GND's main piece on at least as many seeds as in the batch.  A seed not yet
collected makes the verdict INCOMPLETE (nothing measured never passes).  Exit 0 PASS, 1 FAIL, 2 INCOMPLETE."""
import json, re, statistics, sys, os
A = "/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s"
SRC = {"e15": (A + "/e15/out/collect_s%d.txt", A + "/e15/out/np_s%d.json"),
       "e12": (A + "/e12/out/collect_s%d.txt", A + "/e12/out/np_s%d.json")}
NETS = ["ETH_RXD1", "ETH_RXD2", "PHY_RX_CTL", "ETH_RXD0", "ETH_RXD3", "ETH_RX_CTL", "ISNS_3V3", "+3V3", "FT_RTS_N",
        "Net-(U412-AIN3)", "SQ_N", "DET_A", "Net-(U501D--)", "THERM_N", "CML_SNS_A", "SM_VT", "Net-(R523-Pad1)"]
def seed(cam, s):
    cf, nf = SRC[cam][0] % s, SRC[cam][1] % s
    if not (os.path.exists(cf) and os.path.exists(nf)): return None
    t = open(cf).read(); np_ = json.load(open(nf))
    m = re.search(r"nets in pieces (\d+), links (\d+) \(ratsnest (\d+)\); signal (\d+) nets / (\d+) links; rail\+GND (\d+) nets / (\d+) links", t)
    g = re.search(r"route_drc_gate exit (\d+)", t)
    if not m or not g: return None
    r = dict(nets=int(m[1]), links=int(m[2]), rats=int(m[3]), sig=(int(m[4]), int(m[5])), rail=(int(m[6]), int(m[7])), gate=int(g[1]))
    def main(net):
        p = np_.get(net, {"pieces": []})["pieces"]; return set(max(p, key=len)) if p else set()
    def whole(net): return len(np_.get(net, {"pieces": [[]]})["pieces"]) <= 1
    def npc(net): return len(np_.get(net, {"pieces": []})["pieces"])
    rf = main("+3V3_RF"); gnd = main("GND")
    r["t"] = {"U1405.14": "U1405.14" in rf, "U1404.14": "U1404.14" in rf, "U303.14": "U303.14" in rf,
              "AIN3": whole("Net-(U412-AIN3)"), "FT_RTS_N": whole("FT_RTS_N"), "C732.2": "C732.2" in gnd}
    r["n"] = {n: npc(n) for n in NETS}
    r["pieces_rf"] = npc("+3V3_RF"); r["pieces_gnd"] = npc("GND")
    return r
R = {c: {s: seed(c, s) for s in (4, 5, 6)} for c in ("e15", "e12")}
missing = [(c, s) for c in R for s in R[c] if R[c][s] is None]
yn = lambda b: "y" if b else "n"
print("seed  campaign  nets/links in pieces (ratsnest)  signal nets/links  rail+GND nets/links  drc_gate  +3V3_RF pcs  GND pcs")
for s in (4, 5, 6):
    for c in ("e15", "e12"):
        r = R[c][s]
        if r is None: print("s%d    %-8s  not collected" % (s, c)); continue
        print("s%d    %-8s  %3d / %3d (%3d)                   %3d / %3d          %3d / %3d            %d         %d            %d"
              % (s, c, r["nets"], r["links"], r["rats"], r["sig"][0], r["sig"][1], r["rail"][0], r["rail"][1], r["gate"], r["pieces_rf"], r["pieces_gnd"]))
print("\nbatch targets per seed (e15 | e12): U1405.14 U1404.14 U303.14 AIN3 FT_RTS_N C732.2")
for s in (4, 5, 6):
    a, b = R["e15"][s], R["e12"][s]
    f = lambda r: " ".join("%s:%s" % (k, yn(v)) for k, v in r["t"].items()) if r else "n/a"
    print("  s%d  e15 %s\n      e12 %s" % (s, f(a), f(b)))
print("\nnamed nets, pieces per seed (e15 | e12; 1 = joined)")
for n in NETS:
    print("  %-16s " % n + "   ".join("s%d %s|%s" % (s, R["e15"][s]["n"][n] if R["e15"][s] else "-", R["e12"][s]["n"][n] if R["e12"][s] else "-") for s in (4, 5, 6)))
if missing:
    print("\nverdict: INCOMPLETE (not collected: %s)" % ", ".join("%s s%d" % m for m in missing)); sys.exit(2)
E, B = R["e15"], R["e12"]; S = (4, 5, 6); res = []
res.append(("(1) route_drc_gate 0 on every seed", all(E[s]["gate"] == 0 for s in S), "e15 gates %s" % [E[s]["gate"] for s in S]))
for n in ("ETH_RXD1", "ETH_RXD2"):
    k = sum(E[s]["n"][n] <= 1 for s in S)
    res.append(("(2) %s joined on >= 2 of 3" % n, k >= 2, "e15 %d of 3 (batch %d of 3)" % (k, sum(B[s]["n"][n] <= 1 for s in S))))
ml, bl = statistics.median(E[s]["links"] for s in S), statistics.median(B[s]["links"] for s in S)
mn, bn = statistics.median(E[s]["nets"] for s in S), statistics.median(B[s]["nets"] for s in S)
res.append(("(3) median links no worse", ml <= bl, "e15 %g vs batch %g" % (ml, bl)))
res.append(("(3) median nets in pieces no worse", mn <= bn, "e15 %g vs batch %g" % (mn, bn)))
for k in ("U1405.14", "U1404.14", "U303.14", "AIN3", "C732.2"):
    a, b = sum(E[s]["t"][k] for s in S), sum(B[s]["t"][k] for s in S)
    res.append(("(4) %s on no fewer seeds" % k, a >= b, "e15 %d vs batch %d" % (a, b)))
bad = [s for s in S if B[s]["t"]["FT_RTS_N"] and not E[s]["t"]["FT_RTS_N"]]
res.append(("(4) FT_RTS_N joined wherever the batch joins it", not bad, "batch joins on %s; e15 misses %s" % ([s for s in S if B[s]["t"]["FT_RTS_N"]], bad)))
print("\npass rule (pair by pair against the batch):")
for name, ok, why in res: print("  %-50s %s  (%s)" % (name, "PASS" if ok else "FAIL", why))
v = all(ok for _, ok, _ in res); print("verdict: %s" % ("PASS" if v else "FAIL")); sys.exit(0 if v else 1)
