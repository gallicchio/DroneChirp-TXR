// mem_gate.v - keep the pattern memories shut while a transceiver reset disturbs their read clocks.
//
// A block RAM's contents can be damaged by a READ: if the clock misbehaves (a short pulse, an address that changes at the
// edge) while the port's enable is high, words are changed for good.  A reset of the transmitters also resets the PLL that
// both directions share, and disturbs the clocks of all these memories.  Seen on a Brain-1 on 2026-12-25: some resets left
// single words of a pattern wrong until the pattern was written again.  Where the copies could be told apart it was always
// the one the checker compares with, read on the recovered clock, which has no MMCM; with that clock stopped until the
// PLL had locked there was no damage (bringup/brain1_bare/RESULTS.md section 2).
//
// So a reset that software asks for goes: enable off, 32 clocks, reset (at least 64 clocks); and the enable comes back
// WAIT clocks after the lane reports that it is ready again.  A clock that is lost without a word (the pod switched off)
// can still do damage (measured: 8 times in 832, once with this gate on).  Compare or write the patterns again after that.
`default_nettype none
module mem_gate #(
    parameter WAIT = 1024
) (
    input  wire clk,
    input  wire req,            // software's reset request, clk domain
    input  wire ready,          // clk domain: this side's reset is done, its clock is locked
    output reg  rst   = 1'b0,   // to the transceiver core
    output reg  allow = 1'b0    // the memories' enable, to be synchronized into each read clock
);
    reg        want = 1'b0;
    reg [6:0]  n = 7'd0;
    reg [$clog2(WAIT+1)-1:0] w = 0;
    always @(posedge clk) begin
        if (req) want <= 1'b1;
        else if (n == 7'd95) want <= 1'b0;
        if (!want) n <= 7'd0; else if (n != 7'd95) n <= n + 1'b1;
        rst <= want && (n >= 7'd32);
        if (req || want || rst || !ready) begin w <= 0; allow <= 1'b0; end
        else if (w != WAIT) w <= w + 1'b1;
        else allow <= 1'b1;
    end
endmodule
`default_nettype wire
