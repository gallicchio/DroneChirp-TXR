"""cosim.py - a whole top level in simulation as the register file that sw/dctx.py talks to (tb_top_places.v has the protocol).
Verilator 5 if it is there, else Icarus Verilog (much slower)."""
import os
import shutil
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
SCALE = 500.0                                   # a millisecond of dctx.py is 2 us here


class Board(object):
    """dctx.Regs' mmio, and in place of the time module"""

    def __init__(self, sources, defines=(), icarus=False):
        self.out = os.path.join(HERE, "out", "top_%d" % os.getpid())
        os.makedirs(self.out)
        src = [os.path.join(HERE, "tb_top_places.v")] + list(sources)
        df = ["-DTXBUF_BYPASS"] + ["-D" + d for d in defines]
        if shutil.which("verilator") and not icarus:
            subprocess.check_call(["verilator", "--binary", "--timing", "-j", "2", "-O3", "-Wno-fatal", "-Wno-lint", "-Wno-style", "-Wno-MULTIDRIVEN", "-Wno-ZERODLY",
                                   "--top-module", "tb_top_places", "--Mdir", self.out + "/obj", "-CFLAGS", "-O1"] + df + src, stdout=subprocess.DEVNULL)
            cmd = [self.out + "/obj/Vtb_top_places"]
        else:
            subprocess.check_call(["iverilog", "-g2012", "-s", "tb_top_places", "-o", self.out + "/top.vvp"] + df + src)
            cmd = ["vvp", "-n", self.out + "/top.vvp"]
        os.mkfifo(self.out + "/i")
        os.mkfifo(self.out + "/o")
        self.sim = subprocess.Popen(cmd + ["+in=" + self.out + "/i", "+out=" + self.out + "/o"], stdout=subprocess.DEVNULL)
        self.fi, self.fo, self.ns = open(self.out + "/i", "w"), open(self.out + "/o"), 0.0

    def ask(self, line, ns=0.0):
        self.fi.write(line + "\n")
        self.fi.flush()
        self.ns += ns
        r = self.fo.readline()
        if not r:
            raise SystemExit("the simulation ended")
        return r

    def read(self, off):
        return int(self.ask("r %x" % off, 60), 16)

    def write(self, off, v):
        self.ask("w %x %x" % (off, v), 60)

    def sleep(self, s):
        self.ask("t %d" % max(1, s * 1e9 / SCALE), s * 1e9 / SCALE)

    def time(self):
        return self.ns * 1e-9 * SCALE

    def leaves(self, lane, bits):
        """The bit of the tagger's frame, modulo one pattern, at which bit 0 of `bits` leaves the lane; None if it does not."""
        cyc, got = self.ask("c %x" % lane, 1650).split()
        j = (got + got).find(bits[:200])
        return None if j < 0 or (got + got)[j:j + len(bits)] != bits else (32 * int(cyc) + j) % len(bits)

    def end(self):
        self.fi.write("q\n")
        self.fi.flush()
        self.sim.wait()
        shutil.rmtree(self.out)
