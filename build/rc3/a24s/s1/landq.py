import sys, os
sys.path.insert(0, os.path.join(os.getcwd(), "mfg")); sys.path.insert(0, os.path.join(os.getcwd(), "tools"))
import footprint_check as FC
for c in sys.argv[1:]:
    try:
        lp = FC.land_pattern(c)
        print(c, "land pattern:", repr(lp)[:160])
    except Exception as e:
        print(c, "error", repr(e)[:200])
