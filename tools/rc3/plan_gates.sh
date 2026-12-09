#!/bin/bash
# plan_gates.sh TAG PLACEMENT -- (Pod layout agent 16, 2026-12-08) the planned-board gates on a plan test run
# build/rc3/runs/TAG (a build stopped by DRONECHIRP_STOP_AFTER_RAILS=.../rails.kicad_pcb): the board filled with the
# run's own rules (tools/rc3/fill_planned.sh -> build/rc3/planned/TAG), then tools/rc3/gates_planned.sh (DC with the
# fault check, PDN, jitter, the ground cavities, checks.py, JLC's rules, DRC), the pass devices' junction gate
# (tools/podfix/heater_tj.sh) and the thermal gate (tools/podfix/thermal_gate.sh), each into build/rc3/gates/*_TAG*.
# Niced; as agent 15's pb1_gates.sh / pb2_gates.sh did by hand.
set -u
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); cd "$M"
T=$1; P=$2
R=build/rc3/runs/$T; D=build/rc3/planned/$T; G=build/rc3/gates
[ -f $R/rails.kicad_pcb ] || { echo "plan_gates: no $R/rails.kicad_pcb"; exit 1; }
nice -n 15 bash tools/rc3/fill_planned.sh $R $R/rails.kicad_pcb $D
B=$D/DroneChirp-TXR.kicad_pcb
nice -n 15 bash tools/rc3/gates_planned.sh $B $T > $G/planned_$T.txt 2>&1
DRONECHIRP_REV=rc3 nice -n 15 bash tools/podfix/heater_tj.sh $B $G/tj_$T "" $P > $G/tj_$T.txt 2>&1
DRONECHIRP_REV=rc3 nice -n 15 bash tools/podfix/thermal_gate.sh $B $G/therm_$T "" $P > $G/therm_$T.txt 2>&1
echo "plan_gates $T done"
