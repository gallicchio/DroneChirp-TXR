#!/bin/bash
# idtest.sh (pod agent 24, 2026-12-17 18:2x; the coordinator's identity test of the release gen, after the install): fr5n2's
# plan test run again from MAIN's gen/ (GEN=gen: launch.sh copies its *.py and *.json into a fresh run tree; no links into
# build/), the placement tools/rc3/placement_rc3_10f14_q2.json (078ebf17fab0), fr5n2_go.sh's flags, through fr5m_pt.sh
# (kicad-cli through AppRunG's lock); then against a24s_fr5n2 (gen_fr5n2): REFUSED total and the refusal lines' diff, the
# lane lines, kicad_rails, plan_drc, and the rails board by content (boardcmp).  Run pinned (taskset) after cores_ok 2.
# Expected: everything identical (main's project.py min_connection 0.127 and tidy.py's SNAP_GEOM, flag off, are the only
# differences from gen_fr5n2 besides tune.py, which a plan test stopped after the rails does not reach).
cd ~/pcbs/DroneChirp-TXR; H=build/rc3/a24s/rc11/fr5m; G=build/rc3/a24s/rc11/relgen; R=${1:-a24s_relgen_pt}; B=a24s_fr5n2
O=$G/idtest_$R.txt
bash $G/check_relgen.sh > $G/check_relgen_$R.txt 2>&1 || { echo "idtest: check_relgen FAIL (see check_relgen_$R.txt): not run" > $O; exit 1; }
[ "$(md5sum < tools/rc3/placement_rc3_10f14_q2.json | cut -c1-12)" = 078ebf17fab0 ] || { echo "idtest: placement not 078ebf17fab0" > $O; exit 1; }
[ -e build/rc3/runs/$R ] && { echo "idtest: runs/$R exists" > $O; exit 1; }
X="DRONECHIRP_NEAR_AUDIT=1 DRONECHIRP_TRACK_NOSTACK_NM=1 DRONECHIRP_FEED_SNAP=1 DRONECHIRP_TROM_RESERVE=1 DRONECHIRP_SILK_FARPAD=1 DRONECHIRP_Q2_SIDE=1"
until bash build/rc3/cores_ok.sh 2 > /dev/null 2>&1; do timeout 60 tail -f /dev/null; done
export KICAD_APPRUN=$PWD/$H/fingen/guard/AppRunG
bash $H/fr5m_pt.sh $R gen tools/rc3/placement_rc3_10f14_q2.json "$X"
RA=build/rc3/runs/$B; RB=build/rc3/runs/$R; PA=$H/post_$B; PB=$H/post_$R
{
echo "== idtest $R (main gen/ after the release-gen install) against $B (gen_fr5n2), $(date +%H:%M)"
echo "-- check_relgen: $(tail -1 $G/check_relgen_$R.txt)"
echo "-- run gen in the tree: $(cd $RB/gen && md5sum tune.py silk.py project.py tidy.py | awk '{printf "%s %s  ", $2, substr($1,1,12)}')"
a=$(grep -c REFUSED $RA/run.log); b=$(grep -c REFUSED $RB/run.log); echo "-- REFUSED: $B $a, $R $b $([ $a = $b ] && echo same || echo DIFFER)"
diff <(grep REFUSED $RA/run.log | sed -E 's/ \([0-9.]+ s\)$//') <(grep REFUSED $RB/run.log | sed -E 's/ \([0-9.]+ s\)$//') > $G/idtest_${R}_refused.diff && echo "   refusal lines: identical" || echo "   refusal lines: $(grep -c '^[<>]' $G/idtest_${R}_refused.diff) differ (idtest_${R}_refused.diff)"
LN() { grep -E '^\s+lane [^ ]+: ' $1 | sed -E 's/ \([0-9]+ s\)$//'; }
diff <(LN $RA/run.log) <(LN $RB/run.log) > $G/idtest_${R}_lanes.diff && echo "-- lane lines: identical ($(LN $RB/run.log | wc -l))" || echo "-- lane lines: $(grep -c '^>' $G/idtest_${R}_lanes.diff) differ"
echo "-- kicad_rails: $B: $(tail -1 build/rc3/gates/kicad_rails_$B.txt | cut -c1-150)"
echo "                $R: $(tail -1 build/rc3/gates/kicad_rails_$R.txt | cut -c1-150)"
echo "-- plan_drc: $B: $(grep -E 'conflicts|exit' $PA/plan_drc.txt | tr '\n' ' ' | cut -c1-170)"
echo "             $R: $(grep -E 'conflicts|exit' $PB/plan_drc.txt | tr '\n' ' ' | cut -c1-170)"
diff <(sed "s#$B#RUN#g" $PA/plan_drc.txt) <(sed "s#$R#RUN#g" $PB/plan_drc.txt) > /dev/null && echo "             plan_drc output identical (run name aside)" || echo "             plan_drc output differs"
echo "-- rails board by content: $(nice -n 19 $HOME/.local/kicad10/AppDir/AppRun python3.11 build/rc3/a24s/rc11/cleanchain/boardcmp.py $RA/rails.kicad_pcb $RB/rails.kicad_pcb 2>&1 | grep -E '^boardcmp' | head -1)"
echo "-- planned board by content: $(nice -n 19 $HOME/.local/kicad10/AppDir/AppRun python3.11 build/rc3/a24s/rc11/cleanchain/boardcmp.py build/rc3/planned/$B/DroneChirp-TXR.kicad_pcb build/rc3/planned/$R/DroneChirp-TXR.kicad_pcb 2>&1 | grep -E '^boardcmp' | head -1)"
echo "-- plan_gates: $B: $(tail -1 $PA/gates.txt | cut -c1-120); $R: $(tail -1 $PB/gates.txt | cut -c1-120)"
echo "idtest done $(date +%H:%M)"
} > $O 2>&1
cat $O
