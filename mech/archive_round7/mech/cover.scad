// DroneChirp-TXR thermal cover: two printed half-shells that close over the regulated zone, top and bottom, lined
// with closed-cell foam.  sim/thermal.py's "cover" cases assume it: the heater power it allows is in sim/THERMAL_LAYOUT.md
// (re-run for the 80 mm T-shaped pod).  The Tag-Connect is under it: take it off to program the pMCU.
//
// Each shell rests on the board's face along the two long edges (a 1.2 mm ledge) and across the two slots' bridges
// (its end walls stand over the cold slot, y 24-27, and the SMA slot, y 108.8-111.8, so the slots stay closed air
// gaps; each end wall clears the board by end_gap, because the lane bridges carry the flip-flops' input parts); its side skirts reach down past the board's edge to the board's mid-plane, where they meet the other
// shell's.  Two zip ties in the grooves across the roofs hold the pair together.  Nothing is screwed into the zone:
// a standoff there would be a heat path.
//
//   openscad -o mech/cover_top.stl -D 'part="top"' mech/cover.scad
//   openscad -o mech/cover_bottom.stl -D 'part="bottom"' mech/cover.scad
//
// Print in PETG or ASA (the zone runs at 65 C; PLA softens near 60 C).  Foam: 3 mm closed-cell polyethylene
// inside each roof, cut round the tallest parts.  The pod must go back into the same cover for every lab
// calibration run: the cover is part of what the calibration measures.

part = "both";                // "top", "bottom" or "both" (to look at)

// the pod (gen/outline.py: the T's body, W = 80, L = gen/outline.L in rev B; the zone y 27 to the SMA slot)
W = 80.0;                     // the body's width
L_board = 155.5;              // gen/outline.L (rev B: 123 + the 26.5 mm GNSS strip + ROW_EXTRA 6; keep in step)
T = 1.6;                      // board thickness
Y0 = 24.0;                    // the cover's cold-end wall: its outside face at the cold slot's cold edge (the LEDs end at y 20.0)
Y1 = L_board - 10.8;          // the jack-end wall's outside face, over the SMA slot (gen/outline.SMA_SLOT_Y + 3.4), short of the jacks' leg pads
end_gap = 1.0;                // each end wall stops this far above the board (the bridges' parts are 0.6 mm tall)

// the shells
wall = 1.6;                   // printed wall
gap = 0.25;                   // clearance round the board's edge
top_h = 7.0;                  // inside height above the board (the tallest top part is under 2 mm; 3 mm foam)
bot_h = 5.0;                  // inside height below (the heaters and BCP56s: 1.8 mm; 3 mm foam)
ledge = 1.2;                  // the strip of board face each shell rests on along the long edges (the pour, no parts)
tie_w = 3.0;                  // the zip-tie grooves
tie_d = 0.8;
// round seven (Prompt 45: a field input is never a U.FL): the GNSS inputs are edge SMAs (J701 on the left edge, J801 on
// the right, their centre pins at y 31.1: gen/revb_plan.JACK_PIN), so each side wall and skirt has a notch for the
// plug, 10 mm along the edge and the wall's whole height (the plug's hex, 9.2 mm across its corners, about the
// barrel's axis).  The rev B roof slots for U.FL plugs are gone.  The shield cans inside stand under 2.5 mm.
sma_y = 31.1;
notch = 10.0;

L = Y1 - Y0;

// one shell in its own frame: z = 0 is the board face it rests on, +z away from the board, y = 0 at Y0
module shell(h) {
    difference() {
        translate([-wall - gap, 0, 0]) cube([W + 2 * (wall + gap), L, h + wall]);
        translate([ledge, wall, -0.01]) cube([W - 2 * ledge, L - 2 * wall, h + 0.01]);     // the cavity over the zone
        for (yy = [0, L - wall])                                                            // the end walls' gap over the bridges
            translate([ledge, yy - 0.01, -0.01]) cube([W - 2 * ledge, wall + 0.02, end_gap + 0.01]);
        for (f = [0.25, 0.75])                                                              // the zip-tie grooves
            translate([-wall - gap - 0.01, f * L - tie_w / 2, h + wall - tie_d]) cube([W + 2 * (wall + gap) + 0.02, tie_w, tie_d + 0.01]);
    }
    for (x = [-wall - gap, W + gap])                                                        // the skirts, to the mid-plane
        translate([x, 0, -T / 2]) cube([wall, L, T / 2 + 0.01]);
}

// the GNSS SMAs' notches: through each side wall, its ledge and its skirt (x outside the cavity), z0 to z1
module sma_notches(z0, z1) {
    for (x0 = [-wall - gap - 0.01, W - ledge - 0.01])
        translate([x0, sma_y - notch / 2, z0]) cube([wall + gap + ledge + 0.02, notch, z1 - z0]);
}

module top() {
    difference() {
        translate([0, Y0, 0]) shell(top_h);
        sma_notches(-T / 2 - 0.01, top_h + wall + 0.01);
    }
}
module bottom() {
    difference() {
        translate([0, Y0, -T]) mirror([0, 0, 1]) shell(bot_h);
        sma_notches(-T - 0.01, -T / 2 + 0.01);                                                // its skirt only
    }
}

if (part == "top")    top();
if (part == "bottom") bottom();
if (part == "both") {
    color("orange", 0.7) top();
    color("steelblue", 0.7) bottom();
    color("green", 0.5) translate([0, 0, -T]) linear_extrude(T)      // the pod, for reference (gen/outline.OUTLINE)
        polygon([[15, 0], [65, 0], [65, 12], [80, 12], [80, L_board], [0, L_board], [0, 12], [15, 12]]);   // (body from y 12 since round seven)
}
