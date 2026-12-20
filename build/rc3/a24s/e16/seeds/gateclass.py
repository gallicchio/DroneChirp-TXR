#!/usr/bin/env python3
"""gateclass.py GEN_DIR BOARD SEED_DRC.json BATCH_DRC.json (E21 draft, pod agent 24, 2026-12-19; KiCad python, reads only;
the coordinator's DECISIONS ~23:xx ruling 3 on judge21's counted gate items): every counted gate item (gatecmp's counting:
violations and parity, not unconnected_items or track_dangling, not zone-only) of the seed, listed with its cause, and the
count against the batch's same seed.

Causes, the repairs' own classes first (each must be 0):
  GRAZE-SCOPE   a connection_width item at a graze the repair's scope takes (GEN_DIR/graze.py's scan and need(): a
                neck under NECK_MIN 0.15 mm on any net, or under HALF of its joint's width on a net that is not fast):
                some item of the violation on the graze's net within 1.0 mm of the graze's middle;
  U103-EP-TIE   a connection_width item of GND whose items all lie on U103's exposed pad grown by 0.6 mm (P26's tie);
then the rest, listed and counted against the batch: GRAZE-OUT (a graze outside the scope: fast, or wide enough),
NECK (connection_width at no graze: a track-to-track neck, e.g. batch s5's ETH_RXD3 on In2), and every other type by name.
GEN_DIR: the seed tree's gen/ (graze.py and what it imports); nothing is written (PYTHONDONTWRITEBYTECODE).
Prints the scan's summary, one line an item, and "gate classes: counted N (batch M); targeted K (GRAZE-SCOPE a,
U103-EP-TIE b)"; exit 0 (judge21 decides)."""
import json, math, os, re, sys
gen, board_p, drc_p, bdrc_p = sys.argv[1:5]
sys.dont_write_bytecode = True
sys.path.insert(0, gen)
import pcbnew
import graze
IGN = {"unconnected_items", "track_dangling"}


def counted(p):
    d = json.load(open(p))
    out = []
    for key in ("violations", "schematic_parity"):
        for v in d.get(key, []):
            if v.get("type") in IGN:
                continue
            its = v.get("items", [])
            if bool(its) and all(i["description"].startswith("Zone") for i in its):
                continue
            out.append(v)
    return out


b = pcbnew.LoadBoard(board_p)
found = graze.scan(b)
fast = graze._fast(b) if hasattr(graze, "_fast") else set()
need = (lambda g: graze.need(g, fast)) if hasattr(graze, "need") else (lambda g: True)
print("graze scan (%s, md5 %s): %d grazes, %d in scope" % (
    os.path.join(gen, "graze.py"), __import__("hashlib").md5(open(os.path.join(gen, "graze.py"), "rb").read()).hexdigest()[:8],
    len(found), sum(1 for g in found if need(g))))
for g in found:
    print("   GRAZE %s %s %s on %s at (%.3f, %.3f): neck %.4f mm (%.2f w)%s" % (
        "SCOPE" if need(g) else "out  ", g["net"], g["what"], g["lname"], (g["entry"][0] + g["exit"][0]) / 2,
        (g["entry"][1] + g["exit"][1]) / 2, g["neck"], g["neck"] / g["want"], " FAST" if graze.is_fast(g["net"], fast) else ""))
ep = None
fp = b.FindFootprintByReference("U103")
if fp is not None:
    for p in fp.Pads():
        if p.GetNumber() in ("EP", "17", "33") and p.GetNetname() == "GND":
            bb = p.GetBoundingBox()
            ep = (pcbnew.ToMM(bb.GetX()) - 0.6, pcbnew.ToMM(bb.GetY()) - 0.6, pcbnew.ToMM(bb.GetRight()) + 0.6,
                  pcbnew.ToMM(bb.GetBottom()) + 0.6)
print("U103 EP grown by 0.6 mm: %s" % (("(%.2f, %.2f)-(%.2f, %.2f)" % ep) if ep else "NOT FOUND"))


def short(n):
    return n.split("/")[-1]


def cause(v):
    its = v.get("items", [])
    nets = sorted(set(short(n) for i in its for n in re.findall(r"\[([^\]]*)\]", i["description"])))
    if v.get("type") != "connection_width":
        return v.get("type"), nets
    if ep and nets == ["GND"] and all(ep[0] <= i["pos"]["x"] <= ep[2] and ep[1] <= i["pos"]["y"] <= ep[3] for i in its):
        return "U103-EP-TIE", nets
    for g in found:
        mx, my = (g["entry"][0] + g["exit"][0]) / 2, (g["entry"][1] + g["exit"][1]) / 2
        if short(g["net"]) in nets and any(math.hypot(i["pos"]["x"] - mx, i["pos"]["y"] - my) <= 1.0 for i in its):
            return ("GRAZE-SCOPE" if need(g) else "GRAZE-OUT"), nets
    return "NECK", nets


S, B = counted(drc_p), counted(bdrc_p)
n = {}
for v in S:
    c, nets = cause(v)
    n[c] = n.get(c, 0) + 1
    act = re.search(r"actual ([\d.]+) mm", v.get("description", ""))
    print("   ITEM %-12s %-18s %s%s | %s" % (c, v.get("type"), " ".join(nets), (" actual %s" % act[1]) if act else "",
                                         " ; ".join("%s (%.2f,%.2f)" % (i["description"][:60], i["pos"]["x"], i["pos"]["y"])
                                                    for i in v.get("items", []))))
for v in B:                                      # the batch's items: type and nets only (the scan is the seed's board)
    its = v.get("items", [])
    act = re.search(r"actual ([\d.]+) mm", v.get("description", ""))
    print("   BATCH %-18s %s%s" % (v.get("type"), " ".join(sorted(set(short(x) for i in its for x in re.findall(
        r"\[([^\]]*)\]", i["description"])))), (" actual %s" % act[1]) if act else ""))
print("gate classes: counted %d (batch %d); targeted %d (GRAZE-SCOPE %d, U103-EP-TIE %d); rest %s" % (
    len(S), len(B), n.get("GRAZE-SCOPE", 0) + n.get("U103-EP-TIE", 0), n.get("GRAZE-SCOPE", 0), n.get("U103-EP-TIE", 0),
    " ".join("%s %d" % kv for kv in sorted(n.items()) if kv[0] not in ("GRAZE-SCOPE", "U103-EP-TIE")) or "none"))
