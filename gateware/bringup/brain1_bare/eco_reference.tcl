# eco_rx_hold.tcl's build, and the PLL that makes the 117.1875 MHz goes into reset with 0x404[2] (else only STATUS[7], the F9P's level): the reference goes away
# vivado -mode batch -source eco_reference.tcl -tclargs OUTDIR_OF_THE_OTHER/routed.dcp OUTDIR
open_checkpoint [lindex $argv 0]
# the `five` form's own line in impl.xdc (make_bare.py): GTGREFCLK is used on purpose; a checkpoint does not keep it
set_property SEVERITY {Warning} [get_drc_checks REQP-49]
set rst [get_pins u_p2c_pll/RST]
puts "ECO [get_property REF_NAME [get_cells u_p2c_pll]] $rst was on [get_nets -of_objects $rst]"
disconnect_net -objects $rst
connect_net -hierarchical -net [get_nets -of_objects [get_pins {u_bare/ctl_reg[2]/Q}]] -objects $rst
route_design -preserve
puts "ECO route errors: [regexp -inline {with routing errors[^:]*:\s*\d+} [report_route_status -return_string]]"
puts "ECO WNS [get_property SLACK [get_timing_paths -max_paths 1 -setup]] WHS [get_property SLACK [get_timing_paths -max_paths 1 -hold]] RST <- [all_fanin -flat -startpoints_only $rst]"
write_checkpoint -force [lindex $argv 1]/routed.dcp
write_bitstream -force [lindex $argv 1]/eco.bit
puts "ECO done"
