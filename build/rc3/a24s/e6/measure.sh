#!/bin/bash
# E6: measure one run's board: route_kicad_pieces (with the router's report), route_drc_gate, four.py.
#   measure.sh NAME [BASE_PIECES_JSON]       (kicad-cli through AppRunG: one at a time, cores_ok 4, taskset 28-31)
E=$(cd "$(dirname "$0")" && pwd); T=$E/DroneChirp-ECP5; d=$E/runs/$1; m=$d/m; mkdir -p $m
export KICAD_APPRUN=$HOME/pcbs/DroneChirp-TXR/build/rc3/a24s/rc11/fr5m/fingen/guard/AppRunG
export KICAD_SHARE=$HOME/.local/kicad10/AppDir/usr/share/kicad PYTHONDONTWRITEBYTECODE=1
B=$d/DroneChirp-ECP5.kicad_pcb; cd $T
md5sum $B > $m/board_md5.txt
base=""; [ -n "$2" ] && base="--base $2"
nice -n 19 ionice -c3 python3 tools/route_kicad_pieces.py $B --router $d/route_report.json --json $m/pieces.json $base > $m/pieces.txt 2>&1
x=$?; echo "$(date +%T) $1 pieces rc=$x" >> $m/rc.txt
nice -n 19 ionice -c3 python3 tools/route_drc_gate.py $B --json $m/gate.json > $m/gate.txt 2>&1
x=$?; echo "$(date +%T) $1 drc_gate rc=$x" >> $m/rc.txt
nice -n 19 python3 $E/four.py $m/pieces.json $B $d/log.txt > $m/four.txt 2>&1
x=$?; echo "$(date +%T) $1 four rc=$x" >> $m/rc.txt
