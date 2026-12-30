# The recording format (parity item P18; shared by both boards)

A shared specification, identical in both repos (docs/PARITY.md). Owner: the gateware agent. Version 1, 2026-11-25; **version 2, 2026-12-29**
(section 3.1; the ECP5 board's recorder writes it). The sample files are the same in both; readers take both.

Both boards record the same files, so one post-processing pipeline serves either:
- the ECP5 board writes them from its gateware and firmware (gateware/RECORDER_PLAN.md);
- the pod writes them from the Brain-1's Linux daemon.

Where a board differs (its line rate, its timebase), the difference is a number in `SESSION.TXT`, never a change of
layout.

## 1. A session

Everything recorded between one record start and one record stop. A session directory holds:

| File | Contents |
|---|---|
| `LANE0_L1.2B`, `LANE1_L1.2B` | the L1/E1 window of antenna 1 and antenna 2 (always) |
| `LANE0_B1I.2B`, `LANE1_B1I.2B` | B1I (the site option; absent otherwise) |
| `META.BIN` | the metadata stream (section 3) |
| `SESSION.TXT` | the session description, JSON (section 4) |

- **The directory's name:** `DCR_<board>_<YYYYMMDD>_<HHMMSS>`, in UTC.
  - `<board>` is `E` for the ECP5 board and `P` for the pod.
  - The time is from the F9P (NAV-PVT) at record start. Before the F9P has a fix, the name is
    `DCR_<board>_BOOT<n>_<s>`: the boot count, and seconds since boot.
- **The filesystem:** none on the ECP5 board's microSD. The recorder writes one stream, and `gateware/tools/reccard.py` (DroneChirp-ECP5) makes these
  files from it on a computer (gateware/RECORDER_PLAN.md 3.3 and 4; the plan of 2026-12-26, which the owner has not yet confirmed). FAT32, the plan before,
  ends a file at 4 GiB, which is 22.9 minutes of one channel. On the pod, a recording partition on the Brain-1's card.

## 2. The sample files

**The packing: exactly GNSS-SDR's `Two_Bit_Packed_File_Signal_Source`:**
- `item_type=byte`, `sample_type=iq`, `big_endian_bytes=false`.
- Four 2-bit items a byte: bits 1:0 = I of sample n, bits 3:2 = Q of sample n, bits 5:4 = I of sample n + 1, bits
  7:6 = Q of sample n + 1.
- The codes are the requantizer's (GATEWARE.md 2.2), with v = floor(y / T) clipped to -2..1 and the value 2v + 1:

| Code | Value |
|---|---|
| `00` | +1 |
| `01` | +3 |
| `10` | -3 |
| `11` | -1 |

- **The rate:** 6.25 MS/s complex in every channel, so 3.125 MB/s a file.

**Centres:**

| Channel | f_c |
|---|---|
| L1/E1 | 1575.420 MHz |
| B1I | 1561.098 MHz |

The exact centre each board realised (its NCO's quantisation) is in `SESSION.TXT`.

**One sample lattice:**
- Sample k of every file in a session is the same instant: the boards equalise the channels' group delays
  (GATEWARE.md 1.4).
- Sample 0's time is given in `SESSION.TXT` and in `META.BIN`'s START record, as a timebase count and a TX bit index.

**Nothing but samples:**
- A file holds no headers.
- A gap (a receiver reset, a CDR relock, a ring overflow) is written as exactly the missing number of filler samples:
  I = Q = +1, -1, +1, -1, and so on.
- So a file's sample count always equals the elapsed lattice samples, and a GAP record (section 3) says where and why.

**Reading:**
- **GNSS-SDR:** `Two_Bit_Packed_File_Signal_Source`, `sampling_frequency=6250000`, one source per file, with
  `freq` = the file's f_c. It tracks GPS L1 C/A, Galileo E1 and BeiDou B1I.
- **PocketSDR:** for BeiDou-3 B1C, inside the L1/E1 window; GNSS-SDR does not track it. Convert with
  `baseband_convert.py` (DroneChirp-TXR sim/gnss_timing), which also writes `ibyte` files and the GNSS-SDR
  configuration.

## 3. `META.BIN`: the metadata stream

**Records.** A sequence of records, little-endian, each 8-byte aligned:

| Field | Type | Meaning |
|---|---|---|
| `type` | u16 | the record type (below) |
| `len` | u16 | payload bytes |
| `stamp` | u64 | the board's timebase count when the record's event happened (unit: `SESSION.TXT` `tick_hz`) |
| payload | `len` bytes | |
| pad | 0-7 bytes | zeros, to the next multiple of 8 |
| `crc` | u32 | CRC-32 (IEEE) of `type` through payload |
| pad | 4 bytes | zeros |

**Reading rules:**
- A reader skips records it does not know (by `len`), and stops at a bad CRC.
- **The timebase:**
  - ECP5: the dp count, 8 ns at 5 Gb/s.
  - Pod: the P2C_CLK cycle count. Its 8 ns-scale fine part goes in the records that need it.
  - Convert to lattice samples with `SESSION.TXT`'s `tick_at_sample0` and `ticks_per_sample`.

**Record types:**

| type | name | payload |
|---|---|---|
| 0x0001 | START | u32 version (1); char[4] board ("ECP5" or "POD "); u32 line_rate_mbps; u64 tx_bit_at_sample0; u32 channels (bit 0 lane 0 L1, 1 lane 1 L1, 2 lane 0 B1I, 3 lane 1 B1I); f64 f_c[4] (Hz); f32 T[4]; f32 sigma[4] |
| 0x0002 | BLOCK | one a block: 0.8 ms, 5,000 samples a channel. u32 block; u64 first_sample; u64 tx_bit_index; i32 k_minus_ktx; u32 flags (bit 0 filler in it, 1 slip, 2 overflow, 3 RX_SEL, 4 GNSS_EN, 5 TX on, 6 pattern running, 7 canceller on); u32 ring_peak_bytes; u16 pattern_id; u16 bank |
| 0x0003 | PPS | u8 source (0 GPSDO, 1 F9P A TIMEPULSE, 2 F9P B TIMEPULSE); u8 sub_units (ECP5 4 = quarter ticks, 2 ns; pod 8 = eighths); u16 sub; u64 lattice_sample; u32 interval_ticks; i32 qerr_ps (from that F9P's TIM-TP; 0 for the GPSDO) |
| 0x0004 | GAP | u64 first_sample; u64 n_samples; u32 reason (1 RX reset, 2 CDR relock, 3 ring overflow, 4 mode change) |
| 0x0005 | EVENT | u32 code (1 CDR slip, 2 fold, 3 band change, 4 TX on, 5 TX off, 6 pattern start, 7 delay set, 8 eye scan, 9 F9P keys re-applied, 10 card stall over 100 ms); i64 value |
| 0x0010 | UBX | u8 source (1 F9P A, 2 F9P B); u8[3] 0; the UBX frame as received (sync chars through checksum): RXM-RAWX, RXM-SFRBX, NAV-PVT, TIM-TP, MON-COMMS |
| 0x0011 | F9P_LINK | u8 source; u8 ready; u16 0; u32 nacks; u32 recoveries; u32 checksum_failures; u32 bytes (counts since the session start, once a second) |
| 0x0020 | MAVLINK | the MAVLink 2 frame as received (magic 0xFD through the checksum, and the signature if present) |
| 0x0030 | PMCU | once a second: u16 status; u16 0; the pMCU's shared telemetry block (the 0x4200 block, PARITY.md 1.3) as read; then the board's own block (ECP5 0x4100), its length in u16 |
| 0x0040 | SNAPSHOT | the in-flight monitor (ECP5; n/a on the pod): u64 tx_bit_index of the first bit; u32 n_words; u32 bits_per_word (40); the raw words, LSB first |
| 0x0050 | IMU | u8 pin (1 INT1, 2 INT2); u8[3] 0; u32 count (an event, or one a second as a count) |
| 0x00FF | END | u64 samples_written a channel; u32 gaps; u32 overflow_bytes |

### 3.1 Version 2 (2026-12-29)

Written with the ECP5 board's recorder (`gateware/firmware/rec.c`, `recin.c`, `rec_board.c`); `gateware/tools/recmeta.py` reads both versions.
START says which one it is; a record that is not in this table is as in version 1.

| type | name | payload in version 2 |
|---|---|---|
| 0x0001 | START | the same fields, version = 2. `tx_bit_at_sample0` is the line bit in the middle of sample 0's weights: 40 x the timebase count, + 0-39. The middle of sample k is that + 800 k |
| 0x0002 | BLOCK | **one a frame of the card** (258,048 samples a channel at L1/E1, 129,024 with B1I) in place of one every 0.8 ms, which took 94 % of the metadata's room. u32 frame; u64 first_sample; u64 tx_bit_index (the bit that the pattern player was at in the middle of first_sample, counted from its start; two's complement if it started later; 0 with no pattern running); i32 k_minus_ktx (the last fold's, before the recording; the SNAPSHOT records hold today's); u32 flags; u32 ring_peak_bytes; u16 pattern_id (the low half of the pattern's CRC-32); u16 bank (BAND_DRIVEN); u32 n_samples; u32 outer[4] (how many of each channel's I and Q values are +-3); u32 T[4]. Its `stamp` is when the first sample left the down-converter: for the sample's time use first_sample |
| | flags | bit 0 filler in this frame or a hole before it; 2 a hole before it; 3 RX_SEL; 4 GNSS_EN; 5 TX on; 6 pattern running; 7 canceller on; 8 a buffer was late, some of this frame's samples are wrong. (Bit 1 is not used: a slip shows in the SNAPSHOTs) |
| 0x0003 | PPS | lattice_sample is **i64** (an edge just before sample 0 is negative) |
| 0x0004 | GAP | reason: the low byte as before (1 RX reset, 2 CDR relock, 3 ring overflow, 4 mode change); bits 8 and up: the lane + 1, 0 for all lanes |
| 0x0005 | EVENT | more codes: 9's value is the receiver (0 A, 1 B), 10's the pause in us; 11 the transmitter came back after a loss of lock (`firmware/super.h`); 12 the samplers' clock broke, the session ends; 13 the receivers' switches (bit 0 RX_SEL, 1 GNSS_EN) |
| 0x0011 | F9P_LINK | the same fields, now with the source and ready in front: u8 source; u8 ready; u16 0; u32 nacks; u32 recoveries; u32 checksum_failures; u32 bytes |
| 0x0030 | PMCU | u16 the pMCU's STATUS; u16 the power readings' age, ms; u16 length and the 0x4200 block (temperatures, detectors, the IMU's readings, pressure); u16 length and the board's own block (ECP5: 0x4100, the rails). A block that was not answered has length 0 |
| 0x0040 | SNAPSHOT | a raw burst of a sampler, one bit a sample: u64 the line bit of the first bit (as START counts them); u32 n_words; u16 bits_per_word (40); u8 source (0 the in-flight monitor, 1 lane 0, 2 lane 1); u8 0; the raw words, LSB first. By turns the two receivers together and the monitor, one a second |
| 0x0050 | IMU | u8 pin; u8[3] 0; u32 the number of edges so far; `stamp` is the last edge's. At most ten a second a pin |
| 0x00FF | END | u64 samples_written; u32 gaps; u32 overflow_bytes; **u32 records_lost; u32 bytes_lost** (records that found the buffer full) |

**What is made smaller before it is recorded, and what is not.** The two receivers make 10 Gb/s. The board keeps, all the time, 6.25 MS/s
of 2 bits a channel: a fixed linear filter, an oscillator whose phase is known at every sample, and two bits. It does not search for
satellites, track them, or take the pattern out: those can go wrong, and after the flight they can be done again. The raw bursts keep the
whole 2.5 GHz of both receivers and of the monitor, 16 us of it once a second (ECP5: 2048 words, 81,920 bits).

## 4. `SESSION.TXT`

One JSON object, written at record start and rewritten at record stop.

**Version 2** (the ECP5 board's): `start_utc` (null before a receiver knew it), `uptime_ms`, `T` in the filter's units, `media.group`, the
patterns' lengths and CRCs, the delay word, the band and the attenuators at the start; and at the end `end_utc`, `samples_written`, `gaps`,
`frames_dropped`, `records`, `records_lost`, `error`. Sigma follows from BLOCK's `outer` and `T`. Version 1:

```json
{"version": 1, "board": "ECP5", "board_serial": "...", "firmware": "...", "gateware": "...",
 "start_utc": "2026-11-25T18:00:00Z", "start_gps_week": 2394, "start_gps_tow_s": 324018.0,
 "line_rate_mbps": 5000, "tick_hz": 125000000, "tick_at_sample0": 123456789, "ticks_per_sample": 20.0,
 "tx_bit_at_sample0": 2469135780, "samples_per_block": 5000,
 "channels": [{"file": "LANE0_L1.2B", "lane": 0, "band": "L1", "f_c_hz": 1575420000.0, "rate_sps": 6250000,
               "decimation": 800, "T": 1.0, "sigma": 1.0}],
 "media": {"target": "microSD", "cid": "...", "qualified": true},
 "ended": true, "samples_written": 0, "gaps": 0}
```

- **The times:** `start_gps_*` comes from the PPS and TIM-TP: the GPS second of the first PPS, and the TX bit of that
  PPS's tag.
- **The per-board constants** (GATEWARE.md I11) are added as `"constants": {...}` when the boards have them.

## 5. Changes

A change to this file is a parity item. Bump `version` in the START record and in `SESSION.TXT`, and keep readers
accepting every earlier version.

## 6. What a recorder and a reader must do to keep section 2's promise (audit of 2026-12-28, topic gnss)

Section 2 says that sample k of a file is instant k, with filler where samples are missing. An audit found that the only reader there
was broke that promise in silence: a frame that the ECP5 board's recorder could not store made each file 129,024 samples (20.644 ms)
short and moved everything behind it (DroneChirp-ECP5 `docs/audit_2026-12-28/gnss/REPORT.md` 3.1; `gateware/RECORDER_PLAN.md` 10).
The reader is mended. These rules hold for both boards; none changes a file's layout.

**The recorder** (the ECP5 board's gateware and firmware, written on 2026-12-29; the pod's gateware and daemon are not):

1. **One counter of lattice samples, in gateware.** It counts every sample the down-converter puts out from sample 0 of the session,
   whether or not the sample is stored, and nothing resets it during a session: not a full ring, not a receiver reset, not a CDR relock.
2. **Every sample number that is stored is that counter, latched in gateware:** `first_sample` of a BLOCK and of a GAP record, and the
   first sample in the header of a frame on the ECP5 board's card. It is never worked out from how much was written, in gateware or in
   software: such a number cannot see what was not written, and then nothing can mend the file.
3. **An overflow flag.** When the store cannot take samples the recorder drops whole pieces (on the card, whole frames), never a part of
   one. Gateware holds a sticky flag, a count of what was dropped, and the first sample and length of the run being dropped. The software
   reads them and writes a GAP record (reason 3) as soon as it stores again, sets flags bits 0 and 2 of the next BLOCK record, and counts
   `gaps` and `overflow_bytes` for END and `SESSION.TXT`.
4. **The filler.** I = Q = +1 for the gap's first sample, then -1, +1 and so on. A gap starts and ends on an even sample (rounded
   outwards if need be), so the filler is whole bytes of 0xF0 (codes `00`, `00` for the first sample, `11`, `11` for the second).
   - Where the recorder still has room (a receiver reset, a CDR relock, a change of mode), it writes the filler into the stream itself.
   - Where it has none (the ring is full), the ECP5 board's card holds no filler: the frames follow one another on the card, the next
     header's first sample is further on, and the reader writes the filler from the difference. The pod's daemon, which writes the
     files directly, writes the filler when it can store again.
5. **The count at the end.** END's `samples_written`, `SESSION.TXT`'s `samples_written` and, on the card, the last frame's header all hold
   the counter's value at the stop, so samples lost just before the stop are filled too.
6. **Metadata that cannot be stored is counted and reported,** not dropped in silence. On the ECP5 board's card the BLOCK records alone
   (56 bytes every 0.8 ms: 70.0 kB/s) took 94 % of the default layout's room (74.4 kB/s; computed, `recording_calc.txt` in that audit's
   folder). So version 2 has one BLOCK record a frame (section 3.1).

**A reader that makes the files** (`gateware/tools/reccard.py` on the ECP5 board does all of this since 2026-12-28; its `selftest` holds the cases):

1. It writes the filler for every sample that the headers show to be missing, says on the screen how many and where, and lists them in
   `SESSION.TXT` under `"reader"`: `{"filled": [[first_sample, n_samples, "why"], ...], "filled_samples": n, "unproven": null, "error": null}`.
2. It ends with an error, and writes the reason into `"error"`, if sample numbers contradict one another, if a file does not hold exactly
   the count, or if the recorder's own count is not what was read. A file with a wrong time axis must not look like a good one.
3. A session without an end: the last piece is not proven whole (on the card, old data may lie behind a good header). The reader names
   it in `"unproven": [first_sample, n_samples]`; a program that uses the files stops there.

**A program that uses the files** does not track through filler: the GAP records and `"reader"` say where it is. The carrier's phase
before and after a gap is on one time axis, which is what the filler is for.

