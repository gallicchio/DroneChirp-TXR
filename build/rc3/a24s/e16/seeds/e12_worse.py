"""worse.py PLAN_PIECES SEED_PIECES (E11, agent 23f): route_kicad_pieces' --base comparison from two --json files, and the
links split into signal nets and rail + GND nets (a rail: a name starting with '+', or GND)."""
import json, sys
b = json.load(open(sys.argv[1]))["links"]; j = json.load(open(sys.argv[2])); L = j["links"]
short = lambda n: n.split("/")[-1]
rail = lambda n: short(n).startswith("+") or short(n) == "GND"
sig = {n: k for n, k in L.items() if k and not rail(n)}; rl = {n: k for n, k in L.items() if k and rail(n)}
print("nets in pieces %d, links %d (ratsnest %d); signal %d nets / %d links; rail+GND %d nets / %d links" % (
    len([n for n in L if L[n]]), sum(L.values()), j.get("total", -1), len(sig), sum(sig.values()), len(rl), sum(rl.values())))
w = sorted((short(n), b.get(n, 0), k) for n, k in L.items() if k > b.get(n, 0))
print("against the plan (%d nets, %d links): %d nets worse" % (len([n for n in b if b[n]]), sum(b.values()), len(w)))
for n, x, y in w:
    print("  WORSE %-36s %3d -> %3d" % (n[:36], x, y))
print("rails in pieces:", ", ".join("%s %d" % (short(n), k) for n, k in sorted(rl.items())))
