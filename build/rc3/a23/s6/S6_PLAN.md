# S6 EM plan for release (agent 23f, 2026-12-16 18:4x; the coordinator's S6 job, step 2)

Board: s511 finished, un-hugged (finish/f_a24s_r10s511/16_fields, pcb 5aaaccf83356). The EM windows are in the design
frame, so the hugged copy would put every window 5 mm off. List: a24s/rc11/release_dry/s6_list_hw.txt, plus TX clock
lane 1's 7.33 mm stretch at (40.2, 68.7).
Core-hours come from measured runs (build/em_runs/*.log, a24s/post/em_r10*.log). Every run: nice 19, cores_ok, 2 threads.

| # | box (s6_list items) | run (tool, mesh, frequencies) | core-h | pass bar (ruling) | board |
|---|---|---|---|---|---|
| 1 | lane0, GNSS lane 0 (G0_D via, +3V3_PLL/R521 vias, R701/R703 shunts; legs0's fast vias are its ports 3/4) | strip_iso gnss_r10, excite 11 1 2 (reciprocal: every aggressor's column), dxy 0.13 mm, 9.40 M cells, pulse 1.6 +-1.5 GHz, end -60 dB, 1.0-1.8 GHz in 2.5 MHz steps; then strip_r10 | 4 (s301: 6.9-7.3 ks wall) | strip_r10: Q/Qb, TX lane, U103 clock leg and balun into UBLOX J?03 >= 59 dB at L1 and >= 67 dB over the rest of 1160-1615 MHz; into ANT J?01 and the pod line FL?01 >= 59 dB at L1 (FRONTEND 3.3); item 11 echo >= 89 dB at L1 (3 paths summed); P30 sampler D -> FL?01.1 >= 95 dB, 85 dB floor | s511, **RUNNING since 18:41** |
| 2 | lane1, GNSS lane 1 (G1_D, +5V/ISNS_RF vias, R801/R803; legs1's LOOP1_P via; g9.2's R901 join) | strip_iso gnss1_r10, same recipe (f5's r10f5b), 9.40 M cells, ports 17-20 = P2C_CLK/REFCLK | 4 (f5b: 6.4 ks at 4 threads) | as 1, plus P2C_CLK/REFCLK harmonics n 10-13 against 67/59. **Risk: f5's TX lane -> FL801 was 39.8 dB (FAIL)** | s511, **RUNNING since 18:43** |
| 3 | bankA (REF_OUT2P via, FL2304.3 land, L2101/L2102 shunts, 5 power vias, LOOP0's 10.7 mm at (14.5,72.5)) | bank_leak --ch A --excite 1 2 3 4 9, dxy 0.12, 7.61 M cells (checked on s511: 10 ports, 115 terms), pulse DC-12 GHz, end -50 dB; then bank_analyse --overlay, bank_path --ch A --mc 300 | 6-13 (RC1/RC2: 0.6-4.6 ks per excitation at 5 threads) | S2-3: each row's leak <= -55 dB over 3.7-12 GHz, -65 dB B-1 at 2.5-3.7, -40 dB at C-7/D-7's GNSS stops; S2-1 >= 40 dB on the worst of 300 boards | **fr5l's** (it touches x 30-33, y 100-109.5) |
| 4 | bankB (8 fast vias at U104/INJ1/P2C_CLK/REFCLK2, FL3101.3, L3101/L3102, 9 power vias; g9's PLL_SYSREFREQ and HEAT1_I beside REFCLK2_P/P2C_CLK_P) | bank_leak --ch B, as 3 (7.74 M cells) | 6-13 | as 3 | **fr5l's** (x 47-55, y 100-109.5) |
| 5 | lineA, lineB (HEAT4_I and R530 vias, D?01 ESD, R?10/R?12 attenuator shunts) | section_12g --board pod --board-file BOARD (2.5D over In1, 336x218x17 = 1.25 M cells, to 12 GHz, excite 1 2; checked on s511), then tx_path_12g --mc 300 and output_match --mc 300 with its columns | 2-3 a line | S2-1 >= 40 dB worst board (S2-2 >= 30 dB goal, D-7 known); output S22 <= -20 dB nominal, -17 dB worst board | s511 (fr5l clear: x 9-19 / 61-71) |
| 6 | J701/J801 launches (the ruled GND vias at (5.4, 33.8)/(74.6, 33.8), 3.3 mm south of each pin) | launch_sma gnss_pod_void_f plus that via. **Needs a small additive option in sim/em_lib/launch_sma.py** (shared: parity push). One run, the jacks are mirrors; 3.7 M cells, 0.6-12 GHz | 2 | S11 <= -20 dB over 1.15-1.61 GHz (frz35's void: -23.8) | geometry only |
| 7 | the uncoupled model (lane0/1, legs0/1; **TX clock lane 1's 7.33 mm at (40.2,68.7)**, outside every box; LOOP0's 10.7 mm; RX1's stub) | serdes_eye.py and clock_paths.py --planes, each stretch at its measured gap and layer; with pair_skew and refclk_zdiff (circuit, 1 thread) | 0.5 | TX eye >= RC2.1's 63 ps on both lanes; each 3.75 GHz clock's swing within 0.5 dB of the designed-gap path. Else option (b): placement 9f round U103 and the samplers, g9 fold at J1 | the final board |
| 8 | legs0/legs1, the legs' own spec (P27/P28) | tap_branches --board (P27) and p28_options --geom (P28 Y), circuit | 0.3 | P27: no open tree, no router branch, legs within 5.3 ps. P28 Y: no ruled number; **I propose** state shape difference <= 0.5 dB (frz35 0.36/0.43) and loopback eye >= 150 mV over 80 ps | the final board |

Not S6: "outside"'s 48 power_vias, 14 fast_return, 4 pair_planes and 9 uncoupled stretches are gate items (finish or
coordinator, item by item). Their 3.75 GHz and 117 MHz effects are in rows 2 and 7.

Totals: rows 1-2, 8 core-h (running, about 2 h wall, results about 21:00). Rows 5-8, 5-9 core-h, can run now on s511.
Rows 3-4, 12-26 core-h, wait for fr5l's finished board. All of it is 25-43 core-h, about 7-11 h wall at 4 cores.

Step 4, fr5l: fr5l changes x 30-55, y 100-130. That meets bankA's and bankB's south edges only. moved_rows.py
against s511 decides it. The lane windows (y 27-73.5) and the lines are untouched, so rows 1, 2 and 5 carry to fr5l
unless moved_rows says otherwise. Row 7 runs once, on the final board (it extracts whole nets).
