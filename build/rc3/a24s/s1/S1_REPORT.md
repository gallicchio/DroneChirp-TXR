# S1: in-stock substitutes for RC3's five short BOM lines (agent 23f, 2026-12-18)

Preparation only. Nothing in the release changed: mfg/release/, hardware/, gen/ and the frozen release folder
n2s517r1_2026-12-18 are untouched. Nothing was uploaded or ordered, and nothing was committed. Every run happened in
scratch trees under build/rc3/a24s/s1/, which are copies with no symlinks into the repo, under agent 24's guard.py.
Every run had 0 guard refusals except matplotlib's ~/.config/matplotlib mkdir, which was refused and is harmless.

Base for every count below:
- Order: 5 bare boards, 2 assembled (mfg/cost_estimate.py's defaults).
- Netlist: rc3_11 (995 parts).
- Board: R1 (20138fa784f4).
- Stock and prices: JLCPCB's parts API with User-Agent kicad-release-tooling/1.0, read at the times given.
- "Needed": the quantity JLCPCB makes you buy, max(placements + lossNumber, minPurchaseNum).

## What JLCPCB is short on, and why

The short parts were read at 12:27:21-12:27:33.

| Line | Refs / board | Placements (2 boards) | Stock | minPurchaseNum | loss | Needed | Short because |
|---|---|---|---|---|---|---|---|
| C42389461 HoYH0805 50 mΩ | 5: R494 R495 R496 R498 R901 | 10 | 2 | 97 | 2 | 97 | stock below placements, and the minimum |
| C779410 TLV9064IPWR | 1: U501 | 2 | 3 | 32 | 0 | 32 | the minimum buy (stock 3 covers the 2 placements) |
| C2220908 GJM1555C1H4R6WB01D 4.6 pF | 2: C2305 C3305 | 4 | 0 | 220 | 4 | 220 | stock 0 |
| C4989717 LFCG-1800+ | 4: FL2304 FL2403 FL3304 FL3403 | 8 | 1 | 1 | 0 | 8 | stock below placements |
| C186700 LP5907MFX-2.8 | 1: U901 | 2 | 16 (21 at 09:20) | 28 | 0 | 28 | the minimum buy (stock 16 covers the 2 placements) |

The 50 mΩ line has five refs, not four. cost_estimate prints only the first four refs of a line (`refs[:4]`,
mfg/cost_estimate.py:147), so docs/TO_FETCH.md S1e lists four. The BOM line has all five.

Pre-order and global sourcing: the API does not say whether either is offered for any of the five, and it gives no
lead time and no price.
- estimateDate is null on all five, and presaleTypeList is empty.
- canPresaleNumber, preMinPurchaseNum and shopCostPrice are not documented. C186700's canPresaleNumber is -321, which
  looks oversold.
- JLCPCB's Parts Manager page would tell; the API does not.

## Results per line

The helper's research is in cands/line1..5_*.md and cands/candidates.json (67 candidates). Each has stock with its read
time, price breaks, the land pattern against ours, the pinout, and specs with datasheet pages. Datasheets are in
s1/datasheets/.

| Line | Drop-in (a) | (b): needs a sim rerun | Verdict |
|---|---|---|---|
| 1. 50 mΩ | **C5141277 RALEC LRE0805-2CR050F5** (4,396 at 12:27:23, $0.0508 at 1+, loss 4) or **C55469589 Walter STE0805MW75R050F** (4,000 at 12:27:22, $0.0477) | none needed | drop-in |
| 2. TLV9064 | **C2866123 TLV9064QPWRQ1** (1,883 at 12:27:25, $2.23 at 1+) | TLV9054IPWR C2057744 | drop-in |
| 3. 4.6 pF | **none** | C1855288 Yageo CQ0402BRNPO9BN4R6 (±0.1 pF, 7,520) | **no drop-in** |
| 4. LFCG-1800+ | **none** | C4989808 LFCG-1700+ (54 in stock) | **no drop-in** |
| 5. LP5907 | **C2861774 LP5907QMFX-2.8Q1** (489 at 12:27:27, $0.545 at 1+) | NCP161ASN280 / ADP150 | drop-in |

### The 50 mΩ: why RALEC over Walter (my call)

Both are (a): 50 mΩ, ±1 %, ±50 ppm/°C, alloy, 0805, and both land on our footprint. The worst dissipation is 0.2 W, in
R498 at the carrier's 2 A.

**C5141277 (RALEC, recommended):**
- It has its own datasheet.
- JLCPCB has a land drawing for it, R0805, the same pads as the fitted part's. So mfg/preview_check places all five
  shunts: 883 placements checked, as in the control.
- It is rated 0.5 W, which is 2.5× the worst case. Short-time overload is 4× rated for 5 s, i.e. 2 W (datasheet p2,
  JIS C 5201-1 4.13), which covers the 0.61 W at F401's trip.
- One documentation line goes stale: docs/CLAUDE_PCB_AUDIT.md:479 says "rated 750 mW". It is outside a codes-only
  patch, so it is left for the coordinator.

**C55469589 (Walter):**
- It matches every documented figure, including 0.75 W.
- JLCPCB has no datasheet for this code. The helper read the STE-series sheet through the sibling code C201254.
- JLCPCB has no land drawing for it either. footprint_check reports "nofp", so the five shunts drop out of the preview
  check: 878 placements checked, against 883.
- Whether JLCPCB places a part that has no drawing without a delay is unknown.

## The patches (gated drafts: BOM source only, LCSC code and MPN)

Base: gen/parts.py 9570926c4f11 and gen/pintables.py 972c7950be96, which equal the repo's working tree and HEAD.
Apply from the repo root with `patch -p1`.

| Patch | md5 | Changes |
|---|---|---|
| **patch/s1_abc_ralec.patch** (recommended) | 363321c37d89404c5b8e787ef05fbc57 | gen/parts.py "0.05 SNS" C42389461 → C5141277 (LRE0805-2CR050F5); "TLV9064" C779410 → C2866123 (TLV9064QPWRQ1); "LP5907-2.8" C186700 → C2861774 (LP5907QMFX-2.8Q1). gen/pintables.py PINS['TLV9064'] and PINS['LP5907'] part/lcsc (documentation only: no code reads them, by grep) |
| patch/s1_abc.patch (the Walter variant) | a34e7461da65626f3137a689bd960f93 | the same, with the shunt → C55469589 (STE0805MW75R050F) |

Each patch touches 2 files and 8 lines (16 -/+ lines). Values, footprints and symbols are unchanged: "LP5907-2.8" stays
the value string, because sim/pi/pdn.py and sim/thermal.py key on it. The MPN field moves with its code, because the
board's MPN field names what is fitted. The JLCPCB BOM has no MPN column, so only its LCSC column changes.

Not in the patches: mfg/jlc_rotation.py keeps its C186700 entry (270), which is now unused. The new code gets its 180
from its own drawing (below), so the old entry is harmless; delete it at the install if you like.

## Identity test (scratch trees; s1ctl.sh, s1pat.sh)

Each run: the rc3_11 schematic rebuilt, then `gen/board.py --sync-values` from that netlist on the tree's copy of the
release board, then copper_same against the release board (n2s517r1_2026-12-18/hw), then make_release's own main()
through bomcpl_driver.py.
- The driver stubs out the board-only gates (parity, proofs, DRC/pcb_check, pair_skew, launch_check), because the copper
  is proved unchanged separately.
- The driver still runs: Gerbers and drill, BOM, footprint_check, CPLs, preview_check, placement checks, fab notes and
  the cost estimate.

**Control (no patch), tree:**
- The schematic rebuilds with 0 ERC items. Against the frozen rc3_11 netlist, nlfields finds 0 field/value/footprint/
  node differences.
  - netlist_same finds 29 net-class differences (Default → DIFF 18, RF 10, Power 1). They come from gen changes since
    9c6c2d9 and are not S1's. No BOM/CPL output depends on them.
- sync: 0 footprints changed. copper_same: 15,795 items, 0 differ.
- Against the repo's mfg/release/:
  - Identical: BOM, both CPLs, the consigned and by-hand lists, PREVIEW_CHECK, PLACEMENT_CHECKS, excluded_from_assembly,
    IMPEDANCE_TABLE and PANEL_REQUEST.
  - The 16 Gerber/drill files are identical apart from creation dates.
  - Dates and labels only: COST_ESTIMATE, FABRICATION_NOTES, FOOTPRINT_CHECK and RELEASE_NOTES.

**Patched, s1_abc_ralec.patch (treeR):**
- The schematic rebuilds with 0 ERC items.
- nlfields against the control rebuild: 14 changes, all LCSC/MPN, on R494 R495 R496 R498 R901 U501 U901. Other
  differences: 0. Nets: 662 = 662.
- The board: sync changed 7 footprints. boardfields against the control board finds the same 14 LCSC/MPN changes and 0
  others (value, library id, side, position, angle, attributes and every other field).
- copper_same: 15,795 items, 0 differ.
- Gerbers and drill: 16 files, identical to the control's apart from creation dates. The board file differs only in
  the fields: md5 5ac3af0199dc in treeR, against the release's 20138fa784f4. That md5 is what FABRICATION_NOTES and
  IMPEDANCE_TABLE cite.
- BOM (170 lines): exactly 3 lines differ, in the LCSC column only:
  - `0.05,"R494,R495,R496,R498,R901",R_0805_2012Metric,C42389461` → `C5141277`
  - `TLV9064,U501,…,C779410` → `C2866123`
  - `LP5907-2.8,U901,SOT-23-5,C186700` → `C2861774`
- CPL (upload): exactly 1 row differs: `U901,40.0000,109.1000,Top,270` → `180`. The KiCad-native CPL is identical.
  - The rotation comes from the new code's own JLCPCB drawing. C2861774 is drawn as SOT-23-5_L2.9-W1.6, where C186700
    was drawn as TSOT-23-5, a quarter turn off, which is why it had its 270.
  - PLACEMENT_CHECKS says "read 180, predicted 180: AGREES". preview_check places all 883 checked placements on their
    pads and the right way round, 0 wrong, as in the control.
- footprint_check: `ok` for C5141277 (R0805), C2866123 (TSSOP-14_L5.0-W4.4) and C2861774 (SOT-23-5_L2.9-W1.6). The
  "worth a look" counts are the control's.

**Patched, s1_abc.patch (treeP, Walter):**
- Identical results, except that footprint_check reads `!! C55469589 … nofp`, so 878 placements are preview-checked
  against 883 ("worth a look: nofp" 11 → 12).

## The new shortage table and cost

One fresh read of JLCPCB's API, 2026-12-18 12:41:26-12:44:21 (s1cost.sh).
- treeR ran mfg/cost_estimate.py from an empty cache, so every code was fetched then.
- The control tree then ran from a copy of that cache.
- Both runs are in the same snapshot: tree/build/COST_ESTIMATE_s1.md and treeR/build/COST_ESTIMATE_s1.md.

Short at JLCPCB on the day (5 boards, 2 assembled):

| Code | Part | Refs | Stock | Needed | Control (release BOM) | Patched (s1_abc_ralec) |
|---|---|---|---|---|---|---|
| C42389461 | HoYH0805 50 mΩ | R494 R495 R496 R498 R901 | 2 | 97 | short | replaced: C5141277, 14 needed (10 + loss 4), 4,396 in stock |
| C779410 | TLV9064IPWR | U501 | 3 | 32 | short | replaced: C2866123, 2 needed, 1,883 in stock |
| C2220908 | GJM1555C1H4R6WB01D 4.6 pF | C2305 C3305 | 0 | 220 | short | **still short** |
| C4989717 | LFCG-1800+ | FL2304 FL2403 FL3304 FL3403 | 1 | 8 | short | **still short** |
| C186700 | LP5907MFX-2.8/NOPB | U901 | 16 | 28 | short | replaced: C2861774, 2 needed, 489 in stock |

Short lines by order size (cost_estimate's own "short at JLCPCB for N wanted"):
- Control: 5 lines at 1, 2 and 5 wanted. At 20 wanted, 7 lines: the five, plus LFCG-360+ and S0911-46R.
- Patched: 2 lines at 1, 2 and 5 wanted (C2220908, C4989717). At 20 wanted, 4 lines: C2220908, LFCG-360+ (28 in stock /
  40 needed), C4989717 (1 / 80) and S0911-46R (193 / 480).
  - LFCG-360+ and S0911-46R are not S1's five lines. They are short only at 20 boards.

Cost, 5 boards / 2 assembled:

| | Control | Patched |
|---|---|---|
| Parts at JLCPCB (165 lines) | $538 | $517 |
| Total | $2033–2178 | $2005–2150 |
| Per assembled board | $1017–1089 | $1002–1075 |

- The patch saves $28 overall, $21 of it in parts: the three forced minimum buys go away (97 + 32 + 28 pieces).
- The new codes cost about $0.71 (14 × $0.0508), $4.46 (2 × $2.2313) and $1.09 (2 × $0.5453) at their 1+ breaks.
- The number of Extended lines is unchanged at 134, so the assembly fees are the same.

The Walter variant (treeP, 12:30, from the copied cache) gives the same totals, $517 and $2005–2150.

## (b) reruns, named, not run

| Line | Candidate | Sim | Bar | Rough cost |
|---|---|---|---|---|
| 3 | C1855288 Yageo 4.6 pF ±0.1 pF | `sim/as_laid_rows.py --mc 300` on the release board, with C5's tolerance set to 0.1/4.6 (as_laid_rows.py:181, where the tolerance is set by hand; otherwise it quietly simulates ±0.05 pF) | MASKS["C650"] (sim/integrated_filters/chains.py:858-861), worst of 300 boards: 0.5–500 MHz stop ≥ 40 dB (8.65 dB margin on the worst board today), 2.5–3.7 GHz stop ≥ 40 dB, GNSS 1559–1610 ≥ 25 dB (already 21.3 on record: "no worse") | circuit-level only (cached EM pads and touchstones, no field solver), one process: ≤ 0.5 core-h (not timed) |
| 4 | C4989808 LFCG-1700+ in C-7 and D-7 | (1) `sim/as_laid_rows.py --mc 300 --rows-file` pointing at a copy of build/filter_rows_revb.json with the LFCG-1700+ (its vendor directory sim/integrated_filters/LFCG-1700+/ exists); (2) `sim/tx_path_12g.py --mc 300 --jobs 2`; (3) only if they fail, `chains.py --mc 300`, which REFITS the LC values (a value change) | the same row masks (chains.py:859-862); row C 2.5–3.7 GHz worst against 40 dB is the one to watch (the helper estimates ~41.3 dB); tx_path_12g ≥ 40 dB 3.7–12 GHz | (1) ≤ 0.5 core-h; (2) measured 6 min wall on 2 jobs on s514 (2026-12-16 22:16–22:22), ~0.2 core-h; (3) not timed. If rows 3/4 are re-judged: bank_path A/B --mc 300, ~6 min each (R1, 07:03/07:09) |
| 2 | (fallback only) TLV9054IPWR C2057744 | `sim/spice/heater_pm.py` with a TLV9054 model (none held; only TLV9062_ti/tlv9062.lib) | phase margin ≥ 45° (sim/PATH_MODEL.md:3575) | minutes |
| 5 | (fallback only) NCP161ASN280 / ADP150AUJZ-2.8 | `sim/pi/pdn.py --board pod --only +2V8_GNSS` with the source model changed (pdn.py:256-263 picks it by value string) | \|Z\| ≤ 7 Ω to 10 MHz at each LNA feed (sim/pi/cases_pod.py:232, 239) | minutes |

For lines 3 and 4, the no-sim route is to keep the current part by pre-order or global sourcing (lead time and price
unknown: see above), or to consign it.
- Line 3: 220 × about $0.041 ≈ $9.04 at the forced minimum.
- Line 4: 8 LFCG-1800+ from Mini-Circuits.

## Notes and findings outside the five lines

- **docs/TO_FETCH.md S1e:**
  - It lists four shunt refs; there are five, with R901.
  - It says the 4.6 pF is "the as-laid refit". The helper finds it is chains.py's planned fit (results.json; build/
    filter_rows_revb.json row C hp650 C5, tol W).
- **gen/parts.py:163 and gen/sch_bands.py:11** name row D's chain D-6; it is D-7 (the helper).
- **U501 runs four heater loops, not three** (gen/parts.py:95's description says three; the helper).
- **The LP5907's ±2 % is specified from VIN = VOUT + 1 V = 3.8 V.** This board feeds it 2.97–3.47 V. This was already
  true of the fitted part and is the same for the drop-in.
- **The helper's outside requests:**
  - Two went to ti.com: tlv9064-q1.pdf, and C2866123's dataManualUrl, which points there. Both used User-Agent
    kicad-release-tooling/1.0 only, with no Referer.
  - Everything else went to jlcpcb.com through the private rtools copies.
  - The helper's line-3 estimate imported repo sim code and rewrote the git-ignored
    sim/__pycache__/filters_lb.cpython-314.pyc.
- **The repo's tools/jlc_api.py rewrites its whole cache file on every query.** The shared cache is 218 MB, so a
  `cost_estimate --refresh` rewrites it about 165 times, roughly 37 GB of writes on md0. My first fresh read did this in
  a scratch copy (my mistake, stopped after 49 queries, PGID 195008). It was redone from an empty cache.
