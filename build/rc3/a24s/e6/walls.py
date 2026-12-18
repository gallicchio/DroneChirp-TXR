#!/usr/bin/env python3
"""walls.py LOG REPORT [PIECES_JSON]: for each net the route leaves in pieces (REPORT's "unrouted"; with PIECES_JSON,
KiCad's count instead), what walls its failed searches, from the log's STAMP lines after the first-pass snapshot:
other nets' router copper ("routed": what a negotiation can move), against hard walls (planned copper, pads,
keep-outs, holes) and its own copper.  A set of nets that wall one another with router copper is what the pod's
walled-set stage negotiates; a net walled mostly by hard copper no negotiation reaches."""
import collections, json, re, sys
log, rep = sys.argv[1], json.load(open(sys.argv[2]))
left = {n.split("/")[-1]: v for n, v in rep["unrouted"].items()}
if len(sys.argv) > 3:
    left = {n.split("/")[-1]: v for n, v in json.load(open(sys.argv[3]))["links"].items()}
after = False
st = collections.defaultdict(list)
for ln in open(log, errors="replace"):
    if "snapshot after the first pass" in ln:
        after = True
    m = re.match(r"\s+STAMP (\S+) \[\w+\] walled in \((\d+) steps\) from [^:]*: (.*)", ln)
    if m and after:
        st[m.group(1)].append(m.group(3))
tok = re.compile(r"(?:(F|B|In\d) )?([^,;()]+?)(?:\(([^)]*)\))? (\d+)(?:,|;|$)")
rows, mutual = [], []
for n in sorted(left):
    if not st.get(n):
        rows.append((n, None)); continue
    c = collections.Counter(); by = collections.Counter()
    for s in st[n]:
        for L, who, kind, k in tok.findall(s):
            who = re.sub(r"^(F|B|In\d) ", "", who.strip()); k = int(k)
            cat = "own" if who == "own" else "routed" if kind == "routed" else "hard"
            c[cat] += k
            if cat == "routed":
                by[who] += k
    rows.append((n, (c, by)))
    for w in by:
        if w in left and w != n:
            mutual.append((n, w))
nr = sum(1 for n, x in rows if x and x[0]["routed"] > x[0]["hard"])
print("%d nets in pieces; %d with STAMP lines after the first pass; %d walled more by other nets' router copper than by "
      "hard copper" % (len(rows), sum(1 for _, x in rows if x), nr))
for n, x in rows:
    if not x:
        print("  %-28s (no STAMP after the first pass)" % n[:28]); continue
    c, by = x
    t = sum(c.values()) or 1
    print("  %-28s routed %3.0f%%  hard %3.0f%%  own %3.0f%%  top routed: %s" % (
        n[:28], 100 * c["routed"] / t, 100 * c["hard"] / t, 100 * c["own"] / t,
        " ".join("%s:%d" % kv for kv in by.most_common(3))))
print("pairs in pieces walled by each other's router copper: %d %s" % (len(mutual), " ".join("%s<-%s" % p for p in mutual[:30])))
