# DroneChirp-TXR thermal cover (round eight)

**RC3's cover (2026-12-09).** RC3, the board to order, is 6 mm longer at the cold end (80 x 161.5 mm), so the cover
was regenerated from this design on RC3's placement (`DRONECHIRP_REV=rc3`; its tree build/rc3/cover_rc3/, its
check and figures in [docs/images/rc3/mech/](../docs/images/rc3/mech/)):
- the zone's shells moved with the board: the bottom shell spans y 30.3-150.0, the top shell with its lugs y 2.5-160.3;
- `mech/check_cover.py` passes against RC3's 916 parts (smallest clearance to the shells 0.17 mm, to the foams 0.60,
  to the caps 0.55; smallest mating clearance 0.53 mm): docs/images/rc3/mech/check_cover_rc3.txt;
- `mech/plug_check.py` tests every plug's body against the board's own parts (22 connectors: ok since C424 is left off, 2026-12-24);
- **67.6 g** in PETG with its foams (top 32.7, bottom 27.0, caps 4.3, foams 3.6 g; 57.6 g in ASA);
- first bending mode **131-175 Hz as built**, with the far-end lugs fixed; without the lugs 54-92 Hz
  (`mech/modes.py` on RC3's board and cover: docs/images/rc3/mech/modes_rc3.txt, 2026-12-09).

The rest of this file is round eight as drawn for RC2.1 (80 x 155.5 mm, 824 parts); RC3's cover is the same design.
mech/'s STLs, DXFs and check_cover.txt are RC2.1's until RC3's are installed here.

Two printed half-shells close over the regulated zone (y 24.3-144.0), top and bottom. Each is lined with die-cut
closed-cell PE foam: **9 mm in the roof** (it was 3), 6 mm in the floor. Two zip ties in the grooves across them hold
them together.

- **Mid-span supports (review finding B7, 2026-12-01):** two props, posts from the floor with silicone pads, press the
  board up against the top shell at mid-span, and four lugs tie the top shell's ends to the pod's own four screws.
  With them the first bending mode is 137-182 Hz in the model on RC2.1 (131-175 Hz on RC3); without the lugs, 60-105 Hz
  (RC3 54-92 Hz). See "Bending modes (B7)".

- **Capped ports:** the zone's test points (four MMCX on top, five under the board) and the pMCU's Tag-Connect (J403)
  have printed caps, so they can be probed and programmed with the cover on.
- **What the model assumes:** `sim/thermal.py`'s "cover" cases take their h over the zone from this cover's 1-D
  estimate (docs/THERMAL.md section 1). With the 9 mm roof foam that is flight 3.56, lab still air 2.74. Where the
  cover differs is under "Thermal".
- **Fit it for calibration too.** The cover is part of what the lab calibration measures. Fit it, with the caps,
  gaskets and foam glands in, for every calibration run as well as in flight.

![assembly](../docs/images/revb/mech/cover_assembly.png)

## The roof foam: 9 mm (the mech helper (foam), 2026-11-26)

**The heater budget needs it.** With 9 mm of roof foam the thermal agents' flight h is 3.56. Prop wash then takes
6.56 W of the 7.2 W cap, and the flight timing drift passes (P2f 3.95 ps). See docs/THERMAL.md sections 6 and 8.

- **What 9 mm leaves:** 2.8 mm of air over the board, under the 11.8 mm roof. The foam is cut round every solid that
  comes within 0.2 mm of its face (taller than 2.6 mm), and round each roof port. Each cut-out stands 1.0 mm clear of
  its part on every side, for the die, the fit and the shell's play. The cut-outs:
  - the GNSS cans SH701/SH702 (one cut-out) and SH801/SH802 (3.15 mm);
  - the baluns T201, T301 (2.95);
  - the GNSS jacks J701/J801 with their plugs' nuts (notches at the foam's corners);
  - the four MMCX test points J202, J203, J302, J303 (4.5) in their ports;
  - J403's Tag-Connect port.
  - Nothing else on top stands over 1.6 mm. The closest uncut part is C122 (1.60 mm), 1.20 mm under the foam, so
    a sheet 0.5 mm over its nominal thickness still clears it.
- **No strip of foam narrower than 3 mm:** a cut-out that comes within 3 mm of another, or of the edge, runs into it.
  The outline's convex corners are rounded to 1.5 mm.
- **The floor foam is unchanged** (6 mm over 2.0 mm of air, cut round anything within 0.5 mm of its face). It is now
  drawn too:
  - cut round the five bottom MMCX ports, the BCP56s Q501-Q504, U105, U108 and J701/J801's legs;
  - 78.2 mm wide, because its face meets the ledge's chamfer 0.7 mm in from the wall. Round eight's 80.5 mm sheet
    overlapped the chamfer.
- **Both are parts in `cover.scad`:**
  - `foam_thickness` (9) sets the roof's thickness; `foam_clr`, `foam_side`, `foam_web` set the rules above.
  - `board.scad`'s `FOAM_OBST` holds the solids they are cut round, written from the placement.
  - The check treats both foams, and the caps as fitted, as obstacles, as it does the shells.
- **The shells do not change.** The roof stays at 11.8 mm inside: the GNSS plugs' nuts reach 11.12 mm and pass
  through the walls' notches, not the roof. The ports stay at 7 mm and 11.6 x 8.
- **Every cap's stem now reaches 4.0 mm past the wall** (`cap_stem`), and at least 0.5 mm short of the part under its
  port and of the foam's face.
  - **Round eight's floor caps reached 0.95 mm into the bottom MMCX jacks.** Their stems stopped 0.5 mm short of the
    foam's face, 2.0 mm off the board, but the jacks stand 3.45 mm.
  - Round eight's check did not see the caps fitted; this one does.
  - With 9 mm of roof foam, the roof caps' stems would have reached theirs too.
  - 4.0 mm grips the foam. The closed air pocket under each stem insulates better than PETG would.
  - All ten MMCX caps are now alike, so none can go into the wrong port.
- **The cut-outs raise h.** The thermal agents' 3.56 is the 1-D estimate with each foam whole. The check also works
  the same 1-D stack in each 1 mm cell of the zone, from the STLs. In a cut-out the air runs from the part's top to the
  roof or a cap's stem, and the caps' stems are PETG. On that estimate flight h is **3.84** (lab still air 2.88).
  - That assumes the cans' and jacks' metal tops are at e 0.1; with e 0.9 everywhere it is 4.01.
  - `sim/thermal_layout.py --show build/thermal_layout_revb_cover.json --zone-h H,H` gives the heaters in prop wash:
    6.56 W at h 3.56, **6.89 W at 3.84**, and 7.33 W at 4.22 (3.84 + 10 %).
  - So the 7.2 W cap holds at the estimated h, but not with the 10 % margin.
  - Where the 0.29 comes from:
    - the roof's cut-outs: +0.09;
    - the floor's: +0.08;
    - the ten ports, whose caps' PETG faces the jacks under them across 0.5 mm of air: +0.10;
    - the parts' tops, nearer the foam than the board: +0.02.
  - What would lower it, by the same estimate:
    - caps with a foam core under a PETG rim: most of the ports' 0.10;
    - the floor foam cut by the roof's 0.2 mm rule, so not round the BCP56s and the SOT-23s: -0.06. Not
      recommended: the BCP56s drive the heaters and may run hot.
    - 6 mm cut and 3 mm whole, in place of one 9 mm sheet: -0.02 (the cans' tops radiate little).

![the foams](../docs/images/revb/mech/cover_foam_plan.png)
![a section through the zone, with the foams](../docs/images/revb/mech/cover_foam_section.png)

## The connector labels (the label helper, 2026-11-26)

Jason (Prompt 56): "Most important for the silk screen is labels on the SMAs: what they are, whether they are inputs or
outputs, and what voltage or power limits they need to respect."

- **What each says:** the same two lines as on the board's silkscreen (gen/silk.py `LABELS`). Line 1 is what it is and
  which way; line 2 is the limit. docs/HARNESS.md "Connector labels" derives each one from the parts.
- **Where:** debossed in the shells' outsides by `mech/labels.py`, which `board_scad.py` runs; it writes board.scad's
  `LABELS` and `cover.scad`'s `label_cut()` cuts them.
  - The GNSS jacks' labels sit on the roof over their notches.
  - Each test point's sits beside its port's cap flange, on the roof or the floor.
  - The jack end's SMAs are outside the cover, so their labels sit on the roof behind each jack: OUT A, REF IN and
    OUT B. PPS IN and TRIG OUT are on the floor: J403's and J303's ports leave no room behind them on the roof.
- **How:** 0.4 mm deep, Liberation Sans Bold, 2.5 mm capitals.
  - Debossed, not raised: the shells print roof (floor) down, and raised letters would hold that face off the bed.
  - The regular width, not the narrow one: its 0.5 mm stems suit a 0.4 mm nozzle.
  - Each label stays 1 mm clear of every cap flange, groove and edge, and 3 mm from the next label. Each sits nearer its
    own connector than any other.
- **The check is unchanged (PASS).** A cut-in label cannot reach an opening or a clearance. The shells lose 0.3 g.
- **Renders:** docs/images/readme/cover_labels_*.png (the built STLs, from `part = "labelled"`).

## Bending modes (B7)

Thermal agent T2's bending-mode helper, 2026-12-01. [Review finding B7](../docs/review/STRATEGY_B.md): nothing
estimated the board's first bending mode, and a multirotor's motor band is roughly 50-200 Hz.
[DECISIONS](../docs/review/DECISIONS.md) B7 sets the rule: a mid-span support in the cover if the mode is under 100 Hz.

- **What is modelled** (`mech/modes.py`, the same file in both DroneChirp repos):
  - the board as a thin plate on a 2 mm grid, with its slots and cut-aways left out (checked against closed forms to
    0.06 %);
  - every part of the placement as a point mass, the jacks with their cables' plugs;
  - the four holes either pinned or clamped (the truth lies between);
  - each long side of the cover as a beam read from the STLs: both shells' walls with 15 mm of roof or floor.
    The two sides together are about 7 times as stiff as the board across its width (EI 2.2 N m2 a side, against
    the board's 0.61);
  - the props as 20 kN/m pads, the lugs as 30 kN/m springs to the screws.
- **The supports, as `cover.scad` draws them** (the mode helper, 2026-12-01):
  - **two props:** posts from the bottom shell's floor at (8.75, 81.75) and (75.75, 79.0), each with a 4 x 2 mm
    silicone disc (50 Shore A) that presses the board up against the top shell's ledge;
  - **four lugs:** the top shell's ends reach the pod's own screws, M3 x 12 at H1 and H2 into the Brain-1's standoffs
    and M2 x 10 at H3 and H4 into the far-end bracket. The cover is then a beam between the screws and carries its own
    weight.
- **As built: 137-182 Hz on RC2.1 (RC3: 131-175 Hz, docs/images/rc3/mech/modes_rc3.txt), so no further support is
  needed.** These are RC2.1's three rows with the props and lugs:
  - the ledges loose, 137-179 Hz;
  - the ledge closed beside each prop, 148-179 Hz;
  - gripped at the zip ties, 149-182 Hz.
  - The low end (ledges loose, holes pinned) is 37 Hz over the 100 Hz rule.
  - The sensitivities nearest 100 Hz, on that row: the lugs half as stiff 119 Hz; PETG at 0.8 GPa 127; the board and
    parts 20 % heavier, or the pads half as stiff, 128; FR-4 at 17 GPa 131. A 1 mm grid moves it by 0.3 Hz.
- **The lugs are what carry it.**
  - Without them (round eight's cover) the cover hangs on the board: 60-101 Hz gripped at the ties, 64-105 with the
    props alone.
  - With the lugs and no props it is 148-180 Hz if the ties grip the edges. If the printed ledges do not grip, the
    board is on its own: the bare board's 87 Hz, pinned. The props make the board follow the cover whatever the fit.
- **The review's 64 Hz took the cover as dead mass** on the board's edges (58-108 Hz in this model). As built it
  doesn't apply: the lugs take the cover's weight to the screws, and its walls carry the board at mid-span through the
  props. It is about what the pod would be without its lugs.
- **The far-end bracket must be stiff.** The model holds H3 and H4 rigidly. With a bracket of 100 kN/m at each hole
  the low end is 131 Hz; at 50 kN/m 123; at 20 kN/m 101. With the far end free, the pod is a cantilever from the
  tongue at 15 Hz. No bracket is drawn yet (docs/LAYOUT.md: "the connector alone cannot carry it on a drone").
- **It is still in the motor band.** 137-182 Hz passes the rule but sits in the band's upper half. The IMU's spectrum
  in flight shows whether the motors drive it (docs/BRINGUP.md phase 7).
- **The cost:**
  - the props leak about 30 mW from a 65 C zone into 0 C air (`check_cover.txt`; 50 mW allowed);
  - their foam cut-outs raise the flight h from 3.84 to 3.86;
  - the shells gain 3.3 g.
- **Where:**
  - every row is in `mech/modes.txt` (`python3 mech/modes.py`, about three minutes on one core);
  - the figure below comes from `python3 mech/modes.py --figure`;
  - the props' and lugs' check is in `check_cover.txt` (PASS);
  - the tap test is docs/BRINGUP.md phase 7.

![The pod's first bending mode with the cover on, at the two ends of the as-built range](../docs/images/mech/modes_first.png)

*The first bending mode, cover on as built. Left: the ledges loose, the holes pinned, 137 Hz. Right: gripped at the
zip ties, the holes clamped, 182 Hz. The colour is the deflection against the antinode's. Marked: the props, the
lugs, the zip ties, the IMU (U414, 95 % of the antinode's motion) and where to tap.*

## What changed from round seven

The mech agent ported DroneChirp-ECP5's cover to the pod, 2026-11-26.

1. **The roof is 11.8 mm inside; it was 7.0.** The GNSS jacks J701/J801 (BWSMA-KWE-Z001) stand 9.65 mm, and their
   plugs' 8 mm nuts reach z 11.12. The check on round seven's STLs found each jack 2.65 mm into the roof.
2. **The end walls drop tongues through the slots.** Each tongue goes through the slot's milled pieces to the board's
   mid-plane, 0.3 mm from the slot's sides and 1.0 mm from its ends.
   - Each end wall is then open only over the bridges: 43 mm of the cold end's width and 27 mm of the jack end's,
     1.0 mm high. A sponge gasket closes those runs.
   - Round seven's end walls stood 1 mm off the board across 77.5 mm: four slits into the zone.
3. **The bottom is 8.0 mm deep with 6 mm of foam;** it was 5.0 and 3. This is the same cross-section as the ECP5's
   zone.
4. **Ports with caps over the ten test points.** Round seven covered them, so probing meant taking the cover off, and
   with it the calibration conditions.
5. **The ledge is a 1.5 mm foot chamfered into a 1.6 mm wall.** Round seven's ran the wall's full height.
6. **The scad now produces right-handed STLs.** It draws in the board's frame (y down the board, left-handed with
   z up) and mirrors y. Round seven drew directly in the board's frame, which was harmless only while its cover was
   symmetric.
7. **A check against the placement** (`check_cover.py`, from the ECP5's), with the clearance per part and per mating
   plug.

Unchanged from round seven:

- 1.6 mm walls 0.25 mm clear of the board's edge;
- a 1.2 mm bearing ledge along the long edges;
- skirts to the mid-plane;
- 10 mm-class SMA notches (now 10.4);
- 1.0 mm over the bridges' parts;
- zip ties, not screws: nothing is screwed into the zone, and the pod's holes are all outside it;
- PETG or ASA.

## Build

```
python3 mech/build.py           # board.scad from the placement, the STLs, the foams' DXFs, the check, the renders and figures
python3 mech/check_cover.py     # the check alone: exit 1 on any interference (report in mech/check_cover.txt)
python3 mech/thermal_cover.py   # the thermal acceptance with the cover's h (no change to the model)
```

`MECH_PLACEMENT` selects another placement; the default is `build/placement.json`, with U712/U812 and Pod fix
agent 2's moves. `MECH_ROOT` and `MECH_IMG` let the scripts run from outside the repo.

## The check (check_cover.txt): PASS

On build/placement.json, the current placement (docs/LAYOUT.md), 824 parts. Rerun 2026-12-01 with the props and the
lugs, on STLs rebuilt from `cover.scad`.

| | |
|---|---|
| Smallest part clearance to the shells | 0.22 mm (U413 under the cold-end wall, unchanged) |
| Smallest part clearance to the foams | 0.60 mm: the roof MMCX jacks' legs over the floor foam. Every part in a cut-out: 1.00 mm |
| Smallest part clearance to the roof foam, uncut | 1.20 mm: C122 (1.60 mm) under its face |
| Smallest part clearance to the caps as fitted | 0.55 mm: each floor MMCX jack under its cap's stem |
| Smallest mating clearance | 0.53 mm: the GNSS plugs' nuts in their 10.4 mm notches; the nut's back face is 0.58 mm from the cold-end wall. To the foam: 1.00 mm |
| The test points' plugs through their 7 mm ports (top and floor) | 0.76 mm to the shells; 0.78 (top), 0.88 (floor) to the foams |
| J403's TC2030 plug through its 11.6 x 8 port | 0.80 mm to the shell and the foam |
| The foams in their shells | 0.19 mm (roof), 0.20 mm (floor) from the walls and the ledge's chamfer |
| The zone | roof and floor closed but for the ten ports; end walls 100 % closed at the tongues; side walls open only at the GNSS notches (118.8 mm² each, a fitted nut fills 55.4) |
| Foam cut-outs | roof: the cans, the baluns, the GNSS jacks and nuts, the four MMCX test points, the ports (14.4 % of it); floor: the five MMCX ports, the BCP56s, U105, U108, J701/J801's legs, the two props (9.0 %) |
| The props | each tip 1.70 mm from the board (its disc pressed 0.3 mm), the top ledge bearing beside it; bare board round each disc to 3.63 mm (C266) and 4.97 mm (TP401); 30.0 mW of heat leak in all, of 50 allowed |
| The lugs | each boss on its hole's pad: M3 x 12 at H1, H2; M2 x 10 at H3, H4. Nearest plugs: J902's GH plug 0.67 mm from the lug at H2, J406's 4.84 mm, the jack end's SMA nuts 1.78 mm |

The same check on round seven's STLs failed in 11 places:

- J701 and J801 each 2.65 mm into the roof;
- the nine MMCX test points under a closed cover (by design then);
- the 77.5 mm slits under all four end walls.

## Bill of materials, and how to fit it

| # | Part | Material, size | Qty | Fitting |
|---|---|---|---:|---|
| 1 | Top shell, bottom shell | PETG or ASA, printed solid, roof/floor down, no supports | 1 + 1 | |
| 2 | Port caps (`cover_caps.stl`) | the same, flange down | 10 | In every port for flight and calibration. Take one out to probe (with a straight MMCX plug) or to program. Nine round, one for J403; every stem 4.0 mm past the wall. |
| 3 | **Roof foam** | closed-cell PE (crosslinked, e.g. XLPE, about 30 kg/m3, k about 0.038), **9 mm**, adhesive on one side; die-cut to `mech/foam_roof_9mm.dxf` (79.8 x 116.1 mm outline, its cut-outs) | 1 | **Adhesive side to the roof.** Press it into the top shell against the end walls, its cut-outs over the cans and the ports. **The heater budget depends on it** (9 mm, not 3: "The roof foam" above). |
| 4 | Floor foam | the same, 6 mm; die-cut to `mech/foam_floor_6mm.dxf` (78.2 x 116.1 mm) | 1 | Adhesive side to the floor; its cut-outs over the five floor ports, the BCP56s, U105, U108 and the GNSS jacks' legs, and a hole and a slit for each prop's post and rib. |
| 5 | **End-wall gaskets** | soft closed-cell silicone or EPDM sponge, 2 x 2 mm, adhesive on one side | 43 + 27 mm a shell (the runs `check_cover.txt` lists) | Under each end wall where it stands 1.0 mm off the board. The tallest part under them is U413, 0.78 mm. **The heater budget depends on these.** |
| 6 | **GNSS-jack foam glands** | closed-cell PE, 6 mm, 12 x 14 mm, 8 mm hole 7.3 mm from one 12 mm edge, slit to that edge | 2 | Round each GNSS plug's nut, pushed into its notch after the cable is on. **The heater budget depends on these.** |
| 7 | Zip ties | 3 mm | 2 | In the grooves at y 44 and 100. |
| 8 | **Prop pads** | silicone rubber disc, 50 Shore A, 4.0 mm across, 2.0 mm thick | 2 | On the two props' seats in the bottom shell (a drop of silicone adhesive), before the board goes in. The board presses each in 0.3 mm. **The first bending mode depends on these** ("Bending modes (B7)"). |
| 9 | Screws through the lugs | M3 x 12 at H1, H2 (into the Brain-1's standoffs); M2 x 10 at H3, H4 (into the far-end bracket) | 2 + 2 | Each head sits in its boss's counterbore. **The first bending mode depends on these and on a stiff far-end bracket.** |

The DXFs (and SVGs of the same) are the foams seen from above the pod, in mm, in the board's frame with y negated (as
the STLs). The roof foam's adhesive side faces the viewer; the floor foam's faces away. The outlines are not symmetric,
so tell the die-cutter which side carries the adhesive. PE foam's service limit is about 80 C (crosslinked PE about
100 C). The zone runs at 65 C, and the foam touches no part.

## Thermal (thermal_cover.txt)

These runs use `sim/thermal_layout.py`'s own forward solve on the accepted layout (`build/thermal_layout_revb.json`:
65 C, groups 0.15-1.8 W, 7.2 W in all), with h over the zone replaced per case. With no override it reproduces the
acceptance.

| h over the zone | Lab to prop wash | Lab to hot day | Hottest part | Prop-wash heaters |
|---|---:|---:|---:|---:|
| 4.0 (the model) | 1.39 C | 1.18 C | 80.6 C | 7.08 W of 7.2 |
| round seven's cover, by the same 1-D estimate (lab 3.87, flight 5.69) | 11.11 | 0.35 | 79.9 | **8.00 W: all four loops at their 2.0 W limit** |
| round eight (lab 3.20, flight 4.35) | 2.76 | 0.69 | 80.5 | 7.48 W |

The table above is the run in `thermal_cover.txt`, with round eight's 3 mm roof foam and the still-air lab case. The
model has since moved on:

- The thermal agents now calibrate with the lab fan (lab h = flight h).
- They chose 9 mm of roof foam on the f953 layout (docs/THERMAL.md sections 6, 8 and 10).
- Their forward solve (`sim/thermal_layout.py --show build/thermal_layout_revb_cover.json --zone-h H,H`) gives the
  heaters in prop wash:

| h over the zone | Prop-wash heaters | |
|---|---:|---|
| 3.56: 9 mm roof foam, each foam whole (the thermal agents' design point) | 6.56 W of 7.2 | |
| 3.84: the same with the foams' cut-outs and the caps (`check_cover.txt`) | **6.89 W** | the cap holds |
| 4.01: the same with e 0.9 everywhere | 7.09 W | |
| 4.22: 3.84 + 10 % | 7.33 W | 0.13 W over the cap |

- **The flight h is where the pod's budget bites.**
  - Round seven's cover (thin air gaps) would need more than the pod's 8 W hardware maximum.
  - Round eight needs 7.48 W, against the 7.2 W the layout was searched for.
  - Neither meets the 1.6 C acceptance with this heater layout.
- **No passive cover can give the model's single h of 4 in still air and in prop wash.** The model needs h_zone per
  case: lab 3.2, flight 4.35. The heater layout then needs searching again, with the budget question answered then.
  That is a model change, not made here.
- **The cover's leaks** (the gaskets' runs, the GNSS notches) are not in the model. The gaskets and glands are part of
  the cover.
- **The rest of the pod is bare and its holes are the Brain-1's**, so h outside the zone and the holes' path are as
  the model has them.

## Mass

| Item | Mass |
|---|---:|
| Shells and caps, printed solid in PETG | **63.6 g** (top 32.4 + bottom 27.0 + caps 4.3), from the STLs' 50.1 cm3 at 1.27 g/cm3; the props and lugs add 3.3 g |
| The same in ASA | 53.6 g |
| Foams, closed-cell PE at 30 kg/m3 | **3.6 g** (roof 2.14 g, 71.4 cm3; floor 1.49 g, 49.6 cm3), from their STLs |
| **The cover** | **67.2 g** in PETG (57.2 g in ASA); the gaskets, glands and prop pads under 1 g more. RC3's: 67.6 g (above) |
| Before the props and lugs (2026-11-26) | 63.9 g |
| Round eight with 3 mm of roof foam, for comparison | 63.0 g (60.5 + about 2.5 of foam) |
| Round seven, for comparison | 54.4 g (42.9 cm3) |

## Files

The files are the ECP5's, cut down for the pod's zone-only cover:

- `cover.scad`, with the foams and the caps as fitted
- `board.scad` and `board_scad.py`
- the STLs: `cover_top.stl`, `cover_bottom.stl`, `cover_caps.stl` (to print), and, for the check,
  `cover_caps_fitted.stl`, `cover_foam_roof.stl` and `cover_foam_floor.stl`
- the foams' die-cut outlines: `foam_roof_9mm.dxf` / `.svg`, `foam_floor_6mm.dxf` / `.svg`
- `parts.py`, with the pod's footprints (the Samtec MMCX at 3.45 mm) and `model_boxes.json`
- `check_cover.py`
- `figures.py`
- `build.py`
- `thermal_cover.py`

The renders go in `docs/images/revb/mech/`.

![top plan](../docs/images/revb/mech/cover_top_plan.png)
![bottom plan](../docs/images/revb/mech/cover_bottom_plan.png)
![sections](../docs/images/revb/mech/cover_sections.png)
![GNSS 1 side](../docs/images/revb/mech/cover_gnss1_side.png)
![underside](../docs/images/revb/mech/cover_underside.png)
![caps](../docs/images/revb/mech/cover_caps.png)
