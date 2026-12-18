#!/usr/bin/env python3
"""drc_cw.py BOARD OUT.json [--min MM] [--dru FILE] (E7, agent 23f, 2026-12-18): KiCad's DRC (kicad-cli through tools/kienv, so
KICAD_APPRUN's lock) on BOARD staged with the .kicad_pro / .kicad_dru beside it, the .kicad_pro's min_connection set
to MM (default 0.127), zones refilled, every severity; the report saved to OUT (route_drc_gate.py --report reads it)
and summarised: counts by type (KiCad lists at most 499 clearance / unconnected items and 199 of every other kind: a
kind at its limit is a floor) and the connection_width items by net, layer and width.  --dru FILE stages FILE as the
.kicad_dru instead (a rules variant under test)."""
import collections, json, os, re, shutil, subprocess, sys, tempfile, time

T = os.path.join(os.path.dirname(os.path.abspath(__file__)), "t", "DroneChirp-ECP5")
sys.path.insert(0, os.path.join(T, "tools"))
import kienv

NAME = "DroneChirp-ECP5"
CAP = {"clearance": 499, "unconnected_items": 499}


def main(a):
    board, out = os.path.abspath(a[0]), os.path.abspath(a[1])
    mn = float(a[a.index("--min") + 1]) if "--min" in a else 0.127
    t0 = time.time()
    d = tempfile.mkdtemp(prefix="e7drc_")
    try:
        base = os.path.splitext(board)[0]
        shutil.copy(board, os.path.join(d, NAME + ".kicad_pcb"))
        for ext in (".kicad_pro", ".kicad_dru"):
            if not os.path.exists(base + ext):
                raise SystemExit("drc_cw: no %s beside %s" % (ext, board))
            shutil.copy(base + ext, os.path.join(d, NAME + ext))
        if "--dru" in a:
            shutil.copy(a[a.index("--dru") + 1], os.path.join(d, NAME + ".kicad_dru"))
        pj = os.path.join(d, NAME + ".kicad_pro")
        pro = json.load(open(pj))
        was = pro["board"]["design_settings"]["rules"].get("min_connection")
        pro["board"]["design_settings"]["rules"]["min_connection"] = mn
        json.dump(pro, open(pj, "w"), indent=2)
        j = os.path.join(d, "drc.json")
        r = subprocess.run(kienv.cli() + ["pcb", "drc", "--refill-zones", "--format", "json", "--severity-all", "--units",
                                          "mm", "-o", j, os.path.join(d, NAME + ".kicad_pcb")],
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        rep = json.load(open(j))
        shutil.copy(j, out)
    finally:
        shutil.rmtree(d, ignore_errors=True)
    v = rep.get("violations", [])
    n = collections.Counter(x["type"] for x in v)
    nu = len(rep.get("unconnected_items", []))
    print("drc_cw: %s (min_connection %s -> %.3f%s; kicad-cli exit %d; %.0f s)" % (board, was, mn, "; rules " + a[a.index("--dru") + 1] if "--dru" in a else "", r.returncode, time.time() - t0))
    print("  violations %d, unconnected %d%s" % (len(v), nu, " (at KiCad's limit: a floor)" if nu >= 499 else ""))
    for k, c in sorted(n.items(), key=lambda x: -x[1]):
        print("  %-28s %5d%s" % (k, c, "  (at KiCad's limit: a floor)" if c >= CAP.get(k, 199) else ""))
    cw = [x for x in v if x["type"] == "connection_width"]
    by = collections.Counter()
    for x in cw:
        m = re.search(r"actual ([0-9.]+)", x.get("description", ""))
        w = float(m.group(1)) if m else None
        nets = sorted({re.search(r"\[([^\]]+)\]", i["description"]).group(1) for i in x["items"]
                       if re.search(r"\[([^\]]+)\]", i["description"])})
        lay = sorted({ln for i in x["items"] for ln in re.findall(r"on (\S+\.Cu)", i["description"])})
        by[(" ".join(nets)[:60], " ".join(lay), None if w is None else round(w, 4))] += 1
    print("  connection_width by net, layer, actual width (mm):")
    for (nt, ly, w), c in sorted(by.items(), key=lambda x: (x[0][2] or 0, x[0][0])):
        print("    %-60s %-14s %s  x%d" % (nt, ly, w, c))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
