#!/usr/bin/env python3
"""pscmp.py A.json B.json (E7): pair_skew's rows before and after: every pair's skew and legs, and the lane-match row."""
import json, sys
a, b = (json.load(open(p)) for p in sys.argv[1:3])
ra = {p["pair"]: p for p in a["pairs"]}
rb = {p["pair"]: p for p in b["pairs"]}
moved = 0
for k, p in ra.items():
    q = rb.get(k, {})
    s0, s1 = p.get("skew_ps"), q.get("skew_ps")
    same = s0 == s1 and p.get("p_len_mm") == q.get("p_len_mm") and p.get("n_len_mm") == q.get("n_len_mm")
    moved += not same
    if not same:
        print("  MOVED %-50s %s -> %s ps; P %s -> %s; N %s -> %s" % (k[:50], s0, s1, p.get("p_len_mm"), q.get("p_len_mm"),
                                                                 p.get("n_len_mm"), q.get("n_len_mm")))
meas = sum(p.get("skew_ps") is not None for p in ra.values())
print("pairs and sums: %d rows (%d measured, %d not), %d changed in skew or either leg (exact)" % (len(ra), meas, len(ra) - meas, moved))
for la, lb in zip(a.get("lanes", []), b.get("lanes", [])):
    print("lane match: before %s, after %s (limit %.1f ps)" % (
        "%.2f ps" % la["mismatch_ps"] if la.get("mismatch_ps") is not None else "NOT MEASURED: " + la.get("error", "?")[:110],
        "%.2f ps" % lb["mismatch_ps"] if lb.get("mismatch_ps") is not None else "NOT MEASURED: " + lb.get("error", "?")[:110],
        la.get("limit_ps", 5.0)))
