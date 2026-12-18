#!/bin/bash
# e7brun_b.sh (E7b, agent 23f, 2026-12-18): kicad-cli DRC (no refill: the saved fills, as pcb_check reads them) on
# la12q_v6h's six cut-down variants around the 0.079 mm GND B.Cu item (abl.py), then on rp18's plan and route with the
# patched rules plus an exit-lines rule (rules/v3_exits.kicad_dru).  One at a time through AppRunG's lock, cores 24-27.
E=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7b; L=$E/run_b.log; O=$E/out; M=$HOME/pcbs/DroneChirp-TXR
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 FG_SLICE=24-27
echo "$(date '+%F %H:%M:%S') run_b start, pid $$ pgid $(ps -o pgid= $$ | tr -d ' ')" > $L
until bash $M/build/rc3/cores_ok.sh 4 > $E/cores.txt 2>&1; do timeout 30 tail -f /dev/null; done; echo "cores: $(cat $E/cores.txt)" >> $L
drc() { local n=$1 b=$2; echo "$(date '+%F %H:%M:%S') start $n" >> $L
  nice -n 19 $E/AppRunG kicad-cli pcb drc --format json --severity-all --units mm -o $O/drc_$n.json $b > $O/drc_$n.txt 2>&1; local _rc=$?
  echo "$(date '+%F %H:%M:%S') end $n exit $_rc" >> $L; }
for v in a0 a1 a2 a3 a4 a5; do drc abl_$v $E/abl/$v/DroneChirp-ECP5.kicad_pcb; done
drc plan_v3 $E/boards/plan_v3/DroneChirp-ECP5.kicad_pcb
drc s4_v3 $E/boards/s4_v3/DroneChirp-ECP5.kicad_pcb
md5sum $E/abl/*/DroneChirp-ECP5.kicad_pcb $E/boards/*/DroneChirp-ECP5.kicad_pcb >> $L
echo "$(date '+%F %H:%M:%S') run_b done" >> $L
