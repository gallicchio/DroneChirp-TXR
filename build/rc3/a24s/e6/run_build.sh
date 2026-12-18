#!/bin/bash
# E6 (pod agent 24, 2026-12-18): one rp18 build in the scratch tree, with the ECP5's step-4 settings
# (HANDOFF_ROUTING 19.9 step 4 = tools/route_campaign8.sh's and route_campaign.sh's environment, plus
# DRONECHIRP_RAILS_PLANNED=1 and gen/in4_plan_v6.json), run directly so that no waiter runs kicad-cli outside AppRunG.
#   run_build.sh NAME planned|route SLICE SEED [VAR=value ...]
# planned: gen/board.py --planned with DRONECHIRP_TRIAL=NONE (the lanes, the rail plan, the planned copper; no router).
# route:   gen/board.py (the full route: first pass, negotiate, repair, tidy, refill), its first pass kept as first.kicad_pcb.
# Writes e6/runs/NAME/{log.txt,...}; nice 19, ionice -c3, pinned to SLICE.
E=$(cd "$(dirname "$0")" && pwd); T=$E/DroneChirp-ECP5
name=$1; mode=$2; slice=$3; seed=$4; shift 4
d=$E/runs/$name; mkdir -p $d
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 2 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
echo "$(date '+%F %T') start $name $mode slice $slice seed $seed pgid $(ps -o pgid= $$) $*" >> $E/logs/progress.txt
arg=""; extra=""
[ "$mode" = planned ] && { arg=--planned; extra="DRONECHIRP_TRIAL=NONE"; }
[ "$mode" = route ] && extra="DRONECHIRP_SNAPSHOT=$d/first.kicad_pcb"
cd $T
t0=$(date +%s)
env OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$E \
    KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG \
    KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad \
    COSTASLINK_IN2_COST=1.6 DRONECHIRP_EXIT_LAYERS=F DRONECHIRP_HW_FROZEN=$T/build/frozen_hw_rp18 \
    DRONECHIRP_PAD_VIAS_ALL=1 DRONECHIRP_POWER_CLASS=1 DRONECHIRP_SMALL_VIAS=sig,bb DRONECHIRP_GND_FINAL=1 \
    DRONECHIRP_PAIR_ROUTER=pairs DRONECHIRP_PLACEMENT=$T/hardware/placement.json DRONECHIRP_PAD_VIAS=1 \
    COSTASLINK_ROUTE_SEED=$seed DRONECHIRP_REPAIR_S=600 DRONECHIRP_OUT=$d DRONECHIRP_STAMPS=$d/stamps \
    DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json $extra "$@" \
    nice -n 19 ionice -c3 taskset -c $slice python3 gen/board.py $arg > $d/log.txt 2>&1 < /dev/null
x=$?
echo "$(date '+%F %T') end $name rc=$x $(( $(date +%s) - t0 )) s" >> $E/logs/progress.txt
exit $x
