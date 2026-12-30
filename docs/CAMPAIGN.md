# Campaign guide: the heated zone's set point, calibration and settle times

For whoever plans and flies a campaign with either board: the pod (DroneChirp-TXR, RC2.1; RC3 where it says so) or
DroneChirp-ECP5.
One file for both boards; it is the same in both repos.

It answers five questions:
1. What set point to use for the campaign's air temperature.
2. Where, and in what air, to calibrate.
3. How long to wait before a map, and what status bit to wait for.
4. How to handle the board on the ground on a hot day.
5. What to log.

Since the audit of 2026-12-28 it answers three more, in sections 7 to 9:

6. What attenuation to fly a beam map at.
7. What to do in the low band, where the link is weak.
8. Whose permission a flight needs.

**Nothing here is measured.** Every number of sections 1 to 6 comes from the plate model: `sim/thermal_window.py` (the set points) and
`sim/thermal_transient.py` (the times), written up in [THERMAL.md](THERMAL.md) sections 12-15 (each board's own copy). The first board's
bring-up (the pod's [docs/BRINGUP.md](https://github.com/gallicchio/DroneChirp-TXR/blob/main/docs/BRINGUP.md), phase 8;
the ECP5's bring-up will follow its pattern) replaces them. The rule and the limits were adopted by the
coordinator on 2026-12-01. Sections 7 to 9 come from a link budget with estimated system temperatures (the audit of
2026-12-28, topic concept, in DroneChirp-ECP5 `docs/audit_2026-12-28/concept/`); each telescope's own figures replace
them.

## 1. The set point for the campaign's air

**The rule** (the coordinator, 2026-12-01):
- **DroneChirp-ECP5:** set point = flight air + 45 C, held between 25 and 65 C, **with a foam sleeve on each of its two GNSS plugs** (its
  `mech/README.md`, item 13), always. The owner's choice of 2026-12-29; it was + 55 C;
- **the pod's RC3:** set point = flight air + 55 C, held between 25 and 65 C (out of date: see below);
- **the pod's RC2.1:** set point = flight air + its own offset, held between 25 and 65 C. The offset is +48 C until
  bring-up step 3.6 has measured the pod's +5V under heater load; then take it from the table below;
- **every board, above 36 C air:** set point = flight air + 29 C, up to 70 C;
- 65.00 C is the default. It serves flight air from about +20 to +36 C (ECP5), +10 to +36 C (RC3) and +17 to +36 C (RC2.1 at +48).

| Flight air | Pod RC2.1 (at +48) | Pod RC3 | ECP5 |
|---|---|---|---|
| -20 C | 28 C | 35 C | 25 C |
| -10 C | 38 C | 45 C | 35 C |
| 0 C | 48 C | 55 C | 45 C |
| 10 C | 58 C | 65 C | 55 C |
| 20 C | 65 C | 65 C | 65 C |
| 30 C | 65 C | 65 C | 65 C |
| 40 C | 69 C | 69 C | 69 C |

**Why there is a window.** The zone's four heater loops regulate only while the set point is far enough above the
air for every loop to need some heat, and near enough for every loop to have enough.
- Too close to the air, and the zone's own parts hold it above the set point: a loop sits at 0 W.
- Too far above the air, and a heater group reaches its limit.
- A set point outside the window costs 5 to 20 times the level stability of one inside it (section 3).

In flight, with the cover on (hover and transit, the cover's h 10 % either way, and headroom: every loop between
0.05 W and 95 % of its limit), the set point may sit this far above the air:

| Board | At the nominal supply | At the supply's low corner | The rule's offset |
|---|---|---|---|
| Pod RC2.1 | 26.8 to 60.5 C | to about 50 C with +5V at 4.52 V | +48 C (or step 3.6's) |
| Pod RC3 | 26.5 to 63.0 C | to 56.6 C (SYZYGY 5 V at 4.50 V, 3.3 V at -5 %) | +55 C |
| ECP5, sleeves on the GNSS plugs | 23.6 to 51.4 C | to about 47 C (+5V_HEAT at its 4.67 V drone minimum; an estimate) | +45 C |

**Why the ECP5's offset is +45 C and no longer +55 C** (DroneChirp-ECP5 `docs/THERMAL.md` 17.3 and 17.4, computed). The older model
left out the two GNSS jacks inside the zone and the cover's side walls. With them the window ends 10 C lower: at +55 C one loop
is at 96 % of its limit in a nominal hover, so "loop at floor or limit" would set. **With the plugs bare the window ends at 37.2 C,
so a flight without the sleeves is outside it.** What +45 C costs is the calibration's air (section 2): a 0 C flight can no longer be
calibrated in a 22 C room.
**The pod's rows are out of date too:** four side jacks stand in its zone, and with them no offset tried (+30 to +55 C) keeps its
timing inside the allowance with sleeves alone (DroneChirp-TXR `docs/THERMAL.md` 17). Do not plan a pod campaign from this table.

The cold side is the low-corner cold end less about 2 C, so the rule holds with any supply inside its tolerance.

**RC2.1's offset from its measured +5V.** RC2.1's BCP56 loops need about 4.9 V of +5V for full current, and its +5V
sags under heater load. Step 3.6 of the pod's bring-up records +5V with all four loops at full command; use that
reading:

| +5V under heater load | 4.52 V | 4.60 V | 4.70 V | 4.80 V | 4.90 V | 4.95 V or more |
|---|---|---|---|---|---|---|
| Cold end, flight | 50.1 C | 52.0 C | 54.4 C | 57.2 C | 59.5 C | 60.5 C |
| RC2.1's offset | +48 C | +50 C | +52 C | +55 C | +57 C | +58 C |

**The limits the firmware enforces:** a commanded set point between 25.00 and 70.00 C.
- 70 C is set by parts. On a 40 C day at 70 C the parts rated for 85 C with no dissipation of their own (band and tap
  switches, baluns, SAW filters) sit at 77-78 C. The junctions have room: the PLL about 92 C of 125 C.
- 25 C serves flight air down to about -30 C (RC3, ECP5) and -23 C (RC2.1 at +48).
- The firmware stores the set point as a number; the rule is the operator's, and this file holds it.

**The status bit to watch: "loop at floor or limit".** It sets when a loop has stayed under 50 mW, or over 95 % of
its group's limit, or the heaters' total over 95 % of the cap, for 10 s. If it sets in flight, the set point is wrong
for the air (or the supply is short). Land, change the set point, and calibrate at the new one.

## 2. Where and in what air to calibrate

**Calibrate at the set point you will fly.** A calibration holds only at its own set point: the firmware flags a
difference of more than 0.10 C. A whole-zone shift of 0.1 C is 0.001 dB of level and 0.2 ps of delay.

**Calibrate with the cover on and the fan on the cover** (one 120 mm fan, 5.5 +- 1 m/s; THERMAL.md section 4). The fan
makes the cover's outside as it is in prop wash, so only the air temperature differs between the calibration and
the flight.

**The air stream must reach the whole board, not the cover alone** (the audit of 2026-12-28, topic thermal_power, computed
for the ECP5 on the audit's own plate model; DroneChirp-ECP5 `docs/audit_2026-12-28/thermal_power/REPORT.md` B2 and C6):
- The model's calibration has the fan's air on the part of the board outside the cover as well, as prop wash has. If
  the fan cools the cover only and the ECP5's FPGA end stands in nearly still air, that end runs warmer, its heat comes
  into the zone over the bridges, and the calibration's band starts 36.4 C below the set point and not 26.2 C. A
  calibration for a 0 C flight (55 C in a 22 C room, by the rule of that day) then leaves two loops at 0 W. One 120 mm fan does not cover a
  235 mm board: use two, or one large enough, and check with a hand or an anemometer that air moves over the far end.
- Run the flight's bitstream and pattern during the calibration: 30 % more or less power at the FPGA end moves the
  band's warm end by 3.5 C.
- **Never take a calibration or a map of the zone in still air.** On a stand in still air at 25 C the ECP5's board
  beside the cold slot is at 66 C with every heater off, so the loop there sits at 0 W at any set point up to 70 C:
  still air regulates only from 64 C above the air. The fan is for the zone's map as well as for the FPGA
  (THERMAL.md section 16).
- On the ECP5 the two GNSS plugs carry their foam sleeves during the calibration as in flight (its
  `mech/README.md`, item 13).

**Calibrate in air below the set point by** 31.4 to 58.7 C (pod RC2.1), 30.6 to 60.0 C (pod RC3) or 26.7 to 52.9 C
(ECP5). The loops must regulate during the calibration too.

| Flight air | Pod RC2.1 (at +48): set point, calibration air | Pod RC3 | ECP5 |
|---|---|---|---|
| -20 C | 28 C: -30 to -4 C | 35 C: -25 to +4 C | 25 C: -27 to -2 C |
| -10 C | 38 C: -20 to +6 C | 45 C: -15 to +14 C | 35 C: -17 to +8 C |
| 0 C | 48 C: -10 to +16 C | 55 C: -5 to +24 C, a 22 C lab is fine | 45 C: -7 to +18 C, a cool room |
| 10 C | 58 C: 0 to +26 C, a 22 C lab | 65 C: +5 to +34 C, a 22 C lab | 55 C: +3 to +28 C, a 22 C lab |
| 20 to 30 C | 65 C: +7 to +33 C, a 22 C lab | 65 C: as above | 65 C: +13 to +38 C, a 22 C lab |
| 40 C | 69 C: +11 to +37 C, a 22 C lab | 69 C: +9 to +38 C, a 22 C lab | 69 C: +17 to +42 C, a 22 C lab |

(Each range is the set point less the calibration band, rounded inward.)

**A cold campaign needs a cold calibration.** A 22 C lab is too warm when the flight air is colder than about
+5 C (pod RC2.1 at +48), -2 C (pod RC3) or +4 C (ECP5): at the campaign's set point (under 53.4, 52.6 or 48.7 C) the
lab's loops would sit at 0 W and the zone would run hot and unregulated. The reason: under the cover, the zone's own
parts hold it about 25-31 C above the air with every heater off (more with the lab's fan at the low end of its h; on the ECP5's newer
model the first loop reaches 0 W at 22-27 C above it), so a
set point less than that above the calibration air leaves some loop with nothing to do. The calibration must
regulate, as the flight does, or it calibrates a different temperature map.
- Calibrate on site, in the campaign's own air, with the fan on the cover. This is the best case at any temperature:
  the calibration and the flight then differ only by the fan against the prop wash.
- Or calibrate in a cold box or a cold room held inside the range in the table.
- **A stronger fan does not substitute.** The foam, not the outside air, sets the zone's heat loss. However hard the
  fan blows, the zone's h rises at most 12 % above flight's, which moves the loops' floor by under 3 C.
- A thinner cover for the calibration does not substitute either: the calibration must see flight's h.

## 3. Warm-up, and the wait before a map

**Wait for the "ready to map" status bit.** It sets when all four loops have been inside +-0.2 C of the set point, no
loop is at a floor or limit, and the heaters' total power has changed by less than 30 mW over the last 120 s.
In every case modelled, that marks the output level within 10^-3 of where it ends. For 3 x 10^-4, the firmware's
tighter criterion is 18 mW over the last 180 s.

| After | Typical wait for "ready to map" | Allow | For 10^-4, allow |
|---|---|---|---|
| Switching the heaters on from cold, on the ground, 0 C | 12 min | 15 min | 25 min |
| A take-off on a cold or mild day | 7 min | 5 min is the least; 7 is safer | 10 min |
| A take-off on a hot day (40 C) | 10 min | 10 min | 15 min |
| A change from hover to transit, or back | 3.5 to 5.5 min | 5 min | 6 min |

- The +-0.2 C band alone is not enough. After a cold take-off the loops are back inside it in 4 minutes, but the level
  takes 5 minutes to come within 10^-3 and 10 minutes for 10^-4: the cover and the carrier are still drifting.
- A flight lasts 17 to 20 minutes. On a hot day, spend the settling time on the ground with the props or a fan
  running (section 4), not in the air.
- The firmware's warm-up timeout is 20 minutes. From cold at 0 C in still air the loops reach the band in 7 minutes
  at 65 C and 8.3 minutes at 70 C.
- **Warm up on the ground, out of the wind, and wait until the heaters' total has stopped falling** (the audit of
  2026-12-28, computed for the ECP5; REPORT.md C7). The loop sensors are in their band after 6 to 9 minutes in still
  air, but 20 minutes after switching on the heaters still give 2.3 W where the steady state takes 1.6 W: the board
  between the sensors is still filling. "Ready to map" asks for the total to change by less than 30 mW in 120 s, and
  that is the criterion; before a calibration, watch the total itself (a log at 1 Hz) and start when it is flat. In a
  10 m/s wind at 0 C the zone needs most of its 9 W to hold its set point, so a warm-up from cold in that wind is
  still 1.9 C low after 20 minutes: warm up sheltered, then take off.

**Within a map,** a change between hover and transit shifts the level by 0.001 to 0.004 dB when the set point follows
the rule (10^-3 is 0.0043 dB). Fly a map in one regime where the plan allows, and keep one attenuator state through
it. A dish's whole beam takes three states, each flown as a map of its own and tied to the next (section 7).

**Change the set point only on the ground, or with the outputs muted.** A new set point invalidates the calibration
and restarts the warm-up.

## 4. On the ground on a hot day

**In still air at 40 C the zone cannot regulate at any set point.** The zone's own parts hold it above the set point
with every heater at 0 W:
- the pod's loop sensors read up to 74 C;
- the ECP5's read up to 76 C.

So:
- **Pre-condition with the props turning or a fan on the cover** before take-off. "Ready to map" will not set in
  still hot air.
- **Keep the board shaded.** Sun on the cover is not in the model, and it adds to the same problem. An estimate
  (the audit of 2026-12-28, for the ECP5; REPORT.md B3): full sun on a dark cover in prop wash acts as air 26 C warmer
  over the roof and takes 4 C from the warm end of the flight band; on a white cover, 9 C and 1.4 C. On a 40 C day in
  the sun a dark cover leaves two loops at 0 W at the rule's +29 C. The ECP5's cover is to be printed white.
- **Do not leave the ECP5 powered and parked in still air near 49 C or above.** Its loop sensors then reach the 85 C
  over-temperature level with no heater on, and the firmware mutes the outputs. The pod reaches it near 51 C.
- The over-temperature levels stay at 85 C (trip) and 80 C (clear) on both boards.

## 5. What to log

At 1 Hz or faster, in flight and during the calibration:
1. each loop's sensor temperature and commanded power, and its measured current;
2. the heaters' total power and the cap in force;
3. the set point, and the set point stored with the calibration;
4. the status bits: "ready to map", "loop at floor or limit", the zone band, over-temperature;
5. every other thermometer on the board, and the one at the supply's entry;
6. the two thermistors under the transmit flip-flops and the two +2V5_CML Kelvin taps (ECP5 from rp13; pod from RC3);
7. both level detectors;
8. the injection fold's reading, and the eye-dither edges when they run;
9. the air's temperature and pressure where the board measures them, and the input voltages and currents.

The heaters' total is the best single record of the air flow the board was in. Keep it at full rate even when the
rest is decimated.

## 6. Where the numbers come from

| Number | Value | From |
|---|---|---|
| Flight band of (set point - air), pod RC2.1 | 26.8 to 60.5 C | `build/thermal_t1/window_rc21.txt` (pod repo) |
| Flight band, pod RC3 | 26.5 to 63.0 C | `build/thermal_t2/window_podA.txt` (pod repo; layout A) |
| Flight band, ECP5 | 23.6 to 51.4 C | `docs/audit_2026-12-28/thermal_power/heat_slide.json`, case c (ECP5 repo; sleeves, the two jacks and the side walls in the model) |
| Calibration band, pod RC2.1 | 31.4 to 58.7 C | the same pod RC2.1 file |
| Calibration band, pod RC3 | 30.6 to 60.0 C | the same pod RC3 file |
| Calibration band, ECP5 | 26.7 to 52.9 C | the same ECP5 file |
| Cold end at the supply's low corner | pod RC3 56.6 C, ECP5 about 47 C | the pod repo's `build/thermal_t2/window_podA.txt` (Simulation agent S6's derated powers); the ECP5's is an estimate: 51.4 C less the 4.5 C that the older model lost there |
| RC2.1's cold end against +5V | 50.1 C at 4.52 V to 60.5 C at 4.95 V | `build/thermal_t1/window_lowv.txt` (pod repo), each group at +5V (+5V - 0.5 V) / 11 ohm |
| Set point limits | 25.00 to 70.00 C | THERMAL.md 14 |
| Calibration tolerance on the set point | 0.10 C | THERMAL.md 14 |
| "Ready to map" | 30 mW over 120 s | THERMAL.md 13; `build/thermal_t1/csv_rc21/` (pod repo) |
| Over-temperature | 85 C trip, 80 C clear | firmware/src/config.h |

Assumed, and to be measured: the cover's h (THERMAL.md section 6), the transit state (30 % more outside convection
than hover), the carrier's lag (180 s), and the board's heat capacity (4.0 kJ/m2 K).

## 7. The level at the telescope: a pad and three attenuator states for a beam map

**The comb is too strong on a dish's axis, and must still be seen 60 dB down.** One attenuator state cannot do both.

Computed, not measured (`link.py`, `link_table.txt` and `link_results.json` in DroneChirp-ECP5
`docs/audit_2026-12-28/concept/`). The level is one comb line over the receiver's noise in one line spacing, on the
axis, 100 m away:

| Telescope (system temperature, an estimate) | Pattern | Attenuator 0 dB | Attenuator 31.75 dB |
|---|---|---|---|
| CHORD, one 6 m dish (30 K), 400-1500 MHz | CHORD_5g | +38 dB | +6 dB |
| DSA-2000, one 5 m dish (25 K), 700-2000 MHz | C_5 | +38 dB | +6 dB |
| CHIME, one feed on its cylinder (50 K), 400-800 MHz | CHIME_5g | +24 to +27 dB | -4 to -7 dB |
| A low-band dipole, 50-200 MHz | A_5 | -13 dB at 50 MHz to +10 dB at 200 MHz (section 8) | not needed at 100 m |

- **A receiver driven far over its noise is not linear.** Its intermodulation products fall on the comb's own lines,
  where nothing tells them from the signal, and they change with the beam.
- **With the attenuator alone a dish is never under its noise on the axis** closer than 204 to 220 m.
- **The usable window is about 24 dB wide.** Its top is the comb at the receiver's noise level. Its bottom is a line
  24 dB under the noise, where 0.1 s over 1.2 GHz still gives 10^-3 on a delay mode.
  - A receiver that stays linear to 13 dB over its noise has 37 dB. That 13 dB is an estimate of where a quantiser
    of a few bits starts to clip. Ask the telescope's people for theirs.

**The schedule for a dish at 100 m: a fixed 10 dB pad at the jack, and three states.**

| Map | Attenuator | Total with the pad | Serves the beam from | to |
|---|---|---|---|---|
| 1, the main lobe | 28.5 dB | 38.5 dB | the axis | -24 dB |
| 2, the near sidelobes | 8.5 dB | 18.5 dB | -20 dB | -44 dB |
| 3, the far sidelobes | 0 dB | 10 dB | -28 dB | -52 dB |

- A total attenuation of A dB serves the beam from -(38.5 - A) dB to -(62.3 - A) dB. Shift the three states by the
  same amount for another distance: at 300 m the level is 9 dB lower at every frequency.
- **Closer is not simply stronger for a dish.** At 30 m the level is 9.4 dB higher at 600 MHz but only 2.6 dB higher
  at 1.5 GHz, where a 6 m dish is deep in its near field.
- **From -52 to -62 dB** takes the pad off, or 1 s a point in place of 0.1 s.
- **Hover where two states overlap** (-20 to -24 dB between maps 1 and 2; -28 to -44 dB between 2 and 3), at the
  start and the end of each map, in both states. That ties each state to the next on the telescope itself.
- **Calibrate each state used, per comb line, with the pad and the flight cable on** (in the lab, at the set point,
  as section 2 says). The attenuator's states differ by tenths of a dB and by degrees, smoothly in frequency; the pad
  is part of the source from then on.
- **Change the state only between maps,** never inside one (section 3).
- **One CHIME feed needs no pad:** 27.5 dB of the attenuator brings the comb to its noise on the axis, and 0 dB
  serves the beam from -27 dB to -48 dB. Its -60 dB sidelobes at 100 to 300 m take 2 to 5 s for 10^-3 on a delay mode,
  and 24 to 55 s for 1 % on each line.
- **The telescope must record fast.** Channelised voltages, or visibilities every 10 ms or so, each line turned back
  by the logged path before anything is added up: at 10 m/s along the line of sight the phase turns by half a turn in
  10 ms at 1.5 GHz ([JACOBS_2026_REQUIREMENTS.md](research/JACOBS_2026_REQUIREMENTS.md) 4.4).

## 8. The low band's weak link

**Below about 100 MHz the comb is under the sky's noise at 100 m. Fly close, fit no pad, and attenuate no more than
the top of the band needs.**

The cause is the antenna, not the board. The BicoLOG 30100's gain by its data sheet (page 3, ±2 dB):

| Frequency | 30 MHz | 50 MHz | 80 MHz | 100 MHz | 150 MHz | 200 MHz | 300 MHz | 460 MHz to 1 GHz |
|---|---|---|---|---|---|---|---|---|
| Gain | -39 dBi | -30.5 dBi | -22 dBi | -18.5 dBi | -11 dBi | -7 dBi | -2 dBi | +1.3 dBi |

One line of row A's pattern (A_5) over the noise in one line spacing, for one dipole of 6 dBi looking up, the sky at
60 K x (wavelength in metres)^2.55 plus 300 K (an estimate), attenuator at 0 dB (`link_table.txt`, as section 7):

| Distance | 50 MHz | 80 MHz | 100 MHz | 150 MHz | 200 MHz |
|---|---|---|---|---|---|
| 30 m | -2.2 dB | +6.9 dB | +10.5 dB | +17.1 dB | +20.4 dB |
| 100 m | -12.7 dB | -3.5 dB | 0.0 dB | +6.6 dB | +9.9 dB |
| 300 m | -22.2 dB | -13.1 dB | -9.5 dB | -2.9 dB | +0.4 dB |

- **Fly the low band at 30 m:** 10.5 dB more than at 100 m.
- **The slope across the band is 23 dB,** from 50 to 200 MHz at any one distance. That is nearly the whole window of
  section 7 before any beam is mapped. The top of the band sets the receiver's level; the bottom sets the time.
- **Fit no pad.** At 100 m the strongest line under 200 MHz is 10 dB over the noise, inside noise + 13 dB. At 30 m it
  is 20 dB over: attenuate only as far as the receiver's people ask for the top of the band, and pay for it in time
  at 50 MHz.
- **Count the time.** Toward the horizon, 20 dB down the dipole's pattern, at 50 MHz: 10^-3 on a delay mode takes 6 s
  a point at 100 m and 0.6 s at 30 m; 1 % on each line takes 15 s and 1.3 s.
- **Row A's pattern fills 10 to 350 MHz.** Its lines from 200 to 350 MHz carry 0.8 dB less power than those from 50 to
  200 MHz, and leave through an antenna gain that is 15 to 30 dB higher than at 50 to 100 MHz. A low-band receiver
  that passes them has its linearity set by lines it does not want (`comb_regions.txt`, same folder). Ask what the
  array's front end passes above 200 MHz.
- **A pattern shaped for one low-band array would give much of this back:** only its band, and more of the power at
  the low end, against the antenna's slope. None exists yet. It is a pattern, not copper.
- Below 30 MHz and above 1 GHz the BicoLOG is outside its rating.

## 9. Permission to radiate

**This is not legal advice, and it is incomplete.** One evening's reading of the United States' rules, on
2026-12-28, for the audit (its `REPORT.md` 3.8, and the last table of `link_table.txt`). Canada's rules were not read.

- **The comb is an intentional emission across bands where unlicensed devices may not transmit on purpose.** 47 CFR
  15.205 allows only spurious emissions in its restricted bands, and the comb covers 240-285, 322-335.4, 399.9-410,
  608-614, 960-1240, 1300-1427 and 1435-1626.5 MHz of them. The patterns notch the GNSS bands by 21 to 25 dB and
  nothing else.
- **So a flight needs a licence, not Part 15:** in the United States an experimental licence that names the site, the
  bands, the power and the dates. How long one takes was not looked up: ask early.
- **It needs the host observatory's consent as well,** and its schedule: the drone radiates into every antenna on the
  site, not only the one under test.
- **CHIME and CHORD stand in Canada.** ISED's rules apply there, not the FCC's, and nobody on this project has read
  them yet.
- **1400-1427 MHz and 608-614 MHz are passive bands, closed to all transmitters** (the United States' footnote US246
  and the Radio Regulations' 5.340, from NRAO's summaries; the primary text was not read). Rows C and D and CHORD's
  pattern radiate through 1400-1427 MHz, which holds the hydrogen line. Raise that band by name in the application
  and with the observatory. Do not assume that a licence covers it.
- **As a yardstick only,** the strongest line at 0 dB of attenuation against the general limit of 47 CFR 15.209
  (the line's power in 120 kHz below 1 GHz, in 1 MHz above):

  | Pattern | Where | Against the limit |
  |---|---|---|
  | A_5 | 50 and 100 MHz | under by 17 and 9 dB |
  | A_5 | 200 to 350 MHz | over by 2.7 to 7.5 dB |
  | B_5 | 300 to 950 MHz | over by 4.2 to 7.5 dB |
  | CHIME_5g | 400 to 800 MHz | over by 4.7 to 5.0 dB |
  | C_5 | 700 to 950 MHz | over by 6.3 dB |
  | D_5 | 300 to 950 MHz | over by 1.9 to 5.2 dB |
  | CHORD_5g | 600 to 950 MHz | over by 1.8 dB (under by 1.5 dB at 300 MHz) |
  | all | above 960 MHz | under by 4 to 6 dB |

  With section 7's 10 dB pad on, every line is under it by 2.5 dB or more. That is a level, not a permission.
- **Fly at the highest attenuation the map allows** (section 7), and mute the outputs on the ground and in transit.
- **The aircraft has its own rules:** flights above 122 m need an authorisation in both countries (from memory, not
  read for this guide).
- A notch at 1400-1427 MHz, for flights near other observatories, is a pattern nobody has designed yet.
