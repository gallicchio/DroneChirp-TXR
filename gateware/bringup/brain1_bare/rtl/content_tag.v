// content_tag.v - finds the pattern in the raw received bits by itself: one 40-bit piece of it, wanted at any of the word's 20
// bit places.  Bench build only.  It uses neither the checker nor a pattern memory nor the start meter: software writes the
// piece from its own list of the pattern's bits.  `hit` goes to the TRIG pad, where the PPS tagger's kind of ISERDES tags it, and `rot`
// says at which bit of the word the piece began, so where the pattern lies on the wire follows from both.
`default_nettype none
module content_tag (
    input  wire        clk,                 // the lane's receive word clock
    input  wire [19:0] rxdata,
    input  wire [39:0] piece,               // bit 0 first on the wire; quasi-static
    output reg         hit = 1'b0,          // 32 words long
    output reg  [4:0]  rot = 5'd0,
    output reg  [10:0] n = 11'd0            // hits
);
    reg [59:0] w = 60'd0;                   // three words, the oldest in [19:0]
    (* ASYNC_REG = "TRUE" *) reg [39:0] p1 = 40'd0, p2 = 40'd0;
    reg [20*8-1:0] part = 160'd0;           // 20 places x 8 groups of 5 bits
    reg [19:0] eq = 20'd0;
    reg [5:0]  left = 6'd0;
    integer    i, k;
    always @(posedge clk) begin
        p1 <= piece;  p2 <= p1;
        w  <= {rxdata, w[59:20]};
        for (i = 0; i < 20; i = i + 1) begin
            for (k = 0; k < 8; k = k + 1) part[8*i + k] <= (w[i + 5*k +: 5] == p2[5*k +: 5]);
            eq[i] <= &part[8*i +: 8];
        end
        if (|eq) begin
            for (i = 0; i < 20; i = i + 1) if (eq[i]) rot <= i[4:0];
            n    <= n + 1'b1;
            left <= 6'd32;
        end else if (left != 6'd0) left <= left - 1'b1;
        hit <= (left != 6'd0);
    end
endmodule
`default_nettype wire
