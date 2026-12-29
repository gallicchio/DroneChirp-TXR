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
- **What a link buys is the path, not the clock.** Recorded GNSS already gives the clock to about 14 ps (computed; 12 ps until the audit of 2026-12-28, FRONTEND.md 4.2).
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
6. If that earns its place: ECP5 rev B with the 85F and the radio, in a cage or as chips on the board (section 8, the owner's direction).

## 7. What these numbers rest on, and what is not known

- **Reflections and antenna patterns at assumed levels:** the ground at 15 dB of back-lobe rejection, the airframe
  at -20 to -24 dB, antenna phase patterns smooth to about 1 mm. They set the 1.6 mm per range, and that sets
  nearly everything. Not measured.
- The module has not run. Its noise is far below these errors on paper (0.1 ps at 1 km between small antennas).
- Attitude to 0.5 degrees (0.3 in yaw), GNSS antennas 0.65 m from the BicoLOG, each station surveyed to 2 mm.
- The BicoLOG's mount is known from one photograph only (8.4): the lever arms are not measured.
- The 85F fits the 381-ball footprint (8.3). How an SFP adapter on a Brain-1 takes its reference is not checked.
- RabbitEars has no 2.4 GHz form. The 2.4 GHz rows assume the same radio there, and a BicoLOG 30100 that radiates
  smoothly above its 1 GHz rating.
- 5890 to 5941 MHz folds onto GNSS L1 in the boards' samplers (docs/gnss_timing/FRONTEND.md). The carrier at
  5812.5 MHz keeps clear of it; its side lobes meet four SAW filters.
- The radio rules for 5.8 GHz from a drone are not looked at here.

## 8. The owner's direction of 2026-12-26, and what was checked for it

His words, after reading the answer above: "Make sure the DroneChirp projects know about your plan to measure the RabbitEars first. There is no rush on the
DroneChirp. At the moment, I'd lean toward dropping the pod and adding things to the ECP5 version -- either an SFP cage for a RabbitEars module or just the
RabbitEars chips and layout almost directly copied and pasted onto the DroneChirp-ECP5 for weight and vibration tolerance reasons. I would not order this until
the RabbitEars are tested. It seems that the quality and known response of the reference antennas is the most important thing. Check the 85F footprint."
He also sent a photograph of the present payload in flight (8.4).

### 8.1 What it means for the two boards

- **His own reading of "I would not order this", given later that day:** "I'm holding off on ordering any DroneChirp stuff until I've tested the RabbitEars and maybe even the ECP5-white-rabbit board."
  So the hold covers rev A of the ECP5 board and the pod alike, and may last until the White Rabbit node has run too.
- **Nothing of DroneChirp is ordered now, and no part is bought for it.** The pod's RC3.2 and the ECP5 board's rev A RC1.1 stay as releases that could be
  ordered. Neither is deleted or changed.
- **The pod: he leans toward dropping it.** That is a leaning, not a decision. No more work goes into the pod's board or gateware unless he asks. The open
  gateware item (the mute at every transmitter reset) waits with it.
- **The ECP5 board is the one that goes on,** as a rev B with the link radio on it. Rev B is not drawn before RabbitEars has been measured over the air: that
  test decides which parts and which copper are worth copying.
- **The order of work:** (1) the RabbitEars modules arrive and are measured as in section 6, step 3; (2) the reference antennas (8.5); (3) rev B of the ECP5
  board is drawn; (4) his order.

### 8.2 A cage, or the radio's chips on the board

| | An SFP cage and a module | The radio's circuit on the board |
|---|---|---|
| What is proven when rev B is drawn | the module itself, as measured | the circuit, but in a new place: its copper is laid again |
| Weight | about 15 to 20 g for module, shell and cage (a guess) | a few grams of parts and a shield can |
| Vibration | 20 spring contacts on thin gold, which the module's notes rate for tens of insertions, a latch, and an SMA jack with a cable on a 1 mm board | soldered throughout |
| Heat | 1.4 W inside a cage | 1.4 W into an 8-layer board |
| If the radio fails or changes | another module | a new board, unless the section can be left unfitted |
| Parts | the module's | the same 20 or so chips and filters. TI is discontinuing the limiter, so a copy needs another (untried). TDK marks one filter type and the mixer's balun as not for new designs; both can still be bought |
| Copper | the host's two pairs and a few control lines | the 5.8 GHz lines too. The module is 6 layers and 1.0 mm, the ECP5 board 8 layers and 1.6 mm. Both stacks are named for the same glass weave under the top layer, so line widths may carry over; a field solver has to say so before anything is copied |

- **Weight does not decide:** the difference is some 15 g on a payload of kilograms. **Vibration does:** spring contacts that rub are the weak point of a
  pluggable module in flight.
- **Advice:** the chips on the board, as a section that can be left unfitted, with the test port kept. Choose after the test, and take the copper from the
  module as it then is, mended parts included.
- **Two checks for that section, both computed here and unmeasured:** the radio's carrier, 5812.5 MHz, folds to 812.5 MHz in samplers that run at 5 GS/s, inside
  the chirp's band, so the samplers' inputs must reject it; and the power amplifier draws its current in slots of 128 us, a ripple near 3.9 kHz that the
  synthesizer's supply must not see.
- **RabbitEars' own answer on a copy (2026-12-26; its `docs/COPY_ONTO_A_BOARD.md`; computed or from data sheets, nothing measured):**
  - The top lines and every footprint carry over: its widths of 0.22 to 0.32 mm come out 0.2 ohm higher on the ECP5 board's stack (2D solver), if the first
    inner layer is unbroken ground under them and part spacing, top ground, vias and mask are copied too. To solve again: the antenna jack's launch, the loops
    under a shield can, the power amplifier's heat.
  - The limiter must change: TI's ONET1151P in the same package, with slower edges and 7 dB less gain. Untried. The filter (three on the board) and the
    balun stay, bought with the order; no replacement filter is known that holds back 20 dB at 4187.5 and 4375 MHz.
  - **On a board of our own the returned signal needs no transceiver receiver.** Its ECP5 gateware reads an LVDS input only (500 Mb/s, sampled from the
    transmitting lane's oscillator). So the radio takes the transmitting half of one lane and one true pair on a side bank; K16/K17 will do (8.3).
  - Several stations answering in turn do not fit its gateware yet: a lane follows one other end today. Its four modules would make one moving end and three
    stations.

### 8.3 The 85F fits the 45F's footprint: checked

- **Lattice's own pin tables** ("Pin Out For ECP5-5G-45" and "-85", both revised 2016-02-23), 381-ball package: all 381 balls compared by function, bank,
  special function, pair and DQS group. **379 are the same. K16 and K17 are no-connects on the 45F and a pair of I/O on the 85F** (PR29A and PR29B, bank 2).
- On the ECP5 board both pads are unconnected (its board file), so an 85F can be soldered onto rev A's copper as it is.
- Project Trellis's open pin database says the same for all 203 I/O balls. Same counts of every supply, ground and transceiver ball.
- K16/K17 is a true differential pair on a side bank: two more pins for a rev B.
- The configuration memory holds 128 Mbit; the 85F's largest bitstream is 18.35 Mbit (Lattice TN-02039). The 1.2 V converter gives 2 A and is budgeted at 0.6 A
  typical, 1.0 A at most; the 85F idles at 212 mA against the 45F's 116 mA (data sheet, table 3.8, typical).
- **Not checked:** a build for the 85F (another device name for the tools, and timing), and the extra heat of about 0.1 W.
- **Where to buy it is the hard part.** JLCPCB has none of either grade (asked 2026-12-26 08:57). Two distributors had none on 2026-11-25, with 630 on order for
  March and June 2027. The White Rabbit node wants three of the same chip. It must be sent in to the assembler.

### 8.4 The BicoLOG's mount, from the photograph

The photograph is the owner's and stays with his planning notes. What it shows:

- A six-arm airframe. Under its centre hangs a box of two laser-cut plywood plates with the electronics.
- The BicoLOG hangs under the lower plate by its middle, near the airframe's axis. **Its cones lie on a horizontal axis,** so the chirp is horizontally
  polarised, and its polarisation turns with the drone's heading.
- It is the lowest part in flight; the landing legs look swung up and outward.
- Antennas stand on short masts on top of the airframe, near its centre.
- **So the lever arm from a GNSS antenna to the BicoLOG's centre is mostly vertical, roughly 0.4 to 0.6 m.** That is a guess from one oblique picture, scaled by
  the BicoLOG's length (350 mm from memory of its sheet). A tape measure replaces it.

Against what the analysis had taken (a GNSS antenna 0.35 m out on an arm and 0.55 m above, 0.65 m in all): with the antenna 0.05 m off the axis and 0.45 or
0.60 m above, scheme 1 moves from 34.0 ps to 32.5 or 33.6 ps (RTK as budgeted), and from 116.3 to 115.9 or 116.2 ps (RTK as one flight found). The link's rows
do not move. The conclusions stand (simulated, the same model).

What follows for a link antenna:

- A small 5.8 GHz antenna "just under the BicoLOG" would be the lowest thing on the drone and inside the cones' near field. The place that disturbs least should be
  the plane of symmetry between the cones, with its cable leaving in that plane as the BicoLOG's own feed does. To try on the bench: the BicoLOG's match and
  pattern with and without it.
- A ground antenna that sees the drone end-on along the cones' axis is in the chirp's null. A station that listens to the chirp needs both polarisations, and
  hears little at low elevation along that axis. The 5.8 GHz antenna has no such direction.
- Arms, legs and the box stand within a cone's length of the antenna. What radiates is the BicoLOG on this airframe, and the phase pattern that matters is the
  mounted one.

Three things to measure with a tape, once: each GNSS antenna's centre to the BicoLOG's centre (forward, right, down); the cones' axis against the airframe's
forward; the BicoLOG's centre against the autopilot.

### 8.5 The reference antennas

His remark: "the quality and known response of the reference antennas is the most important thing." The tables agree:

- The antennas' terms set every result, not the electronics: 1.6 mm (5.3 ps) for one range with patterns and reflections unknown, 0.9 mm (3.0 ps) with the
  patterns measured once. The electronics hold 0.3 ps on cables (measured there).
- Six answering stations give 4.7 mm with patterns unknown, 4.1 mm with them measured, and 2.1 mm at the floor.
- Stations known to 0.5, 2 and 5 mm give 3.4, 4.7 and 9.0 mm.

What "known response" has to mean for a station's antenna:

1. Its phase centre's place, surveyed to a millimetre or two, and how it moves with direction over the upper hemisphere: at the link's frequency, and across
   the chirp's band for an antenna that listens to the chirp.
2. Both polarisations, since the BicoLOG's turns with heading.
3. Little response to ground and mast: a ground plane or choke under it, the same at every station.
4. One type at all stations, so that what is left is common and falls out of differences.
5. Its cable's and receiver's delay, by the weak fixed beacon or by swapping two stations.

For a station that listens to the chirp, a spare telescope feed on a metal plane is the first choice (the planning notes, 2026-12-23). For 5.8 GHz no
survey-grade antenna is known to us: a patch on a plane, its pattern measured once on a turntable, is bench work that can start before any module arrives.

## Where the facts come from

- This repository: docs/INTERFACES.md (the port, the rails, REF IN), docs/research/SYZYGY_TXR_FACTS.md (the lanes),
  docs/gnss_timing/FRONTEND.md (the 12 ps clock budget), gateware/README.md (resources).
- DroneChirp-ECP5: docs/INTERFACES.md (the SerDes table), docs/POWER_BUDGET.md, gateware/README.md.
- RabbitEars: PLAN.md sections 1 to 3, docs/HOST_REQUIREMENTS.md, bringup/BRINGUP_LOG.md.
- ECP5-white-rabbit: PLAN.md and its gateware notes (the sizes of the two builds).
- The simulations: the owner's planning notes of 2026-12-23 to 26 (a two-way link on a logged flight; the schemes
  compared; the stations on CHIME's and CHORD's layouts; several stations answering in turn).
