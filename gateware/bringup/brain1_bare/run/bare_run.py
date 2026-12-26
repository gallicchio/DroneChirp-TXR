#!/usr/bin/env python3
"""bare_run.py - the test run of the DroneChirp-TXR gateware on a Brain-1 WITHOUT the pod (bench build dctx_bare.bit).
Runs on the board (Python 3.5, root), beside dctx.py and dctx_pattern.py.  It loads nothing itself and uses no I2C.

    python3 bare_run.py pre                 # reads only, before the load: supplies, FCLK0, who has /dev/mem open
    python3 bare_run.py run [--soak 300]    # all steps; result.json and a table; exit 0 when every limit is met
    python3 bare_run.py quiet               # transceivers held in reset, pads off
    python3 bare_run.py run --fake [--reversed]   # on a PC: the steps against a model of the board (--reversed: a wrong bit order)
"""
import argparse
import glob
import json
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(HERE, "..", "..", "..", "sw"))
import dctx  # noqa: E402
import dctx_pattern as dp  # noqa: E402

T_ID, T_CTL, T_PINS, T_PERIOD, T_INJ, T_TE, T_TH, T_GATES = 0x400, 0x404, 0x408, 0x40C, 0x410, 0x414, 0x418, 0x41C
T_H0, T_H1, T_HB, T_WINS, T_INJN = 0x420, 0x424, 0x428, 0x42C, 0x430
OE, ALERT_LOW, F9P, PPS_RUN, STATIC, L_PPS, L_REF, L_TRIG = 1, 2, 4, 8, 16, 32, 64, 128
BARE = (0x42415245, 0x42415232, 0x42415233, 0x42415234, 0x42415235, 0x42415236)      # the bench builds
T_AWAY, T_SIGNS = 0x46C, 0x470          # from "BAR4" on: how soon each sign of a lost clock came
T_SHUT, T_SHUTS = 0x480, 0x484          # from "BAR5" on: for how long the memories were shut by it, how often
T_FELL, T_MUTE, T_LOUD = 0x488, 0x48C, 0x490    # "BAR6": how soon TX_EN fell, for how long it was held, cycles driven high meanwhile
TX_ON_TRIG = 1 << 14                    # 0x404: the TRIG pad carries TX_EN; 0x408[17] reads the pad
SFP = ["S0 SDA1", "S1 RS1", "S2 TX_FAULT1", "S3 TX_DISABLE2", "S4 TX_DISABLE1", "S5 SDA2", "S6 SCL1", "S7 SCL2",
       "S8 MOD_ABS1", "S9 MOD_ABS2", "S10 LOS1", "S11 RS2", "S12 TX_FAULT2", "S13 LOS2"]
results = []
sleep = time.sleep


def note(step, ok, text, **data):
    """ok: True or False against a limit; None: a reading without a limit."""
    results.append({"step": step, "ok": ok, "text": text, "data": data})
    print("%-5s %-9s %s" % ("info" if ok is None else ("PASS" if ok else "FAIL"), step, text))
    sys.stdout.flush()
    return bool(ok)


# ------------------------------------------------------------------ before any access to the FPGA
def slcr():
    """FCLK0's divider, its gate and the level shifters, read only."""
    ctl, pll = dctx._devmem_read(dctx.SLCR + 0x170), dctx._devmem_read(dctx.SLCR + 0x108)
    d0, d1 = (ctl >> 8) & 0x3F, (ctl >> 20) & 0x3F
    f = dctx.PS_CLK_HZ * ((pll >> 12) & 0x7F) / float(max(1, d0) * max(1, d1)) if ((ctl >> 4) & 3) < 2 else 0.0
    return f, dctx._devmem_read(dctx.SLCR + 0x178) & 1, dctx._devmem_read(dctx.SLCR + 0x900) & 0xF


def prog_done():
    for p in glob.glob("/sys/devices/soc0/amba/f8007000.devcfg/prog_done") + glob.glob("/sys/devices/soc0/*/f8007000.devcfg/prog_done"):
        return open(p).read().strip()
    return "?"


def users_of_devmem():
    out = []
    for p in glob.glob("/proc/[0-9]*"):
        pid = p.split("/")[-1]
        if pid == str(os.getpid()):
            continue
        try:
            links = [os.readlink(f) for f in glob.glob(p + "/fd/*")]
            maps = open(p + "/maps").read()
            if "/dev/mem" in links or "/dev/mem" in maps:
                out.append("%s %s" % (pid, open(p + "/cmdline").read().replace("\0", " ").strip()))
        except (OSError, IOError):
            pass
    return out


def pre(args):
    import subprocess
    try:                                    # -j only prints; never -s or -w
        vio = subprocess.check_output(["smartvio", "-j", "/dev/i2c-1"]).decode()
        v = json.loads(vio)
        note("pre", v["vio"][1] == 330, "smartvio: vio %s, port B %s; bank 34 needs 330" % (v["vio"], (v["port"][1] or {}).get("product_model")))
    except Exception as e:
        note("pre", False, "smartvio -j not readable: %s" % e)
    f, gated, lvl = slcr()
    note("pre", abs(f - 125e6) < 1e5 and not gated, "FCLK0 %.3f MHz, %s" % (f / 1e6, "STOPPED" if gated else "running"))
    u = users_of_devmem()
    note("pre", not u, "other programs with /dev/mem open: %s" % (u or "none"))
    note("pre", None, "FPGA configured: %s; level shifters 0x%x; load %s" % (prog_done(), lvl, open("/proc/loadavg").read().strip()))


# ------------------------------------------------------------------ steps
def step_ident(r, lanes):
    r.check_id()
    if r.rd(T_ID) not in BARE:
        raise SystemExit("this is not the bench build (0x400 reads 0x%08x): stop" % r.rd(T_ID))
    info = r.rd(dctx.INFO)
    note("ident", (info & 0xFFFF) == 3750 and info >> 24 in (2, 3), "INFO 0x%08x: version %d, 3.75 Gb/s" % (info, info >> 24))
    rnd, bad = random.Random(1), 0
    old = r.rd(T_PERIOD)
    for _ in range(2000):
        v = rnd.getrandbits(32)
        r.wr(T_PERIOD, v)
        bad += r.rd(T_PERIOD) != v
    r.wr(T_PERIOD, old)
    note("ident", bad == 0, "2000 random words written and read back: %d wrong (limit 0)" % bad)


def step_pins(r, lanes, first=None):
    v = r.rd(T_PINS) & 0x3FFF
    if first is None:
        note("pins", not v & 0x300, "SFP lines 0x%04x: %s; both MOD_ABS low = both cables seen"
             % (v, " ".join("%s=%d" % (n.split()[1], (v >> i) & 1) for i, n in enumerate(SFP))), level=v)
    else:
        note("pins", v == first, "SFP lines after all steps 0x%04x (before: 0x%04x)" % (v, first), level=v)
    return v


def step_clocks(r, lanes):
    st = r.rd(dctx.STATUS)
    note("clocks", (st & 0x307) == 0x305, "STATUS 0x%03x: PLL0, both TX MMCMs and the P2C stand-in locked, reference not lost" % st)
    sleep(1.2)
    f = [r.freq(o) for o in (dctx.FREQ_TX0, dctx.FREQ_TX1, dctx.FREQ_RX0, dctx.FREQ_RX1, dctx.FREQ_P2C)]
    ppm = (f[0] / 187.5e6 - 1) * 1e6
    note("clocks", abs(ppm) < 100, "TXUSRCLK %.4f MHz, %+.1f ppm against FCLK0 (limit 100; the bench design read 187.495, -26)" % (f[0] / 1e6, ppm), hz=f)
    note("clocks", abs(f[0] - f[1]) <= 5 and abs(f[0] / f[4] - 1.6) < 1e-6,
         "lane 1 / lane 0 differ %.1f Hz (limit 5); TXUSRCLK / P2C = %.7f (by design 1.6 here)" % (f[1] - f[0], f[0] / f[4]))
    return f[4] / 125e6             # P2C cycles in one FCLK0 cycle


def phase(r):
    """How far apart the two transmit word clocks are, 0 to 0.5 of a period (sign not seen)."""
    w = r.rd(T_WINS)
    t0 = time.time()
    while (r.rd(T_WINS) - w) & 0xFFFFFFFF < 2 and time.time() - t0 < 2:
        sleep(0.01)
    n = float(1 << 23)
    a, b, c = r.rd(T_H0) / n, r.rd(T_H1) / n, r.rd(T_HB) / n
    return min(a, b) - c, a, b


def step_resets(r, lanes, n=30):
    ok, worst, ph = 0, 0.0, []
    for _ in range(n):
        t0 = time.time()
        ok += dctx.soft_reset(r, lanes)
        worst = max(worst, time.time() - t0)
        ph.append(phase(r)[0])
    note("resets", ok == n, "%d of %d resets of both lanes finished, longest %.2f s" % (ok, n, worst))
    hist = {}
    for p in ph:
        k = "%.2f" % (round(p * 50) / 50.0)
        hist[k] = hist.get(k, 0) + 1
    note("resets", None, "word clocks of the two lanes apart by (periods of 5.33 ns, times seen): %s; one value only would mean that "
         "the lanes start alike" % ", ".join("%s x%d" % (k, hist[k]) for k in sorted(hist)), phase=ph)


def lock_all(r, lanes, t=0.5):
    for l in lanes:
        l.lb_relock()
    return all(l.wait_lock(t) for l in lanes)


def count(r, lanes, seconds):
    for l in lanes:
        l.lb_clear()
    sleep(seconds)
    return [l.lb() for l in lanes]


def loop_check(r, lanes, step, what, seconds, limit=True):
    ok = lock_all(r, lanes)
    c = count(r, lanes, seconds)
    good = ok and all(x["locked"] and not x["unlocked_since_clear"] and x["err_bits"] == 0 and x["words"] > 0 for x in c)
    return note(step, good if limit else None, "%s, %g s: %s" % (what, seconds, "; ".join(
        "lane %d %s, %.2e bits, %d wrong" % (l.n, x["state"], x["words"] * 20.0, x["err_bits"]) for l, x in zip(lanes, c))), lb=c)


def set_loop(r, lanes, mode):
    for l in lanes:
        l.gt(loopback=dctx.LOOPBACK[mode])
    sleep(0.05)
    return dctx.soft_reset(r, lanes)


def step_loopback(r, lanes):
    note("pma", set_loop(r, lanes, "pma"), "near-end PMA loopback set, resets done")
    if not loop_check(r, lanes, "pma", "own checkers, swing 253 mVppd", 10):
        for l in lanes:
            l.gt(txdiffctrl=8)
        loop_check(r, lanes, "pma-743", "the same at 743 mVppd", 5)


def step_inject(r, lanes, n=1000):
    for l in lanes:
        l.lb_clear()
    sleep(0.01)
    for i in range(n):
        r.wr(T_INJ, 3 if i < n // 2 else 1)
    sleep(0.05)
    c = [l.lb() for l in lanes]
    note("inject", [x["err_bits"] for x in c] == [n, n // 2] and [x["err_words"] for x in c] == [n, n // 2] and all(x["locked"] for x in c),
         "wrong bits sent %d and %d; counted %d and %d in %d and %d words; lock kept: %s (limit: exact)"
         % (n, n // 2, c[0]["err_bits"], c[1]["err_bits"], c[0]["err_words"], c[1]["err_words"], all(x["locked"] for x in c)))


def runs_pattern():
    """PRBS with 187 equal bits (10 MHz's half period at 3.75 Gb/s) six times, ones and zeros in turn."""
    b = list(dp.prbs15_bits(0x2A5C))
    for k in range(6):
        b[1000 * k:1000 * k + 187] = ("1" if k & 1 else "0") * 187
    return "".join(b)


def step_patterns(r, lanes, switches=100):
    for f, p in (("pattern_A.txt", 0), ("pattern_B.txt", 1)):
        dctx.load_pattern(r, p, dp.read_pattern(os.path.join(HERE, f)))
    loop_check(r, lanes, "patterns", "A on lane 0, B on lane 1", 3)
    s = dctx.pat_setting(r)
    good = 0
    rnd = random.Random(2)
    for i in range(switches):
        ok = dctx.set_pattern_ctrl(r, s["bank0"] ^ (i & 1), s["bank1"] ^ ((i >> 1) & 1), 0)
        sleep(rnd.random() * 0.002)
        good += ok and all(l.wait_lock(0.2) for l in lanes) and all(l.tx_stat()["setting"] == r.rd(dctx.PAT_CTRL) & 7 for l in lanes)
    note("patterns", good == switches, "%d of %d bank switches applied and found again by both checkers" % (good, switches))
    dctx.set_pattern_ctrl(r, s["bank0"], s["bank1"], 1)
    loop_check(r, lanes, "patterns", "lane 1 shares lane 0's pattern", 2)
    lb = os.path.join(HERE, "pattern_lb_6000.txt")
    if os.path.exists(lb):
        dctx.load_pattern(r, 0, dp.read_pattern(lb))
        loop_check(r, lanes, "longruns", "10-250 MHz pattern (430 edges in 6000 bits, runs to 59), clock recovery not held", 10, limit=False)
    dctx.load_pattern(r, 0, runs_pattern())
    loop_check(r, lanes, "longruns", "PRBS with six runs of 187 bits", 10, limit=False)
    dctx.load_pattern(r, 0, dp.prbs15_bits(0x7FFF))
    dctx.load_pattern(r, 1, dp.prbs15_bits(0x1234))
    s = dctx.pat_setting(r)
    dctx.set_pattern_ctrl(r, s["bank0"], s["bank1"], 0)
    note("patterns", lock_all(r, lanes), "back on the two PRBS")


def step_eye(r, lanes, prescale=4):
    for l in lanes:
        l.lb_clear()
    for l in lanes:
        ctl = dctx.es_setup(l)
        row, col = [], []
        for h in range(-32, 33):
            e = dctx.es_point(l, ctl, h, 0, prescale, 1.0)
            row.append(-1 if e is None or e[1] == 0 else e[0])
        for v in range(-120, 121, 10):
            e = dctx.es_point(l, ctl, 0, v, prescale, 1.0)
            col.append(-1 if e is None or e[1] == 0 else e[0])
        l.drp_write(dctx.DRP_ES_HORZ, 0)
        l.drp_write(dctx.DRP_ES_PRESCALE_VERT, 0)
        w = 0
        if row[32] == 0:
            a = b = 32
            while a > 0 and row[a - 1] == 0:
                a -= 1
            while b < 64 and row[b + 1] == 0:
                b += 1
            w = b - a
        note("eye", row[32] == 0 and w >= 26 and -1 not in row + col,
             "lane %d: %.2f UI open at the centre line (limit 0.40; the bench design had 0.62 to 0.69 over 1 m of cable), "
             "%d of 25 heights clean, %d points failed" % (l.n, w / 64.0, col.count(0), (row + col).count(-1)), row=row, col=col)
    c = [l.lb() for l in lanes]
    note("eye", all(x["err_bits"] == 0 and x["locked"] for x in c), "data went on without error during the scans (%.1e bits)" % (c[0]["words"] * 20.0))


def step_lines(r, lanes, pins):
    io = dctx.io_ctrl_update
    r.wr(dctx.CTRL, 3)
    sleep(0.05)
    io(r, 3, dctx.IO_TX_EN)
    sleep(0.01)
    held = r.rd(dctx.STATUS) & 0x18
    io(r, 3, 3)
    sleep(0.01)
    forced = r.rd(dctx.STATUS) & 0x10
    io(r, 3, dctx.IO_TX_EN)
    r.wr(dctx.CTRL, 0)
    dctx.soft_reset(r, lanes)
    sleep(0.05)
    on = r.rd(dctx.STATUS) & 0x18
    io(r, dctx.IO_RX_SEL | dctx.IO_GNSS_EN, dctx.IO_RX_SEL | dctx.IO_GNSS_EN)
    kept = r.rd(dctx.IO_CTRL)
    still = r.rd(T_PINS) & 0x3FFF
    io(r, 3 | dctx.IO_RX_SEL | dctx.IO_GNSS_EN, 0)
    note("lines", held == 0 and forced == 0x10 and on == 0x18 and kept == 0x30001 and still == pins,
         "TX_EN inside: refused in reset (0x%x), forced (0x%x), granted when ready (0x%x); IO_CTRL 0x%x; SFP pins unmoved" % (held, forced, on, kept))
    ctl = r.rd(T_CTL)
    r.wr(dctx.IO_CTRL, dctx.IO_ALERT_CLR)
    n0, s0 = r.rd(dctx.ALERT_COUNT), r.rd(dctx.STATUS) & 0x60
    for _ in range(5):
        r.wr(T_CTL, ctl | ALERT_LOW)
        sleep(0.001)
        r.wr(T_CTL, ctl)
        sleep(0.001)
    n1, s1 = r.rd(dctx.ALERT_COUNT), r.rd(dctx.STATUS) & 0x60
    r.wr(dctx.IO_CTRL, dctx.IO_ALERT_CLR)
    note("lines", n1 - n0 == 5 and s0 == 0x20 and s1 == 0x60 and r.rd(dctx.STATUS) & 0x60 == 0x20, "ALERT_N low five times: counted %d, flag set and cleared" % (n1 - n0))


def step_pads(r, lanes):
    ok = True
    for v in (0, 1, 2, 4, 7, 0):
        r.wr(T_CTL, OE | STATIC | (L_PPS if v & 1 else 0) | (L_REF if v & 2 else 0) | (L_TRIG if v & 4 else 0))
        sleep(0.005)
        p = r.rd(T_PINS)
        got = (r.rd(dctx.PPS_STAT) & 1) | (2 if p & 0x10000 else 0) | (4 if p & 0x20000 else 0)
        ok = ok and got == v
    if not ok:
        r.wr(T_CTL, 0)
    return note("pads", ok, "S14, S15, S16 follow what is written to them: nothing else is on them" if ok else
                "S14..S16 do NOT follow: something holds them. Pads off again; the PPS, REF and TRIG steps are left out")


def step_ref_trig(r, lanes):
    r.wr(T_PERIOD, 125000000)
    r.wr(T_CTL, OE | PPS_RUN)
    for src, width, inv, frac in ((1, 32, 0, 32 / 300.0), (1, 100, 0, 100 / 300.0), (1, 32, 1, 1 - 32 / 300.0)):
        r.wr(dctx.TRIG_CTRL, src | (inv << 5) | (width << 16))
        g = r.rd(T_GATES)
        t0 = time.time()
        while (r.rd(T_GATES) - g) & 0xFFFFFFFF < 2 and time.time() - t0 < 3:
            sleep(0.02)
        n, h = r.rd(T_TE), r.rd(T_TH) / float(1 << 26)
        want = r.rd(dctx.FREQ_TX0) / 300.0          # counted now: a gate that a reset of an earlier step fell into reads low
        note("trig", abs(n - want) <= 2 and abs(h - frac) < 0.003, "TRIG OUT at the pattern start, %d words%s: %d edges a gate (%.1f +-2), high %.4f (%.4f +-0.003)"
             % (width, " inverted" if inv else "", n, want, h, frac))
    r.wr(dctx.TRIG_CTRL, 0x00200001)
    n = r.rd(dctx.FREQ_REFMON)
    note("ref", abs(n - (1 << 26)) <= 1, "REF counter: %d edges of FCLK0's own 125 MHz in a gate (67108864 +-1)" % n)


def step_pps(r, lanes, ratio, edges=6):
    r.wr(dctx.PPS_CTRL, 0x100)
    sleep(0.01)
    last, d, refs, words = None, [], [], []
    t0 = time.time()
    while len(d) < edges and time.time() - t0 < edges + 6:
        v = dctx.pps_read(r)
        if v["seq"] and (last is None or v["seq"] != last["seq"]):
            sleep(0.01)                     # the transmit side's capture follows by some words
            v = dctx.pps_read(r)
            if last is not None:
                d.append(v["delta"])
                refs.append(r.rd(dctx.PPS_REFMON))
                # the capture leaves the tagger's clock at a whole cycle, so the tag's eighth is left out here
                whole = (v["tag"] >> 3) - (last["tag"] >> 3)
                words += [((v["tx%d" % n]["count"] - last["tx%d" % n]["count"]) & 0xFFFFFFFF) - whole * 1.6 for n in range(2)]
            last = v
        sleep(0.05)
    if len(d) < edges:
        return note("pps", False, "only %d intervals of the 1 Hz PPS seen" % len(d))
    # the two oscillators wander against each other by 1 ppm from second to second (lanes_and_clocks.py: the tags follow the
    # beat of the clocks to 0.3 eighths), so the words sent between the same edges, below, are the test and not this
    want = ratio * 125e6 * 8
    note("pps", max(abs(x - want) for x in d) < 4700,
         "1 Hz: %d intervals, %d to %d eighths; clocks said %.0f before (limit 4700: 5 ppm, the oscillators' wander); spread %d" % (len(d), min(d), max(d), want, max(d) - min(d)), delta=d)
    note("pps", max(abs(x) for x in words) <= 1.05, "words sent between edges against the tags' whole cycles: at most %.2f words apart (limit 1.05)" % max(abs(x) for x in words))
    note("ref", all(abs(x - 125000000) <= 2 for x in refs[1:]), "REF edges between PPS edges: %s (125000000 +-2)" % sorted(set(refs[1:])))


def step_iserdes(r, lanes, ratio, n=4000):
    """The PPS every 2 ms from the other oscillator: its edge walks through the eight samples.  If the ISERDES's bit order
    were reversed the tagger would put nearly every edge at eighth 0."""
    period = min(range(250000, 250400), key=lambda p: abs((p * ratio * 8 / 8.0) % 1.0 - 0.381966))
    r.wr(T_PERIOD, period)
    sleep(0.02)
    r.wr(dctx.PPS_CTRL, 0x100)
    got, seq0 = {}, -1
    t0 = time.time()
    while len(got) < n and time.time() - t0 < 30 + n * 0.006:
        s = r.rd(dctx.PPS_SEQ)
        if s == seq0 or s == 0:
            continue
        lo, hi = r.rd(dctx.PPS_TAG_LO), r.rd(dctx.PPS_TAG_HI)
        if r.rd(dctx.PPS_SEQ) == s:
            got[s] = lo | (hi << 32)
            seq0 = s
    r.wr(T_PERIOD, 125000000)
    if len(got) < n:
        return note("iserdes", False, "only %d edges read" % len(got))
    ks = sorted(got)
    hist = [0] * 8
    for k in ks:
        hist[got[k] & 7] += 1
    # an edge against the middle of its two neighbours, 2 ms away: 0.71 eighths rms by the steps alone; the oscillators' wander
    # adds little in so short a time (it is 4 eighths in 64 ms); a slip or a wrong bit order adds whole eighths
    c = [got[k - 1] - 2 * got[k] + got[k + 1] for k in ks if k - 1 in got and k + 1 in got]
    rms = (sum(x * x for x in c) / float(max(1, len(c)))) ** 0.5
    worst = max([abs(x) for x in c] or [99])
    share = [h / float(len(ks)) for h in hist]
    note("iserdes", min(share) > 0.06 and max(share) < 0.19 and len(c) > n // 2 and rms < 0.85 and worst <= 4,
         "%d edges: shares of the eighths %s (each 0.06 to 0.19); each against its two neighbours: %.2f eighths rms (limit 0.85, ideal 0.71), at most %d (limit 4)"
         % (len(ks), " ".join("%.3f" % x for x in share), rms, worst), hist=hist)
    note("iserdes", None, "widths of the eight samples from those shares: %s ps (ideal 1067, +-%d by counting)"
         % (" ".join("%.0f" % (x * 8533.3) for x in share), int(8533.3 * (0.11 / len(ks)) ** 0.5)))


def quiet(r):
    r.wr(T_CTL, 0)
    r.wr(dctx.IO_CTRL, 0)
    for b in dctx.LANE_BASE:
        r.wr(b, 0x1800)                     # lowest swing, no loopback, the design's polarity
    r.wr(dctx.CTRL, 3)                      # transceivers stay in reset


def run(args):
    if args.fake:
        import fake_board
        r = fake_board.Board(reverse=args.reversed)
        globals()["sleep"] = dctx.time.sleep = fake_board.sleep
        dctx.time.time = time.time = fake_board.now
    else:
        f, gated, lvl = slcr()
        if prog_done() != "1" or gated or lvl != 0xF or abs(f - 125e6) > 1e5:
            raise SystemExit("not safe to read the FPGA: prog_done %s, FCLK0 %.3f MHz, gated %d, level shifters 0x%x" % (prog_done(), f / 1e6, gated, lvl))
        r = dctx.Regs()
    lanes = [dctx.Lane(r, 0), dctx.Lane(r, 1)]
    t0 = time.time()
    step_ident(r, lanes)
    try:
        pins = step_pins(r, lanes)
        dctx.soft_reset(r, lanes)
        sleep(0.2)
        ratio = step_clocks(r, lanes)
        step_loopback(r, lanes)
        step_inject(r, lanes)
        step_resets(r, lanes)
        step_patterns(r, lanes)
        step_eye(r, lanes)
        step_lines(r, lanes, pins)
        lock_all(r, lanes)
        if step_pads(r, lanes):
            step_ref_trig(r, lanes)
            step_pps(r, lanes, ratio)
            step_iserdes(r, lanes, ratio)
        if args.soak:
            loop_check(r, lanes, "soak", "both PRBS, PPS, REF and TRIG running", args.soak)
        note("pcs", None, "near-end PCS loopback set, resets done: %s" % set_loop(r, lanes, "pcs"))
        loop_check(r, lanes, "pcs", "PCS loopback (UG482 asks for RXCDRHOLD or RXOUTCLKPCS in this mode and the design has neither, so it may fail)", 2, limit=False)
        step_pins(r, lanes, first=pins)
        if r.rd(T_ID) in BARE[3:]:
            note("mark", not r.rd(dctx.STATUS) & (dctx.ST_REF_AWAY | dctx.ST_LOST), "the reference never went away in this run, and `reference lost` was never noted")
    finally:
        quiet(r)
        n = [x["ok"] for x in results]
        print("%d passed, %d failed, %d readings without a limit; %.0f s; transceivers in reset, pads off" % (n.count(True), n.count(False), n.count(None), time.time() - t0))
        json.dump(results, open(os.path.join(HERE, "result.json"), "w"), indent=1)
    return 0 if n.count(False) == 0 else 1


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("what", choices=["pre", "run", "quiet"])
    a.add_argument("--soak", type=float, default=300)
    a.add_argument("--fake", action="store_true")
    a.add_argument("--reversed", action="store_true")
    args = a.parse_args()
    if args.what == "pre":
        pre(args)
        return 0 if all(x["ok"] is not False for x in results) else 1
    if args.what == "quiet":
        r = dctx.Regs()
        r.check_id()
        quiet(r)
        return 0
    return run(args)


if __name__ == "__main__":
    sys.exit(main())
