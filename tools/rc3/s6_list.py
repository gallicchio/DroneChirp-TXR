#!/usr/bin/env python3
"""s6_list.py GATES_DIR [--moved MOVED.json[=LABEL][,...]] [--out OUT.txt] -- (Pod layout agent 21, 2026-12-10; DECISIONS.md RC3, "The
bar RC3's finish must reach" and its follow-ups) S6's list for a closed board: every failing gate item inside an
EM-verified box, by box, with the gate's own number, from tools/rc3/gates.sh's outputs in GATES_DIR (checks.json,
rv.txt, pp.json), so that each box's EM re-run on the closed copper knows what it must clear.

Boxes: tools/rc3/plan_in.py BOXES (the kept regions) and the four launches (J201, J301 the outputs, J701, J801 the GNSS
inputs, 4 mm round each jack's anchor: the coordinator's 12-09 ruling put J701/J801's edge vias on S6).  Items: checks.py
fast_return, power_vias, gnd_pad_via (over 3.0 mm), shunt_gnd, ep_vias (gated, short), fence_density (its own box
field, else the run's position), uncoupled (gated fails), launch_check --return-vias and pair_planes --gate stretches.
An item outside every box is counted under "outside" (those come to the coordinator one at a time, not to S6).
--moved: tools/rc3/moved_rows.py's JSON (planned rows moved in each box against g8b, the ruling's item (c)) added per box.
Fixed S6 entries (named by the rulings whatever the board shows): LOOP0's leg-tie escape (P28), the uncoupled
stretches' model (sim/serdes_eye.py, sim/clock_paths.py at each stretch's measured gap and layer: the TX eye at least
RC2.1's 63 ps window, each 3.75 GHz clock's swing within 0.5 dB of the designed-gap path), J701/J801's edge vias, and
the three runs of g9's new plan nets the coordinator accepted (02:55)."""
import collections, json, os, re, sys

BOXES = {"bankA": (0.5, 68.0, 33.0, 109.5), "bankB": (47.0, 68.0, 79.5, 109.5), "lineA": (9.0, 109.5, 19.0, 155.5),
         "lineB": (61.0, 109.5, 71.0, 155.5), "legs0": (5.0, 50.0, 26.0, 68.0), "legs1": (54.0, 50.0, 75.0, 68.0),
         "lane0": (18.0, 26.0, 38.0, 60.0), "lane1": (42.0, 26.0, 62.0, 60.0)}     # (= plan_in.py's)
LAUNCH = {"J201": (14.0, 154.5), "J301": (66.0, 154.5), "J701": (5.4, 37.1), "J801": (74.6, 37.1)}
LR = 4.0
FIXED = [
    ("legs0", "LOOP0's leg-tie escape (P28's EM-verified escape at U712): its uncoupled stretch, as measured"),
    ("lane0/lane1/legs0/legs1", "the uncoupled stretches' model: sim/serdes_eye.py and sim/clock_paths.py on the closed "
     "copper at each stretch's measured gap and layer (TX eye >= RC2.1's 63 ps window on both lanes; each 3.75 GHz "
     "clock's swing at the flip-flop clock inputs within 0.5 dB of the designed-gap path)"),
    ("J701/J801", "the ruled ground vias at (5.4, 33.8) and (74.6, 33.8) inside the GNSS launches"),
    ("bankB", "g9's new plan net PLL_SYSREFREQ beside REFCLK2_P 2.40 mm at 0.33 mm (In3), and across U104-OUT1_P "
     "(0.21 mm of row at 0.36 mm)"),
    ("legs1/bankB", "g9's new plan net HEAT1_I beside P2C_CLK_P 7.08 mm at 0.29 mm (In3; a slow net clk_clear lists)"),
    # (Pod layout agent 22, 2026-12-10; the coordinator's 06:42 ruling) plan g9.2's same-net joins inside EM boxes
    ("lane1", "g9.2: a same-net join of an end to its own pad centre: +2V8_GNSS F.Cu 0.30 mm, (42.9, 47.6) to R901.1, "
     "length 0.725 mm (0.0001 mm2 of new copper)"),
    ("legs0", "g9.2: same-net joins of ends to their own via centres: GND B.Cu 0.25 mm (11.9, 58.0) to (12.17, 58.257), "
     "length 0.373 mm; Net-(L289-Pad1) F.Cu and B.Cu 0.30 mm (8.6, 66.5) to (8.4, 66.7), length 0.283 mm each"),
]


def where(x, y):
    out = [n for n, (x0, y0, x1, y1) in BOXES.items() if x0 <= x <= x1 and y0 <= y <= y1]
    out += [n for n, (cx, cy) in LAUNCH.items() if abs(x - cx) <= LR and abs(y - cy) <= LR]
    return out or ["outside"]


def main(a):
    opt = {}
    for k in ("--moved", "--out"):
        if k in a:
            i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
    G = a[0]
    rows = collections.defaultdict(list)          # box -> [(gate, text)]
    ch = json.load(open(os.path.join(G, "checks.json")))
    R = {r["name"]: r for r in ch["rules"]}

    def add(gate, x, y, text):
        for b in where(x, y):
            rows[b].append((gate, text))
    for it in R.get("fast_return", {}).get("items", []):
        add("fast_return", it["at"][0], it["at"][1], "%s via at (%.2f, %.2f): %.2f mm to a ground via" % (it["net"], it["at"][0], it["at"][1], it["d"]))
    for it in R.get("power_vias", {}).get("items", []):
        add("power_vias", it["at"][0], it["at"][1], "%s %s at (%.2f, %.2f): %s" % (it["net"], it["size"], it["at"][0], it["at"][1], "; ".join(it["why"])))
    for it in R.get("gnd_pad_via", {}).get("items", []):
        if it["d"] >= 3.0:
            add("gnd_pad_via", it["at"][0], it["at"][1], "%s (%s) %.2f mm" % (it["pad"], it["part"], it["d"]))
    for it in R.get("shunt_gnd", {}).get("items", []):
        add("shunt_gnd", it["at"][0], it["at"][1], "%s (%s) %s %.2f mm" % (it["ref"], it["part"], it["net"], it["d"]))
    for it in R.get("ep_vias", {}).get("items", []):
        if it.get("gated") and it.get("vias", 0) < it.get("need", 0) and not it.get("pour_ok"):
            add("ep_vias", it["at"][0], it["at"][1], "%s %s %s of %s" % (it["ref"], it["part"], it["vias"], it["need"]))
    for it in R.get("fence_density", {}).get("items", []):
        if it.get("fail"):
            bx = it.get("box")
            text = "%s %.1f mm outer, %.2f vias/mm" % (it["net"], it["run_mm"], it["per_mm"])
            if bx:
                for b in (bx if isinstance(bx, list) else [bx]):
                    rows[b].append(("fence_density", text))
            else:
                rows["outside"].append(("fence_density", text))
    for it in R.get("uncoupled", {}).get("items", []):
        if it.get("fail") and it.get("gated"):
            at = it.get("at") or [0, 0]
            add("uncoupled", at[0], at[1], "%s leg %s %.2f mm at (%.1f, %.1f) %s" % (it["pair"], it.get("leg"), it.get("worst") or 0,
                                                                                    at[0], at[1], it.get("layers")))
    rv = os.path.join(G, "rv.txt")
    if os.path.exists(rv):
        for ln in open(rv):
            m = re.match(r"\s+- (\S+) via at \(([-\d.]+), ([-\d.]+)\): nearest ground via ([\d.]+) mm", ln)
            if m:
                add("return_vias", float(m.group(2)), float(m.group(3)), "%s at (%s, %s): %s mm" % m.groups())
    pp = os.path.join(G, "pp.json")
    if os.path.exists(pp):
        for s in json.load(open(pp)).get("stretches", []):
            if not isinstance(s, dict):
                continue
            a_ = s.get("from") or s.get("a")
            if a_ and s.get("state") == "none" and (s.get("mm") or s.get("len") or 0) >= 1.0:   # (pair_planes --gate's fail)
                add("pair_planes", a_[0], a_[1], "%s %s %s %.1f mm" % (s.get("pair"), s.get("leg"), s.get("layer"), s.get("mm") or s.get("len")))
    if "--moved" in opt:                          # (agent 22) several: FILE[=LABEL],FILE[=LABEL]
        for spec in opt["--moved"].split(","):
            f, _, lab = spec.partition("=")
            mv = json.load(open(f))
            for b, nets in mv.get("boxes", {}).items():
                for n, (rm, ad) in nets.items():
                    rows[b].append(("moved rows (%s)" % (lab or "g9"), "%s: %d removed, %d added" % (n, rm, ad)))
    out = []
    for b in list(BOXES) + list(LAUNCH) + ["outside"]:
        if b not in rows:
            continue
        c = collections.Counter(g for g, _ in rows[b])
        out.append("== %s: %s" % (b, ", ".join("%s %d" % kv for kv in sorted(c.items()))))
        for g, t in sorted(rows[b]):
            out.append("   %-16s %s" % (g, t))
    out.append("== named by the rulings")
    for b, t in FIXED:
        out.append("   %-24s %s" % (b, t))
    txt = "\n".join(out)
    print(txt)
    if "--out" in opt:
        open(opt["--out"], "w").write(txt + "\n")


if __name__ == "__main__":
    main(sys.argv[1:])
