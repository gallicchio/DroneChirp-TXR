#!/usr/bin/env python3
"""The board's placement: the tracked base, then every later step, in order (HANDOFF_ROUTING.md 15.3; review B9).

    python3 tools/make_placement.py                 apply every step; write hardware/placement.json
    python3 tools/make_placement.py --check         the same, but only compare with hardware/placement.json (exit 1 if not equal)
    python3 tools/make_placement.py --upto NAME --out FILE     stop after step NAME and write FILE (a trial placement)
    python3 tools/make_placement.py --steps FILE.json --out FILE   the tracked steps, then FILE.json's (a list of steps): a trial
    python3 tools/make_placement.py --spot REF X0 Y0 X1 Y1 [SIDE [ROT]]   clash-free spots for REF in a box, nearest its centre

(Layout agent 11, 2026-12-01.)  hardware/placement_base.json is build/pl_tap19.json, the placement of campaigns la10_k2
and la11_b0 (md5 BASE_MD5).  How it came to be is the record in docs/HANDOFF_ROUTING.md (9 to 17: gen/placement.py's
output, then pl_tap1 to pl_tap19, each made from the one before by a script kept under build/); from here every change
is a step below, so the file in hardware/ can always be made again from tracked files alone.

A step: name, why, and any of
  moves   {ref: ((x, y, rot, side) as it stands, (x, y, rot, side) new)}: refused if the part is not where "as it stands" says
  add     {ref: (x, y, rot, side)}: a part new in the netlist
  drop    [ref, ...]: a part gone from the netlist
  like    {ref: other ref}: a new part's courtyard taken as another part's (until a board holds it)
  ic_ok   (ref, ...): the ICs, connectors and transistors this step may move (each needs the coordinator's word)
  keys    {key: value}: other records of the placement file to set (the planner's hand records)
Checks: courtyards 0.2 mm apart on a side (through-hole parts count on both), 1 mm from the board's edge, nothing in the
cold slot's band (tools/route_courtyards.py's dump of a current board, build/courtyards.json; without it the check is
skipped and says so).  The real gate is the planned build: gen/board.py --planned, then tools/pcb_check.py --placement.
Placement mm, y grows south (gen/outline.py)."""
import hashlib, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BASE = os.path.join(ROOT, "hardware", "placement_base.json")
BASE_MD5 = "d7a2b598049652036e5d2e6243a0ee03"
OUT = os.path.join(ROOT, "hardware", "placement.json")
CY = os.path.join(ROOT, "build", "courtyards.json")
MARGIN, EDGE, SLOT = 0.2, 1.0, (23.5, 27.5)
X1, Y0, Y1 = 80.0, -80.0, 155.5                       # the outline (gen/outline.py: W, DIG_Y0, L)
# never moved by a step without "frozen_ok": the heaters' anchors and loop sensors (the thermal layout), the shield
# cans, the P28 tap switches and the mux bias parts (planned copper is keyed to them)
FROZEN_PREFIX = ("SH",)
FROZEN = {"R717", "R718", "R817", "R818", "U712", "U812"}

STEPS = [
]


# ---- courtyards (Layout agent 9's cyck.py) ---------------------------------------------------------------------------
def _rect(cy, rec, at, rot, side):
    x0, y0, x1, y1 = cy
    if side != rec["side"]:
        x0, x1 = -x1, -x0
    for _ in range(int(round(((rot - rec["rot"]) % 360) / 90.0)) % 4):
        x0, y0, x1, y1 = -y1, x0, -y0, x1
    return (at[0] + x0, at[1] + y0, at[0] + x1, at[1] + y1)


def boxes_of(rec, at, rot, side):
    out = []
    for nm, cy in rec["cy"].items():
        own = side if nm == rec["side"] else ("B" if side == "F" else "F")
        r = _rect(cy, rec, at, rot, side)
        out += [("F", r), ("B", r)] if rec["tht"] else [(own, r)]
    return out


def clashes(place, ref, cys, margin=MARGIN):
    """[(why, other ref, gap)] for ref where `place` stands it."""
    v = place[ref]
    out = []
    for s, r in boxes_of(cys[ref], (v[0], v[1]), v[2], v[3]):
        if r[0] < EDGE or r[2] > X1 - EDGE or r[1] < Y0 + EDGE or r[3] > Y1 - EDGE:
            out.append(("edge", "-", 0.0))
        if r[1] < SLOT[1] and r[3] > SLOT[0]:
            out.append(("slot", "-", 0.0))
        for o, w in place.items():
            if o == ref or o not in cys:
                continue
            for so, ro in boxes_of(cys[o], (w[0], w[1]), w[2], w[3]):
                if so != s:
                    continue
                gap = max(max(ro[0] - r[2], r[0] - ro[2]), max(ro[1] - r[3], r[1] - ro[3]))
                if gap < margin - 1e-6:
                    out.append(("courtyard %s" % s, o, round(gap, 3)))
    return out


def spots(place, cys, ref, box, side=None, rot=None, step=0.25, n=8):
    """Clash-free positions for ref inside box (x0, y0, x1, y1), nearest the box's centre first."""
    v = list(place[ref])
    side = side or v[3]
    rot = v[2] if rot is None else rot
    cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    found = []
    y = box[1]
    while y <= box[3] + 1e-9:
        x = box[0]
        while x <= box[2] + 1e-9:
            p = dict(place)
            p[ref] = [x, y, rot, side]
            if not clashes(p, ref, cys):
                found.append(((x - cx) ** 2 + (y - cy) ** 2, round(x, 3), round(y, 3)))
            x += step
        y += step
    return [(x, y, rot, side) for _, x, y in sorted(found)[:n]]


# ---- the steps -------------------------------------------------------------------------------------------------------
def _is_ic(ref):
    return ref[0] in "UJQYXT" and not ref.startswith("TP") and not ref.startswith("TL")


def build(upto=None, quiet=False, extra=()):
    raw = open(BASE, "rb").read()
    if hashlib.md5(raw).hexdigest() != BASE_MD5:
        raise SystemExit("make_placement: %s is not the base this script names (md5)" % os.path.relpath(BASE, ROOT))
    d = json.loads(raw)
    place = d["place"]
    cys = json.load(open(CY)) if os.path.exists(CY) else None
    if cys is None and not quiet:
        print("make_placement: no build/courtyards.json (tools/route_courtyards.py BOARD): courtyards not checked")
    say = (lambda *a: None) if quiet else print
    for st in list(STEPS) + list(extra):
        name = st["name"]
        ic_ok = set(st.get("ic_ok", ()))
        for ref in st.get("drop", ()):
            place.pop(ref)
        for ref, new in st.get("add", {}).items():
            if ref in place:
                raise SystemExit("make_placement: step %s adds %s, which is placed already" % (name, ref))
            place[ref] = list(new)
        for ref, (old, new) in st.get("moves", {}).items():
            x, y, rot, side = place[ref][:4]
            if abs(x - old[0]) > 0.02 or abs(y - old[1]) > 0.02 or abs((rot - old[2] + 180) % 360 - 180) > 0.5 or side != old[3]:
                raise SystemExit("make_placement: step %s: %s stands at (%.3f, %.3f) rot %.0f %s, not %s" % (
                    name, ref, x, y, rot, side, list(old)))
            if _is_ic(ref) and ref not in ic_ok:
                raise SystemExit("make_placement: step %s moves %s, an IC, connector or transistor, without ic_ok" % (name, ref))
            if (ref in FROZEN or ref.startswith(FROZEN_PREFIX)) and ref not in st.get("frozen_ok", ()):
                raise SystemExit("make_placement: step %s moves %s, which planned copper or the thermal layout is keyed to" % (name, ref))
            place[ref] = list(new)
        if cys is not None:
            for ref, like in st.get("like", {}).items():
                cys.setdefault(ref, dict(cys[like]))
            bad = []
            for ref in list(st.get("moves", {})) + list(st.get("add", {})):
                if ref not in cys:
                    bad.append((ref, "no courtyard: name one in the step's 'like'"))
                    continue
                cl = [c for c in clashes(place, ref, cys) if (ref, c[1]) not in st.get("pairs_ok", ())]
                if cl:
                    bad.append((ref, cl))
            if bad:
                raise SystemExit("make_placement: step %s: %s" % (name, bad))
        for k, v in st.get("keys", {}).items():
            d[k] = v
        d.setdefault("report", []).append("tools/make_placement.py step %s: %s" % (name, st["why"]))
        say("step %-18s %d moved, %d added, %d dropped" % (name, len(st.get("moves", {})), len(st.get("add", {})), len(st.get("drop", ()))))
        if upto == name:
            break
    else:
        if upto:
            raise SystemExit("make_placement: no step called %s" % upto)
    return d, cys


def main():
    a = sys.argv[1:]
    if "--spot" in a:
        i = a.index("--spot")
        ref, box = a[i + 1], tuple(float(v) for v in a[i + 2:i + 6])
        side = a[i + 6] if len(a) > i + 6 else None
        rot = float(a[i + 7]) if len(a) > i + 7 else None
        d, cys = build(quiet=True)
        for s in spots(d["place"], cys, ref, box, side, rot):
            print(ref, s)
        return
    upto = a[a.index("--upto") + 1] if "--upto" in a else None
    out = a[a.index("--out") + 1] if "--out" in a else OUT
    extra = json.load(open(a[a.index("--steps") + 1])) if "--steps" in a else ()
    if extra and out == OUT:
        raise SystemExit("make_placement: --steps is for trials: give --out, hardware/placement.json takes the tracked steps only")
    d, _ = build(upto, extra=extra)
    text = json.dumps(d, indent=1)
    if "--check" in a:
        same = os.path.exists(OUT) and open(OUT).read() == text
        print("hardware/placement.json %s base + %d steps" % ("equals" if same else "DIFFERS from", len(STEPS)))
        sys.exit(0 if same else 1)
    open(out, "w").write(text)
    print("wrote %s: %d parts (base %s + %d steps%s), md5 %s" % (
        os.path.relpath(out, ROOT), len(d["place"]), BASE_MD5[:8], len(STEPS), (" up to " + upto) if upto else "",
        hashlib.md5(text.encode()).hexdigest()[:8]))


if __name__ == "__main__":
    main()
