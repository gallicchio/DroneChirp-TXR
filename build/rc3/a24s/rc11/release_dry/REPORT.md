# Release-closure dry run on s511 (fr5k), 2026-12-16

Run by pod agent 24 on copies, with nothing in hardware/ touched. Written up by the coordinator from agent 24's
hand-back, because the agent harness refuses report files. The data files are beside this one.

## Bottom line

s511 passes the release flow except on seven gates where RC3 does not beat RC2.1. All seven are covered:

- **Ruled already:** analog_ref, in2, the three jlc rules (judged by fast_nb and clk_clear, both 0), and uncoupled.
- **fr5l's planned work:** pieces and drc (C507-Pad1's open, and the +3V3 staircase stub).
- **anchor:** fails only on the hugged copy, a frame artefact (finding 1).

## Steps (on copies)

1. **Copy:** `src/` is finish/f_a24s_r10s511/16_fields (pcb 5aaaccf83356, with .kicad_pro, .kicad_dru and checks/).
2. **Hug:** `tools/translate_board.py --hug` into `hw/` moved the board by (-5.0, 0) mm. `--verify` says "B is A
   moved; nothing else differs", and `--check` passes.
3. **Gates:** `tools/rc3/gates.sh` (rev rc3) on `hw/` gives the same verdicts as s511's own un-hugged gates, except:
   - anchor goes FAIL (finding 1);
   - sheet goes PASS.
4. **s6_list:** identical on the hugged and un-hugged gates.
5. **hole_keepout:** PASS on both (0 of 4 holes).

## Findings for the release flow

1. **anchor_check misreads a hugged board.**
   - anchor_check, analog_ref and mask_dams take their frame from gen/board_info.ORIGIN, which is still (30, 15) under
     rc3. The positions from pieces are 5 mm off in the same way.
   - On the hugged board (corner at (25, 15)), anchor reports 994 of 995 parts drifted. analog_ref and mask_dams print
     their positions 5 mm off, with unchanged counts.
   - checks.py, launch_check, pair_planes, plan_ends and s6_list read the board's own corner.
   - **Ruling:** anchor, analog_ref and mask_dams are taken from the un-hugged finish gates. The hug is proven a pure
     move by `--verify`.
2. **The RC2.1 reference was stale.** build/rc3/rc21_gates/gates dates from 12-10, and several tools have changed
   since.
   - RC2.1 was re-measured with `GATES_REV=` on a copy of rc21_gates/hw (md5 53232b995404) into `rc21_now/`:
     - spacing_3w 71 -> 38;
     - decoupling 36 -> 53, now measured as a copper path;
     - new gates: power_vias_dc 22 of 283, fast_nb 0.
   - No verdict flips. The table is built against `rc21_now`.
3. **plan_ends** lists 32 near-miss joints and 12 free ends on the closed board. KiCad joins all of them.
   - Two have a positive gap: +2V5_CML at U201.12 and U301.12 (+0.03 mm), and +3V3 at C140.1 (+0.08 mm). The C140.1
     one is the staircase head, which fr5l drops.
4. **15_clean leaves the staircase's last track,** DRC's one track_dangling item. DRONECHIRP_CLEAN_CHAIN fixes it.

## Gates RC3 does not beat (against rc21_now)

| # | Gate | RC3 (s511) | RC2.1 | Standing |
|---|---|---|---|---|
| 1 | pieces | 1 (Net-(C507-Pad1)) | 0 | fr5l plans it |
| 2 | drc | 2 (the staircase stub, C507's open) | 0 | fr5l and CLEAN_CHAIN |
| 3 | in2 | 1: G1_D at (69.49, 84.91)-(69.49, 89.35) | 0 | accepted (s501 triage) |
| 4 | analog_ref | 10 nets | 3 | 9 accepted on their filters; REF_MON_AC accepted |
| 5 | jlc spacing_3w | 248 pairs on 29 nets | 38 | accepted (09:14 ruling); mostly J1's B fan-out |
| 5 | jlc acid_trap | 75 | 46 | DFM advisory |
| 5 | jlc stitch | 24 nets, worst 4.35 mm (L2107-Pad2) | 23 nets, worst 5.62 mm, plus 5 nets with no ground via within 3.5 mm | count up, severity down |
| 6 | uncoupled | 11 of 11 | 11 of 11 | ruled (S6's model). The worst stretch is better on 9 pairs and level on 1, but worse on TX clock lane 1 (7.33 mm against 5.92, at (40.2, 68.7)), which is named on S6's list |
| 7 | anchor | hugged copy only | - | frame artefact (finding 1); 0 drifted un-hugged |

- **Met at the bar (0 on both):** pair_skew, gnss_keepout, cavity, detour, labels, copper_short, fast_nb, pad_to_slot,
  sheet.
- **Higher on RC3, info only:** via_in_pad 92 against 12 (allowed, filled and capped), rail_width 16 rails against 14
  (dc passes), void_size 2 fast 0402 pads against 0.
- **RC3 beats every other gate,** among them:
  - checks 7 FAIL against 20;
  - thermal P2f 2.53 ps against 3.42;
  - return_vias 32 against 40;
  - pair_planes 2 against 6;
  - power_vias_dc 2 against 22;
  - fast_return 30 against 40;
  - lane_match 0.4 ps.

## Silk against ~/OpticsPCBs/CLAUDE_PCB.md section 6

This was a script check on the written board. A look at KiCad's own render is still to do on fr5l. None of the hits is
fixed yet.

- 2222 footprint silk lines under 0.15 mm (2144 at 0.12 mm), across 878 stock footprints.
- Unnamed test pads: TP404 SDA, TP406 MOSI, TP412 2V5 CML, TP851 GND (gen/silk.py found no room).
- No per-pin labels on J406 TELEM, J901 F9P A and J902 F9P B (each JST-GH 6): a name only.
- Mounting-hole references H1-H4 are printed.
- 149 of 414 references sit nearer another part than their own, 40 of them by 0.5 mm or more. The worst are J301 (by
  D301), J406, J103, J902 and D402. The jacks' references are also printed beside their labels.
- No hit on: identity text, text sizes, silk off the board, jumpers, and RF jack labels (label_check 36 of 36).

## Re-run list for fr5l's finished board

1. The finish, then gates un-hugged. Anchor, analog_ref and mask_dams positions are taken from these.
2. Copy, hug, `--verify`, `--check`.
3. `gates.sh` on the hugged copy.
4. `mk_table.py` against `rc21_now`.
5. `s6_list`, `hole_keepout`, `plan_ends`.
6. `silk_audit.py`, plus a look at KiCad's render.
