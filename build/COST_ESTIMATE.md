# DroneChirp-TXR: what an order costs

5 boards, 2 assembled; prices from JLCPCB's parts API (2026-11-27 17:56); `python3 mfg/cost_estimate.py`.

| | low | high |
|---|---:|---:|
| bare boards (6 layers, an 80 x 155.5 mm T (a 50 mm tongue over the Brain-1), 121 cm2, model) | $43 | $139 |
| assembly fees (two sides, 110 Extended codes at $2.70, 2596 SMD pads and 159 through-hole joints a board) | $408 | $408 |
| parts at JLCPCB (139 lines, attrition and minimum buys included) | $464 | $464 |
| consigned parts (Digi-Key, one spare a line; 5 lines) and JLCPCB's consignment fee (2 %, at least $10) | $421 | $421 |
| parts fitted by hand (the GNSS shield cans) | $10 | $10 |
| duty (35 %) and shipping | $497 | $545 |
| **total** | **$1844** | **$1989** |
| per assembled board | $922 | $994 |

## The parts that cost the most

| code | part | value | refs | bought | unit | type | stock |
|---|---|---|---:|---:|---:|---|---:|
| C689884 | LTC6957IMS-1#TRPBF | LTC6957-1 | 1 | 2 | $22.037 | Extended | 53 |
| C3174373 | MMCX-J-P-H-ST-SM1 | REF SQ | 5 | 10 | $3.830 | Extended | 56 |
| C4989717 | LFCG-1800+ | LFCG-1800+ | 4 | 8 | $3.910 | Extended | 46 |
| C29788849 | LFCG-360+ | LFCG-360+ | 2 | 4 | $6.344 | Extended | 28 |
| C514318 | ADCLK944BCPZ-R7 | ADCLK944 | 1 | 2 | $12.021 | Extended | 160 |
| C3664478 | BME688 | BME688 | 1 | 2 | $11.518 | Extended | 3864 |
| C2665711 | LMX2572RHAR | LMX2572 | 1 | 2 | $11.172 | Extended | 1411 |
| C3308714 | S0911-46R | S0911-46R | 24 | 48 | $0.439 | Extended | 328 |
| C2683448 | LFCG-1200+ | LFCG-1200+ | 2 | 4 | $4.817 | Extended | 416 |
| C3654517 | QTH-020-01-F-D-DP-A-K-TR | SYZYGY TXR-2 (Brain-1 Port B) | 1 | 2 | $9.002 | Extended | 50 |
| C470929 | PE43711B-Z | PE43711 | 2 | 4 | $3.856 | Extended | 904 |
| C544517 | HD3SS3212IRKSR | HD3SS3212 | 4 | 8 | $1.811 | Extended | 4027 |
| C5220127 | TPS7A9401DSCR | TPS7A9401 | 3 | 6 | $2.321 | Extended | 9335 |
| C880333 | TCA4307DGKR | TCA4307 | 2 | 4 | $3.091 | Extended | 7332 |
| C2985730 | LMK1D1204RGTR | LMK1D1204 | 1 | 2 | $6.160 | Extended | 685 |

## Consigned parts (Digi-Key, to JLCPCB's warehouse)

| MPN | a board | bought | unit | line | Digi-Key | seen |
|---|---:|---:|---:|---:|---|---|
| NB7V52MMNTXG | 4 | 9 | $16.84 | $152 | 488-NB7V52MMNTXGCT-ND | Digi-Key 983 at $16.835 (10-24; $21.06 for 1-9), its product page 2026-11-23 |
| PE42540G-Z | 4 | 9 | $11.95 | $108 | 1046-1167-1-ND | Digi-Key 310 at $11.951 (10-; $15.12 for 1-9), its search page 2026-11-23 |
| LFCV-1450+ | 4 | 9 | $7.81 | $70 | 3157-LFCV-1450+CT-ND | Digi-Key 4,902 at $7.81 (1; $7.49 at 50), its search page 2026-11-25, read through a summary: check before ordering.  Mini-Circuits direct about $6.25 |
| ADL5904ACPZN-R7 | 4 | 9 | $6.58 | $59 | 505-ADL5904ACPZN-R7CT-ND | Digi-Key 26,898 at $6.58 (10-; $8.49 for 1-9), its product page 2026-11-23 |
| B39162B8666L210 | 6 | 13 | $1.74 | $23 | B39162B8666L210CT-ND | Digi-Key 120 at $1.742 (10-; $2.14 for 1-9), its search page 2026-11-23 |
