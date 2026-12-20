#!/bin/bash
# run_stack_off.sh (E20 stack, ECP5 layout agent 25, 2026-12-19): the flag-off identity build of the series (patches/
# stack_series.txt: E19 v3, graze v2, P26 tie join, E20 v3, E20b after graze) on ECP5 0207c6e: e20/stack (its own git
# root; its diff is stack_series.patch), gen/board.py --planned with e13i's environment (seed 4), every flag of the series
# unset.  Must equal e13i/runs/plan (ff206d00, 14,149 items) as item sets (e7b/idt/cmp_items.py).
set -u
I=$(cd "$(dirname "$0")" && pwd); T=$I/stack; d=$I/runs/stack_off; A=$I/..
PATCH=$I/patches/stack_series.patch
echo $$ > $I/run_stack_off.pid
log() { echo "$(date '+%F %T') $*" >> $I/logs/progress.txt; }
[ -e "$d" ] && { log "stack: $d exists"; exit 1; }
mkdir -p "$d"
cd "$T"
[ "$(git rev-parse --show-toplevel)" = "$(pwd -P)" ] || { log "stack: not its own git root"; exit 1; }
git diff | cmp -s - $PATCH || { log "stack: the tree's diff is not the series"; exit 1; }
log "stack: tree = 0207c6e + series $(md5sum < $PATCH | cut -c1-8); symlinks $(find "$T" -type l | wc -l)"
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 2 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
log "stack: start build (pgid $(ps -o pgid= $$ | tr -d ' '))"
t0=$(date +%s)
env -u DRONECHIRP_GRAZE_REPAIR -u DRONECHIRP_FAST_GAP -u DRONECHIRP_FAST_GAP_FB -u DRONECHIRP_FAST_GAP_ESC \
    -u DRONECHIRP_FAST_GAP_EXEMPT -u DRONECHIRP_P26_TIE_JOIN -u DRONECHIRP_EP_VIAS4 -u DRONECHIRP_EP_SAMENET \
    -u DRONECHIRP_EP_TOPUP -u DRONECHIRP_E20_DUMP -u DRONECHIRP_COUPLED_MAP -u DRONECHIRP_LANES_SERVER \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$I \
    KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG \
    KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad \
    COSTASLINK_IN2_COST=1.6 DRONECHIRP_EXIT_LAYERS=F DRONECHIRP_HW_FROZEN=$T/build/frozen_hw_rp18 \
    DRONECHIRP_PAD_VIAS_ALL=1 DRONECHIRP_POWER_CLASS=1 DRONECHIRP_SMALL_VIAS=sig,bb DRONECHIRP_GND_FINAL=1 \
    DRONECHIRP_PAIR_ROUTER=pairs DRONECHIRP_PLACEMENT=$T/hardware/placement.json DRONECHIRP_PAD_VIAS=1 \
    COSTASLINK_ROUTE_SEED=4 DRONECHIRP_REPAIR_S=600 DRONECHIRP_OUT=$d DRONECHIRP_STAMPS=$d/stamps \
    DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json DRONECHIRP_TRIAL=NONE \
    nice -n 19 ionice -c3 python3 gen/board.py --planned > $d/log.txt 2>&1 < /dev/null
x=$?; log "stack: end build rc=$x $(( $(date +%s) - t0 )) s; board $(md5sum < $d/DroneChirp-ECP5.kicad_pcb 2>/dev/null | cut -c1-12)"
[ $x = 0 ] || exit 1
env -u PYTHONHOME -u PYTHONPATH nice -n 19 python3 $A/e7b/idt/cmp_items.py $A/e13i/runs/plan/DroneChirp-ECP5.kicad_pcb $d/DroneChirp-ECP5.kicad_pcb > $I/out/cmp_stack_off_vs_e13i.txt 2>&1
x=$?; log "stack: cmp_items vs e13i rc=$x: $(head -3 $I/out/cmp_stack_off_vs_e13i.txt | tr '\n' ' ')"
log "stack: flag lines in the log: EP TOPUP $(grep -c 'EP TOPUP\|ep top-up' $d/log.txt), EP_SAMENET $(grep -c 'EP_SAMENET\|EP VIA SAMENET' $d/log.txt), P26_TIE_JOIN $(grep -c 'P26_TIE_JOIN' $d/log.txt), graze $(grep -c 'GRAZE\|graze:' $d/log.txt), fast gap $(grep -ci 'fast.gap\|FAST_GAP' $d/log.txt); done"
