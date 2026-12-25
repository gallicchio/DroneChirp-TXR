#!/usr/bin/env python3
"""test_podi2c.py - podi2c.py against the pMCU firmware's own register map (../../firmware/src/regs.h): every register
podi2c names sits at regs.h's offset with its width, the HEAT_STATE bits and the command keys agree, and the parked
state, heaters, set point and autostart helpers write what the firmware expects (on a fake register file)."""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import podi2c  # noqa: E402

SENSORS_H = os.path.join(HERE, "..", "..", "firmware", "src", "sensors.h")
TMP117_H = os.path.join(HERE, "..", "..", "firmware", "src", "tmp117.h")
REGS_H = os.path.join(HERE, "..", "..", "firmware", "src", "regs.h")


def regs_h():
    text = open(REGS_H).read()
    offs = {m.group(1): int(m.group(2), 16)
            for m in re.finditer(r"^#define\s+REG_(\w+)\s+(0x[0-9A-Fa-f]+)", text, re.M)}
    cal = {m.group(1): int(m.group(2), 16) for m in re.finditer(r"^#define\s+(CAL_\w+)\s+(0x[0-9A-Fa-f]+)", text, re.M)}
    bits = {m.group(1): int(m.group(2)) for m in re.finditer(r"^#define\s+(HS_\w+)\s+\(1u\s*<<\s*(\d+)\)", text, re.M)}
    keys = {m.group(1): int(m.group(2), 16) for m in re.finditer(r"^#define\s+(KEY_\w+|BOOT_KEY_VALUE)\s+(0x[0-9A-Fa-f]+)u",
                                                                  text, re.M)}
    ctl = {m.group(1): int(m.group(2)) for m in re.finditer(r"^#define\s+(CTL_\w+)\s+\(1u\s*<<\s*(\d+)\)", text, re.M)}
    return text, offs, cal, bits, keys, ctl


class FakePod(podi2c.Pod):
    """A Pod whose I2C is a 256-byte register file with the firmware's rules that the helpers depend on."""
    def __init__(self):                                 # no device opened
        self.mem = bytearray(256)
        self.sens = bytearray(podi2c.SENS_SIZE)
        self.addr, self.path = 0x31, "fake"

    def read_sub(self, sub, n):
        off = ((sub[0] << 8) | sub[1]) - podi2c.POD_BASE
        if off >= 0x200:
            return bytes(self.sens[off - 0x200:off - 0x200 + n])
        return bytes(self.mem[off:off + n])

    def write_sub(self, sub, payload):
        off = ((sub[0] << 8) | sub[1]) - podi2c.POD_BASE
        if off == 0x14 and self.mem[0x08] & 1:          # SETPOINT with CONTROL[0] set: refused, counted
            self.mem[0x52] += 1
            return
        self.mem[off:off + len(payload)] = payload
        if off == 0x08 and self.mem[0x09] & 0x80:       # CAL_SAVE: done at once, self-clearing
            self.mem[0x09] &= 0x7F
            self.mem[0x7A] = (self.mem[0x7A] & ~2) | (2 if self.mem[0xA2] == 1 and self.mem[0xA3] == 0 else 0)


class T(unittest.TestCase):
    def test_offsets_match_the_firmware(self):
        text, offs, cal, _, _, _ = regs_h()
        for name, (off, n) in podi2c.REGS.items():
            if name.startswith("CAL_"):
                self.assertEqual(off, offs["CAL"] + cal[name], name)
                continue
            base = re.sub(r"\d+$", "", name)
            if name in offs:
                self.assertEqual(off, offs[name], name)
            elif base in offs:                          # TEMP0..3, HEATER_MW0..3, RAIL_MA0..4, TEMP_X0..3
                self.assertTrue(offs[base] <= off < offs[base] + 16, name)
            elif name.startswith("RAIL_"):
                self.assertTrue(offs["RAIL"] <= off < offs["RAIL"] + 12, name)
            elif name == "HEATER_MA3":
                self.assertEqual(off, offs["HEATER_MA3"])
            else:
                self.fail("%s is not in regs.h" % name)
        self.assertEqual(podi2c.REGS["HEAT_STATE"], (offs["HEAT_STATE"], 2))

    def test_bits_and_keys(self):
        _, _, cal, bits, keys, ctl = regs_h()
        names = ["HS_ARMED", "HS_AUTOSTART", "HS_AT_LIMIT", "HS_READY", "HS_CAL_MISMATCH", "HS_CAL_UNTAGGED",
                 "HS_NOT_ARMED", "HS_PARKED"]
        for i, n in enumerate(names):
            self.assertEqual(bits[n], i, n)
        self.assertEqual(len(podi2c.HS_BITS), len(names))
        self.assertEqual(keys["BOOT_KEY_VALUE"], podi2c.KEY_BOOTLOADER)
        self.assertEqual(keys["KEY_WDT_TEST"], podi2c.KEY_WDT_TEST)
        self.assertEqual(keys["KEY_IDENTIFY"], podi2c.KEY_IDENTIFY)
        self.assertEqual(1 << ctl["CTL_HEATERS_ON"], podi2c.CONTROL_HEATERS_ON)
        self.assertEqual(1 << ctl["CTL_ARM_FORCE"], podi2c.CONTROL_ARM_FORCE)
        self.assertEqual(1 << ctl["CTL_CAL_SAVE"], podi2c.CONTROL_CAL_SAVE)

    def test_decode_heat_state(self):
        snap = bytearray(128)
        snap[0x7A], snap[0x7B] = 0x89, 0x42             # armed, parked, ready grade 2, group 3 stuck
        d = podi2c.decode(snap)
        text = "\n".join(podi2c.format_telemetry(d))
        self.assertIn("armed", text)
        self.assertIn("parked", text)
        self.assertIn("ready grade 3e-4", text)
        self.assertIn("STUCK-LOOP TRIP, group 3", text)

    def test_sensor_block_matches_the_firmware(self):
        text = open(SENSORS_H).read()
        h = {m.group(1): int(m.group(2), 16) for m in re.finditer(r"^#define\s+(SENS_\w+)\s+(0x[0-9A-Fa-f]+)u?\s*$", text, re.M)}
        self.assertEqual((podi2c.SENS_BASE, podi2c.SENS_SIZE), (h["SENS_SUB_BASE"], h["SENS_SIZE"]))
        theirs = {"ENV_T_C100": "SENS_ENV_T", "ENV_RH_C100": "SENS_ENV_RH", "IMU_T_C100": "SENS_IMU_T", "VIB_RMS_MG": "SENS_VIB_RMS",
                  "TEMPX2_0": "SENS_TEMPX2"}
        for name, (off, n) in podi2c.SENS.items():
            if name == "TEMPX2_1":
                self.assertEqual(off, h["SENS_TEMPX2"] + 2)
                continue
            key = theirs.get(name, name if name.startswith("SENS_") else "SENS_" + name)
            self.assertEqual((off, n), (h[key], 2), name)
        bits = {m.group(1): int(m.group(2)) for m in re.finditer(r"^#define\s+(S[AF]_\w+)\s+\(1u << (\d+)\)", text, re.M)}
        self.assertEqual(bits, {"SA_VTUNE": 0, "SA_DET_REF": 1, "SA_DET_CLK": 2, "SA_ADC16": 3, "SF_ADC": 0, "SF_ENV": 1, "SF_IMU": 2})
        self.assertIn("#define SF_ADC16(k) (1u << (4 + (k)))", text)
        self.assertIn("#define SF_TMPX(k)  (1u << (8 + (k)))", text)
        ee = re.findall(r"TMP117_EE_(\w+) = (\d)", open(TMP117_H).read())
        self.assertEqual(ee, [("UNCHECKED", "0"), ("OK", "1"), ("PROGRAMMED", "2"), ("FAILED", "3"), ("ABSENT", "4")])

    def test_sensor_block_printed(self):
        p = FakePod()
        put = lambda off, v: p.sens.__setitem__(slice(off, off + 2), podi2c.le_bytes(v & 0xFFFF, 2))   # noqa: E731
        put(0x02, 0x0210), put(0x00, 0x0002), put(0x04, 0x0206)
        put(0x20, 1423), put(0x22, -1790), put(0x24, 0x8000), put(0x28, 7230), put(0x2A, 0x8000)
        text = "\n".join(podi2c.format_sens(p.sensors()))
        for want in ("SENS_FAULTS   : 0x0210: U416 (16-bit ADC), U515", "SENS_ALARM    : 0x0002: DET_REF outside", "ADC ADS7128, BME688 found",
                     "1423 mV", "-17.90 dBm, no reading", "U514 72.30 C, U515 no reading"):
            self.assertIn(want, text)

    def test_cut_off_printed(self):
        p = FakePod()
        for v, ok in ((0x1212, True), (0x1111, True), (0x1112, True), (0, False), (0x1411, False), (0x1131, False)):
            p.mem[0x58:0x5A] = podi2c.le_bytes(v, 2)
            self.assertEqual(podi2c.ee_text(v)[1], ok)
            text = "\n".join(podi2c.format_telemetry(p.telemetry()))
            self.assertEqual("the 85 C cut-off is in every sensor" in text, ok, hex(v))
            self.assertEqual("TREAT THE CUT-OFF AS NOT ARMED" in text, not ok, hex(v))

    def test_attenuators(self):
        p = FakePod()
        self.assertEqual(p.set_atten("AB", 31.75), 31.75)
        self.assertEqual((p.read("ATTEN_A"), p.read("ATTEN_B")), (127, 127))
        p.set_atten("B", 0)
        self.assertEqual((p.read("ATTEN_A"), p.read("ATTEN_B")), (127, 0))
        for bad in (-0.25, 32.0, 0.1):
            self.assertRaises(ValueError, p.set_atten, "A", bad)

    def test_park_heaters_setpoint_autostart(self):
        p = FakePod()
        p.write("CONTROL", 0x0B07)                      # outputs requested, heaters on
        p.write("ATTEN_A", 40)
        p.park()
        self.assertEqual(p.read("CONTROL"), 0x0B04)
        self.assertEqual((p.read("ATTEN_A"), p.read("ATTEN_B")), (127, 127))
        p.set_heaters(True)
        self.assertEqual(p.read("CONTROL"), 0x0B06)
        self.assertEqual(p.set_setpoint(61.5), 61.5)
        with self.assertRaises(ValueError):
            p.set_setpoint(71.0)
        p.write("CONTROL", 0x0B07)
        with self.assertRaises(IOError):
            p.set_setpoint(60.0)                        # refused with the outputs on
        p.write("CONTROL", 0x0B06)
        self.assertTrue(p.set_autostart(True, setpoint_c=62.0))
        self.assertEqual(p.read("CAL_HEAT_AUTO"), 1)
        self.assertEqual(p.read("CAL_SETPOINT"), 6200)
        self.assertTrue(p.set_autostart(False))
        p.identify()
        self.assertEqual(p.read("BOOT_KEY"), podi2c.KEY_IDENTIFY)


if __name__ == "__main__":
    unittest.main(verbosity=1)
