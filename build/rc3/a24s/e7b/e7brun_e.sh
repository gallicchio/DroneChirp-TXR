#!/bin/bash
# e7brun_e.sh (E7b, agent 23f, 2026-12-18): pcb_check with the v2 patch's own rules and areas (project.write and
# gen/board.rule_areas from e7b_min_connection_v2.patch: prjwrite.py, ra.py) on rp18's plan (--placement) and route,
# the schematic beside each as for run_a.  One kicad-cli at a time through AppRunG's lock, cores 24-27.
E=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7b; L=$E/run_e.log; O=$E/out; M=$HOME/pcbs/DroneChirp-TXR
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 FG_SLICE=24-27 KICAD_APPRUN=$E/AppRunG DRONECHIRP_LAYERS=8
echo "$(date '+%F %H:%M:%S') run_e start, pid $$ pgid $(ps -o pgid= $$ | tr -d ' ')" > $L
until bash $M/build/rc3/cores_ok.sh 4 > $E/cores.txt 2>&1; do timeout 30 tail -f /dev/null; done; echo "cores: $(cat $E/cores.txt)" >> $L
g() { local n=$1; shift; echo "$(date '+%F %H:%M:%S') start $n" >> $L; (cd $E && nice -n 19 taskset -c 24-27 "$@" > $O/$n.txt 2>&1); local _rc=$?; echo "$(date '+%F %H:%M:%S') end $n exit $_rc; guard refusals $(grep -c 'GUARD' $O/$n.txt)" >> $L; }
SPY="env -u PYTHONHOME -u PYTHONPATH python3 $E/guard.py $E"; PC=t/DroneChirp-ECP5/tools/pcb_check.py; B=DroneChirp-ECP5.kicad_pcb
g pc_plan_p2 $SPY $PC --placement --board boards/plan_p2/$B --list connection_width --max 400
g pc_s4_p2   $SPY $PC --board boards/s4_p2/$B --list connection_width --max 400
md5sum $E/boards/*_p2/$B >> $L
echo "$(date '+%F %H:%M:%S') run_e done" >> $L
