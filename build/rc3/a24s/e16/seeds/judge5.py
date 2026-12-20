"""judge5.py (E16 test 5, pod agent 24, 2026-12-19): the coordinator's routed criteria (DECISIONS ~18:xx) on test 5's
seeds 4-6 (sde17, e16t5), each against the batch's same seed (agent 23's e12 campaign, read only), from collect5.sh's
reports out/collect5_sN.txt and the batch's e12/out/collect_sN.txt.  A seed not collected makes the verdict INCOMPLETE
(nothing measured never passes).  Exit 0 PASS, 1 FAIL, 2 INCOMPLETE."""
import re, statistics, sys, os
A = "/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s"
E11_Q2_IN2, Q2_TOL, E11_LOOP1_VIAS, SMP_MAX = 84.2, 10.0, (1, 1), 26.6
BATCH_LINKS, BATCH_NETS = 159, 105
S = (4, 5, 6)
def num(rx, t, k=1, f=float):
    m = re.search(rx, t, re.M); return f(m.group(k)) if m else None
def seed(s):
    fn = A + "/e16/out/%s%d.txt" % (os.environ.get("J_PREFIX", "collect5_s"), s)
    if not os.path.exists(fn): return None
    t = open(fn).read(); r = {}
    m = re.search(r"nets in pieces (\d+), links (\d+) \(ratsnest (\d+)\)", t)
    r["nets"], r["links"] = (int(m[1]), int(m[2])) if m else (None, None)
    r["gate"] = num(r"route_drc_gate exit (\d+)", t, f=int)
    r["q2p"] = num(r"^Net-\(U103-Q2\)\s+In2\.Cu whole\s+([\d.]+)", t)
    r["q2n"] = num(r"^Net-\(U103-Q2_N\)\s+In2\.Cu whole\s+([\d.]+)", t)
    lm = re.search(r"^  lanes    var  .*mismatch\s+([-\d.]+) ps (PASS|FAIL)", t, re.M)
    r["lanes"] = (float(lm[1]), lm[2] == "PASS") if lm else None
    l1 = re.search(r"^  LOOP1    var  (.*)$", t, re.M)
    if l1 and "ERROR" not in l1[1]:
        v = re.search(r"vias (\d+)/(\d+)", l1[1]); r["loop1"] = (int(v[1]), int(v[2]), l1[1].rstrip().endswith("PASS"))
    else:
        r["loop1"] = (None, None, False)
    r["tflags"] = num(r"^timing flags: (\d+)", t, f=int)
    r["sqn"] = bool(re.search(r"SQ_N .*R181\.2:y", t))
    rf = re.search(r"\+3V3_RF .*in the main piece: (.*)$", t, re.M)
    r["rf"] = dict(x.split(":") for x in rf[1].split()) if rf else {}
    ain = re.search(r"Net-\(U412-AIN3\)\s+KiCad links \d+; pieces (\d+)", t)
    r["ain3"] = ain is not None and int(ain[1]) <= 1
    smp = re.search(r"^  SMP_FBPG\s+([\d.]+) mm", t, re.M)
    r["smp"] = float(smp[1]) if smp else None
    pg = re.search(r"NEW against the batch: (\d+)", t)
    r["pgnew"] = int(pg[1]) if pg else None
    return r
R = {s: seed(s) for s in S}
missing = [s for s in S if R[s] is None or R[s]["links"] is None or R[s]["gate"] is None]
print("seed  nets/links  gate  Q2 P/N In2 mm  lane mismatch  LOOP1 vias P/N pass  SQ_N R181.2  SMP_FBPG mm  timing flags  pairgap new  AIN3  +3V3_RF targets")
for s in S:
    r = R[s]
    if r is None: print("s%d    not collected" % s); continue
    print("s%d    %s/%s     %s     %s/%s    %s    %s/%s %s    %s    %s    %s    %s    %s    %s" % (s, r["nets"], r["links"], r["gate"], r["q2p"], r["q2n"],
          r["lanes"], r["loop1"][0], r["loop1"][1], r["loop1"][2], "y" if r["sqn"] else "n", r["smp"], r["tflags"], r["pgnew"],
          "y" if r["ain3"] else "n", " ".join("%s:%s" % kv for kv in r["rf"].items())))
if missing:
    print("verdict: INCOMPLETE (not collected: %s)" % missing); sys.exit(2)
k = lambda f: sum(1 for s in S if f(R[s]))
res = []
res.append(("route_drc_gate 0 on every seed", k(lambda r: r["gate"] == 0) == 3, [R[s]["gate"] for s in S]))
res.append(("Q2 lane 1 In2 (P) within %.0f mm of E11's %.1f on >= 2 of 3 (batch 141.6)" % (Q2_TOL, E11_Q2_IN2),
            k(lambda r: r["q2p"] is not None and abs(r["q2p"] - E11_Q2_IN2) <= Q2_TOL) >= 2, [R[s]["q2p"] for s in S]))
res.append(("lane-match row passes its 5 ps bound on >= 2 of 3", k(lambda r: r["lanes"] and r["lanes"][1]) >= 2, [R[s]["lanes"] for s in S]))
res.append(("LOOP1 vias <= E11's (1/1) and its pair_skew row passes, on >= 2 of 3",
            k(lambda r: r["loop1"][0] is not None and r["loop1"][0] <= E11_LOOP1_VIAS[0] and r["loop1"][1] <= E11_LOOP1_VIAS[1] and r["loop1"][2]) >= 2,
            [R[s]["loop1"] for s in S]))
res.append(("SQ_N R181.2 joined on >= 2 of 3", k(lambda r: r["sqn"]) >= 2, [R[s]["sqn"] for s in S]))
res.append(("no lane-match / pair_skew row newly fails or > 5 ps worse (timing flags 0, every seed)", k(lambda r: r["tflags"] == 0) == 3, [R[s]["tflags"] for s in S]))
res.append(("pairgap routed: no new run against the batch's same seed (every seed)", k(lambda r: r["pgnew"] == 0) == 3, [R[s]["pgnew"] for s in S]))
res.append(("SMP_FBPG routed length <= %.1f mm on every seed" % SMP_MAX, k(lambda r: r["smp"] is not None and r["smp"] <= SMP_MAX) == 3, [R[s]["smp"] for s in S]))
for t in ("U1405.5", "U1405.7", "C1437.1", "U1405.14", "U1404.14", "U303.14"):
    res.append(("E14: %s in +3V3_RF's main piece on every seed" % t, k(lambda r: r["rf"].get(t) == "y") == 3, [R[s]["rf"].get(t) for s in S]))
res.append(("E14: AIN3 joined on >= 2 of 3", k(lambda r: r["ain3"]) >= 2, [R[s]["ain3"] for s in S]))
ml, mn = statistics.median(R[s]["links"] for s in S), statistics.median(R[s]["nets"] for s in S)
med = [("median links <= %d (the batch's)" % BATCH_LINKS, ml <= BATCH_LINKS, ml), ("median nets <= %d (the batch's)" % BATCH_NETS, mn <= BATCH_NETS, mn)]
res += med
print("\nrouted criteria:")
for name, ok, why in res: print("  %-92s %s  %s" % (name, "PASS" if ok else "FAIL", why))
bad = [n for n, ok, _ in res if not ok]
if not bad: print("verdict: PASS"); sys.exit(0)
if all(n.startswith("median") for n in bad): print("verdict: FAIL on the medians only -> seeds 7-9 before the ruling")
else: print("verdict: FAIL (%d criteria)" % len(bad))
sys.exit(1)
