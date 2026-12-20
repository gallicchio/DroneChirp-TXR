#!/bin/bash
# run_topup2.sh (E20b, eptopup with the TOUCH rule (lands grazing GND pads / ties refused), ECP5 layout agent 25, 2026-12-19): gen/eptopup.py (e20/tree) offline on p3e, e13i, s6 and the P26
# tie join's flag-on plan (ept/runs/plan_on: the two together on U103), into boards/ (topup_apply.py: top-up, zones
# filled again, saved with the run's .kicad_pro / .kicad_dru); epaudit before / after; the placement gate's DRC
# (e19/chk/pc.sh, kicad-cli through chk/AppRunG, one at a time); gatecmp and drcsum against each source's own DRC.
I=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e20; A=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s
C=$A/e19/chk; OK=/home/jason/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh
PY="$HOME/.local/kicad10/AppDir/AppRun python3.11"
SPY="env -u PYTHONHOME -u PYTHONPATH python3"
echo $$ > $I/run_topup2.pid
log() { echo "$(date '+%F %T') $*" >> $I/logs/progress.txt; }
mkdir -p $I/boards2 $I/out/topup2
log "topup2: start (pgid $(ps -o pgid= $$ | tr -d ' ')); eptopup.py $(md5sum < $I/tree/gen/eptopup.py | cut -c1-8)"
PAIRS="p3e:$A/e16/runs/p3e:$A/e16/boards/p3e e13i:$A/e13i/runs/plan:$A/e16/boards/base s6:$A/e12/camp/build/campaign/e12/s6:$C/boards/s6_orig p26on:$A/e19/ept/runs/plan_on:$C/boards/ep_on"
for t in $PAIRS; do
  n=${t%%:*}; r=${t#*:}; src=${r%%:*}; base=${r#*:}
  until bash $OK 4 > /dev/null; do timeout 30 tail -f /dev/null; done
  env PYTHONDONTWRITEBYTECODE=1 nice -n 19 ionice -c3 $PY $I/topup_apply.py $src $I/boards2/$n > $I/out/topup2/apply_$n.txt 2>&1; x=$?
  log "topup2: apply $n exit $x; $(grep '^ep top-up' $I/out/topup2/apply_$n.txt)"
  env PYTHONDONTWRITEBYTECODE=1 nice -n 19 $PY $I/epaudit.py $src/DroneChirp-ECP5.kicad_pcb 2>&1 | grep -v "Debug\|^$" > $I/out/topup2/audit_before_$n.txt
  env PYTHONDONTWRITEBYTECODE=1 nice -n 19 $PY $I/epaudit.py $I/boards2/$n/DroneChirp-ECP5.kicad_pcb 2>&1 | grep -v "Debug\|^$" > $I/out/topup2/audit_after_$n.txt
  until bash $OK 4 > /dev/null; do timeout 30 tail -f /dev/null; done
  nice -n 19 ionice -c3 bash $C/pc.sh tu2_$n $I/boards2/$n/DroneChirp-ECP5.kicad_pcb 23 > /dev/null 2>&1; x=$?
  $SPY $C/gatecmp.py $base/drc.json $C/boards/tu2_$n/drc.json > $I/out/topup2/gatecmp_$n.txt 2>&1; g=$?
  $SPY $A/e19/graze/drcsum.py $base/drc.json $C/boards/tu2_$n/drc.json > $I/out/topup2/drcsum_$n.txt 2>&1
  log "topup2: $n pc.sh exit $x; gatecmp exit $g: $(grep -i 'new counted' $I/out/topup2/gatecmp_$n.txt | head -1); $(grep 'per net' $I/out/topup2/drcsum_$n.txt | tr '\n' ' ' | cut -c1-300)"
done
log "topup2: done"
