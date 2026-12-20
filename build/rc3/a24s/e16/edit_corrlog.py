"""edit_corrlog.py RAILPLAN_PY (E16 v11b, pod agent 24, 2026-12-19; the coordinator's DECISIONS ~23:xx item 2): corridors_hold
logs one line per corridor per pass: held (its lines), or NOT HELD and why (the flag off, the rail plan off, no table, the
pass not listed, anchors moved past ANCHOR_TOL, lifted for its own route, its net whole).  Logging only.  Writes .new."""
import sys
p = sys.argv[1]
s = open(p).read()

def rep(old, new):
    global s
    assert s.count(old) == 1, (old[:90], s.count(old))
    s = s.replace(old, new)

rep('''_corr_cells = {}                                   # a held line -> its grid cells (to lift it alone)
''', '''_corr_cells = {}                                   # a held line -> its grid cells (to lift it alone)
# (E16 v11b, the coordinator's DECISIONS ~23:xx: a check that can measure nothing must say so) the table's entries that are
# not held at all this run, with why (the flag off, the rail plan off, anchors moved): corridors_hold names them each pass
_corr_not = []
''')
rep('''    _corr = []
    if not (ON and CORRIDORS and os.path.exists(CORRIDOR_FILE)):
        return _corr
    tab = json.load(open(CORRIDOR_FILE))
''', '''    _corr = []
    if not (ON and CORRIDORS and os.path.exists(CORRIDOR_FILE)):
        why = ("no corridor table at %s" % CORRIDOR_FILE if not os.path.exists(CORRIDOR_FILE) else
               "the flag is off (DRONECHIRP_TIMING_CORRIDORS=0)" if not CORRIDORS else
               "the rail plan is off (DRONECHIRP_RAILS_PLANNED=0)")
        try:                                     # (v11b) the names only, for corridors_hold's lines; nothing is laid
            tab = json.load(open(CORRIDOR_FILE)) if os.path.exists(CORRIDOR_FILE) else {}
            names = [("CROSSING" if k == "crossings" else "CORRIDOR", c_.get("name", "?"))
                     for k in ("corridors", "crossings") for c_ in tab.get(k, [])]
        except Exception as e:
            names, why = [], why + " (the table does not read: %s)" % e
        _corr_not.extend((kind, name, why) for kind, name in names or [("CORRIDOR", "(any)")])
        return _corr
    tab = json.load(open(CORRIDOR_FILE))
''')
rep('''        if why:
            log("   TIMING CORRIDOR REFUSED %s: %s" % (c["name"], "; ".join(why[:4])))
            continue
''', '''        if why:
            log("   TIMING CORRIDOR REFUSED %s: %s" % (c["name"], "; ".join(why[:4])))
            _corr_not.append(("CROSSING" if c.get("reserve") else "CORRIDOR", c["name"],
                              "anchors moved past ANCHOR_TOL %.2f mm: %s" % (ANCHOR_TOL, "; ".join(why[:4]))))
            continue
''')
rep('''    held = []
    for c in corridors(pads, log):
        if pass_name not in c.get("passes", []):
            continue
        if c.get("lifted"):                      # (E16 v11) a crossing lifted for its net's route is not held again
            continue
        if c.get("base") and not any(R.unrouted(n_) for n_ in c["nets"] if n_ in R.by_net):
''', '''    held = []
    cs = corridors(pads, log)

    def kind_(c):
        return "RESERVE" if c.get("base") else "CROSSING" if c.get("reserve") else "CORRIDOR"
    for kind, name, why in _corr_not:            # (v11b) one line per corridor per pass: not held, and why
        log("copper: TIMING %s %s: NOT HELD for the %s pass: %s" % (kind, name, pass_name, why))
    for c in cs:
        if pass_name not in c.get("passes", []):
            log("copper: TIMING %s %s: NOT HELD for the %s pass: the pass is not listed (passes %s)" % (
                kind_(c), c["name"], pass_name, " ".join(c.get("passes", [])) or "none"))
            continue
        if c.get("lifted"):                      # (E16 v11) a crossing lifted for its net's route is not held again
            log("copper: TIMING %s %s: NOT HELD for the %s pass: lifted already (%s)" % (
                kind_(c), c["name"], pass_name, "; ".join(c["lifted"])))
            continue
        if c.get("base") and not any(R.unrouted(n_) for n_ in c["nets"] if n_ in R.by_net):
''')
rep('''            log("copper: LOCAL PLAN: %s not held for the %s pass: its net is whole already (lifted)" % (c["name"],
                                                                                                    pass_name))
            continue
        c["held"][pass_name] = c["held"].get(pass_name, 0) + 1
        c.setdefault("n_hold", len(R.items))
''', '''            log("copper: LOCAL PLAN: %s not held for the %s pass: its net is whole already (lifted)" % (c["name"],
                                                                                                    pass_name))
            continue
        c["held"][pass_name] = c["held"].get(pass_name, 0) + 1
        c.setdefault("n_hold", len(R.items))
        n_l = sum(1 for l in c["lines"] if l["layer"] in ST.ROUTER)
        log("copper: TIMING %s %s: held for the %s pass (%d lines%s)" % (
            kind_(c), c["name"], pass_name, n_l, (", %d off the router's layers" % (len(c["lines"]) - n_l))
            if n_l < len(c["lines"]) else ""))
''')
open(p + ".new", "w").write(s)
print("ok")
