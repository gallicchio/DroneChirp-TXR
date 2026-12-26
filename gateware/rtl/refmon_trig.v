// refmon_trig.v - the reference counted (S8, REF_MON) and TRIG OUT (S12): DroneChirp-TXR docs/TELEMETRY.md items 1
// and 8 (round seven), written for the pod by the DroneChirp-ECP5 gateware agent.
//
// REF_MON: the GPSDO's reference at VIO through the pod's SN65LVDS2 (U105) on S8 (N4, not clock-capable; RC2.1's
// S4, P2, was not either): 125 MHz in flight (the LBE-1421 since 2026-12-01; up to 200 MHz), 10 MHz in a lab.  FCLK0
// is 125 MHz too, so it can no longer be sampled as data.  It clocks its own counter instead (`ref_clk`: S8 through a BUFG, CLOCK_DEDICATED_ROUTE FALSE,
// constraints/dctx_pins.xdc), a 32-bit Gray count that FCLK0 samples through two flip-flops and turns back into
// binary: one bit changes per edge, so a sample is the count or one before it.  With no REF_MON the clock stops, the
// count stands still and `present` falls after a gate.  Its rising edges are counted:
//   gate_count  edges in the last 2^GATE_LOG2 FCLK0 cycles (the FREQ_* gate): Hz = count x FCLK_HZ / 2^GATE_LOG2
//   pps_count   edges between the last two PPS edges (the GPSDO's PPS, the tagger's edge toggle): Hz against GPS
//   pps_total   the running count at the last PPS edge: differences over n seconds give 100 / n ppb
//   present     gate_count > PRESENT_MIN
// The PPS toggle crosses from pclk by a two-flop synchroniser: +-1 FCLK0 cycle (8 ns) of jitter on each PPS gate.
//
// TRIG OUT on S12 (M4; RC2.1: S5, R4), from lane 0's transmit clock (the pattern's own clock, so its edge is fixed
// against the words):
//   ctrl[2:0] source: 0 the level ctrl[4]; 1 lane 0's pattern start (the word with index 0, every 300 words);
//                     2 the GPSDO PPS (the tagger's edge, synchronised: +-1 word, 5.3 ns); 3 the eye-search level
//                     ctrl[6] (sw/eye_search.py holds it high while it counts at each step);
//                     4 the PPS tagger's frame, high for 188 of every 375 cycles of P2C_CLK (two patterns), straight from
//                     that clock.  sw/dctx.py turns the patterns so that they stand still against the frame, and lane 0's
//                     word 0 (source 1) then moves against the pattern from one transmitter reset to the next: use 4 to
//                     compare one start with another
//   ctrl[5] invert; ctrl[31:16] pulse width in transmit words (0 = 1)
`default_nettype none
module refmon_trig #(
    parameter GATE_LOG2   = 26,
    parameter PRESENT_MIN = 1000
) (
    input  wire        clk,            // FCLK0
    input  wire        ref_clk,        // S8 (S_REF_MON) as a clock (its own BUFG)
    input  wire        pps_tog,        // the tagger's edge toggle (pclk)
    output reg  [31:0] gate_count = 32'd0,
    output reg  [31:0] pps_count = 32'd0,
    output reg  [31:0] pps_total = 32'd0,
    output wire        present,
    input  wire        tx_clk,         // lane 0's TXUSRCLK2
    input  wire        tx_start,       // tx_clk: lane 0's word index is 0
    input  wire [31:0] ctrl,           // clk domain register (quasi-static)
    input  wire        frame,          // the tagger's frame (pclk)
    output wire        trig            // S12 (S_TRIG)
);
    // ---- REF_MON: a Gray count in its own clock, sampled in clk
    reg [31:0] rbin = 32'd0;
    (* ASYNC_REG = "FALSE" *) reg [31:0] rgray = 32'd0;
    always @(posedge ref_clk) begin
        rbin  <= rbin + 1'b1;
        rgray <= (rbin + 1'b1) ^ ((rbin + 1'b1) >> 1);
    end
    (* ASYNC_REG = "TRUE" *) reg [31:0] g1 = 32'd0, g2 = 32'd0;
    reg [31:0] cnt = 32'd0;
    integer    b;
    reg [31:0] bin;
    always @(*) begin
        bin[31] = g2[31];
        for (b = 30; b >= 0; b = b - 1)
            bin[b] = bin[b + 1] ^ g2[b];
    end
    reg [GATE_LOG2-1:0] gate = {GATE_LOG2{1'b0}};
    reg [31:0] at_gate = 32'd0;
    wire       pps_s;
    cdc_sync u_pps (.clk(clk), .d(pps_tog), .q(pps_s));
    reg        pps_d = 1'b0;
    always @(posedge clk) begin
        g1    <= rgray;
        g2    <= g1;
        cnt   <= bin;
        gate  <= gate + 1'b1;
        if (&gate) begin
            gate_count <= cnt - at_gate;
            at_gate    <= cnt;
        end
        pps_d <= pps_s;
        if (pps_s ^ pps_d) begin
            pps_count <= cnt - pps_total;
            pps_total <= cnt;
        end
    end
    assign present = gate_count > PRESENT_MIN;

    // ---- TRIG OUT, in tx_clk
    wire [2:0]  src;
    wire        lvl, inv, es;
    wire [15:0] width;
    cdc_sync #(.W(22)) u_ctl (.clk(tx_clk), .d({ctrl[31:16], ctrl[6:4], ctrl[2:0]}), .q({width, es, inv, lvl, src}));
    wire       pps_t;
    cdc_sync u_ppst (.clk(tx_clk), .d(pps_tog), .q(pps_t));
    reg        pps_td = 1'b0;
    reg [15:0] left = 16'd0;
    reg        pulse = 1'b0, level = 1'b0, trig_t = 1'b0, by_frame = 1'b0;
    assign trig = by_frame ? frame ^ inv : trig_t;
    always @(posedge tx_clk) begin
        pps_td <= pps_t;
        case (src)
            3'd1: pulse <= tx_start;
            3'd2: pulse <= pps_t ^ pps_td;
            default: pulse <= 1'b0;
        endcase
        if (pulse)            left <= (width == 16'd0) ? 16'd1 : width;
        else if (left != 0)   left <= left - 1'b1;
        case (src)
            3'd0: level <= lvl;
            3'd3: level <= es;
            default: level <= (left != 0);
        endcase
        trig_t   <= level ^ inv;
        by_frame <= (src == 3'd4);
    end
endmodule
`default_nettype wire
