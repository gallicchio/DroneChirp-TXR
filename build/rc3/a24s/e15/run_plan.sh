#!/bin/bash
# run_plan.sh NAME CORE [TREE] (E15, pod agent 24, 2026-12-19; a copy of e13/run_plan.sh): one gen/board.py --planned build
# in e15/TREE/DroneChirp-ECP5 (ECP5 ad833b7 + the E15 gen/ draft, applied), seed 4, E6's settings, pinned to CORE, nice 19,
# ionice c3; DRONECHIRP_HOP_DUMP=runs/NAME/hops.json (the power hops as laid; it writes a file and changes no copper); then
# pc.sh NAME (the placement gate, 30143d8's tools and frozen rp18 schematics).  Output e15/runs/NAME; progress to
# e15/logs/progress.txt.
E=$(cd "$(dirname "$0")" && pwd); n=$1; core=$2; T=$E/${3:-plan}/DroneChirp-ECP5; d=$E/runs/$n
pg=$(ps -o pgid= $$ | tr -d ' ')
mkdir -p $d
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 1 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
echo "$(date '+%F %T') start $n core $core pgid $pg tree ${3:-plan} placement $(md5sum < $T/hardware/placement.json | cut -c1-8) in4 $(md5sum < $T/gen/in4_plan_v6.json | cut -c1-8)" >> $E/logs/progress.txt
cd $T
t0=$(date +%s)
env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$E \
    KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG FG_SLICE=$core \
    KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad \
    COSTASLINK_IN2_COST=1.6 DRONECHIRP_EXIT_LAYERS=F DRONECHIRP_HW_FROZEN=$T/build/frozen_hw_rp18 \
    DRONECHIRP_PAD_VIAS_ALL=1 DRONECHIRP_POWER_CLASS=1 DRONECHIRP_SMALL_VIAS=sig,bb DRONECHIRP_GND_FINAL=1 \
    DRONECHIRP_PAIR_ROUTER=pairs DRONECHIRP_PLACEMENT=$T/hardware/placement.json DRONECHIRP_PAD_VIAS=1 \
    COSTASLINK_ROUTE_SEED=4 DRONECHIRP_REPAIR_S=600 DRONECHIRP_OUT=$d DRONECHIRP_STAMPS=$d/stamps DRONECHIRP_HOP_DUMP=$d/hops.json \
    DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json DRONECHIRP_TRIAL=NONE \
    nice -n 19 ionice -c3 taskset -c $core python3 gen/board.py --planned > $d/log.txt 2>&1 < /dev/null
x=$?
echo "$(date '+%F %T') end $n rc=$x $(( $(date +%s) - t0 )) s pcb $(md5sum < $d/DroneChirp-ECP5.kicad_pcb 2>/dev/null | cut -c1-12)" >> $E/logs/progress.txt
[ $x = 0 ] && $E/pc.sh $n $d/DroneChirp-ECP5.kicad_pcb $core > /dev/null 2>&1
echo "$(date '+%F %T') gate $n: $(tail -2 $E/out/pc_$n.txt 2>/dev/null | head -1 | cut -c1-200)" >> $E/logs/progress.txt
echo "$(date '+%F %T') done $n" >> $E/logs/progress.txt
