#!/bin/bash
# run_ties.sh (step 6 part 2, ECP5 layout agent 25, 2026-12-19): apply_ties.py on p3e, e13i, s6 into ept/boards/, the
# placement gate's DRC on each (chk/pc.sh, kicad-cli through chk/AppRunG, one at a time), gatecmp and drcsum vs each
# board's own DRC
echo $$ > /home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e19/ept/run_ties.pid
E=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e19/ept; A=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s
C=$A/e19/chk; OK=/home/jason/pcbs/DroneChirp-TXR/build/rc3/cores_ok.sh
PY="$HOME/.local/kicad10/AppDir/AppRun python3.11"
SPY="env -u PYTHONHOME -u PYTHONPATH python3"
mkdir -p $E/boards $E/out
for pair in p3e:$A/e16/runs/p3e e13i:$A/e13i/runs/plan s6:$A/e12/camp/build/campaign/e12/s6; do
  n=${pair%%:*}; src=${pair#*:}
  until bash $OK 4 > /dev/null; do sleep 30; done
  env PYTHONDONTWRITEBYTECODE=1 DRONECHIRP_PLACEMENT=$E/tree/hardware/placement.json DRONECHIRP_LAYERS=8 \
      nice -n 19 ionice -c3 $PY $E/apply_ties.py $src $E/boards/$n > $E/out/apply_$n.txt 2>&1; x=$?
  echo "apply_ties $n exit $x" >> $E/out/apply_$n.txt
done
for n in p3e e13i s6; do
  until bash $OK 4 > /dev/null; do sleep 30; done
  nice -n 19 ionice -c3 bash $C/pc.sh ep_$n $E/boards/$n/DroneChirp-ECP5.kicad_pcb 23; x=$?
  echo "pc.sh ep_$n exit $x"
done
B="37.48,148.83,58.53,170.34;90.33,148.83,111.03,170.34"
$SPY $C/gatecmp.py $A/e16/boards/p3e/drc.json $C/boards/ep_p3e/drc.json > $E/out/gatecmp_p3e_vs_p3e.txt 2>&1
$SPY $C/gatecmp.py $A/e16/boards/base/drc.json $C/boards/ep_p3e/drc.json --boxes "$B" > $E/out/gatecmp_p3e_vs_base.txt 2>&1
$SPY $C/gatecmp.py $A/e16/boards/base/drc.json $C/boards/ep_e13i/drc.json > $E/out/gatecmp_e13i.txt 2>&1
$SPY $C/gatecmp.py $C/boards/s6_orig/drc.json $C/boards/ep_s6/drc.json > $E/out/gatecmp_s6.txt 2>&1
$SPY $A/e19/graze/drcsum.py $A/e16/boards/p3e/drc.json $C/boards/ep_p3e/drc.json > $E/out/drcsum_p3e.txt 2>&1
$SPY $A/e19/graze/drcsum.py $A/e16/boards/base/drc.json $C/boards/ep_e13i/drc.json > $E/out/drcsum_e13i.txt 2>&1
$SPY $A/e19/graze/drcsum.py $C/boards/s6_orig/drc.json $C/boards/ep_s6/drc.json > $E/out/drcsum_s6.txt 2>&1
echo DONE
