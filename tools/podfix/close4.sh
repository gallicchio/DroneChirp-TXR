#!/bin/bash
# close4.sh BOARD OUTDIR "SPECS" "PRE" [POST ...] -- (Pod fix agent 5) the post-pass end to end, single thread:
#   1. close4_apply.py BOARD (no paths) OUTDIR/pre.kicad_pcb PRE: the schematic's edits first (--swap, --remove,
#      --drop-net, --renet, --sync-values), so the search sees the board as it will be;
#   2. close4_dump.py, then close4.py on it with SPECS (close4.py's NET[=W][@box][~soft][%wp][!walls][#opts] syntax);
#   3. close4_apply.py OUTDIR/pre.kicad_pcb paths OUTDIR/DroneChirp-TXR.kicad_pcb POST (e.g. --restore NET=REF);
#   4. tools/podfix/parity.sh on the result (DRC with schematic parity against the main tree's sheets).
# Writes OUTDIR/{pre.kicad_pcb, geom.json, paths.json, close4.log, DroneChirp-TXR.kicad_pcb (+ .kicad_pro/.kicad_dru)}.
set -e
B=$(readlink -f $1); O=$2; SPEC=$3; PRE=$4; shift 4
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); SC=$M/tools/podfix
KP="$HOME/.local/kicad10/AppDir/AppRun python3.11"; PY=~/.local/micromamba/envs/em/bin/python
mkdir -p $O; O=$(readlink -f $O); cd $M
echo '{"add": [], "rip": []}' > $O/none.json
{
  echo "== close4.sh $B -> $O ($(date +%H:%M)); md5 $(md5sum < $B | cut -c1-12)"
  $KP $SC/close4_apply.py $B $O/none.json $O/pre.kicad_pcb $PRE 2>&1 | grep -v "swig\|Debug"
  $KP $SC/close4_dump.py $O/pre.kicad_pcb $O/geom.json 2>&1 | grep -v "swig\|Debug"
  OMP_NUM_THREADS=1 nice -n 5 $PY -u $SC/close4.py $O/geom.json $O/paths.json $SPEC 2>&1 | grep -v "Deprecation\|interpolate("
  $KP $SC/close4_apply.py $O/pre.kicad_pcb $O/paths.json $O/DroneChirp-TXR.kicad_pcb "$@" 2>&1 | grep -v "swig\|Debug"
  bash $SC/parity.sh $O/DroneChirp-TXR.kicad_pcb $(basename $O)
  echo "== done ($(date +%H:%M)); md5 $(md5sum < $O/DroneChirp-TXR.kicad_pcb | cut -c1-12)"
} > $O/close4.log 2>&1
tail -20 $O/close4.log
