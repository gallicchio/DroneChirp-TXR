"""Circuits that stand on more than one sheet, each drawn once here (docs/SCHEMATIC_STYLE.md section 2): the quiet regulator
with its current shunt, the level detector.  A tile takes every reference from its sheet, so a tile moves no name."""
import sch_util as U
from sch_util import G, W, J, gnd, flag, part
from sch_frames import lie, stand, hang, pull, nm


# FB_PG's divider, by the resistor that sets the output: it says "power good" at 95 and 93 % of it.  The same pin ends the fast charge of the
# 4.7 uF on NR/SS (TI SBVS336C, figure 8-13); what is left then takes 100 ms and more.  Until 2026-12-31 all had 10 k over 1 k (67 and 87 %),
# and +3V3_RF rose in 128 ms where the LMK1D1204 asks for 20 at most: sim/ldo_start.py.
PG_DIVIDER = {"R 22k TF": ("R 10k", "R 680"), "R 16.9k TF": ("R 13k", "R 1.2k")}


def ldo(ref, x, y, rail_in, rail_out, sense, r, fs=1.27, sense_port=False, shunt="R 0.05 SNS"):
    """A TPS7A9401 centred on (x, y), left to right: rail_in with its 10 uF, IN and EN_UV together (EN_UV must not
    float); OUT with SNS on the node, 10 uF; the shunt; rail_out.  FB_PG's divider (PG_DIVIDER) and NR/SS's resistor
    (Vout = 150 uA x R) and 4.7 uF below.  r: the references ci, co, rt, rb, rns=(key, ref), cns, rsh.  `sense` names the node
    before the shunt.  Returns ((x, y) on the sense node, (x, y) on the output rail)."""
    u = part("TPS7A94", ref, x, y, ref_at=(x - 8.89, y - 13.97), val_at=(x - 8.89, y - 12.7), justify="left")
    p1, p2, p3 = u.pin("1"), u.pin("2"), u.pin("3")
    xi = p1[0] - 5.08
    for p in (p1, p2, p3):
        W(p, (xi, p[1]))
    W((xi, p3[1]), (xi, p2[1]), (xi, p1[1]), (xi, p1[1] - 5.08))
    J(xi, p1[1])
    J(xi, p2[1])
    flag(rail_in, xi, p1[1] - 5.08)
    W((xi, p1[1]), (xi - 10.16, p1[1]))
    hang("C 10uF", r["ci"], xi - 10.16, p1[1], text="left", fs=fs)
    o9, o10, o8, f5 = u.pin("9"), u.pin("10"), u.pin("8"), u.pin("5")
    xo, yo = o9[0] + 5.08, o9[1]
    for p in (o9, o10, o8):
        W(p, (xo, p[1]))
    W((xo, yo), (xo, o10[1]), (xo, o8[1]))
    J(xo, o10[1])
    J(xo, yo)
    top, bottom = PG_DIVIDER[r["rns"][0]]
    stand(top, r["rt"], xo, (o8[1] + f5[1]) / 2, fs=fs)                         # its ends on SNS's and FB_PG's rows
    J(xo, o8[1])
    W(f5, (xo, f5[1]))
    J(xo, f5[1])
    nm(f5[0] + 0.3, f5[1], r["fb"], size=0.8) if r.get("fb") else None
    hang(bottom, r["rb"], xo, f5[1], fs=fs)
    U.S.nc(*u.pin("4"))
    xc, xs = xo + 15.24, xo + 27.94
    W((xo, yo), (xc, yo), (xs, yo))
    J(xc, yo)
    hang("C 10uF", r["co"], xc, yo, fs=fs)
    a, b = lie(shunt, r["rsh"], xs + 8.89, yo, pin1=r.get("shp", "l"), fs=fs, above=False)
    W((xs, yo), a)
    xr = b[0] + 10.16
    W(b, (b[0] + 5.08, yo), (xr, yo))
    J(b[0] + 5.08, yo)
    U.pwr_flag(b[0] + 5.08, yo)                     # driven through the shunt, a passive: ERC's power flag
    nm(xo + 1.27, yo, sense)
    nx, ny = u.pin("7")
    yn = ny + G
    W((nx, ny), (nx, yn))
    J(nx, yn)
    hang("C 4.7uF", r["cns"], nx, yn, text="left", drop=0, fs=fs)
    W((nx, yn), (nx - 11.43, yn))
    hang(r["rns"][0], r["rns"][1], nx - 11.43, yn, text="left", drop=0, fs=fs)
    if r.get("nr"):
        nm(nx - 11.43, yn, r["nr"], size=0.8)
    U.gnd_row([u.pin("6"), u.pin("EP")])
    return (xs, yo), (xr, yo)


def detector(ref, x, y, r, out, out_shape=None, out_len=15.24, nets=None):
    """An ADL5904 RMS detector centred on (x, y): RFIN at (x - 17.78, y - 6.35) through its 10 nF, its supply and two
    capacitors above, DECL's 4.02 ohm + 100 nF, CRMS's 100 nF from DECL, the comparator parked (VIN- high through 10 k,
    RST low).  r: the references cin, c1 (100 pF), c2 (100 nF), rd, cd, cc, rv.  Returns the left end of cin."""
    n = nets or {}
    u = part("ADL5904", ref, x, y, ref_at=(x + 6.35, y - 13.97), val_at=(x + 6.35, y - 12.7), justify="left")
    p = u.pin
    a, b = lie("C 10nF C0G", r["cin"], p("1")[0] - 8.89, p("1")[1])
    W(b, p("1"))
    if n.get("in"):
        nm(b[0] + 0.3, b[1], n["in"], size=0.8)
    # the supply: both VPOS on one riser, 100 pF and 100 nF to its left
    v1, v2 = p("5"), p("7")
    yv = v1[1] - 11.43
    W(v2, (v2[0], yv), (v1[0], yv))
    W(v1, (v1[0], yv), (v1[0], yv - G))
    flag("+3V3_RF", v1[0], yv - G)
    J(v1[0], yv)
    xa, xb = v1[0] - 11.43, v1[0] - 24.13
    W((v1[0], yv), (xa, yv), (xb, yv))
    J(xa, yv)
    hang("C 100pF", r["c1"], xa, yv, text="left", drop=0)
    hang("C 100nF", r["c2"], xb, yv, text="left", drop=0)
    # below: ENBL high, RST low, VIN- high through 10 k
    e = p("14")
    W(e, (e[0], e[1] + 5.08), (e[0] - 10.16, e[1] + 5.08))
    flag("+3V3_RF", e[0] - 10.16, e[1] + 5.08)
    rs = p("15")
    W(rs, (rs[0], rs[1] + G))
    gnd(rs[0], rs[1] + G)
    vm = p("16")
    yvm = vm[1] + 12.7
    a_, b_ = lie("R 10k", r["rv"], vm[0] - 11.43, yvm, above=False)
    W(b_, (vm[0], yvm), vm)
    if n.get("vinm"):
        nm(b_[0] + 0.3, yvm, n["vinm"], size=0.8 if len(n["vinm"]) < 11 else 0.65)
    W(a_, (a_[0] - G, yvm))
    flag("+3V3_RF", a_[0] - G, yvm)
    U.gnd_row([p("11"), p("EP")])
    d, c = p("4"), p("9")
    yc, yd = d[1] + 12.7, d[1] + 27.94
    xk = x + 13.97
    W(c, (c[0], yc), (xk, yc))
    stand("C 100nF", r["cc"], xk, (yc + yd) / 2, pin1="b")                          # pin 1 on DECL
    W((xk, yc), (xk, (yc + yd) / 2 - 3.81))
    W((xk, (yc + yd) / 2 + 3.81), (xk, yd), (d[0], yd), d)
    if n.get("crms"):
        nm(c[0] + 0.5, yc, n["crms"], size=0.8)
    a_, b_ = lie("R 4.02", r["rd"], d[0] - 11.43, yd, pin1="r")
    W(b_, (d[0], yd))
    J(d[0], yd)
    if n.get("decl"):
        nm(d[0] + 0.5, yd, n["decl"], size=0.8)
    xq = a_[0] - 7.62
    W(a_, (xq, yd))
    hang("C 100nF", r["cd"], xq, yd, drop=0, text="left")
    if n.get("declr"):
        nm(a_[0], yd, n["declr"], size=0.8, right=True)
    for q in ("2", "3", "6", "8", "12", "13"):
        U.S.nc(*p(q))
    o = p("10")
    W(o, (o[0] + out_len, o[1]))
    if out_shape:
        U.S.hlabel(o[0] + out_len, o[1], out, shape=out_shape, rot=0)
    else:
        nm(o[0] + out_len, o[1], out, right=True)
    return a


def bank(x, y, rail, caps, pitch=10.16, fs=1.0, under=None):
    """A bank of decoupling: the rail's flag on a bar, each capacitor hanging from it, one ground bar.  caps: (part key,
    reference); under: a word below each (the pin it serves).  Returns the bank's right end."""
    xs = [x + pitch * i for i in range(len(caps))]
    yb = y + G + 7.62 + G
    W((x, y - G), (x, y))
    flag(rail, x, y - G)
    U.line(y, xs)
    U.line(yb, xs)
    for i, ((k, ref), xc) in enumerate(zip(caps, xs)):
        t, b = U.vpart(k, ref, xc, y + G + 3.81, fsize=fs, text="right")
        W((xc, y), t)
        W(b, (xc, yb))
        if i:
            J(xc, yb)
        if i < len(xs) - 1:
            J(xc, y)
        if under:
            U.S.text(xc, yb + 5.08, under[i], size=1.0, italic=True, justify="bottom")
    W((xs[-1], yb), (xs[-1] + 5.08, yb))
    gnd(xs[-1] + 5.08, yb)
    return xs[-1]


def bias52(ff, yf, rail, r, supply=True):
    """What every NB7V52M that samples needs besides its signals: VTD, VTD-bar, VTCLK, VTCLK-bar, VTR and R on one bar at
    1.88 V (49.9 over 150 ohm from its rail, 100 nF), R-bar high through 1 k so that it always runs, VTR-bar open, its
    grounds, its supply's 100 pF and 100 nF.  r: the references r150, r49, cvt, rrb, c1, c2; nets vt, rb."""
    from sch_frames import dec
    if supply:
        dec(ff.pin("12"), rail, [("C 100pF", r["c1"], 13.97), ("C 100nF", r["c2"], 26.67)])
    yb, yv = yf + 17.78, yf + 33.02
    vts = [ff.pin(p_) for p_ in ("1", "4", "5", "8", "13", "14")]
    for px, py in vts:
        W((px, py), (px, yb))
    U.line(yb, [p_[0] for p_ in vts])
    for px, py in vts[1:-1]:
        J(px, yb)
    xa = vts[0][0]
    W((xa, yb), (xa, yv))
    xr, xc = xa + 10.16, xa + 20.32
    W((xa, yv), (xr, yv), (xc, yv))
    J(xa, yv)
    J(xr, yv)
    if r.get("vt"):
        nm(xa, yb + 5.08, r["vt"], right=True)
    hang("R 150", r["r150"], xa, yv, text="left")
    pull("R 49.9", r["r49"], xr, yv, rail)
    hang("C 100nF", r["cvt"], xc, yv)
    U.S.nc(*ff.pin("16"))
    rb = ff.pin("15")
    yr = yf + 22.86
    a, b = lie("R 1k", r["rrb"], rb[0] + 11.43, yr, pin1=r.get("rrbp", "r"), above=False)
    W(rb, (rb[0], yr), a)
    if r.get("rb"):
        nm(rb[0] + 1.27, yr, r["rb"])
    W(b, (b[0] + G, yr))
    flag(rail, b[0] + G, yr)
    U.gnd_row([ff.pin("9"), ff.pin("EP")])
