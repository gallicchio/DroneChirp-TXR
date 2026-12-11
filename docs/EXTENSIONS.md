# DroneChirp: potential extensions

These are ideas the owner has asked to keep on record. **They are not requirements.** None is scheduled, and
none changes RC3. Each entry says what it would take and what would have to be checked if it were ever adopted.

## 1. On-board GNSS antenna splitter, with an optional switchable antenna bias

*Recorded 2026-12-11, from the owner's Prompts 88-90 (CLAUDE_CODE_CHAT.md). This is a potential extension for a
later revision, not a requirement.*

**The idea.** Today each GNSS lane needs an external splitter: the antenna goes to the splitter, one port goes to the
ZED-F9P (which powers the antenna through the splitter's DC-pass port), and the other port goes to the pod's GNSS IN
jack (J701 / J801), which is DC-blocked. On a small drone the splitter and its cables are bulky and heavy. The
extension puts the splitter on the pod. Then only the antenna and the ZED-F9P plug into it.

**Connectors.** One more SMA per lane: each lane then has two, one for the antenna and one for the ZED-F9P. The pod
has two lanes (J701 and J801, one per antenna of the RTK yaw pair), so the board would have two more SMAs in all, four
GNSS SMAs instead of two. Each new jack is an edge SMA, or MMCX only where an SMA can't fit, and never U.FL (HARNESS.md).
The extension could also be done on one lane only.

**The circuit, per lane:**
- **Antenna SMA,** then a small surface-mount 2-way power splitter rated across about 1.16-1.61 GHz. The ZED-F9P is
  multi-band (L1 with L2 or L5), so its branch must pass them all. A printed quarter-wave Wilkinson at these
  frequencies is about 27 mm a section in FR-4, which is too big; a chip or lumped splitter fits.
- **Branch 1** goes to the pod's existing chain behind C701, unchanged: ESD, the DC block, four SAWs and four
  BGA524N6 LNAs.
- **Branch 2** goes to the new F9P SMA.
- **DC pass,** for the ZED-F9P to keep powering the antenna as it does now: an RF choke at each jack, joined by a DC
  trace round the splitter, with the splitter's own ports DC-blocked.
- **Optional pod bias,** so the pod can run with no ZED-F9P at all (Prompt 88):
  - a switchable, current-limited feed (3.3 V or 5 V) onto the same DC path, through a load switch with
    reverse-current blocking;
  - **default off,** under a firmware enable;
  - it must never back-drive the ZED-F9P's bias, or an external bias tee.

**The levels.** A 2-way splitter costs each branch about 3.5 dB, the same as today's external splitter. So the pod's
level plan holds (in-band noise about -72 to -65 dBm at the chain's input, under -45 dBm), and so does the ZED-F9P's.
The extra loss ahead of the pod's first LNA (chokes, splitter excess loss) is a few tenths of a dB at the pod's noise
figure (2.28 dB today, build/gnss_chain.json). Behind the antenna's own LNA it is negligible at system level.

**What would have to hold:**
1. **The ZED-F9P path is fully passive.** The F9P, and with it the Cube Orange's navigation and the RTK yaw link, keeps
   its signal and its antenna power with the pod off or with S_GNSS_EN low. So it can't be fed from the pod's
   amplified chain. The SAMP test jacks (J702 / J802) are not a substitute either: they're L1 only, a 1 kohm pick-off
   at the sampler, and need the pod powered.
2. **Isolation in L2 and L5.** This is the hard part. The transmitter's output band is 300-1500 MHz, which covers L5
   (1176 MHz) and L2 (1227 MHz). The on-board splitter would be a broadband, unfiltered copper path to the autopilot's
   receiver, in the middle of a transmitter.
   - It would have to sit inside the GNSS shield cans.
   - The strip's EM isolation models (sim/em_region/strip_iso.py, DETAILS.md's GNSS isolation row) would need to cover
     the F9P branch at L1, L2 and L5, with a limit set for a receiver that flies the drone.
   - Bring-up step 1.7 (isolation on the drone: the F9Ps' C/N0 and jamming flags with the transmitter on) would then
     cover the on-board path as well.
3. **The pod's own chain is unchanged** behind the splitter: its noise figure, gain and isolation re-run in
   sim/gnss_chain.py and the strip models.
4. **The bias, if fitted:** current-limited; reverse-current blocking; safe into a splitter's DC load, into a short,
   and against an external bias up to 5 V. The ESD part at each jack must take the bias voltage.

**The cost, as estimated on 2026-12-11.** The parts are few: per lane a splitter, two chokes, DC blocks and the new
SMA, plus the load switch and its enable if the bias is fitted. The work is in layout and verification:
- new edge jacks and parts inside the shielded GNSS strip;
- a new placement, plan and routing closure;
- the GNSS EM models re-run.

On RC3's pipeline that's about a week. The ECP5 board shares this front end, so it would want the same change if the
two boards are to stay alike.

**In the meantime (RC3 as built).** Use an external splitter, the design case. To run without a ZED-F9P, use a small
inline SMA bias tee: the pod's jack takes up to 5 V DC behind its ESD part, and C701 blocks it.
