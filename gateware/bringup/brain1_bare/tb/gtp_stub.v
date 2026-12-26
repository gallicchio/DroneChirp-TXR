// gtp_stub.v - a stand-in for the transceivers, bit by bit on one time base: not the GTP, but its places.  After each transmitter
// reset a lane's word clock comes back in the place that next0 / next1 say (0 to 4, 4 bits apart against P2C_CLK), and its bits
// leave in step with it.  Each receiver reset gives another word boundary and now and then a word more of delay.  With `away` the
// reference stands still, as seen on a Brain-1: no transmit clocks, recovered clocks at 30 MHz, the lock and ready lines stay up;
// "reference lost" follows 20 clocks later (that delay is made up), and each word clock comes back in the place that next0 / next1 say.
// `kick` does the same to one lane's word clock alone, with the reference there; in the bench build gt1_data_valid_in low is lane 1's.
`timescale 1ps/1fs
`default_nettype none
module gtp_core (
    input wire sysclk_in,
    input wire soft_reset_tx_in,
    input wire soft_reset_rx_in,
    input wire dont_reset_on_data_error_in,
    input wire q0_clk0_gtrefclk_pad_p_in,
    input wire q0_clk0_gtrefclk_pad_n_in,
    input wire q0_clk1_gtrefclk_pad_p_in,
    input wire q0_clk1_gtrefclk_pad_n_in,
    output reg gt0_tx_fsm_reset_done_out,
    output reg gt0_rx_fsm_reset_done_out,
    input wire gt0_data_valid_in,
    output reg gt0_txusrclk_out,
    output reg gt0_txusrclk2_out,
    output reg gt0_rxusrclk_out,
    output reg gt0_rxusrclk2_out,
    input wire [8:0] gt0_drpaddr_in,
    input wire [15:0] gt0_drpdi_in,
    output reg [15:0] gt0_drpdo_out,
    input wire gt0_drpen_in,
    output reg gt0_drprdy_out,
    input wire gt0_drpwe_in,
    input wire [2:0] gt0_loopback_in,
    input wire gt0_eyescanreset_in,
    input wire gt0_eyescantrigger_in,
    output reg gt0_eyescandataerror_out,
    input wire gt0_rxuserrdy_in,
    input wire gt0_txuserrdy_in,
    output reg [19:0] gt0_rxdata_out,
    input wire [19:0] gt0_txdata_in,
    output reg gt0_rxprbserr_out,
    input wire [2:0] gt0_rxprbssel_in,
    input wire gt0_rxprbscntreset_in,
    input wire gt0_gtprxp_in,
    input wire gt0_gtprxn_in,
    output reg gt0_gtptxp_out,
    output reg gt0_gtptxn_out,
    output reg [2:0] gt0_rxbufstatus_out,
    output reg gt0_tx_mmcm_lock_out,
    output reg [14:0] gt0_dmonitorout_out,
    input wire gt0_rxlpmhfhold_in,
    input wire gt0_rxlpmlfhold_in,
    output reg gt0_rxoutclkfabric_out,
    output reg gt0_txoutclkfabric_out,
    output reg gt0_txoutclkpcs_out,
    input wire gt0_gtrxreset_in,
    input wire gt0_gttxreset_in,
    input wire gt0_rxlpmreset_in,
    input wire gt0_rxpmareset_in,
    input wire gt0_rxpolarity_in,
    input wire gt0_txpolarity_in,
    output reg gt0_rxresetdone_out,
    output reg gt0_txresetdone_out,
    input wire [3:0] gt0_txdiffctrl_in,
    input wire [4:0] gt0_txpostcursor_in,
    input wire [4:0] gt0_txprecursor_in,
    input wire gt0_txprbsforceerr_in,
    input wire [2:0] gt0_txprbssel_in,
    output reg gt1_tx_fsm_reset_done_out,
    output reg gt1_rx_fsm_reset_done_out,
    input wire gt1_data_valid_in,
    output reg gt1_txusrclk_out,
    output reg gt1_txusrclk2_out,
    output reg gt1_rxusrclk_out,
    output reg gt1_rxusrclk2_out,
    input wire [8:0] gt1_drpaddr_in,
    input wire [15:0] gt1_drpdi_in,
    output reg [15:0] gt1_drpdo_out,
    input wire gt1_drpen_in,
    output reg gt1_drprdy_out,
    input wire gt1_drpwe_in,
    input wire [2:0] gt1_loopback_in,
    input wire gt1_eyescanreset_in,
    input wire gt1_eyescantrigger_in,
    output reg gt1_eyescandataerror_out,
    input wire gt1_rxuserrdy_in,
    input wire gt1_txuserrdy_in,
    output reg [19:0] gt1_rxdata_out,
    input wire [19:0] gt1_txdata_in,
    output reg gt1_rxprbserr_out,
    input wire [2:0] gt1_rxprbssel_in,
    input wire gt1_rxprbscntreset_in,
    input wire gt1_gtprxp_in,
    input wire gt1_gtprxn_in,
    output reg gt1_gtptxp_out,
    output reg gt1_gtptxn_out,
    output reg [2:0] gt1_rxbufstatus_out,
    output reg gt1_tx_mmcm_lock_out,
    output reg [14:0] gt1_dmonitorout_out,
    input wire gt1_rxlpmhfhold_in,
    input wire gt1_rxlpmlfhold_in,
    output reg gt1_rxoutclkfabric_out,
    output reg gt1_txoutclkfabric_out,
    output reg gt1_txoutclkpcs_out,
    input wire gt1_gtrxreset_in,
    input wire gt1_gttxreset_in,
    input wire gt1_rxlpmreset_in,
    input wire gt1_rxpmareset_in,
    input wire gt1_rxpolarity_in,
    input wire gt1_txpolarity_in,
    output reg gt1_rxresetdone_out,
    output reg gt1_txresetdone_out,
    input wire [3:0] gt1_txdiffctrl_in,
    input wire [4:0] gt1_txpostcursor_in,
    input wire [4:0] gt1_txprecursor_in,
    input wire gt1_txprbsforceerr_in,
    input wire [2:0] gt1_txprbssel_in,
    output reg gt0_pll0reset_out,
    output reg gt0_pll0outclk_out,
    output reg gt0_pll0outrefclk_out,
    output reg gt0_pll0lock_out,
    output reg gt0_pll0refclklost_out,
    output reg gt0_pll1outclk_out,
    output reg gt0_pll1outrefclk_out);

    parameter real UI = 266.667;                    // 3.75 Gb/s
    integer n = 0;                                  // bits since the start
    integer next0 = 0, next1 = 2;                   // places after the next transmitter reset
    reg     p2c = 0, ref125 = 0;                    // P2C_CLK (32 bits) and, for the bench build, 125 MHz (30 bits)
    reg     away = 0;
    reg [1:0] kick = 0;
    always begin
        #(UI) if (!away) begin
            n = n + 1;
            if (n % 16 == 0) p2c = ~p2c;
            if (n % 15 == 0) ref125 = ~ref125;
        end
    end
    wire tx0, tx1;
    gtp_lane #(.SEED(1)) l0 (.n(n), .away(away), .kick(kick[0]), .place(next0), .clk(sysclk_in), .rtx(soft_reset_tx_in), .rrx(soft_reset_rx_in), .loop(gt0_loopback_in != 0),
        .txd(gt0_txdata_in ^ {20{gt0_txpolarity_in}}), .rxpin(gt0_gtprxp_in), .txpin(tx0));
    gtp_lane #(.SEED(2)) l1 (.n(n), .away(away), .kick(kick[1] | !gt1_data_valid_in), .place(next1), .clk(sysclk_in), .rtx(soft_reset_tx_in), .rrx(soft_reset_rx_in), .loop(gt1_loopback_in != 0),
        .txd(gt1_txdata_in ^ {20{gt1_txpolarity_in}}), .rxpin(gt1_gtprxp_in), .txpin(tx1));

    reg [15:0] drpm0 [0:511];
    initial begin gt0_drprdy_out = 0; gt0_drpdo_out = 0; gt0_rxprbserr_out = 0; gt0_rxbufstatus_out = 0; end
    always @(*) begin
        gt0_txusrclk2_out = l0.ctx;  gt0_rxusrclk2_out = l0.crx;  gt0_rxdata_out = l0.rxd ^ {20{gt0_rxpolarity_in}};
        gt0_gtptxp_out = tx0;  gt0_gtptxn_out = ~tx0;
        gt0_tx_fsm_reset_done_out = l0.txok;  gt0_txresetdone_out = l0.txok;  gt0_tx_mmcm_lock_out = l0.txlock;
        gt0_rx_fsm_reset_done_out = l0.rxok;  gt0_rxresetdone_out = l0.rxok;
    end
    always @(posedge sysclk_in) begin
        gt0_drprdy_out <= gt0_drpen_in;
        if (gt0_drpen_in) begin if (gt0_drpwe_in) drpm0[gt0_drpaddr_in] <= gt0_drpdi_in; gt0_drpdo_out <= drpm0[gt0_drpaddr_in]; end
    end

    reg [15:0] drpm1 [0:511];
    initial begin gt1_drprdy_out = 0; gt1_drpdo_out = 0; gt1_rxprbserr_out = 0; gt1_rxbufstatus_out = 0; end
    always @(*) begin
        gt1_txusrclk2_out = l1.ctx;  gt1_rxusrclk2_out = l1.crx;  gt1_rxdata_out = l1.rxd ^ {20{gt1_rxpolarity_in}};
        gt1_gtptxp_out = tx1;  gt1_gtptxn_out = ~tx1;
        gt1_tx_fsm_reset_done_out = l1.txok;  gt1_txresetdone_out = l1.txok;  gt1_tx_mmcm_lock_out = l1.txlock;
        gt1_rx_fsm_reset_done_out = l1.rxok;  gt1_rxresetdone_out = l1.rxok;
    end
    always @(posedge sysclk_in) begin
        gt1_drprdy_out <= gt1_drpen_in;
        if (gt1_drpen_in) begin if (gt1_drpwe_in) drpm1[gt1_drpaddr_in] <= gt1_drpdi_in; gt1_drpdo_out <= drpm1[gt1_drpaddr_in]; end
    end

    reg [19:0] lost = 0;
    initial gt0_pll0refclklost_out = 0;
    always @(posedge sysclk_in) {gt0_pll0refclklost_out, lost} <= {lost, away};
    always @(*) gt0_pll0reset_out = ref125;         // the bench build has the reference clock here
    always @(posedge sysclk_in) gt0_pll0lock_out <= 1;
endmodule

module gtp_lane #(parameter SEED = 1) (
    input wire [31:0] n, input wire away, kick, input wire [31:0] place, input wire clk, rtx, rrx, loop, input wire [19:0] txd, input wire rxpin, output wire txpin);
    integer sd = SEED, r = 0, q = 0, off = 0, roff = 0, rword = 0, at;
    reg ctx = 0, crx = 0, run = 0, txok = 0, txlock = 0, rxok = 0;
    reg [19:0] sr = 0, rxd = 0, w;
    reg [63:0] hist = 0;                            // [0] the bit received last
    assign txpin = hist[7];                         // some bits through the serializer
    always @(posedge clk) begin
        if (rtx) begin r <= 0; run <= 0; txok <= 0; end else if ((away || kick) && r > 29) begin r <= 29; run <= 0; end else if (r != 250) r <= r + 1;
        if (r == 30) begin off <= 4 * place + 1; run <= 1; end
        txlock <= r > 60;  if (!rtx && r > 200) txok <= 1;
        if (rtx || rrx) begin
            if (q != 0) begin roff <= 2 * ($unsigned($random(sd)) % 10); rword <= $unsigned($random(sd)) % 4 == 0; end
            q <= 0;
        end else if (q != 200) q <= q + 1;
        if (rtx || rrx) rxok <= 0; else if (q > 150 && r > 200) rxok <= 1;
    end
    always #16667 if (away) crx = ~crx;
    reg [63:0] back = 0;                            // what the receiver hears, [0] last
    always @(n) begin
        if (run) begin
            at = (n + 20 - off % 20) % 20;
            if (at == 0) begin sr = txd; ctx = 1; end
            if (at == 10) ctx = 0;
            hist = {hist[62:0], sr[at]};
        end else hist = {hist[62:0], 1'b0};
        back = {back[62:0], loop ? hist[7] : rxpin};
        at = (n + 20 - roff) % 20;
        if (at == 0) begin
            for (at = 0; at < 20; at = at + 1) w[19 - at] = back[at + 20 * rword];
            rxd <= #50 w;  crx = 1;
        end else if (at == 10) crx = 0;
    end
endmodule
