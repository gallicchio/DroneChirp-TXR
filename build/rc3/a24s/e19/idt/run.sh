#!/bin/bash
# E19 (ECP5 layout agent 25, 2026-12-19): the flag-off identity build of e19_fast_gap_draft.patch (DRONECHIRP_FAST_GAP,
# default 0 = off).  From e13i/run.sh: ECP5 0207c6e (the E12+E13 batch is in it) + only e19/patches/e19_fast_gap_draft.patch;
# gen/board.py --planned with e13i's environment (seed 4), the E19 knobs unset.  Must equal e13i/runs/plan
# (ff206d00, 14,149 items) as item sets (e7b/idt/cmp_items.py).
set -u
I=$(cd "$(dirname "$0")" && pwd); S=$HOME/pcbs/DroneChirp-ECP5; T=$I/tree; d=$I/runs/plan; A=$I/../..
PATCH=$A/e19/patches/e19_fast_gap_draft.patch
mkdir -p $I/logs
log() { echo "$(date '+%F %T') $*" >> $I/logs/progress.txt; }
[ -e "$T" ] && { log "tree exists"; exit 1; }
mkdir -p "$T" "$d"
log "patch $(md5sum < $PATCH | cut -c1-8)"
git -C "$S" archive 0207c6e | tar -x -C "$T"
( cd "$S/build" && find . -maxdepth 1 -type f -size -5M -printf '%P\0' ) | ( cd "$S/build" && xargs -0 cp -p --no-dereference -t "$T/build/" )
cp -p "$S"/gen/vendored/MMCX-TH_BWMMCX-KE.wrl "$S"/gen/vendored/QTH-020-01-F-D-DP-A.stp \
      "$S"/gen/vendored/SMA-TH_5P-L14.5-W6.0-H9.6_BWSMA-KWE-Z001.wrl "$T/gen/vendored/"
cd "$T" && git init -q && git add -A gen tools sim hardware >/dev/null 2>&1 && git -c user.name=c -c user.email=c@localhost commit -qm 0207c6e >/dev/null
[ "$(git rev-parse --show-toplevel)" = "$(pwd -P)" ] || { log "not its own git root"; exit 1; }
git apply $PATCH; x=$?; [ $x = 0 ] || { log "apply $(basename $PATCH) failed rc=$x"; exit 1; }
log "tree $(git diff --stat | tail -1); new $(git status --short | grep '^??' | tr '\n' ' '); symlinks $(find "$T" -type l | wc -l); md5 $(md5sum gen/routing.py gen/router.py gen/pairs.py gen/routes.py gen/fastgap.py | cut -c1-8 | tr '\n' ' ')"
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 2 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
log "start build"
env -u DRONECHIRP_FAST_GAP -u DRONECHIRP_FAST_GAP_FB -u DRONECHIRP_FAST_GAP_ESC \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$I \
    KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG \
    KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad \
    COSTASLINK_IN2_COST=1.6 DRONECHIRP_EXIT_LAYERS=F DRONECHIRP_HW_FROZEN=$T/build/frozen_hw_rp18 \
    DRONECHIRP_PAD_VIAS_ALL=1 DRONECHIRP_POWER_CLASS=1 DRONECHIRP_SMALL_VIAS=sig,bb DRONECHIRP_GND_FINAL=1 \
    DRONECHIRP_PAIR_ROUTER=pairs DRONECHIRP_PLACEMENT=$T/hardware/placement.json DRONECHIRP_PAD_VIAS=1 \
    COSTASLINK_ROUTE_SEED=4 DRONECHIRP_REPAIR_S=600 DRONECHIRP_OUT=$d DRONECHIRP_STAMPS=$d/stamps \
    DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json DRONECHIRP_TRIAL=NONE \
    nice -n 19 ionice -c3 python3 gen/board.py --planned > $d/log.txt 2>&1 < /dev/null
x=$?; log "end build rc=$x $(md5sum < $d/DroneChirp-ECP5.kicad_pcb 2>/dev/null | cut -c1-12)"
[ $x = 0 ] || exit 1
env -u PYTHONHOME -u PYTHONPATH nice -n 19 python3 $A/e7b/idt/cmp_items.py $A/e13i/runs/plan/DroneChirp-ECP5.kicad_pcb $d/DroneChirp-ECP5.kicad_pcb > $I/cmp_vs_e13i.txt 2>&1
x=$?; log "cmp_items vs e13i rc=$x: $(head -3 $I/cmp_vs_e13i.txt | tr '\n' ' ')"
grep -c "FAST_GAP" $d/log.txt > $I/fast_gap_lines.txt 2>&1
log "done"
