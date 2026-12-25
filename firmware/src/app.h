/* app.h - the pod's supervisor: power-up order, VIO watch, PLL, attenuators, heaters, telemetry, ALERT_N, LEDs. */
#ifndef APP_H
#define APP_H
#include <stdint.h>
#include "telemetry.h"

void app_init(void);
void app_poll(void);                /* the main loop's body: a round takes up to 3.4 ms (the ADCs' arithmetic, then
                                     * the PLL's SPI burst; measured in ../emu), under one ADC scan (3.8 ms); saving
                                     * the calibration stops everything for 24 ms */

/* for the tests */
typedef struct {
    uint8_t i2c_addr;               /* 0 until R_GA has given a valid address */
    uint8_t vio_good, refclk_on, outputs_on, ff_en;
    uint8_t overtemp, warmup, zone_ok, rail_bad, therm;
    uint8_t band;                   /* BAND_DRIVEN: the 2-bit rows V1/V2 now select, A in [1:0], B in [3:2] */
    uint8_t gnss_bad;               /* +2V8_GNSS out of range with the LNAs drawing current (STATUS[15]) */
    uint8_t pll_rail_ok, rf_rail_ok;/* +3V3_PLL, +3V3_RF up: the gates for PLL_CE and the attenuators' SPI */
    uint16_t status, alert_latch, faults;
    telem_t tm;
} app_view_t;
const app_view_t *app_view(void);

#endif
