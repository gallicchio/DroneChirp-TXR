#!/bin/bash
# run_trace.sh (E9, agent 23f, 2026-12-18): one gen/board.py --planned build in e9/t0 (a78c236 + a tracer in
# gen/routing.py's track/via/zone that logs the gen/ call stack of any copper at the E9 targets), seed 4, E6's
# settings (e6/run_build.sh planned).  One core (taskset 27), nice 19; kicad-cli through AppRunG (FG_SLICE 24-27).
E=$(cd "$(dirname "$0")" && pwd); T=$E/t0; d=$E/runs/trace; mkdir -p $d
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 1 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
echo "$(date '+%F %T') start trace pgid $(ps -o pgid= $$ | tr -d ' ')" >> $E/progress.txt
# targets, board mm (page - (30, 97)): +5V tracks, GND vias in fiducial keepouts, VBUS_S via, the GND sliver track,
# +2V5_SMP vias, +3V3 x3, VIN_CD, +2V5_CML, +3V3_RF, GND B.Cu, WDT_EN, the isolated +3V3_RF In4 zone
TG="32.2,-32.2;33.0,-31.4;33.8,-30.6;53.1,-25.9;34.8,-34.7;32.825,-33.3175;49.3,-6.0;49.0,-6.3;49.5,-6.8"
TG="$TG;33.96,85.16;34.384,85.584;21.34,6.35;22.70,6.30;22.10,6.35;26.4,-5.5;18.6,-11.2;18.2,-11.6;19.2,-11.2;19.2,-11.7"
TG="$TG;23.083,-51.775;22.0,-52.4;22.7,-51.6;22.7,-51.3;24.3,61.15;12.2,59.5;11.9,60.2;39.5,66.45;40.5,66.45"
TG="$TG;24.113,-8.675;23.3,-9.8;45.4,58.2"
cd $T
t0=$(date +%s)
env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$E \
    KICAD_APPRUN=$E/AppRunG FG_SLICE=24-27 KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad \
    COSTASLINK_IN2_COST=1.6 DRONECHIRP_EXIT_LAYERS=F DRONECHIRP_HW_FROZEN=$T/build/frozen_hw_rp18 \
    DRONECHIRP_PAD_VIAS_ALL=1 DRONECHIRP_POWER_CLASS=1 DRONECHIRP_SMALL_VIAS=sig,bb DRONECHIRP_GND_FINAL=1 \
    DRONECHIRP_PAIR_ROUTER=pairs DRONECHIRP_PLACEMENT=$T/hardware/placement.json DRONECHIRP_PAD_VIAS=1 \
    COSTASLINK_ROUTE_SEED=4 DRONECHIRP_REPAIR_S=600 DRONECHIRP_OUT=$d DRONECHIRP_STAMPS=$d/stamps \
    DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json DRONECHIRP_TRIAL=NONE \
    DRONECHIRP_E9_TARGETS="$TG" DRONECHIRP_E9_TRACE=$d/trace.txt \
    nice -n 19 ionice -c3 taskset -c 27 python3 gen/board.py --planned > $d/log.txt 2>&1 < /dev/null
x=$?
echo "$(date '+%F %T') end trace rc=$x $(( $(date +%s) - t0 )) s $(md5sum < $d/DroneChirp-ECP5.kicad_pcb 2>/dev/null | cut -c1-12)" >> $E/progress.txt
