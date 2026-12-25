/* test_hw.c - what only the emulated chip can show: src/target/hw_stm32.c, the startup code and the linker script. */
#include <stdio.h>
#include <string.h>
#include "app.h"
#include "chip.h"
#include "config.h"
#include "regs.h"
#include "sim.h"
#include "t.h"

extern int emu_up, emu_resets[3];
extern double emu_boot_ms;
uint32_t emu_call(const char *name, uint32_t a, uint32_t b, uint32_t c, uint32_t d);

static void t_power_on(void)
{
    sim_reset();
    sim_cal_proven();
    app_init();
    CHECK(emu_up);
    CHECK(emu_boot_ms < 50.0);
    CHECK_EQ(chip_faults, 0u);
    sim_run_ms(SIM_BOOT_MS + 500);
    CHECK(lmx.powered && lmx.locked);
    CHECK_EQ(lmx.bad_frames, 0u);
    CHECK_EQ(lmx.abs_max_violations, 0u);
    CHECK_EQ(lmx.prog_before_ce_wait, 0u);
    CHECK(chip_spi_bytes > 100 && chip_scans > 100 && chip_i2c2_done > 50);     /* they really ran */
    CHECK_EQ(i2cs_model_addr(), 0x31);                                         /* Port B's R_GA */
    printf("    main loop %.2f ms after the reset; %u SPI bytes, %u ADC scans, %u I2C2 transfers\n", emu_boot_ms,
           chip_spi_bytes, chip_scans, chip_i2c2_done);
}

static void t_bus(void)
{
    uint8_t b[64];
    sim_boot();
    sim_run_ms(SIM_BOOT_MS + 1500);
    CHECK_EQ(pod_read(0x0000, b, 32), 32);
    for (int i = 0; i < 4; i++)
        CHECK_NEAR((int16_t)pod_reg16((uint16_t)(REG_TEMP + 2 * i)), 2500, 3);
    /* a write acts by itself, with no later transaction to push it: the STOP's own interrupt */
    pod_wreg16(REG_ATTEN_A, 40);
    sim_run_ms(5);
    CHECK_EQ(sim_atten(0), 40);
    /* the rails by way of the ADC, its reference (VREFINT, the factory's calibration) and the dividers on the board */
    env.vio_mv = 3300;
    env.v5_mv = 4900;
    env.vdda_mv = 3240;
    sim_run_ms(300);
    CHECK_NEAR(pod_reg16(REG_RAIL), 4900, 15);
    CHECK_NEAR(pod_reg16(REG_RAIL + 6), env.v2v5_mv, 8);
    CHECK_NEAR(pod_reg16(REG_RAIL + 8), 3240, 10);
    CHECK_NEAR(pod_reg16(REG_RAIL + 10), 3300, 10);
    CHECK_EQ(chip_faults, 0u);
}

static void t_pps(void)
{
    sim_boot();
    sim_run_ms(100);
    uint32_t n0 = emu_call("hw_pps_count", 0, 0, 0, 0);
    for (int i = 0; i < 5; i++) { env.pps_edges++; sim_run_ms(20); }
    CHECK_EQ(emu_call("hw_pps_count", 0, 0, 0, 0) - n0, 5u);
}

static void t_watchdog(void)
{

    sim_boot();
    sim_run_ms(300);
    CHECK_NEAR(chip_watchdog_ms(), WATCHDOG_MS, 0.02 * WATCHDOG_MS);
    int r0 = emu_resets[0];
    uint32_t pc = cpu.r[15];
    (void)pc;
    cpu.primask = 1;                                    /* the program hangs: a loop with the interrupts off */
    cpu.r[15] = 0x20008000u;
    ram[0x8000] = 0xFE; ram[0x8001] = 0xE7;             /* b . */
    sim_run_ms(WATCHDOG_MS + 100);
    CHECK_EQ(emu_resets[0], r0 + 1);
    CHECK(emu_up);
    CHECK_EQ(emu_call("hw_reset_cause", 0, 0, 0, 0), RESET_CAUSE_WATCHDOG);
    CHECK_EQ(chip_faults, 0u);
}

static void t_stuck_bus(void)
{
    /* a pMCU-only reset in the middle of a read: a sensor holds SDA until it has had its clocks */
    sim_reset();
    chip_sda_stuck = 7;
    app_init();
    CHECK(emu_up);
    CHECK_EQ(chip_sda_stuck, 0);
    sim_run_ms(SIM_BOOT_MS + 1500);
    CHECK_NEAR((int16_t)pod_reg16(REG_TEMP), 2500, 3);
    CHECK_EQ(chip_faults, 0u);
    chip_sda_stuck = 0;
}

static void t_nack(void)
{
    /* a part refuses the first data byte of a write: the next one waits in TXDR by then, and must not go out with the
     * next transfer */
    sim_boot();
    sim_run_ms(SIM_BOOT_MS + 1500);
    for (int i = 0; i < 5; i++) {
        chip_i2c2_nack = 1;
        sim_run_ms(700);
        CHECK_EQ(chip_i2c2_nack, 0);                    /* it came to that */
    }
    sim_run_ms(3000);
    for (int k = 0; k < 4; k++)
        CHECK_NEAR((int16_t)pod_reg16((uint16_t)(REG_TEMP + 2 * k)), 2500, 3);
    CHECK_EQ(pod_reg16(REG_FAULTS) & (FAULT_SENSORS | FAULT_MONS), 0);
    CHECK_EQ(chip_faults, 0u);
}

static void t_reset_cause(void)
{
    static const int cause[] = { RESET_CAUSE_POWER, RESET_CAUSE_WATCHDOG, RESET_CAUSE_PIN, RESET_CAUSE_SOFTWARE, RESET_CAUSE_PIN };
    sim_boot();
    for (unsigned i = 0; i < sizeof cause / sizeof cause[0]; i++) {
        sim_mcu_reset((uint8_t)cause[i]);
        sim_run_ms(20);
        CHECK_EQ(emu_call("hw_reset_cause", 0, 0, 0, 0), cause[i]);
    }
}

static void t_empty_flag(void)
{
    sim_reset();
    chip_empty_flag(1);
    app_init();
    CHECK_EQ(chip_empty(), 0);
    CHECK_EQ(chip_faults, 0u);
}

static void t_sleepless(void)
{
    /* ten seconds, an ear on everything */
    sim_boot();
    sim_watchdog_max_gap_ms = 0;
    sim_run_ms(10000);
    CHECK(sim_watchdog_max_gap_ms < WATCHDOG_MS / 2);
    CHECK_EQ(pod_reg32(REG_UPTIME_S) & 0xFFFFFF, 10u);
    CHECK_EQ(chip_faults, 0u);
}

static void t_round(void)
{
    /* a round of the main loop is shorter than one scan of the ADC (11 channels x 16 x 173 clocks at 8 MHz = 3.8 ms):
     * no scan is lost, and VIO's loss is seen in the scan after it.  Everything on: the sensors' arithmetic, the
     * outputs, the PLL programmed again */
    sim_reset();
    sim_cal_proven();
    app_init();
    sim_run_ms(SIM_BOOT_MS);
    env.vio_mv = 3300;
    env.tx_en = 1;
    for (int k = 0; k < 4; k++)
        env.temp_c[k] = 65.0;                           /* warm: the outputs may come on */
    pod_wreg16(REG_CONTROL, CONTROL_RUN | CTL_OUTPUT_EN);
    sim_run_ms(3000);
    CHECK(sim_pin(PIN_FF_EN_A) && sim_pin(PIN_FF_EN_B) && sim_refbuf() == REFBUF_INPUT);
    cpu_watch_max = 0;
    uint32_t s0 = chip_scans;
    for (int i = 0; i < 6; i++) {
        sim_run_ms(1000);
        pod_wreg16(REG_CONTROL, CONTROL_RUN | CTL_OUTPUT_EN | CTL_PLL_REPROG);
    }
    CHECK(cpu_watch_max / 16 < 3800);
    CHECK(chip_scans - s0 >= 6000 / 4);
    /* VIO gone: off after two bad scans (config.h VIO_BAD_SCANS).  A loss just after VIO's own conversion costs the rest
     * of that scan too, and each scan can wait a round of the loop for its start */
    double round_us = cpu_watch_max / 16.0;
    sim_run_ms(500);
    env.vio_mv = 0;
    uint64_t t0 = sim_us;
    while (sim_refbuf() != REFBUF_HIZ && sim_us - t0 < 50000) sim_advance_us(100);
    printf("    the longest round %.2f ms; REFCLK off %.1f ms after VIO\n", cpu_watch_max / 16000.0, (sim_us - t0) / 1000.0);
    CHECK(sim_us - t0 < 3 * (3800 + round_us));
    CHECK_EQ(chip_faults, 0u);
}

static void t_heaters(void)
{
    /* cold: all four groups heat, each by its own timer channel, pin and net, and the current comes back through its own
     * ADC channel */
    sim_boot();
    for (int k = 0; k < 4; k++)
        env.temp_c[k] = 25.0;
    pod_wreg16(REG_CONTROL, CONTROL_RUN);
    sim_run_ms(6000);
    CHECK_EQ(sim_pin(PIN_HEAT_ARM), 1);
    for (int k = 0; k < 4; k++) {
        CHECK(sim_pwm(k) > 0);
        CHECK(sim_heater_ma(k) > 20.0);
    }
    env.temp_c[2] = 80.0;                               /* one zone hot: its group stops, the others do not */
    sim_run_ms(8000);                                   /* 200 mW a second down, as it came up in 6 s */
    CHECK_EQ(sim_pwm(2), 0);
    CHECK(sim_pwm(0) > 0 && sim_pwm(1) > 0 && sim_pwm(3) > 0);
    env.temp_c[2] = 25.0;
    CHECK_EQ(chip_faults, 0u);
}

static void t_cal_save(void)
{
    sim_boot();
    sim_run_ms(300);
    pod_wreg16(REG_CAL + CAL_TEMP_OFFSET(2), 50);
    int s0 = sim_cal_saves;
    pod_wreg16(REG_CONTROL, CONTROL_RUN | CTL_CAL_SAVE);
    sim_run_ms(60);
    CHECK_EQ(sim_cal_saves, s0 + 1);
    CHECK_EQ(sim_cal_flash[CAL_TEMP_OFFSET(2)], 50);
    CHECK_EQ(pod_reg16(REG_CONTROL) & CTL_CAL_SAVE, 0);
    sim_mcu_reset(RESET_CAUSE_PIN);                     /* and it is read back after a reset */
    sim_run_ms(300);
    CHECK_EQ(pod_reg16(REG_CAL + CAL_TEMP_OFFSET(2)), 50);
    CHECK_EQ(pod_reg16(REG_FAULTS) & FAULT_CAL, 0);
    CHECK_EQ(chip_faults, 0u);
}

static void t_bootloader(void)
{
    sim_boot();
    sim_run_ms(SIM_BOOT_MS + 300);
    int r0 = emu_resets[1], b0 = emu_resets[2];
    pod_wreg16(REG_BOOT_KEY, 0xB007);
    sim_run_ms(20);
    CHECK_EQ(emu_resets[1], r0 + 1);
    CHECK_EQ(emu_resets[2], b0 + 1);                    /* in the ROM, every peripheral as after a reset */
    CHECK_EQ(sim_boot_req_ff_en | sim_boot_req_ce | sim_boot_req_arm, 0);
    CHECK_EQ(sim_boot_req_refbuf, REFBUF_HIZ);
    CHECK_EQ(chip_faults, 0u);
    sim_boot();                                         /* a power cycle: the program again */
    CHECK(emu_up);
}

const t_case hw_tests[] = { T(t_power_on), T(t_bus), T(t_pps), T(t_watchdog), T(t_stuck_bus), T(t_nack), T(t_reset_cause), T(t_empty_flag),
                            T(t_round), T(t_heaters), T(t_cal_save), T(t_bootloader), T(t_sleepless), { 0, 0 } };
