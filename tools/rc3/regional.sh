#!/bin/bash
# regional.sh NAME SRC SEED "STUCK,..." "x0,y0,x1,y1[;...]" ["RIP,..."] [GEN=DIR] [VAR=VALUE ...] -- (Pod layout agent 14,
# 2026-12-03) one regional closure step on a routed RC3 board: `gen/board.py --rework SRC` in a frozen tree
# (tools/rc3/launch.sh, build/rc3/runs/NAME) with the box rip of gen/rework.py (DRONECHIRP_REWORK_BOX): every router
# track and via of a signal net in the box(es) is left out (never ground, rails, fast or paired nets, sense lines or
# planned slow rows), then the stuck nets are routed first (DRONECHIRP_EARLY, ahead of the short-connection pass and
# everything else; and DRONECHIRP_LEAD among the signals), with a larger search budget, then the rest, the repair and
# the full refill.  RIP names nets ripped whole (default none: a stuck net keeps its copper outside the box).
# GEN: the plan's gen/ (default the main tree's gen/; agent 14's e1 runs named build/rc3/close/gen_e1).  RC3_PT=TAG
# names the placement (default 9b, phase B's; agent 15: it was fixed at 8f).  The command, the
# environment and every input's md5 are in the tree (run.sh, INPUTS.txt, code_md5.txt): the recipe row.
set -eu
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)
N=$1; SRC=$(readlink -f "$2"); SEED=$3; STUCK=$4; BOX=$5; RIP=${6:-}
shift 5; [ $# -gt 0 ] && shift
GEN=$M/gen
EXTRA=()
for a in "$@"; do case $a in GEN=*) GEN=$(readlink -f "${a#GEN=}");; *) EXTRA+=("$a");; esac; done
for ext in kicad_pro kicad_dru; do [ -f "${SRC%.kicad_pcb}.$ext" ] || { echo "regional.sh: no ${SRC%.kicad_pcb}.$ext beside SRC"; exit 2; }; done
bash $M/tools/rc3/launch.sh $N GEN=$GEN HW=$M/build/rc3/frozen_hw_rc3_${RC3_NL:-9m} PLACEMENT=$M/tools/rc3/placement_rc3_${RC3_PT:-9e}.json \
    SEED=$SEED DRONECHIRP_REV=rc3 DRONECHIRP_REWORK_ONLY=1 DRONECHIRP_SIG_POP=6 DRONECHIRP_REPAIR_S=900 \
    DRONECHIRP_REPAIR_MORE=0 DRONECHIRP_REWORK_BOX="$BOX" DRONECHIRP_EARLY="$STUCK,SPI_SCK" \
    DRONECHIRP_LEAD="$STUCK,SPI_SCK,SPI_MOSI,G1_INJP" \
    DRONECHIRP_REWORK_SNAPSHOT=$M/build/rc3/runs/$N/imported.kicad_pcb "${EXTRA[@]}" \
    -- python3 gen/board.py --rework "$SRC" --rip "$RIP"
echo "$N: SRC $(md5sum < $SRC | cut -c1-12) $SRC; box $BOX; stuck first $STUCK; rip $RIP; json $(cd $M/build/rc3/runs/$N/gen && md5sum *.json | cut -c1-12 | tr '\n' ' ')" >> $M/build/rc3/runs/$N/INPUTS.txt
