#!/bin/bash
# campaign.sh NAME NETLIST_REV PLACEMENT_TAG "SEEDS" [MAXLOAD [VAR=VALUE ...]] -- (Pod layout agent 11, 2026-12-01; docs/RC3_PLAN.md D9,
# section 5 step 6) one routing campaign: each seed a full build (python3 gen/board.py) in its own frozen tree
# build/rc3/runs/NAME_sSEED (tools/rc3/launch.sh: nice 15, its process group in run.pid), started one at a time while
# the machine's 1-minute load is under MAXLOAD (default 24 of bell's 32 cores).  Then each finished seed's summary line
# goes to build/rc3/NAME.txt: unrouted nets and DRC counts, from the run's own log.
set -u
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); cd "$M"
N=$1; REV=$2; PT=$3; SEEDS=$4; MAXL=${5:-24}
shift $(( $# < 5 ? $# : 5 )); EXTRA=("$@")      # (agent 18) any VAR=VALUE after MAXLOAD goes to every seed's build
for s in $SEEDS; do
  until [ "$(cut -d' ' -f1 /proc/loadavg | cut -d. -f1)" -lt "$MAXL" ]; do sleep 60; done
  rm -rf build/rc3/runs/${N}_s$s
  bash tools/rc3/launch.sh ${N}_s$s HW=build/rc3/frozen_hw_rc3_$REV PLACEMENT=tools/rc3/placement_rc3_$PT.json SEED=$s \
      DRONECHIRP_REV=rc3 "${EXTRA[@]}" -- python3 gen/board.py > /dev/null 2>&1 < /dev/null &
  sleep 90
done
# launch.sh returns once its build is started: wait on each seed's process group (run.pid) instead of the shell's jobs
for s in $SEEDS; do
  P=$(cat build/rc3/runs/${N}_s$s/run.pid 2>/dev/null)
  [ -n "$P" ] && while kill -0 -"$P" 2>/dev/null; do sleep 60; done
done
for s in $SEEDS; do
  L=build/rc3/runs/${N}_s$s/run.log
  echo "seed $s: $(grep -E 'nets with unjoined pieces|Traceback' $L | tail -1 | cut -c1-200) | $(grep -c 'UNROUTED' $L) UNROUTED lines | $(grep -E '^kicad: ' $L | tail -1 | cut -c8-120)"
done > build/rc3/$N.txt
echo "campaign $N done" >> build/rc3/$N.txt
