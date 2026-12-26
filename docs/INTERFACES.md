# DroneChirp-TXR interfaces: what the Brain-1, the pMCU and the pod's chips say to each other

The one place the schematic, the pMCU firmware (`firmware/`) and the Brain-1 gateware (`gateware/`) agree on.
Rev B, 2026-11-23 (rev A 2026-11-22; docs/REVB.md lists what changed). A change here changes all three; the build will check the schematic's nets against it.

## 1. Port B of the Brain-1 (SYZYGY TXR-2), pin by pin

Pin numbers and directions are the SYZYGY specification's (Table 4, TXR-2); FPGA pins are Opal Kelly's pin list
for the Brain-1 (`docs/research/SYZYGY_TXR_FACTS.md` section 2).

**What the pod leaves of the port.** With the heaters at their cap it draws 1.81 A of the 2 A that SYZYGY allows on the 5 V pin (computed, not
measured). The Brain-1's one transceiver port is Port B, so **a second transceiver pod, such as an SFP adapter, cannot share a Brain-1 with
this one:** use a second Brain-1 or another host.

| Pin | SYZYGY name | FPGA pin | Pod net (RC3) | Direction | Use | RC2.1's net on this pin |
|---|---|---|---|---|---|---|
| 1 | SCL | (SmartVIO controller, PS I2C) | `SZG_SCL` | carrier to pod | I2C: the pMCU's DNA and registers (pull-ups on the carrier) | the same |
| 3 | SDA | | `SZG_SDA` | both | | the same |
| 2 | +5V | | `+5V_SZG` | carrier to pod | the pod's RF regulators and the heaters: RC3 1.81 A with heater groups 2-4 at their 7.5 W (sim/budget.py, 2026-12-09); RC2.1 1.84 A with all four at 7.5 W (docs/THERMAL.md 10.2). The DNA's max 5 V load is 1850 mA.  Brain-1: 2.5 A, shared with its USB | the same |
| 40 | +3.3V | | `+3V3_SZG` | carrier to pod | the 2.5 V regulator, the pMCU, sensors, logic; on RC3 also heater group 1 (0.75 A, its own net through U517): 1.45 A at full heat against the 1.6 A ruled for this pin (sim/budget.py, 2026-12-09; RC2.1 0.72 A); from RC3 netlist revision 10 also the two GNSS antennas' bias (U750, U850, 50 mA each at most): 1.55 A at full heat (sim/budget.py, 2026-12-11; the coordinator's ruling 2). Brain-1: 2 A. The DNA's max 3.3 V load is 750 mA (firmware/tools/pod_dna.json), RC2.1's figure | the same |
| 39 | VIO | | `VIO` | carrier to pod | the S-line translators' carrier side, ALERT_N's pull-up, the P2C_CLK bias; **the DNA asks for 3.3 V only** (the gateware's S lines are LVCMOS33; SmartVIO would otherwise pick 1.8 V) | the same |
| 4 | R_GA | | `R_GA` | | 10 kohm 1 % to +3.3 V on the pod, read by the pMCU's ADC (Brain-1 Port B: 0x31) | the same |
| 6, 8 | TX0 P/N | AA3/AB3 (GTP X0Y0) | `TX0_P/N` | carrier to pod | lane 0's bits into flip-flop A (AC-coupled on the pod). **P and N swapped on the pod** (TX0_P to D-bar, 2026-11-26, so the lane runs as a coupled pair with no crossing); the GTP's TXPOLARITY = 1 inverts it back, so the pattern at the jack is unchanged | the same |
| 10, 12 | TX1 P/N | W4/Y4 (GTP X0Y1) | `TX1_P/N` | carrier to pod | lane 1's bits into flip-flop B (P and N swapped on the pod, TXPOLARITY = 1, as lane 0) | the same |
| 5, 7 | RX0 P/N | AA7/AB7 | `RX0_P/N` | pod to carrier | **P and N swapped on the pod at the mux's common pins** (RX0_P on COM_N, 2026-11-26; both sources inverted alike), the GTP's RXPOLARITY = 1 inverts them back. **rev B: lane 0's RX mux** (HD3SS3212 U711, DC-coupled: the GTP's termination biases it). `S_RX_SEL` low: flip-flop A's 20 ohm loopback tap (AC-coupled at the tap, as rev A, through the tap's own switch U712); high: GNSS sampler 0 (antenna 1; docs/gnss_timing/FRONTEND.md I1, I4; lane 0 = side A: from RC3 netlist revision 10 the jack is `ANT A`, J701), and U712 puts a 49.9 ohm dummy on the tap (P28 option Y) | the same |
| 9, 11 | RX1 P/N | W8/Y8 | `RX1_P/N` | pod to carrier | (P and N swapped at U811's common pins, RXPOLARITY = 1, as lane 0) **rev B: lane 1's RX mux** (U811): loopback from flip-flop B (through its tap switch U812), or GNSS sampler 1 (antenna 2; lane 1 = side B, `ANT B`, J801), U812 then dummying the tap (P28) | the same |
| 13, 15 | REFCLK P/N | U9/V9 (MGTREFCLK0_112) | `REFCLK_P/N` | pod to carrier | 117.1875 MHz LVDS, AC-coupled on the pod; off until VIO is good | the same |
| 33, 35 | P2C_CLK P/N | U2/U1 (SRCC) | `P2C_CLK_P/N` | pod to carrier | the same 117.1875 MHz, LVDS, AC-coupled on the pod, then 2 x 49.9 ohm across the pair whose centre is biased at 0.33 x VIO (1.1 V at VIO 3.3 V, inside LVDS_25's input range; FPGA: DIFF_TERM FALSE): with VIO off the bias is 0 V, so nothing reaches the carrier; off until VIO is good | the same |
| 19 | S4 | P2 | `S_TX_EN` | carrier to pod | **TX_EN**: high lets the flip-flops run; pulled down on the pod by **1 k** (the FPGA's configuration pull-ups, up to 330 uA, reach only 0.33 V), so a Brain-1 that is off, configuring or running another design leaves the outputs silent | `S_REF_MON` |
| 17 | S2 | N1 | `S_ALERT_N` | pod to carrier | **ALERT_N**: open drain from the pMCU, pulled up to VIO on the pod: low = something the FPGA should read (unlock, over-temperature, a rail out of range (rev B: +2V8_GNSS too; rev A's -3V3 is gone), a telemetry chip missing: the pMCU's ALERT_LATCH says which) | `S_RX_SEL` |
| 21 | S6 | P3 | `S_PPS` | pod to carrier | **PPS**: the GPSDO's 1PPS, buffered, at VIO.  Not a clock-capable pin, and it needs none: the gateware's ISERDES takes its clocks from the P2C_CLK MMCM's BUFIO and BUFR, which reach every bank-34 pin | `S_F9PB_SDA` |
| 26 | S11 | L4 (MRCC) | `S_PPS_F9P` | pod to carrier | **rev B: the ZED-F9P's TIMEPULSE** (F9P A since round seven), from J901 (pin 5) through a 74LVC1G17 at VIO (U902): labels GPS seconds on the GNSS sample counter (FRONTEND.md I8) | `S_PPS_F9P` |
| 24 | S9 | N6 | `S_RX_SEL` | carrier to pod | **rev B: RX mode**: low (the pod's 10 k pull-down, R907) = loopback, high = GNSS samplers on RX0/RX1 (FRONTEND.md I2) | `S_FC_RX` |
| 22 | S7 | N5 (VREF) | `S_GNSS_EN` | carrier to pod | **rev B: GNSS LNAs on**: high = the eight BGA524N6 on: S_GNSS_EN drives the EN pin of their LP5907-2.8 (U901, +2V8_GNSS) through 2.2 k / 10 k (R902, R903: 2.70 V at EN), and the LNAs' PON pins are tied to their own supply (this row said the divider fed the PON pins until 2026-12-01); low or undriven = off. The gateware's `IO_CTRL[17]` (FRONTEND.md I3) | `S_F9PA_SDA` |
| 23 | S8 | N4 | `S_REF_MON` | pod to carrier | **round seven: REF_MON**: the reference through an SN65LVDS2 at VIO (U105), LVCMOS at the reference's frequency (125 MHz in flight, 10 MHz from a lab reference).  RC2.1: the LTC6957-1's OUT2 (LVPECL) into U105.  RC3 (netlist rc3_6, U101 DNP): REF IN's bypass node SQ_P through C153 and 4.7 k (R149) into U105's A input, biased at VIO / 3 (R150-R153, C154); R149 into U105's 5.8 pF (typical, SN65LVDS2 data sheet) made a low-pass near 8 MHz, about 10-40 mV at U105 against its 100 mV threshold, fixed in rc3_8 by 12 pF across R149 (C155).  RC3 netlist rc3_11: **47.5 ohm in series at U105's output (R154; REF_MON_SRC on U105's side)**: unterminated over about 110-180 mm of pod line, J1 and the carrier, the 125 MHz edge rang far past the FPGA's -0.40 / VCCO + 0.55 V absolute maximum without it; with it every driver corner is monotonic and inside it (build/rc3/a24s/si/srefmon_si.py).  The Brain-1's gateware counts it against its own oscillator and each PPS (docs/TELEMETRY.md item 1), clocking its own counter through a BUFG reached over the fabric (N4 is not clock-capable, nor was RC2.1's P2), so a 125 MHz reference can be counted ([gateware/README.md](../gateware/README.md), "S lines").  **Neither has run on a board yet**; until then bring-up counts a lab 10 MHz (docs/BRINGUP.md 4.2) | `S_FC_TX` |
| 27 | S12 | M4 | `S_TRIG` | carrier to pod | **round seven: TRIG OUT**: from the gateware (pattern start, a PPS-aligned marker or a register's choice), 10 k down on the pod, through a 74LVC1G17 on +3V3 (U415) and 68 ohm (R456; this row said 33 ohm until 2026-12-01) to the TRIG OUT MMCX (J404) (item 8) | `S_FC_CTS` |
| 28 | S13 | L5 (MRCC) | `S_F9PA_SDA` | both | **round seven: F9P A's Qwiic SDA** (J901 pin 2) through a TCA4307 hot-swap buffer at VIO (U903; IN side on the S line, OUT side on the cable); 4.7 k up to VIO on the pod.  Open drain from the FPGA (docs/research/STORAGE_AND_F9P_LINK.md 3) | `S_PPS` |
| 30 | S15 | R7 | `S_F9PA_SCL` | both | **round seven: F9P A's SCL** (J901 pin 3), U903's other channel; 4.7 k up to VIO.  Open drain (the F9P may stretch the clock) | `S_F9PB_SCL` |
| 31 | S16 | P6 | `S_F9PB_SDA` | both | **round seven: F9P B's Qwiic SDA** (J902 pin 2) through the second TCA4307 (U906) | `S_PPS_F9PB` |
| 29 | S14 | P5 | `S_F9PB_SCL` | both | **round seven: F9P B's SCL** (J902 pin 3), U906 | `S_F9PA_SCL` |
| 25 | S10 | R5 | `S_PPS_F9PB` | pod to carrier | **round seven: F9P B's TIMEPULSE** (J902 pin 5): ESD, 100 ohm, 100 k down, a 74LVC1G17 at VIO (U907), 22 ohm, as F9P A's (J901 pin 5, U902) onto S11 | `S_FC_RTS` |
| 14 | S0 | P1 | `S_FC_TX` | pod to carrier | **round seven: the autopilot's TELEM TX** (J406 pin 2, the Cube Orange's output; Pixhawk connector standard): ESD, 100 ohm, 10 k up to +3V3, a 74LVC2G17 at VIO (U904), 33 ohm (item 13) | `S_TX_EN` |
| 16 | S1 | M3 | `S_FC_RTS` | pod to carrier | **round seven: the autopilot's RTS** (J406 pin 5): the same, U904's second channel.  The gateware's CTS: low = the autopilot may be sent to | `S_ALERT_N` |
| 20 | S5 | R4 | `S_FC_RX` | carrier to pod | **round seven: to the autopilot's RX** (J406 pin 3): 10 k up to VIO, a 74LVC2G17 at VIO (U905), 100 ohm, ESD | `S_TRIG` |
| 18 | S3 | N3 | `S_FC_CTS` | carrier to pod | **round seven: to the autopilot's CTS** (J406 pin 4): the same, U905's second channel.  The gateware's RTS: low = it can take more; the pull-up holds it high (not clear) while the carrier does not drive it | `S_GNSS_EN` |
| 32 | S17 | P7 | | | not connected on the pod (the SYZYGY I/O population rule: the highest S line is the one left) | none |
| 34, 36 | C2P_CLK P/N | M2/M1 | | | not connected | the same |
| 37, 38 | RSVD | | | | not connected | the same |
| spine | ground | | `GND` | | | the same |

**RC3's S lines (netlist rc3_9, 2026-12-08).**  RC3 moved 16 of the 17 S-line nets to other pins (S11 stayed) so that
each leaves J1 toward where it goes on the board: the four TELEM lines on the upper row's west pins toward the TELEM
port, F9P B's bus down the B.Cu channel beside REFCLK's lane, then F9P A's bus, PPS_F9P along the north edge, and
ALERT_N, TX_EN, PPS, REF_MON and TRIG south.  The order came from routing trials (docs/LAYOUT.md, "Pod layout agent
16's state"); the last column keeps RC2.1's, which was never manufactured.  Every S pin is in bank 34 at VIO2.  Only
S11 (L4) and S13 (L5) are clock-capable (MRCC; S13 the P side), and the gateware needs neither: S_PPS's ISERDES is
clocked by a BUFIO and a BUFR from the P2C_CLK MMCM, which reach any bank-34 pin (one clock region), and REF_MON
reaches its BUFG through the fabric (`CLOCK_DEDICATED_ROUTE FALSE`), as it did from RC2.1's P2.  S7 (N5) is a VREF
pin, a plain I/O at LVCMOS33.  The gateware's pins follow this table (`gateware/constraints/dctx_pins.xdc`, built
2026-12-08); `tools/doc_check.py` checks the table against the netlist and the constraints against the table.

**The F9P links and the autopilot's port (round seven, docs/TELEMETRY.md items 12-13; the F9P links as rebuilt after
Prompts 41-42, docs/research/STORAGE_AND_F9P_LINK.md 3-4), all 3.3 V.**  The Brain-1's S lines are all wired to bank 34
(`docs/research/SYZYGY_TXR_FACTS.md`: S0-S17 connected), so every S line is a live pin; S17 is the one left.

- **The ZED-F9Ps:** their UART1 belongs to the Cube Orange and their UART2 to the RTK yaw link, so the pod reads each
  F9P on its unused Qwiic I2C port, one bus each, both F9Ps at their default 0x42 (nothing written to their flash),
  100 kHz.  Each bus goes through a TI hot-swap buffer (drawn as TCA4307; ordered as TCA9511ADGKR, C1855780, since RC3.2: the same pins and levels, but no stuck-bus recovery of its own, so if an F9P holds SDA low the FPGA's I2C master must clock SCL nine times, or the F9P is power-cycled):
  - VCC = VIO, which the DNA holds at 3.3 V, so no level-translating buffer is needed;
  - its IN side on the S lines (4.7 k up to VIO), its OUT side on the cable (4.7 k pull-ups footprinted, DNP: the
    SparkFun board's own and the F9P's do it); the recovery clocks OUT, the F9P's side;
  - EN from the cable's pin 1 (the Qwiic 3.3 V, sensed, never driven) through 10 k with 100 k down (3.0 V, over
    0.7 x VIO), so the buffer joins the bus only while that F9P is powered and nothing back-feeds an unpowered one;
  - READY pulled up (10 k to VIO) and not taken to the carrier;
  - ESD at every cable pin.
  The gateware's PL I2C masters drive the four S lines open drain: SDA goes both ways, so nothing on them is a one-way
  buffer.
- **The Cube Orange's TELEM2** (J406), unchanged: every line through a 74LVC2G17 at VIO (inputs 5 V tolerant,
  outputs high impedance with VIO off), 33 ohm on the carrier's side of the incoming lines, 100 ohm and an ESD diode at
  every connector pin.  The pull-ups on its incoming lines are on +3V3, not VIO, so a live autopilot cannot lift VIO
  before the carrier's SmartVIO turns it on (the pMCU's VIO-good test would see it).

| Connector | Pin | Name (the far end's) | Direction | S line |
|---|---|---|---|---|
| J901, JST GH-6 (SM06B-GHS-TB), F9P A (SparkFun GPS-16481's Qwiic port plus its PPS pin) | 1 | QWIIC_3V3 | in (sense) | U903's EN |
| | 2 | SDA | both | S13 (RC2.1: S7) |
| | 3 | SCL | both | S15 (RC2.1: S14) |
| | 4 | GND | | |
| | 5 | TIMEPULSE | in | S11 (U902; RC2.1 the same) |
| | 6 | GND | | |
| J902, the same, F9P B | 1 | QWIIC_3V3 | in (sense) | U906's EN |
| | 2 | SDA | both | S16 (RC2.1: S6) |
| | 3 | SCL | both | S14 (RC2.1: S15) |
| | 4 | GND | | |
| | 5 | TIMEPULSE | in | S10 (U907; RC2.1: S16) |
| | 6 | GND | | |
| J406, JST GH-6 (SM06B-GHS-TB), the Cube Orange's TELEM2 port: the Pixhawk connector standard's pinout, named from the autopilot's side; a 1:1 cable | 1 | VCC (the autopilot's 5 V) | | not connected: the pod takes nothing from it |
| | 2 | TX (its output) | in | S0 (RC2.1: S8) |
| | 3 | RX (its input) | out | S5 (RC2.1: S9) |
| | 4 | CTS (its input) | out | S3 (the gateware's RTS; RC2.1: S12) |
| | 5 | RTS (its output) | in | S1 (the gateware's CTS; RC2.1: S10) |
| | 6 | GND | | |

The F9P cable: a Qwiic JST-SH 4 at the F9P's end (black GND, red 3.3 V, blue SDA, yellow SCL) plus a wire from the
SparkFun board's PPS pin, each signal twisted with a ground, 1 m at most; the SH end has only a friction lock, so tie
it.  The firmware's rules for the F9Ps' I2C keys (RAM layer only, I2C-port keys only, polled at 10-20 Hz) are in
STORAGE_AND_F9P_LINK.md 3.  ArduPilot: SERIAL2_PROTOCOL 2 (MAVLink 2) on TELEM2, BRD_SER2_RTSCTS 2 (auto) or 0 if the
gateware leaves S_FC_CTS (S3) undriven, 460800 or 921600 baud.

## 2. Clocks

| Clock | Frequency | From | To |
|---|---|---|---|
| reference in | 10-200 MHz: square, or sine +6 to +16 dBm. In flight **125 MHz**, the LBE-1421's OUT2 (the owner, 2026-12-01; docs/HARNESS.md sets it up); 10 MHz stays a lab reference | REF IN SMA | RC3: the LTC6957-1 (U101) is DNP and REF IN reaches the LMX2572's OSCinP through the bypass links R143 and R144 (C101, R143, C105 to OSCinP; OSCinM AC-grounded through C106, R144 and C102; R108's 100 ohm still across OSCin; sim/PATH_MODEL.md 11.17.9). RC2.1 as released: the LTC6957-1, LVPECL with 150 ohm pull-downs, AC-coupled to the LMX2572's OSCin (100 ohm across it, R108; IPBUF_TERM = 0) |
| bit clock | 3.75 GHz | LMX2572 RFoutA (VCO direct) | ADCLK944: Q0 flip-flop A, Q2 flip-flop B; rev B: Q1 GNSS sampler 0 (U710), Q3 GNSS sampler 1 (U810), the same edges as the transmit flip-flops (docs/gnss_timing/FRONTEND.md I5); each output has a 100 ohm pull-down at the driver |
| transceiver reference | 117.1875 MHz = 3750 / (4 x 2 x 4) | LMX2572 RFoutB in SYSREF continuous mode, delay 0-200 steps of ~5 ps | LMK1D1204: OUT0 `REFCLK`, OUT1 `P2C_CLK`, OUT2 and OUT3 unused (100 ohm across each, its data sheet) |
| GTP PLL | 1.875 GHz = 117.1875 MHz x 16 (N1 = 4, N2 = 4, M = 1), D = 1 | | 3.75 Gb/s, `TXUSRCLK2` = 187.5 MHz for a 20-bit word |

## 3. The pMCU (STM32G071CBU6)

**What the pMCU controls (rev B, firmware 0.2; `firmware/CHANGES-revB.md`).** The PLL, both attenuators, both
filter banks (rows A-D, 3.6), the flip-flops' half of the transmit enable (3.4), the heaters, ALERT_N and the
telemetry. **Not the GNSS timing receiver:** its LNAs, samplers and RX muxes belong to the Brain-1's gateware.
`S_RX_SEL` (S9) switches the RX muxes and `S_GNSS_EN` (S7) the LNAs' LP5907 (section 1); neither line reaches a
pMCU pin, and the pMCU has no free pin to read them. Its only view of the receiver is the LNAs' rail, +2V8_GNSS, on
U411 channel 3 (`GNSS_MV`, `GNSS_MA`, STATUS[15]: 3.6). Rev B also removed the -3.3 V rail (the PE42540s make their
own), so STATUS[13] is reserved.

### 3.1 I2C on the SYZYGY bus

The pMCU answers at the DNA address its R_GA divider gives (0x30-0x3F; 0x31 on the Brain-1's Port B), with
two-byte sub-addresses, high byte first, 1-32 bytes per transaction (SYZYGY DNA specification 2.2):

| Sub-address | What | Access |
|---|---|---|
| 0x0000-0x0005 | DNA firmware registers: firmware major, minor; DNA major, minor; DNA EEPROM size high, low | read |
| 0x8000-0x8FFF | the DNA image (header, CRC, strings) | read |
| 0x9000-0x9FFF | reserved by the DNA spec (the reference firmware's sequencer) | |
| **0x4000-0x40FF** | **the pod's registers** (below) | read / write |

**Band changes** (`BAND`, 3.6).  Rev B: each channel has four filter rows, A-D, between two pSemi PE42540 SP4T
switches (`gen/bank.py`, drawn by `gen/sch_bands.py`); the pMCU drives the first switch's V1 and V2, and the second
takes V1 inverted (one 74LVC2G14 gate) and V2 itself.  The channels are mirror images on the board, so each row has
its own levels per channel (3.6).  A write to `BAND` is ACKed and stored at its STOP like any other; the main loop
applies it on its next pass, normally within 1 ms (`firmware/src/app.c`, `band_apply()`).  For each channel whose
row changed:

1. FF_EN_x goes low: the flip-flop is held in reset (3.4), so no RF reaches the switches while they move;
2. BAND_x_V1 takes the row's level, then BAND_x_V2 (table in 3.6).  When both move, V2 follows V1 by 40 us: with
   its internal negative generator (VSS_EXT grounded) the PE42540 switches at 25 kHz at most (Table 3, note 1).
   Meanwhile the switches sit on a third throw; the mute covers it;
3. the pMCU waits 100 us after the last edge.  The PE42540 settles to 0.05 dB of final in 18 us at most after a
   rising control edge and 45 us after a falling one (14 and 15 us typical, -40 to +85 C: Table 3);
4. FF_EN_x returns to the level it had, and the output gate (CONTROL[0], VIO, lock, temperature) carries on.

The wait happens even when the channel was already muted.  Channels changed in one write move together, with one
wait; the other channel is not touched.  `BAND_DRIVEN` reports the rows once driven.  The host needs no sequence of
its own (TX_EN and CONTROL[0] may stay on), but the 100-140 us of reset reach that lane's loopback, which loses lock
and re-acquires: clear its counters after a band change (3.7).  The PE42540's VDD and its control lines share
+3V3, the pMCU's own rail (its control inputs' maximum is 4 V).

### 3.2 The pod's registers (sub-address 0x4000 + offset; little-endian; writes take effect at once)

| Offset | Name | Bits | Meaning |
|---|---|---|---|
| 0x00 | `ID` | 32 | 0x44434852 ("DCHR") |
| 0x04 | `VERSION` | 16 | firmware version (major.minor) |
| 0x06 | `STATUS` | 16 | [0] PLL locked, [1] reference present, [2] VIO good, [3] REFCLK enabled, [4] outputs enabled (both enables), [5] zone at set point (all four loops within 0.2 C), [6] a rail out of range (+5V, +3V3_PLL, +3V3_RF, +2V5_CML or the 3.3 V input: the ADC's check and the INA3221s', 3.6), [7] over-temperature (any sensor > 85 C: heaters off, outputs muted), [8] TX_EN from the FPGA, [9] warm-up in progress |
| 0x08 | `CONTROL` | 16 | [0] output enable request (the pMCU's half of the flip-flop enable), [1] heaters on, [2] REFCLK enable override (1 = follow VIO-good, the default), [3] PLL re-program, [4] PLL SYNC pulse, [8] ALERT_N on lock loss, [9] ALERT_N on zone excursion, [11] ALERT_N on the sensors' alarm, [12] RC3: arm the heaters although a TMP117's limits could not be verified, [15] save CAL (self-clearing).  Power-up **0x0B04: heaters off** until commanded (0x0B06), unless the stored flag `CAL_HEAT_AUTO` (CAL+0x22 = 0x0001) is set |
| 0x0A | `REF_HZ` | 32 | the reference frequency the PLL is programmed for (125000000 default, the drone's LBE-1421; 10000000 a lab reference); writing re-programs it.  A lab reference autodetect does not try (25, 50, 100 MHz) is written here, or stored as `CAL_REF_MHZ` (CAL+0x2A, register 0xAA, in MHz; CONTROL[15] saves it) |
| 0x0E | `SYSREF_DELAY` | 16 | 0-200: the transceiver reference's delay, ~5 ps a step (the eye search writes this) |
| 0x10 | `ATTEN_A` | 16 | channel A's attenuation in 0.25 dB steps, 0-127; power-up 127 |
| 0x12 | `ATTEN_B` | 16 | channel B's, the same |
| 0x14 | `SETPOINT` | 16 | the zone's set point in 0.01 C: 2500-7000 (25.00-70.00 C), 6500 default; at power-up the stored `CAL_SETPOINT` if valid.  Taken only with CONTROL[0] clear (a new set point voids the calibration and restarts the warm-up) |
| 0x16 | `HEATER_MAX_MW` | 16 | the four groups' total power limit, mW. RC3: 9980 default and maximum (firmware/src/config.h POD_RC3: HEATER_MAX_MW_DEFAULT and _LIMIT; groups 2-4 on 5 V together at most HEATER_5V_MAX_MW 7500). RC2.1: 7500 (docs/THERMAL.md 10.2; 1.84 A from 5 V with the rest of the pod). This row said 6500 until 2026-12-01 |
| 0x20-0x27 | `TEMP[0..3]` | 4 x 16 | the TMP117s in 0.01 C: [k] is loop k+1's sensor, U505-U508 at 0x48-0x4B (placed by sim/THERMAL_LAYOUT.md's four-group layout; U508 was the PLL's logger) |
| 0x28-0x2F | `HEATER_MW[0..3]` | 4 x 16 | each group's commanded power, mW |
| 0x30-0x33 | `DET_A`, `DET_B` | 2 x 16 | signed: the level at each channel's ADL5904 in 0.01 dBm, VRMS / slope + intercept (defaults 36.5 mV/dB and -35.2 dBm, its 10 MHz figures; calibrated per board in the lab, `CAL`).  Specified over -30 to +15 dBm (VRMS 0.19-1.83 V); nominal output about -18 dBm.  The tap couples 14.6 dB, so the line there is about DET + 14.6 dB (3.6) |
| 0x34-0x3F | `RAIL[0..5]` | 6 x 16 | mV: +5V, +3V3_PLL, +3V3_RF, +2V5_CML, +3V3, VIO.  [0] and [4] from U411 and [1]-[3] from U410 (the INA3221s, 3.6) while those answer; else [0], [3], [4] from the pMCU's ADC (+3V3 as VDDA, from VREFINT) and [1], [2] read 0.  VIO always from the ADC |
| 0x40 | `UPTIME_S` | 32 | seconds since power-up |
| 0x44 | `PPS_COUNT` | 32 | PPS edges seen by the pMCU |
| 0x48 | `LOCK_LOSSES` | 16 | PLL unlock events since power-up |
| 0x80-0xFF | `CAL` | | per-board calibration (detector intercepts and slopes, sensor offsets, the four groups' full-scale currents), kept in flash |

### 3.3 Pins (STM32G071CBU6, UFQFPN-48; alternate functions from `gen/pintables.py`, DS12232 rev 5)

| Pin | Port | Function | Net | Notes |
|---|---|---|---|---|
| 45, 46 | PB6, PB7 | I2C1 SCL, SDA (AF6), slave | `SZG_SCL`, `SZG_SDA` | the SYZYGY bus; pull-ups on the carrier.  PB6/PB7 so the STM32's I2C bootloader (I2C1 on PB6/PB7 only) answers on this bus: firmware updates from the Brain-1 |
| 25, 26 | PB13, PB14 | I2C2 SCL, SDA (AF6), master | `SNS_SCL`, `SNS_SDA` | the four TMP117s at 0x48-0x4B (the loops), the INA3221s U410 at 0x40 and U411 at 0x41, the TMP1075s U510-U513 at 0x4C-0x4F (telemetry, 3.6); round seven: the ADS7128 ADC U412 at 0x10, the TMP1075s U514 0x50 and U515 0x51, the LSM6DSO U414 at 0x6A, the BME688 U413 at 0x76 (the address table below); 4.7 k pull-ups to +3V3.  One transaction at a time (`firmware/src/sensbus.c`) |
| 39 | PD1 | SPI2 SCK (AF1) | `SPI_SCK` | the LMX2572 and both PE43711s |
| 27 | PB15 | SPI2 MOSI (AF0) | `SPI_MOSI` | |
| 41 | PD3 | SPI2 MISO (AF1) / GPIO | `PLL_MUXOUT` | the LMX2572's MUXout: lock detect, or register read-back |
| 38 | PD0 | GPIO out | `PLL_CSB` | the LMX2572's chip select, idle high (10 k pull-up to +3V3_PLL, so nothing feeds the PLL while its rail is off).  The firmware raises PLL_CE and drives the SPI only while U410 reads +3V3_PLL within 3.135-3.465 V, in a reading taken 120 ms or more after +5V (the LDO's input) came into range; if U410 does not answer, once +5V has been in range for 250 ms.  The first +5V ADC scan out of range (every 5 ms) parks them; a U410 reading out of range parks them within one telemetry cycle (250 ms).  The attenuators' SPI waits likewise for +3V3_RF |
| 40 | PD2 | GPIO out | `ATTA_LE` | channel A's PE43711 latch, idle low (10 k pull-down) |
| 42 | PB3 | GPIO out | `ATTB_LE` | channel B's, idle low |
| 43 | PB4 | GPIO out | `PLL_CE` | the LMX2572's chip enable: 100 k pull-down, so it stays powered down until the pMCU runs |
| 44 | PB5 | GPIO out | `PLL_SYNC` | the LMX2572's SYNC pin (phase synchronisation) |
| 47 | PB8 | GPIO out | `PLL_SYSREFREQ` | the LMX2572's SysRefReq pin (starts the continuous SYSREF) |
| 2 | PC14 | GPIO, three-state (RC3; PB9, pin 48, on RC2.1) | `REFBUF_SEL` | the LMK1D1204's IN_SEL: **left high-impedance (input mode, the reset state) its outputs are static**; driven, it selects the input.  So `REFCLK` and `P2C_CLK` stay off until the pMCU sees VIO good |
| 48 | PB9 | GPIO out (RC3) | `HEAT_ARM` | the heaters' arm line: feeds THERM_N's pull-up R536; low from reset until the firmware has checked the sensors' limits |
| 8 | PF0 | GPIO out | `FF_EN_A` | the pMCU's half of channel A's enable (AND with `TX_EN`: both high = run), 100 k pull-down |
| 9 | PF1 | GPIO out | `FF_EN_B` | channel B's |
| 28, 29, 32, 33 | PA8, PA9, PA10, PA11 | TIM1 CH1-CH4 PWM (AF2) | `HEAT1_SET`, `HEAT2_SET`, `HEAT3_SET`, `HEAT4_SET` | the four heater groups' current set points, each through a 74LVC1G08 gated by THERM_N (U509 for group 4) and a 2-pole RC filter (group 4: U501 unit D, Q504).  PA11 was S_ALERT_N |
| 34 | PA12 | GPIO in | `TX_EN_3V3` | the FPGA's `TX_EN`, translated; 10 k pull-down |
| 37 | PA15 | TIM2 CH1 input capture (AF2) | `PPS_3V3` | the buffered PPS |
| 1 | PC13 | GPIO out (3 mA RTC-domain pin) | `LED_LOCK` | 1 k to its LED.  RC2.1's second pMCU LED, `LED_HEAT` on PC14, is gone from RC3.  The TX LED is not the pMCU's: `TX_EN_3V3` drives it through its 1 k, so it shows TX_EN directly |
| 3 | PC15 | GPIO out (3 mA RTC-domain pin) | `BAND_A_V2` | channel A's V2, to both of its PE42540s (V2 is not inverted for the second); drives CMOS inputs only; **100 k pull-up** (with `BAND_A_V1`: H H, channel A's row C, until the pMCU runs).  Was LED_TX |
| 11 | PA0 | ADC IN0 | `R_GA` | the geographical address (10 k pull-up on the pod, the carrier's R_GA down) |
| 12 | PA1 | ADC IN1 | `VIO_MON` | VIO through 10 k / 10 k |
| 13 | PA2 | ADC IN2 | `DET_A_ADC` | channel A's ADL5904 VRMS (`DET_A`, 0.19-1.83 V over its range), through 1 k (the bootloader may drive PA2 as USART2 TX: 1 k keeps that to about 3 mA into the detector's output) |
| 14 | PA3 | ADC IN3 | `DET_B_ADC` | channel B's, through 1 k (bench check: the bootloader with PA3 low) |
| 15 | PA4 | ADC IN4 | `MON_5V` | +5V (after the fuse) through 20 k / 10 k |
| 16 | PA5 | ADC IN5 | `HEAT4_I` | group 4's sense resistor, as HEAT1-3_I (RC3: 0.5 ohm, 0-0.28 V at the full-scale 553 mA; RC2.1: 1 ohm, 0-0.4 V).  Was MON_3V3_PLL |
| 17 | PA6 | GPIO, open drain | `S_ALERT_N` (via the S2 line; RC2.1's S1) | 10 k pull-up to VIO on the pod.  Was MON_3V3_RF (ADC IN6, no longer scanned).  PA6 is also the system bootloader's SPI1 MISO (AF0): check on the bench that the bootloader leaves it alone |
| 18 | PA7 | ADC IN7 | `MON_2V5_CML` | through 10 k / 10 k |
| 19, 20, 21 | PB0, PB1, PB2 | ADC IN8-10 | `HEAT1_I`, `HEAT2_I`, `HEAT3_I` | groups 1-3's sense resistors (RC3: 0.5 ohm each, 0-0.42 V on group 1 at its full-scale 831 mA and 0-0.28 V on groups 2-3; RC2.1: 1 ohm, 0-0.4 V; firmware/src/config.h HEATER_FS_MA_AT_3V3_K, HEATER_SENSE_MOHM_K) |
| 22 | PB10 | GPIO out | `BAND_B_V1` | channel B's first PE42540's V1 (its second's through one 74LVC2G14 gate, inverted: `BAND_B_V1N`); **100 k pull-down** (with `BAND_B_V2`: L L, channel B's row D, until the pMCU runs; codes in 3.6).  Was a spare ADC input (IN11), no longer scanned |
| 35, 36 | PA13, PA14 | SWDIO, SWCLK | `SWDIO`, `SWCLK` | Tag-Connect TC2030 |
| 10 | PF2 | NRST | `NRST` | Tag-Connect; 100 nF to ground |
| 30 | PC6 | GPIO out | `REF_FILTA` | the LTC6957-1's FILTA (10 k pull-up: high at reset; the -1, LVPECL out, replaced rev A's -2 with the same filter pins).  FILTB is strapped high by its own 10 k, so FILTB/FILTA H/H = 50 MHz input bandwidth (10 MHz sine), H/L = 160 MHz (FILTA low, for 100 MHz and up).  RC3: U101 is DNP, so FILTA drives nothing (the firmware keeps the rule; at 125 MHz it reads low) |
| 31 | PC7 | GPIO out | `BAND_B_V2` | channel B's V2, to both of its PE42540s; **100 k pull-down**, as `BAND_B_V1`.  Was REF_FILTB |
| 23 | PB11 | GPIO in | `THERM_N` | the four TMP117 ALERTs wired together (R536, 2.2 k, to `HEAT_ARM`; 10 k to +3V3 on RC2.1): low = a sensor over its EEPROM limit (85 C).  It also gates all four heater PWMs in hardware |
| 24 | PB12 | GPIO out | `BAND_A_V1` | channel A's first PE42540's V1 (its second's inverted, `BAND_A_V1N`); **100 k pull-up**, as `BAND_A_V2` |
| 4, 5, 6 | VBAT, VREF+, VDD/VDDA | | `+3V3` | 100 nF at each, 1 uF at VDD |
| 7, EP | VSS | | `GND` | |

### 3.4 The flip-flops' enable and bias (the schematic's arithmetic)

The NB7V52M's D, CLK and R inputs and their termination pins (VTD, VTD-bar, VTCLK, VTCLK-bar, VTR) share one bias,
49.9 ohm over 150 ohm from +2V5_CML = 1.88 V (inside VCMR 1.05-2.45 V), decoupled 100 nF.  Its 37 ohm source keeps the
data sheet's worst-case input currents (+-250 uA a pin, six pins) to 0.06 V; it costs 12.5 mA a flip-flop.  R sits on
the bias; R-bar is driven single-ended (data sheet: Vth on the complementary input, VIH >= Vth + 100 mV, VIL <= Vth -
100 mV, swing 200-1200 mV) with VTR-bar left open: 1 k to +2V5_CML and 1.2 k from the output of a 74LVC1G08 (TX_EN_3V3
AND FF_EN_x, on +2V5_CML).  Gate low: R-bar = 1.36 V, 0.52 V below R (reset, Q low, no RF); gate high: 2.50 V, 0.62 V
above (run); swing 1.14 V; 545 ohm source (0.14 V at 250 uA).  (An earlier draft fed R-bar's 50 ohm termination
from the shared bias, which the gate would have pulled to 0.4 V; the next used 22 k / 16.9 k and 1 k / 2.7 k, which
the pin audit showed the input currents could move by volts.)

### 3.5 Thermal cut-off in hardware

THERM_N is the wire-OR of the four TMP117 ALERT outputs.  The pMCU writes each sensor's EEPROM once (therm mode,
THIGH 85 C, TLOW 80 C, active low, continuous conversion), and from then on the sensors alone hold THERM_N low above
85 C.  Each of the four heater PWMs passes a 74LVC1G08 (PWM AND THERM_N; U509 for group 4) before its filter, so the
cut-off works with the pMCU crashed, in reset or in its bootloader, **once the firmware has run at least once**.

**What the cut-off does not cover (corrected 2026-12-01; this section used to say that in reset "the PWM pins float,
4.7 k holds the set points at 0 V", which is not so).**
- The PWM pins (PA8, PA9, PA10, PA11: HEAT1_SET to HEAT4_SET) go straight to the gates' inputs with no pull-down. The
  4.7 k is after the gate. With the pMCU in reset or halted, a floating gate input may read high, and its loop then
  runs at its full 0.4 A.
- The ROM bootloader's USART1 is on PA9 (TX, "alternate push-pull, pull-up") and PA10 (RX, pull-up): AN2606 Rev 71,
  Table 108 (datasheets/txt/an2606_rev71_stm32_bootloader.txt). So in the bootloader loops 2 and 3 are full on. A
  blank STM32G0 starts the bootloader by itself. (The table also gives the bootloader's I2C address: 7-bit 0x51.)
- So a board whose TMP117s have never been written (their limit is then the part's default, far above 85 C) has no
  cut-off at all, and a board fresh from assembly turns heaters on at first power: about 0.8 A and 4 W, at worst 1.6 A
  and 8 W.
- The pMCU, the TMP117s and the gates run from +3V3; the heaters run only from +5V. So the first power of a new board
  is 3.3 V alone, to flash the pMCU and let it write the limits ([BRINGUP.md](BRINGUP.md)).
- RC3 adds a heater arm line (THERM_N's pull-up fed from a pMCU pin with a pull-down) and pull-downs on the four set
  lines ([mfg/release_blockers.md](../mfg/release_blockers.md)).

**What RC3 does (its netlist, build/rc3/frozen_hw_rc3_4 and later; RC2.1 above is unchanged).**
- **The arm line.** THERM_N's pull-up is R536, 2.2 k, from HEAT_ARM, the pMCU's PB9 (pin 48), not from +3V3; HEAT_ARM
  has R552, 1 k, to ground. Blank, in reset or in the ROM bootloader the pin is high-impedance, so THERM_N sits at
  0.46 V at most (the bootloader's pull-up on PB11, 25 k or more, against 2.2 k and 1 k) and every gate is shut. The
  firmware drives HEAT_ARM high once it has checked the sensors' limits; THERM_N low while disarmed is not a trip.
  REFBUF_SEL moves from PB9 to PC14.
- **The set lines.** 100 k to ground on each of HEAT1_SET to HEAT4_SET, at its gate (R548-R551). The gates stay shut
  by the arm line whatever the bootloader does to PA9 and PA10.
- **NRST** has 100 nF to ground (C435).
- **The feeds.** THERM_N, halved by 100 k / 100 k (HEAT_EN), also switches both heater feeds: U516 (TPS22975N) from +5V
  to +5V_HEAT for groups 2-4, and U517 from +3V3_HEAT (group 1's own feed from J1 pin 40) to +3V3_HTR. So a shorted
  pass device is cut too, which the gates alone could not do.
- **Loops.** BUK98150-55A pass devices, 0.5 ohm sense (HEATn_I is 0.5 V/A), set-point full scale 0.276 V (groups 2-4,
  0.553 A at +3V3 = 3.3 V) and 0.416 V (group 1, 0.831 A); the firmware caps them at 0.50 A and 0.75 A.
- First power on an RC3 board needs no 3.3 V-alone step for the heaters' sake: with a blank pMCU nothing arms them.

### 3.6 Register additions (the firmware's, accepted)

| Offset | Name | Meaning |
|---|---|---|
| 0x18 | `HEATER_GAIN_PCT` | scales all four loops' gains, 10-400 % |
| 0x1A | `ALERT_LATCH` | the events behind ALERT_N; write 1 to clear |
| 0x1C | `RESET_CAUSE` | power, pin, watchdog, software |
| 0x1E | `BOOT_KEY` | a command key: 0xB007 enters the STM32's I2C bootloader (at 0x51); 0x0D06 makes the outputs, heaters and arm line safe and stops kicking the watchdog, which resets the chip 500 ms later (RESET_CAUSE then reads 4); 0x1DE7 flashes the LEDs at 4 Hz for 10 s (identify).  Any other value counts in BAD_WRITES |
| 0x4A-0x4F | `HEATER_MA[0..2]` | measured heater currents, groups 1-3, mA (group 4's is at 0x5E: 0x50 was taken) |
| 0x50 | `FAULTS` | [0-3] TMP117 k failed, [4-7] heater group k's current does not follow its command, [8] no valid R_GA, [9] CAL invalid at boot, [10] U410, [11] U411, [12]-[15] U510-U513 missing or failed (no answer, a wrong ID register, or three bad cycles in a row; eight good ones clear it) |
| 0x52 | `BAD_WRITES` | rejected or ignored writes |
| 0x54 | `PLL_STATE` | PLL state and plan index |
| 0x56 | `REF_FILT` | (RC2.1; on RC3 U101 is DNP and the bits drive nothing) [0] the LTC6957-1's FILTA as driven; [1] FILTB, always 1 (strapped high on the board: a written bit 1 is ignored, not counted); [15] 1 = drive [0] as written, 0 = automatic from REF_HZ (the data sheet picks the filter by the input's slew rate).  Other bits: the write is rejected and counted |
| 0x58 | `TMP117_EEPROM` | 4 bits per sensor: 0 not yet checked, 1 already right, 2 programmed and verified, 3 programming failed, 4 no answer |
| 0x5A | `BAND` | [1:0] channel A's row, [3:2] channel B's: 0-3 = rows A-D (table below); power-on **0x000E**, A on row C and B on row D (the pulls' state: A's up, B's down; row C stops GNSS L1, row D takes it 20 dB or more down).  [15:4] read 0; a write that sets them still takes [3:0] and counts in `BAD_WRITES`, as `CONTROL` does.  Applied as in 3.1 |
| 0x5C | `BAND_DRIVEN` | read-only, `BAND`'s layout: the rows the V1/V2 lines now select (equal to `BAND` within a main-loop pass) |
| 0x5E | `HEATER_MA3` | group 4's measured current, mA (HEAT4_I) |
| 0x60-0x69 | `RAIL_MA[0..4]` | signed mA, `RAIL`'s order: the 5 V behind the fuse F401 (heater groups 2-4; on RC3 without the 0.31 A of U404 and U405, which hang ahead of it), +3V3_PLL, +3V3_RF, +2V5_CML, the 3.3 V behind FB401 (RC3: without heater group 1's 0.75 A) |
| 0x6A | `GNSS_MV` | **rev B:** signed mV, +2V8_GNSS (the GNSS LNAs' LP5907, U901), U411 channel 3's bus voltage.  0 while `S_GNSS_EN` holds the LNAs off.  Rev A had `NEG3V3_MV` here (the -3V3 rail, gone) |
| 0x6C | `POWER_IN_MW` | mW: the pod's input power, 5 V and 3.3 V, V x I |
| 0x6E-0x75 | `TEMP_X[0..3]` | signed 0.01 C, the TMP1075s: [0] U510 the cold end by the regulators, [1] U511 under channel A's filter bank, [2] U512 under channel B's, [3] U513 the far end beside OUT A.  Monitoring only |
| 0x76 | `GNSS_MA` | **rev B:** signed mA, +2V8_GNSS's current (U411 channel 3, R901 50 mohm: 0.8 mA LSB).  About 37-40 mA with the eight BGA524N6 on, 0 off |
| 0x78 | (reserved) | reads 0 (DroneChirp-ECP5's `BOOT_OPT`) |
| 0x7A | `HEAT_STATE` | the heaters' state beyond STATUS, the same on both boards: [0] armed (always 1 on RC2.1, which has no arm line); [1] the autostart flag is stored; [2] a loop at its floor (under 50 mW) or its limit (over 95 % of what its group can deliver at the measured rail), or the total at its cap, for 10 s; [3] ready to map (all four loops in the band through the window, none at a limit, the heaters' 10 s-averaged total steady within 30 mW over 120 s), [9:8] its grade (1: 10^-3, 2: 18 mW over 180 s, 3 x 10^-4; 3: grade 2 held 180 s more, 10^-4); [4] the set point more than 0.10 C from the calibration's (`CAL_AT_SETPOINT`); [5] no calibration set point stored; [6] RC3: not armed, a TMP117's limits unverified or none answering; [7] parked (TX_EN low, CONTROL[0] and [1] clear, both attenuators at 127); [15:12] the stuck-loop trip, by group (a group's current over its command by 50 mA or over its design current by 25 mA for 2 s: RC3 drops HEAT_ARM, RC2.1 zeroes every PWM; until a reset) |

**Telemetry** (`firmware/src/monitor.c`).  On the sensors' I2C bus, read every 250 ms (each INA3221 channel's average
is renewed every 106 ms); every reading of a chip that is missing or failed reads 0x8000:

| Chip | Address | Channel | Measures | Shunt |
|---|---|---|---|---|
| INA3221 U410 | 0x40 | 1, 2, 3 | +3V3_PLL (U404), +3V3_RF (U405), +2V5_CML (U406): bus voltage at IN-, the rail itself | 50 mohm each (40 uV LSB: 0.8 mA) |
| INA3221 U411 | 0x41 | 1 | the 5 V input, heaters included | 20 mohm (2 mA) |
| | | 2 | the 3.3 V input | 50 mohm |
| | | 3 | **rev B:** +2V8_GNSS, the GNSS LNAs' rail (`ISNS_GNSS` to `+2V8_GNSS` across R901 on the GNSS sheet) | 50 mohm (0.8 mA) |
| TMP1075 U510-U513 | 0x4C-0x4F | | temperature, 0.0625 C, +-1 C max; ALERT not connected | |
| **round seven** (docs/TELEMETRY.md): | | | | |
| ADS7128 U412 (the TLA2528 until 2026-11-27, short at JLCPCB; ALERT, pin 12, open) | 0x10 | AIN0 | `VTUNE_MON`: the LMX2572's Vtune through 100 k and a TLV9061 follower (U108); expected 0.4-2.8 V | 12 bits of AVDD (+3V3): 0.81 mV |
| | | AIN1 | `DET_REF`: the reference's level after REF IN's pad (RC2.1: the squarer's input; RC3: the feed to OSCin through the bypass links), ADL5904 U106 behind 330 / 49.9 ohm (36.5 mV/dB, -30 dBm at about 0.19 V) | |
| | | AIN2 | `DET_CLK`: the 3.75 GHz bit clock's level at the fanout's Q2+, ADL5904 U107 behind 470 / 49.9 ohm | |
| | | AIN3, AIN4 | spares, each on a test pad | |
| | | AIN5-AIN7 | open | |
| TMP1075 U514 | 0x50 | | the clock section (A2 low, A1 SDA, A0 SDA) | |
| TMP1075 U515 | 0x51 | | the 5 V entry (A2 low, A1 SDA, A0 SCL) | |
| LSM6DSO U414 | 0x6A | | 6-axis IMU: acceleration and rotation (SA0 low through 10 k; interrupts open) | |
| BME688 U413 | 0x76 | | pressure, humidity, temperature (SDO low through 10 k; gas heater unused) | |
| ADS112C04 U416, U417 (RC3 only) | 0x47, 0x46 | AIN0-3 | the 16-bit converters in the zone, on +3V3_RF (DECISIONS A4): lane A's (U416) and lane B's (U417) flip-flop NTC (TH201, TH301, under each transmit flip-flop), the Kelvin tap of +2V5_CML at the flip-flop's pin 12 (CML_SNS_A, CML_SNS_B) and the level detector; read-only to the host at sub-address 0x4300 (firmware/src/adc16.h ADC16_SUB_BASE; firmware/src/sensors_config.h) | |

The sensors' bus addresses in all: 0x10 ADC; 0x40, 0x41 INA3221; 0x46, 0x47 ADS112C04 (RC3); 0x48-0x4B TMP117;
0x4C-0x4F, 0x50, 0x51 TMP1075; 0x6A IMU; 0x76 BME688.  None shared.  The pMCU's firmware for the round-seven parts is the firmware agent's
(`firmware/src/sensors.c`, `src/sensors_config.h`; `firmware/CHANGES-telemetry.md`).

**The round-seven sensors' registers** (firmware, 2026-11-25): a read-only block at **sub-addresses 0x4200-0x425F**,
served by `szg_slave.c` beside the pod's registers, the same layout as DroneChirp-ECP5's (`firmware/src/sensors.h` has
every field).  16 bits little-endian; 8000h (8000 0000h for the 32-bit pressure) while a chip is missing or failed.
Read every second (the slow cycle: the BME688 in forced mode, T x2, P x4, H x1; the ADC's five channels; the two
TMP1075s); the IMU's acceleration every 20 ms for the vibration RMS (416 Hz, +-8 g, +-1000 dps, BDU; its configuration
checked every second and rewritten after a reset).  The BME688's gas heater is off (heat_off 1, run_gas 0).

| Offset | Name | Meaning |
|---|---|---|
| 0x00 | `SENS_ALARM` | [0] Vtune outside 0.4-2.8 V, [1] DET_REF, [2] DET_CLK outside -30..+15 dBm (the ADL5904's specified range, until the levels are measured); held two readings either way; [3] a channel of a 16-bit converter outside its window (RC3) |
| 0x02 | `SENS_FAULTS` | missing or failed: [0] the slow ADC (U412), [1] the BME688, [2] the LSM6DSO, [4] U416, [5] U417 (RC3's 16-bit converters), [8] U514, [9] U515 |
| 0x04 | `SENS_INFO` | [1:0] the ADC found (1 TLA2528, 2 ADS7128), [2] a BME688, [11:8] 2 (the extra TMP1075s) |
| 0x06 | `IMU_SAMPLES` | acceleration samples in the last vibration window (about 50) |
| 0x08 | `SENS_CYCLES` | slow cycles (1 s), wrapping |
| 0x10-0x1F | `ADC_MV[0..7]` | signed mV, AIN0-AIN7 (AIN5-7: 8000h) |
| 0x20 | `VTUNE_MV` | signed mV |
| 0x22, 0x24 | `DET_REF_CDBM`, `DET_CLK_CDBM` | signed 0.01 dBm at each detector: VRMS / slope + intercept |
| 0x28-0x37 | `TEMPX2[0..7]` | signed 0.01 C: [0] U514, [1] U515, [2-7] 8000h |
| 0x38, 0x3A | `ENV_T_C100`, `ENV_RH_C100` | signed 0.01 C; 0.01 %RH |
| 0x3C | `ENV_P_PA` | 32 bits, Pa |
| 0x40-0x4B | `ACC_MG[0..2]`, `GYRO_DDPS[0..2]` | signed mg; signed 0.1 dps |
| 0x4C | `IMU_T_C100` | signed 0.01 C |
| 0x4E, 0x50-0x55 | `VIB_RMS_MG`, `VIB_AXIS_MG[0..2]` | mg: the acceleration's RMS about its mean over the last second, all axes together, then per axis (50 unsynchronised samples) |

- **STATUS[13]** (`ST_SENS_ALARM`; reserved since rev A's -3V3 went) is set while SENS_ALARM is not 0, and the alert
  latch takes it (ALERT_LATCH[13]).  DroneChirp-ECP5 has it at STATUS[2].
- **ALERT_N** follows it unless **CONTROL[11]** (`CTL_ALERT_SENS`, new, default 1) is cleared.  **CONTROL's default
  is 0x0B04, heaters off (0x0B06 with the stored autostart flag).**
- **STATUS[14]** and its latch bit also cover SENS_FAULTS.
- **CAL + 0x1A-0x21:** the two detectors' intercepts (int16, 0.01 dBm) and slopes (uV/dB), DET_REF's then DET_CLK's;
  by default the ADL5904's 36.5 mV/dB and -35.2 dBm.  An erased word (FFFFh) means the default, so a CAL block saved
  by older firmware still works.

- **Configuration.** INA3221: all three channels, 16 averages, 1.1 ms bus and shunt conversions, continuous
  (7527h), checked every cycle and rewritten if a chip has lost it. TMP1075: its power-up configuration.
- **Present.** INA3221 Manufacturer ID (FEh) 5449h and Die ID (FFh) 3220h; TMP1075 Device ID (0Fh) 7500h.
- **Limits** (STATUS[6] and the alert latch, two cycles in a row either way, beside the ADC's 5 ms check of +5V,
  +2V5_CML and +3V3): +3V3_PLL and +3V3_RF 3.135-3.465 V, +2V5_CML 2.375-2.625 V (+-5 %), the 3.3 V input
  3.02-3.465 V, the 5 V input 4.3-5.5 V. The inputs are read behind their fuse, ferrite and shunt, so their low limits
  are SYZYGY's at J1 less that path at full load (2026-12-24; 3.135 and 4.5 V before: `firmware/src/config.h` has the sum).
- **F401 open (RC3).** U404 and U405 are fed ahead of it, so an LMX2572 that reports lock keeps running: STATUS[6] and
  the alert latch say it, the heaters stop, nothing else does (2026-12-24; the firmware parked the synthesizer before).
- **+2V8_GNSS** (rev B): bad when it carries more than 5 mA (the LNAs on, or a fault) and reads outside 2.7-2.9 V,
  two cycles in a row either way: STATUS[15] and the alert latch.  The carrier switches the rail with `S_GNSS_EN`,
  which the pMCU cannot see, so 0 V at 0 mA is "off", not a fault; a dead LDO with it high looks the same, and only
  the gateware, which drives it, can tell the two apart (`GNSS_MV`, `GNSS_MA`).
- **-3V3** (rev A only): gone with the ADRF5040s and the LM2776.  STATUS[13] now carries the round-seven sensors'
  alarm (below).
- **A chip missing or failed:** its FAULTS bit (the round-seven chips: SENS_FAULTS), STATUS[14], the alert latch.

**The rows (rev B).**  The codes mean the same row on both channels, but the two channels are mirror images on the
board (`gen/bank.py` CHANNELS, CODE, PULL, BAND_CODE), so their rows sit on different throws: channel B's levels
are channel A's with V1 inverted.  PE42540 Table 5 (V1 V2): L L RF1, H L RF2, L H RF3, H H RF4; the second switch
takes V1 inverted and V2 the same, so each row meets it on the throw paired with its first (RF1-RF2, RF3-RF4).  The
pulls leave channel A on row C and channel B on row D with no firmware running; the firmware starts there too.

| Code | Row | Filter | Channel A: V1, V2 (first / second switch) | Channel B: V1, V2 (first / second switch) |
|---|---|---|---|---|
| 0 | A | 10-350 MHz (LC + LFCG-360+) | L, L (RF1 / RF2) | H, L (RF2 / RF1) |
| 1 | B | 200-1100 MHz (LC + LFCG-1200+) | L, H (RF3 / RF4) | H, H (RF4 / RF3) |
| 2 | C | 900-1875 MHz, GNSS L1 stopped (LC + three B8666 + LFCG-1800+) | H, H (RF4 / RF3) | L, H (RF3 / RF4) |
| 3 | D | 200-1500 MHz (LC high-pass + LFCV-1450+ x 2 + LFCG-1800+: chain D-7, round seven; GNSS L1 20 dB down or more, the patterns notch it) | H, L (RF2 / RF1) | L, L (RF1 / RF2) |
| pulls | | | 100 k up (PB12, PC15): row C | 100 k down (PB10, PC7): row D |

STATUS gains [10] sensor fault, [11] heater fault, [12] THERM_N low, [13] the round-seven sensors' alarm (SENS_ALARM
not 0; rev A had -3V3 out of range here), [14] a telemetry chip missing or failed (SENS_FAULTS included), [15] (rev B) +2V8_GNSS out of range with the LNAs drawing current.  All
of [6], [7], [10]-[12], [13], [14] and [15] are always in the alert latch (two 2-bit rows would not have fitted in
STATUS: hence `BAND_DRIVEN`).  CONTROL [11] lets STATUS[13] drive ALERT_N (default 1); CONTROL [15] saves the calibration to flash; CONTROL resets
to 0x0B06 (0x0306 before round seven).  REF_HZ
accepts 10, 25, 50, 100 and 125 MHz; **125 MHz is the default, the drone's LBE-1421** (the owner, 2026-12-01).  At
power-up the PLL tries 125 MHz, then 10 MHz; 25, 50 and 100 MHz need a host write to REF_HZ or a stored `CAL_REF_MHZ`
(a 100 MHz lab reference must be stored: autodetect would not find it).  The PLL in SYSREF (SYNC) mode halves N:
125 MHz compares at 62.5 MHz (N = 30; 80 kHz, 63 deg, ~156 fs computed); a 10 MHz reference compares at 5 MHz (N = 375 at
the doubled rate; the loop narrows to 11 kHz, 44 deg, ~370 fs); 25-100 MHz references compare at 25 MHz (42 kHz, 65 deg, ~172 fs)
(firmware/README.md).

**The detectors (rev B: ADL5904).**  Specified from DC to 6 GHz with a 10 MHz column, so row A's 10 MHz content is
now inside its specification (rev A's LTC5582 started at 40 MHz).  The tap is 220 ohm from the line into
49.9 ohm || the ADL5904: 14.6 dB of coupling and about -18 dBm at the detector for the nominal output
(`sim/consigned_parts/README.md`), inside its -30 to +15 dBm.  `DET_x` = VRMS / slope + intercept, with the 10 MHz
figures by default (36.5 mV/dB, -35.2 dBm, Table 1 at 25 C over -25 to -10 dBm).  Over 10-1900 MHz its slope runs
33.9-36.8 mV/dB and its intercept -34.7 to -36.8 dBm, so that one pair reads any row within about 0.3 dB at
-18 dBm; `CAL` still holds one intercept and slope per channel, not per row.  Any level alarm built on them should
use per-row thresholds.  The firmware itself raises no alarm on them.  The envelope comparator (Q, VIN-) is unused
and reaches no pMCU pin.

### 3.7 Gateware notes (accepted)

- P2C_CLK's 2 x 49.9 ohm at the pod is a source termination; the FPGA end is unterminated (DIFF_TERM FALSE).
- Each lane's TXUSRCLK comes from its own MMCM at 8:5 to the reference: each reset may land a lane in one of five
  phases, 4 bits apart (a 16-bit datapath would remove it; all five seen on a bare Brain-1 on
  2026-12-25, without the pod: gateware/README.md section 9, item 1).  Since version 3 the gateware measures the place and
  `dctx.py` turns the pattern sent by as many bits, so it starts at one place of the PPS tagger's frame after every
  `start`; the shipped bitstream is version 3 since 2026-12-26 (gateware/README.md section 2, "Where the patterns start").  One SYSREF_DELAY serves both
  flip-flops: the eye search takes the window where both lanes are clean.
- **If P2C_CLK's synthesizer or the pod's supply drops out while the design runs**, the gateware (version 3) shuts the pattern memories, and each lane then
  sends one 20-bit word over and over, with TX_EN held low from then on (S4; the override `IO_CTRL[1]` excepted), until `dctx.py start`, or until `dctx.py watch` has done that by itself, about a second after the clock is
  back (gateware/README.md section 2, "When a clock is lost", and section 6; measured on a bare Brain-1, not yet with a pod).  Anything on the pod that stops or re-locks that clock on purpose must be followed by
  one of the two.  Neither restores the pod's own registers after a loss of its supply (output enable, SYSREF_DELAY, bands, attenuators).
- The eye search is Linux software through the pMCU (the fabric cannot reach the SYZYGY I2C bus): a start-up script.
- A muted flip-flop returns all zeros to its lane's checker: read "not locked" as "muted?" first.
- The loopback tap is ahead of the band switches, so the row does not change what the receiver sees; the pattern
  does.  A row-A pattern (10-350 MHz) has few transitions (`build/pattern_lb_6000.txt`, written for rev A's
  10-250 MHz filter: 430 in 6000 bits, runs up to 59 bits; 10 MHz content allows runs up to 187 bits at 3.75 Gb/s).
  DS187 Table 93 gives the GTP receiver's run length (CID) as 512 UI maximum; UG482 gives no figure, and its CDR settings
  are qualified only for scrambled/PRBS and 8B/10B data (Tables 4-13 to 4-15).  With TX and RX on one reference, the
  gateware should acquire on a transition-rich pattern, then hold the CDR (RXCDRHOLD = 1, RXCDROVRDEN = 0: UG482 "RX
  CDR Lock to Reference", p. 144) while a row-A pattern plays, or skip the check (`gateware/README.md` section 9,
  item 10).

## 4. The Brain-1's gateware (sketch; `gateware/` will hold it)

| Block | Does |
|---|---|
| two GTP lanes, raw | 3.75 Gb/s from the 117.1875 MHz reference, TX buffer bypassed, 20-bit words |
| pattern RAMs | 6000 bits a lane (300 words), written from Linux over AXI; two patterns or one shared |
| loopback checkers | each lane's receiver against its own pattern, any rotation: error counts and the alignment found |
| PPS time tag | `S_PPS` sampled on `P2C_CLK` (8.5 ns) and finer by an ISERDES; the pattern's bit position at each edge |
| enables | `S_TX_EN`; `S_ALERT_N` as an interrupt to Linux |
| eye search (Linux) | step `SYSREF_DELAY` 0-200 through the pMCU, read the loopback errors at each, set the middle of the widest error-free window |

## Test access (round seven, 2026-11-25; docs/TELEMETRY.md item 9)

Vertical MMCX jacks: BWMMCX-KE (through-hole) at the board's sides (FF, POST, TRIG OUT); Samtec's SMT
MMCX-J-P-H-ST-SM1 on the bottom beside its tap in the clock section and the GNSS strip (REF SQ, CLK 3G75, REFCLK,
SAMP 0/1), where a through-hole jack, needing both sides, displaced the parts round it (docs/LAYOUT.md).  No U.FL
(Prompt 45).  Each pick-off is 1 k into the instrument's 50 ohm: -26.4 dB, 0.21 dB on the
line it watches.  The GNSS inputs themselves (J701, J801) are edge SMAs (docs/HARNESS.md).

| Ref | Label | Signal | Pick-off |
|---|---|---|---|
| J102 | REF SQ | RC2.1: the reference after the squarer (LTC6957-1 OUT1+). RC3 (U101 DNP): the reference itself at OSCin's P side, through the bypass link R143 (net SQ_P), not squared; SMT MMCX, on the bottom | 1 k |
| J103 | CLK 3G75 | the 3.75 GHz bit clock (ADCLK944 Q0+); SMT MMCX, on the bottom by its tap at Q0's In2 via | 1 k |
| J104 | REFCLK | the GTP reference's twin: LMK1D1204 OUT2, + to the jack, - into 49.9 ohm, both AC-coupled; SMT MMCX, on the bottom | direct |
| J202, J302 | FF A, FF B | each channel's flip-flop output after the balun, before the rows (BANK_x_IN) | 1 k |
| J203, J303 | POST A, POST B | each channel's filtered signal at the attenuator's input (the detector tap) | 1 k |
| J702, J802 | SAMP 0, SAMP 1 | each GNSS sampler's D input; SMT MMCX, on the bottom beside its tap | 1 k |
| J404 | TRIG OUT | `S_TRIG` (S12) through a 74LVC1G17 and 68 ohm (short-proof) | - |

Test pads (1 mm): the ADC's spare inputs AIN3 and AIN4, SNS_SCL, SNS_SDA, SPI_SCK, SPI_MOSI, PPS, +5V, +3V3, +3V3_PLL,
+3V3_RF, +2V5_CML, +2V8_GNSS, VIO and two grounds.
