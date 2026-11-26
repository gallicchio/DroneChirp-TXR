# Layout images, 2026-11-23

The board after the post-layout rework: compact filter rows, hand-placed flip-flop legs, the switches' support on the
bottom, and the s84 heater layout. The copper is the planned board's: every RF line, arm tie and fence, before the
router adds the control and supply nets.

| file | what |
|---|---|
| placement_bank_A_top.png / _B_top.png | each channel's four filter rows between its two ADRF5040s. Courtyards; pads green = ground, red = supply, orange = signal |
| placement_flipflop_legs_A.png / _B.png | each flip-flop's two legs into its balun: DC blocks straddling the pins, the feed chokes and loopback taps at the node |
| placement_centre_pll_opamp_pmcu.png | the centre column: the PLL, the reference buffer, the squarer, the heater op-amp and the pMCU |
| placement_stubs_detector_attenuator_A.png | channel A after the outgoing switch: the stub section, the detector tap, the PE43711, the 10 dB pad and the jack |
| placement_bottom.png | the bottom: heaters and BCP56s (s84), the switches' support, the LM2776, the TMP1075s, J1 |
| copper_top_bank_A.png / _B.png | the top copper over each bank (the grey is the ground fill) |
| copper_top_Lband_broadband_rows_A.png | channel A's L band and broadband rows: each arm tied at its node, a via at every ground pad |
| copper_top_flipflop_legs_A.png | channel A's flip-flop legs and feeds |
| copper_top_stubs_to_jack_A.png | channel A from the stub section to the jack |
| copper_top_whole_planned.png / copper_In2_whole_planned.png | the whole top layer and In2 (supply pours) |

**Rebuild:**
- placement views: `python3 tools/placement_crop.py X0 Y0 X1 Y1 OUT.png [B]`;
- copper views: `python3 tools/render_pcb.py name=layers --crop x0,y0,x1,y1`, then copy from build/view/.
