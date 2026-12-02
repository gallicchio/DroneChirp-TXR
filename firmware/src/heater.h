/* heater.h - the four heater loops: PI with clamping anti-windup, a rate limit, per-group and total power limits.
 * Loop k regulates TMP117 k (U505-U508 at 0x48-0x4B; their places: sim/THERMAL_LAYOUT.md, four groups).  Gains:
 * src/gen/heater_params.h (tools/heater_design.py derives them from sim/thermal_layout.py's model of the layout). */
#ifndef HEATER_H
#define HEATER_H
#include <stdint.h>

#define HEATER_N 4

typedef struct {
    int16_t t_c100[HEATER_N];       /* the loops' sensors */
    uint8_t run[HEATER_N];          /* 0: this loop is off (sensor failed, heater fault, heaters disabled, over-temp) */
    int16_t setpoint_c100;
    uint16_t total_max_mw;          /* the four together: min(HEATER_MAX_MW, F401's cap); the groups on 3.3 V too */
    uint16_t v5_max_mw;             /* the groups on 5 V together (config.h HEATER_5V_MAX_MW, F401's cap) */
    uint8_t on_3v3[HEATER_N];       /* 1: this group is fed from 3.3 V (config.h HEATER_SUPPLY_K), outside v5_max_mw */
    uint16_t group_max_mw[HEATER_N];/* what each group can make: full-scale current x its rail, within its cap */
    uint16_t gain_pct;              /* HEATER_GAIN_PCT */
    float dt_s;
} heater_in_t;

void heater_init(void);
void heater_step(const heater_in_t *in);
float heater_mw(int k);             /* the applied (limited) command */
float heater_integral(int k);
float heater_total_mw(void);        /* the four applied commands' sum */
void heater_reset(int k);           /* command and integrator to zero */
/* the 5 V input fuse's warm-up cap (config.h "F401"), mW: v5_mv x (FUSE_HOLD_PCT % of F401's hold at t_c100 - the
 * other draw).  t_ok 0: U515 unreadable, the FUSE_FALLBACK_C point; i_other_ma < 0: not measured, FUSE_I_OTHER_MA. */
uint16_t heater_fuse_cap_mw(int16_t t_c100, int t_ok, int32_t i_other_ma, uint32_t v5_mv);

#endif
