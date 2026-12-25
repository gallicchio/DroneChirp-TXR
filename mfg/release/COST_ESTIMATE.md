# DroneChirp-TXR: what an order costs

5 boards, 2 assembled; prices from JLCPCB's parts API (2026-12-24 19:36); `python3 mfg/cost_estimate.py`.

| | low | high |
|---|---:|---:|
| bare boards (6 layers, an 80 x 161.5 mm T (a 50 mm tongue over the Brain-1), 126 cm2, model) | $45 | $142 |
| assembly fees (two sides, 136 Extended codes at $2.70, 2960 SMD pads and 169 through-hole joints a board) | $480 | $480 |
| parts at JLCPCB (167 lines, attrition and minimum buys included) | $757 | $757 |
| consigned parts (Digi-Key, one spare a line; 4 lines) and JLCPCB's consignment fee (2 %, at least $10) | $182 | $182 |
| parts fitted by hand (the GNSS shield cans) | $8 | $8 |
| duty (35 %) and shipping | $540 | $589 |
| **total** | **$2013** | **$2158** |
| per assembled board | $1007 | $1079 |

## The parts that cost the most

| code | part | value | refs | bought | unit | type | stock |
|---|---|---|---:|---:|---:|---|---:|
| C603398 | NB7V52MMNHTBG | NB7V52M | 4 | 8 | $28.029 | Extended | 17 |
| C17553633 | PE42540G-Z | PE42540 | 4 | 8 | $7.252 | Extended | 27 |
| C3174373 | MMCX-J-P-H-ST-SM1 | REF SQ | 5 | 10 | $4.622 | Extended | 401 |
| C4989717 | LFCG-1800+ | LFCG-1800+ | 4 | 8 | $3.893 | Extended | 47 |
| C2670434 | ADS112C04IRTER | ADS112C04 | 2 | 4 | $6.701 | Extended | 843 |
| C29788849 | LFCG-360+ | LFCG-360+ | 2 | 4 | $6.327 | Extended | 28 |
| C514318 | ADCLK944BCPZ-R7 | ADCLK944 | 1 | 2 | $12.625 | Extended | 129 |
| C3664478 | BME688 | BME688 | 1 | 2 | $11.486 | Extended | 2204 |
| C2665711 | LMX2572RHAR | LMX2572 | 1 | 2 | $11.141 | Extended | 1119 |
| C2683448 | LFCG-1200+ | LFCG-1200+ | 2 | 4 | $4.803 | Extended | 399 |
| C3654517 | QTH-020-01-F-D-DP-A-K-TR | SYZYGY TXR-2 (Brain-1 Port B) | 1 | 2 | $8.978 | Extended | 45 |
| C470929 | PE43711B-Z | PE43711 | 2 | 4 | $4.109 | Extended | 1024 |
| C544517 | HD3SS3212IRKSR | HD3SS3212 | 4 | 8 | $1.883 | Extended | 5821 |
| C5220127 | TPS7A9401DSCR | TPS7A9401 | 3 | 6 | $2.367 | Extended | 5945 |
| C2985730 | LMK1D1204RGTR | LMK1D1204 | 1 | 2 | $6.144 | Extended | 356 |

**Holes:** 3,175 drilled in 126 cm2, 253,000 a square metre: JLCPCB charges extra above 150,000, an amount that only its quotation shows and that the bare boards' line above does not hold.

## Consigned parts (Digi-Key, to JLCPCB's warehouse)

| MPN | a board | bought | unit | line | Digi-Key | seen |
|---|---:|---:|---:|---:|---|---|
| LFCV-1450+ | 4 | 9 | $7.81 | $70 | 3157-LFCV-1450+CT-ND | Digi-Key 4,902 at $7.81 (1; $7.49 at 50), its search page 2026-12-24.  Mini-Circuits direct about $6.25 |
| ADL5904ACPZN-R7 | 4 | 9 | $6.58 | $59 | 505-ADL5904ACPZN-R7CT-ND | Digi-Key 25,049 at $6.58 (10-; $8.49 for 1-9), its search page 2026-12-24 |
| B39162B8666L210 | 6 | 13 | $1.74 | $23 | B39162B8666L210CT-ND | Digi-Key 108 at $1.742 (10-; $2.14 for 1-9), its search page 2026-12-24 |
| S0911-46R | 24 | 49 | $0.40 | $20 | 952-4312-1-ND | Digi-Key 59,165 at $0.402 (25; $0.368 at 100), its product page 2026-12-24 |

## By order size: 1, 2, 5, 20 assembled boards wanted

Each column is ordered as JLCPCB takes it: at least 2 assembled, the bare boards the smallest of JLCPCB's quantities that holds them.  The parts are bought at that column's quantity (its price break, attrition and minimum buys); the setup, stencil and feeder fees are once an order; shipping is the same range throughout (more boards weigh more: read the cart).

| | 1 wanted (ordered as 2) | 2 wanted | 5 wanted | 20 wanted |
|---|---:|---:|---:|---:|
| bare boards ordered / assembled | 5 / 2 | 5 / 2 | 5 / 5 | 20 / 20 |
| bare boards (model) | $45-142 | $45-142 | $45-142 | $102-311 |
| assembly fees | $480 | $480 | $508 | $646 |
| parts at JLCPCB | $757 | $757 | $1736 | $6309 |
| consigned parts and fee | $182 | $182 | $415 | $1601 |
| parts fitted by hand | $8 | $8 | $21 | $82 |
| duty (35 %) and shipping | $540-589 | $540-589 | $978-1027 | $3084-3172 |
| **total** | **$2013-2158** | **$2013-2158** | **$3703-3848** | **$11824-12122** |
| per assembled board | $1007-1079 | $1007-1079 | $741-770 | $591-606 |

- short at JLCPCB for 5 wanted: C603398 NB7V52MMNHTBG (U201,U301,U710,U810): 17 in stock, 20 needed
- short at JLCPCB for 20 wanted: C603398 NB7V52MMNHTBG (U201,U301,U710,U810): 17 in stock, 80 needed; C29788849 LFCG-360+ (FL2101,FL3101): 28 in stock, 40 needed; C4989717 LFCG-1800+ (FL2304,FL2403,FL3304,FL3403): 47 in stock, 80 needed; C17553633 PE42540G-Z (U206,U207,U306,U307): 27 in stock, 80 needed
