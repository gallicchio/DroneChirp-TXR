# Finish-gate triage: s501's finished board (agent 23f, 2026-12-16)

Board: build/rc3/finish/f_a24s_r10s501/16_fields (plan fr5c 7177bb46f6f4, placement 10f9). Gate outputs:
build/rc3/finish/f_a24s_r10s501/gates. RC2.1: build/rc3/rc21_gates/gates. Bars: HANDOFF section 3 item 4 (floor rule:
beat RC2.1 on every gate, else item by item) and DECISIONS 2026-12-10 08:35 (must pass: in2, in5_split, DRC 0, no dc
IPC row, sheet hug; fast_return <= 30 with the outside-box items at 0 or item by item; power_vias 0 outside the boxes or
item by item; analog_ref and cp_ground item by item).

Classes: (A) fixed by queued plan fixes (fr5e/fr5f); (B) a finish step or tool fix; (C) needs planned copper;
(D) a ruling, item by item; (E) already beats RC2.1.

In-box/outside counts are from tools/rc3/s6_list.py on s501's gates (gates501/s6_s501.txt).

## Summary table

| gate | s501 | RC2.1 | bar | class | smallest next action (owner) |
|---|---|---|---|---|---|
| pieces | 5 nets | 0 | 0 | A | fr5e/fr5f plan all 5 (SPI_MOSI, C509-Pad2, ATTA_LE: fr5e; Q501-G: fr5d; S_ALERT_N: fr5f). Read on fr5f's seeds (agent 24) |
| drc | 8 viol. + 5 unconn. | 0 | 0 | A + B | 5 J1-peg / edge / hole-to-hole items: fr5e (a23 + a24 fixes). 2 tidy items (U303.8 vs +3V3_RF, ISNS_3V3 vs +5V_SZG via): DRONECHIRP_TIDY_HARD=1 (installed). Unconnected: pieces. plan_drc + DRC on fr5f's seeds (agent 24) |
| copper_short | 6 | 0 | 0 | A + B | = DRC's 2 clearance + 4 hole_clearance above |
| sma_legs | 1 (J703, +5V 3.56 mm) | 4 | 0 | A | agent 24's fr5e J703 twin at 4.35 mm (grow_vias' finish twin was the item) |
| fast_nb | 1 run (RX1_P/+3V3 In2 5.6 mm at 0.20) | 3.3 mm longest | none > 4 mm | A | the +3V3 seam: fr5d + tidy flag. Read on fr5f's seeds |
| sheet | not hugged | PASS | hug | B | `translate_board --hug` after the finish (section 3 item 3; not a defect) |
| lane_match | 0.2 ps nominal, corners 0.3-5.2 | 45.2 (35.9-52.9) | 5.0, corners too | E + B | gen/tune lane target at the corner midpoint (below). Coordinator authorizes; a gated patch (a23 or a24) |
| in2 | 1 (G1_D) | PASS | must pass | C | re-draw G1_INJP's planned In3 row off G1_D's In2 line (below); fix file (a23) |
| fast_return | 33 of 110 (15 outside boxes) | 40 of 142 | <= 30; outside 0 or item by item | C | plan return-via spots beside the 15 outside-box vias; the finish's ret step found no room (0 of 65 placed, 18 no room). Spot search + fix file (a23) |
| return_vias | 33 (29 far + 4 unjoined) | 40 | floor | E (+C) | same spots as fast_return; 4 "GND VIA UNJOINED" (TX0_N, TX1_N, RX0_N, G0_INJP: B fill doesn't reach their planned return via): (B) fill or (C) |
| power_vias (checks) | 66 (40 outside) | 283 | 0 outside or item by item | E + D (+C) | 64 of 66 cleared by dc's solved current (power_vias_dc): rule on those 64 with dc's numbers; plan the 2 left (next row) |
| power_vias_dc | 2 of 66 left | (new gate) | 0 | C | twin ISNS_CML's via (60.16, 15.44); upsize or twin Net-(R510-Pad2)'s 0.45/0.25 via (38.80, 57.60), 0.75 A of 0.83. Fix file (a23) |
| gnd_pad_via | 3 (3.02-3.03 mm) | 17 | 0 | E + C | FL2304.3, FL3101.3, FL2101.3: a planned GND via 0.1 mm nearer each. All in bankA/bankB: S6 lists them. Fix file (a23) |
| shunt_gnd | 8 of 30 (0.58 worst) | 18 of 18 | 0 | E (+D) | stitch found no room for 9 pads; L2101/L2102/L3101/L3102 and R114, R701/R703, R801/R803 (0.58). Rule item by item, or plan vias (EM boxes) |
| edge_stitch | 36 mm, 7 gaps | 718 mm, 17 gaps | 0 | E + C | 7 gaps, all slot edges (worst 7.2 mm, slot x 50-62 y 30-33). Plan GND vias at the stitch step's "no room" points; the west-bus slot bridge (x 16-18) is S_REF_MON's (In1-only, ruled) |
| fence_density | 19 of 33 | 21 of 29 | 0 | E + D | FFQ/FFQB_A/B (0-0.12 a mm, F.Cu, y 65-68) need fence room in the plan; rest item by item |
| uncoupled | 11 of 11 | 11 of 11 | 0 | D (ruled) | known RC3 placement limit; S6's model closes it (TX eye >= 63 ps, clock swing within 0.5 dB) |
| analog_ref | 10 nets | 3 | item by item | D | all planned rows; per-net table below |
| jlc spacing_3w | 365 pairs, 28 nets | 71, 12 | floor | B + D | 133 of 365 are a pair's own legs (CLK_Q2P / Net-(U103-Q2_N), CLK_Q0P / Net-(U103-Q0_N)): jlc doesn't know those pairs (tool fix, coordinator). Rest 232 on 25 nets: REFCLK/P2C_CLK vs S_TX_EN, F9PA_SDA (B) |
| jlc acid_trap | 79 | 46 | floor | B | 79 of 679 corner items; +3V3 11, +3V3_RF 10 (rail rows). Tidy or clean step (agent 24) |
| jlc stitch | 26 nets, worst 4.35 mm | 23 nets, 5 "none within 3.5" | floor | E + C | count up, severity down: s501's worst 4.35 mm against RC2.1's none within 3.5. Same vias as edge/fast |
| pdn | 11 of 52 ports | 12 of 46 | floor | E + D | U501 (+5V, 0.80 ohm flat: a resistive feed) and U812 (+3V3_RF, 1.0 ohm at 5 MHz) are new; R815 1.35 vs RC2.1 0.75. Rule item by item, or (C) U501's +5V feed |
| cavity | 1 mode (In3-In4 11.16 GHz, by SQ_N) | 0 | floor | C | GND vias in box (37.0-44.6, 86.8-96.7); the finish's cav step had no room at 7 points. Plan 2-3 vias (a23) |
| rules choke_bypass | FB401 | FB401 + L288, L388 | floor | E + D | FB401's cold net ISNS_3V3 has no cap; nearest +3V3 cap C410 6.11 mm (rule 5.0). Rule it (RC2.1 carried it) or add a cap at rc3_12 |
| rules netclass | +2V8_GNSS in Default | same + DIFF empty | floor | E + B | add +2V8_GNSS to the Power class in gen (coordinator) |

## lane_match: why "0.2 ps against 5.0" fails

checks.py's lane_match (tools/rc3/checks.py:2568) gates the nominal mismatch and the worst eps_eff corner
(`rng[1] <= LANE_LIMIT`). s501's corners run 0.3-5.2 ps, and one corner is over 5.0.

Signed lane0 - lane1 (data minus clock), from sim/pair_skew on the finished board (gates501/lane_corners.py):

| eps_eff outer / inner | ps |
|---|---|
| nominal 3.15 / 4.40 | -0.18 |
| 3.00 / 4.20 | -0.27 |
| 3.00 / 4.70 | -5.19 |
| 3.30 / 4.20 | +3.87 |
| 3.30 / 4.70 | -1.05 |

The two lanes mix layers differently. Lane 0's data minus clock has 14.97 mm more outer copper and 10.83 mm less inner
than lane 1's (TX0 F.Cu 41-42 mm against TX1's 23-24 mm; lane 1's clock has one via fewer). With outer and inner moving
apart, the corners spread from -5.01 to +4.05 ps round the nominal.

gen/tune.lane_match stops at the nominal (target 1.5 ps); it put a 1.0 mm trombone on TX1 and reached -0.18 ps. Its
corners don't enter. Centring the nominal at +0.48 ps (lane 0 later by 0.66 ps, about 0.11 mm more outer on TX0, or
about 0.11 mm less on TX1's trombone) gives corners of +/-4.53 ps. That passes with a 0.47 ps margin and changes no
layer mix.

Smallest action (B): tune.lane_match's target is the corner midpoint, not 0. It needs each pair's per-corner delays,
which pair_skew's _measure already returns (`means`). This is a gen/tune.py patch, gated (for example
DRONECHIRP_LANE_CORNER=1) and byte-identical with the flag off; the coordinator authorizes it. The zv93 rehearsal passed
(0.9 ps, corners 0.9-4.7) only because its nominal fell on the good side.

## in2: G1_D's In2 line (one failure, must pass)

The failing line is G1_D's In2 line (44.49, 59.91)-(44.49, 64.35), 0.22 mm wide (launch_check prints board + 25). It
has 39 of 303 points with no In3 GND under it or within 3 widths beside it, from (44.49, 63.46) to its via at (44.49,
64.35).

The cause is G1_INJP's planned In3 row (46.9, 63.7)-(44.32, 63.68)-(43.92, 64.1)-(43.08, 64.1). It crosses directly
under G1_D's In2 line 0.02 mm off its centre, then runs 0.17 mm from it to the via. The same rows are gnss_clear's known
G1_INJP entry (0.288 mm from G1_D's via).

Fix (C): G1_INJP's In3 piece between its vias (48.7, 63.8) and (42.58, 63.8) is re-drawn so that it crosses G1_D's line
outside the In2 line's 3-width band, or below the G1_D via. It is planned with G1_D's In2 line as a 1.6 mm In3 keep-out
and verified on a filled board with launch_check --in2 and gnss_clear. Owner: a23, as a fix file for agent 24's plan
after fr5f.

## fast_return / return_vias

- s501 has 33 of 110 fast vias over 1.0 mm from a ground via. The bar is 30 or fewer, and the 15 outside the EM boxes
  must reach 0 or come item by item.
- The finish's stitch step placed 0 of 65 "ret" vias (18 had no room) and 0 of 16 "lanes" vias (5 had no room).
  The routed board has no room left, so the spots must be in the plan.
- The 15 outside-box vias are all planned:
  - GNSS centre (x 32-54, y 62-68): G0_D (32.09, 62.75), G0_MQ (38.30, 62.05), G1_D (44.49, 64.35), G1_INJN (44.50,
    67.30), G1_INJP (42.58, 63.80), G1_MQB (53.80, 66.95) and (53.80, 67.65), LOOP0_N (41.70, 63.55), LOOP0_P (42.35,
    63.15).
  - PLL (x 35-42, y 85-91): U102-OSCinM (41.90, 85.70), REF_OUT2N (41.83, 88.75), SQ_N (35.80, 89.00) and (41.20, 88.30).
  - J1 field: TX0_P (14.90, 31.20), TX1_P (35.60, 5.35).
- The 18 in-box items (bankA 2, bankB 8, legs0 4, legs1 2, lane0 1, lane1 1) go on S6's list.
- Reaching 30 needs at least 3 more; reaching the outside bar needs all 15.
- Action (C, a23): a spot search on the fr5f model for a GND via within 1.0 mm of each outside-box via. It must clear
  other-net copper at laycheck's via rule, be 0.66 mm or more from other fast vias (stitch's AWAY_MIN), clear the bans,
  and keep 0.25 mm hole to hole. Any spot that needs a slow row moved comes with that row's re-draw. Verify with laycheck,
  plan_drc, gnss_clear and fast_nb. Items with no spot go to the coordinator one by one.

## power_vias (checks) and power_vias_dc

- checks.py's power_vias counts 66 (RC2.1 283; zv93 63), 40 of them outside the boxes. The same 66 under dc.py's solved
  current leave 2, so 64 pass on current. Those 64 are rule items: trunk vias at 0.45/0.25, no second via within 1.5 mm,
  or lone on a gated rail, under 1.0 A by dc.
- The finish's grow step grew 149 and twinned 83; 27 couldn't grow and 78 found no room for a twin.
- Proposed (D): the 64 by dc's current. The 2 that dc leaves are (C):
  - ISNS_CML 0.60/0.30 at (60.16, 15.44): 0.615 A of 1.00, a trunk with no second via within 1.5 mm. Plan a twin.
  - Net-(R510-Pad2) 0.45/0.25 at (38.80, 57.60): 0.750 A of 0.83, lone on a gated rail (a heater string). Plan it at
    0.60/0.30 or add a twin.

## analog_ref (D, item by item; all planned rows)

| net | s501 run under a rail (facing layer) | filter / bandwidth | note |
|---|---|---|---|
| FF_NTC_A_P | In3 20.1 mm under +2V5_CML (In2); planned In3 23.1 mm | TH201 10k NTC, R459 100k bias, C441 10 nF differential + C440 10 nF, into ADS112C04 (sinc, 20 SPS) | the node is 10 nF to ground: about 0.5 pF of overlap is a 5e-5 divider before the ADC's filter |
| FF_NTC_A_N | In3 4.4 + 0.7 (+3V3) mm, In2 0.4 under VIO | same | |
| FF_NTC_B_P | In3 2.6 (+2V5_CML), In2 1.9 under +5V_HEAT (In3) | TH301 same | +5V_HEAT is switched (PWM); 1.9 mm at 10 nF |
| FF_NTC_B_N | In2 1.5 under +5V_HEAT | same | |
| CML_SNS_A | In3 2.7 (+3V3), 1.3 (+3V3_RF), 0.8 (+2V5_CML) | R295/R458 16.9k, C439 100 nF (about 94 Hz) into ADS112C04 | |
| CML_SNS_B | In3 6.8 under +2V5_CML | R395/R462 16.9k, C445 100 nF | |
| HEAT1_I | In3 2.2 (+2V5_CML), In2 1.1 under +5V (In3) | 0.5 ohm shunt R505 node; U407 ADC direct | 0.5 ohm source: coupling is negligible |
| HEAT3_I | In3 2.6 (+2V5_CML) | 0.5 ohm shunt R527 | as HEAT1_I |
| HEAT4_I | In3 3.4 (+3V3_RF), 2.5 (+2V5_CML), 2.4 (+3V3_PLL) | 0.5 ohm shunt R541 | as HEAT1_I |
| REF_MON_AC | In3 1.7 (+3V3_RF), 0.6 (+3V3) | C153 100 nF in, R149 4.7k, C155 12 pF: the reference monitor's AC path (10-200 MHz) | the only wideband net: 2.3 mm under two LDO-quiet rails |

Recommendation: accept 9 on these numbers. For REF_MON_AC (2.3 mm), either accept or ask agent 24 to move its In3 row off
+3V3_RF in the next plan.

## Other notes

- pair_planes: 2 of 23 (RC2.1 6). Both are B.Cu runs with no In4 under them, because the zone stops at the cold slot:
  - P2C_CLK at (50-65, 20-24), 17.3 mm;
  - REFCLK at (41, 30-41), 16.9 mm.
  The same question as S_REF_MON's bridge: a local In4 strip is a thermal-model item. Class E, with (D) or thermal.
- edge_stitch "no room" points from the finish's stitch step: (11.0, 31.5), (30.0, 31.5), (30.0, 32.0), (18.0, 33.0),
  (18.0, 32.5), (18.0, 32.0), (62.0, 31.5), (51.0, 33.0), (69.0, 31.5), (1.5, 148.8), (78.5, 148.8).
- cavity: the flagged mode is In3-In4 at 11.158 GHz near 11.25 (3 x 3.75 GHz): 6.3 mm2, centroid about (40.8, 92.9),
  strongest via SQ_N (41.2, 88.3). The stitch step's 7 "no room" points: (40.0, 92.8), (41.0, 92.8), (41.0, 93.8),
  (42.0, 93.8), (43.0, 93.8), (37.0, 95.8) and one more.
