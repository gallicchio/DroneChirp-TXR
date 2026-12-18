#!/bin/bash
# Coordinator's identity check of E7 (2026-12-18): the pod's own tools/rc3/neck_gate.py (main tree) and the fork from a
# fresh ECP5 89b6300 + e7_route_necks_tools.patch, --all, on R1's release board.  Writes confined to coord/ (guard.py).
E7=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7; C=$E7/coord; M=$HOME/pcbs/DroneChirp-TXR
KPY="$HOME/.local/kicad10/AppDir/AppRun python3.11"
export OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 KICAD_APPRUN=$E7/AppRunG
R1=$M/build/rc3/a24s/rc11/release/n2s517r1_2026-12-18/hw/DroneChirp-TXR.kicad_pcb
until bash $M/build/rc3/cores_ok.sh 4 > /dev/null 2>&1; do timeout 30 tail -f /dev/null; done
cd $C && nice -n 19 ionice -c3 $KPY $E7/guard.py $C $M/tools/rc3/neck_gate.py $R1 --all > $C/pod_r1.txt 2>&1; x=$?; echo "pod rc=$x" >> $C/rc.txt
until bash $M/build/rc3/cores_ok.sh 4 > /dev/null 2>&1; do timeout 30 tail -f /dev/null; done
cd $C && nice -n 19 ionice -c3 $KPY $E7/guard.py $C $C/t/tools/route_neck_gate.py $R1 --all > $C/fork_r1.txt 2>&1; x=$?; echo "fork rc=$x" >> $C/rc.txt
echo "done $(date +%H:%M:%S)" >> $C/rc.txt
