#!/bin/bash
# e7run_c.sh (E7, agent 23f): KiCad's DRC at min_connection 0.127 with the "BGA fanout" rule also holding
# connection_width at 0.1 mm (rules/*_v1.kicad_dru), on la12q_v6h and c3s1; one at a time through AppRunG's lock.
E7=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7; T=$E7/t/DroneChirp-ECP5; L=$E7/run_c.log; O=$E7/out
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export KICAD_APPRUN=$E7/AppRunG
LA=$T/build/trials/la12q_v6h/DroneChirp-ECP5.kicad_pcb; C3=$T/hardware/DroneChirp-ECP5.kicad_pcb
echo "$(date '+%F %H:%M:%S') run_c start, pid $$ pgid $(ps -o pgid= $$ | tr -d ' ')" > $L
g() { local n=$1; shift; echo "$(date '+%F %H:%M:%S') start $n" >> $L; (cd $E7 && nice -n 19 "$@" > $O/$n.txt 2>&1); local _rc=$?; echo "$(date '+%F %H:%M:%S') end $n exit $_rc; guard refusals $(grep -c '^GUARD' $O/$n.txt)" >> $L; }
g cw_la_v1 env -u PYTHONHOME -u PYTHONPATH python3 $E7/guard.py $E7 drc_cw.py $LA $O/drc_la_v1.json --dru $E7/rules/la12q_v1.kicad_dru
g cw_c3_v1 env -u PYTHONHOME -u PYTHONPATH python3 $E7/guard.py $E7 drc_cw.py $C3 $O/drc_c3_v1.json --dru $E7/rules/c3s1_v1.kicad_dru
echo "$(date '+%F %H:%M:%S') run_c done" >> $L
