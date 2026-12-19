#!/bin/bash
# Coordinator's dogleg fix test (2026-12-19; agent 23's e12/DOGLEG_NOTE.md 8af72bae): ECP5 31cad62 + the E12+E13 batch's six
# patches + patches/dogleg_net.patch (hooks 2/3's switch tracks "+3V3" -> "+3V3_RF" in placement.json; routes._leg_ties_hook
# refuses a switch track whose end is a pad centre on another net).  Stage 1: --planned, E6 seed 4, then (a) cmp_items vs
# e13p, (b) the placement gate (e12/pc.sh dg) with gatemove.py vs e13p, (c) netpieces vs e13p.  Stage 2 (route.sh) after.
set -u
I=$(cd "$(dirname "$0")" && pwd); S=$HOME/pcbs/DroneChirp-ECP5; T=$I/tree; d=$I/runs/plan; A=$I/..; E=$A/e12
log() { echo "$(date '+%F %T') $*" >> $I/logs/progress.txt; }
[ -e "$T" ] && { log "tree exists"; exit 1; }
mkdir -p "$T" "$d"
git -C "$S" archive 31cad62 | tar -x -C "$T"
( cd "$S/build" && find . -maxdepth 1 -type f -size -5M -printf '%P\0' ) | ( cd "$S/build" && xargs -0 cp -p --no-dereference -t "$T/build/" )
cp -p "$S"/gen/vendored/MMCX-TH_BWMMCX-KE.wrl "$S"/gen/vendored/QTH-020-01-F-D-DP-A.stp \
      "$S"/gen/vendored/SMA-TH_5P-L14.5-W6.0-H9.6_BWSMA-KWE-Z001.wrl "$T/gen/vendored/"
cd "$T" && git init -q && git add -A gen tools sim hardware >/dev/null 2>&1 && git -c user.name=c -c user.email=c@localhost commit -qm 31cad62 >/dev/null
[ "$(git rev-parse --show-toplevel)" = "$(pwd -P)" ] || { log "not its own git root"; exit 1; }
for p in $E/patches/r121_place.patch $E/patches/r121_gen.patch $E/patches/d1_r1428_u303.patch \
         $E/patches/ep_ties_side.patch $A/e13/patches/e13_placement.patch $A/e13/patches/e13_in4_c1476.patch $I/patches/dogleg_net.patch; do
  git apply $p; x=$?; [ $x = 0 ] || { log "apply $(basename $p) failed rc=$x"; exit 1; }
done
log "tree $(git diff --stat | tail -1); md5 $(md5sum hardware/placement.json gen/in4_plan_v6.json gen/routes.py gen/routing.py | cut -c1-8 | tr '\n' ' ')"
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 2 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
log "start plan"
env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$I \
    KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG \
    KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad \
    COSTASLINK_IN2_COST=1.6 DRONECHIRP_EXIT_LAYERS=F DRONECHIRP_HW_FROZEN=$T/build/frozen_hw_rp18 \
    DRONECHIRP_PAD_VIAS_ALL=1 DRONECHIRP_POWER_CLASS=1 DRONECHIRP_SMALL_VIAS=sig,bb DRONECHIRP_GND_FINAL=1 \
    DRONECHIRP_PAIR_ROUTER=pairs DRONECHIRP_PLACEMENT=$T/hardware/placement.json DRONECHIRP_PAD_VIAS=1 \
    COSTASLINK_ROUTE_SEED=4 DRONECHIRP_REPAIR_S=600 DRONECHIRP_OUT=$d DRONECHIRP_STAMPS=$d/stamps \
    DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json DRONECHIRP_TRIAL=NONE \
    nice -n 19 ionice -c3 python3 gen/board.py --planned > $d/log.txt 2>&1 < /dev/null
x=$?; log "end plan rc=$x $(md5sum < $d/DroneChirp-ECP5.kicad_pcb 2>/dev/null | cut -c1-12); $(grep -m1 'tap hook' $d/log.txt)"
[ $x = 0 ] || exit 1
B=$d/DroneChirp-ECP5.kicad_pcb
python3 $A/e7b/idt/cmp_items.py $E/runs/e13p/DroneChirp-ECP5.kicad_pcb $B > $I/cmp_vs_e13p.txt 2>&1; log "(a) cmp_items vs e13p rc=$?: $(head -2 $I/cmp_vs_e13p.txt | tr '\n' ' ' | cut -c1-200)"
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 4 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
bash $E/pc.sh dg $B > /dev/null 2>&1; cp -p $E/out/pc_dg.txt $I/pc_dg.txt; cp -p $E/boards/dg/drc.json $I/drc_dg.json
( cd $E && env -u PYTHONHOME -u PYTHONPATH python3 gatemove.py boards/e13p/drc.json $I/drc_dg.json ) > $I/gate_vs_e13p.txt 2>&1; log "(b) gatemove vs e13p rc=$?: $(tail -1 $I/gate_vs_e13p.txt)"
K="nice -n 19 env PYTHONDONTWRITEBYTECODE=1 $HOME/.local/kicad10/AppDir/AppRun python3.11"
( cd $E && $K netpieces_all.py $B $I/np_dg.json > $I/np_dg.log 2>&1 && env -u PYTHONHOME -u PYTHONPATH python3 npdiff.py out/np_e13p.json $I/np_dg.json ) > $I/np_vs_e13p.txt 2>&1; log "(c) npdiff vs e13p rc=$?: $(tail -2 $I/np_vs_e13p.txt | tr '\n' ' ' | cut -c1-200)"
log "stage 1 done"
