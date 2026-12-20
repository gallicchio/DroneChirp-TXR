# E19: the router keeps the fast groups' spacing (ECP5 layout agent 25, 2026-12-19)

Rule v2 (DECISIONS 2026-12-19 15:24):
- In2/In5 stripline: different fast groups on one layer keep at least 0.5 mm edge to edge (-48 dB at 22 mm).
- F/B microstrip: 0.5 mm only for parallel runs up to 3 mm; longer runs need 1.0 mm.
- Exempt: within 2 mm of a net's own pads (the escapes), and crossings on other layers.

All line numbers below are ECP5 0207c6e (`gen/`), unpatched unless marked "patched".

## 0. Key points

1. **Scope.** The patch keeps the gap between **different fast groups** (rule v2 as ruled). It does not keep it
   from every other net. A fast-to-all clearance would also push fast lines 0.5 mm off every pad, GND via, supply
   line and other signal on the same layer. That costs far more, and the 2-D solve doesn't call for it: it is
   pair-to-pair coupling. Section 2.4 gives the reasons and what fast-to-all would take.
2. **Mechanism: twin class grids.**
   - For each track class a fast search uses (fine, thin, mid, mid2, pair), the grid keeps a second obstacle grid,
     `fg:<class>`, with the same half width.
   - Every item stamps the twin with its base cells, so the twin reads exactly like the base grid.
   - A fast group's track (outside 2 mm of its own net's pads) stamps the twin with its cells grown to
     GAP + the half width.
   - Only fast searches read the twins. Around each fast search, `Router.fg_exempt` takes the group's own grown cells
     back out of the twin (the partner leg, and the same group across its DC blocks). Within 2 mm of the searching
     net's own pads it makes the twin read as its base. When the search ends, every changed cell is put back to its
     saved value.
   - Base grids, non-fast nets and every flag-off path stay as they are now.
3. **Covered:** every search a fast net makes.
   - routing.route_net and route_between;
   - pairs._field, _fanout and _join;
   - the coupled centreline, in route_coupled_once: the centre cells, _centreline, _hard_grids and _crossed;
   - negotiate.neg_route_net, including its soft grids.

   That reaches the lanes stage (planned_lanes → route_coupled), the coupled pass (coupled_pairs), the old pass
   (route_power → route_net) and the negotiation. Fixed planned copper is placed by geometry, not by search. It does
   not keep the gap itself, but its tracks stamp grown twin cells, so every later fast search keeps the gap from
   them.
4. **F/B length rule.** A grid A* can't measure how long it has run beside another group, so the router can't apply
   a length-dependent gap.
   - Recommended: the router keeps 0.5 mm on F/B too (`DRONECHIRP_FAST_GAP_FB` defaults to the GAP), and the check
     enforces the 3 mm / 1.0 mm rule. The e19 pairgap.py has an "F/B LENGTH RULE" section for this.
   - `DRONECHIRP_FAST_GAP_FB=1.0` is there if a ruling prefers the router to hold 1.0 mm on F/B at any length. It
     roughly doubles the F/B copper that must move (section 7).
5. **Cost.**
   - Plan stage: e13p's copper is already at least 0.5 mm apart everywhere, even counting runs of any length. So the
     lanes are unconstrained in practice.
   - Router stage: s4 has 34.8 mm (17 runs) and s6 has 42.0 mm (21 runs) of fast copper within 0.5 mm of another
     group, counting runs of any length. That is about 1.3 % of their ~3000 mm of fast copper.
   - By the far-side-room estimate, 31.4 mm (s4) and 38.6 mm (s6) of that has room to shift where it is.
   - The 3.3 mm per board without room is on F.Cu at the FPGA's SerDes escapes (RX0/TX0/RX1, x 35-40, y -5..0). That
     copper is in the ball field but more than 2 mm from its own balls.
   - Memory: about 94 MB more for 5 twin grids. Build time: one capsule raster per fast track, plus 5 more stamp keys
     per item. Measure both on the first flag-on build.
6. **Patch.** e19/patches/e19_fast_gap_draft.patch, **md5 15a66026**, behind `DRONECHIRP_FAST_GAP=<mm>` (default 0 =
   off). The flag-off identity build is in section 9.

## 1. The fast groups

gen/fastgap.py (new, patched) holds GROUPS. It copies e14/e17/pairgap.py's `G` (the coordinator's list):

- Q0, Q2, CLK_SM, DCLK, REF_MON, DLY_OUT;
- OUT0/REFCLK, OUT1/P2C_CLK, OUT2, OUT3/REFCLK1;
- TX0-2, RX0-2 (with G0/G1_MUX and SM_Q);
- LOOP0/1, INJ0/1, SQ.

A group is one signal: both legs, plus both sides of its DC blocks. Nets match by short name
(`net.split("/")[-1]`), as pgdump.py writes them. pairgap's `--extended` groups (GX) are not in the router list.
Adding a group is one line in GROUPS.

## 2. How the grid works now

### 2.1 Class grids and stamps

- `router.Grid` keeps one reference-counted `array("H")` per (router layer, width class): router.py:75
  `self.g = {(L, c): ... for L in range(NL) for c in CLS}`.
- The classes are half widths: router.py:34-36 (`fine` 0.0635, `thin` 0.075, `mid` 0.1, `mid2` 0.15, `wide` 0.2,
  `fat` 0.4, `vin` 0.8, `via` 0.225, `svia`).
- `pair` (0.31) is added only with DRONECHIRP_PAIR_ROUTER=pairs (router.py:42-45). It is the coupled router's
  centreline class.
- `Grid.obstacle(shape, layers, clear)` (router.py:165-172) gives, for every class c, the cells within
  `clear + CLASSES[c]` of the shape on each layer. A track of class c is legal wherever its cell reads 0.
- `CLEAR` = 0.16 (router.py:27). The grid edge band is stamped into every class at init (router.py:86-92).
- A search reads one class grid: `grid = [self.g[(L, cls)] ...]` (router.py:218), blocked when `gl[kk]` is set
  (router.py:334).
- A via needs its cell free in the via class on every layer, and free in the track class on the new layer
  (router.py:358-370).
- Start and goal cells come from `router.fit` (router.py:448), which also reads `g[(L, cls)]`.

### 2.2 The Router's items

- Every pad, track, via and footprint copper graphic is an `Item` made by `Router._item` (routing.py:129-139):
  - `clear = max(clear, self.net_clear.get(net, 0.0))`;
  - `stamp = self.g.obstacle(shape, layers, clear)`;
  - `self.g.add(stamp)`.
- Pads are stamped once, in `load_pads` (routing.py:214-313; the pad `_item` call is at 293), before any copper.
  Then tracks (`track`, routing.py:455) and vias (`via`, 472).
- `lift(net)` / `drop(net)` (141, 174) subtract / add a net's stamps around its own search, so a net never blocks
  itself.
- A net's search class comes from `cls_for(net, width) = width_class(width + 2 * extra(net))` (routing.py:125). Here
  `extra = net_clear - CLEAR` (121).

### 2.3 Why Router.net_clear can't serve pairs

routes.build sets `R.net_clear` before `load_pads` (routes.py:8204, VIN 0.2; 8205-8215, SPACING_HS). A net with a
clearance gets two things:

- its own copper stamps that clearance in every class (`_item`);
- its own searches run one class wider (`cls_for`).

Both apply to its partner leg as much as to anyone. Leg P's copper stamps 0.5, and leg N's search is 0.34 wider, so
N stays at least 0.5 + 0.34 from P. That is what SPACING_HS's "Not for pairs: a net's clearance applies to its partner
leg too" (routes.py:8208) says.

The classes are also too coarse to widen by 0.34:
- `width_class(0.12 + 0.68)` is `fat` (0.40);
- `width_class(0.20 + 0.68)` is `vin` (0.8), which would keep a 0.2 mm leg 0.86 mm from everything.

### 2.4 The options, and the decision

Ways to get a foreign-only clearance:

1. **Per-group grids** (each group sees the others at 0.5): 21 groups × 5 classes × 18.9 MB (5 layers × 2 bytes ×
   801 × 2356 cells). Too much memory.
2. **Per-search keep-outs** built from the other groups' copper (as pairs._fanout does for the In2 rule, pairs.py:1016-1032):
   - correct, but re-rasterizes all fast copper (~3000 mm) at every fast search;
   - class-dependent, since the reach is gap + the searching track's half width;
   - `keep` holds centres for every class at once.
3. **Twin class grids, swapped around each search** (chosen). One extra grid per class a fast search uses (5 × 18.9
   MB). Exact per class. The partner exemption is a bounded edit of the cells the group's own copper grew. See
   section 3.

**Fast-to-all versus fast-to-other-fast.** The task wording ("every other net's copper") reads wider than rule v2
("between different fast groups"). I implemented rule v2. Fast-to-all would need:
- every item of every net to stamp its twin at the gap (a second shape raster at a wider radius for all of the
  board's items, not just the fast tracks);
- the fast groups' base stamps at the gap, so that non-fast searches keep away too;
- a third grid for the escape exemption, because the base would then hold the fast copper's grown cells.

It would also move fast lines 0.5 mm off every GND via, pad and supply track. That is not crosstalk, and the 2-D
solve only covers pair-to-pair coupling. If the coordinator wants fast-to-all, it is the same patch shape with those
three additions.

## 3. The twin grids (patched)

### 3.1 router.py

- `TWIN = {c: "fg:" + c}` for the classes in `fastgap.TWIN_OF` that exist. `BASE_OF` is the inverse.
  `CLASSES[twin] = CLASSES[base]`.
- Both maps are empty with the flag off.
- The twins are **not** in `CLS`, so `width_class`, `_merge_close_vias`'s neck classes (routing.py:1008) and
  `_poly_item`'s loop (routing.py:574) never see them.
- `Grid.__init__` copies each base grid into its twin after the edge bands.
- `Grid.obstacle` adds `out[(L, twin)] = out[(L, base)]`: the same list object, so no extra raster and no extra
  memory for the cells.

### 3.2 Stamping: routing.Router._fg_twin, called from _item for `what == "track"` only

- Pads, vias and footprint copper don't grow: pads lie inside their own escapes, and vias are outside the rule (as
  in pairgap).
- For a fast group's track, the samples every half pitch farther than ESC from every pad of **its own net** form
  "far runs".
- For each far run and twin class, the patch takes the cells within `gap(L) + reach(c) + hw` of the run's centreline
  (`_capsule_cells`, one pass over the run's box):
  - `gap(L)` is GAP on In2/In5/In4 and GAP_FB on F/B, by layer name (stack.ROUTER).
  - `reach(c)` is `CLASSES[c]`, except for `pair`, where it is `fastgap.PAIR_REACH`: 0.29 on F/B (0.20/0.151 legs)
    and 0.21 inner (0.12/0.151). The base 0.31 is sized for the 6-layer 0.22 legs and would add 0.02-0.10 mm.
- The twin stamp becomes `base + (grown − base)`. The extra cells are kept in `Router.fg_extra[item index]`.
- `_kill` subtracts the whole stamp, so the grown cells too. An item stamped again since (`fatten` routing.py:1358,
  routes._widen 4823) has twin list == base list, and `fg_exempt` / `_fg_counted` skip it.

### 3.3 Searching: Router.fg_cls and Router.fg_exempt

- `fg_cls(net, cls)` gives the twin for a fast group's net and leaves any other net alone. A fast search in a class
  with no twin is counted in `fg_no_twin` and printed at the end of the copper stage.
- `fg_exempt(nets, cls, lifted)` runs right after `lift(net)`:
  1. **Mates:** for every net of the searching nets' groups that is not lifted, it decrements the twin at each of the
     net's grown cells (only where the count is above 0).
  2. **Escapes:** for each cell within ESC of the searching nets' own pads where the twin differs from its base, it
     sets twin = base.
- Every write is saved as `(array, cell, old)`, the same entry shape own_via_guard uses (routing.py:714-753), and
  `restore_novia` (755) puts them back in reverse order.
- The save/restore is exact because nothing writes a class grid inside the window:
  - route_net: lift → fit_cells → own_via_guard → (coarse map, search) → restore → drop. `lay` comes after drop.
  - route_between: the same.
  - pairs._field: lift → Dijkstra → drop.
  - pairs._fanout: lift → route → drop. It edits `keep[1]` temporarily, not a class grid.
  - pairs._join: the same as _fanout.
  - negotiate.neg_route_net: lift → search → drop.
  - The three centreline windows of section 4.
- With the window open, a fast search of group G in twin `t` (base `c`) sees:
  - inside E (the escape cells): exactly the base grid, so every net at CLEAR;
  - outside E: the base cells of everything, plus the grown cells of every **other** group's fast tracks outside
    their own escapes.

  That is rule v2 with pairgap's two-sided escape test (a sample near its own pad, or the nearest B point near B's
  pad).

### 3.4 Unit tests (pcbnew stub, no KiCad)

e19/test/fg_unit.py (15 checks) and fg_pair.py (2 checks), with the flag on. They check:
- grown versus base cells, no growth inside the escapes, and the reach;
- the partner leg routes at the grid's clearance;
- another group keeps the gap; a non-fast net keeps only CLEAR;
- fg_exempt's escape and mate cases;
- every grid is the same cell for cell after each search and after route_coupled.

In fg_pair.py, TX1 is laid coupled between RX1 and TX0 on F, 1.2 mm apart:
- flag off: straight through at 0.375 mm;
- flag on: round TX0 at 0.524 mm.

## 4. The coupled router (lanes and coupled pass)

- **Where it is called:**
  - planned_lanes, routes.py:7349, calls `PR.route_coupled(..., corridor=boxes)` at 7407, before the power stage
    (plan_and_route 3995);
  - coupled_pairs (7494) → `_coupled_one` (7476) → route_coupled (7480), in autoroute (7593).
- **Legs and fan-outs.** `_field` (pairs.py:477), `_fanout` (981) and `_join` (1052) take `R.fg_cls` and open
  `fg_exempt((net,), cls, (net,))` after `R.lift(net)`, closing it before `R.drop(net)`.
- **Centreline.** route_coupled_once (pairs.py:1242) works out `pc = R.fg_cls(P, PAIR_CLS)` once. When that is a
  twin, the pair reads it in three windows of `fg_exempt((P, N), pc)`. Nothing is lifted there, because P and N are
  in the grid; the group's own grown cells, P's and N's included, come out, and the escapes are P ∪ N's pads.
  - **W1:** around `_hard_grids` (originally pairs.py:1128, called at 1279). It copies the twin and subtracts each
    rip-up-able item's cells as they count inside the window: base cells, plus grown cells outside E unless the
    item belongs to the pair's group (`_fg_counted`, patched). So the soft walls never undercount hard copper.
  - **W2:** per grow, around the centre-cell choice (1331, `g.g[(L, pc)]`) and the margins loop with
    `_centreline(..., pc=pc)` (full_pg, originally 570). The block is re-indented into try/finally; there is no
    other change.
  - **W3:** around `_crossed` (1393). It names a rip-up-able net by the cells `_fg_counted` gives.
  - The `_field` calls (which lift and drop P/N) stay outside W2, so the windows never nest.
- **Flag off:** `pc = PAIR_CLS`, `pcl = "pair"`, `fg = None`. `_hard_grids` / `_crossed` run their old code with the
  literal "pair", and `_centreline` reads `PAIR_CLS` as before.
- **Lane corridors** (`corridor_keep`, pairs.py:273) and the In2 rule (`in2_keep`, 298) are untouched. They read
  `keep` and items, not class grids.
- **Fixed planned copper** is placed by geometry, not searched:
  - `pair_lines_by_plan` (routes.py:474, tested by `_clear_of` 982 at width/2 + CLEAR);
  - revb_copper, rf_lines_by_plan, the BGA escapes (digital_copper).

  It does not keep the gap itself. Its tracks do stamp grown twin cells, so every later fast search keeps the gap
  from them. On e13p, pairgap finds no planned run under 0.5 mm at any length. I recommend pairgap stay the plan
  check, rather than making `_clear_of` refuse planned lines.

## 5. The escape exemption

- **Which pads.** "Own pads" means the pads of the track's **own net**, as pairgap.py does (its `padarr[n]`). It is
  not the group's pads.
- **Positions** come from `routes.Pads.xy` (`B(pad.GetPosition())`, routes.py:92), the same points pgdump.py writes.
  Before R.pads exists, the pad items' shape centres are used.
- **Stamp side.** A track grows only along its part more than ESC from its own net's pads. This is pairgap's
  "nearest B point within ESC of a pad of that B net" side.
- **Search side.** Within ESC of the searching net's own pads, the twin reads as its base. This is pairgap's "sample
  within ESC of its own pads" side. Both sides use centre distances, as pairgap does.
- **Pair centreline.** The escapes are P ∪ N's pads around the centre cell. A leg lies OFF (0.14-0.18 mm) from the
  centre, so near the edge of an escape the router may be 0.18 mm stricter or looser than the check.
- `DRONECHIRP_FAST_GAP_ESC` overrides the 2.0 mm.

## 6. Sites left at the base class (no gap), and other limits

- **routes.bridge_width_step** (3714, `cls_for` + lift; the In2 lines widened to 0.28 mm over the bridges) tests its
  wider piece at CLEAR only. The new piece's stamp is grown, so later searches still keep away. A widened fast line
  can come up to 0.055 mm closer than the gap to copper laid before it.
- **Other non-fast sites:** routes.py:5107 (a pin's via route), 6896 (the heater lines), 4342 / 5303 (power hops and
  feeds), railplan's rail pass, and `_merge_close_vias`' neck (routing.py:1007: base classes only, a 2-cell neck at
  a merged via).
- **walled.py** (off by default): its occupancy grids now include the twin keys (patched, so it can't hit a KeyError).
  But it doesn't exempt mates in its occupancy, and nets it lifts out of the grid would make `fg_exempt` decrement
  cells that aren't there. Treat DRONECHIRP_REWORK_WALLED=1 with the flag on as untested.
- **negotiate:** both the hard grid and the soft arrays get the exemption (`fg_exempt(..., soft=(S.counted, soft,
  S.get(base)))`), so a partner leg isn't priced as a victim. Not yet run on a routed board.
- **Vias** are outside the rule, as in pairgap. FAST_VIA_BAN / FAST_HALO (routes.py:3303, 3331) still keep fast vias
  off other nets' In2 lines.
- **stamps.capture** (DRONECHIRP_STAMPS) draws a failed fast search from the twin without the exemption, so it shows
  the partner as blocking. Debug pictures only.

## 7. The F/B length rule

- **Router.** A per-layer gap is exact and cheap, because a track's stamp is per layer. A **length**-dependent gap
  isn't possible in this A*:
  - the search state is (layer, cell), plus direction in the centreline;
  - whether a cell at 0.6 mm from TX0 is legal would depend on how many cells of the path so far ran within 1.0 mm
    of that group.

  That needs per-neighbour run length in the state, a different search.
- **The check** does it instead. e19/pairgap.py's second pass runs at FB_GAP (1.0) on F/B and lists every run longer
  than FB_MAX (3 mm).

| board | F/B runs < 1.0 mm over 3 mm (the rule) | F/B runs < 1.0 mm, any length (router at 1.0) |
|---|---|---|
| e13p | 0 | 2, 3.2 mm |
| e14e | 0 | 2, 3.2 mm |
| s4 | 3, 10.4 mm | 10, 21.4 mm |
| s6 | 2, 6.8 mm | 12, 22.6 mm |

- **Recommendation:** GAP_FB = 0.5 (the default), with the length rule as a campaign check (no new F/B long run),
  because:
  - a router-wide 1.0 mm on F/B moves about twice the copper;
  - F/B fast copper is mostly escapes near chips, where the TIGHT cases already are.

## 8. What it costs

### 8.1 Copper the rule would move

The router keeps the rule at any length, so the right measure is pairgap at `--min 0`: out/pairgap_any_*.txt.

| board | runs < 0.5 mm (any length) | mm | runs > 1 mm (pairgap's report) |
|---|---|---|---|
| e13p (plan) | 0 | 0 | 0 |
| e14e (plan, site D) | 1 | 22.9 | 1, 22.9 (OUT0/OUT3, In2) |
| s4 (routed) | 17 | 34.8 | 30.2 mm |
| s6 (routed) | 21 | 42.0 | 36.7 mm |

The fast copper per board, from pairgap's base: e13p 1800 mm; s6 3008 mm (In2 1350, In5 714, F 674, B 271).

### 8.2 Room where those runs are

cost/room.py; cost/room_*.txt. For each run, it takes A's samples outside its escapes and measures the distance to
the nearest third-net copper on the far side from B:
- tracks and vias from the dump;
- pads as 0.25 mm discs on F/B, because pgdump has no pad sizes.

It compares that with the shift needed (0.5 − gap) plus CLEAR.

| board | room to shift in place | TIGHT |
|---|---|---|
| e14e | 22.9 mm (OUT0/OUT3: median room 1.83 mm after the shift) | 0 |
| s4 | 31.4 mm | 3.3 mm |
| s6 | 38.6 mm | 3.3 mm |

- **TIGHT:** on both boards, F.Cu RX0_P/TX0_N (2.55 mm at 0.200) and RX1_P/RX0_N (0.80 mm at 0.200), in the FPGA's
  SerDes escape field (x 35-40, y -5..0). That copper is more than 2 mm from its own balls.
  - With the flag on, these legs must find another way (In2, or round). Otherwise a ruling must take the BGA field
    out: a larger ESC for the SerDes groups, or data-on-data allowed to -30 dB (DECISIONS rule v2 names that
    exception). The est. coupling there is -32.0 and -39.0 dB.
- **The worst coupling,** CLK_SM_N beside Q2 on In2 (11.6 mm at 0.218, est. -30.9 dB), has 0.94 mm median room on
  its far side (0.02 mm at the tightest point). Its shift is local.

### 8.3 Area

- The halo a fast track takes from **other fast groups only** is about 2 × (0.5 − 0.16) = 0.68 mm² per mm, outside
  its escapes.
- On s6 that is ~1290 mm of In2 → ~880 mm² (~5 % of In2's 80 × 235.5 mm), and ~680 mm of In5 → ~460 mm².
- Non-fast nets lose nothing: their searches read the base grids, which are unchanged.

### 8.4 Plan stage

- e13p's copper has no run under 0.5 mm, at any length, outside the escapes. A lane whose path never came within the
  gap finds the same optimum with the twin, unless an equal-cost tie breaks differently.
- So the plan stage at 0.5 mm should change little. A flag-on plan build will show it. The pair class's
  quantization makes the coupled router keep about 0.52 mm.

### 8.5 Build

- **Memory:** 5 twin grids × 18.9 MB ≈ 94 MB, plus 5 dict entries per item and layer, and the grown-cell lists of
  fast tracks only.
- **Time:**
  - add/sub run over 5 more keys per item (the same lists for non-fast items);
  - one capsule raster per fast track, about 600 cells per mm × 5 radii;
  - per fast search, the window: the mates' grown cells plus the escape discs, around 10⁴ cells.
- Expect a few percent on a 37 min plan build. To be measured.

## 9. The patch and the flag-off identity

- **e19/patches/e19_fast_gap_draft.patch, md5 15a66026b92c79907c6bc4b636c4fda2.** It applies to ECP5 0207c6e:
  - gen/fastgap.py (new);
  - router.py, routing.py, pairs.py, routes.py, negotiate.py, walled.py.
- **Knobs:**
  - `DRONECHIRP_FAST_GAP=<mm>`, default 0 = off;
  - `DRONECHIRP_FAST_GAP_FB=<mm>`, default = GAP;
  - `DRONECHIRP_FAST_GAP_ESC=<mm>`, default 2.0.
- **What the flag-off path keeps:**
  - router.TWIN and BASE_OF are empty;
  - the only executed additions are an import of gen/fastgap.py (no output) and `if R.TWIN` / `if RR.TWIN` tests;
  - the coupled router's classes keep their old values (section 4);
  - no attribute is added to the Router unless the flag is on (`__dict__.setdefault`).
- **Flag on:** two log lines, "copper: FAST_GAP ..." in routes.build before load_pads and after the copper stage.
- **Identity build** (e19/idt/run.sh, from e13i/run.sh): ECP5 0207c6e plus this patch only, `gen/board.py --planned`,
  with e13i's environment and the E19 knobs unset. It is compared with e13i/runs/plan (ff206d00) by
  e7b/idt/cmp_items.py. **Result:** see the end of this file.

## 10. Next

1. A flag-on plan build (`DRONECHIRP_FAST_GAP=0.5`): lane refusals, the FAST_GAP lines, build time and memory,
   pairgap on the result.
2. A flag-on routed seed. pairgap e19 against s4/s6's base, under the campaign guard of DECISIONS 15:17.
3. A ruling on the SerDes escape field (section 8.2, TIGHT).
4. If the coordinator wants fast-to-all, section 2.4 lists the additions.

## Identity result (2026-12-19 16:18)

e19/idt/run.sh (PGID 577629, ended rc 0): ECP5 0207c6e + e19_fast_gap_draft.patch 15a66026, plan build 1969 s.

- **cmp_items against e13i/runs/plan (ff206d00): equal**, A 14149 items, B 14149 items, 0 only in A, 0 only in B.
- The file md5 (3f68d401) differs from ff206d00 only in uuids and item order, which cmp_items blanks and ignores.
- The two build logs are the same line for line, once times are removed, apart from the pair-skew tuner's temp-file
  names (4 lines). There are no FAST_GAP lines (idt/fast_gap_lines.txt: 0).

## 11. v2: the coordinator's rulings (DECISIONS 2026-12-19 ~17:xx) and the SerDes field

Rulings: E19 accepted as a design (identity checked by the coordinator: 14149 = 14149, patch 15a66026).
(1) Scope stays rule v2 between different fast groups only. (2) The router keeps 0.5 mm on every layer;
pairgap enforces the F/B length rule; FAST_GAP_FB stays unset. (3) The SerDes ball field: data on data between
SerDes groups (RX*/TX*) inside the FPGA's courtyard + 2 mm is exempt down to -30 dB estimated coupling, as data
(region from the board, groups, reason), pairgap lists the exempted runs as "EXEMPT (serdes field)", clock groups
get no exemption. (4) One flag-on plan build (DRONECHIRP_FAST_GAP=0.5) on idt/tree with the exemption, then hold.

### 11.1 The exempt list (patch v2, e19/patches/e19_fast_gap_v2.patch, md5 04b6481a)

- **gen/fastgap_exempt.json** (f26382cf): `exempt: [{name: "serdes field", footprint: "U1001", margin: 2.0,
  groups: [TX0, TX1, TX2, RX0, RX1, RX2], floor_db: -30.0, reason}]`. No coordinates: U1001 is bga.REF.
- **fastgap.py** reads it only with the flag on (`EXEMPT`; `DRONECHIRP_FAST_GAP_EXEMPT=<path>` or `none`), and
  refuses a group that is not a fast group.
- **routing.Router._fg_courtyard(ref)**: the footprint's F/B.CrtYd shapes as drawn, less half their stroke, as a
  box in the board frame. On e13i's board: U1001 (31.50, -24.00)-(50.50, -5.00), the 19 x 19 mm fp_rect at (41, -14.5).
- **Router._fg_fields()**: per entry, the grid cells within the margin of that box (round corners); 52,937 cells for
  the SerDes field. A missing footprint or courtyard leaves the field out and prints so.
- **Router._fg_field_skip(nets)**: {other group: field cells} for each group that shares a field with the searching
  nets' group. **fg_exempt** takes those groups' grown cells inside the field out of the twin for the search (as it
  does the own group's everywhere), and puts them back with the rest. **pairs._fg_counted** leaves the same cells out
  (the coupled router's hard grids and crossings), via a 4th entry in its `fg` tuple.
- So, inside the field: a SerDes search does not see another SerDes group's grown cells (only the base clearance);
  a SerDes search still sees a clock group's grown cells; a clock search still sees the SerDes groups' grown cells.
  The criterion is the searching copper's centre cell being inside the field.
- The -30 dB floor is not in the router (it does not know a run's length): pairgap checks it, as with the F/B
  length rule. Note the SerDes escapes out of the ball field are planned copper (bga.plan), laid without a search:
  the exemption matters to searched copper near the field, not to those escapes.
- routes.build prints one line per field ("copper: FAST_GAP exempt field ...").
- The delta from the draft: e19/patches/e19_fast_gap_v2_delta.patch (0ec3d239); idt/tree = 0207c6e + draft + delta,
  gen/ equal to ptree/gen (and to a clean 0207c6e + v2).

### 11.2 Tests (test/stub/pcbnew.py now in e19, with F/B.CrtYd)

`DRONECHIRP_FAST_GAP=0.5 DRONECHIRP_PAIR_ROUTER=pairs python3 test/<t> ptree/gen test/stub`:
fg_unit 15/15, fg_pair 2/2 (their boards have no U1001: field not applied, said so), **fg_field.py 19/19**:
the list loads; the field box from a stub courtyard; margin and round corners; RX0's search reads TX0's grown cells
inside the field as base, keeps TX2's outside it and REFCLK's inside it; a REFCLK1 (clock) search keeps TX0's; RX0_P
routes through a 0.24 mm slot between TX0_N and RX1_P in the field, but keeps 0.83 from REFCLK_P in RX1_P's place;
the coupled TX1 pair runs straight between TX0 and RX1 (0.375 / 0.375) but keeps 1.716 from REFCLK1; every grid back
cell for cell after each window and search. Flag off: TWIN {}, EXEMPT [] (no file read). KiCad check
(test/court_check.py): U1001's courtyard on e13i = (31.5, -24.0, 50.5, -5.0).

### 11.3 pairgap v2 (e19/pairgap.py 7e4a4547; e19/pgdump.py adds courtyards)

- `--exempt JSON|none` (default e19/fastgap_exempt.json, a copy of gen's, md5 printed), `--court-from DUMP`.
- The field is the dump's courtyard + margin. E17's dumps have no courtyards: `--court-from out/pgdump_e13i.json`
  borrows e13i's only when U1001's 381 pads sit at the same places on both boards (they do on all four).
- A close sample of a listed group against another listed group, with side A inside the field, is a field sample.
  Runs chain as before over all samples, and a run counts by its whole length (MIN, and FB_MAX in the F/B pass): it
  is not shortened at the field's edge. Its field samples (own length and smallest gap) are "EXEMPT (<field>)" when
  their estimate is at or below the floor and not read at a table edge; the rest of the run counts, however short,
  marked "the rest of a L mm run". A field part over the floor makes the whole run count ("over its floor").
- Exempt parts are listed per pair of groups from the larger side, as counted runs are.
- Base lines and exit codes unchanged (base lines identical to v1/E17 on all four dumps).

Re-run (out/pairgap2_*.txt; `--court-from out/pgdump_e13i.json` for E17's dumps):

| board | counted runs, mm (v1 -> v2) | EXEMPT (serdes field) | F/B length rule (v1 -> v2) | F/B pass EXEMPT |
|---|---|---|---|---|
| e13p | 0 -> 0 | none | 0 -> 0 | none |
| e14e | 1, 22.9 -> 1, 22.9 | none | 0 -> 0 | none |
| s4 | 7, 30.2 -> 7, 28.2 | TX0_N/RX0_P 2.15 mm at 0.200, -33.4 dB (of a 2.50 mm run) | 3, 10.4 -> 3, 7.7 | 2, 3.0 mm |
| s6 | 9, 36.7 -> 9, 34.7 | the same | 2, 6.8 -> 2, 4.0 | 2, 3.0 mm |
| e13i | 0 | none | 0 | none |

What the field does not cover, on s4/s6 (the "TIGHT" 3.3 mm of section 8.2): the field ends at y -3.0 (courtyard
edge -5.0 + 2). RX0_P/TX0_N's run reaches y -2.47, so its last 0.55 mm (gap 0.228, -41.1 dB) still counts.
RX1_P/RX0_N (1.10 mm at 0.200, -39.0 dB, y -1.38..-0.33) lies wholly outside the field and still counts. In the F/B
pass, RX0_P/TX0_N (1.25 mm of a 3.25 mm run) and RX1_N/TX1_P (2.80 mm of a 3.05 mm run, gap 0.725, -51 dB) count.
A margin of about 4.7 mm (y edge -0.3) would take in RX1_P/RX0_N; the ruled 2 mm is kept.

### 11.4 The flag-on plan build (idt/run_on.sh, PGID 588425, 16:31:44-17:09:34)

idt/tree = 0207c6e + v2 (04b6481a), `DRONECHIRP_FAST_GAP=0.5` (FB, ESC, EXEMPT unset), e13i's environment, seed 4,
under `/usr/bin/time -v`. rc 0, board d264c987 (runs/plan_on). Then idt/run_off2.sh, the same tree flag-off, as the
baseline for time and memory (it also re-proves v2's flag-off identity).

- **FAST_GAP lines (3):** the config; the field (U1001 courtyard (31.50, -24.00)-(50.50, -5.00) + 2 mm, 52,937 cells);
  "434 fast-group tracks grown in the twin grids (367 still on the board); fast searches in a class with no twin: none".
- **Lane stage: 19 laid, 1 refused: REF_MON.** "no centreline": every try (margin 8, polarity +1 / -1, with and
  without ground-via room, In2 rule) ran out of the 1.2 M-step budget (DRONECHIRP_PAIR_ROUTER_POP) and touched the
  8 mm box, 122 s; the 20 mm margin is not tried after a budget failure. Flag-off: 104.6 mm, 3 via pairs, 8 s.
- **Changed lanes:** TX1 centreline 72.9 -> 73.0 mm, legs +0.2 mm each, vias the same. DLY_OUT 0 -> 1 centreline via
  pair, 56.3 -> 56.6 mm, legs 3.1+59.3 / 2.7+56.4 -> 4.7+57.9 / 6.1+55.4 mm, leg vias 2 / 2 the same (it is laid after
  REF_MON, so the rule and REF_MON's absence are mixed). The other 17 lanes are the same in every number.
- **REF_MON, room or search?** On e13i the flag-off REF_MON keeps >= 0.540 mm from every other fast group outside the
  escapes (pairgap --gap 0.8: 0.540 to OUT0_N on In5 over 0.95 mm, then 0.745 and 0.753). The twin closes a pair
  centre at a leg-edge gap <= 0.5145 mm (0.5 + the 0.0145 mitre margin). The 8 lanes before REF_MON are the same but
  TX1 (+0.1 mm). So the old path still fits, by 0.025 mm at its tightest; the budget is the likely cause, not proven.
  A lane-server run (DRONECHIRP_LANES_SERVER, flag on, DRONECHIRP_COUPLED_DEBUG=1, a larger PAIR_ROUTER_POP) would
  settle it; not run (hold).
- **Time and memory:** flag-on 2270 s wall, 2338 s user, max RSS 5,870,796 kB; flag-off baseline (17:09:57-17:46:45)
  2208 s, 2277 s, 5,830,924 kB: +62 s (+2.8 %), +39 MB (+0.7 %). (run.sh's flag-off took 1969 s at 16:18.)
- **v2 flag-off identity (run_off2):** cmp_items against e13i 14149 = 14149, 0 / 0; 0 FAST_GAP lines; the log the same
  line for line but timings.
- **pairgap v2 on the flag-on board** (out/pairgap2_on.txt): 0 runs (0 at any length), F/B rule 0, EXEMPT none, exit 0;
  e13i 0 too. REF_MON has 9.1 mm (its fan-outs and escapes; 240.9 on e13i).
- **Check (b), the gate** (chk/gate_on.sh; base e16/boards/base/drc.json, ff206d00): 8 items = 3 counted + 5 zone
  (base 3 + 4). gatecmp: 1 new counted item, the base's GND B.Cu track neck at (70.50, 163.45) now at (69.50, 163.45),
  the same item with its positions blanked; no boxes, so no displaced match: **FAIL**. One more zone neck (not counted).
- **Check (c), the nets** (chk/checks_on.sh; base e16/m/base/pieces.json): 418 nets in pieces, 756 links (base 417,
  755). Newly in pieces: REF_MON_P 2, REF_MON_N 2, ISNS_GNSS 1, Net-(U406-FB_PG) 1, SMP_FBPG 1, SMP_NR 1. Worse:
  +2V5_SMP 2 -> 3, +3V3_RF 2 -> 3. Better: +1V2_HRX 2 -> 0, +3V3 4 -> 3, G0_MQ 1 -> 0, GND 16 -> 15, ISNS_DLY 2 -> 0,
  V25_FBPG 1 -> 0, VA_NR 1 -> 0. **FAIL.** The four new local nets sit at x 33-57, y 18-45, beside REF_MON's old
  In2/In5 corridor (x 28-56); likely knock-on of its absence (the In4 lane guard fell 38,819 -> 27,696 cells), not proven.
- **pair skew rows** (gen/tune.py, out/cmp_on.txt): TX0, RX2, REFCLK, REFCLK1, RFoutB the same; TX1 P/N +0.7 ps,
  skew +3.7 the same (matched 0.0); DLY_OUT skew +8.9 -> +3.5 ps; P2C_CLK matched -11.5 -> -10.9 ps (its as-routed row
  is "no copper from C137.2 to U1001.G2" flag-on); REF_MON ERROR (no lane). Lane match: not measured in either build
  (the TX clock lanes come after the plan stage). Over the limit or not followed: as routed 20 -> 21, matched 18 -> 18.
- Kept for the coordinator: idt/tree, idt/runs/{plan, plan_on, plan_off2}.

### 11.5 REF_MON on the lane server (ls/, PGID 608086, 17:54-18:33; DECISIONS: "one lane-server run on REF_MON")
ls/tree = idt/tree (v2) + diagnostics only (patches/e19_ls_diag.patch b87088cf: a table's lane sets pop, seconds,
margins; "dump_fast" lists the fast items after the lane pass; e19_ls_diag2.patch 3f2d041a adds the old-centreline probe
and a lane's own "env"; e19_ls_diag3.patch 609cf054 adds the tube search).  Flag on (0.5), DRONECHIRP_COUPLED_DEBUG=1;
tables in ls/tables (copies of gen/lanes.json c11db8b7), logs in ls/srv, analysis ls/ana.py, ls/out_t*.json.
- **Budget is not the cause.**  t1 1.2M: refused, 16 tries (margins 8 and 20, both polarities, In2 rule or not, ground-via
  room or not), each 1,200,001 steps, 99.9 s (= plan_on).  t2 2.4M: the same, 210.0 s.  t3 4.8M: 399.4 s; every
  polarity +1 try empties the heap at 3.5-4.1M steps (no "budget": the search box holds no way), polarity -1 still at
  4.8M with 259-410k left.  (Margin 20 was already in every run: route_coupled's default margins are (8, 20), and the
  search met the box each time, so t4 "margin 20" adds nothing and was not run.)
- **Where it closes** (t5 probe, t6 tube): every one of the flag-off centreline's 915 cells is open in the flag-on search
  (no twin, keep, pour or In2-rule cell on it), but a search confined to 0.6 mm round that centreline empties its heap at
  175-401k steps and stops at In5 (44.20, 43.40): the pass beside OUT0_N (laid before REF_MON) where the flag-off legs
  run 0.540 mm from OUT0_N's edge (pairgap e13i, box (44.86, 42.58)-(45.24, 43.33)).  The 0.025 mm over the 0.5145 mm
  blocking gap is geometric; on the 0.1 mm grid the grown cells are rasterised and a diagonal step needs its two corner
  cells free (0.07 mm nearer the side), so the old line cannot be stepped.  Seeding the search with the flag-off path
  would not help: the old path does not fit the twin grid at that point.
- **The fix that works (t7, data only):** REF_MON laid before OUT0.  REF_MON lays at 1.2M in 9 s: centreline 103.9 mm,
  3 via pairs (flag-off 104.6, 3), legs 13.5+103.6 / 6.6+110.5 mm (outer+inner), 5 / 6 vias (flag-off 13.5+104.2 /
  6.6+111.1); per layer P F 2.5 B 11.0 In2 11.1 In5 92.5, N F 2.5 B 4.1 In2 10.6 In5 99.8 mm; simple-model skew -7.2 ps
  (P 804.7, N 811.9 ps; flag-off -6.1 ps; the official pair_skew needs a saved board, the fork saves none).  OUT0 then
  lays 77.5 mm, 2 via pairs (78.1, 2), legs 0.6 mm shorter inner each; every other lane as in plan_on; 20 laid, 0 refused.
  Tightest gap to another fast group: OUT0_N on In5, 0.581 mm over 0.80 mm at (44.96, 42.68)-(45.23, 43.32), est -65.5 dB
  (flag-off 0.540); next 0.745 mm (In2, OUT0_N); pairgap (0.5) on the lane-time copper: 0 runs.
- **DLY_OUT**: with REF_MON laid ahead of it (t7) its extra centreline via pair goes: 56.3 mm, 0 via pairs, legs
  3.1+59.3 / 2.7+56.4 mm, the flag-off lane exactly (its own copper the same as e13i's).
- **Proposal**: not a budget scaled by the flag (no budget finds a way that is not there) and not a seed (it does not fit).
  Order: with FAST_GAP on, REF_MON before OUT0 in the lane pass, as data so the flag-off order (and identity) stays:
  e.g. a "fast_gap_order" list in gen/lanes.json read only when fastgap.ON.  (Moving it in "lanes" itself would change
  the flag-off build's order too; whether its board would be the same is untested.)  Check (c) on a flag-on plan build
  with that order, then.
- **P2C_CLK's as-routed "no copper C137.2 to U1001.G2"** (p2c/result.txt): not a gap.  The final P2C_CLK_P copper is the
  same string for string in plan_on and e13i; at the as-routed table (before the refill's tidy) it lacks tidy's three
  joiners, among them F (29.8,-4.8)-(29.9,-4.6): the G2 side's end lies 0.224 mm from the centre of the 0.45 mm via,
  inside its pad.  sim/net_path.py (extract_rf.NetGraph) joins a via node to the first off-centre track per layer only,
  and the file's item order decides which: on plan_on's board less the joiners it picks the C137 side's end (already on
  the via's centre chain) and finds no path; on e13i's board less the same joiners it picks the G2 side's and finds it.
  A tracer artifact; not a (c) item.

### 11.6 v3: fast_gap_order (DECISIONS ~19:xx: "REF_MON: accepted, as data")
- **Patch v3** e19/patches/e19_fast_gap_v3.patch, md5 eb0e7a13 (against ECP5 0207c6e; tree e19/ptree3): v2 (04b6481a)
  plus gen/lanes.json "fast_gap_order": ["REF_MON", "OUT0"] (and a "_fast_gap_order_doc" string) and
  routes.fast_gap_order(), called in planned_lanes only when fastgap.ON and the key is present: the named lanes are laid
  in the key's order, in the places they hold in "lanes" between them (REF_MON and OUT0 swap; every other lane keeps its
  place).  It prints "copper: FAST_GAP lane order: REF_MON OUT0 (... was OUT0 REF_MON)" and refuses (SystemExit) a key
  that does not name each lane once.  The order it makes is t7's exactly (checked on the real lanes.json).
- **Flag-off identity, by diff**: the other seven files are v2's byte for byte (checked on a fresh 0207c6e with v3
  applied).  routes.py adds only the new function and, in planned_lanes, `lanes = spec["lanes"]` (the same list) plus
  the gated call; fastgap is already imported at module level by routing.py (so the import in planned_lanes runs no new
  code).  The new lanes.json keys are read by no flag-off reader: routes (planned_lanes: "key", "lanes", "pre"; the rail
  guard 3980-3989: "pre", "lanes"), rework.py 190 and railplan.py 255 ("lanes") take only named keys, and json.dumps
  (indent 1) reproduced the old file byte for byte before the two keys were added (no other line moved).  The builds
  read gen/lanes.json (no DRONECHIRP_LANES_FILE in idt/run.sh or graze/run_off.sh).
- **Effective gap**: the twin's grown cells are rasterised on the 0.1 mm grid and a diagonal step needs both corner
  cells free, so on a diagonal the router keeps about 0.07 mm more than the rule: the effective gap is about 0.57 mm at
  GAP 0.5 (t7's tightest, 0.581 mm, is in line).  Conservative; accepted by the coordinator as it is.
- **What depends on v3**: E19's routed trial holds the plan (E16's), so it does not; full flag-on re-plans do.
