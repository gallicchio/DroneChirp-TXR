"""fork_v2.py (E7b): v2/new/gen/{board.py,project.py} from a78c236's (board.py) and E7's held project.py, each
replacement exactly once."""
import sys
def rep(path, pairs):
    s = open(path).read()
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            sys.exit("%s: %d hits for %r" % (path, n, old[:60]))
        s = s.replace(old, new)
    open(path, "w").write(s)
rep("v2/new/gen/board.py", [
('''def rule_areas(board, fps):
    """DroneChirp-ECP5: the rule areas gen/project.py's rules name: BGA_FANOUT over the FPGA's and the eMMC's bodies, where
    the escapes (gen/bga.py) run at 0.1 mm with 0.3/0.15 mm vias (ECP5-2ADC-2DAC's build_pcb.py: the body, 17 mm)."""
    import bga
''', '''EXITS_BAND = 5.0   # mm past the body: gen/bga.EXIT (1 mm) + routes.EXIT_STACK_X (2.4 at most) + EXIT_STACK_RUN (0.6), and 1 to spare


def rule_areas(board, fps):
    """DroneChirp-ECP5: the rule areas gen/project.py's rules name: BGA_FANOUT over the FPGA's and the eMMC's bodies, where
    the escapes (gen/bga.py) run at 0.1 mm with 0.3/0.15 mm vias (ECP5-2ADC-2DAC's build_pcb.py: the body, 17 mm).
    (E7b, 2026-12-18) BGA_EXITS, the same box grown EXITS_BAND mm, holds the escapes' ends (gen/bga.EXIT, 1 mm past the
    body) and the 0.1 mm lines gen/routes.exit_stacks / exit_vias lay on from them (up to 4 mm past the body, 3.8 on
    rp18's first route): only the connection_width rule names it, so its clearance and widths stay the board's."""
    import bga
'''),
('''        z = pcbnew.ZONE(board)
        z.SetIsRuleArea(True)
        z.SetZoneName("BGA_FANOUT")
        ls = pcbnew.LSET()
        for layer in ST.pcb_layers(ST.CU):
            ls.AddLayer(layer)
        z.SetLayerSet(ls)
        for setter in ("SetDoNotAllowZoneFills", "SetDoNotAllowTracks", "SetDoNotAllowVias", "SetDoNotAllowPads",
                       "SetDoNotAllowFootprints"):
            if hasattr(z, setter):
                getattr(z, setter)(False)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in ((cx - hx, cy - hy), (cx + hx, cy - hy), (cx + hx, cy + hy), (cx - hx, cy + hy)):
            v = P(x, y)
            ol.Append(v.x, v.y)
        board.Add(z)''', '''        for name, g in (("BGA_FANOUT", 0.0), ("BGA_EXITS", EXITS_BAND)):
            z = pcbnew.ZONE(board)
            z.SetIsRuleArea(True)
            z.SetZoneName(name)
            ls = pcbnew.LSET()
            for layer in ST.pcb_layers(ST.CU):
                ls.AddLayer(layer)
            z.SetLayerSet(ls)
            for setter in ("SetDoNotAllowZoneFills", "SetDoNotAllowTracks", "SetDoNotAllowVias", "SetDoNotAllowPads",
                           "SetDoNotAllowFootprints"):
                if hasattr(z, setter):
                    getattr(z, setter)(False)
            ol = z.Outline()
            ol.NewOutline()
            for x, y in ((cx - hx - g, cy - hy - g), (cx + hx + g, cy - hy - g), (cx + hx + g, cy + hy + g),
                         (cx - hx - g, cy + hy + g)):
                v = P(x, y)
                ol.Append(v.x, v.y)
            board.Add(z)'''),
])
rep("v2/new/gen/project.py", [
('''    # via's middle, two vias' overlap, a pour's pinch) is a DRC item; the BGA escapes' own 0.1 mm by the "BGA fanout
    # escapes" rule below.''', '''    # via's middle, two vias' overlap, a pour's pinch) is a DRC item; the BGA escapes' and their exit lines' own 0.1 mm
    # by the "BGA escapes and exits" rule below (E7b: over BGA_EXITS, gen/board.rule_areas).'''),
('''# The board setup's min_connection (0.127 mm) at the escapes' own 0.1 mm there, for tracks, vias and pads (E7: without
# it KiCad reads 144 of la12q_v6h's 162 connection_width items on the escapes); the pours keep 0.127.
(rule "BGA fanout escapes"
    (constraint connection_width (min 0.1mm))
    (condition "A.Type != 'Zone' && A.intersectsArea('BGA_FANOUT')"))''', '''# The board setup's min_connection (0.127 mm) at the escapes' own 0.1 mm over the ball fields and the band round them
# where the escapes end and their exit lines run (BGA_EXITS, gen/board.rule_areas: BGA_FANOUT grown 5 mm; gen/bga.W,
# gen/routes.exit_stacks), for tracks, vias and pads; the pours keep 0.127.  (E7: without it KiCad reads 144 of
# la12q_v6h's 162 items on the escapes; E7b: 77 of rp18's first route's 99 on the exit lines past BGA_FANOUT.)
(rule "BGA escapes and exits"
    (constraint connection_width (min 0.1mm))
    (condition "A.Type != 'Zone' && A.intersectsArea('BGA_EXITS')"))'''),
])
print("ok")
