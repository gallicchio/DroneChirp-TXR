#!/usr/bin/env python3
"""netlist_fresh.py - is hardware/checks/netlist.net the schematic's own netlist, now?

    python3 tools/netlist_fresh.py          (about ten seconds; writes nothing in hardware/)

tools/net_check.py, tools/pin_audit.py and the simulations read that file, not the sheets.  tools/sch_check.py exports it, but
an edit of the sheets that is not followed by sch_check leaves it behind.  From 2026-12-24 to 2026-12-29 the pod's file was 90 minutes
older than its sheets: the pin audit passed on the TCA4307 and had no table at all for the TCA9511A that was ordered.

This exports the netlist again into a scratch folder and compares the two as tools/netlist_same.py does: every component with its
value, part number and fields, every net with its pins.  Exit 1 if they differ.  A release gate (mfg/make_release.py).
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "gen")]
import board_info as BI
import kienv
import netlist_same as NS


def main():
    kept = os.path.join(BI.CHECKS, "netlist.net")
    with tempfile.TemporaryDirectory() as d:
        new = os.path.join(d, "netlist.net")
        kienv.run_cli(["sch", "export", "netlist", "--format", "kicadsexpr", "-o", new, BI.SCH])
        now = NS.canon(open(new, encoding="utf-8").read())
    old = NS.canon(open(kept, encoding="utf-8").read())
    d = NS.diff(old, now)
    for m in d[:40]:
        print("   " + m[:300])
    print("netlist_fresh: %s, %d components and %d nets: %s" % (os.path.relpath(kept, ROOT), len(now[0]), len(now[1]),
          "the schematic's own" if not d else "NOT THE SCHEMATIC'S, %d differences: run tools/sch_check.py, then the audits again" % len(d)))
    return 1 if d or not now[0] else 0


if __name__ == "__main__":
    sys.exit(main())
