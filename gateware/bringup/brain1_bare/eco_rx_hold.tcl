# the `five` build exactly as routed, but the two receive word clocks' BUFGs become BUFGCTRLs whose select is PLL0LOCK | ~0x404[9]
# (0x404[9] on: the clock waits for the PLL).  Nothing else moves.   vivado -mode batch -source eco_rx_hold.tcl -tclargs ROUTED.dcp OUTDIR
# Read the pins of OUTDIR/routed.dcp back before the load, as for any build.
open_checkpoint [lindex $argv 0]
# the `five` form's own line in impl.xdc (make_bare.py): GTGREFCLK is used on purpose; a checkpoint does not keep it
set_property SEVERITY {Warning} [get_drc_checks REQP-49]
set h u_gtp/inst/gt_usrclk_source
set lock [get_pins -hierarchical -filter {NAME =~ *gtpe2_common_i/PLL0LOCK}]
set holdq [get_pins {u_bare/ctl_reg[9]/Q}]
puts "ECO lock $lock hold $holdq"
create_cell -reference VCC eco_vcc
create_cell -reference GND eco_gnd
create_net eco_1; connect_net -net eco_1 -objects [get_pins eco_vcc/P]
create_net eco_0; connect_net -net eco_0 -objects [get_pins eco_gnd/G]
create_cell -reference LUT2 eco_lut
set_property INIT 4'hB [get_cells eco_lut]
create_net eco_s; connect_net -net eco_s -objects [get_pins eco_lut/O]
connect_net -hierarchical -net [get_nets -of_objects $lock] -objects [get_pins eco_lut/I0]
connect_net -hierarchical -net [get_nets -of_objects $holdq] -objects [get_pins eco_lut/I1]
foreach n {rxoutclk_bufg1_i rxoutclk_bufg3_i} {
    set old [get_cells $h/$n]
    set_property DONT_TOUCH FALSE $old
    set loc [get_property LOC $old]
    set in  [get_nets -of_objects [get_pins $old/I]]
    set out [get_nets -of_objects [get_pins $old/O]]
    puts "ECO $n at $loc in $in out $out"
    set in_drv [get_pins -leaf -filter {DIRECTION == OUT} -of_objects $in]
    disconnect_net -objects [get_pins $old/I]
    disconnect_net -objects [get_pins $old/O]
    remove_cell $old
    set c $h/${n}_eco
    create_cell -reference BUFGCTRL $c
    set_property -dict {INIT_OUT 0 PRESELECT_I0 FALSE PRESELECT_I1 FALSE} [get_cells $c]
    connect_net -net $in -objects [get_pins $c/I0]
    connect_net -net $out -objects [get_pins $c/O]
    connect_net -hierarchical -net eco_1 -objects [get_pins $c/CE0]
    connect_net -hierarchical -net eco_0 -objects [list [get_pins $c/CE1] [get_pins $c/S1] [get_pins $c/I1] [get_pins $c/IGNORE0] [get_pins $c/IGNORE1]]
    connect_net -hierarchical -net eco_s -objects [get_pins $c/S0]
    place_cell $c $loc/BUFGCTRL
}
set_false_path -to [get_pins -hierarchical -filter {NAME =~ *_eco/S0}]
place_design
route_design -preserve
puts "ECO route: [report_route_status -return_string]"
puts "ECO WNS [get_property SLACK [get_timing_paths -max_paths 1 -setup]] WHS [get_property SLACK [get_timing_paths -max_paths 1 -hold]]"
write_checkpoint -force [lindex $argv 1]/routed.dcp
write_bitstream -force [lindex $argv 1]/eco.bit
puts "ECO done"
