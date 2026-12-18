#!/bin/bash
# e7brun_d.sh (E7b, agent 23f, 2026-12-18): as e7brun_c.sh, the BGA_EXITS band at 5 mm in place of 4 (addarea.py 5.0), on
# rp18's plan and route, no refill.  One at a time through AppRunG's lock, cores 24-27.
E=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7b; L=$E/run_d.log; O=$E/out; M=$HOME/pcbs/DroneChirp-TXR
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 FG_SLICE=24-27 KICAD_APPRUN=$E/AppRunG DRONECHIRP_LAYERS=8
echo "$(date '+%F %H:%M:%S') run_d start, pid $$ pgid $(ps -o pgid= $$ | tr -d ' ')" > $L
until bash $M/build/rc3/cores_ok.sh 4 > $E/cores.txt 2>&1; do timeout 30 tail -f /dev/null; done; echo "cores: $(cat $E/cores.txt)" >> $L
drc() { local n=$1 b=$2; echo "$(date '+%F %H:%M:%S') start $n" >> $L
  nice -n 19 $E/AppRunG kicad-cli pcb drc --format json --severity-all --units mm -o $O/drc_$n.json $b > $O/drc_$n.txt 2>&1; local _rc=$?
  echo "$(date '+%F %H:%M:%S') end $n exit $_rc" >> $L; }
drc plan_v5 $E/boards/plan_v5/DroneChirp-ECP5.kicad_pcb
drc s4_v5 $E/boards/s4_v5/DroneChirp-ECP5.kicad_pcb
md5sum $E/boards/*_v5/DroneChirp-ECP5.kicad_pcb >> $L
echo "$(date '+%F %H:%M:%S') run_d done" >> $L
