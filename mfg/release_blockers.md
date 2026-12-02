# Open items make_release.py lists under "Not ready to order"

Each "- " line below is copied into mfg/release/RELEASE_NOTES.md by `mfg/make_release.py`. Take a line out when the item
is done. The "- " lines under "Known limits" are copied under their own heading: they are true of the board as ordered and
do not hold the order.

- **U412's stock is to be confirmed in a JLC cart** (ADS7128IRTER, C2867992): it replaced the TLA2528IRTER (C2866175: 1 at JLCPCB on 2026-11-27 against the 4 an order of 2 assembled boards buys) on 2026-11-27, the same TI RTE package, footprint and copper (pin 12 ALERT left open, address 0x10). tools/jlc_api.py read 615 in stock at 11:18 that day and 478 at 19:26 on 2026-12-01; add the BOM to a JLC cart and check the line is placed before ordering (docs/TO_FETCH.md S1c);
- **Reserve the thin JLCPCB parts and buy the consigned ones before ordering** (Schematic agent 4, 2026-12-01: tools/jlc_api.py, 19:30-19:39; per pod board, and how many boards today's stock covers if both DroneChirp boards draw on it). RESERVE at JLCPCB: LTC6957-1 C689884 (end of life; 1 a board; 53 in stock), LFCG-360+ C29788849 (2; 28: 7 pairs of boards), LFCG-1800+ C4989717 (4; 45: 5 pairs), S0911-46R shield clips C3308714 (24; 317: 6 pairs), ADCLK944 C514318 (1; 160). BUY AND CONSIGN (Digi-Key; DroneChirp-TXR_revB_consigned.csv has the numbers and quantities): NB7V52MMNTXG, PE42540G-Z, ADL5904ACPZN-R7, LFCV-1450+, B39162B8666L210. Distributor stock was last read 2026-11-23..25: check it before buying. For 20 boards the release's COST_ESTIMATE.md also lists the MMCX jack C3174373 as short;

## Known limits of RC2.1 (not order blockers; make_release copies these "- " lines under their own heading)

- **First power is with the cover off, 3.3 V alone first: RC2.1's heater set lines float whenever the pMCU is blank or in reset** (found 2026-12-01, the audit against CLAUDE_PCB.md; docs/BRINGUP.md "Before you start" and Phase 2 have the procedure). Thermal agent T1's model, with all four loops full on: the hottest part settles at about 87 C with the cover off, and near 139 C with it on. The four heater set lines are on the pMCU's PA8, PA9, PA10 and PA11 (U407 pins 28, 29, 32, 33) and go straight to their 74LVC1G08 gates (U502, U503, U504, U509) with no pull-down. A blank STM32G0 starts its ROM bootloader, whose USART1 idles high on PA9 (HEAT2_SET) and pulls up PA10 (HEAT3_SET): loops 2 and 3 most likely come on at once, about 0.8 A and 4 W, and the other two float, so at worst 1.6 A and 8 W. Nothing cuts them off: the TMP117s' 85 C limits are written by the firmware, and F401 does not open at 1.94 A. In the model the board passes 70 C after about 3 minutes with the cover off, and 85 C in under 4 minutes with it on (build/thermal_t1/fullon_rc21.txt). **So feed 3.3 V at TP409 with 5 V absent, flash the pMCU through J403, and let it run once to write the TMP117 limits; only then apply 5 V, still with the cover off, watching the 5 V current (about 0.34 A without heaters).** Never put a board whose pMCU is blank on a Brain-1, and never under the cover. RC3 adds a heater arm line and pull-downs;
- **A warm-up from a sagging Port B may not reach full scale on every heater loop** (2026-12-01, found setting docs/BRINGUP.md's numbers). A loop reaches its 0.40 A only while +5V is above about 4.9 V (the string and its sense take 4.40 V, the BCP56 about 0.5 V: docs/THERMAL.md 11), and +5V sags to about 4.52 V at 2 A (BRINGUP's pad table). So the cold-end window of RC2.1's set-point rule shrinks with the supply actually measured. Thermal agent T2's figures (arithmetic on S5's stand-in BCP56, not measured; build/thermal_t1/window_lowv.txt): a loop's most current is (+5V - 0.5 V) / 11 ohm, 0.365 A and about 1.65 W a group at 4.52 V; the cold end of (set point - air) falls from 58 C at 1.9 W a group to about 50 C at 4.52 V. **The coordinator's ruling (docs/CAMPAIGN.md section 1): RC2.1 flies at flight air + 48 C until step 3.6 measures +5V under heater load, then at the cold end at that voltage less 2 C** (+48 C at 4.52 V, +50 at 4.60, +52 at 4.70, +55 at 4.80, +57 at 4.90, +58 at 4.95 V or more); with +48 C a 22 C lab calibrates only campaigns whose flight air is +5 C or warmer. Warm days are unaffected (above about +7 C air the set point is 65 C and the loops need much less), and the warm-up is about 10 % slower. Step 3.6a measures Port B's 5 V at the pod's own pin under the full draw, step 3.6 records RAIL[0] with all four loops at full command, and the campaign's set point follows docs/CAMPAIGN.md at that voltage. RC3's heater set (1.5 ohm strings, one group on 3.3 V) is better but not immune (T2 to the coordinator);
- **No far-end flight bracket is drawn yet** (Thermal agent T2, 2026-12-01; mech/modes.py, mech/modes.txt). With the cover as built and the pod held as it flies, the model puts its first bending mode at 137-182 Hz against the 100 Hz pass (docs/review/DECISIONS.md B7), so no mid-span support is needed, but only if the far end's two holes are held at 100 kN/m each or stiffer: 131 Hz at 100 kN/m, 101 Hz at 20 kN/m. docs/HARNESS.md "Mounting" now requires it: metal standoffs on a 3 mm aluminium bracket, each within 30 mm of the fold; not rubber isolators, foam tape or a 1.5 mm bracket. The bracket is a mechanical part for the drone, not for this order; docs/BRINGUP.md step 7.1 measures the mode;

## Changes since the freeze (the copper unchanged; make_release copies these "- " lines under their own heading)

- **L2104 and L3104 (row A's 445 MHz trap, lpA L7): 39 nH -> 37 nH, Murata LQW18AN37NG80D (C2050434; 3700 in stock at JLCPCB, 2026-12-01)**, the same LQW18AN 0603 family and footprint, +-2 % as before. Simulation agent S6's judgement of S5's refit of rows A and B on RC2.1's copper (build/s6/refit/compare.txt), by sim/PATH_MODEL.md 11.9.4's yardstick (each mask's worst of 300 seeded boards, as laid, EM pads, built line): row A's pass band -3.51 -> -3.08 dB and its 420-3700 MHz stop 40.42 -> 40.81 dB against 40 dB, on both channels; rows B, C and D identical. The rest of the refit is not taken (it would break row A's stop and worsen row B). Recorded in build/as_laid_fit.json (A-1, lpA, L7) and build/filter_rows_revb.json (tools/make_rows_revb.py), so RC2.1 regenerates with it and RC3 inherits it; the schematic, the netlist and the board's Value and part fields carry it. The coordinator's decision, 2026-12-01;
- **R418 has its stocked part: Vishay TNPW040217K2BEED, C2075320** (17.2 k, 0.1 %, 25 ppm/C, 0402; 115 in stock at JLCPCB, 2026-12-01), in place of the Yageo RT0402BRD0717K2L that JLCPCB does not list. The same value, tolerance, TCR and footprint; +2V5_CML stays at 2.580 V;
- Both are field changes only: the netlist differs from the frozen one in those three parts' value, LCSC and MPN fields and nowhere else (tools/netlist_same.py), DRC with schematic parity is 0/0/0, and every Gerber is identical to the frozen board's (the Value text is on F.Fab, which is not plotted). The board file is 53232b995404 (it was 750ab94f9d44);

## Known for RC3 (not order blockers: make_release copies only the "- " lines above, so these use "*")

* **The DIFF class bound no net up to RC2** (found 2026-11-27, the Pod release agent).
  * gen/routes.write_classes wrote the pairs only as "LO", which is empty, while gen/project.class_patterns reads
    "DIFF". The .kicad_dru's "Pair to pour" rule (0.35 mm) therefore applied to nothing.
  * RC2's fills sit 0.2005 mm off its pairs. With the rule bound on a scratch copy, DRC reports at least 499 "Pair to
    pour" violations, the most it lists.
  * xsec's Zdiff with the fill at 0.20 mm against 0.35 mm changes by 1.3-4.0 ohm where the legs are coupled. Where
    they run apart it changes by 7.45 ohm (0.20 mm legs on F.Cu: about 6 mm of each sampler clock and of TX1) and 9.0
    ohm (0.15 mm legs on B.Cu: REF_OUT2 57 mm, SQ 33 mm).
  * The closer fill moves Zdiff toward 100 ohm in every case. S2h's EM, the eyes and clock_paths used the copper as
    laid.
  * **RC2's pairs are accepted as laid** (the coordinator, 2026-11-27): the 0.20 mm fill moves every case toward 100
    ohm, and the 0.35 mm rule would have made those runs worse.
  * S2h then reran the fast pairs at their real coupled Zdiff (86 ohm; 82 at the corner), and all still pass. The worst
    move is -0.2 dB. The tightest are the loopback eyes, RX0 1.6-1.8 dB / 45-62 ps and RX1 2.7-2.9 dB / 78 ps. The
    TX eyes keep 63 ps of width margin and 11.1-11.3 dB of height. The clocks are CLK_Q0 10.0, CLK_Q2 9.0 and the
    sampler clocks 9.1 dB; REFCLK has 4.1 dB at the minimum VOD; pair_skew 27/27 (build/rc2_s2h/zdiff/).
  * For RC3:
    * re-derive the rule's value from the 2D solves, so that Zdiff lands at 100 ohm for each geometry, in place of a
      blanket 0.35 mm;
    * DIFF's membership is the 18 routed pairs; gen/routes.write_classes now writes "DIFF" as ROUTE_PAIRS' legs less
      RF. The pair-gate legs that run apart get the single-line rule;
    * couple the uncoupled stretches (the sampler clocks, TX1, REF_OUT2, SQ, P2C_CLK): that is where Zdiff is furthest
      off.
* **The power and heater net classes resolved to Default up to RC2** (KiCad reads a "/regex/" netclass pattern as a
  literal). gen/project.py's patterns are fixed (wildcards) and RC2's released project carries them. No copper
  changes, because every class's clearance is Default's 0.15 mm.
* **Re-site Q501 (loop 1's BCP56) in gen/, with the heater Tj gate as a thermal_layout constraint** (the coordinator,
  2026-11-27; docs/THERMAL.md section 11).
  * RC2.1 keeps it in lane 1's GNSS window, where its collector pour can only take 46 mm2 (0.4 mm off the fast copper):
    136.9 C in the 5.5 V hot-day bound against the 125 C margin.
  * The free B.Cu east of R508 would give about 122 C. Reaching it needs R507 turned or moved, the base routed from the
    south (its In3 corridor is walled by In2's +2V5_CML band), and P2f re-weighed: the heat there gave 4.32 ps and
    loop 2 at its prop-wash limit.
  * thermal_layout's site search should carry each BCP56's collector pour (about 90 mm2 free on B.Cu at the tab) and
    tools/podfix/heater_tj.py's gate, so the Q sites are chosen with room for their copper.
* **The six decoupling capacitors with no clean spot on RC2** (C380, C736, C738, C739, C837, C839) and **+2V5_CML's
  remote sense** (docs/LAYOUT.md, "RC3 candidates").
* **A heater arm line, and pull-downs on the set lines** (found 2026-12-01; the coordinator's decision, the safety item at
  the top of RC3's list): THERM_N's pull-up fed from a pMCU pin that has a pull-down and that the ROM bootloader never
  drives, so a blank, reset, halted or bootloading pMCU leaves every heater off; and 100 k to ground on HEAT1_SET to
  HEAT4_SET. A pull-down alone cannot hold PA9 against the bootloader's USART1 TX. The same circuit is on
  DroneChirp-ECP5.
