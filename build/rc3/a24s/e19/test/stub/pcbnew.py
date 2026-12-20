# minimal pcbnew stub for E19 unit tests (no KiCad)
F_Cu, B_Cu = 0, 31
PAD_SHAPE_CIRCLE, PAD_SHAPE_OVAL, PAD_SHAPE_CUSTOM, PAD_SHAPE_RECT = 0, 1, 2, 3
PAD_ATTRIB_PTH, PAD_ATTRIB_SMD, PAD_ATTRIB_NPTH = 0, 1, 2
VIATYPE_THROUGH = 0
UNCONNECTED_LAYER_MODE_REMOVE_EXCEPT_START_AND_END = 0
SHAPE_T_SEGMENT = 0
def FromMM(x): return x
def ToMM(x): return x
class VECTOR2I:
    def __init__(self, x, y): self.x, self.y = x, y
class _Obj:
    def __init__(self, *a): pass
    def __getattr__(self, k):
        return lambda *a, **kw: _Obj()
PCB_TRACK = _Obj
PCB_VIA = _Obj
ZONE = _Obj
In1_Cu, In2_Cu, In3_Cu, In4_Cu, In5_Cu, In6_Cu = 1, 2, 3, 4, 5, 6
F_CrtYd, B_CrtYd = 46, 47      # (E19 exempt-field test: the courtyard layers)
