#!/bin/bash
# The gate step of run.sh again (its first try named tools/pcb_check.py relative to e9c, which guard.py runs from).
I=$(cd "$(dirname "$0")" && pwd); G=$I/gate
echo "$(date '+%F %T') start gate (gate.sh)" >> $I/logs/progress.txt
cd $I && env OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 DRONECHIRP_LAYERS=8 KICAD_APPRUN=$I/AppRunG \
    nice -n 19 ionice -c3 env -u PYTHONHOME -u PYTHONPATH python3 $I/guard.py $I allc/tools/pcb_check.py --placement \
    --board gate/DroneChirp-ECP5.kicad_pcb --list items_not_allowed --max 20 > $I/gate_allc.txt 2>&1 < /dev/null
x=$?; echo "$(date '+%F %T') end gate rc=$x: $(grep -m1 'placement gate' $I/gate_allc.txt); guard refusals $(grep -c GUARD $I/gate_allc.txt)" >> $I/logs/progress.txt
