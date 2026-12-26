// tb_pattern_switch.v - pattern changes take effect on a pattern boundary,
// on both lanes together, with lane 1 on its own transmit clock.
//
// Two pat_players and their memories wired as in dctx_top.v (pattern 0 is
// written to both lanes' memories, pattern 1 to lane 1's only). Each lane's
// TXDATA is cut into 300-word chunks from the first word 0, and every chunk
// must be exactly one of the known 6000-bit patterns: a switch in the middle
// of a pattern, a gap or a repeated word would make a chunk match nothing.
// Lane 1's clock has the same period as lane 0's and a different phase.
//
//   iverilog -g2005 -o tb_sw.vvp tb/tb_pattern_switch.v rtl/pat_player.v rtl/pat_ram.v rtl/cdc.v
//   vvp tb_sw.vvp          (run from gateware/, after tb/gen_mem.py)
`timescale 1ps/1ps
`default_nettype none
module tb_pattern_switch;
    localparam W = 20, NW = 300, IW = 9;
    localparam TXP = 5340;
    localparam NC = 5;                             // candidate patterns
    localparam MAXCH = 400;

    reg cfg_clk = 0;
    reg [1:0] tx_clk = 2'b00;
    always #4000 cfg_clk = ~cfg_clk;
    always #(TXP / 2) tx_clk[0] = ~tx_clk[0];
    initial begin #1901; forever #(TXP / 2) tx_clk[1] = ~tx_clk[1]; end

    // ---------------------------------------------------------------- DUT
    reg          pat_wr = 0;
    reg  [10:0]  waddr = 0;
    reg  [W-1:0] wdata = 0;
    reg  [2:0]   cfg = 3'b000;
    reg          cfg_tog = 0, sync_tog = 0;
    wire [IW+1:0] raddr [0:1];
    wire [W-1:0] rdata [0:1];
    wire [W-1:0] txdata [0:1];
    wire [2:0]   act_cfg [0:1];
    wire [IW-1:0] tx_idx [0:1];
    wire [1:0]   tx_bank, tx_pat, pend;
    wire [31:0]  tx_cnt [0:1];
    wire [2:0]   arm_cfg0;
    wire         arm_tog0;

    pat_ram #(.W(W), .NW(NW), .NPAT(1)) u_ram0 (.ren(1'b1), .wclk(cfg_clk), .we(pat_wr && !waddr[10]), .waddr(waddr[9:0]),
        .wdata(wdata), .rclk(tx_clk[0]), .raddr(raddr[0][9:0]), .rdata(rdata[0]));
    pat_ram #(.W(W), .NW(NW), .NPAT(2)) u_ram1 (.ren(1'b1), .wclk(cfg_clk), .we(pat_wr), .waddr(waddr),
        .wdata(wdata), .rclk(tx_clk[1]), .raddr(raddr[1]), .rdata(rdata[1]));
    pat_player #(.W(W), .NW(NW), .IW(IW), .OWN(0), .MASTER(1)) u_p0 (
        .clk(tx_clk[0]), .cfg(cfg), .cfg_tog(cfg_tog), .sync_tog(sync_tog), .frame_tog(1'b0),
        .arm_cfg(arm_cfg0), .arm_tog(arm_tog0), .m_arm_cfg(3'b000), .m_arm_tog(1'b0),
        .raddr(raddr[0]), .rdata(rdata[0]), .txdata(txdata[0]), .act_cfg(act_cfg[0]),
        .tx_idx(tx_idx[0]), .tx_bank(tx_bank[0]), .tx_pat(tx_pat[0]), .tx_cnt(tx_cnt[0]), .pending(pend[0]),
        .pps_tog(1'b0), .cap_idx(), .cap_bank(), .cap_pat(), .cap_cnt(), .cap_n());
    pat_player #(.W(W), .NW(NW), .IW(IW), .OWN(1), .MASTER(0)) u_p1 (
        .clk(tx_clk[1]), .cfg(cfg), .cfg_tog(cfg_tog), .sync_tog(sync_tog), .frame_tog(1'b0),
        .arm_cfg(), .arm_tog(), .m_arm_cfg(arm_cfg0), .m_arm_tog(arm_tog0),
        .raddr(raddr[1]), .rdata(rdata[1]), .txdata(txdata[1]), .act_cfg(act_cfg[1]),
        .tx_idx(tx_idx[1]), .tx_bank(tx_bank[1]), .tx_pat(tx_pat[1]), .tx_cnt(tx_cnt[1]), .pending(pend[1]),
        .pps_tog(1'b0), .cap_idx(), .cap_bank(), .cap_pat(), .cap_cnt(), .cap_n());

    // ---------------------------------------------------------------- reference patterns
    reg [W-1:0] cand [0:NC*NW-1];                  // 0 prbs0, 1 prbs1, 2 designed, 3 pat_a, 4 pat_b
    reg [W-1:0] tmp [0:NW-1];
    reg [8*10-1:0] cname [0:NC-1];
    integer i, c;
    task load_cand(input integer id);
        begin
            for (i = 0; i < NW; i = i + 1) cand[id * NW + i] = tmp[i];
        end
    endtask
    initial begin
        $readmemh("tb/out/prbs0.mem", tmp);    load_cand(0); cname[0] = "prbs0";
        $readmemh("tb/out/prbs1.mem", tmp);    load_cand(1); cname[1] = "prbs1";
        $readmemh("tb/out/designed.mem", tmp); load_cand(2); cname[2] = "designed";
        $readmemh("tb/out/pat_a.mem", tmp);    load_cand(3); cname[3] = "pattern_A";
        $readmemh("tb/out/pat_b.mem", tmp);    load_cand(4); cname[4] = "pattern_B";
    end

    // ---------------------------------------------------------------- chunk checker, per lane
    integer pos [0:1];                 // word position in the current chunk, -1 before the start
    integer nch [0:1];                 // chunks completed
    reg [NC-1:0] mism [0:1];
    integer chunk_id [0:2*MAXCH-1];    // lane l, chunk n at l*MAXCH + n
    integer l2;
    initial begin
        pos[0] = -1; pos[1] = -1; nch[0] = 0; nch[1] = 0; mism[0] = 0; mism[1] = 0;
    end
    genvar gl;
    generate for (gl = 0; gl < 2; gl = gl + 1) begin : g_chk
        integer cc, id;
        always @(posedge tx_clk[gl]) begin
            if (pos[gl] < 0 && tx_idx[gl] == 0 && tx_cnt[gl] > 8) pos[gl] = 0;   // first real word 0: start chunking
            if (pos[gl] >= 0) begin
                for (cc = 0; cc < NC; cc = cc + 1)
                    if (txdata[gl] != cand[cc * NW + pos[gl]]) mism[gl][cc] = 1'b1;
                pos[gl] = pos[gl] + 1;
                if (pos[gl] == NW) begin
                    id = -1;
                    for (cc = NC - 1; cc >= 0; cc = cc - 1) if (!mism[gl][cc]) id = cc;
                    if (nch[gl] < MAXCH) chunk_id[gl * MAXCH + nch[gl]] = id;
                    nch[gl] = nch[gl] + 1;
                    pos[gl] = 0;
                    mism[gl] = 0;
                end
            end
        end
    end endgenerate

    // ---------------------------------------------------------------- helpers
    integer fails = 0;
    task check(input ok, input [8*80-1:0] what);
        begin
            if (!ok) begin fails = fails + 1; $display("  FAIL: %0s", what); end
        end
    endtask

    task write_pattern(input pat, input bank, input integer id);
        integer w;
        begin
            for (w = 0; w < NW; w = w + 1) begin
                @(posedge cfg_clk);
                pat_wr <= 1; waddr <= {pat, bank, w[8:0]}; wdata <= cand[id * NW + w];
            end
            @(posedge cfg_clk); pat_wr <= 0;
        end
    endtask

    // request a setting and wait until both lanes use it
    task request(input [2:0] v);
        integer k;
        begin
            @(posedge cfg_clk); cfg <= v; cfg_tog <= ~cfg_tog;
            for (k = 0; k < 4000 && (act_cfg[0] != v || act_cfg[1] != v); k = k + 1) @(posedge cfg_clk);
            check(act_cfg[0] == v && act_cfg[1] == v, "setting not applied");
        end
    endtask

    task periods(input integer n);
        begin
            repeat (n * NW) @(posedge tx_clk[0]);
        end
    endtask

    // the content of chunk n of lane l
    function integer ch(input integer l, input integer n);
        ch = chunk_id[l * MAXCH + n];
    endfunction

    // summary of a lane's chunks from n0 to the last complete one
    task summary(input integer l, input integer n0);
        integer n, run, prev;
        begin
            $write("  lane %0d:", l);
            prev = -2; run = 0;
            for (n = n0; n < nch[l]; n = n + 1) begin
                if (ch(l, n) != prev && run > 0) begin $write(" %0s x%0d", (prev < 0) ? "NONE" : cname[prev], run); run = 0; end
                prev = ch(l, n); run = run + 1;
            end
            if (run > 0) $write(" %0s x%0d", (prev < 0) ? "NONE" : cname[prev], run);
            $write("\n");
        end
    endtask

    // first chunk >= n0 of lane l whose content is id
    function integer first_of(input integer l, input integer n0, input integer id);
        integer n;
        begin
            first_of = -1;
            for (n = nch[l] - 1; n >= n0; n = n - 1) if (ch(l, n) == id) first_of = n;
        end
    endfunction

    task expect_all_valid(input integer l);
        integer n;
        begin
            for (n = 0; n < nch[l]; n = n + 1) check(ch(l, n) >= 0, "a chunk that is no whole pattern");
        end
    endtask

    integer mark, n0, n1, trial, k, d;
    time t0, t1;
    reg armed_sync = 0;
    always @(posedge tx_clk[0]) if (armed_sync && u_p0.sync_e && t0 == 0) t0 = $time;   // edge that restarts
    always @(posedge tx_clk[1]) if (armed_sync && u_p1.sync_e && t1 == 0) t1 = $time;
    initial begin
        periods(3);
        $display("1. power-up: lane 0 plays pattern 0 (PRBS-15 seed 7FFF), lane 1 pattern 1 (seed 1234)");
        summary(0, 0); summary(1, 0);
        check(ch(0, 0) == 0 && ch(1, 0) == 1, "power-up contents");

        $display("2. designed -> pattern 0 bank 1, switch pattern 0's bank; lane 1 must not change");
        mark = nch[0];
        write_pattern(0, 1, 2);
        request(3'b001);
        periods(3);
        summary(0, mark); summary(1, mark);
        check(first_of(0, mark, 2) > 0 && ch(0, nch[0] - 1) == 2, "lane 0 did not switch to designed");
        check(first_of(1, mark, 2) < 0 && ch(1, nch[1] - 1) == 1, "lane 1 changed");

        $display("3. pattern A -> pattern 1 bank 1, switch pattern 1's bank; lane 0 must not change");
        mark = nch[0];
        write_pattern(1, 1, 3);
        request(3'b011);
        periods(3);
        summary(0, mark); summary(1, mark);
        check(ch(1, nch[1] - 1) == 3 && first_of(0, mark, 3) < 0, "pattern 1 switch");

        $display("4. shared: lane 1 plays pattern 0 too, switching at the same boundary");
        mark = nch[1];
        request(3'b111);
        periods(3);
        summary(0, mark); summary(1, mark);
        n1 = first_of(1, mark, 2);
        check(n1 > 0 && ch(1, nch[1] - 1) == 2, "lane 1 did not start playing pattern 0");

        $display("5. pattern B -> pattern 0 bank 0 while shared, then switch: both lanes, same boundary");
        mark = nch[0];
        write_pattern(0, 0, 4);
        request(3'b110);
        periods(3);
        summary(0, mark); summary(1, mark);
        n0 = first_of(0, mark, 4); n1 = first_of(1, mark, 4);
        $display("     lane 0 switched at chunk %0d, lane 1 at chunk %0d", n0, n1);
        check(n0 > 0 && n0 == n1, "lanes switched at different boundaries");

        $display("6. twelve switches requested at random moments, toggling pattern 0's bank while shared");
        for (trial = 0; trial < 12; trial = trial + 1) begin
            repeat ({$random} % 400) @(posedge cfg_clk);
            mark = nch[0];
            request({2'b11, ~cfg[0]});
            periods(2);
            n0 = first_of(0, mark, cfg[0] ? 2 : 4);
            n1 = first_of(1, mark, cfg[0] ? 2 : 4);
            check(n0 >= mark && n0 == n1, "random-time switch not coherent");
            d = 0;
            for (k = mark; k < nch[0] && k < nch[1]; k = k + 1) if (ch(0, k) != ch(1, k)) d = d + 1;
            check(d == 0, "shared lanes differ in some chunk");
        end
        $display("     done, %0d chunks on lane 0 so far", nch[0]);

        $display("7. unshare: lane 1 returns to pattern 1 (pattern A)");
        mark = nch[1];
        request({2'b01, cfg[0]});
        periods(2);
        summary(1, mark);
        check(ch(1, nch[1] - 1) == 3, "lane 1 did not return to pattern 1");

        $display("8. every chunk on both lanes was a whole pattern");
        expect_all_valid(0); expect_all_valid(1);
        $display("     %0d + %0d chunks checked", nch[0], nch[1]);

        $display("9. restart (SYNC): both lanes at word 0 within a word of each other");
        t0 = 0; t1 = 0; armed_sync = 1;
        @(posedge cfg_clk) sync_tog <= ~sync_tog;
        for (k = 0; k < 100 && (t0 == 0 || t1 == 0); k = k + 1) @(posedge cfg_clk);
        $display("     lane 0 restarted at %0d ns, lane 1 at %0d ns: %0d ps apart (a word is %0d ps)",
                 t0 / 1000, t1 / 1000, (t1 > t0) ? t1 - t0 : t0 - t1, TXP);
        check(t0 > 0 && t1 > 0 && ((t1 > t0) ? t1 - t0 : t0 - t1) < 2 * TXP, "restart not within two words");

        if (fails == 0) $display("ALL TESTS PASSED");
        else            $display("%0d FAILURES", fails);
        $finish;
    end
endmodule
`default_nettype wire
