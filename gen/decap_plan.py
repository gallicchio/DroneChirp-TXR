"""The CML, clock and PLL parts' decoupling at their supply pins, by hand (S3's PDN rule, docs/SIMULATION_PLAN.md
section 5, 2026-11-26): every CML, LVPECL or PLL supply pin has its 100 pF and its 100 nF within 1 mm (pin pad edge to
capacitor pad edge), on the same side or directly beneath on a via the pin shares; and a 1 uF X7R beside each NB7V52M.
S3 had found the nearest capacitor 4-10 mm from these pins (1.6-9 ohm at 100 MHz, 12-29 ohm at 1 GHz).

gen/placement.revb_parts puts the parts where parts() says; gen/routes.revb_copper lays copper() with the rest of the
planned copper (each segment checked exactly against what is already there).  No imports: KiCad's own Python reads it.

Board millimetres (gen/outline.py's frame).  Every position is written from the pin it serves (pin(ref, num) -> (x, y)
of the placed pad), so a chip that moves takes its capacitors and their copper with it.  A part is given by where each of
its pads goes, keyed by the pad's net, and its side.  Copper is revb_plan's: ("track", NET, LAYER, [points], width), LAYER
the router's index (0 F.Cu, 1 In2, 2 B.Cu, 3 In3), and ("via", NET, (x, y)), 0.45/0.25 mm.

The way each pin is served:
  - the top layer round these chips is full (the flip-flops' legs and DC blocks, the samplers' pull-ups and output
    blocks, the fanout's clock legs, the PLL's ring of passives), and the bottom under them is mostly free, so the pin
    takes a short track to a via of its own just off its pad, and the capacitors stand on B.Cu under the pin, each
    supply pad beside that via on a short stub;
  - a ground pad goes to a ground via of its own where the top layer has room for one (a spot clear of every pad and
    planned line); under the ADCLK944 and the LMX2572 the top layer has the chip's pins there, so the ground pad goes on
    a short stub to the nearest via of the chip's own paddle grid (routing.ep_vias: the fanout's one at its centre, the
    PLL's 5 x 5 at 0.8 mm), 0.2-1.1 mm off;
  - the 1 uF for each NB7V52M beside its 100 pF and 100 nF, on the same supply copper.

Two pins needed a neighbour moved (approved by the coordinator, 2026-11-26): J802 (sampler 1's MMCX, B.Cu) 0.8 mm up,
clear of U810's pin 12, and TP410 (+3V3_PLL's test pad, B.Cu) 0.5 mm down, clear of the LMX2572's pin 7 via.
"""
W_PIN = 0.25      # a supply pin to its via, as wide as the pin
W_SUP = 0.3       # a capacitor's supply pad to the via (B.Cu)
W_GND = 0.25      # a ground pad to its via


def _t(cu, net, layer, pts, w):
    cu.append(("track", net, layer, [tuple(p) for p in pts], w))


def _v(cu, net, p):
    cu.append(("via", net, tuple(p)))


def tx_flipflop(pin, ff, c100p, c100n, c1u):
    """A transmit flip-flop (U201, U301: rot 270, pin 12 = VCC at the right end of its bottom row, Q and Q-bar beside it
    going down to their DC blocks).  The pin's via 0.5 mm right of and 0.65 mm below its centre (where the fan-out had
    put one), the three capacitors upright on B.Cu under the pin row's right end, side by side: the 100 pF under pin
    11, the 100 nF under pin 12, the 1 uF under pin 10; their ground vias below them, between the DC blocks and either
    side of them (the only spots there clear on the top layer)."""
    x, y = pin(ff, "12")
    N = "+2V5_CML"
    v = (x + 0.5, y + 0.65)
    a = (x - 0.72, y + 0.984)                 # the 100 pF's supply pad (upright, ground pad 0.96 below)
    b = (x + 0.48, y + 1.294)                 # the 100 nF's
    c = (x - 1.82, y + 0.984)                 # the 1 uF's
    parts = {c100p: ("B", {N: a, "GND": (a[0], a[1] + 0.96)}),
             c100n: ("B", {N: b, "GND": (b[0], b[1] + 0.96)}),
             c1u: ("B", {N: c, "GND": (c[0], c[1] + 0.96)})}
    cu = []
    _t(cu, N, 0, [(x, y), (x, y + 0.344), v], W_PIN)
    _v(cu, N, v)
    _t(cu, N, 2, [v, b], W_SUP)
    _t(cu, N, 2, [v, a, c], W_SUP)
    # (P27, 2026-11-26: the legs' option (a) puts the loopback taps' far pads and F-B vias under the pins, between the
    # old ground vias.)  Each capacitor's ground pad to a ground via of the legs' row (gen/placement TAP_*): the 100 pF's
    # to the balun's middle via between the two loop vias, the 100 nF's and the 1 uF's to the loop vias' own ground
    # vias, 0.95 mm out from each (Q's and Q-bar's).  The loop vias' row: the pins' run, the tap's pitch, TAP_VIA_DY.
    import placement as PL
    xc = x - 0.75                             # the chip's centre line (pin 12 is 1.5 pitches right of it)
    yv = y + PL.TAP_PIN_RUN + 1.02 + PL.TAP_VIA_DY
    gm = (xc, yv + PL.TAP_MID_DY)
    gq = (xc + PL.TAP_LOOP_DX + PL.TAP_GND_DX, yv)
    gn = (xc - PL.TAP_LOOP_DX - PL.TAP_GND_DX, yv)
    for (px, py), g in ((a, gm), (b, gq), (c, gn)):
        _t(cu, "GND", 2, [(px, py + 0.96), g], W_GND)
        _v(cu, "GND", g)
    return parts, cu


def sampler0(pin):
    """Sampler 0 (U710, rot 0: pin 12 = VCC at the top of its right side, Q and Q-bar below it to their pull-ups R715,
    R716).  The pin's via 0.55 mm above it (the fan-out's spot), the 100 pF and 100 nF upright on B.Cu under the right
    pin column, their supply pads level with pin 12, their ground vias below the chip's bottom-right corner; the 1 uF
    upright above-right of the via, its ground via above it."""
    x, y = pin("U710", "12")
    N = "+2V5_CML"
    v = (x - 0.056, y - 0.55)
    a = (x + 0.464, y + 0.2)                  # the 100 pF's supply pad, ground 0.96 below
    b = (x - 0.526, y + 0.2)                  # the 100 nF's
    c = (x + 1.064, y - 0.72)                 # the 1 uF's supply pad, ground 0.96 above
    parts = {"C720": ("B", {N: a, "GND": (a[0], a[1] + 0.96)}),
             "C721": ("B", {N: b, "GND": (b[0], b[1] + 0.96)}),
             "C734": ("B", {N: c, "GND": (c[0], c[1] - 0.96)})}
    cu = []
    _t(cu, N, 0, [(x, y), v], W_PIN)
    _v(cu, N, v)
    for p in (a, b, c):
        _t(cu, N, 2, [v, p], W_SUP)
    for (px, py), g in (((a[0], a[1] + 0.96), (x + 0.394, y + 2.05)), ((b[0], b[1] + 0.96), (x - 0.156, y + 2.1)),
                        ((c[0], c[1] - 0.96), (c[0], c[1] - 1.7))):
        _t(cu, "GND", 2, [(px, py), g], W_GND)
        _v(cu, "GND", g)
    return parts, cu


def sampler1(pin):
    """Sampler 1 (U810, rot 0, pin 12 as sampler 0's): sampler 0's pattern since J802 (the MMCX of its D pick-off, on
    B.Cu under the chip) moved 0.8 mm up (2026-11-26; until then it filled the bottom under pin 12).  The pin's via
    0.55 mm above it, the 100 pF and 100 nF upright on B.Cu under the right pin column, their ground vias below the
    chip's bottom-right corner; the 1 uF upright right of the 100 pF, its ground via between C830's and C831's pads."""
    x, y = pin("U810", "12")
    N = "+2V5_CML"
    v = (x - 0.056, y - 0.55)
    a = (x + 0.464, y + 0.2)                  # the 100 pF's supply pad, ground 0.96 below
    b = (x - 0.526, y + 0.2)                  # the 100 nF's
    c = (x + 1.454, y + 0.2)                  # the 1 uF's
    parts = {"C820": ("B", {N: a, "GND": (a[0], a[1] + 0.96)}),
             "C821": ("B", {N: b, "GND": (b[0], b[1] + 0.96)}),
             "C834": ("B", {N: c, "GND": (c[0], c[1] + 0.96)})}
    cu = []
    _t(cu, N, 0, [(x, y), v], W_PIN)
    _v(cu, N, v)
    _t(cu, N, 2, [v, b], W_SUP)
    _t(cu, N, 2, [v, a, c], W_SUP)
    for (px, py), g in (((a[0], a[1] + 0.96), (x + 0.394, y + 2.05)), ((b[0], b[1] + 0.96), (x - 0.156, y + 2.1)),
                        ((c[0], c[1] + 0.96), (x + 2.144, y + 0.65))):
        _t(cu, "GND", 2, [(px, py), g], W_GND)
        _v(cu, "GND", g)
    return parts, cu


def fanout(pin):
    """The ADCLK944 (U103, rot 90): VCC on pins 8 (top of its right side) and 13 (top of its left side), each with a
    100 pF and a 100 nF.  Each pin's via 0.55 mm above it, inside the courtyard's corner (the fan-out's spots); the two
    capacitors upright on B.Cu under that pin column, supply pads level with the pin: the 100 nF straight under the pin,
    its ground via below the chip's corner; the 100 pF inboard of it, its ground pad on a 0.7 mm stub to the paddle's via
    (the top layer there is the chip's pins).  Every pad here stays 0.45 mm clear of that via: the router keeps a via
    0.385 mm from any pad, whatever its net, and at 0.1 mm off it routing.ep_vias had left the via out (the first planned
    build; so too the PLL's grid beside its pin-37 pair).  C144 (U107's 100 pF, B.Cu) stands over the left pair's upper
    end."""
    cu, parts = [], {}
    N = "+2V5_CML"
    for num, s, c100p, c100n in (("8", +1, "C126", "C127"), ("13", -1, "C128", "C129")):
        x, y = pin("U103", num)
        v = (x + 0.044, y - 0.55) if s > 0 else (x - 0.544, y - 0.55)
        a = (x - s * 0.69, y + 0.08)          # the 100 pF's supply pad (upright, ground 0.96 below; that pad 0.45 mm
        b = (x + s * 0.30, y + 0.08)          # clear of the paddle's via, or routing.ep_vias leaves the via out); the 100 nF's
        parts[c100p] = ("B", {N: a, "GND": (a[0], a[1] + 0.96)})
        parts[c100n] = ("B", {N: b, "GND": (b[0], b[1] + 0.96)})
        _t(cu, N, 0, [(x, y), v], W_PIN)
        _v(cu, N, v)
        _t(cu, N, 2, [v, b, a], W_SUP)
        g = (b[0], y + 2.05)
        _t(cu, "GND", 2, [(b[0], b[1] + 0.96), g], W_GND)
        _v(cu, "GND", g)
        ep = pin("U103", "EP")
        _t(cu, "GND", 2, [(a[0], a[1] + 0.96), ep], W_GND)      # to the paddle's via (routing.ep_vias: its centre)
    return parts, cu


def pll(pin):
    """The LMX2572 (U102, rot 90): its Vcc pins 7 (bottom row), 11 and 15 (right side), 21 and 26 (top row) and 37 (left
    side), all +3V3_PLL.  Each pin's via straight out from its pad end (0.15 mm off it); on B.Cu, in the band between the
    pins' vias and the paddle's 5 x 5 via grid, the pin's 100 pF and 100 nF (or the data sheet's 100 nF, C108/C110),
    supply pads beside the via, ground pads beside the grid's nearest via on a short stub.  Top row: upright, either side
    of the pin; the sides: lying along x, one level with the pin and one 1.0 mm further from the corner; pin 7 (bottom
    row): lying along x under the row."""
    N = "+3V3_PLL"
    cu, parts = [], {}
    ep = pin("U102", "EP")
    grid = [(ep[0] + 0.8 * i, ep[1] + 0.8 * j) for i in (-2, -1, 0, 1, 2) for j in (-2, -1, 0, 1, 2)]

    def near_ep(p):
        return min(grid, key=lambda q: (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2)

    def cap(ref, sup, gnd):
        parts[ref] = ("B", {N: sup, "GND": gnd})
        _t(cu, "GND", 2, [gnd, near_ep(gnd)], W_GND)
    # top row: pins 26 and 21; via 0.862 mm above the pin's centre, the capacitors upright 0.5 mm either side
    for num, (left, right) in (("26", ("C167", "C164")), ("21", ("C163", "C110"))):
        x, y = pin("U102", num)
        v = (x, y - 0.862)
        _t(cu, N, 0, [(x, y), v], W_PIN)
        _v(cu, N, v)
        for ref, dx in ((left, -0.5), (right, 0.5)):
            s = (x + dx, y - 0.312)
            cap(ref, s, (s[0], s[1] + 0.96))
            _t(cu, N, 2, [v, s], W_SUP)
    # the right side: pins 15 and 11; via 0.812 mm right of the pin's centre, the capacitors lying along x (supply pad
    # outboard, under the pin's outer end), one 0.25 mm below the pin's axis, one 0.75 mm above it
    for num, (near, far) in (("15", ("C162", "C166")), ("11", ("C161", "C108"))):
        x, y = pin("U102", num)
        v = (x + 0.812, y)
        _t(cu, N, 0, [(x, y), v], W_PIN)
        _v(cu, N, v)
        for ref, dy in ((near, 0.25), (far, -0.75)):
            s = (x + 0.292, y + dy)
            cap(ref, s, (s[0] - 0.96, s[1]))
            _t(cu, N, 2, [v, s], W_SUP)
    # the left side: pin 37; via 0.812 mm left of it, the capacitors lying along x, one 0.2 mm below the pin's axis and
    # one 1.2 mm below (above it are C140 and U108's lines)
    x, y = pin("U102", "37")
    v = (x - 0.912, y)
    _t(cu, N, 0, [(x, y), v], W_PIN)
    _v(cu, N, v)
    s1, s2 = (x - 0.352, y + 0.2), (x - 0.352, y + 1.2)     # ground pads 0.45 mm clear of the grid's vias
    cap("C165", s1, (s1[0] + 0.96, s1[1]))
    cap("C168", s2, (s2[0] + 0.96, s2[1]))
    _t(cu, N, 2, [v, s1, s2], W_SUP)
    # the bottom row: pin 7 (VccDIG), since TP410 (the rail's test pad, B.Cu) moved 0.5 mm down (2026-11-26; it had lain
    # where the via goes).  Via 0.812 mm below the pin; the 100 pF lying along x under the pin row, its supply pad under
    # the pin; the 100 nF (C107, the data sheet's) left of it, 0.45 mm lower, clear of pin 37's C168
    x, y = pin("U102", "7")
    v = (x, y + 0.812)
    _t(cu, N, 0, [(x, y), v], W_PIN)
    _v(cu, N, v)
    s1, s2 = (x - 0.38, y - 0.438), (x - 1.29, y + 0.012)
    cap("C160", s1, (s1[0] + 0.96, s1[1]))
    cap("C107", s2, (s2[0] - 0.96, s2[1]))
    _t(cu, N, 2, [v, s1, s2], W_SUP)
    return parts, cu


def _all(pin):
    out = [tx_flipflop(pin, "U201", "C205", "C206", "C298"), tx_flipflop(pin, "U301", "C305", "C306", "C398"),
           sampler0(pin), sampler1(pin), fanout(pin), pll(pin)]
    parts, cu = {}, []
    for p, c in out:
        parts.update(p)
        cu += c
    return parts, cu


def parts(pin):
    """{ref: (side, {net: (x, y)})} for every capacitor placed here."""
    return _all(pin)[0]


def copper(pin):
    """The planned copper: each pin's track to its via, each capacitor pad's stub, each ground pad's via."""
    return _all(pin)[1]
