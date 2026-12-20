#!/bin/bash
# E19 (ECP5 layout agent 25, 2026-12-19): the flag-off baseline for the flag-on build's peak memory and time (run.sh had no
# /usr/bin/time), and the flag-off identity of patch v2: as run_on.sh with every E19 knob unset.  Output runs/plan_off2.
# (made from run_on.sh by sed: only the knobs, the output folder and the log tag differ)
# SerDes field) on idt/tree = ECP5 0207c6e + e19_fast_gap_v2.patch (draft 15a66026 + v2_delta 0ec3d239 = v2 04b6481a),
# gen/board.py --planned with e13i's environment (seed 4), as run.sh but for the flag.  /usr/bin/time -v for the peak
# memory.  Output runs/plan_on; then cmp_items against e13i/runs/plan (information only).
set -u
I=$(cd "$(dirname "$0")" && pwd); T=$I/tree; d=$I/runs/plan_off2; A=$I/../..
mkdir -p $I/logs
log() { echo "$(date '+%F %T') $*" >> $I/logs/progress.txt; }
[ -d "$T/gen" ] || { log "off2: no tree"; exit 1; }
[ -e "$d" ] && { log "off2: $d exists"; exit 1; }
mkdir -p "$d"
cd "$T"
[ "$(git rev-parse --show-toplevel)" = "$(pwd -P)" ] || { log "off2: not its own git root"; exit 1; }
ok=1; for f in fastgap.py fastgap_exempt.json routing.py router.py pairs.py routes.py negotiate.py walled.py; do
  cmp -s gen/$f $A/e19/ptree/gen/$f || { ok=0; log "off2: gen/$f differs from ptree"; }; done
[ $ok = 1 ] || exit 1
log "off2: tree = v2 $(md5sum < $A/e19/patches/e19_fast_gap_v2.patch | cut -c1-8); symlinks $(find "$T" -type l | wc -l); md5 $(md5sum gen/routing.py gen/router.py gen/pairs.py gen/routes.py gen/fastgap.py gen/fastgap_exempt.json | cut -c1-8 | tr '\n' ' ')"
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 2 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
log "off2: start build (pgid $(ps -o pgid= $$ | tr -d ' '))"
t0=$(date +%s)
env -u DRONECHIRP_FAST_GAP_FB -u DRONECHIRP_FAST_GAP_ESC -u DRONECHIRP_FAST_GAP_EXEMPT -u DRONECHIRP_FAST_GAP \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$I \
    KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG \
    KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad \
    COSTASLINK_IN2_COST=1.6 DRONECHIRP_EXIT_LAYERS=F DRONECHIRP_HW_FROZEN=$T/build/frozen_hw_rp18 \
    DRONECHIRP_PAD_VIAS_ALL=1 DRONECHIRP_POWER_CLASS=1 DRONECHIRP_SMALL_VIAS=sig,bb DRONECHIRP_GND_FINAL=1 \
    DRONECHIRP_PAIR_ROUTER=pairs DRONECHIRP_PLACEMENT=$T/hardware/placement.json DRONECHIRP_PAD_VIAS=1 \
    COSTASLINK_ROUTE_SEED=4 DRONECHIRP_REPAIR_S=600 DRONECHIRP_OUT=$d DRONECHIRP_STAMPS=$d/stamps \
    DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json DRONECHIRP_TRIAL=NONE \
    nice -n 19 ionice -c3 /usr/bin/time -v -o $d/time.txt python3 gen/board.py --planned > $d/log.txt 2>&1 < /dev/null
x=$?; log "off2: end build rc=$x $(( $(date +%s) - t0 )) s; $(grep -E 'Maximum resident|Elapsed' $d/time.txt | tr -s ' ' | tr '\n' ' '); board $(md5sum < $d/DroneChirp-ECP5.kicad_pcb 2>/dev/null | cut -c1-12)"
[ $x = 0 ] || exit 1
env -u PYTHONHOME -u PYTHONPATH nice -n 19 python3 $A/e7b/idt/cmp_items.py $A/e13i/runs/plan/DroneChirp-ECP5.kicad_pcb $d/DroneChirp-ECP5.kicad_pcb > $I/cmp_off2_vs_e13i.txt 2>&1
x=$?; log "off2: cmp_items vs e13i rc=$x: $(head -3 $I/cmp_off2_vs_e13i.txt | tr '\n' ' ')"
log "off2: FAST_GAP lines $(grep -c 'FAST_GAP' $d/log.txt); done"
