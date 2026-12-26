// tb_mem_gate.v - the four pattern memories' read enables, each in its own read clock's domain, through resets and lost references.
//
// A memory here is damaged by any read-clock edge that follows the last one by less than 4 ns while its enable is high.  Without
// the gates the same clocks must damage it.  The stand-in for the transceivers:
// - a transmitter reset resets the PLL some clocks later; then all four clocks go bad, and only 1 to 6 clocks after that the lock
//   falls.  On the Brain-1 the lock was soon enough every time (48576 resets); here it is not, on purpose: the shut may not lean on it.
// - the recovered clocks run right, at 30 MHz, or not at all when the reset is asked for.
// - a lost reference stops the transmit clocks and disturbs the recovered ones at once; "reference lost" rises later.
// - a transmit MMCM that loses its lock with the reference there disturbs one transmit clock; the lock line falls 1 to 6 clocks later.
// The state of 2026-12-25 (commit 6f353aa) fails this: tb/old_gate.sh shows it.
`timescale 1ns/1ps
`default_nettype none
module tb_mem_gate;
    localparam GOOD = 0, BAD = 1, SLOW = 2, STOP = 3;
    reg clk = 0; always #4 clk = ~clk;
    reg [1:0] req = 0;  reg tx_ready = 0, rx_ready = 0, ref_lost = 0, clear = 0, let_out = 0, always_on = 0;
    wire [1:0] rst, tx_ren, rx_ren;  wire lost_ref, lost_tx, stale, mute;  wire lost = lost_ref | lost_tx;
    integer how [0:3];                          // the clocks: sent copies' 0, 1; reference copies' 2, 3
    reg [3:0] ck = 4'b0000;
    wire [3:0] en = {rx_ren, tx_ren};
    mem_gates #(.WAIT(64)) dut (.clk(clk), .req(req), .tx_ready(tx_ready), .rx_ready(rx_ready), .ref_lost(ref_lost), .clear(clear), .let_out(let_out),
        .always_on(always_on), .rst(rst), .lost_ref(lost_ref), .lost_tx(lost_tx), .stale(stale), .mute(mute), .tx_clk(ck[1:0]), .rx_clk(ck[3:2]), .tx_ren(tx_ren), .rx_ren(rx_ren));

    integer seed = 7, hurt [0:3], open_hurt = 0, reads [0:3], late = 0, i;
    realtime last [0:3], shut_at [0:3];
    initial for (i = 0; i < 4; i = i + 1) begin how[i] = GOOD; hurt[i] = 0; reads[i] = 0; last[i] = 0; shut_at[i] = 0; end
    genvar g;
    generate for (g = 0; g < 4; g = g + 1) begin : c
        always case (how[g])
            BAD:     begin #(0.3 + ($urandom(seed) % 40) / 10.0) ck[g] = ~ck[g]; end
            SLOW:    begin #16.667 ck[g] = ~ck[g]; end
            STOP:    #0.5;
            default: begin #2.667 ck[g] = ~ck[g]; end
        endcase
        always @(posedge ck[g]) begin
            if ($realtime - last[g] < 4.0) begin open_hurt = open_hurt + 1; if (en[g]) hurt[g] = hurt[g] + 1; end
            else if (en[g]) reads[g] = reads[g] + 1;
            last[g] = $realtime;
        end
        // an enable that falls beside its clock could itself break the memory's timing: only a clock that stands still may see that
        always @(negedge en[g]) begin shut_at[g] = $realtime; if ($realtime > 1 && how[g] != STOP && $realtime - last[g] > 0.01) late = late + 1; end
    end endgenerate
    function integer sum(input integer from, input integer to); integer k; begin sum = 0; for (k = from; k <= to; k = k + 1) sum = sum + hurt[k]; end endfunction

    // the transceivers under a reset of the transmitters, or of the receivers alone
    integer kind = 0, lag = 3, d = 0;
    always @(posedge rst[0]) begin
        repeat (3) @(posedge clk); tx_ready <= 0;
        repeat (d) @(posedge clk);
        for (i = 0; i < 4; i = i + 1) how[i] = BAD;
        repeat (lag) @(posedge clk); rx_ready <= 0;
        wait (!rst[0]); #2000 for (i = 0; i < 4; i = i + 1) how[i] = GOOD;
        #1000 @(posedge clk) rx_ready <= 1; repeat (kind == 0 ? 0 : 40) @(posedge clk); tx_ready <= 1;
    end
    always @(posedge rst[1]) if (!rst[0]) begin
        repeat (3) @(posedge clk); rx_ready <= 0; how[2] = BAD; how[3] = BAD;
        wait (!rst[1]); #1000 how[2] = GOOD; how[3] = GOOD; #500 @(posedge clk) rx_ready <= 1;
    end
    // what a reset finds
    integer resets = 0, open_tx = 0, open_rx = 0, n_rx = 0, rx_open = 0, tx_shut = 0;  realtime least = 1e9;
    always @(posedge rst[0]) begin
        resets = resets + 1;  open_tx = open_tx + |tx_ren;  open_rx = open_rx + |rx_ren;
        for (i = 0; i < 4; i = i + 1) if (!en[i] && $realtime - shut_at[i] < least) least = $realtime - shut_at[i];
    end
    always @(posedge rst[1]) if (!rst[0]) begin n_rx = n_rx + 1; rx_open = rx_open + |rx_ren; tx_shut = tx_shut + (tx_ren != 2'b11); end
    integer early = 0;
    always @(posedge rx_ren[0] or posedge rx_ren[1]) if (tx_ren != 2'b11 && !always_on) early = early + 1;

    integer fails = 0, k, a, b, r0, r1, nr, stuck = 0, w, h0, h1, n_open, n_again, n_flag, n_stale, n_clr, n_noclr, before;
    task chk(input ok, input [8*110-1:0] what); begin if (!ok) begin fails = fails + 1; $display("FAIL %0s", what); end else $display("ok   %0s", what); end endtask
    task opened(output ok);                     // all four open again, and reading, within 6 us
        begin w = 0; while (en != 4'b1111 && w < 6000) begin #1 w = w + 1; end
        r0 = reads[0]; r1 = reads[3]; #300 ok = (en == 4'b1111) && reads[0] > r0 && reads[3] > r1; end
    endtask
    task ask(input [1:0] which, input integer len);
        begin @(posedge clk) req <= which; repeat (len) @(posedge clk); req <= 0; end
    endtask
    task pulse_clear; begin @(posedge clk) clear <= 1; @(posedge clk) clear <= 0; #40; end endtask
    task pulse_out; begin @(posedge clk) let_out <= 1; @(posedge clk) let_out <= 0; #40; end endtask
    // `mute`: with either mark in the same clock, and until its own word, which counts only when no mark is left
    integer m_late = 0, m_kept = 0, m_gone = 0, m_rose = 0;  reg lost_d = 0;
    always @(posedge clk) begin lost_d <= lost; if (lost && !mute) m_late = m_late + 1; end
    always @(posedge mute) m_rose = m_rose + 1;
    task heard; begin                       // the memories are open again: still mute, then not
        m_kept = m_kept + !mute;  pulse_out;  m_gone = m_gone + mute; end endtask
    reg ok;
    initial begin
        #500 chk(en == 0 && rst == 0, "after configuration: shut, no reset by itself");
        ref_lost <= 1; #500 ref_lost <= 0; #100 chk(!lost, "no reference yet, before the first opening: not taken for a loss");
        ref_lost <= 1; @(posedge clk) tx_ready <= 1; rx_ready <= 1; #3000 chk(en == 0 && !lost, "ready, but no reference: shut");
        chk(!mute, "  and no mute: TX_EN's own interlock covers the time before the first opening");
        ref_lost <= 0; opened(ok); chk(ok && !lost, "open when ready and with a reference");

        // ---- resets of the transmitters, with the recovered clocks right, slow or standing still when they are asked for
        for (kind = 0; kind < 4; kind = kind + 1) begin
            a = open_tx; b = open_rx; h0 = sum(0, 1); h1 = sum(2, 3); nr = resets; before = open_hurt; least = 1e9; stuck = 0;
            for (k = 0; k < 150; k = k + 1) begin
                lag = 1 + k % 6;  d = (k * 7) % 80;
                if (kind == 1) begin how[2] = SLOW; how[3] = SLOW; end
                if (kind >= 2) begin wait (ck[2] == kind[0]); how[2] = STOP; wait (ck[3] == kind[0]); how[3] = STOP; end    // low, high
                #(200 + $urandom(seed) % 50);
                ask(2'b01, (k % 3 == 0) ? 1 : (k % 3 == 1) ? 40 : 400);
                wait (rst == 0 && !tx_ready);
                ref_lost <= k[0];  #100 ref_lost <= 0;                  // whatever the flag does during a reset is the reset's
                opened(ok); if (!ok) stuck = stuck + 1;
            end
            $display("     150 resets of the transmitters, recovered clocks %0s: %0d edges too early", kind == 0 ? "right" : kind == 1 ? "at 30 MHz" : kind == 2 ? "standing low" : "standing high", open_hurt - before);
            $display("     found open at the reset: a sent copy %0d times, a checker's %0d times; shut at least %0.0f ns before it", open_tx - a, open_rx - b, least);
            chk(resets - nr == 150 && stuck == 0, "  all four open again after each reset");
            chk(open_tx == a && open_rx == b && least >= 50, "  all four shut before the reset, 50 ns at least");
            chk(sum(0, 1) == h0, "  no early edge at a sent copy with its enable on");
            chk(sum(2, 3) == h1, "  no early edge at a checker's copy with its enable on");
            chk(open_hurt - before > 1000, "  the same edges would have hit memories that are always on");
        end
        chk(early == 0, "a checker's copy never opens before the sent ones");
        chk(!lost, "none of these resets counts as a loss");

        // ---- resets of the receivers alone
        h0 = sum(0, 3);
        for (k = 0; k < 50; k = k + 1) begin ask(2'b10, 1 + 20 * (k % 3)); wait (rst[1]); wait (!rx_ready); opened(ok); if (!ok) stuck = stuck + 1; end
        chk(n_rx == 50 && rx_open == 0 && stuck == 0 && sum(0, 3) == h0, "50 resets of the receivers: theirs shut before, no bad edge, open again");
        chk(tx_shut == 0, "  and the sent copies stay open: the transmitters play on");
        for (k = 0; k < 50; k = k + 1) begin ask(2'b11, 100); wait (rst == 0 && !tx_ready); opened(ok); if (!ok) stuck = stuck + 1; end
        chk(stuck == 0 && sum(0, 3) == h0, "50 resets of both: no bad edge, open again");

        // ---- the reference goes away, unannounced.  The ready lines stay up, as the lock bit did on the Brain-1
        n_open = 0; n_again = 0; n_flag = 0; n_stale = 0; n_clr = 0; n_noclr = 0; before = 0; stuck = 0; h1 = 0;
        for (k = 0; k < 100; k = k + 1) begin
            h0 = sum(0, 3);
            how[0] = STOP; how[1] = STOP; how[2] = (k % 2) ? SLOW : BAD; how[3] = (k % 4 == 3) ? STOP : BAD;
            #(k * 5) ref_lost <= 1;                                     // 0 to 0.5 us late
            #300 before = before + (sum(0, 3) - h0); h0 = sum(0, 3);
            n_open = n_open + (en != 0);  n_flag = n_flag + (lost_ref && !lost_tx && stale);
            pulse_clear;  pulse_out;  n_clr = n_clr + (en != 0 || !lost || !mute);  // too early: still away, no reset
            #(500 + 10 * k);
            for (i = 0; i < 4; i = i + 1) how[i] = BAD;                 // it comes back, and all clocks pull in
            #200 ref_lost <= 0;  #1500 for (i = 0; i < 4; i = i + 1) how[i] = GOOD;
            #3000 n_again = n_again + (en != 0);
            pulse_clear;  pulse_out;  n_noclr = n_noclr + (en != 0 || !lost || !mute);  // the reference is back, but no reset has followed
            ask(2'b11, 20);  wait (rst == 0 && !tx_ready);  wait (tx_ready);  #3000;
            pulse_out;  n_stale = n_stale + (stale || !lost || !mute || en != 0);   // reset, not compared
            h1 = h1 + (sum(0, 3) - h0);
            pulse_clear;  opened(ok);  if (!ok || lost) stuck = stuck + 1;  heard;
        end
        $display("     100 lost references: %0d early edges with an enable on BEFORE the flag had shut the memories.  Nothing here prevents those", before);
        chk(n_open == 0, "300 ns after `reference lost` all four are shut");
        chk(n_flag == 100, "  each loss leaves its mark");
        chk(n_again == 0, "  the reference comes back: they stay shut");
        chk(h1 == 0, "  no early edge with an enable on, from the flag to the end of the reset");
        chk(n_clr == 0 && n_noclr == 0, "  software's word without a transmitter reset changes nothing");
        chk(n_stale == 0, "  a reset without software's word opens nothing");
        chk(stuck == 0, "  a reset and the word: open again, the mark gone");
        chk(m_rose == 100 && m_late == 0, "  each loss mutes TX_EN in the clock of its mark");
        chk(m_kept == 0, "  the memories are open again: still mute");
        chk(m_gone == 0, "  software's second word takes the mute away");

        // ---- one transmit clock loses its lock, the reference is there: the same treatment, a mark of its own
        n_open = 0; n_again = 0; n_flag = 0; n_stale = 0; n_clr = 0; n_noclr = 0; before = 0; stuck = 0; h1 = 0;
        for (k = 0; k < 100; k = k + 1) begin
            h0 = sum(0, 3);
            how[k % 2] = (k % 3) ? BAD : STOP;
            repeat (1 + k % 6) @(posedge clk);  tx_ready <= 0;
            repeat (k % 5 == 0 ? 1 : 100) @(posedge clk);
            if (k % 5 == 0) tx_ready <= 1;                              // seen for one clock only
            #300 before = before + (sum(0, 3) - h0); h0 = sum(0, 3);
            n_open = n_open + (en != 0);  n_flag = n_flag + (lost_tx && !lost_ref && stale);
            #500 how[k % 2] = GOOD;  tx_ready <= 1;
            #3000 n_again = n_again + (en != 0);
            pulse_clear;  pulse_out;  n_noclr = n_noclr + (en != 0 || !lost_tx || !mute);
            ask(2'b11, 20);  wait (rst == 0 && !tx_ready);  wait (tx_ready);  #3000;
            pulse_out;  n_stale = n_stale + (stale || !lost || !mute || en != 0);
            if (k % 4 == 0) begin                                       // and again, after the reset and before software's word
                @(posedge clk) if (k % 8 == 0) ref_lost <= 1; else tx_ready <= 0;
                @(posedge clk) ref_lost <= 0;  tx_ready <= 1;  #3000;
                pulse_clear;  pulse_out;  n_clr = n_clr + (en != 0 || !lost || !stale || !mute);
                ask(2'b11, 20);  wait (rst == 0 && !tx_ready);  wait (tx_ready);  #3000;
            end
            h1 = h1 + (sum(0, 3) - h0);
            pulse_clear;  opened(ok);  if (!ok || lost) stuck = stuck + 1;  heard;
        end
        $display("     100 transmit clocks that lost their lock: %0d early edges with an enable on before the lock line had shut the memories", before);
        chk(n_open == 0, "300 ns after a transmit clock's lock fell all four are shut, also when it fell for one clock");
        chk(n_flag == 100, "  each leaves the other mark, not the reference's");
        chk(n_again == 0, "  the lock comes back: they stay shut");
        chk(h1 == 0, "  no early edge with an enable on, from the lock line to the end of the reset");
        chk(n_noclr == 0, "  software's word without a transmitter reset changes nothing");
        chk(n_stale == 0, "  a reset without software's word opens nothing");
        chk(n_clr == 0, "  another loss between the reset and the word asks for another reset");
        chk(stuck == 0, "  a reset and the word: open again, the marks gone");
        chk(m_rose == 200 && m_late == 0 && m_kept == 0 && m_gone == 0, "  and muted like the others, until the second word");
        // a loss between the two words
        ref_lost <= 1; #2000 ref_lost <= 0; #3000 ask(2'b11, 20); wait (rst == 0 && !tx_ready); wait (tx_ready); #3000 pulse_clear; opened(ok);
        // ... in the very clock of the second word, and gone in the next: nothing sets the mute a second time
        @(posedge clk) begin ref_lost <= 1; let_out <= 1; end  @(posedge clk) begin ref_lost <= 0; let_out <= 0; end  #200 ok = ok & mute & lost_ref & !lost_tx;
        #3000 ask(2'b11, 20); wait (rst == 0 && !tx_ready); wait (tx_ready); #3000 pulse_clear;  ok = ok & !lost & mute;
        @(posedge clk) begin tx_ready <= 0; let_out <= 1; end  @(posedge clk) begin tx_ready <= 1; let_out <= 0; end  #200 ok = ok & mute & lost_tx & !lost_ref;
        #3000 ask(2'b11, 20); wait (rst == 0 && !tx_ready); wait (tx_ready); #3000;
        chk(ok && mute, "a loss of either kind, one clock long, in the clock of the second word: mute");
        pulse_clear; ask(2'b01, 20); wait (rst == 0 && !tx_ready); wait (tx_ready); #3000;
        chk(!lost && mute, "a reset between the two words: no mark, still mute");
        pulse_out; chk(!mute, "  until the second word");
        how[0] = STOP; how[1] = STOP; tx_ready <= 0; #100 ref_lost <= 1; #300;
        chk(lost_ref && lost_tx && en == 0, "a lost reference that takes the lock with it leaves both marks");
        #500 how[0] = GOOD; how[1] = GOOD; tx_ready <= 1; ref_lost <= 0; #3000 ask(2'b11, 20); wait (rst == 0 && !tx_ready); wait (tx_ready); #3000 pulse_clear; opened(ok);
        chk(ok && !lost, "  a reset and one word take both away");  pulse_out;
        chk(late == 0, "no enable ever fell beside its running clock");

        always_on = 1;  h0 = sum(0, 3);  lag = 3;  d = 5;  ask(2'b01, 5);  wait (rst == 0 && !tx_ready);  opened(ok);
        chk(ok && sum(0, 3) > h0, "held open (the bench build's switch): the memories are hit, so this model can show damage");
        if (fails == 0) $display("ALL TESTS PASSED"); else $display("%0d FAILURES", fails);
        $finish;
    end
endmodule
`default_nettype wire
