#!/bin/bash
# fill_planned.sh RUNDIR BOARD OUTDIR -- (Pod layout agent 10, 2026-12-01; docs/RC3_PLAN.md section 5, step 3) a board
# saved part-way by an RC3 build (DRONECHIRP_STOP_AFTER_RAILS: the planned board with its rails, no fills), made ready
# for the planned-board gates (tools/rc3/gates_planned.sh): the run's own project rules written beside it by the run's
# gen/project.py (the net classes from its build/netclasses.json), every zone filled with those rules, and the three
# files saved together in OUTDIR as DroneChirp-TXR.{kicad_pcb,kicad_pro,kicad_dru}.  Nothing else is changed: no
# tuning, stitching, tidying or DRC repair (gen/board.py's refill does those, on a routed board).
set -eu
R=$(readlink -f "$1"); B=$(readlink -f "$2"); D=$3
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)
KP="nice -n 15 $HOME/.local/kicad10/AppDir/AppRun python3.11"
mkdir -p "$D"; D=$(readlink -f "$D")
V=$(cd "$R" && grep -o 'DRONECHIRP_REV=[a-z0-9]*' run.sh | head -1 | cut -d= -f2 || true)
# (pod agent 24, 2026-12-18; HANDOFF 3.8) a run.sh that names no revision is RC2.1's, explicitly, so gen/rev.py's
# default flip leaves it so
(cd "$R" && DRONECHIRP_REV=${V:-rc21} \
    python3 -c "import sys; sys.path.insert(0, 'gen'); import project; project.write('$D')" > /dev/null)
cp "$B" "$D/DroneChirp-TXR.kicad_pcb"
# (agent 11) the run's own netlist beside the board, so tools/rc3/checks.py reads it and not hardware/'s (RC2.1's)
mkdir -p "$D/checks" && cp "$R/hardware/checks/netlist.net" "$D/checks/netlist.net"
$KP - "$D/DroneChirp-TXR.kicad_pcb" <<'PY'
import sys, pcbnew
p = sys.argv[1]
b = pcbnew.LoadBoard(p)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(p)
print("fill_planned: %d zones filled -> %s" % (len(list(b.Zones())), p))
PY
echo "fill_planned: $(md5sum < "$D/DroneChirp-TXR.kicad_pcb" | cut -c1-12) $D"
