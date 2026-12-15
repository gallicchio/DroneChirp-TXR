"""tools/rc3/halo_gnss_patch.py ROUTING_PY -- (pod agent 24, 2026-12-15; the coordinator's GNSS clearance rule, revision 10) adds
DRONECHIRP_HALO_GNSS to a routing.py's halo block (gen/routing.py, or a revision-10 gen copy's); off unless set, so a
build without the flag is byte-identical.  Idempotent (a file with HALO_GNSS is left alone)."""
import sys
p = sys.argv[1]; s = open(p).read()
if "HALO_GNSS" in s:
    print("halo_gnss_patch: %s has HALO_GNSS already" % p); sys.exit(0)
E = [
('''    HALO_POD_PADS = ("C801.*", "FL801.1")
''', '''    HALO_POD_PADS = ("C801.*", "FL801.1")
    # (pod agent 24, 2026-12-15; the coordinator's GNSS clearance rule, revision 10, after lane 1's leak: G1_SP ran 0.18 mm
    # beside S_TRIG's planned F rows for 18 mm and 0.25 mm beside ISNS_CML's router copper for 14 mm) DRONECHIRP_HALO_GNSS=1:
    # while any net but ground and the GNSS RF nets is routed, the GNSS RF nets' tracks (each lane's input and splitter:
    # routes.GNSS_RF and routes.GNSS_VICTIMS, both lanes) on the same layer stand HALO_GNSS mm off (edge to edge), their
    # whole span; as the other halos, not within about 1-2 mm of the route's own starts and goals, and the search runs
    # again without it if walled ("halo: NET walled with the halo").  Planned rows are not routed: tools/rc3/gnss_clear.py
    # checks them.  Off by default.
    HALO_GNSS = 1.0
    HALO_GNSS_NETS = tuple("*G%d_%s" % (l, n) for l in (0, 1) for n in ("JACK", "N1", "O1", "P", "O3", "D", "S0", "A0", "SM1",
                                                                        "SM2", "SP", "SU", "UB"))
'''),
('''        pod_on = os.environ.get("DRONECHIRP_HALO_POD", "0") == "1"
        if not clk_on and not tx_on and not pod_on:
            return None
''', '''        pod_on = os.environ.get("DRONECHIRP_HALO_POD", "0") == "1"
        gnss_on = os.environ.get("DRONECHIRP_HALO_GNSS", "0") == "1"
        if not clk_on and not tx_on and not pod_on and not gnss_on:
            return None
'''),
('''        tx_on = tx_on and net.split("/")[-1] != "GND" and not m(net, self.HALO_TX_NETS)
        if not other and not tx_on and not pod_on:
            return None
''', '''        tx_on = tx_on and net.split("/")[-1] != "GND" and not m(net, self.HALO_TX_NETS)
        gnss_on = gnss_on and net.split("/")[-1] != "GND" and not m(net, self.HALO_GNSS_NETS)
        if not other and not tx_on and not pod_on and not gnss_on:
            return None
'''),
('''        r_tx = max(R.CLEAR, self.HALO_TX) + R.CLASSES[cls]
''', '''        r_tx = max(R.CLEAR, self.HALO_TX) + R.CLASSES[cls]
        r_gn = max(R.CLEAR, self.HALO_GNSS) + R.CLASSES[cls] if gnss_on else 0.0
'''),
('''            is_tx = tx_on and m(n_, self.HALO_TX_NETS)
            if not is_tx and not (other and m(n_, other)):
                continue
''', '''            is_tx = tx_on and m(n_, self.HALO_TX_NETS)
            is_gn = gnss_on and m(n_, self.HALO_GNSS_NETS)
            if not is_tx and not is_gn and not (other and m(n_, other)):
                continue
'''),
('''                if (is_tx or span) and sh[0] == "seg":''', '''                if (is_tx or is_gn or span) and sh[0] == "seg":'''),
('''                for k in self.g.shape_cells(sh, r_tx if is_tx else r):''', '''                for k in self.g.shape_cells(sh, r_gn if is_gn else (r_tx if is_tx else r)):'''),
]
for a, b in E:
    if s.count(a) != 1:
        print("halo_gnss_patch: anchor missing or not unique in %s: %r" % (p, a[:80])); sys.exit(1)
    s = s.replace(a, b)
open(p, "w").write(s)
print("halo_gnss_patch: %s patched (DRONECHIRP_HALO_GNSS, off unless set)" % p)
