#!/usr/bin/env python3
"""fillhash.py BOARD [--min MM] [--dru FILE] [--nofill] (E7, agent 23f; KiCad's Python): BOARD staged in a scratch folder beside
its own .kicad_pro (min_connection set to MM when given) and .kicad_dru (or FILE), loaded (the project with it), every
zone refilled by pcbnew's ZONE_FILLER (gen/board.py's refill_by_project's way), and the fill hashed: per zone and layer
its filled polygons' points, in order.  Two runs that differ only in min_connection and hash the same show the fill the
router's steps refill with does not read it."""
import hashlib, json, os, shutil, sys, tempfile, time
import pcbnew

a = sys.argv[1:]
board = os.path.abspath(a[0])
t0 = time.time()
d = tempfile.mkdtemp(prefix="e7fill_")
base = os.path.splitext(board)[0]
shutil.copy(board, os.path.join(d, "f.kicad_pcb"))
shutil.copy(base + ".kicad_pro", os.path.join(d, "f.kicad_pro"))
shutil.copy(a[a.index("--dru") + 1] if "--dru" in a else base + ".kicad_dru", os.path.join(d, "f.kicad_dru"))
pj = os.path.join(d, "f.kicad_pro")
pro = json.load(open(pj))
was = pro["board"]["design_settings"]["rules"].get("min_connection")
if "--min" in a:
    pro["board"]["design_settings"]["rules"]["min_connection"] = float(a[a.index("--min") + 1])
    json.dump(pro, open(pj, "w"), indent=2)
b = pcbnew.LoadBoard(os.path.join(d, "f.kicad_pcb"))
mc = pcbnew.ToMM(b.GetDesignSettings().m_MinConn)
if "--nofill" not in a:
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
h = hashlib.sha1()
nz = npts = 0
for z in sorted(b.Zones(), key=lambda z: z.m_Uuid.AsString()):
    if z.GetIsRuleArea():
        continue
    nz += 1
    for L in z.GetLayerSet().CuStack():
        fp = z.GetFilledPolysList(L)
        h.update(("%s %d %d|" % (z.m_Uuid.AsString(), L, fp.OutlineCount())).encode())
        for k in range(fp.OutlineCount()):
            for ch in [fp.Outline(k)] + [fp.Hole(k, j) for j in range(fp.HoleCount(k))]:
                for m in range(ch.PointCount()):
                    p = ch.CPoint(m)
                    h.update(b"%d,%d;" % (p.x, p.y))
                    npts += 1
shutil.rmtree(d, ignore_errors=True)
print("fillhash: %s: min_connection %s -> %s (the board reads %.3f mm)%s: %d zones, %d points, sha1 %s (%.0f s)" % (
    board, was, a[a.index("--min") + 1] if "--min" in a else "as is", mc,
    ("; rules " + a[a.index("--dru") + 1] if "--dru" in a else "") + ("; the fill AS SAVED" if "--nofill" in a else "; refilled"), nz, npts, h.hexdigest()[:16], time.time() - t0))
