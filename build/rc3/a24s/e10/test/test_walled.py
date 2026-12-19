"""E10 synthetic test of gen/walled.py (the pod's walled-set stage, ported): two nets on one layer through a 0.9 mm
channel.  A runs along the channel's middle (its pads there) and B's pads sit beside it: routed in order, A takes the
middle and walls B in; negotiated, each takes a lane.  Also: soft=None leaves Grid.route's path unchanged, and an undone
negotiation puts the grid back exactly.  argv[1]: the tree's gen/."""
import sys, os
sys.path.insert(0, sys.argv[1])
import pcbnew
import router as RR
import routing as RT
import walled as WS

def make():
    b = pcbnew.BOARD()
    for nm in ("A", "B", "C"):
        ni = pcbnew.NETINFO_ITEM(b, nm)
        b.Add(ni)
    P = lambda x, y: pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
    B = lambda v: (pcbnew.ToMM(v.x), pcbnew.ToMM(v.y))
    R = RT.Router(b, P, B, 12.0, 12.0)
    # the channel: keep-outs above and below x 3..9, leaving y 5.55..6.45 (0.9 mm) on F
    R.keepout(3.0, 0.0, 9.0, 5.55, [0])
    R.keepout(3.0, 6.45, 9.0, 12.0, [0])
    R.track("C", 0, (3.0, 5.4), (9.0, 5.4), 0.3); R.track("C", 0, (3.0, 6.6), (9.0, 6.6), 0.3)   # copper walls: 5.55, 6.45
    # planned stubs: A at the channel's middle, B one lane above it
    R.track("A", 0, (1.0, 6.0), (1.4, 6.0), 0.15); R.track("A", 0, (10.6, 6.0), (11.0, 6.0), 0.15)
    R.track("B", 0, (1.0, 5.7), (1.4, 5.7), 0.15); R.track("B", 0, (10.6, 5.7), (11.0, 5.7), 0.15)
    R.freeze_vias()
    return R

route = lambda R: (lambda n: R.route_net(n, 0.15, layers=(0,), allow_via=False, max_pop=200000))
# 1. order A then B: B walled in
R = make()
route(R)("A"); route(R)("B")
print("in order: A %s, B %s" % ("whole" if not R.unrouted("A") else "IN PIECES", "whole" if not R.unrouted("B") else "IN PIECES"))
# 2. soft=None is the plain search
st = {(0, R.g.k(1.4, 6.0))}; gl = {(0, R.g.k(10.6, 6.0))}
p1 = R.g.route(st, gl, "fine", layers=(0,), allow_via=False)
p2 = R.g.route(st, gl, "fine", layers=(0,), allow_via=False, soft=None)
print("soft=None same path:", p1 == p2)
# 3. negotiated
grid0 = {k: bytes(v) for k, v in R.g.g.items()}
b0, a0 = WS.negotiate(R, ["A", "B"], route(R), log=lambda m, flush=True: print(m))
print("negotiated: %d -> %d in pieces; A %s, B %s" % (b0, a0, "whole" if not R.unrouted("A") else "IN PIECES",
      "whole" if not R.unrouted("B") else "IN PIECES"), "R.soft cleared:", getattr(R, "soft", None) is None)
# 4. an undone negotiation restores the grid exactly: A and B again in order, then negotiate with 0 rounds
R2 = make()
route(R2)("A"); route(R2)("B")
g0 = {k: bytes(v) for k, v in R2.g.g.items()}; nv0 = bytes(R2.g.novia)
cu0 = {n: sorted(R2.routed_copper(n)) for n in ("A", "B")}
WS.negotiate(R2, ["A", "B"], route(R2), rounds=0, log=lambda m, flush=True: print(m))
same = all(bytes(R2.g.g[k]) == g0[k] for k in g0) and bytes(R2.g.novia) == nv0
print("undone: grid and via bans as before:", same, "; copper as before:",
      all(sorted(R2.routed_copper(n)) == cu0[n] for n in ("A", "B")))
