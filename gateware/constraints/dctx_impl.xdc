# dctx_impl.xdc - constraints that reach inside the transceiver core and the
# PPS front end. Used in implementation only: during top-level synthesis the
# wizard core is a black box.

# ---- Clock domains. FCLK0, the GTP reference, P2C_CLK (with the clocks its
# MMCM makes) and each transceiver clock (each lane's transmit clock with its
# MMCM's outputs, each lane's recovered clock) are timed as unrelated: every
# crossing between them is a synchronizer or a toggle handshake in cdc.v /
# pat_player.v, or a register that is stable before it is used.
set_clock_groups -asynchronous \
    -group [get_clocks clk_fpga_0] \
    -group [get_clocks gtp_refclk] \
    -group [get_clocks -include_generated_clocks p2c_clk] \
    -group [get_clocks -include_generated_clocks -of_objects [get_pins -hierarchical -filter {NAME =~ *gt0_gtp_core_i*gtpe2_i/TXOUTCLK}]] \
    -group [get_clocks -include_generated_clocks -of_objects [get_pins -hierarchical -filter {NAME =~ *gt0_gtp_core_i*gtpe2_i/RXOUTCLK}]] \
    -group [get_clocks -include_generated_clocks -of_objects [get_pins -hierarchical -filter {NAME =~ *gt1_gtp_core_i*gtpe2_i/TXOUTCLK}]] \
    -group [get_clocks -include_generated_clocks -of_objects [get_pins -hierarchical -filter {NAME =~ *gt1_gtp_core_i*gtpe2_i/RXOUTCLK}]]

# ---- The P2C_CLK MMCM goes in the clock-management tile beside bank 34
# (clock region X1Y1), so that P2C_CLK reaches it on the dedicated route from
# its clock-capable pins and its outputs reach the bank's BUFIO and BUFR.
set_property LOC MMCME2_ADV_X1Y1 [get_cells -hierarchical -filter {NAME =~ *u_ppsfe/u_mmcm* && REF_NAME =~ MMCME2*}]

# ---- The time of the bitstream in USR_ACCESS: BUILD (0x058), by which sw/dctx.py tells one build from another.
set_property BITSTREAM.CONFIG.USR_ACCESS TIMESTAMP [current_design]

# ---- Eye scan: the wizard leaves the eye-scan circuit powered down
# (ES_EYE_SCAN_EN = FALSE). Turn it on, in error-detection (statistical eye)
# mode, as the bench design does (its README section 10).
set_property ES_EYE_SCAN_EN TRUE [get_cells -hierarchical -filter {REF_NAME == GTPE2_CHANNEL}]
set_property ES_ERRDET_EN   TRUE [get_cells -hierarchical -filter {REF_NAME == GTPE2_CHANNEL}]
