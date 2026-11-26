# Design review brief: DroneChirp-TXR, rev A

**Nothing you say in the chat will be read or kept. Your review exists only if it is a file in your directory.**
Make a directory

    design_reviews/<YYYY-MM-DD>_<YourModel-Version>/

at the top of this repository. Date it the day you start and name it after yourself, using letters, digits, dots,
hyphens and underscores only: `2026-11-23_GPT-5.2`, `2026-11-23_Gemini-4-Argon`. Write your report as `REPORT.md`
inside it.

Creating that directory and writing into it is **required**; it is not a change to the project. Write your verdict
and your findings table into the report first, then fill in the details, so a half-finished report survives an
interruption.

## 0. Ground rules

Several reviewers work on this repository at the same time, and the author may have the project open in KiCad. So:

- **Only ever create, edit or delete files inside your own directory.** Notes, scripts, logs, renders, simulations,
  copies, patches and the report all go there.
- **Do not change git.** No add, commit, rm, mv, checkout, switch, restore, reset, stash, branch, tag, clean,
  rebase, merge, pull or push. Reading commands are fine: log, show, diff, blame, grep.
- **Do not run any generator, simulation or check in place.** They rewrite files that the other reviewers are
  reading:
  - `gen/*.py` rewrites `hardware/`, `build/` and `gen/vendored/`;
  - `sim/*.py` rewrites `build/*.json` and `docs/images/`;
  - `mfg/*.py` rewrites `build/` and `mfg/out/`;
  - `tools/jlc_api.py`, `tools/jlc_datasheet.py` and `tools/fetch_datasheets.py` rewrite the caches and
    `datasheets/`.

  To build, simulate or try a change, copy the project into your directory first, from the repository's root:

  ```bash
  D=design_reviews/<YYYY-MM-DD>_<YourModel-Version>
  mkdir -p "$D"
  rsync -a --exclude .git --exclude build/ --exclude datasheets/ --exclude design_reviews/ \
        --exclude reference/ --exclude firmware/build/ ./ "$D/project/"
  cd "$D/project"
  ```

  Every script finds its paths from its own location, so the copy builds into itself.
  - `design_reviews/*/project/` is gitignored, so the copy is never committed. Everything else in your directory is
    kept.
  - Put any change you want to propose in your report as a patch (`diff -ru` against the original), so the author
    can apply it through the generators.
- **The build's outputs are in the tree,** so nothing has to be built to review it:
  - the schematic and the board (`hardware/*.kicad_sch`, `hardware/DroneChirp-TXR.kicad_pcb`);
  - the design data (`build/filter_design.json`, `build/filter_lb_design.json`, `build/thermal.json`);
  - the fab package (`mfg/out/`);
  - the renders (`docs/images/`);
  - the documents.
- **Datasheets are not in git** (copyright). Fetch what you need into your copy: `python3 tools/jlc_datasheet.py
  <LCSC code>` writes into the copy's `datasheets/`. Or read the vendors' pages.
- **Settle disagreements with a datasheet, a calculation or a simulation**, not by memory or majority. A finding
  with a number and a source outranks a verdict.
- You share one machine with the other reviewers:
  - no long background jobs;
  - openEMS runs of more than about 20 minutes only if you say so in your report;
  - no `/tmp` files with common names: use your directory.
- Other reviewers' directories may already be there, the author's among them. Do not read them until your own report
  is written: the rounds are worth most when the reviews are independent.

## 1. What it is

A SYZYGY **transceiver** pod (TXR-2 pinout, Samtec QTH-020-01-F-D-DP-A, the 0.5 mm connector, not the standard pods'
QTE) for the Opal Kelly Brain-1's Port B. It turns two of the Brain-1's GTP lanes into two calibrated test signals for
a drone to fly over a radio telescope.

The signal path:
- The FPGA plays a designed 6000-bit pattern on each lane at 3.75 Gb/s. On the pod, each lane is retimed by an
  onsemi NB7V52M D flip-flop, clocked at 3.75 GHz by an LMX2572. The LMX2572 is locked to a GPSDO's 10 MHz from an
  SMA, squared by an LTC6957-2.
- Each flip-flop's CML output feeds a balun, then a PE4259 switch pair. The pair picks one of two filters:
  - the high band, 300-1500 MHz: a 5th-order high-pass and a 7th-order elliptic low-pass with traps;
  - the low band, 20-250 MHz, for global 21 cm experiments of the EDGES / MIST / REACH / SARAS kind.
- After the switches come four printed quarter-wave stubs (4.4-7.2 GHz), a 470 ohm detector tap into an LTC5582, a
  PE43711 attenuator (0.25 dB steps), a 10 dB pad, ESD protection and a right-angle SMA jack.
- A 117.1875 MHz reference (an LMK1D1204 off the LMX2572's second output) clocks the GTPs, so the bit clock and the
  retiming clock share one source.
- A PPS from a second SMA goes to the FPGA's fabric.

The thermal design:
- Everything that sets the signal sits in a heater-regulated zone, cut off from the connector end and from the jacks
  by two routed slots.
- Three linear heater loops (BCP56 plus 2 ohm 2512 resistors, on the bottom) hold it near 65 C, sensed by four
  TMP117s. A hardware cut-off at 85 C gates the heaters.
- A printed two-part cover (`mech/`) closes over the zone.

Control:
- An STM32G071 pMCU sets up the PLL and the attenuators and runs the heater loops. It also logs telemetry and
  answers the SYZYGY DNA on the pod's I2C bus.

The design goal, in the author's words: **"stability with fluctuating power and temperature and everything else that
fluctuates on a drone ... have the signal that goes into the antenna be as similar as reasonably possible to the lab
calibration runs."**

Everything was generated by the Python under `gen/`, `sim/`, `mfg/` and `tools/`, from a conversation with Claude
(`CLAUDE_CODE_CHAT.md`). Nothing was drawn by hand. Read the generators as well as their output.

| read | for |
|---|---|
| `README.md` | the one-page summary and specifications |
| `PLAN.md` | the design argument, section by section: why each part, the level budget, the filter, the clocks, the thermal design, the cost |
| `docs/INTERFACES.md` | the pin map, the pMCU's registers, the pod-to-carrier protocol, shared by the schematic, `firmware/` and `gateware/` |
| `docs/LAYOUT.md` | the floorplan and why |
| `sim/LOW_BAND.md`, `sim/em_stubs/README.md`, `sim/THERMAL_LAYOUT.md` | the low band, the openEMS check of the stubs, the heater layout study |
| `gen/sch_signal.py`, `gen/sch_control.py`, `gen/sch_heat.py` | the three sheets as drawn |
| `gen/parts.py`, `gen/pintables.py`, `gen/symbols.py` | every part (value, footprint, LCSC code); every IC's pin table, transcribed from its datasheet with the line quoted |
| `gen/outline.py`, `gen/placement.py`, `gen/routes.py` | the outline, the placement, the route plan |
| `tools/net_check.py`, `tools/pin_audit_config.py` | the path walks and the power/pair audit's configuration |
| `CLAUDE_CODE_CHAT.md` | what was asked, and why each thing is the way it is |

## 2. The claim to break

"Plugged into a Brain-1's Port B, with a GPSDO's 10 MHz and PPS on its SMAs, two of these pods produce at their jacks
the same signal in flight as in the lab calibration run. The signal is the same in level to a fraction of a dB, in
spectrum and in timing, within the stated temperature and supply ranges. JLCPCB will build them from `mfg/out/` as it
stands, and nothing on the board or in its documents is wrong."

The board's own numbers, each of which a script computes:

<!-- FILL AT RELEASE: ERC, DRC, net_check, pin audit, levels, filter masks, thermal, power, counts, cost -->

## 3. What to attack

Each item names where to look. Disagreement is welcome. The most useful form is a numbered finding with a file and
line, or a reference designator and net, and a number with its source.

1. **The SYZYGY interface** (`gen/sch_control.py connector()`, `docs/INTERFACES.md`, `docs/research/`; the SYZYGY
   specification v1.1, tables 4 and 7, and figure 6).
   - **The TXR-2 pinout pin by pin:** the lanes' P/N, the REFCLK and P2C clock pins, the I2C, the 5 V / 3.3 V /
     VIO pins and the grounds.
   - **The connector part:** QTH-020-01-F-D-DP-A, and its mating with the carrier's QSH.
   - **The footprint's position and side:** J1 is on the bottom at the TXR template's spot. Check pin 1's corner from
     the placed pads, as seen in the specification's own figure.
   - **The DNA's contents:** `firmware/tools/make_dna.py`, `pod_dna.json`, the power requests.
   - **Power within what a TXR port may draw:** 5 V up to about 1.3 A, with the heaters. Is that within what the
     specification and the Brain-1 allow on Port B?
   - **Start-up:** what happens before the pMCU runs, and with VIO absent?
2. **The retiming** (`gen/sch_signal.py channel()`, `PLAN.md` section on retiming; the NB7V52M datasheet).
   - **The D input** from a GTP's CML through the AC coupling. Find its common mode against the datasheet's VIHD /
     VILD.
   - **The shared VT bias** (49.9 / 150 ohm from +2V5_CML) against the datasheet's input currents.
   - **R and R-bar:** the reset logic, through 1 k / 1.2 k from a 74LVC1G08 on +2V5_CML. Are the reset levels inside
     the datasheet's?
   - **The outputs' bias.** Broadband chokes to +2V5_CML: do they keep |Z| high from 20 MHz to 1.5 GHz with no dips?
   - **Setup and hold at 3.75 GHz.** How does the gateware's 5 ps-step delay centre the clock on the eye? Is the
     range enough across temperature and lane skew? Look at `gateware/` and `firmware/`.
   - **What a missing clock, or a lane that stops, puts on the jack.**
3. **The clocks** (`gen/sch_signal.py ref_input()`, `pll()`, `fanout()`, `refbuf()`; `sim/pll_loop.py`;
   `firmware/tools/lmx2572_regs.py`).
   - **The reference input:**
     - the LTC6957-2's input range against a 10 MHz sine or square from a Leo Bodnar GPSDO, at its programmable
       levels;
     - what an absent reference does;
     - the 50 ohm termination and the ESD protection.
   - **The LMX2572:**
     - the frequency plan, 10 MHz to 3.75 GHz with RFoutB at 117.1875 MHz;
     - the loop filter's phase margin and bandwidth;
     - the register values;
     - its supplies and decoupling.
   - **The ADCLK944 fanout to both flip-flops:** levels, AC coupling, terminations, the unused outputs.
   - **The LMK1D1204 to the GTP REFCLK and the P2C clock:** the input bias and the output levels against the GTP's
     REFCLK requirements.
4. **The analog chain** (`sim/budget.py`, `sim/filters.py`, `sim/filters_lb.py`, `sim/LOW_BAND.md`, `sim/rfparts.py`,
   `sim/em_stubs/`).
   - **The level budget,** flip-flop to jack, in both bands: the in-band level at 0 dB attenuation, and the
     attenuator's range.
   - **The high-band filter's masks,** nominal and Monte Carlo: insertion loss to 1.5 GHz, GPS L1, and 2.5-8 GHz.
   - **The low-band filter's masks.**
   - **The PE4259s:**
     - their DC conditions; the datasheet requires 0 V DC or a series block on each RF port;
     - their isolation;
     - the unselected path's ripple on the selected one;
     - their behaviour above 3 GHz, where the datasheet stops;
     - the band-select default before the pMCU runs.
   - **The stubs' EM results,** and whether the layout as built matches the 2.0 mm pitch and the finger vias they
     assume.
   - **The detector tap:** its coupling and its effect on the line. Does the LTC5582 work down to 20 MHz?
   - **The 10 dB pad's match, the ESD part's capacitance at 1.5 GHz, the SMA launch.**
   - **The loopback taps to the GTP receivers:** their level and their effect on the main path.
5. **The 1-bit signal** (`sim/onebit_spectra.py`, `sim/pattern_pair.py`, `sim/link_quality.py`). The pattern puts
   energy out of band.
   - With each band's filter, what reaches the antenna in FM (88-108 MHz), airband, GPS L1/L2/L5, and 2.4 GHz?
   - Is any of it a regulatory or a safety problem for a drone? The drone's own GPS receiver sits centimetres away.
6. **Power** (`gen/sch_control.py power()`, `ldo()`; the TPS7A9401 datasheet).
   - **The three TPS7A9401s:** dropout from the SYZYGY 3.3 V and 5 V rails at their tolerances, NR/SS and FB_PG,
     their noise into the PLL.
   - **The PTC on 5 V and the ferrite on 3.3 V.**
   - **Sequencing between the rails,** and between the pod and the carrier's VIO.
   - **The heaters' 5 V current** against the rail's limit and the connector pins' rating.
   - **Redo the power-pin audit yourself (section 4).**
7. **The thermal design** (`gen/sch_heat.py`, `sim/thermal.py`, `sim/thermal_layout.py`, `sim/THERMAL_LAYOUT.md`,
   `firmware/tools/heater_design.py`, `mech/cover.scad`).
   - **The three loops:**
     - op-amp, BCP56, sense resistor, PWM-and-RC set point;
     - stability, with the thermal time constants;
     - the transistor's dissipation and SOA, in the worst air with the rail high.
   - **The model:**
     - its heat-transfer coefficients (cover, prop wash);
     - the claim that the critical parts stay within about 1 C of the lab across the flight cases;
     - what the sensor placement can and cannot see.
   - **The 85 C cut-off:** TMP117 alerts wire-ORed into the drive gates. Does it fail safe with a sensor dead, a
     missing pull-up, the pMCU hung, or the EEPROM never programmed?
   - **The cover:** fit and material, and whether it matches what the model assumes.
8. **The pMCU and its pins** (`gen/sch_control.py mcu()`, `pulls_and_monitors()`, `docs/INTERFACES.md`, `firmware/`).
   - **Every pin's function against the STM32G071CBU6's alternate-function table:** the SPI, both I2C buses, the
     ADC channels, the timers for the heater PWMs.
   - **Boot pins, the reset, SWD on the Tag-Connect.**
   - **Each control line's default before the firmware runs:** TX_EN, FF_EN, BAND, the attenuators' LE, PLL CE.
     Does every default leave the outputs silent or safe?
9. **The layout** (`hardware/DroneChirp-TXR.kicad_pcb`, `gen/routes.py`, `docs/LAYOUT.md`, `sim/rf_lines.py`).
   - **The 50 ohm CPWG lines** against the stack-up (JLC04161H-7628), and their via fences.
   - **The differential pairs:**
     - lane, clock, REFCLK, P2C;
     - their impedance, length matching, and the places they change layer;
     - the In2 stripline crossing under lane A.
   - **The return paths:**
     - In1 is solid ground. What crosses splits in In2's supply pours?
     - The slots and their bridges: does anything high-speed cross a slot away from a bridge?
   - **Decoupling distances at every RF chip's supply pins.**
   - **Exposed-pad vias, thermal relief, and the heater copper's widths for 0.4 A.**
   - **Clearance of the jacks, the holes and the connector to everything.**
   - **DRC:** run it yourself in your copy and read every item, waived or not.
10. **Mechanics.**
    - The pod hangs 12 mm over the Brain-1 and reaches about 96 mm past it, with right-angle SMAs and cables on the
      far end. How should the far end be supported (the M2 holes)? Will the connector take a cable's pull, with a
      drone's vibration?
    - The cover's clearance over the tallest parts and round J1.
11. **Firmware and gateware against the board** (`firmware/`, `gateware/`, `docs/INTERFACES.md`). Do the register
    map, the pin map and the start-up sequence in the code match the schematic? Do the gateware's lane assignments
    and polarities match the pad trace (section 4)?
12. **The JLCPCB package** (`mfg/out/`, `mfg/make_release.py`, `mfg/jlc_rotation.py`, `build/COST_ESTIMATE.md`).
    - **Two-sided assembly:** J1 and the heaters on the bottom. Is that allowed with these parts? What does it cost?
    - **Each LCSC code's description against its value and package; stock.**
    - **The CPL rotations,** especially the QFNs, the SC-70s and the right-angle SMAs.
    - **Polarity marks.**
    - **Parts JLCPCB may not place,** such as the 0.5 mm QTH on the bottom.
    - **The order form's settings:** stack-up, impedance control, finish, via-in-pad.
13. **The documents.** Do README, PLAN, INTERFACES, LAYOUT and the sim notes agree with each other and with the board?
    Every number the board does not check is a finding if it is wrong.
14. **What is most likely to make a board dead or wrong on arrival,** and what in the design or the bring-up would
    catch it? The author's own list is in `PLAN.md`; what is missing from it?

## 4. The standard

The author follows a rules file that is not in this repository. Its points that apply here are restated as checks:

- **Every power pin of every IC, by voltage.** Transcribe each IC's power, supply, bias and reference pins from its
  datasheet into a table in your report: pin number, name, the range it needs, and the datasheet line. Then check
  the rail each pin gets in the netlist, with the rail's tolerance.
  - Do this yourself, from the datasheets. `tools/pin_audit_config.py` and its output are the author's version, not
    evidence.
  - A schematic note or a comment that says "verified" is not evidence either.
- **Every pair's polarity, connector to chip.** Walk each line from J1's pin to the chip's pin, by pin function,
  through every part in its path:
  - the two lanes to the flip-flops' D and D-bar;
  - the loopback taps back to the GTP RX pins;
  - REFCLK and P2C_CLK;
  - the clock fanout's pairs;
  - the flip-flops' Q / Q-bar into the balun.

  Say which way round each lands, and what the gateware must invert.
- **Every connector that follows a standard, against the standard's drawing, from the placed pads.** Check J1's
  pin 1 and row order against the SYZYGY specification's figure, from the pad coordinates and the footprint's side and
  rotation, with the viewpoint stated.
- **Parts that are not fitted are checked both ways:** as built, and with each DNP option fitted. The DNP options
  are the PGA-103+ amplifier and the 49.9 ohm PPS termination.
- **Every LCSC code checked against its description and its land pattern.** Every CPL rotation is either read in a
  real preview or marked predicted.
- **No hand soldering:** JLCPCB fits everything.
- **One source of truth for every fact,** and every number in a document checked against the build.
- **A reproducible build from scripts, relative paths only.**
- **Above about 500 MHz, check every path where a millimetre matters against an EM model of the copper as built,**
  not as intended.

## 5. The tools (in your copy)

Run everything in your copy. KiCad 10 is found by `tools/kienv.py` (`kicad-cli` on PATH, or `KICAD_APPIMAGE` pointing
at a KiCad 10 AppImage). The sim/ scripts need numpy, scipy and scikit-rf; the EM check needs openEMS.

| command | what it does | writes |
|---|---|---|
| `python3 gen/library.py` | symbols and footprints, from gen/symbols.py, gen/pintables.py, gen/parts.py, gen/footprints.py | `hardware/lib/` |
| `python3 gen/schematic.py` | the four sheets and the root; prints every accidental touch, net problem and overlap | `hardware/*.kicad_sch` |
| `python3 tools/sch_check.py` | KiCad's ERC at every severity, and the netlist | `hardware/checks/erc.json`, `netlist.net` |
| `python3 tools/net_check.py` | walks every signal path pin by pin (each band of each channel, the clocks, the loopbacks, the band controls) | nothing |
| `python3 tools/pin_audit.py tools/pin_audit_config.py -v` | every power pin by voltage against its data sheet's quoted range; every pair's polarity; each not-fitted part fitted | nothing (the author's output: `tools/pin_audit.out`) |
| `python3 gen/placement.py` | the placement | `build/placement.json`, `build/view/placement.png` |
| `python3 gen/board.py --planned` | the board with only the planned copper (RF lines, fences, pairs, fan-outs) | `hardware/DroneChirp-TXR.kicad_pcb` |
| `python3 gen/board.py` | the board, routed | the same, and `build/route_log.txt` |
| `python3 tools/render_pcb.py [name=layers] [--crop x0,y0,x1,y1]` | renders layers to PNG | `build/view/` |
| `python3 sim/budget.py`, `sim/filters.py`, `sim/filters_lb.py`, `sim/filters_bank.py`, `sim/bias_lb.py` | the level budget, the filters (fits, masks, Monte Carlo), the output feed | `build/*.json`, plots |
| `python3 sim/thermal.py`, `sim/thermal_layout.py --show placed --tset 65` | the thermal model on the placed board | `build/thermal*.json` |
| `bash sim/em_stubs/run_all.sh` | the openEMS check of the printed stubs (long: hours) | `sim/em_stubs/out/` |
| `python3 sim/pll_loop.py`, `sim/onebit_spectra.py`, `sim/pattern_pair.py` | the PLL loop; the 1-bit patterns' spectra | `build/` |
| `python3 mfg/cost_estimate.py` | the order's cost from JLCPCB's live prices | `build/COST_ESTIMATE.md` |
| `python3 mfg/make_release.py` | gerbers, drill, BOM, CPL, prints | `mfg/out/` |
| `make -C firmware test` | the pMCU firmware's host tests | `firmware/build/` |
| `python3 -m pytest gateware/sw` | the Linux tools' tests | nothing |
| `python3 -c "import sys; sys.path.insert(0,'tools'); import kienv; kienv.cli('pcb','drc','--format','report','--severity-all','--schematic-parity','-o','drc.rpt','hardware/DroneChirp-TXR.kicad_pcb')"` | KiCad's DRC as the board stands | `drc.rpt` |


## 6. Already known or decided

<!-- FILL AT RELEASE -->

## 7. The report: `REPORT.md` in your directory

It must stand alone: the author reads it without the chat, beside the other reviews.

1. **Verdict**, one paragraph: order as it is; order after named fixes; or do not order. Say how sure you are.
2. **Findings**, most severe first, numbered. Give them first as a table (number, severity, where, one line), then
   each in full:
   - **severity:**
     - **blocker:** the board cannot be made, will not work, or is unsafe on a drone;
     - **major:** a feature is likely to fail, a part is outside its ratings, or the signal will differ between lab
       and flight by more than the claim;
     - **minor:** works, but worse than it should;
     - **nit**;
   - **where:** file and line, or reference designator and net;
   - **what is wrong,** and what you expected;
   - **the evidence:** a calculation, a datasheet's figure and page, or a simulation, DRC or render you made and kept
     in your directory;
   - **the fix you propose,** as a change to the generator where that applies;
   - **how sure you are.**
3. **Section 3's questions,** each answered by number.
4. **Section 4's tables:** the power pins and the pair walks, written out.
5. **What you checked and found right,** so the next round need not repeat it.
6. **What you could not check,** and why.
7. **Publishing:** anything that should not be in a public repository, such as copyrighted text or drawings,
   personal information, absolute paths or keys.
8. **Patches,** if any, as files in your directory, listed here.

Write the report as you go. If you are stopped, a half-finished report beats none.
