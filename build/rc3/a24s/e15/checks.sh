#!/bin/bash
# checks.sh NAME VARIANT CORE (E13/E15, pod agent 24; E15: (b) with the ruled shared-item match, (c) the e15 targets): runs/NAME against the base
# plan a0b7a6d7 (e9c/runs/allc; its gate and pieces from base.sh): (a) ripple.py, inside/outside 10 mm of the moved
# parts (reported only); (b) gatecmp.py, no new non-zone gate item; (c) netcmp.py, target nets as planned or better and
# no net newly in pieces; plus four.py and the REFUSED lines against the base log.  Output out/checks_NAME.txt.
E=$(cd "$(dirname "$0")" && pwd); n=$1; v=$2; c=${3:-23}; A=$(readlink -f $E/../e9c/runs/allc); d=$E/runs/$n; o=$E/out/checks_$n.txt
{
echo "== $n (variant $v) $(date '+%F %T'); board $(md5sum < $d/DroneChirp-ECP5.kicad_pcb | cut -c1-8)"
echo "-- (a) ripple"
nice -n 19 taskset -c $c python3 $E/ripple.py $A/DroneChirp-ECP5.kicad_pcb $d/DroneChirp-ECP5.kicad_pcb $v
echo "-- (b) gate: base $(tail -2 $E/out/pc_allc.txt | head -1 | cut -c1-110)"
echo "   variant $(tail -2 $E/out/pc_$n.txt | head -1 | cut -c1-110)"
nice -n 19 taskset -c $c python3 $E/gatecmp.py $E/boards/allc/drc.json $E/boards/$n/drc.json; echo "gatecmp exit $?"
echo "-- (c) nets"
$E/measure.sh $n $d $E/m/allc/pieces.json $c
echo "pieces/four: $(cat $E/m/$n/rc.txt | tr '\n' ' ')"; head -1 $E/m/$n/pieces.txt
nice -n 19 taskset -c $c python3 $E/netcmp.py $E/m/allc/pieces.json $E/m/$n/pieces.json e15; echo "netcmp exit $?"
echo "-- four.py"; cat $E/m/$n/four.txt | head -12
echo "-- REFUSED lines (< base only, > variant only):"
diff <(grep -h "REFUSED" $A/log.txt | sed 's/  */ /g' | sort) <(grep -h "REFUSED" $d/log.txt | sed 's/  */ /g' | sort); echo "diff exit $?"
} > $o 2>&1
cat $o
