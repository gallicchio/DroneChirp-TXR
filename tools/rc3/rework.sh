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
# (agent 20) MAX_NETS=N: a step the coordinator allowed more nets (22:55: the soft-row step, 24 at most)
[ "$n" -le "${MAX_NETS:-15}" ] || { echo "rework.sh: $n nets: at most ${MAX_NETS:-15} a step (RC3_PLAN D9)"; exit 2; }
for ext in kicad_pro kicad_dru; do [ -f "${SRC%.kicad_pcb}.$ext" ] || { echo "rework.sh: no ${SRC%.kicad_pcb}.$ext beside SRC"; exit 2; }; done
# (Pod layout agent 20, 2026-12-09) a rework lays rc3_slow.json's "early" and "local" rows but not the plan-point or
# "rails" ones: their nets' copper came back from SRC as router copper, so a ripped one lost its row and was routed from
# scratch, and the repair and the return-via step could rip an imported one (z1 ripped SNS_SCL's 160 planned items for
# a ground via).  So every plan-point and rails-stage net is named in DRONECHIRP_REWORK_ROWS: its rows are laid as
# planned (hard) copper and SRC's identical items matched to them (the coordinator, 18:50: on for every closure step).
# Default ROWS_ALL=0: only the ripped ones are relaid; the other planned nets stay SRC's copper, which the repair may
# rip as a wall (z1's repair freed INJ0_N by ripping S_RX_SEL's; a20_z4 with every row hard had 14 in pieces after
# its first pass against z1's 10).  ROWS_ALL=1: every plan-point and rails-stage net's rows.  ROWS_SOFT=NET,...: those
# ripped planned nets' rows left out, the nets routed afresh with the rest (the coordinator, 22:45: the rows a
# negotiation put there, not the electrical ones).  A call that gives DRONECHIRP_REWORK_ROWS itself keeps its own.
# (the coordinator, 2026-12-11, from agent 23) the planned nets are read from the run's own plan: GEN=DIR's rc3_slow.json
# when a GEN= is given (a line's gen copy: 9f's g10.1c/d differ from gen/), else gen/'s.  Before, gen/'s always.
PLANF=$M/gen/rc3_slow.json
for x in "$@"; do case $x in GEN=*)          # a relative GEN is tried as given, then from the repo root; none is an error
  g=${x#GEN=}; if [ -f "$g/rc3_slow.json" ]; then PLANF=$(readlink -f "$g/rc3_slow.json")
  elif [ -f "$M/$g/rc3_slow.json" ]; then PLANF=$M/$g/rc3_slow.json
  else echo "rework.sh: $x has no rc3_slow.json (as given or under $M): not falling back to gen/'s plan"; exit 2; fi;; esac; done
case " $* " in *" DRONECHIRP_REWORK_ROWS="*) ;; *)
  ROWS=$(python3 -c "
import json, sys
d = json.load(open('$PLANF'))['nets']
ripped = set(sys.argv[1].split(','))
soft = set(sys.argv[3].split(','))
print(','.join(n for n in d if (d[n].get('stage') or 'plan') not in ('early', 'local') and (sys.argv[2] == '1' or n in ripped)
               and n not in soft))" "$NETS" "${ROWS_ALL:-0}" "${ROWS_SOFT:-}")
  [ -n "$ROWS" ] && { echo "rework.sh: planned nets' rows (from $PLANF) relaid as planned copper: DRONECHIRP_REWORK_ROWS=$ROWS"; set -- "$@" DRONECHIRP_REWORK_ROWS=$ROWS; };;
esac
bash $M/tools/rc3/launch.sh $N HW=$M/build/rc3/frozen_hw_rc3_${RC3_NL:-9m} PLACEMENT=$M/tools/rc3/placement_rc3_$PT.json SEED=$SEED \
    DRONECHIRP_REV=rc3 DRONECHIRP_REWORK_ONLY=1 DRONECHIRP_SIG_POP=4 DRONECHIRP_REPAIR_S=2400 DRONECHIRP_REPAIR_MORE=1 \
    DRONECHIRP_REWORK_SNAPSHOT=$M/build/rc3/runs/$N/imported.kicad_pcb "$@" \
    -- python3 gen/board.py --rework "$SRC" --rip "$NETS"
echo "$N: SRC $(md5sum < $SRC | cut -c1-12) $SRC; rip $NETS" >> $M/build/rc3/runs/$N/INPUTS.txt
