#!/usr/bin/env python3
"""gnss_ripple.py - the RC3 rev 10 GNSS splitter's match and the standing wave it puts on the antenna cable
(pod agent 24, 2026-12-11; the coordinator's checklist item 4, Ruling 1's ripple addition, item 10).

The splitter is sim/gnss_splitter.py's (TOPO w2, VALUES; Murata models, the SMA launches).  Its 3-port S (ANT, the SAW's
input plane, UBLOX) is terminated here analytically:
- the pod's port: the SAW, |Gamma| from VSWR 1.2 in L1 and 1 outside, its phase unknown (worst over phase);
- the UBLOX jack: open, shorted, 50 ohm, or an unpowered receiver of |Gamma| 0.5 (worst over phase);
- the antenna: an active antenna's LNA output of 10 dB return loss (|Gs| 0.316, worst over phase) at the end of a coax
  (PTFE, vf 0.70, 1.1 dB/m at 1.6 GHz scaled as sqrt(f); and a lossless bound).

The standing wave on the cable multiplies each path's transfer by R = 1 / (1 - Gs C^2 Gin), C the cable's one-way S21,
Gin the splitter's input reflection.  Its amplitude and group-delay ripple (peak to peak across a band, the worst over
every unknown phase) and its phase at a carrier (the carrier-phase bias) are what this reports.  Each termination's
phase is held constant across frequency; the cable supplies the rotation.

Today's references: the pod's own lane (jack, C701, SAW) on the same cable; and today's external splitter (an ideal
Wilkinson with 0.7 dB excess loss, the pod at the end of 0.3 m of RG-316) for the UBLOX path.

The absorptive out-of-L1 termination (Ruling 1: evaluated only, not in the design): an out-of-band T pad bypassed in L1,
ahead of the SAW: series arms R1 || (Ls + Cs) and a shunt arm R2 + (Lp || Cp), each resonator tuned to L1's centre.

    nice -n 15 ~/.local/micromamba/envs/em/bin/python sim/gnss_ripple.py   -> build/gnss_ripple.json,
                                                                              docs/images/sim/gnss_ripple.png
"""
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import gnss_splitter as G     # noqa: E402
import gnss_chain as GC       # noqa: E402

OUT = os.path.join(ROOT, "build", "gnss_ripple.json")
PNG = os.path.join(ROOT, "docs", "images", "sim", "gnss_ripple.png")
C0 = 299792458.0
Z0 = 50.0
F = np.arange(1100e6, 1700e6 + 1, 0.5e6)
W = 2 * np.pi * F
L1 = (1559e6, 1610e6)
G1 = (1598e6, 1606e6)                       # GLONASS G1's FDMA span
F0 = math.sqrt(L1[0] * L1[1])               # the L1 resonators' tuning
UB_BANDS = {"L5/E5a": (1164e6, 1191e6, 1176.45e6), "L2": (1215e6, 1256e6, 1227.60e6),
            "E6": (1258e6, 1300e6, 1278.75e6), "L1": (1559e6, 1610e6, 1575.42e6)}
PH = np.radians(np.arange(0, 360, 10))
GS = 10 ** (-10 / 20)                       # the antenna LNA's output: 10 dB return loss
VF = 0.70
LOSS_16 = 1.1                               # dB/m at 1.6 GHz
THR = dict(amp_db=0.5, gd_ns=0.3)
# PTFE coax's phase against temperature over a 30 C swing: 40 ppm/C away from the 19 C knee (low), 100 ppm/C plus the
# knee's step of about 1000 ppm (high); applied to the cable's electrical length
PPM_30C = dict(low=40 * 30, high=100 * 30 + 1000)
Q_L, Q_C = 60.0, 300.0


def cable(m, lossy=True, f=F):
    a = LOSS_16 * np.sqrt(f / 1.6e9) * m if lossy else 0 * f
    return 10 ** (-a / 20) * np.exp(-2j * np.pi * f * m / (VF * C0))


def band(lo, hi):
    return (F >= lo) & (F <= hi)


def pp(x, mask):
    """Peak to peak along the last axis inside mask, the worst over every leading axis."""
    v = x[..., mask]
    return float(np.max(v.max(-1) - v.min(-1)))


def gd(H):
    ph = np.unwrap(np.angle(H), axis=-1)
    return -np.gradient(ph, W, axis=-1)


def saw(ph, model="stepped"):
    """The SAW's reflection (phases, F).  "stepped": |G| 0.09 in L1, 1 outside (for return loss).  For group delay a
    step at L1's edges would be a false discontinuity, so each band is judged with one model throughout: "in" (|G| 0.09,
    VSWR 1.2) for L1 and G1, "out" (|G| 1) for L5, L2 and E6."""
    mag = {"stepped": G.saw_gamma_mag(F, 1.2), "in": np.full(len(F), 0.2 / 2.2), "out": np.ones(len(F))}[model]
    return mag[None, :] * np.exp(1j * ph)[:, None]


# ---- the 3-port's terminations --------------------------------------------------------------------------------------
def pod_view(S, g2, g3):
    """With the SAW g2 and the UBLOX load g3 (broadcastable over (..., F)): the antenna port's Gin, the transfer
    ANT -> SAW (b_saw / a_ant)."""
    s = lambda i, j: S[:, i, j]
    d3 = 1 - s(2, 2) * g3
    p = lambda i, j: s(i, j) + s(i, 2) * g3 * s(2, j) / d3
    d2 = 1 - p(1, 1) * g2
    return p(0, 0) + p(0, 1) * g2 * p(1, 0) / d2, p(1, 0) / d2


def ub_view(S, g2):
    """The receiver at 50 ohm, the SAW g2: Gin at ANT and the transfer ANT -> UBLOX."""
    s = lambda i, j: S[:, i, j]
    d = 1 - s(1, 1) * g2
    return s(0, 0) + s(0, 1) * g2 * s(1, 0) / d, s(2, 0) + s(2, 1) * g2 * s(1, 0) / d


def ripple(gin, m, lossy=True):
    """R over (Gs phase, ..., F)."""
    c2 = cable(m, lossy) ** 2
    gs = GS * np.exp(1j * PH).reshape((-1,) + (1,) * gin.ndim)
    return 1 / (1 - gs * c2 * gin[None])


def carrier(gi, m, fc):
    """At the carrier fc: the standing wave's worst phase error (mm of that carrier), its worst change and the worst
    change of the group delay at fc (ns) when the cable's electrical length moves over 30 C (PPM_30C)."""
    k = int(np.argmin(abs(F - fc)))
    lam_mm = C0 / fc * 1e3
    gi = gi.reshape(-1, len(F))
    gsx = GS * np.exp(1j * PH)[:, None]
    out = {}
    R = 1 / (1 - gsx[..., None] * cable(m)[None, None] ** 2 * gi[None])        # (gs, cases, F)
    e = np.angle(R[..., k])
    out["carrier_bias_max_mm"] = round(float(np.abs(e).max() / (2 * np.pi) * lam_mm), 2)
    theta = 2 * np.pi * F * 2 * m / (VF * C0)
    g0 = gd(R)[..., k]
    for lv, ppm in PPM_30C.items():
        R2 = 1 / (1 - gsx[..., None] * (cable(m) ** 2 * np.exp(-1j * theta * ppm * 1e-6))[None, None] * gi[None])
        de = np.angle(R2[..., k] / R[..., k])
        out["carrier_bias_change_30C_%s_mm" % lv] = round(float(np.abs(de).max() / (2 * np.pi) * lam_mm), 3)
        out["gd_change_30C_%s_ns" % lv] = round(float(np.abs(gd(R2)[..., k] - g0).max() * 1e9), 4)
    return out


def ripple_stats(R, mask):
    amp = 20 * np.log10(np.abs(R))
    return dict(amp_pp_db=round(pp(amp, mask), 3), gd_pp_ns=round(pp(gd(R), mask) * 1e9, 3))


# ---- the absorptive out-of-L1 termination: a T pad bypassed in L1 ---------------------------------------------------
def zl(L):
    return 1j * W * L + W * L / Q_L


def zc(C):
    return 1 / (1j * W * C) + 1 / (W * C * Q_C)


def t_pad(r1, r2, ls, lp):
    """ABCD of series (R1 || (Ls + Cs)), shunt (R2 + (Lp || Cp)), series again; Cs, Cp tuned to F0."""
    cs, cp = 1 / ((2 * np.pi * F0) ** 2 * ls), 1 / ((2 * np.pi * F0) ** 2 * lp)
    zs = 1 / (1 / r1 + 1 / (zl(ls) + zc(cs)))
    zp = r2 + 1 / (1 / zl(lp) + 1 / zc(cp))
    one, zero = np.ones_like(F, complex), np.zeros_like(F, complex)
    ser = np.array([[one, zs], [zero, one]])
    sh = np.array([[one, zero], [1 / zp, one]])
    M = np.einsum("ijf,jkf->ikf", np.einsum("ijf,jkf->ikf", ser, sh), ser)
    return M, dict(Cs_pF=cs * 1e12, Cp_pF=cp * 1e12)


def abcd_s(M):
    A, B, C, D = M[0, 0], M[0, 1], M[1, 0], M[1, 1]
    den = A + B / Z0 + C * Z0 + D
    return dict(s11=(A + B / Z0 - C * Z0 - D) / den, s21=2 / den, s12=2 * (A * D - B * C) / den,
                s22=(-A + B / Z0 - C * Z0 + D) / den)


def through_fix(Sm, g):
    """The fix's input reflection with g behind it, and its transfer into g."""
    d = 1 - Sm["s22"] * g
    return Sm["s11"] + Sm["s12"] * Sm["s21"] * g / d, Sm["s21"] / d


def main():
    res = dict(splitter=dict(topo=G.TOPO, values=G.VALUES), cable=dict(vf=VF, loss_db_per_m_16ghz=LOSS_16),
               antenna_lna_rl_db=10.0, thresholds=THR, ppm_30c=PPM_30C)
    N, P = G.lane(f=F)
    S = N.solve(P)
    N0, P0 = G.lane(f=F, splitter=False, choke=None)
    S0 = N0.solve(P0)
    g2 = saw(PH)                                                      # (36, F)
    inl1, inb = band(*L1), band(1160e6, 1615e6)

    # 1. S11 at ANT by the UBLOX jack's termination (worst over the SAW's phase, and the receiver's)
    cases = {"open": np.array([1.0 + 0j]), "short": np.array([-1.0 + 0j]), "50 ohm": np.array([0j]),
             "unpowered receiver |G| 0.5": 0.5 * np.exp(1j * PH)}
    s11 = {}
    gin_pod = {}
    for nm, g3s in cases.items():
        gins, tps = [], []
        for g3 in g3s:
            gi, tp = pod_view(S, g2, g3)
            gins.append(gi)
            tps.append(tp)
        gi = np.array(gins)                                           # (u phases, saw phases, F)
        gin_pod[nm] = (gi, np.array(tps))
        worst = 20 * np.log10(np.abs(gi).max(axis=(0, 1)))
        s11[nm] = dict(rl_min_L1_db=round(float(-worst[inl1].max()), 1),
                       rl_min_band_db=round(float(-worst[inb].max()), 1), worst_curve=worst)
        print("S11 at ANT, UBLOX %-28s RL in L1 >= %5.1f dB, over 1160-1615 >= %5.1f dB" % (
            nm, s11[nm]["rl_min_L1_db"], s11[nm]["rl_min_band_db"]))
    res["s11_ant"] = {k: {kk: vv for kk, vv in v.items() if kk != "worst_curve"} for k, v in s11.items()}

    # 2. the pod path's ripple across L1 and GLONASS G1, 0.5 m (lossy and lossless), by UBLOX case; today's lane
    g1m = band(*G1)
    pod = {}
    g2i, g2o = saw(PH, "in"), saw(PH, "out")
    gin0 = S0[:, 0, 0] + S0[:, 0, 1] * g2i * S0[:, 1, 0] / (1 - S0[:, 1, 1] * g2i)        # (saw, F)
    t0 = S0[:, 1, 0] / (1 - S0[:, 1, 1] * g2i)
    gin_pod_in = {}
    for nm, g3s in cases.items():
        r = [pod_view(S, g2i, g3) for g3 in g3s]
        gin_pod_in[nm] = (np.array([x[0] for x in r]), np.array([x[1] for x in r]))
    for lossy in (True, False):
        key = "0.5 m, %s" % ("1.1 dB/m" if lossy else "lossless")
        row = {}
        for nm, (gi, tp) in list(gin_pod_in.items()) + [("today's lane (no splitter)", (gin0[None], t0[None]))]:
            R = ripple(gi, 0.5, lossy)
            st = dict(L1=ripple_stats(R, inl1), G1=ripple_stats(R, g1m))
            st["network_gd_pp_ns_L1"] = round(pp(gd(tp), inl1) * 1e9, 3)  # the splitter's own, no cable ripple
            if lossy:
                st["at_1575"] = carrier(gi, 0.5, 1575.42e6)
            row[nm] = st
            print("pod path %-22s UBLOX %-28s L1: %.3f dB, %.3f ns p-p; G1: %.3f dB, %.3f ns; network GD %.3f ns" % (
                key, nm, st["L1"]["amp_pp_db"], st["L1"]["gd_pp_ns"], st["G1"]["amp_pp_db"], st["G1"]["gd_pp_ns"],
                st["network_gd_pp_ns_L1"]), st.get("at_1575", ""))
        pod[key] = row
    res["pod_path_ripple"] = pod

    # 3. the UBLOX path's ripple, receiver at 50 ohm, 0.5 and 1.0 m; today's external splitter for reference
    c03 = 10 ** (-0.4 * np.sqrt(F / 1.6e9) / 20) * np.exp(-2j * np.pi * F * 0.3 / (VF * C0))

    def gins(g2m):
        """The on-board splitter's Gin with the receiver at 50 ohm; today's external splitter's (an ideal Wilkinson,
        0.7 dB excess, the pod's lane at the end of 0.3 m of RG-316, 0.4 dB)."""
        gu, _ = ub_view(S, g2m)
        g0 = S0[:, 0, 0] + S0[:, 0, 1] * g2m * S0[:, 1, 0] / (1 - S0[:, 1, 1] * g2m)
        return {"on-board": gu, "today external": 0.5 * 10 ** (-0.7 / 10) * c03 ** 2 * g0}
    GIN = {"in": gins(g2i), "out": gins(g2o)}
    gin_u, gin_ext = gins(g2)["on-board"], gins(g2)["today external"]     # stepped: for the plot
    ubr = {}
    for m in (0.5, 1.0):
        for lab in ("on-board", "today external"):
            row = {}
            for bn, (lo, hi, fc) in UB_BANDS.items():
                gi = GIN["in" if bn == "L1" else "out"][lab]
                R = ripple(gi, m)                                     # (gs, saw, F)
                mask = band(lo, hi)
                st = ripple_stats(R, mask)
                k = int(np.argmin(abs(F - fc)))
                lam_mm = C0 / fc * 1e3
                e = np.angle(R[..., k])
                st["carrier_bias_max_mm"] = round(float(np.abs(e).max() / (2 * np.pi) * lam_mm), 2)
                # the cable's electrical length changing over 30 C
                theta = 2 * np.pi * fc * 2 * m / (VF * C0)
                for lv, ppm in PPM_30C.items():
                    c2k = cable(m)[k] ** 2 * np.exp(-1j * theta * ppm * 1e-6)
                    gsx = GS * np.exp(1j * PH)[:, None]
                    e2 = np.angle(1 / (1 - gsx * c2k * gi[:, k][None]))
                    de = np.angle(np.exp(1j * (e2 - e)))
                    st["carrier_bias_change_30C_%s_mm" % lv] = round(float(np.abs(de).max() / (2 * np.pi) * lam_mm), 3)
                st["rho_max"] = round(float((GS * np.abs(cable(m)[mask]) ** 2 * np.abs(gi[:, mask]).max(0)).max()), 4)
                row[bn] = st
            ubr["%.1f m, %s" % (m, lab)] = row
            for bn, st in row.items():
                print("UBLOX path %.1f m %-15s %-7s %.3f dB, %.3f ns p-p; carrier bias <= %.2f mm, over 30 C %.3f-%.3f mm" % (
                    m, lab, bn, st["amp_pp_db"], st["gd_pp_ns"], st["carrier_bias_max_mm"],
                    st["carrier_bias_change_30C_low_mm"], st["carrier_bias_change_30C_high_mm"]))
    res["ublox_path_ripple"] = ubr
    exceeded = any(st["amp_pp_db"] > THR["amp_db"] or st["gd_pp_ns"] > THR["gd_ns"]
                   for k, row in ubr.items() if "on-board" in k for bn, st in row.items() if bn != "L1")
    res["thresholds_exceeded_out_of_L1"] = bool(exceeded)

    # 4. the absorptive out-of-L1 termination, evaluated
    out_mask = band(1164e6, 1300e6)
    fixes = []
    gsaw_mat = np.zeros(len(F), complex)
    for r1 in (4.7, 8.2, 12.0, 15.0, 18.0, 22.0, 27.0, 33.0):
        for r2 in (22.0, 33.0, 47.0, 68.0, 100.0, 150.0):
            for ls in (4.7e-9, 6.8e-9, 10e-9, 15e-9, 22e-9, 33e-9, 47e-9):
                for lp in (0.3e-9, 0.45e-9, 0.6e-9, 0.8e-9, 1.0e-9, 1.2e-9, 1.5e-9, 2.0e-9):
                    M, cc = t_pad(r1, r2, ls, lp)
                    Sm = abcd_s(M)
                    g_eff, t_fix = through_fix(Sm, g2o)                   # (saw, F)
                    _, t_mat = through_fix(Sm, gsaw_mat)
                    loss_l1 = float(-20 * np.log10(np.abs(t_mat[inl1])).min()) if False else float(
                        (-20 * np.log10(np.abs(t_mat[inl1]))).max())
                    g_out = float(np.abs(g_eff[:, out_mask]).max())
                    fixes.append(dict(R1=r1, R2=r2, Ls_nH=ls * 1e9, Lp_nH=lp * 1e9, Cs_pF=round(cc["Cs_pF"], 3),
                                      Cp_pF=round(cc["Cp_pF"], 2), loss_L1_max_db=round(loss_l1, 3),
                                      gamma_out_worst=round(g_out, 3)))
    # the Pareto front: the least out-of-band reflection for each in-band loss
    fixes.sort(key=lambda d: d["loss_L1_max_db"])
    front, best_g = [], 9.0
    for d in fixes:
        if d["gamma_out_worst"] < best_g - 1e-3:
            front.append(d)
            best_g = d["gamma_out_worst"]
    res["fix_front"] = front
    print("absorptive T pad, Pareto front (in-band loss -> worst out-of-band |Gamma| at the SAW plane):")
    for d in front:
        print("  ", d)
    # judge two from the front: the one nearest 0.5 dB and the one nearest 1.0 dB of in-band loss
    pre_split = json.load(open(os.path.join(ROOT, "build", "gnss_splitter.json")))["pod_L1"]["splitter_input_loss_db"]
    BG = GC._gnss_budget()
    fpod = lambda pre: 10 ** (GC.friis(pre)[0] / 10)
    sysnf = lambda pre: 10 * math.log10(10 ** (BG.NF_SYS_ANT / 10) + (10 ** (0.9 / 10) * fpod(pre) - 1) / 10 ** (28 / 10))
    judged = {}
    for target in (0.3, 0.5, 1.0, 2.0):
        cand = [d for d in front if d["loss_L1_max_db"] <= target]
        if not cand:
            continue
        d = cand[-1]
        M, _ = t_pad(d["R1"], d["R2"], d["Ls_nH"] * 1e-9, d["Lp_nH"] * 1e-9)
        Sm = abcd_s(M)
        row = {}
        for m in (0.5, 1.0):
            row["%.1f m" % m] = {}
            for bn, (lo, hi, fc) in UB_BANDS.items():
                g_eff, _ = through_fix(Sm, g2i if bn == "L1" else g2o)
                gi, _ = ub_view(S, g_eff)
                row["%.1f m" % m][bn] = ripple_stats(ripple(gi, m), band(lo, hi))
        # the pod's L1 group delay through the fix (the SAW at its in-band VSWR, worst phase), and the system NF
        _, t_mat = through_fix(Sm, g2i)
        row["fix_gd_pp_L1_ns"] = round(pp(gd(t_mat), inl1) * 1e9, 3)
        row["fix_gd_pp_G1_ns"] = round(pp(gd(t_mat), g1m) * 1e9, 3)
        row["sys_nf_db"] = round(sysnf(pre_split + d["loss_L1_max_db"]), 4)
        row["sys_nf_without_db"] = round(sysnf(pre_split), 4)
        row["parts_per_lane"] = 9
        row["design"] = d
        judged["<= %.1f dB in L1" % target] = row
        print("fix <= %.1f dB:" % target, json.dumps(row)[:900])
    res["fix_judged"] = judged

    json.dump(res, open(OUT, "w"), indent=1, default=float)
    plot(s11, gin_u, gin_ext)
    print("wrote", os.path.relpath(OUT, ROOT), os.path.relpath(PNG, ROOT))


def plot(s11, gin_u, gin_ext):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    g = F / 1e6
    fig, ax = plt.subplots(1, 3, figsize=(16, 4.6))
    for nm, v in s11.items():
        ax[0].plot(g, v["worst_curve"], label="UBLOX " + nm)
    ax[0].axhline(-15, color="k", ls="--", lw=0.8)
    ax[0].set_title("S11 at ANT, worst over the SAW's phase", fontsize=9)
    ax[0].set_ylabel("dB")
    for m, ls in ((0.5, "-"), (1.0, "--")):
        for lab, gi, col in (("on-board", gin_u, "C0"), ("today external", gin_ext, "C1")):
            R = ripple(gi, m)
            a = 20 * np.log10(np.abs(R))
            ax[1].plot(g, a.max(axis=(0, 1)) - a.min(axis=(0, 1)), col, ls=ls, label="%s, %.1f m" % (lab, m))
            t = gd(R) * 1e9
            ax[2].plot(g, t.max(axis=(0, 1)) - t.min(axis=(0, 1)), col, ls=ls, label="%s, %.1f m" % (lab, m))
    ax[1].set_title("UBLOX path: amplitude ripple envelope (all phases), dB", fontsize=9)
    ax[2].set_title("UBLOX path: group-delay ripple envelope (all phases), ns", fontsize=9)
    ax[1].axhline(THR["amp_db"], color="k", ls="--", lw=0.8)
    ax[2].axhline(THR["gd_ns"], color="k", ls="--", lw=0.8)
    for a in ax:
        for (lo, hi, _) in UB_BANDS.values():
            a.axvspan(lo / 1e6, hi / 1e6, color="0.9", lw=0)
        a.set_xlim(1100, 1700)
        a.grid(alpha=0.3)
        a.set_xlabel("MHz")
        a.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(PNG, dpi=110)
    plt.close(fig)


if __name__ == "__main__":
    main()
