# Lessons from GPSDO-PYNQ-Z2 for the pod's receive side

*Written for RC2.1's reference input, with the LTC6957-1 squarer (U101). Since 2026-12-01 the LTC6957-1 is DNP on the
pod's RC3 and on DroneChirp-ECP5, REF IN reaches the LMX2572's OSCin through bypass links, and the flight reference is
125 MHz ([docs/review/DECISIONS.md](../review/DECISIONS.md)); what follows about the squarer's input and REF IN's pad
loaded by it is RC2.1's. (Note added by the consistency audit, 2026-12-09.)*

Jason, 2026-11-24: "Are there any lessons from $HOME/pcbs/GPSDO* that are relevant for accurate timing here,
especially on the input RX side? Like the inverter or flip flop for accurate timing and mid-supply threshold setting
or AC coupling techniques?"

**What the GPSDO board is.** Thirteen 10 MHz inputs, each AC-coupled (10 nF), squared by an unbuffered 74LVC2GU04
and sampled in a 74LVC1G80 by one helper clock 1234 Hz away (a DDMTD). One count is 12.34 ps, and the floor is below a
picosecond. Rev A is built and measured. Rev B's first night is in (2026-11-23).
Sources:
- ~/pcbs/GPSDO-PYNQ-Z2/REVB_CHANGES.md, items 5, 8-13 and 18-22;
- REVC_NOTES.md;
- analysis/revb_night1/README.md.

## The short answer

- **The board's biggest front-end lesson is already built into the pod's hardware.** Item 18: a decision threshold
  that is not at the signal's own mean turns amplitude into time, 147-231 ps per dB on rev A. Both of the pod's
  receive-side decisions avoid it in silicon:
  - the NB7V52M sampler and the LTC6957-1 squarer both bias their two inputs from one node;
  - each drives only one input and AC-grounds the other.

  That is rev B's replica bias, done inside the part (section 1).
- **The same lesson turned up again in software.** The injection fold's fit had no constant term. A sampler offset of
  0.1 sigma then read as -3.1 ps, and the error drifts with the GNSS chain's gain. It is fixed in the simulation and
  the documents (section 1.2).
- **The board's discrete CMOS techniques do not belong at 1.5-3.75 GHz.** These are the GU04 and its replica with a
  1 Mohm, the 10 nF coupling into a self-biased gate, and the LVC flip-flop as sampler. The NB7V52M's symmetric
  differential input is what they approximate.
- **One input-side value is wrong: REF IN's pad** (section 2). Its LTC6957-side shunt R103 should be 37.4 ohm, not
  150. As built, the pad presents 81 ohm to the GPSDO and does not attenuate.
- **The rest transfers as bring-up tests and layout checks, not circuit changes.** That covers state-change steps,
  set-point steps, REF amplitude steps, the clock lines after routing, and the connectors (sections 3-8).

## 1. The threshold at the signal's mean (GPSDO item 18)

**On the GPSDO board.**
- Rev A biased each gate through 1 Mohm from its output to its input. That puts the input where the output's
  average equals the input's DC, which is the threshold only if the gate's threshold is exactly VCC/2 and its output
  symmetric.
- Rev A's gates crossed about 70 mV off the sine's midpoint. The delay went as K / A, with K = 1.0-1.16 ns V: 147-231
  ps per dB, and +4-5 ps/K between two channels.
- **Rev B's fix:** the second gate of a dual unbuffered inverter, its input tied to its output, sits at its own
  threshold. It biases the first through the 1 Mohm: one die, one supply pin. The other option it names is "a
  comparator whose reference is the signal's own mean".

**On the pod.** For a sine of amplitude A and frequency f, an offset V_os delays the decision by
dt = V_os / (2 pi f A), and the delay changes by 0.115 dt per dB of amplitude.

| decision | how its threshold is set | residual | timing effect |
|---|---|---|---|
| **GNSS sampler** (NB7V52M, U710 / U810) | D and D-bar each have an internal 50 ohm to VTD / VTD-bar, and both of those go to one bias node (49.9 over 150 ohm from `+2V5_CML`, 37 ohm, 100 nF). D is AC-coupled from LNA4 (33 pF); D-bar sees only the injection's 1 nF. So there is no DC difference beyond the input pair's own mismatch | unpublished; a few mV inferred, under 0.1 sigma (sigma is 72 mV) | none in the hardware: the input is band-pass noise, not an edge. The offset costs SNR, not time (FRONTEND.md 2.4). It does reach the fold's fit (1.2) |
| **Reference squarer** (LTC6957-1, U101) | IN+ and IN- each through an internal 1.2 k from one divider (its data sheet's Figure 1, self-bias 2.06 V). IN- is AC-grounded by C102, 100 nF, as the data sheet asks | unpublished; take 1-3 mV for a bipolar pair | a +7 dBm sine gives 1.4 Vpp at IN+ (2): 44 mV/ns at 10 MHz, 23-68 ps static, **3-8 ps per dB**. A square wave (the LBE-1421's) gives far less. **It cancels** in the GNSS measurement: everything upstream of the ADCLK944's outputs is common to the chirp and the samples (FRONTEND.md 1.2). It matters only to a comparison of the chirp against the GPSDO itself |
| **F9P PPS** (74LVC1G17 on VIO, U902) | a Schmitt, as on the GPSDO board (its pps inputs: 1.88-1.98 V up, 1.27-1.37 V down at the jack, measured) | ns | it resolves only whole seconds and milliseconds |

### 1.2 The same lesson in software: the fold's fit

- **The model.** The fold's expected value in each bin is erf((v + theta) / (sigma sqrt 2)). Here v is the injected
  waveform at the sampler's phase, and theta the sampler's offset.
- **The offset's effect.** It adds about sqrt(2/pi) theta / sigma to every bin. The injection's 1 nF also takes out
  the pattern's own DC.
- **The old fit.** `sim/gnss_timing/injection_tdc.py` fitted c x m(delta) with no constant. With today's pattern, 58
  more ones than zeros in 6000 (a DC of 0.97 %), and no noise:

| threshold offset | delta error, no constant | with a constant |
|---|---|---|
| 0 | +0.15 ps | +0.15 ps |
| 0.03 sigma | -0.85 ps | +0.15 ps |
| 0.10 sigma | -3.10 ps | +0.15 ps |
| 0.30 sigma | -9.10 ps | +0.15 ps |

A pattern with twice the DC doubles the error: -6.3 ps at 0.1 sigma.

- **Why it is the GPSDO's AM-to-PM again.**
  - The error goes as theta / sigma.
  - sigma follows the gain ahead of the sampler, including the drone antenna's own LNA as its temperature swings.
  - At theta = 0.1 sigma, each dB of gain moves the reading by 0.34 ps.
- **Fixed** (2026-11-24): the fit is now c x m(delta) + b.
  - The Monte Carlo (12 runs) still gives 0.066 ps and 0.043 ps in 1 s, as before (build/gnss_timing/injection_tdc.json).
  - b, less the pattern's own DC (c times its mean), is a running measure of the offset.
  - FRONTEND.md 1.5 and 2.4 and GATEWARE.md's fold section now say the fit must carry a constant.
- **What remains** is the limiter's curvature: +0.14 ps at 0.1 sigma of injection, going as its square.
  - That is +0.06 to +0.36 ps over +-4 dB of noise level, about 0.04 ps per dB: the fold's own AM-to-PM.
  - It is thousands of times below GPSDO rev A's 147-231 ps per dB.
  - The fold's amplitude c gives the level, so it can be corrected if it ever matters.

## 2. AC coupling, and where each node's DC comes from

**On the GPSDO board** (rev B, order day).
- A tap on the gate side of the 10 nF, where the only DC path is the 1 Mohm, let a DC-coupled scope pull the bias
  from 1.5 V to 2 mV. The channel stopped squaring while it was watched.
- The taps went to the source side, through 1 k.
- Its handbook gives every input's level twice, at the SMA and at the squarer.

**On the pod.**

| node | coupling | DC from | comment |
|---|---|---|---|
| sampler D, D-bar | 33 pF from LNA4; 1 nF from the injection | 50 ohm internal to the 37 ohm bias | stiff. The 33 pF with 50 + 50 ohm is a 48 MHz high-pass: nothing at L1 |
| the injection | 1 nF into about 2.2 k | the sampler's bias | a 72 kHz corner, below the 625 kHz at which the pattern repeats. It removes only the pattern's DC, which the fit's constant absorbs. The droop over a run of bits is about 0.05 % |
| sampler Q, Q-bar to the GTP | 100 nF, through the mux, into the GTP's termination | 49.9 ohm pull-ups; the GTP's own bias | the bit stream's only DC is the offset's (a mean of 0.08 at 0.1 sigma) |
| LTC6957 IN+, IN- | C101, C102 (100 nF) | its internal 1.2 k | **the one soft node.** Do not tap it |

**Rules carried over:**
- any tap goes on the source side of a coupling capacitor, through a series resistor;
- **no RF taps in the 73 dB GNSS chain.** Its isolation budget is 85-95 dB (FRONTEND.md 2.7). The sampler is its own
  probe: the bit mean gives the offset, the arcsine law gives the chain's spectrum, and the fold's amplitude gives
  its gain.

**REF IN's pad does not do what its note says.**
- **The design.** The chain is J101, D101, then R101 150 to ground, R102 37.4 in series, R103 150 to ground, C101 and
  IN+. That is a 50 ohm, 6 dB pi pad, but it is loaded by the LTC6957's 2 k, not by 50 ohm.
- **What it does.** It presents **81 ohm** to the GPSDO (a 12 dB return loss). The voltage at IN+ is **0.49 E**, the
  same as a bare 50 ohm termination's 0.50 E: no attenuation at all.
- **What that does to the range.** The note's "-4 to +16 dBm keeps the input within 0.2-2 Vpp" is in fact 0.4-3.9 Vpp.
  A +13 dBm sine gives 2.8 Vpp, over the LTC6957's 2 Vpp, and +16 dBm reaches its input diodes.
- **The fix: R103 to 37.4 ohm** (the pad becomes 150 / 37.4 / 37.4). Applied on 2026-11-24.
  - It gives 49.6 ohm in and 0.25 E at IN+, which is the note's -6 dB.
  - IN+ sees a 25 ohm source instead of 50 ohm, which the data sheet prefers for noise.
  - It costs 6 dB of slew on a sine source: 0.7 Vpp from +7 dBm, and twice the AM-to-PM of section 1. That
    cancels in the GNSS measurement.
- **Either way, fix one of them.** Change the value, or correct the note to -10 to +10 dBm (0.2-2 Vpp). The LBE-1421's
  level into 50 ohm is still "to confirm" (PLAN.md). **Confirmed 2026-12-01** from its data sheet (V1.0, 2025-07-15):
  a 3.3 V CMOS square, 1.65 V into 50 ohm, +11 dBm below 400 MHz (+6 dBm in Low Power Mode). The drone's unit now
  runs at 125 MHz with no squarer (docs/HARNESS.md).

## 3. Undriven inputs and oscillation (GPSDO items 11, 12)

**On the GPSDO board.**
- Rev A's unplugged gates sat at their threshold and oscillated at 553-583 kHz. The tank was each gate's own
  600 ohm bead with its 110 nF.
- Bridging the bead stopped it, 30 times out of 30.
- **Rev B's fixes:**
  - RC filters (4.7 ohm), never a bead on a single gain stage with its own capacitor;
  - a PARK jumper on every unused input.

**On the pod.**
- **The CML parts have no tank.** The four NB7V52Ms and the ADCLK944 decouple straight onto the `+2V5_CML` pour,
  with no bead of their own.
- **The four LNAs each have a ferrite** with 100 nF and 10 pF, for isolation at L1 between 73 dB of gain
  (FRONTEND.md 2.7).
  - Their tank is at a few hundred kHz, where the chain has no gain: the 33 pF and four SAWs see to that.
  - Nothing can sustain an oscillation there. **Keep them.**
- **The pod's PARK is `S_GNSS_EN` low.** The LNAs are then off, and only the 7 mV injection reaches the sampler.
- **REF IN with nothing plugged in:** the LTC6957 (no hysteresis) chatters on its own noise, and the LMX2572 loses
  lock. That has no timing consequence. The pMCU should report it as no reference, not as a PLL fault.

## 4. Supplies, and a neighbour's change of state (GPSDO items 5, 13)

**On the GPSDO board.**
- Rev A's +3V3_A ran on tracks only: 109 mV lost.
- A neighbour going from driven to undriven moved a channel 1.4-1.9 ps. A strong output added 16 ps rms, and a gate
  toggling at 1 kHz added 19 ps.
- **The cause:** CMOS gates draw current that depends on the signal.

**On the pod.**
- **CML draws a constant current.** The tail current is steered between Q and Q-bar, so a sampler's or a
  flip-flop's activity barely changes its supply current.
- **The two parts whose difference matters** (each lane's TX flip-flop and its sampler) share the `+2V5_CML` pour.
  The supply bound is 164 ps/V, so 0.16 ps per mV (FRONTEND.md 1.4).
- The LNAs have their own LP5907.
- **The test carries over** (the GPSDO board's T1). With the fold running, toggle each state and look for a step in
  the TDC:
  - TX_EN;
  - each channel's band;
  - `S_GNSS_EN`;
  - the other lane;
  - the heater's power.

  This is added to FRONTEND.md section 6's first-board list.

## 5. One fan-out, equal lines (GPSDO item 22)

**On the GPSDO board.**
- Rev A's five cascaded 74LVC1G34 buffers put 20-53 ps per transition between channels on different buffers.
- Rev B's single tree removed that: every pair is within 1.5 times every other on night 1.

**On the pod.**
- The one ADCLK944 drives each lane's TX flip-flop (Q0, Q2) and its sampler (Q1, Q3), as FRONTEND.md 1.4 assumes.
  The pod already follows the lesson.
- **To check after routing:**
  - CLK_S0 / CLK_S1 against the TX flip-flops' clock lines: their lengths, layers and vias.
  - FRONTEND.md 1.4 assumed about 25 mm each, side by side: 0.02 ps.
  - In the zone a mismatch costs little (FR4's delay moves about 75 ppm/C). Equal lines on one layer also cancel the
    laminate's dielectric constant and its moisture.

## 6. Heat (GPSDO item 20)

**On the GPSDO board.**
- Its heater moved a pair 3 ps within 2-4 s, before any thermometer moved. What matters is the difference between the
  two parts being compared.
- Its plan was:
  - a thermometer beside each critical part;
  - calibration by heater steps (RA2).

**On the pod** (sim/THERMAL_LAYOUT.md "Rev B"). Each TX flip-flop against its own sampler, from lab to flight:

| lane | prop wash | hot day |
|---|---|---|
| A (flip-flop A against sampler A) | +0.52 C | +0.06 C |
| B (flip-flop B against sampler B) | -0.09 C | +0.74 C |

- **The flip-flop pairs:** at most 0.74 C, against the 0.92 C that FRONTEND.md 1.4's 3.8 ps assumed. That is at most
  0.9 ps at the 1.2 ps/C bound.
- **The SAWs are not common** to the injection. They move -1.53 C in prop wash, which is +-2.1 ps (FRONTEND.md
  assumed 1.3 ps). **This is the largest on-board term.**
- **The GPSDO board's remedy applies.** Loop sensors U505 (69, 34) and U508 (3, 42) sit beside the cans. On the first
  board:
  - step the set point 63 -> 67 C;
  - log each lane's carrier phase and the TDC against those two sensors;
  - correct in flight from them.

  This is added to FRONTEND.md section 6.

## 7. Slips while "locked" (GPSDO item 9)

**On the GPSDO board.**
- The Si5351's crystal input, driven by a 10 ns TCXO edge through a divider, crossed its threshold at 25-45 mV/ns.
  It double-triggered on the chip's own switching: up to 2200 whole-cycle slips a second, with no LOL or LOS flag.
- **The fix:** a proper clock input with a fast edge.

**On the pod.**
- The LTC6957-1 gives the LMX2572 differential LVPECL edges (180 ps), so this is in place.
- **The lesson that stays:** a lock-detect bit is not a slip detector. The fold is: a slip changes K by a whole bit,
  and the lag tracker sees it within 10 ms (GATEWARE.md).

## 8. Connectors, cables and bench traps (GPSDO REVC_NOTES C1, C3, C6; item 18's bench note)

**On the GPSDO board.**
- **A marginal SMA** at the bench splitter added about 7 ps per edge; reseating it cured it.
- **Two U.FL taps read nothing** on rev B, cause still open: the pigtail type (U.FL against MHF4), the mating, or the
  centre joint.
- **Its standing check:** every pair's rms after any recabling.

**On the pod.** The GNSS inputs are edge SMA jacks (J701, J801; this said U.FL until 2026-12-01). They fly on a
drone, and the antenna cables and splitter are already the largest drift term (3-14 ps, FRONTEND.md 1.4).
- Seat and tighten each SMA before flight: the GPSDO's marginal one cost about 7 ps per edge (above).
- After any recabling, check each lane's C/N0 and the fold's scatter.

**Bench trap.** The SDG1032X's output delay jumps about 1.5 ns at its amplitude-range boundary, between 1.6 and
2.0 V. Keep a generator on one side of it during REF IN's amplitude test (section 4's list).

## What does not transfer

- **The GU04 replica with its 1 Mohm, and the 74LVC1G80 sampler.** These are a 10 MHz CMOS technique: nanosecond
  setup, and a gate whose bandwidth is far below L1. At 3.75 GS/s the NB7V52M (15 ps setup typical) is the right
  sampler, and its differential input with one bias node is the replica.
- **The PARK jumpers:** `S_GNSS_EN` does that job.
- **A DDMTD:** FRONTEND.md 1.5 compared it. The fold is the pod's TDC.

## Changed, and queued

- **Changed** (2026-11-24):
  - `sim/gnss_timing/injection_tdc.py`: the fit's constant term, and `offset_check`, rerun;
  - FRONTEND.md 1.5, 2.4 and section 6's first-board list;
  - GATEWARE.md's fold section.
- **Done 2026-11-24:** R103 150 -> 37.4 ohm (gen/sch_signal.py ref_input; ERC 0). The sheet's note already gives
  the range, -4 to +16 dBm into 50 ohm, which the pad now really gives (section 2).
  It is the same footprint and the same nets, so it touches nothing the routing agent is doing.
