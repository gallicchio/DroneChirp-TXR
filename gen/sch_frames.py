"""Frames, titles and "why" boxes: how every schematic sheet explains itself (docs/SCHEMATIC_STYLE.md section 5).

The manner is GPSDO-PYNQ-Z2's: each section of a sheet stands in a dashed frame whose title says what it is and what
the signal does in it ("L1 FRONT END      filter -> amplify -> ..."), and coloured boxes in the frame say why it is
done this way.  A box's colour is its kind:

    why   (blue)    what the section does and why this is the right way to do it
    part  (yellow)  why this part, and what it is asked to carry
    level (green)   what is on the wire here: volts, dBm, seconds
    warn  (pink)    what goes wrong if it is changed, or what to mind on the bench

Every number in a box has its source in the sheet's module or in the document the box names.  The same file in both
DroneChirp repositories (tools/parity_manifest.json).
"""
import math
import sch_util as U
from sch_util import G

COLOR = {"why": (219, 234, 254), "part": (255, 243, 205), "level": (225, 243, 225), "warn": (255, 221, 221)}
FRAMES = {}                     # sheet file -> [(x0, y0, x1, y1, name)]


def head(name, line, x=17.78, y=19.05, size=3.0):
    """The sheet's own title and, under it, one line that says what the sheet does."""
    U.S.text(x, y, name, size=size, bold=True)
    U.S.text(x, y + 5.08, line, size=1.6, italic=True)


def frame(x, y, w, h, name, flow="", size=2.0, tx=3.81):
    """A dashed frame round one section, its name and its signal's path inside the top edge (tx: how far in)."""
    U.S.rect(x, y, w, h, style="dash", width=0.25)
    U.S.text(x + tx, y + 6.35, name, size=size, bold=True)
    if flow:
        U.S.text(x + tx + U.kisch.snap(U.kisch.text_w(name, size) * 1.12 + 7.62), y + 6.35, flow, size=size * 0.8, bold=True)
    FRAMES.setdefault(U.S.filename, []).append((x, y, x + w, y + h, name))
    return (x, y, x + w, y + h)


def _fit(text, size, w):
    """The text wrapped to the most columns whose drawn width fits a box w wide."""
    k = U.kisch
    cols = max(12, int((w - 2.5) / (size * 0.62)))
    while cols > 12 and k.text_w(k.wrap(text, cols), size) * 1.15 + 2.5 > w:
        cols -= 1
    return cols


def why(x, y, w, title, text, kind="why", size=1.27, h=None):
    """One box, w wide: its headline in capitals, then the reason.  Returns the height it takes."""
    s = title + "\n" + text
    cols = _fit(s, size, w)
    U.S.note(x, y, s, size=size, cols=cols, color=COLOR[kind], w=w, h=h)
    return _height(s, size, cols)


def _height(s, size, cols):
    k = U.kisch
    return math.ceil((k.text_h(k.wrap(s, cols), size) * 1.05 + 2.4) / k.GRID) * k.GRID


def whys(x, y, w, boxes, size=1.27, gap=3.81, weights=None):
    """A row of boxes across the width w, all as tall as the tallest: boxes = [(kind, title, text), ...].  Returns the
    row's height."""
    n = len(boxes)
    weights = weights or [1.0] * n
    free = w - gap * (n - 1)
    ws = [math.floor(free * v / sum(weights) / 1.27) * 1.27 for v in weights]
    h = max(_height(t + "\n" + s, size, _fit(t + "\n" + s, size, wi)) for (_, t, s), wi in zip(boxes, ws))
    for (kind, t, s), wi in zip(boxes, ws):
        why(x, y, wi, t, s, kind=kind, size=size, h=h)
        x += wi + gap
    return h


def stack(x, y, w, boxes, size=1.27, gap=3.81):
    """Boxes one under the other, all w wide.  Returns the height they take together."""
    y0 = y
    for kind, t, s in boxes:
        y += why(x, y, w, t, s, kind=kind, size=size) + gap
    return y - gap - y0


def at_node(x, y, text, size=1.0):
    """A short italic remark at a node or a part."""
    U.S.text(x, y, text, size=size, italic=True)


def faults(S):
    """Anything that stands across a frame's edge, and frames that overlap: the build stops on these."""
    out = []
    fr = FRAMES.get(S.filename, [])
    for x0, y0, x1, y1, s in S.texts + [i for i in S.items if not i[4].startswith("sheet:")]:
        for a, b, c, d, name in fr:
            inside = a <= x0 and x1 <= c and b <= y0 and y1 <= d
            clear = x1 <= a or x0 >= c or y1 <= b or y0 >= d
            if not inside and not clear:
                out.append("across the frame %r: %r at (%.0f,%.0f)-(%.0f,%.0f)" % (name[:24], s[:28], x0, y0, x1, y1))
    for i, a in enumerate(fr):
        for b in fr[i + 1:]:
            if a[0] < b[2] - 0.1 and b[0] < a[2] - 0.1 and a[1] < b[3] - 0.1 and b[1] < a[3] - 0.1:
                out.append("frames overlap: %r and %r" % (a[4], b[4]))
    return out


# ---- two-pin parts whichever way round the netlist has them ----------------------------------------------------------
def lie(key, ref, xc, y, pin1="l", above=True, fs=1.27, **kw):
    """A two-pin part lying on row y, its pin 1 at the left ("l") or the right ("r").  Returns (left end, right end)."""
    if pin1 == "l":
        return U.series(key, xc, y, ref=ref, above=above, fsize=fs, **kw)
    ra, va = ((xc, y - 5.08), (xc, y - 3.81)) if above else ((xc, y + 3.81), (xc, y + 5.08))
    pl = U.part(key, ref, xc, y, rot=270, ref_at=ra, val_at=va, fsize=fs, justify="center", **kw)
    a, b = sorted(U._pins(pl), key=lambda q: q[0])
    return a, b


def stand(key, ref, x, yc, pin1="t", text="right", fs=1.27, **kw):
    """A two-pin part standing with its middle at (x, yc), its pin 1 at the top ("t") or the bottom ("b").  Returns
    (top end, bottom end)."""
    if pin1 == "t":
        return U.vpart(key, ref, x, yc, fsize=fs, text=text, **kw)
    return U.vpart(key, ref, x, yc, fsize=fs, text=text, rot=180, **kw)


def hang(key, ref, x, y, net="GND", drop=G, text="right", pin1="t", fs=1.27, **kw):
    """A part hanging from the node (x, y) down to ground (or net's flag; None: left open).  Returns its bottom end."""
    t, b = stand(key, ref, x, y + drop + 3.81, pin1=pin1, text=text, fs=fs, **kw)
    U.W((x, y), t)
    if net:
        U.gnd(*b, net=net)
    return b


def pull(key, ref, x, y, rail, rise=G, text="right", pin1="t", fs=1.27, **kw):
    """A pull-up standing on the node (x, y), the rail's flag on top.  Returns its top end."""
    t, b = stand(key, ref, x, y - rise - 3.81, pin1=pin1, text=text, fs=fs, **kw)
    U.W(b, (x, y))
    U.flag(rail, *t)
    return t


def dec(pin, rail, caps, dy=7.62, fs=1.27, pwr=False):
    """Decoupling at a supply pin that points up: a riser, the rail's flag on top, each capacitor hanging from the
    riser's top.  caps: (part key, reference, dx), dx its place right (+) or left (-) of the riser."""
    x, y = pin
    yj = y - dy
    U.W((x, y), (x, yj), (x, yj - G))
    U.flag(rail, x, yj - G)
    for sgn in (1, -1):
        xp = x
        side = sorted((c for c in caps if c[2] * sgn > 0), key=lambda c: abs(c[2]))
        for i, (k, ref, dx) in enumerate(side):
            U.W((xp, yj), (x + dx, yj))
            xp = x + dx
            t, b = U.vpart(k, ref, x + dx, yj + 3.81, fsize=fs, text="right" if dx > 0 else "left")
            U.gnd(*b)
            if i < len(side) - 1:
                U.J(x + dx, yj)
    if caps:
        U.J(x, yj)


def nm(x, y, net, size=1.0, right=False):
    """The net's name on its wire at (x, y), running right from x, or ending at x."""
    U.name(x, y, net, justify="right bottom" if right else "left bottom", size=size)


def port(x, y, net, shape, side="l", at=None, name=None):
    """A net that comes in at the left ("l") or leaves at the right ("r"): its hierarchical label at (x, y).  With
    `name`, the local label too, on the wire just inside."""
    U.S.hlabel(x, y, net, shape=shape, rot=180 if side == "l" else 0)
    if name:
        nm(x + 1.27 if side == "l" else x - 1.27, y, net, right=side == "r")


def foot(fr, boxes, size=1.27, gap=3.81, weights=None):
    """The row of boxes along the bottom of a frame (as frame() returned it).  Returns the row's top edge."""
    x0, y0, x1, y1 = fr
    w = x1 - x0 - 7.62
    n = len(boxes)
    ws = weights or [1.0] * n
    free = w - gap * (n - 1)
    h = max(_height(t + "\n" + s, size, _fit(t + "\n" + s, size, math.floor(free * v / sum(ws) / 1.27) * 1.27))
            for (_, t, s), v in zip(boxes, ws))
    y = U.kisch.snap(y1 - 3.81 - h)
    whys(x0 + 3.81, y, w, boxes, size=size, gap=gap, weights=weights)
    return y


def loose(S):
    """Wire ends that meet nothing: no pin, no other wire, no label (KiCad's ERC would say so; this says where)."""
    from collections import Counter
    P = lambda x, y: (round(x, 2), round(y, 2))
    segs = [(P(a, b), P(c, d)) for a, b, c, d in S._segs]
    ends = Counter(p for s in segs for p in s)
    held = {P(*p[:2]) for p in S.pinpts} | {P(*p[:2]) for p in S.labelpts} | {P(*p[:2]) for p in S._manual_j}

    def inside(s, p):
        (x0, y0), (x1, y1) = s
        return (x0 == x1 == p[0] and min(y0, y1) < p[1] < max(y0, y1)) or (y0 == y1 == p[1] and min(x0, x1) < p[0] < max(x0, x1))
    return ["loose wire end at (%.2f, %.2f)" % p for p, n in ends.items()
            if n == 1 and p not in held and not any(inside(s, p) for s in segs)]
