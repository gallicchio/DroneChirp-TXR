#!/bin/bash
# launch.sh NAME SEED [VAR=VALUE ...] -- the final rework (P27 legs, P28 Y, RX escapes, P29 keep-outs, coupled pairs)
# from SRC (default build/podfix/src/rw2.kicad_pcb) in build/podfix/runs/NAME, a copy of the main tree's gen/ (tools/
# and sim/ linked).  VAR=VALUE pairs go into the run's environment (DRONECHIRP_PAIR_SERVER=DIR, SRC=..., LINK_PAIRS=1
# links gen/pairs.py to the main tree's, for the pair server's reloads).  Records the run's own process group id.
M=$(cd "$(dirname "$(readlink -f "$0")")/../.." && pwd); PFX=$M/build/podfix
N=$1; SEED=$2; shift 2; W=$PFX/runs/$N
SRC=$PFX/src/rw2.kicad_pcb; LINK_PAIRS=0; EXTRA=""
RIP_ONLY=""
for kv in "$@"; do case $kv in SRC=*) SRC=${kv#SRC=};; LINK_PAIRS=*) LINK_PAIRS=${kv#LINK_PAIRS=};; RIP_ONLY=*) RIP_ONLY=${kv#RIP_ONLY=};; *) EXTRA="$EXTRA $kv";; esac; done
rm -rf $W; mkdir -p $W/build $W/hardware
cp -r $M/gen $W/; ln -s $M/tools $W/tools; ln -s $M/sim $W/sim
[ "$LINK_PAIRS" = 1 ] && rm -f $W/gen/pairs.py && ln -s $M/gen/pairs.py $W/gen/pairs.py
cp -r $M/hardware/lib $M/hardware/checks $M/hardware/*.kicad_sch $M/hardware/*.kicad_pro $M/hardware/*.kicad_dru $M/hardware/fp-lib-table $M/hardware/sym-lib-table $W/hardware/ 2>/dev/null
cp $M/build/netclasses.json $M/build/placement.json $W/build/
RIP=LOOP0_P,LOOP0_N,LOOP1_P,LOOP1_N,TX0_P,TX0_N,TX1_P,TX1_N,RX0_P,RX0_N,RX1_P,RX1_N,REFCLK_P,REFCLK_N,P2C_CLK_P,P2C_CLK_N,INJ0_P,INJ0_N,INJ1_P,INJ1_N,S_RX_SEL
# (Pod fix agent 4: P30 re-drew the GNSS chains' ends; their old planned copper would come back as router copper)
RIP=$RIP,G0_N1,G1_N1,G0_D,G1_D,G0_V3,G1_V3
# RIP_ONLY=NET,NET: those alone (a rework from a board that already has the pairs and the P30 copper)
[ -n "$RIP_ONLY" ] && RIP=$RIP_ONLY
cat > $W/run.sh <<EOS
#!/bin/bash
cd $W
echo \$\$ > $W/run.pid
export COSTASLINK_ROUTE_SEED=$SEED DRONECHIRP_REPAIR_S=2400 DRONECHIRP_REPAIR_MORE=1 DRONECHIRP_SIG_POP=4 DRONECHIRP_REWORK_ONLY=1 DRONECHIRP_REWORK_SNAPSHOT=$W/imported.kicad_pcb DRONECHIRP_SNAPSHOT=$W/first_pass.kicad_pcb $EXTRA
exec nice -n 5 python3 gen/board.py --rework $SRC --rip '$RIP'
EOS
chmod +x $W/run.sh
cd $W && setsid nohup ./run.sh > $W/route.log 2>&1 < /dev/null &
sleep 2
echo "$N seed $SEED: process group $(cat $W/run.pid) (stop: kill -- -$(cat $W/run.pid)); log $W/route.log"
