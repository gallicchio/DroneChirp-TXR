# Every signal path and IC port of the pod, walked from its netlist (2026-12-24)

*A walk of RC3's netlist by an agent that saw the netlist, the parts list and the data sheets, and none of the design notes on the
circuits. Its `project/` is a copy of parts of this repository, its `work/` was scratch and is not kept. What became of each finding, from the
session that ordered it (2026-12-24):*

| # | What became of it |
|---|---|
| 1 | Fixed on paper: R153 is ordered as 10 k (`gen/parts.py` BOM_SWAP_REF). The schematic still says 1 k |
| 2 | Fixed: the firmware's limit is 3.02 V, and FB401 is ordered as a 0.05 ohm part, which leaves the PE42540s 3.05 V at SYZYGY's low corner |
| 3 | Was in the firmware already: `heater_fuse_cap_mw()` lowers the 5 V groups' cap as U515 warms |
| 4 | No fault: RC3's image says 1.6 A, the bound for this pin (`firmware/test/test_dna.c`); INTERFACES.md gives 1.45 A at full heat |
| 5 | HARNESS.md corrected |
| 6 | Kept: the bus runs at 100 kHz |
| 7 | Documents corrected |
| open: BGA524N6's output | Settled as far as paper goes: the maker's application note AN420 shows none and takes the output as blocked inside. To be measured at bring-up (BRINGUP.md, the row of TP413) |
| open: B8666's pinout | Settled: ANT 1, GNSS 4, CELL 9 in the maker's sheet (docs/research/REVB_PARTS.md) |
| the others | Bench checks, in BRINGUP.md or left open here |

Input: `project/board/netlist.net` (995 parts, 662 nets), the .kicad_pcb, the BOM, INTERFACES.md, HARNESS.md and the
data sheets in `project/datasheets/`. Parts in `excluded_from_assembly.csv` are treated as open. Pages are PDF pages.
Scripts and their output are in `work/`. **Nothing here is measured.** "Est." marks an estimate.

## 1. Findings, ranked

**No fault was found that makes the board, a channel or a rail dead.** One pinout that could kill row C could not be
checked: the B8666's, whose sheet is missing (see "Open"). No finding needs a change of copper.

| # | Effect | Finding | Proof | Sure? |
|---|---|---|---|---|
| 1 | Performance: REF_MON can miscount or stop | **The REF_MON receiver U105 (SN65LVDS2) has unequal DC resistances at its inputs.** A (pin 3) is biased through R150 10 k, B (pin 4) through R153 1 k, both from REF_MON_BIAS. The part's own input current flows out of both pins, so A sits above B by I x 9 k: 66 mV with the nominal 300 k pull-ups, about 104 mV on a line between the sheet's worst cases. The swing at A is only +-187 mV with the LBE-1421's square, +-143 mV with a +6 dBm sine. The negative peak is then -121 mV (nominal) or -83 mV (worst); at +6 dBm -76 mV or -38 mV. The guaranteed threshold is -100 mV. **Fix: R153 from 1 k to 10 k** (already on the BOM, C25744). The offset falls to +-20 mV (IID +-2 uA). | `work/refmon.py`; sn65lvds2 p6 (II -20 to -2 uA at 0 V, -3 to -1.2 uA at 2.2 V; VITH +-100 mV; CI 5.8 pF typ), p15 (300 k pull-ups) | Topology and arithmetic: sure. Real parts usually switch well inside +-100 mV, so most boards will probably work. |
| 2 | False alarm likely: STATUS[6] and the alert latch | **+3V3 sits close to the firmware's 3.135 V low limit in normal running.** All of +3V3, including the 2.5 V regulator's input, passes FB401 and R498 (0.05 ohm). Est. load 0.65 A typical, 0.83 A maximum. Drop 0.10-0.17 V, so 3.20-3.135 V from an exact 3.30 V at J1, and 3.15-3.085 V if the carrier or the connector loses 50 mV. U411 measures after the bead. The PE42540s' own minimum is 3.0 V, so the RF still works. **Fix: lower the firmware limit for this input to about 3.03 V.** No board change needed. | Currents: nb7v52m (90/110 mA each, x4), adclk944 (139 mA), VT dividers 4 x 12.5 mA. Limit: INTERFACES.md line 362 | Load est. +-20 %. FB401's resistance (0.10-0.15 ohm) is from memory; its sheet is not in the folder. |
| 3 | Performance: 5 V heaters may drop out when hot | **F401 (ASMD1206-200) holds 2.0 A only at 25 C.** Its hold current is 1.74 A at 40 C, 1.58 at 50, 1.42 at 60, 1.17 at 70, 0.93 at 85. Heater groups 2-4 take 1.5 A at the firmware's 7.5 W cap and 1.66 A at hardware full scale. Those cross at about 55 C and 45 C at the fuse. A trip takes away heater groups 2-4 only: U404 and U405 are fed ahead of the fuse. F401 is at (53.5, 17.6), U515 is 5.4 mm away and reads its temperature. **Fix: have the firmware lower the 5 V cap as U515 warms** (about 1.2 A by 70 C), or fit a part with a higher hold current in 1206. | ASMD1206-200_JDTfuse p5; `work/ports.txt` | Sheet figures: sure. Temperature at the fuse: unknown. |
| 4 | Note, check before first power on the carrier | **The DNA's 3.3 V load is 750 mA; INTERFACES.md line 16 itself puts RC3 at 1.55 A at full heat** and calls the 750 mA "RC2.1's figure". A carrier that checks the DNA would be told half the load. | INTERFACES.md line 16. `pod_dna.json` is not in my folder. | Sure of the text; the file is unseen. |
| 5 | Note: 2 dB less reference than the documents say | **OSCinP gets 0.366 of the jack voltage, not "about 0.42".** The LBE-1421's square gives 0.55 Vpp there, not 0.7. +6 dBm gives 0.42 Vpp. The minimum is 0.3 Vpp, so it works. The loss is R106 (150) and R108 (100 across OSCinP/M, with OSCinM at AC ground) on the 37.4 ohm pad. The jack is 42 ohm. Leaving R108 off gives 0.66 Vpp. I do not advise that without the PLL designer's view of the reflection. | `work/refmon.py`, `work/levels.py`; lmx2572 p6 (0.3-3.6 V single-ended); HARNESS.md lines 38-40, 106 | Sure (ideal parts, 2 pF est. at each OSCin pin) |
| 6 | Note | **The sensor I2C bus is for 100 kHz only.** About 20 chips on 4.7 k pull-ups. Est. 150-300 pF gives a rise of 0.6-1.2 us. The limit is 1000 ns at 100 kHz and 300 ns at 400 kHz. If the bus is slow in the lab, change the two pull-ups to 2.2 k. | ads112c04 (tr table); `work/nets.txt` | Capacitance is est. |
| 7 | Note: documents behind the netlist | (a) HARNESS.md says J702/J802 have no series capacitor; C740/C840 (100 pF) are there, which is safer. (b) INTERFACES.md line 382 lists row C as B8666 + N016MD9S + B8666; the netlist and BOM have three B8666. (c) INTERFACES.md's pin table still has REFBUF_SEL on PB9 (line 196), LED_HEAT on PC14 (202) and a 10 k pull-up on THERM_N (218). The netlist has REFBUF_SEL on PC14, HEAT_ARM on PB9 and R536 2.2 k from HEAT_ARM. Lines 259-263 of the same file say so. **Firmware written from the table alone would drive the heater arm line as the clock select.** | `work/ports.txt`; BOM line 55 | Sure |

### Open: not settled from this folder

| Item | What would settle it |
|---|---|
| U703/U803 AO (BGA524N6) has 95.3 ohm to ground (R701/R801) with no series capacitor. The sheet's Fig. 2 shows no output capacitor and does not say AO is blocked inside. If it is not, that stage loses its bias. | The maker's statement that AO is internally DC-blocked, or 0 V measured on AO of any BGA524N6 |
| U106/U107 VRMS go straight to ADS7128 AIN1/AIN2. If the carrier brings +5V up well before +3.3V with a reference connected, est. 0.3-0.6 V reaches an unpowered input (limit AVDD + 0.3 V, ads7128 p5). Low risk, limited by the ADL5904's output. | The Brain-1's order of supplies |
| PA6 (S_ALERT_N) is the ROM bootloader's SPI1 MISO on a blank part (an2606 p260). Its own note says "check on the bench"; I agree. | One look at S2 with a blank part |
| **B8666 pinout (FL2301-2303, FL3301-3303).** The netlist uses 1 = ANT, 4 = GNSS, 9 = CELL, all others ground. The footprint's ten pads are numbered in order round the part, but I could not check the three functions. If they are wrong, row C is dead on both channels. | The maker's sheet for B39162B8666L210, missing here. **Check this one before ordering.** |
| Pinouts of LSM6DSO and 74LVC2G17 (right from memory only), the SMA/MMCX jacks and FB401's ratings | Their sheets, missing here (section 5) |
| Stub lengths (TL201-204), line impedances, RF layout, JLCPCB rotations | Not in this task |

## 2. Paths

"OK" means topology, order, polarity, bias, levels and limits agree with the sheet named.

### Transmit, A (B is the same with the row throws mirrored: section 3)

| Path | Hops | Judgement |
|---|---|---|
| Data | J1.6/8 TX0 P/N -> C202/C201 100 nF -> U201 D_N/D | OK. Crossed on purpose; TXPOLARITY = 1 undoes it. Bias 1.876 V on all VT pins (R201/R202), inside the CML input range. nb7v52m p2-5 |
| Clock | U102 RFoutA -> C123/C124 100 pF -> U103 (VT = VREF, C125) -> 100 ohm to GND, 100 pF -> CLK of U201, U301, U710, U810 | OK. All four P to CLK, N to CLK_N. adclk944 p3-6 |
| Reset | U202 (AND of TX_EN_3V3 and FF_EN_A, 2.5 V supply) -> R204 1.2 k / R203 1 k -> R_N | OK. 1.36 V holds reset, 2.5 V runs. With VIO off, R405 and R406 hold it in reset, as SYZYGY 2.5 (p14) asks |
| Output | Q/Q_N -> 100n + 330n + 10u chokes to +2V5_CML; 10 nF -> T201 3/5; T201.1 -> U206 RFC | OK. T201 pins 2 and 4 grounded. etc1-1-13 p1, p3. The sheet drives pin 2 and grounds pin 1; swapping them only turns the phase over |
| Rows | U206 -> four filter rows -> U207 | OK. All eight rows meet the matching throw. LC parts computed: A flat to 360 MHz; B 200-1200; C from 700; D from 200 (`work/rows.py`, bought filters taken as ideal lines). LFCG pads 8/4 and LFCV pads 1/3 are the end pads, as the footprints have them (LFCG-360+ p4, LFCV-1450+ p1-2, drawings seen) |
| Level | U207 RFC -> L292-L296 and stubs -> U204 -> R209 -> 95.3/71.5/95.3 -> J201 | OK. RF1 is at 0 V DC through R207 + R208, RF2 through R210, as pe43711 p24 asks. Serial mode, powers up at 31.75 dB (p9). Flip-flop total is about 0 dBm (est.), far below every part's limit |
| Detector | R207 220 / R208 49.9 -> C212 -> U203 -> 1 k each to U407 PA2 and U416 AIN3 | OK. adl5904 p9, p20-21 |
| Loopback | Q/Q_N -> 20 ohm, 100 nF -> U712 -> U711 -> J1.5/7 RX0 | OK. RX0 is inverted from both sources alike (RXPOLARITY = 1). Est. 0.3 Vpp differential |

### Clock and reference

| Path | Judgement |
|---|---|
| J101 -> pad -> C101 -> R143 -> C105 -> OSCinP; OSCinM -> C106 -> R144 -> C102 -> GND | Works; finding 5 |
| SQ_P -> C153 -> R149 // C155 -> U105 -> R154 -> S8 | Finding 1. Pinout right (sn65lvds2 p4) |
| Loop filter: CPout, C121 330p, R110 150 + C122 100n, R109 150, C120 2.2n at Vtune | OK. 44-188 kHz and 47-66 deg of phase margin over the charge pump's range (`work/levels.py`, Kvco 45 MHz/V) |
| RFoutB -> C130/C131 -> U104 IN0 (49.9 each to VAC_REF0) -> REFCLK, P2C_CLK, J104 | OK. IN_SEL open = outputs static (lmk1d1204 p17), so both clocks stay off until the firmware acts. P2C centre at VIO/3 |
| Vtune -> R127 -> U108 -> U412 AIN0 | OK. TLV9061 DBV pinout right |

### GNSS, 0 (1 is the same: section 3)

| Path | Judgement |
|---|---|
| J701 -> splitter -> C701 and C755 | OK. -3.05 dB to the lane, -3.09 dB to J703 at 1575 MHz; 19 dB return loss at the antenna (`work/rows.py`, lossless parts) |
| C701 -> SAW -> 8.2n -> LNA, four times, 3 dB pad after the second -> C702 -> U710 D | OK apart from the open item on AO. SAW pins 1 in, 4 out (murata p3). LNA input coil as bga524n6 Fig. 2 |
| U710 Q/Q_N -> 49.9 to +2V5_CML, 100 nF -> U711 C0 -> RX0 | OK |
| Antenna bias: U750 -> R755 -> FB750 -> U752 -> R756 -> L754 -> J701; receiver: J703 -> L755 -> U751 | OK. R753 210 k limits at 110-150 mA (tps2553 p7). U751 is held off by Q750 while the pod's feed is up. ESD103 is +-15 V working (p5). If +5V alone is lost, U751 turns on too; the two feeds then share the load, harmless at about equal voltages |

### Power, control, sensors

| Port | Judgement |
|---|---|
| U404, U405, U406 (TPS7A94) | OK. 3.300, 3.300, 2.505 V. FB_PG above its 0.21 V threshold. tps7a94 p3-7, p34-36 |
| U901 (LP5907-2.8) | OK. 1 uF in and out; EN 2.7 V against 1.2 V (p6) |
| U516, U517 (TPS22975N) | OK. ON is 1.63 V armed against 1.1 V (p4); VBIAS on +5V |
| Heater loops U501, Q501-Q504 | OK. TLV9064 pins right (p8-9). Set points 0.831 A (group 1), 0.553 A (2-4). 1 nF round the amplifier and 220 ohm at the gate keep it stable. Gates shut with a blank, reset or bootloader pMCU: HEAT_ARM is low, so THERM_N is low |
| U407 (STM32G071CBU6) | OK. 48 pins agree with the pinout figure (p40). SPI2, I2C1, I2C2, TIM1 and ADC pins are on the right functions |
| I2C addresses | OK. None alike |
| U410, U411, U412, U413, U416, U417, U505-U515 | OK. Pin tables read: ina3221 p3, ads7128 p4, bme688 p51, tmp117 p4, tmp1075 p4. NTC reading is ratiometric (REFP on the 200 k) |
| U401, U403, U402, U415, U902, U904, U905, U907 | OK. Direction pins right. Outputs to the carrier are off with VIO off |
| U903, U906 (TCA4307) | OK. EN comes from the F9P's 3.3 V; the pin stands 7 V with VCC off (p4). The cable side needs the F9P board's own pull-ups (R912, R913, R919, R920 not fitted) |
| U204 / U102 on one SPI | OK. LE pulled low, CSB pulled to +3V3_PLL |
| J1 | OK. All 40 pins against SYZYGY Table 4 (p12). Hole and pin 1 positions against the drawing on p21: pin 1 is on the lower left seen from above, connector underneath |
| J403, J406, J901, J902 | OK. TC2030 SWD order; Pixhawk TELEM order with TX/RTS as inputs and RX/CTS as outputs |

Decoupling: every IC pin typed as a supply input on a main rail has a capacitor within 2.8 mm (`work/decap.py`). The
LNAs' supplies behind their beads are not in that script.

## 3. Channel B against A, GNSS 1 against GNSS 0 (`work/same.py`, `work/same.txt`)

- **A and B:** 147 pairs, none missing, all values, footprints and part numbers alike. The only differences in wiring
  are the intended ones: J1 lane, ADCLK944 outputs Q0 / Q2, pMCU and ADC pins, the test pick-offs, and **the rows
  sit on mirrored throws** (row A on RF1/RF2 in A and RF2/RF1 in B, and so on). INTERFACES.md lines 380-383 has the
  same table. R132 (clock detector) loads only Q2, R137 (J103) only Q0.
- **GNSS 0 and 1:** 118 pairs, none missing, all alike. The differences are the lane, the clock outputs Q1 / Q3 and
  the injection's source (A or B).

## 4. Net lint (`work/lint.txt`)

- Nets with one fitted connection: three, all at parts not fitted (U101 FILTB, U205 and U305 RFOUT).
- Nets with more than one driver: none, by the netlist's pin types. (PPS_3V3 has one driver, U402, and two readers.)
- Input nets with no driver: none that matter. Each listed one is a supply, or is driven through a passive part.
- Unused pins left open: ADS7128 AIN5-7 and ADDR (address 0x10), ALERT, PG, DRDY, CT, FAULT-type and NC pins, the
  second pairs of the HD3SS3212s, VTR_N of the NB7V52Ms, S17, C2P_CLK and RSVD on J1. All may be open by their sheets
  (LSM6DSO's from memory). Unused gates of U208 and U308 have grounded inputs.
- Pads in the .kicad_pcb against the netlist: no difference.

## 5. Data sheets missing from the folder

B39162B8666L210, LSM6DSO, 74LVC2G17, BLM18KG601SN1D and the other beads, BWSMA-KWE-Z001, BWMMCX-KE, most LQW18 and
LQH2 inductors, the NTCs, the LEDs, the heater and sense resistors.
