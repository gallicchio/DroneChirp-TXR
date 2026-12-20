#!/bin/bash
# holes.sh NAME CFG [CORE] (E16 v11b, pod agent 24, 2026-12-19; DECISIONS ~22:xx ruling 3): a test 5 plan dev run's hole
# count against the base plan ff206d00 (e13i/runs/plan): outcmp.py with the cfg's boxes and release, measure.sh
# (route_kicad_pieces) + netcmp.py, then holes.py (broken nets at the KiCad and router levels, dangling pieces against the
# base dump, copper outside the boxes).  Output out/holes_NAME.txt.  Each step's exit status is logged before any $(...).
E=$(cd "$(dirname "$0")" && pwd); n=$1; C=$(readlink -f $2); c=${3:-24}; R=$E/runs/$n; B=$R/DroneChirp-ECP5.kicad_pcb
BASE=$E/../e13i/runs/plan/DroneChirp-ECP5.kicad_pcb; O=$E/out/holes_$n.txt; cd $E || exit 2
grep -q "end $n rc=0" logs/progress.txt || { echo "holes $n: the run has not ended with rc 0 (logs/progress.txt): NOT MEASURED" > $O; exit 2; }
S="env -u PYTHONHOME -u PYTHONPATH python3"
BX=$($S -c "import json,sys; print(';'.join(','.join(str(v) for v in b) for b in json.load(open(sys.argv[1]))['boxes']))" $C)
RL=$($S -c "import json,sys; c=json.load(open(sys.argv[1])); print(','.join(list(c.get('release', [])) + [k for k in c.get('release_drop', {}) if k not in c.get('release', [])]))" $C)
{
echo "## holes $n: board $(md5sum < $B | cut -c1-12), cfg $C $(md5sum < $C | cut -c1-8), boxes $BX, release $RL"
$S outcmp.py $BASE $B --boxes "$BX" --release "$RL" --json out/outcmp_$n.json > out/outcmp_$n.txt; x=$?
echo "outcmp rc=$x"; grep -n "VIOLATION\|^items\|crossing nets\|INTENDED" out/outcmp_$n.txt | head -20
bash measure.sh $n $R m/base/pieces.json $c > /dev/null 2>&1; x=$?
echo "measure rc=$x: $(cat m/$n/rc.txt | tr '\n' ' ')"
$S netcmp.py m/base/pieces.json m/$n/pieces.json e16 > out/netcmp_$n.txt; x=$?
echo "netcmp rc=$x"; cat out/netcmp_$n.txt
$S holes.py $n $C; x=$?
echo "holes rc=$x"
} > $O 2>&1
