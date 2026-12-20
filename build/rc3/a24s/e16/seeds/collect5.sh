#!/bin/bash
# collect5.sh SEED (E16 test 5, pod agent 24, 2026-12-19; e15/collect.sh's copy, measured the same way as the batch):
# one routed seed of sde17's e16t5 after measure_seed.sh: KiCad pieces (e12_worse vs e13p's plan pieces, as the batch's
# collect), gates (summary, drc classes), the LOCAL PLAN / TIMING CORRIDOR / LOCAL DETOUR lines, four.py, targets
# (netpieces_all on the final board), Q2 lane 1's In2 (q2len), LOOP1 and SMP_FBPG (netlen), the timing rows against the
# batch's same seed (timing_cmp) and pairgap on the routed board against the batch's same seed.
# (v11, DECISIONS ~21:xx ruling 5) pairgap is E19's: e19/pgdump.py and e19/pairgap.py (7e4a4547, its exempt fields), into
# pg19/, against the batch's same seed's E19 report pg19/pairgap_b<s>.json.
s=$1; E=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e16; A=$E/..; d=${SEED_DIR:-$E/sde17/DroneChirp-ECP5/build/campaign/e16t5/s$s}; g=$d/gates
e=$A/e12/camp/build/campaign/e12/s$s; N=${MNAME:-t5s$s}; m=$E/m/$N; B=$d/DroneChirp-ECP5.kicad_pcb
S="env -u PYTHONHOME -u PYTHONPATH python3"; F='^swig\|Debug\|assert\|webkit\|^ln:'
K="nice -n 19 taskset -c ${FG_SLICE:-22,23,25} env PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 $HOME/.local/kicad10/AppDir/AppRun python3.11"
echo "######## $N (s$s)  board $(cut -c1-8 $m/board_md5.txt)  $(cat $m/rc.txt | tr '\n' ' ')"
$S $E/seeds/e12_worse.py $E/m/e13p/pieces.json $m/pieces.json; x=$?; echo "e12_worse exit $x"
echo "## summary"; grep -v '^==' $g/summary.txt | cut -c1-230
echo "## drc classes"; grep -v '^  (' $g/drc.txt
echo "## log"; grep -n "LOCAL PLAN: the plan stage ends\|LOCAL PLAN: held copper LEFT\|TIMING CORRIDOR\|LOCAL DETOUR\|PLANNED COPPER REFUSED\|planned lanes laid\|IN4 JUMPER RF-A-2" $d/log.txt | cut -c1-330
echo "## four"; grep -v '^log:' $m/four.txt | head -8
echo "## targets"; $K $E/seeds/e12_netpieces_all.py $B $m/np.json 2>&1 | grep -v "$F"; x=$?
$S - $m/np.json $m/pieces.json <<'PY'
import json, sys
V = json.load(open(sys.argv[1])); L = {n.split("/")[-1]: k for n, k in json.load(open(sys.argv[2]))["links"].items()}
for net, want in (("+3V3_RF", ["U1405.5", "U1405.7", "C1437.1", "U1405.14", "U1404.14", "U303.14", "U712.6", "U812.6"]),
                  ("SQ_N", ["R181.2"]), ("Net-(U412-AIN3)", None), ("SMP_FBPG", None), ("ISNS_SMP", None),
                  ("FT_RTS_N", None), ("ETH_RXD1", None), ("ETH_RXD2", None), ("GND", ["C732.2"])):
    pcs = V.get(net, {"pieces": []})["pieces"]; main = max(pcs, key=len) if pcs else []
    if want is None:
        print("  %-16s KiCad links %d; pieces %d: %s" % (net, L.get(net, 0), len(pcs), " | ".join(" ".join(p[:4]) + (" +%d" % (len(p) - 4) if len(p) > 4 else "") for p in pcs)[:170]))
    else:
        print("  %-16s KiCad links %d; pieces %d; in the main piece: %s" % (net, L.get(net, 0), len(pcs), " ".join("%s:%s" % (w, "y" if w in main else "n") for w in want)))
PY
echo "## lengths (q2len: Q2 lane 1; netlen: LOOP1_P, LOOP1_N, SMP_FBPG, SQ2_P, SQ_P, SQ_N)"
$K $A/e14/e17/q2len.py $B 2>&1 | grep -v "$F" | grep -v "^$"
for n in LOOP1_P LOOP1_N SMP_FBPG SQ2_P SQ_P SQ_N; do echo -n "  $n "; $K $A/e14/e17/netlen.py $n $B 2>&1 | grep -v "$F" | grep -v "^$" | sed 's/^.*kicad_pcb *//'; done
echo "  -- the batch's same seed:"; for n in SQ2_P SQ_P SQ_N; do echo -n "  batch $n "; $K $A/e14/e17/netlen.py $n $e/DroneChirp-ECP5.kicad_pcb 2>&1 | grep -v "$F" | grep -v "^$" | sed 's/^.*kicad_pcb *//'; done
echo "## timing (lane match and the timing nets' pair_skew rows, against the batch's same seed)"
$S $E/seeds/timing_cmp.py $e/gates/pair_skew.json $g/pair_skew.json "$N vs e12 s$s"; echo "timing_cmp exit $?"
echo "## pairgap (routed board) against the batch's same seed"
$K $A/e19/pgdump.py $B $E/pg19/pgdump_$N.json > $E/pg19/pgdump_$N.log 2>&1; x=$?; echo "pgdump (e19) exit $x: $(tail -1 $E/pg19/pgdump_$N.log)"
$S $A/e19/pairgap.py $E/pg19/pgdump_$N.json --json $E/pg19/pairgap_$N.json > $E/pg19/pairgap_$N.txt; x=$?; echo "pairgap (e19 $(md5sum < $A/e19/pairgap.py | cut -c1-8)) exit $x"
grep "group pairs\|coupling (est\|EXEMPT (serdes field):" $E/pg19/pairgap_$N.txt; echo "  batch s$s: $(grep 'group pairs' $E/pg19/pairgap_b$s.txt)"
$S - $E/pg19/pairgap_b$s.json $E/pg19/pairgap_$N.json <<'PY'
import json, sys
for lab, f in (("batch", sys.argv[1]), ("t5", sys.argv[2])):
    e = json.load(open(f))[0]
    sq = [p for p in e["pairs"] if "SQ" in p["pair"]]
    print("  SQ in pairgap, %-5s: group mm %s; %d pairs with SQ: %s" % (lab, e["group_mm"].get("SQ"), len(sq),
          "; ".join("%s %.2f mm (%d runs, gap %.3f, %s)" % ("/".join(p["pair"]), p["total"], p["runs"], p["gap"], ",".join(p["layers"])) for p in sq) or "none"))
PY
$S - $E/pg19/pairgap_b$s.json $E/pg19/pairgap_$N.json <<'PY'
import json, sys
def runs(f):
    out = {}
    for e in json.load(open(f)):
        for p in e.get("pairs", []):
            for w in p.get("worst", []):
                k = (tuple(sorted((w["gA"], w["gB"]))), w["layer"])
                out[k] = out.get(k, 0.0) + w["length"]
    return out
rb, rv = runs(sys.argv[1]), runs(sys.argv[2])
new = {k: v for k, v in rv.items() if k not in rb}
more = {k: (rb[k], v) for k, v in rv.items() if k in rb and v > rb[k] + 0.05}
print("  pairgap group pairs by layer: t5 %d, batch %d; NEW against the batch: %d %s" % (len(rv), len(rb), len(new),
      "; ".join("%s/%s %s %.2f mm" % (k[0][0], k[0][1], k[1], v) for k, v in sorted(new.items()))))
print("  longer than the batch's (same pair and layer): %s" % ("; ".join("%s/%s %s %.2f -> %.2f mm" % (k[0][0], k[0][1], k[1], a, b) for k, (a, b) in sorted(more.items())) or "none"))
PY
