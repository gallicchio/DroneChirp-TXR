# Things only a person can fetch (running list, started 2026-11-24, Prompt 30)

Only what is still outstanding. When something arrives, I record what it says in the document that uses it and in
CLAUDE_CODE_CHAT.md, and drop it from here. **Bold** marks what blocks work now.

Where to put what you get:
- papers go in `docs/papers/`, vendor files and stock snapshots in `docs/datasheets/` (both git-ignored);
- answers from people can go here, under the item.

## Questions for the telescope teams, if you know someone

**Q1. CHORD.** Hendricksen's thesis showed the digitiser board has no anti-alias filter of its own, and the ADC
interleaves 8 ways (docs/research/TELESCOPE_FRONT_ENDS.md). Still to find:
- **Which instrument the first CHORD flights calibrate:** D3A, the pathfinder, or CHORD's own dishes.
  - D3A samples at 800 MS/s in three Nyquist zones and folds like CHIME.
  - CHORD samples at 3.2 GS/s.
  - This decides which pattern to fly.
- Where CHORD's single anti-alias filter sits in the analog chain, and its S21 over 1.4-3.2 GHz or its part number. With
  row D-6 this is a refinement, not a blocker.

**Q2. DSA-2000.** Shila's thesis gave an AD9207 ADC behind a distributed inverse-Chebyshev low-pass on each fiber receiver.
Still to find:
- the sample rate and Nyquist zone;
- that low-pass's cutoff and stop band;
- the channel width and the PFB's taps and window;
- whether the digitiser is still the AD9207 on the RCF card or now an RFSoC (a 2026 overview says RFSoC).

Q3. CHIME: the custom Mini-Circuits BPF-600-2+'s rejection curve or S-parameters. Only "> 20 dB at 390 and 815 MHz" is
published. This is low priority: the CHIME pattern already keeps its power inside 400-800 MHz.

## Part prices and stock

S1. Rev B's consigned parts at Mouser and at Mini-Circuits direct.
- **The parts:** PE42540, ADL5904, NB7V52M and B8666, and since Prompt 32 the LFCV-1450+.
- **Why:** sim/consigned_parts/README.md has Digi-Key prices only (Mouser timed out on 2026-11-23). The LFCV-1450+ is
  priced from Mini-Circuits' list ($6.25).
- **Needed before ordering.**

- **2026-12-24: superseded.** What is consigned now, with that day's stock and prices, is `mfg/release/PARTS_STOCK.md`
  and the consigned list beside it: ADL5904, LFCV-1450+, B8666 and the S0911-46R clips, all at Digi-Key.
  S1d and S1e below are answered there too: every line they name was in stock that day.

S1d. **The MMCX test jack's stock at JLCPCB, for RC3** (the consistency audit, 2026-12-09). C3174373
(Samtec MMCX-J-P-H-ST-SM1; J102, J103, J104, J702, J802: five a board) read 11 in stock in JLCPCB's parts API on
2026-12-09 20:55, against 10 for two assembled boards and 25 for five (it read 56 on 2026-12-01). `mfg/cost_estimate.py`
on RC3's netlist (build/COST_ESTIMATE.md) flags it. **Check it in a cart before the order.** Nothing is reserved:
parts are reserved near ordering (the coordinator's ruling, DECISIONS "Six questions from the consistency audit").
- **Footprint-compatible alternates** (JLCPCB's parts API, 2026-12-09 21:18): the same Samtec jack in other packaging,
  so the same land pattern (MMCX_Samtec_MMCX-J-P-H-ST-SM1_Vertical):
  - **C20374233, MMCX-J-P-H-ST-SM1-TR** (tape and reel): 20 in stock, $3.64 / $3.56;
  - **C5674247, MMCX-J-P-H-ST-SM1-K-TR** (tape and reel with Samtec's "-K" pick-and-place pad): 17 in stock,
    $3.14 / $3.06.
  With the first choice's 11, the three codes hold 48, against 10 for two assembled boards and 25 for five. Confirm in
  the cart that each listing is the SM1 (surface-mount) jack, and that a "-K" pad is acceptable to JLCPCB's placement.
- Not footprint-compatible (other makers' SMD MMCX, a different land pattern), so not alternates without a footprint
  change: BWMMCX-KEF (C5250057, 3,134), DL-MMCX-KEF-180 (C2999837, 1,173), KH-MMCX-PBS (C910124, 755).
- **2026-12-18 09:20 (RC3's release cost estimate):** C3174373 read 401 in stock, so the alternates are not needed
  on that day's stock.

S1e. **Five RC3 lines short at JLCPCB on 2026-12-18** (build/COST_ESTIMATE.md, "Short at JLCPCB on the day", at
09:20; "needed" includes attrition and minimum buys for two assembled boards):
- C42389461 HoYH0805-3/4W-50mR-1% (R494, R495, R496, R498, R901; build/COST_ESTIMATE.md prints only the first
  four): 2 in stock, 97 needed;
- C779410 TLV9064IPWR (U501): 3 in stock, 32 needed;
- C2220908 GJM1555C1H4R6WB01D (C2305, C3305): 0 in stock, 220 needed;
- C4989717 LFCG-1800+ (FL2304, FL2403, FL3304, FL3403): 1 in stock, 8 needed;
- C186700 LP5907MFX-2.8/NOPB (U901): 21 in stock, 28 needed.
- **Needed before ordering:** re-run `python3 mfg/cost_estimate.py` near the order. For any line still short, choose
  one of three: an in-stock code with the same footprint and value, a JLC pre-order, or a consigned part. The 4.6 pF
  capacitor is a filter value (chains.py's planned fit), so a substitute must keep the value and the GJM's Q.
- **Prepared (pod agent 23's S1, 2026-12-18; build/rc3/a24s/s1/S1_REPORT.md):** in-stock drop-ins for lines 1, 2
  and 5, with the same footprints, values and pins: C5141277 RALEC LRE0805-2CR050F5 (0.5 W; worst case on the board
  0.2 W), C2866123 TLV9064QPWRQ1 and C2861774 LP5907QMFX-2.8Q1. The codes-only patch is
  build/rc3/a24s/s1/patch/s1_abc_ralec.patch (363321c3). Its identity test leaves 0 of 15,795 copper items changed;
  U901's upload rotation goes 270 -> 180 from the new code's JLC drawing (preview_check: 0 wrong). Lines 3 and 4 have
  no drop-in, but both substitutes pass their Monte Carlo reruns on R1 (S2, build/rc3/a24s/s2/S2_REPORT.md):
  C1855288 (4.6 pF +-0.1 pF) moves no bar by more than 0.05 dB; C4989808 LFCG-1700+ (a value change on FL2304,
  FL2403, FL3304, FL3403) leaves row C's 2.5-3.7 GHz stop band at 41.48 dB against 40. Line 4 keeps the LFCG-1800+
  if JLCPCB has 8 or more. Install everything once, at the order, after a fresh stock read (DECISIONS 2026-12-18).

S1c. **BLOCKER for the order:** U412's stock in a JLC cart (Pod release agent, 2026-11-27).
- **Why:** U412 became the ADS7128IRTER (C2867992) on 2026-11-27, because the TLA2528IRTER (C2866175) had 1 in stock
  against the 4 an order of 2 assembled boards buys. `tools/jlc_api.py` read 615 in stock at 11:18 that day. That is
  the parts search, not a cart.
- **Needed:** add the release's BOM to a JLCPCB cart and see U412's line placed, with no shortage flag.

S1d. RC2.1's two order-form prices, read in a JLCPCB cart with the release's Gerber zip uploaded (Pod release agent 2,
2026-12-01). Not a blocker.
- **The 0.25 mm via option.** Every via on RC2.1 is a 0.25 mm hole in a 0.45 mm pad, so the form's "Min via hole
  size/diameter" is 0.25mm/(0.35/0.4mm), not the default 0.3mm/(0.4/0.45mm). JLCPCB's published rule says this costs
  nothing:
  - its quote page (read plainly 2026-12-01): "For multi-layer boards, if the via diameter>=0.45mm, the 0.2mm hole is
    also without an extra charge";
  - its capabilities page: "0.2mm or 0.25mm hole size with via diameter less than 0.45mm, will cost more".
  - The cart's price panel is the proof. Both pages render their prices by script, so a fetch can't read the panel.
  - Needed: the PCB price with the default option and with 0.25mm/(0.35/0.4mm), the rest of
    mfg/release/FABRICATION_NOTES.txt set.
- **Epoxy Filled & Capped on six layers.** JLCPCB's news of 2026-11-30 says via-in-pad (POFV) on 6-20 layer boards is
  free. Needed: the cart showing no charge on the Via Covering line.
- Where it goes: FABRICATION_NOTES.txt quotes both rules (mfg/fab_notes.py JLC_SAID); a measured price goes into
  mfg/cost_estimate.py's FEES.

S2. Only if the ECP5-5G is pursued: the ECP5-5G Versa board (LFE5UM5G-85F-EVN) at Digi-Key.
- Mouser has none (Jason, 2026-11-25): 103 on order for 2027-01-01, 31-week factory lead.
- It is the board to prove 3.75-5 Gb/s on the open toolchain before an ECP5 board is laid out.

S3. Only if a module replaces the Brain-1 (docs/research/MODULES_COMPARED.md):
- Enclustra Mercury XU5 (ZU4EV): price and lead time (quote only);
- MYIR MYC-CZU4EV-V2: stock and lead time (proforma order);
- Critical Link MitySOM-A5E Mini: the module's price.

## Vendor files that need a sales contact

V1. RF360 B8666 (row C uses three).
- **Want:** its S3P file, and the ANT-CELL attenuation over 1559-1610 MHz as a limit.
- Today's model is digitised from a 150 ppi plot (sim/notch_parts/README.md).
- **How:** RF360 releases them through Qualcomm RF360 sales; ask with samples.

V2. MACOM ETC1-1-13: its temperature plots, "available on request". The balun's drift is an assumed bound in the
lab-to-flight budget (sim/PARTS_STABILITY.md).

V3. onsemi NB7V52M: its rise/fall skew (duty-cycle distortion) and that skew's drift. Neither is published.
- It sets how much of output B leaks onto A's lines (docs/research/ORTHOGONAL_PAIR.md).
- It is the largest unknown in the lab-to-flight phase budget.
- **How:** ask onsemi applications. Otherwise, measure it on board 1.

V4. Aaronia BicoLOG 30100: its VSWR or return loss, from Aaronia directly.
- The brochure in docs/datasheets gives only "Nominal Impedance 50 Ohm", gain and antenna factor.
- It matters only if that is still the antenna.

V5. Only if a Kria carrier is designed: the rest of AMD's KR260 files, behind its sign-in form.
- The schematic is in hand (docs/datasheets/xtp743-kr260-schematic.zip).
- Still behind the form: the BOM xtp757, the layout xtp756, and UG1091's attachments (the xtp748 schematic checklist,
  the xtp688 trace delays and the xtp685 XDC).

## DroneChirp-ECP5 (the second board; its own list: ~/pcbs/DroneChirp-ECP5/docs/TO_FETCH.md)

E1. A Lattice Diamond PCS configuration for the ECP5-5G's DCU, from a machine with Diamond and its free licence.
- **The configuration:** 10-bit SERDES (10BSER), 5.0 Gb/s, 312.5 MHz refclk x16, 2:1 gearing, both channels of DCU0,
  with CTC and 8b10b bypassed.
- **Send back:** the generated attribute file, or the PCS module's Verilog with its parameters.
- **Why:** the open toolchain's undocumented TX-PLL and CDR settings (D_CMUSET*, D_SETICONST_*, D_SETIRPOLY_*,
  D_REQ_ISET, D_PD_ISET, CHx_DCO*) come from a sample at an unrecorded rate. liteiclink has run 5 Gb/s only at 250 MHz
  x20, which a 5 GHz VCO cannot make.
- **Value:** a diff against Diamond's values is the cheapest check before the board exists. Not blocking: the gateware
  builds and meets timing either way.


## Power integrity (simulation agent S3, 2026-11-26)

- **Samsung MLCC s2p at DC bias** (CL05B104KO5NNNC, CL05A105KA5NQNC, CL10A106MA8NRNC, CL21A226MAQNNNE,
  CL10A475KO8NNNC at 1.2, 2.5, 3.3 and 5 V). Samsung's MLCC tool (weblib.samsungsem.com, "MLCC" -> part -> Download)
  makes them; a scripted call to its download service was refused by this session's permission check, so it needs a
  person with a browser. Save to datasheets/caps/raw/samsung/. Not blocking: sim/pi scales the 0 V files by
  Samsung's DC-bias curves.
- **The Brain-1's 5 V and 3.3 V supplies:** their regulators, switching frequencies, output ripple and output
  impedance at Port B (Opal Kelly). sim/pi assumes 20 mVpp at 0.5-3 MHz and 10 mohm + 3 nH. Not blocking.
- **NB7V52M delay against VCC** (also under onsemi above) and **the LMX2572's output phase against VCC**: unpublished;
  sim/pi/jitter.py uses the data-sheet bound (164 ps/V) for the NB7V52M and leaves the LMX2572 out.

## Simulation models (simulation agent S1, 2026-11-26)

What was found is in datasheets/em_models/ (git-ignored; MANIFEST.json lists every file, its range and source) and
sim/em_lib/README.md section 4. Still missing, each needing a person (a licence click, a login or a sales contact):

- **pSemi PE43711: S-parameters and IBIS.** Behind pSemi's software-and-models click-through licence
  (psemi.com/company/software-and-models-terms-conditions?productId=pe43711; then /pdf/zip/pe43711_s-parameters.zip and
  /pdf/IBIS_models/pe43711_ibis.zip). The attenuator is on every transmit path; today it is a circuit fitted to typical
  curves (sim/PATH_MODEL.md section 2). Save to datasheets/em_models/pSemi_PE43711/.
- **ADI ADCLK944 IBIS** (both boards' clock fan-outs): ADI's IBIS links redirect to a licence page
  (analog.com/en/license/ibis-models?mediaPath=/media/en/simulation-models/ibis-models/adclk944.ibs).
- **Samtec QTH-020-01-F-D-DP-A S-parameters** (the SYZYGY connector, the pod's GTP lanes at 3.75 Gb/s): samtec.com
  refuses scripts; its models come through a disclaimer and an e-mail form, or from SIG@samtec.com. Only 2005 PDF test
  reports are in hand (differential IL -3 dB at 9.08 GHz). Today's model is a documented approximation (README 2.5).
- **Lattice ECP5-5G SerDes IBIS-AMI** (DCU TX/RX at 5 Gb/s): a Lattice login and a technical-support request.
- **Infineon BGA524N6 S-parameters and noise parameters** (the GNSS LNAs): a myInfineon login.
- **Murata SAFFB1G56AC0F0A S-parameters** (the GNSS SAWs): Murata's database says they exist but serves an empty file;
  probably my.murata.com or sales.
- **ADI ADL5904 input S-parameters, ADI LTC6957-1 IBIS or LTspice model:** none found (the LTC6957 model may ship inside
  LTspice: a machine with LTspice).
- **onsemi NB7V52M IBIS:** none published (NB7V33M's stands in); ask onsemi applications with V3 above.
  **MC100EP196B IBIS** (ECP5 board): only the MC100EP196FA's exists.
- **Models that stop short of 12 GHz** (the boards are checked to 12 GHz): LFCV-1450+ (9 GHz, 41 points: ask
  Mini-Circuits for a 12 GHz file), PE42540 (10 GHz), the GRM 0402 C0G caps (8.5 GHz), GRM1555C1H103 (the 10 nF DC
  blocks, 6 GHz), ETC1-1-13 (3 GHz). Above each file's end the library extrapolates, and says so.
- Murata publishes nothing for the NRND 300 pF (pod) and 130 pF (ECP5) GRM parts; neighbouring values stand in.

## Vendor SPICE models for the heater loops (simulation agent S5, 2026-12-01)

Both need a person with a browser. Neither blocks: `sim/spice/heater_loop_*.cir` run today on TI's own op-amp model
and data-sheet stand-ins for the two pass devices (`sim/spice/standin_models.lib`), and each deck has the line to change
when a file arrives. The ECP5's list has the same two items.

*(The consistency audit, 2026-12-09: both items are moot for the boards to be built. RC3 and the ECP5 fit the
BUK98150-55A/CUF, whose Nexperia model is held (sim/PATH_MODEL.md 11.17); the BCP56 is RC2.1's only, and RC2.1 will not
be ordered. Kept for the record.)*

1. **Nexperia's BCP56 SPICE model** -> `datasheets/spice/BCP56_nexperia/` (RC2.1's pass device, Q501-Q504).
   - **What:** assets.nexperia.com/documents/spice-model/BCP56.txt (and the -16 selection's, if the product page
     lists one).
   - **Tried:** curl and WebFetch both get HTTP 403: Nexperia's file server refuses automated clients (2026-12-01).
     Not fetched any other way.
   - **Unblocks:** the pod's heater loop in ngspice with the vendor's device, in place of the stand-in. The stand-in
     has no quasi-saturation terms, and the pod runs the transistor at 0.35-0.75 V of VCE at full scale
     (docs/THERMAL.md has today's figures).
   - The fitted part is a hongjiacheng BCP56-16 (LCSC C41375109), so Nexperia's model stands in for it too.
2. **Infineon's BSP295 SPICE model** -> the ECP5 repo's `datasheets/spice/BSP295_infineon/` (the ECP5's pass device).
   - **What:** the PSpice or SPICE model file from infineon.com/part/BSP295, under simulation models.
   - **Tried:** the part page through WebFetch returns only the site's navigation, and a search found no direct link
     (2026-12-01).
   - **Unblocks:** the ECP5's heater loop in ngspice with the vendor's device.
   - **Tried again (simulation agent S6, 2026-12-01 18:52), plainly with curl's own identity:** infineon.com/part/BSP295
     answers HTTP 202 with an empty body. The Wayback Machine's index of infineon.com/dgdl/ holds the BSP295's data
     sheets and Infineon's 240-800 V OptiMOS small-signal model zip, but no SIPMOS 60 V or BSP295 model file. Left
     here. Not blocking if the BUK98150-55A/CUF replaces the BSP295 on both boards (adopted 2026-12-01, subject to
     S6's SOA and phase-margin checks; Nexperia's own model of it is held, sim/PATH_MODEL.md 11.17).

Held (fetched with curl's own identity, 2026-12-01): TI's TLV9062 PSpice model rev E, the one model TI publishes for
the TLV906x family, ti.com/lit/zip/SBOMAG1, as the ECP5 repo's `datasheets/spice/TLV9062_ti/tlv9062.lib` (not
committed). `sim/spice/heater_loop_spice.py` looks for it in either repo's `datasheets/spice/`.

## Simulation agent S6 (2026-12-01): the ADCLK905/907/925 data sheet

1. **ADI's ADCLK905/ADCLK907/ADCLK925 data sheet** (analog.com, technical-documentation/data-sheets/ADCLK905_907_925.pdf)
   -> `datasheets/`.
   - **Tried:** curl, plainly: analog.com closed the HTTP/2 stream with no data (2026-12-01 20:33). A retry over HTTP/1.1
     and the Wayback Machine was refused by the session's permission system and not pursued.
   - **Unblocks:** their additive jitter against input slew rate (0.006-0.06 V/ns for REF IN's 10 MHz sine), for the
     LTC6957-1 replacement study (sim/PATH_MODEL.md 11.17.9). Not blocking if the boards go without a squarer.

## FG2's helper C (2026-12-01): the LBE-1421 at 125 MHz (not blocking)

1. **The LBE-1421 configuration software's screens** (Windows, v1.09), to name its fields in docs/HARNESS.md's set-up
   steps. The vendor's product page (leobodnar.com, products_id=399) and data sheet (V1.0) were fetched and give the
   ranges, levels, Low Power Mode and that settings persist; they name no fields.
   - **Tried:** SDR-Kits' "How to setup LBE-1421 Precision GPSDO for VNWA operation" (sdr-kits.net/documents/, a PDF)
     through WebFetch: HTTP 425 (2026-12-01). Not tried another way.
   - **Unblocks:** nothing; the steps stand on the vendor's data and bvernoux/lbe-142x's README.
2. **The LBE-1421's phase noise at 125 MHz.** The vendor's plot (leobodnar.com/files/LBE-1420 phase noise.png) does not
   state its carrier, and sim/pll_loop.py scales the measured 10 MHz figures. A measurement on the bench, or the maker's
   answer (support@leobodnar.com), would replace the assumption in firmware/README.md's 125 MHz row.

## Pod agent 24 (2026-12-11): the GNSS splitter and antenna bias, RC3 netlist revision 10 (not blocking)

1. **Nexperia data sheets** (BAT54 series, PMEG4005AEA, PMEG4005CT): assets.nexperia.com answers automated PDF
   downloads with HTTP 403 (2026-12-11). The copies in datasheets/gnss_bias/ came from other mirrors (LCSC); a person
   with a browser can confirm they are the current revisions.
2. **The Murata SAFFB1G56AC0F0A's ESD rating** (HBM / IEC): its data sheet gives none; Murata applications. Ruling 3
   compared the ESD103's clamp (20 V at 1 A TLP) with the BGA524N6's 2 kV HBM only.
3. **The SAW's S-parameters** (already above, simulation models): the splitter's pod port is modelled from the data
   sheet's VSWR and a worst-phase sweep (sim/gnss_splitter.py); the measured file would replace that.
4. **The Brain-1's 3.3 V regulator and switching frequency** (as the supplies entry above): sim/gnss_bias.py's feed
   filter is judged at 0.1-2.2 MHz and 1-100 MHz for want of it.
5. **ESD103-B1-02EL-TP** (C54561860, 1,957 in stock, DFN1006-2L): JLC's attributes give TECH PUBLIC as its maker and
   0.5 pF (2026-12-11), so it fails the 0.1 pF bar; its data sheet would confirm.  **Infineon ESD101-B1-02EL E6327**
   (C535143, TSLP-2-20, the ESD103's own land; 0 at JLC): its data sheet, for a working voltage of 5.5 V or more and
   0.1 pF or less, as the second source the coordinator asked for.
6. **Maxim (ADI) MAX40203** (C5668579, 3,274 in stock, an ideal diode down to 1.2 V): analog.com timed out twice
   (2026-12-11). With its data sheet the receiver's ideal diode could cover the 48-50 mA corner, where the SparkFun's own
   feed falls under the LM66100's 1.5 V minimum.
