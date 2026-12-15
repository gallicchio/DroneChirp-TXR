#!/usr/bin/env python3
"""r10_gen.py GENDIR -- (pod agent 24, 2026-12-11) RC3 netlist revision 10's board code, applied to a line's gen copy
(build/rc3/a23/gen_g101m and its kin for the 9f line; gen/ itself carries it already): idempotent string edits, each
checked, so the same script serves gen/ (nothing to do) and any copy that forked before revision 10.

  rc3_split.py     copied from gen/ (the splitters' rows and planned RF copper)
  revb_plan.py     front_end(lane, chips, r10=False, q501_9f=False): the old jack-to-C?01 line and D?01's ground via
                   left to rc3_split when r10.  (A copy whose R803 via / C827 escape are 9f's keeps them: 9f's line.)
  routes.py        revb_copper: r10 from J703's pad, front_end's flags, rc3_split's copper after shift_items;
                   GNSS_RF and GNSS_VICTIMS gain SM1 SM2 SP SU UB; GNSS_JACKS adds J703/J803 to the jack keep
  tune.py          the meanders' P29 victims and jacks, the same
  rc3_supply.py    POURS_R10 (Q504's pour round J703) applied when the netlist has J703; Q501's 9f pour when Q501
                   stands at 9f's site
  rf_launch.py     LAUNCH_SMAS adds J703/J803 (their launch voids)
  silk.py          R10_LABELS (ANT A/B, UBLOX A/B, SAMP A/B TP) when J703 is on the board
  lanes.py         the table's variant rows: "q501_9f" (Q501 at 9f's site) and "r10" (J703 in the netlist)
  rc3_lanes.json   "r10": P2C_CLK with its In3 box beside TX1 ending at y 38.4 (the copy's own row, its box checked;
                   it needs the copy's TX1 to be v2, which both lines' copies are); "q501_9f" (gen/'s RX1, LOOP1,
                   REFCLK) on a 9e copy only (one whose revb_plan has 9e's R803 via)
  revb_plan.py     (9e copies) R803's ground via and C827's escape follow Q501's site, as gen/'s
  rework.py        gen/'s (DRONECHIRP_REWORK_KEEP_RAILS, the rail-preserving rework, off unless set; revision 10's
                   rules: SRC's copper in a new launch box or a re-routed lane's reserve goes), if the copy's is gen/'s
                   less those blocks
  rc3_split_bias.json  copied from gen/ (the bias's skeletons, Phase 2)
  rc3_split_close.json copied from gen/ when there (each line's closure rows, laid only on its SRC: close_rows), or
                   from DRONECHIRP_R10_CLOSE_FILE when set (a recipe's own table)
  lanes.py         (also) R.lane_reserves, each laid lane's reserve boxes, for rework.py
  rc3_lanes.json   (also) "r10" TX0: the copy's own row, its trombone's reserve moved east (TX0_R10_RESERVE)
  decap_plan.py    C280's dangling ground stub dropped (agent 23's g10.2 change; C280.2 joins C281.2 by a B row)
  routes.py        (also) gen/'s cml_lobe and supply_pours' r10 flag (+2V5_CML's In2 stem round the lane-1 heater
                   link's crossing, revision 10 only: one filled piece)
  routes.py        (also) gen/'s DRONECHIRP_ROUTER_KEEPOUT block after launch_keepout (opt-in router keep-out boxes) and
                   gen/'s DRONECHIRP_R10_CLOSE_AT=import block just after the import (opt-in: the closure rows laid there)
  routing.py       gen/'s halo block (and its fallback's print, "halo: NET walled with the halo"): DRONECHIRP_HALO_TX=1 (TX0/TX1's tracks stand 0.55 mm off on their layer while
                   any other net but ground is routed; off unless set)
  routing.py       (also) DRONECHIRP_HALO_GNSS=1 (the GNSS RF nets' tracks stand 1.0 mm off on their layer while any other net but
                   ground is routed; off unless set), by tools/rc3/halo_gnss_patch.py's edits
  rc3_slow.json    the slow rows cut out of J703's / J803's launch boxes, Q504's revision-10 pour (B.Cu) and the bias's
                   room (tools/rc3/cut_box.py; the coordinator's ruling: the line copies only)
Exit 1 if an edit's anchor text is missing (a copy too far from gen/ for this script: do it by hand)."""
import collections, copy, json, os, re, shutil, sys

M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
GEN = os.path.join(M, "gen")


# TX0's trombone room in revision 10 (board mm, F.Cu): east of its F.Cu run down x 15.3-16.0, short of SH725's fence
# (x 19.9); the old room (x 8.5-15.0, y 45.0-56.5) holds the bias's limiter, U752 and BU's parts.  Laid only with J703
# (rc3_lanes.json "r10", gen/lanes.py)
TX0_R10_RESERVE = [[15.9, 44.0, 19.6, 57.2]]
TX0_R10_NOTE = ("  (RC3 netlist revision 10, pod agent 24, 2026-12-11; the coordinator's ruling) the trombone's reserve "
                "east of the F.Cu run: x 15.9-19.6, y 44.0-57.2; SRC's copper there goes (gen/rework.py, rule b) and the "
                "stitch step refills what the trombone leaves")


def edit(path, steps, log):
    s = open(path).read()
    s0 = s
    for name, done, old, new in steps:
        if done in s:
            log("  %s: %s already" % (os.path.basename(path), name))
            continue
        if old not in s:
            raise SystemExit("r10_gen: %s: no anchor for %s" % (path, name))
        s = s.replace(old, new, 1)
        log("  %s: %s" % (os.path.basename(path), name))
    if s != s0:
        open(path + ".tmp", "w").write(s)
        os.replace(path + ".tmp", path)


def block(src, start, end):
    """The text of gen/'s file from the line starting `start` through the line containing `end`."""
    a = src.index(start)
    b = src.index(end, a) + len(end)
    return src[a:b]


def main():
    d = os.path.abspath(sys.argv[1])
    log = print
    same = os.path.samefile(d, GEN)
    if not same:
        for f in ("rc3_split.py", "rc3_split_bias.json"):
            shutil.copy2(os.path.join(GEN, f), os.path.join(d, f))
            log("  %s: copied from gen/" % f)
        # (2026-12-12, the f9 recipe) DRONECHIRP_R10_CLOSE_FILE names another table (a recipe's own, planned on its SRC)
        cf = os.environ.get("DRONECHIRP_R10_CLOSE_FILE") or os.path.join(GEN, "rc3_split_close.json")
        if os.path.exists(cf):                                          # (the closure rows, rc3_split.close_rows)
            shutil.copy2(cf, os.path.join(d, "rc3_split_close.json"))
            log("  rc3_split_close.json: copied from %s" % ("gen/" if cf == os.path.join(GEN, "rc3_split_close.json") else cf))
    g_rp = open(os.path.join(GEN, "revb_plan.py")).read()
    g_rs = open(os.path.join(GEN, "routes.py")).read()
    g_s3 = open(os.path.join(GEN, "rc3_supply.py")).read()
    g_sk = open(os.path.join(GEN, "silk.py")).read()
    edit(os.path.join(d, "revb_plan.py"), [
        ("front_end's flags", "def front_end(lane, chips, r10=False, q501_9f=False):",
         "def front_end(lane, chips):\n", "def front_end(lane, chips, r10=False, q501_9f=False):\n"),
        ("the old jack line (r10)", "    if not r10:\n        t(J, [jack,",
         "    t(J, [jack, mx((xd, JACK_PIN[1]), lane)",
         "    if not r10:\n        t(J, [jack, mx((xd, JACK_PIN[1]), lane)"),
        ("D?01's old ground via (r10)", "    if not r10:                        # (revision 10: D?01",
         '''    t("GND", [mx((xd, JACK_PIN[1] + 0.97), lane), mx((gx, JACK_PIN[1] + 0.97), lane)], W_GND)
    v("GND", mx((gx, JACK_PIN[1] + 0.97), lane))''',
         '''    if not r10:                        # (revision 10: D?01 is gen/rc3_split's, with its own ground via)
        t("GND", [mx((xd, JACK_PIN[1] + 0.97), lane), mx((gx, JACK_PIN[1] + 0.97), lane)], W_GND)
        v("GND", mx((gx, JACK_PIN[1] + 0.97), lane))'''),
    ], log)
    nine_e = "(57.7, 48.42)" not in open(os.path.join(d, "revb_plan.py")).read()
    if nine_e:
        r803_old = 't("GND", [mx((22.3, 48.42), lane), mx((22.3, 49.1), lane)], W_GND); v("GND", mx((22.3, 49.1), lane))\n'
        c827_old = 'esc("C827", "1", "G1_INJP", [(0.0, 0.55)])\n'
        edit(os.path.join(d, "revb_plan.py"), [
            ("R803's ground via by Q501's site", "    if lane == 1 and q501_9f:", "    " + r803_old,
             block(g_rp, "    if lane == 1 and q501_9f:", "        " + r803_old)),
            ("C827's escape by Q501's site", '        q9f = pin("Q501", "2")[0] < 65.0', "    " + c827_old,
             block(g_rp, '    try:\n        q9f = pin("Q501"', "        " + c827_old)),
        ], log)
    edit(os.path.join(d, "routes.py"), [
        ("revb_copper's r10 and q501 flags", "r10 = (\"J703\", \"1\") in pads.xy",
         '''    cu = []
    for lane in (0, 1):
        parts, c, exit_ = RVB.front_end(lane, chips)''',
         '''    cu = []
    r10 = ("J703", "1") in pads.xy          # (RC3 netlist revision 10: the on-board splitters, gen/rc3_split)
    import rc3_supply as _S3q
    q9f = REV.RC3 and _S3q.q501_at_9f(xy0)
    for lane in (0, 1):
        parts, c, exit_ = RVB.front_end(lane, chips, r10=r10, q501_9f=q9f)'''),
        ("rc3_split's copper", "cu += rc3_split.copper(lane",
         '''    cu = _O.shift_items(cu)
    ns = nv = 0''',
         '''    cu = _O.shift_items(cu)
    if r10:                                 # (revision 10) the splitters' RF copper, board mm from the pads as placed
        import rc3_split
        for lane in (0, 1):
            cu += rc3_split.copper(lane, lambda r, n: pads.xy[(r, n)])
    ns = nv = 0'''),
        ("GNSS_RF", '"SM1", "SM2", "SP", "SU", "UB")}',
         '''GNSS_RF = {"G%d_%s" % (lane, n) for lane in (0, 1) for n in ("JACK", "N1", "O1", "P", "O3", "D")}''',
         block(g_rs, "GNSS_RF = {", "(revision 10: the splitter)")),
        ("GNSS_VICTIMS and GNSS_JACKS", "GNSS_JACKS = (",
         '''GNSS_VICTIMS = ("JACK", "N1", "S0", "A0")   # each lane's input, jack to its first LNA (G<lane>_...; gen/sch_gnss.lane)''',
         block(g_rs, "GNSS_VICTIMS = (", "a ref not on the board is skipped)")),
        ("the jack keep's refs", "    for ref in GNSS_JACKS:",
         '''    for ref in ("J701", "J801"):
        if ref in pads.centre:
            x, y = pads.centre[ref]
            jack.update''',
         '''    for ref in GNSS_JACKS:
        if ref in pads.centre:
            x, y = pads.centre[ref]
            jack.update'''),
        # (pod agent 24, 2026-12-13; the coordinator's ruling on the +2V5_CML find) gen/'s cml_lobe: on a revision-10
        # netlist the +2V5_CML stem's west edge takes a lobe past the lane-1 heater link's In2 crossing (one filled piece)
        ("+2V5_CML's lobe (cml_lobe)", "def cml_lobe(poly):",
         "def supply_pours(R):\n    for net, poly in IN2_POURS.items():\n        polys = [poly] + IN2_EXTRA.get(net, [])\n",
         block(g_rs, "# (pod agent 24, 2026-12-13; the coordinator's ruling on the +2V5_CML find)",
               "        polys = [poly] + IN2_EXTRA.get(net, [])") + "\n"),
        ("supply_pours' revision-10 flag", "    supply_pours(R, r10=REV.RC3",
         "    supply_pours(R)\n",
         "    supply_pours(R, r10=REV.RC3 and (\"J703\", \"1\") in pads.xy)      # (revision 10: +2V5_CML's lobe, cml_lobe)\n"),
        # (pod agent 24, 2026-12-12) gen/'s DRONECHIRP_ROUTER_KEEPOUT (opt-in boxes no routed track or via enters)
        ("the router keep-out (DRONECHIRP_ROUTER_KEEPOUT)", "DRONECHIRP_ROUTER_KEEPOUT",
         "    launch_keepout(R, pads)                      # after the fence vias (planned), before any routed net\n",
         "    launch_keepout(R, pads)                      # after the fence vias (planned), before any routed net\n"
         + block(g_rs, "    # (pod agent 24, 2026-12-12; the coordinator's f9 / e9 swap) DRONECHIRP_ROUTER_KEEPOUT",
                 "% (_x0, _y0, _x1, _y1), flush=True)") + "\n"),
        # (pod agent 24, 2026-12-12) gen/'s DRONECHIRP_R10_CLOSE_AT=import (the closure rows laid just before the import)
        ("the closure rows at the import (DRONECHIRP_R10_CLOSE_AT)", "DRONECHIRP_R10_CLOSE_AT",
         "        RW.run(R, pads, rework[0], rework[1])\n",
         "        RW.run(R, pads, rework[0], rework[1])\n"
         + block(g_rs, "        # (pod agent 24, 2026-12-12; revision 10's closure rows) DRONECHIRP_R10_CLOSE_AT=import",
                 '                print("   CLOSURE ROW REFUSED: " + r_, flush=True)') + "\n"),
    ], log)
    edit(os.path.join(d, "tune.py"), [
        ("the meanders' victims", '"SM1", "SM2", "SP", "SU", "UB")   # (RC3 netlist revision 10)',
         '''GNSS_VICTIMS = ("JACK", "N1", "S0", "A0")     # P29 (gen/routes.gnss_keepouts): each lane's input, jack to first LNA''',
         '''GNSS_VICTIMS = ("JACK", "N1", "S0", "A0",     # P29 (gen/routes.gnss_keepouts): each lane's input, jack to first LNA
                "SM1", "SM2", "SP", "SU", "UB")   # (RC3 netlist revision 10) the splitter's arms and outputs'''),
        ("the meanders' jacks", '("J701", "J801", "J703", "J803"):     # (J?03',
         '''            if fp.GetReference() in ("J701", "J801"):''',
         '''            if fp.GetReference() in ("J701", "J801", "J703", "J803"):     # (J?03: revision 10's UBLOX jacks)'''),
    ], log)
    edit(os.path.join(d, "rc3_supply.py"), [
        ("POURS_R10 and q501_at_9f", "POURS_R10 = {",
         '''    "Q504": [(3.0, 41.5), (12.4, 41.5), (12.4, 55.0), (8.7, 55.0), (8.7, 57.4), (3.0, 57.4)],
}
''',
         '''    "Q504": [(3.0, 41.5), (12.4, 41.5), (12.4, 55.0), (8.7, 55.0), (8.7, 57.4), (3.0, 57.4)],
}
''' + block(g_s3, "# (RC3 netlist revision 10, pod agent 24, 2026-12-11; the coordinator's ruling: Q504's pour",
            "        return False\n")),
        ("the pours' revision-10 switch", '    if netof("J703", "1"):',
         '''    for q, pts in POURS.items():
        try:
            pin(q, "2")''',
         block(g_s3, '    if netof("J703", "1"):', '        POURS["Q501"] = POUR_Q501_9F\n') + '''    for q, pts in POURS.items():
        try:
            pin(q, "2")'''),
    ], log)
    edit(os.path.join(d, "rf_launch.py"), [
        ("the UBLOX jacks' launches", '"J703", "J803")',
         'LAUNCH_SMAS = ("J201", "J301", "J701", "J801")',
         'LAUNCH_SMAS = ("J201", "J301", "J701", "J801", "J703", "J803")'),
    ], log)
    _silk(d, g_sk, log)
    _lanes(d, nine_e, log)
    _rework(d, log)
    _bulge(d, same, log)
    if not same:
        _decap_c280(d, log)
        _slow_cut(d, log)
    log("r10_gen: %s is revision 10's" % d)


def _rework(d, log):
    """rework.py: gen/'s, if the copy's is gen/'s without the KEEP_RAILS block and revision 10's SRC rules (a) and (b)
    (checked by removing them from gen/'s)."""
    p, g = os.path.join(d, "rework.py"), os.path.join(GEN, "rework.py")
    s, gs = open(p).read(), open(g).read()
    if s == gs:
        log("  rework.py: already gen/'s")
        return
    strip = gs
    strip = strip.replace(block(gs, "\n\nKEEP_NEAR = 1.5", "for e in ends for x, y in pts)\n"), "\n")
    strip = strip.replace(block(gs, "    # (pod agent 24, 2026-12-11; the coordinator's rail-preserving variant)",
                                "                keep_pts.setdefault(n, []).extend(new_pad.get(k, ()))\n"), "")
    strip = strip.replace(" and _short(n) not in keep:   # (a ground pad that moved: its copper is\n"
                          "            rip.add(n)                                                 # checked item by item)",
                          ":          # (a ground pad that moved: its copper is checked item by item)\n            rip.add(n)")
    strip = strip.replace("    kept_in = kept_out = 0\n", "")
    strip = strip.replace(block(gs, "            if keep and _short(R.items[i].net) in keep:", "                continue\n"), "")
    strip = strip.replace(block(gs, "    if keep:\n        log(\"rework: rails kept", "%d went\" % (kr, \" \".join(sorted(keep)), kept_in, kept_out))\n"), "")
    strip = strip.replace("    R.rework_kept_rails = sorted(keep)\n", "")
    strip = strip.replace("    r10_out = _r10_out(R, pads, srcs, rip, skip, src_pad, new_pad, log)   # (RC3 netlist revision 10, Phase 2)\n", "")
    strip = strip.replace("    R.rework_r10_out = r10_out\n", "")
    strip = strip.replace("    _bulge_out(srcs, rip, skip, log)            # (the west bulge: nothing unless gen/outline.BULGE_W)\n", "")
    if "\n# (pod agent 24, 2026-12-12; the coordinator's west-bulge rulings) with gen/outline.BULGE_W set" in gs:
        strip = strip.replace(block(gs, "\n# (pod agent 24, 2026-12-12; the coordinator's west-bulge rulings) with gen/outline.BULGE_W set",
                                    "    return set(out)\n"), "")
    strip = strip.replace(block(gs, "# (pod agent 24, 2026-12-11, RC3 netlist revision 10's Phase 2; the coordinator's rulings (a)",
                                "    return out\n"), "")
    if re.sub(r"\s+", "", strip) != re.sub(r"\s+", "", s):
        raise SystemExit("r10_gen: %s differs from gen/rework.py beyond the KEEP_RAILS block: merge it by hand" % p)
    shutil.copy2(g, p)
    log("  rework.py: gen/'s (KEEP_RAILS; the copy differed only by it)")


def _silk(d, g_sk, log):
    """silk.py: gen/'s, if the copy's differs from it only by revision 10's labels (checked by removing them)."""
    p = os.path.join(d, "silk.py")
    s = open(p).read()
    if s == g_sk:
        log("  silk.py: already gen/'s")
        return
    strip = g_sk
    strip = strip.replace(block(g_sk, "# (RC3 netlist revision 10, pod agent 24; the owner's names", "}\n"), "")
    strip = strip.replace(block(g_sk, "    _all = list(LABELS.values())", "pieces = firsts | {v[1] for v in _all}"),
                          '''    texts = {"%s\\n%s" % v for v in LABELS.values()}
    firsts = {v[0] for v in LABELS.values()}
    pieces = firsts | {v[1] for v in LABELS.values()}''')
    strip = strip.replace(block(g_sk, '    if "J703" in fps:', "LABELS.update(R10_LABELS)\n"), "")
    if re.sub(r"\s+", "", strip) != re.sub(r"\s+", "", s):
        raise SystemExit("r10_gen: %s differs from gen/silk.py beyond revision 10's labels: merge it by hand" % p)
    shutil.copy2(os.path.join(GEN, "silk.py"), p)
    log("  silk.py: gen/'s (the copy differed only by revision 10's labels)")


def _decap_c280(d, log):
    """decap_plan.py: C280's ground stub to (-0.72, 1.71) of R201.1 ended on no via (a dangling B stub inside Q504's drain
    pour); "none" and the stub's guard, as agent 23's g10.2 copy (build/rc3/a23/gen_g102) has it on the 9f line (the
    coordinator: on both lines).  C280.2 joins C281.2 by a B row: rc3_supply.GND_ISLAND_TRACKS where the copy has it,
    else gen/rc3_split.copper."""
    row_old = ('    ("C280", ("R201", "1"), ("+2V5_CML", "GND"), (0.18, 0.95), (-0.78, 0.95), ((0.58, -0.59), "old"), '
               '((-0.72, 1.71), "old")),\n')
    row_new = ("    # (agent 23, 2026-12-11, g10.2; the coordinator: on both lines) C280's ground stub to (-0.72, 1.71) ended on no via\n"
               "    # (a dangling B stub inside Q504's drain pour): \"none\"; C280.2 joins C281.2 by rc3_supply.GND_ISLAND_TRACKS\n"
               + row_old.replace('((-0.72, 1.71), "old")', '((-0.72, 1.71), "none")'))
    stub_old = "        _t(cu, nb, 2, [b, pb], W_GND)\n"
    stub_new = ("        if kb != \"none\":                          # (agent 23, g10.2: C280's ground pad joins by GND_ISLAND_TRACKS)\n"
                "            _t(cu, nb, 2, [b, pb], W_GND)\n")
    # (2026-12-12) gen/routing.py's DRONECHIRP_HALO_TX (TX0/TX1's same-layer halo for every other net; off unless set)
    g_rt = open(os.path.join(GEN, "routing.py")).read()
    d_rt = open(os.path.join(d, "routing.py")).read()
    h0, h1 = '    HALO_SWITCHING = (', '        return added'
    if "HALO_TX" in g_rt and h0 in d_rt:
        edit(os.path.join(d, "routing.py"), [
            ("the TX halo (DRONECHIRP_HALO_TX)", "HALO_TX_NETS", block(d_rt, h0, h1), block(g_rt, h0, h1)),
        ], log)
    # (pod agent 24, 2026-12-15) gen/routing.py's DRONECHIRP_HALO_GNSS (the GNSS RF nets' same-layer 1.0 mm halo for every
    # other net; off unless set): a copy that has the TX halo already gets only the GNSS halo's edits
    # (tools/rc3/halo_gnss_patch.py), so nothing else in its halo block changes
    if "HALO_GNSS" in g_rt and "HALO_GNSS" not in open(os.path.join(d, "routing.py")).read():
        import subprocess
        r_ = subprocess.run([sys.executable, os.path.join(M, "tools", "rc3", "halo_gnss_patch.py"), os.path.join(d, "routing.py")],
                            capture_output=True, text=True)
        if r_.returncode:
            raise SystemExit("r10_gen: " + r_.stdout.strip())
        log("  routing.py: the GNSS halo (DRONECHIRP_HALO_GNSS)")
    # (2026-12-12) gen/'s halo fallback print (agent 23): "halo: NET walled with the halo (box ...), searched without it",
    # so a run's log says when a halo walled a net (the coordinator reads it for HALO_POD's nets); a print only
    fb_old = ("                        if path is None and halo:         # (walled with the halo: the search again without it)\n"
              "                            self.unhalo(halo); halo = None\n")
    fb_new = block(g_rt, "                        if path is None and halo:         # (walled with the halo: the search again without it)",
                   "                            self.unhalo(halo); halo = None\n") if "walled with the halo (box" in g_rt else None
    if fb_new and "halo_box" in open(os.path.join(d, "routing.py")).read():
        edit(os.path.join(d, "routing.py"), [
            ("the halo fallback's print", "walled with the halo (box", fb_old, fb_new),
        ], log)
    edit(os.path.join(d, "decap_plan.py"), [
        ("C280's ground stub: none", '((-0.72, 1.71), "none")),', row_old, row_new),
        ("the ground stub's guard", 'if kb != "none":', stub_old, stub_new),
    ], log)


def _slow_cut(d, log):
    """rc3_slow.json: the plan's slow rows out of revision 10's room (the coordinator's ruling, 2026-12-11: the line
    copies only), by tools/rc3/cut_box.py, ground's kept: J703's and J803's launch keep-out boxes (every layer), Q504's
    revision-10 pour (B.Cu lines; vias on every layer) and the bias's skeleton items and new parts' courtyards
    (rc3_split_bias.json cut_boxes, every layer).  The router joins the cut nets again.  Once: the file records its cuts
    ("_cuts")."""
    p = os.path.join(d, "rc3_slow.json")
    if not os.path.exists(p):
        log("  rc3_slow.json: none in the copy")
        return
    if "r10_gen" in " ".join(json.load(open(p)).get("_cuts", [])):
        log("  rc3_slow.json: revision 10's cuts already")
        return
    import subprocess
    sys.path.insert(0, d)
    try:
        import rc3_supply as s3
        import rc3_split as sp
        pour = s3.POURS_R10_BOXES
        ub = sp.PIN_UB                    # J703's pin (lane 1's J803: the mirror)
        import outline as _ol
        bw = getattr(_ol, "BULGE_W", 0.0)
        bxf = getattr(_ol, "bx", None)
    finally:
        sys.path.pop(0)
        sys.modules.pop("rc3_supply", None)
        sys.modules.pop("rc3_split", None)
        sys.modules.pop("outline", None)
        sys.modules.pop("rev", None)
    jacks = [ub, (sp.X_MIRROR - ub[0], ub[1])]
    if bw:                                # (the west bulge) J703 moved with lane 0; J803 not (the pour moved in rc3_supply)
        jacks[0] = (bxf(ub[0], ub[1]), ub[1])
    launch = [(cx - hx, cy - hy, cx + hx, cy + hy) for cx, cy in jacks
              for hx, hy in ((3.1, 3.1), (3.9, 1.6), (1.6, 3.9), (2.8, 2.8))]
    pocket = json.load(open(os.path.join(d, "rc3_split_bias.json")))["cut_boxes"]
    if bw:                                # (the west bulge) lane 0's boxes moved by centre (tools/rc3/bulge_r10.py's bias)
        pocket = [[round(b[0] - bw, 4), b[1], round(b[2] - bw, 4), b[3]]
                  if bxf((b[0] + b[2]) / 2.0, (b[1] + b[3]) / 2.0) != (b[0] + b[2]) / 2.0 else b for b in pocket]
        log("  rc3_slow.json: the bulge's frame for the cuts (J703 at x %.2f; the bias's lane-0 boxes moved %.1f mm)"
            % (jacks[0][0], bw))
    cb = os.path.join(M, "tools", "rc3", "cut_box.py")
    fmt = lambda bs: ";".join(",".join("%.3f" % v for v in b) for b in bs)
    for name, boxes, extra in (("launch boxes", launch, []), ("Q504's pour", pour, ["--layers", "2"]),
                               ("the bias's room", pocket, [])):
        r = subprocess.run([sys.executable, cb, p, p + ".tmp", "--all", "--keep", "GND", "--box", fmt(boxes),
                            "--margin", "0.2"] + extra, capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("r10_gen: cut_box (%s): %s" % (name, r.stderr[-800:]))
        t = json.load(open(p + ".tmp"))
        t["_cuts"][-1] = "r10_gen (%s): " % name + t["_cuts"][-1]
        open(p + ".tmp", "w").write(json.dumps(t, indent=0))
        os.replace(p + ".tmp", p)
        for line in r.stdout.splitlines():
            if line.startswith("cut "):
                log("  rc3_slow.json (%s): %s" % (name, line[4:]))
        log("  rc3_slow.json: %s cut" % name)


def _copy_outline(d):
    """The copy's gen/outline module (the bulge's BULGE_BANDS / BULGE_Y0 / Y1), imported fresh and not left cached."""
    sys.path.insert(0, d)
    try:
        for m in ("outline", "rev"):
            sys.modules.pop(m, None)
        import outline as ol
    finally:
        sys.path.pop(0)
        for m in ("outline", "rev"):
            sys.modules.pop(m, None)
    return ol


def _bulge(d, same, log):
    """(pod agent 24, 2026-12-12; the coordinator's west-bulge rulings) DRONECHIRP_BULGE_W = W (unset or 0: nothing, the
    copy as before): the line copy made the bulge's -- the router's negative-x grid and gen/'s outline
    (tools/rc3/patch_negx.py), rc3_supply's Q504 block (tools/rc3/bulge_r10.py supply, if the copy lacks it), and the
    plan's data moved into the bulged frame by tools/rc3/bulge_r10.py: rc3_lanes.json (lanes: corridor and reserve boxes
    trimmed at the cut) and rc3_slow.json (slow: rows in the band moved, rows across a band edge stretched or sheared; a
    row piece that then runs off the board, x < 0 outside the lobe, is dropped and named: its net is routed again).  The
    closure table loses its items within 0.3 mm of the band (unbulged frame; a recipe plans them on the bulged board).
    rc3_split.py and rc3_split_bias.json move lane 0 themselves at load time (outline.bp).  gen/ itself is never moved:
    the bulge is a line copy's.  Each file once (its "_bulge" mark)."""
    import subprocess
    W = float(os.environ.get("DRONECHIRP_BULGE_W", "0") or 0)
    if not W:
        return
    if same:
        raise SystemExit("r10_gen: DRONECHIRP_BULGE_W on gen/ itself: the bulge is a line copy's (gen/ stays unbulged)")
    os.environ["DRONECHIRP_REV"] = "rc3"    # (outline.BULGE_W is RC3's; the copy's modules below read it at import)
    run = lambda args: subprocess.run([sys.executable] + args, capture_output=True, text=True,
                                      env=dict(os.environ, DRONECHIRP_REV="rc3"))
    r = run([os.path.join(M, "tools", "rc3", "patch_negx.py"), d])
    if r.returncode:
        raise SystemExit("r10_gen: patch_negx: %s" % (r.stdout + r.stderr)[-800:])
    log("  bulge: %s" % r.stdout.strip().splitlines()[-1])
    br = os.path.join(M, "tools", "rc3", "bulge_r10.py")
    p = os.path.join(d, "rc3_supply.py")
    if "BULGE_W" not in open(p).read():
        r = run([br, "%g" % W, "supply", p, p + ".tmp"])
        if r.returncode:
            raise SystemExit("r10_gen: bulge_r10 supply: %s" % (r.stdout + r.stderr)[-800:])
        os.replace(p + ".tmp", p)
        log("  rc3_supply.py: the bulge's Q504 block (bulge_r10.py supply)")
    else:
        log("  rc3_supply.py: the bulge's Q504 block already")
    for f, kind in (("rc3_lanes.json", "lanes"), ("rc3_slow.json", "slow")):
        p = os.path.join(d, f)
        if not os.path.exists(p):
            continue
        if json.load(open(p)).get("_bulge"):
            log("  %s: in the bulge's frame already" % f)
            continue
        r = run([br, "%g" % W, kind, p, p + ".tmp"])
        if r.returncode:
            raise SystemExit("r10_gen: bulge_r10 %s: %s" % (kind, (r.stdout + r.stderr)[-800:]))
        for line in r.stdout.splitlines():
            if "OFF THE BOARD" in line or "rows moved whole" in line or "trimmed" in line.lower():
                log("  %s (bulge): %s" % (f, line.strip()[:200]))
        if kind == "slow":
            t = json.load(open(p + ".tmp"))
            _ol0 = _copy_outline(d)
            y0, y1 = _ol0.BULGE_Y0, _ol0.BULGE_Y1

            def off(it):
                if it[0] == "via":
                    pts = [it[2]]
                else:
                    pts = [(a[0] + (e[0] - a[0]) * k / 20.0, a[1] + (e[1] - a[1]) * k / 20.0)
                           for a, e in zip(it[3], it[3][1:]) for k in range(21)]
                return any(q[0] < -W - 1e-6 or (q[0] < 0.0 and not y0 <= q[1] <= y1) for q in pts)
            for name, rec in t["nets"].items():
                bad = [it for it in rec.get("rows", []) if off(it)]
                if bad:
                    rec["rows"] = [it for it in rec["rows"] if not off(it)]
                    log("  rc3_slow.json (bulge): WARNING: %s: %d row piece(s) off the board dropped (%s): re-plan" % (
                        name, len(bad), "; ".join(str(it[3] if it[0] != "via" else it[2]) for it in bad)[:300]))
            t.setdefault("_cuts", []).append("the bulge (W %g): tools/rc3/bulge_r10.py slow; off-board pieces dropped "
                                             "(the line copy's revision-10 log)" % W)   # (not "r10_gen": _slow_cut's mark)
            open(p + ".tmp", "w").write(json.dumps(t, indent=0))
        os.replace(p + ".tmp", p)
        log("  %s: moved into the bulge's frame (bulge_r10.py %s)" % (f, kind))
    p = os.path.join(d, "rc3_split_close.json")
    if os.path.exists(p):
        t = json.load(open(p))
        sys.path.insert(0, os.path.join(M, "tools", "rc3"))
        from cut_box import seg_box
        sys.path.pop(0)
        _ol0 = _copy_outline(d)
        boxes = [(-1.0, a, c, b) for c, a, b in _ol0.BULGE_BANDS]
        for line, tab in t.items():
            if not isinstance(tab, dict) or "items" not in tab or tab.get("_bulge_note"):
                continue
            keep = []
            for it in tab["items"]:
                if it[0] == "via":
                    dist = min(seg_box(it[2], it[2], b) for b in boxes) - it[3][0] / 2
                else:
                    dist = min(seg_box(a, e, b) for a, e in zip(it[3], it[3][1:]) for b in boxes) - it[4] / 2
                if dist >= 0.3:
                    keep.append(it)
            tab["_bulge_note"] = ("r10_gen (the bulge, W %g): %d items within 0.3 mm of the band (unbulged frame) taken "
                                  "out; a recipe plans them on the bulged board" % (W, len(tab["items"]) - len(keep)))
            log("  rc3_split_close.json (bulge): line %s: %d -> %d items" % (line, len(tab["items"]), len(keep)))
            tab["items"] = keep
        open(p + ".tmp", "w").write(json.dumps(t, indent=1))
        os.replace(p + ".tmp", p)


def _lanes(d, nine_e, log):
    """lanes.py's variant switch (gen/'s block) and rc3_lanes.json's "r10" (and on a 9e copy "q501_9f") rows."""
    g_ln = open(os.path.join(GEN, "lanes.py")).read()
    anchor = "    tname = os.path.basename(table)\n"
    keep = "                R.keepout(x0, y0, x1, y1, [int(L)], via=True)\n"
    edit(os.path.join(d, "lanes.py"), [
        ("the table's variant rows", 'for key, on in (("q501_9f"', anchor,
         anchor + block(g_ln, "    # (pod agent 24, 2026-12-11, RC3 netlist revision 10 on either line) a table's variant",
                        "                  flush=True)\n")),
        ("the reserves' record for rework", "R.lane_reserves", keep,
         block(g_ln, keep, "(x0, y0, x1, y1))]\n")),
    ], log)
    OD = collections.OrderedDict
    p = os.path.join(d, "rc3_lanes.json")
    raw = open(p).read()
    t = json.loads(raw, object_pairs_hook=OD)
    gt = json.load(open(os.path.join(GEN, "rc3_lanes.json")), object_pairs_hook=OD)
    own = {l["name"]: l for l in t["lanes"]}
    r10 = copy.deepcopy(gt["r10"])
    if 1 not in own["TX1"].get("layers", []):      # (P2C_CLK's r10 row needs TX1 v2: In2 across the bridge, F.Cu by y 38.3)
        log("  rc3_lanes.json: WARNING: the copy's TX1 is not v2 (no In2): P2C_CLK's r10 row will not fit beside it")
    p2c = copy.deepcopy(own["P2C_CLK"])
    cl = p2c.get("close", {}).get("3", [])
    if [62.6, 21.0, 65.9, 44.5] not in cl:
        raise SystemExit("r10_gen: %s: P2C_CLK's In3 box beside TX1 is not [62.6, 21.0, 65.9, 44.5]: by hand" % p)
    cl[cl.index([62.6, 21.0, 65.9, 44.5])] = [62.6, 21.0, 65.9, 38.4]
    gn, on = gt["r10"]["P2C_CLK"].get("note", ""), own["P2C_CLK"].get("note", "")
    base = next(l for l in gt["lanes"] if l["name"] == "P2C_CLK").get("note", "")
    p2c["note"] = on + gn[len(base):]               # (gen/'s revision-10 sentence after the copy's own note)
    r10["P2C_CLK"] = p2c
    tx0 = copy.deepcopy(own["TX0"])
    if tx0.get("reserve", {}).get("0") != [[8.5, 45.0, 15.0, 56.5]]:
        raise SystemExit("r10_gen: %s: TX0's reserve is not [[8.5, 45.0, 15.0, 56.5]] on F.Cu: by hand" % p)
    tx0["reserve"]["0"] = TX0_R10_RESERVE
    tx0["note"] = tx0.get("note", "") + TX0_R10_NOTE
    r10["TX0"] = tx0
    new = OD(t)
    new["r10"] = r10
    if nine_e:
        new["q501_9f"] = gt["q501_9f"]
    if new == t:
        log("  rc3_lanes.json: r10%s already" % (" and q501_9f" if nine_e else ""))
        return
    out = json.dumps(new, indent=1) + ("\n" if raw.endswith("\n") else "")
    open(p + ".tmp", "w").write(out)
    os.replace(p + ".tmp", p)
    log("  rc3_lanes.json: r10 (P2C_CLK, TX0)%s" % (", q501_9f (RX1 LOOP1 REFCLK)" if nine_e else ""))


if __name__ == "__main__":
    main()
