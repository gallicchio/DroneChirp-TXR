#!/usr/bin/env python3
"""pll_loop.py - the LMX2572's loop as fitted: bandwidth, phase margin, the clock's phase noise and jitter.

One file for both boards.  The board's own numbers come from its firmware: firmware/tools/lmx2572_regs.py has the VCO frequency and,
for each reference, the plan (phase detector rate, N', charge pump current) that the pMCU programs.

The filter is TI's figure 179 (LMX2572 data sheet, section 8.1.11): C1 at CPout, R2 + C2 from CPout to ground, R3 from CPout to
Vtune, C3 at Vtune (at least 1.5 nF, or the VCO's noise suffers).  FITTED is what stands on the board; gen/levels.py asserts it.

The loop gain.  The detector gives Icp / (2 pi) per radian, the VCO 2 pi KVCO radians a second per volt, so the 2 pi cancel:
    G(s) = Icp Z(s) KVCO / (s N')
Until 2026-12-24 this file had 2 pi KVCO and no 1 / (2 pi): the gain was 6.28 times too high, and the filter, designed with it for
100 kHz, gave 22 kHz with the pump currents of then.  A reviewer found it.  ti_examples() now puts this file's own functions through two worked
examples of TI's data sheets at every run, and the run fails if they do not come out.

KVCO is the data sheet's equation 4 with Table 135 (38.5 MHz/V at 3.75 GHz, 64.6 at 5 GHz).

Noise, from the data sheet (section 6.5) and the GPSDO's figures (DroneSDR/GPSDO-comparison; docs/PRIOR_WORK.md):
  reference  LBE-1421 at 10 MHz: -72/-101/-128/-147/-156/-159/-164 dBc/Hz at 1 Hz ... 1 MHz, scaled by 20 log N; also for the
             flight's 125 MHz (docs/review/DECISIONS.md, 2026-12-01), whose own noise is not measured
  PLL        flat -232 + 20 log N + 10 log fPD; flicker -123.5 at 10 kHz, 20 log(fOUT / 1 GHz), falling 10 dB/decade
  VCO        open loop, the table's rows interpolated to the board's frequency
Integrated from 1 kHz to 20 MHz (a 1.6 us window and its 5 ms average care about a far narrower band: lower offsets are the
GPSDO's and common to every line).  Not in the model: the resistors' noise, the pump's extra noise at small currents, spurs.

The target is the design's: 70 to 130 kHz with 50 to 70 degrees.  A plan outside it must be named in the firmware tool's LOOP_ACCEPTED,
with the reason, and be stable (30 degrees or more) at every KVCO of its VCO core.

    python3 sim/pll_loop.py [--json build/pll_loop.json]
"""
import argparse
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FITTED = dict(C1=330e-12, C2=100e-9, C3=2.2e-9, R2=150.0, R3=150.0)
C3_MIN = 1.5e-9
BW_TARGET, PM_TARGET, PM_STABLE = (70e3, 130e3), (50.0, 70.0), 30.0
# Table 135: VCO core: from, to (MHz), KVCO at both ends (MHz/V)
VCO_GAIN = [(3200, 3650, 32, 47), (3650, 4200, 35, 54), (4200, 4650, 47, 64), (4650, 5200, 50, 73), (5200, 5750, 61, 82), (5750, 6400, 57, 79)]
# section 6.5: open-loop VCO noise, dBc/Hz at 10 kHz, 100 kHz, 1 MHz, 10 MHz
VCO_NOISE = {3.4e9: (-88, -111, -131, -150), 3.9e9: (-87.5, -111, -131.5, -150), 4.4e9: (-86.5, -111, -131, -150),
             4.9e9: (-85, -110, -130.5, -149.5), 5.4e9: (-84.5, -109, -129.5, -149), 5.9e9: (-84, -108.5, -129, -148)}


def core(f_vco):
    return next(c for c in VCO_GAIN if c[0] * 1e6 <= f_vco < c[1] * 1e6)


def kvco(f_vco):
    f0, f1, k0, k1 = core(f_vco)
    return 1e6 * (k0 + (k1 - k0) * (f_vco / 1e6 - f0) / (f1 - f0))


def z_filter(f, v):
    """Transimpedance of the filter, Vtune / Icp."""
    s = 2j * math.pi * f
    zc = lambda c: 1 / (s * c)
    # node A (CPout): C1 || (R2 + C2) || (R3 + C3); Vtune = V_A * zc(C3) / (R3 + zc(C3))
    za = 1 / (1 / zc(v["C1"]) + 1 / (v["R2"] + zc(v["C2"])) + 1 / (v["R3"] + zc(v["C3"])))
    return za * zc(v["C3"]) / (v["R3"] + zc(v["C3"]))


def loop(f, v, icp, n, kv):
    """The open loop's gain: Icp / (2 pi) a radian, times Z, times 2 pi KVCO / s, over N'."""
    return icp / (2 * math.pi) * z_filter(f, v) * 2 * math.pi * kv / (2j * math.pi * f) / n


def margins(v, icp, n, kv):
    f = np.logspace(2, 8, 4000)
    g = loop(f, v, icp, n, kv)
    i = int(np.argmin(np.abs(np.abs(g) - 1)))
    ph = np.degrees(np.unwrap(np.angle(g)))
    return float(f[i]), float(180 + ph[i])


def phase_noise(v, f, icp, n, f_pd, f_vco, kv=None):
    g = loop(f, v, icp, n, kv or kvco(f_vco))
    h_cl, h_vco = g / (1 + g), 1 / (1 + g)            # reference and PLL: low-pass; VCO: high-pass
    ref = np.interp(np.log10(f), range(7), np.array([-72, -101, -128, -147, -156, -159, -164]) + 20 * math.log10(f_vco / 10e6))
    pll = 10 * np.log10(10 ** ((-232 + 20 * math.log10(n) + 10 * math.log10(f_pd)) / 10)
                        + 10 ** ((-123.5 + 20 * math.log10(f_vco / 1e9) - 10 * np.log10(f / 1e4)) / 10))
    ks = sorted(VCO_NOISE)
    row = [float(np.interp(f_vco, ks, [VCO_NOISE[k][j] for k in ks])) for j in range(4)]
    vco = np.where(f < 1e4, row[0] + 30 * np.log10(1e4 / f), np.interp(np.log10(f), [4, 5, 6, 7, 8], row + [row[3] - 10]))
    part = [ref + 20 * np.log10(np.abs(h_cl)), pll + 20 * np.log10(np.abs(h_cl)), vco + 20 * np.log10(np.abs(h_vco))]
    return 10 * np.log10(sum(10 ** (p / 10) for p in part))


def jitter(tot, f, f_vco, lo=1e3, hi=20e6):
    sel = (f >= lo) & (f <= hi)
    p = np.trapezoid(10 ** (tot[sel] / 10), f[sel]) * 2
    return math.sqrt(p) / (2 * math.pi * f_vco)


F_GRID = np.logspace(0, 7.5, 3000)


def case(icp, n, f_pd, f_vco, v=FITTED, kv=None):
    """One plan: bandwidth (Hz), phase margin (deg), jitter (s), phase noise at 100 Hz ... 10 MHz."""
    fc, pm = margins(v, icp, n, kv or kvco(f_vco))
    tot = phase_noise(v, F_GRID, icp, n, f_pd, f_vco, kv)
    return fc, pm, jitter(tot, F_GRID, f_vco), [float(np.interp(k, np.log10(F_GRID), tot)) for k in range(2, 8)]


def ti_examples():
    """Two filters that TI's data sheets give in full, with the bandwidth that TI states: LMX2492 section 9.2.2 and LMX2491
    section 8.2.2 (N = 1510 MHz / 50 MHz; the VCO's own 120 pF beside C3).  This file must give it within 5 %."""
    out = []
    for name, said, icp, kv, n, v in (
            ("LMX2492", 380e3, 3.1e-3, 200e6, 96, dict(C1=68e-12, C2=3.9e-9, C3=150e-12, R2=390.0, R3=390.0)),
            ("LMX2491", 380e3, 3.1e-3, 65e6, 30.2, dict(C1=68e-12, C2=3.9e-9, C3=270e-12, R2=390.0, R3=150.0))):
        fc, _ = margins(v, icp, n, kv)
        out.append((name, said, fc, abs(fc / said - 1) <= 0.05))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args()
    sys.path.insert(0, os.path.join(ROOT, "firmware", "tools"))
    import lmx2572_regs as R
    bad = []
    for name, said, got, ok in ti_examples():
        print("TI's worked example, %s: %.0f kHz stated, %.0f kHz here: %s" % (name, said / 1e3, got / 1e3, "ok" if ok else "WRONG"))
        if not ok:
            bad.append("TI's %s example" % name)
    fv = float(R.F_VCO)
    c = core(fv)
    if FITTED["C3"] < C3_MIN:
        bad.append("C3")
    print("%.2f GHz, KVCO %.1f MHz/V (%d to %d over the core); fitted: %s" % (fv / 1e9, kvco(fv) / 1e6, c[2], c[3], ", ".join(
        "%s %s" % (k, "%g nF" % round(x * 1e9, 4) if k[0] == "C" else "%g ohm" % x) for k, x in FITTED.items())))
    out = {}
    accepted = getattr(R, "LOOP_ACCEPTED", {})
    for p in R.PLANS:
        q = R.make_plan(p)
        ref = "%g MHz" % (q["ref_hz"] / 1e6)
        fc, pm, j, pn = case(q["icp_ua"] * 1e-6, q["n_prime"], q["fpd_hz"], fv)
        edge = min(margins(FITTED, q["icp_ua"] * 1e-6, q["n_prime"], k * 1e6)[1] for k in c[2:])
        in_target = BW_TARGET[0] <= fc <= BW_TARGET[1] and PM_TARGET[0] <= pm <= PM_TARGET[1]
        verdict = "in the target" if in_target else "OUTSIDE THE TARGET, accepted: %s" % accepted[ref] if ref in accepted else "OUTSIDE THE TARGET"
        if edge < PM_STABLE or not (in_target or ref in accepted):
            bad.append("the %s plan" % ref)
        if in_target and ref in accepted:
            bad.append("LOOP_ACCEPTED names %s, which is in the target" % ref)
        out[ref] = dict(n=q["n_prime"], f_pd_hz=q["fpd_hz"], icp_ma=q["icp_ua"] / 1e3, bw_khz=fc / 1e3, pm_deg=pm, pm_worst_kvco_deg=edge,
                        jitter_fs=j * 1e15, pn=dict(zip(("100", "1000", "10000", "100000", "1e+06", "1e+07"), pn)), in_target=in_target)
        print("%s reference: fPD %g MHz, N' %d, pump %.3f mA: %.1f kHz, %.1f deg (%.0f at the worst KVCO); %s dBc/Hz at 100 Hz..10 MHz; "
              "%.0f fs rms (1 kHz-20 MHz); %s" % (ref, q["fpd_hz"] / 1e6, q["n_prime"], q["icp_ua"] / 1e3, fc / 1e3, pm, edge,
                                                  "/".join("%.0f" % x for x in pn), j * 1e15, verdict))
    if not out:
        bad.append("no plan")
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        json.dump(dict(fitted=FITTED, f_vco_hz=fv, kvco_hz_per_v=kvco(fv), cases=out, ok=not bad), open(a.json, "w"), indent=1)
    if bad:
        raise SystemExit("pll_loop: FAIL: " + "; ".join(bad))
    print("pll_loop: ok")


if __name__ == "__main__":
    main()
