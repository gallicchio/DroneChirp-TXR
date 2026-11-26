# Measuring the isolation from the drone's transmit antenna to its GNSS antennas

2026-11-23. A plan for measuring how much of the drone's transmitted signal reaches each GNSS antenna, and what that
does to the two ZED-F9Ps. It is written to be picked up cold, months from now.

**Why it has not been done yet** (Jason): *"it involves biasing the GNSS antennas and somehow figuring out the
amplification."* The GNSS antennas are active: each has an LNA that needs DC on its coax, and its output carries an
unknown gain of about 28-40 dB. This plan solves both problems in two independent ways:
- **Method A (do this first) needs neither.** The ZED-F9P powers its own antenna, exactly as in flight. The F9P then
  measures the interference against its own noise, and both have passed through the same LNA, so the LNA's gain
  cancels. The F9P's C/N0 per signal and its built-in spectrum analyzer (UBX-MON-SPAN) give I/N directly, and I/N is
  the quantity the design decision needs.
- **Method B (the cross-check) solves both head-on.** A bias tee powers the antenna from a current-limited supply,
  with an ammeter to prove the LNA is alive. A VNA measures S21 through the LNA. The LNA's gain comes from its own
  output noise: with the antenna under an RF absorber at a known temperature, the noise is kT + NF + G, so G is
  read off a spectrum analyzer. Isolation = G − S21(dB).

**Nothing here has been measured.** The isolation estimates (32 / 55 / 80 dB) are FRONTEND.md section 3.1's free-space
guesses. The analysis code is [`sim/gnss_timing/isolation_analysis.py`](../../sim/gnss_timing/isolation_analysis.py);
it passes a self-test on synthetic data and reads real PX4 logs, but has not met a real measurement.

---

## 0. The short version

- [ ] **Prepare (bench, 2-3 days):** the test waveforms on the RFSoC DAC (section 5.2); their PSD at the jack on a
      spectrum analyzer; the logger and analysis on a bench F9P (section 9); the DC-bypass injection network (5.4);
      the gain of each GNSS antenna under absorber (6.3).
- [ ] **Coordinate:** site, date and levels with the observatory (section 11).
- [ ] **Field day (one day):** the drone on a non-metallic stand, as flown (section 3).
  1. Baselines: transmitter off; RFSoC off, idle, running; motors (section 7, field steps F1-F3).
  2. Method A: comb signals stepped through the L2 group, L5, the L1 group and E6, then CW tones, then the flight
     waveforms (F4-F7). Both F9Ps log at once.
  3. Yaw, height and transmit-orientation repeats at one level each (F8).
  4. Method B: VNA S21 to each antenna through its bias tee, time-gated (F9).
- [ ] **Analyse:** `isolation_analysis.py cn0 / span / rf / gain / vna / decide` (section 9).
- [ ] **Decide:** section 12's table. It decides whether bands C and D need the consigned L2/L5 notch parts.
- [ ] **Write down** the numbers in section 13 and in FRONTEND.md 3.1.

---

## 1. Purpose and pass/fail

### 1.1 What "isolation" means here

Isolation is the loss from the **transmit jack** (the end of the transmit cable that connects to the antenna, where
the pod's or the RFSoC's PSD is specified) to the **GNSS antenna element**, before its LNA (FRONTEND.md 3.1). It
includes the transmit cable, the BicoLOG's gain toward the GNSS antenna, the airframe and the GNSS element's gain.

The interference at the element is PSD_jack − isolation. It is compared with the thermal noise there, N0 =
−171.5 dBm/Hz (FRONTEND.md 2.2: system noise figure 2.5 dB at the element). The C/N0 loss is 10 log(1 + I/N).
**1 dB of loss is I/N = −5.9 dB.** So the isolation needed for at most 1 dB is:

    isolation_1dB = PSD_jack − N0 + 5.9 dB = PSD_jack + 177.4 dB

### 1.2 The thresholds, per band plan option

From FRONTEND.md 3.2 and `build/gnss_timing/budget.json` (the PSD at the jack in each GNSS group; "worst board" is the
400-board Monte Carlo's worst). The **worst signal in each group** sets the number. The F9P's second band is the
**L2 group**: GPS L2C, GLONASS G2, Galileo E5b and BeiDou B2I, 1197-1257 MHz.

| Band and option | L2 group: isolation for 1 dB (typical / worst board) | L5 (1164-1191) | L1 group (worst: G1) |
|---|---|---|---|
| A 10-350, any | none (PSD under −177 dBm/Hz) | none | none |
| B 200-1100, today's pattern | 48 / 52 dB (E5b) | 54 / 57 | 20 / 23 |
| B, pattern notched 1164-1257 and 1559-1610 | 37 / 41 | 44 / 47 | 10 / 12 |
| **C 900-1875, today's pattern** | **75 / 75** | 74 / 74 | 31 / 33 |
| C, L2 group notched in the pattern (6000 bits) | 56 / 57 (G2) | 74 / 74 (not notched) | 32 / 34 |
| **C, pattern notch + L2/L5 ceramic notches** | **33 / 36** | 45 / 49 | 33 / 35 |
| **D 200-1875, today's pattern** | **70 / 70** | 70 / 70 | 25 / 28 |
| D, L2 group notched in the pattern (6000 bits) | 53 / 53 | 70 / 71 | 31 / 34 |
| D, 30,000-bit noise-shaped pattern (w 3000), no notch parts | 39 / about 42 | 37 / about 40 | - |
| **D, pattern notch + L2/L5 ceramic notches** | **30 / 33** | 43 / 45 | 35 / 38 |
| RFSoC DAC chirp, no digital notch (−107.5 dBm/Hz in band) | 70 | 70 | 70 |
| **RFSoC DAC chirp, digital notch at its −63 dB floor** | **7** | 7 | 7 |

*The 30,000-bit row is RFSOC_VS_ONEBIT.md 1.3 (notches −29.4 dB at L2, −31.4 dB at L5 under −108.8 dBm/Hz); its
worst-board column adds 3 dB by analogy. The RFSoC rows assume RFSOC_VS_ONEBIT.md section 5's −107.5 dBm/Hz at the jack;
the chirp flown in 2025 had no pad and may have been about 10 dB hotter.*

**The estimates these are compared with** (FRONTEND.md 3.1, free space, gains ±6 dB): poor 32 dB (a horizontal
biconical broadside to a GNSS antenna on an arm, 0.5 m), typical 55 dB (vertical biconical under the centre, GNSS
antennas 0.3 m above the frame), good 80 dB (biconical on a 0.5 m mast, GNSS antennas with ground planes, the battery
between).

![decision chart](../images/gnss_timing/isolation_decision.png)

*C/N0 loss of the worst L2-group signal against isolation, for each option (`isolation_analysis.py figure`).
Dotted: FRONTEND.md 3.1's poor, typical and good estimates. Read the measured isolation on the x axis: every
line under 1 dB there is an option that works. The RFSoC with its digital notch (pink, dashed) is under 0.05 dB
everywhere above 20 dB. Typical-board PSDs; the worst board is up to 3 dB worse. The table in 1.2 is this chart's
table view.*

### 1.3 What the measurement decides

The question is **how much L2/L5 notching bands C and D need** (REVB.md: "Antenna isolation... decides whether the
L2/L5 notches stay"):
- above about 57 dB, a notch in the bit pattern is enough and the consigned ceramic L2/L5 notches can go;
- between about 40 and 57 dB, longer noise-shaped patterns may do it, at a cost in line SNR;
- below about 40 dB, the ceramic notches are needed;
- below about 33 dB, even they fail on the worst board.

Section 12 has the full table. For the RFSoC the answer is almost always "the digital notch is enough", provided its
notch reaches the depth that `~/DroneSDR/sequence_notebooks/TODO.md` item T3 measures (the notched chirp on a spectrum
analyzer).

### 1.4 Pass/fail for the test itself

The test is done when it has:
- [ ] the isolation from the jack to **each** GNSS antenna (front F9P = PX4's GPS1, the rover; rear = GPS2, the moving
      base), in the **L2 group, L5, the L1 group and E6**, to ±2 dB, at the worst of the yaw and transmit
      orientations measured;
- [ ] Methods A and B agreeing within 3 dB in the L2 group, or the disagreement explained;
- [ ] the C/N0 loss of each F9P's L1 and L2 signals with the **actual flight waveforms** at flight level, measured or
      extrapolated from the fitted curve;
- [ ] RTK FIXED (NAV-PVT carrSoln = 2) and the moving-base heading (NAV-RELPOSNED relPosHeadingValid) kept through
      the flight-waveform steps;
- [ ] the baseline with the transmitter off: the RFSoC's own emissions near L2 (its DDR4 runs at 1.2 GHz, inside E5b
      and B2I), and the motors' (section 7, F1-F3).

**The flight configuration passes** if the flight waveform costs at most 1 dB of C/N0 on every L1 and L2 signal
after a 3 dB margin is taken off the measured isolation (for attitude, prop rotation and drone-to-drone spread).

---

## 2. What is measured, and the two problems

```
 transmit                                     airframe,                       GNSS antenna (active)
 source  -> [pad/atten] -> transmit cable -> BicoLOG -> air, ground  ->  element -> LNA (G = 28-40 dB) -> cable -> F9P
 (RFSoC DAC                    ^ "the jack" is here                           ^ "the element"                 VCC_RF
  or pod)                      PSD_jack                                       PSD_jack - isolation          powers the LNA
```

- **Problem 1, the bias.** The LNA in the antenna gets its DC on the centre conductor. In flight the F9P supplies it:
  its VCC_RF pin gives the module supply less 0.1 V (about 3.2 V on a 3.3 V board), at most 50 mA (ZED-F9T data sheet,
  same F9 platform; check the F9P's). A VNA or spectrum analyzer gives no DC, so a bare antenna on an instrument is
  dead.
- **Problem 2, the gain.** Whatever is measured at the antenna's connector has been amplified by G, which the
  data sheet gives as, say, "28 ± 2 dB", if at all. u-blox asks for 17-50 dB (ideally 30-40, integration manual
  table 39 and 4.8.4). An S21 through the antenna is isolation's negative plus G, so G must be known to ±1 dB.

**How each method handles them:**

| | Method A (receiver end to end) | Method B (VNA and spectrum analyzer) |
|---|---|---|
| Bias | the F9P, as in flight | a bias tee from a current-limited supply, with an ammeter |
| Gain | cancels: I and N both pass through the LNA; the F9P measures their ratio | measured: the LNA's output noise with the antenna under an absorber (and a Y-factor against the sky) |
| What it gives | I/N at each F9P signal and in 256 bins of each RF block; the C/N0 loss itself; RTK and heading status | isolation against frequency, 10 MHz-2 GHz, with time gating to remove the ground bounce |
| Needs | the F9Ps as flown, a laptop or the RFSoC as logger, the transmit source, a spectrum analyzer for the source | a VNA, a spectrum analyzer, bias tees, a supply, an absorber box |
| Uncertainty | ±0.6 dB on the decision quantity (I/N); ±1.2 dB on isolation (N0 assumed) | ±1.5-3 dB (G ±0.8 dB plus mounting and environment) |
| Radiates at GNSS frequencies | yes, low and stepped | yes, a swept CW at about −40 dBm |

Do A first: it measures exactly what the decision needs, with the receivers that fly. B is the independent check, and
the only way to see the coupling outside the GNSS bands (useful for LNA overload) and to gate out the ground.

Doing both also measures the antenna's real noise floor: isolation_B − isolation_A = N0_true − N0_assumed.

---

## 3. Geometry and setup

**The drone as flown:**
- [ ] On a **non-metallic stand outdoors**: a wooden table on plastic crates, or a wooden or fibreglass frame. No metal
      within 2 m of any antenna. The drone strapped down (it will spin motors in step F10).
- [ ] **Height:** the transmit antenna at least 1.5 m above the ground (so the ground bounce arrives at least 10 ns after
      the direct coupling, which the VNA's gate can separate), then a repeat 0.5-1 m higher. In flight the ground is
      50-120 m away and contributes nothing; on the stand it can dominate a good isolation (a 2 m bounce path with
      −6 dB reflection and a −20 dB GNSS back lobe couples at about −70 dB). If absorber is available (borrow from
      the anechoic chamber), lay it on the ground under the transmit antenna.
- [ ] **Props installed** (carbon props are conductors near both antennas), in their flight positions.
- [ ] **The BicoLOG** in its flight mount and orientation; the **two GNSS antennas** on their flight masts; the
      **battery** installed (it shadows).
- [ ] **Cables routed as flown**, including the transmit cable and any attenuator or pad at the antenna.
- [ ] Photos from four sides; a tape-measure record of every antenna's position (x, y, z from the centre) and the
      transmit antenna's orientation.
- [ ] Weather: dry (wet ground reflects more and changes between runs).

**Repeats** (each at one level once the curve is known, section 7, F8):
- yaw 0°, 90°, 180°, 270° on the stand: the coupling through the airframe should not change; the part that does is the
  environment;
- the transmit antenna's other mounting orientation, if the mount allows it (polarisation);
- tilt ±15° by shimming the stand (flight attitude);
- the second height;
- motors running at hover throttle, if it can be done safely (F10): props move, and the ESCs add their own RFI.

**Loggers:** log both F9Ps' USB from the RFSoC on the drone (it is there anyway; stop `gpsd` first:
`sudo systemctl stop gpsd gpsd.socket`), or from a laptop with USB cables run straight down and away from the
antennas. Leave UART1 (PX4) and UART2 (the moving-base RTCM link) as PX4 set them: the logger changes only the USB
port, and only in RAM.

---

## 4. Frequencies

| Group | Range, MHz | Signals | The F9P (L1/L2 variants: -01B/02B/04B/05B) uses it? | Measure |
|---|---|---|---|---|
| L1 group | 1559-1610 | GPS L1 C/A, Galileo E1, BeiDou B1I (1561.098) and B1C, QZSS L1, GLONASS G1 (1598-1606, FDMA), SBAS | yes | comb over the group; CW at 1561.1, 1575.4, 1602 |
| **L2 group** | **1197-1257** | **Galileo E5b and BeiDou B2I (1207.14 ± 10), GPS L2C (1227.60), GLONASS G2 (1242.9-1248.6)** | **yes: the F9P's second band** | comb over the group; CW at 1207.1, 1227.6, 1246 |
| L5 | 1164-1191 | GPS L5, Galileo E5a, BeiDou B2a, QZSS L5 (1176.45) | only the -15B (L1/L5); the RFSoC's tri-band recording | comb; CW at 1176.5 |
| E6 | 1258-1300 | Galileo E6 (1278.75), BeiDou B3I (1268.52), QZSS L6 | no (a later receiver might) | comb; CW at 1278.8 |
| The chirp bands | A 10-350, B 200-1100, C 900-1875, D 200-1875; the RFSoC's 300-1500 and 600-1200 | the transmitter's own | - | Method B's sweep, 10 MHz-2 GHz (the BicoLOG is rated 30 MHz-1 GHz: above that its gain is unknown) |

Check the F9P's variant and firmware first: MON-VER's extension strings give `MOD=`, `FWVER=` and `PROTVER=`
(`isolation_analysis.py log` polls it into the log).

---

## 5. Method A: the receiver end to end

### 5.1 What the F9P reports

| Message | What it gives here | Notes (u-blox F9 HPG 1.32 interface description, UBX-22008968; ZED-F9P integration manual R16, UBX-18010802) |
|---|---|---|
| **UBX-NAV-SIG** (0x01 0x43) | C/N0 per signal (gnssId, svId, sigId), dB-Hz, integer; qualityInd | the main observable. Signals are mapped to groups by (gnssId, sigId): interface description table 4 |
| **UBX-MON-SPAN** (0x0a 0x31) | per RF block: 256 bins, span, resolution, centre, PGA gain | "comparative analysis rather than absolute". Units: dB per the interface description, **0.25 dB per count per the integration manual (3.18)**; the PGA gain is not included, so the input-referred level is 0.25 × count − pga. Bin frequency: centre + span × (i − 128)/256 in the manual, (i − 127) in the interface description: one bin apart, so the calibration (5.4) settles it. Neither includes the antenna's LNA. Output once a second; one block (L1) or two (L1 and L2) |
| **UBX-MON-RF** (0x0a 0x38) | per RF block: AGC count (0-8191), noisePerMS, cwSuppression (0-255), jammingState, antStatus, antPower | jammingState needs the interference monitor on (CFG-ITFM-ENABLE; PX4 appears to enable it) |
| UBX-NAV-PVT (0x01 0x07) | UTC time; fix; carrSoln (0 none, 1 float, 2 fixed) | the time base for the other messages |
| UBX-NAV-RELPOSNED (0x01 0x3c) | moving-base vector; carrSoln; relPosHeadingValid | on the rover (GPS1) |
| UBX-NAV-SAT, UBX-RXM-RAWX | per satellite; raw observations | for later RTKLIB processing, cycle slips |
| UBX-SEC-SIG | jamming and spoofing state | not in HPG 1.32; newer HPG firmware has it |

**Configuration keys** (CFG-VALSET to the **RAM layer only**, so a power cycle undoes everything; values are output
rates per navigation epoch):

| Key | ID | Value |
|---|---|---|
| CFG-MSGOUT-UBX_MON_SPAN_USB | 0x2091038e | 1 |
| CFG-MSGOUT-UBX_MON_RF_USB | 0x2091035c | 1 |
| CFG-MSGOUT-UBX_NAV_SIG_USB | 0x20910348 | 1 |
| CFG-MSGOUT-UBX_NAV_SAT_USB | 0x20910018 | 1 |
| CFG-MSGOUT-UBX_NAV_PVT_USB | 0x20910009 | 1 |
| CFG-MSGOUT-UBX_NAV_RELPOSNED_USB | 0x20910090 | 1 |
| CFG-MSGOUT-UBX_RXM_RAWX_USB, _RXM_SFRBX_USB | 0x209102a7, 0x20910234 | 1 (optional, `--rawx`) |
| CFG-ITFM-ENABLE | 0x1041000d | 1 (optional, `--itfm`; default off in HPG 1.32) |

With pyubx2 instead of the script's own encoder:

```python
from pyubx2 import UBXMessage, SET_LAYER_RAM, TXN_NONE
cfg = [("CFG_MSGOUT_UBX_MON_SPAN_USB", 1), ("CFG_MSGOUT_UBX_MON_RF_USB", 1), ("CFG_MSGOUT_UBX_NAV_SIG_USB", 1),
       ("CFG_MSGOUT_UBX_NAV_SAT_USB", 1), ("CFG_MSGOUT_UBX_NAV_PVT_USB", 1), ("CFG_MSGOUT_UBX_NAV_RELPOSNED_USB", 1)]
serial_port.write(UBXMessage.config_set(SET_LAYER_RAM, TXN_NONE, cfg).serialize())
```

`~/DroneSDR/GPS-RTK-ZED-F9P-playing/record_gnss_ublox.py` does the same for RAWX; adding `MON_SPAN` and `NAV_SIG` to its
`STATUS_MSGS` makes it a Method A logger too, but it writes no host-time index.

**Free in-flight monitoring already exists.** With PX4's `GPS_DUMP_COMM = 1`, the `.ulg`'s `gps_dump` topic carries each
F9P's UART1 stream, which includes **MON-RF once a second** (checked on `2026-01-15_22_11_25.ulg`: NAV-PVT, NAV-RELPOSNED,
NAV-SAT, MON-RF, MON-HW). `isolation_analysis.py ulg2ubx` extracts it. PX4's `sensor_gps` also logs `noise_per_ms`,
`jamming_indicator` and `jamming_state`. **A finding from that log:** both F9Ps' L2 RF block reported jammingState 2
("interference visible, fix OK") for the whole 100 s, and the front F9P's L1 block for a third of it. Whether the RFSoC
was powered or transmitting then is not recorded. The baselines (section 7, F1-F3) must explain it.

### 5.2 The transmit source and its levels

**Use the RFSoC 4x2 DAC on the drone.** It is the flight transmitter, it can play any waveform, and its digital scaling
is an exact attenuator (0.01 dB). Build these 32,000-sample waveforms (125 kHz line spacing; 32,000 divides 4 GS/s, so
the comb lines are exact). The zc_signal call takes f_start and f_stop:

| Waveform | Band, MHz | Use |
|---|---|---|
| `l2comb` | 1197-1257 | C/N0 curves and MON-SPAN rise, L2 group |
| `l5comb` | 1164-1191 | L5 |
| `l1comb` | 1559-1610 | L1 group |
| `e6comb` | 1258-1300 | E6 (MON-SPAN's L2 block covers it if its span reaches; otherwise method B only) |
| `cw` | one line: 1176.5, 1207.1, 1227.6, 1246.0, 1278.8, 1561.1, 1575.4, 1602.0 | MON-SPAN tone levels; the F9P's CW suppression |
| flight chirps | B 200-1100; C 900-1875; D 200-1875; the 300-1500 of `drone_run.py`; each with and without the GNSS groups zeroed | the real effect at flight level |
| the pod's patterns (optional) | the band-C/D one-bit patterns as ±full scale, resampled to 4 GS/s | emulates the pod, including its pattern notches |

A dense comb with 125 kHz spacing looks like noise to the F9P, whose correlators integrate over milliseconds; the flight
waveform is a comb too. **Use combs, not CW, for C/N0**: the F9P has CW suppression (MON-RF cwSuppression), so a tone
costs less C/N0 than the same power spread out, and would make the isolation look better than it is. Use CW only for
MON-SPAN's tone levels.

**Know the PSD at the jack.** For each waveform, at one reference setting (digital amplitude 0.9 of full scale, the
attenuator at a known step), measure the transmit cable's antenna end on a spectrum analyzer, conducted, through a
20-30 dB pad:
- channel power over the group, RMS detector, RBW 100 kHz-1 MHz, 50-100 averages, divided by the bandwidth: dBm/Hz;
- expect about −85 dBm/Hz for a 60 MHz comb at 0.9 of full scale with no pad (a full-scale sine is about +1 dBm,
  RFSOC_VS_ONEBIT.md 1.6; a comb's crest factor takes 6-8 dB). **Measure it**;
- for a CW, the tone's power in dBm.

Every other level is that reference minus the digital back-off and the attenuator steps (check the attenuator on the
VNA). Fix `DAC_AmplitudeB = 2**15` first: it overflows int16 (REVIEW finding SQ-08), and the wrapped peak sample is a
broadband click that would fill every notch.

**The range needed.** To see the onset (I/N = −13 dB) at poor isolation (32 dB) needs PSD_jack ≈ −152 dBm/Hz; to see
6-10 dB of loss at 80 dB needs about −82 dBm/Hz. That is 70 dB: about 50 dB of digital back-off (the comb stays
16 dB or more above the DAC's −160 dBm/Hz floor) and a 0-30 dB step attenuator. **But the radiated ceiling in
section 11 is −106 dBm/Hz at the jack.** Up to that ceiling the C/N0 method still sees 0.45 dB of loss at 75 dB of
isolation, and every decision threshold in section 12 is 75 dB or less. Above the ceiling, extrapolate from the fitted
curve, or work conducted (5.5).

### 5.3 The step schedule

ON steps of 40 s alternate with OFF steps of 30 s (the DAC playing zeros, so the RFSoC's own state does not change).
Each ON step is compared with the OFF steps on either side, signal by signal, which cancels the slow drift of C/N0 as
satellites rise and set. The first 5 s of each step are dropped (the F9P's C/N0 filter settles in a few seconds).

- [ ] Coarse: from −155 dBm/Hz up in 10 dB steps until the L2-group C/N0 drops by 0.5 dB (watch MON-SPAN's L2 block
      in u-center, or the logger's output).
- [ ] Fine: 3 dB steps from there until the loss reaches 6-10 dB, or the radiated ceiling.
- [ ] Stop early if RTK FIXED is lost or any F9P drops below 6 satellites: that is the answer, and there is no
      reason to radiate more.

A curve takes 8-12 steps, about 12-15 minutes. The schedule CSV is written as the steps are run (by hand, or by the
script that sets the DAC amplitude), with UTC start and stop times:

```
utc_start,utc_stop,state,waveform,f_lo_mhz,f_hi_mhz,psd_jack_dbm_hz,tone_dbm,note
2027-03-14T15:02:00Z,2027-03-14T15:03:00Z,off,,,,,,baseline
2027-03-14T15:03:00Z,2027-03-14T15:03:40Z,on,l2comb,1197,1257,-135.0,,yaw 0
2027-03-14T15:03:40Z,2027-03-14T15:04:10Z,off,,,,,,
2027-03-14T15:04:10Z,2027-03-14T15:04:30Z,on,cw,1227.6,,,-60.0,yaw 0
```

For a notched chirp, add columns `psd_l1`, `psd_l2`, `psd_l5` with the PSD at the jack inside each group (measured
on the analyzer); they override `psd_jack_dbm_hz` there.

### 5.4 Calibrating MON-SPAN at the F9P's antenna port (step A3)

The C/N0 and MON-SPAN rise methods need no absolute calibration. This step pins MON-SPAN's scale anyway: its dB per
count, its offset in dBm and its bin convention. It lets MON-SPAN read the absolute level of any tone at the F9P, and
it measures the antenna's gain without a bias tee (from the floor with the antenna under absorber).

**The injection network: inject a known tone at the F9P's antenna input while DC still reaches the antenna.** Three
ways, best first:

```
 (a) coupler with a DC bypass (recommended; the ammeter is a bonus: the antenna's current, live, all day)

  antenna cable --[RF+DC| BIAS TEE A |RF]--[IN  -20 dB coupler  OUT]--[RF| BIAS TEE B |RF+DC]-- F9P antenna input
                          |DC                       |CPL                     |DC
                          +------( mA meter )-------|------------------------+
                                                    +-- 10 dB pad -- generator (or 50 ohm when idle)
```

- **(a) A −20 dB directional coupler with a DC bypass.** Two bias tees carry the F9P's DC around the coupler: from
  the F9P into tee B's RF+DC port, out of its DC port, through a milliammeter, into tee A's DC port and up the antenna
  cable. The F9P's antenna supervisor sees the antenna as usual. A Mini-Circuits ZFDC-20-5+ (one of the couplers in
  `~/DroneSDR/RFSoC_VNA/Directional Coupler Comparison.ods`) couples 19.5-20.2 dB at 0.9-1.3 GHz, with 1.3-1.4 dB
  main-line loss. Its DC rating is not in that sheet, so the bypass is used rather than trusting its main line with DC.
  The network adds about 2.5 dB of loss after a 28-40 dB LNA: the C/N0 changes by about 0.05 dB, and I/N not at
  all, because I and N lose the same. **Leave it in place for all of Method A**, with the coupled port terminated
  when idle.
- **(b) A GNSS splitter used backwards.** The F9P on the DC-passing output, the antenna on the input (DC-passing), the
  generator on a DC-blocked output (e.g. the Advanced RF W2SGPS1 planned in `record_gnss_x310.py`: port 1 passes DC,
  port 2 is blocked into 200 ohm). The generator reaches the F9P through the splitter's port-to-port isolation,
  roughly 20-25 dB and poorly specified: **measure it on the VNA** at each test frequency, and it becomes a calibrated
  combiner.
- **(c) A 6 dB resistive splitter** with a DC block on the generator's port. The port-to-port loss is a well-known
  6 dB, but DC to the antenna passes through two 16.7 ohm arms: about 0.5 V lost at 15 mA. Only if the antenna is
  happy at about 2.7 V.

**Measure the network** on the VNA at every test frequency: generator port to F9P port (the injection loss, about
20-22 dB for (a)); antenna port to F9P port (the through loss). Measure the generator's output on the spectrum analyzer
at each frequency and level. The RFSoC DAC (the ground board's, or the drone's second DAC) makes a good generator.

**The steps** (conducted: nothing radiates except the coupler's leakage back out through the LNA's reverse
isolation, under −120 dBm):
- [ ] Antenna live, sky in view, the F9P tracking. The noise floor at the F9P port is about
      −171.5 + G − 2.5 + 57 dB ≈ −87 dBm per 500 kHz bin for G = 30 dB.
- [ ] CW at 1575.42 + 5 MHz into the injection port, stepped so that the tone at the F9P port goes from −115 to
      −60 dBm (25 dB under the floor to 25 dB over it) in 5 dB steps, with 1 dB steps near −80 dBm. 30 s on, 15 s off.
      Never more than −30 dBm at the F9P (its absolute maximum is +10 dBm).
- [ ] The same in the L2 block (1235 MHz).
- [ ] `isolation_analysis.py cal`: it fits dB per count (expect 0.25), the offset, the bin convention and the floor
      in dBm per bin. With `--t-sys-k` (the element's system temperature) it also gives the antenna's effective gain.
- [ ] Optional, **the gain without a bias tee**: put the absorber box (6.3) over the antenna and read MON-SPAN's floor
      in dBm per bin: floor = k(T_absorber + T_e) × ENBW × G_eff. The bin's noise bandwidth is not published (taken as
      the resolution); compare with Method B's G to pin it.

### 5.5 The conducted response curve (step A4): the F9P's reaction without radiating

Through the same coupler, inject the `l2comb` (and `l1comb`) at the F9P port, stepped from 20 dB under the noise floor to
10 dB over it. This measures the F9P's C/N0 loss against I/N **without radiating anything**, which checks the
10 log(1 + I/N) model, the CW suppression and where RTK fails. Once that curve is known, each radiated configuration
needs only one or two levels near 2-6 dB of loss to give its isolation.

### 5.6 What to read

1. **C/N0 loss per group** (`cn0`): for each ON step, each signal's C/N0 against the mean of its OFF neighbours; the
   median over the group's signals. Fit `loss = 10 log(1 + 10^((PSD_jack − P1)/10))` for P1, the PSD at the jack where
   I = N. Then:
   - **the PSD at the jack that costs 1 dB = P1 − 5.9 dB**: this is the decision quantity, with no N0 and no G in it;
   - isolation = P1 − N0 (with FRONTEND.md's N0 = −171.5 dBm/Hz, so it compares with the estimates);
   - one step alone also gives an isolation: I/N = 10^(loss/10) − 1. It is best at 2-6 dB of loss.
2. **MON-SPAN rise** (`span`): the ON spectrum over the OFF spectrum, bin by bin, in 0.25 × count − pga. I/N =
   10^(rise/10) − 1, and isolation(f) = PSD_jack(f) − N0 − I/N(f), across each RF block at 500 kHz resolution, in
   seconds. For a CW: the tone's level over the floor around it is I/N in one bin.
3. **MON-RF** (`rf`): AGC, noise and CW suppression per block per step. A PGA or AGC drop with no in-band
   interference means out-of-band overload (the chirp's strong 1300-1500 MHz content, say).
4. **RTK and heading:** NAV-PVT carrSoln and NAV-RELPOSNED flags during the flight-waveform steps.

### 5.7 Uncertainty of Method A

| Term | Size | Note |
|---|---|---|
| C/N0 loss, median over 15-40 signals, ABAB | ±0.1-0.2 dB | NAV-SIG's C/N0 is an integer; the noise dithers it |
| → I/N at 2-6 dB of loss | ±0.3-0.5 dB | δ(I/N) = δloss × 10^(loss/10)/(10^(loss/10) − 1) |
| PSD at the jack | ±0.5 dB | the analyzer's absolute accuracy; the digital steps are exact |
| **The decision quantity (PSD for 1 dB)** | **±0.6 dB** | |
| N0 at the element | ±1 dB | sky and ground temperature, the LNA's NF; enters "isolation" only |
| **Isolation** | **±1.2 dB** | |
| Environment (stand, ground, people near) | ±1-3 dB | measured by the repeats in F8 |

---

## 6. Method B: the VNA and spectrum analyzer, with a bias tee

### 6.1 Biasing the antenna

```
 VNA port 2 or SA <-- 6 dB pad <--[RF| BIAS TEE |RF+DC]<-- GNSS antenna's flight cable <-- antenna (LNA)
                                         |DC
                                   ( mA meter )
                                         |
                              bench supply, 3.3 V, limit 50 mA
```

**Parts:**

| Part | Example | Approx. price (2026) | Note |
|---|---|---|---|
| Bias tee, ×2-3 | Mini-Circuits **ZFBT-4R2GW+** (0.1-4200 MHz, SMA; 500 mA absolute maximum, specified to 200 mA; 30 V at the DC port) | about $129 each (DigiKey) | two for 5.4's DC bypass, one for Method B. Budget: generic 10 MHz-6 GHz SMA bias tees, $15-35; measure their S21 and DC path first |
| The bias tees already on hand | used for the X310 GNSS recordings, antennas 2 and 3 on a shared supply (header of `~/DroneSDR/GPS-RTK-ZED-F9P-playing/gnss-sdr-analysis.py`) | - | identify the model and range |
| Current-limited supply | any lab supply with a current limit | $60-150 if none is free | 3.3 V (or the antenna's rated voltage), limit 50 mA |
| Milliammeter | a DMM on its mA range, or a 1 ohm resistor read in mV | - | burden of a few mV at 30 mA is harmless |
| DC block | e.g. Mini-Circuits BLK-89-S+ | about $30-50 | belt and braces on the instrument side (the tee's RF port is already blocked) |
| Pads | SMA 6, 10, 20, 30 dB | $30-50 each | |

**Voltage.** Use what the F9P gives in flight: VCC_RF = module supply − 0.1 V, about 3.2 V. Measure it once at the
F9P's antenna SMA with a DMM and an SMA breakout, with the antenna connected. The antenna's label or data sheet gives
its range: drone helical antennas are typically 3.0-5 V or 3-16 V, and draw 10-45 mA; LNA gain 28-40 dB. Stay inside
the range; the LNA's gain changes a little with its supply, so match flight.

**Current limit:** 50 mA (the F9P's own VCC_RF limit). A shorted SMA then costs nothing.

**Is it alive?**
- [ ] Turn the supply on last, after every RF connection is made.
- [ ] Current inside the data sheet's range (say 15-30 mA) and steady. 0 mA: open. At the limit: a short.
- [ ] On the spectrum analyzer (preamp on, 1.1-1.7 GHz, RBW 1 MHz): the antenna's noise appears as humps at L5, L2
      and L1 (its filters' shapes), 10-25 dB above the analyzer's own floor. It disappears when the supply is off.

### 6.2 S21 from the transmit jack to the GNSS antenna's cable

- [ ] **VNA:** the Anritsu MT8222A (Drone Lab, to 4 GHz) or the Siglent SVA1032X (RF Lab, to 3.2 GHz); the HP 8753D
      as a third. Port 1 to the transmit cable's antenna end (that is, through the flight transmit cable to the
      BicoLOG); port 2 through a 6 dB pad and the bias tee's RF port to the GNSS antenna's flight cable at the F9P end.
      The measurement plane is then the F9P's input, and the gain measured in 6.3 at the same plane includes the
      cable.
- [ ] **Sweep:** 900-1900 MHz, 1601 points (625 kHz steps), IF bandwidth 100 Hz. A second sweep 10 MHz-2 GHz for the
      out-of-band picture.
- [ ] **Port power about −40 dBm** at the transmit jack (a 20-30 dB pad on port 1 if the VNA cannot go that low).
      This keeps the radiated level at section 11's ceiling, and the GNSS LNA far from compression: its input is at
      most −40 − 32 = −72 dBm at poor isolation.
- [ ] **Response calibration** (thru) with the pads, the bias tee and the test cables in place, the flight cables
      excluded (they are part of what is measured).
- [ ] **Pads, and linearity:**
  - **the LNA's own output noise:** −174 + 2 + 30 dBm/Hz over about 100-150 MHz of passbands ≈ −61 dBm in total, 50 dB
    or more under any VNA receiver's or analyzer's compression. No pad is needed for it;
  - **the test signal:** −40 dBm − 32 dB + 35 dB = −37 dBm at the VNA receiver in the worst case (poor isolation, high
    gain); 0.1 dB linearity holds below about −20 dBm on most receivers. No pad is needed for linearity at this drive;
  - **the 6 dB pad on port 2 is for match:** it cuts the mismatch error between the LNA's output and the VNA to under
    ±0.1 dB;
  - if the drive is raised to −10 dBm (an indoor or shielded test only), put 20 dB on port 2.
- [ ] **Time gate.** Transform to time (the VNA's time-domain option, or `isolation_analysis.py vna --gate-ns 0,8`
      on a saved .s2p with phase). The airframe's paths are under about 2 m (7 ns); the ground bounce from a 1.5 m
      stand arrives at 10 ns or later. Gate 0-8 ns, and report gated and ungated.
- [ ] Save .s2p (Touchstone with phase) for each antenna, transmit orientation, yaw and height.

### 6.3 The LNA's gain from its output noise

With the antenna **inside a box lined with RF absorber** at ambient temperature T_abs (about 295 K), the element sees a
matched load at T_abs, and the LNA's output noise is:

    N_out = k (T_abs + T_e) G             (per Hz)
    in dB: N_out = −174 dBm/Hz + 10 log((T_abs + T_e)/290) + G

with T_e the LNA's noise temperature (NF 2 dB is T_e = 170 K). **Expected:** −174 + 2.0 + 28 = **−144 dBm/Hz** at the
antenna's connector for a 28 dB antenna (−137 dBm/Hz for 35 dB); after 1 dB of cable and bias tee, −145 dBm/Hz, or
−85 dBm in a 1 MHz RBW. The arithmetic (2.0 dB) is 10 log((295 + 170)/290).

**The box:** a cardboard or plastic box lined with carbon-loaded absorber foam (pyramids or 5-10 cm flat sheet; borrow
from the anechoic chamber), at least λ/2 (12 cm at L2) clear of the antenna on every side, closed underneath with
absorber or the antenna's ground plane. It also keeps out cellular and other RFI. A thermometer inside reads T_abs.

**Spectrum-analyzer settings** (SVA1032X or MT8222A in SA mode):
- centre 1380 MHz, span 600 MHz (covers L5, L2 and L1), RBW 1 MHz, VBW 10 kHz or trace averaging 100;
- **RMS (power) detector** and power averaging. A log-average detector reads noise 2.51 dB low: add it back (the
  script's `--detector log`). The instrument's noise marker (dBm/Hz) does both corrections for you;
- preamp on, input attenuation 0-10 dB;
- save the trace as CSV; also save one with the analyzer's input on a 50 ohm load, same settings (its own floor:
  `--sa-floor`). The antenna's noise should be at least 10 dB above it; the correction is then under 0.46 dB, and the
  script applies it.

**The Y-factor, to remove the NF assumption.** Take the box off and point the antenna at the zenith sky: T_cold ≈ 40 K
(5-10 K of sky, plus ground seen through the back and side lobes; ±20 K). Then Y = N_hot/N_cold, and
T_e = (T_abs − Y T_cold)/(Y − 1). Expect Y ≈ 3.4 dB for T_e = 170 K. G then follows from N_hot.

`isolation_analysis.py gain --hot absorber.csv --cold sky.csv --t-hot 295 --t-cold 40 --rbw-hz 1e6 --loss-db 1.0`
gives G, T_e and NF per group, with an uncertainty.

**Uncertainty of G (1σ):**

| Term | Size |
|---|---|
| the analyzer's absolute level at 1.2-1.6 GHz | ±0.5-0.7 dB (check against a known CW; a USB power sensor if one can be borrowed) |
| noise bandwidth of the RBW, detector | ±0.2 dB |
| T_e: Y-factor with T_cold ± 20 K / NF assumed 1.5-3 dB | ±0.3 dB / ±0.7 dB |
| T_abs ± 5 K, absorber coverage | ±0.1-0.2 dB |
| cable and bias-tee loss (VNA) | ±0.1 dB |
| **RSS** | **±0.8 dB with the Y-factor, ±1.0 dB without** |

**Cross-checks:**
- the data sheet's gain (typically ±2 dB);
- the second, identical antenna (the drone has two): same G within about ±1 dB;
- **substitution with a passive reference:** S21 to a passive antenna of known gain at the same mount, then to the active
  one; the difference is G plus the difference of the elements' gains (±2 dB): a coarse check;
- the F9P's own floor under the absorber (5.4).

### 6.4 Isolation, and its uncertainty

The measured S21 is the coupling (−isolation) plus G:

    S21(dB) = −isolation + G     →     isolation = G − S21(dB)

For example S21 = −25 dB with G = 30 dB is 55 dB of isolation. (In "loss" terms: the measured loss, 25 dB, plus G.)
`isolation_analysis.py vna --s21 file.s2p --gain-json gain.json --gate-ns 0,8`.

| Term | Size |
|---|---|
| S21 after a response calibration, high SNR | ±0.2 dB |
| mismatch at the LNA's output with a 6 dB pad | ±0.1 dB |
| G | ±0.8 dB |
| **instrument total** | **±0.9 dB** |
| remounting, cable dressing (repeat 3 times) | ±1-2 dB |
| ground and surroundings (gated: under ±0.5 dB; ungated: ±1-3 dB) | |
| **total for one configuration** | **±1.5-3 dB** |

---

## 7. Procedure

**Bench, before the field day:**
- B1 [ ] **Waveforms.** Build the combs, CWs and flight chirps (5.2) as DAC files; fix SQ-08; check each on the analyzer
       and record its PSD per group at the reference setting (the `psd_*` columns).
- B2 [ ] **Tools.** `isolation_analysis.py selftest` passes. A bench F9P on the roof antenna, with the 5.4 network:
       `log` for 10 minutes, then a conducted `cal` (5.4) and response curve (5.5). This settles MON-SPAN's scale and
       the F9P's reaction before going outside.
- B3 [ ] **Gains.** Each drone GNSS antenna, with its own flight cable, under the absorber and at the sky (6.3). Write G
       on a label on the antenna.
- B4 [ ] **The network.** VNA the injection network and bias tees at every test frequency (5.4, 6.1).

**Field day** (a remote site; section 11's checks done):

- F1 [ ] **Baseline 1: everything off** but the F9Ps (powered by the flight controller), sky in view, 10 minutes of logs.
       RTK base on, at least 300 m away.
- F2 [ ] **Baseline 2: the RFSoC powered, Linux idle;** then the overlay loaded with the DAC playing zeros (DDR4 and clocks
       running), 5 minutes each. This is the comparison's measurement 4: the RFSoC's own emissions, especially near
       1200 MHz (its DDR4 clock, inside E5b and B2I). Look for a spike in MON-SPAN's L2 block and an L2 C/N0 drop.
- F3 [ ] **Baseline 3: motors** at idle and at hover throttle (only if F10's safety conditions hold), transmitter
       off: the ESCs' RFI.
- F4 [ ] **L2 group:** the `l2comb` coarse-then-fine curve (5.3), both F9Ps logging. The most important curve.
- F5 [ ] **L5, L1 group, E6:** the same with `l5comb`, `l1comb`, `e6comb`.
- F6 [ ] **CW tones** at the frequencies in section 4, at two levels each (tone 10-20 dB over MON-SPAN's floor).
- F7 [ ] **Flight waveforms** at flight level (or at −6 dB and extrapolate, if flight level breaks the radiated ceiling):
        each band's chirp with and without the GNSS groups zeroed; watch RTK FIXED and the heading.
- F8 [ ] **Repeats at one level** (the one giving 2-6 dB of L2 loss): yaw 0/90/180/270°, the other transmit
        orientation, tilt ±15°, the second height. Two ON/OFF pairs each.
- F9 [ ] **Method B:** bias tee on one GNSS antenna at a time (its F9P unplugged), VNA S21 at −40 dBm, gated and ungated,
        each configuration of F8. Then the same antenna under the absorber box and at the sky, in place on the
        drone, for G (a check on the bench value).
- F10 [ ] **Motors running** (only if: the drone strapped to a stand rated for its full thrust, props on, the area clear
        by 10 m, a kill switch in hand, a second person): repeat F4's curve at three levels, then F9's S21 in
        CW-time mode at 1227.6 MHz for 10 s. Props at hover throttle modulate the coupling at the blade-pass frequency;
        the CW-time trace shows how much.
- F11 [ ] **Copy the data** before packing up (section 8); photos of the final setup.

---

## 8. Data logging and file layout

**Raw data** (drone measurements live with the drone's code):

```
~/DroneSDR/sequence_notebooks/measurements/<YYYY-MM-DD>_isolation/
    README.md                     what was done, the setup, the photos' names, anything unusual
    steps.csv                     the step schedule (5.3), written live
    f9p_front_<stamp>.ubx(.idx.csv)   from `isolation_analysis.py log` (GPS1, rover)
    f9p_rear_<stamp>.ubx(.idx.csv)    (GPS2, moving base)
    px4/*.ulg                     the flight controller's log, GPS_DUMP_COMM = 1
    sa/*.csv                      analyzer traces: each waveform's PSD at the jack; absorber, sky, terminated floor
    vna/*.s2p                     S21 per antenna and configuration; the network and the bias tees
    geometry.md, photos/          antenna positions, orientations
```

Keep `.ubx` and `.s2p` files (small) with the README; large captures go to `/mnt/nvme2tb/` as the GNSS recordings do.

**Results:** `isolation_analysis.py` writes to `~/pcbs/DroneChirp-TXR/build/gnss_timing/isolation/` (or `--out`).
The numbers go into section 13 below, into FRONTEND.md 3.1 (replacing the estimates), and into REVB.md's open item.

---

## 9. The analysis script

[`sim/gnss_timing/isolation_analysis.py`](../../sim/gnss_timing/isolation_analysis.py). Needs numpy and matplotlib;
`log` needs pyserial; `ulg2ubx` needs pyulog. Its own UBX parser and CFG-VALSET encoder mean it does not need pyubx2.

| Subcommand | Does |
|---|---|
| `log --port /dev/ttyACM0 --out prefix [--rawx] [--itfm]` | CFG-VALSET (RAM, USB only), polls MON-VER, records `.ubx` and a host-time index |
| `ulg2ubx --ulg flight.ulg` | the F9Ps' UART streams from PX4's gps_dump, one `.ubx` per receiver |
| `cal --ubx --schedule [--t-sys-k]` | 5.4: dB per count, offset, bin convention, floor in dBm per bin, G_eff |
| `cn0 --ubx --schedule [--plot]` | 5.6.1: C/N0 loss per group per step; fit of P1, the 1 dB PSD and the isolation |
| `span --ubx --schedule [--cal] [--gain-db]` | 5.6.2: rise over the floor per bin; isolation against frequency; CW levels |
| `rf --ubx --schedule` | 5.6.3: MON-RF per block per step |
| `gain --hot --cold --t-hot --t-cold --rbw-hz [--sa-floor] [--loss-db]` | 6.3: G, T_e, NF per group, with uncertainty |
| `vna --s21 [--gain-json or --gain-db] [--gate-ns]` | 6.4: isolation against frequency, gated |
| `decide --iso-l1 --iso-l2 --iso-l5 [--margin 3] [--worst-board] [--dac-notch-db]` | section 12's table for the measured numbers, and the pattern-notch depth each band needs |
| `figure` | the chart in 1.2 |
| `selftest` | synthetic logs and instrument files through cal, cn0, span, rf, gain and vna; checks the injected numbers come back (they do: L2 52.0 dB fitted for 52.0 injected; 0.249 dB per count for 0.25; G 30.0 dB for 30.0; gated isolation 55.0 for 55.0) |

The logger in outline (what `log` does):

```python
ser = serial.Serial(port, 460800, timeout=0.2)
ser.write(ubx_frame(0x06, 0x8A, valset_payload([(0x2091038E, 1), (0x2091035C, 1), (0x20910348, 1), ...])))
wait for UBX-ACK-ACK (0x05 0x01) carrying 0x06 0x8A          # a NAK means a key this firmware lacks
ser.write(ubx_frame(0x0A, 0x04, b""))                         # poll MON-VER into the log
loop: chunk = ser.read(8192); write it to .ubx; for every complete UBX frame, write host_time,offset,cls,id
```

and the C/N0 analysis:

```python
for each ON step:
    off = the OFF steps either side
    for each signal (gnssId, svId, sigId) with qualityInd >= 4:  loss = mean C/N0 in off - mean C/N0 in on
    per group: median loss, its error (MAD), signals lost
fit per group: loss(P) = 10 log10(1 + 10^((P - P1)/10)) over the steps with 0.1-20 dB of loss
report P1 - 5.9 (the 1 dB PSD at the jack) and P1 - N0 (the isolation)
```

---

## 10. Equipment

**On hand** (evidence in `~/DroneSDR`):

| Item | Where it is mentioned | Use |
|---|---|---|
| RFSoC 4x2 ×2 | everywhere | the transmit source (DAC); the second board's DAC as a calibrated generator |
| USRP X310 (TwinRX, UBX-160), USRP B210 | `SpectrumAnalyzer/README.md` | spare sources for band-limited noise |
| Anritsu MT8222A (VNA and SA, to 4 GHz, Drone Lab); Siglent SVA1032X (SA and VNA, 9 kHz-3.2 GHz, RF Lab); HP 8753D (VNA, RF Lab, GPIB) | `vna/README.md` | Method B; the PSD at the jack |
| An anechoic chamber (RF Lab) | `vna/README.md` | absorber to borrow |
| ZED-F9Ps (two on the drone, others on the bench), ZED-F9T ×2 | `GPS-RTK-ZED-F9P-playing/README.md` | the receivers; a bench F9P for the dry run |
| LBE-1421 ×2 | GPSDO-comparison | the RFSoC's reference |
| Two 4-way GPS splitters; the Advanced RF W2SGPS1 2-way (planned in `record_gnss_x310.py`) | GPSDO README; record_gnss_x310.py | injection option (b) |
| Bias tees and a supply (two in use for the X310 recordings) | `gnss-sdr-analysis.py` | Method B, option (a)'s bypass |
| Mini-Circuits couplers: ZFDC-20-5+, ZFDC-10-5+, ZFDC-10-182+, ZHDC-10-63-S+, ZHDC-16-63-S+ (in a comparison sheet; check which are in the lab) | `RFSoC_VNA/` | the −20 dB injection coupler |
| BicoLOG 30100 | JACOBS_2026_REQUIREMENTS.md row 16 | the transmit antenna |

**To buy or borrow** (approximate prices, 2026):

| Item | Approx. | Note |
|---|---|---|
| Bias tees, Mini-Circuits ZFBT-4R2GW+, ×2-3 | $129 each | or $15-35 generic ones, measured first |
| −20 dB coupler (ZFDC-20-5+ class), if none is on hand | $100-150 | |
| DC blocks ×2 | $30-50 each | |
| SMA pads 6/10/20/30 dB, terminations | $30-50 each; $10-30 | |
| Step attenuator: manual 0-70 dB (used HP 8494/8495 class) or programmable 0-60 dB (Mini-Circuits RCDAT-6000-60) | $100-300 used; $700-900 new | for the level steps beyond the DAC's digital range |
| RF absorber: a box's worth (flat or 10-20 cm pyramids) | $50-200, or borrow | for G (6.3); more under the stand if the chamber can spare it |
| Current-limited bench supply | $60-150 | if none is free |
| Non-metallic stand: wooden table, crates, a fibreglass or wooden frame 2-3 m tall; ratchet straps, sandbags | $50-200 | |
| A USB power sensor (Mini-Circuits PWR-6GHS class) | $900-1,300, or borrow | optional: checks the analyzer's absolute level |
| A thermometer for the absorber box | $15 | |

---

## 11. Safety and licensing

**The concern is real.** Transmitting in a GNSS band, even into an antenna at a low level, degrades receivers nearby.
Their signals arrive at about −130 dBm (−171.5 dBm/Hz of noise at the element), so very little is enough. In US rules
the GNSS bands sit in restricted bands (47 CFR 15.205: 960-1240 MHz and 1435-1626.5 MHz), where only spurious
emissions are allowed without an authorization.

**How this plan keeps the test harmless:**
1. **Conducted wherever the physics allows.** The F9P's response curve (5.5), MON-SPAN's calibration (5.4), the
   waveforms' PSD (5.2) and the antennas' gains (6.3, the antenna passive in a box) radiate nothing. Only the coupling
   itself, which is through the air, has to be radiated.
2. **A radiated ceiling in the GNSS bands:** at most **−101 dBm/Hz EIRP (−41 dBm in any 1 MHz)**, the level of the
   general emission limit above 960 MHz (47 CFR 15.209: 500 µV/m at 3 m). With up to 5 dBi of BicoLOG gain at L-band
   (it is rated to 1 GHz; the gain above is unknown), that is **−106 dBm/Hz and −46 dBm per CW tone at the jack**. The
   step plan never exceeds it; beyond it, extrapolate.
3. **Distance:** at that ceiling, a GNSS receiver with 0 dBi toward the drone, in line of sight, loses 1.5 dB of C/N0 at
   100 m, 0.2 dB at 300 m and 0.02 dB at 1 km (free-space loss at 1.23 GHz: 74, 84 and 94 dB). **Keep everyone else's
   GNSS 300 m away** or more, the RTK base included (it is a victim too, FRONTEND.md 3.6).
4. **Short:** ON steps of 30-40 s, stepped up only until the answer is clear (5.3); a total radiated time under 30
   minutes per session; the schedule CSV is the log of every emission.
5. **Remote site:** away from airports and heliports (aircraft use GNSS approaches), highways, and farms using RTK
   steering; not under a flight path.
6. **Coordinate with the observatory** (the drone is flown by its radio astronomers, at their telescopes):
   - tell them the date, times, frequencies, the maximum EIRP and the site, in writing;
   - ask what GNSS-disciplined equipment they have within 1 km (masers steered by GPS, time servers, their own RTK);
   - schedule when the telescope is not observing, as for the flights;
   - ask their spectrum manager whether the institution's experimental authorization covers it, or whether one is
     needed (in the US an FCC experimental licence under Part 5); keep the step log for them;
   - offer them the data: their RFI monitors may see the test, which is a useful cross-check.
7. **Motors:** only strapped down to a stand rated for full thrust, area clear by 10 m, a kill switch in hand, a second
   person, props checked; never with people near the arms.
8. **RF safety:** the levels here are microwatts; the hazards are the props and the battery.

---

## 12. What the results change

Take the **smallest** isolation measured in each group (over both antennas, yaw, orientation and height), and
subtract a **3 dB margin** (attitude in flight, prop rotation, drone-to-drone spread). Call it I. Then
`isolation_analysis.py decide --iso-l2 ... --iso-l5 ... --iso-l1 ...` prints the full pass/fail table. In short, for
the L2 group:

| I in the L2 group | Pod, band C | Pod, band D | Pod, band B | RFSoC DAC |
|---|---|---|---|---|
| **75 dB or more** (above the "good" estimate) | nothing needed, even today's patterns | nothing needed | nothing needed | nothing needed |
| **57-75 dB** | the L2-group notch in the pattern (6000 bits) is enough; **drop the ceramic L2 notches**: the HI line stays flat and 1100-1300 MHz stays in band | the same (needs 53) | today's pattern is enough above 52 dB (L5 above 57) | the digital notch (free) |
| **45-57 dB** | the notch must be 74.5 − I = 17-30 dB under the in-band PSD: a 30,000-bit noise-shaped pattern (24-31 dB) at a cost of 4-8 dB of line SNR, or keep the ceramic notches | 69.7 − I = 13-25 dB: the 30,000-bit pattern is enough (needs 39-42); ceramic notches optional | the pattern notch (1164-1257) is needed below 52 dB | the digital notch |
| **36-45 dB** | **ceramic L2/L5 notches + the pattern notch** (needs 33-36) | ceramic notches + pattern notch (needs 30-33), or the 30,000-bit pattern down to about 42 | pattern notch (needs 37-41) | the digital notch |
| **under 36 dB** | fails on the worst board even with the ceramic notches: raise the GNSS antennas (mast, ground planes), attenuate band C by (36 − I) dB, or fly the F9Ps L1-only in C | fails below 33 on the worst board: the same remedies | pattern notch marginal below 41 | the digital notch still works; it needs its measured depth ≥ 69.9 − I dB (TODO.md item T3) |

**The other groups:**
- **L1 group (G1 is the weak point: the pattern's notch is shallowest there):** C and D need 25-38 dB, depending on
  the option (1.2). If I_L1 is below
  about 38 dB, deepen the pattern's notch at 1598-1606 MHz or turn GLONASS off in the F9Ps (CFG-SIGNAL).
- **L5:** matters only for an L5 receiver (the F9P-15B, the RFSoC's tri-band recording, a later receiver). C's and D's
  6000-bit patterns do not notch L5; with the ceramic notches they need 43-49 dB.
- **E6:** nothing uses it today. Record it for the future.

**What else changes:**
- **FRONTEND.md 3.1** gets measured numbers in place of the 32 / 55 / 80 estimates; budget.py's isolation constants
  (section 3) follow, and FRONTEND.md 3.2's tables are rerun.
- **REVB.md:** the open item "Antenna isolation" is closed, and rows C and D keep or lose their L5/L2 notch parts.
- **The RFSoC's flights:** the GNSS groups must be zeroed in its chirp whenever I is under 70 dB (likely). The
  300-1500 MHz chirp in `drone_run.py` today has no notch.
- **RFSOC_VS_ONEBIT.md section 5:** the self-interference table at the measured isolation; its scorecard row "Self-interference
  into the F9Ps" stands or falls with it.
- **The pod's rev B GNSS front end** (FRONTEND.md 3.3-3.4): the airframe coupling also bounds the re-radiation loop;
  at the measured isolation, check the −19 dB limit on the pod's GNSS-input-to-transmit-jack S21.

---

## 13. Results (fill in)

| Date | Antenna | Group | Method | Configuration | Isolation dB | ± dB | PSD for 1 dB at the jack, dBm/Hz | Note |
|---|---|---|---|---|---|---|---|---|
| | front (GPS1) | L2 | A, C/N0 | yaw 0, h 1.5 m | | | | |
| | front (GPS1) | L2 | A, MON-SPAN | | | | | |
| | front (GPS1) | L2 | B, gated | | | | | |
| | rear (GPS2) | L2 | ... | | | | | |

| Antenna | G (dB) at L1 / L2 / L5 | T_e (K) | Current (mA) at V | Data sheet G |
|---|---|---|---|---|
| front | | | | |
| rear | | | | |

| Baseline | L2 C/N0 change | MON-SPAN L2 block | Note |
|---|---|---|---|
| RFSoC idle / overlay running, DAC zeros | | | the 1200 MHz DDR4 clock? |
| motors at hover | | | |

---

## Sources

- **This repository:** FRONTEND.md (2.2 N0, 3.1 the estimates, 3.2 the PSD at the jack, 3.5 the fixes, 6 the phased
  plan's phase 2); GATEWARE.md 6 (the F9P's messages); REVB.md; RFSOC_VS_ONEBIT.md (sections 1.3, 5, 8: the DAC's notch,
  self-interference, measurement 4); `sim/gnss_timing/budget.py` and `build/gnss_timing/budget.json` (the PSDs in 1.2).
- **u-blox** (local copies in `~/DroneSDR/GPS-RTK-ZED-F9P-playing/ublox_docs/`):
  - *u-blox F9 HPG 1.32 Interface Description*, UBX-22008968: UBX-MON-SPAN (3.14.12), UBX-MON-RF (3.14.9), UBX-NAV-SIG
    (3.15.18), UBX-NAV-PVT (3.15.13), UBX-NAV-RELPOSNED, signal identifiers (table 4), CFG-MSGOUT keys (6.9.13),
    CFG-ITFM (6.9.8);
  - *ZED-F9P Integration Manual*, UBX-18010802 R16: the spectrum analyzer (3.18: "256 spectrum data points (0.25 dB
    units)"), jamming monitoring (3.14.2), antenna specifications (table 39: 17-50 dB, NF under 4 dB), VCC_RF (4.4.1.3:
    300 mA short-circuit limit with 10 ohm), RF input checklist (4.8.4: 30-40 dB ideal);
  - *ZED-F9T-00B data sheet*, UBX-18053713 (same F9 platform): RF_IN absolute maximum +10 dBm; VCC_RF = VCC − 0.1 V,
    50 mA.
- **pyubx2** 1.3.0 (vendored in `~/DroneSDR/GPS-RTK-ZED-F9P-playing/semuconsulting/`): message definitions and the
  MON-SPAN plotting example.
- **Mini-Circuits** ZFBT-4R2GW+ data sheet (0.1-4200 MHz; 500 mA, 30 V); DigiKey listing (about $129).
- **47 CFR 15.205** (restricted bands; 960-1240 and 1435-1626.5 MHz) and **15.209** (general limits; 500 µV/m at 3 m
  above 960 MHz).
- **Jason's notes:** `~/DroneSDR/vna/README.md` (instruments), `RFSoC_VNA/` (couplers), `GPS-RTK-ZED-F9P-playing/`
  (`record_gnss_ublox.py`, `record_gnss_x310.py`, `gnss-sdr-analysis.py`), `plane_setup/px4-setup.md` (GPS1/GPS2,
  GPS_DUMP_COMM), `telescope_drone_pathing/logs/2026-01-15_22_11_25.ulg` (the MON-RF check).
