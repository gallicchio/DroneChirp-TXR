# The consistency audit of 2026-12-09: DroneChirp-ECP5

The DroneChirp consistency audit agent and its helper, for the coordinator. This report checks the ECP5's own
documents and netlist-level simulations against two things:
- its schematic, netlist rp17 (`hardware/checks/netlist.net`): 1,411 parts, of which 16 are DNP (U101 among them), and
  1,118 nets;
- the decisions in the pod repo's docs/review/DECISIONS.md, which is one copy for both boards.

The board is 8 layers (JLC08161H-7628), 80 x 236 mm. It is paused until the pod is ready to upload.

Its routed copper is older than its schematic:
- `hardware/DroneChirp-ECP5.kicad_pcb` is the 6-layer board of 2026-11-26: 1,322 footprints, with 101 nets in pieces;
- the 1,331-part board that the README's renders show is build/trials/tap1b, the planned board.

Every number measured on copper is labelled as that board's, and no board-level simulation was rerun. The pod's own
report is [CONSISTENCY_2026-12-09.md](CONSISTENCY_2026-12-09.md). Both reports live here, in the pod repo's
docs/review/, the home of the reviews for both boards (tools/parity_manifest.json: one copy); paths below are the ECP5
repo's unless they say otherwise.

## What rp17 was checked to have

- **No squarer:** U101 is DNP and the bypass links R180 and R181 are fitted. R182 feeds REF_MON from the bypass node,
  and R1421 is DNP.
- **The heaters:**
  - BUK98150-55A/CUF pass devices;
  - twenty 1.5 ohm 2512s (FRC2512F1R50TS) with 6.81 k ladders;
  - THERM_N drives HEAT_OFF through U1314, which cuts +5V_HEAT at U1311's OV pins (OV1 directly, OV2 through D1304).
- **The converters:** U412 and U413 are ADS112C04s. They read the flip-flop NTCs (TH201, TH301) and the Kelvin taps
  CML_SNS_A and CML_SNS_B.
- **B8:** U1004 is a MAX6369, the PROGRAMN watchdog.
- **One mismatch with a decision:** J101's value and silk still say "+4 to +16 dBm". The decision is +6, one figure
  for both boards. Its docs/HANDOFF_ROUTING.md 19.c already lists the change for the next netlist revision.

## 1. What changed (forked files, edited in this repo)

| Item | Where | Was | Now | Source | Class |
|---|---|---|---|---|---|
| Routing status | README | "Routing has not started on 8 layers" | the router has not run on the frozen 8-layer placement; hardware/ holds the 6-layer board of 11-26 (1,322 footprints, 101 nets in pieces); copper numbers labelled | HANDOFF_ROUTING 18.0, 19.9; HANDOFF_AUDIT O3 | d |
| Stub section EM, eyes, DC drop, mass, cost | README spec rows | unlabelled | labelled as the 11-26 planned copper (tap1b, gate_pw8) or the 6-layer estimate | PATH_MODEL 11.10-11.12; sim/pi | c |
| SMA launches, fast vias | README | 6-layer figures | 8-layer figures: OUT A/B -22.2 dB, GNSS -24.1 dB with voids; F-In2 at 5 GHz -27.7 dB with rule8 | PATH_MODEL 11.15.3, 11.15.5 | b |
| Thermal specification and status | README, PLAN, THERMAL 0 | 11-26 figures, "search running" | the frozen placement: P2f 3.47 ps, P3 4.80, P4 1.22, Ls 0.0146 dB, LM 0.0056 dB (its 0.0043 target missed), Tj 108.6 / 124.3 C; the set point per campaign, +55 C | THERMAL 12, 15; CAMPAIGN | b |
| Power | README | 14.6 W typical | 14.7 W (as the JSON and line 220) | build/power_budget.json | d |
| Gateware | README, gateware/README | the 11-26 build | the 12-01 build, seed 3: dp 133.8 MHz, sys 70.3 MHz, 33,631 LUT4, 96/108 BRAM; 51/51 host tests | gateware/docs/BUILDS.md | b |
| DCU1 test signal, OUT2 test point | README, PLAN, gateware/README | U.FL | MMCX (J1003/J1004; J106 through 470 ohm and 100 nF) | rp17 | b/d |
| Clock and REF_MON | PLAN, INTERFACES, firmware/README | the LTC6957-1 squarer and its OUT2 | REF IN at 125 MHz through the bypass links (R180, R181); REF_MON from the bypass node via R182; OSCin about 0.55 V p-p | rp17; DECISIONS, Prompt 62 | b |
| B8 recovery | PLAN | absent | golden image, MAX6369 on PROGRAMN, boot strap | DECISIONS B8; RECOVERY.md | b |
| Stack, outline, holes | PLAN | 6 layers, four M3 | 8 layers JLC08161H-7628, TG170, filled vias in pads; 80 x 236 mm, six M3 | DECISIONS B10, Prompt 62; mech/README | b |
| Heater pass device, power, ladder, gains | firmware/README | BSP295; 6.04 k; the gains table not the header's | BUK98150-55A/CUF; 7.75 W of 9 W on the frozen placement; 6.81 k (0.553 A full scale capped at 0.50 A); the header's gains, labelled as from pl_tap4 | rp17; config.h; heater_params.h | b/d |
| THERM_N's safe state | INTERFACES | no supply cut | THERM_N low removes +5V_HEAT | rp16 | b |
| THERMAL header and notes | docs/THERMAL.md | "the two copies are identical"; 58 C at 0 C air | the ECP5's own copy (the file is forked); 55 C | parity_check; DECISIONS A12 | d |
| Heater element and SPICE models | docs/TO_FETCH.md | FRC2512F1R20TS; BCP56 and BSP295 models open | FRC2512F1R50TS (x20); the models withdrawn (BUK98150 on both boards) | rp17; DECISIONS | d |
| Cost estimate | build/COST_ESTIMATE.md | the 6-layer board of 11-25 with the LTC6957-1 fitted and the eMMC consigned | rerun on rp17, 8 layers, the frozen placement (section 2) | `mfg/cost_estimate.py` | b |
| PLL loop | sim/pll_loop.py, build/pll_loop.json | as committed, a run would design a different filter at 5 GHz and trip gen/levels.py's assertion; no 125 MHz case | the design redone at the shared design point (so the fitted parts and every existing key are byte-identical; LOOP_NOTE unchanged), plus the firmware's plans at 5 GHz | `sim/pll_loop.py` | d |
| Read-first note | docs/HANDOFF_ROUTING.md | §1 shows 11-25 state as "where things stand" | a line under the title: read 19.9 and 19.c first | HANDOFF_ROUTING 19.9 | b |
| mech, STACK_8LAYER_PLAN, RECOVERY, INTERFACES_POD | various | stale default placement, 65 C, no status | hardware/placement.json; the set point per campaign; the 11-27 record with option C taken; rp15 unchanged in rp16/17; the pod copy labelled | as listed | b |

About 40 other decision-related claims were current and were left unchanged.

## 2. Simulations rerun

| Simulation | Old | New | Output |
|---|---|---|---|
| `sim/pll_loop.py` | 10 MHz and 100 MHz design cases only | the firmware's plans at 5 GHz: 125 MHz (fPD 31.25 MHz, N' 160, PLL_N 80, CPG 3 = 1.875 mA) 102.3 kHz, 59.9 deg, 151 fs; 10 MHz (fPD 10 MHz, N' 500) 108.1 kHz, 59.0 deg, 168 fs; 25 MHz 155 fs; 50 or 100 MHz 151 fs. Identical to firmware/src/gen/lmx2572_regs.h | build/pll_loop.json (installed 2026-12-09; LOOP_NOTE byte-identical) |
| pMCU host tests | 10,625 checks | 15,804 checks, 0 failures, both heater strings | (scratch) |
| `mfg/cost_estimate.py` (rp17, 8 layers, the frozen placement; run in a scratch tree with hardware/placement.json as build/placement.json) | $3,031-3,237 (11-25: 6 layers, the LTC6957-1 fitted, the eMMC consigned) | $3,046-3,253 for five boards with two assembled; $5,908-6,114 for five assembled, $19,630-20,065 for twenty; 149 Extended codes, 198 JLCPCB lines, 6 consigned lines | build/COST_ESTIMATE.md (installed; the README's cost row updated) |

Not written, waiting for a ruling:
- **The power budget.** build/audit/power_budget_proposed.py, with .json and the diffs. It is not written because
  build.py, sim/pi/cases_ecp5.py, tools/rules_check.py and doc_check read build/power_budget.json.
- **What it changes:**
  - +3V3_RF is rebuilt from rp17's parts: 104.3/138.8 mA, where the old figure, 131/160 mA, was rev A's;
  - the squarer's legs leave the OUT2 row;
  - the TLV9064 is added on +5V_HEAT.
- **The totals:** drone 14.7/27.0 W -> 14.4/26.7 W, and +5V 1.94/2.86 A -> 1.88/2.81 A.
- **On adoption:**
  - README :98 and :220;
  - PLAN :269;
  - firmware/src/config.h :300 (2810) and its comment at :295-296.

## 3. Shared files: patches in the pod repo's build/audit/patches/

- **shared_phase2.patch:**
  - SIMULATION_PLAN: the two stacks;
  - TELEMETRY: the ECP5's MMCX test points;
  - HARNESS: J101's label goes to +6 at the next revision;
  - DESIGN_REVIEW_PROMPT: the 11-26 board's real count and each board's stack;
  - sim/pi/cases_ecp5.py: U101's 41 mA sink dropped (DNP).
  - The +3V3_RF PDN target in cases_ecp5.py still counts the squarer. Dropping it would loosen the target, so it is
    left.
- **board_comparison_2026-12-09.patch:** both columns of docs/BOARD_COMPARISON.md.

## 4. Redo on the re-routed board

**The README rows measured on copper:**
- stub EM;
- the eyes and clock legs (tap1b);
- the DC drop (gate_pw8);
- mass;
- the renders and close-ups, and clock_paths_tap1b.png.

**The routed-board checks:**
- PI (DC, PDN, jitter, cavity);
- P29, P30 and bank job 3's EM;
- gnss_chain;
- pair_skew's lane match (A1);
- BOARD_COMPARISON's copper rows.

**Before release, these depend on the frozen placement, not the routing:**
- the firmware's heater gains (from pl_tap4);
- check_cover (run on 1,410 parts, before R182).

## 5. Wrong in files the audit may not edit (gen/, hardware/), with the fix

1. **J101's level, +4 -> +6 dBm** (DECISIONS, Prompt 62):
   - gen/sch_signal.py :349 (value) and :413 (note);
   - gen/silk.py :48 `SQR/SINE+4..16dBm`;
   - hardware/ at the next netlist revision.
   This is already listed in HANDOFF_ROUTING 19.c.
2. **gen/levels.py :172-175, LOOP_NOTE,** prints the pod's design point on the ECP5's sheet. It should print the ECP5's
   125 MHz plan instead: 5.000 GHz, 64.6 MHz/V, fPD 31.25 MHz, N' 160, 1.875 mA; 102 kHz, 60 deg, 151 fs. The cases
   are now in build/pll_loop.json.
3. **gen/lpf.py :31 sets REF_MON_P to 10.0 MHz;** it should be 125.0. Its comment at :55 should name R182's bypass
   node, not the LTC6957-1's OUT2. Then regenerate gateware/dronechirp_ecp5.lpf.
4. **sim/power_paths.py and build/power_paths.json** (forked, 11-22) still model rev A (LTC6957-2, LTC5582). The pod's
   copy now has RC3's path and can be ported.
5. **Low-priority code comments:**
   - gateware/dc_platform.py :99 ("the GPSDO's 10 MHz, LVPECL");
   - gateware/tools/build_table.py :10;
   - firmware/tools/heater_design.py :3-15 and :27-28 (the BSP295 and BCP56).

## 6. Needs a ruling

1. **The ADL5904's supply current.** This budget takes 22/26 mA each, with no citation. The data sheet gives 3.5 mA
   quiescent, rising with input level, and the pod uses 3.5 mA. The proposal keeps 22/26 mA, which is conservative.
2. **The LMK1D1204 at 312.5 MHz:** the 100 MHz maximum (72 mA), plus a 20 % allowance. Confirm or replace.
3. **Adopt the power-budget proposal,** with the follow-ups in section 2.
4. **The 1.2 ohm string option** now passes the two-line Tj gate with the BUK98150-55A (115.8 C steady, 135.3 C in the
   fault bound). Its "not for release" ruling rested on the older single-line result. Does it stand?

## 7. After "The audit's phase 2" (DECISIONS, 22:30): ECP5 gen/ is the audit's

- **The power budget is written** (sim/power_budget.py; build/power_budget.json; docs/POWER_BUDGET.md, generated):
  - rp17's loads;
  - the ADL5904s at their operating inputs (Rev. B p.7 and p.16 Figure 40):
    - U203 and U303: 4.5 / 5.0 mA each;
    - U1404: 6.0 / 6.5 mA;
    - U1405: 6.5 / 7.0 mA;
    - each had been 22 / 26 mA, uncited;
  - the LMK1D1204 at 72 mA + 20 %, labelled a bound: the data sheet gives IDD only at 100 MHz (SNAS815C p.9), and
    p.12's Figure 6-1 is its sibling's.
  - Totals: drone 14.7 / 27.0 W -> 14.0 / 26.3 W; USB without heaters 1.94 / 2.86 A -> 1.82 / 2.73 A.
  - The guard:
    - no generator reads the file, so no rp17 value changes;
    - the old budget is kept as "before_2026_12_09" in the JSON (and in build/audit/);
    - its readers were rerun:
      - doc_check: 0 stale;
      - rules_check via_size on the 11-26 board: output identical old and new;
      - dc.py on copies: identical;
      - build.py was not run, because it regenerates hardware/; its power-budget step is this script.
  - README and PLAN carry the new figures.
  - firmware/src/config.h's USB fallback (2860 mA) stays. Its comment now explains: any value above 2.7 A gives no
    heat, as before.
- **Generator sources, corrected for rp18** (hardware/ is not regenerated):
  - gen/sch_signal.py: J101's value and the REF IN note at +6 dBm;
  - gen/silk.py: `SQR/SINE+6..16dBm`;
  - gen/levels.py LOOP_NOTE: this board's loop (125 MHz: 102 kHz, 60 deg, 151 fs; 10 MHz: 108 kHz, 59 deg, 168 fs).
    It reads build/pll_loop.json's "ECP5 firmware" cases, and LOOP_PART's assertion still passes;
  - gen/lpf.py: REF_MON_P at 125 MHz, the comment naming R182.
  - The netlist value rp18 changes: only J101's value. The rest is note text, silk and the gateware constraint.
  - These are listed in HANDOFF_ROUTING 19.c and the README's status.
- **sim/power_paths.py, ported** from the pod's RC3 path. `--board ecp5` is the default here; the pod's paths are
  kept. The model:
  - U404/U405/U406 from rp17, sensed locally;
  - loads from build/power_budget.json;
  - +5V from the LM76005 through the TPS2121, +3V3 from the LM61460;
  - no squarer.
  - Results:
    - +2V5_CML 2.5165 V at the loads (R416 16.9 k); NB7V52M high-side margin +72.5 mV, ADCLK944 low-side +105.5 mV;
    - ADL5904 +103.8 / +112.1 mV;
    - headroom 1.414 V (+5V rails) and 0.667 V (+2V5_CML).
  - The 11-26 version modelled the pod's rev A, and is kept in build/audit/.
  - **For you:** docs/LAYOUT.md:271, a file I may not edit, still calls power_paths.py "the pod's study". The fix:
    "an ECP5 path since 2026-12-09".
- **The 1.2 ohm strings** are recorded as eligible on Tj grounds, decided at the resume, in THERMAL 11, the firmware
  README and HANDOFF_ROUTING 19.c.
- **Shared:** the cases_ecp5.py citation change is in the pod repo's build/audit/patches/shared_phase3.patch.
