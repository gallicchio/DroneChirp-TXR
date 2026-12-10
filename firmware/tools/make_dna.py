#!/usr/bin/env python3
"""make_dna.py - the pod's SYZYGY DNA image, made by Opal Kelly's own syzygy-tools.py from tools/pod_dna.json.

syzygy-tools (datasheets/syzygy-github/syzygy-tools, commit 1a646e8; MIT) builds the 40-byte header, its CRC and the
strings.  It is run here with a placeholder serial of SERIAL_LEN characters: the serial is the last string, outside
the CRC (DNA spec 3.2.3: the CRC "protects the data header information but does not protect the string contents"),
so the firmware replaces those characters at run time with the STM32's 96-bit unique ID (24 hex digits) and the
header and its CRC stay valid.  Only the serial's *length* is in the header.

The script then checks the blob independently of Opal Kelly's code (layout from DNA spec Table 4, CRC-16/CCITT-FALSE
over the 40-byte header = 0) and writes src/gen/dna_image.h.  If syzygy-tools is not on this PC (datasheets/ is not
committed), --check still verifies the committed header with the independent model.

    python3 tools/make_dna.py            # regenerate src/gen/dna_image.h
    python3 tools/make_dna.py --check    # verify the committed header (and that syzygy-tools agrees, if present)

Two boards, one header (the consistency audit, 2026-12-09; docs/review/DECISIONS.md "Six questions from the consistency
audit"): RC3's image from tools/pod_dna_rc3.json (3.3 V 1600 mA: group 1's heater runs from 3.3 V) and RC2.1's from
tools/pod_dna.json, chosen by config.h's POD_RC3.  Each board's declared 5 V and 3.3 V loads must cover sim/budget.py's
draw for that board (build/budget.json: "power" is RC3's, "power_rc21" RC2.1's); the header carries those draws as
DNA_BUDGET_5V_MA and DNA_BUDGET_3V3_MA for test_dna.c.  With no build/budget.json (a fresh clone) the committed
header's figures stand and the comparison is noted as not made.
"""
import argparse
import json
import math
import os
import runpy
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FW = os.path.dirname(HERE)
ROOT = os.path.dirname(FW)
JSON = os.path.join(HERE, "pod_dna.json")              # RC2.1
JSON_RC3 = os.path.join(HERE, "pod_dna_rc3.json")      # RC3, the board to order
BUDGET = os.path.join(ROOT, "build", "budget.json")
SZG_TOOLS = os.path.join(ROOT, "datasheets", "syzygy-github", "syzygy-tools", "dna-tools", "syzygy-tools.py")
HEADER = os.path.join(FW, "src", "gen", "dna_image.h")
SERIAL_LEN = 24                       # 96-bit UID as 24 hex digits
PLACEHOLDER = "0" * SERIAL_LEN
DNA_AREA = 1024                       # bytes reported as the "EEPROM size" (as Opal Kelly's AVR firmware does)


def crc16(data):
    """DNA spec Figure 4 (CRC-16/CCITT, poly 0x1021, init 0xFFFF, MSB first), written out bit by bit."""
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


def model_blob(cfg, serial):
    """Independent model of DNA spec Table 4."""
    strings = [cfg["manufacturer_name"], cfg["product_name"], cfg["product_model"], cfg["product_version"], serial]
    attr = (1 if cfg["is_lvds"] else 0) | (2 if cfg["is_doublewide"] else 0) | (4 if cfg.get("is_txr4") else 0)
    req = (1, 1) if cfg.get("is_txr4") else (0, 0)
    vio = []
    for r in cfg["vio"]:
        vio += [r["min"], r["max"]]
    total = 40 + sum(len(s) for s in strings)
    hdr = struct.pack("<HHBBBBHHHH8H", total, 40, 1, 1, req[0], req[1], cfg["max_5v_load"], cfg["max_3v3_load"],
                      cfg["max_vio_load"], attr, *vio)
    hdr += bytes(len(s) for s in strings) + b"\x00"
    c = crc16(hdr)
    hdr += bytes([c >> 8, c & 0xFF])
    return hdr + b"".join(s.encode("ascii") for s in strings)


def run_syzygy_tools(serial, json_path=JSON):
    """Run Opal Kelly's script (unmodified) in-process with the intelhex stub on the path."""
    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "dna.bin")
        argv = sys.argv
        sys.path.insert(0, os.path.join(HERE, "stubs"))
        sys.argv = [SZG_TOOLS, "-d", json_path, "-s", serial, "--dna_binary_out", out]
        try:
            import contextlib
            import io
            with contextlib.redirect_stdout(io.StringIO()):
                runpy.run_path(SZG_TOOLS, run_name="__main__")
        finally:
            sys.argv = argv
            sys.path.pop(0)
        return open(out, "rb").read()


def render_block(cfg, blob, json_name, budget):
    """One board's defines and array."""
    serial_off = len(blob) - SERIAL_LEN
    L = ["/* %s: \"%s\" / \"%s\" / \"%s\" rev %s; VIO %d-%d (10 mV); loads 5 V %d mA, 3.3 V %d mA, VIO %d mA;"
         % (json_name, cfg["manufacturer_name"], cfg["product_name"], cfg["product_model"], cfg["product_version"],
            cfg["vio"][0]["min"], cfg["vio"][0]["max"], cfg["max_5v_load"], cfg["max_3v3_load"], cfg["max_vio_load"]),
         " * attributes %#x.  sim/budget.py's draw for this board: 5 V %d mA, 3.3 V %d mA (%s). */"
         % (blob[14] | blob[15] << 8, budget[0], budget[1], budget[2]),
         "#define DNA_IMAGE_LEN %d" % len(blob),
         "#define DNA_HEADER_LEN 40",
         "#define DNA_SERIAL_OFFSET %d" % serial_off,
         "#define DNA_SERIAL_LEN %d" % SERIAL_LEN,
         "#define DNA_AREA_SIZE %d   /* reported at sub-addresses 0x0004/0x0005 */" % DNA_AREA,
         "#define DNA_SPEC_MAJOR %d" % blob[4], "#define DNA_SPEC_MINOR %d" % blob[5],
         "#define DNA_VIO_MIN_10MV %d" % cfg["vio"][0]["min"], "#define DNA_VIO_MAX_10MV %d" % cfg["vio"][0]["max"],
         "#define DNA_MAX_5V_MA %d" % cfg["max_5v_load"], "#define DNA_MAX_3V3_MA %d" % cfg["max_3v3_load"],
         "#define DNA_MAX_VIO_MA %d" % cfg["max_vio_load"],
         "#define DNA_BUDGET_5V_MA %d" % budget[0], "#define DNA_BUDGET_3V3_MA %d" % budget[1], "",
         "static const uint8_t dna_image[DNA_IMAGE_LEN] = {"]
    for i in range(0, len(blob), 16):
        L.append("    " + ", ".join("0x%02X" % b for b in blob[i:i + 16]) + ",")
    return L + ["};"]


def render(blobs, budgets):
    L = ["/* dna_image.h - GENERATED by tools/make_dna.py: Opal Kelly syzygy-tools.py (commit 1a646e8) run on",
         " * tools/pod_dna_rc3.json (RC3) and tools/pod_dna.json (RC2.1) with a %d-character placeholder serial." % SERIAL_LEN,
         " * Do not edit: run `make gen`.  config.h's POD_RC3 picks the board's image.",
         " * The serial (bytes DNA_SERIAL_OFFSET..+DNA_SERIAL_LEN) is filled from the 96-bit UID at run time; it is",
         " * outside the header CRC, so the header below stays valid.",
         " */",
         "#ifndef DNA_IMAGE_H", "#define DNA_IMAGE_H", "#include <stdint.h>", "#include \"config.h\"", "",
         "#if POD_RC3"]
    L += render_block(CFG_RC3, blobs["RC3"], "tools/pod_dna_rc3.json, RC3", budgets["RC3"])
    L += ["#else"]
    L += render_block(CFG, blobs["RC2.1"], "tools/pod_dna.json, RC2.1", budgets["RC2.1"])
    L += ["#endif", "", "#endif", ""]
    return "\n".join(L)


def budgets_from_json():
    """{board: (5 V mA, 3.3 V mA, source)} from build/budget.json, rounded up; None if it is absent."""
    if not os.path.exists(BUDGET):
        return None
    b = json.load(open(BUDGET))
    out = {}
    for board, key in (("RC3", "power"), ("RC2.1", "power_rc21")):
        p = b.get(key) or b["power"]
        out[board] = (int(math.ceil(p["from_5v_a"] * 1000)), int(math.ceil(p["from_3v3_a"] * 1000)),
                      "build/budget.json %s" % key)
    return out


def budgets_from_header():
    """The committed header's figures, for a run with no build/budget.json."""
    import re
    t = open(HEADER).read() if os.path.exists(HEADER) else ""
    parts = t.split("#else")
    if len(parts) != 2:
        raise SystemExit("make_dna: no build/budget.json and no two-board header to take the budget's figures from")
    got = {}
    for board, part in (("RC3", parts[0]), ("RC2.1", parts[1])):
        f = lambda n: int(re.search(r"#define %s (\d+)" % n, part).group(1))
        got[board] = (f("DNA_BUDGET_5V_MA"), f("DNA_BUDGET_3V3_MA"),
                      re.search(r"3\.3 V \d+ mA \(([^)]*)\)", part).group(1))
    return got


CFG = json.load(open(JSON))
CFG_RC3 = json.load(open(JSON_RC3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    have_tools = os.path.exists(SZG_TOOLS)
    if not have_tools:
        print("note: %s not found; using the independent model only" % os.path.relpath(SZG_TOOLS, ROOT))
    blobs = {}
    for board, cfg, path in (("RC3", CFG_RC3, JSON_RC3), ("RC2.1", CFG, JSON)):
        model = model_blob(cfg, PLACEHOLDER)
        assert crc16(model[:40]) == 0, "header CRC"
        assert len(model) <= DNA_AREA
        if have_tools:
            blob = run_syzygy_tools(PLACEHOLDER, path)
            if blob != model:
                raise SystemExit("%s: syzygy-tools.py and the independent model disagree:\n %s\n %s"
                                 % (board, blob.hex(), model.hex()))
            print("%s: syzygy-tools.py output (%d bytes) matches the independent DNA model; header CRC ok" % (board, len(blob)))
        blobs[board] = model
    budgets = budgets_from_json()
    if budgets is None:
        budgets = budgets_from_header()
        print("note: build/budget.json absent: the committed header's budget figures stand, not rechecked")
    for board, cfg in (("RC3", CFG_RC3), ("RC2.1", CFG)):
        i5, i33, src = budgets[board]
        if cfg["max_5v_load"] < i5 or cfg["max_3v3_load"] < i33:
            raise SystemExit("%s: the DNA's loads (5 V %d mA, 3.3 V %d mA) do not cover sim/budget.py's draw (%d, %d mA, %s)"
                             % (board, cfg["max_5v_load"], cfg["max_3v3_load"], i5, i33, src))
        print("%s: DNA loads 5 V %d mA, 3.3 V %d mA cover sim/budget.py's %d and %d mA (%s)"
              % (board, cfg["max_5v_load"], cfg["max_3v3_load"], i5, i33, src))
    text = render(blobs, budgets)
    if a.check:
        if not os.path.exists(HEADER) or open(HEADER).read() != text:
            raise SystemExit("stale: %s (run make gen)" % HEADER)
        print("make_dna: %s up to date" % os.path.relpath(HEADER, FW))
        return
    os.makedirs(os.path.dirname(HEADER), exist_ok=True)
    open(HEADER, "w").write(text)
    print("wrote %s (RC3 and RC2.1, %d bytes each)" % (os.path.relpath(HEADER, FW), len(blobs["RC3"])))


if __name__ == "__main__":
    main()
