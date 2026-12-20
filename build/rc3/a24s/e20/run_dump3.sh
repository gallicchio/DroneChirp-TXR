#!/bin/bash
# run_dump3.sh (E20 diag v3, over the v2 patch (other-net test on every paddle try under EP_SAMENET): also records, per via, the other nets' copper it meets at that point;, ECP5 layout agent 25, 2026-12-19): the plan build of e20/dtree (0207c6e + e20_ep_samenet_v2.patch
# + e20_diag_dump3.patch), flags off (DRONECHIRP_EP_VIAS4 and DRONECHIRP_EP_SAMENET unset: e13i's environment, seed 4),
# up to ep_vias only: routes._e20_dump writes the four modes' paddle vias and every paddle cell's ban to the json, then
# the build exits (no board).  The GND pads' bans are marked 2 (truth unchanged), so the state is e13i's.
set -u
I=$(cd "$(dirname "$0")" && pwd); T=$I/dtree; d=$I/runs/dump3; A=$I/..
echo $$ > $I/run_dump3.pid
log() { echo "$(date '+%F %T') $*" >> $I/logs/progress.txt; }
[ -e "$d" ] && { log "dump3: $d exists"; exit 1; }
mkdir -p "$d"
cd "$T"
[ "$(git rev-parse --show-toplevel)" = "$(pwd -P)" ] || { log "dump3: not its own git root"; exit 1; }
cat $I/patches/e20_ep_samenet_v2.patch > /dev/null
git diff | cmp -s - $I/patches/e20_diag_dump3.patch || { log "dump3: the tree's diff is not the diag patch"; exit 1; }
log "dump3: tree = 0207c6e + diag patch $(md5sum < $I/patches/e20_diag_dump3.patch | cut -c1-8) (includes the draft $(md5sum < $I/patches/e20_ep_samenet_v2.patch | cut -c1-8)); symlinks $(find "$T" -type l | wc -l)"
until bash $HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh 2 >> $d/cores_ok.txt 2>&1; do timeout 60 tail -f /dev/null; done
log "dump3: start (pgid $(ps -o pgid= $$ | tr -d ' '))"
t0=$(date +%s)
env -u DRONECHIRP_GRAZE_REPAIR -u DRONECHIRP_FAST_GAP -u DRONECHIRP_FAST_GAP_FB -u DRONECHIRP_FAST_GAP_ESC \
    -u DRONECHIRP_EP_VIAS4 -u DRONECHIRP_EP_SAMENET -u DRONECHIRP_P26_TIE_JOIN \
    DRONECHIRP_E20_DUMP=$d/e20_dump.json \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 MPLBACKEND=Agg GIT_CEILING_DIRECTORIES=$I \
    KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG \
    KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad \
    COSTASLINK_IN2_COST=1.6 DRONECHIRP_EXIT_LAYERS=F DRONECHIRP_HW_FROZEN=$T/build/frozen_hw_rp18 \
    DRONECHIRP_PAD_VIAS_ALL=1 DRONECHIRP_POWER_CLASS=1 DRONECHIRP_SMALL_VIAS=sig,bb DRONECHIRP_GND_FINAL=1 \
    DRONECHIRP_PAIR_ROUTER=pairs DRONECHIRP_PLACEMENT=$T/hardware/placement.json DRONECHIRP_PAD_VIAS=1 \
    COSTASLINK_ROUTE_SEED=4 DRONECHIRP_REPAIR_S=600 DRONECHIRP_OUT=$d DRONECHIRP_STAMPS=$d/stamps \
    DRONECHIRP_RAILS_PLANNED=1 DRONECHIRP_IN4_PLAN=$T/gen/in4_plan_v6.json DRONECHIRP_TRIAL=NONE \
    nice -n 19 ionice -c3 python3 gen/board.py --planned > $d/log.txt 2>&1 < /dev/null
x=$?; log "dump3: end rc=$x $(( $(date +%s) - t0 )) s; json $(ls -la $d/e20_dump.json 2>/dev/null | awk '{print $5}') bytes; $(grep -c 'E20 MODE' $d/log.txt) mode lines"
