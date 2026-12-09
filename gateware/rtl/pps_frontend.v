// pps_frontend.v - P2C_CLK in, the fabric's GPSDO-locked clock out, and the
// PPS line sampled eight times per cycle.
//
//   P2C_CLK (117.1875 MHz LVDS, U2/U1, SRCC, bank 34)
//     -> IBUFDS -> MMCM (VCO 937.5 MHz, in the CMT beside bank 34)
//          CLKOUT0  468.75 MHz  -> BUFIO -> ISERDES CLK (DDR: 937.5 Mb/s)
//          CLKOUT1  117.1875 MHz -> BUFG -> pclk (all the PPS logic)
//          CLKOUT2  117.1875 MHz -> BUFR -> ISERDES CLKDIV
//   PPS (S6, P3, bank 34; RC2.1: S13, L5) -> IBUF -> ISERDESE2 1:8 DDR -> samp[7:0] on pclk
//   (any bank-34 pin will do: the BUFIO reaches every ILOGIC in the bank, the BUFR the whole clock region)
//
// The -1 speed grade allows BUFIO to 600 MHz and a DDR input to 950 Mb/s
// (DS187 tables 50 and 68); BUFG stops at 464 MHz, which is why the fast clock
// is an I/O clock and not a global one. CLKDIV comes from its own MMCM output
// rather than a BUFR divider so that its phase against pclk is fixed by the
// MMCM (a BUFR /4 could start on any of four fast edges).
//
// ISERDESE2 bit order: Q8 holds the earliest sample, Q1 the latest (UG471,
// ISERDESE2 data ordering). Q8_FIRST = 0 reverses it. This has not been
// checked on hardware; README section "PPS time tags" says how to.
//
// USE_ISERDES = 0 builds a plain two-flop sampler on pclk instead (eight
// copies of one sample: tags in whole cycles, 8.5 ns).
`default_nettype none
module pps_frontend #(
    parameter USE_ISERDES = 1,
    parameter Q8_FIRST    = 1
) (
    input  wire       p2c_clk_p,
    input  wire       p2c_clk_n,
    input  wire       pps_pad,
    input  wire       mmcm_rst,          // asynchronous, active high
    output wire       pclk,
    output wire       locked,
    output reg  [7:0] samp = 8'd0        // pclk domain, samp[0] first in time
);
    wire p2c_in, clkfb, clk0, clk1, clk2;
    IBUFDS u_ibufds (.I(p2c_clk_p), .IB(p2c_clk_n), .O(p2c_in));

    MMCME2_BASE #(
        .BANDWIDTH        ("OPTIMIZED"),
        .CLKIN1_PERIOD    (8.533),
        .DIVCLK_DIVIDE    (1),
        .CLKFBOUT_MULT_F  (8.0),
        .CLKOUT0_DIVIDE_F (2.0),
        .CLKOUT1_DIVIDE   (8),
        .CLKOUT2_DIVIDE   (8),
        .STARTUP_WAIT     ("FALSE")
    ) u_mmcm (
        .CLKIN1   (p2c_in),
        .CLKFBIN  (clkfb),
        .CLKFBOUT (clkfb),
        .CLKFBOUTB(),
        .CLKOUT0  (clk0), .CLKOUT0B(),
        .CLKOUT1  (clk1), .CLKOUT1B(),
        .CLKOUT2  (clk2), .CLKOUT2B(),
        .CLKOUT3  (), .CLKOUT3B(),
        .CLKOUT4  (), .CLKOUT5(), .CLKOUT6(),
        .LOCKED   (locked),
        .PWRDWN   (1'b0),
        .RST      (mmcm_rst)
    );
    BUFG u_bufg (.I(clk1), .O(pclk));

    generate if (USE_ISERDES) begin : g_iserdes
        wire clk_fast, clk_div, pps_in;
        wire [8:1] q;
        BUFIO u_bufio (.I(clk0), .O(clk_fast));
        BUFR #(.BUFR_DIVIDE("BYPASS"), .SIM_DEVICE("7SERIES")) u_bufr (
            .I(clk2), .O(clk_div), .CE(1'b1), .CLR(1'b0));
        IBUF u_ibuf (.I(pps_pad), .O(pps_in));

        // ISERDES reset: held until the MMCM is locked, released on CLKDIV
        (* ASYNC_REG = "TRUE" *) reg [1:0] rst_s = 2'b11;
        always @(posedge clk_div or negedge locked)
            if (!locked) rst_s <= 2'b11;
            else         rst_s <= {rst_s[0], 1'b0};

        ISERDESE2 #(
            .INTERFACE_TYPE    ("NETWORKING"),
            .DATA_RATE         ("DDR"),
            .DATA_WIDTH        (8),
            .SERDES_MODE       ("MASTER"),
            .IOBDELAY          ("NONE"),
            .NUM_CE            (1),
            .OFB_USED          ("FALSE"),
            .DYN_CLKDIV_INV_EN ("FALSE"),
            .DYN_CLK_INV_EN    ("FALSE")
        ) u_iserdes (
            .D(pps_in), .DDLY(1'b0), .OFB(1'b0),
            .CLK(clk_fast), .CLKB(~clk_fast), .CLKDIV(clk_div), .CLKDIVP(1'b0),
            .OCLK(1'b0), .OCLKB(1'b0),
            .CE1(1'b1), .CE2(1'b1), .RST(rst_s[1]), .BITSLIP(1'b0),
            .DYNCLKDIVSEL(1'b0), .DYNCLKSEL(1'b0),
            .SHIFTIN1(1'b0), .SHIFTIN2(1'b0),
            .Q1(q[1]), .Q2(q[2]), .Q3(q[3]), .Q4(q[4]), .Q5(q[5]), .Q6(q[6]), .Q7(q[7]), .Q8(q[8]),
            .O(), .SHIFTOUT1(), .SHIFTOUT2()
        );
        // CLKDIV (BUFR) and pclk (BUFG) come from the same VCO at the same
        // frequency and phase: a direct register transfer, timed by Vivado.
        always @(posedge pclk)
            samp <= Q8_FIRST ? {q[1], q[2], q[3], q[4], q[5], q[6], q[7], q[8]}
                             : {q[8], q[7], q[6], q[5], q[4], q[3], q[2], q[1]};
    end else begin : g_ff
        wire pps_in;
        IBUF u_ibuf (.I(pps_pad), .O(pps_in));
        (* ASYNC_REG = "TRUE" *) reg [1:0] s = 2'b00;
        always @(posedge pclk) begin
            s    <= {s[0], pps_in};
            samp <= {8{s[1]}};
        end
    end endgenerate
endmodule
`default_nettype wire
