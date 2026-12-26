// tb_pps_tagger.v - PPS time tags and the pattern's phase at each edge.
//
// pclk : the P2C_CLK domain, 32 UI per cycle; a behavioural 8x sampler
//        stands in for the ISERDES (one sample every 4 UI, samp[0] first)
// tx_clk[0], tx_clk[1] : the two lanes' word clocks, 20 UI, so 8 words per
//        5 pclk cycles as on the board (187.5 / 117.1875 MHz), different phases
//
// Checks: every edge gives one tag; tag - (index of the first high sample) is
// the same for every edge, so the eighth-cycle interpolation is exact; the
// interval register; short glitches and ringing inside the hold-off are not
// taken; falling-edge mode; the plain flip-flop (coarse) mode; and each lane's
// capture of the transmit word count lands a bounded number of words after
// the edge, once per edge.
//
//   iverilog -g2005 -o tb_pps.vvp tb/tb_pps_tagger.v rtl/pps_tagger.v rtl/pat_player.v rtl/pat_ram.v rtl/cdc.v
//   vvp tb_pps.vvp         (run from gateware/)
`timescale 1ps/1ps
`default_nettype none
module tb_pps_tagger;
    localparam UI = 267, PCLK = 32 * UI, TXP = 20 * UI, SMP = 4 * UI;
    localparam W = 20, NW = 300, IW = 9;
    localparam P = 20000;                 // "one second" in pclk cycles (scaled down)
    localparam HOLD = 1000;
    localparam T0 = PCLK / 2;             // first rising edge of pclk

    reg pclk = 0;
    reg [1:0] tx_clk = 2'b00;
    reg cfg_clk = 0;
    always #(PCLK / 2) pclk = ~pclk;
    initial begin #1000; forever #(TXP / 2) tx_clk[0] = ~tx_clk[0]; end
    initial begin #3100; forever #(TXP / 2) tx_clk[1] = ~tx_clk[1]; end
    always #4000 cfg_clk = ~cfg_clk;

    // ---------------------------------------------------------------- PPS line and sampler
    reg pps_line = 0;
    reg [7:0] fs = 0, samp = 0;
    reg coarse = 0;
    initial begin
        #(T0 + 1);
        forever begin
            fs = {pps_line, fs[7:1]};     // sample s is taken at T0 + 1 + s * SMP
            #SMP;
        end
    end
    always @(posedge pclk) samp <= coarse ? {8{pps_line}} : fs;

    // ---------------------------------------------------------------- DUT
    reg falling = 0, clear = 0;
    wire [31:0] seq, delta;
    wire [63:0] tag;
    wire [60:0] now;
    wire level, edge_tog;
    pps_tagger #(.HOLDOFF(HOLD)) dut (.clk(pclk), .samp(samp), .falling(falling), .clear(clear),
        .seq(seq), .tag(tag), .delta(delta), .now(now), .level(level), .edge_tog(edge_tog));

    wire [IW+1:0] raddr [0:1];
    wire [W-1:0] rdata [0:1];
    wire [IW-1:0] cap_idx [0:1];
    wire [31:0] cap_cnt [0:1];
    wire [3:0] cap_n [0:1];
    wire [31:0] tx_cnt [0:1];
    wire [IW-1:0] tx_idx [0:1];
    wire [2:0] arm_cfg0;
    wire arm_tog0;
    genvar g;
    generate for (g = 0; g < 2; g = g + 1) begin : g_lane
        pat_ram #(.W(W), .NW(NW), .NPAT(g + 1)) u_ram (.ren(1'b1), .wclk(cfg_clk), .we(1'b0), .waddr({(g + 10){1'b0}}),
            .wdata({W{1'b0}}), .rclk(tx_clk[g]), .raddr(raddr[g][g + 9:0]), .rdata(rdata[g]));
        pat_player #(.W(W), .NW(NW), .IW(IW), .OWN(g), .MASTER(g == 0)) u_play (
            .clk(tx_clk[g]), .cfg(3'b000), .cfg_tog(1'b0), .sync_tog(1'b0), .frame_tog(1'b0),
            .arm_cfg(), .arm_tog(), .m_arm_cfg(3'b000), .m_arm_tog(1'b0),
            .raddr(raddr[g]), .rdata(rdata[g]), .txdata(), .act_cfg(), .tx_idx(tx_idx[g]),
            .tx_bank(), .tx_pat(), .tx_cnt(tx_cnt[g]), .pending(),
            .pps_tog(edge_tog), .cap_idx(cap_idx[g]), .cap_bank(), .cap_pat(), .cap_cnt(cap_cnt[g]),
            .cap_n(cap_n[g]));
    end endgenerate

    // ---------------------------------------------------------------- helpers
    integer fails = 0;
    task check(input ok, input [8*80-1:0] what);
        begin
            if (!ok) begin fails = fails + 1; $display("  FAIL: %0s", what); end
        end
    endtask

    // index of the first sample at or after time t
    function integer q_of(input [63:0] t);
        q_of = (t - (T0 + 1) + SMP - 1) / SMP;
    endfunction

    integer k, off, tg, tg_prev, tg_keep, dcyc, L, lmin [0:1], lmax [0:1], dcnt, q, q_prev;
    integer tcnt_at [0:1];
    integer cap_prev [0:1];
    integer ln;
    reg [31:0] seq0;
    reg [63:0] tag_prev;
    reg [7:0] fine_seen;
    time t_edge;

    // a rising edge at absolute time t (ps), high for 'width' ps; records the
    // transmit word count on each lane at the edge
    task pulse(input [63:0] t, input [63:0] width);
        begin
            #(t - $time);
            pps_line = 1;
            tcnt_at[0] = tx_cnt[0]; tcnt_at[1] = tx_cnt[1];
            #width pps_line = 0;
        end
    endtask

    initial begin
        lmin[0] = 999; lmin[1] = 999; lmax[0] = -999; lmax[1] = -999;
        fine_seen = 0;
        #(50 * PCLK);

        $display("1. 24 edges one 'second' (%0d cycles) apart, each 377 ps later in its cycle than the one before", P);
        t_edge = 300 * PCLK + 123;
        off = 0;
        for (k = 0; k < 24; k = k + 1) begin
            seq0 = seq;
            if (k > 0) t_edge = t_edge + P * PCLK + 377;
            pulse(t_edge, 200000);                         // 200 ns pulse
            #(10 * PCLK);
            check(seq == seq0 + 1, "edge not taken exactly once");
            q = q_of(t_edge);
            tg = tag[31:0];
            if (k == 0) off = tg - q;
            check(tg - q == off, "tag is not first-high-sample + constant");
            fine_seen = fine_seen | (8'd1 << tag[2:0]);
            if (k > 0) check(delta == q - q_prev, "interval wrong");
            q_prev = q;
            if (k > 0) tg_prev = tg_keep;
            tg_keep = tg;
            // the transmit-word count each lane captured for this edge
            for (ln = 0; ln < 2; ln = ln + 1) begin
                L = cap_cnt[ln] - tcnt_at[ln];
                if (L < lmin[ln]) lmin[ln] = L;
                if (L > lmax[ln]) lmax[ln] = L;
                check(cap_n[ln] == ((k + 1) & 15), "capture count");
                // tx_cnt counts clocks; the word on TXDATA is 3 pipeline stages behind
                check(cap_idx[ln] == (cap_cnt[ln] - 3) % NW, "captured index and count not from one clock");
                if (k > 0) begin            // 8 words per 5 cycles of the edges' own spacing, +-1
                    dcnt = cap_cnt[ln] - cap_prev[ln];
                    dcyc = (tg >> 3) - (tg_prev >> 3);
                    check(dcnt >= (dcyc * 8) / 5 - 1 && dcnt <= (dcyc * 8) / 5 + 2, "capture spacing");
                end
                cap_prev[ln] = cap_cnt[ln];
            end
            if (k < 10 || k == 23)
                $display("     edge %2d: tag %0d.%0d (cycle.eighth), interval %0d eighths, lane 0 word %3d (+%0d after the edge), lane 1 word %3d (+%0d)",
                         k, tag[63:3], tag[2:0], delta, cap_idx[0], cap_cnt[0] - tcnt_at[0],
                         cap_idx[1], cap_cnt[1] - tcnt_at[1]);
        end
        check(fine_seen == 8'hFF, "not all eight fine positions were produced");
        $display("     eighths seen: %b; captures land %0d..%0d words (lane 0), %0d..%0d (lane 1) after the edge",
                 fine_seen, lmin[0], lmax[0], lmin[1], lmax[1]);
        check(lmax[0] - lmin[0] <= 3 && lmax[1] - lmin[1] <= 3, "capture latency spread over more than 3 words");

        $display("2. a 4 ns glitch, and ringing 2 us after an edge (inside the hold-off): neither is taken");
        seq0 = seq;
        pulse($time + 1000 * PCLK + 55, 4000);
        #(20 * PCLK);
        check(seq == seq0, "glitch taken");
        pulse($time + 1000 * PCLK + 55, 1000000);
        pulse($time + 2000000, 500000);                    // inside HOLD = 8.5 us
        #(20 * PCLK);
        check(seq == seq0 + 1, "ringing taken, or edge missed");

        $display("3. falling edges");
        falling = 1;
        #(HOLD * PCLK);
        seq0 = seq;
        t_edge = $time + 500 * PCLK + 700;
        pulse(t_edge, 300000);
        #(20 * PCLK);
        tg = tag[31:0];
        check(seq == seq0 + 1 && tg - q_of(t_edge + 300000) == off, "falling edge tag");
        falling = 0;
        #(HOLD * PCLK);

        $display("4. clear zeroes the count and the interval");
        @(posedge pclk) clear <= 1;
        @(posedge pclk) clear <= 0;
        #(5 * PCLK);
        check(seq == 0 && delta == 0, "clear");

        $display("5. plain flip-flop sampling (no ISERDES): whole cycles");
        coarse = 1;
        #(HOLD * PCLK);
        for (k = 0; k < 4; k = k + 1) begin
            t_edge = $time + (HOLD + 100) * PCLK + k * 2100;
            pulse(t_edge, 100000);
            #(10 * PCLK);
            check(tag[2:0] == 0, "coarse mode fine bits not zero");
            $display("     edge at %0d ps: tag %0d.%0d", t_edge, tag[63:3], tag[2:0]);
        end
        check(seq == 4, "coarse edges counted");

        if (fails == 0) $display("ALL TESTS PASSED");
        else            $display("%0d FAILURES", fails);
        $finish;
    end
endmodule
`default_nettype wire
