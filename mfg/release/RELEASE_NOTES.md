# DroneChirp-TXR rev B release notes (rev B release candidate, 2026-11-25, awaiting Jason's review)

**Status: rev B release candidate, 2026-11-25, awaiting Jason's review.**  Nothing is ordered or uploaded.

Made by `python3 mfg/make_release.py`.  **Not ready to order** until every item below is done:

- **in JLCPCB's placement preview, confirm the parts with no land drawing of theirs** (no model to compute against; PLACEMENT_CHECKS.txt): C3654517 (J1), C3308714 (SH711, SH712, SH713, SH714, SH715, SH716, SH721, SH722, SH723, SH724, SH725, SH726, SH811, SH812, SH813, SH814, SH815, SH816, SH821, SH822, SH823, SH824, SH825, SH826), C17553633 (U206, U207, U306, U307), NB7V52MMNTXG (consigned, modelled on C603398) (U201, U301, U710, U810);
- **the consigned parts are "In Warehouse" at JLCPCB** before the order (DroneChirp-TXR_revB_consigned.csv: Digi-Key part numbers and quantities a board; JLCPCB charges 2 %, at least $10, and takes 2-5 weeks);
- the parts fitted by hand after assembly (DroneChirp-TXR_revB_by_hand.csv: the GNSS shield cans, clipped on) are bought;
- the filter values are the refit through the as-laid model (sim/as_laid_fit.py, build/as_laid_fit.json; the as-laid table on the routed board: sim/as_laid_rows.py, build/as_laid_rows.json), not the lumped design's;

Placement, computed (not a to-do): the upload CPL's rotations and origins come from JLCPCB's own land drawings (FOOTPRINT_CHECK.txt); 102 placements carry a predicted or table correction nobody has read in a preview yet, and PREVIEW_CHECK.txt places every modelled part as JLCPCB will: 708 placements land on their pads with their bodies the right way (565 top, 143 bottom checked).  Read the preview against PLACEMENT_CHECKS.txt all the same (the bottom side's rule was read on another board), and write what it shows into mfg/jlc_rotation.py.

Order settings (sim/PARTS_STABILITY.md: in the high band the board's etch and laminate spread rivals all the parts):

- 6 layers, 1.6 mm, stack-up JLC06161H-7628 (gen/board.STACKUP; gen/project.py's rules and sim/rf_lines.py assume it);
- **impedance control: yes**, 50 ohm coplanar waveguide with ground on F.Cu over In1: 0.29 mm line, 0.25 mm gaps; and 50 ohm stripline on In2, 0.22 mm, 0.2028 mm above In3's ground (sim/rf_lines.IN2_W);
- outer copper 1 oz, inner 0.5 oz; ENIG (flat pads for the 0.5 mm-pitch QFNs and the 0402 RF parts); green mask;
- vias tented; PCBA on both sides (J1, the heaters, the switches' support parts and the monitors are on the bottom).
