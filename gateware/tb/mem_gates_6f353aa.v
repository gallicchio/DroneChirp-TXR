// mem_gates_6f353aa.v - the ports of rtl/mem_gate.v's mem_gates around the mem_gate of commit 6f353aa, wired as its dctx_top.v had it:
// two gates that know nothing of each other nor of the reference, four plain synchronizers.  For tb/old_gate.sh only.
`default_nettype none
module mem_gates #(parameter WAIT = 1024) (
    input wire clk, input wire [1:0] req, input wire tx_ready, rx_ready, ref_lost, clear, let_out, always_on, output wire [1:0] rst, output wire lost_ref, lost_tx, stale, mute,
    input wire [1:0] tx_clk, rx_clk, output wire [1:0] tx_ren, rx_ren);
    wire mem_tx_ok, mem_rx_ok;
    assign lost_ref = 1'b0, lost_tx = 1'b0, stale = 1'b0, mute = 1'b0;
    mem_gate #(.WAIT(WAIT)) u_gate_tx (.clk(clk), .req(req[0]), .ready(tx_ready), .rst(rst[0]), .allow(mem_tx_ok));
    mem_gate #(.WAIT(WAIT)) u_gate_rx (.clk(clk), .req(req[1]), .ready(rx_ready), .rst(rst[1]), .allow(mem_rx_ok));
    genvar g;
    generate for (g = 0; g < 2; g = g + 1) begin : l
        cdc_sync u_txren (.clk(tx_clk[g]), .d(mem_tx_ok | always_on), .q(tx_ren[g]));
        cdc_sync u_rxren (.clk(rx_clk[g]), .d(mem_rx_ok | always_on), .q(rx_ren[g]));
    end endgenerate
endmodule
`default_nettype wire
