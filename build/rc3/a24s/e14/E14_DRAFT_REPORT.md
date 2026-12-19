# E14 draft (site D = site B with E14's fixes): report

Pod layout agent 23f, 2026-12-19, 14:05. Assigned in DECISIONS 2026-12-19 ~12:3x. I used both of the two plan builds.
Nothing was committed, and nothing was written in ~/pcbs/DroneChirp-ECP5. All jobs were ledgered and have ended.

## Patches

All patches are in build/rc3/a24s/e14/patches. They apply on 30143d8 after the six batch patches; run_plan.sh checks the
batch md5s first (ce6ec995 46035038, ok in both builds).

| patch | md5 | what it does |
|---|---|---|
| e14_siteD_place.patch | 1901650e | 11 placement entries (design/mD.json). design.py on e13p: 0 problems (out/design_mD.txt). Every In4 reach pad is inside its polygon. |
| e14_siteD_in4.patch | b0f8bc77 | Byte-identical to site C's patch: RF-A-3 and "RF-A-3 link" deleted. RF-A reach + R1432.1. RF-A-2 reach = U1405.5, U1405.7, C1437.1. "RF-A-2 link" runs from RF-A with a wider box. |
| e14_siteD_gen2.patch | 1ca43dbe | **The draft's gen patch** (build 2): gen/revb_plan.py, gen/routes.py, gen/board_info.py. |
| e14_siteD_gen.patch | 7c86931f | Build 1's gen patch: the same without C1437.1's via. Kept as the record only. |

Placement (page mm, rot):
- U1405: rot 90 at (76.50, 163.15).
- C1434: rot 0 at (76.80, 165.85).
- R1430: rot 270 at (75.30, 166.31). R1430.1 now overlaps DCLK_T's planned via (75.50, 165.40), as R1430.1 does in e13p.
- C1436: rot 0 at (75.50, 160.45).
- R1431: rot 0 at (75.74, 159.40), and C1435: rot 0 at (77.75, 159.45). These are site C's north places. e14b's two refused
  GND vias are gone: build 2 shows 0 refused.
- R1432: rot 180 at (78.75, 165.85).
- C1438: rot 90 at (79.20, 161.55). It is off U104's paddle via, and C1438.1 is inside RF-A. I found the spot with design.py SEARCH
  using INSIDE=RF-A and AVOID=U104's via.
- C1437: rot 180 at (73.40, 165.90).
- C134: rot 0 at (82.10, 165.90).
- R122 (top side): moved 0.22 mm south, to (76.75, 164.37).

Gen item 1 (revb_plan.u1405_vpos, laid by routes.revb_copper next to u104_supply):
- The plan lays it first, before the fan-outs and the local nets.
- It is keyed on U1405.5 standing at the E14 site; other placements get nothing.
- What it lays:
  - A 0.3/0.15 +3V3_RF via at (74.71, 164.05), on RF-A-2's In4 fill (checked on e13p's and e14b's fills).
  - Its hole reaches 0.05 mm into pin 5's pad: via-in-pad, under the ruling.
  - It clears pin 4 (DECL) by 0.77 mm, pin 6 by 0.375 mm, R1429.1 (top) by 0.27 mm, and REF_MON_P on In5 by 0.25 mm.
  - B.Cu stubs, 0.2 mm wide:
    - pin 5 into the via;
    - pin 7 out of its tip, west to x 74.35, down, then 45 degrees into the via. It passes pin 6's tip at 0.172 mm; pins 6 and 8 are NC.
- Build 2 adds a 0.3/0.15 via in C1437.1's pad at (73.80, 166.10), also on RF-A-2's fill. See the open items.

Gen item 2 (routes.CLU_ESC):
- R122 moves 0.22 mm south, and the Net-(U104-IN1_N) entry and both R122.1 boxes move with it.
- The new line runs 0.40 mm west, then 45 degrees down, then west into R122.1. The log shows "WALL ESCAPE U104.4 ... end (46.75, 66.86)".
- R121 did not need to move:
  - The paddle via at the centre clears R122.1 by 0.215 mm and R121.1 by 0.29 mm.
  - Why 0.22 mm and not 0.20: ep_vias tests the router's 0.1 mm grid cell. The paddle centre's y of 66.15 rounds to the
    66.2 cell. With a 0.20 mm shift that cell is 0.37 mm from R122.1, inside the 0.385 mm no-via radius. At 0.22 mm it is
    0.39 mm, which passes.
  - At 0.25 mm, R122's courtyard would overlap C130's.

## Boards

| board | md5 | gate | notes |
|---|---|---|---|
| e14d (build 1) | cbefefe4cf10 | 8 | Every local target passed except C1437.1, which was left in a piece of its own. |
| **e14e (build 2, the draft)** | **6c48b3832233** | 8 | Every local target passes. |
| e13p (the batch) | 1f3b8493a8f0 | 7 | |

## Local checks on e14e

The full output is in out/check_e14e.txt; e14d's is in out/check_e14d.txt.

| check | e14e | e13p |
|---|---|---|
| U1405.5 / U1405.7 joined | **yes / yes** (main +3V3_RF piece) | no / no |
| C1437.1 joined | **yes** | no |
| U1405.14, U1404.14, U303.14 joined | yes, yes, yes | yes, yes, yes |
| +3V3_RF pieces | 2 (the other is C104.1, as in the base) | 3 |
| U1405 paddle via | GND 0.45/0.25 at the centre (76.50, 163.15). No EP VIAS SHORT line. | |
| U104 paddle via | GND 0.45/0.25 at the centre (80.00, 162.80). No EP VIAS SHORT line. | same |
| DCLK_T planned via | kept at (75.50, 165.40), 0.45/0.25. R1430.1 touches it, and R1429.2's F track ends on it. | same |
| DCLK_VINM | whole, 1.80 mm on B, 0 vias | 8.05 mm |
| DCLK_DECL | whole, 7.16 mm on B, 0 vias | 21.73 mm |
| DCLK reach | DCLK_T 0.66 mm (1 via) + DCLK_IN 1.09 mm. The 5 GHz path R1429.2 -> U1405.1 is 1.75 mm with 1 via. | 2.66 mm, 1 via |
| (b) inside the change's boxes | **no new counted item inside the boxes** | |
| four.py | all six WHOLE. REF_MON 104.0 mm, 3 via pairs (e13p 104.6). OUT3 61.4 mm, 1 via pair (e13p 60.3). DLY_OUT 56.5 mm, 0 via pairs (e13p 56.3). | |

The boxes are the same four as for site B: the U1405 old and new sites, C134's new place, and RF-A-3. Every moved part's
old and new places, R122, and both new vias lie inside them.

The plan still leaves DCLK_T (C1434.1 | R1429.2 R1430.1), DCLK_DECLR and DET_CLK in two pieces each, exactly as e13p does.
The router joins them.

## Reported only

- **(b) overall:** FAIL. Gate 8 against 7.
  - Two new counted items, both outside the boxes:
    - U413.11, a +3V3_RF B neck of 0.1146 mm at (90.50, 147.19);
    - a +3V3 F neck of 0.1137 mm at (61.67, 113.78). e14b had this one too.
  - The GND B neck at x 69.5-70.5 is MOVED (it is on step 6's list).
  - One item is gone: C298's +2V5_CML F neck.
- **(c):** 7 nets newly in pieces or in more pieces: +3V3 5->8, ISNS_PLL, Net-(U404-NR/SS), Net-(U405-FB_PG), SMP_NR, SWCLK,
  VBUS_S. 6 nets have fewer pieces, among them +3V3_RF 3->2.
- **(a):** copper only in one board, outside the site box: 2843 items only in e13p and 2852 only in e14e. +3V3 accounts for
  805 and 771 of those. Inside the box: 176 only in e13p and 161 only in e14e.
- **(e):** the same lines as e14b and e14d. Among them: HEAT4_S3 15 tracks + 2 vias, +2V5_SMP 11 + 5, +3V3_RF 11 + 4, +3V3 10 + 1,
  RX2_N/P 6/5, HEAT3_S4 6 + 1, RX_SEL 4 + 2. All of it is the board-wide re-lay that E16 is to contain.

## The in-pad vias: where the order notes collect them

Two places build the list from the board itself, so both new vias are listed with no edit:

1. **tools/route_rules_gate.py** writes OUT_DIR/order_via_in_pad.txt. It takes every hole whose edge is inside an SMD
   pad's copper. Its file header reads "for the order notes (Epoxy Filled & Capped)".
2. **mfg/fab_notes.py**: `vias_in_pads()` feeds `via_covering()`. The order form's "Via Covering" reason reads "N via holes
   cut component pads (ref.pin; ...)". It also notes that the design declares vias in pads (gen/board_info.VIA_IN_PAD).

epv.py on e14e finds U1405.5's via (74.71, 164.05) and C1437.1's via (73.80, 166.10) among the in-pad vias. The
neighbouring passives already had in-pad vias: C1437.2 GND, C1408.1, C1410.1, C126.1 and C1467.1.

My gen patch only changes the comment on gen/board_info.VIA_IN_PAD to name both vias.

One list is written by hand: **docs/HANDOFF_ROUTING.md line 331** (ECP5): "Order notes: via-in-pad (POFV) under the BGA
and the eMMC; ...". It names neither these vias nor the passives' existing in-pad vias. That line is the coordinator's to
edit at install. I did not edit it.

## Open items

1. **C1437.1's in-pad via goes beyond the brief.** The brief asked for the VPOS via only. In e14d, C1437.1 was left in a
   piece of its own. Its rail stamp was walled in by three things:
   - DECL's line, which now runs south of the VPOS via;
   - the REF_MON lane's In5 run at x 74.66, the base's own route;
   - R1440's pads on top.

   I added the via under the owner's via-in-pad allowance, the same way C1437.2's GND via already stands in its pad. On
   e14d's copper it clears TP_CLK_R (top) by 0.17 mm, TX_EN's In5 lane by 0.18 mm and +2V5_CML's B run by 0.32 mm.
   **The coordinator should confirm the ruling covers it.** If not, gen patch 7c86931f is the draft without it, and C1437.1
   stays unjoined.
2. **The redundant fan-out lines.** The fan-out still lays its "lines without a via" from pins 5 and 7: 0.15 mm on B, west to
   x 74.38, over and beside the planned stubs. They are on the same net and touch the planned copper. They are harmless
   but redundant. Making the fan-out skip pins already joined by plan would be a gen/ change, which I have not made.
3. **ep_vias' grid margin is 0.005 mm.** R122.1 is 0.39 mm from the 66.2 cell against a radius of 0.385 mm. The test is
   deterministic, but any change to R122, the via size or R.CLEAR would bring the EP VIAS SHORT back.
4. **The VPOS via sits near RF-A-2's corner.** It is 0.05 mm inside the polygon's lower box (the y 164.0 edge), and it is
   on the fill in every board I checked.
5. **(a), (c) and (e)** are all the board-wide re-lay. E16 rebuilds this draft with base copper outside the boxes held fixed.

Files:
- Checks: check_d.sh (check_site.sh plus epv.py) and epv.py.
- Placement and In4 tools: design/mD.json, design/mkin4d.py, and design/mkpatch.py, which now keeps a part's side (B or F).
- Scratch trees: dt holds the gen edits; pt is the batch tree.
- Logs: runs/e14d and runs/e14e.
