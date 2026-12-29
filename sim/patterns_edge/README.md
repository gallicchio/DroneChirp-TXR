# Edge-clean patterns (2026-11-24, CLAUDE_CODE_CHAT.md Prompt 24)

Twelve patterns from `sim/pattern_gen.py`, one per band and line rate. Each file is the bits, first on the wire first,
in the format of `sim/pattern_A.txt`. All have a 1.6 µs period (625 kHz lines), with GNSS L1/L2/L5 (and, in the
files of 2026-11-25 13:41, B1 and G1; `D_12g5.txt` excepted, see Results) notched ±12 MHz
where in band.

- `<band>_3g75.txt`: 6000 bits, for the Brain-1 (its XC7Z012S-1 GTP stops at 3.75 Gb/s). Load with `python3 gateware/sw/dctx.py pattern load
  sim/patterns_edge/D_3g75.txt -p 0`.
- `<band>_5.txt`: 8000 bits; `<band>_12g5.txt`: 20000 bits. These are for a faster platform (docs/research/LINE_RATE.md).

## Four cautions from the audit of 2026-12-28

From the topic concept, DroneChirp-ECP5 `docs/audit_2026-12-28/concept/` (`REPORT.md` findings 4, 6 and 21; `comb.py`,
`comb_regions.py` and their `.txt`). Computed, not measured. No new pattern was designed there.

**1. Row A's pattern puts as much power above 200 MHz as in a 50-200 MHz array's band.**
- `A_5.txt` fills 10 to 350 MHz. Of the wave's power 36.1 % is in 50-200 MHz. The lines from 200 to 350 MHz carry
  0.8 dB less than that band, and those from 10 to 50 MHz 5.6 dB less.
- The BicoLOG's gain from 200 to 350 MHz (-7 to +0.5 dBi) is 15 to 30 dB above its gain from 50 to 100 MHz (-30.5 to
  -18.5 dBi, its data sheet). So what a low-band array receives is mostly the lines above 200 MHz.
- **If the array's front end passes them, they set its linearity and add nothing.** docs/CAMPAIGN.md section 8 has
  the levels.
- A pattern for one low-band array (its band, its channel grid, more of the power at the low end) does not exist.
  `A_3g75.txt` is designed the same way; it was not computed.

**2. These patterns are on CHIME's and CHORD's sampling grids too, and are not on their channel centres.**
- 625 kHz goes 1280 times into CHIME's 800 MS/s and 5120 times into CHORD's 3.2 GS/s. So every alias and every
  converter-interleaving image of a line falls exactly on another line, as for the instrument patterns
  (sim/patterns_instrument/README.md has the numbers and the off-grid remedy).
- `B_5.txt` at CHIME's digitiser: -18.6 dB folds into the band in all, and at the worst line (799 MHz) the folded
  power is 4.3 dB over the line itself. `CHIME_5g.txt` gives -51.8 dB and -34.7 dB. Row B's pattern is not CHIME's.
- A line falls every 1.6 CHIME channels and every 3.2 CHORD channels, at varying offsets. A line half a channel off
  centre is 6.1 dB down in a 4-tap filter bank.

**3. The notch depths in the table below are older than the shipped files, and name no definition.**
- The shipped files give, as the mean of the lines within ±12 MHz of the carrier over the mean in-band line:

  | file | L1 | L2 | L5 |
  |---|---|---|---|
  | `C_5.txt` | -24.1 dB | -23.3 dB | -25.0 dB |
  | `D_5.txt` | -23.2 dB | -22.6 dB | -23.7 dB |
  | `C_3g75.txt` | -20.9 dB | -22.3 dB | -22.0 dB |
  | `D_3g75.txt` | -22.1 dB | -22.3 dB | -23.6 dB |

- The one-bit topic of the same audit (DroneChirp-ECP5 `docs/audit_2026-12-28/onebit/`, `REPORT.md` finding 10, `pattern_metrics.py`)
  found the cause: the 5 Gb/s files of rows B, C and D were written five hours after this table. The files have five
  notches on C and D and two on B, and -34.2, -19.0 and -34.8 dB out of band where the table says -34.6, -22.5 and
  -39.5 dB. Row A's line agrees.
- **State the definition beside any notch depth:** which lines, over what.

**4. All twelve repeat every 1.6 µs,** short of the 4 µs that docs/research/JACOBS_2026_REQUIREMENTS.md asks for (H1:
20,000 bits at 5 Gb/s, 15,000 at 3.75 Gb/s). A reflector more than 240 m away folds back into the delays measured.

![after the filter](../../docs/images/patterns_edge/post_filter.png)

## The two techniques

- **Flat-band design** (`sim/onebit_spectra.py` `design()`, 2026-11-22): in-band flatness and the GNSS notches only.
  Its quantization noise therefore piles up right beside the band edges, where the filter is weakest.
- **Filter-weighted design** (`sim/pattern_gen.py`, 2026-11-24): the same, and it also minimises the out-of-band noise
  the row's filter passes.

`pattern_gen.py` weights every out-of-band line by what the row's own filter (A-1, B-1, C-7, D-7 now; from
sim/integrated_filters) leaves of it. That counts all the line's aliases out to 4 fb, and the 97.5 % boards' envelope.
So the noise goes where the filter is strong.
- **The search:** exact single-bit flips, each evaluated in O(1) for the quadratic terms and O(lines in band) for the
  in-band term, from alternating-projection starts. Then iterated local search until a time limit.
- **The sweep:** the out-of-band and notch weights, 10 candidates a case, all kept in build/pattern_gen_bits.json.
- **The choice** (`choose()`):
  - at most 1 dB of in-band efficiency lost against the flat-band design, since the pod's attenuator sets the level anyway;
  - every GNSS notch within 0.5 dB of the flat-band design's depth, or deeper;
  - then the lowest post-filter noise, plus 5 dB for each dB of efficiency given up.

## Results

**Brought up to date on 2026-12-28** (the audit's topic one-bit, DroneChirp-ECP5 `docs/audit_2026-12-28/onebit/`,
`readme_tables_check.py` -> `results/readme_tables_check.json`; computed, nothing measured).
- **Nine of the twelve rows of the table were older than their files:** every row of B, C and D. Those nine files
  were written again on 2026-11-25 at 13:41, for row D's D-7 chain, for notches at BeiDou B1 and GLONASS G1, and for
  notches up to 150 MHz above a row's top edge (`pattern_gen.py` `GNSS_GUARD`). The table was of 08:08. The rows of A
  were right.
- **The table now holds the shipped files' numbers.** `pattern_gen.py` `measure()` on each of the twelve files
  equals the stored entry of DroneChirp-TXR's `build/pattern_gen.json` (difference 0); the flat-band column is that
  file's. DroneChirp-ECP5's own `build/pattern_gen.json` is the older run. The old rows are kept in
  `results/patterns_edge_readme_table_before.json` of that audit folder.
- **`D_12g5.txt` is the flat-band design, not a filter-weighted one.** It has no notch at B1 (-12.7 dB) or G1
  (-10.7 dB), and -25.8 dB out of band where the filter-weighted candidates within 1 dB of its efficiency reached
  -36.4 to -46.6 dB with all five notches at -26 to -33 dB. `choose()` returns the flat-band design when no candidate
  passes its rules. Here all ten missed the rule "every notch within 0.5 dB of the flat-band design's" at L1 or L5,
  which the flat-band design made 32 dB deep: three of them by 0.14, 0.18 and 0.42 dB
  (`results/D_12g5_choice.json` of that audit folder). No board here plays 12.5 Gb/s. Not redesigned.
- **A notch depth here is** the mean power of the lines within 12 MHz of the carrier, over the mean power of the
  used in-band lines. Caution 3 above was written against the old table; its numbers for the shipped files are the
  ones the table has now.
- **The filters are now** A-1, B-1, C-7 and D-7 (`pattern_gen.py` `BANDS`), not the C-6 and D-5 or D-6 named in
  places below.
- **For 5 Gb/s there are candidates of another form,** a pattern followed by its own inverse, in
  `sim/patterns_antiperiodic/`: beside these files, not in their place.

**Rows C and D changed on 2026-11-25 (Prompt 32):** C is C-7 (650-1875 MHz) and D is D-6 (200-1500 MHz, CHORD's row).
Their rows below are the redesign for those chains (`python3 sim/pattern_gen.py --bands C,D`). The patterns for C-6
and D-5 are kept in build/patterns_edge_before_C7_D6/, and their table in build/pattern_gen_before_C7_D6.json.
- **D now has no images** above its 1500 MHz edge.
- **C at 3.75 Gb/s is still image-limited** at its 1875 MHz top: post_all -10 dB.

All after the row's filter, over the power in the band:
- **All out-of-band:** everything outside the band. This is the figure to compare across rates.
- **Noise alone:** without the images of in-band lines (fb - f), which no pattern can move; only the rate can. This is
  what the generator was choosing on.
- **Max noise line:** the strongest out-of-band noise line, over the mean in-band line.

**Why noise alone can look worse at a faster rate** (Prompt 26): at 3.75 Gb/s everything just above rows C and D is
images. So it is left out of "noise alone", and the metric counts only the quieter region below the band. At 5 Gb/s
that same region, just above the band where the filters are weakest, is noise and is counted. With everything
counted, faster is better in rows A, B and C, monotonically (C: -10.8, -19.0, -25.3 dB). Row D: -29.0, -34.8 dB, and
-25.8 dB at 12.5 Gb/s, where the file is the flat-band design. (Numbers of the shipped files, 2026-12-28; this line
said C: -9.0, -21.9, -28.6 dB and D: -14.5, -27.4, -30.2 dB, of the rows before 2026-11-25.)

**The 12.5 Gb/s patterns are the least converged.** They are 20,000 bits with 300 s each, against 6000 bits with
120 s: 17 to 47 search restarts against 39 to 109 (the shipped files; 24-76 against 49-195 before 2026-11-25).
More time would improve them a little.

| band | rate (Gb/s) | all out-of-band, flat-band → filter-weighted | noise alone (no images), flat-band → filter-weighted | max noise line, flat-band → filter-weighted | in-band efficiency, filter-weighted vs flat-band | GNSS notches, flat-band → filter-weighted |
|---|---|---|---|---|---|---|
| A | 3.75 | -22.3 → **-41.8 dB** | -22.3 → -41.8 | -3.7 → -27.7 | -0.17 dB | - |
| A | 5 | -24.3 → **-42.9 dB** | -24.3 → -42.9 | -8.3 → -29.0 | -0.15 dB | - |
| A | 12.5 | -24.4 → **-50.1 dB** | -24.4 → -50.1 | -8.0 → -36.9 | -0.35 dB | - |
| B | 3.75 | -20.0 → **-30.5 dB** | -20.0 → -30.5 | -3.3 → -15.1 | -0.32 dB | L2 -22.6 → -25.7, L5 -23.1 → -24.8 |
| B | 5 | -21.0 → **-34.2 dB** | -21.0 → -34.2 | -2.1 → -20.0 | -0.73 dB | L2 -24.5 → -24.5, L5 -24.3 → -25.9 |
| B | 12.5 | -23.4 → **-40.8 dB** | -23.4 → -40.8 | -3.4 → -25.3 | -0.43 dB | L2 -31.3 → -32.0, L5 -31.5 → -34.7 |
| C | 3.75 | -10.0 → **-10.8 dB** | -19.4 → -28.5 | 2.4 → -10.7 | -0.57 dB | L1 -21.2 → -20.9, L2 -20.0 → -22.3, L5 -19.7 → -22.0, B1 -3.0 → -20.7, G1 -0.9 → -21.2 |
| C | 5 | -15.7 → **-19.0 dB** | -15.7 → -19.0 | -2.1 → -7.4 | -0.68 dB | L1 -24.2 → -24.1, L2 -22.4 → -23.3, L5 -21.9 → -25.0, B1 -2.5 → -23.8, G1 -0.5 → -24.5 |
| C | 12.5 | -19.0 → **-25.3 dB** | -19.0 → -25.3 | -5.1 → -12.6 | -0.65 dB | L1 -30.7 → -31.4, L2 -32.3 → -32.1, L5 -30.2 → -30.3, B1 -2.2 → -32.1, G1 0.1 → -31.8 |
| D | 3.75 | -20.8 → **-29.0 dB** | -20.8 → -29.0 | 1.4 → -9.8 | -0.84 dB | L1 -22.6 → -22.1, L2 -21.3 → -22.3, L5 -22.1 → -23.6, B1 -10.3 → -22.7, G1 -8.0 → -23.0 |
| D | 5 | -22.7 → **-34.8 dB** | -22.7 → -34.8 | -2.0 → -14.0 | -0.17 dB | L1 -23.5 → -23.2, L2 -23.0 → -22.6, L5 -24.0 → -23.7, B1 -10.2 → -24.1, G1 -8.1 → -22.4 |
| D | 12.5 | -25.8 → **-25.8 dB** | -25.8 → -25.8 | -3.2 → -3.2 | +0.00 dB | L1 -32.2 → -32.2, L2 -30.7 → -30.7, L5 -32.3 → -32.3, B1 -12.7 → -12.7, G1 -10.7 → -10.7 |

Row D at 12.5 Gb/s: both sides of each arrow are the flat-band design, which is what `D_12g5.txt` holds (see above).
It has no notch at B1 or G1.

- **Right beside the edges** (0-10 % out), after the filter, flat-band → filter-weighted:
  - A at 3.75: -13.5 → -34.5 dB above the band.
  - B at 3.75: -12.3 → -22.8 above, -9.1 → -23.0 below.
  - C at 3.75: -7.4 → -17.4 below.
  - D at 3.75: -4.1 → -16.6 below, -17.3 → -21.5 above.
  - (B, C and D are the shipped files' numbers, 2026-12-28.)
- **The images at 3.75 Gb/s in C are unchanged** at -10.9 dB in total, peaking at +0.5 dB just above 1875 MHz. They
  are the band's own copies, fixed by the rate (docs/research/LINE_RATE.md). Row D ends at 1500 MHz since
  2026-11-25 and has none to speak of (-58.9 dB). At 5 Gb/s and above they are below -59 dB after the filter in
  every row.
- **The L2 notch matters most at 3.75 Gb/s** (filter-weighted against flat-band): rows C and D have no hardware L2 notch, and the F9Ps logged L2 jamming.
  In the shipped files it is 2.3 dB deeper in C, 1.0 dB deeper in D and 3.1 dB deeper in B.

## Not done yet

- **These are single-channel patterns.** `sim/pattern_pair.py`'s two orthogonal flat-band patterns (even and odd lines, one a
  channel) would need the same edge weighting with the in-band lines restricted by parity. It is a small change to
  `setup()`. (2026-12-28: done for the odd lines at 5 Gb/s, as candidates and for another reason, in
  `sim/patterns_antiperiodic/`: `design.py` `setup()` there is that restriction. The even-line partner is not done.)
- **Everything is modelled:** the filters from sim/integrated_filters, the bits as ideal rectangles with 35 ps edges.
  Measure one on the first board.
