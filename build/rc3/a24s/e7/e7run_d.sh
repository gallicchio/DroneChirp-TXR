#!/bin/bash
# e7run_d.sh (E7, agent 23f, 2026-12-18): the identity test and the fork's counts.  Phase 1 (4 cores): the pod's
# neck_gate (a copy) and the fork's route_neck_gate, --all, on two pod boards (s514's 16_fields, from before fix_necks,
# and the R1 release board).  Phase 2 (2 cores): the fork on la12q_v6h and c3s1.
E7=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7; T=$E7/t/DroneChirp-ECP5; L=$E7/run_d.log; O=$E7/out; M=$HOME/pcbs/DroneChirp-TXR
KPY="$HOME/.local/kicad10/AppDir/AppRun python3.11"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export KICAD_APPRUN=$E7/AppRunG
S514=$M/build/rc3/finish/f_a24s_r10s514/16_fields/DroneChirp-TXR.kicad_pcb
R1=$M/build/rc3/a24s/rc11/release/n2s517r1_2026-12-18/hw/DroneChirp-TXR.kicad_pcb
LA=$T/build/trials/la12q_v6h/DroneChirp-ECP5.kicad_pcb; C3=$T/hardware/DroneChirp-ECP5.kicad_pcb
echo "$(date '+%F %H:%M:%S') run_d start, pid $$ pgid $(ps -o pgid= $$ | tr -d ' ')" > $L
gate() { until bash $M/build/rc3/cores_ok.sh $1 > $E7/cores.txt 2>&1; do timeout 30 tail -f /dev/null; done; echo "cores: $(cat $E7/cores.txt)" >> $L; }
g() { local n=$1; shift; echo "$(date '+%F %H:%M:%S') start $n" >> $L; (cd $E7 && nice -n 19 "$@" > $O/$n.txt 2>&1); local _rc=$?; echo "$(date '+%F %H:%M:%S') end $n exit $_rc; guard refusals $(grep -c '^GUARD' $O/$n.txt)" >> $L; }
gate 4
g podgate_s514 $KPY $E7/guard.py $E7 podtools/neck_gate.py $S514 --all &
g forkgate_s514 $KPY $E7/guard.py $E7 t/DroneChirp-ECP5/tools/route_neck_gate.py $S514 --all &
g podgate_r1 $KPY $E7/guard.py $E7 podtools/neck_gate.py $R1 --all &
g forkgate_r1 $KPY $E7/guard.py $E7 t/DroneChirp-ECP5/tools/route_neck_gate.py $R1 --all &
wait
gate 2
g forkgate_la $KPY $E7/guard.py $E7 t/DroneChirp-ECP5/tools/route_neck_gate.py $LA --all &
g forkgate_c3 $KPY $E7/guard.py $E7 t/DroneChirp-ECP5/tools/route_neck_gate.py $C3 --all &
wait
echo "$(date '+%F %H:%M:%S') run_d done" >> $L
