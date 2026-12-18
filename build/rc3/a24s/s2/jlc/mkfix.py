"""mkfix.py SRC START.json SEQ.json (S2(c)): the fixed query sequence and its start cache, from a copy of the cache."""
import json, random, sys
src = json.load(open(sys.argv[1]))
mx = max(v.get("fetched_epoch") or 0 for v in src.values() if isinstance(v, dict))
fresh = sorted(k for k, v in src.items() if k.startswith("s:5:C") and (v.get("fetched_epoch") or 0) > mx - 20 * 3600
               and v.get("list") is not None)
hits, misses = fresh[:20], fresh[20:40]
xs = sorted(k for k, v in src.items() if k.startswith("x:slim:") and v.get("list") is not None)[:5]
rng = random.Random(20261218)
others = rng.sample(sorted(set(src) - set(fresh[:40]) - set(xs)), 300)
start = {k: src[k] for k in hits + others}
seq = [dict(fn="search", kw=k.split(":", 2)[2], ps=5, refresh=False) for k in hits + misses]
seq += [dict(fn="search", kw=k.split(":", 2)[2], ps=5, refresh=True) for k in hits[:10]]
codes = [k.split(":", 2)[2] for k in hits if any((it.get("componentCode") or "").upper() == k.split(":", 2)[2].upper()
                                               for it in src[k]["list"])][:5]
seq += [dict(fn="by_code", kw=c, refresh=False) for c in codes]
for k in xs:
    body = json.loads(k[len("x:slim:"):])
    kw = body.pop("keyword"); ps = body.pop("pageSize"); pg = body.pop("currentPage")
    seq.append(dict(fn="search_ex", kw=kw, refresh=False, kw_args=dict(page_size=ps, page=pg, **body)))
rng.shuffle(seq)
json.dump(start, open(sys.argv[2], "w"), separators=(",", ":"), sort_keys=True)
json.dump(seq, open(sys.argv[3], "w"), indent=0)
n = {f: sum(1 for q in seq if q["fn"] == f) for f in ("search", "by_code", "search_ex")}
print("start cache %d entries; sequence %d queries %s: %d hits, %d misses, %d refreshes, %d by_code, %d search_ex misses"
      % (len(start), len(seq), n, len(hits), len(misses), 10, len(codes), len(xs)))
