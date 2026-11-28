#!/bin/bash
# autogate.sh NAME: wait for build/podfix/runs/NAME's rework to end, then gate its board into build/podfix/gates/gate_NAME.txt
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); PFX=$M/build/podfix; N=$1; W=$PFX/runs/$N
until grep -q 'footprints placed ->\|Traceback\|pair server stopped' $W/route.log; do sleep 30; done
{ grep "nets with unjoined\|antipad\|shrunk\|stitch:" $W/route.log | cut -c1-250; bash $M/tools/podfix/gates.sh $W/hardware/DroneChirp-TXR.kicad_pcb $N; } > $PFX/gates/gate_$N.txt 2>&1
echo "$N gated"
