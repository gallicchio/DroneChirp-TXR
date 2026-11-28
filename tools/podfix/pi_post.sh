#!/bin/bash
# pi_post.sh BOARD TAG [GATE_NAME] -- (pod power helper, 2026-11-27) RC2's PI step on a finished board: optionally the
# routed-board gates (tools/podfix/gates.sh BOARD GATE_NAME -> build/podfix/gates/gate_GATE_NAME.txt), the board
# extracted for sim/pi (build/pi/pod_TAG.json), then sim/pi's DC drop (--landing: with the fault check of
# SIMULATION_PLAN 5), PDN, jitter and the ground cavities, all with --tag TAG (build/pi/{dc,pdn,jitter,cavity}_pod_TAG.log
# and .json; plots in docs/images/sim/ for TAG fix2, else in build/pi/plots_TAG/).
# jitter.py writes build/pi/jitter_bound.json whatever its --tag (its loop variable shadows the label): copied to
# build/pi/jitter_pod_TAG.json here.  Two threads (OMP_NUM_THREADS=2), nice 5.  Repo-relative; run from anywhere.
set -u
B=$(readlink -f "$1"); T=$2; GN=${3:-}
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)
cd "$M"
PY=${PI_PYTHON:-$HOME/.local/micromamba/envs/em/bin/python}            # sim/pi's env (numpy, scipy, pyamg, matplotlib)
KP=${KICAD_PYTHON:-"$HOME/.local/kicad10/AppDir/AppRun python3.11"}       # KiCad's own python, for extract.py
[ -n "$GN" ] && bash tools/podfix/gates.sh "$B" "$GN" > build/podfix/gates/gate_$GN.txt 2>&1
$KP sim/pi/extract.py "$B" build/pi/pod_$T.json > build/pi/extract_pod_$T.log 2>&1
export OMP_NUM_THREADS=2
PL=""; [ "$T" != "fix2" ] && { mkdir -p build/pi/plots_$T; PL="--plots build/pi/plots_$T"; }
nice -n 5 $PY sim/pi/dc.py --board pod --pcb-json build/pi/pod_$T.json --landing --tag $T $PL > build/pi/dc_pod_$T.log 2>&1
nice -n 5 $PY sim/pi/pdn.py --board pod --pcb-json build/pi/pod_$T.json --tag $T $PL > build/pi/pdn_pod_$T.log 2>&1
nice -n 5 $PY sim/pi/jitter.py --board pod --tag $T > build/pi/jitter_pod_$T.log 2>&1 && cp build/pi/jitter_bound.json build/pi/jitter_pod_$T.json
# (Pod fix agent 7, 2026-11-27) the cavities for every tag (RC2.1's "fix21" too), their figures in build/pi/plots_TAG/
# but for fix2's
nice -n 5 $PY sim/pi/cavity.py --board pod --pcb-json build/pi/pod_$T.json --tag $T $PL > build/pi/cavity_pod_$T.log 2>&1
echo "pi_post: $B $T done"
