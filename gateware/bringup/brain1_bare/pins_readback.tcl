# every port of the routed bench build, from the checkpoint: pin, bank, what buffer is on it, drive, pull, and what enables it
open_checkpoint [lindex $argv 0]
foreach p [lsort -dictionary [get_ports -filter {NAME !~ DDR* && NAME !~ FIXED_IO*}]] {
    set pin [get_property PACKAGE_PIN $p]
    set cells [get_cells -quiet -of_objects [get_pins -quiet -leaf -of_objects [get_nets -quiet -of_objects $p]]]
    set t ""
    foreach c $cells { if {[get_property REF_NAME $c] in {OBUFT OBUFTDS IOBUF}} {
        set d [get_cells -of_objects [get_pins -leaf -filter {DIRECTION == OUT} -of_objects [get_nets -of_objects [get_pins $c/T]]]]
        set dd [all_fanin -flat -startpoints_only -only_cells [get_pins $c/T]]
        set t "T<-$d from $dd INIT=[get_property -quiet INIT $dd]" } }
    puts "PIN $p $pin bank=[get_property -quiet BANK [get_package_pins $pin]] dir=[get_property DIRECTION $p] cells=[expr {[llength $cells] ? [lsort -unique [get_property REF_NAME $cells]] : "none"}] std=[get_property IOSTANDARD $p] drive=[get_property -quiet DRIVE $p] slew=[get_property -quiet SLEW $p] pull=[get_property -quiet PULLTYPE $p] $t"
}
puts "PIN used I/O sites without a port: [get_property -quiet NAME [get_sites -quiet -filter {IS_USED && SITE_TYPE =~ IOB*}]]"
puts "PIN unusedpin: [get_property BITSTREAM.CONFIG.UNUSEDPIN [current_design]]"
# the pattern memories' read enable must come from the gate's synchronizer (rtl/mem_gate.v), not from a constant
foreach c [get_cells -quiet -hierarchical -filter {REF_NAME =~ RAMB* && NAME =~ *xram*}] {
    foreach pin {ENARDEN ENBWREN} { puts "MEM $c $pin <- [get_cells -quiet -of_objects [get_pins -quiet -leaf -filter {DIRECTION == OUT} -of_objects [get_nets -quiet -of_objects [get_pins $c/$pin]]]]" }
}
