// tb_lb_checker.v - the loopback checker against the real pattern player.
//
//   cfg clock (8 ns) --writes--> pat_ram (TX copy) -> pat_player -> TXDATA
//                           \--> pat_ram (RX copy) <- lb_checker <- RXDATA
//   TXDATA --(bit-level channel: any delay in bits, so any rotation and any
//             word slip; garbage while the "CDR settles"; inversion; bit
//             slips; injected bit errors; random noise)--> RXDATA
//
// The TX and RX clocks have the same period (as in the loopback, where the
// pod's flip-flop is clocked from the same VCO as the GTP's reference) and an
// unrelated phase. The channel remembers which pattern bit every bit it
// carries is, so the alignment the checker reports can be checked exactly.
//
//   iverilog -g2005 -o tb_lb.vvp tb/tb_lb_checker.v rtl/lb_checker.v rtl/pat_player.v rtl/pat_ram.v rtl/cdc.v
//   vvp tb_lb.vvp          (needs tb/out/*.mem from tb/gen_mem.py; run from gateware/)
`timescale 1ps/1ps
`default_nettype none
module tb_lb_checker;
    localparam W = 20, NW = 300, IW = 9, NBITS = 6000;
    localparam UI = 267;                               // ps per bit (3.745 Gb/s here)
    localparam TXP = 20 * UI;                          // word clock period

    reg cfg_clk = 0, tx_clk = 0, rx_clk = 0;
    always #4000 cfg_clk = ~cfg_clk;
    always #(TXP / 2) tx_clk = ~tx_clk;
    initial begin #1733; forever #(TXP / 2) rx_clk = ~rx_clk; end

    // ---------------------------------------------------------------- DUT side
    reg          we = 0;
    reg  [9:0]   waddr = 0;
    reg  [W-1:0] wdata = 0;
    reg  [2:0]   cfg = 3'b000;
    reg          cfg_tog = 0, sync_tog = 0;
    wire [IW+1:0] raddr;
    wire [W-1:0] rdata, txdata;
    wire [2:0]   act_cfg;
    wire [IW-1:0] tx_idx;
    wire         tx_bank, tx_pat, pending;
    wire [31:0]  tx_cnt;

    pat_ram #(.W(W), .NW(NW), .NPAT(1)) u_txram (.ren(1'b1), .wclk(cfg_clk), .we(we), .waddr(waddr), .wdata(wdata),
        .rclk(tx_clk), .raddr(raddr[9:0]), .rdata(rdata));
    pat_player #(.W(W), .NW(NW), .IW(IW), .OWN(0), .MASTER(1)) u_play (
        .clk(tx_clk), .cfg(cfg), .cfg_tog(cfg_tog), .sync_tog(sync_tog), .frame_tog(1'b0),
        .arm_cfg(), .arm_tog(), .m_arm_cfg(3'b000), .m_arm_tog(1'b0),
        .raddr(raddr), .rdata(rdata), .txdata(txdata),
        .act_cfg(act_cfg), .tx_idx(tx_idx), .tx_bank(tx_bank), .tx_pat(tx_pat), .tx_cnt(tx_cnt),
        .pending(pending), .pps_tog(1'b0),
        .cap_idx(), .cap_bank(), .cap_pat(), .cap_cnt(), .cap_n());

    reg          rx_ready = 0, enable = 1, relock = 0, clear = 0;
    reg  [W-1:0] rxdata = 0;
    wire [IW-1:0] ref_addr;
    wire [W-1:0] ref_data;
    wire [2:0]   rx_cfg;
    reg  [2:0]   rx_cfg_d = 0;
    cdc_sync #(.W(3)) u_rxcfg (.clk(rx_clk), .d(act_cfg), .q(rx_cfg));
    always @(posedge rx_clk) rx_cfg_d <= rx_cfg;
    wire cfg_changed = rx_cfg != rx_cfg_d;

    pat_ram #(.W(W), .NW(NW), .NPAT(1)) u_rxram (.ren(1'b1), .wclk(cfg_clk), .we(we), .waddr(waddr), .wdata(wdata),
        .rclk(rx_clk), .raddr({rx_cfg[0], ref_addr}), .rdata(ref_data));

    wire [2:0]  st_state;
    wire        st_locked, st_inv, st_unlocked;
    wire [12:0] st_align;
    wire [7:0]  st_matches;
    wire [31:0] st_err_bits, st_err_words;
    wire [47:0] st_words;
    wire [15:0] st_losses, st_attempts;
    lb_checker #(.W(W), .NW(NW), .IW(IW)) dut (
        .clk(rx_clk), .rx_ready(rx_ready), .enable(enable), .relock(relock | cfg_changed), .clear(clear),
        .rxdata(rxdata), .ref_addr(ref_addr), .ref_data(ref_data),
        .st_state(st_state), .st_locked(st_locked), .st_inv(st_inv), .st_unlocked(st_unlocked),
        .st_align(st_align), .st_matches(st_matches), .st_err_bits(st_err_bits), .st_words(st_words),
        .st_err_words(st_err_words), .st_losses(st_losses), .st_attempts(st_attempts), .st_rx_live());

    // ---------------------------------------------------------------- channel
    localparam CN = 65536, CM = CN - 1;
    reg     chan_bit [0:CN-1];
    integer chan_idx [0:CN-1];            // pattern bit index of each bit, or -1
    integer wp = 0, rp = 0;
    reg     rx_run = 0;
    integer garbage = 0;                  // RX words of noise still to send
    reg     invert = 0;
    integer inject_at [0:255];            // RX word numbers that get a bit flipped
    integer inject_bit [0:255];
    integer n_inject = 0, inj_next = 0;
    integer rx_word_no = 0;
    integer noise_ppm = 0;                // random bit errors, per million bits
    integer noise_errs = 0;
    integer idx_on_rxdata = -1, idx_raw = -1;
    integer j, seed = 1;
    reg [W-1:0] wtmp;

    always @(posedge tx_clk) begin
        for (j = 0; j < W; j = j + 1) begin
            chan_bit[(wp + j) & CM] = txdata[j];
            chan_idx[(wp + j) & CM] = W * tx_idx + j;
        end
        wp = wp + W;
    end

    always @(posedge rx_clk) begin
        if (rx_run) begin
            for (j = 0; j < W; j = j + 1) wtmp[j] = chan_bit[(rp + j) & CM] ^ invert;
            idx_on_rxdata <= chan_idx[rp & CM];
            rp = rp + W;
            if (garbage > 0) begin
                wtmp = $random(seed);
                garbage = garbage - 1;
                idx_on_rxdata <= -1;
            end
            while (inj_next < n_inject && inject_at[inj_next] == rx_word_no) begin
                wtmp[inject_bit[inj_next]] = ~wtmp[inject_bit[inj_next]];
                inj_next = inj_next + 1;
            end
            if (noise_ppm > 0)
                for (j = 0; j < W; j = j + 1)
                    if ({$random(seed)} % 1000000 < noise_ppm) begin
                        wtmp[j] = ~wtmp[j];
                        noise_errs = noise_errs + 1;
                    end
            rxdata <= wtmp;
            rx_word_no = rx_word_no + 1;
        end
        idx_raw <= idx_on_rxdata;      // mirrors the checker's input register
    end

    // ---------------------------------------------------------------- helpers
    integer fails = 0;
    reg [W-1:0] pat [0:NW-1];

    task check(input ok, input [8*80-1:0] what);
        begin
            if (!ok) begin
                fails = fails + 1;
                $display("  FAIL: %0s", what);
            end
        end
    endtask

    task load_bank(input bank);       // pat[] -> both memories, from the cfg clock
        integer w;
        begin
            for (w = 0; w < NW; w = w + 1) begin
                @(posedge cfg_clk);
                we <= 1; waddr <= {bank, w[8:0]}; wdata <= pat[w];
            end
            @(posedge cfg_clk); we <= 0;
        end
    endtask

    task play_bank(input bank);
        begin
            @(posedge cfg_clk);
            cfg <= {2'b00, bank}; cfg_tog <= ~cfg_tog;
        end
    endtask

    // play a bank, wait for the transmitter to switch at a boundary and for
    // the checker to drop its old lock and lock again; t = lock time in ns
    task switch_to(input bank, output integer t_ns);
        integer k;
        begin
            play_bank(bank);
            for (k = 0; k < 2000 && act_cfg[0] != bank; k = k + 1) @(posedge rx_clk);
            for (k = 0; k < 100 && st_locked; k = k + 1) @(posedge rx_clk);
            wait_lock(40000, t_ns);
        end
    endtask

    task rx_words(input integer n);
        begin
            repeat (n) @(posedge rx_clk);
        end
    endtask

    task pulse_clear;
        begin
            @(posedge rx_clk) clear <= 1;
            @(posedge rx_clk) clear <= 0;
        end
    endtask

    // start (or restart) the channel with a latency of lat bits
    task channel(input integer lat, input integer settle_words);
        begin
            @(posedge rx_clk);
            rp = wp - lat;
            garbage = settle_words;
            rx_run = 1;
        end
    endtask

    // wait for lock; returns the time taken in ns (or -1)
    task wait_lock(input integer max_words, output integer t_ns);
        integer k;
        time t0;
        begin
            t0 = $time;
            t_ns = -1;
            for (k = 0; k < max_words && !st_locked; k = k + 1) @(posedge rx_clk);
            if (st_locked) t_ns = ($time - t0) / 1000;
        end
    endtask

    // the alignment the checker should report: the pattern bit of RXDATA[0]
    // for the words that arrived with its word counter at 0
    task expect_align(output integer phi);
        integer k;
        begin
            phi = -1;
            for (k = 0; k < 2 * NW && phi < 0; k = k + 1) begin
                @(negedge rx_clk);
                if (dut.rq == 0 && idx_raw >= 0) phi = idx_raw % NBITS;
            end
        end
    endtask

    task show(input [8*40-1:0] tag);
        begin
            $display("  %0s: state %0d locked %0d inv %0d align %0d matches %0d errors %0d/%0d words %0d losses %0d attempts %0d",
                     tag, st_state, st_locked, st_inv, st_align, st_matches, st_err_bits, st_err_words,
                     st_words, st_losses, st_attempts);
        end
    endtask

    // ---------------------------------------------------------------- tests
    integer t, phi, phi0, k, e0, tmax, trial, lat, gw;
    initial begin
        tmax = 0;
        // let the player run, then the receiver comes out of reset with the
        // channel already carrying 1500 words of noise (the CDR settling)
        rx_words(50);
        channel(1234, 1500);
        rx_words(10);
        rx_ready = 1;

        $display("1. power-up pattern (PRBS-15 in bank 0), 1500 noisy words first");
        wait_lock(20000, t);
        check(t > 0, "no lock on the power-up pattern");
        show("locked");
        $display("     lock took %0d ns after rx_ready (1500 noise words = %0d ns of it)", t, 1500 * TXP / 1000);
        expect_align(phi);
        check(st_align == phi, "alignment differs from the channel's");
        $display("     alignment %0d, channel says %0d", st_align, phi);
        pulse_clear;
        rx_words(20000);
        check(st_err_bits == 0 && st_words > 19000, "errors on a clean channel");
        show("20000 clean words");

        $display("2. 37 single-bit errors injected, one 3-bit burst");
        pulse_clear;
        rx_words(10);
        e0 = rx_word_no + 100;
        n_inject = 0; inj_next = 0;
        for (k = 0; k < 37; k = k + 1) begin
            inject_at[k] = e0 + 97 * k; inject_bit[k] = (k * 7) % W; n_inject = n_inject + 1;
        end
        inject_at[37] = e0 + 5000; inject_bit[37] = 3;      // a 3-bit burst in one word
        inject_at[38] = e0 + 5000; inject_bit[38] = 4;
        inject_at[39] = e0 + 5000; inject_bit[39] = 19;
        n_inject = 40;
        rx_words(6000);
        check(st_err_bits == 40 && st_err_words == 38, "injected errors not counted exactly");
        check(st_locked && st_losses == 0, "lost lock on sparse errors");
        show("after injection");

        $display("3. random rotations and word slips: re-lock from scratch each time");
        for (trial = 0; trial < 12; trial = trial + 1) begin
            lat = 300 + ({$random(seed)} % 12000);
            rx_ready = 0;
            gw = 200 + ({$random(seed)} % 800);
            channel(lat, gw);
            rx_words(5);
            rx_ready = 1;
            wait_lock(20000, t);
            expect_align(phi);
            if (t - gw * TXP / 1000 > tmax) tmax = t - gw * TXP / 1000;
            check(t > 0, "no lock");
            check(st_align == phi, "alignment differs from the channel's");
            pulse_clear;
            rx_words(3000);
            check(st_err_bits == 0, "errors after lock");
            $display("     latency %5d bits (rotation %2d, word offset %3d), %3d noise words: locked %5d ns after the noise, align %4d (channel %4d), errors %0d",
                     lat, lat % W, (lat / W) % NW, gw, t - gw * TXP / 1000, st_align, phi, st_err_bits);
        end

        $display("4. designed pattern loaded into bank 1, then played: the checker follows");
        $readmemh("tb/out/designed.mem", pat);
        load_bank(1);
        switch_to(1, t);
        check(t > 0 && act_cfg == 3'b001, "no lock after the bank switch");
        $display("     re-locked %0d ns after the transmitter switched", t);
        expect_align(phi);
        check(st_align == phi, "alignment differs from the channel's");
        pulse_clear; rx_words(6000);
        check(st_err_bits == 0, "errors on the designed pattern");
        show("designed pattern");

        $display("5. inverted loop");
        invert = 1;
        rx_words(3000);
        wait_lock(20000, t);
        check(t >= 0 && st_inv == 1, "no inverted lock");
        pulse_clear; rx_words(3000);
        check(st_err_bits == 0 && st_losses == 0, "errors on the inverted loop");
        show("inverted");
        invert = 0;
        rx_words(3000); wait_lock(20000, t);
        check(st_inv == 0, "did not return to non-inverted");

        $display("6. one bit slips (the flip-flop crosses an eye edge): lose lock, find align + 1");
        expect_align(phi0);
        pulse_clear;
        rx_words(100);
        @(posedge rx_clk) rp = rp + 1;
        rx_words(3000);
        wait_lock(20000, t);
        expect_align(phi);
        check(st_losses == 1, "loss not counted");
        check(st_unlocked == 1, "unlocked flag not set");
        check(st_align == phi && phi == (phi0 + 1) % NBITS, "alignment not one bit on");
        $display("     alignment before %0d, after %0d (channel %0d), losses %0d", phi0, st_align, phi, st_losses);

        $display("7. pattern A (period 3000 bits): two matching positions, still clean");
        $readmemh("tb/out/pat_a.mem", pat);
        load_bank(0); switch_to(0, t);
        pulse_clear; rx_words(6000);
        check(st_locked && st_err_bits == 0, "errors on pattern A");
        show("pattern A");
        check(st_matches == 2, "pattern A should match at two positions");

        $display("8. pattern B (second half = first half inverted) through an inverted loop");
        $readmemh("tb/out/pat_b.mem", pat);
        invert = 1;
        load_bank(1); switch_to(1, t);
        expect_align(phi);
        pulse_clear; rx_words(6000);
        check(st_locked && st_err_bits == 0, "errors on inverted pattern B");
        show("pattern B, inverted loop");
        $display("     reported inv %0d, align %0d; channel align %0d: an inverted B is B shifted by 3000",
                 st_inv, st_align, phi);
        check(st_align == (phi + 3000) % NBITS && st_inv == 0, "expected the half-period equivalence");
        invert = 0;                  // B through a straight loop is B shifted back: a slip of 3000
        for (k = 0; k < 2000 && st_locked; k = k + 1) @(posedge rx_clk);
        wait_lock(20000, t);

        $display("9. noise 100 ppm: acquire and count every error");
        $readmemh("tb/out/designed.mem", pat);
        noise_ppm = 100;
        load_bank(0); switch_to(0, t);
        check(t >= 0, "no lock at 1e-4");
        pulse_clear; rx_words(5);
        noise_errs = 0;
        rx_words(50000);
        k = noise_errs;               // the last few words are still in the pipeline
        rx_words(20);
        $display("     injected %0d (+%0d in flight), counted %0d, losses %0d", k, noise_errs - k, st_err_bits, st_losses);
        check(st_err_bits >= k - 5 && st_err_bits <= noise_errs + 5 && st_losses == 0, "noise count off");

        $display("10. noise 2 %%: stays locked and counts (a bad eye is measured, not lost)");
        noise_ppm = 20000;
        pulse_clear; rx_words(5);
        noise_errs = 0;
        rx_words(20000);
        k = noise_errs;
        rx_words(20);
        $display("     injected %0d, counted %0d, locked %0d, losses %0d", k, st_err_bits, st_locked, st_losses);
        check(st_locked && st_losses == 0 && st_err_bits >= k - 50 && st_err_bits <= noise_errs + 50, "2 % noise");
        noise_ppm = 0;

        $display("11. low-band pattern (runs up to 59 bits; 266 rotations' windows recur): 30 random rotations, 3 inverted");
        $readmemh("tb/out/pat_lb.mem", pat);
        load_bank(1); switch_to(1, t);
        check(t >= 0, "no lock after switching to the low-band pattern");
        e0 = 0;
        for (trial = 0; trial < 33; trial = trial + 1) begin
            lat = 300 + ({$random(seed)} % 12000);
            invert = (trial >= 30);
            rx_ready = 0;
            pulse_clear;
            channel(lat, 200);
            rx_words(5);
            rx_ready = 1;
            wait_lock(40000, t);
            expect_align(phi);
            check(t > 0, "no lock on the low-band pattern");
            check(st_align == phi, "low-band alignment differs from the channel's");
            check(st_inv == invert, "low-band polarity wrong");
            k = st_attempts;
            if (k > 1) e0 = e0 + 1;
            pulse_clear; rx_words(3000);
            check(st_err_bits == 0 && st_losses == 0, "errors on the low-band pattern");
            $display("     latency %5d bits, inverted %0d: locked %5d ns after the noise, attempts %0d, align %4d (channel %4d), errors %0d",
                     lat, invert, t - 200 * TXP / 1000, k, st_align, phi, st_err_bits);
        end
        $display("     %0d of 33 locks needed more than one capture (a recurring window matched the wrong place first)", e0);
        invert = 0;
        rx_words(3000); wait_lock(20000, t);

        $display("12. dead line (all zeros): no lock");
        rx_ready = 0; rx_words(5);
        rx_run = 0; rxdata <= 0;
        rx_ready = 1;
        rx_words(30000);
        check(!st_locked, "locked onto a dead line");
        show("dead line");

        $display("longest lock time in test 3, from the end of the noise: %0d ns", tmax);
        if (fails == 0) $display("ALL TESTS PASSED");
        else            $display("%0d FAILURES", fails);
        $finish;
    end
endmodule
`default_nettype wire
