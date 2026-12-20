#!/bin/bash
# run_plan.sh NAME TREE CORE [VAR=VALUE ...] (E16, pod agent 24, 2026-12-19): gen/board.py --planned in TREE with the
# coordinator's identity-build settings (e13i/run.sh: E6's, seed 4), extra env after CORE; out runs/NAME; then
# cmp_items.py against the base plan board ff206d00 (e13i/runs/plan) -> out/cmp_NAME.txt.  nice 19, ionice -c3, 1 core.
set -u
E=$(cd "$(dirname "$0")" && pwd); A=$E/..; n=$1; T=$(readlink -f $2); c=$3; shift 3
d=$E/runs/$n; mkdir -p $d
BASE=$A/e13i/runs/plan/DroneChirp-ECP5.kicad_pcb
log() { echo "$(date '+%F %T') $*" >> $E/logs/progress.txt; }
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 1 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
log "start $n (pgid $(ps -o pgid= $$ | tr -d ' '), core $c, tree $T, extra: $*)"
cd $T
env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$E \
    KICAD_APPRUN=$E/AppRunG KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad \
    COSTASLINK_IN2_COST=1.6 DRONECHIRP_EXIT_LAYERS=F DRONECHIRP_HW_FROZEN=$T/build/frozen_hw_rp18 \
    DRONECHIRP_PAD_VIAS_ALL=1 DRONECHIRP_POWER_CLASS=1 DRONECHIRP_SMALL_VIAS=sig,bb DRONECHIRP_GND_FINAL=1 \
    DRONECHIRP_PAIR_ROUTER=pairs DRONECHIRP_PLACEMENT=$T/hardware/placement.json DRONECHIRP_PAD_VIAS=1 \
    COSTASLINK_ROUTE_SEED=4 DRONECHIRP_REPAIR_S=600 DRONECHIRP_OUT=$d DRONECHIRP_STAMPS=$d/stamps \
    DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json DRONECHIRP_TRIAL=NONE \
    "$@" nice -n 19 ionice -c3 taskset -c $c python3 gen/board.py --planned > $d/log.txt 2>&1 < /dev/null
x=$?; log "end $n rc=$x $(md5sum < $d/DroneChirp-ECP5.kicad_pcb 2>/dev/null | cut -c1-12)"
rm -f $d/DroneChirp-ECP5.kicad_pcb.pkl
[ $x = 0 ] || exit 1
python3 $A/e7b/idt/cmp_items.py $BASE $d/DroneChirp-ECP5.kicad_pcb > $E/out/cmp_$n.txt 2>&1
x=$?; log "cmp_items $n vs ff206d00 rc=$x: $(head -3 $E/out/cmp_$n.txt | tr '\n' ' ')"
