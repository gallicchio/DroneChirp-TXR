# DroneChirp: the coordinator's hand-off (2026-12-10; updated through the nights; resume point added 2026-12-20, section 0)

*This is for the next agent coordinating both DroneChirp boards. Bell was rebooted at about 10:00 PST on 2026-12-10,
so no job from before then is still running. Every time below was read from `date` or a commit.*

## 0. RESUME HERE (updated 2026-12-24 22:06)
**2026-12-31: the three TPS7A94 regulators' power-good dividers were wrong, and are changed (as on DroneChirp-ECP5).** The divider on FB_PG also ends the fast part of the start
(SBVS336C, figure 8-13). U404 and U405 stopped at 67 % of 3.3 V and took 128 ms from 10 to 90 %, where the clock buffer on +3V3_RF allows 20 ms. Now 10 k / 680 there and 13 k / 1.2 k at U406: 5.7
and 4.3 ms, at most 18 ms with every tolerance against it (computed: `sim/ldo_start.txt`; not measured). Values only, no copper. `sim/ldo_start.py` failed before and passes now, and is one of the
release's gates; ERC, net check, pin audit (its table now has the new values) and KiCad's DRC with schematic parity found nothing. `mfg/release/` has the old values. At bring-up look at +3V3_RF's rise with a scope.

**2026-12-29, two decisions of the owner's for the sister board, and what they mean here:**
- **DroneChirp-ECP5's heated zone** flies at the air + 45 °C with a foam sleeve on each GNSS plug ([CAMPAIGN.md](CAMPAIGN.md) 1). This pod's rule was
  not changed: with its four side jacks in the model no offset tried passes with sleeves alone ([THERMAL.md](THERMAL.md) 17), and that must be settled
  before its release. The sister's release now runs a gate for its zone; here `gen/board_info.py` says that there is none (`RELEASE_GATES_MORE`).
- **The GNSS antenna** is a Beitian BT-T009 (32 +- 2 dB, 3.3 V at least), shared with a ZED-F9P. The sister's pad was changed for it (14 dB). **This pod's
  was not**, and its on-board splitter and bias differ: choose its pad for this antenna when the pod is taken up again.


**2026-12-28: an audit of every assumption of the ECP5 board, and tutorials for a talk; no copper changed on either board, and nothing is ordered.**
The owner asked for a push on the DroneChirp designs until 2026-12-29 14:00: the hold of 2026-12-26 is lifted for work, not for orders. The audit, its lists of what stands before an order, and
the state of the tutorials are in the sister repository: `../DroneChirp-ECP5/docs/HANDOFF.md` (the paragraph of 2026-12-28) and `../DroneChirp-ECP5/docs/audit_2026-12-28/README.md`.
Much of it holds for the pod too, because the two boards share their RF, clock and GNSS circuits: the timing budget, the flip-flop's eye budget, the GNSS pad's values, the two GNSS jacks in the
heated zone. The shared files it changed are the same in both repositories (`tools/parity_check.py`). The pod's own copper was not audited by this pass.

**2026-12-26: both DroneChirp boards are on hold by the owner's word, and he leans toward dropping the pod for an ECP5 rev B with a link radio on it.**
Nothing below is to be ordered or bought until he says so. The reasons, the plan and what was checked are in [TIMING_LINK_OPTIONS.md](TIMING_LINK_OPTIONS.md), section 8.

**2026-12-26: every footprint of both boards was compared with its part, and none is wrong.** The next release asks it again by a thirteenth gate, `mfg/lands_check.py`: a part that JLCPCB has no
drawing of needs its maker's terminals written there, or the release stops and names it. No release was remade for this.

### 0.00 The pod on 2026-12-24: read this first

**Since 2026-12-28 the recommendation is not to order RC3.2 as it is:** its heated zone was computed without the four side jacks that stand in it ([THERMAL.md](THERMAL.md) 17); the cure is a change of copper, not made. What follows is as written on 2026-12-24.

**RC3.2 is the one to order; the owner decides when. RC3 and RC3.1 must not be ordered:** their six B8666 filters (FL2301-FL2303, FL3301-FL3303) stand half
off their pads, because the maker's 0.4625 mm to the rows' centres had been drawn as the distance to their outer edges. RC3.2 is RC3.1 with that land corrected and three oversold parts
replaced ([DECISIONS](review/DECISIONS.md), the last entry); `hardware/DroneChirp-TXR.kicad_pcb` has md5 **a66364d76c1b31091885fb3f4e812636**. RC3.1 was RC3 less one +5 V via that lay under the grounded body of jack J302 (the owner's
yes, 2026-12-24; [DECISIONS](review/DECISIONS.md)), and less the capacitor C424, left off the order. Its md5 was d4d0d71b4683b4d394d508367e73f618. RC3
itself (20138fa784f4) stays in `build/rc3/a24s/rc11/release/n2s517r1_2026-12-18/hw`. On 2026-12-24 the order
papers, the parts list, the checks and the firmware were brought up to the group's new rules.
[NEW_RULES_2026-12-24.md](NEW_RULES_2026-12-24.md) has a row for each of the 509 rules, with what was wrong at its top.

- **Order papers:** remarks fit the form's 200 characters, no paste on unfitted parts, live stock asked at every release. Three new
  gates hold this (`paste_check`, `order_notes`, `stock_check`). Ten part numbers or values are swapped when the BOM is written
  (`gen/parts.py` BOM_SWAP, BOM_SWAP_REF); the schematic and the board file carry them too since 20:02. **After any redraw with `gen/schematic.py`
  run `python3 tools/fields_in_step.py --write`,** or they show the old ones again.
- **The schematic was redrawn on 2026-12-29** (framed sections with boxes that say why: [SCHEMATIC_STYLE.md](SCHEMATIC_STYLE.md)); the netlist is the same.
  `gen/schematic.py` without an argument now draws netlist revision 11, the board's, into `hardware/`; before, it would have written RC2.1's circuit there.
  Older revisions are drawn by `gen/` as it stood at commit c9bd78d. After a redraw: `fields_in_step.py --write`, then `sch_check.py` (it exports
  `hardware/checks/netlist.net`), then the audits: they read that file, and between 2026-12-24 and this day it was older than the schematic.
- **`mfg/release/` is RC3.2's release of 2026-12-24 22:18,** all twelve gates passed, parity included. Against RC3.1's of 21:33 (kept in
  `build/rc3/release_copies/release_rc31_2026-12-24_2133`, with the earlier ones) it differs in: the top copper, mask and paste at the six B8666; three part codes on the BOM; the places of J406, J901 and
  J902 in the upload placement file, 0.176 mm; dates. C424 stays off the BOM, the placement file and the paste, because it stands under the mated TELEM plug.
- **The synthesizer's loop was computed 2 pi too strong; the firmware's pump is set anew** (computed: 80 kHz, 156 fs at the flight's 125 MHz; no part changed).
- **Must be bought and sent in (consigned):** B39162B8666L210, LFCV-1450+, ADL5904ACPZN-R7 and the shield clips S0911-46R. **What to buy, how many and where is one page: [release_shopping_list.md](../mfg/release_shopping_list.md).** Two to five
  weeks before assembly, 2 % and at least $10. For boards in February the order goes in by about 2027-01-14.
- **Price, computed on 2026-12-24 22:13** (5 bare boards): 2 assembled $1994 to $2139, 3 $2553 to $2698, 5 $3669 to $3814. For five
  there are too few flip-flops at JLCPCB (C603398: 16 free, 4 a board): four boards at most, and none left for the ECP5.
- **`BRINGUP.md` was still RC2.1's in a dozen places, found by a fresh reader and corrected** against the netlist. The one that could cost an
  instrument: ANT A and B give out 3.2 V DC all the time, and the steps put a VNA on them with no DC block. Good boards would have failed
  6.5 (gain 59.1 dB, not 62.5), 1.1 (lane match), 2.2a, 2.6 and 4.1.
- **Firmware: eight faults fixed** (never run on a real chip): the SPI pins' speed, the bus after a pMCU-only reset, a sensor that stops
  measuring, one misread sensor register that put a heater out for 2 s, the fuse F401 against decision A11, a byte left over after a refused I2C transfer, the ADC's DMA request, the LOCK LED in
  "identify". Build it anew before loading: an older `firmware.bin` has them.
- **The compiled firmware runs on an emulated STM32G071** (`firmware/emu/`, in `make test`), with its pins on the nets of KiCad's netlist
  and the unchanged host tests on top. All of them passed there, the slow heater tests too, once ([table](../firmware/emu/README.md)). Its limits are in its README: nothing analog, and the registers are as the manual describes them.
- **After each new lock of the synthesizer the pattern may sit at another whole bit (267 ps) against PPS** (found by reading; [gateware](../gateware/README.md) 9, item 1). Do not re-lock between a calibration and the flight.

**For the owner to decide** (also in the release notes, "Not ready to order"):
0. **2026-12-29: do not order RC3.2 before this is settled (computed; [THERMAL.md](THERMAL.md) 17).** The thermal model behind its gate left out four SMA jacks that stand inside the heated
   zone (J701, J703, J801, J803). With them the pod misses its timing allowance in flight, and foam sleeves alone do not cure it. The two answers below are older than this.
1. *Order RC3.2?* Recommendation (2026-12-24, before item 0): yes, two assembled, after the preview's angles are looked at (`mfg/release/PREVIEW_CHECK.txt`).
2. *Buy the parts first?* Recommendation: yes, now. The four consigned parts take weeks, and 16 flip-flops are left at JLCPCB where two boards take 8.

**Next, without a bench:**
1. Before the order: make the release again if it is older than a day (`python3 mfg/make_release.py`, 5 minutes). It asks the stock anew. Parity must hold first (`python3 tools/parity_check.py`).
2. The FPGA's transceivers in simulation (they need the vendor's models).

**For the next revision** (not worth a change of RC3):
- 10 k to ground on BANK_A_IN and BANK_B_IN, which float at DC (BRINGUP 5.10a says whether it matters on this board);
- C424 out from under the TELEM plug (then it can be fitted again);
- the revision in the silkscreen: RC3 to RC3.2 look alike, told apart by the via beside J302 and the pads of the six B8666;
- the paste of D701, D702, D801, D802 at Infineon's 0.28 x 0.45 mm (ours is 0.28 x 0.38);
- the print at ANT A and ANT B: "3V DC OUT, USE DC BLOCK" in place of `3V OUT`, if there is room (not looked at);
- a wider ground ring round H1 and H2 (7.5 mm), so that an M3 washer may go there. Until then: **no metal washer at H1 and H2**;
- a second coat of ink under the flat jacks, as CostasLink-FMC does it;
- a pin 1 mark at U505; a series resistor in SPI SCK and MOSI;
- relief under the GNSS jacks' ESD diodes;
- the tap TP_FF_B runs under the balun T301 (harmless: R139, 1 k, isolates it); J1's 3D model stands 3 mm off its pads (pictures only); on the schematic's page 3 the names H1-H4 lie over the holes' symbols.

### 0.0 The state on 2026-12-22

- **The owner's focus is the pod:** whether to order RC3, to be decided in the week after 2026-12-22. It is fully routed
  (hardware/ re-measured on 2026-12-22: 0 nets, 0 links in pieces). mfg/release/RELEASE_NOTES.md lists what to do before
  an order. Ordering and uploading need the owner's explicit word.
- **The ECP5 was parked by the owner (2026-12-22): do not route it.** They lifted this for the evening of 2026-12-24 (its own hand-off has that evening).
  - Its hardware/ is one consistent set: netlist rp18, the frozen placement, and the best board the committed code routed
    (E12 seed 6, 479c58cb). ERC 0, 0 parity items, 103 nets / 154 links open. It cannot be made.
  - Its state and how to resume are in DroneChirp-ECP5 docs/HANDOFF_ROUTING.md section 19.d.
- **No DroneChirp job is running.**

**Everything below in section 0 is the ECP5's plan of 2026-12-20, kept as a record.** It is not a to-do list. The standing
rules from the owner still hold.

**State in one paragraph.**
- **The pod (RC3):** release candidate R1 is frozen at build/rc3/a24s/rc11/release/n2s517r1_2026-12-18 (hw md5
  20138fa784f4). Ordering or uploading needs the owner's explicit word. Line 4 uses the LFCG-1800+ if JLC has 8 or
  more, else the LFCG-1700+.
- **The ECP5 board** is being improved toward its own release through **E21**: one full re-plan with every accepted
  change on, judged by a pass rule set in advance.
- E21 was chosen because local "containment" (E16) kept trading one broken net for another in the U1419/U1420 corner
  (the stop rule fired on 2026-12-19 22:20; see DECISIONS).

**Read, in order:**
1. docs/review/DECISIONS.md, from "## 2026-12-19" on. It holds every ruling of the last day.
2. build/rc3/a24s/e16/E16_HANDOFF.md (agent 24): E16 v11b and its md5s, the Q2 path lane, judge21, the E21 corridor
   table, and the resume steps (its section 0).
3. build/rc3/a24s/e20/HANDOFF.md (agent 25): the patch stack, E20/E20b paddle vias, the pairs.py "0 steps" root
   cause, and the e21/tree state.
4. Also: build/rc3/a24s/e14/e17/E17_HANDOFF.md (timing corridors) and build/rc3/a24s/e19/E19_DESIGN.md (fast-pair
   gap).

**Next steps, in order:**
1. **Rebuild the ECP5 base plan; the original is lost.** build/rc3/a24s/e13i/runs/ (board ff206d00, 14,149 items) was
   deleted by mistake in the 2026-12-19 disk cleanup (build/rc3/cleanup_2026-12-19.txt). The owner confirmed on
   2026-12-20 that the backup synced the deletion, so it must be recreated.
   - Rebuild it with the tracked build/rc3/a24s/e13i/run.sh (ECP5 0207c6e, nice 19, cores_ok.sh 2).
   - Check it with cmp_items (build/rc3/a24s/e7b/idt/cmp_items.py) against p1j's board (build/rc3/a24s/e16/runs/p1j/),
     which test 1 showed to be item-identical to ff206d00. It must give 14149 = 14149, 0 only in A, 0 only in B.
   - Until it is rebuilt, p1j's board can stand in as the base for comparisons.
2. **E16 test 2** (cfg build/rc3/a24s/e16/cfg/t2v11b_noboxes.json 7b801db7) on p1j's dump. Test 1 passed.
3. **Rule on the E21 pre-check's one new split:** +3V3_PLL (R418.1 walled in by DCLK_DECL), likely because GEN INJ1 box
   0 refuses DCLK_DECL's base track (e16/out/pc21a_result.txt).
4. **Build E21's full series** in build/rc3/a24s/e21/tree (ECP5 0207c6e plus agent 25's five patches, 98ffa705):
   - add agent 24's v11b patches (e16/patches/v11b, merged 3-way per e20/out/ovl);
   - the E21 table (patch 08b8feac);
   - the tracer fix (build/rc3/a24s/vt/extract_rf_via_join.patch 20153e87, sim/extract_rf.py, both repos, kept in
     parity);
   - the pairs log (e21/patches/e21a_pairs_apart_log.patch 618f0231; run e21/run_ta2.sh);
   - **last:** site D (e14 patches; the gen2 merge 970b754d) and the OSCin skip (e587ba56).
   - Every patch except site D must give flag-off identity (14149 = 14149 against the base plan).
5. **E21 flag-on plan build,** then routed seeds 4-6, judged by build/rc3/a24s/e16/seeds/judge21.py (md5 db84c45f; the
   set rule; control batch e12 s4-s6). A failure is bisected by flags; the rule is never re-cut.
6. **If E21 passes:** install the bundle into ~/pcbs/DroneChirp-ECP5 with a fresh identity base. Edit
   HANDOFF_ROUTING.md line 331's via-in-pad order note.
7. **Later:**
   - E18 (In4 pours over In5 lanes, a release item);
   - the four-chip placement list (U810, U203, U1204, U1403 paddle vias);
   - steps 7 (silk) and 8 (gateware).

**Standing rules from the owner** (also in CLAUDE_CODE_CHAT.md):
- **Decisions:** make design calls yourself with your recommendation, verify by a gate, and log them in
  docs/review/DECISIONS.md (dated with `date`). Only ordering, uploading and other outward or irreversible acts need
  the owner.
- **Bell is shared:** DroneChirp yields.
  - Run everything at nice 19, and run build/rc3/cores_ok.sh N before each launch (cap 26 of 32 cores, 24 GB free).
  - Record PGIDs in build/rc3/a24s_pgids.txt.
  - Kill only your own jobs, with `kill -- -PGID`. Never use pkill -f or pgrep -f, and never touch other projects.
- **Agents** never commit; the coordinator commits and pushes, with the Co-Authored-By trailer.
- **Prompts** are logged in both repos' CLAUDE_CODE_CHAT.md. Shared files stay byte-identical between the repos
  (tools/parity_check.py).
- **Code changes:** gen/ and tools changes are gated patches with identity tests.
- **Test bounds:** never loosen a bound after seeing results. A check that measured nothing must not pass.
- **Deleting:** delete only exact paths. Never use git clean with pathspecs: they match by string prefix, which is how
  e13i/runs was lost.
- **The owner's question to keep answering:** progress or spinning wheels? Every iteration reports a hole count by
  name, and a stop rule ends any line of fixes that only trades holes.


Read these, in this order:
1. This file.
2. Section 2-000 below, then 2-00 and 2-0, then build/rc3/a23/AGENT23_STATE.md (9f) and build/rc3/a24s/STATE.md (revision 10): the latest
   layout state, with the commands to run next. [docs/LAYOUT.md](LAYOUT.md)'s "Pod layout agent 22's state" is older.
3. [docs/review/DECISIONS.md](review/DECISIONS.md), the section "The pod's RC3". The rulings at its end, from
   "+3V3_PLL's 1 % drop" on, govern the closure and the finish.
4. [CLAUDE_CODE_CHAT.md](../CLAUDE_CODE_CHAT.md): the last entries, from Prompt 78 on. Grep it; it is long.
5. ~/OpticsPCBs/CLAUDE_PCB.md, the house design rules. The pod's audit against them is
   [docs/CLAUDE_PCB_AUDIT.md](CLAUDE_PCB_AUDIT.md).

## 1. The two boards

- **DroneChirp-TXR, "the pod"** (this repo): a SYZYGY TXR-2 pod for the Opal Kelly Brain-1.
  - **RC3 is the board to order:** 6 layers (JLC06161H-7628), 80 x 161.5 mm, frozen netlist
    build/rc3/frozen_hw_rc3_11 (995 parts). The release line is fr5n2: placement 10f14_q2 (078ebf17fab0), and main's
    gen/ is its release gen (e158d18). The release candidate is R1, the seeded finish of seed 517
    (build/rc3/finish/f_a24s_n2s517r1).
  - **RC2.1** is in hardware/. It passes every release gate but will not be ordered, and it is the floor RC3 must
    beat on every gate.
- **DroneChirp-ECP5** (~/pcbs/DroneChirp-ECP5): the same job on one 8-layer board, 80 x 236 mm, netlist rp17.
  - It is paused until RC3 is ready to upload. It is built only if the collaborators prefer it, or it turns out
    clearly better.
  - Its own hand-off is ~/pcbs/DroneChirp-ECP5/docs/HANDOFF_ROUTING.md, sections 19.9 and 19.c; section 4 below has
    the short version.

## 2. RC3's state at the hand-off

### 2-000. Wednesday 2026-12-16, the band designed and netlist revision 11 (no owner prompts since 103; `date` read 2026-12-16 03:34 at this update). This supersedes 2-00 where they differ

- **The release board is now revision 11:** netlist rc3_11 (995 parts) is rc3_10 plus **R154, 47.5 Ω**, in series at
  U105.5 on S_REF_MON. Placement **10f9** = 10f8 (the LEDs D402/D403 moved south) + R481 beside C298 + R154 by U105.
  - S_REF_MON is a 125 MHz LVCMOS clock to the carrier. It had no series resistor and rang far outside the absolute
    maximum. 47.5 Ω is the only value that passes every corner of the sweep, and it holds on the final 135.2 mm route.
    It is now treated as a fast net.
  - The +2V5_CML remote sense (R481) senses beside U201, the worst load, and every IC pin is inside its margin.
  - R_GA passed its crosstalk bar, so it gets no capacitor.
- **The y 30-66 band** was the reason the seeds left about 20 nets open. Every north-south crossing goes through a
  west corridor that held 6 real tracks.
  - **Fixed by design:**
    - the LEDs moved south;
    - B1 dropped a dead +5V branch;
    - the corridor's mouth cleared;
    - 8 nets laid as one bus, with their south fan-out designed as a whole;
    - PPS_3V3 sent east directly through one new via site (a 0.1 mm Q501-D pour trim, DRONECHIRP_Q501D_TRIM);
    - S_REF_MON's north end routed west through J1's pad rows.
  - S_ALERT_N's and S_RX_SEL's east gaps are left to the router.
- **fr5c** (plan 7177bb46f6f4, rc3_11 / 10f9) **passes the full plan-test bar.**
  - Every rail is whole; pll_test PLL 0.778 %, RF 0.663 %, CML 0.035 %; +3V3 1.833 %.
  - fast_nb has 0 runs; lanes_same is exact; decoupling and the heater checks PASS.
  - Seeds **a24s_r10s501/502** run on it, launched 03:31. Their finish checks rail_cover, fanout_moves and lanes_same.
    Agent 23 then diagnoses any open nets by copper class, and the GNSS EM boxes re-run on the better seed.
- **New flags in gen/** (each flag-off identical; uncommitted until Phase 2):
  - DRONECHIRP_RAIL_TRIM: prune cuts a rail's tail back instead of removing it whole;
  - DRONECHIRP_LANE_PIN: pins CLK_Q2 and REFCLK, which dead copper had been steering;
  - DRONECHIRP_Q501D_TRIM;
  - DRONECHIRP_HALO_GNSS.
  - fr5 builds from build/rc3/a24s/gen_rt0, which differs from gen/ in about 23 files. **Phase 2 must make the
    release board reproducible from gen/.**
- **New standing checks:** rail_ends (before launch), rail_cover (after the finish), fanout_moves, lanes_same (which
  stops a run whose lane moved), and fast_nb with S_REF_MON fast.

- **Later on Wednesday (to 2026-12-16 09:08 by `date`).** fr5c's seeds left 5-6 nets open, with every rail whole. Since then:
  - **New checks:**
    - plan_drc (KiCad's DRC on planned boards; the plan model had no holes or outline).
    - laycheck with holes, outline and S_REF_MON's fast rules.
    - DRONECHIRP_TIDY_HARD, so tidy no longer reshapes planned copper.
  - **Every open net is planned:** DET_REF_T, SPI_MOSI, C509, ATTA_LE, Q501-G, and S_ALERT_N (re-drawn slow rows).
    U501C's input goes short by moving R506 beside U501.9, placement **10f10**.
  - **S_REF_MON's 30 mm north run on B lacked In4** (5 of 144 SI cases failed). A 2 mm In4 GND strip north of the cold
    slot (DRONECHIRP_IN4_STRIP) passes it, at +0.01 W.
  - **Finish-gate triage of s501** (build/rc3/a23/r10/gates501/TRIAGE.md), with rulings in DECISIONS from "Finish-gate
    triage" on:
    - lane_match passes at 4.7 of 5.0 ps through the midpoint tune (DRONECHIRP_LANE_MID);
    - fast_return's leftovers are judged by return-loop reactance;
    - G1_D's crossing and R510's heater via are accepted;
    - per-board lane-skew and GNSS-injection measurements are added to section 7.
  - **fr5h is the main line**, with every flag and fix. gen/ carries each gen patch, gated, uncommitted for Phase 2.
    - The flags: build/rc3/a24s/phase2_fr5h_flags.txt.
    - gen/ against the run copies: phase2_threeway.txt.
  - **Stopping rule (to the owner, 2026-12-16):** if two plan rounds in a row don't lower the open-net count, stop and
    bring the owner 8 layers or an I2C expander, with numbers.
- **Thursday evening (to 2026-12-17 21:1x by `date`): fr5n2 is the release line, main's gen/ is its gen, and R1, the
  seeded release finish, is running.**
  - **fr5n2** (fr5m plus Q2_SIDE v2c at U103, LOOP0 pin v8 with ghost_vias and join_ends, and the CLK_Q2 box) closes
    row 7. TX clock lane 1 reads -0.26 dB against 0.5; fr5m read -0.82.
    - Its finished boards 517 and 518 pass every gate s514 passes, plus necks. R720/R721 keep their GND vias, which
      they lost on fr5n.
    - S6 on 517 and 518: GNSS as fr5m, with lane 0's pod line 4.3 dB better. phase_kept ruled 80.9 / 72.5 dB.
  - **The lane match was the one new FAIL:** eps corners [0.1, 5.4] against 5.0.
    - The tune's lane step was 1.45 ps, too coarse to land on the aim. The corners spread +/-4.9 ps because lane 0
      carries about 16 mm more outer and 12 mm less inner copper than lane 1 (build/rc3/a23/lanemix).
    - Fix, in gen/tune.py:
      - DRONECHIRP_LANE_FINE: bumps on both lanes sized to their difference;
      - DRONECHIRP_LANE_IN2_MM=6.0 (T2): TX0's F.Cu trombone becomes 6 mm a leg of coupled In2 bumps on its own In2
        run.
    - Ticket 9 (f_a24s_n2s517t2): [0.2, 2.7] PASS. Every other gate is the same, and no clock pair changed.
  - **Installed today:**
    - the seeded finish (DRONECHIRP_FINISH_SEED; S3/S4 byte-identical at all 16 steps);
    - fix_necks v2e (walk-based GAP/BRIDGE; DRC report sorted);
    - SNAP_GEOM (flag off);
    - the release gen: fr5n2's 8 package files plus tune.py a213a08c4d3e. The idtest plan test from main's gen
      equals a24s_fr5n2 on every line, and on boardcmp 22879/22879.
  - **Done (23:43-23:45):** R1 (ticket 11, fr5n2 517; 16_fields 70758afa0a0c) and R2 (ticket 12, 518;
    8b5530188959): seeded, with LANE_FINE and IN2 6.0.
    - On both, the lane row reads [0.2, 2.7] against 5.0, PASS.
    - Every other gate status equals 517's and 518's. Their only differences are widen_net widths and 2 stitch vias,
      with no clock net.
    - R1 has back the +2V5_CML pair via that ticket 9 lacked.
    - Recorded in DECISIONS (4c2e9e7).
  - **Done:** R1's release S6 table (build/rc3/a23/s6/rel/R1/TABLE.md, committed; DECISIONS 2026-12-18 07:12).
    - Every row is either measured on R1 or carried by box identity at 1 um, and every row passes under its
      governing bar.
    - An input audit (rel/audit.py) checks each step's log and output freshness, because runner logs had recorded
      date's exit status (DECISIONS 98c1cb5).
  - **Done:** the release dry run (release_hug.sh c00ffb3c4205; DECISIONS 42b8c83).
    - KiCad DRC is 0 on in/ and out/, and min_connection is 0.127. The hw/ gates are clean apart from the expected
      anchor move.
  - **Bring-up:** T2's bump self-coupling makes lane 0 about 0.9 ps faster than pair_skew counts (2-D estimate);
    the physical worst corner is about 3.6 ps. Measure lane skew through the LOOP paths.
- **Friday morning (to 2026-12-18 08:18 by `date`): R1 is the release board. Its S6 table passes, bump 3 stays, and every
  install patch is either in or held and ready.**
  - **R1's S6 table:**
    - Lane 0 ruled 79.5 / 78.9 and lane 1 72.5 / 72.5, against 67. The pair bound is reported only: lane 0 misses
      in band at 66.6.
    - Banks: S2-1 66.9 / 67.1 against 40; leak margins 17.5 / 16.0.
    - Row 5: 59.3. J701 -24.35 and J801 -26.90. Row 7 PASS. Lane match 0.3 ps [0.2, 2.7].
  - **R2** (the repeat finish) gives the same lane match, so T2 holds on a second route.
  - **Bump 3** (DECISIONS 2026-12-18 08:18): straightening it (variant A) made all four criterion numbers 0.2-0.4 dB worse, so
    the bumps stay and no R3 is needed.
    - Straightening all four (variant B) is worse still. Lane 0's 1.4-1.7 dB loss against n2s517 comes from T2's
      trombone removal, the re-aim and the fill, not from the bumps. That is a next-revision item.
  - **Installed:** (a) the rev readers, (e) pin_audit tables, (g) launch_check's accepted item, (h)/(h2) generic
    User-Agents, (i) heater gains on R1.
  - **Held for the install day:** (b) the rev flip, (c) the sheet, (d) doc_check's RC2.1 claims, and (f) RC3's
    release docs.
    - (f) has its lane 0 line filled, md5 87282601, with no PLACEHOLDER left. All four apply on HEAD.
  - **Done (to 2026-12-18 09:21):** RC3 is installed.
    - The release copy of R1 is dated 2026-12-18 (build/rc3/a24s/rc11/release/n2s517r1_2026-12-18, in git).
    - hardware/ is R1 (20138fa784f4), and gen/rev.py's default is rc3.
    - mfg/release/ holds RC3's release candidate: make_release exit 0, every gate passes, and every gate has a valid
      planted-fault proof.
    - Cost: $2,033-2,178 for 5 boards with 2 assembled.
    - Five lines are short at JLCPCB (TO_FETCH S1e).
    - DECISIONS has the step-by-step record.
    - **Nothing is uploaded or ordered: the order waits for the owner** (section 3 step 9).
- **Thursday morning (to 2026-12-17 08:4x by `date`): fr5m and fr5n are routed, and S6 rows 3-5 pass on s514.**
  - **S6 EM on s514:** rows 3 and 4 (both filter banks) and row 5 (output sections, both ports) pass. The worst is
    row 5's 59.3 dB against 40.
  - **fr5m** (package B: the J301 jack line with R455 north of the slot; TROM_RESERVE; SILK_FARPAD; the In4 tab;
    agent 24's gated code):
    - The plan test matches b507k on every standing line.
    - Seeds 515 and 516 routed with 0 in pieces. They are finishing.
  - **fr5n** (fr5m plus Q2_SIDE v2c, LOOP0 pin v8 with ghost_vias, the CLK_Q2 box):
    - The plan test is clean, and TX clock lane 1 is -0.21 dB on the rails board.
    - Seeds 517 and 518 routed with 0 in pieces. They finish next.
  - **New in the finish:**
    - finish_gen: the finish reads its run's own gen. Seeded A/B/C was byte-identical at all 16 steps.
    - fix_necks with neck_gate: same-net joins under 0.127 mm are made solid or opened. gen/project.py's
      min_connection is 0.127.
    - Every finish sets DRONECHIRP_FIX_NECKS=1. A seeded, byte-repeatable finish (finish_seed) is in test.
  - **Findings, in DECISIONS:**
    - Ripped trial vias leave hidden via bans, which explained LOOP0's moves. They are now explicit (ghost_vias).
    - KiCad UUIDs made finish reruns unrepeatable.
    - KiCad's min_connection was 0.
    - The C447 "open" was withdrawn: the stub ends in R463.2's pad.
  - **Next:**
    - S6 strip_r10 and row 7 on fr5m's and fr5n's finished boards;
    - the release dry run on the better of them;
    - release_hug.sh.
- **Thursday night (to 2026-12-17 00:5x by `date`): s514 is the release candidate, and the repo now rebuilds it.**
  - **The release dry run on s514** (build/rc3/a24s/rc11/release_dry/REPORT_fr5l.md): DRC 0 and 0 in pieces. Each of
    its 11 FAILs has a named ruling, and pdn's 8 open ports now pass Z×I one by one. release_hug.sh stamps the date
    and stops on any copper change.
  - **Phase 2:**
    - gen/ is the release gen (9c6c2d9). A full route from it matches s514 on 24102/24102 items, apart from 2 silk
      date texts, and the rc3_11 schematic rebuilds byte for byte apart from its dates.
    - frozen_hw_rc3_11 is committed (eec8b9f), after a test run overwrote its lib.
  - **S6 EM on s511/s514:**
    - GNSS isolation is judged per leg with phase kept (DETAILS.md, PATH_MODEL), and both TX lanes pass into UBLOX
      (74.4 and 72.3 dB against 67).
    - The GNSS jack launches pass (J701 -24.35, J801 -26.90 dB).
    - The TX eye, pair_skew, P27 and P28 pass.
    - **Row 7:** TX clock lane 1 is -0.82 dB against 0.5, at U103's breakout.
    - **Still running:** rows 3-5 (banks, output sections A and B).
  - **fr5m, the next round:**
    - Q2_SIDE v2 at U103, now in its plan test (optb3 failed: 28 rows refused and LOOP0 moved);
    - TROM_RESERVE, which brings TX0's meander back inside its reserve and lifts lane 0's pair bound to 67.3 dB;
    - TX0_N's In4 tab;
    - silk: SILK_FARPAD, C430 and R455;
    - rc3_place's rows and routing's v4 key as gated hunks;
    - the finish reading the run's own gen.
- **Wednesday evening (to 2026-12-16 21:5x by `date`): fr5l closes routing.** Its finished boards s513 and s514
  (build/rc3/finish/f_a24s_r10s51{3,4}/16_fields) are the first RC3 boards with KiCad DRC 0 and 0 nets in pieces.
  - **Open nets by round:** 5/6, 4/5, 2/2, 3/3, 3/3, 1/1 (fr5k), **0/0 (fr5l)**. The stopping rule is met.
  - **What closed C507-Pad1** (option A″): R145 moved (placement 10f12), C507-Pad1 and HEAT2_SET in G1's two In2
    lanes, DET_B_ADC on S, NRST and SPI_SCK planned.
  - **plan_drc now counts same-net vias 0.001-0.10 mm apart.** fr5l v6 put three SPI_SCK plan vias 0.015 mm beside
    gen's fan-out vias. v7 dropped them, and DRONECHIRP_FEED_SNAP removes gen's own +5V pair at the source.
  - **Cavity:** SQ_P In1-In2 69.5 Ω at 11.25 GHz (bar 84), 0 flagged at K=24. dc passes (+5V 1.91 %).
  - **New gated changes:**
    - gen/silk.py DRONECHIRP_SILK_FIX (0.15 mm lines, reference ownership, TP names, J901/J902 pin labels);
    - gen/routes.py DRONECHIRP_FEED_SNAP;
    - the launch_sma gnd_vias option;
    - TELEMETRY.md now logs RX_SEL (P28's same-state rule).
  - **S6 EM on s511:** GNSS 20 of 22 pass. The TX lanes fail into UBLOX outside L1 under the +6 dB pair bound (63.0-63.7
    against 67 dB).
    - The phase-kept differential reads 79-81 dB. It is held for a convergence check and a common-mode basis
      before it can become the bar.
    - A geometry diff, f5 against s511, looks for a cheap fix in fr5m.
    - Row 7's clock swing is being rerun at the measured gaps. The TX eye, pair_skew and P28's loopback eye pass.
  - **Next:**
    - the release dry run on the chosen fr5l board, with every FAIL fixed or covered by a named ruling;
    - S6's bank boxes on that board;
    - fr5m's silk strips (rc11/silk/FR5M_SILK.md);
    - Phase 2 (commit gen/, the flags list, parity).
- **Wednesday afternoon (to 2026-12-16 14:55 by `date`).** Owner prompt 104 asked whether the work was progressing or
  flip-flopping.
  - **Open nets on finished boards by plan round:** fr5c 5/6, fr5d 4/5, fr5g 2/2, fr5h 3/3, fr5j 3/3. fr5h and fr5j
    carried no open-net fixes.
  - **Part of it was flip-flopping.** fr5e's escapes took the corridors of U102-VregIN and C507-Pad1. The cause is a
    north-south wall at x 44-45, y 101-125: TX_EN_3V3's F band, REF_PAD's B row and SPI_SCK's In3.
  - **corridor.py** (build/rc3/a23/r11/tools) is now a bar on every fix file. It runs on at least 4 boards, and any
    net displaced or lengthened by more than 10 mm is planned in the same file.
  - **Defects found and fixed at the source:**
    - 37 stacked vias and 173 doubled tracks (DRONECHIRP_VIA_NOSTACK, TRACK_NOSTACK, TIDY_DEDUP, GROW_DEDUP; plan_drc
      now counts co-located holes);
    - 3 dead pocket stubs;
    - the +3V3_HEAT twin via (HEAT33_VIA=resite);
    - clean_drc's wrong-end cut and its whole-round undo (CLEAN_END, CLEAN_ITEM_UNDO);
    - the cavity gate's k=8 blind spot (DRONECHIRP_CAVITY_K=24);
    - an In2-In4 pocket at 7.7 GHz by SQ_P (an In2 GND keep-out, DRONECHIRP_IN2_KEEPOUT_SQP);
    - TX1's off-plane In3 stretch (a second In4 polygon).
  - **fr5k is the main line:** plan 1bb0e8c87937, which passes its plan test. Its seeds 511/512 wait for cores_ok
    (build/rc3/a24s/fr5k_seeds_wait.sh). C507-Pad1 is still open by plan, and its fix (a jog in REF_PAD's B row, or
    turning C507) goes in fr5l.
  - **The stopping rule is applied to rounds that carry open-net fixes.** fr5k's finished boards must go below 2.

### 2-00. Tuesday 2026-12-15, after the owner's pause (Prompts 101-103; `date` read 2026-12-15 19:01 at this update). This supersedes 2-0 where they differ

- **The release board** is revision 10 (netlist rc3_10, 994 parts). Its placement is now **10f7d**: 10f6 plus the
  TPS7A94s' OUT and NR/SS caps, each within 4 mm of copper path, with near_audit at 0 of 116.
- **Every rail is planned copper ("the full freeze").** The router's only job is signals.
  - fr1 (10f6) passes the plan-test bar: pll_test PLL 0.745 %, RF 0.662 %; +3V3 ≤ 1.84 %.
  - fr2b (10f7d) passes the same bar on the board's own netlist, with decoupling 0 of 40 gated pins.
  - fr3 (plan 336d114af82f, launched 18:59) = fr2b + HEAT1_I's In2 hop through the +2V5_CML pour + the C380/C381
    ties. If it passes, every rail is whole and fr3 is the release base.
- **The open problem: signals.** Seeds 301-302 on fr1 left 21 and 20 nets in pieces before the finish, with nearly
  identical lists. Agent 23's diagnosis is build/rc3/a23/r10/open301/REPORT_open301.txt.
  - The GNSS halo and free leads are not causes.
  - 4 links had room after the final prune.
  - The freeze closes 8 links, among them U508's west pocket, where the box rails shut the only In2 exit.
  - 10 links are signal congestion, and 9 of their nets have no planned rows.
  - The plan, fr4 = fr3 plus:
    - agent 24 plans U508's In2 escapes before the box rails;
    - agent 23 plans escape rows for every failing slow net.
  - Seeds wait for fr4. The 3-day check failed its bar, so if fr4's seeds don't reach about 3 nets, the moves study
    and then 8 layers go to the owner.
- **New gates and rules today:**
  - laycheck checks new rows against each other;
  - near_audit;
  - checks.py's copper-path decoupling, gated on the low-noise rails;
  - DRONECHIRP_NETLIST, so the thermal and heater gates read the board's own netlist (they had read RC2.1);
  - DRONECHIRP_HALO_GNSS, with gnss_clear: GNSS runs ≥ 1.0 mm, points ≥ 0.5 mm;
  - a placement change is checked only on a pairs board built from it.
  - The reasons are in DECISIONS, from "Resumed after the owner's pause" on.
- **Bell (Prompt 103):** DroneChirp has the longest horizon, so it yields. cores_ok.sh keeps 6 cores and 24 GB free;
  everything runs at nice 19; other projects' jobs are never touched.
- **Agents:** agent 23 (aeea8b3ca359ae7bf) plans the escape rows; agent 24 (abcd41a4736b996cb) owns revision 10's line
  and the rails. Both have state files, and both hit their turn limits often: resume with SendMessage, restating the
  queue.

### 2-0. The night of 12-12/13 (Prompts 98-100; `date` read 03:27 at this update). This supersedes 2a where they differ

- **The release board is revision 10 built fresh on 9f's plan, unbulged** (DECISIONS, "the release line fresh on
  g10.7b" and "the bulge shelved").
  - Revision 10 is netlist rc3_10 (the GNSS splitter and passive diode-OR bias, two SMAs a channel). It is built by
    agent 24's r10_gen on agent 23's 9f gen copy, at placement tools/rc3/placement_rc3_10f6.json.
  - **9f's plan of record is g10.9a:** build/rc3/rc3_slow_g109a.json (4d3eed062495), with the code in gen_g109. Its
    plan test pb33b passes every plan gate 9f has passed, plus sealed and zone_pieces.
  - zt (placement 9e) is held. Both lines run while each progresses on a 3-day scale. The check is 12-14, under the
    stopping rule: if no 9f board is at ≤1 net in pieces, de-congest physically, first by moves and then by taking
    8 layers to the owner.
- **Agents (forks; few, each with at most one helper):**
  - **Pod layout agent 23 (aeea8b3ca359ae7bf): 9f.** State in build/rc3/a23/AGENT23_STATE.md, PGIDs in
    build/rc3/a23f_pgids.txt.
    - Running: the g9 seeds 241-244 on g10.9a.
    - Running: TH201's split sense legs on revision 10, plan test a23f_nt1 on gen_nr3.
  - **Agent 24 (abcd41a4736b996cb): revision 10.** State in build/rc3/a24s/STATE.md, PGIDs in
    build/rc3/a24s_pgids.txt.
    - Running: nr4a and nr4b (rails pinned from nr1's copper).
    - Running: ep3 (the east nets after the rails) and wn2b (the west nets after the rails).
- **New gates** (all in tools/rc3/plan_gates.sh a63f397016c7, 6 gates):
  - **sealed_gate.sh:** strict pad escapes. It uses the run's router bans (bans.npz from DRONECHIRP_BANDUMP) when
    present.
  - **zone_pieces.py:** each supply pour's filled pieces must each reach the net. KiCad's GetConnectedItems treats a
    zone as one item and hid revision 10's split +2V5_CML pour.
  - **laycheck.py (--bans), before every launch:** 0 refused.
- **Rules from this night** (DECISIONS has each):
  - no planned row may depend on where an unplanned fan-out via lands;
  - every replan and check runs on a board filled with the run's own rules, or with the pours from bans.npz;
  - trials for nets near the edge blocks (x < 22 or > 58, y 33-68) run on a revision-10 build, never on 9f with
    keep-out boxes;
  - a rail that flips with routing order gets planned. From the first revision-10 board with every rail whole,
    every rail-stage route is frozen as the "rails of record", and later folds route around them.
- **Rulings with numbers:**
  - the +2V5_CML lobe at x 63.35-65.5, y 38.85-41.0 is revision 10 only, provisional until EM P29;
  - TH201's sense pair may route split (loop 210 mm² of a 400 bound; each leg 0.30 mm from fast nets; no PWM within
    1 mm);
  - INJ1's skew is unmatched, with a regression bound of ≤ 45 ps over U301 Q to U810 D;
  - INJ0_N's cavity return via goes in after TH201's legs, or is left to cavity_fix;
  - +3V3_PLL is judged by pll_test (≤ 1 %).
- **Cores:** every job at nice 19, and build/rc3/cores_ok.sh N before each launch, with a cap of 29 of bell's 32.
  - Agent 23 has 10 (+2), agent 24 has 14 (+2).
  - Every run gets a row in build/rc3/convergence.tsv.
- **Uncommitted, for the Phase 2 commit once revision 10 is accepted:**
  - gen/ (15 files, routes.py bdd888c4556f with ban_dump, the trial keep-out and the lobe);
  - agent 24's recipe and rc3_split_close.json;
  - the parity push of the shared files to the ECP5.


### 2a. The evening session (Prompt 83, from 16:23; `date` read 21:40 at this update)

- **Two lines run in parallel** (the owner's ruling; DECISIONS, "Q501's site for 9f, and running both lines"):
  - **zt on 9e is the release candidate** (Q501 unmoved; P2f about 4.15 ps, the recorded hot-day exception).
    Closure steps a23_zz97 and a23_zz98 on zy95 (3 nets / 7 links) ran from 20:49 (PGIDs 79255, 79797).
  - **9f / g10** (Q501 on the plateau at (55.5, 57.5), turned 90): Pod layout agent 23, a background agent. Its state
    is in build/rc3/a23/AGENT23_STATE.md and its PGIDs in build/rc3/a23f_pgids.txt. Never offer the cold-end "corner":
    it is off the board.
- **The release bar's must-pass items now have finish steps** (DECISIONS, "The release bar's must-pass items"):
  cml (+2V5_CML's IPC row), split (in5_split 23 -> 6), clean (DRC 19 -> 0), fields (parity 9 -> 0). fix_vias.py keeps
  a second via's pad off the first (launch_check --in2). A finish rehearsal with all of them, dry2_zv93 (PGID 93152,
  from 21:09; log build/rc3/finish_dry2_zv93.log), is the check. It started before the clean step was added: run
  `tools/rc3/finish.sh dry2_zv93 <its last board> clean,fields` after it.
- **in5_split's floor is 0** (RC2.1 has 0). TX1's 6 crossings come from its planned lane under +3V3 and the
  +2V5_CML stem. The router can't move it, and since In2 is TX1's nearer reference there is no waiver. Agent 23
  re-plans the lane and the In2 pours in g10 (DECISIONS, 22:04), and the zt line takes that gen change by a rework.
- PGIDs of the coordinator's own jobs: build/rc3/a23_pgids.txt.
- **Night of 12-11 (to 03:56 by `date`; LAYOUT's two updates above line ~1099 have the details):**
  - **zt:**
    - TX1 v2 is ported (a24_zt1x1): in5_split clear for TX1, detour 0, but closure fell to 10 nets / 11 links.
    - Its closure step a24_zt2s1 / zt2s2 (PGIDs 240062, 240066) rips 15 nets.
    - **Every zt step from here on keeps GEN=build/rc3/a23/gen_zt_tx1 and DRONECHIRP_TROM_HMAX=6.3.**
  - **9f (agent 23, aeea8b3ca359ae7bf):**
    - The pinned +3V3_PLL trunk line is closed (pb18 and pb19 broke +2V5_CML; pb20 refused rows).
    - c17's g10.1 seeds came to 16-21 nets in pieces, all with G1_INJP, so t103 trials G1_INJP and three others at
      the plan point (plan g10.1n: the In4-B pocket via dropped).
    - Pre-ruled: TX1 v2 stays; G1_INJP gets a short planned row if the router can't place it.
  - **The finish (finish.sh), now:**
    - pll widens +3V3_PLL from 0.20 mm (pb17 2.37 -> 1.28 %).
    - grow and fix keep rail vias 1.5 mm off In2's 50 ohm lines (in2_guard; dry5 in2 PASS).
    - On 9e, stitch's "cavity" box under Q501 clears the In1-In2 11.3 GHz flag (11 vias).
    - TROM 6.3 on both lines.
    - The power_vias_dc gate judges heater vias by dc.py's heater solve: dry5 has 5 left, string 1's lone 0.75 A vias
      and R532.2's 0.25 mm drill.
  - **The zt release list after closure:** those 5 heater vias, fast_return's GHz items, the analog_ref pre-ruling's
    1.5x check, then hug, S6 EM on the touched boxes, install and release.
- **Late evening (to 23:38 by `date`; LAYOUT's update at line ~1099 has the details and commands):**
  - **zt:**
    - a23_zz97 is the base: 5 nets / 6 links, with +5V_HEAT's rows hard. zz98 came to 5 / 8 and is pruned.
    - TX1's port runs as a24_zt1x1 and a24_zt1x2: reworks of zz97 on gen_zt_tx1. The next closure step adds
      Net-(C122-Pad1), Net-(Q501-G) and TP_FF_A.
  - **9f:**
    - Agent 23's helper made TX1 v2: in5_split TX1 0, lane match 0.2 ps (corners up to 4.4), thermal 2.84 ps. It meets
      the four conditions.
    - g10's trials (t3, t4) are on the way to pb16, then g10.1 with TX1.
    - 9f is the line pulling ahead: P2f 2.84 against zt's 4.17 ps, and TX1 is in its plan.
  - **The finish rehearsals:**
    - dry3_zv93 is level with or better than RC2.1 on most gates (build/rc3/a23/gate_table_dry3_zv93_vs_rc21.txt).
    - dry4_zv93 adds the touch rule and the planned-track shove (fix: power_vias 63, fast_return 37).
    - `FINISH_LINE=9f` finishes a 9f board.
  - **Rulings (DECISIONS):** fast_return's 125 MHz nets at 2.0 mm; power_vias by dc.py's solved current (gate
    power_vias_dc; dc.py, a shared file, writes via_currents); dry3's cavity flag (zt only, under Q501's pour); TX1
    v2's +41 ps and its 6.3 mm trombone.

*From Pod layout agent 22's final report at 09:12. Nothing of this session's was running at 09:13: every PGID in
build/rc3/a22_pgids.txt was checked.*

- **RC3 isn't closed.** The best board is build/rc3/runs/a22_zy95, at **KiCad 3 nets / 7 links** in pieces:
  SNS_SCL 2, SNS_SDA 4, Net-(C501-Pad1) 1.
  - It is on the zt line, which became the release line once the pure-g9 line stalled.
  - Its chain (recorded in LAYOUT.md): c15h_s13 (g8) -> z2 (g8b) -> zs61 (g8b) -> zt91 (g9) -> zv93 (g9) -> zy95
    (g9.2).
  - It fits neither plan exactly: earlier repairs re-routed parts of 17 of g8b's planned nets, S_RX_SEL, TX_EN_3V3,
    +5V_HEAT and SPI_MOSI among them. Its hard rows match c15h_s13's.
  - Its +5V_HEAT is router copper at 0.60 mm, with a 0.15 mm neck. That fails the 07:54 ruling, and the zt fallback
    step re-lays it.
- **The installed plan is g9.2** (gen/rc3_slow.json, b048e0bd014b). Its plan test pb15 passes: nothing refused, rails
  whole, plan_ends 0. Every plan in the chains is tracked as build/rc3/rc3_slow_{g8,g8b,g9,g9_1,g9_2}.json.
- **The rehearsal finish on zv93** gives the gate table against RC2.1 and S6's list (build/rc3/a22/). Section 3,
  item 4 has the results and the release bar.
- **The next round, the owner's call (Prompt 80): move Q501.** Placement 9f puts Q501 at least 25 mm from its sensor
  U505; check it in the thermal model first. Then plan g10 from g9.2, plan test pb16, and a full-build campaign. The
  uncoupled stretches' fix list and the pads that kept being walled in are named in LAYOUT.md to fold in at the same
  time.
  - The zt line's next step (zy95, +5V_HEAT's rows hard, seeds 97/98) is a fallback, on idle cores only.
  - **The commands for both, ready to copy, are in docs/LAYOUT.md under "Next commands, in order".**
- **Rough time to closure** after the restart: about 10-14 hours of machine time. That covers the placement check
  and plan test (about 1 h 10 min), a campaign (about 1 h 40 min), 4-5 closure steps (about 1 h 40 min each), and the
  finish (about 1 h). It isn't certain to close in that time.
- **Pending rulings:**
  - On the closed board, item by item: analog_ref's 10 nets, cp_ground, and fast_return's items outside the boxes.
  - fix_vias.py --nudge-planned (37 items on dry_z2): the coordinator's pre-ruling is to allow it outside the EM boxes,
    with every nudged item listed; a nudge inside a box comes to the coordinator.
  - build/rc3/patches/*.patch are now tracked as the record. The tidy patch stays unapplied.

- **Day of 12-11 (to 12:08 by `date`):**
  - **The owner's rulings (Prompts 86-96):**
    - No deadline. Both lines continue while each makes progress on a 3-day scale. The baselines are zt 5/5 and
      9f 11/12; compare on 12-14.
    - **New for RC3: netlist revision 10,** the on-board GNSS splitter with a passive diode-OR antenna bias.
      - Per lane: ANT and UBLOX edge SMAs.
      - The UBLOX path carries the whole GNSS band, 1160-1615 MHz.
      - The pod's bias goes through a TPS2553 limiter, with no control line.
      - Labels by side: ANT A / UBLOX A on the left (lane 0), B on the right.
      - It is in docs/EXTENSIONS.md section 1 and DECISIONS.
    - On-board ZED-F9Ps are for RC4 or later (EXTENSIONS section 2).
  - **Pod agent 24 (abcd41a4736b996cb) owns revision 10.**
    - Phase 1 is committed (91e7960): the circuit and its sims (sim/gnss_splitter.py, gnss_bias.py, gnss_ripple.py),
      gen/ behind RC3 netlist 10, and build/rc3/frozen_hw_rc3_10.
    - Phase 2 is in progress: placement on a zt copy (new jacks below J701/J801, the TMP117s U508/U505 moved for a
      12.7 mm pitch), the RF copper, strip_iso across 1160-1615 MHz, the pod chain's echo into UBLOX (at least 89 dB),
      DC, thermal, and an apply script that adds revision 10 to whichever line's board closes.
    - Open items: an ideal diode on the receiver side, so the antenna isn't starved with the pod unpowered, and a
      second ESD source.
  - **zt:**
    - zt5 (4 variants on zt4s2) all ended 5/5. Persistent: REF_FILTA, D402-K, DET_CLK.
    - zt6 runs three focused runs on zt5s3, one per stubborn net, with that net's trial-placed walls in ROWS_SOFT:
      a24_zt6a 400385, zt6b 401435, zt6c 402517.
  - **9f:** c19 on g10.1d reached 11/12 (c19 s4). d1 (a23f_d1s191 / 192) is closing on it.
  - **launch.sh** now skips a git-tracked build file that is missing (1f64365).

- **Afternoon of 12-11 (12:08 to 18:40 by `date`):**
  - **Progress over the day, KiCad's nets / links in pieces:**
    - zt: 5/5 (zt5s3) -> 4/4 (zt7s1, 15:31) -> **3/3 (a24_zt8a, 17:00: S_RX_SEL, REF_FILTA, DET_CLK)**.
      zt6 was worse (9/10, 7/7, 6/6), because relaying S_RX_SEL's hard rows displaced INJ0_N and CLK_Q0P. The fix is
      ROWS_SOFT for nets whose rows came from router trials (CLAUDE_PCB section 11).
    - 9f: 11/12 -> 7/10 -> 7/9 -> **4/6 (a23f_d3s195: GND x3, REF_OUT2N, FF_NTC_B_P, DET_CLK)**. d4 (3 seeds) and
      d5/e2/e3 got no better: each still has FF_NTC_B_P plus two or three others. +2V5_CML is whole from d2 on.
  - **zt now:**
    - zt8a's lane match is 3.0 ps against the 5 ps limit, and the finish's retune is expected to fix it.
    - Two closure steps on zt8a, one for each stuck end's walls (from link_walls.py), both with soft rows: a24_zt9a
      (PGID 518845) and a24_zt9b (519931). They were still repairing at 18:40, at 6 and 5 nets in pieces.
    - Finish rehearsal dry7_zt8a (PGID 517505) started at 17:01, before the kelvin step and the stitch guard went in.
      Expect its stitch to have cut +2V5_CML: fence reports +2V5_CML in pieces. The next rehearsal (dry8) uses the
      current finish.sh on the best zt board.
  - **9f now (agent 23):**
    - FF_NTC_B_P has one exit, N's planned corridor. Ruling g10.2: P and N are planned as a pair (from e1s202 if it
      closes both, otherwise from a P+N trial). g10.2 also carries U301.12's two B feed segments and via as hard
      rows, a C280.2-C281.2 B row (a cut-off decoupling ground pad blocks release), and the D404.1 GND via moved to
      (49.62, 61.40). pb25 must hold pb24's gates.
    - The f1 finish rehearsal on d3s195 found three defects, all fixed or in test:
      - the stitch cut +2V5_CML: fixed by stitch_rc3.py's nets-in-pieces guard (9a78678);
      - the R395 Kelvin tap joined the In2 fill: fixed by the kelvin step (kelvin_fix.py, 391b3fd);
      - grow_vias grew a via into the fiducial keep-out: fixed by adding items_not_allowed to grow_vias' DRC kinds
        (tools/rc3/grow_vias.py.new, being tested on f1).
    - f1's PDN with +2V5_CML whole is 12 of 50 ports over target against RC2.1's 12 of 46. Nine are shared with RC2.1.
      Three new ones (U407, U501, U712) also fail on the plan test, so they come from the plan's +3V3/+5V design and
      not from routing. DC: +2V5_CML 0.100 %, +3V3_PLL 0.552 %, +3V3_RF 0.628 %, +3V3 1.417 %, +5V 1.829 %.
  - **The finish (finish.sh) now runs** ends, kelvin, tune, tp, islands, pll, cml, spread (from 12-12), stitch (stops if the guard leaves a
    net in more pieces), fence, grow, fix, split, cav, clean, fields, then gates.sh.
  - **Revision 10 (agent 24):**
    - It takes 9f's Q501 site on both lines, because J803 lands on 9e's Q501 pour (DECISIONS 0a83751).
    - The splitter is retuned for its placed copper: Cc 1.5 pF, Cm 1.6 pF, Co 0.7 pF, L2 7.6 nH. The margin is
      0.18 dB, UBLOX loss is at most 3.82 dB, and isolation is at least 26.2 dB.
    - TX0's reserve must stay (about 25 mm of F.Cu meander), so revision 10's own reserve moves.
    - Dry runs a24s_f5 (9f) and a24s_e5 (9e) from 16:55 check that revision 10 applies to each line's board.
    - Phase 2's files are uncommitted until it closes. Then commit them and push the shared sim/tools files to the
      ECP5 with `tools/parity_check.py --push`.
    - Anything under tools/rc3/ must be a file. A directory there breaks launch.sh's md5sum (tools/r10_bias moved).

- **Evening of 12-11 into 12-12 (18:40 to 00:05 by `date`):**
  - **The finish is release-ready on zt.** dry8_zt8a, on the current finish.sh, passes kelvin and has DRC at 0
    violations. It is level with or better than RC2.1 on every gate except the 3 open links, sheet (the hug step),
    analog_ref (8 nets against 3; the 1.5x check pre-ruled for the closed board), pdn (12/50 against 12/46) and
    power_vias_dc (6). Gate tables: build/rc3/a23/gate_table_dry{7,8}_zt8a_vs_rc21.txt.
    - New tonight: clean_drc merges same-net vias whose holes overlap, and undoes a round in memory (d83475d);
      grow_vias keeps vias out of keep-outs (a166c55).
  - **zt: two of the three stuck nets are sealed by the plan itself.**
    - Rework trials ztt1/ztt2 on zt8a found pockets with no free via spot: REF_FILTA at U101.1 and DET_CLK at
      U107.10.
    - The after-rails trial a24_ztd1 sealed DET_CLK on the bare plan plus rails too: +3V3_RF from the rails stage
      wraps U107.10.
    - The plan-point trial a24_ztd2 routes DET_CLK whole with the rails whole after it. Drops: +3V3_PLL 0.982 %
      against 0.962 %, +3V3_RF 0.643 % against 0.627 %.
    - gen_zt_tx2 planned all 49 items, and zt11's import displaced REF_OUT2P (fast), so zt11 was stopped.
    - gen_zt_tx3 (518fb5888ffa) plans only the escape: B.Cu from U107.10 west to the via at (38.6, 72.6).
    - zt12a (REF_FILTA soft) and zt12b (REF_FILTA's rows hard) rework zt8a under it. No fast net was displaced.
  - **9f: FF_NTC_B_P's route, g10.2 to g10.2b.**
    - g10.2 (pn10's pair, 5732b6f) failed pb25 with 21 refused, because the pair was routed on d3s195's copper, not
      the plan's.
    - The plan trials pt1 to pt13 show the pair's only sane route (pt2) cuts +3V3_RF's island at U812.6/C835.1, and
      the island can't be re-fed.
    - Now (B): shift R395 east by 0.10-0.20 mm so both NTC nets leave TH301 south-west (pt14 to pt19). The Kelvin
      via stays on U301.12. U301's EP keeps 4 vias.
    - pb26's bars: 0 refused, rails whole, +3V3_RF ≤ 0.80 %, +3V3_PLL ≤ 1 %, check_pair 0, the four U301-end
      conditions. Then DET_CLK gets the same plan-point recipe on 9f.
  - **Revision 10:** the UBLOX jacks are at 14.0 mm (the owner's torque-wrench rule, 9178aa5). The splitter passes
    with no retune. f7/e7 apply it to 9f and to zt8a.
  - **Post-release cleanup:** the router re-lays planned copper exactly (pb24 has 53 same-net doubles). It is
    harmless because the finish merges co-located vias, but R.track/R.via could skip exact repeats.

- **Morning of 12-12 (00:05 to 05:15 by `date`):**
  - **New release gate fast_nb, and the finish's spread step** (8fe58b6; DECISIONS, "fast_nb is added").
    - The gate: no other net's track beside a fast net's track on its layer nearer than 0.30 mm for over 4 mm.
      RC2.1's longest such run is 3.3 mm. dry8 had four over the limit, f3 three, and REFCLK_N beside F9PB_3V3 was on
      both lines.
    - spread (tools/rc3/spread_fast.py, after cml) jogs such tracks off to 0.36 mm and keeps a move only if KiCad's
      unconnected and clearance counts don't grow. End to end on dry8's 7_cml board: 12 of 12 moved, and fast_nb
      passed. Step directories after cml shift by one; the final board is in 16_fields.
    - On f3, CLK_Q0P beside +3V3_RF (In2, walled by planned GND vias) is left. 9f narrows that +3V3_RF piece to
      0.25 mm before its finish (build/rc3/a23/narrow_track.py, variant (b); dc unchanged, 0.628 %).
  - **finish.sh's pll step also widens +3V3_RF's east trunk** (9eb79af, tested end to end): pb28 0.826 -> 0.700 %.
    The +3V3_RF guard of 0.80 % applies to the finished board; a plan test fails only above 0.90 %.
  - **Router: DRONECHIRP_RV_KEEP_PLANNED=1** keeps the import's return-via step from ripping nets that have planned
    rows (in gen/routes.py and the gen copies gen_zt_tx5 and gen_g103c). Agent 24's opt-in DRONECHIRP_HALO_TX=1
    keeps re-routed nets 0.55 mm off TX0/TX1.
  - **zt:** zt12b (3 open: Net-(C509-Pad2), Net-(U201-R_N), DET_CLK) is the base. DET_CLK's rows 0-30 are planned
    (gen_zt_tx4, build/rc3/rc3_slow_zt_tx4.json). zt13a/b (U201-R_N soft or hard; PGIDs 755829, 755826) rip the three.
    The next step uses gen_zt_tx5 with RV_KEEP_PLANNED=1.
  - **9f (agent 23):** g10.3b (pb28, 34 rows) is accepted; R395 is 0.10 mm east and C836 0.15 mm east. g2s207/208 on
    g1s205 are routing. The best seed gets the narrowing and then a finish rehearsal (build/rc3/a23/g2_finish.sh).
  - **Revision 10 (agent 24):**
    - The EM search for lane 1's coupling is not settled. Dropping +5V alone (r10f5bd1) gives 47.1 dB against a bar
      of 71.3, and the heater chain is cleared (r10f5bh).
    - Next is a bracket run: drop every net but GND, TX1 and lane 1's chain. If FL801.1 recovers, split the dropped
      nets by halves.
    - The per-net TX/pod-line rule now has pad exceptions: R857, and the heater string's R508.2, R509 and R510.1
      (DECISIONS).
    - S_TRIG (J1.27, 0.00 from TX1) gets its east-edge inner route past J801, with conditions: no fence or stitch
      via moved, at least 4 mm from J801's centre pin.
    - f8/e8 launch once the close tables pass the per-net audit.

- **Midday of 12-12 (09:59 to 12:45 by `date`):**
  - **Prompt 97** asked whether the routing is making progress and whether a larger board would help.
    - **Closure is stalled.** Since the afternoon of 12-11, each rework closes its targets and opens two or three
      neighbours, all in one pocket at x 26-48, y 62-100 (U416, U107, U102, the PLL strip). zt's best is zt12b with
      3 links. 9f's best are g2/g3 at 4-5 signal nets.
    - **A larger board would not help.** The width is fixed by the 80 mm body, its cover and the SYZYGY tongue. The
      copper density is in x 30-50, and the cold end (y 140-161) is nearly empty.
    - **The new method is a joint plan-point trial of every net in the pocket.** If that fails, parts in the pocket
      move 1-2 mm west. If that also fails within about 3 days, 8 layers go to the owner.
  - **g10.4 is accepted:** DET_CLK runs west of FF_NTC_A_N's caps. pb29 has its rails whole and +3V3_RF at 0.764 %.
    zt takes it as gen_zt_tx6. Router setting DRONECHIRP_EARLY=SPI_SCK,DET_CLK stops +3V3 being rejoined across
    DET_CLK's row end.
  - **Stale rows** (DECISIONS): rows_match only raises the question and rows_meet decides it. A ripped net's rows go
    soft only if relaying them would displace a fast net or many nets.
  - **A rework's seed has no effect:** zt14e/f and g3's s210/s211 gave identical boards. Vary the order or the
    settings instead.
  - **zt15a/b** (zt12b with tx6, ripping DET_CLK, FF_NTC_A_N, C509-Pad2 and U201-R_N) closed those four and opened
    S_RX_SEL and SNS_SDA, giving 4 links. That is no gain, so zt's single-net reworks are held.
  - **pk1**, the joint pocket trial on 9f with 20 nets (build/rc3/a23/pk1_launch.sh):
    - It closed 19 of 20. PLL_CSB's R420.2 is walled by DET_CLK and SNS_CML's In3 rows.
    - +3V3, +3V3_RF and R544 ended in pieces, because the rails are routed after the trial.
    - **pk2a** is pk1 with three changes: pb29's in-pocket +3V3 and +3V3_RF pinned, PLL_CSB first, and 24
      negotiation rounds. Pass: all 20 whole and no in-pocket rail in pieces. Then g10.5 is frozen and gets a plan
      test, followed by one 9f rework ripping all 20, which zt then takes.
  - **Revision 10, problems first:**
    - **f8 ended with 20 nets in pieces and 34 links, fast nets among them** (TX1_P/N, CLK_Q0P, INJ0_P). That fails
      f8's bar (≤ 9). e8 had 21 in pieces after negotiation.
    - **Lane-1 isolation is still failing.** The bracket r10f5k, keeping only GND, TX1, G1 and the 8xx nets, gives
      72.5 dB, which recovers to the bar. Neither half of the other nets dropped alone recovers it (49.8 and 46.5 dB).
      So there are at least two coupling paths. SRC d1s191 measures 77.4 dB and f5 47.1.
    - **Next:** f8's own EM on its finished board, since f8 carries the per-net TX/pod-line rule. If that still
      fails, quarter splits of the dropped nets.

- **Afternoon of 12-12 (12:45 to 18:50 by `date`):**
  - **9f's pocket closes at the plan point.**
    - pk3b, the joint trial with pb29's rails pinned in the pocket, routed all 21 nets whole with the rails whole.
    - g10.5 froze it, and pb30 passed: rails whole, 0 refused, +3V3_RF 0.694 %.
    - pk4 then closed the three fast nets that g10.5's rows would have displaced on g3s210 (REF_OUT2P, SQ_N,
      U103-CLK_N). g10.6 adds REF_OUT2P's rows, and pb31 passed at pb30's bars.
    - The plans are build/rc3/rc3_slow_g105.json and rc3_slow_g106.json.
    - The rework a23f_rw106 (PGID 1105195, started 18:46) rips the 24 nets on g3s210 with every row hard and keeps
      g3s210's own pocket rails. Its import dry run dropped no fast net.
    - Its finish rehearsal uses FIX_PLAN=pb31's rails board.
  - **Router and tools:**
    - gen/routing.py has DRONECHIRP_HALO_SPAN=1 (opt-in). The clock halo's box now covers each track's whole span,
      and grows when a path leaves it.
    - The no-halo fallback always prints a line. It shows U104-OUT0_N/OUT1_N laid without the halo in every build,
      though clk_clear doesn't fail on them.
    - gen/routes.py lay_slow takes an optional "net" field, so a rail can have rows at two stages (the pocket pins).
    - Both changes are byte-identical with the flag unset.
    - tools/rc3/clean_drc.py holds every round's item map (153f57c). Freeing a removed item had corrupted its
      neighbour and crashed e8's finish.
  - **REF_OUT2N is not a clock since revision 6.** It is U105's threshold input, held through R153. It stays on the
    halo and clk_clear lists until rw106 is through.
  - **Revision 10:**
    - **f8/e8 failed** (20/21 nets in pieces). The closure table, laid before the lane planner, moved TX1's fan-outs
      and refused CLK_Q0's lane. KEEP_RAILS then deleted most of the table at the import.
    - **The fix is a recipe** (build/rc3/a24s/recipe/r10_recipe.sh). The table is planned on the import's own board
      and laid just after RW.run (DRONECHIRP_R10_CLOSE_AT=import).
    - **Each full launch is gated** by a stop-after-pairs run. It must be strict against the same-settings
      table-free run, the table must be laid and kept whole, and no fast net may be dropped (on e, only drops already
      on its table-free run).
    - **The recipe also stops** on any podx failure or any row under 0.15 mm (pads as boxes).
    - f9 (PGID 1017538) and e9 (PGID 1072753) launched on these gates. f9's first pass again walled lane 0's west
      pocket (18 in pieces).
    - **Lane-1 isolation:** the bracket recovers it, and so does dropping k1 plus the first half of k2 (75.0 dB).
      The split is down to 6 nets.
    - Phase 2's file list is build/rc3/a24s/PHASE2_FILES.txt. With every revision 10 flag unset, nothing changes the
      default build.

## 3. What is left before RC3 can be ordered, in order

**Done by 2026-12-18:** the board is routed, finished and frozen. This section is the record of how; section 0.00 has what is left.

1. **Close the routing** to 0 nets and 0 links in pieces by KiCad's count (`tools/rc3/kicad_pieces.py BOARD`).
   - Work only on the release line, zt (section 2).
   - Each closure step (tools/rc3/rework.sh): rips at most 15 nets; settings DRONECHIRP_NEGOTIATE=1,
     DRONECHIRP_HALO=1, DRONECHIRP_ANALOG_OUTER=1.
   - Rip the stuck nets plus the router's signal walls within 1.2 mm of their KiCad link ends.
   - Never rip a hard (electrically planned) row.
   - Run two seeds a step. Keep the better board and prune the other down to board, run.log, run.sh, INPUTS.txt and
     KICAD.txt.
2. **Check the closed board before its finish** (DECISIONS, the 04:30 and 07:32 follow-ups):
   - `plan_in.py --box all` on every hard row (lanes, rails, the REF IN network, OSCin, REF_FILTA, REF_SQIN, SQ_P,
     FFQ_B, INJ1_P, the clocks, the ground joins, SNS_CML);
   - moved_rows.py against pb12 on the re-routed planned items. Every EM box with moved items goes on S6's list, with
     counts.
   - plan_ends.py must list 0, run on the closed board itself. Fix each hit with one same-net segment to its pad's or
     via's centre. In an EM box, report the new copper area; over 0.05 mm², or any fix that moves another item, goes
     to the coordinator.
   - The g9.1/g9.2 fixes go in only where the board carries the same copper: +3V3, +2V8_GNSS, and any net re-laid from
     g9.2.
   - **+5V_HEAT is re-laid from g9.2** (the 07:54 ruling). On the zt boards it is router copper at 0.60 mm, with a
     0.15 mm neck into its trunk via, on a 1.5 A feed, and widening can't fix it. So the next zt step rips it and lays
     its g9.2 rows hard. On the closed board its narrowest segment from the entry pour to the strings must be at
     least 0.80 mm, it must be whole by KiCad's count, and dc.py on +5V must show no MODEL GAP.
   - anchor_check.py.
3. **The finish:**
   - `FIX_PLAN=build/rc3/runs/pb12/rails.kicad_pcb tools/rc3/finish.sh FINAL BOARD`. FIX_PLAN is pb12 for a zt board,
     with pb15's rows only where the board has the same nets as rows.
   - The finish's steps: ends, tune, tp, islands, pll, cml, stitch, fence, grow, fix, split, clean, fields (the last
     four new on 2026-12-10, section 2a). Then `tools/rc3/gates.sh`, which exits 0 on a pass, 1 on a FAIL and 2 on a
     tool error.
   - `tools/translate_board.py --hug`: the sheet is 140 x 235 mm at (25, 15).
   - Read the silk against CLAUDE_PCB.md section 6 and the silk rulings.
   - Run tools/rc3/hole_keepout.py and tools/rc3/s6_list.py.
4. **The gate table against RC2.1**, by the same gates (`GATES_REV= tools/rc3/gates.sh`; RC2.1's results are in
   build/rc3/rc21_gates/gates). The floor rule: RC3 must beat RC2.1 on every gate. Any gate it does not beat goes to
   the coordinator item by item. These are open:
   - **Thermal timing** (the 08:03 ruling): P2f is 4.15 ps worst on the plan, against RC2.1's 3.42. Both are inside
     the 4.6 ps gate.
     - The excess is all on the hot day. Q501 sits 13.7 mm from its sensor U505 (RC2.1: 27.5 mm), and the 1.5 ohm
       strings put the backed-off heat in the pass devices.
     - **Q501 moves in the next round** (the owner, 09:00; DECISIONS, the 09:02 follow-up). Start from placement 9f,
       with Q501 at least 25 mm from U505. Check it with the gate's thermal model before routing: with Q501 at RC2.1's
       spot the model gives 2.92 ps. Then plan g10 from g9.2, re-laying only the rows the move touches, a plan test,
       and a full-build campaign. The zt line's +5V_HEAT step is a fallback, on idle cores only.
     - Judge the closed board by the gate's own model, with its bridge copper taken from the board, as RC2.1's 3.42
       was.
     - **The campaigns (2026-12-10, 21:50 by `date`; THERMAL section 16):** at every CAMPAIGN.md row, 9f and RC2.1 pass.
       9e reads 4.73 ps at -20/-10 C unless the calibration is done at least 32 C below the set point (at most
       4.44). If 9e ships, the docs step makes that change in CAMPAIGN.md (shared), after a rerun on the closed board
       (build/rc3/a22h/patch/air.py, jobs_camp*.json).
     - The helper's work is in build/rc3/a22h/ and docs/THERMAL.md.
   - **The rehearsal finish on zv93** (KiCad 3/9; 07:40-08:33) was run before the reboot. Its gate table is
     build/rc3/a22/gate_table_dry_zv93_vs_rc21.txt, and its S6 list is build/rc3/a22/s6_list_dry_zv93.txt.
     - **Ahead of RC2.1 on most gates:** clk_clear 0 (RC2.1 3), mask_dams 0 (20), decoupling (36 over 3 mm),
       power_vias 63 (283), edge_stitch 20 mm (718), lane_match 0.9 ps (45.2), pair_planes 4 (6).
     - **The release bar for the rest** (DECISIONS, 08:35):
       - These must pass: launch_check --in2 (2 failures), JLC in5_split (23 plane-split crossings on 8 nets), DRC
         at 0 (19 violations and 9 parity items on the rehearsal), no dc IPC row (g8b's 0.20 mm In2 row on +2V5_CML
         at 0.615 A: widen it, or re-lay it from g9.2), and the sheet hug.
         **Status (21:40):** each has a finish step or a tool fix (section 2a), being checked in dry2_zv93, except
         in5_split's TX1 (a23_tx1) and the sheet hug, which comes after the finish.
       - fast_return at most 30 (RC2.1 40; the rehearsal is level at 40). Its 19 items outside the boxes reach 0, or
         come item by item.
       - These come item by item: analog_ref's 10 nets (RC2.1 3), each with its bandwidth or filter and the rail it
         faces; cp_ground's 13.2 of 73.0 mm (RC2.1 5.8 of 35.4).
   - **+3V3_PLL:** 1.471 % on the plan against its 1 % gate. The finish's pll step (tools/rc3/widen_net.py) brings it to
     0.777 % on the rehearsal, so this is settled unless the closed board differs.
   - **power_vias:** must reach 0 outside the EM boxes, or come item by item (the rehearsal has 44 outside).
   - **clk_clear:** a switching net (SPI_SCK, SPI_MOSI, PLL_CSB, SNS_SCL, SZG_SCL, any PWM line) within 0.5 mm of a
     clock, near parallel, for 1.0 mm or more, fails. Slow nets are only listed. SPI_MOSI's U102 escape was re-routed
     on the zt line, so clk_clear decides it.
   - **The uncoupled stretches** (U103 CLK_Q2/CLK_Q0, the samplers, J1 TX0/TX1, RX1) are a known RC3 placement limit.
     S6's model closes them: the transmit eye at least RC2.1's 63 ps, and each 3.75 GHz clock's swing within 0.5 dB
     of its designed-gap path. Their fix is listed for the next revision.
   - Never loosen a test bound or add a waiver without the coordinator's ruling.
5. **The EM re-run (S6) on the closed board's copper:**
   - every box on s6_list.py's list, including the moved-row boxes bankB, legs1, lane1 and legs0, and the three
     clock-adjacent runs of the 02:55 ruling;
   - the J701/J801 launches, LOOP0, and the uncoupled model above.
   - The EM tools are in sim/em_lib, sim/em_region and sim/em_stubs; [sim/PATH_MODEL.md](../sim/PATH_MODEL.md) is
     the record.
6. **Rerun the board-level simulations on the closed board:**
   - the transmit eye (sim/serdes_eye.py) and the reference clock (sim/refclk_zdiff.py);
   - DC, PDN and cavity (sim/pi/);
   - pair skew (sim/pair_skew.py);
   - thermal timing and pass-device Tj (tools/podfix/thermal_gate.sh);
   - the GNSS chain;
   - the renders.
   Every README row that says "on RC2.1" or "on the planned board" then moves to the closed board.
7. **Docs:**
   - `grep -n 'pb13\|pb14\|pb15\|planned board'` in README.md, docs/DETAILS.md, docs/THERMAL.md and
     docs/BRINGUP.md. These files are forked, so the pod's copy alone changes.
   - docs/BOARD_COMPARISON.md and docs/DESIGN_REVIEW_PROMPT.md are shared. Edit them in this repo, then
     `python3 tools/parity_check.py --push PATH`, then `python3 tools/parity_check.py`, which must PASS.
   - The README showcase: RC3 renders to replace docs/images/readme/pod_*.png and the gallery close-ups, and a new
     cover sections image (docs/images/rc3/mech/).
8. **Install and release:**
   - **Installed (2026-12-18 09:21 by `date`): every step below has been done. The record is in DECISIONS ("RC3 is installed").**
     RC2.1 is measured with DRONECHIRP_REV=rc21 from now on.
   - **Rehearsed (2026-12-18 by `date`):**
     - build/rc3/a24s/rc11/install_reh/ holds INSTALL_COMMANDS.txt and the patches.
     - Patch (a) is installed (3c9de0e): every DRONECHIRP_REV reader follows gen/rev.py, the default is still rc21,
       and DRONECHIRP_REV=rc21 names RC2.1 explicitly.
     - Held for the install: (b) the flip, (c) the sheet and HARDWARE_BOARD, (d) doc_check's RC2.1 claims, and (f)
       RC3's release docs (md5 87282601, lane 0 filled, 2026-12-18 08:17).
     - Installed since: (e) pin_audit tables for TPS2553 and LM66100 (6db4c68); (g) launch_check's accepted item for
       G1_D and (h) footprint_check's generic User-Agent (5e2d697); (h2) fetch_datasheets and filters_lb (dc53346);
       (i) heater gains on R1 (08d2b8c).
     - The install also copies frozen_hw_rc3_11's schematics, erc.json and lib/. The rulings are in DECISIONS
       (3c9de0e).
   - Tag RC2.1 in git first (the tag RC2.1 exists).
   - Install RC3's closed board into hardware/.
   - **The RC3 switch must flip everywhere at once** (the coordinator, 2026-12-10). gen/rev.py says the default flips
     there and nowhere else, but these read DRONECHIRP_REV themselves and must be made to follow gen/rev.py first:
     gen/board_info.py (lines 45 and 59: RC3's sheet and outline text), gen/board.py:601, sim/thermal.py:391,
     sim/thermal_timing.py:243 (SQUARER_FITTED), sim/pi/cases_pod.py:127, and the shell tools that export it
     (tools/rc3/*.sh, tools/podfix/heater_tj.sh, thermal_gate.sh). Also tools/doc_check_config.py's HARDWARE_BOARD.
     After the flip, RC2.1 is measured with DRONECHIRP_REV set to a non-rc3 value, and gates.sh's GATES_REV= changes
     to match.
   - **RC3's sheet in gen/board_info.py goes to the hug's numbers at the install, not before:** 140 x 235 mm with the
     corner at (25, 15), where translate_board --hug puts the board. pcb_check, a release gate, holds hardware/'s board
     to BI.ORIGIN. Until then every RC3 rework builds at (30, 15).
   - Set HARDWARE_BOARD = "RC3" in tools/doc_check_config.py.
   - Run mfg/make_release.py and its release gates (output in mfg/release/).
   - Rebuild the cost estimate (mfg/cost_estimate.py; build/COST_ESTIMATE.md).
9. **Nothing is uploaded or ordered without the owner's word.** The owner's items at ordering are in
   [docs/TO_FETCH.md](TO_FETCH.md):
   - S1, the consigned parts;
   - S1d, the MMCX jacks' stock at JLCPCB: C3174373 read 401 in stock on 2026-12-18 (11 on 2026-12-09);
   - S1e, five RC3 lines short at JLCPCB on 2026-12-18 (build/COST_ESTIMATE.md): re-check near the order, then
     substitute, pre-order or consign.
   JLC parts are not reserved until near ordering.

10. **After RC3's release, the next-revision list** (none of these holds this release):
   - **Lane 0's GNSS margin** (DECISIONS 2026-12-18 08:17): T2 cost lane 0 1.4-1.7 dB against n2s517, and the
     In2 bumps are not the cause. Look at the trombone removal, LANE_FINE's re-aim of TX0 and +3V3_PLL, and the
     F.Cu/In2 fill in lane 0's box.
   - **widen_net's order:** on an unseeded finish its step-downs follow KiCad's UUID order. Make the order geometric
     (order_deps).
   - **Geometric snap_ends** (tidy.py SNAP_GEOM, installed flag off; DECISIONS 2026-12-17 09:48). The lane gaps
     LOOP1_N F 0.190, RX0_P B 0.175 and P2C_CLK_N B 0.150 go with it.
   - **pair_skew's short_via rule** misplaces joints (MID cases up to 0.473 mm; CAP cases on 0.008 mm grazes): the
     upstream walker fix.
   - **Gate tools that read the live gen/** (analog_ref, detour_check, label_check, launch_check, mask_dams,
     pair_planes, pair_skew, rules_check, heater_tj_plate.py) are pointed at the run's gen.
   - **The ECP5's neck scan** runs before any ECP5 release (its gen/project.py also sets min_connection 0.0).
   - **kicad_pieces's blind spot:** tools/rc3/kicad_pieces.py reads only KiCad's DRC list. That list stops at 499
     unconnected items, so on a board with more it undercounts. R1 and R2 have 0, so no RC3 figure is affected.
     Port the ECP5's ratsnest cross-check (its tools/route_kicad_pieces.py) as a gated patch.
   - **The uncoupled stretches** (section 3 step 4).
   - **neck_lib's pad-in-pour rows:** a pad lying wholly in its own pour is listed as a 0.002 mm "fill ONLY JOIN"
     (the B8666 GND pads). Info only; fix it in tools/rc3/neck_lib.py and the ECP5's route_neck_lib.py together.
   - **U901's dropout check:** add the LP5907's dropout at +2V8_GNSS's load against +3V3's minimum to
     sim/power_paths.py. By hand: 120-140 mV of headroom, ~40 mV of dropout (DECISIONS 2026-12-18, S1).
   - **gen text:** row D's chain is D-7, not D-6 (gen/parts.py:163, sch_bands.py:11), and U501 runs four heater
     loops, not three (gen/parts.py:95).
   - **Optional:** R1's row in THERMAL.md section 16.

## 4. The ECP5 (parked by the owner on 2026-12-22, section 0.0; this is the record of its 2026-12-18 resume)

- **Its newest routed board is a trial of 2026-12-01** (build/trials/la12q_v6h: 8 layers, netlist rp17, the frozen
  placement). hardware/'s .kicad_pcb is older: the 6-layer board of 2026-11-26 (campaign c3 seed 1, 1,322 parts);
  only hardware/'s netlist, sheets and project are rp17. Its generator sources were corrected on 2026-12-09, but
  hardware/ was not regenerated:
  - REF IN at +6 dBm (J101's value);
  - REF_MON's .lpf timing constraint at 125 MHz (gen/lpf.py CLOCKS; the REF_MON parts don't change);
  - LOOP_NOTE;
  - sim/power_paths.py (a sim source change, no netlist effect).
- **rp18 is generated in scratch** (ticket E1, build/rc3/a24s/e1; DECISIONS 2026-12-18).
  - Against rp17: the same 1,411 parts and 1,118 nets, with 1 netlist difference (J101's value).
  - Sheets: signal's three text lines change. The .lpf: ref_mon_p goes 10 -> 125 MHz.
  - ERC 0, pin_audit, net_check and doc_check all equal rp17's counts.
  - Not yet installed in the ECP5's hardware/. Installing it also changes the 12 title-block dates.
- **Done (2026-12-18):**
  - The 1.5 ohm strings stay.
  - rp18 is frozen (the ECP5's build/frozen_hw_rp18, 4d3cd1d).
  - The heater gains are re-derived on the frozen placement, with their solve environment tracked.
  - Known: on the hot day at a 65 C set point, loops 1 and 2 sit under the 50 mW floor (DECISIONS).
- **The resume's order** (agent 24's proposal, adopted; steps 1-4 done):
  1. Decide the 1.2 ohm heater strings first, since they are the only netlist change, so rp18 is frozen once.
  2. Port tools/rc3/kicad_pieces.py. Done: the ECP5's tools/route_kicad_pieces.py (ECP5 2132b07).
  3. The tidy fixes: merge_close_vias twin dedup, the near-miss join_clear, TIDY_GUARD, and a DRC shorts gate.
     Done: DRONECHIRP_TIDY_DEDUP, _JOIN and _GUARD, and tools/route_drc_gate.py, which tools/route_gates.sh runs
     (ECP5 2132b07). The three are on by default there from ECP5 f80f09c; its HANDOFF_ROUTING.md 19.c has the numbers.
  4. Trial negotiate's walled-set stage on REF_MON_P/N, OUT3_N and DLY_OUT. Closed with nothing to do: they are
     whole planned lanes on rp18's frozen placement (E6). The first rp18 route, seed 4, has 109 nets in pieces and
     165 links (DECISIONS 2026-12-18).
  5. Route.
  6. neck_gate, min_connection 0.127 and fix_necks.
  7. The silk pass: identity block, the U1003/U1001 moves, and the 36 jack labels.
  8. Rebuild the gateware: LiteX already writes 125 MHz for REF_MON, but the bitstream on disk is from 12-01 at
     10 MHz, and lpf_compare's clock check fails until it is rebuilt.
- **Decided at the resume (step 1 above):** the 1.2 ohm heater strings, against its power budget and the cold-end
  window, and the heater gains on its frozen placement.
- **An untried router option** from the 6-layer experiments (build/la7/exp/, 2026-11-27):
  - gen/negotiate.py gives each long net one soft search at NEG_POP and then, with NEG_SKIP_BUDGET's default, never
    tries it again. A per-net soft budget scaled by span was proposed and never built.
  - Most long-net failures there were pins walled in at the FPGA escape end, not budget. Those need escape or
    placement fixes.
  - (NEG_SAVE's hang in the same report was fixed later: the copper goes out as JSON and is rebuilt in a fresh
    process.)
- **ECP5 narrow joins (2026-12-17):** its gen/project.py still has min_connection 0.0. Before any ECP5 release, run
  neck_gate on the finished board, set min_connection to 0.127 in the release .kicad_pro, and get KiCad DRC 0 there.
  The item is in its HANDOFF_ROUTING.md (5e9c3ec).
- **ECP5 voltage-drop images:** a run on 2026-12-09 at 23:00 overwrote seven docs/images/ecp5/sim/pi_dc_ecp5_*.png
  images with plots of a six-layer board. They were restored from git. Before trusting a fresh ECP5 DC plot, check
  that it shows eight copper layers.

## 5. How the project is run

- **The two lines (owner, Prompt 86, 2026-12-11 07:28):** no deadline. zt (9e) and 9f go on in parallel while each makes forward progress on a 3-day time scale (closure or release gates better than 3 days before). A flat line is reported to the owner, not stopped. The zt plan is frozen (the coordinator).

- **The owner gives standing instructions to each session directly.** This file grants no permission. Nothing is
  uploaded or ordered without the owner's word.
- **Design and layout calls are the coordinator's** (the owner, Prompt 84, 2026-12-10 22:06): placement sites, which
  line to pursue, tool fixes, choices between options. Go with the recommendation without asking, especially where a
  gate, a simulation or a count can verify the result. Record the ruling in DECISIONS, verify it, report it. This
  doesn't cover uploading or ordering: those still wait for the owner.
- **The coordinator commits and pushes, at each milestone,** in both repos. Agents never commit. Commit messages end
  with the session's attribution lines.
- **Log every prompt and response** in both repos' CLAUDE_CODE_CHAT.md, with times read from `date` or commit times,
  never guessed.
- **Rulings** go into docs/review/DECISIONS.md, appended under the right section.
- **Lessons** go into ~/OpticsPCBs/CLAUDE_PCB.md, inserted in the right section, never appended at the end. Other
  sessions write there too, so commit only DroneChirp's hunks: a filtered patch, then `git apply --cached`.
- **Shared files** (tools/parity_manifest.json says which) must stay byte-identical in both repos. Agents write
  patches, and the coordinator applies them in this repo and pushes them with parity_check.py.
- **Processes:**
  - Never use `pgrep -f` or `pkill -f`, and never kill by pattern.
  - Record each job's PGID (build/rc3/aNN_pgids.txt) and stop only our own jobs, with `kill -- -PGID`.
  - Before saying nothing is running, also list the session's own background shells: the children of the
    coordinator's claude process (`ps -u $USER -o pid,ppid,pgid,etime,args`, filtered on that PID). The PGID files
    don't hold the wait loops. On 12-10 at 11:39, 11 loops from 25 Nov to 1 Dec were still waiting there, on logs
    that would never appear. They were stopped with TaskStop.
  - Don't touch the CostasLink sessions' jobs.
- **Other repos:** never modify ~/pcbs/ECP5-2ADC-2DAC, GPSDO-PYNQ-Z2 or CostasLink-*. Reading them is fine, but other
  agents may be changing them.
- **Design rules:**
  - no hand soldering;
  - field connectors are SMA, or MMCX where SMA doesn't fit, never U.FL;
  - via-in-pad is allowed on 6 and 8 layers (JLC's epoxy-filled and capped vias);
  - the schematics are Art-of-Electronics style, with wires;
  - the PCB sits on a sheet sized to hug it;
  - the GPSDO runs at 125 MHz;
  - the Foresee eMMC is fine.
- **Silk identity text, when there is room:** the board name (largest), "Jason Gallicchio", the date and the URL. When
  room is short the date goes first; the RF jack labels come before all of it.
- **Fetching:** no browser-style headers. Failed fetches go into docs/TO_FETCH.md. Never put the owner's name, email
  or project into an outside request.
- **Images** go in docs/images/.
- **Spend:**
  - Run few agents, each with at most one helper, and use background waits.
  - Idle cores may be used, but every job must do useful work: stop a line that can't beat the best.
- **Disk:** the data disk (/dev/md0, ~/pcbs) is 94 % full, so prune losing runs.

## 6. Tools (tools/rc3/ unless named)

| Tool | What it does |
|---|---|
| campaign.sh | a full-build campaign, each seed in its own frozen tree |
| rework.sh | a closure step. Env: DRONECHIRP_REWORK_ROWS re-lays ripped planned rows; ROWS_ALL lays every row hard; ROWS_SOFT names nets to route free |
| plan_gates.sh | the plan test's gates (DC, checks.py, thermal, Tj, DRC) |
| kicad_pieces.py | KiCad's own count of nets and links in pieces, the closure measure |
| plan_rows.py | which plan a board's copper carries (each plan row's items found per net) |
| plan_in.py | whether hard rows are intact (`--box all`, `--nets A,B`) |
| moved_rows.py | planned items moved inside EM boxes |
| plan_ends.py | track ends that only touch, or nearly touch, their own net's pour, via or pad |
| pad_walls.py, pocket_walls.py, cut_rows.py | what walls a pad in, and a local cut of planned rows |
| finish.sh, gates.sh, gate_lib.sh | the finish and the release gates. GATES_REV= measures RC2.1 |
| widen_net.py, fix_vias.py, fence_vias.py, join_ends.py, retune.py, mask_dams.py, analog_ref.py, clk_clear.py | the finish's steps and gates |
| anchor_check.py, hole_keepout.py, gnd_islands.py, gnd_join.py | checks before and after the finish |
| s6_list.py | S6's EM list by box, from gates.sh's outputs |
| tools/translate_board.py --hug | the board on its sheet |
| tools/parity_check.py | keeps the two repos' shared files identical |
| plan_drc.py | KiCad's DRC on a planned board: copper, holes (co-located too), edge; 0 is the bar |
| build/rc3/a23/r11/tools/corridor.py | the corridors a fix's new rows take from other nets, and each net's free path with and without the fix |
| build/rc3/a24s/post/lanes_same.py, rc11/pvstack/dup_tracks.py | lane copper unchanged by later stages; doubled tracks and stacked vias |

KiCad's Python is found by tools/kienv.py, and the EM and PI Python is ~/.local/micromamba/envs/em/bin/python.

- **Potential extensions** (not requirements; none scheduled): docs/EXTENSIONS.md. So far: an on-board GNSS splitter
  with an optional switchable antenna bias (owner, 2026-12-11).

## 7. Bring-up items carried forward

- **Lane skew, per board (2026-12-16; updated 2026-12-17):** the release line's lane match passes its eps_eff
  corners at 2.7 of 5.0 ps, after T2 moved 6 mm a leg of TX0's lane length into In2 bumps and LANE_FINE trimmed both
  lanes. The bumps' self-coupling (agent 23's 2-D estimate) makes lane 0 about 0.94 ps (0.5-1.2) faster than
  pair_skew counts, which puts the physical worst corner at about 3.6 ps. No aim offset was taken. Measure lane-to-lane
  skew on the built board on a Brain-1 of known skew (docs/BENCH_LANE_SKEW.md, the end; BRINGUP 5.4), and compare it with the pair_skew
  nominal (+0.33 ps on ticket 9) less about 0.9 ps.
- **GNSS injection, per board (2026-12-16):** G1_INJP's In3 row crosses under G1_D (0.034 pF, 3-D solve), which raises
  G1's injection by about 1.4 dB, with a static phase shift, against the schematic's R813/C827 values. Measure G0's and G1's
  injection amplitude and phase on each board, and calibrate from those, not from the schematic.
- **Heater loop 1's headroom, per board (2026-12-18):**
  - On R1 (placement 10f14_q2), Q501 sits 14.6 mm from its 9e site, out of lane 1's GNSS window.
  - Loop 1 needs 2.22 W of its 2.5 W cap in "flight, prop wash, cover" at 0 C air (1.74 W on 9e). So it cannot hold
    a further 10 C drop there, as loop 2 already could not.
  - The firmware's gains are derived on R1 (DECISIONS 2026-12-18).
  - CAMPAIGN.md's set-point rule keeps group 1 at or below 1.96 W at every row. R1's campaign is no worse than
    2.07 ps against 4.6, and its 9e rows read 4.73.
  - At bring-up, log group 1's power and U505 at the set point in the lab fan case, against the model's 1.1 W.
  - In flight, group 1 at its cap while U505 reads below the set point is this limit, not a fault.

- the 1562.5 MHz B1I spur;
- DET_REF at 125 MHz;
- validating the REF_MON counter.

The steps are in [docs/BRINGUP.md](BRINGUP.md).
