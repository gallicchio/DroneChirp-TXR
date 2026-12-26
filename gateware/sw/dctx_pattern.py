"""dctx_pattern.py - the 6000-bit pattern format shared by the Linux tools and
the testbenches.

A pattern file is text: '0' and '1' characters, first bit on the wire first.
Anything else (spaces, newlines, '#' comments to the end of a line) is
ignored. It must hold exactly BITS = 6000 bits.

On the wire the transceiver sends TXDATA[0] first, so word w of the pattern
memory holds bits 20w .. 20w+19 with bit 20w in TXDATA[0] (the word's LSB).

Python 3.5 compatible (the Brain-1's stock image): no f-strings.
"""
from __future__ import print_function

WORD_BITS = 20
WORDS = 300
BITS = WORD_BITS * WORDS


def parse_bits(text):
    """'0'/'1' characters of a pattern file, comments and whitespace removed."""
    out = []
    for line in text.splitlines():
        line = line.split("#", 1)[0]
        out.extend(c for c in line if c in "01")
    return "".join(out)


def read_pattern(path):
    with open(path) as fh:
        bits = parse_bits(fh.read())
    if len(bits) != BITS:
        raise ValueError("%s holds %d bits, expected %d" % (path, len(bits), BITS))
    return bits


def pack(bits):
    """6000-character '0'/'1' string -> 300 words, bit 20w+j in word w bit j."""
    if len(bits) != BITS:
        raise ValueError("pattern has %d bits, expected %d" % (len(bits), BITS))
    words = []
    for w in range(WORDS):
        v = 0
        for j in range(WORD_BITS):
            if bits[WORD_BITS * w + j] == "1":
                v |= 1 << j
        words.append(v)
    return words


def turn(bits, n):
    """The same endless pattern with its bit 0 at place n of the memory instead of place 0."""
    n %= len(bits)
    return bits[-n:] + bits[:-n] if n else bits


def period(bits):
    """After how many bits a pattern repeats: BITS, or a divisor of it."""
    for p in range(1, len(bits)):
        if len(bits) % p == 0 and bits == bits[p:] + bits[:p]:
            return p
    return len(bits)


def unpack(words):
    return "".join("1" if (words[w] >> j) & 1 else "0"
                   for w in range(len(words)) for j in range(WORD_BITS))


def prbs15_bits(seed=0x7FFF, n=BITS):
    """The power-up pattern of rtl/pat_ram.v: PRBS-15 (x^15 + x^14 + 1),
    seed 0x7FFF for pattern 0 and 0x1234 for pattern 1."""
    lfsr = seed & 0x7FFF
    out = []
    for _ in range(n):
        b = ((lfsr >> 14) ^ (lfsr >> 13)) & 1
        out.append("1" if b else "0")
        lfsr = ((lfsr << 1) | b) & 0x7FFF
    return "".join(out)


def runs(bits):
    """(longest run, transitions) of a pattern played round and round: the
    run may wrap from the end to the start; transitions count the wrap too."""
    n = len(bits)
    edges = [i for i in range(n) if bits[i] != bits[i - 1]]
    if not edges:
        return n, 0
    gaps = [(edges[(k + 1) % len(edges)] - edges[k]) % n or n for k in range(len(edges))]
    return max(gaps), len(edges)


def window_report(bits, length=60):
    """How a pattern looks to the loopback checker, which matches a 60-bit
    received window against every rotation and keeps the first match:
    - repeated_windows: rotations whose window also occurs elsewhere. In a
      periodic pattern (period < len) the alignment is then ambiguous but
      error counting is unaffected; otherwise a capture there can match the
      wrong place first, fail VERIFY and be taken again (a slower lock);
    - inverse_windows: rotations whose inverted window occurs. If the whole
      pattern is its own inverse shifted (antiperiod), an inverted loop looks
      like a shifted one; otherwise an inverted loop can match wrongly first;
    - period, antiperiod: the smallest shift that maps the pattern onto
      itself, or onto its inverse (None if none);
    - longest_run, transitions: what the receiver's clock recovery sees."""
    n = len(bits)
    bb = bits + bits[:length]
    seen = {}
    for i in range(n):
        seen.setdefault(bb[i:i + length], []).append(i)
    repeated = sum(len(v) for v in seen.values() if len(v) > 1)
    inv = "".join("1" if c == "0" else "0" for c in bb)
    inverse_hits = sum(1 for i in range(n) if inv[i:i + length] in seen)
    doubled, inv_bits = bits + bits, inv[:n]
    period = next(k for k in range(1, n + 1) if doubled[k:k + n] == bits)
    antiperiod = next((k for k in range(1, n) if doubled[k:k + n] == inv_bits), None)
    longest, transitions = runs(bits)
    return {"rotations": n, "repeated_windows": repeated, "inverse_windows": inverse_hits,
            "period": period, "antiperiod": antiperiod, "longest_run": longest, "transitions": transitions}
