"""boardfields.py A.kicad_pcb B.kicad_pcb (S1; KiCad python): every footprint's reference, value, library id, side,
position, angle and fields in two boards; prints each difference (LCSC/MPN listed apart)."""
import sys, pcbnew
def read(p):
    b = pcbnew.LoadBoard(p); out = {}
    for fp in b.GetFootprints():
        d = dict(value=fp.GetValue(), fpid=str(fp.GetFPID().GetLibItemName()), side=fp.GetLayer(),
                 pos=(fp.GetPosition().x, fp.GetPosition().y), ang=fp.GetOrientationDegrees(),
                 attrs=fp.GetAttributes())
        for f in fp.GetFields():
            d["F:" + f.GetName()] = f.GetText()
        out[fp.GetReference()] = d
    return out
a, b = read(sys.argv[1]), read(sys.argv[2])
code, other = [], []
for r in sorted(set(a) | set(b)):
    x, y = a.get(r), b.get(r)
    if x is None or y is None:
        other.append("%s only in one" % r); continue
    for k in sorted(set(x) | set(y)):
        if x.get(k) != y.get(k):
            (code if k in ("F:LCSC", "F:MPN") else other).append("%s %s: %r -> %r" % (r, k, x.get(k), y.get(k)))
print("boardfields: %d footprints A, %d B; LCSC/MPN changes %d; other differences %d" % (len(a), len(b), len(code), len(other)))
for l in code + other:
    print("  " + l)
sys.exit(1 if other else 0)
