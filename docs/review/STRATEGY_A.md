# Strategy review A: the concept, the electrical architecture, the parts and the simulations

2026-12-01. An independent, read-only reassessment of DroneChirp-TXR (the pod, RC2.1) and DroneChirp-ECP5 (8 layers,
mid-routing), answering the owner's Prompt 59. The physical PCB strategy (floorplan, stack-up, routing) is another
reviewer's. Nothing here is measured, and no repo file was changed except this one.

**What I did.** I read the documents the brief names, `gen/parts.py`, the `gen/sch_*.py` blocks, the data sheets' text
in `datasheets/txt/`, and the results in `build/`. I parsed RC2.1's copper and the thermal and DC results with my own
scripts (`nets.py`, `dist.py`, in
`/tmp/claude-1000/-home-jason-mnt-local4TB-2TBext4-frank-stuff-mudd-Quantum-FPGA-Brain-1-Jason/e3c52126-802b-4a09-82aa-866607a7aded/scratchpad/strategyA/`).
I ran no EM solve and no board build. "Computed" below means I derived the number; "read" means I took it from a
project file and checked its source line.

## Summary

1. **The architecture is the right one, and I found no blocker in it.** A one-bit pattern retimed in a heated flip-flop,
   a per-line lab calibration, and GNSS sampled on the launch edges fit the job. No alternative in this cost class beats
   it, so no architectural change is worth making now.
2. **Finding A1: two flip-flops share one delay knob, and nothing matches the lanes.** On RC2.1 lane B's data arrives
   33 ps later against its clock than lane A's (computed from the copper). That leaves about 30 ps of the 63 ps window
   common to both, before the GTP's own lane skew. The ECP5 has the same scheme with half the eye and 10 ps steps.
3. **Finding A2: nothing observes the retiming eye in flight.** The loopback is switched off in flight, and the
   transceiver's transmit phase against die temperature is unbudgeted. The project's own GATEWARE.md lists it as open.
4. **Finding A3: the thermal acceptance gates picoseconds and not decibels.** The level setters move 2-3 C lab to
   flight (flip-flop B -2.3 C nominal), so the README's 0.03-0.05 dB, quoted at +-0.92 C, is stale.
5. **Weakest links.** Level: the NB7V52M's swing (unpublished tempco, 0.031 dB per % of its supply) and that supply.
   Cleanliness: the flip-flop's duty-cycle drift, and rows C and D above 1750 MHz at 3.75 Gb/s. Time: the terms off
   the board, then the SAWs' assumed tempco.
6. **The design's own numbers say 10^-3 comes from in-field ties and differencing,** not from the board (0.03 dB is
   7-23 times short). So observables are worth more than tighter open-loop drift, and the level monitor resolves only
   0.022 dB a code.
7. **The simulations: the as-laid circuit and EM campaign is informative** (it found P27-P30). Three results are not
   decision-grade as absolute numbers: P30's 100+ dB with ideal cans, the lab-to-flight headline, and the 4.6 ps gate.
8. **There is no SPICE-level simulation in either repo.** One is worth adding (the heater loop, large signal). The
   missing checks that matter more are a transient thermal run and two cheap EM excitations.
9. **Parts are well chosen.** The risks are supply, not performance: the LTC6957-1 is end-of-life with 54 left, and
   the board has no bypass for it.
10. **The cheapest risk retirement needs no new board:** measure the GTP's lane skew and its drift with die
    temperature on the two bench Brain-1s before ordering.

## Findings

Severity and confidence are DESIGN_REVIEW_PROMPT.md's. Line numbers are the pod repo's unless the path says otherwise.

| id | board | severity | confidence | finding | evidence | fix |
|---|---|---|---|---|---|---|
| A1 | both | major | likely | **One delay knob, unmatched lanes.** The two lanes' data-minus-clock delays differ by 33 ps as laid, and no gate checks it. The common eye window is then about 30 ps (6 SYSREF steps) before the GTP's lane-to-lane skew, which DS187 bounds at 500 ps | Computed from `hardware/DroneChirp-TXR.kicad_pcb`: TX0 18.0 mm F + 1.7 B + 49.2 In3, TX1 21.2 F + 32.8 B + 23.6 In3; clock legs Q0 35 mm, Q2 33 mm. At 5.9 ps/mm outer and 7.0 inner: data 474 / 494 ps, clock 257 / 245 ps, so 217 against 250 ps. TX1 also has 4 vias to TX0's 2 (not counted). Window: `mfg/release_blockers.md` ("63 ps of width margin"). One knob: `gateware/README.md:535-542`. ECP5: its `gateware/README.md:352`, `PLAN.md:64` (10 ps steps), THERMAL.md 8.2 (+-21 ps) | Pod: measure the GTP skew on the bench first (change 1). Then either patch in the GTP's per-lane phase interpolator or match the lanes at RC3. ECP5: add a lane-match gate to `gen/tune.py` now, while it routes (data-minus-clock equal within 5 ps) |
| A2 | both | major | likely | **No in-flight view of the retiming eye.** In flight S_RX_SEL puts the samplers on the receivers and a dummy on the loopback tap, so the loopback error count is gone. The GTP's transmit phase against die temperature has no number in any budget | `docs/gnss_timing/GATEWARE.md:1056-1060` ("Open: does the transmit flip-flops' eye stay centred through a flight"); `gen/sch_gnss.py:167,183`; THERMAL.md 8.2, P3: "the rest for ... the FPGA's SerDes outside the zone". P3 also takes +-43 ps where `serdes_eye` gives 63 ps total (+-31.5 ps) | Gateware only: dither SYSREF_DELAY (the ECP5's delay word) by a few steps on command and use the injection fold's bit-exact check as the error detector; log the two edges. It moves the transceiver's bits, not the output's timing (FRONTEND.md 1.2) |
| A3 | both | major | verified | **Level is not in the thermal acceptance.** The gate is P2f alone, so the search may let level-setting parts swing. On RC2.1: flip-flop A -0.69 C nominal / -1.31 C worst variant, flip-flop B -2.31 / -3.13 C, the passive path's parts up to -1.54 / -2.91 C | Computed from `build/podfix/rc21/thermal/p2f.json` (each part's flight minus lab). With the project's own coefficients (`sim/consigned_parts/README.md`: swing bound 0.0255 dB per 0.65 C, sibling 0.0013 dB/C; PATH_MODEL "Temperature": 0.007-0.014 dB/C): channel B's flip-flop 0.003-0.004 dB (sibling) to 0.09-0.12 dB (bound), the passive path 0.011-0.041 dB. `README.md:313` still quotes +-0.92 C. THERMAL.md 9 says the search "let parts no path weighs swing more" | Add a level path to `sim/thermal_timing.py` (dB/C times each part's change, per channel) and report it beside P2f. Re-rank the ECP5's heater layout with it before its placement freezes. Correct the README row. Measure the swing's tempco on board 1 before treating the pod's number as a problem |
| A4 | both | minor | verified | **The level monitor's readout is 5 times coarser than the 10^-3 line.** The ADL5904's output goes to the pMCU's 12-bit ADC, referenced to the raw +3V3 through VREFINT | `gen/sch_control.py:373,487`; `firmware/src/telemetry.c:1-17`. Computed: 3300 mV / 4096 / 36.5 mV/dB = 0.022 dB a code, against 0.0043 dB. VREFINT: 30-50 ppm/C, 300-1000 ppm per 1000 h, 250-1200 ppm/V (`datasheets/txt/stm32g071cb.txt:3335-3338`); 1000 ppm of a 1.2 V reading is 0.033 dB. The detector itself is +-0.2 dB over 125 C (`adl5904.txt:103`), about 0.006 dB over the zone's +-2 C | A 16-bit I2C converter with its own reference, in the zone on the sensors' bus, for DET_A, DET_B and a Kelvin tap of +2V5_CML at each flip-flop. ECP5 now; pod at RC3. Until then treat the monitor as a health check, not a calibration transfer |
| A5 | both | minor | verified | **Two level terms are in no budget.** (a) +2V5_CML's copper drop has copper's own tempco. (b) The P28 tap switch's on-resistance sits in the level-setting node and runs from the raw +3V3 | (a) `build/pi/dc_pod_fix21.json`: 92.1 mV to U201, 78.5 mV to U301. Computed: 0.31 and 0.26 mV/C, and with the swing's 0.031 dB per % of VCC (`nb7v52m.txt` Table 4: VOL typ VCC-500 mV at 2.5 V, VCC-450 at 1.8 V) 0.0004 dB per C of copper. U406 sits outside the zone, where the board moves 13-50 C (THERMAL.md 7.1), so about 0.003-0.01 dB lab to flight. (b) `hd3ss3212.txt:336`: 5 ohm typ, 8 max. Computed for 50 // 25 // (20 + Ron + 49.9): 0.021 dB per ohm. `gen/sch_gnss.py:183` gives it +3V3. Neither is in `sim/consigned_parts/lab_to_flight.py` | Remote sense on +2V5_CML (already an RC3 candidate: this is a second reason for it). Feed U712/U812 from +3V3_RF. Add both terms to `lab_to_flight.py` |
| A6 | both | minor | suspected | **P30 closes the loop at the sampler's input, not its output, and its cans are ideal.** The limiter's output is about 8 dB hotter in band and runs 45 mm to the connector. No EM port sits on it. The seamed-can run was made only on RC1's copper, where a board path dominated | `sim/em_region/strip_iso.py:65,90`: ports are the jack, the first SAW, the transmit flip-flop, the TX lane, the clock, the sampler's D and the balun. Computed (`dist.py`): RX0 has 34.9 mm on In3 and passes 5.5 mm from G0_N1. The chain's net gain is 62.5 dB (`FRONTEND.md:300-305`), not the 73 dB P30 uses. Seams: `sim/PATH_MODEL.md:2092,2126`; RC2's 106.1 dB is with ideal cans (`:2784`); the project's own estimate of a clipped can is 20-40 dB (`:1982-1988`) | Two runs on each board's final copper: excitation at the sampler's Q and Q-bar (need about 62.5 + 8 + 15 = 85 dB), and the seamed-can variant c. About 1-3 h of solver time |
| A7 | both | minor | likely | **No simulation of change during a flight.** Every thermal case is a steady state. A flight is 17-20 min, and the zone's field needs minutes to resettle after take-off | THERMAL.md 1-10 (lab, prop wash, hot day). My estimate: C about 55 J/K over 0.135 W/K gives 400 s open loop; the in-plane diffusion time over 40 mm is about 160 s. `docs/research/JACOBS_2026_REQUIREMENTS.md` 2.4: only what changes within a map enters the beam | Add heat capacity to the plate model and step h from ground idle to prop wash. Give the settle time and each path's trajectory. On board 1, step the fan and log the detector, the fold and the eight thermometers |
| A8 | pod | minor | verified | **The bring-up plan does not hold the measurements the budgets rest on.** BRINGUP.md is 49 lines with two items. The rest are spread over five documents, and the bench phases that need no new board were not run before layout | `docs/BRINGUP.md`; FRONTEND.md 6 (phase 0 "bench, now ... existing"), THERMAL.md 6, `sim/consigned_parts/README.md` ("What no part fixes"), JACOBS 5, `gateware/README.md` 8 ("Not verified at all") | One ordered list in BRINGUP.md, each step with its pass number: lane skew and eye drift, the swing and delay against temperature and VCC, duty-cycle drift per line, the cover's h, the fan step, the sampler's sensitivity, the chain's stability |
| A9 | pod | note | verified | **The rescue FRONTEND.md names for an oscillating chain is not on the board:** there is no 0 ohm bypass of LNA4 | `docs/gnss_timing/FRONTEND.md:418,812`; `gen/sch_gnss.py` has no such part | Change the document: the rescue is the pad's value (R?01-R?03, to 17-20 dB) and S_GNSS_EN |
| A10 | both | note | verified | **The LTC6957-1 is end-of-life and has no bypass.** JLCPCB's 54 are the last, and the GPSDO in use puts out a square wave that the PLL's input takes directly | `gen/parts.py:155-157`; `datasheets/txt/adi_PDN_23_0089.txt:10` (last buy 2024-08-17); `gen/sch_signal.py` ref_input has no link round U101 | Buy the stock both boards need now. At the next schematic change add two unfitted 0402 links from REF_PAD to OSCinP |
| A11 | pod | note | verified | **A tripped F401 takes the PLL and RF rails down with the heaters.** At the 7.5 W cap it carries 92 % of its hold current at 25 C and 106 % at 40 C; firmware holds it under | THERMAL.md 7.1 (1.84 A against 2.00 / 1.74 A); `gen/sch_control.py` (U404 and U405 from +5V after F401); the -260 part is listed there as "not adopted" with no reason | Fit the ASMD1206-260 (same footprint), or at RC3 feed the two LDOs ahead of the fuse |
| A12 | both | note | verified | **The "85 C parts" limit is an ambient rating.** It was the reason to reject a 68-70 C set point, which would keep every loop regulating on the hot day | `datasheets/txt/lmx2572.txt:368-380`: TA 85 C, TJ 125 C, psi-JB 7.9 C/W. Computed: 0.63 W gives a junction near 90 C at 84.7 C on the board (the ECP5's hottest part, its PLL). THERMAL.md 3 ("Rejected") | Treat the set point as a per-campaign number in firmware (65 C cold, 68-70 C hot) and calibrate at the one flown. The pod's 7.5 W cap still binds in prop wash |
| A13 | both | note | verified | **Three inputs are bounds or assumptions used as coefficients.** The NB7V52M's 1.2 ps/C and 0.0255 dB are process limits divided by a temperature span. The SAWs' 1.4 ps/C is assumed. So the 4.6 ps gate ranks layouts; it does not predict | `build/podfix/rc21/thermal/p2f.json` "tempco" (kinds: bound, proxy, assumed); THERMAL.md 8.2 derives 4.6 ps as 1.6 ps plus 3 ps of slack | Keep the gate for ranking. Say in THERMAL.md that a pass at 3.42 against 4.6 is not a margin of 1.2 ps. Replace the inputs with board 1's measurements |

## 1. Architecture

**Is it the right way to reach 10^-3 to 10^-4?** Yes for what a board can do, and the project's own analysis is honest
about the rest.
- **Retiming is the key decision and it is correct.** It takes the level and the edge timing off the FPGA's die and
  rails and puts them on one CML part with a regulated supply in a regulated zone. It is also what makes the GNSS
  tie exact: the sampler and the launch share an edge.
- **The one-bit waveform costs nothing that matters here.** Its uneven lines cost 2-8 dB of SNR out of about 75 dB.
  Its quantization noise is a deterministic comb that the calibration divides out.
- **What the board cannot deliver alone is the 10^-3 itself.** JACOBS rows 12 and 15 put a single flight's level 7-23
  times short and a single sample's phase 100-200 times short. Those close with a hover reference and
  element-to-element differencing. I agree with that reading. It means the board should be judged by how well it can
  be *observed* in flight, and by how little it changes *within* a map.

**Weakest links.**
- **Level:** the flip-flop's swing against temperature and VCC (A3, A5). Next the PE43711 (0.004 dB/C), which sits
  after the detector, so the monitor cannot see it.
- **Spectral cleanliness:** duty-cycle drift, the one term white in delay (JACOBS row 4; 0.23-0.94 ps allowed). Then
  the top of rows C and D on the pod, where images at 1875-2000 MHz sit at the band's own level (LINE_RATE.md).
- **Emission time:** troposphere 8 ps, multipath 3 ps, the GNSS antenna and cables 5 + 3.4 ps, all assumed and all
  off the board. On the board, the SAWs. The RTK error (33-67 ps) is above all of them.

**Alternatives in the same cost class.**
- **No retimer:** fails both needs. Not a candidate.
- **A ground reference antenna in place of the on-drone GNSS receivers.** It was this project's first recommendation
  (TRANSMITTER_DESIGN_VS_RFSOC.md, scheme A) and is Jacobs's proposal. It would remove the least proven third of the
  board. But it moves the problem to the reference antenna's own pattern, and the hover tie needs that antenna
  anyway. They are complements. Keep the GNSS lanes, and make sure they can fail without stopping the transmitter
  (they can: S_GNSS_EN, DNP-able injection).
- **A GNSS front-end chip (MAX2771 class) in place of four SAWs, four LNAs and a 10 GHz sampler.** Simpler RF, but
  its own LO loop sits between the samples and the launch edge, unobservable. The discrete sampler is the better
  timing choice.
- **Verdict: none is worth a change now.**

## 2. Implementation

| block | verdict | note |
|---|---|---|
| clock chain | sound | Integer-N at 10 MHz, C0G loop filter, 100 kHz, 60 deg. Its drifts are common to the chirp and the samples. The ADCLK944 on +2V5_CML makes rule (b)'s window (2.375-2.625 V) 250 mV wide; that is the root of both thin corners (24 and 11 mV) |
| retiming | **under-engineered** | One knob for two lanes, no lane match, no in-flight eye view (A1, A2) |
| flip-flop output | possibly over-engineered | Three-stage feed chokes on each leg (10 parts a channel) caused P27. The part has 50 ohm to VCC inside, and without the chokes VOL is about VCC-510 mV, inside Table 4's range (computed). Try one channel with the chokes removed on board 1 before RC3 keeps them |
| filter rows | sound | Vendor S-parameters, refit as laid, Monte Carlo. The stub section adds 25-50 dB to a 40 dB spec; it is copper, so it stays |
| level monitor, attenuator | **under-engineered readout** | A4. The detector is ahead of the attenuator, so hold one attenuator state through a map (JACOBS H6) |
| GNSS front end | sound design, unproven | The NB7V52M as a comparator at 72 mV sigma, and the 62.5 dB chain in clipped cans, have never run. A6 |
| heated zone, timing gates | **over-engineered in time, under-engineered in level** | P2f is policed to 0.1 ps, ten times under the RTK error. Level is not policed (A3). No transient (A7) |
| heater loops | sound | Linear, no edges. The pass device's share of the heat changes with power; the model carries it. The pod's base drive is thin (2.3 V needed of 2.7-2.9 V); the ECP5's MOSFET is the better part |
| power tree | sound, two caveats | A5, A11. U406 has 0.38 V of headroom at the corner against 0.24 V of dropout (computed: 2.991 - 2.614 V). `build/power_paths.json` is dated 2026-11-25, before the 2.580 V set point, and shows 0.394 V. Rerun it |

## 3. Parts

| part | verdict |
|---|---|
| NB7V52M | The right part and the only one in stock at a sane price. Its three unpublished coefficients carry the budget: measure them first |
| LMX2572 | Right. An ADF4377 (0.03 ps/C) would buy nothing, because the PLL is common-mode to the GNSS tie |
| LTC6957-1 | Right electrically (0.15 ps/C against the -2's 1.8). End-of-life: A10 |
| ADCLK944 | Right (75 fs/C published). It runs at 5.0 GHz of its 6.2 GHz on the ECP5 |
| PE42540, PE43711, ADL5904 | Right. All three publish their drift. The ADL5904 is the only RMS detector specified at 10 MHz |
| ETC1-1-13 | Acceptable. No tempco published by any balun maker; a ferrite part at 10 MHz. Measure it |
| HD3SS3212 | Right for the mux. As the P28 tap switch it adds an unbudgeted term (A5) |
| SAFFB1G56AC0F0A, BGA524N6 | Right, cheap and stocked. The SAW's tempco is assumed |
| TPS7A9401 with thin-film set resistors | Right. R418's LCSC number is still open |
| MC100EP196B (ECP5) | The weakest part choice on either board: 4.6 ps/C, 0.5 W in the zone and its own LDO, to reach 5.0 rather than 4.6 Gb/s (ECP5 `PLAN.md:268-272`). The rate is firmware, so keep the part, but bring the board up at 3.75 Gb/s first, where the eye is twice as wide |
| ASMD1206-200 (pod) | Undersized by its own derating table: A11 |

## 4. Simulations

**Informative and trustworthy.**
- **The as-laid circuit models** (scikit-rf, vendor S-parameters, Monte Carlo over parts and board). They found the
  detuned rows, P27, P28 and the output match, each a real defect.
- **The openEMS region solves, as comparisons.** P29's 48 dB and P30's 74 dB were real paths, and the before/after
  differences are sound. The mesh-snapping bug was found and fixed by the campaign itself.
- **The DC solver** (checked against closed forms to 4 %) and **the cavity modes** (they produced the return-via rule).
- **The heater junction model**, which found a real 165 C.

**Not decision-grade as absolute numbers.**
- **P30 at 105-115 dB:** ideal cans, loop closed at D (A6).
- **"0.03 dB and 1.4 deg lab to flight":** a sum of data-sheet process limits and a sibling's figure, at a zone swing
  the layouts no longer hold (A3, A13).
- **P2f against 4.6 ps:** A13.
- **The 12 ps timing budget:** its four largest terms are assumptions about things off the board.
- **`sim/pi/jitter.py`'s bound case:** rests on an unpublished 164 ps/V.

**Missing, in order of value.**
1. Change within a flight (A7).
2. Level in the thermal acceptance (A3).
3. The two EM runs of A6.
4. A lane-match gate (A1).
5. Vibration: none is simulated or planned. The board's exposure is small (C0G loop filter, no crystal on board), so
   a tap test on board 1 with the fold running is enough.

**SPICE.** Neither repo has a transistor-level or time-domain circuit simulation, and ngspice is not installed. The
"circuit level" work is linear, in the frequency domain.
- **Worth doing: the heater loop, large signal.** TI's TLV9064 model and a BCP56 (or BSP295) model, with the base
  lead's inductance, the 47 ohm at the base, the set point's two RC poles, a 5 V rail sagging to 4.5 V (the pass
  device saturates at full scale below about 4.8 V), and the THERM_N cut. The present check is a linear phase margin
  (`tools/podfix/heater_loop.py`). An oscillating 0.4 A loop inside the zone would be a spur source.
- **Not worth doing:** the LDO loops (TI's models are encrypted; the data sheet's ESR range is the right check), and
  the CML and LVPECL interfaces (no device models exist; the MMCX clock test point and DET_CLK measure them).

## 5. The two boards

- **ECP5, take now while it routes:** the lane-match gate (A1), the level path in its heater search (A3), remote sense
  on +2V5_CML and the tap switches on a regulated rail (A5), the 16-bit converter (A4), the two LTC6957 links (A10).
- **ECP5, from the pod:** the pod's EM rules are already shared. Its bring-up should start at the pod's 3.75 Gb/s.
- **Pod, from the ECP5, at RC3 only:** the MOSFET pass device (no base current, no hFE corner). The post-filter
  monitor sampler is the ECP5's real advantage, since it measures the chain after the flip-flop in flight. The pod
  cannot have it without a second fan-out stage, so I would not add it.
- **Both:** the in-flight eye tracking (A2) is gateware and serves both.

## 6. The ten changes, by benefit per cost and risk

| # | change | touches | if skipped |
|---|---|---|---|
| 1 | **Bench, before any order:** on the two Brain-1s at 3.75 Gb/s raw, measure TX0-TX1 skew over resets and power cycles, and the TX phase against die temperature. Run FRONTEND phase 0 (one-bit GNSS through a GTP receiver) | nothing | A1 and A2 are found on board 1, after the money is spent |
| 2 | **In-flight eye tracking** from the fold, with the delay dithered on command (A2) | gateware, firmware | retiming errors in flight go unseen |
| 3 | **Match the lanes** (A1). ECP5: a `tune.py` gate now. Pod: RC3, or a per-lane phase trim in gateware if change 1 allows | ECP5 layout, free now; pod RC3 | the common window stays near 30 ps on the pod, less on the ECP5 |
| 4 | **A level path in the thermal acceptance,** and the README row corrected (A3) | sim, docs; the ECP5's heater sites may move | level drift stays unranked on both boards |
| 5 | **One bring-up and characterisation list** in BRINGUP.md (A8), led by the NB7V52M's swing and delay against temperature and VCC | docs | the three largest bounds stay bounds |
| 6 | **A transient thermal run** and a fan-step test (A7); the set point per campaign (A12) | sim, firmware constant | nobody knows how long after take-off the calibration holds |
| 7 | **A 16-bit converter in the zone** for the detectors and a Kelvin tap of the flip-flops' supply (A4) | schematic, one part, re-route of a few slow nets; ECP5 now, pod RC3 | no in-flight level observable below about 0.02 dB |
| 8 | **+2V5_CML remote sense, and the tap switches on +3V3_RF** (A5) | schematic and local routing; ECP5 now, pod RC3 | 0.003-0.01 dB of unbudgeted level drift |
| 9 | **Two EM runs on final copper** (A6) | solver time | P30 is passed only for ideal cans and only from D |
| 10 | **Supply hedges:** buy the LTC6957-1s, add its two links (A10), fit the -260 fuse (A11), close R418 | BOM; two 0402 footprints | a second build may be impossible; a fuse trip stops the transmitter |

None needs a full re-route of the pod. Changes 3, 7 and 8 fit the ECP5's present routing campaign.

## 7. docs/DESIGN_REVIEW_PROMPT.md: wrong, stale or missing

**Stale.**
- **The ECP5 is on 8 layers** (its commit 1ffbcd0, PARITY.md P31). The prompt says 6 layers in the header, the common
  brief, the known items ("55 nets in pieces on 6 layers", Freerouting) and stage 4 ("JLC's 6-layer impedance stack",
  `build/la7/planb/table.md`). `docs/STACK_8LAYER_PLAN.md` exists; the prompt says "once written".
- **The pod is at RC2.1,** not RC2. Q501's accepted 137 C corner is not in the known items.
- **Quoted results are frz35's, not RC2's:** P30 lane 0 104.8 dB (RC2 106.1), row B's S2-3 margin 7.5 dB (RC2 5.6),
  S22 -18.6 dB (README -18.4).

**Wrong or unclear.**
- **"In each repository unless noted"** does not hold. Pod only: `docs/PRIOR_WORK.md`, `docs/study/`,
  `docs/decision/`, `gen/stitch.py`, `gen/decap_plan.py`, `mfg/release/`. ECP5 only: `docs/POWER_BUDGET.md`.
- **Stage 2c's "gain budget (73 dB)"** is the gross figure. The net gain to the sampler is 62.5 dB with the pad.
- **Stage 3's "7.1 %, 2 of 4 seeds"** disagrees with BOARD_COMPARISON.md's "8/8 seeds".

**Missing.**
- **Open items recorded elsewhere:** the eye's drift in flight (GATEWARE.md 1056), one knob for two lanes and the
  five MMCM phases (`gateware/README.md` 9.1-9.2), the unbound DIFF class, and that no bench phase has been run.
- **A probe for level in the thermal acceptance** (stage 6 asks only about timing).
- **A probe for the sampler's output as a P30 aggressor,** and for the cans' seams on final copper (stage 5a).
- **A stage for the measurement itself:** the lab calibration procedure, the hover tie, the ground receiver and the
  GNSS post-processing. JACOBS says the gaps are there, and the 12 ps rests on them.
- **The owner's SPICE question:** no stage asks whether time-domain circuit simulation exists or is needed.
- **Stage 2d** should name the heater loop's large-signal behaviour, and stage 1 the difference between drift lab to
  flight and drift within a map.

## What I checked and found sound

- **The band plan against the targets,** and the comb landing on CHIME's and CHORD's channel centres at both rates
  (3.75e9 / 19200 and 5e9 / 25600 are both 195.3125 kHz).
- **"Stability, not flatness"** as the design rule, and the per-line calibration with the flight pattern.
- **Sampler A over sampler B,** L1-only lanes, and the injection fold with its constant term. The fold's RC and its
  20 mm line drift under 0.1 ps over the zone's swing (computed).
- **The one-bit loss,** 0.56 dB at 40 times oversampling, by two methods in FRONTEND.md 2.5.
- **The PLL:** integer-N, 175 fs (corrected on 2026-12-24: 156 fs from the flight's 125 MHz, 370 fs from 10 MHz), its 10 MHz spurs landing on comb lines as a fixed, calibrated term.
- **The NB7V52M's connections** against its data sheet: VT bias 1.88 V inside VCMR, R-bar's divider, VTR-bar open.
- **The filter rows' method,** and the switch from the $170 ceramic notches to SAW extractors and LTCC parts.
- **The self-interference analysis** of the drone's own F9Ps, and the L2-group pattern notch that answers it.
- **The cover's conduction model.** With 9 mm of roof foam the 2.8 mm air gap is far below the onset of convection.
- **RX0's routing** against the GNSS input on RC2.1: 30 mm from the jack, 5.5 mm from the first SAW's net, on In3.

## What I could not check

- **Any EM result by re-running it:** none run, by the brief's time limit. A6 is therefore "suspected".
- **The ECP5's lane match:** its copper is mid-route.
- **The GTP's real lane skew and phase tempco:** only the bench can give them.
- **Data sheets outside the repo:** the MC100EP196B's and DS187's figures are as the project's documents quote them.
