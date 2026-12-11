#!/bin/bash
# launch.sh NAME [HW=DIR] [PLACEMENT=FILE] [GEN=DIR] [SEED=N] [WAIT=1] [VAR=VALUE ...] -- COMMAND...
#
# (Pod layout agent 9, 2026-12-01; docs/RC3_PLAN.md section 5, step 0.)  One RC3 build in a frozen code tree,
# build/rc3/runs/NAME/, so that nothing it imports can change under it and nothing it writes lands in hardware/:
#   gen/       a copy of the main tree's gen/*.py and *.json (GEN=DIR: of that directory's instead, a helper's own
#              working copy of gen/)
#   tools/     a copy of the main tree's tools/ code (jlc_cache.json linked)
#   sim/       copies of the Python a build reaches (sim/*.py, sim/pi, sim/em_lib, sim/em_region); the rest linked
#   hardware/  a copy of HW: the netlist set the board is built from.  Default: the main tree's hardware/ less its
#              board (RC2.1's netlist, for the baseline).  For RC3: HW=build/rc3/frozen_hw_rc3_N
#   build/     the tracked build inputs (git ls-files build), netclasses.json, and PLACEMENT as placement.json.
#              Default PLACEMENT: the main tree's build/placement.json.  For RC3: PLACEMENT=tools/rc3/placement_rc3_N.json
# COMMAND runs inside the tree (for example: python3 gen/board.py --planned), niced, in its own process group.
# run.pid holds the process-GROUP id: stop with  kill -- -$(cat build/rc3/runs/NAME/run.pid)
# WAIT=1 runs it in the foreground (short jobs).  SEED sets COSTASLINK_ROUTE_SEED.  The tree's code is listed with
# its md5s in code_md5.txt, and the command with its environment in run.sh: together they are the recipe row.
set -e
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd)
N=$1; shift
W=$M/build/rc3/runs/$N
HW=$M/hardware; PLACEMENT=$M/build/placement.json; GEN=$M/gen; SEED=0; WAIT=0; EXTRA=""
while [ $# -gt 0 ] && [ "$1" != "--" ]; do
  case $1 in
    HW=*) HW=$(readlink -f "${1#HW=}");;
    PLACEMENT=*) PLACEMENT=$(readlink -f "${1#PLACEMENT=}");;
    GEN=*) GEN=$(readlink -f "${1#GEN=}");;
    SEED=*) SEED=${1#SEED=};;
    WAIT=*) WAIT=${1#WAIT=};;
    *=*) EXTRA="$EXTRA ${1%%=*}=$(printf %q "${1#*=}")";;   # (agent 14: quoted: a box list has ";", a net name "(")
    *) echo "launch.sh: unknown argument $1"; exit 2;;
  esac
  shift
done
[ "$1" = "--" ] && shift
[ $# -gt 0 ] || { echo "launch.sh: no command after --"; exit 2; }
[ -e "$W" ] && { echo "launch.sh: $W exists (remove it or pick another name)"; exit 1; }
[ -f "$HW/checks/netlist.net" ] || { echo "launch.sh: no $HW/checks/netlist.net"; exit 1; }
[ -f "$PLACEMENT" ] || { echo "launch.sh: no placement $PLACEMENT"; exit 1; }
mkdir -p $W/gen $W/tools $W/sim $W/build $W/hardware
( cd $GEN && cp -p *.py $W/gen/ && { cp -p *.json $W/gen/ 2>/dev/null || true; } )
( cd $M/tools && for f in *; do case $f in __pycache__|jlc_cache.json) ;; *) cp -pr $f $W/tools/;; esac; done )
find $W/tools -name __pycache__ -prune -exec rm -rf {} +
[ -e $M/tools/jlc_cache.json ] && ln -s $M/tools/jlc_cache.json $W/tools/jlc_cache.json
( cd $M/sim && { cp -p *.py $W/sim/ 2>/dev/null || true; }
  for e in *; do
    [ -d "$e" ] || { [ -e $W/sim/$e ] || ln -s $M/sim/$e $W/sim/$e; continue; }
    case $e in
      pi|em_lib|em_region) mkdir -p $W/sim/$e
        for g in $e/*; do case $g in *.py) cp -p $g $W/sim/$e/;; */__pycache__) ;; *) ln -s $M/sim/$g $W/sim/$g;; esac; done;;
      __pycache__) ;;
      *) ln -s $M/sim/$e $W/sim/$e;;
    esac
  done )
for f in lib checks fp-lib-table sym-lib-table; do cp -r $HW/$f $W/hardware/; done
cp $HW/*.kicad_sch $W/hardware/
for f in $HW/*.kicad_pro $HW/*.kicad_dru; do [ -e $f ] && cp $f $W/hardware/; done
# (the coordinator, 2026-12-11) a tracked file missing from the working tree (an agent rebuilding a tracked directory,
# such as build/rc3/frozen_hw_rc3_10) is skipped, not fatal: it stopped every launch at 12:05.
( cd $M && git ls-files build | while read f; do [ -e "$f" ] || continue; mkdir -p $W/$(dirname $f); cp -p $f $W/$f; done )
[ -e $M/build/netclasses.json ] && cp $M/build/netclasses.json $W/build/
cp $PLACEMENT $W/build/placement.json
for d in mech docs firmware mfg datasheets; do [ -e $M/$d ] && ln -s $M/$d $W/$d; done
( cd $W && md5sum gen/*.py tools/*.py tools/rc3/* tools/podfix/*.py sim/*.py hardware/checks/netlist.net build/placement.json 2>/dev/null ) > $W/code_md5.txt
echo "gen/ $(cat $W/gen/*.py | md5sum | cut -c1-12)  netlist $(md5sum < $W/hardware/checks/netlist.net | cut -c1-12)  placement $(md5sum < $W/build/placement.json | cut -c1-12)" > $W/INPUTS.txt
{
  echo "#!/bin/bash"
  echo "cd $W"
  echo "echo \$\$ > $W/run.pid"
  echo "export COSTASLINK_ROUTE_SEED=$SEED DRONECHIRP_SNAPSHOT=$W/first_pass.kicad_pcb $EXTRA"
  printf 'exec nice -n 15'; printf ' %q' "$@"; echo
} > $W/run.sh
chmod +x $W/run.sh
echo "$N: $(cat $W/INPUTS.txt)"
if [ "$WAIT" = 1 ]; then
  ( cd $W && setsid ./run.sh > $W/run.log 2>&1 < /dev/null ); rc=$?
  echo "$N: finished (exit $rc); log $W/run.log"; exit $rc
fi
( cd $W && setsid nohup ./run.sh > $W/run.log 2>&1 < /dev/null & )
sleep 2
echo "$N: process group $(cat $W/run.pid) (stop: kill -- -$(cat $W/run.pid)); log $W/run.log"
