#!/bin/bash
# lineage_regen.sh [WORK] -- (Pod fix agent 6, 2026-11-27) rewrite tools/podfix/lineage/gen_*.patch against the tracked
# gen/ as it stands (the recipe's "patches against gen/ at md5 ...").  Each step's gen/ is rebuilt first: the old base
# (gen/ at 46f4be2f3782) is runs/fin35's gen/ less gen_fin35.patch; rw2 = that base + gen_rw2.patch; fin35, pol35b and the
# power runs (pw5, pw5b, pw5c, pw5d) are their runs' own gen/ copies; pol (postfix) ran on the base itself.  Every
# rebuilt tree's md5 (`cat gen.X/*.py | md5sum`) is checked against the recipe's before its patch is written, and the
# new patch is checked to rebuild it.  WORK defaults to a fresh directory under build/podfix/lineage_work.
set -e
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); L=$M/tools/podfix/lineage; R=$M/build/podfix/runs
W=${1:-$M/build/podfix/lineage_work}; T=$M/build/podfix/lineage_trees; rm -rf $W; mkdir -p $W $T; cd $W
md5() { cat $1/*.py | md5sum | cut -c1-12; }
X="-x __pycache__ -x vendored -x *.pyc"
# each step's whole gen/, kept in build/podfix/lineage_trees/ from the first run on (the old patches are rewritten below,
# so the base can be rebuilt from them only once)
if [ ! -d $T/gen.base ]; then
    cp -r $R/fin35/gen $T/gen.base && patch -s -R -p1 -d $T/gen.base < $L/gen_fin35.patch
    cp -r $T/gen.base $T/gen.rw2 && patch -s -p1 -d $T/gen.rw2 < $L/gen_rw2.patch
fi
[ "$(md5 $T/gen.base)" = 46f4be2f3782 ] || { echo "base md5 $(md5 $T/gen.base), not 46f4be2f3782"; exit 1; }
for r in fin35 pol35b pw5 pw5b pw5c pw5d; do [ -d $T/gen.$r ] || { [ -d $R/$r/gen ] && cp -r $R/$r/gen $T/gen.$r; } || true; done
# (Pod release agent, 2026-11-27) steps 7-8 (postfix, close4: RC2 itself) ran on gen/ at the freeze, 9c7918523cef,
# which the power stage's import tests runs/pwt6a and pwt6b kept whole
[ -d $T/gen.rc2 ] || cp -r $R/pwt6a/gen $T/gen.rc2
[ -d $T/gen.pol ] || cp -r $T/gen.base $T/gen.pol
for d in $T/gen.*; do [ "$(basename $d)" = gen.base ] || cp -r $d .; done
declare -A WANT=([rw2]=6bb1398b5043 [fin35]=c425de9fae02 [pol35b]=f626c2ccf199 [pol]=46f4be2f3782
                 [pw5]=3cd39b60e2ef [pw5b]=25235d02eef9 [pw5c]=04fde2edc4c5 [pw5d]=1fb8efa49e7b [rc2]=9c7918523cef)
cp -r $M/gen gen; rm -rf gen/__pycache__
echo "final gen/ md5 $(md5 gen)"
for d in gen.*; do
    s=${d#gen.}
    [ -n "${WANT[$s]}" ] && [ "$(md5 $d)" != "${WANT[$s]}" ] && { echo "$s: md5 $(md5 $d), the recipe says ${WANT[$s]}"; exit 1; }
    diff -ruN $X gen $d > $L/gen_$s.patch || true
    rm -rf chk && cp -r gen chk && patch -s -p1 -d chk < $L/gen_$s.patch
    [ "$(md5 chk)" = "$(md5 $d)" ] || { echo "$s: the new patch does not rebuild it"; exit 1; }
    echo "gen_$s.patch: $(wc -l < $L/gen_$s.patch) lines; rebuilds $s's gen/ (md5 $(md5 $d))"
done
