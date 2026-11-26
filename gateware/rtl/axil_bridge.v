// Copied unchanged from Quantum-FPGA/Brain-1_Jason/rtl/axil_bridge.v (the bench design, proven on hardware 2026-11-20/22).
// axil_bridge.v - minimal AXI4-Lite slave that exposes a simple register bus.
//
//   write:  wr_en pulses for one cycle with wr_addr / wr_data valid.
//   read :  rd_en pulses for one cycle with rd_addr valid; the register file
//           must drive rd_data combinationally from rd_addr in that cycle.
//
// Byte strobes are ignored: software always writes whole 32-bit words.
`default_nettype none
module axil_bridge #(
    parameter AW = 12
) (
    input  wire          clk,
    input  wire          rstn,

    input  wire [AW-1:0] s_axi_awaddr,
    input  wire          s_axi_awvalid,
    output reg           s_axi_awready = 1'b0,
    input  wire [31:0]   s_axi_wdata,
    input  wire          s_axi_wvalid,
    output reg           s_axi_wready = 1'b0,
    output wire [1:0]    s_axi_bresp,
    output reg           s_axi_bvalid = 1'b0,
    input  wire          s_axi_bready,
    input  wire [AW-1:0] s_axi_araddr,
    input  wire          s_axi_arvalid,
    output reg           s_axi_arready = 1'b0,
    output reg  [31:0]   s_axi_rdata = 32'd0,
    output wire [1:0]    s_axi_rresp,
    output reg           s_axi_rvalid = 1'b0,
    input  wire          s_axi_rready,

    output reg           wr_en = 1'b0,
    output reg  [AW-1:0] wr_addr = {AW{1'b0}},
    output reg  [31:0]   wr_data = 32'd0,
    output reg           rd_en = 1'b0,
    output reg  [AW-1:0] rd_addr = {AW{1'b0}},
    input  wire [31:0]   rd_data
);
    assign s_axi_bresp = 2'b00;
    assign s_axi_rresp = 2'b00;

    always @(posedge clk) begin
        s_axi_awready <= 1'b0;
        s_axi_wready  <= 1'b0;
        s_axi_arready <= 1'b0;
        wr_en         <= 1'b0;
        rd_en         <= 1'b0;

        // write: accept address and data together
        if (s_axi_awvalid && s_axi_wvalid && !s_axi_bvalid && !s_axi_awready) begin
            s_axi_awready <= 1'b1;
            s_axi_wready  <= 1'b1;
            wr_en         <= 1'b1;
            wr_addr       <= s_axi_awaddr;
            wr_data       <= s_axi_wdata;
            s_axi_bvalid  <= 1'b1;
        end
        if (s_axi_bvalid && s_axi_bready) s_axi_bvalid <= 1'b0;

        // read: one cycle to present the address, next cycle capture the data
        if (s_axi_arvalid && !s_axi_rvalid && !rd_en && !s_axi_arready) begin
            s_axi_arready <= 1'b1;
            rd_en         <= 1'b1;
            rd_addr       <= s_axi_araddr;
        end
        if (rd_en) begin
            s_axi_rdata  <= rd_data;
            s_axi_rvalid <= 1'b1;
        end
        if (s_axi_rvalid && s_axi_rready) s_axi_rvalid <= 1'b0;

        if (!rstn) begin
            s_axi_awready <= 1'b0;
            s_axi_wready  <= 1'b0;
            s_axi_bvalid  <= 1'b0;
            s_axi_arready <= 1'b0;
            s_axi_rvalid  <= 1'b0;
            wr_en         <= 1'b0;
            rd_en         <= 1'b0;
        end
    end
endmodule
`default_nettype wire
