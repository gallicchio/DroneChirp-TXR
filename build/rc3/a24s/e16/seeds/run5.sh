#!/bin/bash
# run5.sh (E16 test 5, pod agent 24, 2026-12-19; the coordinator's routed criteria ~18:xx): route_campaign8 seeds 4 5 6 in
# the test 5 tree sde17 (v10 + site D + the C1437.1 via fix + both E17 patches; TREE=0: its own gen/ and tools/) with the
# batch's campaign settings (e15/run_seeds.sh = agent 23's e12/run_campaign.sh = E11's) plus test 5's flags:
# DRONECHIRP_LOCAL_PLAN=cfg/t5_siteD_e17.json, DRONECHIRP_TIMING_CORRIDORS=1, DRONECHIRP_LOCAL_DETOUR=4.0.  Seeds, the
# waiter and its route_gates.sh run nice 19, ionice -c3, in the 3-core slice SLICE; kicad-cli through AppRunG.
E=$(cd "$(dirname "$0")/.." && pwd); T=$E/sde17/DroneChirp-ECP5; S=${SLICE:-22,23,25}; CFG=$E/cfg/t5_siteD_e17.json
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 3 >> $E/logs/cores_ok_t5.txt 2>&1; do timeout 60 tail -f /dev/null; done
echo "$(date '+%F %T') launch e16t5 seeds 4 5 6 in sde17 (pgid $(ps -o pgid= $$ | tr -d ' '), slice $S, cfg $(md5sum < $CFG | cut -c1-8))" >> $E/logs/progress.txt
cd $T
env KICAD_APPRUN=$E/AppRunG KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad FG_SLICE=$S \
    PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$E \
    HW=$T/build/frozen_hw_rp18 TREE=0 DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json \
    DRONECHIRP_STAMPS_ON=1 DRONECHIRP_LOCAL_PLAN=$CFG DRONECHIRP_TIMING_CORRIDORS=1 DRONECHIRP_LOCAL_DETOUR=4.0 \
    nice -n 19 ionice -c3 taskset -c $S tools/route_campaign8.sh e16t5 hardware/placement.json 4 5 6
x=$?
echo "$(date '+%F %T') route_campaign8 rc=$x; seeds: $(for s in 4 5 6; do echo -n "s$s $(cat build/campaign/e16t5/s$s/pid) "; done) waiter $(cat build/campaign/e16t5/wait.pid)" >> $E/logs/progress.txt
