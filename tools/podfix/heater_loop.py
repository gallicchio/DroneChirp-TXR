"""heater_loop.py -- (Pod fix agent 7, 2026-11-27, for RC2.1) the pod's heater current loop: phase margin and base drive.

The model is DroneChirp-ECP5's build/la10/heater/loop_pm.py (Layout agent 10's heater helper; THERMAL.md 11.2), run on
the pod's loop (gen/sch_heat.py): TLV9064 -> R_B -> BCP56, a 1 ohm emitter sense, 1 k from the sense node to the
inverting input and 1 nF C0G from the op-amp's output to it; the collector's load is the 10 ohm string (five 2 ohm
2512s) to +5V; 0.40 A full scale.  Base drive: the op-amp must reach I x 1 ohm + Vbe (1.0-1.1 V, Nexperia BCP56 rev 9
Table 8 and Fig 17's cold end) + I / hFE x (R_B + 5 ohm r_b), against about 2.7-2.9 V from a TLV9064 on +3V3 at 16 mA
(the Pod release agent's estimate, build/podrel/heater/).

    python3 tools/podfix/heater_loop.py
"""
import numpy as np
A0 = 10 ** (115 / 20); GBW = 10e6; F2 = 15e6; RO = 100.0
RF, CF, RS = 1e3, 1e-9, 1.0
VT = 8.617e-5 * (273.15 + 65)
f = np.logspace(2, 9, 4000); s = 2j * np.pi * f
Aol = A0 / ((1 + s / (2 * np.pi * GBW / A0)) * (1 + s / (2 * np.pi * F2)))
def loop(dev, RB, RL, **p):
    """T(s): nodes O, B, E, N, C."""
    T = np.zeros(len(f), complex); HE = np.zeros(len(f), complex)
    for k, sk in enumerate(s):
        Y = np.zeros((5, 5), complex); I = np.zeros(5, complex)
        def g(a, b, y):
            Y[a, a] += y
            if b is not None:
                Y[b, b] += y; Y[a, b] -= y; Y[b, a] -= y
        O, B, E, N, C = range(5)
        g(O, None, 1 / RO); I[O] = 1 / RO          # the internal source (1 V) behind R_o
        g(O, N, sk * CF); g(E, N, 1 / RF); g(E, None, 1 / RS); g(C, None, 1 / RL)
        if dev == "bjt":
            gm = p["I"] / VT; rpi = p["beta"] / gm; cmu = 20e-12; cpi = max(gm / (2 * np.pi * p["fT"]) - cmu, 1e-12)
            g(O, B, 1 / (RB + 5.0)); g(B, E, 1 / rpi + sk * cpi); g(B, C, sk * cmu)
        else:
            gm = p["gm"]; g(O, B, 1 / RB); g(B, E, sk * p["cgs"]); g(B, C, sk * p["cgd"])
        # gm (V_B - V_E) flows C -> E (into E, out of C)
        Y[E, B] -= gm; Y[E, E] += gm; Y[C, B] += gm; Y[C, E] -= gm
        V = np.linalg.solve(Y, I)
        T[k] = Aol[k] * V[N]
        HE[k] = Aol[k] * V[E]
    return T, HE
def pm(T):
    mag = np.abs(T); ph = np.unwrap(np.angle(T))
    i = np.where((mag[:-1] >= 1) & (mag[1:] < 1))[0]
    if not len(i):
        return None, None
    i = i[0]
    return f[i], 180 + np.degrees(ph[i]) - 360 * np.round(np.degrees(ph[0]) / 360)
def gmargin(T):
    ph = np.degrees(np.unwrap(np.angle(T))) - 360 * np.round(np.degrees(np.angle(T[0])) / 360)
    i = np.where(ph < -180)[0]
    return -20 * np.log10(np.abs(T[i[0]])) if len(i) else float("inf")
RL = 10.0                                    # the pod's string: five 2 ohm 2512s
rows = []
for RB in (100, 47, 22):
    for I in (0.01, 0.1, 0.227, 0.4):
        for beta, fT in ((25, 50e6), (100, 130e6)):
            T, HE = loop("bjt", RB, RL, I=I, beta=beta, fT=fT); fc, m = pm(T); cl = np.abs(HE / (1 + T))
            pk = 20 * np.log10(cl.max() / cl[0]); bw = f[np.where(cl < cl[0] / np.sqrt(2))[0][0]]
            rows.append((RB, I, beta, fT, fc, m, pk, bw))
for r in rows:
    print("BCP56 R_B %3d ohm  I %.3f A  beta %3d fT %3.0f MHz  crossover %5.2f MHz  phase margin %5.1f deg; set point to "
          "current: peaking %.2f dB, -3 dB at %.0f kHz" % (r[0], r[1], r[2], r[3] / 1e6, (r[4] or 0) / 1e6,
                                                           r[5] if r[5] is not None else float("nan"), r[6], r[7] / 1e3))
print()
for RB in (100, 47, 22):
    ms = [r[5] for r in rows if r[0] == RB]
    print("R_B %3d ohm: phase margin %.0f-%.0f deg over 10 mA-0.40 A, beta 25-100, fT 50-130 MHz; peaking at most %.2f dB" % (
        RB, min(ms), max(ms), max(r[6] for r in rows if r[0] == RB)))
I, HFE = 0.40, 25
for RB in (100, 47):
    lo, hi = I * RS + 1.0 + I / HFE * (RB + 5.0), I * RS + 1.1 + I / HFE * (RB + 5.0)
    print("base drive, R_B %3d ohm, hFE %d at %.2f A (Ib %.0f mA): the op-amp must reach %.2f-%.2f V, against about 2.7-2.9 V "
          "on +3V3: %s" % (RB, HFE, I, I / HFE * 1e3, lo, hi, "PASS" if hi <= 2.7 else "FAIL"))
