#!/bin/bash
# collect.sh SEED (E12/E13 campaign, agent 23f): one seed's numbers for the report, after measure_seed.sh sSEED has run.
# KiCad pieces (worse.py against the plan e13p), gates (summary, drc classes, lanes, pair_skew REF_MON rows, against
# E11's same seed), four.py, REF_MON's lane line, targets (netpieces_all on the final board), E12TRACE summary.
s=$1; E=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e12; d=$E/camp/build/campaign/e12/s$s; g=$d/gates
e=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e11/camp/build/campaign/e11/s$s/gates; m=$E/m/s$s
S="env -u PYTHONHOME -u PYTHONPATH python3"; F='^swig\|Debug\|assert\|webkit\|^ln:'
K="nice -n 19 taskset -c ${FG_SLICE:-27} env PYTHONDONTWRITEBYTECODE=1 $HOME/.local/kicad10/AppDir/AppRun python3.11"
echo "######## s$s  board $(cut -c1-8 $m/board_md5.txt)  $(cat $m/rc.txt | tr '\n' ' ')"
$S $E/worse.py $E/m/e13p/pieces.json $m/pieces.json
echo "## summary"; grep -v '^==' $g/summary.txt | cut -c1-230
echo "## drc classes"; grep -v '^  (' $g/drc.txt
echo "## log"; grep -n "IN4 PLAN\|POURS DROPPED\|PLANNED COPPER REFUSED\|lane REF_MON" $d/log.txt | cut -c1-330
echo "## four"; grep -v '^log:' $m/four.txt | head -8
echo "## lanes: in pieces + REF_MON (e12 | e11)"; for f in $g/lanes.txt $e/lanes.txt; do echo "  -- $f" | sed 's#.*/campaign/#  -- #'; grep 'PIECES' $f; awk '/^   REF_MON /{p=1} p&&/^   [A-Z]/&&!/^   REF_MON /{p=0} p' $f; done
echo "## pair_skew REF_MON rows + FAIL count (e12 | e11)"; for f in $g/pair_skew.txt $e/pair_skew.txt; do echo "  -- $f" | sed 's#.*/campaign/#  -- #'; grep -i 'REF_MON\|monitor' $f | cut -c1-330; grep 'pair_skew FAIL' $(dirname $f)/summary.txt; done
echo "## targets"; $K $E/netpieces_all.py $d/DroneChirp-ECP5.kicad_pcb $E/out/np_s$s.json 2>&1 | grep -v "$F"
$S - $E/out/np_s$s.json $m/pieces.json <<'PY'
import json, sys
V = json.load(open(sys.argv[1])); L = {n.split("/")[-1]: k for n, k in json.load(open(sys.argv[2]))["links"].items()}
for net, want in (("+3V3_RF", ["U1405.14", "U1404.14", "U303.14", "U1405.5", "C1437.1", "U712.6", "U812.6"]),
                  ("GND", ["R1430.2", "C732.2", "R121.2", "C132.1"]),
                  ("Net-(U412-AIN3)", None), ("SM_VT", None), ("DET_A", None), ("CML_SNS_A", None), ("ETH_RXD1", None),
                  ("ETH_RXD2", None), ("PHY_RX_CTL", None), ("Net-(R523-Pad1)", None), ("THERM_N", None)):
    pcs = V.get(net, {"pieces": []})["pieces"]; main = max(pcs, key=len) if pcs else []
    if want is None:
        print("  %-16s KiCad links %d; pieces %d: %s" % (net, L.get(net, 0), len(pcs), " | ".join(" ".join(p[:4]) + (" +%d" % (len(p) - 4) if len(p) > 4 else "") for p in pcs)[:170]))
    else:
        print("  %-16s KiCad links %d; pieces %d; in the main piece: %s" % (net, L.get(net, 0), len(pcs), " ".join("%s:%s" % (w, "y" if w in main else "n") for w in want)))
PY
echo "## E12TRACE"; $S $E/trace_sum.py $d/log.txt
