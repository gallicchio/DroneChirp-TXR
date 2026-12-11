# the campaign's air (the coordinator, 2026-12-10): $A22H_AIR = the flight air (C) for both flight cases (prop wash and
# "hot day", which differ only in air); $A22H_LAB_AIR = the calibration air (C), the lab fan case's.  With --tset.
_air = float(os.environ["A22H_AIR"]); _lab = float(os.environ.get("A22H_LAB_AIR", "22"))
for _c in (TL.WASH, TL.HOT):
    TH.CASES[_c] = dict(TH.CASES[_c], t_air=_air)
TH.CASES[TL.LAB] = dict(TH.CASES[TL.LAB], t_air=_lab)
