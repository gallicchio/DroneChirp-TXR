# Line 3: C2220908, Murata GJM1555C1H4R6WB01D (4.6 pF +-0.05 pF, C0G, 50 V, 0402, high-Q GJM): C2305, C3305

Research only, 2026-12-18. Stock and prices come from JLCPCB's parts API through the private
`build/rc3/a24s/s1/rtools/jlc_api.py`, which records when each answer was read (`date` at 12:20:39, 12:24:53 and
12:26:06 PST). Datasheet pages are PDF pages counted from 1 in the files under `build/rc3/a24s/s1/datasheets/`
(text copies are in `datasheets/txt/`).

**Verdict.** No drop-in (a) is in stock. Every 4.6 pF GJM code (W, B, C, G and D grades) and the ±0.05 pF parts from
other makers read 0. Two 4.6 pF high-Q 0402 parts are in stock, both at ±0.1 pF (B):
- **Yageo CQ0402BRNPO9BN4R6 (C1855288):** 7,520 in stock, $0.0114 each.
- **KEMET CBR04C469B5GAC (C600260):** 628 in stock, $0.2259 each.

Both keep the value and the footprint. On paper both match or beat the GJM's guaranteed Q and ESR. Only the
tolerance is looser, so both are class (b): they need a re-run of `sim/as_laid_rows.py` with C5 at ±0.1 pF. A nominal
estimate of my own (section A.6, not the repo's sims) puts the change at 0.25 dB or less, on a stop band with about
8.7 dB of margin on the worst board.

---

## A. The part's job

### A.1 Where it sits

- **The BOM:** `mfg/release/DroneChirp-TXR_revB_bom.csv:30` reads `4.6pF,"C2305,C3305",C_0402_1005Metric,C2220908`.
- **The netlist:** `hardware/checks/netlist.net:40607-40614` lists C2305 at 4.6pF, footprint `DroneChirp:C_0402_1005Metric`,
  LCSC C2220908, MPN GJM1555C1H4R6WB01D. C3305 is the same part in the other channel.
- **The nets** (the netlist's nets section). Each part is the series element between two ladder nodes:
  - C2305 runs from `Net-(C2303-Pad2)` {C2303.2, C2305.1, L2302.1} to `Net-(C2305-Pad2)` {C2305.2, C2307.1, L2303.1};
  - C3305 runs from `Net-(C3303-Pad2)` {C3303.2, C3305.1, L3302.1} to `Net-(C3305-Pad2)` {C3305.2, C3307.1, L3303.1}.
- **Its place in the filter.** It is **C5 of row C's `hp650` LC elliptic high-pass**: S C1 75p, PS L2 43n/C2 1.7p,
  S C3 5.6p, PS L4 16n/C4 5.6p, **S C5 4.6p (W)**, PS L6 10n/C6 150p, S C7 43p.
  - Source: `build/filter_rows_revb.json`, rows.C.chain[0].fitted[6].
  - Row C's chain is C-7: hp650 → B8666 ×3 → LFCG-1800+ (`sim/integrated_filters/chains.py:879-881`).
- **RC3 uses the same row C.** The RC3 run's rows file is identical
  (`build/rc3/runs/a24s_m2pt/build/filter_rows_revb.json`, row C equal to `build/filter_rows_revb.json`).

### A.2 Where the value comes from

- **The planned fit.** The 4.6 pF is chains.py's fit of hp650 with the integrated parts in place, snapped to
  JLCPCB stock:
  - `sim/integrated_filters/results.json`, bands.C650[0].lc.hp650.values.C5 = 4.6e-12;
  - parts.C5 = GJM1555C1H4R6WB01D / C2220908 / tolerance W;
  - fit cost 39.39 continuous, 39.64 snapped.
- **The as-laid refit does not touch row C.**
  - `sim/as_laid_fit.py:39` sets `ROWS = ("A", "B")`.
  - `build/as_laid_fit.json` holds only A-1 and B-1.
  - docs/TO_FETCH.md:65's phrase "(the as-laid refit)" therefore does not apply to this value. Its rule still stands:
    "a substitute must keep the value and the GJM's Q" (`docs/TO_FETCH.md:56-65`, S1e).

### A.3 Pass bars (as written in the repo)

**Row C's masks.** `chains.py:858-861`, `MASKS["C650"]`:

| mask | asked |
|---|---|
| pass 650-1450 MHz | none: reported, no bar |
| pass 1750-1875 MHz | none: reported, no bar |
| stop 1559-1610 MHz (GNSS) | ≥ 25 dB |
| stop 2.5-3.7 GHz | ≥ 40 dB |
| stop 0.5-500 MHz | ≥ 40 dB |

**How a part change is judged.** `sim/PATH_MODEL.md:1453-1467` (11.9.4) records the precedent: rows A and B's part
changes were "scored on the worst of 300 boards" with `as_laid_rows.py`, using EM pads and the built line.

Today's row C figures, in the masks' order:

| figure | source | 650-1450 | 1750-1875 | GNSS | 2.5-3.7 G | 0.5-500 M |
|---|---|---|---|---|---|---|
| planned span, nominal | results.json C-7 span | -4.43 | -4.17 | 22.73 | 47.9 | 46.97 |
| planned span, worst of 300 | results.json mc.span | -4.78 | -4.42 | 20.65 | 43.49 | 44.05 |
| as laid, EM pads, channel A, nominal | `build/as_laid_rows_empads_rec.json` (11.9.4's record; board build/rc_board_1125_2312) | -4.09 | -4.30 | 23.51 | 46.53 | 52.69 |
| as laid, EM pads, worst of 300 (A / B) | same file | -4.26 / -4.26 | -5.21 / -5.12 | 21.30 / 21.29 | 42.56 / 42.78 | 48.65 / 48.65 |

- **GNSS is already short.** The 1559-1610 MHz stop falls below its 25 dB on every record, before any change. That is
  set by the B8666s, not by C5.
- **No RC3-board as-laid row C was found.** A search of `build/rc3` to depth 6 found no `as_laid_rows` output. The
  newest records are dated 2026-11-26 (above, and `build/as_laid_rows.json` on build/podfix_s2h/FIX.kicad_pcb).

### A.4 How the sims model this capacitor: it is not modelled by MPN

- **Every C0G capacitor in the rows gets the same generic model, GJM or GRM alike:**
  - `sim/filters_bank.py:473-475`: `part_model` returns `rp.Capacitor(v)` for every capacitor;
  - `sim/rfparts.py:85-95`: `Capacitor(c, esl=0.30e-9, tand=1e-3)`, Z = 1/(jωC) + tanδ/(ωC) + jωL;
  - so Q = 1000 at every frequency, i.e. ESR 0.035 Ω at 1 GHz for 4.6 pF, and ESL 0.30 nH (SRF 4.29 GHz);
  - `sim/filters_lb.py:228` gives the GJM family ESL 0.30 nH.
- **The model is kinder than the real part.** Murata's own S-parameters for this part give 4× that ESR (A.5).
- **The Murata files are not used by the row sims.** The `.s2p`/`.mod` files under `datasheets/em_models/` are used
  only by `sim/gnss_splitter.py:47-67`.
- **So no row sim can tell a GJM from a GRM, Yageo or KEMET part.** The only part-specific input is the value and its
  tolerance.
- **How the Monte Carlo draws the tolerance.**
  - Each LC part is drawn uniform ±tol_rel (`chains.py:347-349`).
  - `sim/as_laid_rows.py:181` re-snaps each value with `FB.snap_one(..., band="any")`. That reads
    `build/filter_lb_values.json`, which holds GJM/GRM families only (`filters_bank.py:537`, with
    MIN_STOCK 1000 at `filters.py:200`). Its stock snapshot is from 2026-11-22T15:51, when GJM 4.6 W read 1,156.
  - So C5 is drawn at ±0.05 pF = ±1.09 % (`filters.py:194-195`, TOL_ABS W 0.05 pF).
- **Caveat for any re-run.** A ±0.1 pF substitute will not be picked up from its MPN. Set C5's tol_rel to 0.1/4.6 by
  hand: an entry in the stock file, or an override of `lc.parts`. Otherwise the re-run silently simulates the W grade.
- **The project's tolerance policy.**
  - `sim/PARTS_STABILITY.md:31-36`: the largest single-part effects are "capacitors at ±0.05 pF (the tightest GJM
    grade)", and the loose ±0.1 pF capacitors were tightened to ±0.05 pF.
  - `sim/filters_bank.py:519-521`: Jason's "--tight" rule, W (±0.05 pF) below 10 pF.
- **TC:** C0G, 0 ±30 ppm/°C (`sim/PARTS_STABILITY.md:77`).

### A.5 The current part's Q, ESR and SRF

**From the data sheet** (`GJM1555C1H4R6WB01D_C2220908.pdf`):
- **Tolerance and TC:** ±0.05 pF, 0 ±30 ppm/°C, 50 V, -55 to 125 °C (p1).
- **Size:** 1.0±0.05 × 0.5±0.05 × 0.5±0.05 mm, termination e 0.15-0.35, gap g 0.3 min (p1).
- **Q:** ≥ 400 + 20C = 492 at 1 MHz (p2, item 7).
- **ESR (GJM03/GJM15):** ≤ 300 mΩ for 1 < C ≤ 5 pF at 1.0 ±0.2 GHz (p3, item 17).

**From Murata's model file**, not the data sheet (`datasheets/em_models/Murata_GJM1555C1H4R6WB01D/...s2p`, series
mode; my reduction):

| | 650 MHz | 1.0 GHz | 1.89 GHz |
|---|---|---|---|
| ESR | 0.129 Ω | 0.138 Ω | 0.159 Ω |
| effective Q | 405 | 237 | 92 |

- **SRF:** 4.23 GHz (the .mod gives 0.24 nH of series L).
- **The GRM for comparison:** the closest GRM model in the repo, GRM1555C1H6R2WA01D, has 0.249 Ω at 1 GHz, about
  1.8× the GJM's.

### A.6 How much the filter can take: a nominal estimate (mine, not a repo sim)

**Method.** I re-ran the planned C-7 cascade from the repo's own code: `chains.chain_abcd`/`span_abcd`/`metrics` at
65 °C, nominal, no Monte Carlo, the lumped plan rather than the as-laid copper.
- The script is `/tmp/claude-1000/s/203780882573/scratchpad/l3/c5_sens.py`. It reads the repo and writes nothing to it.
- My baseline reproduces results.json to within 0.17 dB. Span: -4.42 / -4.17 / 22.69 / 48.07 / 46.93 against
  -4.43 / -4.17 / 22.73 / 47.9 / 46.97.

Span changes against that baseline:

| C5 change | 650-1450 worst | 650 MHz | 0.5-500 MHz stop | GNSS, 2.5-3.7 GHz | RL 1750-1875 in |
|---|---|---|---|---|---|
| ±0.05 pF (W corners) | ∓0.02 dB | ∓0.02 | ±0.13 | ≤0.01 | 22.0 ±0.2 |
| 4.5 pF (−0.1) | −0.04 | −0.04 | +0.25 | ≤0.01 | 22.3 |
| 4.7 pF (+0.1) | +0.03 | +0.04 | −0.25 | ≤0.01 | 21.7 |
| ±0.25 pF (C grade) | ∓0.11 | ∓0.1 | ±0.6 | ≤0.01 | 21.2-22.9 |
| loss: Murata GJM s2p for C5 | ≤0.01 | ≤0.01 | 0 | ≤0.02 | - |
| loss: GRM-level ESR (from the 6R2W s2p) | −0.03 | −0.02 | 0 | ≤0.04 | - |
| ESL 0.30 → 0.60 nH (SRF 4.3 → 3.0 GHz) | +0.04 | +0.04 | −0.16 | ≤0.04 | 22.0 → 19.3 |

**What it means.**
- **The value.** C5 mainly sets the depth of the 0.5-500 MHz stop: about 0.25 dB per 0.1 pF. The worst board's
  margin there is 8.65 dB (48.65 against 40).
- **Q and ESL** move every mask by ≤0.04 dB, and ≤0.16 dB with doubled ESL.
- **Limits of this estimate.** It is nominal, planned and lumped. It is not the repo's pass bar, which is the
  as-laid worst-of-300 run.

---

## B. Candidates at JLCPCB/LCSC

### B.1 What the searches found

**Searches** (JLCPCB API, 12:20-12:21):
- "GJM1555C1H4R", 53 hits;
- "4.6pF", 243 hits, and the same in stock only, 33 hits;
- "CBR04C46", 6 hits;
- "CQ0402" in stock, 174 hits;
- "CQ0402ARNPO9BN4R6", 0 hits.

**What they found.**
- **The same MPN under another code: none.** C2220908 is the only listing of GJM1555C1H4R6WB01D.
- **Every other 4.6 pF Murata code reads 0 in stock:**
  - GJM1555C1H4R6: BB01D (C2203336), CB01D (C2192937), GB01J (C22123972), DB01J (C22333400);
  - GCQ1555C1H4R6: WB01D (C2254839), BB01D, CB01D, DB01D;
  - GRM1555C1H4R6: WA01D (C5754810), CA01D, BZ01D, WZ01D; and GQM, GCM.
- **Only two 4.6 pF 0402 capacitors are in stock:** Yageo CQ0402BRNPO9BN4R6 and KEMET CBR04C469B5GAC.
  - The only other in-stock 4.6 pF capacitor is Taiyo Yuden TMK042CG4R6BD-W, an 01005.
  - No 4.6 pF part from Johanson, Kyocera AVX (04025J4R6…: 0 in stock), Samsung or Walsin is in stock.

### B.2 The candidates

**Needed for two assembled boards:** 4 placements, plus JLCPCB's lossNumber, with minPurchaseNum 1 for every
in-stock candidate. All are "Extended" (`componentLibraryType` "expand"), as is the current part, so the
Extended-part count does not change. None of these codes is already on the BOM (checked against
`mfg/release/DroneChirp-TXR_revB_bom.csv`).

| # | LCSC | MPN (maker) | value, tol | stock (read) | price breaks, USD | buy for 2 boards |
|---|---|---|---|---|---|---|
| 1 | C1855288 | CQ0402BRNPO9BN4R6 (Yageo, CQ "Hi Q") | 4.6 pF ±0.1 pF, NP0, 50 V | 7,520 (12:21:22) | 1+ 0.0114, 500+ 0.0091, 1500+ 0.0078, 10k+ 0.0070, 20k+ 0.0063, 50k+ 0.0059 | 4+10 = 14: $0.16 |
| 2 | C600260 | CBR04C469B5GAC (KEMET, HiQ-CBR) | 4.6 pF ±0.1 pF, C0G, 50 V | 628 (12:21:26) | 1+ 0.2259, 50+ 0.1802, 150+ 0.1605, 500+ 0.1361, 2500+ 0.1252, 5000+ 0.1187 | 4+8 = 12: $2.71 |
| 3 | C88894 | GJM1555C1H4R7WB01D (Murata) | **4.7 pF** ±0.05 pF, C0G, 50 V | 34,591 (12:24:54) | 1+ 0.0585, 200+ 0.0521, 600+ 0.0485, 2000+ 0.0464, 10k+ 0.0433, 20k+ 0.0424 | 4+4 = 8: $0.47 |
| 4 | C3868685 | GJM1555C1H4R5WB01D (Murata) | **4.5 pF** ±0.05 pF, C0G, 50 V | 4,357 (12:24:55) | 1+ 0.0544, 100+ 0.0437, 300+ 0.0383, 1000+ 0.0342, 5000+ 0.0310, 10k+ 0.0293 | 4+4 = 8: $0.44 |
| 5 | C1855336 | CQ0402ARNPO9BN4R7 (Yageo, Hi Q) | **4.7 pF** ±0.05 pF, NP0, 50 V | 5,525 (12:24:56) | 1+ 0.0282, 200+ 0.0223, 600+ 0.0191, 2000+ 0.0171, 10k+ 0.0155, 20k+ 0.0146 | 4+8 = 12: $0.34 |
| 6 | C161327 | GJM1555C1H4R7BB01D (Murata) | 4.7 pF ±0.1 pF | 7,165 (12:20:40) | 1+ 0.0181, 500+ 0.0144, 1500+ 0.0123, 10k+ 0.0111, 20k+ 0.0100, 50k+ 0.0094 | lossNumber not read |
| 7 | C882561 | GJM1555C1H4R5BB01D (Murata) | 4.5 pF ±0.1 pF | 20,504 (12:20:40) | 1+ 0.0328, 500+ 0.0326, 1500+ 0.0324, 5000+ 0.0323 | lossNumber not read |
| 8 | C3845983 | GJM1555C1H4R7GB01D (Murata) | 4.7 pF ±2 % (±0.094 pF) | 5,115 (12:20:40) | 1+ 0.0409, 200+ 0.0323, 600+ 0.0276, 2000+ 0.0248, 10k+ 0.0223, 20k+ 0.0209 | lossNumber not read |
| 9 | C85883 | GJM1555C1H4R7CB01D (Murata) | 4.7 pF ±0.25 pF | 6,644 (12:20:40) | 1+ 0.0238, 200+ 0.0189, 600+ 0.0162, 2000+ 0.0146, 10k+ 0.0127, 20k+ 0.0120 | lossNumber not read |
| 10 | C2203336, C2192937, C22123972, C22333400 | GJM1555C1H4R6 B / C / G / D grades | 4.6 pF | 0 (12:20:40) | (zero-stock listings) | none |
| 11 | C19867484 | CBR04C469A5GAC (KEMET) | 4.6 pF **±0.05 pF** | 0 (12:21:02) | 1+ 0.1843 … | none |
| 12 | C5754810, C2254839 | GRM1555C1H4R6WA01D; GCQ1555C1H4R6WB01D | 4.6 pF ±0.05 pF | 0 (12:20:47) | - | none |
| 13 | C3845463 | TMK042CG4R6BD-W (Taiyo Yuden) | 4.6 pF ±0.1 pF, **01005**, 25 V | 1,992 (12:20:53) | 1+ 0.0081 … | - |

### B.3 Specs against the current part, with data sheet pages

| spec | GJM1555C1H4R6WB01D (now) | Yageo CQ0402BRNPO9BN4R6 | KEMET CBR04C469B5GAC | GJM1555C1H4R7WB01D / 4R5WB01D |
|---|---|---|---|---|
| tolerance | ±0.05 pF (p1) | **±0.1 pF**: code "B" (p2, ordering code (2), 2.1-5.0 pF: A ±0.05, B ±0.1, C ±0.25, D ±0.5) | **±0.1 pF**: code "B" (p1, ordering table) | ±0.05 pF: W (catalog p120 lists GJM1555C1H4R7WB01#, 4.7 pF ±0.05 pF) |
| TC | C0G 0 ±30 ppm/°C (p1) | NP0 ±30 ppm/°C (p8, Table 7) | C0G 0 ±30 ppm/°C, -55 to 125 °C (p3) | C0G (same family; the 4R6W sheet p1) |
| rated V | 50 V (p1) | 50 V: code 9 (p2) | 50 V: code 5 (p1) | 50 V |
| Q, guaranteed | ≥ 400+20C at 1 MHz (p2) | ≥ 400+20C for C < 30 pF (p8, Table 7) | ≥ 400+20C for C < 30 pF, at 1 MHz (p3) | same as the GJM15 family (4R6W sheet p2) |
| ESR, guaranteed | ≤ 300 mΩ at 1 GHz, 1-5 pF (p3, GJM03/GJM15) | ≤ 300 mΩ at 1 ±0.2 GHz, 1 < C ≤ 5 pF (p10) | **not given as a limit** | ≤ 300 mΩ (the GJM15 family's limit, 4R6W sheet p3) |
| ESR / Q, typical | model file: 0.138 Ω, Q 237 at 1 GHz | **not published** | chart p5, 0402 **4.7 pF** curve, read by eye: about 0.11 Ω and Q about 300 at 1 GHz; about 0.13 Ω and Q about 230 at 1.2 GHz | no model in the repo for 4R7W/4R5W; GJM 4R9B's file gives 0.123 Ω, Q 249 at 1 GHz |
| SRF | model file 4.23 GHz | **not published** | chart p4 (0402 line, read by eye): about 3.2 GHz at 4.6 pF. KEMET's fixture is not Murata's de-embedded one, so the two are not directly comparable | 4R9B model file 4.03 GHz |
| body | 1.0×0.5×0.5 mm ±0.05, e 0.15-0.35, g ≥ 0.3 (p1) | 1.0±0.05 × 0.5±0.05, L2/L3 0.15-0.35, L4 ≥ 0.30 (p3, Table 1); T 0.5±0.05 (p8 reel table) | 1.00±0.05 × 0.50±0.05 × 0.50±0.05, band 0.25 +0.05/−0.10 (p6, Table 1; p3) | as the 4R6W |

### B.4 Land patterns against the board's footprint

**The board's footprint** is `C_0402_1005Metric` (`hardware/lib/DroneChirp.pretty/C_0402_1005Metric.kicad_mod:119-131`;
C2305 on `hardware/DroneChirp-TXR.kicad_pcb` from line 53204):
- two 0.56 × 0.62 mm roundrect pads at ±0.48 mm;
- so: gap 0.40 mm, pad length along the part 0.56 mm, pad width 0.62 mm, pad centre 0.48 mm from the part's centre,
  1.52 mm overall.

| source | gap | pad length | pad width | centre to pad centre |
|---|---|---|---|---|
| **board** | 0.40 | 0.56 | 0.62 | 0.48 |
| Murata GJM15, reflow (GJM spec sheet p22, "2. Land Dimensions", Table 1) | a 0.3-0.5 | b 0.35-0.45 | c 0.4-0.6 | 0.325-0.475 (derived) |
| KEMET IPC-7351, density A / B / C (CBR sheet p9, Table 3) | 0.28 / 0.28 / 0.28 (derived: 2C−Y) | Y 0.72 / 0.62 / 0.52 | X 0.72 / 0.62 / 0.52 | C 0.50 / 0.45 / 0.40 |
| Yageo CQ | not published in the data sheet | - | - | - |

- **Against Murata.** The board's pads are 0.11 mm longer and 0.02 mm wider than Murata's GJM15 range. The gap is
  inside it.
- **Against KEMET.** The board's pads sit inside KEMET's IPC A-C envelope (length between C and B, width at B,
  centre between B and A). The gap is 0.12 mm wider than IPC's.
- **Every candidate fits.** All are 1.0 × 0.5 mm bodies with 0.15-0.35 mm terminations, the same as the GJM15 the
  land already carries. No candidate needs a footprint change.

---

## C. Pre-order / global sourcing for the current part (C2220908)

**The API's fields, read twice** (12:13:51 by the coordinator's query, and 12:26:07 with `--refresh`): identical.

| field | value |
|---|---|
| stockCount | 0 |
| canPresaleNumber | 0 |
| preMinPurchaseNum | 220 |
| minPurchaseNum | 220 |
| lossNumber | 4 |
| estimateDate | None |
| componentSource | "shop" |
| shopCostPrice | 0.13 |
| componentPrices | 1-99 $0.0512, 100-299 $0.0411, 300-999 $0.036, 1000-4999 $0.0321, 5000-9999 $0.029, 10000+ $0.0276 |
| buyComponentPrices | 1-99 $0.0493, 100-299 $0.0396, 300-999 $0.0347, 1000-4999 $0.0309, 5000-9999 $0.028, 10000+ $0.0265 |
| isBuyComponent | 1 |
| allowPostFlag | True |

The response's `presaleTypeList` is `[]`.

**What it costs.** A buy of the 220 minimum is 220 × $0.0411 = **$9.04** at componentPrices, or $8.71 at
buyComponentPrices. The board needs 4 + 4 = 8, so about $8.60 of it is the minimum buy's overhead.

**What the API does not say:**
- whether a pre-order or global-sourcing order is open for this code, beyond `isBuyComponent` 1;
- the lead time: `estimateDate` is None;
- what `canPresaleNumber`, `shopCostPrice` and `buyComponentPrices` mean. `shopCostPrice` 0.13 is 2.5-3.2× the
  listed prices; its unit and meaning are unknown.

**Patterns I see (inference, not documented):**
- **canPresaleNumber** reads a little under stockCount on in-stock codes (621 against 628 for C600260; 34,535
  against 34,591 for C88894). It may be stock less reservations.
- **preMinPurchaseNum** times the unit price at that quantity comes to $9.03-9.07 on every code read here (220, 992,
  40, 155, 207, 405 pieces). That fits a minimum line value of about US$9.
- **Stock seems to set minPurchaseNum.** For this out-of-stock code, minPurchaseNum equals preMinPurchaseNum (220).
  For the in-stock candidates it is 1.

---

## D. Proposed class for each candidate

| LCSC | MPN | class | reason |
|---|---|---|---|
| C1855288 | Yageo CQ0402BRNPO9BN4R6 | **(b)** | Same value, same 0402 body and land, Hi-Q series. Guaranteed Q (≥400+20C) and ESR (≤300 mΩ at 1 GHz) equal the GJM15's. Tolerance ±0.1 pF against ±0.05 pF; typical ESR and SRF not published. Re-run below. Best (b): 7,520 in stock, $0.16 for the order. |
| C600260 | KEMET CBR04C469B5GAC | **(b)** | Same value and land; HiQ-CBR. Same Q limit, and its typical ESR (4.7 pF chart) is at or below the GJM model's. Tolerance ±0.1 pF. 628 in stock; $2.71 for the order. Re-run below. |
| C88894 | GJM1555C1H4R7WB01D | **(b)** | Same family, Q, tolerance and land, but **4.7 pF**: a value change, which TO_FETCH S1e forbids without the owner's waiver. Estimate: 0.5-500 MHz stop −0.25 dB. Re-run below. |
| C3868685 | GJM1555C1H4R5WB01D | **(b)** | As C88894 at **4.5 pF**. Estimate: 650 MHz edge −0.04 dB, 0.5-500 MHz stop +0.25 dB. Re-run below. |
| C1855336 | Yageo CQ0402ARNPO9BN4R7 | **(b)** | 4.7 pF ±0.05 pF, Hi-Q: a value and maker change. |
| C161327, C882561, C3845983 | GJM 4R7B, 4R5B, 4R7G | (b), low priority | A value change and a looser tolerance together. Each is worse than the W part of the same value. |
| C85883 | GJM1555C1H4R7CB01D | (b), not recommended | 4.7 pF ±0.25 pF: about ±0.6 dB on the 0.5-500 MHz stop by my estimate. Against the project's tightening policy (PARTS_STABILITY.md:31-36). |
| C2203336, C2192937, C22123972, C22333400, C19867484, C5754810, C2254839 | 4.6 pF GJM B/C/G/D, KEMET A grade, GRM W, GCQ W | (c) | 0 in stock. The GRM also has about 1.8× the GJM's ESR (model files). |
| C3845463 | Taiyo Yuden TMK042CG4R6BD-W | (c) | 01005 (0.4 × 0.2 mm) on an 0402 land, and 25 V. |

**The re-run for every (b).**
- **Command:** `~/.local/micromamba/envs/em/bin/python sim/as_laid_rows.py --mc 300`. Its defaults are already the
  11.9.4 setup: `--pads em --line built`, with `--board hardware/DroneChirp-TXR.kicad_pcb`. Point it at RC3's
  release board if that is a different file.
- **Set C5's tolerance by hand** (A.4): 0.1/4.6 for a B part, or the new value for 4.5/4.7 pF.
- **Pass bars** (`chains.py:858-861`, judged on the worst of 300 boards as in `sim/PATH_MODEL.md:1465-1467`):
  - 0.5-500 MHz stop ≥ 40 dB;
  - 2.5-3.7 GHz stop ≥ 40 dB;
  - 1559-1610 MHz ≥ 25 dB, already short at 21.3 on the record; the bar there is "no worse";
  - pass bands 650-1450 and 1750-1875 MHz reported, with no bar.
- **For a value change:** `sim/integrated_filters/chains.py --mc 300` too, so results.json carries the new planned
  figures; `tools/make_rows_revb.py` then writes the new value into the rows file.

**No line-3 candidate is (a).** The only parts that would be (a), the same value at ±0.05 pF with GJM-class Q, all
read 0: KEMET CBR04C469A5GAC, Murata GRM/GCQ W, and Yageo CQ0402A…4R6, which is not listed at all.

---

## Recommendation

1. **To change nothing in the sims:** pre-order C2220908 at its 220 minimum, about $9.04 (lead time unknown), or
   consign the part.
2. **Otherwise take Yageo CQ0402BRNPO9BN4R6 (C1855288).** It is class (b): same value, same guaranteed Q and ESR as
   the GJM, ±0.1 pF.
   - The re-run is `as_laid_rows.py --mc 300` with C5 at ±0.1 pF.
   - My nominal estimate says ≤0.13 dB more spread on the 0.5-500 MHz stop, which has 8.65 dB of margin on the worst
     board.
   - KEMET CBR04C469B5GAC (C600260) is the second choice. It has published typical Q curves, but 628 in stock and
     about 20× the price.
3. **4.7 pF GJM W (C88894) only if the owner waives "keep the value"** (TO_FETCH S1e). It keeps the GJM's Q and the
   ±0.05 pF; my estimate is −0.25 dB on the low stop band.

## Unknowns

- **Yageo CQ0402:** typical ESR, Q against frequency, and SRF are not in the data sheet, which gives only the limits.
  It also gives no land pattern.
- **KEMET CBR:** the ESR, Q and SRF values are read by eye from log plots (p4, p5), and the 4.7 pF curve stands in
  for 4.6 pF. KEMET publishes no ESR limit.
- **The JLCPCB API:** the pre-order lead time, whether a pre-order is actually open for C2220908, and the meaning of
  canPresaleNumber, preMinPurchaseNum, shopCostPrice and buyComponentPrices (section C gives inferences only).
- **The RC3 board:** no as-laid run of row C was found. The newest records are dated 2026-11-26.
- **The estimate's limits:** my A.6 numbers are nominal, from the planned (lumped) model. They are not the repo's
  pass bar.
- **The lossNumber** for C161327, C882561, C3845983 and C85883 was not read: their full records were not fetched.
