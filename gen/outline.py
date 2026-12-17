"""The pod's geometry in one place: the outline, the holes, the SYZYGY connector, the slots round the regulated
zone and the bridges across them, the SMA positions, the RF lines.  gen/placement.py and gen/board.py lay the
board from it; sim/thermal.py models it.

Frame: millimetres from the outline's top-left corner, x across, y DOWN along the length, with the SYZYGY connector's
end at y = 0.

The shape is a T (2026-11-22, Jason: "On the Brain-1, the transceiver is only on one side, so no boards need to be
next to it ... this one on the drone has more flexibility in form factor"):
  - the TONGUE, x 15-65, y 0-12 (0-13 until round seven), is the SYZYGY transceiver pod's standard 50 mm width where it sits over the Brain-1
    (Opal Kelly's KiCad template SZG-TEMPLATE-TXR, read 2026-11-22: J1 on B.Cu 25.00 / 7.01 from the pod's left and
    connector-end edges, pad 1 at 17.75 / 10.10, the required M3 holes at 6.09 / 7.0 and 43.91 / 7.0; the carrier's
    edge 12 mm in).  The Brain-1's mechanical drawing (docs.opalkelly.com, Brain-1-MechanicalDrawing.pdf) puts Port B
    alone on its 75 mm edge, its pod holes at 18.59 and 56.41 (the pod centred on the edge), and the Brain-1's own
    corner holes (2.5 mm) 3 mm in from that edge at 3 and 72: 5.5 mm and 74.5 mm in this frame, under where a full
    80 mm width would sit.  So the pod keeps the standard width over the carrier;
  - the BODY, x 0-80 from y 12 (flush with the carrier's edge; 1 mm past it until round seven: Opal Kelly's
    drawing, datasheets/opalkelly/Brain-1-MechanicalDrawing.pdf, has nothing at or over that edge outside Port B, its
    corner holes and VIO LEDs 3-11 mm in) to the far end, is wider than the standard pod: each
    channel's high-band and low-band filters run side by side, and the cold end and the centre have room to route.
    Ports A and C's pods (on the Brain-1's long edges, x 61.5-95.5 of the Brain-1) end about 14 mm short of it.
    80 mm since the four-band banks (2026-11-22: each channel's four filter rows beside its switch column).
The jacks are right-angle SMAs (JLCPCB C496551) on the far edge, barrels out.

The floorplan (docs/LAYOUT.md has the reasons):
  y 0-12         the tongue: J1 underneath; the 5 V PTC, the 3.3 V ferrite and the translators on top
  y 12-COLD      the cold end across the body: the regulators, the LEDs, the drone connectors
  the cold slot  crossed by bridges: lane 0, the centre (clocks, supplies, control), lane 1, and the edges
  the zone       the flip-flops below the cold slot by each line, the clock section in the middle, the pMCU, each
                 channel's RF line straight down x = LINE_X through balun, switch, high band (with the low band beside
                 it, inward), switch, stubs (inward), detector tap and attenuator
  the SMA slot   crossed by one line per jack
  the far end    the jacks (OUT A, REF IN, PPS IN, OUT B), barrels out past the edge, and two M3 holes between them
"""
import os as _os
import rev as _REV
W = 80.0                       # the body's width
# (Pod layout agent 15, 2026-12-08; RC3 phase B, the owner's "grow the board by 4-6 mm and re-place the chips in that
# corner") the cold end grown at its south side: everything from COLD_CUT down (the cold slot, the zone, the far end)
# moves COLD_GROW mm down the board, so the cold end gains a band of new room just north of the slot, where the J1
# corner's chips can be re-placed; J1, the tongue and the rest of the cold end keep their coordinates.  Every absolute
# y the generator writes for the zone goes through gy() (a literal of its own, or planned copper computed in the old
# frame and moved by shift_items); with COLD_GROW 0 every one of them is the identity.
COLD_GROW = float(_os.environ.get("DRONECHIRP_COLD_GROW", "6")) if _REV.RC3 else 0.0   # (RC3: 6 mm since phase B)
COLD_CUT = float(_os.environ.get("DRONECHIRP_COLD_CUT", "23.5"))   # the band's top (23.5: between the cold end's last
#                                parts and the slot; a cut nearer J1 moves the cold end's rows below it too)


# (pod agent 24, 2026-12-12; the owner's 21:04 "grow the board ... to de-congest", the coordinator's west-bulge ruling)
# DRONECHIRP_BULGE_W = W (default 0: off, every helper below the identity): the west edge bulges W mm out (a lobe at
# x -W..0) over BULGE_Y0..BULGE_Y1, and every point west of its band's cut moves W west with it -- revision 10's lane-0
# splitter and bias block, J701 / J703, U508, Q504 and its pour, R543 / R547 -- opening a corridor east of the block for
# the slow nets.  The board frame stays (x may be negative there); the east edge and everything else keep their
# coordinates, so no fast net or matched row changes length (build/rc3/a24s/post/study_flow.txt; the inventory in the
# helper's notes).  BULGE_BANDS: (x_cut, y0, y1), board mm.
BULGE_W = float(_os.environ.get("DRONECHIRP_BULGE_W", "0") or 0) if _REV.RC3 else 0.0
BULGE_BANDS = ((14.7, 33.0, 56.6), (9.0, 56.6, 66.7))
BULGE_Y0, BULGE_Y1 = BULGE_BANDS[0][1], BULGE_BANDS[-1][2]
X_MIN = -BULGE_W if BULGE_W else 0.0   # the board's least x (0 without the bulge)


def in_bulge_band(x, y):
    """Whether a point of the unbulged board moves with the bulge (west of its band's cut)."""
    return bool(BULGE_W) and any(x < c and a <= y <= b for c, a, b in BULGE_BANDS)


def bx(x, y):
    """An x written for the unbulged board, moved with the bulge when (x, y) lies in a band."""
    return x - BULGE_W if in_bulge_band(x, y) else x


def bp(p):
    return (bx(p[0], p[1]), p[1])


BAND_TAG = 10000.0             # old_xy's mark on a point in the new band (it has no place in the old frame)


def gy(y):
    """A y written for the board before the cold end grew: moved with the zone when it lies from COLD_CUT down.  A y
    old_xy marked as the band's (BAND_TAG on) goes back to where it was, so gy(old_xy(p)) is p everywhere."""
    if y >= BAND_TAG / 2:
        return y - BAND_TAG
    return y + COLD_GROW if y >= COLD_CUT else y


def gp(p):
    return (p[0], gy(p[1]))


def old_xy(p):
    """A position on the grown board, back in the frame the plan's literals were written in.  A point in the new band
    (a part re-placed there) has no old position: it is marked (BAND_TAG added), so copper computed from that part's
    own pins (a pin plus an offset) comes back exactly where the pin is (agent 15: without the mark, b1's vias in the
    pads of the re-placed R910 and U906 went 6 mm south of their pads)."""
    if not COLD_GROW:
        return (p[0], p[1])
    if p[1] >= COLD_CUT + COLD_GROW:
        return (p[0], p[1] - COLD_GROW)
    if p[1] >= COLD_CUT:
        return (p[0], p[1] + BAND_TAG)
    return (p[0], p[1])


def shift_items(cu):
    """Planned copper items computed in the old frame (gen/routes.revb_copper's: "track"/"line", "via", "zone",
    "keepout"), each point moved by gy."""
    if not COLD_GROW:
        return cu
    out = []
    for c in cu:
        c = list(c)
        if c[0] == "via":
            c[2] = gp(c[2])
        elif c[0] == "keepout":
            c[2] = [gp(q) for q in c[2]]
        elif c[0] in ("zone",):
            c[3] = [gp(q) for q in c[3]]
        else:
            c[3] = [gp(q) for q in c[3]]
        out.append(tuple(c))
    for c in out:                             # (a point mixed from a band pin and another: not placeable; say so)
        pts = [c[2]] if c[0] == "via" else (c[2] if c[0] == "keepout" else c[3])
        if any(not (-5.0 < q[1] < L + 5.0) for q in pts):
            print("   SHIFT ITEM OFF THE BOARD (a band pin mixed with another point): %r" % (c,), flush=True)
    return out



# rev B (2026-11-23, docs/REVB.md): the GNSS strip below the cold slot (FRONTEND.md 5: two front ends in shield frames),
# and the filter rows longer for their integrated filters and notch parts (sim/integrated_filters/README.md)
STRIP = 26.5                   # the GNSS strip, y 27-53.5: everything below it moves down by this (the cans: 22.2 mm a lane, the U.FL above)
ROW_EXTRA = 6.0                # what the rows A-D add to the banks' length over rev A's (gen/placement.py reports the rows' ends)
L = 123.0 + STRIP + ROW_EXTRA + COLD_GROW  # the length, connector end to the far edge (the jacks' barrels stand 4.6 mm past it)
REVA_BANK = (42.0, 71.8)       # rev A's bank rows (y): the stretch below maps rev A's zone coordinates to rev B's
CORNER_R = 1.0
TONGUE = (15.0, 65.0, 12.0)    # x0, x1, and the y where the body starts: 12, flush with the Brain-1's edge, since round seven
#                                (2026-11-25: 13 until then; a GH-6 on the cold end's edge, J901, needs 10.96 mm between
#                                the body's edge and the cold slot.  The zone is placed in absolute coordinates, so the
#                                cold end grew at its top, not by moving the slot and the zone down)
OFF = TONGUE[0]                # the SYZYGY template's frame (pod-relative) to this one: x + OFF
CARRIER_EDGE_Y = 12.0          # the Brain-1 ends here: nothing taller than ~4 mm on the bottom side above it
CONNECTOR = (25.0 + OFF, 7.01) # QTH-020-01-F-D-DP-A, on B.Cu, the template's placement
J1_PIN1 = (17.75 + OFF, 10.10) # the template's pad 1 (docs/research/SYZYGY_TXR_FACTS.md section 3)
J1_PADS = {"1": J1_PIN1, "2": (17.75 + OFF, 3.92), "39": (31.75 + OFF, 10.10), "40": (31.75 + OFF, 3.92)}
OUTLINE = [(TONGUE[0], 0.0), (TONGUE[1], 0.0), (TONGUE[1], TONGUE[2]), (W, TONGUE[2]), (W, L), (0.0, L),
           (0.0, TONGUE[2]), (TONGUE[0], TONGUE[2])]                    # clockwise (y down)
if BULGE_W:                    # (the west bulge) the lobe x -W..0, y BULGE_Y0..BULGE_Y1, in the west edge
    OUTLINE = OUTLINE[:6] + [(0.0, BULGE_Y1), (-BULGE_W, BULGE_Y1), (-BULGE_W, BULGE_Y0), (0.0, BULGE_Y0)] + OUTLINE[6:]
CUTAWAY = [(0.0, 0.0, TONGUE[0], TONGUE[2]), (TONGUE[1], 0.0, W, TONGUE[2])]   # not board: keep everything out
if BULGE_W:                    # (the west bulge) the strip x X_MIN..0 north and south of the lobe: not board either
    CUTAWAY = CUTAWAY + [(X_MIN, 0.0, 0.0, BULGE_Y0), (X_MIN, BULGE_Y1, 0.0, L)]
# H1, H2: M3, required (SYZYGY figure 6); H3, H4: M3 at the far end, between the jacks, to hold it to a bracket
HOLES = [(6.09 + OFF, 7.0), (43.91 + OFF, 7.0), (24.0, L - 5.0), (56.0, L - 5.0)]
HOLE_KEEP = [3.4, 3.4, 3.4, 3.4]   # radius kept clear round each hole (M3: head 5.5, pad 6)

# the regulated zone and the slots that cut it off
SLOT_W = 3.0
COLD_SLOT_Y = 24.0 + COLD_GROW # y 24-27 (RC3 phase B: + COLD_GROW) (21-24 until the regulators' telemetry shunts needed room)
SMA_SLOT_Y = L - 14.2          # 0.55 mm from the jacks' leg pads
ZONE = (X_MIN, W, COLD_SLOT_Y + SLOT_W, SMA_SLOT_Y)   # (X_MIN: 0.0, or the west bulge's lobe)
# bridges: the board left whole across a slot, x ranges.  The slot pieces are what is left between them.
COLD_BRIDGES = [(0.0, 1.5), (11.0, 18.0), (30.0, 50.0), (62.0, 69.0), (78.5, 80.0)]
#   11-18 lane 0 (TX0, RX0); 30-50 REFCLK, P2C_CLK, the supplies, the SYZYGY I2C, TX_EN, PPS, the heaters' 5 V;
#   62-69 lane 1
SMA_BRIDGES = [(0.0, 1.5), (12.0, 16.0), (32.0, 36.0), (44.0, 48.0), (64.0, 68.0), (78.5, 80.0)]
if _REV.RC3:
    # (RC3, docs/RC3_PLAN.md D7; Pod layout agent 10, 2026-12-01) REF IN 1 mm west and PPS IN 1 mm east, 14 mm apart for a
    # torque wrench (RC2.1: 12.0 mm); each one's bridge across the SMA slot moves with its line
    SMA_BRIDGES = [(0.0, 1.5), (12.0, 16.0), (31.0, 35.0), (45.0, 49.0), (64.0, 68.0), (78.5, 80.0)]


def slot_pieces(y0, bridges):
    """The milled rectangles (x0, y0, x1, y1) of a slot at y0 between its bridges."""
    out = []
    for (a0, a1), (b0, b1) in zip(bridges, bridges[1:]):
        if b0 - a1 > 0.5:
            out.append((a1, y0, b0, y0 + SLOT_W))
    return out


SLOTS = slot_pieces(COLD_SLOT_Y, COLD_BRIDGES) + slot_pieces(SMA_SLOT_Y, SMA_BRIDGES)

# the jacks on the far end, left to right as seen from the top: OUT A, REF IN, PPS IN, OUT B
SMA_Y = L - 7.0                # the jacks' centre pins: rot 270, the barrel 4.6 mm past the edge (body to 11.63)
SMA_ROT = 270
SMA_X = {"OUT_A": 14.0, "REF_IN": 34.0, "PPS_IN": 46.0, "OUT_B": 66.0}
if _REV.RC3:
    SMA_X = dict(SMA_X, REF_IN=33.0, PPS_IN=47.0)          # (RC3 D7, with SMA_BRIDGES above)
LINE_X = {"A": 14.0, "B": 66.0}  # each channel's RF line (its switch column), straight down to its jack


# ---- rev B: the GNSS strip and the stretch from rev A's coordinates ----------------------------------------------------
GNSS_STRIP = (COLD_SLOT_Y + SLOT_W, COLD_SLOT_Y + SLOT_W + STRIP)      # y 27-49
# the two front ends' shields, one a compartment (docs/research/REVB_PARTS.md): a Harwin S03-15100300R can (15 x 10 mm
# wall lines, 3.15 mm tall, clipped on by hand onto six machine-placed S0911-46R clips, JLCPCB C3308714); its land a
# 0.6 mm ring on the wall line, 1 mm between two rings.  FRAMES gives each can's wall-line rectangle (x0, y0, x1, y1).
# Lane 0 (channel A's side): the input can above, its chain running from the U.FL over its inner end toward the edge;
# through the wall (on In2) into the output can, back toward the middle; out at its inner end to sampler 0.  Lane 1
# the mirror image.
FRAME_W, FRAME_H, FRAME_LAND, FRAME_GAP = 15.0, 10.0, 0.6, 1.0
FRAME_PITCH = FRAME_H + FRAME_LAND + FRAME_GAP          # 11.6: one can's wall line to the next's
# each can's six clips, from its centre (Harwin's spacing, both long walls and both ends); the lower can's top-wall
# clips sit nearer its middle, so they do not face the upper can's bottom-wall clips across the 1 mm gap
CLIPS = {0: [(-4.5, -5.0, 0), (4.5, -5.0, 0), (-6.0, 5.0, 0), (6.0, 5.0, 0), (-7.5, 0.0, 90), (7.5, 0.0, 90)],
         1: [(-2.0, -5.0, 0), (2.0, -5.0, 0), (-4.5, 5.0, 0), (4.5, 5.0, 0), (-7.5, 0.0, 90), (7.5, 0.0, 90)]}
FRAMES = {}
for _lane, _xc in ((0, 28.0), (1, W - 28.0)):
    _yc = GNSS_STRIP[0] + 3.5 + FRAME_LAND / 2 + FRAME_H / 2    # the U.FL above the input can's inner end
    for _k in (0, 1):
        _y = _yc + _k * FRAME_PITCH
        FRAMES[(_lane, _k)] = (_xc - FRAME_W / 2, _y - FRAME_H / 2, _xc + FRAME_W / 2, _y + FRAME_H / 2)


def revb_y(y):
    """A zone position (y) written for rev A, moved for rev B: below the cold slot by the strip, through the banks
    stretched by the rows' extra length, below them by all of it."""
    if y <= COLD_SLOT_Y + SLOT_W:
        return y
    a, b = REVA_BANK
    t = min(1.0, max(0.0, (y - a) / (b - a)))
    return y + STRIP + ROW_EXTRA * t


# (RC3, review B12; Pod layout agent 12, 2026-12-02) the copper layer numbers, top down, each in copper on its own layer:
# x, the first number's y, the pitch and the text height, board mm; LADDER_BOX is the rule area (no fill, track or via on
# any copper layer) round them.  On the left edge below bank A, beside channel A's line column (x 9-19), where campaign
# c1 had no part on either face and only two router tracks
# (plan g7 helper, 2026-12-09) 0.7 mm further in (x 2.0 -> 2.7, the box 0.9-3.1 -> 1.6-3.8): the edge stitching's
# ground vias at x 0.8 then stand beside the strip (gen/edge_plan.py; the old box left 9.4 mm of the west edge unstitched)
LADDER = (2.7, gy(112.6), 1.4, 1.0)
LADDER_BOX = (1.6, gy(111.8), 3.8, gy(112.6) + 1.4 * 5 + 1.0)

