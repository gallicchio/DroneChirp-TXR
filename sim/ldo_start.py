#!/usr/bin/env python3
"""ldo_start.py - how each TPS7A94 on this board comes up, from the values in the board file.

    python3 sim/ldo_start.py [--write] [hardware/BOARD.kicad_pcb]       --write: into sim/ldo_start.txt too; exit 1 if a limit is broken

The regulator charges its noise capacitor (NR/SS, 4.7 uF) with 2.1 mA beside its 150 uA, until the divider on FB_PG says "power good";
what is left then comes with R x C alone, 79 to 103 ms (TI SBVS336C, 8.1.7, figures 8-10 and 8-13; the text says "approximately 93 %",
the figure the programmed threshold: the figure is taken here, as the worse of the two).  A threshold set low is a slow last part.

Limits, set on 2026-12-31 before the values were changed:
  the threshold       91 to 96 % of the output, nominal (TI's Table 8-1 uses 85 % at 1.2 V and 95 % above)
  the rise, 10-90 %   0.1 to 20 ms, a monotonic ramp: what the LMK1D1204's sheet asks of its supply (SNAS815, 6.3), here asked of all
  the two in parallel under 12.5 k with 1 % resistors: the full current limit (8.1.6)
  where PG is used    the highest threshold stays under the lowest output, or PG might never come
Tolerances: FB_PG 0.19 to 0.21 V and 100 nA; 1 % resistors; NR/SS current 1 %, its resistor 0.1 %, 2 mV of offset (6.5)."""
import math, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IFAST, IREF, VFB, VLO, VHI, ILEAK = 2.1e-3, 150e-6, 0.200, 0.190, 0.210, 100e-9


def number(s):
    m = re.match(r"([\d.]+)\s*([kMunp]?)", s.replace("µ", "u"))
    return float(m[1]) * {"": 1, "k": 1e3, "M": 1e6, "u": 1e-6, "n": 1e-9, "p": 1e-12}[m[2]]


def board(path):
    """{reference: (value, {pad: net})}"""
    out = {}
    for b in re.split(r'\n\t\(footprint ', open(path, encoding="utf-8").read())[1:]:
        r, v = re.search(r'"Reference" "([^"]+)"', b), re.search(r'"Value" "([^"]*)"', b)
        pads = {}
        for p in re.split(r'\n\t\t\(pad ', b)[1:]:
            n = re.search(r'\(net (?:\d+ )?"([^"]*)"\)', p)
            pads.setdefault(re.match(r'"([^"]*)"', p)[1], n[1] if n else "")
        if r:
            out[r[1]] = (v[1] if v else "", pads)
    return out


def rise(vset, c, r, trip, upto):
    """Seconds from nothing to `upto` volts; the fast current stops at `trip`."""
    t, v = 0.0, 0.0
    for i, top in ((IREF + IFAST, min(trip, upto)), (IREF, upto)):
        if top > v:
            if top >= i * r:
                return math.inf
            t += r * c * math.log((i * r - v) / (i * r - top))
            v = top
    return t


def main():
    args = [a for a in sys.argv[1:] if a != "--write"]
    path = args[0] if args else os.path.join(ROOT, "hardware", os.path.basename(ROOT) + ".kicad_pcb")
    B = board(path)
    on = lambda net, kind: [(ref, v) for ref, (v, p) in B.items() if ref[0] == kind and net in p.values()]
    L, bad = [], 0
    L.append("| Regulator | Output | FB_PG's divider | Fast charge ends at | Its range | Rise, 10 to 90 % | with the lowest threshold | To 95 % | PG used | Verdict |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for ref in sorted(r for r, (v, p) in B.items() if v.startswith("TPS7A94")):
        p = B[ref][1]
        other = lambda part, net: [n for n in B[part][1].values() if n != net][0]
        div = on(p["5"], "R")
        lo = [x for x in div if other(x[0], p["5"]) == "GND"]
        hi = [x for x in div if other(x[0], p["5"]) != "GND"]
        rn, cn = on(p["7"], "R"), on(p["7"], "C")
        assert len(lo) == len(hi) == len(rn) == len(cn) == 1, (ref, lo, hi, rn, cn)
        rt, rb, r, c = number(hi[0][1]), number(lo[0][1]), number(rn[0][1]), number(cn[0][1])
        v = IREF * r
        vmin = v * (1 - 0.011) - 2e-3
        k = rt / rb
        trip, low, high = VFB * (1 + k), VLO * (1 + k * 0.99 / 1.01) - ILEAK * rt, VHI * (1 + k * 1.01 / 0.99) + ILEAK * rt
        t = rise(v, c, r, trip, 0.9 * v) - rise(v, c, r, trip, 0.1 * v)
        tw = rise(v, c, r, low, 0.9 * v) - rise(v, c, r, low, 0.1 * v)
        used = not p.get("4", "").startswith("unconnected-") and p.get("4", "") != ""
        why = []
        if not 0.91 <= trip / v <= 0.96:
            why.append("threshold")
        if not 1e-4 <= t <= 20e-3:
            why.append("rise")
        if 1.01 * rt * rb / (rt + rb) >= 12.5e3:
            why.append("current limit")
        if used and high >= vmin:
            why.append("PG may not come")
        bad += bool(why)
        L.append("| %s | %.3f V, `%s` | %s %s over %s %s | %.1f %% | %.1f to %.1f %% | %.1f ms | %.1f ms | %.0f ms | %s | %s |" % (
            ref, v, p["8"].split("/")[-1], hi[0][0], hi[0][1], lo[0][0], lo[0][1], 100 * trip / v, 100 * low / v, 100 * high / v, 1e3 * t, 1e3 * tw,
            1e3 * rise(v, c, r, trip, 0.95 * v), "yes" if used else "no", "ok" if not why else "**" + ", ".join(why) + "**"))
    L.append("")
    L.append("ldo_start: %s (%d of %d regulators outside a limit)" % ("PASS" if not bad else "FAIL", bad, len(L) - 3))
    print("\n".join(L))
    if "--write" in sys.argv:
        open(os.path.join(ROOT, "sim", "ldo_start.txt"), "w").write("\n".join(L) + "\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
