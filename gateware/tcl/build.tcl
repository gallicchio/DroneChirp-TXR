# build.tcl - build the DroneChirp-TXR gateware for the Brain-1 from scratch.
#
#   vivado -mode batch -source tcl/build.tcl -tclargs [build dir] [iserdes 1|0]
#   (tcl/build.sh finds Vivado 2024.1 and runs this)
#
# Output: bitstreams/dctx_3g75.bit and .hwh (the .hwh is for PYNQ's Overlay).
# Part xc7z012sclg485-1. Line rate fixed at 3.75 Gb/s from the pod's
# 117.1875 MHz REFCLK; the transmit buffer is bypassed. The second argument 0
# builds the PPS front end without the ISERDES (whole-cycle tags).
#
# Adapted from Quantum-FPGA/Brain-1_Jason/tcl/build.tcl: the same block
# design (Zynq PS only, FCLK0 = 125 MHz, AXI4-Lite master at 0x43C0_0000), the
# same lane-1 RXUSRCLK patch of the wizard's clock module, the same checks.
if {[version -short] ne "2024.1"} {
    error "this build is for Vivado 2024.1 (the wizard settings and IP versions were checked there); this is [version -short]"
}
set here [file dirname [file normalize [info script]]]
set root [file dirname $here]
set bdir [expr {[llength $argv] > 0 && [lindex $argv 0] ne "" ? [file normalize [lindex $argv 0]] : "$root/build/dctx_3g75"}]
set use_iserdes [expr {[llength $argv] > 1 ? [lindex $argv 1] : 1}]
set tag dctx_3g75
if {!$use_iserdes} { append tag _noiserdes }
set part xc7z012sclg485-1
set jobs 16

create_project $tag $bdir -part $part -force

# ---------------------------------------------------------------- block design
# The Zynq PS supplies the fabric's AXI clock, FCLK0 (the Brain-1 has no PL
# oscillator; the pod's P2C_CLK clocks only the PPS logic) and an AXI4-Lite
# master that Linux reaches through /dev/mem at 0x43C0_0000. FCLK0 must be
# running before any access: an AXI access to a fabric slave with no clock
# hangs the processor (sw/dctx.py checks first).
source $here/ps7_brain1.tcl
create_bd_design ps
set ps7 [create_bd_cell -type ip -vlnv xilinx.com:ip:processing_system7 ps7]
apply_ps7_brain1 $ps7
set_property -dict [list \
    CONFIG.PCW_USE_M_AXI_GP0 1 \
    CONFIG.PCW_USE_S_AXI_HP0 0 \
    CONFIG.PCW_EN_CLK0_PORT 1  CONFIG.PCW_EN_RST0_PORT 1 \
    CONFIG.PCW_EN_CLK1_PORT 0  CONFIG.PCW_EN_CLK2_PORT 0  CONFIG.PCW_EN_CLK3_PORT 0 \
    CONFIG.PCW_FPGA0_PERIPHERAL_FREQMHZ 125 \
    CONFIG.PCW_I2C0_PERIPHERAL_ENABLE 0 \
] $ps7

create_bd_intf_port -mode Master -vlnv xilinx.com:interface:ddrx_rtl:1.0 DDR
create_bd_intf_port -mode Master -vlnv xilinx.com:display_processing_system7:fixedio_rtl:1.0 FIXED_IO
connect_bd_intf_net [get_bd_intf_pins ps7/DDR]      [get_bd_intf_ports DDR]
connect_bd_intf_net [get_bd_intf_pins ps7/FIXED_IO] [get_bd_intf_ports FIXED_IO]

set rst [create_bd_cell -type ip -vlnv xilinx.com:ip:proc_sys_reset rst]
set ic  [create_bd_cell -type ip -vlnv xilinx.com:ip:axi_interconnect ic]
set_property CONFIG.NUM_MI 1 $ic

create_bd_port -dir O -type clk fclk
create_bd_port -dir O -type rst aresetn
create_bd_intf_port -mode Master -vlnv xilinx.com:interface:aximm_rtl:1.0 M_AXI_REG
set_property -dict [list CONFIG.PROTOCOL AXI4LITE CONFIG.ADDR_WIDTH 32 CONFIG.DATA_WIDTH 32] [get_bd_intf_ports M_AXI_REG]

connect_bd_net [get_bd_pins ps7/FCLK_CLK0] [get_bd_ports fclk] \
    [get_bd_pins ps7/M_AXI_GP0_ACLK] [get_bd_pins rst/slowest_sync_clk] \
    [get_bd_pins ic/ACLK] [get_bd_pins ic/S00_ACLK] [get_bd_pins ic/M00_ACLK]
connect_bd_net [get_bd_pins ps7/FCLK_RESET0_N] [get_bd_pins rst/ext_reset_in]
connect_bd_net [get_bd_pins rst/interconnect_aresetn] [get_bd_pins ic/ARESETN]
connect_bd_net [get_bd_pins rst/peripheral_aresetn] [get_bd_ports aresetn] \
    [get_bd_pins ic/S00_ARESETN] [get_bd_pins ic/M00_ARESETN]
connect_bd_intf_net [get_bd_intf_pins ps7/M_AXI_GP0] [get_bd_intf_pins ic/S00_AXI]
connect_bd_intf_net [get_bd_intf_pins ic/M00_AXI]    [get_bd_intf_ports M_AXI_REG]
set_property CONFIG.ASSOCIATED_BUSIF M_AXI_REG [get_bd_ports fclk]
set_property CONFIG.ASSOCIATED_RESET aresetn   [get_bd_ports fclk]

assign_bd_address -offset 0x43C00000 -range 0x00010000 \
    -target_address_space [get_bd_addr_spaces ps7/Data] [get_bd_addr_segs M_AXI_REG/Reg]
validate_bd_design
save_bd_design
set bd_file [get_files ps.bd]
generate_target all $bd_file
add_files -norecurse [make_wrapper -files $bd_file -top]

# ---------------------------------------------------------------- GTP core + RTL
source $here/gtp_core.tcl
set gtp [create_gtp_core gtp_core false true]
generate_target all [get_files gtp_core.xci]

# Each lane's receiver hears its own flip-flop, so each lane must run on its
# own recovered clock. In the bench design's configurations the wizard drove
# lane 1's RXUSRCLK and RXUSRCLK2 from lane 0's recovered clock and the build
# patched it (its README section 9). In this one (TX buffer bypassed, RX
# buffer on) Vivado 2024.1 already assigns gt1_rxusrclk_i; patch only if the
# lane-0 form appears, and stop if neither form is there. The routed design
# is checked below either way.
set usrclk_v [glob $bdir/$tag.gen/sources_1/ip/gtp_core/gtp_core_gt_usrclk_source.v]
set fh [open $usrclk_v r]; set src [read $fh]; close $fh
set n [regsub -all {(assign GT1_RXUSRCLK2?_OUT\s*=\s*)gt0_rxusrclk_i} $src {\1gt1_rxusrclk_i} src]
set own [regexp -all {assign GT1_RXUSRCLK2?_OUT\s*=\s*gt1_rxusrclk_i} $src]
puts "BUILD patched $n lane-1 RXUSRCLK assignments in [file tail $usrclk_v]; $own now use lane 1's own clock"
if {$own != 2} { error "lane 1's RXUSRCLK/RXUSRCLK2 are not both its own recovered clock ($own of 2)" }
if {$n > 0} { set fh [open $usrclk_v w]; puts -nonewline $fh $src; close $fh }

add_files -norecurse [glob $root/rtl/*.v]
add_files -fileset constrs_1 -norecurse $root/constraints/dctx_pins.xdc $root/constraints/dctx_impl.xdc
set_property used_in_synthesis false [get_files dctx_impl.xdc]
set_property top dctx_top [current_fileset]
set_property generic "LINE_RATE_MBPS=3750 RXOUT_DIV=1 USE_ISERDES=$use_iserdes" [current_fileset]
set_property verilog_define {TXBUF_BYPASS} [current_fileset]
update_compile_order -fileset sources_1

# ---------------------------------------------------------------- build
launch_runs synth_1 -jobs $jobs
wait_on_run synth_1
if {[get_property PROGRESS [get_runs synth_1]] != "100%"} { error "synthesis failed" }
launch_runs impl_1 -to_step write_bitstream -jobs $jobs
wait_on_run impl_1
if {[get_property PROGRESS [get_runs impl_1]] != "100%"} { error "implementation failed" }

open_run impl_1
set wns [get_property SLACK [get_timing_paths -max_paths 1 -nworst 1 -setup]]
set whs [get_property SLACK [get_timing_paths -max_paths 1 -nworst 1 -hold]]
report_timing_summary -file $bdir/timing_summary.rpt
report_utilization    -file $bdir/utilization.rpt
report_clocks         -file $bdir/clocks.rpt
report_clock_utilization -file $bdir/clock_utilization.rpt
report_cdc -details   -file $bdir/cdc.rpt
foreach c [get_cells -hierarchical -filter {REF_NAME == GTPE2_CHANNEL}] {
    puts "BUILD $c at [get_property LOC $c] ES_EYE_SCAN_EN=[get_property ES_EYE_SCAN_EN $c] RXOUT_DIV=[get_property RXOUT_DIV $c] TXBUF_EN=[get_property TXBUF_EN $c]"
    # each channel's RXUSRCLK must come (through one BUFG) from its own RXOUTCLK
    set bufg [get_cells -of_objects [get_pins -leaf -filter {DIRECTION == OUT} -of_objects [get_nets -of_objects [get_pins $c/RXUSRCLK]]]]
    set src_pin [get_pins -leaf -filter {DIRECTION == OUT} -of_objects [get_nets -of_objects [get_pins $bufg/I]]]
    puts "BUILD   RXUSRCLK <- $bufg <- $src_pin"
    if {$src_pin ne "$c/RXOUTCLK"} { error "$c RXUSRCLK is not its own recovered clock" }
}
foreach c [get_cells -hierarchical -filter {REF_NAME =~ MMCME2* || REF_NAME == BUFIO || REF_NAME == BUFR || REF_NAME == ISERDESE2}] {
    puts "BUILD [get_property REF_NAME $c] $c at [get_property LOC $c]"
}
puts "BUILD WNS=$wns ns  WHS=$whs ns"
if {$wns < 0 || $whs < 0} { error "timing not met: bitstream left in $bdir, not copied" }
file mkdir $root/bitstreams
file copy -force $bdir/$tag.runs/impl_1/dctx_top.bit $root/bitstreams/$tag.bit
file copy -force [lindex [glob $bdir/$tag.gen/sources_1/bd/ps/hw_handoff/ps.hwh] 0] $root/bitstreams/$tag.hwh
puts "BUILD wrote $root/bitstreams/$tag.bit"
