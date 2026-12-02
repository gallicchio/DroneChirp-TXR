"""Round seven (2026-11-25, docs/TELEMETRY.md, the pod's P column): telemetry and test access.

This module used to draw them, each in a free column of its sheet and joined by net name.  Since the redraw of
2026-12-01 (docs/SCHEMATIC_STYLE.md) each item is drawn by wire where it taps, in its own sheet's module, and nothing
is drawn here: gen/sch_signal.py (ref_mon, the Vtune follower, the level monitors, the MMCX jacks), gen/sch_control.py
(the slow ADC, the sensors, TRIG OUT, the TELEM port, the test pads), gen/sch_gnss.py (the samplers' test jacks, the
ZED-F9P links).  The list below is kept as the index of what round seven added.

On the signal sheet:
  1. the reference, counted: the LTC6957-1's OUT2 (turned on: SD2 low), LVPECL with 150 ohm pull-downs at the
     squarer, into an SN65LVDS2 at VIO (100 ohm across its inputs), LVCMOS out to SYZYGY S4 as S_REF_MON;
  2. the LMX2572's Vtune through 100 k into a TLV9061 follower: VTUNE_MON to the slow ADC;
  4. two ADL5904 level monitors, as the output channels' (220 ohm / 49.9 ohm tap, 10 nF in, DECL, CRMS, VIN-):
     the reference at the squarer's input (a 330 ohm pick-off after the 6 dB pad: about -14 dB at the pad's
     output, -24 to -4 dBm for a -4 to +16 dBm source), and the bit clock at the fanout's Q2+ (470 ohm: about -18 dBm
     from LVPECL's 0.8 Vpp);
  9. MMCX test points, each behind a 1 k pick-off (into the scope's 50 ohm, -26.4 dB; 0.21 dB on the line: 470 ohm had
     cost 0.41 dB, the ECP5 board's correction of 2026-11-25):
     the squarer's OUT1+, the fanout's Q0+, each channel's balun output (before the rows) and its attenuator's input
     (after the rows and the stubs, at the detector tap); and the LMK1D1204's spare OUT2 (it had 100 ohm across it),
     each leg AC-coupled, + to the jack, - into 49.9 ohm.
On the control sheet:
  3. an ADS7128 8-channel 12-bit ADC on the sensors' bus at 0x10 (ADDR open): AIN0 Vtune, AIN1 the reference's
     level, AIN2 the bit clock's, AIN3 and AIN4 spares on test pads, AIN5-AIN7 open;
  5. two TMP1075s at 0x50 and 0x51 (A2 low, A1 to SDA, A0 to SDA / SCL: clear of the TMP117s' 0x48-0x4B and the
     first four TMP1075s' 0x4C-0x4F): the clock section and the 5 V entry;
  6. a BME688 (the BME280's stocked equivalent, the BME680's pins) at 0x76;
  7. an LSM6DSO 6-axis IMU at 0x6A;
  8. TRIG OUT: SYZYGY S5 (10 k down) through a 74LVC1G17 on +3V3 and 68 ohm to an MMCX (short-proof);
  test pads: the slow ADC's spares, the sensors' I2C, SPI, PPS and every rail.
On the GNSS sheet: each sampler's D input, a 1 k pick-off to an MMCX.
"""
