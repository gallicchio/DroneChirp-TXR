"""abl.py BOARD OUTDIR  (E7b, agent 23f, 2026-12-18; KiCad Python)
KiCad's 0.079 mm connection_width item on la12q_v6h's GND B.Cu at (79.0, 90.7) / (79.3, 91.0), taken apart: pcbnew's
own DRC (WriteDRCReport) aborts outside the KiCad program (Pgm() is null), so the item's makings are found by removing
things and asking kicad-cli again (no refill: the saved fill, which E7 showed equals a refill).  Writes OUTDIR/<v>/
DroneChirp-ECP5.kicad_pcb for each variant, beside a copy of BOARD's .kicad_pro / .kicad_dru:
  a0   every track, via and footprint whose box misses the window W (x 76-83, y 87-94.5) removed; zones and rule
       areas kept with their saved fills
  a1   a0 without the GND zones on B.Cu
  a2   a0 without the via at (79.5, 90.2)
  a3   a0 without C1075
  a4   a0 with only the two tracks named (every other GND item on B.Cu in W, and the B.Cu GND zone, removed)
  a5   a0 without the GND zones on B.Cu and without the via (79.5, 90.2)
"""
import sys, os, shutil, pcbnew
src, outdir = sys.argv[1], sys.argv[2]
W = (76.0, 87.0, 83.0, 94.5)
KEEP = []                 # removed items and old boards stay referenced (else KiCad's Python crashes)
mm = pcbnew.ToMM
def inwin(bb):
    return not (mm(bb.GetRight()) < W[0] or mm(bb.GetLeft()) > W[2] or mm(bb.GetBottom()) < W[1] or mm(bb.GetTop()) > W[3])
def near(p, x, y, r=0.02):
    return abs(mm(p.x) - x) < r and abs(mm(p.y) - y) < r
def the_two(t):
    s, e = t.GetStart(), t.GetEnd()
    ends = {(round(mm(s.x), 2), round(mm(s.y), 2)), (round(mm(e.x), 2), round(mm(e.y), 2))}
    return t.GetClass() == "PCB_TRACK" and t.GetNetname() == "GND" and t.GetLayerName() == "B.Cu" and \
        ends in ({(79.3, 91.0), (79.0, 90.7)}, {(79.0, 90.7), (79.5, 90.2)})
def variant(v):
    b = pcbnew.LoadBoard(src); KEEP.append(b)
    for t in list(b.GetTracks()):
        if not inwin(t.GetBoundingBox()):
            b.Remove(t); KEEP.append(t)
    for f in list(b.GetFootprints()):
        if not inwin(f.GetBoundingBox(False)):
            b.Remove(f); KEEP.append(f)
    gndb = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == "GND" and z.IsOnLayer(pcbnew.B_Cu)]
    via = [t for t in b.GetTracks() if t.GetClass() == "PCB_VIA" and near(t.GetPosition(), 79.5, 90.2)]
    two = [t for t in b.GetTracks() if the_two(t)]
    if v in ("a1", "a4", "a5"):
        for z in gndb:
            b.Remove(z); KEEP.append(z)
    if v in ("a2", "a5"):
        for t in via:
            b.Remove(t); KEEP.append(t)
    if v == "a3":
        for f in list(b.GetFootprints()):
            if f.GetReference() == "C1075":
                b.Remove(f); KEEP.append(f)
    if v == "a4":
        for t in list(b.GetTracks()):
            if t.GetNetname() == "GND" and t.IsOnLayer(pcbnew.B_Cu) and not the_two(t):
                b.Remove(t); KEEP.append(t)
        for f in list(b.GetFootprints()):
            if any(p.GetNetname() == "GND" and p.IsOnLayer(pcbnew.B_Cu) for p in f.Pads()):
                b.Remove(f); KEEP.append(f)
    d = os.path.join(outdir, v)
    os.makedirs(d, exist_ok=True)
    base = os.path.splitext(src)[0]
    for ext in (".kicad_pro", ".kicad_dru"):
        shutil.copy(base + ext, os.path.join(d, "DroneChirp-ECP5" + ext))
    pcbnew.SaveBoard(os.path.join(d, "DroneChirp-ECP5.kicad_pcb"), b)
    print(v, "tracks", len(b.GetTracks()), "footprints", len(b.GetFootprints()), "zones", len(list(b.Zones())),
          "GND B.Cu zones", len(gndb), "via found", len(via), "the two found", len(two),
          "C1075 kept" if any(f.GetReference() == "C1075" for f in b.GetFootprints()) else "C1075 gone")
for v in sys.argv[3:] or ("a0", "a1", "a2", "a3", "a4", "a5"):
    variant(v)
