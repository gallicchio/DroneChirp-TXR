#!/usr/bin/env python3
"""sim/patterns_antiperiodic/design.py - one-bit patterns of the form [q, -q]: M bits, then the same M bits inverted.

Such a pattern changes sign after M bits, so its comb has the ODD multiples of fb / 2M and no others.  Every error
that treats the two halves alike (duty cycle, rise against fall, second-order distortion, anything that repeats in
M bits) lies on the EVEN multiples, half way between the lines.  README.md in this folder says what that asks of the
player and of the receiver.

The cost is sim/pattern_gen.py's, by its own functions, on the lines such a pattern has:

    J = 1 / (effective in-band fraction) + lambda_n * (GNSS-notch power) + lambda_o * (post-filter out-of-band power)

    setup()   pattern_gen.setup() restricted to the odd lines
    cost      pattern_gen.cost_parts() on that set-up
    measure   pattern_gen.measure(x, band, fb, lines=2)          (metrics.py)

The search differs from pattern_gen's in two things:
1. a move flips bit j and bit j + M together, so every pattern it visits is [q, -q];
2. all M moves are ranked at once by the gradient (three FFTs) and the most promising are then tried exactly;
   pattern_gen tries the bits one by one in random order.
The start is pattern_gen's alternating projections, on the odd lines.  Random kicks of 0.5 % of the bits, descent
again, the best kept, until the time or the number of kicks is used up.

    nice -n 19 ~/.local/micromamba/envs/em/bin/python sim/patterns_antiperiodic/design.py --band D --bits 16000 --seconds 52
    ... --load sim/patterns_antiperiodic/D_5_anti16000.txt --seconds 600        # go on from a file
Writes build/patterns_antiperiodic/<tag>.txt and <tag>.json (not into this folder: a file here must come with its
line in metrics.json, see README.md).  The rows' weights are those of the shipped 5 Gb/s patterns (WEIGHTS).
"""
import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SIM = os.path.dirname(HERE)
ROOT = os.path.dirname(SIM)
sys.path.insert(0, SIM)
import pattern_gen as PG                                    # noqa: E402

FB = 5.0e9
# (lambda_n, lambda_o) of the shipped 5 Gb/s row patterns: build/pattern_gen.json 'best' -> 'filter_weighted'
WEIGHTS = {"A": (10.0, 300.0), "B": (10.0, 300.0), "C": (40.0, 30.0), "D": (10.0, 100.0)}
CLOCK_HZ = 62.5e6                                           # the lowest clock on the board whose harmonics reach the band
OUT_DIR = os.path.join(ROOT, "build", "patterns_antiperiodic")


def find_curves():
    """The rows' simulated filter curves (a product of sim/integrated_filters, not in git).  This repository's
    build/ first, then the sister repository's beside it.  Returns the path; pattern_gen then reads that file."""
    tried = [PG.CURVES]
    for sister in ("DroneChirp-TXR", "DroneChirp-ECP5"):
        tried.append(os.path.join(os.path.dirname(ROOT), sister, "build", "integrated_filters_curves.npz"))
    for p in tried:
        if os.path.exists(p):
            PG.CURVES = p
            return p
    raise SystemExit("no build/integrated_filters_curves.npz here or in the sister repository: "
                     "run sim/integrated_filters first (the cost needs the rows' filters)")


def load_bits(path):
    """+-1 from a pattern file: characters 0 and 1, first bit on the wire first; white space is ignored."""
    with open(path) as fh:
        s = "".join(fh.read().split())
    bad = set(s) - {"0", "1"}
    if bad:
        raise ValueError("%s: characters other than 0 and 1: %s" % (path, sorted(bad)))
    return np.array([1.0 if c == "1" else -1.0 for c in s])


def save_bits(path, x):
    with open(path, "w") as fh:                             # no newline at the end, as sim/patterns_edge's files
        fh.write("".join("1" if v > 0 else "0" for v in x))


def is_antiperiodic(x):
    n = len(x)
    return n % 2 == 0 and n > 0 and bool(np.all(x[n // 2:] == -x[:n // 2]))


def setup(band, n, fb=FB):
    """pattern_gen.setup() on the odd lines, the only ones [q, -q] has.  Same keys, and M = n / 2."""
    if n % 2:
        raise ValueError("an anti-periodic pattern has an even number of bits")
    S = dict(PG.setup(band, fb, n))
    k = np.arange(n)
    odd = k % 2 == 1
    pos = (k > 0) & (k <= n // 2)
    f = S["f"]
    kb = S["kb"][S["kb"] % 2 == 1]
    K = len(kb)
    wn = np.zeros(n)
    nl = S["notch"] & odd
    if nl.any():
        wn[nl] = K / np.count_nonzero(nl & pos) * PG.shape2(f[nl], fb) / n ** 2
    S.update(kb=kb, K=K, sb=PG.shape2(f[kb], fb) * 2.0 / n ** 2, wn=wn, wo=np.where(odd, S["wo"], 0.0), M=n // 2)
    return S


class Search:
    """One row and length: the set-up, and what the fast moves need."""

    def __init__(self, band, n, lam_n=None, lam_o=None, fb=FB):
        find_curves()
        ln, lo = WEIGHTS[band]
        self.band, self.n, self.fb = band, n, fb
        self.lam_n = ln if lam_n is None else lam_n
        self.lam_o = lo if lam_o is None else lam_o
        self.S = S = setup(band, n, fb)
        self.M, self.kb, self.sb, self.K = S["M"], S["kb"], S["sb"], S["K"]
        self.wq = self.lam_n * S["wn"] + self.lam_o * S["wo"]
        self.R = np.real(np.fft.fft(self.wq))
        self.R2 = np.concatenate([self.R, self.R])
        self.FR = np.fft.fft(self.R)
        self.tw = np.exp(-2j * np.pi * np.arange(n) / n)

    def parts(self, x):
        """(1 / effective fraction, notch term, out-of-band term): pattern_gen.cost_parts, from scratch."""
        return tuple(float(v) for v in PG.cost_parts(x, self.S, self.lam_o, self.lam_n))

    def cost(self, x):
        return float(sum(self.parts(x)))


class State:
    """The running quantities of one pattern, for exact moves in O(lines in band)."""

    def __init__(self, P, x):
        self.P, self.x = P, x
        X = np.fft.fft(x)
        self.X = X
        self.Xb = X[P.kb].copy()
        self.B = float(np.sum(1.0 / (np.abs(self.Xb) ** 2 * P.sb)))
        self.G = np.real(np.fft.ifft(X * P.FR))                    # x (*) R, circular
        self.Q = float(np.sum(P.wq * np.abs(X) ** 2))
        self.J = self.B / P.K ** 2 + self.Q

    def predicted(self):
        """The change of J for each of the M moves, to second order (for the ranking only)."""
        P, x, M = self.P, self.x, self.P.M
        pb = np.abs(self.Xb) ** 2
        v = np.zeros(P.n, complex)
        v[P.kb] = np.conj(self.Xb) / (P.sb * pb ** 2)
        gB = np.real(np.fft.fft(v))
        c0 = float(np.sum(1.0 / (P.sb * pb ** 2)))
        dB = 8.0 * x[:M] * gB[:M] - 16.0 * c0
        dQ = -4.0 * x[:M] * (self.G[:M] - self.G[M:]) + 8.0 * (P.R[0] - P.R[M])
        return dB / P.K ** 2 + dQ

    def delta(self, j):
        """The exact change of J when bits j and j + M flip, and what apply() then needs."""
        P, x = self.P, self.x
        i2 = j + P.M
        Xn = self.Xb - 2.0 * x[j] * P.tw[(P.kb * j) % P.n] - 2.0 * x[i2] * P.tw[(P.kb * i2) % P.n]
        Bn = float(np.sum(1.0 / (np.abs(Xn) ** 2 * P.sb)))
        dq = -4.0 * x[j] * (self.G[j] - self.G[i2]) + 8.0 * (P.R[0] - P.R[P.M])
        return (Bn - self.B) / P.K ** 2 + dq, Xn, Bn, dq

    def apply(self, j, d):
        P, x, n = self.P, self.x, self.P.n
        dJ, Xn, Bn, dq = d
        for i in (j, j + P.M):
            self.G -= 2.0 * x[i] * P.R2[n - i:2 * n - i]
        for i in (j, j + P.M):
            x[i] = -x[i]
        self.Xb, self.B, self.Q = Xn, Bn, self.Q + dq
        self.J += dJ


def descend(P, x, t_end, batch=48):
    """Greedy descent by paired flips.  Returns (x, J) where none of the tried moves lowers J (or the time is up)."""
    wide = False
    while True:
        st = State(P, x)                                           # everything from scratch, against drift
        pred = st.predicted()
        order = np.argsort(pred)[:max(batch, P.M // 12) if wide else batch]
        accepted = 0
        for j in order:
            if not wide and pred[j] > 0 and accepted:
                break
            d = st.delta(int(j))
            if d[0] < -1e-12 * st.J:
                st.apply(int(j), d)
                accepted += 1
            if time.time() > t_end:
                break
        if time.time() > t_end:
            return x, P.cost(x)
        if accepted == 0:
            if wide:
                return x, P.cost(x)
            wide = True
        else:
            wide = False


def improving_moves(P, x):
    """Every one of the M moves tried exactly: (how many lower J, the largest gain).  0 means a local minimum."""
    st = State(P, x.copy())
    d = np.array([st.delta(j)[0] for j in range(P.M)])
    return int(np.count_nonzero(d < -1e-12 * st.J)), float(max(0.0, -d.min()))


def start(P, rng, iters=200):
    """pattern_gen.start()'s alternating projections ("flat on the used lines, nothing in the notches" against
    "+-1"), kept anti-periodic."""
    n, M = P.n, P.M
    m = n // 2 + 1
    use = np.zeros(m, bool)
    use[P.kb] = True
    notch = P.S["notch"][:m]
    fr = np.arange(m) * P.fb / n
    tgt = np.where(use, 1 / np.sqrt(PG.shape2(fr, P.fb)), 0.0)
    alpha = 0.3 / (1 + 0.1 * P.lam_o * P.S["wo"][:m] * n ** 2)
    x = np.sign(np.fft.irfft(tgt * np.exp(2j * np.pi * rng.random(m)), n))
    x[x == 0] = 1
    x[M:] = -x[:M]
    best, bj = x.copy(), np.inf
    for _ in range(iters):
        j = P.cost(x)
        if j < bj:
            best, bj = x.copy(), j
        X = np.fft.rfft(x)
        a = np.mean(np.abs(X[use]) / tgt[use])
        Y = alpha * X
        Y[use] = a * tgt[use] * np.exp(1j * np.angle(X[use]))
        Y[notch] = 0
        x = np.sign(np.fft.irfft(Y, n))
        x[x == 0] = 1
        x[M:] = -x[:M]
    return best


def run(a):
    rng = np.random.default_rng(a.seed)
    P = Search(a.band, a.bits, a.lam_n, a.lam_o)
    t0 = time.time()
    t_end = t0 + a.seconds
    if a.load:
        x = load_bits(a.load)
        if len(x) != a.bits or not is_antiperiodic(x):
            raise SystemExit("%s is not %d bits of the form [q, -q]" % (a.load, a.bits))
        origin = "file " + os.path.relpath(os.path.abspath(a.load), ROOT)
    else:
        x = start(P, rng)
        origin = "alternating projections, seed %d" % a.seed
    x, J = descend(P, x, t_end)
    best_x, best_J, kicks, first_J = x.copy(), J, 0, J
    print("first descent (%s): J %.5f after %.0f s" % (origin, J, time.time() - t0), flush=True)
    log, last = [], time.time()
    r = max(8, P.M // 200)
    while time.time() < t_end and (a.kicks is None or kicks < a.kicks):
        y = best_x.copy()
        for j in rng.choice(P.M, size=r, replace=False):
            y[j], y[j + P.M] = -y[j], -y[j + P.M]
        y, Jy = descend(P, y, t_end)
        kicks += 1
        if Jy < best_J:
            best_x, best_J = y.copy(), Jy
        if time.time() - last > 20:
            last = time.time()
            log.append((round(last - t0, 1), best_J, kicks))
            print("  %5.0f s  J %.5f  kicks %d" % (last - t0, best_J, kicks), flush=True)
    assert is_antiperiodic(best_x)
    os.makedirs(OUT_DIR, exist_ok=True)
    tag = a.tag or "%s_5_anti%d" % (a.band, a.bits)
    save_bits(os.path.join(OUT_DIR, tag + ".txt"), best_x)
    B, Nn, No = P.parts(best_x)
    out = dict(tag=tag, band=a.band, bits=a.bits, lambda_n=P.lam_n, lambda_o=P.lam_o, seed=a.seed, origin=origin,
               seconds=round(time.time() - t0, 1), kicks=kicks, J_first_descent=first_J, J=B + Nn + No, inv_eff=B,
               notch=Nn, oob=No, log=log)
    with open(os.path.join(OUT_DIR, tag + ".json"), "w") as fh:
        json.dump(out, fh, indent=1)
    print("final J %.5f = 1/eff %.4f + notch %.4f + out of band %.4f; %d kicks in %.0f s -> build/patterns_antiperiodic/%s.txt"
          % (out["J"], B, Nn, No, kicks, out["seconds"], tag), flush=True)
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--band", required=True, choices=sorted(WEIGHTS))
    ap.add_argument("--bits", type=int, required=True, help="the whole pattern's length 2M (a multiple of 400)")
    ap.add_argument("--seconds", type=float, default=52.0)
    ap.add_argument("--kicks", type=int, default=None, help="stop after this many kicks (if sooner than the time)")
    ap.add_argument("--lam-n", type=float, default=None, help="the notches' weight (default: the row's shipped one)")
    ap.add_argument("--lam-o", type=float, default=None, help="the out-of-band weight (default: the row's shipped one)")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--load", default=None, help="go on from this pattern file instead of a fresh start")
    ap.add_argument("--tag", default=None)
    run(ap.parse_args())
