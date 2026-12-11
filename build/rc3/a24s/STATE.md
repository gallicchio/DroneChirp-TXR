# Pod agent 24 state (2026-12-11 12:10 by date)
- Phase 1 committed by the coordinator (91e7960).  Deviation 2 fixed (uncommitted): two LM66100s per lane, the
  receiver's held off by a 2N7002DW gate while BP is up; 39 nH 0603 chokes; 4.7 uF on the node; R?56 1.5 ohm after
  the pod's LM66100 with its CE on the node.  DECISIONS entry "Deviation 2 fixed".
- frozen_hw_rc3_10 rebuilt only through build/rc3/a24s/rebuild_rc3_10.sh (scratch + tools/rc3/swap_dirs.py);
  README source build/rc3/a24s/README_rc3_10.txt.  netlist md5 c6f05e76; net_check 170/170; ERC 0.
- sims rerun: gnss_splitter (39nH 0603), gnss_ripple, gnss_bias (IDEAL + gate).
- Next: Phase 2 placement on a copy of a24_zt4s2 (J703 / J803 at y 49.85, TMP117s move), revb_plan rev-10 copper,
  keep-outs, rework (RC3_NL=10), strip_iso, gates, DC, thermal, apply script.
- No jobs running (build/rc3/a24s_pgids.txt).
