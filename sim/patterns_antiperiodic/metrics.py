#!/usr/bin/env python3
"""sim/patterns_antiperiodic/metrics.py - the candidates' metrics beside the shipped 5 Gb/s row patterns', by one code.

For every candidate in this folder and for sim/patterns_edge/<row>_5.txt:
- pattern_gen.measure(): the function behind the stored metrics of the shipped patterns (build/pattern_gen.json,
  'best' -> 'filter_weighted').  A candidate is measured with lines=2, on the odd lines, the only ones it has;
- the cost J and its three parts with the row's shipped weights, by pattern_gen.cost_parts();
- the first-order duty-cycle term, from the edges themselves (dcd() below, no code shared with the designer);
- how many harmonics of the 62.5 MHz clock in the row's band sit on a line of the pattern (and on a used one: a
  line inside a GNSS notch is a line of the pattern too, but none of its power is wanted there);
- for a candidate: how many of its M paired flips would lower J (0: a local minimum of the search's own moves).
Where a build/pattern_gen.json is at hand (this repository's or the sister's), the shipped patterns' fresh numbers
are compared with it: that is the check that measure() still gives what it gave.

    ~/.local/micromamba/envs/em/bin/python sim/patterns_antiperiodic/metrics.py            # print, write metrics.json
    ... --check                                   # recompute and compare with metrics.json: exit 1 if they differ
"""
import hashlib
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D                                          # noqa: E402

PG = D.PG
OUT = os.path.join(HERE, "metrics.json")
# name -> (row, bits, how it was made).  Made on 2026-12-28 by the audit's designer, of which design.py is the port
# (docs/audit_2026-12-28/onebit/pattern_opt.py --anti --start ap; results/opt_anti_<row>_<bits>.json there).
CANDIDATES = {
    "A_5_anti16000": ("A", 16000, dict(seed=1, seconds=52.0, kicks=821)),
    "B_5_anti16000": ("B", 16000, dict(seed=1, seconds=52.0, kicks=782)),
    "C_5_anti16000": ("C", 16000, dict(seed=1, seconds=52.0, kicks=768)),
    "D_5_anti16000": ("D", 16000, dict(seed=1, seconds=52.0, kicks=974)),
    "D_5_anti8000": ("D", 8000, dict(seed=1, seconds=40.0, kicks=1789)),
}
SHIPPED = {"A_5": "A", "B_5": "B", "C_5": "C", "D_5": "D"}
TOL = 1e-9


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def dcd(x, kb, f, delta=1e-12):
    """One-bit NRZ whose rising edges come delta/2 late and falling edges delta/2 early (a duty-cycle error of delta).
    An edge at bit boundary n has the step d[n] = x[n] - x[n-1]; a line of the waveform is, up to a factor common to
    both cases, Y_k = sum_n d[n] exp(-2 pi i k n / N), each term turned by -+ pi f delta.  Returns, over the used
    lines kb: (rms of |Y'/Y - 1|, rms of |Y'/Y - cos(pi f delta)|).  The first is all of the change; the second is
    what depends on the pattern (cos(pi f delta) is the same smooth factor for every pattern)."""
    d = x - np.roll(x, 1)
    phi = np.pi * f * delta
    Y = np.fft.fft(d)[kb]
    Yr = np.fft.fft(np.where(d > 0, d, 0.0))[kb]
    Yf = np.fft.fft(np.where(d < 0, d, 0.0))[kb]
    r = (Yr * np.exp(-1j * phi) + Yf * np.exp(1j * phi)) / Y
    return float(np.sqrt(np.mean(np.abs(r - 1) ** 2))), float(np.sqrt(np.mean(np.abs(r - np.cos(phi)) ** 2)))


def clock_lines(n, kb, lo, hi, anti, fb=D.FB):
    """(harmonics of 62.5 MHz in the row's band, how many sit on a line the pattern has, how many on a used line).
    A line the pattern has: any multiple of fb / n, for [q, -q] any odd one.  Used: in band and outside the notches."""
    used = set(int(k) for k in kb)
    h = np.arange(1, int(hi // D.CLOCK_HZ) + 1)
    h = h[(h * D.CLOCK_HZ >= lo) & (h * D.CLOCK_HZ <= hi)]
    k = h * D.CLOCK_HZ * n / fb
    grid = [int(round(v)) for v in k if abs(v - round(v)) < 1e-9 and (not anti or int(round(v)) % 2 == 1)]
    return int(len(h)), int(len(grid)), int(len([v for v in grid if v in used]))


def one(path, band, anti):
    x = D.load_bits(path)
    n = len(x)
    lo, hi, _ = PG.BANDS[band]
    lam_n, lam_o = D.WEIGHTS[band]
    m = PG.measure(x, band, D.FB, lines=2 if anti else 1)
    m = {k: v for k, v in m.items() if not k.startswith("_")}
    if anti:
        P = D.Search(band, n)
        S, parts = P.S, P.parts(x)
    else:
        S = PG.setup(band, D.FB, n)
        parts = tuple(float(v) for v in PG.cost_parts(x, S, lam_o, lam_n))
    kb = S["kb"]
    step = D.FB / n * (2 if anti else 1)
    d_all, d_pat = dcd(x, kb, S["f"][kb])
    nh, ngrid, non = clock_lines(n, kb, lo, hi, anti)
    out = dict(file=os.path.relpath(path, D.ROOT), sha256=sha(path), row=band, bits=n, period_us=n / D.FB * 1e6,
               first_line_khz=D.FB / n / 1e3, line_spacing_khz=step / 1e3, alias_us=1e6 / step, used_lines=int(len(kb)),
               mean_bit=float(x.mean()), lambda_n=lam_n, lambda_o=lam_o, J=float(sum(parts)), inv_eff=parts[0],
               notch_term=parts[1], oob_term=parts[2], measure=m, duty_cycle_1ps_rms=d_all,
               duty_cycle_1ps_pattern_part_rms=d_pat, clock_harmonics_in_band=nh, clock_harmonics_on_lines=ngrid,
               clock_harmonics_on_used_lines=non)
    if anti:
        out["antiperiodic"] = D.is_antiperiodic(x)
        out["improving_moves"], out["largest_gain"] = D.improving_moves(P, x)
    return out


def compute():
    curves = D.find_curves()
    res = dict(readme="sim/patterns_antiperiodic/metrics.py; 'measure' is sim/pattern_gen.py measure(), with lines=2 "
                      "for the candidates; J with the row's shipped weights",
               fb_gbps=D.FB / 1e9, curves_sha256=sha(curves), candidates={}, shipped={})
    for name, (band, bits, made) in CANDIDATES.items():
        r = one(os.path.join(HERE, name + ".txt"), band, True)
        assert r["bits"] == bits, (name, r["bits"])
        r["made"] = made
        res["candidates"][name] = r
    for name, band in SHIPPED.items():
        res["shipped"][name] = one(os.path.join(D.SIM, "patterns_edge", name + ".txt"), band, False)
    return res


def differences(a, b, path=""):
    """Where two results differ by more than TOL (relative, or absolute under 1): a list of strings."""
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                out.append("%s/%s: in one only" % (path, k))
            else:
                out += differences(a[k], b[k], "%s/%s" % (path, k))
    elif isinstance(a, bool) or isinstance(b, bool) or isinstance(a, str) or a is None or b is None:
        if a != b:
            out.append("%s: %r against %r" % (path, a, b))
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)):
        if abs(a - b) > TOL * max(1.0, abs(a), abs(b)):
            out.append("%s: %r against %r" % (path, a, b))
    elif a != b:
        out.append("%s: %r against %r" % (path, a, b))
    return out


def stored_comparison(res):
    """The shipped patterns' fresh measure() against each build/pattern_gen.json at hand.  A list of
    (file, rows that agree, rows that differ): not part of metrics.json, since build/ is not in git."""
    rows = []
    for repo in (os.path.basename(D.ROOT), "DroneChirp-TXR", "DroneChirp-ECP5"):
        p = os.path.join(os.path.dirname(D.ROOT), repo, "build", "pattern_gen.json")
        if any(r[0] == p for r in rows) or not os.path.exists(p):
            continue
        with open(p) as fh:
            best = json.load(fh)["best"]
        same, differ = [], []
        for name, r in res["shipped"].items():
            st = best[name]["filter_weighted"]
            keys = [k for k in r["measure"] if k in st]
            d = differences({k: r["measure"][k] for k in keys}, {k: st[k] for k in keys})
            d += differences(dict(cost=r["J"], lambda_n=r["lambda_n"], lambda_o=r["lambda_o"]),
                             dict(cost=st["cost"], lambda_n=st["lambda_n"], lambda_o=st["lambda_o"]))
            (differ if d else same).append(name)
        rows.append((p, same, differ))
    return rows


def table(res):
    print("%-14s %6s %8s %7s %7s %6s %7s %8s  %-30s %9s %9s %6s %5s" % (
        "pattern", "bits", "J", "eff", "in band", "pp dB", "weakest", "post out", "notches (dB)", "dcd 1 ps", "pattern",
        "clock", "moves"))
    for grp in ("shipped", "candidates"):
        for name, r in res[grp].items():
            m = r["measure"]
            nd = m["notch_db"]
            print("%-14s %6d %8.4f %7.3f %7.3f %6.2f %7.2f %8.1f  %-30s %9.1e %9.1e %2d/%-3d %5s" % (
                name, r["bits"], r["J"], m["effective_fraction"], m["in_band_fraction"], m["ripple_pp_db"],
                m["weakest_db"], m["post_noise_total_db"],
                ("%.1f to %.1f (%d)" % (max(nd.values()), min(nd.values()), len(nd))) if nd else "-",
                r["duty_cycle_1ps_rms"], r["duty_cycle_1ps_pattern_part_rms"], r["clock_harmonics_on_lines"],
                r["clock_harmonics_in_band"], r.get("improving_moves", "")))


if __name__ == "__main__":
    res = compute()
    table(res)
    bad = 0
    for p, same, differ in stored_comparison(res):
        rel = os.path.relpath(p, os.path.dirname(D.ROOT))
        print("stored %s: %d of %d shipped rows agree to %.0e%s" % (rel, len(same), len(same) + len(differ), TOL,
              "" if not differ else "; differ: %s (that file is of other patterns than sim/patterns_edge now holds)"
              % ", ".join(differ)))
    if "--check" in sys.argv:
        with open(OUT) as fh:
            d = differences(json.load(fh), json.loads(json.dumps(res)))
        for line in d:
            print("DIFFERS", line)
        bad = len(d)
        print("metrics.json: %s" % ("FAIL, %d differences" % bad if bad else "the same as a fresh computation"))
    else:
        with open(OUT, "w") as fh:
            json.dump(res, fh, indent=1, sort_keys=True)
            fh.write("\n")
        print("wrote", os.path.relpath(OUT, D.ROOT))
    sys.exit(1 if bad else 0)
