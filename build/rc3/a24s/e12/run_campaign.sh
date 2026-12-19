#!/bin/bash
# E12 (agent 23f, 2026-12-18): step 3's check route, seed 4 only, on the R121 plan (r121_place + r121_gen) in the scratch
# tree e12/camp (30143d8, its own git root; TREE=0: its own gen/ and tools/), E8/E11's settings (e11/run_campaign.sh):
# HW=frozen_hw_rp18, DRONECHIRP_RAILS_PLANNED=1, DRONECHIRP_IN4_PLAN=gen/in4_plan_v6.json, stamps on; tidy and SVIA at
# their defaults.  gen/routing.py carries trace_u712.patch, a print-only tracer (E12TRACE lines) for step 4.
# The seed, the waiter and its route_gates.sh run nice 19, ionice -c3, in the 2-core slice 24-25; kicad-cli through
# e12/AppRunG (one at a time on the shared lock, cores_ok 4) pinned to the same slice (FG_SLICE).
E=$(cd "$(dirname "$0")" && pwd); T=$E/camp
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 2 >> $E/logs/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
echo "$(date '+%F %T') launch e12 seed 4 (pgid $(ps -o pgid= $$ | tr -d ' '))" >> $E/progress.txt
cd $T
env KICAD_APPRUN=$E/AppRunG KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad FG_SLICE=24-25 \
    PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$E \
    HW=$T/build/frozen_hw_rp18 TREE=0 DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json \
    DRONECHIRP_STAMPS_ON=1 \
    nice -n 19 ionice -c3 taskset -c 24-25 tools/route_campaign8.sh e12 hardware/placement.json 4
x=$?
echo "$(date '+%F %T') route_campaign8 rc=$x; seed: s4 $(cat build/campaign/e12/s4/pid) waiter $(cat build/campaign/e12/wait.pid)" >> $E/progress.txt
