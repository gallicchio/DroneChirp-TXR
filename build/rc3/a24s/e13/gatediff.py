"""gatediff.py CTL_DRC.json VAR_DRC.json (E9, agent 23f): the placement gate's items (pcb_check --placement's counting:
violations and parity, not unconnected or track_dangling) of a variant against the control, by type: each item only
one side has, as 'type layer actual | items' (page mm)."""
import sys, json, collections
IGN = {"unconnected_items", "track_dangling"}
def items(p):
    d = json.load(open(p)); out = []
    for key in ("violations", "schematic_parity"):
        for v in d.get(key, []):
            if v.get("type") in IGN:
                continue
            desc = v["description"]
            act = desc[desc.index("actual") + 7:desc.index(" mm)", desc.index("actual"))] if "actual" in desc else ""
            lay = desc[desc.rindex("(") + 1:desc.rindex(")")] if desc.endswith(")") and v["type"] == "connection_width" else ""
            its = " ; ".join(sorted("%s (%.2f,%.2f)" % (i["description"].replace("/Power: drone input, 5 V, 3.3 V, the FPGA's rails, monitors/", "")[:58], i["pos"]["x"], i["pos"]["y"]) for i in v.get("items", [])))
            out.append("%s %s %s | %s" % (v["type"], lay, act, its))
    return out
a, b = collections.Counter(items(sys.argv[1])), collections.Counter(items(sys.argv[2]))
ta = collections.Counter(l.split()[0] for l in a.elements()); tb = collections.Counter(l.split()[0] for l in b.elements())
print("gate: control %d, variant %d;  by type: %s" % (sum(a.values()), sum(b.values()), ", ".join("%s %d->%d" % (k, ta[k], tb[k]) for k in sorted(set(ta) | set(tb)))))
for tag, c in (("removed", a - b), ("added", b - a)):
    for l in sorted(c.elements()):
        print("  %s: %s" % (tag, l[:260]))
