# dctx_pins.xdc - Brain-1 Port B pins for the DroneChirp-TXR pod.
#
# The contract is docs/INTERFACES.md section 1; FPGA pins are Opal Kelly's pin
# list for the Brain-1 (docs/research/SYZYGY_TXR_FACTS.md section 2).

set_property CFGBVS VCCO [current_design]
set_property CONFIG_VOLTAGE 3.3 [current_design]
set_property BITSTREAM.GENERAL.COMPRESS TRUE [current_design]

# ---- The one setting that follows VIO. Port B's S lines are in bank 34,
# powered by VIO2, which SmartVIO sets for ports B, C and D together from the
# pods' DNA. This design is built for 3.3 V (LVCMOS33). If VIO2 is to run at
# another voltage, change this one line (LVCMOS25, LVCMOS18) and rebuild.
set S_IOSTANDARD LVCMOS33

# ---- GTP reference clock: REFCLK, 117.1875 MHz LVDS, AC-coupled on the pod (pins 13/15)
set_property PACKAGE_PIN U9 [get_ports refclk0_p]
set_property PACKAGE_PIN V9 [get_ports refclk0_n]
create_clock -name gtp_refclk -period 8.533 [get_ports refclk0_p]
# MGTREFCLK1 is not wired on the Brain-1; the wizard buffers it anyway.
set_property PACKAGE_PIN U5 [get_ports refclk1_p]
set_property PACKAGE_PIN V5 [get_ports refclk1_n]

# ---- GTP quad 112: placing the pads fixes the channel sites
#      lane 0 = GTPE2_CHANNEL_X0Y0 = TX0/RX0 (flip-flop A), lane 1 = X0Y1 = TX1/RX1 (flip-flop B)
set_property PACKAGE_PIN AA3 [get_ports {gtp_txp[0]}]
set_property PACKAGE_PIN AB3 [get_ports {gtp_txn[0]}]
set_property PACKAGE_PIN AA7 [get_ports {gtp_rxp[0]}]
set_property PACKAGE_PIN AB7 [get_ports {gtp_rxn[0]}]
set_property PACKAGE_PIN W4  [get_ports {gtp_txp[1]}]
set_property PACKAGE_PIN Y4  [get_ports {gtp_txn[1]}]
set_property PACKAGE_PIN W8  [get_ports {gtp_rxp[1]}]
set_property PACKAGE_PIN Y8  [get_ports {gtp_rxn[1]}]

# ---- P2C_CLK: the same 117.1875 MHz, LVDS, DC-coupled, terminated at the pod
# (pins 33/35, an SRCC pair in bank 34). Bank 34 runs at 3.3 V, so the LVDS
# input has no internal termination (DIFF_TERM needs VCCO = 2.5 V; DS187
# table 13 note 1 allows an LVDS_25 input in a bank at another VCCO).
set_property PACKAGE_PIN U2 [get_ports p2c_clk_p]
set_property PACKAGE_PIN U1 [get_ports p2c_clk_n]
set_property IOSTANDARD LVDS_25 [get_ports {p2c_clk_p p2c_clk_n}]
set_property DIFF_TERM FALSE    [get_ports {p2c_clk_p p2c_clk_n}]
create_clock -name p2c_clk -period 8.533 [get_ports p2c_clk_p]

# ---- S lines (bank 34, VIO2)
set_property PACKAGE_PIN L5 [get_ports s_pps]       ;# S13, pin 28: PPS from the GPSDO (MRCC)
set_property PACKAGE_PIN P1 [get_ports s_tx_en]     ;# S0,  pin 14: TX_EN to the pod
set_property PACKAGE_PIN M3 [get_ports s_alert_n]   ;# S1,  pin 16: ALERT_N from the pMCU
set_property PACKAGE_PIN L4 [get_ports s_pps_f9p]   ;# S11, pin 26: rev B, the ZED-F9P's TIMEPULSE (MRCC)
set_property PACKAGE_PIN N1 [get_ports s_rx_sel]    ;# S2,  pin 17: rev B, RX muxes (0 loopback, 1 GNSS)
set_property PACKAGE_PIN N3 [get_ports s_gnss_en]   ;# S3,  pin 18: rev B, the GNSS LNAs on
set_property PACKAGE_PIN P2 [get_ports s_ref_mon]   ;# S4,  pin 19: round seven, REF_MON (125 MHz in flight, 10 in a lab), a clock
set_property PACKAGE_PIN R4 [get_ports s_trig]      ;# S5,  pin 20: round seven, TRIG OUT
set_property IOSTANDARD $S_IOSTANDARD [get_ports {s_pps s_tx_en s_alert_n s_pps_f9p s_rx_sel s_gnss_en s_ref_mon s_trig}]
# ALERT_N is open drain with its pull-up on the pod; a weak pull-up here too,
# so an absent pod reads "no alert". PPS and the test pad are pulled down so
# they do not float without a pod.
set_property PULLUP   TRUE [get_ports s_alert_n]
set_property PULLDOWN TRUE [get_ports {s_pps s_pps_f9p s_ref_mon}]
set_property DRIVE 4       [get_ports {s_rx_sel s_gnss_en}]
set_property SLEW SLOW     [get_ports {s_rx_sel s_gnss_en}]
set_property DRIVE 4       [get_ports s_tx_en]
set_property SLEW SLOW     [get_ports s_tx_en]
set_property DRIVE 8       [get_ports s_trig]
set_property SLEW FAST     [get_ports s_trig]
# REF_MON clocks its own Gray counter (rtl/refmon_trig.v; 125 MHz in flight, up to 200 MHz).  P2 is not clock-capable,
# so the route to its BUFG is through the fabric; FCLK0 samples the Gray count through two flip-flops, so the count's
# bits may differ in delay by less than a REF_MON period (5 ns at 200 MHz)
create_clock -name refmon -period 5.000 [get_ports s_ref_mon]
set_property CLOCK_DEDICATED_ROUTE FALSE [get_nets -of_objects [get_pins u_refmon_bufg/I]]
# (no clock group: it would override this datapath-only limit, which is the crossing's whole constraint)
set_max_delay -datapath_only -from [get_cells -hierarchical -filter {NAME =~ *u_refmon/rgray_reg*}] -to [get_cells -hierarchical -filter {NAME =~ *u_refmon/g1_reg*}] 4.000
# TRIG OUT leaves from lane 0's TX clock
set_false_path -to   [get_ports s_trig]

# ---- LEDs D1..D8 (bank 13, powered from Port A's VIO), as in the bench design
set_property PACKAGE_PIN W12  [get_ports {led[0]}]
set_property PACKAGE_PIN Y12  [get_ports {led[1]}]
set_property PACKAGE_PIN AA11 [get_ports {led[2]}]
set_property PACKAGE_PIN AB11 [get_ports {led[3]}]
set_property PACKAGE_PIN W13  [get_ports {led[4]}]
set_property PACKAGE_PIN Y13  [get_ports {led[5]}]
set_property PACKAGE_PIN AA12 [get_ports {led[6]}]
set_property PACKAGE_PIN AB12 [get_ports {led[7]}]
set_property IOSTANDARD LVCMOS33 [get_ports {led[*]}]

# ---- slow or asynchronous board signals
set_false_path -to   [get_ports {led[*] s_tx_en s_rx_sel s_gnss_en}]
set_false_path -from [get_ports {s_pps s_alert_n s_pps_f9p}]
