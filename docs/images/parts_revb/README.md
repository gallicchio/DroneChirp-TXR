# Rev B footprints, rendered

Each PNG is one footprint from `hardware/lib/DroneChirp.pretty`, drawn by `kicad-cli fp export svg --sketch-pads-on-fab-layers`
(layers F.Cu, F.Paste, F.Mask, F.SilkS, F.Fab, F.CrtYd; Reference and Value hidden) and converted by Inkscape, to check pin 1
and the pads. Pad numbers are the grey figures on the pads. docs/research/REVB_PARTS.md describes each footprint.

| file | part |
|---|---|
| `pSemi_LGA-32_5x5mm_P0.5mm_EP3.08x3.08mm.png` | PE42540 (generated, pSemi's land pattern) |
| `MiniCircuits_GE0805C_PL-429.png` | LFCG-360+, LFCG-1200+, LFCG-1800+ (generated, PL-429 with its vias; IN 1, OUT 2, GND 3) |
| `MiniCircuits_JV1210C_PL-307.png` | LFCV-1450+ (generated, PL-307's lands with four of its vias and four under the body; IN 1, OUT 2, GND 3) |
| `Knowles_DLI_N016MD9S_6.35x6.35mm.png` | N016MD9S and the NOTCH_L5 placeholder (generated) |
| `Knowles_DLI_N012ME9S_8.89x7.62mm.png` | NOTCH_L2, N012ME9S (generated; not fitted in rev B) |
| `RF360_SMD1713-10P_1.7x1.3mm.png` | B8666 (generated; ANT 1, CELL 9, GNSS 4, grounds 2) |
| `Murata_SAW_1109-5_1.1x0.9mm.png` | SAFFB1G56AC0F0A (generated, Murata's land) |
| `Texas_RKS0020A_VQFN-20-1EP_2.5x4.5mm_P0.5mm_EP1x3mm.png` | HD3SS3212 (generated, TI's land) |
| `Harwin_S03-15100300_Ring0.6mm.png` | SHIELD_GNSS, the can's ground ring (clip places on F.Fab; no courtyard) |
| `Harwin_S0911-46R.png` | SHIELD_CLIP |
| `LFCSP-16-1EP_3x3mm_P0.5mm_EP1.6x1.6mm.png` | ADL5904 (KiCad's, CP-16-22; pad 17 renamed EP) |
| `Infineon_PG-TSNP-6-10_0.7x1.1mm_0.7x1.1mm_P0.4mm.png` | BGA524N6 (KiCad's; Infineon's Figure 7 land) |
| `U.FL_Hirose_U.FL-R-SMT-1_Vertical.png` | UFL (KiCad's) |
| `JST_GH_SM02B-GHS-TB_1x02-1MP_P1.25mm_Horizontal.png` | GH2 (KiCad's) |
| `SOT-23-5.png` | LP5907-2.8 (KiCad's) |
