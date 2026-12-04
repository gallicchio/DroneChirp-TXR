"""fold_trial.py DUMP.json SKIP PLAN AFTER SOURCE -- (Pod layout agent 13, 2026-12-02) fold one trial run's kept nets into
gen/rc3_slow.json in the order the run laid them, so the plan reproduces the trial's state: the early rows and the
unskipped plan rows as they are, then the PLAN trial's whole nets (no stage) in trial order, then the unskipped
after-the-rails rows, then the AFTER trial's whole nets ("stage": "rails") in trial order.  SKIP, PLAN and AFTER are
comma lists (the run's DRONECHIRP_SLOW_SKIP, _TRIAL_PLAN and _TRIAL); a skipped net not whole in the trial is dropped
(left to the router), but for FOLD_PARTIAL=NET,... (a plan-trial net's pieces, kept so that the rails, routed after
them, come out as in the trial: rt7 without them moved +2V5_CML and refused 22 after-the-rails items).  SOURCE names the run in each folded net's "from"."""
import json, os, sys
M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = os.path.join(M, "gen", "rc3_slow.json")
dump = json.load(open(sys.argv[1]))
skip, plan, after = [[n for n in a.split(",") if n] for a in sys.argv[2:5]]
src = sys.argv[5]
partial = [n for n in os.environ.get("FOLD_PARTIAL", "").split(",") if n]   # (kept as the trial left them, in pieces)
d = json.load(open(P))
nets = d["nets"]
early = [(n, v) for n, v in nets.items() if v.get("stage") == "early" and n not in skip]
mid = [(n, v) for n, v in nets.items() if v.get("stage") is None and n not in skip and n not in plan]
late = [(n, v) for n, v in nets.items() if v.get("stage") == "rails" and n not in skip and n not in after]
out, left = early + mid, []
for names, stage in ((plan, None), (after, "rails")):
    for n in names:
        r = dump.get(n)
        if r and (r["whole"] or n in partial):
            rec = {"from": src}
            if stage:
                rec["stage"] = stage
            rec["rows"] = r["rows"]
            out.append((n, rec))
        else:
            left.append(n)
    if stage is None:
        out += late
d["nets"] = dict(out)
json.dump(d, open(P, "w"), indent=0)
print("fold_trial: %d nets, %d items; left to the router: %s" % (len(d["nets"]), sum(len(v["rows"]) for v in d["nets"].values()),
      ", ".join(left) or "none"))
