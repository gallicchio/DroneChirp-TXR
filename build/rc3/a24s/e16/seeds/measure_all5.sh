#!/bin/bash
# measure_all5.sh (E16 test 5, pod agent 24): waits for each seed's "gated e16t5/sN" line in the campaign log, then runs
# measure_seed.sh N and collect5.sh N > out/collect5_sN.txt; after the last, judge5.py > out/judge5.txt.
E=$(cd "$(dirname "$0")/.." && pwd); C=$E/sde17/DroneChirp-ECP5/build/campaign/e16t5; left="4 5 6"
export FG_SLICE=${FG_SLICE:-23,24,27}
while [ -n "$left" ]; do
  next=""
  for s in $left; do
    # only the lines since the campaign's last launch (a refused earlier launch left "gated" lines of its own)
    if awk '/: launched e16t5/{b=""} {b=b"\n"$0} END{print b}' $C/campaign.log 2>/dev/null | grep -q "gated e16t5/s$s"; then
      if [ -s $C/s$s/DroneChirp-ECP5.kicad_pcb ] && [ -s $C/s$s/route_report.json ]; then
        bash $E/seeds/measure_seed.sh $s; bash $E/seeds/collect5.sh $s > $E/out/collect5_s$s.txt 2>&1
        echo "$(date '+%F %T') t5 s$s measured and collected (collect rc $?)" >> $E/logs/progress.txt
      else
        echo "$(date '+%F %T') t5 s$s gated with no board: NOT measured ($(tail -1 $C/s$s/log.txt | cut -c1-120))" >> $E/logs/progress.txt
      fi
    else next="$next $s"; fi
  done
  left=$(echo $next); [ -n "$left" ] && timeout 120 tail -f /dev/null
done
env -u PYTHONHOME -u PYTHONPATH python3 $E/seeds/judge5.py > $E/out/judge5.txt 2>&1; x=$?
echo "$(date '+%F %T') t5 judge5 exit $x" >> $E/logs/progress.txt
