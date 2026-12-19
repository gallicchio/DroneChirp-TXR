# E14: site search for the U1405 group on the batch (pod agent 23f, 2026-12-19)

Base: batch plan e13p (1f3b8493). Trees: 30143d8 plus the six batch patches, with the md5s checked before each E14
patch (ce6ec995 / 46035038; run_plan.sh now does this). Plan builds only. No routes, no rework, nothing committed.

## Verdict
No placement-only site passes. Site B, the best candidate, failed its plan checks ((a), (b), (c) and (e)).
It also left U1405.5/.7 unjoined.

## 1. The site scan (e14/sitescan.py and sitemap.py, read-only, on e13p)
- **Scope of the scan.**
  - The group is U1405, C1434-C1438 and R1430-R1432, with their nets' copper lifted.
  - Centres are on a 0.2 mm grid, 8 mm round today's site, at all four rotations, then finer where needed.
  - A site is kept only if pin 1 is within 4 mm of the DCLK_T via.
  - It must pass the courtyard and pad checks, have a VPOS-pocket via spot, have a pin-14 spot, and leave room for one paddle via at the centre or 0.1-0.15 mm off it (routing.ep_vias).
- **Constraints the scan found:**
  - **C133 cannot move.** railplan.load (railplan.py:85-104, ANCHOR_TOL 0.05 mm) refuses an In4 polygon whose anchor has moved, and C133.1 anchors RF-A, the main pour. The same code refuses a polygon if a reach pad leaves it: C134.1 and C1438.1 for RF-A, R1432.1 for RF-A-2, C1437.1 for RF-A-3. So any site move also needs an in4_plan_v6 edit.
  - **U104.5's supply via stays.** It sits at (79.25, 165.00), placed by revb_plan.u104_supply. It puts pins 11/12 on a via at every rot-0 site south of today's, (77.8-78.4, 164.2-164.6).
- **Results:**
  - With C133 held and C134 free to move, only today's site is clear. Courtyard clashes: C133 at 1305 sites, R113 at 470, C110 at about 400. 775 sites have pad hits.
  - Today's site has no pocket via spot at all. G1_VT's planned B "U" and the via-dead stack of lanes (In2 RX2_P/N, In5 OUT0_P/N) under the VPOS row wall it in.
  - With pocket fill required, the one family left is rot 90 at (76.4-76.6, 163.1-163.2). Its DCLK reach is 1.9-2.0 mm against 3.9 mm today.
    - Its pocket spot is a small RF-A-2 island at the tip of pin 5: the via overlaps the pad tip by 0-0.14 mm.
    - None of these sites has a paddle-via spot: the F pads R122.1 and R121.1 (U104's IN1 terminations) sit over the paddle centre.
  - Rot 180 at (76.4-76.6, 163.0-163.15) has the same DCLK reach as today (3.84-3.93 mm). Its DECL ring cannot pass between the S-row tips and the DCLK_T via, so the ring would enclose the via. Rejected on paper.

## 2. Plan build e14b: site B (rot 90 at (76.5, 163.15))
- **Patches:**
  - e14_siteB_place 5f830e60 moves 10 parts: U1405, C1434, R1430, C1436, R1431, C1435, R1432, C1437, C1438 and C134. e14/design/mB.json; design.py found 0 courtyard overlaps and 0 pad hits.
  - e14_siteB_in4 c815c969:
    - RF-A reach gains R1432.1.
    - RF-A-2 reach becomes U1405.5, U1405.7 and C1437.1.
    - RF-A-2 link now starts from RF-A, with a wider box.
- **Build:** PGID 509845, core 26, rc 0, 2110 s, pcb b0ab73599ae4, gate 5 (e13p had 7). Full output: e14/out/check_e14b.txt.
- **(b) FAIL (1 new item), checked with gatemove's new displaced match and the boxes for this change:**
  - The GND B neck at x 69.5-70.5 is MOVED (shared-item match).
  - New: a +3V3 F neck of 0.1137 mm at (61.67, 113.78), 47 mm from the change.
- **(c) FAIL: 8 nets newly in pieces.** +2V5_CML, +3V3, GND, ISNS_PLL, SMP_FBPG, SMP_NR and VBUS_S all ripple board-wide. DCLK_T goes from 2 pieces to 3.
- **(a) FAIL: board-wide re-lay.** Inside the site box 180/171 items; outside 2776/2756 (+3V3 755/709).
- **(e) FAIL.** Many new plan blockers on camp s4's timing paths, for example HEAT4_S3 17, +3V3_RF 14+6 and HEAT3_S4 8+1 (see the check file).
- **four.py:** all WHOLE. REF_MON lane is 103.7 mm with 3 via pairs.
- **Targets:**
  - C1437.1 is now joined. RF-A-2 is reached by In4 hops to the RF spine, and C1437.1 has its own via on it.
  - U1405.14, U1404.14 and U303.14 are kept.
  - **U1405.5 and U1405.7 are still unjoined**, now as two separate pieces. The plan's DECL local route ran along y 164.30, straight over the pocket island, and the ring then closed round pins 5-8.
- **Regressions specific to the site:**
  - EP VIAS SHORT for U1405, because of R122.1 on F.
  - EP VIAS SHORT for U104, because C1438.1 sits next to U104's paddle via (80.00, 162.80).
  - The DCLK_T planned via (75.50, 165.40) was left dangling and tidy removed it, because R1430.1 no longer sits on it.
  - Two revb GND vias were refused because of R1431.1 (one of them, SM_GND, is dropped later by FAST_HALO anyway).
  - RF-A-3 was refused because of its own C1437.1 anchor; the site C draft deletes the polygon properly instead.
- **5 GHz path in the plan:** DCLK_T+DCLK_IN 1.34 mm with 0 vias, against 2.66 mm with 1 via. This does not compare like with like, since the DCLK_T via was removed.
- **Site C** (e14c, PGID 511082) moved R1431/C1435 north, clear of the GND vias, and deleted RF-A-3 cleanly. I stopped it at 11:51 because its log already showed the same two paddle-via losses. It counts as no result.

## 3. Recommendation
- **No more placement builds.** Every site that has a pocket needs gen-level items as well. Site B also re-lays the board as widely as E12's R121 move did, which is the problem E16 is meant to remove.
- **Carry site B (rot 90 at (76.5, 163.15)) as the E14 draft, with these fixes:**
  - **Placement:**
    1. R1430.1 on the DCLK_T via.
    2. C1438 off U104's paddle via, still inside RF-A (for example at C134's spot, with C134 further east).
  - **In4:** RF-A-3 and its link removed (draft e14_siteC_in4 b0f8bc77), keeping site B's reach edits.
  - **Gen, as gated patches for you or agent 24:**
    1. A planned VPOS via for U1405.5/.7, laid before the local nets on the RF-A-2 island at the tip of pin 5, with stubs from both pins, so that DECL routes around it. This needs your ruling on a via that overlaps a QFN pad tip by up to 0.14 mm. Plugged or capped vias would make it safe.
    2. R121/R122 (F) shifted by about 0.2 mm, together with their CLU_ESC entries, so that U1405's paddle via fits.
- **Then:** one plan build. Judge it after E16 makes the timing nets independent of the re-lay; with that, (a), (b), (c) and (e) measure the site itself rather than the board-wide ripple.
- **Rot 180 at today's site (your fall-back):** not built. On paper it lengthens the DCLK_IN/DCLK_T path by about 5 mm (it breaks the "no worse" constraint by design), and it still needs C134 moved out of the DECL ring.

## Files (in build/rc3/a24s/e14)
- Scripts: sitescan.py, sitemap.py, design/design.py, design/mkpatch.py, design/mkin4.py, design/mkin4c.py, check_site.sh, dclk.py.
- Scan outputs: out/sitescan6_*.txt.
- e14b: out/check_e14b.txt, out/np_e14b.json, out/blk_*.txt.
- Patches: patches/e14_siteB_*.patch and e14_siteC_*.patch.
- e12/gatemove.py (485cba9e) now has the displaced match.
