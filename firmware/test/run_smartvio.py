#!/usr/bin/env python3
"""run_smartvio.py - Opal Kelly's smartvio-brain (the Brain-1's SmartVIO controller, unmodified) against the simulated
pod: test/build/smartvio_sim is smartvio-brain.cpp + syzygy.c linked with smartvio_shim.c, which puts the pod's
firmware on a simulated I2C bus behind "/dev/i2c-sim".  Each run is a fresh power-up of the pod.

Checks: -j finds the pod on Port B with its DNA strings and solves VIO2 = 3.30 V (the pod's DNA asks for 3.30 V only,
for the gateware's LVCMOS33 S lines); -r programs the Brain-1's TPS65400 and the pod then sees VIO good and
starts REFCLK; -d dumps the DNA byte for byte; -s -2 330 at 3.3 V; Port A (address 0x30) lands in VIO group 1;
with no valid R_GA the pod does not answer and SmartVIO carries on without it; VIO forced to 1.80 V is refused."""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FW = os.path.dirname(HERE)
SIM = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "build", "smartvio_sim")
# the board the sim was built for (test/Makefile passes it): 1 RC3 (the default), 0 RC2.1; src/gen/dna_image.h holds
# both boards' images, RC3's under "#if POD_RC3" and RC2.1's under "#else" (the consistency audit, 2026-12-09)
POD_RC3 = int(sys.argv[2]) if len(sys.argv) > 2 else 1
SERIAL = "4C4F543189ABCDEF00123456"
fails = 0


def check(cond, msg):
    global fails
    print("  %s %s" % ("ok  " if cond else "FAIL", msg))
    if not cond:
        fails += 1


def run(args, rga_mv=None):
    envv = dict(os.environ)
    if rga_mv is not None:
        envv["SIM_RGA_MV"] = str(rga_mv)
    p = subprocess.run([SIM] + args + ["/dev/i2c-sim"], capture_output=True, text=True, env=envv, timeout=60)
    pod = {}
    m = re.search(r"SIMPOD (.*)", p.stderr)
    if m:
        for kv in m.group(1).split():
            k, v = kv.split("=")
            pod[k] = int(v, 0)
    return p.returncode, p.stdout, pod


def expected_dna():
    text = open(os.path.join(FW, "src", "gen", "dna_image.h")).read()
    rc3, rc21 = text.split("#if POD_RC3", 1)[1].split("#else", 1)
    text = rc3 if POD_RC3 else rc21.split("#endif", 1)[0]
    blob = bytes(int(x, 16) for x in re.findall(r"0x([0-9A-F]{2})", text.split("dna_image[DNA_IMAGE_LEN] = {")[1].split("};")[0]))
    off = int(re.search(r"#define DNA_SERIAL_OFFSET (\d+)", text).group(1))
    return blob[:off] + SERIAL.encode() + blob[off + len(SERIAL):]


def main():
    print("smartvio-brain -j (JSON: DNA strings and the SmartVIO solution)")
    rc, out, pod = run(["-j"])
    j = json.loads(out.strip().splitlines()[-1])
    port = j["port"][1]
    check(rc == 0, "exit status 0")
    check(j["port"][0] is None and j["port"][2] is None and j["port"][3] is None, "only Port B (0x31) answers")
    check(port is not None and port["manufacturer"] == "Gallicchio Lab", "manufacturer")
    check(port and port["product_name"] == "DroneChirp-TXR" and port["product_model"] == "DroneChirp-TXR", "product")
    check(port and port["product_version"] == "B", "version B (rev B hardware)")
    check(port and port["serial_number"] == SERIAL, "serial = the 96-bit UID")
    check(j["vio"] == [120, 330], "VIO1 1.20 V (empty group), VIO2 3.30 V: %s" % j["vio"])
    check(pod.get("model_errors") == 0, "I2C peripheral model: no errors")
    check(pod.get("vio_good") == 0 and pod.get("refclk") == 0, "-j sets no voltage: VIO off, REFCLK off")

    print("smartvio-brain -r (run SmartVIO: program the TPS65400, print the strings)")
    rc, out, pod = run(["-r"])
    check(rc == 0, "exit status 0")
    check("Setting VIO2 to: 330" in out, "sets VIO2 to 3.30 V")
    check("Manufacturer: Gallicchio Lab" in out and "Serial: " + SERIAL in out, "prints the DNA strings")
    check(abs(pod.get("vio2_mv", 0) - 3296) <= 1, "the TPS65400 makes %d mV" % pod.get("vio2_mv", 0))
    check(pod.get("vio_good") == 1, "the pod sees VIO good at 3.296 V")
    check(pod.get("refclk") == 1 and pod.get("locked") == 1, "and starts REFCLK (PLL locked)")
    check(pod.get("model_errors") == 0, "I2C peripheral model: no errors")

    print("smartvio-brain -d (dump the DNA)")
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "dna.bin")
        rc, out, pod = run(["-d", path, "-p", "2"])
        got = open(path, "rb").read() if os.path.exists(path) else b""
    check(rc == 0, "exit status 0")
    check(got == expected_dna(), "the dump equals the generated image with the UID serial (%d bytes)" % len(got))

    print("smartvio-brain -s -2 180 (VIO2 forced to 1.80 V, below the DNA's range)")
    rc, out, pod = run(["-s", "-2", "180"])
    check(rc == 0 and abs(pod.get("vio2_mv", 0) - 1789) <= 2, "TPS65400 at %d mV" % pod.get("vio2_mv", 0))
    check(pod.get("vio_good") == 0 and pod.get("refclk") == 0, "VIO not good: REFCLK stays off")

    print("Port A (R_GA 210 k: 3.147 V, address 0x30)")
    rc, out, pod = run(["-j"], rga_mv=3147)
    j = json.loads(out.strip().splitlines()[-1])
    check(pod.get("addr") == 0x30 and j["port"][0] is not None and j["port"][1] is None, "found at 0x30 on Port A")
    check(j["vio"] == [330, 120], "VIO1 3.30 V, VIO2 1.20 V: %s" % j["vio"])

    print("no carrier pull-down (R_GA at 3.3 V)")
    rc, out, pod = run(["-j"], rga_mv=3300)
    j = json.loads(out.strip().splitlines()[-1])
    check(pod.get("addr") == 0 and all(p is None for p in j["port"]), "the pod stays off the bus")
    check(j["vio"] == [120, 120], "SmartVIO falls back to the FPGA's own range")

    print("smartvio: %d failures" % fails)
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
