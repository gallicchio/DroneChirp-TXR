#!/bin/bash
# base_measures.sh CORE (E16, pod agent 24): the base plan ff206d00's gate (pc.sh) and pieces (measure.sh) with e16's tools,
# for checks (b) and (c) of the locality tests.
E=$(cd "$(dirname "$0")" && pwd); c=${1:-24}; B=$E/../e13i/runs/plan
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 1 > /dev/null 2>&1; do timeout 60 tail -f /dev/null; done
echo "$(date '+%F %T') base measures start (pgid $(ps -o pgid= $$ | tr -d ' '), core $c)" >> $E/logs/progress.txt
bash $E/pc.sh base $B/DroneChirp-ECP5.kicad_pcb $c; x=$?
echo "$(date '+%F %T') base pc.sh rc=$x: $(tail -1 $E/out/pc_base.txt)" >> $E/logs/progress.txt
bash $E/measure.sh base $B - $c; x=$?
echo "$(date '+%F %T') base measure rc=$x: $(cat $E/m/base/rc.txt | tr '\n' ' ')" >> $E/logs/progress.txt
