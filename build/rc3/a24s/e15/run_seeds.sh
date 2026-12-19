#!/bin/bash
# run_seeds.sh (E15 seed check, pod agent 24, 2026-12-19; the coordinator's ruling 10:1x): route_campaign8 on seeds 4 5 6
# in e15/bt (30143d8 + the batch's patches + e15_keepout_b; TREE=0: its own gen/ and tools/), with agent 23's batch
# campaign settings (e12/run_campaign.sh = E11's): HW=frozen_hw_rp18, DRONECHIRP_RAILS_PLANNED=1,
# DRONECHIRP_IN4_PLAN=gen/in4_plan_v6.json, stamps on; route_campaign8's defaults otherwise.  The seeds, the waiter and
# its route_gates.sh run nice 19, ionice -c3, in the 3-core slice SLICE (default 21,22,23; agent 23 holds 24,26,27);
# kicad-cli through AppRunG (one at a time on the shared lock) pinned to the same slice.
E=$(cd "$(dirname "$0")" && pwd); T=$E/bt/DroneChirp-ECP5; S=${SLICE:-21,22,23}
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 3 >> $E/logs/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
echo "$(date '+%F %T') launch e15 seeds 4 5 6 in bt (pgid $(ps -o pgid= $$ | tr -d ' '), slice $S)" >> $E/logs/progress.txt
cd $T
env KICAD_APPRUN=$E/AppRunG KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad FG_SLICE=$S \
    PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$E \
    HW=$T/build/frozen_hw_rp18 TREE=0 DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json \
    DRONECHIRP_STAMPS_ON=1 \
    nice -n 19 ionice -c3 taskset -c $S tools/route_campaign8.sh e15 hardware/placement.json 4 5 6
x=$?
echo "$(date '+%F %T') route_campaign8 rc=$x; seeds: $(for s in 4 5 6; do echo -n "s$s $(cat build/campaign/e15/s$s/pid) "; done) waiter $(cat build/campaign/e15/wait.pid)" >> $E/logs/progress.txt
