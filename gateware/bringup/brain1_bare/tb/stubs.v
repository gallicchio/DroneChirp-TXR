// stubs.v - simple stand-ins for the Xilinx cells and the two generated blocks, to run the bench build's whole top level
// in Icarus Verilog.  They show the register map, the test logic and the data path; nothing about the real GTP or timing.
`timescale 1ps/1fs
`default_nettype none
module BUFG (input wire I, output wire O);  assign O = I; endmodule
module BUFIO (input wire I, output wire O); assign O = I; endmodule
module BUFR #(parameter BUFR_DIVIDE = "BYPASS", SIM_DEVICE = "7SERIES") (input wire I, CE, CLR, output wire O); assign O = I; endmodule
module IBUFDS (input wire I, IB, output wire O); assign O = I; endmodule
module USR_ACCESSE2 (output wire CFGCLK, output wire [31:0] DATA, output wire DATAVALID); assign DATA = 32'h5EED0001; endmodule
module IBUF (input wire I, output wire O);  assign O = I; endmodule
module LUT1 #(parameter [1:0] INIT = 2'b10) (input wire I0, output wire O); assign O = INIT[I0]; endmodule
module OBUFT (input wire I, T, output wire O); assign O = T ? 1'bz : I; endmodule
module ODDR #(parameter DDR_CLK_EDGE = "SAME_EDGE") (input wire C, CE, D1, D2, R, S, output reg Q);
    reg d2 = 0;
    always @(posedge C) begin Q <= D1; d2 <= D2; end
    always @(negedge C) Q <= d2;
endmodule
// clock makers: period from the parameters, phase from the input at lock
module PLLE2_BASE #(parameter real CLKIN1_PERIOD = 5.333, parameter integer DIVCLK_DIVIDE = 1, CLKFBOUT_MULT = 5, CLKOUT0_DIVIDE = 8)
   (input wire CLKIN1, CLKFBIN, PWRDWN, RST, output wire CLKFBOUT, output reg CLKOUT0, output wire CLKOUT1, CLKOUT2, CLKOUT3, CLKOUT4, CLKOUT5, output reg LOCKED);
    // out = in x M / (D x O0): made from the measured input period, once locked.  It locks at every 16th input clock only, so that it always
    // comes back with the same phase against gtp_stub.v's time base: on the board the transceivers' reference IS this clock
    realtime t0, per; integer n = 0; reg [3:0] m = 0;
    initial begin CLKOUT0 = 0; LOCKED = 0; end
    always @(posedge CLKIN1) m <= m + 1;
    always @(posedge CLKIN1 or posedge RST)
        if (RST) begin n = 0; LOCKED <= 0; end
        else if (n < 100 && (n > 0 || m == 0)) begin n = n + 1; if (n == 1) t0 = $realtime; if (n == 100) per = ($realtime - t0) / 99.0; end
    always begin wait (n == 100 && !RST); #(per * DIVCLK_DIVIDE * CLKOUT0_DIVIDE / (2.0 * CLKFBOUT_MULT)) CLKOUT0 = ~CLKOUT0; LOCKED = 1; end
endmodule
module MMCME2_BASE #(parameter BANDWIDTH = "OPTIMIZED", parameter real CLKIN1_PERIOD = 8.533, CLKFBOUT_MULT_F = 8.0, CLKOUT0_DIVIDE_F = 2.0,
        parameter integer DIVCLK_DIVIDE = 1, CLKOUT1_DIVIDE = 8, CLKOUT2_DIVIDE = 8, parameter STARTUP_WAIT = "FALSE")
   (input wire CLKIN1, CLKFBIN, PWRDWN, RST, output wire CLKFBOUT, CLKFBOUTB, output reg CLKOUT0, output wire CLKOUT0B,
    output reg CLKOUT1, output wire CLKOUT1B, output wire CLKOUT2, output wire CLKOUT2B, CLKOUT3, CLKOUT3B, CLKOUT4, CLKOUT5, CLKOUT6, output reg LOCKED);
    integer n = 0, k; realtime last, per;
    initial begin CLKOUT0 = 0; CLKOUT1 = 0; LOCKED = 0; end
    assign CLKOUT2 = CLKOUT1;
    always @(posedge CLKIN1 or posedge RST)
        if (RST) begin n = 0; LOCKED <= 0; end
        else begin per = $realtime - last; last = $realtime; if (n < 20) n = n + 1; else LOCKED <= 1; end
    always @(posedge CLKIN1) if (n > 5) begin       // four fast periods and one slow one per input period
        CLKOUT0 = 1; CLKOUT1 = 1;
        for (k = 1; k < 8; k = k + 1) begin #(per / 8.0 - 0.6) CLKOUT0 = ~k[0]; if (k == 4) CLKOUT1 = 0; end
    end
endmodule
module ISERDESE2 #(parameter INTERFACE_TYPE = "", DATA_RATE = "", SERDES_MODE = "", IOBDELAY = "", OFB_USED = "", DYN_CLKDIV_INV_EN = "",
        DYN_CLK_INV_EN = "", parameter integer DATA_WIDTH = 8, NUM_CE = 1)
   (input wire D, DDLY, OFB, CLK, CLKB, CLKDIV, CLKDIVP, OCLK, OCLKB, CE1, CE2, RST, BITSLIP, DYNCLKDIVSEL, DYNCLKSEL, SHIFTIN1, SHIFTIN2,
    output reg Q1, Q2, Q3, Q4, Q5, Q6, Q7, Q8, output wire O, SHIFTOUT1, SHIFTOUT2);
    reg [7:0] sh = 0;                               // sh[0] the latest
    assign O = D;
    always @(CLK) sh = {sh[6:0], D};
    always @(posedge CLKDIV) #100 {Q8, Q7, Q6, Q5, Q4, Q3, Q2, Q1} = RST ? 8'd0 : sh;
endmodule

module ps_wrapper (inout wire [14:0] DDR_addr, inout wire [2:0] DDR_ba, inout wire DDR_cas_n, DDR_ck_n, DDR_ck_p, DDR_cke, DDR_cs_n,
    inout wire [3:0] DDR_dm, inout wire [31:0] DDR_dq, inout wire [3:0] DDR_dqs_n, DDR_dqs_p, inout wire DDR_odt, DDR_ras_n, DDR_reset_n, DDR_we_n,
    FIXED_IO_ddr_vrn, FIXED_IO_ddr_vrp, inout wire [53:0] FIXED_IO_mio, inout wire FIXED_IO_ps_clk, FIXED_IO_ps_porb, FIXED_IO_ps_srstb,
    output reg fclk, output reg aresetn,
    output reg [31:0] M_AXI_REG_awaddr, output wire [2:0] M_AXI_REG_awprot, output reg M_AXI_REG_awvalid, input wire M_AXI_REG_awready,
    output reg [31:0] M_AXI_REG_wdata, output wire [3:0] M_AXI_REG_wstrb, output reg M_AXI_REG_wvalid, input wire M_AXI_REG_wready,
    input wire [1:0] M_AXI_REG_bresp, input wire M_AXI_REG_bvalid, output reg M_AXI_REG_bready,
    output reg [31:0] M_AXI_REG_araddr, output wire [2:0] M_AXI_REG_arprot, output reg M_AXI_REG_arvalid, input wire M_AXI_REG_arready,
    input wire [31:0] M_AXI_REG_rdata, input wire [1:0] M_AXI_REG_rresp, input wire M_AXI_REG_rvalid, output reg M_AXI_REG_rready);
    initial begin fclk = 0; aresetn = 0; M_AXI_REG_awvalid = 0; M_AXI_REG_wvalid = 0; M_AXI_REG_bready = 1; M_AXI_REG_arvalid = 0; M_AXI_REG_rready = 1;
                  #200000 aresetn = 1; end
    parameter real HALF = 3996.2;                  // no whole ratio to P2C_CLK: 400.38 samples in two patterns
    always #(HALF) fclk = ~fclk;
    task wr(input [31:0] a, input [31:0] d); begin
        @(posedge fclk); M_AXI_REG_awaddr <= a; M_AXI_REG_awvalid <= 1; M_AXI_REG_wdata <= d; M_AXI_REG_wvalid <= 1;
        fork begin : aw forever begin @(posedge fclk); if (M_AXI_REG_awready) begin M_AXI_REG_awvalid <= 0; disable aw; end end end
             begin : ww forever begin @(posedge fclk); if (M_AXI_REG_wready)  begin M_AXI_REG_wvalid  <= 0; disable ww; end end end join
        while (!M_AXI_REG_bvalid) @(posedge fclk); @(posedge fclk); end endtask
    task rd(input [31:0] a, output [31:0] d); begin
        @(posedge fclk); M_AXI_REG_araddr <= a; M_AXI_REG_arvalid <= 1;
        begin : ar forever begin @(posedge fclk); if (M_AXI_REG_arready) begin M_AXI_REG_arvalid <= 0; disable ar; end end end
        while (!M_AXI_REG_rvalid) @(posedge fclk); d = M_AXI_REG_rdata; @(posedge fclk); end endtask
endmodule
