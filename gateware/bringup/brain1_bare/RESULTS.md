# What the pod's gateware did on a bare Brain-1, 2026-12-25

One Brain-1, an SZG-DUALSFP pod on Port B for its 125 MHz oscillator, loopback inside the transceivers. **No DroneChirp-TXR
pod exists, and the reference was 125 MHz with other dividers** ([`README.md`](README.md) lists the differences), except in the
`five` build of section 3, which has the design's dividers and makes its 117.1875 MHz inside the chip. All numbers
here are measured unless a line says otherwise.

## In short

1. **Links, patterns, checkers, eye, interlock, pads:** no wrong bit in 1.13e12 bits a lane.
2. **A transmitter reset can damage the pattern memories.** In four builds 1 in 20, 1 in 20, 1 in 84 and 1 in
   2400 resets left wrong bits in a lane's pattern until it was written again. Mended in the design's source, and the repair tested here: 0 in 8300.
3. **A lane's word clock starts on any of its possible places after each transmitter reset**, and the pattern moves with it.
   Nothing in the design or `dctx.py` shows it. The place can be read, and resetting until both lanes stand right works;
   one clock for both lanes does not do.
4. **The PPS tagger is right.** Two tests failed at first because the two oscillators of the bench wander by 1 ppm from second
   to second. Against a second path the tags are good to 0.30 eighths rms, a perfect sampler's 0.29.
5. **ALERT_N's flag was set after every load.** Mended.

## 1. The first run (17:18, commit a8c7000's sources)

| Step | Result |
|---|---|
| Clocks | FCLK0 125.000 MHz; TXUSRCLK 187.4945 MHz, 29 ppm slow against it; ratio to P2C 1.6 exactly |
| PMA loopback, 253 mVppd, 10 s | 3.75e10 bits a lane, 0 wrong; 1000 and 500 bits spoiled on purpose, 1000 and 500 counted |
| 30 resets of everything | all finished and locked, 0.07 s at the longest |
| Patterns A and B, 100 bank switches, lane 1 on lane 0's pattern | 0 wrong; all switches found by both checkers |
| **The low-band pattern** (430 edges in 6000 bits, runs to 59), and a PRBS with six runs of 187 bits | 10 s, 3.75e10 bits a lane, **0 wrong with the clock recovery not held** |
| Eye, inside the chip | 0.83 and 0.81 of a bit wide; 25 and 23 of 25 heights clean |
| TX_EN's interlock, ALERT_N, F9P's PPS level | as designed, but for ALERT_N's first count (section 5) |
| TRIG OUT | 335,534 pattern starts a gate, 335,534.5 expected; three widths and the inversion right |
| REF_MON | 67,108,864 edges in a gate, exact |
| Soak, 300 s, everything running | 1.13e12 bits a lane, 0 wrong |
| PCS loopback | errors in one lane or both, another one each time: UG482 asks for settings in this mode that the design does not have. **Of `dctx.py gtloop`'s modes only `pma` is valid in this design** |

## 2. The pattern memories and the resets

The pattern memories are block RAMs whose read port was always enabled. A transmitter reset stops that port's clock and
brings it back through an MMCM that is still locking. A block RAM can be changed for good by a read whose clock or address
breaks its timing while the port is enabled (Xilinx's memory guide warns of it; from memory, not looked up here).

It showed as a lane that suddenly had the same few wrong bits in every pass of the pattern, or no lock at all, through every
later reset. Writing the pattern again ended it, and it was one to three groups of ten words that had to be written
(`run/ram_damage.py`):

| Resets | Design as it was | With `rtl/mem_gate.v` |
|---|---|---|
| Transmitters, build 1 (each lane its own word clock) | **10 of 200**, all in lane 0 | |
| Transmitters, build 2 (`share`) | **5 of 100**, all in lane 1 | |
| Transmitters, build 3 (as 1, with the gate) | 1 of 2400, gate switched off | 0 of 2400 |
| Transmitters, build 4 (as 2, with the gate) | **47 of 3960**, all in lane 0, gate switched off | **0 of 8300** |
| Receivers only, builds 1 to 4 | 0 of 850 | 0 of 400 |

- Mostly 1 to 5 wrong bits in 6000. Which lane is hit, and how often, depends on the build's wiring: lane 0 in builds 1, 3
  and 4, lane 1 in build 2. The first run's 30 resets showed none. The shipped bitstream's own rate is not known.
- **What it means for the pod:** up to one transmitter reset in twenty leaves a channel sending a pattern with a few wrong
  bits (or its checker comparing with one; the two copies cannot be told apart from outside). The loopback count shows it, as
  a constant error rate that looks like a poor eye.
- **The cure:** `mem_gate.v` takes the enable away 32 clocks before the reset and gives it back 8 us after the lane reports
  ready. In build 4 the same bitstream was run with the gate off
  and on; at the rate without it, 8300 resets would have done about 98 times damage. `tb/tb_mem_gate.v` checks the order of things
  with a clock that goes bad at each reset. Both gated builds met timing (the memories' enable pins were read back from the routed
  design: each comes from the gate's synchronizer).
- **What it does not cure:** a clock that goes away unannounced, as when the pod is switched off or its synthesizer is
  re-locked. After that, write the patterns again.

## 3. Where a lane stands after a reset

FCLK0 samples the reference, both transmit and both receive word clocks as data; each gives a slow beat whose edges tell the
clock's phase to about 0.05 ns, with its sign (`rtl/beat_log.v`). The receive clock and the checker's rotation together tell
where the bits lie. A second ISERDES tags the pattern's start in the PPS tagger's own frame.

| | Each lane its own MMCM (the design) | Both lanes on one word clock (`share`) |
|---|---|---|
| Lane 1's word clock after lane 0's, 100 resets of everything | two places, 2.67 ns apart: 41 and 59 times | one place, 100 times |
| Lane 0's bits in its own word | one place, 12 ps rms | one place, 11 ps rms |
| Lane 1's bits in its word | one place, 7 ps rms | **anywhere within +-130 ps**, 60 ps rms |
| Lane 1's bits after lane 0's | two places, 2.67 ns apart | about one place, 58 ps rms |
| Lane 0's pattern start in the PPS tagger's frame | two places, 2.5 eighths apart: 49 and 51 times | two places: 52 and 48 times |

**With the design's own dividers** (the `five` build: 117.1875 MHz made in the chip, x16, 8:5), 100 resets, all locked:

| | |
|---|---|
| Lane 1's word clock after lane 0's | **five places, 1.04 to 1.08 ns apart**: 28, 6, 27, 7 and 32 times |
| Lane 0's pattern start in the PPS tagger's frame | **all five eighths**: 20, 11, 27, 15 and 27 times |
| Each lane's bits in its own word | one place, 9 and 6 ps rms |
| Every step of `bare_run.py`, 18:37 | 30 passed, 0 failed |

- **The bits go with the word clock.** They keep their place in it to 10 ps, whatever place it takes. So the pattern moves.
- **One lane alone** is hit too: its pattern starts on another place against P2C_CLK and PPS after a reset. `dctx.py pps`
  gives the pattern's word at the edge, 5.33 ns, and does not see it.
- **One word clock for both lanes is no cure.** The jumps between the lanes go, but lane 1's bits then lie anywhere within
  +-130 ps, a whole bit, after each reset. On the pod the eye search would have to be done again after every reset, and one
  `SYSREF_DELAY` may not serve both lanes. Lane 0's jumps against the PPS stay.
- **Resetting until it is right works** (`lanes_and_clocks.py wanted`): in 100 trials the
  transmitters were reset until lane 1's word clock stood with lane 0's and lane 0's pattern start on one chosen place. All
  100 ended there, with both lanes locked: 4.2 resets on average (4 expected), 23 at most, 3.05 s at the longest.
- **With five places it takes longer and can fail:** 39 of 40 trials ended right, after 31 resets on average (25 expected if
  all places were equally likely, which they are not), 4.9 s at the longest; one gave up at the limit of 200.

### What it does to the chirp, by calculation from those places

- **One lane:** after each transmitter reset the chirp is 0, 1.07, 2.13, 3.20 or 4.27 ns later against PPS than it could have
  been. Its spectrum does not change. A step is 0.32 m of range, or 230 degrees at 600 MHz.
- **Both lanes:** channel B against channel A by 0, +-1.07 or +-2.13 ns, a new one after each reset. Each channel alone is right,
  but their relative phase turns by 38 degrees for each 100 MHz and step, so polarization made from both is wrong until the
  step is known.
- Between two resets nothing moves.

**The smallest cure proposed** (not in the design yet; needs a rebuild, no change to the board):
1. the two-clock phase meter of `rtl/bare_test.v` (`0x420` to `0x42C`) for lane 1 against lane 0, and
2. TRIG OUT read back at its own pad through a second ISERDES and tagger, as here, for lane 0 against the PPS;
3. `dctx.py start` resets once, reads both places, and loads each pattern turned by that many bits. A pattern of 6000 bits
   repeats, so this is exact and needs no second reset; it was not tried. Resetting until it is right is the other way, tried
   above.

Either needs the memories gated: in a first try without the gate a pattern was damaged in the fourth of 40 trials and
stayed so to the end.

## 4. The PPS tags and the two oscillators

The first run failed two steps: six 1 Hz intervals spread over 813 eighths (0.87 ppm), and edges 2 ms apart lay 0.57 eighths rms
off straight lines of 64 ms, 3.96 at most. The bench's PPS comes from FCLK0 (the processor's PLL) and its tags from the SFP pod's
oscillator, so either the clocks wander or the tagger slips.

**The clocks wander.** Two paths that share neither the ISERDES nor the tagger agree with the tags:

| Second path | Result |
|---|---|
| The frequency counters, 100 s beside a PPS of 10 Hz (999 edges, none missed) | 0.5 s means follow the tags with a correlation of 0.998 and differ by 0.045 ppm rms, while both move by 0.7 ppm rms (-28.2 to -31.4 ppm) |
| The beat of the two oscillators, 8 records of 1.2 s with a PPS every 2 ms (4870 edges) | **tag less beat: 0.296 eighths rms (316 ps), 0.70 at most.** A perfect sampler has 0.289. No edge out of 4870 slipped |
| The same edges off straight lines of 64 ms | tags 0.70 rms, 5.0 at most; the beat alone 0.65 and 5.4; what differs is 0.28 rms |

- Slow and smooth, not in jumps: from one tenth of a second to the next the rate changes by 0.33 ppm rms.
- Allan deviation of the pair: 4.5e-8 at 4 ms, 6.6e-8 at 16 ms, 2.3e-7 at 0.1 s, 4e-7 at 1 to 2 s. No warming up: the mean stays.
- **Which one:** most of it is FCLK0. The same SFP pod's oscillator against a ZCU102's, measured by the RabbitEars project
  through the transceivers, has 1.2e-8 at 4 ms and 6.4e-9 at 16 ms, four to ten times less. What kind of oscillator drives the
  processor was not looked up.
- **ISERDES bit order: right.** The edges walk evenly through the eighths (shares 0.114 to 0.132) and follow the beat to a
  third of an eighth. With the order reversed they would be off by whole eighths.
- The test now compares each edge with its two neighbours: 0.704 eighths rms on this record, 2 at most (0.707 by the steps
  alone; 7.96 and 30 with the bits reversed by calculation).
- One limit was wrong by the test's own arithmetic: the words sent between two edges were compared with the tags' eighths, but
  the capture leaves the tagger's clock at a whole cycle. Against whole cycles they agree within 0.8 words, on both lanes, over
  798 intervals (they may differ by 1); against the eighths they differ by up to 2.

**For the pod this is good news.** Its P2C_CLK is locked to the GPSDO that also gives the PPS, so this wander is not there, and
the tagger adds nothing beyond its steps of 1.07 ns.

## 5. ALERT_N's flag

The line went through a synchronizer that starts at 0, which reads as an alert for two clocks: the flag was set and the count 1
after every load. `rtl/alert_mon.v` synchronizes the inverted line. `tb/tb_alert_mon.v` passes on it and fails on the old logic.
On the board the flag is now clear after a load (STATUS `0x32d`; `0x36d` in the first run), and five pulses count 5.

## 6. The last run

Build 3 (the design with both repairs, each lane its own word clock), 18:18, every step of `bare_run.py` with the corrected
tests: **30 passed, 0 failed**. A run just before it with a soak of 120 s had 4.5e11 bits a lane without a wrong one; its one failure
was the word test's arithmetic of section 4. (The first run on the `five` build failed the three TRIG OUT checks: the count was right, but the
test compared it with a frequency read while an earlier step's reset stopped the clock. It now reads both together.) The beat of the oscillators, recorded once more on it: 4910 edges, tag less beat 0.298
eighths rms, 0.69 at most.

## Never tested

- Anything with a pod: a 117.1875 MHz reference at the transceivers' own pins; a real flip-flop in the loop; the eye search; P2C_CLK at its pins; the S lines' wiring; I2C with the pMCU; a real PPS.
- The shipped bitstream `bitstreams/dctx_3g75.bit`, on any board. It is older than the two repairs.
- A pattern turned to fit the lane's place (section 3).
- A reference that goes away while the design runs.
- Other Brain-1s, other temperatures.
