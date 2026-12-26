"""fake_board.py - a model of the bench build on a Brain-1, to try bare_run.py on a PC: registers, clocks 26 ppm apart, a
loopback, an eye 0.64 UI wide, the PPS tagger with the ISERDES's eight samples (reverse=True: their order turned round)."""
import random

_t = [1000.0]


def sleep(s):
    _t[0] += s


def now():
    _t[0] += 2e-6
    return _t[0]


class Board(object):
    PPM = -26e-6

    def __init__(self, reverse=False):
        self.m, self.reverse = {0x40C: 125000000, 0x100: 0x1800, 0x200: 0x1800, 0x034: 0x200001, 0x110: 1, 0x210: 1}, reverse
        self.inj, self.clr, self.alert, self.sticky, self.rnd = [0, 0], [_t[0], _t[0]], 1, 1, random.Random(3)
        self.ph, self.drp, self.dst, self.es = 0.02, [{}, {}], [0, 0], None
        self.drp[0][0x3D] = self.drp[1][0x3D] = 0x300
        self.pps0, self.seq0 = None, 0
        self.lbinj = [0, 0]
        self.off = self.rnd.random()

    def freq(self, off):
        return self.rd(off) * 125e6 / float(1 << 26)

    def check_id(self):
        assert self.rd(0) == 0x44435458

    def looped(self, n):
        return (self.m[0x100 * (n + 1)] & 7) in (1, 2) and not self.m.get(8, 0) & 3

    def edge(self):
        """number of PPS edges since the clear and the tag of the last one"""
        if not self.m.get(0x404, 0) & 8 or self.pps0 is None:
            return 0, 0, 0
        T = self.m[0x40C] / 125e6
        k = int((_t[0] - self.pps0) / T)
        def tag(i):
            c = (self.off + i * self.m[0x40C] * 0.9375 * (1 + self.PPM)) * 8 + 8e6
            c = int(c) + 1                       # the first sample after the edge
            return c if not self.reverse else (c & ~7) + (8 if c & 7 else 0)
        return k, tag(k), (tag(k) - tag(k - 1)) if k > 1 else 0

    def rd(self, a):
        _t[0] += 2e-6
        m, tx = self.m, 187.5e6 * (1 + self.PPM)
        rst = m.get(8, 0) & 3
        if a == 0x000: return 0x44435458
        if a == 0x004: return 0x02900000 | (1 << 16) | 3750
        if a == 0x00C:
            ready = not rst & 1
            en = (m.get(0x10, 0) & 1) and (ready or m[0x10] & 2)
            return 0x305 | (8 if ready else 0) | (0x10 if en else 0) | (0 if m.get(0x404, 0) & 2 else 0x20) | (0x40 if self.sticky else 0)
        if a == 0x014: return self.alert
        if a in (0x18, 0x1C, 0x20, 0x24): return int(tx * (1 << 26) / 125e6)
        if a == 0x28: return int(tx / 1.6 * (1 << 26) / 125e6)
        if a == 0x2C: return 1 << 26
        if a == 0x30: return 125000000
        if a == 0x38: return 1 << 26
        if a == 0x44: return 0
        if a in (0x104, 0x204): return 0 if rst else 0xF
        if a in (0x10C, 0x20C): return self.dst[a >> 9]
        if a in (0x110, 0x210): return 1
        n = 1 if a & 0x200 else 0
        if a & 0xFFF in (0x114, 0x214): return 0x4E if self.looped(n) else 0x43
        if a in (0x118, 0x218, 0x124, 0x224): return self.inj[n]
        if a in (0x11C, 0x21C): return int((_t[0] - self.clr[n]) * tx) & 0xFFFFFFFF
        if a in (0x120, 0x220): return int((_t[0] - self.clr[n]) * tx) >> 32
        if a in (0x128, 0x228, 0x12C, 0x22C): return 0
        if a in (0x134, 0x234): return (m.get(0x40, 0) & 7) << 12
        if a in (0x138, 0x238): return int(_t[0] * tx) & 0xFFFFFFFF
        if a == 0x304: return 6 | (1 if m.get(0x404, 0) & 0x31 == 0x31 else 0)
        k, tag, d = self.edge() if 0x300 <= a < 0x400 else (0, 0, 0)
        if a == 0x308: return k
        if a == 0x30C: return tag & 0xFFFFFFFF
        if a == 0x310: return tag >> 32
        if a == 0x314: return d
        if a in (0x324, 0x32C): return int((int(tag) >> 3) * 1.6) & 0xFFFFFFFF
        if a == 0x330: return m[0x40C]
        if a == 0x400: return 0x42415245
        if a == 0x408:
            c = m.get(0x404, 0)
            return 0x3CFF | (0x10000 if c & 0x51 == 0x51 else 0) | (0x20000 if c & 0x91 == 0x91 else 0)
        t = m.get(0x34)
        w = (t >> 16) / 300.0
        if a == 0x414: return int(tx / 300 * (1 << 26) / 125e6)
        if a == 0x418: return int((1 - w if t & 0x20 else w) * (1 << 26))
        if a == 0x41C: return int(_t[0] / 0.537)
        if a in (0x420, 0x424): return 1 << 22
        if a == 0x428: return int((0.5 - self.ph) * (1 << 23))
        if a == 0x42C: return int(_t[0] / 0.067)
        return m.get(a, 0)

    def wr(self, a, v):
        _t[0] += 2e-6
        if a == 0x410:
            self.inj[0] += v & 1; self.inj[1] += (v >> 1) & 1; return
        if a in (0x110, 0x210):
            if v & 0x20: self.inj[a >> 9] = 0; self.clr[a >> 9] = _t[0]
            return
        if a == 0x010 and v & 0x100: self.sticky = 0; v &= ~0x100
        if a == 0x404 and v & 2 and not self.m.get(a, 0) & 2: self.alert += 1; self.sticky = 1
        if a == 0x300 and v & 0x100: self.pps0 = _t[0]; return
        if a == 0x008 and self.m.get(8, 0) & 1 and not v & 1: self.ph = self.rnd.choice([0.02, 0.48])
        if a in (0x108, 0x208):
            n, reg = a >> 9, (v >> 16) & 0x1FF
            if v & 0x80000000: self.drp[n][reg] = v & 0xFFFF
            h, vv = self.drp[n].get(0x3C, 0), self.drp[n].get(0x3B, 0) & 0x7F
            h = (h & 0x7FF) - (0x800 if h & 0x800 else 0)
            err = 0 if abs(h) <= 20 and vv <= 50 else 30000
            self.dst[n] = {0x153: 5, 0x151: err, 0x152: 65535}.get(reg, self.drp[n].get(reg, 0))
        self.m[a] = v
