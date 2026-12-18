#!/usr/bin/env python3
"""fork_fix.py SRC DST (E7, agent 23f): the pod's tools/rc3/fix_necks.py (v2e) -> the ECP5's tools/route_fix_necks.py.
Every replacement must hit exactly once."""
import sys
s = open(sys.argv[1]).read()
R = [
# ---- the header
('''"""fix_necks.py IN OUT [--no-drc] [--no-ps] -- v2e (Pod layout agent 23f, 2026-12-17; the coordinator's order "fix_necks", finish.sh's
"necks" step under DRONECHIRP_FIX_NECKS=1) same-net copper narrower than 0.127 mm made solid or opened, so KiCad's DRC
reads no connection_width item once gen's min_connection is 0.127.  KiCad's Python.
''', '''"""route_fix_necks.py IN OUT [--no-drc] [--no-ps] [--drc-json PREFIX] -- (Pod agent 23f, 2026-12-18, E7: the pod's
tools/rc3/fix_necks.py v2e, forked for the ECP5 under tools/route_*; the pod's: 2026-12-17, the coordinator's order
"fix_necks", its finish.sh's "necks" step) same-net copper narrower than 0.127 mm (0.1 mm for a track, via or pad
meeting a BGA_FANOUT rule area) made solid or opened, so KiCad's DRC reads no connection_width item once
gen/project.py's min_connection is 0.127 with its "BGA fanout escapes" rule.  KiCad's Python.

(ECP5) What the fork changes, and why:
  * the limits: route_neck_lib's (0.127 mm; 0.1 mm for a track, via or pad meeting BGA_FANOUT: the ball fields' 0.1 mm
    escapes, legal by the "BGA fanout" rule, read at a bare 0.127 as 144 of la12q_v6h's 162 KiCad items and as 195 of
    the 199 c3s1's report holds; the pours keep 0.127).  KiCad's DRC runs on a staged copy whose .kicad_pro says
    min_connection 0.127 and whose .kicad_dru holds the "BGA fanout escapes" rule (BGA_ESC_RULE, put after the "BGA
    fanout" rule when the board's own rules lack it; a .kicad_dru without "BGA fanout" is an error: nothing measured).
    A spot that is a track's own width under its limit (a 0.1 mm escape run on past BGA_FANOUT) is left as a NARROW
    TRACK, not bridged; BRIDGEs are the spot's limit wide at least.
  * pair_skew: sim/pair_skew.py is the pod's file shared byte for byte (PAIRS_BY_BOARD keyed by the repository); this
    tool reads ECP5_PAIRS' leg nets and runs it with --name DroneChirp-ECP5, whatever folder it runs from.  Its lane
    match row is printed before and after (the pod's 5.0 ps limit); a row not measured before is said so, not passed.
  * unconnected: KiCad's DRC lists at most 499 unconnected items (la12q_v6h has more), so a capped count cannot show a
    fix that splits a net: KiCad's own ratsnest (its connectivity, uncapped, the zones refilled) is counted on IN and
    on OUT too, and a growth there is a growth (OUT not written, exit 2).
  * --drc-json PREFIX writes KiCad's reports on IN and OUT (PREFIX_in.json, PREFIX_out.json).
  * a kind at KiCad's report limit (199 connection_width items) is said to be a floor.
'''),
('''import neck_lib as NL            # noqa: E402''', '''import route_neck_lib as NL      # noqa: E402

NAME = "DroneChirp-ECP5"         # (ECP5) pair_skew's board name (PAIRS_BY_BOARD, LANES) and the pair list read here
PAIR_LIST = "ECP5_PAIRS"
DRC_CAP = 199                    # KiCad's ERROR_LIMIT: at most this many items of a kind (499 clearance, unconnected)'''),
('''    """the leg nets of sim/pair_skew.py's PAIRS (read as text: KiCad's Python has no numpy for its imports)"""
    src = open(os.path.join(M, "sim", "pair_skew.py")).read()
    s = src[src.index("PAIRS = ["):src.index("ECP5_PAIRS = [")]
    return set(re.findall(r'\\(\\s*"([^"]+)",\\s*"[^"]+",\\s*\\[', s))''',
 '''    """the leg nets of sim/pair_skew.py's ECP5_PAIRS (read as text: KiCad's Python has no numpy for its imports); (ECP5)
    none found is an error, not an empty list"""
    src = open(os.path.join(M, "sim", "pair_skew.py")).read()
    s = src[src.index(PAIR_LIST + " = ["):src.index("PAIRS_BY_BOARD = {")]
    if '"%s": %s' % (NAME, PAIR_LIST) not in src:
        raise SystemExit("route_fix_necks: sim/pair_skew.py's PAIRS_BY_BOARD does not map %s to %s" % (NAME, PAIR_LIST))
    nets = set(re.findall(r'\\(\\s*"([^"]+)",\\s*"[^"]+",\\s*\\[', s))
    if not nets:
        raise SystemExit("route_fix_necks: no leg net found in sim/pair_skew.py's %s" % PAIR_LIST)
    return nets


BGA_RULE = \'(rule "BGA fanout"\\n\'
BGA_ESC_RULE = (\'(rule "BGA fanout escapes"\\n    (constraint connection_width (min %gmm))\\n\'
                \'    (condition "A.Type != \\\'Zone\\\' && A.intersectsArea(\\\'BGA_FANOUT\\\')"))\\n\' % NL.BGA_NECK)


def dru_bga(text):
    """(ECP5) the .kicad_dru with gen/project.py's "BGA fanout escapes" rule (connection_width BGA_NECK for the tracks,
    vias and pads meeting BGA_FANOUT), put after its "BGA fanout" rule when it lacks it"""
    if \'(rule "BGA fanout escapes"\' in text:
        return text
    k = text.find(BGA_RULE)
    if k < 0:
        raise SystemExit("route_fix_necks: the .kicad_dru has no \\"BGA fanout\\" rule: the BGA escapes' limit is unknown")
    end = text.find("))\\n", text.find("(condition", k)) + 3
    return text[:end] + BGA_ESC_RULE + text[end:]'''),
# ---- KiCad's DRC: the staged rules
('''        if min_conn is not None:
            pj = os.path.join(t, "b.kicad_pro")
            d = json.load(open(pj))
            d["board"]["design_settings"]["rules"]["min_connection"] = min_conn
            json.dump(d, open(pj, "w"), indent=2)''',
 '''        if min_conn is not None:
            pj = os.path.join(t, "b.kicad_pro")
            d = json.load(open(pj))
            d["board"]["design_settings"]["rules"]["min_connection"] = min_conn
            json.dump(d, open(pj, "w"), indent=2)
            dj = os.path.join(t, "b.kicad_dru")
            if not os.path.exists(dj):
                raise SystemExit("route_fix_necks: no .kicad_dru beside %s" % board_path)
            txt = dru_bga(open(dj).read())       # read before the write truncates it
            open(dj, "w").write(txt)'''),
# ---- pair_skew's name
('''    name = os.path.basename(os.path.dirname(os.path.dirname(os.path.realpath(ps))))
''', '''    name = NAME                                 # (ECP5) the ECP5's pairs whatever folder this runs from
'''),
# ---- bridge widths at the spot's limit
('''        bw = max(NL.MIN_NECK, min(0.20, width_of(O)))''', '''        bw = max(O.lim, min(0.20, width_of(O)))'''),
('''        bw = max(NL.MIN_NECK, min(0.20, width_of(X), width_of(Y)))''', '''        bw = max(min(X.lim, Y.lim), min(0.20, width_of(X), width_of(Y)))'''),
# ---- the gate's list: confirmed under the join's own limit
('''        sp = [s for s in spots(n, j.layer) if math.dist(s[1], p) < 0.4]
        if not sp or any(''', '''        sp = [s for s in spots(n, j.layer) if math.dist(s[1], p) < 0.4 and s[0] < j.lim]
        if not sp or any('''),
# ---- the start: the report's limit, the ratsnest on IN, the lane row
('''    cw0 = [v for v in d0["violations"] if v["type"] == "connection_width"]
    print("fix_necks: %s: KiCad (min_connection %.3f): %d connection_width item(s), %d unconnected, %d other violation(s)"
          % (src, NL.MIN_NECK, len(cw0), u0, len(d0["violations"]) - len(cw0)), flush=True)
    ps0 = run_ps(src, "before") if "--no-ps" not in a else None
    if ps0 is None and "--no-ps" not in a:
        print("fix_necks: pair_skew could not run on IN: nothing done, OUT not written", flush=True)
        return 2''',
 '''    cw0 = [v for v in d0["violations"] if v["type"] == "connection_width"]
    print("fix_necks: %s: KiCad (min_connection %.3f, %.3f in BGA_FANOUT): %d connection_width item(s)%s, %d unconnected%s, "
          "%d other violation(s)" % (src, NL.MIN_NECK, NL.BGA_NECK, len(cw0), " (KiCad's limit: a floor)" if len(cw0) >= DRC_CAP
                                    else "", u0, " (KiCad's limit: a floor)" if u0 >= 499 else "",
                                    len(d0["violations"]) - len(cw0)), flush=True)
    jout = a[a.index("--drc-json") + 1] if "--drc-json" in a else None
    if jout and drc_on:
        json.dump(d0, open(jout + "_in.json", "w"), indent=1)
    b0 = pcbnew.LoadBoard(src)                      # (ECP5) KiCad's ratsnest on IN, zones refilled: uncapped
    pcbnew.ZONE_FILLER(b0).Fill(b0.Zones())
    rn0 = links(b0)
    HELD.append(b0)
    print("fix_necks: KiCad's ratsnest on IN (refilled): %d unconnected link(s)" % rn0, flush=True)
    ps0 = run_ps(src, "before") if "--no-ps" not in a else None
    if ps0 is None and "--no-ps" not in a:
        print("fix_necks: pair_skew could not run on IN: nothing done, OUT not written", flush=True)
        return 2
    if ps0 is not None:
        print("fix_necks: pair_skew on IN: %s" % lane_txt(ps0), flush=True)'''),
# ---- the rounds: the ratsnest too
('''        d1 = kicad_drc(dst, NL.MIN_NECK)
        u1 = len(d1.get("unconnected_items", []))''', '''        d1 = kicad_drc(dst, NL.MIN_NECK)
        u1 = len(d1.get("unconnected_items", []))
        rn1 = links(b)                              # (ECP5) b as saved: refilled by save()'''),
('''        print("fix_necks: DRC round %d: connection_width %d -> %d, unconnected %d -> %d, %d new violation(s)" % (
            rnd, len(cw0), len(cw1), u0, u1, len(new)), flush=True)
        if not new and u1 <= u0:
            break''', '''        print("fix_necks: DRC round %d: connection_width %d -> %d, unconnected %d -> %d (ratsnest %d -> %d), %d new "
              "violation(s)" % (rnd, len(cw0), len(cw1), u0, u1, rn0, rn1, len(new)), flush=True)
        if not new and u1 <= u0 and rn1 <= rn0:
            break'''),
# ---- the end: the ratsnest, the reports, the lane row
('''        d2 = kicad_drc(dst, NL.MIN_NECK)
        u2 = len(d2.get("unconnected_items", []))''', '''        d2 = kicad_drc(dst, NL.MIN_NECK)
        u2 = len(d2.get("unconnected_items", []))
        rn2 = links(b)
        if jout:
            json.dump(d2, open(jout + "_out.json", "w"), indent=1)'''),
('''        print("fix_necks: %d fixed; KiCad on OUT: connection_width %d -> %d, unconnected %d -> %d, violations %d -> %d" % (
            len(fixes), len(cw0), len(cw2), u0, u2, len(d0["violations"]), len(d2["violations"])))''',
 '''        print("fix_necks: %d fixed; KiCad on OUT: connection_width %d -> %d%s, unconnected %d -> %d (ratsnest %d -> %d), "
              "violations %d -> %d" % (len(fixes), len(cw0), len(cw2), " (KiCad's limit: a floor)" if len(cw2) >= DRC_CAP else "",
                                       u0, u2, rn0, rn2, len(d0["violations"]), len(d2["violations"])))'''),
('''        if u2 > u0:
            os.remove(dst)
            print("fix_necks: KiCad's unconnected count grew: OUT not written")
            return 2''', '''        if u2 > u0 or rn2 > rn0:
            os.remove(dst)
            print("fix_necks: KiCad's unconnected count grew (DRC %d -> %d, ratsnest %d -> %d): OUT not written" % (
                u0, u2, rn0, rn2))
            return 2'''),
('''        bad = ps_problems(ps0, ps1)
''', '''        print("fix_necks: pair_skew on OUT: %s" % lane_txt(ps1), flush=True)
        bad = ps_problems(ps0, ps1)
'''),
# ---- a spot that is a track's own width: left and said so, not bridged
('''        if X is None or Y is None:
            left.append("UNLOCATED " + desc)
            continue
        cl = max(T(x.obj.GetOwnClearance(L)) for x in (X, Y))''', '''        if X is None or Y is None:
            left.append("UNLOCATED " + desc)
            continue
        own = [width_of(x) for x in (X, Y) if x.kind == "trk"]
        if own and min(own) < min(X.lim, Y.lim) and w >= min(own) - 0.002:
            # (ECP5) the spot is a track's own width, under the limit there (a 0.1 mm escape run on past BGA_FANOUT): a
            # bridge cannot widen it; the track is to be widened or the area to cover it
            left.append("NARROW TRACK " + desc + "  (a %.3f mm track's own width, under the %.3f mm limit here)" % (
                min(own), min(X.lim, Y.lim)))
            continue
        cl = max(T(x.obj.GetOwnClearance(L)) for x in (X, Y))'''),
# ---- helpers
('''def ps_rows(d):''', '''def links(board):
    """(ECP5) KiCad's ratsnest: the board's unconnected links, uncapped (its connectivity, as the zones stand)"""
    board.BuildConnectivity()
    return board.GetConnectivity().GetUnconnectedCount(False)


def lane_txt(d):
    """(ECP5) pair_skew's lane-match row(s): mismatch, limit, verdict, or not measured and why"""
    out = []
    for ln in d.get("lanes", []):
        if ln.get("mismatch_ps") is None:
            out.append("%s: NOT MEASURED (%s)" % (ln.get("row", "lane match")[:10], str(ln.get("error", "?"))[:160]))
        else:
            out.append("%s: %.2f ps against %.1f, %s" % (ln.get("row", "lane match")[:10], ln["mismatch_ps"],
                                                       ln.get("limit_ps", 5.0), "PASS" if ln.get("pass") else "FAIL"))
    return "; ".join(out) or "no lane-match row"


def ps_rows(d):'''),
]
for old, new in R:
    n = s.count(old)
    if n != 1:
        raise SystemExit("fork_fix: %d hits for %r" % (n, old[:90]))
    s = s.replace(old, new)
open(sys.argv[2], "w").write(s)
print("fork_fix: %d replacements -> %s" % (len(R), sys.argv[2]))
