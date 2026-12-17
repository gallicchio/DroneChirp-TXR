# mk_gen_p2v2.py (pod agent 24, 2026-12-16 23:0x; the coordinator's rule: every file (a) md5-identical to the release gen, or
# (b) the release gen's file plus gated hunks only, flag-off identity shown; repo code that differs ungated: the release's
# wins unless proven inert for s514).  gen_p2 = the release gen (runs/a23f_b507k/gen) with:
#   (b) routes.py   = the release's + FEED_SNAP + the west bulge's hunks (gen/'s routes.py with the release's IN2_POURS)
#   (b) silk.py     = gen/'s 04bc4a1232c6 = the release's 741445eae65b + silk_fix.patch (SILK_FIX)
#   (b) board_info.py = gen/'s (the release's + DRONECHIRP_NETLIST)
#   (b) lanes.py    = gen/'s (the release's + in2_keepout_via, under DRONECHIRP_IN2_KEEPOUT_SQP)
#   (b) board.py, edge_plan.py, outline.py, pairs.py, router.py = gen/'s (the release's = HEAD + the bulge, DRONECHIRP_BULGE_W)
#   (b) routing.py  = gen/'s less TRACK_NOSTACK v4's key (the release's v3 millimetre key kept): the release's + the bulge
#   (c) parts.py, pintables.py, symbols.py, schematic.py, sch_gnss.py, sch_signal.py, footprints.py = gen/'s (schematic side:
#       imported by no stage of s514's build; frozen_hw_rc3_11 was made from them)
#   (a) everything else: the release's file.
import os, glob, shutil, hashlib
R = os.path.expanduser("~/pcbs/DroneChirp-TXR"); REL = R + "/build/rc3/runs/a23f_b507k/gen"; GEN = R + "/gen"
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, "gen_p2")
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()[:12]
B_REPO = ["silk.py", "board_info.py", "lanes.py", "board.py", "edge_plan.py", "outline.py", "pairs.py", "router.py"]
C_REPO = ["parts.py", "pintables.py", "symbols.py", "schematic.py", "sch_gnss.py", "sch_signal.py", "footprints.py"]
if os.path.exists(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)
for p in glob.glob(REL + "/*.py") + glob.glob(REL + "/*.json"):
    shutil.copy2(p, OUT)
for f in B_REPO + C_REPO:
    shutil.copy2(os.path.join(GEN, f), OUT)
shutil.copy2(os.path.join(H, "gen_p2_v1", "routes.py"), os.path.join(OUT, "routes.py"))   # gen/'s + the release's IN2_POURS
g = open(os.path.join(GEN, "routing.py")).read()
v4 = ("            pa, pb = self.P(*a), self.P(*b)\n"
      "            k = (net, L, tuple(sorted(((pa.x, pa.y), (pb.x, pb.y)))), pcbnew.FromMM(width))\n")
v3 = ("            k = (net, L, tuple(sorted(((round(a[0], 3), round(a[1], 3)), (round(b[0], 3), round(b[1], 3))))),\n"
      "                 round(width, 3))\n")
assert g.count(v4) == 1 and open(os.path.join(REL, "routing.py")).read().count(v3) == 1
open(os.path.join(OUT, "routing.py"), "w").write(g.replace(v4, v3))
rows = []
for p in sorted(glob.glob(OUT + "/*")):
    f = os.path.basename(p); r = os.path.join(REL, f); q = os.path.join(GEN, f)
    rows.append((f, md5(p), md5(r) if os.path.exists(r) else "-", md5(q) if os.path.exists(q) else "-"))
with open(os.path.join(H, "gen_p2_table_raw.txt"), "w") as o:
    for f, a, b, c in rows:
        o.write("%-22s p2 %s  rel %s  gen %s  %s\n" % (f, a, b, c, "a" if a == b else "b/c"))
print(len(rows), "files;", sum(1 for x in rows if x[1] == x[2]), "identical to the release gen")
