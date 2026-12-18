#!/bin/bash
# e7run_a.sh (E7, agent 23f, 2026-12-18): the base readings, under guard.py, 3 cores: the pod's neck_gate (a copy, --all)
# on la12q_v6h and on hardware's c3s1, and pair_skew on la12q_v6h.
E7=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7; T=$E7/t/DroneChirp-ECP5; L=$E7/run_a.log; O=$E7/out
KPY="$HOME/.local/kicad10/AppDir/AppRun python3.11"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg
export KICAD_APPRUN=$E7/AppRunG   # a copy of rc11/fr5m/fingen/guard/AppRunG (same lock), inside the guard
LA=$T/build/trials/la12q_v6h/DroneChirp-ECP5.kicad_pcb; C3=$T/hardware/DroneChirp-ECP5.kicad_pcb
echo "$(date '+%F %H:%M:%S') run_a start, pid $$ pgid $(ps -o pgid= $$ | tr -d ' ')" > $L
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 3 > $E7/cores.txt 2>&1; do timeout 30 tail -f /dev/null; done
echo "cores: $(cat $E7/cores.txt)" >> $L
g() { local n=$1; shift; echo "$(date '+%F %H:%M:%S') start $n" >> $L; (cd $E7 && nice -n 19 "$@" > $O/$n.txt 2>&1); local _rc=$?; echo "$(date '+%F %H:%M:%S') end $n exit $_rc; guard refusals $(grep -c '^GUARD' $O/$n.txt)" >> $L; }
g podgate_la $KPY $E7/guard.py $E7 podtools/neck_gate.py $LA --all &
g podgate_c3 $KPY $E7/guard.py $E7 podtools/neck_gate.py $C3 --all &
(cd $T && g ps_la env -u PYTHONHOME -u PYTHONPATH python3 $E7/guard.py $E7 t/DroneChirp-ECP5/sim/pair_skew.py --name DroneChirp-ECP5 --board $LA --out $O/ps_la.json --gate) &
wait
echo "$(date '+%F %H:%M:%S') run_a done" >> $L
