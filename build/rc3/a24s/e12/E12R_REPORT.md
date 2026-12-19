# E12 ruling: tasks 1, 3 and 4, and the ep_ties fix (agent 23f, 2026-12-18 23:20)

Base ECP5 30143d8. The control plan is a0b7a6d7 (e9c allc; its drc.json is e11/boards/base). Plans were built with
--planned, E6's settings and seed 4 (run_plan.sh). Checks: gatediff.py, netpieces_all.py + npdiff.py (all 1118 nets),
ripple_box.py (tracks and vias only one board has, inside and outside the boxes), eptie*.py, stampvia.py and
stampflood.py.

## Task 1: d1 = r121_place + r121_gen + d1_r1428_u303 (c90da9e8). Accepted.
- (a) Ripple against the control: 188/142 inside the 10 mm boxes (R121's old and new spots, R1428, the U303 notch) and
  657/663 outside.
- (b) Gate 8, no new non-zone item. The GND B necks 0.0648 and 0.1121 are gone; 0.0087 and 0.0787 are new (listed).
- (c) No net is newly in pieces. +3V3_RF goes 6 -> 3 and VAC_REF0 2 -> 1.
- GND is regrouped (23 pieces before and after):
  - R1430.2 and C732.2 are now off; R121.2 and C132.1 now join.
  - REF_MON's In5 lane moved 1.7 mm west, under R1430.2's old via spot.

## Task 4 and the fix: ep_ties on the chip's own side (patches/ep_ties_side.patch, 50baa846)
- **Finding:** in the control, the 9 F ties under B-side chips touch only the F GND fill; U107.9's also touches a GND
  via. None touches its own pin.
- **Refill test** (zones refilled as built, with the ties deleted, and with them moved to B): no net changes.
- **The patch:** gen/routes.ep_ties uses pads.layer[ref] (2 for a bottom chip) both for its exact clearance check and
  for the polyline. DRONECHIRP_EP_TIES_SIDE=0 restores the F ties.
- **Build ept** (the batch + the patch; 99e16fb5d7ee):
  - Gate 8, item for item the same as d1.
  - Pieces: every net the same as d1. Against the control it is the same as d1 (no net newly in pieces).
  - Ripple against d1: inside 10 mm boxes round the six tie chips, 32/35 (GND 16/22, +5V 16/13 at U105); outside,
    8/13 (+5V, GND, +3V3_DLY).
  - Ripple against the control: inside the batch's boxes plus the chip boxes, 238/192; outside, 647/661.
- **Pins:**
  - 14 B-side GND pins now have a B tie that reaches the paddle. This includes the 9 old pins except U105.9 and U105.16,
    plus U107.18, U105.3, U105.28, U1403.9, U1404.11, U1204.9 and U1407.9, which had no tie on F.
  - U105.9, U105.16 and U105.24 get no tie: gen's check (pads as bounding boxes) refuses them.
  - Every one of the 17 pins is in the main GND piece, as in the refill test.
- **Status:** passes. Added to e12/camp.

## Task 3: what walls U1405.5/.7 and C1437.1 (no draft; none passes)
**1. G1_VT's planned B links split the two.**
- The links are p30_vt's (gen/revb_plan.py, "the links on B.Cu"):
  - B's via (76.2, 157.96) runs north to y 156.25, west to x 74.95, then north to A's via (75.2, 153.95).
  - C's via (78.0, 158.25) runs north at x 77.9, then west at y 156.25.
- C1437.1 is under U810 (F) and lies north of the y 156.25 bar. U1405.5/.7's bar (y 158.6) lies south of it.
- Any join of A, B and C on B does this: A is at U810's NW corner, B and C are on its south side, and C1437 is under
  the chip.
- The DENSE_ESC/P30 comments place R1431/C1435 next to B's via. That was an older placement: since e86db5b they stand
  5 mm east.

**2. DCLK_DECL's routed B track closes both pockets from outside.**
- local_first lays it before the fan-out: from U1405.4 (west side) round the north at y 153.5 to R1431.1 and C1436.1
  (east side).
- On the ADL5904, DECL (pin 4) and CRMS (pin 9) sit at the two ends of the north row, and C1436 joins them. So any B
  link round the north closes in pins 5-8, and one round the south closes in DCLK_VINM (pin 16).

**3. No via spot.** Every cell of both pockets and of RF-A-3's whole In4 region (stamps 184-186) is barred:
- by pads and drills: 283/288, 472/676 and 705/867 cells. U810's pads on F are above them.
- the rest by G1_CK/G1_CKB/G1_D on F, the In2 lines (RX2, U103 Q2, RX_SEL) and the +2V5_SMP In4 pours.
- So RF-A-3 (in4_plan_v6, made for C1437.1) can never take a via, and its link from RF-A is walled in every build.

**4. Diagnostic vt0** (DRONECHIRP_P30_VT=0, otherwise the batch; ac6604af):
- C1437.1 joins U1405.5/.7 on B, and RF-A-3 is not dropped.
- The merged piece is still walled: "B DCLK_DECL(routed) 119, GND(pad) 62, +2V5_SMP(routed) 58".
- DCLK_DECL itself ends in pieces.
- So removing G1_VT's links is not enough.
- E11's u14b joined all three only because DCLK_DECL was left unrouted there: C1437.1 was fed round A's north end, and
  the bar from the west, both from the +3V3_RF via at (74.5, 159.75).

**Options, recommendation first:**
1. A planned DCLK_DECL (or DCLK_CRMS) crossing of U1405 on an inner layer, laid before local_first. DECL is a DC node
   (100 nF to CRMS; 4.02 ohm and 100 nF to GND), so a via pair costs nothing electrically. That frees B north of the
   chip for a +3V3_RF feed from the west, as in u14b. C1437.1 would still need u14b's path round A's north end,
   because G1_VT splits it from the bar. Via spots by pin 4 and by C1436.1 are not checked yet.
2. Move C1437 (100 pF) to the bar's side of G1_VT's links (between the legs, x 76.2-77.9, y 156.4-157.8; tight), so
   that one feed serves all three.
3. Housekeeping: drop RF-A-3 and its two link spines from in4_plan_v6. They can never be laid.

## Records
- Runs kept: runs/d1, runs/vt0, runs/ept, with drc.json under boards/. Trees vt0 and ept removed.
- e12/camp = 30143d8 + r121 (committed in the tree) + d1 + ep_ties_side + trace_u712 (applied).
- run_campaign.sh is set to seeds 4 5 6 on slice 24-26. It is held for E13.
- PGIDs 351493 (vt0) and 353534 (ept) are started and ended in the ledger. Nothing is running.
