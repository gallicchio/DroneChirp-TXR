#!/bin/bash
# E12 (agent 23f, 2026-12-18; the coordinator's ruling (d)): the decisive 3-seed campaign, seeds 4 5 6, on the combined
# batch in the scratch tree e12/camp (30143d8, its own git root; TREE=0: its own gen/ and tools/): r121_place + r121_gen
# (committed there) + d1_r1428_u303 + agent 24's E13 placement patch (to be applied before launch), E8/E11's settings
# (e11/run_campaign.sh): HW=frozen_hw_rp18, DRONECHIRP_RAILS_PLANNED=1, DRONECHIRP_IN4_PLAN=gen/in4_plan_v6.json, stamps
# on; tidy and SVIA at their defaults.  gen/routing.py carries trace_u712.patch, a print-only tracer (E12TRACE lines).
# The seeds, the waiter and its route_gates.sh run nice 19, ionice -c3, in the 3-core slice 24,26,27 (25 is held by e15 p15a, 2026-12-19); kicad-cli through
# e12/AppRunG (one at a time on the shared lock) pinned to the same slice (FG_SLICE).  HELD until the coordinator says go.
E=$(cd "$(dirname "$0")" && pwd); T=$E/camp
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 3 >> $E/logs/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
echo "$(date '+%F %T') launch e12 seeds 4 5 6 (pgid $(ps -o pgid= $$ | tr -d ' '))" >> $E/progress.txt
cd $T
env KICAD_APPRUN=$E/AppRunG KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad FG_SLICE=24,26,27 \
    PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$E \
    HW=$T/build/frozen_hw_rp18 TREE=0 DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json \
    DRONECHIRP_STAMPS_ON=1 \
    nice -n 19 ionice -c3 taskset -c 24,26,27 tools/route_campaign8.sh e12 hardware/placement.json 4 5 6
x=$?
echo "$(date '+%F %T') route_campaign8 rc=$x; seeds: $(for s in 4 5 6; do echo -n "s$s $(cat build/campaign/e12/s$s/pid) "; done) waiter $(cat build/campaign/e12/wait.pid)" >> $E/progress.txt
