# Shopping list for two assembled pods (RC3.1)

Prices and stock read on 2026-12-24 between 20:00 and 20:10, Digi-Key's from its search pages, JLCPCB's from its parts data. **Nothing has been
bought.** Quantities are for two boards. `mfg/stock_check.py` asks JLCPCB again at every release.

## 1. First, weeks before the board order: buy at Digi-Key, send to JLCPCB

| Part (maker's number) | Where on the board | Digi-Key number | Needed | **Buy** | Price each | Sum | In stock |
|---|---|---|---:|---:|---:|---:|---:|
| ADL5904ACPZN-R7, Analog Devices, level detector | U106, U107, U203, U303 | 505-ADL5904ACPZN-R7CT-ND | 8 | **10** | $6.58 from 10 ($8.49 below) | $65.80 | 25,049 |
| LFCV-1450+, Mini-Circuits, filter | FL2401, FL2402, FL3401, FL3402 | 3157-LFCV-1450+CT-ND | 8 | **9** | $7.81 | $70.29 | 4,902 |
| B39162B8666L210, Qualcomm RF360, filter | FL2301-FL2303, FL3301-FL3303 | B39162B8666L210CT-ND | 12 | **13** | $1.742 from 10 | $22.65 | **108** |
| S0911-46R, Harwin, shield clip | SH711-SH716, SH721-SH726, SH811-SH816, SH821-SH826 | 952-4312-1-ND | 48 | **49** | $0.402 from 25 | $19.70 | 59,165 |

**Together $178.43** without shipping. Order them as cut tape: JLCPCB charges $0.142 a piece for loose parts.

- **Spares.** JLCPCB's terms only say that each item "should have an additional quantity of components for attrition". Its own parts data
  (`lossNumber`) asks for no loss at all on these four parts. So one spare a line is the least; ten detectors cost less than nine.
- **JLCPCB does not mix sources for one part number.** The 2 detectors and 45 clips on its shelf cannot fill up a consigned line. Different
  parts from different sources may go into one order.
- **What it costs.** JLCPCB keeps 2 % of the declared value, at least $10. Import duty and 13 % VAT are a deposit, returned after the
  assembled boards have shipped. The parcel's invoice must match the price paid.
- **How.** On JLCPCB's site: Parts Manager, consign parts, one line for each JLCPCB code: C206813, C4989879, C3283682, C3308714. The boards can
  be ordered only when all four show as booked in. About 2 to 5 weeks after the parcel is sent.

## 2. The same day: buy into JLCPCB's own parts library

They are ours as soon as they are paid, and are used only for our assembly orders. JLCPCB does not take them back.

| JLCPCB code | Part | Where | **Buy** | In stock | Price each |
|---|---|---|---:|---:|---:|
| C603398 | NB7V52MMNHTBG, flip-flop | U201, U301, U710, U810 | **8** | **17** | $28.03 |
| C17553633 | PE42540G-Z, switch | U206, U207, U306, U307 | **8** | 27 | $7.25 |
| C29788849 | LFCG-360+, filter | FL2101, FL3101 | **4** | 28 | $6.33 |
| C3654517 | QTH-020-01-F-D-DP-A-K-TR, the SYZYGY plug | J1 | **2** | 45 | $8.98 |
| C4989717 | LFCG-1800+, filter | FL2304, FL2403, FL3304, FL3403 | **8** | 47 | $3.89 |
| C535146 | ESD103-B1-02EL, protection | D701, D702, D801, D802 | **8** | 106 | $0.29 |

**Together about $359.** The flip-flop matters most: 17 are there, and the board does nothing without it.

## 3. With the board order, or any time: for our own bench

| Part | Where | Digi-Key number | Needed | **Buy** | Price each | In stock |
|---|---|---|---:|---:|---:|---:|
| S03-15100300R, Harwin, shield can 15 x 10 mm | SH701, SH702, SH801, SH802, clipped on by hand | 952-S03-15100300RCT-ND | 8 | **10** | $1.033 from 10 | 101,551 |

Not to JLCPCB. For the first tests also (the whole list is in [BRINGUP](../docs/BRINGUP.md), "What to buy"):

- **SMA DC blocks, at least six.** The antenna jacks ANT A and ANT B (J701, J801) are SMA, and about 3.2 V DC comes out of them;
- MMCX plug to SMA leads for the ten test jacks, which are MMCX.

Whether the lab has them was not checked.

## 4. When

| By | What |
|---|---|
| at once | sections 1 and 2 |
| about 14 January | the board order, if the boards are to be made before JLCPCB's Spring Festival closure (New Year is 2027-02-06). It needs section 1's parts booked in, so it works only if the parcel is quick |
| otherwise | the board order after the holiday, boards about the end of February |

Sources: [JLCPCB's consignment terms](https://jlcpcb.com/help/article/consignment-part-terms-conditions),
[its terms for pre-ordered parts](https://jlcpcb.com/help/article/pre-ordering-parts-terms-conditions),
[its page on the own parts library](https://jlcpcb.com/help/article/how-to-build-your-own-parts-library-in-jlcpcb), all read on 2026-12-24.
