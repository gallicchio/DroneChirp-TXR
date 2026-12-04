"""box_nets.py BOARD "x0,y0,x1,y1[;...]" [SLOW_JSON] -- (Pod layout agent 14, 2026-12-03) the nets a regional rip-up
(gen/rework.py, DRONECHIRP_REWORK_BOX) would take out of a routed RC3 board: every net with a track or via in the box
(board mm, the router's frame), split into the ones a box rip may take (signal nets, by name: not ground, not a rail,
not a fast or paired net, not a sense line, not a planned slow-row net of SLOW_JSON) and the ones it keeps.  The name
test is the sizing aid; the rework's own log lists what it ripped by the router's net kinds.  KiCad's Python
(~/.local/kicad10/AppDir/AppRun python3.11)."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "gen"))
import pcbnew                # noqa: E402
import board_info as BI      # noqa: E402

FAST = ("INJ", "LOOP", "REFCLK", "P2C_CLK", "TX0_", "TX1_", "RX0_", "RX1_", "CLK_Q", "U103-Q", "U201-CLK", "U301-CLK",
        "_MQ", "G0_Q", "G1_Q", "CLK_S", "FFQ", "G0_CK", "G1_CK", "C208-Pad2", "C210-Pad2", "C308-Pad2", "C310-Pad2",
        "T201-Secondary", "T301-Secondary", "U102-OSCin", "U102-RFout", "U103-CLK", "U104-IN", "U104-OUT", "U201-D",
        "U301-D", "REF_OUT", "SQ_")          # (gen/routes.FAST_NAMES)
SENSE = ("SNS_CML", "SNS_PLL")


def boxes_of(s):
    return [tuple(map(float, b.split(","))) for b in s.split(";") if b.strip()]


def seg_in(ax, ay, bx, by, bxs):
    n = max(1, int(max(abs(bx - ax), abs(by - ay)) / 0.05))
    for i in range(n + 1):
        x, y = ax + (bx - ax) * i / n, ay + (by - ay) * i / n
        if any(x0 <= x <= x1 and y0 <= y <= y1 for x0, y0, x1, y1 in bxs):
            return True
    return False


def main():
    b = pcbnew.LoadBoard(sys.argv[1])
    bxs = boxes_of(sys.argv[2])
    slow = set(json.load(open(sys.argv[3]))["nets"]) if len(sys.argv) > 3 else set()
    OX, OY = BI.ORIGIN
    mm = pcbnew.ToMM
    hit = {}
    for t in b.GetTracks():
        n = t.GetNetname()
        if t.GetClass() == "PCB_VIA":
            x, y = mm(t.GetPosition().x) - OX, mm(t.GetPosition().y) - OY
            inb = seg_in(x, y, x, y, bxs)
        else:
            a, e = t.GetStart(), t.GetEnd()
            inb = seg_in(mm(a.x) - OX, mm(a.y) - OY, mm(e.x) - OX, mm(e.y) - OY, bxs)
        if inb:
            hit[n] = hit.get(n, 0) + 1
    take, keep = [], []
    for n, k in sorted(hit.items(), key=lambda q: q[0].split("/")[-1]):
        s = n.split("/")[-1]
        why = ("ground" if s == "GND" else "rail" if s.startswith("+") or s.startswith("ISNS_") else
               "fast" if any(f in s for f in FAST) else "sense" if s in SENSE else "slow row" if s in slow else "")
        (keep if why else take).append((s, k, why))
    print("box %s: %d nets with copper in it; a box rip may take %d, keeps %d" % (sys.argv[2], len(hit), len(take), len(keep)))
    print("  take: " + " ".join("%s(%d)" % (s, k) for s, k, _ in take))
    print("  keep: " + " ".join("%s(%s)" % (s, w) for s, _, w in keep))


if __name__ == "__main__":
    main()
