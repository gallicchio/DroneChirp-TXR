#!/usr/bin/env python3
"""clk_clear.py [BOARD] [--json OUT] -- (Pod layout agent 18, 2026-12-09; the coordinator's CostasLink lesson: "old
findings become gates on the routed copper"; on the idea of CostasLink-FMC's tools/ref_clear.py, written anew here)
The reference and bit clocks' copper against the board's noisy nets, on the routed board.  Every track of a clock net
(CLOCKS) is sampled every 0.1 mm; at each sample, the nearest track of a noisy net (NOISY) on the same layer, or on
the facing inner layer when no plane lies between (In2 and In3: the JLC06161H stack's In1 and In4 are the ground
planes).  A stretch fails where the two come within CLK_FROM_NOISY, copper edge to copper edge, for MIN_RUN or more
of clock copper.  Prints each stretch; exit 1 if any fails.  KiCad's Python (re-execs itself).

The clocks: the GTP reference (REFCLK), the parallel-to-serial clock (P2C_CLK), the 3.75 GHz fan-out legs to the
flip-flops and samplers (CLK_Q0/Q2, CLK_S0/S1), the PLL's outputs, the 10 MHz reference chain (REF_*, REFCLK2).
The noisy: the heater gate drives and set points (Net-(Q50x-G), HEATn_SET, HEAT_EN, HEAT_ARM), the heater strings'
currents (+5V_HEAT, +3V3_HTR, HEATn_I), the pMCU's SPI and I2C clocks (SPI_SCK, SPI_MOSI, PLL_CSB, SNS_SCL, SZG_SCL).

The coordinator's ruling (2026-12-09, docs/review/DECISIONS.md RC3 "Four finish questions", Pod layout agent 19's
code): against the SWITCHING nets (SPI_SCK, SPI_MOSI, PLL_CSB, SNS_SCL, SZG_SCL, any PWM line) a clock net FAILS where
its copper runs within 0.5 mm of one, edge to edge, same layer or the facing inner layer, within 30 degrees of
parallel, for 1.0 mm or more (summed over the pair's stretches on that layer pair: no shorter than any one stretch).
A crossing at a steeper angle passes.  The SLOW nets (heater links, gate drives, current-sense lines, enables, set
lines: DC or a slow loop, the pass devices run linear) are listed with their lengths ("list"), not gated."""
import fnmatch, json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.dirname(HERE), os.path.join(ROOT, "gen")]
if __name__ == "__main__" and "--inside" not in sys.argv:
    import kienv
    sys.exit(subprocess.call(kienv.python() + [os.path.abspath(__file__), "--inside"] + sys.argv[1:], cwd=os.getcwd()))
import pcbnew                                                           # noqa: E402

CLOCKS = ("*REFCLK_P", "*REFCLK_N", "*P2C_CLK_P", "*P2C_CLK_N", "*CLK_Q0P", "*U103-Q0_N*", "*CLK_Q2P", "*U103-Q2_N*",
          "*CLK_S0_P", "*CLK_S0_N", "*CLK_S1_P", "*CLK_S1_N", "*U102-RFout*", "*U103-CLK*", "*REFCLK2_P", "*REFCLK2_N",
          "*REF_OUT2P", "*REF_OUT2N", "*REF_SQIN*", "*U104-OUT*", "*U104-IN*")
SWITCHING = ("*SPI_SCK", "*SPI_MOSI", "*PLL_CSB", "*SNS_SCL", "*SZG_SCL", "*PWM*")
SLOW = ("*Q50?-G*", "*HEAT?_SET", "*HEAT_EN", "*HEAT_ARM", "+5V_HEAT", "+3V3_HTR", "*HEAT?_I", "*R5??-Pad*")
NOISY = SWITCHING + SLOW
CLK_FROM_NOISY = 0.5        # mm, copper edge to copper edge (the ruling)
MIN_RUN = 1.0               # mm of clock copper inside the distance, near parallel, before it fails (the ruling)
MAX_ANGLE = 30.0            # degrees from parallel; a steeper crossing passes (the ruling)
LIST_RUN = 0.3              # mm: shorter stretches are not printed
STEP = 0.1
FACING = {"In2.Cu": ("In2.Cu", "In3.Cu"), "In3.Cu": ("In2.Cu", "In3.Cu")}


def match(n, pats):
    return any(fnmatch.fnmatchcase(n, p) for p in pats)


def dseg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def angle(a0, a1, b0, b1):
    """Degrees between two segments' directions, 0-90 (a point-like segment counts as parallel)."""
    u = (a1[0] - a0[0], a1[1] - a0[1]); v = (b1[0] - b0[0], b1[1] - b0[1])
    nu, nv = math.hypot(*u), math.hypot(*v)
    if nu < 1e-6 or nv < 1e-6:
        return 0.0
    c = abs(u[0] * v[0] + u[1] * v[1]) / nu / nv
    return math.degrees(math.acos(min(1.0, c)))


def main(a):
    args = [x for x in a if not x.startswith("--") and not (a.index(x) > 0 and a[a.index(x) - 1] == "--json")]
    board = pcbnew.LoadBoard(args[0] if args else os.path.join(ROOT, "hardware", "DroneChirp-TXR.kicad_pcb"))
    mm = pcbnew.ToMM
    clocks, noisy = [], {}
    for t in board.GetTracks():
        if t.GetClass() != "PCB_TRACK":
            continue
        n, L = t.GetNetname(), t.GetLayerName()
        s, e = t.GetStart(), t.GetEnd()
        seg = (n, L, (mm(s.x), mm(s.y)), (mm(e.x), mm(e.y)), mm(t.GetWidth()))
        if match(n, CLOCKS):
            clocks.append(seg)
        elif match(n, NOISY):
            noisy.setdefault(L, []).append(seg)
    run, worst = {}, {}
    for n, L, p0, p1, w in clocks:
        k = max(1, int(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / STEP))
        for i in range(k):
            p = (p0[0] + (p1[0] - p0[0]) * (i + 0.5) / k, p0[1] + (p1[1] - p0[1]) * (i + 0.5) / k)
            near = None
            for L2 in FACING.get(L, (L,)):
                for m, _, c, d, w2 in noisy.get(L2, ()):
                    g = dseg(p, c, d) - w / 2 - w2 / 2
                    if g < CLK_FROM_NOISY and (near is None or g < near[0]) and angle(p0, p1, c, d) <= MAX_ANGLE:
                        near = (g, m, L2)
            if near:
                key = (n.split("/")[-1], near[1].split("/")[-1], L, near[2])
                run[key] = run.get(key, 0.0) + math.hypot(p1[0] - p0[0], p1[1] - p0[1]) / k
                worst[key] = min(worst.get(key, 9.0), near[0])
    sw = {k for k in run if match(k[1], SWITCHING)}
    bad = {k: v for k, v in run.items() if k in sw and v >= MIN_RUN}
    for k, v in sorted(run.items(), key=lambda kv: (kv[0] not in sw, -kv[1])):
        if v < LIST_RUN and k not in bad:
            continue
        print("%s %-18s on %-6s %.1f mm within %.2f mm (within %d deg of parallel) of %-14s on %s (closest %.2f mm)"
              % ("FAIL" if k in bad else ("    " if k in sw else "list"), k[0], k[2], v, CLK_FROM_NOISY, MAX_ANGLE,
                 k[1], k[3], worst[k]))
    nslow = sum(1 for k, v in run.items() if k not in sw and v >= LIST_RUN)
    print("clk_clear: %d clock nets' copper; against switching nets %d stretches, %d FAIL (%.1f mm or more within "
          "%.2f mm, %d deg of parallel); against slow nets %d stretches of %.1f mm or more listed (not gated)"
          % (len({c[0] for c in clocks}), len(sw), len(bad), MIN_RUN, CLK_FROM_NOISY, MAX_ANGLE, nslow, LIST_RUN))
    if "--json" in a:
        json.dump([dict(clock=k[0], noisy=k[1], layer=k[2], noisy_layer=k[3], mm=round(v, 2), closest=round(worst[k], 3),
                        kind="switching" if k in sw else "slow", fail=k in bad)
                   for k, v in sorted(run.items(), key=lambda kv: -kv[1])], open(a[a.index("--json") + 1], "w"), indent=1)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.argv = [x for x in sys.argv if x != "--inside"]
    sys.exit(main(sys.argv[1:]))
