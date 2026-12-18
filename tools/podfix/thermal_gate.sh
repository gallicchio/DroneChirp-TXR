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
REVV=$(python3 gen/rev.py)   # (gen/rev.py, the one switch; docs/HANDOFF.md 3.8)
CAP=$(python3 -c "import json, sys; b = json.load(open('build/budget.json')); p = b['power'] if sys.argv[1] == 'rc3' else b.get('power_rc21', b['power']); print('%g' % p['heater_max_w'])" $REVV) || { echo "thermal_gate: no heater total in build/budget.json"; exit 2; }
echo "thermal_gate: heaters' total $CAP W (build/budget.json, $REVV)" > $O/cap.txt
python3 sim/thermal_timing.py --show placed --zone-h 3.84,3.84 --cap-total $CAP --gate --json $O/p2f.json > $O/p2f.log 2>&1
rc=$?
grep -E '^P1 |^P2f|^P2 |^P3 |^L[csM]? +level|^GATE' $O/p2f.log | cut -c1-170
# (pod agent 24, 2026-12-12; the coordinator's west-bulge ruling) THERMAL 12's four tight parts against T2's tested boxes
# (docs/THERMAL.md section 12, written before the cold end grew: y through gen/outline.gy), from the placement the gate
# used.  A NOTE only, in OUTDIR/t2_boxes.txt and here: the gate above, on the parts as laid, is the check; a part outside
# its box (9f's Q501 since its move; the west bulge's U508 and Q504) is one that combination was not tested for.
python3 - "${THERMAL_PLACEMENT:-build/placement.json}" > $O/t2_boxes.txt 2>&1 <<'PY' || true
import json, os, sys
sys.path.insert(0, "gen")
import outline as O
T2 = {"Q501": (68.0, 70.5, 47.0, 49.5), "Q504": (4.5, 7.5, 56.0, 58.5), "U505": (75.5, 79.5, 34.0, 36.5),
      "U508": (2.0, 6.0, 39.0, 41.5)}
pl = json.load(open(sys.argv[1]))["place"]
out = []
for r, (x0, x1, y0, y1) in T2.items():
    if r not in pl:
        continue
    x, y = pl[r][:2]
    b = (x0, x1, O.gy(y0), O.gy(y1))
    if b[0] <= x <= b[1] and b[2] <= y <= b[3]:
        continue
    w = getattr(O, "BULGE_W", 0.0)
    moved = (" (W %g west with the bulge: x %.1f-%.1f, %s)" % (w, b[0] - w, b[1] - w, "inside that" if b[0] - w <= x <= b[1] - w
             and b[2] <= y <= b[3] else "outside that too")) if w and O.in_bulge_band(x + w, y) else ""
    out.append("%s at (%.2f, %.2f) outside T2's box x %.1f-%.1f, y %.1f-%.1f%s" % (r, x, y, b[0], b[1], b[2], b[3], moved))
print("NOTE  T2's boxes (THERMAL 12; %s): %s" % (os.path.basename(sys.argv[1]), "; ".join(out) if out else
      "the four tight parts inside theirs") + ("; the gate above, on the parts as laid, is the check" if out else ""))
PY
cut -c1-400 $O/t2_boxes.txt
exit $rc
