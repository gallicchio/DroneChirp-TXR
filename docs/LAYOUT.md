# DroneChirp-TXR layout: the floorplan and why

## Rev B (2026-11-23): what moved

docs/REVB.md lists the changes block by block. The board is now **80 x 155.5 mm**.

![rev B placement, top](images/revb/placement_top.png)

- **The GNSS strip, y 27-53.5** (gen/outline.GNSS_STRIP), sits between the cold slot and the flip-flop row; everything
  below it moved down 26.5 mm. Each lane's front end runs in two Harwin S03 cans, 15 x 10 mm, stacked (FRAMES).
  - Each can clips onto six S0911-46R clips, which JLCPCB places. The cans go on by hand, with no solder.
  - Lane 0 runs from x 20.5 to 35.5 and lane 1 is its mirror image. They leave x 35.5-44.5 between them for the
    centre bridge's nets and the LNAs' LDO.
  - The GNSS inputs are edge SMAs (Prompt 45, round seven; until then U.FL above each input can's inner end, at x 37.6
    and 42.4): J701 on the left edge and J801 on the right, centre pins at y 30.5, barrels off the edge.  Each ESD
    diode stands by its SMA; the 50 ohm line runs along y 28.8 above the input can to the 33 pF by the can's inner
    corner, which drops to In2 as before (gen/revb_plan.front_end).  The cover's side walls are notched for the plugs
    (mech/cover.scad).
  - A chain enters and leaves a can on In2, under the ring; the ring has no gap.
- **The samplers** (U710, U810) sit above the fanout, either side of it, both at rot 0: CLK down toward the ADCLK944's
  Q1 (top left) and Q3 (right side), D to the left (fed from In2), Q to the right toward the RX mux (2026-11-24; see
  "The GNSS strip and the samplers, by hand" below).
- **The RX muxes** (U711, U811) sit right of their samplers. Their common port goes up the corridor between the cans on
  In2 to J1.
- **The four rows A-D** (gen/bank.py) hang their arms on one side only:
  - A and B, at -10.7 and -3.5 mm from the switch column, hang theirs toward the column;
  - C and D hang theirs away from it, toward the middle. Since 2026-11-24 (chains C-6 and D-5, no N016MD9S) C is at
    +5.0 and D at +12.0 in channel A, and -4.5 and -11.5 in channel B (channel B's D -10.5 since 2026-11-25, for the
    thermal check: round four, below):
    - row D came 1.5 mm in, so its arms end 1.1 mm clear of the centre column;
    - channel B's C and D a further 0.5 mm, since its B8666 terminations face row D;
    - the thermal check's worst lab-to-flight swing (row B.D's LFCG-1800+) is 1.56 C so: 1.63 C with both channels
      at 5.0/12.0, and 1.86 C at 5.0/13.5.
  - Row D's lpg4 has two arms at each of four nodes, a PS and a PCT (Cc, then the tank's L and C side by side, each
    to its own ground via, as in rev A). They stand one below the other on the row's far side, the PCT first, and
    the node is stretched to hold both (`placement.compact_row`). Put both at the node, they overlapped. One each
    side (rev A's way) would not fit between row C and the centre column.
  - Rows B and C still start 5 and 6 mm lower than A and D (bank.ROW_Y0).
  - The rows run y 75-108, row D the longest. Since 2026-11-25 (chain D-6) row D has a Mini-Circuits LFCV-1450+
    ahead of its LFCG-1800+, 5.5 mm more. Its last two parts stand beside the outgoing switch, which stays where it
    was (`bank.ROW_PAST`, 5.6 mm): row D is the outer row on its side and meets the switch on its lower throw, so
    its line leaves the LFCG's out pad straight down and turns into the throw 0.30 mm below the LFCG's courtyard.
    The LFCV sits 0.04 mm from its neighbours' courtyards (`bank.INLINE_SNUG`), not 0.3. Nothing from the outgoing
    switch down (the stubs, the attenuator, the jack's parts) moved.
  - The outgoing switch sits under row C.
  - Placement: `docs/images/revb/placement_rows_chA.png` and `placement_rows_chB.png`.
- **The band switches are PE42540s.**
  - The incoming one is turned 180 degrees (RFC up); the outgoing one is not turned (RFC down).
  - Their control pins (27-31) face into the bank, with their capacitors on the bottom under them.
  - The 74LVC2G14 (V1's inverter) and its pulls sit on the bottom beside the outgoing switch, toward the board's edge.
    The LFCGs' ground vias pass through the board under rows C and D's ends.
- **The bank monitors** (U511, U512, TMP1075) are on top, beside row A's end.
- **The clock section** is rev A's, 26.5 mm lower, except the LMK1D1204 (U104), which moved up 4.7 mm and (2026-11-24)
  2 mm right, so the fanout's Q3 runs out to sampler 1 between them.
  - Channel B's row D hangs its arms toward the middle, so the LMK1D1204 had to clear them.
  - Its RFoutB blocks now hug the PLL's right edge. Its input terminations stand either side of that pair, its
    VAC_REF and VDD capacitors underneath, so the pair reaches its pins above the bank's keep-out.
  - C116, R420, C118 and C122 are anchored, because the GNSS samplers' parts crowd the strip above the fanout.
- **In2** (2026-11-24):
  - +2V5_CML is a block under each flip-flop and its legs (y 59.6-67), joined by a bar under the fanout, with a 3 mm
    stem from the lane-1 bridge down beside lane 1's cans. The strip and the middle of the sampler row are ground:
    the chains' exits to the samplers and the fanout's Q0 and Q2 cross there.
  - +3V3_PLL lies under the PLL, 26.5 mm lower than in rev A.

### The pair-skew, power and return-via fix (2026-11-26, the pod fix agent; in progress)

Post-layout simulation of the release candidate (S2's sim/pair_skew.py, S3's sim/pi/) found 10 differential pairs over
the 2 % skew rule, five rails over their copper-drop limits, the CML parts' decoupling 4-10 mm from their pins, and
ground-cavity modes at the clock harmonics driven by fast vias with no ground via near.  The fix, and the tools:

- **Matching is by delay** (docs/SIMULATION_PLAN.md section 5): `gen/tune.py` measures with sim/pair_skew.py itself
  (each piece at its layer's eps_eff from sim/rf_lines.py, outer 3.45, inner 4.4, vias by barrel) and meanders the leg
  that arrives first, every pair in pair_skew's list (the GTP lanes and loopbacks included), to 1.5 ps.  The round-five
  table that stood here (TX clocks "matched to 0.00 mm") was a length rule: lane 0 was 35 ps apart in delay, one leg on
  F.Cu and the other on In2.  The table is gone: the release's PAIR_SKEW.txt (mfg/make_release.py runs
  `sim/pair_skew.py --gate`) is the record.
- **The rework** (`gen/rework.py`, `python3 gen/board.py --rework SRC [--rip NETS]`): the plan, then SRC's router copper
  put back item for item but for the nets named, then the router for those (pairs first, as pairs: routes.ROUTE_PAIRS,
  the N leg drawn along the P leg, router.HUG) with the repair free to rip any imported net.  A small campaign changes
  a dozen nets of a routed board instead of re-routing all 200.
- **Return vias**: routes.grid_return_vias as each fast net is routed, gen/stitch.py after the route (and stitching in
  S3's two regions), `tools/launch_check.py --return-vias` as the check (every fast via has a ground via within 1.0 mm).
- **Power**: ISNS_* in their own class (0.6 mm), the precision rails' feeds routed 0.8 mm on F/B first and widened to
  1.0 mm (router class "huge"), the 5 V entry as pours with three vias (revb_plan.power_entry), the 5 V feed's layer
  changes given three vias (routes.multi_vias).
- **Sampler outputs**: both lanes cross symmetrically (revb_plan.mux_lines: MQ on In2, MQB on In3, two vias each).
- Decoupling within 1 mm of the CML and PLL supply pins (gen/decap_plan.py, a helper agent's: each pin's 100 pF and
  100 nF on B.Cu under a via the pin shares, its ground pad on a via of its own or a stub to the chip's paddle vias), a
  1 uF X7R beside each NB7V52M (C298, C398, C734, C834) and the LMX2572's missing 100 pF and 100 nF (C160-C168); J802
  and TP410 moved so U810's pin 12 and U102's pin 7 have room.
- **What the reworks taught** (three rounds of three runs, 2026-11-26 night):
  - routed as pairs, P's own escape could wall N's pin in at J1: the TX pairs leave J1 by plan (revb_plan.gtp_escapes:
    TX0 north to two vias between R497's pads, TX1 south between J1's rows), and a pair left in pieces is tried again
    N first;
  - a return via laid beside a chip's pins walled the next pair's pins in (LOOP0 at U711's pins 18-19): return vias keep
    0.75 mm from every other net's pad, and the rest go in after the repair;
  - the loopbacks leave U711 under heater R533's bottom pad and the sampler crossing's vias, where only In3 passes:
    the GTP and loopback pairs may take In3 (the N leg follows P, so both share it), and loopback 0 is routed first;
  - lane 0's first sampler crossing put its vias on R533's pad and beside CLK_Q2P's escape via; redrawn;
  - with the hug alone an N leg whose P had dived to B.Cu stayed on F.Cu: the N leg is now first held to P's corridor
    (routes.pair_mask: the hug band and 1.5 mm round its own pads), free only if that fails; a pair routed whole is no
    longer a wall the repair may rip (it had sent lane 1's N leg 88 mm round to free a pin for REFCLK);
  - REFCLK and P2C_CLK are routed as pairs too (their lone vias drove S3's 3.6-3.7 GHz cavity modes);
  - loopback 0's legs leave U711 by plan (revb_plan.mux_lines: each straight down to a via below R533's pad):
    whichever leg the router took first walled the other's pin in;
  - two router bugs: a line leaving a via was not tested for its own width class on the new layer (a 0.8 mm rail came
    0.09 mm from a signal: most of a test board's clearance errors), and the slots' keep-out held lines only up to
    0.4 mm (the slots and the cut-away are now obstacles of every class); and the import now drops SRC's ground vias
    within 0.55 mm of a new planned one (two hole-to-hole errors);
  - the output jacks' feeds are 0.15 mm from the ESD diode's node to the pin (S2c: routes.OUT_FEED, about 70 ohm, a
    series L against the output section's shunt C), with the pad's shunts on arms of their own, the DNP C?16/C?17
    dropped and the pad at 95.3/71.5/95.3 ohm (the helper's).
- **The taps on their lines** (S1b's 3D model of ATTIN_A's shared 0.4 mm tap branch: 0.55 pF, 1.06 dB lost in band,
  2.1 dB at 6 GHz; the rule now: a tap resistor's line pad sits on its line, the line running into the pad, never on a
  branch, never two taps on one arm): R140/R141 and R207/R307 on ATTIN_A/B and R138/R139 on BANK_A/B_IN have their
  pads centred on the line (placement.revb_parts); R137, R925 and R926 abut their line's via (revb_plan.TAP_PAD,
  0.50 mm centre to centre, no stub).  Three left as they are (accepted 2026-11-26): R132 (DET_CLK at Q2's via,
  0.95 mm: nearer, its 49.9 ohm lands on R114's ground via, and heater R533 blocks the north), R136 (REF SQ on SQ_P)
  and R128 (DET_REF on REF_PAD): 10 MHz-class reference lines, router nets, where a 6 mm stub does not matter.
- **Round B** (2026-11-26 morning): round A (everything but the taps, from RC1) left REFCLK_P, P2C_CLK_N and PLL_CSB
  in pieces and failed TX1 and RX1 on the eps range and loopback 1 on skew.  What round B found and changed:
  - the second leg held to its first's corridor (routes.pair_mask) is walled in on every long pair: the first leg,
    routed alone, takes channels one track wide.  The fallback (free, hug only) parts the legs; an inner layer the first
    leg does not use now costs the second leg INNER_ALONE (6) times as much (routes.route_power);
  - a router bug: a pair left in pieces was taken up by the later rf/bb passes with their own spec, on every layer (the
    In3 that TX1's and RX1's N legs took); a pair's legs now keep their pair's spec in every pass (autoroute's `take`);
  - REFCLK and P2C_CLK (a 170 ps limit) leave J1 by plan as RC1 had them (revb_plan.gtp_escapes; P2C's P via 0.185 mm
    off U404's paddle tab) and may use In2 (routes.REF_COST);
  - loopback 1's DC blocks stand 9.2 mm apart (C308 east of U301, C310 west), so its N leg needs about 11 mm more than
    its P leg, and tune finds 4.5 mm; the flip-flop legs' tap re-plan (parity P27: the taps on the line, the loopback
    taps nearest the pins) is to bring the two legs' starts within about 1.3 mm;
  - antipads (S1b): fill-only rule areas "ANTIPAD:<net>" on every layer past a fast via's exit, 0.8 mm (In4 0.9), shrunk
    toward 0.6/0.7 only for another net's In2/In3 line's reference or the via's own ground via (whose centre must stay
    outside: KiCad 10 drops a ground via's pad where its centre is in a no-fill area), the ground via placed 0.95 mm out
    (stitch.return_vias); tools/launch_check.py --return-vias also counts "GND VIA UNJOINED" by sampling the fill.
- **Hand-off (2026-11-26, about 09:20; the pod fix agent's context ended here).**  Scratch directory (call it PF):
  `/tmp/claude-1000/-home-jason-mnt-local4TB-2TBext4-frank-stuff-mudd-Quantum-FPGA-Brain-1-Jason/e3c52126-802b-4a09-82aa-866607a7aded/scratchpad/podfix`.
  - **Running jobs**, each a copy of this tree in PF/rwN (its gen/ copied at launch).  Each runs `run.sh`:
    `gen/board.py --rework PF/roundA.kicad_pcb --rip TX1_P,TX1_N,RX1_P,RX1_N,LOOP1_P,LOOP1_N,REFCLK_P,REFCLK_N,P2C_CLK_P,P2C_CLK_N,PLL_CSB`
    with DRONECHIRP_REWORK_ONLY=1, DRONECHIRP_SIG_POP=4, DRONECHIRP_REPAIR_S=2400 and DRONECHIRP_REPAIR_MORE=1.  The
    PID is in PF/rwN/run.pid (the KiCad python child is the next PID), the log in PF/rwN/route.log, the snapshots in
    PF/rwN/imported.kicad_pcb and first_pass.kicad_pcb, and the board, when done, in PF/rwN/hardware/DroneChirp-TXR.kicad_pcb.
    A run takes 60-100 min on the loaded machine.  Stop a job by its PID only (never pkill -f).
    - rw1 (seed 3, started 08:32): the pair-spec lock and INNER_ALONE 6, without the REFCLK escape or In2 for the
      reference clocks.  TX1 and RX1 joined in its first pass; REFCLK_N (walled at J1.15) and P2C_CLK_P (its via at
      J1's channel foot boxed in) were still in pieces, and its repair is slow.
    - rw2 (seed 11) and rw3 (seed 8), started 08:56: everything in rw1, plus REFCLK's planned escape, In2 for REFCLK
      and P2C_CLK (routes.REF_COST) and P2C's via 0.185 mm off U404's tab.  In their pair pass REFCLK and P2C_CLK came
      out whole, for the first time in any rework.  RX1 was left in pieces: RX1_N, routed first, walled at J1, likely
      by REFCLK's new planned escape beside its pins.  The repair takes it up with the pair's spec.  If it stays in
      pieces, plan RX1's escape from J1 as TX1's is (revb_plan.gtp_escapes).
  - **Judging a finished run:**
    - its log's `copper: ... nets with unjoined pieces:` line must list nothing but GND (the usual false one: check that
      it is DRC-connected);
    - then PF/gates.sh BOARD: pair_skew --gate, launch_check --return-vias (with GND VIA UNJOINED) and --in2,
      pcb_check (DRC; copy the tree's .kicad_pro/.kicad_dru beside the board first);
    - expect loopback 1 (+39 ps, the DC blocks 9.2 mm apart, the P27/P28 re-plan's job) and its sums to fail, and
      TX1/RX1 to pass or fail on the eps range (the legs' class shares: see the pair_skew row's layers).
    - PF/rw2_allpairs_outer.kicad_pcb: a whole board from an all-pairs, outer-only run.  It had the spec bug, so
      7 rows fail; a fallback only.
    - Round B's board is an intermediate: the final rework (P27/P28 below) re-rips the legs, the loopbacks, the muxes'
      surroundings and RX0/RX1, and should start from the best round-B board (or round A's) as SRC.
  - **Open items for the fresh agent:**
    - P27/P28 (next section): the leg pattern, the mux moves, thermal and firmware gen/test, tap_branches on the new
      legs, and the sampler D taps' geometry to the coordinator;
    - the LOOP1 meander: needed only if the P27/P28 placement still leaves the loopback legs' starts far apart.  tune
      finds about 4.5 mm on F.Cu by U811; a planned B.Cu serpentine is the fallback;
    - REFCLK/P2C_CLK: In2 allowed (routes.REF_COST), escapes planned (revb_plan.gtp_escapes), antipads (they are in
      stitch.ANTIPAD_NETS) and return vias like the GTP pairs; launch_check --return-vias covers them through
      pair_skew's legs;
    - the final antipad radii: stitch.ANTIPAD 0.8 mm (In4 0.9), floor 0.6/0.7.  Report the refill's line "N shrunk ...
      M would need less than the floor" (target 0);
    - GND VIA UNJOINED (launch_check --return-vias; target 0): 7 on round A's board after a test refill.  The rest are
      In2/B joins and two In4 cases at the floor.  The fast vias with no ground via within 1.0 mm (about 40, "no room")
      are a standing failure of --return-vias: report the number;
    - sync-values: the main tree's netlist already has the filter refit (C2105/C3105 6.8 pF GJM1555C1H6R8WB01D C2169817,
      L2206/L3206 9.2 nH LQW15AN9N2G8ZD C6287432).  Copy the final board into hardware/ (with its .kicad_pro and
      build/netclasses.json), then `python3 gen/board.py --sync-values`, then `python3 gen/board.py --refill` (tune, return
      vias, antipads, fill, drcfix), then the gates;
    - S2c's A-1/B-1 refits, if they land: --sync-values again;
    - **RC2's release steps:**
      1. the gates: pcb_check --placement and DRC 0, launch_check --in2 and --return-vias, net_check, pin_audit,
         doc_check, parity_check, `sim/pair_skew.py --gate`, then `sim/as_laid_rows.py --mc 300` (report changes);
      2. the board path to the coordinator for S2c (pair_skew, clock_paths, serdes_eye, tx_path_12g, gnss_chain,
         as_laid_rows) and S3b (dc, pdn, jitter, cavity);
      3. after their OK: `mfg/make_release.py --label "rev B release candidate 2, ..., awaiting Jason's review"`
         (it runs pair_skew --gate itself; nothing is ordered or uploaded);
      4. refresh docs/images/revb renders (tools/render_pcb.py, kicad-cli 3D);
      5. the BOM diff against round B: the four filter parts above, and the P27/P28 parts if any change.
  - **The as-laid rows** (`sim/as_laid_rows.py --mc 300`, today's row values) are identical on RC1 and round A: the
    rework does not touch the rows.  PF/as_laid_rc1_now.json and PF/as_laid_roundA.json; PF/aslaid_cmp.py compares two.

### Plan g7 helper's state (2026-12-09)

- **Task:** agent 18's helper. DECISIONS.md RC3, "The bar RC3's finish must reach", item 3 (edge_stitch), done as plan
  g7 in my own gen copy, build/rc3/gen_edge. Also J402's legs (sma_legs), TX1's return vias by J1 (fast_return) and
  agent 18's GND islands. Agent 18 merges and runs c15. The diff against the 11:41 base is in build/rc3/gen_edge.diff.
  PGIDs are in build/rc3/e18_pgids.txt.
- **gen_edge/edge_plan.py (new).** routes.plan_and_route calls run() right after the lanes and G1_VT's via, and late()
  after the plan rows, before sense_lines.
  - edge_vias: GND 0.45/0.25 vias along the outline and every slot. Centres sit 0.8 mm in (0.7-1.3 tried), at most
    3.6 mm apart along the edge, or 3.9 mm where that keeps a later planned row whole. Gaps are measured as checks.py
    edge_stitch measures them.
  - A via spot must be clear of the router's via bans and keep-outs, of other nets' copper and the ground's own pads
    (exact test), of the GNSS cans, the bank keep-outs and the SMA launch voids, and 0.85 mm from fast vias. The grid's
    via class is not tested: the drain "entry" pours and the In2 pours fill round a via (Q501's pour was 137.8 mm2 on
    pb8, limit 120). A via may stand wholly inside a connector's GND mounting tab ("MP"); this closes J901's corner.
  - The SMA slot's two edge bridges (x 0-1.5 and 78.5-80, y 147.3-150.3) keep a 0.4 mm routing channel: no edge via
    nearer the edge than 1.25 mm, nor within 2 mm past each end. With the legs' circles kept clear, these bridges are
    the only way into the SMA strip (c13_s13 used them for SNS_SCL, SNS_SDA, +3V3 and S_TRIG). With them stitched,
    trials e18_t1/t2 left +3V3 in pieces after the rails and S_TRIG walled in at U415.2.
  - The cold slot's edge bridges are stitched. Set DRONECHIRP_EDGE_BRIDGES=1 to open them as well. With them
    stitched, e18_t8b routed all nine rails-stage nets whole in the ordinary pass; with them open, e18_t8a left
    F9PB_3V3 walled in before negotiation.
  - sma_keep: each through-hole SMA's legs' circle (r 3.61 + 0.45) is kept clear on all four routing layers, with a
    via ban inside. F.Cu stays open to the jack's own net and to GND (routing.Router.keep_except, read in
    own_via_guard).
  - gnd_islands (late): the tables are rc3_supply.GND_ISLAND_VIAS and GND_ISLAND_SEARCH, named apart from agent 18's
    GND_PAD_VIAS. A spot that already has a GND via within 0.3 mm is skipped. Laid with the edge vias (before the
    fan-outs), e18_t6/t7 refused DET_CLK_DECL's and U104-OUT1_N's plan rows; late, they refuse nothing.
  - lane_returns: no spot fits for TX1_P/TX1_N's vias by J1, 0.66-0.98 mm out. The spots are taken by their own In3
    and B.Cu legs, +5V_SZG on In2, +5V on F and In3, J1's pads and the via bans. Left.
- **Other plan changes:**
  - outline.LADDER moved 0.7 mm in (x 2.7, box 1.6-3.8). The old box left 9.4 mm of the west edge unstitchable.
  - ISNS_RF's early rows lose R413's branch along the x 50-62 slot's south side (tools/rc3/prune_isns.py,
    build/rc3/rc3_slow_g6_isns.json). R413.1 is left to sense_lines, and ISNS_RF ended whole in every trial.
  - The lanes are laid identical to pb8's, checked both by the log lines and item by item (20 of 20 nets).
- **Plan g7** = `tools/rc3/fold_stages.py build/rc3/runs/e18_t8b/e18_t8b_rows.json build/rc3/rc3_slow_g6_isns.json
  build/rc3/rc3_slow_g7.json "e18_t8b (plan g7 helper, 2026-12-09)" --rails "TX_EN_3V3,S_TRIG,S_REF_MON,S_RX_SEL,VIO,
  F9PB_3V3,SNS_CML,SZG_SCL,SZG_SDA"`: 68 nets, 1722 items, none left to the router (77a9356a8d52).
  gen_edge/rc3_slow.json is this file.
- **Edge gaps left on the plan (e18_t8b): 24 mm in 4 gaps** (c13_s13 finished: 292 mm in 19; pb8 planned: 726 in 15).
  - 7.9 mm on the x 69-78.5 slot's south side by J801, and 7.6 mm on the x 1.5-11 slot's by J701. The only thing there
    is routes.launch_keepout's box for those launches; no copper lies within 0.9 mm of (74.6, 33.8) or (5.4, 33.8). A
    GND via at each would close both (3.3 mm from the pin, inside the legs' circle, outside the 2.2 mm launch void),
    but that is inside an EM-verified launch: for the coordinator.
  - 4.2 mm each on the outline at the SMA slot's two edge bridges: the routing channel above.
- **GND islands on the plan:** R202.2 and C281.2 share a via at (12.17, 58.26); C837.2 has one at (45.81, 60.16). No
  spot within 2.6 mm on the whole plan for:
  - C440.2: U416-AIN3 on F and B.
  - C540.2: HEAT_EN rows, +3V3_HEAT's In3 trunk, In3 keep-out.
  - C132.1: U104-VAC_REF0 on F and B, REFCLK2_P on In3.
  - J802.2: (47.15, 62.80) and in-pad (46.65, 62.80) are both refused by U810.14-16, G1_RB, G1_VT and CLK_Q2P.
- **Plan test e18_p3 PASS (13:19-13:37, gen/ fafebcb6b072, rc3_9m, 9e).** Every stage refused 0: rev B copper 586
  segments, early 142, lanes 10 of 10, local 29, plan 839, rails-stage 712. GND islands: 3 pads. Rails in pieces
  after the rails: none.
- **gen_edge now:**
  - md5 of all its .py together: 1633d8177a9a. It differs from e18_p3's frozen tree only in edge_plan.py's
    docstring (the code is AST-identical).
  - Per file: edge_plan.py 48a7623a11ed, routes.py e21fc4464fed, routing.py 6724f759f704, outline.py e13354835bb3,
    rc3_supply.py fe8286a5a9dd, rc3_slow.json 77a9356a8d52 (= rc3_slow_g7.json).
  - The other files are gen/ as it stood at 11:41. Since then agent 18 has changed gen/board.py, gen/tidy.py and
    gen/rc3_supply.py (GND_PAD_VIAS). Merge my changes as a diff, not by copying the files over.
- **Running:** nothing. plan_gates.sh e18_p3 (PGID 2793126) ran 13:37-13:42. All my runs have finished or been
  stopped (build/rc3/e18_pgids.txt).
- **Gates on e18_p3** (build/rc3/gates/*_e18_p3*; board build/rc3/planned/e18_p3, 87ac6c236002):
  - DC passes on every rail with no waiver. +2V5_CML 0.114 %, +3V3_PLL 0.899 %, +3V3_RF 0.429 % and +2V8_GNSS
    0.149 % (limit 1 %); +3V3 1.321 % and +5V 2.076 % (limit 3 %). pb8 had +3V3_PLL 0.851 % and +3V3_RF 0.648 %.
  - Tj PASS. Thermal PASS: P2f 4.07 ps of 4.6, Ls 0.0166 dB of 0.030.
  - PDN: U407 FAIL by 0.1 dB at 1.6 kHz (pb8: by 3.7 dB at 100 MHz); U501 FAIL by 1.1 dB (as pb8). The rest PASS.
  - drain_pour 136.0 mm2 (pb8 137.8; limit 120). sma_legs PASS (pb8 FAIL). copper_short: the same 2 as pb8
    (FL2301-CELL/GND at (19.0, 97.7)). gnd_pad_via 9 (pb8 11). Stitch grid points over 6 mm: 75 (pb8 344).
- **On the planned board** (checks.py --only edge_stitch,sma_legs,fast_return, build/rc3/gates/edge_e18_p3.json):
  - edge_stitch: 24 of 742 mm in 4 gaps, 228 stitches (pb8: 726 mm in 15 gaps, 24 stitches).
  - sma_legs PASS.
  - fast_return: 55 of 111, as on pb8; the return vias come at the finish's stitch step. TX1_P and TX1_N are still
    2.73 and 2.26 mm from a ground via.
- **Not done:**
  - The J701/J801 slot-side gaps: they need a GND via inside each GNSS launch's keep-out, which is for the coordinator.
  - TX1's return vias.
  - GND islands C440.2, C540.2, C132.1 and J802.2: each needs a planned row or the part moved.
  - The SMA strip's 4.2 mm bridge gaps: they would need the strip's nets fed another way.
  - No finished board was built from g7: c15 is agent 18's.
- **Recipe, in order** (NINE = TX_EN_3V3,S_TRIG,S_REF_MON,S_RX_SEL,VIO,F9PB_3V3,SNS_CML,SZG_SCL,SZG_SDA):
  1. `python3 tools/rc3/prune_isns.py build/rc3/rc3_slow_g6.json build/rc3/rc3_slow_g6_isns.json`.
  2. Make build/rc3/gen_edge_b: gen_edge with rc3_slow.json = rc3_slow_g6_isns.json.
  3. Trial e18_t8b: `bash tools/rc3/launch.sh e18_t8b HW=build/rc3/frozen_hw_rc3_9m
     PLACEMENT=tools/rc3/placement_rc3_9e.json GEN=build/rc3/gen_edge_b SEED=1 DRONECHIRP_REV=rc3
     DRONECHIRP_EDGE_BRIDGES=sma DRONECHIRP_SLOW_SKIP=$NINE DRONECHIRP_TRIAL=$NINE DRONECHIRP_TRIAL_AFTER_RAILS=1
     DRONECHIRP_TRIAL_KEEP=$NINE DRONECHIRP_TRIAL_NOEDGE=S_TRIG,S_REF_MON DRONECHIRP_TRIAL_WHY=1
     DRONECHIRP_TRIAL_POP=4000000 DRONECHIRP_POP_CAP=4000000 DRONECHIRP_TRIAL_NEGOTIATE=1
     DRONECHIRP_TRIAL_DUMP=$PWD/build/rc3/runs/e18_t8b/e18_t8b_rows.json
     DRONECHIRP_STOP_AFTER_RAILS=$PWD/build/rc3/runs/e18_t8b/rails.kicad_pcb -- python3 gen/board.py`.
     Result: plan 0 refused, rails whole, all nine whole in the ordinary pass.
  4. The fold above, then `cp build/rc3/rc3_slow_g7.json build/rc3/gen_edge/rc3_slow.json`.
  5. Plan test e18_p3: launch.sh as for pb8, with GEN=build/rc3/gen_edge.
  6. `tools/rc3/plan_gates.sh e18_p3 tools/rc3/placement_rc3_9e.json`.

### Pod layout agent 20's state (2026-12-09, from 18:06; kept current)

- **Task:** RC3 from agent 19's hand-back (below) to "ready to install": closure to 0 nets in pieces by the router and by
  tools/rc3/kicad_pieces.py (GND included), +3V3_PLL to 1 % (copper first), the final rework on today's gen/, then the
  finish to the coordinator's bar. Not to install into hardware/. PGIDs: build/rc3/a20_pgids.txt.
- **Adopted (18:06):** a19_z1 (2905119), a19_z2 (2905607) on c15h_s13, router 8 in pieces in their further repair;
  a19_y2 (2939345) on y1's board, router 8; a19_z3 (2940048) on c15h_s8, in its repair.
- **Pruned (18:08):** a19_n6b, a19_n7, a19_n9, pb11 (agent 19's safe list; pb11's gates stay in build/rc3/gates).
- **tools/rc3/pocket_walls.py BOARD PLAN_BOARD RUN_LOG (new):** each "POCKET" box a rework's first pass logs, with every
  track and via within 0.6 mm of it by net and layer, marked P (the same item is on a plan test's rails.kicad_pcb) or R
  (router copper, rippable); ends with the R nets to add to the next step's rip list. On z1's first pass: REF_OUT2N's
  pocket at R125.1 is Net-(C122-Pad1)'s F.Cu hook on three sides, its via spot under DET_CLK's In2 run (R) and
  VTUNE_MON's In3 run (R). On y2's: TX_EN_3V3 at U401.4 walled by VIO, PPS_3V3, S_F9PB_SDA, ISNS_RF (R); REF_MON_BIAS
  by REF_OUT2P, VIO, PPS_3V3, DET_CLK (R).
- **Closure y3 (18:11-18:31, stopped):** on y1's board, y2's 8 nets plus the pocket walls TX_EN_3V3, PPS_3V3,
  S_F9PB_SDA, Net-(C501-Pad1), ISNS_RF (13), seed 7. Stopped: see the next item.
- **A rework does not lay the plan's slow rows (found 18:30).** gen/routes.plan_and_route lays rc3_slow.json's "early"
  and "local" stages before the rework branch, but the plan-point rows (`lay_slow(R, pads)`, 65 nets: n5's 17, SPI_MOSI,
  PPS_3V3, S_F9PB_SDA, +5V_HEAT ...) and the "rails" stage (9 nets: TX_EN_3V3, SNS_CML, VIO ...) only in the full flow.
  In a rework those nets' copper comes back from SRC as router copper; **a ripped planned net loses its row** and is
  routed from scratch, unless DRONECHIRP_REWORK_ROWS names it (its rows laid as new copper before SRC's copper, what
  meets them left out). y2 and y3 ripped REF_MON_AC, REF_MON_BIAS, SNS_SCL, SNS_CML (y3 also TX_EN_3V3, PPS_3V3,
  S_F9PB_SDA) without it: y3's first pass had REF_MON_AC with 2 of its row's 19 items, walled at C153.2, where g8b's row
  runs whole. z1-z3 ripped +5V_HEAT (a plan row) the same way. Also: y1's board (x3 on g7) never received g8's 17 rows
  or the rails-stage rows: those nets are x3's router copper.
- **Gate tooling (helper, 17:57-18:37; its jobs a20h_* in build/rc3/a20_pgids.txt, all ended):**
  - **tools/rc3/gates.sh BOARD OUTDIR [PLACEMENT]** (new): finish.sh's gate block plus the section 7/9 gates no script ran
    (rules_check's float_ctl, r_power, jack_dc, choke_bypass, fiducials, netclass, bom; launch_check --return-vias,
    --in2, --gnss-keepout; pair_planes --gate; label_check; translate_board --check; DRC with parity through
    parity.sh against the frozen_hw_rc3_* set whose netlist matches). gates.txt: the old summary lines, then a table
    `gate NAME exit RC VERDICT note`, then `ERROR gate: reason`. Exit 0 all pass, 1 a FAIL, 2 a tool error.
    tools/rc3/gate_lib.sh tells a tool error (traceback, stale/missing output, an exit the tool never gives, a count
    that disagrees with the exit) from a verdict. finish.sh calls it (exit = gates.sh's; 2 if a step writes no board);
    gates_planned.sh and plan_gates.sh read exit codes the same way.
  - On dry_x3's board: exit 2, one tool error: dc.py "MODEL GAP: heater 4 Net-(R545-Pad2)" (R546 -> R545 not joined in
    the solve though KiCad's DRC has the net whole; dry_x3's own dc log had it unflagged). lane_match now PASS 1.4 ps
    (dry_x3's checks.json was older than its pair_skew.json, so it had read "info"). netclass: 1 pattern matches no net.
  - **Patches for the coordinator (shared files):** build/rc3/patches/pair_skew_uncoupled.patch (sim/pair_skew.py: each
    pair's uncoupled total and longest stretch, reported, never gated: the plan names no limit; 18 of 20 pairs over
    1.5 mm, longest 13.59 mm at R143/R144's OSCin links) and build/rc3/patches/pi_vio_pin33.patch (sim/pi cases_pod,
    dc, pdn, RC3 only: a VIO rail at 3 % (0.222 % on dry_x3, 0.254 % on c15h_s13) and J1.40's 3.3 V pin total against
    1.6 A (1.456 A PASS); pdn skips VIO). Tested copies in build/rc3/patches/test_*.
  - docs/RC3_PLAN.md (items 6, 7, 11, 12, the second T row, section 7/9 notes) and docs/review/RC3_GATE_MAP.md now cite
    only gates that exist. Not done: fence density (rows 61, 64: "in no tool", by hand), bank_diff per kept box and the
    RC2.1 table are not in gates.sh.
- **Closure y4 (18:32-18:53, stopped):** on y1's board, rip its 8 in pieces plus the walls TX_EN_3V3, PPS_3V3,
  S_F9PB_SDA, Net-(C501-Pad1), ISNS_RF (13), with DRONECHIRP_REWORK_ROWS for the 7 ripped planned nets, seeds 7 and 8.
  First pass 21 and 20 in pieces (VIO, S_TRIG, S_RX_SEL, S_REF_MON, SNS_SDA, S_TX_EN, F9PB_3V3, HEAT4_I, ...): g8b's
  rows laid on x3's g7 copper displace it. **The y line is dropped:** x3's board carries g7's routes for the planned
  nets, and moving it onto g8b's rows costs more than it closes. Closure goes on the c15 line (built by the full flow
  on g8, its rows in place).
- **tools/rc3/rework.sh (18:45):** a ripped net with a plan-point or rails-stage row in rc3_slow.json is named in
  DRONECHIRP_REWORK_ROWS automatically (the coordinator, 18:50: keep it on for every closure step), unless the call
  gives DRONECHIRP_REWORK_ROWS itself.
- **The coordinator's rulings (18:50, DECISIONS.md "Two gates Pod layout agent 20 found unwritten"):** fence density a
  checks.py rule (ground vias within 1.2 mm per mm of outer RF run, nets with 4 mm or more outer; gate 1.5 per mm;
  longest gap per side reported against 1.2 mm); the uncoupled column gated at 1.5 mm a leg's longest stretch for the
  transceiver lanes and the 3.75 GHz clock pairs only (others reported); gates.sh to fail on dc.py's pin row. The
  helper is writing all three (resumed 18:51).
- **The two rules (helper, done 19:02):** checks.py rule 26 fence_density (line 2339; FENCE_MIN_W at 260) and rule 27
  uncoupled (line 2428; UNC_LANES at 266; gated: TX0, TX1, RX0, RX1 from gen/rc3_lanes.json and pair_skew's 3.75 GHz
  clock pairs); checks_proof cases; gate_lib.sh's dc_pin gate (a pin-row FAIL exits 1). Readings, dry_x3 and c15h_s13
  alike: fence_density 27 of 34 under 1.5/mm, median 1.08 (RC2.1 by the same rule 1.13, 27 under; FFQ_B/FFQB_B 0.11,
  G0/G1_JACK 0.20-0.39, G0/G1_O1, G0_D, U103-Q2_N, CLK_Q2P, the bank rows 0.94-1.45); uncoupled 9 of 9 gated pairs fail
  (TX clock lane 1 7.33 mm, sampler clocks 5.50/5.20, TX clock lane 0 4.15 at U103's pins (38-46, 68-71); GTP TX0 3.35,
  RX1 2.90, TX1 2.77 at J1's breakout (35-37, 3-13); RFoutA 2.48; RX0 unmeasured: no RX0_P copper U711.4 to J1.5 by
  pair_skew's walk). Asked the coordinator (19:02): the fence width floor (the audit's 0.25 mm or every width) and
  whether the loop lines join the uncoupled gate.
- **The coordinator's rulings (19:05, DECISIONS.md "Agent 20's two follow-ups"):** fence width floor 0.25 mm (narrower RF
  copper reported); LOOP0/1 gated with the lanes; the uncoupled fails checked by hand first (TX clock lane 1's 7.33 mm:
  a 0.5 mm-pitch fan-out may count), a real stretch in an EM box to S6 named, outside every box to the coordinator with
  a breakout change's cost before a planned lane is touched; GTP RX0 a failure until known; a fence step in the
  finish (stitch added none: dry_x3 still 1.08), RC3 to beat RC2.1 by the 0.25 mm measure. Closure first.
- **GTP RX0 (19:06):** KiCad's DRC has RX0_P and RX0_N whole on c15h_s13 and dry_x3: the tool. RX0_P's B.Cu run from
  J1.5 ends at (34.25, 12.23) and the next segment starts at (34.30, 12.40), 0.177 mm away: the copper overlaps (0.2 mm
  tracks), so KiCad joins it; pair_skew's walker parts it. The helper (resumed 19:06) traces the jog to its source and
  writes the fix as build/rc3/patches/lane_ends.patch (not in gen/ while reworks launch), checks the other lanes for
  near-miss ends, sets FENCE_MIN_W 0.25 and UNC_LANES with LOOP0/1, checks the 7.33 mm by hand, and writes
  tools/rc3/fence_vias.py (finish step "fence", after stitch).
- **Helper round 3 (19:06-19:25):** FENCE_MIN_W 0.25 (RC2.1 21 of 29 under, median 1.18; dry_x3 and c15h_s13 22 of 29,
  1.12; narrower RF outer copper listed: 16 nets, 46.6 mm); UNC_LANES with LOOP0/1 (11 of 11 gated pairs fail: loop
  lane 0 N 10.72 mm at U712 (14.5, 72.5) B.Cu, loop lane 1 P 3.72 mm at (57.0, 67.2)). **Hand check: the stretches
  are real by the 0.20 mm definition.** TX clock lane 1's 7.33 mm = 1.77 mm of U103's 0.5 mm-pitch fan-out at 0.30 mm
  edge to edge + 2.25 mm P alone on F (N's via at (40.75, 66.85), P's 2.25 mm on at (40.25, 64.6)) + 3.31 mm on In2 at
  0.34-0.95 mm until they meet at (43.2, 65.95): CLK_Q2's planned lane, outside every kept box. GTP TX0's 3.35 mm: J1's
  0.5 mm pitch at 0.30 mm, a staggered via pair, In3 at 0.45 then 0.26 mm: J1's breakout, outside every box. **New
  finish step tools/rc3/fence_vias.py IN OUT** (finish.sh step "fence", after stitch; GND 0.45/0.25 at FENCE_OFF along
  each side every 1.2 mm, on GND fill on the run's layer and In1/In4, DRC-undo loop; exit 1 if nets in pieces grow): on
  dry_x3 80 vias, 0 refused by DRC, fence_density 22 -> 17 under, median 1.12 -> 1.43 (beats RC2.1's 1.18); KiCad 4
  nets in pieces before and after. Still under: FFQ_A/FFQB_A/FFQ_B/FFQB_B 0-0.12 and ATTIN_A/B 0.95 (no F.Cu ground
  fill beside them), G0/G1_JACK 1.06/0.63, G0_D 1.17, G1_O1 1.35, ROW_BD_IN/BB_OUT/BB_IN 1.32, ROW_BC_OUT 1.43,
  ROW_BC_IN 1.37, ROW_AB_IN/AD_IN 1.45. Vias added inside EM boxes (for S6): bankA 1, bankB 10, lane0 35, lane1 17,
  legs0 4, lineA 3, lineB 2, J701 2, J801 2 (build/rc3/finish/fence_test_dry_x3.log). **The near-miss ends:** RX0_P
  (revb_plan.gtp_escapes' RC2.1 diagonal, the RC3 lane's fan-out started off its centre line, tidy took the diagonal:
  0.175 mm) and P2C_CLK_N (fan-out inside its escape via's pad, tidy took the via: 0.150 mm); the only two on both
  boards. **build/rc3/patches/lane_ends.patch** (gen/pairs._fanout to the piece's centre line; RC3's RX0 stubs straight
  south), untried in a build: for the final rework.
- **The coordinator (19:20, DECISIONS.md "What counts as coupled"):** coupled = the pair's designed gap + 0.05 mm on the
  same layer (lanes 0.15 -> 0.20; other classes their own); a 0.30 mm fan-out is not coupled; the breakout converges
  within the 1.5 mm budget a leg (steepen U103's 1.77 mm if cheap); the staggered via pairs (CLK_Q2 at U103, TX0 at J1,
  outside every box) are the fault: side by side, legs at the designed gap, in the final rework if inside the lane's
  corridor, else costed to the coordinator; sampler clocks at their class gap; loop lane 0 to S6 if in P28's box;
  lane_ends.patch applied by me in the final rework (gen/pairs.py, gen/revb_plan.py are forked). Helper round 4
  (19:22): the rule on each class's gap, the via pairs costed and patched as build/rc3/patches/lane_vias.patch, proved
  in a plan test a20h_pl1 on a gen copy (build/rc3/a20h_gen).
- **z1, z2 done (19:19, 19:21): KiCad 8 nets / 13 links each** (from c15h_s13's 12/16): GND 1, SNS_SCL 4,
  PLL_SYSREFREQ 2, HEAT3_I 1, REF_OUT2N 1, Net-(C501-Pad1) 1, CML_SNS_B 2, FF_NTC_A_P 1; router 8 after the negotiation
  (24 nets, 6 -> 7, undone). SNS_SCL is in pieces because the return-via step ripped its planned copper for a ground
  via (z1 line 895) and the router could not route it again. z2 (analog outer) reads analog_ref 6 nets against z1's 7,
  clk_clear 1 FAIL each: **z2 is the base.**
- **Closure z5 (from 19:21) on z2's board, negotiation, halo, analog outer; SNS_SCL's row relaid (rework.sh):**
  a20_z5s13 (PGID 3000917) and a20_z5s22 (3001420) rip its 7 signal nets + DET_CLK, VTUNE_MON, PLL_SYNC, Net-(Q501-G),
  SPI_SCK (12); a20_z5c (seed 31) rips its 7 + every router net box_nets.py finds in the REF_OUT2N, C501, PLL_SYSREFREQ
  and CML_SNS_B pockets: DET_CLK, VTUNE_MON, PLL_SYNC, Net-(Q501-G), Net-(C122-Pad1), Net-(C515-Pad1), Net-(R532-Pad2),
  Net-(U301-R_N) (15).
- **z5 first passes (19:37):** s13 11, s22 10, z5c 10 in pieces before the repair; the same set in each: CML_SNS_B,
  HEAT3_I, Net-(C501-Pad1), PLL_SYSREFREQ, REF_OUT2N, Net-(Q501-G), Net-(D402-K), S_RX_SEL (+ DET_CLK or VTUNE_MON).
  Ripping a plan-stage local net (Net-(C122-Pad1), C515, R532) relays it as planned: no change (z5c). Lesson for the
  rip list: name a planned wall only to move it with ROWS off; otherwise leave it imported, where the repair may rip it.
- **z3 done (19:50): KiCad 9 nets / 12 links** (from c15h_s8's 13/17): GND, INJ0_N, TX_EN_3V3, PLL_SYNC, PLL_SYSREFREQ 2,
  HEAT3_I 2, Net-(C501-Pad1) 2, FF_NTC_A_N, CML_SNS_B; REF_OUT2N whole (its repair ripped Net-(C122-Pad1): 1 -> 0).
  **Closure z6 (from 19:51, PGID 3030071)** on z3's board: its 8 signal nets + DET_CLK, VTUNE_MON, Net-(Q501-G) (11),
  seed 41, negotiation, halo, analog outer.
- **Relaunched (20:10-20:11, gen without PLL_FAT_OUTER):** a20_z7s13 (PGID 3040034), a20_z7s22 (3040544) on z2's board
  with z5's 12; a20_z7c (3041041) on z2's board: its 7 + DET_CLK, VTUNE_MON, PLL_SYNC, Net-(Q501-G), Net-(C122-Pad1),
  Net-(U301-R_N), Net-(D402-K) (14); a20_z8 (3041536) on z3's board with z6's 11. All negotiation, halo, analog outer,
  ripped planned nets' rows relaid.
- **Helper round 4 (19:22-20:20): rule 27 on each class's designed gap** (lanes gen/pairs.GAP 0.15 -> 0.20; others the
  .kicad_pro class gap: DIFF/Default 0.15, RF 0.25; checks.py UNC_MARGIN line 273, uncoupled 2502): 11 of 11 still fail
  on c15h_s13. **Costs:** CLK_Q2 and CLK_Q0 at U103 need placement (R114 + its via, R132, R133, C146; R137 on N's
  spot); the sampler clocks need placement (R115-R118, C723/C724/C823/C824); TX0/TX1 at J1 are copper inside their
  corridors (build/rc3/patches/lane_vias.patch) but the plan test refuses 99 planned items against 28 (S_FC_TX,
  S_GNSS_EN, F9P_PPS_IN, S_TRIG, three rows at y 0.8) and TX0 only reaches 2.27/2.64, TX1 P 1.93; RX1's is J1's stubs
  (untried); LOOP0's 10.7 mm is P28's EM-verified leg-tie escape (gen/routes.py:2081): S6. lane_ends.patch alone
  refuses 54 (S_PPS_F9PB at RX0's moved vias): not used; RX0 and P2C_CLK_N's near-miss ends get a finish-step jog
  instead (no lane moved). Plan trees a20h_pl0/pl2/pl3 (pruned), gen copies build/rc3/a20h_gen, a20h_gen_e.
  **Asked the coordinator (20:22):** rule the five outside-box stretches a known limit of RC3's placement (recorded for
  the next revision), or a placement 9f + g9 fold (closure from a campaign, about a day). I recommended the former.
- **z7 results (closure step 1 on z2's 8/13; no net gained):** z7s13 KiCad 10 / 13 (SNS_SCL and REF_OUT2N whole now,
  but S_RX_SEL, Net-(Q501-G), Net-(D402-K), VTUNE_MON broke); z7s22 9 / 12 (GND, S_RX_SEL, PLL_SYSREFREQ 2, HEAT3_I 2,
  Net-(Q501-G), Net-(C501-Pad1), Net-(D402-K), CML_SNS_B 2, DET_CLK); z7c router 10 after the widening; z8 (on z3's
  9/12) router 11 in its further repair. **Step 2 (from 22:03): a20_z9s51 (PGID 3112896), a20_z9s52 (3113449)** on
  z7s22's board: its 8 signal nets + VTUNE_MON, PLL_SYNC, SPI_SCK (11), S_RX_SEL's row relaid. If step 2 gains no
  net on any line, closure has stalled by the coordinator's rule: report with the numbers before any fold.
- **Finish rehearsal dry_z2 (22:05-22:41, build/rc3/finish/dry_z2):** finish.sh ends, tp, islands, pll, stitch,
  fence, grow + gates.sh end to end on z2's board. gates.sh exit 2 (24 gates, 13 FAIL, 1 ERROR: dc's heater-4 MODEL
  GAP). checks.py: edge_stitch 21 mm in 4 gaps (RC2.1 718), fence_density 15 of 29 under (median 1.49), mask_dams 0,
  anchor 0, heater Tj and thermal PASS (P2f 4.16 ps); FAIL power_vias 95, fast_return 42, shunt_gnd 8, gnd_pad_via 3,
  ep_vias U416 (pour 1 via of 2), lane_match (corner 5.4), uncoupled 11/11, return_vias 39, pair_planes 4/23, pdn
  13/50, cavity 2 modes, sheet (not hugged yet), drc 43 items. **dc's heater-4 gap:** none on z2 raw, pll, stitch,
  fence; grow_vias enlarged Net-(R545-Pad2)'s two vias 0.45/0.25 -> 0.6/0.3 (KiCad has the net whole): dc_gap2 tests
  them put back. **tools/rc3/retune.py (new; finish step "tune" after "ends"):** gen/tune.report/match again once
  RX0 is joined: RX0 -6.0 -> 0.0 ps, loopback 0 + RX0 -5.6 -> +0.3, lane match 0.1 ps [0.0, 3.5]; unconnected 13 -> 13.
- **Closure stalling (22:50, reported to the coordinator with a g9 proposal):** z9s51/z9s52 router 11 in the wider
  repair (from z7s22's 9), z8 router 10. The same pads walled by planned copper in every step: HEAT3_I (R528.2),
  CML_SNS_B (R462.1, R395.2), Net-(C501-Pad1) (C501.1), PLL_SYSREFREQ (R148.1), with Net-(Q501-G), Net-(D402-K),
  S_RX_SEL, DET_CLK changing places. Proposed: a plan-point trial of those 8 negotiated on g8b (n5's recipe), fold as
  g9 if all whole with the rails whole, plan test pb13, campaign c16, closure from its best. Awaiting the ruling.
- **The coordinator (22:45): run the g9 trial and, beside it, a soft-row rework; whichever closes first wins.** Rows
  planned for an electrical reason stay hard (lanes, rails, the REF IN network, OSCin, REF_FILTA, REF_SQIN, SQ_P,
  FFQ_B, INJ1_P, the clocks, the planned ground joins); a board closed this way passes every gate and its
  re-negotiated nets are written back as g9. Moving walling rows pad by pad only if both fail.
  - **a20_g9t (PGID 3250717, from 22:47):** the 8 (HEAT3_I, CML_SNS_B, Net-(C501-Pad1), PLL_SYSREFREQ, Net-(Q501-G),
    Net-(D402-K), DET_CLK, REF_OUT2N) at the plan point on g8b, negotiated, kept and dumped
    (build/rc3/runs/a20_g9t/a20_g9t_rows.json), stop after the rails.
  - **a20_zs61 (3251724), a20_zs62 (3252285), from 22:48:** z2's board, rip the 8 + MON_5V, MON_2V5_CML, SNS_SCL,
    SNS_SDA, Net-(U501B--), FF_NTC_B_N, SPI_MOSI, REF_MON_AC, REF_MON_BIAS, DET_A, HEAT_ARM (19), those 11's rows left
    out (rework.sh's new ROWS_SOFT; MAX_NETS=24 for this step), negotiation, halo, analog outer.
  - **g9 trial result (23:08): not folded.** At the plan point (no router copper) 4 of 8 stay in pieces after the
    negotiation: HEAT3_I, CML_SNS_B, PLL_SYSREFREQ, Net-(D402-K), walled by the plan's own copper; the 4 that route
    (C501, Q501-G, DET_CLK, REF_OUT2N) make the rails stage refuse 58 items (pb12: 0).
  - **What walls the four on the plan (a20_g9t/rails.kicad_pcb, other nets within 1.2 mm of the pad):** R528.2 (HEAT3_I,
    F): MON_2V5_CML F, Net-(U501B--) F/In3/via, SNS_SDA B, HEAT1_I In2. R462.1 (CML_SNS_B, B): FF_NTC_B_N B,
    +5V_HEAT In3, ROW_BD_IN F. R395.2 (CML_SNS_B, B): FF_NTC_B_N B, SNS_SCL In3, PPS_3V3 In3, INJ1_P F, Net-(U301-R)
    B/F/via, +2V5_CML. R148.1 (PLL_SYSREFREQ, F): SNS_SDA F, +3V3_PLL F/via, RFoutAM F, PLL_CSB B, REFBUF_SEL In3,
    +3V3_RF B. D402.1 (Net-(D402-K), F): SNS_SDA B, VIO B/F/In3/via, +3V3 F/via, FC_RX B, R_GA In3. **SNS_SDA's n5 row
    walls three of the four, FF_NTC_B_N's both CML_SNS_B pads:** option (3) starts with re-planning those two rows.
  - **zs61/zs62 first passes:** 9 in pieces each; HEAT3_I, CML_SNS_B, PLL_SYSREFREQ, D402-K, Q501-G, DET_CLK route now;
    the soft nets SNS_SCL, SNS_SDA, MON_5V, DET_A, FF_NTC_B_N fail instead, with C501, REF_OUT2N, HEAT4_I.
  - **z8 done: KiCad 10 / 10** (z3 9/12: no gain).
  - **dc's heater-4 gap:** confirmed from the grown vias (7_grow: 1 gap; the same with Net-(R545-Pad2)'s two vias back
    to 0.45/0.25: 0). **A model bug** (helper, 23:10): the B.Cu end at (19.1, 45.5) on R546.1's rounded corner has a
    bare cell; network.cell_node's square window put its node on the 0.6 mm via land, and the cap-tap loop skipped
    R546.1 (dd == 0). **build/rc3/patches/pi_via_tap.patch** (sent to the coordinator 23:12): an end on a pad or land
    whose node is over a cell off it gets an h/2 cap link; 7_grow 1 -> 0 gaps (link 2.80 mV), grow_back identical,
    c15h_s13 figures identical, test_pi PASS. Not for folding: pi_reach_circle.patch (a second square-window effect,
    about 0.37 mV on heater 4, moves others up to 0.9 % unexplained). **pi_via_tap applied and pushed by the
    coordinator (23:15, parity PASS; the ECP5's dc.py output identical).** c15h_s13 has a +5V MODEL GAP with or
    without; z2's board (raw, pll, stitch, fence) has none: to check again on the closed board. **Closed (agent 22,
    2026-12-10 06:23): it was +5V_HEAT's broken feed** (the plan's F.Cu feed meeting the 'entry' pour edge to edge, see
    agent 22's state). dc.py --only +5V: c15h_s13 1 MODEL GAP (+5V, a sink cut off), c16_s22 (the same break) 1, zt91
    (+5V_HEAT whole) 0; c15h_s13's KiCad list has +5V_HEAT at (68.70, 54.50) and its log tidy's two trims of the feed.
- **Option 3 prepared (23:10; the coordinator: start it, fold only if zs61/62 fail):** on pb12's planned board the
  four pads' walls are the same as on g9t (tools/rc3/pad_walls.py BOARD R REF.PAD ..., new): every soft wall is an n5
  negotiation row (rc3_slow "from" a18_n5): SNS_SDA (R528.2 B, R148.1 F, D402.1 B), FF_NTC_B_N (R462.1 B, R395.2 B),
  MON_2V5_CML and Net-(U501B--) (R528.2 F, U501B-- also In3 and a via), SNS_SCL and PPS_3V3 (R395.2 In3), VIO (D402.1,
  a rails-stage n5 row); REFBUF_SEL (a17 trial, R148.1 In3). The hard ones beside them (ROW_BD_IN, INJ1_P,
  Net-(U301-R), RFoutAM, PLL_CSB, +3V3_PLL, +2V5_CML, +3V3, +3V3_RF) need not move: each pad has a soft row on the
  side its exit would take.

### State at hand-back (2026-12-09 23:12)

- **Running (build/rc3/a20_pgids.txt; stop with kill -- -PGID):** a20_zs61 (3251724) and a20_zs62 (3252285), the
  soft-row closure on z2's board (first pass 9 each, in their repair); a20_z9s51 (3112896) and a20_z9s52 (3113449),
  step 2 on z7s22's board (router 11 in the further repair: behind) ended at 23:11 with no result (stopped after the
  hand-back, not by agent 20; their runs can be deleted). Only zs61/zs62 run; the helper has finished.
- **Best boards (KiCad nets / links):** a19_z2 8 / 13 (the base: GND, SNS_SCL 4, PLL_SYSREFREQ 2, HEAT3_I, REF_OUT2N,
  Net-(C501-Pad1), CML_SNS_B 2, FF_NTC_A_P); a20_z7s22 9 / 12; a19_z3 9 / 12. Closure stalled on the plan's own walls.
- **gen/ now:** g8b rows (rc3_slow.json 1de5ec192f5d) + the silk name block (silk._ident_block) + the audit's text
  changes; PLL_FAT_OUTER withdrawn. Patches not in gen/: lane_ends.patch (replaced by finish step "ends"),
  lane_vias.patch (not to fold: the coordinator's ruling).
- **Tools new today:** pocket_walls.py, pad_walls.py, hole_keepout.py, widen_net.py, join_ends.py, retune.py; the
  helper's gates.sh, gate_lib.sh, fence_vias.py and checks.py rules 26 (fence_density) and 27 (uncoupled).
  rework.sh: ripped planned nets' rows relaid (ROWS_ALL, ROWS_SOFT, MAX_NETS). finish.sh steps: ends, tune, tp,
  islands, pll, stitch, fence, grow, then gates.sh (exit 0/1/2).
- **Next, in order:**
  1. zs61/zs62 end: tools/rc3/kicad_pieces.py on each. If one closes (0 by the router and KiCad, GND included, rails
     whole): its routes for the 11 soft nets and the 8 become g9 (tools/rc3/net_rows.py on those nets, fold into
     gen/rc3_slow.json replacing their rows; plan test pb13: 0 refused, rails whole); check the four pads there.
  2. If not: option 3. Re-plan SNS_SDA's row clear of R528.2, R148.1 and D402.1's exits, FF_NTC_B_N's clear of
     R462.1/R395.2, MON_2V5_CML/U501B-- clear of R528.2 (use zs61/62's routes for them where whole, else a trial of
     those rows with DRONECHIRP_SLOW_SKIP on them and the four pads' nets in DRONECHIRP_TRIAL_PLAN); plan test (0
     refused, rails whole); fold as g9; rework z2's board on g9 with the four pads' nets and the moved rows ripped
     (rework.sh relays the moved rows).
  3. The closed board: the final rework on today's gen (silk name, J1's mask, the audit's sheet text, 80 x 161.5);
     anchor_check; then `tools/rc3/finish.sh FINAL BOARD` (rehearsed on z2: build/rc3/finish/dry_z2), then
     `translate_board.py IN OUT --hug` and `--check` (140 x 235 at (25, 15)), the silk read (top: name 1.5 mm, Jason,
     date; back: full block), hole_keepout.py, the S6 list (EM boxes: plan_in.py BOXES + the four launches; fence
     vias added per box are in fence_vias' log), the RC2.1 table (checks.py RC2.1 BOARD --compare, plus each failing
     gate's RC2.1 number by the same tool, the coordinator's list: power_vias, fast_return, return_vias, shunt_gnd,
     gnd_pad_via, pair_planes, pdn, cavity; thermal timing against RC2.1's 2.5/3.4 ps), the +5V MODEL GAP question,
     and the uncoupled items 1-5 under "next revision" with the helper's costs.
- **Safe to delete:** build/rc3/runs/a20_z9s51, a20_z9s52 once stopped; a20_z7s22 once a line closes from z2;
  build/rc3/a20h_gen, a20h_gen_e and runs a20h_pl0/pl2/pl3 (the lane-via trials, ruled out); build/rc3/finish/dry_x3.
- **The audit's changes (the coordinator, 20:45; none changes the netlist or a pb12 verdict):** build/budget.json and
  sim/budget.py are RC3's ("power"; RC2.1's kept as "power_rc21": U405's input sink 126 -> 93 mA, J1.40 1.454 A at full
  heat); sim/pi/cases_pod.py (LTC6957-1 0 mA on RC3, U410's pin-14 sink 10 uA); gen/sch_control.py, gen/sch_heat.py and
  frozen_hw_rc3_9m/control.kicad_sch's power note text (netlist identical: 916 parts, 631 nets).
- **The audit, second change (20:50):** notes no longer describe the squarer; gen/board_info OUTLINE_DESC and the sheet
  comment say 80 x 161.5 mm under RC3 (the title block changes at the final rework: check it in the finish).
  thermal_gate.sh reads the heater total from build/budget.json (9.98 W, RC3). **The audit's thermal timing on pb12:
  3.4 ps nominal, 4.1 worst, against RC2.1's 2.5 and 3.4:** under the 4.6 gate but behind RC2.1; to judge on the
  closed board against the floor rule and bring to the coordinator.
- **+3V3_PLL fixed by copper (20:42): 1.158 % -> 0.897 % on z2's board, DRC clean.** widen_net.py on all four routing
  layers, tracks of 0.25 mm or more, ~1 mm pieces, ladder 1.6 ... 0.4 mm, fine-pitch chips' pins (pads under 0.8 mm
  apart) kept at their width within 1 mm: 6.9 mm at 1.6, 1.0 at 1.4, 7.8 at 1.2, 37.3 at 1.0, 108.6 stay 0.8; KiCad's
  unconnected 13 -> 13; copper_short PASS; analog_ref 6 nets as before, clk_clear 1 FAIL as before, cp_ground,
  decoupling, sma_legs, drain_guard PASS (build/rc3/a20/pllw_z2v2). Earlier trials read lower (0.62-0.64 %) but left
  shorts: KiCad's DRC names one of several overlapping tracks of a net, not always the wide one, so the step-down
  loop now also steps every widened piece near an offending position, and a last sweep returns any still near one to
  its own width. **finish.sh step "pll"** (after islands, before stitch) runs it on the closed board.
- **The coordinator (20:30, DECISIONS.md "The uncoupled stretches outside the EM boxes stay as laid for RC3"):** no
  placement 9f, no g9 fold, no lane_vias.patch. The gate stays 1.5 mm; items 1-5 (CLK_Q2, CLK_Q0, the sampler clocks,
  TX0/TX1, RX1) are a known limit of RC3's placement, closed by a model on S6's list (serdes_eye and clock_paths on the
  closed copper at each stretch's measured gap and layer: the TX eye at the flip-flops keeps RC2.1's 63 ps window on
  both lanes; each 3.75 GHz clock's swing at the flip-flop inputs within 0.5 dB of the designed-gap path; a fail
  brings (b)). LOOP0 on S6's list. The near-miss-end join step replaces lane_ends.patch. The finish report lists the
  five under "next revision" with the costs.
- **tools/rc3/join_ends.py IN OUT [--nets ...] (new, 20:35; finish.sh's first step "ends"):** a track end of a net
  meeting nothing of its own (no track end, via centre or pad) with another such end of the net and layer 0.03-0.30 mm
  away gets a jog track at the narrower width; KiCad's DRC must not get worse, the unconnected count must not grow
  (exit 1). On c15h_s13: 15 near-miss pairs, all joined (RX0_P 0.175 mm, P2C_CLK_N 0.150, LOOP1_N 0.190 at (56.78,
  66.35), FF_NTC_A_P 0.248, S_REF_MON 0.277, and rail overlaps), unconnected 16 -> 16.
- **+3V3_PLL on the finished board: tools/rc3/widen_net.py IN OUT NET [--widths 1.6,1.2,1.0] [--layers ...]** (new,
  20:13): the net's tracks of 0.35 mm or more cut into ~2 mm pieces, all set to the widest, KiCad's DRC steps each
  offending piece down (then back to its own width); refilled; KiCad's unconnected count must not grow. On z2's board,
  F.Cu/B.Cu only: 15.0 mm at 1.6, 7.9 at 1.2, 31.4 at 1.0, 65.9 stay 0.8; unconnected 13 -> 13; dc.py 1.158 % ->
  1.100 %: not enough. dc.py's map: the drop spreads along the whole west detour (U404 east to (62, 12) and back, In2
  down x 30, B.Cu, F.Cu round x 7 to y 75, In2 to U102: about -12, -20, -27, -35, then 7 mV in U102's pin fan-out);
  the In2 legs are thin copper. Trial with In2/In3 too (pllw_z2all, from 20:17).
- **Closure z4 (18:52-20:10, crashed at the widening: PLL_FAT_OUTER):** c15h_s13, z1's 11 nets plus DET_CLK, VTUNE_MON, PLL_SYNC (pocket walls),
  every plan-point/rails-stage row relaid as planned (hard) copper, seed 21, negotiation and halo. First pass 14 in
  pieces against z1's 10 (+3V3, F9PA_SDA_C, VTUNE_MON, Net-(Q501-G), Net-(D402-K) more): hard rows take the repair's
  freedom to rip a planned net's copper as a wall. **rework.sh's default since 19:10: only the ripped planned nets'
  rows relaid (ROWS_ALL=1 for every row).**
- **+3V3_PLL (step 2):** pb10's line went east (U404 -> (62, 12) B -> x 73 F -> x 70-71 B/F -> x 78 F -> In2 west at
  y 74-76 to U102); g8's rails stage goes west round x 3-9. On pb12's planned board pb10's line is blocked by SNS_SCL's
  and SNS_SDA's planned rows (In2 near (48-52, 77-80), In3 near (68, 28-34), B.Cu near (68.8, 16.2)) and HEAT1_I.
  dc.py's what-if on c15h_s13's finished board (`--only +3V3_PLL --widen`): 1.162 % as routed, 0.956 % with the trunk at
  1.0 mm, 0.804 % at 1.2, 0.556 % at 1.6. ~~gen/routes.PLL_FAT_OUTER~~ (18:16-20:10,
  **withdrawn**): the router's widest width class is 1.0 mm (router.CLASSES "huge"), so a 1.6 mm fatten raised
  ValueError at the widening stage: a20_z4 crashed there at 20:10, and z5s13, z5s22, z5c and z6 (launched with it)
  were stopped and relaunched as z7s13, z7s22, z7c and z8 on the fixed gen. routing.fatten keeps its `layers` argument.
  The PLL feed's extra copper goes onto the finished board instead (step 2).
- **Silk, the board's name the largest (gen/silk._ident_block, 18:20):** each identity block is now two KiCad texts: the
  board's name at 1.5 times the lines' size, the rest (Jason Gallicchio, date, URL, licence as room allows, IDENT_RC3's
  order) under it, or beside it for a block turned 90 degrees; _drop_names knows both, so a re-run is idempotent. On
  c15h_s13's board: top DroneChirp-TXR 1.5 mm / Jason Gallicchio / 2026-12-09 (URL dropped for room) at (44.5, 137.5);
  back the full block at (17.9, 112.7). Every rework from 18:20 carries it.
- **mech/parts.py:** NetTie-2_SMD_Pad0.5mm (RC3's NT401) given a 0 mm height. RC3's cover builds in
  build/rc3/cover_rc3 (gen and the frozen netlist linked, placement 9e, a copy of mech/; model boxes remade for RC3's
  R_0603), so the main tree's mech/ outputs (RC2.1's) stay as they are until the install.
- **CostasLink's two lessons of 2026-12-09 on the pod (18:25):** (1) a switching regulator's small input capacitor: the
  pod has none (U404-U406 TPS7A9401 and U901 LP5907 are LDOs; the heaters' pass devices run linear): not applicable,
  listed with that reason. (2) **tools/rc3/hole_keepout.py BOARD [--r 3.2]** (new; exit 1 on a fail): other nets' copper
  within 3.2 mm of a mounting hole's centre on F.Cu/B.Cu (tracks, vias, pads, fills). c15h_s13 and y1: H1-H4 clear
  (nearest S_FC_CTS on B 3.40 mm from H1, ISNS_PLL on F 3.50 from H2, Net-(D101-A1)'s R101.1 4.15 from H3).
- **The sheet:** a routed RC3 board sits on RC2.1's 140 x 225 page at (30, 15); the hug rule (translate_board --fit)
  asks 140 x 235 with the corner at (25, 15) (the drawing 101.5 x 172.5 mm: 6.2 mm left for the SMAs, 15.3 right for
  the stack-up block). Not changed in gen/board_info (a rework imports SRC's copper at the old origin): the finish runs
  `translate_board.py IN OUT --hug` on the closed board, then `--check`.
- **RC3's cover (18:27, finish item "the cover"):** built for the 161.5 mm board in build/rc3/cover_rc3 (mech/board.scad
  L = 161.5; DRONECHIRP_REV=rc3, placement 9e; mech/parts.py gained heights for RC3's NetTie-2_SMD_Pad0.5mm, TI
  DSG0008A (TPS22975) and RTE0016D (ADS112C04), each 0.8 mm max from its data sheet; model boxes remade for R_0603).
  check_cover PASS: nothing touches the shells, foams or caps; smallest clearance 0.17 mm to the shells, 0.60 to the
  foams, 0.55 to the caps; mating 0.53; 67.6 g. Renders and plans in docs/images/rc3/mech/ (with check_cover_rc3.txt);
  the STLs and foam DXFs in build/rc3/cover_rc3/mech/, for the install.

### Pod layout agent 21's state (2026-12-09/10, kept current)

- **Task:** RC3 from agent 20's hand-back (above) to "ready to install": closure to 0 nets in pieces (router and
  tools/rc3/kicad_pieces.py, GND included), the final rework on today's gen/, then the finish to the coordinator's bar.
  Not to install into hardware/. PGIDs: build/rc3/a21_pgids.txt.
- **Adopted (23:15):** a20_zs61 (PGID 3251724), a20_zs62 (3252285), the soft-row closure on z2's board, in their repair.
- **Option 3's plan trials (from 23:14, beside zs61/62; fold only if both fail):** on g8b, the four plan-walled pads'
  nets (HEAT3_I, CML_SNS_B, PLL_SYSREFREQ, Net-(D402-K)) first at the plan point, then the walling n5 rows re-planned
  round them (DRONECHIRP_SLOW_SKIP + TRIAL_PLAN, negotiated, dumped, stop after the rails):
  a21_g9a (3265742) re-plans SNS_SDA, FF_NTC_B_N, MON_2V5_CML, Net-(U501B--); a21_g9b (3266239) also SNS_SCL and
  PPS_3V3 (R395.2's In3 walls); a21_g9c (3266727) as g9a with SNS_SDA's run kept to In3 (TRIAL_INNER).
  - **First passes (23:27):** HEAT3_I, CML_SNS_B, PLL_SYSREFREQ whole at the plan point in all three (the walls were
    the four n5 rows); **Net-(D402-K) still walled, now at its other pad R439.2** (F.Cu pocket (32.3-34.8,
    114.4-116.0), every via spot banned: HEAT_ARM's planned n5 track x5, C421's pads, R439.1; via-class copper
    BAND_A_V2 B, REFBUF_SEL In2, FF_EN_A B, all planned). Net-(U501B--) walled at R528.1 by HEAT3_I's new In3 run and
    MON_5V's planned row. **After the negotiation (23:32, g9a and g9c): 7 of 8 whole, D402-K alone in pieces** (its
    wall is a planned row, which the trial's negotiation does not move).
  - **a21_g9d (3276822, 23:29)** re-plans HEAT_ARM and MON_5V too (six rows); **a21_g9e (3277316, 23:30)** all 11 soft
    n5 rows (HEAT_ARM, MON_5V, MON_2V5_CML, Net-(U501B--), FF_NTC_B_N, DET_A, REF_MON_AC, REF_MON_BIAS, SPI_MOSI,
    SNS_SCL, SNS_SDA) round the four pads' nets.
  - **Whole-row re-plans move the rails (23:38-23:45): g9a and g9c not folded; g9b, g9d, g9e stopped (23:48).** g9a: plan
    point 0 refused, but after the rails 149 rails-stage items refused (pb12 28) and HEAT1_I, HEAT2_I, HEAT4_I,
    Net-(R520-Pad2), Net-(R543-Pad2) in pieces; g9c (SNS_SDA on In3): 101 refused, HEAT2_I and Net-(R520-Pad2) in
    pieces. Re-routing SNS_SDA's 150 items changes where the rails (sense lines, heater links) go, and the rails-stage
    rows planned against the old rails are refused.
- **The local cut (tools/rc3/cut_rows.py SLOW_IN SLOW_OUT BOARD --pads ... --nets ... --r R, new 23:38):** only the soft
  rows' items within R mm of the walled pads are taken out of the plan; a trial routes the walled pads' nets first, then
  rejoins the cut nets' gaps (fold: fold_stages.py --plan for the pad nets, --append for the cut nets). At 1.3 mm round
  R528.2, R462.1, R395.2, R148.1, D402.1, R439.2: 27 items (SNS_SDA 9 of 150, FF_NTC_B_N 5, Net-(U501B--) 4, HEAT_ARM 5,
  MON_2V5_CML 1, SNS_SCL 1, PPS_3V3 2); at 2.0 mm 44 (MON_5V 4 too). Gen copies build/rc3/a21/gen_c13, gen_c20.
  **a21_g9L13 (3285019) and a21_g9L20 (3285538), from 23:40:** the four pads' nets, then the cut nets, negotiated.
  - **g9L13 / g9L20 (00:00-00:12):** all four pads' nets whole at the plan point (D402-K too, now that SNS_SDA's and
    HEAT_ARM's items at D402.1/R439.2 are cut); after the negotiation g9L13 11 of 11 but D402-K (HEAT_ARM whole), g9L20
    11 of 12 but HEAT_ARM (D402-K whole): the two contend at R439/R440. **The rails still move:** g9L13 82 rails-stage
    items refused (pb12 28: 60 new, 6 gone; refused by +3V3_RF 35, +5V 14, +2V5_CML 9, HEAT4_I 10, +3V3 4) and HEAT2_I
    in pieces: **HEAT3_I's new route walls R517.2** (HEAT2_I's pad 2.3 mm from R528.2; both to U407's pins 20/21);
    g9L20 123 refused, HEAT2_I and Net-(R543-Pad2) in pieces. Any copper added at the plan point moves the router's
    rails, and the nine rails-stage rows (n5's after-the-rails negotiation: TX_EN_3V3, S_TRIG, S_REF_MON, S_RX_SEL, VIO,
    F9PB_3V3, SNS_CML, SZG_SCL, SZG_SDA) were planned against the old rails.
  - **n5's recipe on the local cut (from 00:05):** gen copy build/rc3/a21/gen_c13b (1.3 mm cut at the six pads and
    R440.1, DET_A and BAND_A_V2 added: 32 items); TRIAL_PLAN HEAT3_I, HEAT2_I, CML_SNS_B, PLL_SYSREFREQ, Net-(D402-K),
    then the nine cut nets; the rails-stage rows skipped and re-trialled after the rails, negotiated. **a21_g9M
    (3306551)** re-trials all nine; **a21_g9N (3307054)** keeps VIO's and F9PB_3V3's (power) rows and re-trials the seven
    signal ones.
  - **g9M / g9N (00:05-00:27):** plan point 13 of 14 whole after the negotiation (HEAT2_I with HEAT3_I now; D402-K left,
    HEAT_ARM whole); after the rails: g9M's nine re-trialled all whole (0 rails-stage items refused), g9N's seven whole
    and 4 of VIO's/F9PB_3V3's kept items refused (pb12 28); **rails in pieces: HEAT1_I** in both (R506.2, beside the new
    heater routes; U407's sense pins 16, 19, 20, 21 sit side by side). A TRIAL_AFTER_RAILS run saves
    trial_after_rails.kicad_pcb and exits (no rails.kicad_pcb). Note: an unfilled planned board shows pour-fed nets
    (VIO) in pieces by KiCad's connectivity; compare plan tests by the router's own counts.
  - **a21_g9P (3324223) and a21_g9Q (3324718), from 00:36:** all four heater sense lines (HEAT3_I, HEAT2_I, HEAT1_I,
    HEAT4_I) at the plan point with the rest; g9P as g9N (VIO/F9PB_3V3 rows kept), g9Q as g9M (all nine re-trialled).
  - **zs61 / zs62 ended (00:55): KiCad 6 nets / 9 links each** (z2 8/13): GND (D404.1), HEAT4_I, SNS_SCL 2/4, SNS_SDA
    3/1, Net-(C501-Pad1), FF_NTC_B_N; the four plan-walled nets whole; their negotiation 5 -> 9, undone. **zs61 is the
    best board** (build/rc3/runs/a20_zs61). C501.1 (38.42, 95.07, F) is boxed there by REF_FILTA and SQ_P (F/In3/vias,
    hard) and Net-(C515-Pad1) (planned local net); g9t routed C501 at the plan point, so g9 plans it too.
  - **The coordinator (00:58):** g9Q (VIO and F9PB_3V3 re-trialled) may fold instead of g9P only if their rows keep
    layer, width class and feeds, dc.py on pb13 passes VIO (3 %) and F9PB_3V3's limit with no new IPC row, and
    decoupling and power_vias are no worse than pb12. **SNS_CML is planned for an electrical reason** (+2V5_CML's remote
    sense, RC3_PLAN: 0.15 mm on In3 between ground fills, 0.35 mm or more from any fast net, one track on the lane-1
    bridge, its pin-8 via and R481 at the sense point unchanged): a re-trialled route must keep those terms before
    folding, else SNS_CML's old row stays hard. g9N's re-trialled SNS_CML (196 mm: F 41.9, In2 21.1, B 8.5, In3 124.5,
    15 vias, against g8b's 162 mm with 10 vias) does not show it: **SNS_CML's row is kept hard; g9P/g9Q/g9R not to
    fold** (g9R stopped 00:57).
  - **a21_g9S (3337307) and a21_g9T (3337811), from 00:57:** plan point the four heater lines, CML_SNS_B,
    PLL_SYSREFREQ, Net-(C501-Pad1), Net-(D402-K), then the nine cut nets; after the rails only the six signal rows
    re-trialled (TX_EN_3V3, S_TRIG, S_REF_MON, S_RX_SEL, SZG_SCL, SZG_SDA); VIO, F9PB_3V3, SNS_CML rows hard. g9S lays
    SNS_CML's row at its rails stage; g9T lays the same row at the plan point (gen copy build/rc3/a21/gen_c13s), so
    the moved rails go round it.
  - **g9P / g9Q (all four heater lines planned, SNS_CML re-trialled; ended 01:10): rails in pieces none** (g9P 6
    rails-stage refused, g9Q 0); not to fold (SNS_CML). **g9S (SNS_CML's row at its rails stage): rails whole, 18
    refused, 5 of them SNS_CML's: not to fold. g9T (SNS_CML's unchanged row at the plan point): plan point 0 refused
    (1456 items), 16 of 17 whole after the negotiation (C501 and all four heater lines; D402-K left to the router),
    rails whole, rails stage 6 refused (VIO 4, F9PB_3V3 2; pb12 28), the six signal rows re-trialled after the rails
    all whole (negotiated 2 -> 0).** Folded (build/rc3/a21/fold_g9.sh) to build/rc3/rc3_slow_g9.json (112b6d2368fa;
    92 nets, 2746 items; VIO, F9PB_3V3, SNS_CML rows identical to g8b's), **not installed**: g9T moves existing n5 rows
    inside EM boxes (the six re-trialled signal rows in bankA/B, legs0/1, lane0/1, lineB; FF_NTC_B_N's cut in bankB),
    which the coordinator's bounds ask about first (asked 01:33).
  - **a21_g9U (3354078) and a21_g9V (3354575), from 01:31:** as g9T, but the n5 after-the-rails rows laid unchanged at
    the plan point (no re-trial: g9U all nine, g9V the seven signal ones with VIO/F9PB_3V3 left at the rails stage).
    If the rails stay whole, the only existing row moved in a box is FF_NTC_B_N's 3 items at R462.1 (bankB), CML_SNS_B's
    walled pad (R462.1 and R395.2 themselves lie in bankB and legs1).
  - **The coordinator (01:40, DECISIONS.md):** FF_NTC_B_N's 3 items at R462.1 in bankB may move (bankB to S6 with them
    named); g9T's six signal rows may move in the boxes only if g9U/V break the rails, provided (a) own class and
    clearances, (b) no new run beside or across an RF, lane or clock structure (same or facing layer) against g8b, each
    listed with length and gap, (c) each touched box on S6's list with the moved items counted. Install g9, pb13 with
    plan_gates, g9 reworks on zs61 and z2 approved; keep g8b's file. fast_return must end clearly ahead of RC2.1 (40).
  - **tools/rc3/moved_rows.py OLD_SLOW NEW_SLOW OLD_BOARD NEW_BOARD [--json] (new, 01:45):** per box, each net's row
    items removed/added (item (c)); every added line's runs (30 degrees, 1.0 mm or more) and crossings within 0.5 mm of
    RF/DIFF-class, lane or clock copper on its layer or the facing inner layer, against the removed lines' on the old
    board; NEW ones listed (item (b)), exit 1. **On g9T: 14 NEW**, among them SZG_SCL beside TX0_P 5.34 mm at 0.20 mm on
    In3 (a switching net by a lane), PLL_SYSREFREQ by REFCLK2_P 2.40 mm at 0.33 mm, S_RX_SEL by INJ1_P 1.93 mm at 0.35
    (B), HEAT1_I by P2C_CLK_P 7.08 mm at 0.29 (In3; on zs61 the router's HEAT1_I runs 9.7 mm there at 0.29, a slow
    net clk_clear lists). g9T fails (b) as it stands.
  - **g9U / g9V plan point (01:45): 2162 / 1930 planned items laid, 0 refused** (the after-the-rails rows unchanged).
  - **g9U / g9V rails (01:53):** g9U rails in pieces Net-(R543-Pad2) only (R544.1 boxed by +5V's moved B copper), no
    rails-stage rows left to refuse; g9V +5V and Net-(R543-Pad2) in pieces, 17 refused. **a21_g9W (3365081, 01:54-02:15):
    g9U with Net-(R543-Pad2) (heater 4's string link, legs0) at the plan point too: plan point 0 refused (2162 items:
    every n5 after-the-rails row unchanged, laid before the rails), 17 of 18 trial nets whole after the negotiation
    (D402-K left to the router), rails in pieces none, no rails-stage row.**
- **Plan g9 (02:15) = build/rc3/rc3_slow_g9.json (fae6ad25a948), installed as gen/rc3_slow.json; g8b kept at
  build/rc3/rc3_slow_g8b.json** (g9T's fold kept as build/rc3/a21/rc3_slow_g9T_candidate.json, not used). From g8b:
  - cut_rows.py at 1.3 mm round R528.2, R462.1, R395.2, R148.1, D402.1, R439.2, R440.1 (32 items of SNS_SDA,
    FF_NTC_B_N, MON_2V5_CML, Net-(U501B--), HEAT_ARM, SNS_SCL, PPS_3V3, DET_A, BAND_A_V2), each rejoined by g9W
    (fold_stages --append);
  - new plan nets in g9W's order: HEAT3_I, HEAT2_I, HEAT1_I, HEAT4_I, Net-(R543-Pad2), CML_SNS_B, PLL_SYSREFREQ,
    Net-(C501-Pad1) (fold_stages --plan; D402-K left to the router);
  - the nine n5 after-the-rails rows (TX_EN_3V3, S_TRIG, S_REF_MON, S_RX_SEL, VIO, F9PB_3V3, SNS_CML, SZG_SCL,
    SZG_SDA) unchanged, now laid at the plan point (no "stage");
  - a "local" GND row: D404.1's 0.2 mm F join to a via at (20.40, 18.55).
  93 nets, 2666 items. Recipe: build/rc3/a21/fold_g9.sh a21_g9W build/rc3/a21/gen_c13U/rc3_slow.json OUT
  'HEAT3_I,...,Net-(D402-K)' ''.
  - **In the EM boxes (moved_rows.py, build/rc3/a21/moved_g9.json): existing rows moved only FF_NTC_B_N in bankB
    (3 removed, 8 added; ruled 01:40) and SNS_SCL in legs1 (1 removed, 4 added: its In3 item at R395.2, CML_SNS_B's
    other pad, the same case);** new plan nets added: CML_SNS_B bankB 33 + legs1 3, PLL_SYSREFREQ bankB 25, HEAT1_I
    bankB 16 + legs1 23 + lineB 3, HEAT4_I bankA 20 + lineA 9, SNS_SDA's rejoin bankA 16, C501 bankB 3, R543-Pad2 legs0
    5. Runs beside structures, all from new plan nets: HEAT1_I by P2C_CLK_P 7.08 mm at 0.29 (In3; zs61's router copper
    9.7 mm), PLL_SYSREFREQ by REFCLK2_P 2.40 mm at 0.33 (In3) and a crossing of U104-OUT1_P (0.21 mm of row at 0.36).
- **D404.1's via moved (02:23): pb13's first try refused the GND via at (20.40, 18.55)** (D403.2: the router sees pads
  as their bounding boxes, and needs 0.225 + 0.16 mm to them), while its join was laid: a dangling stub. pb13 and the
  first r81-r83 (02:15-02:22) stopped and removed. A search by the router's own test on a21_g9W's planned board
  (ISNS_GNSS's router copper aside) gives **a via at (21.05, 17.40)**, 2.0 mm north of the pad with a straight 0.2 mm F
  join, no rule area; the GND row now lays the via first. **g9 = 342749375aa7** (build/rc3/rc3_slow_g9.json =
  gen/rc3_slow.json). Relaunched 02:23: the local stage lays 31 items, 0 refused, in pb13 and all three reworks.
- **Plan test pb13 (PGID 3380186, 02:23-02:41): PASS on refusals.** early 142, lanes 10 of 10, local 31 (D404.1's via
  and join), plan 2493, all 0 refused; no rails-stage rows left; **rails in pieces: none** (pb12: 28 refused after the
  rails, HEAT3_I in pieces). The four pads' nets: HEAT3_I and CML_SNS_B whole by KiCad on the unfilled planned board,
  PLL_SYSREFREQ 2 pieces (its In3 row ends 0.224 mm from U102.28's fan-out via centre: the router's grid join; KiCad's
  count on an unfilled planned board shows such ends on pb12 too, SNS_SDA 10, SNS_SCL 11: the full flow's clean-up
  joins them, so the finished board's count is the test), D402-K left to the router. **plan_gates.sh pb13 (02:41-02:46,
  build/rc3/gates/planned_pb13.txt), against pb12:** DC VIO 0.281 % PASS, +3V3 1.533 % (1.540), +5V 2.085 % (2.065),
  +3V3_RF 0.638 % (0.439), +2V5_CML 0.117 % (same), no IPC row (pb12: +2V5_CML's 0.2 mm In2 row), **+3V3_PLL 1.471 %
  (pb12 1.209 %: its rails-stage feed moved; the finish's pll widening must bring it under 1 %)**; checks.py as pb12
  (decoupling PASS, power_vias 204/205, fast_return 56/56, ep_vias 2, gnd_pad_via 9, edge_stitch 8 mm); PDN U407
  1.04 ohm (-1.6 dB) against 10.2 (-21.5 dB); heater Tj PASS; thermal PASS (P2f 4.15 ps). Reported 02:47.
- **The coordinator (02:55): g9W approved as g9, pb13 accepted as its plan test.** SNS_SCL's legs1 move (1 out, 4 in,
  R395.2) allowed as FF_NTC_B_N's; bankB and legs1 on S6's list with their counts. The three new-net runs accepted
  and listed for S6 (HEAT1_I by P2C_CLK_P 7.08 mm at 0.29, PLL_SYSREFREQ by REFCLK2_P 2.40 mm at 0.33, PLL_SYSREFREQ
  across U104-OUT1_P); a SWITCHING net within 0.5 mm of a clock on a rework's copper is still a clk_clear FAIL.
  +3V3_PLL: the finish's pll step must bring it under 1 %, else to the coordinator with the number before remote sense.
  The coordinator moved README, DETAILS, THERMAL and BRINGUP's thermal and Tj lines from pb12 to pb13 (P2f 3.36 /
  4.15 ps, 6.83 / 7.29 W): **update the same lines from the closed board's measurement.**
- **RC2.1 by the same gates (from 02:48):** tools/rc3/gates.sh gained GATES_REV (default rc3; GATES_REV= gives RC2.1's
  models); a copy of hardware/'s RC2.1 set (53232b995404) in build/rc3/rc21_gates/hw, run with build/placement.json
  into build/rc3/rc21_gates/gates (PGID 3393543, 02:48-03:02): the right-hand column of the finish's gate table.
  **RC2.1:** pieces 0; pair_skew PASS (lane_match 45.2 ps by checks.py's corner rule); DRC 0; checks.py 20 FAIL
  (decoupling 36 over 3 mm, ep_vias 19, fast_return 40 of 142, power_vias 283, gnd_pad_via 17, sma_legs 4,
  jack_spacing 12.0 mm, shunt_gnd 18, edge_stitch 718 mm, tp_ground 23, fence_density 21 of 29, uncoupled 11 of 11,
  drain_pour 49.6 mm2, cp_ground 5.8 mm ...); clk_clear 3 FAIL; analog_ref 3 nets; mask_dams 20; return_vias 40;
  pair_planes 6 of 23; dc 3 rails over (+2V5_CML, +3V3_PLL, +3V3_RF); pdn 12 of 46 ports over; cavity 0 flagged;
  **thermal P2f 3.42 ps (RC3 pb13 4.15: behind RC2.1, to the coordinator on the closed board's number)**; heater Tj
  FAIL (RC2.1's BCP56 pass devices; gates.sh reads it as an ERROR: exit 0 with a FAIL line); JLC spacing_3w,
  acid_trap, stitch; rules choke_bypass, float_ctl, fiducials, netclass.
- **For the next pod revision (the uncoupled stretches outside the EM boxes, ruled a limit of RC3's placement, 20:20;
  the closed board's numbers go in the finish report):**
  1. CLK_Q2 (TX clock, lane 1) at U103, 7.33 mm on c15h_s13: U103's 0.5 mm-pitch fan-out at 0.30 mm (1.77 mm), N's via
     2.25 mm before P's, then In2 at 0.34-0.95 mm. Cost: placement (R114 and its via, R132, R133, C146; R137 sits on N's
     side-by-side spot), a 9f and a campaign (about a day).
  2. CLK_Q0 (TX clock, lane 0) at U103, 4.15 mm: the same parts.
  3. The sampler clocks, 5.50 / 5.20 mm at 0.30 mm on F.Cu: placement of R115-R118, C723/C724/C823/C824.
  4. TX0 / TX1 at J1, 3.35 / 2.77 mm (J1's 0.5 mm pitch, a staggered via pair): copper inside the lanes' corridors
     (lane_vias.patch) but its plan test refused 99 planned items (against 28) and left TX0 at 2.27/2.64 mm, TX1 P 1.93.
  5. RX1 at J1, 2.90 mm: J1's anti-walling stubs (in the model, no change).
  For RC4: lay every lane's via pair side by side; keep U103's, the samplers' and J1's fan-outs inside the 1.5 mm
  breakout budget; place the taps and terminations (R114, R137, R115-R118) off the lanes' side-by-side spots. LOOP0's
  10.7 mm is P28's EM-verified escape (S6, no change).
- **Thermal timing, RC3 (pb13) against RC2.1 by the same thermal_gate.sh (nominal / worst):** P2f 3.36 / 4.15 ps
  against 2.46 / 3.42 (behind); its largest term is the SAWs' temperature swing, +2.27 C (3.18 ps) at RC3's worst case
  (lab zone h +25 %, hot day) against -1.68 C (2.35 ps) at RC2.1's (zone h -25 %, prop wash); passive path 0.49 vs
  0.75 ps. Every other row RC3 is ahead: P1 4.67 / 7.47 vs 5.60 / 10.48, P2 6.37 / 7.73 vs 7.06 / 9.82, P3 1.94 / 4.07
  vs 4.73 / 6.74, L 0.078 vs 0.137 dB, Ls 0.0167 vs 0.0292, LM 0.0020 vs 0.0081. For the gate table's note: the
  SAWs (lane0/lane1 cans) see a larger swing on RC3 (the heater sizes and groups, group 1 on 3.3 V, and the cans'
  spot in placement 9e change their zone coupling); which of these dominates needs a thermal run, not spent here.
- **Campaign c16 on g9 (the coordinator's yes, 03:08):** tools/rc3/campaign.sh c16 9m 9e "13 8 21 22 23 24" with
  NEGOTIATE, HALO, ANALOG_OUTER (campaign PGID 3403878; each seed's PGID in build/rc3/a21_pgids.txt). The rule: stop
  any rework or seed that cannot beat zs61's 6/9 once its pass ends; r83 stops if its wider repair gains nothing;
  r81/r82 kept through their negotiation; losing seeds pruned to board, run.log and kicad_pieces count.
- **tools/rc3/s6_list.py GATES_DIR [--moved MOVED.json] [--out F] (new, 03:10):** S6's list from gates.sh's outputs:
  every failing item of fast_return, power_vias, gnd_pad_via (3 mm), shunt_gnd, ep_vias, fence_density, uncoupled,
  return_vias and pair_planes (stretches with no plane) by EM box (plan_in BOXES) and launch (J201, J301, J701, J801,
  4 mm), the rest under "outside" (to the coordinator), with g9's moved rows per box and the items the rulings name
  (LOOP0's escape, the uncoupled model, J701/J801's vias, g9's three new-net runs). On dry_z2: outside fast_return 21,
  power_vias 65, return_vias 19, pair_planes 13 stretches (P2C_CLK's B.Cu 17.2/17.5 mm and In3 runs, TX0/TX1 at J1).
- **g9 closure reworks (from 02:16; rework.sh relays g9's rows of every ripped planned net; negotiation, halo, analog
  outer; relaunched 02:23):** a21_r81 (3380699) and a21_r82 (3381212) on zs61 (6/9), seeds 81/82, rip HEAT3_I, HEAT2_I, HEAT1_I,
  HEAT4_I, Net-(R543-Pad2), CML_SNS_B, PLL_SYSREFREQ, Net-(C501-Pad1), SNS_SCL, SNS_SDA, FF_NTC_B_N, MON_2V5_CML,
  Net-(U501B--), HEAT_ARM, PPS_3V3 (15); a21_r83 (3381706) on z2 (8/13), seed 83, the same less HEAT_ARM, PPS_3V3 plus
  REF_OUT2N, FF_NTC_A_P.
- **KiCad's GND link on z2 (and c15h_s13, z7s22, pb12's filled plan): D404.1** (page (51.71, 34.30), F.Cu), its pad and
  an F fill island with no via. tools/rc3/gnd_islands.py missed it: its flood expanded from a zone object, and
  GetConnectedItems(zone) returns every island's items, so the island merged into the main piece. **Fixed (23:44):**
  pieces never expand from a zone (a pad's or track's call already returns its whole KiCad cluster), the main piece is
  the largest. It now reports D404.1 apart, but finds no spot on z2: B.Cu +3V3/ISNS_3V3/+3V3 fan-outs run under the pad
  (0.65 mm pitch), ISNS_GNSS's 0.4 mm F run is 0.225 mm north, D403.2 west (a via there would sit 0.12-0.145 mm from
  copper; the rule is 0.15), SNS_CML's planned row between D403's pads. On pb12's planned board, with ISNS_GNSS (rails
  router copper) set aside, a GND via fits at page (50.40, 33.55) with a straight 0.2 mm F join from the pad (1.5 mm):
  to go into g9 as a "local"-stage GND row (laid in full builds and reworks alike; a rework leaves out SRC's ISNS_GNSS
  items that meet it, and the router takes ISNS_GNSS round it).
- **Helper a21h (23:20-01:03): the finish's power_vias and fast_return on dry_z2's board.**
  - **tools/rc3/fix_vias.py IN OUT --plan PLAN_BOARD (new; a finish step "fix" after "grow"):** on checks.py's own list:
    pair (a second via: 0.55-1.45 mm ring, along the via's tracks, in the net's own pads, filled and capped), grow (in
    place, or nudged 0.05-0.15 mm with its track ends; router vias with --plan up to 0.5 mm), ret (a ground via
    0.66-1.0 mm off the fast via, 0.66 mm or more off every fast via, on ground fill on two or more layers), nudge (a
    router ground via moved), shove (one or two router tracks of slow Default-class non-rail nets round the new via by a
    45-degree detour: it moved DET_DECLR_A, ATTA_LE, ATTB_LE, REF_SQIN_N, VTUNE_MON); each change pre-tested, then
    KiCad's DRC (refilled, every severity) round by round, refused changes undone exactly; exit 1 if unconnected grows.
    --narrow and --nudge-planned are off (each needs a ruling).
  - **grow_vias.py bug fixed:** its drc() read errors only, and these rules make hole_to_hole a warning: 7_grow kept 4
    same-net hole pairs at 0.18-0.23 mm against 0.25. Now every severity (fence_vias.py imports the same drc()).
  - **On dry_z2 (6_fence -> grow, fixed -> fix_vias --plan pb12): power_vias 95 -> 63 (outside the boxes 65 -> 44),
    fast_return 42 -> 39 (outside 21 -> 18; by the ruling's reading, lane and pick-off vias in-box and U104's outputs
    outside, 15 -> 12); DRC 21 -> 17 items (the 4 hole_to_hole gone, none new); unconnected 13 -> 13;** every other
    checks.py rule unchanged (via_in_pad info 59 -> 63). --narrow: power_vias 60; --nudge-planned: fast_return 37.
  - **What is left is mostly planned copper:** power_vias outside the boxes 44: planned 21, planned+pad 6,
    planned+router 10, pad 3, router only 4; fast_return outside 18: planned 10, planned+pad/router 4, pad 2, router 1,
    no ground fill 1 (TX0_P). No row dominates (REFCLK_N/P on B 7, S_ALERT_N In3 3, HEAT2_I In2 3, SQ_P F 3 ...).
    TX1_P (2.73 mm) is walled by planned +5V_SZG (In2) and S_FC_TX (B). G1_D and G0_MQB close with a 0.1 mm move of a
    planned GND via. Per item: build/rc3/a21h/f3/classify.tsv and f3/log.txt.
  - **RC2.1 by the same checks.py (hardware/ 53232b995404): power_vias 283, fast_return 40 of 142.** RC3 beats both.

### State at hand-back (Pod layout agent 21, 2026-12-10 04:22)

- **Running (build/rc3/a21_pgids.txt; stop only with kill -- -PGID):**
  - **a21_zt91 (PGID 3426940) and a21_zt92 (3427442), from 03:46: the best line.** A closure step on zs61 under g9:
    rip HEAT4_I, SNS_SCL, SNS_SDA, Net-(C501-Pad1), FF_NTC_B_N (zs61's five stuck signal nets, ROWS_SOFT: routed free
    as in zs61) plus the router walls within 1.2 mm of their link ends (DET_B_ADC, DET_CLK, Net-(R520-Pad2),
    Net-(U501C--), Net-(U301-R_N), Net-(U103-VREF), FF_EN_B, DET_A_ADC, Net-(Q502-G), FF_NTC_B_P); D404.1's GND row
    comes with g9's local stage. **Router 5 in pieces after the first pass** (zt91 5 after its first repair, in the
    wider repair at 04:18). Results about 05:30.
  - a21_r82 (3381212): g9 rework on zs61 (15 nets), router 11 after its repair, in its negotiation (kept through it by
    the coordinator's rule; r81, the same step, ended at KiCad 7/14). Stop it if it cannot beat 6/9.
  - The c16 campaign shell (3403878) is writing build/rc3/c16.txt and exits by itself.
- **The table (KiCad nets / links in pieces, kicad_pieces / the run's own count):** zs61 6 / 9 (the reference);
  a21_r81 7 / 14 (pruned); a21_r82 router 11, negotiating; a21_r83 stopped 03:48 (router 16 after both repairs);
  c16 on g9: s13 11 / 12, s8 11 / 13, s21 12 / 13, **s22 9 / 10**, s23 10 / 11, s24 10 / 11 (all pruned to board,
  run.log, KICAD.txt). c16's common stuck set: GND, +3V3_RF, INJ0_N, SPI_SCK, Net-(C515-Pad1), REF_OUT2N,
  Net-(Q501-G), Net-(D402-K), +5V_HEAT, FF_NTC_A_N. **On the c16 boards D404.1 is joined (g9's row works); their GND
  link is now C827.2** (F.Cu island, board (54.99, 60.91), legs1; unjoined on pb12's filled plan too; zs61's router
  joined it): the fixed tools/rc3/gnd_islands.py, or a plan row as D404.1's, for whichever board closes.
- **Best board:** zs61 (6 / 9); the zt line should beat it. If a zt board reaches 0 by the router and by
  tools/rc3/kicad_pieces.py (GND included), it is the closed board; else one more step from the better zt board on its
  stuck nets and their walls (pad_walls.py / box_nets.py; ROWS_SOFT for planned nets whose g9 rows would displace
  router copper; NEGOTIATE HALO ANALOG_OUTER; 15 nets at most).
- **Watch on any board from a g9 rework of an old board:** r81's negotiation listed REF_FILTA (an electrically planned
  row) in pieces: the rework had left its old copper out where it met g9's new rows. Check REF_FILTA, SQ_P and the
  other hard rows against their planned rows on the closed board (plan_in.py PLANNED ROUTED per box).
- **gen/:** g9 (gen/rc3_slow.json = build/rc3/rc3_slow_g9.json, 342749375aa7), approved with pb13 (02:55); g8b kept at
  build/rc3/rc3_slow_g8b.json. The zt boards are on zs61's routes for the five soft nets: they differ from g9's rows
  for those nets (the coordinator's earlier note: a board closed by soft rows has its re-negotiated nets written back
  as rows; ask whether a g9b write-back is wanted, given that whole-row re-plans moved the rails, see above).
- **Then, in order:** anchor_check.py on the closed board; `FIX_PLAN=build/rc3/runs/pb13/rails.kicad_pcb
  tools/rc3/finish.sh FINAL BOARD` (ends, tune, tp, islands, pll, stitch, fence, grow, fix, then gates.sh; +3V3_PLL
  must come under 1 %, pb13's plan read 1.471 %); translate_board.py --hug then --check (140 x 235 at (25, 15));
  hole_keepout.py; the silk read (zs61's board already has the 1.5 mm name block, J1's 0.04 mm mask, 80 x 161.5 in the
  title block); `tools/rc3/s6_list.py build/rc3/finish/FINAL/gates --moved build/rc3/a21/moved_g9.json` plus bankB and
  legs1's moved rows and the three new-net runs (02:55 ruling); the gate table against build/rc3/rc21_gates/gates
  (RC2.1 by the same gates.sh) with the thermal note above; dc's +5V MODEL GAP on the closed board; power_vias and
  fast_return outside the boxes to 0 or to the coordinator item by item (fast_return clearly ahead of RC2.1's 40;
  build/rc3/a21h/f3/classify.tsv); the next-revision items above; README / DETAILS / THERMAL / BRINGUP's thermal and
  Tj lines from pb13 to the closed board.
- **Safe to delete:** build/rc3/a21h (the helper's scratch, 42 MB; keep f3/classify.tsv if wanted); runs a21_r81,
  c16_s13/s8/s21/s23/s24 once their numbers are recorded (boards kept, 16 MB each); a20_zs62 (zs61 is the base);
  build/rc3/a21/rc3_slow_g9T_candidate.json, moved_g9T.json; run a21_r82 when it ends behind zs61.

### Pod layout agent 22's state (2026-12-10, from 04:21; kept current)

- **Task:** RC3 from agent 21's hand-back to "ready to install": closure to 0 nets / 0 links by KiCad's count
  (tools/rc3/kicad_pieces.py), the closing board's provenance (no g9b write-back), the finish with its own plan test
  as FIX_PLAN, the gates against RC2.1, the docs. Not to install into hardware/. PGIDs: build/rc3/a22_pgids.txt.
- **Adopted (04:21):** a21_zt91 (3426940), a21_zt92 (3427442): router 5 in pieces after the first pass, in the wider
  repair. The c16 campaign shell (3403878) had already exited. **a21_r82 stopped (04:26):** router 11 in pieces after
  its negotiation (8 -> 12, undone), behind zs61's 6/9; pruned to run.log, run.sh, INPUTS.txt (it wrote no board).
- **The pure-g9 line: a22_zu01 (3449068, 04:23, seed 101) and a22_zu02 (3450699, 04:26, seed 102), a closure step on
  c16_s22 (KiCad 9/10).** Rip its 8 stuck nets INJ0_N, PLL_SYNC, SPI_SCK, Net-(C515-Pad1), REF_OUT2N, Net-(Q501-G),
  Net-(D402-K), +5V_HEAT and 7 router signal walls within 1.2 mm of their KiCad link ends (DET_CLK at 3 of REF_OUT2N's
  ends, PLL_CE at both of PLL_SYNC's, Net-(U201-R) at R285.2 on F/B/In3, FF_NTC_A_N at U105.4, Net-(C509-Pad2) at
  R504.2, VTUNE_MON at R125.1, ATTA_LE at SPI_SCK's via end); +5V_HEAT's g9 rows relaid hard (rework.sh's default:
  c16_s22 is on g9, so its planned copper stays g9's); NEGOTIATE, HALO, ANALOG_OUTER. c16_s22's GND link is a
  'GND top' F.Cu island (agent 21: C827.2), left to the finish's islands step. Its other link ends are walled only by
  planned rows, rails or fast nets.
- **Provenance (tools/rc3/plan_rows.py BOARD OLD_SLOW NEW_SLOW, new): each plan row's segments and vias looked for on
  the board, per net.** g8b -> g9: 25 g8b-only items, 326 g9-only, 2340 common. Found (g8b-only / g9-only / common):
  pb12 25 / 74 / 2312 (28 rails-stage items refused); pb13 2 / 326 / 2340; **c16_s22 2 / 326 / 2278: purely g9** (tidy
  and tune trim 1-2 items a net; SNS_SDA 18); c15h_s13 25 / 50 / 2269 (g8b); a19_z2 24 / 29 / 1878; **zs61 2 / 23 /
  1635: neither plan.** z2's repair and zs61's 19 soft nets (routed free) re-routed about 700 planned items: S_RX_SEL
  6/118, TX_EN_3V3 19/116, +5V_HEAT 0/44, SPI_MOSI 14/37 (its U102 escape, planned for clk_clear), Net-(U201-R_N)
  0/13, MON_5V 0/8, SNS_SDA 7/141, SNS_SCL 29/159, FF_NTC_B_N 3/24; none of g9's new rows (HEAT1-4_I, CML_SNS_B,
  PLL_SYSREFREQ, C501 are router copper there). SNS_CML 84/84, VIO 206/209, REF_FILTA 20/21. So a zu board's
  FIX_PLAN is pb13; a zt board is mixed (g8b's surviving rows plus re-routed ones).
- **tools/rc3/plan_in.py gained --box all (the whole board) and --nets A,B.** Whole-board noise of the full flow (tidy,
  fan-out trims): c16_s22 against pb13 343 non-rail items, zs61 against pb12 968.
- **The coordinator's ruling (04:30, DECISIONS.md): the zu line (pure g9, FIX_PLAN=pb13) is the preferred release
  line,** one more step from its better board after each pass until 0 or a stall. If a zt board closes first it is
  finished at once as a candidate (FIX_PLAN=pb12, gates.sh, the gate table, every output under its own directory),
  with plan_in.py on every electrically planned row (the 22:45 list: lanes, rails, the REF IN network, OSCin,
  REF_FILTA, REF_SQIN, SQ_P, FFQ_B, INJ1_P, the clocks, the ground joins; SNS_CML) and moved_rows.py against pb12 on its
  re-routed planned items, each EM box with moved items on S6's list with counts; SPI_MOSI's escape by clk_clear. A zu
  board ships if it closes within two more steps after the zt board closes, with a gate table as good or better.
- **zt91 / zt92 ended (05:39 / about 05:48): KiCad 4 nets / 8 links each** (zs61 6/9): SNS_SCL, SNS_SDA (5+1 and 2+4
  links), Net-(C501-Pad1) (C501.1 to its B.Cu track, 6.0 mm), Net-(R520-Pad2) (R521.1 to R520.2, 5.5 mm); D404.1's GND
  link gone (g9's local row). Router 5 after the repair; negotiation 4 -> 10 (zt91) and 4 -> 8 (zt92), undone. A tie:
  zt91 is the base, zt92 pruned. **a22_zv93 (3486019) and a22_zv94 (3486024), from 05:49:** the next step on zt91: rip
  the 4 plus IMU_SA0, Net-(U102-VbiasVCO2), DET_CLK, Net-(U102-VrefVCO2), SPI_SCK, Net-(U103-VREF), Net-(C515-Pad1),
  Net-(U501C--), BAND_A_V1, FF_EN_B, NRST (router walls within 1.2 mm of the link ends; REF_SQIN_N, a hard row, left);
  ROWS_SOFT SNS_SCL, SNS_SDA, C501; NEGOTIATE, HALO, ANALOG_OUTER.
- **zt91's hard rows (plan_in.py pb12 BOARD --box all --nets the 70 hard nets): 72 items missing against c15h_s13's 71
  (a full build on g8b: the flow's own trims)**; the extra ones are tune's meanders (CLK_Q0P's 16.8 mm In2 run now 5
  segments, 17.26 mm; TX1_P's 12.0 mm F run 10 segments, 13.4 mm), not re-routing. REF_FILTA, SQ_N, REF_SQIN_N as
  c15h_s13.
- **zt91's re-routed planned nets (plan_rows.py against c15h_s13): 17**, SNS_SCL 11/160 kept, SNS_SDA 12/150, S_RX_SEL
  6/118, TX_EN_3V3 19/116, +5V_HEAT 0/44, SPI_MOSI 14/37, Net-(U201-R_N) 0/13, Net-(U501A--) 3/14, HEAT_ARM 1/14,
  MON_2V5_CML 2/12, Net-(U501B--) 2/10, MON_5V 0/8, REF_MON_AC 12/19, Net-(Q504-G) 4/9, REF_MON_BIAS 4/9, FF_NTC_B_N
  3/27, DET_A 2/25. **moved_rows.py g8b against g8b-with-zt91's-copper for those nets (pb12 / zt91's boards;
  scratch input): every box touched** (bankA 8 nets, bankB 7, lineA 3, lineB 3, legs0 4, legs1 5, lane0 4, lane1 3)
  **and 18 NEW runs or crossings**, the longest TX_EN_3V3 by REFCLK_P 7.36 mm at 0.20 mm (In3), S_RX_SEL by LOOP0_P
  2.67 mm at 0.20 (In3), DET_A by REF_OUT2N 1.60 mm at 0.25 (In2), SNS_SCL by G0_JACK 1.90 mm at 0.38 (F), SPI_MOSI by
  U102-RFoutBM 0.44 mm at 0.33 (F). The added counts include each net's router connections (a whole net's copper
  against its rows). A zt board carries this; a zu board keeps g9's rows.
- **zu01 ended (06:12): KiCad 7 / 9** (GND, SNS_SCL, SNS_SDA 3, INJ0_N, Net-(U201-R_N), +5V_HEAT, DET_CLK_CRMS); router 10
  after the repair, negotiation 8 -> 4 kept. **zu02 stopped (06:12):** router 8 after its negotiation, behind; pruned.
  **But zu01 drifted off g9** (plan_rows.py: g9-only 178/326, common 1771/2340, against c16_s22's 326 / 2278): the
  rework imports the rows of nets it does not rip as router copper, and the repair and negotiation re-routed 14 nets'
  g9 rows (HEAT1_I 0/57, PLL_SYSREFREQ 0/65, SNS_SCL 17/161, SNS_SDA 18/146, TX_EN_3V3 6/115, Net-(C401-Pad1) 12/22,
  Net-(U102-CPout) 8/14, CML_SNS_A, F9PB_PPS_IN, PLL_MUXOUT, REFBUF_SEL, S_ALERT_N, DET_CLK_DECL, Net-(U201-R_N)).
- **The zu line's step 2 with every row hard (the coordinator, ROWS_ALL=1: yes): a22_zw121 (3498767) and a22_zw122
  (3498763), from 06:16,** on zu01: every g9 plan-point and rails-stage row laid hard (82 nets), rip SNS_SCL, SNS_SDA,
  INJ0_N, Net-(U201-R_N), DET_CLK_CRMS + ATTA_LE, Net-(C509-Pad2), Net-(U501C--), Net-(U501D--), Net-(U103-VREF), DET_CLK,
  FF_NTC_A_N, Net-(U201-R), Net-(Q501-G). If it is no better than zu01's 7/9, the zt line becomes the release line.
- **+5V_HEAT: a plan defect (in g8b and g9 alike), fixed in plan g9.1.** Its 1.0 mm F.Cu feed (board (42.7, 40.0) ->
  (41.0, 38.3) -> (38.2, 38.3)) ended with its edge on the top edge of the '+5V_HEAT entry' pour (y 38.8), the only
  joint to the two trunk vias (37.75 / 38.45, 39.2). KiCad counts it apart even on pb13's own refilled rails board
  (kicad_pieces --refill: +5V_HEAT 1 link at page (67.40, 53.80)), and the flow's tidy (after the fill: _touches with
  the half width less 0.05 mm) trimmed it as a stub, then removed the trunk via as unused: +5V_HEAT in every c16 seed's
  stuck set; g8b boards closed only where the router added a join. **g9.1 (build/rc3/rc3_slow_g9_1.json = gen/
  rc3_slow.json, 63a7962f67da; g9 kept, 342749375aa7):** one row line more, F.Cu 1.0 mm (38.2, 38.3) -> (38.45, 39.2),
  the feed's end to the trunk via's centre; on pb13's board with the jog, refilled DRC (every severity) 815 -> 814
  violations, none within 2 mm, +5V_HEAT unconnected 1 -> 0. **Plan test pb14 (3500944, from 06:18)** on g9.1.
  Whichever board closes gets g9.1's +5V_HEAT row laid before its finish ("g9.1's +5V_HEAT row" in its chain).
- **gen/tidy.py's _touches change: tested and dropped (the coordinator, 06:32).** Judging an unfilled zone by its
  outline kept 452 items on pb13's unfilled board that the old code trimmed or joined; 451 reach their own net's fill
  after a refill, one does not (a GND stub on B.Cu at page (41.90, 73.00)). gen/board.py fills the zones before both
  tidy passes, so the branch never fires in the flow, and where it fires it can keep a stub that is not a joint. Kept
  unapplied as the record: build/rc3/patches/tidy_unfilled_zone.patch. The ECP5's tidy.py has the same filled-area
  test (without agent 18's half-width radius); it stays as it is.
- **tools/rc3/plan_ends.py BOARD [--rules DIR] [--near 0.1] (new):** every track end on a plan board (filled with the
  run's rules) that is not inside other copper of its net but lies within 0.1 mm of its net's via or fill: an
  edge-to-edge or near-miss joint. On pb13's rails board: 7 (+5V_HEAT's feed, gap 0.000; +2V8_GNSS F (72.90, 62.60)
  page to a via, gap +0.025; +3V3 F (108.83, 57.00) -0.025; SNS_SCL B (68.44, 90.46) -0.026; GND B (41.90, 73.00)
  +0.023; Net-(L289-Pad1) F and B (38.60, 81.50) -0.088), 89 free ends. To run on pb14's board; any hit but +5V_HEAT
  goes to the coordinator before g9.1 changes again.
- **Times in my messages of 06:17 and 06:28 were not read from date** (the coordinator's correction): the zw launch
  read 06:16, g9.1's install 06:18, and the tidy report went at about 06:23. (Likewise "06:45" in my pb14 report: date
  read 06:42.)
- **pb14 (g9.1, 06:18-06:39): early, lanes 10/10, local 31, plan 2494 items, all 0 refused; rails in pieces none;
  +5V_HEAT, +5V, +3V3_HEAT, +3V3_HTR whole by KiCad's count on the refilled rails board** (pb13: +5V_HEAT apart).
  plan_gates_pb14 (PGID 3510674) from 06:39. g9.1 is pb14's plan.
- **plan_ends.py on pb14: 6 ends** (refined first: a via the track's own other end sits on is not a joint; pads count).
  None is a rc3_slow row: gen's own copper (fan-outs, escapes). Each fixed by a one-segment row line to its own
  pad/via centre (the coordinator's pre-ruling for #1-#3, his yes at 06:42 for #4-#6): length; new copper outside the
  existing track, pad and via; closer to another net: #1 +3V3 F 0.15 (78.825, 42.0) -> via (79.1, 42.0) 0.275 mm,
  0.0011 mm2, none; #2 SNS_SCL B 0.15 (38.437, 75.456) -> via (38.549, 75.206) 0.274 mm, 0.0007 mm2, none; #3 G0_QB F
  0.20 (37.456, 63.25) -> R716.2 (37.246, 63.52) 0.342 mm, 0.0000, none; #4 +2V8_GNSS F 0.30 (42.9, 47.6) -> R901.1
  (42.2, 47.788) 0.725 mm, 0.0001 mm2, none (**lane1**); #5 GND B 0.25 (11.9, 58.0) -> via (12.17, 58.257) 0.373 mm,
  0.0061 mm2, none (**legs0**; gap +0.023 before); #6 Net-(L289-Pad1) F and B 0.30 (8.6, 66.5) -> via (8.4, 66.7)
  0.283 mm each, 0.0025 / 0.0024 mm2, none (**legs0**). All seven on pb14's refilled board: no new DRC violation but
  via_dangling's run-to-run set, one track_dangling gone, unconnected 197 -> 197 net for net.
  **S6's list: lane1 (#4) and legs0 (#5, #6, both layers), each "a same-net join of an end to its own pad/via centre,
  length L" with the lengths above.**
- **Plan g9.2 = build/rc3/rc3_slow_g9_2.json = gen/rc3_slow.json (b048e0bd014b; g9.1 kept, 63a7962f67da):** g9.1 + the
  seven rows (+3V3's in its early rows, GND's in its local row, SNS_SCL's in its plan rows; new plan nets G0_QB,
  +2V8_GNSS, Net-(L289-Pad1)). **Plan test pb15 (3513670, from 06:43)**, bar: pb14's plus plan_ends 0 on its rails
  board and +2V8_GNSS, GND, Net-(L289-Pad1) no worse by KiCad's count. The closing board gets g9.1's +5V_HEAT row and
  g9.2's seven rows before its finish (tools/rc3/restore_items.py PLAN_BOARD BOARD OUT NET BOX, new: a plan board's
  copper of a net in a box that the board lacks, put back; a tidy-trimmed track replaced).
- **plan_gates_pb14 (06:39-06:45): every verdict as pb13's;** DC +5V's worst heater string R533 2.080 % (pb13 2.085 %),
  +3V3_PLL 1.471 % (the finish's pll step), the rest unchanged, no MODEL GAP; heater strings' PDN R522 1.862 -> 1.837,
  R533 11.95 -> 11.31, R547 8.71 -> 8.69 ohm; DRC 816 -> 815 violations, 198 -> 197 unconnected; thermal P2f 3.36 /
  4.15 ps, Tj PASS.
- **pb15 (g9.2, 06:43-07:03): early 143, lanes 10, local 32, plan 2499 items, all 0 refused; rails in pieces none;
  plan_ends.py 0 (88 free ends); KiCad's count on the refilled rails board (the run's rules): GND 7 and SNS_SCL 14
  links as pb14 (the plan board's open rows), +2V8_GNSS, Net-(L289-Pad1), +5V_HEAT, +3V3, G0_QB whole.**
  plan_gates_pb15 (PGID 3522211, 07:03-07:12): every verdict as pb14's, DRC 815 -> 814, DC within 0.001 %. **g9.2
  stands (pb15 its record).**
- **zv93 / zv94 ended (about 07:25): KiCad 3 / 9 each** (SNS_SCL 3, SNS_SDA 5, Net-(C501-Pad1) 1; R520-Pad2 closed);
  router 4 after the repair, negotiation 3 -> 4 undone. zv94 pruned to its board.
- **zt step 3 on zv93 (07:25), gen/ on g9.2:** rip SNS_SCL, SNS_SDA, Net-(C501-Pad1) + Net-(U102-VbiasVCO2), IMU_SA0,
  SPI_SCK, Net-(U103-VREF), IMU_SDX, BAND_B_V2, FF_EN_B, Net-(C515-Pad1), Net-(U501C--), Net-(C3401-Pad2),
  Net-(C3403-Pad2) (walls at the link ends; REF_SQIN_N and Net-(C122-Pad1) left). **a22_zy95 (3533307):** the 3 routed
  free (ROWS_SOFT). **a22_zy96 (3533311):** the 3 nets' g9.2 rows laid hard (they come back to the plan).
- **zw121 / zw122 (zu line, every row hard):** router 12 / 13 after the repair; zw122's negotiation 11 -> 7 kept, 9 in
  pieces after it. KiCad counts about 07:55; the coordinator judges the zu line on them.
- **zw121 / zw122 stopped (07:32): router 12 / 9 after their negotiations** (10 -> 10 undone; 11 -> 7 kept): every row
  hard cannot beat zu01's 7/9. **The coordinator (07:32): the zu line has stalled; the zt line is the release line.**
  zu01's board and counts are kept as the record (build/rc3/runs/a22_zu01).
- **The zt line's chain (the coordinator's 04:25 ruling; plans tracked in git):**
  1. **c15h_s13** (plan g8, rc3_slow_g8.json f61318a904fb): campaign c15h (tools/rc3/campaign.sh c15h 9m 9e, seed 13,
     NEGOTIATE, HALO), a full build; KiCad 12 / 16.
  2. **a19_z2** (plan g8b, 1de5ec192f5d): rework of c15h_s13, seed 13, rip INJ0_N, SPI_SCK, PLL_SYSREFREQ, HEAT3_I,
     REF_OUT2N, Net-(Q501-G), Net-(C501-Pad1), Net-(D402-K), +5V_HEAT, CML_SNS_B, FF_NTC_A_P; NEGOTIATE, HALO,
     ANALOG_OUTER; KiCad 8 / 13.
  3. **a20_zs61** (g8b): rework of z2, seed 61, MAX_NETS=24, rip HEAT3_I, CML_SNS_B, Net-(C501-Pad1), PLL_SYSREFREQ,
     Net-(Q501-G), Net-(D402-K), DET_CLK, REF_OUT2N, MON_5V, MON_2V5_CML, SNS_SCL, SNS_SDA, Net-(U501B--), FF_NTC_B_N,
     SPI_MOSI, REF_MON_AC, REF_MON_BIAS, DET_A, HEAT_ARM (the 11 n5 rows soft: ROWS_SOFT, all 19 routed free);
     NEGOTIATE, HALO, ANALOG_OUTER; KiCad 6 / 9.
  4. **a21_zt91** (g9, 342749375aa7): rework of zs61, seed 91, rip HEAT4_I, SNS_SCL, SNS_SDA, Net-(C501-Pad1),
     FF_NTC_B_N (ROWS_SOFT), DET_B_ADC, DET_CLK, Net-(R520-Pad2), Net-(U501C--), Net-(U301-R_N), Net-(U103-VREF),
     FF_EN_B, DET_A_ADC, Net-(Q502-G), FF_NTC_B_P; g9's local GND row (D404.1) laid; KiCad 4 / 8.
  5. **a22_zv93** (g9): rework of zt91, seed 93, rip SNS_SCL, SNS_SDA, Net-(C501-Pad1) (ROWS_SOFT), Net-(R520-Pad2),
     IMU_SA0, Net-(U102-VbiasVCO2), DET_CLK, Net-(U102-VrefVCO2), SPI_SCK, Net-(U103-VREF), Net-(C515-Pad1),
     Net-(U501C--), BAND_A_V1, FF_EN_B, NRST; KiCad 3 / 9.
  6. **a22_zy95 / a22_zy96** (g9.2, b048e0bd014b): rework of zv93, seeds 95 / 96, rip as listed above; zy95 the 3
     soft, zy96 their g9.2 rows hard. **zy95 ended 09:11: KiCad 3 / 7** (SNS_SCL 2, SNS_SDA 4, Net-(C501-Pad1) 1;
     router 4 after the repair, negotiation 3 -> 6 undone): **the zt line's best board**,
     build/rc3/runs/a22_zy95/hardware/DroneChirp-TXR.kicad_pcb. zy96 stopped 08:45 (router 10 after its wider repair).
  7. **The finish** (to come): FIX_PLAN=build/rc3/runs/pb12/rails.kicad_pcb, plus g9.1/g9.2's rows only where the board
     carries the same copper (#1 +3V3, #4 +2V8_GNSS, and the nets zy96 re-lays), tools/rc3/restore_items.py from pb15.
- **The coordinator's ruling on a zt board (07:32):** plan_ends.py on the closed board before the finish and after it,
  0 listed (one-segment fixes; in an EM box report the new copper, over 0.05 mm2 or moving another item to him);
  +5V_HEAT as router copper accepted if KiCad 0 on the refilled board, dc.py's +5V has no MODEL GAP with the worst
  heater string no worse than pb15's 2.081 % (or within the gate), and its feed is at least its class width (report
  the narrowest +5V_HEAT segment between the entry pour and the strings).
- **+5V_HEAT on the zt line (zv93, measured 07:33):** all router copper at 0.60 mm (B 38.9 mm, F 15.6, In2 20.5, In3
  44.4) and a 0.15 mm stub; its class is Power_5V (pattern '+5V*', 0.80 mm), the plan lays 1.0 mm (pb15: B 52.6,
  F 13.8, In3 45.8 mm). zt91's dc.py +5V: no MODEL GAP, worst heater string R533 2.707 % (pb15 2.081 %; gate 3 %),
  its path +5V_HEAT In3 0.60 mm 43.6 mm. **So the zt line fails the coordinator's +5V_HEAT condition 3 as routed.**
  Trial a22_w5h (PGID 3537397, from 07:34, scratch): widen_net.py +5V_HEAT --widths 1.0,0.8 --min 0.5 on zv93's
  board, DRC the judge: how much reaches 0.8 mm. A board that keeps any 0.6 mm stretch needs either this widening as
  a finish step or a closure step that rips +5V_HEAT with its g9.2 rows laid hard (to the coordinator).
- **The coordinator (07:36): the machine reboots at about 10:00; finish by 09:40.** dry_z2's rehearsal ran 22:03-22:41
  (ends, tp, islands, pll, stitch, fence, grow and gates.sh: 38 min), the fix step about 17 min more (a21h f1), tune a
  few: **a full finish is about 60 min**, so a board that closes at about 09:00 cannot be finished before 09:40.
- **Finish rehearsal dry_zv93 (PGID 3541804, from 07:40; log build/rc3/finish_dry_zv93.log): FIX_PLAN=pb12
  tools/rc3/finish.sh dry_zv93 build/rc3/finish_in/zv93/s2/DroneChirp-TXR.kicad_pcb,** zv93's board (KiCad 3/9) with
  g9.2's #1 (+3V3) and #4 (+2V8_GNSS) joins laid by tools/rc3/restore_items.py from pb15 (the only g9.2 fixes whose
  copper zv93 carries): the zt line's gate table against RC2.1 and S6's list before the reboot. (Load 48 on 32 cores
  from 07:35: another session's GPSDO-PYNQ-Z2 analysis, baseline.py, PGID 3537999, not ours; our jobs run slower.)
- **moved_rows on zv93 (build/rc3/a22/moved_zv93.json, .txt; input build/rc3/a22/slow_zv93_copper.json = g8b with the
  17 re-routed nets' zv93 copper): the same 17 nets as zt91, 18 NEW runs or crossings.** tools/rc3/s6_list.py now takes
  several --moved files (FILE=LABEL,...) and lists g9.2's in-box joins (lane1, legs0) as fixed entries.
- **Helper a22h (from 07:41, report by 09:15):** why the SAWs swing more on RC3 than RC2.1 (P2f 4.15 against 3.42 ps
  worst), and what recovers it short of moving parts; report only, scratch build/rc3/a22h/.
- **a22h's report (08:01; files build/rc3/a22h/, exp/summary.txt one line a what-if; the gate's own model, both baselines
  reproduced exactly, RC3 4.15 / RC2.1 3.42 ps): all of RC3's excess is the hot day** (worst P2f by flight case: RC3
  prop wash 3.45, hot day 4.15; RC2.1 3.42, 1.98). **Not the cans' spot** (with no heater on, the field rises +16.75 C
  at the SAWs and at the loop sensors alike). **The heaters:** at 65 C on a 40 C day the loops back off to 1.01 W
  (group 1 0.099 W, group 4 0.078 W; D 25 C, under RC3's own D_min 26.5 C), 97 % of a group's heat is then in its
  pass device (the string takes 0.3 P^2), and layout A put **Q501 at (70.0, 53.5), 13.7 mm from its sensor U505 and 18
  mm from lane 1's cans** (RC2.1: 27.5 and 11 mm): the heat withdrawn comes from beside the sensors, so the SAWs lose
  only 88-90 % of what the sensors lose (RC2.1 95-103 %). Alone: Q501 back at RC2.1's spot 2.92 ps (-1.23); the 1.5 ohm
  strings cost 0.75 (2-ohm-equivalent split 3.40); caps and the 9.98 W total no effect; group 1 on 3.3 V +0.08 (the
  gate does not model it). **Recovery without moving parts:** set point 67.5 C 3.87 (group 2 at 99 % of its cap in prop
  wash, flight h +10 %), 69 C 3.69 (PLL 84.2 C), 70 C 3.58 (PLL over its rating); THERMAL.md 14's campaign rule already
  flies a 40 C day at 69 C, but its 0 C campaign at 55 C gives prop wash 4.82 (over 4.6); cold-slot edge bridges widened
  to 3.0 mm (an Edge.Cuts / gen/outline COLD_BRIDGES change, +0.22 W in prop wash) 3.78; GNSS-strip outer fill +0.3
  3.86; 67.5 C + 3 mm bridges 3.48 (laid copper 2.98). **With the copper as laid** (a 10 mm coverage map of pb15 and
  RC2.1's board): RC3 3.64 against RC2.1 4.58 (RC2.1's groups 2-3 hit their caps in prop wash at flight h +10 %; 2.67
  without that variant): **RC3 ahead on P2f by the laid map, its hot-day SAW swing still the larger.** Not settled: the
  map's coarseness, the bridges' rules and cold-end window, the cold campaign's set point. For the coordinator.
  **The coordinator's ruling (08:03):** no RC3 hardware change (strings, bridges, Q501 stay); P2f's floor rule is judged
  on the closed board by the gate's own model (the coverage map only as context); behind RC2.1 but under 4.6 is a
  recorded RC3 exception (hot day only); Q501 at least 25 mm from U505 for the next placement (-1.23 ps). Written up in
  docs/THERMAL.md section 16, with the open 0 C campaign item.

### State at hand-back (Pod layout agent 22, 2026-12-10, before the 10:00 reboot)

(Kept current from 08:10; the final lines are written last.)

- **Release line: the zt line** (the coordinator, 07:32). Its chain is listed above (c15h_s13 -> z2 -> zs61 -> zt91 ->
  zv93 -> zy95). **Best board by KiCad's count: a22_zy95, 3 nets / 7 links** (SNS_SCL 2, SNS_SDA 4,
  Net-(C501-Pad1) 1), build/rc3/runs/a22_zy95/hardware/DroneChirp-TXR.kicad_pcb (zv93 3 / 9, the rehearsal's board).
- **Nothing of ours runs at hand-back** (build/rc3/a22_pgids.txt: every job ended or stopped by PGID, losing runs pruned
  to board, run.log, run.sh, INPUTS.txt, KICAD.txt).
- **The zu line (pure g9) stalled;** its record is build/rc3/runs/a22_zu01 (KiCad 7/9).
- **Plans:** gen/rc3_slow.json = g9.2 (b048e0bd014b; plan test pb15, plan_gates as pb14/pb13); g9.1 (63a7962f67da,
  pb14), g9 (342749375aa7, pb13), g8b, g8 all kept and un-ignored in .gitignore.
- **New tools (all tools/rc3/):** plan_rows.py (which plan a board's copper comes from), plan_ends.py (edge-to-edge or
  near-miss joints), plan_ends_fix.py (one-segment fixes from plan_ends.py's JSON, with the new-copper area and a
  0.05 mm2 HOLD), restore_items.py (a plan board's copper of a net in a box put back onto a board), link_walls.py (the
  router walls at KiCad's link ends: a closure step's rip list); plan_in.py gained --box all and --nets; s6_list.py
  several --moved files and g9.2's in-box joins.
- **Finish rehearsal dry_zv93 (07:40-08:33; a REHEARSAL: zv93 is 3/9 and its +5V_HEAT fails the width condition).**
  Steps: ends 19 joined; tune 0 over; tp; islands 0; pll (+3V3_PLL 12.6 mm at 1.60 ... 100.1 mm at 0.80); stitch 57
  vias; fence; grow; fix; gates.sh exit 1 (FAILs, no tool error). **Gate table against RC2.1:
  build/rc3/a22/gate_table_dry_zv93_vs_rc21.txt; S6 list: build/rc3/a22/s6_list_dry_zv93.txt (both tracked).**
  - **Ahead of RC2.1:** clk_clear 0 FAIL (3); mask_dams 0 (20); decoupling PASS, 0 over 3 mm (36); ep_vias 1 (19);
    power_vias 63 (283); gnd_pad_via 3 (17); sma_legs, jack_spacing, fiducials, layer_marks, tp_ground, spare_caps,
    pulldowns, drain_pour, drain_guard, lane_match 0.9 ps (45.2) PASS (RC2.1 FAIL); shunt_gnd 8 (18); edge_stitch 20 mm
    (718); fence_density 18 of 29, median 1.45 (21, 1.18); pair_planes 4 (6); return_vias 38 (40); heater Tj PASS; DC:
    every rail PASS, **+3V3_PLL 0.777 %** after the pll step (pb15's plan 1.471 %), +2V5_CML 0.093, +3V3_RF 0.298, +3V3
    1.320, VIO 0.254; pdn 12 of 50 ports (12 of 46).
  - **Level or behind RC2.1 (to the coordinator on the closed board):** **fast_return 40 of 119 (RC2.1 40 of 142):
    level, not clearly ahead**; analog_ref 10 nets with 0.5 mm or more under a rail on the facing layer (RC2.1 3);
    cp_ground 13.2 of 73.0 mm (5.8 of 35.4); launch_check --in2 2 failures (PASS); JLC in5_split 23 crossings on 8 nets
    (PASS); **dc's IPC row: +2V5_CML In2.Cu 0.20 mm, 0.615 A, 4.0 mm, dT 12.7 C at (92.1, 54.3)** (pb12's g8b row;
    pb13/pb15 have none); **+5V 2.708 %** (pb15 2.081 %; the router's 0.60 mm +5V_HEAT); thermal P2f 4.17 ps (3.42;
    the recorded hot-day exception if under 4.6); uncoupled 11 of 11 (the known limit, S6's model). sheet FAIL: the
    hug (translate_board.py --hug) is not run in finish.sh.
  - **S6 list (outside every box, to the coordinator item by item on the closed board):** fast_return 19, power_vias 44,
    return_vias 17, pair_planes 14, shunt_gnd 4, ep_vias 1, uncoupled 9 (the model).

#### Next commands, in order (for the next session; copy them)

**The coordinator's update (2026-12-11, 03:55 by `date`): two zt release items closed in the finish.**
- **Cavity:** stitch_rc3's "cavity" step, on the box under 9e's Q501 (finish.sh, line 9e), clears dry5's In1-In2
  11.3 GHz flag with 11 ground vias; every other gate is unchanged.
- **Heater vias:** dc.py's heater solve now gives each heater via a current, and power_vias_dc reads it. On dry5 that
  leaves 5 items (string 1's lone vias at 0.75 A, and R532.2's 0.25 mm drill at 0.5 A) where there were 16. The
  Kelvin-line vias carry 0 A.
- **Trombone depth:** the finish uses 6.3 mm on both lines.
- **Still open on the zt line:** closure (a24_zt2s1/2 running), those 5 heater vias, fast_return, pair_planes, pdn,
  analog_ref, the jlc and rules items, and the hug.

**The coordinator's update (2026-12-11, 02:29 by `date`): the zt line's TX1 port is done; its closure step runs.**
- **a24_zt1x1 and a24_zt1x2 (TX1 v2 ported onto zz97) both come to KiCad 10 nets / 11 links.**
  - in5_split: 15 crossings on 4 nets, LOOP0 and TX0 only. TX1 is clear, and the finish's split_fix clears the rest
    (dry3).
  - detour_check: 0. TP_FF_A is no longer detoured.
  - In pieces: P2C_CLK_P (2), P2C_CLK_N and +2V5_CML. These are round the moved stem: SRC's router copper met the new
    plan.
  - Also in pieces: REF_PAD, R_GA, REF_FILTA, Net-(U201-R_N), Net-(C501-Pad1), DET_CLK_CRMS, Net-(U417-AIN3).
  - zt1x2 is pruned.
- **Running: a24_zt2s1 / a24_zt2s2** (seeds 111 and 112), on zt1x1 with gen_zt_tx1, DRONECHIRP_TROM_HMAX=6.3,
  NEGOTIATE, HALO and ANALOG_OUTER, and ROWS_SOFT REF_FILTA.
  - They rip those 10, plus Net-(C122-Pad1) and Net-(Q501-G) (cp_ground), plus REF_SQIN, FF_EN_B and FF_NTC_A_P
    (link_walls).
  - **Every later zt step keeps GEN=build/rc3/a23/gen_zt_tx1 and DRONECHIRP_TROM_HMAX=6.3.**
- **The finish:**
  - The pll step widens +3V3_PLL from 0.20 mm. pb17's 0.2 mm route went 2.369 -> 1.282 %; the limit after the finish
    is 1 %.
  - dry5_zv93 (in2_guard) passes in2, with DRC 0 violations and 0 parity.

**The coordinator's update (2026-12-10, 23:37 by `date`): zz97 is the zt line's base; TX1's port is running.**
- **a23_zz97 is the zt line's base: KiCad 5 nets / 6 links,** and +5V_HEAT's g9.2 rows are laid hard, which was the
  step's aim. In pieces: PLL_CSB, REF_FILTA (2), DET_CLK_CRMS, Net-(U417-AIN3), VTUNE_MON. a23_zz98 came to 5 / 8 and
  is pruned. zy95 was 3 / 7 without the +5V_HEAT rows.
- **TX1 v2 meets its four conditions on 9f, and lays on 9e** (DECISIONS: TX1 v2). On 9e, zt_tx1_p9e (a planned build
  on build/rc3/a23/gen_zt_tx1) lays all 10 lanes with none refused, rails whole. It refuses 22 slow rows on 11 nets
  (pb15: R540.2's via only).
- **Running: the TX1 port, a24_zt1x1 / a24_zt1x2** (seeds 101 and 102, PGIDs in build/rc3/a23_pgids.txt). Each is a
  rework of zz97 on gen_zt_tx1 with DRONECHIRP_TROM_HMAX=6.3, NEGOTIATE, HALO and ANALOG_OUTER. They rip TX1_P/N and the
  11 nets whose rows TX1 refuses (S_F9PB_SDA, VIO, TX_EN_3V3, F9PB_SCL_C, S_TRIG, S_ALERT_N, S_F9PA_SDA, F9PB_PPS_IN,
  F9PB_3V3, F9PA_SCL_C, F9PA_3V3); their rows are relaid hard where they still fit. To judge each:
  - KiCad pieces;
  - `python3 tools/rules_check.py` in5_split (TX1 0);
  - +2V5_CML whole, and dc.py on it and +3V3;
  - lane_match after the finish's tune (FINISH_LINE stays 9e, with DRONECHIRP_TROM_HMAX=6.3 exported by hand).
- **The closure step after it rips** the port's best board's nets in pieces and their walls (link_walls.py), plus
  Net-(C122-Pad1), Net-(Q501-G) and TP_FF_A. On zz97 the walls were DET_CLK, Net-(C507-Pad1), FF_NTC_B_P, ADC_AIN4
  and DET_REF; PLL_CSB and REF_FILTA have plan rows (ROWS_SOFT them if they stay walled). At most 15 nets.
- **The finish:**
  - The dry4 rehearsal: grow_vias keeps grown vias off their own net's via pads. fix_vias' shove may take planned slow
    and rail tracks round a new via outside the EM boxes. Fix: power_vias 111 -> 63 and fast_return 43 -> 37 (dry3:
    101 -> 66, 38). Five heater-string vias got their second via.
  - FINISH_LINE=9e|9f picks the gates' placement, and on 9f the 6.3 mm trombone depth.
  - New gate power_vias_dc (DECISIONS: power_vias by dc.py's solved current).
- **Rulings since 22:00 (DECISIONS):**
  - fast_return's 125 MHz reference nets pass at up to 2.0 mm.
  - power_vias is judged by dc.py's solved current.
  - dry3's cavity flag (zt: ground vias beside Q501's pour on the release board).
  - TX1 v2 and its 6.3 mm trombone; the bridge condition is met.

**The coordinator's update (2026-12-10, between 21:41 and 21:43 by `date`): both lines run.** The owner's ruling: the zt line on 9e is
the release candidate, and 9f / g10 runs beside it (Pod layout agent 23; build/rc3/a23/AGENT23_STATE.md). Item 0 below
is agent 23's. For the zt line:
- Steps a23_zz97 / a23_zz98 on zy95 (from 20:49). Keep the better one, as below.
- **The next zt step's rip list adds three things** besides the nets still in pieces, at most 15 nets in all:
  - **Not TX1 yet.** JLC in5_split: TX1 is a planned lane laid under +3V3 and the +2V5_CML stem, and the router's
    cost can't move it (a23_tx1, stopped). Its fix is a lane and In2-pour re-plan in g10 (DECISIONS, 22:04). The zt
    line takes that gen change by a rework once it exists: TX1_P, TX1_N, and the nets its new pours and lane displace.
  - Net-(C122-Pad1) and Net-(Q501-G). This is cp_ground: the LMX2572 loop filter's R110 -> C122 leg is 2.4 mm apart
    and runs 40.4 mm round the board on In2 (RC2.1: 2.4 mm), because a Q501 gate via sits between the two pads at
    (46.9, 86.9).
  - **TP_FF_A, a release blocker:** J202's MMCX test jack net runs 58.5 mm on a 7.8 mm tree, so make_release's
    detour_check fails it (an RF net over 1.5x and 10 mm; RC2.1 passes). gates.sh now runs detour_check, as of
    2026-12-10.
  - Router detours on zy95 that can go in too if there is room (`python3 tools/detour_check.py BOARD` lists every
    net over 2x its tree): FF_NTC_A_N +84 mm, SWCLK and SWDIO +27 each.
- DRONECHIRP_SPLIT_COST stays off. It can't move the planned lanes, and on 9f it costs P2C_CLK via pairs.
- **The finish** now has the steps cml, split, clean and fields after fix (tools/rc3/finish.sh's header). The
  rehearsal dry2_zv93 checks them. Then `translate_board.py IN OUT --hug` (tried on the cleaned rehearsal: 140 x 235
  at (25, 15), "B is A moved"), with the title block's date set to the release date.
- analog_ref has a pre-ruling (DECISIONS, 21:50). fast_return comes item by item on the closed board: ret, nudge and
  shove already run in the fix step.

0. **First: the 9f / g10 round (the coordinator, 09:02: the owner allows moving Q501 and re-routing for it; no rush).**
   The zt line's step below becomes a fallback, run only on idle cores.
   - **Placement 9f from 9e with Q501 at least 25 mm from its sensor U505** (layout A has 13.7 mm; RC2.1's spot was
     27.5 mm; a22h's model: Q501 alone at RC2.1's spot (55.5, 64.0) gives P2f worst 2.92 ps against 4.15, the hot-day
     SAWs +0.81 C). Q501's drain pour, its string R511 (3.3 V group 1) and +3V3_HTR's path go with it (checks.py's
     drain_pour 120 mm2, heat33_path, drain_guard; the Tj gate). tools/rc3/make_placement.sh / place_moves.py /
     moves_9e.json are 9e's recipe.
   - **Check 9f with the gate's thermal model before any routing:** tools/podfix/thermal_gate.sh on the placement (P2f
     worst, and its hot-day number against RC2.1's 3.42 ps), and heater_tj.sh. a22h's runner (build/rc3/a22h/gate.sh,
     run.py, mkplace.py) moves a part in the model.
   - **Then plan g10 from g9.2, re-laying only the rows Q501's move touches** (cut_rows.py round the moved pads, trials
     as agent 21's g9W; plan_rows.py / moved_rows.py to show what moved; plan_ends.py 0), **its plan test (pb16) with
     plan_gates.sh, and a full-build campaign** (tools/rc3/campaign.sh, NEGOTIATE, HALO, ANALOG_OUTER), closure steps
     with every rip list from link_walls.py, and the finish as below.
   - **Next-revision items the same re-placement could fold in** (each needs its own yes): the uncoupled stretches'
     fix list (agent 21's state: CLK_Q2 / CLK_Q0 at U103: R114 and its via, R132, R133, C146, R137 off the lanes'
     side-by-side spots; the sampler clocks: R115-R118, C723/C724/C823/C824; TX0 / TX1 at J1: lay each lane's via
     pair side by side; every fan-out at U103, the samplers and J1 inside the 1.5 mm breakout budget), which S6's model
     closes for RC3 otherwise; the pads walled by the plan's own copper in every campaign (INJ0_N at R285.2 by
     Net-(U201-R); Net-(D402-K) at D402.1 / R439.2; C501.1 boxed by REF_FILTA, SQ_P and Net-(C515-Pad1); C827.2's GND
     island); analog_ref's rail-facing sense runs (HEAT1_I In3 34.6 mm under +2V5_CML, FF_NTC_A_P 21.4 mm, HEAT4_I
     14.4 mm under +3V3_RF on dry_zv93).

1. **(Fallback, idle cores only) The base: a22_zy95, KiCad 3 nets / 7 links** (SNS_SCL 2, SNS_SDA 4, Net-(C501-Pad1)
   1; zv93 3 / 9; zy96 stopped at router 10). Its stuck nets' walls (link_walls.py, 09:12): DET_CLK, SPI_SCK,
   Net-(C3401-Pad2), Net-(C3403-Pad2), IMU_SA0, IMU_SDX, Net-(U102-VbiasVCO2), Net-(U103-VREF), Net-(C515-Pad1),
   Net-(U501C--), and Net-(C122-Pad1) (charge pump), Net-(R544-Pad2) (heater string link), REF_SQIN_N (hard row), left:
   ```
   cd ~/pcbs/DroneChirp-TXR
   BEST=build/rc3/runs/a22_zy95/hardware/DroneChirp-TXR.kicad_pcb      # the best: KiCad 3 / 7 (09:11)
   python3 tools/rc3/kicad_pieces.py $BEST --json /tmp/best_pieces.json
   ~/.local/kicad10/AppDir/AppRun python3.11 tools/rc3/link_walls.py $BEST /tmp/best_pieces.json 1.2 gen/rc3_slow.json
   ```
2. **The next zt step (the coordinator, 07:54): the stuck nets, +5V_HEAT with its g9.2 rows hard (the 1.0 mm feed and
   g9.1's jog), the router walls at the link ends; at most 15 nets; two seeds.** On zy95 (14 nets):
   ```
   RIP='SNS_SCL,SNS_SDA,Net-(C501-Pad1),+5V_HEAT,DET_CLK,SPI_SCK,Net-(C3401-Pad2),Net-(C3403-Pad2),IMU_SA0,IMU_SDX,Net-(U102-VbiasVCO2),Net-(U103-VREF),Net-(C515-Pad1),Net-(U501C--)'
   ROWS_SOFT='SNS_SCL,SNS_SDA,Net-(C501-Pad1)' bash tools/rc3/rework.sh a23_zz97 $BEST 97 "$RIP" 9e DRONECHIRP_NEGOTIATE=1 DRONECHIRP_HALO=1 DRONECHIRP_ANALOG_OUTER=1 > build/rc3/launch_a23_zz97.txt 2>&1 < /dev/null &
   ROWS_SOFT='SNS_SCL,SNS_SDA,Net-(C501-Pad1)' bash tools/rc3/rework.sh a23_zz98 $BEST 98 "$RIP" 9e DRONECHIRP_NEGOTIATE=1 DRONECHIRP_HALO=1 DRONECHIRP_ANALOG_OUTER=1 > build/rc3/launch_a23_zz98.txt 2>&1 < /dev/null &
   cat build/rc3/runs/a23_zz97/run.pid build/rc3/runs/a23_zz98/run.pid      # record both PGIDs
   grep -o 'DRONECHIRP_REWORK_ROWS=[^ ]*' build/rc3/runs/a23_zz9?/run.sh     # +5V_HEAT must be in both
   ```
   Both seeds route the three signal nets free (as zt/zv/zy95) and lay +5V_HEAT's rows hard: zy96, which laid the three
   nets' g9.2 rows hard, disturbed 26 nets round them and stood at router 10 after its wider repair (stopped 08:45).
   Expect +5V_HEAT's long 1.0 mm rows to displace router copper too: if the first pass is far behind, stop it early. Never pipe rework.sh (its background child holds the pipe). A
   step takes about 1 h 36 min.

   **The release bar on the rehearsal's level-or-behind items (the coordinator, 08:35; DECISIONS.md):**
   - **Must PASS on the release board** (fixed in the closure or the finish): launch_check --in2 (2 failures on
     dry_zv93) and JLC in5_split (23 crossings on 8 nets): signals over plane splits; **DRC at 0** (dry_zv93's 19
     violations: track_dangling 9, via_dangling 5, silk_over_copper 2, silk_overlap 2, zones_intersect 1; its 9
     parity items are all footprint_symbol_field_mismatch "Missing symbol field 'Production'" on the MMCX test jacks
     J102, J103, J104, J202, J203, J302, J303, J702, J802: a field on the footprints their symbols lack, for gen's
     schematic or footprint side); **the dc IPC row on +2V5_CML** (g8b's 0.20 mm In2 row at 0.615 A, at (92.1, 54.3)):
     widen it with widen_net.py in the finish (as the pll step does +3V3_PLL), or re-lay g9.2's +2V5_CML rows in the next
     step if DRC won't let it widen; **the sheet:** the real finish runs translate_board.py --hug.
   - **fast_return:** the 19 outside the boxes reach 0 or come to the coordinator item by item, and the total at most
     30 (RC2.1 40). The knob that adds return vias is fix_vias.py's "ret" fix (a ground via 0.66-1.00 mm off each
     listed fast via, RET_RING; run alone with --only ret, more passes with --rounds N); --nudge-planned (moves a
     planned ground via too: 37 on dry_z2) needs a ruling first.
   - **To the coordinator item by item, with the facts:** analog_ref's 10 nets (for each its bandwidth or filter, the
     rail above or below it and that rail's noise source; the planned HEATn_I rows under +2V5_CML / +3V3_RF are
     expected to be slow sense lines); cp_ground's 13.2 of 73.0 mm.
   - Thermal P2f (4.17 on dry_zv93) stays the recorded hot-day exception; uncoupled 11/11 the known limit.
3. **When a board reaches 0 nets / 0 links by kicad_pieces.py (GND included), before its finish:**
   ```
   B=build/rc3/runs/<closed>/hardware/DroneChirp-TXR.kicad_pcb
   K="$HOME/.local/kicad10/AppDir/AppRun python3.11"
   $K tools/rc3/plan_in.py build/rc3/runs/pb12/rails.kicad_pcb $B --box all --nets "$(cat build/rc3/a22/hard_nets.txt)"   # against c15h_s13's 71 (tune's meanders)
   python3 tools/rc3/plan_rows.py $B build/rc3/rc3_slow_g8b.json build/rc3/rc3_slow_g9_2.json
   bash build/rc3/a22/moved_board.sh $B <tag>          # moved rows against pb12 -> build/rc3/a22/moved_<tag>.json
   python3 tools/rc3/anchor_check.py $B
   python3 tools/rc3/plan_ends.py $B --rules $(dirname $B) --json build/rc3/a22/ends_<tag>.json
   python3 tools/rc3/plan_ends_fix.py $B build/rc3/a22/ends_<tag>.json <OUT>   # one segment each; HOLD over 0.05 mm2 -> coordinator
   ```
   Then on OUT: kicad_pieces.py --refill (no net worse), KiCad's DRC refilled (no new violation), plan_ends.py again
   (0). **+5V_HEAT:** its narrowest segment from the entry pour to the strings at least 0.80 mm (Power_5V), KiCad 0,
   dc.py +5V with no MODEL GAP (the coordinator's conditions).
4. **g9.2's rows the zt board carries:** #1 +3V3 and #4 +2V8_GNSS (as on dry_zv93), plus the nets the step re-laid:
   ```
   python3 tools/rc3/restore_items.py build/rc3/runs/pb15/rails.kicad_pcb <OUT> <s1> +3V3 108.8,56.95,109.15,57.05 --layers F.Cu
   python3 tools/rc3/restore_items.py build/rc3/runs/pb15/rails.kicad_pcb <s1> <s2> +2V8_GNSS 72.15,62.55,72.95,62.85 --layers F.Cu
   cp -r $(dirname $B)/checks $(dirname <s2>)/
   ```
5. **The finish (about 60 min; dry_zv93 took 53):**
   ```
   FIX_PLAN=$PWD/build/rc3/runs/pb12/rails.kicad_pcb setsid nohup bash tools/rc3/finish.sh FINAL <s2> > build/rc3/finish_FINAL.log 2>&1 < /dev/null &
   ```
   Then plan_ends.py on build/rc3/finish/FINAL's last board (0); translate_board.py --hug, then --check (140 x 235 mm at
   (25, 15)); hole_keepout.py; the silk read (CLAUDE_PCB.md section 6, DECISIONS' silk rulings); the gate table and S6:
   ```
   python3 build/rc3/a22/gate_pair.py build/rc3/finish/FINAL/gates build/rc3/rc21_gates/gates build/rc3/a22/gate_table_FINAL_vs_rc21.txt
   python3 tools/rc3/s6_list.py build/rc3/finish/FINAL/gates --moved build/rc3/a22/moved_<tag>.json=zt-line --out build/rc3/a22/s6_list_FINAL.txt
   ```
   Bring the coordinator, item by item: fast_return (must end clearly ahead of RC2.1's 40), analog_ref, cp_ground,
   in2, in5_split, the +2V5_CML IPC row, +5V's DC, P2f (the recorded exception under 4.6), and the S6 "outside" items.
6. **Thermal:** on the closed board, the gate's model at each of CAMPAIGN.md's set points for RC3 and RC2.1 (THERMAL.md
   16's open item: the 0 C campaign at 55 C read 4.82 ps).
7. **Docs:** README, docs/DETAILS.md, THERMAL.md and BRINGUP.md lines citing pb13 (`grep -n pb13`) to the closed
   board's numbers; the shared BOARD_COMPARISON.md and DESIGN_REVIEW_PROMPT.md as a patch for the coordinator
   (tools/parity_check.py --push). Not installed into hardware/ until the coordinator says.

### Pod layout agent 19's state (2026-12-09, from 14:06; kept current)

- **Task:** RC3 from agent 18's hand-back (below) to "ready to install": g8 (n5 folded), its plan test and gates,
  campaign c15 with the negotiation, closure to 0 nets in pieces by the router and by tools/rc3/kicad_pieces.py (GND
  included), then the finish to the coordinator's bar. Not to install into hardware/. PGIDs: build/rc3/a19_pgids.txt.
- **Pruned (14:07):** agent 18's list (runs a18_t1, a18_t2, a18_n1-n3, a18_w1, a18_d13, pb7, pb9; finish_dry,
  gen_a18dbg) and, looked at first, superseded runs on older plans: e18_p1, p2, q1, t1-t7, t8a; pb4-pb6; a16_w1;
  a17_p2, a17_p4, a17_r13; c7_s3, c9_s4, e1; c13_s1-s12 and s14 (kept c13_s13, c12_s10, a17_r14). build/rc3 3.1 -> 1.9 GB.
- **Adopted jobs:** a18_x2 stopped 14:12 (after its negotiation 6 in pieces, undone 5 -> 9: behind x1's line). a18_x3
  (the c14 line) runs on. a18_n5: its 17 nets all whole at the plan point (negotiated 2 -> 0, round 9, 571 s), but
  **HEAT3_I in pieces after the rails** (walled at once; whole in pb10 without the 17) and SZG_SDA walled in the
  after-rails trial (before its negotiation). By agent 18's rule (a rail left in pieces: trial its link first at the
  plan point), not folded as is.
- **Trials a19_n6a / a19_n6b (from 14:15):** HEAT3_I first at the plan point, then n5's 17 negotiated, the nine after
  the rails; n6a on g7's code, n6b on g7 with my plan additions (below). The one that ends all whole folds into g8.
- **Plan additions (gen/, each env-gated, default on):**
  - gen/edge_plan.ruled_vias (DRONECHIRP_RULED_VIAS): the coordinator's two GND vias at (74.6, 33.8) and (5.4, 33.8)
    (J801/J701 slot-side gaps), laid as planned copper before the edge walk. Both launch boxes go on S6's list.
  - gen/routes EP_PATTERNS/EP_NEED "ADS112C04": 1 via in the 0.8 mm pad (DRONECHIRP_EP_ADS; EP_SMALL lets a paddle
    under 0.9 mm take its pattern). tools/rc3/checks.py: EP_MIN "ADS112C04" (1, ds), EP_EITHER (2 vias in the pour within
    1.5 mm, the ruling's alternative), and every GND pad under a chip's body counted (EP_UNDER_INSET: inside the box of
    the part's other pads' centres): ep_vias lists 32 pads (30 + U416/U417). On a18_x1: U417 1 of 1, U416 0 of 1 (its
    pour has 1 via of 2): FAIL until the plan's via.
  - GND islands: tools/rc3/gnd_join.py (new; shortest ground track on the pad's layer to an existing GND via, 0.2 mm
    from other nets, on a 0.05 mm grid). On pb10's planned board after the rails: C440.2 1.84 mm to (32.80, 76.70),
    C132.1 2.62 mm to (51.90, 76.00), J802.2's SW leg 1.0 mm to (46.56, 64.16), its NW leg 0.5 mm to C837.2's via;
    all B.Cu, 0.25 mm. gen/rc3_supply.GND_ISLAND_TRACKS, laid by edge_plan.gnd_islands (DRONECHIRP_GND_JOINS).
    J802's two refused via entries taken out (each had left its join as a dangling stub). **C540.2: no path within
    6 mm** (HEAT_EN's B row north and east, C540.1 south, THERM_N's and +3V3_HEAT's vias west; RX1's In2 lane bans a
    via): needs a row change.
- **tools/rc3/clk_clear.py to the ruling:** switching nets (SPI_SCK, SPI_MOSI, PLL_CSB, SNS_SCL, SZG_SCL, *PWM*) gated:
  within 0.5 mm, within 30 degrees of parallel, 1.0 mm or more (summed per pair and layer pair, no shorter than a
  stretch); the slow nets listed ("list"). On a18_x1: 3 FAIL (REF_SQIN_N by SPI_SCK on In3 2.8 mm, closest 0.45;
  U102-RFoutBM by SPI_MOSI on F 1.9 mm, 0.32; U102-RFoutAP by PLL_CSB on F 1.4 mm, 0.33), 2 listed.
  The two U102 FAILs are planned copper (pb10, n5: the only FAILs on the plan); router copper adds 1-3 a seed on c14
  (REF_SQIN_N/SPI_SCK or SPI_MOSI on In3, CLK_Q0P/SNS_SCL on In2 5.8 mm, REFCLK2_P/SNS_SCL, REF_OUT2N/SNS_SCL or
  PLL_CSB, U102-RFoutAM/SNS_SCL).
- **U102's escapes (gen/revb_plan.escapes, RC3):** PLL_CSB (pin 24) leaves its pad's end at 45 degrees to the same via
  (40.5, 76.96); SPI_MOSI (pin 17) gets a planned escape that steps 0.18 mm off RFoutBM's line past the pad, to the
  fan-out's own via spot (44.38, 80.25); both pins out of the fan-out (routes.NO_FAN_PINS). By my arithmetic the
  counted runs drop to 0.89 mm each (limit 1.0); the plan test and clk_clear on it decide.
- **Clock halo (gen/routing.Router.halo, DRONECHIRP_HALO=1, off by default):** while a clock net is routed the
  switching nets' tracks on the same layer stand 0.5 mm wider (and the other way round); not near the route's own
  starts and goals (1 mm blocks); a search walled with it is run again without it. Trial a19_n6c tests it.
- **Anchor check (CostasLink item 1):** tools/rc3/anchor_check.py (every part against its placement row: position
  0.01 mm, rotation, side); gen/board.py runs the same test after placing and refuses the run on any drift ("board:
  anchors: 916 parts at their placement rows" in n6c). a18_x1's board: 0 drifted.
- **tools/rc3/stitch_rc3.py:** the "pour" step (EP_POUR's 2 vias within 1.5 mm) also serves the ADS112C04s that have no
  via in the pad; the "ep" step asks 2 of ADL5904 (the ruling), not 4.
- **ADS112C04 U416:** its pad stands on +3V3_RF's planned 0.8 mm In3 trunk (x 35.9-36.7), so the plan's via in the pad
  is refused ("EP U416: 0 of 1"). It takes EP_POUR's condition instead (the ruling's alternative): stitch's pour step.
- **c14's systematic nets (router count, 14 seeds on g6):** REF_OUT2N 14, REF_MON_AC 14, HEAT_ARM 14, FF_EN_B 14,
  SNS_SDA 11, DET_CLK 11, SNS_SCL 9, HEAT3_I 7, SPI_SCK 6, PLL_SYSREFREQ 6, F9PB_PPS_IN 5. n5's 17 cover REF_MON_AC,
  HEAT_ARM, SNS_SDA, SNS_SCL, F9PB_PPS_IN; n6 adds HEAT3_I. **Trial a19_n7 (from 14:31, PGID 2826890):** DET_CLK,
  REF_OUT2N and FF_EN_B also at the plan point (first), with HEAT3_I and the 17; for closure (as g9) if it ends whole.
- **x3 done (14:31):** KiCad 4 nets / 8 links (GND 5, F9PB_PPS_IN, REF_MON_AC, DET_CLK); HEAT_ARM closed by skipping
  BAND_A_V2's row. **Closure x4 (from 14:33, PGID 2827592)** on x3's board with gen_g6a: F9PB_PPS_IN, REF_MON_AC,
  DET_CLK, REF_MON_BIAS and their walls (11 nets), negotiation on, BAND_A_V2's row skipped.
- **Gate map (helper, 14:40):** docs/review/RC3_GATE_MAP.md: each of RC3_PLAN 3's 20 rows and 9's 74 rows with its
  gate's file:line. 15 of 20 and 66 of 74 have one; 22 audit rows have no copper gate (netlist, BOM, by hand). Gates
  cited that do not exist: pair_skew's uncoupled column, dc.py's VIO and 1.6 A rows, launch_check's legs check
  (checks.py sma_legs does it), tools/rc3/gates.sh. No runner fails on an error (gates_planned.sh runs checks.py with
  --report); the finish runs each gate itself and reads its exit.
- **Trials (15:15):** n6a/n6b (HEAT3_I first, then the 17): 18 whole at the plan point (n6b 792 s), but after the rails
  HEAT2_I, Net-(R520-Pad2), Net-(R543-Pad2) in pieces; identical on g7's code and on mine (the plan additions are
  neutral there). n6c (the same with the halo): 18 whole (745 s), after the rails HEAT2_I, Net-(R520-Pad2): the halo
  routes as before. n7 (DET_CLK, REF_OUT2N, FF_EN_B too): 21 whole (920 s), after the rails +5V and HEAT2_I. n8 (on g8:
  the four heater links): HEAT3_I walled at R528.2 by the 17's planned rows (MON_5V, MON_2V5_CML, SNS_SCL,
  Net-(U501B--)): only a joint negotiation frees it. **a19_n9 (from 15:22, PGID 2859729): all 24 at the plan point on
  g7, negotiated together, the nine after the rails**, for g9 (closure).
- **Plan g8 (14:50)** = `tools/rc3/fold_stages.py build/rc3/runs/a18_n5/a18_n5_rows.json build/rc3/rc3_slow_g7.json
  build/rc3/rc3_slow_g8.json "a18_n5 ..." --plan "<n5's 17>" --rails "<the nine>"`: 84 nets, 2367 items, none left to the
  router; gen/rc3_slow.json = rc3_slow_g8.json (f61318a904fb); gen/*.py 6758bfc566d2. **Plan test pb11 PASS on refusals**
  (rev B 591 segments / 225 vias, early 142, lanes 10 of 10, local 29, plan 1406, all 0 refused; ruled vias laid; GND
  tracks C440.2, C132.1, J802 x2 laid; C540.2 left); rails in pieces after the rails: HEAT3_I (as n5).
- **pb11's gates (build/rc3/gates/*pb11*, plan_gates.sh):** DC: +3V3_PLL **1.210 % FAIL** (pb10 0.899 %; the rails-stage
  route goes round the 17's rows: F.Cu 0.8 mm 82.7 mm against 43.1, In2 51 against 34); +2V5_CML 0.117, +3V3_RF 0.438,
  +2V8_GNSS 0.149, +3V3 1.534 (3 %), +5V 2.065 (3 %); IPC row: +2V5_CML In2 0.20 mm 0.615 A 12.7 C. Tj PASS. Thermal
  PASS (P2f 4.14 of 4.6 ps, Ls 0.0167 of 0.030 dB). PDN: U501 -1.5 dB; U407 and U901 10.2 ohm at 1 kHz on +3V3 (e18_p3
  0.87): to judge on the closed board. checks.py: edge_stitch 8 mm in 2 gaps (the SMA bridges), sma_legs PASS, ep_vias 2
  (U416, as above), tp_ground 2 (J802's legs: the finish's tp step), layer_marks (stack-up block absent on the planned
  board), copper_short 1 (FL2301-CELL, as before). clk_clear 0 FAIL (U102's runs 0.9 mm each).
- **C540.2:** a move west of U517 (placement 9f, trial pb12) put its pads 0.19 mm from R522.1/R511.2 (2512 pads to x 40.17)
  and from U517.1: 9f withdrawn (rc3_supply.PAD_JOIN_TRACKS left empty, the code kept). Needs a row change (HEAT_EN's B
  row, THERM_N's via, or +3V3_HEAT's trunk vias), for closure.
- **Campaign c15 (from 14:51, gen 6758bfc566d2, g8, placement 9e):** `tools/rc3/campaign.sh c15 9m 9e "1 ... 7" 24
  DRONECHIRP_NEGOTIATE=1` (PGID 2836457) and `tools/rc3/campaign.sh c15h 9m 9e "8 ... 14" 24 DRONECHIRP_NEGOTIATE=1
  DRONECHIRP_HALO=1` (PGID 2837268). All 14 launched by 15:00 on the same gen; gen/ frozen until then.
- **Stopped as not useful:** x4 (6 in pieces from x3's 3), n6a, n6c, n7, n8 (results above).
- **The coordinator on pb11 (15:30):** g8 and c15 accepted. To fix in g9 or closure, no waiver: DC's IPC row (+2V5_CML on
  In2 at 0.20 mm, 0.615 A, 12.7 C: widen the neck or add copper in parallel) and +3V3_PLL's 1.21 %. Accepted: U416 takes
  the pour alternative; C540.2 a row change in closure; the halo stays off by default unless c15h shows it costs
  nothing. Silk (Jason, CostasLink Prompt 55): with room, top to bottom: board name (largest), "Jason Gallicchio", date,
  URL; short of room, drop from the bottom of the priority list (the date last). Finish items from CostasLink's lessons:
  (a) test the U416 pour step and any stitch_rc3 pour change by refilling a copy of the output and measuring that;
  (b) accurate analog nets (REF_MON_AC, the ADS112C04 inputs, heater sense, the PLL's tuning node): no rail track or pour
  on In2 or In3 under them, fixed or listed; (c) a mask-dam sweep of every pad pair of different nets on each face
  (copper distance less both mask expansions), fail under 0.10 mm.
- **Finish tools (15:30):** tools/rc3/mask_dams.py (item c): on x3's board 20 pairs under 0.10 mm, all J1's (Samtec QTH,
  0.2 mm copper gaps, 0.0508 mm mask each side: 0.098 mm); the B8666s read 0.125 (agent 17's solder-mask-defined lands; 0.2 mm since RC3.2).
  **gen/board.py now sets J1's SMD pads' mask expansion to 0.04 mm (RC3): 0.12 mm dams, 0 under 0.10 on a test copy.**
  tools/rc3/analog_ref.py (item b): the coordinator's nets (REF_MON_AC, U416/U417's inputs Net-(U41x-AIN3), CML_SNS_A/B,
  FF_NTC_*; HEATn_I; VTUNE, Net-(U102-CPout), Net-(C122-Pad1)) on In2/In3 against rail copper on the facing layer.
  On x3's board 6 nets fail (HEAT1_I 22 mm, mostly under In2's +2V5_CML/+3V3_RF pours; HEAT2_I 9; FF_NTC_B_P 6.3;
  FF_NTC_B_N; CML_SNS_A; CML_SNS_B); REF_MON_AC and the PLL's nodes clean. **gen/routing.Router.analog_outer
  (DRONECHIRP_ANALOG_OUTER=1, off by default):** those nets searched on F.Cu/B.Cu first, the asked layers only if
  walled: for closure reworks that rip them. tools/rc3/cap_spot.py: free spots for a two-pad part (C540: none on B
  outside HEAT_EN's U; on F 2.2 mm from U517.1, but its +3V3_HEAT pad then has no path to a via).
- **DC's IPC row on pb11:** the 0.2 mm +2V5_CML run is router copper from the rails stage (In2, page (95.6-97.5,
  42.0-44.3), 4.05 mm, 0.615 A) between the planned trunk vias' In2 piece and the via at (67.3, 27.0) board; the full
  flow's post-route widening (routes.POWER_AUGMENT, "the 0.2 mm In3 run's twin") does not run in a plan test. Judged
  on c15's finished seeds; fixed in closure if it stays.
- **C540.2's row change (g8b, 15:35):** THERM_N's escape via moved from (40.6, 44.05) to (39.9, 44.6) (where its In3 row
  turns), its F line from R553.1 round the east of the old spot (41.06, 43.32)-(41.06, 44.35)-(40.9, 44.51)-(40.3,
  44.51)-(40.1, 44.6) (0.165 mm from +5V_HEAT's 1 mm F track); its two stubs to the old via out of rc3_slow.json (68 ->
  66 rows); C540.2 gets a ground via at (40.6, 44.05) (GND_ISLAND_VIAS, a B.Cu join). gen/rc3_slow.json =
  build/rc3/rc3_slow_g8b.json (1de5ec192f5d). **Plan test pb12 PASS on refusals (15:40-15:57, PGID 2868682):** rev B
  596 segments / 225 vias (the first try refused THERM_N's via at (39.9, 44.6), 0.15 mm from +3V3_HEAT's 1 mm In3 leg:
  moved to (39.85, 44.5)), early 142, lanes 10 of 10, local 29, plan 1404, all 0 refused; rails in pieces: HEAT3_I (as
  g8). C540.2 is joined: its own fan-out took the freed spot, a GND via at (40.60, 43.90) with a 0.25 mm B join;
  THERM_N whole round the move (KiCad: its join at the old via spot, apart on pb11, is whole on pb12). Gates:
  plan_gates.sh pb12 (PGID 2880054).
- **edge_plan.gnd_islands bug fixed:** a pad done by an earlier table was searched again ("is" between two SWIG wrappers of
  one pad never matched): _same_pad compares reference, number and position.
- **Finish item (a) tested on x3's board:** stitch_rc3 --only pour added 2 vias (U416 and one TPS22975); the output
  refilled twice (BuildConnectivity between) and measured: checks.py ep_vias PASS, U416 met by the pour (0 of 0 in the
  pad, 2 in the B fill within 1.5 mm).
- **c15 so far (16:20):** after the repair 11-16 nets in pieces by the router (c14 on g6: 7-16); the negotiation took
  none off on s3 and h9 (12 -> 12). The new walled set is SPI_SCK, HEAT3_I, Net-(C501-Pad1), FF_NTC_A_P/N, CML_SNS_B,
  PLL_SYSREFREQ, FF_EN_B, Net-(Q501-G), Net-(D402-K), HEAT1_I/HEAT2_I, BAND_B_V1: the 17 nets planned in g8 moved the
  walls (agent 18's "planned rows saturate"). c15h_s9 finished: KiCad 13 nets / 18 links.
- **Trial n9 (15:22-16:20):** the 24 nets whole at the plan point (1110 s), +5V in pieces after the rails (n7 too).
- **Rebase y1 (from 16:05, PGID 2884132):** `tools/rc3/rework.sh a19_y1 build/rc3/runs/a18_x3/hardware/DroneChirp-TXR.kicad_pcb
  6 "F9PB_PPS_IN,REF_MON_AC,DET_CLK" 9e DRONECHIRP_NEGOTIATE=1` on today's gen (g8b): x3's router copper onto g8b's plan.
  The import left out the items of 26 nets that meet the new copper: 27 nets in pieces before routing.
- **c15 finished seeds (16:40; KiCad nets / links):** s1 14/19, s3 13/17, s4 14/19, s6 14/19, h8 13/17, h9 13/18,
  **h13 12/16** (GND 2, INJ0_N, SPI_SCK, PLL_SYSREFREQ 2, HEAT3_I 2, REF_OUT2N, Net-(Q501-G), Net-(C501-Pad1),
  Net-(D402-K), +5V_HEAT, CML_SNS_B 2, FF_NTC_A_P), h14 14/18; s2, s5, s7, h10, h11, h12 still finishing (router 12-15).
  c14's best was 9/14. GND 2 links (c14: 5-7): the planned ground tracks work. The halo costs nothing (c15h 12-14
  against c15 13-14): off by default (the coordinator), on in closure reworks for clk_clear.
- **Closure z1, z2 on c15h_s13 (from 16:39; PGIDs 2905119, 2905607):** `tools/rc3/rework.sh a19_z1
  build/rc3/runs/c15h_s13/hardware/DroneChirp-TXR.kicad_pcb 13 "INJ0_N,SPI_SCK,PLL_SYSREFREQ,HEAT3_I,REF_OUT2N,
  Net-(Q501-G),Net-(C501-Pad1),Net-(D402-K),+5V_HEAT,CML_SNS_B,FF_NTC_A_P" 9e DRONECHIRP_NEGOTIATE=1 DRONECHIRP_HALO=1`;
  z2 the same with DRONECHIRP_ANALOG_OUTER=1 (finish item b). Both on gen g8b (THERM_N/C540, J1's mask).
- **tools/rc3/finish.sh TAG BOARD [STEPS] (new, 16:45):** the finish's copper steps in order (tp: move_part TP424;
  islands: gnd_islands; stitch: stitch_rc3 all steps; grow: grow_vias), each board kept in build/rc3/finish/TAG/N_step/,
  then every gate into build/rc3/finish/TAG/gates/ (kicad_pieces refilled, checks.py, clk_clear, analog_ref, mask_dams,
  anchor_check with TP424 allowed, rules_check's JLC rows, pair_skew, sim/pi, heater_tj, thermal_gate) and the verdict
  lines in gates.txt. Rehearsal on a18_x3's board (finish/dry_x3, PGID 2906458): tp moved TP424 to (43.70, 33.40) B;
  islands joined J802.2 (2 vias), no spot for C132.1, C440.2, C540.2 (g6a's plan: g8b plans all three); stitch 229 vias.
- **c15 complete (17:45; KiCad nets / links):** s1 14/19, s2 15/19, s3 13/17, s4 14/19, s5 13/17, s6 14/19, s7 14/20, h8
  13/17, h9 13/18, h10 14/18, h11 13/18, h12 16/20, **h13 12/16**, h14 14/18. In nearly every seed: INJ0_N, SPI_SCK,
  PLL_SYSREFREQ, HEAT3_I, REF_OUT2N, Net-(C501-Pad1), Net-(D402-K), +5V_HEAT, CML_SNS_B (and FF_NTC_A_P/N, FF_EN_B,
  Net-(Q501-G), PLL_SYNC, PLL_CE, VTUNE_MON in some). Kept: s3, h8, h9, h13 (the rest pruned).
- **y1 done (17:43):** x3 rebased onto g8b: KiCad 9 nets / 17 links (GND 4, +3V3, SNS_CML 2, SNS_SCL 4, F9PA_SDA_C,
  Net-(Q501-G), REF_MON_AC, REF_MON_BIAS 2, DET_CLK); router 9 after the repair and after the negotiation.
- **Closure steps running (17:47):** z1, z2 on c15h_s13 (router 12 -> 8 after the first repair, in the 2400 s wider
  repair); **y2** (PGID 2939345) on y1's board: rip SNS_CML, SNS_SCL, F9PA_SDA_C, Net-(Q501-G), REF_MON_AC,
  REF_MON_BIAS, DET_CLK, +3V3, negotiation and halo on; **z3** on c15h_s8 (its 12 signal nets).
- **Silk order (17:50, gen/silk.IDENT_RC3):** Jason's order via the coordinator: name, "Jason Gallicchio", date, URL
  (licence after, where room), dropping URL, then Jason, then the name; the date last. Not done: the name in a larger
  size (one block is one KiCad text). Runs launched before 17:50 (z1, z2, z3, y2) carry the old order: the closed
  board needs one more rework (or a silk pass) on today's gen.
- **Rehearsal dry_x3 done (17:12; build/rc3/finish/dry_x3/gates.txt):** the script runs end to end (pair_skew now runs
  before checks.py and feeds its lane row). On x3's board after the finish: KiCad 4 nets / 6 links; checks.py FAILs
  fast_return 42 of 113, power_vias 92, gnd_pad_via 7, sma_legs 1 (J402: g6a's plan, g7 clears it), shunt_gnd 10 of 18,
  edge_stitch 288 mm in 17 gaps (g6a: no edge plan); tp_ground, ep_vias, copper_short, layer_marks PASS; clk_clear 3,
  analog_ref 6 nets, mask_dams 20 (J1: fixed in gen/board.py since), anchor 0 drifted; DC **+3V3_PLL 1.280 % FAIL** on a
  finished board too (so not a plan-test artefact: the LMX2572's feed is about 120-160 mm long), +2V5_CML 0.111 % and no
  IPC row (the widening fixed it), the others pass; PDN U407/U901 not failing (pb11's 10 ohm was the planned board);
  Tj and thermal PASS.
- **n9 ended (17:30):** 24 whole at the plan point, +5V in pieces after the rails, the nine 2 in pieces after their
  negotiation (SNS_CML, SZG_SDA): not folded. A g9 that plans all the heater links and c15's walled set together needs
  the rails trialled in the same negotiation (the trial negotiates only its own set; rails are routed after, hard).
- **State at hand-back (18:00):** running z1 (PGID 2905119) and z2 (2905607) on c15h_s13, router 8 in pieces in their
  further repair; y2 (2939345) on y1's board; z3 (2940048) on c15h_s8. Nothing else of mine runs. gen/ = g8b + the silk
  order + the analog-outer and halo code (both off by default); gen/*.py and rc3_slow.json (1de5ec192f5d) are what the
  next rework uses.
- **Safe to delete:** build/rc3/runs/a19_n6b (n6's rows, superseded), a19_n9 (not folded), pb11 (pb12 supersedes; its
  gates are in build/rc3/gates), a18_n5 once g8's provenance is no longer needed (its rows file is the fold's source:
  keep a18_n5_rows.json), c15_s3/c15h_s9 once a closure line closes; build/rc3/finish/dry_x3 (the rehearsal).
- **Next, in order (16:55):**
  1. Judge z1/z2 (closure on c15h_s13) and y1 (x3 rebased onto g8b) by tools/rc3/kicad_pieces.py on each finished board.
     Take the lowest; next step: rework.sh on it with its nets in pieces and the walls its log names (15 or fewer),
     DRONECHIRP_NEGOTIATE=1 DRONECHIRP_HALO=1 (and DRONECHIRP_ANALOG_OUTER=1 if z2 did not cost nets). A net walled by a
     planned row: skip that row (DRONECHIRP_SLOW_SKIP) and name both. Repeat to 0 by both counts, GND included.
  2. On the closed board, DC: +3V3_PLL (1.21 % on the plan) and the +2V5_CML 0.2 mm In2 run (IPC row) as the finished
     board reads them (the full flow widens rails); if over, rip +3V3_PLL alone with its walls, or widen the neck.
  3. tools/rc3/finish.sh on the closed board, then the items the script does not do: power_vias local fixes to 0;
     fast_return outside the EM boxes (TX1's vias by J1: no spot on the plan) and the S6 list with box names (J701/J801
     launches for the ruled vias; shunt_gnd's 18; gnd_pad_via's filter lands; the lane and pick-off vias); clk_clear 0
     FAIL; analog_ref listed or fixed; mask_dams 0 (J1's 0.04 mm margin is in gen/board.py); rules_check rows listed
     (spacing_3w fast/RF pairs, acid_trap, in5_split crossings by net); lane re-tune (pair_skew's lane row, 5 ps) and
     the pairs pair_skew flags; silk (board name largest, "Jason Gallicchio", date, URL; RF jack labels first); the
     sheet hug; the mech cover for the 6 mm longer board; final Tj/thermal/PDN (U407, U501, U901 at 1 kHz); checks.py,
     DRC, JLC; RC3_PLAN 7's table against RC2.1 (checks.py --compare); docs/review/RC3_GATE_MAP.md for item 2 of the
     CostasLink list. Report "ready to install"; do not install.
- **CostasLink item 6 (CPL rotation against JLCPCB's land patterns):** mfg/make_release.py (shared) imports
  footprint_check and jlc_rotation and fits every code on top and bottom (lines 46-48, 132-199): met at release, after
  the install.

### Pod layout agent 18's state (2026-12-09, from 08:58; kept current)

- **Task:** RC3 from agent 17's hand-back (below) to "ready to install": prune, the EP "guess" counts, the plan
  fixes (HEAT_EN, the two rail breaks), a negotiated rip-up, campaign c14, closure to 0 nets in pieces by the router's
  count and by KiCad's DRC, then the finishing steps. Not to install into hardware/.
- **Pruned (09:05):** agent 17's safe-to-delete list (build/rc3/runs/pb1-pb3, rt10, w1, b10, base0, c9_s3, c10_s1,
  c10_s6, a16_r7, a16_r8, a16_r10, a16_Q4, a16_t1, a16_p1, a17_r10, a17_p3, a17_p9e, a17_web0, a17_web1;
  build/rc3/planned/pb1, pb1s, pb2, pb2s, pb3, rt1, rt6, rt10, r10), each looked at first; about 0.7 GB.
  a17_p3's rows kept as build/rc3/a17_p3_rows.json.
- **EP counts (the coordinator's ruling, about 09:13, DECISIONS.md RC3 after U517):** ADCLK944 4 "ds", NB7V52M 4 "ds",
  ADL5904 2 "ds" (tools/rc3/checks.py EP_MIN; gen/routes.EP_NEED ADL5904 4 -> 2). The fill only adds vias, so U106,
  U203 and U303 keep their 5; only U107 gives back the two the fill added (c12_s10 had 2). On the board U103 is the
  ADCLK944, U107 an ADL5904 (DET_CLK's detector, on B), U201/U301 the transmit NB7V52Ms. The numbers: each 0.45/0.25
  via F.Cu to In1 (0.2104 mm) about 32 K/W and 0.093 nH; ADCLK944 0.35 W (2.8 C across 4 vias, 5.6 across 2), NB7V52M
  0.265 W (2.1 / 4.3 C), ADL5904 12 mW. They are 85 C parts in the zone (THERMAL.md 3); sim/thermal.py does not see
  the vias.
- **Tools:** tools/rc3/kicad_pieces.py BOARD [--refill] [--rules DIR]: KiCad's own count of nets in pieces (kicad-cli
  DRC, the run's rules beside it), one line a net. c13_s13: 16 nets, 28 links (agent 17's tally).

- **HEAT_EN's escape (planned, 09:35):** gen/rc3_supply.heater_bus: R553.2 by F.Cu (40.1, 36.5) down x 40.1 to a via at
  (40.1, 37.5) old frame (grown (40.1, 43.5)), B.Cu onto the planned HEAT_EN line at (40.0, 37.05): c12_s10's router
  path. What had walled it: U516.4's fan-out laid a second +5V via at (40.125, 37.638) though the heater bus gives pin 4
  its own via (and tidy removed the fan via as dangling on every finished board). **U516 is in routes.NO_FAN for RC3**
  (the heater bus plans every pin it has; U517.4 is not planned and keeps its fan). Trial a18_t2 (today's gen/): 839
  plan items, **0 refused**; HEAT_EN and THERM_N each whole alone; rails in pieces after the rails none. A broader
  rule (routes.FAN_HAS_VIA: no fan via for a pin whose planned copper already has one within 1 mm) changed some 20
  chips' fan-outs and refused 6-9 rows in a18_t1/a18_n1: in the code, off.
- **Negotiated rip-up (gen/negotiate.py; 09:20-09:50):** PathFinder rounds over a set of nets: their router copper out
  of the hard grid, a step onto another's copper costing (1 + hist) x (1 + pf x occupancy) (gen/router.Grid.route
  `soft`, inert when None), pf 0.5 x 1.6 a round, +0.5 history on each cell still contested; then the overlapping are
  ripped and routed hard; kept only if fewer of the set end in pieces, else every net's copper back exactly.
  DRONECHIRP_TRIAL_NEGOTIATE=1 (a trial's nets), DRONECHIRP_NEGOTIATE=1 (full flow and reworks: after the repair, the
  signal nets in pieces and the signal nets walling them, at most DRONECHIRP_NEG_MOST 24). Off by default.
  - a18_n2 (p3's 16 nets, reverse order, BAND_A_V2's row skipped): ordinary pass 3 walled; negotiation overlapping
    cells 597, 261, 178, 80, 42, 16, 8, 0: **all 16 whole**, round 8, 519 s.
  - a18_n1 (p2's 15 in p2's order): 2 walled -> 14 of 15 whole (SPI_MOSI with SNS_SDA, REF_MON_AC with REF_MON_BIAS
    both whole), round 8, 466 s; HEAT_ARM walled by BAND_A_V2's planned row (outside the set).
- **KiCad's count at the end of every build:** gen/board.py runs tools/rc3/kicad_pieces.py on the finished board
  ("kicad: N nets in pieces" in run.log, route_report.json "kicad"; campaign.sh's summary carries it). A report only.
- **The two rail breaks: found and fixed at the cause (10:25; corrected 11:10), gen/tidy.py.** c13_s13 rebuilt from
  c13's exact gen/ (d61f2132e22f, seed 13) with board snapshots after each repair, the pruning, the widening, the sweep,
  the fill and tidy (build/rc3/gen_a18dbg, run a18_d13; same log as c13_s13's). The repair re-laid +3V3_RF and
  +2V5_CML at 0.8 mm over their own vias and C280's pad (F.Cu (79.1, 82.8)-(78.9, 82.8) by U107.5's via; B.Cu (43.7,
  74.9)-(43.7, 75.0) by C280.1, sheet frame): stubs no longer than they are wide, one end touching nothing, the body the
  only link. tidy's drop_covered_stubs picks stubs by KiCad's TestTrackEndpointDangling (ends only) and assumed "nothing
  comes apart"; it removed them, and the router's count (taken before tidy) still called both rails whole.
  - **Fix (DRONECHIRP_TIDY_GUARD, on by default):** tidy takes each net's count of KiCad pieces holding a pad
    (pad_pieces) after its snap, and after each removal batch (covered stubs, dead stubs and trims, dangling vias) puts
    back every item and trim of a net whose count rose, and protects it. Proof on a18_d13's s6 (the filled board before
    tidy): "merging vias, removing duplicates and covered stubs would split +2V5_CML +3V3_RF: 15 items put back"; KiCad's
    count after it is the router's own 13 signal nets; the old tidy on the same board (s7) had those 13 plus +2V5_CML
    and +3V3_RF. KiCad's DRC (refilled, the run's rules): old 450 violations and 30 unconnected, new 450 (same count by
    type) and 28. On c13_s13's first pass the guard also kept +3V3 whole (a trim had cut a pad off).
  - Also (a safety net; no case on these boards): join_overlaps joins two of a net's KiCad pieces whose copper overlaps
    with a split where two track axes cross, else a join track from one item's anchor to the other's axis, the widest of
    the narrower item's width, 0.3, 0.25, 0.2, 0.15 mm that lies wholly inside both (sampled), never under 0.15 (the
    coordinator: board minimum 0.127, JLC 0.09). Synthetic test: a 0.30 mm join inside a via and a 0.4 mm track, and a
    split at a crossing. KiCad 10 itself joins overlapping copper of one net (both synthetic cases were joined before),
    so it found nothing on a18_d13 or c13_s13's first pass.
  - The EP fill vias were not the cause (C280.1 is 3.2 mm from U201's pad; U107's break was at pin 5's decap via).

- **Plan test pb7 (09:56-10:15; today's plan on g5b's rows):** plan 839 items 0 refused, rails whole, but 26
  rails-stage items refused (S_REF_MON, S_RX_SEL, TX_EN_3V3, S_TRIG ... by ISNS_5V, ISNS_GNSS, +3V3, +2V5_CML: the
  rails took other ways). **Trial a18_r1 (10:16-10:32):** the nine rails-stage nets skipped and re-trialled after the
  rails (r14's recipe, DRONECHIRP_TRIAL_NEGOTIATE=1 as a fallback, not needed): every stage 0 refused, rails whole, all
  nine whole. **Plan g6** = `tools/rc3/fold_stages.py build/rc3/runs/a18_r1/a18_r1_rows.json build/rc3/rc3_slow_g5b.json
  build/rc3/rc3_slow_g6.json "a18_r1 (agent 18, 2026-12-09)" --rails "TX_EN_3V3,S_TRIG,S_REF_MON,S_RX_SEL,VIO,F9PB_3V3,
  SNS_CML,SZG_SCL,SZG_SDA"`: 68 nets, 1628 items, none left to the router; gen/rc3_slow.json = rc3_slow_g6.json
  (f97e94e560f2).
- **Plan test pb8 PASS (10:33-10:49; gen/ f1e43c22cf54, rc3_9m, 9e):** rev B copper 586 segments 0 refused, early 146,
  lanes 10 of 10, local 29, plan 839, rails-stage 614 items, all 0 refused; rails in pieces after the rails none.
  Its gates: tools/rc3/plan_gates.sh pb8 (from 10:49, PGID 2659307; build/rc3/gates/*_pb8*).
- **Campaign c14 (from 10:49):** `tools/rc3/campaign.sh c14 9m 9e "1 ... 14" 24 DRONECHIRP_NEGOTIATE=1` (plan g6,
  the tidy guard on by default, the negotiation after the repair; campaign.sh now passes VAR=VALUE after MAXLOAD to
  every seed, and its summary carries KiCad's count). PGID 2659370 (build/rc3/c14_campaign.pid); each seed's own in
  build/rc3/runs/c14_sN/run.pid. All 14 launched by 11:09. **Three gen/ versions** (I changed tidy.py's join while
  seeds were launching, against my own freeze): s1-s5 gen/ f1e43c22cf54 (the guard, with a 0.15 x 0.01 mm overlap
  join); s6-s8 0749b2ae7578 (the join wholly inside both items, the coordinator's rule); s9-s14 7d8a9b9a7e3b (the same
  code as s6-s8, docstrings only). The join found no case on a18_d13 or c13_s13, so the three should route alike;
  each tree's own gen/ is its recipe.
- **Also running:** a18_w1 (PGID 2632354; c13_s13's 13 signal nets reworked on the 10:00 plan, before g6 and the tidy
  guard, with DRONECHIRP_NEGOTIATE=1: a test of the negotiation in a closure step). a18_d13 done (its snapshots in
  build/rc3/runs/a18_d13/snaps). PGIDs in build/rc3/a18_pgids.txt.

- **Negotiation in a closure step (a18_w1, 11:05-11:26): not converged, undone.** c13_s13 reworked on the 10:00 plan
  (13 signal nets ripped): after three repair passes 9 nets in pieces (7 signal); negotiating 24 (the 7 and the signal
  nets walling them): overlapping cells 2013, 1046, 688, 572, 410, 319, 314, 239, 154, 72, 70, 67 in 12 rounds (about
  100 s a round), and 5 nets stayed in pieces in every round (SNS_SDA, SNS_SCL, F9PB_PPS_IN, FF_NTC_B_N, REFBUF_SEL):
  walled by copper outside the set (the set takes no rail, fast net or pair). 7 -> 7: undone, 1231 s. On the plan the
  walls are the set's own; on a full board they are mostly rails. **Change:** when the rounds end with overlaps, the
  overlapping nets are now ripped one at a time, the most contested first, the rest measured again (a pair loses one
  net, not both); then routed hard as before.
- **Fallback trial a18_n3 (from 11:28, PGID 2681286):** agent 17's fallback with the negotiation: p3's 16 nets (BAND_A_V2's
  row skipped) at the plan point and the nine rails-stage nets after the rails, each set negotiated
  (DRONECHIRP_TRIAL_NEGOTIATE=1), kept and dumped: a plan g7 candidate if c14 does not close.

- **The finish's bar (the coordinator's ruling, 11:45, DECISIONS.md RC3 "The bar RC3's finish must reach"):** by gate.
  Must pass on the closed board: tp_ground (move TP424), power_vias (grow_vias, then local fixes), sma_legs (J402's
  +3V3 In2 out of the legs' circle), fast_return for every fast via outside an EM-verified box (TX1's vias by J1 and
  U104's outputs first). Inside EM-verified boxes (shunt_gnd's chokes and shunts, gnd_pad_via's filter lands,
  fast_return at lane and pick-off vias): the stitch tools add what fits; each item stays listed until S6's EM run on
  the closed board meets the box's spec (a list with box names after closure). edge_stitch: a plan-level trial now
  (the 1.5 mm band kept clear for stitch vias at 4 mm pitch); if it plans with 0 refused and DC passes, fold g7, run
  c15 with negotiation, and close c15's best; c14's closure goes on as the fallback. rules_check: acid_trap removed
  where tidy can; spacing_3w judged on fast and RF nets, each pair listed; in5_split not applicable (the ECP5's stack)
  unless it measures something real on the pod; stitch follows edge_stitch and fast_return. Floor: RC3 beats RC2.1 on
  every gate in RC3_PLAN 7's table; anything still over a limit goes to the coordinator one item at a time.
- **The finish rehearsed on c13_s13's final board (build/rc3/finish_dry):** stitch_rc3.py (all steps, 3 min, 222
  ground vias), grow_vias.py (35 min): checks.py then fails fast_return 42 of 114, power_vias 100 (233 before
  grow_vias; 79 lone vias found no room), gnd_pad_via 8 (LFCG/LFCV lands in the banks), shunt_gnd 10 of 18, edge_stitch
  292 of 742 mm in 19 gaps (east edge x 80 y 57-139 82 mm: rails and sense lines in the band), sma_legs J402, tp_ground
  TP414; every other gate passes (layer_marks, ep_vias with U517's pour, copper_short 0, KiCad unconnected 28 -> 26).
- **Plan g7 helper (from 11:50):** a helper agent works in build/rc3/gen_edge (a copy of gen/) on the edge band, J402's
  legs and TX1's return vias at J1; its runs are named e18_*, its PGIDs in build/rc3/e18_pgids.txt.

- **Finishing tools (new, 12:00):** tools/rc3/move_part.py IN OUT REF --within REF:MM,... [--near X,Y] (a part moved to
  the nearest free spot: pads 0.2 mm from other nets on its face, courtyards and holes clear): on the rehearsal board
  TP424 to (43.60, 34.20) B, tp_ground PASS, copper_short 0 (the pad lands in a B fill island: needs a ground via).
  tools/rc3/gnd_islands.py IN OUT: each GND piece apart from the main one gets a via (inside its copper or fill
  island, else beside a pad with a 0.25/0.15 mm join, else in a pad), refilled after each and undone if any other net
  then has more pieces. On the rehearsal board it joined J802.2 twice; C281.2, C132.1, C440.2, TP424.1 and C540.2
  found no spot within 2.4 mm on any layer (tracks on F/In2/In3/B and holes all round), and they were GND pieces
  already before tidy (a18_d13's s6: 9 GND pieces; final 7). **So GND islands are closure items like the signal
  nets:** a planned ground via at each (in the pad where possible), with the nets in the way ripped in the rework.
- **rules_check in5_split on the pod:** tools/rules_check.py's DroneChirp-TXR config has split_planes {"In3.Cu":
  "In2.Cu"} (agent 11): In2 carries the supply pours beside In3's fast lines, so it measures a real reference split on
  the pod (pb8: 15 crossings on 8 nets); kept, to be listed in the finish.

- **c14 so far (12:25; router counts after the repair -> after the negotiation):** s1 16 -> 15, s2 15 -> 11, s3 14 -> 11,
  s4 14 -> 14, s5 13 -> 11, s6 9 -> 7, s7 16 -> 11, s8 16 -> 10, s12 12 -> 9 (the rest still routing). **The negotiation
  in the full flow takes 2-6 nets off a seed** (DRONECHIRP_NEGOTIATE=1; c13 after the repair 14-17). Best: **c14_s6**,
  router 7, KiCad 9 nets / 14 links (GND 6, +2V5_CML at U410.1, +5V_HEAT by U516's pour, HEAT_ARM, FF_EN_B,
  F9PB_PPS_IN, REF_OUT2N, REF_MON_AC, DET_CLK); the tidy guard fired there too ("would split +2V5_CML +3V3_RF: 15 items
  put back"). gen/board.py's own KiCad count failed in every c14 seed (the system python3 under KiCad's AppImage
  environment: "Failed to import encodings module"); fixed (the AppImage's variables taken out); counted by hand.
  - +2V5_CML at U410.1 (sheet (92.5, 33.6)): two 0.4 mm B.Cu tracks end 0.4 mm apart (copper just touching) where the
    first pass had a via; +5V_HEAT: an F.Cu link ran into U516's VOUT pour without ending in it (KiCad joins a track to
    a fill at its ends), then tidy trimmed it back. **gen/tidy.join_overlaps now also splits such a track at its point
    deepest inside the fill (_join_fills).**
- **GND islands are plan-level:** the same six ground pads are apart from the main GND on every c13 and c14 seed
  (R202.2 with C281.2 under it, C440.2, C540.2, C837.2 with J802.2, J802.2, C132.1), and the plan gives none of them a
  via (pb8: none within 1.2 mm). Spots on pb8 (0.2 mm from every other net on every layer, a 0.25 mm join on the pad's
  layer): **gen/rc3_supply.GND_PAD_VIAS** (R202.2 and C281.2 share one via; C837.2; J802.2). C440.2 (U416-AIN3 on F),
  C540.2 (+3V3_HEAT's In3 trunk) and C132.1 (REFCLK2_P on In3) have no spot within 2.6 mm: sent to the g7 helper.
- **Closure x1 on c14_s6 (from 12:25, PGID 2723545):** `tools/rc3/rework.sh a18_x1 build/rc3/runs/c14_s6/hardware/
  DroneChirp-TXR.kicad_pcb 6 "HEAT_ARM,FF_EN_B,F9PB_PPS_IN,REF_OUT2N,REF_MON_AC,DET_CLK,+5V_HEAT,+2V5_CML" 9e
  DRONECHIRP_NEGOTIATE=1` (gen/ 88433f6d7b0a: before GND_PAD_VIAS). **Plan test pb9 (from 12:28, PGID 2726763):** g6 with
  GND_PAD_VIAS and today's tidy. **Trial a18_n4 (from 12:08):** n3 with Net-(R519-Pad2) (walled in n3 after the rails)
  trialled first at the plan point.

- **Finish checklist from CostasLink-FMC's lessons (the coordinator, 12:40; CLAUDE_PCB.md section 45's end):** each to
  be answered in the finish report (where it is met):
  1. anchor drift: every part's position, side and rotation against placement_rc3_9e.json, the run refused if any moved;
  2. old findings as gates on the routed copper: for RC3_PLAN's 18 items and its section 9 audit rows, the gate (file,
     line) that measures each on the routed board; a named-class spacing check for REFCLK, P2C_CLK and the 3.75 GHz
     legs against noisy nets (heater gate drives, the pMCU's SPI, switching supplies), a tools/rc3 tool on the idea of
     CostasLink-FMC's tools/ref_clear.py (read only: their tree is another session's);
  3. tidy judges copper by its full width: **done 12:45** (gen/tidy._touches takes a radius; the dangling-end, the
     free-end and the trim tests pass the stub's half width less 0.05 mm; on a18_d13's s6 the same 13 nets, 218 removed
     against 222);
  4. ep_vias lists every GND pad under a chip body, not only EP_MIN's parts;
  5. a pass that removes a pour or fill piece cuts the stray piece out, not the whole pour, heavy rails first;
  6. at release: the CPL rotation check against JLCPCB's EasyEDA land patterns, both faces (make_release.py for RC3).
  (Already checked by the coordinator: no chained GetBoundingBox().Inflate(); dc.py judges tracks and vias by IPC-2152.)

- **Plan test pb9 (12:28-12:50; g6 with GND_PAD_VIAS, today's tidy):** every stage 0 refused but one rev B copper item
  (J802.2's via, laid by U810.14/15: J802's legs are all pad 2; J802 taken out of GND_PAD_VIAS after), rails whole.
  **Plan g6a** = gen/ now (g6's rows f97e94e560f2, GND_PAD_VIAS for R202.2/C281.2 and C837.2).
- **c14, KiCad's count by hand (tools/rc3/kicad_pieces.py; router / KiCad nets / KiCad links):** s1 15/17/24, s2 11/13/19,
  s3 11/12/19, s4 14/15/24, s5 11/13/21, **s6 7/9/14**, s7 11/13/22, s8 10/11/16, s12 9/10/16 (c13: KiCad 16-19 nets,
  28-34 links). build/rc3/c14_kicad.txt.
- **Trial a18_n4 (12:08-12:58):** Net-(R519-Pad2) whole first; p3's 16 negotiated 3 -> 0 in pieces (966 s); rails whole
  after the rails; the nine rails-stage nets whole. The set to fold for c15, on top of the helper's g7.

- **c14 done (13:10):** router / KiCad nets / KiCad links: s9 12/13/20, s10 8/9/15, s11 10/12/19, s13 11/13/21, s14
  11/13/18 (the rest above). Best **s6 7/9/14** and **s10 8/9/15**. Both have +5V_HEAT broken at (72.70, 55.00) (by
  U516's VOUT pour) and the same six GND pads: systematic.
- **Closure x2 on c14_s10 (from 13:14, PGID 2778646; gen/ f0228bad03a3 = g6a and today's tidy):** `tools/rc3/rework.sh
  a18_x2 build/rc3/runs/c14_s10/hardware/DroneChirp-TXR.kicad_pcb 10 "ISNS_GNSS,PLL_SYSREFREQ,HEAT_ARM,FF_EN_B,REF_OUT2N,
  REF_MON_AC,DET_CLK,+5V_HEAT" 9e DRONECHIRP_NEGOTIATE=1`.
- **ep_vias' reach (the CostasLink checklist, item 4):** it lists 30 pads (every chip's paddle, HD3SS3212's 1.0 x 3.0,
  TPS7A94's four-part pad, TPS22975's) but not U416/U417's ADS112C04 0.8 x 0.8 mm GND pad 17 ("Thermal power pad.
  Connect to AVSS"): c14_s6 has 1 via in U417's, 0 in U416's. For the finish report (an EP_MIN row after its land
  pattern).

- **tools/rc3/clk_clear.py (new, the CostasLink checklist item 2; written on the idea of their ref_clear.py):** the clock
  nets (REFCLK, P2C_CLK, CLK_Q0/Q2, CLK_S0/S1, the PLL's RFout, the 10 MHz chain, U104's legs) against noisy nets (heater
  gate drives and links, HEATn_SET/_I, HEAT_EN/ARM, +5V_HEAT, +3V3_HTR, SPI_SCK/MOSI, PLL_CSB, SNS_SCL, SZG_SCL), same
  layer and In2 against In3 (no plane between); fails at 0.3 mm or more of clock copper within 0.5 mm edge to edge (my
  limit, for the coordinator's ruling). c14_s6: 8 FAIL: REF_OUT2P on In2 over Net-(R532-Pad2) on In3 4.5 mm (overlapping
  in plan), REF_SQIN_N on In3 under the same 3.0 mm and beside SPI_SCK 2.9 mm (0.45), U102-RFoutBM beside SPI_MOSI on F
  1.9 mm (0.32), REF_OUT2N/P over Net-(Q504-G) 1.8/1.3 mm, U102-RFoutAP beside PLL_CSB 1.4 mm (0.33), P2C_CLK_N beside
  +5V_HEAT on In3 0.9 mm (0.41).

- **Closure on the c14 line (the fallback):** x1 (12:25-13:44) on c14_s6: router 5, **KiCad 5 nets / 11 links** (GND 7,
  HEAT_ARM, F9PB_PPS_IN, REF_MON_AC, DET_CLK; every rail whole; the guard put back +3V3_RF items twice; its negotiation
  over 16 nets 4 -> 4, undone). **x3 (from 13:45, PGID 2798723, gen/ g6a f0228bad03a3):** `tools/rc3/rework.sh a18_x3
  build/rc3/runs/a18_x1/hardware/DroneChirp-TXR.kicad_pcb 6 "HEAT_ARM,BAND_A_V2,REF_MON_AC,REF_MON_BIAS,F9PB_PPS_IN,DET_CLK"
  9e DRONECHIRP_NEGOTIATE=1 DRONECHIRP_SLOW_SKIP=BAND_A_V2` (BAND_A_V2's planned row walls HEAT_ARM at R440.1 in every
  seed; skipped, both routed together). x2 (from 13:14, PGID 2778646) on c14_s10. g6a's gen kept as build/rc3/gen_g6a
  (f0228bad03a3) for further steps on this line (rework.sh takes no GEN: launch with tools/rc3/launch.sh GEN=... as
  rework.sh does, or copy it over gen/ in a scratch tree).
- **Plan g7 merged into gen/ (13:45):** the helper's build/rc3/gen_edge (its section above) as a diff over my later
  edits: edge_plan.py (new), routes.py, routing.py, outline.py copied (gen/ had not changed them since its 11:41 base);
  its rc3_supply.py hunk patched in (GND_ISLAND_VIAS, GND_ISLAND_SEARCH) and my gnd_pad_vias call taken out (the code
  stays, unused); gen/rc3_slow.json = build/rc3/rc3_slow_g7.json (77a9356a8d52); my tidy.py, board.py, negotiate.py
  kept. **gen/*.py 8836c6d16f45.** Running on it: plan test **pb10** (PGID 2799467; to match the helper's e18_p3: every
  stage 0 refused, rails whole) and trial **a18_n5** (PGID 2799946: n4's set on g7: Net-(R519-Pad2) and p3's 16 at the
  plan point, BAND_A_V2's row skipped, negotiated; the nine rails-stage nets after the rails; kept and dumped to
  build/rc3/runs/a18_n5/a18_n5_rows.json).
- **State at hand-back (14:05):** running a18_x2, a18_x3 (c14 line), a18_n5 (g7 line); PGIDs in
  build/rc3/a18_pgids.txt; nothing else of mine. The helper finished; its PGIDs (build/rc3/e18_pgids.txt) all ended.
- **Next, in order:**
  1. **pb10 PASS (13:45-14:05): the merge is good**: rev B 586, early 142, lanes 10 of 10, local 29, plan 839,
     rails-stage 712, every stage 0 refused, rails in pieces none (as the helper's e18_p3). plan_gates.sh on it is optional
     (e18_p3's gates passed on the same plan).
  2. a18_n5: if all 17 are whole at the plan point, no rail is in pieces after the rails and the nine are whole, fold:
     `python3 tools/rc3/fold_stages.py build/rc3/runs/a18_n5/a18_n5_rows.json build/rc3/rc3_slow_g7.json
     build/rc3/rc3_slow_g8.json "a18_n5" --plan "Net-(R519-Pad2),DET_A,PPS_3V3,MON_2V5_CML,Net-(U501B--),BAND_B_V1N,
     F9PB_PPS_IN,MON_5V,REF_MON_AC,SPI_MOSI,INJ1_P,SNS_SCL,SNS_SDA,BAND_A_V2,REF_MON_BIAS,FF_NTC_B_N,HEAT_ARM" --rails
     "TX_EN_3V3,S_TRIG,S_REF_MON,S_RX_SEL,VIO,F9PB_3V3,SNS_CML,SZG_SCL,SZG_SDA"`, install it as gen/rc3_slow.json, plan
     test, tools/rc3/plan_gates.sh (DC with no waiver, Tj, thermal, checks.py edge_stitch/sma_legs). If n5 leaves a rail
     in pieces, trial that rail's link first at the plan point (as Net-(R519-Pad2) in n4).
  3. Campaign c15 on it: `tools/rc3/campaign.sh c15 9m 9e "1 ... 14" 24 DRONECHIRP_NEGOTIATE=1` (gen/ frozen until
     the last seed launches); count each seed with tools/rc3/kicad_pieces.py (the in-build count is fixed from g6a on).
  4. Closure from c15's best (the coordinator: closure takes c15's best; the c14 line, x3 next, is the fallback):
     rework.sh steps of 15 nets or fewer with DRONECHIRP_NEGOTIATE=1; a net walled by a planned row needs that row
     skipped (DRONECHIRP_SLOW_SKIP) and both named (x3's trick); GND islands still open on g7: C440.2, C540.2,
     C132.1, J802.2 (no spot within 2.6 mm on the plan: a row nudged or the part moved). 0 by the router and by
     tools/rc3/kicad_pieces.py, GND included.
  5. The finish (the coordinator's bar, above): TP424 (tools/rc3/move_part.py TP424 --within TP414:9.5,TP413:9.5
     --near 43.5,33.5, then a GND via: tools/rc3/gnd_islands.py), stitch_rc3.py, grow_vias.py then local fixes to
     power_vias 0, fast_return outside the EM boxes (TX1's vias by J1: no spot on the plan, see the helper's notes;
     U104's outputs), the EM-box list for S6 with box names, the two J701/J801 edge gaps (a GND via each at (74.6, 33.8)
     and (5.4, 33.8), inside EM-verified launches: the coordinator's call) and the two SMA-bridge gaps, rules_check
     (acid_trap, spacing_3w on fast/RF nets listed, in5_split kept: it measures the pod's In2 pours under In3's fast
     lines), clk_clear.py (8 FAIL on c14_s6: for the coordinator's ruling on its 0.5 mm limit), the CostasLink
     checklist (1-6 above; item 3 done), ep_vias' ADS112C04 pads (U416/U417), lane re-tune, silk with the release
     date, sheet hug, cover, final Tj/thermal/PDN, checks.py DRONECHIRP_REV=rc3, DRC, JLC, the RC2.1 comparison table.
- **Safe to delete (about 1 GB):** build/rc3/runs/a18_t1, a18_t2, a18_n1, a18_n2, a18_n3, a18_w1, a18_d13 (its snaps
  served), pb7, pb9, build/rc3/finish_dry (the rehearsal), build/rc3/gen_a18dbg; c14_s1-s5, s7-s9, s11, s13, s14
  once x2/x3 are judged (keep s6, s10, s12). Keep: a18_r1 (g6's source), a18_n4 (until n5 folds), a18_n5, pb8, pb10,
  a18_x1, a18_x2, a18_x3, gen_g6a, gen_edge and the helper's e18_t8b and e18_p3.

### Pod layout agent 17's state (2026-12-09, from 03:50; kept current)

- **Task:** RC3 from agent 16's hand-back (below) to "ready to install": the B8666 GND web, plan g5, a plan test and
  its gates, campaign c13, closure to 0 nets in pieces, then the finishing steps. Not to install into hardware/.
- **The B8666 GND web (done, 04:10):** gen/routes.revb_copper, after the GNSS port tie: four 0.15 mm F.Cu GND tracks a
  part in its own frame (from pads 1, 4 and 9: any rotation): y 0 from x -0.25 to 0.35, x -0.225 and x 0.225 from y
  -0.3375 to 0.3375, x 0.675 from y -0.3375 to -0.06. Each checked at 0.15 mm before it is laid (it clears pads 1, 4, 9
  by 0.1975 mm or more). Proof, planned build a17_web0 (rc3_9, 9d, plan g4; build/rc3/runs/a17_web0/drc): 0 refused;
  KiCad DRC with the run's rules after the fill: no clearance, short or mask-bridge item anywhere and no ratsnest
  from any FL?30? land; rules_check (acid_trap, spacing_3w, drill_ar, via_in_pad) has no GND row there. Figure:
  docs/images/rc3/a17_b8666_web.png.
  - What the "GND in pieces" was: the router's own view (it does not count fills). On a16_w1's finished board KiCad's
    DRC already had the FL lands joined (the F.Cu fill reaches them); KiCad's GND unconnected items on w1 are fill
    islands elsewhere: R202.2, C440.2, J802.2 with C837.2, C132.1 (for closure and the stitch step).
- **(Corrected 2026-12-24, RC3.2: this whole item rests on a land drawn wrong. RF360's 0.4625 mm goes to the rows' centres, not to their outer edges; the gap
  to the bars is 0.2 mm, and the pads, mask and paste are RF360's own again. docs/research/REVB_PARTS.md, section 4. The y values 0.3375 below are 0.4625.)**
- **The B8666's mask dams, checked (the coordinator's question; 04:25):** can a solder bridge short ANT, CELL or GNSS
  to a ground bar at assembly?
  - **Measured on the plotted gerbers** (a17_web0, rc3_9's footprint; kicad-cli F.Cu/F.Mask/F.Paste, every flash at
    each B8666's pads read back): mask and paste openings 1:1 with the copper (pad_to_mask_clearance 0,
    solder_mask_min_width 0, no pad margins), so the RF-to-GND dams were **0.1025 mm** at all six parts (pad 1 and pad 9
    to bar 10, pad 4 to bar 5), as were the GND-to-GND dams; nothing else is open under the body.
  - **JLCPCB** (jlcpcb.com/capabilities/pcb-capabilities, fetched 2026-12-09): openings 1:1 since the June 2025 LDI
    upgrade; "Soldermask bridge ... 1oz: Min. pad spacing: 0.10 mm (green ...)", 0.13 for black or white, 0.20 at
    2 oz. The board is green, 1 oz outer (mfg/fab_notes.py). So the dams survived, by 2.5 um: too little against
    mask registration.
  - **The data sheet** (page 4) gives the land pattern only: rows 0.275 tall, bars 0.25, **0.0625 mm** between the RF
    pads and the bars, where no dam can exist; it gives no mask or stencil pattern, and its section 19.2 leaves "careful
    process development" to the user. The part's own terminals are 0.2 x 0.225 mm (rows) and 0.2 mm tall (bars).
  - **Change (frozen set rc3_9m, gen/footprints.b8666):** solder-mask-defined openings with the stencil to match:
    each pad's mask and paste margin -0.0125 mm on the 0.25 mm squares and -0.01 mm on the 0.22 mm bars. Openings
    0.225 x 0.225 and 0.58/0.48 x 0.20 mm (still covering the terminals); copper unchanged, so every planned line and
    the bank's EM-verified copper is unchanged. Re-measured on planned build a17_web1 (rc3_9m): **RF-to-GND dams
    0.125 mm** (and GND-to-GND 0.125) in F.Mask and F.Paste at all six parts; least distance from a B8666 opening to
    another net's F.Cu track 0.1125 mm (JLC: 0.09); KiCad DRC identical to a17_web0's (no clearance, short or
    solder-mask-bridge item). Paste area ratio 0.56 at a 0.10 mm stencil, the same as the Murata 1109's 0.20 x 0.25 mm
    pads already on the board.
  - **Still under a JLC row:** the copper gap itself is 0.1025 mm against JLCPCB's "SMD pad to pad clearance
    (different nets) 0.15mm" (the project's DRU "B8666 pad to pad" rule allows 0.10, since rev B). Widening the copper
    would move the lands the bank's EM model was verified with (row C, S6's box): for the coordinator.
  - **Decided (the coordinator, 04:20, docs/review/DECISIONS.md RC3 section):** keep the copper at 0.1025 mm and the
    solder-mask-defined mask and paste (trimming to 0.15 would make the lands narrower than the 0.2 mm terminals); the
    EM model stays valid. mfg/fab_notes.py (shared) now puts a B8666 sentence in the Assembly remark whenever the
    board's .kicad_dru has the "B8666 pad to pad" rule, gaps and dams measured from the board (my patch,
    build/rc3/shared_fab_notes_b8666.patch; pushed to both repos by the coordinator).
  - rc3_9m is rc3_9 with only that file changed (build/rc3/frozen_hw_rc3_9m/FROZEN_FROM.txt); tools/rc3/rework.sh,
    regional.sh, refill_tree.sh and place_moves.py now default to rc3_9m and placement 9d.
- **THERM_N's pocket:** gen/rc3_supply.heater_bus: +3V3_HEAT's In3 trunk's last leg goes down x 41.6 (old frame (43.1,
  35.9)-(41.6, 37.4)-(41.6, 39.05)-(40.65, 39.05)) instead of diagonally under R553.1; 0.56 mm longer.
- **Plan g5 trial a17_r1 (04:11-04:27):** S_FC_RX and the nine rails-stage nets skipped; at the plan point FC_RX,
  S_FC_RX, FF_EN_A, THERM_N, REF_FILTA, Net-(U501A--), PLL_CSB, PLL_MUXOUT, DET_B, BAND_A_V2; after the rails S_TRIG,
  S_REF_MON, S_RX_SEL, VIO, F9PB_3V3, SNS_CML, TX_EN_3V3, SZG_SCL, SZG_SDA (p1 showed the seven folded alone would refuse
  52 of their rows). Every stage 0 refused; **every trialled net whole but THERM_N** (FC_RX before S_FC_RX: both whole);
  rails in pieces after the rails: none. THERM_N still walled at R553.1: the freed via spot (40.6, 44.1) went to
  C540.2's ground fan-out via, laid before any signal.
- **THERM_N's escape, planned (gen/rc3_supply.heater_bus, 04:30):** R553.1 by F.Cu 0.15 mm to a via at (40.6, 38.05)
  old frame (grown (40.6, 44.05)), laid with the heater bus before the fan-outs. Clearances by hand on r1's board:
  +5V via 0.18 mm, C540.2 (B) 0.165, +3V3_HEAT's In3 leg 0.275, +5V_HEAT 0.475 mm. Trial **a17_r2** (r1's recipe, on
  rc3_9m, from 04:31, PGID 2454660).

- **r2 (04:31-04:45, rc3_9m, 9d, THERM_N's escape):** every plan-point net whole, THERM_N too (75 items); after the
  rails all whole but TX_EN_3V3 (walled at U202.1 by S_RX_SEL's In3 run, trialled before it: r1 had it whole).
- **Placement-level and plan-level checks.py FAILs, found by checks.py on a16_w1 (04:35), fixed before c13 (the
  coordinator agreed, 04:45):**
  - **decoupling** (10 supply pins 3.0 mm or more from their capacitor; pin centre to cap pad): **placement 9e**
    (tools/rc3/moves_9e.json on 9d; tools/rc3/placement_rc3_9e.json; place_moves' hole check 0 failures): C429 back
    beside U413 (12.35, 25.79; the 6 mm grow had left it 7.4 mm away), C442 over U417 on F (49.19, 78.92), C414
    under U405 on B (50.54, 17.05), C149 between U107.5 and .7 (49.44, 70.25 B), C436 over U416 on F (35.46, 71.67),
    C539 on B east of U516.4 (41.50, 41.94; its F spots lie in the +5V entry pour), C532 between U308.5 and U512.8
    (68.36, 108.52 F), C386 0.1 mm toward L391.1 (spare_caps 1.05 -> 0.91 mm). Each spot from a search on r1's
    planned board (courtyards clear on the same face, pads 0.2 mm from other nets' copper and off every via, clear
    of small planned pours). On a --place build of 9e (a17_p9e): decoupling **PASS** (0 over 3.0 mm; worst U412.10
    2.8 mm), DRC no courtyard overlap.
  - **ep_vias** (9 of 30 pads short): gen/routes.ep_more now fills each gated part's exposed pad to its count
    (EP_NEED, checks.py's EP_MIN) from any free spot 0.5 mm from other ground vias, farthest from the pad's vias
    first. U404 (TPS7A94, 0 of 4) had P2C_CLK's rev B escape straight under its pad on B.Cu: gen/revb_plan.gtp_escapes
    (RC3) jogs both legs 0.5 mm west 5.55 mm below J1's pins (past ISNS_PLL's via) and N's via with them; +5V_SZG's
    In2 run under it moved from y 16.0 to 15.9 (gen/rc3_supply.SZG_RAIL), leaving the pad's east half for four vias.
  - **drain_guard** (a16_w1's +5V heater link 0.2 mm beside Q501's drain pour): gen/routes.route_power keeps the
    supply nets (DRAIN_GUARD_NETS) off B.Cu and vias within DRAIN_GUARD 0.5 mm (+0.7 for the track) of every
    rc3_supply.POURS box, in every pass; no supply pad lies inside those boxes.
- **Trials r3, r4 (stopped):** r3's EP fill took ISNS_RF's early In3 run under U406 (4 early rows refused); r4's 0.7 mm
  jog put P2C's N leg 0.05 mm from P's via (refused) and its fill, kept off every slow row, left U404 1 of 4 (S_ALERT_N's
  and S_F9PB_SCL's plan rows run on In3 under its pad) and U406 3 of 4.
- **Now:** the fill is kept off the early and local rows only (a plan or rails row a fill via takes is re-trialled);
  the P2C jog is 0.6 mm with P's via 0.1 mm west; ISNS_RF's early In3 run under U406 moved from x 59.2 to 59.6
  (build/rc3/rc3_slow_g4e.json, installed in gen/ for the trials; g4 kept). **U517 (the coordinator's ruling):** RX1's
  In2 lane runs under its pad, so tools/rc3/checks.py EP_MIN has a TPS22975 row (0 vias in the pad; the data sheet's
  "Tie to GND", land-pattern note 5, about 12 mW) and EP_POUR's condition replaces the count: the pad joined solidly
  (effective zone connection full, the fill touching it) to its face's GND pour, with 2 or more ground vias in that
  fill within 1.5 mm of the pad's edge. On a16_w1: U517 PASS (B.Cu, 2 vias), U516 PASS (F.Cu, 2); on faulted copies
  (scratch: U517's pad set to thermal relief; the vias within 1.6 mm removed) each FAILs with its reason.
- **Trial a17_r7 (from 05:05, PGID 2473430; r5 stopped for the fill fix below; r6 stopped: U516's two fill vias
  closed lane RX0's In2 corridor under it, x 38.15-39.7, so the TPS22975s are left out of the fill, as EP_POUR's):** 9e, rc3_9m, g4e; S_ALERT_N, S_F9PB_SCL, DET_CLK_DECL re-trialled first
  at the plan point (their rows lay under U404's and U103's pads), then r2's plan-point nets, then the nine after the
  rails (TX_EN_3V3 before S_RX_SEL). The fill now tries every free spot as the first and grows each set farthest-
  first, keeping the start that seats the most: a test build (a17_ep1, stopped after the fill) has every gated pad at
  its count (U404 4 of 4, U406 4, U410 5, U103 4, U201 4, U301 4, U107 4, U516 2); U517 is EP_POUR's.

- **r7 (05:05-05:20):** every EP at its count, 10 lanes, early and local rows 0 refused; but 6 plan rows refused by
  9e's moved capacitors' fan-out vias and the new EP vias: R_GA (C429's vias on its In3 run at x 11.8), REFBUF_SEL,
  Net-(U104-OUT1_N) (REFCLK2_P moved round C149), G0_INJP (2), G1_VT (U107's EP via under its In3 run); every
  plan-point trial net whole; after the rails TX_EN_3V3 walled at U202.1 (+3V3_RF's rail now on its cells).
- **Trial a17_r8 (from 05:22, PGID 2480583):** those six and S_ALERT_N, S_F9PB_SCL, DET_CLK_DECL re-trialled first at
  the plan point (G1_VT first, from its exact via), TX_EN_3V3 at the plan point (before the rails take its cells),
  then p1's nets; the other eight after the rails. R_GA and S_ALERT_N on In3 (TRIAL_INNER), off the edges (NOEDGE).
- **r8 (05:22-05:38):** every re-trialled plan net whole but DET_CLK_DECL (walled at U107.4 by G1_VT's new 18-item
  route: its old In3 row lay under U107's fill via); TX_EN_3V3 whole at the plan point; but after the rails the router
  had +3V3_RF, +5V and HEAT2_I in pieces (KiCad's DRC on the filled board finds them joined through their pours:
  the router's own count). G1_VT's and G0_VT's rows are now kept clear by the fill (routes.EP_PROTECT).
- **TX_EN_3V3's escape, planned (gen/rc3_supply.heater_bus's tail, 05:40):** U202.1 by F.Cu north between L286's
  pads to a via at (20.2, 58.9) old frame (grown 64.9), as r8's router laid it; laid with the supply rows (0 refused).
  After the rails (r7) its pocket had lost every via spot to +3V3_RF's In2 run; before them (r8) its 64 items walled
  +3V3_RF, +5V and HEAT2_I. r9 stopped for this.
- **Trial a17_r10 (from 05:40, PGID 2490445):** r8's plan-point list less G1_VT and TX_EN_3V3; after the rails
  +3V3_RF, +5V, HEAT2_I (WHY, if still in pieces), then TX_EN_3V3 from its escape, then the other eight.
- **r10 (05:40-05:56):** every stage 0 refused, 10 lanes, every EP at its count; at the plan point every re-trialled
  net whole (DET_CLK_DECL too, with G1_VT's rows kept); after the rails TX_EN_3V3 (from its escape) and the other eight
  whole; the router's rails in pieces: +3V3_RF only, walled at C442.1 (9e's spot on F over U417: every via spot beside
  it banned by U417's pads on B). Fix: a via in C442.1's pad (gen/rc3_supply.pad_vias), landing between U417's pins
  10 and 11 (both +3V3_RF).
- **Plan g5 folded (05:57):** `tools/rc3/fold_stages.py build/rc3/runs/a17_r10/a17_r10_rows.json
  build/rc3/rc3_slow_g4e.json build/rc3/rc3_slow_g5.json ... --plan "DET_CLK_DECL,G0_INJP,Net-(U104-OUT1_N),REFBUF_SEL,
  R_GA,S_ALERT_N,S_F9PB_SCL,FC_RX,S_FC_RX,FF_EN_A,THERM_N,REF_FILTA,Net-(U501A--),PLL_CSB,PLL_MUXOUT,DET_B,BAND_A_V2"
  --rails "TX_EN_3V3,S_TRIG,S_REF_MON,S_RX_SEL,VIO,F9PB_3V3,SNS_CML,SZG_SCL,SZG_SDA"`: 66 nets, 1614 items (7 early,
  3 local, 47 plan, 9 rails), none left to the router; gen/rc3_slow.json = rc3_slow_g5.json (23e23c360302).
- **Plan test pb5 (05:57-06:13):** rev B copper, early, 10 lanes, local, plan (825 items) all 0 refused; **rails in
  pieces after the rails: none**; but 3 rails-stage rows refused (S_TRIG's via by +3V3, SNS_CML's via by +3V3_RF,
  SZG_SDA by +2V5_CML: the rails take other ways now +3V3_RF is whole), and Net-(U102-OSCinM) FAILED at once: its via
  spot by R108.2 (39.4, 91.2), which pb4's router used, now lies on DET_B's new planned B.Cu diagonal (from r10).
  Planned-board gates on pb5 started anyway (DC etc.; the rails are what they test): PGID 2506512.
- **pb5's planned-board gates (06:14-06:21; build/rc3/gates/*_pb5*):** DC every rail PASS, no waivers (+2V5_CML
  0.114 %, +3V3_PLL 0.850 %, +3V3_RF 0.532 %, +2V8_GNSS 0.149 %, +3V3 1.373 %, +5V 2.093 %); heater Tj PASS (Q504 113.9 /
  141.1 C); thermal PASS (P2f 4.11 of 4.6 ps, Ls 0.0168 of 0.030 dB); checks.py decoupling, spare_caps, drain_guard,
  kelvin, cp_ground, pulldowns, drain_pour, heat33_path PASS; ep_vias: U517's EP_POUR only (1 ground via in its B.Cu
  pour within 1.5 mm, 2 asked: for the stitch step); cavity: pb4's In1-In3 CLK_Q2P patch gone, an In3-In4 mode at 7.54
  GHz by the SQ_N/SQ_P vias flagged (the stitch step); PDN U407 -2.8 dB, U501 -0.6 dB at 100 MHz (as every planned
  board); copper_short 1 (the FL2301 step drcfix removes).
- **r12, r13:** OSCinM routed first walled OSCinP (r12); OSCinP, OSCinM, DET_B in that order all whole and the rails
  whole (r13), but the rails then take other ways and 10 rails-stage rows were refused (TX_EN_3V3, S_REF_MON, VIO,
  SZG_SCL): every change before the rails moves them, so all nine rails-stage nets are re-trialled after the rails in
  the same run.
- **r14 (06:47-07:05):** every stage 0 refused; OSCinP, OSCinM, DET_B whole at the plan point; rails whole; all nine
  after the rails whole. **Plan g5b** = `fold_stages.py build/rc3/runs/a17_r14/a17_r14_rows.json
  build/rc3/rc3_slow_g5.json build/rc3/rc3_slow_g5b.json ... --plan "Net-(U102-OSCinP),Net-(U102-OSCinM),DET_B" --rails
  "TX_EN_3V3,S_TRIG,S_REF_MON,S_RX_SEL,VIO,F9PB_3V3,SNS_CML,SZG_SCL,SZG_SDA"`: 68 nets, 1626 items, none left to the
  router; gen/rc3_slow.json = rc3_slow_g5b.json (b05797558d62). DC on r14's own rails (filled: build/rc3/planned/r14;
  build/pi/dc_pod_rc3_r14.log): every rail PASS, no waivers (+3V3_RF 0.648 %, +3V3_PLL 0.850 %, +5V 2.088 %, +3V3
  1.375 %, +2V5_CML 0.115 %, +2V8_GNSS 0.149 %).
- **Plan test pb6 (from 07:05, PGID 2547130)** on g5b (the formal check of r14's state; if it refuses anything, c13
  stops). **Campaign c13 (from 07:05):** `tools/rc3/campaign.sh c13 9m 9e "1 ... 14" 24` (rc3_9m, placement 9e,
  g5b; campaign.sh's PGID 2547411 in build/rc3/c13_campaign.pid; each seed's own in build/rc3/runs/c13_sN/run.pid).
  gen/ must not change until the last seed has launched (about 07:30): each launch copies gen/.
- **pb6 (07:05-07:22) PASS:** every stage 0 refused (rev B copper 583 segments / 223 vias, early 146, lanes 10 of 10,
  local 29, plan 839, rails-stage 612), rails in pieces after the rails none, no net failing at once. Its gates:
  build/rc3/gates/*_pb6* (DC identical to r14's).
- **Finishing tools ready (not yet run on a closed board):**
  - tools/rc3/grow_vias.py: on a16_w1, power_vias 216 -> 79 failing (trunk vias under size 204 -> 29; lone 142 -> 61),
    copper_short 0, unconnected items 12 before and after; it adds via-in-pad listings (31 -> 41, info) where a second
    via can only land in its own net's pad (those spots are tried last).
  - tools/rc3/stitch_rc3.py new steps: pads (each SMD ground pad within 3.0 mm of a ground via: checks.py
    gnd_pad_via), pour (EP_POUR's 2 vias within 1.5 mm of each TPS22975 pad), tp (each MMCX SMD leg within 1.5 mm). On
    a16_w1: gnd_pad_via 13 -> 8 (the rest are the LFCG/LFCV filters' ground lands in the banks, the EM boxes, and U404's
    pad on the old plan), tp_ground's MMCX row fixed, U517's pour 2 vias.
  - **Placement item left:** tp_ground's TP414 (VIO, B at (48.5, 30.25)) has its nearest ground test pad TP424 12.2 mm
    away (10 mm asked). The plan: move TP424 (a GND pad only) on the closed board to about (43.5, 33.5) on B, within
    10 mm of both TP413 and TP414, with a DRC check; or 9f if the closure needs a new placement anyway.
- **c13 (running):** before the repair 19-23 nets in pieces a seed (c12_s10 21), but after the first repair 15-17 (c12_s10
  8). Left by the first repair in most of 7 seeds: INJ1_P, SPI_MOSI, SNS_SDA, SNS_SCL, REF_MON_AC, MON_5V, HEAT_ARM (7
  each), F9PB_PPS_IN (6), BAND_B_V1N (5), FF_NTC_B_N (4), Net-(U501B--), MON_2V5_CML (3). **Trial a17_p2 (from 07:56,
  PGID 2572548):** those 15 at the plan point in that order, kept and dumped (WHY on), stop after the rails: whole ones
  fold as plan g6; walled ones get their wall found. **p2 (07:56-08:11):** 12 of 15 whole; walled by the router's own
  order: HEAT_ARM at R440.1 (BAND_A_V2's planned row), FF_NTC_B_N at C447.2 (SNS_SDA/SNS_SCL trialled before it),
  REF_MON_BIAS at C154.1/R150.2 (REF_MON_AC trialled before it). c13 after its wider repair: 15-18 nets a seed.
- **p3 (08:12-08:33, stopped, not folded):** HEAT_ARM, FF_NTC_B_N, REF_MON_BIAS, BAND_A_V2, SNS_SDA, SNS_SCL, INJ1_P,
  MON_5V, F9PB_PPS_IN, BAND_B_V1N, U501B--, MON_2V5_CML, PPS_3V3, DET_A whole; SPI_MOSI walled at U102.17 (SNS_SDA's new
  B.Cu run there), REF_MON_AC at R149.1 (REF_MON_BIAS's run: the two wall each other in either order, p2 and p3); and
  16 more planned nets were too many: after the rails Net-(R543-Pad2) (a heater link) in pieces, VIO walled at R151.1
  and F9PB_3V3 at R915.1. **Saturation:** each fold moves the rails and the walls. gen/ stays plan g5b.
- **c13 result (done 08:45; build/rc3/c13.txt; boards kept, as the coordinator asked):** the router's count 14-17 nets
  in pieces a seed (s13, s14 14; s2, s4, s6, s8-s11 15), against c12's 8-12. KiCad's DRC on each final board (scratch
  tally, `kicad-cli pcb drc` unconnected items): c13 28-34 broken links on 16-19 nets a seed; c12_s10 15 links on 9
  nets; a16_w1 12 on 6.
  - **By region** (links a seed, c13 typical / c12_s10): cold end y 0-24 W/C/E 1/2/1 / 1/0/0; GNSS strip y 24-56
    3/2/2 / 3/0/1; flip-flop and sampler row y 56-80 2/5-6/3 / 2/2/0; PLL, clock and bank tops y 80-112 1/5/1 / 0/4/1;
    banks low, pMCU, jacks y 112-162 0/1-4/0 / 0/1/0. Summed over 12 seeds: FF row centre 65, PLL/clock centre 64, GNSS W
    36, low centre 33, FF row E 33, FF row W 27. **So: spread over the board's centre column and the FF row, not one
    knot; the centre column (x 27-53) from y 56 to 112 carries half.**
  - **By layer** (link ends, 12 seeds): B.Cu 391, F.Cu 299, In3 37, In2 10, In1 5 (c12_s10: F 18, B 10, In3 1, In2 1).
    The breaks are at pads on the outer faces (escapes), not inner runs.
  - **By net (seeds of 12):** GND 12, +2V5_CML 12, SPI_MOSI, SNS_SCL, SNS_SDA, HEAT_ARM, FF_EN_B, REF_OUT2N, INJ1_P,
    HEAT_EN, REF_MON_AC 12, +3V3_RF 11, BAND_B_V1N, F9PB_PPS_IN 10, F9PA_SDA_C 8, MON_5V 6, FF_NTC_B_N 5, MON_2V5_CML 4,
    Net-(Q501-G) 4, REF_MON_BIAS, DET_A, Net-(U501B--) 3. **Two rails broken in every seed, at KiCad level (not the
    router's view):** +2V5_CML at C280.1 (B.Cu, (13.1, 59.6), a 0.22 mm stub left unjoined beside U201) and +3V3_RF by
    U107 ((48.1-48.3, 67.8-68.4), In3/B stubs): both beside pads that the EP fill gave new vias (U201 +2, U107 +2), so
    those fill vias (or their effect on the decoupling stubs/drcfix) are the first suspects.
- **Trial p4 (08:42-08:55, each net alone on the plan, TRIAL_RIP, WHY):** FF_EN_B, F9PA_SDA_C, REF_OUT2N, SPI_MOSI,
  INJ1_P, REF_MON_AC, SNS_SCL all **whole alone** (they fail on order: p2/p3 showed SPI_MOSI vs SNS_SDA and REF_MON_AC
  vs REF_MON_BIAS walling each other by order). **HEAT_EN walled at R553.2/R554.1** (F.Cu pocket; walls: GND tracks x6
  (the R553/R554 fan-out), +5V and +5V_HEAT planned copper, U516.4/.5/.9, THERM_N's R553.1): my THERM_N escape
  (rc3_supply, the via 1.1 mm south of R553.1) took the spot HEAT_EN's router via used on pb4 ((40.1, 43.5), grown
  frame). THERM_N was fixed by taking HEAT_EN's way out: plan HEAT_EN's escape beside it too (rc3_supply), or move it.
- **What 9e and g5 added, and why** (required = a checks.py gate or a data sheet; default = my choice or a guess,
  room that can be given back first):
  - 9e C429 to U413 (decoupling 7.4 mm, gate 3.0): required. C414 under U405 on B (4.5): required. C149 to U107.5/.7
    (3.46): required. C436 over U416 on F (3.22): required. C539 on B by U516.4 (3.19): required. C532 3 mm to between
    U308.5 and U512.8 (3.02 by 0.02 mm): required, but no nearer free spot was found; a 0.1 mm nudge would do if room
    is made. C386 0.1 mm (spare_caps 1.05 against 1.0): required. **C442 on F over U417 with a via in its pad** (4.8):
    the rule is required, the F spot is a default (no B spot within 3 mm at 0.2 mm clearance on r1's board; a B spot
    needs SNS_SDA/SNS_SCL's planned rows by U417 moved).
  - EP fill (checks.py ep_vias, gate 21, EP_MIN): U404 +3, U406 +3 (TPS7A94, "ds" 4: required), U410 +1 (INA3221,
    "ds" 5: required); **U201 +2, U301 +1, U107 +2, U103 +1 (NB7V52M, ADL5904, ADCLK944: EP_MIN "guess" 4: defaults)**;
    U516/U517 none (EP_POUR, the coordinator's ruling).
  - For U404's vias (required): P2C_CLK's escape jogged 0.6 mm (gen/revb_plan), +5V_SZG's In2 run to y 15.9
    (rc3_supply.SZG_RAIL). For U406's (required): ISNS_RF's early In3 run x 59.2 -> 59.6 (rc3_slow g4e).
  - Escapes (routing, defaults): THERM_N's at R553 (heater bus; fixed THERM_N, broke HEAT_EN), TX_EN_3V3's at U202.1,
    +3V3_HEAT's In3 leg moved (THERM_N's pocket); EP_PROTECT (G1_VT/G0_VT rows kept clear of the fill).
  - drain_guard keep-out in route_power (checks.py drain_guard, rule 24): required. The B8666 web: required for the
    router's count only (KiCad's DRC had the lands joined by the fill), the coordinator asked for it.
  - Plan rows folded (g5, g5b; defaults: each is a router net frozen): p1's seven (FF_EN_A, REF_FILTA, U501A--,
    PLL_CSB, PLL_MUXOUT, DET_B, BAND_A_V2), FC_RX, S_FC_RX, THERM_N, the re-trialled DET_CLK_DECL, G0_INJP,
    Net-(U104-OUT1_N), REFBUF_SEL, R_GA, S_ALERT_N, S_F9PB_SCL, OSCinP, OSCinM, and the nine rails-stage rows again.
- **Best c13 seed:** build/rc3/runs/c13_s13/hardware/DroneChirp-TXR.kicad_pcb (14 router nets; 28 DRC links on 16
  nets) and c13_s14 (14; 28 on 16). **A w-rework on it first? Not before the plan fixes:** HEAT_EN is walled by the plan
  (THERM_N's escape), +2V5_CML and +3V3_RF break at the same spot in all 14 seeds (plan-level), and the other twelve
  fail by order in all seeds, which a 15-net rework of one seed (agent 16's w1: 8 -> 6) is unlikely to clear. Worth it
  only as a cheap probe in parallel with the plan fixes.
- **Next, in order (for the next agent):**
  1. HEAT_EN's escape planned beside THERM_N's (rc3_supply.heater_bus), checked by a trial with both alone.
  2. The +2V5_CML break at C280.1 and the +3V3_RF break by U107: look at a c13 board there, against the EP fill vias
     of U201 and U107 (both "guess" counts: the coordinator may give them back, or the fill must keep off decap_plan's
     stubs).
  3. Give back room where defaults allow (the coordinator's choice): the "guess" EP counts, C442's F spot.
  4. Then a plan trial of the order-failing nets (p2/p3/p4 rows are in build/rc3/runs/a17_p2|p3 dumps: p2's and p3's
     orders each leave 2-3 walled; REF_MON_AC/REF_MON_BIAS need a joint plan or a geometric look), fold, plan test
     with every rails-stage net re-trialled after the rails in the same run (the rails move with every fold), DC, c14.
- **Safe to delete** (all superseded; about 0.7 GB): build/rc3/runs/pb1, pb2, pb3, rt10, w1, b10, base0, c9_s3,
  c10_s1, c10_s6, a16_r7, a16_r8, a16_r10, a16_Q4, a16_t1, a16_p1 (its rows are folded into g4/g5), a17_r10 (folded into
  g5), a17_p3 (not folded; its rows are in a17_p3_rows.json, copy that first if wanted), a17_p9e, a17_web0 and a17_web1
  (the web and mask proofs are recorded above); build/rc3/planned/pb1, pb1s, pb2, pb2s, pb3, rt1, rt6, rt10, r10.
  Keep: e1, c7_s3, c9_s4, c12_s10, a16_w1, every c13_sN (the coordinator), a17_r14 (g5b's source), a17_p2 and a17_p4
  (their logs), pb5, pb6, planned/pb4-pb6 and r14.
- **State at hand-back (08:57): nothing of mine running.** gen/ = plan g5b (gen/rc3_slow.json b05797558d62), placement
  9e, netlist set rc3_9m; tools/rc3/rework.sh, regional.sh and refill_tree.sh
  default to rc3_9m and placement 9e.
- **tools/rc3/checks.py fix:** rail_amps took RC3's per-group heater currents (a dict in sim/pi/cases_pod.py under
  DRONECHIRP_REV=rc3) as one number and power_vias crashed; it now takes the largest group's (0.75 A). (Runs without
  DRONECHIRP_REV use RC2.1's cases: the gates should run checks.py with DRONECHIRP_REV=rc3.)
- **tools/rc3/grow_vias.py (new, for the finish):** checks.py power_vias' trunk vias grown to 0.60/0.30 and lone ones
  given a second via beside them, each change kept only if KiCad's DRC (the board's rules) names none of its items.

### Pod layout agent 16's state (2026-12-08, from 20:50; kept current, last 04:05)

- **Task:** RC3 to "ready to install": J1's single-ended S pins re-assigned (the coordinator's decision; Prompt 75, the
  owner: every pin whose role the SYZYGY standard does not fix may move), J1's escapes planned as one stage, the zone
  four planned before the rows that wall them, a plan test and gates, a 12-16 seed campaign, closure to 0 nets in
  pieces, then the finishing steps. Not to install into hardware/ (the coordinator tags RC2.1 first).
- **c10 (plan g2) finished:** 13-18 nets in pieces (s1, s6 13). Best board still c9_s4 (plan g1, 9 signal nets).
- **Which J1 pins may move.** The SYZYGY TXR-2 standard fixes power, ground, VIO, R_GA, SCL/SDA, the TX/RX pairs,
  REFCLK, P2C_CLK and C2P_CLK; S0-S17 are general single-ended I/O, but its I/O population rule (spec 2: "lower
  ordinal pin numbers must be connected before higher ordinal pin numbers") keeps S17 (J1.32) the one left
  unconnected. So the 17 nets on S0-S16 are permuted among themselves.
- **Brain-1 Port B (checked):** S0-S17 all bank 34 at VIO2 (datasheets/opalkelly/SYZYGY-Brain-1_pins.csv); in
  xc7z012s_clg485 (Vivado 2024.1's package file) only S11 (L4, IO_L12N_T1_MRCC) and S13 (L5, IO_L12P_T1_MRCC) are
  clock-capable, S13 the P side (the one a single-ended clock may use); S7 (N5) is a VREF pin, a plain I/O at
  LVCMOS33. The gateware's uses: S13's PPS feeds an ISERDES clocked by a BUFIO/BUFR from the P2C_CLK MMCM (any bank 34
  pin serves: one clock region); S4's REF_MON clocks a BUFG through the fabric (CLOCK_DEDICATED_ROUTE FALSE: S13 would
  give it a dedicated route); the round-seven lines (S6-S10, S12, S14-S16) are not in the gateware yet. So every S
  pin serves every S net; only REF_MON would gain from S13.
- **Tools:** tools/rc3/j1_permute.py (a TRIAL netlist set with J1's S pins re-assigned; `--check` compares a drawn
  netlist with the map), tools/rc3/j1_trial.sh (one candidate on the J1 plan), tools/rc3/j1_P1..P3.json (candidates),
  placement 9c (tools/rc3/moves_9c.json: U401 with R405/C402/C403 to the band west on F, R441 by D404, U902 with
  R904-R906/C904 to the band's east end on B as U907's group turned 180, R911/R917 to U903/U906),
  gen/routes.DRONECHIRP_J1_DOG_PINS (a dogbone per named pin, depths alternating by pin pair), build/rc3/gen_a16 (gen/
  with TX1's In3 "close" box under J1's lower row, from agent 15's gen_b9j).
- **The pinout chosen (22:00): netlist rc3_9** (build/rc3/frozen_hw_rc3_9; 0 ERC; netlist_same against rc3_8: the 16
  J1 node moves and nothing else; tools/rc3/j1_Q4.json is the map, `j1_permute.py --check` OK):

  | J1 pin | S | ball | RC3 (rc3_9) | RC2.1 |   | J1 pin | S | ball | RC3 (rc3_9) | RC2.1 |
  |---|---|---|---|---|---|---|---|---|---|---|
  | 14 | S0 | P1 | S_FC_TX | S_TX_EN | | 17 | S2 | N1 | S_ALERT_N | S_RX_SEL |
  | 16 | S1 | M3 | S_FC_RTS | S_ALERT_N | | 19 | S4 | P2 | S_TX_EN | S_REF_MON |
  | 18 | S3 | N3 | S_FC_CTS | S_GNSS_EN | | 21 | S6 | P3 | S_PPS | S_F9PB_SDA |
  | 20 | S5 | R4 | S_FC_RX | S_TRIG | | 23 | S8 | N4 | S_REF_MON | S_FC_TX |
  | 22 | S7 | N5 | S_GNSS_EN | S_F9PA_SDA | | 25 | S10 | R5 | S_PPS_F9PB | S_FC_RTS |
  | 24 | S9 | N6 | S_RX_SEL | S_FC_RX | | 27 | S12 | M4 | S_TRIG | S_FC_CTS |
  | 26 | S11 | L4 | S_PPS_F9P | S_PPS_F9P | | 29 | S14 | P5 | S_F9PB_SCL | S_F9PA_SCL |
  | 28 | S13 | L5 | S_F9PA_SDA | S_PPS | | 31 | S16 | P6 | S_F9PB_SDA | S_PPS_F9PB |
  | 30 | S15 | R7 | S_F9PA_SCL | S_F9PB_SCL | | 32 | S17 | P7 | (free) | (free) |

  - How: nine maps routed as trials on the J1 plan (a16_t0-t3, v1-v7, Q1-Q4; build/rc3/runs/a16_*). On the plan alone
    today's pinout already gets 16 of 17 S nets whole (S_ALERT_N not); P1 (the FC four on the upper row's west pins,
    the F9PB bus down the B.Cu channel between REFCLK's column and P2C_CLK at pins 29/31, the F9PA bus and PPS_F9P
    along the north edge from 26-30) gets 17 of 17 and a clean fan (docs/images/rc3/a16_t1_corner.png). Q4 keeps
    P1's board directions and puts ALERT_N, TX_EN, PPS and TRIG on the lower row, so the schematic draws without
    crossings round J1 (only one, at U905's two gates).
  - The schematic (gen/sch_control.py, U.RC3 >= 9: connector9, p2c_bias9, smartvio9, tx_en9, telem9, pps9, trig9; the
    S numbers in the notes of every sheet through sch_control.sname): J1 drawn mirrored, the upper row's even pins on
    the left toward the TELEM port, the lower row's odd pins on the right toward ALERT_N's pull-up, the TX_EN and PPS
    translators, TRIG OUT and P2C_CLK's bias. RC2.1's sheets regenerate byte-identical (checked in a scratch copy).
    Figure: docs/images/rc3/a16_rc3_9_control_j1.png.
  - Placement 9c (tools/rc3/moves_9c.json): U401 with R405/C402/C403 into the band over the centre bridge's mouth on F
    (x 35.7-43, y 19.5-23.5, east of the P2C bias node's planned F.Cu diagonal), R441 by D404, R911/R917 to U903/U906
    on B. U902/R906 stay (moved, they met F9PA_SCL_C's, ISNS_PLL's or +3V3's planned rows wherever they went).
  - The gateware, docs and audits (the helper, done 22:20): gateware/constraints/dctx_pins.xdc (s_tx_en P2, s_alert_n
    N1, s_rx_sel N6, s_gnss_en N5, s_ref_mon N4, s_trig M4, s_pps P3; s_pps_f9p L4 as before), RTL comments, sw/dctx.py
    labels and tests (46/46, tb 4/4, podi2c 4/4), gateware/README.md; **the bitstream rebuilt** (Vivado 2024.1, niced,
    8 threads: WNS +0.314 ns, WHS +0.025 ns; PPS ISERDES at P3's ILOGIC_X1Y64, BUFIO/BUFR at X1Y5 as before; REF_MON's
    BUFG through the fabric; reports gateware/build/dctx_3g75_rc3_9/; this bitstream is RC3's). docs/INTERFACES.md's
    port table is RC3's with RC2.1's net in a last column; FRONTEND.md, GATEWARE.md, BRINGUP.md, DETAILS.md, PLAN.md
    and the firmware's comments follow. net_check (RC2.1 69/69, rc3_9 134/134; J1 ends looked up by net name),
    pin_audit (both PASS), doc_check (0 stale; DOC_CHECK_NETLIST picks RC3's column, HARDWARE_BOARD = "RC2.1" in
    tools/doc_check_config.py flips at install; it also checks the XDC's balls now), parity_check PASS, firmware tests
    21152/0. docs/TELEMETRY.md, docs/research/MODULES_COMPARED.md and STORAGE_AND_F9P_LINK.md (shared with
    DroneChirp-ECP5) took the same edit through the coordinator's parity push (build/rc3/shared_docs_rc3_pins.patch,
    applied 23:45; parity PASSES in both repos).
- **The zone four:** routing them before the lanes (a16_z1) cost two lanes (CLK_Q2, LOOP1); a via at each walled pad
  laid before the lanes (r1, first try) cost the same two. Now gen/routes.ZONE_VIAS (RC3 default; rings of candidate
  spots 0.75-2.1 mm round U202.1, C722.1, U810.4/5 and C826.1, laid just after the lanes): C722.1 and C826.1 take one,
  and with G0_INJP's and U104-OUT1_N's rows routed again after them G0_VT and INJ1_N come out whole; TX_EN_3V3 is whole
  without one (U401 moved). **G1_VT at U810.4/5 is still open:** the two pins sit between the D pair's and the CK
  pair's planned F.Cu legs, over U107 and C146 on B, and CLK_Q2's In2 lane climbs the only channel (x 44.6-46.3,
  between G1_D's In2 run and U810's paddle vias) right under them. A via in U810.5's pad (r4), or a "close" box keeping
  CLK_Q2 out of that corner (r6; and with its corridor widened south, a lanes-only debug run), each leave CLK_Q2 with no
  centreline at all (its corridor is cut in two there; the search stamp shows it never leaves F.Cu at the U301 end) and
  LOOP1 refused with it; routing G1_VT before the lanes (z1) does the same. With CLK_Q2 absent the zone pass finds
  spots at U810.4/5 at once. Left for now; the ways out are a second channel for CLK_Q2 (G1_D's In2 feed moved to
  In3, or the lane crossing north of it) or C146 and DET_CLK_IN's B.Cu route moved 0.3 mm for a via at (44.98, 65.75).
- **Trials on rc3_9 (21:55-22:40):** r2: every J1 S net, F9P_PPS_IN (at the local stage), U104-OUT1_N, G0_INJP, G0_VT,
  INJ1_N whole at the plan point (S_ALERT_N with the trial's search cap raised: DRONECHIRP_TRIAL_POP / _POP_CAP 4e6),
  no row refused; after the rails S_TRIG, S_REF_MON, S_RX_SEL, VIO, F9PB_3V3, SNS_CML, TX_EN_3V3, SZG_SCL, SZG_SDA
  all whole. But +3V3 in pieces after the rails: C410.1 (the +3V3 entry's 100 nF, over J1's spine) shut in by the upper
  row's south-going lines on F. C410 moved east of C409 (48.5, 9.4): r3, every net whole but G1_VT and VIO (VIO shut in
  at R911.1 over J1's spine). R911 moved to B at (51.0, 20.9), on S_F9PA_SCL's way down beside VIO's B run: r7 (the
  plan g3 candidate, gen/'s lanes).
- **G1_VT solved (r8, 23:20):** the one spot geometry allows, 0.51 mm west of U810.4's centre (half on the pad's outer
  end), is banned by the router's grid but passes the exact clearance test; gen/routes.plan_and_route lays it after the
  zone pass with _lay_cu (RC3, when U810.4 is where 9c has it). With G1_INJN's and DET_CLK_DECL's rows routed again
  after it, G1_VT is whole (4 items on B).
- **Plan g3, installed in gen/ (23:25):** trial a16_r8 folded over g2 by tools/rc3/fold_stages.py (new --append: a net
  whose rows stayed and that the trial completed): F9P_PPS_IN at the local stage; U104-OUT1_N, G0_INJP, the 14 J1 nets,
  G1_INJN, DET_CLK_DECL, INJ1_N, then G0_VT and G1_VT completed, at the plan point; S_TRIG, S_REF_MON, S_RX_SEL, VIO,
  F9PB_3V3, SNS_CML, TX_EN_3V3, SZG_SCL, SZG_SDA after the rails. r8: every stage 0 refused, every lane laid, every
  trialled net whole, after the rails only +5V in pieces. gen/rc3_slow.json = build/rc3/rc3_slow_g3.json (b004e25f2ee2);
  g2's saved as build/rc3/rc3_slow_g2.json, its lanes as rc3_lanes_g2.json; r7's fold (G1_VT not whole) as
  rc3_slow_g3a.json. RC3 defaults now in gen/: J1_DOG_RC3, ZONE_VIAS (+ G1_VT's exact via), SZG_UNDER_J1, TX1's
  In3 close box. tools/rc3/rework.sh, regional.sh, refill_tree.sh default to netlist rc3_9 (RC3_NL) and placement 9c.
- **Plan test pb3 PASS (23:40):** rev B copper 0 refused, early rows 0, lanes 10 of 10, local rows 0, plan rows 600
  items 0 refused, rails-stage rows 589 items 0 refused; after the rails only +5V (the heater links) in pieces. (The
  "ROW VIA REFUSED: R540.2" line is row_pad_vias' own, as on pb2: R540.2 has its via in the pad, rc3_supply.)
- **pb3's planned-board gates (00:00) and c11 stopped:** heater Tj PASS; thermal PASS (P2f 4.19 of 4.6 ps, Ls 0.0168 of
  0.030 dB); kelvin, cp_ground, pulldowns PASS; dc PASS on every rail but **+3V3_PLL 1.097 % (FAIL, limit 1 %; pb2
  0.921 %)**, +5V 2.051 % (pb2 2.625 %); cavity: the known In1-In3 1 mm2 patch by CLK_Q2P (10.79 GHz) flagged, nothing
  else; copper_short: pb2's FL2301 pair and **a new hole_clearance: C410's ground pad 0.4 mm from J1's east peg hole
  (49.29, 9.09)** (9c's move; tools/rc3/place_moves.py checks no holes); the other checks.py FAILs are pb2's (a planned
  board: stitching, layer marks, decoupling ...). +3V3_PLL's cause: F9P_PPS_IN's local row (B.Cu diagonal (53, 8)-(58,
  13), then y 13 to J901) and S_F9PA_SDA's In3 hop at x 55.6 (y 9.2-11.3) shut R494's east exit on B and In2, and the
  rail router's 0.8 mm search found only the long way: north, along the top, down the west edge (about 175 mm).
  Campaign c11 stopped by its PGIDs (8 seeds started), trees removed.
- **Fix, trial a16_r9 (00:05):** placement 9d (tools/rc3/moves_9d.json: C410 to R911's old spot (48.3, 7.6), turned
  180); +3V3_PLL trialled at the local point (DRONECHIRP_TRIAL_LOCAL=+3V3_PLL,F9P_PPS_IN; routes.trial now takes a
  precision rail at heat_and_rails' widths and costs), so the lanes, fan-outs and early rows are there but not the rows
  that shut it in; then F9P_PPS_IN again at the local point, S_F9PA_SDA and S_ALERT_N (pb2's trunk crossed it) at the
  plan point, and the nine rails-stage nets after the rails. To fold as plan g4 (+3V3_PLL a planned row, stage local).
- **r9 (00:40), not kept:** +3V3_PLL whole at the local point at 0.8 mm (118 mm, 96 of them on B.Cu: R494 east on F
  along y 12.3 under ISNS_PLL's arc, B to U410, then south on B by x 60 to the PLL) and F9P_PPS_IN whole round it; but
  routed before the chips' local nets, the long rail moved them, and 19 plan rows were refused: F9PA_3V3, REFBUF_SEL
  and +5V_HEAT on the rail's way south, U102-CPout, C401-Pad1 and DET_CLK_DECL on moved GND / +3V3_RF copper.
- **g3p and trial a16_r10 (00:45):** only r9's first stretch is planned: the link R494.2 -> U410.11's planned via, 8
  rows (F y 12.3, x 54.7-62.1; via; B to (68.7, 17.0)), +3V3_PLL in gen/rc3_slow.json at stage local, first
  (build/rc3/rc3_slow_g3p.json; g3 kept as rc3_slow_g3.json). Checked first by KiCad's DRC with the project's rules
  on pb3's rails board with pb3's own +3V3_PLL routing swapped for the link: its only conflicts are F9P_PPS_IN,
  S_ALERT_N and S_TRIG, all re-trialled (no local net, early row, lane or other plan row is touched). The rest of the
  rail is the rail router's, after the plan rows. r10: F9P_PPS_IN again at the local point, S_F9PA_SDA and S_ALERT_N at
  the plan point, the nine rails-stage nets after the rails; placement 9d.
- **r10 (00:35) and plan g4:** every stage 0 refused (rev B copper, early, 10 lanes, local 20 items, plan 558), every
  trialled net whole (F9P_PPS_IN at the local point; S_F9PA_SDA, S_ALERT_N at the plan point; the nine after the
  rails), 76 local nets as on pb3, after the rails only +5V in pieces. The rail router now takes +3V3_PLL from the link
  down the east side as on pb2 (0.8 mm: F 55 mm, In2 41 mm, B 30 mm, 27 vias; pb2 F 51, In2 38, B 29; pb3 F 98 + 69 at
  0.4, In2 36, B 48 + 21 at 0.4, 38 vias). Folded by tools/rc3/fold_stages.py over g3p:
  gen/rc3_slow.json = build/rc3/rc3_slow_g4.json (93ac07b88a1c; 57 nets, 1382 items: 7 early, 3 local, 38 plan, 9
  rails).
- **Plan test pb4 PASS (00:50; netlist rc3_9, placement 9d, gen/ = plan g4, no switches):** rev B copper 0 refused, early
  0, lanes 10 of 10, zone vias 2 and G1_VT's laid, local 29 items 0 refused, 76 local nets, plan 610 items 0 refused,
  rails-stage 597 items 0 refused; after the rails only +5V (the heater links) in pieces. **Its gates**
  (build/rc3/gates/planned_pb4.txt, tj_pb4.txt, therm_pb4.txt; build/pi/*_pod_rc3_pb4.log): dc every rail PASS, no
  waivers (+2V5_CML 0.124 %, **+3V3_PLL 0.838 %** (pb3 1.097, pb2 0.921), +3V3_RF 0.645 %, +2V8_GNSS 0.149 %, +3V3
  1.561 %, **+5V 2.066 %** of 3 %); heater Tj PASS; thermal PASS (P2f 4.11 of 4.6 ps, Ls 0.0168 of 0.030 dB); kelvin,
  cp_ground, pulldowns, drain_guard, heat33_path, drain_pour PASS; cavity: In1-In2's SQ mode no longer flagged, only
  the known In1-In3 1 mm2 patch by CLK_Q2P (10.79 GHz; for the stitch step); copper_short 2, the FL2301 step pb2 had
  (gen/drcfix.py removes it in the full flow, after the rails); C410's hole_clearance gone. PDN: U407 -0.4 dB at 1.4 kHz
  and U501 -1.8 dB at 10 MHz over (planned boards have always missed these: the rails are not finished; pb2 -4.6 / -3.8
  dB): to check on the closed board. The rest of checks.py's and JLC's FAILs are a planned board's (stitching, layer
  marks, decoupling distances, spacing_3w ...), as on pb2.
- **Campaign c12 done (02:45):** `tools/rc3/campaign.sh c12 9 9d "1 ... 14" 22` (netlist rc3_9, placement 9d, plan g4;
  build/rc3/c12.txt; per seed build/rc3/runs/c12_sN). Nets in pieces: s10 **8**; s7, s8, s12, s13, s14 9; s1, s3, s4,
  s6, s9 10; s2, s5, s11 12 (c10: 12-16, c9: 9-14). **No J1 S net is in pieces in any seed** (c9/c10 lost S_ALERT_N,
  S_FC_CTS, S_FC_TX, S_PPS_F9PB, TX_EN_3V3, G0_VT and G1_VT in most). In every seed: FC_RX (from R449.2), FF_EN_A (from
  U202.2), THERM_N (from R553.1), GND (the B8666 filters' ground pads FL2301-FL3303 .2, "walled in (2 steps)"; c9/c10
  the same); REF_FILTA in 13 (R104.2, U101.1); Net-(U501A--) 9; DET_B 8; BAND_A_V2, PLL_MUXOUT, PLL_CSB 6; SNS_SCL,
  SNS_SDA 5. s10: FC_RX, FF_EN_A, PLL_CSB, PLL_MUXOUT, REF_FILTA, THERM_N, GND, Net-(U501A--); its repair passes undid
  every try on REF_FILTA, PLL_MUXOUT, PLL_CSB and U501A--. s10 also: lane match 6.9 ps (limit 5; the re-tune step),
  RX0's paths not measured. Trees but s10 trimmed (run logs and boards kept).
- **Plan trial a16_p1 (03:20; plan g4, placement 9d; each net alone at the plan point in this order, WHY on, kept;
  rows in build/rc3/runs/a16_p1/a16_p1_rows.json):**
  - **Whole on the plan alone, so the router's order:** FF_EN_A (19 items), REF_FILTA (21), Net-(U501A--) (14),
    PLL_CSB (24), PLL_MUXOUT (19), DET_B (20), BAND_A_V2 (21). Next: fold them as plan rows, plan g5:
    `fold_stages.py build/rc3/runs/a16_p1/a16_p1_rows.json build/rc3/rc3_slow_g4.json build/rc3/rc3_slow_g5.json "..."
    --plan "FF_EN_A,REF_FILTA,Net-(U501A--),PLL_CSB,PLL_MUXOUT,DET_B,BAND_A_V2"`. Then a plan test and its gates (rails
    whole, DC), and campaign c13.
  - **FC_RX, walled by the plan, and by my J1 rows.** It is walled at R449.2 (U905's FC_RX side). The pocket is B.Cu
    (12.7, 19.5)-(14.3, 20.9), with no via spot free on every layer. The walls are:
    - S_FC_RX's planned B.Cu track, 3 times (netlist rc3_9's J1 row, from r8);
    - a VIO planned via;
    - R449.1 and FC_RX_OUT's track.
    Fix: trial FC_RX first at the plan point, with S_FC_RX (and VIO, if it is in the way) SKIPped and trialled after
    it. Then fold.
  - **THERM_N, walled by the heater bus's planned copper** (c10 lost it too). It is walled at R553.1. The pocket is
    F.Cu (39.8, 41.1)-(41.7, 44.7), with no via spot free. The walls are:
    - +5V's planned tracks (4) and vias (2), +5V_HEAT's track;
    - U516.9 and R554.2 (GND), a +3V3_HEAT via;
    - R554.1 and R553.2 (HEAT_EN).
    The only bans on its cells are +3V3_HEAT's In3 track (29 cells) and HEAT_EN's B.Cu track (2). Fix: in
    gen/rc3_supply's heater bus, either leave R553.1 a via spot (move +3V3_HEAT's In3 run off it), or move R553 a
    little (place_moves.py now checks holes). Then trial THERM_N on the plan.
- **The B8666 GND fault, diagnosed (every c9/c10/c12 seed; s10's GND "from FL2301.2 ... FL3303.2: walled in (2
  steps)"):**
  - The part (gen/footprints.b8666, RF360_SMD1713-10P_1.7x1.3mm; FL2301-FL2303, FL3301-FL3303) has seven separate
    ground lands, all numbered 2:
    - two middle bars: pad 10 at (-0.5, 0), 0.6 x 0.22; pad 5 at (0.55, 0), 0.5 x 0.22;
    - five 0.25 mm squares: (-0.225, +-0.3375), (0.225, +-0.3375), (0.675, -0.3375).
    They sit 0.10 mm from each other and from ANT 1 (-0.675, 0.3375), GNSS 4 (0.675, 0.3375) and CELL 9 (-0.675,
    -0.3375). Those are footprint coordinates, top view, y down.
  - KiCad joins pads that share a number only by copper. The generator ties one bar to the ground vias (the fan-out
    step gen/drcfix trims) and leaves the other six lands to the router. The router's 0.15 mm clearance grid cannot
    enter a 0.10 mm gap, and the F.Cu fill cannot either (the zone's clearance to pads 1, 4 and 9), so the lands stay
    islands.
  - Fix: a planned GND web inside each B8666, six 0.15 mm F.Cu tracks under the mask. In footprint coordinates:
    - the middle line y 0 from x -0.25 to 0.35 (inside both bars);
    - x -0.225 and x 0.225, each from y -0.3375 to 0.3375 (four lands onto the middle line; +-0.4625 since RC3.2);
    - x 0.675 from y -0.3375 to -0.06 (into bar 5).
    Each track clears pads 1, 4 and 9 by 0.20-0.25 mm (checked by hand against 0.15), and every other land it touches
    is GND.
  - Lay the web with the B8666 GNSS-port rows in gen/routes.py (the loop over pads.fp ==
    "RF360_SMD1713-10P_1.7x1.3mm", about line 2289), transformed by the part's position and rotation. The tracks
    could go in the footprint itself, but the lands should keep their own paste and mask openings, so tracks are
    better. Then check GND's pieces on a plan test.
- **Closure step a16_w1 (done 04:00; kept: build/rc3/runs/a16_w1/hardware/DroneChirp-TXR.kicad_pcb):**
  - The command: `tools/rc3/rework.sh a16_w1 build/rc3/runs/c12_s10/hardware/DroneChirp-TXR.kicad_pcb 1
    "FC_RX,FF_EN_A,PLL_CSB,PLL_MUXOUT,REF_FILTA,THERM_N,Net-(U501A--)" 9d`, on gen/ plan g4.
  - Nets in pieces went from 8 to **6**: FF_EN_A, PLL_CSB, PLL_MUXOUT, REF_FILTA, GND (the B8666 lands, every FL) and
    Net-(U501A--).
  - FC_RX and THERM_N joined in the repair pass:
    - FC_RX by ripping S_FC_RX and FC_RX_OUT;
    - THERM_N by ripping HEAT_EN and +5V_HEAT.
  - The refill's lane tune took the lane match from 7.0 ps to 0.6 ps (PASS, limit 5).
  - pair_skew still lists 8 paths over the limit or not followed:
    - the sampler clock of lane 1;
    - P2C_CLK;
    - GTP RX0;
    - lane 1's loop line;
    - the loopbacks through U712/U711 and U812/U811.
    These are for the re-tune step; some may come from GND being in pieces.
  - The five signal nets left are the ones p1 routes whole on the plan alone: fold them (g5) rather than rework them
    again.
  - Not run on w1: its gates (checks.py, DRC, dc/pdn/cavity, Tj).
- **State at hand-back (04:05), nothing running:**
  - **Kept:** c12_s10, a16_w1, a16_p1 (rows), a16_r10 (g4's trial), a16_r8 (g3's), a16_r7 (g3a's), a16_Q4 and a16_t1
    (the J1 map and its corner).
  - **Deleted:** c12's other seeds, r9, and the superseded J1 trials.
  - **Next, in order:**
    1. The B8666 GND web (above) in gen/routes.py.
    2. Plan g5:
       - fold p1's seven whole nets (FF_EN_A, REF_FILTA, Net-(U501A--), PLL_CSB, PLL_MUXOUT, DET_B, BAND_A_V2) as
         plan rows;
       - re-trial FC_RX before S_FC_RX at the plan point;
       - fix THERM_N's R553.1 pocket in the heater bus.
    3. Plan test and gates (tools/rc3/plan_gates.sh TAG tools/rc3/placement_rc3_9d.json).
    4. Campaign c13, then closure from its best seed.
    5. The finishing list in the brief: stitch with ret and the cavity re-check, Kelvin narrowing, the lane re-tune,
       silk with the release date, sheet hug, cover, Tj and thermal, checks/DRC/JLC, and the comparison table against
       RC2.1.

- **C410's cause fixed (00:20, the coordinator's ask):** tools/rc3/place_moves.py now refuses a move that lands a
  part too near a hole, and writes nothing then. tools/rc3/place_holes.py (KiCad's Python) places every part as
  gen/board.place_parts does (footprints and nets from the netlist set, --hw, default build/rc3/frozen_hw_rc3_9) and
  tests each moved part's pads against every other part's holes (NPTH always, PTH of another net) at min_hole_clearance
  0.2 mm, its holes against their pads, and hole to hole at min_hole_to_hole 0.25 mm (KiCad's Collide on the pads'
  effective shapes and the effective hole shapes). Proof: 9c's moves on 9b are REFUSED ("C410.2 (GND) copper to hole
  J1.hole (NPTH) at (49.24, 9.04): 0.000 mm, rule 0.20"); 9d's moves pass and reproduce placement_rc3_9d.json byte
  for byte; every one of 9d's 916 parts passes the same test.

- **Task:** RC3 to an upload-ready release. Phase A (the J1 corner planned before the rails on 8f) **failed** by its
  rule (17:20): the corner plan could not be laid cleanly. On 8f the B-side GNSS I2C/PPS buffer row (U903, U906, U907,
  R908-R924) lies under P2C_CLK's In2 lane (y 18-21) and the heater bus's In3 run, every via spot there is banned, and
  each trial order walled the next corner net or a rail (p2c: S_F9PB_SCL/SDA, VIO; p3: +2V5_CML, +3V3_RF, ISNS_CML;
  p3b: +2V5_CML). **Phase B** (the cold end grown 6 mm) is the plan now.
- **Phase B's plan (17:50): placement 9b + gen copy build/rc3/gen_b9d** (gen/*.py as the main tree's, rc3_lanes.json
  grown by tools/rc3/grow.py with RX1's first In2 box ending at y 19, rc3_slow.json = grown rt10 rows + trial b5 folded by
  tools/rc3/fold_stages.py). Trial b5: every stage 0 refused, every corner net whole on the plan, after the rails only
  +5V in pieces, every rails-stage row whole. Plan test pb1 (STOP_AFTER_RAILS on gen_b9d) running.
  - 9b = 8f grown 6 mm (tools/rc3/grow.py, cut y 23.5: the slot to y 30-33, L 161.5) + tools/rc3/moves_9a.json (the
    buffer row and its VIO capacitors 4.5 mm south into the band, R916 by U906, TP408/409/420 4 mm south) +
    moves_9b.json (C137/C138 swapped, R920 off the lane-1 bridge into the band by D907).
  - Runs: env DRONECHIRP_COLD_GROW=6 (to be made RC3's default in gen/outline.py when the plan is installed in gen/).
- **Also fixed:** U104-OUT1_N, stuck since c5 (8f's P2C P fan-out looped round C138 and shut C138.1 in): C137/C138
  swapped (placement 8g on the old frame, in 9b on the new). Vias in pads (gen/rc3_supply.pad_vias): R540.2, U403.3,
  R920.2, and on the grown board U906.2 and R910.2. DRONECHIRP_TRIAL_NOEDGE keeps a long In3 net 3 mm off the board's
  edges (the edge stitching's room).
- **e1's two faults, traced and fixed at the cause** (both were in c7_s3's own build):
  - the RX0 short: gen/tidy.py's near-miss join took a GND end to a shield can's (SH802) pad centre 6.6 mm away; a join
    now goes to where the line meets the pad's copper, must be within REACH (0.45 mm; an assertion), and must keep
    0.15 mm from every other net (tidy.join_clear), or it is not made;
  - FL2301: the ground fan-out's 0.25 mm step ends on the B8666's 0.22 mm bar and overhangs it toward pad 9 (0.07 mm
    against 0.10); gen/drcfix.py `_in_own_pad` removes a step whose two ends lie on one pad of its own net;
  - the check: tools/rc3/checks.py rule 25 `copper_short` (KiCad's DRC shorts, crossings, clearance, hole clearance,
    gated at 0, each listed); e1: 7 items; checks_proof (build/rc3/checks_proof_a15): RC2.1 PASS 0, fault FAIL 3.
- **Phase B frame code (gen/outline.py):** COLD_GROW (DRONECHIRP_COLD_GROW, RC3 only), COLD_CUT 23.5, gy/gp/old_xy
  (band points marked by BAND_TAG so gy(old_xy(p)) = p)/shift_items; routes.revb_copper runs revb_plan, decap_plan and
  rc3_supply in the old frame and moves their copper; the zone and cold-end literals in routes, silk, stitch and the
  ladder go through gy. tools/rc3/grow.py (placement|slow|lanes), place_moves.py, fold_stages.py, view.py.
- **Thermal baseline (rt10's planned board):** heater Tj two-line PASS (Q504 114.1 C steady, 140.9 C fault); thermal
  gate P2f 4.13 ps of 4.6, Ls 0.0159 dB of 0.030 PASS (build/rc3/gates/tj_rt10*, therm_rt10*). To repeat on B's board.
- **Since 18:00 (kept current, last 20:10):**
  - Plan g1 (pb1): +5V dc 3.17 % FAIL (the new In3 rows pushed the heater bus's R533 feed onto a long 0.6 mm
    detour). Plan **g2** (build/rc3/gen_b9f, installed in gen/: +5V_HEAT planned at the plan point before Q504-G;
    trial nets of the heater bus get the bus widths): plan test pb2 PASS, dc every rail PASS no waivers (+5V 2.086 %),
    Tj PASS (g1: Q504 113.9/141.1 C), thermal P2f 4.04 ps / Ls 0.0166 dB (g1), kelvin and cp_ground PASS; cavity 2
    local modes flagged (SQ_N/SQ_P vias In1-In2 11.19 GHz, the squarer DNP; a 1 mm2 In1-In3 patch by CLK_Q2P), still
    2 on a stitched copy (pb2s). Gates: build/rc3/gates/*_pb1*, *_pb2*.
  - Campaigns: c9 on g1 (12 seeds, best c9_s3/s4 10 after the repair; c9_s3 final: SNS_SCL, SNS_SDA, S_ALERT_N,
    S_FC_CTS, S_FC_TX, S_PPS_F9PB, TX_EN_3V3, G0_VT, G1_VT, INJ1_N); c10 on g2 (12 seeds, 13-19 after the repair so
    far). pgids in build/rc3/c9_campaign.pid, c10_campaign.pid.
  - The J1 corner is now the problem: the unplanned J1 signal pins (SZG_SCL/SDA, S_ALERT_N, S_FC_TX/RX/CTS,
    S_PPS_F9P, S_PPS_F9PB) are walled at J1 by the planned B.Cu rows of their neighbours. J1 dogbones
    (gen/routes.J1_DOGBONES via PIN_VIAS; DRONECHIRP_J1_DOGBONES=all for every upper-row pin from J1.16): b9 laid
    all upper-row ones. The lower row's east pins (21-31) have no via spot: TX1's In3 lane diagonal and +5V_SZG's
    In2 trunk (rc3_supply.SZG_RAIL) run under them. Next (b10): SZG_RAIL's In2 run moved under J1 (between its rows,
    y 6.3) and down x 47.8; TX1's lane kept off In3 south of the lower row (a "close" box); dogbones for pins 21-31.
- **20:40, where it stands (handed back):**
  - c9 (plan g1, build/rc3/runs/c9_sN, frozen gen in each tree) finished: 10-14 nets in pieces; best **c9_s4: 9 signal
    nets** (DET_B, S_ALERT_N, S_FC_CTS, S_FC_TX, S_PPS_F9PB, TX_EN_3V3, G0_VT, G1_VT, INJ1_N) + GND. Eight of them are
    in pieces in every seed: walls of planned copper, not router order. g1's final board (c9_s3) passes dc: +5V
    2.987 % after the widening (planned board 3.17 %).
  - c10 (plan g2, gen/ now) 13-18 so far: the heater bus planned first costs the signals more than it buys.
  - What walls the eight (trial w1 after the rails on g1, build/rc3/runs/w1/run.log): S_ALERT_N at J1.16 (S_PPS's and
    S_TX_EN's planned B.Cu rows along the upper row); S_FC_TX at J1.23 and S_FC_CTS at J1.27 (S_F9PB_SDA's planned
    row, VIO); S_PPS_F9PB at J1.31 (S_F9PA_SCL's row, P2C); TX_EN_3V3 at U202.1 (INJ0_P's row, FFQ_A, +2V5_CML);
    G0_VT at C722.1 (G0_INJP's and G0_INJN's rows); G1_VT at U810.4/5 (GND planned vias, LOOP0_N's lane, G1_INJN's
    row); INJ1_N at C826.1 (LOOP1's and P2C's planned lanes).
  - The J1 fix in hand: dogbones for every J1 signal pin (gen/routes.J1_DOGBONES, DRONECHIRP_J1_DOGBONES=all: all eight
    upper-row ones lay, b9/b10) with their rows re-trialled from the vias; for the lower row's east half (J1.21-31)
    the via field must be cleared on every layer: U401/U902 and their passives off F.Cu above it (a placement move,
    the band has room), +5V_SZG's In2 run under J1 (DRONECHIRP_SZG_UNDER_J1=1) and TX1 kept off In3 there (a lane
    "close" box). Then the zone four: route them at the plan point before the rows that wall them (or Freerouting's
    G0_VT/G1_VT, as on c7_s3).
  - Option for the coordinator/owner: re-assign J1's single-ended S pins (S_FC_*, S_PPS*, S_ALERT_N, the F9P I2C) so
    each leaves J1 toward its destination without crossing a neighbour (a netlist and gateware-constraint change).
- **Next:** the J1 fan-out plan (above), the zone four, a plan test and gates, a campaign, closure from the best seed
  (rework.sh NAME SRC SEED NETS 9b; regional.sh; both default to placement 9b and gen/; for a c9 board use its own
  frozen gen: GEN=build/rc3/runs/c9_s4/gen), then stitch, re-tune, silk, gates vs RC2.1, install (RC3's sheet:
  translate_board.py --hug, User 140 x 235 at (26, 15); SHEET comments 80 x 161.5 mm), mech (cover, check_cover),
  release.

### Pod layout agent 14's state (2026-12-03, 06:08 to 07:55)

- **Task:** close RC3's routing from e1 (17 nets in pieces) by regional rip-up within e1's own plan, then the stitch,
  Kelvin narrowing and lane re-tune, silk, gates against RC2.1, "ready to install" and the release. **Not closed:**
  the stopping rule was met (sixteen regional steps, none kept). e1 is still the best board (17 nets in pieces).
- **e1's plan for reworks:** build/rc3/close/gen_e1 = gen/*.py (today's; the additions are inert) with c7's
  gen/rc3_slow.json (build/rc3/rc3_slow_c7.json, 3177187b9c4e) and gen/rc3_lanes.json (f1d5aa55583e). The main tree's
  gen/rc3_slow.json is still rt10's.
- **New code (inert unless used):**
  - gen/rework.py: DRONECHIRP_REWORK_BOX="x0,y0,x1,y1[;...]" (the box rip: SRC's router items in the box of the
    signal nets; never ground, rails, ISNS_ nets, paired lanes, fast nets, sense lines or slow rows) and
    DRONECHIRP_REWORK_BOX_NETS=NET,... (slow rows or fast nets the box may take too, named);
  - gen/routes.py: slow rows with "stage": "local" laid before the chips' local nets, DRONECHIRP_TRIAL_LOCAL (a trial
    there), DRONECHIRP_TRIAL_REWORK=1 (a trial on a rework's imported board, then stop), DRONECHIRP_POP_CAP (the last
    width's search cap, default 1500000: SIG_POP alone stops at it), and a trial's DRONECHIRP_TRIAL_RIP now takes only
    the trial's own copper (it took a rework's imported copper too);
  - rows with "stage": "rework" in a gen/rc3_slow.json are laid only by DRONECHIRP_REWORK_ROWS;
  - tools/rc3/regional.sh (a regional step), tools/rc3/box_nets.py (sizes a box), tools/rc3/launch.sh quotes VAR=VALUE.
- **What walls each stuck net** (t3b: e1 with every cluster's box emptied, each net alone, DRONECHIRP_TRIAL_WHY; logs
  in build/rc3/close/logs/): whole once emptied: S_FC_RTS, REFBUF_SEL, CML_SNS_B, FF_NTC_B_N (SNS_SCL, SNS_SDA, Q504-G
  less surely); still walled by planned copper, slow rows and rails: R_GA (F9PB_PPS_IN's row, the +5V trunk vias,
  TX0's In3 lane under J1.4), S_PPS (planned GND vias, VIO's row), S_GNSS_EN (+3V3, GND vias, G0_VT's row), S_F9PA_SDA
  and S_F9PA_SCL (VIO's row, ISNS_CML), F9PB_SCL_C (S_F9PB_SCL's row), F9PA_SCL_C (ISNS_CML's B.Cu run, VIO; the J901
  corner fenced by +2V5_CML/+3V3_PLL and HEAT1_I), U104-OUT1_N (REFCLK_P's lane), INJ0_P (GND vias, G0_INJN's row).
  Figure: docs/images/rc3/a14_e1_stuck_nets.png (and a14_e1_f9pa_scl_c_j901_fb.png).
- **Steps tried (each from e1; final counts, e1 17):** g2 18, g3 17, g4 18, g5 17, k2 21, k3 17, k4 18, k5 18, k6 18,
  k7 17, h1 18 (g1/g1b/k1 21-22, g2b 19, stopped). Closures each cost a neighbour: h1 F9PA_SCL_C (by t1's row; VIO and
  F9PA_3V3 broken), k2 S_PPS and S_FC_RTS (five J1 lines broken), k4 CML_SNS_B, k5 REFBUF_SEL, k6 INJ0_P (G0_INJN and
  S_RX_SEL broken). Their trees are kept (build/rc3/runs/h1, k2, k4, k5, k6) for chaining.
- **On the plan** (t2: a planned build, kept in turn): R_GA, S_FC_RTS, S_PPS, S_GNSS_EN, S_F9PA_SDA, S_F9PA_SCL and
  F9PB_SCL_C all route whole; F9PA_SCL_C routes whole before the local nets (t1). So the J1 cluster's walls are the
  rails and the rails-stage rows laid after them. Rows: build/rc3/runs/t1_rows.json, t2_rows.json; gen_h2 holds all
  eight as "rework" rows. h2 (e1 with those eight rows by DRONECHIRP_REWORK_ROWS): the rows meet 30 nets' copper
  (six rails, G1_INJP's lane; R_GA's 110 mm run alone crosses eight nets) and t1's and t2's rows refuse each other;
  first pass 32 in pieces. Stopped, not kept.
- **e1's DRC also has a short:** a 6.6 mm GND F.Cu track at (40.9, 52.9) across RX0_P/RX0_N, and a GND track 0.2 mm
  from FL2301.9; GND in pieces (filter ground pads, C540.2, C440.2, J802.2, C837.2, C132.1, R202/C281, fill islands).
- **Waiting:** the coordinator's choice of remedy; then closure, stitch, re-tune, silk, gates, release as in agent
  13's list below.

### Pod layout agent 13's state (2026-12-02 15:57 to 2026-12-03 03:40; kept current)

- **Task:** RC3 from the 8f plan to an upload-ready release. Not closed yet. **Running at hand-over (03:35, both on
  the rt10 plan, the coordinator's choice):**
  - **campaign c8**: `tools/rc3/campaign.sh c8 8 8f "1 2 3 6"`, campaign pgid in build/rc3/c8_campaign.pid, trees
    build/rc3/runs/c8_sN (each run.pid), summary build/rc3/c8.txt, ends about 05:45; rank with
    `sed 's/c1_s\*/c8_s*/' build/rc3/c1_rank.py > build/rc3/c8_rank.py; python3 build/rc3/c8_rank.py`;
  - **a full Freerouting pass on rt10's planned board** (build/rc3/planned/rt10: the rails-stage board, every planned
    stage and the rails locked, all other signal nets left to Freerouting; via-in-pad allowed, VIA_IN_PAD=true):
    `build/rc3/freerouting/run_all.sh build/rc3/planned/rt10/DroneChirp-TXR.kicad_pcb rt10_full 40 02:30:00`, pgid
    in build/rc3/freerouting/result/rt10_full/run_all.pid, summary result/rt10_full/compare.txt (the leftover count
    is DRC's). The rails exclude +5V's heater links (joined by our router later), so the Freerouting board needs our
    router for +5V and any leftovers.
  - **Next (the coordinator):** take whichever of c8's best and the Freerouting board has fewer nets in pieces into
    closure: (e)-style rework within that board's own plan (tools/rc3/rework.sh NAME SRC SEED "NETS" 8f; no reworks
    across a changed plan), Freerouting on its leftovers (run_all.sh), its copper imported (build/rc3/close/add_fr.py).
    The Freerouting board goes through the post-route steps: tools/rc3/refill_tree.sh (tune, return vias, silk, fill,
    tidy, drcfix) and tools/rc3/stitch_rc3.py, then the gates. Report both counts to the coordinator.
- **The plan (rt10; gen/ py f2c40a8eacfd, py+json 7bff2096dc28, gen/rc3_slow.json 95d70a2d3980, placement 8f,
  gen/rc3_lanes.json f1d5aa55583e):**
  - **early rows** (stage "early", before the lanes): c5_s2's ISNS_PLL (R410.1's B run moved to In3), ISNS_RF, +3V3 at
    U403, U301-D/D_N, SQ_N; Net-(R521-Pad2) leaving R522.1 by two vias in its pad (37.0/37.6, 40.2), In3 down x 36.6
    under REFCLK's lane, vias at (36.4, 49.5-50.1), B.Cu into c5_s2's run (REFCLK's lane hugs R522.1's west end);
  - **plan rows** (stage None, before the sense lines): CPout, REF_PAD, CML_SNS_A, F9PA_3V3, C401, R_N, S_TX_EN,
    G1_INJN, DET_CLK_DECL, SQ_P, U301-R, then f18's INJ0_P, G0_INJN, G0_INJP, S_F9PA_SCL, S_F9PA_SDA, and F9PA_SCL_C,
    G0_VT, G1_VT in pieces as the trial left them (so the rails come out as in the trial);
  - **after the rails** (stage "rails"): S_REF_MON, F9P_PPS_IN, SNS_CML, S_RX_SEL, S_F9PB_SCL, S_F9PB_SDA,
    F9PB_SDA_C, VIO, F9PB_3V3, S_TRIG (f18);
  - **the plan test (rt10):** every stage 0 refused, rails in pieces at the rails stage +5V alone. Always check both:
    `grep REFUSED` and "rails in pieces"; a refused plan item moves the rails and refuses the after-the-rails rows.
- **Code added (all inert unless used):** gen/routes.py: DRONECHIRP_SLOW_SKIP; lay_slow(stage=, only=); staged rows
  ("early", None, "rails"); DRONECHIRP_TRIAL_EARLY / _TRIAL_PLAN / _TRIAL_AFTER_RAILS (trial points before the lanes,
  before the sense lines, after the rails; several in one full-flow run); trial widths for isns nets;
  local_copper(round_pads=True) for lay_slow (a round pad as its disc: the bounding box refused legal trial copper);
  DRONECHIRP_REWORK_ROWS (a rework lays those nets' rows first; gen/rework.py keeps them via R.rework_keep);
  gen/lanes.planned_lanes(stage=). Tools: tools/rc3/net_rows.py, near_xy.py, fold_trial.py (FOLD_PARTIAL),
  refill_tree.sh, cutline.py, cut_costs.py; build/rc3/freerouting/ (run_all.sh, the helper's port of the ECP5's
  Freerouting scripts; VIA_IN_PAD env); build/rc3/close/add_fr.py, neighbours.py.
- **History of counts (nets in pieces, best seed):** c5_s2 17 (old plan); c6 21; c7 20 (c7_s3); e1 (rework of c7_s3 +
  Freerouting's G0_VT/G1_VT) 17 (build/rc3/runs/e1); Freerouting on leftovers: c6_s1 1 of 20, c7_s3 2 of 19.
  d8 found c7_s3's leftovers are mostly order-losers (whole alone after the rails) plus walls by planned copper;
  the band analysis (tools/rc3/cut_costs.py) found every cut line with 99+ free track slots: capacity is not the limit.
  Known stubborn: U104-OUT1_N (P2C's P fan-out loops round C138.1; turning C137/C138 did not help), F9PB_SCL_C
  (ISNS_RF's early rows; re-planning ISNS_RF early broke TX1's lane), F9PA_SCL_C (F9PA_EN from the local-net pass).
- **Planned-board gates (rt6, before the c7 corrections):** dc every rail PASS no waivers (+2V5_CML 0.109 %, +3V3_PLL
  0.845 %, +3V3_RF 0.441 %, +2V8_GNSS 0.149 %, +3V3 1.318 %, +5V 2.625 %), cavities 0, Tj PASS, kelvin PASS, cp_ground
  PASS (0 of 33.2 mm). Re-run on the final plan (tools/rc3/gates_planned.sh after fill_planned.sh) before release.
- **Waiting for the closed board:** stitch (tools/rc3/stitch_rc3.py), the lane re-tune (the refill: c5_s2 dry run
  9.14 -> 0.11 ps), silk (DRONECHIRP_RELEASE_DATE; J101 `REF IN 10-200MHz` / `SQR, SINE +6..+16dBm`; IDENT_RC3 date,
  DroneChirp-TXR, Jason Gallicchio, URL), launch_check --pair-planes --gate --min-mm 1.0, rules_check JLC checks,
  pair_skew --gate, checks.py --compare against RC2.1, then the release by path (b) after the coordinator's go and the
  RC2.1 tag, and S6's EM list (P30 both lanes, P27/P28 boxes, bank A, lane re-proofs incl. REFCLK/P2C).

### Pod layout agent 12's state (2026-12-02, from about 02:00; kept current, last at 14:45)

- **Task:** RC3 from campaign c1 to an upload-ready release (closure, stitch, B12 marks, silk identity, release).
- **c1's systematic failures, found** with a trial mode (`gen/board.py --planned`, DRONECHIRP_TRIAL=nets,
  DRONECHIRP_TRIAL_WHY=1, DRONECHIRP_TRIAL_RIP=1, DRONECHIRP_TRIAL_KEEP=nets: gen/routes.trial routes each net alone on
  the plan and says, per walled-in pocket, which plan stage banned its via spots and whose copper covers them).
  Every pocket had 0 via spots: through vias banned by the other face's pads, where RC3's NEAR parts stood over or
  under another chip's pin field. Also gen/tidy.merge_close_vias deleted both of two coincident vias (fixed).
- **The plan now (gen/ 4bbe8b52cfd5, placement 8e f0131bacd609 = tools/rc3/placement_rc3_8e.json):**
  - placement: place_near keeps NEAR parts off a fine-pitch chip on the other face ("UNDER" when nothing else);
    rc3_place.CONVERTERS anchors (U416 turned 90; C838, C739; lane 1's C830/C831 where lane 0's stand; C826 0.9 mm
    east); the pulls at TP405/TP406 and beside U102; R533 2 mm west, R521 1.5 mm south (T2's tolerance); both
    converters' parts on B.
  - rows (gen/rc3_supply): sns_escape (SNS_CML's via 0.55 mm up-right of pin 8, B to C480), mux_supply (U811.6 to
    C832), pad_vias (U101.4, D907.1), g1vt_escape (RC2.1's own), SZG_RAIL (+5V_SZG frozen from trial d2),
    converter_escapes (FF_NTC_A_P, SNS_SCL at U416/U417, CML_SNS_B).
  - lanes: RX1's F end east of U811.6; RX0/RX1 ground vias within 0.85 mm (lane "gnd"); lane 1's sampler-output
    crossing = lane 0's (revb_plan.mux_lines under RC3), the MQB via 0.1 mm up-left in both (item 12: 0 findings).
  - routes: EP_PATTERNS/ep_more (exposed-pad vias by data-sheet pattern, before routing: pads short 21 -> 9 of 30);
    the launch SMAs' keep-out covers the leg circle (3.9 mm); the ladder's keep-out.
  - B12 in gen/board.py (RC3): ladder (outline.LADDER_BOX, x 0.9-3.1, y 111.8-120.6), stackup_block (User.Comments),
    set_stackup ((stackup) in (setup)).
  - silk: gen/silk.IDENT_RC3 (the owner's order), a top block below y 118 and a back block; DRONECHIRP_RELEASE_DATE.
- **Planned-board gates (r10, 8e):** dc every rail PASS, no waivers (+2V5_CML 0.111 %, +3V3_PLL 0.857 %, +3V3_RF 0.381 %,
  +2V8_GNSS 0.149 %, +3V3 1.255 %, +5V 2.208 %); Tj PASS; cavities 0 flagged. (Before converter_escapes.)
- **Campaigns:** c3 (8d): s1 19 nets in pieces (c1's best 29). Closure step 1 (w1/w1b/w1c, rework of c3_s1 across the
  changed plan) went to 21-24: not kept. close4 (free space only) closed 2 of w1b's 20. **c4 running** (8e, today's
  gen/, seeds 1 2 3 6; build/rc3/runs/c4_sN, campaign.sh pid in build/rc3/c4_campaign.pid), then closure from its best
  with small rips and no plan change (tools/rc3/rework.sh), close4 with soft nets for the last.
- **Tools:** tools/rc3/rework.sh (a closure step, 15 nets at most), tools/rc3/stitch_rc3.py (the stitch step: EP vias,
  S6's 0.85 mm lane vias, shunt pads, edges every 4 mm, RF/DIFF within 3 mm, the board within 6 mm).
- **S6's P30 rules** (corrected rule 1 in): lanes as above; a GND via within 0.85 mm of each lane via, P/N symmetric;
  RX0/RX1 referenced on both sides, bridges included (`launch_check.py --pair-planes BOARD --gate --min-mm 1.0`).
- **Release path (the coordinator, 03:15): (b).** Tell the coordinator first (it tags RC2.1 rc2.1), install RC3 into
  hardware/, make RC3 the generator's default (gen/rev.py, board_info's env test), run mfg/make_release.py unchanged.
- **Since 11:00:** c4 (8e) best s2 18 nets in pieces; closure step 2 (rework of c4_s2, 15 nets, no plan change) 20 on
  all seeds; c5 (8e + LEAD order) running (build/rc3/runs/c5_sN). Plan additions since c4: rc3_supply.lane1_q (sampler
  1's Q/QB as 45-degree F lines, 4.3 ps), decap_plan C834's ground tied to C820's (RC3), the widening kept 1 mm off
  U201.12/U301.12 (kelvin), routes.lay_slow (gen/rc3_slow.json: frozen trial routes, laid before the sense lines and
  the router), trial dumps (DRONECHIRP_TRIAL_DUMP).
- **The coordinator's order (13:45): plan the stubborn nets**, then one campaign, then closure; no more reworks across
  a changed plan: (1) REFCLK/P2C_CLK as planned lanes (nudge parts within T2's tolerances, re-run heater_tj; report a
  move outside them), (2) G0_INJN/G1_INJN and U201's R_N by RC2.1's injection geometry where possible, (3) the PLL
  charge-pump node as a short planned row over solid ground (cp_ground 10.6 mm vs RC2.1's 5.8), (4) DET_CLK_DECL,
  F9P_PPS_IN, SNS_CML, SQ_P, S_TX_EN, S_REF_MON, VIO. f2 (build/rc3/runs/f2, rows in build/rc3/runs/f2_rows.json) is
  the trial that captures these routes in that order.
- **Since 14:00 (placement 8f = 8e with R924 turned above U907.4):** REFCLK and P2C_CLK are planned lanes, laid last
  (REFCLK down the B.Cu column between the cans; P2C_CLK In2 east, In3 down x 66; docs/images/rc3/lanes_refclk_p2c_8f.png);
  RX0/RX1 "in3_keep" (S6's rule 3); gen/rc3_slow.json holds RC2.1's G0_INJN and R_N copper; trial f5 (8f) captures
  SQ_P, G1_INJN, CPout (F/B only) and the slow nets for it; then campaign c6 on 8f.
- **15:55 (handed back mid-step):** c5 done: s1 22, s2 17, s3 20, s6 19 nets in pieces (best c5_s2 17; c4_s2 18).
  The new plan is placement 8f, gen/rc3_lanes.json with REFCLK/P2C laid last (10 of 10 lay), and RX0/RX1 "in3_keep".
  Pin vias (routes.PIN_VIAS_RC3): J1.17, J1.19, U401.3, R919.1, U811.9. C153.1 has a via in its pad. REFCLK_N's
  rev B via moved 0.5 mm east under RC3 (revb_plan). +5V_SZG's In2 row is rerouted.
  gen/rc3_slow.json holds 15 nets from trials f5-f8 (all whole). S_TX_EN and S_RX_SEL are being re-trialled in f10
  (build/rc3/runs/f10, dump f10_rows.json).
  Next: fold f10's whole nets in; run a rails test for 0 refused (DRONECHIRP_STOP_AFTER_RAILS; grep REFUSED);
  run campaign c6 on 8f (`tools/rc3/campaign.sh c6 8 8f "1 2 3 6"`); closure from the lower of c5_s2 and c6's best.
- **Open (before 14:00):** the REFCLK/P2C coupled lanes were refused (lane server: no centreline at the ends; the centre column between
  the cans holds RX0/RX1 on In2 and its via sites are banned); decoupling 8 pins over 3 mm (RC2.1: 36); lane match
  8.9 ps on c4_s2 (re-tune on the closed board); the stitch step, the silk run, checks --compare, the release.

### Pod layout agent 11's state (2026-12-01, from about 20:50; kept current)

- **Task:** RC3's build, from Pod layout agent 10 (its state below). RC2.1 is history (it will not be produced).
- **Netlist rc3_6** (build/rc3/frozen_hw_rc3_6, 913 parts; no squarer, the REF_MON re-bias). **Placement 6b**
  (tools/rc3/placement_rc3_6b.json, `tools/rc3/make_placement.sh 6 6b`):
  - rc3_6's seven parts by NEAR (gen/rc3_place.py): C153 at R143 on SQ_P, R149 beside it (the AC node short), R150-R153
    and C154 on B at U105's inputs (inside bank A's box: that box goes to S6 either way);
  - U516 and U517 anchored (rc3_place.SWITCHES) where NEAR had them on 5b/6a; the heater bus is drawn round them;
  - C538 moved 1.3 mm south (2.5 mm from U516's VIN), C539 and C541 found no NEAR spot and the placer put them nearby on F.
- **The heater bus as planned rows** (gen/rc3_supply.heater_bus, under rev.RC3; figure docs/images/rc3/heatbus_rows_u516_u517.png):
  - +5V: R497.2 by 1.0 mm F.Cu to two trunk vias beside J1, In3 1.2-1.8 mm down the router's own r4 path and across the
    centre bridge, three trunk vias into an F.Cu pour on U516's VIN pins 1-2, C538 and C539; VBIAS (pin 4) by its own via;
  - HEAT_EN: U516 pin 3 south to a via, B.Cu to U517 pin 3 (both pins are boxed in by VIN and VBIAS);
  - +5V_HEAT: an F.Cu pour on U516's VOUT with two trunk vias straight into R522's pad 2;
  - +3V3_HEAT: NT401.2 by 0.8 mm B.Cu, two trunk vias, In3 1.0 mm, two trunk vias into a B.Cu pour on U517's VIN and C540;
  - +3V3_HTR: a B.Cu pour from U517's VOUT to R511.2.
  - The quick test (DRONECHIRP_STOP_AFTER_PLAN) lays every row with no refusal on 6b.
  - The router's +5V widths fall back to 0.3 and 0.2 mm under RC3 (routes.HEAT_BUS_W_5V): what it joins is light.
- **Placement 6c** (tools/rc3/placement_rc3_6c.json, `make_placement.sh 6 6c`): 6b plus each chip's own capacitor
  (list N9: "only their placement was wrong"; the pairing derived from the sheets, the capacitor symbol drawn nearest
  each chip on its net) placed again by NEAR at the pin checks.py found over 3 mm on r4: C139 (U105), C424/C425
  (U904/U905), C904-C907 (U902/U903/U906/U907), C405 (U403), C144/C145, C213/C214, C313/C314 (the ADL5904s), C832, C491,
  C433, C532, C427, C434, C429, C266/C268/C366/C368 (the PE42540s), C411 (U404), C417 (U406); C414 found no spot within
  3 mm of U405 and stays. C540 anchored with the switches.
- **Fiducials on both faces** under RC3 (gen/board.marks, routes' keep-out on B too; review B12); the layer ladder and
  the stack-up block are still to do (the pod has no clear strip yet: both far corners hold parts).
- **sim/pair_skew.py:** a board with R149 (rc3_6 on) measures "bypass links R143/R144 to PLL OSCin" in place of the
  squarer row and drops REF_OUT2 (no longer a pair); RC2.1's 27 rows unchanged; pushed.
- **tools/rc3/campaign.sh NAME REV TAG "SEEDS" [MAXLOAD]:** a load-gated campaign of full builds.
- **Q501's drain pour** lengthened to y 39.0-55.8 (r4 filled 114.1 mm2 of the 120 drawn).
- **sim/pi:** cases_pod.py has RC3's loads behind DRONECHIRP_REV=rc3 (_rc3: the strings at 0.50 A and group 1 at 0.75 A
  through NT401/U517, U516's and U517's on-resistance, U501.4 on +5V, +2V5_CML sensed at R481.2 at 2.505 V, no
  waivers, U101's load gone, the converters and tap switches on +3V3_RF); dc.py takes per-string amps and v. Both
  pushed to the ECP5 by parity; RC2.1's dc log is unchanged without the switch. gates_planned.sh sets the switch.
  On r4's copper: +3V3 1.98 % PASS; +5V 3.27 % FAIL (the router's trunk), which the rows answer.
- **checks.py:** fill_planned.sh copies the run's netlist beside the board, so checks read RC3's netlist (r4's
  drain_pour then PASSES at 125.4 mm2 and pulldowns PASS); heat33_path steps through the string's switch and net tie
  (SERIES), proofs redone (3 of 3). The JLC multilayer checks: ECP5 layout agent 12 has spacing_3w, acid_trap, stitch
  and in5_split in the shared tools/rules_check.py; asked to generalise the split check and add aspect ratio and
  annular ring, so the pod calls them rather than copying.
- **r5's planned-board gates** (rc3_6, 6b, seed 1; build/rc3/gates/planned_r5.txt, tj_r5.txt): dc +5V 2.28 % and +3V3
  2.02 % PASS (r4: +5V 3.27 % FAIL), the precision rails PASS (+2V5_CML 0.098 % at the sense point), +2V8_GNSS left in
  pieces by the router; one IPC failure (+3V3_SZG J1.40-FB401 at 0.2 mm: now a planned row, gen/rc3_supply heater_bus);
  Tj two lines PASS (Q501's pour 126.4 mm2 filled); cavities 0 flagged; PDN: U407 3.2 dB over at 3.5 kHz, U501.4 3.0 dB
  over at 4 MHz (its only +5V capacitor C514 100 nF). checks.py: heat33_path, drain_pour, drain_guard, pulldowns PASS;
  kelvin FAILS (R295/R395 on B under pin 12 get a rail via into In2: the tap geometry waits on the coordinator).
- **Asked of the coordinator (rc3_7):** a 4.7-10 uF at U407's VDD; C514 to 1 uF (or one beside it). Every VIO chip and
  the ADL5904s do have their own capacitors (placed by 6c's NEAR rows).
- **Rulings after r5 (the coordinator):** Kelvin taps by a 0.45/0.25 via in pin 12's pad with an In2 antipad (P27's box
  goes to S6); rc3_7's two capacitors; +2V8_GNSS planned; the campaign only on the final netlist with these in.
- **Done after r5:**
  - Kelvin vias (gen/rc3_supply.kelvin): 0.08 mm east of pin 12's centre (0.23 mm to pin 11), into R295/R395's pad on
    B; an In2 antipad r 0.55 (a new row type, ("keepout", LAYER, pts), in routes.revb_copper); R295/R395 get no rail via
    (routes: fanout skip_refs).
  - +3V3_SZG J1.40-FB401 row (0.4-0.6 mm, trunk-via pairs).
  - +2V8_GNSS: r5's router network frozen as rows (rc3_supply.GNSS_RAIL, 49 items) plus the source link r5 missed
    (GNSS_LINK: R901 by F.Cu, a via, In3 to FB801's via). Its In2 pieces cut the +2V5_CML plane with 0.2 mm slits, as
    the router's did: to look at in the split-crossing count.
  - Netlist rc3_7 (C448 10 uF at U407.6, C542 1 uF at U501.4; Schematic agent 3): placement 7a
    (tools/rc3/placement_rc3_7a.json, fad12c4a17c4) = 6c + the two, by NEAR; C538/C539/R553/R554 anchored at their 6c
    spots (rc3_7's capacitors had displaced them). The quick test on 7a lays every row with no refusal.
- **Netlist rc3_8** (C155 12 pF C0G across R149, matched to U105's input; J101 "+6 to +16 dBm"): placement 8a
  (tools/rc3/placement_rc3_8a.json, b3e448fb1db4). R149 and C155 now at U105's pin 3 (REF_OUT2P short; the long run is
  REF_MON_AC from C153 at R143); C139 (U105's VIO) placed first; C542 anchored on B under C514 (on B by NEAR it took
  U501's + inputs' vias: "PLUS VIA REFUSED" on r7). The placer's 0.3 mm "still overlaps" lines for U516/U517 and their
  anchored neighbours are NEAR's 0.2 mm gap, not courtyard overlaps. The quick test lays every row on 8a.
- **r7's planned-board gates** (rc3_7, 7a; build/rc3/gates/planned_r7.txt): dc.py with RC3's loads, no waivers, no
  IPC-2152 failures, every rail PASS (+2V5_CML 0.103 %, +3V3_PLL 0.846 %, +3V3_RF 0.331 %, +2V8_GNSS 0.165 %, +3V3
  1.13 %, +5V 2.27 %); cavities 0 flagged; kelvin PASS; decoupling 5 over 3 mm, 0 over 5; PDN: U501 PASS with C542,
  U407 2.8 dB over at 1 kHz (+3V3 in router pieces on the rails board), the +3V3_RF ports of U410/U416/U712/U812 not yet
  joined, the +2V5_CML feeds and pull-ups at 100 MHz (RC2.1 fails the same 12, mostly worse); JLC rules before routing:
  spacing_3w 141, acid_trap 20, stitch 37, split crossings 20, drill_ar PASS.
- **Running at hand-back (about 23:20): campaign c1**, all 8 seeds of the full build on rc3_8 / 8a, each in
  build/rc3/runs/c1_sN with its process group in run.pid (seed 1 pgid 2846731 ... seed 8 2853683), nice 15. gen/ md5
  (cat gen/*.py gen/*.json) 6fd67243396c. campaign.sh's first summary was written early (launch.sh returns at once);
  the script now waits on each seed's process group, and build/rc3/c1.txt was removed. When the seeds end, rank them
  with `python3 build/rc3/c1_rank.py` (nets in pieces from each tree's build/route_report.json), then run the gates on
  the best seed's hardware/DroneChirp-TXR.kicad_pcb (tools/rc3/gates_planned.sh BOARD TAG: sim/pi with RC3's loads,
  checks.py, the JLC rules, DRC; plus heater_tj.sh and pair_skew --gate).
- **The owner's silk request (via the coordinator; for the silk pass after closure, not before):** the board's identity
  wherever there is room, in this order: (1) the release date YYYY-MM-DD (or YYYY-MM), stamped by the generator from the
  release build's date, no "rev"/"RC3" needed beside it; (2) "DroneChirp-TXR"; (3) "Jason Gallicchio";
  (4) "github.com/gallicchio/DroneChirp-TXR" (not with the bare name repeated beside it); the licence line only if room
  remains. Places: the top near the slots beside the four SMA jacks, the back (plenty of room), other empty places.
  Move, shrink or drop passive reference labels to make room; vias through the text are fine if readable; the RF jack
  labels (function, IN/OUT, limits) rank above this and stay. gen/silk.py's identity block (Pod agent 8's) takes this
  order and these places, the board name from gen/board_info so the ECP5 reuses it; push silk.py if it is shared. On
  the back the text may turn 90 degrees to run along the long axis, whichever orientation fits the full lines readably.
- **Next:** the campaign's best seed (fewest nets in pieces, then DRC); closure by rip-and-rework, 15 nets a step; the stitch step
  (the lanes' 6 return-via and item-12 findings); the U501 +5V branch wider (the router's 0.3/0.2 fallback: a planned
  branch if the PDN still misses); the layer ladder and stack-up block; silk; checks.py --compare; the release.
### Pod layout agent 10's state (2026-12-01, from about 18:58; kept current)

- **Task:** RC3's build, taken over from Pod layout agent 9 (its state below; it stopped at 19:00 with no hand-back).
- **RC2.1 still reproduces byte for byte from today's tree** (checked after each of my gen/ edits):
  - `tools/podfix/lineage_regen.sh` (every step tree rebuilds);
  - `build/rc3/repro/repro.sh` (steps 11, 12, 15 and 17 rerun with today's gen/ and tools/: 3cac32953ff6,
    484ce68c7fda, 73337219581d, 750ab94f9d44).
- **Step 0 (the baseline, base0):** today's gen/ is RC2's last tree (9c7918523cef) in every planned-copper function.
  It differs only in the RC3-switched blocks, the DIFF class and the sheet. But RC2.1's routed copper is not that
  plan:
  - `tools/rc3/plan_in.py base0 RC2.1` finds 184 non-rail planned items in the kept boxes that RC2.1 does not have
    (build/rc3/base0chk/plan_in.txt);
  - they are fan-out stubs re-routed by the lineage, P27's tuned legs, GND vias moved by the post-passes, and P30 items
    up to 0.08 mm off;
  - so "laid by the same code" cannot by itself give bank_diff 0. The final bank_diff RC3 against RC2.1 decides, and
    each changed box goes to S6.
- **The netlist:** build/rc3/frozen_hw_rc3_2 (Schematic agent 3; 871 parts: list N rows 2, 3, 7, 9, 10, 11 (part),
  12, 13, the pulls).
- **The placement:** tools/rc3/placement_rc3_2a.json (fc3804ac0c72; `tools/rc3/make_placement.sh 2 2a`). It is
  RC2.1's, with:
  - D7: REF IN at x 33 and PPS IN at x 47, their bridges with them (gen/outline.py under rev.RC3), their front parts
    shifted with them;
  - J901 1 mm north;
  - T2's heater layout A (gen/rc3_place.HEAT and SENSORS);
  - rc3_2's 47 new parts, each placed at the pad it serves (gen/rc3_place.NEAR);
  - the larger packages placed again.
  No overlaps.
- **The supply plan:** gen/rc3_supply.py (rows laid by routes.revb_copper under rev.RC3):
  - the four drain pours, about 120-132 mm2 each;
  - +2V5_CML's F.Cu feed from R496 to the lane-1 bridge, with three vias into the In2 piece, which now starts at
    y 22.8.
- **First planned-board figures** (r1: rc3_1, placement 1a, the router's rails; tools/rc3/fill_planned.sh then
  sim/pi/dc.py; build/pi/dc_pod_rc3_r1.log), against RC2.1:

  | rail | r1 | RC2.1 | limit |
  |---|---|---|---|
  | +2V5_CML | 52.8 mV (2.06 %) | 94.2 mV (3.7 %) | 1 % |
  | +3V3_PLL | 23.1 mV (0.70 %) | 71.3 mV | 1 % |
  | +3V3_RF | 18.9 mV (0.57 %) | 37.1 mV | 1 % |
  | +3V3 | 143 mV (4.3 %), **FAIL** | 31.9 mV | 3 % |
  | IPC-2152 failures | 6 (+3V3 and +5V) | 0 | 0 |

  The +3V3 and +5V trunks at the cold end were left to the router. They become supply rows next.
- **Later the same evening (to about 20:00):**
  - **Netlists:** rc3_3 (the converters, NTCs, Kelvin taps), rc3_4 (BUK98150 pass devices, the high-side switches
    U516/U517, +5V_HEAT, +3V3_HTR, NT401) and rc3_5 (37 nH L2104/L3104, the ladders' 0.1 % 16.9 k) are frozen.
    **rc3_5 is complete for list N; build from it.**
  - **Placement:** placement_rc3_3a (b7955d88d1c9) is a DRAFT. U416 sits north of U201 in lane 0's TX path, five of its
    parts found no spot, and R457 went to (28, 124). The site of U416/U417 is open.
    - rc3_4's parts have no NEAR rows yet: U516/U517 where the feeds enter the heater area, C538-C541 at their pins,
      R553/R554, and NT401 on J1.40.
  - **J901's 1 mm north is withdrawn.** Its tabs need 12.94 mm in the 12.0 mm band between the edge and the slot. It
    needs another site or turn (open).
  - **N12:** C289/C389 now go at the Q strings' rail ends L288.1/L388.1. C286/C386 already serve L291/L391
    (checks.py spare_caps). The coordinator's wording had them the other way round: to confirm.
  - **The supply rows' vias** are at the trunk class 0.60/0.30 (audit item 17's shared rule). Each lays without a
    refusal on placement 2b (build/rc3/runs/plan_t3).
  - **RC2.1's release went to 53232b995404 at 19:49** (Pod release agent 2: values only, 37 nH and R418's LCSC).
    build/rc3/repro/repro.sh now pins step 12 to HEAD's netlist.
  - **tools/rc3/checks.py is finished** (RC3 checks helper 2): 24 rules, 24 planted-fault proofs
    (tools/rc3/checks_proof.py) and `--compare A B`. RC2.1 gives 20 FAIL and 4 info. RC3_PLAN section 9 maps the 74
    audit rows.
- **r3, the first planned board with supply rows** (rc3_2, placement 2b, seed 1; build/rc3/planned/r3, 02a8cea2e19c;
  build/rc3/gates/planned_r3.txt, tj_r3.txt; build/pi/*_pod_rc3_r3.log):

  | gate | r3 | RC2.1 |
  |---|---|---|
  | +2V5_CML copper | **0.995 %, PASS, no waiver** | 3.7 %, waived |
  | +3V3_PLL / +3V3_RF | 0.86 % / 0.45 %, PASS | 2.2 % / 1.1 %, waived |
  | +3V3 | 1.77 %, PASS | 0.97 % |
  | +5V | **3.43 %, FAIL; 3 IPC-2152 failures**; +5V in pieces | 1.18 % |
  | cavities | 0 flagged | 0 flagged |
  | heater Tj, two lines | PASS (pours 114-132 mm2) | (one line) |
  | checks.py | PASS: jack_spacing 14.0, drain_pour, cp_ground, drain_guard | 20 FAIL |

  checks.py FAILs on r3 are expected on a planned board: decoupling 28 pins over 3 mm (RC2.1 36), via_in_pad 1 (12),
  sma_legs 1 (4), tp_ground 10 (23), spare_caps 2 (4). The pulldowns FAIL only because checks read hardware/'s
  netlist. pad_to_slot is 0.00 mm because 2b still had J901 north; the move is now withdrawn.
- **From 20:20 (carrying on at the coordinator's request):**
  - **Rulings:**
    - J901 stays at its RC2.1 spot, with B13 accepted at 0.38 mm. checks.py pad_to_slot now allows edge-mounted
      connector tabs (J406, J901, J902) 0.35 mm, and the proof is redone.
    - N12 is confirmed.
    - DC test-point ground reach is 10 mm.
    - Decoupling is gated at 3 mm and reported at 1 or 2 mm.
  - **The heater bus** (gen/routes.HEAT_BUS: +5V, +5V_HEAT, +3V3_HEAT, +3V3_HTR) is laid with the rails at 1.0, 0.8 or
    0.6 mm. It is router-laid, not yet a hand-drawn row.
  - **Placement 5b** (1584ef1001cf) is on rc3_5, with all 906 parts placed:
    - the switches U516/U517 in the centre column at the string tops;
    - the converters on B under the row;
    - the NEAR parts kept off the supply rows and B.Cu tracks.
  - **r4** (rc3_5, 5b, seed 1, the rails; build/rc3/planned/r4, 0914d3e175de):
    - **In pieces:** +3V3, +3V3_RF and +5V. At 1.0-0.6 mm the router could not route the heater bus.
    - **dc.py:** +2V5_CML 0.967 %, +3V3_PLL 0.649 %, +3V3_RF 0.487 % and +2V8_GNSS all PASS.
    - **+3V3 and +5V are NOT SOLVED.** sim/pi/cases_pod.py's load table is RC2.1's: U501.4 is now on +5V, and R511.2
      on +3V3_HTR. It needs RC3's loads, for U516/U517 and the four strings. sim/ is shared: push with parity_check.
    - **The rest of the gates** (pdn, cavity, checks, DRC, Tj) finish on their own into build/rc3/gates/planned_r4.txt
      and tj_r4.txt (build/rc3/r4_gates.sh).
  - **The owner's guidance (20:35):**
    - one helper at a time; RC2.1 will not be produced, so it is history and needs no re-proof;
    - via in pad is allowed (checks.py lists it for the order);
    - JLCPCB's multilayer guide's checks are to be added to checks.py: 3W and 4-5W, stitching at lambda/10 (3-4 mm) near
      fast nets and 6 mm elsewhere, acid traps, aspect ratio 10:1 and annular rings, plane reference and split
      crossings;
    - TG170.
  - **The NTC:** no net tie (the coordinator). TH201/TH301 stay on B, pads as close to the exposed pad's via field as
    the copper rules allow.
  - **rc3_6 is coming:** U101 DNP, R143/R144 fitted, a six-part re-bias network for REF_MON, and J101's value.
- **Next (for whoever continues):**
  0'. **Planned rows for the heater bus (the router failed it in r4), and RC3's load table in sim/pi/cases_pod.py.**
  1. **The +5V heater bus as a supply row:** R497 to U516 (the high-side switch) to +5V_HEAT through the centre bridge
     to the three 5 V strings. Use power class, 1.5 A, and trunk vias at 0.60/0.30. Hold 0.5 mm off every drain pour.
     Then do +3V3_HEAT/+3V3_HTR: NT401 at J1.40 to U517 to R511.2.
  2. Build the planned board on rc3_5 with tools/rc3/placement_rc3_5a.json (851231d98ff6), plus the lanes helper's
     gen/rc3_lanes.json. Converters U416/U417 sit on B under the row. Q504 is turned 90° at (5.5, 56.0) for CLK_Q0's
     via pair; T2 is re-scoring that. C445, C444 and R457 still found no spot at their converter pins.
  3. The +2V5_CML regulator corner: ISNS_CML from U406 pins 9-10 to C418/C482/R496 as F.Cu pour, and SNS_CML on its
     own line to R481 at U103.
  4. Then the rest of section 5: fan-outs, slow-net lanes, one campaign, closure, and checks.py --compare against
     RC2.1.
  0. **First, two placement collisions on rc3_5/5a.** The planned-rows test (DRONECHIRP_STOP_AFTER_PLAN, about 2 min)
     refuses two things:
     - +3V3's trunk on F.Cu under U517, which NEAR put beside NT401;
     - TX0_N's B.Cu escape under C539.
     The placer's planned_keep holds neither gen/rc3_supply.py's rows nor any B.Cu track (revb_plan.keepouts takes
     F.Cu tracks only). Add both in placement.py's RC3 block, or re-site U517 off x 47-52, y 2-12. Q504's pour now runs
     to x 3.0 (T2: 17.6 K/W, fault 141.1 C).
- **Helpers:**
  - RC3 lanes helper 2: the ECP5's planned lanes and trombone ported into live gen/ behind the switch, gen/rc3_lanes.json;
  - RC3 checks helper 2: tools/rc3/checks.py's planted-fault proofs and missing rules, and the audit's 74 rows mapped to
    gates in RC3_PLAN section 9.
- **New tools:**
  - tools/rc3/plan_in.py (a planned board's copper inside a routed one, by box);
  - tools/rc3/fill_planned.sh (a stopped board filled with its run's own rules);
  - tools/rc3/plot_nets.py (nets' copper by layer; docs/images/rc3/).

### RC3 lanes helper 2's state (2026-12-01, from about 19:05; kept current)

- **Task:** [RC3_PLAN.md](RC3_PLAN.md) section 5 step 2, for Pod layout agent 10. It ports the ECP5's planned lanes
  and lane match into the pod's gen/, behind gen/rev.py's RC3 switch, then writes and proves gen/rc3_lanes.json.
- **Code (inert on RC2.1):**
  - gen/lanes.py: the lane pass, the lane server, and the table keys "in4", "close", "in3_clear", "reserve" and
    "skip";
  - gen/pairs.py: route_coupled's corridor= and w_layers=, and corridor_keep's "close";
  - gen/tune.py: lane_match, called first in match() under RC3;
  - two lines in gen/routes.py's plan_and_route, after launch_keepout.
- **RC2.1 still reproduces (20:12):** lineage_regen 9/9 "rebuilds"; repro.sh steps 11, 12, 15 and 17 OK.
- **Table:** gen/rc3_lanes.json (32871c213906). Its key pads are the same on placements 5a and 6a.
  - Laid: TX0, TX1, RX1, RX0, LOOP0, LOOP1, CLK_Q0, CLK_Q2.
  - Left to the old flow, each with its reason in the table: REFCLK, P2C_CLK, INJ0, INJ1.
- **Proofs** (lanes2_p4, 5a, the table before its last fixes):
  - lane match 0.1 ps after TX0's trombone (8.8 ps before), PASS;
  - gnss-keepout clean;
  - the pair_planes, return-via and item-12 failures there were fixed in the final table (32871c213906).
- **Running:** lanes2_p7 (pgid 2776035), the final planned build on rc3_6 / 6a. Measure it with
  build/rc3/lanes2/work/measure_all.sh.

### Pod layout agent 9's state (2026-12-01, from about 18:22; kept current)

- **Task:** release candidate 3, a pass through the generator with a full re-route
  ([RC3_PLAN.md](RC3_PLAN.md); review/DECISIONS.md "The pod's RC3"). hardware/ keeps RC2.1; RC3 builds under
  build/rc3/.
- **Job 1, the plan: written 18:34, accepted by the coordinator as written (D1-D10).** Its answers are in
  RC3_PLAN.md section 8: R418 16.7 k; no ferrites between the channels' rails; 1.5 ohm heater strings with group 1
  on 3.3 V; BSP295 pass devices with drain pours of 120 mm2 or more and a two-line Tj gate on the planned board;
  the feed strings' bypass at their rail ends (item 15 corrected).
- **Job 2, the build, step 0 and step 1 under way.**
  - **How an RC3 build runs.** `tools/rc3/launch.sh NAME HW=build/rc3/frozen_hw_rc3_N PLACEMENT=tools/rc3/
    placement_rc3_TAG.json DRONECHIRP_REV=rc3 [VAR=VALUE ...] -- python3 gen/board.py [--planned]` makes a frozen
    code tree build/rc3/runs/NAME/ (copies of gen/, tools/ and sim/'s code, the netlist set as its hardware/) and runs
    there; nothing touches the main tree's hardware/. run.pid holds the process-group id: stop with
    `kill -- -$(cat build/rc3/runs/NAME/run.pid)`. INPUTS.txt and code_md5.txt name what went in.
  - **The revision switch:** gen/rev.py (`DRONECHIRP_REV=rc3`). Without it gen/ still makes RC2.1's geometry from
    RC2.1's netlist. RC3's changes stand behind it: gen/rc3_place.py (the placement table), gen/routes.py's
    +2V5_CML plane and rails-before-signals order, gen/board_info.py's sheet revision.
  - **The netlist:** build/rc3/frozen_hw_rc3_1 (`python3 gen/schematic.py --rc3 1`; the arm line only: 830 parts).
    Schematic agent 3 builds rc3_2 onward (list N, RC3_PLAN.md section 6) and sends each delta.
  - **The placement:** `tools/rc3/make_placement.sh N TAG` writes tools/rc3/placement_rc3_TAG.json: RC2.1's
    placement held part for part (gen/placement.py Plan.pin_base on tools/podfix/lineage/placement_pw5.json), with
    gen/rc3_place.py's parts placed at the pads they serve (Plan.place_near). placement_rc3_1a.json (b03704be8a00):
    830 parts, 6 new, 0 moved.
  - **The planned-board gates:** `tools/rc3/gates_planned.sh BOARD TAG` on a build stopped by
    `DRONECHIRP_STOP_AFTER_RAILS=FILE` (sim/pi's dc, pdn, jitter and cavity; tools/rc3/checks.py; DRC).
- **Running (mine):**
  - build/rc3/runs/base0: the baseline, `gen/board.py --planned` on RC2.1's netlist and placement, to prove that
    today's gen/ lays RC2.1's planned copper in every kept box (tools/podfix/bank_diff.py).
  - build/rc3/runs/r1: the first RC3 build (rc3_1, placement 1a, seed 1), stopped after the rails, for the first
    dc.py figure on +2V5_CML's planned plane.
  - Two helpers: the checks helper (tools/rc3/checks.py: the audit's measurable rules, with RC2.1's numbers) and the
    lanes helper (the ECP5's planned lanes and lane-match trombone ported in its own copy,
    build/rc3/lanes_helper/gen/, with a first gen/rc3_lanes.json; its runs are build/rc3/runs/lanes_*).
- **Waiting on:** Thermal agent T1 (RC3's heater re-rank, the drain-pour sites scored: my candidates are in
  CLAUDE_CODE_CHAT.md); Schematic agent 3 (rc3_2); Layout agent 11's helpers (the fast-via rule, the supply-plan
  table: both "wait").
- **Next:** bank_diff on base0; dc.py on r1; fold the lanes helper's code into live gen/; the regulators' row
  re-planned (each TPS7A94 turned so OUT faces its shunt and the bridge, its output capacitor at the pins);
  the pass devices' pours; the jacks' and J901's moves; decoupling at its pins.
- **Tracked files of mine so far:** docs/RC3_PLAN.md; gen/rev.py, gen/rc3_place.py; edits behind the switch in
  gen/placement.py, gen/routes.py, gen/board_info.py; tools/rc3/ (launch.sh, make_placement.sh, gates_planned.sh,
  ffrow_study.py, placement_rc3_1a.json). After any change to gen/, tools/podfix/lineage_regen.sh must be rerun
  before RC2.1's recipe is used again (not yet rerun today).

### Pod release agent 2's state (2026-12-01, from about 19:00; kept current)

- **RC2.1's release is built (19:58)** in mfg/release/, from hardware/'s board **53232b995404**, at a green parity
  reading. Every gate passes, and each has a planted-fault proof on record (hardware/checks/gate_proofs.txt). The run is
  build/rel2/release.sh; its log is build/rel2/log/release.log.
- **Changes since the freeze (values and fields only; the copper and all 13 Gerbers as 750ab94f9d44's):**
  - L2104/L3104 37 nH, LQW18AN37NG80D C2050434 (S6's single change; build/as_laid_fit.json, build/filter_rows_revb.json);
  - R418 TNPW040217K2BEED C2075320.
  - The netlist differs from HEAD's in those three parts' fields only. build/rel2/netlist_expected_rc21.net is the
    reference the release script compares against.
- **The tooling** (pushed; shared): mfg/make_release.py, mfg/fab_notes.py, mfg/cost_estimate.py, mfg/gate_proofs.py.
  Filled and capped vias, a panel request with its drawing, cost columns for 1/2/5/20 boards, the proof check.
- **To rerun:** `bash build/rel2/release.sh`. If a gate's checker has changed, first `python3 mfg/gate_proofs.py GATE`.
- **Running jobs (mine):** none.

### Pod agent 8's state (2026-12-01, from about 16:40; kept current)

- **Tasks:** (1) the PCB's sheet; (2) the audit against ~/OpticsPCBs/CLAUDE_PCB.md (docs/CLAUDE_PCB_AUDIT.md); (3) the
  README; (4) RC2.1's release (mfg/make_release.py), which the coordinator has put ahead of the README.
- **Job 1, the sheet: done (17:40).** hardware/DroneChirp-TXR.kicad_pcb is RC2.1 on **a 140 x 225 mm User sheet that
  hugs it, the outline's corner at (30, 15)**, title block filled below the board; md5 **73337219581d** (frozen copy
  and FREEZE.txt in build/podfix/rc2_1_sheet/). It was at (25, 25) on A4 landscape, no title block (484ce68c7fda,
  build/podfix/rc2_1/). Recipe row 15.
  - **First on A4 portrait (17:13, b1806cf13921), then on the hugging sheet (17:38):** the coordinator's rule, after
    the owner's "the correct size". The rule is tools/board_frame.hug_sheet (under the recipe).
  - **The constant:** gen/board_info.SHEET (paper, size, rule, origin, title block); ORIGIN is its origin.
    gen/board.py writes a new board with it. The size and origin are the rule's numbers, written out because the
    generator needs them before it has a board; `tools/translate_board.py --check BOARD`, `--sheet` and pcb_check
    compare them with the rule on the board as it is.
  - **The tools:** tools/translate_board.py (the move, `--hug`, `--sheet`, `--fit`, `--check`, `--verify`) and
    tools/board_frame.py (the one place that knows where a file's board is). Both are generic and pushed to
    DroneChirp-ECP5, whose sheet by the same rule is 140 x 305 mm with the corner at (30, 17).
  - **Nothing else changed** (`tools/podfix/sheet_verify.sh build/podfix/rc2_1/... hardware/... TAG`, nine checks,
    all pass):
    - `translate_board.py --verify`: 824 footprints, 9730 tracks, 2313 vias and 321219 zone points each moved by
      exactly (+5, -10) mm; no other token differs but the page and the title block.
    - DRC 0/0/0 through parity.sh, against the committed sheets and against today's redrawn ones.
    - pair_skew 27/27; the table is identical to RC2.1's.
    - make_release's exports (from the drill/place origin, which moved with the board): no line of the 13 Gerbers, the
      2 drill files or the 782-row placement list differs but the date and revision headers. Exported in page
      coordinates, all 180576 points of F.Cu, B.Cu and the outline are off by exactly (+5, +10) mm (y up).
    - close4_dump, heater_tj_dump, bridge_copper and sim/pi/extract.py read the two boards byte-identically; bank_diff
      over the whole board: 0 of 12033 items and 0.00 mm2 of fill differ.
    - sim/em_region's GNSS lane 0 model (339 x 346 x 66 cells): the geometry XML is byte-identical, 6022683 bytes.
  - **The frame conversions, at one place** (tools/board_frame.py; the three frames are under the recipe):
    - sim/extract_rf.load, sim/em_region's second pad reader, sim/em_lib/board_geom, sim/em_stubs/section_em and
      tools/launch_check read a board's text through `board_frame.parse`: the design frame, to the bit;
    - tools/podfix (close4_apply, close4_dump, heater_pours, heater_q501_move, heater_tj_dump, bank_diff,
      bridge_copper, dropped) and sim/pi/extract.py open it with `board_frame.load` and save with `board_frame.save`;
    - gen/board.py (`--rework`, `--refill`), postfix.py and join_pass.py refuse a board that isn't at ORIGIN;
    - tools/pcb_check.py prints positions from the file's own origin and fails if the drill/place origin isn't the
      outline's bottom-left corner, or if hardware/'s board isn't at ORIGIN; tools/readme_figures.py likewise.
    - Checked old code on RC2.1 against new code on the moved board, byte for byte: close4's geometry dump, the heater
      Tj dump, bridge_copper, rv_classes, the PI extraction, launch_check's launches.json. bank_diff across the two
      pages: 0 items and 0.00 mm2 of fill differ. mech/ reads the placement, not the board: unaffected.
  - **Found on the way:**
    - mech/check_cover.txt was RC1's (820 parts). Rerun on build/placement.json (824): it passes; the file is updated.
    - sim/pair_skew.py with no `--board` measured build/tx_path_12g_board.kicad_pcb, a copy of 2026-11-25, and failed
      17 rows. S5 changed its default to hardware/'s board at 17:32.
    - tools/label_check.py was CostasLink's check and imported a gen/label_rows.py that neither DroneChirp repo has.
      Rewritten (17:40) to check each RF jack's two lines (gen/silk.py's LABELS) on the written board; pushed. On
      RC2.1: 16 RF jacks, 32 of 32 lines printed, each within 0.38 mm of its own jack, 0 failures. Its notes: 11
      labels are under the cover (the nine test points and both GNSS IN jacks), and the rows are not laid alike.
    - hardware/DroneChirp-TXR.kicad_pro was rewritten by KiCad on 2026-12-01 16:30 (56ee2c2ff96d: its classes in
      another order, KiCad's defaults added; the patterns and values are RC2.1's 98e12f8722fe). Left as it is.
- **Job 4, the release: built (17:50).** mfg/release/ holds RC2.1's files, made from hardware/'s board
  (73337219581d) at a green parity reading, with the netlist IDENTICAL to the committed one, pcb_check 0/0/0 and the
  lineage regenerated just before. Recipe row 16.
  - 160 BOM lines; 782 placements, of which the preview check lands 734 on their pads (535 top, 199 bottom), 0 wrong,
    48 unchecked (no land drawing or no code); 104 carry a predicted rotation; 4 part numbers have no JLCPCB drawing.
  - The released Gerbers and drill files equal the frozen RC2.1's exports to the line, but for the date and revision
    headers. pair_skew 27/27 (PAIR_SKEW.txt; its new lane-match row reports 45.2 ps, not gated).
  - mfg/release_blockers.md's parity line is out; RELEASE_NOTES.md lists six open items (R418's LCSC number, U412's
    stock in a cart, the four part numbers to confirm in the preview, the consigned parts, the hand-fitted cans, the
    refit filter values).
- **Job 3, the README: done (18:05).** README.md is a first page of 100 lines (it was 342): what and why, the renders
  of the board and the cover, a ten-row specification table with an empty measured column, four captioned figures,
  the status, links, the credit, the licence, the contact last. Everything it carried is in docs/DETAILS.md, moved
  whole with its links rewritten (68, all resolving) and brought up to date: the release, the routing row's new md5,
  the cover check's 824 parts, and the stability row marked under revision (review finding A3).
  - tools/doc_check_config.py: the README's four claims follow the text to docs/DETAILS.md, and the new README has
    four of its own (size and parts, the clock, the power, the cost). doc_check: 21 claims, 42 matches, 0 stale.
  - tools/parity_manifest.json has a forked rule for docs/DETAILS.md (pushed).
- **A9 (review A): done.** docs/gnss_timing/FRONTEND.md no longer names a 0 ohm bypass of LNA4.
- **Job 2, the audit: read, being assembled (18:30).** Three readers went through all 6,837 lines of CLAUDE_PCB.md and
  wrote 631 rows (build/pod8/audit/rows_A.md, rows_B.md, rows_C.md): 263 done, 286 open, 82 that cannot apply.
  - **The finding that matters most:** a board fresh from assembly turns heaters on. HEAT2_SET and HEAT3_SET are on
    PA9 and PA10, the ROM bootloader's USART1 (AN2606 Rev 71, Table 108, now in datasheets/), with no pull-down, and a
    blank STM32G0 runs that bootloader. First power on RC2.1 is therefore 3.3 V alone (the pMCU, the TMP117s and the
    gates are on +3V3; the heaters only on +5V): mfg/release_blockers.md, docs/INTERFACES.md 3.5, docs/BRINGUP.md.
  - **The coordinator's decision:** RC3 is a pass through the generator with a full re-route (docs/review/DECISIONS.md,
    18 items); Pod layout agent 9 builds it under build/rc3/. hardware/ keeps RC2.1.
  - **In flight:** a fourth reader gives each open row its disposition (build/pod8/audit/dispositions.json);
    build/pod8/audit/assemble.py then writes docs/CLAUDE_PCB_AUDIT.md from head.md and the rows.
  - **Fixers at work (their results are not in until each reports):** release tooling (mfg/fab_notes.py, the order
    form, one BOM line per LCSC code, the gates the release never called; tested in build/pod8/reltest/); an add-only
    silkscreen pass (the board's name, revision, date and licence, four connector names, the LEDs, the test pads;
    proven in build/pod8/silk/ before it is installed); docs/BRINGUP.md as one ordered list (A8).
  - **Fixed by me so far:** tools/detour_check.py (ISNS_RF is not an RF net); design_reviews/README.md;
    docs/INTERFACES.md 3.5; firmware/README.md (the bootloader's address 0x51, and no first flash through it);
    the README's table (targets and sources), gallery (a schematic sheet and a field solve) and cover mass (63.9 g).
  - **The silkscreen pass is installed (18:50):** hardware/'s board is 750ab94f9d44, step 15's board plus 18 texts and
    nothing else (recipe row 17; frozen in build/podfix/rc2_1_silk/). pcb_check 0/0/0, label_check 32 of 32, the sheet
    check the same.
  - **docs/CLAUDE_PCB_AUDIT.md is assembled** (build/pod8/audit/assemble.py --write): 631 rows; the RC3 rows under the
    coordinator's 18 items, his decisions on the 12 undecided rows in decided.json.
  - **Then:** the release-tooling fixer's last additions (the panel request and its drawing, filled and capped vias,
    the cost columns, a planted fault for each gate), lineage_regen, and the release at a green parity reading with
    the final sheets. S6 may send a fitted value that changes the BOM; the release is rerun once if so.
- **A9 and T1's figures: done.** docs/gnss_timing/FRONTEND.md; the README's level row and docs/DETAILS.md's
  stability, temperature and power-rail rows.
- **Running jobs (mine):** none.

### Pod fix agent 7's state (2026-11-27, from about 16:45; kept current)

- **Task: RC2.1,** RC2 with the heater pass transistors fixed (the coordinator's decisions on build/podrel/heater/):
  - R_B 100 -> 47 ohm on R504/R515/R526/R540 (gen/sch_heat.py, then --sync-values), with the loop's phase margin;
  - a B.Cu collector pour under each of Q501-Q504, each giving Tj <= 125 C in the hot-day bound at 5.5 V;
  - then the gates, bank_diff against RC2, the freeze, and the Tj check as a standing tool in tools/podfix/.
- **Base:** hardware/DroneChirp-TXR.kicad_pcb as released (RC2 synced, md5 731f069a0b3e), copied with its .kicad_pro
  and .kicad_dru to build/podfix/rc21/src/.
- **R_B 47 ohm (done, 16:50):** gen/sch_heat.py "R 47" (C25118; gen/parts.py's note), tools/pin_audit_config.py's
  comment; gen/schematic.py, tools/sch_check.py: ERC 0; pin_audit PASS (tools/pin_audit.out identical but its header);
  net_check 69/69, 0 problems. The netlist differs only in R504/R515/R526/R540's value, LCSC and MPN. Loop
  (tools/podfix/heater_loop.py, DroneChirp-ECP5's loop_pm.py on the pod's 10 ohm string): phase margin 50-72 deg with
  47 ohm (59-72 with 100), no peaking; base drive at hFE 25 and 0.40 A 2.23-2.33 V (PASS; 3.08-3.18 V with 100 ohm).
  The board's four fields follow by --sync-values at the end (until then parity.sh shows their 4 LCSC/MPN mismatches).
- **The Tj gate, standing tools:** tools/podfix/heater_tj_dump.py BOARD DUMP.json (KiCad: each Q50x's pads and its
  collector's B.Cu copper: pads, tracks, zone fills), tools/podfix/heater_tj_plate.py V OUT.json (the plate, moved
  from build/podrel/heater/pod_tj.py), tools/podfix/heater_tj.py DUMP PLATE_5V0 PLATE_5V5 (theta from the board's own
  copper, q_local.py's three-sheet model; Tj steady and in the hot-day bounds; the gate: 125 C at 5.5 V, k 0.30). On
  RC2 it reproduces the Pod release agent's numbers (Q501 97.8 K/W against 100.5: it also counts R507.1's pad).
- **The pours (tools/podfix/heater_pours.py IN OUT [Q50x,..]):** B.Cu zones on Net-(Q50x-C), priority 3, 0.2 mm
  clearance and minimum width, pads joined solid, islands removed. First fill on RC2 (rc21/try1):
  - Q502: x 31.2-43.0, y 130.3-140.6 (east of the tab; above the SMA slot), 121.5 mm2: theta 32.7 K/W, 106.6 C;
  - Q503: x 55.9-63.4, y 131.0-140.6 (south and east of the tab; west of OUT B's fence vias at x 65.1, below
    SPI/ATTB_LE, east of PPS_3V3): theta 40.6 K/W, 109.8 C (at x1 64.2); no track or via displaced;
  - Q504: y 111.4-120.4 (south of the GND via row at y 110.8; bank A's bottom box ends at y 109.5), between SNS_SDA's
    diagonal and Net-(Q504-B): 75.2 mm2, theta 38.2 K/W, 113.1 C.
- **Q501 in place fails:** its tab is ringed within 0.2-1 mm by lane 1's fast vias (RX1, TX1, LOOP1, INJ1, P2C_CLK,
  CLK_Q2P, U103-Q2_N), their antipads, R505 and return vias. The largest fill there (rc21/try2) is 39 mm2: theta 55.8,
  134.1 C (k 0.54: 125.6 C). Needed: theta <= 42.6 K/W.
- **Coordinator (17:00): (a) as a study, a ballast as the fallback, (b) the last resort.**
  - (a): Q501 moved to the free B.Cu east of R508 (x 69.4-78.6, y 35.8-52.6; outside lane 1's window, 6 mm from J801),
    at (74.25, 42.0) rot 180 on B, tab west (tools/podfix/heater_q501_move.py; rc21/a1b).
    - Synthetic copper there gives theta 37.9 K/W and 122.3 C. The plate under it is 96.3 C, so it needs theta <= 41.8.
    - Thermal with Q501's heat there (rc21/study_b, RC2's bridges): P2f 4.32 ps worst (RC2 3.42), P3 4.27, P1 7.81,
      P2 7.54; loop 2 at its 2.0 W limit in prop wash at flight zone h +10 %.
    - close4 finds no path for either net: the collector from R507.1 (boxed in by TX1, HEAT1_I's trunk,
      P2C_CLK_N, CLK_Q2P's antipad and In2's +2V5_CML stem), and the base from its In3 route's end at (56.5, 66.8)
      (walled by In2's +2V5_CML band and In3's N-S lines). So (a) would mean R507 turned or moved, +3V3_RF's B.Cu
      diagonal moved and a 40-55 mm base route: a rework for RC3, not RC2.1.
  - The ballast does not fit: group 1 needs 1.816-1.860 W in prop wash, so I >= 0.372 A at 5.0 V and a ballast of at
    most about 1.6 ohm; P* at 5.5 V >= 0.60 W, and >= 129 C with the in-place pour.
- **Coordinator (17:25): (b), the in-place pour,** at least 0.4 mm off all fast copper and their antipads. Recorded in
  docs/THERMAL.md section 11, mfg/release_blockers.md ("Known for RC3": re-site Q501 in gen/) and docs/BRINGUP.md
  (the thermocouple check).
  - heater_pours.py carves Q501's box (x 53.4-66.4, y 50.6-60.0) 0.42 mm off every fast net's copper and every B.Cu
    rule area. Fast: close4's FAST_RE, the RF/DIFF classes, Net-(L3xx-Pad1).
    - A zone outline is saved as one polygon without holes, so there is one zone per carved piece that meets its own
      copper, holes fractured.
    - The fill is 45.9 mm2; the check prints that nothing fast and no antipad lies within 0.40 mm of it.
  - **Tj (k 0.30 / k 0.54), steady / 5.0 V bound / 5.5 V bound:**
    - Q501 114.3 / 125.8 / 136.9 C (106.9 / 118.3 / 127.7), theta 59.8 K/W. The 0.4 mm rule costs 2-3 C against the
      unrestricted 39 mm2 fill (112 / 123.5 / 134.1).
    - Q502 106.6, Q503 110.7, Q504 113.1 C in the 5.5 V bound.
- **RC2.1 FROZEN (17:50): build/podfix/rc2_1/DroneChirp-TXR.kicad_pcb, md5 484ce68c7fda** (read-only; .kicad_pro
  98e12f8722fe and .kicad_dru 96881cee38a6, hardware/'s; FREEZE.txt and bank_diff_rc2.txt beside it).
  - Also in hardware/: pcb_check DRC 0/0/0.
  - Recipe rows 11-13 above: heater_pours.py, then close4_apply --sync-values. Rebuilt twice from hardware/'s RC2, it
    came out byte-identical (the zones' uuids are seeded).
  - **Gates:**
    - DRC 0/0/0 with its own project (parity.sh);
    - pair_skew 27/27; --in2 and --gnss-keepout clean;
    - return vias as RC2's report, line for line (40, UNJOINED 7; rv_classes a 12 + 7 + 13, b 1 OSCinM);
    - loop_eye as RC2;
    - PI (pi_post.sh fix21, cavity included): DC, IPC, PDN and jitter identical to fix2; cavity 0 flagged in 11;
    - the bridges equal RC2's, so P2f 3.42 ps worst, 2.46 nominal;
    - the Tj gate as above.
  - **bank_diff against RC2** (--fills): no track, via or footprint changed on the whole board. Only B.Cu fills
    change:
    - lane 1's window: GND -27.7 mm2, Q501's pour +38.3 mm2, plus 7.7 mm2 just east at x 62-65;
    - Q502's region: x 31.2-43.0, y 130.3-140.6;
    - Q503's: x 55.9-63.4, y 131.0-140.6, which includes 23 mm2 at x 61-63.4 in the box round OUT B's output pad
      (B.Cu only, at least 1.5 mm from its fence vias);
    - Q504's: y 111.4-120.4.
    - Lane 0, banks A and B and OUT A are unchanged.
  - Fast copper within 1 mm of Q501's fill, all of it at least 0.4 mm away:
    - RX1_P/N (B.Cu legs and vias), TX1_P/N, P2C_CLK_N (B.Cu jog and vias), LOOP1_P, INJ1_P, G1_INJP;
    - Net-(L389-Pad1), CLK_Q2P and Net-(U103-Q2_N)'s vias.
    - Nothing fast lies within 1 mm of Q502-Q504's pours.
- **Running jobs (mine):** none.

### Pod release agent's state (2026-11-27, from about 11:00; kept current)

- **Task:** U412's part swap, then RC2's release steps (Pod fix agent 6's list below) once S2h passes.
- **U412 is the ADS7128IRTER (C2867992)** in place of the TLA2528IRTER (1 at JLCPCB against 4).
  - The two share TI's RTE0016C package, the pins but 12 (ALERT, left open) and the address table (ADDR open, 0x10).
  - The pod's firmware reads either part: make test, 16241 checks, 0 failures.
  - Changed: gen/pintables, symbols, parts, sch_telem; the schematic regenerated. ERC 0, pin_audit PASS, net_check 0.
  - U412's footprint and copper are unchanged. gen/board.py --sync-values renames pad 12's open net,
    unconnected-(U412-NC-Pad12) -> unconnected-(U412-ALERT-Pad12): KiCad's parity checks unconnected net names. It
    also no longer moves B-side parts' LCSC/MPN fields to F.Fab.
  - A scratch dry run of RC2 + sync gives a 4-line board diff and DRC 0/0/0 (synced md5 731f069a0b3e).
- **The net class gate (the coordinator's, before make_release):**
  - KiCad reads a "/regex/" netclass pattern as a literal, so Power, Power_5V and Heater had resolved to Default.
    Shown by DRC probe rules, one run per net.
  - gen/project.py now writes wildcards (+5V*, +3V3*, +2V5*, VIO; the heater strings Net-(R5??-Pad2), Net-(Q50?-C),
    */HEAT?_I), and every class resolves as meant.
  - No copper changes and no new DRC item: no .kicad_dru rule names those classes, and their clearance is Default's.
  - The release's .kicad_pro is RC2's, rewritten by gen/project.py; it differs only in the patterns.
- **DIFF bound no net up to RC2.** gen/routes.write_classes wrote "LO"; it now writes "DIFF" (18 nets, for RC3).
  - RC2's fills sit 0.2005 mm off its pairs. Zdiff changes by 1.3-9.0 ohm against the rule's 0.35 mm, toward 100
    ohm in every case.
  - The coordinator accepts RC2's pairs as laid. The RC3 notes are in mfg/release_blockers.md, "Known for RC3".
- **S2h's verdicts on RC2, every one a pass** (sim/PATH_MODEL.md 11.14.19):
  - P30 106.1 / 114.6 dB;
  - P29 at L1 +10.3 / +16.2 dB, at L5 +3.9 / +12.8 dB;
  - S2-3: bank A row A 13.2, bank B row A 9.0 and row B 5.6 dB;
  - the fast pairs at their coupled Zdiff (tightest, RX0's loopback eye, 1.6 dB); REFCLK 4.1 dB.
- **Released into hardware/ (13:20-13:45):** RC2's board and .kicad_pro, then gen/project.py, then --sync-values.
  - The board's md5 is 731f069a0b3e, the dry run's; the .kicad_pro is 98e12f8722fe.
  - pcb_check and parity.sh: DRC 0/0/0. pair_skew 27/27. doc_check 0 stale.
  - The README and PLAN.md carry RC2's numbers; BOARD_COMPARISON is pushed (in step).
  - lineage_regen.sh against gen/ ec4ad8f30a84 (with gen_rc2.patch for steps 7-8); the recipe has row 10.
- **The heater pass transistors fail the coordinator's gate** (build/podrel/heater/; DroneChirp-ECP5's THERMAL.md
  11.1-11.2 method):
  - **Tj:** at the worst linear point (0.568 W at 5.0 V, 0.688 W at 5.5 V), theta is 100-106 K/W as laid (the tab
    and its tracks only). Q501 is 121-137 C steady; the hot-day bound is 132-165 C, against 125.
  - **A 10 x 10 mm B.Cu collector pour** gives 84-102 C steady and at most 122 C in the bound. Its sites: Q502 free;
    Q503 by OUT B's pad; Q504 at bank A's edge; Q501 inside lane 1's GNSS window.
  - **Base drive at hFE 25:** 3.08-3.18 V needed against about 2.7-2.9 V from U501 on +3V3.
  - **The coordinator's decision: RC2.1**, with R_B 100 -> 47 ohm (a value change) and collector pours under
    Q501-Q504, shaped for Tj at or below 125 C in the hot-day bound at 5.5 V. Pod fix agent 7 does the layout pass,
    the gates, the freeze and the EM reruns its diff calls for.
  - **The release is held.** hardware/ stays the synced RC2 (731f069a0b3e) until then. The README's status, the stage
    rows, BOARD_COMPARISON (pushed) and release_blockers.md already say RC2.1.
- **RC2.1 released up to the parity gate (19:20-19:40), after S4's reruns passed:**
  - **S4's verdicts:** P30 lane 1 114.6 dB (as RC2). P29 lane 1 75.2 dB at L1 and 77.6 dB at L5 (+10.6; RC2 79.8: the
    TX1 P leg past Q501's pour). The circuits are as RC2, but RX1's eyes move 0.1 dB.
  - **hardware/ is RC2.1** (484ce68c7fda): --sync-values 0 changes; DRC 0/0/0; pair_skew 27/27.
  - **The heater gate, redone on RC2.1's copper:** Q502-Q504 at most 113 C in the 5.5 V bound. Q501 is 137 C there
    (accepted; RC3 re-sites it). The base drive passes with 47 ohm.
  - **Cost:** $1,844-1,989 (139 lines). BOM RC1 -> RC2.1: 25 added, 17 changed.
  - **Docs:**
    - the README's text and renders are RC2.1's; PLAN.md's cost line too; doc_check 0 stale;
    - BOARD_COMPARISON is pushed (in step);
    - the recipe has row 14; the lineage is regenerated against 29ef4e493a8b;
    - release_blockers.md has the RC2.1 line out and the parity line updated.
- **Paused until Tuesday 2026-12-01, 14:00** (the owner). **Tuesday's first step:** `mfg/make_release.py` with the RC2.1 label, once the owner's three pushes are done (tools/parity_check.py passing). The tested drafts, scripts and results are in build/podrel/.
- **make_release (the RC2.1 label) stops at its parity gate** on the owner's three files, SIMULATION_PLAN.md,
  cases_pod.py and sensors.c. mfg/release/ is still RC1's. Once tools/parity_check.py passes, run it again with
  `--label "rev B release candidate 2.1, 2026-11-27, awaiting Jason's review"`. Then:
  - point the README's status paragraph and its two stage rows at RC2.1's files in mfg/release/;
  - take release_blockers.md's parity line out.

### Pod fix agent 6's state (2026-11-27, from about 05:45; kept current)

- **Task:** RC2's post-pass (close4 on pw5b), the gates, the freeze (build/podfix/rc2/), S2h's corrected-model reruns,
  PI, and the release package. pw5 (8416fda8c126) is the fallback if pw5b fails its gates.
- **P30's early warning is in:** frz35 lane 0 on the corrected model gives 104.8 dB (old 105.1, spec 95). The VT copper
  stays as it is for RC2 (coordinator).
- **close4 dry runs on pw5 (8416fda8c126):** each on a copy WITH its .kicad_pro/.kicad_dru beside it (without them
  close4_apply's refill runs without the board's rules and leaves about 500 GND clearance errors).
  - c4dry_pw5/c4dry_pw5_all (agent 5's specs; no PRE/POST, as pw5 has U404.8 and L286 whole): S_RX_SEL closed in two
    legs (20.7 mm/2 vias + 65.7 mm/3 vias); S_FC_CTS closed (40.9 mm/4 vias); F9PB_SCL_C NO PATH.
    - DRC 5: S_FC_CTS 0.139 mm from J1.25 at J1.27's pocket corner (4), S_RX_SEL's waypoint via dangling (1).
  - **S_FC_CTS, fixed:** J1.27's exit laid exactly as PRE `--track B.Cu:42.32,9.6,42.015,9.1:0.15:S_FC_CTS --track
    B.Cu:42.015,9.1,42.025,8.475:0.15:S_FC_CTS` (0.166 mm from the GND via at (42.5, 9.0), the tightest), then close4:
    39.3 mm/4 vias, DRC 0 (c4dry_pw5_cts2). #margin=0.04 instead closes nothing (c4dry_pw5_cts).
  - **Tool fixes (tracked):** close4_apply.py leaves out a path's via whose copper meets it on one layer only;
    close4.py takes #margin=, #relaysoft=NET/NET and #relaybox= per spec.
  - **F9PB_SCL_C:** U906.2 (44.9, 21.3) to J902.3/D907/R920 (62-70, 12-26). With every wall kept, a flood fill of
    close4's free map finds the two sides never meet. The one way east is the neck between the tab's corner (65, 12)
    and U406/U410, which is full: S_TRIG, F9PB_PPS_IN, ISNS_PLL (0.4 mm, B/F at y 12.6), SNS_SCL/SDA's vias,
    +2V5_CML (B, y 13.3), three GND vias, In2's +3V3 pour.
    - With F9PB_PPS_IN soft, a path exists (21.5 mm, 2 vias, F/In2), but F9PB_PPS_IN then has no re-lay
      (c4dry_pw5_scl3).
    - The coordinator's order: (c) the nested re-lay (no rule change; go), then (b) move one neck GND via by up to
      0.5 mm (not a counted return via, still joining the fills, no new below-floor antipad), then (a) In4, at most
      2 mm, only with its word.
    - (c) on pw5 closes it (c4dry_pw5_scl4): F9PB_SCL_C 53.7 mm/3 vias with F9PB_PPS_IN soft, whose re-lay
      (#relaysoft=S_TRIG/SNS_SCL/SNS_SDA/S_F9PB_SCL/S_F9PB_SDA/F9PB_SDA_C/F9PB_READY/S_GNSS_EN/F9P_PPS_IN/S_PPS_F9P)
      ripped SNS_SCL in turn: F9PB_PPS_IN 21.5 + 13.9 mm, SNS_SCL 43.7 mm, S_REF_MON 6.2 mm re-laid. DRC 6 to clean:
      the ripped routes' dead ends (track_dangling 4, via_dangling 1) and SNS_SCL's In2 line 0.05 mm from J1's
      unplated peg (hole_clearance: close4_dump skipped unplated holes).
    - (b) alone: taking out any one of the three neck GND vias opens no path (flood fill). (a): In4 opens one, but the
      dry run's hop was 6 mm along y 12.5 (62.2-67.6), over the 2 mm limit.
  - **More tool fixes (tracked):** close4_dump.py records unplated holes as walls; close4_apply.py removes ripped items
    from one snapshot (removing while looking up crashed on a stale proxy) and prunes a ripped net's leftover dead ends
    and one-layer vias; tools/podfix/pocket_exit.py finds a pin pocket's exact two-segment exit (for PRE --track).
- **The whole post-pass on pw5 (c4dry_pw5_full, 06:20; DroneChirp-TXR.kicad_pcb md5 ae5161a2bf0b), the fallback:**
  DRC 0 violations / 0 unconnected / 0 parity; pair_skew 27/27; --in2 and --gnss-keepout clean; return vias 39 /
  UNJOINED 7 as pw5 (rv_classes a: 13 within 1.5 + 5 partner + 13 fail; b: OSCinM). Added copper is all outside the
  lane windows: S_RX_SEL 20.7 + 65.7 mm, S_FC_CTS 39.3 mm, F9PB_SCL_C 53.7 mm (F/In2/B, x 37.8-68, y 6-21.3); re-laid
  F9PB_PPS_IN 21.5 + 13.9 mm, SNS_SCL 48.5 mm (In2 in the tab), S_REF_MON 6.1 mm.
  - SPECS for pw5b: `S_RX_SEL@28,3,47,26%32,21,2 S_FC_CTS@3,3,48,26 F9PB_SCL_C@36,2,78,30~S_REF_MON,F9PB_PPS_IN#relaysoft=
    S_TRIG/SNS_SCL/SNS_SDA/S_F9PB_SCL/S_F9PB_SDA/F9PB_SDA_C/F9PB_READY/S_GNSS_EN/F9P_PPS_IN/S_PPS_F9P`; PRE: J1.27's
    exit from pocket_exit.py on pw5b's own dump; POST: none unless L286 breaks.
- **pw5b landed at 06:39** (build/podfix/runs/pw5b/hardware/DroneChirp-TXR.kicad_pcb, md5 c469637a7c7d; the router's
  pieces: the three + GND's grid view).
- **Running jobs (mine):** build/podfix/rc2post/run.sh pw5b (06:40; process group in build/podfix/rc2post/run.pid; stop
  `kill -TERM -$(cat build/podfix/rc2post/run.pid)`): pocket_exit on pw5b's dump, close4.sh with the specs above into
  rc2post/c4_pw5b/, then gates.sh (gate_c4_pw5b), rv_classes, loop_eye. Log rc2post/run_pw5b.log.
- **Coordinator's plan (06:45):** pw5b's PI is all clear (DC passes or waived, no IPC failure, no via over 1.0 A,
  every active PDN load passes); its gates give 1 clearance violation, CLK_S1_P's (42.0, 64.4)-(42.35, 64.4) 0.146 mm
  from CLK_S1_N (the widening pass's bug, fixed in gen/). So the run on pw5b is a dry run; the power helper's pw5c
  (about 07:50) should equal pw5b but for that segment (its diff confirms; anything else goes to the coordinator before
  use). The real post-pass runs on pw5c, and pw5c + close4 is frozen for S2h, so RC2 rebuilds from gen/ with no hand patch.
- **The pw5b dry run (rc2post/c4_pw5b, 06:49, md5 c8d459519f42):** S_FC_CTS 44.5 mm/4 vias and F9PB_SCL_C as on pw5;
  **S_RX_SEL NOT closed**: pw5b's new +5V F.Cu feed (0.4 mm, (32.2, 19.8)-(30.8, 21.2), via (32.2, 19.8)) crosses its
  F.Cu way west of the J1.17 waypoint; with SZG_SDA soft (c4dry_pw5b_rx) SZG_SDA has no re-lay. Told the coordinator
  (the power helper to move the feed in gen/, a pw5d). Gates otherwise: DRC 1 (CLK_S1, known) + S_RX_SEL; pair_skew
  27/27; --in2, keep-out clean; return vias 39 / UNJOINED 7; loop_eye as frz35.
- **The coordinator's thermal gate (07:00):** measure each slot bridge's copper per layer (tools/podfix/bridge_copper.py
  BOARD OUT.json), against sim/thermal.py's LANE/CENTRE/SMA_LINE; cut F/B GND fills over the bridges with no-fill rule
  areas if they sit there; rerun P2f (sim/thermal_timing.py --show placed --zone-h 3.84,3.84 --cap-total 7.5) with the
  real fractions (sim/thermal.py reads $THERMAL_BRIDGES=JSON[:nofill_fb]) against 4.6 ps, before S2h gets the board.
  - On pw5b + close4 (rc2post/bridges_c4_pw5b.json): GND fills cover F 0.21-0.77, In2 0.62-0.85, B 0.13-0.85 of the
    bridges against tables of 0.0-0.4; In1 0.82-0.92 (1.0 in the table). Asked: F/B and In2 too? gen/ or post-pass?
  - P2f (build/podfix/rc2post/thermal/p2f_*.log): tables 4.00 ps; as laid 10.43 ps (227 %); F/B fills cut 4.52 ps;
    F/In2/B cut 3.80 ps (gate 4.6). RC1's 4.00 rested on the tables.
  - **Coordinator (07:10): pw5d by the power helper,** one gen/ change: the +5V feed off S_RX_SEL's F.Cu way (keep box
    F x 30.0-34.0, y 20.5-21.8, its via off it on every layer) and the bridge no-fill: GND fills cut on F, In2 and B
    over every inner COLD/SMA bridge; In1 whole; tracks and lane 1's In2 supply pour kept; on OUT_A/OUT_B's SMA bridges
    F's GND kept within +-1.35 mm of the line (0.25 gap, the +-0.845 mm fence vias). No nested re-lay. Then on pw5d +
    close4: bridge_copper.py, P2f by tables / as laid / after.
- **pw5d (the power helper, 07:00):** gen/routes.py KEEP_CORRIDORS (S_RX_SEL's box: no new F.Cu centre line within
  0.65 mm, no new via within 0.375 mm) and bridge_cuts() (DRONECHIRP_BRIDGE_CUT, on by default: holes in the F/In2/B
  GND zones over the inner bridges, F kept +-1.35 mm round OUT_A/OUT_B; lane 1's In2 supply pour kept). Import gate
  runs/pwt5g; pw5d gated about 08:15-08:30.
- **Release prep done:** mfg/make_release.py (shared, pushed to DroneChirp-ECP5) lists mfg/release_blockers.md's "- "
  lines under "Not ready to order"; the pod's file names R418's unconfirmed LCSC number (TO_FETCH S1b). RC1's release
  files are copied to build/podfix/rc1_release/ for the BOM diff.
- **pw5d landed at 08:03** (build/podfix/runs/pw5d/hardware/DroneChirp-TXR.kicad_pcb, md5 3b05999633df). Its diff
  against pw5b (bank_diff.py): bank B unchanged; each lane window and the strip y 0-30 lose the GND vias that stood on
  the cold bridges ((14.88, 25.65), (17.38, 26.72), (34.62, 26.65), (36.3, 24.6), (38.0, 24.5), (40.88, 24.72),
  (44.0, 26.0); two new at (37.72, 22.81), (38.26, 24.1)) and +5V's feed moves off S_RX_SEL's way.
- **pw5d is RC2's base (coordinator, 08:10); the power helper handed back, so RC2 is mine from pw5d on.** Its gate
  (gate_pw5d, the power helper's): pair_skew 27/27, keep-out clean, 0 parity, 3 unconnected (close4's), 1 clearance
  (CLK_S1_P's jog at 0.2 mm, 0.146 from CLK_S1_N: postfix's drcfix puts it back to pol's 0.19, recipe step 7); PI clean;
  bridges as specified. Return vias 40: +1 for REFCLK_P (41.3, 25.2), and REFCLK_N (41.9, 25.8) beside it, both F.Cu <->
  In2 on the centre bridge: accepted by SIMULATION_PLAN 5's shared-reference rule (both layers reference In1).
- **The power stage's default (coordinator, 08:20: my call):** gen/routes.POWER_STAGE is now on by default
  (DRONECHIRP_POWER_STAGE=0 turns it off), so a clean-tree rebuild of RC2 cannot drop it; launch.sh's explicit =1 stays.
  Shown by two import tests from pol on gen/ 9c7918523cef: runs/pwt6a (=1 set) and runs/pwt6b (unset) give power_test
  boards identical to each other and to pw5d's own import gate runs/pwt5g (md5 d61ae6d19bb7 all three).
- **pw5d + postfix + close4 (build/podfix/rc2post/, 08:08-08:23; the log was clobbered by the stopped first run, so
  it is redone clean before the freeze):** postfix's drcfix puts CLK_S1_P back to 0.19 (DRC 0 violations); S_RX_SEL
  (25.6 + 64.8 mm) and S_FC_CTS (44.5 mm) close; **F9PB_SCL_C NOT closed**: pw5d's new GND vias (37.72, 22.81) and
  (38.26, 24.1) (the bridge vias' replacements) push S_RX_SEL's first leg down to (38.48, 24.68), the spot F9PB_PPS_IN's
  re-lay needs (38.83, 24.68). SCL first (c4dry_pw5d_ord) closes SCL but leaves S_RX_SEL with no path unless
  F9PB_PPS_IN is soft. Gates otherwise: pair_skew 27/27, --in2 and keep-out clean, 0 parity, return vias 40 (rv_classes
  a 12 + 7 ok, 13 fail; b 1 OSCinM; REFCLK_P/N's centre-bridge vias F.Cu <-> In2, accepted by SIMULATION_PLAN 5's
  shared-reference rule), loop_eye as frz35.
- **P2f on pw5d's bridges (rc2post/bridges_c4_pw5d.json; thermal/p2f_pw5d_aslaid.log):** 3.42 ps worst, 2.46 nominal
  (gate 4.6; tables 4.00, pw5b as laid 10.43). P1 10.48, P2 9.82, P3 6.74 ps worst. Bridges: F 0.10-0.19, In2
  0.10-0.14, B 0.10-0.16 (tracks only), In1 0.89-0.92.
- **The order fix:** c4dry_pw5d_v1 (S_RX_SEL first, walled off PPS_IN's band) leaves S_RX_SEL open; c4dry_pw5d_v3
  (F9PB_SCL_C first, then S_RX_SEL ~F9PB_PPS_IN, then S_FC_CTS) closes all three, DRC 0 items. rc2_post.sh now runs that
  order.
- **RC2's candidate: build/podfix/rc2fin/c4_pw5d/DroneChirp-TXR.kicad_pcb (md5 57b03e91a895; 08:53)** from
  `POSTFIX=1 tools/podfix/rc2_post.sh pw5d build/podfix/rc2fin` (log build/podfix/rc2fin_pw5d.log). Its copper equals
  the v3 dry run's item for item (bank_diff over the whole board: 0 only in either). postfix's output differs run to run
  only in the order of its six U712/U812 tie segments in the file, not in content.
  - F9PB_SCL_C 53.7 mm/3 vias (re-laid: S_REF_MON 6.2, F9PB_PPS_IN 21.1 + 13.9 + 0.4 mm, SNS_SCL 48.5 mm); S_RX_SEL
    20.0 + 64.7 mm, 5 vias; S_FC_CTS 44.5 mm/4 vias.
  - Gates: DRC 0 violations / 0 unconnected / 0 parity (no heater net open); pair_skew 27/27; --in2 and --gnss-keepout
    clean; return vias 40, UNJOINED 7: rv_classes a 12 within 1.5 + 7 partner + 13 fail (accepted by the cavity
    verdict, as frz35's), b 1 (OSCinM, a differential leg); REFCLK_P/N's centre-bridge vias (41.3, 25.2), (41.9, 25.8)
    are F.Cu <-> In2, accepted by SIMULATION_PLAN 5's shared-reference rule; loop_eye equals frz35's (lane 0 177 mV /
    175 ps, lane 1 187 mV / 200 ps).
- **FROZEN (09:01): build/podfix/rc2/DroneChirp-TXR.kicad_pcb, md5 57b03e91a895** (read-only; .kicad_pro ce0f806b6ffc,
  .kicad_dru 96881cee38a6; FREEZE.txt beside it). gen/ at the freeze 9c7918523cef.
  - PI (pi_post.sh fix2, build/pi/*_pod_fix2.log): DC +2V5_CML 3.675 %, +3V3_PLL 2.167 %, +3V3_RF 1.126 % WAIVED within
    their ceilings, the rest PASS; IPC ok; every active PDN load passes (the passive bias ports as pw5d's); jitter typ
    passes; cavity 0 flagged in 11.
  - P2f with its measured bridges 3.42 ps worst, 2.46 nominal (rc2fin/thermal/p2f_aslaid.log).
  - bank_diff against frz35 (rc2fin/bank_diff_frz35.txt): bank B's rows, switches and stitching unchanged; its +3V3 and
    +2V5_CML router lines widened (0.15 -> 0.3-1.0 mm, pol's lineage; RC2 = pol in bank B), so bank B exc. 2 is asked.
  - Sent to S2h (09:05): P30 both lanes (--nb7 U?10, VT decouplers as shorts), P29 both lanes (--nb7 U?01, DC blocks and
    C?07 at RF impedance), pair_skew/clock_paths, bank B exc. 2.
- **S2h (09:05):** RC2 frozen as build/podfix_s2h/RC2.kicad_pcb; --gnss-keepout 0; region_guard fits (the cold-bridge
  fill cut lies in the windows' north buffer, modelled as built); pair_skew 27/27 (lane 1's TX clock skew 0.0 ps);
  clock_paths worst margins TX clocks 9.8 / 8.9 dB, sampler clocks 9.1 / 9.1 dB (RC1 8.6 / 8.1, 9.0 / 9.2), receiver
  phase skew -4.0 / -8.9 ps. EM: P30 both lanes (about 09:45-10:00), then P29 both lanes (about 11:30), then bank B
  exc. 2. P29's DC blocks and C?07 (all 100 nF) go in as PEC shorts: --rl turns any R under 0.5 ohm into a short since
  C722's instability; the dropped 0.4 nH is j2.9-4.0 ohm at L5/L1, within about 0.1-0.3 dB.
- **Release prep (09:05-09:20), on a scratch copy of the tree:** gen/board.py --sync-values changes no value (R418 is
  already 17.2 k); make_release runs (with its parity gate skipped there only: tools/parity_check.py fails on shared
  files others own: docs/SIMULATION_PLAN.md, sim/PATH_MODEL.md, sim/pi/cases_pod.py newer here, firmware/src/sensors.c
  newer in the ECP5 repo). Fixed on the way (shared mfg/make_release.py, pushed): a part with no LCSC number was put
  with the parts fitted by hand ("no solder"); now gen/parts.py marks R 17.2k TF lcsc_pending and it goes on the BOM
  and the CPL as "LCSC PENDING RT0402BRD0717K2L"; mfg/release_blockers.md's R418 item heads "Not ready to order".
  BOM diff against RC1 (tools/podfix/bom_diff.py): 25 added, R418 16.9 k -> 17.2 k (pending), 11 values changed.
  The lineage patches are regenerated against gen/ 434ec2165fbb (gen_pw5d.patch is my two gen/ edits).
- **Done while S2h runs (09:15-09:30):** README renders of RC2 (tools/readme_figures.py --board build/podfix/rc2/...:
  pod_iso, pod_top, pod_bottom, closeup_legs_A (now RC2, not fin1), closeup_rows_A, closeup_out_A, closeup_gnss_A in
  docs/images/readme/); RC2's cost (mfg/cost_estimate.py, build/COST_ESTIMATE.md): $1,848-1,993 for 5 PCBs with 2
  assembled (+ two Brain-1s $880), $924-996 per assembled board; U412 TLA2528IRTER short at JLCPCB (1 in stock, 4
  needed), added to mfg/release_blockers.md; docs/BOARD_COMPARISON.md's pod column (cost, parts 824, P2f, order notes)
  refreshed, not yet pushed (its status rows wait for S2h).
- **Running jobs (mine):** none. **Pod fix agent 6 handed back at about 09:35**, with S2h's EM still running (its own
  jobs); the remaining release steps are listed under Next.
- **Coordinator (09:25) on the parity gate:** the pushes of docs/SIMULATION_PLAN.md, sim/pi/cases_pod.py and
  firmware/src/sensors.c were denied by the permission system for other agents, so they are NOT mine to push: they wait
  on the owner. sim/PATH_MODEL.md is S2h's to push. Everything else for the release is prepared on the scratch working
  copy (/tmp/claude-1000/.../scratchpad/rel/DroneChirp-TXR); mfg/release/ in the tree is published only after S2h
  passes and the owner has dealt with those three files.
- **Next:** S2h's verdicts -> (parity resolved) hardware/ gets RC2 (board + its .kicad_pro), --sync-values, pcb_check,
  make_release; README (renders running), BOARD_COMPARISON (--diff, --push), lineage regen again if gen/ moves.
 -> the full gates, bank_diff, PI with cavity ->
  freeze (build/podfix/rc2/) -> S2h -> release.

### Pod fix agent 5's state (2026-11-27, from about 00:30; kept current)

- **RC2's lineage now:** pol (pol35b + postfix) -> **pw5** (the pod power helper's power stage, from the main tree's
  netlist with the split sense: C480 1 uF, R481 100 ohm, +3V3_PLL at local sense, no SNS_PLL/C482/R483), started
  after about 03:15 -> Pod fix agent 5's post-pass (close4) -> gates -> freeze -> S2h -> PI -> release. pw4 (the same
  stage on the old netlist) ended its repair with 14 nets in pieces (SZG_SCL/SDA, S_F9PA_SCL, TX_EN_3V3, ISNS_CML,
  ISNS_RF, ISNS_3V3, SNS_CML, SNS_PLL, heater link Net-(R532-Pad2), my three). The coordinator's rule: more than two
  power or heater nets to post-route -> pw5. pw4 is gated for its list and PI only.
- **The post-pass, tools/podfix/close4.sh BOARD OUTDIR "SPECS" "PRE" [POST]** (all tracked; build/podfix/scripts/
  forwards):
  - PRE (close4_apply.py's edits, before the search): on pw4 it was --drop-net SNS_PLL --remove R482 --remove R483
    --swap R480=C480 --renet U404 --track F.Cu:46.4,17.0,46.4,16.5:0.4:ISNS_PLL --sync-values (parity 0 in a dry
    run). On pw5, which carries the new netlist, likely only the U404.8 stub, if gen/ hasn't laid it: check U404.8's
    copper first.
  - SPECS (close4.py; walls and options per spec):
    - `S_RX_SEL@28,3,47,26%32,21,2`: two legs; 0.025 mm steps out of J1.17's pocket (the 0.50 mm gap past S_TX_EN's
      via), then 0.05 mm steps round lane 0's west side;
    - `S_FC_CTS@3,3,48,26`;
    - `F9PB_SCL_C@36,2,78,30~S_REF_MON`: its way east runs through the U406 power area, so judge it on pw5's copper;
      lane 1's input band stays walled (coordinator);
    - SNS_CML variant A: `SNS_CML@0,0,80.05,78~<slow nets>!18,26,62,60|1,68.5,31.6,108.3|48.4,68.5,79,108.3#heat=2,
      heatin=1,heatsoft=400,heatpadsoft=1,heatx=35.6/-1/56/21.5,clrfast=0.5,layers=In2.Cu,keepfrom=<dump of the
      rework's imported.kicad_pcb>,w=1.6,maxexp=14e6,step=2,softc=20`. The slow nets: S_*, SZG_*, F9P* signals (not
      the _3V3 rails), R_GA, VIO, TX_EN_3V3, PPS_3V3, SNS_SCL/SDA. Report every heater crossing to the power helper.
  - POST: `--restore Net-(L286-Pad1)=build/podfix/freeze/DroneChirp-TXR.kicad_pcb` if L286 is broken again (a GND
    join via in its spot comes out, said aloud).
- **Gates:** tools/podfix/gates.sh BOARD TAG (pair_skew 27/27, return vias, --in2, --gnss-keepout, and DRC through
  parity.sh: schematic parity against the main tree's sheets, unconnected nets by name, heater nets flagged "RELEASE
  BLOCKER"); rv_classes.py BOARD gates/rv_TAG.txt; loop_eye.py TAG; bank_diff.py frz35 BOARD for lane windows
  (18 26 38 60 / 42 26 62 60) and bank B; PI: the power helper's tools/podfix/pi_post.sh BOARD fix2.
- **Done:** the merge agreed; parity re-checked (frz35 and pol hold 0 against their own sheets); the scripts moved to
  tools/podfix/ with the recipe below; the sense-line rules settled (coordinator); close4 dry runs on pol35b and pw4's
  first pass.
- **Next:** pw5 ends -> close4.sh -> gates -> freeze RC2's candidate (build/podfix/rc2/) -> the power helper's PI ->
  S2h (P30 both lanes, P29 lane 1's Q2 legs, pair_skew/clock_paths, bank B exc. 2 if the diff shows row-B copper) ->
  --sync-values, make_release, README renders, BOM diff (tools/podfix/bom_diff.py), BOARD_COMPARISON.md (parity_check
  --diff, --push). Regenerate tools/podfix/lineage/*.patch against the final gen/ before the release.
- **S2h on frz35 (after the hand-back):** P29 passes on both lanes.
  - Lane 0: 71.4 dB at L1 against 59, 72.8 dB at L5 against 67; the worst leg is P into J701.
  - Lane 1: 74.5 dB and 79.0 dB.
  - P30 on the old model: 105.1 / 114.1 dB. The corrected model (U?10's D-to-VT 50 ohm, C?22 by its real impedance)
    is running on lane 0 and may move P30.
  - The adopted P30 rule (SIMULATION_PLAN 5): VT on F.Cu, decoupled at the pins; any unavoidable inner leg gets a
    100 pF at its device-side via and a fence.
  - frz35 (and so pol, pw4 and pw5 unless gen/ changes) has G0_VT on 3.2 mm In3 + 1.7 mm B.Cu, and G1_VT on 8.3 mm
    In3 + 4.0 mm B.Cu, 4 vias each. That is a gen/revb_plan change for RC2, not a close4 job: raise it with the
    coordinator before pw5 is final.
- **Running jobs (mine):** none. The reworks (pw4, pw5) are the power helper's (process groups in runs/NAME/run.pid).

### RC3 candidates: decoupling with no clean spot on RC2 (pod power helper, 2026-11-27)

P26's decoupling at the passive bias ports: RC2 places C280/C281 (R201), C381 (R301) and C737 (R710). The six below
found no spot within 2.2 mm, on B.Cu or F.Cu, clear of every other net's copper in pol, RC2's source.
- In pw4 they had been placed on other nets' copper: C380 on HEAT1_I's B.Cu run, C736/C738 on heater link R532's.
  C739's and C837's new vias dropped PPS_3V3, G1_VT and TP_G1_D in the GNSS boxes.
- Placing them means re-routing what they sit on, which pw4's repair could not do.
- The coordinator took them out of RC2's schematic. Their ports keep the freeze's impedance (sim/pi pdn.py, the worst
  to 100 MHz, build/pi/pdn_pod_fix.log).

| part | value | port | what the port is | freeze worst to 100 MHz |
|---|---|---|---|---|
| C380 | 100 pF | R301.1 | channel B TX flip-flop's VT bias | 1.339 ohm |
| C739 | 100 nF | R715.1 | lane 0 sampler's output pull-up | 1.194 ohm |
| C736 | 100 nF | R716.1 | lane 0 sampler's output pull-up | 0.736 ohm |
| C738 | 100 pF | R716.1 | lane 0 sampler's output pull-up | 0.736 ohm |
| C837 | 100 nF | R810.1 | lane 1 sampler's VT bias | 2.609 ohm |
| C839 | 100 nF | R816.1 | lane 1 sampler's output pull-up | 1.236 ohm |

- **C736, C738, C739 and C839 sit on the sampler pull-ups.** That is the one physical supply-to-jitter path (sim/pi
  jitter.py: a sampler's output pull-ups to its own VCC). The freeze's jitter passes with typical sensitivities.
- **They go back in with any VT re-plan** that S2h's corrected-model P30 result calls for, together with the copper
  they would sit on (R532's link, HEAT1_I, PPS_3V3's In3 run).
- **(B) +2V5_CML's remote sense** (the coordinator, 2026-11-27): RC2 senses locally at 2.580 V (SIMULATION_PLAN 5,
  waiver 1).
  - Remote sense needs U406's OUT to keep a short way to C418 (its only output capacitor) once pin 8 is SNS. Either
    move U410 and J902.MP's ground via off the front of U406's pins 7-10, or add a second output capacitor at U406's
    north exit.
  - The tested escapes are in build/podpower/decap_plan_pw5c.py: SNS via (61.0, 16.98), NR/SS planned whole through
    In2's +3V3 pour, U410.2's and J902's vias pinned. They passed the import gate (runs/pwt5b, pwt5c), but ISNS_CML
    then reached C418 only by a 25 mm detour.
  - The parts were C480 (1 uF, SNS to OUT) and R481 (100 ohm at U301.12), and SNS_CML's line, close4's variant A.
- **To re-site them:** tools/podfix/capfind.py BOARD_JSON TARGETS OUT. Every other net's copper is hard there, the fix
  that pw4 lacked.

### RC3's recipe: rebuilding the routed board (Pod layout agent 12, 2026-12-02; RC3_PLAN D9, D10)

Every step runs in a frozen tree under build/rc3/runs/NAME (tools/rc3/launch.sh: gen/, tools/ and sim/'s code copied,
the netlist set build/rc3/frozen_hw_rc3_8 and the placement beside them; run.sh, INPUTS.txt and code_md5.txt are the
row's inputs).  A closure step is `tools/rc3/rework.sh NAME SRC SEED "NETS"` (gen/board.py --rework, at most 15 nets).
Boards are md5 of the .kicad_pcb.

| step | input | how | gen/ md5, placement | output |
|---|---|---|---|---|
| 0 c3 | - | `tools/rc3/campaign.sh c3 8 8d "6 1 2 3" 28` (full builds, seeds 6 1 2 3): nets in pieces s1 19, s2/s3/s6 22 | 86bcb7f2e032, placement_rc3_8d 7b69b78995b6 | c3_s1 dbc6341f2ffd |
| 1 w1 | c3_s1 | `tools/rc3/rework.sh w1 SRC SEED "ISNS_CML,SNS_CML,FF_NTC_A_P,SNS_SCL,SNS_SDA,G0_VT,G1_INJN,DET_CLK_DECL,P2C_CLK_P,P2C_CLK_N,REFCLK_P,REFCLK_N,S_REF_MON,S_RX_SEL,S_TX_EN" 8e`, seeds 1 2 3 (w1, w1b, w1c) | cc8aa3f79509, placement_rc3_8e f0131bacd609 | (pending) |

### RC2's recipe: rebuilding the routed board (Pod fix agent 5, 2026-11-27; the coordinator's reproducibility rule)

The routed hardware/DroneChirp-TXR.kicad_pcb is the source of truth for fabrication. This recipe lets a reviewer
rebuild it. The scripts are tracked in **tools/podfix/** (moved from the untracked build/podfix/scripts/, which now
holds forwarders to them). **tools/podfix/lineage/** holds each step's gen/ as a patch against the tracked gen/ and
the untracked inputs (placement, net classes). A step's gen/ is rebuilt with
`cp -r gen gen.X && patch -p1 -d gen.X < tools/podfix/lineage/gen_X.patch`; the patches are against gen/ at
md5 29ef4e493a8b (`cat gen/*.py | md5sum`: RC2.1's gen/, 2026-11-27, the release's ec4ad8f30a84 plus R_B 47 ohm in gen/sch_heat.py and gen/parts.py's note; before that ec4ad8f30a84, after U412's ADS7128, the net class patterns and write_classes' DIFF; regenerated by tools/podfix/lineage_regen.sh, which keeps each
step's whole gen/ in build/podfix/lineage_trees/; gen_pol.patch rebuilds the old base 46f4be2f3782; pw5-pw5d's placement is
lineage/placement_pw5.json, md5 6726920dd6ba). Every rework launch sets COSTASLINK_ROUTE_SEED=SEED
DRONECHIRP_REWORK_ONLY=1 DRONECHIRP_SIG_POP=4 DRONECHIRP_REPAIR_S=2400 DRONECHIRP_REPAIR_MORE=1 (tools/podfix/launch.sh
NAME SEED [VAR=VALUE] [SRC=..] [RIP_ONLY=..] writes runs/NAME/run.sh: `gen/board.py --rework SRC --rip LIST`, in a copy
of the tree with build/placement.json and build/netclasses.json). Boards are md5 of the .kicad_pcb.

| step | input board (md5) | how | gen/, placement | output (md5) |
|---|---|---|---|---|
| 0 | round A (33ecd7ffd1bf..., build/podfix/src/roundA.kicad_pcb; its own history in the round A notes above) | - | - | - |
| 1 rw2 | round A | rework, seed 11, --rip TX1_P,TX1_N,RX1_P,RX1_N,LOOP1_P,LOOP1_N,REFCLK_P,REFCLK_N,P2C_CLK_P,P2C_CLK_N,PLL_CSB | gen_rw2.patch, placement_rw2.json | 86600948ce09... (build/podfix/src/rw2.kicad_pcb) |
| 2 fin35 | rw2 | launch.sh fin35 11 DRONECHIRP_PAIR_FIRST=LOOP0_P,LOOP1_P,CLK_Q0P,TX0_P,TX1_P,RX1_P,RX0_P (launch.sh's default rip: the ten pairs' legs, INJ0/1, S_RX_SEL, G0/G1_N1, _D, _V3) | gen_fin35.patch, placement_fin35_pol35b.json | 053da7f19dbb... |
| 3 freeze (frz35) | fin35 | tools/podfix/join_pass.py IN OUT (stitch.join_return_vias, refill; was scripts/join_test.py) | as step 2 | 23f6afece7a6... (build/podfix/freeze/) |
| 4 pol35b | frz35 | launch.sh pol35b 11 SRC=frz35 RIP_ONLY=S_FC_CTS,F9PB_SCL_C,S_RX_SEL,CLK_Q2P,Net-(U103-Q2_N) | gen_pol35b.patch, placement_fin35_pol35b.json | 7e290f8514d5... |
| 5 pol | pol35b | tools/podfix/postfix.py IN OUT (stitch.ep_vias, join_return_vias, drcfix; fills between) | gen/ (46f4be2f3782) | c295b3d16... (build/podfix/pol/ = build/podpower/src_pol.kicad_pcb) |
| 6 pw4 (pod power helper; superseded by 6b) | pol | launch.sh pw4 11 SRC=build/podpower/src_pol.kicad_pcb RIP_ONLY=ISNS_CML,ISNS_PLL,ISNS_RF,SNS_CML,SNS_PLL DRONECHIRP_POWER_STAGE=1 | gen/ (46f4be2f3782), placement_pw4.json | 04ca841303b9 (03:52; superseded by 6b: 14 nets in pieces) |
| 6b pw5 (pod power helper) | pol (c295b3d16...) | import gate first: tools/podfix/power_import_test.sh pwt5d build/podpower/src_pol.kicad_pcb NONE (no net outside the stage's own dropped); then tools/podfix/launch.sh pw5 11 SRC=build/podpower/src_pol.kicad_pcb RIP_ONLY=NONE DRONECHIRP_POWER_STAGE=1 | gen/ 3cd39b60e2ef (the main tree's at launch, 04:27), build/placement.json 6726920dd6ba | 8416fda8c126 (05:34; gate_pw5: 0 violations, 3 unconnected = close4's three; superseded by 6c) |
| 6c pw5b (pod power helper) | pol (c295b3d16...) | import gate tools/podfix/power_import_test.sh pwt5f build/podpower/src_pol.kicad_pcb NONE; tools/podfix/launch.sh pw5b 11 SRC=build/podpower/src_pol.kicad_pcb RIP_ONLY=NONE DRONECHIRP_POWER_STAGE=1 (pw5 plus: no widening in the protected boxes or bank A; +2V5_CML's In3 run twinned; a second +5V via at (33.9, 5.5) and a second R497 feed) | gen/ 25235d02eef9, build/placement.json 6726920dd6ba | c469637a7c7d (06:39; PI clear; DRC 1 clearance: CLK_S1_P 0.19 -> 0.2 mm, the widening guard's side effect; superseded by 6d) |
| 6d pw5c (pod power helper) | pol (c295b3d16...) | as 6c, with the widening guard fixed (only the widened rails' tracks held out of it, in their order): tools/podfix/launch.sh pw5c 11 SRC=build/podpower/src_pol.kicad_pcb RIP_ONLY=NONE DRONECHIRP_POWER_STAGE=1 | gen/ 04fde2edc4c5, build/placement.json 6726920dd6ba | e4edfce8be8a (07:33; DRC 0 violations, 3 unconnected = close4's three; differs from pw5b only in CLK_S1_P's segment, 0.19 mm again; superseded by 6e) |
| 6e pw5d (pod power helper; the coordinator's two changes) | pol (c295b3d16...) | as 6d, plus: the GND fills on F/In2/B cut over the slots' inner bridges (routes.bridge_cuts; F keeps +-1.35 mm round the OUT_A/OUT_B CPWG lines), and S_RX_SEL's way kept open to the stage's added copper (routes.KEEP_CORRIDORS, KEEP_PATHS: close4's route on pw5). Import gate runs/pwt5g; tools/podfix/launch.sh pw5d 11 SRC=build/podpower/src_pol.kicad_pcb RIP_ONLY=NONE DRONECHIRP_POWER_STAGE=1 | gen/ 1fb8efa49e7b, build/placement.json 6726920dd6ba | 3b05999633df (08:02; PI clear; bridges' GND fills 0 on F/In2/B but OUT_A/OUT_B's CPWG strips and lane 1's In2 pour; DRC: close4's three + 1 clearance at CLK_S1, the lineage's 0.19 mm drcfix segments re-matched at 0.2: run tools/podfix/postfix.py as in step 5; return vias 40: REFCLK_P on the centre bridge) |
| 7 postfix (Pod fix agent 6) | 6e (pw5d, 3b05999633df) | tools/podfix/postfix.py IN OUT (stitch.ep_vias, join_return_vias, drcfix, fills), as step 5 made pol: on pw5d it puts CLK_S1_P's jog (42.001, 64.25)-(42.001, 64.404) back to pol's 0.19 mm (pw5d's rework re-matched it at 0.2, 0.146 mm from CLK_S1_N). Run by `POSTFIX=1 tools/podfix/rc2_post.sh pw5d` into build/podfix/rc2post/src_pw5d/. (The old step 7, pw4's split-sense swap, is not used: pw5's lineage is routed from the netlist with both LDOs sensing locally.) | gen/ 9c7918523cef | 5a6f432461da (build/podfix/rc2fin/src_pw5d/; the file's item order varies run to run, not its content) |
| 8 close4 (Pod fix agent 6) | 7 | `POSTFIX=1 tools/podfix/rc2_post.sh pw5d build/podfix/rc2fin` (steps 7-9 in one: postfix, then close4, the gates, rv_classes, loop_eye, bridge_copper): the board copied with its .kicad_pro/.kicad_dru; close4_dump.py; PRE = tools/podfix/pocket_exit.py GEOM S_FC_CTS B.Cu 9.6 42.15:42.36 41.98:42.12 9.05:9.35 42.025,8.475 (J1.27's exact exit: `--track B.Cu:42.32,9.6,42.015,9.1:0.15:S_FC_CTS --track B.Cu:42.015,9.1,42.025,8.475:0.15:S_FC_CTS`); tools/podfix/close4.sh IN OUTDIR "SPECS" "PRE", SPECS in this order: `F9PB_SCL_C@36,2,78,30~S_REF_MON,F9PB_PPS_IN#relaysoft=S_TRIG/SNS_SCL/SNS_SDA/S_F9PB_SCL/S_F9PB_SDA/F9PB_SDA_C/F9PB_READY/S_GNSS_EN/F9P_PPS_IN/S_PPS_F9P S_RX_SEL@28,3,47,26~F9PB_PPS_IN%32,21,2 S_FC_CTS@3,3,48,26` (pw5d's new GND vias at (37.72, 22.81), (38.26, 24.1) leave room for both lines only in this order; the dry run c4dry_pw5d_v3 gave DRC 0 items); no POST | tools/podfix/close4*.py, pocket_exit.py, rc2_post.sh; gen/ 9c7918523cef (gen_rc2.patch, from runs/pwt6a's gen/) | **57b03e91a895** (08:53; build/podfix/rc2/, frozen 09:01) |
| 9 gates | RC2 (each gate's DRC with the board's own .kicad_pro/.kicad_dru: parity.sh takes them from beside the board) | tools/podfix/gates.sh BOARD TAG; rv_classes.py BOARD RV.txt; bank_diff.py frz35 BOARD box; loop_eye.py TAG (the loopback eye from gates/ps_TAG.json: the polarity acceptance; legmodel.py beside it, on the pod's own sim/tap_branches.py); sim/pi/extract.py + cavity.py --pcb-json | - | - |
| 10 release (Pod release agent) | RC2 (57b03e91a895) | `cp build/podfix/rc2/DroneChirp-TXR.{kicad_pcb,kicad_pro} hardware/` (the .kicad_dru is the same, 96881cee38a6); `python3 gen/project.py` (the fixed net class patterns over RC2's project: .kicad_pro 98e12f8722fe, differing from RC2's ce0f806b6ffc only in the patterns, the classes' order and four keys at KiCad's defaults); `python3 gen/board.py --sync-values` (U412's value, LCSC and MPN, and pad 12's open net renamed); `python3 tools/pcb_check.py` and `tools/podfix/parity.sh hardware/DroneChirp-TXR.kicad_pcb rc2rel`: DRC 0/0/0 | gen/ ec4ad8f30a84 (the schematic regenerated with U412 an ADS7128) | **731f069a0b3e** (hardware/DroneChirp-TXR.kicad_pcb; the copper is RC2's: the board diff is U412's three fields and pad 12's net name) |
| 11 RC2.1's pours (Pod fix agent 7) | RC2 as released (hardware/DroneChirp-TXR.kicad_pcb, 731f069a0b3e), with hardware/'s .kicad_pro/.kicad_dru beside it | `tools/podfix/heater_pours.py IN OUT`: one B.Cu zone per Q50x on Net-(Q50x-C), priority 3, 0.2 mm clearance and minimum width, pads joined solid, islands removed, uuids seeded (5021); Q502-Q504 from fixed outlines; Q501's box x 53.4-66.4, y 50.6-60.0 carved 0.42 mm off every fast net's copper (B.Cu tracks and pads, all vias) and every B.Cu rule area (the antipads), one zone per carved piece that meets its own copper, holes fractured (KiCad saves a zone outline as one polygon without holes); every zone refilled. It prints the fill check: nothing fast and no antipad within 0.40 mm of Q501's fill | gen/ 29ef4e493a8b (R_B 47 ohm) | 3cac32953ff6 |
| 12 R_B's fields | 11 | `tools/podfix/close4_apply.py IN build/podfix/rc21/none.json OUT --sync-values` (none.json = `{"add": [], "rip": []}`): R504/R515/R526/R540 to 47, C25118, 0402WGF470JTCE from hardware/checks/netlist.net; refill. KiCad's save rewrites the .kicad_pro beside OUT (the classes in another order, four keys at KiCad's defaults); the release keeps hardware/'s 98e12f8722fe, which is the same in substance | gen/ 29ef4e493a8b | **484ce68c7fda** (RC2.1; build/podfix/rc2_1/, frozen) |
| 13 RC2.1's gates | RC2.1 with hardware/'s .kicad_pro/.kicad_dru | as step 9 (build/podfix/rc21/gates.sh), plus `tools/podfix/heater_tj.sh BOARD OUTDIR BRIDGES` (the Tj gate, docs/THERMAL.md 11) and `tools/podfix/bank_diff.py RC2 RC2.1 BOX --fills` per region (build/podfix/rc21/bank_diff_rc2.txt) | - | - |
| 14 release of RC2.1 (Pod release agent) | RC2.1 (484ce68c7fda, build/podfix/rc2_1/) | in hardware/ since step 13 with hardware/'s .kicad_pro 98e12f8722fe and .kicad_dru 96881cee38a6; `python3 gen/board.py --sync-values` (0 changes: the file is saved byte for byte); `python3 tools/pcb_check.py` and `tools/podfix/parity.sh hardware/DroneChirp-TXR.kicad_pcb rc21rel`: DRC 0/0/0; `sim/pair_skew.py --gate` 27/27; the heater gate redone on its copper (build/podrel/heater/: q_dump.py, q_local.py, pod_tj.py); `mfg/make_release.py --label "rev B release candidate 2.1, 2026-11-27, awaiting Jason's review"` stops at its parity gate on the owner's three files, and a scratch dry run past it gives 160 BOM lines and 734 placements on their pads | gen/ 29ef4e493a8b | **484ce68c7fda** (hardware/DroneChirp-TXR.kicad_pcb) |
| 15 the sheet (Pod agent 8, 2026-12-01) | RC2.1 (484ce68c7fda, build/podfix/rc2_1/) | `python3 tools/translate_board.py IN OUT --sheet`: every item moved by (+5, -10) mm (824 footprints, 9730 tracks, 2313 vias, 184 zones with their fills, the outline and texts), the drill/place and grid origins with them, the page set to a 140 x 225 mm User sheet that hugs the board and the title block filled, all from gen/board_info.SHEET (`--hug` gives the same file from the rule alone). It works on a scratch copy and ends with its own `--verify`: a token-by-token proof that nothing but positions, page and title block differs. Only the .kicad_pcb is copied into hardware/. Gates: `tools/podfix/sheet_verify.sh OLD NEW TAG`, nine checks: the pure move; the sheet is the one that hugs it; DRC 0/0/0 through parity.sh against the committed sheets and today's; pair_skew 27/27 with an identical table; make_release's 13 Gerbers, 2 drill files and placement list the same but for date and revision headers; the tools' readings byte-identical; bank_diff 0; the GNSS lane 0 EM model's XML byte-identical | gen/ with board_info.SHEET (origin (30, 15)); tools/board_frame.py | **73337219581d** (hardware/DroneChirp-TXR.kicad_pcb; build/podfix/rc2_1_sheet/, frozen) |
| 16 the release (Pod agent 8, 2026-12-01 17:50) | step 15's board (73337219581d, hardware/) | with tools/parity_check.py passing, `tools/netlist_same.py` IDENTICAL to the committed netlist (824 components, 610 nets), `tools/pcb_check.py` 0/0/0 and tools/podfix/lineage_regen.sh rerun: `python3 mfg/make_release.py --label "rev B release candidate 2.1, 2026-11-27, awaiting Jason's review"`. It gives 160 BOM lines and 782 placements; PREVIEW_CHECK: 734 land on their pads (535 top, 199 bottom), 0 look wrong, 48 not checked; pair_skew 27/27. The released Gerbers and drill files are RC2.1's to the line (against the frozen 484ce68c7fda's exports, only the date and revision headers differ). Then `python3 tools/launch_check.py` on mfg/release/gerbers | gen/ a6e5fc13a82e | mfg/release/ (RELEASE_NOTES.md: six open items, none of them the parity gate) |
| 17 the silkscreen's identity and names (Pod agent 8, 2026-12-01 18:50; a release follows it) | step 15's board (73337219581d), with its .kicad_pro and .kicad_dru beside it, at the generator's origin | `tools/podfix/silk_names.py IN OUT`: gen/silk.py's place_names laid add-only on the routed board (every existing silk item, pad opening and courtyard is an obstacle and stays where it is; uuids seeded, 5031): the board's block on the bottom (name, rev B RC2.1 2026-11-27, CERN-OHL-P-2.0, the URL) and 17 names (TC2030 SWD, TELEM, F9P B, and 14 test pads' nets). Six names found no clean spot (F9P A, LOCK, HEAT, TX EN, SDA, 2V5 CML). Proof in build/pod8/silk/: the file gains 205 lines (18 gr_text) and loses none; DRC through parity.sh 0/0/0; label_check 32 of 32 with every gap unchanged; 14 of make_release's 16 Gerber and drill files identical but for date headers, the two silkscreen Gerbers only gain lines, the placement list identical; pair_skew 27/27 | gen/silk.py with IDENT, NAMES and place_names | **750ab94f9d44** (hardware/DroneChirp-TXR.kicad_pcb; build/podfix/rc2_1_silk/, frozen) |

close4's specs and the files' md5s are filled in when steps 6-8 run. **The power stage is on by default since RC2** (gen/routes.POWER_STAGE; DRONECHIRP_POWER_STAGE=0 turns it off), so a
clean-tree rebuild keeps it; launch.sh's explicit DRONECHIRP_POWER_STAGE=1 is now redundant but harmless. Checked:
import tests with it set (runs/pwt6a) and unset (runs/pwt6b) on gen/ 9c7918523cef give power_test boards identical to
pw5d's own import gate (runs/pwt5g; md5 d61ae6d19bb7). make_release does not rebuild the board, so it needs no flag. **Every step's input board needs its .kicad_pro and .kicad_dru beside it** (Pod fix agent 6, 2026-11-27): close4_apply.py
refills the zones, and without the board's own rules pcbnew fills to the defaults (on pw5, about 500 GND clearance
errors against the fast nets and a broken +2V5_CML). Copy the three files together, e.g. `cp RUN/hardware/DroneChirp-
TXR.{kicad_pcb,kicad_pro,kicad_dru} DIR/`, or pass the run's hardware/ board itself. Every staged board's DRC is run through tools/podfix/parity.sh: kicad-cli checks schematic parity only against a schematic beside the board, so a board in build/ alone reports 0 parity unchecked. **The gates must use the board's own .kicad_pro and .kicad_dru** (the coordinator, 2026-11-27): since then parity.sh takes the pair beside the board and prints which it used, falling back to hardware/'s. Until then it took hardware/'s, so RC2's gates ran with RC1's project, which lacks 14 of RC2's RF names (G0/G1's JACK, P, N1, O1, O3, D and Net-(R209/R309-Pad2)). RC2 with its own project: DRC 0/0/0.

- **Steps 1-14 are on the old page; step 15 moves the board (Pod agent 8, 2026-12-01).** Up to RC2.1 the outline's corner
  sat at (25, 25) on A4 landscape; it is now at (30, 15) on a 140 x 225 mm sheet of its own
  ([the sheet](images/pcb_sheet_rc21.png)).
  - **The sheet hugs the board, by one rule for both DroneChirp boards** (tools/board_frame.hug_sheet): as wide as the
    wider of the whole drawing and the title block, plus the frame and 2 mm of air each side, the drawing centred; as
    high as the frame, 2 mm, the drawing, 3 mm, the title block and the frame, so the title block sits below the board;
    each rounded up to 5 mm; the outline's corner on a whole millimetre. The pod's drawing is 92.43 x 160.44 mm (the
    edge SMAs' bodies), which gives 140 x 225 mm and the corner at (30, 15).
  - **Three frames** (tools/board_frame.py is the one place that converts): board mm, from the outline's top-left
    corner; the design frame, board + (25, 25), in which sim/ and every tool read a routed board, wherever its file
    puts it; and KiCad's page, today board + (30, 15). A page position quoted in these notes or in sim/'s documents
    before 2026-12-01 is a design-frame one: add (5, -10) to find it in KiCad.
  - **Each old step still runs as written.** Its gen/ (the lineage patches) has ORIGIN (25, 25). tools/podfix's scripts
    open any board in the design frame, so steps 7-13 give the same boards as before: rebuilt from RC2 on 2026-12-01,
    steps 11 and 12 gave 3cac32953ff6 and 484ce68c7fda again. Run on RC2 moved first, they gave the moved RC2.1.
  - **Today's gen/ refuses a board on the old page** (`gen/board.py --rework` and `--refill`, postfix.py, join_pass.py):
    move it first with `tools/translate_board.py SRC OUT --sheet`.
  - The lineage patches were rewritten against gen/ as it stood on 2026-12-01 at 17:40 (`cat gen/*.py | md5sum`
    a6e5fc13a82e: board_info.SHEET, and Schematic agent 1's redraw of gen/sch_*.py under way). Run
    tools/podfix/lineage_regen.sh again after any change to gen/; it prints the md5 and checks every step's tree.

- **Step 6's launch gate, the import test (pod power helper, pw5):** before a power-stage rework, run its import only
  (tools/podfix/power_import_test.sh NAME SRC RIP_ONLY). Its "rework: X meets Y" lines and the dropped list
  (tools/podfix/dropped.py SRC IMPORTED RIPPED) must name no net outside the stage's own: U406's (ISNS_CML, SNS_CML,
  NR/SS) and the AUGMENT rails' GND.
- **Step 6, the power stage (pod power helper):**
  - Its code is gen/routes.py's "(pod power helper)" functions: power_trunks, power_dedupe_vias, sense_lines,
    second_feeds, and the multi-via and widening changes. They are on only with DRONECHIRP_POWER_STAGE=1.
  - It also uses gen/decap_plan.PH_SITES, PH_ESCAPES and PH_LINKS.
  - pw4's netlist had 14 new parts (C280/C281, C380/C381, C736-C739, C837, C839, R480-R483), and
    placement_pw4.json is gen/placement.py's own output on it (820 parts unchanged).
  - **pw5 (2026-11-27), from the main tree as it stands:**
    - The new parts are C280, C281, C381, C737 (decoupling). The six without a clean spot are RC3 candidates (above).
    - Both precision LDOs sense locally. R418 = 17.2 k (U406 at 2.580 V) is a value change only.
    - No planned trunks (DRONECHIRP_PLANNED_TRUNKS off). +5V and +3V3 get second feeds (the +5V In3 legs' twins) in
      free cells after the import, and +3V3_PLL is no longer an AUGMENT rail.
    - Nothing is ripped (RIP_ONLY=NONE: rework logs "no net NONE"). Its import gate is runs/pwt5d.
- **The PI step on RC2's board:** `tools/podfix/pi_post.sh BOARD fix2 [GATE_NAME]`.
  - It runs gates.sh if GATE_NAME is given, then sim/pi/extract.py to build/pi/pod_fix2.json.
  - Then dc.py --landing (with the fault check), pdn.py, jitter.py and cavity.py, all --pcb-json
    build/pi/pod_fix2.json --tag fix2.
  - Logs go to build/pi/*_pod_fix2.log, plots to docs/images/sim/pi_*_fix2_*.png.

### Pod fix agent 4's state (2026-11-26, from about 17:25; kept current)

- **FROZEN for S2h and PI (22:25): build/podfix/freeze/DroneChirp-TXR.kicad_pcb** = fin35 (seed 11) + the refill's
  join pass (scripts/join_test.py). Gates: gates/gate_frz35.txt (pair_skew 26/27, the Q2 leg in pieces; --in2 and
  --gnss-keepout pass; 4 nets in pieces; DRC 3 + 9; return vias 41 / UNJOINED 8 / no-fill 6). Bank B diff against RC1:
  freeze/bank_b_diff.txt (rows, switches, stitching unchanged). PI (build/pi/*_pod_fix.log, --tag fix): cavity 0
  flagged in 11 cavities; DC +2V5_CML 4.68 %, +3V3_PLL 2.22, +3V3_RF 1.13, +3V3 3.12 (FAIL), +5V 2.04, +2V8_GNSS 0.05;
  PDN 16 loads over (the CML rail's at 100 MHz). Return-via classes: scripts/rv_classes.py (a: 14 within 1.5 + 5
  partner + 13 accepted by the cavity verdict; UNJOINED 8; b: OSCinM at 1.25 mm). Polarity: scripts/loop_eye.py.
- **pol35b (the polish, 00:17) + scripts/postfix.py = build/podfix/pol/DroneChirp-TXR.kicad_pcb (NOT swapped in):**
  pair_skew 27/27 (CLK_Q2 coupled 23.5 mm); --in2 and --gnss-keepout pass; DRC **0 violations**, 4 unconnected (S_RX_SEL,
  F9PB_SCL_C, S_FC_CTS still in pieces, and a new break in Net-(L286-Pad1), lane 0's choke leg, at (21.9-22.3, 59.8-60.8)
  between F and B); return vias 39 / UNJOINED 7. Region diff against the freeze (scripts/bank_diff.py): lane 0 window
  S_RX_SEL, +2V5_CML, +5V, Net-(L286-Pad1) re-routed; lane 1 window CLK_Q2P / Net-(U103-Q2_N) laid (2.74 / 3.11 mm from
  GNSS lane 1's can box: S2h's P29 lane 1 rerun if this board is used), S_RX_SEL, +3V3, ISNS_GNSS; bank B: +2V5_CML and
  +3V3 lines only. Told the coordinator before any swap.
- **gen/ since the freeze (in any run launched from now):** stitch.ep_vias (U712/U812 EP vias and pin ties), Free
  ignores paste-only pads, drcfix._fine, gen/placement.py's TX DC-block nets after the polarity swap (placement runs
  again: 834 parts, the 820 old ones unmoved, in a scratch tree after gen/schematic.py and tools/sch_check.py).
- **RC2 now waits on the pod power helper** (its pw2 from the freeze; proposal in the chat log: its pw3 from pol35b or
  the freeze). Then, on that board: the region diffs, S2h, then the steps below.
- **Next (in order):** pol35b (a polish of the frozen board: RIP_ONLY S_FC_CTS, F9PB_SCL_C, S_RX_SEL, CLK_Q2P and
  Net-(U103-Q2_N)) -> its GNSS (x 18-38 / 42-62, y 26-60) and bank regions diffed against the frozen board with
  scripts/bank_diff.py OLD NEW x0 y0 x1 y1 -> tell the coordinator if they differ -> copy the chosen board into
  hardware/ -> board.py --sync-values -> mfg/make_release.py --label "rev B release candidate 2 ..." (its pair_skew
  gate needs 27/27) -> tools/readme_figures.py (drop the legs figure's fin1 board and the labels' fin5 board) ->
  scripts/bom_diff.py models/rc1_release/DroneChirp-TXR_revB_bom.csv mfg/release/DroneChirp-TXR_revB_bom.csv ->
  BOARD_COMPARISON.md's pod column (shared: parity_check --diff, --push).
- **Same tree as agent 3** (build/podfix/; its scripts). New scripts: scripts/refill_gate.sh NAME TAG (board.py --refill
  in runs/NAME, then gates.sh into gates/gate_TAG.txt), scripts/p30_test.py BOARD OUT (stitch.p30_fence on a copy).
  boards/fin8_prerefill.kicad_pcb is fin8 as its rework left it.
- **fin8 refilled (fin8r, main tree's silk.py; gates/gate_fin8r.txt):** 16 of 16 connector labels laid; DRC 2
  violations + 11 unconnected; return vias 48 failures, UNJOINED 10 (worse: a second refill); TX0 still -6.7 ps (tune:
  "no room for meanders on its leg"); gnss-keepout 0; --in2 passes. fin6 stopped (old code).
- **Why RX1 is not coupled:** RX0, laid first, leaves J1.5/J1.7 on B and turns right across the front of J1.9/J1.11
  (RX1's pads), so RX1's J1 end has 1 centre cell ("0 steps"). fin11's order (RX0 and RX1 before TX1) does not help.
  **Why LOOP1 is not:** its U812 end has 0 centre cells (LOOP1_N's pad field 296 cells) once TX1 is laid.
- **Code since fin11 (main tree's gen/):**
  - routes.PIN_VIAS takes several spots per pin (the first clear one wins) and a B-side pad's stub on B: C825.1
    (INJ1_P), J902.3 (F9PB_SCL_C), U712.9 / U812.9 (S_RX_SEL);
  - routes.pair_return_vias: after a coupled pair, a ground via beside each of its vias, ripping the soft-wall copper at
    the spot if need be (pairs.rv_room counts soft copper as room; fin8's P2C_CLK got 1 ground via for 5 via pairs);
  - routes.FAST_NAMES: the rest of --return-vias' list (SQ_, REF_OUT, the U102/U103/U104 clocks, the D feeds ...), and
    in a rework the imported fast nets get their ground vias before the pair pass;
  - routes.p30_fence_vias (P30, DRONECHIRP_P30_FENCE=0 turns it off): GND fence vias both sides of the chains' In2 legs,
    at most 1 mm apart, laid before the router (stitch.p30_fence, the same at the refill, found room for 14 of 95 on
    fin8);
  - DRONECHIRP_PAIR_FIRST=LOOP0_P,LOOP1_P,CLK_Q0P,TX0_P,RX1_P,RX0_P,TX1_P (LOOP1 before TX1, RX1 before RX0);
  - routes.p30_fence_vias: the grid's via bans there are the cans' and the In2 crossings' (both meant for other nets),
    so its own check (_p30_free): clear of other nets' copper on every layer, of every pad, 0.5 mm from other vias.
    On the plan: **33 of 93 fence spots laid, 60 with no room** (the legs run under the chain's own parts and along
    the cans' walls: an outer-side spot lands on the can's ring);
  - routes' lane 1 loop-line escape goes WEST (U811 lies west of U812): LOOP1's U812 end had no centre cell with the
    east escape, whatever the order (fin12: LOOP1 first, still "fan-outs 34.9 mm against 1.8 mm");
  - tune.PARTNER_GAP 0.14 mm: on fin8, CLK_Q0 +19.7 -> -0.9 ps, TX0 -8.1 -> +0.3 ps;
  - tidy.snap_ends (in the refill): a track end 0.1 mm off its neighbour's joined in copper but not end to end;
    pair_skew's walker had failed the squarer row (R106.1/R136.1 "UNJOINED"). On fin8: squarer row passes, DRC
    dangling unchanged.
- **Runs:** fin12 (seed 11, the order alone, from 17:20): **RX1 and RX0 coupled** (53.5 / 41.5 mm), LOOP1 not,
  P2C_CLK coupled only on the J1-rip retry (122 mm). fin13 (+ pin vias, return vias, from 17:28). fin14 stopped.
  fin15 (seed 11) and fin16 (seed 8), from 17:49, everything above: **LOOP1 coupled at last** (9.4 mm, 0 via pairs:
  the west escape), RX0/RX1/CLK_Q0/TX0/REFCLK coupled, but LOOP0, TX1 and P2C_CLK not (P2C_CLK's retry ripping
  REFCLK laid it, then REFCLK would not go back). The 33 fence vias are through vias: they wall F, B and In3 along the
  chain's legs, where the lanes had crossed. Both stopped at 18:18.
  fin17/fin18 (the same, fence off) were stopped at 18:31 for the P30 copper.
- **P30, the coordinator's final rule (18:20), in gen/revb_plan.py for both lanes:**
  - input (front_end): F.Cu from C?01 to a via outside the input can's top wall, a 1.6 mm In2 tunnel (y 30.0-31.6) at
    x 34.6 (lane 1 45.4), GND flank vias on the wall line +-0.65 mm, F.Cu inside to FL?01.1. (S2g's variant b had x
    34.35: its west flank sat 0.17 mm inside the clip pad SH712.)
  - output: lane 0 F.Cu from C702.2 east to x 34.6 and down the can's east side to a via at (34.6, 51.6); lane 1 from
    C802.2 down to (45.4, 51.6); In2 under the bottom wall between flanks, then sampler_d's In2 to the D via as
    before, fenced (routes.p30_fence_vias: 19 laid, 23 points with no room on the plan, beside U710's pins).
  - stage(): lane 0's LNA4 (U705) supply re-drawn so the output passes east of its pins: VCC out 0.625 mm (0.15 wide)
    and down, PON 0.15 mm west before it drops, pin 1's ground via between them at (33.75, 48.65). (Variant b fed the
    rail from PON and left VCC open.)
  - **fin19 (seed 11) and fin20 (seed 8), from 18:31:** everything above with the P30 copper and fence. **Pair pass:
    9 of 10 pairs coupled** (LOOP0 42 mm, LOOP1 9.4, CLK_Q0 26, TX0 63, RX1 54, RX0 40.5, TX1 82 on the J1-rip retry,
    REFCLK 83.5); P2C_CLK by the old pass (whole, legs 21.3 mm apart: its J1 end walled in, the retry ripping REFCLK
    or LOOP1 did not help). fin12 gated (order alone): 4 nets in pieces, pair_skew 4 over, return vias 47 / 11, DRC
    8 + 12.
  - fin19 gated: pair_skew 27/27 pass; 4 nets in pieces (+2V5_CML and G1_VT walled in by the outside-In2 fence,
    PPS_3V3, TX_EN_3V3); return vias 53 / 13; --in2 1 (the old G0_D leg, imported); DRC 48 (23 TX1 P/N shorts: its
    centreline doubled back with via pairs 0.1 mm apart). Fixed: pairs._self_conflict, fence off by default,
    PIN_VIAS for U403.4 and U202.1, the chain nets on the rip list.
  - fin26-fin29 (19:42, stopped 20:05): TX1 no longer coupled (the doubled-back path refused) and P2C_CLK only in one
    order. Cause: variant b's 4 mm of input on F.Cu outside the can carried P29's 3 mm band 2.85 mm toward the centre
    line on each lane; the corridor between the lanes' bands, where the J1 pairs run south, closed from 10.5 to 4.8 mm.
  - **revb_plan's input now drops to In2 at its old via (31.75, 28.8)** and runs on In2 to the wall crossing at x 34.6
    (flanks as before), up into the can at (34.6, 31.6), F.Cu inside to FL?01.1: one 4.2 mm unfenced In2 input leg,
    about 20 mm from the output's (P30's 15 mm).
  - routes: a final return-via pass that rips a soft net at the ground via's spot and routes it again (kept only if
    whole; DRONECHIRP_FINAL_RV_RIP=0 turns it off); stitch.shift_for_return (a single-ended fast via moved up to
    0.3 mm for a ground via: none on fin19, not called in the refill); launch.sh RIP_ONLY= for a polishing rework.
  - **fin30 (seed 11, default order), fin31 (11, TX1 before RX1/RX0), fin32 (8), fin33 (11, P2C_CLK before TX1),
    from 20:05.** pol19: a polishing rework of fin19 (RIP_ONLY TX1 and the walled nets) testing the final pass.
  - fin30/32/33 behaved as fin26-29 (the In2 input did not free TX1): TX1 and RX0 could not both be coupled in
    either order, and the blocker lay beyond the retry's 3 mm. The retry now tries every coupled pair, nearest first
    (RETRY_MOST 5). **fin35 (seed 11) and fin36 (seed 8), order LOOP0, LOOP1, CLK_Q0P, TX0, TX1, RX1, RX0, from 20:23:
    every pair coupled but P2C_CLK** (RX0 on the retry ripping RX1; P2C_CLK couples only by ripping REFCLK, which then
    will not go back). fin31 (TX1 first, narrow retry): RX0 and P2C_CLK not coupled. fin34: TX1 not coupled.
  - pol19: the final pass laid 3 ground vias by ripping and re-routing 4 nets; return vias 37 failures (from 53),
    UNJOINED 16. stitch.join_return_vias (in the refill after the fill) adds a ground via that does join where a
    fast via's own ones miss a fill (3 of 15 on pol19). scripts/rv_classes.py BOARD RV.txt sorts the failures into
    the coordinator's classes (fin19: a 26 = 8 within 1.5 + 12 partner + 6 fail; b 14; UNJOINED 10 a, 3 b).

### Pod fix agent 3's state (2026-11-26, from about 12:20; kept current)

- **The work is in build/podfix/** (the session scratchpad is no longer used):
  - orig/ the backups of every file Pod fix agent 2 changed; gates/ every gate file (gate_fin1.txt and on);
  - src/rw2.kicad_pcb the final rework's SRC, src/placement_p27.json (= build/placement.json);
  - boards/ fin1 (the first P29 board) and the pair-debug board; models/ the BOM diff against RC1, P28's geometry,
    pod_legs.py, RC1's release CSVs;
  - scripts/launch.sh NAME SEED [VAR=VALUE] (a rework in runs/NAME, its process group id in runs/NAME/run.pid),
    autogate.sh NAME, gates.sh BOARD TAG, test_pairs.py (gen/pairs.py on a synthetic board), pairnets.py.
- **gen/pairs.py, the coupled pair router** (P29's coupled pairs): each ROUTE_PAIRS pair as one centreline in the
  router's new "pair" class (half 0.29 mm: two 0.2 mm legs 0.351 mm apart), legs offset +-0.1755 mm, 45 degree turns
  only, vias as pairs across the line, planned fan-outs at the ends, polarity fixed at the start and checked at the
  goal. routes.autoroute tries it first for every pair (DRONECHIRP_COUPLED=0 turns it off), the old legs-one-at-a-time
  pass only where it fails; the repair re-lays a ripped coupled pair coupled (route_power's coupled=).
- **A development loop:** DRONECHIRP_PAIR_SERVER=DIR stops a rework at the pair pass and forks a trial per
  DIR/req_ID.json (gen/pairs.py reloaded), so a pair trial costs seconds, not the 20 minutes the rework takes to
  get there.
  - The server run is runs/srv2 (with the polarity-swapped netlist).
  - Requests are {"pairs": [P nets], "save": bool, "pop": N, "env": {...}}.
  - Useful env: DRONECHIRP_COUPLED_RIP=1 (other nets' router copper becomes a soft wall, ripped where crossed),
    DRONECHIRP_COUPLED_DUMP=DIR (a failed search's stamp; scripts/stamp_view.py renders it),
    DRONECHIRP_COUPLED_PROBE="x,y,L;..." (what blocks the centre there), DRONECHIRP_COUPLED_HEUR (the A* weight).
  - A trial's "save" deadlocks in the forked child (pcbnew's threads hold a lock at fork): use "save": false.
- **Full reworks with coupled pairs:**
  - fin6 (seed 11, from 15:11) and fin7 (seed 8, from 15:25), in build/podfix/runs/, autogated into
    build/podfix/gates/gate_fin6.txt and gate_fin7.txt.
  - fin6's pair pass laid LOOP0, CLK_Q0P, TX0, TX1 (4 via pairs), RX0 and RX1 coupled. RX1's fan-outs are 4-10 mm.
  - The pairs ripped about 25 router nets. 15 nets were in pieces before the repair (fin4: 10), mostly S lines
    pocketed round J1 (S_FC_CTS, S_FC_RX, S_GNSS_EN, S_RX_SEL, S_F9PB_SDA, F9PB_SCL_C, ISNS_PLL, D404-A), plus +3V3,
    INJ1_N, TX_EN_3V3, SNS_SDA and BAND_B_V1/V1N.
  - **Next if the repair leaves J1's S lines in pieces:**
    - raise pairs.SOFT_COST near J1, or keep the S lines' router copper hard there (rip_ok);
    - or plan the S-line escapes first.
- **fin8 (seed 11) and fin9 (seed 8), from about 15:55,** have everything below, plus:
  - coupled pairs are kept out of the repair's rip-up walls (R.coupled_nets): fin6's repair re-laid pairs for
    minutes and could bring them back as two legs;
  - J1's own nets (the S lines) are hard walls for the pairs' rip-up;
  - R456 = 68 ohm in the netlist.
  - fin7 was stopped.
- **fin8/fin9's pair pass** (both alike):
  - coupled: LOOP0 32 mm (2 via pairs), CLK_Q0P 25, TX0 63 (1), TX1 73 (3; 10 mm legs' mismatch), RX0 47 (3),
    REFCLK 62, P2C_CLK 75 (5);
  - RX1 not coupled: its J1 end had 1-50 centre cells with J1's S lines hard;
  - LOOP1 "coupled" for 1.8 mm between 7-15 mm fan-outs: really two legs.
  - 10 nets were in pieces before the repair, as fin4: BAND_B_V1/V1N, F9PB_SCL_C, INJ1_P, Net-(U201-CLK), RX1_P/N,
    S_RX_SEL, THERM_N, TX_EN_3V3. The POCKET ESCAPE pass found no via spot for any of them.
- **fin10 (seed 11, from about 16:40)** adds:
  - a second coupled try that may rip J1's nets (for RX1);
  - pairs.FAN_MAX: fan-outs longer than the coupled run and 8 mm are refused, and the old pass lays the pair.
- **After fin6/fin7 (not in them):**
  - routes.py's POCKET ESCAPE pass: a pin pocketed on one layer gets its own via (Router.fanout, 2.5 mm), then is
    routed again; undone if no better.
  - pairs.py's ground-via room moved to 0.85-0.9 mm (outside the 0.8/0.9 mm antipads, so the fills join it: GND VIA
    UNJOINED).
  - TRIES = 5.
- **fin8's gates (17:12; fin9 is alike): the best coupled board so far, not yet a release candidate.**
  Board: build/podfix/runs/fin8/hardware/DroneChirp-TXR.kicad_pcb; gates: build/podfix/gates/gate_fin8.txt.
  - 4 nets in pieces: F9PB_SCL_C, INJ1_P, RX1_N, S_RX_SEL (GND is the usual false one). fin4 had 5.
  - **--gnss-keepout 0**; --in2 passes.
  - DRC: 3 violations, 11 unconnected:
    - an RX0_N pair via 0.14 mm from a GND F.Cu track at (43.2, 49.2);
    - 2 dangling stubs: +3V3_PLL In2 at (51.9, 95.6), R532-Pad2 In3 at (23.1, 63.4).
  - Return vias: 41 failures, UNJOINED 9. Mostly P2C_CLK's 5 via pairs and REFCLK; stitch found "no room".
  - pair_skew: 7 over the limit. Re-measured after the pair_skew.py fix below: TX1 -0.7 ps PASS, TX0 -8.1 ps.
    Failing:
    - TX clock lane 0 +19.7 ps (CLK_Q0P is twisted in its pads; its fan-outs differ);
    - loop line 1 -80.7 ps (LOOP1 by the old pass);
    - RX1 and its two sums (RX1_N in pieces);
    - the reference squarer row (reports UNJOIN; not looked at).
  - **sim/pair_skew.py's TX rows** listed TX?_P through C?01, before the swap. Now TX?_P goes through C?02 (pushed to the
    ECP5 with parity_check). tune.py reads those rows, so fin8's TX0 was not tuned; a refill fixes it.
- **Still running:**
  - fin6 (old code: likely poor);
  - fin10 (seed 11): J1-rip retry and FAN_MAX. Its RX1 still was not coupled ("0 steps" both ways): TX1, laid
    first, boxes RX1's J1 end in;
  - fin11 (seed 11): DRONECHIRP_PAIR_FIRST puts RX0/RX1 before TX1.
  - Autogates write gates/gate_fin10.txt and gate_fin11.txt.
- **Next, in order:**
  1. Take the best of fin8/fin10/fin11. Run `board.py --refill` on it in its run tree (tune now sees the swapped TX
     legs), then scripts/gates.sh.
  2. RX1 coupled: fin11's order, or have the pair pass retry a failed pair after ripping the pair that walls it.
  3. LOOP1 coupled: trial 17 laid it at 10 mm with 0 vias. In fin8 its ends grew until the run was 1.8 mm, and FAN_MAX
     refused it. Try END_GROW without the growth for it, or plan its U811/U812 ends.
  4. The walled nets: S_RX_SEL (U811.9/U711.9), INJ1_P (C825.1), F9PB_SCL_C (J902.3/D907.1), RX1_N. The POCKET ESCAPE
     pass found no via spot; plan a via per pin (routes.PIN_VIAS) after looking at each pocket (`POCKET` lines in
     route.log).
  5. Return vias: P2C_CLK/REFCLK's pair vias lack room. Raise their via cost (REF_COST) or give the pair-via room
     check a stricter ring; then the UNJOINED cases (ground via inside a 0.8/0.9 mm antipad).
  6. P30's final rule when the coordinator sends it. routes.p30_reserve is the provisional room (not in fin8-fin11).
  7. Then the hand-offs (S2f, S3b), --sync-values (R456 68 ohm, TX/RX swap: rebuild from the netlist), make_release
     RC2, the renders, the BOM diff (add R456 33->68, C25131), BOARD_COMPARISON.md.
- **Porting gen/pairs.py to the ECP5 board** (same router family):
  1. add the class `"pair": 0.29` to router.CLASSES and CLS;
  2. copy gen/pairs.py; it needs the Router's items/by_net/groups/lift/drop/track/via/polyline/rip/_kill/
     fit_cells/own_via_guard/restore_novia/lay/route_net, router.fit, and optionally Router.zone_keep and
     Router.gnss_parts (the P29 zones; gnss_keepouts stashes band/jack/inner/chan_ext);
  3. in autoroute's pair loop, call `PR.route_coupled(R, P, N, layers, layer_cost, max_pop, rip_ok)` first. On success,
     set `spec[P] = (..., coupled=N)` and `spec[N] = (..., hug_of=P)` and lay the ground return vias. Otherwise fall
     back to the old pass;
  4. in route_power, pop `coupled=` and call route_coupled when both legs are unrouted and bare (the repair);
  5. the pod's DIFF_W/GAP (0.20/0.151) and via offsets (0.4/0.42 mm, ground via 0.85-0.9 mm out) are constants at
     the top of the module.
  - Its synthetic tests: build/podfix/scripts/test_pairs.py (a wall, a forced layer change, a twisted pair) and
    test_band_s.py (a GNSS band crossed on In3 channels).
- **The lanes' polarity (13:20, coordinator's approval):** the twist was in the pads. The pod now swaps P/N at the TX
  DC blocks and the RX muxes' COM pins, with TXPOLARITY/RXPOLARITY set in the gateware. Details in the chat log.
- **pairs.py as it stands (about 14:30):**
  - The search is an A* over (layer, cell, direction), with a backward cost-to-go field as its heuristic (weight
    1.35). Goals carry their fan-out cost; a pair via needs ground-via room; the ends grow +2/+4.5 mm when walled in;
    fan-outs may take their own vias.
  - **Laid coupled on the board:** CLK_Q2P (28 mm, 1 via pair, ripping HEAT1_I) and CLK_Q0P (32 mm, 2 via pairs).
    CLK_Q0 is twisted in its pads (U103 Q0/Q0-bar against C203/C204) and was laid by going round.
  - **Not yet:**
    - LOOP0: its U712 end sits in a pocket on B, and the fan-outs fail.
    - TX0/TX1: the search runs out of steps. The cost-to-go field finds a way across the GNSS band (In3 channels);
      the real search, with its turn and via rules, does not.

### Pod fix agent 2's state (2026-11-26, from about 09:25; kept current)

- **Scratch (PF):** `/tmp/claude-1000/-home-jason-mnt-local4TB-2TBext4-frank-stuff-mudd-Quantum-FPGA-Brain-1-Jason/e3c52126-802b-4a09-82aa-866607a7aded/scratchpad/podfix`.
  Backups of every file changed: PF/p27/orig/. The dev tree for placement and planned builds: PF/p27/tree.
- **Round B gated:**
  - rw2 = rw3. Each has RX1_P in pieces (J1.9 walled by RX0_N's diagonal); pair_skew 21/25; --in2 passes;
    --return-vias 50 failures, GND VIA UNJOINED 8; DRC 0 violations, 2 unconnected.
  - rw1 is worse (REFCLK_N and P2C_CLK_P in pieces).
  - **SRC for the final rework: PF/rw2/hardware/DroneChirp-TXR.kicad_pcb.**
- **Done in the main tree** (not yet on a routed board):
  - P28 option Y: the schematic (U712/U812, C735/C835, R720/R721, R820/R821; nets LOOP?_T_P/N and G?_LDUM_P/N; the pod's
    channel 0 p/n swapped, see the chat log), ERC 0, pin audit PASS, net_check 69/69;
  - P27's option (a) legs (placement.ff_legs, TAP_* constants; routes.leg_ties; decap_plan.tx_flipflop's ground vias),
    U?12 and its parts placed under each balun;
  - the RX escapes (revb_plan.gtp_escapes);
  - anchors for eleven placer-placed parts the new nets would have moved;
  - J302, TP412, C728, C825 and C430 nudged.
- **P29 (GNSS keep-outs, 2026-11-26):**
  - routes.gnss_keepouts: per-net router zones for every ROUTE_PAIRS leg (3 mm band round G?_JACK/N1/S0/A0 on F/B;
    In2/In3 crossings only along right-angle channels; no via in the band, the 5 mm jack discs or the cans);
  - routing.own_via_guard applies them; tune.py's meanders keep out of them too;
  - the gate is `tools/launch_check.py --gnss-keepout` (S2e's; rw2 had 344).
- **The planned board** (PF/p27/tree, 820 parts): pcb_check --placement 0 items. Thermal 1.39 C (it was 1.40).
  Firmware gen/test pass. doc_check 0 stale.
- **The final rework** (PF/p27/launch_fin.sh NAME SEED; SRC rw2). It rips LOOP0/1, TX0/1, RX0/1, REFCLK, P2C_CLK,
  INJ0/1 and S_RX_SEL. PF/p27/autogate.sh NAME waits for a run and writes PF/p27/gate_NAME.txt via PF/p27/gates2.sh
  (pair_skew, return vias, --in2, --gnss-keepout, DRC).
  - fin1/fin2 (from 10:26): the pairs parted in the pair pass. A pair-debug trial (PF/dbg) showed every masked second
    leg walled in at its own end pad.
  - fin4/fin5 (from 11:20) add routes._partner_guard (the first leg keeps 0.9 mm from the second's pads), a roomier
    pair_mask (2.5 / 1.5 mm), the planned U?12 loop-line escape and the RX bends at J1. LOOP0's mismatch fell from 42
    to 17 mm; TX0 (50.8 mm) and TX1 (42.7 mm) are unchanged; RX0 went from 4.2 to 7.4 mm.
  - **Open:** the pair router cannot keep TX0/TX1 (and REFCLK, P2C_CLK) together across the board. Two ways out: route
    a pair as one fat centreline (the router's "fat" class, half 0.4 mm, keeps the corridor for both legs) and offset
    the two legs from it, or plan TX0/TX1's paths (J1 to C201/C202 and C301/C302, crossing the GNSS bands on In3
    channels).
- **fin1's result (12:10, the first P29 run; PF/fin1/hardware/DroneChirp-TXR.kicad_pcb; gates in PF/p27/gate_fin1.txt):
  P29 clean, but not a release candidate.**
  - 8 nets in pieces: +2V5_CML, SNS_SDA, TX_EN_3V3, INJ1_N, RX1_P/N, S_RX_SEL, TP_FF_B (GND is the usual false one).
  - Pair skew as routed: TX0 about 290 ps apart, TX1 250 ps. After tune and the refill, the gates
    (PF/p27/gate_fin1.txt) read:
    - **--gnss-keepout 0** (P29's router keep-outs work);
    - pair_skew 20 of 27, with TX0, the TX clocks, the tap legs, REFCLK and P2C_CLK passing. Failing: TX1, RX1, both
      loop lines, both loopback sums, sampler 1 + RX1;
    - DRC 1 violation (track_dangling) and 14 unconnected;
    - --return-vias 48 failures, GND VIA UNJOINED 8;
    - antipads: 61 shrunk, 1 below the floor (P2C_CLK_N In4, 0.62 at (50.70, 23.40));
    - --in2 passes.
  - fin2 was the same and is stopped. fin4/fin5 (the pair fixes) are still running, with autogate writing
    PF/p27/gate_fin4.txt and gate_fin5.txt. Expect TX0/TX1 to part there too.
- **The best routed board is still rw2** (21/25 pair_skew, DRC 0 violations, RX1_P in pieces), but it breaks P29
  (344 GNSS keep-out violations).
- **Next, in order:**
  1. **The pair router:** route each pair as one corridor: a "fat" centreline (half 0.4 mm, router class "fat") with the
     two legs offset ±0.175 mm from it, and the vias as pairs across it. Or plan TX0/TX1 by hand: J1's escapes,
     straight In3 crossings of the GNSS bands at x 16 (lane 0) and x 64 (lane 1), into C201/C202 and C301/C302 (TX0_N's
     68 mm, 3-via route in PF/dbg/pairs.kicad_pcb is the model). The second leg's failure to follow is reproducible in
     about 25 min with DRONECHIRP_PAIR_DEBUG=1 DRONECHIRP_STOP_AFTER_PAIRS=FILE.
  2. **The nets the new copper walls in:**
     - TX_EN_3V3 at U202.1, beside lane 0's Q feed via (22.60, 59.80) and L286;
     - INJ1_N from R385's new pad (lane 1's Q-bar injection tap, at x 64.5) to C826;
     - TP_FF_B from J302 (moved to (76.0, 55.6)) to R139: plan the line, or put J302 elsewhere;
     - S_RX_SEL to U712/U812 under the baluns (a planned via and an inner-layer run);
     - +2V5_CML: find the lost piece (the feeds' rail ends, L?88/L?91, TP412);
     - SNS_SDA.
  3. Then tune, --sync-values (a no-op: the rework builds from the netlist, whose values are current), --refill and the
     gates (PF/p27/gates2.sh: pair_skew, return vias, --in2, --gnss-keepout, DRC).
  4. Then the hand-offs: the board to the coordinator for S2e (EM p5/p6, s2c_fix_reruns.sh) and S3b (dc, pdn, jitter,
     cavity, --pcb-json, --tag fix); then make_release RC2, the renders into docs/images/revb/, and the BOM diff
     (PF/p27/bom_diff_rc1_rc2.txt is ready).
- **Models of this geometry:**
  - PF/p27/pod_legs.py (the tap helper's line-with-taps wrapper at 3.75 Gb/s), loop on: balun 312-316 mV against the
    ideal's 310-315; loopback eye 183-188 mV, 200-208 ps;
  - sim/p28_options.py --geom PF/p27/p28_geom_pod.json --tag podfix2 (build/p28_options_podfix2.json; its figure in
    PF/p27/simroot, not docs/).

### Next: the flip-flop legs (P27) and the loopback stubs (P28), for the final rework (2026-11-26, the pod fix agent)

Decided by the coordinator on 2026-11-26 and not yet built.  Everything below goes into ONE final rework from round B's
best board (or round A's, podfix/roundA.kicad_pcb), then thermal and firmware gen/test, then the gates.

- **What is there now** (planned copper since RC1, all four legs alike; board mm):
  - U201's Q pin is at (15.52, 58.26) and its Q-bar pin at (15.02, 58.26).
  - Each pin runs straight down 1.40 mm at 0.20 mm into its DC block's line-side pad: C209.1 at (16.30, 59.76),
    C211.1 at (14.24, 59.76).
  - Off that pad hangs a 5.3-5.5 mm open chain:
    - the choke's pad at 1.20 mm (L286.2 / L289.2, 0603);
    - the loopback tap at 2.81 mm (R205.2 / R206.2, 20 ohm 0402);
    - R284 / R285 (330 ohm) at the open end.
  - Lane 1 is the same about the board's centre line: U301 at (67.27, 56.80), T301 at (67.27, 64.10).
  - S2d's tap_branches.py fails it on the land spec.
  - The balun pins: T201.3 (Q side) at (16.54, 62.39), T201.5 (Q-bar side) at (14.00, 62.39), T201.4 GND between.
- **The leg pattern** (the ECP5 tap helper's, board-neutral; in S2d's model it reproduces the ideal: balun eye 305-308
  mV against 306, loopback eye 193-195 mV at 138-144 ps).  Per flip-flop, Q and Q-bar mirrored about the chip's centre
  line, 0402 taps, 0603 chokes, F.Cu over In1:
  1. each pin keeps its 1.4 mm straight run at 0.20 mm; the line then goes 0.29 mm and turns OUTWARD (away from the
     pair's centre line), runs 3.42 mm along the flip-flop's bottom edge (just clear of its courtyard), turns toward
     the balun and runs 2.73 mm down beside the balun's outer edge;
  2. the DC block lies across the foot of the down-run pointing inward, its far pad joined to the balun pin straight
     along the pin row (1.44 mm centre to centre);
  3. Q, in order from the pin:
     - R?05 at 3.87 mm (outer side, far end up, C?08 beside its far pad, outward);
     - the corner at 4.82 mm;
     - R?84 at 5.26 mm (outer side);
     - the choke L?86 at 5.69 mm on the INNER side, on a 0.30 mm arm of 0.40 mm, its far end by a via to the bias
       feed on the other side;
     - (the ECP5's 1 k test tap at 6.33 mm: the pod has none on this line);
     - the block's pad at 7.55 mm;
  4. Q-bar:
     - R?06 at 3.87 mm;
     - the choke L?89 at the corner on the OUTER side, its pad against the corner, its feed on top;
     - R?85 at 6.33 mm (outer side);
     - the block at 7.55 mm;
     - (either choke placement, whichever the board allows);
  5. every tap's line-side pad edge against the line: pad centre 0.415 mm from the line's centre, no arm; taps on one
     side at least 1.07 mm apart, staggered across the line; never two taps on one arm;
  6. +5.11 mm on each leg, mirrored, so the legs stay matched.
  - On the pod the down-runs land where each choke's bias chain stands today: L287/R287 at (19.1-20.3, 62.0) and
    L290/R290 at (10.5-12.0, 61-62), lane 1 likewise.  Those move outward.  The bottom under the chips is free but
    for each NB7V52M's decoupling row (C298/C205/C206 at y 59.7-60.0, P26: keep within 1 mm of VCC).
- **The loopback taps and the muxes (P28):**
  - the C?08-to-mux line sets the flight band's ripple with the loopback deselected (S2d, build/loopback_stub.json:
    4 mm 3.2/3.6/4.4/6.2 dB rows A-D, 20 mm 3.4/5.5/7.6/10.8);
  - decided:
    - lane 1: U811 about 4.5 mm east (revb_plan.MUX[1] to about (59.0, 58.4)), C?08-to-mux 6 mm or less, then matched.
      C825 moves out from under it, and U811's decoupling, its paddle vias and the planned sampler crossing
      (revb_plan.mux_lines) move with it.  Sampler 1's lines become about 12-13 mm and RX1 grows 4-5 mm;
    - lane 0: U711 to x 28-30 (revb_plan.MUX[0]) for 13-15 mm.  R710-R714/C722 are re-placed only as far as
      needed, with the sampler D taps kept on their lines; send their new geometry to the coordinator for
      tap_branches.py.  Sampler 0's lines become about 7-9 mm and RX0 grows about 10 mm;
  - open: the tap helper's option (a): R?05/R?06 under the pins with their far pads on F-to-B vias, and C?08/C?10
    and the mux on the bottom under the chip and balun.  The pod's bottom is open there (asked and answered
    2026-11-26).  Wait for the coordinator's word before choosing it over the outer-corner taps (5.5 mm apart,
    C?08/C?10 about 9.5 mm apart) plus the agreed mux moves;
  - held: C?08 at 1 uF instead of 100 nF, until S2d's model of it comes.
- **Then:** thermal (the muxes and samplers sit in the heater groups), firmware gen/test, pair_skew on RX0/RX1, the
  loopbacks and the sampler legs, tap_branches.py on the legs (or the geometry to the coordinator for S2e), the
  gates, and board.py --sync-values and --refill.

### The GNSS strip and the samplers, by hand (2026-11-24)

![the strip and the sampler row, placement](images/revb/placement_strip_samplers.png)

`gen/revb_plan.py` draws it once; `gen/placement.revb_parts` places the parts by it and `gen/routes.revb_copper` lays
its copper, before anything else, each segment checked exactly against what is already there.

- **Every LNA stage is laid the same way**, in a frame of its own (signal +a, supply side +b), turned 180 degrees where
  the can's chain runs the other way:
  - the 8.2 nH stands upright between SAW and LNA: 1.4-1.8 mm between their courtyards, too little for an 0402 lying
    in line;
  - the SAW's OUT runs to the inductor's lower pad, its upper pad to AI along AI's own axis;
  - AO leaves along its row, runs 1.2 mm, then rises to the next SAW's IN;
  - VCC (out along +a, then up) and PON (straight up) meet on a rail 1.75 mm off the chain. The rail runs back over
    the stage to the ferrite (upright, over the SAW), with the 10 pF and the 100 nF hanging from it;
  - a via at every ground pad: each LNA ground pin, each capacitor, the SAW's three ground pads tied to two vias.
- **The LNAs were turned 180 degrees** from the first rev B anchors, in the same places. Each AI had faced away from the
  SAW feeding it and each AO away from the next SAW, so no chain could be laid.
- **Three In2 crossings a lane**, each with a ground via beside each signal via:
  - the U.FL, its ESD diode and 33 pF outside the can, into the input can;
  - LNA2's AO from the input can into the output can, through the 10 dB pad, which stands inside the output can;
  - LNA4's AO through the 33 pF in the output can's corner, out to a via beside the sampler's D pin.

  The top layer inside the cans and every via there belong to the chains alone. No track runs on B.Cu over an In2
  crossing: B.Cu's ground fill is its near reference.
- **The samplers face the fanout.** U710 (above the fanout's top-left Q1) and U810 (beside its right-side Q3) are both
  at rot 0, CLK pins down. Their two clock legs are laid by plan on the top layer:
  - each leg's 100 ohm pull-down stands at the driver's end; on a leg 0.5 mm from the other, its pad sits 0.27 mm off
    the leg's centre line, away from the other leg;
  - each leg's 100 pF block stands at the sampler's end.
- **The fanout's Q0 and Q2** cannot reach their flip-flops on the top layer: Q0 would cross flip-flop A's D input or
  its legs, and Q2 would cross sampler 1's clock. Their pull-downs stand at the pins, each leg drops to a via, and
  the router takes them across the sampler row on In2 (routes.IN2_FIRST: In2 at a quarter of the other layers' cost).
- **The LNAs' LDO** (U901) sits in the corridor between the output cans with its shunt and capacitors, not at the cold
  end.
- **Each flip-flop's** VT bias stands up-left of it, clear of D and D-bar's way up to the TX lane. Its loopback blocks
  stand at the taps, and its 330 ohm injection taps beside their nodes.

### Round four (2026-11-25): rows C-7 and D-6, the op-amp by section

Approved in CLAUDE_CODE_CHAT.md Prompt 32: the new rows, the TLV9064 gate swap, a re-place and re-route.

- **Rows.** Row C is chain C-7 (hp650): new values only, so not one of its parts moved. Row D is chain D-6: D-5 and a
  Mini-Circuits LFCV-1450+ (FL?401) ahead of its LFCG-1800+ (now FL?402), in both channels. The row's last two parts
  stand beside the outgoing switch (above, and `bank.ROW_PAST`, `bank.INLINE_SNUG`).
- **The LFCV-1450+'s footprint**, `MiniCircuits_JV1210C_PL-307` (`gen/footprints.lfcv_pl307`), is PL-307 read off the
  data sheet's drawing (docs/research/REVB_PARTS.md section 4). It is consigned (JLCPCB C4989879 has none).
- **The gate swap** (`gen/sch_heat.UNIT`): each heater loop takes the TLV9064 section nearest where its lines go.
  - The op-amp lies with pins 1-7 (sections A and B) facing south and 8-14 (C and D) north. Each section's output is
    its outermost pin and its + input its innermost, beside the supply pins.
  - Loop 1's transistor (Q501) is north-east: section C. Loop 2's (Q502) south-west: A. Loop 3's (Q503) south-east:
    B. Loop 4's (Q504) west: D, as before.
  - The named nets (HEATn_SET, HEATn_I, THERM_N) and the pMCU's pins are unchanged; only the unnamed Net-(U501x-...)
    moved. ERC 0. tools/net_check.py's heater 1 path now runs through pins 10 and 8.
  - The gates stand beside their sections (`placement.ANCHORS`): U503 (loop 2) and U509 (loop 4) 6 mm west of the
    op-amp, at rev B's first two gate sites; U502 (loop 1) and U504 (loop 3) 8.3 mm east.
  - At 6 mm east the gates stood in the squarer's REF IN corridor. The placer had then moved C101 4 mm from the
    LTC6957's IN+ pin, and Net-(U101-IN+) failed in the RF stage of each route of the first campaign (stopped after
    its first minutes). C101, C102, R103 and R104 are now placed by hand where rev B's placement had them.
  - Loop 1's 100 ohm (R504, section C's output to Q501's base, 30 mm north) is placed by hand north-east of its
    section. Left to the placer, it went 20 mm north into the clock section and pushed C112, C121, R107 and C828
    off their places.
  - The resistors south of the pMCU (R427-R430, R435, R436, R536, the four feedback 1 k and R515) are placed by
    hand where rev B's placement had them (`placement.opamp_parts`). With the feedback 1 k now serving other
    sections, the placer had dealt the cluster afresh. In the first full campaign (16 seeds) DET_A was then walled
    in at R427 in every route, and DET_B at R428 in some.
- **The op-amp's passives, each section's under its own pins** (`placement.opamp_parts`). Until now nine stood in one
  row on the south side, and pin 3's + net crossed pins 1 and 2's lines: U501A-+ was unjoined in every route.
  - On top, each section's 1 nF lies along its row under its output and inverting pins, one pad under each, so each
    pin's line drops straight onto its pad. `routes.row_pad_vias` gives both pads a via on the far side, where the
    lines leave for the 100 ohm and the 1 k (which the placer places).
  - On the bottom, under the chip, each section's + group: the 4.7 k to ground straight under the + pin, the 1 uF
    beside it, the second 16.9 k outermost so its other end leads away. Section C's 1 uF stands one step further
    north, on the chip's centre line, because the heater R532 lies beside the group. Under section C's own pins it
    had taken the spot of a far via of the 1 nF above it (those vias go through the board).
  - `routes.plus_vias` takes each + pin inward to a via under the body and a bottom-layer stub to its 4.7 k.
  - Loop 4's first 1 uF (C515) stands on the bottom beside its second 16.9 k. On top, among the gate U509's fan-out
    and its line to the first 16.9 k, a planned build found its pad walled in.
  - The op-amp's 100 nF (C514) now stands under its +3V3 pin. The placer had parked it 33 mm away, beside U508's own.
  - The op-amp is no longer fanned out (`routes.NO_FAN`): fanned, its vias landed on the 1 nF parts' far side and
    left them none.
  - In a planned build every one of the op-amp's nets, and each loop's node between its two 16.9 k, routed whole on
    its own.
- **Thermal** (`python3 sim/thermal_layout.py --show placed`): with row D's LFCV-1450+ the worst lab-to-flight swing
  was 1.88 C (row B.D's integrated parts, now the LFCV and LFCG together and 3 mm further down, +1.88 C in prop wash).
  The limit is 1.6 C.
  - A coordinate search over the heaters and BCP56s, each within 1 mm of where it stood (0.5 mm steps, the hottest part
    no hotter), found 1.56 C, but only by moving R521 under the pMCU and Q501 and Q503 by their drive resistors; with
    those held, 1.59 C.
  - Channel B's row D 1 mm further in (-10.5 instead of -11.5) gives 1.71 C alone. With it the search moved seven
    elements: R509 (-0.5, 0), R529 (0, -0.5), R531 (0, +1), R532 (0, -1), Q502 (0, -1), Q503 (-0.5, -0.5) and Q504
    (0, -0.5) mm, x right and y down. Q503's drive resistors R526 and R527 moved with it.
  - **Result: worst 1.54 C (prop wash and hot day alike), hottest part 85.1 C on the hot day**, as before.

### The routing plan (2026-11-24; fully routed 2026-11-25)

![rev B copper, top](images/revb/copper_top.png)

`python3 gen/board.py` lays the planned copper, then routes the rest with CostasLink's grid router and its rip-up
repair.

**State, 2026-11-25 (round four): fully routed.** Four campaigns, `DRONECHIRP_REPAIR_S=5400`, each change below
tried on 16 seeds side by side (nets left besides GND, which the fill joins):

| campaign | what changed | first pass, in pieces | left after the repair |
|---|---|---|---|
| A | rows C-7 and D-6, the gate swap, the op-amp by section | 11-18 | 3-7; DET_A in every seed |
| B | A, with the resistors south of the pMCU where rev B had them | 11-16 | 1-4; seeds 5 and 11: SPI_SCK only |
| C | B, with the router's lead nets fixed (SPI_SCK, SPI_MOSI, G1_INJP) | 10-16 | 1-5; seed 3: SPI_SCK only |
| D | C, with SPI_SCK routed before the short hops | 8-13 | seed 1: none (the rest stopped) |

- **The board is seed 1 of campaign D**: `COSTASLINK_ROUTE_SEED=1 DRONECHIRP_REPAIR_S=5400 python3 gen/board.py`
  rebuilds it (`build/route_seed1.log`; the defaults of `DRONECHIRP_LEAD` and `DRONECHIRP_EARLY` are the campaign's).
  Rebuilt in the main tree, it came out identical to the campaign's run: 5886 tracks, 1822 vias.
- **DRC** (`tools/pcb_check.py`): 0 unconnected items, 0 parity; no clearance, short, hole or courtyard errors. Left:
  the silkscreen items (199 overlaps, 199 over copper, 9 at the board's edge) and J1's reference text height.
- The op-amp's nets, U501A-+ among them (unjoined in every round-three route), joined in every seed of every campaign.
- G1_INJP (lane 1's injection) was left in most routes of A-C; seed 1 joins it.
- Pictures: `docs/images/revb/copper_*.png` (with the op-amp and row D's end close up).
- **The samplers' clocks against the TX flip-flops'** (docs/gnss_timing/GPSDO_LESSONS.md section 5; planned lines,
  the same as round three's): each sampler's (ADCLK944 Q1/Q3, 100 pF, CLK) is 8.2-9.5 mm on the top layer with no via;
  each TX flip-flop's (Q0/Q2) is 28.9-36.7 mm, 23.7-30.8 mm of it on In2, with 2 vias a leg. That is about 170-200 ps
  more delay on another layer, not the equal side-by-side lines (about 25 mm each) FRONTEND.md 1.4 assumed. The TX pairs
  also differ leg to leg: lane 0 by 2.6 mm, lane 1 by 3.6 mm (about 18 and 23 ps).

**Round five (2026-11-25): release-clean.** Two steps run on the routed board, in `gen/board.py`'s refill step after
the router, so the route is the same with them or without:
- **Each clock pair's legs matched** (`gen/tune.py`): a leg is measured pad to pad along its copper, through its DC
  block, each via counted by the depth it spans (In2 is 1.28 mm down). The short leg of a pair more than 0.25 mm off
  gets meander bumps, up to 0.45 mm high, centred on its longest straight runs, each clear of every other net's copper
  by 0.2 mm (0.16 mm where that leaves no room; the classes' rule is 0.15).

  (Its table of the clock pairs "matched to 0.00 mm" was a length rule and stale: see "The pair-skew, power and
  return-via fix" above, and the release's PAIR_SKEW.txt.)

  The router lays each leg of a pair on its own, so the TX pairs' legs run about 2.5 mm apart on In2 and REFCLK's take
  3 and 8 vias: matched in length, not coupled. Accepted as they are (2026-11-25): each leg is a 50 ohm line over
  ground on its own, so the pair is about 100 ohm differential; the legs are matched to 0.00 mm; coupling would only
  add common-mode rejection.
- **The silkscreen** (`gen/silk.py`): each reference placed where it touches no other silk and no exposed copper and
  stays 0.35 mm inside the board, at 1.0 or 0.8 mm (the rules' minimum), else hidden. The connectors and jacks (J*) and
  the LEDs (D402-D404) go first, with wider rings round them. Footprint silk off the board (the SMA jacks' barrels) is
  trimmed, and a footprint's silk line over another part's exposed pad is cut round it (118 lines: outlines of
  close-set parts, and each shield can's outline over the clips of the can beside it). The can's own outline
  (`footprints.shield_can`) is broken at its six clips. 320 references stay on the board, 397 are hidden; every
  connector, jack and LED reference kept its place. DRC: 0 items.
- `mfg/make_release.py` reads `hardware/checks/drc.json` for its DRC item (when it is newer than the board) instead
  of listing it always.
- **L2106 and L3106** (LQW18AN20NG00D, 20 nH 2 %) take JLCPCB's other listing of the same part, C521747 (2290 in stock),
  for C77124 (97): `parts.LCSC_ALT`.

**Round seven (2026-11-25): telemetry and test access (docs/TELEMETRY.md), and row D's chain D-7.**
- **The schematic** (`gen/sch_telem.py`, drawn on the sheets whose nets it touches): REF_MON (the LTC6957-1's OUT2
  through an SN65LVDS2 at VIO to S4), Vtune's TLV9061 buffer, two more ADL5904s (the reference's and the bit clock's
  levels), a TLA2528 ADC at 0x10, TMP1075s at 0x50 and 0x51, a BME688 at 0x76, an LSM6DSO at 0x6A, TRIG OUT (S5, a
  74LVC1G17, 33 ohm, an MMCX), seven RF and clock test points behind 470 ohm pick-offs (1 k and no U.FL since, below) (MMCX; U.FL in the clock
  section), the LMK1D1204's spare OUT2 to a U.FL, U.FL pick-offs at both samplers' D inputs, 16 test pads.  Row D is
  chain D-7 (hp200, two LFCV-1450+, LFCG-1800+; the lpg4 went).  ERC 0; net_check 51 paths, 0 problems; the pin audit
  PASS (0 power, 0 pairs: round six's 46 and 6 were stale references and missing tables, listed in its config).
- **The placement** (`gen/placement.py`):
  - the clock section's new chips (U105-U108, the ADC, U514, the IMU) on the bottom under it, their passives with
    them (`host_side`, `SIDE_HOSTS`: only those chips; every existing part keeps its side);
  - the test points by what they watch: FF A/B MMCX at the board's sides beside the baluns, POST A/B by the
    attenuators, U.FL in the clock section (two on the bottom); TRIG OUT, its buffer and the BME688 at the cold end
    (outside the cover); U515 by the PTC; the test pads a 4 x 4 grid below the pMCU;
  - each spot the free one nearest its target by the placer's own blocked() test (scratch `refind.py`);
  - a test pad hosts nothing, and the new chips host a shared net's passives only after the chips that had them;
  - two snug inline parts in a row (D-7's LFCVs) start GAP / 2 apart, not overlapping;
  - channel B's row D back to -11.5 mm (D-7's LFCVs sit beside row C's arms); the outgoing switches 3.6 mm lower
    (`bank.SW2_DROP`: D-6's long row had put them there, and their bottom-side support sits under the rows' LFCGs).
  0 courtyard overlaps over 753 parts.  Thermal on this placement: 1.52 C, hottest part 85.1 C.
- **Items 12-13 and the F9P links** (Prompts 41-42; the F9P side rebuilt the same day to the coordinator's spec,
  docs/research/STORAGE_AND_F9P_LINK.md 3-4, PARITY item P12): J406, the Cube Orange's TELEM2 (Pixhawk GH-6), at the
  cold end's left step, its opening off the board's edge, its two 74LVC2G17s below it; J901 (F9P A) at the right step's
  right edge and J902 (F9P B) at its top edge, their openings out past the tongue (J902's plug clears the tongue's
  corner), their ESD diodes at their pins (anchored by net, `NET_ANCHORS`: two-pad parts' numbers move whenever a sheet
  gains a part); the two TCA4307s and F9P B's TIMEPULSE receiver in the cold end's empty bottom band between them and
  J1.  The GH headers may reach the board's edge (EDGE_KEEP's exception, as the SMAs).  TRIG OUT moved to the far end's
  right corner beside OUT B (a scope's trigger next to the channel it triggers on), its 33 ohm between the buffer and
  the jack.
- **The fast lines' taps** (2026-11-25): the pick-offs the placer had hung 9-11 mm off their lines (on flip-flop A's and
  B's 3.75 GHz clocks, and on both samplers' D feeds) now stand on the bottom at a via each line already has (Q0's and
  Q2's In2 escapes, the D feeds' vias beside the pins), their line pad 0.95 mm from it (`revb_plan.taps`, laid by
  `routes.revb_copper`); J103 and J702 moved to the bottom beside their taps, and U107 (the clock's ADL5904) beside its
  tap, off U103's paddle.  In the first routes of round seven Q2's leg had left In2 for a 50 mm detour to its tap.
  The planned tap and pair lines take their parts' side (B.Cu for the bottom jacks; a pair with parts on both sides is
  the router's).  A passive the side rule put below passes that side on to the next part hung off it (an ADL5904's
  4.02 ohm hangs off its DECL capacitor, and had gone to the top 9 mm away).  REFCLK's OUT2 capacitors and termination
  stand beside J104, below.
  0 courtyard overlaps over 803 parts; thermal 1.52 C, hottest 85.1 C.
- **Prompt 45 (2026-11-25): no U.FL for a field connector, and U.FL only where no MMCX fits.**
  - GNSS_IN_0/1 (J701, J801) are edge SMAs (BWSMA-KWE-Z001, as REF IN and the outputs) on the long edges nearest
    their lanes' cans, just below the cold slot: J701 at (6.4, 30.5) rot 180, J801 at (73.6, 30.5) rot 0, each 0.3 mm
    clear of the heater, TMP117 and capacitor beside it (R509, U505, C510 on the right).  About 24 mm of 50 ohm line
    each, which the U.FL had not needed (about 0.1 dB at L1, before the LNAs).
  - Test points: J102 (REF SQ), J702 (SAMP 0) and J802 (SAMP 1) are through-hole MMCX (BWMMCX-KE).  J802's nearest
    spot free on both sides is (67.25, 49.0), 22 mm from its tap; its line runs after the pick-off resistor, so it loads nothing.
  - J103 (CLK 3G75, the 3.75 GHz clock's pick-off at Q0's In2 via) and J104 (REFCLK, the LMK1D1204's OUT2): a
    BWMMCX-KE is through-hole and needs both sides free, and the placer's own test (`blocked()`, scratch `refind.py`)
    found no such spot within 26 mm of either (the clock section is full on top and below).  So they are Samtec's
    vertical SMT MMCX, MMCX-J-P-H-ST-SM1 (C3174373, 6 GHz), on the bottom beside their taps where the U.FLs stood
    (`footprints.mmcx_smt`: Samtec drawing MMCX-J-P-X-ST-SM1 rev E's recommended layout, a 1.20 mm centre pad and four
    ground pads in a 3.95 mm square, 1.35 mm apart, their inner corners cut by a 2.50 mm circle).  **No U.FL is left
    on the pod.**
  - The cover's roof slots for the GNSS U.FL cables are gone; its side walls and skirts have a 10 mm notch at each SMA.
- **The routing rework (2026-11-25):** round seven's first full campaign (twelve seeds; nine stopped once the picture was
  clear) left 38-44 nets unjoined (round six: 0), most of them walled in at their pins, in three places: J1's S lines
  and the cold end; the clock core (the PLL's, the reference buffer's and the squarer's pins); the heater op-amp and the
  test-pad grid.  The changes:
  - the 16 test pads beside their own sources (the rails in their In2 pours or by their regulators, the ADC's spares by
    the ADC, the bus, SPI and PPS round the pMCU), not a 4 x 4 grid below the pMCU that drew 14 nets across the board;
  - the slow ADC (U412), REF_MON's receiver (U105), DET_REF's detector (U106) and the clock section's TMP1075 (U514)
    out of the clock core (x 30-58, y 54-92) on the bottom, which is the clock chips' escape vias' and the pMCU's lines';
  - REF SQ, SAMP 0 and SAMP 1 Samtec SMT MMCX on the bottom where their U.FLs stood: as through-hole MMCX they had
    pushed U102's OSCin network (R106-R108, C109, C114, R419) and sampler 0's R710 9-10 mm off their pins;
  - no +3V3 pour on In2 under the tongue (`routes.IN2_POURS`; DRONECHIRP_3V3_TONGUE=1 brings it back): its In2 is
    ground fill that J1's pin field can escape through; the tongue holds seven +3V3 pads, which tracks reach.  The
    cold end had been F.Cu and B.Cu alone for round seven's added S lines.
  - (second step) DET_REF's pick-off on the reference pad's output (REF_PAD), before the 100 nF, not on the squarer's
    input (it had made U101's IN+ a branch, in pieces in every seed); REFCLK's 49.9 ohm turned so its pad meets the
    100 nF's; S0 labelled S_TX_EN.  Tried with them and undone (the first pass went from 42-48 to 46-52): the F9P
    buses' TCA4307s by their connectors, and the clock's ADL5904 east of the core.
  First-pass counts on the way: 52 nets in pieces (the first campaign), 44 with the pads, chips and pour changes
  (twelve seeds, 39-46, against 43-48 with the old pour), 42-48 with the SMT jacks; after the main repair 31-37 (four
  seeds), and the repair was recovering about ten nets an hour.  Still in pieces in every seed: J1's S lines and the F9P
  buses (the cold end), LOOP0_P and G1_INJP (round six's B.Cu diagonal through the clock core, now under round seven's
  taps, detector and test jacks), REF_SQIN, REFCLK2_NT, DET_CLK_DECL, and BAND_B_V1N.
- **Six layers (2026-11-25, the coordinator's lever (b), a showstopper fix Jason pre-approved):** JLCPCB's
  JLC06161H-7628, DroneChirp-ECP5's stack (`gen/board.STACKUP`; its numbers once, shared, in `sim/rf_lines.STACK6`):
  F.Cu, 0.2104 mm prepreg, In1 (ground), 0.4 mm core, In2, 0.2028 mm prepreg, In3, 0.4 mm core, In4 (ground),
  0.2104 mm prepreg, B.Cu.
  - The top dielectric is the four-layer stack's, so the F.Cu lines (CPWG 0.29 mm, 0.25 mm gaps, over In1) and the
    rows' copper are electrically unchanged; the rows as laid have no In2 piece (checked on the routed copper), so
    rows A and B's as-laid refit carries over.
  - The planned In2 50 ohm lines (each lane's N1 and O1 crossings, the G0/G1 D feeds) go from 0.29 to 0.22 mm
    (`revb_plan.W_RF_IN2`, `rf_lines.IN2_W`): asymmetric stripline, 0.2028 mm above In3's ground fill and 0.4 mm below
    In1 (IPC-2141, er 4.4).  On four layers their near reference was B.Cu's fill at 0.21 mm.  In3's fill must lie under
    each of them and 3 widths beyond each edge (`tools/launch_check.py --in2`, shared): the router keeps In3 tracks
    1.07 mm and other vias 1.2 mm off them.
  - The router has In3 as a fourth signal layer (index 3, so F 0, In2 1, B 2 keep their meaning): the slow signals
    take it at nearly B.Cu's cost (1.1 against 1.0), the RF nets at 2.0.
  - **The inner ground fills (for the heaters' budget):** In3's over the regulated zone only, In4's over the zone less
    8 mm along each slot (`board_info.IN4_BELT`).  Over the whole board the cold end and the SMA end became better fins:
    in prop wash at 0 C the four loops needed 7.56 W against the 7.2 W budget; with In3 and In4 over the zone 7.22 W;
    with In4's belts 7.05 W (four layers: 7.09).  The worst lab-to-flight swing is 1.40 C (four layers 1.52), the
    hottest part 80.5 C (85.1), and the loops regulate from -1.0 C to 41.5 C air within 7.2 W (-0.7 C).  Outside the
    zone In3 carries only tracks (the S lines' escape, returning through In1) and In4 nothing.
  - The SMA launches' voids cover In1-In4 and B.Cu.
- **The cold end 1 mm longer, at its top (2026-11-25, round seven):** the body starts at y 12, flush with the Brain-1's
  edge, not 1 mm past it (`outline.TONGUE[2]`).  J901, F9P A's GH-6 on the right edge, spans 10.96 mm with its mounting
  pads; between the old edge (y 13) and the cold slot (y 24) one pad was 0.48 mm off the board.  Now 0.52 mm clear of
  each.  Opal Kelly's drawing has nothing at or over the Brain-1's Port B edge outside the connector: its corner holes
  and VIO LEDs stand 3-11 mm in, under the cutaway either side of the tongue.  **The zone is placed in absolute
  coordinates** (the anchors in `gen/placement.py`, the chains' and clocks' plan in `gen/revb_plan.py`, the In2 pours
  in `gen/routes.py`), not as offsets from the cold slot: a future outline change should be planned at the tongue end,
  as this one was, not by moving the slot and the zone.
- **The placement gate (2026-11-25):** the six-layer campaign's DRC found round-seven parts on planned lines (J202 and
  J302 on rows AA's and BA's inputs, TP415/416 on their outputs, R455 on D301's line, U106's paddle via against
  ROW_BC_OUT), the GNSS SMAs' legs over the cold slot and J901's pad off the edge.  The placer's test compared
  courtyards only, exempted the edge connectors and never tested anchored parts against the slots.  Now every pad of
  every part is held 0.3 mm from the edge, the slots and the cutaway (`Plan.blocked`), and before any campaign
  `tools/pcb_check.py --placement --board <planned board>` (DRC on the placed board with its planned copper,
  `gen/board.py --planned`) must report 0 items besides unconnected ones and track ends.
- **The pins the six-layer router walled in every time** have planned escapes (`revb_plan.escapes`: a short track and
  a via at a spot clear of the plan, every pad and the In2 lines' reach): lane 1's injection at R813, C827 and C825; the
  slow ADC's VTUNE_MON; the rail monitors' ISNS_RF and the GNSS LDO's +2V8_GNSS under J902's pad row.  The squarer's
  OUT1- runs up past OUT2-'s pin before turning to its DC block, and OUT2- leaves by a via (REF_OUT2N had been shut in
  by the old diagonal); C152 and R142 turned so REFCLK2_N's run no longer passes between the NT pads; R121 and R122
  swapped (U104's IN1_P escape had shut in pin 4); C150 moved off the Q2 tap's line.  In the second six-layer campaign
  (finals 7-10, the best two DRC-clean but for 9 unconnected items) the fan-out pattern still left the same pins
  without a via (U410.12, U411.2, U412.14, U504.2, U905.1): for those five chips (`routes.FANOUT_FALLBACK`) the fan-out
  now ends with a search for any via spot within 2.4 mm that a straight line reaches (on every chip it walled in
  28-31 nets in the first pass, the transceiver's RX1 pair among them, against 22-24); R121's and R122's ground pads
  share a planned via; `DRONECHIRP_REPAIR_MORE=n` adds up to n wider repair passes (twenty walls, three levels down)
  while each still joins something (the main repair had finished its two rounds in 25 of its 90 minutes).  Third
  campaign: finals 4-8, the best DRC-clean but for 3 (U410's +3V3 pin 16 and S_F9PA_SDA in every seed); then READY's
  and SDA's pull-ups by U903 swapped (R914 level with READY's pin 5, R910 below it: the two lines had to cross) and
  U410's pin 16 given a via into In2's +3V3 pour beside its notch.  Fourth campaign: finals 3-9, the best (seed 3) DRC
  clean but for U410's +3V3_RF and +3V3_PLL sense pins, whose fan-out lines end under J902's pad row: each given a
  planned via there.  Fifth campaign: finals 3-8, the leftovers wandering among the cold end's right corner's nets (the
  F9P B lines, the rail monitors' sense lines, +5V at the LDOs): that corner held J902's pad row on F.Cu, which no via
  may pass, over both rail monitors on the bottom.  So U411 (the second rail monitor: +3V3, +5V, the GNSS LDO's
  +2V8; its shunts are on the tongue and in the GNSS strip's middle) went to the cold end's near-empty left half, (22,
  17) on the bottom, with its decoupling.  **Sixth campaign (2026-11-25, 22:35): first pass 16-20, seed 8 joined
  everything**; its one DRC item, a 0.975 mm REF_OUT2N stub doubled on the planned escape out of U101's pin 9 (its end
  mid-segment, so "dangling"), was removed and the board refilled with the project's rules: **DRC 0 items** (0
  violations, 0 unconnected, 0 parity, 0 pads without a net), every In2 50 ohm line over In3's fill.
- **GNSS input entry (the ECP5 board's outer entry, considered and left out, 2026-11-25):** each lane's input runs 34.1
  mm from its edge SMA to the first SAW (24.3 mm on F.Cu along y 28.8, 9.8 mm on In2 into the can's inner end, 2 vias),
  0.31 dB at L1 and 0.25 dB at L2 by the board's line model (filters_bank.cpwg).  Entering at the can's outer end, as
  DroneChirp-ECP5's `revb_plan.ENTRY = "outer"` does, would make it about 18 mm, 0.16 dB: 0.14 dB saved at L1, 0.12 at
  L2, under the 0.15 dB that would pay for turning the input can's four stages end for end (do-not-move parts) and
  redrawing the chain's planned copper.  The coordinator agreed: the pod keeps the inner entry.
- **The test points' pick-offs are 1 k** (2026-11-25, the ECP5 board's correction: 470 ohm into a 50 ohm instrument
  shunts the line with 520 ohm, 0.41 dB): 1 k costs 0.21 dB with an instrument on it and 0.02-0.23 dB (100 MHz to
  1.5 GHz) with the jack open as in flight, its centre pin, trace and the resistor's far pad about 0.5 pF beyond it.
  FF A/B, POST A/B, REF SQ, CLK 3G75 and SAMP 0/1.  The FF tap is in sim/as_laid_rows.Ends.line_in as laid (shared),
  both channels' two taps in sim/budget.py's output chain (IL test_taps 0.41 dB) and ahead of the detector.  The two
  detector feeds keep their own pick-offs (DET_REF 330 ohm, DET_CLK 470 ohm into 49.9 ohm): the ADL5904s need the level.

**Round six (2026-11-25): the PTC, the JLCPCB placement checks, the rows as laid.**
- **The 5 V PTC is an ASMD1206-200** (C135342: holds 2 A, trips at 3.5 A; the same 1206 footprint). The ASMD1206-150
  held 1.5 A, under rev B's 1.78 A with the heaters at their 7.2 W cap (sim/budget.py, now rev B). Seed 1 rebuilt:
  the copper is round five's, item for item (6530 segments, 1811 vias); DRC 0 items; ERC 0; the netlist differs only
  in F401's fields. Thermal unchanged (the placement is): 1.54 C, 85.08 C. build/thermal_layout_revb.json is now
  f953 as placed (sim/thermal_layout.py --show placed), for firmware's heater_design.py.
- **JLCPCB's land drawings check the CPL** (mfg/footprint_check.py, mfg/preview_check.py and the ECP5-2ADC-2DAC
  board's mfg/jlc_rotation.py, ported; make_release runs them). Each code's EasyEDA land pattern is fitted to the
  footprint (FOOTPRINT_CHECK.txt), its quarter turn predicts the rotation, and the upload CPL is then placed as JLCPCB
  will (PREVIEW_CHECK.txt): 636 placements, 567 top and 69 bottom, land on their pads with pin 1 on pin 1; KiCad's own
  CPL puts 40 wrong. What the fit found:
  - U901 (LP5907, C186700): the footprint-level SOT-23-5 correction of 180 would have put its pin 1 on pad 5; its own
    drawing says 270;
  - the LFCG and LFCV filters number their lands as the data sheets do (RF 8/4 and 1/3): correction 0 by position;
  - J701 and J801 (U.FL) move 0.763 mm to JLCPCB's origin, as CostasLink's preview confirmed;
  - fits use our solderable lands only: these generated footprints carry tented vias and mask-covered ground copper as
    pads, and a fit by position had paired with them;
  - a datum moves the CPL only where the two drawings agree in shape: the SOT-223's leads fit to 0.001 mm with an
    offset of 0.315 mm, but its tab is then 0.63 mm off, so both origins are the body's centre.
  With no land drawing at JLCPCB (confirm in the preview): J1 (C3654517), the 24 shield clips (C3308714), the PE42540s
  (C17553633); and the consigned NB7V52M, computed against C603398's drawing.
- **The rows as laid** (sim/as_laid_rows.py, build/as_laid_rows.json; reported, no value changed): chains.py's part
  models on the routed copper. Row C (C-7) is as planned. Row D (D-6) is not: each lpg4 node is 1.73 mm long (its PCT
  and PS arms one below the other), the arms' copper (0.35-0.84 mm), their pads and a via for each tank part pull the
  GNSS zeros about 150 MHz down into the pass band (GNSS stop 13 dB against 54 planned, 1400 MHz at -26 dB). Row B's
  lp1300 zeros pull onto 1100 MHz (-10.6 dB against -4.3); row A's stop is 41.9 dB (38.0 on the worst of 300 boards,
  40 asked). The values want refitting through this model before the order.
- tools/net_check.py walks rev B's paths (the PE42540 throws, the ADL5904, the HD3SS3212 loopback and GNSS lanes, the
  LFCV-1450+ and rows C-7 and D-6) and no longer passes a walk through ground or a rail: 51 paths, 0 problems.

**The previous state, 2026-11-24 night** (round three; 15 seeds): 15-22 nets in pieces after the first pass, 3-9 left
after the repair. Seed 11 left THERM_N, U501A-+ (structural, below) and G1_INJP.

**Laid by plan, before the router** (`gen/routes.py`, `gen/revb_plan.py`):
- the RF main lines, jogs and rows with their fences, as in rev A;
- the GNSS chains, the samplers' D feeds and clock legs (above);
- lane 1's sampler outputs into its RX mux (`revb_plan.mux_lines`). C830 (MQ) sits above the mux's west end and C831
  (MQB) below it, so the two lines must cross once:
  - MQB runs straight in on the top layer;
  - MQ drops through a via between Q501's emitter and collector pads (that heater transistor lies under the mux on
    B.Cu), runs on In2 past Q501's pad column and comes up beside pin 15. On B.Cu, the first try, it ran between
    Q501's collector pin and its tab, and the two could not be joined.

  The router had taken MQ round three sides of the mux and walled LOOP1_P in at pin 19, in every route.
- LOOP1_P and LOOP1_N leave pins 19 and 18 as a pair, P turning east first and N below it;
- each B8666's GNSS port to its termination, the part's own pads at 0.15 mm (0.10 until RC3.2, whose land needs no exception);
- the reference buffer's VDD (U104 pin 5, +3V3_RF) to its 100 nF under it: a via 0.74 mm below the pin and a B.Cu
  stub into C133 (`revb_plan.u104_supply`). Its fan-out found no via spot there. The router's VAC_REF line then ran
  under the stub's end, and +3V3_RF was walled in at pin 5, even with nothing else routed.
- the heater op-amp's + inputs (pins 3, 5, 10, 12): a stub inward to a via under the body and a bottom-layer stub
  to the 4.7 k under it (`routes.plus_vias`, 2026-11-25); each 1 nF's two pads a stub and a via on the far side
  from the chip (`routes.row_pad_vias`, both rows since 2026-11-25). The op-amp itself has no fan-out
  (`routes.NO_FAN`).

**Where the router may not go:**
- the cans' insides (top layer and vias), and the top and bottom layers over each chain's In2 crossing;
- the rows' top layer and vias (`placement.BANK_KEEP`). Each part there that is not the rows' own gets a window
  1.2 mm round its pads (`routes.bank_windows`): the TMP1075s and their capacitors, the V1 inverters, their pulls and
  capacitors. The longer rev B rows had taken these parts in, and the keepout walled their pins in, so +3V3,
  SNS_SDA/SCL and the BAND lines failed in every rev B route.

**In2's pours** (`routes.IN2_POURS`):
- +3V3_RF's pour is a U round a notch under the centre column below the pMCU (x 29-51, to 6 mm above the SMA slot).
  Its edge had cut across the pMCU's south pins, and the pMCU's lines south had no In2 to leave by: 30 nets in
  pieces after the first pass without the notch, 26 with it.
- A second +3V3 pour in the centre column was tried and dropped: 52 nets in pieces after the first pass with it, 44
  without. The pMCU's own lines had no In2 under it to leave by.
- The cold end's +3V3 pour has a notch round the rail monitor U410's sense pins (B.Cu, under the LDOs). It is a box
  over U410's south and east pins, opening into a 2.5 mm channel along the pour's south edge, from the centre bridge's
  notch to x 66, past the RF shunt R495 (`DRONECHIRP_U410_NOTCH`). With In2 all pour there, the sense lines had only
  B.Cu under U410, where the LDOs above leave few via spots. The +3V3 vias of U410's VS pins, C490 and the LDOs'
  inputs stay in the pour. A single-net trial on the planned build routes +3V3_RF and +3V3_PLL whole with the notch
  and without it, so it only gives the full route room.

**The order:**
1. Connections shorter than 5 mm.
2. The RF and LO nets, the fanout's Q0 and Q2 along In2 first.
3. The baseband pairs.
4. The pMCU's escape lines (`routes.escapes`), right after its fan-out and before any other chip's. Each signal
   pin's via gets a short line out past the two staggered via rows, inner row first, on In2, or on B.Cu where In2
   has no way out; the router starts each net from the line's end. Without them a dozen of its pins were walled in
   at their vias by its own earlier lines, the op-amp's fan-out via and the passives' ground vias.
   - A fan-out's vias go on the router's 0.1 mm grid where they are as clear there. At the pins' 0.25/0.75 mm
     positions, the gap between two vias of a row (1.0 mm apart) was centred between grid lines. No line from the
     row behind could pass it, so 1 to 13 of the pMCU's 38 escapes failed; now all 38 succeed.
5. The heater strings' links in the centre column (R519-R521's, under the pMCU), before any signal
   (`DRONECHIRP_COLUMN_HEAT`). With the signals first, one or two of them had been walled in in every route.
6. The slow signals, shortest first.
7. The other heater strings, then the rails. Signals before heaters: 30 nets in pieces after the first pass, against
   38-41 with the heaters first, whose wide lines had ringed the pMCU.
8. Rip-up and repair: for each net in pieces, the nets that wall its search in are ripped up and all are routed
   again, kept only if fewer end in pieces. A search towards a piece whose own search was already walled in is now
   skipped, so a hopeless join no longer costs a 1.5-million-step search. The first pass now takes 5.5 minutes, not 9.
9. A ground via goes into every ground fill island that holds a ground pad but no via (`tidy.stitch_islands`, at
   the refill).

Placement moves and plan changes for routing (2026-11-24), besides the strip's above:
- C401, the P2C clock termination's bypass, stands beside its resistors (R401, R402, R404). The rules had put it 6 mm
  off, among flip-flop B's taps, where it and INJ1_P's block shut each other in.
- R114's ground via is straight below its pad: beside it, it came 0.135 mm from R814.
- No CPWG fence via within 1.1 mm of an attenuator's LE, CLK or DATA pin. Channel B's RF2 line runs straight down
  beside them, and its fence via 1.0 mm below LE walled ATTB_LE in at the pin in nearly every route.
- The heater op-amp (U501) is 2 mm higher and its passives follow (`placement.OPAMP_RISE`). The band it frees above
  the pMCU is a placement keep-out: the placer had at once filled it with four of the op-amp's parts.
  - Before, its south passives and their ground vias had stood 0.6-1 mm from the pMCU's outer fan-out vias, a wall
    its north-side lines could not pass. PLL_CE, PLL_MUXOUT, SPI_SCK, SZG_SCL and TX_EN_3V3 were walled in at their
    vias in most routes.
  - The pMCU 2 mm lower was tried first and dropped. It put its north and south via rows on the pads of the drive
    resistors R521 and R520 underneath (B.Cu), and 13 of its 38 escape lines found no way out.
  - The thermal check (`sim/thermal_layout.py --show placed`) gives the same before and after, since neither part is
    a heat source there: worst lab-to-flight 1.55 C, hottest part 85.1 C on the hot day.
  - The rise displaced some of the op-amp's parts. Over the 60 nets on them, the half-perimeter length went from 3119
    to 3134 mm. R539 (the D section's + divider) was sent 8 mm north and is placed back beside the op-amp by hand.
- C503 (the op-amp's A section's 1 nF) is turned over, U501A-- on its lower pad. The other way up, pin 1's line ran
  round its U501A-- pad and walled it in.
- The PLL's RFoutB blocks: C131 in line with RFoutBM's pin and 1.4 mm further out than C130 (0.15 mm higher). Before,
  C131 stood 1.4 mm below C130, and its line crossed in front of the PLL's SPI pins (16, 17). SPI_SCK and SPI_MOSI
  were walled in at those pins in most routes, in the planned build too.

**Changes in the fourth round** (2026-11-25; the placement's are under "Round four" above):
- **The router's lead nets.** The signal stage's "route these first" list still named CostasLink's SPI nets
  (SPI_SCLK, SPI_SDATA), so on this board nothing went first. It now names SPI_SCK, SPI_MOSI and G1_INJP
  (`DRONECHIRP_LEAD`; empty for none).
- **SPI_SCK before the short hops** (`DRONECHIRP_EARLY`, default SPI_SCK): it leaves the attenuator U204's pin 17
  between pins 16 and 18, and their own short connections (`join_near`, before any net is routed whole) ran across its
  front. It was walled in at that pin in most routes of three campaigns, even first among the signals, though alone on
  the planned copper it routes whole. A planned via under the pin (`PIN_VIAS`) was tried and refused: no via spot.
- The heater op-amp's planned copper and its missing fan-out (above: `plus_vias`, `row_pad_vias`, `NO_FAN`).

**Changes in the third round** (2026-11-24, late):
- **U410 (the rail monitor)** moved 4.4 mm right on B.Cu, out from under the LDO U406, which sits directly over it on
  top. The top layer over it is clear now, so its sense pins and its paddle get vias. In half the routes +3V3_PLL and
  SNS_SDA had been walled in at its pins, and its paddle's ground island had no room for a stitching via.
  - Its 100 nF (C490) is above VS pin 4. Below pin 16, the first spot tried, it sat on pin 15's way out (ISNS_RF).
  - U411 moved 1.5 mm right, so the two monitors' facing pin rows are 3.4 mm apart, not 1.9 mm. The first campaign
    after the move had walled ISNS_GNSS and +3V3_PLL in between them.
  - R416 (the CML LDO's feedback resistor) is pinned where it stood before. The placer had moved it inside a loop of
    U405's NR/SS line, walling ISNS_CML in.
  - The +3V3 pour's notch follows U410 (`routes._UX`).
  - A single-net trial on the planned build joins every monitor net, ISNS_* and +3V3_*, except SNS_SCL at U411. The
    trial routed SNS_SDA first, across SCL's via spot.
  - Moving U410 to the top side wasn't needed.
- **Each heater transistor's collector pin is tied to its tab by plan** (`routes.tab_ties`, B.Cu, 0.6 mm). Q501's was
  cut by the P2C clock's line, which is routed before any heater link.
- **A placement keep-out band below the pMCU** (y +3.65 to +7.4 from its centre). Its south escape lines, 3 mm past
  the pins, had ended on the feedback resistors' row and walled in their pads. The row now stands below the band.
- **The op-amp's south row is placed by hand**, in the order and turn the placer had chosen, at 1.5-1.6 mm instead of
  1.3-1.4 (`placement.revb_parts`). Each part's lower pad on a signal net gets a 0.75 mm stub and a via before the
  row's own short lines are routed (`routes.row_pad_vias`).
- **More heater links routed before the signals:**
  - every heater link whose pads all lie in the centre column (R532's, 40 mm up past the PLL);
  - each heater transistor's collector pin to its tab.
- **An option, tried and not taken:** the row on the bottom, under where it stands on top (`DRONECHIRP_BOTTOM_ROW=1`;
  rev A's LM2776 corner, free in rev B), each part reached by a via. Eight seeds each way, same code otherwise:
  - first pass: 17-24 nets in pieces with the row on top, 20-27 with it on the bottom;
  - after the repair: 5-8 left with the row on top, 5-9 on the bottom;
  - the op-amp's inputs still fail either way: U501A-+ on top; U501A-- and U501D-+ on the bottom.
- **U406's NR/SS pin** gets a stub and a via by plan (`routes.PIN_VIAS`). After U410 moved, the sense line from U406's
  output to U410 ran across that pin's front, and Net-(U406-NR/SS) was unjoined in every seed. A via for the PPS
  buffer's input (U902.2) was refused there by the grid. U902 is 0.9 mm further from U401 instead
  (`ANCHORS["U902"]`): their facing pins' stubs had left its input no room.
- **U501A-+ is structural.** Pin 3's net needs three parts spread along the row (R502, C502, R503), across pins 1 and
  2's lines to C503 and R504. The gap between the pins and the row, 0.5 mm, holds no via.
  - Turning those parts over, so their U501A-+ pads got the row's vias, left pin 3 itself with no way out. That was
    tried and dropped.
  - The fix is a different section-to-loop assignment of the TLV9064, so each section's parts sit under its own pins.
    That is a schematic change.
- **Thermal, both ways:** worst lab-to-flight 1.56 C, hottest part 85.1 C on the hot day.

**What still fails, and why** (2026-11-24 evening, eight seeds):
- **The heater op-amp's inputs** (Net-(U501A--), Net-(U501D--), Net-(C501-Pad1); in some seeds U501C--, C506-Pad2)
  fail in every seed, at pads of its tightly packed passives row (C503, R502, C506) and at R542, south of the pMCU.
  - The row's local lines, routed first, wall in its other pads.
  - South of the pMCU, its escape lines end at y +3 mm from the pins, on the feedback resistors' row (R542, R506 at
    y 117.5-118.6). This also takes HEAT4_I.
  - Next fix: shorter south escapes or a keep-out band there, and the passives row 0.3-0.5 mm looser.
- **The cold end:** +3V3_PLL and SNS_SDA at U410, in about half the seeds, despite the notch. U410's ground paddle
  island on B.Cu has no room for a stitching via (U406 above it), so it shows as an unconnected zone.
- **Net-(Q501-C)** (in 2 seeds): the collector pin to its tab, with the mux's paddle vias between them. The
  transistor heater links now go early too (`routes`, column heaters), but no full route has used that yet.
- **Net-(R532-Pad2)** (in 3 seeds): a drive resistor link north of the op-amp.

Fixed in tidy at the refill (2026-11-24):
- Covered stubs: dangling widening leftovers no longer than they are wide are removed (`tidy.drop_covered_stubs`).
  Before, 4 dangling ends a board.
- Removed items: tidy keeps every item it takes off the board referenced. Once a removed item's Python proxy was
  collected, KiCad 10's SWIG wrappers broke the next GetTracks().
- Close vias: the router no longer drops a via within a hole's spacing of the same net's own (`routing.own_via_guard`);
  two such pairs had come out 0.0-0.03 mm apart. Merging them in tidy was tried and dropped: moving the track ends
  made a clearance error and a crossing.

That route's one clearance error, HEAT4_SET's line 0.12 mm from SWDIO's fan-out via beside the pMCU, was a router
bug, now fixed. The search could enter any cell of the piece it was joining, even where another net's clearance covered
it, and the line, 0.2 mm wide, ended on the last cell of its own 0.15 mm stub.
- A line now starts or ends on such a cell only if its end lies wholly inside the piece's own copper
  (`routing.fit_cells`, `router.fit` and `covers`). The pMCU's escape lines' goal cells must be clear too.
- `python3 gen/router.py --selftest` lays that case: 0.123 mm the old way, 0.262 mm with the check. Every build runs
  it first and stops if the check's line comes nearer than 0.15 mm.

The rest of this document describes rev A; its reasons still hold.

---

Rev A, 2026-11-22. Coordinates are millimetres from the outline's top-left corner, x across, y down the length from
the SYZYGY connector's end. `gen/outline.py` is the one place they live; `gen/bank.py` holds the filter bank's table.

![placement](../build/view/placement.png)

## The outline: a T

| Feature | Where | Why |
|---|---|---|
| Tongue | x 15-65, y 0-12 (0-13 until round seven) | The SYZYGY transceiver pod's standard 50 mm width where it sits over the Brain-1. The Brain-1's mechanical drawing (datasheets/opalkelly/Brain-1-MechanicalDrawing.pdf) puts its own corner holes and VIO LEDs just outside this width, 3-11 mm in from Port B's edge, and nothing at or over that edge outside Port B |
| Body | x 0-80, y 12-155.5 (from y 13 until round seven: flush with the Brain-1's edge now, for J901, the GH-6 on the cold end's right edge) | Beyond the carrier's edge the pod may be any width. Port B is alone on its edge (Jason, 2026-11-22), and ports A and C's pods end about 14 mm short of it. The width holds each channel's four filter rows |
| J1, QTH-020-01-F-D-DP-A | bottom, the template's spot shifted 15 mm (pad 1 at 32.75, 10.10) | `gen/board.py` checks pcbnew's pads 1, 2, 39 and 40 against the template on every build |
| H1, H2 (M3, plated, ground) | (21.09, 7), (58.91, 7) | SYZYGY figure 6, required |
| H3, H4 (M3, plated, ground) | (24, 118), (56, 118), between the jacks | Hold the far end to a bracket. The pod reaches about 108 mm past the carrier; the connector alone cannot carry it on a drone |
| Cold slot | y 24-27 (moved from 21-24 to give the regulators and their telemetry shunts room). Bridges at x 0-1.5, 11-18 (lane 0), 30-50 (centre: supplies, REFCLK, P2C_CLK, the SYZYGY I2C, TX_EN, PPS), 62-69 (lane 1), 78.5-80 | Cuts the zone off from the connector end, which the Brain-1 heats |
| SMA slot | y 108.8-111.8, bridges at the four jacks' lines and the edges | Cuts the zone off from the jacks, whose cables carry heat away |
| Jacks | right-angle SMAs (C496551) at x 14, 34, 46, 66, centre pins at y 116 | OUT A, REF IN, PPS IN, OUT B; cables leave along the board's axis |

## Each channel: a switch column with four rows

Each channel's line runs down its switch column (x = 14 and 66):
- the flip-flop (y 30) and balun (y 38);
- the incoming ADRF5040 (y 43, RFC up);
- the four filter rows beside the column (y 47 to about 73);
- the outgoing ADRF5040 (RFC down);
- the stub section, the detector tap, the attenuator, the 10 dB pad, the ESD diode and the jack.

The two channels are mirror images: the high band's row is at the board's edge, the broadband row toward the middle.

| Row | Channel A (x from the column) | Channel B | Parts hang |
|---|---|---|---|
| High band, 0402 | -9.75 (edge side) | +9.75 (edge side) | compact: each shunt perpendicular at its node, away from the column; each trap's second part beside it toward the column |
| Low band, 0603 inductors | -3.25 | +3.25 | everything away from the column, each arm beside the next series part (its 0603s set the row's length) |
| L band | +3.0 | -3.0 | compact: each arm perpendicular at its node; a node with a PS and a PCT puts one each side, the PCT's side alternating. At 2.5 mm its line shorted the switches' side ground pins |
| Broadband | +12.5 (middle side) | -12.5 (middle side) | the same, but its two single arms (the 650 nH shunts) stand toward the switch column (gen/bank.SINGLE_IN), clear of the centre's clock parts |

**The compact rows** (gen/placement.compact_row; sim/PATH_MODEL.md showed why):
- The series 0402s sit at their courtyards' pitch, about 2.1 mm.
- Each arm stands perpendicular to the row, centred on the gap between two series parts. Its signal pad is 0.35 mm
  from the line, and gen/routes.row_ties joins them with a 0.4 mm tie.
- A PS arm is its inductor, then its capacitor in line beyond it. A PCT arm is its coupling capacitor, then the tank's
  inductor and capacitor side by side (a fork joined by a crossbar).
- Every ground pad has its own via, just beyond the pad.
- The arms reach 4.6 mm from the row's centre, via included. So the L band and broadband rows sit 9.5 mm apart: at
  nodes with two arms, their facing arms meet with 0.3 mm to spare.
- Nothing routed after the switches' fan-outs may use the top layer over a bank (routes: the BANK_KEEP keep-outs).

- **The switches' geometry decodes the control.** Turned with RFC up, the incoming switch has RF4 and RF3 on its left
  and RF1 and RF2 on its right; each side's upper throw feeds the outer row. Turned with RFC down, the outgoing switch
  meets each row on the throw whose code is the bitwise inverse (ADRF5040 Table 6). One 74LVC2G14 per channel
  supplies the inverse. Because the channels are mirrored, channel A's high band is RF4/RF1 and channel B's RF1/RF4.
  Channel B's control lines are pulled down where channel A's are pulled up, so both power up on the high band.
- **The jogs.** Each switch throw joins its row by a horizontal 50 ohm jog, then the row runs vertically
  (`gen/routes.rf_points`). Every segment is fenced with ground vias.
- **The stub section.** Five 0402 inductors sit on the line at 2.0 mm pitch, and each printed stub (4.4/5.1/5.9/7.2
  GHz) taps the node between two of them, pointing toward the middle. Ground vias run down the pour fingers between
  the stubs, starting 0.85 mm from the line to clear the inductor pads (sim/em_stubs, sim/FILTER_BANK.md section 8).
- **The detector** sits beside the line below the stubs, toward the middle; the attenuator (PE43711) sits on the line.

## The middle

- **The clock section** runs down the centre: the ADCLK944 fanout (40, 35), the LMX2572 PLL (40, 45.5), the LMK1D1204
  reference buffer (48.5, 41) and the LTC6957 squarer (41.5, 54). REF IN comes up from its jack.
- **Below the clock section:**
  - the heater op-amp (40, 64.5) and its PWM gates;
  - the pMCU (40, 76), with the Tag-Connect beside it. It is under the cover: take the cover off to program it.
- **The four TMP117s** are next to what they guard; the heater layout search re-sites three of them.

## The flip-flops' legs, placed by hand

`gen/placement.ff_legs` places each flip-flop's legs into its balun, mirrored about the flip-flop's centre line:
- **The DC blocks** stand upright 2.05 mm apart, straddling the Q and Q-bar pins. Each block's flip-flop pad sits at
  the end of its pin's straight run.
- **The 100 nH feed choke** lies outward from that pad.
- **The 20 ohm loopback tap** stands beside the chip's courtyard, above the choke's inner pad.
- **The rest of the feed** (330 nH || 680, then 10 uH || 680) runs down beside the balun.
- `gen/routes.leg_ties` lays the joins.

Before this, channel A's Q choke hung 7 mm from its node and channel B's Q node carried 30 mm of router copper (1.8 dB
at 1-1.5 GHz).

## The switches' support, on the bottom

The ADRF5040's VDD, VSS, V1 and V2 (pins 14-17) are opposite its common port, so they face into the bank. They leave by
fan-out vias just below (SW1) or above (SW2) the pins. On the bottom, right under those vias, sit:
- each pin's 100 nF or 100 pF;
- at the outgoing switch, the 74LVC2G14 that drives it, with its decoupling and its inputs' pull resistors.

The LM2776 (-3.3 V) and its parts sit on the bottom of the centre column, under the heater op-amp.

**No other part may have a pad on the bottom under a bank** (`BANK_KEEP_BOTTOM`). The rows' arm vias, the lines'
fences and the fan-out vias go through the board there, so the heater search keeps out too. The two bank TMP1075s sit
below the GHz rows' arms.

## The PLL's neighbourhood, placed by hand

`gen/placement.clock_parts()` places these parts by hand; the automatic rules had walled pins in.
- **RFoutA's two DC blocks** stand upright between the PLL and the fanout, one over its own pin. The rules' midpoint
  had put RFoutAM's block over RFoutAP's pin.
- **OSCin's two blocks** stand the same way below the PLL. The LTC6957 sits 4 mm lower to make room.
- **RFoutB's blocks** lie between the PLL and the LMK1D1204.
- **The buffer's 49.9 ohm terminations and VAC_REF's 100 nF** sit under its input pins.

## The cold end

On top:
- **over J1:** the 5 V PTC by J1's pin 2, the 3.3 V ferrite by pin 40, the TX_EN and PPS translators;
- **across the strip at y 13-24:** the three TPS7A9401 regulators, each with its 50 mohm telemetry shunt, by the centre
  bridge; the three LEDs by the cold slot; a TMP1075.
- **underneath:** the two INA3221 rail monitors.

## The heaters, on the bottom

J1 already makes the board two-sided at assembly. So the 20 heater resistors (2512, 2 ohm) and their four BCP56s sit
on the bottom under the zone, in four groups sited by `sim/thermal_layout.py` (sim/THERMAL_LAYOUT.md).
- Each group's loop sensor (a TMP117 on top) is sited by the same search.
- The heaters stay out of the area under the centre bridge's exit, which the routing needs.
- Under each filter bank, a TMP1075 on the bottom monitors what the loops don't regulate.

## Planes

Six layers since 2026-11-25 (JLC06161H-7628; the routing rework above says why and what changed):
- **In1** is solid ground.
- **F.Cu, In2 and B.Cu** carry ground fills round their copper.
- **In3** carries signals under a ground fill over the regulated zone (the In2 50 ohm lines' near reference); outside
  the zone, tracks only.
- **In4** is ground over the zone, 8 mm short of each slot.
- **In2 also carries the supplies' pours** (`gen/routes.IN2_POURS`), each where its loads are:
  - +3V3 under the tongue and the cold end;
  - +2V5_CML in a band under the flip-flops and the fanout;
  - +3V3_PLL under the PLL;
  - +3V3_RF across the detectors and attenuators.

  The centre column between the banks is left to the ground fill, as a north-south channel for the pMCU's lines.
- **The RF lines** are 50 ohm CPWG on F.Cu over In1 (`sim/rf_lines.py`: 0.29 mm line, 0.25 mm gaps); the GNSS chains'
  In2 crossings are 0.22 mm stripline over In3's fill (`rf_lines.IN2_W`).

## Routing

`gen/routes.py` lays the RF lines (main lines, jogs, rows) by plan with their fences. It also lays:
- the stubs' finger vias;
- the planned pairs;
- a via grid in every exposed pad;
- the fine-pitch chips' fan-outs.

Then CostasLink's grid router routes the rest, with rip-up and repair.

- `python3 gen/board.py --planned` builds the planned copper alone.
- `python3 gen/board.py` builds everything.
