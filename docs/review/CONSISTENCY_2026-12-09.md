# The consistency audit of 2026-12-09: the pod

The DroneChirp consistency audit agent, for the coordinator, from the owner's request of 2026-12-09 ("Make sure
everything is up to date and all information is consistent with the latest schematic and PCB and simulations"). It
checks every document, figure and simulation result in this repository against RC3: the board to order, with its frozen
netlist build/rc3/frozen_hw_rc3_9m (916 parts, 17 DNP, 631 nets), an outline of 80 x 161.5 mm, and the decisions in
[DECISIONS.md](DECISIONS.md). DroneChirp-ECP5's report is [CONSISTENCY_2026-12-09_ECP5.md](CONSISTENCY_2026-12-09_ECP5.md), here too: docs/review/
is the home of the reviews for both boards (tools/parity_manifest.json).

**Classes:**
- **(b) stale:** an input changed (parts, values, rails, the 125 MHz reference, the squarer, the heaters, the set point,
  the length, the cover). The simulation was rerun and the text updated.
- **(c) PCB level:** measured on RC2.1's copper. The number is kept, labelled as RC2.1's, until RC3's closed board is
  rerun.
- **(d) wrong:** it contradicted the netlist or a decision, and was fixed.

## 1. What changed

| Item | Where | Was | Now | Source | Class |
|---|---|---|---|---|---|
| Power budget | sim/budget.py, build/budget.json | RC2.1's loads: the LTC6957-1 at 41 mA, two ADL5904s, the TLV9064 and the BCP56 base current on +3V3, all heaters on 5 V. 5 V 1.84 A, 3.3 V 0.72 A, 11.6 W | RC3's loads in "power": 5 V 1.81 A (0.31 A without heaters), 3.3 V 1.45 A with group 1's 0.75 A, 13.9 W, heaters 9.98 W, zone parts 2.62 W; the ADL5904s at their operating inputs (adl5904 Rev. B p.7 and p.16 Figure 40: 21.0 mA for the four, DECISIONS "The audit's phase 2"). RC2.1's block is kept as "power_rc21", unchanged | `sim/budget.py`, 2026-12-09 | b |
| The clock plan in the budget | build/budget.json "clocks" | reference list 10-100 MHz | 125 MHz added as the flight reference (fPD 62.5 MHz, PLL_N 30) | DECISIONS, 2026-12-01 | b |
| PLL loop, each plan | sim/pll_loop.py, build/pll_loop.json | only two idealised cases (10 MHz at N 375; 100 MHz at fPD 50 MHz) | plus the firmware's plans: 125 MHz flight, 115 kHz, 58 deg, 161 fs; 10 MHz lab (fPD 5 MHz), 56 kHz, 66 deg, 180 fs; 25-100 MHz (fPD 25 MHz), 95 kHz, 61 deg, 162 fs. The design keys are unchanged, so gen/levels.py's schematic note is byte-identical | `sim/pll_loop.py`; build/audit/pll_loop_2026-12-09.txt | b |
| PI cases | sim/pi/cases_pod.py (shared) | RC2.1's path read RC3's loads after the budget change; U410 (INA3221) drew 0.35 mA at pin 14 on +3V3_RF; the comment said U410 moved to +3V3_RF | each revision reads its own block; U410's pin 14 is IN-2, a sense input (10 uA); U712, U812, U416 and U417 are what moved. Applied by the coordinator; tested in build/audit/pi_patch_test/ | the netlist; ina3221 7.5 | d |
| Schematic power note | gen/sch_control.py, gen/sch_heat.py, rc3_9m's control sheet | "about 1.84 A from 5 V ... 0.72 A from 3.3 V" (RC2.1's) | RC3's 1.81 A and 1.45 A, text only; netlist identical by kicad-cli (build/audit/netlist_proof/). Applied by the coordinator | budget.json | b |
| Cost | build/COST_ESTIMATE.md; README, DETAILS, PLAN | $1,851-1,995 for five boards with two assembled (RC2.1's BOM, 2026-12-01) | $1,884-2,029; five assembled $3,470-3,615, twenty $11,007-11,305 (RC3's netlist, 150 JLCPCB lines, 121 Extended codes, prices of 2026-12-09) | `mfg/cost_estimate.py` under `DRONECHIRP_REV=rc3`, run in a scratch tree with rc3_9m as hardware/ and RC3's placement; build/audit/cost_estimate_rc3.log | b |
| First bending mode | README, DETAILS, mech/README, BRINGUP, HARNESS (shared) | 137-182 Hz as built, 60-105 Hz without the lugs (RC2.1) | 131-175 Hz as built, 54-92 Hz without the lugs, on RC3's 161.5 mm board and cover | `mech/modes.py` in RC3's cover tree: docs/images/rc3/mech/modes_rc3.txt | b |
| The cover | README (figures and mass), DETAILS, mech/README | RC2.1's round-eight figures (docs/images/revb/mech/); 67.2 g | RC3's regenerated cover (docs/images/rc3/mech/); 67.6 g; check_cover passes against 916 parts, 0.17 mm smallest clearance | docs/images/rc3/mech/check_cover_rc3.txt | b |
| Mass flying | README, DETAILS | board about 85 g, about 216-217 g flying | board about 87 g (85 g plus 1.8 g of laminate and 0.2 g of parts by `mech/modes.py`'s mass model), about 220 g flying | modes_rc3.txt, check_cover_rc3.txt | b |
| Chirp time against GNSS (P2f) | README, DETAILS | 2.5 ps nominal, 3.4 ps worst (RC2.1 as laid) | RC3's planned board: 3.35 / 4.14 ps against 4.6 (RC2.1 kept beside it) | build/rc3/gates/therm_pb12.txt | b |
| Level at the jack | README | 0.02-0.03 dB; 0.14 dB at the swing's bound (RC2.1) | RC3's planned board: Ls 0.015-0.017 dB; L 0.08 dB at the bound; Lc 0.02 dB with the flip-flop thermometers | the same run | b |
| Heater power | README, DETAILS | 7.5 W available, 6.9 W in prop wash | 9.98 W available (7.5 W from 5 V, 2.48 W from 3.3 V); 6.82 W in prop wash at 65 C, 7.28 W at flight h +10 % | build/rc3/gates/therm_pb12/p2f.json; firmware/src/config.h POD_RC3 | b |
| P1, the chirp against REF IN | sim/thermal_timing.py; THERMAL 8.1 | counted the LTC6957-1's tempco, DNP on RC3 | dropped under `DRONECHIRP_REV=rc3`: P1 4.79 / 7.73 -> 4.67 / 7.46 ps on the planned board; P2f, P3 and the level paths unchanged | build/audit/therm_pb12_rc3.txt | b |
| GNSS chain | README, DETAILS, FRONTEND | 62.5 dB of gain; noise figure 2.35 dB (RC1's copper) | 62.4 dB, 2.28 dB on RC2.1's input copper, which RC3 keeps (RC3_PLAN section 4) | `sim/gnss_chain.py` rerun: build/gnss_chain.json | d (NF), c |
| README status | README | "+3V3_PLL 1.21 %, which the next plan fixes"; "4 nets left in pieces" | the finish's widening brings +3V3_PLL to 0.897 %; the nets-in-pieces count points to LAYOUT.md | the coordinator's commit 66c2b29; LAYOUT.md | b |
| README gallery | README | RC2.1's heater sheet (BCP56, 1 ohm), "One of the six schematic sheets" | RC3's heater sheet rendered from rc3_9m (docs/images/sch/rc3/rc3_9m_heat.png; also _control and _signal), its caption | kicad-cli and Inkscape, as tools/render_sch.py | b |
| DETAILS status and stage table | docs/DETAILS.md | "release candidate 2.1 ... awaiting Jason's review"; an RC3 "by targeted rework"; 824 parts, 155.5 mm | RC3 the board to order, a full re-route; its netlist, placement 9e, gates; RC2.1 as history | rc3_9m, RC3_PLAN, LAYOUT | d |
| DETAILS rows | docs/DETAILS.md | heater, power, mass, size, temperature rows as RC2.1's | RC3's, with RC2.1's kept where they are measured on its copper; the precision-rails row marked RC2.1's | as above | b |
| PLAN | PLAN.md | "Status: rev A, in design"; the block diagram's squarer; power 1.84 A / 0.72 A; zone parts 2.7 W; the rail table with the LTC6957-1 and two ADL5904s; heaters as BCP56 | RC3's status; "bypass links (LTC6957-1 DNP)"; RC3's power; 2.6 W; RC3's rail loads; RC3's heater set | budget.json; the netlist | d |
| INTERFACES | docs/INTERFACES.md | J1 pin 2: 1.84 A; pin 40 without the 3.3 V heater; HEATER_MAX_MW 7500; HEATn_I "1 ohm: 0-0.4 V"; REF_FILT, DET_REF and J102 as if the squarer were fitted; the ADS112C04s absent | RC3's 1.81 A and 1.45 A; 9980 mW (RC3) and 7500 (RC2.1); 0.5 ohm, 0-0.28 V and 0-0.42 V; the squarer's DNP noted; J102 sees the reference itself through R143; U416 0x47 and U417 0x46 added | the netlist; config.h; sensors_config.h | d |
| BRINGUP | docs/BRINGUP.md | written on RC2.1; "+3V3_SZG at 1.47 A" | a section "RC3's differences, step by step" (strings, sense, 5 V and 3.3 V draw, the bootloader made safe by the arm line, the reference, the tap test, Q501, the set point); 1.45 A | as above | b |
| firmware README | firmware/README.md | the bootloader hazard stated for every board; 5 V 1.84 A | the hazard is RC2.1's (the arm line on RC3); RC3's 1.81 A and 1.45 A | DECISIONS item 1; budget.json | b |
| THERMAL | docs/THERMAL.md | section 0 the 11-26 hand-back only | a note of where RC3 stands, with the planned board's gate results | build/rc3/gates/ | b |
| mech README | mech/README.md | round eight on RC2.1 only | RC3's cover facts at the top; the modes lines carry both boards | as above | b |
| FRONTEND, GPSDO_LESSONS, REVB | docs/gnss_timing/, docs/REVB.md | the squarer as common to both paths; the squarer's input analysed as current | labelled RC2.1's, RC3's change cited | DECISIONS | b |
| TO_FETCH | docs/TO_FETCH.md | the BCP56 and BSP295 SPICE models as wanted | marked moot (BUK98150-55A on both boards, its model held); a new stock item S1d, the MMCX test jack | cost_estimate's stock read | b |
| SYZYGY DNA | firmware/tools/pod_dna_rc3.json (new), make_dna.py, src/gen/dna_image.h, test_dna.c, run_smartvio.py | one image, 3.3 V 750 mA | RC3's image 3.3 V 1600 mA (5 V 1850), RC2.1's kept (750); make_dna.py refuses loads under sim/budget.py's draw for the board and writes those draws (RC3 1806/1455 mA, RC2.1 1837/723 mA) into the header; test_dna.c checks each build's loads against them | the ruling; budget.json | d |
| Firmware default build | firmware/Makefile, test/Makefile, config.h, test_pin_modes.py, swd_regs.py, README, CHANGES-revB, BRINGUP | `make` built RC2.1 (build/), `make POD_RC=3` RC3 (build_rc3/) | `make` builds RC3 (build/), `make POD_RC=2` RC2.1 (build_rc21/); `make test` runs both boards' unit tests and SmartVIO: 21,156 (RC3) and 18,806 (RC2.1) checks, 0 failures | the ruling | d |
| The thermal gate's heater cap | tools/podfix/thermal_gate.sh | `--cap-total 7.5` typed | the board's own total from build/budget.json (RC3 9.98 W, RC2.1 7.5 W); pb12's verdict and every number but P1's unchanged | build/audit/therm_pb12_rc3/ | d |
| Precision rails, RC3 | sim/power_paths.py, build/power_paths.json; DETAILS | RC2.1 only (and its RC2.1 path no longer parsed gen/sch_control.py's ldo() calls: run, it stopped on an empty rail table) | RC3's path: the set resistors and sense from rc3_9m, no squarer, +2V5_CML remote-sensed at 2.5050 V, U404/U405 ahead of F401, group 1's own 3.3 V branch, the BUK98150s' loads. RC2.1's path fixed and reproducing its 12-01 numbers exactly (build/power_paths_rc21.json); its detector row corrected from rev A's LTC5582 to the ADL5904 | `sim/power_paths.py` | b |
| MMCX alternates | docs/TO_FETCH.md S1d | none | C20374233 (MMCX-J-P-H-ST-SM1-TR, 20) and C5674247 (-SM1-K-TR, 17): the same Samtec jack, the same land | JLCPCB's parts API, 2026-12-09 21:18 | b |
| doc_check | tools/doc_check_config.py | checked README and PLAN against RC2.1's power, cover and length | checks RC3's: heater power by supply, RC3's cover file, RC3's length from gen/outline under RC3's switch. 40 claims, 68 matches, 0 stale; the S-line table passes against rc3_9m as well | `python3 tools/doc_check.py` | b |

## 2. Simulations rerun

| Simulation | Old headline | New headline | Output |
|---|---|---|---|
| `sim/budget.py` | 5 V 1.84 A, 3.3 V 0.72 A, 11.6 W (RC2.1) | RC3: 5 V 1.81 A, 3.3 V 1.45 A, 13.9 W (13.8 W before the ADL5904s' operating currents); all checks pass, the 3.3 V pin's 1.6 A among them | build/budget.json |
| `sim/pll_loop.py` | 10 MHz 104 kHz, 175 fs; 100 MHz 159 fs | adds 125 MHz 115 kHz, 58 deg, 161 fs; 10 MHz (firmware) 56 kHz, 180 fs | build/pll_loop.json |
| `mech/modes.py` (RC3 tree) | 137-182 Hz (RC2.1) | 131-175 Hz; 54-92 Hz without the lugs | docs/images/rc3/mech/modes_rc3.txt |
| `mfg/cost_estimate.py` (RC3) | $1,851-1,995 | $1,884-2,029 | build/COST_ESTIMATE.md |
| `tools/podfix/thermal_gate.sh` on pb12 (RC3, no squarer term) | P1 4.79 / 7.73 ps | P1 4.67 / 7.46 ps; P2f 3.35 / 4.14 ps and Ls 0.0145 / 0.0167 dB unchanged | build/audit/therm_pb12_rc3/ |
| `sim/power_paths.py`, RC3 | (none: RC2.1's +2V5_CML 2.5493 V, NB7V52M high margin +36.6 mV) | +2V5_CML 2.5050 V at the sense point (2.4733-2.5368 V at the flight corners); NB7V52M high +88.2 mV, ADCLK944 low +98.3 mV, ADL5904 +104.2/+111.8 mV; U406 headroom 0.457 V; phase bound at 1.5 GHz up to +0.40 deg (RC2.1 +0.55) | build/power_paths.json, .log |
| `sim/gnss_chain.py` | 62.5 dB, NF 2.35 dB in the documents | 62.4 dB, NF 2.28 dB on RC2.1's copper (as on RC2's in PATH_MODEL 11.14) | build/gnss_chain.json |
| `sim/pi/dc.py`, the cases patch tested | pb12: every verdict as before | the same; +3V3_RF worst 14.44 -> 14.42 mV; U405's input 126.1 -> 93.4 mA | build/audit/pi_patch_test/ |

Not rerun:
- `sim/integrated_filters/` and the filter rows: no input changed.
- `sim/thermal.py`: the planned board's thermal gate above runs it on RC3's outline and placement.

## 3. Patches for the coordinator (shared files and files I may not edit)

Waiting:
- build/audit/patches/gen_squarer_text_rc3.patch: gen/sch_signal.py, sch_control.py, schematic.py, board_info.py, text
  only, from RC3 revision 6: the REF IN, REF_MON, REF SQ and +3V3_RF notes, the clock section's title, the root
  sheet's captions; OUTLINE_DESC and the board sheet's comment at 80 x 161.5 mm under RC3's switch.
- build/audit/patches/frozen_rc3_9m_squarer_text.patch: the same text in rc3_9m's signal, control and root sheets.
  Every changed text box keeps its size. kicad-cli's netlists before and after (build/audit/netlist_proof2/) differ
  only in their source path and time: 916 parts, 631 nets, identical.
- build/audit/patches/shared_phase2.patch: DESIGN_REVIEW_PROMPT (`make` builds RC3; the ECP5's 11-26 board is 1,322
  footprints with 101 nets in pieces; each board's stack), SIMULATION_PLAN (the two stacks), TELEMETRY (the ECP5's
  MMCX test points), HARNESS (the ECP5's REF IN label goes to +6 at its next revision), sim/pi/cases_ecp5.py (U101's
  41 mA sink dropped: DNP in rp17).
- docs/BOARD_COMPARISON.md: build/audit/patches/board_comparison_2026-12-09.patch (both columns).

Applied by the coordinator: cases_pod_power_rc21.patch, gen_power_note_rc3.patch, frozen_rc3_9m_control_note.patch
(commit 66c2b29); design_review_prompt_rc3.patch and shared_docs_rc3.patch (parity PASS).

## 4. Left for RC3's closed board (rerun by Pod layout agent 20's finish and Simulation agent S6)

Each is RC2.1's number today, labelled so in the documents:
- the transmit, receive and loopback eyes (`sim/serdes_eye.py`), and the uncoupled-stretch model that DECISIONS asks for;
- the clock swings at the flip-flops and the GTP REFCLK (`sim/clock_paths.py`, `sim/refclk_zdiff.py`);
- the DC drops, PDN and cavity (`sim/pi`), and pair skew with the 5 ps lane match;
- the EM boxes: P27-P30, both banks' leak, the launches (J701/J801 named for re-verification), S2-1 and S22;
- the thermal gate and the pass devices' Tj on the closed board's bridges and pours;
- the GNSS chain's input loss, if bank_diff shows its copper changed;
- the renders (README, DETAILS).

## 5. Rulings (DECISIONS, "Six questions from the consistency audit", 21:40) and what was done

1. **The DNA:** RC3's image at 1600 mA on 3.3 V, RC2.1's kept; test_dna.c checks both builds against sim/budget.py.
   max_5v_load, 1850 mA on both, covers RC3's 1806 mA and RC2.1's 1837 mA. Done (section 1).
2. **make:** RC3 is the default; `make POD_RC=2` builds RC2.1. Done; firmware/README, CHANGES-revB and BRINGUP say so.
3. **The MMCX:** two footprint-compatible codes recorded in TO_FETCH S1d; nothing reserved.
4. **Stale sheet text:** the two patches in section 3, with the netlist proof.
5. **thermal_gate.sh** reads the heater total from build/budget.json; pb12's verdict unchanged.
6. **power_paths.py** has RC3's path; DETAILS' precision-rails row gives RC3's numbers.

Found while doing them:
- **`make check-gen` fails** on `DRONECHIRP_REV=rc3 tools/heater_design.py --check`: "the model does not reproduce
  thermal_layout_rc3_cover.json's powers". That file's layout A was solved on RC2.1's 155.5 mm outline; gen/outline.py
  under RC3's switch is now 161.5 mm. So RC3's heater gains (firmware/src/gen/heater_params_rc3.h) are to be
  re-derived on RC3's outline and placement 9e. Not caused by this audit's edits (heater_design.py imports none of the
  files changed); `make test` passes.

## 6. The first round's questions, for the record


1. **The SYZYGY DNA's 3.3 V load.** firmware/tools/pod_dna.json declares `max_3v3_load` 750 mA (test_dna.c checks it),
   one image for both builds. RC3 draws 1.45 A from 3.3 V at full heat (1.6 A is the ruled limit). Proposed: an RC3 DNA,
   built with `make POD_RC=3`, at 1600 mA, and test_dna.c checking each build's value. Not changed: it is what the
   carrier reads at power-up.
2. **The firmware's default build is RC2.1** (`make`; RC3 is `make POD_RC=3`), while RC3 is the board to order.
3. **MMCX test jack stock:** C3174373 read 11 at JLCPCB on 2026-12-09, against 10 for two assembled boards
   (docs/TO_FETCH.md S1d).
4. **Stale text on rc3_9m's sheets** (gen/; text only, as the power note was):
   - signal: the REF IN note ("10 MHz design case ... -4 to +16 dBm ... the LTC6957's input ... LTC6957-1, low-phase-noise
     squarer ... OUT1 drives the PLL; OUT2 feeds REF_MON") against U101 DNP and "10-200 MHz: square, or sine +6 to
     +16 dBm";
   - signal: the SN65LVDS2 note ("The LTC6957-1's OUT2 ... the reference, squared"), beside the sheet's own "REF_MON
     without the squarer (RC3)";
   - signal: the test points' note ("REF SQ: the squarer's OUT1+"), now the reference through R143;
   - signal: the section title "Clock: REF IN, squarer, PLL ...";
   - control: "+3V3_RF: the squarer, the reference buffer, the detectors, the attenuators" (RC3: no squarer; the
     converters and the tap switches added);
   - root: "REF IN, the squarer and the PLL", "the squarer's filter", "the reference squared";
   - signal: the loop-filter note gives only the 10 MHz design case; the flight's 125 MHz figure (161 fs) could follow.
   - gen/board_info.py OUTLINE_DESC says "an 80 x 155.5 mm T" under RC3's switch too (the RC3 cost run used 161.5 in its
     scratch copy).
5. **Files I may not edit, with the fix:**
   - docs/review/DECISIONS.md, "Mounting (B7)": "137-197 Hz ... without them it is 60-105 Hz" -> "131-175 Hz on RC3's
     board and cover (137-182 Hz on RC2.1) ... without them 54-92 Hz (RC2.1 60-105 Hz)" (modes_rc3.txt, mech/modes.txt).
   - docs/RC3_PLAN.md D2 says "The board stays 80 x 155.5 mm"; RC3 is 80 x 161.5 mm. D3 names the BSP295; RC3 fits the
     BUK98150-55A (DECISIONS, "The heater pass device and scaling"). A one-line note at each would do.
   - The coordinator's brief had U410 moving to +3V3_RF: its supply stays on +3V3 (corrected in cases_pod.py).
6. **The thermal gate's heater cap:** tools/podfix/thermal_gate.sh runs RC3 at `--cap-total 7.5` (RC2.1's cap; T1's
   re-rank also used 7.5 W), against RC3's 9.98 W. It does not bind on pb12 (7.28 W at most), so no result changes
   today; a cap of 9.98 W would match the firmware.
7. **The +3V3_RF PDN target** in cases_pod.py still takes dI from "the squarer and buffer (101 mA)". Without the
   squarer it would be looser, so it is left as it is.

## 7. After "The audit's phase 2" (DECISIONS, 22:30)

- **RC3's heater gains, re-derived.**
  - `DRONECHIRP_REV=rc3 firmware/tools/heater_design.py --make-layout` solves RC3 as placed into
    build/thermal_layout_rc3_9e.json: placement 9e, the 161.5 mm outline, pb12's bridges, h 3.84, 9.98 W. Prop wash
    needs 6.81 W, as the planned board's thermal gate says.
  - Each group has its own power split: KR 0.257 /W for group 1 (2.8 ohm on 3.3 V), 0.300 /W for groups 2-4 (7.5 ohm
    on 5 V). It is set in the tool's own process, so the gate's sim/thermal_timing.py is untouched.
  - test_heater.c's model takes the per-group split from the generated header.
  - The new gains:
    - Kp 271.2, 312.7, 375.6, 301.1 mW/C;
    - Ki 2.137, 3.132, 3.795, 2.458 mW/(C s);
    - tau_c 20 s.
  - Layout A's gains were 276.4, 296.4, 375.3, 301.3 and 2.163, 3.007, 3.792, 2.460.
  - The check: `make check-gen` passes again, and `make test` passes 21,156 (RC3) and 18,806 (RC2.1) checks with 0
    failures. RC2.1's generated files are byte-identical.
  - The gains are quoted in DETAILS' heater row, THERMAL 0, the firmware README and CHANGES-revB.
- **ADL5904 supply current.**
  - Each detector now takes its current at its operating input, from the data sheet (Rev. B): p.7 quiescent, and p.16
    Figure 40.
    - U203 and U303: 4.5 mA each.
    - U106: 5.5 mA.
    - U107: 6.5 mA.
    - Total: 21.0 mA, against 14.0 mA before.
  - Effect on RC3's budget: +3V3_RF 83.4 mA, 5 V 1.813 A, zone parts 2.62 W, total 13.9 W (it was 13.8 W). README,
    DETAILS and this report carry 13.9 W.
  - The firmware's DNA budget macro is now 1813 mA; `make gen` and `make test` were rerun.
- **Patch for you:** build/audit/patches/shared_phase3.patch.
  - **sim/pi/cases_pod.py:** each ADL5904 at its operating current, cited by page, in place of "p.?".
  - **sim/pi/cases_ecp5.py:** the same, at the ECP5 budget's maxima, in place of an uncited 22 mA.
  - **BOARD_COMPARISON:** the pod 13.9 W, the ECP5 14.0 / 26.3 W, and RC3's gains derived.
  - **DESIGN_REVIEW_PROMPT:** only the ECP5's gains are still to be re-derived.
- **The patch's test, dc.py on copies** (build/audit/pi_patch_test3/):
  - RC3 pb12: +3V3_RF goes 0.438 % -> 0.472 %, PASS.
  - RC2.1: 1.126 % -> 1.182 %, still WAIVED under its 1.5 % ceiling.
  - The ECP5's 11-26 board: identical, since that board's +3V3_RF is a model gap either way.
