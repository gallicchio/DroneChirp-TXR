"""pairgap.py DUMP.json [DUMP.json ...] [--plan] [--gap 0.5] [--min 1.0] [--esc 2.0] [--worst 12] [--extended] [--json OUT]
             [--fb-gap 1.0] [--fb-max 3.0] [--xt DIR] [--exempt JSON|none] [--court-from DUMP.json]
(E19 copy, ECP5 layout agent 25, 2026-12-19, of E17's e14/e17/pairgap.py 116e98a3; the E19 additions are listed at the
end of this note.  E17, agent 23f; system python with numpy; reads only).  DUMP.json comes from pgdump.py (KiCad python), one per board,
kept under e17/out (out/pgdump_<board>.json) so a report can be re-made from its own inputs.

Base and exit code (the coordinator, ~16:xx: a check that measured nothing must not pass):
- Each board prints its base first: per layer, the fast groups found there, the mm of fast copper sampled and the
  number of samples (and how many of those the 2 mm escape exemption took out); then each named fast group with its mm.
- A named group with no copper at all on a board is a failure, and the script exits 2.
- --plan marks plan-stage boards (e12/runs/e13p, e14/runs/e14e). There, the groups the router lays after the plan
  (PLAN_ABSENT_OK: Q0, Q2, LOOP0/1, SQ, CLK_SM, INJ0/1, DCLK) may be absent; they are listed as "not in the plan".
- Exit 0 when every named group has copper (or is allowed absent); 2 otherwise.  The spacing runs themselves are
  reported, not gated.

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

E19 additions (the coordinator, DECISIONS 2026-12-19 15:24, rule v2; the base lines and the exit codes are E17's):
- Each run gets an estimated coupling in dB: the worst of differential NEXT and FEXT at 5 GHz from the coordinator's
  2-D solve (e19/xtalk, xtalk.py f63ca02e): in2.json (26f97372; an In2 0.12/0.15 pair onto a 0.17/0.23 pair) for
  In2/In5 (In5 is In2's mirror; In4 is read from it too, marked), f.json (b6ade31e; F 0.20/0.15 pairs, masked) for F/B.
  Bilinear in the gap (mm) and the log of the coupled length (the run's length), at the run's smallest gap.  A run
  outside the tables (gap under 0.15 mm, length over 22 mm) is read at the table's edge and marked: the true coupling
  is then worse ('>') for a smaller gap, and for a longer F/B run (FEXT grows with length).
- The F/B length rule: on F/B, 0.5 mm holds only for parallel runs up to FB_MAX (3 mm); longer runs need FB_GAP
  (1.0 mm).  A second pass at FB_GAP on F/B lists every run longer than FB_MAX closer than FB_GAP ("F/B LENGTH RULE").
- Totals per board: runs, mm, the worst estimate, and how many runs estimate over -40 and over -30 dB.

E19 v2, exempt fields (the coordinator, DECISIONS 2026-12-19 ~17:xx: the SerDes ball field): --exempt JSON (default
fastgap_exempt.json beside this script, a copy of the patch's gen/fastgap_exempt.json; its md5 is printed; "none" for
no fields).  Each field is a region computed from the board (the named footprint's courtyard in the dump, as
gen/routing.Router._fg_courtyard reads it, grown by the margin with round corners), the groups it covers, a floor in dB
and the reason.  A close sample of a listed group against another listed group whose own position (side A) lies in the
region is a field sample.  Runs chain as before, over field and other samples alike, and a run counts by its whole
length (MIN, and FB_MAX in the F/B pass: a run is not shortened at the field's edge).  The field samples of a counted
run, with their own length and smallest gap, are listed as "EXEMPT (<field>)" with their estimate when it is at or
below the floor (and not read at a table edge, '>'), and are not counted; the rest of the run is counted, however
short, marked "the rest of a <L> mm run".  A field part over the floor makes the whole run count (marked "over its
floor").  Exempt parts are listed per pair of groups from the side with the larger total, as the counted runs are.  The F/B length
rule's pass gets the same treatment.  A dump without courtyards (E17's pgdump) takes the courtyard from --court-from
DUMP.json, but only if the footprint's pads sit at the same places on both boards (said so); else the field is not
applied (said so).  e19/pgdump.py writes the courtyards.

Groups: a group is one signal, both sides of its DC blocks included.  P and N of one group are never checked against each
other.  --extended adds the other 5 GHz pairs of sim/pair_skew.py's ECP5 list.  Those are not in the coordinator's list:
CLK_S0/S1, CLK_FO2, RFoutA (U103 CLK), FFQ_A/B, sampler Q/D/CK pairs, G0/G1 mux outputs and LOOPx_T.
"""
import sys, os, json, math, collections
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
PLAN_ABSENT_OK = {"Q0", "Q2", "LOOP0", "LOOP1", "SQ", "CLK_SM", "INJ0", "INJ1", "DCLK"}   # routed after the plan
GX = {  # --extended
    "CLK_S0": ["CLK_S0_P", "CLK_S0_N", "G0_CK", "G0_CKB"], "CLK_S1": ["CLK_S1_P", "CLK_S1_N", "G1_CK", "G1_CKB"],
    "CLK_FO2": ["CLK_FO2_P", "CLK_FO2_N"], "RFoutA": ["Net-(U103-CLK)", "Net-(U103-CLK_N)"],
    "FFQ_A": ["FFQ_A", "FFQB_A"], "FFQ_B": ["FFQ_B", "FFQB_B"],
    "G0_Q": ["G0_Q", "G0_QB", "G0_MQ", "G0_MQB"], "G1_Q": ["G1_Q", "G1_QB", "G1_MQ", "G1_MQB"],
    "G0_D": ["G0_D", "G0_DB"], "G1_D": ["G1_D", "G1_DB"], "SM_D": ["SM_D", "SM_DB"],
    "LOOP0_T": ["LOOP0_T_P", "LOOP0_T_N"], "LOOP1_T": ["LOOP1_T_P", "LOOP1_T_N"],
}


FB_LAYERS = ("F.Cu", "B.Cu")
XT_OF = {"In2.Cu": "in2", "In5.Cu": "in2", "In4.Cu": "in2", "F.Cu": "f", "B.Cu": "f"}
XT_NOTE = {"In4.Cu": "In4 read as In2"}


def load_xt(path, f0=5e9):
    """One xtalk.py table at f0: {gaps, lens, tab[(gap, len)] = worst of the differential NEXT and FEXT in dB}."""
    d = json.load(open(path))
    rows = [r for r in d["rows"] if abs(r["f"] - f0) < 1.0]
    return dict(gaps=sorted(set(r["gap"] for r in rows)), lens=sorted(set(r["len"] for r in rows)),
                tab={(r["gap"], r["len"]): max(r["next_diff_db"], r["fext_diff_db"]) for r in rows},
                agg=d["agg"], vic=d["vic"], src=path)


def coupling(xts, layer, gap, length):
    """(dB, mark) for a run: bilinear in the gap and log(length); mark '>' when read at the table's edge where the true
    value is worse (a gap under its smallest, or a length over its longest), '' otherwise; (None, '?') off the tables."""
    xt = xts.get(XT_OF.get(layer))
    if xt is None:
        return None, "?"
    G, Ls, T = xt["gaps"], xt["lens"], xt["tab"]
    mark = ""
    g = gap
    if g < G[0]:
        g, mark = G[0], ">"
    g = min(g, G[-1])
    ln = max(length, Ls[0])
    if ln > Ls[-1]:
        ln, mark = Ls[-1], ">"
    i = max(k for k in range(len(G) - 1) if G[k] <= g + 1e-12) if g > G[0] else 0
    j = max(k for k in range(len(Ls) - 1) if Ls[k] <= ln + 1e-12) if ln > Ls[0] else 0
    tg = (g - G[i]) / (G[i + 1] - G[i])
    tl = (math.log(ln) - math.log(Ls[j])) / (math.log(Ls[j + 1]) - math.log(Ls[j]))
    v = (T[(G[i], Ls[j])] * (1 - tg) * (1 - tl) + T[(G[i + 1], Ls[j])] * tg * (1 - tl) +
         T[(G[i], Ls[j + 1])] * (1 - tg) * tl + T[(G[i + 1], Ls[j + 1])] * tg * tl)
    return round(v, 1), mark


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


def in_field(f, x, y):
    x0, y0, x1, y1 = f["box"]
    dx, dy = max(x0 - x, 0.0, x - x1), max(y0 - y, 0.0, y - y1)
    return dx * dx + dy * dy <= f["margin"] ** 2 + 1e-9


def fields_for(d, path, ex, court_from):
    """The exempt fields on the board of dump d: each ex entry with its courtyard box and where it came from."""
    out = []
    for e in ex:
        ref, box, src = e["footprint"], (d.get("courtyards") or {}).get(e["footprint"]), "this dump"
        if box is None and court_from is not None:
            c = json.load(open(court_from))
            mine = sorted((p[1], tuple(p[2])) for p in d["pads"] if p[1].startswith(ref + "."))
            theirs = sorted((p[1], tuple(p[2])) for p in c["pads"] if p[1].startswith(ref + "."))
            if mine and mine == theirs and (c.get("courtyards") or {}).get(ref):
                box, src = c["courtyards"][ref], "%s (%s's %d pads at the same places on both boards)" % (court_from, ref, len(mine))
            else:
                src = "none: %s's pads differ from %s's or it has no courtyard" % (ref, court_from)
        out.append(dict(e, box=tuple(box) if box else None, src=src if box else (src if court_from else "none: no courtyard in the dump"),
                        gset=set(e["groups"])))
    return out


def board(path, gap, minlen, esc, groups, only_layers=None, fields=(), xts=None):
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
    gmm = collections.defaultdict(float)
    base = collections.defaultdict(lambda: dict(groups=set(), mm=0.0, samples=0, exempt=0))
    for n, l, a, b, hw in segs:
        ln = math.hypot(b[0] - a[0], b[1] - a[1]); gmm[n2g[n]] += ln
        base[l]["groups"].add(n2g[n]); base[l]["mm"] += ln
    hits = collections.defaultdict(list)   # (netA, groupB, layer) -> [(x, y, gap, netB)]
    flds = [(fi, f) for fi, f in enumerate(fields) if f.get("box")]   # (E19 v2) a hit's 5th entry: its field, or None
    for L, ss in bylayer.items():
        if only_layers is not None and L not in only_layers:
            continue                                       # (E19: the F/B length rule's pass)
        ax = np.array([s[2][0] for s in ss]); ay = np.array([s[2][1] for s in ss])
        bx = np.array([s[3][0] for s in ss]); by = np.array([s[3][1] for s in ss])
        hw = np.array([s[4] for s in ss]); sg = np.array([n2g[s[0]] for s in ss]); sn = [s[0] for s in ss]
        for i, (n, _, a, b, w) in enumerate(ss):
            ln = math.hypot(b[0] - a[0], b[1] - a[1])
            k = max(1, int(round(ln / STEP)))
            t = (np.arange(k) + 0.5) / k
            px = a[0] + t * (b[0] - a[0]); py = a[1] + t * (b[1] - a[1])
            base[L]["samples"] += k
            # own-pad exemption for side A
            if n in padarr:
                pa = padarr[n]
                ok = np.min(np.hypot(px[:, None] - pa[None, :, 0], py[:, None] - pa[None, :, 1]), axis=1) > esc
                px, py = px[ok], py[ok]
                base[L]["exempt"] += k - len(px)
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
                    x_, y_ = float(px[r]), float(py[r])
                    fi = next((fi for fi, f in flds if n2g[n] in f["gset"] and gB in f["gset"] and in_field(f, x_, y_)), None)
                    hits[(n, gB, L)].append((x_, y_, float(e[r]), nb, fi))
    runs = []   # (gA, gB, layer, netA, netB-set, length, mingap, bbox)
    exempt = []  # (E19 v2) the field parts of runs, at or under their field's floor
    for (n, gB, L), hs in hits.items():
        def mk(idx):
            xs = [hs[i][0] for i in idx]; ys = [hs[i][1] for i in idx]
            return dict(gA=n2g[n], gB=gB, layer=L, netA=n, netB=sorted(set(hs[i][3] for i in idx)), length=round(len(idx) * STEP, 2),
                        gap=round(min(hs[i][2] for i in idx), 3), box=[round(min(xs), 2), round(min(ys), 2), round(max(xs), 2), round(max(ys), 2)],
                        mean_gap=round(sum(hs[i][2] for i in idx) / len(idx), 3))
        for idx in runs_of([(h[0], h[1]) for h in hs]):
            length = len(idx) * STEP
            if length <= minlen: continue
            # (E19 v2) a run's samples in a field: exempt at or under the field's floor (their own length and gap);
            # the rest of the run is counted with the run's whole length deciding it counts (no shortening at the edge)
            fidx = [i for i in idx if hs[i][4] is not None]
            oidx = [i for i in idx if hs[i][4] is None]
            if fidx:
                f = fields[hs[fidx[0]][4]]
                fr = mk(fidx)
                fr["db"], fr["db_mark"] = coupling(xts, L, fr["gap"], fr["length"])
                fr["field"], fr["chain"] = f["name"], round(length, 2)
                if fr["db"] is not None and fr["db_mark"] != ">" and fr["db"] <= f["floor_db"]:
                    exempt.append(fr)
                else:
                    oidx = idx                     # over the floor: the whole run counts
            if oidx:
                run = mk(oidx)
                if fidx:
                    run["field"], run["chain"] = fields[hs[fidx[0]][4]]["name"], round(length, 2)
                    if oidx is idx:
                        run["over_floor"] = True
                runs.append(run)
    # per unordered group pair: the side with the larger total
    side = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in runs: side[tuple(sorted((r["gA"], r["gB"])))][r["gA"]].append(r)
    pairs = []
    for k, sd in side.items():
        best = max(sd.values(), key=lambda rs: sum(r["length"] for r in rs))
        pairs.append(dict(pair=k, total=round(sum(r["length"] for r in best), 2), runs=len(best), gap=min(r["gap"] for r in best),
                          layers=sorted(set(r["layer"] for r in best)), worst=sorted(best, key=lambda r: -r["length"])))
    pairs.sort(key=lambda p: -p["total"])
    base = {L: dict(groups=sorted(v["groups"]), mm=round(v["mm"], 2), samples=v["samples"], exempt=v["exempt"]) for L, v in sorted(base.items())}
    eside = collections.defaultdict(lambda: collections.defaultdict(list))   # (E19 v2) the exempt parts: the larger side
    for r in exempt: eside[tuple(sorted((r["gA"], r["gB"])))][r["gA"]].append(r)
    exempt = [r for sd in eside.values() for r in max(sd.values(), key=lambda rs: sum(r["length"] for r in rs))]
    return dict(board=path, missing=missing, pairs=pairs, base=base, group_mm={g: round(gmm.get(g, 0.0), 2) for g in groups},
                exempt=sorted(exempt, key=lambda r: -r["length"]))


def main(argv):
    here = os.path.dirname(os.path.abspath(__file__))
    opt = dict(gap=0.5, min=1.0, esc=2.0, worst=12, json=None, xt=os.path.join(here, "xtalk"))
    opt["exempt"], opt["court-from"] = os.path.join(here, "fastgap_exempt.json"), None
    opt["fb-gap"], opt["fb-max"] = 1.0, 3.0
    files, ext, plan, i = [], False, False, 0
    while i < len(argv):
        a = argv[i]
        if a == "--extended": ext = True
        elif a == "--plan": plan = True
        elif a.startswith("--"): opt[a[2:]] = argv[i + 1] if a in ("--json", "--xt", "--exempt", "--court-from") else float(argv[i + 1]); i += 1
        else: files.append(a)
        i += 1
    groups = dict(G, **GX) if ext else G
    out, fail = [], []
    if not files:
        print("pairgap: no board dumps given: nothing measured, which is a failure"); return 2
    xts = {k: load_xt(os.path.join(opt["xt"], k + ".json")) for k in ("in2", "f")}
    ex = [] if opt["exempt"] == "none" else json.load(open(opt["exempt"]))["exempt"]
    if ex:
        import hashlib
        print("exempt fields: %s (md5 %s): %s" % (opt["exempt"], hashlib.md5(open(opt["exempt"], "rb").read()).hexdigest()[:8],
              "; ".join("%r %s courtyard + %.1f mm, groups %s, floor %.0f dB" % (e["name"], e["footprint"], e["margin"],
                                                                               " ".join(e["groups"]), e["floor_db"]) for e in ex)))
    for f in files:
        flds = fields_for(json.load(open(f)), f, ex, opt["court-from"])
        r = board(f, opt["gap"], opt["min"], opt["esc"], groups, fields=flds, xts=xts)
        r["fields"] = [dict(name=fl["name"], footprint=fl["footprint"], box=fl["box"], margin=fl["margin"], src=fl["src"]) for fl in flds]
        out.append(r)
        tot = sum(p["total"] for p in r["pairs"])
        print("== %s%s: base" % (f, " (plan-stage board)" if plan else ""))
        for L, v in r["base"].items():
            print("  base %-7s %8.2f mm of fast copper, %6d samples (%d in the %.1f mm escapes), %2d groups: %s" % (
                L, v["mm"], v["samples"], v["exempt"], opt["esc"], len(v["groups"]), " ".join(v["groups"])))
        absent = [g for g, mm in r["group_mm"].items() if mm == 0]
        okabs = [g for g in absent if plan and g in PLAN_ABSENT_OK]
        bad = [g for g in absent if g not in okabs]
        r["absent_ok"], r["absent_bad"] = okabs, bad
        print("  groups: " + "  ".join("%s %.1f" % (g, mm) for g, mm in r["group_mm"].items()))
        if okabs: print("  not in the plan (routed later, allowed absent with --plan): " + " ".join(okabs))
        if plan:
            stub = ["%s %.1f" % (g, r["group_mm"][g]) for g in groups if g in PLAN_ABSENT_OK and r["group_mm"].get(g, 0) > 0]
            r["plan_stubs"] = stub
            if stub: print("  not in the plan (routed later; only their plan-stage copper, e.g. fan-outs, is here): " + "  ".join(stub))
        if bad:
            print("  FAIL: named fast groups with no copper on this board: " + " ".join(bad)); fail.append(f)
        for fl in flds:
            print("  field %r: %s" % (fl["name"], ("%s courtyard (%.2f,%.2f)-(%.2f,%.2f) + %.1f mm, from %s" % (
                fl["footprint"], *fl["box"], fl["margin"], fl["src"])) if fl["box"] else "NOT APPLIED (%s)" % fl["src"]))
        print("== %s: %d group pairs, %.1f mm of runs < %.2f mm gap (>%.1f mm long, outside %.1f mm of own pins)%s" % (
            f, len(r["pairs"]), tot, opt["gap"], opt["min"], opt["esc"], ("; nets not on the board: " + " ".join(r["missing"])) if r["missing"] else ""))
        for p in r["pairs"]:
            for w in p["worst"]:
                w["db"], w["db_mark"] = coupling(xts, w["layer"], w["gap"], w["length"])
            dbs = [w["db"] for w in p["worst"] if w["db"] is not None]
            p["db"] = max(dbs) if dbs else None
            print("  %-26s %7.2f mm  %2d runs  min gap %.3f  %-15s est %s" % (" / ".join(p["pair"]), p["total"], p["runs"], p["gap"],
                  ",".join(p["layers"]), "%.1f dB" % p["db"] if p["db"] is not None else "-"))
        allr = sorted((w for p in r["pairs"] for w in p["worst"]), key=lambda w: -w["length"])[:int(opt["worst"])]
        print("  worst runs:")
        def fnote(w):
            if not w.get("field"): return ""
            return "  (in %s, over its floor)" % w["field"] if w.get("over_floor") else \
                "  (the rest of a %.2f mm run whose part in %s is exempt)" % (w["chain"], w["field"])
        for w in allr:
            print("    %-7s %-18s vs %-30s %6.2f mm  gap %.3f  box (%.2f,%.2f)-(%.2f,%.2f)  est %s%s%s%s" % (
                w["layer"], w["netA"], ",".join(w["netB"]), w["length"], w["gap"], *w["box"],
                w["db_mark"] if w["db"] is not None else "", "%.1f dB" % w["db"] if w["db"] is not None else "-",
                " (%s)" % XT_NOTE[w["layer"]] if w["layer"] in XT_NOTE else "", fnote(w)))
        # (E19) every counted run's estimate, then the F/B length rule's pass
        cr = [w for p in r["pairs"] for w in p["worst"]]
        cdb = [w["db"] for w in cr if w["db"] is not None]
        wr = max(cr, key=lambda w: w["db"] if w["db"] is not None else -999) if cr else None
        r["coupling"] = dict(runs=len(cr), mm=round(sum(w["length"] for w in cr), 2), worst_db=max(cdb) if cdb else None,
                             over_40=sum(1 for v in cdb if v > -40.0), over_30=sum(1 for v in cdb if v > -30.0))
        print("  coupling (est., %s at 5 GHz): %d runs, %.1f mm; worst %s%s; %d runs over -40 dB, %d over -30 dB" % (
            "in2.json/f.json", len(cr), r["coupling"]["mm"], ("%s%.1f dB" % (wr["db_mark"], wr["db"])) if cdb else "-",
            (" (%s %s vs %s, %.2f mm at %.3f)" % (wr["layer"], wr["netA"], ",".join(wr["netB"]), wr["length"], wr["gap"])) if cdb else "",
            r["coupling"]["over_40"], r["coupling"]["over_30"]))
        ov = [w for w in cr if w.get("over_floor")]                      # (E19 v2)
        if ov:
            print("  (of these, %d field runs over their field's floor, counted: %s)" % (len(ov), "; ".join(
                "%s %s vs %s %.2f mm at %.3f est %s%.1f dB" % (w["layer"], w["netA"], ",".join(w["netB"]), w["length"], w["gap"],
                                                             w["db_mark"], w["db"] if w["db"] is not None else 0) for w in ov)))
        def exempt_lines(rs, what):
            for fl in flds:
                er = [w for w in rs if w.get("field") == fl["name"]]
                if not fl["box"]:
                    continue
                print("  EXEMPT (%s)%s: %d runs, %.1f mm, at or under %.0f dB est.%s" % (fl["name"], what, len(er),
                      sum(w["length"] for w in er), fl["floor_db"], "" if er else " (none)"))
                for w in er:
                    print("    %-7s %-18s vs %-30s %6.2f mm  gap %.3f (mean %.3f)  box (%.2f,%.2f)-(%.2f,%.2f)  est %s%.1f dB%s" % (
                        w["layer"], w["netA"], ",".join(w["netB"]), w["length"], w["gap"], w["mean_gap"], *w["box"],
                        w["db_mark"], w["db"], "  (of a %.2f mm run)" % w["chain"] if w["chain"] > w["length"] + 1e-9 else ""))
        exempt_lines(r["exempt"], "")
        fb = board(f, opt["fb-gap"], opt["fb-max"], opt["esc"], groups, only_layers=FB_LAYERS, fields=flds, xts=xts)
        fbr = sorted((w for p in fb["pairs"] for w in p["worst"]), key=lambda w: -w["length"])
        for w in fbr:
            w["db"], w["db_mark"] = coupling(xts, w["layer"], w["gap"], w["length"])
        r["fb_long"], r["fb_exempt"] = fbr, fb["exempt"]
        print("  F/B LENGTH RULE (rule v2: closer than %.2f mm only up to %.1f mm long): %d runs, %.1f mm%s" % (
            opt["fb-gap"], opt["fb-max"], len(fbr), sum(w["length"] for w in fbr), "" if fbr else " (none)"))
        for w in fbr:
            print("    %-7s %-18s vs %-30s %6.2f mm  gap %.3f (mean %.3f)  box (%.2f,%.2f)-(%.2f,%.2f)  est %s%s%s" % (
                w["layer"], w["netA"], ",".join(w["netB"]), w["length"], w["gap"], w["mean_gap"], *w["box"],
                w["db_mark"] if w["db"] is not None else "", "%.1f dB" % w["db"] if w["db"] is not None else "-", fnote(w)))
        exempt_lines(fb["exempt"], " in the F/B length rule's pass")
    if opt["json"]: json.dump(out, open(opt["json"], "w"), indent=1)
    if fail:
        print("pairgap: FAIL (exit 2): a named fast group has no copper on %s" % ", ".join(fail)); return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
