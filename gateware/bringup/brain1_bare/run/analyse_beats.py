#!/usr/bin/env python3
"""analyse_beats.py clocks|lanes FILE.json - what lanes_and_clocks.py recorded, on the PC (numpy)."""
import json
import sys

import numpy as np

UI = 1000 / 3.75                    # ps
WORD = 20 * UI


def channels(log):
    a = np.array(log, dtype=np.int64)
    ch, t = a >> 29, a & 0x1FFFFFFF
    out = {}
    base = t[0]
    t = (t - base + (1 << 28)) % (1 << 29) - (1 << 28)          # one stretch is far shorter than the counter's 4.3 s
    for c in range(7):
        out[c] = clean(np.sort(t[ch == c]).astype(float)) if c < 6 else np.sort(t[ch == c]).astype(float)
    return out


def clean(t):
    """One entry a beat.  Both clocks have some ps of jitter and a cycle moves the phase by 0.24 ps, so the sample bounces for a
    few hundred cycles at each edge of the beat.  It bounces at the falling edge too, and there an entry is made now and then,
    half a beat off.  The rising edge makes one every time: follow the more frequent of the two, keep the first of each group."""
    if len(t) < 8:
        return t
    d = np.diff(t)
    per = np.median(d[d > 0.8 * np.percentile(d, 90)])
    best = None
    for s in range(min(6, len(t))):
        keep = [t[s]]
        for v in t[s + 1:]:
            x = (v - keep[-1]) / per
            n = round(x)
            if n >= 1 and abs(x - n) < 0.25:
                keep.append(v)
        if best is None or len(keep) > len(best):
            best = keep
    return np.array(best)


def off_line(x, y, n):
    """residuals of y(x) from a straight line in stretches of n points"""
    r = []
    for i in range(0, len(x) - n + 1, n):
        a, b = x[i:i + n], y[i:i + n]
        p = np.polyfit(a - a[0], b, 1)
        r.append(b - np.polyval(p, a - a[0]))
    return np.concatenate(r)


def clocks(runs):
    allr, tl, bl, sm = [], [], [], []
    ad = {}
    for n, run in enumerate(runs):
        c = channels(run["log"])
        T, P = c[0], c[6]                                       # beats of the 125 MHz; the PPS source's edges, FCLK0 cycles
        d = np.diff(T)
        k = np.concatenate([[0], np.cumsum(np.round(d / np.median(d)))])       # a beat that was missed still counts
        tags = {s: v for s, v in run["tags"]}
        i = np.array([s for s in sorted(tags) if s - 1 < len(P) and T[2] < P[s - 1] < T[-3]])
        v = np.array([tags[s] for s in i], dtype=float)
        p = P[i - 1]
        slip = np.interp(p, T, k)                               # cycles of 8 ns that the pod's clock has lost by then
        want = 7.5 * (p - slip)                                 # eighths of a P2C cycle by the beat alone
        r = v - want
        r -= np.median(r)
        allr.append(r)
        a = off_line(i, v, 32)
        b = off_line(i, want, 32)
        tl.append(a); bl.append(b)
        y = np.diff(k) / d * 1e6                                # ppm
        print("run %d: %d edges, %.3f s; pod's clock %.3f ppm slow, %.3f to %.3f; tag less beat: rms %.3f, at most %.2f eighths"
              % (n, len(i), (T[-1] - T[0]) * 8e-9, y.mean(), y.min(), y.max(), r.std(), abs(r).max()))
        ts = np.arange(T[1], T[-2], 12500.0)                    # every 100 us
        ph = -np.interp(ts, T, k) * 8e-9
        for m in (1, 10, 40, 160, 1000):
            if len(ph) > 3 * m:
                d = ph[2 * m:] - 2 * ph[m:-m] + ph[:-2 * m]
                ad.setdefault(m, []).append((d ** 2).mean() / (2 * (m * 1e-4) ** 2))
    r, a, b = np.concatenate(allr), np.concatenate(tl), np.concatenate(bl)
    print("ALL: %d edges. Tag less what the beat foretells: rms %.3f eighths, 99.9 %% within %.2f, at most %.2f (a perfect sampler: 0.289, 0.5)"
          % (len(r), r.std(), np.percentile(abs(r), 99.9), abs(r).max()))
    print("Off a straight line through 32 edges (64 ms): tags rms %.3f, at most %.2f; the beat alone rms %.3f, at most %.2f eighths; correlation %.4f"
          % (a.std(), abs(a).max(), b.std(), abs(b).max(), np.corrcoef(a, b)[0, 1]))
    print("tags less beat, both off their lines: rms %.3f" % (a - b).std())
    print("Allan deviation of the pair: " + ", ".join("%g ms %.1e" % (m * 0.1, np.mean(ad[m]) ** 0.5) for m in sorted(ad)))


def lead(ta, tb):
    """by how many ps clock b's edges come later than clock a's (both 187.5 MHz), 0 to 5333"""
    per = np.median(np.diff(ta))
    d = []
    for t in tb:
        j = np.searchsorted(ta, t) - 1
        if 0 <= j < len(ta) - 1 and ta[j + 1] - ta[j] < 1.5 * per:
            d.append((t - ta[j]) / (ta[j + 1] - ta[j]))
    z = np.exp(2j * np.pi * np.array(d)).mean()
    return (-np.angle(z) / (2 * np.pi)) % 1 * WORD, abs(z), per


def groups(x, mod, gap=300.0):
    """clusters on a circle"""
    s = np.sort(np.asarray(x) % mod)
    cut = [i for i in range(len(s)) if (s[i] - s[i - 1]) % mod > gap] or [0]
    s = np.roll(s, -cut[0])
    out, cur = [], [s[0]]
    for v in s[1:]:
        if (v - cur[-1]) % mod > gap:
            out.append(cur); cur = []
        cur.append(v)
    out.append(cur)
    return [(np.angle(np.exp(2j * np.pi * np.array(c) / mod).mean()) / (2 * np.pi) % 1 * mod, np.ptp((np.array(c) - c[0]) % mod), len(c)) for c in out]


def show(name, x, mod=WORD):
    print("%s: %s" % (name, "; ".join("%.0f ps (spread %.0f) x%d" % g for g in groups(x, mod)) if len(x) else "nothing"))


def rms(x, mod=WORD):
    """scatter about the nearest group's middle"""
    g = [m for m, _, _ in groups(x, mod)]
    d = [min(((v - m + mod / 2) % mod - mod / 2 for m in g), key=abs) for v in x]
    return np.std(d)


def lanes(d):
    l1, bit0, bit1, start, off = [], [], [], [], []
    for x in d:
        if not x["ok"] or not x["lock"]:
            continue
        c = channels(x["log"])
        l1.append(lead(c[1], c[2])[0])
        rot = [a % 20 for a in x["align"]]
        r0, r1 = lead(c[1], c[3])[0], lead(c[2], c[4])[0]
        bit0.append((r0, rot[0])); bit1.append((r1, rot[1]))
        off.append((lead(c[1], c[3])[0], lead(c[1], c[4])[0], rot[0], rot[1]))
        t = np.array(x["starts"]) % 40          # 40 eighths = 8 words = 5 P2C cycles
        start.append(np.median(t % 5))
    print("%d resets, all locked: %d" % (len(d), len(l1)))
    show("lane 1's word clock after lane 0's", l1)
    # the recovered clock starts at any even bit of the word and the checker's rotation says at which: together they give
    # where the bits lie against the word clock that sent them (rotation less one bit a step; the other sign gives a smear)
    for n, bb in ((0, bit0), (1, bit1)):
        a = np.array(bb)
        x = a[:, 0] - a[:, 1] * UI
        show("lane %d's bits after its own word clock" % n, x)
        print("   scatter %.0f ps rms" % rms(x))
    o = np.array(off)
    x = (o[:, 1] - o[:, 3] * UI) - (o[:, 0] - o[:, 2] * UI)
    show("lane 1's BITS after lane 0's", x)
    print("   scatter %.0f ps rms about each place" % rms(x))
    v, n = np.unique(start, return_counts=True)
    print("lane 0's pattern start in the PPS tagger's frame, eighths modulo one word (5): %s" % ", ".join("%g x%d" % z for z in zip(v, n)))


if __name__ == "__main__":
    d = json.load(open(sys.argv[2]))
    {"clocks": clocks, "lanes": lanes}[sys.argv[1]](d)
