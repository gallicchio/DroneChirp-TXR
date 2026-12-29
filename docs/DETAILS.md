# DroneChirp-TXR in detail

*Everything the [README](../README.md)'s first page leaves out: the full status, the specifications row by row with
where each number comes from, the gallery with its captions, how the board is made, and where each part of the design
stands. It was the README itself until 2026-12-01, when the first page was cut down to an introduction; nothing was
dropped on the way here.*

**A drone-borne calibration transmitter for radio telescopes, built as a SYZYGY TXR-2 pod for the Opal Kelly Brain-1
(Zynq 7012S).** The Brain-1's two GTP lanes play designed one-bit patterns at 3.75 Gb/s. On the pod, every bit is retimed
in an NB7V52M flip-flop clocked by a 3.75 GHz PLL locked to a GPSDO, so the FPGA decides only which bit comes next. Each
channel then runs through one of four switched filter rows (10 MHz to 1.875 GHz), a stub section, a level monitor, a step
attenuator and a 10 dB pad to an SMA. Two GNSS L1 front ends sample in one bit on the same clock edges that launch the
signal, so its emission time is tied to GNSS time. Everything that sets the signal's level, shape or delay sits in a
heater-regulated zone under a printed, foam-lined cover. The first target is CHORD, then CHIME, the low-frequency
arrays (EDGES, MIST, PRIZM, REACH, SARAS, HERA, OVRO-LWA, ALBATROS) and DSA-2000. A sister board,
DroneChirp-ECP5 (its own repository, github.com/gallicchio/DroneChirp-ECP5), does the same job on one board with a
Lattice ECP5-5G.

## Status

**Status (2026-12-18): release candidate 3 is the board to order, and it is the board in hardware/.** RC3 is a pass
through the generator with a full re-route ([docs/RC3_PLAN.md](RC3_PLAN.md); the decisions in
[docs/review/DECISIONS.md](review/DECISIONS.md), "The pod's RC3"):
- **Schematic:** the frozen netlist rc3_11 (build/rc3/frozen_hw_rc3_11): 995 parts (17 DNP, the LTC6957-1 among them),
  662 nets, ERC 0.
- **Board:** 80 x 161.5 mm, six layers, 6 mm longer than RC2.1 at the cold end; placement 10f14_q2
  (tools/rc3/placement_rc3_10f14_q2.json). The routed board is release candidate R1, the seeded finish of seed 517 on
  the release line fr5n2 (build/rc3/finish/f_a24s_n2s517r1), moved onto its 140 x 235 mm sheet with the copper
  unchanged. It passes the heater-junction gate, the thermal-timing gate (P2f 2.53 ps of 4.6) and every rail's 1 % or
  3 % drop; DRC 0/0/0; its release gates are in [mfg/release/RELEASE_NOTES.md](../mfg/release/RELEASE_NOTES.md)
  ([docs/LAYOUT.md](LAYOUT.md)).
- **What changed from RC2.1:** the heater arm line; 1.5 ohm heater strings with group 1 fed from 3.3 V, BUK98150-55A pass
  devices, 0.5 ohm sense resistors and a high-side switch on each heater feed; +2V5_CML as a planned plane with remote
  sense (R418 16.7 k); the ADS112C04 converters with Kelvin taps and an NTC under each transmit flip-flop; no squarer
  (U101 DNP, REF IN to OSCin through bypass links, a 125 MHz flight reference); U404 and U405 ahead of F401; the lanes
  matched within 5 ps; and the rules audit's rows ([docs/CLAUDE_PCB_AUDIT.md](CLAUDE_PCB_AUDIT.md)). Netlist revision 10
  added the on-board GNSS splitter with a UBLOX jack per lane and a diode-OR antenna bias (a TPS2553 limiter and two
  LM66100 ideal diodes a lane); revision 11, S_REF_MON's 47.5 ohm series resistor (R154).

**Release candidate 2.1 will not be ordered** (the owner, 2026-12-01). It was the board in hardware/ until RC3's
install (80 x 155.5 mm, 824 parts), and it and its JLCPCB package (mfg/release/) are in git at the tag RC2.1
(3e680e4). RC2.1 passes DRC (0 items), the pair-skew gate (27 of 27), power integrity,
the thermal gate and the post-layout EM checks on its own copper (P29, P30, both filter banks' leak). Its heater pass
transistors (BCP56) were found too hot at their worst point; RC2.1's collector pours brought Q502-Q504 under 125 C, and
Q501 stayed at 137 C in the 5.5 V hot-day bound, which RC3 fixes.

Nothing has been manufactured, ordered or measured. Every number below is a simulation or an estimate.

## Why

Experiments after faint, spectrally smooth signals need their beams and bandpasses known to 10^-3 to 10^-4 on 1-20 MHz
scales. These are the 21 cm global signal, reionisation and intensity mapping. (D. C. Jacobs 2026, arXiv:2605.20518, set
against this pod in [docs/research/JACOBS_2026_REQUIREMENTS.md](research/JACOBS_2026_REQUIREMENTS.md).) A drone
flying a known broadband signal over an array can map that beam in the far field. That works only if two things hold:
the signal radiated in flight is the one measured in the lab, and its emission time is known.

The architecture follows from those two needs ([PLAN.md](../PLAN.md) section 2):
- **A one-bit transmitter.** A one-bit pattern from FPGA transceivers gives the ground correlator about the same
  measurement as an RFSoC DAC. Its payload is roughly a quarter of the board area and power
  ([docs/study/TRANSMITTER_DESIGN_VS_RFSOC.md](study/TRANSMITTER_DESIGN_VS_RFSOC.md)).
- **Retiming on the pod.** Only the bit's value comes from the Zynq, whose die temperature and rails move with its load.
- **The heated zone.** It holds the clock chain, flip-flops, filters, attenuators and GNSS front ends at 65 C, with the
  cover on, in the lab and in flight.
- **GNSS sampling on the transmit clock.** The GNSS front ends sample on the transmit clock's own edges. An injection
  fold measures the one path that isn't common to both. Together these put the chirp's time against GNSS time below
  the RTK position error of 33-67 ps ([docs/gnss_timing/FRONTEND.md](gnss_timing/FRONTEND.md)).

## The board

These are fresh renders of release candidate 2.1 (`hardware/DroneChirp-TXR.kicad_pcb`, 2026-11-27, DRC 0 items). It is
80 x 155.5 mm on six layers, with 824 parts. The 50 mm tongue plugs into the Brain-1's Port B. The two transmit SMAs, REF IN and PPS IN are on the
far edge, and the GNSS SMAs J701/J801 are on the long edges near the tongue.

![The pod, isometric (RC2.1)](images/readme/pod_iso.png)

![The pod's top side (RC2.1)](images/readme/pod_top.png)

*The top side, the tongue and Port B connector on the left and the jacks on the right. Along the board in order:*
- *the GNSS strip, with each lane's two shield cans and its jack (J701, J801) on the edge;*
- *the clock column (ADCLK944, LMX2572, LTC6957-1) along the middle;*
- *each channel's four filter rows between its two PE42540 switches, channel A along the lower edge here and B along
  the upper;*
- *the stub sections, attenuators and the four SMAs: OUT A, REF IN, PPS IN, OUT B.*

![The pod's bottom side (RC2.1)](images/readme/pod_bottom.png)

*The bottom side, seen from below, with the tongue and the QTH connector J1 on the left. Under the zone are the 2512
heater resistors and their BCP56 drivers (Q501-Q504), each on its collector pour (RC2.1), and the five bottom MMCX test points (J102-J104, J702, J802)
that the cover's floor ports reach.*

**The cover** (RC3's, regenerated 2026-12-09 from round eight's design; [mech/README.md](../mech/README.md)). It is two
printed PETG half-shells with 9 mm of foam in the roof and 6 mm in the floor, closing over the regulated zone (the
bottom shell spans y 30.3-150.0 mm of RC3's 161.5 mm board). End-wall tongues drop through the board's slots. Ten
capped ports let the test points and the pMCU be probed and programmed with the cover on, so the calibration conditions
survive. It weighs 67.6 g with its foams (64.0 g of PETG printed solid, the caps included, and 3.6 g of foam). The
clearance check (`mech/check_cover.py`) passes, with 0.17 mm smallest part clearance against RC3's placement (916
parts): docs/images/rc3/mech/check_cover_rc3.txt. RC2.1's round-eight cover was 67.2 g (`mech/check_cover.txt`).

| Assembly | Sections |
|---|---|
| ![cover assembly](images/rc3/mech/cover_assembly.png) | ![cover sections](images/rc3/mech/cover_sections.png) |

*Left: the top shell (orange) and bottom shell (blue) over the board. Right: sections along the pod and across the zone,
the GNSS jacks and a test-point port. The 11.8 mm roof clears the GNSS plugs' nuts, which pass through the side-wall
notches.*

No render of the pod on its Brain-1 exists yet, because the repo has no Brain-1 3D model, only Opal Kelly's mechanical
drawing.

## Specifications

Simulated means modelled on release candidate 1's copper unless the row says RC2's, RC2.1's or RC3's. RC2.1 is RC2 with its heater transistors' fix, so RC2's rows hold for it except where they say otherwise. RC3 is the board to order:
the rows that rest on the netlist, the heaters or the outline give RC3's numbers; the rows measured on routed copper
(eyes, clocks, EM, drops) are RC2.1's until RC3's closed board is rerun (Pod layout agent 20's finish and Simulation
agent S6). Measured is for board 1, of which none exists yet. Spec names (S2-1, S2-2, ...) are [docs/SIMULATION_PLAN.md](SIMULATION_PLAN.md) section 5's.

| Parameter | Target | Simulated (tool; where the number is) | Measured |
|---|---|---|---|
| Band and rows | 10 MHz-1.875 GHz (the first Nyquist zone at 3.75 Gb/s), two channels | rows A 10-350, B 200-1100, C 650-1875 (GNSS L1 stopped), D 200-1500 MHz (CHORD's, with LFCV-1450+ against its fold). Mean loss balun to stubs A 2.0, B 2.4, C 4.25, D 3.1 dB (`sim/integrated_filters/`; table under Details) | TBD |
| Output level at the jack, 0 dB attenuation |  none set | -16.7 dBm typical, -19.2 dBm minimum in band. The step attenuator gives 0-31.75 dB in 0.25 dB steps (`sim/budget.py`, with the stub loss of [sim/PATH_MODEL.md](../sim/PATH_MODEL.md) 11.10.2) | TBD |
| In-band ripple, peak to peak at the jack | no spec: the flight-state calibration measures the shape | RC1, flight state, ch A / B: A 4.6 / 3.9, B 5.0 / 4.8, C 4.8 / 5.5, D 6.3 / 8.6 dB, with the NRZ roll-off included (`sim/tx_path_12g.py`; PATH_MODEL 10.4). The loopback state moved it by up to 2.8 dB on RC1. P28's switches bring that to 0.34-0.39 dB (`sim/p28_options.py`; PATH_MODEL 11.11.2). **Open:** the rerun on RC2's legs | TBD |
| Emission, 3.7-12 GHz (S2-1) | at least 40 dB below the row's mean in-band level, worst Monte Carlo board, every bypass included | worst of 300 boards: A 90.0, B 92.9, C 66.7, D 72.3 dB. Combines `em_region/bank_path.py` with bank A's openEMS leak and SW1's footprint leak (PATH_MODEL 11.12.2) and the pod's stub section in openEMS (11.11.3). Pass. On RC2, whose supply lines through both banks were widened, openEMS gives each row's switch-to-switch leak (S2-3, at most -55 dB at 3.7-12 GHz): bank A row A -68.2 dB (13.2 dB margin), bank B row A -64.0 dB (9.0 dB margin) and row B -60.6 dB (5.6 dB margin) (PATH_MODEL 11.14.19). **Open:** bank A's last three excitations and bank B | TBD |
| Each row's own rejection, 3.7-12 GHz (S2-2) | at least 30 dB (a goal) | worst board, with EM: A 46.0, B 41.2, C 42.8, D 28.6 dB (PATH_MODEL 11.10.2). D's 6-8 GHz, where the LFCV-1450+ re-enters, is the accepted exception: S2-1 covers it | TBD |
| Output return loss S22 (S2c) | at most -20 dB nominal and -17 dB on the worst board, in every row's band | RC1 as laid: C -15.2 dB nominal, a fail. With the approved fix (a 0.15 mm feed and the pad at 95.3 / 71.5 / 95.3 ohm, in RC2): worst board C -18.4, D -19.2, B -22.6, A -27.7 dB (`sim/output_match.py`; PATH_MODEL 11.9.2). **Open:** the rerun on RC2 | TBD |
| GNSS isolation at L1, each aggressor into the GNSS input (FRONTEND 3.3) | at least 59 dB with a +6 dB pair bound (**re-stated for RC3, 2026-12-17:** a differential aggressor is judged per leg with phase kept, \|S_P−S_N\| + (2 sin πfτ + 0.05)·max\|S\|, τ = 12 ps (DS187 TOSKEW) + 5 ps carrier (assumed; SYZYGY sets none) + the pod's pair skew, 5 % P/N imbalance assumed; bars 59 dB at L1 and 67 dB elsewhere in band; the pair bound is reported beside it as information; converged within 0.4 dB from -60 to -70 dB; DECISIONS 2026-12-17); the clock at LNA1 at most -32 dBm; the front end's own output-to-input isolation (P30) at least 95 dB | openEMS (`em_region/strip_iso.py`, `strip_analyse.py`; build/strip_iso.json; PATH_MODEL 11.11.5, 11.12.1): **p3**, the flip-flop's Q leg, 90.3 dB, pass. **p7**, the 3.75 GHz clock, -83.1 dBm at LNA1 (51 dB margin), pass. **p5**, GTP lane TX0, was 48.0 dB (one leg) / 42.0 dB (two-leg bound) on RC1, a **fail** by 11-17 dB: the lane ran 1.4 mm from J701's pin. P29's keep-outs fix it. RC2 has 0 keep-out violations (from 344), and its EM check (P29) gives lane 0 69.3 dB at L1 (against 59) and 70.9 dB at L5 (against 67), lane 1 75.2 / 79.8 dB, a pass. On RC2.1, lane 1 gives 75.2 / 77.6 dB. **p9**, the front end's own isolation (P30, the sampler's D into the first SAW), was about 74 dB on RC1. RC2 gives 106.1 dB (lane 0) and 114.6 dB (lane 1), a pass; RC2.1's lane 1 gives 114.6 dB (PATH_MODEL 11.14.19; S4's RC2.1 runs) | TBD |
| GNSS noise figure |  none set | the pod 2.28 dB, its gain 62.4 dB with the 10 dB pad, on RC2.1's input copper, which RC3 keeps (`sim/gnss_chain.py`, rerun 2026-12-09: build/gnss_chain.json; RC1's copper gave 2.35 dB). The system at the antenna element is 2.517 dB with a 28 dB antenna (PATH_MODEL 11.5). The one-bit loss is 0.56 dB at 3.75 GS/s (FRONTEND 2.5). **RC3 netlist revision 10** (the on-board splitter, sim/gnss_splitter.py, 2026-12-11): the lane's input loss 0.35 -> 3.60 dB, so the pod 5.58 dB at its own jack and its gain 59.1 dB; the splitter replaces the external one ahead of the pod, so the system at the antenna element is 2.513 dB (2.517 today), and the sampler's level rises 0.9 dB (the 10 dB pad stays). The UBLOX branch: 3.7 dB at most from ANT across 1160-1615 MHz | TBD |
| GNSS UBLOX path ripple (RC3 netlist revision 10) | none set (deviation 3, accepted by the coordinator 2026-12-11 without the absorptive pad) | a 50 ohm receiver and an antenna LNA of 10 dB return loss, at 0.5 m of cable: L5/E5a 1.15 dB and 0.82 ns p-p, L2 1.58 dB and 1.13 ns, E6 1.63 dB and 1.16 ns, L1 0.32 dB and 0.23 ns; the carrier-phase bias up to 5.6 mm (L5), 5.1 mm (L2), 4.9 mm (E6), 0.7 mm (L1), and its change over 30 C 0.27-0.90 mm, 0.26-0.85 mm, 0.26-0.87 mm, 0.04-0.13 mm. At 1.0 m: 1.68 / 1.98 / 2.03 / 0.35 dB, 2.11 / 2.48 / 2.52 / 0.43 ns, bias up to 5.0 / 4.5 / 4.4 / 0.6 mm, change over 30 C 0.48-1.58 / 0.45-1.49 / 0.46-1.52 / 0.07-0.23 mm. Today's external splitter: 1.17-1.61 dB and 1.12-1.51 ns at 0.5 m (bias up to 4.4 mm, change 0.20-0.68 mm), 1.48-1.66 dB and 2.20-2.45 ns at 1.0 m (`sim/gnss_ripple.py`, 39 nH 0603 chokes: build/gnss_ripple.json). The pod's own lane in L1 with UBLOX open: 1.98 dB and 1.37 ns (bias 4.3 mm); with a 50 ohm cap 0.32 dB and 0.23 ns | the same as today's |
| Clocks | NB7V52M CLK at least 100 mV, GTP REFCLK at least 350 mV | on RC2, the worst-case margins at the flip-flops' CLK inputs are 9.8 / 8.9 dB for the TX clocks (lanes 0 / 1) and 9.1 / 9.1 dB for the sampler clocks (RC1 8.6 / 8.1 and 9.0 / 9.2). The receivers' clock phase skew is -4.0 / -8.9 ps typical (RC1 35.2 / 12.9). At the pairs' coupled Zdiff (86 ohm, 82 at the corner): CLK_Q0 10.0 dB, CLK_Q2 9.0 dB and the sampler clocks 9.1 dB. REFCLK reaches the GTP at 431-457 mV at the buffer's minimum VOD (250 mV), 1.8 to 2.3 dB over the GTP's 350 mV minimum (DS187 Table 86), and at 603-639 mV at its typical VOD (350 mV), 4.7 to 5.2 dB over it (S5's rerun on RC2.1, 2026-12-01: build/s5/refclk_zdiff_rc21.json; until then this read "4.1 dB over 250 mV", which is the GTX's limit); it was 500-900 mV on RC1 (`sim/clock_paths.py`; PATH_MODEL 11.3, 11.14.19). Fan-out crosstalk, by openEMS, -20.4 dB: a static offset the injection fold measures, accepted | TBD |
| Eyes | TX: 90 ps of setup + hold after 0.30 UI of jitter; RX: 150 mV and 80 ps | TX0 715 mV / 103 ps (+13 ps), TX1 771 mV / 153 ps (+63 ps). RX samplers 297 / 265 mV, 200 / 133 ps; loopbacks 190 / 200 mV, 100 / 92 ps (`sim/serdes_eye.py`; PATH_MODEL 11.4). With P28's switches: balun 312-316 mV, loopback 183-188 mV, sampler 302.7 mV (PATH_MODEL 11.12.4). RC2's eyes at the pairs' coupled Zdiff (86 ohm, 82 at the corner) all pass, and the worst move is -0.2 dB. The TX eyes keep 63 ps of width margin and 11.1-11.3 dB of height. The loopbacks are the tightest: RX0 1.6-1.8 dB and 45-62 ps of margin, RX1 2.7-2.9 dB and 78 ps (PATH_MODEL 11.14.19). RC1's pair skews (11 of 21 pairs over 2 % of the period) are fixed in RC2: 27 of 27 pairs and sums within 2 % (`sim/pair_skew.py --gate`) | TBD |
| Timing drift, lab to flight (the thermal gate) | P2f, the chirp against the GNSS samples with the fold running: at most 4.6 ps worst over the cover's h variants | **RC3, release candidate R1** (placement 10f14_q2, heater layout A, R1's copper as laid with its measured bridges; R1's finish gates, build/rc3/finish/f_a24s_n2s517r1/gates/therm.txt, 2026-12-17): 2.19 ps nominal, 2.53 ps worst, a pass. The planned board (placement 9e, the g9 plan, build/rc3/gates/therm_pb13.txt, 2026-12-10) gave 3.36 / 4.15 ps. On RC2's copper as laid (heater layout f953; the ground fills cut over the slots' bridges, whose copper is measured from the board): 2.46 ps nominal, 3.42 ps worst, a pass. Before the cut, the bridges as laid gave 10.43 ps (`sim/thermal_timing.py` with `$THERMAL_BRIDGES`; [docs/THERMAL.md](THERMAL.md) 8.3; [docs/LAYOUT.md](LAYOUT.md), "Pod fix agent 6's state"). P1 (10.5 ps against its 7.0) and P2 (9.8 ps against 6.8) fail over the variants. They rest on a sibling part's delay tempco for the PLL and data-sheet bounds for the flip-flops, so they are reported, not gated, until those are measured | TBD |
| Zone swing, the 35 critical parts | (+-1.6 C, retired as a gate for P2f) | f953 on the planned RC2 board: 1.39 C (prop wash) / 1.18 C (hot day) on the single-h model. With the round-eight cover's own h per case: 2.76 / 0.69 C, hottest part 80.5 C (THERMAL.md 2). A timing-weighted search is running | TBD |
| Heater power | RC3: 9.98 W: three groups of 2.5 W from 5 V (7.5 W, as RC2.1) and group 1, 2.48 W, from 3.3 V. RC2.1: 7.5 W, four groups of at most 2.0 W, within the 5 V input | **RC3** (layout A on release candidate R1, placement 10f14_q2, 80 x 161.5 mm: build/rc3/finish/f_a24s_n2s517r1/gates/therm/p2f.json, 2026-12-17): 7.03 W in prop wash with the zone at 65 C, 7.49 W at flight h +10 % (the planned board, placement 9e: 6.83 and 7.29 W). Group 1 needs 2.16 W of its 2.5 W there (2.25 W at h +10 %), so it cannot hold a further 10 C drop, as group 2 already could not: a known limit, from Q501's re-site out of lane 1's GNSS window (docs/review/DECISIONS.md 2026-12-18). The firmware's loop gains are derived on the board being built, R1's placement and measured bridges, each group with its own power split (`DRONECHIRP_REV=rc3 firmware/tools/heater_design.py`, 2026-12-18): Kp 240.9, 310.1, 373.6, 286.1 mW/C and Ki 2.037, 3.104, 3.775, 2.216 mW/(C s). The BUK98150-55A pass devices on R1 (build/rc3/finish/f_a24s_n2s517r1/gates/tj.txt, 2026-12-17): steady at most 115.7 C (Q501) against 125 C, fault bound at most 141.1 C (Q504) against 150 C, a pass ([docs/THERMAL.md](THERMAL.md) 15). **RC2.1:** f953 under the 9 mm roof foam as drawn (the cover's flight h 3.84) needs 6.89 W in prop wash, 7.34 W at flight h +10 % (docs/THERMAL.md 10.2). The firmware also caps the heaters from F401's temperature (5.8 W at 45 C). The BCP56 pass transistors at their worst linear point (0.57 W at 5.0 V, 0.69 W at 5.5 V), each on RC2.1's collector pour: Q502-Q504 at most 113 C in the hot-day bound at 5.5 V. Q501 is 114 C steady, 126 C in the bound at 5.0 V and 137 C at 5.5 V, accepted until RC3 moves it. The 47 ohm base resistors give enough base drive at hFE 25 ([docs/THERMAL.md](THERMAL.md) 11) | TBD |
| Power drawn | within SYZYGY's 2 A a pin; RC3's 3.3 V pin 1.6 A or less at full heat | RC3: 5 V up to 1.81 A with 7.5 W of heater, 3.3 V 1.45 A with 2.48 W of heater, so the pod is at most 13.9 W, plus the Brain-1's 3-4 W (build/budget.json, `sim/budget.py`, 2026-12-09). From netlist revision 10 the two GNSS antennas' bias adds up to 0.10 A on 3.3 V: 1.55 A, 14.2 W (2026-12-11; the coordinator's ruling 2 accepts it against 1.6 A). RC2.1: 5 V 1.84 A, 3.3 V 0.72 A, 11.6 W (budget.json's power_rc21) | TBD |
| Mass |  none set | RC3: the assembled pod about 87 g (RC2.1's estimated 85 g plus 1.8 g of laminate and 0.2 g of parts for the longer board, by `mech/modes.py`'s mass model, docs/images/rc3/mech/modes_rc3.txt); RC3's cover 67.6 g with its foams (64.0 g of PETG, the caps included, and 3.6 g of foam; docs/images/rc3/mech/check_cover_rc3.txt, 2026-12-09). With the Brain-1 (60 g) and its standoffs, about 220 g flying. RC2.1's cover was 67.2 g (`mech/check_cover.txt`) | TBD |
| Cost, 5 boards with 2 assembled |  none set | **RC3:** $2,033-2,178 at JLCPCB with duty and shipping ($1,017-1,089 an assembled board), plus two Brain-1s at $880: RC3's netlist rc3_11 (the LTC6957-1 DNP, 165 JLCPCB lines, 134 Extended codes), priced 2026-12-18 (`mfg/cost_estimate.py`, RC3 by default since the install; build/COST_ESTIMATE.md, which also has columns for 1, 2, 5 and 20 boards: $3,649-3,794 for five assembled, $11,300-11,598 for twenty). That day five lines were short at JLCPCB (the 50 mOhm sense resistors, U501's TLV9064, the 4.6 pF RF capacitor, the LFCG-1800+ and U901's LP5907): build/COST_ESTIMATE.md, "Short at JLCPCB on the day". The MMCX test jack C3174373 had 401 in stock. RC2.1's BOM was $1,851-1,995 on 2026-12-01 | TBD |

## Gallery

The figures below are a sample of the design work, each with the file or section it came from. All of it is in the
repo: if you work on drone or in-situ calibration, one-bit transmitters, or the systematics these telescopes
fight, please dig in or get in touch (contact at the bottom).

### The board up close

| | |
|---|---|
| ![Flip-flop A's legs](images/readme/closeup_legs_A.png) | ![Channel A's filter rows](images/readme/closeup_rows_A.png) |
| *Flip-flop A (U201) and its two legs into the balun T201, on RC2.1. P27 re-laid the legs. Each tap and feed-choke pad sits on the line or on its own short arm, and the DC blocks C209/C211 lie across the balun's pins. P28's second switch U712 sits underneath, on the bottom.* | *Channel A's filter bank on RC2.1. Rows A to D run left to right between the two PE42540 SP4T switches, U206 at the top and U207 at the bottom. Row C carries RF360 B8666 SAW notches for GNSS L1. Row D carries the two yellow LFCV-1450+ LTCC filters that stop what CHORD's sampling would fold into its band. Every row's values were refitted to its own copper as laid.* |
| ![Channel A's output end](images/readme/closeup_out_A.png) | ![GNSS lane 0's front end](images/readme/closeup_gnss_A.png) |
| *Channel A's output end on RC2.1, in signal order. First the stub section (L292-L295 with the open stubs TL201-TL204), which stops the 3.75 Gb/s images above the band. Then the ADL5904 detector (U203), the PE43711 step attenuator (U204), the 10 dB pad (R210-R212) and a 0.05 pF ESD diode into OUT A (J201). The two dark bars are slots milled through the board, which cut the heated zone off from the jacks. J203 is the channel's MMCX test point after the stubs.* | *GNSS lane 0 on RC2.1: J701 on the board's edge and the two shield cans holding the lane's four L1 SAW filters and four BGA524N6 LNAs, on the way to the sampler flip-flop. A GTP lane routed past this input on RC1 failed the isolation spec. P29 keeps every fast line 3 mm from the input line and 5 mm from the jack, and RC2.1 passes it (69.3 dB at L1 against 59).* |

![Flip-flop A in the schematic](images/readme/sch_flipflop_A.png)

*From the signal sheet, flip-flop A as drawn:*
- *Each of the NB7V52M's outputs gets three things. A feed choke stack from +2V5_CML (100 nH, 330 nH || 680 ohm,
  10 uH || 680 ohm). A 20 ohm tap to the loopback (LOOP0_T, now through P28's switch). And a 10 nF block into the
  ETC1-1-13 balun.*
- *R284/R285 (330 ohm) carry the same bits to the GNSS sampler as the injection that the fold measures.*
- *The 74LVC1G08 holds the flip-flop in reset unless both the FPGA and the pMCU enable the output, so a Brain-1 that
  is off or still configuring leaves OUT A silent.*

### Spectra and circuit models

![What CHIME and CHORD would see](images/patterns_instrument/telescope_weighted.png)

*What a telescope would see. Three ways to design the one-bit pattern, judged after each telescope's own front-end
filter and sampling. For CHIME, designing against the telescope (green) takes what it would alias into its band from
-20 dB to -49 dB. For CHORD, row D's LFCV-1450+ already keeps the fold near -70 dB with any of the three designs
(`sim/pattern_inst.py`; [docs/research/TELESCOPE_FRONT_ENDS.md](research/TELESCOPE_FRONT_ENDS.md)).*

![The transmit path to 12 GHz](images/sim/tx_path_12g_s.png)

*Each channel through every row, 10 kHz to 12 GHz, as laid on RC1, with the 300-board Monte Carlo envelope. The red
bands are the 3.75 Gb/s images of each row's band. S2-1 asks for 40 dB under the pass band there, and the circuit's
worst board has 67 dB or more (row C, 3.7-5 GHz) (`sim/tx_path_12g.py`; [PATH_MODEL](../sim/PATH_MODEL.md) 11.1).*

| | |
|---|---|
| ![P28's options](images/sim/p28_options.png) | ![RC1's leg branches](images/sim/tap_branches_pod_rc1.png) |
| *P28, found after layout. On RC1, a deselected loopback line hangs on the flip-flop's output as an open stub, so the loopback switch changed the transmit band's shape by up to 2.8 dB. Option Y (green), a second HD3SS3212 that swaps in a 49.9 ohm dummy in flight, keeps the two states within 0.34-0.39 dB (`sim/p28_options.py`; PATH_MODEL 11.11.2).* | *P27, also found after layout. On RC1, the taps and feed chokes on each 3.75 Gb/s leg formed short open trees. Their reflection reached -11 to -13 dB below 6 GHz against the -20 dB land spec (left), and the flip-flop-to-balun response dipped 2-4 dB at 4.6 and 6.5 GHz (right). RC2 re-lays the legs (`sim/tap_branches.py`; PATH_MODEL 11.10.4).* |

### 3D electromagnetics and power integrity (openEMS)

| | |
|---|---|
| ![The stub section in openEMS](images/sim/section_12g_pod.png) | ![The ADCLK944 fan-out's crosstalk](images/sim/fanout_xtalk.png) |
| *The pod's stub section in openEMS, as placed, against its circuit model. The EM finds a mild bypass 2-12 dB over the circuit at 6-12 GHz (21-26 dB on the ECP5 board's). S2-1 still holds with it: row D's worst board is 72.3 dB (PATH_MODEL 11.11.3).* | *The ADCLK944 fan-out in openEMS, with lane 1's 3.75 GHz transmit clock driven. The worst victim, lane 0's sampler clock at the part's 0.5 mm pin pitch, sits at -20.4 dB, within 0.6 dB of the circuit estimate. That is a static offset the injection fold measures, so only its drift counts (PATH_MODEL 11.3).* |

![A ground-cavity mode near the clock](images/sim/pi_cavity_pod_In2-In3_3.65GHz.png)

*A parallel-plate mode between the In2 and In3 fills at 3.645 GHz, 2.8 % under the 3.75 GHz clock. On RC1 it
is driven at 94 % of its peak by TX0_P's via, whose nearest ground via was 5.7 mm away. Ten modes like it set the rule
both boards now follow: a ground via within 1 mm of every fast via ([docs/SIMULATION_PLAN.md](SIMULATION_PLAN.md)
5 (f); `sim/pi/`).*

### Timing

![The timing budget](images/gnss_timing/timing_budget.png)

*Why GNSS sampling on the transmit clock is worth it. The GNSS clock terms (blue) and the whole budget (green: 14 ps
RSS and 38 ps worst case for the clock, 22 ps RSS with the lever arm between the antennas) against the RTK position
error (orange; the grey band, 33-67 ps) that the chirp's time has to beat. The RSS sits under the band; the worst-case
sum is at its lower edge ([docs/gnss_timing/FRONTEND.md](gnss_timing/FRONTEND.md) 4; 12 and 30 ps until the audit of
2026-12-28).*

## How it was made

Designed by Jason Gallicchio and Claude (Anthropic), with every prompt and response logged in
[CLAUDE_CODE_CHAT.md](../CLAUDE_CODE_CHAT.md).

The schematic, library, placement, routing and silkscreen are generated by Python in [`gen/`](../gen/), so a change is a
code change that rebuilds the board. Every release passes gates in [`tools/`](../tools/):
- ERC, pin audit and net checks;
- `pcb_check.py`, DRC and `launch_check.py` (including P29's `--gnss-keepout`);
- `pair_skew.py` and the return-via and antipad checks;
- `doc_check.py`, which holds the documents' numbers to the build's;
- `parity_check.py`, which keeps the shared files identical with DroneChirp-ECP5.

The simulations are in [`sim/`](../sim/):
- circuit models of each path as laid, with Monte Carlo over the parts (`as_laid_rows.py`, `tx_path_12g.py`);
- openEMS 0.37 with CSXCAD for the 3D electromagnetics (`sim/em_lib/` for the line and launch library, `em_region.py`
  for windows of the board), with scikit-rf for the networks;
- a 2D finite-difference thermal model of the board, with each case's h from the cover (`thermal.py`,
  `thermal_layout.py`, `thermal_timing.py`).

**Regenerating this page's figures.** `python3 tools/readme_figures.py` re-renders the 3D views, the close-ups and the
schematic excerpt from the current board into `docs/images/readme/`. `--board PCB` takes another board file, `--only
render,closeup,sch` picks the kinds and `--list` lists the figures. Run it at each release, before writing the release
notes.

## Details

### The signal chain

A SYZYGY transceiver (TXR-2) pod for the Opal Kelly Brain-1:
- The Brain-1's two GTP lanes play designed bit patterns at 3.75 Gb/s.
- The pod locks a 3.75 GHz clock to a GPSDO and retimes every bit in CML flip-flops.
- Each channel then passes through four filter rows (A 10-350, B 200-1100, C 650-1875 and D 200-1500 MHz, C and D
  stopping GNSS L1; D is CHORD's row) between two SP4T switches, a shared stub section, a level monitor, a step attenuator and a 10 dB
  pad to an SMA.
- Two L1 front ends sample GNSS in one bit on the transmit flip-flops' own clock edges, onto the GTP receivers
  (docs/gnss_timing/).
- The parts that set the signal sit in a heater-regulated zone.

### Which telescopes

Jason is targeting many radio telescopes; the rows' table below lists who each row serves. The
initial set this must work for (CLAUDE_CODE_CHAT.md Prompt 33, 2026-11-25) is:
- **CHORD** (300-1500 MHz; row D), the first target;
- **CHIME** (400-800 MHz; row B);
- **the low-frequency telescopes** (row A, 10-350 MHz): the global 21 cm experiments and low-frequency arrays, such as
  EDGES, MIST, PRIZM, REACH, SARAS, HERA, OVRO-LWA and ALBATROS;
- **DSA-2000** (0.7-2 GHz; row C, 650-1875 MHz).

How each one filters and samples its input, and so what it would fold into its band, is in
[docs/research/TELESCOPE_FRONT_ENDS.md](research/TELESCOPE_FRONT_ENDS.md). CHIME, CHORD and DSA-2000 are there so
far; the low-frequency ones are still to do. The patterns designed for a telescope are in
[sim/patterns_instrument/](../sim/patterns_instrument/).

### Where each part of the design stands

Release candidate 3 is the board to order and the board in hardware/ (release candidate R1; [docs/RC3_PLAN.md](RC3_PLAN.md)); its JLCPCB package is in [mfg/release/](../mfg/release/) ([RELEASE_NOTES.md](../mfg/release/RELEASE_NOTES.md)). Release candidate 2.1 (2026-11-27) will not be ordered: it and its package are at the git tag RC2.1. RC2 and release candidate 1 (2026-11-25) were never released, ordered or uploaded. [docs/REVB.md](REVB.md) lists what changed from
rev A and why; rev A is snapshotted in archive/ (not in git).

| Stage | State |
|---|---|
| Schematic (6 sheets) | RC3: the frozen netlist rc3_11, 995 parts (17 DNP), 662 nets, ERC 0 (build/rc3/frozen_hw_rc3_11), in hardware/. RC2.1: 824 parts (the tag RC2.1). The generator reports 0 touches, net problems and overlaps |
| Parts ([docs/research/REVB_PARTS.md](research/REVB_PARTS.md)) | every rev B part has a symbol, footprint, pin table and sourcing. Four lines are consigned from Digi-Key (ADL5904, LFCV-1450+, B8666 and the shield clips; PE42540 and NB7V52M are bought at JLCPCB since 2026-12-24); the $170 N016MD9S notches went on 2026-11-24 |
| pMCU firmware (`firmware/`, [CHANGES-revB.md](../firmware/CHANGES-revB.md)) | rev B: rows A-D, PE42540, ADL5904, +2V8_GNSS telemetry; RC3 the default build (its arm line, 9.98 W heater cap, ADS112C04s, and a DNA image declaring 1600 mA on 3.3 V), RC2.1 with `make POD_RC=2`; `make test` passes 21,156 (RC3) and 18,806 (RC2.1) host checks (2026-12-09); not yet on a chip. RC3's heater gains are derived on the board being built, release candidate R1's placement 10f14_q2 with its measured bridges (2026-12-18; firmware/README.md) |
| Brain-1 gateware and tools (`gateware/`) | S_RX_SEL (RX mode) and S_GNSS_EN (GNSS LNAs) driven (`IO_CTRL[16:17]`; `dctx.py rxsel loopback\|gnss`, `dctx.py gnss on\|off`), S11 the F9P's PPS (its level only), REF_MON counted in its own clock, TRIG OUT; `dctx.py band A\|B A\|B\|C\|D`; 46 tool tests and 4 testbenches pass; bitstream rebuilt 2026-12-08 for RC3's S-line pins (netlist rc3_9), timing met (WNS +0.314 ns, WHS +0.025 ns). No GNSS capture, fold or DDC in this design yet: the DDC and fold RTL exist beside it, bit-exact against their model and placed and routed alone for this FPGA (docs/gnss_timing/GATEWARE.md 2.6). The ECP5 board's gateware already has a GNSS receive path: RX capture into its SDRAM and a GNSS DDC (DroneChirp-ECP5 `gateware/README.md` section 7) |
| Filter rows ([sim/integrated_filters/README.md](../sim/integrated_filters/README.md)) | chains A-1, B-1, C-7 (650 MHz high-pass, three RF360 B8666 for the GNSS stop), D-6 (LC GNSS arms fitted over an ensemble of boards, and since 2026-11-25 an LFCV-1450+ that stops what CHORD would fold into its band); LC + Mini-Circuits LTCC; no L2/L5 notches (docs/REVB.md) |
| Placement (`gen/placement.py`, [docs/LAYOUT.md](LAYOUT.md)) | RC3: placement 10f14_q2 (tools/rc3/placement_rc3_10f14_q2.json), 995 parts, 80 x 161.5 mm, six layers. RC2.1: 824 parts, 0 overlaps, 80 x 155.5 mm; the placement gate (`tools/pcb_check.py --placement` on the planned board) 0 items |
| Heater and sensor layout ([sim/THERMAL_LAYOUT.md](../sim/THERMAL_LAYOUT.md), [docs/THERMAL.md](THERMAL.md)) | **RC3:** layout A (Thermal agents T1 and T2; THERMAL.md 12): 1.5 ohm strings, group 1 on 3.3 V, 9.98 W; on the planned board P2f 3.36 ps nominal and 4.15 ps worst, Ls 0.0167 dB (build/rc3/gates/therm_pb13.txt, the g9 plan). **RC2.1:** rev B on the six-layer board: f953 as placed, 65 C, 7.5 W, under the 9 mm roof foam as drawn (the cover's flight h 3.84). **The acceptance is timing** (2026-11-26): P2f, the chirp against the GNSS samples, at most 4.6 ps lab to flight; on RC2 as laid, 2.46 ps nominal and 3.42 ps worst over the cover's h variants (docs/THERMAL.md 8, 10; the slots' bridges measured on the board) |
| Routing (`gen/routes.py`, `gen/board.py`) | **RC3 routed:** release candidate R1, the seeded finish of seed 517 on the release line fr5n2: planned rails, lanes and rows, then closure by rip-and-rework and the finish (tools/rc3/; [docs/LAYOUT.md](LAYOUT.md)). DRC 0/0/0; pair skew 26 pairs and sums, 0 over; the lane match 2.7 of 5.0 ps at its corners; the known limits are in the release notes. **RC2.1 done** (2026-11-27, frozen as md5 484ce68c7fda; moved onto a 140 x 225 mm sheet of its own on 2026-12-01 with no change of copper, md5 73337219581d): RC2 (57b03e91a895) plus B.Cu collector pours under the heater transistors Q501-Q504 (tools/podfix/heater_pours.py). RC2: P27's legs, P28's switches, P29's keep-outs and the power stage, every step rebuildable from `gen/` ([docs/LAYOUT.md](LAYOUT.md), "RC2's recipe"). DRC 0 violations, 0 unconnected, 0 schematic parity; pair skew 27 of 27; every In2 50 ohm line over In3's ground fill and 0 GNSS keep-out violations, from RC1's 344 (`tools/launch_check.py`). RC1 (2026-11-25, seed 8 of the sixth six-layer campaign) was the first complete routing; the as-laid table below is RC1's |
| DRC, silkscreen, JLCPCB files | RC3: after its finish, by tools/rc3/gates.sh ([docs/review/RC3_GATE_MAP.md](review/RC3_GATE_MAP.md)). **RC2.1 released to mfg/release/** (not to be ordered) (2026-12-01, `mfg/make_release.py`): DRC 0 violations, 0 unconnected, 0 schematic parity; the footprint, rotation and preview checks pass (734 of 782 placements land on their pads, 0 wrong, 48 not checked), with 160 BOM lines; `tools/label_check.py`: all 16 RF jacks labelled, 32 of 32 lines printed, each within 0.4 mm of its own jack. Six open items stand before an order ([mfg/release/RELEASE_NOTES.md](../mfg/release/RELEASE_NOTES.md)) |
| Antenna isolation ([docs/gnss_timing/ISOLATION_MEASUREMENT.md](gnss_timing/ISOLATION_MEASUREMENT.md)) | planned: decides whether rows C and D need L2/L5 notches |
| Thermal cover ([mech/README.md](../mech/README.md)) | **RC3's** (2026-12-09, docs/images/rc3/mech/): regenerated for the 161.5 mm board; `mech/check_cover.py` passes against RC3's 916 parts; 67.6 g with its foams; first bending mode 131-175 Hz as built with the far-end lugs fixed (docs/images/rc3/mech/modes_rc3.txt). **RC2.1's, round eight** (2026-11-26): 11.8 mm roof over the GNSS plugs, end-wall tongues through the slots, ten capped test-point ports, 3 / 6 mm foam; `mech/check_cover.py` passes against RC2.1's placement (824 parts); 63.9 g with its foams |

The argument is in [`PLAN.md`](../PLAN.md); the conversation that made it is in [`CLAUDE_CODE_CHAT.md`](../CLAUDE_CODE_CHAT.md).
Sources and answers only a person can get (theses, telescope teams, stock checks, vendor files) are listed in
[docs/TO_FETCH.md](TO_FETCH.md).

### Specifications in detail (rev A's targets, with rev B's rows; rev B's changes are in docs/REVB.md)

**Rev B's rows** (sim/integrated_filters, simulated balun to stubs through both switches; nothing measured):

| Row | For | Chain | Mean loss | Stop bands (nominal) |
|---|---|---|---|---|
| **A, 10-350 MHz** | cosmic dawn, EoR and low-frequency arrays (EDGES, MIST, PRIZM, REACH, SARAS, LEDA, HERA, MWA, LOFAR, SKA-Low, OVRO-LWA, ALBATROS) | A-1 | 2.0 dB | 420-3700 MHz 47 dB; 0.5-1.7 MHz 70 dB |
| **B, 200-1100 MHz** | intensity mapping (CHIME, HIRAX, PUMA, MeerKAT UHF, Tianlai, SKA-Mid B1) | B-1 | 2.4 dB | 0.5-150 MHz 47 dB; 1300-3700 MHz 41 dB; 2500-3700 MHz 74 dB |
| **C, 650-1875 MHz, GNSS L1 stopped** | DSA-2000 and the L-band arrays (MeerKAT L, ASKAP, FAST, GBT L, DSA-110, uGMRT B5, VLA L) | C-7 | 4.25 dB | 1559-1610 MHz 22.7 dB (20.7 worst board); 2500-3700 MHz 48 dB; 0.5-500 MHz 47 dB |
| **D, 200-1500 MHz** | **CHORD** (the first target), and arrays to 1.5 GHz | D-7 (round seven: LC high-pass + 2 x LFCV-1450+ + LFCG-1800+) | 3.1 dB | 1559-1610 MHz 21.9 dB (the patterns notch GNSS L1); **1700-2900 MHz, CHORD's fold, 69 dB**; 0.5-150 MHz 41 dB |

As laid on the routed board (`sim/as_laid_rows.py --mc 300`, build/as_laid_rows.json, 2026-11-25; nominal, then the
worst of 300 drawn boards): A-1 pass -2.18 / -2.55 dB, 420-3700 MHz 45.6 / 40.7 dB; B-1 pass -2.24 / -3.70 dB,
1300-3700 MHz 40.5 / 30.3 dB, GNSS 49.6 / 44.3 dB; C-7 GNSS 23.4 / 21.3 dB, 2500-3700 MHz 46.0 / 42.0 dB; D-7 pass
-4.19 / -5.04 dB, GNSS 23.2 / 13.2 dB, 1700-2900 MHz 70.1 / 68.4 dB.  B-1's 1300-3700 MHz and D-7's GNSS worst cases
are below their asks in the chains' own Monte Carlo too (32.3 and 12.1 dB): the parts' spread, not the layout.

The table below is rev A's, kept for its other figures.

Calculated by `sim/` (budget.py, filters_bank.py, bias_lb.py, thermal_layout.py); nothing is measured yet.

| | |
|---|---|
| Host | Opal Kelly Brain-1, Port B (SYZYGY TXR-2), Samtec QTH-020-01-F-D-DP-A on the pod |
| Outputs | 2 right-angle SMA jacks on the far edge, 50 ohm. The patterns are the same or independent (orthogonal for a dual-polarised antenna); each channel's band is chosen independently |
| Bit rate | 3.75 Gb/s (the Brain-1's -1 speed grade maximum), retimed on the pod by NB7V52M flip-flops clocked at 3.75 GHz. Lines every 625 kHz for a 6000-bit pattern; a longer pattern gives a finer comb |

**Bands** (rev A), each through both ADRF5040 switches and the stubs, with the level at the jack at 0 dB attenuation
(typical part; 400-board Monte Carlo in sim/FILTER_BANK.md):

| Band | For | Mean loss | Level | Rejection |
|---|---|---|---|---|
| **High, 300-1500 MHz** | CHIME/HIRAX-class arrays, DSA's HI mode, the ground RFSoC | 2.6 dB | -17.3 dBm | GPS L1 18 dB; at least 50 dB at 4.3-5.7 GHz and 30 dB at 6.5-8 GHz on the worst board |
| **Low, 10-250 MHz** | ALBATROS, OVRO-LWA, MIST, PRIZM, EDGES, HERA, REACH, SARAS | 1.8 dB | -15.8 dBm | about 80 dB at the AM band; at least 42 dB from 290 MHz to 3 GHz |
| **L band, 650-1950 MHz** | Caltech's DSA (0.7-2.0 GHz: pulsar timing and HI) | 3.1 dB | -19.0 dBm | GNSS stop band 1559-1610 MHz, 43 dB (34 on the worst board) |
| **Broadband, 10-1875 MHz** | everything the pattern can place; PUMA-style 200-1100 MHz | 1.9 dB | -16.9 dBm | the same GNSS stop band, 34 dB (26 worst); AM band 64 dB |

(Rev B's level at the jack, sim/budget.py: -19.2 dBm minimum, -16.7 dBm typical in band at 0 dB of attenuation, with
the stub section's dielectric loss the post-layout models added on 2026-11-26: 0.02-0.11 dB mean in band, rows A-D,
0.03-0.21 dB at the band top.)

| | |
|---|---|
| Attenuation | PE43711, 0-31.75 dB in 0.25 dB steps |
| Output match | a 10 dB pad at each jack (95.3 / 71.5 / 95.3 ohm, 1 %; S2c's output match): the antenna's mismatch reaches the filters 20 dB down |
| Telemetry | an RMS detector on each channel (rev B: ADL5904, specified from 10 MHz; rev A's LTC5582 from 40 MHz); eight thermometers (four TMP117 loop sensors, +-0.1 C, and four TMP1075 monitors); every rail's voltage and current, the pod's 5 V and 3.3 V input power, and the GNSS LNAs' +2V8_GNSS (two INA3221s; rev B has no -3.3 V); each heater group's current; PLL lock; PPS; the band as driven; the loopback's bit errors.  Round seven (docs/TELEMETRY.md): REF_MON on S4, Vtune and two more ADL5904s (the reference, the 3.75 GHz clock) on an ADS7128, two more TMP1075s, a BME688, an LSM6DSO IMU, TRIG OUT on an MMCX, test points; the two ZED-F9Ps' Qwiic I2C buses (J901, J902) on S6, S7, S14, S15 with F9P B's TIMEPULSE on S16, and the Cube Orange's TELEM2 (J406, Pixhawk GH-6) on S8-S10, S12 |
| Reference in | SMA, 10-200 MHz: square, or sine +6 to +13 dBm. In flight 125 MHz, the Leo Bodnar LBE-1421 GPSDO's OUT2 (the owner, 2026-12-01: the LMX2572's in-band floor 6-11 dB lower than at 10 MHz, and no reference harmonic in GNSS L1); 10 MHz stays a lab reference. RC3: straight to the LMX2572's OSCin through bypass links (the LTC6957-1 DNP); RC2.1: squared by an LTC6957-1 (0.15 ps/C) |
| PPS in | SMA, logic level, to the Brain-1's fabric for time tags |
| Clocks | LMX2572: 3.75 GHz to the flip-flops; 117.1875 MHz to the GTPs' reference and the fabric |
| Temperature | **RC3:** four heater loops on the bottom, each a string of five 2512s (1.5 ohm on groups 2-4 from 5 V, 0.56 ohm on group 1 from 3.3 V), a BUK98150-55A MOSFET and a 0.5 ohm sense resistor, with a high-side switch on each feed (U516, U517) that THERM_N and the arm line open; the heater cap is 9.98 W (2.5 W a 5 V group, 2.48 W on group 1); a thermistor under each transmit flip-flop, read by an ADS112C04 (docs/THERMAL.md 12-15). **RC2.1:** four heater loops (20 x 2 ohm 2512 and four BCP56s, on the bottom) hold the zone at 65 C. On RC2.1's copper, with rev B's layout f953 as placed, the largest lab-to-flight change of a critical part is -3.4 C nominal and -4.3 C worst (channel A's second band switch; build/thermal_t1/, Thermal agent T1, 2026-12-01). The +-1.54 C quoted here until then was the 2026-11-25 acceptance on the older single-h model. At 65 C and 7.5 W every loop regulates in hover from -4.1 to 40.0 C air at the nominal h, and from -0.9 to 38.5 C over flight h +-10 %; a hover-to-transit change costs about 0.45 W more, which raises the cold end by about 3 C. The set point is a per-campaign number: on RC2.1 flight air + 48 C (or the offset bring-up step 3.6's +5V reading gives), on RC3 flight air + 55 C, held between 25 and 65 C, and above 36 C air flight air + 29 C up to 70 C; 65 C is the default ([docs/CAMPAIGN.md](CAMPAIGN.md): the rule, where and in what air to calibrate, the wait before a map, hot-day ground handling and what to log) (sim/THERMAL_LAYOUT.md has f953 as searched). RC2.1's heater cap is 7.5 W, four groups of at most 2.0 W; a hardware cut-off acts at 85 C on both. Rev A's s84 held +-0.92 C with 6.5 W |
| Stability, lab to flight (the plate model on RC2.1's copper with the measured bridges, the cover's h 3.84 and the 7.5 W cap; `sim/thermal_timing.py --level`, build/thermal_t1/level_rc21.json, Thermal agent T1, 2026-12-01; each pair is nominal / worst over the cover's h variants; none is measured) | **The parts do not move by one figure.** Lab to flight: transmit flip-flop A -0.7 / -1.3 C, flip-flop B -2.3 / -3.1 C, attenuator A -2.5 / -2.9 C, channel A's second band switch -3.4 / -4.3 C, detector A -2.1 / -2.5 C; the worst case is the 40 C day at the 65 C set point. **Level at the jack:** 0.020 / 0.029 dB on published, sibling's and modelled coefficients (the gate is 0.030 dB, the target 0.013 dB); of that the passive path alone 0.017 / 0.025 dB; 0.098 / 0.137 dB with the flip-flop's swing at its data-sheet bound (its tempco is unpublished; its sibling's is 30 times smaller); the level monitor's own drift 0.007 / 0.008 dB (target 0.0043 dB, which is 10^-3 in power). **Phase at 1.5 GHz** (1 ps is 0.54 deg): the chirp against the GNSS samples with the fold running (P2f) 2.46 / 3.42 ps against a 4.6 ps gate; the chirp at the jack against REF IN with no GNSS 5.60 / 10.48 ps (3.0 / 5.7 deg), set by the PLL's 2.5 ps/C (a sibling's figure) and the flip-flop's 1.2 ps/C bound; the passive path's delay alone up to 0.75 ps. Outside these: the SMA jack beyond the zone (0.2-0.5 deg in a cold flight) and the rails' phase bound (up to 0.55 deg, lab to -10 C). **Within one flight** (hover to transit taken as +30 % on the outside convection, an assumption; `sim/thermal_transient.py`): on a 0 C day the level shifts 0.0017 dB (0.0090 dB with the swing at its bound) and P2f 0.21 ps. Until 2026-12-01 this row scaled everything to +-0.92 C and read 0.03-0.05 dB (review finding A3). RC3 adds a thermistor under each transmit flip-flop so the swing term can be corrected (the model then leaves 0.023 / 0.031 dB). Measure the swing's and the PLL's drifts on board 1 (sim/consigned_parts/README.md) |
| Power | from the Brain-1 (RC3): 5 V up to about 1.8 A (with up to 7.5 W of heater), 3.3 V about 1.45 A (with up to 2.48 W of heater on group 1; 1.55 A from netlist revision 10 with two GNSS antennas at 50 mA each), against 1.6 A for that pin at full heat (`sim/budget.py`: build/budget.json, 2026-12-09, 2026-12-11; RC2.1: 3.3 V about 0.72 A, no heater on it). **The 5 V fuse F401 (ASMD1206-200) holds less when warm** (1.74 A at 40 C, 1.42 A at 60 C), so the firmware also caps the heaters from U515's temperature: 7.3 W at 25 C, 5.8 W at 45 C, 5.1 W at 55 C (firmware/src/config.h "F401"; docs/THERMAL.md). **The zone regulates only with the cover on:** on the bench without it the heaters cap at about 6.0 W (F401 near 41 C) against the 6.5 W the zone needs, and it stays below the set point |
| The precision rails at their loads (`sim/power_paths.py`, RC3's path added 2026-12-09 on the frozen netlist rc3_9m, 20,000 boards: build/power_paths.json, build/power_paths.log; RC2.1's in build/power_paths_rc21.json) | **RC3:** +3V3_PLL (U404, 22 k thin film) 3.2905 V nominal, 3.2474 to 3.3337 V over the flight corners (-10 to 40 C); +3V3_RF (U405) 3.2962 V, 3.2542 to 3.3382 V; +2V5_CML (U406, R418 16.7 k thin film, sensed remotely at R481 beside the fanout, so R496 and the trunk sit inside the loop) 2.5050 V at the sense point, 2.4733 to 2.5368 V. U404 and U405 are fed ahead of F401 (headroom 1.159 V against 0.24 V of dropout); U406 0.457 V, its +3V3 feed carrying no heater current (group 1 has its own branch from J1). Load margins at the flight corners, before the copper from the sense point or shunt (the DC solve's: 2.9 mV to U201 on RC3's planned board): NB7V52M (1.710-2.625 V) low +763.3 mV, high +88.2 mV; ADCLK944 (2.375-3.630 V) low +98.3 mV; LMX2572 low +247.4, high +166.3 mV; ADL5904 (3.15-3.45 V) low +104.2, high +111.8 mV; LMK1D1204 low +119.2, high +126.8 mV. From the rails, at the jack, lab to -10 C: level -0.0001 to +0.0055 dB and a phase bound of -0.006 to +0.40 deg at 1.5 GHz (no squarer on +3V3_RF); lab to +40 C: level -0.0027 to -0.0003 dB. The eye's lab-to-flight data-to-clock skew bound is 4.18 ps of 43 ps each side. **RC2.1** (local sense at 2.580 V, the squarer fitted): +2V5_CML 2.5493 V, 2.5102 to 2.5884 V; NB7V52M high +36.6 mV; ADCLK944 low +135.2 mV; the squarer (3.150-3.450 V) low +102.3, high +113.0 mV; phase bound up to +0.55 deg at 1.5 GHz; skew 4.23 ps. None is measured: docs/BRINGUP.md has the rails' check at their loads |
| Size | a T: a 50 mm tongue over the Brain-1 (the SYZYGY pod width there) and an 80 mm body beyond its edge; **80 x 161.5 mm overall in RC3** (RC2.1 80 x 155.5 mm; rev A 123 mm), six layers since 2026-11-25 (JLC06161H-7628, DroneChirp-ECP5's stack; four until round seven's routing needed two more) |
| Holes | two M3 at the connector (SYZYGY), two M3 at the far end for a bracket |
| pMCU | STM32G071: SYZYGY DNA, PLL and attenuator setup, band select, heater loops, telemetry on the SYZYGY I2C bus |
| Recording | the Brain-1's own microSD (J4, on its underside at the edge opposite Port B) is its boot card too, so each card in the pile carries the boot image plus a recording partition (docs/research/STORAGE_AND_F9P_LINK.md 4).  The pod and its thermal cover sit at Port B, the Brain-1's other end, so they cannot block the slot (Opal Kelly's Brain-1 mechanical drawing); keep the slot reachable in the drone's mounting |
| GNSS and autopilot links | round seven: each ZED-F9P's unused Qwiic I2C port on its own JST-GH 6 (J901, J902) through a hot-swap buffer (TCA4307, ordered as TCA9511A), both F9Ps at 0x42, plus both TIMEPULSEs (S11, and S10 on RC3, S16 on RC2.1); the Cube Orange's TELEM2 on a Pixhawk-standard JST-GH 6 (J406, MAVLink 2) (docs/INTERFACES.md 1) |
| Cost | **rev B, RC2:** $1,844-1,989 for 5 boards with 2 assembled, $922-994 an assembled board (`mfg/cost_estimate.py`, build/COST_ESTIMATE.md, 2026-11-27, six layers: bare boards $43-139 by the 6-layer model; R418 not yet priced, its LCSC number unconfirmed). Rev A was $680-710 an assembled board |

### Layout of this repository

| | |
|---|---|
| [`PLAN.md`](../PLAN.md) | the design and why |
| [`docs/`](./) | the prior work, the research (SYZYGY and Brain-1 facts, the JLCPCB parts survey) |
| [`sim/`](../sim/) | the design arithmetic: level budget, filter, thermal model, the 1-bit pattern study |
| [`docs/INTERFACES.md`](INTERFACES.md) | the pin map, registers and protocols the schematic, firmware and gateware share |
| [`docs/LAYOUT.md`](LAYOUT.md) | the floorplan and why |
| `gen/`, `tools/`, `hardware/` | the board's generators (schematic, library, placement, board) and checks |
| [`firmware/`](../firmware/), [`gateware/`](../gateware/) | the pMCU firmware (STM32G071) and the Brain-1 gateware and Linux tools |
