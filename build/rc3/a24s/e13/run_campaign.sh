#!/bin/bash
# run_campaign.sh [TREE [TAG]] (E13, pod agent 24, 2026-12-18): seed 4 routed on the e13 placement in the e13 plan tree (ECP5 ad833b7 +
# e13_placement.patch; TREE=0: its own gen/ and tools/), E11's settings (e11/run_campaign.sh): HW=frozen_hw_rp18,
# DRONECHIRP_RAILS_PLANNED=1, DRONECHIRP_IN4_PLAN=gen/in4_plan_v6.json, stamps on; route_campaign8's defaults otherwise.
# The seed, the waiter and its route_gates.sh run nice 19, ionice -c3, in the slice SLICE (default 22-23); kicad-cli
# through AppRunG (one at a time on the shared lock, cores_ok 4) pinned to the same slice.
E=$(cd "$(dirname "$0")" && pwd); W=${1:-plan}; G=${2:-e13}; T=$E/$W/DroneChirp-ECP5; S=${SLICE:-22-23}
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 2 >> $E/logs/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
echo "$(date '+%F %T') launch $G seed 4 in $W (pgid $(ps -o pgid= $$ | tr -d ' '), slice $S)" >> $E/logs/progress.txt
cd $T
env KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG \
    KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad FG_SLICE=$S \
    PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$E \
    HW=$T/build/frozen_hw_rp18 TREE=0 DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json \
    DRONECHIRP_STAMPS_ON=1 \
    nice -n 19 ionice -c3 taskset -c $S tools/route_campaign8.sh $G hardware/placement.json 4
x=$?
echo "$(date '+%F %T') route_campaign8 rc=$x; $G s4 $(cat build/campaign/$G/s4/pid) waiter $(cat build/campaign/$G/wait.pid)" >> $E/logs/progress.txt
