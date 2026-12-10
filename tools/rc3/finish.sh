#!/bin/bash
# finish.sh TAG BOARD [STEPS] -- (Pod layout agent 19, 2026-12-09) RC3's finish on a closed board, in the coordinator's
# order (DECISIONS.md RC3, "The bar RC3's finish must reach"; LAYOUT.md agent 18's "Next" item 5), each step's board
# kept in build/rc3/finish/TAG/ as N_step/DroneChirp-TXR.kicad_pcb with its .kicad_pro/.kicad_dru, and its log beside.
# STEPS (default all): ends,tune,tp,islands,pll,stitch,fence,grow,fix  -- the copper steps, each on the previous one's board:
#   tune     tools/rc3/retune.py (agent 20): gen/tune's pair and lane matching again, now that RX0 can be followed
#            (dry_z2: RX0 -6.0 -> -0.0 ps, loopback 0 + RX0 -5.6 -> +0.3, lane match 0.1 ps [0.0, 3.5])
#   pll      tools/rc3/widen_net.py +3V3_PLL (agent 20; DECISIONS.md "+3V3_PLL's 1 % drop: copper first"): the feed's
#            tracks of 0.25 mm or more on the four routing layers widened to 1.6 ... 0.4 mm where KiCad's DRC allows,
#            fine-pitch pins kept narrow (on z2's board 1.158 % -> 0.897 %, DRC clean)
#   ends     tools/rc3/join_ends.py (agent 20): near-miss track ends of one net joined by a jog (RX0_P, P2C_CLK_N:
#            pair_skew's walker parts them; the coordinator's ruling in place of lane_ends.patch)
#   tp       tools/rc3/move_part.py TP424 within 9.5 mm of TP414 and TP413 (checks.py tp_ground)
#   islands  tools/rc3/gnd_islands.py (a ground via for every GND piece apart from the main one)
#   stitch   tools/rc3/stitch_rc3.py, every step (ep, pour, lanes, ret, shunt, edge, fast, grid, pads, tp)
#   fence    tools/rc3/fence_vias.py (checks.py fence_density: ground fence vias along the failing RF nets' outer runs at
#            1.2 mm a side; the coordinator, "Agent 20's two follow-ups"); it exits 1 if a net comes apart: the finish stops
#   grow     tools/rc3/grow_vias.py (power_vias)
#   fix      tools/rc3/fix_vias.py (helper a21h, 2026-12-10): power_vias and fast_return items checks.py still lists, a
#            second via / grown or nudged via / ground return via each, router-only shoves, KiCad's DRC the judge; its
#            --plan board is the closed board's own plan test (FIX_PLAN, default build/rc3/runs/pb12/rails.kicad_pcb,
#            g8b's; g9's plan test when the board is on g9). On dry_z2: power_vias 95 -> 63, fast_return 42 -> 39
# then the gates on the last board: tools/rc3/gates.sh LAST_BOARD build/rc3/finish/TAG/gates (since 2026-12-09; the
#   block that was here moved there): kicad_pieces (refilled), checks.py, clk_clear, analog_ref, mask_dams, anchor_check
#   (TP424 allowed), rules_check's JLC rows, sim/pair_skew.py, sim/pi (pi_post.sh: DC, PDN, jitter, cavities),
#   heater_tj.sh, thermal_gate.sh, and the RC3_PLAN section 7 gates it adds; each tool's exit code read, a tool error an
#   "ERROR gate: reason" line.  build/rc3/finish/TAG/gates.txt is gates.sh's gates.txt under this run's first line.
# Exit: gates.sh's (0 every gate passed, 1 a gate FAILed, 2 a tool error); 2 also when a step wrote no board.
# Niced; run it in its own process group (setsid) and record the PGID.  Nothing is installed into hardware/.
set -u
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); cd "$M"
T=$1; B0=$(readlink -f "$2"); STEPS=${3:-ends,tune,tp,islands,pll,stitch,fence,grow,fix}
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
    ends) stage ends; nice -n 15 $KP tools/rc3/join_ends.py $prev $S/$N.kicad_pcb > $S/log.txt 2>&1 || {
          echo "finish.sh: join_ends grew KiCad's unconnected count (see $S/log.txt)"; exit 2; };;
    tune) stage tune; nice -n 15 $KP tools/rc3/retune.py $prev $S/$N.kicad_pcb > $S/log.txt 2>&1 || {
          echo "finish.sh: retune grew KiCad's unconnected count (see $S/log.txt)"; exit 2; };;
    tp) stage tp; nice -n 15 python3 tools/rc3/move_part.py $prev $S/$N.kicad_pcb TP424 --within TP414:9.5,TP413:9.5 \
          --near 43.5,33.5 > $S/log.txt 2>&1;;
    islands) stage islands; nice -n 15 python3 tools/rc3/gnd_islands.py $prev $S/$N.kicad_pcb > $S/log.txt 2>&1;;
    pll) stage pll; nice -n 15 $KP tools/rc3/widen_net.py $prev $S/$N.kicad_pcb +3V3_PLL --layers F.Cu,B.Cu,In2.Cu,In3.Cu \
          --min 0.25 --widths 1.6,1.4,1.2,1.0,0.8,0.6,0.5,0.4 --chunk 1.0 --rounds 8 > $S/log.txt 2>&1 || {
          echo "finish.sh: widen_net grew KiCad's unconnected count (see $S/log.txt)"; exit 2; };;
    stitch) stage stitch; nice -n 15 $KP tools/rc3/stitch_rc3.py $prev $S/$N.kicad_pcb > $S/log.txt 2>&1;;
    fence) stage fence; nice -n 15 $KP tools/rc3/fence_vias.py $prev $S/$N.kicad_pcb > $S/log.txt 2>&1 || {
             echo "finish.sh: fence_vias left more nets in pieces (see $S/log.txt): stopped"; exit 2; };;
    grow) stage grow; nice -n 15 $KP tools/rc3/grow_vias.py $prev $S/$N.kicad_pcb > $S/log.txt 2>&1;;
    fix) stage fix; nice -n 15 $KP tools/rc3/fix_vias.py $prev $S/$N.kicad_pcb --plan ${FIX_PLAN:-$M/build/rc3/runs/pb12/rails.kicad_pcb} \
          > $S/log.txt 2>&1 || { echo "finish.sh: fix_vias grew KiCad's unconnected count (see $S/log.txt)"; exit 2; };;
    *) echo "finish.sh: unknown step $st"; exit 2;;
  esac
  [ -f $S/$N.kicad_pcb ] || { echo "finish.sh: step $st wrote no board (see $S/log.txt)"; exit 2; }
  echo "$st: $(md5sum < $S/$N.kicad_pcb | cut -c1-12) $(tail -2 $S/log.txt | tr '\n' ' ' | cut -c1-200)"
  prev=$S/$N.kicad_pcb
done
B=$prev; G=$D/gates
bash tools/rc3/gates.sh $B $G tools/rc3/placement_rc3_9e.json; grc=$?
{ echo "finish $T on $(md5sum < $B | cut -c1-12) $B"; tail -n +2 $G/gates.txt 2>/dev/null || echo "ERROR gates.sh: wrote no gates.txt (exit $grc)"; } > $D/gates.txt
echo "finish $T done: $D/gates.txt (gates.sh exit $grc)"
exit $grc
