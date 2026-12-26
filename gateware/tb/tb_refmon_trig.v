// tb_refmon_trig.v - REF_MON counted against the FCLK0 gate and against PPS, its present bit, and TRIG OUT's
// sources (level, inversion, lane 0's pattern start every 300 words, the PPS edge, the tagger's frame) and pulse width.
// Scaled: a 2^12-cycle gate (32.768 us), a PPS every 20 us; REF_MON at 10 MHz (a lab), then 125.01 MHz (the drone's
// GPSDO, a hair off FCLK0's 125 MHz so their phases slide) and 200 MHz; TX words at 187.5 MHz.
`timescale 1ns/1ps
`default_nettype none
module tb_refmon_trig;
    reg clk = 0, tx_clk = 0, ref_mon = 0, pps_tog = 0;
    always #4 clk = ~clk;                       // FCLK0 125 MHz
    always #(8.0/3.0) tx_clk = ~tx_clk;         // TXUSRCLK2 187.5 MHz (5.333 ns)
    real    half = 50.0;                        // 10 MHz, then faster
    always #(half) ref_mon = ~ref_mon;
    reg  frame = 0;
    always #1600 frame = ~frame;                // two patterns a period
    reg  [8:0]  idx = 0;                        // lane 0's word index, 0..299
    always @(posedge tx_clk) idx <= (idx == 299) ? 9'd0 : idx + 1'b1;
    reg  [31:0] ctrl = 32'h0020_0001;           // pattern start, 32 words
    wire [31:0] gate_count, pps_count, pps_total;
    wire        present, trig;
    refmon_trig #(.GATE_LOG2(12), .PRESENT_MIN(100)) dut (
        .clk(clk), .ref_clk(ref_mon), .pps_tog(pps_tog), .gate_count(gate_count), .pps_count(pps_count),
        .pps_total(pps_total), .present(present), .tx_clk(tx_clk), .tx_start(idx == 0), .ctrl(ctrl), .frame(frame), .trig(trig));
    integer fails = 0, hi, t, rises, first_rise;
    reg     trig_d;
    task check(input ok, input [8*64-1:0] what);
        begin
            if (ok) $display("PASS %0s", what); else begin $display("FAIL %0s", what); fails = fails + 1; end
        end
    endtask
    initial begin
        // PPS every 20 us, from t = 10 us
        #10000;
        repeat (4) begin pps_tog = ~pps_tog; #20000; end
        check(pps_count >= 199 && pps_count <= 201, "REF_MON between PPS edges: 200 +-1");
        $display("     pps_count %0d, gate_count %0d (exact 327.68), pps_total %0d", pps_count, gate_count, pps_total);
        check(gate_count == 327 || gate_count == 328, "REF_MON in a 2^12-cycle gate: 327.68 +-1");
        check(present, "present (count > 100)");
        // TRIG OUT, source 1: rises once every 300 words, 32 words high
        hi = 0; rises = 0; first_rise = -1; trig_d = 0;
        for (t = 0; t < 900; t = t + 1) begin
            @(posedge tx_clk); #0.1;
            if (trig) hi = hi + 1;
            if (trig && !trig_d) rises = rises + 1;
            trig_d = trig;
        end
        check(rises == 3 && hi == 96, "TRIG OUT on the pattern start: 3 pulses of 32 words in 900 words");
        $display("     rises %0d, high %0d words", rises, hi);
        // source 0 (level), inverted
        ctrl = 32'h0000_0010; repeat (8) @(posedge tx_clk); #0.1;
        check(trig == 1, "TRIG OUT level 1");
        ctrl = 32'h0000_0030; repeat (8) @(posedge tx_clk); #0.1;
        check(trig == 0, "TRIG OUT level 1, inverted");
        // source 2: the PPS edge, 10 words wide
        ctrl = 32'h000A_0002; repeat (8) @(posedge tx_clk);
        hi = 0; pps_tog = ~pps_tog;
        for (t = 0; t < 40; t = t + 1) begin @(posedge tx_clk); #0.1; if (trig) hi = hi + 1; end
        check(hi == 10, "TRIG OUT on a PPS edge: 10 words");
        // source 4: the frame itself, straight and inverted, not resampled
        ctrl = 32'h0000_0004; repeat (8) @(posedge tx_clk);
        @(posedge frame); #0.1; hi = trig; @(negedge frame); #0.1; hi = hi + 2 * trig;
        check(hi == 1, "TRIG OUT follows the frame");
        ctrl = 32'h0000_0024; repeat (8) @(posedge tx_clk);
        @(posedge frame); #0.1; hi = trig; @(negedge frame); #0.1; hi = hi + 2 * trig;
        check(hi == 2, "TRIG OUT follows the frame, inverted");
        ctrl = 32'h0000_0000;
        // the drone's 125 MHz, a hair off FCLK0 (125.01 MHz: 4.0 ns less 0.32 ps a half period), then 200 MHz
        half = 4.0 * 125.0 / 125.01;
        #70000;
        repeat (3) begin pps_tog = ~pps_tog; #20000; end
        check(pps_count >= 2499 && pps_count <= 2501, "REF_MON at 125.01 MHz between PPS edges: 2500.2 +-1");
        check(gate_count >= 4095 && gate_count <= 4098, "REF_MON at 125.01 MHz in a 2^12-cycle gate: 4096.3 +-1");
        $display("     125.01 MHz: pps_count %0d, gate_count %0d", pps_count, gate_count);
        half = 2.5;
        #70000;
        repeat (3) begin pps_tog = ~pps_tog; #20000; end
        check(pps_count >= 3999 && pps_count <= 4001, "REF_MON at 200 MHz between PPS edges: 4000 +-1");
        check(gate_count >= 6552 && gate_count <= 6554, "REF_MON at 200 MHz in a 2^12-cycle gate: 6553.6 +-1");
        $display("     200 MHz: pps_count %0d, gate_count %0d", pps_count, gate_count);
        // no REF_MON: absent after a gate
        force ref_mon = 0; #70000;
        check(!present && gate_count == 0, "no REF_MON: count 0, not present");
        if (fails == 0) $display("ALL TESTS PASSED"); else $display("%0d FAILED", fails);
        $finish;
    end
endmodule
`default_nettype wire
