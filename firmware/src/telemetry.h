/* telemetry.h - ADC codes to volts, decibels and amps. */
#ifndef TELEMETRY_H
#define TELEMETRY_H
#include <stdint.h>
#include "config.h"
#include "heater.h"

/* the rails measured (+3V3_PLL and +3V3_RF no longer are); each has a slot in the RAIL register block (regs.h) */
enum { RAIL_5V, RAIL_2V5_CML, RAIL_3V3, RAIL_VIO, RAIL_N };

typedef struct {
    uint32_t vdda_mv;               /* from VREFINT and its factory calibration */
    uint32_t rga_mv;                /* R_GA scaled to a 3.3 V supply (ratiometric) */
    uint32_t rail_mv[RAIL_N];
    int16_t det_cdbm[2];
    uint32_t heat_ma[HEATER_N];
} telem_t;

/* cal: the 128-byte CAL block (regs.h layout) */
void telem_convert(const uint16_t codes[ADC_NCH], uint16_t vrefint_cal, const uint8_t *cal, telem_t *t);

#endif
