/* monitor.c - the telemetry chips on the sensors' I2C bus, without blocking (monitor.h).
 *
 * Every MON_PERIOD_MS, one cycle, one device after another, one bus operation per call (so the TMP117s, which share
 * the bus through sensbus.c, get it between any two of ours):
 *   INA3221 (U410, U411): until identified, Manufacturer ID (FEh) = 5449h and Die ID (FFh) = 3220h; then the
 *     Configuration register (00h), rewritten if it is not MON_INA_CONFIG (after a power glitch it is back at its
 *     reset value 7127h); then each channel's shunt voltage (01h, 03h, 05h: bits 15-3, 40 uV) and bus voltage (02h,
 *     04h, 06h: bits 15-3, 8 mV), big-endian, two's complement (data sheet 8.2).
 *   TMP1075 (U510-U513): until identified, Device ID (0Fh) = 7500h; then Temperature (00h: bits 15-4, 0.0625 C).
 *     They run on their power-up configuration (continuous, 27.5 ms); the TMP117s' boot-time general-call reset
 *     (tmp117.c) puts them back to it too, and the first cycle waits MON_FIRST_MS for their first conversion.
 * A NAK, a bus error, a wrong ID or an implausible temperature fails the device's cycle: MON_FAIL_COUNT in a row mark
 * it failed (its readings are then withheld), MON_RECOVER_COUNT good cycles in a row clear it.  A device's readings
 * change only when its whole cycle succeeded, so one register never mixes two cycles. */
#include "monitor.h"
#include "board.h"
#include "config.h"
#include "sensbus.h"

#define INA_CONFIG_REG 0x00
#define INA_MFR_REG    0xFE
#define INA_DIE_REG    0xFF
#define INA_MFR_ID     0x5449u
#define INA_DIE_ID     0x3220u
#define TMPX_TEMP_REG  0x00
#define TMPX_ID_REG    0x0F
#define TMPX_ID        0x7500u

enum { S_ID1, S_ID2, S_CFG, S_CFG_W, S_DATA0, S_END = S_DATA0 + 6 };   /* INA: 6 data reads; TMP1075: S_DATA0 only */

typedef struct { uint8_t ided, failed, fails, goods, have; } mdev_t;

static const uint8_t dev_addr[MON_NDEV] = { MON_INA_U410_ADDR, MON_INA_U411_ADDR, MON_TMP1075_ADDR0,
                                            MON_TMP1075_ADDR0 + 1, MON_TMP1075_ADDR0 + 2, MON_TMP1075_ADDR0 + 3 };
/* shunts in mohm per INA channel (gen/sch_control.py telemetry(); U411 ch3's R901 is on the GNSS sheet) */
static const uint16_t shunt_mohm[2][3] = { { 50, 50, 50 }, { 20, 50, 50 } };

static mdev_t d[MON_NDEV];
static int16_t sh[2][3], bus[2][3];             /* committed readings, in LSBs (40 uV, 8 mV) */
static int16_t tx[MON_NTEMP];                   /* committed, 0.01 C */
static int16_t w_sh[3], w_bus[3], w_t;          /* the device in progress */
static uint16_t cfg_seen[2];
static uint8_t wbuf[3], rbuf[2];
static int dev = -1, step, busy, started;
static uint8_t cfg_ok;
static uint32_t t_next, cycles, t_now, t_read[MON_NDEV];

static int is_ina(int k) { return k <= MON_U411; }

void monitor_init(void)
{
    for (int k = 0; k < MON_NDEV; k++)
        d[k] = (mdev_t){0};
    dev = -1;
    busy = started = 0;
    cycles = 0;
}

static uint16_t rd16(void) { return (uint16_t)((rbuf[0] << 8) | rbuf[1]); }

/* the operation for (dev, step), or -1 if the step is skipped */
static int op_for(int k, int s, uint8_t *wn, uint8_t *rn)
{
    *rn = 2;
    *wn = 1;
    if (is_ina(k)) {
        switch (s) {
        case S_ID1: if (d[k].ided) return -1; wbuf[0] = INA_MFR_REG; return 0;
        case S_ID2: if (d[k].ided) return -1; wbuf[0] = INA_DIE_REG; return 0;
        case S_CFG: wbuf[0] = INA_CONFIG_REG; return 0;
        case S_CFG_W:
            if (cfg_ok) return -1;
            wbuf[0] = INA_CONFIG_REG;
            wbuf[1] = (uint8_t)(MON_INA_CONFIG >> 8);
            wbuf[2] = (uint8_t)MON_INA_CONFIG;
            *wn = 3;
            *rn = 0;
            return 0;
        default:
            if (s >= S_END) return -1;
            wbuf[0] = (uint8_t)(1 + (s - S_DATA0));    /* 01h ch1 shunt, 02h ch1 bus, ... 06h ch3 bus */
            return 0;
        }
    }
    switch (s) {
    case S_ID1: if (d[k].ided) return -1; wbuf[0] = TMPX_ID_REG; return 0;
    case S_DATA0: wbuf[0] = TMPX_TEMP_REG; return 0;
    default: return -1;
    }
}

static void dev_fail(int k)
{
    d[k].goods = 0;
    if (d[k].fails < 255)
        d[k].fails++;
    if (d[k].fails >= MON_FAIL_COUNT) {
        d[k].failed = 1;
        d[k].ided = 0;                          /* identify it again before trusting it */
    }
}

static void dev_good(int k)
{
    d[k].fails = 0;
    d[k].have = 1;
    t_read[k] = t_now;
    if (d[k].failed && ++d[k].goods >= MON_RECOVER_COUNT)
        d[k].failed = 0;
    if (is_ina(k)) {
        for (int c = 0; c < 3; c++) {
            sh[k][c] = w_sh[c];
            bus[k][c] = w_bus[c];
        }
    } else {
        tx[k - MON_U510] = w_t;
    }
}

static void next_device(void)
{
    dev++;
    step = S_ID1;
    cfg_ok = 0;
    if (dev >= MON_NDEV)
        dev = -1;
}

/* the result of the operation at (dev, step); moves on */
static void after(int r)
{
    int k = dev;
    if (r != I2CM_DONE) {
        dev_fail(k);
        next_device();
        return;
    }
    uint16_t v = rd16();
    if (is_ina(k)) {
        if ((step == S_ID1 && v != INA_MFR_ID) || (step == S_ID2 && v != INA_DIE_ID)) {
            dev_fail(k);                        /* something else answers at this address */
            next_device();
            return;
        }
        if (step == S_ID2)
            d[k].ided = 1;
        if (step == S_CFG) {
            cfg_seen[k] = v;
            cfg_ok = v == MON_INA_CONFIG;
        }
        if (step >= S_DATA0) {
            int n = step - S_DATA0;
            int16_t val = (int16_t)((int16_t)v >> 3);  /* bits 15-3, sign-extended */
            if (n & 1)
                w_bus[n / 2] = val;
            else
                w_sh[n / 2] = val;
        }
    } else {
        if (step == S_ID1) {
            if (v != TMPX_ID) {
                dev_fail(k);
                next_device();
                return;
            }
            d[k].ided = 1;
        }
        if (step == S_DATA0) {
            int32_t c = (int32_t)(int16_t)v * 100;      /* raw / 256 C */
            c = c >= 0 ? (c + 128) / 256 : -((-c + 128) / 256);
            if (c < TEMP_PLAUSIBLE_MIN_C100 || c > TEMP_PLAUSIBLE_MAX_C100) {
                dev_fail(k);
                next_device();
                return;
            }
            w_t = (int16_t)c;
        }
    }
    step++;
}

int monitor_poll(uint32_t now)
{
    t_now = now;
    if (busy) {
        int r = sb_poll(SB_MONITOR, now);
        if (r == I2CM_BUSY)
            return 0;
        busy = 0;
        after(r);
        return 0;                               /* the next operation on a later call: the bus is free meanwhile */
    }
    if (dev < 0) {
        if (!started) {
            started = 1;
            t_next = now + MON_FIRST_MS;
        }
        if ((int32_t)(now - t_next) < 0)
            return 0;
        t_next = now + MON_PERIOD_MS;
        dev = 0;
        step = S_ID1;
        cfg_ok = 0;
    }
    for (;;) {                                  /* find the next operation, or the end of this device */
        uint8_t wn, rn;
        if (step >= (is_ina(dev) ? S_END : S_DATA0 + 1)) {
            dev_good(dev);
            next_device();
            if (dev < 0) {
                cycles++;
                return 1;
            }
            continue;
        }
        if (op_for(dev, step, &wn, &rn) < 0) {
            step++;
            continue;
        }
        int r = sb_start(SB_MONITOR, dev_addr[dev], wbuf, wn, rn ? rbuf : 0, rn, now);
        if (r == SB_TAKEN)
            return 0;                           /* the TMP117s have the bus: try again on the next call */
        if (r == SB_REFUSED) {
            after(I2CM_ERR);
            return 0;
        }
        busy = 1;
        return 0;
    }
}

/* a device keeps its last readings through a bad cycle or two; MON_FAIL_COUNT in a row withhold them */
int monitor_ok(int k) { return d[k].ided && d[k].have && !d[k].failed; }
int monitor_fault(int k) { return d[k].failed; }

static int rail_dev(int r) { return (r == MRAIL_5V || r == MRAIL_3V3) ? MON_U411 : MON_U410; }
static int rail_ch(int r)
{
    static const uint8_t ch[MRAIL_N] = { [MRAIL_5V] = 0, [MRAIL_3V3_PLL] = 0, [MRAIL_3V3_RF] = 1,
                                         [MRAIL_2V5_CML] = 2, [MRAIL_3V3] = 1 };
    return ch[r];
}

static int32_t ch_ma(int i, int c)                  /* shunt voltage (40 uV LSB) / shunt, rounded */
{
    int32_t uv = (int32_t)sh[i][c] * 40;
    int32_t m = shunt_mohm[i][c];
    return uv >= 0 ? (uv + m / 2) / m : -((-uv + m / 2) / m);
}

int monitor_rail_valid(int r) { return monitor_ok(rail_dev(r)); }
int32_t monitor_rail_mv(int r) { return (int32_t)bus[rail_dev(r)][rail_ch(r)] * 8; }
int32_t monitor_rail_ma(int r) { return ch_ma(rail_dev(r), rail_ch(r)); }

int monitor_gnss_valid(void) { return monitor_ok(MON_U411); }
int32_t monitor_gnss_mv(void) { return (int32_t)bus[MON_U411][2] * 8; }
int32_t monitor_gnss_ma(void) { return ch_ma(MON_U411, 2); }

int monitor_temp_valid(int k) { return monitor_ok(MON_U510 + k); }
int16_t monitor_temp_c100(int k) { return tx[k]; }
uint32_t monitor_cycles(void) { return cycles; }
uint32_t monitor_read_ms(int k) { return t_read[k]; }
uint16_t monitor_ina_config_seen(int ina) { return cfg_seen[ina]; }
