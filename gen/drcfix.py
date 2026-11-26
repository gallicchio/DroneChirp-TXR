"""The last word on clearance (2026-11-26, the pair-skew rework): KiCad's own DRC on the refilled board, and for each
clearance or short it reports, the narrowest repair that removes it:
- a track wider than its net's narrowest width (a rail the router widened, gen/routing.fatten) is narrowed, step by
  step, until it clears the other item by the rules' 0.15 mm;
- a ground via (a return or stitching via, gen/stitch.py, routes.grid_return_vias) that meets another net is removed.
Anything else is left for the report (and fails the release's DRC gate).  Runs in KiCad's Python on the saved board,
in gen/board.py's refill step after the last fill; the caller fills again if anything changed.
"""
import json, os, subprocess, tempfile
import pcbnew

STEPS = (0.8, 0.6, 0.5, 0.4, 0.3, 0.25, 0.2)
_KEEP = []                  # removed items stay referenced (KiCad 10's SWIG: gen/tidy.py)
CLEAR = 0.15


def _drc(board):
    import kienv
    d = tempfile.mkdtemp(prefix="drcfix_")
    pcb, js = os.path.join(d, "b.kicad_pcb"), os.path.join(d, "drc.json")
    pcbnew.SaveBoard(pcb, board)
    for ext in (".kicad_pro", ".kicad_dru"):          # the project's rules (the B8666 necks, the CPWG gaps)
        src = os.path.splitext(board.GetFileName())[0] + ext
        if os.path.exists(src):
            open(os.path.splitext(pcb)[0] + ext, "w").write(open(src).read())
    kienv.run_cli(["pcb", "drc", "--format", "json", "--severity-error", "-o", js, pcb])
    rep = json.load(open(js))
    return rep.get("violations", [])


_BY_UUID = {}


def _item(board, uuid):
    """The board item with this UUID (tracks, vias, pads)."""
    if not _BY_UUID.get("_board") is board:
        _BY_UUID.clear()
        _BY_UUID["_board"] = board
        for t in board.GetTracks():
            _BY_UUID[t.m_Uuid.AsString()] = t
        for fp in board.GetFootprints():
            for p in fp.Pads():
                _BY_UUID[p.m_Uuid.AsString()] = p
    return _BY_UUID.get(uuid)


def _clear_of(a, b):
    cl = pcbnew.FromMM(CLEAR) - 1000
    for L in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.In3_Cu, pcbnew.In4_Cu, pcbnew.B_Cu):
        if a.IsOnLayer(L) and b.IsOnLayer(L) and a.GetEffectiveShape(L).Collide(b.GetEffectiveShape(L), cl):
            return False
    return True


def fix(board, out=print):
    """Returns how many items were changed."""
    n = 0
    for v in _drc(board):
        if v.get("type") not in ("clearance", "shorting_items"):
            continue
        objs = [_item(board, i.get("uuid", "")) for i in v.get("items", [])]
        objs = [o for o in objs if o is not None]
        if len(objs) != 2:
            continue
        done = False
        for a, b in (objs, objs[::-1]):
            if a.GetClass() == "PCB_VIA" and a.GetNetname() == "GND":
                out("   drcfix: a ground via at (%.2f, %.2f) met %s: removed" % (
                    pcbnew.ToMM(a.GetPosition().x) - 25, pcbnew.ToMM(a.GetPosition().y) - 25, b.GetNetname().split("/")[-1]))
                board.Remove(a)
                _KEEP.append(a)
                n += 1
                done = True
                break
            if a.GetClass() == "PCB_TRACK" and pcbnew.ToMM(a.GetWidth()) > STEPS[-1] + 1e-6:
                w0 = pcbnew.ToMM(a.GetWidth())
                for w in [s for s in STEPS if s < w0 - 1e-6]:
                    a.SetWidth(pcbnew.FromMM(w))
                    if _clear_of(a, b):
                        out("   drcfix: %s's %.2f mm track narrowed to %.2f mm beside %s" % (
                            a.GetNetname().split("/")[-1], w0, w, b.GetNetname().split("/")[-1]))
                        n += 1
                        done = True
                        break
                if done:
                    break
                a.SetWidth(pcbnew.FromMM(w0))
        if not done:
            out("   drcfix: left for the report: %s" % "; ".join(i.get("description", "")[:70] for i in v.get("items", [])))
    return n
