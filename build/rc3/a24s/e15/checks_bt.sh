#!/bin/bash
# checks_bt.sh NAME CORE (E15 seed check, pod agent 24, 2026-12-19): the plan runs/NAME (bt tree: the batch + draft b)
# against the batch's plan e13p (e12/runs/e13p, pcb 1f3b8493; its gate and pieces copied from agent 23's e12/boards/e13p
# and e12/m/e13p): (a) ripple.py (keep-out box, 10 mm); (b) gatecmp.py (the ruled shared-item match); (c) netcmp.py e15b
# (the E15 targets and FT_RTS_N; no net newly in pieces); four.py; the REFUSED lines; the batch targets on both plans
# (netpieces_all: U1405.14, U1404.14, U303.14 in +3V3_RF's main piece, AIN3, C732.2 in GND's); the keep-out lines.
E=$(cd "$(dirname "$0")" && pwd); n=$1; c=${2:-25}; A=$(readlink -f $E/../e12/runs/e13p); d=$E/runs/$n; o=$E/out/checks_$n.txt
K="nice -n 19 taskset -c $c env PYTHONDONTWRITEBYTECODE=1 $HOME/.local/kicad10/AppDir/AppRun python3.11"
{
echo "== $n vs e13p $(date '+%F %T'); board $(md5sum < $d/DroneChirp-ECP5.kicad_pcb | cut -c1-8), base $(md5sum < $A/DroneChirp-ECP5.kicad_pcb | cut -c1-8)"
echo "-- (a) ripple"
nice -n 19 taskset -c $c python3 $E/ripple.py $A/DroneChirp-ECP5.kicad_pcb $d/DroneChirp-ECP5.kicad_pcb e15
echo "-- (b) gate: base $(tail -2 $E/out/pc_e13p.txt | head -1 | cut -c1-110)"
echo "   variant $(tail -2 $E/out/pc_$n.txt | head -1 | cut -c1-110)"
nice -n 19 taskset -c $c python3 $E/gatecmp.py $E/boards/e13p/drc.json $E/boards/$n/drc.json; echo "gatecmp exit $?"
echo "-- (c) nets"
$E/measure.sh $n $d $E/m/e13p/pieces.json $c
echo "pieces/four: $(cat $E/m/$n/rc.txt | tr '\n' ' ')"; head -1 $E/m/$n/pieces.txt; grep "^against" $E/m/$n/pieces.txt
nice -n 19 taskset -c $c python3 $E/netcmp.py $E/m/e13p/pieces.json $E/m/$n/pieces.json e15b; echo "netcmp exit $?"
echo "-- four.py"; head -6 $E/m/$n/four.txt
echo "-- REFUSED lines (< base only, > variant only):"
diff <(grep -h "REFUSED" $A/log.txt | sed 's/  */ /g' | sort) <(grep -h "REFUSED" $d/log.txt | sed 's/  */ /g' | sort); echo "diff exit $?"
echo "-- keep-out lines"; grep -h "keep-out" $d/log.txt | grep -v STAMP
echo "-- batch targets (netpieces_all; base e13p | variant)"
for b in $A $d; do
  t=$(basename $b); $K $E/e12_netpieces_all.py $b/DroneChirp-ECP5.kicad_pcb $E/out/np_plan_$t.json > /dev/null 2>&1
  python3 - $E/out/np_plan_$t.json $t <<'PY'
import json, sys
V = json.load(open(sys.argv[1]))
for net, want in (("+3V3_RF", ["U1405.14", "U1404.14", "U303.14"]), ("GND", ["C732.2"]), ("Net-(U412-AIN3)", None), ("FT_RTS_N", None)):
    pcs = V.get(net, {"pieces": []})["pieces"]; main = max(pcs, key=len) if pcs else []
    print("  %-5s %-16s pieces %d; %s" % (sys.argv[2], net, len(pcs), " ".join("%s:%s" % (w, "main" if w in main else "NOT main") for w in want) if want else ("WHOLE" if len(pcs) == 1 else "IN PIECES")))
PY
done
} > $o 2>&1
cat $o
