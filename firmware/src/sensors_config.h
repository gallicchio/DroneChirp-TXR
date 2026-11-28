/* sensors_config.h - DroneChirp-TXR (the Brain-1 pod, rev B round seven): the addresses and channel map of the
 * telemetry additions on the sensors' bus (docs/TELEMETRY.md items 2-7; docs/INTERFACES.md 3.6, the pod agent's map of
 * 2026-11-25).  src/sensors.c is the same file in DroneChirp-ECP5's firmware; only this header differs. */
#ifndef SENSORS_CONFIG_H
#define SENSORS_CONFIG_H

#define SENS_BOARD "DroneChirp-TXR"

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
