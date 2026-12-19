#!/bin/bash
# E15 copy (pod agent 24) of agent 23f's e12/measure_seed.sh: measure one routed board in the e15 bt tree, as E8's measure_seed.sh: route_kicad_pieces (--router;
# --base = BASE pieces JSON) and four.py, pinned to the campaign's slice (kicad-cli through AppRunG).
#   measure_seed.sh NAME BOARD_DIR BASE_PIECES_JSON|-        ("-": no --base, for the plan's own pieces)
E=$(cd "$(dirname "$0")" && pwd); T=$E/bt/DroneChirp-ECP5; m=$E/m/$1; d=$(readlink -f $2); mkdir -p $m
bp=-; [ "$3" != "-" ] && bp=$(readlink -f $3)    # (resolved before the cd below)
export KICAD_APPRUN=$E/AppRunG KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad PYTHONDONTWRITEBYTECODE=1 FG_SLICE=${FG_SLICE:-21,22,23}
export GIT_CEILING_DIRECTORIES=$E OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1
B=$d/DroneChirp-ECP5.kicad_pcb; cd $T
md5sum $B > $m/board_md5.txt
if [ "$bp" = "-" ]; then base=(); else base=(--base "$bp"); fi
if [ -f $d/route_report.json ]; then rr=(--router $d/route_report.json); else rr=(); fi
nice -n 19 ionice -c3 taskset -c $FG_SLICE env -u PYTHONHOME -u PYTHONPATH python3 tools/route_kicad_pieces.py $B "${rr[@]}" --json $m/pieces.json "${base[@]}" > $m/pieces.txt 2>&1
x=$?; echo "$(date +%T) $1 pieces rc=$x" >> $m/rc.txt
nice -n 19 taskset -c $FG_SLICE env -u PYTHONHOME -u PYTHONPATH python3 $E/four.py $m/pieces.json $B $d/log.txt > $m/four.txt 2>&1
x=$?; echo "$(date +%T) $1 four rc=$x" >> $m/rc.txt
