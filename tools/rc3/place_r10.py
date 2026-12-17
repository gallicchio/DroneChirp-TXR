#!/usr/bin/env python3
"""place_r10.py LINE IN.json OUT.json -- (pod agent 24, 2026-12-11; RC3 netlist revision 10, the on-board GNSS
splitters) a closed line's placement (LINE 9e or 9f, IN its placement file, e.g. tools/rc3/placement_rc3_9e.json) made
revision 10's:
  - the 76 new parts (each lane's splitter, antenna bias and UBLOX jack) at gen/rc3_split.place's rows;
  - D701/D801 (ESD103 since revision 10) at their new spots by the jack's south-going line;
  - the parts the UBLOX jacks displace: U508 + C513 (lane 0), U505 + C510 (lane 1), the heater string's R543 and R544;
  - 9e only: Q501 and C836 to placement 9f's rows (gen/rc3_split.Q501_9F; the coordinator, 2026-12-11: revision 10
    is drawn on 9f's Q501 site on both lines; 9e's J803 would land on Q501's tab).
Refuses a part of the revision-10 netlist with no row, a row with no part, and (tools/rc3/place_holes.py, as
place_moves.py) any new or moved part too near a hole.  Prints every row it writes."""
import json, os, re, subprocess, sys, tempfile
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(M, "tools"), os.path.join(M, "gen")]
import kienv                                # noqa: E402
import rc3_split as S                       # noqa: E402

line, src, dst = sys.argv[1:4]
if line not in ("9e", "9f"):
    raise SystemExit("place_r10: LINE is 9e or 9f, not %s" % line)
hw = os.path.join(M, "build", "rc3", "frozen_hw_rc3_10")
d = json.load(open(src))
P = d["place"]
rows = {}
for lane in (0, 1):
    rows.update(S.place(lane))
if line == "9e":
    # (2026-12-12) Q501 and C836 only, at gen/rc3_split.Q501_9F's rows (the rows place_r10 checks a 9f placement
    # against): moves_9f.json has since taken 9f's own later moves (agent 23's g10.2b1: R395 0.10 mm east), which are
    # not the 9e line's
    for q, row in S.Q501_9F.items():
        rows[q] = [row[0], row[1], float(row[2]), row[3]]
elif any(abs(P[q][i] - v) > 1e-6 for q, row in S.Q501_9F.items() for i, v in enumerate(row[:3])):
    raise SystemExit("place_r10: %s is not a 9f placement (Q501/C836 off 9f's rows)" % src)
net = open(os.path.join(hw, "checks", "netlist.net")).read()
refs = set(re.findall(r'\(comp\s*\(ref "([^"]+)"\)', net))
changed = []
for ref, v in sorted(rows.items()):
    if ref not in refs:
        raise SystemExit("place_r10: %s is not in the revision-10 netlist" % ref)
    old = P.get(ref)
    v = [round(float(v[0]), 4), round(float(v[1]), 4), float(v[2]), v[3]]
    if old != v:
        P[ref] = v
        changed.append(ref)
        print("  %-6s %s -> (%.3f, %.3f, %g, %s)" % (ref, "new" if old is None else "(%.3f, %.3f, %g, %s)" % tuple(old),
                                                     v[0], v[1], v[2], v[3]))
missing = sorted(refs - set(P))
extra = sorted(set(P) - refs)
if missing or extra:
    raise SystemExit("place_r10: parts with no row %s; rows with no part %s" % (missing, extra))
d["_moves"] = "tools/rc3/place_r10.py %s: RC3 netlist revision 10's splitters (gen/rc3_split) on %s; %d rows new or " \
              "moved: %s" % (line, src, len(changed), " ".join(changed))
with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
    json.dump(d, f, indent=1)
try:
    r = subprocess.run(kienv.python() + [os.path.join(M, "tools", "rc3", "place_holes.py"), f.name, hw, ",".join(changed)],
                       capture_output=True, text=True)
finally:
    os.unlink(f.name)
for ln in r.stdout.splitlines():
    if ln.strip():
        print(ln)
if r.returncode != 0:
    if r.returncode != 1:
        sys.stderr.write(r.stderr[-2000:])
    raise SystemExit("place_r10: REFUSED, a new or moved part too near a hole (or the hole check failed); %s not written" % dst)
json.dump(d, open(dst, "w"), indent=1)
print("place_r10: %d rows new or moved -> %s" % (len(changed), dst))
