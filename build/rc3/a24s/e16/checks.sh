#!/bin/bash
# checks.sh NAME BOXES TREE CORE (E16, pod agent 24): every locality-test check of the held build runs/NAME against the base
# plan ff206d00 (e13i/runs/plan): (a) outcmp.py (out items, crossing nets, violations), the MISMATCH rows above test 2's
# noise floor (mmdiff.py vs runs/p2b), (b) pc.sh + gatecmp.py --boxes, (c) measure.sh + netcmp.py e16, pairgap.py --plan
# (agent 23's 116e98a3, copied to e16/pg) against the base's report, the lane-over-pour census (laneover.py, the tree's
# in4 plan and lanes.json) and the log's LOCAL PLAN / LANE lines.  BOXES "x0,y0,x1,y1;..." (KiCad mm).  Output
# out/checks_NAME.txt.  Each step's exit status is logged before any $(...).
# (v11, DECISIONS ~21:xx / ~22:xx) CHK_RELEASE="NET,NET,..." (the cfg's release): outcmp lists those nets' removed base
# copper as intended removals; pairgap is E19's (e19/pairgap.py 7e4a4547 with e19/pgdump.py and its exempt fields, into
# pg19/), against the base's E19 report pg19/pairgap_base.txt.
E=$(cd "$(dirname "$0")" && pwd); n=$1; BX=$2; T=$(readlink -f $3); c=${4:-24}; R=$E/runs/$n; B=$R/DroneChirp-ECP5.kicad_pcb
BASE=$E/../e13i/runs/plan/DroneChirp-ECP5.kicad_pcb; O=$E/out/checks_$n.txt; cd $E || exit 2
S="env -u PYTHONHOME -u PYTHONPATH python3"; K="nice -n 19 taskset -c $c env OMP_NUM_THREADS=1 $HOME/.local/kicad10/AppDir/AppRun python3.11"
{
echo "## checks $n: board $(md5sum < $B | cut -c1-12), base ff206d00 $(md5sum < $BASE | cut -c1-12), boxes $BX, tree $T"
echo "## log: LOCAL PLAN / LANE lines"
grep "LOCAL PLAN: \|LANE GUARD\|planned lanes laid\|LANE REFUSED\|lane .*held whole" $R/log.txt | grep -v "LOCAL PLAN MISMATCH\|LOCAL PLAN pass" | cut -c1-1500
echo "## (a) outcmp"
$S outcmp.py $BASE $B --boxes "$BX" --release "${CHK_RELEASE:-}" --json out/outcmp_$n.json > out/outcmp_$n.txt; x=$?
echo "outcmp rc=$x"; cat out/outcmp_$n.txt
echo "## MISMATCH above the noise floor (mmdiff vs test 2's p2b)"
$S mmdiff.py runs/p2b/local_plan_removed.tsv $R/local_plan_removed.tsv "$BX" > out/mmdiff_$n.txt; x=$?
echo "mmdiff rc=$x"; head -80 out/mmdiff_$n.txt
echo "## (b) gate (pc.sh) and gatecmp --boxes"
bash pc.sh $n $B $c > /dev/null 2>&1; x=$?
echo "pc.sh rc=$x: $(tail -1 out/pc_$n.txt)"
$S gatecmp.py boards/base/drc.json boards/$n/drc.json --boxes "$BX" > out/gatecmp_$n.txt; x=$?
echo "gatecmp rc=$x"; cat out/gatecmp_$n.txt
echo "## (c) pieces (measure.sh) and netcmp e16"
bash measure.sh $n $R m/base/pieces.json $c > /dev/null 2>&1; x=$?
echo "measure rc=$x: $(cat m/$n/rc.txt | tr '\n' ' ')"
$S netcmp.py m/base/pieces.json m/$n/pieces.json e16 > out/netcmp_$n.txt; x=$?
echo "netcmp rc=$x"; cat out/netcmp_$n.txt
echo "## pairgap --plan, E19's (vs the base's E19 report)"
$K $E/../e19/pgdump.py $B pg19/pgdump_$n.json > pg19/pgdump_$n.log 2>&1; x=$?
echo "pgdump (e19) rc=$x: $(tail -1 pg19/pgdump_$n.log)"
$S $E/../e19/pairgap.py pg19/pgdump_$n.json --plan --json pg19/pairgap_$n.json > pg19/pairgap_$n.txt; x=$?
echo "pairgap (e19 $(md5sum < $E/../e19/pairgap.py | cut -c1-8)) rc=$x"; cat pg19/pairgap_$n.txt
echo "-- diff against the base (ff206d00) report:"; diff <(sed 1,2d pg19/pairgap_base.txt | sed 's/pgdump_[a-z0-9]*.json//') <(sed 1,2d pg19/pairgap_$n.txt | sed 's/pgdump_[a-z0-9]*.json//') && echo "  (same)"
echo "## lane-over-pour census (laneover.py)"
$S laneover.py $B $T/gen/in4_plan_v6.json $T/gen/lanes.json $R/log.txt > out/laneover_$n.txt; x=$?
echo "laneover rc=$x"; cat out/laneover_$n.txt
} > $O 2>&1
echo "checks $n done: $O"
