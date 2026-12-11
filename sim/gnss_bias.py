#!/usr/bin/env python3
"""gnss_bias.py - RC3 netlist revision 10's antenna bias, one lane, at DC and below the GNSS band (pod agent 24,
2026-12-11; the TPS2553 limiter ruled in by the coordinator the same day, Ruling 2).

    +3V3 --[U TPS2553DBVR: EN to IN, RILIM 210 k (110-150 mA), FAULT to a test pad; 100 nF at IN]-- OUT
         --[FB BLM18KG601SN1D]-- BIAS (10 uF + 100 nF) --[D2, pod side]--> CATH (100 nF + 100 pF)
         --[L 47 nH LQW15AN47NG8ZD]-- the antenna's RF node (ESD, the ANT jack)
    the UBLOX jack's centre --[L 47 nH]-- A1 (100 pF, bleed to ground) --[D1, receiver side]--> CATH

Diode options judged (DIODES): "BAT54C" both halves of one onsemi BAT54CLT1G (the brief's part); "PMEG4005CT" both
halves of one Nexperia dual; "split" D2 = PMEG4005AEA (pod side, low VF) and D1 = BAT54 (receiver side, low leakage).
D2's leakage only ever flows back into a powered +3V3 (the TPS2553 blocks an unpowered one: IREV 1 uA max), so D2 can
be leaky; D1's leakage lifts the open UBLOX jack through the bleed, so D1 must not be.

Sources: datasheets/gnss_bias/ (onsemi BAT54CLT1G rev. 8: Table and Figures 2-3; Nexperia PMEG4005CT 2019 and
PMEG4005AEA 2023: Table 7 and Figures 4-5; Nexperia BAT54 2022; TI TPS2553 SLVS841G: rDS(on) 85/95 mohm at 25 C,
135 max over temperature; IOS 110-150 mA at 210 k; tIOS 2 us; R_thJA 182.6 C/W DBV; 155 C shutdown; IREV 1 uA);
Murata LQW15AN47NG8ZD (DCR 0.648 ohm max, 440 mA); BLM18KG601SN1D (600 ohm at 100 MHz, sim/pi/parts.bead600_z,
DCR 0.15 ohm max taken); the SparkFun GPS-16481's bias (its V12 schematic, via agent 24): VCC_RF about 3.2 V through
33 ohm (R14) and 120 nH, no limiter: modelled as 3.2 V behind 35 ohm, short-circuit about 90 mA; the coordinator's
general bound 150 mA.  The +3V3 PDN: build/pi/pdn_pod_rc3_fin_pllt_pb23.json (sim/pi/pdn.py), U901's input port as
the tap near the GNSS lanes.

    nice -n 15 ~/.local/micromamba/envs/em/bin/python sim/gnss_bias.py          -> build/gnss_bias.json
"""
import json
import math
import os

import numpy as np
from scipy.optimize import brentq

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "build", "gnss_bias.json")
PDN = os.path.join(ROOT, "build", "pi", "pdn_pod_rc3_fin_pllt_pb23.json")

K = 8.617e-5
XTI = 2.0                               # SPICE's temperature law for Is, with a barrier EG per diode (below)
TEMPS = (-20.0, 65.0)                   # cold start; the heated zone
RAIL = (3.135, 3.3, 3.465)
I_ANT = (0.0, 0.010, 0.020, 0.030, 0.050)

# (I A, VF typ V, VF max V) at 25 C, from the data sheets' tables
VF_TABLE = {
    "BAT54": [(1e-4, 0.22, 0.24), (1e-3, 0.29, 0.32), (1e-2, 0.35, 0.40), (3e-2, 0.41, 0.50), (1e-1, 0.52, 0.80)],
    "PMEG4005": [(1e-4, 0.095, 0.130), (1e-3, 0.155, 0.210), (1e-2, 0.220, 0.270), (1e-1, 0.295, 0.350),
                 (5e-1, 0.420, 0.470)],
}
# reverse current at about 2-5 V, typ at 25 C and 85 C read off the figures (A); max/typ from the tables' 25 C rows
# EG fitted to the figures' VF at 10 mA: BAT54 (Figure 2) -40 C 0.42, 85 C 0.27 V: 0.69 gives 0.441 / 0.275 (cold
# pessimistic); PMEG4005CT (Figure 4) -40 C 0.31, 85 C 0.15 V: 0.55 gives 0.300 / 0.139 (both about 10 mV optimistic)
EG = {"BAT54": 0.69, "PMEG4005": 0.55}
IR_FIG = {"BAT54": (0.003e-6, 0.25e-6, 2.0 / 0.018), "PMEG4005": (4.5e-6, 350e-6, 20.0 / 7.0)}
DIODE_THERMAL = {"BAT54": dict(rth=500.0, tj=150.0, ifmax=0.200, ifsm=0.6,
                               pkg="SOT-23 (Nexperia BAT54: Tj 150 C; onsemi's dual BAT54CLT1G: 125 C)"),
                 "PMEG4005": dict(rth=450.0, tj=150.0, ifmax=0.500, ifsm=10.0, pkg="SOD-323 / SOT-23 (Tj 150 C)")}
DIODES = {"BAT54C": dict(d2="BAT54", d1="BAT54", shared_pkg=True, tj_pkg=125.0),
          "PMEG4005CT": dict(d2="PMEG4005", d1="PMEG4005", shared_pkg=True),
          "split": dict(d2="PMEG4005", d1="BAT54", shared_pkg=False)}

R_CHOKE = (0.50, 0.648)                 # 47 nH: typ (taken), max
R_FB = (0.05, 0.15)                     # BLM18KG601SN1D: typ (taken), max
R_DAMP = 1.0                            # ohm in series with the bead: damps the bead's 1 uH against BIAS's 10 uF


def r_on(t, worst):
    """TPS2553 DBV: 85 typ / 95 max mohm at 25 C, 135 max at 125 C (linear in between); typ +0.35 %/C."""
    return (0.095 + (0.135 - 0.095) * max(t - 25, 0) / 100) if worst else 0.085 * (1 + 0.0035 * (t - 25))


I_LIM = (0.110, 0.130, 0.150)
UBLOX = dict(v=3.2, r=35.0, i_sc=0.090)  # SparkFun GPS-16481
UBLOX_BOUND_SC = 0.150


def fit(name, col):
    """Is, n, Rs at 25 C through the table (least squares in V)."""
    I = np.array([p[0] for p in VF_TABLE[name]])
    V = np.array([p[col] for p in VF_TABLE[name]])
    vt = K * 298.15
    best = None
    for rs in np.linspace(0, 6, 1201):
        A = np.vstack([np.ones_like(I), np.log(I)]).T
        c = np.linalg.lstsq(A, V - I * rs, rcond=None)[0]
        e = float(np.sum((A @ c - (V - I * rs)) ** 2))
        if best is None or e < best[0]:
            best = (e, rs, c)
    e, rs, (a, b) = best
    return dict(Is=math.exp(-a / b), n=b / vt, Rs=rs, rms_mv=math.sqrt(e / len(I)) * 1e3)


FITS = {nm: {"typ": fit(nm, 1), "max": fit(nm, 2)} for nm in VF_TABLE}


def vf(name, i, t, grade="typ"):
    d = FITS[name][grade]
    T, T0 = t + 273.15, 298.15
    vt = K * T
    Is = d["Is"] * (T / T0) ** (XTI / d["n"]) * math.exp(EG[name] / (d["n"] * vt) * (T / T0 - 1))
    return d["n"] * vt * math.log(i / Is + 1) + i * d["Rs"]


def ir(name, t, grade="typ"):
    """Reverse current at a few volts: log-interpolated between the 25 C and 85 C figure readings; grade "max" scales
    by the table's max/typ ratio at 25 C."""
    a, b, mx = IR_FIG[name]
    v = a * (b / a) ** ((t - 25) / 60)
    return v * (mx if grade == "max" else 1)


def v_pod(v_rail, i, t, dname, worst):
    """The antenna's voltage with the pod alone: rail - I (rDS(on) + bead) - VF(D2) - I L(DCR)."""
    g = "max" if worst else "typ"
    return (v_rail - i * (r_on(t, worst) + R_FB[worst] + R_DAMP * (1.01 if worst else 1)) - (vf(dname, i, t, g) if i > 0
            else 0) - i * R_CHOKE[worst])


def v_ublox(i, t, dname, worst, src=UBLOX):
    """The antenna's voltage fed by the receiver alone (pod unpowered): its V behind R, the UBLOX choke, D1, L."""
    g = "max" if worst else "typ"
    return src["v"] - i * (src["r"] + 2 * R_CHOKE[worst]) - (vf(dname, i, t, g) if i > 0 else 0)


def share(i_ant, t, dset, v_rail=3.3, src=UBLOX):
    """Both feeding: the cathode's voltage where the two branches' currents add to the antenna's (typ parts)."""
    d2, d1 = DIODES[dset]["d2"], DIODES[dset]["d1"]

    def branch(vs, rs, dn, vc):
        f = lambda x: vs - x * rs - vf(dn, x, t) - vc
        return brentq(f, 1e-12, 50.0) if f(1e-12) > 0 else 0.0
    rp = r_on(t, False) + R_FB[0] + R_DAMP
    ru = src["r"] + R_CHOKE[0]
    kcl = lambda vc: branch(v_rail, rp, d2, vc) + branch(src["v"], ru, d1, vc) - i_ant
    vc = brentq(kcl, 0.0, max(v_rail, src["v"]))
    return dict(v_ant=vc - i_ant * R_CHOKE[0], i_pod=branch(v_rail, rp, d2, vc), i_ublox=branch(src["v"], ru, d1, vc))


def short_case(dset, t=65.0):
    """ANT shorted.  Steady: the limiter at I_LIM; the receiver at its own short-circuit current.  Transient: BIAS's
    10 uF discharging through D2 and L into the short, and the switch's current rising through the bead's 1 uH until
    the limit acts (tIOS 2 us), the rail held ideal; the sag then from the PDN's impedance at the tap."""
    d2, d1 = DIODES[dset]["d2"], DIODES[dset]["d1"]
    th2, th1 = DIODE_THERMAL[d2], DIODE_THERMAL[d1]
    out = {}
    C, L_fb, dt = 6e-6, 1.0e-6, 2e-9                  # the 10 uF 0603 X5R at 3.3 V bias: about 6 uF
    i_sw, v_b, t_s = 0.0, 3.3, 0.0
    i_pk_sw = i_pk_d = i2t_d = 0.0
    while t_s < 40e-6:
        if v_b > 0.02:
            i_d = brentq(lambda x: x * R_CHOKE[0] + vf(d2, x, t) - v_b, 1e-12, 50.0)
        else:
            i_d = 0.0
        i_sw += (3.3 - i_sw * (r_on(t, False) + R_FB[0] + R_DAMP) - v_b) / L_fb * dt
        if t_s >= 2e-6:
            i_sw = min(i_sw, I_LIM[2])
        v_b += (i_sw - i_d) / C * dt
        i_pk_sw, i_pk_d = max(i_pk_sw, i_sw), max(i_pk_d, i_d)
        i2t_d += i_d * i_d * dt
        t_s += dt
    out["transient"] = dict(switch_peak_a=round(i_pk_sw, 3), d2_peak_a=round(i_pk_d, 2),
                            d2_i2t_a2s=float("%.3g" % i2t_d), d2_ifsm_a=th2["ifsm"],
                            note="BIAS's 10 uF (6 uF at bias) into the short through D2 and L; the switch's current "
                                 "through the bead's 1 uH until tIOS = 2 us, then held at 150 mA")
    vo = lambda i: i * (R_FB[0] + R_DAMP) + vf(d2, i, t) + i * R_CHOKE[0]
    p_sw = [(3.465 - vo(il)) * il for il in I_LIM]
    out["limiter"] = dict(i_lim_a=I_LIM, p_w=[round(p, 3) for p in p_sw],
                          tj_c=[round(t + p * 182.6, 1) for p in p_sw], shutdown_c=155.0)
    for nm, i1 in (("sparkfun 90 mA", UBLOX["i_sc"]), ("bound 150 mA", UBLOX_BOUND_SC)):
        pd2 = I_LIM[2] * vf(d2, I_LIM[2], t, "max")
        pd1 = i1 * vf(d1, i1, t, "max")
        if DIODES[dset]["shared_pkg"]:
            tj = {"pkg": round(t + (pd2 + pd1) * th2["rth"], 1)}
        else:
            tj = {"d2": round(t + pd2 * th2["rth"], 1), "d1": round(t + pd1 * th1["rth"], 1)}
        out[nm] = dict(d2_ma=I_LIM[2] * 1e3, d1_ma=i1 * 1e3, pd2_mw=round(pd2 * 1e3, 1), pd1_mw=round(pd1 * 1e3, 1),
                       tj_c=tj, tj_max_c=({"pkg": DIODES[dset].get("tj_pkg", th2["tj"])} if DIODES[dset]["shared_pkg"]
                       else {"d2": th2["tj"], "d1": th1["tj"]}), if_dc_max_ma={"d2": th2["ifmax"] * 1e3,
                       "d1": th1["ifmax"] * 1e3}, ant_choke_ma=round((I_LIM[2] + i1) * 1e3), choke_rating_ma=440)
    return out


def pdn_sag(i_step_a, i_pulse_a, t_pulse_s):
    """The sag at each +3V3 port for a step at U901's input (the GNSS-side tap), from pdn.py's impedance matrix."""
    if not os.path.exists(PDN):
        return None
    r = [x for x in json.load(open(PDN)) if x["rail"] == "+3V3"][0]
    f = np.array(r["freqs"])
    Z = np.abs(np.array(r["z"], dtype=float))
    ports = r["ports"]
    j = next(k for k, p in enumerate(ports) if "U901" in p)
    out = {}
    fp = 1 / (2 * t_pulse_s)
    for k, p in enumerate(ports):
        zlo = float(np.interp(1e3, f, Z[j, k]))
        zp = float(np.interp(fp, f, Z[j, k]))
        out[p.split()[0]] = dict(steady_mv=round(i_step_a * zlo * 1e3, 1), pulse_mv=round(i_pulse_a * zp * 1e3, 1),
                                 z_lo_ohm=round(zlo, 3), z_pulse_ohm=round(zp, 3))
    out["_note"] = ("transfer |Z| from U901's port (the tap) to each port; steady: 1 kHz x the limit current; the pulse: "
                    "1/(2 x %.1f us) x its peak; the carrier as pdn.py's 10 mohm + 3 nH (the Brain-1 regulator's own "
                    "load-step response not modelled: docs/TO_FETCH.md)" % (t_pulse_s * 1e6))
    return out


def filter_response(dset, i_ant=0.03, t=65.0):
    """|V_ant / V_+3V3| from 1 kHz to 100 MHz: the switch (rDS(on)), the bead (sim/pi/parts.bead600_z), BIAS (10 uF
    at bias 6 uF, ESR 5 mohm, ESL 0.5 nH; 100 nF, ESL 0.4 nH), D2 small-signal (n VT / I + Rs, with Cj), CATH (100 nF +
    100 pF), the 47 nH choke, the antenna as V/I (no capacitance of its own: the worse case)."""
    import sys
    sys.path.insert(0, os.path.join(HERE, "pi"))
    import parts as PP
    d2 = DIODES[dset]["d2"]
    fq = np.logspace(3, 8, 501)
    w = 2 * np.pi * fq
    cap = lambda c, esr, esl: esr + 1j * w * esl + 1 / (1j * w * c)
    par = lambda *zs: 1 / sum(1 / z for z in zs)
    z_sw = r_on(t, False) + R_DAMP + 0 * w
    z_fb = PP.bead600_z(fq)
    z_b = par(cap(6e-6, 0.005, 0.5e-9), cap(100e-9, 0.02, 0.4e-9))
    fd = FITS[d2]["typ"]
    rd = fd["n"] * K * (t + 273.15) / i_ant + fd["Rs"]
    cj = 40e-12 if d2 == "PMEG4005" else 7.6e-12
    z_d = par(rd + 0 * w, 1 / (1j * w * cj))
    z_c = par(cap(100e-9, 0.02, 0.4e-9), cap(100e-12, 0.1, 0.3e-9))
    z_l = R_CHOKE[0] + 1j * w * 47e-9
    z_ant = v_pod(3.3, i_ant, t, d2, False) / i_ant + 0 * w
    z1 = z_l + z_ant
    z2 = par(z_c, z1)
    z3 = z_d + z2
    z4 = par(z_b, z3)
    h = (z4 / (z_sw + z_fb + z4)) * (z2 / z3) * (z_ant / z1)
    att = -20 * np.log10(np.abs(h))
    pick = lambda f0: round(float(np.interp(f0, fq, att)), 1)
    return dict(at_hz={"%g" % x: pick(x) for x in (1e3, 1e4, 3e4, 1e5, 5e5, 1e6, 2.2e6, 3e6, 1e7, 3e7, 1e8)},
                min_0p5_3mhz_db=round(float(att[(fq >= 5e5) & (fq <= 3e6)].min()), 1),
                min_1_100mhz_db=round(float(att[(fq >= 1e6) & (fq <= 1e8)].min()), 1),
                min_any_db=round(float(att.min()), 1), at_min_hz=float("%.3g" % fq[np.argmin(att)]),
                r_d_ohm=round(rd, 2))


def main():
    res = dict(fits={k: {g: {a: float("%.4g" % b) for a, b in v.items()} for g, v in d.items()} for k, d in FITS.items()},
               temps_c=TEMPS, rails=RAIL)
    print("fits (25 C):", {k: {g: "n %.2f Rs %.2f rms %.1f mV" % (v["n"], v["Rs"], v["rms_mv"]) for g, v in d.items()}
                           for k, d in FITS.items()})
    for nm in VF_TABLE:
        print("  %-8s VF typ at 10 mA: -40 C %.3f, 25 C %.3f, 85 C %.3f V" % (nm, vf(nm, 0.01, -40), vf(nm, 0.01, 25),
                                                                              vf(nm, 0.01, 85)))
    tab = {}
    for dset, dd in DIODES.items():
        rows = {}
        for t in TEMPS:
            for i in I_ANT:
                rows["%+.0fC %2.0fmA" % (t, i * 1e3)] = dict(
                    typ=round(v_pod(3.3, i, t, dd["d2"], False), 3), worst=round(v_pod(3.135, i, t, dd["d2"], True), 3),
                    high=round(v_pod(3.465, i, t, dd["d2"], False), 3))
        tab[dset] = rows
    res["pod_alone_v"] = tab
    print("\n1. antenna voltage, pod alone (typ at 3.3 V / worst at 3.135 V, max VF, max R):")
    for dset in DIODES:
        print("  %-10s " % dset + "  ".join("%s %.2f/%.2f" % (k, v["typ"], v["worst"]) for k, v in tab[dset].items()
                                             if k.split()[1] in ("20mA", "30mA", "50mA")))
    ub = {}
    for dset, dd in DIODES.items():
        ub[dset] = {"%+.0fC %2.0fmA" % (t, i * 1e3): dict(typ=round(v_ublox(i, t, dd["d1"], False), 3),
                                                          worst=round(v_ublox(i, t, dd["d1"], True), 3))
                    for t in TEMPS for i in I_ANT[1:]}
    ub["today_external_splitter"] = {"%2.0fmA" % (i * 1e3): round(UBLOX["v"] - i * UBLOX["r"], 3) for i in I_ANT[1:]}
    ub["generic 3.3 V 0 ohm, BAT54 D1, 65 C"] = {"%2.0fmA" % (i * 1e3): round(
        v_ublox(i, 65, "BAT54", False, dict(v=3.3, r=0.0)), 3) for i in I_ANT[1:]}
    res["ublox_alone_v"] = ub
    print("  receiver alone (SparkFun 3.2 V / 35 ohm), 30 mA typ 65 C / -20 C: " + ", ".join(
        "%s %.2f/%.2f" % (d, ub[d]["+65C 30mA"]["typ"], ub[d]["-20C 30mA"]["typ"]) for d in DIODES)
        + "; today %.2f" % ub["today_external_splitter"]["30mA"])
    sh = {}
    for dset in DIODES:
        sh[dset] = {"%2.0fmA" % (i * 1e3): {k: round(v, 4) for k, v in share(i, 65.0, dset).items()}
                    for i in (0.01, 0.03, 0.05)}
        sh[dset]["5V receiver 30mA"] = {k: round(v, 4) for k, v in
                                        share(0.03, 65.0, dset, src=dict(v=5.0, r=0.0)).items()}
    res["sharing_65c"] = sh
    print("  sharing at 30 mA, 65 C (pod/receiver mA, V_ant): " + ", ".join(
        "%s %.1f/%.1f %.2f V" % (d, sh[d]["30mA"]["i_pod"] * 1e3, sh[d]["30mA"]["i_ublox"] * 1e3, sh[d]["30mA"]["v_ant"])
        for d in DIODES))
    lk = {nm: {"%+.0fC" % t: dict(typ_ua=float("%.3g" % (ir(nm, t) * 1e6)), max_ua=float("%.3g" % (ir(nm, t, "max") * 1e6)))
               for t in (25.0, 65.0, 85.0)} for nm in VF_TABLE}
    res["leakage"] = lk
    bl = {}
    for dset, dd in DIODES.items():
        bl[dset] = {"%dk" % (rb / 1e3): dict(open_jack_mv_typ=round(min(ir(dd["d1"], 65) * rb, 2.9) * 1e3, 1),
                                            open_jack_mv_max=round(min(ir(dd["d1"], 65, "max") * rb, 2.9) * 1e3, 1),
                                            load_ma_3v2=round(3.2 / rb * 1e3, 3), load_ma_5v=round(5.0 / rb * 1e3, 3))
                    for rb in (10e3, 22e3, 47e3)}
    res["bleed"] = bl
    print("\n3. open UBLOX jack at 65 C, 10 k / 47 k (typ / bound mV): " + ", ".join(
        "%s %.1f/%.0f, %.1f/%.0f" % (d, bl[d]["10k"]["open_jack_mv_typ"], bl[d]["10k"]["open_jack_mv_max"],
                                     bl[d]["47k"]["open_jack_mv_typ"], bl[d]["47k"]["open_jack_mv_max"]) for d in DIODES))
    res["back_feed"] = {d: dict(into_powered_3v3_ua_typ=float("%.3g" % (ir(DIODES[d]["d2"], 65) * 1e6)),
                                into_powered_3v3_ua_max=float("%.3g" % (ir(DIODES[d]["d2"], 65, "max") * 1e6)),
                                into_unpowered_3v3_ua_max=1.0,
                                into_receiver_ua_max=float("%.3g" % (ir(DIODES[d]["d1"], 65, "max") * 1e6)))
                        for d in DIODES}
    print("   back-feed at 65 C:", res["back_feed"])
    res["short"] = {d: short_case(d) for d in DIODES}
    tr = res["short"]["split"]["transient"]
    res["pdn_sag"] = pdn_sag(I_LIM[2], tr["switch_peak_a"], 2e-6)
    print("\n2. short (split): switch peak %.2f A before the limit, D2 peak %.2f A, I2t %.2g A2s; limiter %s W, Tj %s C" % (
        tr["switch_peak_a"], tr["d2_peak_a"], tr["d2_i2t_a2s"], res["short"]["split"]["limiter"]["p_w"],
        res["short"]["split"]["limiter"]["tj_c"]))
    for d in DIODES:
        print("   %-10s transient D2 peak %.2f A; both feeding, Tj (90 mA / 150 mA receiver): %s / %s" % (
            d, res["short"][d]["transient"]["d2_peak_a"], res["short"][d]["sparkfun 90 mA"]["tj_c"],
            res["short"][d]["bound 150 mA"]["tj_c"]))
    if res["pdn_sag"]:
        print("   +3V3 sag:", {k: v for k, v in res["pdn_sag"].items() if not k.startswith("_")})
    res["filter"] = {d: filter_response(d) for d in ("BAT54C", "split")}
    print("\n5. +3V3 to the antenna feed (split), attenuation dB:", res["filter"]["split"])
    print("   (BAT54C):", res["filter"]["BAT54C"])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(res, open(OUT, "w"), indent=1, default=str)
    print("wrote", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main()
