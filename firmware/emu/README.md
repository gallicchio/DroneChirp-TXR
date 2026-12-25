# The compiled firmware on an emulated STM32G071

The tests in `../test` compile the firmware's portable sources for the PC. `src/target/` (the registers), the startup code and the
linker script are not in them, and on 2026-12-24 two faults were found there by reading. This directory runs the program
itself, `build/firmware.elf`, instruction by instruction.

    make emu                (from firmware/) the group "hw", then most groups of ../test: about 40 s
    make -C emu long        the other three groups, one after the other: hours
    python3 emu/long.py EMU ELF JOBS_DIR -j 4 heater:t_limits heater:t_robustness:1 ...
                            single tests or parts of one, side by side: closed_loop has 4 parts, robustness 6
    make -C emu faults      planted faults in the hardware layer, each to be caught

| File | What it is |
|---|---|
| `cpu.c` | a Cortex-M0+: Thumb code, exceptions, NVIC, SysTick, the core's cycle counts |
| `chip.c` | the peripherals that the firmware uses, register by register as RM0444 has them, in time |
| `nets.py` | the pMCU's pins from KiCad's netlist: each pin's net and the level its resistor gives it |
| `emu.c` | runs the unchanged tests of `../test` on the program; calls the firmware's functions inside the emulated processor |
| `test_hw.c` | what only a chip can show: reset, watchdog, bootloader, flash, PPS, the length of a round, a held bus |
| `faults.py` | the planted faults |

**How the parts meet.** The board's models are those of `../test/sim.c` (LMX2572, PE43711, the sensors, the rails). They see the
levels, bytes and voltages at the *nets*: a pin with the wrong number, alternate function or speed does not reach its part. The
time is the processor's.

**What it reports as a fault of the hardware layer** although nothing visible goes wrong: a register written with its clock off,
a pin's edges too slow for the clock on it, an ADC calibrated too early, a flash write without an erase, a register the
model does not have.

**What it cannot show:** anything analog, errata of the chip, a register whose behaviour RM0444 describes and the
model has wrong. The model was written from the manual's rules as the author knows them and from the vendor's header,
not from a chip. Two choices are the strict reading: the ADC's one-shot DMA requests stop until DMAEN is
switched off and on, and TXDR keeps its byte after a NACK.

**Checks of `../test` that are not asked** are listed in `emu.c` `excuses[]` with the reason, and printed when they come up.

**What the first run found (2026-12-24):** the LOCK LED flickered during "identify" (written twice in each round of the main loop;
fixed). A round of the main loop takes up to 3.4 ms (64-bit divisions in the ADC's arithmetic), not about 1 ms as `app.h` said; one scan
of the ADC takes 3.8 ms, so nothing is lost. While the calibration is saved, everything stops for 24 ms, and the SYZYGY
bus is held for as long if the host asks then. The stack uses 552 bytes
in the chip's own tests and in the heater's, 648 at most in the others.

**What has run (2026-12-24).** `make emu` on the committed firmware of 21:00: 80 checks of its own and 36,017 of the host tests, 0 failures. The slow groups, once
each, all passed: sensors (227 checks) and adc16 (2303), on the committed firmware, and every test of heater.

| Test of heater | Checks | The program |
|---|---:|---|
| t_power_up_default, t_setpoint, t_ready_to_map | 28, 53, 2401 | the build of 19:23 |
| t_closed_loop, parts 1 to 4 | 10, 10, 10, 17 | the build of 19:23 |
| t_robustness, parts 1 to 6 | 5 each | the build of 19:23 |
| t_limits, t_fuse_cap | 2408, 23 | the committed one of 21:00 (before that also the build of 19:23) |

Between the two builds only the synthesizer's table of register words changed (its pump current). Running all of heater takes about 6 hours of one core.
