# Release dry run on fr5l's candidate s514, 2026-12-16

Run by pod agent 24 on copies; nothing in hardware/ was touched. The data files are in rc11/release_fr5l/ and
rc11/silk/fr5l/r10s514/. Every ruling is cited by its time and title in docs/review/DECISIONS.md (all 2026-12-16
unless dated).

## 1. The candidate: s514

s513 and s514 have the same gate table: the same gates pass and fail, by the same counts.
- Both: KiCad DRC 0, 0 nets / 0 links in pieces, plan_drc on the finished board 0 (0 KiCad violations), 15_clean
  in 3 rounds, cavity at K=24 0 flagged, dc PASS, fast_nb 0 (finished and routed), lanes_same 12 of 12.
- The tie goes to fanout_moves:
  - s514 moved 9 fan-out vias over 0.30 mm, none on a low-noise rail;
  - s513 moved the same 9 plus C289.2 on +2V5_CML (0.54 mm, low-noise);
  - so s514's moves are s513's less one, and none of them is larger.
- dc differs by at most 0.004 points (s514: PLL 0.707 %, RF 0.634 %, +5V 1.917 %; s513: 0.705, 0.632, 1.913).
  All well inside their limits, so this does not change the pick.

## 2. Steps (REPORT.md's re-run list)

| # | Step | Result |
|---|---|---|
| 1 | Finish, gates un-hugged (finish/f_a24s_r10s514/gates) | 27 gates, 10 FAIL (anchor, analog_ref and mask_dams positions are read from here) |
| 1a | Silk pass, gen/silk.py 04bc4a1232c6 with DRONECHIRP_SILK_FIX=1, on a copy of 16_fields (rc11/silk/fr5l/r10s514/out) | copper the same as 16_fields (15738/15738 items, 0 differ); KiCad DRC 0 items, 0 unconnected; plan_drc 0 |
| 2 | Hug (translate_board --hug) to r10s514/hw; `--verify`; `--check` | verify: "B is A moved; nothing else differs"; check: 140 x 235 at (25, 15), the same |
| 3 | tools/rc3/gates.sh on the hugged, silked copy (r10s514/gates) | 27 gates, 11 FAIL: the 10 above plus anchor's frame artefact; sheet PASS |
| 4 | Gate table: s514 against s511's dry run and rc21_now (release_fr5l/mk_cmp.py -> gate_cmp.txt) | section 3 |
| 5 | s6_list (with moved_rows), hole_keepout, plan_ends | section 5 |
| 6 | silk_audit / silk_audit2 on the hugged copies of 16_fields and of the silked copy; KiCad render (r10s514/after_{F,B}.png) | section 6 |

## 3. Gate diff against s511's dry run (both hugged)

- **Fixed:**
  - pieces 1 -> 0 (C507-Pad1 joined: fr5l's A'' plan).
  - drc 2 -> 0 (the staircase stub: fr5l's trimmed rows and CLEAN_CHAIN; C507's open).
  - return_vias 32 -> 31 (TX1_P's ground via on In4: the TX1 In4 box, 62.4 mm).
- **Same verdict, count moved by routing:**
  - power_vias 75 -> 77, and power_vias_dc 2 of 75 -> 2 of 77, with the same 2 left.
    - Items in s514 only: +3V3_RF (77.15, 74.40), +5V (41.30, 109.20), HEAT1_I (46.05, 128.25), HEAT2_I (40.70, 128.00), Net-(R531-Pad2) (51.10, 113.50).
    - Items in s511 only: +5V (20.82, 118.80), HEAT3_I, HEAT4_I.
    - dc's solved current clears every new item.
  - fence_density 20 -> 19 of 33.
  - jlc: spacing_3w 248 -> 246, acid_trap 75 -> 77, stitch 24 -> 25 nets. In stitch, TX1_P is in and FL2402-OUT is out; the worst listed gaps are the same.
  - labels notes 38 -> 39; rail_width and drain_pour shift by tenths.
- **Unchanged:** every other gate and checks.py rule, word for word except paths and run times. This includes uncoupled (TX clock lane 1, 7.33 mm), thermal, pdn's 11 ports, cavity, clk_clear and fast_nb.

## 4. Every FAIL

| Gate / rule | s514 | Standing |
|---|---|---|
| anchor (hugged) | 994 of 995 drifted | Frame artefact. Un-hugged: 0 drifted, PASS. Ruled 17:58 "Release dry run on s511 ...", ruling 1. A corner-reading patch is a Phase 2 candidate |
| analog_ref | 10 nets | Covered. 08:15 "Finish-gate triage of s501" (D): 9 accepted on their filters. 08:28 "Agent 23's gate fix file ...": REF_MON_AC accepted |
| jlc spacing_3w | 246 pairs on 29 nets | Covered. 09:14 "spacing_3w pairs a pair's legs by pin function ...": judged by fast_nb 0, clk_clear 0 and the SI crosstalk cases |
| jlc acid_trap | 77 | Covered. 09:14, same entry: DFM advisory, count recorded, fixed at order time if the fab's DFM holds any |
| jlc stitch | 25 nets, worst 4.02 listed | Covered. 17:58 (count up, severity down against RC2.1's 5.62 mm) |
| pdn | 11 of 52 ports, the same 11 as s501/s511 | Covered. 08:15 (E): count beats RC2.1's 12 of 46. 09:14: U501, U812 and R815 judged by zxi.py and accepted. **Open, not blocking:** L388, R201/R301/R710/R810 (VT bias) and R715/R716/R816 (pull-ups) have no per-port number in DECISIONS. Proposed: zxi.py rows for the record, using agent 23's tool |
| power_vias_dc | 2 left: ISNS_CML (60.16, 15.44), Net-(R510-Pad2) (38.80, 57.60) | Covered. 08:28 (ISNS_CML grown to 0.60/0.30, 0.615 A of 1.0); 08:48 "fast_return's 13 outside-box items ..." (R510's lone via accepted) |
| rules choke_bypass | FB401 | Covered. 08:15 (D): accepted, RC2.1 the same |
| return_vias | 31: 26 distances, 5 "unjoined" | Covered. 08:15 (E): beats RC2.1's 40. 13:21 "Agent 24's fr5k fixes are accepted ...": G1_MQB and TX0_P accepted, and "unjoined on B" is the wrong test for transitions that don't reference B. 08:48: outside-box fast vias judged by return-loop reactance, 2.5 ohm or less. **Open, Phase 2:** the gate should judge each transition's own reference planes (named at 13:21 as a finish-tool candidate) |
| in2 | 1: G1_D In2 line (69.49, 84.91)-(69.49, 89.35) | Covered. 08:28 (conditions a-c) and 08:48 "... G1_D crossing ... accepted" |
| pair_planes | 2 of 23: REFCLK and P2C_CLK on B north of the cold slot | Covered. 08:15 (D) sent them to the bridge study. 08:48 "S_REF_MON's whole north run on B lacks In4 ...": REFCLK and P2C_CLK pass as routed with the board's real planes |
| checks fast_return | 30 of 110 | Covered. 08:28 (bar 30); 08:48 (outside-box items by reactance); in-box items close only by S6's box EM (12-09 "The bar RC3's finish must reach") |
| checks power_vias | 77 | Covered. 08:15 (D): the items dc clears are accepted on dc's numbers; 2 left as above |
| checks gnd_pad_via | 2: FL2304.3 3.03, FL3101.3 3.02 | Covered. 08:28, accepted; S6 box EM models these pads |
| checks shunt_gnd | 8 of 30 | Covered. 08:15 (E): beats RC2.1's 18; in-box items stay on S6's list (12-09) |
| checks edge_stitch | 36 mm in 7 gaps | Covered. 08:15 (E): beats RC2.1's 718 mm; the 7 slot-edge gaps stay listed for S6 |
| checks fence_density | 19 of 33 | Covered. 08:15 (E): beats RC2.1's 21 of 29 |
| checks uncoupled | 11 of 11 | Covered. 12-09 20:20 "The uncoupled stretches outside the EM boxes stay as laid for RC3 ..."; 17:58 names TX clock lane 1 (7.33 mm against 5.92) on S6's list |

- **plan_ends** (not a gate): 31 near-miss joints (s511 32) and 12 free ends. The only positive gaps are the two +2V5_CML stubs at U201.12/U301.12 (+0.03 mm), accepted at 18:00 as redundant same-net copper. C140.1's staircase joint is gone.
- **Open, release step:** the title block's date reads 2026-12-01 (the silk identity line reads 2026-12-16). Proposed: the release hug sets it, `translate_board.py IN OUT --hug --date <release date>`.

## 5. S6 list, holes, moved rows

- **hole_keepout** (hugged): 0 of 4 holes with another net's copper within 3.2 mm. PASS.
- **s6_list** (release_fr5l/s6_list_hw.txt), against s511's, with these differences:
  - bankA gains the moved rows (+3V3 pocket 2 removed; HEAT2_SET G1 2 added);
  - bankB gains HEAT2_SET G1's 2 rows and one power_vias item, +3V3_RF 0.60/0.30 at (77.15, 74.40), which dc clears;
  - lineA and lineB gain SPI_SCK's planned rows (1 and 8);
  - outside, power_vias 48 -> 49.
- **moved_rows** s514 against s511 (finished boards; release_fr5l/moved_rows_s514_vs_s511.{txt,json}):
  - 9 nets' rows differ;
  - in the boxes: bankA +3V3 pocket -2, HEAT2_SET G1 +2; bankB HEAT2_SET G1 +2; lineA SPI_SCK +1; lineB SPI_SCK +8;
  - 0 new runs or crossings beside an RF, lane or clock structure.
  - Sent to agent 23 for S6's reruns.

## 6. Silk (SILK_FIX pass on s514; hugged audit, before -> after)

The same result as on s511's copy:
- thin lines 2222 -> 0;
- designators nearer another part: 149 of 414 (40 at 0.5 mm or more) -> 49 of 451 (0 at 0.5 mm or more; worst C823 0.45);
- H references 4 -> 0;
- TP names missing (silk_audit2) TP404, TP406, TP412, TP851 -> TP412 only;
- pin labels J901/J902 on B behind the pins; J406 on F.Fab;
- 18 of 18 jack labels.

The KiCad render (after_F/B.png) looks clean on both faces. What is left needs placement, so it goes to fr5m
(rc11/silk/FR5M_SILK.md): J406's strip, TP412's name, and the hidden references of D402, J103, J301, J302, J703, J803
and J902.

## 7. The In2-In4 cavity entries: SQ_P 424 ohm and REFCLK2_P 10.8 kohm at 3.75 GHz

The same entries are on s511 and s514. They are two tiny floating pieces of the In2-In4 "cavity", with no ground via
in either.

**How cavity.py builds the region.** The In2-In4 region is every 0.25 mm cell where In2 and In4 are both GND and In3
has neither GND nor another net's zone.

**What release_fr5l/cav_piece.py finds.** It reuses cavity.py's own functions, unchanged, on
pod_rc3_fin_f_a24s_r10s514.json. That region falls into 500 disconnected pieces. Each via sits in its own piece:

- **REFCLK2_P (77.0, 100.2)** is one cell, 0.0625 mm², with no ground via.
  - It is the via's own In3 clearance (REFCLK2_P has copper on In3 there, so In3's GND is cut back round it).
  - On the 0.25 mm grid, the In2 and In4 antipad holes fall in the next cell west, so the via's cell reads as In2/In4
    GND with bare In3 between (cav_cell.py).
  - C = ε0·εr·A/d = 3.94 fF (εr 4.4, d 0.618 mm), so 1/(ωC) = 10772, 5386 and 3591 ohm at 3.75, 7.5 and 11.25 GHz.
    That is exactly the log's 10771.98, 5385.03 and 3590.09. A one-cell piece has no mode at all.
- **SQ_P (67.4, 121.8)** is a 24-cell sliver, 1.5 mm², about 0.5-0.75 x 2.5 mm, with no ground via.
  - In3's GND fill stops about 0.4 mm short of In2's GND edge beside SQ_P's via. On In3 that band holds SQ_P's and
    C503-Pad2's via clearances and PLL_MUXOUT's In3 track, which is a track rather than a zone, so the model counts it
    as bare (cav_win.py maps it).
  - C = 94.6 fF gives 1/(ωC) = 449, 224 and 150 ohm. The log reads 424, 171 and 58 ohm, and the log's |Z| falls
    faster than 1/f.
  - The extra fall is the sliver's own series inductance taking it toward its quarter-wave zero. Its first
    open-open mode is c/(2·2.5 mm·√4.4) ≈ 29 GHz.
- The log's "max at 1.00 GHz" (1676 ohm and 40.4 kohm) is the bottom of the sweep, as a capacitor gives.

**Why 0 flagged is the right reading.**
- The gate flags a resonant mode within ±5 % of a clock harmonic that a fast via drives at more than 30 % of its
  peak. Neither piece has a mode anywhere near 3.75, 7.5 or 11.25 GHz: the cell has none, and the sliver's first is
  about 29 GHz. So nothing can ring at a clock.
- A high capacitive |Z| at a via port means the piece is close to an open circuit (3.9-95 fF). The via's return
  current goes through the neighbouring planes and ground vias, not into the piece.
  - The cavities that do carry it are In1-In2, In2-In3 and In3-In4, all 0 flagged at K=24.
  - SQ_P's In1-In2 |Z| is 69.5 ohm at 11.25 GHz.
- The pieces store negligible energy and can't couple anywhere. Their edges are open onto the well-stitched
  neighbouring cavities.

**Not to do.** A ground via inside SQ_P's sliver would turn it into a shorted stub whose quarter-wave resonance, near
14 GHz, sits closer to 11.25 GHz. Leaving it floating is the better state. If it ever needs to go, the fix is to
align In2's GND edge with In3's there, not to add a via.
