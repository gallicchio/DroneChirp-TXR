// Copied unchanged from Quantum-FPGA/Brain-1_Jason/rtl/drp_bridge.v (the bench design, proven on hardware 2026-11-20/22).
// drp_bridge.v - one DRP transaction per `start` pulse.
//
// The GTP's Dynamic Reconfiguration Port is how software reads and writes
// transceiver attributes at run time; the eye scan is driven entirely
// through it. `busy` stays high until DRPRDY returns (or a timeout expires,
// which happens if the wizard's reset sequencer currently owns the port).
`default_nettype none
module drp_bridge #(
    parameter AW = 9                  // DRP address width: 9 on the GTP, 10 on the GTH
) (
    input  wire        clk,
    input  wire        start,
    input  wire        we,
    input  wire [AW-1:0] addr,
    input  wire [15:0] wdata,
    output reg  [15:0] rdata = 16'd0,
    output reg         busy = 1'b0,
    output reg         timeout = 1'b0,

    output reg  [AW-1:0] drpaddr = {AW{1'b0}},
    output reg  [15:0] drpdi = 16'd0,
    output reg         drpen = 1'b0,
    output reg         drpwe = 1'b0,
    input  wire [15:0] drpdo,
    input  wire        drprdy
);
    reg [15:0] tmr = 16'd0;
    always @(posedge clk) begin
        drpen <= 1'b0;
        drpwe <= 1'b0;
        if (start && !busy) begin
            drpaddr <= addr;
            drpdi   <= wdata;
            drpen   <= 1'b1;
            drpwe   <= we;
            busy    <= 1'b1;
            timeout <= 1'b0;
            tmr     <= 16'd0;
        end else if (busy) begin
            tmr <= tmr + 16'd1;
            if (drprdy) begin
                rdata <= drpdo;
                busy  <= 1'b0;
            end else if (&tmr) begin
                busy    <= 1'b0;
                timeout <= 1'b1;
            end
        end
    end
endmodule
`default_nettype wire
