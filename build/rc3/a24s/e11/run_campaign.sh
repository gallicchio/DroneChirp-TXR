#!/bin/bash
# E11 (agent 23f, 2026-12-18): step 5's campaign on ECP5 30143d8 (E9 installed), rp18 seeds 4 5 6, in the scratch tree e11/camp
# (its own git root; TREE=0: its own gen/ and tools/), E8's settings (a24s/e8/run_campaign.sh): HW=frozen_hw_rp18,
# DRONECHIRP_RAILS_PLANNED=1, DRONECHIRP_IN4_PLAN=gen/in4_plan_v6.json, stamps on; tidy and SVIA at their defaults.
# Seeds, the waiter and its route_gates.sh run nice 19, ionice -c3, in the 3-core slice 24-26; kicad-cli through e11/AppRunG
# (one at a time on the shared lock, cores_ok 4) pinned to the same slice (FG_SLICE).
E=$(cd "$(dirname "$0")" && pwd); T=$E/camp
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 3 >> $E/logs/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
echo "$(date '+%F %T') launch e11 seeds 4 5 6 (pgid $(ps -o pgid= $$ | tr -d ' '))" >> $E/logs/progress.txt
cd $T
env KICAD_APPRUN=$E/AppRunG KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad FG_SLICE=24-26 \
    PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$E \
    HW=$T/build/frozen_hw_rp18 TREE=0 DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json \
    DRONECHIRP_STAMPS_ON=1 \
    nice -n 19 ionice -c3 taskset -c 24-26 tools/route_campaign8.sh e11 hardware/placement.json 4 5 6
x=$?
echo "$(date '+%F %T') route_campaign8 rc=$x; seeds: $(for s in 4 5 6; do echo -n "s$s $(cat build/campaign/e11/s$s/pid) "; done) waiter $(cat build/campaign/e11/wait.pid)" >> $E/logs/progress.txt
