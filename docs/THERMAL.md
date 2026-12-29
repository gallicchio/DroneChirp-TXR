# Thermal: both boards' heated zones, in degrees and in time (thermal agents 1-3, 2026-11-26)

This is the pod's copy. It began as one document for DroneChirp-ECP5 and DroneChirp-TXR (the pod), but
tools/parity_manifest.json lists docs/THERMAL.md as forked: each board keeps its own, and the two copies differ. For
the ECP5 board, read its own copy. The earlier layout study is each repo's sim/THERMAL_LAYOUT.md and docs/LAYOUT.md
"Thermal".

- Thermal agent 1 (from about 10:40): the cover's per-case h, the robust searches, the lab fan, the bring-up h
  measurement, F401's cap on the pod (sections 1-7).
- Thermal agent 2 (from about 11:55): F1301's and the USB-attached caps on the ECP5 (section 7), the acceptance in
  time (section 8), the layout levers and the proposals (sections 9-10).
- Thermal agent 3 (from about 13:55): the pod's 9 mm roof foam as drawn (h 3.84) and its 7.5 W heater cap (7.1, 10.2,
  10.3); the ECP5's t2 #1 as placed in pl_tap4, and its gains (10.1, 10.3).
- Thermal agents T1 and T2 (2026-12-01): level in the gate and RC3's heater re-rank (12), the wait before a map (13),
  the set point per campaign (14), the pass devices' two-line Tj gate, the fault in time and a shorted device (15).
  docs/CAMPAIGN.md is the campaign's own guide, shared by both boards.

## 0. Where it stands (thermal agent 2, at hand-back)

**Now (2026-12-09, the consistency audit):** RC3 is the board to order. Its heater set (1.5 ohm strings, group 1 on
3.3 V, BUK98150-55A, 9.98 W), layout A and its gates are sections 12-15. On RC3's planned board (placement 9e,
the g9 plan, build/rc3/gates/therm_pb13.txt and tj_pb13.txt, 2026-12-10; pb12 gave 3.35 / 4.14 ps): P2f 3.36 / 4.15 ps nominal / worst against 4.6; Ls 0.0145 / 0.0167 dB
against 0.030; the pass devices at most 114.1 C steady and 140.6 C in the fault bound. The closed board reruns both
gates. The firmware's RC3 gains are derived on the board being built (2026-12-18: release candidate R1's placement
10f14_q2 and its measured bridges, the 161.5 mm outline; firmware/tools/heater_design.py --make-layout, then the
derivation; build/thermal_layout_rc3_q2.json): Kp 240.9, 310.1, 373.6, 286.1 mW/C, Ki 2.037, 3.104, 3.775, 2.216
mW/(C s), tau_c 20 s. Q501's re-site out of lane 1's GNSS window leaves loop 1 less headroom: in "flight, prop wash,
cover" it needs 2.22 W of its 2.5 W and cannot hold a further 10 C drop, as loop 2 already could not (a known limit,
docs/review/DECISIONS.md 2026-12-18). On placement 9e (2026-12-09, build/thermal_layout_rc3_9e.json) they were Kp
271.2, 312.7, 375.6, 301.1 mW/C and Ki 2.137, 3.132, 3.795, 2.458 mW/(C s). The rest of this section is the 2026-11-26 hand-back, on RC2's layout f953.

- **Both boards meet the gate as laid out today:** ECP5 (t2 #1 as placed in pl_tap4, cover as built) P2f 3.49 ps;
  pod (f953, 9 mm roof foam as drawn, h 3.84, 7.5 W) 4.00 ps, against 4.6 ps worst over the variants. **The ECP5 now
  meets its P3 / P4 targets too** (6.07 / 1.41 ps against 7.0 / 1.5; pl_tap1's heaters gave 9.82 / 3.05 ps): all 24
  heater elements moved to the timing-searched t2 #1 (section 10.1).
- **F1301 -> Littelfuse 0437008.WR (C206954)**, the firmware cap retuned as the second line (7.4).
- **Foam:** ECP5 as built; pod 9 mm roof foam as drawn, whose cut-outs bring flight h to 3.84, so the pod's heater cap
  is now 7.5 W (10.2). **Gains** re-derived on those models (10.3).
- **The gate is timing (coordinator, 2026-11-26): P2f <= 4.6 ps worst over the variants** (section 8). P3 and P4 are
  targets; P1 and P2 are reported until the LMX2572's and NB7V52M's tempcos are measured (section 6, step 6).
- **Firmware (ECP5):** F1301's input-current cap and a live drone-with-USB cap (section 7); make test 10,625 checks
  (pod 16,241), 0 failures.
- **Why the paths that fail fail:** P1 and P2 on the PLL's 2.5 ps/C (a sibling's figure) and the NB7V52M's 1.2 ps/C
  bound (its sibling 0.09); the ECP5's P3 and P4 on the delay chip and the monitor sampler, both on the bottom near
  heater elements.

## 1. The model change (thermal agent 1, done)

- **sim/thermal.py `CASES`:** each case carries its own `h_zone`, `h_rest` and `g_standoff` (W/K a hole). `assemble()`
  takes a case's `g_connector`, `g_standoff` and `g_sma` when it has them.
- **The covers' values**, all estimates, from mech/'s 1-D `h_eff()` (kept as `thermal.h_cover()`):

  | | ECP5, lab still | ECP5, flight | pod, lab still | pod, flight |
  |---|---:|---:|---:|---:|
  | h over the zone (W/m2 K, both faces' mean) | 3.17 | 4.30 | 3.20 (top 3.33, bottom 3.07) | 4.35 (4.58, 4.11) |
  | h outside the zone | 8 (open guards) | 30 | 9 (bare board) | 35 |
  | each hole | 0.08 W/K (six brass standoffs to the frame) | 0.08 | 0.04 W/K (two, to the Brain-1) | 0.04 |

  - The cross-section: board, the air gap (conduction plus radiation at e 0.9), PE foam (k 0.038), 1.6 mm PETG (k 0.20),
    the outside air (h 9 still, 35 prop wash). ECP5: roof 3 mm of foam over 8.8 mm of air, floor 6 mm over 2.4 mm. Pod
    (round eight): roof 3 mm over 8.8 mm, floor 6 mm over 2.0 mm.
  - Left out: air exchange (the gaskets and glands fitted), the side walls, 2-D spreading in the shell.
- **`thermal.SINGLE_H`:** the model of the 2026-11-25 acceptance (h 4 over the zone in every cover case), as per-case
  overrides. **Check:** under `--model single-h` both accepted layouts come out as accepted: ECP5 1.43 / 1.91 C, pod
  1.39 / 1.18 C; all 35 parts to 0.00 C, the group powers to under 0.001 W.
- **sim/thermal_layout.py:** `Plate` and `Model` build each case from its own values. `--model single-h`, `--robust
  LABEL ...` (the worst over variants; every rule holds in each), `--h-sens`, `--zone-h`, `--part-at`, `--lab-still`.
  `sensitivity_variants()` (used by `--show`) moves each h +-25 % and the cover's inputs.
- **firmware/tools/heater_design.py** solves on the model its layout file was saved with (files without one: single-h).

## 2. The accepted layouts on the cover's model (thermal agent 1)

ECP5: build/placement_thermal_cover.json (a frozen copy of build/pl_tap1.json, 09:54; no heater or sensor moved). Pod:
f953 as placed, build/placement_thermal_cover.json (10:26).

| | ECP5 | pod |
|---|---|---|
| nominal, still-air lab: prop wash / hot day | 2.30 / 2.62 C, 6.99 W, hottest part 84.6 C | 2.76 / 0.69 C, 7.48 W against its 7.2 W |
| regulates from .. to (air) | -1.4 .. 40.1 C | 1.8 .. 42.4 C within 7.2 W |
| worst with one h +-25 % | 5.00 C (flight zone h +25 %: loop 1 at its 2.5 W) | 9.99 C (flight zone h +25 %: every group at 2.0 W) |

## 3. Why no heater layout passes +-25 % on h: the heat balance (thermal agent 1)

The heaters' total with every loop at 65 C, negative allowed (layout-insensitive: heat in = heat out):

| | ECP5 lab / prop wash / hot day | pod lab / prop wash / hot day |
|---|---|---|
| nominal | 1.11 / 7.12 / 0.21 W | 1.96 / 7.17 / 1.17 W |
| flight zone h -25 % | - / 5.76 / **-0.35** | - / 5.93 / 0.68 |
| flight zone h +25 % | - / 8.46 / 0.75 | - / **8.35** / 1.71 |

- **ECP5: the hot day is bounded by the zone's own 3.74 W** (the PLL, the fan-outs, four NB7V52Ms, the delay chip U105,
  the REFCLK buffer U104, the monitor sampler U1403).
- **Pod: prop wash's budget binds.** 7.2 W is the 5 V supply's (1.78 A against SYZYGY's 2 A and F401), not the
  drivers'. 8.0 W declined. (Since raised to 7.5 W, 1.84 A, for the foam as drawn: 10.2.)
- **Rejected:** moving U104 and U1403 out of the ECP5's zone (57 ps and 36 ps of drift over the 30 C cold-end swing);
  a 68/70 C set point (the hottest part 87.9-90.7 C; the LMX2572, ADCLK944 and NB7V52M are 85 C parts); 1 oz inner
  copper on the ECP5 (hot day 1.2 C, but prop wash needs 10 W).

## 4. Decisions (coordinator, 2026-11-26)

1. **Calibrate in the lab with the fan on the cover** (sim/PATH_MODEL.md 10.4: one 120 mm fan, 5.5 +- 1 m/s). The
   model's lab case is `"lab, fan, cover"`: flight's h with 22 C air. `--lab-still` keeps the old case.
2. **Design for +-10 % on flight h and +-25 % on the lab's**, each cover's h measured at bring-up and the foam trimmed
   (section 6).
3. **Pod: thicker roof foam is the preferred fix for its budget;** F401 kept with a firmware cap (section 7.1).
4. **ECP5: uprate F1301** (thermal agent 2's finding; section 7.3), the firmware cap as the second line.
5. **The acceptance is timing** (thermal agent 2's recast, section 8): **P2f at or below 4.6 ps, worst over the
   variants, is the gate on both boards.** P3 and P4 are targets. P1 and P2 are reported, not gated, until the
   LMX2572's and NB7V52M's delay tempcos are measured (section 6, step 6). The +-1.6 C is retired as a gate.
6. **Keep the accepted layouts** (ECP5 pl_tap1's, pod f953) unless a timing search improves P3/P4 without worsening
   P2f. The pod's 6 mm roof foam if it also eases its 7.2 W budget at flight h +10 %.
7. **Pod: the heaters' total cap is 7.5 W** with the 9 mm roof foam as drawn (h 3.84; section 10.2), and the DNA's
   5 V load 1850 mA. Foam-core caps are kept as an available margin, not fitted.
8. **ECP5: the heaters re-placed to t2 #1** (build/pl_tap4.json; section 10.1).

## 5. The searches (results in build/thermal_cover/ and build/thermal_timing/)

| board | run | model | robust to | objective | best worst-case |
|---|---|---|---|---|---|
| ECP5 | s_nom | cover, still-air lab | nominal | C | 1.38 C, one hot-day group at -0.01 W (score 2.52) |
| ECP5 | s_rob | cover, still-air lab | lab and flight zone h +-25 % | C | 2.94 C, negative powers: infeasible |
| ECP5 | l3_rob | lab fan, floor foam 3 mm (h 4.79) | lab +-25 %, flight +-10 % | C | 2.34 C nominal, **2.65 C**; 3.60 / 7.37 / 0.44 W |
| ECP5 | l3b_rob | as l3, 20 kicks, 4 starts | as l3 | C | 1.98 C nominal, **2.49 C** (from l3_rob #2; 2604 s); hottest 84.9 C |
| ECP5 | t1 | as l3 | as l3 | **timing**, every path | stopped (P1/P2's bounds drove the score; not gated) |
| ECP5 | **t2** | as l3 | as l3 | **timing**, P2f/P3/P4 | **every path within budget**: P2f 3.47, P3 5.42, P4 1.26 ps (section 9) |
| ECP5 | t3 | the cover as built (h 4.30) | as l3 | timing, P2f/P3/P4 | 108-110 % (P2f 4.95 ps): the hot day's 0.05 W floor dominated at 4.30 |
| pod | s_nom | cover, still-air lab, 7.2 W | nominal | C | 3.32 C, every group at 1.8 W in prop wash |
| pod | g9_rob | lab fan, roof foam 9 mm (h 3.56) | lab +-25 %, flight +-10 % | C | 3.40 C nominal, **3.75 C**; 3.03 / 6.17 / 0.81 W |
| pod | g6_rob | roof foam 6 mm (h 3.83), 20 kicks | as g9 | C | stopped in its polish (9 mm decided; best start score 3.06) |
| pod | t1, t2 | roof foam 6 mm (h 3.83) | as g9 | timing | stopped: f953 already meets the gate and the target |

- The ECP5 never met +-1.6 C on both flight cases, even on the single-h model (1.8-1.9 C); the pod's f953 met it
  there (1.53 C) after seven rounds.
- The ECP5's limit: on the hot day its heaters fall to 0.2-0.4 W, so the zone's field is the parts' own; in the lab it
  is the parts' plus 3.6 W of heaters. Four groups of six elements can't make the difference uniform.

## 6. Bring-up: measure each cover's h, then trim the foam (thermal agent 1)

1. Fit the cover, the foam as built, the gaskets and glands; the board on its stand, the air at 22 +- 2 C.
2. Run the loops at 65 C. After 30 min of steady state, log the four groups' powers (HEATER_MW) and the air
   temperature: in still air (no drafts), then with the calibration fan (PATH_MODEL.md 10.4).
3. Fit h: `sim/thermal_layout.py --show <layout> --zone-h L,F` at a few h; pick the h whose total power matches each
   measurement. Near the design point dP/dh is about 0.85 W per W/m2 K at 22 C, still or fanned.
4. Flight's h is the fanned one (the same outside air), corrected by the anemometer if the fan was off its 5.5 m/s.
5. More than 10 % off the design's flight h: change the foam, from the 1-D options below.

| ECP5 roof foam (gap) | floor foam (gap) | lab still h | flight h |
|---|---|---:|---:|
| 3 mm (8.8) | 6 mm (2.4) | 3.17 | 4.30 (as built) |
| 1.5 mm (10.3) | 6 mm | 3.38 | 4.73 |
| 3 mm | 4.5 mm (3.9) | 3.27 | 4.49 |
| 3 mm | 3 mm (5.4) | 3.43 | 4.79 (l3's design point) |
| 1.5 mm | 3 mm | 3.64 | 5.21 |
| 6 mm (5.8) | 6 mm | 2.88 | 3.78 |

| pod roof foam (gap), floor 6 mm (2.0) | lab still h | flight h |
|---|---:|---:|
| 3 mm (8.8, round eight) | 3.20 | 4.35 |
| 6 mm (5.8) | 2.91 | 3.83 |
| 9 mm (2.8; cut round the cans' 3.15 mm, mech to check) | 2.74 | 3.56 |
| 9 mm as drawn (its cut-outs and the ten capped ports; mech/check_cover.py, cell by cell) | 2.88 | **3.84** (4.01 at e 0.9 everywhere) |
| 9 mm as drawn, foam-core caps (not fitted) | | about 3.74 |

- Stock: ECP5 roof 1.5 / 3 / 6 mm, floor 3 / 4.5 / 6 mm; pod roof 3 / 6 / 9 mm.

6. **Measure the two unpublished delay tempcos on the first board** (coordinator, 2026-11-26), which gate P1 and P2:
   the LMX2572's REF-to-RFout delay and the NB7V52M's clock-to-Q against temperature.
   - **The step:** hold the zone at 63, 65 and 67 C (SETPOINT; the loops settle in about 10 min), or warm one region
     with one group at a fixed power, and log each step's phase.
   - **The readback:** the transmit monitor and the injection fold (FRONTEND.md 1.5: the flip-flop against its sampler
     to 0.04-0.07 ps in 1 s) on the ECP5; on the pod the fold, and the chirp's phase at the jack against REF IN on a
     scope or VNA locked to the same reference. The four TMP117s and the TMP1075s give each part's temperature.
   - **What it gives:** ps/C for the PLL (today the LMX2594's 2.5) and the NB7V52M (today the 1.2 bound; its sibling
     0.09). Put them in sim/thermal_timing.py's TEMPCO, rerun it, and gate P1 and P2 if the budgets then hold.

## 7. The input paths against temperature, and their firmware caps

### 7.1 Pod: F401, the 5 V PTC (thermal agent 1; fault found and capped)

- **F401** (ASMD1206-200, +5V_SZG to +5V, on the tongue at (28.5, 2.6), outside the cover; U515, a TMP1075 at (28, 8),
  reads within about 1 C of it). Datasheets: datasheets/ASMD1206-200_JDTfuse.pdf and ASMD1206_JDTfuse_2026.pdf.

  | ambient (C) | -40 | -20 | 0 | 25 | 40 | 50 | 60 | 70 | 85 |
  |---|---|---|---|---|---|---|---|---|---|
  | hold (A) | 2.88 | 2.63 | 2.34 | 2.00 | 1.74 | 1.58 | 1.42 | 1.17 | 0.93 |

- **The fault:** a warm-up at the 7.2 W cap draws 1.78 A, over the hold above 37.7 C (the bench: F401 at 41.5-45.6 C;
  hot day 49 C). Steady regulation (0.6-0.8 A) is within it everywhere.
- **The cap (firmware, done):** v5 x (0.9 x I_hold(T_U515) - I_other): 7.3 W at 25 C, 5.77 W at 45 C, 5.05 W at 55 C,
  3.57 W at 70 C and above (config.h "F401", heater_fuse_cap_mw(), sensors_tmpx_c100()).
- **What it costs:** without the cover on the bench the zone stays below the set point (6.0 W allowed, 6.5 W needed).
- **With the 7.5 W cap (thermal agent 3):** a warm-up draws 1.84 A, over the hold above 34 C; this cap falls below 7.5 W
  above U515 21.8 C (7.3 W at 25 C). In the model (f953, h 3.84) U515 reads 13.1 C in prop wash (F401 11.6 C) in every
  flight-h variant: the cap there is 5 V x (0.9 x 2.16 - 0.34) = 8.0 W, so 7.5 W governs and the draw is 85 % of the
  hold. Lab fan: U515 38.8 C, 6.2 W allowed against 3.5-4.3 W needed; hot day 49.6 C, 5.4 W against 1.15 W.
- **Alternative, not adopted:** ASMD1206-260-6V (same footprint; 2.60 / 2.23 / 2.03 / 1.87 A at 25 / 40 / 50 / 60 C).

### 7.2 ECP5: no PTC; the regulators' limits have margin (thermal agent 1)

- TPS2121 limits over TJ -40 to 125 C: U1304 4.6-5.8 A against at most 2.86 A; U1311 2.86-3.81 A against 2.0 A.
- The LM76005 bucks: U1313's peak 2.75 A against a 4.5 A minimum.

### 7.3 ECP5: F1301, the drone input's fuse (thermal agent 2)

- **The part today:** Littelfuse 0466005.NRHF (466 Series, 1206 thin film, very fast-acting, 5 A, 32 V, one-shot), at
  (16.5, -60.5) under the XT30's + pin. Datasheet from LCSC: datasheets/0466005.NRHF_C57525.pdf (text in
  datasheets/txt/).
- **Its re-rating** (the figure, read off; the datasheet's example agrees: 70 C gives 0.75 x 0.80), on top of
  Littelfuse's 75 % for continuous use:

  | ambient (C) | -40 | -20 | 0 | 25 | 40 | 50 | 60 | 70 | 80 |
  |---|---|---|---|---|---|---|---|---|---|
  | % of rating | 115 | 112 | 107.5 | 100 | 94.5 | 90 | 85.5 | 80 | 75 |
  | continuous, 5 A part (A) | 4.31 | 4.20 | 4.03 | 3.75 | 3.54 | 3.38 | 3.21 | 3.00 | 2.81 |

- **Its temperature in the model** (accepted layout, the cover's h): lab with the fan 29 C, prop wash 7.5 C, hot day in
  flight 47 C; **parked in still 40 C air (the hottest case) 62 C**. U1413, 5.7 mm away, reads 1.7-3 C above it.
- **The finding:** the board alone at maximum load on a 2S pack at 6.0 V draws 2.65 A (docs/POWER_BUDGET.md: 15.9 W),
  and with a 9 W warm-up 4.50 A. Against 3.75 A at 25 C and 3.21 A at 62 C (continuous), F1301 is undersized for 2S
  whatever the heaters do. **Coordinator: uprate it (the primary fix); the firmware cap stays as the second line.**
  The replacement: section 7.4.
- **The firmware cap (done; config.h "F1301", heater.c heater_fuse_in_*, app.c fuse_limiter):**
  - The drone current (U1302, INA226 0x44) held at or below 0.7 x 0.75 x I_rated x K(T), T from U1413 (TMP1075 0x5D).
    With the 5 A part: 2.63 A at 25 C, 2.36 A at 50 C, 2.10 A at 70 C and above.
  - Each telemetry cycle: target = heater power now + (I_lim - 50 mA - I_in) x V_in x 0.85; down at once above I_lim,
    up with a 1 s time constant below I_lim - 100 mA, held between.
  - U1413 unreadable: the 70 C point. U1302 unreadable: 0.85 x 6.0 V x I_lim less +5V_BUCK's power.
  - Cost with the 5 A part on 2S at 6.0 V: in prop wash (U1413 near 9 C, I_lim 2.75 A) the heaters get about 5 W of
    the 7 W needed at POWER_BUDGET's 1.94 A board; at maximum board load none. From about 7.0 V at typical load, and
    on 3S and up always, it does not bind.
  - Tests: test_heater.c t_fuse_in (2S at 6.1 V in prop wash: held at 2706 mA under a 2749 mA limit, 7.15 W of heat at
    the sim's 1.6 A board; a 60 C fuse, a 0.4 A load step, U1413 and U1302 silent).
- **The drone-with-USB cap, now live** (config.h USB_ATTACHED_*, heater_usb_attached_cap_mw): (2.7 A - U411's +5V
  current) x 4.6 V, in place of the fixed 7 W (HEATER_DRONE_WITH_USB_MW), which assumed a 1.6 A board and at
  POWER_BUDGET's 1.94 A put 3.46 A on a 3 A source when the drone dropped.
  - 3.5 W at 1.94 A, 5.06 W at 1.6 A, 0 W above 2.7 A; U411 unreadable: no heat. The heaters are current sinks set at
    +5V_HEAT's 5 V, so 4.6 V leaves 8 % in hand.
  - In the sim the drone-loss step on VBUS is 2612-2676 mA at boards of 1.6-2.4 A. Test: test_power.c
    t_usb_attached_live.
  - sim/power_budget.py reads it, and docs/POWER_BUDGET.md and docs/INTERFACES.md (SOURCE_CAP_MW, HEATER_MAX_MW) say
    so; doc_check: 0 stale.

### 7.4 ECP5: the uprated F1301 (thermal agent 2; sent to the coordinator for the layout agent's swap)

**The rule (coordinator):** maximum board load plus a 9 W warm-up at 6.0 V (4.50 A) under 0.75 x the fuse's re-rated
rating at 62 C, with the XT30 and the harness within their ratings. On a 466-like curve (85 % at 62 C) that needs 7.1 A
of rating or more.

**The choice: Littelfuse 0437008.WR, LCSC C206954** (3110 at JLCPCB on 2026-11-26, Extended like the 466, about
$0.20). 437 Series, 1206 ceramic, fast-acting, 8 A, 32 V AC / 35 V DC, 50 A interrupting at 35 V DC, 8.0 mohm,
7.23 A2s, -55 to 150 C; datasheets/0437008.WR_C206954.pdf.

- **Its re-rating** (read off the figure; the datasheet's 75 C example, 0.85, agrees), on top of Littelfuse's 80 % for
  continuous use:

  | ambient (C) | -40 | -20 | 0 | 25 | 40 | 50 | 60 | 62 | 70 | 80 |
  |---|---|---|---|---|---|---|---|---|---|---|
  | % of rating | 125 | 116 | 108 | 100 | 95 | 92 | 89.4 | 88.9 | 87 | 84.7 |

- **Against the rule:** 0.75 x 8 A x 0.889 = 5.33 A at 62 C against 4.50 A: 1.19x (1.26x on Littelfuse's own 80 %).
  The 466 there: 3.2 A, 0.71x. The 7 A sibling (0437007.WR, C99542) passes by only 4 %.
- **The same pads:** its recommended land (1.00 x 1.80 mm, 1.50 mm gap) sits on F1301's Fuse_1206_3216Metric pads
  (1.25 x 1.75 mm at +-1.40 mm). No footprint change.
- **The XT30 and the harness:** XT30PW-M 15 A rated (UL1977), 30 A for 1 min; silicone leads 15 A or more at 18 AWG,
  20 A or more at 16 AWG. Both out-rate the fuse, which still protects them.
- **The INA226 shunt** (10 mohm, 1 W, 1206) takes 0.64 W at the fuse's 8 A; a 10 A fuse would put it at its 1 W, the
  reason for not going higher.
- **Inrush:** the LM74800-limited inrush is about 0.0008 A2s, nothing against any candidate's I2t.
- **Alternatives surveyed, all drop-ins** (datasheets saved): 0501010.WR1 (C207003, 10 A, 150 A at 32 V DC, the shunt
  at 1 W); 0458008.DR (C187562, the flattest curve, 96 % at 70 C, a taller body); 0440008.WR (C206974); AEM
  AF1206F8.00TM (C311032); JDT JFC1206-1800FS (C136353, 47k in stock, no continuous rule stated); Schurter 3413.0328.24
  (C3166443, 750 A at 32 V DC, the only one rated for a LiPo-class short, $0.70, time-lag); Bourns SF-1206F700-2 and
  Eaton CC12H7A (7 A). The 466 Series stops at 5 A.
- **The firmware cap, retuned as the second line** (config.h FUSE_IN_PART 437; the 466's table kept behind 466):
  0.7 x 0.75 x 8 A x K(T): 4.20 A at 25 C, 3.86 A at 50 C, 3.65 A at 70 C and above. It does not cut in the design case
  (prop wash at maximum load on 6.0 V draws 4.0 A against 4.4 A at U1413's 9 C), and binds only warm and heavy: at
  62 C a 9 W warm-up at maximum load on 6.0 V is held to about 5.5 W, where the zone needs almost none.
- **For the board agent:** F1301's value and LCSC code in gen/ (sch_power.py's "FUSE5A" and the BOM).

## 8. The acceptance in time (thermal agent 2)

The +-1.6 C stands for a timing-drift budget. `sim/thermal_timing.py` puts each layout back in time: each timing
part's delay tempco (ps/C) times its own lab-to-flight change from the forward solve (every case and model variant),
summed along each path the calibration relies on. Every tempco is used as a magnitude and every term adds: no part
publishes a sign for its bound, so nothing may cancel.

### 8.1 The tempcos

| part | ps/C | kind | source |
|---|---:|---|---|
| LTC6957-1 (U101, the reference squarer) | 0.15 | data sheet | datasheets/6957fb.pdf: dtPD/dT at FILTB = FILTA = H, the 10 MHz setting. **DNP from 2026-12-01** (the pod's RC3 and the ECP5: REF IN reaches the LMX2572's OSCin through bypass links, and the flight reference is 125 MHz), so this term leaves P1. Since 2026-12-09 `sim/thermal_timing.py` drops it under `DRONECHIRP_REV=rc3` (the consistency audit): on RC3's planned board (placement 9e) P1 is 4.67 / 7.46 ps nominal / worst, against 4.79 / 7.73 with the term (build/audit/therm_pb12_rc3.txt; build/rc3/gates/therm_pb12.txt); P2f, P3 and the level paths do not change. The LMX2572's own input buffer takes its place, inside its 2.5 ps/C sibling figure |
| LMX2572 (U102, the PLL) | 2.5 | sibling | unpublished; the LMX2594's REF-to-output 2.5 ps/C (sim/consigned_parts/lab_to_flight.py) |
| ADCLK944 (U103; the ECP5's second stage U1401) | 0.075 | data sheet | adclk944.pdf Table 2: 75 fs/C |
| NB7V52M (the transmit flip-flops, the GNSS samplers, the ECP5's monitor sampler U1403) | 1.2 | bound | nb7v52m.pdf Table 5: tPD 200 typ / 350 max over -40..85 C; its sibling NBSG53A publishes 0.09 |
| LMK1D1204 (U104, the REFCLK buffer) | 1.9 | bound | lmk1d1204.pdf 6.5: tPD 0.300-0.575 ns over -40..105 C and VDD |
| MC100EP196B (U105, the ECP5's delay line) | 4.6 | data sheet | mc100ep196b-d.pdf Table 11: SETMIN 2500 / 2700 ps at 25 / 85 C (3.3 ps/C), plus the D0 step's 11 / 15 ps at the eye's D of about 20 |
| four SAWs a lane (SAFFB1G56AC0F0A) | 1.4 | assumed | FRONTEND.md 2.8: 4 x 10 ns x 35 ppm/C |
| four LNAs a lane (BGA524N6) | 0.14 | assumed | FRONTEND.md 2.8: 0.035 ps/C each |
| the passive path (balun, band switches, the row, the attenuator) | 0.3 | model | PATH_MODEL.md 5: 0.116 deg/C at about 1.2 GHz, 95 % of the coefficient draws (row A, to 350 MHz: 0.58 ps/C but 0.07 deg/C) |

### 8.2 The paths and their budgets

FRONTEND.md states no thermal-drift budget (a line for it is proposed below). It states the terms at its +-0.92 C (1.4) and a timing budget against the
system's target: 12 ps RSS and **30 ps worst-case sum against the RTK target's 33-67 ps** (4.2, as it stood on
2026-11-26), so 3 ps of slack at
the lower edge. The pod's in-zone share there is 1.4 (front end) + 0.1 (passive) + 0.1 (fan-out) ps, with the fold;
the flip-flop against the sampler is 2.2 ps of thermal bound without it. Proposed budgets, lab to flight, worst case:

| path | what | terms | budget (proposed) | from |
|---|---|---|---:|---|
| **P2f** | **the chirp against the GNSS samples, the fold running** (the calibration in flight) | passive path, four SAWs, four LNAs, fan-out skew (ECP5: and U1401) | **4.6 ps** | FRONTEND 4.2's in-zone 1.6 ps plus its 3 ps of slack |
| P2 | the same without the fold | P2f's, plus the flip-flop and the sampler | 6.8 ps | P2f plus FRONTEND 1.4's 2.2 ps thermal bound |
| P1 | the chirp at the jack against REF IN (the GPSDO's time, no GNSS) | squarer, PLL, fan-out, flip-flop, passive path | 7.0 ps | the 2.6-7 ps (1.4-3.8 deg at 1.5 GHz) the design quotes (consigned_parts/README.md, JACOBS 2.3) |
| P3 | the data in the flip-flops' eye | (ECP5: delay chip,) REFCLK buffer, fan-out | a third of the margin: 7 ps (ECP5, +-21 ps at 5 Gb/s), 10.6 ps (pod, +-32 ps at 3.75 Gb/s: the as-laid window is 63 ps, `sim/serdes_eye.py` on RC2.1; this cell said 14.3 ps from +-43 ps, the cable-measured eye, until 2026-12-01) | the rest for the rails (power_paths.py: up to 27 %) and the FPGA's SerDes outside the zone |
| P4 | the ECP5's transmit monitor | U1403, U1401 | 1.5 ps | the monitor's own 1-2 ps |

- With GNSS (sampler A), P1's squarer, PLL and fan-out are common to the chirp and the samples and cancel; P1 matters
  only on the GPSDO's time alone. P2's flip-flop and sampler are what the fold measures (0.04-0.07 ps in 1 s).
- **The gate (coordinator, 2026-11-26): P2f <= 4.6 ps worst over the variants, both boards. P3 and P4 are targets;
  P1 and P2 are reported until the PLL's and NB7V52M's tempcos are measured.**
- **How 4.6 ps was derived:** FRONTEND.md 4.2 budgets the pod's in-zone terms at its +-0.92 C as 1.4 ps (the front
  end), 0.1 ps (the passive path; 1.0 ps with the jack, which is outside the zone and not the heaters' to hold) and
  0.1 ps (the fan-out): 1.6 ps. Its worst-case sum is 30 ps against the RTK target's 33 ps lower edge (1 cm; 4.2-4.3),
  3 ps of slack. Giving the zone that slack: 1.6 + 3.0 = 4.6 ps. P2's 6.8 ps adds FRONTEND 1.4's 2.2 ps thermal bound
  on the flip-flop against the sampler.
- **That slack is gone since the audit of 2026-12-28** (`sim/gnss_timing/timing_budget.py`; FRONTEND.md 4.2): with
  the GNSS antenna's filter at 35 ppm/C and the ionosphere's gradient over the baseline the clock's terms sum to
  38 ps (14 ps RSS), and with the lever arm from the GNSS antenna to the transmit antenna to 55 ps (22 ps RSS). The
  zone's own 1.6 ps has not changed. The gate stays at 4.6 ps as it was set: it is not derived again after the
  result, and it is a twelfth of the sum. Whether to keep, tighten or re-derive it is the owner's to decide;
  `sim/thermal_timing.py` still words P2f's basis as above.
- **A line proposed for docs/gnss_timing/FRONTEND.md 4.2** (shared; the coordinator pushes it): "The heated zone's
  lab-to-flight drift on the non-common path, with the fold running (P2f: the passive path, the four SAWs and four
  LNAs of the lane, the fan-out's skew), is held to 4.6 ps worst case over the cover's h variants: this table's
  1.6 ps of in-zone terms at +-0.92 C plus the 3 ps between the 30 ps worst-case sum and the 33 ps target. It is the
  thermal acceptance of both boards (docs/THERMAL.md 8; sim/thermal_timing.py)."
- Each path is computed for each channel and row (P1, P2) and each lane (lane 0 with channel A); the table gives the
  worst.

### 8.3 The accepted layouts and the best robust ones, in ps (lab fan; variants: lab zone h +-25 %, flight +-10 %)

| layout | model | P1 / 7.0 | P2f / 4.6 | P2 / 6.8 | P3 | P4 / 1.5 | worst C (35 parts) |
|---|---|---|---|---|---|---|---|
| ECP5 accepted (pl_tap1) | the cover as built (h 4.30) | 4.86 / 10.49 | **2.42 / 4.00** | 4.56 / 8.58 | 5.87 / 9.82 (of 7.0) | 2.07 / 3.05 | 2.30 / 2.62 C nominal |
| ECP5 accepted (pl_tap1) | floor foam 3 mm (h 4.79) | 5.08 / 10.91 | **2.53 / 3.81** | 4.58 / 8.71 | 7.11 / 11.23 (of 7.0) | 2.23 / 3.14 | group 1 at its 2.5 W in prop wash |
| ECP5 l3_rob | floor foam 3 mm (h 4.79) | 3.95 / 9.22 | **2.88 / 4.46** | 5.43 / 8.50 | 5.18 / 7.89 (of 7.0) | 2.67 / 3.44 | 2.34 / 2.65 |
| ECP5 l3b_rob | floor foam 3 mm (h 4.79) | 3.88 / 7.79 | 2.96 / **4.88** | 5.76 / 8.08 | 2.20 / 5.20 | 1.18 / 2.17 | 1.98 / 2.49 |
| pod f953 (accepted) | round eight (h 4.35) | 4.67 / 11.29 | **2.83 / 4.29** | 4.93 / 9.31 | 3.15 / 5.86 (of 14.3) | - | 2.37 / 2.01 |
| pod f953 | roof foam 6 mm (h 3.83) | 4.76 / 9.73 | **3.05 / 4.00** | 6.54 / 9.27 | 4.49 / 6.50 | - | |
| pod f953 | roof foam 9 mm (h 3.56) | 6.41 / 11.04 | **3.07 / 3.95** | 7.70 / 10.19 | 5.32 / 7.16 | - | 2.05 / 3.42 |
| pod g9_rob | roof foam 9 mm (h 3.56) | 8.76 / 10.57 | 6.00 / **6.67** | 11.96 / 13.70 | 4.30 / 5.19 | - | 3.40 / 3.75 |
| pod f953, 7.5 W | roof foam 9 mm as drawn (h 3.84) | 4.71 / 9.69 | **3.05 / 4.00** | 6.50 / 9.24 | 4.46 / 6.48 | - | 2.58 nominal |

(each cell: nominal / worst over the variants, ps; build/thermal_cover/timing_t1.json, timing_l3b.json,
timing_acc_479.json, timing_f953_foam.log, timing_f953_{356,383,435}.json; build/thermal3/t384_c75.json)

**The foams, on the accepted layouts** (heater power in prop wash, nominal / flight h +10 %; the gate P2f worst):

| board, foam | flight h | prop wash W | hot day | P2f worst | P3 worst |
|---|---:|---|---|---:|---:|
| ECP5, roof 3 / floor 6 mm (as built) | 4.30 | 6.99 / 7.48 of 9 (group 1 at 2.5 W at +10 %) | loops 1, 4 at 0 W at -10 % | 4.00 | 9.82 |
| ECP5, roof 3 / floor 3 mm | 4.79 | 7.54 / 8.02 (group 1 at 2.5 W nominal) | every loop regulates | 3.81 | 11.23 |
| pod, roof 3 mm (round eight) | 4.35 | **7.48 / 7.82 of 7.2** (groups 2, 3 at 2.0 W at +10 %) | loop 4 at 0 W | 4.29 | 5.86 |
| pod, roof 6 mm | 3.83 | **6.88 / 7.32 of 7.2** | loop 4 at 0 W at -10 % | 4.00 | 6.50 |
| pod, roof 9 mm | 3.56 | 6.56 / 6.98 | loop 4 at 0 W in every variant | 3.95 | 7.16 |
| pod, roof 9 mm as drawn | 3.84 | **6.89 / 7.34 of 7.5** (7.2 W: capped, P2f 5.12) | loop 4 at 0 W at -10 % | 4.00 | 6.48 |

- **ECP5: keep the cover as built.** The 3 mm floor foam helps the hot day but runs group 1 out of power in prop wash
  on this layout and moves the eye (P3) the wrong way; P2f passes either way.
- **Pod: 6 mm roof foam.** It takes prop wash from 7.48 to 6.88 W at nominal h (under the 7.2 W cap) and from 7.82 to
  7.32 W at +10 % (0.12 W over: the zone then sags a little, common mode); P2f 4.00 ps. 9 mm fits +10 % but loses
  loop 4 on the hot day in every variant.

- **P2f, the path the calibration relies on, holds at today's swing** on both accepted layouts, nominal and over the
  variants. The SAWs are its largest term (1.4 ps/C).
- **The degree objective can make time worse:** g9_rob, the best degree layout for 9 mm foam (3.75 C), takes P2f to
  6.7 ps where f953 on the same model holds 3.95 ps: it let lane 1's SAWs swing 3.4-3.75 C to win elsewhere. On the
  ECP5, l3b_rob's better 2.49 C takes P2f from l3_rob's 4.46 ps to 4.88 ps (lane 1's SAWs -2.5 C in prop wash).
- **What fails over the variants, and why:**
  - P1 and P2: the PLL's 2.5 ps/C (a sibling's figure) and the two NB7V52M bounds (1.2 ps/C; the sibling 0.09). A
    measured tempco would likely clear both.
  - P3 on the ECP5: the delay chip, 4.6 ps/C, on the bottom near heater elements (+1.3 to +1.5 C in prop wash).
  - P4 on the ECP5: the monitor sampler U1403, also on the bottom near heaters (+1.7 to +2.8 C in prop wash).

## 9. The timing-weighted search (thermal agent 2)

- **sim/thermal_layout.py --objective timing:** the timing parts become observation rows beside the 35 critical
  parts; the score's main term is 2 x the worst path's drift over its budget (every row, case and variant), with
  0.25 x the critical parts' worst C beside it (--c-weight); --paths picks the paths scored. Every other rule is as
  before (powers, loops, strings, 85 C). **Checked:** its numbers for t2's layouts equal thermal_timing.py's direct
  solve (P2f 3.47, P3 5.42, P4 1.26 ps both ways).
- **--groups 5** (a what-if, not run: the coordinator held it back unless P2f failed): a fifth group (R550-R554, Q505)
  and a fifth loop sensor (U514 on the ECP5, U516 on the pod: a TMP1075 on the monitors' bus). Neither pMCU has a free
  pin for a fifth PWM; on the ECP5 PA15 (PPS_3V3, which the FPGA also has) could become TIM2 CH1, with a TLV9061, a
  BCP56, a 1 ohm sense and five 2512s.
- Every run of thermal agent 2's was one core (OMP/OPENBLAS/MKL threads 1) on the frozen
  build/placement_thermal_cover.json, with a PID file; all have ended.

**Results (build/thermal_timing/; each verified by direct solve, `verify_t2_*`):**

| run | layout | model searched | P2f / P3 / P4 worst (ps) | worst C | on the cover as built (h 4.30): P2f / P3 / P4 |
|---|---|---|---|---|---|
| smoke | descent from l3_rob, nominal only | h 4.79 | 2.16 / 3.86 / 0.83 (nominal) | 1.61 | - |
| **t2** | **#1, from smoke** | h 4.79, robust | **3.47 / 5.42 / 1.26** | 3.26 | **3.46 / 5.98 / 1.40: every target met** |
| t2 | #3, from l3b_rob | h 4.79, robust | 3.06 / 4.96 / 1.32 | 3.64 | 3.00 / 4.50 / 1.41 |
| t3 | from the accepted | h 4.30, robust, 0.05 W floor | 4.95 / 7.52 / 1.62 | 3.03 | - |
| sensors only | the accepted heaters, the four sensors moved | h 4.30, robust | 4.21 / 10.29 / 2.99 | 2.95 | the lever alone does not reach P3/P4 |
| (accepted) | pl_tap1 as placed | | | 2.75 nominal | 4.00 / 9.82 / 3.05 |

- **What the timing search did:** moved heater elements away from the two bottom-side chips the targets hang on (the
  delay chip U105 at (40, 123.5) and the monitor sampler U1403 at (49.8, 100.5)), so their lab-to-flight changes fell
  from +1.27 / +1.71 C to under +-1.1 C; and it let parts no path weighs swing more (detector B -3.1 C, attenuator B
  -2.3 C, flip-flop A -1.8 C on the hot day). Those move the level, not the time: the PE43711 at 0.0038 dB/C is about
  0.009 dB; the NB7V52M's swing has only a min/max bound.
- **Sensor placement alone** (the accepted heaters held, the four TMP117s free) does not help: P3 and P4 need the heat
  moved off U105 and U1403, not the loops re-pointed.
- **t2 #1 on the cover as built:** 6.97 W in prop wash (7.47 W at flight h +10 %, of 9 W), hottest part 84.7 C, every
  loop regulating from -4.6 to 39.8 C air (the accepted: -1.4 to 40.1 C); loop 4 at 0 W on the hot day (the
  accepted's loops 1 and 4 reach 0 W at flight h -10 %). Figure: docs/images/ecp5/thermal/t2_layout1_asbuilt.png.

## 10. Proposals (thermal agent 2)

### 10.1 Layouts: the pod's f953 kept; the ECP5 re-placed to t2 #1 (pl_tap4)

- **ECP5 until pl_tap4: pl_tap1's heaters and sensors as placed** (build/placement_thermal_cover.json; no move). On the cover as
  built with the lab fan: 2.75 C worst over the 35 parts (prop wash 1.31, hot day 2.75 C), 6.99 W in prop wash, every
  loop regulating from -1.4 to 40.1 C air within 9 W. **P2f 2.42 / 4.00 ps (gate 4.6: pass)**, P3 5.87 / 9.82 ps
  (target 7.0), P4 2.07 / 3.05 ps (target 1.5).
- **Pod: f953 as placed** (build/placement_thermal_cover.json; coordinator: keep). With 9 mm of roof foam as drawn
  (h 3.84) and the lab fan: 6.89 W in prop wash, 7.34 W at flight h +10 % (the 7.5 W cap never binds in the variants);
  loop 4 at 0 W on the hot day at flight h -10 %. **P2f 3.05 / 4.00 ps (pass)**, P3 4.46 / 6.48 ps (target 14.3);
  every loop regulating from -4.3 to 41.0 C air within 7.5 W, hottest part 81.2 C. The pod's search was stopped: f953
  already meets the gate and the target.
- **ECP5, the option the rule allows: t2 #1** improves P3 and P4 and P2f together on the cover as built (P2f 4.00 ->
  3.46, P3 9.82 -> 5.98, P4 3.05 -> 1.40 ps: every target met). Its cost: **all 24 heater elements move** (the strings
  153-160 mm, under the 160 mm rule) and U505 / U506 by 3.6 / 3.2 mm; detector B and attenuator B swing about 3 C.
  The coordinator's call: keep pl_tap1 (gate met, targets missed) or re-place to t2 #1 (the table below; the layout
  agents own the placement, and the drive resistors follow their BCP56s, thermal_layout.place_followers). **Adopted:
  pl_tap4, below.**

  **t2 #1** (build/thermal_timing/t2.json layout 1; heaters on B.Cu, sensors on F.Cu; board frame, mm):

  | ref | group | kind | x | y | rot | ref | group | kind | x | y | rot |
  |---|---|---|---:|---:|---:|---|---|---|---:|---:|---:|
  | R507 | 1 | 2512 | 72.0 | 34.0 | 90 | R529 | 3 | 2512 | 10.0 | 131.0 | 90 |
  | R508 | 1 | 2512 | 65.0 | 30.0 | 0 | R530 | 3 | 2512 | 9.0 | 117.0 | 90 |
  | R509 | 1 | 2512 | 65.0 | 49.0 | 90 | R531 | 3 | 2512 | 30.0 | 113.0 | 0 |
  | R510 | 1 | 2512 | 5.0 | 49.0 | 0 | R532 | 3 | 2512 | 43.0 | 104.0 | 0 |
  | R511 | 1 | 2512 | 17.0 | 39.0 | 90 | R533 | 3 | 2512 | 43.0 | 82.0 | 0 |
  | Q501 | 1 | BCP56 | 65.0 | 36.0 | 0 | Q503 | 3 | BCP56 | 25.0 | 134.0 | 0 |
  | R518 | 2 | 2512 | 52.0 | 130.0 | 90 | R543 | 4 | 2512 | 8.0 | 39.0 | 0 |
  | R519 | 2 | 2512 | 45.0 | 134.0 | 0 | R544 | 4 | 2512 | 6.0 | 44.0 | 0 |
  | R520 | 2 | 2512 | 40.5 | 110.5 | 0 | R545 | 4 | 2512 | 11.0 | 64.0 | 90 |
  | R521 | 2 | 2512 | 41.0 | 48.0 | 90 | R546 | 4 | 2512 | 61.5 | 60.0 | 90 |
  | R522 | 2 | 2512 | 40.0 | 37.0 | 90 | R547 | 4 | 2512 | 54.5 | 56.0 | 0 |
  | Q502 | 2 | BCP56 | 72.0 | 121.0 | 0 | Q504 | 4 | BCP56 | 15.0 | 47.0 | 0 |

  Sensors (TMP117, F.Cu): U505 (75.0, 29.0), U506 (51.0, 127.0), U507 (10.0, 112.0), U508 (3.0, 37.0); the accepted
  has U505 at (77, 32), U506 at (48, 128), U507 and U508 where t2 #1 has them. If it is adopted, the gains are
  re-derived from its file (heater_design.py) and the firmware tests rerun.

- **ECP5: t2 #1 as placed, build/pl_tap4.json** (thermal agent 3's check). The layout helper's
  build/la7/heat/make_pl_tap4.py: pl_tap3 plus t2 #1's moves.
  - Q501 nudged +0.5 mm and R507 +0.25 mm in x, clear of the newer bottom parts.
  - The drive resistors R505/R515/R526/R527/R541 follow their BCP56s, and C510/C511 their sensors.
  - Frozen for the model as build/placement_thermal_tap4.json (md5 509b8e70...).
- **On the cover as built with the lab fan** (`THERMAL_PLACEMENT=build/placement_thermal_tap4.json
  sim/thermal_timing.py --show placed --cap-total 9.0`, build/thermal3/tap4_timing.json):
  - **P2f 2.07 / 3.49 ps (gate 4.6: pass)**;
  - **P3 3.19 / 6.07 ps (target 7.0: met)**;
  - **P4 0.38 / 1.41 ps (target 1.5: met)**;
  - P1 4.42 / 7.43 ps and P2 5.01 / 6.90 ps (reported).
  - Within 0.1 ps of t2 #1 on pl_tap1's other parts (3.46 / 5.98 / 1.40).
  - The delay chip's and the monitor sampler's prop-wash change: U105 +1.3 -> -0.2 C, U1403 +1.7 -> +0.3 C.
- **Power:** 6.96 W in prop wash, 7.46 W at flight h +10 % (of 9 W). Every loop regulates from -5.2 to 39.8 C air.
  - Loop 4 is at 0 W on the hot day; at flight h -10 % so are loops 1 and 3.
  - The closed loop holds the hot day within 0.1 C. F1301 and U1413 read as on pl_tap1 (29.3 / 7.5 / 47.1 C).
- **Temperatures:** 3.04 C worst over the 35 parts (prop wash 1.44, hot day 3.04 C).
  - The hottest part is the PLL: 84.7 C on the hot day, and 85.5 C in the lab at lab h -25 %.
  - t2 #1 itself gives the same 85.5 C there: it is the layout on h 4.30 (it was searched at 4.79), not the nudges.

### 10.2 The covers' foam

- **ECP5: as built** (roof 3 mm over 8.8 mm of air, floor 6 mm over 2.4 mm; flight h 4.30). Not the 3 mm floor
  (section 8.3).
- **Pod: roof foam 9 mm** (coordinator, decided: over 2.8 mm of air, cut round the cans and the tall parts; floor 6 mm
  over 2.0 mm as round eight; flight h 3.56 for the whole foam, lab still 2.74). 6 mm eased the budget (7.32 W at
  +10 %) but not under 7.2 W, and with the cap enforced (`thermal_timing.py --cap-total 7.2`: the groups scaled down
  together, as heater.c does) P2f became 4.96 ps, over the gate. Then trim at bring-up from the measured h (section 6).
- **The pod's foam as drawn (mech helper; thermal agent 3):** mech/foam_roof_9mm.dxf, cut 1.0 mm clear round the cans
  SH701/702 and SH801/802, the baluns T201/T301, J701/J801 and their nuts, the four roof MMCX test points and J403's
  port. mech/check_cover.py works the same 1-D stack in each 1 mm cell from the STLs (the cans' and jacks' metal tops at
  e 0.1): **flight h 3.84, lab still 2.88** (4.01 at e 0.9 everywhere). Of the 0.29 over 3.56: roof cut-outs +0.09,
  floor cut-outs +0.08, the ten capped ports +0.10, the parts' tops +0.02.
  - **f953 at 3.84** (`thermal_timing.py --show placed --zone-h 3.84,3.84 --cap-total CAP`, build/thermal3/):

    | flight h, total cap | prop wash nominal / +10 % (W) | P2f nominal / worst (ps) | P2f at flight h +10 % | P3 worst |
    |---|---|---|---|---|
    | 3.84, 7.2 W | 6.89 / 7.34, capped to 7.2 | 3.05 / **5.12 (fail)** | 5.12 | 6.48 |
    | **3.84, 7.5 W** | 6.89 / 7.34 | 3.05 / **4.00** | 3.29 | 6.48 |
    | 3.74 (foam-core caps), 7.5 W | 6.77 / 7.21 | 3.06 / 4.00 | 3.33 | 6.71 |
    | 3.74 (foam-core caps), 7.2 W | 6.77 / 7.21, 0.01 W short | 3.06 / 4.00 | 3.45 | 6.71 |
    | 4.01 (e 0.9 everywhere), 7.5 W | 7.09 / about 7.56, 0.06 W short | 3.00 / 4.00 | 3.91 | 6.12 |

    The worst P2f (4.00) is the lab zone h -25 % variant in prop wash, which no cap touches. Where the cap binds, every
    group is scaled down and the zone sags in common mode: about 1.3 ps of P2f for each 0.1 W short. **With 7.5 W the
    gate holds up to a nominal flight h of about 4.06** (4.04: P2f 4.35 ps, group 2 at its 2 W; 4.10: 5.21 ps).
  - **So the pod's HEATER_MAX is 7.5 W** (config.h HEATER_MAX_MW_DEFAULT and _LIMIT 7500; heater_design.py
    P_TOTAL_MAX 7.5). The 5 V at 7.5 W: 1.50 A of heater plus the pod's other 0.34 A (sim/budget.py) = **1.84 A** at
    5.0 V, 92 % of SYZYGY's 2 A a pod. The firmware turns mW into current at the measured 5 V, so the draw rises as the
    rail sags (1.92 A at 4.75 V); 2 A holds down to 4.52 V, and below that the groups' full scale (4 x 0.403 A) holds
    it to 1.95 A. The Brain-1's 5 V is 2.5 A shared with its USB +5V: 0.66 A left (nothing is planned on its USB). F401
    (section 7.1) allows 8.0 W in prop wash and governs from U515 21.8 C up. The DNA's max_5v_load is 1850 mA.
  - **Available margin, not fitted (coordinator: skip for now): foam-core caps** on the ten capped ports, about -0.10
    on h (3.74): prop wash at +10 % 7.34 -> 7.21 W, so 0.29 W in hand under 7.5 W instead of 0.16 W; P2f's worst is
    unchanged. At 7.2 W they alone would pass by 0.01 W. The mech helper's other levers: the floor cut by the 0.2 mm
    rule, -0.06 (not recommended: the BCP56s drive the heaters); a 6 + 3 mm laminate, -0.02.
  - Then trim at bring-up from the measured h (section 6).

### 10.3 Firmware

- **ECP5:** F1301's cap retuned to the 0437008.WR (config.h FUSE_IN_PART 437) and the live USB-attached cap (section
  7.3-7.4).
- **Gains re-derived on the cover's model** (firmware/tools/heater_design.py now reads build/thermal_layout_ecp5_cover.json
  and the pod's build/thermal_layout_revb_cover.json (9 mm as drawn, h 3.84, 7.5 W), written by `sim/thermal_layout.py --show placed --json`, which now
  records its model and frozen placement). The layouts are unchanged; the h moves the gains by about 1 %:

  | | Kp (mW/C), loops 1-4 | Ki (mW/(C s)) | was (single-h model) |
  |---|---|---|---|
  | ECP5 (t2 #1 as placed in pl_tap4, cover as built, lab fan) | 719.6, 773.7, 629.3, 628.7 | 11.92, 15.67, 11.10, 10.82 | Kp 882.1, 681.3, 651.7, 723.0 (pl_tap1's heaters on the cover: 892.6, 676.1, 648.8, 723.1) |
  | pod (9 mm roof foam as drawn, h 3.84, 7.5 W, lab fan) | 605.4, 603.7, 632.8, 301.2 | 12.61, 9.33, 10.73, 3.58 | Kp 600.8, 610.8, 633.2, 297.6 (h 3.56, 7.2 W: 613.9, 592.5, 632.1, 308.0) |

- The ECP5's gains moved with pl_tap4 (loop 1's Kp -19 %, loop 2's +14 %, loop 4's -13 %): its loops now sit 3-6 mm
  from their nearest heater (dead times 2.3-5.1 s).
- make gen, make check-gen, make test (thermal agent 3): ECP5 10,624 checks (one fewer: on the hot day loop 4 now
  idles at 0 W, so the "zone ok" check there is skipped), pod 16,241 checks (at 7.5 W), 0 failures; ARM builds
  31.5 kB and 29.7 kB. In prop wash a 10 C colder day cannot be held: the closed loop then holds 7.50 W in
  all, as test_heater.c expects.

### 10.4 The acceptance numbers

| | gate / targets (ps) | ECP5 pl_tap4 (t2 #1), cover as built | pod f953, 9 mm roof foam as drawn (h 3.84), 7.5 W |
|---|---|---|---|
| P2f, worst over the variants | **<= 4.6** | **3.49** (pl_tap1: 4.00) | **4.00** |
| P2f, nominal | | 2.07 | 3.05 |
| P3 (eye) | target 7.0 / 14.3 | 6.07 (nominal 3.19; pl_tap1 9.82) | 6.48 (nominal 4.46) |
| P4 (monitor) | target 1.5 | 1.41 (nominal 0.38; pl_tap1 3.05) | - |
| P1, P2 (reported) | 7.0, 6.8 | 7.43, 6.90 | 9.69, 9.24 |
| worst over the 35 parts, nominal (C) | (no longer a gate) | 3.04 (prop wash 1.44, hot day 3.04) | 2.58 (prop wash 2.19, hot day 2.58) |

## Coordinator decisions, 2026-11-26 (after thermal agent 3)

- **Pod:** HEATER_MAX 7.5 W, with 9 mm roof foam as drawn (flight h 3.84). P2f 4.00 ps worst; the gate holds to a
  nominal flight h of about 4.06. Foam-core caps are spare margin, not fitted.
- **ECP5:** t2 #1 heater layout adopted as pl_tap4 (P2f 3.49, P3 6.07, P4 1.41 ps worst). Gains re-derived from the
  frozen copy build/placement_thermal_tap4.json. If pl_tap4 changes, redo the gains by hand: check-gen won't flag it.
- **The ECP5 PLL corner case is accepted with a procedure bound.** The LMX2572 reaches 85.5 C (0.5 C over its 85 C
  rating) only in the lab case at lab h -25 %. The lab-fan procedure's check (lab heater power within ±15 % of the model)
  keeps the lab h well inside that corner. If the check shows lab heater power more than 15 % below the model (too little
  airflow), raise the fan speed before running.

## 11. The heater pass transistors' junctions, RC2.1 (Pod fix agent 7, 2026-11-27)

A late release gate (the Pod release agent, build/podrel/heater/; DroneChirp-ECP5's THERMAL.md 11.1-11.2 method) found
that RC2's Q501-Q504 (BCP56, loop n's pass transistor: TLV9064 U501, 1 ohm emitter sense, 0.40 A full scale, five 2 ohm
2512s) ran too hot at their worst linear point and lacked base drive. RC2.1 fixes the drive and pours copper under
each collector. For Q501 the coordinator knowingly accepts a corner past the 125 C margin.

**The method** (standing tools in tools/podfix/: heater_tj.sh, heater_tj_dump.py, heater_tj_plate.py, heater_tj.py).
- Tj is the board under the transistor plus P x theta.
- **The board under it** is sim/thermal_layout's plate as the P2f gate runs it: placed, zone h 3.84, the nominal h and
  the cover's four variants, the board's own measured bridges. The max over the Q's 5 x 5 mm patch is taken.
  - Steady: each case's solved powers, the transistor at its share.
  - The hot-day bound: one group held at the worst linear point I* = V / (2 x 11 ohm), the others as solved:
    - 0.227 A, 0.568 W in the BCP56 at 5.0 V;
    - 0.250 A, 0.688 W at 5.5 V, the SYZYGY +5V's tolerance limit.
    A closed loop does not sit there on a hot day (it needs 0.02-0.18 W), so this is a conservative corner.
- **theta** = Rth(j-sp) 16 K/W (Nexperia BCP56 rev 9) plus the tab's path into the planes.
  - That path comes from a three-sheet model of the board's own collector copper on B.Cu (its pads, tracks and pours,
    on a 0.1 mm grid), less the plate's own rise over the patch.
  - k(FR4) 0.30 W/(m K) is the gate; 0.54, which also stands in for the fringing the model leaves out, is shown in
    brackets.
- **The gate:** Tj <= 125 C in the 5.5 V hot-day bound at k 0.30. This single line is RC2.1's, as released. RC3's gate has
  two lines, steady 125 C and the fault bound 150 C, with the BUK98150-55A/CUF (section 15).

**RC2.1's copper:** B.Cu collector pours (tools/podfix/heater_pours.py; docs/LAYOUT.md, RC2.1's recipe).

| | collector pour | theta, K/W | steady | bound 5.0 V | bound 5.5 V | RC2 as laid: theta; steady / 5.0 / 5.5 V |
|---|---|---:|---:|---:|---:|---|
| Q501 | 46 mm2, carved 0.4 mm off lane 1's fast copper | 59.8 (46.5) | 114.3 (106.9) | **125.8 (118.3)** | **136.9 (127.7)** | 97.8; 135.8 / 147.4 / 163.0 |
| Q502 | 121 mm2, x 31.2-43.0, y 130.3-140.6 | 32.7 (27.9) | 84.7 (82.1) | 98.4 (95.7) | 106.6 (103.3) | 106.2; 124.3 / 140.2 / 157.2 |
| Q503 | 70 mm2, x 55.9-63.4, y 131.0-140.6 | 41.9 (34.2) | 92.9 (88.5) | 101.2 (96.9) | 110.7 (105.4) | 97.7; 124.5 / 132.9 / 149.1 |
| Q504 | 75 mm2, y 111.4-120.4 | 38.2 (31.5) | 93.3 (89.5) | 104.3 (100.5) | 113.1 (108.5) | 102.1; 129.3 / 140.6 / 157.1 |

- Tj in C, k 0.30 (k 0.54). The RC2 column is heater_tj.py on RC2's own copper. It agrees with the Pod release agent's
  q_local.py to within 3 K/W; the rest of the difference is that it also counts R507.1's pad on Q501's collector.
- **Q502-Q504 pass with 12-18 C to spare.**
- **Q501 knowingly exceeds the 125 C margin in the hot-day bounds:** 136.9 C at 5.5 V and 125.8 C at 5.0 V
  (127.7 and 118.3 at k 0.54). It is 114 C steady and stays inside the BCP56's 150 C maximum.
  - **Why it can't do better in place.** Its tab sits in lane 1's GNSS window, ringed within 0.2-1 mm by the lane's
    fast vias and their antipads (RX1, TX1, LOOP1, INJ1, P2C_CLK, CLK_Q2P, U103-Q2_N), R505 and their return vias.
    - The coordinator asked for the pour to keep 0.4 mm off all fast copper and antipads, which leaves 46 mm2. It
      needs theta <= 42.6 K/W, about 90 mm2 of compact copper.
    - Without that 0.4 mm rule the fill reached 39 mm2 closer to the tab: 134 C / 123.5 C.
  - **The relocation studied (option a).** The free B.Cu east of R508 (Q501 at (74.25, 42.0), rot 180) would give
    122.3 C with about 135 mm2. But:
    - the collector has no path from R507.1, which is boxed in by TX1, HEAT1_I's trunk, P2C_CLK_N and In2's
      +2V5_CML stem;
    - the base has no path from its route's end at (56.5, 66.8), walled by In2's +2V5_CML band and In3's north-south
      lines;
    - the heat moved there takes P2f to 4.32 ps (94 % of 4.6) and puts loop 2 at its limit in prop wash.
    - build/podfix/rc21/study_a, study_b, a1b.
  - **A collector ballast resistor does not fit.** Group 1 needs 1.816-1.860 W in prop wash, so a ballast of at most
    about 1.6 ohm. That leaves P* >= 0.60 W at 5.5 V, and >= 129 C in place.
  - **The coordinator's decision (2026-11-27): accepted for RC2.1.**
    - The physical worst, steady, is 114 C.
    - The 5.5 V bound combines the supply's tolerance limit, the hot-day plate and a loop held at I*. It may not be
      physical, and it is still 13 C under the maximum.
    - No firmware band-avoidance: it would add a power ripple in a timing-critical zone.
    - RC3 re-sites Q501 in gen/ with the Tj gate as a thermal_layout constraint (mfg/release_blockers.md, "Known
      for RC3").
    - The first boards check the model with a thermocouple (docs/BRINGUP.md).
- **Base drive.** R_B is 47 ohm, not 100 (R504/R515/R526/R540).
  - At hFE 25 and 0.40 A (Ib 16 mA) the TLV9064 on +3V3 must reach 0.40 + 1.0-1.1 + 16 mA x 52 ohm = 2.23-2.33 V,
    against about 2.7-2.9 V available. With 100 ohm it was 3.08-3.18 V.
  - The loop's phase margin is 50-72 deg (59-72 with 100 ohm), with no peaking (tools/podfix/heater_loop.py, the ECP5's
    model on the pod's 10 ohm string).
  - **The same loop in ngspice** (simulation agent S5, 2026-12-01; `sim/spice/heater_loop_pod.cir`, run by
    `sim/spice/heater_loop_spice.py`; build/spice/heater_loop_spice_pod.json). The op-amp is TI's
    own model (the TLV9062 PSpice model rev E); the BCP56 is a **stand-in** written from Nexperia's data sheet
    (`sim/spice/standin_models.lib`; Nexperia's model is in docs/TO_FETCH.md).
    - 14 points (10 mA-0.40 A, hFE 110 and 25, +5V 4.75-5.25 V, +3V3 3.2-3.3 V): phase margin **53.6-79.3 deg**,
      crossover 3.3-5.1 MHz, gain margin 19.5-21 dB, no peaking, no overshoot on a 10 mV step (2.4-8.1 us rise).
    - The nodal model at the same device points gives 48.4-75.3 deg: ngspice has 3.5-5.2 deg more, all of it the
      op-amp (TI's model is 72.5 deg as a follower; the nodal model assumes 55-60). With TI's gain and output
      impedance in the nodal model the two agree to 0.4 deg. The 50-72 deg above stands as the cautious figure.
    - Base drive at 0.40 A: the op-amp's output sits at 1.40 V (hFE 110) or 2.00 V (hFE 25, 15 mA). TI's model
      reaches 3.06 V at 17 mA and 2.93 V at 24 mA on 3.3 V, more than the 2.7-2.9 V estimated above.
    - **Not checked: the full-scale corner at a low +5V.** At 0.40 A the string and sense take 4.40 V, leaving 0.60 V
      of VCE at 5.00 V and 0.35 V at 4.75 V, under Nexperia's VCEsat limit (0.5 V at 0.5 A and 50 mA of base). The
      stand-in has no quasi-saturation terms and regulates there on 4-15 mA of base, which a real BCP56 may not.
      Needs Nexperia's model, or the bench: at +5V under about 4.9 V the loop may fall short of 0.40 A and drive
      the op-amp to its current limit.
- **The timing gates are unchanged:** the pours lie off every slot bridge. RC2.1's measured bridges equal RC2's, so P2f
  is 3.42 ps worst and 2.46 nominal (build/podfix/rc21/thermal/).

### 11.5 RC3's heater groups at the low supply corner, and the pass device (simulation agent S6, 2026-12-01)

sim/PATH_MODEL.md 11.17 has the method, every source and the tables; sim/spice/heater_headroom.py and heater_pm.py;
results in build/s6/heater/. Computed, nothing measured.

- **At SYZYGY's floor (5 V pin 4.50 V; F401, R497 and copper take it to 4.30 V at the strings' top) the 5 V groups
  are short of headroom, not of gate drive:** 0.50 A through 7.5 + 1 ohm needs 4.25-4.35 V. As first planned (BSP295,
  1 ohm sense, ladders drawn for 0.50 A at 3.3 V) each 5 V group gives 0.456-0.467 A and 1.97-2.01 W; the 3.3 V group
  (T1's 5 x 0.56 + 0.5 ohm, 3.135 V pin) 0.700 A and 2.18 W, held there by its set point's ceiling (+3V3 about 3.08 V
  at the corner caps a ladder drawn at 3.3 V to 93 %). All four 8.09-8.21 W against 9.98 W at nominal supply.
- **Adopted (the coordinator, 2026-12-01, after the checks below):** BUK98150-55A/CUF for Q501-Q504 (C458219, the same
  SOT-223 pads; Rth(j-sp) 15 K/W max against the BSP295's 25); 0.5 ohm sense on the three 5 V groups; every ladder's
  full scale at design x 3.3/3.0 (bottom resistor 3.09 k on the 5 V groups, 4.87 k on the 3.3 V group), the firmware
  capping each group at its design current. Then at the corner: 0.500 A and 2.15 W a 5 V group (string 1.88-1.92,
  sense 0.13, FET 0.10-0.14 W), 0.750 A and 2.34 W the 3.3 V group: 8.79 W in all. Even at 0.50 A a 5 V group gets
  only 0.50 x 4.30 = 2.15 W: 2.5 W is a 5.0 V figure.
- **The checks:** the worst linear points (0.344 A at 2.75 V, 0.95 W on a 5 V group; 0.525 A at 1.73 V, 0.91 W on the
  3.3 V group) are 2.7-2.9 x inside the BUK98150's DC SOA derated to Tsp about 110 C, and 8-13 x below its ZTC point
  (4.2 A), with an electrothermal loop gain of 0.17-0.48 (stable). Phase margin at R_G 220 ohm: 72.5-76.6 deg in
  ngspice, 49.5-51.7 deg at worst in the cautious nodal sweep (need 45).
- **For the Tj gate (T2):** the 0.5 ohm sense raises a 5 V group's worst linear point from 0.89 to 0.95 W; at 15 K/W the
  junction is still about 7 K cooler than the BSP295's.
- **Bring-up:** Port B's 5 V at J1.2 with the heaters at 1.84 A replaces the 4.50 V floor (sent to Pod release agent 2
  for docs/BRINGUP.md).

## 12. Level in the gate, the thermometers under the flip-flops, and RC3's heater re-rank (Thermal agents T1 and T2, 2026-12-01)

Plate model throughout; nothing here is measured. Files: build/thermal_t1/ (T1) and build/thermal_t2/ (T2).

**The level paths** (`sim/thermal_timing.py --level`; [SIMULATION_PLAN.md](SIMULATION_PLAN.md) 5, "Level in the thermal
gate"), lab to flight, worst over the cover's h variants:
- **Ls**, the flip-flop's swing at its sibling's coefficient with every other coefficient published: gated at 0.030 dB,
  target 0.013 dB;
- **LM**, the level monitor's own drift: target 0.0043 dB (10^-3 in power);
- **L**, the swing at its data-sheet bound: reported, not gated, until board 1 measures the swing's tempco;
- **Lc**, the swing corrected by a thermometer under each flip-flop: reported.

`tools/podfix/thermal_gate.sh BOARD OUTDIR` runs P2f and Ls on a routed board with its own bridges.

**RC2.1 as laid** (five 2 ohm a string, 0.40 A): P2f 2.46 / 3.42 ps, P3 4.73 / 6.74 ps (nominal / worst); Ls 0.029 dB,
LM 0.008 dB, L 0.137 dB (build/thermal_t1/level_rc21.log, pl9_checks.txt).

**A thermometer under each transmit flip-flop** (RC3 item 4: an 0402 NTC on the bottom, read by the new converter).
Directly under the chip it corrects the swing's drift to 0.005 dB or less, from 0.08-0.12 dB at the bound. Three
millimetres away on the top face can leave a third of the term; the nearest existing thermometer is no better than none.
Its tracking error, lab to flight, against its offset from the chip's centre (pl9_checks.txt; nominal / worst):

| offset | channel A (U201) | channel B (U301) |
|---|---|---|
| 1.16 mm west / east | 0.020 / 0.026 C; 0.015 / 0.021 C | 0.162 / 0.187 C; 0.146 / 0.168 C |
| 1.16 mm north / south | 0.175 / 0.251 C; 0.159 / 0.229 C | 0.128 / 0.171 C; 0.117 / 0.159 C |
| 2.0 mm, the worst side | 0.369 / 0.526 C (north) | 0.343 / 0.396 C (west) |

**The rule (RC3_PLAN row 4):** within 1.2 mm of the chip's centre, on the east-west axis for U201; both pads clear of the
chip's ground via; no heater trunk and no +2V5_CML feed under the 3 mm square below either flip-flop.

**RC3's 1.5 ohm strings at RC2.1's places fail the level gate:** Ls 0.032 dB against 0.030
(build/thermal_t1/v_rc21_1r5_c75.log). So RC3 gets its own heater and sensor positions.

**The re-rank** (T1's build/thermal_t1/rerank.py: the best single move at a time, a heater element or a loop sensor,
scored on P2f, P3, L, Ls and LM, with the timing paths as walls; RC2.1's outline and zone, its measured bridges, zone h
3.84, the 1.5 ohm strings at 2.5 W a group and 7.5 W in all). Three runs of 24 steps:
- g_rc3: every element free;
- g_rc3_qa and g_rc3_qb: Q501 put at (72.0, 46.5) or (69.5, 48.0) first, then only resistors and sensors.

Each final layout through the gate (`build/thermal_t1/tt_1r5.py --level --gate`; build/thermal_t2/v_*.log):

| layout | P2f, ps (gate 4.6) | P3, ps (target 10.6) | Ls, dB (gate 0.030; target 0.013) | LM, dB (target 0.0043) | L, dB (reported) |
|---|---:|---:|---:|---:|---:|
| **A**: g_rc3.json layout 24 (**RC3's**; Pod layout agent 10) | 4.08 | 4.05 | 0.0151 | 0.0019 | 0.0786 |
| B: g_rc3_qb.json layout 24 (the fallback: only Q501 moves) | 4.48 | 3.68 | 0.0172 | 0.0022 | 0.0821 |
| g_rc3_qa.json layout 24 | 4.60 | 3.70 | 0.0172 | 0.0034 | 0.0644 |

B keeps Q502-Q504 where they are but leaves 0.12 ps of P2f for placement error, so A is RC3's. Ls's 0.013 dB target is
not reached by any re-rank; LM's is.

**Layout A** (the thermal model's frame, which is build/placement.json's: the board's corner at (0, 0), y along its
155.5 mm; every heater part on B.Cu; a group's string resistors are interchangeable):

| group | string resistors (x, y, rotation) | pass device | loop sensor |
|---|---|---|---|
| 1 (on 3.3 V) | (67.0, 39.0) 90; (66.0, 30.0) 0; (62.5, 39.0) 90; (62.5, 48.0) 90; (38.5, 45.0) 90 | Q501 (70.0, 47.5) 0 | U505 (77.5, 36.0) |
| 2 | (19.5, 138.0) 0; (17.5, 126.5) 90; (41.5, 116.5) 90; (36.0, 109.5) 90; (38.5, 37.0) 90 | Q502 (29.0, 134.0) 0 | U506 (28.0, 116.0) |
| 3 | (71.0, 132.0) 90; (72.0, 124.0) 90; (52.0, 114.0) 0; (45.0, 93.0) 90; (38.5, 88.5) 0 | Q503 (60.5, 131.5) 90 | U507 (56.0, 118.0) |
| 4 | (11.0, 47.0) 0; (17.5, 49.0) 90; (15.0, 42.5) 0; (13.0, 33.5) 90; (17.5, 36.0) 90 | Q504 (5.5, 56.5) 0 | U508 (4.0, 41.0) |

Q501 leaves lane 1's GNSS window for the site T1 found; Q504 moves from (5.0, 118.5) to the west edge beside its own
string, where Pod layout agent 10 has room for a 120 mm2 drain pour (x 0.5-8.0, y 47-63, 1 mm off L290 and R290).

**Tolerance** (build/thermal_t2/tol_pod.py and tol_pod_all.py: one part shifted 1, 2 and 3 mm in x and in y, every case
and variant):
- every string resistor: +-2 mm (at +-3 mm P2f is 4.24 ps at most and Ls 0.0186 dB);
- Q502, Q503, U506, U507: +-2 mm;
- four parts are tight one way, where P2f rises fast:
  - Q501: x 68.0-70.5, y 47.0-49.5 (2 mm east gives 4.56 ps; 2 mm south 4.46);
  - Q504: x 4.5-7.5, y 56.0-58.5 (2 mm south gives 4.47);
  - U505: x 75.5-79.5, y 34.0-36.5 (2 mm north gives 4.56);
  - U508: x 2.0-6.0, y 39.0-41.5 (1 mm north gives 4.36, 2 mm 4.65);
- **why only 0.5 mm the bad way:** all four 1 mm their bad way at once give P2f 4.79 ps; at 0.5 mm they stay under 4.6.
- `tools/podfix/thermal_gate.sh` on the planned board checks the combination as laid.

**RC3 in the model:** `DRONECHIRP_REV=rc3` (gen/rev.py's switch) now gives sim/thermal.py and sim/thermal_layout.py the
1.5 ohm strings (R_STRING 7.5 ohm, 0.50 A, 2.5 W a group); without it they are RC2.1's, unchanged.
- **Not modelled:** group 1's own split. Its 3.3 V string (five 0.56 ohm with a 0.5 ohm sense) puts about 46 % of a
  1.8 W group's heat in its resistors, where a 5 V string puts 54 %: about 0.14 W moves from R507-R511 to Q501. That is
  inside the boxes above.
- **The cold end:** layout A's cold end at the nominal supply is 63.0 C above the air, against 67.2 C for RC2.1's
  places with RC3's strings: the re-rank spends 4 C of cold-end window on level (section 14).
- **The cover's props** (the bending-mode helper, 2026-12-01; mech/README.md "Bending modes (B7)"): their foam cut-outs
  raise the flight h from 3.84 to 3.86 W/m2 K and leak 30 mW. The runs above use 3.84; the change is inside every
  margin quoted here.

## 13. In time: warm-up, take-off, and the wait before a map (Thermal agent T1, 2026-12-01)

`sim/thermal_transient.py`: the plate with the board's heat capacity (4.0 kJ/m2 K, assumed), the cover's and the
carrier's lag (180 s, assumed), the firmware's PI loops and its cap, on RC2.1 as laid. Runs in build/thermal_t1/
(transient_rc21*.log, warmup_rc21_t65/t70.log, csv_rc21/, transit_lc_rc21_t65/t68.log). Hover to transit is taken as
30 % more outside convection (assumed).

| After | "Ready to map", typically | Plan for (10^-3) | Plan for (10^-4) |
|---|---|---|---|
| Heaters on from cold, on the ground, 0 C | 12 min | 15 min | 25 min |
| Take-off, a cold or mild day | 7 min | 5 min at least; 7 is safer | 10 min |
| Take-off, a hot day (40 C) | 10 min | 10 min | 15 min |
| Hover to transit, or back | 3.5-5.5 min | 5 min | 6 min |

- **The +-0.2 C band is not enough.** After a cold take-off the loops are back inside it in 4 minutes, but the level
  takes 5 minutes to come within 10^-3 and 10 minutes for 10^-4: the cover and the carrier still drift.
- **"Ready to map"** (the firmware's HEAT_STATE[3]): all four loops inside +-0.2 C for the whole window, no loop at a
  floor or limit, and the heaters' total (averaged over 10 s) changed by under 30 mW over the last 120 s. In every case
  modelled it marks the level within 10^-3 of its end value. Grade 2 (3 x 10^-4): 18 mW over 180 s; grade 3 (10^-4):
  grade 2 held another 180 s.
- **Within a map,** at the rule's set point (section 14), a hover-to-transit change shifts the level 0.001-0.004 dB.
  At a fixed 65 C on a 40 C day it shifts Ls by 0.010 dB, because a loop sits at its floor: the reason the set point is
  chosen per campaign.
- **From cold** at 0 C in still air the loops reach the band in 7 min at 65 C and 8.3 min at 70 C; the firmware's
  warm-up timeout is 20 min.
- **The bench step** (step 8.7 in docs/BRINGUP.md; transient_rc21_lab22.log, ground to hover at 22 C): the loops back
  inside 0.2 C at 272 s, the fold within 0.46 ps by 146 s, the level within 0.0013 dB by 274 s.
- **On the ground on a hot day,** in still 40 C air, no set point regulates: the zone's own parts hold it above any of
  them with every heater at 0 W, and the loop sensors read up to 74 C. Parked and powered in still air near 51 C or
  above, a loop sensor reaches the 85 C over-temperature level with no heater on. So: pre-condition with the props
  turning or a fan on the cover, keep the board shaded (sun on the cover is not modelled), and do not park it powered
  in still hot air ([CAMPAIGN.md](CAMPAIGN.md) 4).

## 14. The set point per campaign (Thermal agent T1; DECISIONS A12; the low supply, Thermal agent T2; 2026-12-01)

`sim/thermal_window.py` finds, per convection state, the range of D = set point - air over which every loop regulates:
above D_min every loop needs some heat, below D_max every group and the total stay under their limits (with headroom:
each loop 0.05 W to 95 % of its group's limit, the total under 95 % of the cap).

**RC2.1** (build/thermal_t1/window_rc21.txt): in flight (hover and transit, h -10 % to +10 %) D 26.8-60.5 C; in the
lab with the fan (h -25 % to +25 %) D 31.4-58.7 C.

**The rule** (the coordinator, 2026-12-01, after the low-supply windows below; [CAMPAIGN.md](CAMPAIGN.md) 1-2 has the
tables):
- the pod's RC3 and the ECP5: set point = flight air + 55 C, held between 25 and 65 C; the pod's RC2.1: flight air +
  its own offset, +48 C until bring-up step 3.6 measures +5V under heater load, then the cold end at that +5V less
  2 C (+48 to +58 C); every board above 36 C air: flight air + 29 C, up to 70 C. T1's first rule was +58 C for both
  boards; at the supplies' low corners it left loops at their limit;
- the firmware takes 25.00-70.00 C; 70 C is set by the 85 C-rated passives with no dissipation of their own (band and
  tap switches, baluns, SAW filters: 77-78 C on a 40 C day at 70 C), the junctions have room (the PLL about 92 C of
  125 C);
- calibrate at the set point flown (the firmware flags 0.10 C of difference: 0.001 dB, 0.2 ps), with the cover on and
  the fan on the cover, in air 31.4-58.7 C below the set point (RC2.1; RC3 30.6-60.0 C). **A cold campaign needs a
  cold calibration:** a 22 C lab is too warm for every loop to need heat when the flight air is colder than about +5 C
  (RC2.1 at +48 C) or -2 C (RC3 at +55 C). A stronger
  fan does not substitute (the foam sets the zone's loss; the lab's h rises at most 12 % above flight's).

**The cold end against what each group can deliver** (RC2.1; build/thermal_t1/window_lowv.txt): each group's power
2.0 W gives D_max 60.5 C; 1.9 W 58.0; 1.8 W 54.6; 1.7 W 51.5; 1.6 W 48.6.
- RC2.1's BCP56 loop reaches 0.40 A only above about 4.9 V of +5V (section 11), so a group delivers about
  V (V - 0.5) / 11 ohm.
- **So RC2.1's offset follows its measured +5V** (the coordinator's ruling): the cold end at that rail less 2 C,
  +48 C by default (4.52 V: cold end 50.1 C), +50 at 4.60 V, +52 at 4.70, +55 at 4.80, +57 at 4.90, +58 at 4.95 V or
  more ([CAMPAIGN.md](CAMPAIGN.md) 1).
- "Loop at floor or limit" (HEAT_STATE[2]) shows it in flight. Step 3.6 of docs/BRINGUP.md records the rail at full
  command.

**RC3** (layout A, 1.5 ohm strings, group 1 on 3.3 V; build/thermal_t2/window_podA.txt):

| supply | each group's ceiling | flight D_max |
|---|---|---:|
| nominal (5.0 V, 3.3 V): group 1 2.48 W, groups 2-4 2.5 W, 9.98 W | as designed | 63.0 C |
| SYZYGY 5 V and 3.3 V at -5 %, the BUK98150 set (Simulation agent S6) | 2.34 / 2.27 W | 58.8 C |
| SYZYGY 5 V at -10 % (4.50 V at J1), 3.3 V at -5 %, the BUK98150 set | 2.34 / 2.15 W, 8.79 W | **56.6 C** |
| the same with the BSP295 as first planned | 2.18 / 2.01 W | 54.0 C |

The flight D_min is 26.5 C. **At SYZYGY's low corner the cold end fell 1.4 C under T1's +58 C,** hence the +55 C rule.
With the heater feeds' high-side switch (section 15) S6's 50 mohm figure takes the corner to 2.31 / 2.11 W (8.64 W);
build/thermal_t2/window_podA_sw.txt has the cold end against the switch's resistance.

## 15. The pass devices' junctions for RC3: the two-line Tj gate, the fault in time, a shorted device (Thermal agents T1 and T2, 2026-12-01)

**The gate** (the coordinator, 2026-12-01; [SIMULATION_PLAN.md](SIMULATION_PLAN.md) 5), both lines at the supply's high
bound, 5.5 V (group 1 on 3.3 V at 3.465 V):
- **steady:** every flight and lab case, at the set points 58, 65 and 70 C, each device at its own share of its group's
  solved power: Tj <= 125 C;
- **fault bound:** one loop stuck at half supply (I* = V / 2 R_total), on the 40 C day at the 70 C set point, the other
  loops as solved: Tj < 150 C (the part's maximum), with the margin reported, and the time from the stuck gate to
  THERM_N falling with the junction's peak until then;
- Tj = the plate under the device's 5 x 5 mm patch + P x theta, theta = Rth(j-sp) + the drain pour's net path (the
  tab's rise less the plate's own rise over the patch: tools/podfix/heater_tj.py's three-sheet model of the board's own
  copper);
- **placement rule:** each drain pour is 120 mm2 or more of compact B.Cu, planned before routing.

**The device:** the BUK98150-55A/CUF (Nexperia; SOT-223, the BSP295's footprint; Rth(j-sp) 15 K/W max, Tj max 150 C),
adopted with Simulation agent S6's set: a 0.5 ohm sense on every group and the ladders at full scale with +3V3 at 3.0 V,
the firmware capping each group at its design current. It replaces the BSP295 (25 K/W) decided earlier the same day,
which needed more gate drive than U501 has at the supply's low corner. With BSP295s no single-layer pour held the old
single line (125 C at the bound); the coordinator split the gate into these two lines.

**The worst linear points:** 5 V groups (7.5 + 0.5 ohm) at 5.5 V: I* 0.344 A, 0.945 W; group 1 (2.8 + 0.5 ohm) at
3.465 V: 0.525 A, 0.910 W.

**On RC3's layout A** (section 12), a compact 120 mm2 pour taken as 17 K/W net (RC2.1's Q502 pour, 121.5 mm2, measures
16.7 K/W; build/thermal_t2/tjpB_podA_t*.json, tj3.py):

| | Q501 (group 1) | Q502 | Q503 | Q504 |
|---|---:|---:|---:|---:|
| steady, worst: plate C / device W | 83.2 / 0.909 | 76.2 / 0.939 | 72.5 / 0.944 | 84.1 / 0.924 |
| steady Tj at 32 K/W (<= 125 C) | 112.3 | 106.2 | 102.7 | 113.6 |
| fault bound: plate C | 107.3 | 94.1 | 96.5 | 110.2 |
| fault-bound Tj at 32 K/W (< 150 C) | 136.4 | 124.4 | 126.8 | 140.4 |
| net pour path allowed, K/W (the lower line) | 31.0 | 37.0 | 40.6 | 27.1 |

The worst steady cases are the 70 C set point in prop wash or with the lab fan at h +25 %; the fault plates are flight
h -10 %. The plate for group 1 is the 5 V string's (section 12's caveat).

**Placement 5a (Pod layout agent 10, tools/rc3/placement_rc3_5a.json; Q504 at (5.5, 56.0) turned 90 degrees, tab north,
for the CLK_Q0 lane's via pair) with its planned drain pours** (build/thermal_t2/rc3_5a/): P2f 4.12 ps, Ls 0.0151 dB,
LM 0.0020 dB, P3 4.08 ps, a pass. The pours, as rectangles round the SOT-223 pads (heater_tj.py --two-line, k 0.30):

| | Q501 | Q502 | Q503 | Q504 |
|---|---:|---:|---:|---:|
| drain pour, mm2 | 120.0 | 132.0 | 132.0 | 118.3 |
| net path, K/W (allowed) | 18.5 (31) | 19.3 (37) | 15.2 (41) | 24.0 (27) |
| steady / fault bound, C | 113.7 / 137.8 | 108.0 / 125.5 | 100.9 / 124.9 | 119.8 / 147.1 |

Q504's tab overhangs its strip's west edge; the pour widened west to x 3.0 gives 17.6 K/W and 141.1 C (8.9 C of margin)
and clears the 120 mm2 rule (asked of Pod layout agent 10).

**The gate on a routed RC3 board:** `DRONECHIRP_REV=rc3 tools/podfix/heater_tj.sh BOARD OUTDIR` (optionally with
LAYOUT=file:which for the heater places) measures each drain's copper, runs the plate at 5.5 V for 58, 65 and 70 C, and
`heater_tj.py --two-line` gives both lines per device, the margin, and the net path allowed; exit 1 on a failure.
Without the switch it is RC2.1's single line (section 11), unchanged.

**The fault in time** (build/thermal_t2/fault_bound2.py, from T1's fault_bound.py: sim/thermal_transient.py's heat
capacity and cover, the other loops under the firmware's PI; MODE=half; 40 C air, 70 C, flight h -10 %, 5.5 V, theta
32 K/W; fb2_pod_half.json):

| group stuck | THERM_N falls (a loop sensor at 85 C) | junction's peak until then | if never cut (3600 s) |
|---|---|---:|---:|
| 1 (Q501) | 82 s | 125.4 C | 131.0 C |
| 2 (Q502) | never | 119.2 C | 119.2 C |
| 3 (Q503) | never | 120.4 C | 120.4 C |
| 4 (Q504) | 73 s | 127.6 C | 134.9 C |

- For groups 2 and 3 the zone never reaches 85 C, so the hardware cut-off never acts. The junction then sits at about
  120 C, inside the 150 C line, indefinitely.
- The firmware's stuck-loop trip (FG2, from this: a loop's current over its command by more than 50 mA for 2 s drops
  HEAT_ARM) cuts a stuck set line in about 2 s. It cannot cut a stuck op-amp output or a failed pass device; a switch on
  the heater feed opened by HEAT_ARM would (below).
- The time-domain peaks sit under the steady fault-bound table above: the other loops back off as the zone warms.

**A shorted pass device** (MODE=short; fb2_pod_short.json): the string and its sense at V / R_total, nothing in the
device, THERM_N cannot stop it; the other loops off once THERM_N falls. Same day and set point.

| group shorted | current | THERM_N falls | hottest part (3600 s) | hottest 85 C-rated passive | parts over 85 C |
|---|---:|---|---|---|---:|
| 1 (3.3 V) | 1.050 A | 28 s | flip-flop B 113.3 C | GNSS SAWs, lane 1, 105.3 C | 18 |
| 2 | 0.688 A | 108 s | attenuator A 101.6 C | switch A2 95.7 C | 31 |
| 3 | 0.688 A | 78 s | detector B 112.9 C | switch B2 103.8 C | 32 |
| 4 | 0.688 A | 20 s | flip-flop A 119.3 C | balun A 109.6 C | 20 |

- The 85 C-rated parts with no dissipation of their own (band and tap switches, baluns, the rows' filters, the GNSS
  SAWs) pass their rating by 10-25 C, and the transmit flip-flops (NB7V52M, 85 C ambient) by up to 34 C. So a shorted
  pass device needs a way to remove the heater's supply: the coordinator's high-side switch on each heater feed (the
  5 V heater bus and group 1's +3V3_SZG branch), opened by HEAT_ARM, which THERM_N already pulls low.
- A fuse or a PTC cannot do it: the shorted current is only 1.3-1.4 times full scale.
- The group-1 short also puts 1.05 A on the 3.3 V pin, 1.77 A with the rest of the 3.3 V load: over the 1.6 A
  condition, under SYZYGY's 2 A.

**With the high-side switch** (adopted by the coordinator, 2026-12-01; Schematic agents 3 and 4 draw it): the same runs
with the heater feeds opened 0.1 s after THERM_N falls (SWITCH=0.1; fb2_pod_short_sw.json), the hardware alone. The
85 C-rated passives peak at 81.2-85.2 C for about a minute (group 3's row B.D filters 0.2 C over, briefly) and settle at
77 C; the dissipating parts peak at 86.8-93.4 C (detector B, the PLL, the flip-flops) against their own ratings. FG2's
stuck-loop trip sees a shorted device too (1.05 A or 0.688 A is over the design current), so it opens the switch at
2 s: about 7 J into the zone, under 0.2 C. **So the switch brings every part back to its pre-fault temperature.**
- **Its resistance costs cold-end window** (S6's powers at the low corner against the switch's hot on-resistance;
  build/thermal_t2/window_podA_sw.txt): 25 mohm 56.2 C, 50 mohm 55.8 C, 75 mohm 55.3 C, 100 mohm 54.5 C, against the
  +55 C rule. **A switch of 50 mohm or less, hot, on each feed.**
- **As drawn (Schematic agent 3, netlist rc3_4):** TPS22975NDSGR on each feed, 25 mohm max at 105 C: U516 (+5V to
  +5V_HEAT, groups 2-4) and U517 (+3V3_HEAT to +3V3_HTR, group 1), enabled by THERM_N halved (HEAT_EN), so it opens on
  any TMP117 alert and whenever HEAT_ARM is low. S6's figures for it (28 mohm hot at the corner; build/s6/heater/rc3_4/):
  each 5 V group 0.500 A and 2.13 W, group 1 0.750 A and 2.32 W, 8.71 W in all, the inputs of the 25 mohm row: the
  low-corner cold end is 56.2 C, 1.2 C over the rule.

**Not covered by any line: a string bypassed** (a supply-to-drain short, e.g. a solder bridge to the drain pour; S6's
flag). The device then dissipates the whole group's power, V x I, which the loop still regulates, so neither THERM_N nor
the current check sees it. It is an assembly fault: bring-up measures each string's resistance unpowered (drain to its
supply, the string alone: 7.5 ohm, or 2.8 ohm for group 1 with a 4-wire reading, within 5 %; RC2.1 10.0 ohm), and the
layout keeps supply copper off the drain pours' edges.

**The supply's low corner** (S6, the pod's build/s6/heater/): with this set every 5 V group still reaches 0.500 A
(2.15 W at 4.50 V at J1) and group 1 0.750 A (2.34 W); the cold-end window then narrows (section 14).

## 16. RC3's hot-day SAW swing: the cause, and the 0 C campaign (helper a22h to Pod layout agent 22; the coordinator, 2026-12-10)

**The question.** By the same thermal gate (tools/podfix/thermal_gate.sh), RC3's plan reads P2f 3.36 / 4.15 ps nominal
/ worst against RC2.1's 2.46 / 3.42. Its largest term is the SAWs' swing: +2.27 C (3.18 ps) at RC3's worst case (lab
zone h +25 %, hot day) against -1.68 C (2.35 ps) at RC2.1's (zone h -25 %, prop wash).

**All of RC3's excess is the hot day.** The worst P2f in each flight case: RC3 prop wash 3.45 ps, hot day 4.15; RC2.1
prop wash 3.42, hot day 1.98. RC3's prop wash matches RC2.1's worst.

**The cause is the heaters, not the cans' spot.**
- With no heater on, the field from lab to hot day rises the same at the SAWs as at the loop sensors: +16.75 C on RC3.
- At 65 C on a 40 C day the loops back off to 1.01 W in all. Group 1 is at 0.099 W; the difference D is 25 C, under
  RC3's own D_min of 26.5 C (section 14). At that power 97 % of a group's heat is in its pass device, because the 1.5 ohm
  string takes 0.3 P squared.
- Layout A put Q501 at (70.0, 53.5): 13.7 mm from its own sensor U505 and 18 mm from lane 1's cans. RC2.1's spot was
  27.5 mm from the sensor and 11 mm from the cans.
- So the heat the loops withdraw comes from beside the sensors. The SAWs lose only 88-90 % of what the sensors lose,
  against 95-103 % on RC2.1.

**What-ifs** (the gate's own model, both baselines reproduced exactly; P2f worst against RC3's 4.15 ps; full list in
build/rc3/a22h/exp/summary.txt, each run's output in build/rc3/a22h/exp/):

| Change | P2f worst (ps) |
|---|---|
| Q501 back at RC2.1's spot (55.5, 64.0) | 2.92 |
| A 2 ohm-equivalent split on all four strings (the 1.5 ohm strings cost 0.75 ps) | 3.40 |
| RC2.1's caps (2.0 W a group, 7.5 W in all) | 4.15 (no cap binds) |
| Group 1 on 3.3 V, its true split (the gate models every group as a 5 V string) | 4.23 |
| Set point 67.5 / 69 / 70 C | 3.87 / 3.69 / 3.58 (PLL 84.2 C at 69, over its rating at 70) |
| Cold-slot edge bridges widened to 3.0 mm (an outline change, +0.22 W in prop wash) | 3.78 |
| Outer fill over the GNSS strip raised by 0.3 | 3.86 |

**The coverage-map caveat.** A 10 mm copper coverage map of each board, read from the laid copper, gives RC3 3.64 and
RC2.1 4.58 ps. The gate's own model gives RC2.1 3.42. The map is too coarse to rank boards. Its numbers are context
only: the floor rule is judged by the gate's own model, as RC2.1's 3.42 was.

**The ruling (the coordinator, 2026-12-10):**
- **No hardware change for RC3.** RC3 passes the 4.6 ps gate. Fixing the swing properly means a placement change, which
  would re-open the routing. Changing the strings would trade away the prop-wash headroom RC3's 9.98 W was designed
  for, to win 0.75 ps on hot days.
- If the closed board stays behind RC2.1 but under 4.6 ps, it is a recorded exception for RC3: hot day only, cause
  identified, fix listed for the next revision.
- **For the next placement:** Q501 at least 25 mm from its sensor U505, as on RC2.1. The model measures -1.23 ps for it.
- **Changed at 09:02 (the coordinator, with the owner's yes to moving Q501 and re-routing for it):** the next round
  starts from placement 9f with Q501 at least 25 mm from U505, checked with this gate's model (P2f worst, and its hot
  day against RC2.1's 3.42 ps) before any routing; then plan g10, its plan test and a campaign (docs/LAYOUT.md, agent
  22's next commands).
- **The hot day in flight is a campaign setting, not hardware.** Section 14's rule already flies a 40 C day at 69 C
  (3.69 ps).

**The campaigns (the coordinator, 2026-12-10, 21:44-21:50 by `date`; closes the open 0 C item).** Method:
- The gate's model (build/rc3/a22h/gate.sh) run at each of CAMPAIGN.md's rows, with the laid copper: pb15's measured
  map for RC3, RC2.1's own for RC2.1.
- Both flight cases at the campaign's air. The calibration at the warm end of the board's band, which is the worst
  case: set point less 30.6 C for RC3, less 31.4 C for RC2.1, and never above 22 C.
- The patch is build/rc3/a22h/patch/air.py; the results are build/rc3/a22h/exp/camp*_*.{json,log} and summary.txt.

The earlier 4.82 ps was a run without the copper map (a22h's "tset55"). With it, the 0 C campaign at 55 C reads 4.24.

| Flight air: set point (RC3; RC2.1) | -20: 35; 28 | -10: 45; 38 | 0: 55; 48 | 10: 65; 58 | 20: 65 | 30: 65 | 40: 69 |
|---|---|---|---|---|---|---|---|
| RC3, 9e (Q501 unmoved), P2f ps | **4.73** | **4.73** | 4.24 | 2.45 | 1.48 | 1.55 | 3.18 |
| RC3, 9f (Q501 on the plateau) | 2.85 | 2.85 | 2.68 | 1.88 | 1.06 | 0.94 | 1.81 |
| RC2.1 | 1.66 | 1.66 | 1.66 | 1.73 | 1.25 | 0.87 | 1.36 |

- The model is linear, so rows whose air, set point and calibration all shift by the same amount read the same.
- **P2f is set by how far below the set point the calibration is done.** 9e at -20 C / 35 C reads 4.73 ps at 30.6 C
  below, 4.54 at 31.5, 4.44 at 32, 2.94 at 40, 1.47 at 50 and 0.80 at 60. At 32 C below, every row is at most
  4.44, the hot rows 0.96-1.91.
- **A higher set point is worse:** at 40 C it reads 5.01, and at 45 C 5.13. The window's low-supply limit (+56.6 C)
  leaves no room for it anyway.
- **The rule, if 9e ships:** RC3 calibrates at least 32 C below the set point. The loops' band of 30.6 to 60.0 C
  stays as it is; the timing narrows it to 32 to 60. CAMPAIGN.md's RC3 column then reads -25 to +3, -15 to +13, -5 to
  +23 (a 22 C lab is fine), +5 to +33, and +9 to +37. CAMPAIGN.md is shared, so the edit is made at the docs step,
  once the placement that ships is known, with the closed board's copper rerun (patch air.py, the jobs in
  build/rc3/a22h/jobs_camp*.json).
- **9f needs no rule change:** 2.85 ps at the band's top. RC2.1 needs none either.

## 17. The side jacks inside the zone: the gate passed on a model without them (2026-12-29; computed, nothing measured)

The audit of DroneChirp-ECP5 found that its thermal model had left out two antenna jacks inside the heated zone. The pod has
four: J701 and J801 (the GNSS antennas) and J703 and J803 (to and from a receiver) stand on the side edges, 37 and 51 mm along the board, where the
zone runs from 33 to 147 mm. `sim/thermal.py` here counts only the four at the far end. Each plug and cable leaves the cover
into the air stream, and loses about 0.0067 W/K in still air and 0.028 W/K in flight (an estimate from correlations, 0.6 to 1.5
times; DroneChirp-ECP5 `docs/audit_2026-12-28/thermal_power/jack_sleeve.py`). A foam sleeve brings the flight's to about 0.010.

`pod_jacks.py` in the same folder runs this repository's own model on the release's placement, bridges and limits, and adds the
jacks and the cover's side walls. With nothing added it repeats the release's gate (P2f 2.53 ps).

| the pod's case (0 C flight; worst of five cover variants) | flight window, C above the air | P2f at 55 C, of 4.6 ps | P2f at 45 / 35 / 30 C | the gate at 65 C |
|---|---|---:|---|---|
| as released: no side jack in the model | 24.8 to 64.3 | 2.20 | 2.17 / 1.72 / 1.18 | 2.53 ps, pass |
| the cover's side walls alone | 21.9 to 58.1 | 1.63 | 3.11 / 2.52 / 1.92 | 2.71 ps, pass |
| J701 and J801 bare | 18.0 to 32.0 | **9.55** | **6.59 / 12.70 / 11.68** | **18.82 ps, fail** |
| all four bare | none | **26.16** | **12.53 / 9.83 / 13.60** | **38.39 ps, fail** |
| all four in foam sleeves | 16.9 to 35.6 | **12.15** | **4.91 / 8.39 / 7.58** | **21.30 ps, fail** |
| J701 and J801 sleeved, J703 and J803 closed in without a cable | 18.3 to 43.7 | 4.11, loop 1 at its limit | **6.13 / 5.69 / 4.84** | **9.12 ps, fail** |

- **Why sleeves are not enough here.** Two of the four loops' thermometers stand beside a side jack: U508 5.6 mm and U505 6.1 mm
  from the nearest one's centre. The jack cools its thermometer more than the rest of the zone, and the loop answers by warming the rest.
  So a lower set point, which gives the sleeved ECP5 its room, does not cure the pod.
- **The one case inside the allowance** closes J703 and J803 in under the cover, without cables, and sleeves the other two. It has 0.5 ps
  to spare on an estimate that could be 1.5 times worse, and loop 1 sits at its limit. It is not a margin to order on.
- **What would cure it is a change of copper:** the four jacks out of the zone or behind a thermal break, or U505 and U508
  moved away from them. Nothing was changed.
- **What could be wrong.** The jacks' loss is not measured. The sleeve and a jack's loss can be measured on any board with an edge SMA, a heater and a
  fan (DroneChirp-ECP5 `docs/BRINGUP.md` 3f.2).
