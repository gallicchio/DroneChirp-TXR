#!/usr/bin/env python3
"""heater_design.py - the four heater loops' PI gains, derived from the pod's thermal model for the chosen heater
layout (build/thermal_layout_4g.json, sim/THERMAL_LAYOUT.md "4 groups (recommended)").

Derivation (printed by the script, numbers from the model):
  1. Steady state.  sim/thermal_layout.py's plate (sim/thermal.py's assemble(): the outline, slots, bridges and zone
     from gen/outline.py, the parts from build/placement.json) with the layout's heaters and sensors patched in, as
     its --show does: for each case, every loop sensor's response to one watt in each group's five resistors (GR) and
     in its BCP56 (GQ), K/W, and the no-heater temperatures T0.  A group's power P divides by current: the resistors
     take KR P^2 (KR = 10 ohm / (5 V)^2), the transistor the rest, so a sensor reads T0 + GR (KR P^2) + GQ (P - KR P^2).
     The loops' steady state (thermal_layout.clamped_powers: each loop at the set point, or held at 0 or 2 W)
     reproduces the layout file's powers_w as a check.  The incremental gain matrix at the operating point,
     G = GR 2 KR P + GQ (1 - 2 KR P), gives loop k's gain G_kk.
  2. Dynamics.  PLAN.md section 7: about 11 J/K of board and parts for the first board's zone; this zone has 2.4
     times its area (sim/THERMAL_LAYOUT.md "What limits it"), so 26.4 J/K (4.0 kJ/(m^2 K): 1.6 mm of FR4, its copper
     and the parts), split equally over the four sensor regions, C_k = 6.6 J/K.  The lumped model relaxes each node
     towards the plate's steady state for the lagged heater power: C dT/dt = L (T_ss(q) - T), L = Meq^-1, Meq =
     GR 5/6 + GQ/6 (the group's heat spread as equal sixths).  Heat reaches a sensor from its nearest heater element
     after a diffusion lag d^2/alpha (alpha = thermal.sheet() / the areal heat capacity).  Add the TMP117's sampling
     (250 ms cycle, 8 x 15.5 ms average), its package lag (~1 s, estimate) and the set-point filter: dead time theta.
  3. Tuning.  Skogestad's SIMC rule for a first-order plus dead-time plant, per loop, at the design case's
     operating point ("flight, prop wash, cover", where the groups run hardest):
         Kp = tau_k / (G_kk (tau_c + theta)),  Ti = min(tau_k, 4 (tau_c + theta)),  Ki = Kp / Ti
     with tau_k = C_k Meq_kk and a closed-loop time constant tau_c = 10 s.  Anti-windup is conditional integration
     (the integrator holds while the output is limited in the direction the error pushes), clamped to 0..2 W.  The
     script closes all four loops on the coupled nonlinear model (2 W per group, 6.5 W total, the rate limit, the
     TMP117's quantisation) from cold and through a 10 C ambient drop; test/test_heater.c repeats that against the
     firmware's own controller code.  The layout uses its whole 6.5 W in prop wash at 0 C air, so a further 10 C
     drop there cannot be held: the model says so (no loop regulates) and the test expects it.
     The heater current's set-point filter (16.9 k / 1 uF / 16.9 k / 1 uF || 4.7 k, poles 15.6 and 46.5 Hz) adds
     14 ms to the dead time.

The cases are the layout search's: "lab, still air, cover" (the calibration: the cover is part of the design,
PLAN.md section 7), "flight, prop wash, cover" and "flight, hot day, cover".  "lab, still air, no cover" is left
out: in it this layout's loop 3 sits at 0 W and loop 1 near 2 W.

    python3 tools/heater_design.py           # writes src/gen/heater_params.h and test/gen/thermal_model.h
    python3 tools/heater_design.py --check   # fails if they are stale
    DRONECHIRP_REV=rc3 python3 tools/heater_design.py    # RC3 -> src/gen/heater_params_rc3.h and
                                             # test/gen/thermal_model_rc3.h, which the POD_RC3 build includes
    DRONECHIRP_REV=rc3 python3 tools/heater_design.py --make-layout   # first: solve RC3's placed layout (below)

RC3 (re-derived 2026-12-18 for the board being built; docs/review/DECISIONS.md 2026-12-18, "The heater gains are
re-derived for 10f14_q2"): the layout is RC3's as placed, placement 10f14_q2 (tools/rc3/placement_rc3_10f14_q2.json,
release candidate R1's) on the 161.5 mm outline (gen/outline.py under DRONECHIRP_REV=rc3), with R1's measured bridges
(build/thermal_bridges_rc3_r1.json, a tracked copy of R1's gate output build/rc3/finish/f_a24s_n2s517r1/gates/therm/
bridges.json), the cover's h 3.84, the 9.98 W total and 2.5 W a group: build/thermal_layout_rc3_q2.json, written by
--make-layout, which runs sim/thermal_layout.py --show placed --json with this script's power split.  10f14_q2 moves
Q501 14.6 mm (out of lane 1's GNSS window), so loop 1 has less headroom: in "flight, prop wash, cover" it needs 2.22 W
of its 2.5 W and cannot hold a further 10 C drop, as loop 2 already could not (a known limit).  Before: placement 9e
with the planned board pb12's bridges (build/thermal_layout_rc3_9e.json, 2026-12-09, kept as the record), and before
that layout A on RC2.1's 155.5 mm outline (build/thermal_layout_rc3_cover.json).
The power split is per group: KR_k = R_string,k / V_k^2 (the BUK98150-55A and its 0.5 ohm sense take the rest), five
1.5 ohm on 5 V for groups 2-4 (7.5 ohm / 25 V^2 = 0.300 /W) and five 0.56 ohm on 3.3 V for group 1 (2.8 ohm /
10.89 V^2 = 0.257 /W); RC2.1 keeps KR = 10 ohm / (5 V)^2.
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FW = os.path.dirname(HERE)
ROOT = os.path.dirname(FW)
LAYOUT = os.path.join(ROOT, "build", "thermal_layout_revb.json")   # rev B: f953 (sim/THERMAL_LAYOUT.md "Rev B")
# thermal agent 2 (2026-11-26): f953 as placed, saved on the cover's model with the recommended roof foam and the lab fan
# (sim/thermal_layout.py --show placed --zone-h H,H --p-total 7.5 --json, which records its model and frozen placement;
# docs/THERMAL.md 10); the gains come from it when it exists.  Thermal agent 3: the 9 mm roof foam as drawn (mech/, its
# cut-outs and the capped ports), flight h 3.84, and the 7.5 W total
LAYOUT_COVER = os.path.join(ROOT, "build", "thermal_layout_revb_cover.json")
if os.path.exists(LAYOUT_COVER):
    LAYOUT = LAYOUT_COVER
sys.path.insert(0, os.path.join(ROOT, "gen"))
import rev as _REV  # noqa: E402  (gen/rev.py, the one switch; docs/HANDOFF.md 3.8)
REV = (os.environ.get("DRONECHIRP_REV") or _REV.REV).lower()  # sim/thermal.py follows the same switch for the strings
if REV not in ("rc21", "rc3"):
    raise SystemExit("DRONECHIRP_REV=%s: expected rc21 or rc3" % REV)
if REV == "rc3":
    # (2026-12-18) RC3 as placed for release candidate R1 (placement 10f14_q2, 161.5 mm, R1's measured bridges),
    # written by --make-layout; from 2026-12-09 placement 9e with pb12's bridges (build/thermal_layout_rc3_9e.json)
    LAYOUT = os.path.join(ROOT, "build", "thermal_layout_rc3_q2.json")
    RC3_PLACEMENT = "tools/rc3/placement_rc3_10f14_q2.json"
    RC3_BRIDGES = "build/thermal_bridges_rc3_r1.json"
    if "--make-layout" in sys.argv:
        os.environ.setdefault("THERMAL_PLACEMENT", os.path.join(ROOT, RC3_PLACEMENT))
        os.environ.setdefault("THERMAL_BRIDGES", os.path.join(ROOT, RC3_BRIDGES))


def frozen_placement(root, layout):
    """The frozen placement the layout file was searched on ("placement": {"frozen": path in the tree}), so the
    derivation solves the board the layout was made for; THERMAL_PLACEMENT, if set, comes first."""
    try:
        p = json.load(open(layout)).get("placement", {}).get("frozen")
    except (OSError, ValueError):
        return
    if p and not os.environ.get("THERMAL_PLACEMENT") and os.path.exists(os.path.join(root, p)):
        os.environ["THERMAL_PLACEMENT"] = os.path.join(root, p)
    # the measured bridges the layout was solved with (RC3's file names RC2.1's: Thermal agent T2), the same way
    b = json.load(open(layout)).get("bridges")
    if b and not os.environ.get("THERMAL_BRIDGES"):
        # (2026-12-18) a layout that names its bridges is solved with them: without the file the model falls back to
        # the drawn bridges and the check fails on a mismatch of powers, which hides the cause (RC2.1's layouts name none)
        if not os.path.exists(os.path.join(root, b)):
            raise SystemExit("heater_design: %s names the bridges %s, which do not exist" % (os.path.basename(layout), b))
        os.environ["THERMAL_BRIDGES"] = os.path.join(root, b)


frozen_placement(ROOT, LAYOUT)                 # before thermal.py reads the placement
sys.path.insert(0, os.path.join(ROOT, "sim"))
import thermal  # noqa: E402
import thermal_layout as TL  # noqa: E402
import outline  # noqa: E402  (thermal.py puts gen/ on the path)
if REV == "rc3":
    # each group's resistors take KR_k P^2 (P = V_k I, the firmware's mW): group 1 five 0.56 ohm on 3.3 V, groups 2-4
    # five 1.5 ohm on 5 V (sim/thermal_layout.py's own KR is one 5 V figure for every group; set here, in this process
    # only, so the gate's sim/thermal_timing.py is untouched)
    TL.KR = np.array([5 * 0.56 / 3.3 ** 2, 7.5 / 5.0 ** 2, 7.5 / 5.0 ** 2, 7.5 / 5.0 ** 2])

SUFFIX = "_rc3" if REV == "rc3" else ""
OUT_PARAMS = os.path.join(FW, "src", "gen", "heater_params%s.h" % SUFFIX)
OUT_MODEL = os.path.join(FW, "test", "gen", "thermal_model%s.h" % SUFFIX)
CASES = ["lab, fan, cover", "flight, prop wash, cover", "flight, hot day, cover"]   # load_layout(): the file's
DESIGN_CASE = "flight, prop wash, cover"
NG = 4
T_SET = 65.0
C_TOTAL = 11.0 * 2.4 * 9144 / 6544   # J/K: PLAN.md section 7's 11 J/K, scaled by the zone's area; rev B's zone is
                                     # 9144 against rev A's 6544 mm2 (sim/THERMAL_LAYOUT.md "Rev B"): 36.9 J/K
TAU_C = 10.0                   # s, closed-loop time constant
if REV == "rc3":
    # RC3 has 9.98 W against RC2.1's 7.5 W, so its warm-up overshoots more where the plant is slower than modelled:
    # at tau_c 10 s the lab case with the dead time x3 or the heat capacity x0.5 overshot 1.4-2.3 C (test_heater.c
    # t_robustness's bound is 1.5 C); 15 s gave 1.22 C, 20 s 0.95-1.07 C, with the 10 C drop's peak 1.50 -> 1.76 C
    # (FG2, 2026-12-01, the heater group alone)
    TAU_C = 20.0
if os.environ.get("HEATER_TAU_C"):              # a trial value (the outputs are then not the committed design)
    TAU_C = float(os.environ["HEATER_TAU_C"])
SENSOR_LAG = 1.0               # s, TMP117 package to the board (estimate)
T_SAMPLE = 0.25                # s, TMP117 CONV = 010, AVG = 01 (Table 7-7)
T_AVG = 8 * 0.0155             # s, eight 15.5 ms conversions
P_GROUP_MAX = 2.0              # W: 0.403 A at 5 V, capped at 2 W (HEATER_GROUP_MAX_MW)
P_TOTAL_MAX = 7.5              # W: HEATER_MAX_MW default (f953 under the 9 mm roof foam as drawn: 6.89 W in prop wash,
                               # 7.34 W at flight h +10 %; docs/THERMAL.md 10.2)
KR = TL.KR                     # the resistors' share: KR P^2
# the heater current set point (schematic): PWM 0-3.3 V -> R1 16.9 k -> C1 1 uF -> R2 16.9 k -> C2 1 uF || R3 4.7 k
# -> 0-0.403 V across the 1 ohm sense = 0-0.403 A
PWM_R1, PWM_C1, PWM_R2, PWM_C2, PWM_R3 = 16.9e3, 1e-6, 16.9e3, 1e-6, 4.7e3
if REV == "rc3":
    # RC3 (rc3_4): 3.09 k on the 5 V groups (0.2764 V across 0.5 ohm: 553 mA at 3.3 V) and 4.87 k on group 1 (831 mA);
    # the model takes one filter, the 5 V groups' (group 1's poles are within 2 % of it)
    P_GROUP_MAX, P_TOTAL_MAX, PWM_R3 = 2.5, 9.98, 3.09e3
RATE_W_PER_S = 0.2             # W/s per group


def load_layout():
    d = json.load(open(LAYOUT))
    # the model the layout was searched and saved on (sim/thermal_layout.py's "model": each case's inputs; files
    # without one predate the per-case h of 2026-11-26 and were made on thermal.SINGLE_H, one h of 4 over the zone),
    # and its cases (the lab's: "lab, fan, cover" since then): responses() solves on them
    global CASES
    m = d.get("model")
    TL.BASE = dict(thermal.SINGLE_H) if m is None else {c: dict(v) for c, v in m["cases"].items()}
    CASES = list(d["layouts"][0]["powers_w"])
    lay = d["layouts"][0]
    el, nodes = TL.layout_from_dict(lay)
    return d, lay, el, nodes


def responses(el, nodes, name):
    """T0 (sensors, no heater), GR and GQ (sensors x groups, K/W) for one case, as thermal_layout.direct builds them."""
    p = TL.Plate(name, **TL.overrides({}, name))     # the case's own inputs, under the layout file's model
    W = TL.obs_matrix(nodes)
    fR, fQ = [], []
    for g in range(NG):
        qR = np.zeros(TL.NXM * TL.NYM)
        qQ = np.zeros(TL.NXM * TL.NYM)
        for kind, rot, I, J, gg in el.el:
            if gg != g:
                continue
            v = TL.patch_vector(TL.KMAP[(kind, rot)], I, J)
            if kind == "R":
                qR += v / TL.N_R
            else:
                qQ += v
        fR.append(p.solve(qR))
        fQ.append(p.solve(qQ))
    T0 = (W @ p.T0)[getattr(TL, "NO", TL.NC):]   # the sensors follow the observed parts
    GR = np.array([(W @ f)[getattr(TL, "NO", TL.NC):] for f in fR]).T
    GQ = np.array([(W @ f)[getattr(TL, "NO", TL.NC):] for f in fQ]).T
    return T0, GR, GQ


def steady(T0, GR, GQ):
    """The loops' steady state: powers, and which loops hold their sensor at the set point.  A loop held at 0 or
    2 W does not; if the groups together need more than the total limit the firmware scales them all down, and
    none does."""
    P, held = TL.clamped_powers(GR, GQ, T_SET - T0, "current")
    reg = [int(k not in held) for k in range(NG)]
    if P.sum() > P_TOTAL_MAX + 0.01:
        reg = [0] * NG
    return P, reg


def incremental(GR, GQ, P):
    return GR * (2 * KR * P)[None, :] + GQ * (1 - 2 * KR * P)[None, :]


def zone_area_m2():
    x0, x1, y0, y1 = outline.ZONE
    return (x1 - x0) * (y1 - y0) * 1e-6


def diffusion_lags(lay):
    """Each loop's sensor to its group's nearest heater element (board frame, mm), and d^2 / alpha."""
    alpha = thermal.sheet() / (C_TOTAL / zone_area_m2())
    dist = []
    for k, s in enumerate(lay["sensors"]):
        dist.append(min(math.hypot(h["x"] - s["x"], h["y"] - s["y"]) for h in lay["heaters"] if h["group"] == k + 1))
    return [(d * 1e-3) ** 2 / alpha for d in dist], dist, alpha


def pwm_filter():
    """The set-point filter's DC gain and poles: C1 dv1/dt = (vin - v1)/R1 - (v1 - v2)/R2,
    C2 dv2/dt = (v1 - v2)/R2 - v2/R3."""
    a = np.array([[-1 / (PWM_R1 * PWM_C1) - 1 / (PWM_R2 * PWM_C1), 1 / (PWM_R2 * PWM_C1)],
                  [1 / (PWM_R2 * PWM_C2), -1 / (PWM_R2 * PWM_C2) - 1 / (PWM_R3 * PWM_C2)]])
    poles = np.sort(-np.linalg.eigvals(a).real)          # rad/s
    gain = PWM_R3 / (PWM_R1 + PWM_R2 + PWM_R3)
    return gain, poles


def simulate(T0, GR, GQ, C, lags, kp, ki, t_end, step_at=None, dt=0.05):
    """The coupled nonlinear 4-node model with heater-side lags, the firmware's PI with clamping anti-windup, group
    and total limits, rate limit, 0.25 s sampling and 7.8125 mC quantisation.  Returns (t, T sensors, P groups)."""
    L = np.linalg.inv(GR * 5 / 6 + GQ / 6)
    T = T0.copy()
    q = np.zeros(NG)
    P = np.zeros(NG)
    integ = np.zeros(NG)
    t_next = 0.0
    out_t, out_T, out_P = [], [], []
    Tamb = T0.copy()
    for i in range(int(t_end / dt)):
        t = i * dt
        if step_at is not None and t >= step_at:
            Tamb = T0 - 10.0
        if t >= t_next - 1e-9:
            t_next += T_SAMPLE
            meas = np.round(T / 0.0078125) * 0.0078125
            e = T_SET - meas
            u = kp * e + integ
            want = np.clip(u, 0, P_GROUP_MAX)
            tot = want.sum()
            if tot > P_TOTAL_MAX:
                want *= P_TOTAL_MAX / tot
            newP = np.clip(want, P - RATE_W_PER_S * T_SAMPLE, P + RATE_W_PER_S * T_SAMPLE)
            for k in range(NG):
                sat_hi = newP[k] < u[k] - 1e-9
                sat_lo = newP[k] > u[k] + 1e-9
                if not ((sat_hi and e[k] > 0) or (sat_lo and e[k] < 0)):
                    integ[k] = min(max(integ[k] + ki[k] * e[k] * T_SAMPLE, 0.0), P_GROUP_MAX)
            P = newP
        q += (P - q) * dt / np.array(lags)
        target = Tamb + GR @ (KR * q * q) + GQ @ (q - KR * q * q)
        T += dt * (L @ (target - T)) / C
        if i % int(1.0 / dt) == 0:
            out_t.append(t)
            out_T.append(T.copy())
            out_P.append(P.copy())
    return np.array(out_t), np.array(out_T), np.array(out_P)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--make-layout", action="store_true",
                    help="RC3: solve the placed layout (placement 10f14_q2, 161.5 mm, R1's bridges) into %s" % os.path.relpath(LAYOUT, ROOT))
    a = ap.parse_args()
    if a.make_layout:
        make_layout()
        return
    d, lay, el, nodes = load_layout()
    assert d["groups"] == NG and d["split"] == "current", "expected the four-group, current-split layout"
    assert abs(d["tset"] - T_SET) < 1e-9 and abs(d["p_total"] - P_TOTAL_MAX) < 1e-9
    res = {}
    print("1. steady state (%s, layout '%s', model %s): sensor rows, group columns" % (
        os.path.relpath(LAYOUT, ROOT), lay["label"], d.get("model", {}).get("name", "single-h")))
    for name in CASES:
        T0, GR, GQ = responses(el, nodes, name)
        P, reg = steady(T0, GR, GQ)
        Pd, regd = steady(T0 - 10.0, GR, GQ)
        res[name] = dict(T0=T0, GR=GR, GQ=GQ, P=P, reg=reg, P_drop=Pd, reg_drop=regd)
        want = lay["powers_w"][name]
        print("  %-26s T0 %s C; P for 65 C %s W (layout file %s); 10 C colder: %s W, regulating %s" % (
            name, np.round(T0, 2), np.round(P, 3), want, np.round(Pd, 2), regd))
        assert np.allclose(P, want, atol=0.02), "the model does not reproduce %s's powers" % os.path.basename(LAYOUT)
    M = res[DESIGN_CASE]
    G = incremental(M["GR"], M["GQ"], M["P"])
    Meq = M["GR"] * 5 / 6 + M["GQ"] / 6
    print("   %s: loop gains G_kk %s K/W (GR %s, GQ %s)" % (DESIGN_CASE, np.round(np.diag(G), 2),
                                                          np.round(np.diag(M["GR"]), 2), np.round(np.diag(M["GQ"]), 2)))
    C = np.full(NG, C_TOTAL / NG)
    L = np.linalg.inv(Meq)
    ev = np.linalg.eigvals(np.diag(1 / C) @ L)
    assert (ev.real > 0).all(), "the lumped model is unstable"
    lags, dist, alpha = diffusion_lags(lay)
    fgain, fpoles = pwm_filter()
    t_filter = float(np.sum(1 / fpoles))                 # the filter's lags add to the dead time (sum of time constants)
    ripple = fgain * 4 / math.pi * 1.65 * np.prod(fpoles / (2 * math.pi * 16e6 / 4096))   # fundamental at 3.9 kHz
    print("   PWM set-point filter: gain %.4f (3.3 V -> %.1f mV = %.1f mA), poles %.1f and %.1f Hz (time constants %.1f "
          "and %.1f ms: %.3f s of the dead time); ripple at 3.9 kHz %.1f uA" % (
              fgain, 3300 * fgain, 3300 * fgain / (0.5 if REV == "rc3" else 1.0), fpoles[0] / 2 / math.pi,
              fpoles[1] / 2 / math.pi,
              1e3 / fpoles[0], 1e3 / fpoles[1], t_filter, ripple * 1e6))
    fs_ma, sense = (553, 0.5) if REV == "rc3" else (403, 1.0)     # config.h HEATER_FS_MA_AT_3V3_K, _SENSE_MOHM_K
    assert abs(3300 * fgain / sense - fs_ma) < 1, "the filter's DC gain must give the schematic's %d mA full scale" % fs_ma
    theta = [lg + SENSOR_LAG + T_SAMPLE / 2 + T_AVG / 2 + t_filter for lg in lags]
    print("2. dynamics: C_k = %.2f J/K (%.0f J/(m^2 K) over %.0f mm^2); time constants %s s; diffusivity %.2e m^2/s; "
          "nearest heater %s mm; diffusion lags %s s; dead time theta %s s" % (
              C[0], C_TOTAL / zone_area_m2(), zone_area_m2() * 1e6, np.round(np.sort(1 / ev.real)[::-1], 1), alpha,
              np.round(dist, 1), np.round(lags, 1), np.round(theta, 1)))
    kp, ki, ti, tau = [], [], [], []
    for k in range(NG):
        tk = C[k] * Meq[k, k]
        kpk = tk / (G[k, k] * (TAU_C + theta[k]))
        tik = min(tk, 4 * (TAU_C + theta[k]))
        tau.append(tk)
        kp.append(kpk)
        ti.append(tik)
        ki.append(kpk / tik)
    print("3. SIMC, tau_c %.0f s: tau_k %s s, Kp %s mW/C, Ti %s s, Ki %s mW/(C s)" % (
        TAU_C, np.round(tau, 1), np.round(np.array(kp) * 1e3, 1), np.round(ti, 1), np.round(np.array(ki) * 1e3, 3)))
    kp_a, ki_a = np.array(kp), np.array(ki)
    for name in CASES:
        r = res[name]
        t, Ts, Ps = simulate(r["T0"], r["GR"], r["GQ"], C, lags, kp_a, ki_a, 4 * 3600, step_at=2 * 3600)
        settled = Ts[(t > 6000) & (t < 7200)]
        regd = np.array(r["reg_drop"], bool)
        after = Ts[t > 3 * 3600][:, regd] if regd.any() else np.zeros((1, 1)) + T_SET
        print("   %-26s overshoot %+.2f C, last 20 min before the step within %.4f C, after the 10 C drop: %s, "
              "peak power %.2f W" % (name, (Ts.max() - T_SET), np.abs(settled - T_SET).max(),
                                      ("final within %.4f C" % np.abs(after - T_SET).max()) if regd.any()
                                      else "no loop can hold (the %.1f W budget is spent)" % P_TOTAL_MAX,
                                      Ps.sum(1).max()))
    params = render_params(kp, ki, ti, tau, theta, lags, G, C)
    model = render_model(res, C, lags)
    if a.check:
        stale = [p for p, txt in ((OUT_PARAMS, params), (OUT_MODEL, model)) if not os.path.exists(p) or open(p).read() != txt]
        if stale:
            raise SystemExit("stale: %s (run make gen)" % ", ".join(stale))
        print("heater_design: outputs up to date")
        return
    os.makedirs(os.path.dirname(OUT_PARAMS), exist_ok=True)
    os.makedirs(os.path.dirname(OUT_MODEL), exist_ok=True)
    open(OUT_PARAMS, "w").write(params)
    open(OUT_MODEL, "w").write(model)
    print("wrote %s, %s" % (os.path.relpath(OUT_PARAMS, FW), os.path.relpath(OUT_MODEL, FW)))


def make_layout():
    """RC3's layout as placed, in sim/thermal_layout.py's file format, solved with this process's per-group KR."""
    if REV != "rc3":
        raise SystemExit("--make-layout is RC3's (DRONECHIRP_REV=rc3)")
    argv = sys.argv
    sys.argv = ["thermal_layout.py", "--show", "placed", "--tset", "%g" % T_SET, "--zone-h", "3.84,3.84",
                "--p-max", "%g" % P_GROUP_MAX, "--p-total", "%g" % P_TOTAL_MAX, "--no-robust", "--json", LAYOUT]
    try:
        TL.main()
    finally:
        sys.argv = argv
    d = json.load(open(LAYOUT))
    d["placement"] = dict(frozen=RC3_PLACEMENT)
    d["bridges"] = RC3_BRIDGES
    d["env"] = dict(DRONECHIRP_REV="rc3", THERMAL_PLACEMENT=RC3_PLACEMENT, THERMAL_BRIDGES=RC3_BRIDGES)
    d["kr_per_w"] = [round(float(k), 5) for k in TL.KR]
    d["source"] = ("firmware/tools/heater_design.py --make-layout (2026-12-18): RC3 as placed for release candidate R1, "
                   "placement 10f14_q2 on the 161.5 mm outline, R1's measured bridges")
    json.dump(d, open(LAYOUT, "w"), indent=1)
    print("wrote %s (placement %s, bridges %s)" % (os.path.relpath(LAYOUT, ROOT), RC3_PLACEMENT, RC3_BRIDGES))


def fmt4(fmt, v):
    return ", ".join(fmt % x for x in v)


def render_params(kp, ki, ti, tau, theta, lags, G, C):
    L = ["/* heater_params.h - GENERATED by tools/heater_design.py from sim/thermal_layout.py's model of the layout in",
         " * %s (see the script's docstring).  Do not edit: change the script and run `make gen`." % (
             os.path.relpath(LAYOUT, ROOT) if REV == "rc3" else "build/thermal_layout_4g.json"),
         " *",
         " * Design case \"%s\": loop gains G_kk %s K/W; C_k %.2f J/K;" % (DESIGN_CASE, fmt4("%.2f", np.diag(G)), C[0]),
         " * tau_k = C_k Meq_kk %s s;" % fmt4("%.1f", tau),
         " * diffusion lags %s s; dead time %s s;" % (fmt4("%.1f", lags), fmt4("%.1f", theta)),
         " * SIMC with tau_c = %.0f s: Kp = tau_k / (G_kk (tau_c + theta)), Ti = min(tau_k, 4 (tau_c + theta))." % TAU_C,
         " */",
         "#ifndef HEATER_PARAMS_H", "#define HEATER_PARAMS_H", "",
         "#define HEATER_KP_MW_PER_C   { %s }" % fmt4("%.1ff", [k * 1e3 for k in kp]),
         "#define HEATER_KI_MW_PER_CS  { %s }" % fmt4("%.4ff", [k * 1e3 for k in ki]),
         "#define HEATER_TI_S          { %s }" % fmt4("%.1ff", ti),
         "#define HEATER_RATE_MW_PER_S %.1ff" % (RATE_W_PER_S * 1e3),
         "#define HEATER_SAMPLE_S      %.3ff" % T_SAMPLE,
         "", "#endif", ""]
    return "\n".join(L)


def render_model(res, C, lags):
    L = ["/* thermal_model.h - GENERATED by tools/heater_design.py: the lumped 4-node model of the regulated zone for",
         " * test/test_heater.c, from sim/thermal_layout.py's model of %s.  Each node relaxes" % (
             os.path.relpath(LAYOUT, ROOT) if REV == "rc3" else "build/thermal_layout_4g.json"),
         " * towards the plate's steady state for the lagged group powers q: C dT/dt = L (T_ss(q) - T), L = Meq^-1,",
         " * Meq = GR 5/6 + GQ/6, T_ss(q) = T0 + GR (KR q^2) + GQ (q - KR q^2) (the resistors take KR q^2, the BCP56",
         " * the rest).  Per case: T0, GR, GQ (sensor rows, group columns, K/W), the steady-state powers and which",
         " * loops regulate, at the case's air and 10 C colder. */",
         "#ifndef THERMAL_MODEL_H", "#define THERMAL_MODEL_H", "",
         "#define TM_NG %d" % NG,
         "#define TM_NCASES %d" % len(CASES),
         ("#define TM_KR_PER_W %.4f" % KR) if np.ndim(KR) == 0 else
         ("#define TM_KR_PER_W_K { %s }  /* each group's resistors' share: R_string / V^2 */" % fmt4("%.4f", KR)),
         "#define TM_P_TOTAL_MAX_MW %.0f" % (P_TOTAL_MAX * 1e3),
         "static const double tm_C[TM_NG] = { %s };" % fmt4("%.4f", C),
         "static const double tm_lag_s[TM_NG] = { %s };" % fmt4("%.3f", lags),
         "/* the heater set-point filter (schematic): R1, C1, R2, C2, R3 */",
         "static const double tm_pwm_filter[5] = { %g, %g, %g, %g, %g };" % (PWM_R1, PWM_C1, PWM_R2, PWM_C2, PWM_R3),
         "static const struct {",
         "    const char *name;",
         "    double T0[TM_NG], GR[TM_NG][TM_NG], GQ[TM_NG][TM_NG];",
         "    double p_w[TM_NG], p_drop_w[TM_NG];",
         "    int reg[TM_NG], reg_drop[TM_NG];",
         "} tm_cases[TM_NCASES] = {"]
    for name in CASES:
        r = res[name]
        L.append("    { \"%s\"," % name)
        L.append("      { %s }," % fmt4("%.4f", r["T0"]))
        L.append("      { " + ", ".join("{ %s }" % fmt4("%.5f", row) for row in r["GR"]) + " },")
        L.append("      { " + ", ".join("{ %s }" % fmt4("%.5f", row) for row in r["GQ"]) + " },")
        L.append("      { %s }, { %s }," % (fmt4("%.4f", r["P"]), fmt4("%.4f", r["P_drop"])))
        L.append("      { %s }, { %s } }," % (fmt4("%d", r["reg"]), fmt4("%d", r["reg_drop"])))
    L += ["};", "", "#endif", ""]
    return "\n".join(L)


if __name__ == "__main__":
    main()
