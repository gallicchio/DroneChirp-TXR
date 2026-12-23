"""judge.py (E22): each variant's first pass against e12 s6's, by README.md's rule."""
import json, os, re
H = os.path.dirname(os.path.abspath(__file__)); W = set(json.load(open(H + "/regressed59.json"))["whole_before"])
RAIL = re.compile(r"^(\+|GND$|ISNS|VIN|VBUS|HEAT\d)")
def read(p, full=False):
    if not os.path.exists(p): return None
    t = open(p, errors="replace").read()
    if not full and "DRONECHIRP_FIRST_ONLY: stopping after the first pass" not in t: return None
    m = re.search(r"router: (\d+) nets in (\d+) s; (\d+) in pieces before the repair", t)
    op = set(re.findall(r"^   FIRST PASS (\S+): from", t, re.M)); via = set()
    for x in re.findall(r"^\s+U\d+: (?:no fan-out|fan-out lines without a via) for (.*)", t, re.M): via |= set(re.findall(r"U\d+\.\w+", x))
    return dict(tried=int(m[1]), pieces=int(m[3]), sig=len({n for n in op if not RAIL.match(n)}), rec=sorted(W - op), novia=len(via))
R = {"control": read(H + "/../e12/camp/build/campaign/e12/s6/log.txt", True)}
for n in "abcde": R[n] = read(H + "/runs/%s/log.txt" % n)
for n, r in R.items():
    print("%-8s %s" % (n, "INCOMPLETE" if r is None else "tried %(tried)d, in pieces %(pieces)d, signal nets failing %(sig)d, no-via IC pins %(novia)d, recovered " % r + "%d of %d" % (len(r["rec"]), len(W))))
