# fr5m placement: room for silk (pod agent 24, 2026-12-16)

Source: s511 16_fields with gen/silk.py 04bc4a1232c6 and DRONECHIRP_SILK_FIX=1 (rc11/silk/out/fix2, log.txt).

Conventions:
- Plan frame = KiCad - (30, 15).
- Text 0.8 mm high with a 0.15 mm stroke. Ink measured in KiCad:
  - NC 1.45, GND 2.28, FC TX 3.31, FC RX 3.50, FC CTS / FC RTS 4.07, "2V5 CML" 5.14 mm wide, all 0.95 tall;
  - a 4-character reference is 2.8 x 1.0 at 0.8 mm, or 3.5 x 1.2 at 1.0 mm.
- gen/silk.py keeps:
  - 0.12 mm from pads and other silk (MARGIN);
  - 0.35 mm from the edge;
  - 0.6 mm from another word along a line (NAME_GAP).
- A name stands within 3 mm of its part.
- A reference must be no nearer another part than its own (REF_OWN_TOL 0.09 mm); its fallback is within 0.5 mm of that (REF_SLACK).
- The project's DRC has silk_over_copper as an error, so each strip below must be free of pads and mask openings on its face.

## 1. J406 (TELEM): reserve a pin-label strip

- J406 is a JST-GH 1x06 horizontal at 1.25 mm pitch, on F at (7.00, 17.45), rot 180. Its courtyard is (0.98, 14.20)-(13.02, 20.70).
- Words: 1:NC 2:FC TX 3:FC RX 4:FC CTS 5:FC RTS 6:GND. Each sits across the pin row, opposite its own pin.
- Today every side is taken:
  - on F, C424 and C425 sit 0.13-0.20 mm from the courtyard;
  - on B, R442-R451, U904 and U905 sit under the connector.
  - The labels are on F.Fab.
- Ask: one strip **7.5 mm along the pin row (6 x 1.25) by 4.5 mm deep** (4.07 ink + margins), starting within 1.0 mm of the pads' ends. Either:
  - (a) on F, on the pad side (C424/C425 moved out of it), or
  - (b) on B, behind the pins (the B resistors and U904/U905 moved out of it).
  - J901/J902 got (b): their labels stand on B behind the pins.

## 2. TP412 ('2V5 CML'): room for its name

- TP412 is a TestPoint_Pad_D1.0mm on B at (24.30, 66.40).
- Its neighbours on B: TP423 0.21 mm off the courtyard, J702 (MMCX) 0.31, C431 0.64, L287 0.68. On F: C216 and U202 above it.
- Every spot within 3 mm is on a pad, too near another named part (TP423, J702), or on a body. The name is on B.Fab.
- Ask: a clear B strip **5.4 x 1.2 mm** (horizontal, or 1.2 x 5.4 vertical) touching TP412's silk ring. TP412 must be nearer to it than TP423 or J702 are. Moving TP412 or TP423 about 2 mm apart opens one.

## 3. Hidden references: name strips

Each needs one clear strip beside its own courtyard, on its own face:
- **3.0 x 1.2 mm** at 0.8 mm text (3.7 x 1.4 at 1.0 mm);
- no other part's pads or body nearer to the strip than its own part is.

| Ref | Part, face, plan position | Why hidden today | Strip wanted |
|---|---|---|---|
| D402 | LED 0603, F, (31.75, 111.25) | no spot of its own: D403 0.20 mm away, R512 0.86, TP403 0.93 | 3.0 x 1.2 on the side away from D403, or 1 mm more between D402 and D403 |
| J103 | MMCX vertical, B, (31.25, 71.20) | no spot of its own: R457 0.13, C441 0.17 (B); C116 on F above | 3.0 x 1.2 on B along one courtyard side, R457/C441 moved off it |
| J301 | SMA edge (OUT B), F, (66.00, 154.50), rot -90 | no spot of its own: the body runs to the edge; U415 0.76 | 3.0 x 1.2 on F beside the body inside the board, clear of U415 |
| J302 | MMCX vertical (FF B), F, (76.00, 61.60) | no room: R859 0.44, C316 0.52, R303 0.70 on F; TP851 0.16, TP850 0.61 on B | 3.0 x 1.2 on F along one courtyard side |
| J703 | SMA edge (UBLOX A), F, (5.40, 51.10), rot 180 | no room: R543 0.74 (B), D702 0.77, C759 0.80, FB750 0.93 (F) | 3.0 x 1.2 on F beside the body inside the board |
| J803 | SMA edge (UBLOX B), F, (74.60, 51.10) | no room: U850 0.49, D802 0.77 (F), R854 0.82 (B) | 3.0 x 1.2 on F beside the body. Its name needs nothing: the jack label already prints "UBLOX B / DC IN 5V MAX" |
| J902 | JST-GH 1x06 (F9P B), F, (67.33, 16.20) | no spot of its own: C419 0.00, D905-D908 0.24, J901 0.30, U406 0.31 | 3.0 x 1.2 on F; its pin labels are already on B behind the pins |

## Check after fr5m's placement

Re-run tidy_silk with the flag. Pass: J406's labels on silk, TP412 named, and none of these 7 references in the "no spot of its own" or "no room" lines.
