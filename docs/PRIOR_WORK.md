# What this board starts from

DroneChirp-TXR came out of one Claude Code session (2026-11-21 and 22). Before this board was
started, the session measured FPGA transceivers on the bench and studied whether one could
replace the RFSoC 4x2 on the drone. This page keeps what the board needs from that work. The
measurement projects stay where they are (they are the bench record); the drone-transmitter
study moved here.

| What | Where it is now |
|---|---|
| The 1-bit transmitter study: line spectra of bit patterns, the designed 6000-bit pattern, what the reference clock and the coherence schemes need | [`study/ONEBIT_TRANSMITTER_STUDY.md`](study/ONEBIT_TRANSMITTER_STUDY.md), [`../sim/onebit_spectra.py`](../sim/onebit_spectra.py), [`../sim/designed_6000.txt`](../sim/designed_6000.txt), [`images/onebit_spectra.png`](images/onebit_spectra.png) |
| A worked transmitter design and its comparison with the RFSoC 4x2 payload | [`study/TRANSMITTER_DESIGN_VS_RFSOC.md`](study/TRANSMITTER_DESIGN_VS_RFSOC.md) |
| What the ground RFSoC measures from each transmitter: aliasing, sidelobes, crest factor | [`../sim/link_quality.py`](../sim/link_quality.py), [`study/link_quality.out`](study/link_quality.out) |
| Brain-1 GTP measurements: raw mode, swing, eye scans, the two-board reply | `Quantum-FPGA/Brain-1_Jason/README.md` (the Quantum-FPGA repository; not copied) |
| ZCU102 GTH measurements (the transceiver a Kria K26 has) | `Quantum-FPGA/ZCU102_Jason/README.md` |
| Roof-to-lab link comparison for CostasLink (not this board) | `CostasLink-PYNQ-Z2/docs/TRANSCEIVER_LATENCY.md` |

The study files were moved from `DroneSDR/fpga/transceiver_tx/` on 2026-11-22; a pointer was
left there. Their text still says "this directory" where it means DroneSDR's; the scripts now
run from `sim/` here.

## Measured on the bench

All on Opal Kelly Brain-1 boards (XC7Z012S-1, GTP quad 112) with SZG-DUALSFP pods and 1 m DAC
cables, and on a ZCU102 (XCZU9EG-2, GTH) with a 2 m DAC loop.

| Fact | Value | Consequence here |
|---|---|---|
| Brain-1 GTP top rate (-1 speed grade) | 3.75 Gb/s (DS187 table 87) | the bit rate of this board; 3.75 Gb/s x 1.6 us = 6000 bits, the ground RFSoC's 6400-sample window |
| GTP reference clock | comes **from the pod** on Port B (MGTREFCLK0 of quad 112, pins U9/V9); the Brain-1 has no transceiver oscillator of its own | this pod supplies it, so this pod sets the bit clock: lock it to the GPSDO here |
| Fabric clock | the Brain-1's fabric has no oscillator; it takes `FCLK_CLK0` from the processor | the bit clock must come from the transceiver's own PLL, i.e. from this pod |
| Lanes used by the SZG-DUALSFP | X0Y0 (SFP1) and X0Y1 (SFP2), each with TX and RX | two TX lanes for the two outputs; their two RX lanes are free for self-test |
| Single-ended pins on Port B | the DUALSFP uses ten (TX_DISABLE, RATE_SELECT, TX_FAULT, LOS, MOD_DEF0-2 for each cage) in bank 34 at 3.3 V | the PPS and the pod's control lines can reach the fabric directly |
| GTP output swing | 253 to 1074 mVppd differential in 16 steps (`TXDIFFCTRL`), 743 default | not used as the level control here (see the plan) |
| Eye at 3.75 Gb/s after 1 m of DAC cable | 0.66 UI wide, 204 of 252 vertical codes (lane 1) | the transmitter's own jitter is a fraction of a UI; plenty for a retiming flip-flop on the pod |
| Raw mode | no 8b/10b, TX buffer bypassed, a 20-bit word per `TXUSRCLK2`, `TXDATA[0]` first | the 6000-bit pattern is 300 words, played from a block RAM |
| GTH on a ZCU102 | error-free at 8.125, 12.5 and 16.25 Gb/s (the last needs emphasis); a Kria K26 accepts up to 12.5 | the higher-rate option the Kria question in the plan is about |
| Two-board reply, Brain-1 | 151 ns, 228 million replies, none wrong | latency is not a goal of this board |

## Concluded by calculation

From [`study/ONEBIT_TRANSMITTER_STUDY.md`](study/ONEBIT_TRANSMITTER_STUDY.md) and
[`study/TRANSMITTER_DESIGN_VS_RFSOC.md`](study/TRANSMITTER_DESIGN_VS_RFSOC.md). None of this was
measured on a spectrum analyzer.

- **A 1-bit pattern at 3.75 Gb/s is a good probe signal for 300-1500 MHz.** The designed 6000-bit
  pattern puts 66 % of its power in band, and its effective level (the harmonic mean of the line
  powers, which sets the noise on the measured response) is 57 % of the power: 2.4 dB below an
  ideal flat probe. It has 22-23 dB notches at GPS L1, L2 and L5 and 11.9 dB peak-to-peak ripple
  (1.6 dB rms).
- **Against the RFSoC DAC's Zadoff-Chu chirp it gives about 5 dB more effective signal** at the
  ground receiver (assumed scales: +4.6 dBm of square wave from the transceiver, +1 dBm for the
  DAC's full-scale sine).
- **Both transmitters need an output low-pass.** Without one, lines above 2 GHz fold back at the
  4 GSPS receiver and corrupt the measured response by about 9 degrees rms for a channel with a
  modest reflection. One 7th-order Chebyshev low-pass at 1.6 GHz takes that to 0.04 degrees.
- **GPS L1 needs a filter notch as well as the pattern's.** After the pattern's 23 dB, the level
  at L1 is within a few dB of a nearby GPS receiver's noise for 60-70 dB of antenna isolation. A
  further 25 dB or so from the analog filter puts it 20 dB under. A low-pass at the band edge
  alone does not: 1575 MHz is only 5 % above 1500.
- **Divide by a calibration run; do not correlate.** A plain cross-correlation shows the pattern's
  ripple as sidelobes about 8 dB above the chirp's; the transfer function measured against a
  cabled run has no such penalty.
- **Jitter is not a problem:** 3 ps rms costs 0.003 dB of line amplitude at 1.5 GHz and scatters
  -31 dBc as noise that averages away.
- **Coherence:** the recommended scheme for a 1-bit transmitter is a reference antenna on a
  spare ground RFSoC ADC channel, dividing telescope by reference line by line, so the drone's
  clock and the transmitter's drifts cancel. Synchronous GPS L1 recording on the drone is the
  alternative; it does not see the transmitter's own delay drift.
- **The transmitter's output phase and level against temperature and supply were not measured.**
  This board is designed around that gap.

## Payload figures

| | RFSoC 4x2 payload | Brain-1 transmitter |
|---|---|---|
| Main board | 200 x 180 mm with heat sink and fan | 115 x 75 mm, 60.35 g |
| Supply | 12 V (10.7-13.3 V) | 4.5-18 V |
| Power | the chip alone "can dissipate more than 20W" (Real Digital) | 2.27 W in the Zynq (Vivado estimate, design `brain1_gtp_3g75_lowlat16`) |
| GPSDO | Leo Bodnar LBE-1421: outputs 1 Hz-800 MHz (OUT1, or PPS) and 1 Hz-1.4 GHz (OUT2), 3.3 V CMOS into 50 ohm, USB-C 5 V 250 mA max, 69 x 40 x 12 mm | the same |
| Antenna | Aaronia BicoLOG 30100 (in `DroneSDR/GPS-RTK-ZED-F9P-playing/Phase_Coherence_Schemes.md`) | the same |
