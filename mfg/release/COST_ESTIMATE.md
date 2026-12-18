# DroneChirp-TXR: what an order costs

5 boards, 2 assembled; prices from JLCPCB's parts API (2026-12-18 09:19); `python3 mfg/cost_estimate.py`.

| | low | high |
|---|---:|---:|
| bare boards (6 layers, an 80 x 161.5 mm T (a 50 mm tongue over the Brain-1), 126 cm2, model) | $45 | $142 |
| assembly fees (two sides, 134 Extended codes at $2.70, 2960 SMD pads and 169 through-hole joints a board) | $475 | $475 |
| parts at JLCPCB (165 lines, attrition and minimum buys included) | $538 | $538 |
| consigned parts (Digi-Key, one spare a line; 5 lines) and JLCPCB's consignment fee (2 %, at least $10) | $421 | $421 |
| parts fitted by hand (the GNSS shield cans) | $8 | $8 |
| duty (35 %) and shipping | $546 | $594 |
| **total** | **$2033** | **$2178** |
| per assembled board | $1017 | $1089 |

## The parts that cost the most

| code | part | value | refs | bought | unit | type | stock |
|---|---|---|---:|---:|---:|---|---:|
| C3174373 | MMCX-J-P-H-ST-SM1 | REF SQ | 5 | 10 | $4.603 | Extended | 401 |
| C4989717 | LFCG-1800+ | LFCG-1800+ | 4 | 8 | $3.877 | Extended | 1 |
| C2670434 | ADS112C04IRTER | ADS112C04 | 2 | 4 | $6.673 | Extended | 866 |
| C29788849 | LFCG-360+ | LFCG-360+ | 2 | 4 | $6.300 | Extended | 28 |
| C514318 | ADCLK944BCPZ-R7 | ADCLK944 | 1 | 2 | $12.230 | Extended | 129 |
| C3664478 | BME688 | BME688 | 1 | 2 | $11.438 | Extended | 2210 |
| C2665711 | LMX2572RHAR | LMX2572 | 1 | 2 | $11.095 | Extended | 1153 |
| C3308714 | S0911-46R | S0911-46R | 24 | 48 | $0.436 | Extended | 193 |
| C2683448 | LFCG-1200+ | LFCG-1200+ | 2 | 4 | $4.783 | Extended | 405 |
| C3654517 | QTH-020-01-F-D-DP-A-K-TR | SYZYGY TXR-2 (Brain-1 Port B) | 1 | 2 | $8.940 | Extended | 45 |
| C470929 | PE43711B-Z | PE43711 | 2 | 4 | $4.186 | Extended | 331 |
| C544517 | HD3SS3212IRKSR | HD3SS3212 | 4 | 8 | $1.875 | Extended | 5937 |
| C5220127 | TPS7A9401DSCR | TPS7A9401 | 3 | 6 | $2.305 | Extended | 6836 |
| C2985730 | LMK1D1204RGTR | LMK1D1204 | 1 | 2 | $6.118 | Extended | 400 |
| C699536 | TMP117AIDRVR | TMP117 | 4 | 8 | $1.462 | Extended | 6978 |

## Consigned parts (Digi-Key, to JLCPCB's warehouse)

| MPN | a board | bought | unit | line | Digi-Key | seen |
|---|---:|---:|---:|---:|---|---|
| NB7V52MMNTXG | 4 | 9 | $16.84 | $152 | 488-NB7V52MMNTXGCT-ND | Digi-Key 983 at $16.835 (10-24; $21.06 for 1-9), its product page 2026-11-23 |
| PE42540G-Z | 4 | 9 | $11.95 | $108 | 1046-1167-1-ND | Digi-Key 310 at $11.951 (10-; $15.12 for 1-9), its search page 2026-11-23 |
| LFCV-1450+ | 4 | 9 | $7.81 | $70 | 3157-LFCV-1450+CT-ND | Digi-Key 4,902 at $7.81 (1; $7.49 at 50), its search page 2026-11-25, read through a summary: check before ordering.  Mini-Circuits direct about $6.25 |
| ADL5904ACPZN-R7 | 4 | 9 | $6.58 | $59 | 505-ADL5904ACPZN-R7CT-ND | Digi-Key 26,898 at $6.58 (10-; $8.49 for 1-9), its product page 2026-11-23 |
| B39162B8666L210 | 6 | 13 | $1.74 | $23 | B39162B8666L210CT-ND | Digi-Key 120 at $1.742 (10-; $2.14 for 1-9), its search page 2026-11-23 |

## Short at JLCPCB on the day

- C42389461 HoYH0805-3/4W-50mR-1% (R494,R495,R496,R498): 2 in stock, 97 needed
- C779410 TLV9064IPWR (U501): 3 in stock, 32 needed
- C2220908 GJM1555C1H4R6WB01D (C2305,C3305): 0 in stock, 220 needed
- C4989717 LFCG-1800+ (FL2304,FL2403,FL3304,FL3403): 1 in stock, 8 needed
- C186700 LP5907MFX-2.8/NOPB (U901): 21 in stock, 28 needed

## By order size: 1, 2, 5, 20 assembled boards wanted

Each column is ordered as JLCPCB takes it: at least 2 assembled, the bare boards the smallest of JLCPCB's quantities that holds them.  The parts are bought at that column's quantity (its price break, attrition and minimum buys); the setup, stencil and feeder fees are once an order; shipping is the same range throughout (more boards weigh more: read the cart).

| | 1 wanted (ordered as 2) | 2 wanted | 5 wanted | 20 wanted |
|---|---:|---:|---:|---:|
| bare boards ordered / assembled | 5 / 2 | 5 / 2 | 5 / 5 | 20 / 20 |
| bare boards (model) | $45-142 | $45-142 | $45-142 | $102-311 |
| assembly fees | $475 | $475 | $502 | $640 |
| parts at JLCPCB | $538 | $538 | $1137 | $3746 |
| consigned parts and fee | $421 | $421 | $980 | $3782 |
| parts fitted by hand | $8 | $8 | $21 | $82 |
| duty (35 %) and shipping | $546-594 | $546-594 | $965-1013 | $2948-3036 |
| **total** | **$2033-2178** | **$2033-2178** | **$3649-3794** | **$11300-11598** |
| per assembled board | $1017-1089 | $1017-1089 | $730-759 | $565-580 |

- short at JLCPCB for 1 wanted: C42389461 HoYH0805-3/4W-50mR-1% (R494,R495,R496,R498): 2 in stock, 97 needed; C779410 TLV9064IPWR (U501): 3 in stock, 32 needed; C2220908 GJM1555C1H4R6WB01D (C2305,C3305): 0 in stock, 220 needed; C4989717 LFCG-1800+ (FL2304,FL2403,FL3304,FL3403): 1 in stock, 8 needed; C186700 LP5907MFX-2.8/NOPB (U901): 21 in stock, 28 needed
- short at JLCPCB for 2 wanted: C42389461 HoYH0805-3/4W-50mR-1% (R494,R495,R496,R498): 2 in stock, 97 needed; C779410 TLV9064IPWR (U501): 3 in stock, 32 needed; C2220908 GJM1555C1H4R6WB01D (C2305,C3305): 0 in stock, 220 needed; C4989717 LFCG-1800+ (FL2304,FL2403,FL3304,FL3403): 1 in stock, 8 needed; C186700 LP5907MFX-2.8/NOPB (U901): 21 in stock, 28 needed
- short at JLCPCB for 5 wanted: C42389461 HoYH0805-3/4W-50mR-1% (R494,R495,R496,R498): 2 in stock, 97 needed; C779410 TLV9064IPWR (U501): 3 in stock, 32 needed; C2220908 GJM1555C1H4R6WB01D (C2305,C3305): 0 in stock, 220 needed; C4989717 LFCG-1800+ (FL2304,FL2403,FL3304,FL3403): 1 in stock, 20 needed; C186700 LP5907MFX-2.8/NOPB (U901): 21 in stock, 28 needed
- short at JLCPCB for 20 wanted: C42389461 HoYH0805-3/4W-50mR-1% (R494,R495,R496,R498): 2 in stock, 102 needed; C779410 TLV9064IPWR (U501): 3 in stock, 32 needed; C2220908 GJM1555C1H4R6WB01D (C2305,C3305): 0 in stock, 220 needed; C29788849 LFCG-360+ (FL2101,FL3101): 28 in stock, 40 needed; C4989717 LFCG-1800+ (FL2304,FL2403,FL3304,FL3403): 1 in stock, 80 needed; C3308714 S0911-46R (SH711,SH712,SH713,SH714): 193 in stock, 480 needed; C186700 LP5907MFX-2.8/NOPB (U901): 21 in stock, 28 needed
