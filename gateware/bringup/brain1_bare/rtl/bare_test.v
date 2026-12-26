// bare_test.v - the pod's part, played inside the FPGA: test logic of the bench build for a Brain-1 WITHOUT the
// DroneChirp-TXR pod (an SZG-DUALSFP pod may sit on Port B).  Registers at 0x400-0x45F of the same register file.
//
//   0x400 R  "BAR6".  Before it, all on 2026-12-25: "BARE" (17:18) without 0x440 to 0x458; "BAR2" without 0x404[11:9] and 0x460 to 0x468, on
//            version 2 of the design; "BAR3" without 0x404[12] and 0x46C to 0x47C, with the gate of commit 6f353aa; "BAR4", never
//            loaded, without 0x404[13], 0x480 and 0x484, and with one mark for both losses; "BAR5" without 0x404[14] and 0x488 to 0x490,
//            and with a TX_EN that a lost clock does not lower
//   0x404 RW [0] the three pads' output enable (0 after configuration)   [1] pull ALERT_N low inside
//            [2] the F9P PPS line's level inside   [3] PPS source running
//            [4] pads static, at the levels [5] PPS pad, [6] REF pad, [7] TRIG pad
//            [8] the pattern memories always enabled, as before mem_gate.v
//            [9] each word clock's buffer held off (`five` build): the transmit ones until their MMCMs report lock, the receive ones
//            until the transceivers' PLL does
//            [12] the 117.1875 MHz stops, unannounced (the PLL that makes it in reset); in the `five` build that is the transceivers' reference
//            [13] lane 1's transmit MMCM held in reset (`five` build): a transmit clock goes away while the reference stays
//            [11:10] what drives the TRIG pad: 0 the design's TRIG OUT, 1 or 2 the piece found in lane 0's or 1's received
//            bits (content_tag.v), 3 lane 1's word 0
//            [14] the TRIG pad carries TX_EN instead, as the pod's S4 pin has it: 0x408[17] reads it back at the pad
//   0x408 R  [13:0] Port B's S13..S0 as the inputs read them   [16] REF pad   [17] TRIG pad   [24] P2C stand-in PLL locked
//   0x40C RW PPS period in FCLK0 cycles (125,000,000)
//   0x410 W  [0] [1]: one wrong bit into lane 0's / lane 1's transmit word, once a write
//   0x414 R  TRIG pad: rising edges in 2^26 FCLK0 cycles     0x418 R  TRIG pad: samples high in the same gate
//   0x41C R  gates finished
//   0x420 R  lane 0's TXUSRCLK2 seen high in 2^23 FCLK0 samples   0x424 lane 1's   0x428 both   0x42C windows finished
//   0x430 R  wrong bits asked for, {lane 1 [31:16], lane 0 [15:0]}
//   0x440 R  pattern starts tagged in the PPS tagger's own frame (TRIG pad, a second ISERDES)   0x444 the last tag, low
//            0x448 high   0x44C W [0] forget them
//   0x460 0x464 W the piece looked for, bits 0-19 and 20-39
//   0x468 R  lane 0: [4:0] bit of the word where it began, [15:5] times found; lane 1 the same in [31:16]
//   0x46C R  FCLK0 cycles from setting 0x404[12] or [13] to clearing it, and, from the same start, to the first sign of it:
//            0x470 "reference lost"   0x474 a transmit MMCM's lock gone   0x478 the PLL's lock gone   0x47C the pattern memories' mark
//            (STATUS[11] or [13]; they are shut).  All as FCLK0's logic sees them; 0xFFFFFF: not yet
//   0x480 R  FCLK0 cycles that the memories were shut by the last loss, or have been by this one: from the mark until software takes it away
//   0x484 R  how often that mark has risen
//   0x488 R  as 0x470 to 0x47C: TX_EN low, read back at the TRIG pad when 0x404[14] is set (some 30 ns late), else as driven
//   0x48C R  FCLK0 cycles of the last mute, STATUS[14], or of this one: from the loss until software has seen the patterns at their place
//   0x490 R  FCLK0 cycles in which TX_EN was driven high under a mute, the first of each left out: 0, or IO_CTRL[1] was set
//   0x450 W  [6:0] channels: arm the beat log with these   R entries   0x454 RW entry to read   0x458 R that entry (beat_log.v)
`default_nettype none
module bare_test #(
    parameter GATE_LOG2 = 26,
    parameter WIN_LOG2  = 23,
    parameter PPS_WIDTH = 12500
) (
    input  wire        clk,
    input  wire        wr_en,
    input  wire [11:0] wr_addr,
    input  wire [31:0] wr_data,
    input  wire [5:0]  rd_word,         // rd_addr[7:2]
    output reg  [31:0] rd_data,
    input  wire [13:0] sfp_s,
    input  wire        pll_locked,
    // the pads
    output wire        pad_oe,
    output reg         pps_o = 1'b0,
    output wire        ref_d1, ref_d2,  // to an ODDR on clk
    output wire        trig_static, trig_level,
    input  wire        ref_i, trig_i,
    // lines that the pod would drive
    output wire        alert_n, pps_f9p,
    // the pattern starts' tags
    output wire        ungate,          // the pattern memories always enabled, as before mem_gate.v
    output wire        hold,            // the word clocks' buffers wait for their MMCMs' lock
    output wire        ref_off,         // the 117.1875 MHz stops
    output wire        mmcm_off,        // lane 1's transmit MMCM in reset
    input  wire [3:0]  signs,           // {memories' mark, the PLL's lock gone, a transmit MMCM's lock gone, reference lost}, clk domain
    input  wire        mute, tx_en,     // STATUS[14]; TX_EN as driven
    output wire        tx_on_pad,       // the TRIG pad carries it
    output wire [1:0]  trig_from,
    output reg  [39:0] piece = 40'd0, input wire [31:0] found,
    input  wire [31:0] tt_seq, input wire [63:0] tt_tag, output reg tt_clr = 1'b0,
    input  wire [5:0]  beat_ck,
    // lanes
    input  wire [1:0]  tx_clk,
    output wire [1:0]  inject           // tx_clk[n]: high for one word
);
    reg [14:0] ctl    = 15'h0000;
    reg [31:0] period = 32'd125000000;
    reg [1:0]  inj_p  = 2'b00;
    assign ungate = ctl[8];
    assign hold = ctl[9];
    assign ref_off = ctl[12];
    assign mmcm_off = ctl[13];
    assign tx_on_pad = ctl[14];
    wire gone = ctl[12] | ctl[13];
    // how soon each sign of a lost reference comes
    reg         off_d = 1'b0;
    reg  [23:0] off_t = 24'hFFFFFF;
    reg  [23:0] sign_t [0:5];                   // the four signs, TX_EN low, the clock back
    wire        trig_s;
    wire [4:0]  sign = {!(ctl[14] ? trig_s : tx_en), signs};
    integer     q;
    initial for (q = 0; q < 6; q = q + 1) sign_t[q] = 24'hFFFFFF;
    always @(posedge clk) begin
        off_d <= gone;
        if (gone && !off_d) begin
            off_t <= 24'd1;
            for (q = 0; q < 6; q = q + 1) sign_t[q] <= 24'hFFFFFF;
        end else if (off_t != 24'hFFFFFF) begin
            off_t <= off_t + 1'b1;
            for (q = 0; q < 5; q = q + 1) if (sign[q] && (&sign_t[q])) sign_t[q] <= off_t;
            if (!gone && (&sign_t[5])) sign_t[5] <= off_t;
        end
    end
    // how long the memories were shut
    reg         mark_d = 1'b0;
    reg  [31:0] shut_t = 32'd0, shut_n = 32'd0;
    always @(posedge clk) begin
        mark_d <= signs[3];
        if (signs[3]) shut_t <= mark_d ? shut_t + 1'b1 : 32'd1;
        if (signs[3] && !mark_d) shut_n <= shut_n + 1'b1;
    end
    // how long TX_EN was held low, and that it was
    reg         mute_d = 1'b0;
    reg  [31:0] mute_t = 32'd0, loud_t = 32'd0;
    always @(posedge clk) begin
        mute_d <= mute;
        if (mute) mute_t <= mute_d ? mute_t + 1'b1 : 32'd1;
        if (mute && mute_d && tx_en) loud_t <= loud_t + 1'b1;
    end
    assign trig_from = ctl[11:10];
    reg        l_arm = 1'b0;
    reg [6:0]  l_mask = 7'd0;
    reg [13:0] l_addr = 14'd0;
    wire [14:0] l_count;
    wire [31:0] l_data;
    reg [15:0] inj_n0 = 16'd0, inj_n1 = 16'd0;
    always @(posedge clk) begin
        inj_p <= 2'b00;  tt_clr <= 1'b0;  l_arm <= 1'b0;
        if (wr_en && wr_addr == 12'h44C) tt_clr <= wr_data[0];
        if (wr_en && wr_addr == 12'h450) begin l_arm <= 1'b1; l_mask <= wr_data[6:0]; end
        if (wr_en && wr_addr == 12'h454) l_addr <= wr_data[13:0];
        if (wr_en && wr_addr == 12'h404) ctl    <= wr_data[14:0];
        if (wr_en && wr_addr == 12'h460) piece[19:0]  <= wr_data[19:0];
        if (wr_en && wr_addr == 12'h464) piece[39:20] <= wr_data[19:0];
        if (wr_en && wr_addr == 12'h40C) period <= wr_data;
        if (wr_en && wr_addr == 12'h410) begin
            inj_p  <= wr_data[1:0];
            inj_n0 <= inj_n0 + wr_data[0];
            inj_n1 <= inj_n1 + wr_data[1];
        end
    end
    assign pad_oe      = ctl[0];
    assign alert_n     = ~ctl[1];
    assign pps_f9p     = ctl[2];
    assign ref_d1      = ctl[4] ? ctl[6] : 1'b1;
    assign ref_d2      = ctl[4] ? ctl[6] : 1'b0;
    assign trig_static = ctl[4];
    assign trig_level  = ctl[7];

    // ---- PPS: FCLK0 counted down.  FCLK0 comes from the board's 50 MHz, the PPS logic's clock from the SFP pod's
    // 125 MHz: two oscillators, so the edge walks through all eight sampling phases by itself
    reg [31:0] pcnt = 32'd0;
    always @(posedge clk) begin
        if (!ctl[3])                    pcnt <= 32'd0;
        else if (pcnt >= period - 1'b1) pcnt <= 32'd0;
        else                            pcnt <= pcnt + 1'b1;
        pps_o <= ctl[4] ? ctl[5] : (ctl[3] && pcnt < PPS_WIDTH);
    end

    beat_log u_log (.clk(clk), .arm(l_arm), .mask(l_mask), .ck(beat_ck), .pps(pps_o), .count(l_count), .raddr(l_addr), .rdata(l_data));

    // ---- one wrong bit
    genvar g;
    generate for (g = 0; g < 2; g = g + 1) begin : g_inj
        cdc_pulse u_inj (.src_clk(clk), .src_pulse(inj_p[g]), .dst_clk(tx_clk[g]), .dst_pulse(inject[g]));
    end endgenerate

    wire [31:0] found_s;
    cdc_sync #(.W(32)) u_found (.clk(clk), .d(found), .q(found_s));      // read while the piece stands still

    // ---- TRIG pad
    wire ref_s;
    wire [13:0] sfp_q;
    wire        lock_q;
    cdc_sync #(.W(17)) u_in (.clk(clk), .d({pll_locked, trig_i, ref_i, sfp_s}), .q({lock_q, trig_s, ref_s, sfp_q}));
    reg                 trig_d = 1'b0;
    reg [GATE_LOG2-1:0] gate = {GATE_LOG2{1'b0}};
    reg [31:0] te = 0, th = 0, te_q = 0, th_q = 0, gates = 0;
    always @(posedge clk) begin
        trig_d <= trig_s;
        gate   <= gate + 1'b1;
        if (&gate) begin
            te_q <= te + (trig_s & ~trig_d);  th_q <= th + trig_s;
            te <= 0;  th <= 0;  gates <= gates + 1'b1;
        end else begin
            te <= te + (trig_s & ~trig_d);    th <= th + trig_s;
        end
    end

    // ---- the two transmit word clocks sampled as data: P(both high) = 1/2 - |phase| (in periods), so one number says
    // how far apart the lanes' word clocks are.  The samples drift through every phase (two oscillators)
    (* ASYNC_REG = "TRUE" *) reg [1:0] c1 = 2'b00, c2 = 2'b00;
    reg [WIN_LOG2-1:0] win = {WIN_LOG2{1'b0}};
    reg [31:0] h0 = 0, h1 = 0, hb = 0, h0_q = 0, h1_q = 0, hb_q = 0, wins = 0;
    always @(posedge clk) begin
        c1 <= tx_clk;  c2 <= c1;
        win <= win + 1'b1;
        if (&win) begin
            h0_q <= h0 + c2[0];  h1_q <= h1 + c2[1];  hb_q <= hb + (&c2);
            h0 <= 0;  h1 <= 0;  hb <= 0;  wins <= wins + 1'b1;
        end else begin
            h0 <= h0 + c2[0];    h1 <= h1 + c2[1];    hb <= hb + (&c2);
        end
    end

    always @(*) case (rd_word)
        6'd0:  rd_data = 32'h42415236;
        6'd1:  rd_data = {17'd0, ctl};
        6'd2:  rd_data = {7'd0, lock_q, 6'd0, trig_s, ref_s, 2'd0, sfp_q};
        6'd3:  rd_data = period;
        6'd5:  rd_data = te_q;
        6'd6:  rd_data = th_q;
        6'd7:  rd_data = gates;
        6'd8:  rd_data = h0_q;
        6'd9:  rd_data = h1_q;
        6'd10: rd_data = hb_q;
        6'd11: rd_data = wins;
        6'd12: rd_data = {inj_n1, inj_n0};
        6'd16: rd_data = tt_seq;
        6'd17: rd_data = tt_tag[31:0];
        6'd18: rd_data = tt_tag[63:32];
        6'd20: rd_data = {17'd0, l_count};
        6'd21: rd_data = {18'd0, l_addr};
        6'd22: rd_data = l_data;
        6'd24: rd_data = {12'd0, piece[19:0]};
        6'd25: rd_data = {12'd0, piece[39:20]};
        6'd26: rd_data = found_s;
        6'd27: rd_data = {8'd0, sign_t[5]};
        6'd28, 6'd29, 6'd30, 6'd31: rd_data = {8'd0, sign_t[rd_word[1:0]]};
        6'd32: rd_data = shut_t;
        6'd33: rd_data = shut_n;
        6'd34: rd_data = {8'd0, sign_t[4]};
        6'd35: rd_data = mute_t;
        6'd36: rd_data = loud_t;
        default: rd_data = 32'd0;
    endcase
endmodule
`default_nettype wire
