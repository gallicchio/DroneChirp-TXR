# DroneChirp-TXR bring-up: every measurement the budgets rest on

This is the one ordered list of the measurements the pod's budgets rest on, from bench work that needs no new board to
the checks before a flight. No board exists yet, so nothing here has been measured. The board to be built is release
candidate 3.1: RC3 of 2026-12-18 less one +5 V via that lay under a jack (2026-12-24; not ordered). In this file "RC3" means both. The steps
were written on RC2.1's netlist (2026-12-01), which will not be built, and rewritten for RC3 on 2026-12-24; "RC3's differences" below
collects what changed. Each numbered row is one step: what is measured, the state the board is in, where and with what, the pass
number and where it comes from, the budget that rests on it, and what to do if it fails.

## RC3's differences, step by step (the consistency audit, 2026-12-09)

RC3's netlist is build/rc3/frozen_hw_rc3_11 (995 parts); its decisions are [DECISIONS][DECISIONS], "The pod's RC3".
The pMCU firmware's default build (`make`) is RC3's since 2026-12-09; RC2.1's is `make POD_RC=2`.
- **ANT A and ANT B (J701, J801) give out about 3.2 V DC** whenever the pod has 3.3 V, parked or not, limited to 110-150 mA. RC2.1's
  GNSS inputs had no DC. Rule 6 below is RC3's: a DC block at the jack before anything else.
- **1.1 and 5.4, the lane match:** RC3's lanes are matched (0.3 ps, 2.7 ps at worst), RC2.1's were 45.2 ps apart. The rows give RC3's
  numbers.
- **2.1, parts not fitted:** 18, not nine (the list below).
- **2.6, 3.6a and 8.3, the 5 V current:** U404 and U405 take their 0.31 A ahead of F401 and of the shunt R497, so RAIL_MA[0] shows the
  heaters and 2 mA more. Heater group 1's 0.75 A comes from +3V3_SZG ahead of R498, so RAIL_MA[4] does not show it.
- **2.7, TP412:** about 2.505 V, sensed at the plane (R418 is 16.7 k, R481), not RC2.1's 2.546-2.614 V.
- **6.5, the chain's gain:** 59.1 dB, not 62.5: the on-board splitter is inside it.
- **2.2a, the heater strings:** drain to supply, 7.5 ohm on groups 2-4 (Q502-Q504 to +5V_HEAT) and 2.8 ohm on group 1
  (Q501 to +3V3_HTR), within 5 %. The pass devices are BUK98150-55A MOSFETs (drain on the tab). Measure from the tab to pin 2 of R522,
  R533 or R547, and of R511 for group 1. Never to TP408: unpowered, the switches U516 and U517 stand open between it and the strings.
- **3.6, each loop's current:** the sense resistors R505, R516, R527 and R541 are 0.5 ohm. HEATn_I reads 0-0.28 V on
  groups 2-4 (full scale 553 mA at a 3.3 V PWM) and 0-0.42 V on group 1 (831 mA); the firmware caps each group at its
  design current, 0.50 A on groups 2-4 and 0.75 A on group 1 (firmware/src/config.h POD_RC3). With the BUK98150-55A
  every group reaches its design current down to SYZYGY's 4.50 V and 3.135 V corners ([THERMAL][THERMAL] 15), so
  RC2.1's notes on a sagging supply are gone from step 3.6.
- **3.6a, Port B under full heat:** +5V_SZG about 1.81 A with groups 2-4 at 7.5 W; +3V3_SZG about 1.45 A with group 1
  at 2.48 W, against the 1.6 A ruled for that pin (`sim/budget.py`, 2026-12-09).
- **D403, the HEAT LED,** is lit whenever the heaters are armed, also with the heaters off (3.1, 3.4, 8.4; "The three LEDs" below).
- **3.12, the bootloader:** on RC3 the arm line holds every heater off while the pMCU is blank, in reset or in its
  bootloader (HEAT_ARM floats low, so THERM_N and both heater-feed switches stay off): no loop should turn on. Check
  RAIL_MA[0] stays at its heaters-off value.
- **4.1, the reference:** RC3 has no squarer (U101 DNP); J102 shows the reference itself at OSCin through the bypass
  link, not squared.
- **Phase 7, the tap test:** RC3's model gives 131-175 Hz as built and 54-92 Hz without the far-end lugs
  (docs/images/rc3/mech/modes_rc3.txt).
- **8.5, the transistors' tabs:** rewritten with RC3's places and currents. The model puts the four at most at 115.7 C steady and 141.1 C in
  the fault bound.
- **The set point:** RC3 flies at flight air + 55 C with no +5V-dependent offset ([CAMPAIGN][CAMPAIGN] 1).

## How to read this file

- **Why this file:** review finding A8: "One ordered list in BRINGUP.md, each step with its pass number"
  ([STRATEGY_A.md](review/STRATEGY_A.md), [DECISIONS.md](review/DECISIONS.md)). Written 2026-12-01 for Pod agent 8.
- **Each step's pass number,** with its source, is in its row. "An allocation: board 1 confirms it" marks a number
  set by budget, not derived; "No number set" marks the few steps still without one. "Pass numbers still to set",
  near the end, lists both.
- **References** such as J202, TP412 or R418 are parts on the board. Each one named here was checked against
  `hardware/checks/netlist.net` on 2026-12-01.
- **Steps are numbered inside their phase** (1.1, 1.2 ... 2.1 ...), so a phase can gain steps without renumbering.
  Four marked places wait for steps from Thermal agent T1, its helper, and Simulation agent S5.
- **The two older items are kept whole.** The precision rails at their loads is step 5.3 (the pod power helper,
  2026-11-27). Q501's tab temperature is step 8.5 (Pod fix agent 7, 2026-11-27).
- **The order** is the owner's rule (CLAUDE_PCB.md section 9, kept outside this repository): a current-limited supply
  and no cover first, then each rail, the programmer, the first firmware, the interfaces, and only then the signal
  paths. On RC2.1 the first supply is 3.3 V alone, for the reason at the top of phase 2.
- **Some steps need gateware that is not written yet:** the fold, the GNSS capture and the delay dither. Each such
  step says so. S_RX_SEL (S9; RC2.1's S2) and S_GNSS_EN (S7; RC2.1's S3) are driven from the Brain-1:
  IO_CTRL[16:17], `dctx.py rxsel` and `dctx.py gnss`, with the pod bitstream `gateware/bitstreams/dctx_3g75.bit`
  (Vivado 2024.1; version 3, 2026-12-26; since 2026-12-08 built for RC3's S-line pins, so it suits RC3, not RC2.1).
- **Short names for the sources** used in the tables:
  - the reviews: [review A][review A], [review B][review B], [DECISIONS][DECISIONS];
  - GNSS timing: [FRONTEND][FRONTEND], [GATEWARE][GATEWARE], [GPSDO_LESSONS][GPSDO_LESSONS], [ISOLATION][ISOLATION];
  - the board: [THERMAL][THERMAL], [CAMPAIGN][CAMPAIGN], [SIM_PLAN][SIM_PLAN], [INTERFACES][INTERFACES],
    [TELEMETRY][TELEMETRY], [HARNESS][HARNESS], [DETAILS][DETAILS], [LAYOUT][LAYOUT], [TO_FETCH][TO_FETCH],
    [PLAN][PLAN];
  - the models: [PATH_MODEL][PATH_MODEL], [consigned][consigned], [PARTS_STABILITY][PARTS_STABILITY],
    [LOW_BAND][LOW_BAND], [JACOBS][JACOBS];
  - code and release: [gateware][gateware], [firmware][firmware], [release notes][release notes],
    [PAIR_SKEW][PAIR_SKEW], [blockers][blockers].

[review A]: review/STRATEGY_A.md
[review B]: review/STRATEGY_B.md
[DECISIONS]: review/DECISIONS.md
[FRONTEND]: gnss_timing/FRONTEND.md
[GATEWARE]: gnss_timing/GATEWARE.md
[GPSDO_LESSONS]: gnss_timing/GPSDO_LESSONS.md
[ISOLATION]: gnss_timing/ISOLATION_MEASUREMENT.md
[THERMAL]: THERMAL.md
[CAMPAIGN]: CAMPAIGN.md
[SIM_PLAN]: SIMULATION_PLAN.md
[INTERFACES]: INTERFACES.md
[TELEMETRY]: TELEMETRY.md
[HARNESS]: HARNESS.md
[DETAILS]: DETAILS.md
[LAYOUT]: LAYOUT.md
[TO_FETCH]: TO_FETCH.md
[PLAN]: ../PLAN.md
[PATH_MODEL]: ../sim/PATH_MODEL.md
[consigned]: ../sim/consigned_parts/README.md
[PARTS_STABILITY]: ../sim/PARTS_STABILITY.md
[LOW_BAND]: ../sim/LOW_BAND.md
[JACOBS]: research/JACOBS_2026_REQUIREMENTS.md
[gateware]: ../gateware/README.md
[firmware]: ../firmware/README.md
[release notes]: ../mfg/release/RELEASE_NOTES.md
[PAIR_SKEW]: ../mfg/release/PAIR_SKEW.txt
[blockers]: ../mfg/release_blockers.md

## Before you start

**First power is 3.3 V alone, with the cover off** (phase 2). The heaters need 5 V, so nothing can heat before the firmware is in and has
been seen to work. RC3 also holds every heater off while the pMCU is blank, in reset or in its bootloader. Flashed is step 2.4; proven is
the 85 C cut-off read back armed and seen to act, steps 3.3 and 3.4.

### What is fitted, and what is not

- **Eighteen parts are drawn but not fitted** (marked DNP in the netlist; `mfg/release/excluded_from_assembly.csv`).
  Do not probe them or count on them:
  - U101, the squarer (an empty MSOP-12), with R124, R125 and R126; C218, C219, C318 and C319;
  - U205 and U305 (PGA-103+), and L201 and L301, the 100 nH chokes that would feed them;
  - R407, the 49.9 ohm termination at PPS IN. That input is therefore not terminated: it has 100 k to ground only
    ([HARNESS][HARNESS]);
  - C424, a 100 nF beside J406 that would stand under the TELEM plug;
  - R912, R913, R919 and R920, the 4.7 k pull-ups on the cable side of the two F9P I2C buffers. The F9P boards carry
    their own ([INTERFACES][INTERFACES] 1).
- **Fitted by hand after assembly:** the four GNSS shield cans SH701, SH702, SH801 and SH802, clipped on
  ([release notes][release notes]).
- **Not on the board at all:** a bypass of LNA4. The rescue for an oscillating GNSS chain is the pad's value and
  S_GNSS_EN (step 6.2).

### The boards P1 and P2, the parked state and the flight state

- **Name the first two boards P1 and P2** at first plug-in. Write the name on the board with a marker, and log it with
  every reading. `gateware/sw/podi2c.py`'s identify() (`dctx.py pod identify`) flashes the LOCK LED, D402, at 4 Hz for 10 s.
- **Parked** means transmit off, heaters off, both attenuators at maximum. In registers ([INTERFACES][INTERFACES] 3.2):
  - the gateware's TX_EN low and CONTROL[0] = 0;
  - CONTROL[1] = 0;
  - ATTEN_A = ATTEN_B = 127, which is 31.75 dB.
  - S_RX_SEL low (loopback) and S_GNSS_EN low (LNAs off) as well. Those are their pull-downs' states.
- **Flight state** means transmitting the pattern, row and attenuator setting to be flown, S_RX_SEL high (the samplers
  on the RX lanes), S_GNSS_EN high, the heaters on at the set point, the cover on, and on the bench the fan on the
  cover.
- **The three LEDs print only their designators.** What each shows ([firmware][firmware]; the netlist):
  - D402 is the LOCK LED: on when the PLL is locked, blinking while it tries;
  - **D403, printed HEAT, means "armed", not "heating".** It hangs from the arm line HEAT_ARM (R440; `NO_LED_HEAT` in
    `firmware/src/config.h`). It lights soon after boot, once the 85 C limits are read back in the TMP117s, and stays lit with the
    heaters off, on, and after a sensor has cut them off. **Dark means not armed:** no firmware, held in reset, in the bootloader, a
    sensor's limits not verified, or the stuck-loop trip. **No LED shows that the heaters are on:** read HEATER_MA and HEATER_MW
    (`dctx.py pod`). It does not blink. (RC2.1's showed the heaters' state; a fresh reader found that meaning still here, 2026-12-24.)
  - D404 is the TX LED: it shows the FPGA's TX_EN directly.
- **What shows "parked" today:** D404 off, and HEAT_STATE[7]; no LED shows that the heaters are off. HEAT_STATE[7] (0x7A) is set when the pMCU sees the board
  parked: TX_EN low, CONTROL[0] and [1] clear, both attenuators at 31.75 dB (`firmware/src/regs.h`). It cannot see
  S_RX_SEL and S_GNSS_EN.
- **The command is `dctx.py park`** (`gateware/sw/dctx.py`). It sets every bit named above and reads HEAT_STATE[7] back. Run it after
  every power-up or reset, and at the end of every step.
- **After a power-up** the outputs and the heaters are off and the attenuators at 31.75 dB: CONTROL's default is 0x0B04
  (`firmware/src/regs.h`), unless the stored flag CAL_HEAT_AUTO starts the heaters (0x0B06; step 2.6).
- **Every step starts from parked and ends parked,** so any cable may be changed between steps.

### Rules for every step

0. **Hot parts, for the person.** The heaters and their transistors are on the underside. With the heaters on they pass 70 C within
   minutes, cover on or off, and the transistors run at 100 C and more. The TX, clock and GNSS parts hold 65 C. Do not touch the board
   while the heaters are on, nor before every TEMP reads under 45 C. Stand it on spacers on something that does not burn, and do not
   leave it alone with the cover off and the heaters on.

1. **State with every reading.** Each step names the board's state: the band row, the attenuator setting, transmit on or
   off, loopback or sampler, heaters on or off. Read the state back and log it with the reading: STATUS, CONTROL,
   BAND_DRIVEN, ATTEN_A, ATTEN_B, SETPOINT, HEATER_MW[0..3], RAIL[0] and the gateware's TX_EN bit. S_RX_SEL and
   S_GNSS_EN have no read-back on the pod ([INTERFACES][INTERFACES] 3): log the gateware's own bits (`dctx.py rxsel`
   with no argument, or `dctx.py info`). GNSS_MA shows
   whether the LNAs are on.
2. **Outputs coming on.** A step that turns on the transmit outputs or the heaters says so in its first words
   (**TX ON**, **HEATERS ON**). Say it aloud at the bench before the command. Park at the step's end (`dctx.py park`).
3. **Believing a dip.** Take every swept response at more than one attenuator setting and on both channels. Measure the
   leak floor first (step 6.4: transmit on, GNSS inputs terminated). Believe a dip only if it follows a control in the
   path: the attenuator, the band switch, TX_EN or S_GNSS_EN.
4. **Power off before fitting or removing any MMCX lead** on a test-point jack.
5. **The test taps are read only.** Never drive one. Each 1 k pick-off reads 26.4 dB low into 50 ohm, and on the pod it
   is DC-coupled ([HARNESS][HARNESS]).
   - **J702 and J802 (SAMP 0, SAMP 1): any probe, a 50 ohm input included,** since C740 and C840 (100 pF) stand behind the 1 k. On RC2.1 a DC block or a
     1 Mohm probe only, never a 50 ohm input directly: it would draw DC from the 1.88 V bias and move the sampler's threshold.
   - Use a DC block on J102 and J103 too: their lines carry DC. J104 is AC-coupled on the board.
6. **The field jacks' limits** ([HARNESS][HARNESS]):
   - RF OUT A and B (J201, J301): no DC, at most +20 dBm into them;
   - REF IN (J101): 10-200 MHz, square, or sine +6 to +13 dBm; no DC supply on it. The LBE-1421's own 0-3.3 V square is allowed: about
     0.8 V on average into 50 ohm;
   - PPS IN (J402): 0 to +5 V;
   - **ANT A and B (J701, J801) are DC outputs: about 3.2 V, up to 150 mA, whenever the pod has 3.3 V,** parked and S_GNSS_EN low
     included (U750, U850: enabled by +3V3 itself), **and with the pod switched off too, whenever a powered F9P is on that side's UBLOX
     jack** (its antenna supply passes through U751 or U851). **With a receiver that feeds 5 V the jack goes to about 4 to 5 V, the pod on or
     off:** U751 / U851 are then switched off, but their body diode still conducts from UBLOX to ANT. The plan's F9P boards feed 3.2-3.3 V and
     change nothing. Never put an antenna rated for 3 V only on a side whose receiver feeds 5 V. **A DC block at the jack first, before any VNA, analyzer, source, amplifier or
     attenuator.** In band, under -45 dBm into them: attenuators after any VNA port. A bare 50 ohm load there takes 64 mA and 0.2 W: use a
     DC block and a load. Only an antenna made for 3 V, or the meter and resistors of step 6.16, goes on without a block;
   - UBLOX A and B (J703, J803): no DC comes out; an F9P's antenna bias comes in, 5 V at most. Cap them in 50 ohm when no
     F9P is on them: an open one costs the lane about 2 dB.
7. **The cover.** The zone regulates only with the cover on ([THERMAL][THERMAL] 7.1). most of the 28 test pads are under
   the cover ([review B][review B] 5), so pad readings are made with it off. The cover's ten capped ports reach the RF
   test points with it on.
8. **Calibrate only in the flight state** ([PATH_MODEL][PATH_MODEL] 10.4).
9. **A new bench source is an aggressor** until step 6.3 has passed for it.

### What to buy, and what plugs where

**The buy list:**
- MMCX plug to SMA leads for the ten MMCX jacks: J102, J103, J104, J202, J203, J302, J303, J404, J702, J802;
- SMA DC blocks, at least six: two stay on J701 and J801 (3 V DC on them), two for the test taps, two for J703 and J803 on an instrument;
- 50 ohm SMA loads for J701 and J801 (behind their DC blocks), for J703 and J803, and for J201 and J301 when they are not on an
  instrument, and one each on the leads of J202 and J302 for step 5.10a; one 100 ohm and one 10 ohm load of 0.5 W for step 6.16;
- 30-gauge wire to solder on TP408, TP409 and TP415 for steps 2.3 to 2.6, and a stand that holds the board by its edges;
- SMA attenuators, to hold a VNA under -45 dBm at J701 and J801 (behind the DC block);
- a Tag-Connect TC2030-CTX-NL cable and an ST-LINK V2 or V3, for J403 ([firmware][firmware], "Flashing"). Check the plug: the cable
  ends in the 10-pin 1.27 mm Cortex plug, and an ST-LINK V2 has the 20-pin 2.54 mm header, so a V2 needs an adapter; and the
  Tag-Connect retaining clip, or a hand has to hold the cable;
- type K thermocouples, 0.1 mm or finer: two for step 8.5 and one for F401 in step 8.3; a reader; Kapton tape; thermal
  paste;
- one 120 mm axial fan (120 x 38 mm, 150-190 CFM class) and a vane anemometer ([PATH_MODEL][PATH_MODEL] 10.4);
- an SMA cable 1 m long, the known delay of step 5.19;
- JST-GH 6 cables for J901 and J902 (F9P A, B) and J406 (TELEM) ([HARNESS][HARNESS]);
- a marker, for P1 and P2.

**The instruments:**
- two bench Brain-1s, and a breakout for their transceiver pairs such as the SZG-BRK-TXR ([FRONTEND][FRONTEND] 6);
- a fast oscilloscope. [DECISIONS][DECISIONS] A1 says only "a fast scope"; no bandwidth is set;
- a current-limited bench supply with a 3.3 V and a 5 V output, for first power;
- a multimeter with fine probes;
- the Leo Bodnar LBE-1421 GPSDO, set up as [HARNESS][HARNESS] says: OUT2 125 MHz into REF IN, OUT1 the PPS, normal
  power. It then has no 10 MHz output, so a 10 MHz reference for the VNA and the analyser, and the lab 10 MHz of step
  4.2, come from another GPSDO or the bench's own standard. A generator whose amplitude can be stepped;
- a VNA to 2 GHz or more, locked to that 10 MHz reference;
- a spectrum analyser to 12 GHz, and a power meter;
- a receiver that reads the comb line by line against REF IN (the ground RFSoC). A VNA's CW sweep cannot see the terms
  that depend on the pattern ([JACOBS][JACOBS] 5, H2 and P1);
- a GNSS antenna (the design case has 28 dB of gain), a splitter, a ZED-F9P on the splitter's other port, a bias tee
  (on the pod's RC3 from netlist revision 10 the splitter and the antenna's bias are on board: the antenna on ANT A or
  ANT B, the F9P on UBLOX A or UBLOX B, a 50 ohm cap on an unused UBLOX jack; no external splitter or bias tee);
- for step 6.16 (RC3 netlist revision 10): a DMM, 100 ohm and 10 ohm 0.5 W resistors on SMA plugs, an SMA short;
- an NB7V52M evaluation board and a 3.75 GHz generator (phase 1 only);
- a hot-air tool (step 3.4);
- the cover with its foam, gaskets and glands.

**Scripted instruments.** The lab's `lab-instrument-control` scripts drive Siglent scopes and generators, an HP 33120A
and an ADALM2000 (CLAUDE_PCB.md section 9). Each phase below says which of its steps can run unattended once cabled.

### What a meter reads at each test pad

Ground is TP415 or TP416. With 3.3 V alone (step 2.3) TP408, TP410 and TP411 read 0 V, and TP412 reads as parked.

| Pad | Net | Parked | Running | Source |
|---|---|---|---|---|
| TP408 | +5V, behind F401 | 4.35-5.5 V (4.5 V at J1, less F401 and R497 at full load; the firmware's limit is 4.3 V) | the same; it sags as the heaters draw (2 A holds down to 4.52 V) | [INTERFACES][INTERFACES] 3.6; [THERMAL][THERMAL] 10.2 |
| TP409 | +3V3 | 3.05-3.465 V (3.135 V at J1, less FB401 and R498 at full load; the firmware's limit is 3.02 V) | the same | [INTERFACES][INTERFACES] 3.6 |
| TP410 | +3V3_PLL | 3.257-3.342 V at the regulator; limits 3.135-3.465 V | the same | [SIM_PLAN][SIM_PLAN] 5, rule (b) |
| TP411 | +3V3_RF | 3.135-3.465 V | the same | [INTERFACES][INTERFACES] 3.6 |
| TP412 | +2V5_CML | **RC3: about 2.505 V,** sensed at the plane through R481 (RC2.1: 2.546-2.614 V at the regulator, less R496's drop); limits 2.375-2.625 V | the same; R496 takes 31 mV at the static 0.6 A | [SIM_PLAN][SIM_PLAN] 5, rule (b) |
| TP413 | +2V8_GNSS | 0 V (S_GNSS_EN low) | 2.7-2.9 V with S_GNSS_EN high | [INTERFACES][INTERFACES] 3.6 |
| R701, R801 (the pads towards U703, U803) | the GNSS amplifiers' outputs | 0 V | **0 V DC with S_GNSS_EN high.** The data sheet does not say that the output is blocked inside; the maker's application note AN420 implies it. A voltage here means that 95.3 ohm to ground loads the amplifier's bias | [review][REVIEW_PATHS] |
| TP414 | VIO | 0 V until SmartVIO sets it | 3.3 V: good inside 3.102-3.498 V; the Brain-1 makes 3.296 V | [firmware][firmware] |
| TP407 | PPS_3V3 | 0 V with nothing on J402 | 3.3 V pulses, one a second, with a GPSDO's PPS | [HARNESS][HARNESS] |
| TP403, TP404 | SNS_SCL, SNS_SDA | 3.3 V at rest (4.7 k pull-ups to +3V3) | bus traffic every 250 ms | [INTERFACES][INTERFACES] 3.3, 3.6 |
| TP405, TP406 | SPI_SCK, SPI_MOSI | low | no reading given | [firmware][firmware] |
| TP401, TP402 | the ADC's spare inputs AIN3, AIN4 | no reading given | no reading given | [INTERFACES][INTERFACES] 3.6 |

## Phase 1. Before any board exists: the bench Brain-1s, evaluation boards, the drone

Finding A8 notes that these were not run before layout. None needs the new board, so the State column gives the bench
set-up. Steps 1.1 and 1.2 can run unattended on a scriptable scope once cabled.

| Step | What is measured | State (read it back, log it) | Where, and with what | Pass number (source) | Budget that rests on it | If it fails |
|---|---|---|---|---|---|---|
| 1.1 | **The GTP's lane skew.** Lane 1's bits against lane 0's at 3.75 Gb/s raw, and how far that moves over resets and power cycles | No pod. A bench Brain-1 sending a raw pattern on both lanes | Port B's TX0 and TX1 pairs (SYZYGY pins 6/8 and 10/12, [INTERFACES][INTERFACES] 1) on the breakout; a fast oscilloscope, two matched cable pairs | **RC3: the two lanes within +-18 ps, modulo one bit (266.67 ps)** (its board is matched to 0.3 ps, 2.7 ps at worst: `mfg/release/PAIR_SKEW.txt`); on typical eyes anything within +-73 ps passes. The arithmetic is RC2.1's, with 0.3 ps in place of 45.2. RC2.1: lane 1 leading lane 0 by 27-63 ps, which leaves a shared window of 30 ps or more at the worst-case eye; on typical eyes anything from 118 ps early to 28 ps late passes. **Spread over resets and power cycles at most 10 ps peak to peak:** two delay steps, so one stored setting holds (an allocation: board 1 confirms it). Shared window = single-lane window (step 5.4) - abs(45.2 ps + the GTP's skew) - 15 ps, the ADCLK944's maximum output-to-output skew. 45.2 ps is the board's lane mismatch ([PAIR_SKEW][PAIR_SKEW]; [review A][review A] A1 had 33 ps). DS187 bounds the raw skew at 500 ps ([gateware][gateware] 9, item 2) (S5, 2026-12-01: `sim/serdes_eye.py` and `sim/pair_skew.py` on RC2.1) | The retiming eye: one SYSREF_DELAY serves both flip-flops ([review A][review A] A1; [THERMAL][THERMAL] 8.2, path P3) | A per-lane trim with the GTP's TX phase interpolator, by patching the generated core ([gateware][gateware] 9, item 2); or the lanes matched within 5 ps at RC3 ([DECISIONS][DECISIONS] A1) |
| 1.2 | **The GTP's transmit phase against die temperature** | The same; the Brain-1 warmed and cooled, its die temperature logged | The same set-up | **The eye's centre drifts at most 23 ps over a flight's die-temperature range** (about 0.4 ps/C over 60 C) with no re-centring; in general at most (shared window)/2 - 13 ps: half the expected shared window of 73 ps, less P3's 10.6 ps, less half a step. At the 30 ps minimum window the allowance is 2 ps, and the in-flight dither (step 10.4) is then required (S5, 2026-12-01; an allocation: board 1 confirms it, and gives the slope in ps/C). No budget held this term before ([review A][review A] A2). P3 gives the zone's parts 10.6 ps, a third of the +-32 ps eye as laid, and leaves the rest to the rails and the SerDes ([THERMAL][THERMAL] 8.2). The eye model gives 63 ps in all ([DETAILS][DETAILS], "Eyes") | The retiming eye through a flight ([GATEWARE][GATEWARE] 9, item 5) | Track the eye in flight: dither SYSREF_DELAY on command, with the fold's bit-exact check as the detector ([DECISIONS][DECISIONS] A2) |
| 1.3 | **One-bit GNSS through a GTP receiver:** 0.1-1 s of raw RX bits, processed offline; C/N0 against a ZED-F9P on the same antenna | A bench Brain-1 with its RX CDR held | An antenna, a splitter, the GPIO Labs L1 LNA and filter, 30-40 dB more gain, into an RX pair through the breakout | Satellites acquired. **C/N0 within 1-2 dB of the F9P's less 0.6 dB,** with the offline DDC's output at 8 bits (`onebit_ddc.py`, requant 8): the 0.6 dB is the sampler's one-bit loss, the thing under test. At the recorder's 2-bit format the prediction is 0.6 + 0.5 dB, reported but not the gate ([FRONTEND][FRONTEND] 6, phase 0; [GATEWARE][GATEWARE] 8; FG2, 2026-12-01) | The one-bit loss, 0.56 dB ([FRONTEND][FRONTEND] 2.5) | None named |
| 1.4 | **The NB7V52M as a comparator:** the one-bit gain of a weak CW tone against the noise sigma, 10-300 mV; its offset | An NB7V52M evaluation board clocked at 3.75 GHz | Its Q into a GTP receiver; a noise source and a CW generator | Sigma of 50 mV or more gives the theoretical gain ([FRONTEND][FRONTEND] 6, phase 1). The plan is 72 mV; an offset up to 0.3 sigma is harmless ([FRONTEND][FRONTEND] 2.4) | The sampler's level plan ([FRONTEND][FRONTEND] 2.3) | More level from the pad, up to about 150 mV sigma ([FRONTEND][FRONTEND] 6) |
| 1.5 | **The injection fold as a time measurement,** against a delay line | The same board, the injection network on a breadboard | A delay line with a known 2 ps step | Within 0.2 ps of the 2 ps step ([FRONTEND][FRONTEND] 6, phase 1). The model's scatter is 0.04-0.07 ps in 1 s ([FRONTEND][FRONTEND] 1.5) | The 0.1 ps term "TX flip-flop vs sampler aperture" ([FRONTEND][FRONTEND] 4.2) | Without the fold that term is the 3.8 ps bound ([FRONTEND][FRONTEND] 1.4) |
| 1.6 | **The LNA and SAW chain on evaluation boards:** S21, ripple, stability in a frame; the SAWs' phase against temperature | BGA524N6 and SAFFB1G56AC0F0A evaluation boards in a shield frame | A VNA; a hot plate or a chamber | Stability: no oscillation with the input terminated. SAW phase: **at most 1.4 ps/C for a lane's four SAWs** (4 x 10 ns x 35 ppm/C, [FRONTEND][FRONTEND] 2.8), the figure [THERMAL][THERMAL] 8.1 assumes and P2f's 3.42 ps worst on RC2.1 rests on ([THERMAL][THERMAL] 11). Above it, the part still passes if `sim/thermal_timing.py`, rerun with the measured figure, keeps P2f at or below 4.6 ps | P2f, 4.6 ps: the SAWs are its largest term ([THERMAL][THERMAL] 8.3) | The pad's value (step 6.2) |
| 1.7 | **Isolation on the drone,** transmit antenna to each GNSS antenna; the F9Ps' C/N0, jamming flags and RTK fix with a transmitter on in each band | The drone on a non-metallic stand, as flown. No pod needed | [ISOLATION][ISOLATION]: method A (the F9P itself), then method B (a VNA and a bias tee) | About 57 dB or more: a notch in the bit pattern is enough. 40-57 dB: longer patterns. Under about 40 dB: the L2/L5 ceramic notches ([ISOLATION][ISOLATION] 1.3; per band in its 1.2). [FRONTEND][FRONTEND] 3.1 assumes 32, 55 and 80 dB | The band plan in rows C and D ([FRONTEND][FRONTEND] 3.5) | Attenuate by 19-24 dB, or set the F9Ps to L1 only in C and D flights ([FRONTEND][FRONTEND] 3.5) |
| 1.8 | **The B8666 SAW's fine ripple:** S-parameters at 100 kHz steps or finer, at two temperatures | Sample parts on a fixture | A VNA; the fixture measured first with no part | In-band ripple at delays of 0.5-1 us: at most 0.002-0.004 dB ([JACOBS][JACOBS] 5, H3) | Row C for science at the 10^-4 level ([JACOBS][JACOBS] 3, row 5) | A row with no SAW in it ([JACOBS][JACOBS] 5, H3) |

## Phase 2. First power: 3.3 V alone, then the pMCU, then 5 V with the cover off

**Read this first. The heaters are 10 W on a small board, and their only cut-off is written by the firmware.**

- **What holds them off on a blank board.** The arm line HEAT_ARM (U407 pin 48) has a pull-down (R552), and it feeds the pull-up of THERM_N.
  While the pMCU is blank, in reset or in its bootloader, HEAT_ARM is low: THERM_N is low, every heater's gate is shut and the two feed
  switches (U516, U517) are open. The four set lines have 100 k pull-downs (R548-R551). None of this has been seen on a real board yet.
- **What the procedure adds.** The heater op-amp (U501) and the bias of both feed switches come from +5V. Without 5 V no heater can run,
  whatever the pMCU does. The pMCU (U407) and the four TMP117s (U505-U508) run from +3V3, so they can be flashed and checked first.
- **How hot it gets if something fails full on** (Thermal agent T1's plate model of RC2.1 at 8 W; RC3's heaters can give 9.98 W, so it is
  quicker and hotter; not a measurement; still air at 25 C): with the cover off a part passes 70 C at about 3 minutes and 85 C at about
  10; with the cover on it passes 85 C in under 4 minutes and would reach 139 C.
- **RC2.1 had no arm line** and would have turned heaters on by itself. It will not be built; its text is in git at the tag RC2.1.
- **The procedure** (the coordinator, 2026-12-01) is steps 2.3 to 2.6: 3.3 V alone; flash the pMCU; let the firmware run
  once; power down, then 5 V and 3.3 V together with the cover off.
- **The rules:**
  - **Never put a board whose pMCU is blank on a Brain-1.**
  - **Never apply 5 V under the cover to a board whose pMCU is blank, in reset or halted.**
  - **Do not halt the pMCU in the debugger with 5 V present and the heaters on.** The firmware stops its watchdog while a debugger halts it
    (`hw_stm32.c`), and the PWM pins keep their last state. Holding NRST low is safe: the arm line falls. With the cover off the 85 C cut-off may act late or never.

| Step | What is measured | State (read it back, log it) | Where, and with what | Pass number (source) | Budget that rests on it | If it fails |
|---|---|---|---|---|---|---|
| 2.1 | **Look before power:** the parts JLCPCB placed with no land drawing of its own, the hand-fitted cans, the 17 unfitted sites | Bare board, no power | A microscope; [release notes][release notes] and `mfg/release/PLACEMENT_CHECKS.txt`. J1; the can clips SH711-SH716, SH721-SH726, SH811-SH816, SH821-SH826; U206, U207, U306, U307; U201, U301, U710, U810; the cans SH701, SH702, SH801, SH802 | No number: each part on its pads and the right way round; the 17 DNP sites empty | Every later step | Rework before power |
| 2.2 | **Buzz test of J1,** before its first mating with a Brain-1: each supply pin against ground, for shorts | Bare board, no power | A multimeter. J1 pin 2 (5 V; the same net as F401's J1 side), pin 40 (3.3 V; the same net as FB401's J1 side) and pin 39 (VIO; also TP414), each against TP415 or TP416. Then the rail pads TP408-TP413 | No short: **stop and look under about 100 ohm on any of them,** the rail pads included (an allocation: board 1 sets it). An unpowered board's supplies end in silicon and large capacitors, which read far more once charged; a 10 ohm solder bridge would still pass a limit taken from the running current (5 V 15 ohm, 3.3 V 4.6 ohm: `build/budget.json`). Record each pin's reading once the capacitors have charged; later boards within a factor of 2 of board 1's (an allocation: board 1 confirms it) | The Brain-1's supplies: 5 V 2.5 A shared with its USB, 3.3 V 2 A ([INTERFACES][INTERFACES] 1) | Do not mate. Find the short |
| 2.2a | **Each heater string's resistance,** unpowered, before first power | Bare board, no power | A multimeter, its leads nulled first. From each pass device's drain, its tab (the BUK98150-55A MOSFETs Q501-Q504: pin 2, the SOT-223's tab), to its string's supply end: pin 2 of R511, R522, R533 or R547. **Never to TP408 or TP409:** the switches U516 and U517 are open without power. The strings (`hardware/checks/netlist.net`): Q501 and R507-R511; Q502 and R518-R522; Q503 and R529-R533; Q504 and R543-R547 | **Q502, Q503, Q504 (groups 2-4, to +5V_HEAT): 7.5 ohm, 7.1-7.9. Q501 (group 1, to +3V3_HTR): 2.8 ohm, 2.66-2.94** (five of 1.5 ohm and five of 0.56 ohm; a 4-wire reading, or a meter with its leads nulled). The 0.5 ohm sense sits on the other side of the pass device, source to ground, so it is not in this reading | It catches a bridge from the supply to a collector, which no firmware check and no THERM_N can see in operation | Under the range: part of the string or the drain is bridged to the supply. Over it: an open resistor or joint. Do not power until it is found |
| 2.3 | **3.3 V alone, 5 V absent.** The first power | The board on the bench, not on a Brain-1. The cover off. Nothing on J1 or on the RF jacks | **Solder three short wires first,** to TP409 (+3V3), TP408 (+5V) and TP415 (ground): bare 1 mm pads on the front, TP408 and TP409 6 mm apart, TP415 some 93 mm away. A clip that slips there puts 5 V on 3.3 V. Then a bench supply at 3.3 V, its limit at 1.0 A, on TP409's wire, ground on TP415's; the supply's own current reading; a multimeter on TP412 | The current: **at most 0.90 A; expect up to 0.68 A; record it.** The 3.3 V rail takes 0.72 A in normal running (`build/budget.json`), and with 5 V absent it will be less: 0.68 A is U406's side (0.614 A of +2V5_CML and 31 mA of its own) and +3V3's 20-38 mA, with U901 off. Later boards within +-10 % of board 1's (an allocation: board 1 confirms it). TP412 reads as in the pad table: U406 makes +2V5_CML from +3V3. TP408, TP410 and TP411 read 0 V. The heaters cannot run: their op-amp (U501) and both feed switches (U516, U517) work from +5V, and a blank pMCU leaves the arm line low. D403 is dark until step 2.4's firmware has run | The 3.3 V budget; the procedure above | At the limit: power off and find the rail |
| 2.4 | **Flash the pMCU** | As 2.3: 3.3 V alone | J403 with the Tag-Connect TC2030-CTX-NL cable and the ST-LINK; `make flash` ([firmware][firmware], "Flashing"). J403: pin 1 +3V3, 2 SWDIO, 3 NRST, 4 SWCLK, 5 GND | Program and verify succeed | Every later step | Do not apply 5 V. None named |
| 2.5 | **Let the firmware run once.** At boot it writes the TMP117s' limits to their EEPROMs (`firmware/src/tmp117.c`) | As 2.3, the debugger let go | TMP117_EEPROM holds the outcome for each sensor (`firmware/src/app.c`). **Read it over SWD, no Brain-1 needed,** with `firmware/tools/swd_regs.py`: 3.3 V alone; the ST-LINK V2 or V3 on J403 through the TC2030-CTX-NL cable (pin 1 +3V3, 2 SWDIO, 3 NRST, 4 SWCLK, 5 GND); openocd 0.12 and arm-none-eabi-nm on the PC. `make` (or `make POD_RC=3`) builds the ELF, and it must be the ELF that was flashed: the register image's RAM address moves between builds. `tools/swd_regs.py TMP117_EEPROM STATUS FAULTS HEAT_STATE CONTROL` prints those registers decoded (with no names, every register); `--watch 1` repeats every second; `--save regs.bin` keeps the image, and `--load regs.bin` decodes it later with no probe. It reads regs.c's 256-byte register image by its ELF symbol through openocd's `mdb`, without halting or resetting, so the firmware, the watchdog and the heater loops keep running. After an ST-LINK has attached, the chip ignores BOOT0 until the next power-on (RM0444 2.5) | Each sensor reads 1 (already right) or 2 (programmed and verified) ([INTERFACES][INTERFACES] 3.6): **swd_regs.py's TMP117_EEPROM line ends "-> the 85 C cut-off is in every sensor".** Anything else prints "TREAT THE CUT-OFF AS NOT ARMED", and is a fail. Until that is read, treat the cut-off as not armed | The 85 C cut-off ([INTERFACES][INTERFACES] 3.5) | Do not fit the cover. **Normal on 3.3 V alone, not a fault** (from the code, not yet seen on a board): STATUS[6], "rail out of range" (no +5V); STATUS[14] with SENS_FAULTS[4] and [5] (U416 and U417 are on +3V3_RF, which needs 5 V); FAULTS[8], "no valid R_GA" (no carrier) |
| 2.6 | **Power down. Then 5 V and 3.3 V together: the current of both supplies.** The firmware powers up with **the heaters off until commanded.** The registers: CONTROL (0x08) reads 0x0B04 after power-up, bit 1, HEATERS_ON, clear; CONTROL = 0x0B06 (`dctx.py pod heaters on`) starts the heaters. The autostart flag is CAL_HEAT_AUTO at 0xA2 (16 bits, little-endian): 0x0001 starts the heaters at every power-up, and any other value, an erased 0xFFFF included, leaves them off. Store it only once the board is proven (`dctx.py pod autostart on`, or 0x0001 to 0xA2 and then CONTROL = 0x8B06, whose bit 15 is CAL_SAVE). HEAT_STATE (0x7A): [0] ARMED; [1] AUTOSTART; [2] a loop at its floor or limit for 10 s; [3] ready to map, [9:8] its grade (1 = 1e-3, 2 = 3e-4, 3 = 1e-4); [4] the set point more than 0.10 C from the calibration's; [5] no calibration set point stored; [6] not armed (a TMP117's limits unverified); [7] parked; [15:12] the stuck-loop trip, by group (step 3.6). SETPOINT (0x14) takes 2500-7000 (25.00-70.00 C), default 6500, accepted only with CONTROL[0] clear. CAL_SETPOINT (0xA4) is the set point used at power-up; CAL_AT_SETPOINT (0xA6) is the one the calibration was taken at | The cover still off. Heaters off (the default). From bench supplies, not on a Brain-1 | 3.3 V at TP409 as in 2.3 (limit 1.0 A), and 5 V at TP408 (**limit 0.5 A for this step**), ground at TP415. TP408 is +5V behind the fuse F401 and the 20 mohm shunt R497, so a supply there is not fused, and the 0.31 A of U404 and U405, which hang ahead of F401, flows backwards through R497: RAIL_MA[0] reads about -310 mA. Read **both supplies' own meters.** Never feed TP408 or TP409 with the pod on a Brain-1. D403 (HEAT) comes on when the heaters are armed; that is not heating | **5 V about 0.31 A, 3.3 V about 0.70 A** (`build/budget.json`: the board with no heater). **A stuck heater shows on one of the two:** groups 2 to 4 add 0.55 A or more each on 5 V, group 1 adds 0.8 A or more on 3.3 V, and that supply then sits at its limit. **If either does, power down at once** | The power budget ([THERMAL][THERMAL] 10.2) | Above 0.34 A on 5 V or 0.80 A on 3.3 V with the heaters commanded off: a set line is not being driven low, or the wrong firmware is on the chip. Power down |
| 2.7 | **Each rail at its pad** | As 2.6, parked where that is possible | A multimeter on TP408-TP414 against TP415 or TP416. A scope on TP408 and TP410 for the rise | The pad table above. +3V3_PLL and +3V3_RF are up within 250 ms of +5V ([firmware][firmware], "What only the board can show") | Rule (b): each load inside its supply range at the regulators' corners ([SIM_PLAN][SIM_PLAN] 5) | +2V5_CML is set by R418 (16.7 k for 2.505 V). **At the end: power off, wait for the rails to fall, unsolder the three wires from TP408, TP409 and TP415, look for solder left between the pads, and repeat step 2.2.** On a Brain-1 they would be live ends of its supplies |

## Phase 3. The interfaces, the pMCU and its telemetry

This is the board's first mating with a Brain-1. Its pMCU has been flashed (step 2.4): never mate a blank one. Steps 3.8
to 3.11 are the code no simulator runs ([firmware][firmware], "What only the board can show"); each has its day-one
check here. Steps 3.2, 3.3, 3.8, 3.10 and 3.11 can run unattended.

| Step | What is measured | State (read it back, log it) | Where, and with what | Pass number (source) | Budget that rests on it | If it fails |
|---|---|---|---|---|---|---|
| 3.1 | **The pod on the SYZYGY bus, and the FPGA loaded.** The heaters stay off at power-up (step 2.6) | The three soldered wires are off (step 2.7). On the Brain-1's Port B, the cover off. Then parked | First `smartvio -j /dev/i2c-1`, then `dctx.py pod` (I2C only, it needs no FPGA design); a multimeter on TP414. **Then load the FPGA:** gateware/README.md section 6 has the commands (`cat dctx_3g75.bit > /dev/xdevcfg`, `dctx.py info`, `dctx.py start`). `dctx.py park` ends every step from here on and stops with "the FPGA is not configured" until this is done; before it, `dctx.py pod park-pod` parks the pod's own half. The other commands: `dctx.py pod heaters on` and `off`, `pod setpoint 65`, `pod atten both 0`, `pod identify`, `pod fire-watchdog` | SmartVIO lists the pod on Port B and sets VIO2 to 3.3 V. The pMCU answers at 0x31. ID reads 0x44434852 ([gateware][gateware] 6; [INTERFACES][INTERFACES] 3.1, 3.2). Before any write: CONTROL (0x08) reads 0x0B04 (HEATERS_ON, bit 1, clear) and HEAT_STATE (0x7A) reads ARMED 1, AUTOSTART 0. **D403 (HEAT) is lit: armed, not heating;** HEATER_MA reads 0. After `dctx.py park`: "parked: yes" | Every reading taken over I2C. "The I2C protocol against the real pMCU firmware" is not verified ([gateware][gateware] 8) | None named |
| 3.2 | **Every telemetry chip answers** | Parked | `dctx.py pod` | FAULTS and SENS_FAULTS read 0; nothing prints "no reading". SENS_INFO names the ADS7128 ([INTERFACES][INTERFACES] 3.6). The chips: U410, U411, U412, U413, U414, U416, U417, U505-U508, U510-U515 | The in-flight log ([FRONTEND][FRONTEND] I10) | None named |
| 3.3 | **The thermal cut-off is armed,** read again over I2C (step 2.5 reads it over SWD) | Parked | `dctx.py pod`, the line "cut-off" (TMP117_EEPROM); D403 lit | The line ends "the 85 C cut-off is in every sensor". Each of the four sensors reads 1 (already right) or 2 (programmed and verified): limit 85 C, release 80 C ([INTERFACES][INTERFACES] 3.5, 3.6) | The 85 C limit on the zone's parts | Keep the heaters parked and the cover off until it reads right |
| 3.4 | **The cut-off acts.** **HEATERS ON** | The cover off, heaters on (HEATER_MAX_MW may be lowered), transmit off. Park at the end | A hot-air tool on one TMP117 at a time (U505-U508); HEATER_MA[0..3] and STATUS[12] (`dctx.py pod`, repeated). Mind the hands: the underside is hot (rule 0) | Above 85 C THERM_N goes low, STATUS[12] sets and all four heater currents fall to 0. It releases below 80 C ([firmware][firmware], "What only the board can show"; [INTERFACES][INTERFACES] 3.5). **D403 stays lit throughout:** it shows the arm line, not the cut-off | The same | Do not fit the cover |
| 3.5 | **Readings against a meter** | Parked | A multimeter on TP408-TP414; RAIL[0..5]; the ten thermometers with the board cold (U505-U508, U510-U515) | **RAIL[0..4] within +-(0.25 % + 8 mV) of the meter at the same node,** after the copper drop that board 1 records: U410 and U411 read at the shunts, so a rail reads above its loads by that drop (step 5.3). 0.25 % and 8 mV are the INA3221's bus gain error and LSB (`datasheets/txt/ina3221.txt` lines 10-11, 272-278). **Cold, at the first reading after a soak: each TMP117 within 0.15 C of the four's mean, each TMP1075 within 1.1 C of it.** TMP117 +-0.1 C (`tmp117.txt` line 9); TMP1075 +-1 C max (`tmp1075.txt` line 149) ([DETAILS][DETAILS]; [INTERFACES][INTERFACES] 3.6). RAIL[5], U413 and U414: record | Every telemetry reading in this file | CAL holds the sensors' offsets ([INTERFACES][INTERFACES] 3.2) |
| 3.6 | **Each heater loop's current.** **HEATERS ON** | The cover off, heaters on, transmit off. Park at the end | HEATER_MA[0..3], FAULTS[4-7]. A scope across each 0.5 ohm sense resistor: R505 (group 1, 0-0.42 V), R516, R527, R541 (groups 2-4, 0-0.28 V) | **At full command: 0.75 A on group 1 and 0.50 A on groups 2-4,** the firmware's caps (`HEATER_GROUP_MAX_MA_K`; the PWM's full scale is 831 and 553 mA). FAULTS[4-7] clear: each current follows its command. No overshoot or ringing on a small step: the SPICE run shows none ([THERMAL][THERMAL] 11, 15). Every group reaches its current down to 4.50 V and 3.135 V at the connector (the model). Record RAIL[0] with all four loops at full command. **With a loop commanded, the stuck-loop trip stays clear:** HEAT_STATE[15:12] reads 0 and STATUS[11] is clear. The trip fires when a group runs more than 50 mA over its command, or more than 25 mA over its design current, for 2 s; the arm line then falls (**D403 goes dark**), every PWM is zero, latched until a reset, and HEAT_STATE names the group | The 9.98 W heater budget. An oscillating loop would be a spur source in the zone ([review A][review A] 4) | A stuck-loop trip: the group that HEAT_STATE[15:12] names is the fault; a reset clears the latch. Otherwise none named |
| 3.6a | **Port B's 5 V at the pod's own pin, under the heaters' full draw.** **HEATERS ON** | On a Brain-1, the cover on or off. Heaters on at their full cap (groups 2-4 at 7.5 W: about 1.81 A from 5 V on RC3, 1.84 A on RC2.1), transmit off. Park at the end | A multimeter, Kelvin-style: the + lead on F401's J1-side pad (+5V_SZG, the net of J1 pin 2), the - lead on TP415 or TP416; RAIL_MA[0] to confirm the draw (**RC3: about 1.50 A there,** the pin carries 0.31 A more); the same reading on FB401's J1-side pad (+3V3_SZG, J1 pin 40). Read: (1) +5V_SZG at 1.81 +-0.05 A, held 60 s, noting the Brain-1's supply (USB or barrel) and the air temperature; (2) +5V_SZG with the heaters off; (3) +3V3_SZG at full heat | **+5V_SZG at least 4.50 V at 1.81 A** (SYZYGY 1.1.1's -10 %); **+3V3_SZG at least 3.135 V** (its -5 %). Record both values in any case: the measured 5 V replaces SYZYGY's 4.50 V floor in the heater study, rerun with `sim/spice/heater_headroom.py --set pod_v5=<V>` (and pod_v33) ([PATH_MODEL][PATH_MODEL] 11.17.1; Simulation agent S6, 2026-12-01) | The heater groups' power at the cold end; step 3.6's full scale | Under 4.50 V: report the value and the drop from heaters off to on; the groups' power at the cold end then falls further ([PATH_MODEL][PATH_MODEL] 11.17.1). For RC3, whose one 3.3 V group is fed from J1 pin 40, the same step reads +3V3_SZG at about 1.45 A (`sim/budget.py`, 2026-12-09) |
| 3.7 | **The outputs stay silent until told** | Parked; then the same with the FPGA not configured | A multimeter across R405, the 1 k pull-down on S_TX_EN; D404 (the TX LED); a spectrum analyser on J201 and J301 | S_TX_EN at most 0.33 V against the FPGA's configuration pull-ups ([INTERFACES][INTERFACES] 1, S4 on RC3, S0 on RC2.1). D404 dark. Nothing at the jacks | "A control whose idle must be safe" ([PLAN][PLAN] 5) | None named |
| 3.8 | **Start-up and clocks** | Parked, from a fresh power-up | `dctx.py pod`; a watch | The pod is back at 0x31 with its ID. RESET_CAUSE reads 1 (power). UPTIME_S counts one a second: **3573-3618 counts over 3600 s at the bench, and within +-1 % over 0-85 C.** It counts SysTick on HSI16 (`firmware/src/target/hw_stm32.c` line 470): 15.88-16.08 MHz at 30 C, +-1 % over 0-85 C (`datasheets/txt/stm32g071cb.txt` lines 4234, 4236) | The STM32's clocks, GPIO modes, ADC and timers have never run ([firmware][firmware]) | None named |
| 3.9 | **The watchdog (500 ms), and three power cycles in a row** | Parked after each power-up | RESET_CAUSE after each; `gateware/sw/podi2c.py` fire_watchdog() | Each time the pod returns to the bus with its outputs off and RESET_CAUSE 1. A watchdog reset reads 4. Fire it on purpose with `gateware/sw/podi2c.py`'s fire_watchdog() (BOOT_KEY 0x0D06): the pMCU makes the outputs and heaters safe, stops kicking the watchdog and resets 500 ms later, back with RESET_CAUSE 4 | The pod recovering by itself in flight | None named |
| 3.10 | **Flash writes** | Parked | CONTROL[15] saves CAL; then a fresh power-up; FAULTS[9] | CAL reads back the same after the power-up. FAULTS[9] (CAL invalid at boot) is clear. The save stalls the CPU about 22 ms and stretches SCL that long: the Brain-1's read must survive it ([firmware][firmware]) | The per-board calibration | None named |
| 3.11 | **The I2C slave's timing against the Brain-1** | Parked | `dctx.py pod`, repeated; BAD_WRITES | Every read succeeds, with a repeated start and with a stop ([gateware][gateware] 10, item 4). BAD_WRITES stays 0. **10^4 reads with a repeated start and 10^4 with a stop, none failed** (an allocation: board 1 confirms it): by the rule of three, under 3 x 10^-4 failures a read at 95 % confidence | SmartVIO and every register access | None named |
| 3.12 | **The bootloader over I2C,** for updates with no SWD. The arm line should keep every heater off in the bootloader; this step is where that is seen first | The cover off. The cut-off armed (step 3.3). Parked; then BOOT_KEY = 0xB007. Keep it short, and park after the restart | `i2cdetect -y -r 1`; `stm32flash` ([firmware][firmware], "Flashing"); RAIL_MA[0] before and after; D403, which goes dark in the bootloader | The bootloader answers at 0x51, and nothing else on the bus does (AN2606 Rev 71, Table 108: target address 0b1010001x, `datasheets/txt/an2606_rev71_stm32_bootloader.txt` line 13905). The bootloader does not stall with the detectors on PA2 and PA3, and leaves ALERT_N (PA6) alone ([firmware][firmware]; [INTERFACES][INTERFACES] 3.3). RAIL_MA[0] stays at its heaters-off value (about 2 mA): if not, power off | Firmware updates in the field | Flash through J403 |

**Note to step 3.6.** RC2.1's tables for a sagging +5V and its supply-dependent set point are gone from here (git, tag RC2.1): RC3's groups
reach their design current down to the supplies' low corners, and the set point is flight air + 55 C ([CAMPAIGN][CAMPAIGN] 1). RAIL[0] under
full heat is still worth recording.

## Phase 4. Clocks and the PLL

The reference goes in first: with nothing on J101 the squarer chatters and the PLL cannot lock
([GPSDO_LESSONS][GPSDO_LESSONS] 3). The flight reference is 125 MHz, the drone's LBE-1421 ([HARNESS][HARNESS]); the
pMCU tries 125 MHz at power-up, then 10 MHz, and takes 25, 50 or 100 MHz from a write to REF_HZ (0x0A) or a stored
CAL_REF_MHZ (0xAA, in MHz, then CONTROL[15]) (`firmware/src/config.h`). On RC2.1 the LTC6957-1 (U101) is fitted, with
no bypass links, so RC2.1 runs at 125 MHz through the squarer. RC3 has no squarer to chatter: U101 is DNP there, and
REF IN reaches OSCin through its bypass links ([PATH_MODEL][PATH_MODEL] 11.17.9). Every step here is parked, with the
cover off. Steps 4.2, 4.3 and 4.7 can run unattended.

| Step | What is measured | State (read it back, log it) | Where, and with what | Pass number (source) | Budget that rests on it | If it fails |
|---|---|---|---|---|---|---|
| 4.1 | **The reference at the squarer** | Parked; 125 MHz on J101 from the LBE-1421 (a square; or a sine of +6 to +13 dBm), no DC | J102 with an MMCX lead and a DC block, a scope. On RC2.1 J102 is REF SQ, the squarer's OUT1+ through R136 ([HARNESS][HARNESS]; the netlist); on RC3 it shows REF IN's bypass node; DET_REF_CDBM; STATUS[1] | The reference is present. DET_REF lies inside -30 to +15 dBm and SENS_ALARM[1] is clear ([INTERFACES][INTERFACES] 3.6). **RC3: DET_REF_CDBM = REF IN's level - 28.9 dB, +-2 dB: -22.9 to -12.9 dBm over +6 to +16 dBm at J101, about -18 dBm on the LBE-1421's +11 dBm.** Traced on 2026-12-24: the pad (R101 150, R102 37.4, R103 37.4 ohm) with what hangs on it (R106 150, R108 100, the divider) leaves 0.367 of the jack's voltage, -8.7 dB; the 330 / 49.9 ohm divider with U106's own input beside it (about 127 ohm: the data sheet matches it to 50 with 82.5) is -20.2 dB. The first reading confirms it. (Until then this row said -17.6 dB, the divider alone.) **Derived at 10 MHz; to re-derive at 125 MHz.** The alarm's limits wait for this reading | The reference's level, one of "the two things that silently degrade the retiming" ([TELEMETRY][TELEMETRY] 1, item 4) | None named |
| 4.2 | **The reference counted** | Parked; the GPSDO's PPS on J402. **Run it on a lab 10 MHz for now:** at 125 MHz it is blocked (the next column) | PPS_REFMON on the Brain-1 ([gateware][gateware] 3). Blocked at 125 MHz until a board shows it works: the gateware's counter that 125 MHz needs and RC3's fixed feed are both unproven (the notes at the end; [INTERFACES][INTERFACES] 1, `S_REF_MON`) | 125,000,000 edges between PPS edges from the flight's 125 MHz, one count 8 ppb, once that is shown; 10,000,000 from a lab 10 MHz, one count 100 ppb ([gateware][gateware], PPS_REFMON) | GPSDO health in flight ([TELEMETRY][TELEMETRY] 1, item 1) | None named |
| 4.3 | **PLL lock and its margin** | Parked, reference in | STATUS[0], LOCK_LOSSES, VTUNE_MV, REF_HZ (0x0A), PLL_STATE (0x54: the plan index in [15:8]), CAL_REF_MHZ (0xAA); D402 (the LOCK LED) | Locked, D402 steady on. **REF_HZ reads 125000000 and the plan index 4** (the 125 MHz plan; with a lab 10 MHz, 10000000 and 0: `firmware/src/gen/lmx2572_regs.h`). CAL_REF_MHZ reads 125 or 0xFFFF before flight: a stored 100 locks a 125 MHz input at 4.6875 GHz ([HARNESS][HARNESS]). LOCK_LOSSES stays 0. Vtune inside 0.4-2.8 V ([INTERFACES][INTERFACES] 3.6) | PLL margin ([TELEMETRY][TELEMETRY] 1, item 2) | None named |
| 4.4 | **The 3.75 GHz bit clock** | Parked, PLL locked | J103 (CLK 3G75) with an MMCX lead and a DC block; a spectrum analyser or a scope past 4 GHz; DET_CLK_CDBM | 3.75 GHz exactly: the reference x 30 at 125 MHz (N' = 60, PLL_N 30, a 62.5 MHz phase detector); x 375 from a lab 10 MHz (`firmware/src/gen/lmx2572_regs.h`). At each flip-flop's CLK input at least 100 mV; the model gives 255-306 mV p-p at the minimum corner ([DETAILS][DETAILS], "Clocks"; [PATH_MODEL][PATH_MODEL] 11.3). **At J103: -34 to -25 dBm at 3.75 GHz into 50 ohm; expect -28 to -29 dBm (25 mV p-p).** Lane 0's single-ended clock is 522 mV p-p typical (328-716), the 1 k tap reads 26.4 dB low, and the lead loses 1 dB at 3.75 GHz (`build/s4/rc21/clock_paths.json`). **DET_CLK_CDBM: -29 to -21 dBm; expect -24 dBm.** U107 sits behind 470 / 49.9 ohm (-20.4 dB) on the fan-out's Q2+, lane 1's clock: 412 mV p-p typical (282-528), -3.7 dBm (-7.0 to -1.6) ([INTERFACES][INTERFACES] 3.6) (S5, 2026-12-01) | Clock amplitude at the flip-flops ([TELEMETRY][TELEMETRY] 1, item 4) | None named |
| 4.5 | **The clock's jitter and spurs** | Parked, PLL locked | J103 as in 4.4; a phase-noise or spectrum analyser | Computed, 1 kHz-20 MHz: about 156 fs from the flight's 125 MHz (62.5 MHz phase detector, N = 30, loop 80 kHz; [INTERFACES][INTERFACES] 3.6), 172 fs from 25-100 MHz, about 370 fs from a lab 10 MHz (loop 11 kHz). The loop's edge shows as a shoulder at that offset: far below it the reference, far above it the VCO. (Until 2026-12-24 this row said 161 and 175-180 fs: the loop's gain had been taken 2 pi too high, and the firmware set the pump too low.) From the supplies: at most 50 fs rms, and spurs at or below -80 dBc on any comb line ([SIM_PLAN][SIM_PLAN] 5, S3 PDN) | The PDN specs | None named |
| 4.6 | **The transceiver reference** | Parked, PLL locked | J104 (REFCLK) with an MMCX lead; a scope or a counter. It is an LVDS output, AC-coupled on the board | 117.1875 MHz ([firmware][firmware], the LMX2572 list, item 1). **At J104: at least 250 mV p-p at 117.1875 MHz** (the LMK1D1204's minimum output); expect 350 mV. On a spectrum analyser the fundamental is at least -6 dBm, about -3 dBm expected. Why that is enough: J104's output is the twin of the one that feeds the GTP, and the model gives 1.72 to 1.83 times J104's reading across the GTP's input, so 250 mV at J104 is at least 431 mV there, against the GTP's minimum of 350 mV differential p-p (DS187 Table 86). Below 205 mV at J104 the GTP would be under 350 mV. As laid the model gives 431-457 mV at the GTP at the buffer's minimum output, 1.8 to 2.3 dB over, and 603-639 mV at its typical output (S5, 2026-12-01: build/s5/refclk_zdiff_rc21.json; [DETAILS][DETAILS] "Clocks") | The GTP's reference | None named |
| 4.7 | **The Brain-1's clocks from the pod** | Parked, PLL locked, the bitstream loaded | `dctx.py info` | PLL0 locked. Both TX MMCMs and the P2C_CLK MMCM locked, at 117.1875 MHz. TXUSRCLK and RXUSRCLK at 187.5 MHz. TXUSRCLK / P2C_CLK = 1.600000 ([gateware][gateware] 6) | "The GTP at 117.1875 MHz" and "P2C_CLK's signal quality without termination at the FPGA" are not verified ([gateware][gateware] 8) | P2C_CLK's common mode must sit within 0.3-1.5 V ([gateware][gateware] 10, item 3) |

## Phase 5. Retiming and the transmit path

The cover is off and the heaters are off unless a row says otherwise. Search and count on a PRBS or a row-B pattern, not
a row-A one, whose edges are sparse ([gateware][gateware] 7). Steps 5.1, 5.2, 5.4 to 5.7 and 5.9 are software only and
can run unattended. Steps 5.11 to 5.15 can, with a scripted analyser.

| Step | What is measured | State (read it back, log it) | Where, and with what | Pass number (source) | Budget that rests on it | If it fails |
|---|---|---|---|---|---|---|
| 5.1 | **The checker on real silicon,** the pod out of the path | Parked (transmit off) | `dctx.py gtloop pma`, then `dctx.py loopback` | Both checkers lock, with no errors ([gateware][gateware] 8) | The loopback check itself | None named |
| 5.2 | **TX ON. The loopback through the real flip-flops** | Transmit on, PRBS, attenuators at 31.75 dB, rows as at power-up (A on C, B on D), loopback, heaters off. Park at the end | `dctx.py txen on --pod`, then `dctx.py loopback -t 10`; D404 lit | Both lanes locked, no errors in 10 s: 3.75 x 10^10 bits a lane ([gateware][gateware] 6) | The retiming | A muted flip-flop reads as "not locked": check the enables first ([gateware][gateware] 10, item 9) |
| 5.3 | **TX ON. The precision rails at their loads** (the notes under this table) | As 5.2: the flip-flops and the fan-out running. Park at the end | A multimeter with fine probes: U103 pins 8 and 13; U201 and U301 pin 12; U102 pin 15; against TP415 or TP416 | +2V5_CML within 2.375-2.625 V at each load. +3V3_PLL within 3.0-3.5 V at U102 ([SIM_PLAN][SIM_PLAN] 5, rule (b)) | Rule (b), with its three waivers ([SIM_PLAN][SIM_PLAN] 5) | Report it: the sense point (R481) or the plane |
| 5.4 | **TX ON. Each lane's eye window, and the window both lanes share** | As 5.2. Park at the end | `eye_search.py --csv` | **Each lane: at least 63 ps (13 steps of 5 ps); expect 118-127 ps.** 63 ps (+-32) is the TX eye as laid at the maximum setup + hold (90 ps) and 0.30 UI of jitter; 118-127 ps is the same eye at the typical setup + hold (35 ps) (`sim/serdes_eye.py`:330-331 on RC2.1, `build/s4/rc21/serdes_eye.json`; [PATH_MODEL][PATH_MODEL] 11.16.8). PLAN's 86 ps was an eye measured through 1 m of cable ([PLAN][PLAN] 5; [gateware][gateware] 7). **The shared window: at least 30 ps (6 steps); on RC3 expect 103-112 ps less the GTP's own lane skew** (step 1.1; RC2.1: 73-82 ps). 30 ps is twice P3's 10.6 ps of drift plus one step; The expected figure is the typical window less the fan-out's 15 ps and the board's lane mismatch: 0.3 ps on RC3, 45.2 ps on RC2.1 ([PAIR_SKEW][PAIR_SKEW]) (S5, 2026-12-01). [review A][review A] A1 computed about 30 ps as laid | P3: 10.6 ps of drift allowed in the zone ([THERMAL][THERMAL] 8.2) | As step 1.1 |
| 5.5 | **TX ON. The delay step itself** | As 5.2. Park at the end | The same search | About 5 ps a step. The 1000 ps range spans 3.75 bit times, so three or four windows; the alignment moves by one from window to window ([gateware][gateware] 7). A SYSREF_DELAY write must not unlock the GTP's PLL or the TX MMCMs ([gateware][gateware] 10, item 5; [firmware][firmware], the LMX2572 list, item 3) | The eye search | None named |
| 5.6 | **TX ON. The windows over resets and power cycles** | As 5.2, reset many times. Park at the end | `eye_search.py`, `dctx.py pps` | Expected: the pattern lands 4, 8, 12 or 16 bits (1.07 ns steps) away, each lane on its own, and the eye's centre does not move ([gateware][gateware] 9, item 1). **The centre within 10 ps peak to peak over 20 resets and 5 power cycles,** step 1.1's spread (S5's allocation); the counts are an allocation: board 1 confirms it. After a reset of the FPGA alone the pattern lands only at multiples of 4 bits; after a new lock of the synthesizer (a power cycle) at any whole bit, 267 ps, which the PPS tag does not resolve ([gateware][gateware] 9, item 1) | The pattern's phase at PPS; the calibration's time reference | A 16-bit datapath, or one TXUSRCLK for both lanes ([gateware][gateware] 9, item 1) |
| 5.7 | **TX ON. The eye's drift with the Brain-1's die temperature,** on the board | As 5.2, the Brain-1 warming. Park at the end | The search repeated, or step 10.4's dither | **At most 23 ps of drift over the flight's die-temperature range, with no re-centring;** in general (shared window)/2 - 13 ps, from step 5.4's measured shared window (S5, 2026-12-01; an allocation: board 1 confirms it). As step 1.2 | The retiming eye through a flight | As step 1.2 |
| 5.8 | **TX ON. The receiver's eye on each RX lane** | As 5.2 for the loopback. Then the samplers: `dctx.py rxsel gnss` raises S_GNSS_EN (S7) first, waits 2 ms, raises S_RX_SEL (S9), then soft-resets RX only; TX is never touched. Park at the end: `dctx.py rxsel loopback; dctx.py gnss off`. `rxsel loopback` also restarts and clears both loopback checkers. **Take the scan after each of ten receiver resets, not once:** a GTP's threshold may stand off the middle by another amount after each (reported by RabbitEars on 2026-12-29; `gateware/README.md` section 9, item 12). On the old bitstream of 2026-11-22 these commands stop with a message: load `gateware/bitstreams/dctx_3g75.bit` | `dctx.py eyescan -l N -o eye.csv` on the loopback; `dctx.py eyescan -l N -o eye_gnssN.csv` on the samplers | 150 mV and 80 ps ([DETAILS][DETAILS], "Eyes"). The model's tightest eye is RX0's loopback: 1.6-1.8 dB and 45-62 ps of margin ([DETAILS][DETAILS]); 1.9 dB and 53.3 ps with the missing planes solved ([PATH_MODEL][PATH_MODEL] 11.16.5) | The loopback check and the GNSS samples | S_RX_SEL low returns the pod to loopback ([FRONTEND][FRONTEND] 6). RC3's In4 patch ([DECISIONS][DECISIONS] B5) |
| 5.9 | **TX ON. The loopback check on a row-A pattern,** which has few transitions | As 5.2 with the row-A pattern. Park at the end | `dctx.py pattern load`, `dctx.py loopback` | **As step 5.2: both lanes locked, no errors in 10 s (3.75 x 10^10 bits a lane), on the row-A pattern.** DS187 allows runs of 512 UI; the pattern runs to 59 bits, 187 at most ([gateware][gateware] 9, item 10) | The loopback check in row A | Hold the CDR (RXCDRHOLD, not built yet), or treat the error count as advisory ([gateware][gateware] 9, item 10) |
| 5.10 | **TX ON. Each flip-flop's output, before the rows** | Transmit on, attenuators at 31.75 dB, loopback, heaters off. Park at the end | J202 and J302 (FF A, FF B) with MMCX leads; a spectrum analyser | **-30 to -26 dBm total at J202 and J302, integrated to 3.75 GHz; A and B within 1 dB.** [FRONTEND][FRONTEND] 3.3 puts the flip-flop's output at about -0.3 dBm; the tap reads 26.4 dB low, after the balun; under 0.3 dB more for the branch and the jack's 1.1-1.3 pF below 1 GHz ([PATH_MODEL][PATH_MODEL] 11.16.3). The low end is the NB7V52M's minimum swing, 300 mV against 400 (S5, 2026-12-01) | The level budget (`sim/budget.py`) | None named |
| 5.10a | **The band switches' common pins: do they float at a DC voltage?** Nothing holds BANK_A_IN and BANK_B_IN at 0 V: the balun's winding goes from pin 1 to pin 5 and on to a capacitor (C211, C311), not to ground, and each row starts with a capacitor. At power-up they may step to about 2.4 V with +2V5_CML and leave only by leakage. The PE42540's sheet asks for a pin that is "DC blocked with an external series capacitor or held at 0 VDC": allowed as built, but a charged pin takes gate drive from the switch, and its loss may drift for minutes | Power on after ten minutes off; **nothing on J202 and J302** (a 50 ohm instrument there discharges the pin through R138 / R139, 1 k, and hides it) | A meter or a probe of **10 Mohm** on T201 pin 1 and T301 pin 1 (the same nets as U206.13 and U306.13); it discharges 10 nF in 0.1 s, so catch the first moment on a scope, or measure what follows the switch: J203 / J303's level at one minute, ten minutes, and with a 50 ohm load on J202 / J302 (on an MMCX lead) | Under 0.1 V, or no change above 0.1 dB when the load goes on. To be found; nothing is computed for the drift | Every level behind the switches; the calibration's repeatability | On the bench: leave a 50 ohm load on J202 and J302 (1.05 k to ground, computed 0.2 dB of level, 10 us to settle). For flight, under the cover: on the back, solder a 0402 of 10 k from the joint of each jack's centre pin to the joint of one of its legs (1.8 mm apart) (11 k to ground, 0.02 dB, 0.1 ms); the jack still works. The next revision has 10 k to ground on both nets |
| 5.11 | **TX ON. The level at the jack, each row** | Transmit on; each row in turn on both channels (`dctx.py band both A` ... `D`); attenuators at 0 dB, then 31.75 dB (`dctx.py pod atten both 0`, then `31.75`); loopback; heaters off. Park at the end | J201 and J301 (RF OUT A, B); a power meter or a spectrum analyser. No DC into the jacks | In band at 0 dB: -16.7 dBm typical, -19.2 dBm minimum. At 31.75 dB: -48.4 dBm ([HARNESS][HARNESS]; [DETAILS][DETAILS]) | The level at the jack (`sim/budget.py`) | None named |
| 5.12 | **TX ON. Each row's response,** per channel. The floor first: the same sweep with transmit off | Flight state but for the heaters; each row (`dctx.py band both A` ... `D`); attenuators at 0 dB and at one other setting (`dctx.py pod atten both 0`, `10`); both channels. Park at the end (`dctx.py park`) | J201 and J301, and J203 and J303 (POST A, B) with MMCX leads; the comb read line by line | Ripple in band: no spec, the calibration measures the shape. The model, channel A / B: A 4.6 / 3.9, B 5.0 / 4.8, C 4.8 / 5.5, D 6.3 / 8.6 dB on RC1 ([DETAILS][DETAILS]). Row D holds GNSS L1 20 dB or more down ([INTERFACES][INTERFACES] 3.6). Believe a dip only if it follows the attenuator and the row | The as-laid model ([PATH_MODEL][PATH_MODEL] 10) | Refit the filter values through the as-laid model ([PATH_MODEL][PATH_MODEL] 9) |
| 5.13 | **TX ON. What the loopback state does to the band** | As 5.12, with S_RX_SEL low (`dctx.py rxsel loopback`) and then high (`dctx.py rxsel gnss`, the flight state; `--no-gnss-en` drives S_RX_SEL alone). Park at the end: `dctx.py rxsel loopback` | J201 and J301 | The two states differ by 0.26-0.39 dB, and the mean by 0.16 dB or less ([PATH_MODEL][PATH_MODEL] 10.4, P28 option Y). [DETAILS][DETAILS] quotes 0.34-0.39 dB | The rule "calibrate in the flight state" | The rule stays either way |
| 5.14 | **TX ON. Emission above the band, 3.7-12 GHz** | As 5.12, each row, both channels, two attenuator settings. Park at the end | J201 and J301; a spectrum analyser to 12 GHz | At least 40 dB below the row's mean in-band level ([SIM_PLAN][SIM_PLAN] 5, S2-1). The model's worst board: A 90.0, B 92.9, C 66.7, D 72.3 dB ([DETAILS][DETAILS]) | S2-1: the images under CHORD's alias line and FCC 15.209 | None named |
| 5.15 | **The output match** | Transmit off; each row in turn; attenuators at 0 dB and at 31.75 dB | J201 and J301; a VNA | S22 at or below -20 dB in every row's pass band; -17 dB on the worst board ([SIM_PLAN][SIM_PLAN] 5, S2c) | Standing-wave ripple under +-0.56 dB against an antenna of VSWR 2 | None named |
| 5.16 | **TX ON. The level monitor against a power meter** | Transmit on, each row, attenuators at 0 dB, loopback, heaters off. Park at the end | DET_A and DET_B; a power meter on J201 and J301 | With the default slope and intercept, any row within about 0.3 dB at -18 dBm; the line is about DET + 14.6 dB ([INTERFACES][INTERFACES] 3.2, 3.6). One code is 0.022 dB ([review A][review A] A4) | The monitor as a health check; its drift target is 0.0043 dB ([SIM_PLAN][SIM_PLAN] 5, path LM) | A slope and intercept per board in CAL. A 16-bit converter at RC3 ([DECISIONS][DECISIONS] A4) |
| 5.17 | **TX ON. The attenuators' states** | Transmit on, one row, ATTEN_A and ATTEN_B stepped 0 to 127 (`dctx.py pod atten both 0`, `0.25` ... `31.75`). Park at the end | J201 and J301; a power meter or the receiver | 0-31.75 dB in 0.25 dB steps. **Each state within +-(0.15 dB + 1.5 % of its setting):** +-0.15 dB at 0 dB, +-0.39 dB at 16 dB, +-0.63 dB at 31.75 dB; **the steps monotonic** (the PE43711's attenuation error, 9 kHz-2.2 GHz: `datasheets/txt/pe43711.txt` lines 162-165; S5, 2026-12-01). Calibrate each state that will be flown ([JACOBS][JACOBS] 5, H6) | One attenuator state per map ([JACOBS][JACOBS] 3, row 19) | None named |
| 5.18 | **TX ON. The mute round a band change** | Transmit on; BAND written while watching the jack. Park at the end | J201 or J301 on a scope or an analyser in zero span | The channel is silent for 100-140 us round the change ([INTERFACES][INTERFACES] 3.1). The control lines themselves have no test pad | No RF through a moving switch; `hw_delay_us()` has never run ([firmware][firmware]) | None named |
| 5.19 | **The PPS time tags, and the bit order of the fine tag** | Parked; a GPSDO's PPS on J402; then 1 m more cable | `dctx.py pps -n 5`; PPS_COUNT; TP407 for the pulse | The tags are constant from second to second. 1 m more cable moves the tag about 5 ns, four or five eighths, the right way ([gateware][gateware] 9, item 3) | The pattern's phase at PPS, good to a word of 20 bits | `Q8_FIRST` flips the bit order ([gateware][gateware] 9, item 3) |
| 5.20 | **TRIG OUT** | Parked; the gateware's trigger source chosen | J404 with an MMCX lead; a scope at 50 ohm. Never drive it | About 1.4 V into 50 ohm ([HARNESS][HARNESS]) | A scope triggered on the pattern's start | None named |

**Notes to step 5.3, the precision rails' voltages at their loads** (the pod power helper, 2026-11-27).

U406 makes +2V5_CML at 2.505 V (R418 16.7 k) and senses it at the plane, through R481; +3V3_PLL's regulator senses locally
([SIM_PLAN][SIM_PLAN] 5, rule (b)). Measure with the CML loads running (the flip-flops and the fan-out enabled, about 0.6 A):

- **+2V5_CML:** at U103 (ADCLK944, its VCC pins 8 and 13) and at U201 and U301 (NB7V52M, pin 12). Each must lie within
  **2.375-2.625 V**; near 2.5 V is expected. More than 60 mV under the reading at TP412 is more copper drop than the design has: report it.
- **+3V3_PLL** at U102 (LMX2572) pin 15: within 3.0-3.5 V. The design's low corner is 3.175 V.
- **The INA3221 (U410) channels** read at the shunts, so they read higher than the loads by the copper drop.

### Steps from Simulation agent S5: the pairs with no plane next to them

Six pairs run with no plane on the layer next to them at the connector end (RX0, RX1, REFCLK, P2C_CLK, TX0, TX1;
[PATH_MODEL][PATH_MODEL] 11.16.5). Solved as laid, they are 106-121 ohm on B.Cu and 94-99 ohm on In3 there, and no
eye moves by more than 0.2 dB, so step 5.8's numbers stand (RX0's loopback eye is 187 mV, 1.9 dB, as laid). These
two steps check that the board agrees with the solve.

| Step | What is measured | State (read it back, log it) | Where, and with what | Pass number (source) | Budget that rests on it | If it fails |
|---|---|---|---|---|---|---|
| 5.21 | **The pairs' impedance profile at the connector end** | Pod unpowered, off the Brain-1 | A differential TDR (35 ps or faster) on the breakout's RX0, RX1, REFCLK and P2C_CLK pairs, looking into the pod | From J1 inward: 106 ohm over the first 7-8 mm on B.Cu (RX0, RX1, REFCLK), up to 121 ohm on P2C_CLK's 0.15 mm legs, 113 ohm where RX1 crosses the bridge, then 87-99 ohm on the inner layers. Pass: nothing outside 80-125 ohm for more than 10 mm ([PATH_MODEL][PATH_MODEL] 11.16.5, the class table) | The RX eyes of step 5.8 and the REFCLK level of step 4.6 | Nothing to rework on RC2.1. RC3's In4 patch (board x 30-50, y 0-24) brings the B.Cu stretches back to 97 ohm ([DECISIONS][DECISIONS] B5) |
| 5.22 | **TX ON. One lane's eye with the other lane's receive pair busy** | As 5.4 on lane 0, with lane 1's mux first idle, then passing its loopback; then the lanes exchanged. Park at the end | `eye_search.py --csv`, the window's two edges in each state | The window's edges move by no more than one step (about 5 ps). The solve gives -64 dB of differential coupling between RX0 and RX1 where they run side by side with no plane, -46 dB common mode to common mode ([PATH_MODEL][PATH_MODEL] 11.16.5) | The shared window of step 5.4 | Look for a common-mode source on the busy lane (its skew, step 5.2); RC3's In4 patch lowers the coupling by 7 dB |

## Phase 6. The GNSS chains: stability, level and isolation

Every step that touches J702 or J802 uses a DC block or a 1 Mohm probe, never a 50 ohm input directly (rule 5).
S_GNSS_EN is set with `dctx.py gnss on` (end with `dctx.py gnss off`), and S_RX_SEL with `dctx.py rxsel gnss` (park
with `dctx.py rxsel loopback`); step 5.8 says in what order they switch. Steps that capture bits or run the fold still
need gateware that is not written yet. Steps 6.9 and 6.11 can run unattended.

| Step | What is measured | State (read it back, log it) | Where, and with what | Pass number (source) | Budget that rests on it | If it fails |
|---|---|---|---|---|---|---|
| 6.1 | **The LNAs' rail** | Parked; then S_GNSS_EN high: `dctx.py gnss on --pod`, which prints GNSS_MV and GNSS_MA. End with it low: `dctx.py gnss off --pod` | A multimeter on TP413; GNSS_MV and GNSS_MA | 0 V and 0 mA with S_GNSS_EN low. 2.7-2.9 V and 37-40 mA with the eight LNAs on (U702-U705, U802-U805) ([INTERFACES][INTERFACES] 3.6) | The front end's supply | None named |
| 6.2 | **The chains do not oscillate** | Transmit off; S_GNSS_EN high (`dctx.py gnss on`); J701 and J801 **each in a DC block and then a 50 ohm load** (rule 6: 3.2 V DC on them); the cans on. End with S_GNSS_EN low (`dctx.py gnss off`) | J702 and J802 (SAMP 0, 1), each with an MMCX lead and a **DC block**, on a spectrum analyser; a capture of the one-bit stream (needs gateware not written yet) | No oscillation: no line with the input terminated that stops when S_GNSS_EN goes low. The design asks 85-95 dB from output to input ([FRONTEND][FRONTEND] 2.7); the EM rule is 95 dB with ideal cans, 85 dB seamed ([SIM_PLAN][SIM_PLAN] 5, P30) | P30, the chain's own isolation | The pad's value: R701-R703 and R801-R803, from 10 dB as built to 17-20 dB. The frame's lid. S_GNSS_EN proves it. There is no bypass of LNA4 ([FRONTEND][FRONTEND] 2.7, 6) |
| 6.3 | **A new bench source as an aggressor.** Before trusting a USB-powered generator, or the F9P's cable on J901 or J902: does connecting it move the samplers' duty? | As 6.2. Connect the new source and change nothing else | Each sampler's duty: the mean of its output bits, from a capture | **An aggressor if a sampler's duty moves by more than 1.0 % of the bits; do not use the source above 4 %.** The offset is sigma x sqrt(2) x erfinv(2 x duty - 1): 1 % is 0.025 sigma, 1.8 mV at D; 4.0 % is 0.1 sigma, [FRONTEND][FRONTEND] 2.4's "typical"; 11.8 % is 0.3 sigma, its "harmless" limit. 10^6 bits resolve 0.05 %. Judge it at the flight noise level (a noise source as in step 6.13): with the input terminated the same offset moves the duty 14 times more (S5, 2026-12-01) | Every later reading that uses the source (CLAUDE_PCB.md section 9) | Do not use the source as a channel until its ground and its spurs are dealt with |
| 6.4 | **TX ON. The leak floor: the transmitter into each GNSS front end** | Transmit on with a known pattern, each row; attenuators at 0 dB and at 31.75 dB; S_RX_SEL and S_GNSS_EN high (`dctx.py rxsel gnss`); J701 and J801 each in a DC block and a 50 ohm load; then the same with transmit off. Park at the end | The fold, or the received bits correlated against the pattern ([FRONTEND][FRONTEND] 3.3); both need gateware not written yet | At least 59 dB at L1 from each transmit flip-flop's output to its lane's GNSS input: I/N of -10 dB or better with a 28 dB antenna, in the worst band (row B's pattern; 43-53 dB serves the others) ([FRONTEND][FRONTEND] 3.3; [SIM_PLAN][SIM_PLAN] 5, the GNSS keep-out rule) | The C/N0 of the pod's own lanes; every swept response after this step (rule 3) | The gateware's TX-synchronous canceller removes a periodic leak. A frame lid ([FRONTEND][FRONTEND] 6) |

### Steps from Simulation agent S5: isolation from the samplers' outputs, and the seamed cans

Neither isolation can be driven from outside: the source is the chain's own output. What the bench can see is the
copy that comes round. Any leak from the sampler (its D node, or its Q and Q-bar and the RX pair behind them) back to
the first SAW returns as a delayed copy of the chain's own noise, and shows as an echo in the bit stream's
autocorrelation at the loop's delay (the four SAWs' group delay, about 0.1 us; find it on board 1) and as a ripple
of that period across the pass band. The echo's height is the loop's gain. The limits are [PATH_MODEL][PATH_MODEL]
11.16.6's and [SIM_PLAN][SIM_PLAN] 5's, turned into that height:
- from D: echo = 62.5 dB - isolation. P30's 95 dB is -32.5 dB; its 85 dB (seamed cans) is -22.5 dB;
- from Q and Q-bar: echo = 70.5 dB - isolation with the 28 dB antenna's noise at the input (-72.3 dBm in band), and
  23 dB more with the input terminated. 95 dB is -24.5 dB and 85 dB is -14.5 dB.

| Step | What is measured | State (read it back, log it) | Where, and with what | Pass number (source) | Budget that rests on it | If it fails |
|---|---|---|---|---|---|---|
| 6.13 | **The echo at the flight level** | Transmit off; S_GNSS_EN high (`dctx.py gnss on`); a noise source on J701 (then J801), behind a **DC block on the jack** (3 V on it, rule 6), set so the sampler's duty statistics match sigma 72 mV at D (the antenna, or a 28 dB amplifier on a 50 ohm load); cans clipped on. Take it with S_RX_SEL on the sampler (`dctx.py rxsel gnss`) and on the loopback (`dctx.py rxsel loopback`): the RX pair carries the bit stream only in the first | A capture of 10^7 bits or more; its autocorrelation from 20 ns to 1 us, and its spectrum across 1559-1606 MHz | Echo at most **-14.5 dB** of the zero-lag value (the 85 dB floor from the outputs); at most **-24.5 dB** to pass in every state. Expected from the solves: see [PATH_MODEL][PATH_MODEL] 11.16.8. The two mux states differ by what the RX pair adds | The chain's stability and the fold's delay ([FRONTEND][FRONTEND] 2.7, 3.4) | Fit the 17 dB pad (7 dB less loop gain); RC3 moves the RX pair's inner run away from the first can ([DECISIONS][DECISIONS] A6) |
| 6.14 | **No regeneration with no antenna** | As 6.13 with J701 and J801 each in a DC block and a 50 ohm load | The same capture | Echo at most **-1.5 dB** (93.5 dB less the isolation, so 95 dB from the outputs), and no line: the chain does not sustain its own bit stream. If it does, the board is in the "antenna powered only" band (85-95 dB): note it, and do terminated-input tests with S_GNSS_EN low | The terminated-input tests of steps 6.4 and 6.8 | As 6.13; and never judge steps 6.4 or 6.8 with a regenerating chain |
| 6.15 | **What the clipped cans cost** | As 6.13, each lane, first with every can clipped on, then with a can's lid pressed down along its seams (or copper tape over the seams) | The same capture | Clipped on: the echo stays under **-22.5 dB** (85 dB from D, the seamed limit). Taping the seams changes it by less than 3 dB if the cans are not what limits it. The solve with seamed cans: [PATH_MODEL][PATH_MODEL] 11.16.8 | P30's margin with real cans ([SIM_PLAN][SIM_PLAN] 5) | Solder the cans' walls at the corners nearest the first SAW; the 17 dB pad |

| Step | What is measured | State (read it back, log it) | Where, and with what | Pass number (source) | Budget that rests on it | If it fails |
|---|---|---|---|---|---|---|
| 6.5 | **Each chain's gain and pass band** | Transmit off; S_GNSS_EN high (`dctx.py gnss on`), then low to see what follows it. End with it low (`dctx.py gnss off`) | A VNA from J701 to J702, and J801 to J802: a **DC block on the jack** (3 V on it, rule 6), then attenuators (under -45 dBm in band); an MMCX lead at the tap; UBLOX A and B in 50 ohm | **RC3: 59.1 +-3 dB to the sampler's D at L1 (56.1-62.1 dB); at the tap, J701 to J702, 32.7 +-3 dB (29.7-35.7 dB)** (the on-board splitter is inside the path: [DETAILS][DETAILS], "GNSS noise figure"); RC2.1: 62.5 and 36.1 dB. **Both boards:** ** the two lanes within 3 dB; ripple across 1559-1606 MHz at most 3 dB.** 62.5 dB is the level plan with the 10 dB pad: -72.3 dBm in, -9.8 dBm at D ([FRONTEND][FRONTEND] 2.3); the tap reads 26.4 dB less. The pad as fitted is 10.3 dB (95.3 / 75 / 95.3 ohm). +-3 dB on the chain with +-4 dB on the antenna is +-5 dB together, sigma 40-128 mV at D, still inside the sampler's input range ([FRONTEND][FRONTEND] 2.4). The +-3 dB is not a part tolerance stack (S5, 2026-12-01; an allocation: board 1 confirms it) | The level plan. The noise figure, 2.35 dB simulated, has no target ([DETAILS][DETAILS]) | The pad's value sets the level ([FRONTEND][FRONTEND] 2.3) |
| 6.16 | **RC3 netlist revision 10: the antenna bias and the splitter, each side** | Pod powered, parked; nothing on UBLOX A / B, then an F9P on it. One side at a time | A DMM at ANT A's centre pin (then B): open, 100 ohm (about 30 mA), 10 ohm (the TPS2553's limit: 1.1-1.5 V across it), then the SMA short for 1 s; TP750 / TP850 (FAULT) and +3V3 at U901 on a scope; the DMM at UBLOX A's centre with nothing on it; then a VNA, ANT to UBLOX, and UBLOX's match: **a DC block on ANT and one on UBLOX before the VNA goes on** | ANT open about 3.3 V; on 100 ohm about 3.2 V (3.0 V or more); with the pod unpowered and the F9P on UBLOX, ANT within 25 mV of the F9P's own bias at its jack; a short holds 110-150 mA, FAULT low, +3V3 sags under 0.2 V, and everything recovers on removal. UBLOX open under 0.1 V. With the F9P on UBLOX A, its antenna status not SHORT. ANT to UBLOX 3.7 dB or less over 1160-1615 MHz, the VNA calibrated to its cables' ends; UBLOX's return loss 15 dB or more with ANT in 50 ohm (sim/gnss_bias.py, sim/gnss_splitter.py) | The antenna's supply (its LNA's 2.7 V minimum), the splitter's loss | An ideal diode, the gate or the switch the wrong way round (the drawing: U751 / U752, Q750, U750); the 210 k on ILIM |
| 6.6 | **Each GNSS input's match** | Parked; then S_GNSS_EN high (`dctx.py gnss on`). End with `dctx.py gnss off` | A VNA on J701 and on J801: a **DC block on the jack** (3 V on it, rule 6), then no more than 10 dB of attenuation at a port level of -40 dBm or less, or the return loss cannot be read; calibrate behind the block | At or below -20 dB over 1.16-1.61 GHz ([SIM_PLAN][SIM_PLAN] 5, S1) | 0.02 dB of mismatch loss | None named |
| 6.7 | **The level and the threshold at each sampler, with an antenna** | Transmit off; S_GNSS_EN high (`dctx.py gnss on`); a 28 dB antenna through the splitter on J701 or J801 (RC3 netlist revision 10: the antenna on ANT A / ANT B directly, powered by the pod; a 50 ohm cap on UBLOX A / B, or the F9P). Then S_GNSS_EN low (`dctx.py gnss off`) | J702 and J802 with a **DC block**; the duty of the output bits (a capture: needs gateware not written yet) | Sigma 72 mV at D (-9.8 dBm); 45-115 mV is fine. Offset typically under 0.1 sigma, harmless up to 0.3 sigma. Transitions on about 84 % of bits ([FRONTEND][FRONTEND] 2.3, 2.4, I6). With S_GNSS_EN low only the 7 mV injection remains: the pattern shows through if the offset is smaller, and the output sticks if it is larger | The sampler's level plan | More level from the pad, up to about 150 mV sigma ([FRONTEND][FRONTEND] 6) |
| 6.8 | **Lines in a terminated-input capture** | Transmit off; S_GNSS_EN high (`dctx.py gnss on`); J701 and J801 each in a DC block and a 50 ohm load. End with `dctx.py gnss off` | A capture of the one-bit stream, its spectrum (needs gateware not written yet) | With the flight's 125 MHz, look at 1500 and 1625 MHz (its harmonics) and at 1562.5 MHz, a harmonic of the 62.5 MHz phase detector that falls in BeiDou B1I ([FRONTEND][FRONTEND] 2.6). With a lab 10 MHz, at 1560, 1570, 1580, 1590 and 1600 MHz (its harmonics) and at 1575.000 MHz. **Each line at most 58 dB-Hz above the capture's noise density** (about -172 dBm/Hz with the input terminated: -114 dBm referred to the input); look into anything above 48 dB-Hz. A satellite is about -105.5 dBm at the pod's input; a CW line 8.7 dB below it, on the worst C/A code line (-21.3 dBc), is -30 dB against the correlated signal: 3.2 ps of carrier bias, [FRONTEND][FRONTEND] 3.4's own target. (S5's derivation, 2026-12-01.) [FRONTEND][FRONTEND] 2.6 asks 60 dB between the inputs and the REF IN route | The C/N0 of the signals near those lines | None named |
| 6.9 | **TX ON. The fold** | Flight state but for the heaters and the cover. Park at the end | The gateware's fold, over about 1 s | It reports K - K_tx, the polarity, the injection's amplitude (0.1 sigma, -20 dB in power) and the sub-bit time, with 0.04-0.07 ps of scatter in 1 s ([FRONTEND][FRONTEND] 1.5, I7). K - K_tx moves by exactly one when a bit is slipped on purpose ([GATEWARE][GATEWARE] 8) | The 0.1 ps term in the timing budget ([FRONTEND][FRONTEND] 4.2); P2 against P2f ([THERMAL][THERMAL] 8.2) | Without the fold the term is the 3.8 ps bound ([FRONTEND][FRONTEND] 1.4) |
| 6.10 | **TX ON for its second half. Satellites through the pod** | Transmit off, then on; S_RX_SEL and S_GNSS_EN high (`dctx.py rxsel gnss`); the antenna and splitter, a ZED-F9P on the splitter's other port (RC3 netlist revision 10: the antenna on ANT A, the F9P on UBLOX A; then side B). Park at the end | Captures (gateware not written yet), processed offline (GNSS-SDR) | At zenith with a 28 dB antenna: GPS L1 C/A 48.4, Galileo E1 49.9, BeiDou B1I 43.8, GLONASS G1 45.8 dB-Hz ([FRONTEND][FRONTEND] 2.5). Within 1-2 dB of the F9P's less the one-bit loss ([FRONTEND][FRONTEND] 6) | The carrier noise term: 42 dB-Hz on the drone ([FRONTEND][FRONTEND] 4.2) | [FRONTEND][FRONTEND] 6's table of rescues |
| 6.11 | **TX ON. Whole-bit slips over hours** | Flight state but for the heaters and the cover. Park at the end | The fold's K - K_tx, logged | No slip, expected never. Any change is a multiple of 266.67 ps and is flagged, never smoothed ([GATEWARE][GATEWARE] 9, item 4; [FRONTEND][FRONTEND] I5) | The integer part of the time tie | S_RX_SEL low returns the pod to loopback; the samplers can be left unfitted ([FRONTEND][FRONTEND] 6) |
| 6.12 | **Each GNSS input into each transmit jack,** the front end powered | Transmit off; S_GNSS_EN high (`dctx.py gnss on`); one row, attenuators at 0 dB and one other setting. End with `dctx.py gnss off` | A VNA from J701 and from J801 (a **DC block on the jack** (3 V on it, rule 6), then attenuators) to J201 and to J301 | S21 at most -19 dB at L1 ([FRONTEND][FRONTEND] 3.4, 6) | The loop through the air: -30 dB of loop gain, 3.2 ps of carrier bias ([FRONTEND][FRONTEND] 3.4) | Lower the gain with the pad. The lane-to-lane difference flags the bias ([FRONTEND][FRONTEND] 6) |

## Phase 7. Mechanical, with the cover on: the tap test

### Steps from Thermal agent T2's bending-mode helper (2026-12-01): the tap test

The pod's first bending mode with the cover on, held as it flies, against [DECISIONS][DECISIONS] B7's rule: a mid-span
support in the cover if the mode is under 100 Hz. [review B][review B] B7's hand estimate was about 64 Hz, with the
cover as dead mass on the board. The model ([mech/modes.txt](../mech/modes.txt), `mech/modes.py`) gives
**137-182 Hz** on RC2.1 with the cover as built: its two props (posts with silicone pads, pressing the board up at y 80)
and its four lugs (the top shell's ends on the pod's four screws). Without the lugs it gives 60-105 Hz. RC3's board and
cover give 131-175 Hz, and 54-92 Hz without the lugs (docs/images/rc3/mech/modes_rc3.txt, 2026-12-09). With the far end free
it gives 15 Hz. The mode's shape and where to tap: [docs/images/mech/modes_first.png](images/mech/modes_first.png).
[mech/README.md](../mech/README.md) "Bending modes (B7)" has the reasons.

**Held as it flies,** for every step in this phase:
- **the pod on its Brain-1:** J1 mated, and an M3 x 12 through each cold-end lug at H1 and H2 into the Brain-1's
  standoffs. **No metal washer on the board at H1 and H2, and no head or standoff wider than 6.4 mm:** a 7 mm washer would lie on the
  5 V behind the fuse and on six signals, with only solder mask between;
- **the far end on its flight bracket:** an M2 x 10 through each far lug at H3 and H4. The bracket must hold each hole
  to 100 kN/m or stiffer, as [HARNESS][HARNESS] "Mounting" requires (metal standoffs on a 3 mm aluminium bracket, each
  standoff within 30 mm of the fold; not rubber isolators, foam tape or a 1.5 mm bracket): in the model the low end
  falls to 131 Hz at 100 kN/m, 123 at 50 and 101 at 20. No bracket is drawn yet;
- **the Brain-1 on its flight mount** on the drone, or on a block of 1 kg or more clamped to the bench at the mount's
  points;
- **the cover as flown:** both shells, both props' silicone discs, the zip ties tight at y 44 and 100, both foams,
  all ten caps, the gaskets and glands;
- **the flight cables on J101, J201, J301, J402, J701 and J801,** tied down within 100 mm as they fly. The model counts
  4.5 g of plug on each jack.

Steps 7.1 and 7.2 need only the cover and a phone. Step 7.3 needs firmware that is not written yet, and step 7.4 needs
the fold (gateware not written yet).

| Step | What is measured | State (read it back, log it) | Where, and with what | Pass number (source) | Budget that rests on it | If it fails |
|---|---|---|---|---|---|---|
| 7.1 | **The first bending mode, by a tap** | Unpowered, or parked. Held as it flies, the cover and cables as flown (above) | Tap the cover's roof over the board's middle (x 40, y 75: inside the 90 % contour of the mode in every as-built case) with the back of a pen, five times, 2 s apart. Record with a phone's microphone 10-20 mm above the roof, not touching it: an audio spectrum app (phyphox "Audio Spectrum", 48 kHz, 1-2 Hz bins). Or use a contact microphone (a piezo disc under 2 g, stuck with putty at x 40, y 100) into a laptop's audio input. **Do not lay the phone on the cover and use its accelerometer.** A phone weighs about as much as the pod and its cover (about 170 g) and would pull the mode far down, and most phones sample their accelerometer at only 100-500 Hz. Read the lowest peak that rings after each tap | **At least 100 Hz** ([DECISIONS][DECISIONS] B7). The model: 137-182 Hz as built; 149-182 Hz if the zip ties grip the board's edges ([mech/modes.txt](../mech/modes.txt), AS BUILT) | The pod's first mode above the 100 Hz rule. The rule keeps it out of the motor band's lower half ([review B][review B] B7: a multirotor's motor band is about 50-200 Hz) | First check the fit: both discs on their props, both ties tight, all four lug screws tight, the far bracket rigid. Then tap again. Still under 100 Hz: add a support at the measured antinode, either a third prop (`cover.scad` PROPS; rerun `mech/check_cover.py` and `mech/modes.py`) or [review B][review B] B7's PEEK or nylon standoffs to the frame at the long edges |
| 7.2 | **The next mode, and which is which** | As 7.1 | Tap the roof near a corner of the zone (x 10, y 130), recorded as 7.1. The bend rings loudest from the middle, the twist from the corner | The twist about 188-201 Hz in the model, above 7.1's peak; the next bend 240-350 Hz. **Pass (coordinator, 2026-12-01):** 7.1's and 7.2's peaks both within 20 % of the model. Outside that, the model is corrected from the measurement before any later cover change is judged by it | The model's supports (`mech/modes.py`): it is the estimate for every later cover change | A first mode well under the model's range, with the fit as drawn, points to the lugs (the model's 30 kN/m each) or the far bracket. Report it so the model can be corrected |
| 7.3 | **The same modes from the pod's own IMU** (needs firmware not written yet) | Powered, parked. Held and tapped as 7.1 | U414 (LSM6DSO), on the bottom face at x 25.75, y 72.0 from the board's top-left corner: 95 % of the antinode's motion in the model. Today the firmware reads its acceleration every 20 ms (the chip at 416 Hz) for VIB_RMS_MG ([INTERFACES][INTERFACES] 3.6), which cannot show 100-200 Hz. It needs a capture command: CTRL1_XL at 1.66 kHz (or 3.33 kHz), the acceleration into the chip's 3 kB FIFO, read out as it fills, about 0.25 s a fill (4 Hz bins), and the samples served to the host. Not in the firmware yet ([firmware][firmware]) | The same peaks as 7.1 within 5 % | The first article's IMU spectrum ([review B][review B] B7). The same capture in flight (phase 11) shows whether the motors' lines land on the mode | The capture command (the firmware agent). Until it exists, 7.1 stands alone |
| 7.4 | **HEATERS ON, TX ON. The fold while the pod is tapped** (needs the fold: gateware not written yet) | Flight state on the bench: heaters on at the set point, the cover on, held as it flies; one row and one attenuator setting. Park at the end | The fold's sub-bit time and K - K_tx (step 6.9), logged through 20 taps as 7.1: at the antinode, then on the jack end, then on the tongue. Log 20 s untapped before and after. Watch D402 (LOCK) | **Pass (coordinator, 2026-12-01):** during the taps the fold's time stays within its untapped 1 s scatter (0.04-0.07 ps, step 6.9), K - K_tx does not change, and LOCK stays steady. The exposure is expected to be small: a C0G loop filter and no crystal on the board ([review A][review A] 4) | The fold's 0.1 ps term in the timing budget ([FRONTEND][FRONTEND] 4.2) | With the cover off, tap part by part to find what responds: the PLL's loop filter, REF IN's jack and cable, the clock section. Report it before any flight |

## Phase 8. Thermal, with the cover on

### Steps from Thermal agent T1 (to be added)

In now (Thermal agent T2, 2026-12-01): the set point per campaign is step 8.8, and the settle time is step 8.7's pass
number. Still expected:
- **the level path:** with step 9.1's measured swing, the rerun of `sim/thermal_timing.py --level` and its gate
  ([SIM_PLAN][SIM_PLAN] 5).

Every step in this phase has the heaters on, the cover and its foam fitted, and the air at 22 +- 2 C. Steps that follow
each other in one sitting may keep the zone warm between them; say so aloud and in the log, and park before leaving the
bench. **Step 8.8 runs first, before step 8.1.** [CAMPAIGN][CAMPAIGN] holds the set-point rule for each campaign's air
(1), where and in what air to calibrate: a cold campaign needs a cold calibration (2), and the ground handling on a hot
day (4). Steps 8.1, 8.2, 8.4, 8.6 and 8.7 can run unattended once the fan and the logging are set.

| Step | What is measured | State (read it back, log it) | Where, and with what | Pass number (source) | Budget that rests on it | If it fails |
|---|---|---|---|---|---|---|
| 8.8 | **HEATERS ON, TX ON. The set point per campaign:** every loop regulates at 58, 65 and 70 C. **Run it first, before step 8.1** | Cover on, fan on, air 22 +- 2 C; transmit on as flown (T1's model assumes it for the 3.53 W). SETPOINT (0x14, in 0.01 C) to 58 C, then 65 C, then 70 C, about 15 min at each. SETPOINT is accepted only with CONTROL[0] (the output enable) clear: clear it, write the set point, and wait for HEAT_STATE[3] (ready to map, grade 1 or more; about 5-10 minutes) before setting it again for anything that is measured. A write with CONTROL[0] set is ignored and counts in BAD_WRITES; a new set point voids the calibration and restarts the warm-up (FG2, 2026-12-01). Park at the end | HEAT_STATE (0x7A): [2] a loop at its floor or limit, [3] ready to map, [9:8] its grade; HEATER_MW[0..3]; TEMP[0..3] | **At each set point: HEAT_STATE[2] stays clear, and "ready to map" sets within 15 min. At 65 C: the heaters' total within +-15 % of the model's lab-fan 3.53 W** (2.75-4.30 W over h +-25 %, `build/thermal_t1/sensors_expected.txt`). The 22 C lab regulates at set points of 53.4-80.7 C (`build/thermal_t1/window_rc21.txt`; [CAMPAIGN][CAMPAIGN] 1-3) (Thermal agent T2, 2026-12-01) | The set point flown in each campaign's air, and the calibration made at it ([CAMPAIGN][CAMPAIGN] 1, 2) | The cover's h is off: go to step 8.1 |
| 8.1 | **HEATERS ON. The cover's h,** in still air and then with the fan | Cover on, gaskets and glands fitted, the board on its stand; loops at 65 C; transmit off. 30 min of steady state before each reading. Park at the end | HEATER_MW[0..3] and the air temperature. Then `sim/thermal_layout.py --show <layout> --zone-h L,F` at a few h: take the h whose total power matches ([THERMAL][THERMAL] 6) | Flight h within 10 % of the design's 3.86 W/m2 K (3.84 before the props' foam cut-outs; T2, 2026-12-01); lab still 2.88 ([THERMAL][THERMAL] 6, 10.2). Near the design point the power moves 0.85 W per W/m2 K. With 7.5 W the gate holds up to a flight h of about 4.06 | P2f at or below 4.6 ps over flight h +-10 %; the 7.5 W cap ([THERMAL][THERMAL] 10.2) | Change the foam: the pod's roof stock is 3, 6 and 9 mm; foam-core caps on the ten ports take about 0.10 off h ([THERMAL][THERMAL] 6, 10.2) |
| 8.2 | **HEATERS ON. The calibration fan** | As 8.1, the fan on: its axis along the board, blowing from the cold end, its face 150 mm from the cover's end. Park at the end | A vane anemometer at the cover's middle, 10 mm above the roof; HEATER_MW | 5.5 +- 1 m/s. The heaters' total at steady state within +-15 % of the model's lab-fan value ([PATH_MODEL][PATH_MODEL] 10.4). The model: 3.5-4.3 W over the variants ([THERMAL][THERMAL] 7.1); `build/thermal_layout_revb_cover.json` sums to 3.51 W | The lab's h equal to flight's | Adjust the fan's speed ([PATH_MODEL][PATH_MODEL] 10.4) |
| 8.3 | **HEATERS ON. Warm-up at the cap, the 5 V fuse and the Brain-1's 5 V** | Cover on, a cold start, transmit off. Park at the end | RAIL[0], RAIL_MA[0] and U515's reading; a thermocouple on F401, which is on the tongue outside the cover | A warm-up at the cap draws 1.81 A at the pin on RC3, of which RAIL_MA[0] and F401 see 1.50 A (RC2.1: 1.84 A, all of it). The firmware holds the heaters to 0.9 x F401's hold current at U515's temperature: 7.3 W at 25 C, 5.77 W at 45 C. U515 reads within about 1 C of F401. With the lab fan the model puts U515 at 38.8 C ([THERMAL][THERMAL] 7.1). The 5 V stays inside 4.5-5.5 V ([INTERFACES][INTERFACES] 3.6) | The 5 V budget: 92 % of SYZYGY's 2 A ([THERMAL][THERMAL] 10.2). A tripped F401 also drops the PLL and RF rails ([review A][review A] A11) | The ASMD1206-260 on the same footprint ([THERMAL][THERMAL] 7.1). RC3 feeds the two LDOs ahead of the fuse ([DECISIONS][DECISIONS] A11) |
| 8.4 | **HEATERS ON. The zone at its set point** | Cover on, fan on, loops at 65 C, transmit off. Park at the end | STATUS[5], TEMP[0..3], HEATER_MW[0..3] (`dctx.py pod`). D403 is no help: it is lit whenever the heaters are armed | All four loops within 0.2 C of the set point ([INTERFACES][INTERFACES] 3.2). They settle in about 10 min ([THERMAL][THERMAL] 6). The firmware's model settles within +-0.004 C ([firmware][firmware]) | Every drift figure quoted at the set point | HEATER_GAIN_PCT scales the loops' gains, 10-400 % ([INTERFACES][INTERFACES] 3.6) |
| 8.5 | **HEATERS ON. A heater transistor's tab against the Tj model** (the notes under this table) | Cover on, fan on; one loop held at its mid-current point; the other loops as the firmware runs them. Park at the end | Two fine type K thermocouples, led out under the cover; the supply at the pod's input; HEAT1_I or HEAT4_I | Q501 (group 1): the tab 11-15 K above the board under it. Q504 (group 4, the hottest in the model): 10-14 K. **Stop if a tab passes 125 C** | The junctions: at most 115.7 C (Q501) and 115.5 C (Q504) steady, 134.6 and 141.1 C in the fault bound, against 125 C and 150 C (RC3's gate, `build/rc3/a24s/rc11/release_dry/r1_rehearsal/gates/tj.txt`) | Report it, and lower HEATER_MAX_MW until it is understood |
| 8.6 | **HEATERS ON. The thermometers against the model** | Cover on, fan on, loops at 65 C, transmit on as flown. Park at the end | TEMP[0..3], TEMP_X[0..3] and TEMPX2[0..1] | The hottest critical part in the model is 81.2 C ([THERMAL][THERMAL] 10.1). Nothing reaches the 85 C cut-off ([INTERFACES][INTERFACES] 3.5). **Each sensor:** the TMP117s 65.0 +- 0.2 C (step 8.4); U510 40.2, U511 66.3-68.7, U512 65.7-67.7, U513 36.2-36.4, U514 71.9-74.6 and U515 38.6 C, each widened by 2 C: the TMP1075's 1 C (`datasheets/txt/tmp1075.txt` line 149) and 1 C for the model (an allocation: board 1 confirms it). U413 (43.3 C) and U414 (73.2 C) recorded. The spans are T1's model over the lab's h -25 % to +25 % in this state (`build/thermal_t1/sensors_expected.txt`) | The thermal model behind every drift figure | None named |
| 8.7 | **HEATERS ON. The fan step:** how the board follows a take-off | Flight state; the fan stepped from off to 5.5 m/s and back. Park at the end | DET_A, DET_B, the fold and the eight thermometers, logged | **The loops back within 0.2 C of the set point in 400 s or less (expected 272 s), and "ready to map" (HEAT_STATE[3], grade 1) set within 10 min of the step.** Record the fold back within 0.46 ps (expected by 146 s) and the level within 0.0013 dB (expected by 274 s). The expectations are T1's transient run, ground to hover at 22 C (`build/thermal_t1/transient_rc21_lab22.log`); 400 s is the review's open-loop estimate, with about 160 s for heat to cross 40 mm ([review A][review A] A7) (Thermal agent T2, 2026-12-01) | How long after take-off the calibration holds: only what changes within a map enters the beam ([JACOBS][JACOBS] 2.4) | None named |

**Notes to step 8.5, a heater transistor's tab against the Tj model** (RC3's numbers, 2026-12-24: arithmetic on RC3's gate run of the released
copper, not a measurement).

- **Where, all on the underside** (mm from the board's top-left corner; each drain pour is about 125 mm2), the middle of each tab: Q501 (56.5, 56.0),
  Q502 (32.2, 140.0), Q503 (60.5, 134.4), Q504 (5.5, 58.9).
- **The thermocouples:** a fine type K (0.1 mm or finer) on the tab, or on the pour beside it, under Kapton tape with a dab of thermal paste; the
  tab carries the drain's voltage, so the junction must be insulated from it. A second one on the bottom ground fill about 10 mm away. Lead
  both out under the cover.
- **The point: the loop at its transistor's worst linear point,** half the supply across the string and sense, with a fixed set point (the
  set line's duty), not the closed loop:
  - group 1: I = 3.3 V / (2 x 3.3 ohm) = 0.50 A, HEAT1_I at 0.25 V across its 0.5 ohm, 0.83 W in Q501;
  - groups 2 to 4: I = 5.0 V / (2 x 8.0 ohm) = 0.31 A, HEATn_I at 0.16 V, 0.78 W in the transistor.
- **Log** the supply at the pod's input, HEATn_I and both temperatures, and wait at least 10 minutes for them to settle.
- **The comparison:** the tab sits P x (theta - 15 K/W) above the board under it. The path from tab to board is 18.5 K/W for Q501 and 17.6 for
  Q504 at k(FR4) 0.30, and 13.5 and 12.6 at k 0.54, hence the row's 11-15 K and 10-14 K. The junction is another P x 15 K/W, about 12 K, above
  the tab.
- **Reading it:** a rise inside the range confirms the model. A larger one means that the model is optimistic.

## Phase 9. The coefficients the budgets use

These replace the bounds, the sibling's figures and the assumptions in the budgets with measured values
([review A][review A] A13). One bench set-up serves them all ([consigned][consigned], "What no part fixes";
[JACOBS][JACOBS] 5, H2):

- the cover on, the fan on, the zone regulating;
- a sweep of the set point (SETPOINT at 63, 65 and 67 C, about 10 min to settle at each), or of +2V5_CML;
- the jack read by a VNA, or by a receiver against REF IN, locked to the same reference;
- the eight thermometers, DET_A, DET_B and +2V5_CML logged with every reading.

Every step has **the heaters on and the transmitter on**, and parks at its end. All can run unattended once cabled, but
for 9.3 (optional, on a reworked spare board) and 9.10 (a rework).

| Step | What is measured | State (read it back, log it) | Where, and with what | Pass number (source) | Budget that rests on it | If it fails |
|---|---|---|---|---|---|---|
| 9.1 | **HEATERS ON, TX ON. The NB7V52M's swing against the zone's temperature** | Flight state, one row and one attenuator setting held; SETPOINT stepped | J202 and J302 (FF A, B) and J201 and J301; the VNA or the receiver | At or below the sibling's 0.0013 dB/C: the gated path Ls then holds (0.029 dB on RC2.1 against 0.030 dB). The data sheet's bound is 0.0392 dB/C, which is 0.0255 dB over +-0.65 C ([SIM_PLAN][SIM_PLAN] 5, "Level in the thermal gate"; [consigned][consigned]) | Level, lab to flight: Ls at most 0.030 dB, target 0.013 dB ([SIM_PLAN][SIM_PLAN] 5; [JACOBS][JACOBS] 3, row 15) | Near the bound: a loop sensor at each transmit flip-flop ([SIM_PLAN][SIM_PLAN] 5) |
| 9.2 | **HEATERS ON, TX ON. The NB7V52M's clock-to-Q delay against the zone's temperature** | As 9.1 | The fold (the flip-flop against its sampler; needs gateware not written yet), and the chirp's phase at J201 or J301 against REF IN ([THERMAL][THERMAL] 6, step 6) | The bound is 1.2 ps/C; the sibling's figure is 0.09 ps/C ([THERMAL][THERMAL] 8.1). Put the measured value into `sim/thermal_timing.py`'s TEMPCO. P1 at most 7.0 ps and P2 at most 6.8 ps must then hold; on the bound they are 9.69 and 9.24 ps ([THERMAL][THERMAL] 10.4) | P1 and P2 ([THERMAL][THERMAL] 8.2) | Correct in flight from the zone's sensors ([consigned][consigned], row 4, for the PLL). Otherwise none named |
| 9.3 | **Optional, not pass/fail. HEATERS ON, TX ON. The same swing and delay against +2V5_CML,** a characterisation on a spare board, at the owner's choice | As 9.1 at one set point, the rail at two or three values over 2.45-2.55 V ([consigned][consigned]), which is +-2 % ([JACOBS][JACOBS] 5, H2). RC2.1 has no way to move +2V5_CML: R418 fixes U406 at 2.580 V (17.2 k at the 150 uA that implies). So the rail moves only by a rework of a spare board, R418 swapped (16.5 k for about 2.48 V, 16.9 k for about 2.54 V): a test, not part of any board's assembly. RC3 adds no trim input; its Kelvin taps and NTCs make the rail observable instead | As 9.1 and 9.2; the rail read at TP412 or by U410 | None: record both coefficients. For reference: swing 0.031 dB per % of the supply ([review A][review A] A5); delay, the bound is 164 ps/V ([FRONTEND][FRONTEND] 1.4) | The supply's share of the flip-flop against the sampler, 1.6 ps ([FRONTEND][FRONTEND] 1.4); `sim/pi/jitter.py`'s bound case ([review A][review A] 4) | An LT3045 with an ADR4525B on +2V5_CML if the part is near its bound ([consigned][consigned], row 2). Remote sense at RC3 ([DECISIONS][DECISIONS] A5) |
| 9.4 | **HEATERS ON, TX ON. The LMX2572's delay, REF IN to its output, against its own temperature** | As 9.1 | The chirp's phase at J201 or J301 against REF IN; U514 and the loop sensors for the PLL's temperature | The sibling's figure is 2.5 ps/C: 0.88 deg at 1.5 GHz over +-0.65 C ([consigned][consigned], row 4). P1 at most 7.0 ps must then hold ([THERMAL][THERMAL] 8.2) | P1, the chirp against the GPSDO's time | Correct it in flight from the zone's sensors ([consigned][consigned], row 4) |
| 9.5 | **HEATERS ON, TX ON. Duty-cycle distortion, per comb line,** against the set point and +2V5_CML | Flight state, the pattern running, rows A, B and C in turn | J201 and J301; the receiver against REF IN. A VNA's CW sweep cannot see it | Over the flight's range of zone offsets: at most 0.9 ps in row A, 0.33 ps in B, 0.23 ps in C (the 10^-4 line); ten times these at 0.1 % ([JACOBS][JACOBS] 5, H2). **Row D: at most 0.38 ps at the 10^-4 line (3.8 ps at 0.1 %):** `sim/jacobs_requirements.py`'s duty_cycle() run on row D's own pattern (`sim/patterns_edge/D_3g75.txt`) over CHORD's 300-1500 MHz. The same function gives B 0.33-0.36 ps and C 0.21-0.23 ps, the published figures; with the "designed" pattern row D is 0.44 ps (S5, 2026-12-01) | The one source term that is white in delay ([JACOBS][JACOBS] 3, row 4) | None named. [TO_FETCH][TO_FETCH] V3 asks onsemi for the figure |
| 9.6 | **HEATERS ON, TX ON. Each line's amplitude and phase through the whole path,** against the zone's temperature and the rails | Flight state, each row, one attenuator setting held | J201 and J301 against J202 and J302: the difference is the passive path | Passive path: 0.007-0.010 dB/C, 0.014 at the 95th percentile ([PATH_MODEL][PATH_MODEL], "Temperature"); 0.3 ps/C ([THERMAL][THERMAL] 8.1) | Ls and P2f; [JACOBS][JACOBS] 3, rows 2 and 3 | None named |
| 9.7 | **HEATERS ON, TX ON. The ETC1-1-13 balun's loss and phase against temperature,** 10 MHz to 2 GHz | As 9.1, rows A and D to span the range | J202 and J302, which show the flip-flop and the balun together | Assumed: +-0.001 dB/C and +-0.01 deg/C; +-0.003 dB/C below 30 MHz ([PARTS_STABILITY][PARTS_STABILITY]; [consigned][consigned], row 9) | The passive path's level | None named. [TO_FETCH][TO_FETCH] V2 asks MACOM for its plots |
| 9.8 | **HEATERS ON, TX ON. The GNSS front end's delay against temperature:** the set point stepped 63 to 67 C | Flight state | The fold's time, each lane's carrier phase, and the loop sensors U505 and U508 beside the cans ([FRONTEND][FRONTEND] 6) | Assumed: four SAWs 1.4 ps/C, four LNAs 0.14 ps/C ([THERMAL][THERMAL] 8.1). P2f at most 4.6 ps; it is 3.42 ps worst on RC2.1 with these figures ([THERMAL][THERMAL] 11) | P2f, the thermal gate | Correct in flight from U505 and U508 ([GPSDO_LESSONS][GPSDO_LESSONS] 6) |
| 9.9 | **HEATERS ON, TX ON. The level monitor against temperature and frequency** | Flight state at two set points; a tone at 10, 20, 40 and 100 MHz ([LOW_BAND][LOW_BAND], written for rev A's detector) | DET_A, DET_B; a power meter on J201 and J301 | The ADL5904: +-0.2 dB over -40 to 85 C at -15 dBm, about 0.006 dB over +-2 C ([review A][review A] A4). The monitor's drift target is 0.0043 dB ([SIM_PLAN][SIM_PLAN] 5, path LM) | Carrying the flip-flop's level into flight | Treat the monitor as a health check until RC3's converter ([DECISIONS][DECISIONS] A4) |
| 9.10 | **TX ON. One channel with its flip-flop's feed chokes removed** | One board, one channel reworked: L286-L288 and L289-L291 on channel A (L386-L388 and L389-L391 on B). Transmit on, each row | J202 against J302, and J201 against J301: the reworked channel beside the other | **Drop the chokes at RC3 only if all three hold** on the reworked channel against the other, after taking out the A-to-B difference of step 5.10: **tap and output levels within 0.5 dB in every row; step 9.5's duty-cycle figure within its row's limit; step 5.4's eye window not narrower by more than one step.** 0.5 dB and one step are about twice what reconnecting an MMCX lead repeats to (S5, 2026-12-01; an allocation: board 1 confirms it). The review computes VOL at about VCC - 510 mV without the chokes, inside the data sheet's range ([review A][review A] 2), so the question is level and duty | Whether RC3 keeps ten parts a channel ([DECISIONS][DECISIONS], "flip-flop feed chokes") | Refit the chokes |

## Phase 10. The whole system: calibration and timing

Steps 10.2, 10.4 and 10.5 can run unattended once cabled.

| Step | What is measured | State (read it back, log it) | Where, and with what | Pass number (source) | Budget that rests on it | If it fails |
|---|---|---|---|---|---|---|
| 10.1 | **HEATERS ON, TX ON. The lab calibration per comb line, and how well it repeats** | Flight state: the pattern, row and attenuator setting to be flown; the flight cable and adapter; the fan on. Log S_RX_SEL (`dctx.py rxsel` with no argument, or `dctx.py info`), the fan's speed and the air temperature. Park at the end | J201 and J301 through the flight cable; the receiver against REF IN ([JACOBS][JACOBS] 5, P1; [PATH_MODEL][PATH_MODEL] 10.4) | Two calibrations, with a power cycle between, agree within the lab-to-flight figures: level 0.030 dB (Ls), time 7.0 ps at the jack (P1) ([SIM_PLAN][SIM_PLAN] 5; [THERMAL][THERMAL] 8.2) | The per-line reference that is divided out | Recalibrate each campaign; tie every flight in the field ([JACOBS][JACOBS] 5, P2, P3) |
| 10.2 | **HEATERS ON, TX ON. Steps in the fold when a neighbour changes state** | Flight state; then toggle, one at a time: TX_EN, each channel's row, S_GNSS_EN (`dctx.py gnss off`, then `on`), the other lane, the heater's power. Park at the end | The fold's time ([GPSDO_LESSONS][GPSDO_LESSONS] 4; [FRONTEND][FRONTEND] 6) | **At most 0.1 ps for a toggle that can change within a map (the heaters' power, the other lane),** [FRONTEND][FRONTEND] 4.2's fold term; **the others (TX_EN, the rows, S_GNSS_EN) recorded, each repeating within 0.1 ps** (the split is an allocation: board 1 confirms it). Average 100 s each side: with 0.04-0.07 ps of scatter in 1 s that resolves about 0.01 ps ([FRONTEND][FRONTEND] 1.5). The supply bound is 0.16 ps per mV of +2V5_CML ([GPSDO_LESSONS][GPSDO_LESSONS] 4) | The flip-flop against the sampler, 3.8 ps bound ([FRONTEND][FRONTEND] 1.4) | None named |
| 10.3 | **HEATERS ON, TX ON. The transmit phase against REF IN's amplitude** | Flight state; REF IN stepped: the LBE-1421's normal output against its Low Power Mode (+11 and +6 dBm: [HARNESS][HARNESS]), or a generator inside +6 to +13 dBm. Park at the end | The generator on J101; the chirp's phase at J201. Keep the generator on one side of its range boundary: an SDG1032X's delay jumps about 1.5 ns between 1.6 and 2.0 V ([GPSDO_LESSONS][GPSDO_LESSONS] 8) | **The transmit phase moves at most 1.0 ps for +-1 dB of REF IN about its operating level, and at most 7 ps across +6 to +13 dBm (RC3's range for a sine since 2026-12-29, +16 before; RC2.1's was -4 to +16).** P1's whole budget is 7.0 ps ([THERMAL][THERMAL] 8.2), and 1 ps is a seventh of it. The amplitude-to-phase term is the LMX2572 OSCin's on RC3, which has no squarer, and still the LTC6957-1's on RC2.1, which runs 125 MHz through it. No model of either is held ([TO_FETCH][TO_FETCH]), so board 1 gives the slope in ps/dB. If only the first holds, hold REF IN's level and log it (S5, 2026-12-01) | P1, through the squarer | None named |
| 10.4 | **HEATERS ON, TX ON. The eye seen in flight:** the delay dithered on command | Flight state. Needs gateware and firmware not written yet ([DECISIONS][DECISIONS] A2). Park at the end | SYSREF_DELAY dithered by a few steps; the fold's bit-exact check as the detector; both edges logged | **Both dithered edges within one step (5 ps) of step 5.4's search, with no error in the transmitted pattern over 1000 dither cycles** (the count is an allocation: board 1 confirms it). The step is step 5.5's | The retiming eye through a flight ([review A][review A] A2) | An eye search mid-flight, which costs a gap on both lanes ([GATEWARE][GATEWARE] 9, item 5) |
| 10.5 | **HEATERS ON, TX ON. The clock against a truth:** zero baseline, then a short baseline, against the ground RFSoC | Flight state on the bench or the roof; both ends on LBE-1421s, the RFSoC recording both 125 MHz outputs. Park at the end | The recorded one-bit stream, processed offline (GNSS-SDR, RTKLIB) | **Delta-t from GNSS minus the 125 MHz truth, smoothed to 0.1 Hz with its mean removed, within +-30 ps over 30 minutes:** the worst-case sum in [FRONTEND][FRONTEND] 4.2 as it stood until 2026-12-28 (38 ps now; the limit stands as set). Its rms should be about 12 ps (the RSS then; 14 ps now); over 15 ps rms is investigated, not failed ([FRONTEND][FRONTEND] 6, phase 3; [GATEWARE][GATEWARE] 8; FG2, 2026-12-01) | The timing budget ([FRONTEND][FRONTEND] 4.2: 12 ps RSS and 30 ps worst case when these limits were set, 14 ps and 38 ps for the clock since 2026-12-28) | None named |
| 10.6 | **HEATERS ON, TX ON. The lane-to-lane difference** | As 10.5, both lanes fitted and both antennas up. Park at the end | The two lanes' clock solutions | **Flag when the lane-to-lane difference departs from its calibrated value by more than 10 ps on 100 s averages, or by 5 times its own measured scatter, whichever is larger** (S5, 2026-12-01; an allocation: board 1 confirms it). 10 ps is three times [FRONTEND][FRONTEND] 3.4's 3.2 ps bias target and well above [FRONTEND][FRONTEND] 1.4's 2.2 ps thermal bound. The scatter is not modelled: the first night's data sets it. It is a monitor of the two front ends and antennas ([FRONTEND][FRONTEND] 4.2, 6) | The terms off the pod: antennas, cables | None named |

## Phase 11. Before a flight, and the first flights

| Step | What is measured | State (read it back, log it) | Where, and with what | Pass number (source) | Budget that rests on it | If it fails |
|---|---|---|---|---|---|---|
| 11.1 | **TX ON. Isolation on the drone with the pod fitted;** the F9Ps' C/N0, jamming flags and RTK fix in each row and at each attenuation | The pod on the drone, flight state, each row to be flown. Park at the end | [ISOLATION][ISOLATION]; the F9Ps' own messages | As step 1.7 | The band plan; the F9Ps' RTK fix ([FRONTEND][FRONTEND] 3.5) | As step 1.7 |
| 11.2 | **After any recabling:** each lane's C/N0 and the fold's scatter | Flight state on the ground | The GNSS cables on J701 and J801; the fold | C/N0 as step 6.10; scatter as step 6.9 ([GPSDO_LESSONS][GPSDO_LESSONS] 8) | The antenna cables are the largest drift term off the pod | Reseat or replace the cable |
| 11.3 | **The drone's video channel** | Before the flight | The video transmitter's setting | Below 5850 MHz: the upper 5.8 GHz channels fold onto L1 ([FRONTEND][FRONTEND] 2.6, 6) | The pod's L1 lanes | Change the channel |
| 11.4 | **One attenuator state for the map** | Before the flight | ATTEN_A, ATTEN_B; the telescope's own chain | Intermodulation at the telescope at or below -80 dBc; one state held through a map ([JACOBS][JACOBS] 3, row 19; 5, H6) | The telescope's linearity | Attenuate 20-30 dB near the main lobe ([JACOBS][JACOBS] 3, row 19) |
| 11.5 | **The ground receiver's anti-alias filter** | Before the flight | The ground RFSoC's reference channel; a VNA | At least 20 dB more at 2.5-3.7 GHz ([JACOBS][JACOBS] 5, P8) | Images folding onto other comb lines ([JACOBS][JACOBS] 3, row 18) | None named |
| 11.6 | **TX ON. The source's repeatability between flights:** a hover over a fixed reference at the start, middle and end | In flight | The reference antenna's receiver, line by line | What the maps need: 0.0043 dB (10^-3) or 0.0013 dB (3 x 10^-4) in level, 3 x 10^-4 rad in phase at 150 MHz. The lab figure alone is 0.03 dB ([JACOBS][JACOBS] 3, row 15; 5, P2) | Stitching maps from many flights | Overlapping tracks; element-to-element differencing ([JACOBS][JACOBS] 4.2) |
| 11.7 | **The GNSS antennas' and cables' delay against temperature:** a heated antenna against a shaded one, on a zero baseline | On the ground, flight state | Both lanes' clock solutions | Assumed: 5 ps for the antenna and 3.4 ps for the cable over a flight ([FRONTEND][FRONTEND] 4.2; [GATEWARE][GATEWARE] 9, item 1) | The two largest assumed terms on the drone | None named |
| 11.8 | **TX ON. The flight's Allan deviation, and the phase closure of the near-field to far-field transform** | In flight, with the ground RFSoC | The recorded data | **The drone-minus-ground clock's TDEV at or below 12 ps from 1 s to an hour, and no excursion over 30 ps** ([FRONTEND][FRONTEND] 4.2, 4.4, 4.5: these limits are the budget's totals as they stood until 2026-12-28, 12 ps RSS and 30 ps worst-case sum. The clock's terms now total 14 ps and 38 ps, so the limits are tighter than the model; they stand until the owner resets them). The closure: no document holds a number; the first flights record it ([FRONTEND][FRONTEND] 6, phase 4) | The whole timing budget | None named |

## Pass numbers still to set

Every step has its pass number in its row (7.2 and 7.4 set by the coordinator on 2026-12-01 from T2's proposals;
7.1's 100 Hz from [DECISIONS][DECISIONS] B7). What is still open:

- **Still expected in phase 8:** the level path, with step 9.1's measured swing.
- **Board 1 confirms the allocations,** each marked in its row: 1.1's 10 ps spread; 1.2 and 5.7's drift allowance;
  2.2's factor of 2; 2.3's +-10 %; 3.11's counts; 5.6's counts; 6.5's +-3 dB; 8.6's 1 C for the model; 9.10's 0.5 dB
  and one step; 10.2's split; 10.4's count; 10.6's 10 ps and 5 times the scatter.
- **Set by the first readings:** 4.1's DET_REF offset (traced on 2026-12-24: 28.9 dB); 10.3's
  slope in ps/dB; 10.6's scatter (the first night's data); 11.8's closure (the first flights).
- **4.1's DET_REF number** (REF IN's level - 28.9 dB) was derived at 10 MHz; to re-derive at 125 MHz.

## To add before first power

- **A parked default:** landed 2026-12-01 (FG2). The pod's firmware powers up with the heaters off until commanded,
  with the stored autostart flag CAL_HEAT_AUTO (step 2.6), and the arm line holds them off on a blank pMCU. The first-power
  rule stands (phase 2).
- **An identify command, one indication of the parked state, and a command that fires the watchdog:** settled
  2026-12-01 (FG2). `gateware/sw/podi2c.py`'s identify() and fire_watchdog() (steps 3.1, 3.9); HEAT_STATE[7].
- **Where a bench 5 V is fed** (step 2.6): settled 2026-12-01. TP408, which is on +5V after F401 and R497 (the netlist), at a 0.5 A limit; the step says what that bypasses.
- **A far-end flight bracket,** 100 kN/m a hole or stiffer ([HARNESS][HARNESS] "Mounting"; none is drawn; step 7.1).
- **FG2's IMU capture command** for U414's spectrum (step 7.3). Not in the firmware yet.
- **Gateware:** the GNSS capture, the fold, the delay dither and the CDR hold (steps 5.9, phase 6, 7.4, 9.2, 9.8,
  phase 10). The drive of S_RX_SEL and S_GNSS_EN is in (`dctx.py rxsel`, `dctx.py gnss`; FG2, 2026-12-01).
- **REF_MON at 125 MHz** (step 4.2):
  - **Gateware: written, not yet run on a board** (FG2, 2026-12-01). S_REF_MON now clocks its own Gray counter through
    a BUFG (rtl/refmon_trig.v; S8 since RC3's pins). The testbench counts 10, 125.01 and 200 MHz exactly, and the
    Vivado builds of 2026-12-01 22:07 and 2026-12-08 (RC3's pins) meet timing with that clock constrained at 200 MHz.
  - **RC3's feed:** a low-pass near 8 MHz, fixed in rc3_8 by a 12 pF speed-up capacitor across R149 (approved).
  - Until a board shows both working, step 4.2 runs on a lab 10 MHz.
- **A phase-detector spur at 1562.5 MHz, inside BeiDou B1I** (FG2, 2026-12-01). The LMX2572's phase detector runs at
  62.5 MHz on the pod and 31.25 MHz on the ECP5 with the 125 MHz reference, and both have a harmonic at 1562.5 MHz.
  The phase detector can't run at the full 125 MHz. SYNC mode, which the pod's SYSREF and the ECP5's channel
  divider need, sets PLL_N to N'/2, so that would give 15 on the pod and 20 on the ECP5, under the data sheet's
  integer-mode minimum (Table 3: 20 below 4 GHz, 24 above). On the ECP5 it would also miss the loop's charge-pump
  match. **Measurement to add to phase 6:** the spectrum at each GNSS input (J701, J801; **through a DC block:** 3 V on them) from 1555 to 1570 MHz, in a
  1 kHz RBW, transmit on and off, PLL locked to 125 MHz. Compare any line at 1562.5 MHz with the F9P's
  continuous-wave jamming tolerance on B1I: its jamming indicator (MON-RF jamInd) and its B1I C/N0 with the pod
  powered and running against unpowered, the same sky. No pass number is set yet: S6 proposes one from the coupling
  model.
- **Pictures.** The rule asks for a thumbnail from the 3D render beside each place a step names (CLAUDE_PCB.md
  section 9). None is here yet.

## Dead on arrival: each risk, and the step that retires it

| Risk | From | Step that retires it | Fallback |
|---|---|---|---|
| A part turned, off its pads or missing: 119 placements carry a predicted rotation that nobody has read in a preview, and three part numbers have no land drawing at JLCPCB | [release notes][release notes]; [review B][review B] 6 | 2.1 | Rework before power |
| A short on a supply pin of J1 | CLAUDE_PCB.md section 9 | 2.2 | Do not mate with a Brain-1 |
| The heaters on by themselves while the pMCU is blank, in reset or in its bootloader, with no cut-off: the arm line should prevent it, and has never been seen to | [blockers][blockers]; [INTERFACES][INTERFACES] 3.5 | 2.3 to 2.6, then 3.3 and 3.4 | 3.3 V alone first, both supplies limited |
| A rail outside its load's range: +2V5_CML has 24 mV and 11 mV of margin at its corners, as RC2.1 had it; RC3 senses at the plane | [SIM_PLAN][SIM_PLAN] 5, rule (b); [review B][review B] B6; [release notes][release notes] | 2.3, 2.7, 5.3 | R418's value |
| The pMCU cannot be flashed or reached: the bootloader's address, a stall with the detectors on its pins, the I2C timing | [firmware][firmware] | 2.4, 3.1, 3.11, 3.12 | J403 with the Tag-Connect cable |
| A telemetry chip silent: U412 became an ADS7128 on 2026-11-27 | [release notes][release notes] | 3.2 | None named |
| The heaters start at every power-up, and the firmware has never run on the chip | [firmware][firmware]; [INTERFACES][INTERFACES] 3.6 | 2.6, 3.1, 3.8, 3.9, 3.10 | Park as the first write |
| A heater loop short of full scale, or ringing, at a low 5 V | [THERMAL][THERMAL] 11 | 3.6 | None named |
| No lock: no reference on J101, or a wrong divider for the 117.1875 MHz | [GPSDO_LESSONS][GPSDO_LESSONS] 3; [firmware][firmware] | 4.1, 4.3, 4.6 | None named |
| A wrong-frequency lock from a stored 100 MHz CAL_REF_MHZ: a 125 MHz input locks the VCO at 4.6875 GHz | [HARNESS][HARNESS]; `firmware/src/config.h` | 4.3 | CAL_REF_MHZ back to 125, or erased, before flight |
| The GTP does not lock at 117.1875 MHz, or P2C_CLK is poor without termination | [gateware][gateware] 8 | 4.7 | P2C_CLK's common mode within 0.3-1.5 V |
| No eye window that both lanes share | [review A][review A] A1 | 1.1, 5.4, 5.6 | A per-lane phase trim. The lane match at RC3 |
| The eye drifts shut in flight | [review A][review A] A2 | 1.2, 5.7, 10.4 | The dither. An eye search mid-flight |
| The mux or an RX lane misbehaves | [FRONTEND][FRONTEND] 6 | 5.2, 5.8, 6.11 | S_RX_SEL low returns to loopback. The samplers can be left unfitted |
| A row detuned by the layout | [PATH_MODEL][PATH_MODEL] 9 | 5.12, 5.14 | Refit the values through the as-laid model |
| The 73 dB chain oscillates | [FRONTEND][FRONTEND] 6 | 1.6, 6.2 | The pad's value (R701-R703, R801-R803). The frame's lid. S_GNSS_EN proves it |
| The NB7V52M's threshold or resolution is worse than inferred | [FRONTEND][FRONTEND] 6 | 1.4, 6.7 | More level from the pad. The injection doubles as an offset probe |
| The transmitter leaks into the front end above the target | [FRONTEND][FRONTEND] 6 | 6.4 | The fold measures it. The TX-synchronous canceller. A frame lid |
| The loop through the air biases the clock | [FRONTEND][FRONTEND] 6 | 6.12, 10.6 | Lower the gain with the pad |
| The drone's own 5.8 GHz video lands on L1 | [FRONTEND][FRONTEND] 6 | 11.3 | Video channels below 5850 MHz |
| The drone's own F9Ps are jammed in rows C and D | [FRONTEND][FRONTEND] 3.5 | 1.7, 11.1 | Attenuate. L1 only on the F9Ps |
| A bending mode in the motor band | [review B][review B] B7 | Phase 7 | A mid-span support in the cover |
| The cover's h off the design's, so the zone runs out of heater power | [THERMAL][THERMAL] 6 | 8.1, 8.2, 8.4 | Change the foam |
| F401 trips in a warm-up (RC3: only the heaters stop, U404 and U405 are fed ahead of it; RC2.1: the PLL and RF rails go too) | [THERMAL][THERMAL] 7.1; [review A][review A] A11 | 8.3 | The ASMD1206-260 on the same footprint |
| A heater transistor hotter than its model | [THERMAL][THERMAL] 11 | 8.5 | Stop at a tab of 125 C. Lower HEATER_MAX_MW |
| The level drifts lab to flight by more than the gate | [review A][review A] A3 | 9.1, 9.6, 10.1 | A loop sensor at each transmit flip-flop. Field ties |

[REVIEW_PATHS]: ../design_reviews/2026-12-24_Claude-Opus-5.5_signal-paths/REPORT.md
