# DroneChirp-TXR

*Make a chirp out of a Zynq FPGA transceiver for radio telescope calibration.*

**A drone-borne calibration transmitter for radio telescopes, built as a SYZYGY pod for the Opal Kelly Brain-1.**

Telescopes after faint, spectrally smooth signals (the 21 cm line, reionisation, intensity mapping) need their beams
and bandpasses known to a part in a thousand or better. A drone flying a known broadband signal over the array can map
them, if the signal radiated in flight is the one measured in the lab and its emission time is known. This board is
built for those two conditions:

- **A one-bit transmitter, retimed.** The Brain-1's two transceiver lanes play designed one-bit patterns at 3.75 Gb/s.
  The pod retimes every bit on a GPS-disciplined 3.75 GHz clock, so the FPGA decides only which bit comes next.
- **Four switched bands, 10 MHz to 1.875 GHz,** on each of two channels, with a level monitor and a step attenuator.
- **A heated zone.** Everything that sets the signal's level, shape or delay is held at one set point under a
  printed, foam-lined cover, in the lab and in flight. The set point is chosen for each campaign from the flight air
  ([docs/CAMPAIGN.md](docs/CAMPAIGN.md)).
- **GNSS on the same clock.** Two GNSS L1 front ends are sampled on the clock edges that launch the signal, which ties
  its emission time to GNSS time.

The first target is CHORD, then CHIME, the low-frequency arrays and DSA-2000. A sister board,
[DroneChirp-ECP5](https://github.com/gallicchio/DroneChirp-ECP5), does the same job on one board.

![The pod, isometric](docs/images/readme/pod_iso.png)

| Top | Bottom |
|---|---|
| ![The pod's top side](docs/images/readme/pod_top.png) | ![The pod's bottom side](docs/images/readme/pod_bottom.png) |

*Release candidate 2.1, the last fully routed board: 80 x 155.5 mm, six layers, 824 parts. It will not be ordered.
RC3, 6 mm longer at the cold end (80 x 161.5 mm, the same six layers), replaces it; these renders are not of it yet. The tongue on the left plugs into the Brain-1. The two outputs, REF IN and PPS IN are on the far
edge, and the two GNSS inputs are on the long edges. Parts with no 3D model (the shield-can clips, the SAW and ceramic
filters, the band switches) show as bare pads.*

| The cover | In section |
|---|---|
| ![The cover over the board](docs/images/rc3/mech/cover_assembly.png) | ![Sections through the cover](docs/images/rc3/mech/cover_sections.png) |

*RC3's cover: two printed PETG shells with foam inside close over the heated zone. Capped ports let the test points
and the programming header be reached with the cover on ([mech/README.md](mech/README.md)).*

## How it works

![The pod in one picture: the Brain-1's FPGA, the transmit flip-flop, filters, the clock, the GNSS flip-flop, the heated zone](docs/images/tutorial/overview.png)

**The FPGA decides which bit. One clock decides when.**

1. **The pattern** sits in the FPGA's memory on the Brain-1: 6,000 bits, played round and round at 3.75 Gb/s. A
   waveform that repeats exactly every 1.6 µs has power only at multiples of 625 kHz, so the pod radiates a comb of
   exact lines, all at once. The bits are chosen so that the lines in the wanted band are equal and the error lies
   outside it.
2. **A flip-flop** on the pod takes each bit again on an edge of a 3.750 GHz clock, which a synthesizer makes from the
   drone's GPS-steered oscillator (30 x 125 MHz). From here on the signal's timing is the clock's, not the FPGA's.
3. **One of four filter rows** keeps the band a telescope wants and removes the copies that a one-bit signal has near
   the bit rate and its multiples.
4. **A second flip-flop of the same kind, on the same clock edges,** samples the sky's navigation satellites in one
   bit. A faint copy of the transmit bits goes into that same sampler. One stream of samples then gives both the time
   by the satellites and the moment the pattern left, with no cable, mixer or second clock between the two.
5. **A heated zone** holds every part between the clock and the jack at one set point, in the lab and in flight.

Each of these is one step of the tutorials in the sister board's README:
[the method, the transmitter, and knowing when](https://github.com/gallicchio/DroneChirp-ECP5#how-it-works-three-tutorials).
Each step there starts from the idea, with a short animation for someone who meets it for the first time (what a comb
is, how two levels make a spectrum, a flip-flop, a phase-locked loop, a correlation), and then gives that board's numbers.
They are worked at that board's 5 Gb/s, where a bit lasts 200 ps; here it lasts 267 ps, and the comb's period and
spacing are the same. The picture is drawn by `tutorial/fig_overview.py` in that repository.

## The schematic, sheet by sheet

![The launch of channel A, as drawn on the signal sheet](docs/images/readme/sch_flipflop_A.png)

*From the signal sheet: one edge of the 3.75 GHz clock lets a bit of channel A go.*

Every section stands in a frame whose heading gives the signal's way through it, and beside the circuit are
boxes: **blue** says why the section is there or is made this way, **yellow** which part was chosen and what it can do,
**green** the level to expect, **pink** what to take care of.
All six pages are in [one PDF](docs/images/sch/DroneChirp-TXR_schematic.pdf). They show the circuit of RC3.2 (netlist revision 11).

The boxes say what each circuit is *for*. Three of those functions have no finished code:

- **recording the satellites' samples in flight:** the logic that reduces them is written and simulated bit for bit, but it is
  not in the gateware yet, and the program that stores them is not written
  ([`docs/gnss_timing/GATEWARE.md`](docs/gnss_timing/GATEWARE.md));
- reading the two satellite receivers over I2C (the same document);
- talking to the autopilot ([`docs/MAVLINK.md`](docs/MAVLINK.md) is a specification).

| Sheet | What it does | Questions its boxes answer |
|---|---|---|
| [The block diagram](docs/images/sch/root.png) | every sheet as a box, every signal between them as a wire | what the board does; how to follow one bit through it |
| [Signal](docs/images/sch/signal.png) | the reference times thirty, two flip-flops, two outputs | why a flip-flop outside the FPGA; why a phase-locked loop; why copper stubs; why throw 10 dB away |
| [Bands](docs/images/sch/bands.png) | four filters a channel between two switches | why filter at all; why a switch at both ends; which telescopes use which row |
| [GNSS](docs/images/sch/gnss.png) | two satellite antennas, split, powered, and sampled in one bit on the transmit clock | why a flip-flop is the receiver; why our own chirp is injected into it; why a splitter on the board |
| [Heat](docs/images/sch/heat.png) | eight thermometers, four heaters | why heat the timing parts; why a steady current; how it is safe without firmware |
| [Control](docs/images/sch/control.png) | the plug to the Brain-1, the supplies, the pod's own small processor | why a plug-in board; why no word means no transmission; why three readings of each level |

## Specifications

Every number is a simulation or an estimate. No board has been built, so the measured column is empty.

| | Target | Simulated (where it comes from) | Measured |
|---|---|---|---|
| Bands, two channels | 10 MHz to 1.875 GHz | A 10-350, B 200-1100, C 650-1875, D 200-1500 MHz, its last 50 MHz 3 to 6 dB weaker (`sim/integrated_filters/`) | TBD |
| Output at the jack | none set | -16.7 dBm typical; attenuator 0-31.75 dB in 0.25 dB steps (`sim/budget.py`) | TBD |
| Emission above the band, 3.7-12 GHz | 40 dB below the in-band level | at least 66.7 dB below, worst of 300 boards, on bank A's EM-solved copper of 2026-11-26, which RC3 keeps unchanged (RC3_PLAN D8; [PATH_MODEL](sim/PATH_MODEL.md) 11.12) | TBD |
| Chirp time against the GNSS samples, lab to flight | 4.6 ps, a gate that ranks layouts | **Computed without the four side jacks inside the zone; with them it is 12.2 ps worst even in foam sleeves, at the campaign rule's set point ([THERMAL](docs/THERMAL.md) 17, 2026-12-29).** simulated on the release candidate as laid, 2026-12-17: 2.19 ps nominal, 2.53 ps worst ([DETAILS](docs/DETAILS.md), "Timing drift"); the campaign's seven air temperatures, -20 to +40 C, give 0.82 to 2.07 ps. The planned board of 2026-12-10 had read 3.36 and 4.15 ps | TBD |
| Level at the jack, lab to flight | 0.013 dB | **Computed without those four jacks; with them, in sleeves, 0.050 dB (the same section).** 0.015-0.017 dB on published coefficients; up to 0.08 dB if the flip-flop's swing drifts at its data-sheet bound, 0.02 dB once the thermometer under each flip-flop corrects it (the same run; RC2.1: 0.03 and 0.14 dB) | TBD |
| Transmit eye at the retiming flip-flops | an open window | a 63 ps window, 32 ps each side of the flip-flop's setup + hold, worst case on both lanes as laid (`sim/serdes_eye.py` on RC2.1) | TBD |
| Transceiver reference at the GTP | 350 mV p-p (DS187) | 1.8-2.3 dB over the GTP's 350 mV at the buffer's minimum output, 4.7-5.2 dB typical (`sim/refclk_zdiff.py` on RC2.1) | TBD |
| GNSS chain | none set | 62.4 dB of gain as built, with its 10 dB pad; noise figure 2.28 dB (`sim/gnss_chain.py` on RC2.1's input copper, which RC3 keeps; rerun 2026-12-09) | TBD |
| Heater power | 9.98 W available: 7.5 W from 5 V (groups 2-4), 2.48 W from 3.3 V (group 1) | **Computed without those four jacks; with them two loops sit at their limit (the same section).** 6.83 W in prop wash with the zone at 65 C, 7.29 W at flight h +10 % (RC3's planned board, placement 9e: build/rc3/gates/therm_pb13/p2f.json, 2026-12-10; [THERMAL](docs/THERMAL.md) 12) | TBD |
| Set point, per campaign | the rule in [CAMPAIGN](docs/CAMPAIGN.md) | RC2.1: flight air + 48 C until bring-up step 3.6 measures +5V under heater load (then CAMPAIGN's table); RC3: flight air + 55 C; both held between 25 and 65 C; above 36 C air, flight air + 29 C, up to 70 C; calibrate at the set point you will fly | n/a |
| Power | within SYZYGY's 2 A a pin; the 3.3 V pin 1.6 A or less at full heat | at most 13.9 W: 5 V 1.81 A with 7.5 W of heater, 3.3 V 1.45 A with 2.48 W of heater (RC3; build/budget.json, 2026-12-09) | TBD |
| First bending mode, cover on | 100 Hz or more (DECISIONS B7) | 131-175 Hz as built on RC3's 161.5 mm board and cover (`mech/modes.py`, docs/images/rc3/mech/modes_rc3.txt, 2026-12-09), **if the far-end lugs are fixed to the airframe with a stiffness of at least 100 kN/m per hole** (metal standoffs on a 3 mm aluminium bracket, for example: [HARNESS](docs/HARNESS.md), "Mounting"); without the lugs tied down, 54-92 Hz | TBD (the tap test, bring-up phase 7) |
| Mass | none set | the board about 87 g ([BOARD_COMPARISON](docs/BOARD_COMPARISON.md), an estimate); RC3's cover and foam 67.6 g (`mech/check_cover.py`: docs/images/rc3/mech/check_cover_rc3.txt); about 220 g flying with the Brain-1 | TBD |
| Cost | none set | $1,994-2,139 at JLCPCB for five boards with two assembled; $3,669-3,814 for five assembled, $11,766-12,063 for twenty (computed from JLCPCB's prices of 2026-12-24 with the parts as ordered: build/COST_ESTIMATE.md) |

Each row's method and caveats are in [docs/DETAILS.md](docs/DETAILS.md).

## Gallery

| | |
|---|---|
| ![Channel A's filter rows](docs/images/readme/closeup_rows_A.png) | ![GNSS lane 0's front end](docs/images/readme/closeup_gnss_A.png) |
| *Channel A's four filter rows between its two band switches, U206 and U207 (turned 90 degrees from the renders above).* | *One GNSS front end, its jack and its two shield cans, closed. Inside them are four amplifiers and filters; the one-bit sampler is just out of frame.* |
| ![The heater sheet of the schematic](docs/images/sch/heat.png) | ![The stub section in a 3D field solve](docs/images/sim/section_12g_pod.png) |
| *The heater sheet of the schematic: the four heater loops, each a string of five 2512s, a BUK98150-55A and a 0.5 ohm sense; group 1 runs from 3.3 V.* | *The output's stub section in a 3D field solve (openEMS), against its circuit model.* |
| ![What CHIME and CHORD would see](docs/images/patterns_instrument/telescope_weighted.png) | ![The transmit path to 12 GHz](docs/images/sim/tx_path_12g_s.png) |
| *Three ways to design a one-bit pattern, judged by what each telescope's front end and sampling fold into its band. For CHIME (row B, top), the design weighted by CHIME's own filter and sampling cuts the aliased power from -20 to -49 dB. For CHORD (row D, bottom), all three are near -70 dB. The two telescope-weighted patterns are 9,600 and 19,200 bits long, and the pod's gateware plays 6,000-bit patterns only (`gateware/rtl/dctx_top.v`, `NW = 300` words): they are designs that wait for the pattern length to become a register, as it is on the sister board.* | *Each band's path to 12 GHz as laid, with the spread of 300 simulated boards.* |

## Before you connect a cable

- **The antenna jacks are power supplies.** ANT A and ANT B (J701 and J801, printed `3V OUT`) give out about 3.2 V DC, up to 110-150 mA,
  whenever the pod has 3.3 V, whatever the software does. They do so with the pod switched off too, if a powered GNSS receiver is on the
  UBLOX jack beside them. **Put a DC block on the jack first,** before a generator, an analyzer, a network analyzer, an amplifier or a
  load. Only an antenna made for 3 V goes on without one. With a receiver that feeds 5 V on the UBLOX jack, the antenna jack
  goes to about 4 to 5 V, the pod on or off: an antenna for 3 V only must not be on that side.
- **The two transmit outputs and the test jacks take no power in,** and each input has a limit: rules 4 to 6 of
  [docs/BRINGUP.md](docs/BRINGUP.md) and the tables of [docs/HARNESS.md](docs/HARNESS.md).
- **The HEAT light means that the heaters may run, not that they do.** The underside can be at 100 C.

## Status

**RC3.2 is routed and could be ordered once its parts are bought (2026-12-24). Nothing has been ordered, built or measured.** RC3 was a pass
through the generator with a full re-route ([docs/RC3_PLAN.md](docs/RC3_PLAN.md)): 995 parts, 662 nets, none open. RC3.1 is RC3 without one
+5 V via that lay under a jack's grounded body, and without one capacitor that stood under a cable's plug. RC3.2 corrects the pads of six
filters, which stood half off them: **RC3 and RC3.1 must not be ordered.**
- Its JLCPCB package is in [mfg/release/](mfg/release/). Every gate that must pass before a release passes, and for each gate a
  planted fault shows that it can fail ([RELEASE_NOTES.md](mfg/release/RELEASE_NOTES.md)).
- [docs/NEW_RULES_2026-12-24.md](docs/NEW_RULES_2026-12-24.md) holds the board against the 509 rules that our other boards taught
  between 2026-12-22 and 2026-12-24. The order's papers, the parts list, the firmware and one via were changed after it.
- The firmware and the gateware have run in simulations only.
- What is open, and what only the owner can decide, is at the top of [docs/HANDOFF.md](docs/HANDOFF.md).

First power will be 3.3 V alone with the cover off ([docs/BRINGUP.md](docs/BRINGUP.md)).

## Read more

| | |
|---|---|
| [docs/DETAILS.md](docs/DETAILS.md) | everything this page leaves out: the full specification table, more figures, where each part of the design stands |
| [PLAN.md](PLAN.md) | the design and the argument for it |
| [docs/INTERFACES.md](docs/INTERFACES.md), [docs/HARNESS.md](docs/HARNESS.md) | pins, registers, protocols, and every cable to the drone |
| [docs/LAYOUT.md](docs/LAYOUT.md), [docs/THERMAL.md](docs/THERMAL.md) | the floorplan and how the routed board is rebuilt; the heaters and the cover |
| [docs/SIMULATION_PLAN.md](docs/SIMULATION_PLAN.md), [sim/PATH_MODEL.md](sim/PATH_MODEL.md) | what was simulated, and the results |
| [docs/gnss_timing/](docs/gnss_timing/) | the GNSS front end and the timing budget |
| [docs/BRINGUP.md](docs/BRINGUP.md) | the measurements to make on the first board |
| [docs/review/](docs/review/), [docs/CLAUDE_PCB_AUDIT.md](docs/CLAUDE_PCB_AUDIT.md) | two independent reviews with the decisions taken, and the audit against our own design rules |
| [docs/BOARD_COMPARISON.md](docs/BOARD_COMPARISON.md) | this board beside DroneChirp-ECP5 |
| [docs/TO_FETCH.md](docs/TO_FETCH.md) | what only a person can get or confirm |
| [`gen/`](gen/), [`tools/`](tools/), [`sim/`](sim/), [`mech/`](mech/), [`firmware/`](firmware/), [`gateware/`](gateware/) | the generator that makes the board, its checks, the simulations, the cover, the pMCU firmware and the Brain-1 gateware |

## Design rules

The documents and code here cite `CLAUDE_PCB.md` by section number. That file is now
[ai-pcb-design](https://github.com/gallicchio/ai-pcb-design), a public guide to the lessons of
these boards; its [LEGACY.md](https://github.com/gallicchio/ai-pcb-design/blob/main/LEGACY.md)
says where each old section went.

## Credits and licence

Designed by Jason Gallicchio and Claude (Anthropic). Every prompt and response is in
[CLAUDE_CODE_CHAT.md](CLAUDE_CODE_CHAT.md).

Hardware (the KiCad design, manufacturing files, the cover, drawings and renders): CERN-OHL-P-2.0,
[LICENSE-HARDWARE.txt](LICENSE-HARDWARE.txt). Software and the documentation text: MIT, [LICENSE](LICENSE).

---

Questions, ideas or collaboration: Jason Gallicchio, jason@hmc.edu
