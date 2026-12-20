#!/bin/bash
# collect21.sh SEED SEED_DIR NAME (E21 draft, pod agent 24, 2026-12-19; collect5.sh's copy with E21's additions): one routed
# E21 seed (SEED_DIR: its campaign directory, log.txt, gates/, drc.json, the board) against the batch's same seed (agent
# 23's e12 campaign, read only), measured as the batch was (measure_seed.sh with SEED_DIR / MNAME first: m/NAME).
# Added for judge21: the plan's log lines (planned lanes, LANE GUARD with its per-lane "already a rail's pour", the
# timing corridors' hold lines, the IN4 jumpers, tune's lane match), the batch seed's same lines, epaudit (agent 25's
# e20/epaudit.py, copied as seeds/epaudit_e20.py 740e19cb) on the routed board, gatecmp's counted gate items against the
# batch seed with each item's cause (gateclass.py), and E19's pairgap with every run's estimated coupling.  Reads only; writes m/NAME, pg19/*_NAME*, the report
# on stdout (judge21 reads out/collect21_NAME.txt).
s=$1; d=$2; N=$3; E=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e16; A=$E/..; g=$d/gates
e=$A/e12/camp/build/campaign/e12/s$s; m=$E/m/$N; B=$d/DroneChirp-ECP5.kicad_pcb
[ -n "$s" ] && [ -d "$d" ] && [ -n "$N" ] || { echo "usage: collect21.sh SEED SEED_DIR NAME"; exit 2; }
S="env -u PYTHONHOME -u PYTHONPATH python3"; F='^swig\|Debug\|assert\|webkit\|^ln:'
K="nice -n 19 taskset -c ${FG_SLICE:-22,23,25} env PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 $HOME/.local/kicad10/AppDir/AppRun python3.11"
echo "######## $N (s$s)  dir $d  board $(cut -c1-8 $m/board_md5.txt 2>/dev/null)  $(cat $m/rc.txt 2>/dev/null | tr '\n' ' ')"
$S $E/seeds/e12_worse.py $E/m/e13p/pieces.json $m/pieces.json; x=$?; echo "e12_worse exit $x"
echo "## summary"; grep -v '^==' $g/summary.txt | cut -c1-230
echo "## drc classes"; grep -v '^  (' $g/drc.txt
echo "## plan log (seed)"
grep -n "planned lanes laid\|LANE REFUSED\|LANE GUARD\|IN4 JUMPER\|TIMING [A-Z]* .*: \(held\|NOT HELD\) for the\|TIMING CORRIDOR REFUSED\|lane match: \|LOCAL DETOUR\|PLANNED COPPER REFUSED" $d/log.txt | cut -c1-1500
echo "## plan log (batch s$s)"
grep -n "planned lanes laid\|LANE GUARD\|IN4 JUMPER\|lane match: " $e/log.txt | sed 's/^/batch: /' | cut -c1-1500
echo "## lane gate"; grep -A30 "^lane gate (lanes.json)" $g/summary.txt | grep "lane gate\|IN [0-9] PIECES\|UNEQUAL" | cut -c1-200
echo "## four"; grep -v '^log:' $m/four.txt | head -8; echo "four rc: $(grep ' four rc=' $m/rc.txt | tail -1)"
echo "## epaudit (e20 740e19cb, routed board)"
$K $E/seeds/epaudit_e20.py $B 2>&1 | grep -v "$F" | grep -v "^$" | grep -v "^  OK \|^  tab "; x=$?; echo "epaudit grep exit $x"
echo "## gatecmp (counted gate items, against the batch's same seed)"
$S $E/gatecmp.py $e/drc.json $d/drc.json 2>&1 | head -40; echo "gatecmp exit $?"
# (DECISIONS ~23:xx ruling 3) each counted item with its cause; GEN_DIR: the seed tree's gen/ (its graze.py), by default
# SEED_DIR/../../../../gen (TREE/build/campaign/NAME/sN)
G=${GEN_DIR:-$(cd $d/../../../.. 2>/dev/null && pwd)/gen}
echo "## gate classes (seeds/gateclass.py $(md5sum < $E/seeds/gateclass.py | cut -c1-8), gen $G)"
$K $E/seeds/gateclass.py $G $B $d/drc.json $e/drc.json 2>&1 | grep -v "$F" | grep -v "^   GRAZE out"; echo "gateclass exit $?"
echo "## targets"; $K $E/seeds/e12_netpieces_all.py $B $m/np.json 2>&1 | grep -v "$F"
$S - $m/np.json $m/pieces.json <<'PY'
import json, sys
V = json.load(open(sys.argv[1])); L = {n.split("/")[-1]: k for n, k in json.load(open(sys.argv[2]))["links"].items()}
for net, want in (("+3V3_RF", ["U1405.5", "U1405.7", "C1437.1", "U1405.14", "U1404.14", "U303.14", "U712.6", "U812.6"]),
                  ("SQ_N", ["R181.2"]), ("Net-(U412-AIN3)", None), ("SMP_FBPG", None), ("ISNS_SMP", None),
                  ("+2V5_CML", None), ("+2V5_SMP", None), ("GND", ["C732.2"])):
    pcs = V.get(net, {"pieces": []})["pieces"]; main = max(pcs, key=len) if pcs else []
    if want is None:
        print("  %-16s KiCad links %d; pieces %d: %s" % (net, L.get(net, 0), len(pcs), " | ".join(" ".join(p[:4]) + (" +%d" % (len(p) - 4) if len(p) > 4 else "") for p in pcs)[:170]))
    else:
        print("  %-16s KiCad links %d; pieces %d; in the main piece: %s" % (net, L.get(net, 0), len(pcs), " ".join("%s:%s" % (w, "y" if w in main else "n") for w in want)))
PY
echo "## lengths (q2len: Q2 lane 1; netlen: LOOP1_P, LOOP1_N, SMP_FBPG)"
$K $A/e14/e17/q2len.py $B 2>&1 | grep -v "$F" | grep -v "^$"
for n in LOOP1_P LOOP1_N SMP_FBPG; do echo -n "  $n "; $K $A/e14/e17/netlen.py $n $B 2>&1 | grep -v "$F" | grep -v "^$" | sed 's/^.*kicad_pcb *//'; done
echo "## timing (lane match and the timing nets' pair_skew rows, against the batch's same seed)"
$S $E/seeds/timing_cmp.py $e/gates/pair_skew.json $g/pair_skew.json "$N vs e12 s$s"; echo "timing_cmp exit $?"
echo "## pairgap (E19, routed board) against the batch's same seed"
$K $A/e19/pgdump.py $B $E/pg19/pgdump_$N.json > $E/pg19/pgdump_$N.log 2>&1; x=$?; echo "pgdump (e19) exit $x: $(tail -1 $E/pg19/pgdump_$N.log)"
$S $A/e19/pairgap.py $E/pg19/pgdump_$N.json --json $E/pg19/pairgap_$N.json > $E/pg19/pairgap_$N.txt; x=$?; echo "pairgap (e19 $(md5sum < $A/e19/pairgap.py | cut -c1-8)) exit $x"
echo "## pairgap file"; grep -v "^exempt fields:\|^  base \|^  groups:\|^  field " $E/pg19/pairgap_$N.txt | cut -c1-220; echo "## pairgap file end"
echo "  batch s$s: $(grep 'group pairs, ' $E/pg19/pairgap_b$s.txt)"
echo "  batch s$s: $(grep 'coupling (est' $E/pg19/pairgap_b$s.txt)"
