#!/bin/bash
# measure.sh NAME BOARD_DIR BASE_PIECES_JSON|- [SLICE] (E13, copied for E15 and E16, pod agent 24; E16: the e16/plan tree (0207c6e); a copy of e11/measure_seed.sh run from the e13
# plan tree): route_kicad_pieces (--router when the board has a route_report; --base BASE) and four.py, nice 19.
E=$(cd "$(dirname "$0")" && pwd); T=$E/plan/DroneChirp-ECP5; m=$E/m/$1; d=$(readlink -f $2); mkdir -p $m
bp=-; [ "$3" != "-" ] && bp=$(readlink -f $3)
export KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG
export KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad PYTHONDONTWRITEBYTECODE=1 FG_SLICE=${4:-23}
export GIT_CEILING_DIRECTORIES=$E OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
B=$d/DroneChirp-ECP5.kicad_pcb; cd $T
md5sum $B > $m/board_md5.txt
if [ "$bp" = "-" ]; then base=(); else base=(--base "$bp"); fi
if [ -f $d/route_report.json ]; then rr=(--router $d/route_report.json); else rr=(); fi
nice -n 19 ionice -c3 taskset -c $FG_SLICE env -u PYTHONHOME -u PYTHONPATH python3 tools/route_kicad_pieces.py $B "${rr[@]}" --json $m/pieces.json "${base[@]}" > $m/pieces.txt 2>&1
x=$?; echo "$(date +%T) $1 pieces rc=$x" >> $m/rc.txt
nice -n 19 taskset -c $FG_SLICE env -u PYTHONHOME -u PYTHONPATH python3 $E/four.py $m/pieces.json $B $d/log.txt > $m/four.txt 2>&1
x=$?; echo "$(date +%T) $1 four rc=$x" >> $m/rc.txt
