// pat_ram.v - one copy of the pattern memory: written from the AXI clock,
// read from a transceiver clock (a transmit clock for a player, a recovered
// receive clock for a loopback checker).
//
// Address = {pattern (only when NPAT = 2), bank, word[8:0]}. Each pattern has
// two banks of 512 words, of which words 0..NW-1 are played. Software writes
// the bank that is not playing and then asks for a switch (pat_player.v).
//
// The write port reads too (`wq`, one wclk after waddr): software reads a pattern back, the reference copy to turn it into the
// copies that are sent and those to check what it wrote (dctx_top.v, PAT_ADDR).
//
// Read latency is two clocks: the address is registered inside the block RAM
// and so is its output (DOB_REG), which keeps the 187.5 MHz paths short.
//
// Initial contents: every bank of pattern p holds the same 6000-bit stretch
// of PRBS-15 (x^15 + x^14 + 1, seed 0x7FFF for pattern 0 and 0x1234 for
// pattern 1), bit 0 of word w being bit 20w of the stream. So a freshly
// configured design sends something the loopback checkers can lock to before
// software has loaded anything. sw/dctx.py `pattern prbs` regenerates it.
`default_nettype none
module pat_ram #(
    parameter W    = 20,
    parameter NW   = 300,
    parameter NPAT = 1,                       // patterns held: 1 or 2
    parameter AW   = (NPAT > 1) ? 11 : 10
) (
    input  wire          wclk,
    input  wire          we,
    input  wire [AW-1:0] waddr,
    input  wire [W-1:0]  wdata,
    output reg  [W-1:0]  wq = {W{1'b0}},      // the word at waddr
    input  wire          rclk,
    input  wire          ren,                 // rclk domain; off while rclk may misbehave (mem_gate.v)
    input  wire [AW-1:0] raddr,
    output reg  [W-1:0]  rdata = {W{1'b0}}    // two rclk cycles after raddr
);
    (* ram_style = "block" *) reg [W-1:0] mem [0:(1 << AW) - 1];
    reg [W-1:0] r1 = {W{1'b0}};

    integer a, p, w, j;
    reg [14:0] lfsr;
    reg [W-1:0] word;
    initial begin
        for (a = 0; a < (1 << AW); a = a + 1) mem[a] = {W{1'b0}};
        for (p = 0; p < NPAT; p = p + 1) begin
            lfsr = (p == 0) ? 15'h7FFF : 15'h1234;
            for (w = 0; w < NW; w = w + 1) begin
                for (j = 0; j < W; j = j + 1) begin
                    word[j] = lfsr[14] ^ lfsr[13];
                    lfsr = {lfsr[13:0], lfsr[14] ^ lfsr[13]};
                end
                mem[(p << 10) | w]       = word;    // bank 0
                mem[(p << 10) | 512 | w] = word;    // bank 1
            end
        end
    end

    always @(posedge wclk) begin
        if (we) mem[waddr] <= wdata;
        wq <= mem[waddr];
    end
    always @(posedge rclk) begin
        if (ren) r1 <= mem[raddr];
        rdata <= r1;
    end
endmodule
`default_nettype wire
