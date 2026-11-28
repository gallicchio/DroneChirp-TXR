# Open items make_release.py lists under "Not ready to order"

Each "- " line below is copied into mfg/release/RELEASE_NOTES.md by `mfg/make_release.py`. Take a line out when the item
is done.

- **R418's LCSC number is unconfirmed** (17.2 k 0.1 % thin film 0402, Yageo RT0402BRD0717K2L; it sets +2V5_CML to 2.580 V, SIMULATION_PLAN.md 5 rule (b)): the BOM line has no confirmed LCSC part. A person with a browser finds the LCSC/JLC number and stock, or RESI PTFR0402B17K2P9's, or failing both a 17.4 k and the coordinator re-runs rule (b) (docs/TO_FETCH.md S1b, a BOM blocker);
- **U412's stock is to be confirmed in a JLC cart** (ADS7128IRTER, C2867992): it replaced the TLA2528IRTER (C2866175: 1 at JLCPCB on 2026-11-27 against the 4 an order of 2 assembled boards buys) on 2026-11-27, the same TI RTE package, footprint and copper (pin 12 ALERT left open, address 0x10). tools/jlc_api.py read 615 in stock at 11:18 that day; add the BOM to a JLC cart and check the line is placed before ordering (docs/TO_FETCH.md S1c);
- **The files shared with DroneChirp-ECP5 are not in step, so make_release stops at its parity gate** (tools/parity_check.py, docs/PARITY.md rule 5). mfg/release/ still holds RC1's files. Three files wait on the owner's pushes from the pod: docs/SIMULATION_PLAN.md (merged here 2026-11-27, so the push is lossless), sim/pi/cases_pod.py, and firmware/src/sensors.c, newer in DroneChirp-ECP5 (the pod's tests pass with either). Once tools/parity_check.py passes, run `mfg/make_release.py --label "rev B release candidate 2.1, 2026-11-27, awaiting Jason's review"` again and take this line out;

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
