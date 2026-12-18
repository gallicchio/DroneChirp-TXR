"""idtest.py VERSION_DIR START_CACHE SOURCE_CACHE SEQ.json OUT.json [EXTERNAL_AT]  (S2(c), agent 23f, 2026-12-18)

One run of a fixed query sequence against tools/jlc_api.py from VERSION_DIR, OFFLINE:
- the module is copied into a fresh run folder with START_CACHE as its jlc_cache.json;
- the network is cut (urllib.request.urlopen raises), and _post / _post_body are replaced by a server that answers
  from SOURCE_CACHE (a copy of the real cache), keyed as the module keys them;
- the clock is fake and deterministic (time.time, datetime.now, no sleeping), the same for every version;
- every _save is counted with the bytes it left on disk;
- with EXTERNAL_AT = k, after query k another "process" writes one extra entry into the disk cache (atomically), as a
  concurrent user of the cache would.
Writes OUT.json: each query's answer (sha1 of its JSON), the writes, and the final cache file's sha1 and size.  The
report is written by an atexit hook registered BEFORE the module is imported, so it runs after the module's own exit
flush (atexit is last-in, first-out)."""
import atexit, datetime as _dt, hashlib, json, os, shutil, sys, types, urllib.request

vdir, start, source, seqf, outf = sys.argv[1:6]
external_at = int(sys.argv[6]) if len(sys.argv) > 6 else -1
run = outf + ".run"
if os.path.isdir(run):
    shutil.rmtree(run)
os.makedirs(run)
shutil.copy2(os.path.join(vdir, "tools", "jlc_api.py"), os.path.join(run, "jlc_api.py"))
shutil.copy2(start, os.path.join(run, "jlc_cache.json"))
SRC = json.load(open(source))
SEQ = json.load(open(seqf))
writes, answers = [], []


def _report():
    p = os.path.join(run, "jlc_cache.json")
    data = open(p, "rb").read()
    json.dump(dict(version=vdir, answers=answers, writes=writes, n_writes=len(writes),
                   bytes_written=sum(w["bytes"] for w in writes),
                   final_sha1=hashlib.sha1(data).hexdigest(), final_bytes=len(data),
                   final_keys=len(json.loads(data))), open(outf, "w"), indent=1)


atexit.register(_report)                    # registered first: runs last, after jlc_api's own atexit flush


def _no_net(*a, **k):
    raise RuntimeError("network used in an offline test")


urllib.request.urlopen = _no_net
sys.path.insert(0, run)
import jlc_api as J                         # noqa: E402  (loads the run folder's cache)

CLOCK = [max(v.get("fetched_epoch") or 0 for v in SRC.values() if isinstance(v, dict)) + 3600.0]


def _now():
    CLOCK[0] += 1.0
    return CLOCK[0]


class _DT:
    @staticmethod
    def now():
        return _dt.datetime.fromtimestamp(CLOCK[0], _dt.timezone(_dt.timedelta(hours=-8)))


J.time = types.SimpleNamespace(time=_now, sleep=lambda s: None)
J.datetime = types.SimpleNamespace(datetime=_DT)


def _post(keyword, page_size):
    return SRC["s:%d:%s" % (page_size, keyword)]["list"]


def _post_body(body):
    e = SRC["x:slim:" + json.dumps(body, sort_keys=True)]
    return e["list"], e.get("total", 0)


J._post, J._post_body = _post, _post_body
_save0 = J._save


def _save_counted(c):
    _save0(c)
    writes.append(dict(after_query=len(answers), bytes=os.path.getsize(J.CACHE)))


J._save = _save_counted
for k, q in enumerate(SEQ):
    if q["fn"] == "search":
        r = J.search(q["kw"], page_size=q["ps"], refresh=q["refresh"])
    elif q["fn"] == "by_code":
        r = J.by_code(q["kw"], refresh=q["refresh"])
    else:
        r = J.search_ex(q["kw"], refresh=q["refresh"], **q["kw_args"])
    answers.append(dict(q=k, fn=q["fn"], kw=q["kw"], sha1=hashlib.sha1(json.dumps(r, sort_keys=True).encode()).hexdigest()))
    if k == external_at:                    # another process saves one entry meanwhile (atomic, as _save does)
        d = json.load(open(J.CACHE))
        d["s:5:EXTERNAL"] = {"list": [], "fetched": "2026-12-18T00:00:00-08:00", "fetched_epoch": CLOCK[0] + 0.5}
        tmp = J.CACHE + ".ext.tmp"
        json.dump(d, open(tmp, "w", encoding="utf-8"), separators=(",", ":"), sort_keys=True)
        os.replace(tmp, J.CACHE)
