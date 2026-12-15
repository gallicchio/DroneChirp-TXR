#!/usr/bin/env python3
"""near_audit.py BOARD_PI_JSON [PLACEMENT_JSON] [--move REF:dx,dy[,rot] ...] [--json OUT] [--report]
-- (Pod layout agent 23f, 2026-12-15; the coordinator's ruling on the placement audit) gen/rc3_place.py's proximity rules
against a placement.  Run it on every placement change, as tools/rc3/move_check.py is: the 6 mm cold-end grow
(tools/rc3/grow.py, placement 8f -> 8f_g6) moved C482 from 2.19 mm to 7.98 mm off C418 (its NEAR reach 2.5 mm) with
nothing to see it, and the router then reached C482 by a 140 mm run beside G1_SP.

    BOARD_PI_JSON   a board's pi JSON (sim/pi/extract.py; frame board + 25): its pads, and its footprints' rows
    PLACEMENT_JSON  the placement to audit (tools/rc3/placement_rc3_*.json).  Each part's pads are carried from the board
                    to the placement's row: turned by the change of rotation about the part's origin and, if the part
                    changed face, mirrored left-right first (KiCad's flip: x -> -x about the origin, rotation -> 180 -
                    rotation), as pcbnew does it.  Without it the board's own pads are audited.
    --move          a move on top, as move_check.py takes it: REF:dx,dy[,rot] (board mm, rot added, degrees CCW)
    --json          every row, measured
    --report        print only; exit 0 always

Gated (exit 1 if any fails):
  NEAR    each row (ref, host[.pin], net, reach, faces, gap): the part's pad on the net to the host's pad on the net,
          centre to centre (the nearest pair; the first pads by number when the net is "*"), at most reach; and the part
          on a face the row allows.  A row whose ref or host is not on the board is skipped and listed (one table serves
          every netlist revision).
  NTC     each NTC's centre at its chip's centre + (offset, 0) within 0.05 mm (T2: within 1.2 mm of the centre).
Listed, not gated:
  anchors HEAT, SWITCHES, CONVERTERS, SENSORS rows of rc3_place: a part away from its written spot (after the grow the
          placement's _grow note gives), with the tools/rc3/moves_*.json files that name it (a recorded move) or
          "no moves file" (look it up: tools/rc3/place_r10.py moves some without one)."""
import json, math, os, re, sys, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "gen"))
import rc3_place as RP                                                    # noqa: E402

O = 25.0
EPS = 0.005
NTC_TOL = 0.05


def sn(n):
    """a pad's net as rc3_place names it: the last sheet path element, Net-(...) whole, {slash} as /"""
    n = n.replace("{slash}", "/")
    i = n.rfind("/Net-(")
    if i >= 0:
        return n[i + 1:]
    return n if n.startswith("Net-(") else n.split("/")[-1]


def turn(vx, vy, deg):
    t = math.radians(deg)
    return vx * math.cos(t) + vy * math.sin(t), -vx * math.sin(t) + vy * math.cos(t)


def main(argv):
    args, moves, jout, report = [], [], None, False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--move":
            moves.append(argv[i + 1]); i += 2; continue
        if a == "--json":
            jout = argv[i + 1]; i += 2; continue
        if a == "--report":
            report = True; i += 1; continue
        args.append(a); i += 1
    B = json.load(open(args[0]))
    PL = json.load(open(args[1])) if len(args) > 1 else None
    fps = {f["ref"]: f for f in B["fps"]}
    pads = collections.defaultdict(list)
    for p in B["pads"]:
        pads[p["ref"]].append(dict(num=p["num"], net=p["net"], x=p["x"] - O, y=p["y"] - O))
    place = {r: [f["x"] - O, f["y"] - O, f["rot"], f["side"]] for r, f in fps.items()}
    if PL is not None:                                    # carry each part's pads to its row in the placement audited
        for ref, row in PL["place"].items():
            if ref not in fps or ref not in pads:
                continue
            f = fps[ref]
            x0, y0, r0, s0 = f["x"] - O, f["y"] - O, f["rot"], f["side"]
            x1, y1, r1, s1 = row[0], row[1], row[2], row[3]
            for p in pads[ref]:
                vx, vy = p["x"] - x0, p["y"] - y0
                rr = r0
                if s1 != s0:
                    vx, rr = -vx, 180.0 - r0
                vx, vy = turn(vx, vy, r1 - rr)
                p["x"], p["y"] = x1 + vx, y1 + vy
            place[ref] = [x1, y1, r1, s1]
    for mv in moves:
        ref, v = mv.split(":")
        v = [float(t) for t in v.split(",")]
        dx, dy, dr = v[0], v[1], (v[2] if len(v) > 2 else 0.0)
        x0, y0 = place[ref][:2]
        for p in pads[ref]:
            vx, vy = turn(p["x"] - x0, p["y"] - y0, dr)
            p["x"], p["y"] = x0 + dx + vx, y0 + dy + vy
        place[ref] = [x0 + dx, y0 + dy, place[ref][2] + dr, place[ref][3]]

    rows, fails, skipped = [], [], []
    for ref, host, net, reach, faces, gap in RP.NEAR:
        hpin = None
        if "." in host:
            host, hpin = host.split(".", 1)
        tag = "%s at %s%s (%s)" % (ref, host, "." + hpin if hpin else "", net)
        if ref not in pads or host not in pads:
            skipped.append(tag + ": not on this board"); continue
        want = net.replace("{slash}", "/")
        if net == "*":
            hp = sorted(pads[host], key=lambda p: p["num"])[:1]
            mp = sorted(pads[ref], key=lambda p: p["num"])[:1]
        else:
            hp = [p for p in pads[host] if sn(p["net"]) == want and (hpin is None or p["num"] == hpin)]
            mp = [p for p in pads[ref] if sn(p["net"]) == want]
        if not hp or not mp:
            skipped.append(tag + ": no pad on the net (host %d, part %d)" % (len(hp), len(mp))); continue
        d, a, b = min(((math.hypot(a["x"] - b["x"], a["y"] - b["y"]), a, b) for a in hp for b in mp), key=lambda t: t[0])
        side = place[ref][3]
        why = []
        if d > reach + EPS:
            why.append("%.2f mm pad to pad, over its reach %.1f by %.2f" % (d, reach, d - reach))
        if side not in faces:
            why.append("on %s, the row allows %s" % (side, faces))
        r = dict(rule="NEAR", ref=ref, host=host + "." + a["num"], net=net, reach=reach, faces=faces, d=round(d, 3),
                 side=side, ok=not why, why="; ".join(why), part_pad=(round(b["x"], 2), round(b["y"], 2)),
                 host_pad=(round(a["x"], 2), round(a["y"], 2)))
        rows.append(r)
        if why:
            fails.append("NEAR  %s: %s" % (tag, r["why"]))
    for ref, (host, dx) in RP.NTC.items():
        if ref not in place or host not in place:
            skipped.append("NTC %s at %s: not on this board" % (ref, host)); continue
        hx, hy = place[host][:2]
        x, y = place[ref][:2]
        off = math.hypot(x - (hx + dx), y - hy)
        ok = off <= NTC_TOL
        rows.append(dict(rule="NTC", ref=ref, host=host, d=round(math.hypot(x - hx, y - hy), 3), off=round(off, 3), ok=ok))
        if not ok:
            fails.append("NTC   %s: %.2f mm from %s's centre + (%+.1f, 0) (centre to centre %.2f; T2: within 1.2)" % (
                ref, off, host, dx, math.hypot(x - hx, y - hy)))

    # anchors (listed): the written spot, after the grow the placement records
    grow = None
    note = (PL or {}).get("_grow", "")
    m = re.search(r"grown ([0-9.]+) mm \(y from ([0-9.]+) down", note or "")
    if m:
        grow = (float(m.group(2)), float(m.group(1)))
    recorded = collections.defaultdict(list)
    for fn in sorted(os.listdir(HERE)):
        if fn.startswith("moves_") and fn.endswith(".json"):
            try:
                mj = json.load(open(os.path.join(HERE, fn)))
            except ValueError:
                continue
            for mv in (mj.get("moves", []) if isinstance(mj, dict) else mj):
                if isinstance(mv, list) and mv and isinstance(mv[0], str):
                    recorded[mv[0]].append(fn)
    for fn in ("place_r10.py",):                          # revision 10's own moves (the UBLOX jacks' displaced parts)
        try:
            txt = open(os.path.join(HERE, fn)).read()
        except OSError:
            continue
        for ref in set(re.findall(r"\b[A-Z]{1,2}\d{3}\b", txt)):
            recorded[ref].append(fn)
    anchors, moved = [], []
    for tab, items in (("HEAT", {r: (x, y, rot, "B") for r, (x, y, rot) in RP.HEAT.items()}),
                       ("SWITCHES", RP.SWITCHES), ("CONVERTERS", RP.CONVERTERS),
                       ("SENSORS", {r: (x, y, None, None) for r, (x, y) in RP.SENSORS.items()})):
        for ref, (x, y, rot, side) in items.items():
            if ref not in place:
                continue
            if grow and y >= grow[0]:
                y += grow[1]
            q = place[ref]
            d = math.hypot(q[0] - x, q[1] - y)
            bad = d > 0.01 or (rot is not None and abs(((q[2] - rot + 180) % 360) - 180) > 0.1) or \
                (side is not None and q[3] != side)
            anchors.append(ref)
            if bad:
                moved.append("%-10s %-5s %.2f mm from its written spot%s: written (%.3f, %.3f, %s, %s), now (%.3f, %.3f, "
                             "%s, %s); %s" % (tab, ref, d, " (after the grow)" if grow else "", x, y, rot, side, q[0], q[1],
                                              q[2], q[3], ", ".join(recorded.get(ref, [])) or "no moves file"))

    print("near_audit: %s%s%s" % (args[0], (" carried to " + args[1]) if PL is not None else "",
                                  (" with " + " ".join(moves)) if moves else ""))
    n_near = sum(1 for r in rows if r["rule"] == "NEAR")
    print("%s  NEAR: %d rows measured, %d over their reach or on a face their row does not allow (%d skipped)" % (
        "PASS" if not any(f.startswith("NEAR") for f in fails) else "FAIL", n_near,
        sum(1 for f in fails if f.startswith("NEAR")), len([s for s in skipped if not s.startswith("NTC")])))
    print("%s  NTC: %d of %d at their rule's spot" % ("PASS" if not any(f.startswith("NTC") for f in fails) else "FAIL",
                                                     sum(1 for r in rows if r["rule"] == "NTC" and r["ok"]),
                                                     sum(1 for r in rows if r["rule"] == "NTC")))
    for f in fails:
        print("   " + f)
    for s in skipped:
        print("   (skipped) " + s)
    print("info  anchors: %d of %d at their written spot%s" % (len(anchors) - len(moved), len(anchors),
                                                              " (after the grow: y from %.1f down + %.1f)" % grow if grow else ""))
    for s in moved:
        print("   " + s)
    if jout:
        json.dump(dict(rows=rows, fails=fails, skipped=skipped, anchors_moved=moved), open(jout, "w"), indent=1)
    return 1 if (fails and not report) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
