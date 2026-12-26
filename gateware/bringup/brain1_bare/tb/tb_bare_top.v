// tb_bare_top.v - the bench build's whole top level on stand-ins: registers, loopback, wrong bits counted, PPS through the
// pad, REF and TRIG pads, the SFP pins never driven.
`timescale 1ps/1ps
`default_nettype none
module tb_bare_top;
    wire [13:0] sfp; wire pp, pr, pt; wire [7:0] led;
    genvar g; generate for (g = 0; g < 14; g = g + 1) begin : pu pullup (sfp[g]); end endgenerate
    pulldown (pp); pulldown (pr); pulldown (pt);
    assign sfp[8] = 1'b0; assign sfp[9] = 1'b0;       // MOD_ABS of both cages, grounded by the cables
    dctx_top #(.PPS_HOLDOFF(3000)) dut (.refclk0_p(1'b0), .refclk0_n(1'b1), .refclk1_p(1'b0), .refclk1_n(1'b0), .gtp_rxp(2'b00), .gtp_rxn(2'b11), .gtp_txp(), .gtp_txn(),
                  .sfp_s(sfp), .pad_pps(pp), .pad_ref(pr), .pad_trig(pt), .led(led));
    defparam dut.u_bare.GATE_LOG2 = 13;
    defparam dut.u_bare.WIN_LOG2 = 13;
    defparam dut.u_bare.PPS_WIDTH = 100;
    integer fails = 0, i, hist [0:7]; reg [31:0] v, e0, e1, a, b;
    task chk(input [8*72-1:0] what, input ok, input [31:0] val); begin
        $display("%s %0s: %0d (0x%h)", ok ? "ok  " : "FAIL", what, val, val); if (!ok) fails = fails + 1; end endtask
    initial begin
        for (i = 0; i < 8; i = i + 1) hist[i] = 0;
        #1000000;
        dut.u_ps.rd(32'h43C00000, v); chk("ID", v == 32'h44435458, v);
        dut.u_ps.rd(32'h43C00400, v); chk("bench build's mark", v == 32'h42415236, v);
        dut.u_ps.rd(32'h43C00404, v); chk("pads off at the start", v == 0 && pp === 1'b0 && pr === 1'b0 && pt === 1'b0, v);
        dut.u_ps.rd(32'h43C00408, v); chk("SFP pins: 0x3CFF, both MOD_ABS low", v[13:0] == 14'h3CFF, v[13:0]);
        dut.u_ps.rd(32'h43C00100, v); chk("lowest swing, both polarities", v == 32'h1800, v);
        // loopback
        if (!$test$plusargs("quick")) begin
        dut.u_ps.wr(32'h43C00100, 32'h1802); dut.u_ps.wr(32'h43C00200, 32'h1802);
        #60000000;
        dut.u_ps.rd(32'h43C00114, v); chk("lane 0 locked", v[3], v);
        dut.u_ps.rd(32'h43C00214, v); chk("lane 1 locked", v[3], v);
        dut.u_ps.wr(32'h43C00110, 32'h21); dut.u_ps.wr(32'h43C00210, 32'h21); #3000000;
        dut.u_ps.rd(32'h43C00118, v); chk("lane 0 errors before", v == 0, v);
        for (i = 0; i < 20; i = i + 1) begin dut.u_ps.wr(32'h43C00410, i < 7 ? 32'd3 : 32'd1); #200000; end
        #20000000;
        dut.u_ps.rd(32'h43C00118, v); chk("lane 0: 20 wrong bits counted", v == 20, v);
        dut.u_ps.rd(32'h43C00124, v); chk("lane 0: 20 wrong words", v == 20, v);
        dut.u_ps.rd(32'h43C00218, v); chk("lane 1: 7 wrong bits counted", v == 7, v);
        dut.u_ps.rd(32'h43C00430, v); chk("asked for: 7, 20", v == {16'd7, 16'd20}, v);
        dut.u_ps.rd(32'h43C00114, v); chk("lane 0 still locked", v[3] && !v[5], v);
        end
        // TX_EN's interlock, inside only
        dut.u_ps.wr(32'h43C00010, 32'h00030001); #1000000;
        dut.u_ps.rd(32'h43C0000C, v); chk("TX_EN granted inside", v[4], v);
        dut.u_ps.rd(32'h43C00408, v); chk("SFP pins unchanged with TX_EN, RX_SEL, GNSS_EN set", v[13:0] == 14'h3CFF, v[13:0]);
        // a lost clock lowers it, at the pad that shows it too, and software's second word raises it (the first here comes too early: no reset)
        #12000000;      // the memories' gate waits 1024 clocks after the transceivers are ready, and only then takes a lock that falls for a loss
        dut.u_ps.wr(32'h43C00404, 32'h4001); #1000000; dut.u_ps.rd(32'h43C00408, v); chk("TX_EN on the TRIG pad: high", v[17] && pt === 1'b1, v);
        dut.u_ps.wr(32'h43C00404, 32'h6001); #2000000;
        dut.u_ps.rd(32'h43C00408, v); chk("a transmit clock lost: the pad low", !v[17] && pt === 1'b0, v);
        dut.u_ps.rd(32'h43C0000C, v); chk("STATUS: muted, a transmit clock's mark, TX_EN low", v[14:11] == 4'b1110 && !v[4], v);
        dut.u_ps.rd(32'h43C00010, v); chk("the request still on", v[0], v);
        dut.u_ps.rd(32'h43C00488, v); chk("the pad low within 0.5 us, FCLK0 cycles", v > 2 && v < 62, v);
        dut.u_ps.wr(32'h43C00404, 32'h4001); #3000000;
        dut.u_ps.wr(32'h43C00008, 32'h300); #1000000; dut.u_ps.rd(32'h43C00408, v); chk("both words without a reset: still low", !v[17], v);
        dut.u_ps.wr(32'h43C00008, 32'h003); #1000000; dut.u_ps.wr(32'h43C00008, 32'h000); #40000000;
        dut.u_ps.wr(32'h43C00008, 32'h100); #1000000;
        dut.u_ps.rd(32'h43C0000C, v); chk("the first word: marks gone, still muted", v[14:11] == 4'b1000 && !v[4], v);
        dut.u_ps.wr(32'h43C00008, 32'h200); #1000000;
        dut.u_ps.rd(32'h43C0000C, v); chk("the second word: TX_EN up again", v[14:11] == 0 && v[4], v);
        dut.u_ps.rd(32'h43C00408, v); chk("  and at the pad", v[17] && pt === 1'b1, v);
        dut.u_ps.rd(32'h43C00490, v); chk("never driven under the mute", v == 0, v);
        dut.u_ps.rd(32'h43C00408, v); chk("SFP pins unchanged", v[13:0] == 14'h3CFF, v[13:0]);
        dut.u_ps.wr(32'h43C00404, 0);  dut.u_ps.wr(32'h43C00010, 0);
        // ALERT_N
        dut.u_ps.wr(32'h43C00404, 32'h2); #500000; dut.u_ps.rd(32'h43C0000C, v); chk("ALERT_N low seen", !v[5] && v[6], v);
        dut.u_ps.wr(32'h43C00404, 32'h0); dut.u_ps.wr(32'h43C00010, 32'h100); #500000;
        dut.u_ps.rd(32'h43C0000C, v); chk("ALERT_N flag cleared", v[5] && !v[6], v);
        dut.u_ps.rd(32'h43C00014, v); chk("one falling edge, none from the start (alert_mon.v)", v == 1, v);
        // static pads
        dut.u_ps.wr(32'h43C00404, 32'hF1); #2000000; dut.u_ps.rd(32'h43C00408, v); chk("REF, TRIG pads read high", v[17:16] == 2'b11, v);
        dut.u_ps.rd(32'h43C00304, v); chk("PPS pad reads high", v[0], v);
        dut.u_ps.wr(32'h43C00404, 32'h11); #2000000; dut.u_ps.rd(32'h43C00408, v); chk("REF, TRIG pads read low", v[17:16] == 2'b00, v);
        // running: PPS every 5000 cycles of FCLK0 (7992.4 ps in stubs.v), hold-off 3000 here: 39.962 us = 37464.4 eighths of 1066.67 ps
        dut.u_ps.wr(32'h43C0040C, 32'd5000); dut.u_ps.wr(32'h43C00300, 32'h100);
        dut.u_ps.wr(32'h43C00404, 32'h9);
        #60000000;
        for (i = 0; i < ($test$plusargs("quick") ? 5 : 16); i = i + 1) begin
            #39966000; dut.u_ps.rd(32'h43C00308, a); dut.u_ps.rd(32'h43C0030C, b); dut.u_ps.rd(32'h43C00314, v);
            hist[b[2:0]] = hist[b[2:0]] + 1;
            if (i > 1) chk("interval, 37464.4 eighths +-1", v >= 32'd37463 && v <= 32'd37466, v);
            if (i > 1) begin dut.u_ps.rd(32'h43C00330, v); chk("REF counted in one PPS: 5000 +-1", v >= 4999 && v <= 5001, v); end
        end
        $display("eighths seen: %0d %0d %0d %0d %0d %0d %0d %0d", hist[0], hist[1], hist[2], hist[3], hist[4], hist[5], hist[6], hist[7]);
        dut.u_ps.rd(32'h43C00414, v); chk("TRIG edges in 8192 cycles: 40.96", v >= 40 && v <= 42, v);
        dut.u_ps.rd(32'h43C00418, v); chk("TRIG high samples: 32/300 of 8192 = 873.8", v >= 840 && v <= 910, v);
        dut.u_ps.rd(32'h43C00420, a); chk("lane 0's clock high: half", a > 3900 && a < 4300, a);
        dut.u_ps.rd(32'h43C00424, b); chk("lane 1's clock high: half", b > 3900 && b < 4300, b);
        dut.u_ps.rd(32'h43C00428, v); chk("both high: a tenth, 819 (the stand-in's lanes are 2 places apart)", v > 740 && v < 900, v);
        // the pattern's starts tagged in the PPS's frame: 1500 eighths apart here to one
        dut.u_ps.rd(32'h43C00440, v); chk("pattern starts tagged", v > 100, v);
        // the beat log: the reference, both word clocks and the PPS
        dut.u_ps.wr(32'h43C00450, 32'h47); #150000000;
        dut.u_ps.rd(32'h43C00450, v); chk("beat log holds entries", v > 8, v); a = v;
        for (i = 0; i < a && i < 24; i = i + 1) begin
            dut.u_ps.wr(32'h43C00454, i); dut.u_ps.rd(32'h43C00458, b); $display("     beat log %0d: channel %0d at %0d", i, b[31:29], b[28:0]); end
        if (fails == 0) $display("ALL TESTS PASSED"); else $display("%0d FAILED", fails);
        $finish;
    end
endmodule
