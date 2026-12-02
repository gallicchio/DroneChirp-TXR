# DroneChirp-TXR: what an order costs

5 boards, 2 assembled; prices from JLCPCB's parts API (2026-12-01 19:57); `python3 mfg/cost_estimate.py`.

| | low | high |
|---|---:|---:|
| bare boards (6 layers, an 80 x 155.5 mm T (a 50 mm tongue over the Brain-1), 121 cm2, model) | $43 | $139 |
| assembly fees (two sides, 112 Extended codes at $2.70, 2598 SMD pads and 159 through-hole joints a board) | $414 | $414 |
| parts at JLCPCB (141 lines, attrition and minimum buys included) | $466 | $466 |
| consigned parts (Digi-Key, one spare a line; 5 lines) and JLCPCB's consignment fee (2 %, at least $10) | $421 | $421 |
| parts fitted by hand (the GNSS shield cans) | $8 | $8 |
| duty (35 %) and shipping | $498 | $547 |
| **total** | **$1851** | **$1995** |
| per assembled board | $925 | $998 |

## The parts that cost the most

| code | part | value | refs | bought | unit | type | stock |
|---|---|---|---:|---:|---:|---|---:|
| C689884 | LTC6957IMS-1#TRPBF | LTC6957-1 | 1 | 2 | $22.032 | Extended | 53 |
| C3174373 | MMCX-J-P-H-ST-SM1 | REF SQ | 5 | 10 | $3.829 | Extended | 56 |
| C4989717 | LFCG-1800+ | LFCG-1800+ | 4 | 8 | $3.909 | Extended | 45 |
| C29788849 | LFCG-360+ | LFCG-360+ | 2 | 4 | $6.342 | Extended | 28 |
| C514318 | ADCLK944BCPZ-R7 | ADCLK944 | 1 | 2 | $12.313 | Extended | 160 |
| C3664478 | BME688 | BME688 | 1 | 2 | $11.515 | Extended | 3855 |
| C2665711 | LMX2572RHAR | LMX2572 | 1 | 2 | $11.169 | Extended | 1376 |
| C3308714 | S0911-46R | S0911-46R | 24 | 48 | $0.439 | Extended | 317 |
| C2683448 | LFCG-1200+ | LFCG-1200+ | 2 | 4 | $4.815 | Extended | 408 |
| C3654517 | QTH-020-01-F-D-DP-A-K-TR | SYZYGY TXR-2 (Brain-1 Port B) | 1 | 2 | $9.000 | Extended | 45 |
| C470929 | PE43711B-Z | PE43711 | 2 | 4 | $3.855 | Extended | 901 |
| C544517 | HD3SS3212IRKSR | HD3SS3212 | 4 | 8 | $1.876 | Extended | 3951 |
| C5220127 | TPS7A9401DSCR | TPS7A9401 | 3 | 6 | $2.320 | Extended | 8483 |
| C880333 | TCA4307DGKR | TCA4307 | 2 | 4 | $3.090 | Extended | 7268 |
| C2985730 | LMK1D1204RGTR | LMK1D1204 | 1 | 2 | $6.159 | Extended | 679 |

## Consigned parts (Digi-Key, to JLCPCB's warehouse)

| MPN | a board | bought | unit | line | Digi-Key | seen |
|---|---:|---:|---:|---:|---|---|
| NB7V52MMNTXG | 4 | 9 | $16.84 | $152 | 488-NB7V52MMNTXGCT-ND | Digi-Key 983 at $16.835 (10-24; $21.06 for 1-9), its product page 2026-11-23 |
| PE42540G-Z | 4 | 9 | $11.95 | $108 | 1046-1167-1-ND | Digi-Key 310 at $11.951 (10-; $15.12 for 1-9), its search page 2026-11-23 |
| LFCV-1450+ | 4 | 9 | $7.81 | $70 | 3157-LFCV-1450+CT-ND | Digi-Key 4,902 at $7.81 (1; $7.49 at 50), its search page 2026-11-25, read through a summary: check before ordering.  Mini-Circuits direct about $6.25 |
| ADL5904ACPZN-R7 | 4 | 9 | $6.58 | $59 | 505-ADL5904ACPZN-R7CT-ND | Digi-Key 26,898 at $6.58 (10-; $8.49 for 1-9), its product page 2026-11-23 |
| B39162B8666L210 | 6 | 13 | $1.74 | $23 | B39162B8666L210CT-ND | Digi-Key 120 at $1.742 (10-; $2.14 for 1-9), its search page 2026-11-23 |

## By order size: 1, 2, 5, 20 assembled boards wanted

Each column is ordered as JLCPCB takes it: at least 2 assembled, the bare boards the smallest of JLCPCB's quantities that holds them.  The parts are bought at that column's quantity (its price break, attrition and minimum buys); the setup, stencil and feeder fees are once an order; shipping is the same range throughout (more boards weigh more: read the cart).

| | 1 wanted (ordered as 2) | 2 wanted | 5 wanted | 20 wanted |
|---|---:|---:|---:|---:|
| bare boards ordered / assembled | 5 / 2 | 5 / 2 | 5 / 5 | 20 / 20 |
| bare boards (model) | $43-139 | $43-139 | $43-139 | $98-302 |
| assembly fees | $414 | $414 | $439 | $565 |
| parts at JLCPCB | $466 | $466 | $1073 | $3743 |
| consigned parts and fee | $421 | $421 | $980 | $3782 |
| parts fitted by hand | $8 | $8 | $21 | $82 |
| duty (35 %) and shipping | $498-547 | $498-547 | $920-968 | $2920-3006 |
| **total** | **$1851-1995** | **$1851-1995** | **$3475-3620** | **$11190-11481** |
| per assembled board | $925-998 | $925-998 | $695-724 | $559-574 |

- short at JLCPCB for 20 wanted: C3174373 MMCX-J-P-H-ST-SM1 (J102,J103,J104,J702): 56 in stock, 100 needed; C29788849 LFCG-360+ (FL2101,FL3101): 28 in stock, 40 needed; C4989717 LFCG-1800+ (FL2304,FL2403,FL3304,FL3403): 45 in stock, 80 needed; C3308714 S0911-46R (SH711,SH712,SH713,SH714): 317 in stock, 480 needed
