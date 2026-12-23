# E22: why the ECP5 leaves 103 nets open now and left 34 open on 2026-11-27 (coordinator, 2026-12-22)

**STOPPED 2026-12-22 23:49, no result: the owner parked the ECP5 before any first pass ended.** To run it again: `rsync -a --exclude
build/campaign e12/camp/ e22/tree/`, then `bash e22/run.sh NAME VAR=VALUE` per variant (about 45 minutes, 1 core each).

**The regression.** KiCad's own count (each seed's drc.json), nets / links in pieces:
- la10_k2 (2026-11-27, rp12, no rail plan, no planned lanes): 38/78, 34/74, 39/83.
- E11 / E12 / E16 test 5 (rp18): 98-112 / 151-169 on nine seeds.
- 59 nets are whole on all three k2 seeds and open on all nine rp18 seeds (regressed59.json, "whole_before").
- 57 of the 59 are walled in at parts that did not move. 122 IC pins had a fan-out via on k2 s2 and have none on e12 s6
  (39 the other way); 31 of the 59 nets have such a pin. The rail plan runs before the fan-out.
- k2 is not a releasable reference: it failed DC on 3-4 rails and in2 on 52 items. The rail plan and the lanes fixed those.

**The test.** First pass only (DRONECHIRP_FIRST_ONLY=1), seed 6, e12/camp's tree and settings, one change each:
  a rails off | b lanes off | c both off | d DRONECHIRP_GND_VIA_MM=0 | e the small via for rail taps and second tries.
Control: e12 s6's own first pass (138 in pieces, all 59 open).

**The rule, set before any result** (judge.py). "Recovered" = of the 59, not in pieces after the first pass.
- a or c recovers 30 or more, and b fewer than 15: the rail plan is the cause. d and e then say which part.
- b recovers 30 or more: the lanes are the cause.
- none recovers 30: neither is; look at the fan-out / small-via code since 2026-11-27 next.
- A run without its "stopping after the first pass" line is INCOMPLETE, never a result.
