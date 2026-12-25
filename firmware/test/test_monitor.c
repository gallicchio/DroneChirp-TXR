/* test_monitor.c - rail and temperature telemetry (monitor.c) against sim.c's INA3221 and TMP1075 models on the
 * sensors' I2C bus, shared with the TMP117s (sensbus.c): the readings in the registers (INTERFACES.md 3.6), the
 * limits and their STATUS bits and alert latch, the GNSS LNAs' rail and its sanity flag (rev B: U411 ch3), a missing
 * or wrong chip, an INA3221 that lost its configuration, the rail gating restored on U410, and the bus sharing. */
#include <stdio.h>
#include <string.h>
#include "t.h"
#include "sim.h"
#include "app.h"
#include "config.h"
#include "regs.h"
#include "i2c_clear.h"
#include "monitor.h"
#include "sensbus.h"
#include "tmp117.h"
#include "lmx2572.h"

#define CYCLE MON_PERIOD_MS

static int16_t s16(uint8_t off) { return (int16_t)pod_reg16(off); }

static void boot_settled(void)
{
    sim_boot();
    sim_run_ms(SIM_BOOT_MS + 2 * CYCLE);
}

static void t_devices_and_readings(void)
{
    sim_boot();
    sim_run_ms(30);                                                 /* R_GA read: the pod answers */
    pod_wreg16(REG_CONTROL, CONTROL_RUN & ~CTL_HEATERS_ON);   /* no heater current: the 5 V input exact */
    sim_run_ms(SIM_BOOT_MS + 2 * CYCLE);
    for (int k = 0; k < MON_NDEV; k++) {
        CHECK(monitor_ok(k));
        CHECK_EQ(monitor_fault(k), 0);
    }
    CHECK_EQ(pod_reg16(REG_FAULTS) & FAULT_MONS, 0);
    CHECK_EQ(pod_reg16(REG_STATUS) & (ST_MON_FAULT | ST_GNSS_BAD | ST_RAIL_BAD | (1u << 13)), 0);   /* [13] reserved */
    /* the INA3221s: configured (they came up at 7127h, AVG 1) and found so on the next cycle */
    CHECK_EQ(sim_ina_config(0), MON_INA_CONFIG);
    CHECK_EQ(sim_ina_config(1), MON_INA_CONFIG);
    CHECK_EQ(monitor_ina_config_seen(0), MON_INA_CONFIG);
    CHECK_EQ(monitor_ina_config_seen(1), MON_INA_CONFIG);
    /* RAIL[0..5]: +5V and the 3.3 V input from U411, the three regulators from U410 (8 mV LSB), VIO from the ADC */
    CHECK_NEAR(pod_reg16(REG_RAIL + 0), 5000, 8);
    CHECK_NEAR(pod_reg16(REG_RAIL + 2), 3300, 8);
    CHECK_NEAR(pod_reg16(REG_RAIL + 4), 3300, 8);
    CHECK_NEAR(pod_reg16(REG_RAIL + 6), 2500, 8);
    CHECK_NEAR(pod_reg16(REG_RAIL + 8), 3300, 8);
    CHECK_NEAR(pod_reg16(REG_RAIL + 10), 0, 10);
    /* currents: 40 uV shunt LSB, so 0.8 mA through 50 mohm and 2 mA through U411's 20 mohm */
    CHECK_NEAR(s16(REG_RAIL_MA + 0), sim_i5_ma(), 2);
#if POD_RC3
    CHECK_NEAR(s16(REG_RAIL_MA + 0), 320 - 70 - 120, 2);  /* RC3: F401's current alone, the LDOs fed ahead of it */
#else
    CHECK_NEAR(s16(REG_RAIL_MA + 0), 320, 2);
#endif
    CHECK_NEAR(s16(REG_RAIL_MA + 2), 70, 1);
    CHECK_NEAR(s16(REG_RAIL_MA + 4), 120, 1);
    CHECK_NEAR(s16(REG_RAIL_MA + 6), 350, 1);
    CHECK_NEAR(s16(REG_RAIL_MA + 8), 350, 1);
    /* +2V8_GNSS: S_GNSS_EN undriven, so the LP5907 and the eight LNAs are off: 0 V, 0 mA, no fault */
    CHECK_NEAR(s16(REG_GNSS_MV), 0, 8);
    CHECK_NEAR(s16(REG_GNSS_MA), 0, 1);
    /* the gateware raises S_GNSS_EN: 2.80 V (8 mV LSB) and 37 mA (40 uV through 50 mohm: 0.8 mA) */
    env.gnss_mv = 2800;
    env.i_gnss_ma = 37;
    sim_run_ms(CYCLE + 50);
    CHECK_NEAR(s16(REG_GNSS_MV), 2800, 8);
    CHECK_NEAR(s16(REG_GNSS_MA), 37, 1);
    CHECK_EQ(pod_reg16(REG_STATUS) & ST_GNSS_BAD, 0);
    /* the input power: 5 V x 320 mA + 3.3 V x 350 mA */
    CHECK_NEAR(pod_reg16(REG_POWER_IN_MW), 5000 * 320 / 1000 + 3300 * 350 / 1000, 15);
    /* the TMP1075s, 0.0625 C steps, and never their 0 C before the first conversion */
    static const double tx[4] = { 30.0, 62.0, 63.0, 28.0 };
    for (int k = 0; k < 4; k++)
        CHECK_NEAR(s16((uint8_t)(REG_TEMP_X + 2 * k)), tx[k] * 100.0, 7);
    env.tx_temp_c[2] = -12.3;
    sim_run_ms(CYCLE + 50);
    CHECK_NEAR(s16(REG_TEMP_X + 4), -1230, 7);
    /* the heaters' current shows on the 5 V input, and in the power */
    uint16_t p0 = pod_reg16(REG_POWER_IN_MW);
    pod_wreg16(REG_CONTROL, CONTROL_RUN);
    sim_run_ms(8000);
    CHECK(s16(REG_RAIL_MA + 0) > 320 + 500);
    CHECK_NEAR(s16(REG_RAIL_MA + 0), sim_i5_ma(), 50);   /* the heaters ramp between a reading and the check */
    CHECK(pod_reg16(REG_POWER_IN_MW) > p0 + 2500);
    CHECK_EQ(sim_i2c2_overlaps, 0);
}

static void gnss(double mv, double ma) { env.gnss_mv = mv; env.i_gnss_ma = ma; }

static void t_limits(void)
{
    boot_settled();
    /* +2V8_GNSS sagging with the LNAs on: STATUS[15] after two cycles, the alert latch and ALERT_N; not a rail
     * fault, and never the reserved STATUS[13] */
    env.vio_mv = 3300;
    gnss(2800, 37);
    sim_run_ms(3 * CYCLE);
    CHECK_EQ(pod_reg16(REG_STATUS) & ST_GNSS_BAD, 0);
    CHECK_EQ(sim_pin(PIN_ALERT_N), 1);
    gnss(2600, 37);
    sim_run_ms(CYCLE / 2);
    CHECK_EQ(pod_reg16(REG_STATUS) & ST_GNSS_BAD, 0);
    sim_run_ms(2 * CYCLE + 50);
    CHECK(pod_reg16(REG_STATUS) & ST_GNSS_BAD);
    CHECK_EQ(pod_reg16(REG_STATUS) & (ST_RAIL_BAD | (1u << 13)), 0);
    CHECK(pod_reg16(REG_ALERT_LATCH) & ST_GNSS_BAD);
    CHECK_EQ(sim_pin(PIN_ALERT_N), 0);
    CHECK_NEAR(s16(REG_GNSS_MV), 2600, 8);
    CHECK_NEAR(s16(REG_GNSS_MA), 37, 1);
    /* too high is out too */
    gnss(3000, 37);
    sim_run_ms(2 * CYCLE + 50);
    CHECK(pod_reg16(REG_STATUS) & ST_GNSS_BAD);
    CHECK_NEAR(s16(REG_GNSS_MV), 3000, 8);
    /* back in range: STATUS clears after two cycles, the latch holds until the host clears it */
    gnss(2800, 37);
    sim_run_ms(3 * CYCLE);
    CHECK_EQ(pod_reg16(REG_STATUS) & ST_GNSS_BAD, 0);
    CHECK_EQ(sim_pin(PIN_ALERT_N), 0);
    pod_wreg16(REG_ALERT_LATCH, 0xFFFF);
    sim_run_ms(2);
    CHECK_EQ(sim_pin(PIN_ALERT_N), 1);
    /* one bad cycle (a switch-on caught inside one average) is tolerated */
    gnss(1400, 20);
    sim_run_ms(CYCLE);
    gnss(2800, 37);
    sim_run_ms(3 * CYCLE);
    CHECK_EQ(pod_reg16(REG_ALERT_LATCH) & ST_GNSS_BAD, 0);
    /* the limits: 2.7-2.9 V in; and off (0 V, no current), or out of range at 5 mA or less, is no fault: the pMCU
     * cannot see S_GNSS_EN, and an LDO coming up or going down carries little */
    static const struct { double mv, ma; int bad; } g[] = {
        { 2712, 37, 0 }, { 2888, 37, 0 }, { 2648, 37, 1 }, { 2952, 37, 1 }, { 0, 0, 0 }, { 1200, 4, 0 },
        { 1200, 8, 1 }, { 0, 40, 1 },
    };
    for (unsigned i = 0; i < sizeof g / sizeof g[0]; i++) {
        gnss(g[i].mv, g[i].ma);
        sim_run_ms(3 * CYCLE);
        CHECK_EQ((pod_reg16(REG_STATUS) & ST_GNSS_BAD) != 0, g[i].bad);
    }
    gnss(0, 0);
    sim_run_ms(3 * CYCLE);
    CHECK_EQ(pod_reg16(REG_STATUS) & ST_GNSS_BAD, 0);
    CHECK_EQ(pod_reg16(REG_ALERT_LATCH) & (1u << 13), 0);
    /* +3V3_RF failing alone (only U410 sees it): STATUS[6] and the latch; the attenuators, which power up at
     * 31.75 dB when it returns, are sent again once U410 reads it back in range */
    pod_wreg16(REG_ATTEN_A, 40);
    sim_run_ms(2);
    CHECK_EQ(sim_atten(0), 40);
    pod_wreg16(REG_ALERT_LATCH, 0xFFFF);
    env.ldo_fail[1] = 1;
    sim_run_ms(3 * CYCLE);
    CHECK(pod_reg16(REG_STATUS) & ST_RAIL_BAD);
    CHECK(pod_reg16(REG_ALERT_LATCH) & ST_RAIL_BAD);
    CHECK_EQ(app_view()->rf_rail_ok, 0);
    CHECK_NEAR(pod_reg16(REG_RAIL + 4), 0, 8);
    CHECK_NEAR(s16(REG_RAIL_MA + 4), 0, 1);
    CHECK_EQ(pll_locked(), 1);                      /* the PLL's rail is fine: it carries on */
    env.ldo_fail[1] = 0;
    sim_run_ms(4 * CYCLE);
    CHECK_EQ(app_view()->rf_rail_ok, 1);
    CHECK_EQ(sim_atten(0), 40);
    CHECK_EQ(pod_reg16(REG_STATUS) & ST_RAIL_BAD, 0);
    /* the regulated rails at +-5 %: +2V5_CML at 2.40 V is in, 2.35 V out */
    env.v2v5_mv = 2400;
    sim_run_ms(3 * CYCLE);
    CHECK_EQ(pod_reg16(REG_STATUS) & ST_RAIL_BAD, 0);
    env.v2v5_mv = 2350;
    sim_run_ms(3 * CYCLE);
    CHECK(pod_reg16(REG_STATUS) & ST_RAIL_BAD);
    CHECK_NEAR(pod_reg16(REG_RAIL + 6), 2350, 8);
    env.v2v5_mv = 2500;
}

static void t_missing_and_wrong(void)
{
    /* a TMP1075 that does not answer: failed after three cycles, its reading withheld (8000h), the others fine */
    sim_reset();
    env.mon_nak[MON_U511] = 1;
    app_init();
    sim_run_ms(SIM_BOOT_MS + 3 * CYCLE);
    CHECK(pod_reg16(REG_FAULTS) & FAULT_MON(MON_U511));
    CHECK_EQ(pod_reg16(REG_FAULTS) & FAULT_MONS, FAULT_MON(MON_U511));
    CHECK(pod_reg16(REG_STATUS) & ST_MON_FAULT);
    CHECK(pod_reg16(REG_ALERT_LATCH) & ST_MON_FAULT);
    CHECK_EQ(pod_reg16(REG_TEMP_X + 2), MON_NA);
    CHECK_NEAR(s16(REG_TEMP_X + 0), 3000, 7);
    CHECK_NEAR(s16(REG_TEMP_X + 4), 6300, 7);
    /* it starts answering: eight good cycles clear the fault */
    env.mon_nak[MON_U511] = 0;
    sim_run_ms(4 * CYCLE);
    CHECK(pod_reg16(REG_FAULTS) & FAULT_MON(MON_U511));
    sim_run_ms(6 * CYCLE);
    CHECK_EQ(pod_reg16(REG_FAULTS) & FAULT_MONS, 0);
    CHECK_EQ(pod_reg16(REG_STATUS) & ST_MON_FAULT, 0);
    CHECK_NEAR(s16(REG_TEMP_X + 2), 6200, 7);

    /* U411 answers with the wrong ID: failed; +5V and the 3.3 V input fall back to the ADC, its other readings
     * are withheld, and an unknown +2V8_GNSS raises no GNSS fault (even one that would be bad) */
    sim_reset();
    env.mon_wrong_id[MON_U411] = 1;
    gnss(2500, 37);
    app_init();
    sim_run_ms(SIM_BOOT_MS + 3 * CYCLE);
    CHECK(pod_reg16(REG_FAULTS) & FAULT_MON(MON_U411));
    CHECK_NEAR(pod_reg16(REG_RAIL + 0), 5000, 5);
    CHECK_NEAR(pod_reg16(REG_RAIL + 8), 3300, 5);
    CHECK_EQ(pod_reg16(REG_RAIL_MA + 0), MON_NA);
    CHECK_EQ(pod_reg16(REG_RAIL_MA + 8), MON_NA);
    CHECK_EQ(pod_reg16(REG_GNSS_MV), MON_NA);
    CHECK_EQ(pod_reg16(REG_GNSS_MA), MON_NA);
    CHECK_EQ(pod_reg16(REG_POWER_IN_MW), MON_NA);
    CHECK_EQ(pod_reg16(REG_STATUS) & ST_GNSS_BAD, 0);
    CHECK_NEAR(s16(REG_RAIL_MA + 2), 70, 1);        /* U410 unaffected */

    /* U410 missing: its rails read 0 (+3V3_PLL, +3V3_RF) or the ADC's (+2V5_CML), its currents 8000h; the PLL and
     * the attenuators fall back to +5V in range for LDO_SETTLE_MS */
    sim_reset();
    env.mon_nak[MON_U410] = 1;
    app_init();
    sim_run_ms(SIM_BOOT_MS + 3 * CYCLE);
    CHECK(pod_reg16(REG_FAULTS) & FAULT_MON(MON_U410));
    CHECK_EQ(pod_reg16(REG_RAIL + 2), 0);
    CHECK_EQ(pod_reg16(REG_RAIL + 4), 0);
    CHECK_NEAR(pod_reg16(REG_RAIL + 6), 2500, 5);
    for (int r = 1; r <= 3; r++)
        CHECK_EQ(pod_reg16((uint8_t)(REG_RAIL_MA + 2 * r)), MON_NA);
    CHECK_EQ(pll_locked(), 1);
    CHECK_EQ(lmx.abs_max_violations, 0);
    CHECK_EQ(app_view()->rf_rail_ok, 1);
    CHECK_EQ(sim_i2c2_overlaps, 0);
}

static void t_ina_reconfigured(void)
{
    /* an INA3221 back at its reset configuration (a supply glitch): seen and rewritten on the next cycle */
    boot_settled();
    sim_ina_power_cycle(1);
    CHECK_EQ(sim_ina_config(1), 0x7127);
    sim_run_ms(CYCLE + 50);
    CHECK_EQ(monitor_ina_config_seen(1), 0x7127);
    CHECK_EQ(sim_ina_config(1), MON_INA_CONFIG);
    sim_run_ms(CYCLE);
    CHECK_EQ(monitor_ina_config_seen(1), MON_INA_CONFIG);
    CHECK_EQ(pod_reg16(REG_FAULTS) & FAULT_MONS, 0);
}

static void t_bus_shared(void)
{
    /* the TMP117s keep their 250 ms cycle with the telemetry on the same bus, and no transaction ever starts over
     * another */
    boot_settled();
    uint32_t t0 = tmp117_cycles(), m0 = monitor_cycles(), x0 = sim_i2c2_transactions;
    sim_run_ms(10000);
    CHECK_NEAR(tmp117_cycles() - t0, 10000 / TMP117_PERIOD_MS, 2);
    CHECK_NEAR(monitor_cycles() - m0, 10000 / MON_PERIOD_MS, 2);
    CHECK(sim_i2c2_transactions - x0 >= 40 * 4 + 40 * 14);
    CHECK_EQ(sim_i2c2_overlaps, 0);
    for (int k = 0; k < TMP117_N; k++)
        CHECK(tmp117_valid(k));
    /* slow transactions (10 ms each, the bus held throughout; a real one takes 0.5-2 ms at 100 kHz): the cycles now
     * collide and each waits its turn.  The TMP117s, the heaters' sensors, keep their rate; the telemetry, sharing the
     * bus with round seven's IMU at 50 Hz (sensors.c), stretches its cycles but completes them */
    env.i2c2_busy_polls = 10;
    uint32_t tk0 = sb_taken_count();
    t0 = tmp117_cycles();
    m0 = monitor_cycles();
    sim_run_ms(10000);
    CHECK(sb_taken_count() > tk0 + 20);
    CHECK_EQ(sim_i2c2_overlaps, 0);
    CHECK_NEAR(tmp117_cycles() - t0, 10000 / TMP117_PERIOD_MS, 3);
    printf("    10 ms transactions: %u telemetry cycles in 10 s\n", (unsigned)(monitor_cycles() - m0));
    CHECK(monitor_cycles() - m0 >= 15);
    for (int k = 0; k < TMP117_N; k++)
        CHECK(tmp117_valid(k));
    for (int k = 0; k < MON_NDEV; k++)
        CHECK(monitor_ok(k));
    env.i2c2_busy_polls = 1;
    /* sensbus itself, on an idle bus (no firmware running): a second owner is turned away while the first holds
     * the bus, and the bus is free after */
    sim_reset();
    sb_init();
    static uint8_t w[1] = { 0 }, r[2];
    CHECK_EQ(sb_start(SB_TMP117, 0x48, w, 1, r, 2, 0), SB_STARTED);
    CHECK_EQ(sb_start(SB_MONITOR, 0x40, w, 1, r, 2, 0), SB_TAKEN);
    CHECK_EQ(sb_owner(), SB_TMP117);
    while (sb_poll(SB_TMP117, 0) == I2CM_BUSY) { }
    CHECK_EQ(sb_owner(), SB_NONE);
    CHECK_EQ(sb_start(SB_MONITOR, 0x40, w, 1, r, 2, 0), SB_STARTED);
    CHECK_EQ(sb_poll(SB_TMP117, 0), I2CM_ERR);          /* not its transaction */
    while (sb_poll(SB_MONITOR, 0) == I2CM_BUSY) { }
    CHECK_EQ(sim_i2c2_overlaps, 0);
}

/* i2c_clear.h (2026-12-24): a part cut off in the middle of a transfer, by a reset of the pMCU alone.  It is at bit `bit`
 * of a byte it sends (9 = the master's acknowledge), or it holds the acknowledge of a byte it was sent.  It moves SDA when
 * SCL falls, takes the acknowledge when SCL rises, and only a START, a STOP or a missing acknowledge ends its transfer. */
static struct {
    int scl, sda, bit, sending, idle, clocks, dead;
    uint8_t byte;
} stuck;

static int stuck_holds(void)
{
    if (stuck.dead)
        return 1;
    if (stuck.idle)
        return 0;
    return stuck.sending ? stuck.bit < 9 && !((stuck.byte >> (8 - stuck.bit)) & 1) : stuck.bit == 9;
}
static int stuck_line(void) { return stuck.sda && !stuck_holds(); }
static void stuck_scl(int v)
{
    if (stuck.scl && !v) {                              /* falling: the next bit */
        if (++stuck.bit > 9)
            stuck.bit = 1;
        stuck.clocks++;
    } else if (!stuck.scl && v && stuck.sending && stuck.bit == 9 && stuck_line()) {
        stuck.idle = 1;                                 /* no acknowledge: it stops sending */
    }
    stuck.scl = v;
}
static void stuck_sda(int v)
{
    int was = stuck_line();
    stuck.sda = v;
    if (stuck.scl && was != stuck_line() && !stuck.dead)
        stuck.idle = 1;                                 /* START or STOP: every part listens for an address again */
}
static void stuck_wait(void) { }
static const i2c_lines_t stuck_io = { stuck_scl, stuck_sda, stuck_line, stuck_wait };

static void t_bus_cleared(void)
{
    for (int byte = 0; byte < 256; byte++)
        for (int bit = 1; bit <= 9; bit++)
            for (int sending = 0; sending < 2; sending++) {
                memset(&stuck, 0, sizeof stuck);
                stuck.scl = stuck.sda = 1;
                stuck.byte = (uint8_t)byte;
                stuck.bit = bit;
                stuck.sending = sending;
                int held = !stuck_line();
                CHECK_EQ(i2c_clear(&stuck_io), 1);
                CHECK_EQ(stuck_line(), 1);              /* the bus is free */
                CHECK(stuck.clocks <= 9);
                CHECK(held ? stuck.idle : !stuck.clocks);       /* idle again; a free bus is not touched */
                CHECK(stuck.scl && stuck.sda);
            }
    memset(&stuck, 0, sizeof stuck);
    stuck.scl = stuck.sda = 1;
    stuck.dead = 1;                                     /* a short: said, and it ends */
    CHECK_EQ(i2c_clear(&stuck_io), 0);
    CHECK(stuck.clocks <= 9 && stuck.scl && stuck.sda);
}

TESTS(monitor_tests) = {
    T(t_bus_cleared), T(t_devices_and_readings), T(t_limits), T(t_missing_and_wrong), T(t_ina_reconfigured), T(t_bus_shared),
    { 0, 0 },
};
