# DroneChirp: potential extensions

These are ideas the owner has asked to keep on record. **They are not requirements.** None is scheduled, and
none changes RC3. Each entry says what it would take and what would have to be checked if it were ever adopted.

## 1. On-board GNSS antenna splitter, with an optional switchable antenna bias

*Recorded 2026-12-11, from the owner's Prompts 88-90 (CLAUDE_CODE_CHAT.md). This is a potential extension for a
later revision, not a requirement.*

**Status, 2026-12-11 09:43: adopted for RC3, splitter and DC pass only** (the owner's rule in Prompt 91: build it in
unless there is a strong isolation argument; the coordinator found none). It goes in as a change to the closing board,
not a restart; the plan is in DECISIONS. Update 10:00: the owner's passive diode-OR bias replaces the switched one and is adopted too (Prompt 92). Per
lane, one dual common-cathode Schottky: the u-blox's bias on one anode, the pod's +3V3 through a resettable fuse on the
other. Whichever is higher feeds the antenna, about 3.0 V from the pod alone, with no switch and no FPGA line. Labels:
the left lane (lane 0) is side A, the right side B: `ANT A` / `UBLOX A`, `ANT B` / `UBLOX B`, `SAMP A TP` /
`SAMP B TP`.

**Status, 2026-12-11 11:10: drawn in RC3 netlist revision 10 (pod agent 24; build/rc3/frozen_hw_rc3_10, its
README.txt; the coordinator's rulings 1-3 in DECISIONS).** Per lane: ANT (J701 / J801) -> ESD103-B1-02EL -> a
two-section lumped Wilkinson (Murata LQW15AN 9.5 / 7.6 nH, GJM 1.5 / 1.6 / 0.7 pF, 120 / 270 ohm) -> the lane's SAW
through C701 / C801, and -> 33 pF -> ESD103 -> UBLOX (J703 / J803). The splitter: 3.7 dB at most to UBLOX across
1160-1615 MHz, 3.6 dB to the pod in L1, isolation 27.4 dB or more, every port's return loss 19.8 dB or more in its
band; the antenna port's 6 dB outside L1 is the SAW's reflection, inherent (ruling 1). The bias (12:09, the
coordinator on deviation 2): the pod's +3V3 through a TPS2553 (110-150 mA), 1 ohm, a ferrite and 10 uF, an LM66100
ideal diode and 1.5 ohm; the receiver's bias through 39 nH and a second LM66100, held off by a 2N7002DW pair while the
pod's feed is up; their joint node (4.7 uF) through 39 nH to the antenna node. The pod alone: 3.2 V at 30 mA (3.0 V
worst). The receiver alone: within 25 mV of today's external splitter up to 48 mA (sim/gnss_bias.py). Placement,
copper and EM are RC3's phase 2.

**Status, 2026-12-11 14:00 (phase 2, the placed walk):** on the placed copper (gen/rc3_split.py: the ESD part and
the bias choke 4.2 and 5.55 mm down the jack's line, the arms 1 mm apart) the values above were retuned from 1.6 /
1.9 / 1.0 pF and 7.5 nH, whose margin fell to 0.05 dB (worst tolerance draw -0.12). Now: 3.8 dB at most to UBLOX,
3.7 dB to the pod in L1, isolation 26.2 dB or more (30.4 in L1), return loss UBLOX 17.5, pod port 25.3, antenna
20.8 dB in L1; margin 0.18 dB, worst of 200 tolerance draws 0.04 dB, at the SAW's VSWR 1.8 -0.02 dB (as Phase 1).

**The isolation finding (Prompt 91).** The splitter's antenna-side node is the GNSS jack node (J701 / J801) that the
strip's openEMS models already evaluate. Today's models cover the transmit flip-flops, the GTP lanes and the 3.75 GHz
clock, at L1 and L5.
- **The need for the ZED-F9P's L2 group** (I/N -10 dB, 28 dB antenna, today's band C and D patterns): 65-67 dB
  (FRONTEND.md 3.3, the tri-band row). With the L2-group pattern notch (FRONTEND 3.5 fix 1): about 48 dB.
- **What the models give at L5:**
  - lane 0 (RC2): 70.9 dB (two-leg bound), so I/N -14 dB and about 0.16 dB of C/N0;
  - lane 1 (RC2.1): 77.6 dB, so about 0.03 dB.
- **At L1:** 69-76 dB against the pod's own 59 dB need, which is also the F9P's.
- **The airborne path, unchanged by where the splitter sits:** today's C and D patterns cost the F9P's L2 10-14 dB at
  typical antenna isolation. The on-board leak is 1-2 orders of magnitude smaller. Fix 1 lowers both, since the lanes
  and the flip-flops carry the same pattern.
- **Open checks:**
  - RC3's re-placed lanes, in the pending S6 EM pass, with the F9P branch added and the L2 group (1197-1257 MHz)
    evaluated;
  - the 125 MHz reference's 10th harmonic, 1250 MHz, next to GLONASS G2. It is not in today's model, because the pod's
    own chain is L1 only.
- **Fallback with no new board:** an external splitter into the antenna jack, the F9P jack capped with a DC-blocked
  50 ohm load, and the F9P on the external splitter. The pod then costs about 3.5 dB more at its input.

**The idea.** Today each GNSS lane needs an external splitter: the antenna goes to the splitter, one port goes to the
ZED-F9P (which powers the antenna through the splitter's DC-pass port), and the other port goes to the pod's GNSS IN
jack (J701 / J801), which is DC-blocked. On a small drone the splitter and its cables are bulky and heavy. The
extension puts the splitter on the pod. Then only the antenna and the ZED-F9P plug into it.

**Connectors.** One more SMA per lane: each lane then has two, one for the antenna and one for the ZED-F9P. The pod
has two lanes (J701 and J801, one per antenna of the RTK yaw pair), so the board would have two more SMAs in all, four
GNSS SMAs instead of two. Each new jack is an edge SMA, or MMCX only where an SMA can't fit, and never U.FL (HARNESS.md).
The extension could also be done on one lane only.

**The circuit, per lane:**
- **Antenna SMA,** then a small surface-mount 2-way power splitter rated across about 1.16-1.61 GHz. The ZED-F9P is
  multi-band (L1 with L2 or L5), so its branch must pass them all. A printed quarter-wave Wilkinson at these
  frequencies is about 27 mm a section in FR-4, which is too big; a chip or lumped splitter fits.
- **Branch 1** goes to the pod's existing chain behind C701, unchanged: ESD, the DC block, four SAWs and four
  BGA524N6 LNAs.
- **Branch 2** goes to the new F9P SMA.
- **DC pass,** for the ZED-F9P to keep powering the antenna as it does now: an RF choke at each jack, joined by a DC
  trace round the splitter, with the splitter's own ports DC-blocked.
- **Optional pod bias,** so the pod can run with no ZED-F9P at all (Prompt 88):
  - a switchable, current-limited feed (3.3 V or 5 V) onto the same DC path, through a load switch with
    reverse-current blocking;
  - **default off,** under a firmware enable;
  - it must never back-drive the ZED-F9P's bias, or an external bias tee.

**The levels.** A 2-way splitter costs each branch about 3.5 dB, the same as today's external splitter. So the pod's
level plan holds (in-band noise about -72 to -65 dBm at the chain's input, under -45 dBm), and so does the ZED-F9P's.
The extra loss ahead of the pod's first LNA (chokes, splitter excess loss) is a few tenths of a dB at the pod's noise
figure (2.28 dB today, build/gnss_chain.json). Behind the antenna's own LNA it is negligible at system level.

**What would have to hold:**
1. **The ZED-F9P path is fully passive.** The F9P, and with it the Cube Orange's navigation and the RTK yaw link, keeps
   its signal and its antenna power with the pod off or with S_GNSS_EN low. So it can't be fed from the pod's
   amplified chain. The SAMP test jacks (J702 / J802) are not a substitute either: they're L1 only, a 1 kohm pick-off
   at the sampler, and need the pod powered.
2. **Isolation in L2 and L5.** This is the hard part. The transmitter's output band is 300-1500 MHz, which covers L5
   (1176 MHz) and L2 (1227 MHz). The on-board splitter would be a broadband, unfiltered copper path to the autopilot's
   receiver, in the middle of a transmitter.
   - It would have to sit inside the GNSS shield cans.
   - The strip's EM isolation models (sim/em_region/strip_iso.py, DETAILS.md's GNSS isolation row) would need to cover
     the F9P branch at L1, L2 and L5, with a limit set for a receiver that flies the drone.
   - Bring-up step 1.7 (isolation on the drone: the F9Ps' C/N0 and jamming flags with the transmitter on) would then
     cover the on-board path as well.
3. **The pod's own chain is unchanged** behind the splitter: its noise figure, gain and isolation re-run in
   sim/gnss_chain.py and the strip models.
4. **The bias, if fitted:** current-limited; reverse-current blocking; safe into a splitter's DC load, into a short,
   and against an external bias up to 5 V. The ESD part at each jack must take the bias voltage.

**The cost, as estimated on 2026-12-11.** The parts are few: per lane a splitter, two chokes, DC blocks and the new
SMA, plus the load switch and its enable if the bias is fitted. The work is in layout and verification:
- new edge jacks and parts inside the shielded GNSS strip;
- a new placement, plan and routing closure;
- the GNSS EM models re-run.

On RC3's pipeline that's about a week. The ECP5 board shares this front end, so it would want the same change if the
two boards are to stay alike.

**In the meantime (RC3 as built).** Use an external splitter, the design case. To run without a ZED-F9P, use a small
inline SMA bias tee: the pod's jack takes up to 5 V DC behind its ESD part, and C701 blocks it.

## 2. Two ZED-F9P modules on the pod

*Recorded 2026-12-11, from the owner's Prompt 95. This is a potential extension for a later revision (RC4), not a
requirement, and not for RC3.*

**Status, 2026-12-11 11:51 (the owner, Prompt 96):** kept for RC4, or for a later revision of the board. Not RC3.

**The idea.** Put both ZED-F9P modules on the pod. Each lane then has only its antenna SMA (ANT A / ANT B, with the
section 1 splitter and bias) and one JST-GH to the Cube Orange. Everything else is on the board:
- each F9P's I2C to the FPGA;
- its TIMEPULSE;
- UART2 between the two (the moving-base RTCM for RTK heading);
- the antenna bias, with the F9P's antenna-detect pins on the bias limiter's FAULT.

**For it:**
- No SparkFun boards, no SMA cables to them, no Qwiic or PPS wires, and less weight.
- The system is probably cheaper: two modules (assumed about $200-230 each, consigned) against two GPS-RTK-SMA boards
  (about $275 each) plus their cables. The board itself costs more.
- The pod can configure and read both F9Ps over I2C.

**Against, and what it would take:**
1. **Space: about 1,500 mm².** That is two 17 x 22 mm LGA modules with their support parts: decoupling, the V_BCKP
   supercap, reset and safeboot access, ESD, the JST-GH. It needs a new placement and a full re-route, which is a
   revision-sized change on this pipeline (weeks), not a change to a closed board.
2. **Power.** Two modules (roughly 70-90 mA each at 3.3 V, assumed from u-blox's data sheet; to be confirmed) plus
   their antennas come to about 0.25 A.
   - At full heat both SYZYGY supply pins are already near their limits: +3V3 1.45-1.55 / 1.6 A, +5V 1.81 / 1.85 A.
   - Option (a): cap heater group 1 (on +3V3) by the F9Ps' current. If the modules sit in the heated zone, their
     about 0.6-0.8 W replaces heater heat almost one for one, so the prop-wash budget is roughly unchanged.
   - Option (b): diode-OR the F9Ps' supply from the Cube's GPS-port 5 V and the pod. It runs from the Brain-1 alone on
     the bench, with option (a)'s cap.
3. **Thermal.** The pod's hot-day heater need is 1.17 W nominal and 0.68 W at h -25 % (THERMAL.md section 3).
   - 0.6 W more inside the zone leaves about 0.1-0.5 W, a thin margin before the zone stops regulating on a hot day.
   - Outside the zone the modules don't touch the zone, but their power comes out of the heater budget with no heat
     returned.
   - The ZED-F9P is an 85 C part, so 65 C is within its rating.
4. **The pod's transmitter into the modules.** The RF input path is the section 1 UBLOX branch, already modelled.
   - Coupling through the module's supply, ground and body can't be modelled from outside. That is the main unknown.
   - A cheap experiment on RC3 de-risks it: a SparkFun F9P lying on the pod with the transmitter running, its C/N0
     and jamming indicators (UBX-MON-RF) compared with the same board a metre away.
5. **The modules into the pod's receiver: low risk.** The modules are canned, they are receivers, the splitter gives
   about 28 dB of isolation, and they get their own filtered regulator.
6. **The pod's chain echoing into the module:** the same check as section 1's item 11 (at least 89 dB at L1).
7. **RTK: little measurable gain.**
   - RTK's double differences cancel the receivers' clocks.
   - The centimetre is set by the antennas, the baseline and multipath.
   - A thermally steady F9P keeps its TCXO and hardware biases steadier. That helps GLONASS ambiguity fixing and
     TIMEPULSE stability a little, but gives no centimetre-level improvement.
   - Being "together" on one board does nothing for RTK.
8. **Lock-in.**
   - u-blox's all-band ZED-X20P is in the same 17 x 22 mm size. Whether one footprint takes either module needs
     u-blox's migration guide.
   - Keep an assembly variant: the module unfitted, and a 0 ohm link sending the splitter's second output to a fitted
     UBLOX SMA, as on RC3.

**Recommendation (the coordinator):** RC4, not RC3. RC3's splitter and bias already remove the external splitters and
two cables. RC3 can then host the near-field experiment (item 4), which decides whether the modules can live beside the
transmitter.

## A two-way timing link (looked at 2026-12-26; not scheduled)

The owner asked how hard it would be to put a version of the RabbitEars radio (5.8 GHz, one carrier, one antenna,
the two ends sending in turn) onto the DroneChirp boards. The answer, with the schemes compared and several ground
stations computed, is [TIMING_LINK_OPTIONS.md](TIMING_LINK_OPTIONS.md). For this pod: it does not fit RC3.2 (no free
lane, no spare power, and the radio's filters do not suit 3.75 Gb/s). It would be an RC4, or a small host of its
own beside the pod.

