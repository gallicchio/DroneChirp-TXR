#!/usr/bin/env python3
"""Has every footprint on the board been compared with the part that will stand on it? None is passed over.

    python3 mfg/lands_check.py mfg/release/FOOTPRINT_CHECK.txt [BOARD.kicad_pcb]

mfg/footprint_check.py lays JLCPCB's land pattern of every code in the order's list on our pads. It cannot see a part that JLCPCB has no drawing of, nor asks
about one that is not in the list (not fitted, sent in, fitted by hand). On another board such a part had its pads turned by 90 degrees through fifteen releases
(ai-pcb-design, guide/verification/gates.md, check 4). This gate starts from every footprint on the board, takes away those that the report compared, and holds
each of the rest against its maker's OUTLINE drawing, transcribed below, in tools/check_lands.py (a copy of ai-pcb-design/tools/lands/check_lands.py).
A footprint that is in neither fails by its name. The shield cans' clips are also asked whether each stands on its can's wall, along it.

The same file serves both DroneChirp boards: a row whose footprint is not on this board is left out and named in the output.
Frame: the footprint's own, from the side the part stands on; mm; x to the right, y down; centre and size. Nominal sizes unless said.
"""
import math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(ROOT, "tools")]
import check_lands as CL                                                                                  # noqa: E402


def pe42540():
    """pSemi DOC-77985-6.01, figure 22. The bottom view has pin 1 at the top right, numbers running down; from above they run down the left side.
    A contact is b1 x c1 (0.26 x 0.435), its outer end f = 0.10 inside the 5.00 mm body; the exposed pad D1 x E1 is 3.03 square."""
    b1, c1, r = 0.26, 0.435, 5.00 / 2 - 0.10 - 0.435 / 2
    s = [-1.75 + 0.5 * i for i in range(8)]
    return ([[str(1 + i), -r, s[i], c1, b1] for i in range(8)] + [[str(9 + i), s[i], r, b1, c1] for i in range(8)] +
            [[str(17 + i), r, -s[i], c1, b1] for i in range(8)] + [[str(25 + i), -s[i], -r, b1, c1] for i in range(8)] + [["EP", 0, 0, 3.03, 3.03]])


def ms12():
    """LTC6957 sheet (6957fb) page 36, LTC DWG 05-08-1668 rev A. Drawn lying, pin 1 at the bottom left; turned a quarter clockwise here.
    4.90 across the leads' tips, feet 0.53 long and 0.22 to 0.38 wide (0.38 taken), pitch 0.65."""
    x, y = 4.90 / 2 - 0.53 / 2, [-1.625 + 0.65 * i for i in range(6)]
    return [[str(1 + i), -x, y[i], 0.53, 0.38] for i in range(6)] + [[str(7 + i), x, -y[i], 0.53, 0.38] for i in range(6)]


def sot89():
    """JEDEC TO-243 as Analog Devices draws it (ADL5611 rev B, figure 33): Mini-Circuits' own drawing, DF782, is not in the PGA-103+ sheet. Pin places from that
    sheet's page 3: from above, tab to the right, 1 at the top. Body 2.45 (from -1.225), leads 0.975 beyond it, 4.095 over all; leads 0.42, the middle one 0.46;
    the middle lead is bare for 1.252 below, the tab for 2.38, 1.65 wide."""
    tip, end = -1.225 - 0.975, -1.225 - 0.975 + 4.095
    return [["1", tip + 0.975 / 2, -1.5, 0.975, 0.42], ["3", tip + 0.975 / 2, 1.5, 0.975, 0.42], ["2", tip + 1.252 / 2, 0, 1.252, 0.46], ["2", end - 2.38 / 2, 0, 2.38, 1.65]]


def qth020():
    """Samtec QTH-XXX-XX-X-D-DP-XX rev K, sheet 1: 7.11 over the tails, feet 0.94 long and 0.20 wide, pairs 0.50 apart every 1.50, 14.00 from the first contact to the
    last; alignment pins of 0.95 at +-(20.00 - 1.52) / 2, 0.953 inside the 5.97 mm body's side of row 01. The first contact's distance from the pin (1.99) and the
    ground blade's feet, 0.38 thick, are dimensioned only in Samtec's land drawing (rev H); our footprint came from Opal Kelly's template, not from it."""
    y, x0, pin = 7.11 / 2 - 0.94 / 2, -9.24 + 1.99, 0.95 * 0.7
    t = [[str(1 + 4 * k + 2 * j + row), x0 + 1.5 * k + 0.5 * j, (y if row else -y), 0.20, 0.94] for k in range(10) for j in range(2) for row in range(2)]
    t += [["0", s * a, 0, w, 0.38] for s in (-1, 1) for a, w in ((8.445, 2.3), (3.175, 4.4))]
    return t + [["", s * 9.24, -(5.97 / 2 - 0.953), pin, pin, "pin"] for s in (-1, 1)]


def clip():
    """Harwin S0911-46R sheet 2: a T-shaped base inside 2.30 x 1.20; the whole rectangle is asked. The jaws close across the 1.20, so the can's wall runs along the 2.30."""
    return [["1", 0, 0, 2.30, 1.20]]


def can():
    """Harwin S03-XXXXXXX0 sheet 3: A = 15.0 and B = 10.0 between the middles of the 0.15 mm walls. Its lower edge stands on our bare ring."""
    return [["1", 0, s * 5.0, 15.15, 0.15] for s in (-1, 1)] + [["1", s * 7.5, 0, 0.15, 10.15] for s in (-1, 1)]


def balls(rows, pitch, dia, there):
    """A ball grid from above, A1 at the top left; each ball as a square of half its diameter: the place is asked, the pad is smaller than the ball on purpose."""
    nx, ny = max(c for r in there.values() for c in r), len(rows)
    return [[r + str(c), (c - (nx + 1) / 2) * pitch, (i - (ny - 1) / 2) * pitch, dia / 2, dia / 2] for i, r in enumerate(rows) for c in there[r]]


def emmc153():
    """FORESEE FEMDRW128G-88A19: figure 2 (balls of 0.30 at 0.50, bottom view turned over) and figure 1, the ball array seen through the package from above."""
    full, hole = range(1, 15), [1, 2, 3, 5, 10, 12, 13, 14]
    ring = [1, 2, 3, 5, 6, 7, 8, 9, 10, 12, 13, 14]
    there = dict(A=full, B=full, C=full, D=[1, 2, 3, 4, 12, 13, 14], E=ring, F=hole, G=hole, H=hole, J=hole, K=ring, L=[1, 2, 3, 12, 13, 14], M=full, N=full, P=full)
    return balls("ABCDEFGHJKLMNP", 0.50, 0.30, there)


def cabga381():
    """Lattice FPGA-DS-02053-8.8, drawing 116 (balls of 0.40 at 0.80, 15.20 over all, bottom view turned over). The balls that exist: figure 116, the same 381 as in
    Lattice's pin table ECP5UM5G-45Pinout.csv (compared on 2026-12-26)."""
    full = range(1, 21)
    gone = dict(A=[1, 20], R=[6, 7, 8, 9, 10, 11, 12, 13, 14, 15], Y=[1, 4, 9, 10, 13, 18, 20])
    return balls("ABCDEFGHJKLMNPRTUVWY", 0.80, 0.40, {r: [c for c in full if c not in gone.get(r, ())] for r in "ABCDEFGHJKLMNPRTUVWY"})


def fuse1206():
    """Schurter UST 1206 (3413.0327.22), page 2: 3.2 x 1.6, 2.2 between the end contacts."""
    return [["1", -1.35, 0, 0.5, 1.6], ["2", 1.35, 0, 0.5, 1.6]]


def tc2030():
    """Tag-Connect TC2030-IDC-FP rev B, sheet 1: contacts of 0.787 at 1.27, alignment holes of 0.991; -NL has no holes for legs. Contacts as squares inside them."""
    t = [[str(1 + 2 * i + j), 1.27 * (i - 1), 0.635 * (1 - 2 * j), 0.55, 0.55] for i in range(3) for j in range(2)]
    return t + [["", x, y, 0.65, 0.65, "pin"] for x, y in ((-2.54, 0), (2.54, -1.016), (2.54, 1.016))]


def row(fn, **more):
    return dict(source=" ".join(fn.__doc__.split())[:90] + " ...", terminals=fn(), **more)


TABLE = {
    "pSemi_LGA-32_5x5mm_P0.5mm_EP3.08x3.08mm": row(pe42540),
    "MSOP-12_3x4.039mm_P0.65mm": row(ms12),
    "SOT-89-3": row(sot89, min=0.92, why="KiCad's pads 1 and 3 end 0.075 mm before the body; the leads' toes have 0.4 mm of pad beyond them"),
    "Samtec_QTH-020-01-F-D-DP-A": row(qth020),
    "Harwin_S0911-46R": row(clip),
    "Harwin_S03-15100300_Ring0.6mm": row(can),
    "LFBGA-153_11.5x13mm_Layout14x14_P0.5mm": row(emmc153),
    "Lattice_caBGA-381_17x17mm_Layout20x20_P0.8mm": row(cabga381),
    "Fuse_1206_3216Metric": row(fuse1206),
    "Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical": row(tc2030),
    "Stub_*": {"nothing_soldered": "an RF stub printed in copper"},
    "NetTie-*": {"nothing_soldered": "two nets joined in copper"},
    "TestPoint_Pad_*": {"nothing_soldered": "a bare pad for a probe"},
    "MountingHole_*": {"nothing_soldered": "a screw"},
}


def clips_on_walls(path):
    """[what is wrong] and a count: every clip stands on the middle of a can's wall and along it, on the can's side, six to a can."""
    text, at, cans, clips = open(path, encoding="utf-8").read(), 0, [], []
    for m in re.finditer(r'\(footprint "[^"]*(Harwin_S03-15100300|Harwin_S0911-46R)', text):
        fp, _ = CL.tree(text, m.start())
        x, y, a = (CL.nums(fp, "at", [0, 0]) + [0])[:3]
        ref = next(p[2] for p in CL.kids(fp, "property") if p[1] == "Reference")
        (cans if "S03" in m.group(1) else clips).append((ref, x, y, a, CL.kids(fp, "layer")[0][1]))
    bad, has = [], {c[0]: 0 for c in cans}
    for ref, x, y, a, side in clips:
        best = None
        for can_, cx, cy, ca, cside in cans:
            c, s = math.cos(math.radians(ca)), math.sin(math.radians(ca))
            dx, dy = x - cx, y - cy
            u, v = dx * c - dy * s, dx * s + dy * c
            for off, along, half, turn in ((abs(abs(v) - 5.0), abs(u), 7.5, 0), (abs(abs(u) - 7.5), abs(v), 5.0, 90)):
                if side == cside and along + 1.15 <= half and (best is None or off < best[0]):
                    best = (off, can_, (a - ca - turn) % 180)
        if best is None or best[0] > 0.05 or min(best[2], 180 - best[2]) > 0.5:
            bad.append("clip %s does not stand along a can's wall: %s" % (ref, "no can beside it" if best is None else "%.2f mm off the wall of %s, turned by %g" % best))
        else:
            has[best[1]] += 1
    bad += ["can %s has %d clips on its walls, not 6" % (c, n) for c, n in has.items() if n != 6]
    return bad, len(clips), len(cans)


def main(argv):
    if len(argv) < 2:
        raise SystemExit(__doc__)
    name = os.path.basename(ROOT)
    boards = [f for f in os.listdir(os.path.join(ROOT, "hardware")) if f.endswith(".kicad_pcb") and f.startswith("DroneChirp-")]
    board = argv[2] if len(argv) > 2 else os.path.join(ROOT, "hardware", boards[0]) if len(boards) == 1 else sys.exit("which board of %s? %s" % (name, boards))
    feet = CL.read(board)
    here = {k: v for k, v in TABLE.items() if any(CL.fnmatch.fnmatchcase(f[0], k) for f in feet)}
    bad, say, _ = CL.check(feet, here, CL.reports([argv[1]]))
    more, n, cans = clips_on_walls(board)
    print("\n".join(say + ["%d shield clips asked against the walls of %d cans" % (n, cans), "rows of parts not on this board: " + (", ".join(k for k in TABLE if k not in here) or "none")]))
    print("\n".join("FAIL  " + b for b in bad + more))
    print("lands_check: %s" % ("%d faults" % len(bad + more) if bad + more else "every footprint compared with its part; " + say[0]))
    return 1 if bad + more else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
