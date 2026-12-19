#!/bin/bash
# Coordinator's identity build for the E12+E13 batch (2026-12-19): ECP5 31cad62 (= ad833b7's code) + r121_place, r121_gen,
# d1_r1428_u303, ep_ties_side (e12/patches), e13_placement, e13_in4_c1476 (e13/patches); no trace_u712 (prints only).
# gen/board.py --planned with E6's settings (seed 4). Must equal agent 23's e13p (1f3b8493, built on 30143d8 with
# trace_u712) as item sets (cmp_items.py) before the batch is installed in the ECP5.
set -u
I=$(cd "$(dirname "$0")" && pwd); S=$HOME/pcbs/DroneChirp-ECP5; T=$I/tree; d=$I/runs/plan; A=$I/..
log() { echo "$(date '+%F %T') $*" >> $I/logs/progress.txt; }
[ -e "$T" ] && { log "tree exists"; exit 1; }
mkdir -p "$T" "$d"
git -C "$S" archive 31cad62 | tar -x -C "$T"
( cd "$S/build" && find . -maxdepth 1 -type f -size -5M -printf '%P\0' ) | ( cd "$S/build" && xargs -0 cp -p --no-dereference -t "$T/build/" )
cp -p "$S"/gen/vendored/MMCX-TH_BWMMCX-KE.wrl "$S"/gen/vendored/QTH-020-01-F-D-DP-A.stp \
      "$S"/gen/vendored/SMA-TH_5P-L14.5-W6.0-H9.6_BWSMA-KWE-Z001.wrl "$T/gen/vendored/"
cd "$T" && git init -q && git add -A gen tools sim hardware >/dev/null 2>&1 && git -c user.name=c -c user.email=c@localhost commit -qm 31cad62 >/dev/null
[ "$(git rev-parse --show-toplevel)" = "$(pwd -P)" ] || { log "not its own git root"; exit 1; }
for p in $A/e12/patches/r121_place.patch $A/e12/patches/r121_gen.patch $A/e12/patches/d1_r1428_u303.patch \
         $A/e12/patches/ep_ties_side.patch $A/e13/patches/e13_placement.patch $A/e13/patches/e13_in4_c1476.patch; do
  git apply $p; x=$?; [ $x = 0 ] || { log "apply $(basename $p) failed rc=$x"; exit 1; }
done
log "tree $(git diff --stat | tail -1); symlinks $(find "$T" -type l | wc -l); md5 $(md5sum hardware/placement.json gen/in4_plan_v6.json gen/routes.py gen/routing.py gen/railplan.py | cut -c1-8 | tr '\n' ' ')"
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 2 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
log "start build"
env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$I \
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
python3 $A/e7b/idt/cmp_items.py $A/e12/runs/e13p/DroneChirp-ECP5.kicad_pcb $d/DroneChirp-ECP5.kicad_pcb > $I/cmp_vs_e13p.txt 2>&1
x=$?; log "cmp_items vs e13p rc=$x: $(head -3 $I/cmp_vs_e13p.txt | tr '\n' ' ')"
log "done"
