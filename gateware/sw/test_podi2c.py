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
        self.addr, self.path = 0x31, "fake"

    def read_sub(self, sub, n):
        off = ((sub[0] << 8) | sub[1]) - podi2c.POD_BASE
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
