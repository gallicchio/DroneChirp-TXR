// lb_checker.v - checks one lane's loopback against the pattern it transmits.
//
// The pod retimes the lane's bits in a flip-flop and returns them to the
// same lane's receiver. What arrives is the transmitted 6000-bit pattern,
// repeated, but starting anywhere: any rotation of the 6000 bits, and the
// receiver's 20-bit word boundary falls wherever its deserializer happened to
// start. The pattern is not a PRBS, so nothing can be predicted from the
// bits alone; the checker has to find where in the pattern the stream is.
//
//   HOLD     wait (receiver settling, a new pattern filling the loop)
//   CAPTURE  take 3 consecutive received words: a 60-bit window C
//   SEARCH   read the reference pattern once round (NW+3 words) and compare
//            C with all NW x 20 = 6000 rotations: for each reference word w
//            the 20 windows starting at bits 20w+0 .. 20w+19 are compared in
//            parallel, so a pass takes NW+8 clocks (1.6 us at 187.5 MHz).
//            The first matching rotation is kept, and the number of word
//            positions that matched is reported (a pattern with period 3000
//            matches twice, which is harmless). No match: try once more
//            against the inverted window (a polarity swap in the loop), then
//            capture a fresh window.
//   ALIGN    turn the match into a running reference pointer
//   VERIFY   compare VERIFY_WORDS words; more than VERIFY_MAX_ERR bit errors
//            means a false or premature match (CDR still settling, noise):
//            capture again
//   LOCKED   compare every word and count. A block of BLOCK_WORDS words with
//            more than LOSS_ERR bit errors (a quarter of the bits: the stream
//            has slipped) drops back to HOLD and searches again.
//
// Lock takes about HOLD_LONG + 2 x 310 + VERIFY_WORDS clocks: ~14 us.
//
// Alignment reported: the pattern bit carried by RXDATA[0] of the words
// received when this lane's free-running receive word counter (mod NW) is 0.
// It is 20 x (word offset) + (bit rotation), 0..20*NW-1. It does not change
// while the loop is undisturbed, and it moves by one when the flip-flop
// starts sampling the neighbouring bit (crossing an eye edge).
//
// `mark` changes when that counter becomes 0: with the alignment it says when the pattern's bit 0 arrived (start_meter.v).
//
// Reference memory: the caller supplies the pattern/bank address bits; this
// module drives the word index and expects the word two clocks later.
`default_nettype none
module lb_checker #(
    parameter W              = 20,
    parameter NW             = 300,
    parameter IW             = 9,
    parameter HOLD_LONG      = 1024,
    parameter HOLD_SHORT     = 16,
    parameter VERIFY_WORDS   = 1024,
    parameter VERIFY_MAX_ERR = 16,
    parameter BLOCK_WORDS    = 1024,
    parameter LOSS_ERR       = 5120
) (
    input  wire          clk,           // recovered receive clock (RXUSRCLK2)
    input  wire          rx_ready,      // receiver out of reset (synchronised to clk)
    input  wire          enable,        // (synchronised to clk)
    input  wire          relock,        // pulse: search again (not counted as a loss)
    input  wire          clear,         // pulse: clear the counters
    input  wire [W-1:0]  rxdata,
    output wire [IW-1:0] ref_addr,
    input  wire [W-1:0]  ref_data,

    output reg  [2:0]    st_state = 3'd0,
    output wire          st_locked,
    output reg           st_inv = 1'b0,
    output reg           st_unlocked = 1'b1,   // not locked at some time since the last clear
    output reg  [12:0]   st_align = 13'd0,
    output reg  [7:0]    st_matches = 8'd0,
    output wire [31:0]   st_err_bits,
    output reg  [47:0]   st_words = 48'd0,
    output reg  [31:0]   st_err_words = 32'd0,
    output reg  [15:0]   st_losses = 16'd0,
    output reg  [15:0]   st_attempts = 16'd0,
    output reg  [W-1:0]  st_rx_live = {W{1'b0}},
    output reg           mark = 1'b0
);
    localparam [2:0] S_IDLE = 3'd0, S_HOLD = 3'd1, S_CAPT = 3'd2, S_SEARCH = 3'd3,
                     S_ALIGN = 3'd4, S_VERIFY = 3'd5, S_LOCKED = 3'd6;
    localparam CW = 3 * W;                  // window: 60 bits

    reg  [2:0]    state = S_IDLE;
    assign st_locked = (state == S_LOCKED);

    // ------------------------------------------------------------ input
    reg  [W-1:0]  rx_raw = {W{1'b0}};
    reg  [IW-1:0] rq = {IW{1'b0}};          // free-running receive word counter mod NW
    always @(posedge clk) begin
        rx_raw     <= rxdata;
        st_rx_live <= rx_raw;
        rq         <= (rq == NW - 1) ? {IW{1'b0}} : rq + 1'b1;
        if (rq == NW - 1) mark <= ~mark;
    end

    // ------------------------------------------------------------ helpers
    function [IW:0] mod_nw;                 // x mod NW for x < 3*NW
        input [IW+1:0] x;
        begin
            if (x >= 2 * NW)  mod_nw = x - 2 * NW;
            else if (x >= NW) mod_nw = x - NW;
            else              mod_nw = x;
        end
    endfunction
    function [4:0] first_set;               // lowest set bit of a 20-bit vector
        input [19:0] v;
        integer k;
        begin
            first_set = 5'd0;
            for (k = 19; k >= 0; k = k - 1) if (v[k]) first_set = k;
        end
    endfunction
    function [3:0] pop8;
        input [7:0] v;
        integer k;
        begin
            pop8 = 4'd0;
            for (k = 0; k < 8; k = k + 1) pop8 = pop8 + {3'd0, v[k]};
        end
    endfunction

    // ------------------------------------------------------------ control state
    reg  [10:0]   hold = 11'd0;
    reg  [1:0]    capt_n = 2'd0;
    reg  [CW-1:0] cw = {CW{1'b0}};          // the window (inverted for the second pass)
    reg  [IW-1:0] q0 = {IW{1'b0}};          // rq when the window's first word arrived
    reg  [IW-1:0] ec = {IW{1'b0}};          // words since that word, mod NW
    reg           inv_try = 1'b0;
    reg  [IW+1:0] sa = {(IW+2){1'b0}};      // search read counter 0..NW+2
    reg           found = 1'b0;
    reg  [IW-1:0] f_w = {IW{1'b0}};
    reg  [4:0]    f_b = 5'd0;
    reg  [IW-1:0] ra = {IW{1'b0}};          // tracking read pointer
    reg  [1:0]    fill = 2'd0;

    wire issuing = (state == S_SEARCH) && (sa <= NW + 2);
    wire [IW:0] sa_mod = (sa >= NW) ? sa - NW : sa;
    assign ref_addr = (state == S_SEARCH) ? sa_mod[IW-1:0] : ra;

    // ------------------------------------------------------------ search pipeline
    reg           rv1 = 1'b0, rv2 = 1'b0;   // a search read's data is on ref_data when rv2
    reg  [4*W-1:0] sr = {(4*W){1'b0}};      // {W[t], W[t-1], W[t-2], W[t-3]}
    reg  [IW+1:0] n_in = {(IW+2){1'b0}};
    reg           a_v = 1'b0, b_v = 1'b0, c_v = 1'b0;
    reg  [IW-1:0] a_w = 0, b_w = 0, c_w = 0;
    reg  [20*20-1:0] part = {400{1'b0}};    // 20 rotations x 20 groups of 3 bits
    reg  [19:0]   eq = 20'd0;
    integer b, g;
    wire          last_cmp = c_v && (c_w == NW - 1);
    wire          match_now = c_v && (|eq);
    wire          restart_inv = (state == S_SEARCH) && last_cmp && !found && !match_now && !inv_try;

    always @(posedge clk) begin
        rv1 <= issuing;
        rv2 <= rv1;
        a_v <= 1'b0;
        if (state != S_SEARCH || restart_inv) n_in <= {(IW+2){1'b0}};
        else if (rv2) begin
            sr   <= {ref_data, sr[4*W-1:W]};
            n_in <= n_in + 1'b1;
            a_v  <= (n_in + 1'b1 >= 4);
            a_w  <= n_in + 1'b1 - 4;
        end
        // stage B: 3-bit-pair equalities
        b_v <= a_v; b_w <= a_w;
        for (b = 0; b < 20; b = b + 1)
            for (g = 0; g < 20; g = g + 1)
                part[b*20 + g] <= (sr[b + 3*g +: 3] == cw[3*g +: 3]);
        // stage C: whole-window equality per rotation
        c_v <= b_v; c_w <= b_w;
        for (b = 0; b < 20; b = b + 1) eq[b] <= &part[b*20 +: 20];
    end

    // ------------------------------------------------------------ tracking pipeline
    reg  [W-1:0]  d_prev = {W{1'b0}};
    reg  [W-1:0]  r1 = 0, r2 = 0, r3 = 0, r4 = 0;
    reg  [22:0]   s1 = 23'd0;
    reg  [W-1:0]  e = {W{1'b0}};
    reg  [W-1:0]  x = {W{1'b0}};
    reg  [3:0]    pb0 = 0, pb1 = 0, pb2 = 0;
    reg  [4:0]    ecount = 5'd0;
    reg  [7:0]    tk = 8'd0;                // tokens: a valid comparison is in stage k
    wire [2*W-1:0] pair = {ref_data, d_prev};   // {W[p+1], W[p]} for the word in r2
    wire tracking = (state == S_VERIFY) || (state == S_LOCKED);

    always @(posedge clk) begin
        d_prev <= ref_data;
        r1 <= rx_raw; r2 <= r1; r3 <= r2; r4 <= r3;
        s1 <= pair[4*f_b[4:2] +: 23];                      // shift by 0, 4, 8, 12, 16
        e  <= s1[f_b[1:0] +: W];                           // then by 0..3
        x  <= e ^ r4 ^ {W{st_inv}};
        pb0 <= pop8(x[7:0]);
        pb1 <= pop8(x[15:8]);
        pb2 <= pop8({4'd0, x[19:16]});
        ecount <= pb0 + pb1 + pb2;
        tk <= {tk[6:0], tracking && (fill == 2'd0)};
    end

    // ------------------------------------------------------------ counters
    reg  [39:0]   err_acc = 40'd0;
    assign st_err_bits = (|err_acc[39:32]) ? 32'hFFFFFFFF : err_acc[31:0];
    reg  [10:0]   v_words = 11'd0;          // VERIFY / block word counter
    reg  [15:0]   v_err = 16'd0;            // errors in it (saturating)
    wire [15:0]   v_err_next = (v_err[15:14] != 2'b00) ? v_err : v_err + ecount;
    wire          tok = tk[6];              // aligned with ecount: issue + 7 clocks
    // A block's sum is latched when its last word is counted and judged two
    // clocks later, so the adder and the threshold compares are not in one
    // clock with the state machine (187.5 MHz).
    reg  [15:0]   blk_sum = 16'd0;
    reg           blk_done = 1'b0, blk_judge = 1'b0, blk_ok = 1'b0, blk_bad = 1'b0;
    wire          blk_last = (state == S_VERIFY) ? (v_words == VERIFY_WORDS - 1)
                                                 : (v_words == BLOCK_WORDS - 1);
    always @(posedge clk) begin
        blk_judge <= blk_done;
        blk_ok    <= (blk_sum <= VERIFY_MAX_ERR);
        blk_bad   <= (blk_sum > LOSS_ERR);
    end

    // ------------------------------------------------------------ state machine
    reg  [IW-1:0] a_off = {IW{1'b0}};       // word offset of the alignment
    always @(posedge clk) st_align <= a_off * 20 + f_b;

    always @(posedge clk) begin
        st_state <= state;
        if (state != S_LOCKED) st_unlocked <= 1'b1;
        ec <= (ec == NW - 1) ? {IW{1'b0}} : ec + 1'b1;
        ra <= (ra == NW - 1) ? {IW{1'b0}} : ra + 1'b1;
        if (fill != 2'd0) fill <= fill - 2'd1;

        blk_done <= 1'b0;
        if (tok && (state == S_VERIFY || state == S_LOCKED)) begin
            if (blk_last) begin
                v_words  <= 11'd0;
                v_err    <= 16'd0;
                blk_sum  <= v_err_next;
                blk_done <= 1'b1;
            end else begin
                v_words <= v_words + 1'b1;
                v_err   <= v_err_next;
            end
        end

        case (state)
        S_IDLE: begin
            hold <= HOLD_LONG;
            if (enable && rx_ready) state <= S_HOLD;
        end
        S_HOLD: begin
            if (hold != 0) hold <= hold - 1'b1;
            else begin
                state  <= S_CAPT;
                capt_n <= 2'd0;
                if (st_attempts != 16'hFFFF) st_attempts <= st_attempts + 1'b1;
            end
        end
        S_CAPT: begin
            cw     <= {rx_raw, cw[CW-1:W]};
            capt_n <= capt_n + 1'b1;
            if (capt_n == 2'd0) begin
                q0 <= rq;
                ec <= (NW > 1) ? 1 : 0;
            end
            if (capt_n == 2'd2) begin
                state   <= S_SEARCH;
                sa      <= 0;
                inv_try <= 1'b0;
                found   <= 1'b0;
                st_matches <= 8'd0;
            end
        end
        S_SEARCH: begin
            if (sa <= NW + 2) sa <= sa + 1'b1;
            if (match_now) begin
                if (st_matches != 8'hFF) st_matches <= st_matches + 1'b1;
                if (!found) begin
                    found <= 1'b1;
                    f_w   <= c_w;
                    f_b   <= first_set(eq);
                end
            end
            if (last_cmp) begin
                if (found || match_now) state <= S_ALIGN;
                else if (!inv_try) begin                   // try the inverted window
                    inv_try <= 1'b1;
                    cw      <= ~cw;
                    sa      <= 0;
                end else begin
                    state <= S_HOLD;
                    hold  <= HOLD_SHORT;
                end
            end
        end
        S_ALIGN: begin
            ra       <= mod_nw(f_w + ec + 2);              // pointer for the next cycle's word
            a_off    <= mod_nw(f_w + NW - q0);
            st_inv   <= inv_try;
            fill     <= 2'd2;
            v_words  <= 11'd0;
            v_err    <= 16'd0;
            blk_done <= 1'b0;
            state    <= S_VERIFY;
        end
        S_VERIFY: if (blk_judge) begin
            if (blk_ok) state <= S_LOCKED;
            else begin
                state <= S_HOLD;
                hold  <= HOLD_SHORT;
            end
        end
        S_LOCKED: begin
            if (tok) begin
                st_words <= st_words + 1'b1;
                err_acc  <= err_acc + ecount;
                if (ecount != 0 && st_err_words != 32'hFFFFFFFF) st_err_words <= st_err_words + 1'b1;
            end
            if (blk_judge && blk_bad) begin
                state <= S_HOLD;
                hold  <= HOLD_LONG;
                if (st_losses != 16'hFFFF) st_losses <= st_losses + 1'b1;
            end
        end
        default: state <= S_IDLE;
        endcase

        // overriding conditions
        if (!enable || !rx_ready) begin
            if (state == S_LOCKED && st_losses != 16'hFFFF) st_losses <= st_losses + 1'b1;
            state <= S_IDLE;
        end else if (relock) begin
            state <= S_HOLD;
            hold  <= HOLD_LONG;
        end
        if (clear) begin
            err_acc      <= 40'd0;
            st_words     <= 48'd0;
            st_err_words <= 32'd0;
            st_losses    <= 16'd0;
            st_attempts  <= 16'd0;
            st_unlocked  <= (state != S_LOCKED);
        end
    end
endmodule
`default_nettype wire
