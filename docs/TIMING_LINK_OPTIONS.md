# A two-way timing link on the DroneChirp boards: how hard, and what it would buy

2026-12-26. Written by the session that plans the owner's projects, in answer to the owner's question below.
**Nothing here is measured on a radio.** The numbers are computed or simulated, on assumed reflection levels;
section 7 lists what they rest on. The simulations and the longer analysis are kept with the owner's planning
notes, outside this repository.

## The question (the owner, 2026-12-26)

> If the RabbitEars works, how hard would it be to incorporate a version of it onto the two DroneChirp boards? The
> idea would be to compare the following: 1. GPSDO-only real-time clock input on the drone with GNSS recording for
> post processing (current setup). 2. Two-way transfer of 10 MHz or 125 MHz from a good ground GPSDO that is also
> used to derive the receiver's sample clock. Here, the drone would have a small omnidirectional 5.8 GHz antenna
> just under the BicoLOG so that the time transfer can take into account the actual position and motion of the phase
> center that matters. 3. Similar, but at a frequency that the BicoLOG itself can reliably radiate for this purpose.
> 4. Each of the previous schemes, but with multiple ground stations. Would the drone look at all of them or
> round-robin between them? How accurate could the positioning be? Would it help for the stations to see and measure
> each other's distances too?

## In short

- **On the ECP5 board it is a rev B job of moderate size; on the pod it does not fit.** The ECP5 board has a free
  lane at the radio's own 5 Gb/s and power to spare, but the lane is not routed out and the FPGA is full. The pod
  has no free lane and no spare power. Neither release needs to wait for it.
- **What a link buys is the path, not the clock.** Recorded GNSS already gives the clock to about 12 ps (computed).
  The beam map's error is the BicoLOG's position: 34 ps with RTK as budgeted, 116 ps with RTK as one flight found.
  A perfect clock with the path still from RTK would be worse than today (53 ps).
- **Antennas near the array that only listen bring the map to 7 to 12 ps**, whatever they listen to: the chirp
  itself or a 5.8 GHz carrier. That needs no change on the drone, or a transmitter only.
- **Answers from the ground buy the BicoLOG's position:** about 5 mm in three dimensions with four to six stations
  out at the drone's range, against 26 to 98 mm for RTK and the lever arm. The map gains little more (6 ps).
- **Several stations: the drone sends to all at once, and the stations answer in turn**, in the radio's own 128 µs
  slots. Then no station needs a clock tied to any other. Turns of whole links, seconds apart, would not work.
- **The stations' own places must be known to 2 mm or better.** Ranging between stations watches that, and ties
  the clocks of stations that only listen. It does not replace a survey.

## 1. What RabbitEars is, as designed on 2026-12-26

It is not White Rabbit sent through the air. It is a bare 5.8 GHz radio head in an SFP shell, and the host does
the rest:

| | |
|---|---|
| carrier | 5812.5 MHz, one carrier for both directions, one antenna, a transmit/receive switch |
| turns | the two ends send in turn, in slots of 128 µs |
| what is measured | the carrier's phase, each way. A code of 1000 chips at 31.25 Mchip/s only picks the cycle |
| how the carrier is made | the host's transceiver lane plays a one-bit pattern at 5.0 Gb/s (2.5 Gb/s on a Brain-1); the module keeps the copy at 5812.5 MHz and amplifies it to +17 dBm |
| how it receives | the host plays a 5625 MHz pattern as local oscillator; the module returns a 187.5 MHz signal as one bit |
| the host must give | one lane, transmit and receive; the transmit-disable line driven fast (it is the switch); I2C; 3.3 V at 0.65 A; on an ECP5 also an ordinary LVDS input for the returned signal |
| size and power | a board of 53 x 11 mm; about 1.4 W |
| state | four modules ordered 2026-12-24, none arrived. Measured so far: two hosts joined by cables, no radio |

- **This is the build that suits a moving end.** One carrier and one antenna make reflections, antenna patterns
  and yaw wind-up equal in both directions, so they cancel in the clock (simulated 0.3 ps rms on a logged flight,
  against 3.9 ps for two carriers and separate antennas). They do not cancel in the range.
- **It is the DroneChirp technique again:** designed one-bit patterns from a transceiver lane. So the chirp and
  the link's carrier can come from one clock and one FPGA.
- **Measured on cables** (RabbitEars' bring-up log): flight time steady to 0.30 ps over 43 min; a ring of four
  hosts closes to 1.4 ps while nothing is reset, and to 17.6 ps when everything is. A calibration holds until the
  next reset, so a flight must not reset the link, or must start and end on a mark.
- **It measures; on a Brain-1 it cannot steer a clock.** That is enough here: the beam map is made afterwards,
  so the link only has to report the offset of the drone's clock every millisecond. REF IN can keep its GPSDO.

## 2. On the pod (DroneChirp-TXR RC3.2 on a Brain-1)

| | |
|---|---|
| lanes | the Zynq has four; two reach the Brain-1's one transceiver port, and the pod uses both, transmit and receive |
| line rate | 3.75 Gb/s, the part's limit. The module's filters do not suit it: a second copy of the pattern falls in their pass band (RabbitEars PLAN, section 2) |
| power | 5 V: 1.81 of 1.85 A with the heaters at their cap. 3.3 V: about 1.5 of 1.6 A. The module wants 0.65 A at 3.3 V |
| FPGA | room enough (13.6 % of the logic used; the radio's core took 6,422 LUTs on a Brain-1), but all three MMCMs are taken |
| reference | REF IN takes 10 or 125 MHz from outside today; PPS IN only time-tags |

So a module cannot be added to RC3.2. Two ways remain:

- **Beside the pod, no board change:** the link flies as its own small host with a module (a second Brain-1 with
  an SFP adapter is the pair that runs on the bench today), and only measures. Both must take the same reference,
  or the host must compare its clock with the pod's; how the SFP adapter takes a reference is not checked. Roughly
  100 to 150 g and a few watts more (a guess). An experiment, not a product.
- **An RC4 with the radio on the pod:** the module's circuit (about 6 cm²) fed from the idle second channel's
  lane, a third input on a receive multiplexer, new filters for 3.75 Gb/s or a lane at another rate, and a new
  power budget. A real revision. Only after RC3.2 is built and the module has proved itself.

## 3. On the ECP5 board (rev A RC1.1)

| | |
|---|---|
| lanes | four, at 5 Gb/s: the radio's own rate. DCU1 channel 0's transmitter is spare and already on two MMCX jacks (J1003, J1004). DCU1 channel 1 is free, but its transmitter is open and its receiver grounded on the board |
| pins | four spare FPGA balls on test pads. The module wants three control lines and an LVDS input pair |
| power | about 1.8 A spare on 5 V (8.9 W) at the design maximum |
| FPGA | 77 % of the logic and 96 of 108 block RAMs used before the recorder (then about 86 %). The radio's core is about 7,600 LUTs and 40 block RAMs (the difference between the White Rabbit node's two builds). **It does not fit a 45F.** An 85F does; it is sold in the same 381-ball package (from memory; to be checked) |

- **As rev A is, a downlink only:** the spare transmitter on the MMCX jacks can play the 5812.5 MHz carrier, coherent
  with the chirp, through an outside filter and amplifier. Stations on the ground can then listen to it. No answer
  can be received.
- **Two-way needs a rev B:** the free lane brought to an SFP+ cage (or to the module's circuit on the board), the
  returned signal also to an LVDS pair, three control lines, 3.3 V at 0.65 A, and the 85F. The layout was hard to
  route, so this is weeks, not days.
- **A cheap hook before rev A is ordered** would be worth asking its agent about: the free lane's two pairs to
  MMCX jacks or pads instead of open and ground, and the spare balls to a small header. It is not a reason to
  hold the order.

## 4. The schemes with one ground station

Error left in the beam phase, rms over a scan above 15 degrees, simulated. 10 degrees of phase is 18.5 ps at
1.5 GHz and 35 ps at 800 MHz.

| scheme | RTK as budgeted (1 cm, 2 cm) | RTK as one flight found (4 cm, 8 cm) |
|---|---|---|
| 1. GPSDO and recorded GNSS, as planned | 34 ps | 116 ps |
| a perfect clock on the drone, path from RTK | 53 ps | |
| 2. 5.8 GHz link, small antenna 0.15 m under the BicoLOG, ground antenna 10 m from the feed | 6.7 ps | 11 ps |
| the same, 30 m from the feed | 9.6 ps | 27 ps |
| the same, 100 m from the feed | 25 ps | 86 ps |
| 3. 2.4 GHz through the BicoLOG, 10 m from the feed (if the 30100 radiates there smoothly) | 11 ps | 14 ps |
| 3. 915 MHz through the BicoLOG, 10 m from the feed | 27 ps | 28 ps |
| 3. the chirp itself to a reference antenna 10 m from the feed | 11 ps | 14 ps |

- **Scheme 1** measures the clock well and the path badly. Its satellites are all above, and the telescope is
  below: the sum of clock and downward path is the combination GNSS fixes worst. The lever arm from the GNSS
  antennas to the BicoLOG (0.65 m assumed) adds to it.
- **Scheme 2's worth is its range.** The ground antenna times the path to itself, from an antenna 0.15 m from the
  BicoLOG's centre. Only the difference between that path and the path to the feed still comes from RTK, shrunk by
  (distance from antenna to feed) / (range to the drone). The clock comes with it, to 2 ps or better.
- **Scheme 3 in its best form needs no radio at all:** the chirp is the timing signal, and a reference antenna
  beside the feeds receives it on a spare input of the telescope's own digitizer. The phase centre is the right one
  at every frequency. An answer through the BicoLOG would need a receive path that neither board has, and a
  transmitter in or near the telescope's band on the ground.
- **A link's reflections cost (chirp frequency / link frequency) times their own phase.** That is why 5.8 GHz does
  better than 2.4 GHz, and 915 MHz does badly. The module exists only for 5.8 GHz.
- **The small antenna's lever arm is not free:** 0.15 m with attitude known to 0.5 degrees is 1.3 mm sideways. It
  costs nothing for a ground antenna straight below.

## 5. Several ground stations

All on CHIME's layout, a scan on a 150 m hemisphere, RTK as one flight found, 1.6 mm (5.3 ps) of error in each
range at 5.8 GHz, each station's place known to 2 mm. "Position" is the BicoLOG's centre in three dimensions;
"feeds" is the median feed's error in the beam phase.

| stations | all only listen: position, feeds | all answer in turn: position, feeds |
|---|---|---|
| none: RTK and the lever arm | 98 mm, 120 ps | |
| four near the array | 45 mm, 8.9 ps | 20 mm, 9.0 ps |
| four, 150 m out | 54 mm, 42 ps | 4.9 mm, 7.2 ps |
| six: two at the array, four 150 m out | 11 mm, 6.8 ps | 4.7 mm, 6.0 ps |
| ten: the six and four 300 m out | 5.7 mm, 5.7 ps | 3.5 mm, 5.5 ps |

- **Listening stations cannot tell a higher drone from a later clock.** Near the array that does not matter to the
  map: they fix the path to the feeds, which is what the map needs. For the position it matters: an answer splits
  the two.
- **One station that answers is enough for the clock**, if the others' clocks are tied to it: 4.8 mm with six
  stations and a perfect tie, 5.0 mm at 3 ps, 6.8 mm at 10 ps. **If every station answers, no tie is needed at
  all:** each exchange gives a range that is free of both clocks. Only one station, the one whose time the
  telescope shares, has to be on the site's clock.
- **Through the BicoLOG at 2.4 GHz** the same six stations give 6.2 mm and 6.9 ps: no lever arm, but three times
  the range error.
- **Under a 122 m ceiling, out to 270 m:** six answering stations give 6.3 mm; ten give 3.7 mm.
- **The floor** with these antennas is about 2 mm: the 0.15 m lever arm at 0.5 degrees of attitude. Cutting the
  range error from 5.3 to 3 ps alone moves 4.7 mm only to 4.1 mm; the stations' places must improve with it.

**Who talks when.** The drone's burst goes to every station at once; nothing is pointed. The stations answer in
turn in the following slots, so a round of six takes 1.5 ms. Error of one range from taking turns, on a logged
flight and on a 20 m/s weaving pass (the logged flight is a 5 Hz log splined, so the middle rows are optimistic):

| a station is visited every | rms | worst |
|---|---|---|
| 1.5 ms | 0.001 ps | 0.009 ps |
| 20 ms | 0.16 ps | 0.8 ps |
| 100 ms | 0.2 ps | 1.3 ps |
| 0.5 s | 2 to 23 ps | 12 to 200 ps |
| 2 s | 500 to 700 ps | 2,600 to 4,900 ps |

So turns within the slot plan cost nothing, and turns of whole links do not work: a link takes 0.1 to 0.3 s to
join (measured on cables). RabbitEars' software joins one pair today. Several stations are new gateware and
software, not new hardware.

**How well the stations' places must be known** (six stations, all answering):

| each station known to | position |
|---|---|
| 0.5 mm | 3.4 mm |
| 2 mm | 4.7 mm |
| 5 mm | 9.0 mm |
| 10 mm | 17 mm |

**Stations that see each other.**
- The two-way exchange between two fixed stations ties their clocks well, because their reflections cancel in the
  clock. That replaces a cable or a beacon for stations that only listen.
- It also watches each distance for change during a flight: a mast that leans shows at once.
- It is a poor tape measure. Between masts 3 m high and 150 m apart the ground's reflection arrives only 12 cm
  behind the direct ray and nearly as strong, so the distance it reads can be off by millimetres to a centimetre.
  The offset is fixed. Survey the stations once by optical means, and let the radios watch the survey.
- With six stations answering there are three spare numbers at every instant. Over a flight they can check the
  stations' places from the flight itself. This is not computed here.

## 6. What to do, in order

1. Order nothing differently. The pod cannot carry the link; the ECP5 board could in a rev B.
2. Ask the ECP5 board's agent what the cheapest hook for the free lane would cost before rev A is ordered.
3. When the four modules arrive, test on the ground with the four hosts on the bench: one pair's range against a
   tape while one end moves on a pole; the level of reflections; three or four stations answering in turn (new
   software); two stations watching each other. This measures the one number every table here rests on, the error
   of one range.
4. The cheapest large gain stays the reference antenna that listens to the chirp. It needs no link.
5. A first flight with the link would carry a module and a small host beside the board, measuring only, with the
   recorded GNSS as the check: the two clocks must agree to about 12 ps.
6. If that earns its place: ECP5 rev B with the cage and the 85F, or a pod RC4.

## 7. What these numbers rest on, and what is not known

- **Reflections and antenna patterns at assumed levels:** the ground at 15 dB of back-lobe rejection, the airframe
  at -20 to -24 dB, antenna phase patterns smooth to about 1 mm. They set the 1.6 mm per range, and that sets
  nearly everything. Not measured.
- The module has not run. Its noise is far below these errors on paper (0.1 ps at 1 km between small antennas).
- Attitude to 0.5 degrees (0.3 in yaw), GNSS antennas 0.65 m from the BicoLOG, each station surveyed to 2 mm.
- The BicoLOG's mount, orientation and lever arms on the airframe are not written down anywhere in this repository.
- The 85F in the 381-ball package, and how an SFP adapter on a Brain-1 takes its reference, are not checked.
- RabbitEars has no 2.4 GHz form. The 2.4 GHz rows assume the same radio there, and a BicoLOG 30100 that radiates
  smoothly above its 1 GHz rating.
- 5890 to 5941 MHz folds onto GNSS L1 in the boards' samplers (docs/gnss_timing/FRONTEND.md). The carrier at
  5812.5 MHz keeps clear of it; its side lobes meet four SAW filters.
- The radio rules for 5.8 GHz from a drone are not looked at here.

## Where the facts come from

- This repository: docs/INTERFACES.md (the port, the rails, REF IN), docs/research/SYZYGY_TXR_FACTS.md (the lanes),
  docs/gnss_timing/FRONTEND.md (the 12 ps clock budget), gateware/README.md (resources).
- DroneChirp-ECP5: docs/INTERFACES.md (the SerDes table), docs/POWER_BUDGET.md, gateware/README.md.
- RabbitEars: PLAN.md sections 1 to 3, docs/HOST_REQUIREMENTS.md, bringup/BRINGUP_LOG.md.
- ECP5-white-rabbit: PLAN.md and its gateware notes (the sizes of the two builds).
- The simulations: the owner's planning notes of 2026-12-23 to 26 (a two-way link on a logged flight; the schemes
  compared; the stations on CHIME's and CHORD's layouts; several stations answering in turn).
