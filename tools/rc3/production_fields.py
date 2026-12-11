#!/usr/bin/env python3
"""production_fields.py BOARD NETLIST OUT -- (the coordinator, 2026-12-10) the netlist's "Production" field (DNP on the
MMCX test jacks, gen/sch_util.PRODUCTION_DNP) put on each footprint that lacks it, hidden on its side's Fab layer, as
gen/board.py now writes it in a build.  Boards routed before that change otherwise fail KiCad's schematic parity
(footprint_symbol_field_mismatch "Missing symbol field 'Production'": 9 items on dry_zv93).  Nothing else changes.
KiCad's Python (re-execs itself)."""
import os, re, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(HERE)]
if "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:]))
sys.argv.remove("--inside")
import pcbnew                                   # noqa: E402

src, netlist, out = sys.argv[1:4]
want = {}
txt = open(netlist).read()
for comp in re.split(r"\(comp\b", txt)[1:]:
    r = re.search(r'\(ref "([^"]+)"\)', comp)
    m = re.search(r'\(field\s*\(name "Production"\)\s*"([^"]*)"\)', comp)
    if not r:
        continue
    ref = r.group(1)
    if m:
        want[ref] = m.group(1)
b = pcbnew.LoadBoard(src)
n = 0
for fp in b.GetFootprints():
    v = want.get(fp.GetReference())
    if v is None:
        continue
    f = fp.GetField("Production") if hasattr(fp, "GetField") else fp.GetFieldByName("Production")
    if f is not None and f.GetText() == v:
        continue
    fp.SetField("Production", v)
    f = fp.GetField("Production") if hasattr(fp, "GetField") else fp.GetFieldByName("Production")
    f.SetVisible(False)
    f.SetLayer(pcbnew.B_Fab if fp.IsFlipped() else pcbnew.F_Fab)
    n += 1
    print("  %s: Production = %s" % (fp.GetReference(), v))
b.Save(out)
print("production_fields: %d footprints given the field (%d in the netlist) -> %s" % (n, len(want), out))
