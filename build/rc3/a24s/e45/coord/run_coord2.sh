#!/bin/bash
# Coordinator's check of e5b (defaults on, 2026-12-18): coord/tree_on is coord/tree with e5b applied.
#   sv30tw with no DRONECHIRP_TIDY_* set must give 481c565c (agent 24's flags-on board);
#   q6h with all three set to 0 must give 25218aa5 (today's tidy).
# Starts after run_coord.sh writes its done line.  One at a time, nice 19.
E=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e45; C=$E/coord; E5=$E/e5; RC=$C/rc2.txt
R=$HOME/.local/kicad10/AppDir/AppRun
OK=$HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh
until grep -q "^done" $C/rc.txt 2>/dev/null; do timeout 30 tail -f /dev/null; done
waitcores() { until bash $OK $1 > /dev/null 2>&1; do timeout 30 tail -f /dev/null; done; }
stage() { mkdir -p $C/out2/$1; s=$2; [ $s = sv30tw ] && s=sv30; cp -p $E5/in/$s/DroneChirp-ECP5.kicad_pro $E5/in/$s/DroneChirp-ECP5.kicad_dru $C/out2/$1/; }
run() { n=$1; i=$2; shift 2; stage $n $i; waitcores 4
  env -u DRONECHIRP_TIDY_DEDUP -u DRONECHIRP_TIDY_JOIN -u DRONECHIRP_TIDY_GUARD "$@" nice -n 19 ionice -c3 $R python3.11 \
      $E5/tidy_run.py $C/tree_on/gen $E5/in/$i/DroneChirp-ECP5.kicad_pcb $C/out2/$n/DroneChirp-ECP5.kicad_pcb > $C/out2/$n/tidy.log 2>&1
  x=$?; echo "tidy $n rc=$x $(md5sum < $C/out2/$n/DroneChirp-ECP5.kicad_pcb | cut -c1-8)" >> $RC; }
run tw_default sv30tw
run q_zero q6h DRONECHIRP_TIDY_DEDUP=0 DRONECHIRP_TIDY_JOIN=0 DRONECHIRP_TIDY_GUARD=0
echo "done $(date +%H:%M:%S)" >> $RC
