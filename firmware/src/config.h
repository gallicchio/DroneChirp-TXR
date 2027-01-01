/* config.h - DroneChirp-TXR pMCU firmware: constants the schematic and docs/INTERFACES.md fix.
 * Values marked SCHEMATIC are this firmware's assumption until the schematic exists. */
#ifndef CONFIG_H
#define CONFIG_H

#define FW_VERSION_MAJOR 0
#define FW_VERSION_MINOR 2              /* 0.2: rev B (firmware/CHANGES-revB.md); 0.1 was rev A */
#define POD_ID 0x44434852u              /* "DCHR" (INTERFACES 3.2) */

/* ---- the board this build is for.  POD_RC3 1, the default since 2026-12-09: RC3, the board to order (`make`, built in
 * build/; docs/review/DECISIONS.md "Six questions from the consistency audit").  POD_RC3 0: rev B RC2.1, which will not
 * be ordered (`make POD_RC=2`, built in build_rc21/; `make test` runs its unit tests as well).  RC3's netlist revision 1
 * was frozen 2026-12-01 (build/rc3/frozen_hw_rc3_1; docs/review/DECISIONS.md "The pod's RC3"):
 *   - the heater arm line HEAT_ARM on PB9 (pin 48): THERM_N's pull-up is R536 2.2 k from HEAT_ARM, with R552 1 k from
 *     HEAT_ARM to GND and R548-R551 100 k from each HEATn_SET to GND, so every heater's gate is shut until the
 *     firmware drives PB9 high: with the pMCU blank, in reset or in its ROM bootloader (which drives PA9, HEAT2_SET,
 *     high and pulls PA10, HEAT3_SET, up: AN2606 Table 108).  Raised once the TMP117s' boot check is over and every
 *     answering sensor holds the cut-off's limits (tmp117.c); CONTROL[12] raises it all the same.  The HEAT LED (D403,
 *     R440) hangs from HEAT_ARM: lit while armed, not a pMCU pin any more;
 *   - REFBUF_SEL moved from PB9 to PC14 (pin 2).  PC14 is also OSC32_IN: the firmware never enables the LSE;
 *   - the LOCK LED (D402, R439) sinks into PC13 from +3V3 (DS12232: PC13-PC15 must not source an LED).
 *   - from rc3_4, load switches on both heater feeds (U516 +5V to +5V_HEAT, groups 2-4; U517 +3V3_HEAT to +3V3_HTR,
 *     group 1), on while THERM_N is high: disarmed, tripped or a TMP117 over its limit, the strings lose their supply
 *     as well as their gate drive, so a shorted pass device is cut too (the stuck-loop trip drops HEAT_ARM).
 * Revisions 2-4 (frozen 2026-12-01, build/rc3/) moved no pMCU pin; rc3_3 adds the ADS112C04s (sensors_config.h).
 * RC2.1 has no arm line (THERM_N's 10 k pull-up is on +3V3) and both LEDs sourced by their pins; it runs the same code
 * with the arm line taken as always high. ---------------------------------------------------------------------------- */
#ifndef POD_RC3
#define POD_RC3 1
#endif
#if POD_RC3
#define HEAT_ARM_PIN 1                  /* PB9 */
#define LED_ACTIVE_LOW 1                /* LED_LOCK on PC13 sinks its LED */
#define NO_LED_HEAT 1                   /* the HEAT LED shows HEAT_ARM itself */
#endif

/* ---- ADC channels (INTERFACES 3.3; ADC_IN13 is VREFINT), in scan order IN0-IN5, IN7-IN10, IN13.  IN5 (PA5) was
 * MON_3V3_PLL and is now HEAT4_I; IN6 (PA6) was MON_3V3_RF and is now S_ALERT_N, a GPIO; PB10 (ADC_IN11) was a spare
 * monitor input and is now BAND_B_V1.  +3V3_PLL and +3V3_RF are no longer measured. ----------------------------- */
enum {
    ADC_RGA = 0, ADC_VIO, ADC_DET_A, ADC_DET_B, ADC_MON_5V, ADC_HEAT4_I, ADC_MON_2V5_CML,
    ADC_HEAT1_I, ADC_HEAT2_I, ADC_HEAT3_I, ADC_VREFINT, ADC_NCH
};
#define ADC_FULL_SCALE 65520u           /* 12-bit x 16 oversampled, no shift */
#define ADC_VREFINT_CAL_MV 3000u        /* VREFINT_CAL is taken at VDDA = 3.0 V (DS12232) */
/* dividers, numerator/denominator of V_pin / V_rail */
#define DIV_VIO_NUM 1
#define DIV_VIO_DEN 2                   /* 10 k / 10 k */
#define DIV_5V_NUM 1
#define DIV_5V_DEN 3                    /* 20 k / 10 k */
#define DIV_RAIL_NUM 1
#define DIV_RAIL_DEN 2                  /* 2V5_CML: 10 k / 10 k */

/* ---- SYZYGY geographical address (DNA spec Table 1, "accept any reading within 75 mV") ---------------------- */
#define RGA_WINDOW_MV 75
#define RGA_STABLE_SCANS 3              /* the same valid address on this many scans before answering */

/* ---- VIO good: the DNA's range (tools/pod_dna.json: 3.30 V only, for the gateware's LVCMOS33 S lines), widened by
 * the SYZYGY spec's +-5 % on VIO (Table 9) and 1 % for the divider and the ADC: 3.102-3.498 V.  The Brain-1's
 * TPS65400 makes 3.296 V for 3.30 V (smartvio-brain.cpp: VREF = 330 * 531 / 1000 - 60 = 115 -> (115 + 60) / 0.531
 * x 10 mV).  The window is computed from the DNA in app.c. --------------------------------------------------------- */
#define VIO_WINDOW_LOW_PCT 94
#define VIO_WINDOW_HIGH_PCT 106
#define VIO_GOOD_HOLD_MS 100            /* in the window this long before REFCLK may start */
#define VIO_BAD_SCANS 2                 /* out of the window on this many consecutive scans = VIO lost */

/* ---- rails (mV), out of range -> STATUS[6]: +5V, +2V5_CML and +3V3 (VDDA, from VREFINT) ---------------------------- */
/* The two inputs are read on the pod's side of their fuse, ferrite and shunt, so their low limits are SYZYGY's (4.50 and
 * 3.135 V at J1) less that path at full load, and not the connector's own (2026-12-24: a carrier at its legal low corner
 * raised STATUS[6], and with +5V parked the LMX2572 too):
 *   +5V   4.50 V  - 1.50 A (heater groups 2-4) x (F401 0.080 max + R497 0.020 ohm)   = 4.35 V
 *   +3V3  3.135 V - 0.83 A (all but the heaters) x (FB401 0.050 max + R498 0.050 ohm) = 3.052 V
 * each less a reading error of about 1 %.  (FB401 as ordered since 2026-12-24, gen/parts.py BOM_SWAP_REF: a board with the
 * 0.15 ohm bead of the schematic falls to 2.97 V there, under the PE42540s' 3.0 V, and this limit says so.) */
#define RAIL_5V_MIN 4300
#define RAIL_5V_MAX 5500                /* SYZYGY 5 V +-10 % */
#define RAIL_3V3_IN_MIN 3020            /* the +3V3 input */
#define RAIL_3V3_MIN 3135               /* the pod's own +3V3_PLL and +3V3_RF */
#define RAIL_3V3_MAX 3465               /* +-5 % */
#define RAIL_2V5_MIN 2375
#define RAIL_2V5_MAX 2625
#define RAIL_BAD_SCANS 5
/* +3V3_PLL (U404) and +3V3_RF (U405) are TPS7A9401s from +5V with EN_UV tied to IN and a soft start of 6 to 18 ms
 * (computed: sim/ldo_start.txt)
 * (gen/sch_control.py); neither is monitored any more.  The firmware takes +5V in range for this long as "both are
 * up": the LMX2572's logic pins (abs max VCC + 0.3 V) and the PE43711s' SPI wait for it, and a +5V scan out of range
 * parks them at once.  A failure of one LDO alone shows only as PLL lock loss or in the detectors. */
#define LDO_SETTLE_MS 250

/* ---- telemetry on the sensors' I2C bus (monitor.c; gen/sch_control.py telemetry(), gen/sch_heat.py) ----------------
 * INA3221 configuration: CH1-3 on, AVG 16 (010), VBUSCT 1.1 ms (100), VSHCT 1.1 ms (100), shunt and bus continuous
 * (111): every channel's average is renewed every 16 x 3 x 2.2 ms = 106 ms.  Read every MON_PERIOD_MS. */
#define MON_INA_U410_ADDR 0x40          /* A0 to GND: +3V3_PLL, +3V3_RF, +2V5_CML */
#define MON_INA_U411_ADDR 0x41          /* A0 to VS: the 5 V and 3.3 V inputs, +2V8_GNSS */
#define MON_TMP1075_ADDR0 0x4C          /* U510-U513 at 0x4C-0x4F */
#define MON_INA_CONFIG 0x7527u
#define MON_PERIOD_MS 250
#define MON_FIRST_MS 30                 /* after the TMP117s' boot check: the TMP1075s' first conversion (0.3 + 27.5 ms) */
#define MON_FAIL_COUNT 3                /* bad cycles in a row: the device is failed */
#define MON_RECOVER_COUNT 8             /* good cycles in a row clear it */
#define MON_BAD_CYCLES 2                /* a rail out of (or back in) range on this many cycles in a row */
#define MON_INA_FRESH_MS 120            /* a reading this long after +5V came back: past one 106 ms average */
/* +2V8_GNSS (U411 ch3, 50 mohm; gen/sch_gnss.py shared()): the LP5907-2.8 that feeds the eight BGA524N6 LNAs.  The
 * carrier switches it with S_GNSS_EN (S7 on RC3, S3 on RC2.1; into the LP5907's EN), a line the pMCU cannot see,
 * so 0 V at 0 mA is the normal "off".  The rail is bad only when the LNAs draw current (more than GNSS_ON_MA: on, or
 * a fault) and it is outside GNSS_RAIL_MIN_MV .. GNSS_RAIL_MAX_MV.  Eight LNAs draw about 37-40 mA (4.6 mA each,
 * typical). */
#define GNSS_RAIL_MIN_MV 2700
#define GNSS_RAIL_MAX_MV 2900
#define GNSS_ON_MA 5

/* ---- LMX2572 ------------------------------------------------------------------------------------------------------ */
#define PLL_CE_WAIT_MS 2                /* 7.5.1.1: wait 500 us after CE; 2 ms with the 1 ms tick's granularity */
#define PLL_LOCK_TIMEOUT_MS 100
#define PLL_LOCK_DEBOUNCE_MS 5          /* MUXout high this long = locked */
#define PLL_UNLOCK_DEBOUNCE_MS 2        /* MUXout low this long = lock lost */
#define PLL_RELOCK_WAIT_MS 200          /* after a loss, re-program if not back by then */
#define PLL_SYSREFREQ_DELAY_MS 2        /* after lock, before SysRefReq rises */
#define PLL_SYNC_PULSE_MS 2
#define PLL_SAME_PLAN_TRIES 5          /* autodetect: retries of a plan that has locked before moving on */
/* The reference: 125 MHz, the drone's LBE-1421 GPSDO (the owner, 2026-12-01; sim/PATH_MODEL.md 11.17.9: the LMX2572's
 * in-band floor 6-11 dB lower than at 10 MHz, and no reference harmonic in L1), straight into OSCin (the LTC6957-1 is
 * DNP and its bypass links fitted).  10 MHz stays for a lab reference: autodetect tries PLL_AUTO_REFS in turn, and a
 * host can write REF_HZ for any plan (25, 50 and 100 MHz too, which autodetect skips: with a 125 MHz input the
 * 100 MHz plan's R 4 would lock the VCO at 4.6875 GHz, the wrong frequency) */
#define REF_HZ_DEFAULT 125000000u
#define PLL_AUTO_REFS { 125000000u, 10000000u }

/* ---- the LMK1D1204's IN_SEL when driven: RFoutB is on IN0, so REFBUF_SEL is driven low (schematic, 2026-11-22) --- */
#define REFBUF_INPUT 0

/* ---- the LTC6957-1's input filter (rev B's squarer, LVPECL out; rev A had the LVDS LTC6957-2.  The filter pins are
 * the same on every LTC6957: data sheet Table 2/3: FILTB/FILTA H/H 50 MHz, H/L 160 MHz, L/H 500 MHz, L/L 1200 MHz
 * bandwidth).  FILTB is strapped high by its 10 k pull-up (PC7 is now BAND_B_V2), so only 50 and 160 MHz
 * remain.  Automatic rule (schematic notes): FILTA low for references of 100 MHz and up, else high (its pull-up's
 * reset state).  The data sheet's best choice depends on the input's slew rate (Table 2), so REF_FILT (PROPOSED
 * register) can override FILTA. ------------------------------------------------------------------------------------ */
#define REF_FILTA_LOW_FROM_HZ 100000000u  /* (2026-12-01: the LTC6957-1 is DNP and REF IN reaches OSCin through its
                                          * bypass links, so FILTA drives nothing; the rule is kept for a board that
                                          * fits it.  At 125 MHz it reads low) */

/* ---- band select (INTERFACES 3.3 pins 3, 22, 24, 31; gen/bank.py).  Rev B: each channel has four filter rows
 * between two pSemi PE42540 SP4T switches: row A 10-350 MHz, row B 200-1100 MHz, row C 900-1875 MHz and row D
 * 200-1875 MHz (C and D stop GNSS L1 in hardware).  The pMCU drives the first switch's V1 and V2 (BAND_x_V1,
 * BAND_x_V2); the second takes V1 inverted (one 74LVC2G14 gate) and V2 itself (gen/sch_bands.py).  PE42540 Table 5
 * (V1 V2): L L RF1, H L RF2, L H RF3, H H RF4.  The channels are mirror images on the board, so their rows sit on
 * different throws and each code is set per channel (app.c's table, gen/bank.py BAND_CODE): channel A's lines are
 * pulled up 100 k (H H: row C), channel B's down (L L: row D), so before the pMCU runs both sit on a row that stops
 * GNSS L1.  VDD (+3V3) and the control lines share the pMCU's rail; VSS_EXT is grounded (the switch's own negative
 * generator: no -3.3 V rail).
 * A change mutes the channel (FF_EN_x low), moves V1, then V2, waits BAND_SETTLE_US, then gives FF_EN_x back.
 *   - The PE42540 settles to 0.05 dB of final in 14 us typical, 18 us maximum after a rising control edge, 15 and
 *     45 us after a falling one (-40 to +85 C; data sheet Table 3).  100 us is more than twice the worst case.
 *   - With its internal negative generator (VSS_EXT grounded) it switches at 25 kHz at most (Table 3 note 1), so no
 *     two control edges of one switch come closer than BAND_EDGE_GAP_US: when a code moves both lines, V2 follows V1
 *     by that much (the switch meanwhile sits on a third throw: the mute covers it), and BAND_SETTLE_US keeps one
 *     change's last edge that far from the next change's first.
 * ------------------------------------------------------------------------------------------------------------------ */
#define BAND_SETTLE_US 100u
#define BAND_EDGE_GAP_US 40u            /* 1 / 25 kHz */

/* ---- heaters (schematic): four groups, TIM1 CH1-CH4 on PA8, PA9, PA10, PA11 (HEAT1-4_SET).  Each PWM's 0-3.3 V
 * passes a 74LVC1G08 gated by THERM_N, then 16.9 k + 1 uF + 16.9 k + 1 uF || 4.7 k (gain 4.7 / 38.5, poles 15.6 and
 * 46.5 Hz), setting 0-0.403 V across the group's 1 ohm sense, i.e. 0-0.403 A (RC2.1) ---------------------------------- */
#define HEATER_PWM_TOP 4095u            /* TIM1 ARR: 16 MHz / 4096 = 3.9 kHz before the 2-pole RC filter */
/* Each board's groups, beside its arm line (POD_RC3 above).  A group's power is its current times the rail it is fed
 * from (HEATER_SUPPLY_K: the pass device's drop heats the zone too), as measured once the monitors are up.
 *   HEATER_FS_MA_AT_3V3_K  each group's full-scale current with VDD = 3.3 V; it scales with the measured VDD, and the
 *                          CAL block may override it per board (CAL_HEATER_FS_MA)
 *   HEATER_SENSE_MOHM_K    each group's sense resistor, through which the pMCU measures its current (HEATn_I)
 *   HEATER_GROUP_MAX_MA_K  RC3: each group's design current, its cap whatever the full scale and the supply
 *   HEATER_GROUP_MAX_MW_K  each group's cap in power
 *   HEATER_5V_MAX_MW       the groups on 5 V together (the SYZYGY 5 V pin; F401's cap below also applies to them)
 *   HEATER_MAX_MW_*        all four together: the host's HEATER_MAX_MW, its default and the most it may be */
enum { HEATER_ON_5V = 0, HEATER_ON_3V3 = 1 };
#if POD_RC3
/* RC3 (Thermal agent T2 and Simulation agent S6, 2026-12-01; plate model, string arithmetic and SPICE, nothing
 * measured).  Three groups on 5 V: five 1.5 ohm 2512s a string, 0.50 A design, 2.5 W a group, 7.5 W the three (1.84 A
 * on the 5 V pin, as RC2.1).  Group 1 (HEAT1_SET, Q501) on 3.3 V, fed from J1's 3.3 V pins on its own path
 * (+3V3_HEAT): five 0.56 ohm, 0.75 A design, 2.48 W.  The 3.3 V pins at full heat: 0.72 + 0.75 = 1.47 A, under their
 * 1.6 A.  9.98 W in all.  Every sense is 0.5 ohm, read straight on HEATn_I (0.5 V/A).  The full scale is the design
 * current x 3.3 / 3.0 (S6: +3V3 can sag to about 3.08 V, and a ladder sized for the design current at 3.3 V would then
 * cap the command): the ladder 16.9 k, 1 uF, 16.9 k, 1 uF to 3.09 k (groups 2-4: 553 mA at 3.3 V) or 4.87 k (group 1:
 * 831 mA; Schematic agent 3, rc3_4).  The caps stay at the design currents (HEATER_GROUP_MAX_MA_K): a PWM at 100 %
 * would give 0.58 A on a 5 V group. */
#define HEATER_FS_MA_AT_3V3_K { 831, 553, 553, 553 }
#define HEATER_SENSE_MOHM_K { 500, 500, 500, 500 }
#define HEATER_GROUP_MAX_MA_K { 750, 500, 500, 500 }
#define HEATER_GROUP_MAX_MW_K { 2480, 2500, 2500, 2500 }
#define HEATER_SUPPLY_K { HEATER_ON_3V3, HEATER_ON_5V, HEATER_ON_5V, HEATER_ON_5V }
#define HEATER_5V_MAX_MW 7500
#define HEATER_MAX_MW_DEFAULT 9980
#define HEATER_MAX_MW_LIMIT 9980
#else
/* RC2.1: every group on 5 V, 0.403 A full scale, 2 W a group */
#define HEATER_FS_MA_AT_3V3_K { 403, 403, 403, 403 }
#define HEATER_SENSE_MOHM_K { 1000, 1000, 1000, 1000 }   /* 1 ohm (INTERFACES 3.3) */
#define HEATER_GROUP_MAX_MW_K { 2000, 2000, 2000, 2000 }   /* 0.4 A x 5 V */
#define HEATER_SUPPLY_K { HEATER_ON_5V, HEATER_ON_5V, HEATER_ON_5V, HEATER_ON_5V }
#define HEATER_5V_MAX_MW 7500
#define HEATER_MAX_MW_DEFAULT 7500       /* f953 under the 9 mm roof foam as drawn (the cover's flight h 3.84): 6.89 W in
                                         * prop wash, 7.34 W at flight h +10 % (docs/THERMAL.md 10.2).  With the rest of
                                         * the pod's 0.34 A, 1.84 A from the SYZYGY 5 V at 5.0 V (2 A a pod; the
                                         * Brain-1's 2.5 A is shared with its USB); the current is mW / the measured
                                         * 5 V, so 2 A holds down to 4.52 V, and below that the groups' full scale
                                         * (4 x 0.403 A) holds it to 1.95 A */
#define HEATER_MAX_MW_LIMIT 7500
#endif
#define HEATER_OVERTEMP_C100 8500       /* any sensor above 85 C: heaters off, outputs muted */
#define HEATER_OVERTEMP_CLEAR_C100 8000
#define HEATER_OVERTEMP_CLEAR_MS 10000
#define HEATER_ZONE_BAND_C100 20        /* "all four loops within 0.2 C" */
#define HEATER_ZONE_OUT_SAMPLES 3       /* consecutive samples outside the band = an excursion */
#define HEATER_WARMUP_TIMEOUT_S 1200    /* warm-up ends after 20 min even if the zone never reaches the set point */
#define HEATER_I_FAULT_MA 40            /* |measured - commanded| beyond 40 mA + 10 % ... */
#define HEATER_I_FAULT_MS 3000          /* ... for this long = heater fault */
/* The stuck-loop trip (Thermal agent T2, 2026-12-01): a group's measured current above its command by more than
 * HEATER_STUCK_MA, or above its design current by more than HEATER_STUCK_OVER_MA, for HEATER_STUCK_MS (well past the
 * ladder's 15.6 / 46.5 Hz poles): its set line or its loop drives it whatever the firmware commands.  RC3 drops
 * HEAT_ARM, which shuts every group's gate; RC2.1, with no arm line, zeroes every PWM.  Latched until a reset, with the
 * group named in HEAT_STATE[15:12].  Without it, T2's fault bound (a loop stuck at half supply) is cut only when a loop
 * sensor reaches 85 C: 82 s on the pod's group 1.  HEATER_STUCK_OVER_MA is this firmware's allowance for the current's
 * measurement at the design current (the sense's 1 %, the ADC, the op-amp's offset): 25 mA, 5 % of 0.50 A. */
#define HEATER_STUCK_MA 50
#define HEATER_STUCK_OVER_MA 25
#define HEATER_STUCK_MS 2000
/* ---- the 5 V input fuse's warm-up cap (thermal agent, 2026-11-26; docs/THERMAL.md "F401").  F401 (ASMD1206-200,
 * +5V_SZG to +5V, on the tongue at (28.5, 2.6), outside the cover, near the Brain-1's temperature) holds 2.00 A at
 * 25 C, but its hold falls as its surroundings warm (the JDTfuse datasheet's "maximum ambient operating temperature vs
 * hold current", datasheets/ASMD1206-200_JDTfuse.pdf): 1.74 A at 40 C, 1.42 A at 60 C.  A warm-up at the 7.5 W cap
 * draws 1.84 A of 5 V, over the hold above about 34 C (the bench, with the Brain-1 near 40 C).  So the heaters'
 * total is also capped at  v5 x (FUSE_HOLD_PCT % of the hold at U515's temperature - the pod's other 5 V draw):
 * 8.0 W at 13 C (U515 in prop wash: the 7.5 W cap binds), 7.3 W at 25 C (this one binds above about 22 C), 5.8 W at
 * 45 C, 5.1 W at 55 C, 3.6 W at 70 C and above (the curve held at its 70 C point).  U515 (the TMP1075 at the 5 V
 * entry, 5 mm from F401) unreadable: its FUSE_FALLBACK_C point.  The other draw: U411 ch1 (the 5 V input, heaters
 * included) less the four heater currents, or FUSE_I_OTHER_MA when that is not measured.  Warm, the loops need about
 * 2-4 W with the cover on, so the cap binds in warm-ups; without the cover on the bench (6.5 W needed) the zone stays
 * below the set point. */
#define FUSE_HOLD_T_C { -40, -20, 0, 25, 40, 50, 60, 70 }
#define FUSE_HOLD_MA { 2880, 2630, 2340, 2000, 1740, 1580, 1420, 1170 }
#define FUSE_HOLD_PCT 90
#define FUSE_FALLBACK_C 60
#define FUSE_I_OTHER_MA 340             /* the pod's 5 V without its heaters (sim/budget.py, rev B: 0.34 A) */
#define FUSE_TMPX_K 1                   /* U515: the second of SENS_TMPX_ADDRS (sensors_config.h) */
/* The zone's set point is a number for each campaign (strategy review A12; thermal agent T1, 2026-12-01: plate model,
 * not measured).  Every loop regulates only while the set point is about 26-61 C above the air in flight; the rule
 * for choosing it (docs/THERMAL.md 14, docs/CAMPAIGN.md and the host tools hold it, not this firmware; the coordinator,
 * 2026-12-01, after Thermal agent T2's low-supply windows) is the flight's air + an offset held between 25 and 65 C,
 * and above 36 C air the air + 29 C up to 70 C: +55 C on RC3; on RC2.1 +48 C until bring-up step 3.6 measures +5V
 * under heater load (CAMPAIGN.md's table, +48 to +58 C).  65 C, the default, serves air from about +10 (RC3) or +17
 * (RC2.1 at +48) to +36 C.
 *   - SETPOINT_MAX 70 C: the 85 C-rated passives in the zone; junctions are safe there (T1).  SETPOINT_MIN 25 C.
 *   - The over-temperature levels stay 85 / 80 C at every set point.
 *   - A calibration holds at the set point it was taken at, so SETPOINT_CAL_TOL is 0.10 C between the one flown and
 *     the one calibrated (CAL_AT_SETPOINT); HEAT_STATE says when they differ.
 *   - A new set point is taken only with the outputs off (CONTROL[0] clear): it voids the calibration and the zone needs
 *     minutes to settle again.  It restarts the warm-up.
 * At power-up the set point is the stored one (CAL_SETPOINT) if that is inside the limits, else the default. */
#define SETPOINT_DEFAULT_C100 6500
#define SETPOINT_MIN_C100 2500
#define SETPOINT_MAX_C100 7000
#define SETPOINT_CAL_TOL_C100 10
/* "A loop at its floor or its limit" (HEAT_STATE[2]): a running loop under HEATER_FLOOR_MW or over HEATER_LIMIT_PCT % of
 * what its group can make, or the four together over that share of the cap in force, held HEATER_LIMIT_HOLD_MS either
 * way: the set point is wrong for the air, or the supply is short, which the +-0.2 C band alone does not show (T1).
 * "Ready to map" (HEAT_STATE[3]) is more than "warm-up over": all four loops inside the band for the whole window, no
 * loop at a floor or limit, and the heaters' total, averaged over HEATER_AVG_S, changed by less than HEATER_READY_MW
 * between now and HEATER_READY_S ago (the level within 10^-3 of its end value in T1's transients).  HEAT_STATE[9:8]
 * grades it: 1 that; 2 less than HEATER_READY2_MW over HEATER_READY2_S (3 x 10^-4); 3 grade 2 held HEATER_READY2_S
 * more (10^-4).  The same numbers as DroneChirp-ECP5's. */
#define HEATER_FLOOR_MW 50
#define HEATER_LIMIT_PCT 95
#define HEATER_LIMIT_HOLD_MS 10000
#define HEATER_AVG_S 10
#define HEATER_READY_MW 30
#define HEATER_READY_S 120
#define HEATER_READY2_MW 18
#define HEATER_READY2_S 180

/* ---- TMP117 (Table 7-6: MOD 00 continuous, CONV 010, AVG 01 = 8 x 15.5 ms every 250 ms; T/nA = 1 therm mode and
 * POL = 0 active-low ALERT, for THERM_N.  Also programmed into each sensor's EEPROM, with THigh = 85 C and TLow =
 * 80 C (HEATER_OVERTEMP_C100, HEATER_OVERTEMP_CLEAR_C100): the hardware heater cut-off) --------------------------- */
#define TMP117_ADDR0 0x48
#define TMP117_CONFIG 0x0130
#define TMP117_PERIOD_MS 250
#define TMP117_FAIL_COUNT 3             /* consecutive failed or implausible reads = sensor failed */
#define TMP117_STILL_COUNT 3            /* cycles running without a new conversion = it has stopped measuring */
#define TMP117_RECOVER_COUNT 8          /* consecutive good reads before a failed sensor is trusted again */
#define TEMP_PLAUSIBLE_MIN_C100 (-4000)
#define TEMP_PLAUSIBLE_MAX_C100 12500

/* ---- ADL5904 detector defaults (rev B; rev A had the LTC5582).  Its VRMS output, Table 1 at 10 MHz and 25 C over
 * -25 to -10 dBm: 36.5 mV/dB, intercept -35.2 dBm, so P = VRMS / slope + intercept at the detector's input.  Its
 * +-1 dB range is -30 to +15 dBm, VRMS about 0.19-1.83 V; outside it the reading is not specified.  Over 10-1900 MHz
 * the slope runs 33.9-36.8 mV/dB and the intercept -34.7 to -36.8 dBm (Table 1), so one pair holds every row to
 * about +-0.3 dB at -18 dBm.  The tap (gen/sch_signal.py) is 220 ohm from the line into 49.9 ohm || the ADL5904:
 * 14.6 dB of coupling, about -18 dBm at the detector for the nominal output (sim/consigned_parts/README.md).  VRMS
 * reaches PA2/PA3 through 1 k, as before.  CAL holds the per-board slope and intercept. ----------------------------- */
#define DET_SLOPE_UV_PER_DB 36500
#define DET_INTERCEPT_CDBM (-3520)

/* ---- watchdog -------------------------------------------------------------------------------------------------- */
#define WATCHDOG_MS 500

#endif
