# Bench test: the Brain-1 GTP's lane-to-lane skew and its drift with temperature

2026-12-01, the coordinator, for the owner's bench. This file is the procedure behind [BRINGUP](BRINGUP.md) steps 1.1
and 1.2; their pass numbers are in those rows. It needs no pod, so it can run now on the two bench Brain-1s. RC3's lanes are
matched for a skew of zero, so its order does not have to wait for this; what it finds is taken up afterwards (see the end):
- **The lane skew:** how far lane 1's bits sit from lane 0's at the pod's connector, and whether that moves over GTP
  resets and power cycles. One SYSREF_DELAY serves both flip-flops, so the skew eats the shared eye
  ([DECISIONS](review/DECISIONS.md) A1).
- **The drift:** how the transmit phase moves with the Zynq's die temperature, in ps/°C. That sets whether the in-flight
  dither is needed (BRINGUP 1.2, 10.4).

## What it needs

| Item | Notes |
|---|---|
| Two Brain-1s | Tested one at a time; both are measured, to see the part-to-part spread |
| A SYZYGY TXR breakout on Port B (SZG-BRK-TXR) | TX0 is SYZYGY pins 6/8 and TX1 pins 10/12 ([INTERFACES](INTERFACES.md) 1). The breakout also gives REFCLK in |
| A reference clock: 117.1875 MHz, about 0 dBm | Into the breakout's REFCLK input. Split it (a resistive or Wilkinson splitter) so the scope sees the same clock on channel 3 |
| Agilent 54855A (6 GHz, 20 GSa/s on two channels) | Channels 1 and 2 at 20 GSa/s for the two lanes. Channel 3 for the reference needs four-channel mode (10 GSa/s), or a second acquisition |
| Four matched SMA cables and SMA-to-scope adapters | The 54855A's precision 50 ohm inputs take Agilent's SMA adapters. Two cables carry the lanes' P legs; terminate each N leg in 50 ohm at the breakout. The cable-swap step below cancels the cables' and channels' skew |
| A way to warm the Brain-1 | A small cardboard or foam box with a hair dryer or a 10 W resistor, or the board's own fan off and the fabric loaded. A thermocouple on the Zynq lid is a cross-check |
| The gateware | `gateware/bitstreams/dctx_3g75.bit` (rebuilt 2026-12-01 by FG2) sends the raw pattern on both lanes. `dctx.py` loads patterns; `dctx.py pps` checks the word alignment |

## Controlling the scope

- **GPIB through a GPiBridge works with no new code.** The 54855A has a GPIB port, and the GPiBridge is a
  Prologix-compatible USB controller (PyVISA through pyvisa-py's `PRLGX-ASRL…::INTFC`, or plain "++" commands on the
  serial port). This test reads back measurement numbers, not waveforms, so GPIB's speed is ample. The scope's default
  GPIB address is 7 (Utilities → Remote Setup).
- **LAN (VXI-11) is likely but unproven here.** The 54855A runs Windows XP. Linux VXI-11 libraries were written for the
  Infiniium 548xx scopes of that era ([vxi11 for Linux](https://optics.eee.nottingham.ac.uk/vxi11/),
  [agilent_scope](https://optics.eee.nottingham.ac.uk/agilent_scope/)), and newer Infiniiums take VXI-11, sockets
  (5025) or HiSLIP ([Keysight](https://helpfiles.keysight.com/csg/d9300a/Help/Infiniium-PG/Content/Topics/SCPI_Introduction/bb_gpib_lan.htm)).
  Try `python3 -c "import vxi11; print(vxi11.Instrument('<scope IP>').ask('*IDN?'))"` first. If it doesn't answer, use
  GPIB.
- **The commands are the Infiniium set** (the 54800-series programming guide):
  - set-up: `:ACQuire:MODE RTIMe`, `:ACQuire:AVERage ON`, `:ACQuire:COUNt 64`;
  - edge selection: `:MEASure:DELTatime:DEFine RISing,1,MIDDle,RISing,1,MIDDle`;
  - the reading: `:MEASure:DELTatime? CHANnel1,CHANnel2`;
  - temperature is read from the Zynq, not the scope.

## The pattern

Both lanes send the same framed pattern:
- a long run of ones (32 bits) and zeros (32 bits), so each edge is clean and the scope triggers once per frame;
- one unique marker per frame, so the integer-bit offset between the lanes is unambiguous (DS187 allows up to 500 ps,
  about two bits at 3.75 Gb/s).

The scope triggers on lane 0's marker edge. It measures the time from lane 0's marker edge to lane 1's at the 50 %
level, averaged over 64 acquisitions. The fractional part of that time against 266.67 ps is the skew the flip-flops see;
the integer part is the word alignment.

## Procedure

1. **De-skew the set-up.**
   - Measure the delta time with cable A on channel 1 and cable B on channel 2. Swap the cables at the breakout (A to
     lane 1, B to lane 0), keeping the channels, and measure again.
   - The lanes' true skew is half the difference of the two readings. Half their sum is the set-up's own skew, removed
     from every later reading. Repeat until the two agree within 1 ps.
2. **The skew at room temperature:** 20 readings, logged with the Zynq's die temperature from its XADC (in Linux,
   `/sys/bus/iio/devices/iio:device0/in_temp0_raw`, then offset and scale).
3. **Over resets:** 20 GTP resets (`dctx.py` reset, or reload the bitstream). After each, re-check the word alignment
   with `dctx.py pps` and record the skew. Then 5 power cycles. BRINGUP 1.1 passes at 10 ps peak to peak or less.
4. **Against temperature:** warm the board slowly so the die goes from room temperature to about 85 °C over 30-60
   minutes, then let it cool.
   - Log the skew, and each lane's edge against the reference on channel 3, every 10 s, with the die temperature.
   - The lane-to-lane slope and each lane's own slope (ps/°C) are the results. BRINGUP 1.2 allows the eye's centre 23 ps
     over a flight's range (about 0.4 ps/°C over 60 °C).
   - Warming and cooling should give the same slope; a difference means the die reading lags.
5. **The second Brain-1:** repeat 1-4. The two boards' skews and slopes, with their spread, are the numbers the pod's
   calibration and the RC3 lane match (5 ps) are judged against.

## Recording

One CSV a run, under `build/bench/lane_skew/<board serial>_<date>.csv`, with these columns:
- time;
- die temperature;
- thermocouple (if fitted);
- delta time, with its scope statistics;
- lane 0 against the reference, and lane 1 against the reference;
- reset count and power-cycle count;
- the set-up skew in use.

A short `analyse.py` fits the slopes and prints the BRINGUP 1.1 and 1.2 verdicts. FG2 can add the logger to `dctx.py`
when it is next working on the bench tools.

## What the results change

- **The skew isn't stable over resets** (more than 10 ps peak to peak): the gateware's per-lane trim through the GTP's
  TX phase interpolator becomes a requirement ([gateware](../gateware/README.md) 9, item 2).
- **The slope is above about 0.4 ps/°C:** the in-flight dither (BRINGUP 10.4) is required, not optional.
- **The measured skew is large and stable:** the RC3 board can absorb part of it in the lane match (its trombones),
  aiming the shared window at the measured value rather than at zero.

## If the skew is not near zero (2026-12-24)

RC3's board is matched to 0.3 ps (2.7 ps at worst). Within +-73 ps the typical eyes still share a window of 30 ps, and within +-18 ps
the worst-case eyes do (BRINGUP 1.1). Beyond that the board is not wasted: one lane alone always has its full window, and the transceiver's
own transmit phase can move one lane against the other (a patch of the generated core: not written). So no result of this test changes
RC3's copper; a constant skew found on both Brain-1s would be a reason to aim a later board at it.

**The pod's own lane match** needs the pod, not this test: with the pod on a measured Brain-1, step 5.4's two single-lane windows
(`eye_search.py --csv`) give the difference of the lanes' centres, and this test's skew is taken off.
