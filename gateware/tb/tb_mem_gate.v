// tb_mem_gate.v - the pattern memory's enable is off in the read clock's domain before, during and after every bad stretch
// of that clock.  The memory here is damaged by any read-clock edge that follows the last one by less than 4 ns while its
// enable is high; without the gate the same resets must damage it.
`timescale 1ns/1ps
`default_nettype none
module tb_mem_gate;
    reg clk = 0; always #4 clk = ~clk;
    reg req = 0, ready = 0;
    wire rst, allow;
    mem_gate #(.WAIT(64)) dut (.clk(clk), .req(req), .ready(ready), .rst(rst), .allow(allow));

    reg rclk = 0, bad = 1; integer seed = 7;
    always begin if (bad) #(0.3 + ($urandom(seed) % 40) / 10.0) rclk = ~rclk; else #2.667 rclk = ~rclk; end
    wire en;
    cdc_sync u_en (.clk(rclk), .d(allow), .q(en));
    realtime last = 0;
    integer hurt = 0, hurt_open = 0, reads = 0;
    always @(posedge rclk) begin
        if ($realtime - last < 4.0) begin hurt_open = hurt_open + 1; if (en) hurt = hurt + 1; end
        else if (en) reads = reads + 1;
        last = $realtime;
    end
    // the transceiver: its clock goes bad with the reset, comes back, then it says ready
    always @(posedge rst) begin bad = 1; ready <= 0; @(negedge rst); #2000 bad = 0; #1000 @(posedge clk) ready <= 1; end

    integer fails = 0, i, r0;
    task chk(input ok, input [8*70-1:0] what); begin if (!ok) begin fails = fails + 1; $display("FAIL %0s", what); end else $display("ok   %0s", what); end endtask
    initial begin
        #500 chk(!allow && !rst, "after configuration: shut, no reset by itself");
        bad = 0; #500 @(posedge clk) ready <= 1; #1000 chk(allow && en, "open when ready");
        for (i = 0; i < 200; i = i + 1) begin
            @(posedge clk) req <= 1; repeat ((i % 3 == 0) ? 1 : (i % 3 == 1) ? 40 : 400) @(posedge clk); req <= 0;   // short, middling, long requests
            wait (rst == 0); wait (!ready); r0 = reads; wait (allow); #300;
            if (!en || reads == r0) begin fails = fails + 1; $display("FAIL not open again after reset %0d", i); end
        end
        chk(hurt == 0, "200 resets, 1 to 400 clocks long: no bad edge while the enable was on");
        chk(hurt_open > 1000, "the same edges would have hit a memory that is always on");
        $display("     bad edges %0d, with the enable on %0d", hurt_open, hurt);
        @(posedge clk) ready <= 0; #60 chk(!allow && !en, "shut within 60 ns when the lane is no longer ready");
        if (fails == 0) $display("ALL TESTS PASSED"); else $display("%0d FAILURES", fails);
        $finish;
    end
endmodule
`default_nettype wire
