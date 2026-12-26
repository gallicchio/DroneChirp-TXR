#!/usr/bin/env python3
"""make_bare.py - make the bench build's sources from the design's own (gateware/rtl, tcl, constraints), so that every
difference is one of the replacements below, or one of the two files in rtl/ here.  Each text must occur exactly once,
or it stops.

    python3 make_bare.py OUTDIR [share|five|slow]
        # share: both lanes on one transmit word clock (one MMCM, one phase aligner)
        # five:  the design's own dividers.  The 117.1875 MHz that stands in for P2C_CLK is the transceivers' reference too,
        #        through GTGREFCLK0, an input that UG482 keeps for tests: x16, and five places for each word clock
        #        0x404[9] holds the word clocks' buffers: the transmit ones until their MMCMs lock, the receive ones until the PLL does
        # slow:  as five, to find what damages the pattern memories: the read addresses of the copies that are sent go through three
        #        look-up tables, so that they arrive as late in the cycle as those of the reference copies
"""
import os, shutil, sys
here = os.path.dirname(os.path.abspath(__file__))
gw = os.path.normpath(os.path.join(here, "..", ".."))
src = os.path.abspath(sys.argv[1])
share, slow = "share" in sys.argv[2:], "slow" in sys.argv[2:]
five = slow or "five" in sys.argv[2:]
os.makedirs(src, exist_ok=True)


def patch(path, out, reps):
    s = open(os.path.join(gw, path)).read()
    for old, new in reps:
        assert s.count(old) == 1, (path, s.count(old), old)
        s = s.replace(old, new)
    open(os.path.join(src, out), "w").write(s)


for f in "alert_mon axil_bridge cdc drp_bridge freq_counter lb_checker mem_gate pat_player pat_ram pps_tagger refmon_trig start_meter".split():
    shutil.copy(os.path.join(gw, "rtl", f + ".v"), src)
shutil.copy(os.path.join(gw, "tcl", "ps7_brain1.tcl"), src)
for f in "bare_test beat_log content_tag".split():
    shutil.copy(os.path.join(here, "rtl", f + ".v"), src)

# the PPS front end: its clock comes from a net and not from the pins U2/U1 (the SFP pod gives none that is known)
patch("rtl/pps_frontend.v", "pps_frontend.v", [
    ("    IBUFDS u_ibufds (.I(p2c_clk_p), .IB(p2c_clk_n), .O(p2c_in));", "    assign p2c_in = p2c_clk_p;       // bench build: a net"),
    ("    input  wire       pps_pad,\n", "    input  wire       pps_pad,\n    input  wire       trig_pad,          // bench build: TRIG OUT read back at its own pad\n"
     "    output wire       trig_o,\n    output reg  [7:0] samp_t = 8'd0,\n"),
    ("        // CLKDIV (BUFR) and pclk (BUFG) come from the same VCO", """        // bench build: TRIG OUT (lane 0's pattern start) sampled by the same clocks as the PPS
        wire trig_in;
        wire [8:1] qt;
        IBUF u_ibuf_t (.I(trig_pad), .O(trig_in));
        ISERDESE2 #(
            .INTERFACE_TYPE("NETWORKING"), .DATA_RATE("DDR"), .DATA_WIDTH(8), .SERDES_MODE("MASTER"), .IOBDELAY("NONE"),
            .NUM_CE(1), .OFB_USED("FALSE"), .DYN_CLKDIV_INV_EN("FALSE"), .DYN_CLK_INV_EN("FALSE")
        ) u_iserdes_t (
            .D(trig_in), .DDLY(1'b0), .OFB(1'b0),
            .CLK(clk_fast), .CLKB(~clk_fast), .CLKDIV(clk_div), .CLKDIVP(1'b0), .OCLK(1'b0), .OCLKB(1'b0),
            .CE1(1'b1), .CE2(1'b1), .RST(rst_s[1]), .BITSLIP(1'b0), .DYNCLKDIVSEL(1'b0), .DYNCLKSEL(1'b0),
            .SHIFTIN1(1'b0), .SHIFTIN2(1'b0),
            .Q1(qt[1]), .Q2(qt[2]), .Q3(qt[3]), .Q4(qt[4]), .Q5(qt[5]), .Q6(qt[6]), .Q7(qt[7]), .Q8(qt[8]),
            .O(trig_o), .SHIFTOUT1(), .SHIFTOUT2());
        always @(posedge pclk) samp_t <= {qt[1], qt[2], qt[3], qt[4], qt[5], qt[6], qt[7], qt[8]};

        // CLKDIV (BUFR) and pclk (BUFG) come from the same VCO""")])

top = open(os.path.join(gw, "rtl/dctx_top.v")).read()
a = top.index("    input  wire        p2c_clk_p,")
b = top.index("    output wire [7:0]  led\n);")
ports = """    // Port B's S0..S13: the SZG-DUALSFP pod's SFP lines.  Inputs only, with pull-ups
    input  wire [13:0] sfp_s,
    // S14, S15, S16 (P5, R7, P6): not used by that pod.  Off until 0x404[0] is written
    inout  wire        pad_pps,
    inout  wire        pad_ref,
    inout  wire        pad_trig,
"""
top = top[:a] + ports + top[b:]


def rep(old, new):
    global top
    assert top.count(old) == 1, (top.count(old), old)
    top = top.replace(old, new)


rep("    // ---------------------------------------------------------------- PS + AXI\n", """    // ---------------------------------------------------------------- the bench build's stand-ins for the pod
    wire        s_pps_f9p, s_alert_n, s_tx_en, s_rx_sel, s_gnss_en, s_trig;
    wire        s_ref_mon, trig_in, pps_out, ref_d1, ref_d2, ref_out, trig_static, trig_level, pad_oe;
    wire [1:0]  inject;
    wire [31:0] bare_rd;
    wire        p2c_pll_fb, p2c_pll_o, p2c_net, p2c_pll_lock, ref_raw, ref_net;
    wire [7:0]  trig_samp;
    wire [31:0] tt_seq, s_tt_seq;
    wire [63:0] tt_tag, s_tt_tag;
    wire        tt_clr, tt_clr_p, ungate, word_hold, ref_off, mmcm_off, tx_on_pad;
    wire [1:0]  trig_from, piece_hit;
    wire [39:0] piece;
    wire [31:0] found;
    reg         tx1_word0 = 1'b0;

    // ---------------------------------------------------------------- PS + AXI
""")
rep(".pps_pad(s_pps),", ".pps_pad(pad_pps), .trig_pad(pad_trig), .trig_o(trig_in), .samp_t(trig_samp),")
rep(".always_on(1'b0),", ".always_on(ungate),")      # 0x404[8]: as before mem_gate.v
rep(".gt1_data_valid_in         (1'b1),", ".gt1_data_valid_in         (~mmcm_off),")      # an input the design does not use; 0x404[13]
rep(".gt0_pll0reset_out      (),", ".gt0_pll0reset_out      (ref_raw),")      # build.tcl puts the reference clock on this unused output
rep(".p2c_clk_p(p2c_clk_p), .p2c_clk_n(p2c_clk_n),", ".p2c_clk_p(p2c_net), .p2c_clk_n(1'b0),")
rep(".gt0_txdata_in             (txdata[0]),", ".gt0_txdata_in             (txdata[0] ^ {12'd0, inject[0], 7'd0}),")
rep(".gt1_txdata_in             (txdata[1]),", ".gt1_txdata_in             (txdata[1] ^ {12'd0, inject[1], 7'd0}),")
rep("        default: rd_data = 32'd0;\n        endcase\n    end\n\n    // ---------------------------------------------------------------- LEDs", """        4'h4: rd_data = bare_rd;
        default: rd_data = 32'd0;
        endcase
    end

    // ---------------------------------------------------------------- bench build: P2C_CLK's stand-in and the pads
    // 125 MHz x 15 / 16 = 117.1875 MHz from the transceivers' reference: coherent with the pattern and not touched by a
    // reset of the transmitters, as the pod's is
    BUFG u_ref_bufg (.I(ref_raw), .O(ref_net));
    PLLE2_BASE #(.CLKIN1_PERIOD(8.000), .DIVCLK_DIVIDE(2), .CLKFBOUT_MULT(15), .CLKOUT0_DIVIDE(8)) u_p2c_pll (
        .CLKIN1(ref_net), .CLKFBIN(p2c_pll_fb), .CLKFBOUT(p2c_pll_fb), .CLKOUT0(p2c_pll_o),
        .CLKOUT1(), .CLKOUT2(), .CLKOUT3(), .CLKOUT4(), .CLKOUT5(), .LOCKED(p2c_pll_lock), .PWRDWN(1'b0),
        .RST(ref_off));
    BUFG u_p2c_bufg (.I(p2c_pll_o), .O(p2c_net));

    // the pattern's starts (TRIG OUT) tagged in the PPS tagger's frame: this tagger counts from the same moment
    cdc_pulse u_tt_clr (.src_clk(clk), .src_pulse(tt_clr), .dst_clk(pclk), .dst_pulse(tt_clr_p));
    pps_tagger #(.HOLDOFF(64)) u_tt (
        .clk(pclk), .samp(trig_samp), .falling(1'b0), .clear(tt_clr_p),
        .seq(tt_seq), .tag(tt_tag), .delta(), .now(), .level(), .edge_tog());
    cdc_snapshot #(.W(96)) u_tt_snap (.src_clk(pclk), .src_d({tt_tag, tt_seq}), .dst_clk(clk), .dst_q({s_tt_tag, s_tt_seq}));

    // the pattern's bits found again in what comes back, without the checkers and their memories
    generate for (g = 0; g < 2; g = g + 1) begin : g_find
        content_tag u_find (.clk(rx_clk[g]), .rxdata(rxdata[g]), .piece(piece), .hit(piece_hit[g]), .rot(found[16*g +: 5]), .n(found[16*g + 5 +: 11]));
    end endgenerate
    always @(posedge tx_clk[1]) tx1_word0 <= (tx_idx[1] < 9'd32);
    wire trig_pick = tx_on_pad ? s_tx_en : (trig_from == 2'd0) ? s_trig : (trig_from == 2'd1) ? piece_hit[0] : (trig_from == 2'd2) ? piece_hit[1] : tx1_word0;

    bare_test u_bare (
        .clk(clk), .wr_en(wr_en), .wr_addr(wr_addr), .wr_data(wr_data), .rd_word(rd_addr[7:2]), .rd_data(bare_rd),
        .sfp_s(sfp_s), .pll_locked(p2c_pll_lock),
        .pad_oe(pad_oe), .pps_o(pps_out), .ref_d1(ref_d1), .ref_d2(ref_d2), .trig_static(trig_static),
        .trig_level(trig_level), .ref_i(s_ref_mon), .trig_i(trig_in), .alert_n(s_alert_n), .pps_f9p(s_pps_f9p),
        .ungate(ungate), .hold(word_hold), .ref_off(ref_off), .mmcm_off(mmcm_off), .signs({mem_lost_ref | mem_lost_tx, !pll_st[0], !(&pll_st[3:2]), pll_st[1]}), .mute(mem_mute), .tx_en(s_tx_en), .tx_on_pad(tx_on_pad), .trig_from(trig_from), .piece(piece), .found(found), .tt_seq(s_tt_seq), .tt_tag(s_tt_tag), .tt_clr(tt_clr), .beat_ck({p2c_net, rx_clk[1], rx_clk[0], tx_clk[1], tx_clk[0], ref_net}),
        .tx_clk(tx_clk), .inject(inject));
    ODDR #(.DDR_CLK_EDGE("SAME_EDGE")) u_ref_oddr (.C(clk), .CE(1'b1), .D1(ref_d1), .D2(ref_d2), .R(1'b0), .S(1'b0), .Q(ref_out));
    OBUFT u_ob_pps  (.I(pps_out), .T(~pad_oe), .O(pad_pps));      // its input buffer is in pps_frontend
    OBUFT u_ob_ref  (.I(ref_out), .T(~pad_oe), .O(pad_ref));
    OBUFT u_ob_trig (.I(trig_static ? trig_level : trig_pick), .T(~pad_oe), .O(pad_trig));
    IBUF  u_ib_ref  (.I(pad_ref),  .O(s_ref_mon));             // TRIG's input buffer is in pps_frontend too

    // ---------------------------------------------------------------- LEDs""")
# the pod swaps P and N and the GTP inverts back; that stays.  Lowest swing (253 mVppd) after configuration: the GTP's
# outputs also go down whatever cables the SFP pod has
rep("GT_CTRL_RESET = 32'h0008_1800;", "GT_CTRL_RESET = 32'h0000_1800;")
open(os.path.join(src, "dctx_top.v"), "w").write("// MADE BY make_bare.py from gateware/rtl/dctx_top.v: the bench build, not the pod's\n" + top)

if five:
    top = top.replace(".q0_clk1_gtrefclk_pad_p_in   (refclk1_p),", ".q0_clk1_gtrefclk_pad_p_in   (p2c_net),     // a clock of the fabric, build.tcl leads it to GTGREFCLK0")
    assert "(p2c_net),     // a clock" in top
    # ... and the other half of that unused pair carries 0x404[9] to the word clocks' buffers
    top = top.replace(".q0_clk1_gtrefclk_pad_n_in   (refclk1_n),", ".q0_clk1_gtrefclk_pad_n_in   (word_hold),")
    assert "(word_hold)," in top
    if slow:
        for old, new in ((".raddr(tx_raddr[g][9:0]), .rdata(tx_rdata[g]));", ".raddr(slow_a[9:0]), .rdata(tx_rdata[g]));"),
                         (".raddr(tx_raddr[g]), .rdata(tx_rdata[g]));", ".raddr(slow_a), .rdata(tx_rdata[g]));"),
                         ("            wire tx_ren, rx_ren;\n", "            wire tx_ren, rx_ren;\n            wire [10:0] slow_a;\n"
                          "            slow_path #(.W(11)) u_slow (.i(tx_raddr[g]), .o(slow_a));       // bench build: on purpose\n")):
            assert top.count(old) == 1, old
            top = top.replace(old, new)
        open(os.path.join(src, "slow_path.v"), "w").write('''// MADE BY make_bare.py: three look-up tables in a row that do nothing but take time
`default_nettype none
module slow_path #(parameter W = 11) (input wire [W-1:0] i, output wire [W-1:0] o);
    (* DONT_TOUCH = "TRUE" *) wire [W-1:0] a, b;
    genvar g;
    generate for (g = 0; g < W; g = g + 1) begin : l
        (* DONT_TOUCH = "TRUE" *) LUT1 #(.INIT(2'b10)) u0 (.I0(i[g]), .O(a[g]));
        (* DONT_TOUCH = "TRUE" *) LUT1 #(.INIT(2'b10)) u1 (.I0(a[g]), .O(b[g]));
        (* DONT_TOUCH = "TRUE" *) LUT1 #(.INIT(2'b10)) u2 (.I0(b[g]), .O(o[g]));
    end endgenerate
endmodule
`default_nettype wire
''')
    open(os.path.join(src, "dctx_top.v"), "w").write("// MADE BY make_bare.py from gateware/rtl/dctx_top.v: the bench build, not the pod's\n" + top)
patch("tcl/gtp_core.tcl", "gtp_core.tcl", [] if five else [
    ("foreach f {117.188 117.1875}", "foreach f {125.000 125}"),
    ("{gt0_pll0_fbdiv 4 gt0_pll0_fbdiv_45 4 ", "{gt0_pll0_fbdiv 3 gt0_pll0_fbdiv_45 5 ")])

x = open(os.path.join(gw, "constraints/dctx_pins.xdc")).read()
i, j = x.index("# ---- P2C_CLK: the same"), x.index("# ---- LEDs D1..D8")
S = "P1 M3 N1 N3 P2 R4 P3 N5 N4 N6 R5 L4 M4 L5".split()
new = "# ---- Port B's S0..S13: inputs with pull-ups, whatever is plugged in (bank 34, VIO2 = 3.3 V)\n"
new += "".join("set_property PACKAGE_PIN %s [get_ports {sfp_s[%d]}]\n" % (p, n) for n, p in enumerate(S))
new += """set_property IOSTANDARD LVCMOS33 [get_ports {sfp_s[*]}]
set_property PULLUP TRUE [get_ports {sfp_s[*]}]
# ---- S14, S15, S16: the SZG-DUALSFP pod has nothing there; driven only when software turns them on
set_property PACKAGE_PIN P5 [get_ports pad_pps]
set_property PACKAGE_PIN R7 [get_ports pad_ref]
set_property PACKAGE_PIN P6 [get_ports pad_trig]
set_property IOSTANDARD LVCMOS33 [get_ports {pad_pps pad_ref pad_trig}]
set_property PULLDOWN TRUE [get_ports {pad_pps pad_ref pad_trig}]
set_property DRIVE 4   [get_ports {pad_pps pad_trig}]
set_property SLEW SLOW [get_ports {pad_pps pad_trig}]
set_property DRIVE 8   [get_ports pad_ref]
set_property SLEW FAST [get_ports pad_ref]
create_clock -name refmon -period 5.000 [get_ports pad_ref]
set_property CLOCK_DEDICATED_ROUTE FALSE [get_nets -of_objects [get_pins u_refmon_bufg/I]]
set_max_delay -datapath_only -from [get_cells -hierarchical -filter {NAME =~ *u_refmon/rgray_reg*}] -to [get_cells -hierarchical -filter {NAME =~ *u_refmon/g1_reg*}] 4.000
# the 117.1875 MHz made from lane 0's word clock is timed as a clock of its own, as the pod's is
create_clock -name p2c_clk -period 8.533 [get_pins u_p2c_bufg/O]
set_false_path -to [get_cells -hierarchical -filter {NAME =~ *u_bare/u_in/s1_reg*}]
set_false_path -to [get_ports {pad_pps pad_ref pad_trig}]
set_false_path -from [get_ports {sfp_s[*] pad_pps pad_trig}]

"""
x = x[:i] + new + x[j:]
for old, nw in [("create_clock -name gtp_refclk -period 8.533", "create_clock -name gtp_refclk -period 8.000"),
                ("REFCLK, 117.1875 MHz LVDS, AC-coupled on the pod", "125 MHz LVDS from the SZG-DUALSFP pod"),
                ("set_false_path -to   [get_ports {led[*] s_tx_en s_rx_sel s_gnss_en}]\nset_false_path -from [get_ports {s_pps s_alert_n s_pps_f9p}]\n",
                 "set_false_path -to   [get_ports {led[*]}]\n"),
                ("set S_IOSTANDARD LVCMOS33\n", "")]:
    assert x.count(old) == 1, old
    x = x.replace(old, nw)
open(os.path.join(src, "pins.xdc"), "w").write("# MADE BY make_bare.py from constraints/dctx_pins.xdc: the bench build\n" + x)
shutil.copy(os.path.join(gw, "constraints", "dctx_impl.xdc"), os.path.join(src, "impl.xdc"))
if five:
    with open(os.path.join(src, "impl.xdc"), "a") as f:
        f.write("# Vivado stops at GTGREFCLK because it is 'reserved for test purposes only'; this is a test\n"
                "set_property SEVERITY {Warning} [get_drc_checks REQP-49]\n"
                "set_false_path -to [get_pins -hierarchical -filter {NAME =~ *clkout0_buf/S0}]\n")
        f.write("set_false_path -to [get_pins -hierarchical -filter {NAME =~ *rxoutclk_bufg*_i/S0}]\n")

PATCH_IP = """
proc patch_ip {f reps} {
    set fh [open $f r]; set s [read $fh]; close $fh
    foreach {old new} $reps {
        set i [string first $old $s]
        if {$i < 0 || [string first $old $s [expr {$i + 1}]] >= 0} { error "not exactly once in $f: $old" }
        set s [string replace $s $i [expr {$i + [string length $old] - 1}] $new]
    }
    set fh [open $f w]; puts -nonewline $fh $s; close $fh
    puts "BUILD patched [file tail $f]"
}
set ip $bdir/$tag.gen/sources_1/ip/gtp_core
# bench build: the reference clock's buffer reaches the top level on an output that nothing used
patch_ip $ip/gtp_core_support.v {{assign gt0_pll0reset_out = commonreset_i | gt0_pll0reset_i;} {assign gt0_pll0reset_out = q0_clk0_refclk_i;}}
"""
if five:
    PATCH_IP += """
# the word clocks' buffers: with 0x404[9] each waits for its MMCM's LOCKED.  The select pin of a BUFGCTRL, not the enable: the
# select may change at any moment without a short pulse at the output
patch_ip $ip/gtp_core_gt_usrclk_source.v {
    {.IB              (Q0_CLK1_GTREFCLK_PAD_N_IN)} {.IB              (1'b1)}
    {    txoutclk_mmcm0_i
    (} {    txoutclk_mmcm0_i
    (
        .HOLD                           (Q0_CLK1_GTREFCLK_PAD_N_IN),}
    {    txoutclk_mmcm2_i
    (} {    txoutclk_mmcm2_i
    (
        .HOLD                           (Q0_CLK1_GTREFCLK_PAD_N_IN),}
}
patch_ip $ip/gtp_core/example_design/support/gtp_core_clock_module.v {
    {  input         CLK_IN,} {  input         CLK_IN,
  input         HOLD,}
    {  BUFG clkout0_buf
   (.O   (CLK0_OUT),
    .I   (clkout0));} {  (* DONT_TOUCH = "TRUE" *) BUFGCTRL #(.INIT_OUT(0), .PRESELECT_I0("FALSE"), .PRESELECT_I1("FALSE")) clkout0_buf
   (.O (CLK0_OUT), .I0 (clkout0), .I1 (1'b0), .S0 (MMCM_LOCKED_OUT | ~HOLD), .S1 (1'b0), .CE0 (1'b1), .CE1 (1'b0),
    .IGNORE0 (1'b0), .IGNORE1 (1'b0));}
}
patch_ip $ip/gtp_core_support.v {
    {.Q0_CLK1_GTREFCLK_PAD_P_IN  (q0_clk1_gtrefclk_pad_p_in),} {.Q0_CLK1_GTREFCLK_PAD_P_IN  (1'b0),}
    {.PLL0REFCLKSEL_IN(3'b001),} {.PLL0REFCLKSEL_IN(3'b111),}
    {.GTREFCLK1_IN(tied_to_ground_i)} {.GTREFCLK1_IN(q0_clk1_gtrefclk_pad_p_in)}
}
patch_ip $ip/gtp_core_common.v {
    {.GTREFCLK1                      (GTREFCLK1_IN),} {.GTREFCLK1                      (tied_to_ground_i),}
    {.GTGREFCLK0                     (tied_to_ground_i),} {.GTGREFCLK0                     (GTREFCLK1_IN),}
    {    input           GTREFCLK1_IN,} {    input           GTREFCLK1_IN,     // bench build: goes to GTGREFCLK0}
}
"""
if five:
    G = "#(.INIT_OUT(0), .PRESELECT_I0(\"FALSE\"), .PRESELECT_I1(\"FALSE\"))"
    P = ".I1 (1'b0), .S0 (Q0_CLK1_GTREFCLK_PAD_P_IN | ~Q0_CLK1_GTREFCLK_PAD_N_IN), .S1 (1'b0), .CE0 (1'b1), .CE1 (1'b0), .IGNORE0 (1'b0), .IGNORE1 (1'b0),"
    PATCH_IP += """
# 0x404[13] holds lane 1's transmit MMCM in reset; it comes in on the core's data-valid input, whose own use is off in this design
patch_ip $ip/gtp_core_support.v {
    {.GT1_TX_MMCM_RESET_IN  (gt1_txmmcm_reset_i),} {.GT1_TX_MMCM_RESET_IN  (gt1_txmmcm_reset_i | ~gt1_data_valid_in),}
    {        .gt1_data_valid_in              (gt1_data_valid_in),} {        .gt1_data_valid_in              (1'b1),}
}
patch_ip $ip/gtp_core_support.v { {.Q0_CLK1_GTREFCLK_PAD_P_IN  (1'b0),} {.Q0_CLK1_GTREFCLK_PAD_P_IN  (gt0_pll0lock_i),} }
patch_ip $ip/gtp_core_gt_usrclk_source.v {
    {.I               (Q0_CLK1_GTREFCLK_PAD_P_IN),} {.I               (1'b0),}
    {BUFG rxoutclk_bufg1_i} {(* DONT_TOUCH = "TRUE" *) BUFGCTRL %s rxoutclk_bufg1_i}
    {BUFG rxoutclk_bufg3_i} {(* DONT_TOUCH = "TRUE" *) BUFGCTRL %s rxoutclk_bufg3_i}
    {.I                              (gt0_rxoutclk_i),} {.I0 (gt0_rxoutclk_i), %s}
    {.I                              (gt1_rxoutclk_i),} {.I0 (gt1_rxoutclk_i), %s}
}
""" % (G, G, P, P)
if share:
    PATCH_IP += """
# ONE transmit word clock for both lanes: lane 1 takes lane 0's (its own MMCM is left without a load and goes away) ...
patch_ip $ip/gtp_core_gt_usrclk_source.v {
    {assign GT1_TXUSRCLK_OUT = gt1_txusrclk_i;}   {assign GT1_TXUSRCLK_OUT = gt0_txusrclk_i;}
    {assign GT1_TXUSRCLK2_OUT = gt1_txusrclk_i;}  {assign GT1_TXUSRCLK2_OUT = gt0_txusrclk_i;}
    {assign GT1_TXCLK_LOCK_OUT = txoutclk_mmcm2_locked_i;} {assign GT1_TXCLK_LOCK_OUT = txoutclk_mmcm0_locked_i;}
}
# ... and the wizard's own phase aligner runs both lanes in its multi-lane mode (UG482 p. 101: lane 0 the master)
patch_ip $ip/gtp_core_init.v {
    {     .NUMBER_OF_LANES	  (1),
     .MASTER_LANE_ID      (0)
   )
   gt0_tx_manual_phase_i } {     .NUMBER_OF_LANES	  (2),
     .MASTER_LANE_ID      (0)
   )
   gt0_tx_manual_phase_i }
    {(U0_rst_tx_phalignment_i),   }  {(U0_rst_tx_phalignment_i | U1_rst_tx_phalignment_i),   }
    {(U0_run_tx_phalignment_i),      } {(U0_run_tx_phalignment_i & U1_run_tx_phalignment_i),      }
    {(U0_TXDLYSRESET),}      {({U1_TXDLYSRESET, U0_TXDLYSRESET}),}
    {(U0_TXDLYSRESETDONE),}  {({U1_TXDLYSRESETDONE, U0_TXDLYSRESETDONE}),}
    {(U0_TXPHINIT),}         {({U1_TXPHINIT, U0_TXPHINIT}),}
    {(U0_TXPHINITDONE),}     {({U1_TXPHINITDONE, U0_TXPHINITDONE}),}
    {(U0_TXPHALIGN),}        {({U1_TXPHALIGN, U0_TXPHALIGN}),}
    {(U0_TXPHALIGNDONE),}    {({U1_TXPHALIGNDONE, U0_TXPHALIGNDONE}),}
    {(U0_TXDLYEN)}           {({U1_TXDLYEN, U0_TXDLYEN})}
    {.PHASE_ALIGNMENT_DONE           (gt1_tx_phalignment_done_i),} {.PHASE_ALIGNMENT_DONE           (),}
    {(U1_TXDLYSRESET),}      {(),}
    {(U1_TXPHINIT),}         {(),}
    {(U1_TXPHALIGN),}        {(),}
    {(U1_TXDLYEN)}           {()}
    {assign  gt1_txsyncmode_i                     =  tied_to_vcc_i;} {assign  gt1_txsyncmode_i                     =  tied_to_ground_i;
assign  gt1_tx_phalignment_done_i            =  gt0_tx_phalignment_done_i;}
}
"""
patch("tcl/build.tcl", "build.tcl", [
    ("set root [file dirname $here]\n", "set root [file dirname $here]\nset_param general.maxThreads 4\n"),
    ("set tag dctx_3g75\n", "set tag dctx_bare\n"),
    ("set jobs 16", "set jobs 4"),
    ("add_files -norecurse [glob $root/rtl/*.v]\n", PATCH_IP + "add_files -norecurse [glob $here/*.v]\n"),
    ("$root/constraints/dctx_pins.xdc $root/constraints/dctx_impl.xdc", "$here/pins.xdc $here/impl.xdc"),
    ("[get_files dctx_impl.xdc]", "[get_files impl.xdc]"),
    ("[get_pins $bufg/I]]]", "[get_pins -quiet \"$bufg/I $bufg/I0\"]]]"),       # `five` has a BUFGCTRL there
    ("file mkdir $root/bitstreams\n", "foreach c [get_cells -hierarchical -filter {REF_NAME == GTPE2_CHANNEL}] { puts \"BUILD $c TXUSRCLK <- [get_cells -of_objects [get_pins -leaf -filter {DIRECTION == OUT} -of_objects [get_nets -of_objects [get_pins $c/TXUSRCLK]]]]\" }\nreport_io -file $bdir/io.rpt\nreport_drc -file $bdir/drc.rpt\nwrite_checkpoint -force $bdir/routed.dcp\nfile mkdir $root/out\n"),
    ("$root/bitstreams/$tag.bit\nfile copy", "$root/out/$tag.bit\nfile copy"),
    ("$root/bitstreams/$tag.hwh", "$root/out/$tag.hwh"),
    ('puts "BUILD wrote $root/bitstreams/$tag.bit"', 'puts "BUILD wrote $root/out/$tag.bit"')])
print("sources written")
