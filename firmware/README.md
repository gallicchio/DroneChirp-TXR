# DroneChirp-TXR pMCU firmware (STM32G071CBU6)

Bare-metal C for the pod's microcontroller: the SYZYGY DNA slave, the pod's registers, the LMX2572 PLL, the two
PE43711 attenuators, the two four-way band selects, four TMP117s and four heater loops, ADC telemetry and the rail and temperature telemetry chips (two INA3221s,
four TMP1075s), ALERT_N, PPS counting
and the watchdog.
The contract it implements is [`docs/INTERFACES.md`](../docs/INTERFACES.md) (pins 3.3, protocol and registers
3.1-3.2, clocks 2). Nothing here has run on hardware yet. Every test below runs on the PC against models.

## Building

```
make              # RC3's build/firmware.elf, .bin, .hex, and the size (RC3, the board to order, is the default)
make POD_RC=2     # RC2.1's, in build_rc21/
make test         # every test (about 7 min; the emulated chip alone: make emu, 1 min)
make gen          # regenerate src/gen/ and test/gen/ (needs python3, numpy, scipy; see below)
make check-gen    # fail if a committed generated file is stale
make flash        # SWD, see below
```

The Makefile names `/usr/bin/arm-none-eabi-gcc` (GCC 14) itself (`CROSS ?= /usr/bin/arm-none-eabi-`), because the
Xilinx toolchain comes first on the PATH. Current size: **24.7 KB of 126 KB flash, 1.2 KB of 36 KB RAM**. The last
flash page (2 KB at 0x0801F800) holds the per-board calibration.

The build needs no Python: the generated headers are committed. `make gen` remakes them:

| Script | Makes | From |
|---|---|---|
| `tools/lmx2572_regs.py` | `src/gen/lmx2572_regs.h`, `test/gen/lmx2572_vectors.json`, `test/gen/lmx2572_delay_table.h` | the LMX2572 register map, field by field, with a table and page for each register (SNAS740B Tables 8-133). It checks itself against the summary map's POR column for all 126 registers, and checks the loop against `sim/pll_loop.py` |
| `tools/make_dna.py` | `src/gen/dna_image.h` | `tools/pod_dna_rc3.json` (RC3) and `tools/pod_dna.json` (RC2.1), each run through Opal Kelly's own `syzygy-tools.py` (unmodified; a stub stands in for its unused `intelhex` import), then checked against an independent model of DNA spec Table 4 |
| `tools/heater_design.py` | `src/gen/heater_params.h`, `test/gen/thermal_model.h` | `sim/thermal_layout.py`'s model (`sim/thermal.py`'s plate) of the chosen four-group layout, `build/thermal_layout_4g.json`, checked against that file's per-case group powers |
| `tools/band_table.py` | `test/gen/band_table.h` (the simulator's band-switch model) | `gen/bank.py`, the schematic's filter-bank table (CHANNELS, CODE, PULL, BAND_CODE), checked against the PE42540's pin table (Table 7) and truth table (Table 5), the second switch's wiring (V1 inverted, V2 direct) and the pulls' rows (A: C, B: D). `make test` fails if the header is stale |

`vendor/` holds ST's CMSIS device headers and ARM's CMSIS core headers, with their licences (`vendor/README.md`).
The startup code, the linker script and the clock set-up (HSI16, 16 MHz, no PLL) are this project's own, in
`src/target/`.

## Flashing

### SWD (Tag-Connect TC2030)

Use an ST-LINK (V2 or V3) with a TC2030-CTX-NL cable on the pod's TC2030 footprint. That gives SWDIO (PA13),
SWCLK (PA14), NRST, 3.3 V sense and GND. The pod needs its own power, either on the Brain-1 or from a bench 3.3 V
on +3V3. Then:

```
make flash                                            # openocd: program, verify, reset
st-flash --reset write build/firmware.bin 0x08000000  # or with stlink-tools
```

The watchdog (500 ms) is frozen while a debugger halts the core (DBG_APB_FZ1).

### Over the SYZYGY bus, from the Brain-1's Linux

The STM32G071's system bootloader uses I2C only on PB6/PB7 (I2C1) or PB10/PB11 (I2C2) (DS12232 section 3.5;
ST AN2606). So the schematic puts the SYZYGY bus on **PB6/PB7 (pins 45/46, I2C1 AF6)**, with PLL_SYSREFREQ on PB8
(47) and REFBUF_SEL on PB9 (48); the first draft of INTERFACES.md had those pairs swapped, and only this layout is
built. Flashing from the Brain-1:

1. `i2cset -y 1 0x31 0x40 0x1E 0x07 0xB0 i` writes BOOT_KEY = 0xB007 to sub-address 0x401E (a proposed register,
   below). The pod makes its outputs safe (muted, REFCLK off, PLL off, heaters off) and resets into the bootloader.
   The DNA address 0x31 then disappears from the bus.
2. Probe the bootloader with `i2cdetect -y -r 1`. It should answer at 7-bit 0x51: AN2606 Rev 71, Table 108
   (STM32G07xxx/08xxx) gives the I2C1 and I2C2 target address as 0b1010001x (read 2026-12-01; the note's text is in
   datasheets/txt/an2606_rev71_stm32_bootloader.txt). An earlier version of this step quoted 0x56 from a forum post.
3. `stm32flash -a 0x51 -w firmware.bin -v -g 0x0 /dev/i2c-1`, using the bus that `syzygy_smartvio.sh` uses.

A blank chip starts the bootloader on its own (the G0's empty-flash check), so a new board could be flashed this way
with no SWD at all. **Do not do that on RC2.1** (2026-12-01): the same table puts the bootloader's USART1 on PA9 (TX,
alternate push-pull, pull-up) and PA10 (RX, pull-up), which are HEAT2_SET and HEAT3_SET, so a blank or bootloading pMCU
turns heater loops 2 and 3 full on, and a new board's TMP117s have no 85 C limit yet. Flash a new board over SWD
(J403) with 3.3 V alone and 5 V absent (docs/BRINGUP.md, docs/INTERFACES.md 3.5). Once the firmware has run once, an
update through the bootloader is covered by the TMP117 cut-off, cover on or off. On RC3 the heater arm line
(HEAT_ARM, PB9, 1 k to ground) holds THERM_N, every heater gate and both heater-feed switches off while the pMCU is
blank, in reset or in its bootloader (docs/review/DECISIONS.md, "The pod's RC3" item 1), so this hazard is RC2.1's.
Things to check on the bench first:

- that nothing else on `/dev/i2c-1` sits at 0x51 or 0x56;
- the bootloader's other I2C, I2C2 on PB10/PB11, sees BAND_B_V1 (100 k down) and THERM_N there. Both are inputs
  to it, and it only drives SDA once addressed at its own address, so this should be harmless: BAND_B_V1 stays at
  its pull-down (the other three band lines, PB12, PC15 and PC7, are not bootloader pins and float to their pulls,
  so channel A sits on row C and B on row D), FF_EN_A/B are held low by their pull-downs, and if it ever pulled
  THERM_N low, that would only cut the heaters. With SCL (PB10) held low no START can occur on that bus (a START
  needs SCL high). To check: whether the bootloader enables an internal pull-up on PB10, which against the 100 k
  could lift BAND_B_V1 and rest channel B on row B while in the bootloader (muted all the same);
- the bootloader also listens on USART2 (PA2/PA3), which here carry the ADL5904s' outputs. Users report the G0
  bootloader stalling when PA3 is held low, so check this with the detectors connected.

`hw_enter_bootloader()` sets a flag in `.noinit` RAM and resets. The reset handler sees the flag before setting
anything up and jumps to system memory. Going through a reset matters because the IWDG cannot be stopped once
started.

## What it does

From power-up, with no host (`src/app.c`):

- **Safe from the first instruction.** FF_EN_A/B are low (outputs muted). IN_SEL (REFBUF_SEL) is high-impedance:
  an analog-mode pin, so the LMK1D1204's outputs are static and REFCLK/P2C_CLK are off. ALERT_N is released and the
  heaters are at zero. PLL_CE stays low, and the SPI pins are parked low, until U410 (an INA3221 on the sensors'
  bus) reads +3V3_PLL within 3.135-3.465 V. The LMX2572's logic inputs may not exceed VCC + 0.3 V. +3V3_PLL and
  +3V3_RF are TPS7A9401s fed from +5V with EN_UV tied to IN and a ~100 ms soft start (3.3 V × 4.7 µF / 150 µA on
  NR/SS). Only a U410 reading taken `MON_INA_FRESH_MS` (120 ms, past one 106 ms average) after +5V came into range
  counts, so neither a reading from before a dropout nor an average spanning it vouches for a rail still ramping.
  The first +5V ADC scan out of range (every 5 ms) parks the PLL at once; a U410 reading out of range parks it
  within one telemetry cycle (250 ms). If U410 does not answer, +5V in range for 250 ms (`LDO_SETTLE_MS`) stands
  for both rails.
- **SYZYGY address.** R_GA is read on PA0, ratiometric to +3V3. Readings within 75 mV of a DNA Table 1 entry count,
  and three ADC scans must agree before I2C1 answers at that address.
- **PLL.** Raise CE, wait (data sheet 7.5.1.1), write R0 with RESET = 1, then R125 … R1, R0. MUXout is lock detect.
  SysRefReq rises 2 ms after lock, which starts the continuous 117.1875 MHz SYSREF. The PLL is programmed for
  REF_HZ, **125 MHz by default: the drone's LBE-1421** (the owner, 2026-12-01; `REF_HZ_DEFAULT` in config.h). If it
  does not lock in 100 ms, autodetect tries 10 MHz (a lab reference), then 125 MHz again (`PLL_AUTO_REFS`), so it
  finds either by itself: with one plan's input on the other's plan the VCO would sit at 300 MHz or 46.9 GHz, so a
  wrong plan cannot lock. 25, 50 and 100 MHz are not tried: a host writes REF_HZ, or stores the reference as
  `CAL_REF_MHZ` (CAL+0x2A, in MHz), which the firmware tries first at power-up (autodetect still runs). A 100 MHz lab
  reference needs it (on the 125 MHz plan its VCO would sit at 3.0 GHz, below the 3.2 GHz core), and a stored
  100 MHz must be cleared before flight: the 100 MHz plan would lock a 125 MHz input at 4.6875 GHz. A plan that has
  locked before gets 5 retries before the search moves on. A host write to REF_HZ fixes the plan. After a lock loss
  the firmware waits 200 ms for relock, then re-programs.
- **LTC6957-1 input filter.** REF_FILTA on PC6 (rev B's squarer is the LVPECL -1; the filter pins are rev A's):
  low for references of 100 MHz and up, otherwise high (its pull-up's state). FILTB is strapped high on the board
  (PC7 is now BAND_B_V2), so the filter is 50 MHz (H/H) or 160 MHz (FILTB/FILTA H/L); REF_FILT bit 1 always reads 1
  and a written bit 1 is ignored. RC3 has the LTC6957-1 DNP (REF IN reaches OSCin through bypass links), so FILTA
  drives nothing there; the rule stays for a board that fits it.
- **Attenuators.** Both are set from ATTEN_A/B (31.75 dB at power-up) whenever +3V3_RF comes (back) up, by the same
  rule from U410's channel 2 (or, without U410, +5V in range for 250 ms), and again on every write.
- **Telemetry** (`src/monitor.c`, sharing the sensors' I2C bus with the TMP117s through `src/sensbus.c`: one
  transaction at a time, the bus free between any two of the telemetry's). Every 250 ms, after the TMP117s' boot
  check and 30 ms for the TMP1075s' first conversion:
  - **INA3221 U410 (0x40):** +3V3_PLL, +3V3_RF, +2V5_CML, each through 50 mΩ.
  - **INA3221 U411 (0x41):** the 5 V input (20 mΩ, heaters included), the 3.3 V input (50 mΩ), and (rev B)
    +2V8_GNSS, the GNSS LNAs' LP5907, through its own 50 mΩ (R901 on the GNSS sheet).
  - **TMP1075 U510-U513 (0x4C-0x4F):** four temperatures for monitoring.

  Each INA3221 is identified by its Manufacturer and Die IDs (5449h, 3220h), configured to 7527h (16 averages,
  1.1 ms conversions, continuous: a new average every 106 ms) and checked each cycle; each TMP1075 by its Device ID
  (7500h), on its power-up configuration. A NAK, a wrong ID or an implausible temperature fails that chip's cycle;
  three in a row mark it failed (FAULTS[10-15], STATUS[14], the alert latch; its readings then read 8000h), and
  eight good ones clear it. A chip's readings change only when its whole cycle succeeded.
  - RAIL[0..5] take the INA readings (falling back to the ADC for +5V, +2V5_CML and +3V3).
  - RAIL_MA, GNSS_MV, GNSS_MA, POWER_IN_MW (5 V and 3.3 V inputs, V × I) and TEMP_X hold the rest (registers
    below).
  - **Limits**, two cycles in a row either way: the five rails ±5 % (+2V5_CML 2.375-2.625 V, the 3.3 V rails
    3.135-3.465 V, the 5 V input 4.5-5.5 V), into STATUS[6] beside the ADC's 5 ms check.
  - **+2V8_GNSS** outside 2.7-2.9 V while it carries more than 5 mA (the LNAs on, or a fault): STATUS[15]. The
    carrier switches it with S_GNSS_EN (S7 on RC3, S3 on RC2.1), which the pMCU cannot see, so 0 V at 0 mA is
    "off" and no fault. Both go to the alert latch. Rev A's -3V3 check is gone with its rail; STATUS[13] is reserved
    and reads 0.
- **Round seven's sensors** (`src/sensors.c`, the same file as DroneChirp-ECP5's; `src/sensors_config.h` the map;
  CHANGES-telemetry.md): every second the slow ADC's (U412, an ADS7128) AIN0-4 (Vtune, DET_REF and DET_CLK in dBm, two spares), the
  TMP1075s U514/U515 at 0x50/0x51 and the BME688 at 0x76 (forced mode, gas heater off); every 20 ms the LSM6DSO's
  acceleration for a vibration RMS over the last second, and once a second its rate and temperature. Served read-only
  at sub-addresses 0x4200-0x425F. Vtune outside 0.4-2.8 V or a detector outside -30..+15 dBm sets STATUS[13], the
  latch and ALERT_N (CONTROL[11], default on); a missing chip STATUS[14].
- **Band select.** Rev B: each channel has four filter rows between two pSemi PE42540 SP4T switches
  (`gen/bank.py`, drawn by `gen/sch_bands.py`): row A 10-350 MHz, row B 200-1100 MHz, row C 900-1875 MHz and row D
  200-1875 MHz, C and D with GNSS L1 stopped in hardware. The pMCU drives the first switch's V1 and V2; the second
  takes V1 inverted (one 74LVC2G14 gate) and V2 itself. The lines are BAND_A_V1 (PB12), BAND_A_V2 (PC15, a 3 mA
  RTC-domain pin, driving CMOS inputs only), BAND_B_V1 (PB10) and BAND_B_V2 (PC7). The two channels are mirror
  images on the board, so their rows sit on different throws: channel B's levels are channel A's with V1 inverted
  (`gen/bank.py` BAND_CODE). Channel A's lines are pulled up 100 k (row C), channel B's down 100 k (row D). The
  BAND register (0x5A) holds a 2-bit row per channel, A in [1:0] and B in [3:2]; power-on 0x000E (A row C, B row D):

  | Code | Row | Channel A V1, V2 (first / second switch) | Channel B V1, V2 (first / second switch) |
  |---|---|---|---|
  | 0 | A, 10-350 MHz | L, L (RF1 / RF2) | H, L (RF2 / RF1) |
  | 1 | B, 200-1100 MHz | L, H (RF3 / RF4) | H, H (RF4 / RF3) |
  | 2 | C, 900-1875 MHz, GNSS L1 stopped | H, H (RF4 / RF3) | L, H (RF3 / RF4) |
  | 3 | D, 200-1875 MHz, GNSS L1 stopped | H, L (RF2 / RF1) | L, L (RF1 / RF2) |

  `hw_init()` sets each channel's lines to its pulls' level (A's high, B's low) before making them outputs, so
  nothing moves, and `app_init()` drives the same rows again with FF_EN_A/B low. The PE42540s' VDD and control lines
  share +3V3, the pMCU's own rail; VSS_EXT is grounded (the switch's own negative generator: no -3.3 V rail). BAND
  is applied in the main loop (`band_apply()`, `src/app.c`), for each channel whose row changed:
  1. FF_EN_x low (the NB7V52M held in reset through the 74LVC1G08: no RF);
  2. V1, then V2. When both move, V2 follows by `BAND_EDGE_GAP_US` = 40 us: with its internal negative generator
     the PE42540 switches at 25 kHz at most (Table 3, note 1). Meanwhile the switch sits on a third throw; the mute
     covers that;
  3. wait `BAND_SETTLE_US` = 100 us (`hw_delay_us()`, on SysTick). The PE42540 settles to 0.05 dB of final in
     18 us at most after a rising control edge, 45 us after a falling one (14 and 15 us typical);
  4. FF_EN_x back to the level it had; the output gate below then runs as usual.

  The wait happens even if the channel was already muted, because the gate can open on the next pass. Channels
  that change in one write are muted together, wait once and come back together; an unchanged channel is not
  touched. A change mutes a channel for 100-140 us. BAND_DRIVEN (0x5C, read-only, BAND's layout) reports the rows
  the lines now select. The firmware has no detector-based level alarm (DET_A/B are telemetry only); the CAL block
  holds one detector intercept and slope per channel, not per row. The ADL5904 is specified from 10 MHz, so row A's
  readings are inside its specification (rev A's LTC5582 started at 40 MHz).
- **Detectors (rev B: ADL5904).** DET_A/B (0x30, 0x32) = VRMS / slope + intercept, the level at the detector's
  input in 0.01 dBm, with CAL's per-board slope and intercept (defaults 36.5 mV/dB and -35.2 dBm, its Table 1 at
  10 MHz). Specified over -30 to +15 dBm (VRMS 0.19-1.83 V). The tap (220 Ω into 49.9 Ω || the ADL5904) couples
  14.6 dB, so the nominal output reads about -18 dBm and the line is about DET + 14.6 dB. Over 10-1900 MHz the
  data sheet's slope and intercept stay within about 0.3 dB of the 10 MHz pair at -18 dBm.
- **The GNSS timing receiver is not the pMCU's.** Its LNAs, samplers and RX muxes follow S_RX_SEL (S9 on RC3)
  and S_GNSS_EN (S7) from the Brain-1's gateware; neither reaches a pMCU pin. The pMCU only reports the LNAs' rail
  (+2V8_GNSS: GNSS_MV, GNSS_MA, STATUS[15]).
- **The hardware heater cut-off.** The four TMP117 ALERT pins are wire-ORed onto THERM_N (PB11, active low), and a
  74LVC1G08 gates each heater PWM with it. At boot, before reading temperatures, the firmware makes sure each
  sensor's EEPROM holds what that needs (`src/tmp117.c`, data sheet 7.5.1.2 and Figure 7-7):
  1. A general-call reset makes every sensor reload its registers from EEPROM.
  2. It reads Configuration, THigh and TLow and compares them with continuous conversion, therm mode (T/nA = 1),
     ALERT active low (POL = 0), CONV 010 / AVG 01, THigh 85.00 °C and TLow 80.00 °C.
  3. For a sensor that differs it sets EUN, writes only the wrong registers, waits 7 ms and polls EEPROM_Busy
     after each.
  4. A second general-call reset locks the EEPROM and reloads, and a read-back verifies.

  The outcome per sensor is in the proposed TMP117_EEPROM register (0x58). A sensor already right is never
  written. So the cut-off works with the pMCU crashed, in reset or in the bootloader. While THERM_N is low the
  firmware sets STATUS[12], pulls ALERT_N (not maskable) and holds its own loops off, so their integrators do not
  wind up against a heater that is not heating and no false heater fault appears.
- **Heaters.** The four loops start (CONTROL[1] defaults to 1). The TMP117s are read every 250 ms.
- **VIO.** VIO is watched on every ADC scan (about every 5 ms). After 100 ms continuously inside the DNA's range
  (3.30 V only, widened by the SYZYGY spec's ±5 % and 1 % for measurement: 3.102-3.498 V; the Brain-1's TPS65400
  makes 3.296 V), IN_SEL is driven low (IN0) once the PLL has locked. On the second out-of-range scan, IN_SEL
  goes back to high-impedance and the outputs mute.
- **Output gate.** FF_EN_A/B is high when CONTROL[0] (the host's request) is set, VIO is good, the PLL is locked,
  there is no over-temperature, and warm-up is over. The flip-flops run on AND(TX_EN, FF_EN). STATUS[4] reports
  both halves.
- **LEDs.**
  - LED_LOCK: on when locked, blinks while it tries.
  - LED_HEAT: on at the set point; slow blink while warming or off it; fast blink on over-temperature, THERM_N
    low, or a sensor or heater fault; off with the heaters disabled.
  - The TX LED is no longer the pMCU's: TX_EN_3V3 drives it through its 1 k, so it shows the FPGA's TX_EN
    directly (not the pMCU's half of the gate). PC15, which drove it, is BAND_A_V2.
- **ALERT_N** (PA6, open drain; it was PA11, now HEAT4_SET) goes low, only while VIO is good, when the latch holds an enabled event:
  - lock loss, if CONTROL[8] is set;
  - zone excursion, if CONTROL[9] is set;
  - always: over-temperature, a rail out of range, a sensor fault, a heater fault, THERM_N low, a telemetry chip
    missing or failed, +2V8_GNSS bad with the LNAs drawing current.

  The latch is the proposed ALERT_LATCH register, cleared by writing 1s to it.
- **Watchdog.** IWDG at 500 ms. The longest main-loop pass is the PLL's SPI burst (120 words at 8 MHz, about
  0.4 ms).

### The I2C slave never waits

`src/szg_i2c_isr.c` handles each STM32 I2C1 event (ADDR, RXNE, TXIS, NACKF, STOPF, errors) in a few instructions.
It uses NOSTRETCH = 0 and SBC = 0, so the hardware ACKs every byte. The protocol (`src/szg_slave.c`) follows Opal
Kelly's AVR reference:

- two sub-address bytes, high first;
- the pointer survives a STOP;
- reads may be any length.

The STM32 slave transmitter fetches one byte ahead (RM0444's diagram: "data4 (not sent)"). At the end of a read the
handler sees that byte still in TXDR, steps the pointer back and flushes it, so consecutive reads do not skip a
byte. A read's first 32 bytes are copied when it starts, so a multi-byte register is never torn. Host writes are
staged and committed at the STOP, still in the interrupt, as a few stores plus an event flag. The slow work (SPI,
flash) happens in the main loop. The one exception is saving CAL to flash: the page erase stalls the CPU about
22 ms and stretches SCL for that long. It happens only when the host asks (CONTROL[15]).

Bytes written outside the pod's registers, or rejected by a range check, are ACKed and dropped, and counted in
BAD_WRITES. The DNA spec (2.3) would allow a NAK. ACKing keeps the STM32 out of byte-control mode, and keeps
`smartvio-brain`'s 2000-retry loop off the bus.

### The DNA

`tools/pod_dna_rc3.json` (RC3) and `tools/pod_dna.json` (RC2.1) specify, and `src/gen/dna_image.h` holds both images,
picked by config.h's POD_RC3:

- manufacturer "Gallicchio Lab", product and model "DroneChirp-TXR", version "B" (rev B hardware);
- loads: 5 V 1850 mA on both; 3.3 V 1600 mA on RC3 (it draws 1.45 A at full heat, group 1's heater on 3.3 V; 1.6 A is
  the design bound the firmware's cap on group 1 holds: docs/review/DECISIONS.md, "Six questions from the consistency
  audit") and 750 mA on RC2.1 (0.72 A); VIO 25 mA. make_dna.py refuses a load under sim/budget.py's draw for its board
  (build/budget.json: "power" RC3, "power_rc21" RC2.1) and writes those draws into the header as DNA_BUDGET_5V_MA and
  DNA_BUDGET_3V3_MA, which test_dna.c checks against the image (the consistency audit, 2026-12-09);
- one VIO range, 3.30 V only (min 330, max 330): the gateware uses LVCMOS33 on the S lines. SmartVIO therefore
  sets VIO2 to 3.30 V;
- IS_LVDS = IS_DOUBLEWIDE = IS_TXR4 = 0, required DNA version 0.0.

The serial is the STM32's 96-bit UID as 24 hex digits, most significant word first. The serial is the last string
and lies outside the header CRC (DNA spec 3.2.3). Its length is in the header, but its text is not, so the
firmware fills it in at run time and the generated header stays valid. Sub-addresses 0x0000-0x0005 read
firmware 0.1, DNA 1.1, and a DNA size of 1024 bytes (as the AVR reference reports). Past the image, the region reads
0xFF.

## The LMX2572 frequency plan, and what the data sheet does not settle

Three of the requested constraints conflict for two of the references:

- SYSREF needs SYNC mode (7.3.14);
- in SYNC mode, N = N'/2 (section 8.1.8, Table 137);
- N must be an integer.

At fPD 10 MHz N' = 375, and at fPD 50 MHz N' = 75, so N would be 187.5 or 37.5: fractional-N, with a MASH spur at
fPD/2. The plans therefore keep N an integer and change fPD:

| Reference | fPD | N' | PLL_N | CPG (Table 2) | Loop (`sim/pll_loop.py`, fitted filter; computed) |
|---|---|---|---|---|---|
| 10 MHz (lab) | **5 MHz** (R = 2) | 750 | 375 | 15 = 6.875 mA, the maximum | 11.2 kHz, 43.9° margin, 370 fs rms |
| 25 MHz (lab) | 25 MHz | 150 | 75 | 15 | 41.7 kHz, 65.4°, 172 fs |
| 50 MHz (lab) | **25 MHz** (R = 2) | 150 | 75 | 15 | 41.7 kHz, 65.4°, 172 fs |
| 100 MHz (lab) | **25 MHz** (R = 4) | 150 | 75 | 15 | 41.7 kHz, 65.4°, 172 fs |
| **125 MHz, the default** (the drone's LBE-1421) | **62.5 MHz** (R = 2) | 60 | 30 | 13 = 5.625 mA | 80.3 kHz, 63.1°, 156 fs |

**The loop's numbers were wrong until 2026-12-24.** `sim/pll_loop.py` took the loop's gain 2 pi too high (the detector gives
Icp / 2 pi a radian). A reviewer found it. The pump had been set by that model, so the firmware until then would have run the
flight's loop at 21 kHz and 231 fs where this table said 115 kHz and 161 fs, and a 10 MHz reference at 11 kHz where it said 56.
Only the pump's code changes, no part. The script now computes two worked examples of TI's data sheets at every run (LMX2492 and
LMX2491: 377 and 372 kHz, where TI states 380) and fails if they do not come out. No board has run this loop.

**125 MHz, the flight reference** (the owner, 2026-12-01; sim/PATH_MODEL.md 11.17.9). fPD 62.5 MHz is inside the
integer channel's 250 MHz (Table 1), and N = 30 is above Table 3's minimum. The PLL's in-band floor,
-232 + 20 log N' + 10 log fPD, is -118.5 dBc/Hz at 3.75 GHz, against -107.5 for the 10 MHz plan (fPD 5 MHz): 11 dB
lower. Codes 12 to 14 give the same jitter within 1 fs; 13 is the middle one. Over the VCO core's whole spread of gain (35 to
54 MHz/V) the margin stays above 59°. The jitter column is the model's: it scales the LBE-1421's measured 10 MHz phase noise to the
carrier; the LBE-1421's own noise at 125 MHz is not measured. The plan is last in `PLANS` so the other plans keep their indices.

**10 MHz at fPD 5 MHz.** The pump is at its maximum and the loop is still narrow: 11 kHz with 44° (42° at the worst VCO gain). It
is stable, and it is for the laboratory only. The alternative, fPD 10 MHz with fractional N = 187.5, would double the loop's gain at
the price of a fractional spur at 5 MHz. With R110 = 470 ohm in place of 150 the 10 MHz loop would have 25 kHz, 69° and 223 fs, and
the flight's 73 kHz, 53° and 164 fs at its own best pump: worse where it counts, so R110 stays.

**CPG.** Each plan names its code in `PLANS`, with the reason beside it. Table 2 is not linear in the code: 15 is 6.875 mA, not 9.375.
`test/test_lmx2572_words.py` checks each code against a sum by hand (Icp x R2 x KVCO / N').

Not determined from the data sheet text (also printed by `test/test_lmx2572_words.py`):

1. **SYSREF_DIV's encoding.** Table 141 gives the divisions as 4, 6, …, 4098 and R72 has an 11-bit field, but
   Table 80 does not say how codes map to divisions. Used: code 0 for ÷4, which is what the LMX2594 data sheet
   (`datasheets/lmx2594.pdf`, same block and range) states: "0: Divide by 4, 1: Divide by 6, … 2047: Divide by
   4098". To verify on the board: RFoutB = 117.1875 MHz.
2. **Table 140's elided rows.** Taken as the straight line between the listed rows: two neighbouring counters, sum
   63. Every listed row fits, and the LMX2594's R73 text says "two of these must be zero and the other two values
   must sum to 63".
3. **Delay changes while running.** Whether a JESD_DAC change takes effect without a new SysRefReq edge. The
   firmware writes R74 then R73 and does not touch SysRefReq. Verify with the eye search.
4. **OUTA_PWR / OUTB_PWR.** Left at their reset value of 34, to set on the bench.
5. **LDO_DLY.** Left at reset. Table 144 applies only to wake-up from POWERDOWN, which the firmware does not use.

Other choices:

- PFD_DLY_SEL = 0 (Table 3, integer mode, fVCO < 4 GHz).
- FCAL_HPFD/LPFD_ADJ set per fPD (Table 8).
- VCO2 partial-assist start values: equations 5-6 and Table 136.
- OSCin differential (IPBUF_TYPE = 0) with its internal 50 Ω off (IPBUF_TERM = 0, R5 = 0x20C8). Rev B's LTC6957-1
  drives LVPECL into OSCin through 100 nF on each leg, with 150 Ω pull-downs at the squarer and the external 100 Ω
  across OSCinP/OSCinM (`gen/sch_signal.py` `pll()`; R108 in `hardware/checks/netlist.net`). The internal 50 Ω on
  each pin (Table 13) would double-terminate it. Rev A's table had IPBUF_TERM = 1.
- Registers R107-R113 (read-only) are skipped in the write sequence.
- R0 is never written outside a full programming: every R0 write must have FCAL_EN = 1, which recalibrates. That
  is why MUXout stays on lock detect and register read-back is not used.

## Heater loops

Each of the four loops is a PI controller (`src/heater.c`):

- anti-windup by conditional integration, with the integrator clamped to 0..2 W;
- a 200 mW/s rate limit on the way up (shutting off is immediate);
- 2 W per group (0.403 A × the measured 5 V, capped at 2 W);
- the HEATER_MAX_MW total (6.5 W default and maximum), shared by scaling.

Loop k regulates TMP117 k: U505, U506, U507, U508 at 0x48-0x4B for loops 1-4 (U508 was the PLL's logger). The
zone is 80 × 82 mm; sim/THERMAL_LAYOUT.md found that three groups cannot hold it and four at 6.5 W hold the
critical parts within ±0.65 °C between the lab and flight. That uses the whole 6.5 W in prop wash at 0 °C air: a
colder flight saturates the groups.

**Shutdowns.**

- Over-temperature (any sensor above 85 °C) turns all heaters off and mutes the outputs. It clears after 10 s with
  every sensor below 80 °C. Independently, the sensors' own THERM_N cuts the heater PWMs in hardware at the same
  limits.
- A sensor failure turns off that sensor's loop. A failure is 3 NAKs, bus errors or implausible values in a row;
  8 good reads clear it.
- A heater fault turns off that group. A fault is the measured current (PB0-PB2, and PA5 for group 4) differing
  from the command by more than 40 mA + 10 % for 3 s. Toggling CONTROL[1] clears it.

**The PWM.** TIM1 CH1-CH4 on PA8-PA11 at 3.9 kHz with 12-bit resolution, each gated by THERM_N in hardware (a
74LVC1G08; U509 for group 4). The schematic's set-point filter is 16.9 k + 1 µF + 16.9 k + 1 µF ‖ 4.7 k. That is a
gain of 4.7/38.5, so 3.3 V gives 0.403 V across the 1 Ω sense: 0.403 A full scale (HEATER_FS_MA_AT_3V3 = 403). It
has poles at 15.6 and 46.5 Hz. The full scale scales with the measured VDD and can be overridden per group in CAL.
The command is power, converted to current with the measured 5 V rail. `tools/heater_design.py` computes the
filter from the component values. It checks the 0.403 A, adds the filter's 14 ms of lag to the loop's dead time,
and puts the 3.9 kHz ripple at 12 µA. The closed-loop test's plant runs the same ladder.

**Gains** (`src/gen/heater_params.h`, derived in `tools/heater_design.py`):

| Loop | Kp (mW/°C) | Ki (mW/°C/s) | Ti (s) | loop gain (K/W) | dead time (s) |
|---|---|---|---|---|---|
| 1 | 235 | 3.69 | 64 | 9.9 | 17 |
| 2 | 470 | 7.38 | 64 | 12.2 | 6 |
| 3 | 274 | 4.20 | 65 | 10.4 | 13 |
| 4 | 199 | 2.64 | 76 | 10.8 | 25 |

1. **Steady state.** `sim/thermal_layout.py`'s plate, with `build/thermal_layout_4g.json`'s heaters and sensors
   patched in as its `--show` does, gives each loop sensor's response to a watt in each group's five resistors and
   in its BCP56, per case. A group's heat divides by current (the resistors take 0.4 P² per watt), so the plant is
   not linear in P. The script solves the loops' steady state (each at 65 °C, or held at 0 or 2 W) and reproduces
   the layout file's per-group powers in all three cases, within 0.001 W. The cases are the layout search's: the
   lab with the cover (the calibration), prop wash at 0 °C and a 40 °C day, both covered.
2. **Loop gains** are the incremental gains at the design case's operating point (prop wash, where the groups run
   hardest): 9.9-12.2 K/W.
3. **Dynamics.** PLAN.md section 7's 11 J/K for the first board's zone, scaled by this zone's 2.4 times its area:
   26.4 J/K (4.0 kJ/(m² K)), split four ways. τ_k = C_k·Meq_kk ≈ 64-91 s, Meq being the response with the heat in
   equal sixths. Each sensor's nearest heater element is 6-13 mm away; over the plate's in-plane diffusivity that
   is 5-24 s of lag, which with the TMP117's sampling and the set-point filter gives 6-25 s of dead time.
4. **Skogestad's SIMC rule** with τ_c = 10 s. On the script's nonlinear 4-node model every case settles within
   ±0.004 °C. The hot day overshoots 1.15 °C on warm-up, because it starts only 7-12 °C below the set point and
   the ramp runs past. In prop wash a further 10 °C drop cannot be held (the 6.5 W are already spent), and the
   groups sit at the limit.

## Tests (`make test`: on the PC, and the compiled program on an emulated chip)

| Test | What | Result |
|---|---|---|
| `tools/band_table.py --check` | `test/gen/band_table.h` still matches `gen/bank.py`, and `gen/bank.py` agrees with the PE42540 data sheet | passes |
| `test/unit_tests` (C, ASan + UBSan) | the firmware's portable sources on `test/sim.c` (fake `board.h` with chip models) and `test/i2c_slave_model.c` (the STM32 I2C slave peripheral, driving the real `szg_i2c_isr()`) | 44,316 checks, 0 failures (2026-12-24) |
| `test_lmx2572_words.py` | parses `src/gen/lmx2572_regs.h`, replays the words on a register model, decodes the fields | 1,584 checks, 0 failures (2026-12-24) |
| `emu/` ([README](emu/README.md)) | **the compiled `firmware.elf`, instruction by instruction, on an emulated STM32G071** whose pins stand on KiCad's nets: resets, the watchdog, the bootloader, the flash, the bus, and the same test files as `test/unit_tests` | 80 checks of its own and 36,017 of the host tests, 0 failures; 41 planted faults caught; the three slow groups (heater, sensors, adc16) passed too, once (2026-12-24, [emu/README](emu/README.md)) |
| `run_smartvio.py` | **Opal Kelly's `smartvio-brain.cpp` and `syzygy.c`, unmodified** (`test/vendor/brain-tools`, MIT), linked with `test/smartvio_shim.c` | all 24 checks pass |

The `smartvio_shim.c` link wraps `open`/`ioctl`/`read`/`write`, so the Brain-1's own SmartVIO code talks i2c-dev
to the simulated pod on a simulated bus. That bus includes a model of the Brain-1's TPS65400, whose VIO feeds back
into the pod's VIO_MON.

What the unit tests cover:

- **DNA protocol.** Address from R_GA (all 16 table entries, ±75 mV, ratiometric at +3V3 −5 %, none without a
  carrier pull-down). The i2cDetect write. Firmware registers. Header CRC. The full image read in smartvio's
  32-byte chunks. Every read length 1-32 from many offsets. Pointer continuity across reads (the prefetched byte).
  Repeated START. One-byte writes. Reserved space. Read-only DNA. Handler calls per byte; no model errors.
- **Registers.** Defaults (HEATER_MAX_MW 6500; the two unmeasured RAIL slots read 0); telemetry scaling;
  attenuators (including re-sending once +5V, and so +3V3_RF, has been back 250 ms); range checks
  and BAD_WRITES; read-only registers; self-clearing CONTROL bits; REF_HZ; ALERT_LATCH and its masks; BOOT_KEY;
  CAL save, reload and CRC rejection; a 32-bit read that is not torn when the value changes mid-read.
- **LMX2572.** The power-up order: CE only once U410 has read +3V3_PLL in range, at least 120 ms after +5V came up
  (and, without U410, after 250 ms of +5V); no logic pin driven with +3V3_PLL off; +5V lost parks everything within
  the ADC's reaction time; a failed +3V3_PLL LDO alone parks the PLL within one telemetry cycle, with STATUS[6] and
  the latch, and it comes back only after U410 reads the rail again; ≥ 500 µs from CE; RESET then
  R125 … R1, R0). The model computes fVCO = 3.75 GHz and fSYSREF = 117.1875 MHz from the words it receives, for
  all four references. Autodetect from 25/50/100 MHz. No reference, then a reference. The SYSREF delay against
  Table 140 for all 201 steps, two words and no recalibration. Lock loss, short and long. Rail loss. The LTC6957-1
  filter selects and their override.
- **PE43711.** Word, bit order and latch for all 128 states against a shift-register model of Figure 2; the data
  sheet's 12.5 dB example.
- **Band select** (`test/test_band.c`), against a model of the four PE42540s in `sim.c` that reads `gen/bank.py`
  through `test/gen/band_table.h` (first switch on V1/V2, second on V1 inverted and V2, each row's two throws per
  channel, each channel's pulls), not the firmware's table; the tests' own expected levels are the brief's table,
  so firmware, schematic and brief are compared three ways. The model reports the row both switches select (or a
  disagreement), and counts every band-line edge with FF_EN_x high, every FF_EN_x rising less than 45 us after one
  (the PE42540's worst-case settling), and every two edges of a channel less than 40 us apart (its 25 kHz).
  - Power-on: BAND and BAND_DRIVEN read 0x000E; channel A's lines high (pulled up: row C, SW1 RF4, SW2 RF3),
    channel B's low (pulled down: row D, SW1 RF1, SW2 RF2), through `app_init()` with no edge; lines found against
    their pulls (A row A, B row B) are driven back with both channels muted and no fast edge; a reset forgets the
    host's choice.
  - All sixteen pairs of rows: for each, V1/V2 on both channels as the brief's per-channel table, both switches on
    the row the code names, BAND and BAND_DRIVEN equal; an unchanged channel's lines never move. A one-byte write; a
    repeated value moves nothing; the neighbouring registers are untouched.
  - Masking: 0xFFF6 keeps 0110, 0xFFFF keeps 1111, the high byte alone changes nothing, each counted once in
    BAD_WRITES; a write to BAND_DRIVEN is rejected (two bytes counted) and moves nothing.
  - The sequence, with both channels running: row C to row A (both lines fall): FF_EN_A falls first, V1 moves
    first, V2 at least 40 us later, FF_EN_A rises at least 100 us after V2 and within 1 ms of the mute, channel B
    sees no edge; row A to row D moves V1 only and spends no gap. Both channels in one write: both muted before
    either moves, A's V2 40 us after its V1, each back at least 100 us after its last edge. A muted channel still
    waits and is not enabled by the change. No hot switch and no fast edge in any of it; no main-loop pass of
    2 ms or more.
  - Eight changes on both channels in eight back-to-back passes (no time between them but the waits): each
    channel's changes at least 100 us apart and every two edges at least 40 us apart.
  - LED_TX and FILTB removed: TX_EN off and on, the output request off and on, and REF_FILT by hand (including a
    written FILTB 0) move no band line; REF_FILT bit 1 reads 1 and the write is not counted.
  - The model itself catches a line moved under RF, an enable 22 us after a move and two edges 22 us apart, decodes
    Table 5 on both channels with the second switch on the paired throw (RF1-RF2, RF3-RF4), and puts the throw that
    is channel A's row r on channel B's row 3 - r (the mirror).
  - Compile-time checks: `BAND_SETTLE_US` >= 45 us, `BAND_EDGE_GAP_US` >= 40 us, and the first >= the second.
- **Telemetry** (`test/test_monitor.c`), against INA3221 and TMP1075 models on the sim's I2C2 bus (their ID,
  configuration and data registers; the rails, currents and +2V8_GNSS from the rest of the model, the heaters' current
  in the 5 V input; the TMP1075s' 0 °C before their first conversion, and the general-call reset).
  - Every chip identified, both INA3221s configured; RAIL[0..5] within one 8 mV LSB; the currents within one LSB;
    +2V8_GNSS off (0 V, 0 mA), then on (2.80 V within 8 mV, 37 mA within 1); the input power; the four temperatures
    to 0.0625 °C, negative ones too; the heaters' current showing in the 5 V input and the power; STATUS[13] 0.
  - Limits: +2V8_GNSS at 2.60 and 3.00 V with 37 mA sets STATUS[15], the latch and ALERT_N after two cycles, not
    STATUS[6] or [13]; back in range it clears, the latch holds; one bad cycle is tolerated; 2.712 and 2.888 V are
    in, 2.648 and 2.952 V out; 0 V at 0 mA and 1.2 V at 4 mA are no fault, 1.2 V at 8 mA and 0 V at 40 mA are.
    +3V3_RF failing alone: STATUS[6], the attenuators re-sent once U410 reads it back. +2V5_CML at 2.40 V in,
    2.35 V out.
  - A TMP1075 not answering: its FAULTS bit after three cycles, STATUS[14], the latch, 8000h, the others fine;
    cleared after eight good cycles. U411 with a wrong ID: the ADC's +5V and +3V3 in RAIL, 8000h elsewhere
    (GNSS_MV and GNSS_MA included), no GNSS fault even with a bad rail behind it. U410 missing: RAIL[1..2] 0, the
    ADC's +2V5_CML, the PLL up on the 250 ms fallback without an abs-max violation.
  - An INA3221 back at 7127h (a supply glitch): seen and rewritten on the next cycle.
  - The bus shared: both 4 Hz cycles kept, no transaction started over another (the sim counts any), also with
    10 ms transactions that make the two collide; sensbus turns a second owner away.
- **TMP117 EEPROM and THERM_N**, against a sensor model with EEPROM: a reset reloads it, EUN makes writes program
  it (busy 7 ms; writes while busy or during the reset load are counted as violations), and therm mode with its
  hysteresis drives a wire-ORed ALERT.
  - Factory-fresh sensors are programmed: three cells each, locked afterwards, no write while busy. The next boot
    finds them right and writes nothing.
  - A sensor with one wrong cell gets one write, with slow (25 ms) programming exercising the busy poll.
  - A sensor in alert mode with an active-high ALERT is corrected.
  - A missing sensor is reported as absent, and one whose cells will not take as failed (still locked); the rest
    carry on.
  - THERM_N: a sensor above 85 °C cuts the heater power at once. STATUS[12] is set, and ALERT_N goes low with
    both ALERT masks off. The loops hold off with no false heater fault. THERM_N holds through 82 °C (hysteresis)
    and releases at 79 °C; the latch holds until cleared, and regulation resumes.
  - With no pMCU running and the PWMs stuck full on, programmed sensors still cut the heaters; factory ones do not.
- **Application.**
  - No-host behaviour; VIO good after 100 ms; loss within two scans; one bad scan tolerated.
  - The VIO window: 3.296 V (the Brain-1's 3.30 V), 3.11 and 3.49 V in; 3.09, 3.51, 2.5, 1.8 and 3.6 V out.
  - Output gating by request, TX_EN, lock, VIO and warm-up.
  - Over-temperature trip, hysteresis and latch (on loop 4's sensor); sensor failure and recovery, including
    U508 (loop 4) now stopping group 4 and no other; heater-open faults on group 3 and group 4 (TIM1 CH4, HEAT4_I
    on IN5 into HEATER_MA3 at 0x5E, FAULTS bit 7).
  - Rails (with VDDA off nominal); zone-excursion alert; watchdog gap ≤ 3 ms; main loop ≤ 2 ms.
- **Heaters, closed loop.** Through the TMP117 driver, the four loops, the PWM, the set-point filter and the
  current loop into `tools/heater_design.py`'s nonlinear 4-node model (`test/gen/thermal_model.h`: each group's heat
  split by current between its resistors and its BCP56, diffusion lags): 90 min from cold, then a 10 °C ambient
  drop for 90 min, in the lab, prop wash and hot-day cases.
  - Overshoot 0.10 °C in the lab and 0.004 °C in prop wash; 1.15 °C on the hot day's warm-up (allowed 1.5 °C).
    Settled within ±0.02 °C.
  - After the drop: peak 1.4-1.5 °C and back within ±0.004 °C in the lab and on the hot day. In prop wash the model
    says no loop can hold it, and the groups sit at the 6.5 W limit, no more.
  - Total (6.5 W) and per-group (2 W) limits respected. At the set point every group, PWM channel 4 included,
    carries current, HEATER_MW and HEATER_MA match the model, and all four TEMP registers read 65.00 °C.
  - Robust with the lags ×3, or the heat capacity ×0.5 or ×2, in prop wash and in the lab.
  - A 3 W limit is respected, and power steps stay within the 200 mW/s rate limit; HEATER_MAX_MW refuses 6501.
- **SmartVIO.**
  - `-j` finds the pod on Port B with its strings and UID serial and solves **VIO2 = 3.30 V**.
  - `-r` programs the TPS65400 to 3.296 V, and the pod then reports VIO good and starts REFCLK.
  - `-d` dumps the DNA byte for byte.
  - `-s -2 180` forces 1.789 V, which the pod refuses: VIO not good, REFCLK stays off.
  - Port A lands in VIO group 1; with no valid R_GA the pod stays off the bus.

## What only the board can show

- The INA3221s' and TMP1075s' real readings, and that U410's averaging and the 250 ms cycle catch a failing LDO
  quickly enough; the shunts' and dividers' tolerances (1 % shunts: about 1 % of current).

- The STM32 itself: clocks, GPIO modes, the ADC (calibration, oversampling, DMA, sampling time against the
  dividers' source impedance), TIM1/TIM2, IWDG, flash erase/program, the bootloader jump, and `hw_delay_us()`'s
  SysTick count (check the band change on a scope: FF_EN_x low across the V1/V2 edges, V2 40 us after V1, and
  100 us from the last edge to FF_EN_x). These compile without
  warnings against ST's headers, and the I2C bit definitions are checked against them at compile time, but none
  has run.
- The I2C1 slave's real timing: clock stretching against the Zynq PS I2C. The AVR reference stretches on every
  byte too, so the Brain-1 should cope. Also the snapshot at the start of a read (32 bytes, an estimated 40 µs
  of stretch), and the I2C2 master to real TMP117s, including the general call and the EEPROM programming.
- Everything in the LMX2572 list above, lock time, and phase noise.
- The real thermal time constants, and retuning the gains. HEATER_GAIN_PCT scales them without a rebuild. The
  heat capacity behind them (26.4 J/K) is PLAN.md's estimate scaled by area.
- TIM1 CH4 on PA11 and ADC IN5 on PA5 (group 4); that the TPS7A9401s are up within LDO_SETTLE_MS of +5V; that
  the system bootloader, whose SPI1 uses PA4-PA7, leaves PA6 (S_ALERT_N, its MISO) alone.
- Whether the Brain-1's 5 V gives 1.81 A on RC3: groups 2-4's 7.5 W of heater (1.5 A) plus 0.31 A for the rest; and
  its 3.3 V 1.45 A, group 1's 0.75 A included, against the 1.6 A ruled for that pin (build/budget.json,
  `power.from_5v_a` and `power.from_3v3_a`, 2026-12-09). RC2.1: 1.84 A from 5 V (`power_rc21`). This asked for 1.6 A
  until 2026-12-01.
- That THERM_N really cuts the heaters: heat one sensor past 85 °C with a hot-air tool and watch the heater
  currents.
- The detector intercepts and slopes (CAL), per channel: the ADL5904 against a power meter at the tap, on each
  row; and the TMP117 offsets.
- +2V8_GNSS's real reading with S_GNSS_EN high and low (37-40 mA expected with the eight LNAs on), and the sanity flag
  with the LNAs on.

## Registers added (proposed for INTERFACES.md 3.2)

These all sit in offsets 3.2 leaves unused:

| Offset | Name | Meaning |
|---|---|---|
| 0x18 | HEATER_GAIN_PCT | 10-400 %, scales every loop's Kp and Ki (default 100) |
| 0x1A | ALERT_LATCH | the events behind ALERT_N, at their STATUS bit positions ([0] lock lost, [5] zone excursion, [6] rail, [7] over-temperature, [10] sensor, [11] heater, [12] THERM_N); write 1 to clear |
| 0x1C | RESET_CAUSE | 1 power, 2 pin, 4 watchdog, 8 software, 16 other |
| 0x1E | BOOT_KEY | a command key: 0xB007 safe outputs, reset into the system bootloader; 0x0D06 safe outputs, heaters and arm line, then no more watchdog kicks (the reset follows in 500 ms; RESET_CAUSE 4); 0x1DE7 the LEDs flash at 4 Hz for 10 s (identify); anything else counts in BAD_WRITES |
| 0x4A-0x4F | HEATER_MA[0..2] | measured heater currents, groups 1-3, mA (group 4's: 0x5E) |
| 0x50 | FAULTS | [0-3] TMP117 k failed, [4-7] heater k fault, [8] no valid R_GA, [9] CAL invalid at boot |
| 0x52 | BAD_WRITES | writes rejected or ignored |
| 0x54 | PLL_STATE | state, and plan index << 8 |
| 0x56 | REF_FILT | [0] FILTA as driven; [1] FILTB, always 1 (strapped high on the board; a written bit 1 is ignored and not counted); [15] 1 = drive [0] as written, 0 = automatic from REF_HZ. Other bits: the write is rejected and counted |
| 0x58 | TMP117_EEPROM | the boot-time EEPROM check, 4 bits a sensor (sensor k in bits 4k+3..4k): 0 not yet checked, 1 already right, 2 programmed and verified, 3 programming failed, 4 no answer |
| 0x5A | BAND | [1:0] channel A's row, [3:2] channel B's: 0 row A (10-350 MHz), 1 row B (200-1100 MHz), 2 row C (900-1875 MHz, GNSS L1 stopped), 3 row D (200-1875 MHz, GNSS L1 stopped); power-on 0x000E (A row C, B row D: the pulls); [15:4] read 0, and a write that sets them still takes [3:0] and counts in BAD_WRITES (as CONTROL). In INTERFACES.md 3.6 |
| 0x5C | BAND_DRIVEN | read-only, BAND's layout: the rows the V1/V2 lines now select (equal to BAND within a main-loop pass) |
| 0x5E | HEATER_MA3 | group 4's measured current, mA (0x4A-0x4F holds groups 1-3 and 0x50 is FAULTS) |
| 0x60-0x69 | RAIL_MA[0..4] | signed mA in RAIL's order: the 5 V input, +3V3_PLL, +3V3_RF, +2V5_CML, the 3.3 V input |
| 0x6A | GNSS_MV | rev B: signed mV, +2V8_GNSS (U411 ch3 bus voltage). Rev A's NEG3V3_MV was here |
| 0x6C | POWER_IN_MW | mW: the 5 V and 3.3 V inputs, V × I |
| 0x6E-0x75 | TEMP_X[0..3] | signed 0.01 °C: TMP1075 U510 (cold end), U511 (bank A), U512 (bank B), U513 (far end) |
| 0x76 | GNSS_MA | rev B: signed mA, +2V8_GNSS's current (U411 ch3, 50 mΩ) |
| 0x7A | HEAT_STATE | [0] armed, [1] autostart stored, [2] a loop at its floor or limit, [3] ready to map with [9:8] its grade, [4] set point off the calibration's by over 0.10 °C, [5] no calibration set point, [6] RC3 not armed, [7] parked, [15:12] the stuck-loop trip by group (src/regs.h HS_*; INTERFACES.md 3.6) |

The new readings read 8000h while their chip is missing or failed. FAULTS gains [10] U410, [11] U411, [12-15]
U510-U513. ALERT_LATCH also carries [12], THERM_N. STATUS gains five bits, and [13] is reserved:

- [10] sensor fault;
- [11] heater fault;
- [12] THERM_N low: a TMP117 is above 85 °C (until it falls below 80 °C), and the heaters are cut in hardware;
- [13] reserved, reads 0 (rev A: -3V3 out of range; rev B has no negative rail);
- [14] a telemetry chip missing or failed;
- [15] (rev B) +2V8_GNSS outside 2.7-2.9 V while it carries more than 5 mA.

CONTROL gains [12], arm the heaters although a TMP117's limits could not be verified (RC3), and [15], save CAL to flash
(self-clearing). CONTROL's power-up value is 0x0B04 (round seven added [11], ALERT_N on the sensors' alarm:
CHANGES-telemetry.md): **heaters off** until commanded, REFCLK follows VIO, both ALERT masks on, outputs not requested.
With the CAL block's autostart flag set (CAL_HEAT_AUTO, CAL+0x22 = 0x0001, which bring-up stores once a board is
proven) it is 0x0B06, the heaters on. The CAL block (0x80-0xFF) is laid out in `src/regs.h`:

- magic 0xCA1B;
- per channel, the detector intercept (0.01 dBm) and slope (µV/dB);
- four TMP117 offsets (0.01 °C);
- four heater full-scale currents (mA, 0x92-0x99 in the block: group 4's was free);
- the slow ADC's two detectors (0x9A-0xA1);
- CAL_HEAT_AUTO at 0xA2 (0x0001: the heaters start at power-up; anything else, erased 0xFFFF included: off until
  commanded), CAL_SETPOINT at 0xA4 (the set point taken at power-up, if 2500-7000) and CAL_AT_SETPOINT at 0xA6 (the
  set point the calibration was taken at; HEAT_STATE[4] when the one in use is more than 0.10 °C from it);
- CAL_REF_MHZ at 0xAA (2026-12-01; CAL+0x2A, the same offset on both boards): a lab reference in MHz (10, 25, 50, 100
  or 125) that the PLL tries first at power-up, autodetect still running. Anything else, erased 0xFFFF included: the
  default, 125 MHz. Store a 100 MHz lab reference here (autodetect does not try it), and clear it before flight;
- a CRC-16 at 0xFE.

The two boards. `make` builds RC3's firmware (build/; config.h POD_RC3 1, the default since 2026-12-09); `make POD_RC=2`
builds RC2.1's (build_rc21/), and `make test` runs both boards' unit tests and SmartVIO runs (21,156 and 18,806 checks,
0 failures, 2026-12-09). RC3 differs in its pins (HEAT_ARM on PB9, armed once the
TMP117s' limits are checked; REFBUF_SEL on PC14, so the LSE is never enabled; the LOCK LED sinking into PC13; the
HEAT LED on HEAT_ARM itself) and its heaters (group 1 on 3.3 V; 0.5 ohm senses; full scales 831/553 mA capped at the
design currents 750/500 mA; config.h). RC3 has its own gains and thermal model (`DRONECHIRP_REV=rc3 tools/heater_design.py`). Since 2026-12-18 they are
derived on the board being built: release candidate R1's placement 10f14_q2 on the 161.5 mm outline with R1's
measured bridges (build/thermal_layout_rc3_q2.json, written by `--make-layout`, and build/thermal_bridges_rc3_r1.json),
each group's own power split (five 1.5 ohm on 5 V, five 0.56 ohm on 3.3 V for group 1), 9.98 W in all. Kp 240.9,
310.1, 373.6, 286.1 mW/C and Ki 2.037, 3.104, 3.775, 2.216 mW/(C s), tau_c 20 s. Placement 9e with the planned board
pb12's bridges had given 271.2, 312.7, 375.6, 301.1 and 2.137, 3.132, 3.795, 2.458 (2026-12-09), and T2's layout A on
RC2.1's outline 276.4, 296.4, 375.3, 301.3 and 2.163, 3.007, 3.792, 2.460.

`tools/swd_regs.py` reads this register image over SWD (J403) with no Brain-1: it finds regs.c's `img` by its ELF
symbol and reads it with openocd without halting the chip (docs/BRINGUP.md 2.5).

## Layout

| Path | |
|---|---|
| `src/*.c, *.h` | portable firmware: `app` (supervisor, band select), `szg_slave` + `szg_i2c_isr` (SYZYGY I2C), `regs`, `dna`, `rga`, `lmx2572`, `pe43711`, `tmp117`, `monitor` (INA3221s, TMP1075s), `sensors` + `sensors_config.h` (round seven's ADC, TMP1075s, BME688, IMU), `sensbus` (the sensors' bus, shared), `heater`, `telemetry`, `config.h`, `board.h` (the hardware layer's interface) |
| `src/target/` | STM32G071: `hw_stm32.c` (board.h on the registers), `startup_stm32g071.c`, `stm32g071cb.ld`, `main.c` |
| `src/gen/` | generated headers (committed) |
| `tools/` | the generators and `pod_dna.json` |
| `test/` | host tests, models, the SmartVIO harness, `test/gen/` (generated test data) |
| `emu/` | the emulated STM32G071 and what runs on it |
| `vendor/` | CMSIS headers (Apache-2.0) |
