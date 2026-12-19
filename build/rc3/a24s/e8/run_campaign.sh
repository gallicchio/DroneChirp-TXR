#!/bin/bash
# E8 (pod agent 24, 2026-12-18): step 5's campaign, rp18 seeds 4 5 6, in the scratch tree (TREE=0: its own gen/ and
# tools/, no route_tree symlinks), the step-4 settings of HANDOFF_ROUTING 19.9/19.c, stamps on as in E6.
# Everything (seeds, the waiter and its route_gates.sh) runs nice 19, ionice -c3, in the 3-core slice 21-23; kicad-cli
# goes through AppRunG (one at a time, cores_ok 4) pinned to the same slice (FG_SLICE).
E=$(cd "$(dirname "$0")" && pwd); T=$E/DroneChirp-ECP5
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 3 >> $E/logs/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
echo "$(date '+%F %T') launch e8 seeds 4 5 6 (pgid $(ps -o pgid= $$))" >> $E/logs/progress.txt
cd $T
env KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG \
    KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad FG_SLICE=21-23 \
    PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$E \
    HW=$T/build/frozen_hw_rp18 TREE=0 DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json \
    DRONECHIRP_STAMPS_ON=1 \
    nice -n 19 ionice -c3 taskset -c 21-23 tools/route_campaign8.sh e8 hardware/placement.json 4 5 6
x=$?
echo "$(date '+%F %T') route_campaign8 rc=$x; seeds: $(for s in 4 5 6; do echo -n "s$s $(cat build/campaign/e8/s$s/pid) "; done) waiter $(cat build/campaign/e8/wait.pid)" >> $E/logs/progress.txt
