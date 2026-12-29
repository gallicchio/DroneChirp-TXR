# GNSS timing on DroneChirp-TXR: the front end, the sampler and the error budget

2026-11-23. A feasibility and design study for the hardware half of Jason's Prompt 14 (CLAUDE_CODE_CHAT.md). Use the pod's
two GTP receivers as one-bit GNSS samplers, so that the chirp's start time is known against GNSS time to tens of
picoseconds. The FPGA and software half is [GATEWARE.md](GATEWARE.md). The two documents share the **Interface** section
below.

**Nothing here is measured.** The numbers come from the scripts in [`sim/gnss_timing/`](../../sim/gnss_timing/), data
sheets and the measurements in `~/DroneSDR` that are cited. Where a number is an assumption, it says so, and section 6
lists what to measure first.

## Summary

**Verdict: feasible, with sampler A, an L1-only front end per lane, and two changes to the band plan.**

1. **Sampler A ties the GNSS measurement to the chirp.** A CML flip-flop beside each transmit flip-flop, clocked from the
   ADCLK944's spare outputs (Q1, Q3), samples the GNSS signal. The GNSS receiver-clock bias then measures the same
   3.75 GHz edges that launch the chirp. The GPSDO, the PLL and the fanout (and RC2.1's squarer; RC3 has none) are common to both and cancel.
   - **What is not common:** the transmit flip-flop's clock-to-Q against the sampler's aperture. It is bounded at
     3.8 ps over the zone's temperature and supply.
   - **A new measurement covers it.** The transmit bits are injected 20 dB under the noise at the sampler. Folding the
     received bits measures this difference to 0.04-0.07 ps in 1 s, at a cost of 0.04 dB to GNSS (section 1.5).
     That is the network as designed, in simulation. With the injection lines as routed it is 0.11-0.32 ps here
     and 0.10-0.77 ps on the ECP5 board, and three things can bias it (section 1.7, the audit of 2026-12-28).
   - **Sampler B (the GTP sampling the analog signal) does not tie the measurement to the chirp.** Its sampling clock
     runs through the transceiver reference path and the FPGA's PLL, which are outside the zone and reset to a new
     phase each time. Rejected.
2. **The one-bit loss is small: 0.56 dB, not 1.96 dB.** At 3.75 GS/s the L1 band is oversampled about 40 times. The
   arcsine-law calculation and a Monte Carlo agree to 0.02 dB (section 2.5).
   - Typical C/N0 after the loss is 42-50 dB-Hz for GPS and Galileo, 38-44 dB-Hz for BeiDou B1I.
3. **The front end per lane is one antenna's L1 group (1559-1606 MHz).** It is four Murata SAW filters and four
   Infineon BGA524N6 LNAs, 73 dB of gain less a pad, in the heated zone. All of these parts are JLCPCB stock.
   - Each lane costs about $8 in front-end parts, plus its NB7V52M sampler ($17-27).
   - It adds about 0.75 W to the zone.
   - The split costs almost nothing: about 0.02 dB of system noise figure on the ZED-F9P's path and on the pod's.
4. **Self-interference: the current band plan jams the drone's own ZED-F9Ps in bands C and D.** The F9P uses L1 and its
   "L2" band (GPS L2C, GLONASS G2, Galileo E5b, BeiDou B2I, 1197-1257 MHz).
   - **The cause.** Today's C and D patterns put their full in-band density into the L2 group. The filters pass it.
   - **At the jack** that is -103 to -108 dBm/Hz, against a thermal floor of -171.5 dBm/Hz at the antenna.
   - **The C/N0 loss** with typical on-drone isolation (55 dB):

     | band | L2-group C/N0 loss, typical isolation | poor isolation (32 dB) |
     |---|---|---|
     | D | 9.5-10 dB | 32 dB |
     | C | 14 dB | 36 dB |

   - **L1 is safe in every band.** The pattern's L1 notch and the filters keep L1/E1 53-89 dB under the band's level
     (GLONASS G1 35-45 dB).
   - **Band B is marginal.** Its 1-bit quantization noise above 1100 MHz is only 7-10 dB down, and its filter adds
     8-17 dB, so poor isolation costs 6-16 dB.
   - **The fix in C and D:** notch the whole L2 group in the pattern (about -17 dB, sim/gnss_timing/pattern_notch_check.py)
     and add the integrated-filter study's L2/L5 ceramic notches (about 21-23 dB above their pass-band loss). With
     both, the loss is at most 1.2 dB at poor isolation. Band B needs only the pattern's notch. With typical isolation,
     19 dB (D) to 24 dB (C) of attenuation is an interim alternative.
5. **The timing budget meets the target in RSS.** The clock's terms total 14 ps RSS after smoothing and 38 ps summed
   worst case; with the lever arm from the GNSS antenna to the transmit antenna, 22 ps and 55 ps. The RTK position
   target is 33-67 ps (section 4). Until the audit of 2026-12-28 this read 12 ps and 30 ps: the antenna's filter took
   20 ppm/C, the ionosphere was put at zero, and neither the lever arm nor the carrier's wind-up with yaw was in the
   table.
   - **The heading must be logged and subtracted:** a turn of yaw reads as 635 ps of clock (1.76 ps a degree). The
     totals take it corrected to 0.3 degrees.
   - **The largest terms are outside the pod:** the troposphere between ground and drone (it must be modelled with
     altitude), carrier multipath on the airframe, and the GNSS antenna's and cables' delay drift.
   - **The pod's own share is under 2 ps**, provided the front end sits in the heated zone. Outside it, its four SAWs
     would drift 30-60 ps.
   - **The RTK error partly cancels.** A vertical RTK error partly cancels in the phase the NF2FF uses when the clock is
     solved from the same position: 25 ps instead of 67 ps for 2 cm with the drone overhead.
6. **What the pod gains:**
   - two GNSS inputs, two front-end chains in shield frames and two samplers;
   - a 2:1 mux on the RX lanes that keeps today's loopback check;
   - a resistor injection network, a 2.8 V LDO, an F9P PPS input and two S-line controls.

   It needs about 22 mm more board length in the zone, and the thermal model must be rerun.

---

## Interface (shared with GATEWARE.md; this document owns the hardware side)

| # | Item | Definition |
|---|---|---|
| I1 | **Lanes** | GNSS mode: `RX0` carries sampler 0's output (antenna 1, beside transmit flip-flop A), `RX1` sampler 1's (antenna 2, beside flip-flop B). ("Sampler A" and "sampler B" elsewhere name the two architectures, not these parts.) Loopback mode: `RX0`/`RX1` carry the transmit flip-flops' 20 ohm taps, as today. As built (RC2.1, `hardware/checks/netlist.net`): **four TI HD3SS3212s, two a lane**, all switched together by `S_RX_SEL`. Each lane's RX mux (U711 lane 0, U811 lane 1) has its common side on the RX pair, the loopback on its B side and the sampler's Q/Q-bar on its C side; ahead of it a tap switch (U712 on lane 0, U812 on lane 1) takes the flip-flop's tap to the RX mux in loopback mode and to a 49.9 ohm dummy in GNSS mode (INTERFACES.md rows 21-22). (This row said one HD3SS3212 for both lanes until 2026-12-01) |
| I2 | **Mode line** | `S_RX_SEL` on S9 (SYZYGY pin 24, FPGA pin N6; RC2.1: S2, pin 17, N1): high = GNSS, low = loopback. It drives the SEL pins of all four HD3SS3212s (U711, U712, U811, U812), with a 10 k pull-down on the pod (R907), so a Brain-1 running a bitstream that leaves it undriven sees the loopback. The gateware drives it from `IO_CTRL[16]` (GATEWARE.md 1.1; `dctx.py rxsel`) |
| I3 | **Front-end enable** | `S_GNSS_EN` on S7 (SYZYGY pin 22, FPGA pin N5; RC2.1: S3, pin 18, N3): high = +2V8_GNSS on, so the eight BGA524N6s are on. As built, it drives the EN pin of the LP5907-2.8 (U901) through 2.2 k, with 10 k to ground there (R902, R903): 2.70 V at EN, off when undriven; the LNAs' PON pins are tied to their own supply. Settling: the LP5907's turn-on, 80 us typical and 150 us at most (lp5907.pdf, tON), then 8 us for the LNAs' gain (bga524n6.pdf, tS); the software waits 2 ms. (This row said "under 10 us", for PON driven directly, until 2026-12-01.) The gateware drives it from `IO_CTRL[17]` (`dctx.py gnss`). With it low the sampler sees only the injection (I7, about 7 mV): a coarse threshold check, and an on/off test that the front end is alive |
| I4 | **What a bit is** | RX bit n = 1 when the RF voltage at the sampler's D input is above its threshold at clock edge E(n + K). The GNSS signal is on D; D-bar is at AC ground. As built (RC2.1) the sampler's Q reaches `RX_N`: Q goes through a DC block to the RX mux's C0p (U710 pin 11, C730, U711 pin 15), and the pod swaps P and N at the mux's common pins for both sources alike (INTERFACES.md rows 21-22). The gateware's `RXPOLARITY` = 1, its reset value since 2026-11-26, turns it back. Confirm the polarity from the injection fold (I7) |
| I5 | **When a bit is taken** | E(k) are the ADCLK944's edges: **the same edges that clock the transmit flip-flops**, period 1/3.75 GHz exactly (REF IN x 30 from the flight's 125 MHz; x 375 from a lab 10 MHz). The transmit flip-flop launches TX bit m at E(m + K_tx). The gateware measures the integer K - K_tx (I7 or loopback) and reports it with every data block. Any change in it is a multiple of 266.67 ps, and must be flagged, never smoothed |
| I6 | **What the bits contain** | The L1 group, 1559-1606 MHz (a four-SAW chain, 42 MHz noise bandwidth), in the first Nyquist zone with no spectral inversion. Noise dominated: the satellites are 30-40 dB under the noise in band. Threshold offset typically under 0.1 sigma (harmless up to 0.3 sigma, section 2.4); transitions on about 84 % of bits. Also: the limiter's spread noise (figure in 2.5) and the injected transmit pattern (I7). DDC targets: GPS L1 C/A, Galileo E1 and QZSS at 1575.42, BeiDou B1I at 1561.098, GLONASS G1 at 1598-1606 (FDMA) MHz. **Option (rev B population only):** a tri-band lane adding 1197-1257 (L2C, E5b, B2I, G2) and 1164-1191 (L5/E5a); only once the band plan protects them (section 3.5) |
| I7 | **The injection** | Each sampler's input also carries its own channel's transmit flip-flop output, through a resistor network and a one-pole low-pass (tau 130 ps), at about -20 dB of the GNSS noise power. It repeats with the TX pattern. The gateware folds each lane's bits modulo the pattern length, or correlates them against the TX stream at a few lags if the pattern is long, over about 1 s. From the fold it reports: K - K_tx; the polarity; the injection's amplitude (a gain monitor); and the sub-bit time of the TX transitions against the sampler, to 0.04-0.07 ps in 1 s (sim/gnss_timing/injection_tdc.py; the network as designed. As routed, and on the ECP5 board with its 200 ps bits and 8000-bit patterns: section 1.7). That time is the only part of the clock path the chirp and the GNSS samples do not share |
| I8 | **PPS** | `S_PPS` stays the GPSDO's PPS (S6, P3 on RC3; S13, L5 on RC2.1). S11 (L4, MRCC; rev A's test pad) gets the ZED-F9P's TIMEPULSE: 3.3 V, rising edge on the GPS second, 30 ns rms (F9P data sheet). It comes from a new 2-pin input and a 74LVC1G17 buffer (as built: pin 5 of F9P A's Qwiic connector J901, through U902; F9P B's on S10 through U907, S16 on RC2.1). It labels GPS seconds on the sample counter; no picosecond use |
| I9 | **ZED-F9P data** | **Each F9P's Qwiic I2C port** (the owner's decision): two buses, one a F9P, each through a TI TCA9511A hot-swap buffer on the pod, F9P A's (J901, U903) on S13/S15 and F9P B's (J902, U906) on S16/S14 (SDA/SCL; RC2.1: S7/S14 and S6/S15), both F9Ps at their default 0x42 (INTERFACES.md rows 33-36, TELEMETRY.md item 12, docs/research/STORAGE_AND_F9P_LINK.md 3). Never their UARTs, and no USB. (This row said USB through a hub, "not I2C", until 2026-12-01.) Messages at 1-10 Hz (RXM-RAWX at 1 Hz on a 100 kHz bus): UBX-RXM-RAWX, RXM-SFRBX, NAV-PVT, NAV-HPPOSLLH, NAV-RELPOSNED, TIM-TP, NAV-SAT, MON-RF, SEC-SIG. UART1 (flight controller) and UART2 (RTCM between the F9Ps) stay as ArduPilot sets them |
| I10 | **Logged with the data** | The pod's four zone TMP117s, `+2V5_CML` (INA3221 U410), `BAND`, `ATTEN_A/B`, `SYSREF_DELAY` and `LOCK_LOSSES`, at 1 Hz or more. They feed the residual model (section 4) |
| I11 | **Per-board constants** | Each board's constants (CAL flash, or a file): the front end's group and phase delay at L1 at the set point; the transmit chain's delay per band; the injection fold's sub-bit time at calibration. All are measured in the lab (section 6) |

The gateware owns: word alignment, the fold or correlator, the DDC, acquisition and tracking, and the data product.
The pod owns: the bits being what I4-I7 say.

---

## 1. Observability: what the receiver-clock bias measures

### 1.1 The clock paths

```mermaid
flowchart LR
    GPSDO["GPSDO 125 MHz<br/>(LBE-1421 OUT2)"] --> SQ["REF IN, bypass links<br/>(LTC6957-1 DNP from RC3)"] --> PLL["LMX2572<br/>VCO 3.75 GHz"]
    PLL -- RFoutA --> FAN["ADCLK944"]
    FAN -- Q0 --> TXA["TX flip-flop A"] --> CHA["balun, filters,<br/>switches, pad"] --> ANT["TX antenna"]
    FAN -- "Q1 (new)" --> SA["sampler 0<br/>NB7V52M"]
    GNSSANT["GNSS antenna 1<br/>+ LNA, cable, splitter"] --> FE["front end 0<br/>4 SAW + 4 LNA (zone)"] --> SA
    TXA -. "injection -20 dB" .-> SA
    SA --> MUX["HD3SS3212"] --> RX0["GTP RX0"]
    PLL -- "RFoutB (SYSREF)" --> LMK["LMK1D1204"] --> GTPPLL["GTP PLL x16<br/>(on the Zynq)"] --> RX0
    TXA -. "20 ohm tap" .-> MUX
```

For either architecture the GNSS solution measures the clock bias b(t): when the samples were taken, against GNSS time. From
it is subtracted the delay of the path from the antenna's phase centre to the decision. The chirp's launch time is L(t).
What the data product needs is L(t) - b(t) to be constant, or known.

### 1.2 Sampler A: a flip-flop on the transmit clock

The transmit flip-flop launches bit m at

    L = theta_VCO + d_944 + skew_Q0 + trace_0 + tCQ_TX + d_TXchain + m T

and the sampler decides at

    S = theta_VCO + d_944 + skew_Q1 + trace_1 + tap_S        (b = S - d_GNSSpath)

so

    L - b = (skew_Q0 - skew_Q1) + (trace_0 - trace_1) + (tCQ_TX - tap_S) + d_TXchain + d_GNSSpath + (K - K_tx) T

- **These cancel:** theta_VCO and d_944. That is the GPSDO's wander, the squarer's 1.8 ps/C (rev A's LTC6957-2; RC2.1's LTC6957-1 is 0.15 ps/C, and RC3 has no squarer), the PLL's REF-to-RF delay
  (about 2.5 ps/C by its sibling's data sheet) and the fanout's common delay.
- **What remains, all but two inside the zone:** two output skews, two traces, a clock-to-Q against an aperture, the
  transmit chain after the flip-flop, the GNSS path, and an integer.
- **The integer** K - K_tx is measured by the fold (I7) or by the loopback at start-up.
- **The eye search does not disturb it.** SYSREF_DELAY moves only the GTP's bits relative to the flip-flops. Neither L
  nor b moves, unless a bit slips, and the fold sees a slip as a change of K.
- **The TX word phase does not disturb it either** (gateware/README.md section 9, item 1: five possible MMCM phases).
  The fold measures the bit that actually left the flip-flop.

**So sampler A measures the chirp-launching edges.** The bias it reports moves with everything that moves the chirp
upstream of the flip-flops. The exceptions are the small non-common terms of 1.4 and the two paths after the
decisions: the transmit chain and the GNSS antenna path. Neither is a clock, and both are budgeted in section 4.

### 1.3 Sampler B: the GTP receiver sampling the front end directly

    S_B = theta_VCO + d_LMX(RFoutA -> RFoutB SYSREF) + d_LMK1D1204 + d_REFCLK trace and connector
          + d_GTP PLL(Zynq) + RX phase interpolator + d_CTLE - d_GNSSpath

None of the added terms is common with the transmit flip-flops, and several are bad:

| term | why it is a problem |
|---|---|
| GTP PLL and RX path on the Zynq die | delay drift unpublished (UG482, DS187 say nothing). The die swings tens of C with the processor's load and the air, outside the zone. White Rabbit nodes on similar transceivers see several ps/C over the whole node (arXiv 1406.4223: 700 ps over -10 to 55 C, before correction). At an assumed 1-5 ps/C and a 20-40 C swing that is 20-200 ps |
| RX phase after a reset | in lock-to-reference mode (UG482 "RX CDR Lock to Reference") the phase interpolator freezes wherever it was. Every RX reset puts the sampling instant at a new, unknown fraction of a bit: up to +-133 ps |
| LPM equaliser and its loops | the GTP's offset and gain loops adapt to the data's statistics; on a noise input their behaviour is undocumented. Holding them makes the CTLE's group delay fixed but unknown |
| analog path through the connector and the Brain-1 | the GNSS signal leaves the zone before its decision. Crosstalk from the adjacent TX pairs on the QTH is about 48 dB under it (QTH crosstalk taken as -45 dB), so this one is fine |

The injection (I7) would measure all of this for sampler B too, because it shares the same path. But for sampler B the
fold becomes a correction of tens to hundreds of picoseconds, renewed at every reset. For sampler A it is a check on
a term already bounded at 3.8 ps. **Use sampler B only as the bench's first experiment** (section 6, phase 0), where it
needs no new hardware.

### 1.4 The non-common terms, bounded

Sampler A; the zone holds the critical parts to +-0.92 C of the lab (sim/THERMAL_LAYOUT.md, s84 layout).

| term | bound over temperature and supply | basis |
|---|---|---|
| ADCLK944 Q0 against Q1 (skew drift) | under 0.1 ps | tPD tempco 75 fs/C and -3 ps/V for the whole part ([ADCLK944](https://www.analog.com/media/en/technical-documentation/data-sheets/ADCLK944.pdf)); a skew drifts less |
| clock traces, as routed (rev B, 2026-11-25): each TX flip-flop's leg (ADCLK944 Q0/Q2, 100 pF, CLK) 38.8 / 34.9 mm, about 31 / 25 mm of it on In2 (stripline, about 7.0 ps/mm) with two vias; each sampler's (Q1/Q3, 100 pF, CLK) 8.5 / 9.5 mm on F.Cu (microstrip, about 6.0 ps/mm), no via. Not the equal 25 mm side-by-side lines first assumed. Each pair's two legs matched to 0.25 mm (gen/tune.py) | 0.03 ps | a fixed offset, TX clock later than the sampler's by about 215 ps (lane 0) and 180 ps (lane 1), calibrated out. Its drift is negligible: FR4's delay moves about +75 ppm/C, so 215 ps over the zone's +-1.5 C is 0.025 ps |
| **TX flip-flop clock-to-Q against the sampler's aperture** | **2.2 ps (temperature) + 1.6 ps (supply) = 3.8 ps** | [NB7V52M](https://www.onsemi.com/pdf/datasheet/nb7v52m-d.pdf) tPD 200 typ / 350 max ps over -40..85 C: 1.2 ps/C as a bound, two parts, 0.92 C. Supply: 164 ps/V bound times 4.9 mV of `+2V5_CML` drift (thin-film set resistors, sim/consigned_parts/README.md row 2). The NB7V52M's sibling NBSG53A publishes 0.09 ps/C, 13 times less |
| transmit chain after the flip-flop | about 1 ps | sim/PATH_MODEL.md: passive path 0.05 deg, jack 0.2-0.5 deg at 1.5 GHz. Common to the lab calibration; GNSS cannot see it |
| GNSS front end on the pod | 1.4 ps, **assumed** | section 2.8: a delay of 10 ns a filter and its coefficient are assumed, neither is in a data sheet (1.7, item 6) |
| GNSS antenna, its LNA, cables and splitter | 3-14 ps over a flight | section 4; outside the pod and the zone |
| the integer K - K_tx | exact, or an error of n x 266.67 ps | measured continuously by the fold |

### 1.5 A built-in TDC: the injection fold (and why not a DDMTD)

**The injection.** Each transmit flip-flop's Q and Q-bar already feed a 20 ohm loopback tap. A second, weaker network
feeds the same channel's sampler: a few hundred ohms into the sampler's 25 ohm input node, then a one-pole low-pass of
about 130 ps. Its amplitude is 0.1 of the GNSS noise sigma, -20 dB in power.

**Why it works.** The GNSS noise does not repeat every 1.6 us, and the transmit pattern does. Folding the one-bit stream
modulo the pattern length averages the noise away and leaves a copy of the injected waveform, sampled at the sampler's
phase within each bit.
- At the pattern's transitions that value lies on the slowed edge. Its size says where the sampler's aperture sits
  relative to the transmit flip-flop's output: exactly the term the chirp and the GNSS samples do not share.
- The non-transition bits give the scale, so the gain cancels.
- **The fit carries a constant** (2026-11-24, [GPSDO_LESSONS.md](GPSDO_LESSONS.md) 1.2). The model is c x (the pulse
  shape at delta) + b. A sampler threshold offset theta adds about sqrt(2/pi) theta / sigma to every bin, and the
  injection's 1 nF removes the pattern's own DC. Without b, today's pattern (DC 0.97 %) reads -3.1 ps at an offset of
  0.1 sigma and -9.1 ps at 0.3 sigma. The error goes as theta / sigma, so it would drift with the GNSS chain's gain:
  0.34 ps per dB at 0.1 sigma. With b it is +0.15 ps at every offset, the same as with none. This is the GPSDO board's
  lesson again: a decision not referenced to the signal's own mean turns amplitude into time.
- **What remains** is the hard limiter's curvature: +0.14 ps at 0.1 sigma of injection, going as its square
  (+0.06 to +0.36 ps over +-4 dB of noise level, about 0.04 ps/dB). The fold's own amplitude gives the level, so it
  can be corrected if it ever matters.

`sim/gnss_timing/injection_tdc.py`: band-pass GNSS noise (the four-SAW chain), a real 6000-bit pattern, injection at
-20 dB, a least-squares fit for the delay.

| sampler phase after the transmit edge | scatter per 10.2 ms | in 1 s | bias |
|---|---|---|---|
| 0.20 bit | 0.14 ps | 0.014 ps | none seen |
| 0.62 bit | 0.43-0.65 ps | 0.04-0.07 ps | 0.05 +- 0.2 ps, 2.08 for 2.0 ps true |
| 0.95 bit | 1.27 ps | 0.13 ps | none seen |

- **The time constant matters.** With a 60 ps time constant the edge settles before most sampler phases, and the
  scatter was three times worse. 130 ps keeps a slope at every phase.
- **The cost to GNSS** is the added power, under 0.043 dB.
- **The same fold gives** K - K_tx, the polarity, and a bit-exact check that the transmitted pattern is the one in the
  RAM. It does this continuously, while chirping and while sampling GNSS.

**An on-pod DDMTD** (GPSDO-PYNQ-Z2's method: a helper clock 1234 Hz off 10 MHz, flip-flop samplers, 0.18 ps at 1 s)
would need its own helper synthesizer.
- **What it could measure:** REF IN against a divided pod clock, which is the squarer and the PLL's delay drift (about
  2-4 ps over the zone's +-0.9 C).
- **Why that does not matter for sampler A:** those terms are common to the chirp and the GNSS samples, so they do not
  enter the data product. Measuring them would only split "GPSDO wander" from "pod drift" in the diagnostics, and the
  GPSDO's wander is nanoseconds against the pod's picoseconds.
- **Why it cannot rescue sampler B:** the GTP's internal sampling clock is not available outside the die, so a DDMTD
  cannot see it. The injection fold can.
- **Recommendation:** no DDMTD. Fit the injection network (four resistors and two capacitors a lane, DNP-able). Measure
  the PLL's delay coefficient once on the bench (sim/consigned_parts/README.md, change 4).

### 1.6 "Against GNSS time": what is measurable

The drone's chirp start against GNSS time alone, from L1 on a drone, is limited by:
- the broadcast satellite clocks and orbits (about 1-2 ns, drifting over hours);
- the ionosphere's single-frequency residual (metres, changing by 0.1-1 m an hour: 0.3-3 ns of drift).

**What reaches tens of picoseconds is the drone minus the ground**, in common view: single differences per satellite
cancel the satellites' clocks and orbits (under 1 fs at 300 m), and all of the ionosphere but its gradient over the
baseline (about 1 mm at 300 m: 4.2). That difference is
what the NF2FF phase needs, so the ground station must record GNSS against its own sample clock: the ground RFSoC, as in
Scheme 4.

The data product is therefore the chirp start against GNSS time with:
- tens of ns absolute;
- the drift known to picoseconds only after differencing with the ground (section 4.5).

### 1.7 The fold and the sampler as audited on 2026-12-28

From the GNSS audit of both boards (DroneChirp-ECP5 `docs/audit_2026-12-28/gnss/REPORT.md`; every script and output
named here is in that folder). All of it is computed or simulated: no board exists. Sections 1.4, 1.5 and 2.4 stand
as they were written; this section says what they leave out.

**1. The precision, as designed and as routed.** Scatter of the fold's sub-bit time in 1 s, from the arcsine law with
the exact network in the fit (`fold_asrouted.py`, output `fold_asrouted.txt`; a Monte Carlo of real one-bit decisions
agrees for the ECP5's designed network, 0.024 ps against 0.023: `fold_fit_test.txt` 5c). The injection is the
resistors' 6.83 mV settled on 72 mV of noise; the range is over the four band patterns.

| | pod, 3.75 GS/s | ECP5, 5 GS/s |
|---|---|---|
| as designed: one pole of 130 ps | 0.05-0.15 ps (section 1.5 says 0.04-0.07 for one pattern: reproduced, 0.040) | 0.03-0.10 ps |
| lane 0 as routed | 0.12-0.19 ps (lines of 21 and 27 mm) | 0.12-0.25 ps (21 and 22 mm) |
| lane 1 as routed | 0.21-0.32 ps (60 and 36 mm) | 0.20-0.37 ps (44 and 41 mm; until 2026-12-29 0.50-0.77 ps, 92 and 141 mm) |
| the same with the fit of item 2 | 0.11-0.21 ps | 0.10-0.23 and 0.16-0.33 ps |

- **Why.** The node between the 330 ohm and the 1.8 kohm resistors was designed as a point with 0.3 pF on it. As
  routed it is a track of 21-60 mm here and 21-44 mm on the ECP5 (`layout_gnss.txt`): 3-8 pF and 4-7 pF. The edge
  that reaches the sampler is slower and smaller, 0.01-0.07 of sigma rms in place of 0.06-0.09.
- **The lines as lumped capacitance** give the scale only: the ECP5's lane 1 lines are 0.3 ns long.
- **It matters little to the budget,** which takes 0.1 ps against a bound of 3.8 ps without the fold. It matters to
  the claim.

**2. A transmit leak through the GNSS front end biases the fold; fit only the lines outside 1500-1660 MHz.**
Whatever repeats with the pattern is taken for the injection, and the transmitter's own signal arriving through the
antenna and the SAWs does.
- **Size** (simulated, `fold_opt.py`, `out/foldopt_*.json`; a second filter shape in `fold_fit_test.txt` 2b): with a
  fit over every line, a leak 10 dB under the noise moves the delay by up to 7-15 ps here and by 3-24 ps on the
  ECP5, by pattern, by the filter's shape and by the leak path's delay. At -20 dB it is 2 ps, at 0 dB 45 ps (here,
  pattern D).
- **It is not a constant.** It moves when the coupling moves: attitude, the propellers, a hand near the antenna.
- **The cure is in the fit.** The leak can only arrive inside the filters' passband, so leave the pattern's lines
  between 1500 and 1660 MHz out. At -10 dB the bias falls to 0.5 ps or less (0.9 ps for the ECP5's pattern A), and
  the scatter falls too, because the GNSS noise is in the same lines.
- **The estimator** is `fold_fit.py` in that folder (`fold_fit(fold, bits, fs, ...)`, plain numpy), with its test
  (`fold_fit_test.py`, 31 cases, the fit over every line as the planted fault).
- **The first board can measure its own leak in minutes:** the fold with the injection resistors not fitted shows
  the leak alone.

**3. The fold is only as good as the pulse shape in its model.** It turns a size on a slowed edge into a time.
With a network of 90 or 170 ps and a model of 130 ps the delay is off by a constant of +35 to +44 ps or -18 to
-22 ps, and a change of 2 ps reads 2.7-2.8 or 1.6 ps (`fold_fit_test.txt` 3a). The time constant can be fitted
from the fold itself (3b: the constant and the scale error go, the scatter is four times larger), so learn it on
the bench over a long fold and hold it in flight. Section 6's bench test against a delay line with a known 2 ps
step checks exactly this. The routed lines are not one pole; no model of them has been tested.

**4. The sampler's decision memory is an open unknown.** If a decision with a small input keeps the bit before it
(hysteresis h, or a decision not yet settled when it is read), both the GNSS carrier and the fold read late, and
by different amounts, so the fold does not calibrate the GNSS shift.

| h, in sigma | GNSS carrier, 3.75 / 5 GS/s | the fold, pod / ECP5 |
|---|---|---|
| 0.02 | | -9.8 / -3.5 ps |
| 0.05 | -4.2 / -4.0 ps | -26 / -9.3 ps |
| 0.1 | -8.0 / -8.2 ps | -46 / -18 ps |
| 0.3 | -17 / -23 ps | |

(Simulated: `gps_onebit_sim.py`, `out/gps_sampler_*.json`; `fold_memory.py`, `fold_memory.txt`.)
- **Its size is not known.** The data sheet has no hysteresis, offset, noise or metastability figure. An estimate
  from a regeneration time constant of 10-30 ps is 4 uV to 3 mV, under 0.05 sigma: an estimate, not data.
- **A fixed h is a constant and calibrates out.** It moves with the level: 0.1-0.9 ps a dB on the carrier for h
  of 0.01-0.1 sigma.
- **A detector, not a correction:** the fit's `echo` term (the bin before as a regressor) reads 0.28-0.29 at h =
  0.05 sigma against +-0.01 at none. The bench test is in the ECP5's `docs/BRINGUP.md` (3e.2, "The sampler's memory
  of its last decision") and belongs in phase 1 here as well.

**5. Most decisions are below the data sheet's smallest input.** Section 2.4 gives the NB7V52M's limit: 100 mV
differential (nb7v52m.pdf page 4, VID). With 71-85 mV rms at the sampler, 76-84 % of the decisions are taken on
less than that. The part is used outside what its data sheet promises, by design: 2.4's "logic-level test limits,
not resolution" is an inference, and items 4 and 6 of this list are what it leaves open. The gain plan's corners
put the noise at 23-412 mV rms (`gain_corners.txt`), so the pad is chosen at bring-up from the noise read at the
tap (60-90 mV rms).

**6. The front end's delay terms are assumed.** Section 2.8's 4 x 10 ns and -35 ppm/C for the SAWs and 0.035 ps/C
for an LNA are not in either data sheet (murata_SAFFB1G56AC0F0A.pdf page 4 gives insertion loss and a delay ripple
of 5 ns typical and 15 ns at most at the GLONASS edge; bga524n6.pdf pages 10-11 give 25 C only). With filters of
25 ns the 1.4 ps becomes 3.3 ps. The S21 phase of the chain against temperature on the first board replaces both.

**7. What differs on the ECP5 board** (the interface table above has the pod's numbers).

| | pod | ECP5 |
|---|---|---|
| I5: the bit period, and so the size of a slip | 266.67 ps (3.75 GHz) | 200 ps (5 GHz) |
| I7: the band patterns' length, and one period | 6000 bits, 1.6 us | 8000 bits, 1.6 us (and CHORD_5g, 25,600 bits) |
| the clock fan-out (1.4) | one ADCLK944: flip-flops on Q0/Q2, samplers on Q1/Q3, so the row is a skew within one part | **two:** U103 feeds the flip-flops, and a second ADCLK944 (U1401, on its own supply +2V5_SMP) feeds the samplers. A whole part's delay is not common: 75 fs/C x 0.92 C = 0.07 ps, and -3 ps/V of supply. The fold measures through it |
| one-bit loss against an ideal receiver, with the 2-bit recorder | 0.90 dB, 1.20 dB | 0.90 dB, 1.22 dB (`gps_onebit_sim.py`) |

---

## 2. The analog front end, per lane

### 2.1 One antenna and the L1 group per lane

**Decision: each lane takes one antenna's L1 group, 1559-1606 MHz.** That band holds GPS L1 C/A, Galileo E1, QZSS,
BeiDou B1I and GLONASS G1: about 25-35 signals in view with a 15 deg mask. It is not triplexed and not summed.

| | L1 group, one antenna per lane | tri-band summed in each lane |
|---|---|---|
| the drone's own transmitter | protected in every band: 53-89 dB of pattern notch and filter, 35-45 dB at G1 (section 3.2) | L2 and L5 are in C's and D's pass bands, with no notch today |
| coupling between bands in the one-bit limiter | none | a jammed L2 drags L1 down: L1 loses 1.1 dB at L2 I/N = +10 dB, 2.4 dB at +20 dB (sim/gnss_timing/onebit_gnss.py) |
| on-pod isolation needed from the transmit flip-flops | 43-59 dB (section 3.3) | 65-67 dB at L5 and E5b |
| two antennas | two independent clock solutions on one clock: the lane-to-lane difference is the front ends' delay difference alone, a free health monitor. Different sky blockage: about sqrt(2) more observations | two antennas need two lanes anyway |
| what dual frequency buys for clock drift | | iono cancels at 300 m; integer ambiguities are not needed for drift (a float, phase-connected solution is enough); cycle slips are caught by the other 25 satellites (section 4) |
| parts | one SAW type | three SAW types plus a summing network |

The tri-band lane stays an option for rev B. Its preconditions: the band plan protects 1164-1257 MHz in C and D
(section 3.5), and the bench shows 65 dB of on-pod isolation there. Candidate SAWs: Kyocera
[SF11-1197M5UUB1](https://ele.kyocera.com/assets/products/saw-device/specification/SF11-1197M5UUB1_DS.pdf) (L2, E5b) and
Abracon [ABSTS5A2-210M011M](https://www.mouser.com/datasheet/3/184/1/ABSTS5A2_210M011M.pdf) (L5).

### 2.2 The level at the splitter port

| | value | basis |
|---|---|---|
| antenna LNA gain | 28-35 dB | typical of drone tri-band helices and patches (assumed; check the antenna fitted) |
| system noise figure at the element | 2.5 dB (sky, ground spill-over, the antenna's filter and LNA) | assumed, as in Phase_Coherence_Schemes.md's roof budget |
| 0.5 m RG-316 to the splitter, 2-way splitter, 0.3 m to the pod, connectors | -0.6, -3.7, -0.4, -0.3 = -5.0 dB | assumed |
| noise density at the pod's input | -148.5 dBm/Hz (28 dB antenna) to -141.5 (35 dB) | sim/gnss_timing/budget.py |
| noise power in the chain's 41.8 MHz noise bandwidth | -72.3 to -65.3 dBm | |
| GPS L1 C/A at the pod's input | about -105 to -98 dBm (minimum -128.5 dBm at 0 dBic, [IS-GPS-200](https://www.gps.gov/technical/icwg/IS-GPS-200N.pdf)) | |
| what the split costs | the pod's path: 0.016 dB of system noise figure (28 dB antenna, budget.py); the F9P's: about 0.02 dB, its own noise figure taken as 3 dB (assumed) | Friis |

**The pod's port must be DC-blocked**, because the F9P powers the antenna. The pod puts a series capacitor and a
0.05 pF ESD diode at its jack, whichever kind of splitter is used. A splitter that passes DC to both ports is then
fine. One that terminates its blocked port in about 200 ohm is better: the F9P's antenna supervisor sees the
antenna's own current.

### 2.3 The chain

```
GNSS in (U.FL or SMA) -> DC block, ESD -> SAW0 -> LNA1 -> SAW1 -> LNA2 -> pi-pad -> SAW2 -> LNA3 -> SAW3 -> LNA4
    -> DC block + injection node -> sampler D (NB7V52M, D-bar at AC ground, both terminated to the 1.88 V bias)
   [ compartment 1: SAW0 ... LNA2 ]  [ compartment 2: pad ... LNA4 ]
```

| block | part | why | JLCPCB (2026-11-23) |
|---|---|---|---|
| SAW x 4 | Murata **SAFFB1G56AC0F0A** (1.1 x 0.9 mm, 5 pins) | pass 1559-1606 MHz at 1.1-1.6 dB; 45-49 dB at 10-960 and 1427-1463 MHz, 44-55 dB at 1640-2025 MHz, 41 dB at 2.4 GHz, 40 dB at 2.5-2.57 GHz, 25 dB at 5.15-5.95 GHz (all minimum, -30 to +85 C; `datasheets/gnss_timing/murata_SAFFB1G56AC0F0A.txt`). SAW0 comes first, so nothing out of band reaches LNA1: the drone's 900 MHz telemetry, its 2.4 GHz link, the transmitter's own bands | C910729, 9,122 in stock, $0.25 |
| LNA x 4 | Infineon **BGA524N6** (TSNP-6, 0.7 x 1.1 mm) | 19.6 dB, 0.55 dB NF at 1550-1615 MHz, IP1dB -12 dBm, 2.5-5 mA, a PON (power-on) pin for `S_GNSS_EN` ([Infineon](https://www.infineon.com/api/redirect/ispn/BGA524N6)). Its pass band is GNSS L1 only: more selectivity for free | C6752883, 11,903 in stock, $0.74 |
| alternative LNA | Analog Devices MAX2659 (20.5 dB, 0.8 dB NF, shutdown pin) | second source | C28043, 15,523 in stock, $1.35 |
| pad | 0402 thin-film pi-pad, 10 dB for a 28 dB antenna, 17 dB for 35 dB (budget.py) | sets the sampler's level once the antenna is known; before SAW2, so every amplifier stays linear and the SAW sees 50 ohm | basic |
| LNA supply | TI LP5907-2.8 from +3V3, a ferrite and 100 nF + 10 pF at each LNA | 2.8 V: the BGA524N6's characterised point, inside its 1.5-3.3 V range with margin. A 3.30 V rail at +1 % would not be (CLAUDE_PCB.md section 36). Not `+2V5_CML`, which carries the CML parts' switching currents | in stock |
| sampler | onsemi **NB7V52M** on ADCLK944 Q1 (sampler 0) and Q3 (sampler 1) | the transmit flip-flop's own part (section 2.4) | 24 at JLCPCB: consign from Digi-Key (983, $16.84) |

**Level plan** (budget.py, 28 dB antenna). Each LNA's input stays at least 17 dB under its compression point at the
noise level; LNA4's output peaks (4 sigma) are 5 dB under its output compression. A compressed last stage would do no
harm in front of a one-bit decision anyway.

| node | noise PSD dBm/Hz | noise power dBm |
|---|---|---|
| pod input | -148.5 | -72.3 |
| after LNA1 | -130.4 | -54.2 |
| after LNA2 | -112.1 | -35.9 |
| after the 10 dB pad and SAW2 | -123.4 | -47.2 |
| after LNA3, SAW3 | -105.1 | -28.9 |
| sampler D | -86.0 | **-9.8 (sigma 72 mV in 50 ohm)** |

### 2.4 The level the sampler needs, its threshold, and why no dither or AGC

**What the NB7V52M promises.** Its data sheet guarantees a decision only for inputs of at least 100 mV differential
(VID), or 200 mV single-ended (VISE), with setup 40 ps max / 15 typ and hold 50 / 20 ps. It publishes no input offset
and no input noise. Those are logic-level test limits, not resolution.
- **What it is inside:** a regenerative master latch behind an input amplifier, with 133 ps to resolve. Its effective
  resolution is set by device mismatch (a few mV) and noise (about 1 mV rms), both inferred.
- **The plan:** sigma = 72 mV single-ended, 4-sigma peaks of 290 mV. That keeps the input inside its 1.1-2.5 V range
  around the 1.88 V bias, and gives sigma ten times the likely offset. **Measure it** (section 6, phase 1).

**Offset.** A threshold offset theta adds a DC term, which the DDC removes, and changes the limiter's harmonics.

| threshold offset | one-bit loss at L1 C/A (Monte Carlo) |
|---|---|
| 0 | 0.57 dB |
| 0.1 sigma | 0.53 dB |
| 0.3 sigma | 0.39 dB |

A small offset is harmless, and even slightly helpful: it moves power from the third-order terms, which land in band,
to the second-order ones, which land at DC and 2 f.

**No AGC.** One bit does not care about gain. A +-4 dB spread of antenna gain moves sigma between 45 and 115 mV, all
fine.

**No dither.** The GNSS noise is its own dither, 30-40 dB above the signals.
- **An optional dither:** a broadband floor 30-40 dB under the in-band density lowers the loss from 0.56 to 0.2-0.4 dB
  (onebit_gnss.py; GATEWARE.md's 0.31 dB includes such a floor). The injection and the last stage's wideband noise
  are a small version of it.
- **Not worth more:** 0.3 dB.

**The fold must fit it.** An offset biases the fold's delay unless the fit carries a constant term (1.5: -3.1 ps at 0.1 sigma without one, nothing with one).

**Monitor the offset** from the output's mean: theta = sigma sqrt(2) erfinv(mean). With `S_GNSS_EN` low only the
injection remains, about 7 mV: the pattern shows through if the offset is smaller, and the output sticks if it is
larger. That is a coarse go/no-go on the threshold.

### 2.5 The one-bit loss and the resulting C/N0

`sim/gnss_timing/onebit_gnss.py` computes the loss two ways.
- **The arcsine law** (Van Vleck and Middleton, Proc. IEEE 54, 1966). The output autocorrelation is
  (2/pi) asin(rho), and a weak signal passes with gain sqrt(2/pi)/sigma. Everything is folded at 3.75 GS/s, so the
  images and the leakage floor are in it. It is exact for weak signals in Gaussian noise.
- **A Monte Carlo:** a C/A-like BPSK(1) signal at 1575.42 MHz + 2 kHz Doppler, real filtered noise, 24 blocks of
  1.12 ms, correlated.

| case | GPS L1 C/A | Galileo E1 | BeiDou B1I | GLONASS G1 | L2C | E5b/B2I | L5/E5a |
|---|---|---|---|---|---|---|---|
| **L1 group, one lane** (Monte Carlo: 0.57 +- 0.01) | **0.56** | 0.57 | 0.65 | 0.65 | | | |
| L1 narrow, 1566-1586 MHz | 0.56 | 0.57 | | | | | |
| tri-band summed (Monte Carlo: 0.35 +- 0.01) | 0.36 | 0.36 | 0.46 | 0.46 | 0.41 | 0.44 | 0.38 |
| tri-band, drone TX in the L2 group at I/N = +10 dB | 1.09 | 1.09 | 1.35 | 1.35 | 0.48 + the 10.4 dB jamming | 0.47 + jamming | 1.87 |
| tri-band, I/N = +20 dB | 2.42 | 2.43 | 3.04 | 2.94 | 0.61 + 20 dB | 0.59 + 20 dB | 5.25 |

(dB, loss of correlator SNR against the same front end unquantised.)

- **Why 0.56 dB and not the textbook 1.96 dB.** The 1.96 dB is for sampling at the Nyquist rate of the band. Here the
  band is 42 MHz and fs/2 is 1875 MHz.
  - The limiter's third-order products of a narrow band land within three bandwidths of it, carrying 1/8 of the
    power; two-thirds of that falls in band. The fifth-order products are weaker still.
  - The in-band noise density therefore rises only 14 %, which is 0.57 dB.
  - The harmonics, at 3f and 5f, alias elsewhere: 3 x 1582 MHz folds to 996 MHz.
  - This agrees with the literature's "oversampling recovers about 1 dB" (Stein et al., [arXiv 1703.02072](https://arxiv.org/pdf/1703.02072)),
    for a far higher oversampling ratio than theirs.
- **Summing bands lowers the loss.** It spreads the intermodulation over more spectrum.
- **A jammed band raises it**, through the shared limiter: this is the strongest argument for L1-only lanes.

C/N0 at the processing, from budget.py: minimum ICD powers + 3 dB, antenna +3 dBic at zenith and -3 dBic at 15 deg,
28 dB antenna, splitter, one-bit loss.

| signal | min. power at 0 dBic | zenith | 15 deg elevation |
|---|---|---|---|
| GPS L1 C/A | -128.5 dBm | 48.4 dB-Hz | 42.4 dB-Hz |
| Galileo E1 B+C | -127.0 | 49.9 | 43.9 |
| BeiDou B1I (MEO) | -133.0 | 43.8 | 37.8 |
| GLONASS G1 | -131.0 | 45.8 | 39.8 |

All are comfortably above the 30-35 dB-Hz a drone's carrier loop needs.

![one-bit spectra](../images/gnss_timing/onebit_spectra.png)

*The input (blue), the one-bit output (orange) and what the limiter adds (green), each at unit variance. (a) One L1
lane: the added noise in band is 8-9 dB under the linear part. The bump at 996 MHz is the third harmonic's alias.
(b) A tri-band lane with the band-D transmitter in the L2 group at I/N = +10 dB: L1's share of the limiter falls 10 dB.*

### 2.6 What folds onto L1, and the chain's rejection there

At 3.75 GS/s the L1 group (1559-1610 MHz) receives three other ranges below 8 GHz. Each needs rejection of at least
(its level at the pod input) - (-72 dBm in-band noise - 20 dB).

| source range | fold | what is there | four SAWs (spec min, then the 90 dB board-leak floor) |
|---|---|---|---|
| 2140-2191 MHz | fs - f | cellular downlink (bands 1, 4/66, AWS) | 4 x 47 = 188 dB, so 90 |
| 5309-5360 MHz | fs + f | 5 GHz Wi-Fi (U-NII-1/2) | 4 x 25 = 100 dB, so 90 |
| 5890-5941 MHz | 2 fs - f | **5.8 GHz FPV video's upper channels (Raceband R8, 5917 MHz, lands on 1583 MHz)**, DSRC | 4 x 25, so 90 |

- **The drone's own radios.** A +25 dBm video transmitter 0.5 m from a GNSS antenna can reach about -50 dBm at the pod's
  input, after the antenna's own rejection (assumed 35 dB). 90 dB brings it to -140 dBm against -72 dBm of noise: fine.
- **Keep an eye on the layout.** The real limit is leakage around the SAWs (section 2.7). The L2 and L5 groups would
  receive LTE bands 7, 41 and n41 (2.5-2.7 GHz) and Wi-Fi 6E. That is another reason to leave them out.
- **The pod's own clocks.**
  - 3.75 GHz folds to DC, and 117.1875 MHz harmonics fall at 1523 and 1641 MHz, outside the SAWs' pass band.
  - **The flight reference is 125 MHz** (the drone's LBE-1421, the owner's decision of 2026-12-01; docs/HARNESS.md).
    Its harmonics fall at 1500 and 1625 MHz, outside L1 and outside the SAWs' pass band (1559-1606 MHz). Each is
    stronger than a 10 MHz harmonic near L1 was, by about 22 dB (a square's 13th harmonic against its 157th), so the
    SAWs' rejection at 1625 MHz, 19 MHz past their pass band, sets what reaches the samplers.
  - The phase detector runs at 62.5 MHz on both boards (the ECP5's 125 MHz plan is R 2, N' 80 since 2026-12-24; at
    31.25 MHz before, it also had a line at 1593.75 MHz, which is gone). Its 25th harmonic is at 1562.5 MHz, inside
    BeiDou B1I (1561.098 MHz), 1.40 MHz from its centre.
    The 10 MHz plan's detector line (below) was judged weak; this one is a lower harmonic (the 25th against the
    315th), so it is not assumed weak: look for it.
  - **On the ECP5 two more clocks land at 1562.5 MHz:** the REFCLK's 5th harmonic (312.5 MHz x 5, an LVDS pair
    from the heated zone to the FPGA), locked to the reference like the detector's line, and the FPGA's 62.5 MHz
    system clock (x 25), which is free-running and so lies beside that line, not on it. And its two free-running
    25 MHz sources, the FPGA's oscillator X1001 and the Ethernet PHY's crystal Y1101, have their 63rd harmonic at
    1575.000 MHz, 0.42 MHz from L1's centre and inside its main lobe (computed from the frequencies alone, no
    level: the ECP5's docs/audit_2026-12-28/clock/REPORT.md, rows 15 and 15a; its docs/BRINGUP.md 3c has the
    capture that looks for them).
  - **A lab 10 MHz reference's harmonics fall in band**, at 1560, 1570, 1580, 1590 and 1600 MHz. On the REF IN trace
    the LBE-1421's square wave at 10 MHz carries about -50 dBm at 1570 MHz. That plan's 5 MHz phase detector has a
    harmonic at 1575.000 MHz, 420 kHz from L1, but it is weak.
  - **So:** keep the front-end inputs at least 60 dB from the REF IN route (a shield frame, and distance), and look for
    these lines in a terminated-input capture (section 6), with the 125 MHz reference and with a 10 MHz one.

### 2.7 Stability with 73 dB of gain beside two transmitters

| risk | requirement | how |
|---|---|---|
| the chain oscillating on its own | output-to-input isolation at least 85-95 dB in band (73 dB of gain + 10-20 dB of margin) | two compartments of about 37 and 36 dB in one shield frame per lane (the assembler places the frame; lid later); input and output at opposite ends; a SAW between every two gain stages, so loop gain out of band is 40+ dB lower again; a via fence every 1.2 mm; each LNA's supply through its own ferrite. The fall-back is the pad's value: R701-R703 and R801-R803 changed from 10 dB (95.3 / 75 / 95.3 ohm) to 17-20 dB (66.5 / 174 / 66.5 to 61.9 / 249 / 61.9 ohm) take the chain from 62.4 dB as built to 52.4-55.4 dB. (73 dB is the four amplifiers and SAWs with no pad; the chain as built, with its 10 dB pad and its input copper, has 62.4 dB (`sim/gnss_chain.py` on RC2.1's copper, rerun 2026-12-09; 62.5 dB in section 2.3's arithmetic). Settled by S5, 2026-12-01.) No bypass of LNA4 is on the board (corrected 2026-12-01, review finding A9: this row had named a 0 ohm bypass, which was never drawn) |
| the transmitter into the front end | section 3.3: 43-59 dB from each transmit flip-flop's output to its front end's input | the front-end input at the far end of its frame from the flip-flops |
| the front end and the sampler into the transmitter, back through the air | section 3.4: 59-81 dB from the sampler's input node to the transmit jack, 67-89 dB from its output | the jacks are 80 mm away at the other end; fenced lines; measure S21 (GNSS in -> OUT A/B) |
| the 3.75 GHz clock into the GNSS input | none for timing: it folds to DC; but keep it out of LNA1 (compression) | |

### 2.8 Group delay, its drift, and why the front end lives in the zone

**What the clock bias absorbs.** It absorbs the carrier's phase delay through the front end. If a filter's response
shifts by a fraction alpha per C, the phase delay at a fixed carrier moves by tau_g x alpha x dT.
- This is independent of how flat tau_g is.
- It is the carrier-phase drift; the code drift is the group delay's own change, a nanosecond-level quantity that only
  the absolute offset uses.

| | tau_g (assumed) | tempco (assumed) | dT | drift |
|---|---|---|---|---|
| 4 SAWs (SAFFB1G56AC0F0A; GDT ripple 5-15 ns specified at GLONASS) | 4 x 10 ns | -35 ppm/C (LiTaO3 SAW) | +-0.92 C in the zone | **+-1.3 ps** |
| the same, outside the zone | | | -10 to +40 C on a drone | **+-35 to 60 ps: not acceptable** |
| 4 LNAs | | about 0.035 ps/C each (SiGe, assumed) | +-0.92 C | +-0.13 ps |

**The front end must sit in the heated zone**, as the transmit chain does. It adds about 0.05 W of LNA heat. Its
GLONASS channels see up to 15 ns of extra group delay, a per-channel bias that is constant in the zone. Measure the
whole chain's S21 phase against the set point (63-67 C) on the first board (section 6).

### 2.9 Size, power, parts and cost

| | per lane | both lanes and shared parts |
|---|---|---|
| area (parts, frame, clearance) | about 36 x 9 mm front end + 10 x 10 mm sampler and injection | plus the mux (8 x 6 mm) and the LDO: about 17 cm2 in all |
| power | LNAs 4 x 5 mA x 2.8 V = 56 mW; NB7V52M about 0.25-0.28 W; two more ADCLK944 outputs about 50 mW | **about 0.75 W in the zone**, plus about 0.15 W in the regulators. `+2V5_CML` goes from about 0.33 to 0.55 A (TPS7A9401, 1 A). The 3.3 V input rises about 0.3 A, to about 0.65 A of the Brain-1's 2 A |
| parts cost | NB7V52M $16.84 (Digi-Key, consigned); 4 BGA524N6 $2.96; 4 SAWs $0.98; jack, frame, passives about $4 | about **$50 a board** with the HD3SS3212 ($1.81; as built there are four, $5.43 more), the LP5907 and the F9P PPS buffer; plus about 7 new Extended codes (about $21 an order) and an 18 % larger board |
| off the board | | two passive GNSS splitters (DC pass to the F9P port) and short cables |

The zone's added 0.75 W lowers the hottest air at which the loops can still regulate. Today that limit is 41.6 C. A
rough scaling (the zone's present 1.9 W against its 23 C rise) puts the new limit about 8-9 C lower. Raising the set
point to 70 C (parts rated 85 C) restores it. **Rerun sim/thermal_layout.py** with the new parts and outline.

---

## 3. Self-interference (critical)

### 3.1 Isolation on the drone

There is a free-space estimate, then a measurement to replace it (`budget.py` section 3).
- **Fraunhofer distance:** the BicoLOG is about 0.4 m long, so the separations are inside its far-field distance
  (2 D^2/lambda = 1.3 m at 1.2 GHz). Take the gains as +-6 dB.

| geometry | separation | TX gain toward the GNSS antenna | GNSS gain toward the TX | pol. | airframe shadow | **isolation at 1.22 / 1.58 GHz** |
|---|---|---|---|---|---|---|
| poor: horizontal biconical broadside to a GNSS antenna on an arm, line of sight under the frame | 0.5 m | +2 dBi | -6 dBic | 0 | 0 | **32 / 34 dB** |
| typical: vertical biconical under the centre, GNSS antennas 0.3 m above the frame on the arms | 0.6 m | -5 | -12 | 3 | 5 | **55 / 57 dB** |
| good: vertical biconical on a 0.5 m mast, GNSS antennas on top with ground planes, the battery between | 0.8 m | -15 | -20 | 3 | 10 | **80 / 82 dB** |

**Measure it on the drone** with a VNA between the transmit SMA and the GNSS antenna's cable at the splitter. Power
the antenna's LNA through a bias tee, so the result is isolation + LNA gain. Sweep 0.9-1.9 GHz with the biconical in
each orientation that will fly.

### 3.2 The transmitter at the GNSS antennas

The isolation thresholds in this section were derived for filter chains C-4 and D-1. Rev B's rows are C-7 and D-7
(build/filter_rows_revb.json), and Simulation agent S5 is asked to re-derive them; until then, C's and D's figures
here are the old chains'.

The PSD at the jack in each GNSS group is built from three things:
- -15 dBm spread over the band;
- the pattern's level there, relative to its in-band mean. "Today's" pattern notches only the L1 group, as
  `build/pattern_broad_6000.txt` and `build/pattern_lband_6000.txt` do. B's, C's and D's versions of both kinds are
  redesigned for the new bands by sim/gnss_timing/pattern_notch_check.py; A uses `build/pattern_lb_6000.txt`;
- the integrated-filter study's chains A-1, B-1, C-4 and D-1, and its new "+L2L5" variants of C-4 and D-1
  (build/integrated_filters_curves.npz).

The PSD is compared with N0 = -171.5 dBm/Hz at the antenna element. The F9P and the pod see the same antenna, so both
suffer the same C/N0 loss.

| band, pattern, filter | group | PSD at the jack, dBm/Hz | C/N0 loss: poor / typical / good isolation | isolation for I/N = -10 dB |
|---|---|---|---|---|
| A, any | all GNSS | -177 to -201 | 0 / 0 / 0 | at most 4 dB |
| B, today (no GNSS notch) | L5/E5a | -123 | 16.4 / 0.9 / 0 | 58 |
| | E5b, L2C, G2 | -129 to -135 | 6-11 / 0.1-0.2 / 0 | 47-52 |
| B, pattern notched 1164-1257 and 1559-1610 | L5, L2 group | -133 to -147 | 0.8-7 / 0-0.1 / 0 | 35-48 |
| **C, today** | **L2 group (E5b, L2C, G2), L5** | **-103** | **36 / 14 / 0.3** | **78-79** |
| C, L2 group notched in the pattern | L2 group | -121 to -123 | 17-18 / 1.0-1.4 / 0 | 59-60 |
| **C, notched + L2/L5 ceramic notches** | **L2 group** | **-144 to -150** | **0.4-1.2 / 0 / 0** | **32-37** |
| **D, today** | **L2 group, L5** | **-107 to -108** | **32 / 9.5-10 / 0.1** | **74** |
| D, L2 group notched in the pattern | L2 group | -125 to -126 | 14-15 / 0.5-0.7 / 0 | 56-57 |
| **D, notched + L2/L5 ceramic notches** | **L2 group** | **-147 to -150** | **0.3-0.7 / 0 / 0** | **31-34** |
| C, D, any | L1/E1 | -171 to -193 | 0 / 0 / 0 | at most 10 |
| C, D, any | B1I | -161 to -186 | 0 / 0 / 0 | at most 21 |
| C, D, any | G1 (the pattern's notch is weakest there, -10 to -16 dB) | -142 to -153 | 0.2-1.8 / 0 / 0 | 29-39 |

(Every row: build/gnss_timing/budget.md section 4.)

![self-interference](../images/gnss_timing/self_interference.png)

*The transmitter's PSD at a GNSS antenna with 55 dB of isolation, against N0 (dashed) and N0 - 10 dB (dotted).
(a) Today: C and D sit 8-14 dB above N0 across L5 and the whole L2 group, while L1 is 30+ dB under. (b) With the L2
group notched in C's and D's patterns, B's out-of-band noise steered away from GNSS, and the L2/L5 ceramic notches in
C and D.*

**What the pattern can do.** pattern_notch_check.py redid the 6000-bit search with whole GNSS groups as notches. The
levels are relative to the in-band mean, after 40 passes.

| pattern | in-band fraction | L5/E5a | E5b/B2I | L2C | G2 | L1/E1 | G1 |
|---|---|---|---|---|---|---|---|
| D, L1 group notched (as today) | 0.87 | -0.7 | -0.6 | -0.4 | +0.1 | -22.5 | -15.7 |
| D, L1 + L2 groups notched | 0.90 | 0 | -18.3 | -17.3 | -17.8 | -18.9 | -9.9 |
| D, L1 + L2 groups + L5 notched | 0.91 | -15.1 | -15.8 | -16.1 | -17.7 | -17.0 | -13.5 |
| C, L1 + L2 groups notched | 0.70 | +0.2 | -19.0 | -18.7 | -17.3 | -17.6 | -12.0 |
| B, no notch | 0.85 | -8.2 | -9.1 | -9.5 | -6.7 | -9.4 | -8.5 |
| B, 1164-1257 and 1559-1610 notched | 0.86 | -18.7 | -20.1 | -18.2 | -18.5 | -20.3 | -21.5 |

- **A one-bit pattern holds about -17 to -20 dB over a whole 60 MHz group.** That is a few dB less than over today's
  +-12 MHz notches.
- **Wider notches cost a little depth elsewhere:** L1 goes from -22 to -19 dB.
- **Longer or noise-shaped patterns** (the pattern study) may do better. These are first-pass figures.

### 3.3 On the pod: the transmit flip-flops into the front end

Each flip-flop's output is unfiltered, at about -0.3 dBm. Its PSD in the L1 group is -100 to -115 dBm/Hz, depending on
the band's pattern; in L5 and E5b it is -91 to -94 dBm/Hz with today's C and D patterns. The pod's front-end input sees
-148.5 dBm/Hz of noise with a 28 dB antenna.

| for I/N = -10 dB at the front-end input | 28 dB antenna | 35 dB antenna |
|---|---|---|
| L1 group (the recommended lane), worst band | **59 dB** (B, today's pattern; 43-53 for the others) | 52 dB |
| L5/E5b (a tri-band lane), C and D today | 65-67 dB | 58-60 dB |

That is the transmit flip-flop's output against the GNSS input: 15-30 mm apart, with a shield frame over the front
end. As an estimate (assumed, from board practice), fenced CPWG lines and a frame give 50-70 dB at 1.6 GHz over that
distance, and 35-50 dB without the frame. **So 50-60 dB is a design target to check, not a given** (CostasLink rev A leaked its transmitter into its own
receiver at -53 dBm through a path never found; CLAUDE_PCB.md section 14).
- **The test:** play a known pattern with the GNSS input terminated, and correlate the received bits against it. The
  fold is that test.
- **What it relaxes:** the gateware's TX-synchronous canceller (GATEWARE.md) can remove a known, periodic leak from the
  pod's own samples. That relaxes this requirement for the pod's sampler. It does nothing for the ZED-F9P, which
  cannot cancel.

### 3.4 Re-radiation: the front end, the transmit jack and the air

The pod's 73 dB front end and its one-bit output sit on the same board as the transmit outputs. Whatever leaks from
them into a transmit chain is radiated, reaches the GNSS antennas again, and returns as a delayed copy of every
satellite's signal. The copy's delay is the loop's: about 60-80 ns, a small fraction of a C/A chip.
- **Its relative amplitude** is a = 10^(G/20).
- **Its carrier bias** is at most atan(a)/(2 pi f) and is common to all satellites, so it looks like clock.

| loop gain G | a | worst carrier bias |
|---|---|---|
| -20 dB | 0.10 | 10.1 ps |
| **-30 dB (the target)** | **0.03** | **3.2 ps** |
| -40 dB | 0.01 | 1.0 ps |

G = (antenna LNA gain - 5 dB) + S21(the pod's GNSS input -> its TX jack) - isolation. For G = -30 dB:

| antenna gain | isolation | S21 GNSS in -> TX jack, at most | coupling from the sampler's input node to the jack | from its output (one-bit, +8 dB in band for both legs together; one leg alone is +5 dB) |
|---|---|---|---|---|
| 28 dB | poor (34 dB at L1) | -19 dB | -81 dB | -89 dB |
| 28 dB | typical (57 dB) | +4 dB | -59 dB | -67 dB |

**Measure S21 from each GNSS input to OUT A and OUT B with the front end powered.** It must be at most -19 dB at L1.
Band C's and D's L1 stops do not help if the leak enters after the filters (the attenuator, the pad, the jack). A and
B's filters do help if it enters before them.

### 3.5 What it means for the band plan and the operating modes

**Plainly: yes, the current band plan jams the drone's own GNSS.**
- **Bands C and D jam the ZED-F9Ps' second band:** GPS L2C, GLONASS G2, Galileo E5b and BeiDou B2I.
  - With typical isolation they lose 10-14 dB of C/N0, which drops most L2 signals near the tracking threshold.
  - With poor isolation they are gone (32-36 dB).
- **That costs the RTK position the whole budget is measured against:** dual-frequency ambiguity fixing, and so the
  1-2 cm itself.
- **Band B is marginal, A is clean,** and the L1 group is clean in every band.

| fix | effect | cost |
|---|---|---|
| **1. In C and D, notch the L2 group, 1197-1257 MHz, in the pattern** | -17 to -19 dB. Typical isolation then costs under 1.4 dB | no loss of in-band power (fraction 0.87 -> 0.90 in the search); the L1 notch 3-4 dB shallower (-22.5 -> -18.9 dB), still 53+ dB with the filters |
| **2. Add the integrated-filter study's L2/L5 ceramic notches to C and D** (its "C-4+L2L5", "D-1+L2L5"; 26-28 dB, 21-23 dB above their pass-band loss) | with 1, under 1.2 dB even at poor isolation | **1270-1450 MHz loses 1-2 dB of pass band, and the 1270 MHz edge -13 dB**. The HI line at 1420 MHz stays in band. Two more N016MD9S-class parts a row |
| 3. In B, steer the pattern's out-of-band noise off 1164-1257 MHz | -18 to -20 dB there (from -7 to -10). Typical isolation already fine | none measurable (0.85 -> 0.86) |
| interim, no hardware change: attenuate D by 19 dB and C by 24 dB (-34 and -39 dBm at the jack) | I/N -10 dB at typical isolation | that much less signal at the telescope. Not enough at poor isolation (42 and 47 dB needed, more than the PE43711's 31.75) |
| configure the F9Ps for L1 only in C and D flights | removes the victim | slower and less reliable RTK fixes; test before relying on it |

**Operating modes.**
- **Simultaneous chirping and GNSS listening is the design point.** The pod's L1 lanes work in every band, all the
  time, and so does the F9P's L1.
- **The F9P's L2 needs fixes 1+2 in C and D** (or the attenuation).
- **Time division (chirp, then listen) is not recommended.** The F9P's L2 loops would see pulsed jamming; it has no
  blanking, so they would slip. And Scheme 4 needs the clock tracked through the chirps it is correcting.
- **E6 and B3** (1258-1300 MHz) stay in C's and D's pass band; nothing here uses them.

### 3.6 The ground station

At the ground GNSS antenna the drone's band-D signal in the L2 group (today's pattern, -108 dBm/Hz, 0 dBi each way)
arrives at:

| drone distance | path loss at 1.22 GHz | I/N | C/N0 loss |
|---|---|---|---|
| 100 m | 74 dB | -10.5 dB | 0.35 dB |
| 30 m | 64 dB | about 0 dB | 3 dB |

The base F9P's L2 then degrades the RTCM the drone's RTK relies on. Fixes 1 and 2 remove this too.

---

## 4. Timing error budget against the 30-70 ps target

The target, from the brief: the RTK position error against the ground ZED-F9P, about 1 cm horizontal and 2 cm
vertical, or 33-67 ps.

### 4.1 Code, carrier, and common view

| observable | per satellite per epoch | in the clock solution | verdict |
|---|---|---|---|
| code (C/A, 1-bit, 42 dB-Hz, 1 Hz DLL, narrow correlator) | about 0.5 m thermal; 0.3-3 m multipath on a drone | 0.3-1 ns, and multipath does not average quickly | sets the absolute offset (tens of ns is fine); useless for drift |
| **carrier (L1, 0.19 m)** | 0.9 mm thermal (42 dB-Hz, 15 Hz loop; Kaplan and Hegarty's PLL formula); 5-10 mm multipath | 3-8 ps per epoch over 25 satellites | **the drift measurement** |

**The data product** is a phase-connected carrier-phase clock difference, drone minus ground, from single differences
per satellite in common view: Scheme 4's Step 2 (Phase_Coherence_Schemes.md).
- **Ambiguities float**, anchored to the code over the flight, which fixes the absolute offset to about 1 ns.
- **The drift then needs no integer fixing.**
- **A satellite that rises or sets moves the clock by its own multipath, millimetres:** its ambiguity is estimated
  against the clock that the others hold.
- **A cycle slip shows as a 95 or 190 mm jump on one satellite** against a 10 mm scatter: 8 sigma or more. It is
  repaired by rounding against the other satellites. Slips cost availability, not accuracy, while 6-8 satellites stay
  locked through each epoch.

### 4.2 The terms

From `sim/gnss_timing/timing_budget.py`, 1 sigma, ps. "Smoothed" means over 10-100 s, or a Kalman smoother using the
GPSDO's measured wander model.

| group | term | 1 s epoch | smoothed | kind | basis |
|---|---|---|---|---|---|
| pod | TX flip-flop vs sampler aperture | 0.1 (3.8 unmeasured bound) | 0.1 | fold | section 1.5 |
| pod | ADCLK944 skew drift | 0.1 | 0.1 | data sheet | 75 fs/C bound |
| pod | sampler and clock jitter | 0 | 0 | data sheet | NB7V52M 0.2 typ / 0.8 max ps rms, the clock about 0.1 ps: random per sample, it averages over each 1 ms correlation's 3.75 M samples; as aperture jitter it limits SNR to 42-50 dB, far above the GNSS signals |
| pod | front end (4 SAWs, 4 LNAs) in the zone | 1.4 | 1.4 | **assumed** | section 2.8: 4 x 10 ns x 35 ppm/C x 0.92 C, and the LNAs' 0.035 ps/C each. Neither a delay nor a coefficient is in the SAW's or the LNA's data sheet (the audit of 2026-12-28, gnss); 3.3 ps if the filters are 25 ns |
| pod | transmit chain after the flip-flop | 1.0 | 1.0 | model | sim/PATH_MODEL.md |
| drone RF | GNSS antenna LNA and filters | 8.7 | 8.7 | **assumed** | 25 ns x 35 ppm/C x 10 C over a flight; no vendor publishes it. 35 ppm/C is a LiTaO3 SAW's, as section 2.8 takes for the pod's own (20 ppm/C, 5.0 ps, until 2026-12-28); a ceramic or compensated filter would be 10-20 |
| drone RF | 0.8 m of cable and the splitter | 3.4 | 3.4 | published | -0.42 ps/C/m (Powers et al., USNO, [PTTI 1998](https://apps.dtic.mil/sti/pdfs/ADA509470.pdf)) x 10 C |
| drone RF | **the lever arm, GNSS antenna to transmit antenna, under an attitude error** | 17.5 | 17.5 | **assumed** | 0.6 m, mostly vertical (the upper end of TIMING_LINK_OPTIONS.md 8.4's guess from one photograph, 0.4-0.6 m) x 1 deg of roll or pitch error = 10.5 mm sideways (35 ps); a telescope that sees the drone at 60 deg elevation has cos(60 deg) of that along its line of sight, 5.2 mm. The same as 0.3 m of arm across the line of sight x 1 deg, which is how the concept audit's report words it. Overhead 0; at 30 deg elevation 30 ps. Geometry, not the clock: see below |
| drone RF | **the carrier's wind-up with yaw, corrected by the logged heading** | 0.5 | 0.5 | **assumed** | one turn of the antenna about its axis is one L1 cycle on every satellite: 634.8 ps a turn, 1.76 ps a degree, and the clock solution takes it for the clock. **The total uses the corrected case:** the logged heading subtracted, known to 0.3 deg. Not corrected: 8.8 ps for +-5 deg of yaw, 317 ps for a half turn at the end of a raster line |
| GNSS | carrier thermal noise, after the one-bit loss | 0.7 | 0.1 | calc | drone 42 dB-Hz 15 Hz, ground 45 dB-Hz 5 Hz, 25 satellites |
| GNSS | carrier multipath (drone 10 mm, ground 5 mm a satellite) | 7.5 | 3.0 | **assumed** | the drone's decorrelates in 10-60 s, the ground's in ~10 min |
| GNSS | **troposphere between ground and drone, after a model** | 8.0 | 8.0 | calc | see below |
| GNSS | ionosphere | 3.2 | 3.2 | **assumed** | single frequency: 0.162 m of L1 delay a TECU x a gradient of 2 TECU per 100 km x 300 m = 0.97 mm at the zenith. A quiet 0.5 TECU per 100 km gives 0.8 ps, a disturbed 10 gives 16 ps, low satellites up to 1.5 times these. ("Under 0.01 mm" until 2026-12-28) |
| GNSS | satellite orbits and clocks | 0 | 0 | calc | cancel in single differences |
| GNSS | antenna phase-centre variation with attitude | 3.0 | 3.0 | assumed | about 1 mm for 15 deg of tilt, using the RTK phase-centre position consistently (otherwise a PCO of 3-5 cm tilted 15 deg leaks up to about 15 ps) |
| GNSS | interpolation between epochs | 5.0 | 1.0 | measured | LBE-1421 pair: 8.3 ps over 1 s; 10 Hz epochs or a smoother make it about 1 ps |
| ground | the ground station's antenna, cable and front end | 4.0 | 4.0 | assumed | shaded and insulated; 10-20 ps in the sun |
| | **RSS** | **24.0** | **22.5** | | worst-case sum, smoothed: **55.0 ps** |
| | RSS without the lever arm (the clock alone) | 16.5 | 14.2 | | worst-case sum, smoothed: 37.6 ps |
| | the same two, smoothed, if the wind-up is not corrected (+-5 deg of yaw, 8.8 ps) | | 24.1 and 16.7 | | with the lever arm, and the clock alone |

Until the audit of 2026-12-28 (docs/audit_2026-12-28/ in DroneChirp-ECP5: concept, findings 10 and 20; gnss, section
3.7) the table had no lever arm and no wind-up, 5.0 ps for the antenna and 0 for the ionosphere, and totalled 14.5 and
11.8 ps RSS and 30 ps summed.

**The troposphere.** The zenith delay falls about 4-5 cm (130-170 ps) between the ground and 120 m: 3.3 cm hydrostatic
(1.2 hPa per 10 m) plus 0.6-1.8 cm wet. The clock solution absorbs it times the mean mapping, about 1.6: up to
250 ps over a scan's altitude range.
- **Model it with altitude** (Saastamoinen with both barometers). The hydrostatic part is then known to under 1 %.
- **The wet part** is uncertain to about 20 % without a hygrometer on the drone; that leaves 5-15 ps, correlated with
  altitude. That is the reason for a temperature and humidity sensor on the drone.
- **The radio path too.** The same air adds (n - 1) x path to the drone-telescope path; the NF2FF geometry should use
  one refractivity profile for both.

**Two antennas.** Each lane gives its own clock solution on the one pod clock.
- **Their difference** is the two front ends' and antennas' delay difference, plus the error in the two antennas'
  relative position (the F9Ps' moving-base RELPOSNED, a few mm). It is a continuous monitor of the off-pod terms
  above.
- **Their mean** halves the airframe multipath's variance where the two antennas' multipath is independent (they are
  0.3-1 m apart on different arms).
- **The lever arm** from either antenna to the transmit antenna's phase centre needs the attitude; that is the NF2FF's
  geometry (Phase_Coherence_Schemes.md, Step 6), not the clock. It is in the table all the same since 2026-12-28,
  because no other table carried it and the NF2FF phase sees it as it sees a clock error.
  - The arm and the attitude error are assumed: 0.6 m and 1 degree. A tape measure and the autopilot's own figure
    replace them. A 0.3 m arm halves the term; 2 degrees doubles it.
  - It needs the attitude log on the samples' time base, and the antenna's phase centre against frequency.
- **The wind-up** needs the yaw from the same log. The satellites' waves are circularly polarised, so turning the
  antenna about its axis shifts every satellite's carrier alike, and the clock solution cannot tell that from the
  clock. Positioning does not see it for the same reason.
  - Subtract the logged heading, and fly each scan at a fixed heading.
  - A ground test: turn the drone by hand through a full turn and see 635 ps.

**The pod's share is under 2 ps** (1.4 + 1.0 + 0.1 + 0.1). Without the fold it is still within 4 ps.
- **The budget is set off the pod:** the lever arm, the troposphere, multipath, and the antennas' and cables' thermal
  delays on both ends.
- **The assumed terms** (lever arm, antenna, ionosphere, multipath, PCV, the ground station, the pod's own filters)
  carry the uncertainty: 85 % of the variance, and 61 % of the clock's alone (`build/gnss_timing/timing_budget.json`).
  The RSS of 22 ps (14 ps for the clock alone) is under the target's lower edge of 33 ps. The worst-case sum is not:
  38 ps for the clock alone and 55 ps with the lever arm, both inside the 33-67 ps band.

**The heated zone's thermal drift budget (added 2026-11-26, from thermal agent 2; docs/THERMAL.md 8).** The
zone's lab-to-flight drift on the non-common path with the fold running is held to **4.6 ps** worst case over the
cover's h variants. P2f covers the passive path, the four SAWs and four LNAs of the lane, and the fan-out's skew. The
4.6 ps is this table's 1.6 ps of in-zone terms at ±0.92 C, plus the 3 ps that then lay between the table's worst-case
sum (30 ps) and the 33 ps target. It is the thermal acceptance of both boards (sim/thermal_timing.py).
- **That slack is gone since 2026-12-28:** the table now sums to 38 ps for the clock alone and 55 ps with the lever
  arm. The gate stays at 4.6 ps as it was set; it is not derived again after the result. The zone's own terms have
  not changed, and 4.6 ps is a twelfth of the sum. Whether to keep, tighten or re-derive it is the owner's to decide.
- The other paths are reported against proposed targets: P3, the eye; P4, the ECP5's monitor (1.5 ps).
- P1 and P2 aren't gated until the LMX2572's and NB7V52M's delay tempcos are measured at bring-up (THERMAL.md 6).

### 4.3 How the RTK position error enters

Solving the clock from carrier phase needs the antenna's position. An RTK error dr moves the clock solution by
u.dr / c, where u is the mean unit vector to the satellites. For the NF2FF, the chirp's arrival at the telescope is
modelled with the same position and the same clock, so the error in the modelled arrival is

    (e - u) . dr / c

with e the unit vector from the telescope to the drone. For a drone above the telescope, e and u both point up and
partly cancel (timing_budget.py):

| drone seen from the telescope | vertical error 2 cm: with the GNSS clock (position alone) | horizontal 1 cm along e |
|---|---|---|
| overhead | **25 ps** (67) | 0 |
| 60 deg elevation | 16 ps (58) | 17 ps |
| 30 deg elevation | 8 ps (33) | 29 ps |

So the RTK error is not added on top of the timing budget; it enters as (e - u). The timing terms of 4.2 add in
quadrature to that, not to the full 33-67 ps.
- **Caveat:** this is first-order geometry, with u weighted uniformly over a 15 deg mask.
- **It assumes one position solution** for both uses: the GNSS clock and the NF2FF. The processing half should keep it
  that way.

### 4.4 Against averaging time

![drone - ground timing against tau](../images/gnss_timing/timing_tdev.png)

*Blue: the measured phase wander between the two LBE-1421s (sky day 2026-09-01, Phase_Coherence_Schemes.md). Orange:
the GNSS carrier-phase estimate's error, a model: the 1 s white terms averaging down to the slow floor of 4.2. Green:
the GPSDO pair holds for 2-3 s, GNSS takes over beyond. The crossover is at about 15 ps, and the curve stays near
14 ps to an hour. The figure is of the clock: the lever arm is not in it.*

### 4.5 Which data products meet the target

| product | precision | meets 33-67 ps? |
|---|---|---|
| drone chirp start against GNSS time, drone alone, L1 code | 1-10 ns | no; it is the absolute anchor ("tens of ns is fine") |
| drone chirp start against GNSS time, drone alone, L1 carrier | drifts with the ionosphere: 0.3-3 ns an hour | no |
| **drone minus ground clock, L1 carrier, common view, 1 Hz epochs, smoothed over 10-100 s, GPSDO in between** | **14 ps RSS, 38 ps worst-case sum**, from 1 s to the whole flight; 22 ps and 55 ps with the lever arm to the transmit antenna; the heading logged and subtracted | **yes in RSS**; the worst-case sum is inside the band, not under it |
| the same at 10 Hz epochs | about the same; removes the interpolation term | yes |
| the same with dual frequency (rev B) | about sqrt(2) less multipath; faster integer fixing; removes the ionosphere's 3 ps (16 ps on a disturbed day) | yes in RSS |
| F9P RXM-RAWX instead of the pod (measures the F9P's own TCXO) | ns: the wrong clock (Phase_Coherence_Schemes.md, "F9P RAWX vs GNSS-SDR") | no: a cross-check only |

---

## 5. Pod changes

| | change | notes |
|---|---|---|
| inputs | two GNSS inputs, **edge SMAs on the body's long edges** (x = 0 and 80, beside each front end), or U.FL inside the cover with short PTFE pigtails | SMA matches the other four jacks and survives handling. Either way: a series DC block and a 0.05 pF ESD diode at the jack |
| front ends | two chains (section 2.3): 4 SAFFB1G56AC0F0A, 4 BGA524N6, one pi-pad, each in a two-compartment shield frame | in the zone; each input at the board's edge, a frame wall between it and the transmit flip-flop, and far from the REF IN route |
| samplers | two NB7V52Ms, **beside their transmit flip-flops**, clocked from ADCLK944 Q1 (sampler 0, beside flip-flop A) and Q3 (sampler 1, beside flip-flop B). As routed (rev B) the samplers' clocks are short top-layer lines and the flip-flops' longer In2 lines, a fixed offset of 180-215 ps (section 1.4) | the offset is calibrated out and drifts 0.03 ps at most. Same bias network as the transmit flip-flops (INTERFACES.md 3.4); R held inactive |
| injection | per lane: Q and Q-bar of the transmit flip-flop, through DC blocks (the flip-flop's outputs sit near 2.3 V, the sampler's inputs at 1.88 V) and a few hundred ohms each, into D and D-bar, with a shunt C for tau = 130 ps; DNP-able | sets the injected level to -20 dB of the GNSS noise. The existing 20 ohm loopback taps stay |
| RX mux | proposed: one TI **HD3SS3212** (2 channels, 2:1, 8-9 GHz) for both lanes. **As built (RC2.1): four, two a lane** (I1): the RX mux U711 / U811 (common side to `RX0`/`RX1`, B the loopback, C the sampler) and the tap switch U712 / U812 (the flip-flop's tap to the RX mux, or to a 49.9 ohm dummy); `S_RX_SEL` on all four SEL pins | **keeps the loopback BER check and the eye search** unchanged (loopback mode at start-up and on demand). JLCPCB C544517, 4,158 in stock, $1.81 |
| supplies | LP5907-2.8 (`+2V8_GNSS`) from +3V3 for the eight LNAs; the samplers on `+2V5_CML` | `+2V5_CML` up about 0.22 A; check the TPS7A9401's dissipation outside the zone |
| controls | `S_RX_SEL` (S9; RC2.1 S2), `S_GNSS_EN` (S7; RC2.1 S3), each 10 k to ground on the pod, through the centre bridge | the pMCU has no free pins; S-lines need none |
| F9P PPS | a 2-pin input (JST-GH or U.FL), a 74LVC1G17 at VIO, to S11 (L4, today a test pad) | the GPSDO's PPS stays on PPS IN / `S_PPS` (S6; RC2.1 S13) |
| F9P data | each F9P's Qwiic I2C port, through a TCA9511A per F9P to two S lines (as built: J901, U903 to S13/S15; J902, U906 to S16/S14; RC2.1: S7/S14 and S6/S15); no USB (this row said USB to the Brain-1 until 2026-12-01) | I9 |
| telemetry | none new: the samplers share the flip-flops' loop sensors. Log TMP117s and `+2V5_CML` with the GNSS data (I10) | |
| documents | INTERFACES.md sections 1 (`S_RX_SEL`, `S_GNSS_EN`, `S_PPS_F9P` and RX0/RX1's new meaning), 2 (Q1/Q3 used), 3.7 (the loopback now behind a mux); the band table's notches | |

**Floorplan notes, not a layout.**
- **Add a strip about 22 mm long across the body**, in the zone between the cold slot and the flip-flop row, and move
  everything below it down. The body becomes about 80 x 132 mm and the pod 145 mm long.
- **In the strip:**
  - each lane's front-end frame runs from its long edge (the GNSS jack) inward;
  - each sampler ends up beside its transmit flip-flop;
  - the mux sits by the centre bridge, so the RX lines cross the cold slot where they do today.
- **What this gives:**
  - the GNSS inputs and front ends are about 80 mm from the transmit jacks and away from the REF IN route up the centre
    (2.6, 3.4);
  - the front-end outputs meet their samplers in a few mm;
  - the samplers' outputs reach the connector directly.
- **The weak point:** each front end's input sits 15-20 mm from its transmit flip-flop, with a frame wall between.
  Check section 3.3's 43-59 dB there (openEMS, as sim/em_stubs did, or the bench fold). If it falls short, turn the
  chain so that its input lies at the strip's far corner.
- **Then rerun:**
  - the thermal model (more zone area, +0.75 W);
  - the router;
  - the planes (the strip's In2 is ground under the chains);
  - the cover's drawing.

---

## 6. Recommendation and phased plan

**Recommendation:**
- **build sampler A** with L1-only lanes, one antenna per lane, the injection fold and the loopback mux;
- **put the front ends in the zone;**
- **fix the band plan in C and D before ordering:** the L2-group pattern notch and the L2/L5 ceramic notches. B
  needs only its pattern.

| phase | what | hardware | measures | gate to the next |
|---|---|---|---|---|
| **0. bench, now** | one-bit GNSS through a GTP receiver with no new board (sampler B on the bench Brain-1, its RX CDR held: an antenna, splitter, the GPIO Labs L1 LNA and filter, 30-40 dB more gain, into an RX pair through a breakout such as the SZG-BRK-TXR) | existing | capture 0.1-1 s of raw RX bits to DDR; offline DDC and GNSS-SDR; compare C/N0 with the F9P on the same antenna | satellites acquired; C/N0 within 1-2 dB of the F9P's less the predicted 0.6 dB, with the offline DDC's output at 8 bits (`onebit_ddc.py` requant 8). At 2 bits (the recorder's format, GATEWARE.md 1.4) the prediction is 0.6 + 0.5 dB; the 0.5 dB is the 2-bit requantization, not the sampler |
| **1. bench, the sampler** | an NB7V52M evaluation board clocked from a 3.75 GHz generator, its Q into the GTP; the injection on a breadboard | eval boards | the comparator's resolution: the one-bit gain of a weak CW against sigma, 10-300 mV; offset; the fold's TDC against a delay line; the LNA chain's S21, ripple and stability in a frame; SAW phase against temperature | sigma >= 50 mV gives the theoretical gain; fold within 0.2 ps of a known 2 ps step |
| **2. on the drone, before any pod change** | VNA isolation between the transmit antenna and each GNSS antenna (3.1); the F9P's C/N0, jamming flags (SEC-SIG, MON-RF) and RTK fix with the transmitter in each band and at each attenuation | the drone, a bias tee | the real isolation; the real L2 loss | confirms the band-plan fix (3.5) |
| **3. pod rev B, minimum viable** | one lane in use (antenna 1, L1; rev B fits both); record the one-bit stream or the DDC's output to storage; post-process (GNSS-SDR, RTKLIB) | rev B, which has section 5's changes (this row said rev A until 2026-12-01) | zero-baseline then short-baseline against the ground RFSoC, both on LBE-1421s, with the RFSoC also recording both 10 MHz outputs: the decisive test of Phase_Coherence_Schemes.md. Report the smoothed residual of the clock difference against the 10 MHz truth | the residual, smoothed to 0.1 Hz and its mean removed, stays within ±30 ps over 30 min (the worst-case sum, 4.2); its rms should be about 12 ps (the RSS) and over 15 ps is investigated, not failed |
| **4. full** | both lanes; real-time tracking and the data product in the FPGA (GATEWARE.md tier 3); flights with the ground RFSoC; the antennas' thermal coefficient from a heated-antenna test | | the lane-to-lane difference (a front-end monitor); flight Allan deviation | the NF2FF phase closure |
| 5. options for a later revision (not in rev B) | tri-band lanes (only with 3.5's fixes and 65 dB of on-pod isolation); the dither floor | | | |

**Measure first, in this order:**
1. the drone's isolation and the F9P's L2 loss with the transmitter on. This settles the band plan, which is needed
   before any order;
2. the NB7V52M's small-signal resolution;
3. the front-end chain's stability and its phase against temperature;
4. on the first board:
   - S21 from each GNSS input to each TX jack (at most -19 dB);
   - the fold's leak test (3.3);
   - a terminated-input capture for the reference's lines (2.6: 1500, 1562.5 and 1625 MHz from the flight's 125 MHz;
     1560-1600 MHz from a lab 10 MHz);
   - from the GPSDO board ([GPSDO_LESSONS.md](GPSDO_LESSONS.md) 4, 6 and 8): with the fold running, toggle every state (TX_EN,
     each channel's band, `S_GNSS_EN`, the other lane) and look for steps in the TDC; step the set point 63 -> 67 C and
     log the TDC, each lane's carrier phase and loop sensors U505 / U508 beside the cans; step REF IN's amplitude and
     read the transmit phase against it.

**Most likely causes of a dead-on-arrival GNSS lane, and what rescues each:**

| cause | rescue on the board |
|---|---|
| the chain (62.5 dB as built, 73 dB less its 10 dB pad) oscillates | the pad's value (R701-R703, R801-R803: 10 dB as built; 17-20 dB takes the chain to 52.5-55.5 dB, section 2.7), the frame's lid; `S_GNSS_EN` to prove it (oscillation with the input terminated, which stops when the LNAs are switched off). There is no bypass of LNA4 on the board |
| the NB7V52M's threshold or resolution is worse than inferred | the pad (more level, up to about 150 mV sigma inside its input range); the injection network doubles as an offset probe |
| the transmitter leaks into the front end above the target | the fold measures it; the gateware's TX-synchronous canceller removes a periodic leak; a frame lid |
| the loop through the air biases the clock | S21 measured; lower the antenna-side gain with the pad; it is a near-constant bias, flagged by the lane-to-lane difference if the two lanes differ |
| the mux or the RX lane misbehaves | `S_RX_SEL` low returns the pod to today's loopback; the samplers can be DNP |
| the drone's own 5.8 GHz video lands on L1 | four SAWs; choose video channels below 5850 MHz |

---

## Sources

- **Jason's prior work:**
  - [Phase_Coherence_Schemes.md](../../../../DroneSDR/GPS-RTK-ZED-F9P-playing/Phase_Coherence_Schemes.md): Scheme 4, the
    audit of its 3 ps, the roof level budget, and the measured GPSDO wander;
  - GPS-RTK-ZED-F9P-playing/README.md;
  - GPSDO-comparison/README.md and sky-day-20260901-analysis.md: the drone LBE-1421's wander, 8.3 ps at 1 s and
    89-172 ns over a flight;
  - gps_timetagging and gpsplay;
  - ~/pcbs/GPSDO-PYNQ-Z2/README.md: the DDMTD, 0.18 ps at 1 s.
- **This repository:** PLAN.md, docs/INTERFACES.md, docs/LAYOUT.md, gateware/README.md section 9,
  sim/consigned_parts/README.md, sim/integrated_filters/README.md and its curves, sim/THERMAL_LAYOUT.md,
  sim/PATH_MODEL.md, docs/study/ONEBIT_TRANSMITTER_STUDY.md.
- **Parts:**
  - onsemi [NB7V52M](https://www.onsemi.com/pdf/datasheet/nb7v52m-d.pdf) (`datasheets/nb7v52m.pdf`);
  - ADI [ADCLK944](https://www.analog.com/media/en/technical-documentation/data-sheets/ADCLK944.pdf);
  - Murata SAFFB1G56AC0F0A ([LCSC copy](https://atta.szlcsc.com/upload/public/pdf/source/20220620/B0181079F2B7AC1B3BDA54ECB60BBE06.pdf),
    `datasheets/gnss_timing/`);
  - Infineon [BGA524N6](https://www.infineon.com/api/redirect/ispn/BGA524N6);
  - ADI [MAX2659](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX2659.pdf);
  - TI [HD3SS3212](https://www.ti.com/lit/ds/symlink/hd3ss3212.pdf);
  - TI [LP5907](https://www.ti.com/lit/ds/symlink/lp5907.pdf);
  - ADI [HMC674LP3E](https://www.analog.com/en/products/hmc674lp3e.html) and
    [ADCMP572](https://www.analog.com/en/products/adcmp572.html): latched comparators, rejected. They are single
    latches (not full-rate NRZ), the HMC674 needs -3 V, and the ADCMP572 is $52 with 8 at JLCPCB;
  - Kyocera [SF11-1197M5UUB1](https://ele.kyocera.com/assets/products/saw-device/specification/SF11-1197M5UUB1_DS.pdf);
  - Abracon [ABSTS5A2-210M011M](https://www.mouser.com/datasheet/3/184/1/ABSTS5A2_210M011M.pdf).
- **Xilinx/AMD:**
  - [DS187](https://docs.amd.com/v/u/en-US/ds187-XC7Z010-XC7Z020-Data-Sheet): GTP RX 150-2000 mVppd, run length
    512 UI;
  - [UG482](https://docs.amd.com/v/u/en-US/ug482_7Series_GTP_Transceivers): RX CDR lock to reference (local copies in
    `datasheets/xilinx/`).
- **u-blox:**
  - [ZED-F9P data sheet](https://www.mouser.com/datasheet/2/813/ZED_F9P_Data_Sheet-2489427.pdf): time pulse 30 ns rms;
    UART1/2, I2C (DDC), SPI, USB;
  - [ZED-F9P integration manual](https://content.u-blox.com/sites/default/files/ZED-F9P_IntegrationManual_UBX-18010802.pdf).
- **Signal levels:**
  - [IS-GPS-200](https://www.gps.gov/technical/icwg/IS-GPS-200N.pdf): L1 C/A -158.5 dBW;
  - [Galileo OS SIS ICD](https://www.gsc-europa.eu/sites/default/files/sites/all/files/Galileo_OS_SIS_ICD_v2.0.pdf):
    E1 -157 dBW;
  - BeiDou B1I ICD: -163 dBW MEO;
  - GLONASS ICD: -161 dBW.
- **One-bit quantization:**
  - J. H. Van Vleck and D. Middleton, "The spectrum of clipped noise", Proc. IEEE 54(1), 1966;
  - M. Stein et al., [arXiv 1703.02072](https://arxiv.org/pdf/1703.02072): oversampling recovers about 1 dB;
  - C. Hegarty, MITRE [09-3995](https://www.mitre.org/sites/default/files/pdf/09_3995.pdf): quantization losses.
- **Timing hardware:**
  - Powers et al., USNO, [PTTI 1998](https://apps.dtic.mil/sti/pdfs/ADA509470.pdf): antenna cable -0.42 ps/C/m;
  - White Rabbit temperature effects, [arXiv 1406.4223](https://arxiv.org/pdf/1406.4223).
- **GNSS:** E. D. Kaplan and C. J. Hegarty, *Understanding GPS/GNSS*, 3rd ed.: PLL and DLL thermal noise.
  J. Saastamoinen (1972): tropospheric delay.

## Files

| file | what |
|---|---|
| `sim/gnss_timing/onebit_gnss.py` | the one-bit loss (arcsine law and Monte Carlo), aliasing; `build/gnss_timing/onebit_gnss.json`, `docs/images/gnss_timing/onebit_spectra.png` |
| `sim/gnss_timing/budget.py` | level plan, C/N0, isolation, self-interference, on-pod and loop requirements, aliases; `build/gnss_timing/budget.md` / `.json`, `docs/images/gnss_timing/self_interference.png` |
| `sim/gnss_timing/pattern_notch_check.py` | 6000-bit patterns with GNSS-group notches for B, C, D; `build/gnss_timing/pattern_*.txt` |
| `sim/gnss_timing/injection_tdc.py` | the injection fold as a TDC, its fit with a constant term, the threshold offset's effect with and without it; `build/gnss_timing/injection_tdc.json` |
| [`GPSDO_LESSONS.md`](GPSDO_LESSONS.md) | what the GPSDO-PYNQ-Z2 board's front end taught, mapped onto the pod's receive side |
| `sim/gnss_timing/timing_budget.py` | the timing budget, the (e - u) table, the tau figure; `build/gnss_timing/timing_budget.md`, `docs/images/gnss_timing/timing_tdev.png` |
| `datasheets/gnss_timing/` (git-ignored) | Murata SAW data sheets and their text |

Run order: `onebit_gnss.py`, `pattern_notch_check.py`, `budget.py`, `injection_tdc.py`, `timing_budget.py`. Each
takes 10 s to 3 min.
