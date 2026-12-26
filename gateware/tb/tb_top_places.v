// tb_top_places.v - the pod's whole top level on stand-ins, driven from outside: tb/top_places.py runs the real sw/dctx.py
// against it through two pipes.  One line in, one line out:
//   r ADDR | w ADDR DATA | t NS (wait) | p A B (places after the next transmitter reset) | l 0/1 (the reference is there / away) | q (end)
//   k N      the transmit MMCMs in N (bit 0, 1: lane 0, 1) lose their lock for a moment and come back in the places of p
//   n        the simulated time, ns
//   x        TX_EN since the last x: the longest time from a clock's loss to the pin's fall, ns (-1: no loss found it high); how often it
//            rose; how often it rose while the design did not know the patterns' places
//   m        transmitter resets so far, and how many found a memory's read enable on: of the copies that are sent, of the checkers'
//   c LANE   the lane's next 6000 bits as they leave the transceiver, after the number of the P2C_CLK cycle, in the PPS tagger's
//            count, at whose edge they begin (inverted: the pod swaps P and N).  This looks at the line, not at anything the design says of itself
`timescale 1ps/1fs
`default_nettype none
module tb_top_places;
`ifdef BARE
    // the bench build for a bare Brain-1 (bringup/brain1_bare)
    wire [13:0] sfp;  wire pp, pr, pt;  wire [7:0] led;  wire [1:0] txp, txn;
    pullup (sfp[0]);  pulldown (pp);  pulldown (pr);  pulldown (pt);
    dctx_top #(.PPS_HOLDOFF(3000)) dut (.refclk0_p(1'b0), .refclk0_n(1'b1), .refclk1_p(1'b0), .refclk1_n(1'b0), .gtp_rxp(2'b00), .gtp_rxn(2'b11),
        .gtp_txp(txp), .gtp_txn(txn), .sfp_s(sfp), .pad_pps(pp), .pad_ref(pr), .pad_trig(pt), .led(led));
    always @(dut.ref_off) dut.u_gtp.away = dut.ref_off;     // 0x404[12] stops the transceivers' reference
`else
    wire s_tx_en, s_rx_sel, s_gnss_en, s_trig;  wire [7:0] led;  wire [1:0] txp, txn;
    wire p2c = dut.u_gtp.p2c;
    wire [1:0] rxp = s_tx_en ? txp : 2'b00;         // the pod turns P and N round twice; its flip-flops are muted without TX_EN
    dctx_top #(.PPS_HOLDOFF(3000)) dut (.refclk0_p(1'b0), .refclk0_n(1'b1), .refclk1_p(1'b0), .refclk1_n(1'b0), .gtp_rxp(rxp), .gtp_rxn(~rxp),
        .gtp_txp(txp), .gtp_txn(txn), .p2c_clk_p(p2c), .p2c_clk_n(~p2c), .s_pps(1'b0), .s_tx_en(s_tx_en), .s_alert_n(1'b1), .s_pps_f9p(1'b0),
        .s_rx_sel(s_rx_sel), .s_gnss_en(s_gnss_en), .s_ref_mon(1'b0), .s_trig(s_trig), .led(led));
`endif
    wire [3:0] en = {dut.g_lane[1].rx_ren, dut.g_lane[0].rx_ren, dut.g_lane[1].tx_ren, dut.g_lane[0].tx_ren};
    integer n_rst = 0, n_tx = 0, n_rx = 0;
    always @(posedge dut.gt_rst_tx) begin n_rst = n_rst + 1; n_tx = n_tx + |en[1:0]; n_rx = n_rx + |en[3:2]; end
    wire gone = dut.u_gtp.away | (|dut.u_gtp.kick);
    integer n_up = 0, n_lost_up = 0;  real t_gone = 0, t_fall = -1;  reg wait_fall = 0;
    always @(posedge gone) if (dut.s_tx_en) begin t_gone = $realtime; wait_fall = 1; end
    always @(negedge dut.s_tx_en) if (wait_fall) begin wait_fall = 0; if ($realtime - t_gone > t_fall) t_fall = $realtime - t_gone; end
    always @(posedge dut.s_tx_en) begin n_up = n_up + 1; n_lost_up = n_lost_up + !dut.r_turn_ok; end
    integer fi, fo, k, a, b;  reg [31:0] v;  reg [7:0] c;  string name, line;  reg [5999:0] bits;  reg [60:0] cyc;
    initial begin
        if (!$value$plusargs("in=%s", name)) $finish;
        fi = $fopen(name, "r");
        if (!$value$plusargs("out=%s", name)) $finish;
        fo = $fopen(name, "w");
        #1000000;
        forever begin
            if ($fgets(line, fi) == 0) $finish;
            a = 0;  b = 0;
            k = $sscanf(line, "%c %h %h", c, a, b);
            case (c)
                "r": begin dut.u_ps.rd(32'h43C00000 + a, v); $fdisplay(fo, "%h", v); end
                "w": begin dut.u_ps.wr(32'h43C00000 + a, b); $fdisplay(fo, "ok"); end
                "t": begin k = $sscanf(line, "%c %d", c, a); #(1000.0 * a + 1.0); $fdisplay(fo, "ok"); end
                "p": begin dut.u_gtp.next0 = a; dut.u_gtp.next1 = b; $fdisplay(fo, "ok"); end
                "l": begin dut.u_gtp.away = a[0]; $fdisplay(fo, "ok"); end
                "k": begin dut.u_gtp.kick = a[1:0]; #24000.0 dut.u_gtp.kick = 0; $fdisplay(fo, "ok"); end
                "m": $fdisplay(fo, "%0d %0d %0d", n_rst, n_tx, n_rx);
                "x": begin $fdisplay(fo, "%0.0f %0d %0d", wait_fall ? 1e9 : t_fall < 0 ? -1.0 : t_fall / 1000.0, n_up, n_lost_up);
                    n_up = 0; n_lost_up = 0; t_fall = -1; wait_fall = 0; end
                "n": $fdisplay(fo, "%0.3f", $realtime / 1000.0);
                "c": begin
                    @(posedge dut.pclk); cyc = dut.u_pps.now;
                    for (k = 0; k < 6000; k = k + 1) begin @(dut.u_gtp.n); #100.0 bits[5999 - k] = ~txp[a]; end
                    $fdisplay(fo, "%0d %b", cyc, bits); end
                default: $finish;
            endcase
            $fflush(fo);
        end
    end
endmodule
