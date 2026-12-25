/* app.c - the pod's supervisor.
 *
 * With no host at all, from power-up:
 *   - outputs muted (FF_EN_A/B low), the LMK1D1204's IN_SEL high-impedance (REFCLK and P2C_CLK static),
 *     ALERT_N released, heaters at zero;
 *   - R_GA read on the ADC; once three scans agree on a valid address the I2C1 slave answers there;
 *   - +5V in range for LDO_SETTLE_MS (250 ms: +3V3_PLL and +3V3_RF are unmonitored LDOs from +5V with a ~100 ms soft
 *     start): PLL_CE high, the LMX2572 programmed for REF_HZ (10 MHz), trying 25/50/100 MHz in turn until one locks
 *     (unless the host has written REF_HZ); SysRefReq rises after lock; and both attenuators set to ATTEN_A/B
 *     (31.75 dB at power-up).  A +5V scan out of range parks the PLL and its SPI at once;
 *   - the four heater loops start (CONTROL[1] defaults to 1), loop k on TMP117 k;
 *   - VIO inside the DNA's range for 100 ms: IN_SEL driven, REFCLK and P2C_CLK run (once the PLL has locked);
 *     VIO leaving the range: IN_SEL back to high-impedance and the outputs muted, at once.
 * The flip-flops run when AND(TX_EN, FF_EN_x) is high: FF_EN_A/B high = run (100 k pull-downs keep them muted while
 * the pMCU is in reset).  The pMCU's half needs CONTROL[0] from the host, VIO good, lock, no over-temperature and
 * the end of warm-up; TX_EN from the FPGA is the other half.
 * THERM_N (PB11) is the TMP117s' ALERT pins wire-ORed: low when a sensor is above 85 C (until it falls below
 * 80 C), and it cuts the heater PWMs in hardware.  The firmware reports it (STATUS[12]), pulls ALERT_N (not
 * maskable) and holds its loops off meanwhile.  tmp117.c programs those limits into the sensors' EEPROM at boot.
 * The LTC6957-1's input filter (REF_FILTA, PC6; FILTB is strapped high) follows the reference the PLL is programmed
 * for, unless the host has set it (REF_FILT).
 * Band select: each channel's V1/V2 lines (BAND_A_V1/V2 on PB12/PC15, BAND_B_V1/V2 on PB10/PC7) start where their
 * pulls hold them before the pMCU runs: channel A's up (H H, row C 900-1875 MHz), channel B's down (L L, row D
 * 200-1875 MHz; the channels are mirror images, so B's rows sit on other throws).  Both rows stop GNSS L1.  A host
 * write to BAND moves a channel only with that channel muted: FF_EN_x low, V1, V2 (BAND_EDGE_GAP_US later if both
 * move), a wait of BAND_SETTLE_US for its two PE42540s, FF_EN_x back as it was.  BAND_DRIVEN reports the rows the
 * lines now select.
 * The GNSS front ends (their LNAs, samplers and RX muxes) are the carrier's: S_RX_SEL (S9 on RC3, S2 on RC2.1) and
 * S_GNSS_EN (S7 on RC3, S3 on RC2.1) come from the Brain-1's gateware and reach no pMCU pin.  The pMCU only watches
 * the LNAs' rail, +2V8_GNSS, on U411.
 * The TX LED is no longer the pMCU's: it shows TX_EN_3V3 directly, in hardware. */
#include <string.h>
#include "app.h"
#include "board.h"
#include "config.h"
#include "dna.h"
#include "heater.h"
#include "lmx2572.h"
#include "pe43711.h"
#include "regs.h"
#include "rga.h"
#include "monitor.h"
#include "sensbus.h"
#include "szg_slave.h"
#include "sensors.h"
#include "tmp117.h"

/* ALERT_LATCH bits use the STATUS positions of the conditions behind them */
#define AL_LOCK_LOST   ST_PLL_LOCKED
#define AL_ZONE        ST_ZONE_OK
#define AL_ALWAYS      (ST_RAIL_BAD | ST_OVERTEMP | ST_SENSOR_FAULT | ST_HEATER_FAULT | ST_THERM | ST_MON_FAULT | \
                        ST_GNSS_BAD)

static app_view_t v;
static uint16_t codes[ADC_NCH];
static int have_tm;
static uint8_t rga_cand, rga_count;
static uint32_t vio_in_since;
static uint8_t vio_in_valid, vio_bad_scans;
static uint8_t rail_bad_scans, rail_good_scans;
static uint8_t adc_rail_bad;            /* the ADC's check (every 5 ms): +5V, +2V5_CML, +3V3 */
static uint8_t ldo_in_ok;               /* the LDOs' input: +5V, or on RC3 a synthesizer that still reports lock */
static uint8_t v5_ok, v5_settled, v5_in_valid;  /* the ADC's +5V: in range now; in range for LDO_SETTLE_MS */
static uint32_t v5_in_since;
static uint8_t pll_rail_ok, rf_rail_ok, rf_was_ok;     /* +3V3_PLL, +3V3_RF up (rail_gates()) */
typedef struct { uint8_t on, n; } flag_t;              /* a condition held for MON_BAD_CYCLES cycles, either way */
static flag_t mon_rail_bad, gnss_bad;
static uint8_t atten_pending;           /* bit 0 A, bit 1 B: to (re)send when the SPI and +3V3_RF are up */
static uint16_t last_losses;
static uint32_t overtemp_clear_since;
static uint8_t overtemp_clear_valid;
static uint32_t warmup_start;
static uint8_t warmup_done;
static uint8_t heaters_were_on;
static uint8_t zone_was_ok, zone_out;
static uint32_t heater_fault_since[HEATER_N];
static uint8_t heater_fault_timing[HEATER_N];
static uint16_t faults;
static uint32_t last_step_ms;
static uint8_t ref_from_host;
static uint16_t gain_pct = 100;
static uint8_t band_now;                /* BAND's layout: the rows V1/V2 now select */
#ifdef HEAT_ARM_PIN
static uint8_t heat_armed;              /* HEAT_ARM is high (config.h, RC3); low again only by a reset */
static uint8_t arm_fault;               /* the boot check is over and it is still low (HEAT_STATE[6]) */
#else
#define heat_armed 1                    /* RC2.1: no arm line, THERM_N's pull-up is always fed */
#define arm_fault 0
#endif
/* the stuck-loop trip (config.h HEATER_STUCK_*): latched until a reset */
static uint8_t stuck_mask, stuck_timing[HEATER_N];
static uint32_t stuck_since[HEATER_N];
/* the command keys (REG_BOOT_KEY): the watchdog test, and identify's LED flashing until identify_until */
static uint8_t wdt_test, identifying;
static uint32_t identify_until;
/* "a loop at its floor or its limit" and "ready to map" (config.h; HEAT_STATE) */
static flag_t at_limit;
static uint32_t at_limit_since;
static uint8_t at_limit_cand;
/* the heaters' total in averages of HEATER_AVG_S, the newest first in ring order, back to HEATER_READY2_S */
#define READY_RING (HEATER_READY2_S / HEATER_AVG_S + 1)
static float tot_avg[READY_RING], tot_sum;
static uint16_t tot_n;
static uint8_t tot_have, tot_i, ready_grade, steady1, steady2;
static uint32_t tot_start, zone_in_since, grade2_since;
static uint8_t grade2_on;
static const uint16_t group_fs_default[HEATER_N] = HEATER_FS_MA_AT_3V3_K;
static const uint16_t group_cap_mw[HEATER_N] = HEATER_GROUP_MAX_MW_K;
static const uint8_t group_supply[HEATER_N] = HEATER_SUPPLY_K;

static const out_pin_t ff_en_pin[2] = { PIN_FF_EN_A, PIN_FF_EN_B };
static const out_pin_t band_v1_pin[2] = { PIN_BAND_A_V1, PIN_BAND_B_V1 };
static const out_pin_t band_v2_pin[2] = { PIN_BAND_A_V2, PIN_BAND_B_V2 };
/* BAND code (the row) -> each channel's first PE42540's (V1, V2): gen/bank.py BAND_CODE.  Table 5 has L L RF1, H L
 * RF2, L H RF3, H H RF4; channel A's rows A-D sit on RF1, RF3, RF4, RF2 of its incoming switch, and channel B, its
 * mirror image, on RF2, RF4, RF3, RF1.  (The outgoing switch takes V1 inverted, V2 the same: gen/sch_bands.py.)  The
 * pulls (PULL: A up, B down) give channel A row C and channel B row D.  test/test_band.c checks this table against
 * gen/bank.py through sim.c's model, and against its own copy of the brief's codes. */
static const struct { uint8_t v1, v2; } band_ctl[2][4] = {
    { [BAND_ROW_A] = { 0, 0 }, [BAND_ROW_B] = { 0, 1 }, [BAND_ROW_C] = { 1, 1 }, [BAND_ROW_D] = { 1, 0 } },   /* A */
    { [BAND_ROW_A] = { 1, 0 }, [BAND_ROW_B] = { 1, 1 }, [BAND_ROW_C] = { 0, 1 }, [BAND_ROW_D] = { 0, 0 } },   /* B */
};

/* drive the lines of the channels in `chans` (bit 0 A, bit 1 B) to their rows in `want` (BAND's layout): every V1
 * first, then every V2, BAND_EDGE_GAP_US later when `gap` (a channel moves both of its lines) */
static void band_lines(uint8_t chans, uint8_t want, int gap)
{
    for (int ch = 0; ch < 2; ch++)
        if (chans & (1u << ch))
            hw_pin_write(band_v1_pin[ch], band_ctl[ch][BAND_CODE(want, ch)].v1);
    if (gap)
        hw_delay_us(BAND_EDGE_GAP_US);
    for (int ch = 0; ch < 2; ch++)
        if (chans & (1u << ch))
            hw_pin_write(band_v2_pin[ch], band_ctl[ch][BAND_CODE(want, ch)].v2);
}

static void safe_outputs(void)
{
    hw_pin_write(PIN_FF_EN_A, 0);
    hw_pin_write(PIN_FF_EN_B, 0);
    hw_refbuf_sel(REFBUF_HIZ);
    hw_pin_write(PIN_ALERT_N, 1);
    for (int k = 0; k < HEATER_N; k++)
        hw_heater_pwm(k, 0);
}

static void led(out_pin_t pin, int on) { hw_pin_write(pin, LED_LEVEL(on)); }

static int16_t cal16(unsigned off) { const uint8_t *c = regs_cal(); return (int16_t)(c[off] | (c[off + 1] << 8)); }

static int setpoint_ok(int16_t c100) { return c100 >= SETPOINT_MIN_C100 && c100 <= SETPOINT_MAX_C100; }

static void settle_restart(uint32_t now)
{
    tot_have = tot_i = ready_grade = steady1 = steady2 = 0;
    tot_sum = 0.0f;
    tot_n = 0;
    tot_start = zone_in_since = grade2_since = now;
    grade2_on = 0;
}

static void apply_cal(void)
{
    for (int k = 0; k < 4; k++)
        tmp117_set_offset(k, cal16(CAL_TEMP_OFFSET(k)));
}

static void load_cal(void)
{
    uint8_t buf[CAL_LEN];
    if (hw_cal_load(buf, CAL_LEN) == 0 && (buf[CAL_MAGIC_OFF] | (buf[CAL_MAGIC_OFF + 1] << 8)) == CAL_MAGIC &&
        crc16_ccitt(buf, CAL_CRC_OFF) == (uint16_t)((buf[CAL_CRC_OFF] << 8) | buf[CAL_CRC_OFF + 1])) {
        regs_cal_load(buf);
    } else {
        faults |= FAULT_CAL;
    }
    apply_cal();
}

static void save_cal(void)
{
    uint8_t buf[CAL_LEN];
    memcpy(buf, regs_cal(), CAL_LEN);
    buf[CAL_MAGIC_OFF] = (uint8_t)CAL_MAGIC;
    buf[CAL_MAGIC_OFF + 1] = (uint8_t)(CAL_MAGIC >> 8);
    uint16_t crc = crc16_ccitt(buf, CAL_CRC_OFF);
    buf[CAL_CRC_OFF] = (uint8_t)(crc >> 8);
    buf[CAL_CRC_OFF + 1] = (uint8_t)crc;
    regs_cal_load(buf);
    if (hw_cal_save(buf, CAL_LEN) == 0)
        faults &= (uint16_t)~FAULT_CAL;
}

void app_init(void)
{
    uint32_t uid[3];
    memset(&v, 0, sizeof v);
    safe_outputs();
    /* each channel's row as its pulls hold it (A row C, B row D), muted.  After a reset the lines already rest
     * there (hw_init drives the pulls' levels), so nothing moves; if they did not, the gap keeps the PE42540's
     * switching rate, and the output gate stays shut far longer than BAND_SETTLE_US (VIO_GOOD_HOLD_MS) */
    band_lines(3, BAND_DEFAULT, 1);
    band_now = BAND_DEFAULT;
    v.band = band_now;
    hw_pin_write(PIN_PLL_CE, 0);
    hw_pin_write(PIN_PLL_SYNC, 0);
    hw_pin_write(PIN_PLL_SYSREFREQ, 0);
    hw_pin_write(PIN_ATTA_LE, 0);
    hw_pin_write(PIN_ATTB_LE, 0);
    led(PIN_LED_LOCK, 0);
#ifndef NO_LED_HEAT
    led(PIN_LED_HEAT, 0);
#endif
#ifdef HEAT_ARM_PIN
    hw_pin_write(PIN_HEAT_ARM, 0);                  /* not armed: THERM_N low, every heater's gate shut */
    heat_armed = arm_fault = 0;
#endif
    hw_pin_write(PIN_REF_FILTA, 1);                 /* the pull-up's state: with FILTB strapped high, 50 MHz */
    hw_spi_enable(0);
    hw_uid(uid);
    dna_init(uid);
    regs_init();
    szg_slave_init();
    sb_init();
    pll_init();
    tmp117_init();
    heater_init();
    have_tm = 0;
    rga_cand = rga_count = 0;
    vio_in_valid = vio_bad_scans = 0;
    rail_bad_scans = rail_good_scans = 0;
    adc_rail_bad = v5_ok = ldo_in_ok = v5_settled = v5_in_valid = 0;
    pll_rail_ok = rf_rail_ok = rf_was_ok = 0;
    mon_rail_bad = gnss_bad = (flag_t){ 0, 0 };
    monitor_init();
    sensors_init();
    atten_pending = 3;
    last_losses = 0;
    overtemp_clear_valid = 0;
    warmup_start = hw_millis();
    warmup_done = 0;
    zone_was_ok = zone_out = 0;
    memset(heater_fault_timing, 0, sizeof heater_fault_timing);
    faults = FAULT_RGA;
    last_step_ms = hw_millis();
    ref_from_host = 0;
    gain_pct = 100;
    at_limit = (flag_t){ 0, 0 };
    at_limit_cand = 0;
    wdt_test = identifying = 0;
    stuck_mask = 0;
    memset(stuck_timing, 0, sizeof stuck_timing);
    at_limit_since = hw_millis();
    settle_restart(hw_millis());
    load_cal();
    /* what the CAL block stores for power-up: the heaters' start (off unless the flag is set: regs.h CONTROL_DEFAULT)
     * and the set point */
    if ((uint16_t)cal16(CAL_HEAT_AUTO) == CAL_HEAT_AUTO_ON)
        regs_set16(REG_CONTROL, CONTROL_RUN);
    if (setpoint_ok(cal16(CAL_SETPOINT)))
        regs_set16(REG_SETPOINT, (uint16_t)cal16(CAL_SETPOINT));
    {
        /* a stored lab reference (CAL_REF_MHZ) is tried first; autodetect still runs */
        uint32_t ref = (uint32_t)(uint16_t)cal16(CAL_REF_MHZ) * 1000000u;
        if (pll_has_plan(ref))
            pll_request(ref, 1);
    }
    heaters_were_on = (uint8_t)((regs_get16(REG_CONTROL) & CTL_HEATERS_ON) != 0);   /* the warm-up runs from here */
    regs_set16(REG_RESET_CAUSE, hw_reset_cause());
}

static int in(uint32_t x, uint32_t lo, uint32_t hi) { return x >= lo && x <= hi; }

/* ---- rails: the ADC (fast) and the INA3221s (accurate, and the only view of +3V3_PLL, +3V3_RF and +2V8_GNSS) ----- */

/* RAIL[0..5]: each slot from its INA3221 channel while that chip answers, else from the ADC where it has one
 * (+5V, +2V5_CML, +3V3), else 0 (+3V3_PLL, +3V3_RF) */
static void publish_rails(void)
{
    static const int8_t mon_of[RAIL_SLOTS] = { MRAIL_5V, MRAIL_3V3_PLL, MRAIL_3V3_RF, MRAIL_2V5_CML, MRAIL_3V3, -1 };
    const uint32_t *r = v.tm.rail_mv;
    uint32_t val[RAIL_SLOTS] = { r[RAIL_5V], 0, 0, r[RAIL_2V5_CML], r[RAIL_3V3], r[RAIL_VIO] };
    if (!have_tm)
        val[0] = val[3] = val[4] = val[5] = 0;
    for (int k = 0; k < RAIL_SLOTS; k++) {
        if (mon_of[k] >= 0 && monitor_rail_valid(mon_of[k])) {
            int32_t mv = monitor_rail_mv(mon_of[k]);
            val[k] = mv < 0 ? 0u : (uint32_t)mv;
        }
        regs_set16((uint8_t)(REG_RAIL + 2 * k), (uint16_t)(val[k] > 65535 ? 65535 : val[k]));
    }
}

static void hold(flag_t *f, int cond)
{
    if (cond == f->on) {
        f->n = 0;
    } else if (++f->n >= MON_BAD_CYCLES) {
        f->on = (uint8_t)cond;
        f->n = 0;
    }
}

static uint16_t na_or(int valid, int32_t x)
{
    if (!valid)
        return MON_NA;
    return (uint16_t)(int16_t)(x > 32767 ? 32767 : (x < -32767 ? -32767 : x));
}

/* after each telemetry cycle (monitor.c, every MON_PERIOD_MS) */
static void monitor_cycle(void)
{
    static const struct { int32_t lo, hi; } lim[MRAIL_N] = {
        [MRAIL_5V] = { RAIL_5V_MIN, RAIL_5V_MAX }, [MRAIL_3V3_PLL] = { RAIL_3V3_MIN, RAIL_3V3_MAX },
        [MRAIL_3V3_RF] = { RAIL_3V3_MIN, RAIL_3V3_MAX }, [MRAIL_2V5_CML] = { RAIL_2V5_MIN, RAIL_2V5_MAX },
        [MRAIL_3V3] = { RAIL_3V3_IN_MIN, RAIL_3V3_MAX },
    };
    int bad = 0;
    for (int r = 0; r < MRAIL_N; r++) {
        if (!monitor_rail_valid(r))
            continue;
        int32_t mv = monitor_rail_mv(r);
        if (mv < lim[r].lo || mv > lim[r].hi)
            bad = 1;
        regs_set16((uint8_t)(REG_RAIL_MA + 2 * r), na_or(1, monitor_rail_ma(r)));
    }
    for (int r = 0; r < MRAIL_N; r++)
        if (!monitor_rail_valid(r))
            regs_set16((uint8_t)(REG_RAIL_MA + 2 * r), MON_NA);
    hold(&mon_rail_bad, bad);
    /* +2V8_GNSS: the gateware's S_GNSS_EN (S7 on RC3) switches it and the pMCU cannot see it, so 0 V at 0 mA is "off".
     * Bad only while the LNAs draw current and the rail is out of range (a sagging LDO, a short, a wrong part).
     * A switch-on or -off inside one 106 ms average shows on one cycle at most; the hold needs two. */
    int gv = monitor_gnss_valid();
    int32_t gmv = monitor_gnss_mv(), gma = monitor_gnss_ma();
    hold(&gnss_bad, gv && gma > GNSS_ON_MA && (gmv < GNSS_RAIL_MIN_MV || gmv > GNSS_RAIL_MAX_MV));
    regs_set16(REG_GNSS_MV, na_or(gv, gmv));
    regs_set16(REG_GNSS_MA, na_or(gv, gma));
    int pv = monitor_rail_valid(MRAIL_5V);
    int32_t i5 = monitor_rail_ma(MRAIL_5V), i3 = monitor_rail_ma(MRAIL_3V3);
#if POD_RC3
    /* RC3 (Schematic agent 3, rc3_2 on): U411 ch1 reads F401's current alone (the 5 V heater groups, U501, the
     * monitors); the LDOs for +3V3_PLL and +3V3_RF are fed ahead of it, their input current about their outputs'
     * (U410's channels); group 1's string hangs on J1's 3.3 V ahead of U411 ch2's shunt, so its current is HEAT1_I's */
    if (monitor_rail_valid(MRAIL_3V3_PLL))
        i5 += monitor_rail_ma(MRAIL_3V3_PLL);
    if (monitor_rail_valid(MRAIL_3V3_RF))
        i5 += monitor_rail_ma(MRAIL_3V3_RF);
    if (have_tm)
        for (int k = 0; k < HEATER_N; k++)
            if (group_supply[k] == HEATER_ON_3V3)
                i3 += (int32_t)v.tm.heat_ma[k];
#endif
    int32_t p = (monitor_rail_mv(MRAIL_5V) * i5 + monitor_rail_mv(MRAIL_3V3) * i3 + 500) / 1000;
    regs_set16(REG_POWER_IN_MW, pv ? (uint16_t)(p < 0 ? 0 : (p > 32767 ? 32767 : p)) : MON_NA);
    for (int k = 0; k < MON_NTEMP; k++)
        regs_set16((uint8_t)(REG_TEMP_X + 2 * k), na_or(monitor_temp_valid(k), monitor_temp_c100(k)));
    for (int k = 0; k < MON_NDEV; k++) {
        if (monitor_fault(k))
            faults |= (uint16_t)FAULT_MON(k);
        else
            faults &= (uint16_t)~FAULT_MON(k);
    }
    publish_rails();
}

/* +3V3_PLL and +3V3_RF up: U410's readings while it answers (the rail-good gating before the monitors went to loop 4),
 * else +5V, the LDOs' input, in range for LDO_SETTLE_MS.  Either way the ADC's +5V scan (every 5 ms) drops them at
 * once.  A U410 reading counts only if it was taken MON_INA_FRESH_MS after +5V came (back) into range: one from
 * before, or an average that spans the dip, would vouch for a rail still in its soft start.  U410 is read every
 * MON_PERIOD_MS, so one LDO failing alone is caught within about one cycle. */
static void rail_gates(void)
{
    int u410 = monitor_ok(MON_U410);
    int fresh = v5_in_valid && (int32_t)(monitor_read_ms(MON_U410) - (v5_in_since + MON_INA_FRESH_MS)) >= 0;
    pll_rail_ok = (uint8_t)(ldo_in_ok && (u410 ? fresh && in((uint32_t)monitor_rail_mv(MRAIL_3V3_PLL), RAIL_3V3_MIN,
                                                         RAIL_3V3_MAX)
                                           : v5_settled));
    rf_rail_ok = (uint8_t)(ldo_in_ok && (u410 ? fresh && in((uint32_t)monitor_rail_mv(MRAIL_3V3_RF), RAIL_3V3_MIN,
                                                        RAIL_3V3_MAX)
                                          : v5_settled));
    v.pll_rail_ok = pll_rail_ok;
    v.rf_rail_ok = rf_rail_ok;
}

/* ---- ADC scan: address, VIO, rails, telemetry ------------------------------------------------------------------ */

static void on_scan(uint32_t now)
{
    telem_convert(codes, hw_vrefint_cal(), regs_cal(), &v.tm);
    have_tm = 1;

    if (!v.i2c_addr) {
        uint8_t a = rga_address(v.tm.rga_mv);
        if (a && a == rga_cand) {
            if (++rga_count >= RGA_STABLE_SCANS) {
                v.i2c_addr = a;
                faults &= (uint16_t)~FAULT_RGA;
                hw_szg_slave_enable(a);
            }
        } else {
            rga_cand = a;
            rga_count = a ? 1 : 0;
        }
    }

    if (in(v.tm.rail_mv[RAIL_VIO], dna_vio_min_mv() * VIO_WINDOW_LOW_PCT / 100u,
           dna_vio_max_mv() * VIO_WINDOW_HIGH_PCT / 100u)) {
        vio_bad_scans = 0;
        if (!vio_in_valid) {
            vio_in_valid = 1;
            vio_in_since = now;
        }
        if (now - vio_in_since >= VIO_GOOD_HOLD_MS)
            v.vio_good = 1;
    } else {
        vio_in_valid = 0;
        if (++vio_bad_scans >= VIO_BAD_SCANS) {
            vio_bad_scans = VIO_BAD_SCANS;
            v.vio_good = 0;
        }
    }

    const uint32_t *r = v.tm.rail_mv;
    v5_ok = (uint8_t)in(r[RAIL_5V], RAIL_5V_MIN, RAIL_5V_MAX);
    /* RC3 feeds U404 and U405 from J1 ahead of F401 (DECISIONS A11), so +5V, behind the fuse, falls without them when the
     * fuse trips.  An LMX2572 that still drives lock detect high has its supply: it runs on, and only the heaters stop. */
    ldo_in_ok = (uint8_t)(v5_ok || (POD_RC3 && pll_locked() && hw_pll_muxout()));
    if (!ldo_in_ok) {
        v5_in_valid = 0;
        v5_settled = 0;                         /* at once: the LMX2572's logic pins must not outlive its rail */
    } else if (!v5_in_valid) {
        v5_in_valid = 1;
        v5_in_since = now;
    } else if (now - v5_in_since >= LDO_SETTLE_MS) {
        v5_settled = 1;
    }
    int all_ok = v5_ok && in(r[RAIL_2V5_CML], RAIL_2V5_MIN, RAIL_2V5_MAX) && in(r[RAIL_3V3], RAIL_3V3_IN_MIN,
                                                                                       RAIL_3V3_MAX);
    if (all_ok) {
        rail_bad_scans = 0;
        if (++rail_good_scans >= RAIL_BAD_SCANS) {
            rail_good_scans = RAIL_BAD_SCANS;
            adc_rail_bad = 0;
        }
    } else {
        rail_good_scans = 0;
        if (++rail_bad_scans >= RAIL_BAD_SCANS) {
            rail_bad_scans = RAIL_BAD_SCANS;
            adc_rail_bad = 1;
        }
    }

    publish_rails();
    regs_set16(REG_DET_A, (uint16_t)v.tm.det_cdbm[0]);
    regs_set16(REG_DET_B, (uint16_t)v.tm.det_cdbm[1]);
    for (int k = 0; k < HEATER_N; k++)
        regs_set16(REG_HEATER_MA_K(k), (uint16_t)v.tm.heat_ma[k]);
}

/* ---- heaters --------------------------------------------------------------------------------------------------- */
static uint32_t group_fs_ma(int k)
{
    /* full-scale current scales with VDD (the PWM's high level) */
    uint32_t fs = (uint16_t)cal16(CAL_HEATER_FS_MA(k));
    if (fs == 0 || fs > 1000)
        fs = group_fs_default[k];
    return have_tm ? fs * v.tm.vdda_mv / 3300u : fs;
}

static uint32_t v5_mv(void) { return (have_tm && v.tm.rail_mv[RAIL_5V] > 1000) ? v.tm.rail_mv[RAIL_5V] : 5000u; }
static uint32_t v3_mv(void) { return (have_tm && v.tm.rail_mv[RAIL_3V3] > 1000) ? v.tm.rail_mv[RAIL_3V3] : 3300u; }
/* the rail group k is fed from (config.h HEATER_SUPPLY_K): its power is its current times this */
static uint32_t group_v_mv(int k) { return group_supply[k] == HEATER_ON_3V3 ? v3_mv() : v5_mv(); }

/* the groups on 5 V together: F401's warm-up cap at U515's temperature (config.h "F401").  The pod's other 5 V draw:
 * U411 ch1 (the 5 V input) less the heater currents it carries, when both are read.  (The host's HEATER_MAX_MW caps
 * all four; RC3's 3.3 V group is outside F401.) */
static uint16_t heater_fuse_cap(uint32_t v5)
{
    int16_t t = 0;
    int t_ok = sensors_tmpx_c100(FUSE_TMPX_K, &t);
    int32_t other = -1;
    if (have_tm && monitor_rail_valid(MRAIL_5V)) {
        other = monitor_rail_ma(MRAIL_5V);
        for (int k = 0; k < HEATER_N; k++)
            if (group_supply[k] == HEATER_ON_5V)
                other -= (int32_t)v.tm.heat_ma[k];
        if (other < 0)
            other = 0;
    }
    return heater_fuse_cap_mw(t, t_ok, other, v5);
}

static void heater_outputs(void)
{
    for (int k = 0; k < HEATER_N; k++) {
        float ma = heater_mw(k) * 1000.0f / (float)group_v_mv(k);
        uint32_t fs = group_fs_ma(k);
        uint32_t duty = fs ? (uint32_t)(ma * (float)HEATER_PWM_TOP / (float)fs + 0.5f) : 0;
        if (duty > HEATER_PWM_TOP)
            duty = HEATER_PWM_TOP;
        hw_heater_pwm(k, (uint16_t)duty);
        regs_set16((uint8_t)(REG_HEATER_MW + 2 * k), (uint16_t)(heater_mw(k) + 0.5f));
    }
}

static void temperature_cycle(uint32_t now)
{
    int16_t sp = (int16_t)regs_get16(REG_SETPOINT);
    int heaters_on = (regs_get16(REG_CONTROL) & CTL_HEATERS_ON) != 0;
    int any_over = 0, all_below = 1;

    for (int k = 0; k < TMP117_N; k++) {
        regs_set16((uint8_t)(REG_TEMP + 2 * k), (uint16_t)tmp117_c100(k));
        if (tmp117_failed(k))
            faults |= (uint16_t)FAULT_SENSOR(k);
        else
            faults &= (uint16_t)~FAULT_SENSOR(k);
        if (tmp117_valid(k)) {
            if (tmp117_c100(k) > HEATER_OVERTEMP_C100)
                any_over = 1;
            if (tmp117_c100(k) >= HEATER_OVERTEMP_CLEAR_C100)
                all_below = 0;
        }
    }
    if (any_over) {
        v.overtemp = 1;
        overtemp_clear_valid = 0;
    } else if (v.overtemp) {
        if (!all_below) {
            overtemp_clear_valid = 0;
        } else if (!overtemp_clear_valid) {
            overtemp_clear_valid = 1;
            overtemp_clear_since = now;
        } else if (now - overtemp_clear_since >= HEATER_OVERTEMP_CLEAR_MS) {
            v.overtemp = 0;
        }
    }

    /* warm-up: from heaters-on until every loop's sensor has come within the band below the set point once */
    if (heaters_on && !heaters_were_on) {
        warmup_start = now;
        warmup_done = 0;
        settle_restart(now);
        for (int k = 0; k < HEATER_N; k++) {        /* a fresh start clears the heater faults */
            faults &= (uint16_t)~FAULT_HEATER(k);
            heater_fault_timing[k] = 0;
        }
    }
    heaters_were_on = (uint8_t)heaters_on;
    if (heaters_on && !warmup_done) {
        int warm = 1;
        for (int k = 0; k < HEATER_N; k++)
            if (!tmp117_valid(k) || tmp117_c100(k) < sp - HEATER_ZONE_BAND_C100)
                warm = 0;
        if (warm || now - warmup_start >= (uint32_t)HEATER_WARMUP_TIMEOUT_S * 1000u)
            warmup_done = 1;
    }
    v.warmup = (uint8_t)(heaters_on && !warmup_done);

    /* zone at set point, and excursions from it */
    int ok = 1;
    for (int k = 0; k < HEATER_N; k++) {
        int d = tmp117_c100(k) - sp;
        if (!tmp117_valid(k) || d > HEATER_ZONE_BAND_C100 || d < -HEATER_ZONE_BAND_C100)
            ok = 0;
    }
    if (ok) {
        zone_out = 0;
        v.zone_ok = 1;
        zone_was_ok = 1;
    } else if (++zone_out >= HEATER_ZONE_OUT_SAMPLES) {
        zone_out = HEATER_ZONE_OUT_SAMPLES;
        if (zone_was_ok && v.zone_ok)
            v.alert_latch |= AL_ZONE;
        v.zone_ok = 0;
    }

    /* the control step */
    heater_in_t hin;
    uint32_t v5 = v5_mv();
    uint32_t dt = now - last_step_ms;
    last_step_ms = now;
    hin.setpoint_c100 = sp;
    /* the caps in force: the host's on all four; on the groups on 5 V also their own and F401's (on RC2.1, where every
     * group is on 5 V, the lowest of the three is the total's) */
    uint16_t host = regs_get16(REG_HEATER_MAX_MW), fuse = heater_fuse_cap(v5), cap5 = HEATER_5V_MAX_MW;
    if (fuse < cap5)
        cap5 = fuse;
    if (host < cap5)
        cap5 = host;
    hin.total_max_mw = host;
    hin.v5_max_mw = cap5;
    hin.gain_pct = gain_pct;
    hin.dt_s = (dt > 2000 ? 2000 : dt) / 1000.0f;
    for (int k = 0; k < HEATER_N; k++) {
        uint32_t ima = group_fs_ma(k);
#ifdef HEATER_GROUP_MAX_MA_K
        static const uint16_t design_ma[HEATER_N] = HEATER_GROUP_MAX_MA_K;
        if (ima > design_ma[k])
            ima = design_ma[k];                     /* RC3: the full scale has headroom; the cap is the design current */
#endif
        uint32_t gmax = ima * group_v_mv(k) / 1000u;
        hin.group_max_mw[k] = (uint16_t)(gmax > group_cap_mw[k] ? group_cap_mw[k] : gmax);
        hin.on_3v3[k] = (uint8_t)(group_supply[k] == HEATER_ON_3V3);
        hin.t_c100[k] = tmp117_c100(k);
        /* THERM_N low: the hardware has cut the heaters; holding the loops off too keeps their integrators from
         * winding up against a heater that is not heating */
        hin.run[k] = (uint8_t)(heaters_on && heat_armed && !stuck_mask && !v.overtemp && !v.therm && tmp117_valid(k) &&
                               !(faults & FAULT_HEATER(k)));
    }
    heater_step(&hin);
    heater_outputs();

    /* a loop at its floor or its limit, or the total at the cap (config.h): held HEATER_LIMIT_HOLD_MS either way */
    int lim = 0;
    float total = heater_total_mw();
    for (int k = 0; k < HEATER_N; k++)
        if (hin.run[k] && (heater_mw(k) < (float)HEATER_FLOOR_MW ||
                           heater_mw(k) * 100.0f > (float)hin.group_max_mw[k] * (float)HEATER_LIMIT_PCT))
            lim = 1;
    float total5 = 0.0f;
    for (int k = 0; k < HEATER_N; k++)
        if (group_supply[k] == HEATER_ON_5V)
            total5 += heater_mw(k);
    if (heaters_on && (total * 100.0f > (float)host * (float)HEATER_LIMIT_PCT ||
                       total5 * 100.0f > (float)cap5 * (float)HEATER_LIMIT_PCT))
        lim = 1;
    if (!heaters_on)
        lim = 0;
    if (lim != at_limit_cand) {
        at_limit_cand = (uint8_t)lim;
        at_limit_since = now;
    }
    if (lim == at_limit.on) {
        at_limit_since = now;
    } else if (now - at_limit_since >= HEATER_LIMIT_HOLD_MS) {
        at_limit.on = (uint8_t)lim;
        at_limit_since = now;
    }
    /* ready to map: the total, in averages of HEATER_AVG_S, now against HEATER_READY_S (and HEATER_READY2_S) ago */
    if (!v.zone_ok)
        zone_in_since = now;
    tot_sum += total;
    tot_n++;
    if (now - tot_start >= (uint32_t)HEATER_AVG_S * 1000u) {
        tot_i = (uint8_t)((tot_i + 1) % READY_RING);
        tot_avg[tot_i] = tot_sum / (float)tot_n;
        tot_sum = 0.0f;
        tot_n = 0;
        tot_start = now;
        if (tot_have < READY_RING)
            tot_have++;
        float d1 = tot_avg[tot_i] - tot_avg[(tot_i + READY_RING - HEATER_READY_S / HEATER_AVG_S) % READY_RING];
        float d2 = tot_avg[tot_i] - tot_avg[(tot_i + 1) % READY_RING];    /* the oldest: HEATER_READY2_S back */
        steady1 = (uint8_t)(tot_have > HEATER_READY_S / HEATER_AVG_S && d1 < (float)HEATER_READY_MW &&
                            d1 > -(float)HEATER_READY_MW);
        uint8_t s2 = (uint8_t)(tot_have >= READY_RING && d2 < (float)HEATER_READY2_MW && d2 > -(float)HEATER_READY2_MW);
        steady2 = s2;
    }
    uint32_t in_band = now - zone_in_since;
    uint8_t grade = 0;
    uint8_t base = (uint8_t)(heaters_on && warmup_done && v.zone_ok && !at_limit.on);
    if (base && steady1 && in_band >= (uint32_t)HEATER_READY_S * 1000u)
        grade = 1;
    /* grade 2: the 3 x 10^-4 window; grade 3: grade 2 itself held HEATER_READY2_S more (T2's definition) */
    uint8_t g2 = (uint8_t)(base && steady2 && in_band >= (uint32_t)HEATER_READY2_S * 1000u);
    if (g2 && !grade2_on)
        grade2_since = now;
    grade2_on = g2;
    if (g2) {
        grade = 2;
        if (now - grade2_since >= (uint32_t)HEATER_READY2_S * 1000u)
            grade = 3;
    }
    ready_grade = grade;
}

/* ---- the heater arm line (config.h, RC3) ------------------------------------------------------------------------ */
#ifdef HEAT_ARM_PIN
static void arm_poll(void)
{
    if (heat_armed || stuck_mask || wdt_test || !tmp117_ee_done())
        return;                                     /* armed until the next reset; tripped; or the check still runs */
    int good = 0, bad = 0;
    for (int k = 0; k < TMP117_N; k++) {
        int r = tmp117_ee_result(k);
        if (r == TMP117_EE_OK || r == TMP117_EE_PROGRAMMED)
            good++;
        else if (r != TMP117_EE_ABSENT)
            bad++;
    }
    if ((good && !bad) || (regs_get16(REG_CONTROL) & CTL_ARM_FORCE)) {
        hw_pin_write(PIN_HEAT_ARM, 1);
        heat_armed = 1;
        arm_fault = 0;
    } else {
        arm_fault = 1;
    }
}
#endif

/* each group's design current: RC3's caps; RC2.1's is its full scale at 3.3 V */
static uint32_t group_design_ma(int k)
{
#ifdef HEATER_GROUP_MAX_MA_K
    static const uint16_t design_ma[HEATER_N] = HEATER_GROUP_MAX_MA_K;
    return design_ma[k];
#else
    return group_fs_default[k];
#endif
}

/* the trip itself: the arm line down (RC3), every PWM to zero, the loops held off (temperature_cycle) */
static void stuck_trip(int k)
{
    stuck_mask |= (uint8_t)(1u << k);
#ifdef HEAT_ARM_PIN
    hw_pin_write(PIN_HEAT_ARM, 0);
    heat_armed = 0;
#endif
    for (int g = 0; g < HEATER_N; g++) {
        heater_reset(g);
        hw_heater_pwm(g, 0);
    }
    v.alert_latch |= ST_HEATER_FAULT;
}

static void heater_current_check(uint32_t now)
{
    if (!have_tm || v.therm) {                       /* the hardware cut-off zeroes the current on purpose */
        for (int k = 0; k < HEATER_N; k++)
            heater_fault_timing[k] = stuck_timing[k] = 0;
        return;
    }
    for (int k = 0; k < HEATER_N; k++) {
        uint32_t cmd = (uint32_t)(heater_mw(k) * 1000.0f / (float)group_v_mv(k));
        uint32_t meas = v.tm.heat_ma[k];
        /* the stuck-loop trip first (2 s, against the fault's 3 s) */
        if (meas > cmd + HEATER_STUCK_MA || meas > group_design_ma(k) + HEATER_STUCK_OVER_MA) {
            if (!stuck_timing[k]) {
                stuck_timing[k] = 1;
                stuck_since[k] = now;
            } else if (now - stuck_since[k] >= HEATER_STUCK_MS && !(stuck_mask & (1u << k))) {
                stuck_trip(k);
            }
        } else {
            stuck_timing[k] = 0;
        }
        uint32_t d = meas > cmd ? meas - cmd : cmd - meas;
        if (d > HEATER_I_FAULT_MA + cmd / 10) {
            if (!heater_fault_timing[k]) {
                heater_fault_timing[k] = 1;
                heater_fault_since[k] = now;
            } else if (now - heater_fault_since[k] >= HEATER_I_FAULT_MS) {
                faults |= (uint16_t)FAULT_HEATER(k);
            }
        } else {
            heater_fault_timing[k] = 0;
        }
    }
}

/* ---- host requests --------------------------------------------------------------------------------------------- */
static void handle_events(void)
{
    uint16_t clr = 0;
    uint32_t ev = regs_take_events(&clr);
    if (!ev)
        return;
    if (ev & EV_ALERT_CLEAR)
        v.alert_latch &= (uint16_t)~clr;
    if (ev & EV_REF_HZ) {
        ref_from_host = 1;
        regs_set32(REG_REF_HZ, regs_host_ref_hz());
        pll_request(regs_host_ref_hz(), 0);
    }
    if (ev & EV_SYSREF_DELAY)
        pll_set_sysref_delay(regs_get16(REG_SYSREF_DELAY));
    if (ev & EV_ATTEN_A)
        atten_pending |= 1;
    if (ev & EV_ATTEN_B)
        atten_pending |= 2;
    if (ev & EV_HEATER_CFG)
        gain_pct = regs_get16(REG_HEATER_GAIN_PCT);
    if (ev & EV_SETPOINT) {                         /* a new set point: the warm-up and the settling start again */
        warmup_start = hw_millis();
        warmup_done = 0;
        settle_restart(hw_millis());
    }
    if (ev & EV_CAL)
        apply_cal();
    if (ev & EV_CONTROL) {
        uint16_t c = regs_get16(REG_CONTROL);
        if (c & CTL_PLL_REPROG) {
            pll_request(pll_ref_hz(), !ref_from_host);
            regs_clear16(REG_CONTROL, CTL_PLL_REPROG);
        }
        if (c & CTL_PLL_SYNC) {
            pll_sync_pulse();
            regs_clear16(REG_CONTROL, CTL_PLL_SYNC);
        }
        if (c & CTL_CAL_SAVE) {
            save_cal();
            regs_clear16(REG_CONTROL, CTL_CAL_SAVE);
        }
    }
    if (ev & EV_IDENTIFY) {
        identifying = 1;
        identify_until = hw_millis() + IDENTIFY_MS;
    }
    if (ev & EV_WDT_TEST) {                         /* everything safe, then no more kicks: the watchdog resets us */
        safe_outputs();
        hw_pin_write(PIN_PLL_CE, 0);
#ifdef HEAT_ARM_PIN
        hw_pin_write(PIN_HEAT_ARM, 0);
        heat_armed = 0;
#endif
        wdt_test = 1;
    }
    if (ev & EV_BOOTLOADER) {
        safe_outputs();
        hw_pin_write(PIN_PLL_CE, 0);
#ifdef HEAT_ARM_PIN
        hw_pin_write(PIN_HEAT_ARM, 0);              /* the reset would do it: the ROM drives two set lines high */
        heat_armed = 0;
#endif
        hw_enter_bootloader();
    }
}

/* ---- the LTC6957-1's input filter ------------------------------------------------------------------------------- */
static void ref_filter(void)
{
    uint16_t f = regs_get16(REG_REF_FILT);
    int a;
    if (f & REF_FILT_MANUAL) {
        a = f & 1;
    } else {
        a = pll_ref_hz() >= REF_FILTA_LOW_FROM_HZ ? 0 : 1;
        uint16_t now = (uint16_t)(a | REF_FILT_FILTB);       /* FILTB is strapped high */
        if ((f & 3u) != now)
            regs_set16(REG_REF_FILT, now);
    }
    hw_pin_write(PIN_REF_FILTA, a);
}

/* ---- band select ------------------------------------------------------------------------------------------------
 * Each channel whose BAND row differs from the one its lines select is muted first (FF_EN_x low resets its NB7V52M
 * through the 74LVC1G08), so no RF passes while its two PE42540s move.  V1 moves first; V2, when it moves too,
 * BAND_EDGE_GAP_US later (the PE42540's 25 kHz switching rate with its internal negative generator), so the
 * switches sit on a third throw meanwhile; the second switch follows through its V1 inverter.  The channel stays
 * muted for BAND_SETTLE_US after the last edge.  The wait happens even with the channel already muted, because the
 * output gate may open on the very next pass of the main loop.  FF_EN_x then goes back to the level it had;
 * outputs() re-evaluates the gate straight after. */
static void band_apply(void)
{
    uint8_t want = (uint8_t)(regs_get16(REG_BAND) & BAND_WRITABLE);
    uint8_t change = 0;
    int gap = 0;
    for (int ch = 0; ch < 2; ch++) {
        unsigned from = BAND_CODE(band_now, ch), to = BAND_CODE(want, ch);
        if (from == to)
            continue;
        change |= (uint8_t)(1u << ch);
        if (band_ctl[ch][from].v1 != band_ctl[ch][to].v1 && band_ctl[ch][from].v2 != band_ctl[ch][to].v2)
            gap = 1;
    }
    if (!change)
        return;
    for (int ch = 0; ch < 2; ch++)
        if (change & (1u << ch))
            hw_pin_write(ff_en_pin[ch], 0);
    band_lines(change, want, gap);
    hw_delay_us(BAND_SETTLE_US);
    band_now = want;
    v.band = band_now;
    for (int ch = 0; ch < 2; ch++)
        if (change & (1u << ch))
            hw_pin_write(ff_en_pin[ch], v.ff_en);
}

/* ---- outputs, ALERT_N, LEDs, STATUS ---------------------------------------------------------------------------- */
static void blink(out_pin_t pin, uint32_t now, uint32_t half_period_ms) { led(pin, (int)((now / half_period_ms) & 1)); }

static void outputs(uint32_t now)
{
    uint16_t ctl = regs_get16(REG_CONTROL);
    int tx_en = hw_tx_en();

    v.refclk_on = (uint8_t)(v.vio_good && (ctl & CTL_REFCLK_AUTO) && pll_ready());
    hw_refbuf_sel(v.refclk_on ? REFBUF_INPUT : REFBUF_HIZ);

    v.ff_en = (uint8_t)((ctl & CTL_OUTPUT_EN) && v.vio_good && pll_locked() && pll_ready() && !v.overtemp &&
                        !v.warmup);
    hw_pin_write(PIN_FF_EN_A, v.ff_en);
    hw_pin_write(PIN_FF_EN_B, v.ff_en);
    v.outputs_on = (uint8_t)(v.ff_en && tx_en);

    /* latched events */
    v.rail_bad = (uint8_t)(adc_rail_bad || mon_rail_bad.on);
    v.gnss_bad = gnss_bad.on;
    if (v.therm)
        v.alert_latch |= ST_THERM;
    if (v.gnss_bad)
        v.alert_latch |= ST_GNSS_BAD;
    if ((faults & FAULT_MONS) || sensors_faults())
        v.alert_latch |= ST_MON_FAULT;
    if (sensors_alarm())
        v.alert_latch |= ST_SENS_ALARM;
    if (pll_lock_losses() != last_losses) {
        last_losses = pll_lock_losses();
        v.alert_latch |= AL_LOCK_LOST;
    }
    if (v.overtemp)
        v.alert_latch |= ST_OVERTEMP;
    if (v.rail_bad)
        v.alert_latch |= ST_RAIL_BAD;
    if (faults & FAULT_SENSORS)
        v.alert_latch |= ST_SENSOR_FAULT;
    if ((faults & FAULT_HEATERS) || arm_fault)
        v.alert_latch |= ST_HEATER_FAULT;
    uint16_t mask = AL_ALWAYS | ((ctl & CTL_ALERT_LOCK) ? AL_LOCK_LOST : 0) | ((ctl & CTL_ALERT_ZONE) ? AL_ZONE : 0) |
                    ((ctl & CTL_ALERT_SENS) ? ST_SENS_ALARM : 0);
    hw_pin_write(PIN_ALERT_N, (v.vio_good && (v.alert_latch & mask)) ? 0 : 1);

    /* LEDs.  Each pin is written once a round: a second write over the first is a flicker at the loop's rate (the
     * emulator, 2026-12-24).  identify: both flash together at 4 Hz for IDENTIFY_MS, whatever else they would show */
    if (identifying && (int32_t)(now - identify_until) >= 0)
        identifying = 0;
    if (identifying)
        blink(PIN_LED_LOCK, now, 125);
    else if (pll_locked())
        led(PIN_LED_LOCK, 1);
    else if (pll_state() == PLL_OFF)
        led(PIN_LED_LOCK, 0);
    else
        blink(PIN_LED_LOCK, now, 125);
#ifndef NO_LED_HEAT
    if (identifying)
        blink(PIN_LED_HEAT, now, 125);
    else if (v.overtemp || v.therm || (faults & (FAULT_SENSORS | FAULT_HEATERS)) || arm_fault || stuck_mask)
        blink(PIN_LED_HEAT, now, 125);
    else if (!(ctl & CTL_HEATERS_ON))
        led(PIN_LED_HEAT, 0);
    else if (v.zone_ok)
        led(PIN_LED_HEAT, 1);
    else
        blink(PIN_LED_HEAT, now, 500);
#endif                                          /* (RC3: the HEAT LED is HEAT_ARM itself) */

    uint16_t st = 0;
    if (pll_locked()) st |= ST_PLL_LOCKED | ST_REF_PRESENT;   /* the pMCU sees the reference only through lock */
    if (v.vio_good) st |= ST_VIO_GOOD;
    if (v.refclk_on) st |= ST_REFCLK_ON;
    if (v.outputs_on) st |= ST_OUTPUTS_ON;
    if (v.zone_ok) st |= ST_ZONE_OK;
    if (v.rail_bad) st |= ST_RAIL_BAD;
    if (v.overtemp) st |= ST_OVERTEMP;
    if (tx_en) st |= ST_TX_EN;
    if (v.warmup) st |= ST_WARMUP;
    if (faults & FAULT_SENSORS) st |= ST_SENSOR_FAULT;
    if ((faults & FAULT_HEATERS) || arm_fault || stuck_mask) st |= ST_HEATER_FAULT;
    if (v.therm) st |= ST_THERM;
    if ((faults & FAULT_MONS) || sensors_faults()) st |= ST_MON_FAULT;
    if (sensors_alarm()) st |= ST_SENS_ALARM;
    if (v.gnss_bad) st |= ST_GNSS_BAD;
    v.status = st;
    v.faults = faults;
    regs_set16(REG_STATUS, st);
    regs_set16(REG_ALERT_LATCH, v.alert_latch);
    regs_set16(REG_FAULTS, faults);
    regs_set32(REG_UPTIME_S, now / 1000u);
    regs_set32(REG_PPS_COUNT, hw_pps_count());
    regs_set16(REG_LOCK_LOSSES, pll_lock_losses());
    regs_set16(REG_PLL_STATE, (uint16_t)(pll_state() | (pll_plan_index() << 8)));
    uint16_t ee = 0;
    for (int k = 0; k < TMP117_N; k++)
        ee |= (uint16_t)(tmp117_ee_result(k) << (4 * k));
    regs_set16(REG_TMP117_EEPROM, ee);
    regs_set16(REG_BAND_DRIVEN, band_now);
    if (!ref_from_host)
        regs_set32(REG_REF_HZ, pll_ref_hz());
    /* the heaters' state beyond STATUS: armed, the stored start, at a limit, ready, the calibration's set point */
    int16_t sp = (int16_t)regs_get16(REG_SETPOINT), at = cal16(CAL_AT_SETPOINT);
    int tagged = setpoint_ok(at);
    int d = sp - at;
    uint16_t hs = 0;
    if (heat_armed) hs |= HS_ARMED;
    if (arm_fault) hs |= HS_NOT_ARMED;
    hs |= (uint16_t)(stuck_mask << 12);
    if ((uint16_t)cal16(CAL_HEAT_AUTO) == CAL_HEAT_AUTO_ON) hs |= HS_AUTOSTART;
    if (at_limit.on) hs |= HS_AT_LIMIT;
    if (!tx_en && !(ctl & (CTL_OUTPUT_EN | CTL_HEATERS_ON)) && regs_get16(REG_ATTEN_A) == 127 &&
        regs_get16(REG_ATTEN_B) == 127)
        hs |= HS_PARKED;
    if (ready_grade) hs |= (uint16_t)(HS_READY | (ready_grade << 8));
    if (!tagged) hs |= HS_CAL_UNTAGGED | HS_CAL_MISMATCH;
    else if (d > SETPOINT_CAL_TOL_C100 || d < -SETPOINT_CAL_TOL_C100) hs |= HS_CAL_MISMATCH;
    regs_set16(REG_HEAT_STATE, hs);
}

void app_poll(void)
{
    uint32_t now = hw_millis();
    if (wdt_test)
        return;                                     /* KEY_WDT_TEST: the outputs are safe; wait for the watchdog */
    hw_watchdog_kick();
    /* THERM_N low is a sensor above its limit only while HEAT_ARM feeds its pull-up (RC3); not armed, it rests low */
    v.therm = (uint8_t)(heat_armed && !hw_therm_n());

    if (hw_adc_poll(codes)) {
        on_scan(now);
        heater_current_check(now);
    }
    handle_events();
    if (wdt_test)
        return;                                     /* KEY_WDT_TEST taken just now: nothing more runs */
    rail_gates();
    pll_poll(now, have_tm && pll_rail_ok);

    /* attenuators: whenever +3V3_RF comes (back) up, and on every write */
    if (rf_rail_ok && !rf_was_ok)
        atten_pending = 3;
    rf_was_ok = rf_rail_ok;
    if (atten_pending && rf_rail_ok && pll_state() != PLL_OFF) {     /* SPI is live only with +3V3_PLL up */
        if (atten_pending & 1)
            pe43711_set(0, (uint8_t)regs_get16(REG_ATTEN_A));
        if (atten_pending & 2)
            pe43711_set(1, (uint8_t)regs_get16(REG_ATTEN_B));
        atten_pending = 0;
    }

    ref_filter();
    band_apply();
#ifdef HEAT_ARM_PIN
    arm_poll();
#endif
    if (tmp117_poll(now))
        temperature_cycle(now);
    if (tmp117_ee_done() && monitor_poll(now))    /* after the TMP117s' boot check: the bus is shared (sensbus.c) */
        monitor_cycle();
    if (tmp117_ee_done())                          /* the slow ADC, extra TMP1075s, BME688 and IMU (sensors.c) */
        sensors_poll(now, have_tm ? v.tm.vdda_mv : 3300u, regs_cal());
    if (v.overtemp || stuck_mask)                    /* belt and braces: heaters off between cycles too */
        for (int k = 0; k < HEATER_N; k++)
            hw_heater_pwm(k, 0);
    outputs(now);
}

const app_view_t *app_view(void) { return &v; }
