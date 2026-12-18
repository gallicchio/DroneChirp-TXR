#!/bin/bash
# e7run_b.sh (E7, agent 23f, 2026-12-18): KiCad's DRC at min_connection 0.127 (drc_cw.py, kicad-cli through AppRunG's
# lock, one at a time) on la12q_v6h as it is and on hardware's c3s1.
E7=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7; T=$E7/t/DroneChirp-ECP5; L=$E7/run_b.log; O=$E7/out
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export KICAD_APPRUN=$E7/AppRunG   # a copy of rc11/fr5m/fingen/guard/AppRunG (same lock), inside the guard
LA=$T/build/trials/la12q_v6h/DroneChirp-ECP5.kicad_pcb; C3=$T/hardware/DroneChirp-ECP5.kicad_pcb
echo "$(date '+%F %H:%M:%S') run_b start, pid $$ pgid $(ps -o pgid= $$ | tr -d ' ')" > $L
g() { local n=$1; shift; echo "$(date '+%F %H:%M:%S') start $n" >> $L; (cd $E7 && nice -n 19 "$@" > $O/$n.txt 2>&1); local _rc=$?; echo "$(date '+%F %H:%M:%S') end $n exit $_rc; guard refusals $(grep -c '^GUARD' $O/$n.txt)" >> $L; }
g cw_la_in env -u PYTHONHOME -u PYTHONPATH python3 $E7/guard.py $E7 drc_cw.py $LA $O/drc_la_in.json
g cw_c3 env -u PYTHONHOME -u PYTHONPATH python3 $E7/guard.py $E7 drc_cw.py $C3 $O/drc_c3.json
echo "$(date '+%F %H:%M:%S') run_b done" >> $L
