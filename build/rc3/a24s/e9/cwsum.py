"""cwsum.py DRC.json [--win X0 Y0 X1 Y1]  (E7b): connection_width items of a kicad-cli JSON report by rule, with their
items; --win keeps those with an item in the window (page mm).  Also prints the stderr-free count of every kind."""
import sys, json, collections
d = json.load(open(sys.argv[1]))
win = [float(v) for v in sys.argv[sys.argv.index("--win") + 1:sys.argv.index("--win") + 5]] if "--win" in sys.argv else None
kinds = collections.Counter(v["type"] for k in ("violations", "unconnected_items", "schematic_parity") for v in d.get(k, []))
rows = []
for v in d["violations"]:
    if v["type"] != "connection_width":
        continue
    its = v["items"]
    if win and not any(win[0] <= i["pos"]["x"] <= win[2] and win[1] <= i["pos"]["y"] <= win[3] for i in its):
        continue
    desc = v["description"]
    rule = "setup" if "board setup" in desc else desc.split("rule '")[1].split("'")[0] if "rule '" in desc else desc[:40]
    act = desc.split("actual")[-1].strip(" )").split()[0] if "actual" in desc else "?"
    rows.append((rule, act, its))
print("kinds:", dict(kinds))
print("connection_width%s: %d; by rule %s" % (" in window" if win else "", len(rows), dict(collections.Counter(r[0] for r in rows))))
for rule, act, its in rows:
    print("  %-16s %-7s %s" % (rule, act, " | ".join("(%.2f, %.2f) %s" % (i["pos"]["x"], i["pos"]["y"],
          i["description"].replace("/FPGA: ECP5-5G, SDRAM, flash, configuration/", "")[:60]) for i in its)))
