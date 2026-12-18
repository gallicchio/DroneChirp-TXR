#!/bin/bash
# check_relgen.sh [RUNGEN] (pod agent 24, 2026-12-17 18:2x; the coordinator's release-gen check, after the install by mv):
# main's gen/ against R1's run gen (default build/rc3/runs/a24s_n2s517r1/gen), file by file over the run gen's files: equal,
# except project.py (the only difference the min_connection line: main 0.127, the run 0.0) and tidy.py (main's
# 524e093266da, SNAP_GEOM with the flag off, as Route A proved byte-identical).  Main-only files are listed (launch.sh
# copies only *.py and *.json).  Exit 0 = PASS.
M=$HOME/pcbs/DroneChirp-TXR; cd $M; R=$M/${1:-build/rc3/runs/a24s_n2s517r1/gen}; GD=${GEN_DIR:-$M/gen}   # (GEN_DIR: a test copy)
m() { md5sum < $1 | cut -c1-12; }
n=0; bad=0
for p in $R/*; do
  f=$(basename $p); [ -d $p ] && continue; n=$((n+1))
  case $f in
    project.py) d=$(diff $GD/project.py $p | grep -E '^[<>]')
       if [ "$d" = "$(printf '<     "min_connection": 0.127,\n>     "min_connection": 0.0,')" ]; then echo "project.py: main $(m $GD/project.py), only min_connection differs (main 0.127, run 0.0): OK"
       else echo "project.py: differs beyond min_connection: FAIL"; bad=1; fi;;
    tidy.py) if [ "$(m $GD/tidy.py)" = 524e093266da ]; then echo "tidy.py: main's 524e093266da (SNAP_GEOM, flag off): OK"
       else echo "tidy.py: $(m $GD/tidy.py), not main's 524e093266da: FAIL"; bad=1; fi;;
    *) [ -f $GD/$f ] && cmp -s $GD/$f $p || { echo "$f: main $( [ -f $GD/$f ] && m $GD/$f || echo missing), run $(m $p): FAIL"; bad=1; };;
  esac
done
[ "$(m $GD/tune.py)" = a213a08c4d3e ] && echo "tune.py: a213a08c4d3e: OK" || { echo "tune.py: $(m $GD/tune.py), not a213a08c4d3e: FAIL"; bad=1; }
[ "$(m $GD/silk.py)" = b77729ea9c1e ] && echo "silk.py: b77729ea9c1e (SILK_FARPAD): OK" || { echo "silk.py: $(m $GD/silk.py), not b77729ea9c1e: FAIL"; bad=1; }
extra=$(cd $GD && for f in *; do [ -e $R/$f ] || echo -n "$f "; done)
echo "main-only in $GD: ${extra:-none} (not copied by launch.sh unless *.py/*.json: $(for f in $extra; do case $f in *.py|*.json) echo -n "$f ";; esac; done))"
for f in $extra; do case $f in *.py|*.json) echo "  main-only $f would be copied into run trees: FAIL"; bad=1;; esac; done
[ $bad = 0 ] && echo "check_relgen: PASS ($n run-gen files)" || echo "check_relgen: FAIL"
exit $bad
