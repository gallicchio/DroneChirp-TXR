#!/usr/bin/env python3
"""try_places.py [resets] - run/places.py, its analysis and run/word_hold.py against the bench build's whole top level in simulation
(gateware/tb/cosim.py), before a board sees them.  The beat log is left out: it needs two real oscillators."""
import glob
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GW = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(GW, "tb"), os.path.join(GW, "sw"), os.path.join(HERE, "..", "run")]
import cosim            # noqa: E402
import dctx             # noqa: E402
import bare_run         # noqa: E402
import places           # noqa: E402
import word_hold        # noqa: E402
import analyse_places   # noqa: E402

n = int(sys.argv[1]) if len(sys.argv) > 1 else 6
src = os.path.join(GW, "build", "turn", "bs_%d" % os.getpid())
subprocess.check_call([sys.executable, os.path.join(HERE, "..", "make_bare.py"), src, "five"])
b = cosim.Board([os.path.join(HERE, f) for f in ("stubs.v", "gtp_stub.v")] + sorted(glob.glob(src + "/*.v")), ["BARE"])
dctx.time = places.time = word_hold.time = b
places.sleep = b.sleep
dctx.METER_SLIPS = dctx.METER_SLIPS_MIN = 150
dctx.METER_PPM = 1000                   # FCLK0 in stubs.v is 950 ppm off, to make the measurements short
dctx.PLACES_FILE = b.out + "/places.json"
r = dctx.Regs(mmio=b)
r.check_id()
lanes = [dctx.Lane(r, 0), dctx.Lane(r, 1)]



order = [(0, 0), (1, 3), (2, 1), (3, 4), (4, 2), (0, 2), (2, 2), (4, 0)]
start, k = dctx.soft_reset, [0]


def soft_reset(*a, **kw):                       # another pair of places at every reset
    b.ask("p %x %x" % order[k[0] % len(order)])
    k[0] += 1
    return start(*a, **kw)


dctx.soft_reset = soft_reset
bad = 0
d = places.run(r, lanes, n, log=False)
with open(b.out + "/r.json", "w") as f:
    json.dump(d, f)
if os.environ.get("SHOW"):
    for x in d:
        print(x["turns"], x["bits"], x["word0"])
bad += analyse_places.main(b.out + "/r.json")
# four more, one or two of them with lane 1 a step off its place behind dctx.py's back: the analysis of all together must see it
place = dctx.place_patterns


def wrong(regs, lanes, restart=True):
    line = place(regs, lanes, restart)
    if k[0] % 3 == 0:
        p = dctx.dp.unpack(dctx.dp.pack(dctx.read_copy(regs, 1, 1, dctx.pat_setting(regs)["bank1"])))
        dctx.write_copies(regs, 1, dctx.pat_setting(regs)["bank1"], 13, dctx.dp.pack(dctx.dp.turn(p, 4)))
    return line


dctx.place_patterns = wrong
one = d
d = one + places.run(r, lanes, 4, log=False)
with open(b.out + "/r.json", "w") as f:
    json.dump(d, f)
if os.environ.get("SHOW"):
    for x in d:
        print(x["turns"], x["bits"], x["word0"])
seen = analyse_places.main(b.out + "/r.json")
print("ok   one step off is seen" if seen else "FAIL one step off is not seen")
bad += not seen
# the memory test: every mode, and a word damaged on purpose is found
bare_run.users_of_devmem = lambda: []
dctx.Regs = lambda: r
sys.argv = ["word_hold.py", b.out + "/h.json", "8"]
word_hold.main()
h = json.load(open(b.out + "/h.json"))
bad += any(m["bad"] or m["slow"] or m["nolock"] for m in h.values())
b.end()
print("ALL PASSED" if not bad else "%d FAILED" % bad)
sys.exit(bad != 0)
