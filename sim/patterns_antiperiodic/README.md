# Candidate patterns: a pattern followed by its own inverse (2026-12-28)

**These are candidates beside the shipped patterns, not in their place.** Nothing loads them by default. The shipped
5 Gb/s patterns stay in `sim/patterns_edge/`. Everything here is computed; no board exists and nothing is measured.
From the audit of 2026-12-28, topic one-bit (DroneChirp-ECP5 `docs/audit_2026-12-28/onebit/REPORT.md`, section 4.1).

## The idea

Send M bits, then the same M bits inverted, and repeat: `[q, -q]`, 2M bits.

- The signal changes sign after M bits. Its comb therefore has the **odd** multiples of f_b / 2M and no others.
- An error that treats both halves alike repeats after M bits. It lies on the **even** multiples, half way between
  the comb's lines. Such errors are:
  - a flip-flop whose rising edges come late and falling edges early (duty cycle), or rise slower than they fall;
  - second-order distortion in whatever follows;
  - anything periodic in M bits. With 2M a multiple of 160 bits that includes every harmonic of 62.5 MHz, and so of
    the 125, 250 and 312.5 MHz clocks.
- System identification calls this an odd multisine.
- **It does not remove odd-order errors:** timing of the FPGA that leaks through the flip-flop, and an output edge
  that depends on the bit before (the report's sections 3.2 and 3.10). Those stay on the lines.

## The files

Bits, first on the wire first, no line break, as `sim/patterns_edge/`. All for 5 Gb/s.

| file | row | bits | period | lines | used lines | alias (delay that folds back) |
|---|---|---:|---:|---|---:|---:|
| `A_5_anti16000.txt` | A, 10-350 MHz | 16,000 | 3.2 µs | odd multiples of 312.5 kHz (625 kHz apart) | 544 | 1.6 µs |
| `B_5_anti16000.txt` | B, 200-1100 MHz | 16,000 | 3.2 µs | the same | 1440 | 1.6 µs |
| `C_5_anti16000.txt` | C, 650-1875 MHz | 16,000 | 3.2 µs | the same | 1784 | 1.6 µs |
| `D_5_anti16000.txt` | D, 200-1500 MHz | 16,000 | 3.2 µs | the same | 2003 | 1.6 µs |
| `D_5_anti8000.txt` | D | 8000 | 1.6 µs | odd multiples of 625 kHz (1.25 MHz apart) | 1001 | 0.8 µs |

- The four of 16,000 bits have the shipped patterns' line spacing and alias, with every line moved by half a spacing.
- `D_5_anti8000.txt` is the second pattern of a pair for two polarisations: played beside `D_5_anti16000.txt` it
  shares no line with it (the test counts 0 shared lines). Its duty-cycle term misses both combs. That of the
  16,000-bit pattern falls on the 8000-bit one's lines (58 dB under them for 1 ps, the report's section 4.2).

## Their metrics beside the shipped patterns'

`metrics.py` -> `metrics.json`. Every number is from `sim/pattern_gen.py`'s own `measure()` and `cost_parts()`, the
code behind the shipped patterns' stored metrics, taken on the lines each pattern has. J is that designer's cost with
the row's shipped weights; lower is better.

| pattern | J | effective fraction | in band | ripple p-p | weakest line | out of band after the row's filter | GNSS notches (L1, L2, L5, B1, G1) |
|---|---:|---:|---:|---:|---:|---:|---|
| `A_5` (shipped) | 1.3034 | 0.775 | 0.802 | 4.7 dB | -2.1 dB | -42.9 dB | none on this row |
| `A_5_anti16000` | 1.2951 | 0.778 | 0.806 | 5.8 dB | -2.3 dB | -44.3 dB | none |
| `B_5` (shipped) | 1.8238 | 0.579 | 0.668 | 10.9 dB | -5.1 dB | -34.2 dB | L2 -24.5, L5 -25.9 dB |
| `B_5_anti16000` | 1.6997 | 0.619 | 0.697 | 10.1 dB | -4.8 dB | -35.0 dB | L2 -25.5, L5 -26.6 dB |
| `C_5` (shipped) | 2.4858 | 0.475 | 0.590 | 13.1 dB | -7.6 dB | -19.0 dB | -24.1, -23.3, -25.0, -23.8, -24.5 dB |
| `C_5_anti16000` | 2.2661 | 0.506 | 0.613 | 12.2 dB | -6.7 dB | -20.3 dB | -25.3, -25.6, -26.2, -25.1, -25.2 dB |
| `D_5` (shipped) | 1.6830 | 0.616 | 0.712 | 10.3 dB | -5.3 dB | -34.8 dB | -23.2, -22.6, -23.7, -24.1, -22.4 dB |
| `D_5_anti16000` | 1.6415 | 0.630 | 0.718 | 10.1 dB | -5.2 dB | -35.1 dB | -24.5, -24.0, -23.3, -24.8, -23.1 dB |
| `D_5_anti8000` | 1.6457 | 0.627 | 0.708 | 8.9 dB | -4.9 dB | -35.5 dB | -24.4, -23.6, -22.5, -23.1, -26.0 dB |

- **A notch depth here is** the mean power of the pattern's lines within 12 MHz of the carrier, over the mean power
  of its used in-band lines. For these patterns that is the odd lines in both.
- **Worse than shipped:** row A's ripple and weakest line (5.8 against 4.7 dB, -2.3 against -2.1 dB), row D's L5
  notch (-23.3 against -23.7 dB), and in the 8000-bit pattern the L5 and B1 notches (1.2 and 1.0 dB shallower) and
  the fraction in band (0.708 against 0.712). Every other number of the table is better. Not in the table
  (`metrics.json`): row B's strongest out-of-band line after the filter is 0.3 dB higher (-19.7 against -20.0 dB),
  and the images, all under -58 dB, are up to 0.12 dB higher.
- **The report's table said 3 dB more for these notches** (-28.5 and -29.6 dB for row B, and so on). That was an
  error of the audit's own code, found here when the repository's code gave other numbers; the report carries the
  correction (`docs/audit_2026-12-28/onebit/notch_correction.py`).

**The even-order terms**, from the edges themselves (`metrics.py` `dcd()`; 1 ps of duty-cycle error; the change of
a used line, rms over the lines):

| row | shipped: all of the change | candidate: the part that depends on the pattern | candidate: what is left | harmonics of 62.5 MHz in band that are lines of the pattern, shipped / candidate |
|---|---:|---:|---:|---|
| A | 6.4e-4 | 0 (1e-16) | 2.7e-7 | 5 of 5 / 0 of 5 |
| B | 1.6e-3 | 0 (1e-16) | 3.0e-6 | 14 of 14 / 0 of 14 |
| C | 2.25e-3 | 0 (1e-16) | 9.5e-6 | 20 of 20 / 0 of 20 |
| D | 1.85e-3 | 0 (1e-16) | 5.3e-6 | 21 of 21 / 0 of 21 |

- What is left is the factor cos(pi f x 1 ps), second order in the error and the same smooth curve for every
  pattern. The shipped patterns have it too.
- The audit's time-domain model with the flip-flop's edges gives 2.5e-3 for the shipped row C and otherwise the same
  numbers (`docs/audit_2026-12-28/onebit/results/anti_check.json`).

## What these do not do

- **They do not meet H1** (`docs/research/JACOBS_2026_REQUIREMENTS.md`: an alias of 4 µs or more). The alias is
  1.6 µs, as for the shipped patterns. A 40,000-bit pattern of this kind has 4 µs; the audit's four are not
  converged (below).
- **They are not designed for CHIME's or CHORD's channel grid.** Lines on odd multiples cannot sit on every channel
  centre. For 390.625 kHz channels, 51,200 bits would put a line a quarter channel either side of each centre.
  Not designed.
- **They do not move a telescope's own sampling products off the lines.** CHIME's 800 MS/s and the 400 MHz of
  CHORD's eight interleaved converters are even multiples of 312.5 kHz, so an alias or an interleaving image of an
  odd line is an odd line again. By arithmetic, as the concept topic's caution in
  `sim/patterns_instrument/README.md` says.
- **Odd-order errors stay on the lines** (above).

## What the player must do differently: nothing

Checked against DroneChirp-ECP5's `gateware/` by reading, and by calling its host-side Python on these files
(`docs/audit_2026-12-28/onebit/gateware_anti_check.py` -> `results/gateware_anti_check.json`). No gateware was built
and no board exists.

- **The pattern player plays them as it stands.** It takes any length from 40 bits (`gateware/cores/patplayer.py`).
  16,000 bits are 400 whole words; the RAM image is 402 words of the 25F's 4096 or the 45F's 10,240.
  `tools/patlib.py` reads the file and packs it, and the words unpack to the same bits.
- **Twice the memory for the same line spacing.** A flash slot holds 524,160 bits (`gateware/firmware/patterns.h`).
- **The period marker comes once in 2M bits** (`wrap` and `period` in the player; TRIG OUT and the monitor count
  from them). It says which half is q. Nothing needs changing for that.
- **The loopback lag checker** (`gateware/cores/lagchk.py`) accepts an inverted match, and a shift by M bits is an
  inverted match. It searches upward from a lag of one bit and locks at the first match, which is the true lag (the
  loop is about 13 words, 520 bits). By reading only.

## The in-flight monitor: runs as it stands, and half its lines are empty

- **Its rule is met:** the length must be a multiple of 400 bits (whole 40-bit words and whole groups of ten
  words). 16,000 bits give 40 samples a period and 40 lines of 312.5 kHz in each 12.5 MHz record; 8000 bits give 20.
- **Every second line is empty.** Of the 40, the 20 on odd multiples of 312.5 kHz carry the pattern.
- **The line-by-line ratio to the transmitted words is meaningless on the empty lines.** In the bit-exact model
  (`tools/monlib.py` `model()`), the reference run's empty lines are exactly zero when the centre f_c is on an odd
  line. When f_c is on an even line they sit 59 dB under the others (the model's rounding), and f_c's own line 28 dB
  under. The host tool divides by them all the same (`tools/dctx_ecp5.py` `cmd_monitor`). Its plot already leaves
  out the lines whose reference is under a tenth of the strongest; its table and its CSV do not. There, read only
  the lines whose `ref_db` is strong. Not changed here: `gateware/` is another topic's.
- **The empty lines are worth reading by themselves** (source `mon`, no ratio). What the hardware puts there is the
  even-order errors and the clocks' harmonics. The monitor's own one-bit sampler adds even-order products of its
  own if its threshold is off centre, and this reading cannot tell the two apart. Not simulated.

## The place finder: the ground's copy does not take them as it stands

The place finder says which transmitted bit a received sample belongs to (the audit's digital topic, 2026-12-28:
`gateware/tools/fold.py` on the ground, `gateware/firmware/fold.c` on the board). It ranks the size of the
correlation, whatever its sign, and reports "no one place" when a second lag reaches 0.8 of the peak.

- **For a pattern followed by its inverse the correlation half a period on is exactly minus the peak.** An
  inverted path and a shift by M bits are the same signal.
- **`fold.py` searches every lag of the pattern and does not find the place.** Computed on a burst of 81,920
  samples: +81,920 at the place and -81,920 at the place plus M bits; "NOT found: a second lag reaches 1.00 of the
  peak". The shipped `D_5.txt` is found, clean and with 30 % of the samples wrong.
- **The firmware's copy searches 2048 lags at most** (`fold.h` `FOLD_SPAN`), and M is 8000 or 4000 bits for these
  files, so the twin is outside its search. Its rule, written out again in Python on lags 0 to 2047 of the same
  sum, finds the place for both files, clean and with 30 % of the samples wrong (runner-up 0.08 to 0.10 of the
  peak). The firmware itself was read, not built or run.
- **Two cures for the ground's copy,** and which one applies depends on the path:
  - **Where the path's polarity is known** (the loopback, the monitor: the pair swaps are in the copper,
    `gateware/README.md` section 10), take the sign: the largest positive value is at the right place in every case
    computed.
  - **Where it is not** (a path through an antenna and a band-pass filter, whose phase decides the sign), search
    the lags 0 to M - 1 only, as the firmware in effect does. The place is then known to M bits.
- Not changed here: `gateware/` is another topic's, and both files were still being written when this was read
  (`fold.py`'s sha256 is in `results/gateware_anti_check.json`).

## What the receiver must do differently

1. **Fold on the whole period, 2M bits** (3.2 µs for 16,000 bits: 2560 samples at 800 MS/s, 10,240 at 3.2 GS/s).
   **Folded on M bits the signal cancels exactly.** What is then left is the transmitter's even-order errors and
   the clocks' harmonics by themselves, which is a check worth making on purpose.
2. **Take the lines on the odd multiples of f_b / 2M:** 312.5, 937.5, 1562.5 kHz and so on for 16,000 bits. The
   spacing is the shipped patterns' 625 kHz; every line is 312.5 kHz from where a shipped line is. A template made
   from the file by a transform over all 2M bits has this by itself.
3. **Leave the even multiples out of any fit, and look at them.** They should be empty.
4. **Delay folds back after M bits, with its sign turned.** An echo 1.6 µs later than another looks like it with
   the opposite sign. So the unambiguous range is 1.6 µs, as for the shipped patterns, not 3.2 µs.
5. **A shift by M bits and an inversion are the same signal.** The sign of a radio path is part of its phase, which
   is what the telescope measures. So the comb gives the pattern's place to M bits, not to 2M. Only the board's own
   period marker (TRIG OUT) says which half is q.
6. **Two transmitters at once:** the two combs must be chosen together. A shipped 8000-bit pattern on the other
   polarisation has its lines exactly where this one's even-order errors fall. `D_5_anti8000.txt` avoids that.

## How they were made, and which are converged

- **The search** (`design.py`): `sim/pattern_gen.py`'s cost on the odd lines, its alternating projections for a
  start, then moves that flip bit j and bit j + M together, ranked by the gradient and tried exactly, with random
  kicks. Seed 1, one core, the row's shipped weights.
- **These five were made on 2026-12-28 by the audit's designer** (`docs/audit_2026-12-28/onebit/pattern_opt.py`),
  of which `design.py` is the port onto `pattern_gen`'s own functions. 52 s each (40 s for the 8000-bit one):
  821, 782, 768, 974 and 1789 kicks. The port gives each file the cost the audit's code gave, to the last digit.
  Run once, `design.py --band D --bits 8000 --kicks 1789` gives `D_5_anti8000.txt` again bit for bit. The four of
  16,000 bits were not run again (the computer was full; `--kicks 821`, `782`, `768`, `974` would be the commands).
- **"Converged" here means three things, and no more:**
  1. none of the M paired flips lowers J (the test tries them all);
  2. J is at or under the shipped pattern's of the same row;
  3. the search had slowed: the four 16,000-bit runs gained 0.2 to 0.4 % of J in their last 11 s, the 8000-bit run
     1.0 % in its last 20 s. For row D the 16,000-bit and the 8000-bit pattern agree to 0.3 % in J.
  **None is shown to be the best possible.** A longer search would likely gain about 1 % more (an estimate).
- **Not converged, and so not here:** the audit's `anti_{A,B,C,D}_40000.txt` (119 to 173 kicks) and
  `anti_D_80000.txt` (28 kicks), in `docs/audit_2026-12-28/onebit/patterns/`. Each 40,000-bit one costs 2 to 6 %
  more than its row's 16,000-bit one, which a longer pattern is not expected to (an expectation, not a proof). They are the ones with a 4 µs alias,
  so they are worth a long run: `design.py --band D --bits 40000 --load <that file> --seconds 600`.

## Running it

    ~/.local/micromamba/envs/em/bin/python sim/patterns_antiperiodic/test_antiperiodic.py     # 61 checks, about 10 s
    ~/.local/micromamba/envs/em/bin/python sim/patterns_antiperiodic/test_antiperiodic.py --structure-only
    ~/.local/micromamba/envs/em/bin/python sim/patterns_antiperiodic/metrics.py               # writes metrics.json
    ~/.local/micromamba/envs/em/bin/python sim/patterns_antiperiodic/metrics.py --check
    nice -n 19 ~/.local/micromamba/envs/em/bin/python sim/patterns_antiperiodic/design.py --band D --bits 16000 --seconds 52

- **The test fails** if a file is not exactly q followed by -q, if a line of the duty-cycle term lands on a comb
  line, if a harmonic of 62.5 MHz does, if the length breaks the monitor's rule, or if `metrics.json` is not what
  the code computes now. Five wrong patterns are planted and each must be caught.
- **The cost needs the rows' simulated filters,** `build/integrated_filters_curves.npz` (not in git). The scripts
  look in this repository's `build/` and then in the sister repository's beside it. `--structure-only` needs
  numpy alone.
- **`sim/pattern_gen.py` `measure()` got one optional argument for this, `lines=2`** (odd lines only). Without it
  the function is as it was: the shipped patterns' fresh numbers equal DroneChirp-TXR's stored
  `build/pattern_gen.json` to 1e-9 (the test compares them). DroneChirp-ECP5's own `build/pattern_gen.json` is of
  five hours earlier and describes other patterns for rows B, C and D.
- **To add a pattern:** `design.py` writes into `build/patterns_antiperiodic/`. Copy the file here, add its line to
  `CANDIDATES` in `metrics.py`, run `metrics.py`, then the test.
