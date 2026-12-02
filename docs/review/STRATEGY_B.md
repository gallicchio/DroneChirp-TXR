# Strategy review B: the physical design of both boards (2026-12-01)

Independent, read-only. Scope: floorplan, size, stack, routing method, field robustness, first-run manufacturability.
**Boards measured:** the pod's `hardware/DroneChirp-TXR.kicad_pcb` (RC2.1, md5 484ce68c7fda) and the ECP5's
`build/campaign/la10_k2/s2/DroneChirp-ECP5.kicad_pcb` (md5 5f4f3bdcd5ff), each copied to a scratch directory and read
with KiCad's Python through `tools/kienv.py`. "Measured" below means a number I took from those two files (areas,
counts, distances, fills); "their figure" means a number I read in the project's documents and did not reproduce.
Board frame: x 0-80, y as `gen/outline.py`. Columns: L x 0-28, C x 28-52 (the centre column), R x 52-80.

## Summary

1. **[ECP5] The open nets are local walls in the centre column:** 30 of 34 touch x 28-52; cut lines under 13 % used.
2. **[ECP5] Rails are still router nets:** the zone's In4 is three-quarters ground; 7 of the 34 open nets are rails.
3. **[pod] No plane under the 3.75 Gb/s pairs at the connector end:** 8-19 mm on B.Cu, the nearest plane 0.83 mm away.
4. The floorplan's order is right. Its weak point is one 24 mm column: 88 pads/cm2 (ECP5), 68 (pod), 37 in the banks.
5. 80 mm is right for both boards. Area is not what is short, so growing either board buys little.
6. The ECP5's 8-layer assignment is right, but its template was never read at JLCPCB. The pod stays on 6 layers.
7. The router is not the bottleneck: plan the rails, long pairs and long slow nets, then rework a frozen board.
8. In the field: no mode estimate for a 144 mm span, no fall-back bitstream, FPGA reload only by USB or a button.
9. First run: lands, paste and slots are sound. The risks are RC1's files in mfg/release, consigned parts, and git.
10. Order the pod first as the pathfinder, and let its measurements settle the ECP5 before that order is placed.

## Findings

| id | board | severity | confidence | finding, with the evidence | fix |
|---|---|---|---|---|---|
| B1 | ECP5 | major | verified | **The open nets are walls in the centre column, not missing capacity.** Measured on la10_k2/s2's `drc.json`: 74 unconnected items on 34 nets; 30 of the 34 have an end in x 28-52, 23 of them inside the zone. Measured cut lines in the 24 mm column: at y 40, 29 tracks and 11.1 mm of copper across five routing layers (120 mm of layer width, 9 %; 13 % with a 0.15 mm space a track); at y 60, 34 tracks, 11 %. Their figures agree: Freerouting on locked copper closed 3 of 47 (`build/la8/freerouting/result/compare.txt`); the 6/8-layer A/B left the clock column at 16/11 against 18/16 (HANDOFF 16.4). | Stop whole-board campaigns once the placement is frozen. Freeze the best board and close clusters by ripping a named list, as the pod's RC2 recipe did (LAYOUT.md "RC2's recipe": every step ripped 15 nets or fewer). See change 3. |
| B2 | ECP5 | major | verified | **Rails are routed, not planned.** Measured on In4: 1,679 mm of tracks, and fills of GND 7,239 mm2, +3V3 5,752 (the digital region), +3V3_RF 1,425, +2V5_CML 470, +3V3_PLL 126, +1V2 84, +3V3_DLY 69. So the zone's In4 is about three-quarters ground. +3V3_RF is 32 separate zones and +3V3_DLY 26. Open on s2: +3V3 (8 gaps), +2V5_SMP (6), +3V3_RF (5), +3V3_DLY (4), +2V5_CML (2), +5V (2), GND (18). `dc.py` passes 5-6 of 8-9 on every seed (HANDOFF 17.1). The group's own rules say otherwise (CLAUDE_PCB.md 5: "The analog rails get planes, not traces"; "Never route ground, or a rail with a plane or pour, whole as a net"). | Draw In4 in the zone by hand as a split plane: one polygon a rail over its loads, the feeds across the centre bridge as planned pours, a via at every supply pin beside its capacitor. Take every rail and GND off the router's net list. See change 2. |
| B3 | ECP5 | major | likely | **The centre column is over-subscribed by role.** Measured, FF/sampler cell (x 28-52, y 53.5-70, 4.0 cm2): 56 parts on top and 46 underneath, 349 pads (88 /cm2), courtyards 46 % and 29 % of the area, 31 through vias/cm2. The banks beside it: 37 pads/cm2. Inner-layer track density in the column at the banks' height is In2 41 and In5 51 mm/cm2, against 7-10 and 6-14 under the banks. The same column holds the PLL, both fan-outs, the squarer, the REFCLK buffer, the heater op-amp, the pMCU, the delay chip, the monitor switch and sampler, and on the bottom under the fan-outs the telemetry chips U1405, U1406, U1407. Every through via must find a spot free on both faces. | (a) Planned lanes on In5 (and In2) under the bank columns for the long slow nets. (b) Move the telemetry chips out from under the fan-outs to the pockets at x 0-28 and 52-80, y 112-140 (measured 14-16 pads/cm2, courtyards 20 %). (c) Trial each move alone on planned copper before keeping it. |
| B4 | ECP5 | major | verified | **The delay chip's site makes the two pairs that route on no stack.** Measured: U104 at (50.0, 65.8), U105 at (40.0, 123.5) on the bottom, the FPGA's REFCLK balls near y -5. DLY_IN is 57 mm (52-54 mm of it on In5 in s2); DLY_OUT has about 128 mm to go and has 1.1 / 1.3 mm routed. Both pass the pMCU, the op-amp and the monitor sampler. In pieces on every seed, 6 and 8 layers. | Lay both pairs first, as coupled In2/In5 striplines in a lane reserved before any other copper in the column (their R152/R153 move, HANDOFF 17.4 item 4, is the start). A re-site nearer U104 needs the thermal check that put it there. |
| B5 | pod | major | likely (geometry verified, effect by hand) | **No plane under the fast pairs at the connector end.** Measured: GND In3 zone y 27.0-141.3; GND In4 zone y 35.0-133.3; neither exists under the tongue or the cold end. On B.Cu north of y 19: RX0 10.4 mm, RX1 9.9-10.1 mm, REFCLK 7.9-9.7 mm, P2C_CLK 8.7-9.2 mm. RX1 stays on B.Cu across the centre bridge (6.4 mm more, y 19-27) and 3 mm into In4's belt: 19 mm in all without In4. The nearest plane to B there is In2, 0.834 mm up (0.2104 + 0.0152 + 0.4 + 0.0152 + 0.2028). By the microstrip formulas a 0.20/0.15 pair over 0.83 mm is about 140 ohm, perhaps 115-130 with the coplanar fill 0.2 mm away (my estimate, not a solve), against 98 over In4. TX0 runs 38 mm on In3 north of the slot, 17 mm of it under the In2 +3V3 pour's box. `gen/board_info.py:61` says "No B.Cu line that wants In4 under it lies in the belts"; RX1 does now. The tightest eye is RX0's loopback, 1.6 dB (their figure). I could not confirm that the eye models know In4 stops at y 35. | An In4 GND patch under the pair corridor, x 30-50, y 0-24 (about 480 mm2). In4 has no tracks there, so nothing re-routes. Move RX1's bridge crossing to In3 or F. Rerun `serdes_eye` and the heater total: the whole-board fills cost 0.34 W (their figure), and this patch is a few per cent of that copper. |
| B6 | pod | major | likely | **RC2.1's waivers share one physical cause, the FF row.** Measured there (x 28-52, y 53.5-70): 46 + 32 parts, 68 pads/cm2, 36 vias/cm2, with In2 carrying both the +2V5_CML band (499 mm2) and signals. Their figures, all in that row: +2V5_CML 4.7 % copper drop against 1 %, leaving +24 mV at the ADCLK944 and +11 mV at the NB7V52M's maximum, set by a resistor with no confirmed part number; six decoupling capacitors removed from the schematic for want of a site; Q501's pour 46 mm2 (137 C in the 5.5 V bound); coupled pairs at 82-86 ohm. Each is analysed. Together they say the row has no margin left. | For the first article: accept, and measure the rail at the loads (BRINGUP.md already has the step). For RC3: give the row 4-6 mm more height, or a real plane for +2V5_CML, and put the six capacitors back. |
| B7 | both | major | suspected | **No estimate of the board's first bending mode.** Measured: the ECP5 is held at y -76, 6.5 and 150.5, so 144 mm is unsupported and crossed by two slots (bridges 37 of 80 mm at the cold slot, 19 of 80 at the SMA slot). The pod spans 143.5 mm from the tongue to two M2 holes. Hand estimate, plate strip on line supports, D 8.3 N m, 11.6 kg/m2 with the cover: about 64 Hz, lower on four points. That is in a multirotor's motor band. The zone carries 20 2512 resistors and several hundred 0402s on two faces. No document estimates it (grep: only the IMU's logging). | Measure before designing: a tap test with the cover on, and the IMU's spectrum on the first article. If under about 100 Hz, add two PEEK or nylon standoffs near y 110 at the long edges (hand calc about 0.001 W/K each, against 0.04-0.08 for the brass ones the model uses), or make the cover a clamped beam. |
| B8 | ECP5 | major | likely | **Recovery with nobody nearby is thin.** Read in INTERFACES.md: PROGRAMN is pulled low only by the PROG button and the FT2232H; I found no fall-back or dual-boot image in gateware/ or the documents; the pMCU's bootloader entry is a register its own firmware must serve (BOOT_KEY); its Tag-Connect J403 is at (48.5, 119.5) under the cover. The pMCU's reset and I2C from the FPGA (PMCU_NRST, PMCU_SCL, PMCU_SDA) are among the nets open on every seed. | A watchdog supervisor (or a pMCU pin) on PROGRAMN, kicked by the gateware; a golden image the flash falls back to; a BOOT0 strap the FPGA can drive. Local copper at the FPGA only. |
| B9 | ECP5 | major (process) | verified | **The board's state is outside git.** `hardware/DroneChirp-ECP5.kicad_pcb` is a 6-layer file of 2026-11-26 (In1-In4 only). The best board, `build/pl_tap19.json` and `build/frozen_hw_rp12` are under the ignored `/build/*` (6.2 GB). HANDOFF 15.3 records this as a release requirement; with work paused and resumed over days it is a present risk. | Commit the placement, the hardware set and the best board now, and at every campaign's end. |
| B10 | ECP5 | blocker until read | verified (open in TO_FETCH) | **The 8-layer template has never been read at JLCPCB.** STACK_8LAYER_PLAN §6 step 1 ("Stop if the template is gone") was skipped; the stack comes from a third party's copy, with the fee's unit and the 0.2 mm cores' dielectric constant unknown. Every 8-layer solve, via fit and width rests on it. Known open item, mis-ranked: ten minutes of a person's time. | Read the cart and the Layer Stackup dialog before more 8-layer EM time is spent. |
| B11 | pod | major (release) | verified | **`mfg/release/` holds RC1** (files dated 2026-11-25; the notes say "release candidate, 2026-11-25"). Known in `release_blockers.md`, but the folder is what gets uploaded. | Empty it, or mark it, until `make_release` runs on RC2.1. |
| B12 | both | minor | verified | **No bottom-side fiducials, no copper layer numbers, no stack-up in the file.** Measured: three fiducials, all F.Cu (1.0 mm in a 2.0 mm opening). The bottom carries 210 parts on the pod (the 0.5 mm QTH among them) and 449 on the ECP5 (a QFN-32 and a QFN-16). No copper text on any layer. `m_HasStackup` is false in both files. CLAUDE_PCB.md 5 asks for the first two. | Add three bottom fiducials, a layer-number ladder in a spot free on all layers, and the stack-up table. Graphics only. |
| B13 | pod | minor | verified | **J901's mounting tab sits on the edge bridge.** Measured: its pad spans x 76.90-79.60, y 22.62-23.62; the cold slot starts at y 24.0 (0.38 mm) and the board edge is at x 80 (0.40 mm). The ECP5's has 1.03 mm. Also both boards: each SMA's nearest leg hole wall is 0.75-0.85 mm from a slot. DRC passes (0.3 mm rule). | Move J901 1 mm north. At the next outline change, keep 1.5 mm of laminate between a jack's leg and a slot. |
| B14 | ECP5 | minor | verified | **0.30/0.15 mm vias are board-wide.** Measured: 1,462 of 3,587 vias, 448 of them in the zone and 232 on GND; only 226 sit in a pad. That is a 0.075 mm annular ring on an 8-layer, 236 mm panel, and the 0.15 mm drill option's price (CLAUDE_PCB.md 8). The pod has none (2,313 at 0.45/0.25). | After closure, a pass that grows every via to 0.45/0.25 where the copper round it allows (as `fatten` does for tracks). |
| B15 | ECP5 | minor | verified | **0.12 mm between different nets' 0402 lands under the BGA**, with `pad_to_mask_clearance 0`: four pairs at 0.12 mm and 25 under 0.20 mm (measured, bottom side). The mask dam equals JLCPCB's limit only if they keep the openings 1:1. | Say so in the order notes, and look at those lands in the DFM preview. |
| B16 | both | note | verified by hand | **In1 is more than half of the cold slot's conduction.** Hand calc on the measured bridges (37 mm wide, 3 mm long): In1 0.073 W/K; the 44 crossing tracks 0.050; FR-4 0.010. The tracks use a quarter to a half of each bridge's width. A recorded choice; this is its price. | None now. If heater power runs short, slot In1 on the two lane bridges before touching the stack. |
| B17 | ECP5 | note | their figures | **The clock section runs at its parts' rating.** Hottest critical part 84.8 C on the hot day against 85 C parts, from a model whose h carries ±25 %. The floorplan puts about 3.7 W inside an insulated zone, most of it in the centre column. Stage 6's ground, noted here because the floorplan causes it. | For the concept review. |

## The owner's questions

**1. Floorplan.** The order is right: power and digital at the north, the cold end, the slot, GNSS, flip-flops and
clock, the rows, the outputs, the jacks at the south. The channels flow straight down x 14 and 66, and the jacks sit
beyond their own slot on a strip held by its own screws, so cable loads do not go through the zone.
- **The GNSS strip is not the wall.** It looks like one (the gap between the cans' rings is 7.8 mm, measured), but only
  3 tracks cross y 40 on F.Cu in the column and 29 on all layers. Moving it south would put the antenna inputs beside
  the output jacks. Leave it.
- **The walls are in the column south of it** (B1, B3, B4): pin escapes on two faces, the delay pairs, and 120-170 mm
  slow nets (PPS_GPSDO, PMCU_NRST, the I2C buses) that all take the one column because REF IN, PPS IN and the pMCU are
  at the far end from the FPGA.
- **A re-floorplan that keeps the EM-verified rows and cans:** change who lives in the column. Telemetry chips and, if
  trials show it pays, the pMCU with its op-amp and Tag-Connect go to the south-east and south-west pockets; the slow
  nets get lanes under the banks; the delay pairs get the first lane. None of this moves P27-P30's copper.
- **Thermally** the floorplan's cost is B17 on the ECP5 and Q501 on the pod (known). The slots are well placed.

**2. Board size.** Keep 80 mm on both. Measured: 6.8 parts/cm2 on the pod (12,080 mm2) and 7.2 on the ECP5
(18,840 mm2); the zone is 76 % and 49 % of each. The rows fill their columns (courtyards 31 %, arms to the edge), and
the centre column's trouble is not width (B1). Ten millimetres more width would add 12.5 % to the zone: 6-9 g of
board, a new cover, about 0.8-0.9 W of heater in prop wash by scaling today's 7 W (over the pod's 7.5 W cap), a few dollars of laminate, and a
fork of every shared coordinate, model and EM region. Plan B's table already showed length buys 6-14 nets of 54. If
ten or more nets remain in the column after changes 2-4, add 6 mm of length at y 60 on the ECP5 only (241.5 mm, still
inside a 250 mm assembly panel and print bed) and trial it on planned copper first.

**3. Layers.**
- **ECP5, 8 layers: yes.** The assignment is the best use of the template: F and B keep 0.2104 mm to a solid plane, In2
  is ground on both sides for the 5 GHz legs (44-47 mm on In2, measured) and the tunnels, and the inner fills are
  balanced (14.8-17.4 thousand mm2 a layer, measured). It bought quality (their figures: P2f 3.43 to 2.38 ps, return
  vias 33-62 to 13-14) more than capacity (54-57 to 46-47 nets). Use In4 as the plane it is named (B2).
- **Pod, stay on 6 for the first article.** RC2.1 is closed and gated. On the ECP5, 8 layers cost 0.83 W more heater
  power (7.15 to 7.98 W); the pod has 6.9-7.2 W against a 7.5 W cap. The pod already removed In3 and In4 outside the
  zone to save 0.34-0.5 W, and that is what left B5. Fix B5 with a patch. Reconsider 8 layers for RC3 only with the
  ECP5's library proven and a lower set point or more foam to pay for it.
- **Bridges:** In1 whole, the rest cut, signals on F and In2. Sound, at B16's price.

**4. Routing.** The custom router is the right tool for a generated board with planned copper and gates in code, and
the second opinion showed it is not the limit. Change what it is asked to do. In order:
1. outline, slots, holes, jacks with their voids, fiducials;
2. by hand: every 50 ohm line and every pair over about 10 mm, with return vias and antipads (done for P27-P30; add
   DLY_IN/OUT, RX2, REF_MON, U104's outputs);
3. by hand: the supplies as In4 polygons, the feeds over the bridges, the sense lines, the heater trunks;
4. by plan: every fine-pitch fan-out, with via sites reserved on both faces (done);
5. by plan: lanes for the long slow nets, and a slot on a bridge for each net that crosses;
6. the router: local nets only, negotiated, on a frozen placement;
7. stragglers by rip-and-rework on the frozen board; then stitching, tidy, widening, tuning, fill, gates.

**5. Robust and remote.**
- **Sound:** through-hole SMAs, XT30, RJ45 and USB-C; latching JST-GH on every harness; a hinged microSD; ESD parts
  at the external connectors (18 on the pod, 22 on the ECP5, counted; not checked pin by pin); linear heater drive; the pMCU resettable by the FPGA
  with a watchdog and a reset-cause register; telemetry on every rail, 8+ temperatures, Vtune, lock, levels, an IMU;
  ten capped ports so RF test points are reachable with the cover on; labels debossed in the cover.
- **Weak:** B7 (vibration), B8 (recovery), B13 (J901). The XT30 has no latch, and the board has no tie-down for any
  cable: add two or three lacing holes at the north edge. 13 of the pod's 16 bare test pads are under the cover
  (measured); the rails they show are on telemetry, so this is acceptable.

**6. First assembly run.**
- **Sound (measured):** exposed-pad paste in window panes at 58-72 % on every QFN and LGA; copper at least 0.31 mm
  from every slot; via-in-pad almost only in exposed pads and BGA lands (16 in plain 0402 pads on the ECP5); the
  Mini-Circuits lands pasted as their drawings; the assembled ECP5 at 235.5 mm is inside 250 mm with rails on the long
  edges.
- **Risks:** B10, B11, B12, B14, B15. Consigned parts: 5 lines and 22 pieces a pod, 7 lines on the ECP5 with the FPGA
  and the eMMC, 2-5 weeks at JLCPCB before assembly can start. On the pod, 102 placements carry a rotation nobody has
  read in a preview, 31 of them underneath where the mirror rule is new (RC1's notes), and J1, the 24 can clips and
  the PE42540 have no land drawing there. The four cans are the only hand-fitted parts. Overhanging through-hole
  connectors sit on all four ECP5 edges: name the rail edges in the order notes.

## 7. The top ten changes, by benefit for cost and risk

| # | change | touches | re-route? | evidence | if skipped |
|---|---|---|---|---|---|
| 1 | Read JLCPCB's cart and stack-up dialog for JLC08161H-7628 | nothing in the design | no | B10 | The ECP5's stack may not exist as modelled; found at order time |
| 2 | In4 as a hand-drawn split plane in the zone; rails and GND off the router | ECP5 `gen/routes.py` power stage, `hop_plan8.json`, `sim/pi` | rails only; frees via sites for signals | B2 | Rails stay in pieces, dc fails each seed, hops keep walling the clock column |
| 3 | Freeze the placement, commit it, and close by rework on a frozen board | ECP5 method; git | no (it replaces re-routes) | B1, B9, the pod's recipe | A placement fix that clears 3 nets puts 15 others in pieces on the next first pass (HANDOFF 16.c); a lost `build/` loses the board |
| 4 | Plan the delay pairs, RX2, REF_MON and the slow long nets in reserved lanes, first | ECP5 `gen/clu8.py`, `revb_plan.py` | those nets | B3, B4 | The pMCU's reset and bus, PPS and DLY_OUT stay the every-seed failures |
| 5 | In4 ground patch under the pod's pair corridor; RX1 off B.Cu over the bridge | pod `gen/routes.py` fills; one pair | RX1 only, by rework | B5 | 10-19 mm of unreferenced pair on each RX lane; RX0's loopback eye has 1.6 dB |
| 6 | Order the pod first; hold the ECP5 order for its measurements | sequence; `mfg/release/` (B11) | no | pod closed at DRC 0; the ECP5 owes routing, EM and PI; shared RF body | Both boards' first-article unknowns arrive together, on the dearer order |
| 7 | Bottom fiducials, layer numbers, stack-up table | both, graphics | no | B12 | Bottom placement leans on rail marks alone; a layer-order error goes unseen |
| 8 | Telemetry chips out from under the fan-outs; 6 mm at y 60 only if 10 or more nets remain | ECP5 placement, thermal search, P30 pre-check | the column's clusters | B3, question 2 | The densest cell keeps two faces of parts and its pin walls |
| 9 | PROGRAMN supervisor, golden image, pMCU BOOT0 strap | ECP5 schematic, 3-4 nets at the FPGA; gateware | local | B8 | A bad bitstream or a hung SoC in the field needs a person with a USB cable |
| 10 | Tap-test the first article; plastic mid-span standoffs if under 100 Hz; J901 and the jack webs at the next outline change | both, mech and outline | local | B7, B13 | Resonance in the motor band is found in flight; a tab pad lifts |

## 8. Where docs/DESIGN_REVIEW_PROMPT.md is wrong, stale or missing

- **Stale on the ECP5:** "It's 6 layers ... An 8-layer stack is being scoped ... once written", "about 55 nets in
  pieces on 6 layers", "Freerouting is running". Live `gen/` is 8 layers by default (`gen/stack.py`), the best board has
  31-34 nets open, and Freerouting finished (3 of 47). Stage 4's "plateau at about 55" question is out of date.
- **It never says which ECP5 file to review.** `hardware/DroneChirp-ECP5.kicad_pcb` is an old 6-layer board; the
  current one is `build/campaign/la10_k2/s2/`, and the current state is HANDOFF §17.1, not §15. `docs/HANDOFF_AUDIT.md`
  (written today) is not mentioned.
- **Stage 4 names the wrong stack source for the ECP5** (`gen/project.py`; it is `gen/stack.py`), and its gate list
  has no command lines for the ECP5 (`tools/route_gates.sh` since today).
- **Paths that do not exist where the brief implies:** the ECP5 has no `gen/stitch.py`, `gen/decap_plan.py`,
  `docs/BRINGUP.md`, `mfg/release/` or `mfg/release_blockers.md`; the pod has no `docs/POWER_BUDGET.md`.
- **The pod is at RC2.1, and `mfg/release/` is RC1.** A reviewer sent to "mfg/ and mfg/release/" reviews the wrong
  gerbers unless told.
- **Masses disagree.** The brief says the ECP5 flies at about 243 g; its `docs/LAYOUT.md` table says 187 g with a 54 g
  cover, and Plan B's table says the cover is 91.9 g.
- **`tools/render_pcb.py` cannot be used read-only:** it writes `build/pcb_*.svg` and `build/view/` in the repository
  and has no output option. Reviewers need a scratch-directory switch or a note to copy the board first.
- **Work is running during the review** (campaign la11_b0, started 16:56 today). The brief should say which board
  and commit are frozen for review.
- **No stage owns:** vibration and mounting; cable strain relief; the recovery ladder (who can reset or reload what,
  from where); fiducials, layer markers and panel rails; the rule that nothing the board depends on lives only in
  `build/` (asked for the pod, not the ECP5).
- **CLAUDE_PCB.md sections 7, 8 and 9** (mechanics, the manufacturing package, bring-up and remote use) are not in the
  brief's list of sections to read.

## What I checked and found sound

- **The stack choice and its reasoning:** the template keeps 0.2104 mm under F and B, so the F/B library carries over;
  the rejected alternatives in STACK_8LAYER_PLAN 1.3 are rightly rejected.
- **The method's instruments:** the Freerouting second opinion, the cut-line study, the per-net kinds, the stamps, and
  single-fix trials on planned copper. They are why B1 can be stated with confidence.
- **The pod's closure:** DRC rules at 0.127 mm with 0.3 mm to edges, one via size (0.45/0.25), 141 vias in exposed
  pads only, a rebuild recipe with checksums; the file I measured is the RC2.1 the recipe names.
- **Slots and bridges:** square slots 3 mm wide, copper 0.31-0.45 mm clear, 9-11 small parts within 1 mm of a
  slot on each board.
- **Assembly detail:** paste windows, the trimmed BGA capacitor lands on their vias, the Mini-Circuits lands, NPTH for
  the QTH's pegs and the Tag-Connects, mounting holes with 3.9 mm or more to the nearest courtyard.
- **Field detail:** connector types, ESD count, cover ports and labels, LEDs outside the cover, the heater drive.

## What I could not check, and why

- **No gate, DRC, EM or routing job was rerun** (out of this review's limits). B5's impedance and B7's frequency are
  hand calculations.
- **Whether `serdes_eye` and the Zdiff reruns model B.Cu without In4** north of y 35 (B5): I read the fills, not the
  simulation inputs.
- **JLCPCB's side:** stock, the 8-layer template, the preview, their mask and rail practice.
- **The cover's fit and stiffness, and the drone's vibration spectrum.**
- **la11_b0**, the campaign started during this review, and anything written after 16:40 on 2026-12-01.
- **The other reviewer's report** (`STRATEGY_A.md` was in this folder; I did not read it, to stay independent).
