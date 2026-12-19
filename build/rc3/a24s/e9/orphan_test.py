import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
class R_: pass
R = R_(); R.board = b
src = open(sys.argv[2]).read()
i = src.index("def drop_orphan_pours(R):"); j = src.index("def ground_fills(R):")
ns = {"pcbnew": pcbnew}; exec(src[i:j], ns)
ns["drop_orphan_pours"](R)
