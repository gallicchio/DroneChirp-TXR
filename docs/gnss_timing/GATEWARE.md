# GNSS timing on DroneChirp-TXR: the gateware, the data products and the processing

2026-11-23. The FPGA and software half of Jason's Prompt 14 (CLAUDE_CODE_CHAT.md): turn the two GTP receive lanes into
one-bit GNSS samplers, so the chirp's start time is known against GNSS time, its drift to tens of picoseconds. The
hardware half is [FRONTEND.md](FRONTEND.md); its **Interface** section (I1-I11) is the contract, and this document
meets it item by item (section 0).

**Nothing here has run on hardware.** The numbers come from:
- the scripts in [`sim/gnss_timing/`](../../sim/gnss_timing/): a bit-exact DDC model, one-bit simulations, budgets;
- RTL for the DDC and the injection fold, checked bit for bit against the model in Icarus and placed and routed in
  Vivado 2024.1 for the XC7Z012S;
- the Brain-1's stock image, queried read-only on board A (2026-11-23);
- the data sheets and Jason's own measurements, as cited.

Section 8 lists what to measure first.

## Summary

**Verdict: feasible.** A two-lane, L1-group, one-bit receiver fits the XC7Z012S beside today's gateware, and it
records baseband that GNSS-SDR and RTKLIB process like the RFSoC's. Its clock measurement sits under the RTK error
it has to beat. The precision is set by multipath, the troposphere and the antennas, not by the one bit.

| | |
|---|---|
| **Sampler** | FRONTEND.md's sampler A: an NB7V52M on the transmit flip-flops' own clock edges, its bits into the GTP receiver as ordinary synchronous data (CDR tracking, about 72-83 % transitions, longest run 13 bits in simulation). Sampler B, the GTP sampling the RF itself, is a bench-only first step |
| **One-bit loss** | **0.57-0.64 dB** for the L1-group lane (Bussgang, weak-signal: 0.63 L1, 0.57 B1I, 0.57 G1), agreeing with FRONTEND.md's 0.56-0.65. A broadband floor 20 dB under the in-band density would lower it to 0.3 dB. An earlier 0.31 dB here was an artifact, and is withdrawn (section 2.4) |
| **DDC** | per lane: **L1/E1 at 1575.42 MHz (6.25 MS/s), B1I at 1561.098 (6.25 MS/s), G1 at 1602 (12.5 MS/s)**, 2-bit I/Q. One-bit input, 20 samples a clock: a distributed-arithmetic window (no multipliers), one complex rotation per word, a CIC and a FIR. The fixed point costs 0.01 dB, the 2-bit output 0.44-0.50 dB |
| **Resources, measured** | one lane, the injection fold plus three channels: **3,515 LUTs, 4,949 FFs, 8 BRAM tiles, 23 DSP48s**, timing met at 187.5 MHz (WNS +0.19 ns, WHS +0.07 ns). The whole recording tier with both lanes, a DMA writer and the extras: **46 % of LUTs, 35 % of FFs, 39 % of BRAM, 43 % of DSPs**, today's gateware included |
| **Recommended tier** | **build (a), snapshots to DDR with the fold, first** (2-4 weeks), then **(b), continuous 2-bit baseband to storage for offline GNSS-SDR and RTKLIB** (6-10 weeks). Tier (c), real-time tracking in the PL with loops on the Brain-1's **one** Cortex-A9, fits (81 % of LUTs) but adds nothing to the data product |
| **Data product** | the GPS-time of TX word 0 of every chirp, as the drone chirp clock minus the ground RFSoC's ADC clock, from carrier-phase single differences in common view (Scheme 4, extended). Absolute: about 1-3 ns (code). **Drift: 4-7 ps (1 sigma) for the GNSS clock measurement with 15-25 satellites; about 14 ps RSS and 38 ps worst-case sum with every term of FRONTEND.md 4.2's clock (12 and 30 ps until 2026-12-28), and 22 ps RSS with the lever arm to the transmit antenna** |
| **Against the target** | the RTK error enters the NF2FF's arrival time as (e - u) . dr, not as dr: **15-25 ps** for 1 cm / 2 cm RTK, against 33-67 ps for the position alone (both documents agree) |

**The main risks:**
1. The GNSS antennas' and cables' delay against temperature. It is common to every satellite, so no internal
   diagnostic sees it. Assumed 5 + 3.4 ps; it must be measured.
2. Self-interference into a limiter with no dynamic range. The interference must stay 10 dB under the noise at the
   sampler, or be periodic with the pattern, so the canceller can take it out. The canceller protects the pod's
   samplers only, never the ZED-F9Ps.
3. The Brain-1's stock image:
   - one CPU core;
   - no DMA-buffer allocator (no CMA);
   - no USB serial driver (`CONFIG_USB_ACM` and `CONFIG_USB_SERIAL` unset). That no longer matters for the
     ZED-F9Ps: they are read over their Qwiic I2C ports, never USB (section 6);
   - SD in high-speed mode (25 MB/s bus).

   Storage of the full L1 group from two lanes, 25 MB/s, would need Gigabit Ethernet to a companion computer.
   **There is none** (Jason, 2026-11-25: a Cube Orange flight controller and this board only). So the recording is
   L1/E1 + B1I (12.5 MB/s, two lanes) to the Brain-1's microSD, with G1 dropped or recorded in short snapshots.
   docs/TELEMETRY.md §5 adds each ZED-F9P's Qwiic I2C port (item 12) and the Cube Orange's MAVLink TELEM port
   (item 13) on SYZYGY S lines.
4. Slips of whole bits (266.67 ps each). The fold and the lag tracker catch them within 10 ms. They must be
   flagged, never smoothed.
5. Tier (c)'s cost: months of correlator, loop and verification work, for monitoring only.

---

## 0. The interface, item by item

| FRONTEND.md | What the gateware does | Section |
|---|---|---|
| I1 lanes, two HD3SS3212s a lane (RX mux U711 / U811, tap switch U712 / U812), all four on `S_RX_SEL` | GNSS mode feeds sampler bits to `RX0` (antenna 1) and `RX1` (antenna 2); loopback mode is today's design, unchanged | 1.1 |
| I2 `S_RX_SEL` on S9 (FPGA pin **N6**; RC2.1: S2, N1) | driven by `IO_CTRL[16]` (built, `rtl/dctx_top.v`); low after configuration, so start-up is loopback; every change is followed by an RX soft reset (`dctx.py rxsel`) and a new fold | 1.1 |
| I3 `S_GNSS_EN` on S7 (pin **N5**; RC2.1: S3, N3) | `IO_CTRL[17]` (built; `dctx.py gnss`); the "front end alive" test toggles it and compares in-band power and bit balance | 1.1, 4.2 |
| I4 what a bit is | RX bit n = 1 when D is above threshold at edge E(n + K); polarity from the fold, applied with `RXPOLARITY` | 1.2, 1.4 |
| I5 when a bit is taken | the DDC's output lattice is locked to the TX bit index through Delta = K - K_tx; **every data block carries it** (the block index, 3.2) | 1.4 |
| I6 what the bits contain | the L1 group 1559-1606 MHz: channels L1/E1, B1I, G1 (2.1); the tri-band lane is Appendix A | 2 |
| I7 the injection | **the fold**: 6000 counters a lane, BRAM, read out each second (1 s: K - K_tx, polarity, gain, sub-bit TDC); a three-lag tracker every 10 ms; a correlator for long patterns | 1.5 |
| I8 PPS | `S_PPS` (S6, FPGA pin P3; RC2.1: S13, L5) stays the GPSDO's PPS; **a second tagger on S11 (pin L4)** for the ZED-F9P's TIMEPULSE, sharing the P2C_CLK MMCM's BUFIO/BUFR region | 4.2, 6 |
| I9 ZED-F9P data | **each F9P's Qwiic I2C port**, never its UARTs and no USB: two buses, each through a TCA9511A hot-swap buffer on the pod (F9P A on S13/S15, F9P B on S16/S14, SDA/SCL; RC2.1: S7/S14, S6/S15; docs/INTERFACES.md rows 33-36, docs/TELEMETRY.md item 12). The gateware needs two I2C masters on those pins: not written yet, and they must free a stuck bus themselves (nine SCL clocks): the TCA9511A does not | 6 |
| I10 logged telemetry | the pod's registers at 4 Hz with the data, plus the Zynq's XADC die temperature | 4.2 |
| I11 per-board constants | carried in the session file; the data product applies them | 4.1 |

---

## 1. The GTP receive side

### 1.1 Modes, the S lines and the sequence

Two outputs and two inputs on bank 34 (LVCMOS33, as the other S lines). The two outputs are built
(`rtl/dctx_top.v`, `constraints/dctx_pins.xdc`; in the bitstream of 2026-12-01, and on RC3's pins in that of 2026-12-08). They are bits 16 and 17 of
`IO_CTRL` (0x010), the register that also holds TX_EN's request, not a register of their own (an earlier draft of
this section named one `GNSS_CTRL`; there is none):

| Line (RC3, netlist rc3_9) | Pin | Direction | Register |
|---|---|---|---|
| `S_RX_SEL` (S9; RC2.1 S2, N1) | N6 | out | `IO_CTRL[16]`: 1 = the GNSS samplers, 0 = loopback (after configuration). `dctx.py rxsel gnss\|loopback` |
| `S_GNSS_EN` (S7; RC2.1 S3, N3) | N5 | out | `IO_CTRL[17]`: 1 = +2V8_GNSS on, the LNAs' supply (0 after configuration). `dctx.py gnss on\|off` |
| `S_PPS_F9P` (S11; RC2.1 the same) | L4 | in | its level in `STATUS[7]` today; the second PPS tagger, as `PPS_*` at 0x300, is not built |
| `S_PPS` (S6; RC2.1 S13, L5) | P3 | in | today's tagger, unchanged (its ISERDES at P3 since 2026-12-08) |

`IO_CTRL` is written only by read-modify-write of the writer's own bits (`dctx.io_ctrl_update`), so TX_EN's
commands leave `S_RX_SEL` and `S_GNSS_EN` alone and the reverse (gateware/README.md section 3).

On the pod (RC2.1, `hardware/checks/netlist.net`, and RC3 alike), `S_RX_SEL` drives the SEL pins of all four
HD3SS3212s and has a 10 k pull-down (R907). `S_GNSS_EN` drives the EN pin of the LP5907-2.8 (U901) that makes
+2V8_GNSS for the eight BGA524N6s, through 2.2 k with 10 k to ground (R902, R903); the LNAs' PON pins are tied to
their own supply. During configuration the FPGA's pull-ups (up to 330 uA if PUDC_B is low) can win against those
pull-downs, as gateware/README.md section 10 item 1 found for TX_EN. The consequence is harmless: GNSS mode and
powered LNAs while no design runs. The bitstream sets both low at once.

**The sequence** (a Linux start-up script, as the eye search is):

1. **Loopback** (`S_RX_SEL` = 0). Today's flow:
   - `dctx.py start`;
   - PRBS or a high-band pattern;
   - `eye_search.py`, which centres the transmit flip-flops;
   - a loopback BER count.

   The loopback alignment is kept as a cross-check on the fold's.
2. **Switch to GNSS** (`dctx.py rxsel gnss` does both; `dctx.py rxsel loopback` is the reverse):
   - `S_GNSS_EN` = 1, then the LNAs' supply and gain settle: the LP5907 turns on in 80 us typical, 150 us at most
     (lp5907.pdf, tON), and a BGA524N6 settles in 8 us (bga524n6.pdf, tS); `dctx.py` waits 2 ms. Then
     `S_RX_SEL` = 1;
   - an RX soft reset of both lanes, because the source behind the muxes changed: `CTRL[1]` alone, the wizard's RX
     reset machine. With TX and RX both on PLL0 it resets neither the PLL nor a TX MMCM (the generated
     `gtp_core_init.v` leaves its PLL and MMCM resets unconnected), so the transmit side carries on. The CDR
     relocks on the sampler's data (dense transitions), and the RX word boundary and buffer latency are new.
3. **The fold** runs for 100 ms. Software correlates it against the playing pattern and gets λ (the lag), the
   polarity, the injection's amplitude and, from a 1 s fold, the TDC (1.5).
4. **Lock the lattice.** Software writes the lattice shift and the lag tracker's alignment (1.4, 1.7), clears the
   counters, and starts the DDC at the next chirp boundary. The recorder starts.
5. **In flight**, every second: the fold dump, the TDC, the PPS records and the pod's telemetry. Every 10 ms: the lag
   tracker.

**The loopback check and the eye search coexist with GNSS by time-sharing.**
- **Four muxes, one select.** Each lane has two HD3SS3212s, its RX mux (U711, U811) and the tap switch behind it
  (U712, U812), and `S_RX_SEL` drives all four, so both lanes switch together: there is no "one lane checks while the other
  records."
- **The policy:**
  - run the eye search and a loopback BER count at start-up;
  - run them again after any PLL relock, REFCLK interruption, `ALERT_N` or TX reset;
  - otherwise, optionally, at a planned pause in the scan (a turn between legs).
- **The cost** is a gap of about 1-2 s on both lanes. The recording marks it with exact sample counts (1.4). GNSS-SDR
  reacquires, and the processing reconnects the carrier phase across the gap with the GPSDO's 8 ps at 1 s
  (section 5, step 4).
- **The fold also guards the transmit side.** It watches that the transmitted pattern is the one in the RAM
  (correlation at the expected lag) and its amplitude. That catches gross transmit errors (above about 1e-2), not
  the loopback's 1e-12.

### 1.2 Receiver settings for sampler A

Sampler A delivers clean CML NRZ, synchronous with the GTP's reference (both come from the pod's LMX2572), so the
receiver runs as it does for loopback today.

| Setting | Value | Why |
|---|---|---|
| CDR | normal tracking, the wizard's `RXCDR_CFG` (bench-proven with PRBS-31) | the data carries transitions on 72-83 % of bits, and simulation never saw a run longer than 13 bits, against 512 UI (DS187 Table 93). The CDR takes exactly one bit per bit received, so it never adds or drops a sample while locked |
| CDR lock indication | none: `RXCDRLOCK` is "Reserved" on the GTP (UG482 Table 4-11) | lock is inferred from the fold (a clean correlation peak at a constant lag), the bit balance and `RXBUFSTATUS` |
| Equalizer | LPM, wizard defaults, adaptation free | the eye is a short, clean CML link. Its group delay does not matter: the timing was fixed at the sampler, and the CDR follows whatever delay follows it |
| Termination | as today (programmable, 800 mV, AC-coupled on the pod) | |
| RX buffer | as today: on, with `RXUSRCLK` = the lane's own recovered clock | both sides of the buffer run on one clock, so it neither fills nor empties. Its latency is random at each reset; the fold measures it |
| Polarity | `RXPOLARITY` from the fold's sign | FRONTEND.md I4 leaves the RX pair's sense to be confirmed. A wrong sign would put a half cycle on every carrier phase (harmless for drift, bad for integer fixing) |
| Threshold | the pod's (no DAC: FRONTEND.md 2.4) | the gateware measures the offset: theta = sigma sqrt(2) erfinv(mean), from the bit balance each second. An offset up to 0.3 sigma is harmless |

### 1.3 Sampler B, for the bench only

FRONTEND.md 1.3 rejects sampler B for flight: its sampling clock runs through the reference path and the Zynq's GTP
PLL, outside the zone, and sits at a new phase after every reset. It is still the cheapest first experiment (phase 0,
section 8): a GNSS chain into an RX pair, on today's boards and pods.

| Setting | Value |
|---|---|
| CDR | **lock to reference from the reset on**: `RXCDRHOLD` = 1, `RXCDROVRDEN` = 0 (UG482 "RX CDR Lock to Reference", p. 144). A tracking CDR on a noise input random-walks its phase interpolator, and that walk would appear in the GNSS clock solution as wander |
| LPM loops | let them settle for 100 ms on the noise, then hold them: `RXLPMHFHOLD`, `RXLPMLFHOLD`, `RXOSHOLD` = 1. They are not on today's wizard ports; patch the generated `gtp_core_gt.v`, as the build already patches the clock module |
| Level | at least 150 mVppd differential (DS187 `DVPPIN`); about 300 mV rms of noise keeps sigma well above the slicer's unknown offset |
| What it measures | the GTP's sampling clock, not the chirp's. Fine for acquisition, C/N0 and the DDC; not for the data product |

### 1.4 The mapping between receive samples and transmit bits

**The definitions (FRONTEND.md I4, I5).**
- E(k) are the ADCLK944's edges, T = 266.667 ps apart.
- The transmit flip-flop launches TX bit m at E(m + K_tx). TX bit m is the m-th bit since the players' last SYNC:
  20 x the word count + the bit.
- The sampler decides RX bit n at E(n + K). RX bit n is the n-th bit since the lane's last RX reset:
  20 x the RX word count + the bit.

So RX bit n is taken on the edge that launches TX bit **m = n + Δ**, where **Δ = K - K_tx**. Δ is an integer, and
the RX reset, the TX reset and the buffers' latencies are all in it.

**What the fold measures** is λ: in RX bit n, the injected waveform is that of TX bit n + λ. Then **Δ = λ + d**,
where d is the injection path's whole-bit delay: the transmit flip-flop's clock-to-Q (200-350 ps), the network and
the low-pass, in whole bits, 1 or 2.
- d is a per-board constant, fixed by the parts.
- The fold's TDC places the transition within the bit. If the TDC ever sat near a bit boundary, d would be ambiguous
  and is then taken from continuity.
- It is an absolute offset of n x 266.67 ps, inside "tens of ns is fine". **What matters is that λ is measured
  continuously and never jumps unnoticed.**

**The chirps.** Pattern period L bits (6000 today). Chirp k starts with TX bit m = m_0 + L k, where m_0 is the TX bit
of word 0 at SYNC (0, or a known count after a pattern switch). So chirp k starts on the edge of RX bit

    n_k = m_0 + L k - Δ.

**The DDC lattice.** The DDC's output sample j of a channel with decimation D (= 600 for L1 and B1I, 300 for G1) is
centred on input bit n = n_0 + G + D j. G is the chain's integer group delay, from `onebit_ddc.py`:
- 6039 bits (1610.4 ns) for L1 and B1I;
- 2439 bits for G1.

Two choices make every output sample sit on a fixed TX bit:

| | How | Cost |
|---|---|---|
| **Equal group delays** | G1's input is delayed by 6039 - 2439 = **3600 bits = 180 words** in a small delay line. Then sample j of L1 and sample 2j of G1 are centred on the same edge | 1/2 BRAM18 or about 115 SRLs |
| **The lattice phase** | n_0 is chosen so that n_0 + 6039 + Δ ≡ 0 (mod 600). In hardware: a 0-19 bit barrel shift of the RX words (from the current and previous word) plus a choice of the word at which each channel's decimators start (mod 30 words for L1) | about 100 LUTs a lane |

Then **output sample j of L1 is centred on TX bit B + 600 j**, with B ≡ 0 (mod 600) and known. Every tenth L1 sample
(every twentieth G1 sample) is centred exactly on a chirp start, plus the constant 6039-bit group delay. GNSS-SDR's
receiver time, which counts samples, is then **the chirp clock**, and its clock bias is the chirp's (section 4.1).

**What each event does to the mapping:**

| Event | Δ | What the gateware does | Detected by |
|---|---|---|---|
| RX reset, mode switch, CDR relock | changes, by any amount | re-fold (100 ms), re-lock the lattice, restart the DDC. The block index records the gap and the TX bit index of the first new sample, so the converter inserts exactly the right number of zero samples | `RXRESETDONE`, `IO_CTRL[16:17]` writes, the fold |
| a CDR slip (not expected with a clean eye) | changes by +-1 | flag at once; re-lock the lattice at the next block boundary | the lag tracker within 10 ms; the PPS-latched counters; GNSS-SDR sees a common 0.42-cycle step at L1 (below) |
| TX reset, SYNC, the TX MMCM's phase (five, gateware/README.md section 9 item 1) | changes | as an RX reset; m_0 recorded | `TX_STAT`, the fold |
| pattern switch at a boundary | none | the fold and the canceller switch reference at the switch; m_0 and L recorded | `PAT_STAT` |
| eye search step (`SYSREF_DELAY`) | none: it moves the GTP's bits against the flip-flops, not the flip-flops' clock (FRONTEND.md 1.2) | none; a step across an eye edge shows as λ moving by one in loopback mode | loopback checker |
| PLL relock, REFCLK interruption | everything restarts | full start-up sequence; a gap | `LOCK_LOSSES`, `ALERT_N`, GTP PLL lock |

**A one-bit slip, seen by GNSS.** If the sample stream lost or gained one bit, the receiver time would step by
266.67 ps against the samples. Every carrier phase would step by f T:
- **0.4201 cycles (151.2 deg) at L1**;
- 0.3274 at L2, 0.3137 at L5.

It is common to all satellites, so a carrier-phase clock estimator absorbs it as a 266.67 ps clock step. A data
(Costas) loop may also flip a half cycle. **So a slip is a clean, recognisable 266.67 ps step.** The block index says
when and by how much, and the processing must not smooth it (section 5).

### 1.5 The injection fold

**What it is** (FRONTEND.md I7, 1.5): a histogram of each lane's received bits modulo the pattern period.
- **Why it works.** The GNSS noise does not repeat every 1.6 us; the injected transmit waveform, about 20 dB under
  the noise, does.
- **What it yields:**
  - λ (the correlation peak against the pattern);
  - the polarity (its sign);
  - the injection's amplitude (a gain monitor for the front end);
  - the sub-bit position of the transmit transitions against the sampler's aperture: 0.04-0.07 ps in 1 s,
    FRONTEND.md's `injection_tdc.py` (the network as designed; 0.11-0.32 ps with the injection lines as routed, and
    what the fit must do about a leak: the end of this section);
  - the bit balance, for free.
- **The software's fit carries a constant term** (FRONTEND.md 1.5): c x the pulse shape + b. Without b, a sampler
  offset of 0.1 sigma reads as -3.1 ps with today's pattern. b, less the pattern's own DC (c times its mean), is a
  running measure of the offset.

**The RTL** ([`rtl/gnss_fold.v`](../../sim/gnss_timing/rtl/gnss_fold.v)):
- **One row per pattern word** (300 rows), 20 counters of 20 bits a row, in BRAM (6 tiles).
- **Each RX word adds its bits to row (word count mod 300)**, read-modify-write in three pipeline stages. A row is
  revisited only 300 clocks later.
- **20 bits suffice for 1 s:** 625,000 samples a bin.
- **Software reads it with `run` low:** 6,000 reads of one 20-bit bin each, about 1 ms. Then it clears (a sweep)
  and restarts. The duty cycle is 99.9 %.

**Measured:** 617 LUTs, 924 FFs, 6 BRAM tiles, no DSP, timing met inside the lane (2.6). An Icarus test
([`rtl/tb_fold.v`](../../sim/gnss_timing/rtl/tb_fold.v)) checks the accumulation.

**The statistics.**
- **The injected component's size.** At -20 dB (0.1 sigma), the one-bit mean moves by
  sqrt(2/pi) x 0.1 = 0.080 per bin.
- **Per bin:**
  - in 1 s, the noise is 1/sqrt(625,000) = 0.0013, an SNR of 63;
  - in 10 ms, it is 6.3.
- **The lag correlation** sums 6000 bins, for an SNR of about 490 in 10 ms. λ is unambiguous within 10 ms, and at
  lower injection levels too.

**The lag tracker** (the loopback checker's second life, 1.7) runs between fold dumps.
- **What it computes:** the received bits against the reference pattern at λ - 1, λ and λ + 1, as
  sum(agree - disagree) over 10 ms windows.
- **What it gives:** the correlation is 0.08 x 3.75 x 10^7 = 3 x 10^6 against a noise of 6 x 10^3, so a slip shows
  within one window.
- **Patterns that are not white.** Their neighbouring-lag correlations have a known shape, which the software
  compares.

**Long or non-repeating patterns** (allowed: memory note, 2026-11-23). There is no period to fold over, so:
1. **The initial lag** comes from a dual snapshot: the RX words and the TX words of the same lane, captured together
   into BRAM (4,096 words each). Software cross-correlates them over all lags.
2. **Thereafter, a correlator** compares the RX bits with the TX bits at λ - 2 .. λ + 2. The TX words cross into the
   RX clock through a FIFO; the clocks have the same frequency, so the offset is constant.
3. **The TDC** comes from the same correlator, run with finer statistics (FRONTEND.md I7: "correlates them against
   the TX stream at a few lags").

Cost: about 300 LUTs and 2 BRAM tiles a lane in place of the fold.

**What the audit of 2026-12-28 asks of the fold's software** (FRONTEND.md 1.7 has the numbers and their scripts, all
in DroneChirp-ECP5 `docs/audit_2026-12-28/gnss/`; simulated, no board exists):
- **Fit only the pattern's lines outside 1500-1660 MHz.** A transmit leak that comes in through the GNSS antenna and
  the SAWs repeats with the pattern, and a fit over every bin or every line takes it for the injection: 7-15 ps of
  bias here at a leak 10 dB under the noise, moving with the coupling. Without those lines it is 0.5 ps or less,
  and the scatter is smaller as well. The RTL does not change: the fold's 6,000 bins go through one FFT on the
  processor.
- **The estimator is written:** `fold_fit(fold, bits, fs, tau=130e-12, rise=30e-12, notch=(1500e6, 1660e6),
  echo=False, fit_tau=False)` in `fold_fit.py` there, plain numpy, with `fold_mean(ones, total)` for the counters
  and a test of 31 cases. It returns the lag (λ), the sub-bit time, the polarity, the injection's size, the mean
  (the offset) and its own sigma. It uses no DC line, so it needs no constant term.
- **The time constant in the model sets the scale:** 30 % wrong and a change of 2 ps reads 1.6 or 2.8 ps. Learn it
  with `fit_tau=True` over a long fold on the bench and hold it in flight.
- **The precision is that of the copper:** 0.05-0.15 ps in 1 s for the network as designed, 0.11-0.32 ps for the
  lines as routed (lane 1's are 60 and 36 mm).
- **A decision memory in the sampler** would read as 10-46 ps of delay at a hysteresis of 0.02-0.1 sigma and cannot
  be told from delay by the fold alone. The fit's `echo` term is a detector for it (0.29 at 0.05 sigma against
  +-0.01 at none), not a correction.
- **The correlator of "long or non-repeating patterns" above cannot leave the GNSS band out:** a few lags have no
  lines. Its time measurement carries the leak's bias in full. For the sub-bit time use a repeating pattern and
  the fold.

### 1.6 Slip detection, all paths

| Detector | Latency | Sees |
|---|---|---|
| `RXRESETDONE` low, `RXBUFSTATUS` over/underflow | immediate | resets, buffer errors |
| lag tracker | 10 ms | any change of λ |
| fold (1 s) | 1 s | λ, polarity, injection amplitude, TDC jumps |
| PPS-latched word counts: TX count minus RX count at each PPS, both lanes | 1 s | whole-word slips (a change larger than the synchronizers' +-1) |
| GNSS processing | an epoch | a common-mode 266.67 ps step in the clock solution, 0.420 cycles on every L1 phase |

### 1.7 What the loopback checker becomes

- **In loopback mode: unchanged.** `lb_checker.v` searches, locks and counts errors exactly as today, for the eye
  search and the BER check.
- **In GNSS mode: the lag tracker.** The bits no longer equal the pattern (GNSS noise flips 46 % of them), so SEARCH
  can never lock.
  - **Software seeds its read pointer** with λ from the fold, through the ALIGN state's pointer.
  - **The LOCKED state's comparison** becomes three accumulators (lags -1, 0, +1) of agreements minus disagreements,
    per 10 ms window, read at `LB_*` offsets.
  - **It reuses** the reference RAM in the RX clock that every lane already has.

  This is a mode bit (`LB_CTRL[1]`), not a new block. About 150 LUTs a lane.

---

## 2. The DDC

### 2.1 Channels and bandwidths

The lane carries one antenna's L1 group, 1559-1606 MHz (FRONTEND.md I6). Three channels per lane, 2-bit I/Q:

| Channel | Centre | Rate | Pass band | Signals | Main lobe, and why this width |
|---|---|---|---|---|---|
| **L1** | 1575.420 MHz | 6.25 MS/s (D = 600) | +-2.6 MHz | GPS L1 C/A, Galileo E1 B/C, QZSS L1, SBAS, BDS-3 B1C (its BOC(1,1) part) | C/A +-1.023 MHz (95 % of its power within +-2.6, -0.18 dB); E1 BOC(1,1) peaks at +-1.023, nulls at +-2.046 (-0.71 dB at +-2.6; the CBOC's BOC(6,1) share is dropped) |
| **B1I** | 1561.098 MHz | 6.25 MS/s (D = 600) | +-2.6 MHz | BeiDou B1I (BDS-2 and BDS-3) | +-2.046 MHz (-0.41 dB) |
| **G1** | 1602.000 MHz | 12.5 MS/s (D = 300) | +-4.9 MHz | GLONASS L1OF, FDMA k = -7..+6 at 1598.06-1605.375 MHz | each carrier +-0.511 MHz; all 14 inside (-0.28 dB) |

**Why these bandwidths, and not wider.**
- **The carrier phase is what measures the drift.** Its noise depends on C/N0 and the loop bandwidth, not on the
  recorded bandwidth, once the main lobe is in. A 2 MHz C/A recording gives the same carrier phase as a 20 MHz one,
  less the 0.2 dB of lobe it cuts.
- **The code only sets the absolute offset** ("tens of ns is fine"). Wider bands sharpen the code's correlation peak
  and its multipath resistance, but the code's 1-3 ns is already ten times inside that allowance.
- **Option, if the code mattered:** widen L1 to +-4 MHz (9.375 MS/s, K = 20) and get 0.45 dB back for E1. Not
  needed.
- **Against Scheme 4's figures.** Phase_Coherence_Schemes.md asked 5-10 MS/s 8-bit for L1. This is 6.25 MS/s
  2-bit: 2-bit costs 0.5 dB, which buys back a factor of 4 in storage.

**Why GPS L1 C/A alone (2 MHz) is not enough.** The clock's precision goes as 1/sqrt(satellites) against multipath
(section 5).
- **GPS alone:** about 8 satellites above 15 deg.
- **The L1 group:** 25-35 signals (FRONTEND.md 2.1).
- **What it buys:** a factor of about 2, and redundancy against cycle slips and airframe shadowing.

### 2.2 Architecture

The input is one bit, x[n] in {-1, +1}, 20 samples per 187.5 MHz clock (RXDATA[0] first). For channel c with centre
f_c, decimation D = 20 K = 20 R2 F:

```mermaid
flowchart LR
    RX["RX word<br/>20 bits / 5.33 ns"] --> SH["barrel shift 0-19<br/>(lattice phase)"]
    SH --> DL["G1 only:<br/>180-word delay"]
    SH --> S1["stage 1: DA window<br/>40 bits -> 7 ROMs x (I,Q)<br/>adder tree, P(t)"]
    DL --> S1
    S1 --> ROT["rotate by exp(-j w 20t)<br/>32-bit NCO, 1024 x 13-bit<br/>4 DSP48"]
    ROT --> CIC["CIC, order 4<br/>R2 = 15 (L1, B1I) or 5 (G1)"]
    CIC --> FIR["FIR, F = 2 or 3<br/>41 or 47 taps, symmetric<br/>pre-add MAC, 2-4 DSP48"]
    FIR --> CAN["canceller<br/>(optional)"]
    CAN --> RQ["2-bit requantizer<br/>T from sigma"]
    RQ --> PK["packer -> FIFO -> DMA"]
```

**Stage 1: an exact mix and a first decimation, with no multipliers.** For word t, over the 40 samples of words t-1
and t:

    P(t) = sum_{i=0}^{39} x[20(t-1) + i] C_i,     C_i = round(63 w_i exp(-j w_c i)),   w_c = 2 pi f_c / f_s

The window w is a triangle (two 20-sample boxcars convolved: a 2nd-order CIC with R = 20). Then

    Q(t) = P(t) exp(-j w_c 20 (t-1))

is **exactly** x mixed by exp(-j w_c n) and filtered by w, decimated by 20, because the LO phase of every sample is
(word phase) + (bit phase).

**Why it costs no multipliers.** The input is one bit, so sum x_i C_i is a table lookup.
- **The 40 bits split into 7 groups of at most 6.** Each group addresses a 64-entry ROM of signed partial sums, one
  LUT6 per output bit.
- **About 140 LUTs** for I and Q, plus a 7-input adder tree.
- **The LO is a 7-bit sinusoid, sampled exactly.** It is not a square wave, so it has none of the sign LO's
  harmonics. A 1-bit input makes a multi-bit LO cost only ROM width.
- **One complex multiply per word** applies the word phase, from a 32-bit accumulator: f_c is set to 0.044 Hz.

**The rest:**
- a 4th-order CIC at 187.5 MHz (pipelined integrators, combs one stage a clock at the decimated rate);
- a symmetric, linear-phase FIR that compensates the CIC's droop (41 taps for L1 and B1I, 47 for G1). It runs
  time-shared at the output rate on the DSP48's pre-adder: one multiply per pair of taps;
- rounding (add half, then shift) at every requantization, so no DC bias lands at the band centre
  (Phase_Coherence_Schemes.md, "use round-to-nearest in the DDC");
- the requantizer, matching GNSS-SDR's `Two_Bit_Packed_File_Signal_Source`: value 2v + 1 for v = floor(y/T) clipped
  to -2..1, codes 00 = +1, 01 = +3, 10 = -3, 11 = -1. T = 1.0 sigma; the 1-bit input has fixed total power, so sigma
  is set once and logged.

**Why not "XOR and popcount".** A sign LO (x XOR sign(cos), summed over 20 bits) needs no DSP48: about 270 LUTs a
channel, with the LO bits from a phase-indexed ROM.
- **Its loss is small here:** +0.01 to +0.07 dB over the DA window (simulated). The front end's SAWs leave little
  noise where the sign LO's harmonics fold.
- **Its alias rejection is worse.** Its first stage is a 1st-order boxcar: about -37 dB at 187.5 +- 2.6 MHz, against
  -74 dB.
- **Use it** if DSP48s run short (tier c with the tri-band lane).

**The TX-synchronous canceller** (optional, per channel).
- **What it removes.** Anything periodic with the pattern's period (or a divisor of it) is periodic at the output
  after a de-rotation by delta = f_c mod 625 kHz (420 kHz for L1, 473 kHz for B1I, 0 for G1 at 1602.000). That
  covers:
  - the transmitter's own leakage;
  - the injection's in-band residue;
  - **the pod's synchronous spurs** (2.3).
- **How:** an exponential average per lattice phase (10 output samples for L1, 20 for G1), with a time constant of
  0.1-1 s, subtracted before the requantizer.
- **The cost:** one small NCO, two complex multiplies at 6.25-12.5 MS/s on one time-shared DSP48, and a 20-entry
  LUTRAM a channel.
- **What it costs the satellites:** they lose under 10^-4 of their power, the 625 kHz comb's teeth (+-10 Hz) out of
  2-5 MHz.
- **The template is a diagnostic in itself:** the leakage's amplitude and phase on each comb line.
- **It helps only the pod's own samplers. It does nothing for the ZED-F9Ps,** which share the antennas and cannot
  cancel (FRONTEND.md 3.3).

### 2.3 Aliases and spurs

**Aliasing inside the DDC.** Stage 1 decimates by 20, so content near f_c +- k x 187.5 MHz folds onto the channel.
The sinc² window rejects it:

| Channel | Alias sources (k = 1, 2) | Rejection there (+-pass band) | What is there |
|---|---|---|---|
| L1 | 1387.9, 1762.9; 1200.4, 1950.4 MHz | -74.5; -86.2 dB | nothing after the SAWs (45-55 dB down) |
| B1I | 1373.6, 1748.6; 1186.1, 1936.1 MHz | -74.5; -86.2 dB | the same |
| G1 | 1414.5, 1789.5; 1227.0, 1977.0 MHz | -63.7; -75.3 dB | the same; GPS L2 (1227.6) only in a tri-band lane, and at -75 dB |

The CIC adds -49 dB (L1, B1I) or -65 dB (G1) at its own alias points (`onebit_ddc.py` prints all of these). With the
analog fold of 3.75 GS/s (FRONTEND.md 2.6), aliasing adds nothing measurable to the noise.

**The one-bit limiter's own products.**
- **Pure noise in gives pure noise out.** The limiter adds no lines: its third-order products spread over about
  three bandwidths (FRONTEND.md 2.5; figure 1). The in-band part of them is the 0.6 dB loss.
- **Lines need lines.** A strong CW or a periodic leak in the input makes intermodulation lines (figure 3).

**Spurs synchronous with the sample clock**, which the canceller removes for the pod's samplers:

| Source | Period in samples | In which channel |
|---|---|---|
| the flight's 125 MHz reference's harmonics, 1500 and 1625 MHz (FRONTEND.md 2.6; the LBE-1421 at 125 MHz from 2026-12-01) | 30 (divides 6000) | outside L1 and outside the SAWs' pass band |
| the PLL's 62.5 MHz PFD (125 MHz reference), 1562.5 MHz | 60 (divides 6000) | **1562.5 MHz in B1I (at +1.402 MHz)**; 1625 MHz outside |
| a lab 10 MHz reference's harmonics, 1560-1600 MHz | 375 (divides 6000) | **1560 MHz in B1I (at -1.098 MHz)**; 1600 MHz in G1 (-2.0 MHz); 1570 and 1580 just outside L1 |
| the 10 MHz plan's 5 MHz PFD, 1575.000 MHz | 750 (divides 6000) | **L1 at -420 kHz** |
| the fabric's 187.5 MHz (`TXUSRCLK`, `RXUSRCLK`) | 20 | harmonics at 1500, 1687.5: outside |
| REFCLK / P2C_CLK 117.1875 MHz | 32 (not a divisor of 6000: period 12000) | 1523, 1641: outside |

**Asynchronous spurs, which nothing cancels** (they come from the Brain-1's processor clocks, not the pod's):
- the DDR3 clock, 533.33 MHz x 3 = **1600.0 MHz, inside G1**;
- the 50 MHz PS crystal x 32 = **1600 MHz**;
- 1066.7 MHz x 2 folds to 1616.7 MHz, outside.

Look for them in the first terminated-input capture (section 8). If they show, they are a reason to keep the front
end's input far from the Brain-1 (FRONTEND.md 2.7's frames).

### 2.4 The model and what it shows

[`sim/gnss_timing/onebit_ddc.py`](../../sim/gnss_timing/onebit_ddc.py) is the bit-exact integer model: widths,
rounding and decimation phases as in the RTL. [`sim_onebit_gnss.py`](../../sim/gnss_timing/sim_onebit_gnss.py) runs it:
- band-limited Gaussian noise shaped by a front-end model, at 3.75 GS/s;
- optionally interference or GPS C/A signals;
- the sign taken as the sampler does;
- the integer DDC on the one-bit stream, and a float twin (the same filters, unquantized input) as the reference;
- 12-16 blocks of 1.4 ms, 63-84 million samples per case.

**The method is Bussgang's.** For a signal far under the noise, the comparator's gain is
g = E[2 p(-i)] = sqrt(2/pi)/sigma (with interference i, its mean over the samples). So

    loss = S_y(f) / (g² S_n(f)),

averaged over the signals' main lobe. S_y is the one-bit output's spectrum through the integer DDC; S_n is the
unquantized noise's through the same filters. It is exact to first order in the signal and needs no test tones.

**Results, the L1-group lane** (FRONTEND.md's four-SAW 1559-1606 MHz pass band, modelled with steep 12th-order edges;
dB):

| Broadband floor under the in-band density | L1 | B1I | G1 |
|---|---|---|---|
| none (-80 dB) | **0.63** | **0.57** | **0.57** |
| -40 dB | 0.64 | 0.58 | 0.57 |
| -30 dB | 0.57 | 0.52 | 0.51 |
| -20 dB (40 % of the in-band power spread over 0-1.9 GHz) | 0.31 | 0.29 | 0.28 |
| *single-tone cross-check, -40 dB floor (tone at -12 dB of the noise)* | *0.53* | *0.48* | *0.45* |
| fixed-point DDC (integer against float twin, same one-bit input) | 0.01 | -0.01 | 0.01 |
| sign LO ("XOR + popcount") instead of the DA window, extra | 0.03 | 0.07 | 0.01 |
| requantizer: 2 / 3 / 4 / 8 bits | 0.50 / 0.15 / 0.04 / 0.00 | 0.49 / 0.15 / 0.04 / 0.00 | 0.44 / 0.13 / 0.04 / 0.00 |

**Which one-bit loss applies.**
- **0.57-0.64 dB, as FRONTEND.md's 0.56-0.65.** The pod's chain has no deliberate floor: four SAWs, 45-55 dB of
  rejection.
- **The floor would help.** A floor only 30-40 dB down barely changes the loss. One 20 dB down (a dither) halves it,
  at the price of 40 % more power at the sampler.
- **The earlier 0.31 dB here is withdrawn.** It came from measuring with three 65 dB-Hz test tones in one record
  (one per channel). For each channel, the other two acted as out-of-band dither, so the loss looked smaller.
- **The tone method still reads 0.05-0.1 dB under Bussgang** with a single tone, because a tone 12 dB under the noise
  is not quite "weak". GNSS signals are 30-40 dB under it, so the Bussgang figure is the one to use.

**For comparison, the tri-band lane** (rev B, Appendix A):
- 0.37 (L1), 0.34 (L2C), 0.32 dB (L5): summing bands spreads the intermodulation;
- **0.73-0.87 dB** for one wide 1160-1615 MHz filter, which lets the gap between the bands carry intermodulation.

**GPS C/A acquisition** on the L1 channel's output (L1-group lane, PRN 3-30 at 38-48 dB-Hz, 1 ms coherent x 11
non-coherent; single trials, about +-0.3 dB each):
- one bit costs 0.35-0.8 dB of estimated C/N0 against the unquantized input;
- the 2-bit output another 0.15-0.6;
- every satellite down to 38 dB-Hz is found (figure 4 shows PRN 7);
- the absent PRN 5 peaks at 5 dB, the search's own largest noise peak.

(The G1 channel was simulated at 1601.72 MHz before it moved to 1602.000; that changes none of these numbers.)

![acquisition](../images/gnss_timing/acquisition_prn7.png)

*Figure 4. PRN 7 at 45 dB-Hz: the correlation against code phase, for the unquantized input, one bit, and one bit
with the 2-bit output.*

![raw one-bit spectrum](../images/gnss_timing/raw_onebit_spectrum.png)

*Figure 1. The analog input (blue) and the one-bit output (orange), both at 0 dB in the L1 band.*
- *(a) The L1-group lane. The limiter's products fill the spectrum about 24 dB down. Its odd harmonics fold to about
  1000 MHz (the third, -12 dB), 410 MHz (the fifth) and 170 MHz (the seventh).*
- *(b) A tri-band lane: the floor is about 16 dB down.*

*The markers are the L1 channel's stage-1 alias points.*

![DDC output spectra](../images/gnss_timing/ddc_output_spectra.png)

*Figure 2. The decimated spectra of the three channels: unquantized input, one-bit, and one-bit with the 2-bit
output, each with a 65 dB-Hz test tone, normalized to the pass band.*

### 2.5 Interference, and the canceller

![interference](../images/gnss_timing/interference_loss.png)

*Figure 3. C/N0 loss, the one-bit loss included, against the interference power at the sampler relative to the noise
power (L1-group lane). Blue: a CW at 1590 MHz, inside the L1 group but outside the channels. Orange: the transmitter's
leakage with today's designed pattern A, filtered by the front end. Aqua: an un-notched pattern. Yellow: the
un-notched pattern with the TX-synchronous canceller.*

What figure 3 says (the bare one-bit loss is the 0.57-0.64 dB at the left):
- **A CW 10 dB under the noise adds 0.1 dB.**
- **A leak of the transmitter's own pattern costs much more, unless cancelled.** At -10 dB it costs B1I 0.7 dB more,
  because pattern A's L1 notch (1563-1587 MHz) misses B1I (1561.1 MHz) and the upper G1 carriers.
- **With the canceller, everything stays within 0.2 dB of the bare loss up to -5 dB.** So FRONTEND.md 3.3's on-pod
  target, I/N = -10 dB, is the right one, with margin.
- **At 0 dB the limiter is shared.**
  - a CW costs 0.3-0.7 dB more;
  - a cancelled leak costs 0.1-0.4 dB more.
- **At +10 dB:**
  - a CW costs L1 and G1 1.8-2.5 dB more;
  - a cancelled leak costs 0.4-1.1 dB more.

  That residue is the limiter's capture, which no subtraction undoes. (B1I, far from the 1590 MHz CW, loses less:
  the CW's own products move intermodulation out of it.)
- **What the canceller removes**, in the channels' worst cases at +10 dB:
  - pattern A's leak in B1I, from 14.1 dB to 1.0 dB;
  - pattern A's leak in G1, from 8.5 dB to 1.1 dB;
  - an un-notched pattern's, from 8.9-11.9 dB to 1.6-1.7 dB.
- **So the pod still needs its isolation.** The canceller turns "in-channel leakage" into "total leakage power"; it
  does not remove the need for FRONTEND.md's 43-59 dB.
- **And it never helps the F9Ps.** They cannot cancel, so the band plan's notches (FRONTEND.md 3.5) stay necessary
  for them. Widening the patterns' L1 notch to cover 1559-1606 MHz would help both (section 10).

### 2.6 Resources, timing, and the bit-exact check

**RTL.** [`rtl/gnss_ddc_ch.v`](../../sim/gnss_timing/rtl/gnss_ddc_ch.v) (one channel) and
[`rtl/gnss_fold.v`](../../sim/gnss_timing/rtl/gnss_fold.v).
- [`rtl/gen_rtl_vectors.py`](../../sim/gnss_timing/rtl/gen_rtl_vectors.py) writes the ROM files from the model, runs
  60,000 RX words of simulated GNSS through all three channels in Icarus Verilog 14, and compares.
- **The result:** every output sample and every 2-bit code is **bit-exact** for L1, B1I and G1, and for L2C and L5 in
  the tri-band configuration.

**Implementation.** [`rtl/synth_ooc.tcl`](../../sim/gnss_timing/rtl/synth_ooc.tcl): out of context, xc7z012sclg485-1,
`RXUSRCLK` = 187.5 MHz, Vivado 2024.1, through place and route. One lane:

| Block | LUT | FF | BRAM tiles | DSP48E1 |
|---|---|---|---|---|
| L1 channel | 1,028 | 1,320 | 1 | 7 |
| B1I channel | 908 | 1,296 | 0 (its NCO ROM in LUTs) | 7 |
| G1 channel | 964 | 1,234 | 1 | 9 |
| injection fold | 617 | 924 | 6 | 0 |
| **one lane, total** | **3,515** | **4,949** | **8** | **23** |
| timing | WNS **+0.186 ns**, WHS **+0.070 ns**, 0 failing endpoints | | | |

**Where the DSP48s go** in each channel:
- the rotation takes 4-5: four 15 x 13 multiplies and the adds;
- the FIR takes 2-4: one pre-add multiply-accumulate per component, two lanes for G1.

**What it took to close timing.** A first build summed the FIR's lanes and requantized in the clock that read the
accumulators (WNS -5.0 ns), and used two DSP48s per multiply-accumulate. A registered sum tree, the `(first ? 0 : P)
+ M` form, and the symmetric pre-add fixed both.

**The whole design** ([`budget_gnss_timing.py`](../../sim/gnss_timing/budget_gnss_timing.py); the lane is measured,
the rest estimated):

| Tier | adds LUT | FF | BRAM36 | DSP48 | today's gateware (3,953 LUT, 7,444 FF, 5 BRAM) + this |
|---|---|---|---|---|---|
| (a) snapshots + fold | 4,334 | 6,148 | 17 | 0 | LUT 24 %, FF 20 %, BRAM 31 %, DSP 0 % |
| **(b) recording, 2 lanes x 3 channels, canceller** | **12,034** | **16,898** | **23** | **52** | **LUT 46 %, FF 35 %, BRAM 39 %, DSP 43 %** |
| (c) = (b) + 6 correlator engines (about 120 channels) | 24,034 | 31,898 | 35 | 58 | LUT 81 %, FF 57 %, BRAM 56 %, DSP 48 % |

**The clocking.**
- **No new MMCM is needed** (all three are used, gateware/README.md section 9 item 5). The DDC and the fold run on
  each lane's `RXUSRCLK`, the DMA on FCLK0 (125 MHz) or FCLK3 (200 MHz), and the second PPS tagger on the existing
  P2C_CLK MMCM's BUFIO/BUFR.
- **BUFGs:** 8 of 32 are used today; this adds at most one, for FCLK3.

---

## 3. The three tiers

### 3.1 (a) Snapshots to DDR

| | |
|---|---|
| What | raw RX words of one or both lanes, 3.75 Gb/s each, written straight to DDR3 for 1 ms to 0.5 s; triggered by software or at a PPS |
| Path | each lane's words cross through an async FIFO into an AXI DMA writer (S2MM) on HP0. 469 MB/s a lane, 938 MB/s both, against HP0's 1.2 GB/s (64 bits at 150 MHz) and the DDR3's 4.26 GB/s peak (32 bits at 1066 MT/s; ps7_brain1.tcl: MT41K256M16, 1 GB) |
| Memory | the stock image gives all 1 GB to Linux (`/proc/cmdline`: no `mem=`) and has no CMA. Reserve the top 256 MB with `mem=768M` in the boot arguments on the SD card: **0.27 s of both lanes raw, 0.55 s of one** |
| Read-out | `/dev/mem` (`STRICT_DEVMEM` is off on the stock kernel). Mapped memory outside the kernel's RAM is uncached on ARM; a 10-50 MB snapshot reads in about a second at the 10-50 MB/s to expect (measure) |
| Also captured | the TX words of the same lane for long-pattern alignment (1.5); the fold; the PPS records with the snapshot's first word count, so a snapshot is placed in GPS time to a word (5.3 ns) |
| Offline | `onebit_ddc.py` turns raw bits into any channel at any rate; acquisition as in `sim_onebit_gnss.py`, or GNSS-SDR on the converted output |
| What it answers | does the sampler work (spectrum 0-1875 MHz, bit balance, spurs); C/N0 against the F9P on the same antenna; the injection and λ; the alias and spur survey; aided acquisition in software for live health (3.3) |
| Effort | 2-4 weeks: the DMA writer and FIFO, the fold, the reserved memory, a capture tool, the offline scripts |

### 3.2 (b) Continuous baseband to storage

**Rates** (2-bit I/Q is 4 bits per complex sample):

| Plan, per lane | MS/s per lane | 2 lanes, 2-bit | 2 lanes, 4-bit | 30 min, 2 lanes, 2-bit |
|---|---|---|---|---|
| L1 only (GPS, Galileo, QZSS) | 6.25 | 6.25 MB/s | 12.5 MB/s | 11 GB |
| L1 + B1I | 12.5 | 12.5 MB/s | 25 MB/s | 22 GB |
| **L1 group: L1 + B1I + G1 (recommended)** | 25 | **25 MB/s** | 50 MB/s | 45 GB |
| tri-band, rev B (Appendix A) | 43.75 | 43.8 MB/s | 87.5 MB/s | 79 GB |
| raw one-bit (for comparison) | 3,750 | 938 MB/s | | 1.7 TB |

**The Brain-1's storage paths** (sustained write; estimates to measure in phase 1):

| Path | Bus | Expect | L1 only, 2 lanes | L1 + B1I, 2 lanes | L1 group, 2 lanes |
|---|---|---|---|---|---|
| microSD | SD 2.0 high speed (the stock kernel: "new high speed SDHC card"), 25 MB/s bus; no UHS on the Zynq-7000 | 10-18 MB/s | yes | marginal | no |
| USB 2.0 host (Type-C, ULPI; `USB_STORAGE` yes, `USB_UAS` no) | 480 Mb/s | 20-30 MB/s | yes | marginal | no |
| **Gigabit Ethernet to a companion computer** (Zynq GEM, RGMII) | 1 Gb/s | 35-60 MB/s (one A9, TCP) | yes | yes | **yes, with margin to measure** |

**The recommendation:** stream over GbE to a small companion computer with an NVMe drive.
- **The companion** is a Raspberry Pi 5 class, about 50-80 g and 5-8 W.
- **The ZED-F9Ps do not go through it:** each is read over its own Qwiic I2C port by the pod's gateware (section 6),
  never over USB. (There is no companion on the drone: the Summary, risk 3.)
- **The fallback** is L1 + B1I (12.5 MB/s) on a USB SSD on the Brain-1 itself.
- **A DDR ring** of 256 MB in the reserved region covers 10 s of stalls at 25 MB/s.
- **The one-core budget.** Moving 25 MB/s from uncached memory to a TCP socket is the CPU's main load. The phase-1
  test is whether `/dev/mem` reads keep up. If not, build `u-dma-buf` (cached buffers with explicit invalidation)
  against the image's kernel: `CONFIG_MODULES` is on, and `/proc/config.gz` gives the configuration of
  linux-xlnx's `xilinx-v2016.3` tag.

**The file format: GNSS-SDR's own, and an index beside it.**
- **One file per lane and channel:** `lane0_L1.2bit` and so on.
  - Exactly GNSS-SDR's `Two_Bit_Packed_File_Signal_Source`: `item_type=byte`, `sample_type=iq`,
    `big_endian_bytes=false`; four 2-bit items a byte, I0 Q0 I1 Q1, the first item in bits 1:0.
  - Packing: `onebit_ddc.pack_two_bit_iq`; the round trip is tested by `baseband_convert.py --selftest`.
  - The file is the sample stream and nothing else. A gap, a reset or a slip is written as the exact number of
    filler samples, alternating +1 and -1, so the file's sample count stays equal to elapsed lattice samples.
- **The block index**, one record per 0.8 ms block:
  - Why 0.8 ms: it is 3,000,000 TX bits, 500 chirps, and a whole number of samples in every channel (5,000 for L1
    and B1I, 10,000 for G1).
  - **The record (64 bytes):**
    - block number;
    - the TX bit index of the block's first lattice sample (64-bit), and the chirp index;
    - **Δ and λ, the TDC's latest value, and the fold window that produced them**;
    - the polarity;
    - flags: mode, `S_GNSS_EN`, filler present, slip, overflow, canceller on, pattern and bank;
    - the FIFO's peak fill;
    - the PPS tag and GPS second if a PPS fell inside the block.
  - **This is FRONTEND.md I5's "reported with every data block."**
- **A session file (JSON):**
  - each channel's exact f_c, its rate, D and G;
  - the 2-bit threshold and sigma;
  - L and m_0;
  - the per-board constants (I11);
  - the start in GPS time, from the PPS and TIM-TP: the GPS second of a PPS, plus the TX bit of that PPS's tag.
- **Event and telemetry logs** (section 4.2).

**GNSS-SDR.** GNSS-SDR processes all of a receiver's channels at one rate (`GNSS-SDR.internal_fs_sps`). So
[`baseband_convert.py`](../../sim/gnss_timing/baseband_convert.py), on the ground:
- interpolates L1 and B1I x2 to G1's 12.5 MS/s, with a linear-phase FIR whose delay is removed exactly (self-test:
  the phase error at common instants is under 10^-3 rad);
- writes 8-bit `ibyte` files;
- writes a multi-source configuration (`GNSS-SDR.num_sources=3`, `SignalSourceN` as `File_Signal_Source`,
  `Ibyte_To_Complex`, `ChannelN.RF_channel_ID`, `PVT.enable_rx_clock_correction=false`).

Because the gateware equalized the group delays (1.4), the three bands share one sample lattice, and so one receiver
clock. GNSS-SDR's `Two_Bit_Packed` source with its `Direct_Resampler` would also read the files directly, but with an
unknown half-sample offset per band: acceptable for drift, not for comparing codes across bands.

### 3.3 (c) Real time: correlators in the PL, loops on the processor

**The processor is one Cortex-A9.** The XC7Z012S is the single-core "S" part (`nproc` = 1 on board A), at
667 MHz, running a `PREEMPT` (not RT) 4.6 kernel at HZ = 100.

| | |
|---|---|
| Engine | time-multiplexed: at 187.5 MHz and 6.25 MS/s, one engine serves 30 channels (15 at G1's 12.5 MS/s). Per slot: carrier NCO, code NCO and generator (GPS C/A and B1I by LFSR state; Galileo E1 B/C memory codes for the visible satellites, loaded by software: about 82 kbit a lane; GLONASS one 511-chip code), 2-bit x 3-bit mix, E/P/L accumulation; state in BRAM |
| Channels | 3 engines a lane (L1 30 slots, B1I 30, G1 15), 6 in all: about 120 slots for about 60 signals in view on two lanes |
| Resources | about 2,000 LUTs, 2,500 FFs, 2 BRAM36 each (estimate): (c) = 81 % of LUTs with (b) |
| Acquisition | not in the PL. **Aided by the F9P**: its NAV-SAT and RXM-RAWX give each satellite's PRN, Doppler (to Hz) and pseudorange. The pod clock is placed against GPS time by the GPSDO's PPS to about 20 ns, so each code phase is known to about a chip. A channel is parked there and searches +-2 chips x +-200 Hz itself |
| Loops | in software, from dumps the PL queues with sample-count time stamps; NCO updates applied at a stated future epoch, so Linux's millisecond jitter costs nothing. At 200 Hz updates (5 ms coherent; a 10-15 Hz PLL keeps B_L T under 0.08), 60 channels x 5 us is **6 % of the core** |
| Navigation solution | none on the drone: the F9Ps do position. The product is computed on the ground (section 5). On board: raw observables (RINEX-like) at 10 Hz, about 10 KB/s, and a coarse clock monitor |
| Effort | 4-6 months: engines, code memories, loops, observables with exact time tags, and verification against tier (b)'s GNSS-SDR output |

**Live health without tier (c).** Every 10 s:
- take a 20 ms snapshot of each channel's output from the DDR ring;
- run an F9P-aided FFT acquisition of a few satellites on the A9: about 50 ms of CPU;
- report their C/N0.

That gives the operator a live "the GNSS lanes work" for a few days of software, not months.

### 3.4 Which tier first

1. **(a) first.** It is needed by everything else: the DMA path, the reserved memory, the fold and the alignment.
   It answers the decisive bench questions (section 8, phases 0-1) with offline Python.
2. **(b) next. It is the product:**
   - it reuses Jason's GNSS-SDR and RTKLIB pipeline (gnss-sdr-analysis.py) almost unchanged;
   - its raw material can be reprocessed when the processing improves, as the RFSoC recordings can;
   - the RTL is written and checked (2.6).
3. **(c) only if** on-board observables become necessary, for example if storage weight or flight time ruled out the
   companion computer. Its precision is no better than (b)'s, and it is the largest effort here.

---

## 4. Data products

### 4.1 The primary product: the chirp start against GNSS time, and against the ground

**Definitions.** Per lane, GNSS-SDR's receiver time counts output samples. Sample j of the L1 channel is centred on
TX bit B + 600 j (1.4), so receiver time is the chirp clock:

    t_rx(j) = t_rx0 + (B + 600 j) T,          T = 1/3.75 GHz (nominal)

The carrier-phase processing (section 5) estimates the receiver clock bias b(t) = t_rx - t_GPS: the receiver's time
tag minus GPS time, at the antenna's phase centre. Then the GPS time at which chirp k leaves the transmit jack is

    t_GPS(chirp k) = t_rx0 + (m_0 + L k + G) T - b(t_k) + tau_RX - tau_TX0 + C_board

where:
- (m_0 + L k + G) T is chirp k's TX bit, plus the DDC's group delay;
- tau_RX is the GNSS antenna's phase centre to the sampler's decision: the antenna, cable, splitter and front end
  (FRONTEND.md I11);
- tau_TX0 is the transmit flip-flop to the transmit jack, per band (I11);
- C_board = d T plus the sampler-against-flip-flop term the TDC measures (FRONTEND.md 1.2, 1.4).

All but b(t) are constants, so **the drift of the chirp start against GPS time is -b(t)**.

**Against GPS time alone,** b(t) is good to:
- 1-3 ns absolute (the code);
- 0.3-3 ns an hour of drift, from the broadcast satellite clocks and the ionosphere (FRONTEND.md 1.6). IGS final
  clocks bring the satellite part to about 20-30 ps.

**Against the ground,** the precise product is the difference: drone chirp clock minus the ground RFSoC's ADC clock.

    Δt(t) = b_drone(t) - b_ground(t)

This is Scheme 4's delta_t: positive means the drone runs ahead. It comes from single differences in common view,
in which the satellites' clocks and orbits and the ionosphere cancel at 300 m (section 5).

**The file** (`chirp_time.txt`, Scheme 4's Step 3 format extended; and the same columns in HDF5):

```
# DroneChirp GNSS timing, v1 (docs/gnss_timing/GATEWARE.md 4.1)
# session 2027-03-14T15:02:11Z  drone: pod 2539001XXX lanes 0,1   ground: RFSoC4x2 ADC2
# chirp: L = 6000 bits, T = 1/3.75 GHz nominal, m_0 = 0, chirp 0 at TX bit 0 = GPST 2412 302400.000000000 (nominal)
# constants (ns): tau_RX lane0 = 31.42, lane1 = 31.87; tau_TX0 band B = 6.218; C_board = 0.533; G(L1) = 1610.400
# epoch: GPST of the chirp start nearest each 0.1 s epoch
# gps_week gps_tow_s       chirp_idx    dt_ground_ns  sig_ns  sig_rtk_ns  chirp_off_gpst_ns  sig_abs_ns  n_sat n_sig lanes Q flags
  2412     302400.1000000  62500        +0.03121      0.0052  0.0170      +12.871            1.9         24    27    3     1 0x0000
```

| Column | Meaning |
|---|---|
| `chirp_idx` | k, counted from the session's chirp 0. Its start is the epoch to the ns: whole chirps are 1.6 us, so 62,500 per 0.1 s |
| `dt_ground_ns` | Δt at that chirp: drone chirp clock minus ground ADC clock. Relative: a constant is chosen at the session's start (the code-based offset, to about 1 ns) |
| `sig_ns` | 1 sigma of Δt's drift: the carrier noise and multipath. It is the formal error scaled by the residuals' chi² |
| `sig_rtk_ns` | the RTK position's share, projected, sqrt(e_bar' Sigma_r e_bar)/c from the F9P's or RTKLIB's covariance. Kept apart, because it largely cancels in the NF2FF (5.3) |
| `chirp_off_gpst_ns`, `sig_abs_ns` | the chirp start against GPS time, minus its nominal: absolute, ns |
| `n_sat`, `n_sig`, `lanes` | satellites and signals used; the lanes used (bit 0 lane 0, bit 1 lane 1, 3 both) |
| `Q` | 1 phase-connected, 2 bridged across a gap by the GPSDO model, 3 reconnected after a gap with a step estimated, 5 code only |
| `flags` | slip corrected, gap, canceller active, front end out of its band (temperatures), troposphere modelled without humidity, single lane |

The NF2FF applies exp(+j 2 pi f Δt), interpolated to its 100 Hz samples (Scheme 4 Steps 4-5). **Use a smoother,
not an interpolator.** The GPSDO pair is better than GNSS below 1-3 s (Phase_Coherence_Schemes.md, "the handover").

### 4.2 The diagnostics, and what each says about the measurement's quality

| Diagnostic | Source, rate | What it measures | How it estimates the quality of Δt |
|---|---|---|---|
| **λ, polarity, injection amplitude, TDC** | fold, 1 Hz; lag tracker, 100 Hz | the receive-to-transmit mapping | a change of λ is a 266.67 ps step (flag, correct); TDC drift is the sampler-against-flip-flop term (FRONTEND.md: 0.04-0.07 ps in 1 s); an amplitude change means a front-end gain change |
| **Bit balance** (each lane's fraction of ones) | fold, 1 Hz | the sampler's threshold offset, theta = sigma sqrt(2) erfinv(2p - 1) | over 0.3 sigma, the one-bit loss and the even-order products change; at 0 % or 100 %, a dead front end |
| **Channel powers** (sigma at each DDC output; the same with `S_GNSS_EN` off for 10 ms at start-up) | DDC, 1 Hz | the band's share of the limiter | a rise is in-band interference; a fall is interference elsewhere capturing the limiter (figure 3); on/off ratio = "front end alive" |
| **Canceller templates** | 1 Hz | the leakage on each 625 kHz line in each channel | its size against the noise predicts the loss (figure 3); a change with `BAND` or attenuation identifies the transmitter as the source |
| **Spectrum snapshots** | tier (a), every 10 min and at start: 20 ms raw from each lane | 0-1875 MHz: the bands, the limiter's floor, spurs, aliases | new lines; a raised floor; the asynchronous 1600 MHz spurs (2.3) |
| **Correlation peaks** | the live-health acquisition (3.3), every 10 s | C/N0 of 3-6 satellites a lane | a drop for every satellite at once is the front end or jamming; for one satellite, shadowing |
| **C/N0 per satellite, lock flags, cycle slips** | GNSS-SDR tracking dumps (`tracking_ch_N.mat`), RINEX S1C; the processing | the observables' health | the weights in the clock solution; satellites under 30 dB-Hz are excluded |
| **Pseudorange, carrier and Doppler residuals** | the processing (5) | per satellite and epoch, after the clock and geometry | chi² sets `sig_ns`; one satellite's jump is a slip, all satellites' a clock step; the code-minus-carrier divergence is the code multipath and the ionosphere |
| **RINEX obs** | GNSS-SDR, 10 Hz | the observables for RTKLIB | the standard check (`rnx2rtkp`), and the cross-check with the F9P |
| **Lane 0 minus lane 1** | the processing | the two antennas' and front ends' delay difference, plus the two positions' error | flat to about 2 x 5 ps is healthy (FRONTEND.md 4.2); a temperature-correlated drift is the off-pod delay drift, the one term nothing else sees |
| **The F9P against the pod, zero baseline** (same antenna, through the splitter) | F9P RXM-RAWX against the pod's RINEX, per satellite | single differences on one antenna: no geometry, no multipath difference | the residual scatter is the two receivers' combined carrier noise; a jump on one satellite is a slip in one of them (Phase_Coherence_Schemes.md, "cross-validation") |
| **F9P TIM-TP and its PPS on S11; the GPSDO's PPS on `S_PPS` (S6; RC2.1 S13)** | the two taggers, 1 Hz | the GPS second on the TX bit count, three ways: the GPSDO's PPS; the F9P's (30 ns rms, corrected by qErr); the GNSS solution | they agree to tens of ns; a disagreement is a bookkeeping error (a wrong second or word), not noise |
| **The pod's telemetry** (FRONTEND.md I10) | I2C, 4 Hz: `TEMP[0..3]`, `TEMP_X[0..3]`, `RAIL` (+2V5_CML), `BAND`, `ATTEN_A/B`, `SYSREF_DELAY`, `LOCK_LOSSES`, `STATUS`, `ALERT_LATCH` | the zone's temperature, the CML supply, the transmit settings | regress the TDC, lane 0 minus lane 1, and Δt's residual against them: what correlates is a delay coefficient |
| **The Zynq's die temperature** | XADC (`CONFIG_XILINX_XADC` is on), 1 Hz | the FPGA's temperature | it should correlate with nothing; with sampler B it would |
| **GTP status** | `RXRESETDONE`, `RXBUFSTATUS`, PLL lock, `FREQ_RX*`, 1 Hz and on change | the receive path | every event is in the index and the product's flags |
| **Antenna temperature and humidity** (a sensor at each GNSS antenna and on the drone; FRONTEND.md 4.2) | the companion, 1 Hz | the antenna and cable delay drift; the wet troposphere | the antenna term (assumed 5 ps) and the troposphere's wet part (5-15 ps) are modelled from these |

**The quality flags** in 4.1 follow from these: Q = 1 needs λ constant over the interval, at least 8 satellites
phase-connected, chi² under 2, the bit balance within 0.5 +- 0.05, and no gap.

---

## 5. The processing chain on the ground

Scheme 4's pipeline (Phase_Coherence_Schemes.md, Steps 1-6) with what the one-bit drone receiver adds.

```mermaid
flowchart TD
    D["drone: lane files, block index,<br/>session, F9P UBX, telemetry"] --> C["0. convert: 2-bit -> 12.5 MS/s ibyte,<br/>gaps as exact filler (baseband_convert.py)"]
    C --> G1["1. GNSS-SDR per lane<br/>(L1 + E1, B1I, G1; 10 Hz)"]
    GR["ground RFSoC: L1-group baseband<br/>on its ADC clock"] --> G2["1. GNSS-SDR, ground"]
    F["F9P RAWX: drone rover, ground base"] --> R["2. RTKLIB kinematic:<br/>the drone's antenna positions"]
    G1 --> SD["3. single differences per satellite<br/>drone - ground, with geometry,<br/>troposphere by altitude"]
    G2 --> SD
    R --> SD
    SD --> E["4. clock estimator: float ambiguities,<br/>slips, gaps, smoother with the GPSDO model"]
    E --> P["5. chirp_time.txt + diagnostics (HDF5)"]
    P --> N["6. NF2FF: exp(+j 2 pi f Δt),<br/>with the same positions"]
```

0. **Convert** (`baseband_convert.py`):
   - each lane's three files become one 12.5 MS/s `ibyte` set with one sample lattice;
   - the block index's gaps become filler, so sample counts stay equal to the chirp clock;
   - the GNSS-SDR configuration is written.
1. **GNSS-SDR, drone and ground**, as in gnss-sdr-analysis.py:
   - signals `1C`, `1B`, `B1`, `1G`, with `PVT.enable_rx_clock_correction=false`: the receiver time stays the sample
     count, which is the chirp clock;
   - 10 Hz observables (`output_rate_ms=100`): 10 Hz removes the interpolation term (FRONTEND.md 4.2);
   - loops: drone `pll_bw_hz` 15, ground 5-10 (Phase_Coherence_Schemes.md, "Closing the gap");
   - tracking dumps on: `PRN_start_sample_count` ties each epoch to a sample, so a check that receiver time equals
     sample count is possible.

   The ground's recording is the RFSoC's own (Scheme 4), so that b_ground is its ADC clock. The ground F9P's RAWX is
   **not** a timing reference: it measures the F9P's TCXO (Phase_Coherence_Schemes.md, "Which clock does each
   calibrate").
2. **The drone's positions:** RTKLIB kinematic (`rnx2rtkp`) from the drone F9P's RAWX against the ground F9P base,
   plus SFRBX for the ephemeris.
   - **The same antenna** feeds the F9P and the pod's lane, through the splitter, so the position is the lane's
     phase centre: no lever arm between the two.
   - **The other antenna** has its own F9P, or its moving-base offset (NAV-RELPOSNED).
3. **Single differences** per satellite and signal, drone minus ground, at common GPS epochs:
   - each receiver's phase is first moved to the common instant with its own Doppler (the clocks differ by up to
     microseconds);
   - the geometric range comes from the broadcast ephemeris, the RTK position and the ground's surveyed position;
   - **the troposphere is modelled with altitude.** Between the ground and 120 m it is 130-170 ps at zenith
     (FRONTEND.md 4.2). Use Saastamoinen with both barometers and the drone's humidity;
   - the drone antenna's phase-centre offset is applied with its attitude (FRONTEND.md 4.2: 3 ps).

   This extends `estimate_clock_diff()`, which assumes co-located antennas.
4. **The clock estimator:**
   - one Δt per epoch, one float ambiguity per satellite-signal arc;
   - robust weights from C/N0 and elevation;
   - **slips:** a jump on one satellite against the others (95 or 190 mm against 10 mm of scatter: FRONTEND.md 4.1)
     is repaired by rounding; a jump on every satellite at once, of 266.67 ps x n, is checked against the block
     index's λ and must agree with it;
   - **gaps** (mode switches, resets) are bridged with the GPSDO's model (Phase_Coherence_Schemes.md: 8.3 ps at 1 s,
     a 30 s correlation, Gaussian increments). Over a 2 s gap the clock is predicted to about 15 ps, 0.025 cycles at
     L1, so the new arcs' ambiguities are fixed against the old by rounding, and Δt stays phase-connected (Q = 2);
   - **the smoother:** a Kalman smoother with the GPSDO's wander as the process model. It hands over from the GPSDO
     to GNSS at 1-3 s, as the measured handover says. A 0.1 Hz smoothing costs nothing; the wander has no power above
     0.03 Hz.
5. **Outputs:** `chirp_time.txt`, and an HDF5 file with every diagnostic of 4.2, both lanes' solutions, their
   difference and the residuals.
6. **The NF2FF** (Steps 4-8 of Scheme 4) uses the **same RTK trajectory** for the geometry as step 3 used for the
   clock.

### 5.1 One timescale, to tens of picoseconds

**Both receivers' clocks are estimated from the same satellites at the same instants.**
- **The drone's** b is the time of its chirp-clock edges.
- **The ground's** b is the time of its ADC samples.
- **In their difference** every satellite-side error cancels:
  - the satellites' clocks exactly;
  - the orbits to under 1 fs at 300 m;
  - the ionosphere to under 0.01 mm.
- **What remains** is the receiver-side terms of FRONTEND.md 4.2: the troposphere modelled, multipath, the antennas,
  and the thermal noise.

So the chirp start lands on the ground ADC's timescale with the drift precision of 5.2, and on GPS time to 1-3 ns.

### 5.2 Expected precision

From [`budget_gnss_timing.py`](../../sim/gnss_timing/budget_gnss_timing.py): the clock measurement's own terms, drone
minus ground, single differences, 1 sigma.
- **The inputs:** carrier thermal noise at 15 deg elevation after every loss (C/N0 below), a 15 Hz drone loop.
- **Multipath:** 7 mm a satellite on the drone and 3 mm on the ground (FRONTEND.md and Phase_Coherence_Schemes.md
  assume 5-10 mm on a drone). It changes over tens of seconds with the attitude, so it does not average within an
  epoch.

| Case | Clock measurement, per 1 s epoch and smoothed |
|---|---|
| L1 group, one lane, 25 satellites | 5.1 ps |
| L1 group, both lanes averaged (antennas 0.3-1 m apart, independent multipath) | 3.9 ps |
| L1 C/A + E1 only, 15 satellites | 6.6 ps |
| poor: 10 satellites, 10 mm of airframe multipath | 11 ps |

**C/N0 as recorded,** from FRONTEND.md 2.5's figures after its one-bit loss, less the DDC's band limit and the 2-bit
output:

| Signal | Zenith | 15 deg elevation |
|---|---|---|
| GPS L1 C/A | 47.7 dB-Hz | 41.7 dB-Hz |
| Galileo E1 B+C | 48.7 | 42.7 |
| BeiDou B1I (MEO) | 42.9 | 36.9 |
| GLONASS G1 | 45.0 | 39.0 |

All are above the 30-35 dB-Hz a drone's carrier loop needs. With a 4-bit output, add about 0.45 dB.

**With every term** (FRONTEND.md 4.2: the pod 2 ps, the antennas and cables 9 ps, the troposphere 8 ps, the
ionosphere 3 ps, the PCV 3 ps, the ground 4 ps, multipath, thermal, interpolation, and the carrier's wind-up with yaw
as corrected by the logged heading, 0.5 ps): **about 14 ps RSS, 38 ps as a worst-case sum** for the clock, and 22 ps
and 55 ps with the lever arm from the GNSS antenna to the transmit antenna (17 ps, assumed). These were 12 ps and 30 ps until the audit of 2026-12-28 (`sim/gnss_timing/timing_budget.py`). The one
bit's 0.6 + 0.5 dB adds 14 % to a thermal term of under 1 ps, which is nothing at that level.

### 5.3 The RTK error, and the one-position rule

An RTK position error dr moves the clock solution by e_bar . dr / c, with e_bar the mean unit vector to the satellites
(e_bar_z is about 0.6-0.7). The NF2FF's modelled arrival of the chirp at the telescope uses the same position. A
position estimated too high makes the GNSS clock early and the propagation path long, by nearly the same amount.

| Drone, seen from the telescope | Position alone (u . dr) | Clock alone (e_bar . dr) | **What the NF2FF sees: (e_bar + u) . dr** |
|---|---|---|---|
| overhead | 60 ps | 43 ps | **17 ps** |
| 30 deg from zenith | 53 ps | 43 ps | 15 ps |
| 60 deg from zenith | 36 ps | 43 ps | 25 ps |

These are for 0.7 cm rms per horizontal axis and 1.8 cm vertical; u is the unit vector from the drone to the
telescope. FRONTEND.md 4.3 has 25 ps overhead, with a flatter sky. Two conditions:
- **one position solution** feeds both the clock (step 3) and the NF2FF geometry (step 6);
- `sig_rtk_ns` is kept apart from `sig_ns`, so it is not added in quadrature twice.

![timing budget](../images/gnss_timing/timing_budget.png)

*Figure 5. The GNSS clock terms (blue) against the RTK terms (orange) and the 30-70 ps band of the RTK error itself.
Green: every term of FRONTEND.md 4.2, for the clock alone and with the lever arm to the transmit antenna.*

### 5.4 Validation tests for the chain

1. **A synthetic step.** Delete exactly one raw bit from a recording (or shift the lattice by one in the gateware's
   test mode). Δt must step by +266.67 ps at that block, with the right sign, and the index must say so. Repeat with
   600 bits, one L1 sample.
2. **The zero baseline.** Feed both lanes from one antenna through a splitter. Lane 0 minus lane 1 must be flat to
   about 2 ps; anything else is the front ends.
3. **The decisive test** (Phase_Coherence_Schemes.md, "the measurement that would close this"):
   - the pod and the ground RFSoC, each on its own LBE-1421;
   - the RFSoC also records both GPSDOs' references (the drone's LBE-1421 gives 125 MHz on OUT2 and the PPS on OUT1,
     so it has no 10 MHz output), for a 1 ps truth;
   - antennas on a 10-300 m baseline.

   Δt from GNSS minus the truth, smoothed to 0.1 Hz and its mean removed, must stay within ±30 ps over 30 minutes
   (the worst-case sum, FRONTEND.md 4.2: the gate). Its rms should be about 12 ps (the RSS); over 15 ps is
   investigated, not failed. (This read "under 15-30 ps" until 2026-12-01; FG2 settled it with FRONTEND.md 6.)
   The 30 ps and the 12 ps are FRONTEND.md 4.2's totals as they stood until 2026-12-28; they are 38 ps and 14 ps now.
   The limits stand as set, since this test has fixed antennas and no lever arm, until the owner resets them.
4. **The F9P zero baseline,** per satellite, as 4.2.

---

## 6. The ZED-F9P interfaces

**The link is each F9P's Qwiic I2C port** (the owner's decision; docs/INTERFACES.md rows 33-36, docs/TELEMETRY.md
item 12, docs/research/STORAGE_AND_F9P_LINK.md 3). Never the F9Ps' UARTs, and no USB. Until 2026-12-01 this section
chose USB through a hub and rejected I2C because it assumed the F9Ps would share the SYZYGY bus; the pod gives each
F9P a bus of its own instead.

| | Qwiic I2C (the link) |
|---|---|
| Wiring on the pod (RC3, netlist rc3_9) | two buses, one a F9P, each through a TI TCA9511A hot-swap buffer at VIO (the TCA4307 until RC3.2): F9P A's JST-GH J901 through U903 to S13 (SDA, FPGA pin L5) and S15 (SCL, R7); F9P B's J902 through U906 to S16 (SDA, P6) and S14 (SCL, P5). (RC2.1: A on S7/N5 and S14/P5, B on S6/P3 and S15/R7.) Each buffer's EN follows its cable's 3.3 V, so an unpowered F9P is never back-fed. Not the SYZYGY bus (`/dev/i2c-1`: SmartVIO, the pod's pMCU) |
| Addresses | both F9Ps stay at their default 0x42, each on its own bus; nothing is written to their flash |
| Rate | 100 kHz on each bus (about 8 kB/s): RXM-RAWX is about 1.9 kB an epoch with 50-60 signals, 2 kB/s at 1 Hz; 5 Hz needs 400 kHz |
| In the gateware | two I2C masters, open drain, on those four pins (the F9P may stretch the clock): **not written yet**. Polled at 10-20 Hz, under the F9P's 1.5 s I2C timeout |
| Configuration | the RAM layer only, the I2C port's own keys only (CFG-MSGOUT-..._I2C, CFG-I2COUTPROT-NMEA off), re-applied at each power-up; never CFG-RATE, CFG-TP, the signal set or the dynamic model, which belong to the autopilot |
| Not used | USB (the stock kernel has `CONFIG_USB_ACM` and `CONFIG_USB_SERIAL` unset anyway); the UARTs, which are the autopilot's (UART1) and the RTK cross-link's (UART2) |

UART1 (the flight controller) and UART2 (RTCM between the two F9Ps for the moving baseline) stay as ArduPilot uses
them (FRONTEND.md I9). UBX-MON-COMMS, polled over I2C, shows UART1's txPending and overruns, which proves in flight
that reading the I2C port does not disturb the Cube.

**What to log, from each F9P, at 1-10 Hz** (1 Hz for RXM-RAWX on a 100 kHz bus):
- **RXM-RAWX** and **RXM-SFRBX**: the RTK, the ephemeris, the zero-baseline check;
- **NAV-PVT**, **NAV-HPPOSECEF/LLH** with their accuracy estimates (`sig_rtk_ns`), **NAV-RELPOSNED** (the
  moving-base vector between the antennas);
- **NAV-CLOCK**, **NAV-TIMEGPS**, **TIM-TP** (the next PPS's GPS time and its qErr in ps);
- **NAV-SAT**, **NAV-SIG** (per-signal C/N0 and lock);
- **MON-RF** (AGC, jamming indicator per RF block), **MON-SPAN** (a 256-bin spectrum per RF block: the F9P's own
  view of the transmitter, in its L1 and L2 blocks) and **SEC-SIG**;
- **TIM-TM2**, if the optional chirp marker below is wired.

**PPS and TIM-TP: cross-check only, never discipline.**
- **Why not discipline.** The F9P's time pulse comes from its TCXO, steered (30 ns rms). The pod's clock comes from
  the LBE-1421, whose own loop is deliberately slow (30 s correlation, no steps). Steering the GPSDO or the pod from
  the F9P would add nanoseconds of steering to a clock that is good to picoseconds over seconds. GNSS measures that
  clock's wander anyway.
- **What the second tagger gives.** The F9P's PPS on S11, with TIM-TP's qErr, labels the GPS second on the TX bit
  count independently of the GPSDO. Three labels (GPSDO PPS, F9P PPS, the GNSS solution) agreeing to tens of ns
  prove the bookkeeping.
- **An optional chirp marker.** A pulse from a spare S line, at TX word 0 of the first chirp after each PPS, into the
  F9P's EXTINT, gives TIM-TM2: the chirp start in GPS time to the F9P's ns-level accuracy. It is an independent
  absolute check of 4.1's offset, using no processing of the pod's data. It needs a wire to the F9P; FRONTEND.md may
  add it.

---

## 7. Against the RFSoC approach

| | RFSoC 4x2 on the drone, GNSS on a spare ADC | The Brain-1 with the one-bit lanes |
|---|---|---|
| Sampling | 14-bit RF-ADC at 4-5 GS/s, hardened DDCs | one bit at 3.75 GS/s in a flip-flop on the chirp's own edges |
| What the GNSS clock measures | the ADC/DAC clock chain (LMK04828, LMX2594, tile PLLs); all common with the measurement | **the transmit flip-flops' edges**; FRONTEND.md bounds the non-common part at 3.8 ps and measures it with the fold |
| C/N0 cost of the sampling | about 0.1 dB with a good front end (Phase_Coherence_Schemes.md: 8-bit 0.003 dB) | **0.6 dB (one bit) + 0.5 dB (2-bit output)**: about 1.1 dB, worth 14 % of the thermal term, which is under 1 ps |
| Bands | anything in 0-2.5 GHz; L1, L2, L5 at once if the band plan allows | the L1 group (rev B: tri-band); a jammed band drags the others down through the shared limiter |
| Dynamic range against interference | 14 bits: a strong interferer can be notched digitally | none: capture above 0 dB I/N (figure 3). Periodic leaks only can be cancelled |
| Storage | USB 3.0 SSD, 250-400 MB/s: 8-bit, wide bands, two antennas | 25 MB/s 2-bit over GbE, or 12.5 MB/s on USB 2.0 |
| Processing on board | quad A53, 4+4 GB, large PL | one A9, 1 GB, 34k LUTs: recording, not tracking |
| Timing precision for the product | multipath, troposphere and RTK limited: the same | the same |
| Cost of what flies | about $2,150 board + GPSDO | about $450 board + $50 pod (+$50 for the GNSS parts) + $294 GPSDO |
| Mass, power | payload 1066 g (eCalc notes), over 20 W in the chip alone | about 250-300 g; about 5 W plus 0.75 W for the GNSS front ends (FRONTEND.md 2.9) plus the companion's 5-8 W |

(The cost, mass and power rows are docs/study/TRANSMITTER_DESIGN_VS_RFSOC.md's.)

**What the one-bit version gains:**
- the GNSS samples are taken on the chirp's own edges, which no RFSoC arrangement does;
- a fifth of the cost and a quarter of the mass.

**What it gives up:**
- dynamic range;
- band flexibility;
- 1 dB of C/N0;
- the ability to process on board.

None of these sets the timing precision. **The ground stays an RFSoC:** it records the measurement and its own GNSS
on one ADC clock, as Scheme 4 says.

---

## 8. Phased plan

| Phase | What | Effort | Gate |
|---|---|---|---|
| **0. Sampler B on the bench, now** | Today's Brain-1 and SZG-DUALSFP, or the SZG-BRK-TXR. One RX pair from a GNSS chain: antenna, splitter (F9P on the other port), the GPIO Labs L1 LNA, filter, 30-40 dB more gain, about 300 mV rms. Or a HackRF playing gps-sdr-sim at a known C/N0. Tier (a)'s DMA snapshot in a test build with `RXCDRHOLD` patched in (1.3); offline `onebit_ddc.py`, acquisition, then GNSS-SDR on 10-60 s | 2-3 weeks | satellites acquired; C/N0 within 1-2 dB of the F9P's less the predicted 0.6 dB with the offline DDC at 8 bits (the sampler's one-bit loss: the gate), and 0.6 + 0.5 dB at 2 bits (the recorder's format; reported, not the gate) |
| **1. Tier (a) in `dctx`** | the DMA writer, the reserved memory, the fold, the lane front, the second PPS tagger (`IO_CTRL[16:17]`, `S_RX_SEL` and `S_GNSS_EN`, is built: `dctx.py rxsel`, `gnss`); capture tools; **measure**: `/dev/mem` read speed, GbE throughput, SD and USB write speeds; a terminated-input capture for spurs (2.3) | 2-4 weeks | the storage path chosen with numbers; fold and λ working through sampler B's injection-free path (λ from loopback) |
| **2. Tier (b)** | the three DDC channels a lane (RTL written: 2.6), canceller, packer, recorder daemon (C) streaming over GbE, the block index, the converter, the GNSS-SDR configuration; roof recordings: one antenna on both lanes (5.4 test 2), then two antennas, then against the ground RFSoC with both 10 MHz recorded (test 3) | 6-10 weeks | Δt against the truth within ±30 ps over 30 min, smoothed to 0.1 Hz with its mean removed; rms about 12 ps |
| **3. The pod with sampler A** (FRONTEND.md phase 3) | the mux, `S_RX_SEL`, `S_GNSS_EN`, the injection: the start-up sequence (1.1), the fold's TDC against FRONTEND.md's 0.04-0.07 ps, the slip tests (5.4 test 1) | 2-3 weeks of gateware and software | λ steady for hours; TDC within its prediction |
| **4. Flights** | with the ground RFSoC; the antennas' thermal test (a heated antenna against a shaded one on a zero baseline) | | the NF2FF phase closes |
| 5. Optional | tier (c) (4-6 months), or the live-health acquisition alone (a few days); the tri-band lane (Appendix A) | | |

**What to test on the bench first, in order:**
1. **The sampler.** Phase 0's snapshot, its spectrum (figure 1's shape) and its bit balance.
2. **Satellites from offline processing.** Acquisition and C/N0 against the F9P on the same antenna.
3. **The storage path's real throughput.**
4. **The pod's fold and λ:**
   - λ constant over hours;
   - λ moving by exactly one when a bit is deliberately slipped.
5. **The full chain against the reference truth** (the GPSDOs' recorded references, 125 MHz on the drone).

---

## 9. Risks and open questions

1. **The GNSS antennas' and cables' delay against temperature.**
   - It is common to every satellite, so it looks like clock and no diagnostic separates it from the pod's clock,
     except the two antennas' difference where they are heated differently.
   - It is assumed at 5 ps for the antenna and 3.4 ps for the cable (FRONTEND.md 4.2); no vendor publishes it.
   - **Measure it before trusting tens of picoseconds:** a heated antenna against a shaded one, on a zero baseline.
2. **Self-interference into a limiter.**
   - It must stay 10 dB under the noise at the sampler, or be periodic and cancelled.
   - The canceller cannot undo capture, and does nothing for the F9Ps.
   - Pattern A's L1 notch misses B1I and the upper G1 carriers (2.5). Patterns for the L1 group should notch
     1559-1606 MHz, not just L1 +-12 MHz, for the F9Ps' sake.
3. **The stock image:**
   - one core;
   - no CMA;
   - uncached `/dev/mem`;
   - no USB serial drivers (no longer needed: the F9Ps are read over I2C, section 6);
   - SD at 25 MB/s.

   Each has a way round (3.2, 6), and each needs measuring or building. A PetaLinux/PYNQ image with CMA and the
   drivers would remove most of them; the lab PC cannot build one today (memory notes).
4. **Whole-bit slips.**
   - Detection is in place (1.6); the processing must treat them as steps.
   - **Not yet known:** how often the CDR slips on the sampler's data over hours (expected never, with a clean eye
     and dense transitions). Measure it in phase 3.
5. **The mode switch costs a gap on both lanes.** Each loopback check or eye search after start-up does. Bridging
   needs the GPSDO model (5, step 4).
   - **Open:** does the transmit flip-flops' eye stay centred through a flight without a mid-flight eye search? The
     GTP TX's timing against the pod drifts with the FPGA's temperature, and the eye is about 86 ps wide (PLAN.md).
   - **Measure** the eye's drift against die temperature on the bench.
6. **GNSS-SDR details to confirm on the installed version:**
   - the multi-source keys (`num_sources`, `RF_channel_ID`);
   - GLONASS and BeiDou B1I in a multi-source run;
   - `enable_rx_clock_correction=false` keeping receiver time equal to sample count. gnss-sdr-analysis-config-and-results'
     "hasClockJumps" run shows why it matters. 5.4 test 1 checks it.
7. **The asynchronous 1600 MHz spurs** (DDR3 x 3, 50 MHz x 32) in G1. If present, G1 needs shielding or a notch, or
   is dropped. B1I and L1 carry the product without it.
8. **Tier (c)'s effort** is months. It is not on the path to the data product.
9. **The NB7V52M as a comparator** (FRONTEND.md 2.4: offset and resolution inferred, not published). It affects the
   one-bit loss and the bit balance, not the timing.

---

## 10. Notes for FRONTEND.md and INTERFACES.md

Proposed; neither document was edited.

1. **`S_RX_SEL`, `S_GNSS_EN` pull-downs.** 10 k loses to the FPGA's configuration pull-ups if PUDC_B is low (gateware/README.md
   section 10 item 1). Harmless here: GNSS mode and LNAs on while no design runs. Say so, or use 2.2 k as for
   TX_EN.
2. **I5's integer.** The fold measures λ, the lag of the injected waveform. Δ = K - K_tx = λ + d, where d (1 or 2) is
   the injection path's whole-bit delay. Record d in I11's per-board constants, and say that the TDC's value
   resolves it.
3. **I6, G1's centre.** The DDC centres GLONASS at 1602.000 MHz. Then GNSS-SDR's `1G` needs no IF offset, and the
   canceller's de-rotation for G1 is 1 (1602.000 is a multiple of 625 kHz).
4. **Patterns.** The L1 notch should cover 1559-1606 MHz in every band's pattern (2.5); today's ±12 MHz notch leaves
   B1I and the upper G1 carriers open to the transmitter's leakage.
5. **INTERFACES.md section 1:**
   - `S_RX_SEL` and `S_GNSS_EN` as outputs (RC3: S9 N6, S7 N5; RC2.1: S2 N1, S3 N3), S11 (L4) as the F9P's PPS input;
   - section 4's sketch gains: the GNSS lanes, the fold, the DDC and the DMA.
6. **I9.** Withdrawn: this note asked for the stock image's missing `cdc-acm` beside I9, when I9 was USB. I9 is
   now each F9P's Qwiic I2C port (FRONTEND.md I9, 2026-12-01), so the driver does not matter.

---

## Appendix A. The tri-band lane (rev B)

Only once the band plan protects 1164-1257 MHz in bands C and D, and the bench shows 65 dB of on-pod isolation there
(FRONTEND.md 2.1, 3.5).

| Channel | Centre | Rate | Signals |
|---|---|---|---|
| L1, B1I, G1 | as 2.1 | 6.25, 6.25, 12.5 MS/s | |
| L2C | 1227.60 MHz | 6.25 MS/s, +-2.6 MHz | GPS L2C |
| L5 | 1176.45 MHz | 12.5 MS/s, +-5.2 MHz (half the main lobe, -1.05 dB) or 18.75 MS/s, +-7.8 MHz | GPS L5, Galileo E5a, QZSS L5, BDS B2a |
| (E5b/B2I) | 1207.14 MHz | 12.5-25 MS/s | only if the front end passes 1197-1217 MHz |

**What it costs and buys:**
- **One-bit loss:** 0.37, 0.34 and 0.32 dB (L1, L2C, L5), lower than the L1-group lane's, because the
  intermodulation spreads over three bands.
- **A jammed band drags the others down:** L1 loses 1.1 dB at L2 I/N = +10 dB (FRONTEND.md 2.5).
- **The tri-band run's interference figures** are in `out/results_tri.json`: the CW at 1590 MHz costs L1 0.6 dB
  more at 0 dB and 2.6 dB more at +10 dB. The canceller brings the un-notched pattern's 10-12 dB at +10 dB down to
  1.3-1.5 dB in all three bands.
- **Resources,** measured (Vivado, the same flow): one lane with L1, L2C and L5, no fold: 2,892 LUTs, 3,995 FFs,
  2 BRAM tiles, 23 DSP48s, WNS +0.33 ns. Five channels a lane (L1, B1I, G1, L2C, L5) is about 4,800 LUTs and 39 DSP48s
  a lane: 78 of the 120 DSP48s for two lanes before the cancellers. Use the sign-LO first stage for some channels
  (2.2) to save 4 DSP48s each.
- **Storage:** 43.8 MB/s for two lanes at 2 bits: GbE only.
- **What dual frequency buys for drift at 300 m is small** (FRONTEND.md 2.1, 4.5):
  - about sqrt(2) less multipath;
  - geometry-free cycle-slip detection;
  - faster integer fixing.

---

## Files

| File | What |
|---|---|
| [`sim/gnss_timing/onebit_ddc.py`](../../sim/gnss_timing/onebit_ddc.py) | the bit-exact DDC model; `channel_plan("l1group" \| "tri")`; prints each channel's parameters and alias rejections |
| [`sim/gnss_timing/sim_onebit_gnss.py`](../../sim/gnss_timing/sim_onebit_gnss.py) | one-bit sampling at 3.75 GS/s, Bussgang losses, requantizer, interference and canceller, GPS C/A acquisition: `--plan l1group` (default) or `tri`, `--quick` |
| [`sim/gnss_timing/budget_gnss_timing.py`](../../sim/gnss_timing/budget_gnss_timing.py) | data rates, storage paths, C/N0, clock precision, the RTK projection, resources per tier |
| [`sim/gnss_timing/baseband_convert.py`](../../sim/gnss_timing/baseband_convert.py) | the ground converter: 2-bit files to a common-rate `ibyte` set and a GNSS-SDR configuration; `--selftest` |
| [`sim/gnss_timing/make_figures.py`](../../sim/gnss_timing/make_figures.py) | the figures in `docs/images/gnss_timing/` |
| [`sim/gnss_timing/rtl/gnss_ddc_ch.v`](../../sim/gnss_timing/rtl/gnss_ddc_ch.v), [`gnss_fold.v`](../../sim/gnss_timing/rtl/gnss_fold.v) | the DDC channel and the injection fold |
| [`sim/gnss_timing/rtl/gen_rtl_vectors.py`](../../sim/gnss_timing/rtl/gen_rtl_vectors.py), [`synth_ooc.tcl`](../../sim/gnss_timing/rtl/synth_ooc.tcl), [`tb_fold.v`](../../sim/gnss_timing/rtl/tb_fold.v) | ROMs and the synthesis wrapper, the Icarus bit-exact check, the Vivado out-of-context build, the fold's test. `rtl/build/` is regenerated by `gen_rtl_vectors.py`; it holds the last Vivado reports (`util_impl.rpt`, `util_hier.rpt`, `timing.rpt`) |
| `sim/gnss_timing/out/` | results: `results_l1group.json`, `results_tri.json`, `budget.txt`, the runs' logs, and the arrays the figures are drawn from |
