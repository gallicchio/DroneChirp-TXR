#!/usr/bin/env python3
"""test_netlist.py - the firmware's pins, addresses and board constants against KiCad's netlist (RC3).

The host tests (test/sim.c) and hw_stm32.c take the wiring from the same head: neither can see a net on another pin of
the pMCU, a sensor strapped to another address, or a shunt of another value.  This reads the numbers out of the sources
(src/target/hw_stm32.c, src/config.h, src/monitor.c, src/sensors_config.h) and holds each against
../hardware/checks/netlist.net:

    pins        every GPIO that hw_stm32.c names, by the pin number of the STM32G071CBU6's UFQFPN48 (DS12232, Table 12),
                is on the net of that function; every ADC channel in the scan order of app.c's enum is on its net
    addresses   the straps of every I2C part give the address the driver uses (tables of the parts' data sheets)
    values      shunts, heater sense resistors, dividers, the thermistor's reference resistor

Then it plants faults in memory, one at a time: every two neighbouring pins of the pMCU exchanged, every address strap of
each I2C part moved, every value that is checked doubled.  Each has to be noticed, or the test fails.  NETLIST_TEST names
another netlist.  2026-12-24."""
import copy
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FW = os.path.dirname(HERE)
NETLIST = os.environ.get("NETLIST_TEST", os.path.join(FW, "..", "hardware", "checks", "netlist.net"))


def src(*p):
    t = open(os.path.join(FW, "src", *p), encoding="utf-8").read()
    t = re.sub(r"/\*.*?\*/", " ", t, flags=re.S)
    # RC3's half of every "#if POD_RC3 ... #else ... #endif" and "#if !POD_RC3"
    out, stack = [], []
    for line in t.splitlines():
        s = line.strip()
        if re.match(r"#\s*if", s):
            keep = None
            if re.match(r"#\s*if\s+POD_RC3\b", s):
                keep = True
            elif re.match(r"#\s*if\s+!\s*POD_RC3\b", s):
                keep = False
            elif re.match(r"#\s*ifn?def\s+(NO_LED_HEAT|HEAT_ARM_PIN)\b", s):       # RC3 defines both (config.h)
                keep = "ifdef" in s
            stack.append(keep)
        elif re.match(r"#\s*else", s) and stack[-1] is not None:
            stack[-1] = not stack[-1]
        elif re.match(r"#\s*endif", s):
            stack.pop()
        elif all(k is not False for k in stack):
            out.append(line)
    return "\n".join(out)


HW, CFG, MON, SENS = src("target", "hw_stm32.c"), src("config.h"), src("monitor.c"), src("sensors_config.h")


def define(text, name):
    return re.search(r"#define\s+%s\b\s+(.*)" % name, text).group(1).strip()


# DS12232 Table 12, UFQFPN48: port -> package pin
PKG = {"C13": 1, "C14": 2, "C15": 3, "F0": 8, "F1": 9, "F2": 10, "A0": 11, "A1": 12, "A2": 13, "A3": 14, "A4": 15,
       "A5": 16, "A6": 17, "A7": 18, "B0": 19, "B1": 20, "B2": 21, "B10": 22, "B11": 23, "B12": 24, "B13": 25, "B14": 26,
       "B15": 27, "A8": 28, "A9": 29, "C6": 30, "C7": 31, "A10": 32, "A11": 33, "A12": 34, "A13": 35, "A14": 36,
       "A15": 37, "D0": 38, "D1": 39, "D2": 40, "D3": 41, "B3": 42, "B4": 43, "B5": 44, "B6": 45, "B7": 46, "B8": 47,
       "B9": 48}
ADC_IN = {0: "A0", 1: "A1", 2: "A2", 3: "A3", 4: "A4", 5: "A5", 6: "A6", 7: "A7", 8: "B0", 9: "B1", 10: "B2"}


def firmware_pins():
    """[(port, net, where)]: what the sources say."""
    out = []
    m = re.search(r"out_pins\s*\[[^\]]*\]\s*=\s*\{(.*?)\};", HW, re.S).group(1)
    alias = dict(re.findall(r"#define\s+(\w+)\s+\{\s*GPIO(\w)\s*,\s*\d+\s*\}", HW))
    full = {n: p + q for n, p, q in re.findall(r"#define\s+(\w+)\s+\{\s*GPIO(\w)\s*,\s*(\d+)\s*\}", HW)}
    for name, val in re.findall(r"\[PIN_(\w+)\]\s*=\s*(\{[^}]*\}|\w+)", m):
        g = re.search(r"GPIO(\w)\s*,\s*(\d+)", val)
        port = g.group(1) + g.group(2) if g else full[val]
        out.append((port, {"ALERT_N": "S_ALERT_N"}.get(name, name), "out_pins"))
    assert alias and len(out) >= 14, "out_pins not read"
    out += [(full["SZG_SCL"], "SZG_SCL", "I2C1"), (full["SZG_SDA"], "SZG_SDA", "I2C1"), (full["REFBUF"], "REFBUF_SEL", "REFBUF")]
    for fn, net in (("hw_pll_muxout", "PLL_MUXOUT"), ("hw_tx_en", "TX_EN_3V3"), ("hw_therm_n", "THERM_N")):
        g = re.search(r"%s\(void\)\s*\{\s*return\s*\(GPIO(\w)->IDR\s*>>\s*(\d+)\)" % fn, HW)
        out.append((g.group(1) + g.group(2), net, fn))
    # alternate functions, in the order the source sets them: (port, pin, AF) -> what DS12232 Tables 13-17 put there
    af = {("D", 1, 1): "SPI_SCK", ("B", 15, 0): "SPI_MOSI", ("A", 8, 2): "HEAT1_SET", ("A", 9, 2): "HEAT2_SET",
          ("A", 10, 2): "HEAT3_SET", ("A", 11, 2): "HEAT4_SET", ("A", 15, 2): "PPS_3V3", ("B", 13, 6): "SNS_SCL",
          ("B", 14, 6): "SNS_SDA"}
    seen = set()
    for p, n, f in re.findall(r"pin_af\(GPIO(\w)\s*,\s*(\d+)\s*,\s*(\d+)\)", HW):
        k = (p, int(n), int(f))
        if k in af:
            seen.add(k)
            out.append((p + n, af[k], "pin_af"))
    assert seen == set(af), "alternate functions changed: %s" % sorted(set(af) - seen)
    # the ADC's scan: the set bits of CHSELR in rising order are app.c's enum
    bits = int(re.search(r"CHSELR\s*=\s*0x([0-9A-Fa-f]+)", HW).group(1), 16)
    names = [x.strip().split(" ")[0] for x in re.search(r"enum\s*\{\s*(ADC_RGA.*?)\}", CFG, re.S).group(1).split(",")]
    want = {"ADC_RGA": "R_GA", "ADC_VIO": "VIO_MON", "ADC_DET_A": "DET_A_ADC", "ADC_DET_B": "DET_B_ADC",
            "ADC_MON_5V": "MON_5V", "ADC_HEAT4_I": "HEAT4_I", "ADC_MON_2V5_CML": "MON_2V5_CML", "ADC_HEAT1_I": "HEAT1_I",
            "ADC_HEAT2_I": "HEAT2_I", "ADC_HEAT3_I": "HEAT3_I"}
    chans = [b for b in range(19) if bits >> b & 1]
    assert len(chans) == len(names) - 1 and chans[-1] == 13, "CHSELR %x against %s" % (bits, names)
    out += [(ADC_IN[c], want[n], "ADC IN%d" % c) for c, n in zip(chans, names) if n != "ADC_VREFINT"]
    return out


def read_netlist(path):
    t = open(path, encoding="utf-8").read()
    val = dict(re.findall(r'\(comp\s+\(ref "([^"]+)"\)\s+\(value "([^"]*)"', t))
    net = {}
    for b in re.split(r"\(net\s+\(code", t)[1:]:
        n = re.search(r'\(name "([^"]*)"', b).group(1).split("/")[-1]
        for r, p in re.findall(r'\(node\s+\(ref "([^"]+)"\)\s+\(pin "([^"]+)"', b):
            net[(r, p)] = n
    return val, net


def number(v):
    m = re.match(r"\s*([\d.]+)\s*([kKmMR]?)", v)
    return float(m.group(1)) * {"k": 1e3, "K": 1e3, "M": 1e6, "m": 1e-3}.get(m.group(2), 1)


def level(n):
    return {"GND": "G", "SNS_SDA": "D", "SNS_SCL": "C"}.get(n, "V" if n.startswith("+3V3") else "open" if n.startswith("unconn") else n)


# (part, its strap pins, {levels: address}) from the data sheets' address tables
TMP = {"GGG": 0x48}
for a2 in "GV":
    for a1 in "GV":
        for a0 in "GV":
            TMP[a2 + a1 + a0] = 0x48 + 4 * (a2 == "V") + 2 * (a1 == "V") + (a0 == "V")
TMP.update({"GDD": 0x50, "GDC": 0x51, "GCD": 0x52, "GCC": 0x53})                 # TMP1075 Table 6-2, "A2 A1 A0"
STRAPS = {"INA3221": (("5",), {"G": 0x40, "V": 0x41, "D": 0x42, "C": 0x43}),
          "TMP117": (("4",), {"G": 0x48, "V": 0x49, "D": 0x4A, "C": 0x4B}),
          "TMP1075": (("5", "6", "7"), TMP),
          "ADS112C04": (("16", "15"), {"VG": 0x44, "VV": 0x45, "VD": 0x46, "VC": 0x47}),
          "ADS7128": (("11",), {"open": 0x10})}


def addresses():
    a = {"U410": int(define(CFG, "MON_INA_U410_ADDR"), 16), "U411": int(define(CFG, "MON_INA_U411_ADDR"), 16),
         "U412": int(define(SENS, "SENS_ADC_ADDR"), 16)}
    a.update({"U%d" % (505 + k): int(define(CFG, "TMP117_ADDR0"), 16) + k for k in range(4)})
    a.update({"U%d" % (510 + k): int(define(CFG, "MON_TMP1075_ADDR0"), 16) + k for k in range(4)})
    for ref, name in ((("U416", "U417"), "ADC16_ADDRS"), (("U514", "U515"), "SENS_TMPX_ADDRS")):
        for r, x in zip(ref, re.findall(r"0x[0-9A-Fa-f]+", define(SENS, name))):
            a[r] = int(x, 16)
    return a


def values():
    """[(what, reference, ohm)]"""
    sh = [int(x) for x in re.findall(r"\d+", re.search(r"shunt_mohm\[2\]\[3\]\s*=\s*(\{.*?\});", MON, re.S).group(1))]
    out = [("shunt", r, x / 1000) for r, x in zip(("R494", "R495", "R496", "R497", "R498", "R901"), sh)]
    ntc = re.search(r"ADC16_ROW_NTC\(dev, c\)[^{]*\{([^}]*)\}", SENS, re.S).group(1).split(",")
    return out, float(ntc[11])


FW_PINS, FW_ADDR, (FW_VAL, FW_RREF) = firmware_pins(), addresses(), values()
INA = {"U410": ("+3V3_PLL", "+3V3_RF", "+2V5_CML"), "U411": ("+5V", "+3V3", "+2V8_GNSS")}
INA_CH = (("12", "11"), ("15", "14"), ("2", "1"))          # INA3221: IN+, IN- of channels 1, 2, 3 (its Table 5-1)


def check(val, net):
    bad = []
    two = {}
    for (r, p), n in net.items():
        two.setdefault(r, {})[p] = n
    at = {}
    for r, d in two.items():
        if len(d) == 2 and re.match(r"R\d", r):
            for n in d.values():
                at.setdefault(n, []).append(r)

    def between(a, b):
        return [r for r in at.get(a, []) if set(two[r].values()) == {a, b}]

    for port, want, where in FW_PINS:
        have = net.get(("U407", str(PKG[port])))
        if have != want:
            bad.append("P%s (pin %d, %s) is on %s, the firmware wants %s" % (port, PKG[port], where, have, want))
    for ref, addr in FW_ADDR.items():
        pins, table = STRAPS[val.get(ref, "")] if val.get(ref) in STRAPS else ((), {})
        got = table.get("".join(level(net.get((ref, p), "none")) for p in pins))
        if got != addr:
            bad.append("%s (%s) answers at %s, the firmware asks at 0x%02X" % (ref, val.get(ref), got and hex(got), addr))
    for ref, pin, low in (("U413", "5", "GND"), ("U414", "1", "GND")):                 # 0x76 and 0x6A: SDO, SA0 low
        if not between(net.get((ref, pin)), low):
            bad.append("%s.%s is not pulled to %s" % (ref, pin, low))
    for what, ref, ohm in FW_VAL:
        if abs(number(val[ref]) - ohm) > 1e-6:
            bad.append("%s is %s, the firmware reckons with %g ohm" % (ref, val[ref], ohm))
    for u, rails in INA.items():
        shunts = ("R494", "R495", "R496") if u == "U410" else ("R497", "R498", "R901")
        for (p, m), rail, sh in zip(INA_CH, rails, shunts):
            if net.get((u, m)) != rail:
                bad.append("%s's IN- (pin %s) is on %s, not %s" % (u, m, net.get((u, m)), rail))
            if set(two[sh].values()) != {net.get((u, p)), rail}:
                bad.append("%s is not across %s's pins %s and %s" % (sh, u, p, m))
    k = [int(x) / 1000 for x in re.findall(r"\d+", define(CFG, "HEATER_SENSE_MOHM_K"))]
    for i, ohm in enumerate(k):
        r = between("HEAT%d_I" % (i + 1), "GND")
        g = sum(1 / number(val[x]) for x in r)
        if not g or abs(1 / g - ohm) > 0.001 * ohm + 1e-3:
            bad.append("HEAT%d_I has %s to ground, the firmware reckons with %g ohm" % (i + 1, [(x, val[x]) for x in r], ohm))
    for pin, rail, a, b in (("VIO_MON", "VIO", "DIV_VIO_NUM", "DIV_VIO_DEN"), ("MON_5V", "+5V", "DIV_5V_NUM", "DIV_5V_DEN"),
                            ("MON_2V5_CML", "+2V5_CML", "DIV_RAIL_NUM", "DIV_RAIL_DEN")):
        up, dn = between(pin, rail), between(pin, "GND")
        want = int(define(CFG, a)) / int(define(CFG, b))
        got = number(val[dn[0]]) / (number(val[dn[0]]) + number(val[up[0]])) if len(up) == len(dn) == 1 else None
        if got is None or abs(got - want) > 1e-3:
            bad.append("%s is %s of %s, the firmware reckons with %.4f" % (pin, got, rail, want))
    for u in ("U416", "U417"):
        p, n = net.get((u, "7"), ""), net.get((u, "6"), "")                            # REFP, REFN pads
        r = [x for x in at.get(p, []) if number(val[x]) == FW_RREF] or [x for x in at.get(n, []) if number(val[x]) == FW_RREF]
        if not r:
            bad.append("%s has no %g ohm at its reference pins (%s, %s)" % (u, FW_RREF, p, n))
    return bad


def main():
    val, net = read_netlist(NETLIST)
    bad = check(val, net)
    for b in bad:
        print("  FAIL", b)
    planted = missed = 0

    def plant(name, v, n):
        nonlocal planted, missed
        planted += 1
        if not [b for b in check(v, n) if b not in bad]:
            missed += 1
            print("  FAIL planted and not noticed: " + name)

    used = sorted({PKG[p] for p, _, _ in FW_PINS})
    for a, b in zip(used, used[1:]):
        n = dict(net)
        n[("U407", str(a))], n[("U407", str(b))] = net[("U407", str(b))], net[("U407", str(a))]
        plant("U407 pins %d and %d exchanged" % (a, b), val, n)
    for ref in FW_ADDR:
        for p in STRAPS[val[ref]][0]:
            n = dict(net)
            n[(ref, p)] = "+3V3" if net[(ref, p)] == "GND" else "GND"
            plant("%s pin %s on %s" % (ref, p, n[(ref, p)]), val, n)
    div = [r for r in val if re.match(r"R\d", r) and {net.get((r, "1")), net.get((r, "2"))} in (
        {"VIO_MON", "VIO"}, {"VIO_MON", "GND"}, {"MON_5V", "+5V"}, {"MON_5V", "GND"}, {"MON_2V5_CML", "+2V5_CML"},
        {"MON_2V5_CML", "GND"}, {"HEAT1_I", "GND"}, {"HEAT2_I", "GND"}, {"HEAT3_I", "GND"}, {"HEAT4_I", "GND"})]
    for r in [r for _, r, _ in FW_VAL] + div:
        v = copy.copy(val)
        v[r] = "%g" % (2 * number(val[r]))
        plant("%s doubled" % r, v, net)
    print("netlist: %d pins, %d addresses, %d values: %d fault(s); %d faults planted, %d missed"
          % (len(FW_PINS), len(FW_ADDR) + 2, len(FW_VAL) + len(div) + 2, len(bad), planted, missed))
    return 1 if bad or missed else 0


if __name__ == "__main__":
    sys.exit(main())
