"""timing_cmp.py BATCH_PAIR_SKEW_JSON VAR_PAIR_SKEW_JSON [LABEL] (E15b item 1, pod agent 24, 2026-12-19): the lane-match row
and the pair_skew rows of the timing nets (Q0/Q2 = TX clock lanes 0/1, LOOP0/LOOP1 = loop lines and their loopback + RX
sums, SQ_P/SQ_N = reference squarer, CLK_SM, injection lanes 0/1), variant against the batch's same seed.  Flags a row
that newly FAILs (or errors) and one more than 5 ps worse (|skew|; the lane match by its mismatch).  Exit 1 if any flag."""
import json, sys
ROWS = [("Q0", "TX clock, lane 0"), ("Q2", "TX clock, lane 1"), ("LOOP0", "loop line, lane 0"), ("LOOP1", "loop line, lane 1"),
        ("LB0+RX0", "loopback 0 + RX0"), ("LB1+RX1", "loopback 1 + RX1"), ("SQ", "reference squarer"), ("CLK_SM", "CLK_SM"),
        ("INJ0", "injection, lane 0"), ("INJ1", "injection, lane 1")]
WORSE = 5.0
b = json.load(open(sys.argv[1])); v = json.load(open(sys.argv[2])); lab = sys.argv[3] if len(sys.argv) > 3 else ""
def row(d, pre):
    for r in d["pairs"]:
        if r["pair"].startswith(pre): return r
def st(r):
    if r is None: return "MISSING"
    if r.get("error"): return "ERROR"
    return "PASS" if r.get("pass") else "FAIL"
def desc(r):
    if r is None: return "missing"
    if r.get("error"): return "ERROR " + r["error"][-60:]
    s = "skew %+7.1f" % r["skew_ps"]
    if r.get("p_ps") is not None:
        s += "  P %6.1f N %6.1f ps, vias %s/%s" % (r["p_ps"], r["n_ps"], r.get("p_vias"), r.get("n_vias"))
        inb = (r.get("p_layers") or {}).get("In2.Cu")
        if inb: s += ", P In2 %.1f mm" % inb
    if r.get("unjoined"): s += "  UNJOINED " + " ".join(r["unjoined"])
    return s + "  " + st(r)
flags = 0
print("timing rows %s (variant | batch same seed)" % lab)
for k, pre in ROWS:
    rb, rv = row(b, pre), row(v, pre)
    f = []
    if st(rb) == "PASS" and st(rv) != "PASS": f.append("NEWLY " + st(rv))
    if rb and rv and rb.get("skew_ps") is not None and rv.get("skew_ps") is not None:
        dd = abs(rv["skew_ps"]) - abs(rb["skew_ps"])
        if dd > WORSE: f.append("WORSE by %.1f ps" % dd)
    elif st(rb) != "ERROR" and st(rv) == "ERROR": f.append("NOW ERROR")
    if rb and rv and (rv.get("unjoined") or []) and not (rb.get("unjoined") or []): f.append("NEWLY UNJOINED")
    flags += bool(f)
    print("  %-8s var  %s" % (k, desc(rv)))
    print("  %-8s bat  %s%s" % ("", desc(rb), ("   <== " + "; ".join(f)) if f else ""))
lb, lv = b["lanes"][0], v["lanes"][0]
f = []
mb, mv = lb.get("mismatch_ps"), lv.get("mismatch_ps")
if lb.get("pass") and not lv.get("pass"): f.append("NEWLY " + ("FAIL" if mv is not None else "ERROR"))
if mb is not None and mv is None: f.append("NOW ERROR")
if mb is not None and mv is not None and mv - mb > WORSE: f.append("WORSE by %.1f ps" % (mv - mb))
flags += bool(f)
def fmt(l):
    if l.get("mismatch_ps") is None:
        return "ERROR " + str(l.get("error") or l.get("note") or {k: l[k] for k in l if k not in ("row", "limit_ps", "gated")})[:120]
    return "  ".join("%s %+.1f" % (x["lane"], x["data_minus_clock_ps"]) for x in l["lanes"]) + "  mismatch %.1f ps %s" % (l["mismatch_ps"], "PASS" if l["pass"] else "FAIL")
print("  %-8s var  %s" % ("lanes", fmt(lv)))
print("  %-8s bat  %s%s" % ("", fmt(lb), ("   <== " + "; ".join(f)) if f else ""))
print("timing flags: %d" % flags)
sys.exit(1 if flags else 0)
