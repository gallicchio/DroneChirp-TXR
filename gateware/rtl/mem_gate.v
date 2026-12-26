// mem_gate.v - keep the pattern memories shut while a transceiver reset, or a reference that goes away, disturbs their read clocks.
//
// A block RAM's contents can be damaged by a READ: if the clock misbehaves (a short pulse, an address that changes at the
// edge) while the port's enable is high, words are changed for good.  A reset of the transmitters also resets the PLL that
// both directions share, and disturbs the clocks of all these memories.  Seen on a Brain-1 on 2026-12-25: some resets left
// single words of a pattern wrong until the pattern was written again.  Where the copies could be told apart it was always
// the one the checker compares with, read on the recovered clock, which has no MMCM; with that clock stopped until the
// PLL had locked there was no damage (bringup/brain1_bare/RESULTS.md section 2).
//
// mem_gates, used once in dctx_top.v, holds one mem_gate for the transmit side and one for the receive side:
//
// - A reset that software asks for goes: enables off, 32 clocks, reset (at least 64 clocks); and an enable comes back WAIT clocks
//   after its side is ready again.  A reset of the transmitters shuts BOTH sides beforehand, and the receive side opens only
//   after the transmit side has.  A reset of the receivers shuts only theirs: it leaves the PLL alone.
// - A loss that nobody asked for shuts both sides: "reference lost" sets `lost_ref`; a transmit clock whose lock falls (either lane's
//   MMCM, or the PLL) sets `lost_tx`.  A reference that goes away usually sets both, so `lost_tx` alone means that the reference
//   was there, or was gone too briefly to be reported.  They stay shut, whatever the clocks do next, until a transmitter reset
//   has followed (`stale` low) and software has written `clear`, which it does after it has compared the copies.  This shuts the
//   memories AFTER the clocks went wrong: what they did until then is not undone and not known, so a mark means "compare", never
//   "nothing happened".  A loss that shows in neither sign is not seen.
// - `mute` rises with either mark and holds TX_EN low (dctx_top.v).  Software's second word, `let_out`, takes it away, and only
//   when both marks are gone.  It is not the marks themselves because the memories must be open again before software can see
//   whether the pattern leaves at its place: until it has seen that, nothing of it should be on the air.
// - Both signs count from WAIT clocks after a transmitter reset has finished: during the reset, and before the first clock
//   ever, both sides are shut anyway.  Another loss before software's `clear` makes `stale` again.
`default_nettype none
module mem_gate #(
    parameter WAIT = 1024
) (
    input  wire clk,
    input  wire req,            // software's reset request, clk domain
    input  wire ready,          // clk domain: this side's reset is done, its clock is locked
    input  wire shut,           // clk domain: another reason to be shut, and to wait again afterwards
    input  wire hold,           // clk domain: ... and one that does not start the wait again
    output reg  rst   = 1'b0,   // to the transceiver core
    output wire busy,           // a reset is asked for or under way
    output wire settled,        // WAIT clocks ready and not shut
    output reg  allow = 1'b0,   // the memories' enable, to be synchronized into each read clock (mem_enable below)
    output reg  force_off = 1'b1    // ... and from 24 clocks later on, without waiting for that clock
);
    localparam CW = $clog2(WAIT+1);
    reg        want = 1'b0;
    reg [6:0]  n = 7'd0;
    reg [CW-1:0] w = 0;
    reg [4:0]  s = 5'd24;
    assign busy = req | want | rst;
    assign settled = (w == WAIT);
    always @(posedge clk) begin
        if (req) want <= 1'b1;
        else if (n == 7'd95) want <= 1'b0;
        if (!want) n <= 7'd0; else if (n != 7'd95) n <= n + 1'b1;
        rst <= want && (n >= 7'd32);
        if (busy || shut || !ready) begin w <= 0; allow <= 1'b0; end
        else begin
            if (!settled) w <= w + 1'b1;
            allow <= settled && !hold;
        end
        // a read clock that stands still never sees `allow` fall, and its first edges would read with the enable still on.  So the
        // synchronizers are cleared as well, once any clock above 12 MHz has done it by itself, and before the reset goes out
        if (allow) s <= 5'd0; else if (s != 5'd24) s <= s + 1'b1;
        force_off <= !allow && (s == 5'd24) && (w < WAIT/2);
    end
endmodule

// `allow` in a read clock's domain.  force_off comes when q is already 0, or when the clock stands still (or crawls)
module mem_enable (
    input  wire clk,
    input  wire allow,
    input  wire force_off,
    output wire q
);
    (* ASYNC_REG = "TRUE" *) reg s1 = 1'b0;
    (* ASYNC_REG = "TRUE" *) reg s2 = 1'b0;
    always @(posedge clk or posedge force_off)
        if (force_off) begin s1 <= 1'b0; s2 <= 1'b0; end
        else           begin s1 <= allow; s2 <= s1; end
    assign q = s2;
endmodule

module mem_gates #(
    parameter WAIT = 1024
) (
    input  wire       clk,
    input  wire [1:0] req,              // software's reset requests: [0] the transmitters (and the PLL), [1] the receivers
    input  wire       tx_ready,         // clk domain
    input  wire       rx_ready,
    input  wire       ref_lost,         // clk domain: the transceivers' PLL misses its reference
    input  wire       clear,            // software has compared the copies: forget both marks
    input  wire       let_out,          // software has seen the patterns at their place: forget `mute`
    input  wire       always_on,        // 0.  The bench build can hold the memories open, as they were before this file
    output wire [1:0] rst,              // to the transceiver core, in the order of req
    output reg        lost_ref = 1'b0,  // the reference went away; the memories are shut
    output reg        lost_tx  = 1'b0,  // a transmit clock lost its lock; the memories are shut
    output reg        stale = 1'b0,     // ... and no transmitter reset has followed yet
    output reg        mute  = 1'b0,     // either was lost, and software has not said `let_out` since
    input  wire [1:0] tx_clk,           // the read clocks of the copies that are sent ...
    input  wire [1:0] rx_clk,           // ... and of those the checkers compare with
    output wire [1:0] tx_ren,           // each in its own clock's domain
    output wire [1:0] rx_ren
);
    wire tx_allow, rx_allow, tx_busy, rx_busy, tx_off, rx_off, tx_settled;
    reg  up = 1'b0;                     // the transmit side has been well since its last reset
    wire lost = lost_ref | lost_tx;
    wire watch = up & !tx_busy;
    mem_gate #(.WAIT(WAIT)) u_tx (.clk(clk), .req(req[0]), .ready(tx_ready), .shut(ref_lost), .hold(lost),
        .rst(rst[0]), .busy(tx_busy), .settled(tx_settled), .allow(tx_allow), .force_off(tx_off));
    mem_gate #(.WAIT(WAIT)) u_rx (.clk(clk), .req(req[1]), .ready(rx_ready), .shut(ref_lost | lost | tx_busy | !tx_allow), .hold(1'b0),
        .rst(rst[1]), .busy(rx_busy), .settled(), .allow(rx_allow), .force_off(rx_off));
    always @(posedge clk) begin
        if (tx_busy) up <= 1'b0; else if (tx_settled) up <= 1'b1;
        if (rst[0]) stale <= 1'b0;
        if (clear && !stale && up) begin lost_ref <= 1'b0; lost_tx <= 1'b0; end
        if (let_out && !lost && up) mute <= 1'b0;
        if (watch && ref_lost)  begin lost_ref <= 1'b1; stale <= 1'b1; mute <= 1'b1; end
        if (watch && !tx_ready) begin lost_tx  <= 1'b1; stale <= 1'b1; mute <= 1'b1; end
    end

    (* DONT_TOUCH = "TRUE" *) reg tx_on = 1'b0, rx_on = 1'b0, tx_clr = 1'b1, rx_clr = 1'b1;     // registers, so that no clear has a short pulse
    always @(posedge clk) begin
        tx_on  <= tx_allow | always_on;   rx_on  <= rx_allow | always_on;
        tx_clr <= tx_off & ~always_on;    rx_clr <= rx_off & ~always_on;
    end
    genvar g;
    generate for (g = 0; g < 2; g = g + 1) begin : l
        mem_enable u_txen (.clk(tx_clk[g]), .allow(tx_on), .force_off(tx_clr), .q(tx_ren[g]));
        mem_enable u_rxen (.clk(rx_clk[g]), .allow(rx_on), .force_off(rx_clr), .q(rx_ren[g]));
    end endgenerate
endmodule
`default_nettype wire
