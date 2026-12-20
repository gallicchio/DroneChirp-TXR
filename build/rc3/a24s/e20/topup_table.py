#!/usr/bin/env python3
"""topup_table.py NAME... (E20b; system python): every exposed pad's count before and after the top-up (out/topup/
audit_before_NAME.txt, audit_after_NAME.txt, epaudit's lines), the clock and RF parts first"""
import re, sys, os
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", os.environ.get("TOPUP_OUT", "topup"))
CLK = [("ADCLK944", ("U103", "U1401")), ("LMK1D1204", ("U104",)), ("NB7V52M", ("U1403", "U201", "U301", "U710", "U810")),
       ("ADL5904", ("U1404", "U203", "U303", "U1405"))]
RX = re.compile(r"^\s+(SHORT|RULE|OK|EXEMPT)\s+(\S+)\s+(.{22})\s+(\S+) x (\S+)\s+vias\s+(\d+) /\s+(\d+) \(rule (\d+);.*pad (\S+) \(([\d.]+), ([\d.]+)\)")
def load(p):
    out = {}
    for line in open(p):
        m = RX.match(line)
        if m:
            st, ref, val, w, h, n, t, rule, num, x, y = m.groups()
            out[(ref, num, x, y)] = (st, int(n), int(t), int(rule), val.strip())
    return out
for name in sys.argv[1:]:
    a, b = load(os.path.join(D, "audit_before_%s.txt" % name)), load(os.path.join(D, "audit_after_%s.txt" % name))
    print("== %s: %d exposed pads; vias %d -> %d; at the rule (OK / RULE / EXEMPT) %d -> %d" % (
        name, len(a), sum(v[1] for v in a.values()), sum(v[1] for v in b.values()),
        sum(1 for v in a.values() if v[0] != "SHORT"), sum(1 for v in b.values() if v[0] != "SHORT")))
    seen = set()
    print("   clock and RF parts:")
    for part, refs in CLK:
        for r in refs:
            for k in sorted(k for k in a if k[0] == r):
                seen.add(k)
                print("     %-9s %-6s %2d -> %2d (rule %d)  %s -> %s" % (part, r, a[k][1], b[k][1], a[k][3], a[k][0], b[k][0]))
    print("   the others that changed or are short:")
    for k in sorted(a):
        if k in seen:
            continue
        if a[k][1] != b[k][1] or b[k][0] == "SHORT":
            print("     %-9s %-6s %2d -> %2d (rule %d)  %s -> %s  (%s, %s)" % (a[k][4][:9], k[0], a[k][1], b[k][1], a[k][3], a[k][0], b[k][0], k[2], k[3]))
