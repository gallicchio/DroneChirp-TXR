"""Every part on the board, in one place.

The schematic takes symbols, footprints, values and LCSC codes from here; the library
(gen/library.py) is built from the symbols and footprints named here; the BOM, the CPL and the
checks read it.  A part's LCSC code must name exactly the part described: the release compares
each code's JLCPCB description with `match` (every word must appear) before it writes anything
(CLAUDE_PCB.md section 3).

Fields (after CostasLink-PYNQ-Z2's gen/parts.py):
  sym      symbol in the project library (DroneChirp:...)
  fp       footprint in the project library
  fp_src   where gen/library.py gets the footprint: "stock:<KiCad lib>" or "gen" (gen/footprints.py)
  lcsc     LCSC/JLCPCB code; None for a part JLCPCB does not place (a hole, a test pad)
  mpn      manufacturer part number
  value    what the schematic and silkscreen print
  match    words JLCPCB's description of `lcsc` must contain
  note     why this part (shown in the BOM)
  consign  (optional) the distributor line for a CONSIGNED part, a dict (after CostasLink-PYNQ-Z2's gen/parts.py):
             mpn       the number to buy, where it differs from `mpn` (NB7V52MMNTXG for the NB7V52M)
             digikey   Digi-Key's cut-tape number, read on its own page;  mouser  Mouser's number, where known
             lcsc      the LCSC code JLCPCB files that part under for a consignment (None where it has none)
             dk_unit   Digi-Key's unit price in USD at the break `seen` names
             seen      "Digi-Key <stock> at $<price> (<break>), <where> <date>" (tools/doc_check.py parses the start)
             jlc_unit, jlc_seen   what JLCPCB's shelf asked, for a part it also stocks
           A part with `consign` and lcsc=None is always consigned (consigned()); with an LCSC code as well, JLCPCB's
           shelf comes first and the consignment is the fallback when the shelf is short on the day (fallback()).
           The release must list consigned() parts as consigned lines (mfg/make_release.py does not yet read this
           field: rev A had no consigned part).

Stock was read 2026-11-22 10:04-10:50 PST (docs/research/JLC_PARTS_SURVEY.md, tools/jlc_cache.json).
The output filter's fifteen parts are not typed here: sim/filters.py chooses them and writes
build/filter_design.json, and filter_parts() reads that.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from board_info import LIB, FILTER

STOCK = "stock:"


def P(sym, fp, fp_src, lcsc, mpn, value, match, note="", consign=None):
    d = dict(sym=LIB + ":" + sym, fp=LIB + ":" + fp, fp_src=fp_src, lcsc=lcsc, mpn=mpn,
             value=value, match=match, note=note)
    if consign:
        d["consign"] = consign
    return d


QFN = STOCK + "Package_DFN_QFN"
SON = STOCK + "Package_SON"
SO = STOCK + "Package_SO"
SOT = STOCK + "Package_TO_SOT_SMD"

PARTS = {
    # --- the signal: clock, retiming, output chain ---------------------------------------------------------
    "LMX2572": P("LMX2572", "Texas_RHA0040B_VQFN-40-1EP_6x6mm_P0.5mm_EP4.15x4.15mm", QFN, "C2665711", "LMX2572RHAR", "LMX2572",
                 ["LMX2572RHAR"], "PLL with VCO, 3.2-6.4 GHz: 3.75 GHz for the flip-flops, 117.1875 MHz (SYSREF mode, 5 ps delay steps) for the GTP"),
    "ADCLK944": P("ADCLK944", "QFN-16-1EP_3x3mm_P0.5mm_EP1.675x1.675mm", QFN, "C514318", "ADCLK944BCPZ-R7", "ADCLK944",
                  ["ADCLK944BCPZ-R7"], "1:4 LVPECL clock fanout to 7 GHz, 50 fs added jitter: the 3.75 GHz clock to both flip-flops and a monitor"),
    "NB7V52M": P("NB7V52M", "QFN-16-1EP_3x3mm_P0.5mm_EP1.675x1.675mm", QFN, None, "NB7V52MMNTXG", "NB7V52M",
                 [], "10 GHz CML D flip-flop, 0.2 ps added jitter.  Rev B: 4 a board, 2 retiming the transmit lanes and 2 "
                 "sampling the GNSS front ends.  Consigned: NB7V52MMNTXG from Digi-Key (983 in stock, $16.84 at 10); JLCPCB's "
                 "shelf had only 24 of the NB7V52MMNHTBG (C603398, $26.15) on 2026-11-23 and no other stocked flip-flop is fast enough",
                 consign=dict(mpn="NB7V52MMNTXG", digikey="488-NB7V52MMNTXGCT-ND", mouser=None, lcsc=None, dk_unit=16.835,
                              seen="Digi-Key 983 at $16.835 (10-24; $21.06 for 1-9), its product page 2026-11-23",
                              jlc_unit=26.154, jlc_seen="JLCPCB 24 of NB7V52MMNHTBG (C603398) at $26.154 (10+), its parts API 2026-11-23")),
    "LTC6957_2": P("LTC6957-2", "MSOP-12_3x4.039mm_P0.65mm", SO, "C689886", "LTC6957IMS-2#TRPBF", "LTC6957-2",
                   ["LTC6957IMS-2"], "low-jitter clock squarer, sine or square in, LVDS out: the GPSDO's reference into the PLL"),
    "LMK1D1204": P("LMK1D1204", "VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm", QFN, "C2985730", "LMK1D1204RGTR", "LMK1D1204",
                   ["LMK1D1204RGTR"], "1:4 LVDS buffer with an enable: the GTP's reference clock and the fabric's clock, held off until VIO is good"),
    "ETC1-1-13": P("ETC1-1-13", "Balun_MACOM_ETC1-1-13", "gen", "C2834808", "ETC1-1-13TR", "ETC1-1-13",
                   ["ETC1-1-13TR"], "1:1 transmission-line balun 4.5-3000 MHz, 0.32 dB below 1 GHz: each flip-flop's pair to one 50 ohm line"),
    "LTC5582": P("LTC5582", "DFN-10-1EP_3x3mm_P0.5mm_EP1.65x2.38mm", QFN, "C688692", "LTC5582IDD#TRPBF", "LTC5582",
                 ["LTC5582IDD"], "RMS power detector 40 MHz-10 GHz, +-0.5 dB over temperature: each channel's level, logged by the pMCU"),
    "PE43711": P("PE43711", "QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm", QFN, "C470929", "PE43711B-Z", "PE43711",
                 ["PE43711B-Z"], "digital step attenuator 9 kHz-6 GHz, 0-31.75 dB in 0.25 dB steps, serial mode; maximum attenuation at power-up"),
    "PGA-103": P("Amp_SOT89", "SOT-89-3", SOT, "C3008207", "PGA-103+", "PGA-103+ (DNP)",
                 ["PGA-103+"], "optional output amplifier, 50 MHz-4 GHz, 18 dB: fitted only for far-field flights (a 0 ohm bypasses it)"),
    "QTH020": P("SYZYGY_TXR2", "Samtec_QTH-020-01-F-D-DP-A", "gen", "C3654517", "QTH-020-01-F-D-DP-A-K-TR", "SYZYGY TXR-2",
                ["QTH-020-01-F-D-DP-A"], "SYZYGY transceiver pod connector (Samtec, 0.5 mm, differential-pair spacing), 5 mm mated height"),
    # --- power ----------------------------------------------------------------------------------------------------
    "TPS7A94": P("TPS7A94", "Texas_DSC0010J", SON, "C5220127", "TPS7A9401DSCR", "TPS7A9401",
                 ["TPS7A9401DSCR"], "1 A LDO, 0.46 uV rms noise: the PLL's, the RF chips' and the CML parts' rails (one part number for all three)"),
    "PTC2A": P("Polyfuse", "Fuse_1206_3216Metric", STOCK + "Fuse", "C135342", "ASMD1206-200", "2A PTC",
               ["ASMD1206-200"], "resettable fuse, holds 2 A, trips at 3.5 A (15-80 mohm): the 5 V from the Brain-1 (2 A a pin) "
               "before the heaters and LDOs.  Rev B: was the ASMD1206-150 (holds 1.5 A), under rev B's 1.78 A with the heaters "
               "at their 7.2 W cap (sim/budget.py)"),
    "FB600": P("Ferrite_Bead", "L_0603_1608Metric", STOCK + "Inductor_SMD", "C85833", "BLM18KG601SN1D", "600R@100MHz",
               ["BLM18KG601SN1D"], "ferrite bead, 1.3 A: the SYZYGY 3.3 V into the pod's digital rail"),
    # --- pMCU and logic ---------------------------------------------------------------------------------------------
    "STM32G071": P("STM32G071CBUx", "QFN-48-1EP_7x7mm_P0.5mm_EP5.6x5.6mm", QFN, "C529343", "STM32G071CBU6", "STM32G071CBU6",
                   ["STM32G071CBU6"], "Cortex-M0+ pMCU: SYZYGY DNA on I2C, the PLL and attenuators on SPI, three heater loops, every rail and detector on its ADC"),
    "TMP117": P("TMP117", "TMP117_WSON-6_2x2mm_P0.65mm_NoEP", "gen", "C699536", "TMP117AIDRVR", "TMP117",
                ["TMP117AIDRVR"], "+-0.1 C digital thermometer: three heater loops' sensors and one at the PLL"),
    "TLV9064": P("TLV9064", "TSSOP-14_4.4x5mm_P0.65mm", SO, "C779410", "TLV9064IPWR", "TLV9064",
                 ["TLV9064IPWR"], "quad rail-to-rail op amp on 5 V: the three heater current loops"),
    "BCP56": P("BCP56", "SOT-223-3_TabPin2", SOT, "C41375109", "BCP56-16", "BCP56-16",
               ["BCP56-16"], "NPN 1 A, 1.33 W, SOT-223: each heater group's linear pass transistor (its heat lands in the zone too)"),
    "LVC1G08": P("74LVC1G08", "SOT-353_SC-70-5", SOT, "C7832", "SN74LVC1G08DCKR", "74LVC1G08",
                 ["SN74LVC1G08DCKR"], "AND of TX_EN (the FPGA) and the pMCU's enable, into the flip-flop's R-bar: with either low the flip-flop is held reset, its output silent"),
    "LVC1T45": P("74LVC1T45", "SOT-363_SC-70-6", SOT, "C9382", "SN74LVC1T45DCKR", "74LVC1T45",
                 ["SN74LVC1T45DCKR"], "level translator between VIO (1.65-5.5 V) and the pod's 3.3 V; outputs high-impedance with either supply off"),
    "LVC1G17": P("74LVC1G17", "SOT-353_SC-70-5", SOT, "C19829631", "SN74LVC1G17DCKR", "74LVC1G17",
                 ["SN74LVC1G17DCKR"], "Schmitt buffer on PPS IN"),
    "LED_R": P("LED", "LED_0603_1608Metric", STOCK + "LED_SMD", "C2286", "KT-0603R", "LED", ["KT-0603R"], "status LED (Basic)"),
    # --- connectors and holes ---------------------------------------------------------------------------------------
    "SMA": P("Conn_Coaxial", "SMA_BWSMA-KWE-Z001", "gen", "C496551", "BWSMA-KWE-Z001", "SMA",
             ["BWSMA-KWE-Z001"], "edge SMA jack (CostasLink's part: its launch was field-solved and its CPL rotation read in JLCPCB's viewer)"),
    "MMCXS": P("Conn_Coaxial", "MMCX_Samtec_MMCX-J-P-H-ST-SM1_Vertical", "gen", "C3174373", "MMCX-J-P-H-ST-SM1", "MMCX",
               ["MMCX-J-P-H-ST-SM1"], "vertical SMT MMCX, 50 ohm, 6 GHz: the five test points in the clock section and "
               "the GNSS strip (J102-J104, J702, J802) where a through-hole MMCX, needing both sides, displaced the parts "
               "round it (Prompt 45).  JLCPCB had 56 (2026-11-25); the same jack on tape, MMCX-J-P-H-ST-SM1-K-TR, is "
               "C5674247 (22): LCSC_ALT"),
    "MMCX": P("Conn_Coaxial", "MMCX_BWMMCX-KE_Vertical", "gen", "C5137198", "BWMMCX-KE", "MMCX",
              ["BWMMCX-KE"], "monitor jack, 500 matings (CLAUDE_PCB.md section 9: every test point a jack, unpopulated in production)"),
    "ESD": P("D_TVS", "D_0402_1005Metric", STOCK + "Diode_SMD", "C19626254", "PESD0402V05", "ESD 0.05pF",
             ["PESD0402V05"], "0.05 pF bidirectional ESD diode at each SMA jack"),
    "TAGCONNECT": P("Conn_02x03_Odd_Even", "Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical", STOCK + "Connector", None, "",
                    "SWD", [], "Tag-Connect TC2030 pads for the pMCU's SWD: copper only, nothing fitted"),
    "HOLE": P("MountingHole_Pad", "MountingHole_3.2mm_M3_Pad_Via", STOCK + "MountingHole", None, "", "M3", [],
              "mounting hole, plated and grounded (the SYZYGY template's are): not a part"),
    "PE4259": P("PE4259", "SOT-363_SC-70-6", SOT, "C470892", "PE4259-63", "PE4259", ["PE4259"],
                "SPDT RF switch, 10 MHz-3 GHz: selects each channel's high-band or low-band filter"),
    "PE4259R": P("PE4259_R", "SOT-363_SC-70-6", SOT, "C470892", "PE4259-63", "PE4259", ["PE4259"],
                 "SPDT RF switch (drawn RF2 on top): its high band on RF2, controlled by BAND-bar"),
    "LVC2G14": P("74LVC2G14", "SOT-363_SC-70-6", SOT, "C37361", "SN74LVC2G14DCKR", "74LVC2G14", ["SN74LVC2G14DCKR"],
                 "dual Schmitt inverter on +2V5_CML: each channel's band select, BAND and BAND-bar at 2.5 V for its PE4259 pair"),
    "ADRF5040": P("ADRF5040", "QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm", QFN, "C481900", "ADRF5040BCPZ-R7", "ADRF5040", ["ADRF5040"],
                  "SP4T band switch, 9 kHz-12 GHz, nonreflective: the incoming switch of each channel's filter bank"),
    "ADRF5040R": P("ADRF5040_R", "QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm", QFN, "C481900", "ADRF5040BCPZ-R7", "ADRF5040", ["ADRF5040"],
                   "SP4T band switch (drawn RF1-RF4): the outgoing switch, which takes the inverse code"),
    "LM2776": P("LM2776", "SOT-23-6", SOT, "C69527", "LM2776DBVR", "LM2776", ["LM2776DBVR"],
                "-3.3 V for the band switches' VSS (inverting charge pump, 2 MHz)"),
    "INA3221": P("INA3221", "Texas_RGV0016A_VQFN-16-1EP_4x4mm_P0.65mm_EP2.1x2.1mm", QFN, "C181255", "INA3221AIRGVR", "INA3221",
                 ["INA3221AIRGVR"], "rail telemetry: three channels of shunt current and bus voltage on the sensors' I2C bus"),
    "TMP1075": P("TMP1075", "VSSOP-8_3x3mm_P0.65mm", STOCK + "Package_SO", "C2864807", "TMP1075DGKR", "TMP1075", ["TMP1075DGKR"],
                 "temperature telemetry (+-1 C max, 0.0625 C steps): the cold end, each filter bank, the far end"),
    "TP": P("TestPoint", "TestPoint_Pad_D1.5mm", STOCK + "TestPoint", None, "", "TP", [], "a test pad: not a part"),
    "TP1": P("TestPoint", "TestPoint_Pad_D1.0mm", STOCK + "TestPoint", None, "", "TP", [], "a 1 mm test pad: not a part"),
    "HOLE_M2": P("MountingHole_Pad", "MountingHole_2.2mm_M2_Pad_Via", STOCK + "MountingHole", None, "", "M2", [],
                  "mounting hole, plated and grounded: not a part"),
    "PWR_FLAG": dict(sym=LIB + ":PWR_FLAG", fp="", fp_src=None, lcsc=None, mpn="", value="PWR_FLAG", match=[], note=""),
    # --- rev B (2026-11-23; docs/research/REVB_PARTS.md) -----------------------------------------------------------------
    "PE42540": P("PE42540", "pSemi_LGA-32_5x5mm_P0.5mm_EP3.08x3.08mm", "gen", None, "PE42540G-Z", "PE42540", [],
                 "SP4T band switch, 10 Hz-8 GHz, absorptive, no negative supply (VSS_EXT grounded): replaces the ADRF5040, 4 a board.  "
                 "+0.0010-0.0012 dB/C against the ADRF5040's +0.0017-0.0025 (sim/consigned_parts).  Consigned (JLCPCB C17553633: 0)",
                 consign=dict(digikey="1046-1167-1-ND", mouser=None, lcsc="C17553633", dk_unit=11.951,
                              seen="Digi-Key 310 at $11.951 (10-; $15.12 for 1-9), its search page 2026-11-23")),
    "ADL5904": P("ADL5904", "LFCSP-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm", STOCK + "Package_CSP", None, "ADL5904ACPZN-R7", "ADL5904", [],
                 "RMS detector DC-6 GHz, specified from 10 MHz, -30 to +15 dBm, 36.5 mV/dB: replaces the LTC5582; 4 a board since "
                 "round seven (the outputs, the reference, the bit clock).  "
                 "Consigned (JLCPCB C206813: 2)",
                 consign=dict(digikey="505-ADL5904ACPZN-R7CT-ND", mouser=None, lcsc="C206813", dk_unit=6.58, dk_from=10,
                              seen="Digi-Key 25,049 at $6.58 (10-; $8.49 for 1-9), its search page 2026-12-24")),
    "LTC6957_1": P("LTC6957-1", "MSOP-12_3x4.039mm_P0.65mm", SO, "C689884", "LTC6957IMS-1#TRPBF", "LTC6957-1", ["LTC6957IMS-1"],
                   "clock squarer with LVPECL outputs, 0.10-0.15 ps/C (the -2: up to 1.8): replaces the LTC6957-2, same pins.  OUT1+ "
                   "and OUT1- each need 150 ohm to GND; 100 nF in each leg; 100 ohm across OSCinP/M.  Discontinued: JLCPCB's 54 are the last"),
    "LFCG-360+": P("Filter2", "MiniCircuits_GE0805C_PL-429", "gen", "C29788849", "LFCG-360+", "LFCG-360+", ["LFCG-360+"],
                   "Mini-Circuits LTCC low-pass DC-360 MHz (3 dB 500 MHz): throw A's stop band (chain A-1), 2 a board.  JLCPCB had 28"),
    "LFCG-1200+": P("Filter2", "MiniCircuits_GE0805C_PL-429", "gen", "C2683448", "LFCG-1200+", "LFCG-1200+", ["LFCG-1200+"],
                    "Mini-Circuits LTCC low-pass DC-1200 MHz (3 dB 1470 MHz): throw B's stop band (chain B-1), 2 a board"),
    "LFCG-1800+": P("Filter2", "MiniCircuits_GE0805C_PL-429", "gen", "C4989717", "LFCG-1800+", "LFCG-1800+", ["LFCG-1800+"],
                    "Mini-Circuits LTCC low-pass DC-1800 MHz (3 dB 2030 MHz): throws C and D (chains C-7, D-6), 4 a board.  JLCPCB had 50"),
    "LFCV-1450+": P("Filter2", "MiniCircuits_JV1210C_PL-307", "gen", None, "LFCV-1450+", "LFCV-1450+", ["LFCV-1450+"],
                    "Mini-Circuits LTCC low-pass DC-1450 MHz (3 dB 1500 MHz; 30 dB at 1650, 59 at 2000, 21 at 3000): row D's top "
                    "edge for CHORD (chain D-6), 2 a board.  Consigned (JLCPCB C4989879: 0)",
                    consign=dict(digikey="3157-LFCV-1450+CT-ND", mouser=None, lcsc="C4989879", dk_unit=7.81,
                                 seen="Digi-Key 4,902 at $7.81 (1; $7.49 at 50), its search page 2026-12-24.  Mini-Circuits direct about $6.25")),
    "N016MD9S": P("Filter2", "Knowles_DLI_N016MD9S_6.35x6.35mm", "gen", None, "N016MD9S", "N016MD9S", [],
                  "Knowles DLI ceramic notch at 1575 MHz (20 dB at 1570-1580): the GNSS stop in throws C and D, 3 a channel.  "
                  "Consigned; Digi-Key lists it at $170.48 (break 10, bulk, 16 weeks, none stocked)",
                  consign=dict(digikey="1761-N016MD9S-ND", mouser=None, lcsc=None, dk_unit=170.478,
                               seen="Digi-Key 0 at $170.478 (10; 16 weeks), its product page 2026-11-23")),
    "NOTCH_L2": P("Filter2", "Knowles_DLI_N012ME9S_8.89x7.62mm", "gen", None, "N012ME9S", "N012ME9S", [],
                  "NOT FITTED in rev B (the pattern's L2 notch protects the F9P).  Knowles DLI ceramic notch at 1227 MHz, 20 dB only "
                  "at 1222-1233 MHz, 8.89 x 7.62 mm; Digi-Key 1761-N012ME9S-ND $170.48 (10), 16 weeks"),
    "NOTCH_L5": P("Filter2", "Knowles_DLI_N016MD9S_6.35x6.35mm", "gen", None, "", "L5 notch", [],
                  "NOT FITTED in rev B.  No catalogue SMD L5 notch with data exists: custom order: Knowles DLI notch at 1176 MHz "
                  "(placeholder on the N016MD9S footprint; a lower-frequency part is likely larger)"),
    "B8666": P("B8666", "RF360_SMD1713-10P_1.7x1.3mm", "gen", None, "B39162B8666L210", "B8666", [],
               "RF360 SAW extractor, ANT to CELL with GNSS terminated in 49.9 ohm: the GNSS stop's absorptive half in throw C, "
               "2 a channel.  Consigned (JLCPCB C3283682: 0)",
               consign=dict(digikey="B39162B8666L210CT-ND", mouser=None, lcsc="C3283682", dk_unit=1.742,
                            seen="Digi-Key 108 at $1.742 (10-; $2.14 for 1-9), its search page 2026-12-24")),
    "SAFFB1G56AC0F0A": P("SAFFB1G56AC0F0A", "Murata_SAW_1109-5_1.1x0.9mm", "gen", "C910729", "SAFFB1G56AC0F0AR1X", "SAFFB1G56AC0F0A",
                         ["SAFFB1G56AC0F0AR1X"], "GNSS L1 SAW (1559-1606 MHz, 45-55 dB out of band): 4 a lane, 8 a board"),
    "BGA524N6": P("BGA524N6", "Infineon_PG-TSNP-6-10_0.7x1.1mm_0.7x1.1mm_P0.4mm", STOCK + "Package_LGA", "C6752883", "BGA524N6E6329XTSA1",
                  "BGA524N6", ["BGA524N6E6329XTSA1"], "GNSS LNA, 19.6 dB, 0.55 dB NF, 2.6 mA at 2.8 V, PON enable: 4 a lane, 8 a board.  "
                  "Second source MAX2659ELT+T (C28043): another footprint, not drawn"),
    "LP5907-2.8": P("LP5907MFX-2.8", "SOT-23-5", SOT, "C186700", "LP5907MFX-2.8/NOPB", "LP5907-2.8", ["LP5907MFX-2.8"],
                    "2.8 V LDO, 250 mA, 6.5 uV rms, +-2 %: +2V8_GNSS for the eight LNAs from +3V3"),
    "HD3SS3212": P("HD3SS3212", "Texas_RKS0020A_VQFN-20-1EP_2.5x4.5mm_P0.5mm_EP1x3mm", "gen", "C544517", "HD3SS3212IRKSR", "HD3SS3212",
                   ["HD3SS3212IRKSR"], "2:1 two-channel differential mux, 8 GHz, -40 to +85 C: RX0/RX1 from the loopback taps (B, SEL low) "
                   "or the GNSS samplers (C, SEL high)"),
    "SHIELD_GNSS": P("ShieldFrame", "Harwin_S03-15100300_Ring0.6mm", "gen", None, "S03-15100300R", "S03-15100300", [],
                     "Harwin shield can 15 x 10 x 3 mm (0.15 mm nickel silver), one a compartment, 4 a board: clipped by hand onto "
                     "six SHIELD_CLIPs after assembly, no solder.  Digi-Key 952-S03-15100300RCT-ND (102,690, $1.03 at 10, 2026-11-23)"),
    "SHIELD_CLIP": P("ShieldClip", "Harwin_S0911-46R", "gen", "C3308714", "S0911-46R", "S0911-46R", ["S0911-46R"],
                     # (2026-12-24) JLCPCB has 45 and two boards take 48: sent in with the other consigned parts
                     consign=dict(digikey="952-4312-1-ND", mouser=None, lcsc="C3308714", dk_unit=0.402,
                                  seen="Digi-Key 59,165 at $0.402 (25; $0.368 at 100), its product page 2026-12-24"), note=
                     "Harwin SMT shield clip for 0.15-0.20 mm walls: six per S03-15100300 can (gen/footprints.SHIELD['clips']), "
                     "24 a board.  JLCPCB had 328"),
    "UFL": P("UFL", "U.FL_Hirose_U.FL-R-SMT-1_Vertical", STOCK + "Connector_Coaxial", "C88374", "U.FL-R-SMT-1(80)", "U.FL",
             ["U.FL-R-SMT-1(80)"], "Hirose U.FL (IPEX MHF1) receptacle, 6 GHz: the GNSS inputs"),
    "GH6": P("GH6", "JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal", STOCK + "Connector_JST", "C133065", "SM06B-GHS-TB(LF)(SN)",
             "GH-6", ["SM06B-GHS-TB"], "JST GH 6-pin side-entry header: the Cube Orange's TELEM port, Pixhawk connector "
             "standard (round seven, docs/TELEMETRY.md item 13)"),
    "GH6Q": P("GH6Q", "JST_GH_SM06B-GHS-TB_1x06-1MP_P1.25mm_Horizontal", STOCK + "Connector_JST", "C133065",
              "SM06B-GHS-TB(LF)(SN)", "GH-6", ["SM06B-GHS-TB"], "JST GH 6-pin side-entry header, one a ZED-F9P: its Qwiic "
              "port's 3.3 V (sense), SDA, SCL, GND, its TIMEPULSE, GND (round seven, docs/research/STORAGE_AND_F9P_LINK.md 3)"),
    "TCA4307": P("TCA4307", "VSSOP-8_3x3mm_P0.65mm", SO, "C880333", "TCA4307DGKR", "TCA4307", ["TCA4307DGKR"],
                 "hot-swap I2C buffer with stuck-bus recovery, 2.3-5.5 V: one a ZED-F9P's Qwiic bus, VCC at VIO "
                 "(3.3 V by the DNA), enabled by the cable's 3.3 V (round seven)"),
    "LVC2G17": P("74LVC2G17", "SOT-363_SC-70-6", SOT, "C50714", "SN74LVC2G17DCKR", "74LVC2G17", ["SN74LVC2G17DCKR"],
                 "dual Schmitt buffer, 5 V tolerant inputs, outputs high impedance with VCC off: the UART lines at VIO"),
    "GH2": P("GH2", "JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal", STOCK + "Connector_JST", "C189893", "SM02B-GHS-TB(LF)(SN)", "GH-2",
             ["SM02B-GHS-TB"], "JST GH 2-pin side-entry header, latching: the ZED-F9P's TIMEPULSE (PPS) input.  JLCPCB had 628; the "
             "top-entry BM02B-GHS-TBT (C161690, 44,302) is the alternative"),
    # --- round seven (2026-11-25, docs/TELEMETRY.md, the P column): telemetry and test access --------------------------
    # (2026-11-27) the ADS7128 in the TLA2528's place: JLCPCB had 1 TLA2528IRTER (C2866175) against 4.  The same TI RTE
    # package and footprint (the copper is unchanged), the same pins but 12 (ALERT, open) and the same address table.
    "ADS7128": P("ADS7128", "WQFN-16-1EP_3x3mm_P0.5mm_EP1.75x1.75mm", QFN, "C2867992", "ADS7128IRTER", "ADS7128",
                 ["ADS7128IRTER"], "8-channel 12-bit I2C ADC on the sensors' bus at 0x10 (ADDR open): Vtune, the reference's "
                 "and the bit clock's levels, two spares (docs/INTERFACES.md).  DroneChirp-ECP5's U1407; JLCPCB's cached "
                 "listing had 714 (DroneChirp-ECP5 tools/jlc_cache.json): confirm in a JLC cart before ordering"),
    "BME688": P("BME680", "Bosch_LGA-8_3x3mm_P0.8mm_ClockwisePinNumbering", STOCK + "Package_LGA", "C3664478", "BME688", "BME688",
                ["BME688"], "pressure, humidity, temperature (and gas, unused) at 0x76 (SDO low), I2C (CSB high): the BME680's "
                "pins and package; JLCPCB had 3 BME280s and 3,929 of these"),
    "LSM6DSO": P("LSM6DS3", "LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y", STOCK + "Package_LGA", "C2655100", "LSM6DSOTR", "LSM6DSO",
                 ["LSM6DSOTR"], "6-axis IMU at 0x6A (SA0 low), I2C (CS high): the LSM6DS3's pins (its pins 10, 11 are the "
                 "LSM6DSO's auxiliary SPI, unused)"),
    "SN65LVDS2": P("SN65LVDS2DBV", "SOT-23-5", SOT, "C38204", "SN65LVDS2DBVR", "SN65LVDS2", ["SN65LVDS2DBVR"],
                   "LVDS line receiver, 400 Mb/s, at VIO: the LTC6957-1's OUT2 (LVPECL, common mode about 2 V, inside its "
                   "0.05-2.35 V input range) to LVCMOS on SYZYGY S4, REF_MON"),
    "TLV9061": P("TLV9061xDBV", "SOT-23-5", SOT, "C398358", "TLV9061IDBVR", "TLV9061", ["TLV9061IDBVR"],
                 "rail-to-rail CMOS op-amp, 0.5 pA bias: the PLL's Vtune buffer, unity gain behind 100 k"),
    # --- inductors that are not the filter's ----------------------------------------------------------------------
    "L330N": P("L", "L_0603_1608Metric", STOCK + "Inductor_SMD", "C162651", "LQW18ANR33G00D", "330nH", ["LQW18ANR33G"],
               "flip-flop output feed, stage 2 (sim/bias_lb.py): with 680 ohm across it"),
    "L10U": P("L", "L_Murata_LQH2MCNxxxx02_2.0x1.6mm", STOCK + "Inductor_SMD", "C91613", "LQH2MCN100K02L", "10uH", ["LQH2MCN100K02"],
              "flip-flop output feed, stage 3 (sim/bias_lb.py): with 680 ohm across it, to +2V5_CML"),
    "L100N": P("L", "L_0603_1608Metric", STOCK + "Inductor_SMD", "C98088", "LQW18ANR10G00D", "100nH",
               ["LQW18ANR10G00D"], "each flip-flop output's DC path to VCC: 188 ohm at 300 MHz, a few tenths of a pF above its self-resonance"),
}

def consigned():
    """Parts whose only source is a consignment: a `consign` entry and no LCSC code."""
    return {k: p for k, p in PARTS.items() if p.get("consign") and not p.get("lcsc")}


def fallback():
    """Parts bought from JLCPCB's shelf that have a distributor consignment to fall back on when the shelf is short."""
    return {k: p for k, p in PARTS.items() if p.get("consign") and p.get("lcsc")}


def stub_parts():
    """The printed open stubs after each channel's filter (sim/filters.STUB_F): copper, not parts.  Each is a
    one-pad footprint whose pad is the stub (gen/footprints.stub), so the stub is part of the line's net."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("filters_cfg", os.path.join(os.path.dirname(FILTER), "..", "sim", "filters.py"))
    out = {}
    try:
        import sys as _s
        _s.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sim"))
        import filters as FL
        for f in FL.STUB_F:
            name = "Stub_%.1fGHz" % (f / 1e9)
            out["STUB %.1f" % (f / 1e9)] = dict(sym=LIB + ":Stub", fp=LIB + ":" + name, fp_src="gen", lcsc=None, mpn="", value="%.1f GHz" % (f / 1e9),
                                               match=[], note="open stub, %.2f mm of 50 ohm line: copper, not a part" % (FL.stub_len(f) * 1e3))
    except Exception as e:                                   # the filter study needs numpy/scipy; without them, no stubs
        raise SystemExit("parts.py: cannot read sim/filters.py's stubs: %s" % e)
    return out


# Passives that no calculation chooses (decoupling, pull-ups) and the ones sim/budget.py chooses; the latter are
# looked up by value in gen/levels.py, which asserts that the budget's number is what is fitted.
RES = {  # value: (LCSC, MPN, footprint, match, note)
    "0": ("C17168", "0402WGF0000TCE", "R_0402_1005Metric", ["0Ω", "0402"], "link (Basic)"),
    "22": ("C25092", "0402WGF220JTCE", "R_0402_1005Metric", ["22Ω", "0402"], "loopback tap (sim/budget.py R_TAP) (Basic)"),
    "33": ("C25105", "0402WGF330JTCE", "R_0402_1005Metric", ["33Ω", "0402"], "the UART buffers' series resistors (Basic)"),
    "68": ("C25131", "0402WGF680JTCE", "R_0402_1005Metric", ["68Ω", "0402"], "TRIG OUT's series resistor: a short draws 3.3 V over 68 ohm and the gate's own, under the 74LVC1G17's 50 mA (2026-11-26; was 33 ohm, 53-73 mA; the ECP5's value) (Extended)"),
    "20": ("C25089", "0402WGF200JTCE", "R_0402_1005Metric", ["20Ω", "0402"], "loopback tap (sim/bias_lb.py: 1.26 x the receiver's minimum at 10 MHz)"),
    "47": ("C25118", "0402WGF470JTCE", "R_0402_1005Metric", ["47Ω", "0402"], "the switches' -3.3 V filter (with 10 uF); the heater loops' BCP56 base resistors (RC2.1: hFE 25's base drive from a TLV9064 on +3V3) (Preferred)"),
    "0.05 SNS": ("C42389461", "HoYH0805-3/4W-50mR-1%", "R_0805_2012Metric", ["50mΩ", "0805"], "rail current shunt: alloy, 1 %, 50 ppm/C, 0.75 W"),
    "0.02 SNS": ("C7420010", "FRM121WFR020TM", "R_1206_3216Metric", ["20mΩ", "1206"], "5 V input current shunt: 1 %, 50 ppm/C, 1 W"),
    "100 TF": ("C705627", "RT0402BRD07100RL", "R_0402_1005Metric", ["100Ω", "0402"], "10 dB pad, shunt arms: thin film, 0.1 %, 25 ppm/C (sim/PARTS_STABILITY.md)"),
    "75 TF": ("C705639", "RT0402BRD0775RL", "R_0402_1005Metric", ["75Ω", "0402"], "10 dB pad, series arm: thin film, 0.1 %, 25 ppm/C"),
    "71.5": ("C2998146", "FRC0402F71R5TS", "R_0402_1005Metric", ["71.5Ω", "0402"],
             "the output's 10 dB pad, series arm (2026-11-26, S2c's output match, with 95.3 TF arms): thick film 1 %, "
             "100 ppm/C (45,376 in stock 2026-11-26; the thin-film ARG02FTC71R5, C284673, had 18)"),
    "470 TF": ("C351698", "PTFR0402B470RN9", "R_0402_1005Metric", ["470Ω", "0402"], "detector tap, series: thin film, 0.1 %, 10 ppm/C"),
    "49.9 TF": ("C490832", "ERA2AEB49R9X", "R_0402_1005Metric", ["49.9Ω", "0402"], "detector tap, termination: thin film, 0.1 %, 25 ppm/C"),
    "680": ("C25130", "0402WGF6800TCE", "R_0402_1005Metric", ["680Ω", "0402"], "damper across each output-feed choke (sim/bias_lb.py)"),
    "49.9": ("C25120", "0402WGF499JTCE", "R_0402_1005Metric", ["49.9Ω", "0402"], "50 ohm terminations (Basic)"),
    "71.5": ("C2998146", "FRC0402F71R5TS", "R_0402_1005Metric", ["71.5Ω", "0402"], "10 dB pad, series arm (sim/budget.py)"),
    "95.3": ("C5154018", "FRC0402F95R3TS", "R_0402_1005Metric", ["95.3Ω", "0402"], "10 dB pad, shunt arms (sim/budget.py)"),
    "470": ("C25117", "0402WGF4700TCE", "R_0402_1005Metric", ["470Ω", "0402"], "detector tap (sim/budget.py R_DET) (Basic)"),
    "37.4": ("C5159685", "FRC0402F37R4TS", "R_0402_1005Metric", ["37.4Ω", "0402"], "REF IN's 6 dB pad, series arm"),
    "100": ("C25076", "0402WGF1000TCE", "R_0402_1005Metric", ["100Ω", "0402"], "LVDS terminations, LVPECL pull-downs (Basic)"),
    "150": ("C25082", "0402WGF1500TCE", "R_0402_1005Metric", ["150Ω", "0402"], "PLL loop filter R2, R3 (sim/pll_loop.py); REF IN's pad shunts; reset drive"),
    "13k": ("C2909319", "FRC0402F1302TS", "R_0402_1005Metric", ["13kΩ", "0402"], "U406's power-good divider, top (sim/ldo_start.py; DroneChirp-ECP5's part)"),
    "1.2k": ("C25862", "0402WGF1201TCE", "R_0402_1005Metric", ["1.2kΩ", "0402"], "the flip-flops' R-bar divider (Preferred)"),
    "1k": ("C11702", "0402WGF1001TCE", "R_0402_1005Metric", ["1kΩ", "0402"], "(Basic)"),
    "2.7k": ("C25885", "0402WGF2701TCE", "R_0402_1005Metric", ["2.7kΩ", "0402"], "flip-flop termination bias divider"),
    "16.9k": ("C25858", "0402WGF1692TCE", "R_0402_1005Metric", ["16.9kΩ", "0402"], "TPS7A94 NR/SS: 150 uA x 16.9 k = 2.535 V"),
    "16.9k TF": ("C852560", "RT0402BRD0716K9L", "R_0402_1005Metric", ["16.9kΩ", "0402"],
                 "TPS7A94 NR/SS, rev B: thin film 0.1 %, 25 ppm/C (TI 8.1.10; sim/consigned_parts row 2)"),
    "17.2k TF": ("C2075320", "TNPW040217K2BEED", "R_0402_1005Metric", ["17.2kΩ", "0402"],
                 "TPS7A94 NR/SS, RC2 (pod power helper, 2026-11-27): thin film 0.1 %, 25 ppm/C: 150 uA x 17.2 k = 2.580 V "
                 "(U406, local sense; SIMULATION_PLAN 5).  Vishay TNPW040217K2BEED (0.1 %, 25 ppm/C, 0402), C2075320: 115 in "
                 "stock at JLCPCB on 2026-12-01 (tools/jlc_api.py, Pod release agent 2); the Yageo RT0402BRD0717K2L first "
                 "named here is not listed there"),
    "22k TF": ("C326601", "RT0402BRD0722KL", "R_0402_1005Metric", ["22kΩ", "0402"],
               "TPS7A94 NR/SS, rev B: thin film 0.1 %, 25 ppm/C: 150 uA x 22 k = 3.30 V"),
    "95.3 TF": ("C284730", "ARG02FTC95R3", "R_0402_1005Metric", ["95.3Ω", "0402"],
                "GNSS 10 dB pi-pad, shunt arms: thin film 1 %, 25 ppm/C (series arm: R 75 TF; 10.29 dB, RL 45 dB); and "
                "since 2026-11-26 the output's 10 dB pad's shunt arms (series arm: R 71.5)"),
    "220 TF": ("C478868", "PTFR0402B220RP9", "R_0402_1005Metric", ["220Ω", "0402"],
               "ADL5904 detector tap, series: thin film 0.1 %, 25 ppm/C (sim/consigned_parts row 5: -18 dBm at the detector)"),
    "82.5 TF": ("C705640", "RT0402BRD0782R5L", "R_0402_1005Metric", ["82.5Ω", "0402"],
                "ADL5904 RFIN shunt (its data sheet's 50 ohm match): thin film 0.1 %"),
    "4.02": ("C270603", "0402WGF402KTCE", "R_0402_1005Metric", ["4.02Ω", "0402"], "ADL5904 DECL: 4.02 ohm in series with 100 nF"),
    "330": ("C25104", "0402WGF3300TCE", "R_0402_1005Metric", ["330Ω", "0402"], "GNSS injection (Basic)"),
    "1.8k": ("C25871", "0402WGF1801TCE", "R_0402_1005Metric", ["1.8kΩ", "0402"], "GNSS injection"),
    "2.2k": ("C25879", "0402WGF2201TCE", "R_0402_1005Metric", ["2.2kΩ", "0402"], "GNSS injection (Basic)"),
    "22k": ("C25768", "0402WGF2202TCE", "R_0402_1005Metric", ["22kΩ", "0402"], "TPS7A94 NR/SS: 150 uA x 22 k = 3.30 V (Basic)"),
    "4.7k": ("C25900", "0402WGF4701TCE", "R_0402_1005Metric", ["4.7kΩ", "0402"], "I2C pull-ups on the sensors' bus (Basic)"),
    "10k": ("C25744", "0402WGF1002TCE", "R_0402_1005Metric", ["10kΩ", "0402"], "pull-ups, dividers, R_GA's 1 % pull-up (Basic)"),
    "20k": ("C25765", "0402WGF2002TCE", "R_0402_1005Metric", ["20kΩ", "0402"], "rail-monitor dividers (Basic)"),
    "100k": ("C25741", "0402WGF1003TCE", "R_0402_1005Metric", ["100kΩ", "0402"], "(Basic)"),
    "1 1206": ("C17928", "1206W4F100KT5E", "R_1206_3216Metric", ["1Ω", "1206"], "heater current sense, 0.16 W at 0.4 A (Basic)"),
    "2 2512": ("C3013321", "FRC2512F2R00TS", "R_2512_6332Metric", ["2Ω", "2512"], "heater element, 1 W, 0.32 W each at 0.4 A"),
}
CAPS = {
    "10pF": ("C32949", "CL05C100JB5NNNC", "C_0402_1005Metric", ["10pF", "0402"], "C0G (Basic)"),
    "100pF": ("C1546", "0402CG101J500NT", "C_0402_1005Metric", ["100pF", "0402"], "C0G RF bypass (Basic)"),
    "33pF": ("C1562", "0402CG330J500NT", "C_0402_1005Metric", ["33pF", "0402"], "C0G: the GNSS L1 DC blocks (Basic)"),
    "0.3pF": ("C76909", "GJM1555C1HR30WB01D", "C_0402_1005Metric", ["0.3pF", "0402"],
              "C0G, Murata GJM high-Q, +-0.05 pF (W): the GNSS injection's shunt"),
    "330pF": ("C107006", "CC0402JRNPO9BN331", "C_0402_1005Metric", ["330pF", "0402", "NP0"], "PLL loop filter C1 (sim/pll_loop.py)"),
    "2.2nF C0G": ("C2987940", "GRM1555C1H222GA01D", "C_0402_1005Metric", ["2.2nF", "0402", "C0G"], "PLL loop filter C3 at Vtune (>= 1.5 nF, LMX2572 8.1.11)"),
    "100nF C0G": ("C170182", "1206N104J500CT", "C_1206_3216Metric", ["100nF", "1206", "NP0"], "PLL loop filter C2 (sim/pll_loop.py)"),
    "470nF": ("C471404", "GRM155R71C474KE01D", "C_0402_1005Metric", ["470nF", "0402"], "LMX2572 VbiasVCO (X7R, its data sheet)"),
    "1nF C0G": ("C237166", "0402N102J500CT", "C_0402_1005Metric", ["1nF", "0402", "NP0"], "RF DC block: C0G, stable"),
    "10nF C0G": ("C22400107", "GRM1555C1H103JE01D", "C_0402_1005Metric", ["10nF", "0402", "C0G"], "RF DC block to 10 MHz: C0G (sim/bias_lb.py)"),
    "10nF": ("C15195", "CL05B103KB5NNNC", "C_0402_1005Metric", ["10nF", "0402"], "(Basic)"),
    "100nF": ("C1525", "CL05B104KO5NNNC", "C_0402_1005Metric", ["100nF", "0402"], "decoupling; transceiver AC coupling (Basic)"),
    "1uF": ("C52923", "CL05A105KA5NQNC", "C_0402_1005Metric", ["1uF", "0402"], "decoupling (Basic)"),
    "1uF X7R": ("C307427", "CL05B105KQ5NQNC", "C_0402_1005Metric", ["1uF", "0402", "X7R"],
                "+2V5_CML beside each NB7V52M (S3's PDN rule, 2026-11-26): X7R for the heated zone (6.3 V on 2.5 V; "
                "Samsung, as S3's model; JLCPCB 260598 in stock 2026-11-26)"),
    "2.2uF": ("C12530", "CL05A225MQ5NSNC", "C_0402_1005Metric", ["2.2uF", "0402"], "(Basic)"),
    "4.7uF": ("C19666", "CL10A475KO8NNNC", "C_0603_1608Metric", ["4.7uF", "0603"], "(Basic)"),
    "10uF": ("C96446", "CL10A106MA8NRNC", "C_0603_1608Metric", ["10uF", "0603"], "LDO in/out, 25 V (Basic)"),
    "22uF": ("C45783", "CL21A226MAQNNNE", "C_0805_2012Metric", ["22uF", "0805"], "5 V input bulk (Basic)"),
}

# inductors that no calculation chooses
IND = {
    "GNSS IN": ("C84404", "LQW15AN8N2G00D", "L_0402_1005Metric", ["LQW15AN8N2G00D"],
                "8.2 nH +-2 %, the BGA524N6's input match (Infineon data sheet Table 6: 8.2 nH 0402 Murata LQW)"),
}

for v, (code, mpn, fp, match, note) in IND.items():
    PARTS["L " + v] = P("L", fp, STOCK + "Inductor_SMD", code, mpn, "8.2nH", match, note)
for v, (code, mpn, fp, match, note) in RES.items():
    PARTS["R " + v] = P("R", fp, STOCK + "Resistor_SMD", code, mpn, v.split()[0], match, note)
for v, (code, mpn, fp, match, note) in CAPS.items():
    PARTS["C " + v] = P("C", fp, STOCK + "Capacitor_SMD", code, mpn, v.split()[0], match, note)
# a part JLCPCB assembles whose LCSC number nobody has confirmed yet (docs/TO_FETCH.md): mfg/make_release.py puts it on
# the BOM as "LCSC PENDING <MPN>" (not with the parts fitted by hand), and mfg/release_blockers.md says why (Pod fix agent 6).
# None now: R418's 17.2 k was the last, and has its code since 2026-12-01 (Pod release agent 2).


# JLCPCB codes swapped for another listing of the same MPN where the fitted one is short (the filters' JSON keep the code
# their fit chose): {code: (code used, why)}.  tools/jlc_api.py, 2026-11-25
LCSC_ALT = {
    # (a code listed for a later order, not swapped now: the SMT MMCX's 56 in stock cover this order's 10 and attrition)
    "C3174373": ("C3174373", "alternative for a later order: C5674247, MMCX-J-P-H-ST-SM1-K-TR (the same Samtec jack on "
                             "tape and reel), 22 in stock 2026-11-25"),
    "C77124": ("C521747", "LQW18AN20NG00D (20 nH, 2 %), JLCPCB's other listing of the same part: 2290 in stock against "
                          "C77124's 97 (232 needed for 5 boards' L2106/L3106 at its minimum order)"),
}


# (2026-12-24) What the ORDER takes in place of the netlist's part: {the netlist's MPN: (JLCPCB code, MPN ordered, why)}.
# The schematic, the netlist and the board are RC3's as frozen; mfg/make_release.py, mfg/cost_estimate.py and
# mfg/fab_notes.py write these on the BOM instead, and the release notes list them.  Same pads, same function, checked
# against the data sheet (and, for a filter part, sim/as_laid_rows.py).  The next netlist revision takes them into PARTS.
BOM_SWAP = {
    "NB7V52MMNTXG": ("C603398", "NB7V52MMNHTBG", "the same chip in the same QFN-16 on a reel of 100 instead of 3000 (the data "
                     "sheet's ordering table): on JLCPCB's shelf, so not consigned"),
    "PE42540G-Z": ("C17553633", "PE42540G-Z", "the same part: on JLCPCB's shelf again, so not consigned"),
    "GRM1555C1H821GA01D": ("C913510", "GRM1555C1H821FA01D", "the same Murata 820 pF C0G 50 V 0402 at 1 % instead of 2 %"),
    "GJM1555C1H4R6WB01D": ("C1855288", "CQ0402BRNPO9BN4R6", "4.6 pF NP0 50 V 0402, YAGEO's high-Q CQ series, +-0.1 pF "
                           "instead of +-0.05 (row C's C5; its neighbours are +-0.1 already)"),
    "RT0402BRD0775RL": ("C705653", "RT0402BRE0775RL", "the same YAGEO thin film 75 ohm 0.1 % 0402 at 50 ppm/C instead of 25"),
    # (2026-12-24, evening) two lines (and the TCA4307, below) that JLCPCB's shelf count said were there and others' orders have
    # taken (canPresaleNumber -970, -4124; -382; tools/jlc_api.free_stock): the stand-ins' data sheets read that evening
    "RT0402BRD0716K9L": ("C2693057", "PTFR0402B16K9N9", "RESI thin film 16.9 kohm 0.1 % 0402 at 10 ppm/C instead of 25 (the "
                         "series of the 470 and 220 ohm beside the detectors); 60 mW, and these carry under 1"),
    "RT0402BRD0722KL": ("C478869", "PTFR0402B22K0P9", "RESI thin film 22 kohm 0.1 % 0402 at 25 ppm/C, the same series; 60 mW, "
                        "and these carry 0.5"),
}
_TCA9511A = ("C1855780", "TCA9511ADGKR", "TCA9511A", "TI's hot-swap I2C buffer without a stuck-bus recovery, in place of the "
             "TCA4307, of which JLCPCB has sold more than it has: the same VSSOP-8, pins, 2.3-5.5 V, enable and undervoltage "
             "levels, 1 V precharge, 60 mV offset and 400 kHz; if an F9P holds SDA low, the carrier's I2C master clocks SCL "
             "nine times or the F9P is power-cycled")
# The same by reference, where one value changes and its neighbours of the same part do not: {ref: (JLCPCB code, MPN, value, why)}
BOM_SWAP_REF = {
    "R153": ("C25744", "0402WGF1002TCE", "10k", "10 k in place of 1 k: U105's own input current (1.2-20 uA out of each pin, "
             "sn65lvds2 6.6) through R150's 10 k and R153's 1 k set A 66 mV above B (104 mV at worst), against a swing at A of "
             "+-187 mV from the LBE-1421 or +-143 mV at +6 dBm and a guaranteed threshold of -100 mV; with two 10 k the offset "
             "is within +-20 mV (REF_MON, the reference's counter)"),
    "U903": _TCA9511A, "U906": _TCA9511A,
    "FB401": ("C88980", "BLM18KG221SN1D", "220R@100MHz", "0.05 ohm in place of BLM18KG601SN1D's 0.15 (both at most): at the 0.83 A "
              "that +3V3 may draw, a carrier at SYZYGY's 3.135 V left the PE42540s 2.97 V of their 3.0; now 3.05.  The same series and "
              "land; 220 ohm at 100 MHz in front of 40 uF and U406 is enough"),
}
# What is done about a line of the BOM that JLCPCB is short of and that is not consigned (mfg/stock_check.py; a short line
# with no entry stops the release): {JLCPCB code: what}
STOCK_PLAN = {
}


def filter_parts(path=FILTER, prefix="FILT", what="high-band filter %s (sim/filters.py)"):
    """A filter's parts as its script fitted them: keys "FILT C1" ... "FILT C12" from build/filter_design.json (the
    high band), "LBF ..." from build/filter_lb_design.json (the low band, sim/filters_lb.py).  Values print as the
    stocked value; tolerance letters as Murata's.  An element may name its package ("0603"); the default is 0402."""
    d = json.load(open(path))
    out = {}
    for e in d["fitted"]:
        kind = e["name"][0]
        unit = 1e9 if kind == "L" else 1e12
        v = e["value"] * unit
        val = ("%gnH" % round(v, 2) if v < 1000 else "%guH" % round(v / 1000, 3)) if kind == "L" else \
              ("%gpF" % round(v, 2) if v < 1000 else "%gnF" % round(v / 1000, 3))
        size = {"0402": "1005", "0603": "1608", "0805": "2012"}[e.get("package", "0402")]
        fp = "%s_%s_%sMetric" % (kind, e.get("package", "0402"), size)
        lib = STOCK + ("Inductor_SMD" if kind == "L" else "Capacitor_SMD")
        code, why = LCSC_ALT.get(e["lcsc"], (e["lcsc"], ""))
        out[prefix + " " + e["name"]] = P(kind, fp, lib, code, e["mpn"], val, [e["mpn"][:13]],
                                         (what % e["name"]) + ", tolerance %s" % e["tol"] + ("; " + why if why else ""))
    return out


# the filter bank's values: the refit through the as-laid board (sim/refit_layout.py) once it exists, else the lumped
# design (sim/filters_bank.py).  Same format; "ladder" (the topology) is the same in both
FILTER_BANK = os.path.join(os.path.dirname(FILTER), "filter_bank_layout.json")
if not os.path.exists(FILTER_BANK):
    FILTER_BANK = os.path.join(os.path.dirname(FILTER), "filter_bank.json")
BANK_PREFIX = {"hb": "FILT", "lb": "LBF", "lband": "LBD", "bb": "BBF"}
FILTER_LB = os.path.join(os.path.dirname(FILTER), "filter_lb_design.json")
if os.path.exists(FILTER):
    PARTS.update(filter_parts())
if os.path.exists(FILTER_LB):
    PARTS.update(filter_parts(FILTER_LB, "LBF", "low-band filter %s (sim/filters_lb.py)"))
if os.path.exists(FILTER_BANK):
    import tempfile
    _st = json.load(open(FILTER_BANK)).get("stubs")
    if _st and "fitted" in _st:                        # the stub section's series inductors (sim/filters_bank.py)
        _tmp = os.path.join(tempfile.gettempdir(), "dctx_stubs_%d.json" % os.getpid())
        json.dump({"fitted": _st["fitted"]}, open(_tmp, "w"))
        PARTS.update(filter_parts(_tmp, "STBL", "stub section inductor %s (sim/filters_bank.py)"))
        os.remove(_tmp)
    _bank = json.load(open(FILTER_BANK)).get("bands", {})
    _keys = {"hb": "hband", "lb": "lowband", "lband": "lband", "bb": "broad"}
    for _key, _pre in BANK_PREFIX.items():
        _key = _keys[_key]
        if _key in _bank:
            _tmp = os.path.join(tempfile.gettempdir(), "dctx_bank_%s_%d.json" % (_key, os.getpid()))
            json.dump(_bank[_key], open(_tmp, "w"))
            PARTS.update(filter_parts(_tmp, _pre, "%s filter %%s (sim/filters_bank.py)" % _key))
            os.remove(_tmp)
PARTS.update(stub_parts())

# rev B: rows A-D's LC parts (build/filter_rows_revb.json, tools/make_rows_revb.py; gen/levels.row_items):
# keys "R<row><section> <element>", e.g. "RA1 C1", "RB2 L3"
FILTER_ROWS = os.path.join(os.path.dirname(FILTER), "filter_rows_revb.json")
if os.path.exists(FILTER_ROWS):
    import tempfile
    for _row, _d in json.load(open(FILTER_ROWS))["rows"].items():
        _k = 0
        for _part in _d["chain"]:
            if _part["kind"] != "lc":
                continue
            _k += 1
            _tmp = os.path.join(tempfile.gettempdir(), "dctx_row_%s%d_%d.json" % (_row, _k, os.getpid()))
            json.dump({"fitted": _part["fitted"]}, open(_tmp, "w"))
            PARTS.update(filter_parts(_tmp, "R%s%d" % (_row, _k), "row %s %s %%s (sim/integrated_filters)" % (_row, _part["section"])))
            os.remove(_tmp)


# ---- RC3's parts (Schematic agent 3, 2026-12-01) --------------------------------------------------------------------
# Parts only RC3's netlist uses.  They stay out of PARTS until gen/schematic.py --rc3 N calls use_rc3(N), so RC2.1's
# hardware/ (its library, BOM and checks, all built from PARTS) cannot change by their being here.  A key is used by
# revision N and later when its row's first number is N or less.  Stock: tools/find_part.py, 2026-12-01.
RC3_RES = {  # value: (first revision, LCSC, MPN, footprint, match, note)
    "16.7k TF 0603": (2, "C861155", "RT0603BRD0716K7L", "R_0603_1608Metric", ["16.7kΩ", "0603"],
                      "TPS7A94 NR/SS for +2V5_CML with remote sense (RC3_PLAN 2.3): 150 uA x 16.7 k = 2.505 V at the "
                      "sense point; thin film 0.1 %, 25 ppm/C.  JLCPCB stocks no 0.1 % 16.7 k in 0402 (2026-12-01), so 0603"),
    "150 0603": (2, "C22808", "0603WAF1500T5E", "R_0603_1608Metric", ["150Ω", "0603"],
                 "REF IN's pad, shunt arm (R101): 0.1 W, 13 mW at +16 dBm in, 33 mW at +20 dBm (RC3 item 14) (Basic)"),
    "37.4 0603": (2, "C2933212", "FRC0603F37R4TS", "R_0603_1608Metric", ["37.4Ω", "0603"],
                  "REF IN's pad, series and output arms (R102, R103): 0.1 W, 13 mW each at +16 dBm in (RC3 item 14)"),
    "68 1206 0.5W": (2, "C137210", "RC1206FR-7W68RL", "R_1206_3216Metric", ["68Ω", "1206"],
                     "TRIG OUT's series resistor (R456): a shorted jack puts about 0.16 W in it; 0.5 W 1206 (RC3 item 14)"),
}
RC3_RES["200k TF"] = (3, "C728556", "RT0402BRD07200KL", "R_0402_1005Metric", ["200kΩ", "0402"],
                      "the level converters' thermometer reference (REFP-REFN across it): thin film 0.1 %, 25 ppm/C (the ECP5's)")
# revision 4: the heater loops as S6 set them and the coordinator adopted (2026-12-01; the pod's build/s6/heater/):
# full scale at +3V3 = 3.0 V, 0.5 ohm sense, 1.5 ohm strings on the 5 V groups, 0.56 ohm on group 1 (3.3 V)
RC3_RES.update({
    "0.5 1206 1W": (4, "C601092", "HoYH1206-1W-500mR-1%", "R_1206_3216Metric", ["500mΩ", "1206"],
                    "heater current sense, all four groups: 1 %, 100 ppm/C, 1 W; 0.125 W at 0.50 A (5 V groups), "
                    "0.28 W at 0.75 A (group 1), 0.5 W with a shorted pass device (RC3 item 14: twice or more)"),
    "1.5 2512": (4, "C2934054", "FRC2512F1R50TS", "R_2512_6332Metric", ["1.5Ω", "2512"],
                 "heater element, groups 2-4 (5 V): 1 W, 0.375 W each at 0.50 A (the ECP5's part)"),
    "0.56 2512": (4, "C7467482", "FRL2512FR560TS", "R_2512_6332Metric", ["560mΩ", "2512"],
                  "heater element, group 1 (3.3 V, +3V3_HEAT): 1 W, 0.32 W each at 0.75 A, 0.56 W with a shorted pass device"),
    "3.09k": (4, "C185419", "RC0402FR-073K09L", "R_0402_1005Metric", ["3.09kΩ", "0402"],
              "heater set-point ladder's foot, groups 2-4: 3.3 V x 3.09 / 36.89 = 0.276 V, 0.553 A at +3V3 = 3.3 V, 0.503 A at 3.0 V"),
    "4.87k": (4, "C25902", "0402WGF4871TCE", "R_0402_1005Metric", ["4.87kΩ", "0402"],
              "heater set-point ladder's foot, group 1: 3.3 V x 4.87 / 38.67 = 0.416 V, 0.831 A at 3.3 V, 0.756 A at 3.0 V"),
    "220": (4, "C25091", "0402WGF2200TCE", "R_0402_1005Metric", ["220Ω", "0402"],
            "heater pass device's gate resistor (S6: phase margin 72.5-76.6 degrees in ngspice) (Basic)"),
})
# revision 11 (pod agent 24, 2026-12-16; the coordinator's ruling on S_REF_MON's ringing): its series resistor at U105.5
RC3_RES["47.5"] = (11, "C273344", "RC0402FR-0747R5L", "R_0402_1005Metric", ["47.5Ω", "0402"],
                   "S_REF_MON's series resistor (R154) at U105.5: 125 MHz LVCMOS into 110-170 mm of pod line, J1 and the "
                   "Brain-1's carrier; monotonic and within the FPGA's -0.40 / VCCO + 0.55 V at every driver corner "
                   "(build/rc3/a24s/si/srefmon_si.py rs; 43.2 undershoots at 14 ohm, 48.7 is non-monotonic at 50 ohm)")
RC3_CAPS = {  # value: (first revision, LCSC, MPN, footprint, match, note)
    "12pF": (8, "C1547", "0402CG120J500NT", "C_0402_1005Metric", ["12pF", "0402"],
             "REF_MON feed's speed-up across R149: 12 pF x 4.7 k matches U105's input x 10 k (build/rc3/refmon_check) (Basic)"),
    "1uF X7R 16V 0603": (7, "C106248", "CC0603KRX7R7BB105", "C_0603_1608Metric", ["1uF", "0603"],
                         "U501's V+ on +5V: 16 V X7R (the 0402 X7R line is 6.3 V); Pod layout agent 11's PDN check, r5"),
}
RC3_PARTS = {}
for _v, (_n, _code, _mpn, _fp, _match, _note) in RC3_RES.items():
    RC3_PARTS["R " + _v] = (_n, P("R", _fp, STOCK + "Resistor_SMD", _code, _mpn, _v.split()[0], _match, _note))
for _v, (_n, _code, _mpn, _fp, _match, _note) in RC3_CAPS.items():
    RC3_PARTS["C " + _v] = (_n, P("C", _fp, STOCK + "Capacitor_SMD", _code, _mpn, _v.split()[0], _match, _note))


RC3_PARTS["ADS112C04"] = (3, P("ADS112C04", "Texas_RTE0016D_WQFN-16-1EP_3x3mm_P0.5mm_EP0.8x0.8mm", QFN, "C2670434",
                               "ADS112C04IRTER", "ADS112C04", ["ADS112C04IRTER"],
                               "16-bit delta-sigma I2C converter with its own 2.048 V reference, one a lane beside its "
                               "transmit flip-flop in the zone (RC3 item 4, DECISIONS A4; the ECP5's rp13 part): the "
                               "flip-flop's NTC, a Kelvin tap of +2V5_CML at its VCC pin, the lane's detector.  U416 0x47, "
                               "U417 0x46 on the sensors' bus.  886 in stock (2026-12-01, the ECP5's survey)"))
RC3_PARTS["NTC 10k"] = (3, P("Thermistor_NTC", "R_0402_1005Metric", STOCK + "Resistor_SMD", "C77131", "NCP15XH103F03RC",
                             "10k NTC", ["NCP15XH103F03RC"],
                             "0402 NTC thermistor, 10 k +-1 %, B(25/50) 3380 K +-1 %: on the bottom under each transmit "
                             "flip-flop, read ratiometrically by its lane's ADS112C04 against a 200 k thin film (the ECP5's)"))


RC3_PARTS["BUK98150"] = (4, P("BUK98150", "SOT-223-3_TabPin2", SOT, "C458219", "BUK98150-55A/CUF", "BUK98150-55A",
                              ["BUK98150"],
                              "N-MOSFET 55 V 5.5 A, TrenchMOS logic level, SC-73 (SOT-223): each heater group's linear pass "
                              "device (VGS(th) 1-2 V at 1 mA, RDS(on) 161 mohm max at 4.5 V, Rth(j-sp) 15 K/W); pins 1 G, "
                              "2 D, 3 S, the tab D (datasheets/txt/BUK98150-55A_Nexperia_2014-03-19.txt, Table 2): the "
                              "BCP56's land.  S6's choice for RC3 (headroom at SYZYGY's 4.5 V), the ECP5's from rp15"))
RC3_PARTS["TPS22975N"] = (4, P("TPS22975", "Texas_DSG0008A_WSON-8-1EP_2x2mm_P0.5mm_EP0.9x1.6mm", SON, "C2149871",
                               "TPS22975NDSGR", "TPS22975N", ["TPS22975NDSGR"],
                               "load switch, 5.7 V 6 A, 16 mohm typical (25 at 105 C, VBIAS 5 V): the heater feeds' high-side "
                               "switches (U516 the 5 V heater bus, U517 group 1's 3.3 V branch), on while THERM_N is high, "
                               "so a shorted pass device is cut too (the coordinator, on T2's shorted-device result).  "
                               "3,826 in stock (2026-12-01)"))
RC3_PARTS["NETTIE"] = (4, P("NetTie_2", "NetTie-2_SMD_Pad0.5mm", STOCK + "NetTie", None, "", "NetTie",
                            [], "copper, not a part: joins +3V3_HEAT to +3V3_SZG at J1 pin 40, so group 1's heater feed "
                            "shares no copper with FB401's branch (Pod layout agent 10's ruling)"))


# ---- revision 10 (pod agent 24, 2026-12-11): the on-board GNSS splitter and the passive antenna bias -----------------
# (docs/EXTENSIONS.md 1; DECISIONS 2026-12-11.)  Each lane: the ANT jack -> ESD -> a two-section lumped Wilkinson
# (sim/gnss_splitter.py: 1160-1615 MHz, the SAW's reflection out of L1) -> the pod's chain and, through a 33 pF DC block,
# a new UBLOX jack.  The antenna's DC, two LM66100 ideal diodes into one node, the pod's first (sim/gnss_bias.py,
# IDEAL; the coordinator on deviation 2): the pod's +3V3 -> TPS2553 (110-150 mA, fixed on) -> 1 ohm -> ferrite ->
# BP (10 uF) -> LM66100 -> 1.5 ohm -> the node, its CE on the node (reverse blocking); the UBLOX jack's centre -> 39 nH
# -> LM66100 -> the node, its CE held at +5V by a 2N7002DW pair while BP is up (so it is off, and no current reaches
# the receiver, whenever the pod feeds), pulled low when BP falls; the node (4.7 uF, 100 nF, 100 pF) -> 39 nH -> the
# antenna node.  Stock: tools/jlc_api.py, 2026-12-11.
def _r10(sym, fp, lib, code, mpn, value, match, note):
    return (10, P(sym, fp, lib, code, mpn, value, match, note))


_IND = STOCK + "Inductor_SMD"
_CAP = STOCK + "Capacitor_SMD"
_RES = STOCK + "Resistor_SMD"
RC3_PARTS.update({
    "L 9.5nH": _r10("L", "L_0402_1005Metric", _IND, "C167489", "LQW15AN9N5G00D", "9.5nH", ["9.5nH", "0402"],
                    "GNSS splitter, each arm's first L (L1): Murata wirewound +-2 %, Q 30+ at 1.5 GHz (15,574 in stock)"),
    "L 7.6nH": _r10("L", "L_0402_1005Metric", _IND, "C2048575", "LQW15AN7N6G80D", "7.6nH", ["7.6nH", "0402"],
                    "GNSS splitter, each arm's second L (L2): Murata wirewound +-2 % (6,014 in stock, 2026-12-11; "
                    "7.5 nH until the placed walk: sim/gnss_splitter.py LAYOUT)"),
    "L 39nH CHOKE": _r10("L", "L_0603_1608Metric", _IND, "C2042966", "LQW18AN39NG80D", "39nH", ["39nH", "0603"],
                         "GNSS antenna-bias chokes (antenna node, UBLOX node): Murata 0603 wirewound, 1 A, 0.16 ohm max "
                         "(the receiver-alone feed crosses both); the splitter as good as with 47 nH 0402 (Murata's "
                         "LQW18AN39NG8Z model, an 0603's pads; sim/gnss_splitter.py); 6,769 in stock"),
    "C 0.7pF GJM": _r10("C", "C_0402_1005Metric", _CAP, "C397301", "GJM1555C1HR70WB01D", "0.7pF", ["0.7pF", "0402"],
                        "GNSS splitter, each output's shunt (Co): C0G +-0.05 pF (56,461 in stock, 2026-12-11)"),
    "C 1.5pF GJM": _r10("C", "C_0402_1005Metric", _CAP, "C76901", "GJM1555C1H1R5WB01D", "1.5pF", ["1.5pF", "0402"],
                        "GNSS splitter, the common port's shunt (Cc): C0G +-0.05 pF (43,329 in stock, 2026-12-11); "
                        "1.5 pF with the ESD103's 0.13 pF and the bias choke 4.2 and 5.55 mm down the jack's line "
                        "(the placed walk, sim/gnss_splitter.py)"),
    "C 1.6pF GJM": _r10("C", "C_0402_1005Metric", _CAP, "C88881", "GJM1555C1H1R6WB01D", "1.6pF", ["1.6pF", "0402"],
                        "GNSS splitter, each arm's middle shunt (Cm): C0G +-0.05 pF (5,529 in stock; the filter rows' "
                        "part)"),
    "R 120": _r10("R", "R_0402_1005Metric", _RES, "C25079", "0402WGF1200TCE", "120", ["120Ω", "0402"],
                  "GNSS splitter, R1 across the middle nodes (Basic)"),
    "R 270": _r10("R", "R_0402_1005Metric", _RES, "C25099", "0402WGF2700TCE", "270", ["270Ω", "0402"],
                  "GNSS splitter, R2 across the outputs (300 ohm, Preferred C25102: 0.06 dB less margin, and its "
                  "worst tolerance draw fails by 0.03 dB)"),
    "R 210k": _r10("R", "R_0402_1005Metric", _RES, "C58827", "0402WGF2103TCE", "210k", ["210kΩ", "0402"],
                   "TPS2553 RILIM: 110-150 mA (TI SLVS841G, the current-limit table)"),
    "TPS2553": _r10("TPS2553", "SOT-23-6", SOT, "C55266", "TPS2553DBVR", "TPS2553", ["TPS2553DBVR"],
                    "GNSS antenna-bias limiter, one a lane: a current-limited switch held on (EN to IN, no control "
                    "line), 110-150 mA, 2 us to limit, 85 mohm; reverse blocking (the coordinator's ruling 2, "
                    "2026-12-11); 17,430 in stock"),
    "LM66100": _r10("LM66100", "SOT-363_SC-70-6", SOT, "C2869734", "LM66100DCKR", "LM66100", ["LM66100DCKR"],
                    "GNSS antenna bias, each side of the OR (the pod's and the receiver's): TI ideal diode, CE to VOUT "
                    "(always-on reverse blocking), ST and N/C to ground; 91 mohm at 3.6 V, 2.7 uA OUT-to-IN at 85 C, "
                    "6 V abs max (sim/gnss_bias.py IDEAL); 40,780 in stock"),
    "Q 2N7002DW": _r10("Q_Dual_NMOS_S1G1D2S2G2D1", "SOT-363_SC-70-6", SOT, "C83571", "2N7002DW-7-F", "2N7002DW",
                       ["2N7002DW-7-F"],
                       "GNSS bias priority gate: holds the receiver's LM66100 off (CE at +5V) while the pod's BP is up; "
                       "VGS(th) 1.0-2.0 V (Diodes DS30120); 291,816 in stock"),
    "R 1.5": _r10("R", "R_0402_1005Metric", _RES, "C270642", "0402WGF150KTCE", "1.5", ["1.5Ω", "0402"],
                  "GNSS bias, the pod's LM66100 to the node: holds the 10 uF's discharge into a shorted antenna at 1.9 A "
                  "(the part's pulse rating 2.5 A), and with its CE on the node's side the part turns off at 50 mA "
                  "of reverse current or less (VOFF 80 mV max); 7,746 in stock"),
    # (the coordinator, 2026-12-11) a single source: reserve or buy ahead at JLCPCB; Digi-Key or Mouser consignment of
    # the same part as the fallback (same land).  Emergency alternate only (not fitted): ESD105-B1-02EL E6327 (C535148,
    # the same TSLP-2-20 land, 5.5 V, 0.3 pF) with Cc C?50 at 1.3 pF (GJM1555C1H1R3WB01D, C88880; re-checked on the placed walk): DECISIONS.
    "ESD GNSS": _r10("D_TVS", "Infineon_TSLP-2-20", "gen", "C535146", "ESD103-B1-02EL E6327", "ESD103", ["ESD103-B1-02EL"],
                     "the four GNSS jacks' ESD (ANT and UBLOX, both lanes): Infineon, bidirectional TVS, 15 V working, "
                     "trigger 21 V, 0.09 pF typical, +-10 kV contact; for 5 V of antenna bias (the coordinator's ruling "
                     "3; PESD0402V05: 5.0 V continuous, a 450 V polymer trigger).  267 in stock (2026-12-11): about 66 "
                     "boards"),
    "R 1": _r10("R", "R_0402_1005Metric", _RES, "C25086", "0402WGF100KTCE", "1", ["1Ω", "0402"],
                "GNSS bias feed: damps the ferrite against the 10 uF (a 9.8 dB peak at 62 kHz without it) (Preferred)"),
    "FB BIAS": _r10("Ferrite_Bead", "L_0603_1608Metric", _IND, "C85833", "BLM18KG601SN1D", "600R@100MHz",
                    ["BLM18KG601SN1D"], "GNSS antenna-bias feed's ferrite (the pod's FB600 part): with 1 ohm and "
                    "10 uF + 100 nF, 51 dB or more from 1 to 100 MHz (sim/gnss_bias.py)"),
})

def use_rc3(n):
    """Add RC3's parts for netlist revision n to PARTS (gen/schematic.py --rc3 n; the library built for that set)."""
    for k, (first, p) in RC3_PARTS.items():
        if n >= first:
            assert k not in PARTS or PARTS[k] == p, "RC3 part %s differs from RC2.1's" % k
            PARTS[k] = p
