// dctx_top.v - Brain-1 gateware for the DroneChirp-TXR pod on Port B.
//
//   Linux --AXI4-Lite (FCLK0)--> register file --+--> pattern memories (write side)
//                                                +--> DRP bridges (eye scan)
//   pat_player x2 (TXUSRCLK of each lane): 6000-bit pattern -> GTP TX -> pod flip-flop
//   lb_checker x2 (recovered clock of each lane): pod flip-flop -> GTP RX -> errors
//   pps_frontend + pps_tagger (P2C_CLK): PPS time tags, and the pattern's phase at each edge
//   S lines (RC3's, netlist rc3_9): S4 TX_EN out, S2 ALERT_N in, S9 RX_SEL out, S7 GNSS_EN out, S8 REF_MON in,
//   S12 TRIG out, S6 PPS in, S11 the F9P's PPS in
//
// The pin-by-pin contract is docs/INTERFACES.md; the register map is in
// gateware/README.md and is mirrored in sw/dctx.py.
`default_nettype none
module dctx_top #(
    parameter integer LINE_RATE_MBPS = 3750,
    parameter integer RXOUT_DIV      = 1,
    parameter integer FCLK_HZ        = 125000000,
    parameter integer USE_ISERDES    = 1,
    parameter integer PPS_HOLDOFF    = 117187
) (
    inout  wire [14:0] DDR_addr,
    inout  wire [2:0]  DDR_ba,
    inout  wire        DDR_cas_n,
    inout  wire        DDR_ck_n,
    inout  wire        DDR_ck_p,
    inout  wire        DDR_cke,
    inout  wire        DDR_cs_n,
    inout  wire [3:0]  DDR_dm,
    inout  wire [31:0] DDR_dq,
    inout  wire [3:0]  DDR_dqs_n,
    inout  wire [3:0]  DDR_dqs_p,
    inout  wire        DDR_odt,
    inout  wire        DDR_ras_n,
    inout  wire        DDR_reset_n,
    inout  wire        DDR_we_n,
    inout  wire        FIXED_IO_ddr_vrn,
    inout  wire        FIXED_IO_ddr_vrp,
    inout  wire [53:0] FIXED_IO_mio,
    inout  wire        FIXED_IO_ps_clk,
    inout  wire        FIXED_IO_ps_porb,
    inout  wire        FIXED_IO_ps_srstb,

    // Port B transceiver pins (GTP quad 112)
    input  wire        refclk0_p,     // REFCLK: 117.1875 MHz LVDS from the pod (MGTREFCLK0)
    input  wire        refclk0_n,
    input  wire        refclk1_p,     // MGTREFCLK1: not connected; the wizard buffers it anyway
    input  wire        refclk1_n,
    input  wire [1:0]  gtp_rxp,       // RX0/RX1: each flip-flop's output, back
    input  wire [1:0]  gtp_rxn,
    output wire [1:0]  gtp_txp,       // TX0/TX1: to flip-flops A and B
    output wire [1:0]  gtp_txn,

    // Port B fabric pins (bank 34, VIO2)
    input  wire        p2c_clk_p,     // P2C_CLK: 117.1875 MHz LVDS, U2/U1
    input  wire        p2c_clk_n,
    // (RC3's S lines, netlist rc3_9; RC2.1's in brackets: docs/INTERFACES.md section 1)
    input  wire        s_pps,         // S6  (P3; RC2.1 S13, L5): GPSDO 1PPS
    output wire        s_tx_en,       // S4  (P2; RC2.1 S0, P1): TX_EN, high lets the flip-flops run
    input  wire        s_alert_n,     // S2  (N1; RC2.1 S1, M3): ALERT_N from the pMCU, open drain
    input  wire        s_pps_f9p,     // S11 (L4; RC2.1 the same): rev B, the ZED-F9P's TIMEPULSE (rev A: a test pad)
    output wire        s_rx_sel,      // S9  (N6; RC2.1 S2, N1): rev B, RX muxes: 0 loopback (the pod's pull-down), 1 GNSS samplers
    output wire        s_gnss_en,     // S7  (N5; RC2.1 S3, N3): rev B, the GNSS LNAs on (the pod pulls it down: off)
    input  wire        s_ref_mon,     // S8  (N4; RC2.1 S4, P2): round seven, REF_MON: the GPSDO's reference (125 MHz; 10 MHz in a lab), at VIO
    output wire        s_trig,        // S12 (M4; RC2.1 S5, R4): round seven, TRIG OUT (10 k down on the pod, to an MMCX)

    output wire [7:0]  led
);
    localparam [31:0] ID       = 32'h44435458;   // "DCTX"
    localparam [7:0]  VERSION  = 8'd3;          // 2: REF_MON counter (S_REF_MON), TRIG OUT (S_TRIG); 3: the lanes' places
    localparam        GATE_LOG2 = 26;
    localparam        W  = 20;                   // bits per word
    localparam        NW = 300;                  // words per pattern (6000 bits)
    localparam        IW = 9;
    localparam        FRAME = NW * 10 / 8;       // P2C_CLK cycles in two patterns: 375
    localparam        RESTART_AT = 371;          // PAT_CTRL[9]: the cycle of the frame that puts the patterns' start nearest its beginning

    // ---------------------------------------------------------------- PS + AXI
    wire        clk;                 // PS FCLK_CLK0, 125 MHz: AXI, DRP, reset FSMs
    wire        aresetn;
    wire [31:0] axi_awaddr, axi_wdata, axi_araddr, axi_rdata;
    wire        axi_awvalid, axi_awready, axi_wvalid, axi_wready, axi_bvalid, axi_bready;
    wire        axi_arvalid, axi_arready, axi_rvalid, axi_rready;
    wire [1:0]  axi_bresp, axi_rresp;

    ps_wrapper u_ps (
        .DDR_addr(DDR_addr), .DDR_ba(DDR_ba), .DDR_cas_n(DDR_cas_n), .DDR_ck_n(DDR_ck_n),
        .DDR_ck_p(DDR_ck_p), .DDR_cke(DDR_cke), .DDR_cs_n(DDR_cs_n), .DDR_dm(DDR_dm),
        .DDR_dq(DDR_dq), .DDR_dqs_n(DDR_dqs_n), .DDR_dqs_p(DDR_dqs_p), .DDR_odt(DDR_odt),
        .DDR_ras_n(DDR_ras_n), .DDR_reset_n(DDR_reset_n), .DDR_we_n(DDR_we_n),
        .FIXED_IO_ddr_vrn(FIXED_IO_ddr_vrn), .FIXED_IO_ddr_vrp(FIXED_IO_ddr_vrp),
        .FIXED_IO_mio(FIXED_IO_mio), .FIXED_IO_ps_clk(FIXED_IO_ps_clk),
        .FIXED_IO_ps_porb(FIXED_IO_ps_porb), .FIXED_IO_ps_srstb(FIXED_IO_ps_srstb),
        .fclk(clk), .aresetn(aresetn),
        .M_AXI_REG_awaddr(axi_awaddr), .M_AXI_REG_awprot(), .M_AXI_REG_awvalid(axi_awvalid),
        .M_AXI_REG_awready(axi_awready), .M_AXI_REG_wdata(axi_wdata), .M_AXI_REG_wstrb(),
        .M_AXI_REG_wvalid(axi_wvalid), .M_AXI_REG_wready(axi_wready), .M_AXI_REG_bresp(axi_bresp),
        .M_AXI_REG_bvalid(axi_bvalid), .M_AXI_REG_bready(axi_bready), .M_AXI_REG_araddr(axi_araddr),
        .M_AXI_REG_arprot(), .M_AXI_REG_arvalid(axi_arvalid), .M_AXI_REG_arready(axi_arready),
        .M_AXI_REG_rdata(axi_rdata), .M_AXI_REG_rresp(axi_rresp), .M_AXI_REG_rvalid(axi_rvalid),
        .M_AXI_REG_rready(axi_rready)
    );

    wire        wr_en, rd_en;
    wire [11:0] wr_addr, rd_addr;
    wire [31:0] wr_data;
    reg  [31:0] rd_data;

    axil_bridge #(.AW(12)) u_axil (
        .clk(clk), .rstn(aresetn),
        .s_axi_awaddr(axi_awaddr[11:0]), .s_axi_awvalid(axi_awvalid), .s_axi_awready(axi_awready),
        .s_axi_wdata(axi_wdata), .s_axi_wvalid(axi_wvalid), .s_axi_wready(axi_wready),
        .s_axi_bresp(axi_bresp), .s_axi_bvalid(axi_bvalid), .s_axi_bready(axi_bready),
        .s_axi_araddr(axi_araddr[11:0]), .s_axi_arvalid(axi_arvalid), .s_axi_arready(axi_arready),
        .s_axi_rdata(axi_rdata), .s_axi_rresp(axi_rresp), .s_axi_rvalid(axi_rvalid), .s_axi_rready(axi_rready),
        .wr_en(wr_en), .wr_addr(wr_addr), .wr_data(wr_data),
        .rd_en(rd_en), .rd_addr(rd_addr), .rd_data(rd_data)
    );

    // ---------------------------------------------------------------- registers
    // Power-on TX driver: TXDIFFCTRL 4'b1000 = 743 mVppd (UG482 table 3-28), no emphasis.
    // TXPOLARITY [11] and RXPOLARITY [12] set (2026-11-26): the pod swaps each lane's P and N (TX at its DC blocks, RX
    // at its mux's common pins) so the lanes run as coupled pairs with no crossing; the GTP inverts both back, so the
    // pattern at the jack and the loopback / sampler bits are unchanged.  sw/dctx.py POD_POLARITY sets the same bits.
    localparam [31:0] GT_CTRL_RESET = 32'h0008_1800;

    reg  [1:0]  r_soft_reset = 2'b00;      // [0] TX, [1] RX, both lanes
    reg         r_mmcm_rst   = 1'b0;       // P2C_CLK MMCM, by hand
    reg         p_lost_clr   = 1'b0;       // software has compared the pattern memories after a lost clock
    reg         p_let_out    = 1'b0;       // ... and has seen the patterns at their place: TX_EN may go up again
    reg         r_tx_en      = 1'b0;       // TX_EN request: low after configuration
    reg         r_tx_force   = 1'b0;       // drive TX_EN without the TX-ready interlock
    reg         r_rx_sel     = 1'b0;       // rev B: S_RX_SEL (S9), RX muxes to the GNSS samplers (0: loopback)
    reg         r_gnss_en    = 1'b0;       // rev B: S_GNSS_EN (S7), the GNSS LNAs on
    reg  [31:0] r_trig_ctrl  = 32'h0020_0001;   // TRIG OUT (S_TRIG, S12): lane 0's pattern start, 32 words (171 ns) wide
    reg         p_alert_clr  = 1'b0;
    reg  [2:0]  r_pat_cfg    = 3'b000;     // {shared, pattern 1 bank, pattern 0 bank}
    reg         pat_cfg_tog  = 1'b0;
    reg         pat_sync_tog = 1'b0;
    reg         p_restart    = 1'b0;       // restart both patterns at the PPS tagger's next frame
    reg  [10:0] r_pat_addr   = 11'd0;      // {pattern, bank, word}
    reg  [3:0]  r_pat_skip   = 4'd0;       // copies that a write leaves alone: {lane 1's reference, lane 0's, lane 1's sent, lane 0's sent}
    reg  [1:0]  r_pat_rsel   = 2'd0;       // the copy that a read shows, in the same order from 0
    reg  [12:0] r_turn [0:1];              // software's note: bits by which each lane's sent copies are turned ...
    reg         r_turn_ok    = 1'b0;       // ... and whether that still holds: any reset or restart of a transmitter clears it
    reg         p_meter      = 1'b0;
    reg         r_pps_fall   = 1'b0;
    reg         p_pps_clr    = 1'b0;
    reg  [31:0] r_gt_ctrl [0:1];
    reg  [25:0] r_drp_cmd [0:1];           // {we, addr[8:0], wdata[15:0]}
    reg  [1:0]  p_drp = 2'b00;
    reg  [1:0]  r_lb_en = 2'b11;
    reg  [1:0]  p_lb_relock = 2'b00, p_lb_clear = 2'b00;
    initial begin
        r_gt_ctrl[0] = GT_CTRL_RESET;  r_gt_ctrl[1] = GT_CTRL_RESET;
        r_drp_cmd[0] = 26'd0;          r_drp_cmd[1] = 26'd0;
        r_turn[0] = 13'd0;             r_turn[1] = 13'd0;
    end

    // pattern memory writes
    wire pat_wr = wr_en && (wr_addr == 12'h050);
    wire we_p0  = pat_wr && !r_pat_addr[10];  // pattern 0: every copy; pattern 1: lane 1's only
    wire places_lost;                         // a transmitter was reset, P2C_CLK's MMCM lost its lock, or the memories were shut by a loss

    wire [1:0] wl_is_lane;
    assign wl_is_lane[0] = (wr_addr[11:8] == 4'h1);
    assign wl_is_lane[1] = (wr_addr[11:8] == 4'h2);
    integer n;
    always @(posedge clk) begin
        p_drp <= 2'b00; p_lb_relock <= 2'b00; p_lb_clear <= 2'b00;
        p_alert_clr <= 1'b0; p_pps_clr <= 1'b0; p_restart <= 1'b0; p_meter <= 1'b0; p_lost_clr <= 1'b0; p_let_out <= 1'b0;
        if (places_lost) r_turn_ok <= 1'b0;
        if (pat_wr || (rd_en && rd_addr == 12'h050)) r_pat_addr <= r_pat_addr + 1'b1;
        if (wr_en && wr_addr[11:8] == 4'h0) begin
            case (wr_addr[7:0])
                8'h08: begin r_soft_reset <= wr_data[1:0]; r_mmcm_rst <= wr_data[4]; p_lost_clr <= wr_data[8]; p_let_out <= wr_data[9]; end
                8'h10: begin
                    r_tx_en     <= wr_data[0];
                    r_tx_force  <= wr_data[1];
                    p_alert_clr <= wr_data[8];
                    r_rx_sel    <= wr_data[16];
                    r_gnss_en   <= wr_data[17];
                end
                8'h40: begin
                    r_pat_cfg   <= wr_data[2:0];
                    pat_cfg_tog <= ~pat_cfg_tog;
                    if (wr_data[8]) pat_sync_tog <= ~pat_sync_tog;
                    p_restart   <= wr_data[9];
                    if (|wr_data[9:8]) r_turn_ok <= 1'b0;
                end
                8'h34: r_trig_ctrl <= wr_data;
                8'h4C: begin r_pat_addr <= wr_data[10:0]; r_pat_skip <= wr_data[15:12]; r_pat_rsel <= wr_data[17:16]; end
                8'h54: begin r_turn[0] <= wr_data[12:0]; r_turn[1] <= wr_data[28:16]; r_turn_ok <= wr_data[31] & ~places_lost; end
                8'h60: p_meter <= 1'b1;
                default: ;
            endcase
        end
        for (n = 0; n < 2; n = n + 1) begin
            if (wr_en && wl_is_lane[n]) begin
                case (wr_addr[7:0])
                    8'h00: r_gt_ctrl[n] <= wr_data;
                    8'h08: begin r_drp_cmd[n] <= {wr_data[31], wr_data[24:16], wr_data[15:0]}; p_drp[n] <= 1'b1; end
                    8'h10: begin
                        r_lb_en[n]     <= wr_data[0];
                        p_lb_relock[n] <= wr_data[4];
                        p_lb_clear[n]  <= wr_data[5];
                    end
                    default: ;
                endcase
            end
        end
        if (wr_en && wr_addr == 12'h300) begin
            r_pps_fall <= wr_data[0];
            p_pps_clr  <= wr_data[8];
        end
    end

    // ---------------------------------------------------------------- GTP core
    wire [1:0]  tx_clk, rx_clk;
    wire [1:0]  tx_fsm_done, rx_fsm_done, txresetdone, rxresetdone, rxprbserr, tx_mmcm_lock;
    wire [W-1:0] txdata [0:1];
    wire [W-1:0] rxdata [0:1];
    wire [2:0]  rxbufstatus [0:1];
    wire [1:0]  txbufstatus [0:1];
    wire [15:0] drpdo [0:1];
    wire [1:0]  drprdy, drpen, drpwe;
    wire [8:0]  drpaddr [0:1];
    wire [15:0] drpdi [0:1];
    wire        pll0lock, pll0refclklost;

    wire [2:0]  txprbssel [0:1];
    wire [2:0]  rxprbssel [0:1];
    wire [1:0]  txprbsforceerr, txpolarity, rxprbscntreset, rxpolarity;
    genvar g;
    generate
        for (g = 0; g < 2; g = g + 1) begin : g_ctl
            cdc_sync #(.W(5)) u_txc (.clk(tx_clk[g]),
                .d({r_gt_ctrl[g][11], r_gt_ctrl[g][9], r_gt_ctrl[g][5:3]}),
                .q({txpolarity[g], txprbsforceerr[g], txprbssel[g]}));
            cdc_sync #(.W(5)) u_rxc (.clk(rx_clk[g]),
                .d({r_gt_ctrl[g][12], r_gt_ctrl[g][10], r_gt_ctrl[g][8:6]}),
                .q({rxpolarity[g], rxprbscntreset[g], rxprbssel[g]}));
        end
    endgenerate

    // the pattern memories are shut before a reset disturbs their read clocks, and when the reference or a transmit clock goes away (mem_gate.v)
    wire       gt_rst_tx, gt_rst_rx, all_tx_ok, all_rx_ok, ref_away, mem_lost_ref, mem_lost_tx, mem_stale, mem_mute;
    wire [1:0] mem_tx_ren, mem_rx_ren;
    mem_gates u_gates (.clk(clk), .req(r_soft_reset), .tx_ready(all_tx_ok), .rx_ready(all_rx_ok), .ref_lost(ref_away), .clear(p_lost_clr), .let_out(p_let_out),
        .always_on(1'b0), .rst({gt_rst_rx, gt_rst_tx}), .lost_ref(mem_lost_ref), .lost_tx(mem_lost_tx), .stale(mem_stale), .mute(mem_mute),
        .tx_clk(tx_clk), .rx_clk(rx_clk), .tx_ren(mem_tx_ren), .rx_ren(mem_rx_ren));

    gtp_core u_gtp (
        .sysclk_in                   (clk),
        .soft_reset_tx_in            (gt_rst_tx),
        .soft_reset_rx_in            (gt_rst_rx),
        .dont_reset_on_data_error_in (1'b1),
        .q0_clk0_gtrefclk_pad_p_in   (refclk0_p),
        .q0_clk0_gtrefclk_pad_n_in   (refclk0_n),
        .q0_clk1_gtrefclk_pad_p_in   (refclk1_p),
        .q0_clk1_gtrefclk_pad_n_in   (refclk1_n),

        // ---- lane 0 (TX0 -> flip-flop A -> RX0)
        .gt0_tx_fsm_reset_done_out (tx_fsm_done[0]),   .gt0_rx_fsm_reset_done_out (rx_fsm_done[0]),
        .gt0_data_valid_in         (1'b1),
        .gt0_txusrclk_out          (),                 .gt0_txusrclk2_out         (tx_clk[0]),
        .gt0_rxusrclk_out          (),                 .gt0_rxusrclk2_out         (rx_clk[0]),
        .gt0_drpaddr_in (drpaddr[0]), .gt0_drpdi_in (drpdi[0]), .gt0_drpdo_out (drpdo[0]),
        .gt0_drpen_in   (drpen[0]),   .gt0_drprdy_out (drprdy[0]), .gt0_drpwe_in (drpwe[0]),
        .gt0_loopback_in           (r_gt_ctrl[0][2:0]),
        .gt0_eyescanreset_in       (r_gt_ctrl[0][14]), .gt0_eyescantrigger_in     (1'b0),
        .gt0_eyescandataerror_out  (),
        .gt0_rxuserrdy_in          (1'b1),             .gt0_txuserrdy_in          (1'b1),
        .gt0_rxdata_out            (rxdata[0]),        .gt0_txdata_in             (txdata[0]),
        .gt0_rxprbserr_out         (rxprbserr[0]),     .gt0_rxprbssel_in          (rxprbssel[0]),
        .gt0_rxprbscntreset_in     (rxprbscntreset[0]),
        .gt0_gtprxp_in (gtp_rxp[0]), .gt0_gtprxn_in (gtp_rxn[0]),
        .gt0_gtptxp_out (gtp_txp[0]), .gt0_gtptxn_out (gtp_txn[0]),
`ifndef RXBUF_BYPASS
        .gt0_rxbufstatus_out       (rxbufstatus[0]),
`endif
`ifndef TXBUF_BYPASS
        .gt0_txbufstatus_out       (txbufstatus[0]),
`else
        .gt0_tx_mmcm_lock_out      (tx_mmcm_lock[0]),
`endif
        .gt0_dmonitorout_out       (),
        .gt0_rxlpmhfhold_in        (1'b0),             .gt0_rxlpmlfhold_in        (1'b0),
        .gt0_rxoutclkfabric_out    (),                 .gt0_txoutclkfabric_out    (),
        .gt0_txoutclkpcs_out       (),
        .gt0_gtrxreset_in          (1'b0),             .gt0_gttxreset_in          (1'b0),
        .gt0_rxlpmreset_in         (1'b0),             .gt0_rxpmareset_in         (r_gt_ctrl[0][13]),
        .gt0_rxpolarity_in         (rxpolarity[0]),    .gt0_txpolarity_in         (txpolarity[0]),
        .gt0_rxresetdone_out       (rxresetdone[0]),   .gt0_txresetdone_out       (txresetdone[0]),
        .gt0_txdiffctrl_in         (r_gt_ctrl[0][19:16]),
        .gt0_txpostcursor_in       (r_gt_ctrl[0][24:20]),
        .gt0_txprecursor_in        (r_gt_ctrl[0][29:25]),
        .gt0_txprbsforceerr_in     (txprbsforceerr[0]), .gt0_txprbssel_in         (txprbssel[0]),

        // ---- lane 1 (TX1 -> flip-flop B -> RX1)
        .gt1_tx_fsm_reset_done_out (tx_fsm_done[1]),   .gt1_rx_fsm_reset_done_out (rx_fsm_done[1]),
        .gt1_data_valid_in         (1'b1),
        .gt1_txusrclk_out          (),                 .gt1_txusrclk2_out         (tx_clk[1]),
        .gt1_rxusrclk_out          (),                 .gt1_rxusrclk2_out         (rx_clk[1]),
        .gt1_drpaddr_in (drpaddr[1]), .gt1_drpdi_in (drpdi[1]), .gt1_drpdo_out (drpdo[1]),
        .gt1_drpen_in   (drpen[1]),   .gt1_drprdy_out (drprdy[1]), .gt1_drpwe_in (drpwe[1]),
        .gt1_loopback_in           (r_gt_ctrl[1][2:0]),
        .gt1_eyescanreset_in       (r_gt_ctrl[1][14]), .gt1_eyescantrigger_in     (1'b0),
        .gt1_eyescandataerror_out  (),
        .gt1_rxuserrdy_in          (1'b1),             .gt1_txuserrdy_in          (1'b1),
        .gt1_rxdata_out            (rxdata[1]),        .gt1_txdata_in             (txdata[1]),
        .gt1_rxprbserr_out         (rxprbserr[1]),     .gt1_rxprbssel_in          (rxprbssel[1]),
        .gt1_rxprbscntreset_in     (rxprbscntreset[1]),
        .gt1_gtprxp_in (gtp_rxp[1]), .gt1_gtprxn_in (gtp_rxn[1]),
        .gt1_gtptxp_out (gtp_txp[1]), .gt1_gtptxn_out (gtp_txn[1]),
`ifndef RXBUF_BYPASS
        .gt1_rxbufstatus_out       (rxbufstatus[1]),
`endif
`ifndef TXBUF_BYPASS
        .gt1_txbufstatus_out       (txbufstatus[1]),
`else
        .gt1_tx_mmcm_lock_out      (tx_mmcm_lock[1]),
`endif
        .gt1_dmonitorout_out       (),
        .gt1_rxlpmhfhold_in        (1'b0),             .gt1_rxlpmlfhold_in        (1'b0),
        .gt1_rxoutclkfabric_out    (),                 .gt1_txoutclkfabric_out    (),
        .gt1_txoutclkpcs_out       (),
        .gt1_gtrxreset_in          (1'b0),             .gt1_gttxreset_in          (1'b0),
        .gt1_rxlpmreset_in         (1'b0),             .gt1_rxpmareset_in         (r_gt_ctrl[1][13]),
        .gt1_rxpolarity_in         (rxpolarity[1]),    .gt1_txpolarity_in         (txpolarity[1]),
        .gt1_rxresetdone_out       (rxresetdone[1]),   .gt1_txresetdone_out       (txresetdone[1]),
        .gt1_txdiffctrl_in         (r_gt_ctrl[1][19:16]),
        .gt1_txpostcursor_in       (r_gt_ctrl[1][24:20]),
        .gt1_txprecursor_in        (r_gt_ctrl[1][29:25]),
        .gt1_txprbsforceerr_in     (txprbsforceerr[1]), .gt1_txprbssel_in         (txprbssel[1]),

        // ---- shared PLL0
        .gt0_pll0reset_out      (), .gt0_pll0outclk_out (), .gt0_pll0outrefclk_out (),
        .gt0_pll0lock_out       (pll0lock),
        .gt0_pll0refclklost_out (pll0refclklost),
        .gt0_pll1outclk_out     (), .gt0_pll1outrefclk_out ()
    );

`ifdef TXBUF_BYPASS
    localparam TXBUF_BYPASSED = 1'b1;
    assign txbufstatus[0] = 2'd0;
    assign txbufstatus[1] = 2'd0;
`else
    localparam TXBUF_BYPASSED = 1'b0;
    assign tx_mmcm_lock = 2'b11;
`endif
`ifdef RXBUF_BYPASS
    localparam RXBUF_BYPASSED = 1'b1;
    assign rxbufstatus[0] = 3'd0;
    assign rxbufstatus[1] = 3'd0;
`else
    localparam RXBUF_BYPASSED = 1'b0;
`endif

    // ---------------------------------------------------------------- PPS front end
    wire       pclk, p2c_locked;
    wire [7:0] pps_samp;
    wire [0:0] mmcm_st;                 // MMCM locked, in clk
    reg  [19:0] mmcm_wd = 20'd0;        // re-reset the MMCM every 8 ms while it is unlocked
    reg         mmcm_auto_rst = 1'b0;
    cdc_sync u_mmcm_st (.clk(clk), .d(p2c_locked), .q(mmcm_st[0]));
    always @(posedge clk) begin
        mmcm_wd       <= mmcm_st[0] ? 20'd0 : mmcm_wd + 1'b1;
        mmcm_auto_rst <= !mmcm_st[0] && (mmcm_wd[19:4] == 16'hFFFF);  // 16 cycles every 2^20
    end
    pps_frontend #(.USE_ISERDES(USE_ISERDES)) u_ppsfe (
        .p2c_clk_p(p2c_clk_p), .p2c_clk_n(p2c_clk_n), .pps_pad(s_pps),
        .mmcm_rst(r_mmcm_rst | mmcm_auto_rst),
        .pclk(pclk), .locked(p2c_locked), .samp(pps_samp));

    wire        pps_fall_p, pps_clr_p;
    wire [31:0] pps_seq, pps_delta;
    wire [63:0] pps_tag;
    wire [60:0] pps_now;
    wire        pps_level, pps_tog;
    cdc_sync  u_pps_fall (.clk(pclk), .d(r_pps_fall), .q(pps_fall_p));
    cdc_pulse u_pps_clr  (.src_clk(clk), .src_pulse(p_pps_clr), .dst_clk(pclk), .dst_pulse(pps_clr_p));
    wire [8:0]  frame_n;
    wire        frame;
    pps_tagger #(.HOLDOFF(PPS_HOLDOFF), .FRAME(FRAME)) u_pps (
        .clk(pclk), .samp(pps_samp), .falling(pps_fall_p), .clear(pps_clr_p),
        .seq(pps_seq), .tag(pps_tag), .delta(pps_delta), .now(pps_now),
        .level(pps_level), .edge_tog(pps_tog), .frame_n(frame_n), .frame(frame));

    // PAT_CTRL[9]: both patterns restart at one cycle of the tagger's frame, so that they start near its beginning and need
    // turning by a few bits only
    wire        restart_p;
    reg         restart_due = 1'b0, pat_frame_tog = 1'b0;
    cdc_pulse u_restart (.src_clk(clk), .src_pulse(p_restart), .dst_clk(pclk), .dst_pulse(restart_p));
    always @(posedge pclk) begin
        if (restart_p) restart_due <= 1'b1;
        else if (restart_due && frame_n == RESTART_AT) begin restart_due <= 1'b0; pat_frame_tog <= ~pat_frame_tog; end
    end

    wire [31:0] s_pps_seq, s_pps_delta;
    wire [63:0] s_pps_tag;
    wire [60:0] s_pps_now;
    wire        s_pps_level;
    cdc_snapshot #(.W(32 + 32 + 64 + 61 + 1)) u_pps_snap (
        .src_clk(pclk), .src_d({pps_level, pps_now, pps_tag, pps_delta, pps_seq}),
        .dst_clk(clk),  .dst_q({s_pps_level, s_pps_now, s_pps_tag, s_pps_delta, s_pps_seq}));

    // ---------------------------------------------------------------- per lane
    // Lane 0 plays pattern 0 from a one-pattern memory; lane 1 plays pattern 1,
    // or pattern 0 when shared, from a two-pattern memory. A pattern write goes
    // to each copy that holds that pattern (transmit and reference), except those that PAT_ADDR[15:12] skips.
    wire [IW+1:0] tx_raddr [0:1];
    wire [W-1:0]  tx_rdata [0:1];
    wire [2:0]    arm_cfg [0:1];        // lane 0 (master) -> lane 1
    wire [1:0]    arm_tog;
    wire [2:0]    act_cfg [0:1];
    wire [IW-1:0] tx_idx [0:1];
    wire [1:0]    tx_bank, tx_pat, tx_pend;
    wire [31:0]   tx_cnt [0:1];
    wire [IW-1:0] cap_idx [0:1];
    wire [1:0]    cap_bank, cap_pat;
    wire [31:0]   cap_cnt [0:1];
    wire [3:0]    cap_n [0:1];

    // status as seen from the AXI clock
    wire [2:0]    s_act_cfg [0:1];
    wire [1:0]    s_tx_pend, s_tx_bank, s_tx_pat, s_cap_bank, s_cap_pat;
    wire [IW-1:0] s_tx_idx [0:1];
    wire [31:0]   s_tx_cnt [0:1];
    wire [IW-1:0] s_cap_idx [0:1];
    wire [31:0]   s_cap_cnt [0:1];
    wire [3:0]    s_cap_n [0:1];
    wire [2:0]    s_lb_state [0:1];
    wire [1:0]    s_lb_locked, s_lb_inv, s_lb_unlocked, s_lb_ready;
    wire [12:0]   s_lb_align [0:1];
    wire [7:0]    s_lb_matches [0:1];
    wire [31:0]   s_lb_err [0:1];
    wire [47:0]   s_lb_words [0:1];
    wire [31:0]   s_lb_errw [0:1];
    wire [15:0]   s_lb_losses [0:1];
    wire [15:0]   s_lb_attempts [0:1];
    wire [31:0]   s_prbserr [0:1];
    wire [W-1:0]  s_rx_live [0:1];
    wire [15:0]   drp_rdata [0:1];
    wire [1:0]    drp_busy, drp_timeout;
    wire [8:0]    st_gt [0:1];
    reg  [1:0]    tx_mark = 2'b00;      // each in its lane's transmit clock: changes at each start of its pattern
    wire [1:0]    rx_mark;              // each in its lane's receive clock (lb_checker.v)
    wire [W-1:0]  pat_q [0:3];          // the four copies of the pattern memory, at PAT_ADDR

    generate
        for (g = 0; g < 2; g = g + 1) begin : g_lane
            // ---- transmit
            pat_player #(.W(W), .NW(NW), .IW(IW), .OWN(g), .MASTER(g == 0)) u_play (
                .clk(tx_clk[g]),
                .cfg(r_pat_cfg), .cfg_tog(pat_cfg_tog), .sync_tog(pat_sync_tog), .frame_tog(pat_frame_tog),
                .arm_cfg(arm_cfg[g]), .arm_tog(arm_tog[g]),
                .m_arm_cfg(arm_cfg[0]), .m_arm_tog(arm_tog[0]),
                .raddr(tx_raddr[g]), .rdata(tx_rdata[g]), .txdata(txdata[g]),
                .act_cfg(act_cfg[g]), .tx_idx(tx_idx[g]), .tx_bank(tx_bank[g]), .tx_pat(tx_pat[g]),
                .tx_cnt(tx_cnt[g]), .pending(tx_pend[g]),
                .pps_tog(pps_tog),
                .cap_idx(cap_idx[g]), .cap_bank(cap_bank[g]), .cap_pat(cap_pat[g]),
                .cap_cnt(cap_cnt[g]), .cap_n(cap_n[g]));
            always @(posedge tx_clk[g]) if (tx_idx[g] == {IW{1'b0}}) tx_mark[g] <= ~tx_mark[g];

            cdc_snapshot #(.W(3 + 1 + IW + 1 + 1 + 32 + IW + 1 + 1 + 32 + 4)) u_tx_snap (
                .src_clk(tx_clk[g]),
                .src_d({act_cfg[g], tx_pend[g], tx_idx[g], tx_bank[g], tx_pat[g], tx_cnt[g],
                        cap_idx[g], cap_bank[g], cap_pat[g], cap_cnt[g], cap_n[g]}),
                .dst_clk(clk),
                .dst_q({s_act_cfg[g], s_tx_pend[g], s_tx_idx[g], s_tx_bank[g], s_tx_pat[g], s_tx_cnt[g],
                        s_cap_idx[g], s_cap_bank[g], s_cap_pat[g], s_cap_cnt[g], s_cap_n[g]}));

            // ---- receive: the reference follows what the transmitter plays
            wire [2:0]    rx_cfg;
            reg  [2:0]    rx_cfg_d = 3'b000;
            wire          rx_ready, lb_en, lb_relock_p, lb_clear_p;
            wire [IW-1:0] ref_addr;
            wire [W-1:0]  ref_data;
            wire          ref_sel  = (g == 0) ? 1'b0 : !rx_cfg[2];
            wire          ref_bank = ref_sel ? rx_cfg[1] : rx_cfg[0];
            cdc_sync #(.W(3)) u_rxcfg (.clk(rx_clk[g]), .d(act_cfg[g]), .q(rx_cfg));
            wire          rx_fsm_s, rx_rstdone_s;    // synchronised separately, then combined
            cdc_sync #(.W(3)) u_rxst  (.clk(rx_clk[g]), .d({r_lb_en[g], rx_fsm_done[g], rxresetdone[g]}),
                                       .q({lb_en, rx_fsm_s, rx_rstdone_s}));
            assign rx_ready = rx_fsm_s & rx_rstdone_s;
            cdc_pulse u_relock (.src_clk(clk), .src_pulse(p_lb_relock[g]), .dst_clk(rx_clk[g]), .dst_pulse(lb_relock_p));
            cdc_pulse u_clear  (.src_clk(clk), .src_pulse(p_lb_clear[g]),  .dst_clk(rx_clk[g]), .dst_pulse(lb_clear_p));
            always @(posedge rx_clk[g]) rx_cfg_d <= rx_cfg;
            wire cfg_changed = (rx_cfg != rx_cfg_d);

            wire tx_ren = mem_tx_ren[g], rx_ren = mem_rx_ren[g];        // each in its own read clock's domain
            if (g == 0) begin : g_mem0
                pat_ram #(.W(W), .NW(NW), .NPAT(1)) u_txram (
                    .wclk(clk), .we(we_p0 & ~r_pat_skip[0]), .waddr(r_pat_addr[9:0]), .wdata(wr_data[W-1:0]), .wq(pat_q[0]),
                    .rclk(tx_clk[g]), .ren(tx_ren), .raddr(tx_raddr[g][9:0]), .rdata(tx_rdata[g]));
                pat_ram #(.W(W), .NW(NW), .NPAT(1)) u_rxram (
                    .wclk(clk), .we(we_p0 & ~r_pat_skip[2]), .waddr(r_pat_addr[9:0]), .wdata(wr_data[W-1:0]), .wq(pat_q[2]),
                    .rclk(rx_clk[g]), .ren(rx_ren), .raddr({ref_bank, ref_addr}), .rdata(ref_data));
            end else begin : g_mem1
                pat_ram #(.W(W), .NW(NW), .NPAT(2)) u_txram (
                    .wclk(clk), .we(pat_wr & ~r_pat_skip[1]), .waddr(r_pat_addr), .wdata(wr_data[W-1:0]), .wq(pat_q[1]),
                    .rclk(tx_clk[g]), .ren(tx_ren), .raddr(tx_raddr[g]), .rdata(tx_rdata[g]));
                pat_ram #(.W(W), .NW(NW), .NPAT(2)) u_rxram (
                    .wclk(clk), .we(pat_wr & ~r_pat_skip[3]), .waddr(r_pat_addr), .wdata(wr_data[W-1:0]), .wq(pat_q[3]),
                    .rclk(rx_clk[g]), .ren(rx_ren), .raddr({ref_sel, ref_bank, ref_addr}), .rdata(ref_data));
            end

            wire [2:0]  lb_state;
            wire        lb_locked, lb_inv, lb_unlocked;
            wire [12:0] lb_align;
            wire [7:0]  lb_matches;
            wire [31:0] lb_err, lb_errw;
            wire [47:0] lb_words;
            wire [15:0] lb_losses, lb_attempts;
            wire [W-1:0] rx_live;
            lb_checker #(.W(W), .NW(NW), .IW(IW)) u_chk (
                .clk(rx_clk[g]), .rx_ready(rx_ready), .enable(lb_en),
                .relock(lb_relock_p | cfg_changed), .clear(lb_clear_p),
                .rxdata(rxdata[g]), .ref_addr(ref_addr), .ref_data(ref_data),
                .st_state(lb_state), .st_locked(lb_locked), .st_inv(lb_inv), .st_unlocked(lb_unlocked),
                .st_align(lb_align), .st_matches(lb_matches), .st_err_bits(lb_err),
                .st_words(lb_words), .st_err_words(lb_errw), .st_losses(lb_losses),
                .st_attempts(lb_attempts), .st_rx_live(rx_live), .mark(rx_mark[g]));

            // the GTP's own PRBS checker (GT_CTRL RXPRBSSEL): words flagged
            reg [31:0] prbserr_words = 32'd0;
            reg        prbserr_r = 1'b0;
            always @(posedge rx_clk[g]) begin
                prbserr_r <= rxprbserr[g];
                if (lb_clear_p) prbserr_words <= 32'd0;
                else if (prbserr_r && prbserr_words != 32'hFFFFFFFF) prbserr_words <= prbserr_words + 1'b1;
            end

            cdc_snapshot #(.W(3 + 4 + 13 + 8 + 32 + 48 + 32 + 16 + 16 + 32 + W)) u_rx_snap (
                .src_clk(rx_clk[g]),
                .src_d({lb_state, lb_locked, lb_inv, lb_unlocked, rx_ready, lb_align, lb_matches,
                        lb_err, lb_words, lb_errw, lb_losses, lb_attempts, prbserr_words, rx_live}),
                .dst_clk(clk),
                .dst_q({s_lb_state[g], s_lb_locked[g], s_lb_inv[g], s_lb_unlocked[g], s_lb_ready[g],
                        s_lb_align[g], s_lb_matches[g], s_lb_err[g], s_lb_words[g], s_lb_errw[g],
                        s_lb_losses[g], s_lb_attempts[g], s_prbserr[g], s_rx_live[g]}));

            // ---- DRP and GT status
            drp_bridge u_drp (
                .clk(clk), .start(p_drp[g]),
                .we(r_drp_cmd[g][25]), .addr(r_drp_cmd[g][24:16]), .wdata(r_drp_cmd[g][15:0]),
                .rdata(drp_rdata[g]), .busy(drp_busy[g]), .timeout(drp_timeout[g]),
                .drpaddr(drpaddr[g]), .drpdi(drpdi[g]), .drpen(drpen[g]), .drpwe(drpwe[g]),
                .drpdo(drpdo[g]), .drprdy(drprdy[g]));

            cdc_sync #(.W(9)) u_st (.clk(clk),
                .d({txbufstatus[g], rxbufstatus[g], rxresetdone[g], txresetdone[g], rx_fsm_done[g], tx_fsm_done[g]}),
                .q(st_gt[g]));
        end
    endgenerate

    // ---------------------------------------------------------------- clocks
    wire [31:0] freq_tx [0:1];
    wire [31:0] freq_rx [0:1];
    wire [31:0] freq_p2c;
    generate
        for (g = 0; g < 2; g = g + 1) begin : g_freq
            freq_counter #(.GATE_LOG2(GATE_LOG2)) u_ftx (.ref_clk(clk), .meas_clk(tx_clk[g]), .count(freq_tx[g]));
            freq_counter #(.GATE_LOG2(GATE_LOG2)) u_frx (.ref_clk(clk), .meas_clk(rx_clk[g]), .count(freq_rx[g]));
        end
    endgenerate
    freq_counter #(.GATE_LOG2(GATE_LOG2)) u_fp2c (.ref_clk(clk), .meas_clk(pclk), .count(freq_p2c));

    // ---------------------------------------------------------------- REF_MON (S8) and TRIG OUT (S12)
    wire [31:0] refmon_gate, refmon_pps, refmon_total;
    wire        refmon_present;
    wire        tx0_start = (tx_idx[0] == {IW{1'b0}});
    // REF_MON clocks its own counter (refmon_trig.v): 125 MHz in flight, too fast to sample in FCLK0
    wire refmon_clk;
    BUFG u_refmon_bufg (.I(s_ref_mon), .O(refmon_clk));
    refmon_trig #(.GATE_LOG2(GATE_LOG2)) u_refmon (
        .clk(clk), .ref_clk(refmon_clk), .pps_tog(pps_tog),
        .gate_count(refmon_gate), .pps_count(refmon_pps), .pps_total(refmon_total), .present(refmon_present),
        .tx_clk(tx_clk[0]), .tx_start(tx0_start), .ctrl(r_trig_ctrl), .frame(frame), .trig(s_trig));

    wire [3:0] pll_st;
    cdc_sync #(.W(4)) u_pll_st (.clk(clk), .d({tx_mmcm_lock, pll0refclklost, pll0lock}), .q(pll_st));
    wire tx_ready = pll_st[0] & st_gt[0][0] & st_gt[1][0];
    assign all_tx_ok = tx_ready & pll_st[2] & pll_st[3];                    // and both TX MMCMs locked
    assign all_rx_ok = pll_st[0] & st_gt[0][1] & st_gt[1][1];
    assign ref_away  = pll_st[1];                                           // the lock bit stays up without a reference (seen on a Brain-1)

    // ---------------------------------------------------------------- where the patterns start (start_meter.v)
    // what each lane sends (its word 0) and what comes back (the receive counter's 0, to be read with LB_STAT's alignment)
    assign places_lost = !all_tx_ok | gt_rst_tx | !mmcm_st[0] | mem_lost_ref | mem_lost_tx;
    wire         meter_busy;
    wire [31:0]  meter_frames, meter_t;
    wire [127:0] meter_r, meter_f, meter_e;
    start_meter #(.N(4)) u_meter (
        .clk(clk), .frame(frame), .mark({rx_mark, tx_mark}), .latch(p_meter), .busy(meter_busy),
        .frames(meter_frames), .t(meter_t), .sum_r(meter_r), .sum_f(meter_f), .edges(meter_e));

    // which build this is: the time of its bitstream (constraints/dctx_impl.xdc).  The wiring inside decides by how much the
    // meter's readings are off, so sw/dctx.py keeps one reference a build
    wire [31:0]  build;
    USR_ACCESSE2 u_build (.CFGCLK(), .DATA(build), .DATAVALID());

    // ---------------------------------------------------------------- S lines
    wire alert_s, spare_s, alert_sticky;
    wire [15:0] alert_count;
    cdc_sync  u_sl (.clk(clk), .d(s_pps_f9p), .q(spare_s));   // the F9P's PPS level
    alert_mon u_alert (.clk(clk), .alert_n(s_alert_n), .clear(p_alert_clr), .level(alert_s), .sticky(alert_sticky), .count(alert_count));
    reg        tx_en_q = 1'b0;
    // low as well from a lost clock until software has seen the patterns at their place again (mem_gate.v): one clock after the mark
    always @(posedge clk) tx_en_q <= r_tx_en & (r_tx_force | (tx_ready & ~mem_mute));
    assign s_tx_en = tx_en_q;
    assign s_rx_sel  = r_rx_sel;
    assign s_gnss_en = r_gnss_en;

    // ---------------------------------------------------------------- readback
    wire [8:0] pat_stat = {(s_act_cfg[0] != r_pat_cfg) || (s_act_cfg[1] != r_pat_cfg) || s_tx_pend[0] || s_tx_pend[1],
                           s_tx_pend[1], s_act_cfg[1], s_tx_pend[0], s_act_cfg[0]};
    wire       rl = rd_addr[9];          // 0x100-0x1FF lane 0, 0x200-0x2FF lane 1
    always @(*) begin
        rd_data = 32'd0;
        case (rd_addr[11:8])
        4'h0: case (rd_addr[7:0])
            8'h00: rd_data = ID;
            8'h04: rd_data = {VERSION, USE_ISERDES[0], 1'b0, RXBUF_BYPASSED, TXBUF_BYPASSED,
                              RXOUT_DIV[3:0], LINE_RATE_MBPS[15:0]};
            8'h08: rd_data = {27'd0, r_mmcm_rst, 2'd0, r_soft_reset};
            8'h0C: rd_data = {17'd0, mem_mute, mem_lost_tx, mem_stale, mem_lost_ref, refmon_present, pll_st[3:2], spare_s, alert_sticky, alert_s, s_tx_en, tx_ready,
                              mmcm_st[0], pll_st[1:0]};
            8'h10: rd_data = {14'd0, r_gnss_en, r_rx_sel, 14'd0, r_tx_force, r_tx_en};
            8'h14: rd_data = {16'd0, alert_count};
            8'h18: rd_data = freq_tx[0];
            8'h1C: rd_data = freq_tx[1];
            8'h20: rd_data = freq_rx[0];
            8'h24: rd_data = freq_rx[1];
            8'h28: rd_data = freq_p2c;
            8'h2C: rd_data = 32'd1 << GATE_LOG2;
            8'h30: rd_data = FCLK_HZ;
            8'h34: rd_data = r_trig_ctrl;
            8'h38: rd_data = refmon_gate;
            8'h40: rd_data = {29'd0, r_pat_cfg};
            8'h44: rd_data = {23'd0, pat_stat};
            8'h48: rd_data = {16'd0, 6'd20, 10'd300};
            8'h4C: rd_data = {14'd0, r_pat_rsel, r_pat_skip, 1'b0, r_pat_addr};
            8'h50: rd_data = {12'd0, pat_q[r_pat_rsel]};
            8'h54: rd_data = {r_turn_ok, 2'd0, r_turn[1], 3'd0, r_turn[0]};
            8'h58: rd_data = build;
            8'h60: rd_data = {31'd0, meter_busy};
            8'h64: rd_data = meter_frames;
            8'h68: rd_data = meter_t;
            8'h70, 8'h80, 8'h90, 8'hA0: rd_data = meter_r[32*(rd_addr[7:4] - 4'd7) +: 32];
            8'h74, 8'h84, 8'h94, 8'hA4: rd_data = meter_f[32*(rd_addr[7:4] - 4'd7) +: 32];
            8'h78, 8'h88, 8'h98, 8'hA8: rd_data = meter_e[32*(rd_addr[7:4] - 4'd7) +: 32];
            default: rd_data = 32'd0;
            endcase
        4'h1, 4'h2: case (rd_addr[7:0])
            8'h00: rd_data = r_gt_ctrl[rl];
            8'h04: rd_data = {23'd0, st_gt[rl]};
            8'h0C: rd_data = {drp_busy[rl], drp_timeout[rl], 14'd0, drp_rdata[rl]};
            8'h10: rd_data = {31'd0, r_lb_en[rl]};
            8'h14: rd_data = {3'd0, s_lb_align[rl], s_lb_matches[rl], 1'b0, s_lb_ready[rl],
                              s_lb_unlocked[rl], s_lb_inv[rl], s_lb_locked[rl], s_lb_state[rl]};
            8'h18: rd_data = s_lb_err[rl];
            8'h1C: rd_data = s_lb_words[rl][31:0];
            8'h20: rd_data = {16'd0, s_lb_words[rl][47:32]};
            8'h24: rd_data = s_lb_errw[rl];
            8'h28: rd_data = {s_lb_attempts[rl], s_lb_losses[rl]};
            8'h2C: rd_data = {12'd0, s_rx_live[rl]};
            8'h30: rd_data = s_prbserr[rl];
            8'h34: rd_data = {16'd0, s_tx_pend[rl], s_act_cfg[rl], s_tx_pat[rl], s_tx_bank[rl], 1'b0, s_tx_idx[rl]};
            8'h38: rd_data = s_tx_cnt[rl];
            default: rd_data = 32'd0;
            endcase
        4'h3: case (rd_addr[7:0])
            8'h00: rd_data = {31'd0, r_pps_fall};
            8'h04: rd_data = {29'd0, mmcm_st[0], USE_ISERDES[0], s_pps_level};
            8'h08: rd_data = s_pps_seq;
            8'h0C: rd_data = s_pps_tag[31:0];
            8'h10: rd_data = s_pps_tag[63:32];
            8'h14: rd_data = s_pps_delta;
            8'h18: rd_data = s_pps_now[31:0];
            8'h1C: rd_data = {3'd0, s_pps_now[60:32]};
            8'h20: rd_data = {s_cap_n[0], 14'd0, s_cap_pat[0], s_cap_bank[0], 3'd0, s_cap_idx[0]};
            8'h24: rd_data = s_cap_cnt[0];
            8'h28: rd_data = {s_cap_n[1], 14'd0, s_cap_pat[1], s_cap_bank[1], 3'd0, s_cap_idx[1]};
            8'h2C: rd_data = s_cap_cnt[1];
            8'h30: rd_data = refmon_pps;
            8'h34: rd_data = refmon_total;
            default: rd_data = 32'd0;
            endcase
        default: rd_data = 32'd0;
        endcase
    end

    // ---------------------------------------------------------------- LEDs (bank 13, Port A's VIO)
    reg [26:0] beat = 27'd0;
    reg [23:0] pps_led = 24'd0;
    reg [31:0] seq_d = 32'd0;
    always @(posedge clk) begin
        beat  <= beat + 1'b1;
        seq_d <= s_pps_seq;
        if (s_pps_seq != seq_d) pps_led <= 24'hFFFFFF;          // ~130 ms flash per PPS
        else if (pps_led != 0)  pps_led <= pps_led - 1'b1;
    end
    assign led[0] = beat[26];                 // alive, ~1 Hz
    assign led[1] = pll_st[0];                // GTP PLL0 locked to REFCLK
    assign led[2] = mmcm_st[0];               // P2C_CLK MMCM locked
    assign led[3] = s_lb_locked[0];           // lane 0 loopback locked
    assign led[4] = s_lb_locked[1];           // lane 1 loopback locked
    assign led[5] = s_tx_en;                  // TX_EN driven high
    assign led[6] = alert_sticky;             // the pod has pulled ALERT_N low
    assign led[7] = pps_led != 0;             // PPS seen
endmodule
`default_nettype wire
