# gtp_core.tcl - the 7 Series FPGAs Transceivers Wizard core for DroneChirp-TXR:
# Brain-1 Port B, GTP quad 112, lanes X0Y0 and X0Y1, raw 20-bit words at
# 3.75 Gb/s from the pod's 117.1875 MHz reference on MGTREFCLK0.
#
# Adapted from Quantum-FPGA/Brain-1_Jason/tcl/gtp_core.tcl (the bench design,
# 125 MHz reference). Every setting but the reference clock is the bench's,
# with the transmit buffer bypassed (its "txbypass" variant, which passed
# 3.8e10 bits of PRBS-31 per lane on the bench at 3.75 Gb/s): the transmit
# latency is then fixed from reset to reset, which the pattern's phase
# against PPS and the flip-flops' eye position depend on.
#
#   create_gtp_core <name> ?<tx buffer>? ?<rx buffer>?
#
# The wizard derives the PLL from the reference and the line rate:
# 117.1875 MHz x N1 (4) x N2 (4) / M (1) = 1.875 GHz, D = 1, both edges:
# 3.75 Gb/s. The procedure checks that it chose exactly that.
proc create_gtp_core {name {txbuf false} {rxbuf true}} {
    create_ip -name gtwizard -vendor xilinx.com -library ip -module_name $name
    set ip [get_ips $name]

    set cfg [list \
        gt0_usesharedlogic                  1 \
        identical_val_tx_line_rate          3.75 \
        identical_val_rx_line_rate          3.75 \
        gt0_val true  gt1_val true  gt2_val false  gt3_val false \
        gt0_val_tx_refclk REFCLK0_Q0  gt0_val_rx_refclk REFCLK0_Q0 \
        gt1_val_tx_refclk REFCLK0_Q0  gt1_val_rx_refclk REFCLK0_Q0 \
        gt0_val_tx_data_width               20 \
        gt0_val_rx_data_width               20 \
        gt0_val_encoding                    None \
        gt0_val_decoding                    None \
        gt0_val_drp                         true \
        gt0_val_drp_clock                   125 \
        gt0_val_rxusrclk                    RXOUTCLK \
        gt0_val_rxcomma_deten               false \
        gt0_val_port_rxslide                false \
        gt0_val_port_txprbssel              true \
        gt0_val_prbs_detector               true \
        gt0_val_port_txprbsforceerr         true \
        gt0_val_port_loopback               true \
        gt0_val_port_rxpolarity             true \
        gt0_val_port_txpolarity             true \
        gt0_val_txdiffctrl                  true \
        gt0_val_txpostcursor                true \
        gt0_val_txprecursor                 true \
        gt0_val_port_rxpmareset             true \
        gt0_val_port_rxbufstatus            true \
        gt0_val_port_txbufstatus            true \
        gt0_val_rx_termination_voltage      Programmable \
        gt0_val_rx_cm_trim                  800 \
    ]
    # The reference clock goes in after the line rate (the wizard lists the
    # references it accepts for a rate) and before anything else that depends
    # on it. Its spelling in the wizard's list is not documented: try both.
    set order [list gt0_usesharedlogic identical_val_tx_line_rate identical_val_rx_line_rate]
    foreach k $order {
        set_property CONFIG.$k [dict get $cfg $k] $ip
    }
    set ok 0
    foreach f {117.188 117.1875} {
        if {![catch {
            set_property CONFIG.identical_val_tx_reference_clock $f $ip
            set_property CONFIG.identical_val_rx_reference_clock $f $ip
        } err]} { set ok 1; puts "GTP_CORE reference clock accepted as $f MHz"; break }
        puts "GTP_CORE reference clock spelling $f rejected: $err"
    }
    if {!$ok} { error "gtwizard rejected every spelling of the 117.1875 MHz reference" }
    foreach {k v} $cfg {
        if {[lsearch $order $k] >= 0} continue
        if {[catch {set_property CONFIG.$k $v $ip} err]} {
            error "gtwizard rejected $k = $v\n$err"
        }
    }
    # Buffer bypass: the status port of a buffer goes before the buffer. With
    # the TX buffer off the wizard takes TXOUTCLK from the reference and makes
    # each lane's transmit word clock with an MMCM (one per lane).
    set cfg2 {}
    if {!$txbuf} { lappend cfg2 gt0_val_port_txbufstatus false gt0_val_txbuf_en false }
    if {!$rxbuf} { lappend cfg2 gt0_val_port_rxbufstatus false gt0_val_rxbuf_en false }
    foreach {k v} $cfg2 {
        if {[catch {set_property CONFIG.$k $v $ip} err]} {
            error "gtwizard rejected $k = $v\n$err"
        }
    }

    # the wizard's divider choices must be the ones INTERFACES.md section 2 states
    set want {gt0_pll0_fbdiv 4 gt0_pll0_fbdiv_45 4 gt0_pll0_refclk_div 1 gt0_pll0_txout_div 1 gt0_pll0_rxout_div 1}
    foreach {k v} $want {
        set got [get_property CONFIG.$k $ip]
        puts "GTP_CORE $k = $got (want $v)"
        if {$got != $v} { error "gtwizard chose $k = $got, expected $v" }
    }
    return $ip
}
