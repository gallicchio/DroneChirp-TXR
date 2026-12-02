"""dropped.py SRC IMPORTED RIPPED [NET,NET..] (pod power helper, 2026-11-27; RC2's import gate): every track and via of
SRC missing from a rework's IMPORTED snapshot (runs/NAME/imported.kicad_pcb), the ripped nets' aside, each with the
new item (IMPORTED's copper SRC lacks, and new pads) that overlaps it, board mm (PCB - 25).  Run with KiCad's python.
Prints one line per (net, cause) and a last line "dropped nets: ..." (the gate: none outside the stage's own)."""
import pcbnew, sys, math
sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)), ".."))
import board_frame as BF        # tools/board_frame.py: BF.load opens a board in the design frame (board + 25), wherever it sits on its page
mm = pcbnew.ToMM


def items(b):
    out = []
    for t in b.GetTracks():
        net = t.GetNetname().split("/")[-1]
        if t.GetClass() == "PCB_VIA":
            p = t.GetPosition()
            q = (mm(p.x) - 25, mm(p.y) - 25)
            out.append((net, "via", q, q, mm(t.GetWidth(pcbnew.F_Cu))))
        else:
            a, c = t.GetStart(), t.GetEnd()
            out.append((net, t.GetLayerName(), (mm(a.x) - 25, mm(a.y) - 25), (mm(c.x) - 25, mm(c.y) - 25), mm(t.GetWidth())))
    return out


def key(i):
    return (i[0], i[1], tuple(round(v, 3) for v in i[2]), tuple(round(v, 3) for v in i[3]))


def segd(p1, p2, q1, q2):
    def pd(p, a, b):
        ax, ay = b[0] - a[0], b[1] - a[1]
        L = ax * ax + ay * ay
        t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * ax + (p[1] - a[1]) * ay) / L))
        return math.hypot(p[0] - a[0] - t * ax, p[1] - a[1] - t * ay)
    return min(pd(p1, q1, q2), pd(p2, q1, q2), pd(q1, p1, p2), pd(q2, p1, p2))


sb, ib = BF.load(sys.argv[1]), BF.load(sys.argv[2])
rip = set(x for x in sys.argv[3].split(",") if x)
src, imp = items(sb), items(ib)
ik, sk = set(map(key, imp)), set(map(key, src))
new = [i for i in imp if key(i) not in sk]
sp = {(fp.GetReference(), p.GetNumber()) for fp in sb.GetFootprints() for p in fp.Pads()}
for fp in ib.GetFootprints():
    for p in fp.Pads():
        if (fp.GetReference(), p.GetNumber()) not in sp:
            c, s = p.GetPosition(), p.GetSize()
            q = (mm(c.x) - 25, mm(c.y) - 25)
            new.append((p.GetNetname().split("/")[-1], "pad " + fp.GetReference() + "." + p.GetNumber(), q, q,
                        max(mm(s.x), mm(s.y)), "F.Cu" if fp.GetLayer() == pcbnew.F_Cu else "B.Cu"))
out = {}
for s in src:
    if key(s) in ik or s[0] in rip:
        continue
    best = None
    for n in new:
        if n[0] == s[0]:
            continue
        if n[1].startswith("pad"):
            if s[1] != "via" and s[1] != n[5]:
                continue
        elif not (s[1] == "via" or n[1] == "via" or s[1] == n[1]):
            continue
        d = segd(s[2], s[3], n[2], n[3]) - (s[4] + n[4]) / 2
        if best is None or d < best[0]:
            best = (d, n)
    cause = ("%s %s (%.1f, %.1f) gap %.2f" % (best[1][0], best[1][1], best[1][2][0], best[1][2][1], best[0])
             if best and best[0] < 0.3 else "?")
    out.setdefault((s[0], cause), []).append(s)
for (net, cause), ss in sorted(out.items()):
    print("%-22s %2d items, e.g. %s (%.1f, %.1f)  <- %s" % (net, len(ss), ss[0][1], ss[0][2][0], ss[0][2][1], cause))
print("dropped nets: %s" % " ".join(sorted({n for n, _ in out})))
