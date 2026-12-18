"""bomcpl_driver.py (S1, agent 23f, 2026-12-18): mfg/make_release.py's own main() in a scratch tree, with the gates that
read the board alone (parity, planted-fault proofs, board/gerber gates, pair skew) stubbed out: an LCSC-only change
leaves the board's copper as it was, which copper_same proves separately.  Everything else is make_release's code:
Gerbers and drill, BOM, consigned/by-hand lists, footprint_check, CPLs, preview_check, placement checks, fab notes,
cost estimate and release notes, all into the tree's mfg/release/.  Run under guard.py from the tree's root."""
import os, sys
ROOT = os.getcwd()
sys.path.insert(0, os.path.join(ROOT, "mfg"))
import make_release as MR
assert os.path.realpath(MR.ROOT) == os.path.realpath(ROOT), (MR.ROOT, ROOT)
MR.parity_gate = lambda: None
MR.proof_check = lambda: ["S1 identity run: planted-fault proofs not checked (board gates stubbed)"]
MR.release_gates = lambda when, **kw: [("s1_" + when, "off", "S1 identity run: board gates stubbed; copper_same proves the copper")]
MR.skew_gate = lambda: "S1 identity run: pair_skew not run (copper unchanged, copper_same)"
MR.main()
