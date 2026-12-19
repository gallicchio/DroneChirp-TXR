#!/usr/bin/env python3
"""Pair-to-pair crosstalk on the ECP5 board's JLC08161H-7628 stack (coordinator, 2026-12-19, for E19's spacing rule).

Two edge-coupled pairs on one layer, edge-to-edge gap G between their nearest legs; xsec.py's 2D solve gives the 4x4
RLGC; a frequency-domain MTL (chain matrix) of length L, every conductor 50 ohm to ground at both ends, the aggressor
driven differentially at the near end.  Reports the victim's differential NEXT and FEXT relative to the aggressor's
launched differential voltage, and the worst single leg.

    python xtalk.py --layer In2 --agg 0.12,0.15 --vic 0.17,0.23 --gaps 0.15,0.2,0.3,0.5,0.75,1.0 --lens 1,3,10,22 \
        --f 5e9 --out res.json --img res.png
"""
import argparse, json, math, os, sys, time
import numpy as np
from scipy.linalg import expm
sys.path.insert(0, os.path.expanduser("~/pcbs/DroneChirp-ECP5/sim/em_lib"))
import xsec, stacks
STACK = "JLC08161H-7628"
KIND = {"In2": ("In2.Cu", ["In1.Cu", "In3.Cu"], ("In1.Cu", "In3.Cu"), False),
        "In5": ("In5.Cu", ["In4.Cu", "In6.Cu"], ("In4.Cu", "In6.Cu"), False),
        "F": ("F.Cu", ["In1.Cu"], ("F.Cu", "In1.Cu"), True)}


def section(layer, agg, vic, G):
    lay, planes, span, mask = KIND[layer]
    wv, gv = vic
    wa, ga = agg
    tot = 2 * wv + gv + G + 2 * wa + ga
    x0 = -tot / 2
    U = tot / 2 + 2.5
    X = xsec.Section(mask=mask, span=span, half_width=U, stack=stacks.xsec_stack(STACK))
    X.trace(lay, x0, x0 + wv, "S1")                                   # victim P
    X.trace(lay, x0 + wv + gv, x0 + 2 * wv + gv, "S2")                # victim N (the leg next to the aggressor)
    a0 = x0 + 2 * wv + gv + G
    X.trace(lay, a0, a0 + wa, "S3")                                   # aggressor P (next to the victim)
    X.trace(lay, a0 + wa + ga, a0 + 2 * wa + ga, "S4")                # aggressor N
    for pl in planes:
        X.plane(pl)
    return X


def mtl(Z, Y, L_mm, R0=50.0):
    n = Z.shape[0]
    A = np.block([[np.zeros((n, n)), Z], [Y, np.zeros((n, n))]])
    Phi = expm(-A * L_mm * 1e-3)
    P11, P12, P21, P22 = Phi[:n, :n], Phi[:n, n:], Phi[n:, :n], Phi[n:, n:]
    Vs = np.array([0, 0, 1.0, -1.0])
    I = np.eye(n)
    M = np.block([[I, R0 * I], [P11 - R0 * P21, P12 - R0 * P22]])
    x = np.linalg.solve(M, np.concatenate([Vs, np.zeros(n)]))
    V0, I0 = x[:n], x[n:]
    VL = P11 @ V0 + P12 @ I0
    return V0, VL


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--layer", default="In2")
    ap.add_argument("--agg", default="0.12,0.15")
    ap.add_argument("--vic", default="0.17,0.23")
    ap.add_argument("--gaps", default="0.15,0.2,0.3,0.5,0.75,1.0")
    ap.add_argument("--lens", default="1,3,10,22")
    ap.add_argument("--f", default="5e9")
    ap.add_argument("--out", required=True)
    ap.add_argument("--img", required=True, help="plot path, or 'none'")
    a = ap.parse_args()
    agg = tuple(float(v) for v in a.agg.split(","))
    vic = tuple(float(v) for v in a.vic.split(","))
    fs = [float(v) for v in a.f.split(",")]
    res = dict(layer=a.layer, agg=agg, vic=vic, f=fs, rows=[])
    for G in [float(v) for v in a.gaps.split(",")]:
        t0 = time.time()
        r = section(a.layer, agg, vic, G).solve(freqs=np.array(sorted(set(fs + [1e9]))))
        d = r.d
        for f in fs:
            j = int(np.argmin(abs(np.asarray(d["f"]) - f)))
            w = 2 * math.pi * f
            Z = d["R"][j] + 1j * w * d["L"][j]
            Y = d["G"][j] + 1j * w * d["C"][j]
            C, L = np.real(d["C"][j]), np.real(d["L"][j])
            kb = 0.25 * (L[1, 2] / L[1, 1] - C[1, 2] / C[1, 1])       # leg-to-leg NEXT coefficient (C12 < 0)
            for Lm in [float(v) for v in a.lens.split(",")]:
                V0, VL = mtl(Z, Y, Lm)
                agg_n = abs(V0[2] - V0[3])
                agg_f = abs(VL[2] - VL[3])
                row = dict(gap=G, f=f, len=Lm, kb_leg=float(kb),
                           next_diff_db=20 * math.log10(abs(V0[0] - V0[1]) / agg_n),
                           fext_diff_db=20 * math.log10(abs(VL[0] - VL[1]) / agg_f),
                           next_leg_db=20 * math.log10(max(abs(V0[0]), abs(V0[1])) / agg_n),
                           fext_leg_db=20 * math.log10(max(abs(VL[0]), abs(VL[1])) / agg_f))
                res["rows"].append(row)
                print("%s G %.2f f %.1f GHz L %4.0f mm: NEXT diff %6.1f dB  FEXT diff %6.1f dB  (leg %6.1f / %6.1f)  kb_leg %.4f"
                      % (a.layer, G, f / 1e9, Lm, row["next_diff_db"], row["fext_diff_db"], row["next_leg_db"],
                         row["fext_leg_db"], kb), flush=True)
        print("   (solve %.0f s)" % (time.time() - t0), flush=True)
    json.dump(res, open(a.out, "w"), indent=1)
    if a.img != "none":
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(7, 4.5))
        for Lm in sorted(set(r["len"] for r in res["rows"])):
            rr = [r for r in res["rows"] if r["len"] == Lm and r["f"] == fs[0]]
            ax.plot([r["gap"] for r in rr], [max(r["next_diff_db"], r["fext_diff_db"]) for r in rr], "o-",
                    label="%g mm coupled" % Lm)
        ax.set_xlabel("edge-to-edge gap (mm)"); ax.set_ylabel("victim diff / aggressor diff, worst of NEXT, FEXT (dB)")
        ax.set_title("%s pair %s onto pair %s at %.1f GHz (JLC08161H-7628)" % (a.layer, a.agg, a.vic, fs[0] / 1e9))
        ax.grid(True, alpha=0.3); ax.legend()
        fig.tight_layout(); fig.savefig(a.img, dpi=120)


if __name__ == "__main__":
    main()
