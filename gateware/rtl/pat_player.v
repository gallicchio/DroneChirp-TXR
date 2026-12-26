// pat_player.v - plays one lane's NW-word pattern into the GTP's TXDATA,
// gaplessly, word 0 to word NW-1 and round again (TXDATA[0] first on the wire).
//
// Settings: cfg = {shared, bank of pattern 1, bank of pattern 0}. Lane 0
// always plays pattern 0; lane 1 plays pattern 1, or pattern 0 when shared.
// A new setting never starts mid-pattern: it is applied when the word
// counter wraps from NW-1 to 0.
//
// The two lanes run on two different clocks (with the TX buffer bypassed the
// wizard gives each lane its own MMCM-generated TXUSRCLK), so the lanes are
// kept coherent like this: lane 0 (MASTER) latches the latest request at word
// ARM_AT of every pattern, applies it at its next wrap, and hands the same
// setting to lane 1 with a toggle (data + toggle handshake). Lane 1 applies
// it at its own next wrap. As long as the two lanes are within NW/2 words of
// each other (they are within a word after a restart) both switch at the
// same pattern boundary.
//
// sync_tog restarts the pattern at word 0 at once (both lanes, each within a
// word of its synchronizer). Use it once after reset; it truncates the
// pattern that is playing.  frame_tog does the same, from the PPS clock: dctx_top.v toggles it at one place of the PPS tagger's
// frame, so the patterns start within a word or so of that place.
//
// PPS: each toggle of pps_tog (P2C_CLK domain) is synchronised here and
// captures the index of the word on TXDATA, its bank and pattern, and the
// free-running word count. The capture registers then hold for a second.
`default_nettype none
module pat_player #(
    parameter W      = 20,
    parameter NW     = 300,
    parameter IW     = 9,
    parameter OWN    = 0,            // pattern played when not shared
    parameter MASTER = 1,
    parameter ARM_AT = NW / 2
) (
    input  wire          clk,                  // this lane's TXUSRCLK2
    input  wire [2:0]    cfg,                  // register file (AXI clock), stable when cfg_tog toggles
    input  wire          cfg_tog,
    input  wire          sync_tog,             // AXI clock
    input  wire          frame_tog,            // PPS clock
    output reg  [2:0]    arm_cfg = 3'b000,     // master: setting for the next boundary
    output reg           arm_tog = 1'b0,
    input  wire [2:0]    m_arm_cfg,            // slave: the master's arm_cfg / arm_tog
    input  wire          m_arm_tog,
    output wire [IW+1:0] raddr,                // {pattern, bank, word}
    input  wire [W-1:0]  rdata,                // two clocks after raddr
    output reg  [W-1:0]  txdata = {W{1'b0}},
    output reg  [2:0]    act_cfg = 3'b000,
    output reg  [IW-1:0] tx_idx = {IW{1'b0}},  // word now on TXDATA ...
    output reg           tx_bank = 1'b0,       // ... its bank ...
    output reg           tx_pat = 1'b0,        // ... and pattern
    output reg  [31:0]   tx_cnt = 32'd0,       // words sent
    output reg           pending = 1'b0,       // a setting waits for the next boundary
    input  wire          pps_tog,
    output reg  [IW-1:0] cap_idx = {IW{1'b0}},
    output reg           cap_bank = 1'b0,
    output reg           cap_pat = 1'b0,
    output reg  [31:0]   cap_cnt = 32'd0,
    output reg  [3:0]    cap_n = 4'd0
);
    // ---- synchronisers (toggle -> edge)
    wire cfg_s, sync_s, frame_s, marm_s, pps_s;
    reg  cfg_d = 1'b0, sync_d = 1'b0, frame_d = 1'b0, marm_d = 1'b0, pps_d = 1'b0;
    cdc_sync u_cfg  (.clk(clk), .d(cfg_tog),   .q(cfg_s));
    cdc_sync u_sync (.clk(clk), .d(sync_tog),  .q(sync_s));
    cdc_sync u_frame(.clk(clk), .d(frame_tog), .q(frame_s));
    cdc_sync u_marm (.clk(clk), .d(m_arm_tog), .q(marm_s));
    cdc_sync u_pps  (.clk(clk), .d(pps_tog),   .q(pps_s));
    wire cfg_e  = cfg_s  ^ cfg_d;
    wire sync_e = (sync_s ^ sync_d) | (frame_s ^ frame_d);
    wire marm_e = marm_s ^ marm_d;
    wire pps_e  = pps_s  ^ pps_d;

    reg  [2:0]    req_cfg  = 3'b000;     // master: latest software request
    reg  [2:0]    pend_cfg = 3'b000;
    reg  [IW-1:0] idx = {IW{1'b0}};      // word being addressed
    wire          wrap = (idx == NW - 1) && !sync_e;

    wire sel  = (OWN == 0) ? 1'b0 : !act_cfg[2];          // lane 1: pattern 1 unless shared
    wire bank = sel ? act_cfg[1] : act_cfg[0];
    assign raddr = {sel, bank, idx};

    reg [IW+1:0] p1 = 0, p2 = 0;          // {pattern, bank, word} following the read

    always @(posedge clk) begin
        cfg_d <= cfg_s; sync_d <= sync_s; frame_d <= frame_s; marm_d <= marm_s; pps_d <= pps_s;

        // word counter
        if (sync_e || idx == NW - 1) idx <= {IW{1'b0}};
        else                         idx <= idx + 1'b1;

        // settings
        if (wrap && pending) begin
            act_cfg <= pend_cfg;
            pending <= 1'b0;
        end
        if (MASTER) begin
            if (cfg_e) req_cfg <= cfg;                    // cfg has been stable for 2+ cycles
            if (idx == ARM_AT) begin
                arm_cfg  <= req_cfg;
                arm_tog  <= ~arm_tog;
                pend_cfg <= req_cfg;
                pending  <= 1'b1;
            end
        end else if (marm_e) begin
            pend_cfg <= m_arm_cfg;                        // stable since the master's toggle
            pending  <= 1'b1;
        end

        // data path: address -> (2 clocks) -> rdata -> TXDATA register
        p1      <= raddr;
        p2      <= p1;
        txdata  <= rdata;
        tx_idx  <= p2[IW-1:0];
        tx_bank <= p2[IW];
        tx_pat  <= p2[IW+1];
        tx_cnt  <= tx_cnt + 32'd1;

        // PPS: capture what is on TXDATA now
        if (pps_e) begin
            cap_idx  <= tx_idx;
            cap_bank <= tx_bank;
            cap_pat  <= tx_pat;
            cap_cnt  <= tx_cnt;
            cap_n    <= cap_n + 4'd1;
        end
    end
endmodule
`default_nettype wire
