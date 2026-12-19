"""pairgap.py DUMP.json [DUMP.json ...] [--gap 0.5] [--min 1.0] [--esc 2.0] [--worst 12] [--extended] [--json OUT]
(E17, agent 23f; system python with numpy; reads only).  DUMP.json comes from pgdump.py (KiCad python), one per board.

The coordinator's fast-pair spacing rule (DECISIONS 2026-12-19 ~15:3x): fast pairs and lines on the same layer keep at least
GAP (0.5 mm) edge to edge from any other net's fast pair.  The rule exempts copper within ESC (2 mm) of the net's own pins
(the escapes) and deliberate crossings on other layers.  This lists every same-layer run where two different fast groups
come closer than GAP for more than MIN (1 mm) of length, outside the exemptions.

How:
- Every fast track is sampled every 0.05 mm along its centreline.
- A sample is close to group B when, on the same layer, its edge-to-edge gap to some B track is < GAP:
  centreline distance minus both half-widths.
- The sample is exempt when it lies within ESC of a pad of its own net, or the nearest B point lies within ESC of a pad
  of that B net.
- Close samples of one net against one other group on one layer are chained into runs. Samples within 0.12 mm of
  each other are the same run.
- A run's length is its sample count times the step. A run counts when its length exceeds MIN.
- A pair of groups is measured along both of its sides. Its total is the larger side's sum of counted runs, and the
  worst runs are listed from that side.

Groups: a group is one signal, both sides of its DC blocks included.  P and N of one group are never checked against each
other.  --extended adds the other 5 GHz pairs of sim/pair_skew.py's ECP5 list.  Those are not in the coordinator's list:
CLK_S0/S1, CLK_FO2, RFoutA (U103 CLK), FFQ_A/B, sampler Q/D/CK pairs, G0/G1 mux outputs and LOOPx_T.
"""
import sys, json, math, collections
import numpy as np

STEP = 0.05
G = {  # group: nets (the coordinator's fast list, 2026-12-19 ~15:3x)
    "Q0": ["Net-(U103-Q0)", "Net-(U103-Q0_N)", "Net-(U201-CLK)", "Net-(U201-CLK_N)"],
    "Q2": ["Net-(U103-Q2)", "Net-(U103-Q2_N)", "Net-(U301-CLK)", "Net-(U301-CLK_N)"],
    "CLK_SM": ["CLK_SM_P", "CLK_SM_N", "SM_CK", "SM_CKB"],
    "DCLK": ["DCLK_AC", "DCLK_CRMS", "DCLK_DECL", "DCLK_DECLR", "DCLK_IN", "DCLK_T", "DCLK_VINM"],
    "REF_MON": ["REF_MON_P", "REF_MON_N", "SQ2_P", "SQ2_N"],
    "DLY_OUT": ["DLY_OUT_P", "DLY_OUT_N"],
    "OUT0/REFCLK": ["Net-(U104-OUT0_P)", "Net-(U104-OUT0_N)", "REFCLK_P", "REFCLK_N"],
    "OUT1/P2C_CLK": ["Net-(U104-OUT1_P)", "Net-(U104-OUT1_N)", "P2C_CLK_P", "P2C_CLK_N"],
    "OUT2": ["REFBUF_OUT2_P", "Net-(U104-OUT2_N)"],
    "OUT3/REFCLK1": ["Net-(U104-OUT3_P)", "Net-(U104-OUT3_N)", "REFCLK1_P", "REFCLK1_N"],
    "TX0": ["TX0_P", "TX0_N"], "TX1": ["TX1_P", "TX1_N"], "TX2": ["TX2_P", "TX2_N", "TX2_MMCX_P", "TX2_MMCX_N"],
    "RX0": ["G0_MUX_P", "G0_MUX_N", "RX0_P", "RX0_N"], "RX1": ["G1_MUX_P", "G1_MUX_N", "RX1_P", "RX1_N"],
    "RX2": ["SM_Q", "SM_QB", "RX2_P", "RX2_N"],
    "LOOP0": ["LOOP0_P", "LOOP0_N"], "LOOP1": ["LOOP1_P", "LOOP1_N"],
    "INJ0": ["INJ0_P", "INJ0_N", "G0_INJP", "G0_INJN"], "INJ1": ["INJ1_P", "INJ1_N", "G1_INJP", "G1_INJN"],
    "SQ": ["SQ_P", "SQ_N"],
}
GX = {  # --extended
    "CLK_S0": ["CLK_S0_P", "CLK_S0_N", "G0_CK", "G0_CKB"], "CLK_S1": ["CLK_S1_P", "CLK_S1_N", "G1_CK", "G1_CKB"],
    "CLK_FO2": ["CLK_FO2_P", "CLK_FO2_N"], "RFoutA": ["Net-(U103-CLK)", "Net-(U103-CLK_N)"],
    "FFQ_A": ["FFQ_A", "FFQB_A"], "FFQ_B": ["FFQ_B", "FFQB_B"],
    "G0_Q": ["G0_Q", "G0_QB", "G0_MQ", "G0_MQB"], "G1_Q": ["G1_Q", "G1_QB", "G1_MQ", "G1_MQB"],
    "G0_D": ["G0_D", "G0_DB"], "G1_D": ["G1_D", "G1_DB"], "SM_D": ["SM_D", "SM_DB"],
    "LOOP0_T": ["LOOP0_T_P", "LOOP0_T_N"], "LOOP1_T": ["LOOP1_T_P", "LOOP1_T_N"],
}


def segdist(px, py, ax, ay, bx, by):
    """Distances (P x S) from points to segments, and the nearest points on the segments."""
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = ((px[:, None] - ax[None]) * dx[None] + (py[:, None] - ay[None]) * dy[None]) / np.where(L > 0, L, 1)[None]
    t = np.clip(np.where(L[None] > 0, t, 0), 0, 1)
    qx, qy = ax[None] + t * dx[None], ay[None] + t * dy[None]
    return np.hypot(px[:, None] - qx, py[:, None] - qy), qx, qy


def runs_of(pts, link=0.12):
    """Chain close sample points (indices into pts) into runs; returns lists of indices."""
    n = len(pts)
    par = list(range(n))
    def f(i):
        while par[i] != i:
            par[i] = par[par[i]]; i = par[i]
        return i
    a = np.array(pts)
    order = np.argsort(a[:, 0])
    for ii, i in enumerate(order):
        for j in order[ii + 1:]:
            if a[j, 0] - a[i, 0] > link: break
            if abs(a[j, 1] - a[i, 1]) <= link and math.hypot(*(a[j] - a[i])) <= link:
                par[f(i)] = f(j)
    out = collections.defaultdict(list)
    for i in range(n): out[f(i)].append(i)
    return list(out.values())


def board(path, gap, minlen, esc, groups):
    d = json.load(open(path))
    n2g = {n: g for g, ns in groups.items() for n in ns}
    have = set(d["nets"])
    missing = sorted(n for n in n2g if n not in have)
    pads = collections.defaultdict(list)
    for n, ref, (x, y) in d["pads"]:
        if n in n2g: pads[n].append((x, y))
    padarr = {n: np.array(v) for n, v in pads.items()}
    segs = [(n, l, a, b, hw) for n, l, a, b, hw in d["tracks"] if n in n2g]
    bylayer = collections.defaultdict(list)
    for s in segs: bylayer[s[1]].append(s)
    hits = collections.defaultdict(list)   # (netA, groupB, layer) -> [(x, y, gap, netB)]
    for L, ss in bylayer.items():
        ax = np.array([s[2][0] for s in ss]); ay = np.array([s[2][1] for s in ss])
        bx = np.array([s[3][0] for s in ss]); by = np.array([s[3][1] for s in ss])
        hw = np.array([s[4] for s in ss]); sg = np.array([n2g[s[0]] for s in ss]); sn = [s[0] for s in ss]
        for i, (n, _, a, b, w) in enumerate(ss):
            ln = math.hypot(b[0] - a[0], b[1] - a[1])
            k = max(1, int(round(ln / STEP)))
            t = (np.arange(k) + 0.5) / k
            px = a[0] + t * (b[0] - a[0]); py = a[1] + t * (b[1] - a[1])
            # own-pad exemption for side A
            if n in padarr:
                pa = padarr[n]
                ok = np.min(np.hypot(px[:, None] - pa[None, :, 0], py[:, None] - pa[None, :, 1]), axis=1) > esc
                px, py = px[ok], py[ok]
            if len(px) == 0: continue
            other = np.nonzero(sg != n2g[n])[0]
            if len(other) == 0: continue
            # coarse box cull
            m = gap + w + hw[other] + 0.05
            sel = other[(np.minimum(ax[other], bx[other]) - m <= px.max()) & (np.maximum(ax[other], bx[other]) + m >= px.min()) &
                        (np.minimum(ay[other], by[other]) - m <= py.max()) & (np.maximum(ay[other], by[other]) + m >= py.min())]
            if len(sel) == 0: continue
            D, qx, qy = segdist(px, py, ax[sel], ay[sel], bx[sel], by[sel])
            E = D - w - hw[sel][None]
            for gB in set(sg[sel]):
                cols = np.nonzero(sg[sel] == gB)[0]
                Eg = E[:, cols]
                j = np.argmin(Eg, axis=1)
                e = Eg[np.arange(len(px)), j]
                for r in np.nonzero(e < gap)[0]:
                    c = sel[cols[j[r]]]
                    nb = sn[c]
                    if nb in padarr:
                        q = (qx[r, cols[j[r]]], qy[r, cols[j[r]]])
                        if np.min(np.hypot(padarr[nb][:, 0] - q[0], padarr[nb][:, 1] - q[1])) <= esc: continue
                    hits[(n, gB, L)].append((float(px[r]), float(py[r]), float(e[r]), nb))
    runs = []   # (gA, gB, layer, netA, netB-set, length, mingap, bbox)
    for (n, gB, L), hs in hits.items():
        for idx in runs_of([(h[0], h[1]) for h in hs]):
            length = len(idx) * STEP
            if length <= minlen: continue
            xs = [hs[i][0] for i in idx]; ys = [hs[i][1] for i in idx]
            runs.append(dict(gA=n2g[n], gB=gB, layer=L, netA=n, netB=sorted(set(hs[i][3] for i in idx)), length=round(length, 2),
                             gap=round(min(hs[i][2] for i in idx), 3), box=[round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)]))
    # per unordered group pair: the side with the larger total
    side = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in runs: side[tuple(sorted((r["gA"], r["gB"])))][r["gA"]].append(r)
    pairs = []
    for k, sd in side.items():
        best = max(sd.values(), key=lambda rs: sum(r["length"] for r in rs))
        pairs.append(dict(pair=k, total=round(sum(r["length"] for r in best), 2), runs=len(best), gap=min(r["gap"] for r in best),
                          layers=sorted(set(r["layer"] for r in best)), worst=sorted(best, key=lambda r: -r["length"])))
    pairs.sort(key=lambda p: -p["total"])
    return dict(board=path, missing=missing, pairs=pairs)


def main(argv):
    opt = dict(gap=0.5, min=1.0, esc=2.0, worst=12, json=None)
    files, ext, i = [], False, 0
    while i < len(argv):
        a = argv[i]
        if a == "--extended": ext = True
        elif a.startswith("--"): opt[a[2:]] = argv[i + 1] if a == "--json" else float(argv[i + 1]); i += 1
        else: files.append(a)
        i += 1
    groups = dict(G, **GX) if ext else G
    out = []
    for f in files:
        r = board(f, opt["gap"], opt["min"], opt["esc"], groups)
        out.append(r)
        tot = sum(p["total"] for p in r["pairs"])
        print("== %s: %d group pairs, %.1f mm of runs < %.2f mm gap (>%.1f mm long, outside %.1f mm of own pins)%s" % (
            f, len(r["pairs"]), tot, opt["gap"], opt["min"], opt["esc"], ("; nets not on the board: " + " ".join(r["missing"])) if r["missing"] else ""))
        for p in r["pairs"]:
            print("  %-26s %7.2f mm  %2d runs  min gap %.3f  %s" % (" / ".join(p["pair"]), p["total"], p["runs"], p["gap"], ",".join(p["layers"])))
        allr = sorted((w for p in r["pairs"] for w in p["worst"]), key=lambda w: -w["length"])[:int(opt["worst"])]
        print("  worst runs:")
        for w in allr:
            print("    %-7s %-18s vs %-30s %6.2f mm  gap %.3f  box (%.2f,%.2f)-(%.2f,%.2f)" % (
                w["layer"], w["netA"], ",".join(w["netB"]), w["length"], w["gap"], *w["box"]))
    if opt["json"]: json.dump(out, open(opt["json"], "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
