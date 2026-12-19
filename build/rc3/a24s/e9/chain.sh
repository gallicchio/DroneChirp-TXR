#!/bin/bash
# chain.sh CORE AFTER_PGID NAME=PATCH[,PATCH...] ... (E9, agent 23f, 2026-12-18): when my process group AFTER_PGID has
# ended (0: now), run_var.sh each NAME on CORE in turn.  Polls the group with kill -0 once a minute; signals nothing.
E=$(cd "$(dirname "$0")" && pwd); core=$1; after=$2; shift 2
if [ "$after" != 0 ]; then while kill -0 -- -"$after" 2>/dev/null; do timeout 60 tail -f /dev/null; done; fi
for job in "$@"; do
    n=${job%%=*}; ps_=${job#*=}
    $E/run_var.sh $n $core $(echo "$ps_" | tr ',' ' ')
done
