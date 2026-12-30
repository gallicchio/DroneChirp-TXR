# DroneChirp-TXR gateware for the Brain-1

The FPGA design and the Linux tools that run the DroneChirp-TXR pod from an Opal Kelly
SYZYGY Brain-1 (Zynq XC7Z012S-1CLG485, Port B). Both GTP lanes play a 6000-bit pattern
at 3.75 Gb/s into the pod's retiming flip-flops; each lane's receiver checks what its
flip-flop sends back; the GPSDO's 1PPS is time-tagged against the pod's GPSDO-locked
clock, with the pattern's position at each edge. A Linux script centres the flip-flops
on the eye by stepping the pod's reference delay over I2C.

The contract is [`../docs/INTERFACES.md`](../docs/INTERFACES.md) (pins, clocks, the pod's
registers); the reasons are [`../PLAN.md`](../PLAN.md) sections 2, 4, 5 and 10. The
design is adapted from the bench design in `Quantum-FPGA/Brain-1_Jason` (its README
sections 3, 4, 8, 10 and 13), whose transceiver settings, clock-domain helpers, register
style and Linux access layer it reuses.

**Status (2026-12-26): built for RC3's S lines; its transceivers, patterns, checkers, PPS logic and what it does about a lost clock have run on a bare Brain-1,
in bench builds: with a 125 MHz reference and other dividers, and with its own dividers from 117.1875 MHz made inside the
chip. The shipped bitstream has not yet run on a pod, nor on any board: no pod exists yet.**
Measured numbers: [`bringup/brain1_bare/RESULTS.md`](bringup/brain1_bare/RESULTS.md).

**The shipped bitstream is version 3 since 2026-12-26**, built from the source of commit 859ae1a. It mends three faults of version 2 that the bench found: a transmitter reset could
damage the pattern memories (`rtl/mem_gate.v`; section 9, item 11), ALERT_N's flag was set and its count 1 after every
load (`rtl/alert_mon.v`), and each transmitter reset put each lane's pattern in one of five places, 4 bits apart
(`rtl/start_meter.v`; section 2, "Where the patterns start"). It also shuts the pattern memories when the reference or a transmit clock is lost, and keeps them
shut until software has compared them, with TX_EN held low until it has seen the patterns at their place (section 2, "When a clock is lost"); `dctx.py watch` does that part unattended (section 6).
**All of this passed on a bare Brain-1 in the bench builds** ([`RESULTS.md`](bringup/brain1_bare/RESULTS.md) sections 2, 3 and 7), which share these sources but not the clock input, the pins and the routing.
**With a version 2 bitstream** (in `bitstreams/` until commit b44ec15; `dctx.py info` names the version) load the patterns after `start`, and again after every later transmitter reset,
and take the places as unknown; `dctx.py` works with it and says so.

| | |
|---|---|
| Testbenches (Icarus Verilog 14) | 8 of 8 pass: loopback checker (12 tests), pattern switching (9), PPS tagger (5), REF_MON and TRIG OUT (10), the memory gate and TX_EN's mute (600 transmitter resets, 100 resets with the receivers', 100 lost references, 100 lost locks), ALERT_N's flag (8), the meter of the patterns' starts (16), and the real `dctx.py` against the whole top level (59) |
| Host tests of the Linux tools | 93 of 93 pass (`sw/test_sw.py`, with fake register file and fake pod), 8 of 8 (`sw/test_podi2c.py`) |
| Bitstream | `bitstreams/dctx_3g75.bit` (+ `.hwh`), version 3, built 2026-12-26 06:40 **for RC3's S-line pins** (section 2, "S lines"; on an RC2.1 pod its S lines would land on the wrong pins), md5 `03bc67928c43df3306defc1c16dad769`, Vivado 2024.1, timing met: WNS **+0.181 ns**, WHS **+0.033 ns** (section 4). All 160 ports have the pins, standards, drives and pulls of the version 2 bitstream before it, read back from both routed designs. **Not yet run on a pod** |
| Resources | 13.6 % of LUTs, 13.0 % of registers, 5 of 72 BRAM tiles, **all 3 MMCMs**, 9 of 32 BUFGs |
| On hardware | the bench builds on a bare Brain-1, 2026-12-25 and 26 (section 8); this bitstream itself: nothing yet, **not yet run on a pod** |

## Contents

1. [Files](#1-files)
2. [How it works](#2-how-it-works)
3. [Register map](#3-register-map)
4. [Building](#4-building)
5. [Simulation](#5-simulation)
6. [On the Brain-1](#6-on-the-brain-1)
7. [The eye search](#7-the-eye-search)
8. [What was verified and what was not](#8-what-was-verified-and-what-was-not)
9. [Open questions and risks](#9-open-questions-and-risks)
10. [Notes for INTERFACES.md](#10-notes-for-interfacesmd)

## 1. Files

| File | What it is |
|---|---|
| [`rtl/dctx_top.v`](rtl/dctx_top.v) | Top level: register file, the wizard core, both lanes, PPS, S lines, LEDs |
| [`rtl/pat_player.v`](rtl/pat_player.v) | Plays a lane's 300-word pattern into TXDATA; switches only on a pattern boundary; keeps the two lanes' switches together; captures the pattern position at PPS |
| [`rtl/mem_gate.v`](rtl/mem_gate.v) | Shuts the pattern memories before a reset disturbs their read clocks, and delays that reset by 32 clocks for it: all four for the transmitters', the checkers' two for the receivers'. Shuts all four when the reference or a transmit clock is lost, until software has compared them; one mark for each kind of loss |
| [`rtl/alert_mon.v`](rtl/alert_mon.v) | ALERT_N's level, flag and count |
| [`rtl/pat_ram.v`](rtl/pat_ram.v) | One copy of the pattern memory (AXI-clock write and readback, transceiver-clock read, two banks per pattern), power-up contents a PRBS-15 stretch |
| [`rtl/start_meter.v`](rtl/start_meter.v) | When each lane's pattern starts, and when it comes back, in the PPS tagger's frame: counted by FCLK0, no pad and no MMCM |
| [`rtl/lb_checker.v`](rtl/lb_checker.v) | The loopback checker: finds where in the 6000-bit pattern the received stream is, then counts bit errors |
| [`rtl/pps_tagger.v`](rtl/pps_tagger.v) | PPS edge detection and time tags in eighths of a P2C_CLK cycle |
| [`rtl/pps_frontend.v`](rtl/pps_frontend.v) | P2C_CLK input, its MMCM, and the 8x ISERDES on the PPS pin (Xilinx primitives; not simulated) |
| [`rtl/cdc.v`](rtl/cdc.v), [`rtl/axil_bridge.v`](rtl/axil_bridge.v), [`rtl/drp_bridge.v`](rtl/drp_bridge.v), [`rtl/freq_counter.v`](rtl/freq_counter.v) | Copied unchanged from the bench design |
| [`bringup/brain1_bare/`](bringup/brain1_bare/) | A bench build of this design for a Brain-1 without the pod: the script that makes it from `rtl/`, its test logic, the programs that ran, and what they measured |
| [`tb/`](tb/) | `tb_lb_checker.v`, `tb_pattern_switch.v`, `tb_pps_tagger.v`, `tb_refmon_trig.v`, `tb_mem_gate.v`, `tb_alert_mon.v`, `tb_start_meter.v`, `gen_mem.py` (pattern files to `$readmemh`), `run_tests.sh`; `old_gate.sh` with `mem_gates_6f353aa.v`: the gate of commit 6f353aa under today's `tb_mem_gate.v`, which must fail; `top_places.py` with `cosim.py` and `tb_top_places.v`: the real `sw/dctx.py` against the whole top level |
| [`constraints/dctx_pins.xdc`](constraints/dctx_pins.xdc) | Port B pins from INTERFACES.md (RC3's S lines; `tools/doc_check.py` checks them against its table); **`S_IOSTANDARD` is the one setting that follows VIO** |
| [`constraints/dctx_impl.xdc`](constraints/dctx_impl.xdc) | Clock groups, the P2C_CLK MMCM's site, eye-scan enable |
| [`tcl/build.tcl`](tcl/build.tcl), [`tcl/build.sh`](tcl/build.sh), [`tcl/gtp_core.tcl`](tcl/gtp_core.tcl), [`tcl/ps7_brain1.tcl`](tcl/ps7_brain1.tcl) | Scripted Vivado 2024.1 build (the last copied from the bench design) |
| [`sw/dctx.py`](sw/dctx.py) | Runs on the Brain-1: status, patterns, TX_EN, the RX mode (`rxsel`, S_RX_SEL) and the GNSS LNAs (`gnss`, S_GNSS_EN), loopback, PPS, TX controls, DRP, eye scan, the pod's band select (`band`) and its telemetry (`pod`, `info --pod`), both I2C only; `watch`: stays, and mends a lost clock |
| [`sw/eye_search.py`](sw/eye_search.py) | Runs on the Brain-1: steps the pod's `SYSREF_DELAY`, sets the middle of the widest error-free window |
| [`sw/podi2c.py`](sw/podi2c.py), [`sw/dctx_pattern.py`](sw/dctx_pattern.py) | The pod's I2C registers (with `BAND`, `BAND_DRIVEN` and the telemetry), a snapshot and its decoding; the pattern file format, and what a pattern looks like to the checker and the receiver (`window_report`) |
| [`sw/memio.c`](sw/memio.c) | Register access for a Python without `mmap` (not needed on the stock image) |
| [`sw/test_sw.py`](sw/test_sw.py) | Tests of the tools that need no hardware |
| [`sw/boot/`](sw/boot/) | Examples to run `dctx.py watch` from power-up: `dctx-watch.init` for the Brain-1's stock Linux, `dctx-watch.service` for one with systemd. Nothing installs them |
| [`bitstreams/`](bitstreams/) | The built bitstream and its `.hwh` (for PYNQ's `Overlay`) |

## 2. How it works

```mermaid
flowchart LR
    subgraph PS["Zynq PS (Linux)"]
        PY["sw/dctx.py, eye_search.py<br/>/dev/mem 0x43C0_0000"]
        I2C["/dev/i2c-1"]
    end
    subgraph PL["fabric"]
        REG["register file<br/>(FCLK0 125 MHz)"]
        RAM["pattern memories<br/>2 patterns x 2 banks"]
        P0["player lane 0<br/>(TXUSRCLK 0)"]
        P1["player lane 1<br/>(TXUSRCLK 1)"]
        C0["checker lane 0<br/>(RXUSRCLK 0)"]
        C1["checker lane 1<br/>(RXUSRCLK 1)"]
        PPS["PPS tagger<br/>(P2C_CLK)"]
        GT["GTP wizard core<br/>2 lanes, raw 20-bit, TX buffer bypassed"]
    end
    POD["pod: flip-flops A, B<br/>pMCU, LMX2572"]
    PY --> REG --> RAM --> P0 & P1 --> GT
    GT --> C0 & C1 --> REG
    GT <-- "TX0/1, RX0/1" --> POD
    POD -- "REFCLK 117.1875" --> GT
    POD -- "P2C_CLK, PPS" --> PPS --> REG
    PPS -. "edge" .-> P0 & P1
    I2C -- "SYSREF_DELAY" --> POD
```

### Clocks

| Domain | Frequency | From | Runs |
|---|---|---|---|
| FCLK0 | 125 MHz | Zynq PS | AXI register file, DRP, the wizard's reset state machines, pattern-memory writes |
| TXUSRCLK, lane 0 and lane 1 | 187.5 MHz each | the wizard's two MMCMs, 117.1875 x 32 / 5 / 4, one per lane (TX buffer bypassed) | each lane's pattern player |
| RXUSRCLK, lane 0 and lane 1 | 187.5 MHz | each lane's own recovered clock (checked in the routed design) | each lane's checker |
| P2C_CLK | 117.1875 MHz | the pod, through an MMCM in the tile beside bank 34 | the PPS tagger; 468.75 MHz (BUFIO) and 117.1875 MHz (BUFR) for the ISERDES |
| REFCLK | 117.1875 MHz | the pod, MGTREFCLK0 (U9/V9) | the GTP PLL: x16 = 1.875 GHz (N1 = 4, N2 = 4, M = 1), D = 1, both edges: 3.75 Gb/s |

The seven domains are declared asynchronous to each other. Every crossing goes through a
two-flop synchronizer, a toggle handshake or a coherent snapshot (`rtl/cdc.v`), or is a
register that is stable before it is read; `report_cdc` in the build directory lists them.

**FCLK0 must run before any register access.** An AXI access to a fabric slave whose clock
Linux has gated hangs the processor (the ZCU102 lesson in the bench design's notes).
`dctx.py` checks first: the PL is configured (devcfg `prog_done`), the PS-PL level shifters
are on (SLCR `LVL_SHFTR_EN`), and FCLK0 is enabled, enabling it through the Xilinx devcfg
driver's `fclk` sysfs files if they exist, or refusing to touch the fabric if the clock gate
that Linux's Zynq clock driver uses (SLCR `FPGA0_THR_CNT` bit 0) says it is stopped.
`--no-preflight` skips this.

### Transmit: the pattern players

A pattern is 6000 bits = 300 words of 20 bits, `TXDATA[0]` first on the wire; word `w` holds
bits `20w .. 20w+19` of the file. Each lane plays its pattern from block RAM, word 0 to 299
and round again, with no gap. Lane 0 plays pattern 0; lane 1 plays pattern 1, or pattern 0
when **shared**.

Each pattern has two banks. Software writes the bank that is not playing and then asks for
the other bank (`PAT_CTRL`); the setting `{shared, bank of pattern 1, bank of pattern 0}` is
applied **only when a player's word counter wraps from 299 to 0**. The two lanes run on two
different clocks (the wizard gives each lane its own MMCM when the TX buffer is bypassed), so
lane 0 decides: at word 150 of each pattern it latches the latest request, applies it at its
next wrap, and hands the same setting to lane 1 with a data-plus-toggle handshake; lane 1
applies it at its own next wrap. As long as the lanes are within 150 words of each other,
both switch on the same pattern. `PAT_CTRL` bit 8 (SYNC) restarts both lanes at word 0
(within one word of each other, by their synchronizers); bit 9 does it at the PPS tagger's next frame.

Every write to pattern 0 goes to four memories (lane 0's transmit copy and reference copy,
and the pattern-0 half of lane 1's two), and pattern 1 to lane 1's two: each lane's checker
needs its own copy in its own receive clock. `PAT_ADDR[15:12]` leaves copies out of a write, and `PAT_DATA` read gives any
copy back, so what a lane sends can be turned while its checker keeps the pattern as it was loaded. After configuration every bank holds a
6000-bit stretch of PRBS-15 (seed 0x7FFF for pattern 0, 0x1234 for pattern 1), so the
checkers can lock before software has loaded anything; `dctx.py pattern prbs` reloads it.

### Where the patterns start

A transmitter reset brings each lane's word clock back in one of five places, 4 bits (1.07 ns) apart, against P2C_CLK
(section 9, item 1). Version 3 measures the place and takes it out again:

1. **Measure.** Two patterns last 375 cycles of P2C_CLK. `rtl/pps_tagger.v` counts such a frame with its time tags, and each lane's
   player changes a level whenever word 0 leaves. FCLK0 samples both as data and adds up its cycles from the frame's beginning
   to each start. It comes from another oscillator, so its samples slip against the frame, and the mean over some 20 ms is far
   finer than one 8 ns cycle: the error is about 2 ns over the number of samples slipped (`dctx.py` waits for 64: 31 ps). At
   unlucky ratios of the two clocks it is more, up to 3.2 ps for each ppm between them (computed). The reading has a sign and no border. No pad and no MMCM is used, and TRIG OUT is left as the user set it.
2. **Turn.** `dctx.py` restarts both patterns at a frame, reads where they start, and writes what each lane *sends* turned round by
   that many bits, so that the pattern's bit 0 leaves at the frame's beginning. The pattern repeats without a gap, so
   this is exact. What the checkers *compare with* is not turned: it stays the pattern as it was loaded.
3. **Check.** With the GTP's own loopback on (TX_EN may be low), each checker finds the pattern in the bits that come back, and
   the same meter says when: that is a reading of the bits themselves, through the serializer, the receiver and the
   untouched reference. More than 1.4 bits off, or no lock, and `dctx.py` stops with a message. The receivers are reset twice for it.

`start`, `reset` and `gtloop` do all of it (they are the commands of `dctx.py` that reset a transmitter; `rxsel` and `eyescan` reset
receivers only), and `place` does it without a reset. `pattern load` and `prbs` turn the new pattern by the same bits, both
lanes' copies of pattern 0 each by its own, so `share` and the banks work as before. The gateware keeps the turns in `PLACE` and
clears its bit 31 at any transmitter reset or restart, whoever caused it, and when P2C_CLK's MMCM loses its lock. Then `info`
says `PLACES UNKNOWN`, and `pattern load` loads unturned and says so too. The eye search moves nothing of this.

Things to know:
- **The first `start` of a build sets its zero**: the wiring gives each lane's reading a fraction of a step, which is written to
  `dctx_places.json` beside `dctx.py`, one entry a bitstream (`BUILD`). Keep that file: without it the next start sets a new zero,
  which can be a step away. A new bitstream has a new zero.
- A bank switch is applied at word 0 of the memory, now some bits from the pattern's bit 0 (up to 8 in the simulation; a word or
  two if the clocks' delays on the board differ from it): the period in which it happens has a few bits of the other pattern.
- **TRIG OUT's source `start` marks word 0 of lane 0's memory, which moves by the turn** from one reset to the next. Source
  `frame` stands still against the pattern: use it to compare one start with another on an oscilloscope.
- If FCLK0 and P2C_CLK stand within about 0.05 ppm of their nominal ratio (16:15), nothing slips and nothing can be measured:
  `dctx.py` says so and stops; try again, or `start --unplaced` goes on without. On the bench the two were 29 ppm apart. More than
  150 ppm is refused as a wrong clock.

### When a clock is lost

If the pod's clock stops without notice (power, a synthesizer that locks again), the pattern memories' read clocks go bad while they are read,
and that can damage a pattern (section 9, item 11). A transmit clock whose MMCM loses its lock is as bad: when it comes back, the wizard does not align the
lane again (read from its source), so the pattern would leave at an unknown place. Since 2026-12-25 the source treats both alike:

1. All four memories shut, and a mark stays: `STATUS[11]` when the transceivers' PLL reported "reference lost" (`STATUS[1]`), `STATUS[13]` when a transmit clock's lock
   fell (either MMCM, or the PLL). A lost reference usually sets both; `[13]` alone means that the reference was there, or away too briefly to be reported.
   **From then on each lane sends one 20-bit word over and over, not its pattern, also after the clock is back.** Nothing in the gateware opens the memories again by itself:
   no pattern is an honest failure, a pattern at an unknown place is not.
2. `dctx.py info` says what happened and what to do (`clock loss : the reference WENT AWAY and came back ...`), and `PLACES UNKNOWN, AND NO PATTERN IS SENT`.
   The eye search stops with the same words. `pattern load` still writes: the write side is never shut.
3. **`dctx.py start`** resets, compares all copies, and opens the memories if those that play are equal. `place` does the same without the reset, and
   refuses until the transmitters have been reset (`STATUS[12]`). If a copy differs they stay shut: load that pattern again, then `place`.
4. **`dctx.py watch`** does that by itself, whenever it is needed (section 6).

The marks come *after* the loss, so this is a warning, not a cure: what it cannot catch is in section 9, item 11.

**TX_EN goes low with the mark, and stays low until the patterns have been seen at their place** (since 2026-12-25). A lane that repeats one 20-bit word would else radiate lines at
multiples of 187.5 MHz, with all its power in them.

- `STATUS[14]`, "muted", rises with either mark, and the pin (S4) falls one FCLK0 cycle, 8 ns, later. **The mute follows the mark, so it comes some time after the loss.** Until then the pod sends whatever the disturbed clocks make.
  Measured on the bench, where the reference stops within one cycle: TX_EN low 0.12 to 0.16 us after it. What tells is a transmit MMCM's lock, 0.08 to 0.12 us after the loss; "reference lost"
  comes only after 2.1 to 4.2 us. A reference that drifts or slips, as when a synthesizer locks again, may take much longer to be seen: not measured.
- The request, `IO_CTRL[0]`, never changes. `STATUS[4]` is the level that the FPGA drives. The pMCU's own `STATUS[8]` shows what arrived at the pod.
- The pin rises again by itself, and only if the request is still on, when software writes `CTRL[9]`. The end of the marks alone does not raise it: the memories must be open again before
  the pattern can be checked, and for that time, 0.10 s (measured), nobody knows yet whether it leaves at its place. `start`, `place` and `watch` write `CTRL[9]` after the check has
  passed (with `--unplaced`: after the comparison). If the check fails, TX_EN stays low.
- **`IO_CTRL[1]`, `txen on --force`, overrides the mute** as it overrides the TX-ready interlock: with it the pod radiates through all of this.
- A `start` by hand with TX_EN on and *no* loss is not muted: the pin is low during the reset only, some 11 ms (computed), and the pattern is on the air at an unknown place until
  `start` ends, up to a second. Turn TX_EN on after `start`, not before.

**What the pod does with TX_EN low** (from the schematic; nothing measured, there is no pod):

- Off: both output flip-flops (NB7V52M). TX_EN goes through a level translator to one AND gate a channel, with the pMCU's `FF_EN_A` / `FF_EN_B`; that gate holds the flip-flop's
  asynchronous reset. Q and Q-bar then stand still, so no pattern reaches the balun, and the loopback reads all zeros. The TX LED (D404) goes dark.
- Still running: the FPGA's two lanes into the flip-flops' D inputs, the synthesizer and the fan-out with 3.75 GHz at their clock inputs, REFCLK and P2C_CLK. Band switches, attenuators,
  heaters, the GNSS LNAs and the receive muxes keep their state. The pMCU's half of the enable does not follow TX_EN; it goes low by itself when the synthesizer loses its lock or VIO
  fails (`firmware/src/app.c`), so in those cases the outputs are muted twice.
- What can leak: the data and the 3.75 GHz clock, through a flip-flop held in reset and across the board. No switch behind the flip-flop opens with TX_EN, and the data sheet gives no
  isolation for the reset state. The filter rows stop 3.75 GHz but not what leaks of the data inside their pass bands. [BRINGUP](../docs/BRINGUP.md) steps 3.7 and 6.4 measure both cases.

**What stays unknown on the pod**

| What | Fixed by | Changes when |
|---|---|---|
| From the frame's beginning to the pattern's bit 0 at the output jack, lane 0 | the GTP's delay, the connector and copper, the flip-flop and the RF chain; in the FPGA the meter's wiring | a new bitstream or another Brain-1 (by up to a step or so), the band (its filter), temperature |
| Lane 1 against lane 0, a whole number of bits and a fraction | the same, once for each lane | the same |
| From the PPS edge at the GPSDO to its tag | the cable, the pod's buffer, the ISERDES's input | the cable |
| Which bit of 32 the synthesizer's divider starts on | nothing: SysRefReq is not tied to PPS | **every new lock** (section 9, item 1) |

**The first pod must measure once**, for its bitstream: (a) with an oscilloscope on both output jacks and TRIG OUT on `frame`, the
time from TRIG OUT to a known feature of the pattern on each lane; the difference of the two lanes goes into
`dctx_places.json` as `trim`, in bits, and `start` then brings the lanes together; (b) the PPS at the GPSDO's jack against the
same feature, together with that second's tag: the one constant between the frame phase of `dctx.py pps` and the pattern. And at
every new lock of the synthesizer: the step of SYSREF_DELAY at which the PPS tag changes its eighth, which says by how many bits
(b) has moved.

### Receive: the loopback checker

The pod returns each lane's own bits, retimed. The received stream is the pattern repeated,
starting anywhere: any of the 6000 rotations, and the receiver's 20-bit word boundary falls
wherever its deserializer started. The pattern is not a PRBS, so the checker finds the
alignment by search ([`rtl/lb_checker.v`](rtl/lb_checker.v)):

| State | What happens | Clocks |
|---|---|---|
| HOLD | wait for the receiver (and, after a pattern switch, for the new pattern to fill the loop) | 1024 (16 between retries) |
| CAPTURE | take three received words: a 60-bit window | 3 |
| SEARCH | read the reference pattern once round and compare the window with all 6000 rotations, 20 at a time (one reference word per clock, the 20 bit offsets in parallel). Keep the first match; count the word positions that match. No match: try again against the inverted window (a polarity swap in the loop), then capture again | 2 x 310 |
| ALIGN | turn the match into a running read pointer into the reference | 1 |
| VERIFY | compare 1024 words; more than 16 bit errors means a false or premature match (the CDR still settling): capture again | 1024 |
| LOCKED | compare every word, count bit errors, errored words and words; a block of 1024 words with more than a quarter of its bits wrong (the stream slipped) drops back to HOLD | |

Lock takes about 11 us after the receiver delivers clean data (simulation: 7.5 to 11.2 us
over twelve random alignments), well under the second the eye search can afford. A noisy
start does not matter: garbage windows match nothing, or fail VERIFY, and the checker
captures again. Once locked it tolerates a bad eye: at a 2 % bit error ratio it stays
locked and counts every error.

**The alignment** reported is the pattern bit carried by `RXDATA[0]` of the words that arrive
when the lane's free-running receive word counter (mod 300) is 0: `20 x word + rotation`,
0..5999. It is constant while the loop is undisturbed and moves by one when the flip-flop
starts sampling the neighbouring bit, which happens when the eye search crosses an eye edge.
Nothing else moves it: the receiver's recovered clock takes exactly one bit per bit that
arrives, so a change of delay that the clock recovery follows does not move its word
boundary.

Three properties of the designed patterns (`sim/pattern_A.txt`, `sim/pattern_B.txt`,
`build/pattern_lb_6000.txt`) show up:

- **Pattern A repeats every 3000 bits** (it uses only the even 625 kHz lines), so every
  window matches at two places. The checker reports 2 matches and an alignment that is
  ambiguous by 3000; error counting is unaffected.
- **Pattern B's second half is its first half inverted** (odd lines only), so an inverted
  loop looks exactly like pattern B shifted by 3000 bits. The checker then reports a
  non-inverted lock at alignment + 3000, with no errors.
- **The low-band pattern** (10-250 MHz, rev A's low band; row A, 10-350 MHz, is its rev B successor;
  `sim/LOW_BAND.md` section 7) is not periodic, but
  with its long runs 266 of its 6000 rotations have a 60-bit window that recurs elsewhere
  (and 332 an inverted window that occurs). A capture there can match the wrong place
  first; VERIFY rejects it and the checker captures again, so a lock occasionally takes
  a second attempt (1 in 33 in simulation, test 11). Once locked, alignment and counts are
  right. Its sparse edges are a matter for the receiver, not the checker: section 9,
  item 10.

`dctx.py pattern load` prints a note for each of these, and for any pattern whose longest
run exceeds 31 bits (PRBS-31's, which the bench verified the receiver with).

### PPS time tags

P2C_CLK (117.1875 MHz LVDS on U2/U1, no internal termination: bank 34 is at 3.3 V) drives
an MMCM (VCO 937.5 MHz) that makes the fabric clock `pclk` and, through a BUFIO and a BUFR,
the clocks of a 1:8 DDR ISERDES on the PPS pin (S6, P3; RC2.1's S13, L5): eight samples per P2C_CLK cycle,
1.067 ns apart (937.5 Mb/s, within the -1 grade's 950 Mb/s and BUFIO's 600 MHz). An edge is
taken in cycle *n* when the last sample of cycle *n-1* was low, a sample of cycle *n* is
high, and all of cycle *n+1* is high (so glitches shorter than a cycle are ignored); after
it nothing is taken for 1 ms. Its tag is `8n + i`, `i` being the first high sample: a 64-bit
count of eighths of a cycle since configuration. The interval since the previous edge is
kept too (`PPS_DELTA`, 937,500,000 for one second).

At each edge, each lane's player records, in its own transmit clock (the edge crosses
through a synchronizer, the multi-bit record stays still for a second and is read through
a snapshot): the index of the word on TXDATA, its bank and pattern, and the free-running
transmit word count. The record is taken 7 to 9 words after the edge (simulation, over all
eight phases), so the word on TXDATA at the edge is about `index - 8`, good to a word
(20 bits, 5.3 ns). `dctx.py pps` also prints the edge's position in a frame locked to
P2C_CLK, `(32 x (cycle mod 375) + 4 x eighth) mod 6000` bits, which resolves 4 bits but
has an offset of its own; both should be the same every second. Since version 3 the pattern's
bit 0 leaves at one place of that frame after every `start` ("Where the patterns start"), so the frame phase is the pattern's bit
at the PPS less one constant.

Building with `tcl/build.sh <dir> 0` replaces the ISERDES with a two-flop sampler on
`pclk` (tags in whole 8.5 ns cycles; `INFO` bit 23 says which).

### S lines

RC3's assignment (netlist rc3_9, 2026-12-08; docs/INTERFACES.md section 1, whose last column gives RC2.1's): Pod
layout agent 16 moved the S lines so that each leaves J1 toward where it goes on the board, by routing trials
(docs/LAYOUT.md, "Pod layout agent 16's state"). All are bank 34 at VIO2. Only S11 (L4) and S13 (L5) are
clock-capable (MRCC) and neither port here needs that: the PPS ISERDES takes its clocks from the P2C_CLK MMCM's BUFIO
and BUFR, which reach any bank-34 pin (one clock region, X1Y1), and REF_MON reaches its BUFG through the fabric
(`CLOCK_DEDICATED_ROUTE FALSE`), as it did from RC2.1's P2. S7 (N5) is a VREF pin, a plain I/O at LVCMOS33. S11
did not move.

| Pin (RC3) | Signal | RC2.1 | Here |
|---|---|---|---|
| S4 (P2), pin 19 | TX_EN out | S0 (P1) | low after configuration. `IO_CTRL[0]` asks for it; it goes high only while the GTP PLL is locked, both transmitters are out of reset and no lost clock mutes it (`STATUS[14]`), unless `IO_CTRL[1]` overrides all three |
| S2 (N1), pin 17 | ALERT_N in | S1 (M3) | live level, a sticky flag (cleared by `IO_CTRL[8]`) and a count of falling edges; weak pull-up |
| S11 (L4), pin 26 | `S_PPS_F9P` in | the same | rev B: the ZED-F9P's TIMEPULSE (rev A: a test pad); its level only, in `STATUS[7]` (the second tagger is not built); weak pull-down |
| S9 (N6), pin 24 | `S_RX_SEL` out | S2 (N1) | rev B: `IO_CTRL[16]`, low after configuration (and the pod's 10 k pull-down, R907). Low: the pod's four HD3SS3212s put each flip-flop's loopback tap on its RX pair (U712 into U711 on lane 0, U812 into U811 on lane 1); high: the GNSS samplers, with each tap on a 49.9 ohm dummy. `dctx.py rxsel` (section 6). Drive 4 mA, slow |
| S7 (N5), pin 22 | `S_GNSS_EN` out | S3 (N3) | rev B: `IO_CTRL[17]`, low after configuration. High enables the LP5907 (U901) that makes +2V8_GNSS for the eight LNAs, through 2.2 k / 10 k (R902, R903). `dctx.py gnss` (section 6). Drive 4 mA, slow |
| S8 (N4), pin 23 | REF_MON in | S4 (P2) | round seven (version 2): the GPSDO's reference through U105 on the pod (RC2.1: the LTC6957-1's OUT2; RC3: REF IN's bypass node, the squarer DNP, with C155's speed-up across R149 since rc3_8). It clocks its own Gray counter through a BUFG (N4 is not clock-capable, so the route is through the fabric), constrained to 200 MHz; FCLK0 samples the count, and counts it against FCLK0 and against each PPS (`rtl/refmon_trig.v`): 125 MHz in flight (the drone's LBE-1421; docs/HARNESS.md) or a lab 10 MHz. Not yet run on a board. Weak pull-down, so a pod without it reads absent |
| S12 (M4), pin 27 | TRIG OUT | S5 (R4) | round seven (version 2): from lane 0's transmit clock, the source in `TRIG_CTRL`; to the pod's 74LVC1G17 and the TRIG OUT MMCX |
| S6 (P3), pin 21 | PPS in | S13 (L5) | as above; weak pull-down |

The round-seven lines (the autopilot's TELEM port on S0, S1, S3 and S5; the F9P I2C buses on S13-S16; F9P B's PPS on
S10) are not in the gateware yet. S17 (P7) is not connected on the pod.

### Transceiver controls kept from the bench design

The wizard settings are the bench design's (`tcl/gtp_core.tcl`), with the 117.1875 MHz
reference (the wizard spells it `117.188`) and the TX buffer bypassed, so the transmit
latency is the same after every reset but for the word clock's place (section 9, item 1). Kept: per-lane TX swing (`TXDIFFCTRL`, 253 to
1074 mVppd), pre- and post-cursor emphasis, TX and RX polarity, the GTP's internal loopback
modes and its built-in PRBS generator and checker, the soft resets, PLL lock and reference-
lost status, DRP access, and the eye scan (enabled in the bitstream, as in the bench design),
which here shows the receiver's eye of the flip-flop's output.

**Lane polarity (2026-11-26).** The pod swaps each lane's P and N (TX at its DC blocks, RX at
its mux's common pins) so the lanes run as coupled pairs with no crossing (docs/INTERFACES.md).
The GTP inverts both back: `GT_CTRL_RESET` in `rtl/dctx_top.v` now sets TXPOLARITY [11] and
RXPOLARITY [12] on both lanes, and `sw/dctx.py start` sets them again (`POD_POLARITY`), so a
bitstream built before the change works too. The pattern at the jack, the loopback and the
sampler bits are as before. `sw/test_sw.py` (`LanePolarity`) checks both. The bitstream in
`bitstreams/` was rebuilt with it on 2026-12-01 (section 4).

## 3. Register map

All registers are 32 bits at `0x43C0_0000` + offset (AXI4-Lite, 4 KB decoded).
[`sw/dctx.py`](sw/dctx.py) is the executable version of this table. "W1" bits are pulses:
writing 1 acts once, they read back as 0.

**Global**

| Offset | Name | Access | Contents |
|---|---|---|---|
| `0x000` | `ID` | R | `0x44435458` ("DCTX") |
| `0x004` | `INFO` | R | `[15:0]` line rate in Mb/s (3750), `[19:16]` RX output divider (1), `[20]` TX buffer bypassed, `[21]` RX buffer bypassed (0), `[23]` PPS ISERDES built in, `[31:24]` version (3; 2 before `PLACE`, `BUILD`, `METER` and the readback of the patterns; 1 before REF_MON, TRIG OUT, S_RX_SEL and S_GNSS_EN) |
| `0x008` | `CTRL` | RW | `[0]` TX soft reset, `[1]` RX soft reset (both lanes, the wizard's), `[4]` reset the P2C_CLK MMCM (it also resets itself every 8 ms while unlocked). W1 `[8]` (reads 0): "the copies are compared, forget the loss": clears `STATUS[11]` and `[13]` and opens the memories, but only once a transmitter reset has followed and the clocks have been well since. W1 `[9]` (reads 0): "the patterns are at their place": clears `STATUS[14]`, so that TX_EN may rise; it does nothing while `STATUS[11]` or `[13]` is set, so write it after `[8]`, not with it |
| `0x00C` | `STATUS` | R | `[0]` GTP PLL0 locked, `[1]` PLL0 reference lost, `[2]` P2C_CLK MMCM locked, `[3]` TX ready (PLL0 locked, both TX reset FSMs done), `[4]` TX_EN pin as driven (the request is `IO_CTRL[0]`), `[5]` ALERT_N pin (1 = no alert), `[6]` ALERT_N seen low since cleared, `[7]` S11 (`S_PPS_F9P`), `[8]` `[9]` lane 0 / lane 1 TX MMCM locked, `[10]` REF_MON present (more than 1000 edges in the last gate; version 2), `[11]` the reference went away, `[13]` a transmit clock (either MMCM, or the PLL) lost its lock, while the memories were in use: with either mark they are shut until `CTRL[8]`; `[12]` and no transmitter reset has followed yet (all three since 2026-12-25; 0 in earlier bitstreams); `[14]` one of the two marks has risen and `CTRL[9]` has not followed: TX_EN is held low |
| `0x010` | `IO_CTRL` | RW | `[0]` TX_EN request (S4); `[1]` drive TX_EN without the TX-ready interlock and through the mute, `STATUS[14]`; W1 `[8]` clear the ALERT_N flag (reads 0); `[16]` `S_RX_SEL` (S9): 1 = the pod's RX muxes on the GNSS samplers, 0 = on the loopback taps; `[17]` `S_GNSS_EN` (S7): 1 = +2V8_GNSS (the LNAs) on. `[7:2]`, `[15:9]`, `[31:18]` read 0. All 0 after configuration. **Write it only by read-modify-write of your own bits** (`dctx.io_ctrl_update`): a whole-register write turns off the bits it does not mean to touch. The gateware does not reset the receivers when `[16]` changes: `dctx.py rxsel` does (`CTRL[1]`) |
| `0x014` | `ALERT_COUNT` | R | `[15:0]` ALERT_N falling edges since configuration (one too many, and the flag set after a load, in bitstreams before `rtl/alert_mon.v`) |
| `0x018`, `0x01C` | `FREQ_TX0`, `FREQ_TX1` | R | transmit word clock cycles in one gate |
| `0x020`, `0x024` | `FREQ_RX0`, `FREQ_RX1` | R | recovered word clock cycles in one gate |
| `0x028` | `FREQ_P2C` | R | P2C_CLK (`pclk`) cycles in one gate |
| `0x02C`, `0x030` | `FREQ_GATE`, `FCLK_HZ` | R | gate length in FCLK0 cycles (2^26), nominal FCLK0 (125000000) |
| `0x034` | `TRIG_CTRL` | RW | TRIG OUT on S12, `S_TRIG` (version 2): `[2:0]` source (0 the level `[4]`, 1 lane 0's pattern start, 2 the PPS edge, 3 the eye-search level `[6]`, 4 the PPS tagger's frame, version 3), `[5]` invert, `[31:16]` pulse width in transmit words (5.33 ns); after configuration 0x0020_0001 (the pattern start, 32 words) |
| `0x038` | `FREQ_REFMON` | R | REF_MON (S8, `S_REF_MON`) rising edges in one gate (version 2): Hz = count x `FCLK_HZ` / `FREQ_GATE` |
| `0x040` | `PAT_CTRL` | RW | `[0]` pattern 0 bank, `[1]` pattern 1 bank, `[2]` shared (lane 1 plays pattern 0): applied together at the next pattern boundary. W1 `[8]` SYNC: restart both lanes at word 0 now; W1 `[9]` (version 3) at the PPS tagger's next frame |
| `0x044` | `PAT_STAT` | R | `[2:0]` lane 0's setting in use, `[3]` lane 0 pending, `[6:4]` lane 1's, `[7]` lane 1 pending, `[8]` some lane does not yet play `PAT_CTRL` |
| `0x048` | `PAT_INFO` | R | `[9:0]` words per pattern (300), `[15:10]` bits per word (20) |
| `0x04C` | `PAT_ADDR` | RW | `[8:0]` word, `[9]` bank, `[10]` pattern: where the next `PAT_DATA` goes. Version 3: `[15:12]` copies that a write leaves alone (bit 0 lane 0's sent, 1 lane 1's sent, 2 lane 0's reference, 3 lane 1's reference; 0 writes all), `[17:16]` the copy that a read shows, in the same order |
| `0x050` | `PAT_DATA` | RW | `[19:0]` one word (bit 0 first on the wire); `PAT_ADDR` then increments. Readable since version 3 |
| `0x054` | `PLACE` | RW | version 3, software's note of the turns: `[12:0]` lane 0's in bits, `[28:16]` lane 1's, `[31]` they hold; the gateware clears `[31]` at a transmitter reset or restart, while P2C_CLK's MMCM is not locked, and while `STATUS[11]` or `[13]` is set |
| `0x058` | `BUILD` | R | version 3: the bitstream's own time stamp (USR_ACCESS) |
| `0x060` | `METER` | RW | version 3: a write copies the counts below at the PPS tagger's next frame; `[0]` reads 1 until then |
| `0x064`, `0x068` | `METER_FRAMES`, `METER_T` | R | frames, and FCLK0 cycles, up to that copy; all these counts run from configuration modulo 2^32: take differences |
| `0x070` + `0x10` x *n* | `METER_CH` | R | *n* = 0, 1: word 0 of lane 0, 1 as sent; 2, 3: the 0 of lane 0's, 1's receive word counter (`LB_STAT`'s alignment is the pattern's bit there). `+0`, `+4`: FCLK0 cycles from the frame's rise to the level's rises, to its falls, added up; `+8`: its changes |

**Per lane**, at `0x100` (lane 0) and `0x200` (lane 1)

| Offset | Name | Access | Contents |
|---|---|---|---|
| `+0x00` | `GT_CTRL` | RW | as in the bench design: `[2:0]` LOOPBACK, `[5:3]` TXPRBSSEL, `[8:6]` RXPRBSSEL, `[9]` TXPRBSFORCEERR, `[10]` RXPRBSCNTRESET, `[11]` TXPOLARITY, `[12]` RXPOLARITY, `[13]` RXPMARESET, `[14]` EYESCANRESET, `[19:16]` TXDIFFCTRL (power-up 8: 743 mVppd), `[24:20]` TXPOSTCURSOR, `[29:25]` TXPRECURSOR |
| `+0x04` | `GT_STAT` | R | `[0]` TX FSM done, `[1]` RX FSM done, `[2]` TXRESETDONE, `[3]` RXRESETDONE, `[6:4]` RXBUFSTATUS |
| `+0x08` | `DRP_CMD` | W | `[31]` write, `[24:16]` address, `[15:0]` data: starts one DRP transaction |
| `+0x0C` | `DRP_STAT` | R | `[31]` busy, `[30]` timed out, `[15:0]` read data |
| `+0x10` | `LB_CTRL` | RW | `[0]` checker enable (1 after configuration); W1 `[4]` search again, W1 `[5]` clear the counters |
| `+0x14` | `LB_STAT` | R | `[2:0]` state (0 idle, 1 hold, 2 capture, 3 search, 4 align, 5 verify, 6 locked), `[3]` locked, `[4]` locked to the inverted pattern, `[5]` not locked at some time since the last clear, `[6]` receiver ready, `[15:8]` word positions that matched in the last search, `[28:16]` alignment (0..5999) |
| `+0x18` | `LB_ERR` | R | bit errors counted while locked since clear (saturating) |
| `+0x1C`, `+0x20` | `LB_WORDS_LO`, `_HI` | R | 48-bit count of words checked while locked since clear |
| `+0x24` | `LB_ERRWORDS` | R | words with at least one error |
| `+0x28` | `LB_EVENTS` | R | `[15:0]` lock losses, `[31:16]` search attempts, since clear |
| `+0x2C` | `RX_LIVE` | R | a recent received word |
| `+0x30` | `PRBSERR_WORDS` | R | words flagged by the GTP's built-in PRBS checker (`RXPRBSSEL`) |
| `+0x34` | `TX_STAT` | R | `[8:0]` word on TXDATA, `[10]` its bank, `[11]` its pattern, `[14:12]` setting in use, `[15]` pending |
| `+0x38` | `TX_COUNT` | R | words sent since configuration (wraps at 2^32) |

**PPS**, at `0x300`

| Offset | Name | Access | Contents |
|---|---|---|---|
| `0x300` | `PPS_CTRL` | RW | `[0]` take falling edges; W1 `[8]` clear `PPS_SEQ` and `PPS_DELTA` |
| `0x304` | `PPS_STAT` | R | `[0]` PPS line now, `[1]` ISERDES in use, `[2]` P2C_CLK MMCM locked |
| `0x308` | `PPS_SEQ` | R | edges taken since clear |
| `0x30C`, `0x310` | `PPS_TAG_LO`, `_HI` | R | the last edge: `[63:3]` P2C_CLK cycles since configuration, `[2:0]` eighth of a cycle |
| `0x314` | `PPS_DELTA` | R | interval between the last two edges, in eighths |
| `0x318`, `0x31C` | `PPS_NOW_LO`, `_HI` | R | the P2C_CLK cycle counter now |
| `0x320` | `PPS_TX0` | R | lane 0 at the last edge: `[8:0]` word on TXDATA, `[12]` bank, `[13]` pattern, `[31:28]` captures mod 16 (compare with `PPS_SEQ`) |
| `0x324` | `PPS_TX0_COUNT` | R | lane 0's transmit word count at that capture |
| `0x328`, `0x32C` | `PPS_TX1`, `PPS_TX1_COUNT` | R | the same for lane 1 |
| `0x330` | `PPS_REFMON` | R | REF_MON edges between the last two PPS edges (version 2): 10,000,000 a second from a 10 MHz reference, one count 100 ppb (125,000,000 and 8 ppb from the flight's 125 MHz; not yet seen on a board: REF_MON in section 2) |
| `0x334` | `PPS_REFMON_TOTAL` | R | REF_MON's running count at the last PPS edge: differences over n seconds give 100 / n ppb at 10 MHz (8 / n ppb at 125 MHz) |

Multi-word values come from other clock domains as coherent snapshots, a few microseconds
old. For the PPS registers read `PPS_SEQ` before and after and repeat if it changed
(`dctx.pps_read`).

## 4. Building

```bash
cd ~/pcbs/DroneChirp-TXR/gateware
tcl/build.sh /tmp/dctx_build          # build directory: anywhere with ~5 GB free
```

`build.sh` sources `~/Downloads/Xilinx/Vivado/2024.1/settings64.sh` (override with
`VIVADO_SETTINGS=`), even when another Vivado is first on the PATH (2022.1 is, on the lab
PC); `build.tcl` refuses any version but 2024.1. Without an argument the project goes to
`gateware/build/` (git-ignored); the pod repository's disk is 94 % full (2026-12-08), so build elsewhere.
A build takes about 3 minutes. The script:

1. makes a block design holding only the Zynq PS with Opal Kelly's settings (FCLK0 125 MHz,
   an AXI4-Lite port at `0x43C0_0000`), exactly as the bench design does;
2. generates the transceiver core and checks that the wizard chose N1 = 4, N2 = 4, M = 1,
   D = 1 (`GTP_CORE` lines in the log);
3. checks lane 1's receiver clock: the bench design had to patch the wizard's clock module
   so that lane 1 runs on its own recovered clock. In this configuration (TX buffer
   bypassed, RX buffer on) the module Vivado 2024.1 generates already does that; the script
   patches only if needed, stops if neither form is there, and checks the routed design
   either way;
4. synthesises, places and routes, writes timing, utilization, clock and CDC reports into
   the build directory, prints where the clocking primitives landed, and **stops without
   copying the bitstream if timing is not met**;
5. copies `dctx_3g75.bit` and `.hwh` into `bitstreams/`.

The result of the build in `bitstreams/` (2026-12-26 06:37-06:40, Vivado 2024.1, for RC3's S lines; the sources of commit 859ae1a; reports in `build/dctx_3g75_v3/`). A build of the same
sources the evening before gave the same bitstream but for the date, the time stamp inside (`BUILD`) and the checksum:

| | |
|---|---|
| Worst setup slack (WNS) | **+0.181 ns**, in lane 1's receive clock (187.5 MHz, 5.333 ns) |
| Worst hold slack (WHS) | **+0.033 ns**, in lane 0's receive clock |
| Per clock (setup / hold slack) | FCLK0 +0.403 / +0.040; lane 0 TX +0.644 / +0.083; lane 1 TX +0.722 / +0.068; lane 0 RX +0.197 / +0.033; lane 1 RX +0.181 / +0.041; P2C_CLK (`pclk`) +2.956 / +0.119; ISERDES CLKDIV (BUFR) to `pclk` +5.849 / +0.195; REF_MON (200 MHz) +1.376 / +0.248, its Gray count into FCLK0 (4 ns datapath limit) +2.648 |
| Pins (read back from the routed design) | `s_tx_en` P2 (S4), `s_alert_n` N1 (S2), `s_pps_f9p` L4 (S11), `s_rx_sel` N6 (S9), `s_gnss_en` N5 (S7, IO_L19N_T3_VREF_34), `s_ref_mon` N4 (S8), `s_trig` M4 (S12), `s_pps` P3 (S6): all bank 34, LVCMOS33, clock region X1Y1 |
| PPS ISERDES | at P3's ILOGIC (ILOGIC_X1Y64), its BUFIO at BUFIO_X1Y5 and BUFR at BUFR_X1Y5, the P2C_CLK MMCM at MMCME2_ADV_X1Y1 |
| REF_MON | N4's IBUF through the fabric to its BUFG at BUFGCTRL_X0Y3 (DRC PLCK-12, the expected warning for `CLOCK_DEDICATED_ROUTE FALSE`) |
| LUTs | 4686 of 34400 (13.6 %) |
| Registers | 8919 of 68800 (13.0 %) |
| Block RAM | 5 of 72 tiles; the read enable of each pattern memory comes from the gate's flip-flop (read back) |
| Clocking | 3 of 3 MMCMs (two the wizard's, at X1Y2 and X0Y0; P2C_CLK's at X1Y1), 9 of 32 BUFGs, 1 BUFIO, 1 BUFR |
| I/O | 18 bonded pins, 1 ILOGIC (the ISERDES at P3), 2 GTPE2_CHANNELs (X0Y0, X0Y1) |
| Checks | no critical warnings; routed DRC: PLCK-12 (above), 2 REQP-1577 (below), 4 REQP-1839 and 2 REQP-1840 (section 9, item 11), warnings only |
| Build time | 3.5 minutes on the lab PC (`nice -n 15`, `general.maxThreads` 4, 4 jobs) |

The build before it: 2026-12-08 22:15, version 2, for RC3's S lines (WNS +0.314 ns, WHS +0.025 ns, REF_MON +1.354 ns, 4159 LUTs, 7863 registers; `build/dctx_3g75_rc3_9/`).
Earlier builds, for RC2.1's S lines: 2026-12-01 22:07 (REF_MON in its own clock; WNS +0.378 ns, WHS +0.037 ns,
REF_MON +1.171 ns; ISERDES at L5; reports in `build/dctx_3g75_refmon125/`) and 2026-12-01 19:49 (REF_MON sampled
in FCLK0; WNS +0.295 ns in lane 1's receive clock, WHS +0.020 ns in FCLK0, 4110 LUTs, 7738 registers, 8 BUFGs;
`build/dctx_3g75_20261201/`; 8.5 minutes under load with 4 threads).

The build of 2026-11-22 (version 1, before the lane polarity, S_RX_SEL, S_GNSS_EN, REF_MON and TRIG OUT) had WNS
+0.363 ns and WHS +0.052 ns, 3953 LUTs and 7444 registers. Its bitstream left S_RX_SEL and S_GNSS_EN (RC2.1's S2 and
S3) undriven, so the pod's pull-downs held it in loopback with the LNAs off; `dctx.py rxsel` and `gnss` say so if
they meet it (IO_CTRL reads back 0 there).

To cap Vivado's threads on a shared machine without touching `build.tcl`, point `VIVADO_SETTINGS` at a script
that sources the real `settings64.sh` and puts a `vivado` wrapper first on the PATH; the wrapper sources a
two-line Tcl file (`set_param general.maxThreads 4`, then `source .../tcl/build.tcl`) in place of `build.tcl`.
Vivado copies the parameter into every run script it writes (checked in `synth_1` and the IP runs). The three
files used on 2026-12-01 are in `build/dctx_3g75_20261201/shim/`; those of 2026-12-08 (`maxThreads 8`, the
implementation's log confirms 8 threads) in `build/dctx_3g75_rc3_9/shim/`, with `started.txt` saying how it was run.

The first build missed timing by 0.30 ns in the checkers (the 16-bit error-sum adder, the
threshold compare and the state machine in one 5.33 ns clock); latching each block's sum
and judging it two clocks later fixed it. Warnings worth knowing: DRC REQP-1577 (the
P2C_CLK MMCM's outputs drive different buffer types: BUFIO, BUFG, BUFR; the crossing that
matters, CLKDIV to `pclk`, is timed above), and `report_cdc`'s criticals, which are the
PPS pin into the ISERDES (an asynchronous input, by design) and the GTP's reset-done
outputs reaching both the wizard's synchronizers and this design's (status levels).

## 5. Simulation

```console
$ tb/run_tests.sh
prbs0      300 words; 60-bit windows repeated: 0, inverse present: 0
prbs1      300 words; 60-bit windows repeated: 0, inverse present: 0
designed   300 words; 60-bit windows repeated: 0, inverse present: 0
pat_a      300 words; 60-bit windows repeated: 6000, inverse present: 0
pat_b      300 words; 60-bit windows repeated: 0, inverse present: 6000
pat_lb     300 words; 60-bit windows repeated: 266, inverse present: 332
tb_lb_checker: PASS
tb_pattern_switch: PASS
tb_pps_tagger: PASS
tb_refmon_trig: PASS
tb_mem_gate: PASS
tb_alert_mon: PASS
tb_start_meter: PASS
top_places: PASS
$ python3 sw/test_sw.py
................................................................
Ran 80 tests in 0.84s
OK
```

`tb/gen_mem.py` packs `sim/designed_6000.txt`, `pattern_A.txt`, `pattern_B.txt`,
`build/pattern_lb_6000.txt` (a build product git ignores; a PRBS stand-in replaces any file
that is missing) and the power-up PRBS with the same function `dctx.py` uses, so the tests also check that software
and gateware agree on the bit order. Logs are in `tb/out/`.

**`tb_lb_checker.v`** runs the real player and memories into a bit-level channel model that
can delay by any number of bits (so any rotation and any word slip), send noise while "the
CDR settles", invert, drop a bit, add single errors, bursts or random noise. The transmit
and receive clocks have the same period and unrelated phases. The channel remembers which
pattern bit each bit is, so the reported alignment is checked exactly.

| Test | Result |
|---|---|
| Power-up pattern, 1500 noise words first | locked 16.1 us after the receiver was ready, 8.0 us of it noise (the first capture was noise and failed; the second locked); alignment exact; 20000 clean words, no errors |
| 37 single-bit errors and a 3-bit burst | 40 bit errors and 38 errored words counted, exactly |
| 12 random delays (300-12300 bits) after 200-1000 noise words | all locked 7.5-11.2 us after the noise ended, alignment exact every time, no errors |
| Designed pattern loaded into bank 1, then switched | the checker followed the switch by itself, re-locked 12.7 us after the transmitter switched, no errors |
| Inverted loop | locked as inverted, no errors |
| One bit dropped (an eye edge crossed) | one loss counted, re-locked at alignment + 1 |
| Pattern A | 2 matching positions, no errors |
| Pattern B through an inverted loop | locked non-inverted at alignment + 3000, no errors (as explained above) |
| Random noise at 1e-4 | 95 injected, 95 counted, no loss |
| Random noise at 2 % | stays locked; 8071 injected in the window, 8078 counted (the difference is errors in the pipeline at the clear) |
| Low-band pattern (`build/pattern_lb_6000.txt`), 30 random delays and 3 through an inverted loop | all locked, alignment and polarity exact, no errors; 1 of 33 took a second capture (11.6 us, that one 18.9 us, after the noise). The channel is ideal: this tests the search, not the CDR (section 9, item 10) |
| Dead line (all zeros) | never locks |

**`tb_pattern_switch.v`** runs both players on two clocks of the same period and different
phase, cuts each lane's TXDATA into 300-word chunks from its first word 0, and requires
every chunk to be exactly one known pattern (a switch mid-pattern, a gap or a repeated word
would match nothing): 73 chunks per lane, all whole. It switches pattern 0, then pattern 1
alone (lane 0 unaffected), shares, switches while shared (both lanes at the same chunk),
makes twelve switches at random moments (all coherent, shared lanes identical in every
chunk), unshares, and restarts both lanes with SYNC (3.4 ns apart, under a word).

**`tb_mem_gate.v`** puts four memories behind the gate, two on transmit clocks and two on recovered clocks, and makes the clocks go bad 1 to 6
clocks after a reset goes out. 600 transmitter resets, 150 for each way the recovered clock can behave meanwhile: right, at 30 MHz, standing low,
standing high. Every enable must be off before the reset goes out (the margin was 245, 189, 56 and 56 ns), must never fall beside a running clock, and must come back
in order: the copies that are sent first. Then resets of the receivers alone and of both, 100 references that go away, 100 transmit clocks that lose their lock (some for one clock only), another loss between the reset and
software's word, that word at the wrong moment; and that TX_EN's mute rises in the clock of either mark and ends with software's second word only, also when a loss one clock long falls into the clock of that word. 31 faults planted in `mem_gate.v` are each seen. **The gate of commit 6f353aa fails 29 of these checks**, those on the mute that it does not have among them (`tb/old_gate.sh`): it left the checkers' memories open at
every one of the 600 resets, because it shut them only when the PLL's lock fell, and it did nothing about a lost reference.
The model lets the clocks go bad before that lock falls, which is harsher than the chip was: there the old gate let nothing through in 48576 resets.
In the 100 lost references 2713 bad edges met an enable that was still on, all before the flag had risen (the model's flag comes up to 0.5 us late), and 233 in the 100 lost locks: the gate cannot prevent those.

**`top_places.py`** runs the real `sw/dctx.py` against the pod's whole top level (Verilator; the wizard core, the MMCMs and the ISERDES
are stand-ins, `bringup/brain1_bare/tb/`). The transceivers' stand-in works bit by bit and brings each lane's word clock back in a
chosen one of the five places. Judged is the serial line. On version 2 it fails: the patterns leave somewhere else after every
reset, and the lanes up to 16 bits apart. On version 3 six resets with all five places on each lane leave both patterns at one bit.
Then: new patterns, `share`, the banks, `gtloop`, a pattern of 3000 bits, the eye search's step with TX_EN on, a reset that
`dctx.py` did not make (it says UNKNOWN), one damaged word in each of the four copies (it stops), another build's zero, a trim. And a reference that goes away: noted, both lanes without
a pattern until `start`, what `info` says, `place` refused before a reset, a damaged copy that keeps them shut; the same for one transmit clock that loses its lock.
Then **`dctx.py watch`** at work: a reference away for 0.4 s and one for 10 ms, a transmit clock, each mended and both patterns back at their bit; TX_EN off stays off and on stays on; a
damaged copy, at which it gives up; the same damage with `--reload`, mended, and with a wrong file, refused. The pin itself is watched from outside: it falls within a microsecond of each loss in this model,
is low while the places are checked, rises once after each loss with both patterns at their place, and never when that check fails. The source of 6f353aa fails there too.

**`tb_pps_tagger.v`** uses a behavioural 8x sampler, P2C_CLK at 32 bit times a cycle and
two transmit clocks at 20 (8 words per 5 cycles, as on the board). 24 edges a scaled-down
"second" apart, each 377 ps later in its cycle than the last: every edge tagged once, the
tag always equal to the first high sample plus a constant (all eight eighths produced), the
interval register exact, each lane's capture count spaced by 1.6 words per cycle, the
capture landing 7 to 9 words after the edge. A 4 ns glitch and ringing inside the hold-off
are ignored; falling-edge mode, clear, and the flip-flop (no ISERDES) mode work.

Not simulated: the Xilinx primitives themselves (wizard core, MMCMs, ISERDES, BUFIO/BUFR): `top_places.py` has stand-ins for them.

## 6. On the Brain-1

As for the bench design (its README section 2): the stock Opal Kelly image, root over
SSH, Python 3.5 with numpy, `scp -O`. SmartVIO must list the pod on Port B
(`smartvio -j /dev/i2c-1`) and set VIO2 to 3.3 V (section 9).

```bash
scp -O bitstreams/dctx_3g75.bit sw/*.py ../sim/pattern_A.txt ../sim/pattern_B.txt root@<board>:dctx/
ssh root@<board>
cd dctx
cat dctx_3g75.bit > /dev/xdevcfg
python3 dctx.py info                # clocks, locks, lanes, TX_EN, ALERT_N, patterns, loopback, PPS
python3 dctx.py start               # transceiver reset, both patterns in their place, re-acquire, clear
python3 dctx.py place --show        # where they start now
python3 dctx.py pattern load pattern_A.txt -p 0
python3 dctx.py pattern load pattern_B.txt -p 1
python3 dctx.py txen on --pod       # TX_EN, and the pMCU's output enable over I2C
python3 eye_search.py               # centre the flip-flops (section 7)
python3 dctx.py loopback -t 10      # 10 s of error counting on both lanes
python3 dctx.py pps -n 5
python3 dctx.py band                # the pod's filters: A on row C, B on row D after power-up
python3 dctx.py band A A            # channel A on row A, 10-350 MHz
python3 dctx.py band both C         # A, B or both; rows A, B, C or D
python3 dctx.py pod                 # the pod's telemetry (I2C only)
python3 dctx.py pod atten both 0    # both attenuators at 0 dB (0-31.75 dB in 0.25 dB steps)
python3 dctx.py pod heaters on      # the heaters, at the set point (pod setpoint 65, with the outputs off); off again: heaters off
python3 dctx.py info --pod          # the FPGA's status, then the pod's
python3 dctx.py gnss on --pod       # S_GNSS_EN (S7) high: +2V8_GNSS on; reads the rail back over I2C
python3 dctx.py rxsel gnss          # S7 high if it is not, S9 (RX_SEL) high, RX soft reset: the receivers take the samplers
python3 dctx.py rxsel loopback      # S9 low, RX soft reset, both checkers search again and are cleared
python3 dctx.py gnss off            # S7 low: the LNAs off
```

**The RX mode and the GNSS LNAs** (rev B; `IO_CTRL[16]` and `[17]`). `rxsel gnss` follows
docs/gnss_timing/GATEWARE.md 1.1, step 2: S_GNSS_EN (S7) high first (unless `--no-gnss-en`, or it is already high),
2 ms for +2V8_GNSS and the LNAs (the LP5907's turn-on is 150 us at most, the BGA524N6's settling 8 us), then
S_RX_SEL (S9) high, then an RX soft reset of both lanes (`CTRL[1]` alone), because the source behind the muxes
changed: each CDR relocks on its sampler and the receive word boundary is new. The transmit side is not touched:
with TX and RX both on PLL0 the wizard's RX reset machine does not reset the PLL, and it has no MMCM to reset (the
RX buffer is on), so TX_EN, the patterns and the transmit word phase carry on. `rxsel loopback` lowers S_RX_SEL,
resets the receivers the same way, and makes both checkers search again; it leaves S_GNSS_EN as it is. `gnss on|off`
moves S_GNSS_EN alone (the "front end alive" test of GATEWARE.md 4.2). `rxsel` or `gnss` with no argument, and
`info`, show both lines. Every command changes only its own bits of `IO_CTRL`, so `txen` keeps S_RX_SEL and
S_GNSS_EN, and `rxsel` and `gnss` keep TX_EN. `eye_search.py` refuses to run with S_RX_SEL high (it would see
sampler bits, not the loopback). With S_RX_SEL high the loopback checkers see the samplers' random bits and stay in
`search`; that is expected. The bitstream of 2026-11-22 (version 1) reads `IO_CTRL[16:17]` as 0, and the two
commands stop with a message.

`pod` reads the pMCU's register block (0x4000-0x407F) in four aligned 32-byte reads and prints
every rail's voltage and current (+5V, +3V3_PLL, +3V3_RF, +2V5_CML, the 3.3 V input; VIO),
+2V8_GNSS, the pod's input power, the four loop sensors and the four TMP1075s, the heaters'
powers and currents, the detectors and attenuators, the PLL's state, the bands, and STATUS,
FAULTS and ALERT_LATCH decoded (INTERFACES.md 3.2 and 3.6); then whether the 85 C cut-off is in every
sensor (`TMP117_EEPROM`) and the sensors' block at 0x4200 (SENS_FAULTS, SENS_INFO, SENS_ALARM, Vtune, DET_REF,
DET_CLK, U514, U515). `pod heaters`, `setpoint`, `atten`, `autostart`, `identify`, `fire-watchdog` and `park-pod` act
first and print the same afterwards. A reading whose chip is missing or
failed prints as "no reading" (the register holds 8000h).

The four filter rows per channel (rev B, `gen/bank.py`; INTERFACES.md 3.6) are row A 10-350 MHz,
row B 200-1100 MHz, row C 900-1875 MHz with GNSS L1 stopped and row D 200-1500 MHz with GNSS L1
20 dB down or more. Before the pMCU runs, the pulls hold channel A on row C and channel B on row D,
so both stop L1. (Rev A's four were high 300-1500, low 10-250, L 650-1950 and broadband
10-1875 MHz; `dctx.py band` takes the row letters now.) `band` talks only to the pMCU over I2C (INTERFACES.md 3.6, `BAND`
at sub-address 0x405A, a 2-bit code a channel, the same codes on both channels: the pMCU maps
them to each channel's own switch levels), so it works with no design loaded. It reads
`BAND` back and waits until `BAND_DRIVEN` (0x405C) shows the switches' control lines moved.
The pMCU mutes the channel for 40 us around the switch (INTERFACES.md 3.1), so the changed
lane's loopback loses lock and re-acquires: clear before counting.

What `info` should show with a working pod: PLL0 LOCKED, both TX MMCMs locked, P2C_CLK
MMCM locked at 117.1875 MHz, both TXUSRCLK and RXUSRCLK at 187.5 MHz, `TXUSRCLK / P2C_CLK =
1.600000` (both come from the pod's one VCO; anything else is a wrong reference), and, with
TX_EN on and the eye centred, both loops `locked` with no errors. With the flip-flops muted
the receivers see all zeros and the checkers stay in `search`.

Other commands: `pattern prbs|share on|off|status`, `loopback --relock|--clear`,
`tx -l N --diff/--post/--pre/--txpol/--rxpol`, `gtloop off|pma|pcs|...` (the GTP's internal
loopbacks, to take the pod out of the path), `eyescan -l N -o eye.csv` (the receiver's
statistical eye over the DRP, as in the bench design; the bench's `plot_eye.py` reads the
CSV), `drp`, `rd`, `wr`. Each takes `-h`. A PYNQ notebook can use the same classes with
`dctx.Regs(mmio=pynq.MMIO(0x43C00000, 0x1000))`; that was not tried.

### `dctx.py watch`: a lost clock mended without anybody there

`python3 dctx.py watch --log watch.log` stays and looks at `STATUS` five times a second (`--every`). When a clock was lost (section 2, "When a clock is lost") it waits until
the reference has been back for 0.25 s without a break (`--steady`), does what `start` does with the banks, sharing, loopback, polarity and swing as they are, and writes one line:

    2026-12-26T05:46:43Z  up 16860.41 s  THE REFERENCE WENT AWAY: no pattern for 1.46 to 1.66 s; in its place on both lanes: turned by 8 and -8 bits; ...
    Before, the reference went away: every pattern that plays compared equal, and the memories are open again; try 1

(one line in the log; from the simulation.) The two times are the least and the most, because the loss came somewhere between two looks; they end when the pattern has been checked and TX_EN may rise. The other kind reads `A TRANSMIT CLOCK LOST ITS LOCK`.

- **It never writes TX_EN's register.** Off stays off. If TX_EN was requested it stays so: the gateware lowers the pin at the loss, and `watch` lets it rise when it has seen both patterns at their place (section 2). A try that fails leaves it low.
- **It gives up** after five failed tries (`--tries`), says why, and ends with code 3. At a damaged pattern it does so at once, since no reset mends that: load the pattern, `start`, `watch`.
  1 loss in 416 left damage on the bench with the older gate, so an unattended channel can stay without its pattern for good, unless it has the files:
- **`--reload FILE_A FILE_B`** names the files that patterns 0 and 1 were loaded from. When the copies differ after a loss, `watch` writes the damaged pattern again from its file, into the bank
  where it was, compares, and goes on. The line says so: `THE LOSS DAMAGED A PATTERN: pattern 0, bank 1, in 1 of its 4 copies, WRITTEN AGAIN from pattern_A.txt`. It does this once a loss; damaged
  again in the same recovery, it gives up. It writes only when one of the copies still holds what the file holds: nothing else shows that it is the pattern that played. For the same reason it does not begin
  when a file is not what plays now. The files are read once, at the start. A pattern in a bank that does not play is named, not written. Off by default.
- If the last try had opened the memories
  but the pattern was not found in its place, it leaves the transmitters in reset: no pattern rather than one at an unknown place. A clock lost again during a try does not count as a failure.
- SIGINT and SIGTERM end it (code 0) after the try that has begun, a few seconds at most. A loss that lasts is reported after 10 s, 100 s and so on.
- `start`, `reset`, `place`, `pattern`, `gtloop`, `rxsel`, `eyescan` and `eye_search.py` take a lock (`/tmp/dctx.lock`) that `watch` takes for each try, so the two never reset the transceivers
  at once: `watch` waits for them, they wait up to 10 s for it. `rd` and `wr` take none.
- If the places are lost with no clock loss noted (P2C_CLK's MMCM alone, or a reset by hand) it says so once and does nothing: the patterns play on.
- **"In its place" is the place in P2C_CLK's frame, not against PPS.** If the pod's synthesizer locked again, the pattern stands any whole number of bits (267 ps each) from where it was against PPS
  (section 9, item 1). After such a loss a timing calibration no longer holds, and the log line is the only sign of it on the FPGA's side; the pMCU latches a lost lock too.
- **It mends the FPGA's side only.** A pod that lost its power comes back with its own defaults (output enable, SYSREF_DELAY, bands, attenuators), and nothing here sets those again.
- It cannot see what the marks cannot see (section 9, item 11), and it does nothing before the first good `start` after a load.

**What a loss costs** (measured on a Brain-1 on 2026-12-26, 40 losses, with counters in the FPGA; [`RESULTS.md`](bringup/brain1_bare/RESULTS.md) section 7): 1.15 to 1.35 s without a pattern on the air for a loss of 1 ms, 1.25 to 1.34 s for
100 ms, 2.15 to 2.17 s for 1 s; 0.5 to 0.6 s more when a pattern had to be written again. Why so long: the time without a pattern on the air is the loss itself, plus 0.25 s for `--steady`, plus about 0.9 s from the reset until the patterns are checked and TX_EN may rise; a loss shorter than
0.2 s also waits up to that long to be noticed. So **1.1 to 1.4 s for a short loss, and its own length plus 1.2 s for a longer one**. Nearly all of the 0.9 s is Python that reads and compares twelve copies.

**At boot.** The Brain-1's stock Linux starts things from `/etc/init.d` and has no systemd (its process list, seen 2026-12-25), so [`sw/boot/dctx-watch.init`](sw/boot/dctx-watch.init) is the example for it;
[`sw/boot/dctx-watch.service`](sw/boot/dctx-watch.service) is a unit file for a system that has it. Both load the bitstream, repeat `start` until the pod's clock is there, load the two patterns and
go over to `watch`, without `--reload` unless you add it. Neither turns TX_EN on. Nothing installs them, and no Brain-1 has run them; the first was tried on a PC with a stand-in for `dctx.py`. Before use:

- The bitstream must be version 3, as `bitstreams/` holds since 2026-12-26: `watch` refuses version 2. SmartVIO must have set VIO2 to 3.3 V before it is loaded.
- The folder must survive a power cycle: it holds `dctx_places.json`, the zero of this build. Whether the stock image keeps `/opt` was not looked at.
- **Set the clock first.** The board's clock was hours off on 2026-12-25 and nothing sets it. The lines carry the time since power-up beside UTC for that reason.

## 7. The eye search

The pod's LMX2572 delays the 117.1875 MHz reference against the 3.75 GHz bit clock in about
5 ps steps (`SYSREF_DELAY`, 0-200). That moves the GTP's bits against the flip-flops' clock.
[`sw/eye_search.py`](sw/eye_search.py) writes each delay over I2C (`/dev/i2c-1`, address
0x31, sub-address `0x400E`, two bytes little-endian, read back to confirm), waits 20 ms,
makes both checkers search again, clears them, counts for 0.1 s (3.75 x 10^8 bits per lane)
and calls a step good on a lane when that lane stayed locked, checked words and counted no
error. It then sets the middle of the widest run of steps good on every selected lane,
counts there for 2 s, and reports:

```text
steps (one character each, '.' no errors, 'x' errors, '?' not locked):
  lane 0  ????...........xx?????????...........x??...
          error-free windows: 4-14 (11 steps), 26-36 (11 steps), ...
          alignments seen where error-free: 1742, 1743, 1744, 1745
```

(an illustration of the format, not a measurement). The alignment moving by one from window
to window is the flip-flop taking the neighbouring bit, which also tells you the search saw
real eye edges. `--lanes 0` searches one lane, `--dry-run` restores the starting delay,
`--csv` keeps every step, `--enable` turns TX_EN and the pod's output enable on first. With
the defaults a search takes about 30 s.

PLAN.md expects a window of about 86 ps (17 steps) per eye, and the 1000 ps range spans 3.75
bit times, so three or four windows.

Search with a transition-rich pattern loaded: the power-up PRBS or a high-band pattern, not a
low-band one, whose edges are sparse (`sim/LOW_BAND.md` section 5 says the same; section 9,
item 10 here). The band select itself does not matter: the loopback taps are ahead of the
switches.

## 8. What was verified and what was not

| | |
|---|---|
| Verified in simulation | the loopback checker (lock on any rotation and word slip, through noise, inversion, slips, exact error counts, and on the low-band pattern through an ideal channel); pattern switching on boundaries on both lanes with unrelated clocks; PPS tags, interval, hold-off, glitch rejection, and the TX-side captures; **the memories shut before a transmitter reset on both sides, and by a lost reference or transmit clock, with `dctx.py`'s part in it and `watch`** (since 2026-12-26 on the bench too: see its row below) |
| Verified by the build | the wizard's PLL settings for 117.1875 MHz; each lane's receiver on its own recovered clock; the P2C_CLK clocking (MMCM in the CMT beside bank 34, BUFIO and BUFR in its region, the ISERDES at P3 since RC3's pins, L5 before); timing met in every domain; the RAMs mapped to block RAM with the power-up contents |
| Verified on the PC | the tools' packing, window choice, I2C byte layout and command code paths against fakes |
| **Measured on a bare Brain-1** (2026-12-25; reference 125 MHz with other dividers, the same 1.875 GHz PLL and 3.75 Gb/s; at the end also the design's own dividers from 117.1875 MHz made in the chip; loopback inside the GTP; no pod) | no wrong bit in 1.13e12 bits a lane; 100 bank switches; the low-band pattern with the clock recovery not held; the eye inside the chip; TX_EN's interlock; REF_MON and TRIG OUT; the ISERDES's bit order; the PPS tags against a second path (0.30 eighths rms); the places of both lanes after hundreds of resets, and their cure by `dctx.py` itself: 200 resets, both patterns at one place each time, lane 1 after lane 0 within 32 ps rms and 87 ps at most; damage of the pattern memories by resets, the clock that does it, and its cure. **On 2026-12-26 a lost clock:** the memories shut 0.09 to 0.13 us and TX_EN low 0.12 to 0.16 us after the reference stops, no damage in 4800 losses (23 times in 4800 without the gate), and `dctx.py watch` back at work in 1.15 to 1.35 s. [`RESULTS.md`](bringup/brain1_bare/RESULTS.md) |
| **Not verified at all** | anything with a pod: the GTP on a 117.1875 MHz reference at its own pins, the loopback through a real flip-flop, P2C_CLK at its pins (its quality without termination at the FPGA; the bench made it inside the FPGA), the S lines with something on them, the I2C protocol against the real pMCU firmware, `dctx.py`'s own FCLK0 check, the PPS path against real GPS |

First things to check on hardware, in order: `dctx.py info` with the pod's clocks (both MMCMs
lock, 1.600000 ratio); `gtloop pma` with `loopback` (the checkers lock with the pod out of the
path: that tests the checker on real silicon); then the real loop with TX_EN on; then
`eye_search.py`; then the PPS with a GPSDO.

## 9. Open questions and risks

1. **Each lane's TXUSRCLK can lock in one of five phases.** With the TX buffer bypassed the
   wizard makes each lane's 187.5 MHz from the 117.1875 MHz reference with its own MMCM
   (x 32 / 5 / 4). The ratio is 8:5, so an MMCM can lock with its output edges on any of
   five positions against the reference, 1.07 ns (4 bits) apart, chosen afresh at each MMCM
   reset. TX phase alignment then puts the serializer's word boundary there.
   **Measured on 2026-12-25 on a bare Brain-1, without the pod**, in two bench builds
   ([`RESULTS.md`](bringup/brain1_bare/RESULTS.md) section 3). With a 125 MHz reference and other dividers the ratio is 3:2
   and there are two positions, 2.67 ns apart. With this design's dividers, from 117.1875 MHz made inside the chip, there are the
   five, 1.07 ns apart, in 100 resets each of them for either lane, not equally often. Each lane chooses for itself, and the
   bits go with the word clock to 12 ps.
   So after a transmitter reset (or a reconfiguration):
   - one lane's pattern is 0, 4, 8, 12 or 16 bits later against PPS than it might have been: 0 to 4.27 ns, 230 degrees a step
     at 600 MHz. Its spectrum does not change. `dctx.py pps` gives whole words (5.33 ns) and **does not resolve it**;
   - the two lanes differ by 0, +-4 or +-8 bits, a new one each time, so a polarization made from both channels is wrong until
     it is known. Version 2 of the design does not report it.
   - The flip-flop's sampling phase within a bit should not change (on the bench each lane's bits kept their place in the bit
     to 12 ps rms), so the eye search result should survive.
   **A new lock of the synthesizer moves the pattern too, by any whole number of bits** (267 ps each; found by reading,
   2026-12-24, not measured). The 3.75 GHz itself comes back in the same phase, being 30 times the reference. The
   117.1875 MHz is the 3.75 GHz divided by 32, by a divider that starts when the pMCU raises SysRefReq, and nothing ties that
   moment to PPS. The PPS tag has steps of 4 bits, so it does not show which bit. What can, with no change to the
   board: step SYSREF_DELAY (5 ps a step, P2C_CLK moves with it) and note at which step the PPS edge changes its eighth.
   Within one lock, nothing of this moves: do not reset, re-lock or write REF_HZ between a calibration and the flight, or
   treat the delay as unknown by whole bits. A lost lock is latched in the pod's alert register.
   **Cured since version 3 (source 2026-12-25, shipped bitstream 2026-12-26).** The design measures where
   each lane's pattern starts in the PPS tagger's frame (`rtl/start_meter.v`), and `dctx.py` turns what each lane sends by the
   bits it read, so that the pattern leaves at the same place after every reset (section 2, "Where the patterns start").
   Simulated on the whole top level with the real `dctx.py`, and **measured in the bench build: 200 resets, all 25 pairs of places seen, the
   patterns at one place each time** ([`RESULTS.md`](bringup/brain1_bare/RESULTS.md) section 3; the pod's own clocks are still to be tried). The other way,
   resetting until both lanes happen to stand right, was tried on the bench: 100 of 100 with two places, 39 of 40 with five
   (31 resets on average). It is not used.
   **What stays unknown, and what the first pod must measure once, is the list in section 2.**
   **One TXUSRCLK for both lanes** with the wizard's multi-lane phase alignment was tried too and is worse: the lanes no
   longer jump, but lane 1's bits then lie anywhere within +-130 ps after each reset, a whole bit, so the eye search would not
   survive a reset. Lane 0's jumps against PPS stay. A 16-bit datapath (234.375 MHz = 2 x 117.1875, an integer ratio;
   6000 bits = 375 words; the bench's `lowlat16` build met timing at that clock) would remove the choice; not tried.
2. **One delay knob for two flip-flops.** `SYSREF_DELAY` moves both lanes. The eye search
   takes the intersection of the two lanes' windows; if the lanes' bits reach their
   flip-flops at different fractions of a bit (GTP lane-to-lane skew, up to 500 ps in
   DS187; pod trace mismatch; the Brain-1's TX0/TX1 routes match to 0.05 mm), the common
   window shrinks or vanishes. `eye_search.py` prints each lane's windows so this is
   visible. A per-lane trim would need the GTP's TX phase interpolator (`TXPIPPM*`), which
   the wizard ties off; using it means patching the generated `gtp_core_gt.v` like the
   bench's RXUSRCLK patch. Not done.
3. **The ISERDES bit order** (Q8 first in time, from UG471) is **right: measured on 2026-12-25** on a bare Brain-1 (same
   pin bank and clocking; P2C_CLK made inside the FPGA; no pod). Edges from another oscillator walked through all eight
   samples (shares 0.114 to 0.132), and the tags followed the beat of the two oscillators, a path without the ISERDES, to
   0.30 eighths rms and 0.70 at most over 4870 edges. A perfect sampler has 0.29. Still to check with a pod: the PPS at pin
   P3 against P2C_CLK at its own pins.
4. **The pattern's phase at PPS is good to a word (20 bits)**, not to a bit: the edge crosses
   into each transmit clock through a synchronizer, and the transmit clock's phase against
   P2C_CLK is not measured. Getting to a bit would need that phase measured (for example by
   sweeping an MMCM phase shift); with all three MMCMs used, there is none left. Since version 3 it is
   measured without one, to a fraction of a bit, and taken out (section 2, "Where the patterns start"). What remains is the PPS
   tag's own step of 4 bits.
5. **All three MMCMs are used** (two by the wizard, one for P2C_CLK). Any later feature that
   needs a clock must share these.
6. **The FCLK0 gate check** relies on how Linux's Zynq clock driver gates FCLK0 (SLCR
   `FPGA0_THR_CNT` bit 0) when there is no devcfg `fclk` sysfs interface; on the stock image
   the sysfs interface is expected to exist and is used. Neither has been tried here.
7. **The checker's thresholds** (16 bit errors in 1024 words to accept a lock; more than a
   quarter of the bits in 1024 words to drop it) are parameters of `lb_checker.v`, chosen
   so that a lock needs a clean eye but a locked lane keeps counting through a bad one.
   After a real slip up to 1024 words of errors are counted before the lock drops; the eye
   search clears after re-locking, so it is not affected.
8. **No Linux interrupt for ALERT_N.** INTERFACES.md section 4 asks for one; this design
   gives a level, a sticky flag and a count. An interrupt needs `IRQ_F2P` in the block
   design and a UIO driver in the device tree, which the stock image does not have.
9. The power-up pattern relies on Vivado evaluating the RAM's `initial` block. It does:
   in the routed design lane 0's RAMs start `04000 00300 f0014 ...` and lane 1's pattern-1
   half `...9d36 ...ee9d`, the words `tb/gen_mem.py` computes for the two PRBS-15 seeds.
10. **The loopback check with a low-band pattern: it works without holding the CDR, inside the chip.** Measured on
    2026-12-25 on a bare Brain-1 (125 MHz reference with other dividers, PMA loopback, no pod): `pattern_lb_6000.txt`
    (430 edges, runs to 59 bits) and a PRBS with six runs of 187 bits, 10 s and 3.75e10 bits a lane each, **0 wrong, with the
    CDR running free**. Not measured: the same through a flip-flop, with its jitter and the connector. What follows was written
    before; the hold it asks for looks unnecessary.
    The pod's band select (`BAND`,
    `dctx.py band`) sits after the loopback taps, which are on the flip-flops' outputs
    (`gen/sch_signal.py`), so each receiver sees the same bits whichever filter is in use.
    The pattern is what changes. A pattern for row A (10-350 MHz; rev A's low band was 10-250 MHz
    when the pattern below was written) has few transitions; rows B-D start at 200 MHz, so
    their patterns' runs stay short:
    `build/pattern_lb_6000.txt` has 430 in 6000 bits and runs up to 59 bits, against 2932
    and 7 for pattern A, and content at 10 MHz allows runs up to 3.75 Gb/s / (2 x 10 MHz)
    = 187.5 bits. The receiver's clock recovery (CDR) needs transitions to hold its phase.
    What the documents in `datasheets/xilinx/` say:
    - DS187 (v1.21) Table 93, p. 65: RXRL, run length (CID), 512 UI maximum. 59 and 187
      bits are both within it.
    - UG482 (v1.9) gives no run-length figure of its own. Its recommended `RXCDR_CFG`
      values (Tables 4-13 to 4-15, pp. 144-145) are given for scrambled/PRBS data and for
      8B/10B data only. This design leaves `RXCDR_CFG` at whatever the wizard sets for raw
      20-bit data (`tcl/gtp_core.tcl` does not override it), which the bench verified with
      PRBS-31 (runs up to 31 bits). How well the CDR tracks a stream with about 15 % of a
      PRBS's edges (430 against 2902 in 6000 bits) is not stated anywhere; it has to be
      measured.

    What the gateware should do in low-band mode (any pattern with long runs):
    - **Hold the CDR.** TX and RX run from the same 117.1875 MHz reference through the same
      PLL0, so the loop has no frequency offset and its phase moves only as the loop's delay
      drifts with temperature. UG482 p. 144, "RX CDR Lock to Reference": set RXCDRHOLD = 1
      with RXCDROVRDEN = 0 (Table 4-11, p. 142: RXCDRHOLD "Hold the CDR control loop
      frozen"). The sequence: let the checker lock on a transition-rich pattern (the
      power-up PRBS or a high-band pattern), assert RXCDRHOLD, switch to the low-band pattern
      at a pattern boundary (`PAT_CTRL`; the checker re-acquires by itself, test 11), and
      release the hold before switching back or after any transceiver reset. **Not done:**
      the wizard as configured in `tcl/gtp_core.tcl` does not bring RXCDRHOLD out (the core's
      port list in `rtl/dctx_top.v` has none). It needs a patch of the generated
      `gtp_core_gt.v`, as `tcl/build.tcl` already patches the clock module, and a register
      bit (`GT_CTRL[15]` is free).
    - **Or skip the check.** Until the hold exists, treat `LB_ERR` on a low-band pattern as
      advisory: a clean count shows the loop works, but errors do not by themselves mean
      the flip-flop's eye is closed. `dctx.py pattern load` prints a note to this effect
      for any pattern whose longest run exceeds 31 bits.
    - Either way, run the eye search (section 7) on a PRBS or a high-band pattern.

    A band change, like any mute, holds that channel's flip-flop in reset for 40 us
    (INTERFACES.md 3.1): at least 150,000 bit times of a constant level on that lane, far
    past 512 UI. The lane loses lock and re-acquires; clear its counters afterwards. With
    the CDR held, release the hold first (or re-acquire on a transition-rich pattern), since
    the mute takes the loop's bits away entirely.

    No pattern generator lives here: `sw/dctx_pattern.py` reads, packs and reports on
    pattern files. The low-band pattern is made by `sim/onebit_spectra.py`'s `design()`
    (`sim/onebit_spectra.py:117`) for 10-250 MHz and written by `sim/bias_lb.py:245`
    (`sim/LOW_BAND.md` section 7). It loads and packs like any other (`sw/test_sw.py`).
    `build/pattern_lb_6000.txt` is a build product that `.gitignore` excludes, so a fresh
    checkout lacks it; copying it to `sim/` (as `pattern_A.txt` is) would keep it.

11. **A transmitter reset could damage the pattern memories. Mended in version 3 (source 2026-12-25, shipped bitstream 2026-12-26);
    version 2 has the fault.** The block RAMs' read ports were always enabled, and a transmitter reset also resets the PLL that both directions share,
    which disturbs the clocks of all of them. On a bare Brain-1 1 in 20 transmitter resets left a few wrong bits in one lane's pattern in
    two builds, 1 in 84 in a third and 1 in 2400 in a fourth, always until the pattern was written again. It looks
    like a poor eye: a constant error rate, or no lock. `rtl/mem_gate.v` now shuts the memories around a reset and
    opens them 8 us after the lane is ready: 0 of 8300 resets did damage in the bitstream where, with the gate switched off,
    47 of 3960 did ([`RESULTS.md`](bringup/brain1_bare/RESULTS.md) section 2). The gate that was measured shut the checkers' copies only when the PLL's lock
    fell; since that evening it shuts them 32 clocks before the reset too, and opens them after the ones that are sent. Measured on 2026-12-26: damage at 0 of 944 looks with it, at 80 of 944 without.
    In later builds, where each copy can be read back, all the damage was in the copy a checker compares with, read on the recovered
    clock, and only while the checker ran: in one build after 70 of 96 resets, and after none of 96 when that clock was made to wait for the PLL. The gate
    alone ends it too (0 of 48576), so that wait is not in the design. A copy that is sent was never hit there.
    - With a version 2 bitstream: load the patterns after `dctx.py start`, and again after every transmitter reset.
    - **After the pod's clock has gone away unannounced (power, a new lock) take the patterns as damaged until they are compared.** On the bench a
      reference stopped for 1 ms did damage 8 times in 832: 7 of 416 without the gate and 1 of 416 with it. The source since that evening shuts all four memories at "reference
      lost" or a transmit clock's lost lock and holds them shut until `start` or `place` has compared the copies (section 2, "When a clock is lost"). What that can do and what it cannot:
      - It can stop damage that comes later than the flag, it can keep a damaged pattern from being used unnoticed, and it tells the user.
      - **It cannot undo or prevent damage done before the mark rises.** On the bench, where the reference stops within one cycle, the mark rose 0.09 to 0.13 us after the loss (9600 of 9600, by a
        transmit MMCM's lock; "reference lost" takes 2.1 to 4.2 us), and damage came 0 times in 4800 losses with the gate, 23 times in 4800 without. A slower loss was not tried.
      - **It cannot see a loss that the flag does not report:** perhaps a short one, or a reference that slips in frequency. The PLL's lock bit is no help: it stayed at 1
        in all 10432 on the bench. After any known trouble with the pod's clock: `dctx.py start`, whatever `info` says.
      - A transmit clock that loses its lock without "reference lost" is treated the same, with a mark of its own (`STATUS[13]`). A loss so short that only an MMCM notices is caught by that too.
    - Since version 3 `PAT_DATA` reads back, and `start` and `place` first compare the copies of each pattern: a playing one
      that differs stops them with a message, an idle one is named. With a version 2 bitstream load them again after such a loss.
    - Vivado warns about the enables (DRC REQP-1839, REQP-1840, six warnings since this change): each comes from a flip-flop with an asynchronous clear, and a clear beside a
      running clock could itself damage the memory. It comes 24 clocks (192 ns) after the enable was told to fall, so any read clock above about 12 MHz
      has dropped it by itself before; only for a clock that stands still or crawls does the clear do anything, and it is there for that one. A recovered clock between a standstill
      and 12 MHz is not covered.
    - These four memories are the only ones in the design: no table, no ROM, no coefficients.
12. **After a receiver reset the threshold of a GTP may stand off the middle** (2026-12-29; reported by the RabbitEars project through CostasLink-FMC, not repeated
    here, and their work on it was still going on). They measured, over cables: it stands somewhere else after each reset, off by up to some 200 mV peak to peak; from
    a swing of about 500 mV down some resets leave a lane reading 70 to 95 % ones of a pattern that has half.
    - **Why it matters here:** the pod's receivers get small signals. The simulated inner openings (`../sim/serdes_eye.py`, top less bottom, so differential peak to
      peak as well) are 190 and 200 mV for the loopbacks and 297 and 265 mV for the samplers. An offset of 200 mV peak to peak is all of a loopback's opening and two
      thirds or more of a sampler's. The 150 mV that the model asks (DS187) may or may not cover such an offset: not known.
    - **What our own runs say:** nothing against it. The bare Brain-1 was looped inside the chip at 253 mVppd or more, and the share of ones was not looked at.
    - **How it would show:** a loopback with many errors after one reset and none after the next, which looks like a poor eye; on a sampler lane, where no pattern
      tells, only as a lopsided share of ones and a weaker satellite.
    - **To do before a pod is brought up:** count the ones of each lane after every receiver reset, and reset again while they are far from the pattern's own share
      (RabbitEars does so: `square()` in its `gateware/sw/rabbit.py`). This design has no such count yet. Until then: the eye scan, whose vertical middle
      shows the offset, after each of ten resets ([BRINGUP](../docs/BRINGUP.md) 5.8).

## 10. Notes for INTERFACES.md

Proposed changes; INTERFACES.md itself was not edited.

1. **TX_EN (S4; RC2.1's S0) during configuration.** If the Brain-1 holds PUDC_B low, every user pin of an
   unconfigured or configuring PL has a pull-up of 90-330 uA (DS187, about 10 kohm to
   3.3 V at worst). That holds whenever the PL is reconfigured, not only at power-up. The
   pod's pull-down must win: 2.2 kohm or less on the connector side of the TX_EN buffer
   (0.6 V at the worst pull-up), with a fixed-direction buffer there (an auto-direction
   translator will not tolerate it). Or confirm PUDC_B is high on the Brain-1.
2. **VIO.** The pod's DNA asks for 1.8-3.3 V, but the S-line standard is compiled into the
   bitstream (LVCMOS33 here; one line in `constraints/dctx_pins.xdc`). If another pod in
   group 2 (Ports C, D) pulls VIO2 to 1.8 V, an LVCMOS33 input (VIH 2.0 V) never sees a
   high. Proposal: the DNA asks for 3.3 V only (3.20-3.40 V), so SmartVIO either gives 3.3 V
   or refuses the group.
3. **P2C_CLK termination.** "100 ohm across the pair at the pod" is a source termination:
   the FPGA end is open (no DIFF_TERM in a 3.3 V bank). That works for a short line (the
   wave doubles at the open end to the full LVDS swing) but say so, keep the pair short and
   matched, and keep the receiver's common mode within 0.3-1.5 V (DS187 table 13).
4. **I2C reads.** Say that a read works both with a repeated start and with a stop between
   the sub-address write and the read (`podi2c.py` uses the second when Python has no
   ctypes), and that a multi-byte register is applied when the transaction ends, never byte
   by byte (`SYSREF_DELAY` especially).
5. **SYSREF_DELAY.** State how long a write takes to act and whether REFCLK glitches while it
   does (the GTP PLL and both TX MMCMs would lose lock); `eye_search.py` waits 20 ms. Also:
   the power-up value, and whether the last good value is kept in flash (`CAL`) so the pod
   starts near the centre.
6. **ALERT_N.** Define what clears it and how the host learns why: a latched
   `ALERT_CAUSE` register (write 1 to clear, say at 0x4A) with ALERT_N low while any enabled
   cause is set. Add "REFCLK was interrupted or the PLL re-locked" as a cause: after that the
   host must reset the transceivers and run the eye search again.
7. **Section 2, GTP PLL row.** Add that the wizard lists this reference as 117.188 MHz, and
   that each lane's TXUSRCLK comes from its own MMCM at 117.1875 x 32 / 5 / 4 (section 9,
   item 1).
8. **Section 4.** "S_ALERT_N as an interrupt to Linux": this design provides a register bit,
   a sticky flag and a count (section 9, item 8). "eye search (Linux)" agrees with this
   design; PLAN.md sections 2 and 5 say the gateware steps the delay "through the pMCU" and
   "parks in the middle at start-up", but the fabric has no path to the SYZYGY I2C bus: it is
   Linux software and needs a start-up script.
9. Loopback with the flip-flops muted: Q held low gives all zeros, so the checkers do not
   lock. Worth a line, so "not locked" is read as "muted?" first.
