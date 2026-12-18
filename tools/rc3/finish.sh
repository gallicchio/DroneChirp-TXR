#!/bin/bash
# finish.sh TAG BOARD [STEPS] -- (Pod layout agent 19, 2026-12-09) RC3's finish on a closed board, in the coordinator's
# order (DECISIONS.md RC3, "The bar RC3's finish must reach"; LAYOUT.md agent 18's "Next" item 5), each step's board
# kept in build/rc3/finish/TAG/ as N_step/DroneChirp-TXR.kicad_pcb with its .kicad_pro/.kicad_dru, and its log beside.
# STEPS (default all): ends,kelvin,tune,tp,islands,pll,cml,spread,stitch,fence,grow,fix,split,cav,clean,fields  -- each on the previous one's board:
#   kelvin   (the coordinator, 2026-12-11) tools/rc3/kelvin_fix.py, only for a Kelvin tap checks.py's kelvin fails (R295 on
#            U201.12, R395 on U301.12): the plan's (FIX_PLAN) feed copper near that pin put back and the router's inner
#            stub into the plane deleted, kept only if KiCad's nets in pieces and clearance items do not grow
#            (a24_zt8a: R395 FAIL -> PASS, +2V5_CML whole, 3 -> 3 nets in pieces, clearance 1 -> 1)
#   tune     tools/rc3/retune.py (agent 20): gen/tune's pair and lane matching again, now that RX0 can be followed
#            (dry_z2: RX0 -6.0 -> -0.0 ps, loopback 0 + RX0 -5.6 -> +0.3, lane match 0.1 ps [0.0, 3.5])
#   pll      tools/rc3/widen_net.py +3V3_PLL (agent 20; DECISIONS.md "+3V3_PLL's 1 % drop: copper first"): the feed's
#            tracks of 0.25 mm or more on the four routing layers widened to 1.6 ... 0.4 mm where KiCad's DRC allows,
#            fine-pitch pins kept narrow (on z2's board 1.158 % -> 0.897 %, DRC clean).  (the coordinator, 2026-12-11)
#            From 0.20 mm up, as cml: pb17's rails router laid +3V3_PLL at 0.2 mm (2.369 %), which --min 0.25 left as
#            it was; from 0.20 the same board goes to 1.282 % (pll_test, dc.py)
#            (the coordinator, 2026-12-12; DECISIONS "g10.3b accepted") then +3V3_RF's east trunk, --box 55,29,79,76 board mm,
#            In2/B/F, from 0.35 up: on pb28 +3V3_RF 0.826 % -> 0.700 %, pb27 -> 0.703 %, unconnected and clearance unchanged
#   cml      (the coordinator, 2026-12-10) widen_net.py +2V5_CML from 0.20 mm up, as pll: the release bar's dc IPC row
#   spread   (the coordinator, 2026-12-12) tools/rc3/spread_fast.py: other nets' tracks beside a fast net's track on its
#            layer (under 0.30 mm edge to edge, over 2 mm) jogged off to 0.36 mm, each kept only if KiCad's unconnected
#            and clearance counts don't grow; gates.sh's fast_nb gate (no run over 4 mm; RC2.1's longest 3.3).  On
#            dry8 12 of 13 moved, on f3 13 of 16; each board kept one run (REFCLK_N/F9PB_3V3, CLK_Q0P/+3V3_RF)
#            (g8b's 0.20 mm In2 row at 0.615 A); on dry_zv93 the row is "ok" (2.5 mm, short) and every rail passes
#   split    (the coordinator, 2026-12-10) tools/rc3/split_fix.py: JLC in5_split, the In2 zone outlines edited along
#            each crossing In3 fast chain, an edit kept only if KiCad's unconnected count does not grow; on dry_zv93
#            23 -> 6 (TX1's six: the In2 supply plan itself, listed for the coordinator).  Its exit 1 is reported only.
#   cav      (the coordinator, 2026-12-11) tools/rc3/cavity_fix.sh: sim/pi/cavity.py's flagged plane-pair modes on
#            this board, each boxed and stitched (stitch_rc3.py --only cavity) and measured again, up to 2 rounds; a
#            mode left is not fatal (the gates list it).  dry6b_zt2s1: 2 flags -> 1 (INJ0_N's In3-In4 cleared by 2 vias)
#   clean    (the coordinator, 2026-12-10) tools/rc3/clean_drc.py: KiCad's dangling tracks and vias deleted, one net's
#            intersecting zones joined, the silk placed again (gen/silk.tidy_silk, the frozen netlist's names) and a
#            footprint's silk polygon clipped off another's pad: dry_zv93's 19 DRC items -> 0, unconnected 9 -> 9
#   fields   (the coordinator, 2026-12-10) tools/rc3/production_fields.py: the netlist's Production field on the
#            footprints (the DRC parity items: 9 -> 0 on dry_zv93)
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
#            g8b's; g9's plan test when the board is on g9). On dry_z2: power_vias 95 -> 63, fast_return 42 -> 39.
#            With --nudge-planned (the coordinator's pre-ruling, on by default since 2026-12-10; FIX_NUDGE_PLANNED=0
#            turns it off): a planned ground via outside the EM boxes may be nudged too; each one is in the log
# then the gates on the last board: tools/rc3/gates.sh LAST_BOARD build/rc3/finish/TAG/gates (since 2026-12-09; the
#   block that was here moved there): kicad_pieces (refilled), checks.py, clk_clear, analog_ref, mask_dams, anchor_check
#   (TP424 allowed), rules_check's JLC rows, sim/pair_skew.py, sim/pi (pi_post.sh: DC, PDN, jitter, cavities),
#   heater_tj.sh, thermal_gate.sh, and the RC3_PLAN section 7 gates it adds; each tool's exit code read, a tool error an
#   "ERROR gate: reason" line.  build/rc3/finish/TAG/gates.txt is gates.sh's gates.txt under this run's first line.
# FINISH_LINE (the coordinator, 2026-12-10): 9e (default, the zt line) or 9f (the g10 line): the placement the gates
#   check against (tools/rc3/placement_rc3_LINE.json), and on 9f DRONECHIRP_TROM_HMAX 6.3 for the tune step (TX1 v2's
#   ruling: TX0's trombone inside its reserve; retune.py imports the MAIN gen/tune.py, whose default is 10).  An
#   explicit DRONECHIRP_TROM_HMAX in the environment wins.
# Exit: gates.sh's (0 every gate passed, 1 a gate FAILed, 2 a tool error); 2 also when a step wrote no board.
# Niced; run it in its own process group (setsid) and record the PGID.  Nothing is installed into hardware/.
set -u
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); cd "$M"
T=$1; B0=$(readlink -f "$2"); STEPS=${3:-ends,kelvin,tune,tp,islands,pll,cml,spread,stitch,fence,grow,fix,split,cav,clean,fields}
D=$M/build/rc3/finish/$T; mkdir -p $D
KP=$(python3 -c "import sys; sys.path.insert(0, 'tools'); import kienv; print(' '.join(kienv.python()))")
# (pod agent 24, 2026-12-17; the coordinator: a release finish should repeat byte for byte) DRONECHIRP_FINISH_SEED=N:
# every KiCad Python of the finish seeds KiCad's UUID generator (tools/rc3/seeded.py: N + crc32 of the script and its
# arguments' basenames) and PYTHONHASHSEED=0; kienv's relaunches and cavity_fix's KICAD_PYTHON go through
# tools/rc3/seeded_apprun, which chains to the launcher kienv found.  Unset: as before.
if [ -n "${DRONECHIRP_FINISH_SEED:-}" ]; then
  export DRONECHIRP_SEED_NEXT=$(python3 -c "import sys; sys.path.insert(0, 'tools'); import kienv; print(kienv.launcher() or '')")
  [ -n "$DRONECHIRP_SEED_NEXT" ] || { echo "finish.sh: DRONECHIRP_FINISH_SEED needs a KiCad launcher (kienv)"; exit 2; }
  export PYTHONHASHSEED=0 KICAD_APPRUN=$M/tools/rc3/seeded_apprun
  export KICAD_PYTHON="$KICAD_APPRUN python3.11"; KP="$KICAD_APPRUN python3.11"
  echo "finish.sh: seeded (DRONECHIRP_FINISH_SEED $DRONECHIRP_FINISH_SEED, launcher $DRONECHIRP_SEED_NEXT)"
fi
export DRONECHIRP_REV=rc3
LINE=${FINISH_LINE:-9e}; PLF=tools/rc3/placement_rc3_$LINE.json
[ -f $PLF ] || { echo "finish.sh: FINISH_LINE=$LINE: no $PLF"; exit 2; }
# (the coordinator, 2026-12-11) both lines carry TX1 v2 now (the zt line since a24_zt1x1), so 6.3 on both; and on 9e
# the stitch step's cavity box under Q501's drain pour (stitch_rc3.py "cavity": dry5's In1-In2 11.3 GHz flag cleared by
# 11 ground vias, every other gate unchanged).  An explicit DRONECHIRP_CAVITY_BOXES (or an empty one) wins.
export DRONECHIRP_TROM_HMAX=${DRONECHIRP_TROM_HMAX:-6.3}
[ "$LINE" = 9e ] && export DRONECHIRP_CAVITY_BOXES=${DRONECHIRP_CAVITY_BOXES-63,36,81,66}
echo "finish.sh: line $LINE, placement $PLF, trombone depth $DRONECHIRP_TROM_HMAX, cavity boxes ${DRONECHIRP_CAVITY_BOXES:-none}"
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
    kelvin) stage kelvin
          K=$($KP tools/rc3/checks.py $prev --netlist $S/checks/netlist.net --only kelvin 2>/dev/null | grep -E "^(PASS|FAIL)  kelvin")
          PINS=; echo "$K" | grep -q "R295 ([^)]*) FAILS" && PINS=U201.12
          echo "$K" | grep -q "R395 ([^)]*) FAILS" && PINS=${PINS:+$PINS,}U301.12
          if [ -z "$PINS" ]; then cp $prev $S/$N.kicad_pcb; echo "kelvin: no failing tap (${K:0:60})" > $S/log.txt
          else nice -n 15 $KP tools/rc3/kelvin_fix.py $prev ${FIX_PLAN:-$M/build/rc3/runs/pb12/rails.kicad_pcb} $S/$N.kicad_pcb \
                 --pins $PINS > $S/log.txt 2>&1; fi;;
    tune) stage tune; nice -n 15 $KP tools/rc3/retune.py $prev $S/$N.kicad_pcb > $S/log.txt 2>&1 || {
          echo "finish.sh: retune grew KiCad's unconnected count (see $S/log.txt)"; exit 2; };;
    tp) stage tp; nice -n 15 python3 tools/rc3/move_part.py $prev $S/$N.kicad_pcb TP424 --within TP414:9.5,TP413:9.5 \
          --near 43.5,33.5 > $S/log.txt 2>&1;;
    islands) stage islands; nice -n 15 python3 tools/rc3/gnd_islands.py $prev $S/$N.kicad_pcb > $S/log.txt 2>&1;;
    pll) stage pll; nice -n 15 $KP tools/rc3/widen_net.py $prev $S/pll_only/$N.kicad_pcb +3V3_PLL --layers F.Cu,B.Cu,In2.Cu,In3.Cu \
          --min 0.2 --widths 1.6,1.4,1.2,1.0,0.8,0.6,0.5,0.4 --chunk 1.0 --rounds 8 > $S/log.txt 2>&1 || {
          echo "finish.sh: widen_net grew KiCad's unconnected count (see $S/log.txt)"; exit 2; }
          # (the coordinator, 2026-12-12) then +3V3_RF's east trunk, boxed.  (agent 23) The +3V3_PLL pass writes its board
          # in a subdirectory, pll_only/, with its rules and checks/ beside it (widen_net copies them), so the second pass
          # reads from another directory: a mv of the board alone left no .kicad_pro (FileNotFoundError on pllt_pb27), and
          # the same directory made widen_net copy checks/ onto itself (shutil.Error on pllt_pb27b)
          nice -n 15 $KP tools/rc3/widen_net.py $S/pll_only/$N.kicad_pcb $S/$N.kicad_pcb +3V3_RF --layers In2.Cu,B.Cu,F.Cu \
          --box 55,29,79,76 --min 0.35 --widths 1.2,1.0,0.8,0.6,0.5 --chunk 1.0 --rounds 8 >> $S/log.txt 2>&1 || {
          echo "finish.sh: widen_net (+3V3_RF) grew KiCad's unconnected count (see $S/log.txt)"; exit 2; }
          rm -rf $S/pll_only;;
    stitch) stage stitch; nice -n 15 $KP tools/rc3/stitch_rc3.py $prev $S/$N.kicad_pcb > $S/log.txt 2>&1 || {   # (the coordinator,
          echo "finish.sh: stitch_rc3's guard left a net in more pieces (see $S/log.txt)"; exit 2; };;   # 2026-12-11: its guard)
    fence) stage fence; nice -n 15 $KP tools/rc3/fence_vias.py $prev $S/$N.kicad_pcb > $S/log.txt 2>&1 || {
             echo "finish.sh: fence_vias left more nets in pieces (see $S/log.txt): stopped"; exit 2; };;
    grow) stage grow; nice -n 15 $KP tools/rc3/grow_vias.py $prev $S/$N.kicad_pcb > $S/log.txt 2>&1;;
    fix) stage fix; NP=; [ "${FIX_NUDGE_PLANNED:-1}" = 1 ] && NP=--nudge-planned   # (pre-ruled; never inside an EM box)
         nice -n 15 $KP tools/rc3/fix_vias.py $prev $S/$N.kicad_pcb --plan ${FIX_PLAN:-$M/build/rc3/runs/pb12/rails.kicad_pcb} $NP \
          > $S/log.txt 2>&1 || { echo "finish.sh: fix_vias grew KiCad's unconnected count (see $S/log.txt)"; exit 2; };;
    cml) stage cml; nice -n 15 $KP tools/rc3/widen_net.py $prev $S/$N.kicad_pcb +2V5_CML --layers In2.Cu,In3.Cu,F.Cu,B.Cu \
          --min 0.2 --widths 1.0,0.8,0.6,0.5,0.4,0.3 --chunk 1.0 --rounds 8 > $S/log.txt 2>&1 || {
          echo "finish.sh: widen_net grew KiCad's unconnected count (see $S/log.txt)"; exit 2; };;
    spread) stage spread; nice -n 15 $KP tools/rc3/spread_fast.py $prev $S/$N.kicad_pcb --layers F.Cu,In2.Cu,In3.Cu,B.Cu \
          > $S/log.txt 2>&1 || { echo "finish.sh: spread_fast failed (see $S/log.txt)"; exit 2; };;
    split) stage split; nice -n 15 python3 tools/rc3/split_fix.py $prev $S/$N.kicad_pcb \
          --netlist ${SPLIT_NETLIST:-$M/build/rc3/frozen_hw_rc3_${RC3_NL:-9m}/checks/netlist.net} > $S/log.txt 2>&1 || true;;
    cav) stage cav; bash tools/rc3/cavity_fix.sh $prev $S/$N.kicad_pcb $T > $S/log.txt 2>&1   # (the coordinator, 2026-12-11)
         [ $? -eq 2 ] && { echo "finish.sh: cavity_fix failed (see $S/log.txt)"; exit 2; };;   # 1: modes left, board written
    clean) stage clean; nice -n 15 $KP tools/rc3/clean_drc.py $prev $S/$N.kicad_pcb \
          --netlist ${SPLIT_NETLIST:-$M/build/rc3/frozen_hw_rc3_${RC3_NL:-9m}/checks/netlist.net} > $S/log.txt 2>&1
          [ $? -eq 2 ] && { echo "finish.sh: clean_drc grew KiCad's unconnected count (see $S/log.txt)"; exit 2; }
          # (agent 23f, 2026-12-17; the coordinator's fix_necks order) then, under DRONECHIRP_FIX_NECKS=1, same-net copper
          # narrower than 0.127 mm made solid or opened (tools/rc3/fix_necks.py: KiCad's connection_width items at 0.127
          # and neck_gate's load-bearing joins), in a subdirectory as the pll step's second pass is; the stage keeps its
          # number (agent 24's scripts read 16_fields).  Exit 1 (a spot left) goes on: the necks gate reports it
          if [ "${DRONECHIRP_FIX_NECKS:-0}" = 1 ]; then
            nice -n 15 $KP tools/rc3/fix_necks.py $S/$N.kicad_pcb $S/necks/$N.kicad_pcb >> $S/log.txt 2>&1
            [ $? -eq 2 ] && { echo "finish.sh: fix_necks refused its OUT: KiCad's unconnected count grew, or pair_skew moved a pair more than 0.5 ps or past its limit, or could not run (see $S/log.txt)"; exit 2; }
            [ -f $S/necks/$N.kicad_pcb ] || { echo "finish.sh: fix_necks wrote no board (see $S/log.txt)"; exit 2; }
            mv $S/necks/$N.kicad_pcb $S/$N.kicad_pcb; rm -rf $S/necks
          fi;;
    fields) stage fields; nice -n 15 python3 tools/rc3/production_fields.py $prev \
          ${SPLIT_NETLIST:-$M/build/rc3/frozen_hw_rc3_${RC3_NL:-9m}/checks/netlist.net} $S/$N.kicad_pcb > $S/log.txt 2>&1;;
    *) echo "finish.sh: unknown step $st"; exit 2;;
  esac
  [ -f $S/$N.kicad_pcb ] || { echo "finish.sh: step $st wrote no board (see $S/log.txt)"; exit 2; }
  echo "$st: $(md5sum < $S/$N.kicad_pcb | cut -c1-12) $(tail -2 $S/log.txt | tr '\n' ' ' | cut -c1-200)"
  prev=$S/$N.kicad_pcb
done
B=$prev; G=$D/gates
bash tools/rc3/gates.sh $B $G $PLF; grc=$?
{ echo "finish $T on $(md5sum < $B | cut -c1-12) $B"; tail -n +2 $G/gates.txt 2>/dev/null || echo "ERROR gates.sh: wrote no gates.txt (exit $grc)"; } > $D/gates.txt
echo "finish $T done: $D/gates.txt (gates.sh exit $grc)"
exit $grc
