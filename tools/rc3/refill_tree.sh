#!/bin/bash
# refill_tree.sh NAME SRC_BOARD [VAR=VALUE ...] -- (Pod layout agent 13, 2026-12-02) the refill (gen/board.py --refill: the
# lane match and pair tune, the return and exposed-pad vias, the silk with the identity blocks, the fills, tidy and drcfix)
# on a routed RC3 board, in a frozen tree build/rc3/runs/NAME (tools/rc3/launch.sh, rc3_8's netlist): SRC and its
# .kicad_pro/.kicad_dru become the tree's hardware/DroneChirp-TXR.*, then the refill runs there (nice 15, its process
# group in run.pid).  For the silk pass set DRONECHIRP_RELEASE_DATE=YYYY-MM-DD.  RC3_PT=TAG names the placement (default 9e, agent 17; RC3_NL=N the netlist rc3_N, default 9m (agent 17: rc3_9 with the B8666 mask-defined); 9b was
# phase B's; agent 15: it was fixed at 8f)
set -eu
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)
N=$1; SRC=$(readlink -f "$2"); shift 2
for ext in kicad_pro kicad_dru; do [ -f "${SRC%.kicad_pcb}.$ext" ] || { echo "refill_tree.sh: no ${SRC%.kicad_pcb}.$ext beside SRC"; exit 2; }; done
bash $M/tools/rc3/launch.sh $N HW=$M/build/rc3/frozen_hw_rc3_${RC3_NL:-9m} PLACEMENT=$M/tools/rc3/placement_rc3_${RC3_PT:-9e}.json \
    DRONECHIRP_REV=rc3 "$@" -- bash -c "cp $SRC hardware/DroneChirp-TXR.kicad_pcb && cp ${SRC%.kicad_pcb}.kicad_pro hardware/DroneChirp-TXR.kicad_pro && cp ${SRC%.kicad_pcb}.kicad_dru hardware/DroneChirp-TXR.kicad_dru && exec python3 gen/board.py --refill"
echo "$N: SRC $(md5sum < $SRC | cut -c1-12) $SRC" >> $M/build/rc3/runs/$N/INPUTS.txt
