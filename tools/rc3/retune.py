#!/usr/bin/env python3
"""retune.py IN OUT -- (Pod layout agent 20, 2026-12-09) the refill step's pair tuning (gen/tune.report, tune.match, which
runs tune.lane_match) run again on a finished board, after join_ends.py: the rework's own tune ran while RX0_P's
near-miss end parted its leg for sim/pair_skew's walker, so RX0 and the loopback/sampler sums through it were never
matched (dry_z2: RX0 -6.0 ps, loopback 0 + RX0 -5.6 ps against 5.3).  Then every zone is refilled; KiCad's unconnected
count must not grow (exit 1 if it does).  KiCad's Python, DRONECHIRP_REV=rc3; the board's .kicad_pro/.kicad_dru beside IN
are copied beside OUT."""
import json, os, shutil, subprocess, sys, tempfile

M = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [(os.environ.get("DRONECHIRP_FINISH_GEN") or M + "/gen"), M + "/tools"]
import pcbnew                       # noqa: E402
import kienv                        # noqa: E402


def unconnected(board):
    with tempfile.TemporaryDirectory(dir=os.path.dirname(board)) as t:
        j = os.path.join(t, "drc.json")
        subprocess.run(kienv.cli() + ["pcb", "drc", "--refill-zones", "--format", "json", "--severity-all", "--units", "mm",
                                      "-o", j, board], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return len(json.load(open(j)).get("unconnected_items", []))


def main():
    src, dst = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    for ext in (".kicad_pro", ".kicad_dru"):
        shutil.copy(os.path.splitext(src)[0] + ext, os.path.splitext(dst)[0] + ext)
    cdir = os.path.join(os.path.dirname(src), "checks")
    if os.path.isdir(cdir):
        shutil.copytree(cdir, os.path.join(os.path.dirname(dst), "checks"), dirs_exist_ok=True)
    shutil.copy(src, dst)
    n0 = unconnected(dst)
    import tune
    b = pcbnew.LoadBoard(dst)
    print("retune: the pairs as they stand:", flush=True)
    tune.report(b)
    tune.match(b)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(dst)
    print("retune: after the match:", flush=True)
    tune.report(pcbnew.LoadBoard(dst))
    n1 = unconnected(dst)
    print("retune: KiCad's unconnected items before %d, after %d -> %s" % (n0, n1, dst), flush=True)
    return 1 if n1 > n0 else 0


if __name__ == "__main__":
    sys.exit(main())
