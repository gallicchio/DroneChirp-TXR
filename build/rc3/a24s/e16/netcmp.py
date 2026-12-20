#!/usr/bin/env python3
"""netcmp.py BASE_PIECES.json VAR_PIECES.json [e13|e15|e15b|e16] (E13/E15, pod agent 24): route_kicad_pieces --json of the base
plan and a variant plan: the target nets, each net newly in pieces (0 -> k), each net worse or better.  e13 (default):
the eight swap nets, THERM_N, the moved parts' nets.  e15 (the coordinator's E15 ticket): ETH_RXD1, ETH_RXD2,
PHY_RX_CTL, ETH_RXD0, ETH_RXD3, ISNS_3V3, and +3V3 (no more pieces than before); e15b: the same and FT_RTS_N.  A run that measured nothing must not
pass (exit 2).  Exit 1 if a target net is worse or a net is newly in pieces."""
import json, sys
a, b = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
if a.get("nets", 0) <= 0 or b.get("nets", 0) <= 0:
    print("a measure is empty"); sys.exit(2)
s = lambda n: n.split("/")[-1]
A = {s(n): k for n, k in a["links"].items()}; B = {s(n): k for n, k in b["links"].items()}
T = ["Net-(U412-AIN3)", "CML_SNS_A", "PHY_RX_CTL", "ETH_RXD1", "ETH_RXD2", "SM_VT", "Net-(R523-Pad1)", "THERM_N",
     "DET_A", "ISNS_3V3", "+2V5_SMP", "GND"]
if len(sys.argv) > 3 and sys.argv[3] == "e15":
    T = ["ETH_RXD1", "ETH_RXD2", "PHY_RX_CTL", "ETH_RXD0", "ETH_RXD3", "ISNS_3V3", "+3V3"]
    print("targets (e15): %s" % " ".join(T))
if len(sys.argv) > 3 and sys.argv[3] == "e15b":                 # (the seed-check ruling, 10:1x: FT_RTS_N added)
    T = ["ETH_RXD1", "ETH_RXD2", "PHY_RX_CTL", "ETH_RXD0", "ETH_RXD3", "ISNS_3V3", "+3V3", "FT_RTS_N"]
    print("targets (e15b): %s" % " ".join(T))
if len(sys.argv) > 3 and sys.argv[3] == "e16":                  # (E16 test 3: the dogleg fix's hooks 2 and 3)
    T = ["+3V3", "+3V3_RF", "LOOP0_T_N", "LOOP0_T_P", "LOOP1_T_N", "LOOP1_T_P", "RX_SEL", "G0_LDUM_N", "G0_LDUM_P",
         "G1_LDUM_N", "G1_LDUM_P", "GND"]
    print("targets (e16): %s" % " ".join(T))
print("base: %d nets in pieces, %d links; variant: %d nets, %d links" % (
    len([n for n in A if A[n]]), sum(A.values()), len([n for n in B if B[n]]), sum(B.values())))
bad = 0
for n in T:
    x, y = A.get(n, 0), B.get(n, 0)
    v = "better" if y < x else ("as planned" if y == x else "WORSE")
    bad += y > x
    print("  target %-18s %3d -> %3d  %s" % (n, x, y, v))
newly = sorted(n for n in B if B[n] and not A.get(n, 0)); worse = sorted(n for n in B if B[n] > A.get(n, 0) and A.get(n, 0))
better = sorted(n for n in A if A[n] > B.get(n, 0))
print("newly in pieces: %d %s" % (len(newly), ", ".join("%s %d" % (n, B[n]) for n in newly)))
print("worse (already in pieces): %d %s" % (len(worse), ", ".join("%s %d->%d" % (n, A[n], B[n]) for n in worse)))
print("better: %d %s" % (len(better), ", ".join("%s %d->%d" % (n, A[n], B.get(n, 0)) for n in better)))
bad += len(newly)
print("(c) %s" % ("PASS" if bad == 0 else "FAIL"))
sys.exit(1 if bad else 0)
