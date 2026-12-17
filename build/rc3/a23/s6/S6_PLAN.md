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
| 6 | J701/J801 launches (the ruled GND vias at (5.4, 33.8)/(74.6, 33.8), 3.3 mm behind each pin) | launch_sma with the new gnd_vias option (patch launch_sma_gnd_vias.patch; flag-off geometry byte-identical on 4 cases) on s511's measured launch: F 1.9, In1-In3 and B 2.2, In4 3.95 mm voids, no line fence, and every GND via in the window (J701 25, J801 30: gnss_launch_s511.json, centres snapped to 0.05 mm). 5.85/6.09 M cells, DC-12 GHz. Two runs: the jacks are not quite mirrors | 3-4 a jack (stored case 3.7 M cells, 1269 s at 8 threads; these about 1.9x its work) | S11, 50 ohm both sides, <= -20 dB over 1.15-1.61 GHz (frz35's void: -23.8) | s511, queued (waits for the patch) |
| 7 | the uncoupled model (lane0/1, legs0/1; **TX clock lane 1's 7.33 mm at (40.2,68.7)**, outside every box; LOOP0's 10.7 mm; RX1's stub) | serdes_eye.py and clock_paths.py --planes, each stretch at its measured gap and layer; with pair_skew and refclk_zdiff (circuit, 1 thread) | 0.5 | TX eye >= RC2.1's 63 ps on both lanes; each 3.75 GHz clock's swing within 0.5 dB of the designed-gap path. Else option (b): placement 9f round U103 and the samplers, g9 fold at J1 | the final board |
| 8 | legs0/legs1, the legs' own spec (P27/P28) | p28_options --geom p28_geom_s511.json (P28 Y on s511: a 1.21, dummy 1.08, loop 47.44 / 20.30 mm), circuit. tap_branches has no pod leg geometry (GEOM['pod'] None since S2d), so P27 is a layout check: plan_in.py --box legs0,legs1 on U?01's Q/Qb nets (hard rows only, no router branch) and pair_skew's legs | 0.3 | P27: no open tree, no router branch, legs within 5.3 ps (pair_skew). P28 Y: loopback eye >= 150 mV p-p over 80 ps (basis below); RX_SEL in telemetry and every recording header (the 10.4 rule); state difference and mean shift reported, no bar (basis below) | the final board |

Not S6: "outside"'s 48 power_vias, 14 fast_return, 4 pair_planes and 9 uncoupled stretches are gate items (finish or
coordinator, item by item). Their 3.75 GHz and 117 MHz effects are in rows 2 and 7.

Totals: rows 1-2, 8 core-h (running, about 2 h wall, results about 21:00). Rows 5-8, 10-14 core-h, queued on s511 behind the lane boxes (s6q.sh: two 2-core slots, 4 cores in all; row 7 adds a designed-gap reference run, designed_gap.py, which wraps clock_paths.piece in its own process and edits nothing in sim/).
Rows 3-4, 12-26 core-h, wait for fr5l's finished board. All of it is 25-43 core-h, about 7-11 h wall at 4 cores.

Step 4, fr5l: fr5l changes x 30-55, y 100-130. That meets bankA's and bankB's south edges only. moved_rows.py
against s511 decides it. The lane windows (y 27-73.5) and the lines are untouched, so rows 1, 2 and 5 carry to fr5l
unless moved_rows says otherwise. Row 7 runs once, on the final board (it extracts whole nets).

## P28's numbers: their basis (the coordinator's call (c), 18:4x)

**The loopback eye, 150 mV p-p over 80 ps** (sim/p28_options.py RX_DVPP, RX_UI_FRAC; sim/serdes_eye.py's RX rows):
- The receiver is the Brain-1's GTP (Zynq-7000 XC7Z012S/XC7Z015), per Xilinx DS187 v1.21 (December 1, 2020; checked
  in the PDF this session, not in docs/datasheets):
  - Table 85: DVPPIN, the differential peak-to-peak input with external AC coupling, is 150 mV minimum (2000 maximum).
    That sets the height.
  - Table 93: JT_TJSE3.2 and JT_TJSE6.25, the total jitter tolerance with a stressed eye, are 0.70 UI minimum. Both
    rows bracketing 3.75 Gb/s read 0.70 (no row at 3.75). The eye must be open over 1 - 0.70 = 0.30 UI. At 3.75 Gb/s
    one UI is 266.7 ps, so 0.30 UI is 80.0 ps. That sets the width.
  - Recorded besides: Table 87, the -1 speed grade's maximum line rate is 3.75 Gb/s, so the lanes run at that grade's
    limit. Table 92: TJ3.75, the transmitter's total jitter, is 0.30 UI (serdes_eye's TX side).
- What the loopback is for: a functional and bit-error test of each lane, run before or after a calibration, never
  during one (PATH_MODEL 10.4). The eye bar is the receiver's own need for that test. It protects no calibration budget.

**The state difference: no budget supports 0.5 dB, so I propose no numeric bar.**
- The only budget the state difference can enter is the whole chain's lab-to-flight magnitude, 0.03 dB RSS (0.047
  summed). Source: docs/research/JACOBS_2026_REQUIREMENTS.md, section 4 table, row 3, from consigned_parts/README.md.
- A chirp calibrated in one RX_SEL state and flown in the other carries the whole state difference. PATH_MODEL 10.4
  puts option Z's 2.3 dB at about 70 times that budget.
- Option Y's designed state difference is 0.26-0.39 dB, and frz35 measured 0.36/0.43. Both are 9-14 times the
  0.03 dB. So no number Y can reach protects that budget, and a bar at 0.5 dB, or at frz35's 0.43, guards nothing.
- What protects the budget is the 10.4 rule, adopted with option Y: calibrate and fly in the same RX_SEL state, logged
  with each calibration. **The closed-board check is that rule's paper trail:** RX_SEL in TELEMETRY.md's frame and in
  RECORDING_FORMAT.md's header (a doc check, no simulation).
- p28_options --geom still runs on the closed board's Y geometry, and its state difference and mean shift are
  reported. A large change against frz35 (say over 0.2 dB) would point to a layout fault on the Y legs, and it comes
  to the coordinator as a finding, not as a bar.
- **That check, run 18:49:** RECORDING_FORMAT.md logs RX_SEL in every BLOCK record's flags (bit 3; line 100), which
  is better than a header field. **docs/TELEMETRY.md never mentions RX_SEL,** although PARITY P28 asks for it in
  telemetry. That is a doc gap for the docs step (TELEMETRY.md is shared with the ECP5: parity push).
