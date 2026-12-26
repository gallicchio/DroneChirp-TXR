# The pod's gateware on a Brain-1 without the pod

A bench build of [`../../rtl/`](../../rtl/) that runs on a Brain-1 (XC7Z012S) with nothing of ours plugged in: an SZG-DUALSFP
pod on Port B supplies a 125 MHz reference, the transceivers loop back inside the chip, and pads that no socket carries
stand in for PPS, REF_MON and TRIG OUT. It exists to find faults in the gateware before the first pod does.
**What it measured is in [`RESULTS.md`](RESULTS.md).**

## What differs from the design

`make_bare.py` makes the sources from the design's own files by exact replacements and stops if one no longer fits, so the
differences are all in that one script:

| | The design | Here |
|---|---|---|
| Reference | the pod's 117.1875 MHz, x16 | the SFP pod's 125 MHz oscillator, x15: the same 1.875 GHz and 3.75 Gb/s, TXUSRCLK 187.5 MHz |
| A lane's word clock against the reference | 8:5, so five places 1.067 ns (4 bits) apart | 3:2, so two places 2.667 ns (10 bits) apart |
| P2C_CLK, 117.1875 MHz | from the pod, at its pins | made in the chip from the same reference by a PLL (x15 / 16) |
| S lines | to the pod | all 14 SFP lines are inputs; ALERT_N and the F9P's PPS are registers |
| PPS, REF_MON, TRIG OUT | pins | three pads (P5, R7, P6) driven and read at the same pad, off until `0x404[0]` |
| TX swing | 743 mVppd | 253 mVppd, the lowest |
| Added | | `rtl/bare_test.v` (registers `0x400` to `0x490`), `rtl/beat_log.v`, a second ISERDES and tagger on the TRIG pad, a switch that leaves the pattern memories always enabled (`0x404[8]`), a finder of 40 chosen bits in the raw received stream (`rtl/content_tag.v`, `0x460` to `0x468`; the TRIG pad can carry its moment, `0x404[11:10]`, or TX_EN, `0x404[14]`, since S4 is an input here); in the `five` and `slow` builds a stop for the reference (`0x404[12]`) and one for lane 1's transmit MMCM alone (`0x404[13]`), and clocks that time in FCLK0 cycles how long that lasted (`0x46C`), for how long the memories were shut by it (`0x480`; `0x484` counts how often), how soon TX_EN fell (`0x488`) and for how long it was held low (`0x48C`; `0x490` counts the cycles in which it was driven high all the same) and when "reference lost", a transmit MMCM's lost lock, the PLL's lost lock and the memories' mark came after it (`0x470` to `0x47C`; 0xFFFFFF = never) |
| `five` variant | x16 from the pod's reference | x16 too, the design's own dividers: the 117.1875 MHz made in the chip also feeds the transceivers' PLL, through GTGREFCLK0, an input that UG482 keeps for tests. Five places, as with the pod. With `0x404[9]` (off at the start) each lane's word clock buffer waits for its MMCM's lock, and since the fourth build each receive clock's for the PLL's |
| `slow` variant | | as `five`, to look for the cause of the memories' damage: longer paths to the read addresses of the copies that are sent |
| `share` variant | each lane has its own MMCM | both lanes on lane 0's TXUSRCLK, the wizard's phase aligner in its two-lane mode |

## Files

| File | |
|---|---|
| `make_bare.py`, `build_bare.sh` (alone, or with `share`, `five` or `slow`) | the sources and the bitstream, in `gateware/build/brain1_bare/` (git ignores it); Vivado 2024.1, 9 to 12 minutes |
| `eco_rx_hold.tcl`, `eco_reference.tcl` | small changes to a routed `five` build that move nothing else: receive clocks that wait for the PLL; a reference that a register stops. For the third build; later ones have both in their source |
| `pins_readback.tcl` | every pin of the routed build: direction, buffer, standard, pull, enable. **Read it before each load** |
| `tb/` | the whole top level with stand-ins for the processor, the transceivers and the clock primitives: `iverilog -g2012 -DTXBUF_BYPASS -o top.vvp tb/*.v <sources>/*.v`, then `vvp top.vvp` (3 minutes; `+quick` 1.5). `try_places.py` runs `places.py`, `word_hold.py`, `loss_by_hand.py`, `tx_en.py` and `watch_silence.py` on the same stand-ins (Verilator, 8 minutes) |
| `run/bare_run.py` | every step with a limit: clocks, loopback, resets, patterns, eye, S lines, PPS, ISERDES, a soak. `--fake` runs it on a simulated board (`fake_board.py`) |
| `run/lanes_and_clocks.py`, `run/analyse_beats.py` | the two oscillators against each other, and where each lane stands after a reset |
| `run/ram_damage.py` | whether resets damage the pattern memories |
| `run/places.py`, `run/analyse_places.py` | `five` build: N resets by `dctx.py`'s own code; after each, where both patterns start, by paths it does not use: 40 bits of the pattern found in the raw received bits and tagged through the TRIG pad's ISERDES, the sent word 0 at the same pad, and the beat log |
| `run/word_hold.py` | `five`, `slow` and the changed builds: damage of the pattern memories with the gate and the buffers' wait each on and off, every copy read back bit for bit; by resets, or by a reference that goes away (from the fourth build on; there with the gate on and off) |
| `run/loss_by_hand.py` | one lost reference and one lost transmit clock as `dctx.py` shows them to its user, command by command |
| `run/tx_en.py` | TX_EN carried to the TRIG pad (P6, no SFP line) and read back there: it falls when a clock is lost, stays low until the patterns are back in their place, and returns |
| `run/watch_silence.py` | `dctx.py watch` as its own program while clocks are taken away: for how long no pattern is sent, by counters in the FPGA; with `reload` a damaged pattern each time, which `watch --reload` must write again |
| `run/run_from_pc.sh ADDRESS STEP` | all of it over ssh. [`RESULTS.md`](RESULTS.md) section 7 lists the runs for the next session, with their times |

## Rules on a shared board

- Ask whoever looks after the board first, and tell the people at the far ends of its cables.
- The pins file must show all 14 `sfp_s` lines as inputs without an output buffer.
- Bank 34 must be at 3.3 V and FCLK0 at 125 MHz; `bare_run.py pre` checks both and never changes them (`dctx.py`'s own check
  may write to FCLK0's settings: give it `--no-preflight` here).
- End every program that has `/dev/mem` open before a load, and run one program at a time: two of them reset each other's
  transceivers, and the errors look like a bad link (`watch_silence.py` is the exception: it and `dctx.py watch` leave that to the one that watches).
- Never read an address that the loaded design does not answer: the processor hangs.
- Everything is volatile: configuration by `/dev/xdevcfg`, files in `/tmp/dctx_bare`. `run_from_pc.sh ADDRESS back` clears up.
