#!/usr/bin/env python3
"""gencorr.py E11_S4 BATCH_S4 PLAN TABLE_IN CFG TABLE_OUT [LANES.json] (E16 v11, pod agent 24, 2026-12-19; KiCad python, reads only):
the coordinator's DECISIONS ~21:xx, ruling 1: every timing net (the timing groups Q0, Q2, LOOP0, LOOP1, SQ, CLK_SM, INJ0,
INJ1: e16/blk5.sh's nets) whose reference routed path crosses a box of CFG gets a corridor inside that box, generated from
that path; no hand-picked additions.  The table's own corridors (the four hand-made ones) stay as they are: a net already
named in a corridor ("for") with lines in a box gets nothing more there.

  reference: E11 s4 (mkcorr.py's source) for a group whose nets E11 s4 has tracks of, else the batch's s4;
  lines: the reference's tracks of the net clipped to the box grown by the plan's join (0.3 mm), half width = the track's;
         its vias inside it as zero-length lines on every router layer (mkcorr4's form); a piece the base plan (PLAN) has
         itself (same net and layer, covered within 0.02 mm; a via within 0.02 mm) is left out: the plan lays it;
  one corridor per group and box, named "GEN <group> box <k>", for the nets that got lines; passes as the table's;
  box: the clipped lines' bounds + 0.5 mm, within the box grown by the join;
  anchors: the group's pads on the reference board within 6 mm of the corridor's box (else the two nearest), at the
         reference's places: railplan.corridors refuses the corridor, logged, where a pad has moved since (site D).
Board frame (KiCad page mm - (30, 97)).  Prints each corridor made, its lines by layer and its source."""
import sys, json, math, collections
import pcbnew
e11_p, bat_p, plan_p, tin, cfg_p, tout = sys.argv[1:7]
LANE_NETS = set()                  # (v11, DECISIONS ~22:xx) LANES.json (8th argument): a planned lane's nets get no corridor
if len(sys.argv) > 7:
    for l_ in json.load(open(sys.argv[7]))["lanes"]:
        LANE_NETS |= set(l_.get("pair") or [l_.get("net")])
JOIN, BOX_M, ANCH, COVER = 0.3, 0.5, 6.0, 0.02
ROUTER = ["F.Cu", "In2.Cu", "B.Cu", "In5.Cu", "In4.Cu"]
GROUPS = collections.OrderedDict([
    ("Q0", ["Net-(U103-Q0)", "Net-(U201-CLK)", "Net-(U103-Q0_N)", "Net-(U201-CLK_N)"]),
    ("Q2", ["Net-(U103-Q2)", "Net-(U301-CLK)", "Net-(U103-Q2_N)", "Net-(U301-CLK_N)"]),
    ("LOOP0", ["LOOP0_P", "LOOP0_N"]),
    ("LOOP1", ["LOOP1_P", "LOOP1_N"]),
    ("SQ", ["SQ_P", "SQ_N", "Net-(U102-OSCinP)", "Net-(U102-OSCinM)"]),
    ("CLK_SM", ["CLK_SM_P", "SM_CKB", "CLK_SM_N", "SM_CK"]),
    ("INJ0", ["FFQ_A", "INJ0_P", "G0_INJP", "G0_D", "FFQB_A", "INJ0_N", "G0_INJN", "G0_DB"]),
    ("INJ1", ["FFQ_B", "INJ1_P", "G1_INJP", "G1_D", "FFQB_B", "INJ1_N", "G1_INJN", "G1_DB"])])
mm = lambda p: (round(pcbnew.ToMM(p.x) - 30, 3), round(pcbnew.ToMM(p.y) - 97, 3))
short = lambda n: n.split("/")[-1]


def clip(a, b, box):
    x0, y0, x1, y1 = box
    t0, t1 = 0.0, 1.0
    dx, dy = b[0] - a[0], b[1] - a[1]
    for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
        if p == 0:
            if q < 0:
                return None
        else:
            r = q / p
            if p < 0:
                t0 = max(t0, r)
            else:
                t1 = min(t1, r)
    if t0 > t1:
        return None
    return [round(a[0] + t0 * dx, 3), round(a[1] + t0 * dy, 3)], [round(a[0] + t1 * dx, 3), round(a[1] + t1 * dy, 3)]


def segd(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def copper(board):
    tr, vi = collections.defaultdict(list), collections.defaultdict(list)
    for t in board.GetTracks():
        n = short(t.GetNetname())
        if t.GetClass() == "PCB_VIA":
            vi[n].append((mm(t.GetPosition()), pcbnew.ToMM(t.GetWidth(pcbnew.F_Cu))))
        elif t.GetClass() == "PCB_TRACK":
            tr[n].append((board.GetLayerName(t.GetLayer()), mm(t.GetStart()), mm(t.GetEnd()), pcbnew.ToMM(t.GetWidth())))
    pads = collections.defaultdict(list)
    for f in board.GetFootprints():
        for p in f.Pads():
            pads[short(p.GetNetname())].append([f.GetReference(), p.GetNumber()] + list(mm(p.GetPosition())))
    return tr, vi, pads


E11, BAT, PLAN = (copper(pcbnew.LoadBoard(p)) for p in (e11_p, bat_p, plan_p))
tab = json.load(open(tin))
cfg = json.load(open(cfg_p))
boxes = [(b[0] - 30, b[1] - 97, b[2] - 30, b[3] - 97) for b in cfg["boxes"]]
passes = tab["corridors"][0]["passes"] if tab.get("corridors") else ["power", "plan"]


def has_handmade(net, box):
    for c in tab.get("corridors", []):
        if c["name"].startswith("GEN ") or net not in {short(n) for n in c.get("for", [])}:
            continue
        for l in c["lines"]:
            if l.get("net") is not None and short(l["net"]) != net:
                continue
            if clip(tuple(l["a"]), tuple(l["b"]), box):
                return c["name"]
    return None


def plan_has(net, L, a, b):
    for L2, p, q, w in PLAN[0].get(net, ()):
        if L2 != L:
            continue
        if all(segd((a[0] + (b[0] - a[0]) * k / 4.0, a[1] + (b[1] - a[1]) * k / 4.0), p, q) <= COVER for k in range(5)):
            return True
    return False


made, skipped = [], []
for g, nets in GROUPS.items():
    src_name, (tr, vi, pads) = ("E11 s4", E11) if any(tr_ for n in nets for tr_ in E11[0].get(n, ())) else ("batch s4", BAT)
    for k, box in enumerate(boxes):
        gb = (box[0] - JOIN, box[1] - JOIN, box[2] + JOIN, box[3] + JOIN)
        lines, fornets, left_plan = [], [], 0
        for n in nets:
            hm = has_handmade(n, gb)
            crosses = any(clip(a, b, gb) for L, a, b, w in tr.get(n, ())) or \
                any(gb[0] <= p[0] <= gb[2] and gb[1] <= p[1] <= gb[3] for p, s in vi.get(n, ()))
            if not crosses:
                continue
            if hm:
                skipped.append("%s %s box %d: has the hand-made corridor %s there" % (g, n, k, hm))
                continue
            if n in LANE_NETS:
                skipped.append("%s %s box %d: a planned lane (lanes.json), laid pad to pad before everything" % (g, n, k))
                continue
            nl = 0
            for L, a, b, w in tr.get(n, ()):
                c = clip(a, b, gb)
                if not c or math.hypot(c[1][0] - c[0][0], c[1][1] - c[0][1]) <= 0.01:
                    continue
                if plan_has(n, L, c[0], c[1]):
                    left_plan += 1
                    continue
                lines.append({"net": n, "layer": L, "a": c[0], "b": c[1], "hw": round(w / 2, 3)})
                nl += 1
            for p, s in vi.get(n, ()):
                if not (gb[0] <= p[0] <= gb[2] and gb[1] <= p[1] <= gb[3]):
                    continue
                if any(math.hypot(q[0] - p[0], q[1] - p[1]) <= COVER for q, s2 in PLAN[1].get(n, ())):
                    left_plan += 1
                    continue
                for L in ROUTER:
                    lines.append({"net": n, "layer": L, "a": list(p), "b": list(p), "hw": round(s / 2, 3), "via": True})
                nl += 1
            if nl:
                fornets.append(n)
            else:
                skipped.append("%s %s box %d: crosses it, every piece there the plan's own" % (g, n, k))
        if not lines:
            continue
        xs = [v for l in lines for v in (l["a"][0], l["b"][0])]
        ys = [v for l in lines for v in (l["a"][1], l["b"][1])]
        cb = [round(max(min(xs) - BOX_M, gb[0]), 2), round(max(min(ys) - BOX_M, gb[1]), 2),
              round(min(max(xs) + BOX_M, gb[2]), 2), round(min(max(ys) + BOX_M, gb[3]), 2)]
        anchors = []
        for n in nets:
            for ref, num, x, y in pads.get(n, ()):
                if cb[0] - ANCH <= x <= cb[2] + ANCH and cb[1] - ANCH <= y <= cb[3] + ANCH:
                    anchors.append([ref, num, x, y])
        if len(anchors) < 2:
            cx, cy = (cb[0] + cb[2]) / 2, (cb[1] + cb[3]) / 2
            anchors = sorted((a for n in nets for a in pads.get(n, ())), key=lambda a: math.hypot(a[2] - cx, a[3] - cy))[:2]
        name = "GEN %s box %d" % (g, k)
        why = ("generated (E16 v11, pod agent 24, 2026-12-19; DECISIONS ~21:xx ruling 1): %s's %s routed path clipped to "
               "box %d (page %s) grown by %.1f mm, %d pieces the base plan lays itself left out" % (
                   g, src_name, k, cfg["boxes"][k], JOIN, left_plan))
        tab["corridors"].append({"name": name, "for": fornets, "why": why, "passes": passes, "box": cb,
                                 "anchors": anchors[:8], "lines": lines})
        bylayer = collections.Counter(l["layer"] + (" via" if l.get("via") else "") for l in lines)
        made.append("%s: %s, nets %s, %d lines (%s), box %s, %d anchors, %d plan pieces left out" % (
            name, src_name, " ".join(fornets), len(lines), ", ".join("%s %d" % kv for kv in sorted(bylayer.items())), cb,
            len(anchors[:8]), left_plan))
tab["note"] = tab.get("note", "") + ("  (E16 v11 gencorr.py, DECISIONS ~21:xx ruling 1: %d corridors generated from the timing "
                                     "groups' reference paths for %s's boxes, named GEN <group> box <k>.)" % (len(made), cfg_p.split("/")[-1]))
json.dump(tab, open(tout, "w"), indent=1)
print("generated corridors: %d" % len(made))
for m in made:
    print("   " + m)
print("not generated (a hand-made corridor there, the plan's own copper, or a planned lane): %d" % len(skipped))
for s in skipped:
    print("   " + s)
