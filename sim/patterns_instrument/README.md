# Telescope-weighted patterns (2026-11-24, CLAUDE_CODE_CHAT.md Prompt 28)

From `sim/pattern_inst.py`. Each pattern is designed for one telescope: what lands at its digitiser after our row's
filter and its own front-end filter, folded by its sampling. The facts used are in
docs/research/TELESCOPE_FRONT_ENDS.md.

| file | telescope | our row | bits | period | lines |
|---|---|---|---|---|---|
| `CHIME_3g75.txt` | CHIME, 400-800 MHz, 800 MS/s, second Nyquist zone | B (200-1100 MHz) | 9600 | 2.56 µs | 390.625 kHz: one on each CHIME channel centre |
| `CHORD_3g75.txt` | CHORD, 300-1500 MHz, 3.2 GS/s, first Nyquist zone | D (200-1875 MHz) | 19200 | 5.12 µs | 195.3125 kHz: one on each CHORD channel centre |

Both run at 3.75 Gb/s, first bit on the wire first. The gateware plays 6000-bit patterns today. Longer ones need its
pattern length made a parameter (the loopback checker's rotation search and the PPS/P2C phase register both count
modulo 6000: Prompt 12).

## Three cautions from the audit of 2026-12-28

From the topic concept, DroneChirp-ECP5 `docs/audit_2026-12-28/concept/` (`REPORT.md` findings 4, 7 and 21; `comb.py` and
`comb_table.txt`). Computed, not measured. No new pattern was designed there.

**1. A line on every channel centre has a price: the telescope's own sampling products land exactly on the lines.**
- These patterns' periods are a whole number of the telescope's samples: f_s over the line spacing is 16,384 for
  CHORD and 2048 for CHIME. So every alias K f_s ± f of a line, and every image K f_s / 8 ± f of CHORD's 8-way
  interleaved converter, is itself a line.
- **CHORD_5g, interleaving:** on average 10 images of other lines (at most 12) fall on each line. Their summed power
  is 10.3 dB over one spur (median; 14.0 dB at the 90th percentile, 21 dB at the worst line). At -56 dBc a spur that
  is **-45.7 dBc, 0.5 % of a line's amplitude**. At the converter's data-sheet level, calibrated (-84 to -92 dBc a
  spur), it is -74 to -82 dBc. The spur levels are docs/research/TELESCOPE_FRONT_ENDS.md's.
- **CHORD_5g, folded images of the transmitter:** -71.0 dB in all and -55.8 dB at the worst line (1490 MHz), with a
  65 dB floor on row D and no filter in CHORD. The "aliased into the band" columns below are this term.
- **It does not divide out of a beam map.** The image on a line comes from a line hundreds of MHz away, whose beam is
  different. The error changes with direction and is largest where the beam at that line has a null.
- **A period that is not a whole number of samples moves every product off the lines.** Tried with the shipped bits
  less or plus one bit, as a stand-in only (it spoils the notches):

  | | CHORD_5g, 25,600 bits | 25,601 or 25,599 bits |
  |---|---|---|
  | Interleaving images on a line | 10 (mean), 12 (most) | none; the nearest is 15.6 kHz away |
  | Folded transmitter images on a line | -71.0 dB of the wanted | none |
  | A line's offset from its channel centre | 0 | up to 0.30 channel: 1.3 dB less, and known |
  | Leak into the next channel | -50 dB | -17.5 dB |

  At 3.75 Gb/s 19,201 bits do the same (the nearest product 20.8 kHz away, lines up to 0.40 channel off centre). For
  CHIME, 12,801 bits at 5 Gb/s.
- **No such pattern exists.** One has to be designed, and the telescope must then demodulate each line at its own
  frequency. DroneChirp-ECP5's monitor needs a length that is a multiple of 400 bits, and every multiple of 25 bits
  is on CHORD's grid at 5 Gb/s, so the monitor's rule would have to give. Flying both kinds over one dish measures
  CHORD's spur level directly.
- **Sending a pattern and then its inverse does not cure this one.** That puts the comb on the odd multiples of half
  the line spacing (the one-bit topic's candidate, DroneChirp-ECP5 `docs/audit_2026-12-28/onebit/` `REPORT.md` 4.1). If the doubled
  period is still a whole number of samples, the images of odd lines are odd lines again: for CHORD f_s / 8 is 4096
  times 97.66 kHz, an even multiple. By arithmetic; not simulated.

**2. The pod plays 6000 bits only,** so it cannot play `CHIME_3g75.txt` (9600) or `CHORD_3g75.txt` (19,200) as built:
`gateware/rtl/dctx_top.v` has `localparam NW = 300` words. DroneChirp-ECP5 holds the length in a register and plays
the 5 Gb/s files.

**3. The notch depths below are those of earlier designs, and by another definition.**
- The shipped files give, as the mean of the lines within ±12 MHz of the carrier over the mean in-band line:

  | file | L1 | L2 | L5 |
  |---|---|---|---|
  | `CHORD_5g.txt` | -23.8 dB | -24.7 dB | -25.3 dB |
  | `CHORD_3g75.txt` | -23.8 dB | -23.4 dB | -23.2 dB |

- The one-bit topic of the same audit has the same figures for `CHORD_5g.txt`, and found why the text below says
  -26 to -28 dB: this README is older than the file. Its paragraph on CHORD at 5 Gb/s describes an earlier candidate;
  the stored entry that matches the file gives -68.8 dB aliased into the band and -44.8 dB at the worst line
  (its `REPORT.md` finding 10b, `pattern_metrics.py`).
- **State the definition beside any notch depth:** which lines, over what.

**And the period:** CHIME's patterns repeat every 2.56 µs, short of the 4 µs that
docs/research/JACOBS_2026_REQUIREMENTS.md asks for (H1). CHORD's have 5.12 µs.

![telescope-weighted](../../docs/images/patterns_instrument/telescope_weighted.png)

## What the files are now (2026-12-28)

From the audit's topic one-bit (DroneChirp-ECP5 `docs/audit_2026-12-28/onebit/`, `instrument_files_check.py` ->
`results/instrument_files_check.json`). Computed, nothing measured: `sim/pattern_inst.py` `measure()` on each shipped
file, at the telescope's digitiser, with the rows as they are modelled today (row D is D-7, 200-1500 MHz).

| file | Gb/s | bits | period | CHORD's anti-alias filter | power per line (effective fraction) | aliased into the band | worst line | L2 / L5 notch | which stored design it is |
|---|---|---|---|---|---|---|---|---|---|
| `CHIME_3g75.txt` | 3.75 | 9,600 | 2.56 µs | - | 0.682 | -49.4 dB | -32.6 dB at 403.5 MHz | - | the stored design CHIME/telescope_weighted, lambda_o 1000.0, kicks 99 |
| `CHIME_5g.txt` | 5 | 12,800 | 2.56 µs | - | 0.716 | -51.8 dB | -34.7 dB at 787.5 MHz | - | the stored design CHIME@5g, lambda_o 1000.0, kicks 427 |
| `CHORD_3g75.txt` | 3.75 | 19,200 | 5.12 µs | as modelled | 0.481 | -69.5 dB | -46.1 dB at 1496 MHz | -23.4 / -23.2 | the stored design CHORD/telescope_weighted, lambda_o 100.0, kicks 17 |
| `CHORD_5g.txt` | 5 | 25,600 | 5.12 µs | as modelled | 0.500 | -68.8 dB | -44.8 dB at 1490 MHz | -24.7 / -25.3 | the stored design CHORD@5g, lambda_o 0.0, kicks 54 |
| `CHORD_6g.txt` | 6 | 30,720 | 5.12 µs | as modelled | 0.572 | -74.8 dB | -54.8 dB at 1487 MHz | -29.8 / -29.3 | none: a design for the row of before 2026-11-25 |
| `CHORD_10g.txt` | 10 | 51,200 | 5.12 µs | as modelled | 0.627 | -77.6 dB | -58.4 dB at 1492 MHz | -33.8 / -33.8 | none: a design for the row of before 2026-11-25 |
| `CHORD_3g75_LFCV-1450.txt` | 3.75 | 19,200 | 5.12 µs | as modelled | 0.502 | -69.7 dB | -45.3 dB at 1497 MHz | -25.5 / -26.2 | none: a design for the row of before 2026-11-25 |
| `CHORD_5g_LFCV-1450.txt` | 5 | 25,600 | 5.12 µs | as modelled | 0.540 | -69.5 dB | -45.7 dB at 1485 MHz | -28.2 / -28.0 | none: a design for the row of before 2026-11-25 |
| `CHORD-noAA_3g75.txt` | 3.75 | 19,200 | 5.12 µs | none (the worst case) | 0.496 | -56.9 dB | -39.0 dB at 1494 MHz | -25.4 / -26.7 | none: a design for the row of before 2026-11-25 |
| `CHORD-noAA_3g75_LFCV-1450.txt` | 3.75 | 19,200 | 5.12 µs | none (the worst case) | 0.496 | -56.9 dB | -39.0 dB at 1494 MHz | -25.4 / -26.7 | none: a design for the row of before 2026-11-25 |
| `CHORD-noAA_6g.txt` | 6 | 30,720 | 5.12 µs | none (the worst case) | 0.560 | -56.8 dB | -38.3 dB at 1457 MHz | -28.8 / -30.0 | none: a design for the row of before 2026-11-25 |
| `CHORD-noAA_6g_LFCV-1450.txt` | 6 | 30,720 | 5.12 µs | none (the worst case) | 0.560 | -56.8 dB | -38.3 dB at 1457 MHz | -28.8 / -30.0 | none: a design for the row of before 2026-11-25 |

- **Four files are stored designs, to the last digit:** the two of CHIME and `CHORD_3g75.txt`, `CHORD_5g.txt`. The
  stored entries are in DroneChirp-TXR's `build/pattern_inst.json` and `build/pattern_inst_rate_*.json`.
- **`CHORD_5g.txt` and `CHORD_3g75.txt` were written again on 2026-11-25 at 14:00 and 13:45,** for row D-7 and the
  notches' new rule, after the text below. Where the sections below give -61.2 dB and -34.1 dB for `CHORD_5g.txt`,
  and -61.5 dB and -33.7 dB with notches of -25.9 / -26.3 dB for `CHORD_3g75.txt`, they describe earlier candidates.
  The numbers in this table are the files'.
- **The other eight files are the rate study's,** made for row D-5 on 2026-11-24 and 25. The tables below give them
  on that row, and stand as that study's record. On today's row D they measure as in this table: the row's own
  filter now does most of the work. The `_LFCV-1450` files are measured on the row as it is, which has that
  low-pass in it; none is added a second time.
- **The two shipped CHORD files give up line power for three more notches.** Against the older
  `CHORD_5g_LFCV-1450.txt`, `CHORD_5g.txt` has 0.3 dB less power per line and L2 and L5 notches 3 dB shallower. It
  has notches at L1, B1 and G1, just above CHORD's band where row D stops little: -23.8, -24.7 and -24.8 dB, where
  the older file has -6 dB (the audit's `ob.py`; `measure()` here lists L2 and L5 only). `CHORD_3g75.txt` likewise:
  -23.8, -23.2 and -23.0 dB against -6 dB.
- **`CHORD-noAA_3g75.txt` and `CHORD-noAA_3g75_LFCV-1450.txt` are the same file, bit for bit,** and so are the two
  `CHORD-noAA_6g` files. Both stored designs have lambda_o 0, where the extra low-pass does not enter the search.
- **A notch depth here is** the mean power of the lines within 12 MHz of the carrier, over the mean power of the
  used in-band lines (`pattern_inst.py` `measure()`). **The worst line** is named by its radio frequency; for CHIME
  `measure()` gives the frequency after the digitiser (396.5 and 12.5 MHz).
- **Only `CHORD_5g.txt` and `CHIME_5g.txt` are for DroneChirp-ECP5's 5 Gb/s.** Neither has the form of a pattern
  followed by its inverse (`sim/patterns_antiperiodic/` has the row patterns of that form; none was designed for a
  telescope's channel grid).

## Results

At the telescope's digitiser:
- **aliased into the band:** everything from outside the band that folds into it, over the power in it;
- **worst line:** the coherent sum landing on one calibrator line, over that line, at the worst line. The lines sit
  on channel centres, and fs is a multiple of the spacing, so folded power lands exactly on calibrator lines. It
  biases them, rather than adding noise.

| telescope | pattern | aliased into the band | worst line | power per line | GNSS notches in band |
|---|---|---|---|---|---|
| CHIME | flat-band design for row B | -20.0 dB | -0.2 dB (swamped, at the band edges) | (ref) | - |
| CHIME | filter-weighted design for row B | -19.6 | +0.9 | +0.1 dB | - |
| CHIME | **telescope-weighted design for CHIME** | **-49.4** | **-32.6** (median -68.9) | **+3.7 dB** | - |
| CHORD | flat-band design for row D | -18.1 | +0.4 (swamped, 1452 MHz) | (ref) | L2 -20.1, L5 -19.9 |
| CHORD | filter-weighted design for row D | -18.4 | +1.1 | 0.0 | L2 -21.6, L5 -23.4 |
| CHORD | **telescope-weighted design for CHORD** | **-31.4** | **-10.4** (1459 MHz) | **+0.9 dB** | L2 -25.7, L5 -26.0 |

- **CHIME:** its band fills the whole second Nyquist zone, so everything row B passes outside 400-800 MHz folds in,
  held back only by CHIME's band filter. The row's patterns spread their power over 200-1100 MHz. The CHIME pattern
  keeps it in 400-800 MHz: 3.7 dB more per line, and 29 dB less folded in.
- **CHORD:** 1700-2900 MHz folds onto its band, and row D passes 1750-1875 MHz. At 3.75 Gb/s the pattern's spectrum
  ends at 1875 MHz, so its quantization noise has only 0-300 and 1500-1700 MHz to go to. It does 13 dB better than
  the row's patterns, but the lines near the top of CHORD's band still carry -10 dB from row D's top band.
- **The CHORD figures rest on an assumed filter.** Its anti-alias low-pass is published only as "slow roll-off"; the
  model is a 7th-order Butterworth at 1650 MHz (about 5 dB at 1.7 GHz, 13 at 2 GHz). If the real filter gives 40 dB
  at 1.7-1.9 GHz, the top-edge problem mostly goes away.
  - If it does not, the hardware choices are:
    - a CHORD-specific top edge on a row (an LTCC low-pass near 1.5-1.6 GHz). That takes 1500-1875 MHz away from
      that row's wideband users.
    - a faster bit rate (docs/research/LINE_RATE.md).
- **The CHORD run is the least converged:** 19,200 bits with 6144 in-band lines got 13-17 search restarts in 4
  minutes.
- **DSA-2000** is not done: its digitiser's sample rate and anti-alias filter are not published
  (docs/research/TELESCOPE_FRONT_ENDS.md).

## Does the Brain-1 hold CHORD back? Bit rate against a top-edge low-pass (2026-11-25, Prompts 31-32)

From `sim/pattern_inst_rate.py`, the same CHORD-weighted design at other line rates.
- **The period stays 5.12 µs,** so the lines stay on CHORD's 195.3125 kHz channel centres: 19,200 bits at 3.75 Gb/s,
  25,600 at 5, 30,720 at 6 and 51,200 at 10.
- **"+ LFCV-1450+"** adds a Mini-Circuits LFCV-1450+ low-pass to row D. That is the row D-6 below.
- **Search:** 900 s for each configuration (600 s for the no-anti-alias case), with lambda_o of 0, 300, 1000 and 3000.
- **Selection:** each row shows the least aliased-in candidate whose line power is within 1 dB of its lambda_o = 0
  run. The 6 and 10 Gb/s runs also tried 30 and 100.
- **Results:** build/pattern_inst_rate_CHORD.json, build/pattern_inst_rate_CHORD-noAA.json and
  build/pattern_inst_rate_summary.json.
- **The rewritten pattern:** `CHORD_3g75.txt` is now this script's 900 s design: -31.5 dB with lambda_o 300, against
  the 240 s design's -31.4.

| CHORD's anti-alias filter | rate | row D | aliased into the band | worst line | power per line vs 3.75 Gb/s | L2 / L5 notch | file |
|---|---|---|---|---|---|---|---|
| assumed (7th-order Butterworth, 1650 MHz) | 3.75 Gb/s (Brain-1) | as built (D-5) | -35.6 dB | -10.9 dB | -0.9 dB | -21 / -21 | CHORD_3g75.txt (lambda_o 300: -31.5, -9.9) |
| | 5 Gb/s (ECP5-5G) | D-5 | -33.2 | -11.3 | -0.1 | -26 / -26 | CHORD_5g.txt |
| | 6 Gb/s (K26, the pod's clock parts) | D-5 | -34.1 | -13.2 | 0.0 | -27 / -26 | CHORD_6g.txt |
| | 10 Gb/s (K26, a new PLL) | D-5 | -37.6 | -20.3 | +0.2 | -30 / -31 | CHORD_10g.txt |
| | **3.75 Gb/s (Brain-1)** | **+ LFCV-1450+** | **-60.3** | **-28.1** (lambda_o 300: -31.7) | -0.1 | -26 / -25 | CHORD_3g75_LFCV-1450.txt |
| | 5 Gb/s | + LFCV-1450+ | -60.4 | -30.9 | +0.4 | -28 / -28 | CHORD_5g_LFCV-1450.txt |
| **none at all** (the worst case) | 3.75 Gb/s | D-5 | -26.3 | -6.3 | -0.5 | -23 / -23 | CHORD-noAA_3g75.txt |
| | 6 Gb/s | D-5 | -25.9 | -7.1 | -0.4 | -25 / -25 | CHORD-noAA_6g.txt |
| | **3.75 Gb/s** | **+ LFCV-1450+** | **-55.1** | **-28.5** | +0.1 | -26 / -25 | CHORD-noAA_3g75_LFCV-1450.txt |
| | 6 Gb/s | + LFCV-1450+ | -55.5 | -29.8 | +0.5 | -29 / -30 | CHORD-noAA_6g_LFCV-1450.txt |

- **The bit rate is not what limits CHORD.**
  - With row D as built, going from 3.75 to 10 Gb/s gains 2 dB in folded power, and 9 dB at the worst line.
  - The LFCV-1450+ gains 25-29 dB in folded power and 17-20 dB at the worst line, at any rate.
  - With it, 3.75, 5 and 6 Gb/s are within 0.5-3 dB of each other.
- **Why:** CHORD folds everything from 1.7 to 2.9 GHz onto its band. A faster rate gives the pattern room above
  1875 MHz, but most of that room folds in too. Row D's LFCG-1800+ gives only 5 dB there, rising to 32 dB at 2.3 GHz.
  Only a filter that stops 1.7-2.3 GHz removes it, at any bit rate.
- **It does not depend on CHORD's unpublished filter:** with no anti-alias filter at all, the Brain-1 with the LFCV-1450+
  still folds in only -55 dB, with the worst line at -28.5 dB.
- **What a faster rate still buys:** about +0.5 dB a line at 6 Gb/s, against 3.75.
- **The full chain** (sim/integrated_filters/chord_row.py: both switches, the stub path, 300 Monte Carlo boards, 65 C):

  | row | mean loss, 300-1500 MHz | loss at 1400 / 1450 / 1500 MHz | rejection at 1.7-2.9 GHz, nominal / worst board | L1 |
  |---|---|---|---|---|
  | D-5 (as built) | 3.15 dB | 3.8 / 4.9 / 11.7 | 5.1 / 4.8 dB | 40 dB |
  | D-6 (+ LFCV-1450+) | 3.94 | 5.0 / 6.6 / 14.3 | 47.4 / 42.5 | 54 |
  | D-6b (LFCV-1450+ for LFCG-1800+) | 3.48 | 4.4 / 5.9 / 13.5 | 25.9 / 25.3 (re-entry at 2.3-2.6 GHz) | 53 |

  - D-6 confirms the |S21|^2 product the patterns used. Keep the LFCG-1800+: without it the LFCV-1450+'s re-entry at
    2.3-2.6 GHz leaves only 26 dB.
  - Row D was already 11.7 dB down at 1500 MHz, from its GNSS arms (fitted for 1545-1625 MHz). The CHORD lines at
    1450-1500 MHz are the weak ones with or without the LFCV-1450+.

## On row D-6 (2026-11-25): CHORD's pattern now

**Row D is now D-6,** with the LFCV-1450+ in the chain model itself (sim/integrated_filters/chains.py band D1500).
pattern_inst.py was rerun for CHORD at 3.75 Gb/s on it (the D-5 version is kept as build/CHORD_3g75_D5.txt):

| pattern, measured at CHORD's digitiser | aliased into the band | worst line | power per line | L2 / L5 notch |
|---|---|---|---|---|
| row D's flat-band design (6000 bits, 625 kHz lines) | -61.9 dB | -35.9 dB | 0.541 | -21.3 / -22.1 |
| row D's filter-weighted design (6000 bits) | -60.9 | -33.7 | 0.465 | -22.0 / -21.8 |
| **CHORD-weighted, `CHORD_3g75.txt`** (19,200 bits, one line on each 195.3 kHz channel centre) | **-61.5** | **-33.7** | 0.501 | **-25.9 / -26.3** |

- **On D-6 all three are about -61 dB.** The row's filter now does the work a CHORD-specific pattern had to do on D-5.
  CHORD gets -61 dB folded in either way, against D-5's -31.
- **`CHORD_3g75.txt` is still the one to fly for CHORD,** for two reasons:
  - Its lines sit on CHORD's channel centres. The 6000-bit patterns' 625 kHz lines fall 3.2 channels apart, some near
    a channel edge, where the PFB is 6 dB down.
  - Its L2/L5 notches are 4 dB deeper, which matters for the drone's own GNSS receivers.
- **`CHORD_3g75_LFCV-1450.txt`** (pattern_inst_rate.py, which modelled the LFCV-1450+ as an extra on D-5) is superseded
  by this one.

**CHORD at 5 Gb/s on D-6, for DroneChirp-ECP5** (2026-11-25; `CHORD_5g.txt` now holds this design, and the D-5 one is
in build/pattern_inst_rate_CHORD.json):
- 25,600 bits; **-68.8 dB aliased into the band; worst line -44.8 dB at 1490 MHz;**
- **power per line 0.500, +0.2 dB against 3.75 Gb/s** (`CHORD_3g75.txt`: 0.481);
- **L2 -24.7 dB, L5 -25.3 dB.**
- (Corrected on 2026-12-28 to the file as shipped, which was written on 2026-11-25 at 14:00; see "What the files
  are now". This paragraph said -61.2 dB, -34.1 dB at 1479 MHz, 0.541 and -28 dB, of an earlier candidate.)
- Copied to ~/pcbs/DroneChirp-ECP5/sim/patterns_instrument/.


**CHIME at 5 Gb/s, for DroneChirp-ECP5** (2026-11-25, `CHIME_5g.txt`, sim/pattern_inst_rate.py, 600 s searches):
- 12,800 bits; -51.8 dB aliased into the band; worst line -34.7 dB;
- at 3.75 Gb/s: -49.4 / -32.6.
- Copied to ~/pcbs/DroneChirp-ECP5/sim/patterns_instrument/.
