#!/bin/bash
# run.sh NAME [VAR=VALUE | -u VAR ...] (E22): one first-pass-only route in e22/tree (e12/camp's copy), seed 6, e12's settings.
set -u
I=$(cd "$(dirname "$0")" && pwd); T=$I/tree; n=$1; shift; d=$I/runs/$n; mkdir -p $d
log() { echo "$(date '+%F %T') $*" >> $I/logs/progress.txt; }
log "start $n pgid $(ps -o pgid= $$ | tr -d ' ') extra: $*"
cd $T
env KICAD_APPRUN=$I/../e12/AppRunG KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad PYTHONDONTWRITEBYTECODE=1 \
    MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$I OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 \
    COSTASLINK_IN2_COST=1.6 DRONECHIRP_EXIT_LAYERS=F DRONECHIRP_HW_FROZEN=$T/build/frozen_hw_rp18 DRONECHIRP_PAD_VIAS_ALL=1 \
    DRONECHIRP_POWER_CLASS=1 DRONECHIRP_SMALL_VIAS=sig,bb DRONECHIRP_SNAP=1 DRONECHIRP_GND_FINAL=1 DRONECHIRP_PAIR_ROUTER=pairs \
    DRONECHIRP_SNAPSHOT=$d/first.kicad_pcb DRONECHIRP_STAMPS_ON=1 DRONECHIRP_STAMPS=$d/stamps \
    DRONECHIRP_PLACEMENT=$T/hardware/placement.json DRONECHIRP_SRC_PLACEMENT=$T/hardware/placement.json DRONECHIRP_PAD_VIAS=1 \
    COSTASLINK_ROUTE_SEED=6 DRONECHIRP_REPAIR_S=600 DRONECHIRP_OUT=$d DRONECHIRP_FIRST_ONLY=1 \
    DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json \
    env "$@" nice -n 19 ionice -c3 python3 gen/board.py > $d/log.txt 2>&1 < /dev/null
x=$?; log "end $n rc=$x $(grep -a 'before the repair' $d/log.txt | tail -1)"
