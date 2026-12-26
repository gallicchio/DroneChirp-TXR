// tb_start_meter.v - rtl/start_meter.v alone: levels that change at known times of a 3.2 us frame, FCLK0 at two frequencies.  The
// mean time that software would work out (sw/dctx.py, read_starts) must lie within half a clock over the samples slipped (twice the
// expected error); a level moved by 1 ns must read 1 ns later; a dead level counts nothing.
`timescale 1ps/1fs
`default_nettype none
module tb_start_meter;
    real half = 3999.9, at [0:3];
    reg  clk = 1'b0, frame = 1'b0, latch = 1'b0;
    reg  [3:0] mark = 4'd0;
    wire busy; wire [31:0] frames, t; wire [127:0] sum_r, sum_f, edges;
    start_meter dut (.clk(clk), .frame(frame), .mark(mark), .latch(latch), .busy(busy), .frames(frames), .t(t), .sum_r(sum_r), .sum_f(sum_f), .edges(edges));
    always #(half) clk = ~clk;
    always begin frame = 1'b1; #1600000; frame = 1'b0; #1600000; end
    // a level: changes at[c] after the frame's beginning and again half a frame later; at[c] is below half a frame
    genvar g;
    generate for (g = 0; g < 4; g = g + 1) begin : m
        always @(frame) if (at[g] >= 0) mark[g] <= #(at[g]) frame ^ (g == 2);          // mark 2 falls where the others rise
    end endgenerate
    integer fails = 0, n, c, trial; reg [31:0] f0, t0, s0 [0:3], z0 [0:3], e0 [0:3];
    real spf, slip, bound, r, f, k, got [0:3], base [0:3];
    task copy; begin
        @(negedge clk) latch = 1'b1; @(negedge clk) latch = 1'b0; #(half * 8); wait (!busy); @(negedge clk);
    end endtask
    task check(input [8*40-1:0] what, input ok, input real v); begin
        if (!ok) fails = fails + 1; $display("%s %0s: %0.1f ps", ok ? "ok  " : "FAIL", what, v); end endtask
    task measure(input integer nf); begin
        copy; f0 = frames; t0 = t;
        for (c = 0; c < 4; c = c + 1) begin s0[c] = sum_r[32*c +: 32]; z0[c] = sum_f[32*c +: 32]; e0[c] = edges[32*c +: 32]; end
        #(3200000.0 * nf); copy;
        n = frames - f0; t0 = t - t0; spf = t0 * 1.0 / n;
        slip = t0 - n * $floor(spf + 0.5); if (slip < 0) slip = -slip;
        for (c = 0; c < 4; c = c + 1) begin
            s0[c] = sum_r[32*c +: 32] - s0[c]; z0[c] = sum_f[32*c +: 32] - z0[c]; e0[c] = edges[32*c +: 32] - e0[c];
            r = s0[c] * 1.0 / n; f = z0[c] * 1.0 / n;
            k = ((r - spf / 2) * (r - spf / 2) < (f - spf / 2) * (f - spf / 2)) ? r : f;
            got[c] = k / spf * 3200000.0; if (got[c] >= 1600000.0) got[c] = got[c] - 1600000.0;
        end
    end endtask
    initial begin
        at[0] = 100.0; at[1] = 812345.0; at[2] = 1599000.0; at[3] = -1.0;
        #20000000;
        for (trial = 0; trial < 4; trial = trial + 1) begin
            if (trial == 1) half = 3996.2;                  // 0.38 samples a frame: the simulated board's
            if (trial == 2) half = 4000.4137;               // 100 ppm, slips the other way
            if (trial == 3) half = 4000.4;                  // exactly 1/25 of a sample a frame: the worst case for this meter
            #20000000; measure(1200);
            bound = 2 * half / 4 / slip + 20;
            if (trial == 3) bound = 2 * half / 25;
            $display("     %0d frames, %0.1f samples slipped", n, slip);
            for (c = 0; c < 3; c = c + 1) begin
                r = got[c] - at[c]; if (r > 800000.0) r = r - 1600000.0; if (r < -800000.0) r = r + 1600000.0;
                check(c == 0 ? "level 0, just after the frame's edge" : c == 1 ? "level 1, amid" : "level 2, just before the edge, inverted",
                      r > -2 * bound && r < 2 * bound, r);
                base[c] = got[c];
                if (e0[c] < 2 * n - 2 || e0[c] > 2 * n + 2) begin fails = fails + 1; $display("FAIL edges %0d in %0d frames", e0[c], n); end
            end
            if (e0[3] != 0) begin fails = fails + 1; $display("FAIL the dead level counted %0d", e0[3]); end
            at[1] = at[1] + 1067.0; #20000000; measure(1200); at[1] = at[1] - 1067.0;
            check("level 1, one place later (1067 ps)", got[1] - base[1] > 1067 - 2 * bound && got[1] - base[1] < 1067 + 2 * bound, got[1] - base[1]);
        end
        if (fails == 0) $display("ALL TESTS PASSED"); else $display("%0d FAILED", fails);
        $finish;
    end
endmodule
`default_nettype wire
