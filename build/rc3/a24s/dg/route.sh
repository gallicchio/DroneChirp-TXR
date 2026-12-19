#!/bin/bash
# Stage 2 of the coordinator's dogleg test (2026-12-19): one route_campaign8 seed (4) on dg/tree (31cad62 + batch + dogleg_net),
# E11's settings as e12/run_campaign.sh (HW frozen_hw_rp18, TREE=0, RAILS_PLANNED=1, the tree's in4 plan, stamps on), one
# core, nice 19, ionice -c3; kicad-cli through dg/AppRunG.  A working test: do U712.6 / C737.1 and U812.6 / C837.1 stay
# joined on the routed board (batch s4 lost both)?  check.sh reads the final board after.
I=$(cd "$(dirname "$0")" && pwd); T=$I/tree; C=${1:?core}
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 1 >> $I/logs/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
echo "$(date '+%F %T') launch dg seed 4 core $C (pgid $(ps -o pgid= $$ | tr -d ' '))" >> $I/logs/progress.txt
cd $T
env KICAD_APPRUN=$I/AppRunG KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad FG_SLICE=$C \
    PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$I \
    HW=$T/build/frozen_hw_rp18 TREE=0 DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json \
    DRONECHIRP_STAMPS_ON=1 \
    nice -n 19 ionice -c3 taskset -c $C tools/route_campaign8.sh dg hardware/placement.json 4
x=$?
echo "$(date '+%F %T') route_campaign8 rc=$x; s4 pid $(cat build/campaign/dg/s4/pid 2>/dev/null) waiter $(cat build/campaign/dg/wait.pid 2>/dev/null)" >> $I/logs/progress.txt
