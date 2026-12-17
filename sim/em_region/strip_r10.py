#!/usr/bin/env python3
"""strip_r10.py TAG0 TAG1 [--json OUT] [--png OUT] -- (pod agent 24, 2026-12-11) RC3 netlist revision 10's EM
isolation from strip_iso.py's gnss_r10 / gnss1_r10 runs (lane 0's tag, lane 1's), excitations 11 (the UBLOX jack
J?03), 1 (the ANT jack J?01) and 2 (the pod's line at FL?01's input, C?01 a link).  The structure is reciprocal, so
the column of an excited victim gives every aggressor's coupling into it.  Over 1160-1615 MHz (the receiver's whole
band), with L1 (1559-1610 MHz), E6 (1258-1300 MHz) and L5/L2 (1164-1240 MHz) reported apart:

  transmit (ports 3/4 the flip-flop's Q/Qb, 5/6 the TX lane, 7/8 U103's clock leg, 10 the balun): into the UBLOX
      branch (11) at least 59 dB at L1 and 67 dB everywhere else in the band (the coordinator's Phase 2 bars); into
      the pod's input (1, 2) at least 59 dB at L1 (FRONTEND.md 3.3).  Single-ended legs: a pair's worst leg + 6 dB.
  item 11 (the pod chain's echo into the receiver: 12 LNA3's output, 13 LNA4's, 14 the injection node, 9 the
      sampler's D, 15/16 its Q/Qb): at least 89 dB at L1 into the UBLOX branch, directly (11) and across the
      splitter: into the pod's output line (2) less the splitter's isolation (27.7 dB, sim/gnss_splitter.py), into the
      ANT node (1) less its 3.5 dB split; the three summed as powers.
  P2C_CLK / REFCLK (lane 1: 17/18, 19/20; 117.1875 MHz LVDS): the coupling at their harmonics in the band (n 10-13),
      the worst leg + 6 dB, with the 67 / 59 dB bars as the reference.
"""
import argparse
import glob
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "out")
db = lambda x: 20 * np.log10(np.maximum(np.abs(x), 1e-15))
BAND = (1160e6, 1615e6)
L1 = (1559e6, 1610e6)
E6 = (1258e6, 1300e6)
L25 = (1164e6, 1240e6)
SPLIT_ISO, SPLIT_ANT = 27.7, 3.5
TX = {"flip-flop Q/Qb": (3, 4), "TX lane": (5, 6), "U103 clock leg": (7, 8), "balun T?01.1": (10,)}
ECHO = {"LNA3 out": 12, "LNA4 out": 13, "injection node": 14, "sampler D": 9, "sampler Q": 15, "sampler Qb": 16}
CLK = {"P2C_CLK": (17, 18), "REFCLK": (19, 20)}
F_REF = 117.1875e6


def cols(tag):
    out, f = {}, None
    for p in sorted(glob.glob(os.path.join(OUT, "%s_p*.npz" % tag))):
        d = np.load(p)
        inf = json.loads(str(d["info"]))
        if inf.get("aborted"):
            print("skipped (aborted):", os.path.basename(p))
            continue
        out[int(p.split("_p")[-1].split(".")[0])] = d["S"]
        f = d["f"]
    return f, out


def iso(f, s, lo, hi, excl=None):
    """the smallest isolation (dB, positive) of a coupling over [lo, hi], leaving out excl"""
    m = (f >= lo) & (f <= hi)
    if excl:
        m &= ~((f >= excl[0]) & (f <= excl[1]))
    return float(-db(s[m]).max()) if m.any() else None


def lane(f, C, n):
    r = {}
    vict = {11: "UBLOX J?03", 1: "ANT J?01", 2: "pod line FL?01"}
    for v, vn in vict.items():
        if v not in C:
            r[vn] = "not run"
    for name, legs in TX.items():
        row = {}
        for v in (11, 1, 2):
            if v not in C:
                continue
            S = C[v]
            worst = lambda lo, hi, ex=None: min(iso(f, S[k - 1], lo, hi, ex) for k in legs) - (6.0 if len(legs) == 2 else 0)
            row[vict[v]] = dict(L1=round(worst(*L1), 1), E6=round(worst(*E6), 1), L5_L2=round(worst(*L25), 1),
                                band_outside_L1=round(worst(BAND[0], BAND[1], L1), 1))
        if 11 in C:
            u = row[vict[11]]
            row["verdict"] = "PASS" if u["L1"] >= 59 and u["band_outside_L1"] >= 67 else "FAIL"
        r["transmit " + name] = row
    for name, k in ECHO.items():
        row = {}
        paths = []
        if 11 in C:
            d = iso(f, C[11][k - 1], *L1)
            row["direct into UBLOX"] = round(d, 1)
            paths.append(d)
        if 2 in C:
            d = iso(f, C[2][k - 1], *L1)
            row["into the pod line, then the splitter's isolation"] = round(d + SPLIT_ISO, 1)
            paths.append(d + SPLIT_ISO)
        if 1 in C:
            d = iso(f, C[1][k - 1], *L1)
            row["into the ANT node, then its split"] = round(d + SPLIT_ANT, 1)
            paths.append(d + SPLIT_ANT)
        if paths:
            tot = -10 * np.log10(sum(10 ** (-p / 10) for p in paths))
            row["summed"] = round(float(tot), 1)
            row["verdict"] = "PASS" if tot >= 89 else "FAIL"
        r["item 11 " + name] = row
    if n == 1 and 11 in C:
        for name, legs in CLK.items():
            S = C[11]
            hs = {}
            for h in range(10, 14):
                fh = h * F_REF
                i = int(np.argmin(np.abs(f - fh)))
                hs["%d x (%.1f MHz)" % (h, fh / 1e6)] = round(float(min(-db(S[k - 1][i]) for k in legs) - 6.0), 1)
            r["clock " + name] = dict(harmonics_into_UBLOX=hs, band=round(min(iso(f, S[k - 1], *BAND) for k in legs) - 6.0, 1))
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tags", nargs=2)
    ap.add_argument("--json", default=os.path.join(ROOT, "build", "strip_iso_r10.json"))
    ap.add_argument("--png", default=None)
    a = ap.parse_args()
    res, curves = {}, {}
    for n, tag in enumerate(a.tags):
        f, C = cols(tag)
        if not C:
            res["lane %d (%s)" % (n, tag)] = "no runs"
            continue
        res["lane %d (%s)" % (n, tag)] = dict(excited=sorted(C), result=lane(f, C, n))
        curves[n] = (f, C)
    json.dump(res, open(a.json, "w"), indent=1)
    print(json.dumps(res, indent=1))
    if a.png and curves:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, axs = plt.subplots(1, len(curves), figsize=(8 * len(curves), 5), squeeze=False)
        for ax, (n, (f, C)) in zip(axs[0], sorted(curves.items())):
            if 11 not in C:
                continue
            m = (f >= 1.1e9) & (f <= 1.7e9)
            for name, legs in list(TX.items()) + list(ECHO.items()):
                legs = legs if isinstance(legs, tuple) else (legs,)
                for k in legs:
                    ax.plot(f[m] / 1e6, -db(C[11][k - 1][m]), lw=0.8, label="%s (%d)" % (name, k))
            for lo, hi, c in (L1 + ("C2",), E6 + ("C1",)):
                ax.axvspan(lo / 1e6, hi / 1e6, color=c, alpha=0.08)
            ax.axhline(59, color="r", ls="--", lw=0.8)
            ax.axhline(67, color="r", ls=":", lw=0.8)
            ax.axhline(89, color="k", ls=":", lw=0.8)
            ax.set_xlabel("MHz")
            ax.set_ylabel("isolation into UBLOX J%d03, dB" % (7 + n))
            ax.set_title("lane %d: revision 10" % n)
            ax.legend(fontsize=6, ncol=2)
        plt.tight_layout()
        plt.savefig(a.png, dpi=110)


if __name__ == "__main__":
    main()
