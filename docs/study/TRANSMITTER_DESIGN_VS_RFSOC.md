# A 1-bit transceiver transmitter for the drone: a design, and how it compares with the RFSoC

Written 2026-11-22 by Claude (Fable 5.2), following [`README.md`](README.md), in
answer to Jason's request:

> Go through the exercise of designing a transceiver based drone transmitter
> with GPSDO-derived clock and possibly synchronous GPS baseband recording or
> some other coherence scheme. Compare your best 1-bit transceiver based
> design to the RFSoC based design in all relevant metrics, including size,
> weight, power, quality of the resulting correlation (assuming an RFSoC
> based receiver), quality of the phase coherence, etc.

**Which telescopes (added 2026-11-25).** Jason is targeting many radio telescopes. The initial set this must work for
is CHORD (the first target), CHIME, the low-frequency telescopes (EDGES, MIST, PRIZM, REACH, SARAS, HERA, OVRO-LWA,
ALBATROS and their like) and DSA-2000. The board that builds this, ~/pcbs/DroneChirp-TXR, now spans 10-1875 MHz in four
switched rows, one aimed at each (README.md there). This study's 300-1500 MHz was the first ask.

This is a paper design. The transceiver and its gateware are proven on the
bench at 3.75 Gb/s (`Quantum-FPGA/Brain-1_Jason`); the signal figures are
calculated ([`onebit_spectra.py`](onebit_spectra.py),
[`link_quality.py`](link_quality.py)); board sizes and supplies are from the
makers' documents; anything marked "estimate" is mine. Nothing was measured on
a spectrum analyzer or flown.

## The answer

**The transmitter is the easy half and a 1-bit one is good enough.** On the
ground RFSoC it gives the same measurement as the DAC, with about 5 dB more
signal by calculation, from a payload roughly a quarter of the board area and
an estimated quarter of the power or less.

**The better coherence scheme for it is on the ground, not on the drone.** Give
the ground RFSoC a reference antenna on a spare ADC channel and take the ratio
of telescope to reference. The drone's clock then cancels, along with the
transmitter's own drifts, and the drone needs no receiver, no GPS recording and
no shared-clock sampler. Synchronous GPS L1 recording on the drone is possible
with a GNSS front-end chip and is kept as an option.

**Where the RFSoC stays ahead:** it can null GPS L1, L2 and L5 by 60 to 75 dB
in the waveform where a bit pattern manages about 23 dB, it has the ADC that
the GPS-recording scheme wants already on the same clock, and its transmitted
spectrum is known from arithmetic where the 1-bit one has to be calibrated.

## 1. The design

```mermaid
flowchart LR
    ANT_G["GNSS antenna"] --> SPL["splitter"]
    SPL --> F9P["ZED-F9P<br/>RTK position, PPS"]
    SPL --> LBE["LBE-1421 GPSDO"]
    SPL -. option .-> FE["GNSS front end<br/>(MAX2771 class)"]
    LBE -- "OUT2: 125 MHz" --> REF["transceiver<br/>reference clock"]
    LBE -. "OUT1: 8-44 MHz" .-> FE
    subgraph B1["Brain-1 + SZG-BRK-TXR"]
        REF --> PLL["GTP PLL x15"]
        PLL --> SER["serializer<br/>3.75 Gb/s"]
        MEM["6000-bit pattern<br/>memory"] --> SER
        PS["ARM, Linux:<br/>control, logging"]
    end
    F9P -- PPS --> PS
    FE -. "2-bit I/Q" .-> PS
    SER --> BAL["balun"] --> BPF["band-pass<br/>300-1500 MHz"] --> NOTCH["L1 notch"] --> ATT["attenuator<br/>(or amplifier)"] --> ANT["probe antenna"]
```

| Block | Choice | Why |
|---|---|---|
| FPGA and transceiver | Opal Kelly Brain-1 with the SZG-BRK-TXR (U.FL) pod; one GTP lane at 3.75 Gb/s | Jason's stated choice; the gateware exists and is error-free at this rate |
| Reference | Leo Bodnar LBE-1421, output 2 set to 125.000 MHz, into the pod's reference-clock input | The GPSDO already flown. It synthesizes 125 MHz itself, so no LMK04828 or LMX2594. 30 x 125 MHz is the bit rate |
| Pattern | The designed 6000-bit pattern ([`designed_6000.txt`](designed_6000.txt)), from a memory in the fabric, repeated | 6000 bits at 3.75 Gb/s is 1.6 us: today's 6400-sample ground window, unchanged. 66 % of its power is in band and it carries 22 dB notches at L1, L2 and L5 |
| Output | One lane's differential pair through a balun | +4.6 dBm of square wave at the largest swing (data-sheet figure), 16 steps down to a twentieth of that |
| Filter | Low-pass with at least 60 dB above 2 GHz, a high-pass near 250 MHz, and a notch of 25 dB or more at 1575 MHz | Section 3 |
| Level | A fixed attenuator, as planned for the RFSoC; an amplifier only if a far-field flight needs it | The coherence note already asks for 20 to 50 dB of attenuation to protect GPS |
| Time tag | The F9P's PPS into the fabric; latch the pattern's bit position at each edge and log it | After each reset the pattern starts at an arbitrary bit. The tag ties it to GPS time, to one bit (267 ps) if sampled by a spare transceiver receiver |
| Control and logging | Linux on the Zynq's ARM core, to the SD card | As on the bench |
| Option: synchronous GPS | A GNSS front end such as the MAX2771, reference from LBE output 1, 2-bit I/Q into fabric pins, packed to the SD card at about 4 MB/s | Section 2, scheme B |

Things that have to be checked before buying:

- **How the SZG-BRK-TXR gets its reference clock.** Its page does not say;
  its schematic is behind a login. The TXR4 version has a 125 MHz oscillator
  with an external input selected by moving capacitors. If the TXR2 pod has
  no external input the design needs a different pod or a small board.
- **The level into the reference input.** The LBE gives a 3.3 V square wave;
  the transceiver wants a few hundred millivolts, differential, AC-coupled.
  An attenuator and a balun, or one side driven and the other grounded
  through a capacitor.
- **Whether the LBE's two outputs are coherent with each other.** Its maker
  does not say. Scheme B depends on it.

## 2. Coherence: three schemes for this transmitter

Whatever the scheme, the transceiver must run from the GPSDO: folding 5 ms
coherently needs the two ends' frequencies to agree to about 5 parts in 10^9,
which two LBE-1421s do and a free-running pod oscillator does not.

**A. A reference antenna on the ground (recommended).** The ground RFSoC has
four ADCs and uses two. Put a small wide-beam antenna with a clear view of the
drone on a third, folded by the same accumulator on the same clock, and form
(telescope) / (reference) line by line.

- The drone's clock error, its wander over the flight, the transmitter's
  delay drift with temperature and the pattern's start position are all
  common to the two channels and cancel. So does the ground clock.
- What it needs instead: the reference antenna's position and its phase
  pattern over the directions the drone flies (the coherence note's section
  on reference phase centres applies as written), and the drone's position,
  which every scheme needs.
- Its noise is not a limit: at 270 m with small antennas each line has about
  40 dB of signal-to-noise per 5 ms dump, and 1880 lines fix a common delay
  to under 0.1 ps (calculated).
- Reflections from the ground reach the reference antenna too. With 1.2 GHz
  of bandwidth the response resolves to under a nanosecond, so a reflection
  more than a nanosecond late can be gated out, as the note argues for its
  Scheme 3.
- It has to see the drone for the whole scan. Behind the dish it will not;
  that may need two reference antennas.

This is the "holographic configuration" the coherence note mentions for a
reference dish, with a small antenna instead. It works equally with the
RFSoC as the transmitter.

**B. Record GPS L1 on the drone, on the transmit clock (the note's Scheme 4).**
A front-end chip does what the RFSoC's spare ADC would: the MAX2771 takes an
8 to 44 MHz reference and gives 1- to 3-bit samples on a clock derived from
it. Reference it from the LBE's other output and both the transmit bits and
the GPS samples descend from one oscillator.

- Two bits cost GPS about half a decibel against many bits. Not a concern.
- The transmit clock and the sample clock come through different
  synthesizers (the LBE's two outputs, the transceiver's PLL, the front
  end's), so their slow relative phase is not guaranteed. The RFSoC has the
  same structure (separate converter-tile PLLs behind the LMK and LMX), but
  there it has been exercised; here it has not.
- The transmitter's own delay drift is not seen by a GPS recording in either
  design.

**C. The transceiver's receiver as the GPS sampler.** With its clock recovery
held, a GTP receiver is a 1-bit sampler at 3.75 GS/s on the very PLL that
transmits, which removes the two-synthesizer question. It needs about 95 dB
of gain ahead of it. I have not run a GTP this way; it is an experiment, not
a design.

## 3. The signal at the ground RFSoC

[`link_quality.py`](link_quality.py) sends both transmitters through the same
output filter and a test channel into a receiver that samples at 4 GSPS and
folds 6400 samples. Power scales are assumed: +1 dBm for the DAC's full-scale
sine, +4.6 dBm for the transceiver.

| | RFSoC DAC, Zadoff-Chu | Transceiver, designed bits |
|---|---|---|
| Power in 300-1500 MHz | -2.6 dBm | +2.7 dBm |
| Effective level per line (what sets the noise on the result) | -35.4 dBm | -30.6 dBm: **4.8 dB better** |
| Signal-to-noise per line per 5 ms dump, 270 m, small antennas | 35.5 dB (0.7 degrees) | 40.3 dB (0.4 degrees) |
| Error from aliasing, **no output filter** | -14 dB, 9 degrees rms | -13 dB, 9 degrees rms |
| Error from aliasing, one 7th-order low-pass at 1.6 GHz | -58 dB, 0.05 degrees | -61 dB, 0.04 degrees |
| Crest factor at the receiver's ADC | 5.8 dB | 8.2 dB |
| Cross-correlation with the reference, far sidelobes | -49 dB rms | -40 dB rms as a plain correlation; identical to the DAC's once divided by the reference |
| Loss to 3 ps rms of jitter at 1.5 GHz | none worth counting | 0.003 dB |
| Level at GPS L1 relative to the in-band lines | 60 to 75 dB down by design (the note's figure) | 23 dB down by design |

- **The 1-bit signal is not the weaker one.** A square wave at the
  transceiver's full swing carries more power than the DAC's chirp at full
  scale, and that outweighs putting a third of it out of band. If the DAC's
  real output differs from the assumed +1 dBm, move the comparison by the
  same amount.
- **Both need an output filter, and today's transmitter has none.** Lines
  above 2 GHz fold back into the band at the 4 GSPS receiver: the DAC's
  images as much as the bit stream's sidebands. Unfiltered, either one
  corrupts the measured response by about 9 degrees rms for a channel with a
  modest reflection, unless the receive chain happens to stop those
  frequencies. One good low-pass removes it for both.
- **GPS L1 is where the bit stream is worse.** After its own 23 dB notch, the
  pattern's level at L1 would still be within a few decibels of the GPS
  receiver's noise for 60 to 70 dB of isolation between the antennas. A
  further 25 dB or so from a notch filter puts it 20 dB under. A low-pass at
  the band edge does not do this job, for either transmitter: 1575 MHz is
  only 5 % above 1500.
- **The ADC needs 2.4 dB more headroom**, which costs that much
  signal-to-noise only if the receiver is limited by its converter.
- **Process by dividing by the calibration, not by correlating.** A plain
  cross-correlation shows the pattern's 1.6 dB of ripple as sidelobes 8 dB
  higher than the chirp's. The measured transfer function has no such
  penalty.

## 4. The two payloads

| | RFSoC 4x2 payload (today) | Transceiver payload (this design) |
|---|---|---|
| Main board | 200 x 180 mm, with heat sink and fan | 115 x 75 mm, 60 g, plus a pod |
| Mass of the electronics | not stated by the maker; the whole payload is 1066 g in the eCalc notes | 250 to 300 g with GPSDO, filters, cables and a plate (estimate) |
| Supply | 12 V (10.7 to 13.3 V) | 4.5 to 18 V: a 3- or 4-cell battery directly |
| Power | the manual says the chip alone can exceed 20 W; board total not stated. Its supply monitors would give the real figure | about 5 W: 2.3 W in the chip by Vivado's estimate, the rest of the board, 1.25 W for the GPSDO (estimate, not measured) |
| Clock chain to configure | LMK04828, a 160 MHz VCXO, two LMX2594, the converter PLLs, at every boot | the GPSDO and one PLL inside the transceiver |
| Cost of what flies | about $2,150 for the board, plus the GPSDO | about $800: $450 board, $50 pod, $294 GPSDO |
| Transmit signal | any waveform, 14 bits | any bit pattern |
| Spectral nulls | 60 to 75 dB | about 23 dB, plus analog filters |
| Transmitted spectrum known | from the samples, to first order | only from a calibration run through the real filter |
| Receiver on the same clock | four 14-bit ADCs | none; a front-end chip, or scheme A |
| Flight time on the Tarot X6, 16 Ah | 17.3 min (eCalc notes) | about 20 min by interpolating the same notes; the larger gain is a smaller airframe |

**Phase coherence.**

| | RFSoC transmitter, GPS recorded on the drone (the present plan) | This transmitter with a ground reference antenna | This transmitter with a GNSS front end |
|---|---|---|---|
| Reference oscillator | LBE-1421 | the same | the same |
| Within one dump | 0.09 to 0.92 ps rms between two LBE-1421s (measured, GPSDO-comparison) | the same reference; the transceiver's PLL adds picoseconds of jitter that cost nothing (section 3) | the same |
| Across a flight (172 ns rms uncorrected over an hour, measured) | removed afterwards from the GPS carrier phase: 3 to 10 ps by the note's estimate | cancels in the ratio | as the RFSoC's scheme, in principle |
| Transmitter delay drifting with temperature | not seen by the GPS recording | cancels in the ratio | not seen; unmeasured for a transceiver |
| Synthesizers between the GPS samples and the transmit clock | converter-tile PLLs | not applicable | three, untested together |
| What then limits it | the drone's position (36 degrees at 1.5 GHz in the note) | the drone's position, and the reference antenna's calibration | the drone's position |

## 5. What is not known

1. The SZG-BRK-TXR's reference-clock arrangement (section 1).
2. How the transceiver's output phase and edge shape move with temperature
   and supply. One degree at 1.5 GHz is 1.85 ps. Scheme A does not care;
   schemes B and C do.
3. The real output spectrum and the real filter. Everything in section 3 is
   calculated.
4. Whether a reference antenna can see the drone over the whole scan at the
   telescope in question.
5. The RFSoC payload's actual mass and power, for the comparison: weigh it,
   and read its supply monitors.

## 6. Order of work

1. Read the pod's schematic; get 125 MHz from an LBE-1421 into a Brain-1's
   transceiver and confirm the bit rate is exactly 30 times it.
2. Add the pattern memory and a 12-bit LFSR to the transmit menu
   (`Quantum-FPGA/Brain-1_Jason/rtl/gtp_lane.v`).
3. Cable the output through an attenuator into the ground RFSoC, both on
   GPSDOs, and fold it with the existing accumulator. Compare the line
   amplitudes with [`onebit_spectra.py`](onebit_spectra.py) and watch the
   phase for an hour while warming the board.
4. Split that signal into two ADC channels with different cable lengths and
   form the ratio: scheme A's cancellation on the bench, before any antenna.
5. Filters and a spectrum analyzer, then radiate.

## Sources

- [`link_quality.py`](link_quality.py), [`link_quality.out`](link_quality.out);
  [`onebit_spectra.py`](onebit_spectra.py).
- RFSoC 4x2 reference manual and mechanical drawing, Real Digital
  (<https://www.realdigital.org/hardware/rfsoc-4x2>): 200 x 180 mm, 12 V, "can
  dissipate more than 20W", LMK04828, 160 MHz VCXO, LMX2594.
- Opal Kelly Brain-1 specifications
  (<https://docs.opalkelly.com/syzygy-brain-1/specifications/>): 115 x 75 mm,
  60.35 g, 4.5 to 18 V.
- Leo Bodnar LBE-1421
  (<https://www.leobodnar.com/shop/index.php?main_page=product_info&products_id=399>):
  outputs to 800 MHz and 1.4 GHz, 5 V 250 mA, 69 x 40 x 12 mm, $294.
- MAX2771 data sheet (<https://www.analog.com/en/products/max2771.html>):
  8 to 44 MHz reference, 1 to 3 bit outputs.
- This repository: `MechanicalSpring2025/eCalcTutorial.txt` (payload mass,
  flight times), `GPSDO-comparison/` (the LBE-1421 measurements),
  `GPS-RTK-ZED-F9P-playing/Phase_Coherence_Schemes.md` (the schemes, the
  attenuation plan, the notch depths, the reference phase-centre section).
- Prices of the Brain-1 and the RFSoC 4x2 are those quoted in
  `~/pcbs/CostasLink-PYNQ-Z2/docs/REVB_DESIGN_SPACE.md`.
