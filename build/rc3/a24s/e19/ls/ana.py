"""ana.py TRIAL.log [OUT_DUMP.json] (E19 lane-server trials, agent 25; system python, reads only).
From a trial log (ls/srv/<name>.log): the lane lines and refusals; the REF_MON debug lines (its tries); REF_MON's and
DLY_OUT's copper from the "FAST ITEM" dump (every fast group's copper after the lane pass, planned + lanes), per leg
and layer, with a simple delay (length x sqrt(eps_eff) / c: outer 3.15, inner 4.40, sim/pair_skew's centre values; via
barrels and the outer coupled-mode term left out) against the same for e13i's REF_MON (flag off, out/pgdump_e13i.json);
and a pgdump-style dump of the FAST ITEMs (with e19/out/pgdump_on.json's pads, nets and courtyards) for pairgap."""
import json, math, re, sys, collections
E19 = __file__.rsplit("/ls/", 1)[0]
log = open(sys.argv[1], errors="replace").read().splitlines()
EPS = {"F.Cu": 3.15, "B.Cu": 3.15, "In2.Cu": 4.40, "In5.Cu": 4.40, "In4.Cu": 4.40}
C = 0.299792458                                           # mm/ps
print("== lanes")
for ln in log:
    if re.match(r"\s+lane \S+: coupled", ln) or "LANE REFUSED" in ln or "planned lanes laid" in ln:
        print("  " + ln.strip()[:420])
print("== REF_MON debug (coupled: lines)")
for ln in log:
    if "coupled:" in ln and "REF_MON" in ln:
        print("  " + ln.strip()[:900])
T, V = [], []
for ln in log:
    m = re.match(r"FAST ITEM (\S+) (\S+) \(([-\d.]+), ([-\d.]+)\)-\(([-\d.]+), ([-\d.]+)\) w ([\d.]+)", ln)
    if m:
        n, L, ax, ay, bx, by, w = m.groups()
        T.append((n, L, (float(ax), float(ay)), (float(bx), float(by)), float(w) / 2))
        continue
    m = re.match(r"FAST ITEM (\S+) via \(([-\d.]+), ([-\d.]+)\)", ln)
    if m:
        V.append((m.group(1), (float(m.group(2)), float(m.group(3))), 0.45))
print("== FAST ITEM dump: %d tracks, %d vias" % (len(T), len(V)))


def legs(tracks, vias, nets):
    out = {}
    for n in nets:
        by = collections.defaultdict(float)
        for t in tracks:
            if t[0] == n:
                by[t[1]] += math.hypot(t[3][0] - t[2][0], t[3][1] - t[2][1])
        nv = sum(1 for v in vias if v[0] == n)
        ps = sum(mm * math.sqrt(EPS.get(L, 4.40)) / C for L, mm in by.items())
        out[n] = (dict((k, round(v, 2)) for k, v in sorted(by.items())), nv, ps)
    return out


e13i = json.load(open(E19 + "/out/pgdump_e13i.json"))
for grp in (("REF_MON_P", "REF_MON_N"), ("DLY_OUT_P", "DLY_OUT_N")):
    on = legs(T, V, grp)
    off = legs([tuple(t) for t in e13i["tracks"]], [tuple(v) for v in e13i["vias"]], grp)
    print("== %s / %s (all its copper after the lane pass; e13i: the flag-off plan board's)" % grp)
    for tag, d in (("trial", on), ("e13i ", off)):
        print("  %s  " % tag + "   ".join("%s %s, %d vias, %.1f ps" % (n, d[n][0], d[n][1], d[n][2]) for n in grp) +
              "   skew %+.1f ps (P - N), total P %.1f mm N %.1f mm" % (
                  d[grp[0]][2] - d[grp[1]][2], sum(d[grp[0]][0].values()), sum(d[grp[1]][0].values())))
if len(sys.argv) > 2:
    on = json.load(open(E19 + "/out/pgdump_on.json"))
    json.dump(dict(tracks=T, vias=V, pads=on["pads"], courtyards=on["courtyards"], nets=on["nets"]), open(sys.argv[2], "w"))
    print("dump -> %s" % sys.argv[2])
