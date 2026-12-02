/* sensors_config.h - DroneChirp-TXR (the Brain-1 pod, rev B round seven): the addresses and channel map of the
 * telemetry additions on the sensors' bus (docs/TELEMETRY.md items 2-7; docs/INTERFACES.md 3.6, the pod agent's map of
 * 2026-11-25).  src/sensors.c is the same file in DroneChirp-ECP5's firmware; only this header differs. */
#ifndef SENSORS_CONFIG_H
#define SENSORS_CONFIG_H

#define SENS_BOARD "DroneChirp-TXR"
#include "config.h"                     /* POD_RC3 */

/* the slow ADC: TI ADS7128 U412 at 0x10 (ADDR open; the TLA2528 until 2026-11-27, short at JLCPCB).  The driver takes
 * either: the ADS7128's register map is a superset of what it uses, and register 20h tells them apart.  AVDD = +3V3 is
 * the reference: 0.81 mV a step. */
#define SENS_ADC_ADDR 0x10
#define SENS_ADC_PART 2                 /* the part fitted (sensors.h SENS_ADC_*): 1 TLA2528, 2 ADS7128 */
#define SENS_ADC_CH_MASK 0x1Fu          /* AIN0-AIN4; AIN5-AIN7 are open */
#define SENS_ADC_CH_VTUNE 0             /* VTUNE_MON: the LMX2572's Vtune through 100 k and a TLV9061 follower (U108) */
#define SENS_ADC_CH_DET_REF 1           /* DET_REF: ADL5904 U106 at the squarer's input, behind 330 / 49.9 ohm */
#define SENS_ADC_CH_DET_CLK 2           /* DET_CLK: ADL5904 U107 at the fan-out's Q2+, behind 470 / 49.9 ohm */
/* AIN3, AIN4: spares, each on a test pad */

/* the 16-bit converters (adc16.h, the same driver as DroneChirp-ECP5's; RC3 only, Schematic agent 3's rc3_3): a TI
 * ADS112C04 a lane in the heated zone, on +3V3_RF (AVDD and DVDD), RESET to DVDD, DRDY open (polled): U416 at 0x47
 * for lane A (A1 to DVDD, A0 to SCL) and U417 at 0x46 for lane B (A1 to DVDD, A0 to SDA).  Each as the ECP5's rp14
 * (its sensors_config.h has the arithmetic): AIN0 - AIN1 the NTC under that lane's transmit flip-flop (Murata
 * NCP15XH103F03RC, 10 k, B 3434 K) in the chain +3V3_RF, 100 k, the NTC, 200 k thin film to GND, with REFP/REFN
 * across the 200 k (ratiometric); AIN2 the Kelvin tap of +2V5_CML at the flip-flop's pin 12, 16.9 k : 16.9 k (half
 * the rail); AIN3 the lane's detector (DET_A / DET_B) through 1 k with 100 nF.  RC2.1 has none. */
#if POD_RC3
#define SENS_ADC16 1
#define ADC16_CML_MIN_UV 2300000        /* the rail's 2.375-2.625 V with 75 mV more below for the copper (as the ECP5) */
#define ADC16_CML_MAX_UV 2625000
#define ADC16_CAL_DET_INTERCEPT(c) (0x02 + 4 * (c))
#define ADC16_CAL_DET_SLOPE(c)     (0x04 + 4 * (c))
/* a row: dev, mux, gmin, gmax, bypass, vref, idac, imux, settle_ms, kind, slot, p0, p1, p2, amin, amax */
#define ADC16_ROW_DET(dev, mux, c) \
    { dev, mux, 0, 0, 1, ADC16_REF_INT, 0, 0, 0, A16K_DET, c, ADC16_CAL_DET_INTERCEPT(c), ADC16_CAL_DET_SLOPE(c), 0, 0, 0 }
#define ADC16_ROW_CML(dev, mux, c) \
    { dev, mux, 0, 0, 1, ADC16_REF_INT, 0, 0, 0, A16K_RAIL, c, 2, 1, 0, ADC16_CML_MIN_UV, ADC16_CML_MAX_UV }
#define ADC16_ROW_NTC(dev, c) \
    { dev, A16M_0_1, 0, 6, 0, ADC16_REF_EXT, 0, 0, 0, A16K_NTC, c, 200000, 10000, 3434, 0, 0 }
#define ADC16_ROW_TEMP(dev) { dev, A16M_SHORT, 0, 0, 1, ADC16_REF_INT, 0, 0, 0, A16K_TEMP, dev, 0, 0, 0, 0, 0 }
#define ADC16_ROW_AVDD(dev) { dev, A16M_AVDD4, 0, 0, 1, ADC16_REF_INT, 0, 0, 0, A16K_AVDD, dev, 0, 0, 0, 0, 0 }
#define ADC16_N 2
#define ADC16_ADDRS { 0x47, 0x46 }      /* U416 lane A, U417 lane B */
#define ADC16_NCH 10
#define ADC16_CHANNELS { \
    ADC16_ROW_NTC(0, 0), ADC16_ROW_CML(0, A16M_AIN2, 0), ADC16_ROW_DET(0, A16M_AIN3, 0), \
    ADC16_ROW_TEMP(0), ADC16_ROW_AVDD(0), \
    ADC16_ROW_NTC(1, 1), ADC16_ROW_CML(1, A16M_AIN2, 1), ADC16_ROW_DET(1, A16M_AIN3, 1), \
    ADC16_ROW_TEMP(1), ADC16_ROW_AVDD(1) }
enum { ADC16_CH_NTC_A = 0, ADC16_CH_CML_A, ADC16_CH_DET_A, ADC16_CH_TEMP_A, ADC16_CH_AVDD_A,
       ADC16_CH_NTC_B, ADC16_CH_CML_B, ADC16_CH_DET_B, ADC16_CH_TEMP_B, ADC16_CH_AVDD_B };
#define ADC16_PER_LANE 1                /* a converter a lane, with its NTC (the tests' model: test/sim_sensors.c) */
#endif

/* the extra TMP1075s (item 5), TEMPX2[k] in address order */
#define SENS_TMPX_N 2
#define SENS_TMPX_ADDRS { 0x50, 0x51 }  /* U514 the clock section, U515 the 5 V entry */

#define SENS_ENV_ADDR 0x76              /* Bosch BME688 U413 (SDO low through 10 k); its gas heater stays off */
#define SENS_IMU_ADDR 0x6A              /* ST LSM6DSO U414 (SA0 low through 10 k); interrupts open */

/* alarm windows (SENS_ALARM): Vtune's healthy range (docs/TELEMETRY.md item 2; "expected 0.4-2.8 V"), and each
 * detector's: the ADL5904's specified range, -30 to +15 dBm at the detector, until the pod's levels are measured */
#define SENS_VTUNE_MIN_MV 400
#define SENS_VTUNE_MAX_MV 2800
#define SENS_DET_REF_MIN_CDBM (-3000)
#define SENS_DET_REF_MAX_CDBM 1500
#define SENS_DET_CLK_MIN_CDBM (-3000)
#define SENS_DET_CLK_MAX_CDBM 1500

#endif
