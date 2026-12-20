#!/bin/bash
E=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e16
export GEN_DIR=/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s/e20/stack/gen FG_SLICE=22,25
for s in 4 5 6; do
  bash $E/seeds/collect21.sh $s $E/sde17/DroneChirp-ECP5/build/campaign/e16t5/s$s t5s$s > $E/out/collect21_t5s$s.txt 2>&1
  x=$?; echo "$(date +%T) collect21 t5s$s exit $x" >> $E/out/dry21.log
done
env -u PYTHONHOME -u PYTHONPATH python3 $E/seeds/judge21.py t5s4 t5s5 t5s6 --show > $E/out/judge21_dry_t5.txt 2>&1
x=$?; echo "$(date +%T) judge21 exit $x" >> $E/out/dry21.log
