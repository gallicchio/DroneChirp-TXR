# What the pod's gateware did on a bare Brain-1, 2026-12-25 and 26

One Brain-1, an SZG-DUALSFP pod on Port B for its 125 MHz oscillator, loopback inside the transceivers. **No DroneChirp-TXR
pod exists, and the reference was 125 MHz with other dividers** ([`README.md`](README.md) lists the differences), except in the
`five` build of section 3, which has the design's dividers and makes its 117.1875 MHz inside the chip. All numbers
here are measured unless a line says otherwise.

## In short

1. **Links, patterns, checkers, eye, interlock, pads:** no wrong bit in 1.13e12 bits a lane.
2. **A transmitter reset can damage the pattern memories.** In four builds 1 in 20, 1 in 20, 1 in 84 and 1 in
   2400 resets left wrong bits in a lane's pattern until it was written again. Mended in the design's source, and the repair tested here: 0 in 8300, and
   0 in 48576 more that evening. The clock that does it was found: the receiver's recovered clock while the transceivers' PLL locks again. In the
   builds that can tell the copies apart it was always the copy the checker compares with, never the one that is sent (section 2, "What does the damage").
3. **A lane's word clock starts on any of its possible places after each transmitter reset**, and the pattern moves with it.
   **Cured in version 3 of the design and measured here:** 200 resets, all 25 pairs of places seen, both patterns at one place each time
   (section 3, "The cure on the board"). One clock for both lanes does not do.
4. **The PPS tagger is right.** Two tests failed at first because the two oscillators of the bench wander by 1 ppm from second
   to second. Against a second path the tags are good to 0.30 eighths rms, a perfect sampler's 0.29.
5. **ALERT_N's flag was set after every load.** Mended.
6. **A clock that is lost** shuts the memories and lowers TX_EN within 0.16 us, and `dctx.py watch` brings the pattern back in 1.15 to 1.35 s (2026-12-26, section 7).
   4800 lost references did no damage with the new gate, and 23 times damage without it.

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

The pattern memories are block RAMs whose read port was always enabled. A transmitter reset disturbs those ports' clocks. A block
RAM can be changed for good by a read whose clock or address breaks its timing while the port is enabled (Xilinx's memory guide
warns of it; from memory, not looked up here).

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
  and 4, lane 1 in build 2. The first run's 30 resets showed none. The rate of the version 2 bitstream that was shipped then is not known.
- **What it means for the pod:** a transmitter reset can leave a checker comparing with a pattern that has a few wrong bits, or a
  channel sending one. Builds 1 to 4 could not tell which. The loopback count shows either, as a constant error rate that looks
  like a poor eye.
- **The cure:** `mem_gate.v` takes the enable away 32 clocks before the reset (see below for the checkers' memories) and gives it back 8 us after the lane reports
  ready. In build 4 the same bitstream was run with the gate off
  and on; at the rate without it, 8300 resets would have done about 98 times damage. `tb/tb_mem_gate.v` checks the order of things
  with a clock that goes bad at each reset. Both gated builds met timing (the memories' enable pins were read back from the routed
  design: each comes from the gate's synchronizer).
- **What it does not foresee:** a clock that goes away unannounced, as when the pod is switched off or its synthesizer is
  re-locked. After that, compare or write the patterns again (tried below: damage in 1 of 100).

### What does the damage, 19:46 to 20:45

There are four copies: what each lane sends, read on its transmit word clock (from an MMCM), and what each checker compares with, read on
the lane's recovered clock (straight from the transceiver, no MMCM). Since version 3 each can be read back. `run/word_hold.py` resets the
transmitters with the gate on and off (`0x404[8]`), and with the word clocks' buffers waiting for a lock or not (`0x404[9]`, "hold"), and
compares every copy bit for bit. Looks that found damage, of all looks:

| Build, what the hold waits for | Resets a look | No gate, no hold | No gate, hold | Gate, no hold | Gate and hold |
|---|---|---|---|---|---|
| `five`: transmit clocks, for their MMCMs | 1 | 12 of 96 | 14 of 96 | 0 of 96 | 0 of 96 |
| the same | 20 | 7 of 96 | 3 of 96 | 0 of 96 | 0 of 96 |
| the same | 200 | 6 of 96 | 8 of 96 | 0 of 96 | 0 of 96 |
| **`five`, routed the same, and receive clocks too, for the PLL** (`eco_rx_hold.tcl`) | 1 | **70 of 96** | **0 of 96** | 0 of 96 | 0 of 96 |
| the same | 20 | **37 of 48** | **0 of 48** | 0 of 48 | 0 of 48 |
| `slow`: as the last, longer paths to the copies that are sent | 1 | 5 of 96 | 0 of 96 | 0 of 96 | 0 of 96 |
| the same, by the older script | 20 | 0 of 96 | 0 of 96 | 0 of 96 | 0 of 96 |

48576 resets with the gate and as many without it: 0 and 662 wrong words. **All 662 were in the checkers' copies, none in a copy that is sent.**

- **It needs a checker that is running.** Its read address moves only while it is locked. In the runs with many resets a look, all the damage came in
  looks that began with fresh locks. The first three rows and the last locked the checkers once in twelve looks, the others before
  every look; that is why 70 of 96 stands beside 12 of 96. **In that build three resets in four do damage.**
- **It is the recovered clock.** Making only the transmit clocks wait changes nothing. Making the receive clocks wait for the PLL as well, in the
  same routed build, ends it: 0 of 96 where 70 were hit without (at that rate chance gives 0 of 96 once in 10^54). A transmitter
  reset also resets the PLL that both directions share.
- **Inferred, not measured:** while the PLL pulls in, the recovered clock runs too fast for the read address, which needs 3.5 to 4.7 ns of the
  5.3 ns in the `five` build (computed by Vivado), and several rows open at once. It fits that nearly always the same words are hit
  (16, 20, 256, 260, 272, 276, 288, 292), whose addresses differ in few bits.
- Long paths alone are not enough: in `slow` the copies that are sent have paths of 3.2 to 4.6 ns and took no damage either. Their clock comes from an MMCM.
- The hold costs nothing seen: every reset finished, 0.53 ms each in all four settings.
- **Against resets the gate alone suffices, and it is what the design has.** The hold would be a second cure for the same fault, in the wizard's own clock file. It is not in the design.
- **How the gate gets there in time:** these resets are of the transmitters only. Such a request shuts the transmit memories 32 clocks before the
  reset, but the checkers' memories only when the PLL's lock falls, a few clocks after it (read from the source). That was soon enough in all
  48576 resets. Since that evening the source shuts both before the reset (`rtl/mem_gate.v`): damage at 0 of 944 looks, against 80 of 944 without gate and hold (section 7).

**A reference that goes away unannounced does damage too, and the gate does not prevent it.** (`eco_reference.tcl`; the reference stopped for
1 ms and started again, the checkers running, then a look at every copy.)

| | No gate, no hold | No gate, hold | Gate, no hold | Gate and hold |
|---|---|---|---|---|
| Times it did damage | 3 of 208 | 4 of 208 | 0 of 208 | 1 of 208 |

- 8 of 832, 1 in 100, again only in the checkers' copies: 1 to 4 words each. With the gate 1 of 416, without it 7 of 416: too few to say that it helps
  (chance alone gives so uneven a split about 1 time in 15). The hold does not: 5 with it, 3 without.
- The PLL's lock bit stayed at 1 in all 832, with no reference at all, so neither the gate nor the hold hears of it from there. `STATUS[1]`,
  "reference lost", did show it, in the one time all of `STATUS` was read. The recovered clocks then ran on at about 30 MHz.
- In that one time lane 1's receiver came back 0.3 % off frequency and stayed so until a reset.
- So after any loss of the pod's clock: reset, and compare or load the patterns. `dctx.py start` and `place` compare them.
- Since that evening the source shuts all four memories at "reference lost", or when a transmit clock loses its lock, and holds them shut until software has compared the copies. It
  helps only against what comes after the mark, which rises 0.09 to 0.13 us after such a loss: 0 of 4800 did damage with it, 23 of 4800 without (2026-12-26, section 7).
- This was the bench's own way of stopping a clock, not a synthesizer that re-locks.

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

### The cure on the board, 19:42 to 20:06

Version 3 of the design, `five` build (WNS +0.250 ns, WHS +0.037 ns), near-end PMA loopback. `dctx.py start` resets
once, measures where each lane's pattern starts in the PPS tagger's frame, and sends each pattern turned by that many bits
([`../../README.md`](../../README.md) section 2, "Where the patterns start"). It needs neither TRIG OUT nor a pad: FCLK0 samples
each lane's word-0 mark against the tagger's frame. `run/places.py`: 200 such resets, new patterns after every second one, each
lane's start looked for on paths that `dctx.py` does not use.

| Measured, 200 resets | Lane 0 | Lane 1 |
|---|---|---|
| Resets that ended well; both checkers locked, 0 errors | 200 | 200 |
| Its word clock's places before the turn (five, 4 bits apart) | 38, 36, 39, 43, 44 times | 40, 43, 37, 37, 43 times |
| Word 0 at the TRIG pad, tagged by an ISERDES, with the turn added | one place, no exception | one place, no exception |
| The pattern's first 40 bits, found in the raw received bits and tagged, modulo the tags' 4 bits | one place, no exception | one place; 10 resets had the edge on a tag's border and read up to 1.7 bits off |
| The bits against P2C_CLK, by the beat of the oscillators, modulo 4 bits | 19 ps rms, 66 at most | 25 ps rms, 75 at most |
| Lane 1's bits after lane 0's, by the same, modulo a word | | **32 ps rms, 87 at most** (a step is 1067) |
| `dctx.py`'s own reading after the turn: sent; received | 0.09; 0.14 bits rms | 0.11; 0.14 bits rms |

- All 25 pairs of places came up, and 181 of 199 resets gave another pair than the one before. `start` takes 0.94 s.
- **Loaded again it finds the same place:** the bitstream was loaded three times more, with the zero of an earlier load kept in
  `dctx_places.json`; six resets measured within 0.4 bits of it.
- As a user calls it: `start` twice, `gtloop pma`, `pattern load` of patterns A and B (0 wrong in 7.5e9 bits a lane), `place`. A reset by hand
  (`wr 8 1`, `wr 8 0`) clears the note: `info` says `PLACES UNKNOWN`, and `pattern prbs` says it too.
- **Not shown by this:** the P2C_CLK here is made in the chip. The zero is a place, not a known delay to a jack
  ([`../../README.md`](../../README.md) section 2 lists what the first pod must measure).
- Every step of `bare_run.py` on this build, 19:58: 30 passed, 0 failed; 300 s with 1.13e12 bits a lane, 0 wrong.

Resetting or turning, either needs the memories gated: in a first try without the gate a pattern was damaged in the fourth of 40 trials and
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

## 7. The second session, 2026-12-26, 05:52 to 06:36: the new gate, the mute, `dctx.py watch`

Bench build "BAR6", `five` form (made 2026-12-25 23:02, sources as in commit 859ae1a; md5 `37d2ea103b3a15ecdc1a0f629ff14108`; WNS +0.259 ns, WHS +0.029 ns; all 14 SFP lines inputs,
read back from the routed design). Same board, reference made in the chip, loopback inside the transceivers. **Every line passed at its first run; no limit, program or bitstream was changed
between the runs.** (`run_from_pc.sh` was changed after the last one, clean-up only: `back` now also deletes the two lock files of `dctx.py`, which were removed by hand that day.)
Commands: `run/run_from_pc.sh ADDRESS ...`, each with a fresh load; after each, 0x400 still read "BAR6".

| | Command | Counted | Time |
|---|---|---|---|
| 1 | `look` | supplies and FCLK0 (125.000 MHz) right, `/dev/mem` free | seconds |
| 2 | `N=50 ... places five` | 50 of 50 starts put both patterns in place, no error after; no false mark. Lane 1 after lane 0: 37 ps rms, 89 at most | 65 s |
| 3 | `loss five` | 26 of 26 commands said and refused what they should, through two lost references and one lost transmit clock | 61 s |
| 4 | `N=96 BURST=1 ... hold five`, then `N=800` | looks with damage: table below | 37 s, 275 s |
| 5 | `N=48 BURST=20 ... hold five` | the same | 27 s |
| 6 | `N=800 ... losses five`, then `N=4000` | losses with damage, and how soon each sign comes: tables below | 257 s, 1273 s |
| 7 | `N=40 ... txen five` | 40 of 40 losses: TX_EN, read back at the TRIG pad, fell, stayed low while the places were checked, and returned; the request never changed; driven high under the mute in 0 clocks. The override raised it; a request taken back under the mute stayed off | 46 s |
| 8 | `N=40 ... silence five` | 40 of 40 losses mended by `dctx.py watch`, each once, the log's times right, no error in either checker after, TX_EN as it was. With `--reload`, 8 of 8 planted damages written again and named | 110 s |
| 9 | `SOAK=300 ... run five` | 31 passed, 0 failed; 1.13e12 bits a lane, 0 wrong; neither mark rose | 372 s |
| 10 | `back` | transceivers in reset, pads off, files deleted | seconds |

### Resets: does the new gate hold?

It now shuts the checkers' memories before the reset too, not only at the PLL's lock. Looks that found damage:

| Resets a look | No gate, no hold | No gate, hold | **Gate, no hold (the design)** | Gate and hold |
|---|---|---|---|---|
| 1 | 6 of 96 | 0 of 96 | **0 of 96** | 0 of 96 |
| 20 | 6 of 48 | 0 of 48 | **0 of 48** | 0 of 48 |
| 1, more looks | 68 of 800 | 0 of 800 | **0 of 800** | 0 of 800 |

- 0 of 944 looks (1856 resets) with the gate, 80 of 944 without gate and hold. Again only the checkers' copies were hit (130 words, none in a copy that is sent).
- This build is tamer than the one that gave 70 of 96. That is why the third row was added after the first two, with its number fixed beforehand: 6 against 0 of 96 alone comes by chance 1 time in 70 (Fisher); 68 against 0 of 800 does not.
- None of 800 means below 0.37 % of single resets (95 %) in this build. It says nothing about another routing.

### Losses: how soon does each sign come?

The reference is stopped at a clock buffer inside the chip, for 1.1 to 1.4 ms. Times from FCLK0's edge that stops it, steps of 8 ns; each includes the two or three FCLK0 clocks of its synchronizer.

| Sign | Seen | Least | Middle | Most |
|---|---|---|---|---|
| A transmit MMCM's lock falls (`STATUS[8]`, `[9]`) | 9600 of 9600 | 0.080 us | 0.088 us | 0.120 us |
| The memories' mark (`STATUS[11]` or `[13]`; by design the mute rises with it) | 9600 of 9600 | 0.088 us | 0.096 us | 0.128 us |
| "Reference lost" (`STATUS[1]`) | 9600 of 9600 | 2.072 us | 3.128 us | 4.152 us |
| The PLL's lock falls (`STATUS[0]`) | **0 of 9600** | | | |
| TX_EN low at the TRIG pad (line 7, 20 losses) | 20 of 20 | 0.120 us | 0.128 us | 0.160 us |

- **The gate and the mute act on the transmit MMCM's lock, not on "reference lost"**, which comes some 30 times later. The mark follows the lock by one clock, 8 ns.
- The PLL's lock bit is no sign at all: it stayed at 1 in every loss, as on 2026-12-25.
- A transmit clock alone (lane 1's MMCM held in reset; line 7): mark after 0.024 us, TX_EN low after 0.056 us, 20 of 20 each. This one only times the logic: the lock is dropped by hand.
- **Not shown:** a reference that drifts, slips or fades, as a synthesizer that locks again may give. An MMCM may hold its lock much longer then. Here the clock stops within one cycle.

### Losses: what is the gate worth?

| Lost references, the checkers running | Without the gate | With it |
|---|---|---|
| first, 800 each, as planned | 3 damaged a pattern | 0 |
| then, 4000 each, added | 20 damaged a pattern | **0** |

- **The order:** by the rule written before the session, fewer than 5 in the 800 without the gate mean "too tame to judge the gate by". There were 3 (3 against 0 comes by chance 1 time in 8), so the
  4000 a row were added after that, their number fixed before that run started. They are judged by themselves: 20 against 0 of 4000 comes by chance 1 time in a million (one-sided Fisher).
- With the gate: 0 of 4800 in both runs, so below 0.063 % (95 %). The older gate, which shut only the checkers' memories and only by the PLL's lock, had 1 of 416.
- All 74 wrong words were in the checkers' copies, 72 of them in lane 1's.
- **Not shown:** that a slower loss is caught as well. What the clocks do before the mark is not undone, and a drifting reference may give them longer than 0.1 us.
  `start`, `place` and `watch` compare the copies after every mark all the same.

### `dctx.py watch`: for how long is it silent?

TX_EN low, or it would have been, by a counter in the FPGA. Ten losses each:

| Loss | Least | Middle | Most | Computed before |
|---|---|---|---|---|
| reference, 1 ms | 1.150 s | 1.246 s | 1.328 s | 1.1 to 1.4 s |
| reference, 100 ms | 1.253 s | 1.260 s | 1.343 s | 1.3 s |
| reference, 1 s | 2.148 s | 2.154 s | 2.168 s | 2.2 s |
| lane 1's transmit clock, 1 ms | 1.148 s | 1.285 s | 1.347 s | 1.1 to 1.4 s |
| with a damaged pattern to write again (`--reload`, 6 of 1 and 100 ms) | 1.750 s | 1.803 s | 1.953 s | 0.6 s more |

- Of each, the last 0.10 s are the check of the places, with the memories open and TX_EN still low. A mute tied to the marks alone would have let that time out on the air.
- `dctx.py start` by itself, right after a loss: TX_EN low for 0.933 to 0.942 s (40 losses).
- The damage in the last row was planted: one bit of one word in one copy. A damage that a loss itself made has not been mended this way yet.

## Never tested

- Anything with a pod: a 117.1875 MHz reference at the transceivers' own pins; a real flip-flop in the loop; the eye search; P2C_CLK at its pins; the S lines' wiring; I2C with the pMCU; a real PPS.
- The shipped bitstream `bitstreams/dctx_3g75.bit`, on any board. Since 2026-12-26 it is version 3, with everything that sections 2, 3, 5 and 7 tested, but with its own clock inputs, pins and routing.
- TX_EN's mute at its own pin, S4: on the bench S4 is an SFP line and stays an input, and the TRIG pad carried the signal (section 7). What the pod does with TX_EN low, and what leaks then.
- `watch --reload` on a damage that a loss made; `watch` for longer than some minutes, or started at power-up (`sw/boot/`).
- A pod's synthesizer that re-locks or loses power while the design runs. The bench only stopped and started its own reference, within one cycle (sections 2 and 7).
- Other Brain-1s, other temperatures.
