"""mk_cmp.py (pod agent 24, 2026-12-16): the release dry run's gate table for fr5l's candidate s514 (finished, SILK_FIX pass,
hugged: rc11/silk/fr5l/r10s514/gates) against s511's dry run (rc11/release_dry/gates, hugged) and RC2.1 re-measured
(rc11/release_dry/rc21_now); anchor, analog_ref and mask_dams also from s514's un-hugged finish gates (the ruling).
Gate lines and checks.py rules, with a "changed" mark where s514's line differs from s511's.  -> gate_cmp.txt"""
import json, re, os
H = os.path.dirname(os.path.abspath(__file__)); M = os.path.expanduser("~/pcbs/DroneChirp-TXR/build/rc3")
D = {"s514": M + "/a24s/rc11/silk/fr5l/r10s514/gates", "s511": M + "/a24s/rc11/release_dry/gates",
     "rc21": M + "/a24s/rc11/release_dry/rc21_now", "s514u": M + "/finish/f_a24s_r10s514/gates"}
def table(d):
    out = {}
    for l in open(os.path.join(d, "gate_table.txt")):
        m = re.match(r"gate (\S+)\s+exit (\S+)\s+(\S+)\s+(.*)", l.rstrip())
        if m: out[m.group(1)] = (m.group(3), m.group(4).strip())
    return out
T = {k: table(v) for k, v in D.items()}
num = lambda s: re.sub(r"[\d.]+ s\b", "", s)
L = ["# fr5l release dry run: s514 (finish/f_a24s_r10s514/16_fields, SILK_FIX=1 silk pass, hugged) against s511's dry run",
     "# (hugged) and RC2.1 (rc21_now); 'un-hugged' = s514's own finish gates (anchor, analog_ref, mask_dams by the ruling)", ""]
for g in T["s514"]:
    a, b, r = T["s514"][g], T["s511"].get(g, ("-", "")), T["rc21"].get(g, ("-", ""))
    ch = "" if (a[0], num(a[1])) == (b[0], num(b[1])) else "   <-- changed"
    L += ["%-15s s514  %-5s %s%s" % (g, a[0], a[1][:190], ch), "%-15s s511  %-5s %s" % ("", b[0], b[1][:190]),
          "%-15s RC2.1 %-5s %s" % ("", r[0], r[1][:190])]
    if g in ("anchor", "analog_ref", "mask_dams"):
        u = T["s514u"].get(g, ("-", "")); L += ["%-15s un-hugged %-5s %s" % ("", u[0], u[1][:180])]
    L += [""]
L += ["# checks.py rules", ""]
ck = {k: {x["name"]: x for x in json.load(open(os.path.join(D[k], "checks.json")))["rules"]} for k in ("s514", "s511", "rc21")}
for n, x in ck["s514"].items():
    y, z = ck["s511"].get(n, {}), ck["rc21"].get(n, {})
    ch = "" if (x["status"], x["text"]) == (y.get("status"), y.get("text")) else "   <-- changed"
    L += ["%-15s s514  %-5s %s%s" % (n, x["status"], x["text"][:190], ch), "%-15s s511  %-5s %s" % ("", y.get("status", "-"), y.get("text", "")[:190]),
          "%-15s RC2.1 %-5s %s" % ("", z.get("status", "-"), z.get("text", "")[:190]), ""]
open(os.path.join(H, "gate_cmp.txt"), "w").write("\n".join(L) + "\n")
print("\n".join(l for l in L if "changed" in l))
