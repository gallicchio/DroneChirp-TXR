# Line 4: C4989717 Mini-Circuits LFCG-1800+ (FL2304, FL2403, FL3304, FL3403)

Research only (2026-12-18, 12:17-12:22 PST). Stock and prices from JLCPCB's parts API through the private
`build/rc3/a24s/s1/rtools/jlc_api.py`; datasheets that JLCPCB holds are in `build/rc3/a24s/s1/datasheets/` (text copies in
`datasheets/txt/`). Mini-Circuits data sheets have three pages: page 1 an overview, page 2 the electrical
specifications and the typical-data table, page 3 the pad connections, the outline and PL-429. "s2p" below means the
vendor's S-parameter files already in the repo (`sim/integrated_filters/<MPN>/`, -55, +25 and +125 C), read with a
small script (dB only, no sim). Figures marked 65 C are interpolated between the +25 and +125 C files, as
`sim/integrated_filters/chains.py` does for the 65 C zone (`chains.py:51` T_ZONE, `chains.py:115-135`).

**Bottom line.** There is no drop-in. The same MPN exists under three more codes, but all are clones
(HenryTech HT-/HY-, JIEYING JY-) with no S-parameters and, for two of them, no datasheet; they are class (c). The
genuine Mini-Circuits parts in the same GE0805C-2 case on the same PL-429 layout (so the board's footprint fits them
unchanged) are all class (b) at best:
- **LFCG-1700+ (C4989808, 54 in stock)** is the only one usable in **row C** and also fits **row D**. One part type
  could cover all four places (8 needed). Its vendor files are in the repo.
- **LFCG-1575+ (C4989936, 91 in stock)** works for **row D only**. Its vendor files are in the repo.
- **LFCG-2000+ (C6078730, 12)** and **LFCG-2250+ (C2683449, 1387)** could work for **row D only**. The repo has no
  vendor file for either, so the sims can't load them yet.

## A. What the part does on this board

- **Refs and count.** `mfg/release/DroneChirp-TXR_revB_bom.csv:56` lists FL2304, FL2403, FL3304 and FL3403, footprint
  MiniCircuits_GE0805C_PL-429. That is four a board, 8 for two assembled boards; JLCPCB adds no attrition
  (lossNumber 0).
- **Placement and nets** (`hardware/checks/netlist.net`):
  - FL2304 and FL3304 are the last part of **row C**:
    - IN (pin 1) comes from the third B8666's pad 9: nets Net-(FL2303-CELL) and Net-(FL3303-CELL);
    - OUT (pin 2) goes to SW2's throw: ROW_AC_OUT to U207.23, and ROW_BC_OUT to U307.2.
  - FL2403 and FL3403 are the last part of **row D**:
    - IN comes from the second LFCV-1450+'s OUT: Net-(FL2402-OUT) and Net-(FL3402-OUT);
    - OUT goes to ROW_AD_OUT (U207.18) and ROW_BD_OUT (U307.7).
- **Pins** (`gen/pintables.py:2215-2228`, the `_filter2` table): IN 1 is the datasheet's pad 8, OUT 2 is pad 4, and
  GND 3 is pads 1, 2, 3, 5, 6 and 7. The part is "bi-directional".
- **Row D's chain is D-7, not D-6.** The BOM has two LFCV-1450+ ahead of it (`bom.csv:57`: FL?401 and FL?402), and so
  do `sim/as_laid_rows.py:53` (ROWBAND "D": ("D1500", "D-7")) and `tools/make_rows_revb.py:12`.
  `gen/parts.py:163` and `gen/sch_bands.py:11` still say "D-6": stale text, and the likely source of the brief's
  "D-6".
- **Row C, chain C-7** (`chains.py:879-881`): hp650 (LC), three B8666, then the LFCG-1800+.
  - **Masks** (`chains.py:859-860`):
    - pass 650-1450 and 1750-1875 MHz;
    - stop 1559-1610 MHz at 25 dB, 2.5-3.7 GHz at 40 dB, 0.5-500 MHz at 40 dB.
  - The LC fit also aims at return loss of 12 dB or better over 650-1875 MHz (`chains.py:868-869`, FIT "C650").
  - **The LFCG's job:** the pass band's top (1750-1875 MHz) and the 2.5-3.7 GHz stop band. It also gives most of
    the row's own rejection from 3.7 to 12 GHz.
  - **Stored results:** `sim/integrated_filters/results.json` C650/C-7, "span": 2.5-3.7 GHz is 47.9 dB nominal; the
    300-board Monte Carlo gives p2.5 44.2 and **worst 43.49 dB against 40 asked**. GNSS is 22.73 dB nominal and 20.65
    worst against 25 asked: already short by design, and `docs/DETAILS.md:289` accepts it.
- **Row D, chain D-7** (`chains.py:888-890`): hp200, LFCV-1450+, LFCV-1450+, then the LFCG-1800+.
  - **Masks** (`chains.py:861-862`):
    - pass 200-1450 MHz;
    - stop 1559-1610 MHz at 25 dB, 1700-2900 MHz at 40 dB, 2.5-3.7 GHz at 30 dB, 0.5-150 MHz at 30 dB.
  - **The LFCG's job.** `chains.py:855` says the LFCG-1800+ "covers the LFCV's re-entry at 2.3-2.6 GHz". In my rough
    estimate (twice one LFCV's |S21| in dB, no mismatch, from `sim/integrated_filters/LFCV-1450+/LFCV-1450+.s2p`) the
    two LFCVs alone give about 49.7 dB over 1.7-2.9 GHz and 43 dB over 2.5-3.7 GHz. Over 3.7-8 GHz they give only
    about 4-15 dB, because the LFCV comes back there. In row D, then, the LFCG mainly sets the 3.7-12 GHz rejection.
  - **Stored results:** `results.json` D1500/D-7 gives 1700-2900 MHz 68.87 dB nominal and 67.61 MC worst against 40;
    2.5-3.7 GHz 74.25 nominal and 64.79 worst against 30.
- **3.7-12 GHz** (`sim/tx_path_12g.py:636-637`, STOP_BANDS and PASS):
  - **S2-1** (`docs/SIMULATION_PLAN.md:134`), the binding spec: the path at least **40 dB** below the row's mean
    pass-band level on the worst Monte Carlo board.
  - **S2-2** (`docs/SIMULATION_PLAN.md:142-146`), a goal: each row's own rejection at least **30 dB**, with D-7 at 6-8
    GHz the known exception.
  - **RC3's latest run** (`build/tx_path_12g_a23s514.json`, board build/rc3/finish/f_a24s_r10s514):

    | Row | Row's own rejection, MC worst | Path suppression, MC worst |
    |---|---|---|
    | C | 42.8 dB or more (5-6 GHz, channel A) | 65.8 dB or more |
    | D | 29.1 (5-6 GHz) and 28.4 (6-8 GHz) in channel A; 27.8 (6-8 GHz) in channel B. Already under the 30 dB goal | 81.6 dB or more |

- **How the sims pick the part.**
  - `chains.ltcc(name)` loads `sim/integrated_filters/<name>/*.s2p` (`chains.py:115-120, 187-190`).
  - The chain names the part by MPN (`chains.py:879-890`).
  - `as_laid_rows.py` and `tx_path_12g.py` take the rows from `build/filter_rows_revb.json`, written by
    `tools/make_rows_revb.py`.
  - `tx_path_12g.py`'s `setup()` finds in-line parts by footprint value through `gen/bank.py:77` INLINE_PARTS.

  A substitute therefore needs its own vendor directory in `sim/integrated_filters/`, a chain entry, an
  INLINE_PARTS key, a `gen/parts.py:162` entry and a `gen/pintables.py:2222` tuple. These are notes for whoever makes
  the change; nothing was edited here.
- **The board's footprint** (`hardware/lib/DroneChirp.pretty/MiniCircuits_GE0805C_PL-429.kicad_mod:192-226`, made by
  `gen/footprints.py:359-386`, read off PL-429 at 160 px/mm per `gen/footprints.py:37-44`):
  - **RF lands:** 0.98 x 0.34 mm at x = +-1.20, so 0.71-1.69 mm from the centre.
  - **Six ground lands:** 0.36 x 0.98 mm at x = -0.65, 0 and +0.65, y = +-0.885, so 0.395-1.375 mm from the centre.
  - Nine 0.45/0.25 mm vias.

## B. Candidates

Stock and prices were read on 2026-12-18. "Read" is the API cache's timestamp; `date` said 12:17:33 at the first
query and 12:21:50 at the last. Prices are per piece in USD, JLCPCB's componentPrices breaks. Every candidate is
Extended, so each new part type adds one Extended line.

| Code | MPN (maker) | Stock (read) | Price breaks | Package (API) | Datasheet |
|---|---|---|---|---|---|
| C4989717 (current) | LFCG-1800+ (Mini-Circuits) | **1** (12:13:52; again 1 at 12:21:51) | 1+ 3.8767, 10+ 3.2859, 30+ 2.9344, 100+ 2.578, 500+ 2.4152, 1000+ 2.3404 | SMD-8P,2x1.2mm | repo `datasheets/revb/LFCG-1800+.pdf` (REV. B, ECO-007606) |
| C5333270 | HT-LFCG-1800+ (HenryTech) | 13 (12:17:49) | 1+ 6.9136, 10+ 5.9761, 30+ 5.1591, 100+ 4.679 | "SMD" | s1 `HT-LFCG-1800__C5333270.pdf`, 1 page |
| C51036635 | JY-LFCG-1800+ (JIEYING) | 200 (12:17:53) | 1+ 3.8539, 10+ 3.3087, 30+ 2.9832, 100+ 2.6561, 500+ 2.5047, 1000+ 2.4364 | SMD-8P,2x**1.3**mm | **none** (the API gives no datasheet URL) |
| C56640742 | HY-LFCG-1800+ (HenryTech) | 30 (12:17:54) | 1+ 0.9261, 10+ 0.7503, 30+ 0.6624, 100+ 0.5762, 500+ 0.5241, 1000+ 0.4964 | SMD-8P,2x1.2mm | **none** (the API gives no datasheet URL) |
| **C4989808** | **LFCG-1700+ (Mini-Circuits)** | **54** (12:17:43; again 54 at 12:21:53) | 1+ 5.1445, 10+ 4.4024, 30+ 3.9613, 100+ 3.5154, 500+ 3.3103, 1000+ 3.2176 | SMD-8P,2x1.2mm | s1 `LFCG-1700__C4989808.pdf` (ECO-007606) |
| C4989936 | LFCG-1575+ (Mini-Circuits) | 91 (12:17:59) | 1+ 4.1989, 10+ 3.5593, 30+ 3.1785, 100+ 2.7928, 500+ 2.6154, 1000+ 2.5357 | SMD-8P,2x1.2mm | s1 `LFCG-1575__C4989936.pdf` |
| C6078730 | LFCG-2000+ (Mini-Circuits) | 12 (12:17:46) | 1+ 4.2689, 10+ 3.6537, 30+ 3.2875, 100+ 2.9181, 500+ 2.7472, 1000+ 2.6707 | SMD-8P,2x1.2mm | s1 `LFCG-2000__C6078730.pdf` (REV. B, ECO-007606) |
| C2683449 | LFCG-2250+ (Mini-Circuits) | 1387 (12:21:16) | 1+ 4.378, 10+ 3.7172, 30+ 3.325, 100+ 2.9279, 500+ 2.7456, 1000+ 2.6626 | SMD-8P,2x1.2mm | s1 `LFCG-2250__C2683449.pdf` |

**The search.** An MPN search for "LFCG-1800" and "LFCG1800" returned only the first four codes. I also swept JLCPCB's
in-stock "Ceramic Filters" (177 hits) and "RF Filters" (the first 500 of 853) for 0805/2x1.2 mm low-pass parts.
- Near a 1.7-2.4 GHz edge, the only genuine parts are the Mini-Circuits LFCGs above.
- The other 2x1.2 mm in-stock parts are TDK, Murata, Sunlord and Walsin 2.4 GHz band-pass, diplexer or low-pass
  parts. They have other pad maps (3-10 pads) and other functions, and none matches PL-429's 8-pad map.
- Other LFCGs in stock are too high to make row C's 2.5-3.7 GHz stop: LFCG-2500+ (C879874, 50), LFCG-2850+ (C879872,
  80) and LFCG-3000+ (C4989784, 255). I did not evaluate them further.

### B.1 Electrical comparison: datasheet figures (typical unless "min"/"max")

| Part | Pass band, IL typ/max | 3 dB | Spec stop band (min/typ) | Power | Temp | Case | Source |
|---|---|---|---|---|---|---|---|
| LFCG-1800+ | DC-1800, 1.1 / 2.2 dB | 2030 | 2450-2900 20/40; 2900-7000 35/47; 7000-10000 -/35 | 5.5 W @25 C, derate to 1 W at 125 C | -55..+125 C | GE0805C-2 | repo pdf p.2 (case p.1-2) |
| LFCG-1700+ | DC-1700, 0.9 / 1.8 dB | 2025 | 2400-2800 20/30; 2800-8000 35/50; 8000-13000 -/35 | 5.5 W, same derating | -55..+125 C | GE0805C-2 | s1 pdf p.2 (case p.1-2) |
| LFCG-1575+ | DC-1575, 0.9 / 1.8 dB | 1850 | 2175-2400 20/30; 2400-7000 40/50; 7000-12000 -/35 | 5.5 W, same | -55..+125 C | GE0805C-2 | s1 pdf p.2 |
| LFCG-2000+ | DC-2000, 1.0 / 1.7 dB | 2350 | 2850-3300 20/40; 3300-7500 40/52; 7500-13500 -/28 | 5.5 W, same | -55..+125 C | GE0805C-2 | s1 pdf p.2 |
| LFCG-2250+ | DC-2250, 1.2 / 2.0 dB | 2500 | 2800-3600 20/30; 3600-8000 35/50; 8000-15000 -/30 | 5 W @25 C, derate to 2.5 W at 85 C | **-40..+85 C** | GE0805C-2 | s1 pdf p.2 |
| HT-LFCG-1800+ | DC-1800, 1.3 / 2.2 dB | table says "1240" (sic) | 2450-2900 20 min; 2900-7000 35; 7000-8500 30; 10000 20 | 5.5 W @25 C, derate to 1 W at 125 C | -55..+125 C | not named; outline A-G as GE0805C | s1 pdf p.1 (one page) |
| JY-LFCG-1800+, HY-LFCG-1800+ | unknown | unknown | unknown | unknown | unknown | unknown | no datasheet |

Each Mini-Circuits typical table (p.2) is in line with its spec. Points from the tables:
- **LFCG-1700+:** 1700 MHz 0.91 dB, 2025 MHz 3.33, 2400 43.51, 2500 39.17, 2800 55.91, 8000 41.89, 10000 35.78,
  13000 30.38 dB.
- **LFCG-2000+:** 2400 MHz 3.29 dB, **2550 11.05**, 2700 24.35, 2850 43.53, 5000 72.15, 7500 52.03, 10000 36.88 dB.
- **LFCG-2250+:** **2500 MHz 3.05 dB**, 2650 13.79, 2800 36.02, 3600 41.21, 6000 52.50, 10000 40.34, 12500 30.67 dB.

**The HT clone's one-page table is internally inconsistent:**
- a 3 dB "Freq. Cut-Off" of 1240 MHz for a part that passes DC-1800;
- a return loss of "1.3" dB typical.

Its plots show the insertion loss back to about -20 dB by 8 GHz, against about 40 dB at 8.5 GHz for the genuine part
(repo pdf p.2 table: 8500 MHz 39.96 dB).

### B.2 Electrical comparison from the vendor .s2p files in the repo

Computed by me from `sim/integrated_filters/<MPN>/<MPN>_Plus25degC.s2p` and `_Plus125degC.s2p`. Insertion loss (IL)
is -S21. "Worst" is the smallest attenuation in the band. RL is the worse of S11 and S22. These are the part alone,
not the row.

| Part, T | 1 dB / 3 dB (MHz) | IL 1450 / 1750 / 1875 MHz | IL 1559 / 1610 | Worst 2.5-3.7 GHz | 3.7-5 | 5-6 | 6-8 | 8-10 | 10-12 GHz | RL 200-1450 / 650-1875 |
|---|---|---|---|---|---|---|---|---|---|---|
| LFCG-1800+, 25 C | 1706 / 2018 | 0.69 / 1.10 / 1.51 | 0.78 / 0.84 | 41.3 | 55.9 | 52.9 | 40.9 | 36.2 | 33.4 | 18.1 / 16.3 |
| LFCG-1800+, 65 C | 1662 / 2004 | 0.75 / 1.19 / 1.64 | 0.85 / 0.92 | 41.4 | 55.9 | 53.7 | 41.2 | 36.4 | 33.4 | 18.0 / 16.1 |
| LFCG-1700+, 25 C | 1754 / 2015 | 0.66 / 0.99 / 1.39 | 0.74 / 0.78 | 39.0 | 52.0 | 52.4 | 41.9 | 35.6 | 30.9 | 18.3 / 18.3 |
| LFCG-1700+, 65 C | 1701 / 1999 | 0.73 / 1.10 / 1.55 | 0.81 / 0.87 | **39.2 (-2.2)** | 52.0 (-3.9) | 52.3 (-1.4) | 41.7 (+0.5) | 35.7 (-0.7) | **31.0 (-2.4)** | 18.3 / 18.3 |
| LFCG-1575+, 25 C | 1572 / 1847 | 0.80 / 1.68 / **3.91** | 0.97 / 1.09 | 50.2 | 50.3 | 57.4 | 41.4 | 36.8 | 33.0 | 16.9 / **9.6** |
| LFCG-1575+, 65 C | 1520 / 1828 | 0.89 / 1.90 / **4.61** | 1.08 / 1.21 | 50.2 (+8.8) | 50.2 (-5.7) | 57.7 (+4.0) | 41.2 (0) | 36.8 (+0.4) | 33.1 (-0.3) | 16.9 / **8.9** |

The bracketed changes are against the LFCG-1800+ at 65 C. The repo has no vendor file for LFCG-2000+, LFCG-2250+ or
any clone. Edge tempco (`sim/integrated_filters/README.md` sections 2.1-2.2, from the temperature files): LFCG-1800+
-171 ppm/C, LFCG-1700+ -182, LFCG-1575+ -245.

### B.3 Land pattern against the board's footprint

- **The genuine parts.** Every Mini-Circuits candidate's datasheet names case style **GE0805C-2** (p.1-2) and the same
  **Suggested PCB Layout (PL-429)** (p.3). The pad connections are identical (INPUT 8, OUTPUT 4, GROUND 1,2,3,5,6,7),
  and so is the outline: A 2.00, B 1.25, C 0.95, D 0.35, E 0.30, F 0.30, G 0.65 mm. The PL-429 drawing on p.3 of
  LFCG-1700+ is the same drawing as on LFCG-1800+ p.3 (I checked it visually).
- **A numeric check.** The LFCG-2250+ data sheet (p.3) gives the GE0805C-2 land pattern in figures:

  | | Data sheet | Board |
  |---|---|---|
  | Land pitch (G) | 0.65 | 0.65 |
  | Land width (L) | 0.35 | 0.36 (ground lands), 0.34 (RF) |
  | Ground land length (M) | 1.00 | 0.98 |
  | Across the RF lands (J) | 3.40 | 2 x 1.69 = 3.38 |
  | Across the ground lands (K) | 2.80 | 2 x 1.375 = 2.75 |

  (mm, to within the data sheet's +-0.002 in)
- **So the board's footprint fits LFCG-1700+, -1575+, -2000+ and -2250+ unchanged.** No pin or footprint change is
  needed.
- **HT-LFCG-1800+:** its page shows the same pad map and outline letters, and a "Suggested PCB Layout" for its board
  CG-2012 that is a copy of PL-429's drawing. Its body is not named as GE0805C.
- **JY-LFCG-1800+ and HY-LFCG-1800+:** the only data are the API's package strings, "2x1.3mm" and "2x1.2mm". Land
  pattern and pad map are **unknown**.

## C. Pre-order and global sourcing for C4989717

**The API's fields** (raw; the same at both reads, 12:13:52 and 12:21:51):

| Field | Value |
|---|---|
| stockCount | 1 |
| canPresaleNumber | 1 |
| preMinPurchaseNum | 3 |
| minPurchaseNum | 1 |
| lossNumber | 0 |
| estimateDate | None |
| componentSource | "shop" |
| shopCostPrice | 13.56352 |
| isBuyComponent | 1 |
| allowPostFlag | True |
| buyComponentPrices | 1+ 3.7344, 10+ 3.1653, 30+ 2.8267, 100+ 2.4834, 500+ 2.3266, 1000+ 2.2545 |
| dataManualUrl | empty (the datasheet came from the repo) |

The response envelope's `presaleTypeList` is `[]`.

**What the fields seem to mean:**
- **canPresaleNumber is not a factory pre-order quantity.** It equals stockCount on seven of the eight codes read
  here (54/54, 91/91, 200/200, 30/30, 13/13, 1387/1387, 1/1; LFCG-2000+ shows 11 against 12). It reads as "units
  available to reserve now". That is an inference, not something the API states.
- **shopCostPrice** is 3.2-3.6 times the 1-piece list price on every Mini-Circuits code here, for example 13.56
  against 3.8767. **The API does not say what it is** (currency, per piece, or a global-sourcing price).
- **The API does not give a pre-order lead time** (estimateDate is None) **or any pre-order or Global Sourcing price.**
  So, for the current part, I could not determine:
  - whether JLCPCB will pre-order or global-source more LFCG-1800+;
  - when they would arrive;
  - what that adds to the cost.

  That needs the JLCPCB Parts Manager screen.

**What the repo documents** (`sim/integrated_filters/README.md` section 8.1, read 2026-11-23; not re-checked):
- **Global Sourcing:** "normally 9-20 business days", users report 1-4 weeks, a markup with no published fee, the
  supplier's MOQ, and filters may draw 3-30 % duty.
- **Consigned parts:** ship to the Hong Kong warehouse, 2 % handling (minimum $10), a refundable duty/VAT deposit, a
  2-business-day price review, and "2-5 weeks before the parts show In Warehouse".
- **The order waits.** Every sourced or consigned part must be "In Warehouse" before the PCB+PCBA order can be placed.
- **One part number can't mix sources freely.** For one part number, only (public stock + pre-order) or (Global
  Sourcing + consigned) can be combined.
- **Other sellers.** Mini-Circuits direct was $5.86 (README section 2.2, 2026-11-23), and Digi-Key showed a 12-week
  lead in a search snippet.

## D. Proposed class for each candidate

Several rows below call for the same three sims. Each loads the substitute's vendor .s2p, so the part first needs a
directory in `sim/integrated_filters/`.
- **Row reruns:** `sim/integrated_filters/chains.py` (band C650 or D1500, chain C-7 or D-7, with the substitute in
  the LFCG's place) and `sim/as_laid_rows.py`. Pass bars: the masks above (`chains.py:859-862`).
- **The 12 GHz rerun:** `sim/tx_path_12g.py`, against S2-1 and S2-2.

| Candidate | Row C (FL2304, FL3304) | Row D (FL2403, FL3403) |
|---|---|---|
| HT-LFCG-1800+ C5333270 | **(c).** An unverified clone (`docs/research/JLC_PARTS_SURVEY.md:22-23`). No S-parameters, so no sim can include it. Its one-page table is self-contradictory. Its stated 10 GHz rejection (20 dB) and its plot are well under the genuine part's. Only 13 in stock against 8 | **(c)**, the same reasons |
| JY-LFCG-1800+ C51036635 | **(c).** A clone with no datasheet, so specs and land pattern are unknown; the package reads 2x1.3 mm | **(c)** |
| HY-LFCG-1800+ C56640742 | **(c).** A clone with no datasheet. Its price ($0.93 against $3.88) gives no reason to believe it is equivalent | **(c)** |
| **LFCG-1700+ C4989808** | **(b).** Same case, layout and pins. In the 1750-1875 MHz pass band it has slightly less loss (-0.09 dB at 65 C) and better RL (18.3 against 16.1 dB). At 2.5-3.7 GHz it gives 2.2 dB less rejection: the row's MC worst there is 43.49 dB against 40 asked, so my rough estimate is about 41.3. That is not a sim, and the margin is thin. At 3.7-12 GHz the row's own MC worst (about 43-45 dB on RC3's run) drops by up to about 4 dB, which is still above S2-2's 30 and far above S2-1. Rerun the three sims above for C-7 | **(b).** Near-identical to the LFCG-1800+ over 5-8 GHz (-1.4 dB at 5-6, +0.5 at 6-8). Row D is already under S2-2's 30 dB goal there (28-29 dB), so the rerun must show it is no worse than today. Rerun the three sims above for D-7 |
| LFCG-1575+ C4989936 | **(c).** Its 3 dB edge (1850 MHz typ, p.2; 1828 MHz at 65 C by the s2p) is inside row C's 1750-1875 MHz pass band: 4.6 dB at 1875 MHz and RL 8.9 dB, below the fit's 12 dB | **(b).** Pass band 200-1450 costs +0.14 dB at 1450 MHz (65 C) and RL 16.9 dB. It is better at 2.5-3.7 GHz (+8.8 dB) and at 5-6 GHz (+4.0 dB, row D's weakest S2-2 band), and worse at 3.7-5 GHz (-5.7 dB, where row D has 57 dB MC worst). Tempco -245 ppm/C. Rerun the three sims above for D-7 |
| LFCG-2000+ C6078730 | **(c).** Only 11.05 dB at 2550 MHz typ (p.2), and its spec guarantees 20 dB only from 2850 MHz. The row's other parts are a high-pass and three GNSS notches. With an LFCG that alone gives 41.3 dB there, the row reaches 47.9 dB at 2.5-3.7 GHz. Nothing in the repo suggests those parts can make up the ~30 dB the 40 dB mask would then need | **(b), blocked.** The LFCVs carry 1.7-3.7 GHz in my rough estimate. Its tables show more rejection than the LFCG-1800+ at 5-7.5 GHz. But the repo has no vendor .s2p (`sim/integrated_filters/` has no LFCG-2000+), so chains.ltcc() can't load it: Mini-Circuits' S2P zip must be fetched first. Only 12 in stock against 4 for row D |
| LFCG-2250+ C2683449 | **(c).** 3.05 dB at 2500 MHz typ (p.2): the 2.5-3.7 GHz 40 dB mask fails for the same reason | **(b), blocked.** No vendor .s2p in the repo. Rated -40..+85 C (p.2): the zone's 65 C is inside, but it is a narrower rating than the LFCG-1800+'s. Spec 35 dB min at 3.6-8 GHz |

**No candidate is class (a).** None is the same part from Mini-Circuits under another code, and every same-footprint
genuine part has a different response, so each needs the rows rerun.

## Recommendation

1. **The simplest route is LFCG-1700+ (C4989808) for all four refs.** It is one line, with 54 in stock against 8.
   - **Cost:** at the 1-9 break, $5.1445 x 8 = $41.16 against $31.01 for the LFCG-1800+ (+$10.15). There is no new
     Extended line fee, because it replaces one.
   - **To use it:** add the vendor directory (the files already exist: `sim/integrated_filters/LFCG-1700+/`), swap it
     into C-7 and D-7, and rerun chains.py, as_laid_rows.py and tx_path_12g.py.
   - **The number to watch is row C's 2.5-3.7 GHz Monte Carlo worst against 40 dB.** My estimate is about 41.3 dB.
2. **If row C's margin comes out too thin,** keep the LFCG-1800+ for row C (4 needed, 1 in stock) by a JLCPCB pre-order
   or Global Sourcing, or by consigning parts bought from Mini-Circuits. The API gives no lead time or price for this
   (section C).
   - Row D can then take the LFCG-1700+ or the LFCG-1575+ (both class (b), both in stock).
   - That is two part types, so one more Extended line ($1.53 on Standard PCBA per README section 8).
3. **Don't use the clones** without measured S-parameters to 12 GHz.

## Unknowns

- **Pre-order and global sourcing for C4989717:** whether either is offered, the lead time and the added cost. The
  API's estimateDate is None and presaleTypeList is empty, and what shopCostPrice means is unknown.
- **The clones:** JY-/HY-LFCG-1800+ specs, land pattern and pad map (no datasheet), and every clone's S-parameters.
- **LFCG-2000+ and LFCG-2250+:** their S-parameters and temperature files (not in the repo).
- **The real effect of any substitute on the rows' Monte Carlo worst cases.** The deltas above are the part alone, from
  vendor files, not sim results.
- **The LFCV pair's 1.7-3.7 GHz rejection** is a rough dB-sum estimate (no mismatch). Row D's need for the LFCG below
  3.7 GHz is therefore an estimate.
