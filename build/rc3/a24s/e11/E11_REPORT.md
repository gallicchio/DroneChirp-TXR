# E11: rp18 route campaign on ECP5 30143d8, plus a U1405 +3V3_RF draft (agent 23f, 2026-12-18 21:13)

Work is in build/rc3/a24s/e11. Nothing was committed or installed, and nothing was written in ~/pcbs/DroneChirp-ECP5.

## 1. Campaign: seeds 4, 5, 6

**Setup**
- **Tree:** e11/camp is a git-archive copy of 30143d8 and its own git root.
- **Command:** `tools/route_campaign8.sh e11 hardware/placement.json 4 5 6` with E8's settings:
  - HW=build/frozen_hw_rp18, TREE=0, RAILS_PLANNED=1, IN4_PLAN=gen/in4_plan_v6.json, STAMPS_ON=1;
  - tidy and SVIA left at their defaults;
  - nice 19, ionice c3, taskset 24-26;
  - kicad-cli through AppRunG.
- **Run:** started 19:14. s6 ended about 20:45, s4 about 21:00 and s5 about 21:08. The waiter gated all three by 21:13.
- **Measurement:** e11/measure_seed.sh is E8's measure_seed.sh pointed at camp's tools. It runs route_kicad_pieces with `--router`, then four.py.
- **Plan base:** m/plan/pieces.json comes from runs/base, the 30143d8 planned build. runs/base equals e9c allc a0b7a6d7 item for item. The plan has 418 nets in pieces and 760 links.
- **Pieces:**
  - Seed counts are KiCad's, measured on the final boards.
  - "Signal" means every net except rails (names starting with "+") and GND.
  - My first s4 measurement ran while s4 was still in its last stage and read 179 links. I discarded it (kept as m/s4_early) and re-measured after s4 ended.

| | s4 | s5 | s6 | E8 s4 (db69cb1 era) |
|---|---|---|---|---|
| board md5 | 3241e40d | 35351a2b | f5b41e3e | 207151c2 |
| KiCad nets / links in pieces | **106 / 162** | 107 / 166 | 112 / 169 | 109 / 165 |
| signal nets / links | 96 / 111 | 97 / 117 | 101 / 119 | 99 / 117 |
| rail+GND nets / links | 10 / 51 (GND 24) | 10 / 49 (GND 22) | 11 / 50 (GND 22) | 10 / 48 (GND 22) |
| route_drc_gate | **0, PASS** | **0, PASS** | **0, PASS** | 6 clearance, FAIL |
| DRC violations | 17: connection_width 8, track_dangling 7, via_dangling 2 | 13 | 15: connection_width 9, track_dangling 4, via_dangling 2 | 24 (8 items_not_allowed, 6 clearance, 3 edge, ...) |
| placement-gate count vs plan 8 | 10 (cw 8→8, +2 via_dangling) | 9 (cw 8→7, +2 via_dangling) | 11 (cw 8→9, +2 via_dangling) | |
| four.py (6 legs) | all WHOLE | all WHOLE | all WHOLE | all WHOLE |
| lane gate | FAIL: 4 in pieces (PMCU_NRST, PMCU_SDA, TX_EN, RX_SEL); REF_MON vias 5/6 | FAIL: same four; REF_MON 5/6 | FAIL: PMCU_NRST, PMCU_SCL, PMCU_SDA, RX_SEL; REF_MON 5/6 | FAIL: same four as s4; REF_MON 5/6 |
| dc | 11 PASS / 0 FAIL | 11 / 0 | 11 / 0 | 11 / 0 |
| thermal | PASS (P2f 3.79 of 4.6; Ls 0.0157 of 0.030) | PASS (3.80; 0.0158) | PASS (3.79; 0.0157) | PASS |
| rules gate | FAIL 5 of 11: ep_vias 18, gnd_pad_via 104, via_size, fast_via_gnd 42, fast_se_via 88 | ep_vias 19, gnd_pad_via 106, fast_via_gnd 39, fast_se_via 101 | ep_vias 19, gnd_pad_via 104, fast_via_gnd 37, fast_se_via 103 | ep_vias 18, gnd_pad_via 103 |
| in2 (launch_check) | 71 | 73 | 74 | 104 |
| return vias | 50 failures (GND via unjoined 9) | 46 (8) | 46 (11) | 52 (8) |
| gnss keepout | 1 | 1 | 1 | 1 |
| pair_skew | 8 FAIL | 8 FAIL | 8 FAIL | 6 FAIL |
| labels | 0 failures | 0 | 0 | |
| POURS DROPPED | +3V3_RF In4.Cu 3 (RF-A-3) | same | same | (no p4 then) |

Every seed's DRC still contains connection_width items: min_connection 0.127, mostly GND pour necks. Against the plan, the routes change which necks exist: they remove some and add others. Each seed adds two dangling +3V3_RF vias, at U303.14's spot and at (42.2, 157.2). E8 also had two via_dangling items.

**Nets worse than the plan** (from the --base comparison, recomputed by e11/worse.py from the JSON files):
- **s4:**
  - +3V3 4→7, +3V3_RF 5→7, GND 17→24;
  - Net-(R501-Pad1), Net-(U412-AIN3), SM_VT and WDT_SET0, each 0→1.
- **s5:**
  - +3V3 4→7, +3V3_RF 5→7, GND 17→22;
  - DREF_DECL, MUX_SS, SM_VT and WDT_SET0, each 0→1.
- **s6:**
  - +3V3 4→7, +3V3_RF 5→7, GND 17→22;
  - +2V5_CML, DREF_DECL, MUX_OV2, MUX_SS, Net-(U412-AIN3), SM_VT and WDT_SET0, each 0→1.
- **E8 s4, for comparison:**
  - +3V3 4→6, +3V3_RF 6→7, GND 17→22;
  - PHY_RX_CTL, MUX_SS, DREF_DECL, SM_VT and Net-(U412-AIN3), each 0→1.
- **Where the route adds +3V3_RF pieces:** in all seeds the two new ones are U712.6/C737.1 and U812.6/C837.1. The plan's rail pass had joined them. The other five are the plan's own.

**The pick: s4.** E8's rule ranks by fewest KiCad links in pieces: s4 162 < s5 166 < s6 169. No seed has a drc_gate item, so the tie-breaks are not needed. s4 lives at e11/camp/build/campaign/e11/s4. I did no rework on it; E10's walled-set stage takes it from there once installed.

**Against E8's s4:**
- Links: 3 fewer (162 vs 165).
- route_drc_gate: 0 vs 6 clearance items. p5 is in, so 0 is as expected.
- in2: 71 vs 104.
- pair_skew: 8 FAIL vs 6.
- GND: 24 links vs 22.

## 2. U1405's +3V3_RF: the cause, and draft u14b

**Base:** runs/base is 30143d8 with no patch, built with FAN_WHY=1. It equals a0b7a6d7 item for item (cmpkinds 0/0), and its gate is 8.

On the control, +3V3_RF is in 6 pieces:
- the main piece;
- U303.14;
- U1405.5/.7;
- U1405.14;
- U1404.14;
- C1437.1.

**Cause** (from FAN_WHY, the stamps and the copper):
1. **Pin 14 never gets a via.** The plan wants it to drop into In4's RF-A, which lies under pin 14 only east of x 77.25, the edge of REF_MON's In5 lane guard. The one via spot there is (77.25, 162.95). With IN1_P's copper gone, a 0.3 mm via fits there with at least 0.30 mm clearance on every layer. But the spot is taken by routes.py's CLU_ESC entry for Net-(U104-IN1_P) (routes.py:6477). That entry is the planned escape of U104's unused IN1+, which is pulled down by 1 k through R121 on B. Its F.Cu run goes west along y 163.0, under U1405's pins 14-16, to a 0.3 mm via at board (45.70, 65.10). The router then brings IN1_P back east on B.Cu to R121.1. FAN_WHY for pin 14 names R121.2, R122.1 and the IN1_P/IN1_N lines.
2. **DCLK_VINM is forced into a ring.** Pin 16's pocket is closed by:
   - IN1_P's via and its B.Cu leg;
   - DCLK_IN (pin 1 to C1434.2);
   - the planned +3V3_RF track at x 74.6, the RF-A-2 tap.

   Its STAMP is walled in (79 steps), so the router laid DCLK_VINM from pin 16 east under pins 14/13, then around the whole chip on B.Cu, through y 153.45, and down the west side to R1432.2. That ring encloses pins 5/7, pin 14 and C1437.1, so every rail-plan tap is walled in ("TAP LEFT U1405.14 walled in (26 steps)").
3. **G1_VT's P30 links** (revb_plan.p30_vt) run along page y 156.25, between C1437.1 and pins 5/7, with vb on pins 5/7's old via spot. Inside the ring this leaves pins 5/7 nowhere to go. In u14b, once the ring was gone, C1437.1 was joined around the links.

**Drafts** (e11/patches; routes.py U1405_RF_ESC, after DENSE_LATE, DRONECHIRP_U1405_RF default 1):
- **u14a** (e2bf5142): pin 14's line was refused at plan time ("C133.2 GND": _clear_of takes pads as rectangles). I stopped it.
- **u14b** (**ac080e956b78**) has two planned B.Cu lines:
  - **Pin 14:** east under pin 13, between the pin row and C134/C133's ground pads, to the +3V3_RF hop at board x 50.6. It is 0.15 mm wide, then 0.1 mm through the 0.44 mm gap between C133.2's corner and U104's paddle via.
  - **Pin 5:** west past pin 4 and down to the RF-A-2 tap via at board (44.70, 65.10).
  - **Code change:** wall_escapes accepts a width per segment.

**u14b result** (runs/u14b pcb a28eae01d117, one --planned build, seed 4):
- **+3V3_RF:** 6 → 3 pieces. U1405.5/.7, U1405.14 and C1437.1 are all in the main piece. Left: U303.14 and U1404.14.
- **Identity:** cmpkinds against a0b7a6d7 gives 138 / 125 items (segments 111/103, vias 14/9, zones 13/13). That is narrower than p5's 403/453.
- **Gate: 8 → 9. FAIL; it adds items.**
  - Two connection_width 0.1000 items on the 0.1 mm segments (min_connection 0.127).
  - One new GND-bottom pour neck, 0.0087.
  - Two GND items gone.
- **Two signal nets now in pieces in the plan:**
  - **DCLK_VINM:** the ring is cut, and pin 16's pocket has no via spot while IN1_P's B.Cu leg closes it.
  - **DCLK_DECL:** pin 4 is walled in by the new pin-5 line, VCAL pad 3 and CLK_SM_N's planned via.

  The control has both whole. The placement gate does not count unconnected items, but this is a real regression.

**Ruling: stopped here, not installable.** u14b proves the pads can be joined, but each piece of copper that joins them walls in a neighbour. That is because one item takes the space all of them need: IN1_P's west escape under U1405's south row, with R121 on B. I checked a gen-only fix that moves IN1_P's via to (77.80, 162.94), east of pin 14's spot, and it fails. The grid's novia ring keeps every via 0.385 mm from any pad edge. Between pin 13, C134.2 and U104.3, no spot is left for IN1_P's via together with pin 14's via over RF-A.

**Recommendation:** fix the source in placement or the schematic, not in gen. Move IN1_P's pull-down R121 onto F.Cu beside U104.3, as pl_tap15 did for R122/IN1_N. Alternatively, revisit in the schematic how U104's unused IN1 pair is terminated; I have not checked its datasheet. Then:
- IN1_P never leaves F.Cu;
- pin 14 takes a 0.3 mm via at (77.25, 162.95) into RF-A, at the plan's own spot;
- DCLK_VINM gets via spots west of pin 16 ((75.95, 162.2)) and north of R1432.2 ((73.65, 163.95)) instead of the ring;
- pins 5/7 and C1437.1 should come free once the ring is gone. This is not measured; in u14b C1437.1 joined once the ring was cut.

This needs a placement edit, which is the coordinator's or owner's call. Without it, U1405.14 stays open as on 30143d8.

## 3. Still open
- The pick s4: E10's walled-set stage, once installed.
- s4's remaining gates:
  - lane gate: 4 nets in pieces, plus REF_MON 5/6;
  - pair_skew: 8 FAIL;
  - rules: 5 of 11 failing;
  - in2: 71;
  - return vias: 50;
  - gnss: 1;
  - connection_width necks.
- +3V3_RF:
  - U1405.5/.7, .14 and C1437.1: see §2 for the placement fix;
  - U1404.14 (TAP LEFT, walled in 86 steps) and U303.14: not looked at;
  - U712.6/U812.6: lost in every route.
- RF-A-3 (In4) is still dropped as an orphan. Its jumpers to RF-A and RF-A-2 are NOT LAID (walled in).

## Files
- **Measurements:**
  - m/plan, m/s4, m/s5, m/s6 (m/s4_early is the discarded pre-final read);
  - worse.py, measure_seed.sh, four.py.
- **Builds and gates:**
  - runs/base, runs/u14b;
  - out/pc_base.txt, out/pc_u14b.txt;
  - boards/{base,u14b}/drc.json.
- **Patches:** patches/u14a.patch, patches/u14b.patch.
- **Helpers:** cuexport.py, spotfind.py and netpieces.py are read-only measurement helpers. The scratch geometry checks are in the session scratchpad only.
- **Trees:**
  - camp is kept: it holds the seeds, including the pick;
  - gt is kept: pc.sh needs it;
  - u14, u14a, u14b and base were removed.
