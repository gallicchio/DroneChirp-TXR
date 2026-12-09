#!/usr/bin/env python3
"""fold_stages.py DUMP.json IN_SLOW.json OUT_SLOW.json SOURCE --local NETS --plan NETS --rails NETS [--partial NETS]
   [--append NETS]
-- (Pod layout agent 15, 2026-12-08) one full-flow trial run's kept nets folded into a gen/rc3_slow.json, by the trial
point each was routed at: --local (DRONECHIRP_TRIAL_LOCAL: "stage": "local"), --plan (DRONECHIRP_TRIAL_PLAN: no
stage, after the file's own plan rows), --rails (the after-the-rails trial: "stage": "rails", after the file's own
rails rows).  Every net named is first taken out of the file (the run's DRONECHIRP_SLOW_SKIP), then put back from the
dump in the order given, when whole (or named in --partial: kept in pieces, as the trial left them, so what is laid
after it comes out as in the trial).  Prints what was left to the router.
--append NETS (Pod layout agent 16): nets whose rows stayed in the file during the run (not skipped) and that a trial
completed: the dump holds only the trial's own copper (planned items are not "routed"), so it is added after the
file's rows for that net, which keep their stage; a plan-stage net so completed moves after the --plan nets (in the
trial its rows were laid first, its completion after them: no copper of the --plan nets crosses either); such a net is
not named in --local/--plan/--rails."""
import json, sys
a = sys.argv[1:]
opt = {}
for k in ("--local", "--plan", "--rails", "--partial", "--append"):
    if k in a:
        i = a.index(k); opt[k] = [n for n in a[i + 1].split(",") if n]; del a[i:i + 2]
dump_p, src, dst, source = a
dump = json.load(open(dump_p)); d = json.load(open(src))
named = set(opt.get("--local", []) + opt.get("--plan", []) + opt.get("--rails", []))
nets = [(n, v) for n, v in d["nets"].items() if n not in named]
partial = set(opt.get("--partial", []))
left = []
def take(names, stage):
    out = []
    for n in names:
        r = dump.get(n)
        if r and (r["whole"] or n in partial):
            rec = {"from": "%s (%s%s)" % (source, {"local": "before the chips' local nets", None: "on the plan before the "
                   "sense lines", "rails": "after the rails"}[stage], "" if r["whole"] else ", in pieces as the trial left them")}
            if stage:
                rec["stage"] = stage
            rec["rows"] = r["rows"]
            out.append((n, rec))
        else:
            left.append(n)
    return out
early = [(n, v) for n, v in nets if v.get("stage") == "early"]
local = [(n, v) for n, v in nets if v.get("stage") == "local"] + take(opt.get("--local", []), "local")
app = set(opt.get("--append", []))
plan = [(n, v) for n, v in nets if v.get("stage") is None and n not in app] + take(opt.get("--plan", []), None) + \
    [(n, v) for n, v in nets if v.get("stage") is None and n in app]   # (--append: after the trial's own plan nets)
rails = [(n, v) for n, v in nets if v.get("stage") == "rails"] + take(opt.get("--rails", []), "rails")
other = [(n, v) for n, v in nets if v.get("stage") not in ("early", "local", None, "rails")]
d["nets"] = dict(early + local + plan + rails + other)
for n in opt.get("--append", []):
    r = dump.get(n)
    if n not in d["nets"] or not r:
        left.append(n)
        continue
    if not r["whole"] and n not in partial:
        left.append(n)
        continue
    d["nets"][n]["rows"] = d["nets"][n]["rows"] + r["rows"]
    d["nets"][n]["from"] = d["nets"][n].get("from", "") + "; completed by %s" % source
json.dump(d, open(dst, "w"), indent=0)
print("fold_stages: %d nets, %d items -> %s; left to the router: %s" % (
    len(d["nets"]), sum(len(v["rows"]) for v in d["nets"].values()), dst, ", ".join(left) or "none"))
