#!/bin/bash
# run_from_pc.sh <address> look|run|clocks|lanes|wanted|memory|places|hold|losses|loss|txen|silence|back [lanes2|share|five|slow] - the bench run from the PC, over ssh only (never
# JTAG).  Nothing happens without a second word.  Claim the board first with whoever looks after it, and tell the users of the
# far ends of the cables.  README.md says what must be true before anything is loaded.
#   look    reads only: supplies, FCLK0, who uses /dev/mem, what else runs
#   run     copies to /tmp/dctx_bare, checks again, loads the bitstream through /dev/xdevcfg, runs every step, fetches the log
#   clocks, lanes, wanted, memory   the same load, then lanes_and_clocks.py or ram_damage.py (N=100 resets) and their analysis
#   places  the same load (`five`), then N=200 resets by dctx.py's own code, each lane's pattern start looked for on other ways
#           (places.py), and analyse_places.py;   hold  N=100 bursts of BURST=20 resets in each of four settings (word_hold.py)
#   losses  the same load (`five`), then N=100 times a reference that goes away for 1 ms, with the gate off and on (word_hold.py)
#   loss    the same load, then one such loss as dctx.py shows it to its user (loss_by_hand.py)
#   txen    the same load, then N=40 lost clocks with TX_EN carried to the TRIG pad and read back there: it falls, and returns (tx_en.py)
#   silence the same load, then `dctx.py watch` at work and N=40 lost clocks: for how long no pattern is sent; then 8 more with a damaged
#           pattern each and `watch --reload` (watch_silence.py)
#   back    transceivers in reset, pads off, /tmp/dctx_bare and dctx.py's two lock files deleted; nothing else is touched
# The logs go to gateware/build/brain1_bare/log/.
set -e
here=$(cd "$(dirname "$0")" && pwd)
host=$1; what=$2; case $what in places|hold|losses|loss|txen|silence) v=${3:-five} ;; *) v=${3:-lanes2} ;; esac; soak=${SOAK:-300}; n=${N:-100}
[ -n "$host" ] && [ -n "$what" ] || { sed -n 2,18p "$0"; exit 2; }
S="ssh -o BatchMode=yes -o ConnectTimeout=10 root@$host"
gw=$(cd "$here/../../.." && pwd); build=$gw/build/brain1_bare; bit=$build/$v/out/dctx_bare.bit
# the design's own patterns; the low-band one is made by sim/LOW_BAND.md's recipe and git ignores it
files="$here/bare_run.py $here/lanes_and_clocks.py $here/ram_damage.py $here/places.py $here/word_hold.py $here/loss_by_hand.py $here/watch_silence.py $here/tx_en.py $gw/sw/dctx.py $gw/sw/dctx_pattern.py $gw/sw/podi2c.py $gw/../sim/pattern_A.txt $gw/../sim/pattern_B.txt $gw/../build/pattern_lb_6000.txt"
mkdir -p "$build/log"; log=$build/log/$(date +%Y%m%d_%H%M%S)_${what}_$v.txt
put() { $S 'mkdir -p /tmp/dctx_bare'; scp -O -q -o BatchMode=yes $files "$@" root@"$host":/tmp/dctx_bare/; }
# load COMMAND: `pre` ends it when another program has /dev/mem open, FCLK0 is not 125 MHz or bank 34 is not at 3.3 V
load() {
    put "$bit"
    want=$(md5sum < "$bit" | cut -d" " -f1)
    $S "cd /tmp/dctx_bare && python3 bare_run.py pre && [ \$(md5sum < dctx_bare.bit | cut -d' ' -f1) = $want ] && sync && cat dctx_bare.bit > /dev/xdevcfg && sleep 1 && echo loaded, prog_done=\$(cat /sys/devices/soc0/amba/f8007000.devcfg/prog_done) && $1" || echo "ENDED WITH A FAILED STEP"
}
get() { scp -O -q -o BatchMode=yes root@"$host":/tmp/dctx_bare/"${1:-result}.json" "${log%.txt}$2.json"; }
{
case $what in
look) put; $S 'uptime; ls /tmp; ps | grep -v "\[" | tail -n 25; cd /tmp/dctx_bare && python3 bare_run.py pre' ;;
run) load "python3 bare_run.py run --soak $soak"; get || true ;;
clocks) load "python3 lanes_and_clocks.py clocks result.json"; get; python3 "$here/analyse_beats.py" clocks "${log%.txt}.json" ;;
lanes) load "python3 lanes_and_clocks.py lanes result.json $n both"; get; python3 "$here/analyse_beats.py" lanes "${log%.txt}.json" ;;
wanted) f=; [ "$v" = five ] && f=five; load "python3 lanes_and_clocks.py wanted result.json $n $f"; get; python3 "$here/analyse_beats.py" lanes "${log%.txt}.json" ;;
memory) load "python3 -u ram_damage.py result.json $n ungated && python3 -u ram_damage.py result.json $n gated"; get || true ;;
places) load "python3 -u places.py result.json ${N:-200}"; get; python3 "$here/analyse_places.py" "${log%.txt}.json" ;;
hold) load "python3 -u word_hold.py result.json $n ${BURST:-20}"; get || true ;;
losses) load "python3 -u word_hold.py result.json $n reference"; get || true ;;
loss) load "python3 -u loss_by_hand.py" ;;
txen) load "python3 -u tx_en.py result.json ${N:-40}"; get || true ;;
silence) load "python3 -u watch_silence.py result.json ${N:-40} && python3 -u watch_silence.py result2.json 8 reload"; get || true; get result2 _reload || true ;;
back) $S 'cd /tmp/dctx_bare && python3 bare_run.py quiet; cd /; rm -r /tmp/dctx_bare; rm -f /tmp/dctx.lock /tmp/dctx.lock.watch; ls /tmp' ;;
*) echo "look, run, clocks, lanes, wanted, memory, places, hold, losses, loss, txen, silence or back"; exit 2 ;;
esac
} 2>&1 | tee "$log"
