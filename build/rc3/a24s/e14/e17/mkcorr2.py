"""mkcorr2.py IN.json SQPATH.json DUMP.json OUT.json (E17 draft v2, agent 23f; system python, reads only).  The coordinator's
ruling (DECISIONS 2026-12-19 ~15:0x): SQ_N's corridor must fit REF_MON's lane where it lies (e13p, e14e), not E11's path;
Q2's box grows over HEAT3_S4's run.  From mkcorr.py's table (IN): SQ_N's corridor replaced by sqpath.py's SQ_N path (the
group's other nets' E11 lines dropped: they block nothing), its anchors the path's end pads and C106.1 as DUMP has them,
its box the path's bounds + 1.5 mm; no corridor is held for the lanes stage (no lane is re-laid: REF_MON for SQ_N, RX2
for Q2 on site D); Q2's box (45.2, 89.4)-(51.2, 102.3).  Each corridor's via spots (the E11 path's vias inside its clip box,
out/corridors_e11s4.json; the SQ_N path's) added as zero-length lines on every router layer, half width the via's radius,
so a held stage's In4 / In5 copper cannot take the spot the timing net changes layer at."""
import sys, json
tab = json.load(open(sys.argv[1])); sq = json.load(open(sys.argv[2])); dump = json.load(open(sys.argv[3]))
pads = {it["ref"]: it["box"] for it in dump if it["k"] == "pad"}
ctr = lambda r: [round((pads[r][0] + pads[r][2]) / 2, 3), round((pads[r][1] + pads[r][3]) / 2, 3)]
for c in tab["corridors"]:
    c["passes"] = ["power", "plan"]
    if c["name"] == "Q2 lane 1":
        c["box"] = [45.2, 89.4, 51.2, 102.3]
        c["why"] += "; box grown over HEAT3_S4's run (50.50, 89.40)-(47.50, 102.30)"
    if c["name"] == "SQ_N":
        L = sq["path"]
        xs = [p for l in L for p in (l["a"][0], l["b"][0])]; ys = [p for l in L for p in (l["a"][1], l["b"][1])]
        c["for"] = ["SQ_N"]
        c["lines"] = L
        c["box"] = [round(min(xs) - 1.5, 2), round(min(ys) - 1.5, 2), round(max(xs) + 1.5, 2), round(max(ys) + 1.5, 2)]
        c["anchors"] = [[r.split(".")[0], r.split(".")[1]] + ctr(r) for r in ("U101.10", "R181.2", "C106.1")]
        c["why"] = ("SQ_N's way from U101.10 to R181.2 (the bypass link, fitted) that clears REF_MON's lane where e13p and e14e "
                    "lay it and every other plan item of both as laid but +3V3_RF's hop step (the In4-B-In4 jog at y 88.4, "
                    "power stage): sqpath.py, %.2f mm, %d via at %s; not E11's path, whose F leg ran through REF_MON_P's "
                    "lane via (44.90, 85.80)" % (sq["length"], len(sq["vias"]), sq["vias"]))
tab["note"] = tab["note"].replace("while routes.py's three plan stages run (planned_lanes; power_stages; the fan-outs ",
                                  "while routes.py's power and plan stages run (power_stages; the fan-outs ")
E11V = json.load(open(sys.argv[1].replace("timing_corridors_v1.json", "corridors_e11s4.json")))
KEY = {"Q2 lane 1": "Q2", "LOOP1": "LOOP1", "CLK_SM": "CLK_SM"}
ROUTER = ["F.Cu", "In2.Cu", "B.Cu", "In5.Cu", "In4.Cu"]
for c in tab["corridors"]:
    vs = [(v[1], v[2], v[3] / 2, v[0]) for v in E11V[KEY[c["name"]]]["vias"]] if c["name"] in KEY else \
         [(x, y, 0.225, "SQ_N") for x, y in sq["vias"]]
    for x, y, r, n in vs:
        for L in ROUTER:
            c["lines"].append({"net": n, "layer": L, "a": [x, y], "b": [x, y], "hw": round(r, 3), "via": True})
json.dump(tab, open(sys.argv[4], "w"), indent=1)
for c in tab["corridors"]:
    print("%-9s %2d lines (%s), box %s, anchors %s, held for %s" % (c["name"], len(c["lines"]), ",".join(sorted({l["layer"] for l in c["lines"]})),
          c["box"], " ".join("%s.%s" % (a[0], a[1]) for a in c["anchors"]), " ".join(c["passes"])))
