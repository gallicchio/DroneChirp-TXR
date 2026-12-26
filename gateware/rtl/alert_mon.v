// alert_mon.v - ALERT_N (S2) from the pod: its level, a flag that stays until it is cleared, and a count of falling edges.
//
// The line goes through the synchronizer inverted.  cdc_sync starts at 0, so in this sense the first two clocks after
// configuration read "no alert".  Before 2026-12-25 the line itself went through it: those two clocks read as an alert, and
// the flag was set and the count 1 after every load (seen in simulation and on a Brain-1).
`default_nettype none
module alert_mon (
    input  wire        clk,
    input  wire        alert_n,        // the pin, open drain on the pod
    input  wire        clear,          // one clock: the flag, not the count
    output wire        level,          // synchronized: 1 = no alert
    output reg         sticky = 1'b0,  // seen low since the last clear
    output reg  [15:0] count  = 16'd0  // falling edges since configuration, stops at 65535
);
    wire low;
    reg  low_d = 1'b0;
    cdc_sync u_s (.clk(clk), .d(~alert_n), .q(low));
    assign level = ~low;
    always @(posedge clk) begin
        low_d <= low;
        if (low && !low_d && count != 16'hFFFF) count <= count + 1'b1;
        if (clear) sticky <= 1'b0;
        if (low)   sticky <= 1'b1;     // an alert that is still there outlives the clear
    end
endmodule
`default_nettype wire
