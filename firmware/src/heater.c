/* heater.c - four PI loops (HEATER_N).
 *
 * Each step (every TMP117 cycle, 250 ms):
 *   e = setpoint - T                                   (C)
 *   u = Kp e + I                                       (mW)
 *   limited: 0 <= u <= the group's maximum; then the groups on 5 V scaled down together if their sum exceeds the 5 V
 *   limit (RC3 has a group on 3.3 V outside it), then all of them if their sum exceeds the total limit; then each held
 *   within HEATER_RATE_MW_PER_S of its last value (no current steps on the supply rails)
 *   I += Ki e dt, unless the output is limited in the direction the error pushes (conditional integration, the
 *   anti-windup), and I is kept within 0 .. the group's maximum.
 * A loop that is told not to run drops to zero at once (no rate limit on the way to off) and forgets its integral. */
#include "heater.h"
#include "config.h"
#if POD_RC3
#include "gen/heater_params_rc3.h"           /* RC3's layout A (DRONECHIRP_REV=rc3 tools/heater_design.py) */
#else
#include "gen/heater_params.h"
#endif

static const float kp0[HEATER_N] = HEATER_KP_MW_PER_C;
static const float ki0[HEATER_N] = HEATER_KI_MW_PER_CS;
static float integ[HEATER_N];
static float out[HEATER_N];

void heater_init(void)
{
    for (int k = 0; k < HEATER_N; k++)
        integ[k] = out[k] = 0.0f;
}

void heater_reset(int k)
{
    integ[k] = 0.0f;
    out[k] = 0.0f;
}

static float clampf(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }

void heater_step(const heater_in_t *in)
{
    float e[HEATER_N], u[HEATER_N], want[HEATER_N], sum = 0.0f;
    float g = (float)in->gain_pct / 100.0f;
    float step = HEATER_RATE_MW_PER_S * in->dt_s;

    for (int k = 0; k < HEATER_N; k++) {
        if (!in->run[k]) {
            heater_reset(k);
            e[k] = u[k] = want[k] = 0.0f;
            continue;
        }
        e[k] = (float)(in->setpoint_c100 - in->t_c100[k]) / 100.0f;
        u[k] = kp0[k] * g * e[k] + integ[k];
        want[k] = clampf(u[k], 0.0f, (float)in->group_max_mw[k]);
        sum += want[k];
    }
    float sum5 = 0.0f;
    for (int k = 0; k < HEATER_N; k++)
        if (!in->on_3v3[k])
            sum5 += want[k];
    if (sum5 > (float)in->v5_max_mw && sum5 > 0.0f) {
        float scale5 = (float)in->v5_max_mw / sum5;
        sum = 0.0f;
        for (int k = 0; k < HEATER_N; k++) {
            if (!in->on_3v3[k])
                want[k] *= scale5;
            sum += want[k];
        }
    }
    if (sum > (float)in->total_max_mw && sum > 0.0f) {
        float scale = (float)in->total_max_mw / sum;
        for (int k = 0; k < HEATER_N; k++)
            want[k] *= scale;
    }
    for (int k = 0; k < HEATER_N; k++) {
        if (!in->run[k])
            continue;
        float p = clampf(want[k], out[k] - step, out[k] + step);
        int held_high = p < u[k] - 1e-3f && e[k] > 0.0f;
        int held_low = p > u[k] + 1e-3f && e[k] < 0.0f;
        if (!held_high && !held_low)
            integ[k] = clampf(integ[k] + ki0[k] * g * e[k] * in->dt_s, 0.0f, (float)in->group_max_mw[k]);
        out[k] = p;
    }
}

float heater_mw(int k) { return out[k]; }
float heater_integral(int k) { return integ[k]; }
float heater_total_mw(void) { return out[0] + out[1] + out[2] + out[3]; }


uint16_t heater_fuse_cap_mw(int16_t t_c100, int t_ok, int32_t i_other_ma, uint32_t v5_mv)
{
    static const int16_t tc[] = FUSE_HOLD_T_C;
    static const uint16_t hold_ma[] = FUSE_HOLD_MA;
    const int n = (int)(sizeof tc / sizeof tc[0]);
    float t = t_ok ? (float)t_c100 / 100.0f : (float)FUSE_FALLBACK_C;
    float hold;
    if (t <= (float)tc[0]) {
        hold = hold_ma[0];
    } else if (t >= (float)tc[n - 1]) {                  /* held at the curve's last (70 C) point */
        hold = hold_ma[n - 1];
    } else {
        int k = 1;
        while (t > (float)tc[k])
            k++;
        hold = (float)hold_ma[k - 1] + ((float)hold_ma[k] - (float)hold_ma[k - 1]) * (t - (float)tc[k - 1])
                                         / (float)(tc[k] - tc[k - 1]);
    }
    float i_heat = hold * (float)FUSE_HOLD_PCT / 100.0f - (float)(i_other_ma >= 0 ? i_other_ma : FUSE_I_OTHER_MA);
    float mw = i_heat > 0.0f ? i_heat * (float)v5_mv / 1000.0f : 0.0f;
    return (uint16_t)(mw > 65535.0f ? 65535.0f : mw);
}
