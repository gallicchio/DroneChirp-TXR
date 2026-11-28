#!/bin/bash
# heater_tj.sh BOARD OUTDIR [BRIDGES.json] [PLACEMENT.json] -- (Pod fix agent 7, 2026-11-27) the standing heater Tj gate
# on a routed board: the board's bridges (tools/podfix/bridge_copper.py, unless given), the plate at 5.0 and 5.5 V
# (heater_tj_plate.py, with $THERMAL_BRIDGES and $THERMAL_PLACEMENT; default build/placement.json, which must place the
# Q50x where the board has them), the collector copper (heater_tj_dump.py) and Tj (heater_tj.py: 125 C at 5.5 V, k 0.30).
# Writes OUTDIR/{bridges.json, plate_5v0.json, plate_5v5.json, tj_dump.json, tj.json, tj.txt}; exits 1 if the gate fails.
set -e
B=$(readlink -f $1); O=$2; BR=${3:-}; PL=${4:-}
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); SC=$M/tools/podfix
KP="$HOME/.local/kicad10/AppDir/AppRun python3.11"
mkdir -p $O; O=$(readlink -f $O); cd $M
if [ -z "$BR" ]; then $KP $SC/bridge_copper.py $B $O/bridges.json 2>&1 | grep -v "swig\|Debug" | tail -3; BR=$O/bridges.json; fi
export THERMAL_BRIDGES=$(readlink -f $BR) OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
[ -n "$PL" ] && export THERMAL_PLACEMENT=$(readlink -f $PL)
$KP $SC/heater_tj_dump.py $B $O/tj_dump.json 2>&1 | grep -v "swig\|Debug"
# the dump's Q50x places against the placement the plate uses
python3 - $O/tj_dump.json ${THERMAL_PLACEMENT:-$M/build/placement.json} <<'PY'
import json, sys
q = json.load(open(sys.argv[1])); pl = json.load(open(sys.argv[2]))["place"]
for r in sorted(q):
    a, b = (q[r]["x"], q[r]["y"]), pl[r][:2]
    if abs(a[0] - b[0]) > 0.05 or abs(a[1] - b[1]) > 0.05:
        sys.exit("heater_tj.sh: %s is at %s on the board but at %s in %s" % (r, a, b, sys.argv[2]))
print("heater_tj.sh: the Q50x stand where %s puts them" % sys.argv[2])
PY
python3 $SC/heater_tj_plate.py 5.0 $O/plate_5v0.json > $O/plate_5v0.log 2>&1 &
python3 $SC/heater_tj_plate.py 5.5 $O/plate_5v5.json > $O/plate_5v5.log 2>&1
wait
python3 $SC/heater_tj.py $O/tj_dump.json $O/plate_5v0.json $O/plate_5v5.json --json $O/tj.json | tee $O/tj.txt
