/* test_boot.c - what the firmware does first, for the board's safety (RC2.1 and RC3):
 *   - the heater arm line (RC3): HEAT_ARM raised only after the TMP117s' limits are checked, THERM_N not taken for a
 *     trip before that, a fault (HEAT_STATE[6]) and an override (CONTROL[12]) when a sensor's limits cannot be
 *     verified, dropped by every reset and on the way into the ROM bootloader;
 *   - RC2.1, which has no arm line: armed from the start, THERM_N a trip as before;
 *   - the LEDs' polarity (RC3: LED_LOCK sinks; the HEAT LED is HEAT_ARM itself). */
#include <stdio.h>
#include "t.h"
#include "sim.h"
#include "app.h"
#include "config.h"
#include "regs.h"
#include "heater.h"
#include "tmp117.h"

static double heat_total(void)
{
    double p = 0;
    for (int k = 0; k < HEATER_N; k++)
        p += sim_heater_mw(k);
    return p;
}

static void t_leds(void)
{
    /* LED_LOCK lit once locked; dark at reset, whatever the pin's polarity (RC3: lit by a low pin) */
    sim_reset();
    CHECK_EQ(sim_led(PIN_LED_LOCK), 0);
    app_init();
    CHECK_EQ(sim_led(PIN_LED_LOCK), 0);
    sim_run_ms(SIM_BOOT_MS + 200);
    CHECK_EQ(sim_led(PIN_LED_LOCK), 1);
#ifdef LED_ACTIVE_LOW
    CHECK_EQ(sim_pin(PIN_LED_LOCK), 0);                 /* the pin sinks its LED */
#else
    CHECK_EQ(sim_pin(PIN_LED_LOCK), 1);
#endif
#ifndef NO_LED_HEAT
    CHECK_EQ(sim_led(PIN_LED_HEAT) | 1, 1);
    pod_wreg16(REG_CONTROL, CONTROL_DEFAULT);           /* heaters off: LED_HEAT dark */
    sim_run_ms(700);
    CHECK_EQ(sim_led(PIN_LED_HEAT), 0);
    CHECK_EQ(sim_pin(PIN_LED_HEAT), LED_LEVEL(0));
#endif
}

#ifdef HEAT_ARM_PIN
static void fresh_sensors(void)
{
    for (int k = 0; k < 4; k++)
        sim_tmp117_eeprom(k, TMP117_FACTORY_CONFIG, TMP117_FACTORY_THIGH, TMP117_FACTORY_TLOW);
}

static int armed_low_seen, therm_seen, heat_before_arm;
static void arm_tick(void)
{
    if (!sim_pin(PIN_HEAT_ARM)) {
        armed_low_seen++;
        if (heat_total() > 0.0)
            heat_before_arm = 1;
    }
    if (app_view()->therm || (app_view()->status & ST_THERM) || (app_view()->alert_latch & ST_THERM))
        therm_seen = 1;
}

static void t_arm(void)
{
    /* a board in service: HEAT_ARM low through the TMP117s' boot check, high after it; THERM_N low meanwhile is not
     * a trip (no STATUS[12], nothing latched); no heater current before it */
    sim_reset();
    CHECK_EQ(sim_pin(PIN_HEAT_ARM), 0);
    CHECK_EQ(sim_therm_n(), 0);                         /* its pull-up hangs from HEAT_ARM */
    armed_low_seen = therm_seen = heat_before_arm = 0;
    app_init();
    sim_tick_hook = arm_tick;
    sim_run_ms(2000);
    sim_tick_hook = 0;
    CHECK(armed_low_seen > 0);                          /* it did wait for the check */
    CHECK_EQ(sim_pin(PIN_HEAT_ARM), 1);
    CHECK_EQ(sim_therm_n(), 1);
    CHECK_EQ(therm_seen, 0);
    CHECK_EQ(heat_before_arm, 0);
    CHECK(pod_reg16(REG_HEAT_STATE) & HS_ARMED);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_NOT_ARMED, 0);
    CHECK_EQ(pod_reg16(REG_ALERT_LATCH) & (ST_THERM | ST_HEATER_FAULT), 0);
    sim_run_ms(5000);
    CHECK(heat_total() > 1000.0);                       /* and the loops heat (a cold board, heaters on) */
    /* armed, a sensor above 85 C is a trip as before */
    env.temp_c[1] = 90.0;
    sim_run_ms(1500);
    CHECK_EQ(sim_therm_n(), 0);
    CHECK(pod_reg16(REG_STATUS) & ST_THERM);
    CHECK_EQ(heat_total(), 0.0);
    env.temp_c[1] = 25.0;

    /* new sensors (factory EEPROM): programmed and verified first, then armed */
    sim_reset();
    fresh_sensors();
    armed_low_seen = therm_seen = heat_before_arm = 0;
    app_init();
    sim_tick_hook = arm_tick;
    sim_run_ms(40);
    CHECK_EQ(sim_pin(PIN_HEAT_ARM), 0);                 /* still programming */
    sim_run_ms(2000);
    sim_tick_hook = 0;
    CHECK_EQ(pod_reg16(REG_TMP117_EEPROM), 0x2222);
    CHECK_EQ(sim_pin(PIN_HEAT_ARM), 1);
    CHECK_EQ(heat_before_arm, 0);
    CHECK_EQ(therm_seen, 0);

    /* every reset drops it at once, the watchdog's included, and it stays down until the check has run again */
    sim_boot();
    sim_run_ms(8000);
    CHECK(heat_total() > 1000.0);
    armed_low_seen = heat_before_arm = 0;
    sim_tick_hook = arm_tick;
    sim_mcu_reset(RESET_CAUSE_WATCHDOG);
    CHECK_EQ(sim_pin(PIN_HEAT_ARM), 0);
    CHECK_EQ(heat_total(), 0.0);
    sim_run_ms(2000);
    sim_tick_hook = 0;
    CHECK(armed_low_seen > 0);
    CHECK_EQ(heat_before_arm, 0);
    CHECK_EQ(sim_pin(PIN_HEAT_ARM), 1);
    /* the way into the ROM bootloader (BOOT_KEY) leaves it low as well */
    sim_boot_req_arm = 1;
    pod_wreg16(REG_BOOT_KEY, BOOT_KEY_VALUE);
    sim_run_ms(5);
    CHECK_EQ(sim_bootloader_requested, 1);
    CHECK_EQ(sim_boot_req_arm, 0);                      /* (the model's firmware runs on; on the chip this is a reset) */
}

static void t_arm_unverified(void)
{
    /* a sensor whose EEPROM will not take the limits: not armed, said so (HEAT_STATE[6], STATUS[11], latched), no heat
     * however cold the board; CONTROL[12] arms it all the same */
    sim_reset();
    fresh_sensors();
    tmp117m[2].ee_stuck = 1;
    app_init();
    sim_run_ms(5000);
    CHECK_EQ(pod_reg16(REG_TMP117_EEPROM), 0x2322);
    CHECK_EQ(sim_pin(PIN_HEAT_ARM), 0);
    CHECK(pod_reg16(REG_HEAT_STATE) & HS_NOT_ARMED);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_ARMED, 0);
    CHECK(pod_reg16(REG_STATUS) & ST_HEATER_FAULT);
    CHECK(pod_reg16(REG_ALERT_LATCH) & ST_HEATER_FAULT);
    CHECK_EQ(pod_reg16(REG_STATUS) & ST_THERM, 0);      /* THERM_N is low, and that is not a trip */
    CHECK_EQ(pod_reg16(REG_ALERT_LATCH) & ST_THERM, 0);
    CHECK_EQ(heat_total(), 0.0);
    for (int k = 0; k < HEATER_N; k++)
        CHECK_EQ(pod_reg16((uint16_t)(REG_HEATER_MW + 2 * k)), 0);     /* the loops held, not wound up */
    sim_run_ms(20000);
    CHECK_EQ(heat_total(), 0.0);
    pod_wreg16(REG_CONTROL, CONTROL_RUN | CTL_ARM_FORCE);
    sim_run_ms(3000);
    CHECK_EQ(sim_pin(PIN_HEAT_ARM), 1);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_NOT_ARMED, 0);
    CHECK(pod_reg16(REG_HEAT_STATE) & HS_ARMED);
    sim_run_ms(5000);
    CHECK(heat_total() > 1000.0);

    /* a sensor that does not answer cannot be checked and cannot heat (its loop is off): the others arm */
    sim_reset();
    env.tmp117_nak[3] = 1;
    app_init();
    sim_run_ms(3000);
    CHECK_EQ(pod_reg16(REG_TMP117_EEPROM) >> 12, TMP117_EE_ABSENT);
    CHECK_EQ(sim_pin(PIN_HEAT_ARM), 1);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_NOT_ARMED, 0);
    /* none answers: nothing to regulate on, not armed */
    sim_reset();
    for (int k = 0; k < 4; k++)
        env.tmp117_nak[k] = 1;
    app_init();
    sim_run_ms(3000);
    CHECK_EQ(sim_pin(PIN_HEAT_ARM), 0);
    CHECK(pod_reg16(REG_HEAT_STATE) & HS_NOT_ARMED);
    CHECK_EQ(heat_total(), 0.0);
}
#else
static void t_no_arm_line(void)
{
    /* RC2.1: no arm line, so armed from the start; THERM_N low is a trip at once, and CONTROL[12] does nothing */
    sim_boot();
    sim_run_ms(SIM_BOOT_MS + 2000);
    CHECK(pod_reg16(REG_HEAT_STATE) & HS_ARMED);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_NOT_ARMED, 0);
    sim_run_ms(5000);
    CHECK(heat_total() > 1000.0);
    env.temp_c[0] = 90.0;
    sim_run_ms(1500);
    CHECK(pod_reg16(REG_STATUS) & ST_THERM);
    CHECK_EQ(heat_total(), 0.0);
    env.temp_c[0] = 25.0;
    /* new sensors whose EEPROM will not take the limits: STATUS[10]'s business (test_tmp117.c), not the arm's */
    sim_reset();
    for (int k = 0; k < 4; k++)
        sim_tmp117_eeprom(k, TMP117_FACTORY_CONFIG, TMP117_FACTORY_THIGH, TMP117_FACTORY_TLOW);
    tmp117m[2].ee_stuck = 1;
    app_init();
    sim_run_ms(5000);
    CHECK(pod_reg16(REG_HEAT_STATE) & HS_ARMED);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_NOT_ARMED, 0);
    uint16_t bw = pod_reg16(REG_BAD_WRITES);
    pod_wreg16(REG_CONTROL, CONTROL_RUN | CTL_ARM_FORCE);
    sim_run_ms(5);
    CHECK_EQ(pod_reg16(REG_BAD_WRITES), bw);
    CHECK_EQ(pod_reg16(REG_CONTROL), CONTROL_RUN | CTL_ARM_FORCE);
}
#endif

static void t_stuck_loop(void)
{
    /* the stuck-loop trip (config.h HEATER_STUCK_*): a set line driven high with the loop commanding nothing */
    sim_boot();
    sim_run_ms(SIM_BOOT_MS + 3000);
    pod_wreg16(REG_CONTROL, CONTROL_DEFAULT);           /* heaters off: every command 0 */
    sim_run_ms(3000);
    CHECK_EQ(heat_total(), 0.0);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_STUCK_ANY, 0);
    env.heater_stuck[2] = 0.5;                          /* half of full scale: 0.20 A on RC2.1, 0.28 A on RC3 */
    sim_run_ms(1900);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_STUCK_ANY, 0);      /* not before 2 s ... */
    CHECK(sim_heater_ma(2) > 150.0);
    sim_run_ms(250);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_STUCK_ANY, HS_STUCK(2));    /* ... but by 2 s and one scan */
    CHECK(pod_reg16(REG_STATUS) & ST_HEATER_FAULT);
    CHECK(pod_reg16(REG_ALERT_LATCH) & ST_HEATER_FAULT);
#ifdef HEAT_ARM_PIN
    CHECK_EQ(sim_pin(PIN_HEAT_ARM), 0);                 /* RC3: the arm line down shuts every gate, the stuck one's too */
    CHECK_EQ(heat_total(), 0.0);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_ARMED, 0);
#else
    CHECK(sim_heater_ma(2) > 150.0);                    /* RC2.1: nothing on the board can cut a stuck set line but the
                                                         * TMP117s' 85 C (test_tmp117.c) */
#endif
    /* latched: the heaters commanded on, even the override, do not bring it back */
    pod_wreg16(REG_CONTROL, CONTROL_RUN | CTL_ARM_FORCE);
    sim_run_ms(20000);
    for (int k = 0; k < HEATER_N; k++)
        if (k != 2)
            CHECK_EQ(sim_heater_mw(k), 0.0);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_STUCK_ANY, HS_STUCK(2));
#ifdef HEAT_ARM_PIN
    CHECK_EQ(sim_pin(PIN_HEAT_ARM), 0);
#endif
    /* a reset, the fault gone: armed and heating again */
    env.heater_stuck[2] = 0.0;
    sim_mcu_reset(RESET_CAUSE_PIN);
    sim_run_ms(SIM_BOOT_MS + 5000);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_STUCK_ANY, 0);
    CHECK(pod_reg16(REG_HEAT_STATE) & HS_ARMED);
    CHECK(heat_total() > 1000.0);
    /* a stuck line while the loops heat: over the command by more than 50 mA trips it too */
    env.heater_stuck[1] = 1.0;
    sim_run_ms(2300);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_STUCK_ANY, HS_STUCK(1));
    env.heater_stuck[1] = 0.0;
}

static void t_keys(void)
{
    /* the command keys (REG_BOOT_KEY) and the parked bit (HEAT_STATE[7]) */
    sim_boot();
    sim_run_ms(SIM_BOOT_MS + 3000);
    /* parked: TX_EN low, CONTROL[0] and [1] clear, both attenuators at 127 (their power-up value) */
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_PARKED, 0);         /* in service the heaters start by themselves */
    pod_wreg16(REG_CONTROL, CONTROL_DEFAULT);
    sim_run_ms(2);
    CHECK(pod_reg16(REG_HEAT_STATE) & HS_PARKED);
    pod_wreg16(REG_ATTEN_A, 100);
    sim_run_ms(2);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_PARKED, 0);
    pod_wreg16(REG_ATTEN_A, 127);
    sim_run_ms(2);
    CHECK(pod_reg16(REG_HEAT_STATE) & HS_PARKED);
    env.tx_en = 1;
    sim_run_ms(2);
    CHECK_EQ(pod_reg16(REG_HEAT_STATE) & HS_PARKED, 0);
    env.tx_en = 0;
    pod_wreg16(REG_CONTROL, CONTROL_RUN);
    sim_run_ms(3000);
    /* identify: the LEDs flash together at 4 Hz for 10 s, then go back to what they showed */
    uint16_t bw = pod_reg16(REG_BAD_WRITES);
    pod_wreg16(REG_BOOT_KEY, KEY_IDENTIFY);
    int lock_edges = 0, last = sim_led(PIN_LED_LOCK);
    for (int ms = 0; ms < 9000; ms++) {
        sim_run_ms(1);
        if (sim_led(PIN_LED_LOCK) != last) {
            lock_edges++;
            last = sim_led(PIN_LED_LOCK);
        }
    }
    CHECK(lock_edges >= 70 && lock_edges <= 74);                /* 8 edges a second */
    sim_run_ms(1500);
    CHECK_EQ(sim_led(PIN_LED_LOCK), 1);                         /* locked: steady again */
    CHECK_EQ(pod_reg16(REG_BAD_WRITES), bw);
    pod_wreg16(REG_BOOT_KEY, 0x1234);                           /* not a key */
    sim_run_ms(2);
    CHECK_EQ(pod_reg16(REG_BAD_WRITES), bw + 1);
    CHECK_EQ(sim_bootloader_requested, 0);
    /* the watchdog test: everything safe at once, then no more kicks */
    pod_wreg16(REG_CONTROL, CONTROL_RUN | CTL_OUTPUT_EN);
    sim_run_ms(5000);
    sim_watchdog_max_gap_ms = 0;
    pod_wreg16(REG_BOOT_KEY, KEY_WDT_TEST);
    sim_run_ms(2);
    CHECK_EQ(sim_pin(PIN_FF_EN_A) | sim_pin(PIN_FF_EN_B), 0);
    CHECK_EQ(sim_pin(PIN_PLL_CE), 0);
    for (int k = 0; k < 4; k++)
        CHECK_EQ(sim_heater_mw(k), 0.0);
#ifdef HEAT_ARM_PIN
    CHECK_EQ(sim_pin(PIN_HEAT_ARM), 0);
#endif
    sim_run_ms(600);
    CHECK(sim_watchdog_idle_ms() >= 500);                       /* the chip's IWDG (500 ms) would have fired */
    for (int k = 0; k < 4; k++)
        CHECK_EQ(sim_heater_mw(k), 0.0);
    sim_mcu_reset(RESET_CAUSE_WATCHDOG);
    sim_run_ms(SIM_BOOT_MS + 100);
    CHECK_EQ(pod_reg16(REG_RESET_CAUSE), RESET_CAUSE_WATCHDOG);
    CHECK_EQ(pod_reg16(REG_CONTROL) & CTL_OUTPUT_EN, 0);       /* back with its outputs off */
}

TESTS(boot_tests) = {
    T(t_leds),
#ifdef HEAT_ARM_PIN
    T(t_arm), T(t_arm_unverified),
#else
    T(t_no_arm_line),
#endif
    T(t_stuck_loop), T(t_keys), { 0, 0 }
};
