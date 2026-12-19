# E12/E13 batch campaign: seeds 4, 5 and 6 (agent 23f, 2026-12-19)

## The run

- **Tree:** e12/camp, its own git root. It holds:
  - 30143d8;
  - r121_place + r121_gen, committed in the tree;
  - d1_r1428_u303;
  - ep_ties_side 50baa846;
  - e13_placement 51b65bf1 and e13_in4_c1476 e0a3a503;
  - trace_u712, which only prints.
- **Tree md5s:** placement.json ce6ec995, in4_plan_v6.json 46035038.
- **Settings:** E11's (route_campaign8.sh e12; HW frozen_hw_rp18; RAILS_PLANNED=1; IN4_PLAN=in4_plan_v6; stamps on). Jobs ran at nice 19 with ionice -c3.
- **Cores:** the slice was 24,26,27, because core 25 was held by e15 p15a.
- **Plots:** route_gates.sh in camp sends dc.py's plots to `--plots $o/plots`.
- **Timeline:** launched 08:59:16. The seeds ended at about 10:28-10:39 and the waiter gated all three by 10:43:27.
- **PGIDs:**
  - launcher 467199
  - s4 467228
  - s5 467231
  - s6 467234
  - waiter 467259
  - measure_all 468126

  All started and ended in build/rc3/a24s_pgids.txt.
- **Measurement:**
  - The base for pieces is the plan e13p: m/e13p/pieces.json, with 417 nets and 755 links.
  - Each seed was measured only after the waiter had gated it.
  - measure_seed.sh runs route_kicad_pieces with `--router`, then four.py.
  - collect.sh gathers the rest into out/collect_sN.txt. Its pad-level targets come from netpieces_all on the final board.
  - pieces rc=3 on every seed is route_kicad_pieces' "nets worse than the base" exit, not an error.

## Results per seed

| | s4 | s5 | s6 | E11 s4 / s5 / s6 |
|---|---|---|---|---|
| board md5 | 78bd279b | b2aecc53 | **479c58cb** | 3241e40d / 35351a2b / f5b41e3e |
| KiCad nets / links in pieces | 106 / 161 | 105 / 159 | **103 / 154** | 106/162, 107/166, 112/169 |
| signal nets / links | 96 / 113 | 95 / 113 | 93 / 108 | 96/111, 97/117, 101/119 |
| rail+GND nets / links | 10 / 48 (GND 24) | 10 / 46 (GND 22) | 10 / 46 (GND 22) | 10/51, 10/49, 11/50 |
| route_drc_gate | **0, PASS** | **0, PASS** | **0, PASS** | 0 / 0 / 0 |
| DRC violations | 17: connection_width 12, track_dangling 5 | 19: cw 15, td 4 | 11: cw 7, td 4 | 17 / 13 / 15 (each with via_dangling 2) |
| four.py (6 legs) | all WHOLE | all WHOLE | all WHOLE | all WHOLE |
| REF_MON lane (log) | 104.6 mm, 3 via pairs, 5 / 6 vias | same | same | 106.6 mm, 4 via pairs, 5 / 6 |
| lane gate | FAIL: PMCU_NRST, PMCU_SDA, TX_EN, RX_SEL; REF_MON vias 5 / 6 UNEQUAL | same | same | same (E11 s6: PMCU_SCL in place of TX_EN) |
| pair_skew REF_MON row | ERROR: SQ2_N, no copper U101.9 to C1426.1 | same | same | same |
| pair_skew FAIL/ERROR rows | 9 | 9 | 9 | 8 / 8 / 8 |
| lane match (data minus clock, lane to lane) | 184.9 ps | 100.6 ps | 199.9 ps | 16.1 / 14.5 / 14.8 ps (limit 5; FAIL in both) |
| in2 (launch_check) | 135 | 142 | 138 | 71 / 73 / 74 |
| return vias (GND via unjoined) | 52 (6) | 51 (7) | 53 (7) | 50 (9), 46 (8), 46 (11) |
| dc | 11 PASS / 0 | 11 / 0 | 11 / 0 | 11 / 0 |
| thermal (measured bridges) | PASS: P2f 3.76 of 4.6; Ls 0.0149 of 0.030 | PASS: 3.72; 0.0157 | PASS: 3.74; 0.0157 | PASS |
| rules gate: ep_vias, gnd_pad_via, fast_via_gnd, fast_se_via (+ via_size) | 17, 98, 43, 87 | 17, 100, 41, 97 | 18, 98, 43, 116 | 18/104/42/88 ... |
| gnss keepout / labels | 1 / 0 | 1 / 0 | 1 / 0 | 1 / 0 |
| POURS DROPPED | +3V3_RF In4.Cu 3 (RF-A-3) | same | same | same |

- **Nets worse than the plan:**
  - Common to all three seeds: +3V3 4→7, +3V3_RF 2→4, WDT_SET0 0→1.
  - s4: GND 16→24, DCLK_DECL 0→1, FT_RXD 0→1.
  - s5: GND 16→22, B5_SYNC 0→1.
  - s6: GND 16→22, MUX_SS 0→1.
- **Against E11:**
  - Nets in pieces on all three e12 seeds and on no E11 seed: DET_A, Net-(U501D--), SQ_N.
  - Nets the other way round: CLK_SM_N, F9PB_3V3, SM_VT, TP_CLK_R.
  - +3V3_RF has 4 links on every seed, against E11's 7.
  - E11's two dangling +3V3_RF vias are gone.

## Targets (pad pieces on the final boards)

| | s4 | s5 | s6 |
|---|---|---|---|
| +3V3_RF U1405.14 / U1404.14 / U303.14 | joined / joined / joined | joined ×3 | joined ×3 |
| Net-(U412-AIN3) | whole | whole | whole |
| *reported:* SM_VT | whole | whole | whole |
| DET_A | 3 pieces (R423.1, R440.1, U203.10) | same | same |
| CML_SNS_A | whole | whole | whole |
| ETH_RXD1 | 2 pieces | 2 pieces | whole |
| ETH_RXD2 | 2 pieces | whole | whole |
| PHY_RX_CTL | whole | whole | whole |
| Net-(R523-Pad1) | whole | whole | whole |
| THERM_N | whole | whole | whole |
| GND: R1430.2 / C732.2 / R121.2 / C132.1 | n / y / y / y | n / y / y / y | n / y / y / y |

+3V3_RF has 5 pad pieces on every seed:
- the main piece;
- U1405.5/.7;
- C1437.1;
- U712.6;
- U812.6.

The first three left over (U1405.5/.7 and C1437.1) are E14's blocker. U712.6 and U812.6 are the route's own two pieces.

## The pass rule (set before the campaign)

1. route_drc_gate is 0 on every seed: **met** (0 / 0 / 0).
2. Each target is joined on at least 2 of 3 seeds: **met**. U1405.14, U1404.14, U303.14 and Net-(U412-AIN3) are each joined on 3 of 3.
3. Medians at most 166 links and at most 107 nets: **met**. The median is **159 links** (161, 159, 154) and **105 nets** (106, 105, 103).

**The batch passes by the rule. The pick: s6.** The usual rule picks the fewest KiCad links in pieces: s6 has 154, s5 159, s4 161, and no seed has a route_drc_gate item. s6's board is 479c58cb, at e12/camp/build/campaign/e12/s6. I ran no rework on it.

## trace_u712 (E12TRACE) at U712.6 / U812.6

All three seeds give the same 25 lines.

- **U712.6 / C737.1:** 8 items added, none taken out.
  - 5 B tracks came from the fan-out (plan_and_route:4058).
  - 2 came from rail_pass → route_power (4073).
  - 1 came from autoroute's prune (prune:414, a re-join).
- **U812.6 / C837.1:** 13 items added and 4 taken out.
  - Added by: the fan-out (4058); rail_pass's fan-out (1440), with a via at (70.4, 61.3); route_power; fatten.
  - Taken out: 3 by autoroute's prune (prune:400) and 1 by fatten (replaced).
- **What survives:** in both boxes the router's copper ends at C737.1 / C837.1. It survives onto the final boards, which I checked on s6.
- **The pins themselves:** no traced item touches U712.6 (17.48, 63.34) or U812.6 (70.33, 63.34) on any seed.
- **How the plan joins them:** with a B dogleg laid pad to pad, on pad centres:
  - U712.6 → (17.48, 62.79) → (18.53, 62.79) → C737.1;
  - U812.6 → (70.33, 62.79) → (71.03, 62.79) → C837.1.

  These doglegs are absent from all three seeds, and the tracer never names them. So they are not laid through Router.track or Router.via in the routed builds, and Router._kill never takes them out.
- **Where the doglegs might come from:** the only other track writers in gen/ are tidy.py and tune.py. I did not trace further.
- **The log:** in both builds both pins are "walled in (4 steps) ... B own 14", at the stamps, the rail plan's LEFT list and the first pass.

## Changes against E11 that the pass rule does not cover

All three show on every seed. Each one traces to copper the batch's plan lays on E11's routed path. To test this I took E11 s4's routed path for each net and listed the plan copper of other nets within 0.16 mm of it.

1. **TX clock, lane 1 (Net-(U103-Q2) / Q2_N, U103 Q2 to U301 CLK):**
   - In2 length is 141.4 mm, against 84.1 mm in E11 (1029.6 ps against 628.2 ps).
   - The lane match goes from about 15 ps to 100-200 ps.
   - in2 doubles: 114 of s4's 135 rows are on Net-(U103-Q2).
   - The cause: two HEAT3_S4 vias, at (48.00, 94.40) and (46.75, 94.40), sit on E11's In2 path. They are already in pG (r121 alone) and in d1, ept and e13p. They are not in the control.
2. **Loop line, lane 1 (LOOP1_P/N, U812 B0 to U811 B0):**
   - 5 vias and skew −52 to −73 ps, against 1 via and 0.0 ps in E11.
   - The loopback 1 + RX1 sum fails with it.
   - The cause: four +3V3 tracks at (56.3-59.5, 59.0-64.5) on E11's path. They appear first in d1 (not in pG).
3. **Reference squarer (SQ_N):**
   - R181.2 stays unjoined, so the row FAILs with "UNJOINED R181.2". It was 2 pad pieces in every plan; E11's router joined it and ours does not.
   - The cause: on E11's path sit two +3V3_RF tracks at (44.8-46.2, 88.4), an SQ2_P track at (42.40, 85.20) and the REF_MON_P via at (44.90, 85.80). All are already in pG.

Against these, two rows that failed in E11 now pass on every seed: CLK_SM (+0.8 ps, CLK_SM_N joined) and injection lane 1.

Files: out/collect_s4.txt, collect_s5.txt and collect_s6.txt hold every seed's numbers. The scripts are measure_all.sh, collect.sh and trace_sum.py; the blocker checks are blockers.py (In2) and blockers_all.py (all layers), run as `AppRun python3.11 blockers.py OLD_ROUTED PLAN NET...`; box.py and netpath.py are the U712/U812 and path listings.
