#!/bin/bash
# E10 rebase (pod agent 24, 2026-12-18): the flag-off identity check at ECP5 30143d8 (db69cb1 + E9) with the walled-set
# port rebased onto it (patches/e10_walled_sets_30143d8.patch, applied in r30/DroneChirp-ECP5 by setup30.sh + git apply).
# gen/board.py --planned with E6's settings (as e7b/idt/run_idt.sh and e9c/run.sh), seed 4, DRONECHIRP_REWORK_WALLED
# unset; then e7b/idt/cmp_items.py against the coordinator's e9c/runs/allc board (a0b7a6d7 = 30143d8's code): must be
# equal item for item. One job: cores_ok 2, nice 19, ionice c3, taskset ${SLICE:-21}.
set -u
I=$(cd "$(dirname "$0")" && pwd); T=$I/DroneChirp-ECP5; d=$I/runs/i30; A=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s
SLICE=${SLICE:-21}
log() { echo "$(date '+%F %T') $*" >> $I/progress.txt; }
mkdir -p "$d"
cd "$T" || exit 1
[ "$(git rev-parse --show-toplevel 2>/dev/null)" = "$(pwd -P)" ] || { log "not its own git root"; exit 1; }
log "tree: $(md5sum gen/router.py gen/routing.py gen/routes.py gen/rework.py gen/walled.py gen/board.py gen/railplan.py hardware/placement.json | cut -c1-8 | tr '\n' ' '); symlinks $(find "$T" -type l | wc -l)"
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 2 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
log "start build (pgid $(ps -o pgid= $$ | tr -d ' '), core $SLICE)"
env -u DRONECHIRP_REWORK_WALLED OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$I \
    KICAD_APPRUN=$A/rc11/fr5m/fingen/guard/AppRunG FG_SLICE=$SLICE \
    KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad \
    COSTASLINK_IN2_COST=1.6 DRONECHIRP_EXIT_LAYERS=F DRONECHIRP_HW_FROZEN=$T/build/frozen_hw_rp18 \
    DRONECHIRP_PAD_VIAS_ALL=1 DRONECHIRP_POWER_CLASS=1 DRONECHIRP_SMALL_VIAS=sig,bb DRONECHIRP_GND_FINAL=1 \
    DRONECHIRP_PAIR_ROUTER=pairs DRONECHIRP_PLACEMENT=$T/hardware/placement.json DRONECHIRP_PAD_VIAS=1 \
    COSTASLINK_ROUTE_SEED=4 DRONECHIRP_REPAIR_S=600 DRONECHIRP_OUT=$d DRONECHIRP_STAMPS=$d/stamps \
    DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json DRONECHIRP_TRIAL=NONE \
    nice -n 19 ionice -c3 taskset -c $SLICE python3 gen/board.py --planned > $d/log.txt 2>&1 < /dev/null
x=$?; log "end build rc=$x $(md5sum < $d/DroneChirp-ECP5.kicad_pcb 2>/dev/null | cut -c1-32)"
[ $x = 0 ] || exit 1
python3 $A/e7b/idt/cmp_items.py $d/DroneChirp-ECP5.kicad_pcb $A/e9c/runs/allc/DroneChirp-ECP5.kicad_pcb > $I/cmp_i30_vs_allc.txt 2>&1
x=$?; log "cmp_items i30 vs allc (a0b7a6d7) rc=$x: $(head -4 $I/cmp_i30_vs_allc.txt | tr '\n' ' ')"
rm -f $d/DroneChirp-ECP5.kicad_pcb.pkl; rm -rf $d/stamps
log "done"
