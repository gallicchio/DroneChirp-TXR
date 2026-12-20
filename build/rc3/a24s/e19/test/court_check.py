"""KiCad python: routing.Router._fg_courtyard on a real board (argv: GEN PCB REF): the courtyard box in the board frame."""
import sys
sys.path.insert(0, sys.argv[1])
import pcbnew
b = pcbnew.LoadBoard(sys.argv[2])
import routing as RT
class S: pass
s = S(); s.board = b; s.B = lambda v: (pcbnew.ToMM(v.x) - 30, pcbnew.ToMM(v.y) - 97)
print(sys.argv[3], RT.Router._fg_courtyard(s, sys.argv[3]))
