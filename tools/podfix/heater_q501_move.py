"""heater_q501_move.py IN OUT -- (Pod fix agent 7, 2026-11-27, RC2.1; the coordinator's option (a)) Q501, loop 1's
BCP56, moves out of lane 1's GNSS window to the free B.Cu east of R508, where its collector pour fits
(tools/podfix/heater_pours.py): (55.5, 58.0) rot 0 -> (74.25, 42.0) rot 180, on B (tab west at x 70.1-72.1, pins east).
Its old copper is ripped, by the exact RC2 segments listed below (the pass stops if one is missing):
- the collector Net-(Q501-C): every track (R507.1 to the old tab);
- the emitter HEAT1_I's branch to the old pin 3: its B.Cu stub, the via (51.2, 53.1) and the In3 run to the via at
  (65.5, 46.7), which stays (it joins F.Cu's run to (71.8, 46.5) and B.Cu's to R505, the sense resistor);
- the base Net-(Q501-B)'s B.Cu from the via at (56.5, 66.8) to the old pin 1; the via and the In3 run from R504
  (through bank B's box) stay.
Then every zone is refilled.  close4 then joins the three nets to the new pins (docs/LAYOUT.md, RC2.1's recipe).
KiCad's python; IN needs its .kicad_pro/.kicad_dru beside it."""
import sys, os, shutil
import pcbnew
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import board_frame as BF        # tools/board_frame.py: BF.load opens a board in the design frame (board + 25), wherever it sits on its page
O = BF.DESIGN_CORNER[0]         # design frame = board + 25, both axes
NEW = (74.25, 42.0, 180.0)
RIP = {
    "Net-(Q501-C)": "all",
    "HEAT1_I": [("B.Cu", (51.5, 55.1), (51.5, 53.5)), ("B.Cu", (51.5, 53.5), (51.2, 53.2)), ("B.Cu", (51.2, 53.2), (51.2, 53.1)),
                ("via", (51.2, 53.1)),
                ("In3.Cu", (51.2, 53.1), (54.4, 49.9)), ("In3.Cu", (54.4, 49.9), (60.5, 49.9)), ("In3.Cu", (60.5, 49.9), (62.4, 48.0)),
                ("In3.Cu", (62.4, 48.0), (64.1, 48.0)), ("In3.Cu", (64.1, 48.0), (65.3, 46.8)), ("In3.Cu", (65.3, 46.8), (65.5, 46.7))],
    "Net-(Q501-B)": [("B.Cu", (53.2, 60.9), (54.8, 62.5)), ("B.Cu", (54.8, 62.5), (55.5, 62.5)), ("B.Cu", (55.5, 62.5), (56.5, 63.5)),
                     ("B.Cu", (56.5, 63.5), (56.5, 66.8))],
}
b = BF.load(sys.argv[1]); mm = pcbnew.ToMM
P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x + O), pcbnew.FromMM(y + O))
xy = lambda v: (round(mm(v.x) - O, 3), round(mm(v.y) - O, 3))
near = lambda a, c: abs(a[0] - c[0]) < 0.02 and abs(a[1] - c[1]) < 0.02
gone = []
for t in list(b.GetTracks()):
    n = t.GetNetname().split("/")[-1]
    if n not in RIP:
        continue
    if RIP[n] == "all":
        gone.append(t); continue
    for k, item in enumerate(RIP[n]):
        if item is None:
            continue
        if t.Type() == pcbnew.PCB_VIA_T:
            if item[0] == "via" and near(xy(t.GetPosition()), item[1]):
                gone.append(t); RIP[n][k] = None; break
        elif item[0] == t.GetLayerName():
            a, c = xy(t.GetStart()), xy(t.GetEnd())
            if (near(a, item[1]) and near(c, item[2])) or (near(a, item[2]) and near(c, item[1])):
                gone.append(t); RIP[n][k] = None; break
left = [(n, i) for n, v in RIP.items() if v != "all" for i in v if i is not None]
if left:
    raise SystemExit("heater_q501_move: not found on the board: %s" % left)
fp = [f for f in b.GetFootprints() if f.GetReference() == "Q501"][0]
old = (round(mm(fp.GetPosition().x) - O, 3), round(mm(fp.GetPosition().y) - O, 3), fp.GetOrientationDegrees())
fp.SetPosition(P(NEW[0], NEW[1]))
fp.SetOrientationDegrees(NEW[2])
snap = list(b.GetTracks())          # removed from one snapshot kept alive to the end (close4_apply.py's lesson)
for t in gone:
    b.Remove(t)
# the emitter, by hand: pin 3 (77.4, 44.3) south on B.Cu to a via at (77.4, 45.8), then In3 at 45 degrees to HEAT1_I's
# In3 run from the via at (71.8, 46.5) to (78.7, 53.4), which is split where the link meets it (74.25, 48.95)
EMIT = [("B.Cu", (77.4, 44.3), (77.4, 45.8), 0.6), ("In3.Cu", (77.4, 45.8), (74.25, 48.95), 0.6)]
EVIA = (77.4, 45.8)
SPLIT = ((71.8, 46.5), (78.7, 53.4), (74.25, 48.95))
hnet = [t for t in b.GetTracks() if t.GetNetname().endswith("/HEAT1_I")][0].GetNet()
F = pcbnew.FromMM
for L, a, c, w in EMIT:
    t = pcbnew.PCB_TRACK(b); t.SetLayer(b.GetLayerID(L)); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(F(w)); t.SetNet(hnet); b.Add(t)
v = pcbnew.PCB_VIA(b); v.SetPosition(P(*EVIA)); v.SetWidth(F(0.45)); v.SetDrill(F(0.25)); v.SetNet(hnet); b.Add(v)
dg = [t for t in b.GetTracks() if t.GetNetname().endswith("/HEAT1_I") and t.Type() == pcbnew.PCB_TRACE_T and t.GetLayerName() == "In3.Cu"
      and {xy(t.GetStart()), xy(t.GetEnd())} == {SPLIT[0], SPLIT[1]}]
if len(dg) != 1:
    raise SystemExit("heater_q501_move: HEAT1_I's In3 diagonal not found")
dg[0].SetEnd(P(*SPLIT[2])) if near(xy(dg[0].GetStart()), SPLIT[0]) else dg[0].SetStart(P(*SPLIT[2]))
t = pcbnew.PCB_TRACK(b); t.SetLayer(pcbnew.In3_Cu); t.SetStart(P(*SPLIT[2])); t.SetEnd(P(*SPLIT[1])); t.SetWidth(F(0.6)); t.SetNet(hnet); b.Add(t)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
BF.save(b, sys.argv[2])
for ext in (".kicad_pro", ".kicad_dru"):
    src = os.path.splitext(sys.argv[1])[0] + ext
    if os.path.exists(src) and os.path.abspath(src) != os.path.abspath(os.path.splitext(sys.argv[2])[0] + ext):
        shutil.copy(src, os.path.splitext(sys.argv[2])[0] + ext)
print("Q501 %s -> %s; %d tracks and vias ripped" % (old, NEW, len(gone)))
for p in fp.Pads():
    bb = p.GetBoundingBox()
    print("  pad %s %s x %.2f-%.2f y %.2f-%.2f" % (p.GetNumber(), p.GetNetname().split("/")[-1], mm(bb.GetLeft()) - O,
                                                  mm(bb.GetRight()) - O, mm(bb.GetTop()) - O, mm(bb.GetBottom()) - O))
