#!/bin/bash
# measure_all.sh (E15 seed check, pod agent 24; agent 23f's e12/measure_all.sh, the same steps): as each seed is gated
# (campaign.log "gated e15/sN"), measure it (measure_seed.sh against the plan e13p's pieces, as the batch) and collect
# it (collect.sh -> out/collect_sN.txt).  nice 19 on the campaign's slice 21,22,23.
E=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e15; C=$E/bt/DroneChirp-ECP5/build/campaign/e15/campaign.log
export FG_SLICE=21,22,23 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
echo "$(date '+%F %T') measure_all start (pgid $(ps -o pgid= $$ | tr -d ' '))" >> $E/logs/progress.txt
left="4 5 6"
while [ -n "$left" ]; do
  next=""
  for s in $left; do
    if ! grep -q "gated e15/s$s:" $C 2>/dev/null; then next="$next $s"; continue; fi
    cd $E || exit 1
    nice -n 19 bash $E/measure_seed.sh s$s $E/bt/DroneChirp-ECP5/build/campaign/e15/s$s $E/m/e13p/pieces.json
    nice -n 19 bash $E/collect.sh $s > $E/out/collect_s$s.txt 2>&1
    x=$?; echo "$(date '+%F %T') measured s$s (collect rc=$x): $(grep -h 'nets in pieces' $E/out/collect_s$s.txt | head -1)" >> $E/logs/progress.txt
  done
  left=$next; [ -n "$left" ] && sleep 60
done
echo "$(date '+%F %T') measure_all done" >> $E/logs/progress.txt
