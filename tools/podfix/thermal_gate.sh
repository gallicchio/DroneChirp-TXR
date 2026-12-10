#!/bin/bash
# thermal_gate.sh BOARD OUTDIR [BRIDGES.json] [PLACEMENT.json] -- (Thermal agent T1, 2026-12-01) the standing thermal
# gate on a routed pod: the board's own bridge copper (tools/podfix/bridge_copper.py, unless given) into
# sim/thermal_timing.py --gate as RC2.1's gate ran it (placed, the cover's zone h 3.84 lab and flight, the heaters' total
# held at the board's cap (below), the nominal h and the cover's four variants), with the level paths.
#   gate:     P2f <= 4.6 ps and Ls <= 0.030 dB, each worst over the variants (docs/SIMULATION_PLAN.md 5, docs/THERMAL.md 8, 12)
#   targets:  Ls <= 0.013 dB, LM <= 0.0043 dB;  reported: P1, P2, P3, L, Lc
# The heaters' total (--cap-total) is the board's own, from build/budget.json (sim/budget.py): RC3's "power" under
# DRONECHIRP_REV=rc3 (9.98 W), RC2.1's "power_rc21" otherwise (7.5 W); 7.5 W was typed here until 2026-12-09 (the
# consistency audit; the coordinator's ruling, DECISIONS "Six questions from the consistency audit").
# Writes OUTDIR/{bridges.json, bridges.txt, p2f.json, p2f.log}; exits 1 if the gate fails.  The heater pass devices'
# junctions are tools/podfix/heater_tj.sh's gate, run beside this one.
set -e
B=$(readlink -f $1); O=$2; BR=${3:-}; PL=${4:-}
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); SC=$M/tools/podfix
KP="$HOME/.local/kicad10/AppDir/AppRun python3.11"
mkdir -p $O; O=$(readlink -f $O); cd $M
if [ -z "$BR" ]; then $KP $SC/bridge_copper.py $B $O/bridges.json > $O/bridges.txt 2>&1; BR=$O/bridges.json; fi
export THERMAL_BRIDGES=$(readlink -f $BR) OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
if [ -n "$PL" ]; then export THERMAL_PLACEMENT=$(readlink -f $PL); else export THERMAL_PLACEMENT=; fi
set +e
CAP=$(python3 -c "import json, os; b = json.load(open('build/budget.json')); p = b['power'] if os.environ.get('DRONECHIRP_REV', '') == 'rc3' else b.get('power_rc21', b['power']); print('%g' % p['heater_max_w'])") || { echo "thermal_gate: no heater total in build/budget.json"; exit 2; }
echo "thermal_gate: heaters' total $CAP W (build/budget.json, ${DRONECHIRP_REV:-rc21})" > $O/cap.txt
python3 sim/thermal_timing.py --show placed --zone-h 3.84,3.84 --cap-total $CAP --gate --json $O/p2f.json > $O/p2f.log 2>&1
rc=$?
grep -E '^P1 |^P2f|^P2 |^P3 |^L[csM]? +level|^GATE' $O/p2f.log | cut -c1-170
exit $rc
