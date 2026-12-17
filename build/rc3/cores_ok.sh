#!/bin/bash
# cores_ok.sh N : exit 0 if N more single-core jobs fit on bell, else 1.
# Owner (2026-12-12 20:35): use more cores, nice everything, keep at least 2 cores free for other tasks.
# Owner (2026-12-15 15:40): DroneChirp has the longest time horizon of the Claude projects on bell: let the others use
# the cores and always keep a few free for them.  So DroneChirp fills only idle capacity: it launches only while
# 6 cores stay free after the launch (cap nproc - 6 = 26 of 32), and leaves 24 GB of memory for others.  Every job
# stays at nice 19, so once others start, running DroneChirp jobs yield the CPU to them.
# Rule: busy = max(1-min load, runnable now) ; allow if busy + N <= nproc - 6,
# and MemAvailable stays above 24 GB after N more routers at 3.7 GB each.
# kicad-cli pcb drc / zone refill is multithreaded (300-450 % each) and ignores OMP_NUM_THREADS: call this with
# N=4 before each one, and run one at a time (coordinator, 2026-12-17, after bell read load 35 of 32).
N=${1:-1}
CORES=$(getconf _NPROCESSORS_ONLN)   # not nproc: it honours OMP_NUM_THREADS (agent 23 lost a queue to it, 2026-12-16)
read L1 _ _ RUN _ < /proc/loadavg
RUNNING=${RUN%%/*}
BUSY=$(python3 -c "import math;print(math.ceil(max($L1,$RUNNING-1)))")
MEM=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)
CAP=$((CORES-6))
NEED_MEM=$(python3 -c "print(int(24+3.7*$N))")
if [ $((BUSY+N)) -le $CAP ] && [ "$MEM" -ge "$NEED_MEM" ]; then
  echo "ok: busy $BUSY + $N <= $CAP of $CORES cores; mem avail ${MEM}G >= ${NEED_MEM}G"; exit 0
else
  echo "no: busy $BUSY + $N vs cap $CAP of $CORES cores; mem avail ${MEM}G (need ${NEED_MEM}G)"; exit 1
fi
