"""judge21.py NAME4 NAME5 NAME6 (E21 DRAFT for the coordinator's approval, pod agent 24, 2026-12-19; from judge5.py): the
E21 pass rule (DECISIONS ~22:xx item 4 and ~23:xx) on the full re-plan's three seeds (s4, s5, s6 in that order), each
against the batch's same seed (agent 23's e12 campaign, read only), from collect21.sh's reports out/collect21_NAME.txt.
A seed not collected, or a criterion whose input line is missing, makes the verdict INCOMPLETE: nothing measured never
passes.  Exit 0 PASS, 1 FAIL, 2 INCOMPLETE.  Set by the coordinator (DECISIONS ~23:xx: IN4 jumpers, epaudit, counted gate
items, LANE GUARD, pairgap by E19's router-gap coverage); "reported, no bound" lines gate nothing (E18's pours, the lane
gate, tune).  Missing input lines (a seed's E6 legs among them) make it INCOMPLETE, never PASS.
If a criterion fails: bisect by turning off that area's flags (the rule is not re-cut)."""
import re, statistics, sys, os, json
A = "/home/jason/pcbs/DroneChirp-TXR/build/rc3/a24s"
E11_Q2_IN2, Q2_TOL, SMP_MAX, LANE_MAX, WORSE, PG_DB = 84.2, 10.0, 26.6, 5.0, 5.0, -35.0
BATCH_LINKS, BATCH_NETS, N_LANES = 159, 105, 21
EP_KEEP = {"U201": 1, "U301": 1}                     # the thermistors: one centre via (epaudit's KEEP, target 1)
EP_EXEMPT = {"J1501"}                                # DECISIONS ~21:xx (epaudit's SKIP: a connector's shield tab)
EP_TWO = {"U810", "U203", "U1204", "U1403"}          # E20 rulings: accepted at 2 or more
RF_TARGETS = ("U1405.5", "U1405.7", "C1437.1", "U1405.14", "U1404.14", "U303.14")
CML_JUMPERS = "+2V5_CML"
S = (4, 5, 6)
SHOW = "--show" in sys.argv                          # a dry run: every criterion printed even when inputs are missing
args_ = [a for a in sys.argv[1:] if a != "--show"]   # (the verdict stays INCOMPLETE, exit 2: nothing measured passes)
names = args_[:3] if len(args_) >= 3 else ["e21s%d" % s for s in S]


def num(rx, t, k=1, f=float):
    m = re.search(rx, t, re.M)
    return f(m.group(k)) if m else None


def jumpers(t, batch):
    pre = r"^batch: \d+:" if batch else r"^\d+:"
    out = {}
    for m in re.finditer(pre + r"\s+IN4 JUMPER (.+?) \(([^)]+)\): (NOT LAID|.+?)(?::|,| ->)", t, re.M):
        out[m[1]] = (m[2], m[3] == "NOT LAID")
    return out


def guard(t, batch):
    pre = r"^batch: \d+:" if batch else r"^\d+:"
    m = re.search(pre + r"copper: LANE GUARD: (\d+) In4 cells .*?; (\d+) already a rail's pour(?: \((.*)\))?$", t, re.M)
    if not m:
        return None
    return int(m[1]), int(m[2]), dict((x.rsplit(":", 1)[0], int(x.rsplit(":", 1)[1])) for x in (m[3] or "").split())


def seed(name, s):
    fn = A + "/e16/out/collect21_%s.txt" % name
    if not os.path.exists(fn):
        return None
    t = open(fn).read()
    r = {"missing": []}

    def need(key, val):
        r[key] = val
        if val is None:
            r["missing"].append(key)
    m = re.search(r"nets in pieces (\d+), links (\d+) \(ratsnest (\d+)\)", t)
    need("nets", int(m[1]) if m else None)
    r["links"] = int(m[2]) if m else None
    need("gate", num(r"route_drc_gate exit (\d+)", t, f=int))
    m = re.search(r"gate items: base (\d+) counted \+ (\d+) zone; variant (\d+) counted \+ (\d+) zone", t)
    need("counted", int(m[3]) if m else None)
    r["counted_batch"] = int(m[1]) if m else None
    r["counted_new"] = num(r"new counted items: (\d+)", t, f=int)
    m = re.search(r"^gate classes: counted (\d+) \(batch (\d+)\); targeted (\d+) \(GRAZE-SCOPE (\d+), U103-EP-TIE (\d+)\); rest (.*)$", t, re.M)
    need("gclass", (int(m[1]), int(m[2]), int(m[3]), int(m[4]), int(m[5]), m[6]) if m else None)
    r["gitems"] = re.findall(r"^   ITEM (\S+)\s+(\S+)\s+(.*?) \|", t, re.M)
    # plan
    need("lanes_laid", num(r"^\d+:copper: (\d+) planned lanes laid, \d+ refused", t, f=int))
    r["lanes_refused"] = num(r"^\d+:copper: \d+ planned lanes laid, (\d+) refused", t, f=int)
    r["carve"] = bool(re.search(r"^\d+:copper: LANE GUARD \(carve\): nothing barred for the lanes", t, re.M))
    r["guard"], r["guard_b"] = guard(t, False), guard(t, True)
    need("guard_line", r["guard"])
    lg = re.search(r"lane gate \(lanes\.json\): (\d+) nets of (\d+) lanes gated, (\d+) in pieces; (\d+) pair lanes with unequal", t)
    r["lanegate"] = (int(lg[3]), int(lg[4])) if lg else None
    hold = {}
    for m in re.finditer(r"^\d+:copper: TIMING (CORRIDOR|CROSSING|RESERVE) (.+?): (held|NOT HELD) for the (\w+) pass(.*)$", t, re.M):
        hold.setdefault((m[1], m[2]), {})[m[4]] = (m[3], m[5])
    need("hold", hold or None)
    r["refused_corr"] = re.findall(r"TIMING CORRIDOR REFUSED (.+?):", t)
    r["jump"], r["jump_b"] = jumpers(t, False), jumpers(t, True)
    need("jump_seen", r["jump"] or None)
    r["tune"] = re.findall(r"^\d+:\s*lane match: ([\d.]+) ps -> ([\d.]+) ps", t, re.M)
    # epaudit
    ep = []
    for m in re.finditer(r"^  (SHORT|RULE|EXEMPT)\s+(\S+)\s+.*?vias\s+(\d+) /\s*(\d+)", t, re.M):
        ep.append((m[1], m[2], int(m[3]), int(m[4])))
    need("ep_summary", num(r"^  summary: (\d+) exposed pads", t, f=int))
    r["ep"] = ep
    # routed
    r["q2p"] = num(r"^Net-\(U103-Q2\)\s+In2\.Cu whole\s+([\d.]+)", t)
    need("q2p", r["q2p"])

    def row(key):
        m = re.search(r"^  %s\s+var  (.*)$\n^\s+bat  (.*)$" % re.escape(key), t, re.M)
        if not m:
            return None
        def parse(x):
            sk = re.search(r"skew\s+([-+\d.]+)", x)
            return {"skew": float(sk[1]) if sk else None, "pass": x.rstrip().split("<==")[0].rstrip().endswith("PASS"),
                    "unjoined": "UNJOINED" in x.split("<==")[0], "err": "ERROR" in x.split("<==")[0],
                    "in2": num(r"P In2 ([\d.]+) mm", x), "vias": re.search(r"vias (\S+)", x)[1] if "vias" in x else None}
        return parse(m[1]), parse(m[2])
    for k in ("Q2", "LOOP1", "INJ0", "INJ1"):
        need(k, row(k))
    lm = re.search(r"^  lanes    var  .*mismatch\s+([-\d.]+) ps (PASS|FAIL)", t, re.M)
    need("lanes", (float(lm[1]), lm[2] == "PASS") if lm else None)
    r["sqn"] = bool(re.search(r"SQ_N .*R181\.2:y", t))
    rf = re.search(r"\+3V3_RF .*in the main piece: (.*)$", t, re.M)
    need("rf", dict(x.split(":") for x in rf[1].split()) if rf else None)
    cml = re.search(r"^  \+2V5_CML\s+KiCad links (\d+)", t, re.M)
    need("cml_links", int(cml[1]) if cml else None)
    smp = re.search(r"^  SMP_FBPG\s+([\d.]+) mm", t, re.M)
    need("smp", float(smp[1]) if smp else None)
    ain = re.search(r"Net-\(U412-AIN3\)\s+KiCad links \d+; pieces (\d+)", t)
    r["ain3"] = ain is not None and int(ain[1]) <= 1
    # E6 legs (four.py): six WHOLE lines and four rc=0
    legs = re.findall(r"^(\S+)\s+pads \d+, copper items naming it \d+, links \d+: (WHOLE|IN PIECES)", t, re.M)
    need("legs", legs if len(legs) == 6 else None)
    r["four_rc"] = num(r"four rc: .* four rc=(\d+)", t, f=int)   # reported only: measure_seed.sh logs 1 on boards
    # whose six legs print WHOLE (batch chk4 too; a rerun by hand exits 0): the legs' own lines decide, and four.py's
    # refusals ("NOT FOUND on the board's pads", "did not measure") fail it
    r["four_bad"] = bool(re.search(r"NOT FOUND on the board's pads|four\.py: .* did not measure", t))
    # pairgap (E19)
    pg = re.search(r"^== \S*pgdump_%s\.json: (\d+) group pairs, ([\d.]+) mm of runs" % re.escape(name), t, re.M)
    need("pg_mm", float(pg[2]) if pg else None)
    pgb = re.search(r"batch s%d: == \S*pgdump_b%d\.json: (\d+) group pairs, ([\d.]+) mm of runs" % (s, s), t)
    need("pg_mm_b", float(pgb[2]) if pgb else None)
    # counted runs: the group-pair section (to its "coupling (est" line) and the F/B length rule's section; never the
    # EXEMPT (serdes field) sections (E19's floor -30 dB there)
    seg = t.split("## pairgap file", 1)[1].split("## pairgap file end", 1)[0] if "## pairgap file end" in t else ""
    sec, dbs = None, []
    for ln in seg.split("\n"):
        if re.match(r"^== .*group pairs, ", ln):
            sec = "counted"
        elif ln.startswith("  coupling (est"):
            sec = None
        elif ln.startswith("  F/B LENGTH RULE"):
            sec = "fb"
        elif ln.startswith("  EXEMPT"):
            sec = None
        elif sec and re.search(r"est (-?[\d.]+) dB", ln) and not (sec == "counted" and ln.startswith("    ")):
            dbs.append((sec, float(re.search(r"est (-?[\d.]+) dB", ln)[1]), ln.strip()[:90]))
    # the counted pass's runs (its group-pair lines; the "worst runs" lines repeat them) and the F/B length rule's runs
    r["pg_db"] = [d for sc, d, _ in dbs if sc == "counted"] if seg else None
    r["pg_fb"] = [(d, l) for sc, d, l in dbs if sc == "fb"]
    if not seg:
        r["missing"].append("pairgap file")
    r["pg_exit"] = num(r"pairgap \(e19 \w+\) exit (\d+)", t, f=int)
    # (DECISIONS ~23:xx ruling 1) the runs themselves, from E19's JSON reports: the seed's and the batch's same seed's
    pj, pjb = A + "/e16/pg19/pairgap_%s.json" % name, A + "/e16/pg19/pairgap_b%d.json" % s
    r["pgj"] = json.load(open(pj))[0] if os.path.exists(pj) else None
    r["pgjb"] = json.load(open(pjb))[0] if os.path.exists(pjb) else None
    need("pairgap json", r["pgj"])
    need("pairgap json (batch)", r["pgjb"])
    for lab, e in (("pairgap runs listed", r["pgj"]), ("pairgap runs listed (batch)", r["pgjb"])):
        if e is not None and sum(p["runs"] for p in e["pairs"]) != sum(len(p["worst"]) for p in e["pairs"]):
            r["missing"].append(lab)        # a pair's runs not all listed: its runs cannot be judged one by one
    return r


R = {s: seed(n, s) for s, n in zip(S, names)}
inc = {s: (["not collected"] if R[s] is None else R[s]["missing"]) for s in S}
print("seed  nets/links  gate  counted  lanes laid  Q2 P In2 / skew  lane mm  LOOP1  INJ0 var|bat  INJ1 var|bat  SQ_N  SMP  pg mm (batch) worst dB  CML links")
for s in S:
    r = R[s]
    if r is None:
        print("s%d    not collected" % s)
        continue
    f = lambda x: "-" if x is None else x
    print("s%d    %s/%s  %s  %s  %s  %s/%s  %s  %s  %s|%s %s  %s|%s %s  %s  %s  %s (%s) %s  %s" % (
        s, r["nets"], r["links"], r["gate"], r["counted"], r["lanes_laid"], r["q2p"],
        r["Q2"] and r["Q2"][0]["skew"], r["lanes"], r["LOOP1"] and r["LOOP1"][0]["pass"],
        r["INJ0"] and r["INJ0"][0]["skew"], r["INJ0"] and r["INJ0"][1]["skew"], "UNJ" if r["INJ0"] and r["INJ0"][0]["unjoined"] else "",
        r["INJ1"] and r["INJ1"][0]["skew"], r["INJ1"] and r["INJ1"][1]["skew"], "UNJ" if r["INJ1"] and r["INJ1"][0]["unjoined"] else "",
        "y" if r["sqn"] else "n", r["smp"], r["pg_mm"], r["pg_mm_b"], max(r["pg_db"]) if r["pg_db"] else "-", r["cml_links"]))
if any(inc.values()):
    print("verdict: INCOMPLETE (%s)" % "; ".join("s%d: %s" % (s, ", ".join(v)) for s, v in inc.items() if v))
    if not SHOW or any(R[s] is None for s in S):
        sys.exit(2)
    print("(--show: the criteria below are printed for reading only; the verdict is INCOMPLETE)")

k = lambda f: sum(1 for s in S if f(R[s]))
res = []                                             # (area, name, ok, per-seed values)


# (DECISIONS ~23:xx ruling 1) E19's router gap (gen/fastgap.py, DRONECHIRP_FAST_GAP) keeps two different fast groups
# apart on one layer; pairgap.py measures exactly those groups (its G = fastgap.GROUPS, 21 groups, checked 2026-12-19),
# so a counted run is covered unless it lies in an exempt field and both its groups are that field's (there the router
# lets them sit at the grid's clearance).  Fields: e19/fastgap_exempt.json's groups, the region from the report's own
# "fields" (courtyard box grown by the margin; a rectangle, so a run near a rounded corner is taken as inside).  A run
# outside the field (the SerDes escapes past U1001's field included) is covered by the same test.
FG_EXEMPT = A + "/e19/fastgap_exempt.json"
FIELD_G = {e["name"]: set(e["groups"]) for e in json.load(open(FG_EXEMPT))["exempt"]}


def pg_field(w, e):
    for f in e.get("fields", []):
        g = FIELD_G.get(f["name"])
        if g and w["gA"] in g and w["gB"] in g:
            x0, y0, x1, y1 = f["box"]
            m, b = f["margin"], w["box"]
            if b[0] <= x1 + m and b[2] >= x0 - m and b[1] <= y1 + m and b[3] >= y0 - m:
                return f["name"]
    return None


def pg_runs(e, sec):
    return [w for p in e["pairs"] for w in p["worst"]] if sec == "pairs" else list(e.get(sec, []))


def pg_key(w):
    return (tuple(sorted((w["gA"], w["gB"]))), w["layer"])


def pg_txt(w):
    return "%s/%s %s %.2f mm at %.3f: %s%.1f dB" % (w["gA"], w["gB"], w["layer"], w["length"], w["gap"], w.get("db_mark", ""),
                                                  w["db"])


def pg_covered_bad(r):
    return [pg_txt(w) for w in pg_runs(r["pgj"], "pairs")
            if not pg_field(w, r["pgj"]) and (w["db"] > PG_DB or w.get("db_mark") == ">")]


def pg_vs_batch(r, sec):
    """runs of `sec` (the counted pass's uncovered runs, or the F/B rule's runs) worse than the batch's same seed: a
    run whose groups and layer the batch's same seed has no run of, or whose estimate is above the batch's worst there"""
    bw = {}
    for w in pg_runs(r["pgjb"], sec):
        if sec == "fb_long" or pg_field(w, r["pgjb"]):
            bw[pg_key(w)] = max(bw.get(pg_key(w), -1e9), w["db"])
    bad = []
    for w in pg_runs(r["pgj"], sec):
        if sec == "pairs" and not pg_field(w, r["pgj"]):
            continue
        b = bw.get(pg_key(w))
        if b is None or w["db"] > b + 1e-9 or w.get("db_mark") == ">":
            bad.append("%s (batch %s)" % (pg_txt(w), "none" if b is None else "%.1f dB" % b))
    return bad


def ep_bad(r):
    bad = []
    for st, ref, v, tg in r["ep"]:
        if ref in EP_EXEMPT and st == "EXEMPT":
            continue
        if ref in EP_TWO:
            if v < 2:
                bad.append("%s %d/%d" % (ref, v, tg))
            continue
        if ref in EP_KEEP:
            if v < EP_KEEP[ref]:
                bad.append("%s %d/%d" % (ref, v, tg))
            continue
        if st == "SHORT":                            # (ruled ~23:xx) RULE (four or more, under the grid) passes
            bad.append("%s %d/%d" % (ref, v, tg))
    return bad


def ep_grid(r):
    return ["%s %d/%d" % (ref, v, tg) for st, ref, v, tg in r["ep"] if st == "RULE" and ref not in EP_TWO]


def hold_bad(r):
    if not r["hold"]:
        return ["no corridor hold lines (not measured)"]
    bad = []
    for (kind, name), ps in sorted(r["hold"].items()):
        if kind == "RESERVE":
            continue
        for p in ("power", "plan"):
            st = ps.get(p)
            if st is None:
                bad.append("%s: no %s line" % (name, p))
            elif st[0] != "held" and not (kind == "CROSSING" and p == "plan" and "lifted already" in st[1]):
                if "the pass is not listed" in st[1]:
                    bad.append("%s: %s not listed" % (name, p))
                else:
                    bad.append("%s: NOT HELD for %s%s" % (name, p, st[1][:60]))
    return bad + ["%s: REFUSED (anchors)" % n for n in r["refused_corr"]]


def cml_bad(r):
    return [n for n, (rail, nl) in r["jump"].items() if rail == CML_JUMPERS and nl] + \
        ([] if any(rail == CML_JUMPERS for rail, _ in r["jump"].values()) else ["no +2V5_CML jumper line"])


def jump_new(r):
    return [n for n, (rail, nl) in r["jump"].items() if nl and not (r["jump_b"].get(n, (None, True))[1])]


def inj_ok(r, key):
    v, b = r[key]
    return (not v["unjoined"]) and not v["err"] and v["skew"] is not None and b["skew"] is not None and \
        abs(v["skew"]) - abs(b["skew"]) <= WORSE


# plan
res.append(("plan", "all %d lanes laid, 0 refused (the plan's log)" % N_LANES,
            k(lambda r: r["lanes_laid"] == N_LANES and r["lanes_refused"] == 0) == 3, [(R[s]["lanes_laid"], R[s]["lanes_refused"]) for s in S]))
res.append(("plan", "LANE GUARD: the carve line ('nothing barred for the lanes') on every seed (ruled ~23:xx)",
            k(lambda r: r["carve"]) == 3, [R[s]["carve"] for s in S]))
res.append(("plan", "epaudit: no SHORT but U201/U301 (1), J1501 (exempt), U810/U203/U1204/U1403 (>= 2); RULE passes "
            "(ruled ~23:xx)", k(lambda r: not ep_bad(r)) == 3, [ep_bad(R[s]) for s in S]))
res.append(("plan", "timing corridors: every table corridor held for the power and the plan pass (crossings: lifted for "
            "their own route counts), none refused", k(lambda r: not hold_bad(r)) == 3, [hold_bad(R[s]) for s in S]))
res.append(("plan", "IN4 jumpers: +2V5_CML's laid (no NOT LAID line) and +2V5_CML whole (KiCad links 0)",
            k(lambda r: not cml_bad(r) and r["cml_links"] == 0) == 3, [(cml_bad(R[s]), R[s]["cml_links"]) for s in S]))
res.append(("plan", "IN4 jumpers: none NOT LAID that the batch's same seed laid (ruled ~23:xx; the batch's own listed)",
            k(lambda r: not jump_new(r)) == 3, [jump_new(R[s]) for s in S]))
# routed
res.append(("routed", "route_drc_gate 0 on every seed", k(lambda r: r["gate"] == 0) == 3, [R[s]["gate"] for s in S]))
# (DECISIONS ~23:xx ruling 3) counted gate items: no more than the batch's same seed; 0 in the repairs' classes (a graze
# in graze.need's scope: a neck under 0.15 mm on any net or under w/2 on a net that is not fast; U103's EP tie neck);
# every other item listed with its cause (a routed track-to-track neck like batch s5's ETH_RXD3 counts, not forbidden)
res.append(("routed", "counted gate items no more than the batch's same seed (gatecmp's counting), every seed",
            k(lambda r: r["gclass"][0] <= r["gclass"][1]) == 3, [(R[s]["gclass"][0], R[s]["gclass"][1]) for s in S]))
res.append(("routed", "0 counted items in the repairs' classes (GRAZE-SCOPE, U103-EP-TIE), every seed",
            k(lambda r: r["gclass"][2] == 0) == 3, [(R[s]["gclass"][3], R[s]["gclass"][4]) for s in S]))
ml, mn = statistics.median(R[s]["links"] for s in S), statistics.median(R[s]["nets"] for s in S)
res.append(("routed", "median links <= %d (the batch's)" % BATCH_LINKS, ml <= BATCH_LINKS, ml))
res.append(("routed", "median nets <= %d (the batch's)" % BATCH_NETS, mn <= BATCH_NETS, mn))
# timing
res.append(("timing", "LOOP1 pair_skew row PASS 3/3", k(lambda r: r["LOOP1"][0]["pass"]) == 3,
            [(R[s]["LOOP1"][0]["skew"], R[s]["LOOP1"][0]["vias"]) for s in S]))
res.append(("timing", "Q2 pair_skew row PASS and P In2 within %.0f mm of %.1f, every seed" % (Q2_TOL, E11_Q2_IN2),
            k(lambda r: r["Q2"][0]["pass"] and abs(r["q2p"] - E11_Q2_IN2) <= Q2_TOL) == 3,
            [(R[s]["Q2"][0]["skew"], R[s]["q2p"]) for s in S]))
res.append(("timing", "lane match (the gate's row, after tune) <= %.1f ps on >= 2 of 3" % LANE_MAX,
            k(lambda r: r["lanes"][0] <= LANE_MAX) >= 2, [(R[s]["lanes"][0], R[s]["tune"][-1:] or None) for s in S]))
for key in ("INJ0", "INJ1"):
    res.append(("timing", "%s joined and |skew| no more than %.0f ps worse than the batch's same seed, every seed" % (key, WORSE),
                k(lambda r: inj_ok(r, key)) == 3,
                [(R[s][key][0]["skew"], R[s][key][1]["skew"], "UNJOINED" if R[s][key][0]["unjoined"] else "") for s in S]))
res.append(("timing", "SQ_N R181.2 joined on >= 2 of 3", k(lambda r: r["sqn"]) >= 2, [R[s]["sqn"] for s in S]))
res.append(("timing", "SMP_FBPG routed length <= %.1f mm, every seed" % SMP_MAX,
            k(lambda r: r["smp"] <= SMP_MAX) == 3, [R[s]["smp"] for s in S]))
# E14
for tg in RF_TARGETS:
    res.append(("E14", "%s in +3V3_RF's main piece 3/3" % tg, k(lambda r: r["rf"].get(tg) == "y") == 3, [R[s]["rf"].get(tg) for s in S]))
# pairgap
res.append(("pairgap", "E19 counted run length below the batch's same seed, every seed",
            k(lambda r: r["pg_mm"] < r["pg_mm_b"] and r["pg_exit"] in (0, 1)) == 3, [(R[s]["pg_mm"], R[s]["pg_mm_b"]) for s in S]))
res.append(("pairgap", "counted pass, runs E19's router gap covers: none above %.0f dB (a table-edge '>' reading fails), every seed" % PG_DB,
            k(lambda r: not pg_covered_bad(r)) == 3, [pg_covered_bad(R[s]) for s in S]))
res.append(("pairgap", "counted pass, runs it does not cover (an exempt field's own groups in the field): no worse than the batch's same seed",
            k(lambda r: not pg_vs_batch(r, "pairs")) == 3, [pg_vs_batch(R[s], "pairs") for s in S]))
res.append(("pairgap", "F/B length-rule pass: every run no worse than the batch's same seed (same groups and layer)",
            k(lambda r: not pg_vs_batch(r, "fb_long")) == 3, [pg_vs_batch(R[s], "fb_long") for s in S]))
# E6
res.append(("E6", "the six E6 legs whole (four.py), every seed",
            k(lambda r: all(w == "WHOLE" for _, w in r["legs"]) and not r["four_bad"]) == 3,
            [[l for l, w in R[s]["legs"] if w != "WHOLE"] for s in S]))

print("\ncriteria:")
for area, name, ok, why in res:
    print("  %-8s %-100s %s  %s" % (area, name, "PASS" if ok else "FAIL", why))
print("\nreported, no bound:")
for s in S:
    r = R[s]
    g, gb = r["guard"], r["guard_b"]
    lanes_ = {}
    lf = os.environ.get("J21_LANES", A + "/e16/sd11/DroneChirp-ECP5/gen/lanes.json")
    for ln in json.load(open(lf)).get("lanes", []):
        for n in (ln.get("pair") or [ln.get("net")]):
            lanes_[n.split("/")[-1]] = ln["name"]
    def per_lane(d):
        out = {}
        for n, c in (d or {}).items():
            out[lanes_.get(n.split("/")[-1], n)] = out.get(lanes_.get(n.split("/")[-1], n), 0) + c
        return out
    pl, plb = per_lane(g[2] if g else None), per_lane(gb[2] if gb else None)
    print("  s%d LANE GUARD already a rail's pour (E18; release item): %s total %s, batch %s; per lane: %s" % (
        s, "", g[1] if g else None, gb[1] if gb else None,
        " ".join("%s %d|%s" % (ln, c, plb.get(ln, 0)) for ln, c in sorted(set(pl.items()) | {(x, 0) for x in plb if x not in pl}))))
    print("  s%d pairgap runs: counted %s; F/B rule %s; uncovered (field) %s" % (
        s, "; ".join(pg_txt(w) for w in pg_runs(r["pgj"], "pairs")) or "none",
        "; ".join(pg_txt(w) for w in pg_runs(r["pgj"], "fb_long")) or "none",
        "; ".join(pg_txt(w) for w in pg_runs(r["pgj"], "pairs") if pg_field(w, r["pgj"])) or "none"))
    print("  s%d counted gate items with their causes (gateclass): %s" % (s, "; ".join("%s %s %s" % it for it in r["gitems"]) or "none"))
    print("  s%d IN4 jumpers NOT LAID, listed: seed %s; batch %s" % (s, sorted(n for n, (_, nl) in r["jump"].items() if nl),
                                                                    sorted(n for n, (_, nl) in r["jump_b"].items() if nl)))
    print("  s%d lane gate (gates): %s in pieces / unequal-via pair lanes; tune: %s; epaudit RULE (under the grid): %s; "
          "AIN3 joined %s; counted new vs batch %s; OSCin: out of the coupled pass in E21's data (no criterion)" % (
              s, r["lanegate"], r["tune"], ep_grid(r), r["ain3"], r["counted_new"]))
bad = [(a, n) for a, n, ok, _ in res if not ok]
if any(inc.values()):
    print("verdict: INCOMPLETE (--show; %d criteria would fail: %s)" % (len(bad), "; ".join("%s: %s" % b for b in bad)))
    sys.exit(2)
if not bad:
    print("verdict: PASS")
    sys.exit(0)
print("verdict: FAIL (%d criteria: %s) -> bisect by turning off that area's flags" % (len(bad), "; ".join("%s: %s" % b for b in bad)))
sys.exit(1)
