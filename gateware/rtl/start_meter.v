// start_meter.v - where each lane's pattern starts in the PPS tagger's frame, measured without a pad and without TRIG OUT.
//
// The lanes' word clocks come back from a transmitter reset in one of five places, 4 bits apart, against P2C_CLK
// (bringup/brain1_bare/RESULTS.md).  Two patterns are 375 cycles of P2C_CLK, so `frame` (pps_tagger.v), high for the first
// half of every 375 cycles, and a level that changes at each start of a pattern stand still against each other.  FCLK0
// samples them as data and counts its own cycles from the frame's rise to each change of each level.  FCLK0 is another
// oscillator, so its samples drift through the 8 ns between two of them, and the mean over many frames is much finer than
// that.  It has a sign, and no border at which a reading could fall on either side.
//
//   k            FCLK0 cycles since the frame's last rise
//   sum_r, sum_f the k of every rising, of every falling change, added up (modulo 2^32); the two lie half a frame apart, so
//                software takes the one that is far from the frame's own edge
//   edges        changes of the level, either way: two a frame, or the lane's clock does not run
//   frames, t    frames, and FCLK0 cycles, since configuration
// `latch` copies all of them at the frame's next rise.  Two copies and their differences are one measurement, of any length.
// Its error is about a quarter of a sample over the number of samples that FCLK0 slipped against the frame meanwhile
// (t less a whole number of samples a frame): software waits until that is enough (sw/dctx.py, read_starts).  It is more when the
// slip in one frame is a simple fraction of a sample, for then the samples fall on a few places only: 8 ns times that fraction at the
// worst, 3.2 ps for each ppm that the two oscillators are apart, and less with any jitter.
`default_nettype none
module start_meter #(
    parameter N = 4
) (
    input  wire            clk,          // FCLK0
    input  wire            frame,        // pps_tagger.v, P2C_CLK's domain
    input  wire [N-1:0]    mark,         // each in its own clock: changes at each start
    input  wire            latch,        // clk, a pulse
    output reg             busy = 1'b0,  // no rise of the frame since `latch`
    output reg  [31:0]     frames = 32'd0,
    output reg  [31:0]     t = 32'd0,
    output reg  [32*N-1:0] sum_r = {(32*N){1'b0}},
    output reg  [32*N-1:0] sum_f = {(32*N){1'b0}},
    output reg  [32*N-1:0] edges = {(32*N){1'b0}}
);
    wire         frame_s;
    wire [N-1:0] mark_s;
    cdc_sync #(.W(N + 1)) u_in (.clk(clk), .d({frame, mark}), .q({frame_s, mark_s}));
    reg          frame_d = 1'b0;
    reg  [N-1:0] mark_d = {N{1'b0}};
    reg  [9:0]   k = 10'd0;
    reg  [31:0]  nf = 32'd0, now = 32'd0;
    reg  [32*N-1:0] sr = {(32*N){1'b0}}, sf = {(32*N){1'b0}}, ed = {(32*N){1'b0}};
    wire         rise = frame_s & ~frame_d;
    integer      i;
    always @(posedge clk) begin
        frame_d <= frame_s;
        mark_d  <= mark_s;
        now     <= now + 1'b1;
        k       <= rise ? 10'd1 : (&k) ? k : k + 1'b1;
        for (i = 0; i < N; i = i + 1) if (mark_s[i] ^ mark_d[i]) begin
            ed[32*i +: 32] <= ed[32*i +: 32] + 1'b1;
            if (mark_s[i]) sr[32*i +: 32] <= sr[32*i +: 32] + k;
            else           sf[32*i +: 32] <= sf[32*i +: 32] + k;
        end
        if (rise) begin
            nf <= nf + 1'b1;
            if (busy) begin
                busy <= 1'b0;
                frames <= nf;  t <= now;  sum_r <= sr;  sum_f <= sf;  edges <= ed;
            end
        end
        if (latch) busy <= 1'b1;
    end
endmodule
`default_nettype wire
