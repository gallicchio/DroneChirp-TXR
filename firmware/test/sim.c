/* sim.c - board.h on the PC, with models of the pod's chips (see sim.h). */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "sim.h"
#include "app.h"
#include "config.h"
#include "gen/band_table.h"
#include "sim_sensors.h"
#include "dna.h"
#include "sensors.h"
#include "regs.h"

uint64_t sim_us;
sim_env_t env;
lmx_model_t lmx;
double (*sim_temp_hook)(int k, void *ctx);
void *sim_temp_ctx;
uint32_t sim_watchdog_max_gap_ms;
int sim_bootloader_requested;
uint8_t sim_cal_flash[128];
int sim_cal_saves;
void (*sim_tick_hook)(void);
uint64_t sim_max_poll_us;
uint32_t sim_band_hot_switches;
uint32_t sim_band_fast_edges;
uint32_t sim_band_switches[2];
sim_edge_t sim_edges[SIM_EDGES_MAX];
int sim_edges_n;
static uint64_t band_moved_at_us[2];

static int pins[PIN_COUNT];
static int refbuf;
static uint16_t pwm[4];
static uint64_t ldo_start_us;       /* when +5V last rose above LDO_IN_MIN_MV: the LDOs' soft start began */
static int ldo_in_ok;
static int spi_on;
static uint64_t last_kick_us;
static uint64_t next_scan_us;
static int lmx_bits;
static uint32_t lmx_sr;
static uint8_t att_sr[2], att_state[2];
static uint32_t att_latches[2];
static int rf_powered;
static double tps_vout[2];
static uint8_t tps_page;

/* ---- the LMX2572 model (data sheet register map; bit positions written out here, not taken from the
 * generator, so the test cross-checks the tool) ------------------------------------------------------------------ */
static const uint16_t lmx_por[126] = {
    [0] = 0x221C, [1] = 0x0808, [2] = 0x0500, [3] = 0x0782, [4] = 0x0A43, [5] = 0x30C8, [6] = 0xC802, [7] = 0x00B2,
    [8] = 0x2000, [9] = 0x0004, [10] = 0x10F8, [11] = 0xB018, [12] = 0x5001, [13] = 0x4000, [14] = 0x1840,
    [34] = 0x0010, [36] = 0x0028, [38] = 0xFFFF, [39] = 0xFFFF, [44] = 0x22A2, [45] = 0xC622, [46] = 0x07F0,
    [58] = 0x8001, [59] = 0x0001, [71] = 0x0080, [72] = 0x0001, [73] = 0x003F, [75] = 0x0800,
};

/* +5V on the pod's side of F401 (the net the ADC, U411 and the heaters see) */
static double v5_pod(void) { return env.f401_open ? 0.0 : env.v5_mv; }
static int lmx_rail_ok(void) { return env.v3v3_pll_mv >= 3000.0; }
static uint64_t rail_off_at_us;     /* when 3V3_PLL last fell */
static int rail_was_ok;

/* the PLL's logic pins must not be high while its rail is down (abs max VCC + 0.3 V).  The firmware sees the rail
 * on its ADC, a scan every 5 ms, so it is allowed RAIL_REACTION_US to react to a rail that collapses under it. */
#define RAIL_REACTION_US 15000
static void lmx_check_pins(void)
{
    if (lmx_rail_ok() || sim_us - rail_off_at_us < RAIL_REACTION_US)
        return;
    if (pins[PIN_PLL_CE] || pins[PIN_PLL_SYNC] || pins[PIN_PLL_SYSREFREQ] || (spi_on && pins[PIN_PLL_CSB]) || spi_on)
        lmx.abs_max_violations++;
}

static void lmx_recompute(void)
{
    const uint16_t *r = lmx.r;
    double osc2x = (r[9] >> 12) & 1 ? 2.0 : 1.0;
    double mult = (r[10] >> 7) & 0x1F;
    double rpre = r[12] & 0xFFF, rr = (r[11] >> 4) & 0xFF;
    double n = (double)(((uint32_t)(r[34] & 7) << 16) | r[36]);
    double num = (double)(((uint32_t)r[42] << 16) | r[43]), den = (double)(((uint32_t)r[38] << 16) | r[39]);
    int sync = (r[0] >> 14) & 1;
    double fpd = (env.ref_hz * osc2x * (mult ? mult : 1)) / ((rpre ? rpre : 1) * (rr ? rr : 1));
    if (r[44] & 7)
        n += num / den;
    lmx.fvco = fpd * n * (sync ? 2.0 : 1.0);                /* SYNC mode: the extra /2 in the feedback */
    double pre = (r[71] >> 5) & 7;
    double div = 2.0 * (r[72] & 0x7FF) + 4.0;               /* assumed encoding: see tools/lmx2572_regs.py */
    lmx.fsysref = (pre > 0) ? lmx.fvco / (4.0 * pre * div) : 0.0;
}

static void lmx_word(uint32_t w)
{
    int addr = (w >> 16) & 0x7F;
    uint16_t d = (uint16_t)w;
    lmx.words++;
    if (sim_us < lmx.ce_high_at_us + 500)
        lmx.prog_before_ce_wait++;
    if (w & 0x800000)                                       /* read: not used by the firmware */
        return;
    if (addr == 0 && (d & 2)) {                             /* RESET: registers to POR, self-clearing */
        memcpy(lmx.r, lmx_por, sizeof lmx.r);
        lmx.resets++;
        lmx.locked = 0;
        lmx.lock_at_us = 0;
        lmx.sysref_running = 0;
        lmx.order_n = 0;
        return;
    }
    if (lmx.order_n < 256)
        lmx.order[lmx.order_n++] = (uint8_t)addr;
    if (addr < 126)
        lmx.r[addr] = d;
    if (addr == 0 && (d & 8)) {                             /* FCAL_EN: calibrate, then lock if fVCO is valid */
        lmx.calibrations++;
        lmx_recompute();
        lmx.locked = 0;
        lmx.sysref_running = 0;
        lmx.lock_at_us = (lmx.fvco >= 3.2e9 && lmx.fvco <= 6.4e9 && env.ref_hz > 0) ? sim_us + 1500 : 0;
    }
}

static void lmx_tick(void)
{
    if (!lmx.powered)
        return;
    if (lmx.lock_at_us && sim_us >= lmx.lock_at_us && !lmx.force_unlock) {
        lmx_recompute();                                    /* the reference may have changed */
        lmx.locked = lmx.fvco >= 3.2e9 && lmx.fvco <= 6.4e9 && env.ref_hz > 0;
    }
    if (lmx.force_unlock)
        lmx.locked = 0;
}

/* ---- board.h ---------------------------------------------------------------------------------------------------- */
void hw_init(void) { }
uint32_t hw_millis(void) { return (uint32_t)(sim_us / 1000); }
void hw_delay_us(uint32_t us) { sim_advance_us(us); }

void sim_edges_clear(void) { sim_edges_n = 0; }

/* the PE42540s, from the schematic's own table rather than the firmware's: test/gen/band_table.h, which
 * tools/band_table.py generates from gen/bank.py (CHANNELS, CODE, PULL) after checking CODE against the data
 * sheet's Table 5.  The first (incoming) switch takes the pMCU's lines, the second (outgoing) V1 inverted by the
 * 74LVC2G14 and V2 itself (bank_out_inverted); a row is selected when both switches sit on its two throws. */
static int code_pin(int v1, int v2)                         /* the throw (PE42540 pin) these levels select */
{
    for (int k = 0; k < 4; k++)
        if (bank_code[k].v1 == (v1 ? 1 : 0) && bank_code[k].v2 == (v2 ? 1 : 0))
            return bank_code[k].pin;
    return 0;
}

static int rf_of_pin(int pin)
{
    for (int k = 0; k < 4; k++)
        if (bank_rf_of_pin[k].pin == pin)
            return bank_rf_of_pin[k].rf;
    return 0;
}

static int out_pin(int v1, int v2)                          /* the outgoing switch's throw */
{
    return code_pin(bank_out_inverted[0] ? !v1 : v1, bank_out_inverted[1] ? !v2 : v2);
}

int sim_band_throw(int ch, int sw)
{
    int v1 = pins[ch ? PIN_BAND_B_V1 : PIN_BAND_A_V1], v2 = pins[ch ? PIN_BAND_B_V2 : PIN_BAND_A_V2];
    return rf_of_pin(sw ? out_pin(v1, v2) : code_pin(v1, v2));
}

int sim_band_row(int ch)
{
    int v1 = pins[ch ? PIN_BAND_B_V1 : PIN_BAND_A_V1], v2 = pins[ch ? PIN_BAND_B_V2 : PIN_BAND_A_V2];
    int t_in = code_pin(v1, v2), t_out = out_pin(v1, v2);
    for (int k = 0; k < 4; k++)
        if (bank_throw_in[ch][k] == t_in)
            return bank_throw_out[ch][k] == t_out ? k : -1;
    return -1;
}

int sim_band_pull(int ch) { return bank_pull[ch]; }

static int band_line_ch(out_pin_t p)
{
    if (p == PIN_BAND_A_V1 || p == PIN_BAND_A_V2) return 0;
    if (p == PIN_BAND_B_V1 || p == PIN_BAND_B_V2) return 1;
    return -1;
}

/* RF must not run through a channel while its switches move or settle */
static void band_model(out_pin_t p, int was)
{
    int level = pins[p];
    int line = band_line_ch(p);
    if (line < 0 && p != PIN_FF_EN_A && p != PIN_FF_EN_B)
        return;
    int ch = line >= 0 ? line : (p == PIN_FF_EN_B);
    out_pin_t ff = ch ? PIN_FF_EN_B : PIN_FF_EN_A;
    if (level != was && sim_edges_n < SIM_EDGES_MAX) {
        sim_edges[sim_edges_n].us = sim_us;
        sim_edges[sim_edges_n].pin = p;
        sim_edges[sim_edges_n].level = level;
        sim_edges_n++;
    }
    if (line >= 0 && level != was) {
        if (sim_band_switches[ch] && sim_us - band_moved_at_us[ch] < SIM_BAND_EDGE_GAP_MIN_US)
            sim_band_fast_edges++;                          /* faster than the switch's 25 kHz */
        band_moved_at_us[ch] = sim_us;
        sim_band_switches[ch]++;
        if (pins[ff])
            sim_band_hot_switches++;                        /* switched under RF */
    }
    if (p == ff && level && sim_band_switches[ch] && sim_us - band_moved_at_us[ch] < SIM_BAND_SETTLE_MIN_US)
        sim_band_hot_switches++;                            /* enabled before the switches settled */
}

uint32_t sim_watchdog_idle_ms(void) { return (uint32_t)((sim_us - last_kick_us) / 1000); }

void hw_watchdog_kick(void)
{
    uint32_t gap = (uint32_t)((sim_us - last_kick_us) / 1000);
    if (gap > sim_watchdog_max_gap_ms)
        sim_watchdog_max_gap_ms = gap;
    last_kick_us = sim_us;
}

uint32_t hw_irq_save(void) { return 0; }
void hw_irq_restore(uint32_t s) { (void)s; }

void hw_pin_write(out_pin_t p, int level)
{
    int was = pins[p];
    pins[p] = level ? 1 : 0;
    if (p == PIN_PLL_CE) {
        if (pins[p] && !was) {
            lmx.ce_high_at_us = sim_us;
            lmx.powered = lmx_rail_ok();
            memcpy(lmx.r, lmx_por, sizeof lmx.r);
        }
        if (!pins[p]) {
            lmx.powered = 0;
            lmx.locked = 0;
            lmx.lock_at_us = 0;
            lmx.sysref_running = 0;
        }
    }
    if (p == PIN_PLL_CSB && pins[p] && !was && spi_on) {    /* rising CSB: the LMX2572 takes its word */
        if (lmx_bits == 24 && lmx.powered)
            lmx_word(lmx_sr);
        else if (lmx_bits != 0)
            lmx.bad_frames++;
        lmx_bits = 0;
        lmx_sr = 0;
    }
    if (p == PIN_PLL_CSB && !pins[p] && !was) { }
    if (p == PIN_PLL_CSB && !pins[p]) {
        lmx_bits = 0;
        lmx_sr = 0;
    }
    if (p == PIN_PLL_SYSREFREQ && pins[p] && !was && lmx.locked && ((lmx.r[71] >> 3) & 1) && !((lmx.r[71] >> 2) & 1))
        lmx.sysref_running = 1;                             /* SysRefReq 0 -> 1, SYSREF_EN, master mode */
    if ((p == PIN_ATTA_LE || p == PIN_ATTB_LE) && pins[p] && !was && rf_powered) {
        int ch = p == PIN_ATTB_LE;
        if (att_sr[ch] & 0x80)
            fprintf(stderr, "PE43711 %c: D7 set\n", 'A' + ch);
        att_state[ch] = att_sr[ch] & 0x7F;
        att_latches[ch]++;
    }
    band_model(p, was);
    lmx_check_pins();
}

void hw_refbuf_sel(int mode) { refbuf = mode; }
int hw_pll_muxout(void) { return lmx.powered && lmx.locked && ((lmx.r[0] >> 2) & 1); }
int hw_tx_en(void) { return env.tx_en; }

void hw_spi_enable(int on)
{
    spi_on = on;
    lmx_check_pins();
}

void hw_spi_write(const uint8_t *buf, unsigned n)
{
    if (!spi_on) {
        fprintf(stderr, "sim: SPI write while the SPI is parked\n");
        return;
    }
    for (unsigned i = 0; i < n; i++) {
        for (int bit = 7; bit >= 0; bit--) {
            int b = (buf[i] >> bit) & 1;
            if (!pins[PIN_PLL_CSB]) {                       /* the LMX2572 shifts only with CSB low */
                lmx_sr = (lmx_sr << 1) | (uint32_t)b;
                lmx_bits++;
            }
            for (int ch = 0; ch < 2; ch++)                  /* PE43711: first bit in ends at Q0 (Figure 2) */
                att_sr[ch] = (uint8_t)((att_sr[ch] >> 1) | (b << 7));
        }
    }
    sim_us += 2 * n;                                        /* 2 us a byte at 4 MHz */
}

static uint16_t code_of(double pin_mv)
{
    double c = pin_mv / env.vdda_mv * ADC_FULL_SCALE;
    if (c < 0) c = 0;
    if (c > ADC_FULL_SCALE) c = ADC_FULL_SCALE;
    return (uint16_t)lround(c);
}

#define VREFINT_MV 1212.2
#define VREFINT_CAL 1655                                    /* 1.2122 V / 3.0 V x 4095 */

/* ---- the TMP117s, their EEPROM, THERM_N ------------------------------------------------------------------ */
tmp117_model_t tmp117m[4];
#define TMP_TNA (1u << 4)
#define TMP_POL (1u << 3)
#define TMP_EE_CFG_BITS 0x07FCu     /* MOD0, CONV, AVG, T/nA, POL, DR/Alert: what Table 7-6 note 1 says is stored */

static double tmp_temp(int k) { return sim_temp_hook ? sim_temp_hook(k, sim_temp_ctx) : env.temp_c[k]; }

static uint32_t tmp_cycle_us(const tmp117_model_t *t);

static void tmp_reset(int k)
{
    tmp117_model_t *t = &tmp117m[k];
    t->cfg = t->ee[0] & TMP_EE_CFG_BITS;
    t->thigh = t->ee[1];
    t->tlow = t->ee[2];
    t->eun = 0;
    t->high_alert = 0;
    t->por_until = sim_us + 1500;
    t->data_ready = 0;
    t->next_conv = sim_us + tmp_cycle_us(t);
    t->resets++;
}

void sim_tmp117_eeprom(int k, uint16_t cfg, uint16_t thigh, uint16_t tlow)
{
    tmp117m[k].ee[0] = cfg & TMP_EE_CFG_BITS;
    tmp117m[k].ee[1] = thigh;
    tmp117m[k].ee[2] = tlow;
    tmp_reset(k);
    tmp117m[k].resets = 0;
}

void sim_tmp117_power_cycle(void)
{
    for (int k = 0; k < 4; k++)
        tmp_reset(k);
}

/* the conversion cycle, table 7-7 at 8 averages, times env.tmp117_slow (0 = as printed) */
static uint32_t tmp_cycle_us(const tmp117_model_t *t)
{
    static const uint32_t ms[8] = { 125, 125, 250, 500, 1000, 4000, 8000, 16000 };
    double f = env.tmp117_slow > 0 ? env.tmp117_slow : 1.0;
    return (uint32_t)(1000.0 * f * ms[(t->cfg >> 7) & 7]);
}

static void tmp_convert(void)
{
    for (int k = 0; k < 4; k++) {
        tmp117_model_t *t = &tmp117m[k];
        if (t->frozen || ((t->cfg >> 10) & 3) == 1)
            continue;                                       /* no conversion: the register, the flags and ALERT stay */
        double c = tmp_temp(k);
        if (sim_us >= t->next_conv) {
            t->data_ready = 1;
            t->next_conv = sim_us + tmp_cycle_us(t);
        }
        t->result = (int16_t)lround(c / 0.0078125);         /* (kept up between conversions: up to 0.25 s early) */
        int16_t raw = (int16_t)lround(c / 0.0078125);
        if (raw > (int16_t)t->thigh)
            t->high_alert = 1;
        else if ((t->cfg & TMP_TNA) && raw < (int16_t)t->tlow)
            t->high_alert = 0;                              /* therm mode: hysteresis down to TLow */
        else if (!(t->cfg & TMP_TNA) && raw <= (int16_t)t->thigh)
            t->high_alert = 0;                              /* alert mode (simplified: no read-to-clear) */
    }
}

int sim_therm_n(void)
{
#ifdef HEAT_ARM_PIN
    if (!pins[PIN_HEAT_ARM])
        return 0;                                           /* RC3: its 2.2 k pull-up hangs from HEAT_ARM (1 k down) */
#endif
    for (int k = 0; k < 4; k++) {
        if (env.tmp117_nak[k])
            continue;                                       /* not answering: treated as unpowered, pin released */
        const tmp117_model_t *t = &tmp117m[k];
        int low = (t->cfg & TMP_POL) ? !t->high_alert : t->high_alert;
        if (low)
            return 0;
    }
    return 1;
}

int hw_therm_n(void) { return sim_therm_n(); }

static void tmp_write(int k, uint8_t ptr, uint16_t v)
{
    tmp117_model_t *t = &tmp117m[k];
    if (sim_us < t->busy_until) {
        t->writes_while_busy++;                             /* "Do not perform any I2C writes until programming is complete" */
        return;
    }
    if (ptr == 0x04) {
        t->eun = (v >> 15) & 1;
        return;
    }
    if (ptr < 1 || ptr > 3)
        return;
    if (sim_us < t->por_until) {
        t->writes_during_por++;                             /* ignored during the POR load (7.5.1.1) */
        return;
    }
    if (ptr == 1) {
        if (v & 2) {                                        /* Soft_Reset */
            tmp_reset(k);
            return;
        }
        t->cfg = v & 0x0FFC;
        if (t->frozen != 2)                                 /* 2 = for good */
            t->frozen = 0;
        t->next_conv = sim_us + tmp_cycle_us(t);
    } else if (ptr == 2) {
        t->thigh = v;
    } else {
        t->tlow = v;
    }
    if (t->eun) {
        if (!t->ee_stuck)
            t->ee[ptr - 1] = ptr == 1 ? (uint16_t)(v & TMP_EE_CFG_BITS) : v;
        t->ee_writes++;
        t->busy_until = sim_us + env.tmp117_prog_us;
    }
}

static uint16_t tmp_read(int k, uint8_t ptr)
{
    tmp117_model_t *t = &tmp117m[k];
    int busy = sim_us < t->busy_until || sim_us < t->por_until;
    switch (ptr) {
    case 0x00:
        t->data_ready = 0;
        return t->frozen ? (uint16_t)t->result : (uint16_t)(int16_t)lround(tmp_temp(k) / 0.0078125);
    case 0x01: {
        uint16_t v = (uint16_t)(t->cfg | (t->high_alert ? 0x8000u : 0) | (busy ? 0x1000u : 0) | (t->data_ready ? 0x2000u : 0));
        t->data_ready = 0;                                  /* cleared by a read of either register (table 7-6) */
        return v;
    }
    case 0x02: return t->thigh;
    case 0x03: return t->tlow;
    case 0x04: return (uint16_t)((t->eun ? 0x8000u : 0) | (busy ? 0x4000u : 0));
    case 0x0F: return 0x0117;
    default: return 0;
    }
}

/* each group's current (the board's: config.h HEATER_FS_MA_AT_3V3_K, HEATER_SUPPLY_K, HEATER_SENSE_MOHM_K) */
static const double group_fs_at_3v3[4] = HEATER_FS_MA_AT_3V3_K;
static const int group_supply[4] = HEATER_SUPPLY_K;
static const double group_sense_mohm[4] = HEATER_SENSE_MOHM_K;

double sim_heater_ma(int k)
{
    double fs_ma = group_fs_at_3v3[k] * env.vdda_mv / 3300.0;
    /* the 74LVC1G08 gates each PWM with THERM_N */
    double duty = pwm[k] / (double)HEATER_PWM_TOP;
    if (env.heater_stuck[k] > duty)
        duty = env.heater_stuck[k];
    return (env.heater_open[k] || !sim_therm_n()) ? 0.0 : duty * fs_ma;
}

double sim_heater_mw(int k)
{
    /* RC3's 3.3 V group is fed from the connector's 3.3 V, the pMCU's own rail (VDDA here) */
    return sim_heater_ma(k) * (group_supply[k] == HEATER_ON_3V3 ? env.vdda_mv : v5_pod()) / 1000.0;
}

int hw_adc_poll(uint16_t c[ADC_NCH])
{
    if (sim_us < next_scan_us)
        return 0;
    next_scan_us = sim_us + 5000;
    double vio = env.vio_from_tps ? tps_vout[1] : env.vio_mv;
    c[ADC_RGA] = code_of(env.rga_mv * env.vdda_mv / 3300.0);    /* the divider follows +3V3 */
    c[ADC_VIO] = code_of(vio / 2);
    c[ADC_DET_A] = code_of(env.det_mv[0]);
    c[ADC_DET_B] = code_of(env.det_mv[1]);
    c[ADC_MON_5V] = code_of(v5_pod() / 3);
    c[ADC_MON_2V5_CML] = code_of(env.v2v5_mv / 2);
    static const int heat_ch[4] = { ADC_HEAT1_I, ADC_HEAT2_I, ADC_HEAT3_I, ADC_HEAT4_I };   /* schematic: IN8-10, IN5 */
    for (int k = 0; k < 4; k++)
        c[heat_ch[k]] = code_of(sim_heater_ma(k) * group_sense_mohm[k] / 1000.0);   /* mV across the sense */
    c[ADC_VREFINT] = code_of(VREFINT_MV);
    return 1;
}

uint16_t hw_vrefint_cal(void) { return VREFINT_CAL; }
void hw_heater_pwm(int k, uint16_t duty) { pwm[k] = duty; }

/* I2C2 master: the four TMP117 models and the general-call address */
static int m2_state = I2CM_IDLE, m2_polls, m2_inflight;
static uint8_t tmp_ptr[4];
uint32_t sim_i2c2_overlaps, sim_i2c2_transactions;

/* ---- the telemetry chips: INA3221 U410 (0x40), U411 (0x41); TMP1075 U510-U513 (0x4C-0x4F) ---------------------- */
static uint16_t ina_cfg[2];
static uint8_t ina_ptr[2], tx_ptr[4];
static uint32_t tx_reset_us[4];

double sim_i5_ma(void)
{
    double i = env.i5_base_ma;
#if POD_RC3
    /* RC3 (rc3_2 on): the LDOs for +3V3_PLL and +3V3_RF are fed ahead of F401 and U411 ch1's shunt, so ch1 reads the
     * pod's 5 V draw less theirs (an LDO's input current is about its output's: U410's channels) */
    if (env.v3v3_pll_mv >= 100.0)
        i -= env.i_pll_ma;
    if (env.v3v3_rf_mv >= 100.0)
        i -= env.i_rf_ma;
#endif
    for (int k = 0; k < 4; k++)
        if (group_supply[k] == HEATER_ON_5V)
            i += sim_heater_ma(k);                      /* the heaters' current comes from the 5 V input */
    return i;
}

double sim_i3v3_ma(void)
{
    double i = env.i3v3_ma;
    for (int k = 0; k < 4; k++)
        if (group_supply[k] == HEATER_ON_3V3)
            i += sim_heater_ma(k);                      /* RC3: the 3.3 V group from the 3.3 V input */
    return i;
}

uint16_t sim_ina_config(int ina) { return ina_cfg[ina]; }
void sim_ina_power_cycle(int ina) { ina_cfg[ina] = 0x7127; }

static uint16_t ina_word(double v, double lsb) { return (uint16_t)((uint16_t)(int16_t)lround(v / lsb) << 3); }

static uint16_t ina_read(int i, uint8_t reg)
{
    if (reg == 0xFE) return env.mon_wrong_id[i] ? 0x1234 : 0x5449;
    if (reg == 0xFF) return env.mon_wrong_id[i] ? 0x1234 : 0x3220;
    if (reg == 0x00) return ina_cfg[i];
    if (reg < 1 || reg > 6) return 0;
    int ch = (reg - 1) / 2, is_bus = (reg - 1) & 1;          /* 01h ch1 shunt, 02h ch1 bus, 03h ch2 shunt, ... */
    double bus_mv, i_ma, shunt_ohm;
    if (i == 0) {                                           /* U410: +3V3_PLL, +3V3_RF, +2V5_CML, 50 mohm each */
        static const double z = 0.05;
        bus_mv = ch == 0 ? env.v3v3_pll_mv : ch == 1 ? env.v3v3_rf_mv : env.v2v5_mv;
        i_ma = ch == 0 ? env.i_pll_ma : ch == 1 ? env.i_rf_ma : env.i_cml_ma;
        if (bus_mv < 100.0)
            i_ma = 0.0;                                     /* a dead rail draws nothing */
        shunt_ohm = z;
    } else {                                                /* U411: 5 V (20 mohm), 3.3 V (50 mohm), +2V8_GNSS (50) */
        if (ch == 0) { bus_mv = v5_pod(); i_ma = sim_i5_ma(); shunt_ohm = 0.02; }
        else if (ch == 1) { bus_mv = env.vdda_mv; i_ma = sim_i3v3_ma(); shunt_ohm = 0.05; }
        else { bus_mv = env.gnss_mv; i_ma = env.i_gnss_ma; shunt_ohm = 0.05; }
    }
    if ((ina_cfg[i] & 7) == 0 || (ina_cfg[i] & 7) == 4)
        return 0;                                           /* powered down */
    return is_bus ? ina_word(bus_mv, 8.0) : ina_word(i_ma * shunt_ohm * 1000.0, 40.0);   /* mV / 8, uV / 40 */
}

static uint16_t tx_read(int k, uint8_t reg)
{
    if (reg == 0x0F) return env.mon_wrong_id[2 + k] ? 0x1234 : 0x7500;
    if (reg == 0x01) return 0x00FF;
    if (reg != 0x00) return 0;
    if (sim_us - tx_reset_us[k] < 27800)
        return 0;                                           /* "reads 0 C until the first conversion is complete" */
    return (uint16_t)((uint16_t)(int16_t)lround(env.tx_temp_c[k] / 0.0625) << 4);
}

static int mon_access(int dev, const uint8_t *w, uint8_t wn, uint8_t *r, uint8_t rn)
{
    if (env.mon_nak[dev])
        return I2CM_ERR;
    uint8_t *ptr = dev < 2 ? &ina_ptr[dev] : &tx_ptr[dev - 2];
    if (wn >= 1)
        *ptr = w[0];
    if (wn == 3 && dev < 2 && *ptr == 0x00)
        ina_cfg[dev] = (uint16_t)((w[1] << 8) | w[2]);
    if (rn == 2) {
        uint16_t v = dev < 2 ? ina_read(dev, *ptr) : tx_read(dev - 2, *ptr);
        r[0] = (uint8_t)(v >> 8);
        r[1] = (uint8_t)v;
    }
    return I2CM_DONE;
}

int hw_i2c2_start(uint8_t addr7, const uint8_t *w, uint8_t wn, uint8_t *r, uint8_t rn)
{
    m2_polls = 0;
    if (m2_inflight)
        sim_i2c2_overlaps++;
    m2_inflight = 1;
    sim_i2c2_transactions++;
    if (addr7 == 0x00) {                                    /* general call: 0x06 = reset (7.5.3.1.6) */
        int any = 0;
        for (int k = 0; k < 4; k++)
            if (!env.tmp117_nak[k]) {
                any = 1;
                if (wn >= 1 && w[0] == 0x06)
                    tmp_reset(k);
            }
        for (int k = 0; k < 4; k++)                         /* the TMP1075s answer it too (7.3.2.7) */
            if (!env.mon_nak[2 + k] && wn >= 1 && w[0] == 0x06) {
                any = 1;
                tx_reset_us[k] = sim_us;
            }
        if (sim_sensors_general_call(w, wn))                /* the extra TMP1075s and the slow ADC */
            any = 1;
        m2_state = any ? I2CM_DONE : I2CM_ERR;
        return 0;
    }
    if (addr7 == 0x40 || addr7 == 0x41) {
        m2_state = mon_access(addr7 - 0x40, w, wn, r, rn);
        return 0;
    }
    if (addr7 >= 0x4C && addr7 <= 0x4F) {
        m2_state = mon_access(2 + addr7 - 0x4C, w, wn, r, rn);
        return 0;
    }
    int sst;
    if (sim_sensors_access(addr7, w, wn, r, rn, &sst)) {   /* the ADC, the extra TMP1075s, the BME688, the IMU */
        m2_state = sst;
        return 0;
    }
    int k = addr7 - TMP117_ADDR0;
    if (k < 0 || k > 3 || env.tmp117_nak[k]) {
        m2_state = I2CM_ERR;
        return 0;
    }
    if (wn >= 1)
        tmp_ptr[k] = w[0];
    if (wn == 3)
        tmp_write(k, tmp_ptr[k], (uint16_t)((w[1] << 8) | w[2]));
    if (rn == 2) {
        uint16_t v = tmp_read(k, tmp_ptr[k]);
        if (tmp_ptr[k] < 4) {
            v ^= tmp117m[k].flip_once[tmp_ptr[k]];
            tmp117m[k].flip_once[tmp_ptr[k]] = 0;
        }
        r[0] = (uint8_t)(v >> 8);
        r[1] = (uint8_t)v;
    }
    m2_state = I2CM_DONE;
    return 0;
}

int hw_i2c2_poll(void)
{
    if (m2_polls++ < env.i2c2_busy_polls)
        return I2CM_BUSY;
    m2_inflight = 0;
    return m2_state;
}

void hw_szg_slave_enable(uint8_t addr7) { i2cs_model_enable(addr7); }
uint32_t hw_pps_count(void) { return env.pps_edges; }

void hw_uid(uint32_t uid[3])
{
    uid[0] = 0x00123456u;
    uid[1] = 0x89ABCDEFu;
    uid[2] = 0x4C4F5431u;
}

uint8_t hw_reset_cause(void) { return env.reset_cause; }
int hw_cal_load(uint8_t *buf, unsigned n) { memcpy(buf, sim_cal_flash, n); return 0; }
int hw_cal_save(const uint8_t *buf, unsigned n) { memcpy(sim_cal_flash, buf, n); sim_cal_saves++; return 0; }
int sim_boot_req_ff_en, sim_boot_req_refbuf, sim_boot_req_ce, sim_boot_req_arm;
void hw_enter_bootloader(void)
{
    /* on the chip this resets; here, note what the pins were when it was asked for */
    sim_bootloader_requested = 1;
    sim_boot_req_ff_en = pins[PIN_FF_EN_A] | pins[PIN_FF_EN_B];
    sim_boot_req_refbuf = refbuf;
    sim_boot_req_ce = pins[PIN_PLL_CE];
#ifdef HEAT_ARM_PIN
    sim_boot_req_arm = pins[PIN_HEAT_ARM];
#endif
}

/* ---- the simulation's own interface ------------------------------------------------------------------------- */
int sim_pin(out_pin_t p) { return pins[p]; }
int sim_led(out_pin_t p) { return pins[p] == LED_LEVEL(1); }
int sim_refbuf(void) { return refbuf; }
uint16_t sim_pwm(int k) { return pwm[k]; }
uint8_t sim_atten(int ch) { return att_state[ch]; }
uint32_t sim_atten_latches(int ch) { return att_latches[ch]; }
int sim_spi_enabled(void) { return spi_on; }
double tps_vio_mv(int ch) { return tps_vout[ch]; }

/* the two TPS7A9401s from +5V (EN_UV tied to IN): each ramps up over its soft start once +5V is above dropout */
static void ldo_tick(void)
{
    int in_ok = (POD_RC3 ? env.v5_mv : v5_pod()) >= LDO_IN_MIN_MV;     /* gen/sch_control.py: RC3's on +5V_SZG */
    if (in_ok && !ldo_in_ok)
        ldo_start_us = sim_us;
    ldo_in_ok = in_ok;
    double frac = in_ok ? (double)(sim_us - ldo_start_us) / LDO_SOFTSTART_US : 0.0;
    double v = 3300.0 * (frac > 1.0 ? 1.0 : frac);
    env.v3v3_pll_mv = env.ldo_fail[0] ? 0.0 : v;
    env.v3v3_rf_mv = env.ldo_fail[1] ? 0.0 : v;
}

static void rails_tick(void)
{
    ldo_tick();
    if (rail_was_ok && !lmx_rail_ok())
        rail_off_at_us = sim_us;
    rail_was_ok = lmx_rail_ok();
    lmx_check_pins();
    int rf = env.v3v3_rf_mv >= 3000.0;
    if (rf && !rf_powered) {                                /* the PE43711 powers up at 31.75 dB */
        att_state[0] = att_state[1] = 127;
    }
    rf_powered = rf;
    if (!lmx_rail_ok() && lmx.powered) {
        lmx.powered = 0;
        lmx.locked = 0;
    }
    if (lmx_rail_ok() && pins[PIN_PLL_CE] && !lmx.powered) {   /* the rail returns under a high CE: power-on reset */
        lmx.powered = 1;
        lmx.ce_high_at_us = sim_us;
        memcpy(lmx.r, lmx_por, sizeof lmx.r);
    }
}

void sim_reset(void)
{
    sim_us = 1000;
    memset(&env, 0, sizeof env);
    env.rga_mv = 2944;                                      /* Port B: 0x31 */
    env.vio_mv = 0;
    env.v5_mv = 5000; env.v2v5_mv = 2500; env.vdda_mv = 3300;
    ldo_in_ok = 0;                                          /* power-up: the LDOs' soft start begins now */
    ldo_tick();
    env.det_mv[0] = env.det_mv[1] = 628;                    /* the ADL5904 at -18 dBm: 36.5 x (-18 + 35.2) mV */
    env.ref_hz = 125e6;                                     /* the drone's LBE-1421 (10 MHz: a lab reference) */
    for (int k = 0; k < 4; k++)
        env.temp_c[k] = 25.0;
    env.reset_cause = RESET_CAUSE_POWER;
    memset(&lmx, 0, sizeof lmx);
    memset(pins, 0, sizeof pins);
    pins[PIN_ALERT_N] = 1;
    pins[PIN_REF_FILTA] = 1;                        /* 10 k pull-up (FILTB is strapped high, not a pMCU pin) */
    pins[PIN_LED_LOCK] = LED_LEVEL(0);              /* dark */
#ifndef NO_LED_HEAT
    pins[PIN_LED_HEAT] = LED_LEVEL(0);
#endif
    pins[PIN_BAND_A_V1] = pins[PIN_BAND_A_V2] = bank_pull[0];  /* 100 k pulls (gen/bank.py PULL): A up (row C), */
    pins[PIN_BAND_B_V1] = pins[PIN_BAND_B_V2] = bank_pull[1];  /* B down (row D) */
    sim_band_hot_switches = 0;
    sim_band_fast_edges = 0;
    sim_band_switches[0] = sim_band_switches[1] = 0;
    band_moved_at_us[0] = band_moved_at_us[1] = 0;
    sim_edges_n = 0;
    refbuf = REFBUF_HIZ;
    memset(pwm, 0, sizeof pwm);
    spi_on = 0;
    last_kick_us = sim_us;
    sim_watchdog_max_gap_ms = 0;
    next_scan_us = 0;
    lmx_bits = 0;
    att_sr[0] = att_sr[1] = 0;
    att_state[0] = att_state[1] = 127;
    att_latches[0] = att_latches[1] = 0;
    rf_powered = 0;                                         /* the LDOs start their soft start at power-up */
    rail_off_at_us = 0;
    rail_was_ok = 0;
    tps_vout[0] = tps_vout[1] = 0;
    tps_page = 0;
    sim_temp_hook = 0;
    sim_temp_ctx = 0;
    sim_tick_hook = 0;
    sim_max_poll_us = 0;
    sim_bootloader_requested = 0;
    sim_cal_proven();
    sim_cal_saves = 0;
    m2_state = I2CM_IDLE;
    /* sensors whose EEPROM the firmware has already set up (a board that has booted before); tests of a fresh
     * board call sim_tmp117_eeprom(k, TMP117_FACTORY_...) */
    env.tmp117_prog_us = 7000;
    env.i_pll_ma = 70; env.i_rf_ma = 120; env.i_cml_ma = 350; env.i5_base_ma = 320; env.i3v3_ma = 350;
    env.gnss_mv = 0; env.i_gnss_ma = 0;                     /* S_GNSS_EN undriven: the LP5907 and the LNAs off */
    env.tx_temp_c[0] = 30.0; env.tx_temp_c[1] = 62.0; env.tx_temp_c[2] = 63.0; env.tx_temp_c[3] = 28.0;
    ina_cfg[0] = ina_cfg[1] = 0x7127;
    ina_ptr[0] = ina_ptr[1] = 0;
    for (int k = 0; k < 4; k++) {
        tx_ptr[k] = 0;
        tx_reset_us[k] = sim_us;                            /* power-up: the first conversion 27.8 ms later */
    }
    m2_inflight = 0;
    sim_i2c2_overlaps = sim_i2c2_transactions = 0;
    env.i2c2_busy_polls = 1;
    memset(tmp117m, 0, sizeof tmp117m);
    for (int k = 0; k < 4; k++)
        sim_tmp117_eeprom(k, TMP117_CONFIG, 0x2A80, 0x2800);
    sim_sensors_reset();
    i2cs_model_reset();
}

void sim_boot(void)
{
    sim_reset();
    app_init();
}

/* the chip's pins at reset: every output in analog mode, so each line rests on its pulls (FF_EN low, PLL_CE low, the
 * band lines on theirs, the PWMs off, HEAT_ARM low, the LEDs dark, ALERT_N released) */
static void pins_to_reset(void)
{
    memset(pins, 0, sizeof pins);
    pins[PIN_ALERT_N] = 1;
    pins[PIN_LED_LOCK] = LED_LEVEL(0);
#ifndef NO_LED_HEAT
    pins[PIN_LED_HEAT] = LED_LEVEL(0);
#endif
    pins[PIN_BAND_A_V1] = pins[PIN_BAND_A_V2] = bank_pull[0];
    pins[PIN_BAND_B_V1] = pins[PIN_BAND_B_V2] = bank_pull[1];
    pins[PIN_REF_FILTA] = 1;
    refbuf = REFBUF_HIZ;
    memset(pwm, 0, sizeof pwm);
    spi_on = 0;
}

void sim_mcu_reset(uint8_t cause)
{
    pins_to_reset();
    env.reset_cause = cause;
    last_kick_us = sim_us;
    i2cs_model_reset();
    app_init();
}

void sim_cal_blank(void) { memset(sim_cal_flash, 0xFF, sizeof sim_cal_flash); }

static void put16(uint8_t *c, unsigned off, uint16_t v) { c[off] = (uint8_t)v; c[off + 1] = (uint8_t)(v >> 8); }

void sim_cal_proven(void)
{
    /* the firmware's own defaults (regs.c cal_defaults()) with the heaters' autostart flag set, the calibration taken at
     * the default set point, and its CRC */
    uint8_t *c = sim_cal_flash;
    memset(c, 0xFF, 128);
    put16(c, CAL_MAGIC_OFF, CAL_MAGIC);
    for (int ch = 0; ch < 2; ch++) {
        put16(c, CAL_DET_INTERCEPT(ch), (uint16_t)(int16_t)DET_INTERCEPT_CDBM);
        put16(c, CAL_DET_SLOPE(ch), DET_SLOPE_UV_PER_DB);
        put16(c, SENS_CAL_DET_INTERCEPT(ch), (uint16_t)(int16_t)DET_INTERCEPT_CDBM);
        put16(c, SENS_CAL_DET_SLOPE(ch), DET_SLOPE_UV_PER_DB);
    }
    for (int k = 0; k < 4; k++) {
        put16(c, CAL_TEMP_OFFSET(k), 0);
        put16(c, CAL_HEATER_FS_MA(k), (uint16_t)group_fs_at_3v3[k]);
    }
    put16(c, CAL_HEAT_AUTO, CAL_HEAT_AUTO_ON);
    put16(c, CAL_SETPOINT, SETPOINT_DEFAULT_C100);
    put16(c, CAL_AT_SETPOINT, SETPOINT_DEFAULT_C100);
    uint16_t crc = crc16_ccitt(c, CAL_CRC_OFF);
    c[CAL_CRC_OFF] = (uint8_t)(crc >> 8);
    c[CAL_CRC_OFF + 1] = (uint8_t)crc;
}

void sim_advance_us(uint32_t us)
{
    sim_us += us;
    rails_tick();
    lmx_tick();
    tmp_convert();
}

void sim_run_ms(uint32_t ms)
{
    for (uint32_t i = 0; i < ms; i++) {
        sim_advance_us(1000);
        uint64_t t0 = sim_us;
        app_poll();
        if (sim_us - t0 > sim_max_poll_us)
            sim_max_poll_us = sim_us - t0;
        if (sim_tick_hook)
            sim_tick_hook();
    }
}

/* ---- the SYZYGY bus: the pod and the Brain-1's TPS65400 ------------------------------------------------------ */
#define TPS65400_ADDR 0x6A

static int tps_write(const uint8_t *buf, int n)
{
    /* smartvio-brain.cpp applyVIO(): 0x10 = 0x20 (write protect off), 0x00 = page (0: VIO1, 1: VIO2),
     * 0xD8 = VREF code with VREF = VOUT[10 mV] * 531 / 1000 - 60.  Modelled: VOUT = (code + 60) / 0.531 x 10 mV. */
    if (n == 2 && buf[0] == 0x00)
        tps_page = buf[1] & 1;
    if (n == 2 && buf[0] == 0xD8)
        tps_vout[tps_page] = (buf[1] + 60) * 10000.0 / 531.0;     /* mV */
    return n;
}

static uint32_t byte_us(void) { return 90; }                /* 9 clocks at 100 kHz */

int bus_write(uint8_t addr, const uint8_t *buf, int n)
{
    if (addr == TPS65400_ADDR)
        return tps_write(buf, n);
    sim_advance_us(byte_us());
    if (!i2cs_start(addr, 0))
        return -1;
    for (int i = 0; i < n; i++) {
        sim_advance_us(byte_us());
        if (!i2cs_write_byte(buf[i])) {
            i2cs_stop();
            return -1;
        }
    }
    i2cs_stop();
    return n;
}

int bus_read(uint8_t addr, uint8_t *buf, int n)
{
    if (addr == TPS65400_ADDR)
        return -1;
    sim_advance_us(byte_us());
    if (!i2cs_start(addr, 1))
        return -1;
    for (int i = 0; i < n; i++) {
        sim_advance_us(byte_us());
        buf[i] = i2cs_read_byte(i < n - 1);
    }
    i2cs_stop();
    return n;
}

int bus_write_read(uint8_t addr, const uint8_t *w, int wn, uint8_t *r, int rn)
{
    if (!i2cs_start(addr, 0))
        return -1;
    for (int i = 0; i < wn; i++)
        i2cs_write_byte(w[i]);
    if (!i2cs_start(addr, 1))                               /* repeated START */
        return -1;
    for (int i = 0; i < rn; i++)
        r[i] = i2cs_read_byte(i < rn - 1);
    i2cs_stop();
    return rn;
}

int pod_read(uint16_t sub, uint8_t *buf, int n)
{
    uint8_t a[2] = { (uint8_t)(sub >> 8), (uint8_t)sub };
    int addr = i2cs_model_addr();
    if (!addr || bus_write((uint8_t)addr, a, 2) != 2)
        return -1;
    return bus_read((uint8_t)addr, buf, n);
}

int pod_write(uint16_t sub, const uint8_t *buf, int n)
{
    uint8_t t[2 + 64];
    int addr = i2cs_model_addr();
    t[0] = (uint8_t)(sub >> 8);
    t[1] = (uint8_t)sub;
    memcpy(t + 2, buf, (size_t)n);
    return (addr && bus_write((uint8_t)addr, t, n + 2) == n + 2) ? n : -1;
}

uint16_t pod_reg16(uint16_t off)
{
    uint8_t b[2] = { 0, 0 };
    pod_read((uint16_t)(0x4000 + off), b, 2);
    return (uint16_t)(b[0] | (b[1] << 8));
}

uint32_t pod_reg32(uint16_t off)
{
    uint8_t b[4] = { 0, 0, 0, 0 };
    pod_read((uint16_t)(0x4000 + off), b, 4);
    return (uint32_t)b[0] | ((uint32_t)b[1] << 8) | ((uint32_t)b[2] << 16) | ((uint32_t)b[3] << 24);
}

int pod_wreg16(uint16_t off, uint16_t v)
{
    uint8_t b[2] = { (uint8_t)v, (uint8_t)(v >> 8) };
    return pod_write((uint16_t)(0x4000 + off), b, 2);
}

int pod_wreg32(uint16_t off, uint32_t v)
{
    uint8_t b[4] = { (uint8_t)v, (uint8_t)(v >> 8), (uint8_t)(v >> 16), (uint8_t)(v >> 24) };
    return pod_write((uint16_t)(0x4000 + off), b, 4);
}
