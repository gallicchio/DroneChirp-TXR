#!/usr/bin/env python3
"""Draw the schematic: a root sheet that is the block diagram, and the sheets.

    python3 gen/schematic.py        writes hardware/DroneChirp-TXR.kicad_sch and the sheets

The sheets meet on the root through hierarchical sheet pins.  The control sheet (connector, power, pMCU) sits
in the middle: its left pins face the signal sheet's right pins, its right pins face the heater sheet's left
pins, in the same order, so every wire on the root is one straight horizontal line.  Power nets are global flags.
"""
import os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
import kisch
from parts import LIB
import board_info as BI
import sch_util as U
import sch_signal
import sch_control
import sch_heat
import sch_bands
import sch_gnss

HW = BI.HW


def company():
    return BI.AUTHORS


def sheet_pins(s):
    """The hierarchical labels a drawn sheet carries: [(name, shape)], each name once, in drawing order."""
    seen, out = set(), []
    for (x, y, name, kind) in s.labelpts:
        if kind == "hlabel" and name not in seen:
            seen.add(name)
            out.append(name)
    return out


SHEETS = [
    ("Signal: clock, retiming, output chains", "signal.kicad_sch", "A1", sch_signal.build),
    ("Control: connector, power, pMCU", "control.kicad_sch", "A1", sch_control.build),
    ("Heaters and sensors", "heat.kicad_sch", "A2", sch_heat.build),
    ("Bands: the four-band filter banks and their switches", "bands.kicad_sch", "A0", sch_bands.build),
    ("GNSS: front ends, samplers, RX muxes", "gnss.kicad_sch", "A0", sch_gnss.build),
]


def draw():
    """Draw the sheets, then the root: the signal sheet's box on the left, the control sheet's in the middle, the
    heater sheet's on the right; each net that crosses sheets is one straight wire between facing pins."""
    kisch.SYMS.load_library(os.path.join(HW, "lib", LIB + ".kicad_sym"), LIB)
    root = kisch.Sch(BI.NAME, BI.NAME + ".kicad_sch", paper="A3", title=BI.TITLE, rev=BI.REV, date=BI.DATE,
                     company=company(), comments=["Made by gen/schematic.py from gen/parts.py and the sim/ scripts", BI.LICENCE, "https://" + BI.URL])
    root.text(17.78, 21.59, "%s: %s" % (BI.TITLE, BI.TAGLINE), size=3.0, bold=True)
    sheets = []
    for i, (name, fn, paper, build) in enumerate(SHEETS):
        s = kisch.Sch(BI.NAME, fn, paper=paper, title="%s: %s" % (BI.TITLE, name.lower()), rev=BI.REV, date=BI.DATE,
                      company=company(), comments=["Made by gen/%s.py" % build.__module__, BI.LICENCE, "https://" + BI.URL],
                      root=root.uuid, sheet_box_uuid=kisch.uuid_for(BI.NAME, "sheetbox", fn))
        build(s)
        for line in U.flush_notes(s):
            print(line)
        sheets.append(s)
    sig, ctl, heat, bands, gn = sheets
    ps, pc, ph, pb, pg = sheet_pins(sig), sheet_pins(ctl), sheet_pins(heat), sheet_pins(bands), sheet_pins(gn)
    left = [n for n in ps if n in pc]
    right = [n for n in ph if n in pc]
    down_ = [n for n in ps if n in pb]                      # signal -> bands: the banks' ins and outs
    across = [n for n in pb if n in pc]                     # bands -> control: the band selects
    every = set(ps) | set(pc) | set(ph) | set(pb) | set(pg)
    orphans = sorted(n for n in every if sum(n in p for p in (ps, pc, ph, pb, pg)) != 2)
    if orphans:
        raise SystemExit("hierarchical labels not on exactly two sheets: %s" % orphans)
    top = 50.8
    h_sig = 2.54 * (len(left) + 2)
    h_heat = 2.54 * (len(right) + 2)
    xs, xc, xh, w = 40.64, 180.34, 320.04, 60.96
    yb = top + h_sig + 20.32                                # the band sheet's box, under the signal sheet's
    h_bands = 2.54 * (len(across) + 2)
    h_ctl = max(2.54 * (max(len(left), len(right)) + 2), yb + h_bands - top)
    shp = lambda s, n: s.hshapes.get(n, "bidirectional")
    g_sig = [n for n in pg if n in ps]                      # signal <-> GNSS: the samplers' clocks, the injection, the loopback taps
    g_ctl = [n for n in pg if n in pc]                      # control <-> GNSS: RX0/RX1, S_RX_SEL, S_GNSS_EN, the F9P's PPS, ISNS_GNSS
    h_sig = max(h_sig, 2.54 * (len(g_sig) + 2))
    root.sheet(xs, top, w, h_sig, SHEETS[0][0], SHEETS[0][1], 2,
               pins=[(n, shp(sig, n), "r", 2.54 * (k + 1)) for k, n in enumerate(left)] +
                    [(n, shp(sig, n), "b", 5.08 * (k + 1)) for k, n in enumerate(down_)] +
                    [(n, shp(sig, n), "l", 2.54 * (k + 1)) for k, n in enumerate(g_sig)])
    for k, n in enumerate(g_sig):
        root.wire(xs, top + 2.54 * (k + 1), xs - 7.62, top + 2.54 * (k + 1))
        root.label(xs - 7.62, top + 2.54 * (k + 1), n, justify="right bottom", size=1.0)
    y_gc = 2.54 * (len(right) + 3)                          # the control sheet's GNSS pins: its right edge, below the heater nets
    h_ctl = max(h_ctl, y_gc + 2.54 * (len(g_ctl) + 1))
    root.sheet(xc, top, w, h_ctl, SHEETS[1][0], SHEETS[1][1], 3,
               pins=[(n, shp(ctl, n), "l", 2.54 * (k + 1)) for k, n in enumerate(left)] +
                    [(n, shp(ctl, n), "l", yb - top + 2.54 * (k + 1)) for k, n in enumerate(across)] +
                    [(n, shp(ctl, n), "r", 2.54 * (k + 1)) for k, n in enumerate(right)] +
                    [(n, shp(ctl, n), "r", y_gc + 2.54 * k) for k, n in enumerate(g_ctl)])
    for k, n in enumerate(g_ctl):
        root.wire(xc + w, top + y_gc + 2.54 * k, xc + w + 7.62, top + y_gc + 2.54 * k)
        root.label(xc + w + 7.62, top + y_gc + 2.54 * k, n, size=1.0)
    root.sheet(xh, top, w, h_heat, SHEETS[2][0], SHEETS[2][1], 4, pins=[(n, shp(heat, n), "l", 2.54 * (k + 1)) for k, n in enumerate(right)])
    root.sheet(xs, yb, w, h_bands, SHEETS[3][0], SHEETS[3][1], 5,
               pins=[(n, shp(bands, n), "t", 5.08 * (k + 1)) for k, n in enumerate(down_)] +
                    [(n, shp(bands, n), "r", 2.54 * (k + 1)) for k, n in enumerate(across)])
    for k, n in enumerate(left):
        root.wire(xs + w, top + 2.54 * (k + 1), xc, top + 2.54 * (k + 1))
    for k, n in enumerate(right):
        root.wire(xc + w, top + 2.54 * (k + 1), xh, top + 2.54 * (k + 1))
    for k, n in enumerate(down_):
        root.wire(xs + 5.08 * (k + 1), top + h_sig, xs + 5.08 * (k + 1), yb)
    for k, n in enumerate(across):
        root.wire(xs + w, yb + 2.54 * (k + 1), xc, yb + 2.54 * (k + 1))
    # the GNSS sheet under the heater sheet: every pin a short wire and a root label of its net's name, and the same
    # label on a short wire at the signal or control sheet's own pin for it (left, at the signal sheet's left edge;
    # the control sheet's right edge below the heater nets)
    yg = top + h_heat + 20.32
    h_g = 2.54 * (len(pg) + 2)
    root.sheet(xh, yg, w, h_g, SHEETS[4][0], SHEETS[4][1], 6, pins=[(n, shp(gn, n), "l", 2.54 * (k + 1)) for k, n in enumerate(pg)])
    for k, n in enumerate(pg):
        root.wire(xh, yg + 2.54 * (k + 1), xh - 7.62, yg + 2.54 * (k + 1))
        root.label(xh - 7.62, yg + 2.54 * (k + 1), n, justify="right bottom", size=1.0)
    root.text(xs, yb + h_bands + 12, "The pod in four sheets: the signal path (clock, flip-flops, stubs, detectors, "
              "attenuators, jacks), the band sheet (each channel's four filters between two switches), the control sheet "
              "(the SYZYGY connector, power, the pMCU) and the regulated zone's heaters and sensors.", size=1.5)
    return root, sheets


def main():
    root, sheets = draw()
    import json
    os.makedirs(os.path.join(HW, "checks"), exist_ok=True)
    json.dump(dict(sorted(U.ROLES.items())), open(os.path.join(HW, "checks", "roles.json"), "w"), indent=1)
    bad = 0
    for s in [root] + sheets:
        touches, nets, over = s.touches(), s.nets(), s.overlaps()
        out = s.save(HW, is_root=(s is root))
        print("%-28s %3d accidental touches, %3d net problems, %3d overlaps"
              % (os.path.relpath(out, ROOT), len(touches), len(nets), len(over)))
        for m in (touches + nets + over)[:80]:
            g = re.search(r"wire \(([-\d.]+),([-\d.]+)\)-\(([-\d.]+),([-\d.]+)\)", m)
            origin = ""
            if g:
                key = tuple(round(float(v), 1) for v in g.groups())
                for k, v in U.WIRE_ORIGIN.items():
                    if all(abs(a - b) < 0.11 for a, b in zip(k, key)):
                        origin = "   <- " + v
                        break
            print("    ", m + origin)
        bad += len(touches) + len(nets) + len(over)
    return 1 if bad else 0


if __name__ == "__main__":
    try:
        rc = main()
    except SystemExit:
        raise
    except Exception:
        import traceback
        traceback.print_exc()
        rc = 2
    sys.exit(rc)
