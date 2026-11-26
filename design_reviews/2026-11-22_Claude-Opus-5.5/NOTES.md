# Working notes for the author's review (to verify and write up in REPORT.md)

Collected while designing; each item still needs its evidence written out.

1. **GNSS L2/L5 in the high band.**
   - The high band (300-1500 MHz) passes GPS L5 (1176.45 MHz) and L2 (1227.6 MHz) at full level. Only L1 has an analog
     notch (14.9 dB).
   - Many drones' GNSS receivers are dual-band, for example L1+L5 or L1+L2 (RTK modules).
   - Check the drone's receiver. If it is dual-band, add pattern notches at L2/L5, or an analog trap.
   - The L-band and broadband paths only stop 1559-1610 MHz.
2. **The LTC5582 below 40 MHz is unspecified.**
   - This affects the low-band and broadband detector readings below 40 MHz.
   - The firmware's detector calibration holds one intercept and slope per channel. It should hold one per channel per
     band (the firmware agent's finding).
3. **The high band through two switches.**
   - With the PE4259s, in-band loss was 3.2 dB at worst and L1 rejection 14.9 dB.
   - With the ADRF5040s: see sim/FILTER_BANK.md, pending.
   - The Monte Carlo worst at 6.5-8 GHz was -19 dB, set by the laminate's permittivity moving the stubs.
4. **Thermal.** The 80 x 70 mm zone at the 5 W heater budget comes to about 1.2-1.7 C, against the +-1.5 C target
   (sim/THERMAL_LAYOUT.md). Either add a fourth group (6-6.5 W) or a better cover.
5. **The 5 V budget.**
   - Heaters up to 5 W plus the regulators' input.
   - SYZYGY allows 2 A per pin. The Brain-1 gives 2.5 A in total on 5 V, shared with its USB 5 V output.
   - The DNA's max_5v_load must state the pod's real draw.
6. **Mechanics.** The pod is now 80 x 114 mm, overhanging the carrier by about 102 mm. The far M3 holes must take a
   bracket; the QTH connector alone cannot carry it on a drone.
7. **The -3.3 V charge pump** (LM2776, 2 MHz). Its spurs reach the switches' VSS through 47 ohm and 10 uF. Estimate the
   RF spur level at the jack in the low band and broadband (10-30 MHz harmonics).
8. **The EM check of the stubs** was for the old line. Re-run it on the as-built copper: the stubs now sit after the
   outgoing ADRF5040.
9. **Isolation between rows.** The low band needs less than about -50 dB of coupling from the idle high-band path
   (the low-band agent). The rows are 6.5 mm apart with fences: check it in EM.
10. **The loopback CDR.** The low-band pattern's longest run is 59 bits, against 512 in DS187. The gateware cannot hold
    the CDR yet: RXCDRHOLD is not brought out.
11. **pMCU PC15** (RTC domain, 3 mA) drives BAND_A_V2: logic only, fine. Check its reset state and the LSE
    configuration in the firmware.
12. **Regulatory.** Broadband emission across FM, TV, cellular and aeronautical bands, in every band but the low band's
    filtered range. An experimental licence question for Jason.
13. **The amplifier option (PGA-103+)** is high-band only: 50 MHz up, with a 100 nH choke and 1 nF blocks. Its note
    says so; the firmware should refuse the low band with it fitted.
14. **Extended codes.** 64 or more Extended parts raise the assembly fee (about $2.70 each). Consolidating filter values
    across bands could save some.
15. **Pin audit.** It was run from ~/OpticsPCBs (the engine is not in this repository). Vendor the engine into tools/
    so reviewers can run it.
16. **The STM32 bootloader and the band lines.** PB10 (BAND_B_V1, pulled down) is I2C2 in the system bootloader; a
    pull-up the bootloader enables would move channel B's band while it runs. The outputs are muted then (FF_EN low),
    so nothing is radiated, but check it on the bench.
17. **The firmware's checks:** `make check-gen` stops at the heater check: build/thermal.json is older than
    sim/thermal.py. Re-run the heater design (firmware/tools/heater_design.py) after the heater layout settles.
18. **The fourth heater loop cost two rail monitors.**
    - +3V3_PLL and +3V3_RF are no longer monitored.
    - A failed PLL LDO shows only as a lock loss, and the firmware keeps PLL_CE high.
    - The detectors would show a failed +3V3_RF, as a level change.
    - Consider a rev B with a larger pMCU (the STM32G0B1 in 64 pins) to restore both.
19. **The system bootloader's SPI** may drive PA6, its MISO, which is now S_ALERT_N (open drain to VIO). Check this on
    the bench before relying on ALERT_N during a firmware update.
20. **The 5 V draw is now about 1.6 A** (6.5 W of heater), within SYZYGY's 2 A per pod and the Brain-1's 2.5 A shared
    with its USB 5 V. The drone's supply to the Brain-1 must provide it, about 8 W more than the electronics.
21. **The stub section's EM check** (sim/em_stubs/README.md part 2) matches the model to 5.7 GHz. At 6.5-8 GHz it was
    14 dB short without an outer fence (now added: gen/routes.stub_section_fence).
    - Not adopted: shortening TL204 to 5.14 mm (about 8 GHz), which would reach -38 dB at 6.5-8 GHz with the fence,
      for 0.045 dB at 1.875 GHz. Re-run the EM on the fenced section to confirm.
    - The finger vias' first via sits at 0.995 mm from the line's centre, not 0.85 (stub_finger_vias measures from the
      line's edge). Harmless.
22. **Order with JLCPCB's impedance control** (sim/PARTS_STABILITY.md).
    - In the high band, the board's spread (etch 0.79 dB, laminate 0.52 dB; etch alone moves the line from 44 to
      56 ohm) rivals all the parts together (1.07 dB).
    - In phase the board equals the parts in every band but the low band.
    - The order form must ask for the JLC04161H-7628 stack-up with impedance control on the 50 ohm CPWG. Check what
      JLCPCB guarantees, and its price.
23. **Temperature coefficients not published:** the LQW15AN/18AN/CN inductors (assumed +100 ppm/C), the ETC1-1-13
    balun, FR-4's εr (+150 ppm/C assumed), the SMA's PTFE. The lab-to-flight estimate (+-0.011 dB, +-0.11 deg at
    +-0.65 C) rests on them. The PE43711's drift sits after the detector tap, so the detector cannot see it.
24. **Masks still marginal** with board variation:
    - the L band's 400-500 MHz, 29.3 dB against 30;
    - the high band's L1 on the worst board, 11.3 dB;
    - the broadband's GNSS, 25.5 dB against 25.
25. **The first layout detuned every band above 1 GHz** (sim/PATH_MODEL.md).
    - The router's shunt copper and the line inside the high band's ladder were the main causes, then the pads, the
      lands and the per-part vias.
    - Fixed in gen/:
      - compact rows with planned arm ties and a via per ground pad;
      - hand-placed flip-flop legs;
      - routing kept off the banks' top layer;
      - the trap walk.
    - **Still open:** the refit of every band's values through the as-laid model (pads, lands, vias, the rows' real
      line lengths). Without it the GNSS stop band sits about 185 MHz low. Check the refit's Monte Carlo before release.
26. **The active parts set the lab-to-flight limit:** about 0.03 dB and 1 deg at 1.5 GHz.
    - Neither the NB7V52M nor the LTC6957-2 publishes a delay coefficient over temperature or supply.
    - Measure both on the first board: delay against zone temperature (60-70 C) and against +2V5_CML (2.45-2.55 V).
27. **The SMA jacks sit outside the zone:** up to 0.5 deg at 1.5 GHz from 25 C to -10 C. Calibrate with the jack, cable and
    adapter that fly, and consider foam over the jacks.
28. **Heater layout against the bank keep-outs.** The rows' vias forbid heater pads on the bottom under the banks
    (placement.BANK_KEEP_BOTTOM). The refined layout's worst case and its 4.75 V and 4.5 V cases go in
    sim/THERMAL_LAYOUT.md; check them before release.
29. **The GNSS stop band depends on a number nobody has measured.**
    - The refit through the as-laid model (sim/refit_layout.py, sim/PATH_MODEL.md section 9) holds the L band's and
      broadband's 25 dB GNSS stop only within about +-0.07 nH of the 0402 inductors' land inductance it assumes.
    - The estimates run from 0.1 to 0.31 nH.
    - Being tried: tank inductors of 3.9-4.7 nH (values only), which halves the sensitivity.
    - Before release, either pin the lands to +-0.05 nH by EM, or plan a first-board VNA sweep of one GNSS tank and a
      value change on the second order. Select-on-test parts would mean hand soldering, which CLAUDE_PCB.md rules out.
30. **The pass band beside the GNSS stop is fragile.** At 1.40-1.45 and 1.70-1.75 GHz the worst Monte Carlo board
    reaches -22 to -26 dB (the design's own worst: -8 to -10). If the larger tanks do not fix it, the asked pass edges
    move in to 1.40 and 1.80 GHz.
31. **The low band's 250 MHz edge sits 1.4 dB below the lumped design after the refit.** The 0603 pads add 0.66 pF a
    node. Moving the series inductors to 0402 where stock allows would recover it (a package change). For now it is
    accepted: the edge is the edge, and the lab calibration measures it.
32. **The heaters run out of headroom below a 4.7 V rail.** r62 holds 1.7 C at 4.75 V but 4.3 C at 4.5 V (groups 4 and 1
    saturate). The Brain-1's 5 V is regulated, but the SYZYGY specification allows -10 %. Measure the rail under load
    on the drone. If it sags, a layout scored at 4.5 V exists (x66), but its loops hunt in one model variant.
33. **Consigned parts buy stock security, not lab-to-flight similarity** (sim/consigned_parts/README.md).
    - Phase at 1.5 GHz, worst case summed / RSS: today 2.89 / 1.41 deg (3.77 / 1.66 with the PLL's likely drift).
    - With the recommended changes: 2.27 / 1.11 deg. With everything consignment can buy: 0.78 / 0.47 deg.
    - Magnitude stays near 0.03 dB in every case, set by the NB7V52M's output-swing bound.
    - To do at the re-layout:
      - **LTC6957-2 → LTC6957-1** (JLCPCB C689884): published delay drift 0.15 against 1.8 ps/C; LVPECL output, so it
        needs pull-down terminations (two resistors at the PLL) and about 15 mA more.
      - **Thin-film NR/SS resistors on the three TPS7A9401s** (C326601, C852560; +-25 ppm/C): the rails' phase bound
        falls from 1.56 to 0.64 deg.
    - Buying:
      - **The LTC6957 family is discontinued** (ADI PDN 23_0089). JLCPCB's 54 (-1) and 222 (-2) are the last new stock:
        buy a lifetime supply.
      - **Consign the NB7V52MMNTXG from Digi-Key** (983 in stock, about $17).
    - Rev B candidates, both consigned:
      - **ADL5904 detectors:** specified from 10 MHz, which today's LTC5582 is not.
      - **PE42540 switches:** half the ADRF5040's drift, and no -3.3 V needed. A 5 x 5 mm LGA, so the bank layout changes.
    - Measure on board 1: the NB7V52M's and the LMX2572's delay against temperature and supply. Neither is published;
      the LMX2594 sibling suggests +2.5 ps/C, which would be 0.88 deg, the largest single phase term.
34. **The zone holds 0.92 C, not 0.65 C,** with the s84 heater layout (the reference input is the worst). Every zone
    term in sim/PARTS_STABILITY.md and sim/PATH_MODEL.md scales by about 1.4.
35. **Against the science requirements** (docs/research/JACOBS_2026_REQUIREMENTS.md, Jacobs 2026):
    - The passive path's lab-to-flight change passes the strictest level (1e-4 in the 100-500 ns window) by 17x or more.
    - Three open terms:
      - **The NB7V52M's duty-cycle drift:** it must hold to 0.2-0.9 ps, and is unpublished. Measure it per comb line
        on board 1.
      - **The B8666's fine ripple:** it must be at most 0.002-0.004 dB. Get fine-step S-parameters.
      - **Pattern length:** at least 15,000 bits; 6000 repeats every 1.6 µs, inside the delay window.
36. **The band plan's C and D jam the drone's own ZED-F9P at L2** (1197-1257 MHz).
    - C/N0 loss is 9.5-14 dB at typical on-drone isolation and 32-36 dB at poor isolation.
    - Required: a pattern notch over 1197-1257 MHz and the L2/L5 ceramic notches (docs/gnss_timing/FRONTEND.md).
    - Measure the on-drone isolation and the F9P's L2 loss with the transmitter on before ordering.
