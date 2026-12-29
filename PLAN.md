# DroneChirp-TXR: the plan

A SYZYGY transceiver pod for an Opal Kelly Brain-1 that turns two 3.75 Gb/s transceiver lanes
into two calibrated 300-1500 MHz test signals for a drone flying over a radio telescope.
Status (2026-12-09): **rev B's release candidate 3, the board to order, is being routed** (begun 2026-11-22 as rev A;
[docs/RC3_PLAN.md](docs/RC3_PLAN.md), [docs/review/DECISIONS.md](docs/review/DECISIONS.md)). This file is the design's
argument, written for rev A and updated where a later decision changed it;
[`README.md`](README.md) is the summary and the specifications.

Numbers in this plan come from scripts in [`sim/`](sim/); the build writes them to
`build/budget.json`, `build/thermal.json` and `build/filter_design.json`. Where a number is an
estimate rather than a data-sheet figure or a measurement, it says so.

## 1. What the board has to do

From Jason's request (CLAUDE_CODE_CHAT.md, prompt 1) and the decisions he made (response 1):

1. **Turn a bit pattern from the Brain-1's transceivers into the drone's known signal**, 300 to
   1500 MHz, on **two outputs** from two lanes: the same pattern on both, or orthogonal patterns
   for a dual-polarised antenna.
2. **Make the signal at each antenna jack as close as it can be to the lab's calibration run**,
   whatever the drone does to the board's temperature and supply. This is the main design goal.
3. **Take a GPSDO's reference** (10 MHz, or whatever a Leo Bodnar LBE-1421 is set to) **and its
   1PPS**, each on an SMA.
4. **Feed the antenna through an SMA**: edge SMA jacks, joined to the antenna by a male-male barrel
   or a short semi-rigid cable, the same in the lab and in flight (Jason's choice).
5. **Do the analog filtering and conditioning on the board.**
6. **Be orderable from JLCPCB**, assembled, with nothing to solder by hand.

**Which telescopes** (Jason, 2026-11-25, CLAUDE_CODE_CHAT.md Prompt 33). The pod is for many radio telescopes, but
the initial set it must work for is:
- **CHORD** (300-1500 MHz; row D), the first target;
- **CHIME** (400-800 MHz; row B);
- **the low-frequency telescopes** (row A, 10-350 MHz): the global 21 cm experiments and low-frequency arrays, such as
  EDGES, MIST, PRIZM, REACH, SARAS, HERA, OVRO-LWA and ALBATROS;
- **DSA-2000** (0.7-2 GHz; row C, 650-1875 MHz).

The band plan has changed since this section was first written: rev B's rows A-D replaced 300-1500 MHz (docs/REVB.md).
Rows C and D were re-aimed at DSA-2000 and CHORD on 2026-11-25 (Prompt 32).

The decisions Jason made: the platform is a **Brain-1 SYZYGY transceiver pod** (not a Kria
carrier); the board **retimes every bit on the pod and holds the parts that set the signal in a
heater-regulated zone**; the outputs are **SMA jacks**.

**One thing to know about the antenna.** Aaronia rates the BicoLOG 30100 for **30 MHz to 1 GHz**
(its data sheet, `docs/research/SYZYGY_TXR_FACTS.md` section 4). The board makes 300-1500 MHz as
asked; above 1 GHz this antenna is outside its specification, so its gain and phase centre there
need measuring before the 1-1.5 GHz lines are trusted. (The coherence notes already treat its
phase-centre correction as a calibration.)

## 2. The architecture, and why

```mermaid
flowchart LR
    subgraph B1["Brain-1 (XC7Z012S)"]
        BRAM["pattern RAM<br/>6000 bits/lane"] --> GTP0["GTP lane 0 TX"]
        BRAM --> GTP1["GTP lane 1 TX"]
        RX0["GTP lane 0 RX"]
        RX1["GTP lane 1 RX"]
        FAB["fabric:<br/>PPS time tag,<br/>eye search"]
    end
    subgraph POD["DroneChirp-TXR pod"]
        REF["REF IN SMA<br/>10-200 MHz"] --> SQ["bypass links<br/>(LTC6957-1 DNP)"] --> PLL["LMX2572<br/>VCO 3.75 GHz"]
        PLL -- "RFoutA 3.75 GHz" --> FAN["ADCLK944<br/>1:4 fanout"]
        PLL -- "RFoutB 117.1875 MHz<br/>delay 5 ps steps" --> RFB["LMK1D1204<br/>LVDS 1:4"]
        FAN --> FFA["NB7V52M<br/>flip-flop A"]
        FAN --> FFB["NB7V52M<br/>flip-flop B"]
        FFA --> CHA["balun, filter, tap,<br/>attenuator, pad"] --> OUTA["OUT A SMA"]
        FFB --> CHB["balun, filter, tap,<br/>attenuator, pad"] --> OUTB["OUT B SMA"]
        PPS["PPS IN SMA"] --> PB["buffer at VIO"]
        MCU["STM32G071 pMCU:<br/>SYZYGY DNA, PLL setup,<br/>3 heater loops, detectors"]
    end
    GTP0 -- "TX0" --> FFA
    GTP1 -- "TX1" --> FFB
    FFA -. "loopback" .-> RX0
    FFB -. "loopback" .-> RX1
    RFB -- "REFCLK" --> GTP0
    RFB -- "P2C_CLK" --> FAB
    PB -- "S_PPS" --> FAB
    MCU -- "I2C" --- B1
```

**Retime every bit on the pod.** The Brain-1's GTP sets each bit's timing and amplitude from its
own PLL, serializer and driver, on a Zynq die whose temperature and rails move with the
processor's load and the air. A CML D flip-flop on the pod, clocked at 3.75 GHz by a PLL locked
to the GPSDO, re-samples each bit in the middle of its eye. From the flip-flop on, the signal's
timing is the pod's clock and its amplitude the flip-flop's output stage. Nothing on the Brain-1
reaches the antenna except which bit comes next.

**Hold the parts that set the signal at one temperature.** Once the bits are retimed, what is
left to drift is on the pod: the reference input, the PLL's dividers and buffers, the fanout, the
flip-flops, the baluns, the filters, the attenuators and the detectors. They sit in one zone of
the board, cut off from the rest by milled slots, with three heater groups and four temperature
sensors on closed loops, held at the same set point in the lab and in flight (section 7).

**The pod supplies the transceiver's reference clock.** The Brain-1 has no transceiver
oscillator: the reference comes in on Port B's `REFCLK` pins from the pod (PRIOR_WORK.md). Here it
is the PLL's own second output, so the GTP's bit clock and the flip-flops' clock come from one
VCO, and a copy on `P2C_CLK` gives the Brain-1's fabric (which has no oscillator either) a clock
locked to the GPSDO.

**A software knob that centres each flip-flop on its eye.** The PLL's second output runs in its
SYSREF mode, a continuous clock with 200 delay steps of about 5 ps against the 3.75 GHz output.
Moving it moves the GTP's bits relative to the flip-flops' clock by the same time: 3.75 bits of
range in 5 ps steps (LMX2572 data sheet section 8.1.8). The GTP's own TX phase interpolator
(TXPIPPM, present on the GTPE2 per UG482; its step is unpublished) is a second knob.

**Self-test without hands.** Each lane's receiver is free (the outputs use TX only), so the pod
returns each flip-flop's output to its lane's receiver through a resistive tap. The Brain-1
compares what comes back with the pattern: errors mean the flip-flop is sampling near an edge.
Sweeping the delay finds both edges of the eye; the gateware parks in the middle at start-up and
watches the error count in flight. The same path proves the whole chain from the pattern RAM to
the flip-flop's output, every time the board starts.

## 3. Specifications (targets for rev A)

Calculated by `sim/budget.py` unless marked; "min" is the flip-flop's minimum output swing.

| | |
|---|---|
| Outputs | 2 x SMA jack, 50 ohm, AC-coupled |
| Band | 300-1500 MHz (designed pattern: 69.5 % of its power in band, 1921 lines 625 kHz apart) |
| Level in band at the jack | -15.8 dBm (typ), -18.3 dBm (min) with the attenuator at 0 dB and the 10 dB output pad; down to -47.5 dBm at 31.75 dB |
| Level steps | 0.25 dB (PE43711) |
| Output match | at least 20 dB better than the antenna's, from the 10 dB pad |
| Out-of-band | >= 50 dB below the band from 2.5 to 3.7 GHz and 4.3 to 5.7 GHz (what the ground's 4 GSPS sampling folds into the band); >= 15 dB more at GPS L1 than the pattern's own 23 dB notch (`sim/filters.py`, design targets) |
| Reference input | SMA, 10-200 MHz, sine or square, -5 to +13 dBm into 50 ohm (LTC6957 input range; to confirm). **2026-12-01:** 10-200 MHz, square, or sine +6 to +13 dBm (no squarer, RC3; +16 until 2026-12-29); in flight 125 MHz from the drone's LBE-1421 (docs/HARNESS.md); 10 MHz a lab reference |
| PPS input | SMA, 1.8-5 V logic, 1 kohm series, high impedance (50 ohm termination fitted by option) |
| Bit rate and clocks | 3.75 Gb/s; VCO 3.75 GHz = 30 x 125 MHz (the flight reference since 2026-12-01; 375 x 10 MHz from a lab reference); transceiver reference 117.1875 MHz (GTP PLL x16) |
| Sampling-phase knob | 200 x 5 ps (3.75 UI) |
| Eye margin | 43 ps each side of the flip-flop's 90 ps setup + hold, on the eye measured after 1 m of cable. On the board's own routed channel it is 32 ps each side: a 63 ps window, worst case on both lanes, 72 ps at best (`sim/serdes_eye.py` on RC2.1, build/s4/rc21/serdes_eye.json; settled by S5, 2026-12-01) |
| Regulated zone | set point 65 C; parts that set the signal within +-1.5 C of their lab temperature from 0 to about 38 C air, with the cover on (`sim/thermal.py`, an estimate) |
| Power | from the Brain-1's SYZYGY rails only: 5 V 1.81 A with 7.5 W of heater (0.31 A without), 3.3 V 1.45 A with group 1's 2.48 W of heater (RC3, `sim/budget.py`, 2026-12-09; RC2.1: 5 V 1.84 A, 3.3 V 0.72 A; rev A: 1.32 A with 5 W, 3.3 V 0.35 A) |
| Size | 50 mm wide (SYZYGY transceiver pod), about 95 mm long, 12 mm of it over the Brain-1 |

## 4. The clock

**Reference input.** REF IN (SMA) goes through a 50 ohm termination and a DC block into an
**LTC6957-2** (Analog Devices' low-jitter clock squarer: a sine or square reference in, LVDS out),
which drives the **LMX2572**'s OSCin. A squarer is there because a 10 MHz sine has slow edges and
the PLL's input buffer then adds noise inside its loop; the LBE-1421's square wave needs no help,
but a lab's sine-wave rubidium does. The LMX2572's phase-frequency detector runs at the reference
frequency up to its limit (the firmware chooses), so a 100 MHz reference lowers the in-band noise
by 20 dB against 10 MHz.

**Since 2026-12-01** (docs/review/DECISIONS.md; sim/PATH_MODEL.md 11.17.9): no squarer. The LTC6957-1 is DNP on RC3
and REF IN reaches OSCin through bypass links, and the drone's LBE-1421 runs at **125 MHz** (fPD 62.5 MHz, N 30: the
in-band floor 11 dB lower than the 10 MHz plan's, and no reference harmonic in L1). 10 MHz stays a lab reference
(firmware/README.md, the plan table).

**The PLL.** LMX2572 (TI, 3.2-6.4 GHz VCO): VCO at exactly 3.75 GHz, integer N (30 at the flight's 125 MHz, 375 at 10 MHz),
in SYNC mode (`VCO_PHASE_SYNC_EN`), which the data sheet describes as deterministic phase between
OSCin and RFout. Both outputs come straight from the VCO's divider chain:

| Output | Mode | Frequency | Goes to |
|---|---|---|---|
| RFoutA | VCO direct | 3.75 GHz | ADCLK944 1:4 LVPECL fanout: flip-flop A, flip-flop B, a monitor jack (DNP), one spare terminated |
| RFoutB | SYSREF, continuous, `SYSREF_DIV_PRE` = 2, `SYSREF_DIV` = 4 | 3750 / (4 x 2 x 4) = 117.1875 MHz, delay 0-200 x ~5 ps | LMK1D1204 1:4 LVDS buffer: `REFCLK` (the GTP), `P2C_CLK` (the fabric), a monitor jack (DNP) |

The GTP's PLL makes 1.875 GHz from 117.1875 MHz (x16: N1 = 4, N2 = 4) and serializes on both
edges: 3.75 Gb/s. Its reference input asks for 350-2000 mVppd, AC-coupled with 100 nF, 60-660 MHz
(DS187); the LMK1D1204's LVDS (about 350 mV each side, 700 mVppd) meets it.

**Fallback if SYSREF mode disappoints** (its continuous output and its noise are less documented
than the channel divider's): RFoutB from the channel divider, 3750 / 16 = 234.375 MHz or /32 =
117.1875 MHz, which the GTP also accepts, with the eye centred by the GTP's TXPIPPM instead. The
firmware chooses; no hardware changes.

**The SYZYGY rule that outputs stay off until VIO is good.** The spec covers clock and transceiver
outputs too. The LMK1D1204's enable is driven by the pMCU, which watches VIO through a divider on
an ADC pin and enables the buffer only when VIO is in the range the pod's DNA asks for.

## 5. The retiming flip-flops and the loopback

Each lane: Port B's TX pair (the GTP's CML, DC-coupled by the carrier, which the SYZYGY spec says
the pod must AC-couple) through 100 nF into an **NB7V52M** (onsemi, 10 GHz CML D flip-flop,
setup 40 ps max, hold 50 ps max, 0.2 ps rms added jitter). Its data input terminations (VTD) are
biased at 1.6 V; its clock comes AC-coupled from the ADCLK944.

**The outputs.** Each of Q and Q-bar has a 100 nH wire-wound choke to VCC (2.5 V) as its DC path,
and feeds through a DC block into the balun and, through 22 ohm, into the lane's receiver:

| | worst part (300 mV swing spec) | typical (400 mV) |
|---|---|---|
| node impedance per side (chip's 50 ohm, balun's 25, tap) | 13.5 ohm | 13.5 ohm |
| swing per side | 162 mVpp | 217 mVpp |
| into the balun | -2.8 dBm | -0.3 dBm |
| at the GTP receiver, after an estimated 1.5 dB of line | 190 mVppd (1.27 x its 150 minimum) | 254 mVppd |

The data sheet loads the outputs with 50 ohm to VCC instead; that halves the swing (2 dB less
power, and a loopback at 112 mVppd on the worst part). A choke is a DC path only: 100 nH is
188 ohm at 300 MHz and, above its self-resonance near 1.2 GHz, a fraction of a picofarad.

**Mute.** The flip-flop's asynchronous reset holds Q low. It is driven, through a gate, by a
`TX_EN` line from the FPGA (S-line, active high, pulled down on the pod) AND an enable from the
pMCU, so the outputs are silent with the Brain-1 off, configuring, or running another design,
and while the pod is warming up or unlocked (CLAUDE_PCB.md section 4, "A control whose idle must
be safe").

**The eye search.** At start-up (and on demand) the gateware, through the pMCU, steps the SYSREF
delay over its 200 steps, counts the loopback's errors at each, finds the two edges of the
error-free window and sets the delay at its middle. Expected: a window of about 0.66 UI less the
flip-flop's 90 ps, about 86 ps on the cable-measured eye (`sim/budget.py`, section 8), and 63 ps on RC2.1's routed channel
(`sim/serdes_eye.py`). In flight the error count is logged;
the window's edges drift with the Brain-1's temperature, and a re-centring moves only the GTP's
bits, never the output's timing.

## 6. The analog chain (each channel)

```
flip-flop -> balun -> high-pass + low-pass filter -> 470 ohm tap to the detector
          -> PE43711 0-31.75 dB -> 10 dB pi pad -> ESD diode -> SMA
```

| Block | Part | Why |
|---|---|---|
| Balun | MACOM **ETC1-1-13** (1:1 transmission-line transformer, 4.5-3000 MHz, 0.32 dB typ below 1 GHz) | rejects what the two outputs share (supply, crosstalk, rise/fall mismatch); genuine, 1,524 in stock at $0.61; Mini-Circuits' 1:2 TCM2-33X+ (269) is the alternative |
| Filter | 5th-order high-pass (about 250 MHz) and 7th-order elliptic low-pass, C0G (Murata GJM, +-0.05 pF) and wire-wound inductors (Murata LQW15AN, +-2 %) | section 6.1 |
| Detector tap | 220 ohm from the line into the detector's 50 ohm input: 14.6 dB down, 0.8 dB of loss (rev B, for the ADL5904's -30 dBm floor; rev A's 470 ohm gave 20.3 and 0.4 dB) | no stocked coupler reaches down to 300 MHz; a resistive tap is broadband and as stable as its resistors |
| Detector | rev B: Analog Devices **ADL5904** RMS detector, specified from 10 MHz, +-1 dB over -30 to +15 dBm (rev A: the LTC5582, 40 MHz-10 GHz) | sees -18 dBm (typ), in its range; the pMCU logs it |
| Attenuator | pSemi **PE43711** 0-31.75 dB in 0.25 dB steps, SPI | the level knob; powers up at a state set by its pins (maximum attenuation) |
| Output pad | 10 dB pi pad, thin-film 96.2 / 71.2 ohm | keeps the filter's load 50 ohm whatever the antenna does: the antenna's return loss improves by 20 dB as the filter sees it |
| ESD | 0.05 pF diode (PESD0402V05) at the jack | the pad's shunt resistor is also a DC path to ground |
| Gain block | DNP footprint for a Mini-Circuits PGA-103+ (bypassed by a 0 ohm), supplied from +3V3_RF through its choke (characterised at VD 3 V: 15.8 dB at 1 GHz, P1dB +18.7 dBm; the pod's 5 V is outside its 5 V column's 4.8-5.2 V) | Jason's "possibly amplification", for far-field flights |

### 6.1 The filter

From `sim/filters.py` (being written; the first pass with generic part models meets the masks
within 0.5 dB):

| | target |
|---|---|
| 320-1480 MHz | loss <= 1 dB, return loss >= 10 dB |
| L1 +-12 MHz | >= 15 dB down |
| 2.5-3.7 GHz, 4.3-5.7 GHz | >= 50 dB down |
| 6.5-8 GHz | >= 40 dB down |
| below 200 MHz | >= 20 dB down |

L2 and L5 are inside the band, so only the pattern's own notch (about 22 dB) protects them. At
full output with 40 dB between the transmit antenna and a GPS antenna, L2 would arrive 6 dB over
thermal noise; 16 dB of attenuation (or 60 dB of isolation) puts it 10 dB under. The filter has a
DNP footprint for an L2 trap for flights that need full power near a GPS antenna.

**Stability, not flatness.** The calibration divides out the filter's shape; what matters is
that the shape does not move. C0G capacitors (0 +-30 ppm/C) and wire-wound inductors, in the
regulated zone, held to +-1.5 C. The study adds a Monte Carlo over tolerances and a temperature
sweep.

## 7. The regulated zone

The case table, conclusion 2 and the warm-up below are rev A's (three groups, 5 W). Rev B's cases, cover,
heater layout and caps are in docs/THERMAL.md.

`sim/thermal.py` models the pod as a plate (copper and FR4 on a 0.5 mm grid), tied to the Brain-1
through the connector and the standoffs, losing heat to the air from both faces, with two milled
slots across the board and narrow bridges where lines must cross.

| Case | Heater needed | Parts that set the signal, against the lab |
|---|---|---|
| lab, still air, no cover (the calibration) | 2.0 W | 0 (reference) |
| flight, 0 C, propeller wash, **no cover** | 16.7 W | up to 10 C off: **not possible** |
| flight, 0 C, propeller wash, cover | 3.5 W | within +-1.5 C |
| flight, 40 C, cover | about 0 W | within +-1.8 C (at the edge of regulation) |

Three conclusions shape the board:

1. **A cover is part of the design.** Propeller wash cools the bare board beyond any heater the
   SYZYGY rails can feed. The cover (a printed shell over both faces of the pod, foam-lined) is
   fitted for the lab calibration too, so the calibration and the flight see the same board.
   Its drawing is part of this project (to be designed with the layout).
2. **Three heater groups, three loops** (rev A; rev B has four, below). One sensor in the middle lets the flip-flops near the
   cold end move 4 C. Heater groups along the cold slot, along the long edges and along the SMA
   slot, each with its own TMP117 (+-0.1 C) near the parts it protects, hold every critical part
   within +-1.5 C. A fourth TMP117 at the PLL is logged.
3. **The regulators stay outside the zone**, and the zone's own parts dissipate 2.6 W (RC3, `sim/budget.py`; RC2.1 2.7 W, with its squarer; rev A 1.9 W). On a hot
   day with the cover the parts alone nearly reach the set point; a set point of 65 C keeps
   regulation to about 38 C air. Every part is rated to 85 C ambient.

**The heaters** (rev B) are four groups, each five 2 ohm 2512 resistors in series, fed through a
BCP56 transistor in a linear current loop (an op-amp of a TLV9064 quad, a 1 ohm sense resistor, a PWM
from the pMCU filtered to DC). Linear, not switched: no heater edges near the RF, and the
transistor's heat lands in the zone too. Up to 2.0 W a group, and 7.5 W in all from the 5 V rail
(the firmware's cap); each group is limited in hardware by its sense resistor. Rev A planned three
groups, a MOSFET each, and 5 W. **RC3** (docs/review/DECISIONS.md, "The pod's RC3"; docs/THERMAL.md 12-15): five 1.5 ohm
2512s a group on groups 2-4 (2.5 W each from 5 V) and five 0.56 ohm on group 1 (2.48 W from J1's 3.3 V pin), each through a
BUK98150-55A MOSFET and a 0.5 ohm sense resistor, 9.98 W in all; a high-side switch on each heater feed, opened by
THERM_N and the arm line, so a shorted pass device is cut too.

**Warm-up** (rev A's estimate): about 11 J/K of board and parts against 5 W: a few minutes to the set point
(estimate; to measure).

## 8. Power

All from the Brain-1's Port B: 5 V (the Brain-1 rates it 2.5 A, shared with its USB 5 V) and
3.3 V (2 A). VIO only powers the S-line buffers.

| Rail | From | Regulator | Load |
|---|---|---|---|
| 3V3_PLL | 5 V (RC3: ahead of the PTC) | TPS7A9401 (0.46 uV rms, 1 A) | LMX2572 |
| 3V3_RF | 5 V (RC3: ahead of the PTC) | TPS7A9401 | LMK1D1204, four ADL5904, two PE43711; on RC3 also the two ADS112C04 converters and the two P28 tap switches (HD3SS3212); the LTC6957-1 is DNP on RC3 |
| 2V5_CML | 3.3 V | TPS7A9401 | ADCLK944, four NB7V52M (two transmit, two GNSS samplers) |
| 2V8_GNSS | 3.3 V | LP5907-2.8 | the eight BGA524N6 GNSS LNAs |
| 3V3 | 3.3 V direct, through a ferrite | | pMCU, TMP117s, TMP1075s, INA3221s, the ADS7128, four PE42540, the two RX muxes (HD3SS3212), LEDs (RC2.1: also the op-amps and the two tap switches) |
| VHEAT | 5 V, through a PTC | | RC3: heater groups 2-4 through the switch U516 (+5V_HEAT), and the heaters' op-amp; group 1 from J1's 3.3 V pin on its own net through the switch U517 (+3V3_HTR). RC2.1: the four heater groups (rev A planned three) |

The TPS7A9401 is one part number for all three (input limit about 6 V; SYZYGY's 5 V is +-10 %).
Totals (RC3, typical data-sheet currents, `sim/budget.py`, 2026-12-09): 5 V 0.31 A plus up to 1.5 A of heater; 3.3 V 1.45 A,
of which group 1's heater is 0.75 A (RC2.1: 5 V 0.34 A plus 1.5 A, 3.3 V 0.72 A).
Rev A's were 0.32 A plus 1 A, and 0.35 A. Rev B has no -3.3 V: the PE42540 switches need none, so the LM2776 went.

## 9. The pMCU

An **STM32G071CBU6** (Cortex-M0+, 48-pin QFN, $1.49, 1,686 in stock) does the SYZYGY DNA job the
spec gives an ATtiny44A, and everything else the pod needs:

- **SYZYGY DNA** on I2C1 (slave at the address its R_GA divider gives, 0x31 on the Brain-1's Port
  B): the firmware registers and the DNA EEPROM image as the DNA specification lays them out, so
  the Brain-1's SmartVIO controller sets VIO. Tested against Opal Kelly's own `smartvio`
  (brain-tools) on a simulated bus before the board is ordered.
- **The pod's registers** on the same I2C address, above the DNA space: PLL frequency plan,
  SYSREF delay, attenuators, mute, heater set point and loop gains, and a telemetry block
  (temperatures, detector levels, rails, lock, heater powers) the FPGA or Linux reads.
- **At power-up, with no help from the host**: program the PLL for the reference it finds, start
  the heater loops, keep the outputs muted and REFCLK off until VIO is good and the PLL locked.
- **SPI master** to the LMX2572 and both PE43711s; **I2C2 master** to the four TMP117s (and on RC3 the two ADS112C04s).
- **ADC**: R_GA, VIO, both detectors, every rail through dividers (CLAUDE_PCB.md section 9: "let
  the firmware read its own rails").
- **Programming**: SWD on a Tag-Connect TC2030 footprint, and the STM32's own I2C bootloader,
  which the Brain-1's Linux can reach on the SYZYGY bus (to check: the bootloader's I2C address
  against the DNA range).

## 10. The gateware (Brain-1)

From the bench design in `Quantum-FPGA/Brain-1_Jason`, cut down: two GTP lanes in raw mode at
3.75 Gb/s with the TX buffer bypassed, each playing a 6000-bit pattern (300 words of 20 bits)
from block RAM, loadable from Linux; each receiver checking the loopback against the pattern;
the PPS time-tagged on `S_PPS` (S6 on RC3, S13 on RC2.1) against `P2C_CLK`; `TX_EN`; the eye
search through the pMCU. The pattern pair for a dual-polarised antenna: two patterns whose lines
interleave (A on the even 625 kHz lines, B on the odd), so one receiver separates them by
frequency. Written and simulated before the order (CLAUDE_PCB.md section 9, "Firmware is part of
the design").

## 11. Layout plan

- **Stack-up**: JLC04161H-7628, 4 layers, 1.6 mm, ENIG. L1 parts and RF lines (grounded coplanar
  waveguide), L2 solid ground, L3 supplies and ground fill, L4 heaters, sensors' lines and ground
  fill. Ground, never a supply, under every RF line (CLAUDE_PCB.md section 14).
- **Outline**: 50 mm wide, the SYZYGY transceiver pod's two mounting holes 7.00 mm from the
  connector end at 6.09 and 43.91 mm, the QTH-020 on the bottom, centred between them, the pod
  12 mm over the Brain-1.
- **Floorplan** (x from the connector end): 0-22 mm the cold end (connector, pMCU, regulators,
  PPS buffer, LEDs); slot; 25-86 mm the regulated zone, the PLL and fanout down the middle and
  channel A and B along the two long edges; slot; the four SMAs on the far edge (OUT A, REF IN,
  PPS IN, OUT B).
- **Launches**: the edge SMA (BWSMA-KWE-Z001) with CostasLink's field-solved launch, re-solved for
  this board (CLAUDE_PCB.md section 14).
- **Shielding**: the two channels on opposite edges with the clocks between them, and a footprint
  for a shield frame over each channel.

## 12. Parts (rev A, JLCPCB stock on 2026-11-22)

From `docs/research/JLC_PARTS_SURVEY.md`; the parts table in `gen/parts.py` will be the single
source.

| Function | Part | LCSC | Stock | Each | Per board |
|---|---|---|---|---|---|
| SYZYGY TXR connector | Samtec QTH-020-01-F-D-DP-A-K-TR | C3654517 | 50 | $8.99 | 1 |
| PLL + VCO | TI LMX2572RHAR | C2665711 | 1,418 | $11.60 | 1 |
| 3.75 GHz fanout | ADI ADCLK944BCPZ-R7 | C514318 | 165 | $10.45 | 1 |
| Retiming flip-flop | onsemi NB7V52MMNHTBG | C603398 | **24** | $27.07 | 2 |
| Reference squarer | ADI LTC6957IMS-2 | C689886 | 222 | $25.01 | 1 |
| LVDS buffer | TI LMK1D1204RGTR | C2985730 | 801 | $5.28 | 1 |
| Balun | MACOM ETC1-1-13TR | C2834808 | 1,524 | $0.61 | 2 |
| RMS detector | ADI LTC5582IDD | C688692 | 283 | $14.56 | 2 |
| Step attenuator | pSemi PE43711B-Z | C470929 | 1,075 | $3.28 | 2 |
| LDO | TI TPS7A9401DSCR | C5220127 | 10,262 | $2.02 | 3 |
| pMCU | ST STM32G071CBU6 | C529343 | 1,686 | $1.49 | 1 |
| Temperature sensor | TI TMP117AIDRVR | C699536 | 6,594 | $1.34 | 4 |
| Heater op-amp | TI TLV9064IPWR | C779410 | 25,249 | $0.32 | 1 |
| SMA jack, edge | BWSMA-KWE-Z001 | C496551 | 127,724 | $0.41 | 4 |
| Filter inductors | Murata LQW15AN series, +-2 % | various | 10k-66k | ~$0.05 | ~14 |
| Filter capacitors | Murata GJM1555C series, +-0.05 pF | various | | ~$0.03 | ~14 |

**The supply risk is the flip-flop**: 24 in stock covers about five boards with JLCPCB's
attrition. The order should go in before it runs out; the fallback is consigning NB7V52MMNG from
Digi-Key. No other stocked flip-flop is fast enough (the survey swept all 830).

## 13. Cost

`python3 mfg/cost_estimate.py` (JLCPCB's live prices, CostasLink's calibrated cart fees; `build/COST_ESTIMATE.md`),
2026-11-22, for Jason's usual order of **5 boards, 2 assembled**:

| | low | high |
|---|---:|---:|
| bare boards (4 layers, an 80 x 123 mm T, 94 cm2) | $61 | $92 |
| assembly fees (two sides; 103 Extended codes; 1676 SMD pads and 20 through-hole joints a board) | $382 | $382 |
| parts (127 lines, attrition and minimum buys included) | $544 | $544 |
| duty (35 %) and shipping | $371 | $396 |
| **total** | **$1358** | **$1414** |

That was rev A's order, then $1358-1414. Rev B's RC3 is now **$1994-2139** (5 boards, 2 assembled; `build/COST_ESTIMATE.md`, RC3's netlist rc3_11 priced 2026-12-24 with the parts as ordered). Before it, RC2.1's build was $1851-1995 (2026-11-27, release candidate 2.1's BOM with U412 an ADS7128, the 47 ohm base resistors and R418 not yet priced; $1833-1977 on 2026-11-25, after round seven, six layers): a larger board (80 x 155.5 mm), the GNSS strip, five consigned lines and the shield cans; round seven's telemetry, test points, connectors and edge SMAs added about $131.

That is about $680-710 an assembled board, with the four bands' switches, the telemetry and the thin-film pad and
taps. It was $890-920 for the 50 mm, one-band pod first planned. Ordering with JLCPCB's impedance control on the
JLC04161H-7628 stack-up is recommended (sim/PARTS_STABILITY.md) and is not in these figures.

The parts are dominated by the four ADRF5040s ($14 each), the two NB7V52M flip-flops ($27 each; **24 in stock at JLCPCB**:
order soon or consign), the LTC6957-2 ($25), the LTC5582s ($15 each), the LMX2572 ($13) and the ADCLK944 ($12).  A second side's setup ($25) is
an estimate: J1 and the heaters are on the bottom.  One filter capacitor (47 pF +-1 %, C882562) could not cover JLCPCB's
minimum buy; `sim/filters.py` now takes only codes with 1000 or more in stock.

## 14. What is still open

- the filter's final values with the real parts' models, the Monte Carlo and temperature study;
- the launch study for this stack and connector;
- the cover's drawing;
- the schematic, the board, the pMCU firmware and the gateware;
- the release files and the cost estimate.

## 15. Future platform options (not pursued now)

- **An ECP5-5G board instead of the Brain-1 and SYZYGY** (2026-11-24, Prompt 22; docs/research/ECP5_TRANSCEIVERS.md).
  The LFE5UM5G-25 has the pod's two full-duplex lanes, to 5 Gb/s.
  - It would mean a revised ECP5-2ADC-2DAC: the 381 caBGA (the 256 has no SerDes), a 1.2 V core, and the SerDes
    rails.
  - The parts are a 40-week factory lead with none at JLCPCB, and the open toolchain is unproven at these rates.
    **2026-11-25 (Prompt 38): stock turned up.** Digi-Key has 90 of the LFE5UM5G-25F-8BG381C ($46.26) and Mouser 135
    of the 45F-8BG381C ($92.50), both in the 381 caBGA planned. The Versa evaluation board is not in stock (Mouser:
    2027). docs/research/ECP5_TRANSCEIVERS.md.
  - Jason: "given the 40 week lead time, let's press on with the Syzygy and Brain-1 version."
- **A faster line rate** (5 Gb/s on an ECP5-5G, up to 12.5 Gb/s on a Kria K26 GTH): what it would buy the four bands is
  in sim/line_rate_study.py (Prompt 23).
- **A Kria K26 board** (2026-11-24, Prompts 31-32; docs/research/KRIA_CARRIER.md).
  - **Rates:** the K26 commercial's GTH reaches 12.5 Gb/s; the industrial is capped at 10.3125.
  - **Cost:** about +$60-320 a flying unit at 5-6 Gb/s, where the pod's clock parts are unchanged.
  - **Against it:** production SOMs are at 26 weeks, the thermal layout must be redone, and routing would restart.
  - **If built:** a separate K26 carrier with a SYZYGY TXR-4 socket, so the pod stays as it is.
  - **Open:** whether CHORD, the first target, needs it at all, or only a low-pass on row D
    (sim/pattern_inst_rate.py).
- **Other FPGA modules compared** (2026-11-25, Prompt 34; docs/research/MODULES_COMPARED.md).
  - Stay on the Brain-1.
  - If a module ever replaces it: the Trenz TE0715-05-52I33-A. It is in stock, 26 g and 2-3 W, with GTP to 6.25 Gb/s
    (where the pod's clock parts still work) and an easy one-rail carrier.
  - The BeagleV-Fire ($149, Ubuntu, a SYZYGY TXR-4 socket) is a cheap experiment; it needs four pod and gateware changes.
