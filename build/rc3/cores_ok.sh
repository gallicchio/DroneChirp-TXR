#!/bin/bash
# cores_ok.sh N : exit 0 if N more single-core jobs fit on bell, else 1.
# Owner (2026-12-12 20:35): use more cores, nice everything, keep at least 2 cores free for other tasks.
# Rule: busy = max(1-min load, runnable now) ; allow if busy + N <= nproc - 3 (2 reserved + 1 for the desktop),
# and MemAvailable stays above 16 GB after N more routers at 3.7 GB each.
N=${1:-1}
CORES=$(nproc)
read L1 _ _ RUN _ < /proc/loadavg
RUNNING=${RUN%%/*}
BUSY=$(python3 -c "import math;print(math.ceil(max($L1,$RUNNING-1)))")
MEM=$(awk '/MemAvailable/{print int($2/1048576)}' /proc/meminfo)
CAP=$((CORES-3))
NEED_MEM=$(python3 -c "print(int(16+3.7*$N))")
if [ $((BUSY+N)) -le $CAP ] && [ "$MEM" -ge "$NEED_MEM" ]; then
  echo "ok: busy $BUSY + $N <= $CAP of $CORES cores; mem avail ${MEM}G >= ${NEED_MEM}G"; exit 0
else
  echo "no: busy $BUSY + $N vs cap $CAP of $CORES cores; mem avail ${MEM}G (need ${NEED_MEM}G)"; exit 1
fi
