#!/bin/bash
# mkpatch.sh (E7, agent 23f): the two gated patches against DroneChirp-ECP5 f905d1d, each applied to a fresh export of
# f905d1d (git archive: read-only on the repo) and checked file for file against the tree.
set -e
E7=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e7; T=$E7/t/DroneChirp-ECP5; R=$HOME/pcbs/DroneChirp-ECP5
A=/tmp/claude-1000/s/203780882573/scratchpad/e7_applytest   # outside any git repository: git apply run inside the pod's tree would skip paths outside its folder
rm -rf "${E7:?}/stage" "${A:?}" "${E7:?}/applytest"; mkdir -p $E7/stage/tools $A
cp $T/tools/route_neck_lib.py $T/tools/route_neck_gate.py $T/tools/route_fix_necks.py $E7/stage/tools/
chmod 644 $E7/stage/tools/route_neck_lib.py; chmod 755 $E7/stage/tools/route_neck_gate.py $E7/stage/tools/route_fix_necks.py
cd $E7/stage
: > $E7/e7_route_necks_tools.patch
for f in tools/route_neck_lib.py tools/route_neck_gate.py tools/route_fix_necks.py; do
  git diff --no-index /dev/null $f >> $E7/e7_route_necks_tools.patch || true
done
cd $E7; git -C $R archive f905d1d gen/project.py tools | tar -x -C $A
cd $A
git apply --check -v $E7/e7_route_necks_tools.patch && git apply -v $E7/e7_route_necks_tools.patch
git apply --check -v $E7/e7_project_min_connection.patch && git apply -v $E7/e7_project_min_connection.patch
for f in tools/route_neck_lib.py tools/route_neck_gate.py tools/route_fix_necks.py; do cmp $f $T/$f && echo "same as the tree: $f $(stat -c %a $f)"; done
cmp gen/project.py $E7/new/gen/project.py && echo "same as new/: gen/project.py"
cd $E7; md5sum e7_route_necks_tools.patch e7_project_min_connection.patch; grep -c "^+" e7_route_necks_tools.patch
