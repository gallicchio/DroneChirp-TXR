#!/bin/bash
# e7brun_a.sh (E7b, agent 23f, 2026-12-18): the held min_connection patch measured on rp18's planned board (e6_plan,
# 995646f7) and its first route (e6_base_s4, 0c7fe457).  Everything pinned to cores 24-27 (FG_SLICE for AppRunG's
# kicad-cli, taskset for KiCad's Python), so at most 4 cores whatever runs at once; kicad-cli and pcbnew DRC one at
# a time through the a24s lock; cores_ok.sh 4 first.
#  chain 1 (serial, the lock): pcb_check --placement on plan_own / plan_pat, pcb_check on s4_own / s4_pat (each
#    board's own rules, then project.write's with the patch); then KiCad's own marker for la12q_v6h's 0.079 GND B.Cu
#    spot (marker.py, the release rules) and every connection_width marker on plan_pat.
#  chain 2 (beside it): route_neck_gate --all on both boards.
E=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7b; L=$E/run_a.log; O=$E/out; M=$HOME/pcbs/DroneChirp-TXR
KPY="$HOME/.local/kicad10/AppDir/AppRun python3.11"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 FG_SLICE=24-27 DRONECHIRP_LAYERS=8
export KICAD_APPRUN=$E/AppRunG
B=DroneChirp-ECP5.kicad_pcb; GATE=t/DroneChirp-ECP5/tools/route_neck_gate.py; PC=t/DroneChirp-ECP5/tools/pcb_check.py
echo "$(date '+%F %H:%M:%S') run_a start, pid $$ pgid $(ps -o pgid= $$ | tr -d ' ')" > $L
until bash $M/build/rc3/cores_ok.sh 4 > $E/cores.txt 2>&1; do timeout 30 tail -f /dev/null; done; echo "cores: $(cat $E/cores.txt)" >> $L
g() { local n=$1; shift; echo "$(date '+%F %H:%M:%S') start $n" >> $L; (cd $E && nice -n 19 taskset -c 24-27 "$@" > $O/$n.txt 2>&1); local _rc=$?; echo "$(date '+%F %H:%M:%S') end $n exit $_rc; guard refusals $(grep -c 'GUARD' $O/$n.txt)" >> $L; }
SPY="env -u PYTHONHOME -u PYTHONPATH python3 $E/guard.py $E"
(
g pc_plan_own $SPY $PC --placement --board boards/plan_own/$B --list connection_width --max 400
g pc_plan_pat $SPY $PC --placement --board boards/plan_pat/$B --list connection_width --max 400
g pc_s4_own   $SPY $PC --board boards/s4_own/$B --list connection_width --max 400
g pc_s4_pat   $SPY $PC --board boards/s4_pat/$B --list connection_width --max 400
g mk_la $E/run_marker.sh boards/la12q/$B $O/mk_la.json --at 79.1 90.8 1.5
g mk_plan $E/run_marker.sh boards/plan_pat/$B $O/mk_plan.json --nofill
) &
(
g ng_plan $KPY $E/guard.py $E $GATE boards/plan_own/$B --all
g ng_s4   $KPY $E/guard.py $E $GATE boards/s4_own/$B --all
) &
wait
md5sum boards/*/$B >> $L
echo "$(date '+%F %H:%M:%S') run_a done" >> $L
