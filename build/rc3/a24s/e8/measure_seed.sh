#!/bin/bash
# E8: measure one routed board in the e8 tree: route_kicad_pieces (--router; --base = BASE pieces JSON) and four.py,
# pinned to the campaign's slice (kicad-cli through AppRunG on the same slice).
#   measure_seed.sh NAME BOARD_DIR BASE_PIECES_JSON
E=$(cd "$(dirname "$0")" && pwd); T=$E/DroneChirp-ECP5; m=$E/m/$1; d=$(readlink -f $2); mkdir -p $m
export KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG
export KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad PYTHONDONTWRITEBYTECODE=1 FG_SLICE=${FG_SLICE:-21-23}
B=$d/DroneChirp-ECP5.kicad_pcb; bp=$(readlink -f $3); cd $T
md5sum $B > $m/board_md5.txt
nice -n 19 ionice -c3 taskset -c $FG_SLICE python3 tools/route_kicad_pieces.py $B --router $d/route_report.json --json $m/pieces.json --base $bp > $m/pieces.txt 2>&1
x=$?; echo "$(date +%T) $1 pieces rc=$x" >> $m/rc.txt
nice -n 19 taskset -c $FG_SLICE python3 $E/four.py $m/pieces.json $B $d/log.txt > $m/four.txt 2>&1
x=$?; echo "$(date +%T) $1 four rc=$x" >> $m/rc.txt
