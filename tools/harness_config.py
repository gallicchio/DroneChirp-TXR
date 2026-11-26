# The harness connectors of DroneChirp-TXR, the pod (forked; tools/harness.py is shared): function -> (reference, part,
# {pin: (the net's name must match this, the pin's function from our board's side)}).  docs/HARNESS.md is the
# specification these must match.
NETLIST = "hardware/checks/netlist.net"
_GH6_F9P = lambda ab, pps: {"1": (r"^F9P%s_3V3$" % ab, "QWIIC_3V3_SENSE"), "2": (r"^F9P%s_SDA_C$" % ab, "SDA"),
                            "3": (r"^F9P%s_SCL_C$" % ab, "SCL"), "4": (r"^GND$", "GND"),
                            "5": (r"^%s$" % pps, "TIMEPULSE"), "6": (r"^GND$", "GND")}
CONNECTORS = {
    "F9P_A": ("J901", "SM06B-GHS-TB", _GH6_F9P("A", "F9P_PPS_IN")),
    "F9P_B": ("J902", "SM06B-GHS-TB", _GH6_F9P("B", "F9PB_PPS_IN")),
    # the Pixhawk standard's TELEM2, named from our side: the pod's nets carry the autopilot's names (its pin 2, FC_TX,
    # is our RX); its 5 V (pin 1) is not connected
    "TELEM": ("J406", "SM06B-GHS-TB", {"1": (r"^unconnected-\(J406-", "NC"), "2": (r"^FC_TX$", "RX"),
                                       "3": (r"^FC_RX$", "TX"), "4": (r"^FC_CTS$", "RTS"),
                                       "5": (r"^FC_RTS$", "CTS"), "6": (r"^GND$", "GND")}),
    "TRIG_OUT": ("J404", "BWMMCX-KE", {"1": (r"^TRIG_OUT$", "TRIG_OUT"), "2": (r"^GND$", "GND")}),
    "REF_IN": ("J101", "BWSMA-KWE-Z001", {"1": (r"^Net-\(D101-A1\)$", "REF_IN"), "2": (r"^GND$", "GND")}),
    "RF_OUT_A": ("J201", "BWSMA-KWE-Z001", {"1": (r"^Net-\(D201-A1\)$", "RF_OUT"), "2": (r"^GND$", "GND")}),
    "RF_OUT_B": ("J301", "BWSMA-KWE-Z001", {"1": (r"^Net-\(D301-A1\)$", "RF_OUT"), "2": (r"^GND$", "GND")}),
    "GNSS_IN_0": ("J701", "BWSMA-KWE-Z001", {"1": (r"^G0_JACK$", "GNSS_IN"), "2": (r"^GND$", "GND")}),
    "GNSS_IN_1": ("J801", "BWSMA-KWE-Z001", {"1": (r"^G1_JACK$", "GNSS_IN"), "2": (r"^GND$", "GND")}),
}
