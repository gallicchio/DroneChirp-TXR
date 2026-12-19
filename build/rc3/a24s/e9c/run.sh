#!/bin/bash
# Coordinator's identity build for E9 (2026-12-18): ECP5 db69cb1 + p1 p2b p3 p4 p5 p6 p7 (agent 23's patches_b, md5s in
# patches.md5), gen/board.py --planned with E6's settings (seed 4), then pcb_check --placement with frozen_hw_rp18's
# schematics. Must equal agent 23's all_c (7ca22a74, built on b1251b3) as item sets (cmp_items.py) and give its 8 items.
set -u
I=$(cd "$(dirname "$0")" && pwd); S=$HOME/pcbs/DroneChirp-ECP5; T=$I/allc; d=$I/runs/allc
log() { echo "$(date '+%F %T') $*" >> $I/logs/progress.txt; }
[ -e "$T" ] && { log "tree exists"; exit 1; }
mkdir -p "$T" "$d"
git -C "$S" archive db69cb1 | tar -x -C "$T"
( cd "$S/build" && find . -maxdepth 1 -type f -size -5M -printf '%P\0' ) | ( cd "$S/build" && xargs -0 cp -p --no-dereference -t "$T/build/" )
cp -p "$S"/gen/vendored/MMCX-TH_BWMMCX-KE.wrl "$S"/gen/vendored/QTH-020-01-F-D-DP-A.stp \
      "$S"/gen/vendored/SMA-TH_5P-L14.5-W6.0-H9.6_BWSMA-KWE-Z001.wrl "$T/gen/vendored/"
cd "$T" && git init -q && git add -A gen tools sim hardware >/dev/null 2>&1 && git -c user.name=c -c user.email=c@localhost commit -qm db69cb1 >/dev/null
[ "$(git rev-parse --show-toplevel)" = "$(pwd -P)" ] || { log "not its own git root"; exit 1; }
for p in p1_production_field p2b_fiducial_keepouts p3_r405_bridge p4_orphan_pours p5_gnd_stub_centre p6_via_grow_apart p7_fatten_apart; do
  git apply $I/e9_$p.patch; x=$?; [ $x = 0 ] || { log "apply $p failed rc=$x"; exit 1; }
done
log "tree $(git diff --stat | tail -1); symlinks $(find "$T" -type l | wc -l); md5 $(md5sum gen/board.py gen/routes.py gen/routing.py gen/railplan.py hardware/placement.json | cut -c1-8 | tr '\n' ' ')"
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 2 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
log "start build"
env OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$I \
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
python3 $I/../e7b/idt/cmp_items.py $I/../e9/runs/all_c/DroneChirp-ECP5.kicad_pcb $d/DroneChirp-ECP5.kicad_pcb > $I/cmp_allc_vs_agent.txt 2>&1
x=$?; log "cmp_items vs agent all_c rc=$x: $(head -3 $I/cmp_allc_vs_agent.txt | tr '\n' ' ')"
# gate: pcb_check --placement on a copy beside the run's pro/dru and frozen_hw_rp18's schematics (no symlinks)
G=$I/gate; mkdir -p $G; FZ=$T/build/frozen_hw_rp18
cp -p $d/DroneChirp-ECP5.kicad_pcb $d/DroneChirp-ECP5.kicad_pro $d/DroneChirp-ECP5.kicad_dru $G/
cp -p $FZ/*.kicad_sch $FZ/fp-lib-table $FZ/sym-lib-table $G/ ; cp -rp $FZ/lib $G/lib
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 4 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
log "start gate"
cd $T && env OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 DRONECHIRP_LAYERS=8 \
    KICAD_APPRUN=$I/AppRunG \
    nice -n 19 ionice -c3 env -u PYTHONHOME -u PYTHONPATH python3 $I/guard.py $I tools/pcb_check.py --placement --board $G/DroneChirp-ECP5.kicad_pcb > $I/gate_allc.txt 2>&1 < /dev/null
x=$?; log "end gate rc=$x: $(grep -m1 'placement gate' $I/gate_allc.txt)"
log "done"
