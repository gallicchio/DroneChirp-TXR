# DroneChirp-TXR rev B: what changes and where it goes

Rev B (2026-11-23, CLAUDE_CODE_CHAT.md Prompts 13-18) folds in the band plan, the integrated filters, the consigned
parts and the on-pod GNSS timing receiver. Each change and the study behind it (this table is rev A to rev B as of
RC2.1; RC3's changes, among them the board's 161.5 mm, the squarer made DNP and the heater set, are in
[docs/RC3_PLAN.md](RC3_PLAN.md) and [docs/review/DECISIONS.md](review/DECISIONS.md)):

| Block | Rev A (as routed 2026-11-23) | Rev B | Why (document) |
|---|---|---|---|
| Band plan | high 300-1500, low 10-250, L 650-1950, broadband 10-1875 MHz | **A 10-350, B 200-1100, C 650-1875, D 200-1500 MHz** (until 2026-11-25 C 900-1875 and D 200-1875); C and D stop GNSS L1 in hardware, and their patterns notch the L2 group | Jason's choice (Prompt 13); C and D re-aimed at DSA-2000 and CHORD (Prompt 32, the section below); L2 from docs/gnss_timing/FRONTEND.md 3.5, fix 1 |
| Row A | LC ladder | the low band's LC ladder refit to 350 MHz (lpA, 15 parts) + **LFCG-360+** | sim/integrated_filters/README.md 3.2 |
| Row B | LC ladder | LC elliptic high-pass (hp200) + LC elliptic low-pass (lp1300) + **LFCG-1200+** | 3.3 |
| Row C | LC ladder with PCT GNSS arms | **Since 2026-11-25 chain C-7: the high-pass at 650 MHz (hp650)** + 3 x B8666 + LFCG-1800+ (4.25 dB mean loss; 1559-1610 MHz 22.7 dB, 20.7 worst of 300 boards; 650 / 700 / 900 MHz -5.8 / -5.0 / -3.8 dB; 0.5-500 MHz 47 dB). Before that LC high-pass (hp900) + **3 x B8666** + **LFCG-1800+** (chain C-6, 2026-11-24: 4.29 dB mean loss; 22.8 dB over 1559-1610 MHz, 20.7 on the worst of 300 boards; HI -3.6 dB, 0.07 dB ripple). Until 2026-11-24 C-4, with an N016MD9S | 3.4, 4; the section below |
| Row D | LC ladder with PCT GNSS arms | **Since 2026-11-25 chain D-6: D-5 with a Mini-Circuits LFCV-1450+ (consigned) ahead of its LFCG-1800+**, CHORD's row: 1700-2900 MHz 47.4 dB nominal, 39.9 worst of 300 boards (D-5: 5 dB); GNSS 54 dB nominal, 26 worst; 1400 / 1450 / 1500 MHz -5.0 / -6.6 / -14.3 dB; 2.88 dB mean loss. Before that LC high-pass (hp200) + **rev A's elliptic low-pass with four PCT GNSS arms (lpg4)**, refitted over an ensemble of boards for 1545-1625 MHz + **LFCG-1800+** (chain D-5, 2026-11-24: 2.76 dB mean loss; GNSS 40.3 dB nominal, 35.4 median, 26.3 at 2.5 %, 19.0 worst of 300; HI -4.2 dB, 0.44 dB ripple; 1750 MHz -7.9 dB, -11.8 worst). Until 2026-11-24 D-1, with two N016MD9S | the section below |
| Band switches | 4 x ADRF5040 + LM2776 (-3.3 V) | **4 x PE42540** (no negative supply: the LM2776, its parts and the -3V3 monitor go) | sim/consigned_parts/README.md |
| Detectors | 2 x LTC5582 (from 40 MHz) | **2 x ADL5904** (specified at 10 MHz); the tap goes from 470 to 220 ohm | same |
| Reference squarer | LTC6957-2 (1.8 ps/C) | **LTC6957-1** (0.15 ps/C), LVPECL out with its terminations | same |
| Regulators' NR/SS resistors | thick film | **thin film** (+-25 ppm/C) | same |
| Flip-flops | 2 x NB7V52M | **4 x NB7V52M**: 2 transmit, 2 GNSS samplers (consigned from Digi-Key) | FRONTEND.md 2.3 |
| GNSS timing receiver | none | two L1 front ends, each 4 SAFFB1G56AC0F0A SAWs, 4 BGA524N6 LNAs and a pi-pad, in shield frames; samplers on ADCLK944 Q1/Q3; injection networks; four HD3SS3212s, two a lane (the RX mux U711 / U811 and, since P28, the tap switch U712 / U812), all on S2; an LP5907-2.8; an MMCX input each; the F9P's PPS to S11; S_RX_SEL on S2 and S_GNSS_EN on S3 | FRONTEND.md, GATEWARE.md |
| Board | 80 x 123 mm T, four layers | **80 x 155.5 mm** T: a 26.5 mm GNSS strip below the cold slot (two cans a lane), and the rows 6 mm longer; **six layers** since 2026-11-25 (JLC06161H-7628, DroneChirp-ECP5's stack: round seven's added lines did not route on four) | this document; docs/LAYOUT.md, "Six layers" |

## Floorplan (y down from the connector end)

```
y 0-13      tongue: J1 underneath; PTC, ferrite, translators              (unchanged)
y 13-24     cold end: the three regulators and their shunts, the LEDs     (unchanged)
y 24-27     cold slot; bridges lane 0, centre, lane 1                      (unchanged)
y 27-49     GNSS strip (new): two shield frames, x 19-37 and 43-61, each a two-compartment front end;
            MMCX inputs at the frames' outer top corners (pigtails out through the cover);
            the HD3SS3212 RX mux and the LP5907 between the frames, by the centre bridge
y 49-...    the flip-flop row: transmit flip-flops at the columns (x 15 / 67), each GNSS sampler beside its flip-flop
            toward the middle, the injection network between them; then the baluns, the incoming PE42540s,
            the four rows (A at the edge ... D toward the middle), the outgoing PE42540s, the stub sections, the
            detector taps, the attenuators, the pads, the ESD diodes
the middle  the clock section, the heater op-amp and gates, the pMCU (moved down with the strip)
far end     the SMA slot and the jacks                                    (unchanged layout)
```

**The GNSS strip's rules:**
- **Front end in the zone:** its SAWs' delay drifts +-1.3 ps there and 35-60 ps outside (FRONTEND.md 2.8).
- **Inputs:** MMCX on the frames themselves, not edge SMAs. An edge SMA's input line would cross the transmit lane
  (x 14 / 66) at -72 dBm noise level.
- **The transmit lanes** now run 22 mm further, beside the frames (x 11-18 / 62-69), on F.Cu with fences, before
  reaching their flip-flops. The frames' walls stand between.
- **Isolation targets** (FRONTEND.md 3.3, 3.4): 43-59 dB from each transmit flip-flop to its GNSS input, and at most
  -19 dB from each GNSS input back to each transmit jack.

## Decided during the build (2026-11-23)

- **No L2/L5 ceramic notches in rev B.** The study's "+L2L5" chains needed two more notch parts a row. The parts search
  (docs/research/REVB_PARTS.md) found:
  - no catalogue L5 (1176 MHz) part;
  - the one L2 part, Knowles DLI N012ME9S: 8.9 x 7.6 mm, $100-170, 16 weeks, 20 dB only over 1222-1233 MHz (the
    L2 group is 1197-1257), and 3-6 dB of loss at 1300-1350 MHz, inside C's and D's pass band.

  C and D are the plain chains C-4 and D-1, so their pass bands lose about 1-2 dB less. Their patterns notch the L2
  group (FRONTEND.md 3.5, fix 1: -17 to -19 dB). At typical antenna isolation that costs the F9Ps' L2 under 1.4 dB of
  C/N0; at poor isolation, 14-18 dB. The isolation measurement (docs/gnss_timing/ISOLATION_MEASUREMENT.md) decides
  between leaving it, flying C and D attenuated or with the F9Ps on L1 only, and ordering custom notches for a rev C.
- **The PE42540s need one inverter a channel, not two.** Their throws pair RF1-RF2 and RF3-RF4 between the facing
  switches: V1 is inverted and V2 shared (gen/bank.py).
- **The BGA524N6's PON may not exceed VCC + 0.3 V,** even with VCC off. So S3 switches the LP5907 (its EN) and each
  LNA's PON is tied to its supply.
- **The 10 dB pad's series arm is the stocked "R 75 TF"** (10.3 dB). The 71.5 ohm thin film had 18 in stock.

## Cost (mfg/cost_estimate.py, 2026-11-23)

**Now (2026-11-24, rows C-6 and D-5, no N016MD9S):** 5 boards, 2 assembled: **$1,665-1,749**, or **$832-875 an
assembled board**. The breakdown:
- 120 Extended codes: the lpg4 values add 16 ($43);
- consigned $325 in 4 lines: NB7V52M $152, PE42540 $108, ADL5904 $33, B8666 $23;
- duty and shipping $450-483;
- nothing short at JLCPCB.

As first estimated with C-4 and D-1 (2026-11-23): 5 boards, 2 assembled: **$4,630-4,714**, or **$2,315-2,357 an
assembled board** (rev A: $680-710).

| line | 5 boards, 2 assembled |
|---|---:|
| bare boards, 80 x 156 mm | $66-117 |
| assembly fees (104 Extended codes; two sides) | $392 |
| parts at JLCPCB (130 lines) | $370 |
| **consigned from Digi-Key** (5 lines, one spare each, and the 2 % fee) | **$2,574** |
| the hand-fitted cans | $8 |
| duty (35 %) and shipping | $1,219-1,252 |

**The N016MD9S notches are $2,216 of the consigned parts:** 6 a board at $170.48, a 16-week order with none
stocked. The rest of the consignment is NB7V52M $152, PE42540 $108, ADL5904 $33 and B8666 $16.

**Superseded on 2026-11-24 (Prompts 20-21): the N016MD9S are gone; rows C and D are C-6 and D-5.** The options as they were:
- row D with one N016MD9S instead of two: about 20 dB of stop band, with the pattern's own L1 notch on top;
- row C with no N016MD9S. Checked 2026-11-24 (the next section): two B8666s give only 16 dB; three give
  22.8 dB (20.7 on the worst board), with a flatter HI line;
- the notches fitted on one board only, a 0 ohm in place of each where the footprint allows (it does not today).

## Why the filters went integrated, and what the notches buy (2026-11-24, CLAUDE_CODE_CHAT.md Prompt 20)

**What is and is not consigned or hand work.**
- Nothing on the board is soldered by hand. JLCPCB places and reflows every part, consigned ones included. The one
  manual step is pressing the four GNSS shield lids onto their reflowed clips.
- The LTCC low-passes (LFCG-360+, -1200+, -1800+) are JLCPCB stock, genuine Mini-Circuits, $3.54-5.40: about $33 a
  board.
- The consigned filter parts are in rows C and D only: the B8666 ($1.74; consigned only because JLCPCB has none) and
  the N016MD9S ($170.48).
- The filter parts a channel fell from 89 (rev A's LC) to 61.

**Why each row changed.**
- **A and B:** the sub-GHz edges stay LC. No integrated part makes them, and at 3-650 nH the lands hardly matter. An
  LTCC low-pass now takes the GHz stop band: in an LTCC part the lands sit at a 50 ohm port, not inside a resonator.
  Cost: one $4-5 stock part a row.
- **C and D: the GNSS stop.** Rev A made it with LC traps near 1.6 GHz, about 2 nH each, where an 0402's lands
  (0.1-0.3 nH) move the zeros 40-80 MHz (sim/PATH_MODEL.md). The HI line is 130 MHz below the stop, and no LC value set
  kept both the 25 dB stop and 1400-1450 MHz across that land range (Response 8). On the model's 504 boards, rev A's
  rows gave:
  - 1420 MHz at -6.7 dB span, with 1.4-2.6 dB of ripple;
  - 1450 MHz at -13 to -14 dB;
  - a 7.8-11 dB board-to-board spread at 1420 MHz;
  - a worst-board GNSS stop of 21-27 dB.

  Chains C-4 and D-1 put 1400-1427 MHz at -4.4 and -4.8 dB with 0.34 and 0.67 dB of smooth tilt, and hold at least
  28 dB at GNSS on every board. That was the "significantly better" of Prompt 18.

**The price was not.** The study listed the N016MD9S as "Knowles distributors, unverified". The parts survey found
$170.48 during the build. With spares and the 35 % duty, the notches are about $1,500 of the roughly $1,640 rise per
assembled board. That should have gone back to Jason as a decision then.

**Cheaper rows** (sim/integrated_filters/cheaper_chains.py, the same machinery: span at 65 C, 300 boards):

| chain | parts in the GNSS stop | N016MD9S a channel | GNSS 1559-1610: nominal; worst | 1400-1427 MHz: level; ripple | mean loss |
|---|---|---:|---|---|---:|
| C-4 (as built) | B8666 + N016MD9S + B8666 | 1 | 31.8; 28.2 | -4.5; 0.34 | 4.27 |
| C-2 | B8666 + N016MD9S | 1 | 26.1; 23.6 | -4.1; 0.29 | 3.83 |
| **C-6** | 3 x B8666 | 0 | 22.8; 20.7 | **-3.6; 0.07** | 4.29 |
| C-5 | 2 x B8666 | 0 | 16.2; 14.9 | -3.4; 0.07 | 3.85 |
| D-1 (as built) | 2 x N016MD9S | 2 | 31.9; 28.1 | -4.8; 0.67 | 2.80 |
| D-3 | 1 x N016MD9S | 1 | 19.9; 17.6 | -3.7; 0.35 | 2.62 |
| D-4 | none (the LFCG-1800+ alone) | 0 | 3.0; 2.6 | -2.7; 0.04 | 2.30 |
| rev A broadband LC traps (for comparison; decision_scenarios S1, no LFCG) | 3 PCT arms | 0 | 33-35; 21-29 by land | -6.7; 2.6 (-14 at 1450) | 2.54 |

- The B8666 cannot serve row D: it cuts below about 600 MHz.
- C-6's stop rests on the B8666 alone, whose rejection at 1606-1610 MHz (GLONASS's upper edge, the mask's worst point)
  is a typical curve with no limit. Get RF360's data before relying on it.
- **The 25 dB is the mask the L-band row was given, not a number derived from the drone.** The pattern's own L1 notch
  adds to the hardware stop, and the antenna isolation (docs/gnss_timing/ISOLATION_MEASUREMENT.md) is unmeasured.
- **Jason's choice (Prompt 21, 2026-11-24):** C-6, and in row D rev A-style LC traps, not D-3 ("I wouldn't mind
  saving even more"). The traps were fitted three ways (sim/integrated_filters/chains.py SECTION_FIT). Worst of 300
  boards / median at 1559-1610 MHz:

  | fit | worst | median |
  |---|---|---|
  | at the nominal board | 10 dB | 28 dB |
  | over 16 boards at once | 11 dB | 32 dB |
  | **over 16 boards, the stop widened to 1545-1625 MHz** (Jason: "widen the band a little"), tank inductors allowed to 10 nH | **19.0 dB (2.5 %: 26.3)** | **35.4 dB** |

  The last is D-5. It costs the 1750 MHz shoulder: -7.9 dB nominal, -11.8 dB on the worst board.

**The order's cost by row choice** (mfg/cost_estimate.py's model: 5 bare boards, duty 35 %, one spare a consigned line):

| rows C, D | N016MD9S a board | 2 assembled: total; a board | 1 assembled: total |
|---|---:|---|---|
| C-4, D-1 (as drawn) | 6 | $4,629-4,713; $2,315-2,356 | $2,789-2,872 |
| C-6, D-3 | 2 | $2,761-2,844; $1,380-1,422 | $1,854-1,938 |
| C-6, D-4 or LC traps | 0 | $1,592-1,676; $796-838 | $1,159-1,243 |

- **The second assembled board costs about $430-830** on top of the first. Halving the order saves less than the notches do.
- **Little else is left to cut.** Of the 104 Extended codes ($2.70 each an order), 74 are the filters' exact C0G and LQW
  values. Perhaps 8-10 could become Basic parts (a duplicate 330 pF code, 1 nF, 10 nF, 470 nF): about $15 a board.
- **Without a notch part, row D has no L1 stop** (D-4: 3 dB) except the pattern's own notch. The drone's F9Ps already
  reported L2 jamming through the whole 2026-01-15 log. Rev A's LC traps give 21-29 dB for pennies, at the HI line's
  expense; row C (C-6) would then be the flat HI row.

## Open items carried into rev B

- **Notch-part data:** the B8666's rejection at 1606-1610 MHz is unspecified. Get the makers' S-parameters and samples
  before ordering (sim/integrated_filters/README.md 9).
- **Antenna isolation:** measure the drone's transmit-to-GNSS isolation (docs/gnss_timing/ISOLATION_MEASUREMENT.md).
  It decides whether the L2/L5 notches stay.
- **Thermal:** the thermal layout is rerun for the larger zone and +0.75 W.
- **Firmware and gateware:**
  - firmware: the band table (A-D), the PE42540's control, the ADL5904's scaling;
  - gateware: S2/S3/S11, the DDC tiers (docs/gnss_timing/GATEWARE.md).
- **REF IN's pad (2026-11-24, docs/gnss_timing/GPSDO_LESSONS.md 2):** R103 150 -> 37.4 ohm, **done 2026-11-24** (a
  value change only; gen/sch_signal.py ref_input). As drawn, the pad is loaded by the LTC6957's 2 k: 81 ohm in and no attenuation, so the documented -4 to
  +16 dBm range is really 0.4-3.9 Vpp at IN+. With 37.4 ohm it gives 50 ohm in and -6 dB. It is the same footprint
  and the same nets. The alternative is to keep 150 ohm and correct the range to -10 to +10 dBm.

## Rows C and D re-aimed at CHORD and DSA-2000 (2026-11-25, Prompts 31-32)

**Jason: "CHORD is the number one target for this, so if CHORD is really held back by the Brain-1, we should probably
switch to either the 5 Gbit/sec ECP5 ... or the Kira."**

- **It is not the Brain-1.**
  - CHORD samples at 3.2 GS/s and folds 1.7-2.9 GHz onto its 300-1500 MHz band. Row D-5 passed 1750-1875 MHz at about
    5 dB.
  - A CHORD-weighted pattern got -31 to -36 dB folded into the band at 3.75 Gb/s. 5, 6 and 10 Gb/s got -33, -34 and -38.
  - With an LFCV-1450+ added to row D, 3.75 Gb/s gets -60 dB, and still -55 dB if CHORD had no anti-alias filter at all
    (sim/patterns_instrument/README.md).
- **Jason chose to stay on the Brain-1, with:**
  - **D-6:** D-5 and an LFCV-1450+. A 200-1500 MHz row: 47 dB at 1.7-2.9 GHz (40 on the worst board), for 0.8 dB more
    mean loss.
  - **C-7:** the high-pass moved from 900 to 650 MHz, so one row covers DSA-2000's 0.7-1.875 GHz. The L1 stop is
    unchanged (22.7 dB, 20.7 worst). The B8666s add tilt at 650-900 MHz: 650 / 700 / 900 MHz at -5.8 / -5.0 / -3.8 dB.
  - **The TLV9064 gate swap,** so the last structural net routes.
- **The LFCV-1450+ is consigned** (JLCPCB C4989879, 0 in stock; Mini-Circuits about $6.25). That makes five consigned
  lines.
- **The Kria and ECP5 options stay in PLAN.md section 15** (docs/research/KRIA_CARRIER.md).
