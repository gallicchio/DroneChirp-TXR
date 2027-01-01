#!/usr/bin/env python3
"""Bring one footprint's words in the board file into step with the schematic: Value, LCSC, MPN, description, and each pad's pin name.

    python3 gen/pcb_part_fields.py U1001 [--write]

For a part whose type changed while its footprint, its nets and its place did not (2026-12-29: the 85F in place of the 45F, whose balls
have other pad names).  A text edit: it refuses if a pad's net differs from the netlist's (hardware/checks/netlist.net, made by
tools/sch_check.py), and it touches nothing but those words, so no copper can move."""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tools"), os.path.join(ROOT, "gen")]
import board_info as BI
import fields_in_step as FS

ref, write = sys.argv[1], "--write" in sys.argv
net = open(os.path.join(ROOT, "hardware", "checks", "netlist.net"), encoding="utf-8").read()
comp = re.search(r'\(comp\s*\(ref "%s"\)(.*?)(?=\(comp\s*\(ref|\(libparts)' % ref, net, re.S).group(1)
want = dict(Value=re.search(r'\(value "([^"]*)"\)', comp).group(1))
for k in ("LCSC", "MPN"):
    m = re.search(r'\(property\s*\(name "%s"\)\s*\(value "([^"]*)"\)|\(field\s*\(name "%s"\)\s*"([^"]*)"\)' % (k, k), comp)
    want[k] = (m.group(1) or m.group(2)) if m else None
pins = {}
for m in re.finditer(r'\(net\s*\(code "?\d+"?\)\s*\(name "([^"]*)"\)(.*?)(?=\(net\s*\(code|\Z)', net, re.S):
    for n in re.finditer(r'\(node\s*\(ref "%s"\)\s*\(pin "([^"]*)"\)(?:\s*\(pinfunction "([^"]*)"\))?(?:\s*\(pintype "([^"]*)"\))?' % ref, m.group(2)):
        pins[n.group(1)] = (m.group(1), n.group(2), n.group(3))
path = os.path.join(ROOT, BI.PCB)
text = open(path, encoding="utf-8").read()
at = [(a, z) for a, z in FS.blocks(text, "footprint") if FS.prop(text[a:z], "Reference") == ref]
assert len(at) == 1 and pins, (ref, len(at), len(pins))
a, z = at[0]
old = text[a:z]
new = FS.edit(old, want)
out, last, changed, bad = [], 0, 0, []
for m in re.finditer(r'\n([\t ]*)\(pad "([^"]*)"', new):
    i = m.start(2) - 6
    d, j = 0, new.index("(", m.start())
    s = j
    while True:
        d += {"(": 1, ")": -1}.get(new[j], 0)
        j += 1
        if not d:
            break
    pad = new[s:j]
    if m.group(2) not in pins:
        bad.append((m.group(2), "not in the netlist"))
        continue
    n, fn, ty = pins[m.group(2)]
    have = re.search(r'\(net (?:\d+ )?"([^"]*)"\)', pad)
    if (have.group(1) if have else "") != n and not (n.startswith("unconnected-(") and (not have or have.group(1).startswith("unconnected-("))):
        bad.append((m.group(2), have and have.group(1), n))
    p2 = pad
    if have and have.group(1) != n:
        p2 = p2.replace('"%s"' % have.group(1), '"%s"' % n)
    for word, v in (("pinfunction", fn), ("pintype", ty)):
        if v is not None:
            p2 = re.sub(r'(\(%s ")[^"]*(")' % word, lambda q: q.group(1) + v + q.group(2), p2)
    changed += p2 != pad
    out += [new[last:s], p2]
    last = j
new = "".join(out) + new[last:]
print(f"{ref}: {want}; {changed} pads renamed; {len(bad)} pads whose net differs", bad[:5])
if bad:
    sys.exit(1)
if write:
    open(path, "w", encoding="utf-8").write(text[:a] + new + text[z:])
