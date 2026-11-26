/* config.h - DroneChirp-TXR pMCU firmware: constants the schematic and docs/INTERFACES.md fix.
 * Values marked SCHEMATIC are this firmware's assumption until the schematic exists. */
#ifndef CONFIG_H
#define CONFIG_H

#define FW_VERSION_MAJOR 0
#define FW_VERSION_MINOR 2              /* 0.2: rev B (firmware/CHANGES-revB.md); 0.1 was rev A */
#define POD_ID 0x44434852u              /* "DCHR" (INTERFACES 3.2) */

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
#define RAIL_5V_MIN 4500
#define RAIL_5V_MAX 5500                /* SYZYGY 5 V +-10 % */
#define RAIL_3V3_MIN 3135
#define RAIL_3V3_MAX 3465               /* +-5 % */
#define RAIL_2V5_MIN 2375
#define RAIL_2V5_MAX 2625
#define RAIL_BAD_SCANS 5
/* +3V3_PLL (U404) and +3V3_RF (U405) are TPS7A9401s from +5V with EN_UV tied to IN and a ~100 ms soft start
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
 * carrier switches it with S3 (S_GNSS_EN, into the LP5907's EN), a line the pMCU cannot see, so 0 V at 0 mA is the
 * normal "off".  The rail is bad only when the LNAs draw current (more than GNSS_ON_MA: on, or a fault) and it is
 * outside GNSS_RAIL_MIN_MV .. GNSS_RAIL_MAX_MV.  Eight LNAs draw about 37-40 mA (4.6 mA each, typical). */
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
#define REF_HZ_DEFAULT 10000000u

/* ---- the LMK1D1204's IN_SEL when driven: RFoutB is on IN0, so REFBUF_SEL is driven low (schematic, 2026-11-22) --- */
#define REFBUF_INPUT 0

/* ---- the LTC6957-1's input filter (rev B's squarer, LVPECL out; rev A had the LVDS LTC6957-2.  The filter pins are
 * the same on every LTC6957: data sheet Table 2/3: FILTB/FILTA H/H 50 MHz, H/L 160 MHz, L/H 500 MHz, L/L 1200 MHz
 * bandwidth).  FILTB is strapped high by its 10 k pull-up (PC7 is now BAND_B_V2), so only 50 and 160 MHz
 * remain.  Automatic rule (schematic notes): FILTA low for references of 100 MHz and up, else high (its pull-up's
 * reset state).  The data sheet's best choice depends on the input's slew rate (Table 2), so REF_FILT (PROPOSED
 * register) can override FILTA. ------------------------------------------------------------------------------------ */
#define REF_FILTA_LOW_FROM_HZ 100000000u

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
 * 46.5 Hz), setting 0-0.403 V across the group's 1 ohm sense, i.e. 0-0.403 A ----------------------------------------- */
#define HEATER_FS_MA_AT_3V3 403         /* full-scale current with VDD = 3.3 V; scales with the measured VDD */
#define HEATER_SENSE_MOHM 1000          /* 1 ohm sense resistor (INTERFACES 3.3) */
#define HEATER_PWM_TOP 4095u            /* TIM1 ARR: 16 MHz / 4096 = 3.9 kHz before the 2-pole RC filter */
#define HEATER_GROUP_MAX_MW 2000        /* 0.4 A x 5 V */
#define HEATER_MAX_MW_DEFAULT 7500       /* f953 under the 9 mm roof foam as drawn (the cover's flight h 3.84): 6.89 W in
                                         * prop wash, 7.34 W at flight h +10 % (docs/THERMAL.md 10.2).  With the rest of
                                         * the pod's 0.34 A, 1.84 A from the SYZYGY 5 V at 5.0 V (2 A a pod; the
                                         * Brain-1's 2.5 A is shared with its USB); the current is mW / the measured
                                         * 5 V, so 2 A holds down to 4.52 V, and below that the groups' full scale
                                         * (4 x 0.403 A) holds it to 1.95 A */
#define HEATER_MAX_MW_LIMIT 7500
#define HEATER_OVERTEMP_C100 8500       /* any sensor above 85 C: heaters off, outputs muted */
#define HEATER_OVERTEMP_CLEAR_C100 8000
#define HEATER_OVERTEMP_CLEAR_MS 10000
#define HEATER_ZONE_BAND_C100 20        /* "all four loops within 0.2 C" */
#define HEATER_ZONE_OUT_SAMPLES 3       /* consecutive samples outside the band = an excursion */
#define HEATER_WARMUP_TIMEOUT_S 1200    /* warm-up ends after 20 min even if the zone never reaches the set point */
#define HEATER_I_FAULT_MA 40            /* |measured - commanded| beyond 40 mA + 10 % ... */
#define HEATER_I_FAULT_MS 3000          /* ... for this long = heater fault */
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
#define SETPOINT_DEFAULT_C100 6500
#define SETPOINT_MAX_C100 8000

/* ---- TMP117 (Table 7-6: MOD 00 continuous, CONV 010, AVG 01 = 8 x 15.5 ms every 250 ms; T/nA = 1 therm mode and
 * POL = 0 active-low ALERT, for THERM_N.  Also programmed into each sensor's EEPROM, with THigh = 85 C and TLow =
 * 80 C (HEATER_OVERTEMP_C100, HEATER_OVERTEMP_CLEAR_C100): the hardware heater cut-off) --------------------------- */
#define TMP117_ADDR0 0x48
#define TMP117_CONFIG 0x0130
#define TMP117_PERIOD_MS 250
#define TMP117_FAIL_COUNT 3             /* consecutive failed or implausible reads = sensor failed */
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
