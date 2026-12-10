#!/bin/bash
# finish.sh TAG BOARD [STEPS] -- (Pod layout agent 19, 2026-12-09) RC3's finish on a closed board, in the coordinator's
# order (DECISIONS.md RC3, "The bar RC3's finish must reach"; LAYOUT.md agent 18's "Next" item 5), each step's board
# kept in build/rc3/finish/TAG/ as N_step/DroneChirp-TXR.kicad_pcb with its .kicad_pro/.kicad_dru, and its log beside.
# STEPS (default all): tp,islands,stitch,grow  -- the copper steps, each on the previous one's board:
#   tp       tools/rc3/move_part.py TP424 within 9.5 mm of TP414 and TP413 (checks.py tp_ground)
#   islands  tools/rc3/gnd_islands.py (a ground via for every GND piece apart from the main one)
#   stitch   tools/rc3/stitch_rc3.py, every step (ep, pour, lanes, ret, shunt, edge, fast, grid, pads, tp)
#   grow     tools/rc3/grow_vias.py (power_vias)
# then the gates on the last board, each into its own log (gates.txt sums the verdict lines):
#   kicad_pieces (refilled), checks.py, clk_clear, analog_ref, mask_dams, anchor_check (TP424 allowed), rules_check's
#   JLC rows, sim/pair_skew.py, sim/pi (pi_post.sh: DC, PDN, jitter, cavities), heater_tj.sh, thermal_gate.sh.
# Niced; run it in its own process group (setsid) and record the PGID.  Nothing is installed into hardware/.
set -u
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); cd "$M"
T=$1; B0=$(readlink -f "$2"); STEPS=${3:-tp,islands,stitch,grow}
D=$M/build/rc3/finish/$T; mkdir -p $D
KP=$(python3 -c "import sys; sys.path.insert(0, 'tools'); import kienv; print(' '.join(kienv.python()))")
export DRONECHIRP_REV=rc3
N=DroneChirp-TXR
prev=$B0; i=0
stage() {   # stage NAME: a fresh directory with the previous board's rules beside it
  i=$((i + 1)); S=$D/${i}_$1; mkdir -p $S
  for e in kicad_pro kicad_dru; do cp "${prev%.kicad_pcb}.$e" $S/$N.$e 2>/dev/null; done
  mkdir -p $S/checks; cp "$(dirname $prev)/checks/netlist.net" $S/checks/ 2>/dev/null || cp $(dirname $B0)/checks/netlist.net $S/checks/
}
for st in ${STEPS//,/ }; do
  case $st in
    tp) stage tp; nice -n 15 python3 tools/rc3/move_part.py $prev $S/$N.kicad_pcb TP424 --within TP414:9.5,TP413:9.5 \
          --near 43.5,33.5 > $S/log.txt 2>&1;;
    islands) stage islands; nice -n 15 python3 tools/rc3/gnd_islands.py $prev $S/$N.kicad_pcb > $S/log.txt 2>&1;;
    stitch) stage stitch; nice -n 15 $KP tools/rc3/stitch_rc3.py $prev $S/$N.kicad_pcb > $S/log.txt 2>&1;;
    grow) stage grow; nice -n 15 $KP tools/rc3/grow_vias.py $prev $S/$N.kicad_pcb > $S/log.txt 2>&1;;
    *) echo "finish.sh: unknown step $st"; exit 2;;
  esac
  [ -f $S/$N.kicad_pcb ] || { echo "finish.sh: step $st wrote no board (see $S/log.txt)"; exit 1; }
  echo "$st: $(md5sum < $S/$N.kicad_pcb | cut -c1-12) $(tail -2 $S/log.txt | tr '\n' ' ' | cut -c1-200)"
  prev=$S/$N.kicad_pcb
done
B=$prev; G=$D/gates; mkdir -p $G
NL=$(dirname $B)/checks/netlist.net
python3 tools/rc3/kicad_pieces.py $B --refill --json $G/pieces.json > $G/pieces.txt 2>&1
python3 sim/pair_skew.py --board $B --out $G/pair_skew.json > $G/pair_skew.txt 2>&1
python3 tools/rc3/checks.py $B --netlist $NL --pair-skew $G/pair_skew.json --json $G/checks.json > $G/checks.txt 2>&1
python3 tools/rc3/clk_clear.py $B --json $G/clk.json > $G/clk.txt 2>&1
python3 tools/rc3/analog_ref.py $B --json $G/analog.json > $G/analog.txt 2>&1
python3 tools/rc3/mask_dams.py $B --json $G/mask.json > $G/mask.txt 2>&1
python3 tools/rc3/anchor_check.py $B tools/rc3/placement_rc3_9e.json --allow "TP424:moved by the finish (tp_ground)" > $G/anchor.txt 2>&1
python3 tools/rules_check.py $B --name DroneChirp-TXR --netlist $NL --only spacing_3w,acid_trap,stitch,in5_split,drill_ar \
    --json $G/jlc.json --cache $M/build/rc3/gates/rc_cache > $G/jlc.txt 2>&1
nice -n 15 bash tools/podfix/pi_post.sh $B rc3_fin_$T > $G/pi.txt 2>&1
nice -n 15 bash tools/podfix/heater_tj.sh $B $G/tj "" tools/rc3/placement_rc3_9e.json > $G/tj.txt 2>&1
nice -n 15 bash tools/podfix/thermal_gate.sh $B $G/therm "" tools/rc3/placement_rc3_9e.json > $G/therm.txt 2>&1
{
  echo "finish $T on $(md5sum < $B | cut -c1-12) $B"
  head -1 $G/pieces.txt
  grep -E "^(PASS|FAIL|info) " $G/checks.txt | cut -c1-200
  for f in clk analog mask anchor; do tail -1 $G/$f.txt | cut -c1-200; done
  grep -E "^[a-z_0-9]+ +(PASS|FAIL|info)" $G/jlc.txt | cut -c1-200
  grep -iE "lane match|over the limit" $G/pair_skew.txt | cut -c1-200
  grep -E "limit|IPC" build/pi/dc_pod_rc3_fin_$T.log 2>/dev/null | cut -c1-200
  grep -E "FAIL" build/pi/pdn_pod_rc3_fin_$T.log 2>/dev/null | cut -c1-160
  grep -E "gate.*(PASS|FAIL)" $G/tj.txt | cut -c1-200
  grep -E "^GATE" $G/therm.txt | cut -c1-200
} > $D/gates.txt
echo "finish $T done: $D/gates.txt"
