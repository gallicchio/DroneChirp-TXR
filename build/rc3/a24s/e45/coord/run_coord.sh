#!/bin/bash
# Coordinator's own identity check of E5 (2026-12-18): a fresh git archive of ECP5 4d3cd1d (gen, tools) with both
# patches applied (coord/tree), tidy run by agent 24's tidy_run.py (KiCad ids seeded): q6h flags off must give
# 25218aa5 (today's tidy), sv30tw flags on must give 481c565c (the agent's flags-on board).  One at a time, nice 19.
E=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/e45; C=$E/coord; E5=$E/e5; RC=$C/rc.txt
R=$HOME/.local/kicad10/AppDir/AppRun
OK=$HOME/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh
waitcores() { until bash $OK $1 > /dev/null 2>&1; do timeout 30 tail -f /dev/null; done; }
stage() { mkdir -p $C/out/$1; s=$2; [ $s = sv30tw ] && s=sv30; cp -p $E5/in/$s/DroneChirp-ECP5.kicad_pro $E5/in/$s/DroneChirp-ECP5.kicad_dru $C/out/$1/; }
run() { n=$1; i=$2; shift 2; stage $n $i; waitcores 4
  env -u DRONECHIRP_TIDY_DEDUP -u DRONECHIRP_TIDY_JOIN -u DRONECHIRP_TIDY_GUARD "$@" nice -n 19 ionice -c3 $R python3.11 \
      $E5/tidy_run.py $C/tree/gen $E5/in/$i/DroneChirp-ECP5.kicad_pcb $C/out/$n/DroneChirp-ECP5.kicad_pcb > $C/out/$n/tidy.log 2>&1
  x=$?; echo "tidy $n rc=$x $(md5sum < $C/out/$n/DroneChirp-ECP5.kicad_pcb | cut -c1-8)" >> $RC; }
run q_off q6h
run tw_on sv30tw DRONECHIRP_TIDY_DEDUP=1 DRONECHIRP_TIDY_JOIN=1 DRONECHIRP_TIDY_GUARD=1
echo "done $(date +%H:%M:%S)" >> $RC
