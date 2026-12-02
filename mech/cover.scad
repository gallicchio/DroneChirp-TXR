// DroneChirp-TXR thermal cover: two printed half-shells that close over the regulated zone, top and bottom, lined with
// closed-cell foam; two zip ties in the grooves across them hold them together.  sim/thermal.py's "cover" cases assume
// it (h 4 W/m^2 K over the zone); mech/README.md "Thermal" lists where it differs.  The cover is part of what the lab
// calibration measures: fit it, with its caps in, for every calibration run as well as in flight.
//
// Round eight (the mech agent, 2026-11-26), from round seven:
//   - the roof is 11.8 mm inside (it was 7.0): the GNSS jacks J701/J801 stand 9.65 mm and their plugs' 8 mm nuts reach
//     11.12 mm on the axis at 6.5; round seven's roof stood 2.5 mm into the jacks' bodies;
//   - the end walls drop tongues through the slots' milled pieces to the board's mid-plane, so they are open only over
//     the bridges (1.0 mm over their parts), which a sponge gasket closes; round seven's stood 1 mm off the board
//     across the whole width, a 78 mm slit into the zone at each end of each shell;
//   - the bottom is 8.0 mm inside with 6 mm of foam (it was 5.0 and 3), as on DroneChirp-ECP5's cover;
//   - capped ports over the zone's test points (four MMCX on top, five under the board) and the pMCU's Tag-Connect, so
//     they can be probed and programmed with the cover on;
//   - the ledge is a 1.5 mm foot chamfered into a 1.6 mm wall (it ran the wall's whole height);
//   - drawn in the board's frame (y down the board, left-handed with z up) and mirrored in y (FRAME), so the STLs are
//     the real, right-handed shapes: round seven drew in the board's frame directly, harmless only while the cover
//     was symmetric.
//
// The foam (the mech helper (foam), 2026-11-26): the roof foam is 9 mm (it was 3), for the pod's heater budget
// (docs/THERMAL.md: flight h 3.56 with the foams whole; mech/README.md has it with their cut-outs).  It leaves 2.8 mm
// over the board, so both foams are drawn here as parts, cut round every solid that reaches within foam_clr of their
// face and round the ports, and the check treats them, and the caps as fitted, as obstacles like the shells.  The caps'
// stems are now all 4.0 mm past the wall, at least cap_clr short of the part under their port: round eight's floor
// caps reached 0.95 mm into the bottom MMCX jacks, and with 9 mm of roof foam its roof caps would have reached theirs.
//
//   python3 mech/build.py          (board.scad from the placement, the STLs, the foams' DXFs, the check, the figures)

include <board.scad>

part = "both";                // "top", "bottom", "caps", "both" (to look at), "labelled" (the labels' close-ups); "foam_roof", "foam_floor", "caps_fitted"
                              // (the check's); "foam_roof_2d", "foam_floor_2d" (the die-cut outlines, seen from above)
show_parts = true;

// ---- the pod's rules (round seven) ---------------------------------------------------------------------------------------
wall = 1.6;                   // printed wall
gap = 0.25;                   // clearance round the board's edge
ledge = 1.2;                  // the strip of board face each shell rests on along the long edges (the pour, no parts)
end_gap = 1.0;                // the end walls stop this far from the board over the bridges (their parts are 0.6 mm tall)
tie_w = 3.0;  tie_d = 0.8;    // the zip-tie grooves
// ---- round eight ------------------------------------------------------------------------------------------------------------
top_h = 11.8;                 // inside height above the board: the SMA plugs' nuts reach 11.12 (axis 6.5 + 4.62)
bot_h = 8.0;                  // below
foam_thickness = 9.0;         // the roof foam, closed-cell PE: 9 mm for the heater budget (it was 3)
foam_top = foam_thickness;  foam_bot = 6.0;
foot_h = 1.5;                 // the ledge's foot, then 45 degrees out to the 1.6 mm wall
slot_clr = 0.3;  slot_end = 1.0;   // the tongues: from the slots' sides, and from their ends (the router's corner radius)
FRAME = [0, 1, 0];
// ---- the foams (the mech helper, 2026-11-26) ---------------------------------------------------------------------------------
foam_clr = 0.2;               // the roof foam is cut round every solid whose top comes within this of its face
foam_clr_bot = 0.5;           // the floor foam's: round eight's rule (anything within 0.5 mm of its face)
foam_side = 1.0;              // each cut-out stands this far clear of its part on every side (the die, the fit, the shell's play)
foam_wall = 0.2;              // each foam stops this short of the walls, where its face meets the ledge's chamfer
foam_web = 3.0;               // no strip of foam narrower than this (between two cut-outs, or a cut-out and the edge)
cap_clr = 0.5;                // a cap's stem stops this short of the part under its port, and of the foam's face
cap_stem = 4.0;               // and reaches no more than this past the wall: enough to grip the foam, and the air under it
                              // insulates better than PETG.  One length for every cap, so no cap can go in the wrong port
assert(top_h - foam_top - foam_clr >= 1.0 && bot_h - foam_bot - foam_clr_bot >= 1.0,
       "board.scad's FOAM_OBST holds only solids reaching 1.0 mm from the board");
// ---- the mid-span supports (the mode helper, 2026-12-01: review finding B7; mech/modes.py, mech/README.md) ------------------
// The cover hangs on the board, so on its own it adds mass to the board's first bending mode and little stiffness.
// Two things make it carry the board instead:
//   the props: two posts from the bottom shell's floor, each with a silicone disc on its tip, press the board up against
//     the top shell's ledge at mid-span, so the board follows the cover's walls whatever the printed ledges' fit;
//   the lugs: the top shell's ends reach the pod's own four mounting screws, so the cover is a beam between them
//     (nothing of them is inside the zone).
// mech/check_cover.py checks both; mech/modes.py reads PROPS and lugs from this file.
props = true;                 // false: round eight's bottom shell
// where each prop's disc meets the board's BOTTOM face, [x, y]: bare there (check_cover.txt lists what is nearest)
PROPS = [[8.75, 81.75], [75.75, 79.0]];
prop_d = 2.6;                 // the post's neck: all the heat it leaks passes through this
pad_d = 4.0;  pad_t = 2.0;    // the silicone disc on its tip, as bought (50 Shore A)
pad_squeeze = 0.3;            // how far the board presses the disc in, nominal
seat_d = 4.4;  seat_h = 0.9;  // the post flares at 45 degrees to a seat for the disc
rib_w = 1.6;  rib_h = 1.5;  rib_wall_h = 4.0;   // a rib along the floor from the side wall to the post, taller at the wall;
                              // it sits in a slit in the floor foam, the post in a hole foam_side clear of its seat
lugs = true;                  // false: round eight's top shell
lug_arm = 3.0;                // the cold-end arms' thickness
lug_z = 5.0;                  // the arms, and the wide part of their bosses, start this far above the board: over the
                              // cold end's parts and the GH plugs (4.25 mm)

PC = COLD_SLOT_Y + slot_clr;                         // the cold-end wall, y 24.3-25.9 (the cold slot: 24-27)
PJ = SMA_SLOT_Y + SLOT_W - slot_clr - wall;          // the jack-end wall, y 142.4-144.0 (the SMA slot: 141.3-144.3)
YA = PC;  YB = PJ + wall;                            // the cover's ends
X0 = -wall - gap;  X1 = W + gap + wall;
ZT = top_h + wall;  ZB = -T - bot_h - wall;
TIES = [44.0, 100.0];                                // clear of the ports and the GNSS notches, both shells
$fn = 40;

// the GNSS jacks' notches: the plug's 8 mm hex nut (9.24 across corners) on the axis: 10.4 wide (round seven's 10),
// from the skirt to the roof's underside (the roof stays whole), stopping 0.05 short of the end wall
sma_hw = 5.2;
module edge_cut(e, a, z0, z1) {
    y0 = max(a - sma_hw, YA + wall + 0.05);  y1 = min(a + sma_hw, YB - wall - 0.05);
    if (e == 0) translate([X0 - 1, y0, z0]) cube([1 - X0 + ledge + 0.5, y1 - y0, z1 - z0]);
    if (e == 1) translate([W - ledge - 0.5, y0, z0]) cube([ledge + 0.5 + X1 - W + 1, y1 - y0, z1 - z0]);
}
// the ports: MMCX 7 mm (a straight plug's 4.2 mm sleeve, and fingers); the Tag-Connect 11.6 x 8 (its plug's 10 x 5.2)
module port(kind) {
    if (kind == "MMCX") cylinder(d = 7.0, h = 100, center = true);
    if (kind == "TC2030") cube([11.6, 8, 100], center = true);
}
module tongues(z0, z1) {
    for (s = SLOTS) let (p = s[1] == COLD_SLOT_Y ? PC : PJ)
        translate([s[0] + slot_end, p, z0]) cube([s[2] - s[0] - 2 * slot_end, wall, z1 - z0]);
}
module ties(z0, z1) { for (y = TIES) translate([X0 - 1, y - tie_w / 2, z0]) cube([X1 - X0 + 2, tie_w, z1 - z0]); }
// the space between the end walls: the foot on the board's face, then out to the wall
module cavity(z0, dir, h) {
    hull() {
        translate([ledge, YA + wall, dir > 0 ? z0 - 0.01 : z0 - foot_h]) cube([W - 2 * ledge, YB - YA - 2 * wall, foot_h + 0.01]);
        translate([-gap, YA + wall, dir > 0 ? z0 + foot_h + ledge + gap : z0 - h])
            cube([W + 2 * gap, YB - YA - 2 * wall, h - foot_h - ledge - gap + (dir > 0 ? 0 : 0.01)]);
    }
}
module under_ends(z0, z1) {                          // the end walls stand end_gap off the board, over its width
    for (y = [YA, YB - wall]) translate([-gap, y - 0.01, z0]) cube([W + 2 * gap, wall + 0.02, z1 - z0]);
}

// the connector labels (the label helper, 2026-11-26): each RF connector's two lines (gen/silk.py's LABELS, the same as on
// the silkscreen), debossed LABEL_DEPTH into the shell's outside beside its notch or port, read from outside (a floor
// label from below, a wall label from that side).  Debossed, not raised: the shells print roof (floor) down.
// mech/labels.py places them (board.scad's LABELS) clear of the caps' flanges, the zip-tie grooves and the faces' edges
module label_lines(l) {
    translate([0, LABEL_PITCH / 2 - LABEL_SIZE / 2]) text(l[1], size = LABEL_SIZE, font = LABEL_FONT, halign = "center");
    translate([0, -LABEL_PITCH / 2 - LABEL_SIZE / 2]) text(l[2], size = LABEL_SIZE, font = LABEL_FONT, halign = "center");
}
module label_cut(l) {                                // mirror([0, 1, 0]): undo FRAME's, so the letters read right
    if (l[6] == "F") translate([l[3], l[4], ZT - LABEL_DEPTH]) mirror([0, 1, 0])
        linear_extrude(LABEL_DEPTH + 1) rotate(l[5]) label_lines(l);
    if (l[6] == "B") translate([l[3], l[4], ZB - 1]) mirror([0, 1, 0]) mirror([1, 0, 0])
        linear_extrude(LABEL_DEPTH + 1) rotate(l[5]) label_lines(l);
    if (l[6] == "R") translate([l[3] - LABEL_DEPTH, l[4], l[7]]) mirror([0, 1, 0]) rotate([90, 0, 90])
        linear_extrude(LABEL_DEPTH + 1) label_lines(l);
    if (l[6] == "L") translate([l[3] + LABEL_DEPTH, l[4], l[7]]) mirror([0, 1, 0]) rotate([90, 0, -90])
        linear_extrude(LABEL_DEPTH + 1) label_lines(l);
}

// a prop: the rib on the floor from the side wall, the post, its seat.  Its tip stops pad_t - pad_squeeze short of the
// board's bottom face
module prop(p) {
    zf = -T - bot_h;  zt = -T - (pad_t - pad_squeeze);
    xw = p[0] < W / 2 ? -gap - 0.5 : W + gap;                       // 0.5 mm into the side wall
    hull() {
        translate([p[0] - rib_w / 2, p[1] - rib_w / 2, zf - 0.01]) cube([rib_w, rib_w, rib_h + 0.01]);
        translate([xw, p[1] - rib_w / 2, zf - 0.01]) cube([0.5, rib_w, rib_wall_h + 0.01]);
    }
    translate([p[0], p[1], zf]) cylinder(d = prop_d, h = zt - seat_h - zf);
    translate([p[0], p[1], zt - seat_h]) cylinder(d1 = prop_d, d2 = seat_d, h = seat_h);
}
module prop_2d(p) {                                  // what the floor foam is cut for: a hole round the seat, a slit for the rib
    xw = p[0] < W / 2 ? -gap - 0.5 : W + gap + 0.5;
    translate([min(xw, p[0]), p[1] - rib_w / 2]) square([abs(xw - p[0]), rib_w]);
    translate([p[0], p[1]]) circle(d = seat_d + 2 * foam_side);
}
// a lug: a boss on a mounting hole outside the cover, joined to the top shell's end wall by an arm that ends flush with
// the roof.  The boss stands on the hole's pad and the screw clamps it there; the arm's top pushes and pulls on the
// roof's edge in the roof's own plane, so the end wall is not asked to carry a moment.  The pod's holes: M3 at the
// SYZYGY end (6.4 mm pads: a 6.0 mm boss, clear of J902's plug), M2 at the far end (4.4 mm pads).  Each boss is wider
// above; the screw's head sits in a counterbore, 6.0 (M3) or 5.0 mm (M2) above the board
function lug_cold(h) = h[1] < YA;
module lug(h) {
    cold = lug_cold(h);
    pad = cold ? 6.0 : 4.4;  wide = cold ? 9.0 : 7.6;  z1 = cold ? lug_z : 1.5;
    difference() {
        union() {
            translate([h[0], h[1], 0]) cylinder(d = pad, h = ZT);
            translate([h[0], h[1], z1]) cylinder(d = wide, h = ZT - z1);
            if (cold) translate([h[0] - lug_arm / 2, h[1], lug_z]) cube([lug_arm, YA + wall / 2 - h[1], ZT - lug_z]);
            else translate([h[0] - 2, YB - wall / 2, 1.5]) cube([4, h[1] - YB + wall / 2, ZT - 1.5]);
        }
        translate([h[0], h[1], -1]) cylinder(d = cold ? 3.4 : 2.4, h = ZT + 2);
        translate([h[0], h[1], cold ? 6.0 : 5.0]) cylinder(d = cold ? 6.4 : 4.4, h = ZT);
    }
}

module top_shell() {
    difference() {
        union() {
            difference() {
                translate([X0, YA, -T / 2]) cube([X1 - X0, YB - YA, T / 2 + ZT]);
                translate([-gap, YA - 1, -T]) cube([W + 2 * gap, YB - YA + 2, T]);                 // the board's place
                cavity(0, 1, top_h);
                under_ends(-0.01, end_gap);
            }
            tongues(-T / 2, end_gap + 0.01);
            if (lugs) for (h = HOLES) if (h[1] < YA || h[1] > YB) lug(h);
        }
        for (c = EDGE_CONN) edge_cut(c[2], c[3], -T / 2 - 0.01, top_h);
        intersection() {
            translate([-gap, YA + wall, top_h - 0.01]) cube([W + 2 * gap, YB - YA - 2 * wall, wall + 1.01]);
            for (c = PORTS) if (c[5] == "F") translate([c[2], c[3], 0]) rotate([0, 0, -c[4]]) port(c[1]);
        }
        ties(ZT - tie_d, ZT + 1);
        for (l = LABELS) if (l[6] != "B") label_cut(l);
    }
}

module bottom_shell() {
    difference() {
        union() {
            difference() {
                translate([X0, YA, ZB]) cube([X1 - X0, YB - YA, -T / 2 - ZB]);
                translate([-gap, YA - 1, -T]) cube([W + 2 * gap, YB - YA + 2, T]);
                cavity(-T, -1, bot_h);
                under_ends(-T - end_gap, -T + 0.01);
            }
            tongues(-T - end_gap - 0.01, -T / 2);
            if (props) for (p = PROPS) prop(p);
        }
        intersection() {
            translate([-gap, YA + wall, ZB - 1]) cube([W + 2 * gap, YB - YA - 2 * wall, wall + 1.01]);
            for (c = PORTS) if (c[5] == "B") translate([c[2], c[3], 0]) rotate([0, 0, -c[4]]) port(c[1]);
        }
        ties(ZB - 1, ZB + tie_d);
        for (l = LABELS) if (l[6] == "B") label_cut(l);
    }
}

// the port caps: a stem through the wall and into the foam, a flange outside; printed flange down.  The stem reaches
// cap_stem past the wall, and stops at least cap_clr short of the foam's face and of the part under the port (the MMCX
// jacks: 4.5 mm on top, 3.45 under the board)
function stem_in(c) = min(cap_stem, c[5] == "F" ? min(foam_top - cap_clr, top_h - c[6] - cap_clr)
                                                : min(foam_bot - cap_clr, bot_h - c[6] - cap_clr));   // inside the wall
module cap(kind, l) {
    if (kind == "MMCX") { cylinder(d = 10.0, h = 1.2); cylinder(d = 6.8, h = 1.2 + wall + l); }
    if (kind == "TC2030") { translate([-7.3, -5.5, 0]) cube([14.6, 11, 1.2]); translate([-5.7, -3.9, 0]) cube([11.4, 7.8, 1.2 + wall + l]); }
}
module caps() {
    for (i = [0 : len(PORTS) - 1]) translate([(i % 5) * 17, floor(i / 5) * 14, 0]) cap(PORTS[i][1], stem_in(PORTS[i]));
}
module caps_fitted() {                                // in their ports, flanges on the shells' outsides
    for (c = PORTS) translate([c[2], c[3], c[5] == "F" ? ZT + 1.2 : ZB - 1.2]) rotate([0, 0, -c[4]])
        mirror([0, 0, c[5] == "F" ? 1 : 0]) cap(c[1], stem_in(c));
}

// ---- the foams: die-cut closed-cell PE, adhesive side to the roof (floor).  Each fills the cavity between the walls,
// foam_wall short of them where its face meets the chamfer, less a cut-out foam_side round every solid that reaches
// within foam_clr (foam_clr_bot) of its face (board.scad's FOAM_OBST: the parts and the GNSS plugs' nuts) and round
// each port in its shell; any strip of it narrower than foam_web is dropped (it would tear off the die)
function cav_x(d) = d >= foot_h + ledge + gap ? -gap : (d <= foot_h ? ledge : ledge - (d - foot_h));   // the wall at d off the board
function reaches(b, face) = face == "F" ? b[6] > top_h - foam_top - foam_clr : b[5] < -T - (bot_h - foam_bot - foam_clr_bot);
module foam_2d(face) {
    x0 = cav_x(face == "F" ? top_h - foam_top : bot_h - foam_bot) + foam_wall;
    offset(r = foam_web / 2 - 0.01) offset(r = -foam_web / 2 + 0.01) difference() {   // the narrow strips dropped
        translate([x0, YA + wall + foam_wall]) square([W - 2 * x0, YB - YA - 2 * wall - 2 * foam_wall]);
        for (b = FOAM_OBST) if (reaches(b, face))
            translate([b[1] - foam_side, b[2] - foam_side]) square([b[3] - b[1] + 2 * foam_side, b[4] - b[2] + 2 * foam_side]);
        for (c = PORTS) if (c[5] == face) translate([c[2], c[3]]) rotate(-c[4]) projection() port(c[1]);
        if (props && face == "B") for (p = PROPS) prop_2d(p);
    }
}
module foam_roof() { translate([0, 0, top_h - foam_top]) linear_extrude(foam_top) foam_2d("F"); }
module foam_floor() { translate([0, 0, -T - bot_h]) linear_extrude(foam_bot) foam_2d("B"); }

module board() {
    difference() {
        translate([0, 0, -T]) linear_extrude(T) polygon(OUTLINE);
        for (s = SLOTS) translate([s[0], s[1], -T - 1]) cube([s[2] - s[0], s[3] - s[1], T + 2]);
    }
}

if (part == "caps") caps();
if (part == "foam_roof_2d") mirror(FRAME) foam_2d("F");
if (part == "foam_floor_2d") mirror(FRAME) foam_2d("B");
mirror(FRAME) {
    if (part == "top") top_shell();
    if (part == "bottom") bottom_shell();
    if (part == "foam_roof") foam_roof();
    if (part == "foam_floor") foam_floor();
    if (part == "caps_fitted") caps_fitted();
    if (part == "both") {
        color("orange", 0.55) top_shell();
        color("steelblue", 0.55) bottom_shell();
        color("khaki") caps_fitted();
        color("white", 0.6) { foam_roof(); foam_floor(); }
        if (show_parts) {
            color("green") board();
            color("dimgray") for (b = PARTS_SHOW) translate([b[0], b[1], b[2]]) cube([b[3] - b[0], b[4] - b[1], b[5] - b[2]]);
        }
    }
}

// the labels' close-ups (mech/build.py): the built STLs as printed (the deboss as cut, which the preview of the CSG
// draws poorly), opaque, with the board and its parts
if (part == "labelled") {
    color("orange") import("cover_top.stl");
    color("steelblue") import("cover_bottom.stl");
    color("khaki") import("cover_caps_fitted.stl");
    mirror(FRAME) {
        color("green") board();
        color("dimgray") for (b = PARTS_SHOW) translate([b[0], b[1], b[2]]) cube([b[3] - b[0], b[4] - b[1], b[5] - b[2]]);
    }
}
