"""mk_table.py (pod agent 24, 2026-12-16): the release dry run's gate table, RC3 (s511's finished board, hugged: gates/) against
RC2.1 re-measured by today's gates (rc21_now), in build/rc3/a22/gate_table_dry_zv93_vs_rc21.txt's form, with a verdict per gate under
the floor rule (HANDOFF section 3 item 4): beats / met (both at the bar) / NOT BEATEN / info / frame (a tool reads the hugged
board 5 mm off)."""
import json, re, os
M = os.path.expanduser("~/pcbs/DroneChirp-TXR/build/rc3")
A, R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gates"), os.path.join(os.path.dirname(os.path.abspath(__file__)), "rc21_now")
def table(d):
    out = {}
    for l in open(os.path.join(d, "gate_table.txt")):
        m = re.match(r"gate (\S+)\s+exit (\S+)\s+(\S+)\s+(.*)", l.rstrip())
        if m: out[m.group(1)] = (m.group(3), m.group(4).strip())
    return out
a, r = table(A), table(R)
V = {"pieces": "NOT BEATEN: 1 net (Net-(C507-Pad1), open by plan; fr5l's C507 option) against 0",
     "pair_skew": "met: 0 over on both", "checks": "beats: 7 FAIL against 20 (rules below)",
     "clk_clear": "beats: 0 FAIL against 3", "analog_ref": "NOT BEATEN: 10 nets against 3 (all ruled: 9 on their filters, REF_MON_AC as it is)",
     "mask_dams": "beats: 0 against 20",
     "anchor": "FRAME: 0 drifted on the un-hugged board (met); 994 on the hugged copy: anchor_check reads gen/board_info.ORIGIN (30, 15)",
     "jlc": "NOT BEATEN: the same 3 rules fail; spacing_3w 248/29 nets (38 by today's tool; 71 in the 12-10 reference), acid_trap 75 (46), stitch 24 nets (23); in5_split and drill_ar pass on both",
     "pi_extract": "info", "dc": "beats: 0 over, no IPC row, against 3 over", "dc_pin": "beats: PASS 1.554 A of 1.6 (RC2.1 not measurable)",
     "pdn": "beats on the count: 11 of 52 ports against 12 of 46 (U501, U812, R815 ruled item by item)", "jitter": "info",
     "cavity": "met: 0 modes on both (gates.sh's default K; K=24 also 0 on s511)",
     "power_vias_dc": "beats: 2 of 75 left (both the triage's, ruled) against 22 of 283",
     "heater_tj": "beats: PASS against RC2.1's FAIL", "thermal": "beats: P2f 2.53 ps against 3.42; Ls 0.0173 dB against 0.0292",
     "rules": "beats: 1 failing (choke_bypass FB401, ruled) against 4", "return_vias": "beats: 32 against 40",
     "in2": "NOT BEATEN: 1 (G1_D, accepted by ruling) against 0", "gnss_keepout": "met: PASS on both",
     "pair_planes": "beats: 2 of 23 against 6", "labels": "met: 0 failures on both (38 notes against 27)",
     "detour": "met: 0 on both", "fast_nb": "met: 0 runs over 4.0 mm on both",
     "sheet": "met: the hug is right (140 x 235 at (25, 15))",
     "drc": "NOT BEATEN: 2 items (the +3V3 staircase stub, C507's open) against 0",
     "checks.kelvin": "beats: PASS (RC2.1 not applicable)", "checks.heat33_path": "beats: PASS (RC2.1 not applicable)"}
CK = {"decoupling": "beats: 0 over 3.0 mm against 39 (copper path)", "ep_vias": "beats: 0 against 19", "via_in_pad": "info: 92 via holes in pads against 12 (filled and capped: an order item)",
      "fast_return": "beats: 30 of 110 against 40 of 142 (at the bar of 30)", "power_vias": "beats: 75 against 283 (73 cleared by dc)",
      "gnd_pad_via": "beats: 2 against 17 (both ruled)", "sma_legs": "beats: 0 against 4", "jack_spacing": "beats",
      "pad_to_slot": "met: 0.39 mm against 0.38 (both pass)", "fiducials": "beats", "layer_marks": "beats",
      "shunt_gnd": "beats: 8 of 30 against 18 of 18", "rail_width": "info: 16 rails under their floor against 14 (VIO 329.8 mm against 258.1, +3V3_RF 76.1 against 28.9); dc passes",
      "kelvin": "beats (RC2.1 not applicable)", "heat33_path": "beats (RC2.1 not applicable)", "drain_pour": "beats: 122.6 mm2 against 49.6",
      "edge_stitch": "beats: 36 mm in 7 gaps against 718 in 17", "tp_ground": "beats: 0 against 23", "spare_caps": "beats: 0 against 4",
      "cp_ground": "beats: 0.0 of 39.6 mm against 5.8 of 35.4", "pulldowns": "beats: 0 against 4",
      "void_size": "info: 7 pads against 5; fast 0402 pads 2 voided against 0", "lane_match": "beats: 0.4 ps (corners 0.3-4.7) against 45.2",
      "drain_guard": "beats: 0 against 2", "copper_short": "met: 0 on both",
      "fence_density": "beats: 20 of 33 against 21 of 29 (median 1.40 a mm against 1.18)",
      "uncoupled": "NOT BEATEN on the count: 11 of 11 on both (ruled: S6's model); worst stretch better on 9 pairs, level on 1, TX clock lane 1 worse (7.33 mm against 5.92)"}
L = ["# RELEASE DRY RUN, not the release table: s511's finished board (build/rc3/finish/f_a24s_r10s511/16_fields, hugged by",
     "# translate_board --hug to rc11/release_dry/hw) through tools/rc3/gates.sh (rev rc3; pod agent 24, 2026-12-16).",
     "# RC3 (rc11/release_dry/gates) against RC2.1 re-measured by today's gates (rc11/release_dry/rc21_now: GATES_REV= on a copy of",
     "# rc21_gates/hw, md5 53232b995404 = hardware/'s; build/rc3/rc21_gates/gates is from 12-10 and differs in spacing_3w 71 -> 38,",
     "# decoupling 36 -> 53 (now a copper path), and the new power_vias_dc and fast_nb gates). Third line: the verdict.", ""]
for g in list(a) + [g for g in r if g not in a]:
    x, y = a.get(g, ("-", "")), r.get(g, ("-", ""))
    L += ["%-16s RC3   %-5s %s" % (g, x[0], x[1][:200]), "%-16s RC2.1 %-5s %s" % ("", y[0], y[1][:200]), "%-16s =>    %s" % ("", V.get(g, "?")), ""]
L += ["# checks.py rules", ""]
ca = {x["name"]: x for x in json.load(open(os.path.join(A, "checks.json")))["rules"]}
cr = {x["name"]: x for x in json.load(open(os.path.join(R, "checks.json")))["rules"]}
for n in ca:
    x, y = ca[n], cr.get(n, {})
    L += ["%-16s RC3   %-5s %s" % (n, x["status"], x["text"][:200]), "%-16s RC2.1 %-5s %s" % ("", y.get("status", "-"), y.get("text", "")[:200]),
          "%-16s =>    %s" % ("", CK.get(n, "?")), ""]
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gate_table_rc3_vs_rc21.txt"), "w").write("\n".join(L) + "\n")
print("\n".join(l for l in L if "=>" in l and ("NOT" in l or "FRAME" in l or "?" == l.split("=>")[1].strip())))
