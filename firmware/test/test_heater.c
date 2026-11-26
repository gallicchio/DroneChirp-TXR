/* test_heater.c - the whole heater chain on the thermal model: TMP117 driver -> four PI loops -> PWM -> the heater
 * groups' power (the current loop's model: duty x full scale x 5 V) -> the lumped 4-node model of the zone made by
 * tools/heater_design.py from sim/thermal_layout.py's model of the chosen layout (test/gen/thermal_model.h).  Each
 * group's heat divides by current between its five resistors (KR P^2) and its BCP56 (the rest); the heater current
 * follows its set point through the schematic's 2-pole filter (16.9 k / 1 uF / 16.9 k / 1 uF || 4.7 k) and reaches
 * its sensor after the diffusion lag.  From cold to the set point, then a 10 C ambient drop. */
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "t.h"
#include "sim.h"
#include "app.h"
#include "config.h"
#include "regs.h"
#include "heater.h"
#include "gen/thermal_model.h"
#include "sim_sensors.h"

_Static_assert(TM_NG == HEATER_N, "the thermal model and the firmware must have the same number of loops");
_Static_assert(TM_P_TOTAL_MAX_MW == HEATER_MAX_MW_DEFAULT, "the model was designed for the firmware's budget");

typedef struct {
    int c;              /* the case */
    double L[TM_NG][TM_NG];     /* inverse of Meq = GR 5/6 + GQ/6, W/K */
    double C[TM_NG], lag[TM_NG];
    double T[TM_NG], q[TM_NG];  /* node temperatures; each group's lagged power, W */
    double T0[TM_NG];   /* no-heater temperatures (ambient and the parts' own heat) */
    double peak_total_mw, peak_group_mw, last_total_mw;
    double f1[TM_NG], f2[TM_NG];   /* the set-point filter's two capacitor voltages, scaled to mW at the output */
} plant_t;

static plant_t pl;

/* Gauss-Jordan with partial pivoting; returns 0 if singular */
static int inv_n(const double a_in[TM_NG][TM_NG], double o[TM_NG][TM_NG])
{
    double a[TM_NG][2 * TM_NG];
    for (int i = 0; i < TM_NG; i++)
        for (int j = 0; j < 2 * TM_NG; j++)
            a[i][j] = j < TM_NG ? a_in[i][j] : (j - TM_NG == i);
    for (int col = 0; col < TM_NG; col++) {
        int piv = col;
        for (int r = col + 1; r < TM_NG; r++)
            if (fabs(a[r][col]) > fabs(a[piv][col]))
                piv = r;
        if (fabs(a[piv][col]) < 1e-12)
            return 0;
        for (int j = 0; j < 2 * TM_NG; j++) {
            double t = a[col][j];
            a[col][j] = a[piv][j];
            a[piv][j] = t;
        }
        double d = a[col][col];
        for (int j = 0; j < 2 * TM_NG; j++)
            a[col][j] /= d;
        for (int r = 0; r < TM_NG; r++) {
            if (r == col)
                continue;
            double f = a[r][col];
            for (int j = 0; j < 2 * TM_NG; j++)
                a[r][j] -= f * a[col][j];
        }
    }
    for (int i = 0; i < TM_NG; i++)
        for (int j = 0; j < TM_NG; j++)
            o[i][j] = a[i][TM_NG + j];
    return 1;
}

static double temp_hook(int k, void *ctx)
{
    (void)ctx;
    return pl.T[k];
}

static void tick(void)
{
    /* the plant, integrated each millisecond */
    const double dt = 1e-3;
    double tot = 0;
    const double r1 = tm_pwm_filter[0], c1 = tm_pwm_filter[1], r2 = tm_pwm_filter[2], c2 = tm_pwm_filter[3];
    const double r3 = tm_pwm_filter[4], g = r3 / (r1 + r2 + r3);
    for (int k = 0; k < TM_NG; k++) {
        double p = sim_heater_mw(k);       /* the gated PWM's power, before the filter */
        tot += p;
        if (p > pl.peak_group_mw)
            pl.peak_group_mw = p;
        for (int i = 0; i < 4; i++) {      /* the ladder, in 0.25 ms steps */
            const double h = dt / 4, vin = p / g;
            double d1 = ((vin - pl.f1[k]) / r1 - (pl.f1[k] - pl.f2[k]) / r2) / c1;
            double d2 = ((pl.f1[k] - pl.f2[k]) / r2 - pl.f2[k] / r3) / c2;
            pl.f1[k] += d1 * h;
            pl.f2[k] += d2 * h;
        }
        pl.q[k] += (pl.f2[k] / 1000.0 - pl.q[k]) * dt / pl.lag[k];
    }
    pl.last_total_mw = tot;
    if (tot > pl.peak_total_mw)
        pl.peak_total_mw = tot;
    /* the plate's steady state for the lagged powers, then each node relaxes towards it */
    double ss[TM_NG], dT[TM_NG];
    for (int i = 0; i < TM_NG; i++) {
        ss[i] = pl.T0[i];
        for (int j = 0; j < TM_NG; j++) {
            double pr = TM_KR_PER_W * pl.q[j] * pl.q[j];
            ss[i] += tm_cases[pl.c].GR[i][j] * pr + tm_cases[pl.c].GQ[i][j] * (pl.q[j] - pr);
        }
    }
    for (int i = 0; i < TM_NG; i++) {
        double flow = 0;
        for (int j = 0; j < TM_NG; j++)
            flow += pl.L[i][j] * (ss[j] - pl.T[j]);
        dT[i] = flow / pl.C[i] * dt;
    }
    for (int i = 0; i < TM_NG; i++)
        pl.T[i] += dT[i];
}

static int case_named(const char *s)
{
    for (int c = 0; c < TM_NCASES; c++)
        if (strstr(tm_cases[c].name, s))
            return c;
    return 0;
}

static void setup(int c, double lag_x, double c_x)
{
    double Meq[TM_NG][TM_NG];
    memset(&pl, 0, sizeof pl);
    pl.c = c;
    for (int i = 0; i < TM_NG; i++)
        for (int j = 0; j < TM_NG; j++)
            Meq[i][j] = tm_cases[c].GR[i][j] * 5.0 / 6.0 + tm_cases[c].GQ[i][j] / 6.0;
    CHECK(inv_n(Meq, pl.L));
    for (int k = 0; k < TM_NG; k++) {
        pl.T0[k] = tm_cases[c].T0[k];
        pl.C[k] = tm_C[k] * c_x;
        pl.lag[k] = tm_lag_s[k] * lag_x;
        pl.T[k] = pl.T0[k];
    }
    sim_boot();
    /* U515 at the model's board temperature beside F401 in this case (sim/thermal.py, docs/THERMAL.md "F401"; the
     * Brain-1 18 C over the lab's air, 10 C over flight's): F401's warm-up cap (config.h) follows it */
    senv.tmpx_c[FUSE_TMPX_K] = strstr(tm_cases[c].name, "prop wash") ? 11.6
                             : strstr(tm_cases[c].name, "hot day") ? 49.3 : 41.5;
    sim_temp_hook = temp_hook;
    sim_tick_hook = tick;
    sim_run_ms(30);                             /* R_GA read: the pod answers on the bus */
}

typedef struct { double overshoot, settled_err, step_peak, final_err; int crossings; int zone_ok; } result_t;

static int all_regulate(const int *reg)
{
    for (int k = 0; k < TM_NG; k++)
        if (!reg[k])
            return 0;
    return 1;
}

static int none_regulate(const int *reg)
{
    for (int k = 0; k < TM_NG; k++)
        if (reg[k])
            return 0;
    return 1;
}

/* the loops the model says can hold 65 C (tools/heater_design.py: the steady state within 0..2 W a group and the
 * 6.5 W total), at the case's air and 10 C colder */
static result_t run_case(int c, double lag_x, double c_x, int verbose)
{
    result_t r = { -1e9, 0, 0, 0, 0, 0 };
    const int *ok = tm_cases[c].reg, *ok2 = tm_cases[c].reg_drop;
    setup(c, lag_x, c_x);
    /* 90 min from cold, sampled every 10 s */
    for (int s = 0; s < 540; s++) {
        sim_run_ms(10000);
        for (int k = 0; k < TM_NG; k++) {
            if (!ok[k])
                continue;
            if (pl.T[k] - 65.0 > r.overshoot)
                r.overshoot = pl.T[k] - 65.0;
            if (s >= 480 && fabs(pl.T[k] - 65.0) > r.settled_err)
                r.settled_err = fabs(pl.T[k] - 65.0);
        }
    }
    r.zone_ok = (pod_reg16(REG_STATUS) & ST_ZONE_OK) != 0;
    /* the air drops 10 C */
    for (int k = 0; k < TM_NG; k++)
        pl.T0[k] -= 10.0;
    double last[TM_NG] = { 0 };
    for (int s = 0; s < 540; s++) {
        sim_run_ms(10000);
        for (int k = 0; k < TM_NG; k++) {
            if (!ok2[k])
                continue;
            double e = pl.T[k] - 65.0;
            if (fabs(e) > r.step_peak)
                r.step_peak = fabs(e);
            if (s >= 420) {                     /* the last 20 min */
                if (fabs(e) > r.final_err)
                    r.final_err = fabs(e);
            }
            if (s >= 180 && fabs(e) > 0.03) {   /* sign changes of a visible error after the first 30 min */
                if (last[k] != 0 && (e > 0) != (last[k] > 0))
                    r.crossings++;
                last[k] = e;
            }
        }
    }
    if (verbose)
        printf("    %-26s lag x%.0f C x%.1f: overshoot %+.3f C, settled +-%.4f C, 10 C drop: %s peak %.3f C, final "
               "+-%.4f C, crossings %d; peak power %.0f mW total, %.0f mW in a group, %.0f mW at the end\n",
               tm_cases[c].name, lag_x, c_x, r.overshoot, r.settled_err,
               none_regulate(ok2) ? "(no loop can hold: the budget is spent)" : "", r.step_peak, r.final_err,
               r.crossings, pl.peak_total_mw, pl.peak_group_mw, pl.last_total_mw);
    return r;
}

static void t_closed_loop(void)
{
    for (int c = 0; c < TM_NCASES; c++) {
        int hot = strstr(tm_cases[c].name, "hot day") != NULL;
        result_t r = run_case(c, 1.0, 1.0, 1);
        /* on the hot day the zone starts 7-12 C below the set point and the loops' warm-up overshoots ~1.2 C */
        CHECK(r.overshoot < (hot ? 1.5 : 0.5));
        CHECK(r.settled_err < 0.05);
        CHECK(r.step_peak < 2.0);
        CHECK(r.final_err < 0.05);
        CHECK(r.crossings <= 2);
        CHECK(pl.peak_total_mw <= HEATER_MAX_MW_DEFAULT * 1.01);
        CHECK(pl.peak_group_mw <= HEATER_GROUP_MAX_MW * 1.01);
        CHECK_EQ(pod_reg16(REG_STATUS) & ST_OVERTEMP, 0);
        if (all_regulate(tm_cases[c].reg))
            CHECK(r.zone_ok);
        /* where 10 C colder needs more than the budget (prop wash at 0 C uses all 6.5 W), the firmware holds the
         * groups at the total limit, no more */
        if (none_regulate(tm_cases[c].reg_drop))
            CHECK(pl.last_total_mw > HEATER_MAX_MW_DEFAULT * 0.97 && pl.last_total_mw <= HEATER_MAX_MW_DEFAULT * 1.01);
    }
    /* every loop runs: each group's heater, PWM channel 4 included, carries current at the set point */
    setup(case_named("prop wash"), 1.0, 1.0);
    sim_run_ms(90 * 60 * 1000);
    for (int k = 0; k < HEATER_N; k++) {
        CHECK(sim_pwm(k) > 0);
        CHECK_NEAR(pod_reg16(REG_HEATER_MW + 2 * k), tm_cases[pl.c].p_w[k] * 1000.0, 120.0);
        CHECK_NEAR(pod_reg16(REG_HEATER_MA_K(k)), sim_heater_mw(k) / 5.0, 3);
        CHECK_NEAR((int16_t)pod_reg16(REG_TEMP + 2 * k), 6500, 2);
    }
}

static void t_robustness(void)
{
    /* the model's dead time three times longer, and half or double the heat capacity: still no oscillation, in the
     * design case (whose drop cannot be held) and in the lab (whose drop can) */
    static const double v[3][2] = { { 3.0, 1.0 }, { 2.0, 0.5 }, { 1.0, 2.0 } };
    static const char *const cases[2] = { "prop wash", "lab" };
    for (int n = 0; n < 2; n++) {
        for (int i = 0; i < 3; i++) {
            result_t r = run_case(case_named(cases[n]), v[i][0], v[i][1], 1);
            CHECK(r.settled_err < 0.05);
            CHECK(r.final_err < 0.05);
            CHECK(r.crossings <= 2);
            CHECK(r.overshoot < 1.5);
        }
    }
}

static void t_limits(void)
{
    /* a 3 W total limit is respected from cold, and the rate limit holds the steps */
    setup(case_named("prop wash"), 1.0, 1.0);
    CHECK_EQ(pod_reg16(REG_HEATER_MAX_MW), HEATER_MAX_MW_DEFAULT);
    pod_wreg16(REG_HEATER_MAX_MW, 3000);
    double prev[TM_NG] = { 0 }, worst = 0;
    for (int s = 0; s < 4 * 600; s++) {         /* 10 min in 250 ms steps */
        sim_run_ms(250);
        double tot = 0;
        for (int k = 0; k < TM_NG; k++) {
            double p = sim_heater_mw(k);
            tot += p;
            if (fabs(p - prev[k]) > worst)
                worst = fabs(p - prev[k]);
            prev[k] = p;
        }
        CHECK(tot <= 3000.0 * 1.01);
    }
    CHECK(worst <= 200.0 * 0.25 * 1.1 + 2.0);    /* 200 mW/s, one 250 ms step, PWM rounding */
    /* the limit itself: up to HEATER_MAX_MW_LIMIT (rev B: 7500 mW), no more */
    uint16_t bad0 = pod_reg16(REG_BAD_WRITES);
    pod_wreg16(REG_HEATER_MAX_MW, HEATER_MAX_MW_LIMIT + 1);
    sim_run_ms(2);
    CHECK_EQ(pod_reg16(REG_HEATER_MAX_MW), 3000);
    CHECK_EQ(pod_reg16(REG_BAD_WRITES), bad0 + 1);
    pod_wreg16(REG_HEATER_MAX_MW, 6500);
    sim_run_ms(2);
    CHECK_EQ(pod_reg16(REG_HEATER_MAX_MW), 6500);
    /* the gain register scales the loops: 0 % is refused, 50 % accepted */
    bad0 = pod_reg16(REG_BAD_WRITES);
    pod_wreg16(REG_HEATER_GAIN_PCT, 0);
    sim_run_ms(2);
    CHECK_EQ(pod_reg16(REG_BAD_WRITES), bad0 + 1);
    pod_wreg16(REG_HEATER_GAIN_PCT, 50);
    sim_run_ms(2);
    CHECK_EQ(pod_reg16(REG_HEATER_GAIN_PCT), 50);
}

/* F401's warm-up cap (config.h "F401"): the datasheet's points, the cap at 25 / 45 / 55 / 70 C, the fallbacks, and the
 * app applying it from U515 with the measured other draw */
static void t_fuse_cap(void)
{
    static const int16_t tc[] = FUSE_HOLD_T_C;
    static const uint16_t hold[] = FUSE_HOLD_MA;
    for (unsigned k = 0; k < sizeof tc / sizeof tc[0]; k++)          /* each point, no other draw, 5.000 V */
        CHECK_NEAR(heater_fuse_cap_mw((int16_t)(tc[k] * 100), 1, 0, 5000), 5.0 * 0.9 * hold[k], 1.0);
    CHECK_NEAR(heater_fuse_cap_mw(2500, 1, -1, 5000), 7300.0, 1.0);    /* 0.34 A of other draw (not measured) */
    CHECK_NEAR(heater_fuse_cap_mw(4500, 1, -1, 5000), 5770.0, 1.0);
    CHECK_NEAR(heater_fuse_cap_mw(5500, 1, -1, 5000), 5050.0, 1.0);
    CHECK_NEAR(heater_fuse_cap_mw(7000, 1, -1, 5000), 3565.0, 1.0);
    CHECK_NEAR(heater_fuse_cap_mw(8500, 1, -1, 5000), 3565.0, 1.0);    /* held at the 70 C point */
    CHECK_NEAR(heater_fuse_cap_mw(-5000, 1, -1, 5000), 11260.0, 1.0);  /* below -40 C: the -40 C point */
    CHECK_NEAR(heater_fuse_cap_mw(2500, 0, -1, 5000), 4690.0, 1.0);    /* U515 unreadable: the 60 C point */
    CHECK_NEAR(heater_fuse_cap_mw(4500, 1, 500, 5000), 4970.0, 1.0);   /* a measured 0.5 A of other draw */
    CHECK_NEAR(heater_fuse_cap_mw(4500, 1, -1, 4750), 5481.5, 1.0);    /* the rail at 4.75 V: the same current */
    CHECK_EQ(heater_fuse_cap_mw(8500, 1, 2000, 5000), 0);              /* nothing left: no heat */
    /* the app: from cold in prop wash with U515 at 55 C, the heaters together climb to the 55 C cap, and no further */
    setup(case_named("prop wash"), 1.0, 1.0);
    senv.tmpx_c[FUSE_TMPX_K] = 55.0;
    double peak = 0, cap = heater_fuse_cap_mw(5500, 1, 320, 5000);    /* the sim's other 5 V draw: 320 mA */
    for (int s = 0; s < 4 * 120; s++) {         /* 2 min in 250 ms steps: past the rate limit's ramp */
        sim_run_ms(250);
        double tot = 0;
        for (int k = 0; k < TM_NG; k++)
            tot += sim_heater_mw(k);
        if (tot > peak)
            peak = tot;
    }
    CHECK(peak <= cap * 1.01 + 10.0);
    CHECK(peak >= cap * 0.97);
    /* U515 silent (it NAKs until the sensors' cycle marks it failed): the 60 C point, lower still */
    senv.nak[SIM_S_TMPX0 + FUSE_TMPX_K] = 1;
    double tot = 0, fallback = heater_fuse_cap_mw(0, 0, 320, 5000);
    sim_run_ms(30000);
    for (int k = 0; k < TM_NG; k++)
        tot += sim_heater_mw(k);
    CHECK(tot <= fallback * 1.01 + 10.0);
    senv.nak[SIM_S_TMPX0 + FUSE_TMPX_K] = 0;
}

TESTS(heater_tests) = { T(t_closed_loop), T(t_robustness), T(t_limits), T(t_fuse_cap), { 0, 0 } };
