#!/bin/bash
# base.sh CORE (E13, pod agent 24): the base plan a0b7a6d7 (e9c/runs/allc) through the same gate and measure as the
# variants: pc.sh allc (placement gate, e13/gt = 30143d8's tools) then measure.sh allc (route_kicad_pieces, no --base).
E=$(cd "$(dirname "$0")" && pwd); c=${1:-21}; A=$(readlink -f $E/../e9c/runs/allc)
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 1 >> $E/logs/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
echo "$(date '+%F %T') start base pgid $(ps -o pgid= $$ | tr -d ' ') core $c" >> $E/logs/progress.txt
$E/pc.sh allc $A/DroneChirp-ECP5.kicad_pcb $c > /dev/null 2>&1
$E/measure.sh allc $A - $c
echo "$(date '+%F %T') done base: gate $(tail -2 $E/out/pc_allc.txt | head -1 | cut -c1-120); pieces $(cat $E/m/allc/rc.txt | tr '\n' ' ')" >> $E/logs/progress.txt
