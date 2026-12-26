// pps_tagger.v - time tags for the GPSDO's 1PPS, in the P2C_CLK domain.
//
// Input: eight samples of the PPS line per P2C_CLK cycle, samp[0] first in
// time (from the 8x ISERDES in pps_frontend.v; without it all eight are the
// same flip-flop sample). A cycle counter runs free from configuration.
//
// An edge is taken in cycle n when the last sample of cycle n-1 was low, some
// sample of cycle n is high and every sample of cycle n+1 is high (so a glitch
// shorter than about one cycle is ignored). Its tag is 8 x n + i, where i is
// the first high sample of cycle n: eighths of a cycle, 1.07 ns at
// 117.1875 MHz. After an edge, nothing is taken for HOLDOFF cycles.
//
// edge_tog toggles in the clock cycle the edge is taken, two cycles after
// cycle n; pat_player.v synchronises it into each transmit clock and records
// where the pattern is.
//
// `frame` is high for the first 188 cycles of every FRAME = 375, counted with `now`: two patterns' length (187.5 cycles each).
// start_meter.v times each lane's pattern starts against it, and a restart waits for its beginning (dctx_top.v).
`default_nettype none
module pps_tagger #(
    parameter HOLDOFF = 117187,          // cycles (1 ms at 117.1875 MHz)
    parameter FRAME   = 375              // cycles in two patterns
) (
    input  wire        clk,
    input  wire [7:0]  samp,
    input  wire        falling,          // take falling edges instead (quasi-static)
    input  wire        clear,            // pulse: zero seq and delta
    output reg  [31:0] seq = 32'd0,      // edges taken since clear
    output reg  [63:0] tag = 64'd0,      // last edge: {cycle[60:0], eighth[2:0]}
    output reg  [31:0] delta = 32'd0,    // tag difference between the last two edges (0 until two)
    output reg  [60:0] now = 61'd0,      // free-running cycle counter
    output reg         level = 1'b0,     // the line now (last sample)
    output reg         edge_tog = 1'b0,
    output reg  [8:0]  frame_n = 9'd0,   // now modulo FRAME
    output reg         frame = 1'b0
);
    reg  [7:0]  x0 = 8'd0, x1 = 8'd0, xp = 8'd0;     // cycles n+1, n, n-1
    reg  [60:0] c0 = 61'd0, c1 = 61'd0;              // their cycle numbers (x0, x1)
    reg  [31:0] hold = 32'd0;

    function [2:0] first_high;
        input [7:0] v;
        integer k;
        begin
            first_high = 3'd0;
            for (k = 7; k >= 0; k = k - 1) if (v[k]) first_high = k;
        end
    endfunction

    wire        cand   = !xp[7] && (x1 != 8'd0) && (x0 == 8'hFF);
    wire [63:0] tag_n  = {c1, first_high(x1)};
    wire        accept = cand && (hold == 32'd0);

    always @(posedge clk) begin
        now   <= now + 1'b1;
        frame_n <= (frame_n == FRAME - 1) ? 9'd0 : frame_n + 1'b1;
        frame   <= (frame_n < (FRAME + 1) / 2);
        x0    <= falling ? ~samp : samp;
        c0    <= now;
        x1    <= x0;  c1 <= c0;
        xp    <= x1;
        level <= x0[7] ^ falling;

        if (hold != 32'd0) hold <= hold - 1'b1;
        if (accept) begin
            tag      <= tag_n;
            delta    <= (seq == 32'd0) ? 32'd0 : tag_n[31:0] - tag[31:0];
            seq      <= seq + 1'b1;
            hold     <= HOLDOFF;
            edge_tog <= ~edge_tog;
        end
        if (clear) begin
            seq   <= 32'd0;
            delta <= 32'd0;
        end
    end
endmodule
`default_nettype wire
