#!/bin/bash
# make_placement.sh N [TAG] -- RC3's placement on netlist revision N (build/rc3/frozen_hw_rc3_N, itself made by
# `python3 gen/schematic.py --rc3 N`): RC2.1's placement (tools/podfix/lineage/placement_pw5.json) held part for part,
# with gen/rc3_place.py's moved and new parts (gen/placement.py: Plan.pin_base, Plan.place_near).  Runs in a frozen
# tree (tools/rc3/launch.sh) and writes the tracked file tools/rc3/placement_rc3_TAG.json (TAG defaults to N), which
# every RC3 board build names as its PLACEMENT.  Prints what moved against RC2.1 and the placer's RC3 report lines.
# (Pod layout agent 9, 2026-12-01; docs/RC3_PLAN.md section 5, step 1.)
set -e
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); N=$1; T=${2:-$1}
BASE=$M/tools/podfix/lineage/placement_pw5.json
rm -rf $M/build/rc3/runs/place_$T
$M/tools/rc3/launch.sh place_$T HW=$M/build/rc3/frozen_hw_rc3_$N WAIT=1 DRONECHIRP_REV=rc3 DRONECHIRP_PLACE_BASE=$BASE \
    -- python3 gen/placement.py | tail -1
cp $M/build/rc3/runs/place_$T/build/placement.json $M/tools/rc3/placement_rc3_$T.json
python3 - $BASE $M/tools/rc3/placement_rc3_$T.json <<'PY'
import json, sys
a = json.load(open(sys.argv[1]))["place"]; d = json.load(open(sys.argv[2])); b = d["place"]
key = lambda v: [round(t, 4) if isinstance(t, float) else t for t in v]
moved = sorted(r for r in a if r in b and key(a[r]) != key(b[r]))
print("placement: %d parts (%d new, %d gone, %d moved against RC2.1)" % (len(b), len(set(b) - set(a)), len(set(a) - set(b)), len(moved)))
print("  new: " + " ".join(sorted(set(b) - set(a))))
print("  moved: " + " ".join(moved))
for l in d["report"]:
    if "RC3" in l or "overlap" in l or "parked" in l:
        print("  " + l)
PY
echo "-> tools/rc3/placement_rc3_$T.json ($(md5sum < $M/tools/rc3/placement_rc3_$T.json | cut -c1-12))"
rm -rf $M/build/rc3/runs/place_$T
