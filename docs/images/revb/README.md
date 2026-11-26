# Rev B images

| file | what |
|---|---|
| placement_top.png / placement_bottom.png | the whole board's placement, each side (courtyards; pads green = ground, red = supply, orange = signal), 2026-11-25 (round four) |
| placement_rows_chA.png, placement_rows_chB.png | each channel's four rows with chains C-7 and D-6 (2026-11-25): row D's LFCV-1450+ and LFCG-1800+ beside the outgoing switch; channel B's row D at -10.5 |
| placement_opamp_top.png, placement_opamp_bottom.png | the heater op-amp (U501) after the gate swap (2026-11-25): each section's 1 nF under its output and inverting pins on top, its + group under the chip on the bottom, the gates beside their sections |
| placement_strip_samplers.png | the GNSS strip and the sampler row: the four cans' chains placed by gen/revb_plan.py, the samplers facing the fanout, the RX muxes, the LDO in the corridor |
| copper_top.png, copper_in2.png, copper_bottom.png | the routed board's top copper, In2 (the supply pours) and bottom copper (seen from the top): seed 1, round five, 2026-11-25: hardware/DroneChirp-TXR.kicad_pcb, fully routed, clock pairs matched, DRC 0 items |
| copper_tx0_meander_in2.png | lane 0's TX clock pair on In2 (x 8-40, y 52-68): the - leg's three meander bumps (gen/tune.py) |
| silk_top.png | the top silkscreen after gen/silk.py: references placed clear of pads and other silk, or hidden |
| copper_opamp_top.png, copper_opamp_bottom.png | the heater op-amp after the gate swap (x 30-52, y 84-110): each section's lines straight onto its 1 nF, the + inputs' vias under the body, the + groups on the bottom |
| copper_rowD_end.png | row D's LFCV-1450+ and LFCG-1800+ beside the outgoing switch U207, its line turning into the lower throw (x 8-32, y 92-114) |
| copper_strip_top.png, copper_strip_in2.png | the GNSS strip close up: each can's chain on the top layer, and its three In2 crossings |
| crop_*.png, placement_v1_*.png, placement_v2_full.png, placement_top_small.png | the first rev B placements (2026-11-23), kept for comparison |

**Rebuild:**
- placement views: `python3 tools/placement_crop.py X0 Y0 X1 Y1 OUT.png [B]`;
- copper views: `python3 tools/render_pcb.py name=layers --crop x0,y0,x1,y1`, then copy from build/view/.
| revb_top.png, revb_in1.png, revb_in2.png, revb_in3.png, revb_in4.png, revb_bottom.png | the routed six-layer board (rev B release candidate, 2026-11-25, DRC 0 items): top copper with mask and silk, each inner layer (In1 and In4 ground; In2 the supply pours and the GNSS chains' 0.22 mm crossings; In3 signals over the zone's ground fill), bottom copper and silk (mirrored, seen from below) |
| revb_3d_top.png, revb_3d_bottom.png | KiCad's 3D render of the same board, each side |
