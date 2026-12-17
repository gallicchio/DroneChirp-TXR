"""t2fine.py (23f lanemix): T2 by the In2 bump length b (per leg, on TX0's In2 run), re-aimed by the F.Cu trombone (lane 0
outer coupled): half-spread, the trombone change, the absolute lane delays (data - clock, nominal)."""
import json, sys
sys.argv = [sys.argv[0], "pieces_n2s517_cats.json"]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()):
    import scan as S
import model as Mo
def lanes(L):
    return Mo.t(L["lane 0"], Mo.EO_NOM if hasattr(Mo, "EO_NOM") else 3.15, Mo.EI_NOM if hasattr(Mo, "EI_NOM") else 4.45)
print("as laid: half-spread %.2f ps (margin %.2f to 5.0 once re-aimed to the midpoint)" % (S.base[1], 5.0 - S.base[1]))
for b in (2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0):
    half, d, L = S.apply([("lane 0", "inn", b)], ("lane 0", "oc"))
    print("  In2 bumps %.1f mm per leg: half-spread %.2f ps (margin %.2f); trombone (lane 0 F.Cu coupled) %+.2f mm per leg" % (
        b, half, 5.0 - half, L["lane 0"]["oc"] - S.L0["lane 0"]["oc"]))
print("T: the same on Q2's In2 run (lane 1 clock), re-aimed on lane 0's trombone; and T3: Q2 In2 bumps re-aimed on TX1's F.Cu (lane 1 outer coupled):")
for b in (3.0, 6.0, 8.0, 10.0, 12.0):
    half, d, L = S.apply([("lane 1", "inn", -b)], ("lane 0", "oc"))
    h3, d3, L3 = S.apply([("lane 1", "inn", -b)], ("lane 1", "oc"))
    print("  Q2 bumps %.1f mm: T half-spread %.2f, trombone %+.2f mm (both lanes' data - clock move about %+.0f ps);  T3 half-spread %.2f, TX1 F.Cu %+.2f mm" % (
        b, half, L["lane 0"]["oc"] - S.L0["lane 0"]["oc"], (L["lane 0"]["oc"] - S.L0["lane 0"]["oc"]) * S.ps_mm("oc"), h3, L3["lane 1"]["oc"] - S.L0["lane 1"]["oc"]))
