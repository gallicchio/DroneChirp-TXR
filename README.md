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
RC3, 6 mm longer at the cold end (80 x 161.5 mm, the same six layers), replaces it, and these renders will be replaced
once RC3 is routed. The tongue on the left plugs into the Brain-1. The two outputs, REF IN and PPS IN are on the far
edge, and the two GNSS inputs are on the long edges. Parts with no 3D model (the shield-can clips, the SAW and ceramic
filters, the band switches) show as bare pads.*

| The cover | In section |
|---|---|
| ![The cover over the board](docs/images/revb/mech/cover_assembly.png) | ![Sections through the cover](docs/images/revb/mech/cover_sections.png) |

*Two printed PETG shells with foam inside close over the heated zone. Capped ports let the test points and the
programming header be reached with the cover on ([mech/README.md](mech/README.md)).*

## Specifications

Every number is a simulation or an estimate. No board has been built, so the measured column is empty.

| | Target | Simulated (where it comes from) | Measured |
|---|---|---|---|
| Bands, two channels | 10 MHz to 1.875 GHz | A 10-350, B 200-1100, C 650-1875, D 200-1500 MHz (`sim/integrated_filters/`) | TBD |
| Output at the jack | none set | -16.7 dBm typical; attenuator 0-31.75 dB in 0.25 dB steps (`sim/budget.py`) | TBD |
| Emission above the band, 3.7-12 GHz | 40 dB below the in-band level | at least 66.7 dB below, worst of 300 boards ([PATH_MODEL](sim/PATH_MODEL.md) 11.12) | TBD |
| Chirp time against the GNSS samples, lab to flight | 4.6 ps, a gate that ranks layouts | 2.5 ps nominal, 3.4 ps worst (`sim/thermal_timing.py`; [THERMAL](docs/THERMAL.md)) | TBD |
| Level at the jack, lab to flight | 0.013 dB | 0.02-0.03 dB on published coefficients; up to 0.14 dB if the flip-flop's swing drifts at its data-sheet bound (`sim/thermal_timing.py --level`) | TBD |
| Transmit eye at the retiming flip-flops | an open window | a 63 ps window, 32 ps each side of the flip-flop's setup + hold, worst case on both lanes as laid (`sim/serdes_eye.py` on RC2.1) | TBD |
| Transceiver reference at the GTP | 350 mV p-p (DS187) | 1.8-2.3 dB over the GTP's 350 mV at the buffer's minimum output, 4.7-5.2 dB typical (`sim/refclk_zdiff.py` on RC2.1) | TBD |
| GNSS chain | none set | 62.5 dB of gain as built, with its 10 dB pad; noise figure 2.35 dB (`sim/gnss_chain.py`) | TBD |
| Heater power | 7.5 W available | 6.9 W in prop wash ([THERMAL](docs/THERMAL.md) 10) | TBD |
| Set point, per campaign | the rule in [CAMPAIGN](docs/CAMPAIGN.md) | RC2.1: flight air + 48 C until bring-up step 3.6 measures +5V under heater load (then CAMPAIGN's table); RC3: flight air + 55 C; both held between 25 and 65 C; above 36 C air, flight air + 29 C, up to 70 C; calibrate at the set point you will fly | n/a |
| Power | within the SYZYGY 5 V supply | at most 11.6 W: 5 V 1.84 A with 7.5 W of heater, 3.3 V 0.72 A (build/budget.json) | TBD |
| First bending mode, cover on | 100 Hz or more (DECISIONS B7) | 137-182 Hz as built (`mech/modes.py`), **if the far-end lugs are fixed to the airframe with a stiffness of at least 100 kN/m per hole** (metal standoffs on a 3 mm aluminium bracket, for example: [HARNESS](docs/HARNESS.md), "Mounting"); without the lugs tied down, 60-105 Hz | TBD (the tap test, bring-up phase 7) |
| Mass | none set | the board about 85 g; the cover and foam 67.2 g; about 216 g flying with the Brain-1 (`mech/check_cover.py`; [BOARD_COMPARISON](docs/BOARD_COMPARISON.md)) | TBD |
| Cost | none set | $1,851-1,995 at JLCPCB for five boards with two assembled; $3,475-3,620 for five assembled, $11,190-11,481 for twenty (build/COST_ESTIMATE.md) | n/a |

Each row's method and caveats are in [docs/DETAILS.md](docs/DETAILS.md).

## Gallery

| | |
|---|---|
| ![Channel A's filter rows](docs/images/readme/closeup_rows_A.png) | ![GNSS lane 0's front end](docs/images/readme/closeup_gnss_A.png) |
| *Channel A's four filter rows between its two band switches, U206 and U207 (turned 90 degrees from the renders above).* | *One GNSS front end, its jack and its two shield cans, closed. Inside them are four amplifiers and filters; the one-bit sampler is just out of frame.* |
| ![The heater sheet of the schematic](docs/images/sch/heat.png) | ![The stub section in a 3D field solve](docs/images/sim/section_12g_pod.png) |
| *One of the six schematic sheets: the four heater loops.* | *The output's stub section in a 3D field solve (openEMS), against its circuit model.* |
| ![What CHIME and CHORD would see](docs/images/patterns_instrument/telescope_weighted.png) | ![The transmit path to 12 GHz](docs/images/sim/tx_path_12g_s.png) |
| *Three ways to design a one-bit pattern, judged by what each telescope's front end and sampling fold into its band. For CHIME (row B, top), the design weighted by CHIME's own filter and sampling cuts the aliased power from -20 to -49 dB. For CHORD (row D, bottom), all three are near -70 dB.* | *Each band's path to 12 GHz as laid, with the spread of 300 simulated boards.* |

## Status

**RC3 is the board to be ordered, and it is being routed (2026-12-09).** It is a pass through the generator with a
full re-route ([docs/RC3_PLAN.md](docs/RC3_PLAN.md)).
- Its plan (supply rails, transceiver lanes and hand-planned rows) passes its heater-temperature and thermal-timing
  gates, and its voltage-drop gate on every rail but +3V3_PLL (1.21 % against 1 %), which the next plan fixes.
- The best routed board so far has 4 nets left in pieces (KiCad's count). A new plan with fixes for most of
  them is being routed in a fresh campaign.
- Still to do: close the routing, then the finish (ground stitching, the lane match, silk, the cover) and the gates
  RC3 must pass. Progress is in [docs/LAYOUT.md](docs/LAYOUT.md).

Release candidate 2.1's JLCPCB package is in [mfg/release/](mfg/release/) and passes every release gate, but it will
not be ordered. Nothing has been ordered, built or measured. First power will be 3.3 V alone with the cover off
([docs/BRINGUP.md](docs/BRINGUP.md)).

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

## Credits and licence

Designed by Jason Gallicchio and Claude (Anthropic). Every prompt and response is in
[CLAUDE_CODE_CHAT.md](CLAUDE_CODE_CHAT.md).

Hardware (the KiCad design, manufacturing files, the cover, drawings and renders): CERN-OHL-P-2.0,
[LICENSE-HARDWARE.txt](LICENSE-HARDWARE.txt). Software and the documentation text: MIT, [LICENSE](LICENSE).

---

Questions, ideas or collaboration: Jason Gallicchio, jason@hmc.edu
