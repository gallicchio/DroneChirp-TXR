#!/bin/bash
# rework.sh NAME SRC SEED "NET,NET,..." [PLACEMENT_TAG] [VAR=VALUE ...] -- (Pod layout agent 12, 2026-12-02; RC3_PLAN D9,
# section 5 step 7) one closure step on a routed RC3 board: `gen/board.py --rework SRC --rip NETS` in a frozen tree
# (tools/rc3/launch.sh, build/rc3/runs/NAME): today's plan (gen/), SRC's router copper put back but for the nets named
# and whatever meets the plan, then the router for what is left, then the full refill (tune, stitch, silk, fill, tidy).
# The settings are RC2's recipe's (docs/LAYOUT.md): only the named nets re-routed (DRONECHIRP_REWORK_ONLY=1), four
# times the signals' search budget, a 2400 s repair and one more wide repair pass.  SRC needs its .kicad_pro and
# .kicad_dru beside it (a run tree's hardware/ board has them).  At most 15 nets a step (D9).  The command, the
# environment and every input's md5 are in the tree (run.sh, INPUTS.txt, code_md5.txt): the recipe row.
set -eu
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)
N=$1; SRC=$(readlink -f "$2"); SEED=$3; NETS=$4; PT=${5:-9e}
shift 4; [ $# -gt 0 ] && shift
n=$(echo "$NETS" | tr ',' '\n' | grep -c .)
[ "$n" -le 15 ] || { echo "rework.sh: $n nets: at most 15 a step (RC3_PLAN D9)"; exit 2; }
for ext in kicad_pro kicad_dru; do [ -f "${SRC%.kicad_pcb}.$ext" ] || { echo "rework.sh: no ${SRC%.kicad_pcb}.$ext beside SRC"; exit 2; }; done
# (Pod layout agent 20, 2026-12-09) a rework lays rc3_slow.json's "early" and "local" rows but not the plan-point or
# "rails" ones: a ripped net with such a row would lose it and be routed from scratch.  Each one is named in
# DRONECHIRP_REWORK_ROWS (its rows relaid as new copper before SRC's), unless the caller gives DRONECHIRP_REWORK_ROWS.
case " $* " in *" DRONECHIRP_REWORK_ROWS="*) ;; *)
  ROWS=$(python3 -c "
import json, sys
d = json.load(open('$M/gen/rc3_slow.json'))['nets']
print(','.join(n for n in sys.argv[1].split(',') if n in d and (d[n].get('stage') or 'plan') not in ('early', 'local')))" "$NETS")
  [ -n "$ROWS" ] && { echo "rework.sh: ripped planned nets, their rows relaid: DRONECHIRP_REWORK_ROWS=$ROWS"; set -- "$@" DRONECHIRP_REWORK_ROWS=$ROWS; };;
esac
bash $M/tools/rc3/launch.sh $N HW=$M/build/rc3/frozen_hw_rc3_${RC3_NL:-9m} PLACEMENT=$M/tools/rc3/placement_rc3_$PT.json SEED=$SEED \
    DRONECHIRP_REV=rc3 DRONECHIRP_REWORK_ONLY=1 DRONECHIRP_SIG_POP=4 DRONECHIRP_REPAIR_S=2400 DRONECHIRP_REPAIR_MORE=1 \
    DRONECHIRP_REWORK_SNAPSHOT=$M/build/rc3/runs/$N/imported.kicad_pcb "$@" \
    -- python3 gen/board.py --rework "$SRC" --rip "$NETS"
echo "$N: SRC $(md5sum < $SRC | cut -c1-12) $SRC; rip $NETS" >> $M/build/rc3/runs/$N/INPUTS.txt
