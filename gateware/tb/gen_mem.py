#!/usr/bin/env python3
"""gen_mem.py - pattern files -> $readmemh files for the testbenches.

Uses the same packing as the Linux tools (sw/dctx_pattern.py), so a test that
passes also checks that software and gateware agree on the bit order.

    python3 tb/gen_mem.py        # writes tb/out/*.mem
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "sw"))
import dctx_pattern as dp  # noqa: E402

SIM = os.path.normpath(os.path.join(HERE, "..", "..", "sim"))
BUILD = os.path.normpath(os.path.join(HERE, "..", "..", "build"))
OUT = os.path.join(HERE, "out")


def write(name, bits):
    words = dp.pack(bits)
    assert dp.unpack(words) == bits
    with open(os.path.join(OUT, name + ".mem"), "w") as fh:
        for v in words:
            fh.write("%05x\n" % v)
    with open(os.path.join(OUT, name + ".bits"), "w") as fh:
        fh.write(bits + "\n")
    r = dp.window_report(bits)
    print("%-10s %d words; 60-bit windows repeated: %d, inverse present: %d"
          % (name, len(words), r["repeated_windows"], r["inverse_windows"]))


def main():
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    write("prbs0", dp.prbs15_bits(0x7FFF))
    write("prbs1", dp.prbs15_bits(0x1234))
    # pat_lb: the low-band pattern (sim/LOW_BAND.md section 7), a build product that git ignores
    for name, path in (("designed", os.path.join(SIM, "designed_6000.txt")),
                       ("pat_a", os.path.join(SIM, "pattern_A.txt")),
                       ("pat_b", os.path.join(SIM, "pattern_B.txt")),
                       ("pat_lb", os.path.join(BUILD, "pattern_lb_6000.txt"))):
        if os.path.exists(path):
            write(name, dp.read_pattern(path))
        else:      # keep the testbenches runnable outside the pod repository
            print("%s not found; using a stand-in" % path)
            write(name, dp.prbs15_bits(0x0F0F + len(name)))


if __name__ == "__main__":
    main()
