#!/bin/bash
# power_import_test.sh NAME SRC RIP_ONLY [VAR=VALUE ...] (pod power helper, 2026-11-27; RC2's launch gate for a
# power-stage rework): launch.sh's rework with DRONECHIRP_POWER_STAGE=1 and DRONECHIRP_POWER_TEST, which stops after
# the import, the sense lines, the second feeds and DRONECHIRP_POWER_TEST_ROUTE's nets, saving runs/NAME/power_test.
# kicad_pcb.  Then tools/podfix/dropped.py SRC vs the import snapshot (runs/NAME/dropped.txt).  The gate: its "dropped
# nets" line names none outside the stage's own (the ripped nets, the AUGMENT rails, GND).  Waits for the run.
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)
N=$1; SRC=$(readlink -f "$2"); RIP=$3; shift 3; W=$M/build/podfix/runs/$N
bash $M/tools/podfix/launch.sh $N 11 SRC=$SRC RIP_ONLY=$RIP DRONECHIRP_POWER_STAGE=1 DRONECHIRP_POWER_TEST=$W/power_test.kicad_pcb "$@"
until grep -q "power test board ->\|Traceback" $W/route.log 2>/dev/null; do sleep 10; done
grep -q Traceback $W/route.log && { tail -5 $W/route.log; exit 1; }
KP=${KICAD_PYTHON:-"$HOME/.local/kicad10/AppDir/AppRun python3.11"}
$KP $M/tools/podfix/dropped.py $SRC $W/imported.kicad_pcb "$RIP" 2>/dev/null | grep -v "^$\|Debug" > $W/dropped.txt
grep "rework: .* meets\|POWER TRUNK\|ahead of the sense\|second feed\|power test route\|PIN VIA.*U406\|refused" $W/route.log | cut -c1-160
cat $W/dropped.txt
