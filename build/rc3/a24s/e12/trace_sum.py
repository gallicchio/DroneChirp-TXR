"""trace_sum.py LOG (E12/E13, agent 23f; reads only): the E12TRACE lines (trace_u712.patch) summed per site:
U712.6 / C737.1 (board x < 40) and U812.6 / C837.1 (x > 40): what was added and taken out, by which calls, and what is left."""
import sys, re, collections
L = [l.rstrip("\n") for l in open(sys.argv[1], errors="replace") if l.startswith("E12TRACE ")]
live = collections.OrderedDict(); ev = collections.defaultdict(list)
for l in L:
    m = re.match(r"E12TRACE (add|kill) (\S+) (.*?) <- (.*)$", l)
    if not m:
        continue
    what, net, seg, st = m.groups()
    nums = [float(v) for v in re.findall(r"-?\d+\.\d+|-?\d+", seg)]
    x = nums[1] if seg.startswith("('via'") else nums[1]
    site = "U712.6/C737.1" if x < 40 else "U812.6/C837.1"
    frames = st.split(" < ")
    caller = " < ".join(f for f in frames if not f.startswith("routing.py"))[:120] or frames[0]
    ev[site].append((what, seg, caller))
    if what == "add":
        live[seg] = (site, caller)
    else:
        live.pop(seg, None)
print("E12TRACE lines: %d" % len(L))
for site in ("U712.6/C737.1", "U812.6/C837.1"):
    e = ev.get(site, [])
    na = sum(1 for w, _, _ in e if w == "add"); nk = len(e) - na
    print("== %s: %d added, %d taken out" % (site, na, nk))
    by = collections.Counter((w, c) for w, _, c in e)
    for (w, c), k in sorted(by.items(), key=lambda t: (t[0][0], -t[1])):
        print("   %-4s x%-3d by %s" % (w, k, c))
    left = [(s, c) for s, (si, c) in live.items() if si == site]
    print("   left at the end: %d" % len(left))
    for s, c in left:
        print("     %s  (by %s)" % (s[:90], c[:80]))
