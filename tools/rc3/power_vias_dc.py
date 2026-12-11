#!/usr/bin/env python3
"""power_vias_dc.py CHECKS_JSON DC_JSON [PI_JSON] - checks.py's power_vias items, each judged by sim/pi/dc.py's solved
via current (the coordinator, 2026-12-10; DECISIONS: "power_vias' current clause by dc.py's solved current").

checks.py's current clause, "trunk at X A against Y", is a proxy: the rail's whole current (sim/pi/cases_pod.py)
shared among the net's vias within 1.5 mm.  dc.py solves the copper network and gives each via's barrel current
(its JSON's rails[].via_currents, since 2026-12-10; heaters[].via_currents since 2026-12-11, each heater link solved
pad to pad at its string's design current, sim/pi/cases_pod.py).  This tool replaces the proxy by that figure:
  - a "trunk at" reason is cleared when dc.py's current for the via is at most VIA_AMPS x drill / 0.30 (checks.py's own
    limit, 1.0 A a 0.30 mm drill), and kept with dc.py's figure when it is over;
  - a via dc.py does not model (its rail has no case, or the via is off the case's copper) keeps its reason ("no dc
    figure");
  - the rule's other clauses are current clauses too (checks.py: a lone via "carries the current alone"; LONE_GATED
    is "the highest currents"; TRUNK_VIA's size is for the current): an item whose via carries at most HALF its drill's
    limit by dc.py (a 2x margin for the case's assumptions: sink pads, the PTC's assumed resistance) and is OTHER_VIA
    (0.45/0.25) or larger passes whole;
  - a via under OTHER_VIA keeps that reason (a fabrication floor, not a current clause).
Frames: checks.json is in board mm (the outline's corner at 0, 0); dc.py's JSON is in extract.py's frame (KiCad's page
mm).  The offset is the extract's outline corner (PI_JSON, default build/pi/pod_TAG.json beside DC_JSON).
Prints one line per item and a last line: "power_vias by dc.py: N of M items left (K cleared by the solved current)".
Exit 0 when none is left, 1 otherwise."""
import json
import math
import os
import re
import sys

VIA_AMPS = 1.0           # (checks.py's VIA_AMPS: a 0.30 mm drill's barrel)
OTHER_VIA = (0.45, 0.25)  # (checks.py's OTHER_VIA)


def main():
    a = sys.argv[1:]
    if len(a) < 2:
        sys.exit(__doc__)
    chk, dcj = json.load(open(a[0])), json.load(open(a[1]))
    pij = a[2] if len(a) > 2 else re.sub(r"/dc_pod_([^/]*)\.json$", r"/pod_\1.json", a[1])
    pts = [p for ring in json.load(open(pij))["outline"] for poly in ring for p in poly]
    ox, oy = min(p[0] for p in pts), min(p[1] for p in pts)
    vias = {}
    for r in dcj["rails"] + dcj.get("heaters", []):     # (2026-12-11) heater links too: each at its string's current
        for v in r.get("via_currents", []):
            vias.setdefault(v["net"], []).append((v["at"][0] - ox, v["at"][1] - oy, v["drill_mm"], v["amps"]))
    tol = dcj.get("h_mm", 0.1) * 0.75            # (dc.py snaps a via to its grid's cell: half a diagonal and a margin)
    rule = [x for x in chk["rules"] if x["name"] == "power_vias"][0]
    left, cleared = 0, 0
    for it in rule["items"]:
        x, y = it["at"]
        net = it["net"]
        drill = float(it["size"].split("/")[1])
        lim = VIA_AMPS * drill / 0.30
        near = [v for v in vias.get(net, []) if math.hypot(v[0] - x, v[1] - y) < tol]
        amps = max((v[3] for v in near), default=None)
        keep = []
        size_ok = float(it["size"].split("/")[0]) >= OTHER_VIA[0] - 1e-6 and drill >= OTHER_VIA[1] - 1e-6
        if amps is not None and amps <= 0.5 * lim + 1e-9 and size_ok:
            cleared += 1
            print("%-5s %-12s (%6.2f, %6.2f) %s  dc %.3f A of %.2f: cleared, at most half its limit (%s)" % (
                "ok", net[:12], x, y, it["size"], amps, lim, "; ".join(it["why"])))
            continue
        for w in it["why"]:
            if w.startswith("trunk at"):
                if amps is None:
                    keep.append(w + " (no dc figure)")
                elif amps > lim + 1e-9:
                    keep.append("%s (dc.py %.3f A)" % (w, amps))
                continue
            keep.append(w)
        if not keep:
            cleared += 1
        left += bool(keep)
        print("%-5s %-12s (%6.2f, %6.2f) %s  dc %s A of %.2f: %s" % (
            "LEFT" if keep else "ok", net[:12], x, y, it["size"], "%.3f" % amps if amps is not None else "-", lim,
            "; ".join(keep) if keep else "cleared (%s)" % "; ".join(it["why"])))
    print("power_vias by dc.py: %d of %d items left (%d cleared by the solved current)" % (
        left, len(rule["items"]), cleared))
    sys.exit(1 if left else 0)


if __name__ == "__main__":
    main()
