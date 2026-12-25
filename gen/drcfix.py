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
import board_info as BI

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
                    pcbnew.ToMM(a.GetPosition().x) - BI.ORIGIN[0], pcbnew.ToMM(a.GetPosition().y) - BI.ORIGIN[1],
                    b.GetNetname().split("/")[-1]))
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
            done = _in_own_pad(board, objs, out)
            n += done
        if not done:
            done = _fine(board, objs, out)
            n += done
        if not done:
            out("   drcfix: left for the report: %s" % "; ".join(i.get("description", "")[:70] for i in v.get("items", [])))
    return n


def _in_own_pad(board, objs, out=print):
    """(Pod layout agent 15, 2026-12-08) A track whose two ends both lie on one pad of its own net joins nothing that
    pad does not, so when it meets another net it is removed: rt10's ground fan-out laid a 0.25 mm GND step from grid
    point (48.8, 106.4) to (48.6, 106.3), both on FL2301's 0.22 mm ground bar, whose round end overhung the bar 0.07 mm
    from the B8666's pad 9 (the rule's 0.10 then; the land was redrawn for RC3.2).  Returns 1 if it removed one."""
    for a, b in (objs, objs[::-1]):
        if a.GetClass() != "PCB_TRACK":
            continue
        L = a.GetLayer()
        for fp in board.GetFootprints():
            for pd in fp.Pads():
                if pd.GetNetCode() != a.GetNetCode() or not pd.IsOnLayer(L):
                    continue
                if pd.HitTest(a.GetStart(), 0) and pd.HitTest(a.GetEnd(), 0):
                    out("   drcfix: %s's %.2f mm step inside its own pad %s.%s met %s: removed" % (
                        a.GetNetname().split("/")[-1], pcbnew.ToMM(a.GetLength()), fp.GetReference(), pd.GetNumber(),
                        b.GetNetname().split("/")[-1]))
                    board.Remove(a)
                    _KEEP.append(a)
                    return 1
    return 0


FINE_MAX = 0.03             # mm: the most _fine narrows a short track's width or moves a via (Pod fix agent 4)
FINE_LEN = 1.6              # mm: the longest track _fine narrows


def _fine(board, objs, out=print):
    """A clearance short by a few hundredths (fin35: 0.1316-0.1463 mm against 0.15, between planned lines and vias
    0.2 mm wide, which fix() leaves): a signal via moved up to FINE_MAX away with its tracks' ends, or a track no longer
    than FINE_LEN narrowed by up to FINE_MAX, whichever clears.  Returns 1 if repaired."""
    for a, b in (objs, objs[::-1]):
        if a.GetClass() == "PCB_VIA" and a.GetNetname() != "GND":
            p0 = a.GetPosition()
            q = b.GetPosition() if b.GetClass() == "PCB_VIA" else None
            if q is None and b.GetClass() == "PCB_TRACK":
                s0, e0 = b.GetStart(), b.GetEnd()
                dx, dy = e0.x - s0.x, e0.y - s0.y
                L2 = float(dx * dx + dy * dy) or 1.0
                t = max(0.0, min(1.0, ((p0.x - s0.x) * dx + (p0.y - s0.y) * dy) / L2))
                q = pcbnew.VECTOR2I(int(s0.x + t * dx), int(s0.y + t * dy))
            if q is None:
                continue
            vx, vy = p0.x - q.x, p0.y - q.y
            d = (vx * vx + vy * vy) ** 0.5 or 1.0
            ends = [(t_, w) for t_ in board.GetTracks() if t_.GetClass() != "PCB_VIA" and t_.GetNetCode() == a.GetNetCode()
                    for w, e in ((0, t_.GetStart()), (1, t_.GetEnd())) if (e - p0).EuclideanNorm() < 2000]
            for mv in (0.01, 0.02, FINE_MAX):
                np_ = pcbnew.VECTOR2I(int(p0.x + vx / d * pcbnew.FromMM(mv)), int(p0.y + vy / d * pcbnew.FromMM(mv)))
                a.SetPosition(np_)
                for t_, w in ends:
                    (t_.SetStart if w == 0 else t_.SetEnd)(np_)
                if _clear_of(a, b):
                    out("   drcfix: %s's via moved %.2f mm off %s" % (a.GetNetname().split("/")[-1], mv,
                                                                    b.GetNetname().split("/")[-1]))
                    return 1
            a.SetPosition(p0)
            for t_, w in ends:
                (t_.SetStart if w == 0 else t_.SetEnd)(p0)
    for a, b in (objs, objs[::-1]):
        if a.GetClass() == "PCB_TRACK" and pcbnew.ToMM(a.GetLength()) <= FINE_LEN:
            w0 = pcbnew.ToMM(a.GetWidth())
            for dw in (0.01, 0.02, FINE_MAX):
                if w0 - dw < 0.15 - 1e-6:
                    break
                a.SetWidth(pcbnew.FromMM(w0 - dw))
                if _clear_of(a, b):
                    out("   drcfix: %s's %.2f mm track narrowed to %.2f mm beside %s" % (
                        a.GetNetname().split("/")[-1], w0, w0 - dw, b.GetNetname().split("/")[-1]))
                    return 1
            a.SetWidth(pcbnew.FromMM(w0))
    return 0
