// beat_log.v - how two oscillators run against each other, without the ISERDES and without a counter's one-cycle step.
// A clock near a multiple of the sampling rate, sampled as data by FCLK0, gives a slow beat: one beat period is one cycle
// of slip, so the time of a beat's edge is a fine reading of phase (a digital dual mixer).  The edges' FCLK0 times go into
// a memory of 16384 words: {channel[2:0], time[28:0]}.
//   channel  0  the pod's 125 MHz reference, every FCLK0 cycle        1, 2  lane 0's, lane 1's TXUSRCLK2, every 2nd (3 of theirs)
//            3, 4  lane 0's, lane 1's RXUSRCLK2, every 2nd             5  P2C_CLK's stand-in, every 16th (15 of its)
//            6  the PPS source's rising edge (in FCLK0: exact)
// An edge is the first high sample after LOWS low ones.  arm: forget everything and start; it stops when it is full.
`default_nettype none
module beat_log #(
    parameter AW = 14,
    parameter LOWS = 128
) (
    input  wire          clk,
    input  wire          arm,
    input  wire [6:0]    mask,
    input  wire [5:0]    ck,             // the clocks, as data
    input  wire          pps,            // clk domain
    output reg  [AW:0]   count = 0,
    input  wire [AW-1:0] raddr,
    output reg  [31:0]   rdata = 32'd0
);
    (* ASYNC_REG = "TRUE" *) reg [5:0] s1 = 6'd0, s2 = 6'd0;
    reg [28:0] t = 29'd0;
    reg [6:0]  pend = 7'd0;
    reg [28:0] tt [0:6];
    reg [7:0]  lows [0:5];
    reg        pps_d = 1'b0;
    wire [5:0] strobe = {t[3:0] == 4'd0, {4{~t[0]}}, 1'b1};
    reg [2:0]  sel;
    integer    i;
    initial for (i = 0; i < 7; i = i + 1) begin tt[i] = 29'd0; if (i < 6) lows[i] = 8'd0; end
    always @(*) begin
        sel = 3'd7;
        for (i = 6; i >= 0; i = i - 1) if (pend[i]) sel = i[2:0];
    end
    (* ram_style = "block" *) reg [31:0] mem [0:(1<<AW)-1];
    reg        we = 1'b0;
    reg [31:0] wd = 32'd0;
    reg [AW-1:0] wa = 0;
    always @(posedge clk) begin
        s1 <= ck;  s2 <= s1;  t <= t + 1'b1;  pps_d <= pps;
        we <= 1'b0;
        if (sel != 3'd7) begin
            pend[sel] <= 1'b0;
            if (!count[AW]) begin we <= 1'b1; wa <= count[AW-1:0]; wd <= {sel, tt[sel]}; count <= count + 1'b1; end
        end
        for (i = 0; i < 6; i = i + 1) if (strobe[i]) begin
            if (!s2[i]) begin if (lows[i] != LOWS) lows[i] <= lows[i] + 1'b1; end
            else begin
                lows[i] <= 8'd0;
                if (lows[i] == LOWS && mask[i]) begin pend[i] <= 1'b1; tt[i] <= t; end
            end
        end
        if (pps && !pps_d && mask[6]) begin pend[6] <= 1'b1; tt[6] <= t; end
        if (arm) begin count <= 0; pend <= 7'd0; we <= 1'b0; end
        if (we) mem[wa] <= wd;
        rdata <= mem[raddr];
    end
endmodule
`default_nettype wire
