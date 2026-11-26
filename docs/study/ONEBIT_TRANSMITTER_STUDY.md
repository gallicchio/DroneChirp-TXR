# A raw gigabit transceiver as the drone's transmitter

Written 2026-11-21 by Claude (Fable 5.2) in answer to Jason's question:

> Flying an RFSoC 4x2 board is expensive and requires a huge drone. If we could
> send a sequence of raw bits through a transceiver (either this Brain-1 +
> DualSFP setup or something even smaller), and we could achieve the same goal
> of having a known signal from 300-1500 MHz to correlate against at the
> receiving telescope, we could fly a much smaller drone and fly for longer.
> [...] I wouldn't fly it with the SZG-DUALSFP card, but with the SZG-BRK-TXR
> SYZYGY Transceiver (TXR2) Breakout Peripheral with U.FL connectors that I
> might do some analog filtering and possibly amplification on.

**Which telescopes (added 2026-11-25).** Jason is targeting many radio telescopes. The initial set this must work for
is CHORD (the first target), CHIME, the low-frequency telescopes (EDGES, MIST, PRIZM, REACH, SARAS, HERA, OVRO-LWA,
ALBATROS and their like) and DSA-2000. The board that builds this, ~/pcbs/DroneChirp-TXR, now spans 10-1875 MHz in four
switched rows, one aimed at each (README.md there). This study's 300-1500 MHz was the first ask.

**A worked design and a comparison with the RFSoC payload are in
[`DESIGN.md`](DESIGN.md)** (2026-11-22).

Nothing here has flown or been on a spectrum analyzer. The spectra are
calculated ([`onebit_spectra.py`](onebit_spectra.py)); the transceiver facts
are from the bench work in `Quantum-FPGA/Brain-1_Jason` (two Brain-1 boards
at 3.75 Gb/s, raw mode, error-free). Each claim below says which it is.

## Answer

**Yes for the transmitted signal; the open question is the clock, not the
bits.** A 3.75 Gb/s bit stream is a good probe signal for 300-1500 MHz: within
2.4 to 3.4 dB of the ideal for the same output power, and the ground station
needs only a different window length. Three things decide whether it replaces
the RFSoC on the drone:

1. **The transceiver's reference clock must come from the GPSDO.** With the
   pod's own free-running oscillator the ground station cannot even fold the
   signal coherently, let alone keep phase. Whether the SZG-BRK-TXR lets you
   feed its reference from outside is not stated on its documentation page
   and has to be checked on its schematic.
2. **The preferred coherence scheme needs a sampler on the drone that shares
   the transmit clock** (Scheme 4 of
   [`Phase_Coherence_Schemes.md`](../../GPS-RTK-ZED-F9P-playing/Phase_Coherence_Schemes.md):
   record raw GPS L1 next to the measurement). A transceiver board has no
   ADC. Two ways round that are below; neither is tested.
3. **The analog filter does more work than with a DAC.** Half the power of a
   bit stream is outside the band, and GPS L1 sits 75 MHz above it.

For amplitude-only beam maps, which is what the current pipeline computes,
only item 1 and a filter are needed.

## What the bits can do

A transceiver is a 1-bit DAC. Whatever pattern it repeats is a known signal
with a line spectrum, exactly like today's chirp, and the measurement is the
ratio of received to transmitted amplitude at each line, so any known,
stable, non-zero line spectrum will do. What differs between patterns is how
much of the power lands on useful lines and how evenly.

![Line spectra of four bit patterns at 3.75 Gb/s](onebit_spectra.png)

| Pattern at 3.75 Gb/s | Bits | Ground window at 4 GSPS | Power in 300-1500 MHz | Effective | Ripple, peak to peak | Level at GPS L1 / L2 / L5 | Crest factor after a band-pass |
|---|---|---|---|---|---|---|---|
| 12-bit LFSR, one chip per bit | 4095 | 4368 samples (1.092 us) | 49 % | 46 % | 2.9 dB | -2 / -1 / -1 dBc | 9.4 dB |
| The same XOR a toggling bit | 8190 | 8736 | 49 % | 46 % | 2.9 dB | as above | 9.2 dB |
| 12-bit LFSR at 1.25 Gchip/s on a 937.5 MHz square subcarrier | 49140 | 52416 | 64 % | 29 % | 36 dB | -11 / -6 / -6 dBc | 8.9 dB |
| Sign of today's chirp | 6000 | 6400 (today's) | 71 % | 46 % | 19 dB | -11 / -1 / -1 dBc | 6.1 dB |
| **Designed 6000-bit pattern** | 6000 | 6400 (today's) | 66 % | **57 %** | 12 dB (1.6 dB rms) | **-23 / -22 / -22 dBc** | 7.8 dB |
| Today: Zadoff-Chu from the 14-bit DAC | | 6400 | 100 % | 100 % | 0 | none / in band / in band | 5.5 dB |

All calculated, with ideal square bits through a 4 GHz one-pole low-pass
standing in for the transmitter's edge speed.

- **Effective** is the number to compare. The noise on the measured transfer
  function at a line goes as one over that line's power, so a weak line costs
  more than a strong one gains. "57 % effective" means a perfectly flat
  signal with 57 % of the bit stream's power would measure equally well:
  2.4 dB below ideal. The plain LFSR is 3.4 dB below.
- **The ground station's window has to hold exactly one period**, and is a
  multiple of 16 samples. At 3.75 Gb/s that makes the pattern length a
  multiple of 15 bits. A 12-bit LFSR's 4095 bits fit (4368 samples); a 10-,
  13- or 15-bit LFSR does not. Any 6000-bit pattern fits today's 6400-sample
  window.
- **XORing a full-rate LFSR with a toggling bit does nothing to the
  spectrum**: the bits are still white and each bit is still a rectangle. A
  toggle (or any subcarrier) only moves the spectrum when the chips are
  slower than it, which is the third row and the "Option 3b" of
  `CrossSpectraIncludingNoise.ipynb`. For 300-1500 MHz that particular choice
  puts its first null at 312.5 MHz, inside the band.
- **The designed pattern** was found by search: start from the sign of a
  flat random-phase signal, then flip single bits while that improves the
  effective power and lowers the lines within 12 MHz of the three GPS
  carriers. It took seconds. A longer search, or a different trade between
  flatness and notch depth, will do somewhat better; this is not a limit.
  For CHIME's 400-800 MHz the same search gives 69 % in band, 66 %
  effective, 4.6 dB of ripple and -25 dBc at all three GPS carriers.
- **Bit rate.** Slower bits put more of the power in band but tilt it and
  leave more at L1; faster bits flatten it and waste more:

  | Bit rate, white bits | Power in 300-1500 MHz | Droop across the band |
  |---|---|---|
  | 2.5 Gb/s | 60 % | 5.7 dB |
  | 3.125 Gb/s | 57 % | 3.5 dB |
  | 3.75 Gb/s | 52 % | 2.3 dB |
  | 5.0 Gb/s | 43 % | 1.3 dB |

  3.75 Gb/s is the Brain-1's maximum and is a good place to be. At 2.5 and
  3.125 Gb/s no LFSR of a practical length fits the ground window; designed
  patterns still do.

**Output power** (from the transceiver's data sheet figures, not measured):
at its largest swing the Brain-1's GTP puts about 1.07 V peak to peak
differential into 100 ohm, 2.9 mW or +4.6 dBm in total, so about +2 dBm in
band through a balun, or 3 dB less from one U.FL of a pair with the other
terminated. The swing has 16 steps down to 0.25 V. The repository does not
record the RFSoC DAC's output power, so the two are not compared here.

**Jitter** is not a concern for the measurement: a few picoseconds rms of
random jitter at 1.5 GHz takes well under 0.1 % off a line and turns into
broadband noise that the coherent folding averages down.

## What is harder than with the RFSoC

**1. The reference clock.** Coherent folding over a 5 ms dump needs the
pattern period to match the ground window to a small fraction of a 250 ps
sample over those 5 ms: a frequency agreement of roughly 5 parts in 10^9. Two
GPS-disciplined LBE-1421s do that. A free-running crystal on a pod does not
(the two pods on the bench differ by 9 ppm). So the transceiver's reference
has to be the GPSDO:

- The LBE-1421's outputs are programmable, so it can supply the 125 MHz
  itself; no LMK04828 is needed. The GTP's reference input is differential
  and AC-coupled; a single-ended 3.3 V square wave needs attenuating and
  coupling into one side, or a balun.
- On the Brain-1 the reference reaches the FPGA only through the transceiver
  port, from the pod. The SZG-BRK-TXR4's page says it carries a 125 MHz LVDS
  oscillator and that external reference inputs on U.FL can be selected by
  moving four capacitors. **The SZG-BRK-TXR (TXR2) page says nothing about
  its reference clock.** Check its schematic before buying on this plan.

**2. Something on the drone has to sample on the transmit clock.** Scheme 4
works because the GPS L1 recording and the measurement signal share one
clock, so the clock's wander cancels. Two candidates:

- *A GNSS front-end chip fed from the same GPSDO.* Parts such as the MAX2771
  take an external reference and deliver 2- or 3-bit samples at a rate
  derived from it, straight into ordinary FPGA pins. Small, cheap, and how
  software GPS receivers are normally built. The transmit clock and the
  sample clock then come from one oscillator through two PLLs, which is
  also true of the RFSoC's separate converter tiles.
- *The transceiver's own receiver as a 1-bit sampler.* With its clock
  recovery held, a GTP receiver samples at 3.75 GS/s on the transmit PLL.
  L1 at 1575 MHz is below its 1875 MHz Nyquist frequency, and 1-bit sampling
  costs GPS about 2 dB. It needs roughly 95 dB of gain and a filter ahead of
  the pin, and a down-converter in the fabric. No extra chip, but I have not
  run a GTP this way and its behaviour on a noise-like input is unknown.

The F9P's own carrier-phase output does not substitute: it calibrates the
F9P's oscillator, not the transmitter's (the "two-oscillator" section of the
coherence note).

**3. Filtering.** Between a third and a half of the power is outside the
band, from DC to past 4 GHz, including the drone's own 2.4 GHz links and
GPS L1 at -2 dBc for an LFSR. So:

- a 300-1500 MHz band-pass is not optional, and it has to be good;
- the pattern itself can take L1, L2 and L5 down by about 22 dB, against the
  60 to 75 dB the coherence note expects from zeroing DAC lines. The plan
  there, L1 only during measurement flights, already assumes L2 and L5 are
  lost, so this changes little;
- a dedicated L1 notch or a diplexer is needed in either architecture.
  The coherence note says "a 7th-order Chebyshev at 1.5 GHz provides roughly
  60-80 dB attenuation at 1575 MHz". By the Chebyshev formula it is 2 to 8 dB
  (1575.42 MHz is only 5 % above the cutoff), 13 dB at ninth order with 1 dB
  of ripple. That figure needs correcting there whichever transmitter flies.

**4. The transmitted spectrum has to be measured, not assumed.** With the DAC
the transmitted lines are the ideal chirp to first order. With a bit stream,
a filter and perhaps an amplifier, the amplitude and phase of each line are
whatever the hardware makes them: a cabled calibration run through the same
filter gives them, and how they move with temperature is unknown. One degree
at 1.5 GHz is 1.85 ps.

**5. Higher crest factor if the amplifier follows the filter**: 8 to 9 dB
against the chirp's 5.5 dB, so 2 to 4 dB more back-off in a linear amplifier.

## What is easier

- **Size and power.** One small FPGA board with a transceiver pod, a GPSDO,
  a filter. No 4 GSPS converters, no LMK and LMX clock tree to configure and
  verify at every boot (REVIEW.md SQ-01). I have no mass or power figures
  for either payload, so this note does not put a number on the saving.
- **The amplifier can saturate**, if it comes before the filter. The bit
  stream has a constant envelope, so a limiting amplifier loses nothing,
  runs at its best efficiency and needs no back-off. The filter then has to
  take the amplifier's full power and absorb or reflect the out-of-band
  half, and the amplifier has to be wide enough (roughly 0.1 to 4 GHz) not to
  reshape the bits.
- **Two lanes are two coherent transmitters** with independent patterns: two
  polarizations at once with different sequences, or a differential pair
  driving a balanced antenna without a balun.
- **The ground station is untouched** apart from `samples_in_window` (4368
  for the LFSR, 6400 for a designed pattern) and the reference used in the
  correlation.
- **Smaller still is possible.** Any FPGA with a 3 Gb/s or faster serializer
  will do: small Artix-7 or ECP5-5G modules exist at a fraction of the
  Brain-1's size. For CHIME's 400-800 MHz alone, the search above suggests a
  much slower serializer would be enough; not worked out here.

## What I would test first, on the bench

Everything needed is already on the bench in the Quantum-FPGA lab: two
Brain-1 boards with working 3.75 Gb/s raw-mode gateware
(`Quantum-FPGA/Brain-1_Jason`).

1. **Reference.** Confirm from the schematic how the SZG-BRK-TXR gets its
   reference clock, and drive the transceiver from an LBE-1421 at 125 MHz.
2. **Gateware.** Add a 12-bit LFSR and a 6000-bit pattern memory to the
   transmit menu (`rtl/gtp_lane.v`; the existing generators are 7, 15 and 31
   bits, none of which fits the ground window).
3. **Cabled comparison.** Transceiver output through an attenuator into the
   ground RFSoC's ADC, both on GPSDOs, with the existing accumulator: line
   amplitudes against the table above, and phase stability over an hour and
   over temperature, against the RFSoC's DAC as the source.
4. **Sampler.** Whichever of the two candidates in item 2 above: does a
   recording made on the transmit clock track GPS L1 in GNSS-SDR?
5. **Filter and emissions**, on a spectrum analyzer, before anything radiates.

## Sources

- [`onebit_spectra.py`](onebit_spectra.py): the table and figure;
  [`designed_6000.txt`](designed_6000.txt) is the designed pattern, first
  bit first.
- `sequence_notebooks/drone_run.py`, `zc.py`: today's waveform and window.
- `GPS-RTK-ZED-F9P-playing/Phase_Coherence_Schemes.md`: the coherence
  schemes, the GPS interference budget, the filter figure questioned above.
- `GPSDO-comparison/README.md`: the phase requirement and the LBE-1421.
- `Quantum-FPGA/Brain-1_Jason/README.md`: the Brain-1 transceiver bring-up,
  swing table, raw-mode patterns, error ratios.
- Opal Kelly documentation pages for the
  [SZG-BRK-TXR](https://docs.opalkelly.com/syzygy-peripherals/szg-brk-txr/)
  and [SZG-BRK-TXR4](https://docs.opalkelly.com/syzygy-peripherals/szg-brk-txr4/),
  read 2026-11-21.
