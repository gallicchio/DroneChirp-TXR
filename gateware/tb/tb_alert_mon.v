// tb_alert_mon.v - ALERT_N's flag and count: nothing after configuration, one a pulse, the flag's clear.
`timescale 1ns/1ps
`default_nettype none
module tb_alert_mon;
    reg clk = 0, pin = 1, clear = 0;
    always #4 clk = ~clk;
    wire level, sticky; wire [15:0] count;
    alert_mon dut (.clk(clk), .alert_n(pin), .clear(clear), .level(level), .sticky(sticky), .count(count));
    integer fails = 0, i;
    task chk(input [8*60-1:0] what, input lv, input st, input [15:0] n); begin
        if (level !== lv || sticky !== st || count !== n) begin fails = fails + 1; $display("FAIL"); end
        $display("%0s: level %b, flag %b, count %0d (want %b %b %0d)", what, level, sticky, count, lv, st, n); end endtask
    task clr; begin @(posedge clk) clear <= 1; @(posedge clk) clear <= 0; repeat (3) @(posedge clk); end endtask
    initial begin
        for (i = 0; i < 10; i = i + 1) begin
            @(negedge clk); if (level !== 1'b1 || sticky !== 1'b0 || count !== 16'd0) begin fails = fails + 1; $display("FAIL in clock %0d after configuration", i); end end
        chk("ten clocks after configuration, line high", 1, 0, 0);
        #3 pin = 0; #50 chk("line low", 0, 1, 1);
        clr; chk("cleared while still low", 0, 1, 1);
        #3 pin = 1; #50 chk("line high again, flag kept", 1, 1, 1);
        clr; chk("cleared", 1, 0, 1);
        for (i = 0; i < 5; i = i + 1) begin #21 pin = 0; #40 pin = 1; #40; end
        chk("five pulses", 1, 1, 6);
        force dut.count = 16'hFFFE; #8 release dut.count;
        for (i = 0; i < 4; i = i + 1) begin #21 pin = 0; #40 pin = 1; #40; end
        chk("the count stops at 65535", 1, 1, 16'hFFFF);
        if (fails == 0) $display("ALL TESTS PASSED"); else $display("%0d FAILURES", fails);
        $finish;
    end
endmodule
`default_nettype wire
