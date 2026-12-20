#!/bin/bash
# run_ta2.sh (E21 (a): run_ta.sh's part 2 alone, the env fixed: -u before the assignments)
# run_ta.sh (E21 (a), ECP5 layout agent 25, 2026-12-19): the identity checks of e21a_pairs_apart_log.patch (the pairs log,
# "ends apart on the pair grid"), on e21/ta = e20/stack (the five accepted patches) + (a); its diff is ta_series.patch.
# 1) the flag-off plan build (e13i's environment, seed 4, every flag unset) against e13i/runs/plan (cmp_items, 14,149).
# 2) a routed build of the same tree, parked at the coupled pass (DRONECHIRP_PAIR_SERVER=e21/psrv): psrv/n_new.req runs
#    the pass with the tree's pairs.py, psrv/o_old.req with e20/stack's (psrv_cmp.py exec's it over the module); each
#    dumps every router item and the grids' md5s after the pass (out/dump_new.txt, out/dump_old.txt).  psrv/stop ends it.
set -u
I=$(cd "$(dirname "$0")" && pwd); T=$I/ta; d=$I/runs/ta_off; d2=$I/runs/ta_psrv; S=$I/psrv; A=$I/..
PATCH=$I/patches/ta_series.patch
echo $$ > $I/run_ta2.pid
mkdir -p $I/logs $I/out
log() { echo "$(date '+%F %T') $*" >> $I/logs/progress.txt; }
[ -e "$d2" ] && { log "ta: $d2 exists"; exit 1; }
mkdir -p "$d2" "$S"
cd "$T"
[ "$(git rev-parse --show-toplevel)" = "$(pwd -P)" ] || { log "ta: not its own git root"; exit 1; }
git diff | cmp -s - $PATCH || { log "ta: the tree's diff is not ta_series.patch"; exit 1; }
log "ta: tree = 0207c6e + stack + (a): $(md5sum < $PATCH | cut -c1-8); symlinks $(find "$T" -type l | wc -l); pairs.py $(md5sum < gen/pairs.py | cut -c1-8)"
ENV0="-u DRONECHIRP_GRAZE_REPAIR -u DRONECHIRP_FAST_GAP -u DRONECHIRP_FAST_GAP_FB -u DRONECHIRP_FAST_GAP_ESC
 -u DRONECHIRP_FAST_GAP_EXEMPT -u DRONECHIRP_P26_TIE_JOIN -u DRONECHIRP_EP_VIAS4 -u DRONECHIRP_EP_SAMENET
 -u DRONECHIRP_EP_TOPUP -u DRONECHIRP_E20_DUMP -u DRONECHIRP_COUPLED_MAP -u DRONECHIRP_LANES_SERVER -u DRONECHIRP_COUPLED_DEBUG
 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$I
 KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG
 KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad
 COSTASLINK_IN2_COST=1.6 DRONECHIRP_EXIT_LAYERS=F DRONECHIRP_HW_FROZEN=$T/build/frozen_hw_rp18
 DRONECHIRP_PAD_VIAS_ALL=1 DRONECHIRP_POWER_CLASS=1 DRONECHIRP_SMALL_VIAS=sig,bb DRONECHIRP_GND_FINAL=1
 DRONECHIRP_PAIR_ROUTER=pairs DRONECHIRP_PLACEMENT=$T/hardware/placement.json DRONECHIRP_PAD_VIAS=1
 COSTASLINK_ROUTE_SEED=4 DRONECHIRP_REPAIR_S=600 DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json"
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 2 >> $d2/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
log "ta: start the routed build, parks at the coupled pass"
t0=$(date +%s)
env -u DRONECHIRP_TRIAL $ENV0 DRONECHIRP_OUT=$d2 DRONECHIRP_PAIR_SERVER=$S \
    nice -n 19 ionice -c3 python3 gen/board.py > $d2/log.txt 2>&1 < /dev/null
x=$?; log "ta: the routed build ended rc=$x after $(( $(date +%s) - t0 )) s (psrv/stop or an error)"
