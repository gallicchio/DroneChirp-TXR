#!/bin/bash
# sealed_gate.sh RUN [PLAN_JSON] -- (agent 23, 2026-12-12; the coordinator, 21:4x: a FAIL gate in plan_gates.sh, "sealed") the sealed-pad gate on a plan test: RUN's rails.kicad_pcb (a STOP_AFTER_RAILS run, build/rc3/runs/RUN/) through
# sim/pi/extract.py, then sealed_pads.py (beside this script) with RUN's own plan (gen/rc3_slow.json in the run tree, or PLAN_JSON).
# The model is the strict one (CLR 0.20, +0.30 from fast nets, and the router's own rule that no via stands on or touching
# any pad, the net's own included): on pb29 it flags R537.2, R125.1, C102.1, U302.2 and R439.2, five pads c19 s4's first
# pass walled at 71, 56, 234, 886 and 227 steps; on pb31 R537.2, U302.2, R439.2 and C122.1, which all six g6 seeds walled
# (71, 886, 227, 611 steps), and R538.1 (C515-Pad1's other end, 2.81 mm, borderline).  SEALED_MODE=normal: 0.16 / +0.15.
# With the run's bans.npz (a plan test with DRONECHIRP_BANDUMP; or SEALED_BANS=PATH), the router's keep-outs, no-via
# cells and pours wall too (sealed_pads.py --bans).  Planned escapes (plan entries "ESC REF.NUM") are checked whole and
# reaching free space; the summary line gives both counts.
# Exit 1 if a pad is sealed, 0 if none, 2 on an error.  Output build/rc3/gates/sealed_RUN.txt (and .json).  Nice 19.
set -u
H=$(dirname "$(readlink -f "$0")")                    # sealed_pads.py sits beside this script
cd "$(git -C "$H" rev-parse --show-toplevel)" || { echo "sealed_gate: no repository root"; exit 2; }
R=$1; B=build/rc3/runs/$R/rails.kicad_pcb; PJ=${2:-build/rc3/runs/$R/gen/rc3_slow.json}
[ -f $B ] || { echo "sealed_gate: no $B"; exit 2; }
[ -f $PJ ] || { echo "sealed_gate: no plan $PJ"; exit 2; }
KP="$HOME/.local/kicad10/AppDir/AppRun python3.11"; PY=$HOME/.local/micromamba/envs/em/bin/python
mkdir -p build/pi build/rc3/gates
J=build/pi/sealed_$R.json
nice -n 19 $KP sim/pi/extract.py $B $J > build/rc3/gates/sealed_${R}_extract.log 2>&1 || { echo "sealed_gate: extract failed"; exit 2; }
case ${SEALED_MODE:-strict} in strict) E="CLR=0.20 FASTX=0.30";; *) E="CLR=0.16 FASTX=0.15";; esac
BN=${SEALED_BANS:-build/rc3/runs/$R/bans.npz}; BA=""; BT="no bans.npz"
[ -f "$BN" ] && { BA="--bans $BN"; BT="router bans $(md5sum < $BN | cut -c1-12)"; }
env $E nice -n 19 $PY $H/sealed_pads.py $J $PJ --procs ${PROCS:-1} --json build/rc3/gates/sealed_$R.json $BA > build/rc3/gates/sealed_$R.txt 2>&1
rc=$?
echo "sealed_gate $R (${SEALED_MODE:-strict}, $BT; plan $(md5sum < $PJ | cut -c1-12)): $(grep '^sealed_pads: .* sealed' build/rc3/gates/sealed_$R.txt | sed 's/:$//')$(grep '^sealed_pads: .* planned escapes fail' build/rc3/gates/sealed_$R.txt | sed 's/^sealed_pads:/;/') -> build/rc3/gates/sealed_$R.txt (exit $rc)"
exit $rc
