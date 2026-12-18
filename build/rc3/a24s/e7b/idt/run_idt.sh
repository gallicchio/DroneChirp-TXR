#!/bin/bash
# Coordinator's identity build for e7b_min_connection_v2 (2026-12-18): gen/board.py --planned, seed 4, E6's settings
# (e6/run_build.sh), in two scratch trees from ECP5 a78c236: ctl (as is) and v2 (the patch).  ctl must reproduce E6's
# e6_plan (995646f7) or match it modulo UUIDs; v2 must differ from ctl only by the BGA_EXITS rule areas.
I=$(cd "$(dirname "$0")" && pwd)
build() { t=$1; d=$I/runs/$t; mkdir -p $d
  until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 2 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
  echo "$(date '+%F %T') start $t" >> $I/logs/progress.txt
  cd $I/$t
  env OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$I \
    KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG \
    KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad \
    COSTASLINK_IN2_COST=1.6 DRONECHIRP_EXIT_LAYERS=F DRONECHIRP_HW_FROZEN=$I/$t/build/frozen_hw_rp18 \
    DRONECHIRP_PAD_VIAS_ALL=1 DRONECHIRP_POWER_CLASS=1 DRONECHIRP_SMALL_VIAS=sig,bb DRONECHIRP_GND_FINAL=1 \
    DRONECHIRP_PAIR_ROUTER=pairs DRONECHIRP_PLACEMENT=$I/$t/hardware/placement.json DRONECHIRP_PAD_VIAS=1 \
    COSTASLINK_ROUTE_SEED=4 DRONECHIRP_REPAIR_S=600 DRONECHIRP_OUT=$d DRONECHIRP_STAMPS=$d/stamps \
    DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$I/$t/gen/in4_plan_v6.json DRONECHIRP_TRIAL=NONE \
    nice -n 19 ionice -c3 python3 gen/board.py --planned > $d/log.txt 2>&1 < /dev/null
  x=$?; echo "$(date '+%F %T') end $t rc=$x $(md5sum < $d/DroneChirp-ECP5.kicad_pcb 2>/dev/null | cut -c1-12)" >> $I/logs/progress.txt; }
build ctl &
build v2 &
wait
echo "done $(date '+%F %T')" >> $I/logs/progress.txt
