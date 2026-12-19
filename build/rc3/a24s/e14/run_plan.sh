#!/bin/bash
# run_plan.sh NAME CORE [PATCH ...] (E14 copy of E12's, agent 23f, 2026-12-19): a scratch tree e14/NAME (mktree.sh: 30143d8, its own git
# root), the patches git-applied at its root, then one gen/board.py --planned build, seed 4, E6's settings (as
# e6/run_build.sh planned and e7b/idt/run_idt.sh), pinned to CORE, nice 19; then pc.sh NAME (the placement gate,
# frozen rp18 schematics).  Logs to e14/progress.txt; after e13_in4_c1476.patch the batch md5s (ce6ec995 / 46035038) are checked.
E=$(cd "$(dirname "$0")" && pwd); n=$1; core=$2; shift 2; T=$E/$n; d=$E/runs/$n
pg=$(ps -o pgid= $$ | tr -d ' ')
$E/mktree.sh $n > /dev/null || { echo "$(date '+%F %T') $n: mktree failed" >> $E/progress.txt; exit 1; }
for p in "$@"; do
    (cd $T && git apply --check "$E/patches/$p" && git apply "$E/patches/$p") || { echo "$(date '+%F %T') $n: $p does not apply" >> $E/progress.txt; exit 1; }
    if [ "$p" = e13_in4_c1476.patch ]; then      # (E14: the batch's files, checked before any E14 patch)
        m1=$(md5sum < $T/hardware/placement.json | cut -c1-8); m2=$(md5sum < $T/gen/in4_plan_v6.json | cut -c1-8)
        [ "$m1 $m2" = "ce6ec995 46035038" ] || { echo "$(date '+%F %T') $n: batch md5s $m1 $m2, not ce6ec995 46035038" >> $E/progress.txt; exit 1; }
        echo "$(date '+%F %T') $n: batch md5s ok ($m1 $m2)" >> $E/progress.txt
    fi
done
st=$(cd $T && git diff --stat | tail -1)
mkdir -p $d
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 1 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
echo "$(date '+%F %T') start $n core $core pgid $pg patches: $* ($st)" >> $E/progress.txt
cd $T
t0=$(date +%s)
env OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$E \
    KICAD_APPRUN=$E/AppRunG FG_SLICE=$core KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad \
    COSTASLINK_IN2_COST=1.6 DRONECHIRP_EXIT_LAYERS=F DRONECHIRP_HW_FROZEN=$T/build/frozen_hw_rp18 \
    DRONECHIRP_PAD_VIAS_ALL=1 DRONECHIRP_POWER_CLASS=1 DRONECHIRP_SMALL_VIAS=sig,bb DRONECHIRP_GND_FINAL=1 \
    DRONECHIRP_PAIR_ROUTER=pairs DRONECHIRP_PLACEMENT=$T/hardware/placement.json DRONECHIRP_PAD_VIAS=1 \
    COSTASLINK_ROUTE_SEED=4 DRONECHIRP_REPAIR_S=600 DRONECHIRP_OUT=$d DRONECHIRP_STAMPS=$d/stamps \
    DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json DRONECHIRP_TRIAL=NONE \
    nice -n 19 ionice -c3 taskset -c $core python3 gen/board.py --planned > $d/log.txt 2>&1 < /dev/null
x=$?
echo "$(date '+%F %T') end $n rc=$x $(( $(date +%s) - t0 )) s pcb $(md5sum < $d/DroneChirp-ECP5.kicad_pcb 2>/dev/null | cut -c1-12)" >> $E/progress.txt
[ $x = 0 ] && $E/pc.sh $n $d/DroneChirp-ECP5.kicad_pcb > /dev/null 2>&1
echo "$(date '+%F %T') gate $n: $(tail -2 $E/out/pc_$n.txt | head -1 | cut -c1-200)" >> $E/progress.txt
