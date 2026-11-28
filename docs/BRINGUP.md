# DroneChirp-TXR bring-up notes

Steps and options for the first boards. Each section names who added it and why.

## The precision rails' voltages at their loads (pod power helper, 2026-11-27)

On RC2 both precision LDOs sense locally (SNS on OUT; SIMULATION_PLAN.md section 5, rule (b)). U406's set point is
raised to 2.580 V (R418 17.2 k) so the far loads stay in range past the copper drop. Check that on the first boards,
with the CML loads running (the flip-flops and the fanout enabled, so +2V5_CML carries its static ~0.6 A):

- **+2V5_CML:** at U103 (ADCLK944, its VCC pins 8/13) and at U201 and U301 (NB7V52M, pin 12). Each must lie within
  **2.375-2.625 V**.
  - The design's corners: U103 2.399 V at the low corner; the NB7V52Ms 2.583 V at the high corner (2.614 V with no
    load).
  - If U103 reads under ~2.42 V on a typical board, the drop is larger than modelled. Report it: that is the case for
    RC3's remote sense (docs/LAYOUT.md, RC3 candidates).
- **+3V3_PLL** at U102 (LMX2572) pin 15: within 3.0-3.5 V. The design's low corner is 3.175 V.
- **The INA3221 (U410) channels** read at the shunts, so they read higher than the loads by the copper drop: about
  0.12 V on +2V5_CML at full load.

## Q501's tab temperature against the Tj model (Pod fix agent 7, 2026-11-27; the coordinator's RC2.1 decision)

RC2.1 keeps Q501, loop 1's BCP56, where it was, inside lane 1's GNSS window. Its collector pour is 46 mm2, the most
that keeps 0.4 mm off the lane's fast copper. The model (docs/THERMAL.md section 11, tools/podfix/heater_tj.py) puts its
junction at 114 C steady and 126 C in the 5.0 V hot-day bound. It reaches 137 C only in the 5.5 V hot-day bound,
against the 125 C margin and the 150 C maximum. Check the model on the first boards:

- **The thermocouples:**
  - a fine type K (0.1 mm or finer) on Q501's tab, under the pod, where the tab shows past the package (board x 59.5,
    y 58.0), or on the pour just north of it. Use Kapton tape and a dab of thermal paste, and take the lead out under
    the cover.
  - a second one on the bottom ground fill about 10 mm away, or loop 1's TMP117 (U505), for the board under it.
- **The point: loop 1 at its mid-current point,** the transistor's worst linear point:
  - I* = V / (2 x 11 ohm), 0.227 A at 5.0 V, i.e. HEAT1_I at 0.227 V across its 1 ohm sense;
  - a fixed set point (HEAT1_SET's duty), not the closed thermal loop;
  - the other loops as the firmware runs them, in the lab case (cover on, fan).
- **Log** +5V at the pod's input, HEAT1_I and both temperatures, and wait at least 10 minutes for them to settle.
- **The comparison,** with P = I (V - 11 I), 0.568 W at 5.0 V:
  - The tab sits P x (theta - 16 K/W) above the board under it: 24.9 K at k(FR4) 0.30 (theta 59.8 K/W), 17.3 K at
    k 0.54 (46.5 K/W).
  - For the lab case at 5.0 V the model's board under Q501 is 82.8 C, so it predicts a tab at 100-108 C and a junction
    at 109-117 C.
  - Rerun `tools/podfix/heater_tj.py` with the measured +5V (the plate at that V: heater_tj_plate.py) when the rail
    is off 5.0 V.
- **Reading it:**
  - A tab rise within the range confirms the model and its 5.5 V corner (137 C at k 0.30, 128 C at k 0.54).
  - A larger rise means the model is optimistic. Report it: Q501's re-siting (RC3, mfg/release_blockers.md) then becomes
    urgent.
  - Stop if the tab passes 125 C.
