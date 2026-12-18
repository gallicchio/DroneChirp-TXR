#!/bin/bash
# e7run_f.sh (E7, agent 23f): pcbnew's zone fill on la12q_v6h, hashed (fillhash.py): as saved; refilled with its own
# rules (min_connection 0.0); refilled at min_connection 0.127 with the BGA connection_width rule (the patch's rules).
# One at a time, pinned to cores 24-27.
E7=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7; T=$E7/t/DroneChirp-ECP5; L=$E7/run_f.log; O=$E7/out; M=$HOME/pcbs/DroneChirp-TXR
KPY="$HOME/.local/kicad10/AppDir/AppRun python3.11"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
IN=$T/build/trials/la12q_v6h/DroneChirp-ECP5.kicad_pcb; OUT=$E7/fix/la12q_v6h_fn/DroneChirp-ECP5.kicad_pcb
echo "$(date '+%F %H:%M:%S') run_f start, pid $$ pgid $(ps -o pgid= $$ | tr -d ' ')" > $L
until bash $M/build/rc3/cores_ok.sh 4 > $E7/cores.txt 2>&1; do timeout 30 tail -f /dev/null; done; echo "cores: $(cat $E7/cores.txt)" >> $L
g() { local n=$1; shift; echo "$(date '+%F %H:%M:%S') start $n" >> $L; (cd $E7 && nice -n 19 taskset -c 24-27 "$@" > $O/$n.txt 2>&1); local _rc=$?; echo "$(date '+%F %H:%M:%S') end $n exit $_rc; guard refusals $(grep -c '^GUARD' $O/$n.txt)" >> $L; }
g fill_in_saved $KPY $E7/guard.py $E7 fillhash.py $IN --nofill
g fill_in_0     $KPY $E7/guard.py $E7 fillhash.py $IN
g fill_in_127   $KPY $E7/guard.py $E7 fillhash.py $IN --min 0.127 --dru $E7/rules/la12q_v1.kicad_dru
g fill_out_saved $KPY $E7/guard.py $E7 fillhash.py $OUT --nofill
g fill_out_0    $KPY $E7/guard.py $E7 fillhash.py $OUT
echo "$(date '+%F %H:%M:%S') run_f done" >> $L
