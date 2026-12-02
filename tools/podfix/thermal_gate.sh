#!/bin/bash
# thermal_gate.sh BOARD OUTDIR [BRIDGES.json] [PLACEMENT.json] -- (Thermal agent T1, 2026-12-01) the standing thermal
# gate on a routed pod: the board's own bridge copper (tools/podfix/bridge_copper.py, unless given) into
# sim/thermal_timing.py --gate as RC2.1's gate ran it (placed, the cover's zone h 3.84 lab and flight, the heaters' total
# held at 7.5 W, the nominal h and the cover's four variants), with the level paths.
#   gate:     P2f <= 4.6 ps and Ls <= 0.030 dB, each worst over the variants (docs/SIMULATION_PLAN.md 5, docs/THERMAL.md 8, 12)
#   targets:  Ls <= 0.013 dB, LM <= 0.0043 dB;  reported: P1, P2, P3, L, Lc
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
python3 sim/thermal_timing.py --show placed --zone-h 3.84,3.84 --cap-total 7.5 --gate --json $O/p2f.json > $O/p2f.log 2>&1
rc=$?
grep -E '^P1 |^P2f|^P2 |^P3 |^L[csM]? +level|^GATE' $O/p2f.log | cut -c1-170
exit $rc
