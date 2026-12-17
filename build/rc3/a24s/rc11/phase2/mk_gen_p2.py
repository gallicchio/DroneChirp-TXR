# mk_gen_p2.py (pod agent 24, 2026-12-16): the Phase 2 candidate gens for the reproduction test.
#   gen_p2raw = gen/'s *.py and *.json + the release DATA (rc3_slow.json, rc3_lanes.json) from the release gen
#   gen_p2    = gen_p2raw + the three CODE hunks from the release gen (decap_plan C280 "none", rc3_supply C280 row,
#               routes IN2_POURS["+2V5_CML"] TX1 stem)
import os, glob, shutil, hashlib, sys
R = os.path.expanduser("~/pcbs/DroneChirp-TXR"); REL = R + "/build/rc3/runs/a23f_b507k/gen"
H = os.path.dirname(os.path.abspath(__file__))
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()[:12]
def build(name, hunks):
    out = os.path.join(H, name)
    if os.path.exists(out):
        shutil.rmtree(out)
    os.makedirs(out)
    for p in glob.glob(R + "/gen/*.py") + glob.glob(R + "/gen/*.json"):
        shutil.copy2(p, out)
    for f in ("rc3_slow.json", "rc3_lanes.json"):
        shutil.copy2(os.path.join(REL, f), out)
    if hunks:
        for f, old_rel_marker, new_rel_marker, old_gen_marker, new_gen_marker in HUNKS:
            g = open(os.path.join(out, f)).read(); r = open(os.path.join(REL, f)).read()
            a = r.index(old_rel_marker); b = r.index(new_rel_marker, a) + len(new_rel_marker)
            c = g.index(old_gen_marker); d = g.index(new_gen_marker, c) + len(new_gen_marker)
            assert g.count(old_gen_marker) == 1 and r.count(old_rel_marker) == 1, (f, old_gen_marker)
            g = g[:c] + r[a:b] + g[d:]
            open(os.path.join(out, f), "w").write(g)
    return out
HUNKS = [
    # decap_plan.py: C280's row ("none"), with agent 23's comment
    ("decap_plan.py",
     '    # (agent 23, 2026-12-11, g10.2; the coordinator: on both lines) C280', '((-0.72, 1.71), "none")),\n',
     '    ("C280", ("R201", "1")', '((-0.72, 1.71), "old")),\n'),
    # rc3_supply.py: C280's GND_ISLAND_TRACKS row after J802's
    ("rc3_supply.py",
     '    ("J802", "2", (46.65, 59.6)', '("C280", "2", None, [(12.14, 59.64), (11.99, 58.64)], 0.25)]',
     '    ("J802", "2", (46.65, 59.6)', '# NW leg to C837.2\'s via'),
    # routes.py: IN2_POURS["+2V5_CML"], TX1's stem moved east
    ("routes.py",
     "    # (a23 TX1 helper, 2026-12-10, the coordinator's 22:05 ruling", '(65.5, 41.0), (65.5, 27.4), (64.3, 27.4)]',
     '    IN2_POURS["+2V5_CML"] = [(63.0, _CS - 1.7)', '(63.0, _CS + _O.SLOT_W + 0.5)]'),
]
raw = build("gen_p2raw", False)
p2 = build("gen_p2", True)
for name, d in (("gen_p2raw", raw), ("gen_p2", p2)):
    print(name, len(glob.glob(d + "/*")), "files")
for f in ("decap_plan.py", "rc3_supply.py", "routes.py", "rc3_slow.json", "rc3_lanes.json"):
    print("  %-16s gen %s  p2raw %s  p2 %s  rel %s" % (f, md5(R + "/gen/" + f), md5(raw + "/" + f), md5(p2 + "/" + f), md5(REL + "/" + f)))
