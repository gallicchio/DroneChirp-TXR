#!/bin/bash
# E13 (pod agent 24; a copy of e10/rework_step.sh): one tools/route_rework.sh step in the e13 tree TREE, waited for, then
# measured against its input.
#   rework_step.sh TREE NAME SRC_DIR NETS SEED BASE_PIECES_JSON BASE_GATE_JSON [SLICE]
# The step keeps the campaign's settings (HW rp18, RAILS_PLANNED=1, in4_plan_v6, the seed, REPAIR_S 600, pad vias 1);
# nice 19, ionice -c3, pinned to SLICE (default 23); kicad-cli via AppRunG on the same slice.
# Kept only if route_kicad_pieces --base exits 0 (no net with more links, the ratsnest no higher) and
# route_drc_gate --base exits 0 (no item the input lacks); the verdict goes to e8/m/NAME/verdict.txt.
E=$(cd "$(dirname "$0")" && pwd); T=$E/$1/DroneChirp-ECP5; shift
name=$1; src=$(readlink -f $2); nets=$3; seed=$4; bp=$(readlink -f $5); bg=$(readlink -f $6); slice=${7:-23}
m=$E/m/$name; mkdir -p $m
export KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG
export KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg FG_SLICE=$slice
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 1 >> $m/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
cd $T
echo "$(date '+%F %T') $name start: src $src ($(md5sum < $src/DroneChirp-ECP5.kicad_pcb | cut -c1-8)) rip $nets" >> $E/logs/rework.txt
HW=$T/build/frozen_hw_rp18 TREE=$T nice -n 19 ionice -c3 taskset -c $slice tools/route_rework.sh $name $src/DroneChirp-ECP5.kicad_pcb "$nets" \
    DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json COSTASLINK_ROUTE_SEED=$seed DRONECHIRP_REPAIR_S=600 $EXTRA \
    > $m/launch.txt 2>&1
x=$?; d=$T/build/rework/$name; pg=$(cat $d/pid 2>/dev/null)
echo "$(date '+%F %T') $name launched rc=$x pgid $pg" >> $E/logs/rework.txt
[ $x = 0 ] && [ -n "$pg" ] || exit 1
while kill -0 -- -$pg 2>/dev/null; do timeout 60 tail -f /dev/null; done
B=$d/DroneChirp-ECP5.kicad_pcb
grep -q "footprints placed" $d/log.txt || { echo "$(date '+%F %T') $name FAILED (no board line)" >> $E/logs/rework.txt; echo "REJECT: the build did not finish" > $m/verdict.txt; exit 1; }
md5sum $B > $m/board_md5.txt
nice -n 19 ionice -c3 taskset -c $slice python3 tools/route_kicad_pieces.py $B --router $d/route_report.json --json $m/pieces.json --base $bp > $m/pieces.txt 2>&1
xp=$?
nice -n 19 ionice -c3 taskset -c $slice python3 tools/route_drc_gate.py $B --json $m/gate.json --base $bg > $m/gate.txt 2>&1
xg=$?
nice -n 19 taskset -c $slice python3 $E/four.py $m/pieces.json $B $d/log.txt > $m/four.txt 2>&1
xf=$?
v=REJECT; [ $xp = 0 ] && [ $xg = 0 ] && [ $xf = 0 ] && v=KEEP
echo "$v: pieces rc $xp, drc_gate rc $xg, four rc $xf; $(head -n1 $m/pieces.txt | cut -c1-160); $(grep '^against' $m/pieces.txt | cut -c1-200)" > $m/verdict.txt
echo "$(date '+%F %T') $name $(cat $m/verdict.txt)" >> $E/logs/rework.txt
