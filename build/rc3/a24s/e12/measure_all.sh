#!/bin/bash
# measure_all.sh (E12/E13 campaign, agent 23f): as each seed is gated (campaign.log "gated e12/sN", i.e. its build has
# ended and route_gates.sh has run), measure it (measure_seed.sh against the plan e13p's pieces) and collect its numbers
# (collect.sh -> out/collect_sN.txt).  nice 19 on the campaign's slice.
E=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e12; C=$E/camp/build/campaign/e12/campaign.log
export FG_SLICE=24,26,27 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
echo "$(date '+%F %T') measure_all start (pgid $(ps -o pgid= $$ | tr -d ' '))" >> $E/progress.txt
left="4 5 6"
while [ -n "$left" ]; do
  next=""
  for s in $left; do
    if ! grep -q "gated e12/s$s:" $C 2>/dev/null; then next="$next $s"; continue; fi
    cd $E || exit 1
    nice -n 19 bash $E/measure_seed.sh s$s $E/camp/build/campaign/e12/s$s $E/m/e13p/pieces.json
    nice -n 19 bash $E/collect.sh $s > $E/out/collect_s$s.txt 2>&1
    x=$?; echo "$(date '+%F %T') measured s$s (collect rc=$x): $(grep -h 'nets in pieces' $E/out/collect_s$s.txt | head -1)" >> $E/progress.txt
  done
  left=$next; [ -n "$left" ] && sleep 60
done
echo "$(date '+%F %T') measure_all done" >> $E/progress.txt
