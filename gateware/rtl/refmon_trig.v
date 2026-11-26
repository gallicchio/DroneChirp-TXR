// refmon_trig.v - the reference counted (S4, REF_MON) and TRIG OUT (S5): DroneChirp-TXR docs/TELEMETRY.md items 1
// and 8 (round seven), written for the pod by the DroneChirp-ECP5 gateware agent.
//
// REF_MON: the GPSDO's 10 MHz, squared on the pod (LTC6957-1 OUT2 through an SN65LVDS2 at VIO), on S4 (P2, not
// clock-capable).  It is sampled as data in FCLK0 (125 MHz: 12.5 samples a period), so it needs no clock routing
// and is counted even with the pod's clocks off.  Its rising edges are counted:
//   gate_count  edges in the last 2^GATE_LOG2 FCLK0 cycles (the FREQ_* gate): Hz = count x FCLK_HZ / 2^GATE_LOG2
//   pps_count   edges between the last two PPS edges (the GPSDO's PPS, the tagger's edge toggle): Hz against GPS
//   pps_total   the running count at the last PPS edge: differences over n seconds give 100 / n ppb
//   present     gate_count > PRESENT_MIN
// The PPS toggle crosses from pclk by a two-flop synchroniser: +-1 FCLK0 cycle (8 ns) of jitter on each PPS gate.
//
// TRIG OUT on S5, from lane 0's transmit clock (the pattern's own clock, so its edge is fixed against the words):
//   ctrl[2:0] source: 0 the level ctrl[4]; 1 lane 0's pattern start (the word with index 0, every 300 words);
//                     2 the GPSDO PPS (the tagger's edge, synchronised: +-1 word, 5.3 ns); 3 the eye-search level
//                     ctrl[6] (sw/eye_search.py holds it high while it counts at each step)
//   ctrl[5] invert; ctrl[31:16] pulse width in transmit words (0 = 1)
`default_nettype none
module refmon_trig #(
    parameter GATE_LOG2   = 26,
    parameter PRESENT_MIN = 1000
) (
    input  wire        clk,            // FCLK0
    input  wire        ref_mon,        // S4, asynchronous
    input  wire        pps_tog,        // the tagger's edge toggle (pclk)
    output reg  [31:0] gate_count = 32'd0,
    output reg  [31:0] pps_count = 32'd0,
    output reg  [31:0] pps_total = 32'd0,
    output wire        present,
    input  wire        tx_clk,         // lane 0's TXUSRCLK2
    input  wire        tx_start,       // tx_clk: lane 0's word index is 0
    input  wire [31:0] ctrl,           // clk domain register (quasi-static)
    output reg         trig = 1'b0     // S5
);
    // ---- REF_MON, in clk
    wire       rm_s;
    cdc_sync u_rm (.clk(clk), .d(ref_mon), .q(rm_s));
    reg        rm_d = 1'b0;
    reg [31:0] cnt = 32'd0;
    reg [GATE_LOG2-1:0] gate = {GATE_LOG2{1'b0}};
    reg [31:0] at_gate = 32'd0;
    wire       pps_s;
    cdc_sync u_pps (.clk(clk), .d(pps_tog), .q(pps_s));
    reg        pps_d = 1'b0;
    always @(posedge clk) begin
        rm_d  <= rm_s;
        if (rm_s && !rm_d) cnt <= cnt + 1'b1;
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
    reg        pulse = 1'b0, level = 1'b0;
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
        trig <= level ^ inv;
    end
endmodule
`default_nettype wire
