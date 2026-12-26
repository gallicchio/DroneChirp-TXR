#!/usr/bin/env python3
"""try_places.py [resets] - run/places.py, its analysis, run/word_hold.py, loss_by_hand.py, tx_en.py and watch_silence.py against the bench build's whole top level in simulation
(gateware/tb/cosim.py), before a board sees them.  The beat log is left out: it needs two real oscillators."""
import glob
import io
import json
import os
import subprocess
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
GW = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
sys.path[:0] = [os.path.join(GW, "tb"), os.path.join(GW, "sw"), os.path.join(HERE, "..", "run")]
import cosim            # noqa: E402
import dctx             # noqa: E402
import bare_run         # noqa: E402
import places           # noqa: E402
import word_hold        # noqa: E402
import loss_by_hand     # noqa: E402
import watch_silence    # noqa: E402
import tx_en            # noqa: E402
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
dctx.LOCK_FILE = b.out + "/lock"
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
# the memory test: every mode.  The memories here take no damage; one bit turned on the way to the comparison must be found
bare_run.users_of_devmem = lambda: []
dctx.Regs = lambda: r


def hold(*args):
    sys.argv = ["word_hold.py", b.out + "/h.json"] + list(args)
    word_hold.main()
    return json.load(open(b.out + "/h.json"))


h = hold("8", "5")
bad += any(m["bad"] or m["slow"] or m["nolock"] or m["mark"] or m["shut"] for m in h.values())
h = hold("8", "reference")
ok = all(m["resets"] == m["mark"] == 8 and not (m["bad"] or m["slow"] or m["nolock"] or m["shut"]) for m in h.values())
# the mark follows the first of "reference lost" and a transmit MMCM's lost lock
ok = ok and all(x[0] < word_hold.NEVER and min(x[:2]) < x[3] < x[4] for m in h.values() for x in m["signs"])
print("ok   each lost reference leaves its mark, and the word after the reset takes it away" if ok else "FAIL lost references")
bad += not ok
read, planted = word_hold.raw_copy, []


def turned(regs, c, p, bank):
    w = read(regs, c, p, bank)
    if c == 2 and not planted:
        planted.append(1)
        w[20] ^= 0x4000
    return w


word_hold.raw_copy = turned
h = hold("8", "5")
ok = sum(len(m["bad"]) for m in h.values()) == 1
print("ok   one bit turned is found" if ok else "FAIL one bit turned is not found")
bad += not ok
word_hold.raw_copy = read


# one loss as dctx.py's user sees it
def command(cmd):
    old, sys.stdout = sys.stdout, io.StringIO()
    sys.argv = ["dctx.py", "--no-preflight"] + cmd.split()
    try:
        rc, more = dctx.main() or 0, ""
    except SystemExit as e:
        rc, more = (e.code if isinstance(e.code, int) else 1 if e.code else 0), "%s" % e
    finally:
        text, sys.stdout = sys.stdout.getvalue(), old
    b.sleep(0.02)
    return rc, text + more


dctx.open_design = lambda args=None: (r, lanes)
dctx.place_patterns = place
dctx.PLACES_FILE = b.out + "/loss.json"
loss_by_hand.run, loss_by_hand.time = command, b
bad += loss_by_hand.main()

# TX_EN at the TRIG pad
tx_en.time = b
sys.argv = ["tx_en.py", b.out + "/t.json", "6"]
bad += tx_en.main()


# dctx.py watch at work while clocks are taken away.  Here it is a thread, on the board a program; both speak to the same simulation
class Clock(object):
    """One simulated time for two programs: it goes on with each register that either of them reads or writes, and jumps ahead only while both sleep"""

    def __init__(self):
        self.turn, self.awake, self.wake = threading.Condition(), {threading.get_ident()}, {}

    def time(self):
        return b.time()

    def sleep(self, s):
        me, end = threading.get_ident(), b.time() + s
        with self.turn:
            self.awake.discard(me)
            self.wake[me] = end
            while b.time() < end:
                if not self.awake and end == min(self.wake.values()):
                    b.sleep(max(end - b.time(), 1e-9))
                else:
                    self.turn.wait(0.002)
            del self.wake[me]
            self.awake.add(me)
            self.turn.notify_all()

    def leave(self):
        with self.turn:
            self.awake.discard(threading.get_ident())
            self.turn.notify_all()

    def enter(self):
        with self.turn:
            self.awake.add(threading.get_ident())


clock = Clock()


class Watcher(object):
    def __init__(self, reload):
        files = [(os.path.basename(f), x) for f, x in watch_silence.FILES] if reload else None
        self.w, self.rc = dctx.Watch(r, lanes, log=watch_silence.LOG, reload=files), None
        self.t = threading.Thread(target=self.run)
        self.t.start()

    def run(self):
        clock.enter()
        try:
            self.rc = self.w.run()
        finally:
            clock.leave()

    def ended(self):
        return self.rc

    def end(self):
        self.w.stop = self.w.stop or "SIGTERM"
        clock.leave()
        self.t.join()
        clock.enter()
        return self.rc


dctx.time = watch_silence.time = clock
watch_silence.Watcher, watch_silence.LOG, watch_silence.FCLK = Watcher, b.out + "/watch.log", 125e6 / cosim.SCALE
sys.argv = ["watch_silence.py", b.out + "/w.json", "8"]
bad += watch_silence.main()
watch_silence.FILES = [(b.out + "/" + os.path.basename(f), x) for f, x in watch_silence.FILES]
sys.argv = ["watch_silence.py", b.out + "/w2.json", "4", "reload"]
bad += watch_silence.main()
one, hurt = watch_silence.one, []


def damage(regs, lns, w, ctl, away, tx_en):     # the second loss damages a checker's copy
    if len(hurt) == 1:
        regs.wr(dctx.PAT_ADDR, (15 & ~4) << 12 | 5)
        regs.wr(dctx.PAT_DATA, 0x12345)
    hurt.append(1)
    return one(regs, lns, w, ctl, away, tx_en)


watch_silence.one = damage
sys.argv = ["watch_silence.py", b.out + "/w3.json", "4"]
rc = watch_silence.main()
n = sum("GAVE UP after 1 try" in x for x in watch_silence.lines())
print("ok   a damaged pattern: the watcher gives up, all is written again" if not rc and n == 1 else "FAIL a damaged pattern")
bad += bool(rc or n != 1)
b.end()
print("ALL PASSED" if not bad else "%d FAILED" % bad)
sys.exit(bad != 0)
