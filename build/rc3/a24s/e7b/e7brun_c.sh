#!/bin/bash
# e7brun_c.sh (E7b, agent 23f, 2026-12-18): kicad-cli DRC on rp18's plan and route with a BGA_EXITS rule area (BGA_FANOUT
# grown 4 mm, addarea.py) and the escapes' connection_width rule keyed to it (rules/v4_exits_area.kicad_dru), no refill
# as pcb_check; then la12q_v6h with the GND B.Cu track (79.0, 90.7)-(79.5, 90.2) at 0.4 mm (widen.py) under the release
# rules, refilled (drc_cw.py), against E7's reading of the same board (out/drc_rel_in.json).  One at a time, cores 24-27.
E=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7b; L=$E/run_c.log; O=$E/out; M=$HOME/pcbs/DroneChirp-TXR
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 FG_SLICE=24-27 KICAD_APPRUN=$E/AppRunG DRONECHIRP_LAYERS=8
echo "$(date '+%F %H:%M:%S') run_c start, pid $$ pgid $(ps -o pgid= $$ | tr -d ' ')" > $L
until bash $M/build/rc3/cores_ok.sh 4 > $E/cores.txt 2>&1; do timeout 30 tail -f /dev/null; done; echo "cores: $(cat $E/cores.txt)" >> $L
drc() { local n=$1 b=$2; echo "$(date '+%F %H:%M:%S') start $n" >> $L
  nice -n 19 $E/AppRunG kicad-cli pcb drc --format json --severity-all --units mm -o $O/drc_$n.json $b > $O/drc_$n.txt 2>&1; local _rc=$?
  echo "$(date '+%F %H:%M:%S') end $n exit $_rc" >> $L; }
drc plan_v4 $E/boards/plan_v4/DroneChirp-ECP5.kicad_pcb
drc s4_v4 $E/boards/s4_v4/DroneChirp-ECP5.kicad_pcb
echo "$(date '+%F %H:%M:%S') start cw_la_w" >> $L
(cd $E && nice -n 19 taskset -c 24-27 env -u PYTHONHOME -u PYTHONPATH python3 $E/guard.py $E drc_cw.py boards/la12q_w/DroneChirp-ECP5.kicad_pcb $O/drc_la_w.json > $O/cw_la_w.txt 2>&1); _rc=$?
echo "$(date '+%F %H:%M:%S') end cw_la_w exit $_rc" >> $L
md5sum $E/boards/*_v4/DroneChirp-ECP5.kicad_pcb $E/boards/la12q_w/DroneChirp-ECP5.kicad_pcb >> $L
echo "$(date '+%F %H:%M:%S') run_c done" >> $L
