# seeded.py SCRIPT ARGS... | -c CODE ARGS... (pod agent 24, 2026-12-17; the coordinator: a release finish should repeat
# byte for byte).  Runs SCRIPT as KiCad's python3.11 would (as __main__, sys.path[0] its directory) after seeding KiCad's
# UUID generator: DRONECHIRP_FINISH_SEED + crc32 of the script name and its arguments, each path cut to its basename (one
# seed per invocation, not one for all: one seed everywhere would hand retune the UUIDs join_ends gave its tracks; basenames
# so the same step in another tree or directory gets the same seed).  Why: a step's new copper gets random UUIDs, KiCad
# saves items in UUID order and its DRC names one of several overlapping items by that order, so widen_net's step-downs
# (and fix_vias', grow_vias', clean_drc's ...) changed run to run (fingen/ctl_pll: 3 +3V3_PLL widths on the same input).
# Used through tools/rc3/seeded_apprun, which finish.sh puts in KICAD_APPRUN/KICAD_PYTHON/KP when the flag is set.
import os, runpy, sys, zlib
del sys.path[0]                                    # this file's directory; the script's own goes first below
a = sys.argv[1:]
if not a:
    raise SystemExit("seeded.py: no script")
import pcbnew                                      # noqa: E402
k = " ".join(os.path.basename(x) if "/" in x else x for x in a)
pcbnew.KIID.SeedGenerator((int(os.environ["DRONECHIRP_FINISH_SEED"]) + zlib.crc32(k.encode())) % (1 << 32))
if a[0] == "-c":
    sys.argv = ["-c"] + a[2:]
    sys.path.insert(0, "")
    exec(compile(a[1], "<string>", "exec"), {"__name__": "__main__", "__builtins__": __builtins__})
elif a[0].startswith("-"):
    raise SystemExit("seeded.py: option %s not handled" % a[0])
else:
    sys.argv = a
    sys.path.insert(0, os.path.dirname(os.path.abspath(a[0])))
    runpy.run_path(a[0], run_name="__main__")
