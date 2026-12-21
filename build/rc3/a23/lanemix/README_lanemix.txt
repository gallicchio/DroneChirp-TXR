lanemix (Pod layout agent 23f, 2026-12-17): can the two TX lanes' layer mix be rebalanced for real lane_match margin at the
eps corners?  Report only: no gen/, tools/, plan or package changes.  Board: finish/f_a23f_n2s517/16_fields (read only);
copper from build/pi/pod_rc3_fin_f_a23f_n2s517.json (design frame).

Files: pieces.py (pair_skew's own walk, every piece of the 4 pairs) -> pieces_n2s517.json/.txt; model.py (categories,
corners) -> pieces_n2s517_cats.json; table.py -> table_n2s517.txt; scan.py, t2fine.py (what-ifs re-aimed by the tune to
the corners' midpoint); rows.py -> fix_A6/A18/B.json (candidate rows, plan frame); corr_*/ (corridor.py), room.py ->
room_*.txt (pads, vias, pours too); viasearch.py, bpartial.py (via spots); bumproom3.py, broadside2.py (In2 bump room,
planes, In3 exposure).  The model reproduces pair_skew: corners -0.13 -5.43 +4.33 -0.97 ps, half-spread 4.88.

Q1  where the imbalance is (mm, mean of P and N; ps/mm: outer 5.920 [5.777, 6.059], outer coupled 5.777 [5.638, 5.913],
    inner 6.997 [6.836, 7.231]; a mm of lane difference moves the corner spread by 0.28 outer, 0.39 inner)
                        F.Cu   B.Cu  In2    In3    (coupled F/B) vias span(mm, inner eps)  nominal ps
    lane 0 data TX0     42.18  1.07  10.81  36.73  28.86         3    1.424                 600.25
    lane 0 clock Q0      5.15  5.46  26.77   0.00   3.55         3    2.847                 275.21
    lane 1 data TX1     23.12  0.83  11.38  45.60  17.74         3    1.424                 553.56
    lane 1 clock Q2      7.33  0.00  24.44   0.00   0.80         2    1.221                 228.49
    lane 0 - lane 1: outer +16.0 mm (TX0's F.Cu: its 40.5 mm F.Cu run with the 4-finger trombone, x 40.3-44.2,
    y 73.3-80.3), inner -11.8 mm (TX1's In3 is 8.9 mm longer than TX0's; Q0's In2 2.3 mm longer than Q2's), via span
    -1.6 mm (Q0's three vias span more).  Lanes 325.05 / 325.08 ps nominal.  Half-spread 4.88 ps: with LANE_FINE's
    re-aim to the midpoint the gate passes by 0.12 ps; with the 1.45 ps tune step it fails [0.1, 5.4].

Q2  candidates (each re-aimed by the tune; half-spread -> margin to 5.0)
    A   lane 0 data's F.Cu run moved to In2 from its In2/F via pair (y 66.6) south, the via pair moved to the cut;
        0 vias added.  <= 4.0 needs x >= 3 mm (x 4: 3.66; 6.6, the whole straight: 2.88; 16: 0.06).
        Room: the In2 rows clear (to the straight's end, y 73.3); past it +3V3_PLL's In2 tracks lie under the
        trombone (overlap up to 0.88 mm).  The via pair: no spot along the straight clears every layer by 0.15
        (viasearch: 53 single spots, x 39.50-39.75 y 71.4-71.8, no pair); at y 72.7 the P via sits on SZG_SDA's
        In3 track (-0.18) and the N via on S_REF_MON's (-0.23), VIO's In3 track 0.03 away.  Edge.Cuts, slots, NPTH,
        courtyards, keep-outs: clear (corridor.py).  So A needs the In3 bundle SZG_SDA / S_REF_MON / VIO moved
        ~0.5 mm off the via spots: a plan change.
    B   lane 1 data TX1's In2 run (53.5 -> 63.3, 11.1 / 11.6 mm) moved to F.Cu, its In2/F vias (63.3) dropped: 2 vias
        fewer.  <= 4.0 needs y >= 2.5 mm (9: 1.60; all 11.4: 0.73).  Room: F.Cu is taken: ISNS_RF (-0.40, and R495.1's
        pad -0.10), G1_SP (-0.25), F9PA_SDA_C, SNS_SDA (-0.18), +3V3_RF's via 0.05.  Partial B (the via pair moved
        north): SNS_SDA's F.Cu blocks after 0.8 mm (needs 2.5).  Geometry checks clear.  So B needs SNS_SDA, ISNS_RF,
        G1_SP, F9PA_SDA_C re-routed and R495 moved: a placement and plan change.
    T2  (tune only, recommended) coupled stripline bumps on TX0's own In2 run (design (40.15-40.95, 56.45-66.35)),
        the lane-match length taken off TX0's F.Cu trombone; 0 vias; nothing else moves.
            In2 bumps per leg  2.5    3.0    5.0    6.0    7.0    8.0 mm
            half-spread        3.98   3.80   3.06   2.70   2.33   1.97 ps
            trombone           -3.0   -3.6   -6.0   -7.2   -8.4   -9.7 mm per leg
        Room (bumproom3, per 2 mm of run one bump: out a, top 1.0, back a; band + 0.15 against every other net's In2
        tracks, every via (ground fences included), pads and the In2 power pours): amplitudes 0.6 1.0 1.0 0.8 0.6, up
        to 8.0 mm per leg; on the side with the least In3 copper under it (broadside2) 7.0 mm per leg -> half-spread
        2.33 ps, margin 2.67.  Planes under the bump bands: In1 GND 92 %, In3 GND 32 % (the run itself: 88 / 13 %,
        the same environment).  New In3 copper under the bumps (In3 is 0.20 mm below In2): VIO 1.33, S_REF_MON 1.00,
        SZG_SDA 0.81, SNS_CML 0.42, R_GA 0.37, +2V8_GNSS 0.19 mm (the run already crosses 5.9 mm of these).  Trombone
        shortening only removes copper.
    T   (tune only) the same bumps on Q2's In2 run (lane 1 clock; room 17.8 mm per leg, planes 99 / 96 %), re-aimed on
        lane 0's trombone: the same half-spreads per mm, but both lanes' data - clock move (-42 ps at 6 mm) and it changes
        the TX clock, lane 1 path that row 7 measures (-0.26 dB, CM 53.8 mVpp, skew -8.0 ps on n2s517).  T3 (Q2 bumps
        re-aimed by TX1 F.Cu bumps) keeps the absolute delays but still touches row 7's path and adds bumps on two pairs.
    Not useful: bumps on TX0's In3 run (room 21 mm, but In2 / In4 GND cover under the bands only 28 / 22 %).

    What each could disturb:
      row 7 (TX clock lane 1): T, T3 directly.  A, B, T2 do not touch the clock paths.
      GNSS bar / S6 EM: A, T2 lie in lane 0's EM box (KiCad x 30-73.5, y 42-88.5): lane 0 EM re-run; B in lane 1's.
        T2's added broadside length over In3 nets is small (+2V8_GNSS +0.19 mm) and S6's lane 0 EM measures it.
      pair_skew rows: TX0's intra-pair row (coupled bumps: the four turns cancel; the tune keeps P/N matched as now);
        lane_match re-aimed.  The pairs' uncoupled row: bumps are coupled; T2 does not lengthen an uncoupled stretch.
        pair_skew counts bump length as straight stripline; the bump legs' 0.55 mm self-gap (3.7 w) makes the real
        delay a little less (a nominal bias on lane 0 well under 1 ps, not a corner spread).
      fences: T2's bump amplitude is bounded by every via (ground fences included), so no fence via moves; rules_check
        stitch should be re-run (the bumps stay within 1.15 mm of the run).  A moves the TX0 via pair (its return
        vias would move with it); B drops two vias and their return vias.

Q3  rough cost
    Placement and plan package (A or B): new rows for 3-4 other nets (A: the In3 bundle under TX0; B: 4 F.Cu nets and
      R495), new seeds routed, full finishes, every gate, S6 on the moved lane; about a full round (a day or more), with
      routing-closure risk in the two densest spots of the pod.
    Tune only (T2): one change to the lane tune (In2 bumps on TX0's In2 run as the re-aim's first step, then the F.Cu
      trombone; agent 24's tune with LANE_FINE), then re-finish the routed boards (no re-route), gates, and S6 lane 0
      EM only; a few hours per board.  Margin 2.3-2.7 ps at 6-7 mm (2.5 mm is the minimum for 4.0).
    Leave as a measured bring-up item: no layout cost; with LANE_FINE the gate passes by 0.12 ps (any later routing
      change can tip it), and a board's lane-to-lane offset sits somewhere in +-4.9 ps of nominal, to be measured on
      the bench (both lanes' data - clock at the flip-flops).
    Recommendation: T2 at 6-7 mm per leg, after LANE_FINE is in; leave A and B.

Addendum 15:15: T2's bumps laid as rows (t2rows.py -> fix_T2.json; broadside2's plan, chunks counted from the In2/F via
(40.4, 66.6) north: 0 west 0.4, 1 east 1.0, 2 west 1.0 (the jog), 3 west 0.8, 4 east 0.3; N is east of P): +6.89 / +6.77 mm
per leg; room.py: both legs clear every other net's tracks, vias and pads by 0.15 (nearest SZG_SCL In2 0.20, GND via 0.25,
+2V8_GNSS via 0.27); corridor.py: outline, slots, holes, keep-outs, courtyards clear.  (A first try with the chunks counted
from the other end hit +2V8_GNSS, SZG_SCL, S_ALERT_N: the sides matter.)  Chunk 0's N bump starts on the via stub in my
rows (an offset-curve artifact): a real bump should start 0.5 mm or more past the via.

Addendum 15:37 (agent 24's T2 sites, its dry run on n2s517/2_kelvin: E 0.845 @ y 65.15, E 0.845 @ 63.15, W 0.71 @ 59.79,
W 0.60 @ 57.79, design frame):
- room.py on them, nested right (t2rows24.py -> fix_T2_24.json, room_T2_24.txt): all 8 legs clear every other net's In2
  tracks, every via and pad by 0.15; nearest SZG_SCL In2 0.29, SZG_SCL's via (39.00, 57.00) 0.27; nothing of +2V8_GNSS or
  S_ALERT_N within 0.30; no non-GND pour within 0.15.  (Correction: my own fix_T2.json had the near and far legs' tops
  swapped: the bump-side leg is the outer U, top 1.3; its footprint is a 0.3 mm corner larger than I checked.)
- +2V8_GNSS on In3 runs diagonally (38.26, 57.66)-(39.94, 59.34)-(41.00, 60.40) and crosses the south run at y 59.55-59.85,
  where any second bump on that run must sit (both my chunk 3 and 24's bump 3).  gnss_x.py (In3 under each leg + 0.2):
  run as laid P 0.78 N 0.78 (balanced); with 24's bumps P 0.78 N 1.14 (|P-N| 0.37, all from bump 3's inner corner); with
  mine (approximate) balanced, but VIO |P-N| 1.95 and S_REF_MON 0.96.  The other nets crossed are not GNSS paths (R_GA a
  10k strap, SZG_SDA I2C, SNS_CML the TPS7A94's sense, VIO, S_REF_MON).
- Self-coupling bias (bumpbias.py, per mm of a: -0.109 ps with In3 GND below, -0.265 without; sections: each bump plus the
  same-side neighbours 2.0 mm apart, 4.45 mm of a in all): -0.5 to -1.2 ps, about -1.0 at the bands' 32 % In3 GND; lane 0
  faster than pair_skew says.  (Corrects "well under 1 ps" above.)  Inside the 2.3 ps margin at 6.0 mm (2.70 + 1.0 = 3.7).
