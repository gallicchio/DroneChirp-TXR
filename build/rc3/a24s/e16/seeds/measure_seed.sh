#!/bin/bash
# measure_seed.sh SEED (E16 test 5, pod agent 24; e15/measure_seed.sh's copy, measured the same way as the batch):
# (SEED_DIR / MNAME override the seed's directory and the m/ name, for the pipeline's check on the batch's own seeds)
# route_kicad_pieces (--router, --base = e13p's plan pieces, as the batch's collect) and four.py on sde17's e16t5/sSEED.
E=$(cd "$(dirname "$0")/.." && pwd); T=$E/sde17/DroneChirp-ECP5; s=$1; m=$E/m/${MNAME:-t5s$s}; d=${SEED_DIR:-$T/build/campaign/e16t5/s$s}; mkdir -p $m
export KICAD_APPRUN=$E/AppRunG KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad PYTHONDONTWRITEBYTECODE=1 FG_SLICE=${FG_SLICE:-22,23,25}
export GIT_CEILING_DIRECTORIES=$E OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
B=$d/DroneChirp-ECP5.kicad_pcb; cd $T
md5sum $B > $m/board_md5.txt
nice -n 19 ionice -c3 taskset -c $FG_SLICE env -u PYTHONHOME -u PYTHONPATH python3 tools/route_kicad_pieces.py $B --router $d/route_report.json --json $m/pieces.json --base $E/m/e13p/pieces.json > $m/pieces.txt 2>&1
x=$?; echo "$(date +%T) ${MNAME:-t5s$s} pieces rc=$x" >> $m/rc.txt
nice -n 19 taskset -c $FG_SLICE env -u PYTHONHOME -u PYTHONPATH python3 $E/seeds/four.py $m/pieces.json $B $d/log.txt > $m/four.txt 2>&1
x=$?; echo "$(date +%T) ${MNAME:-t5s$s} four rc=$x" >> $m/rc.txt
