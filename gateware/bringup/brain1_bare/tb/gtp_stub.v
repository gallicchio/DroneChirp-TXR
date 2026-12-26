// made from the port list of the top level's instance; a stand-in, not the GTP
`timescale 1ps/1ps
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

    // lane 0: word clock from the reference x 3/2; receive data = the sent words, 137 bits later, when the PMA or PCS loopback is on
    reg [15:0] drpm0 [0:511];
    reg c0 = 0; real ph0;
    initial begin gt0_drprdy_out = 0; gt0_drpdo_out = 0; gt0_rxprbserr_out = 0; gt0_rxbufstatus_out = 0; #1000 forever #2666.6667 c0 = ~c0; end
    always @(*) begin gt0_txusrclk2_out = c0; gt0_rxusrclk2_out = c0; end
    reg [399:0] line0 = 0;
    reg [19:0] o0;
    always @(posedge c0) begin
        line0 = {gt0_txdata_in ^ {20{gt0_txpolarity_in}}, line0[399:20]};
        o0 = gt0_loopback_in != 0 ? line0[137 +: 20] : 20'd0;
        gt0_rxdata_out <= o0 ^ {20{gt0_rxpolarity_in}};
    end
    reg [7:0] r0 = 0;
    always @(posedge sysclk_in) begin
        if (soft_reset_tx_in) r0 <= 0; else if (r0 != 8'hFF) r0 <= r0 + 1;
        gt0_tx_fsm_reset_done_out <= &r0; gt0_rx_fsm_reset_done_out <= &r0 & ~soft_reset_rx_in;
        gt0_txresetdone_out <= &r0; gt0_rxresetdone_out <= &r0 & ~soft_reset_rx_in; gt0_tx_mmcm_lock_out <= r0 > 40;
        gt0_drprdy_out <= gt0_drpen_in; if (gt0_drpen_in) begin if (gt0_drpwe_in) drpm0[gt0_drpaddr_in] <= gt0_drpdi_in; gt0_drpdo_out <= drpm0[gt0_drpaddr_in]; end
    end

    // lane 1: word clock from the reference x 3/2; receive data = the sent words, 137 bits later, when the PMA or PCS loopback is on
    reg [15:0] drpm1 [0:511];
    reg c1 = 0; real ph1;
    initial begin gt1_drprdy_out = 0; gt1_drpdo_out = 0; gt1_rxprbserr_out = 0; gt1_rxbufstatus_out = 0; #3667 forever #2666.6667 c1 = ~c1; end
    always @(*) begin gt1_txusrclk2_out = c1; gt1_rxusrclk2_out = c1; end
    reg [399:0] line1 = 0;
    reg [19:0] o1;
    always @(posedge c1) begin
        line1 = {gt1_txdata_in ^ {20{gt1_txpolarity_in}}, line1[399:20]};
        o1 = gt1_loopback_in != 0 ? line1[137 +: 20] : 20'd0;
        gt1_rxdata_out <= o1 ^ {20{gt1_rxpolarity_in}};
    end
    reg [7:0] r1 = 0;
    always @(posedge sysclk_in) begin
        if (soft_reset_tx_in) r1 <= 0; else if (r1 != 8'hFF) r1 <= r1 + 1;
        gt1_tx_fsm_reset_done_out <= &r1; gt1_rx_fsm_reset_done_out <= &r1 & ~soft_reset_rx_in;
        gt1_txresetdone_out <= &r1; gt1_rxresetdone_out <= &r1 & ~soft_reset_rx_in; gt1_tx_mmcm_lock_out <= r1 > 40;
        gt1_drprdy_out <= gt1_drpen_in; if (gt1_drpen_in) begin if (gt1_drpwe_in) drpm1[gt1_drpaddr_in] <= gt1_drpdi_in; gt1_drpdo_out <= drpm1[gt1_drpaddr_in]; end
    end
    initial gt0_pll0refclklost_out = 0;
    initial begin gt0_pll0reset_out = 0; #500 forever #4001 gt0_pll0reset_out = ~gt0_pll0reset_out; end      // the bench build has the reference clock here
    always @(posedge sysclk_in) gt0_pll0lock_out <= 1;
endmodule
