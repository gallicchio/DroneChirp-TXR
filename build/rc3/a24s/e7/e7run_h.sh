#!/bin/bash
# e7run_h.sh (E7, agent 23f): KiCad's DRC at min_connection 0.127 with rules/v2.kicad_dru (the BGA exception for the
# escapes only: "A.Type != 'Zone' && A.intersectsArea('BGA_FANOUT')") on la12q_v6h IN, its fix_necks OUT (fn2) and c3s1.
E7=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7; T=$E7/t/DroneChirp-ECP5; L=$E7/run_h.log; O=$E7/out
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 FG_SLICE=24-27
export KICAD_APPRUN=$E7/AppRunG
LA=$T/build/trials/la12q_v6h/DroneChirp-ECP5.kicad_pcb; C3=$T/hardware/DroneChirp-ECP5.kicad_pcb; F2=$E7/fix/la12q_v6h_fn2/DroneChirp-ECP5.kicad_pcb
echo "$(date '+%F %H:%M:%S') run_h start, pid $$ pgid $(ps -o pgid= $$ | tr -d ' ')" > $L
g() { local n=$1; shift; echo "$(date '+%F %H:%M:%S') start $n" >> $L; (cd $E7 && nice -n 19 "$@" > $O/$n.txt 2>&1); local _rc=$?; echo "$(date '+%F %H:%M:%S') end $n exit $_rc; guard refusals $(grep -c '^GUARD' $O/$n.txt)" >> $L; }
SPY="env -u PYTHONHOME -u PYTHONPATH python3 $E7/guard.py $E7"
g cw_la_in_v2 $SPY drc_cw.py $LA $O/drc_la_in_v2.json --dru $E7/rules/v2.kicad_dru
g cw_la_fn2_v2 $SPY drc_cw.py $F2 $O/drc_la_fn2_v2.json --dru $E7/rules/v2.kicad_dru
g cw_c3_v2 $SPY drc_cw.py $C3 $O/drc_c3_v2.json --dru $E7/rules/v2.kicad_dru
echo "$(date '+%F %H:%M:%S') run_h done" >> $L
