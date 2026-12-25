"""podi2c.py - the DroneChirp-TXR pod's pMCU on the SYZYGY I2C bus.

docs/INTERFACES.md section 3: the pMCU answers at the DNA address its R_GA
divider gives (0x31 on the Brain-1's Port B), on the bus Linux calls
/dev/i2c-1, with two-byte sub-addresses, high byte first, 1-32 bytes per
transaction. The pod's registers are at sub-address 0x4000 + offset,
little-endian.

A read is a write of the sub-address followed by a read, joined by a repeated
start (I2C_RDWR) when Python has ctypes; otherwise two transactions with a
stop between them (the pMCU firmware must accept both; see README).

Python 3.5 compatible (the Brain-1's stock image).
"""
from __future__ import print_function

import fcntl
import os
import time

try:
    import ctypes
except ImportError:
    ctypes = None

I2C_SLAVE = 0x0703
I2C_SLAVE_FORCE = 0x0706
I2C_RDWR = 0x0707
I2C_M_RD = 0x0001

POD_ADDR = 0x31
POD_BASE = 0x4000
POD_ID = 0x44434852            # "DCHR"
MAX_XFER = 32

# name: (offset, bytes)
REGS = {
    "ID": (0x00, 4), "VERSION": (0x04, 2), "STATUS": (0x06, 2), "CONTROL": (0x08, 2),
    "REF_HZ": (0x0A, 4), "SYSREF_DELAY": (0x0E, 2), "ATTEN_A": (0x10, 2), "ATTEN_B": (0x12, 2),
    "SETPOINT": (0x14, 2), "HEATER_MAX_MW": (0x16, 2),
    "HEATER_GAIN_PCT": (0x18, 2), "ALERT_LATCH": (0x1A, 2), "RESET_CAUSE": (0x1C, 2),     # INTERFACES.md 3.6
    "BOOT_KEY": (0x1E, 2),     # write-only command keys (KEY_* below)
    "TEMP0": (0x20, 2), "TEMP1": (0x22, 2), "TEMP2": (0x24, 2), "TEMP3": (0x26, 2),    # loops 1-4's sensors
    "HEATER_MW0": (0x28, 2), "HEATER_MW1": (0x2A, 2), "HEATER_MW2": (0x2C, 2), "HEATER_MW3": (0x2E, 2),
    "DET_A": (0x30, 2), "DET_B": (0x32, 2),
    "RAIL_5V": (0x34, 2), "RAIL_3V3_PLL": (0x36, 2), "RAIL_3V3_RF": (0x38, 2),       # U411, U410 (or the ADC)
    "RAIL_2V5_CML": (0x3A, 2), "RAIL_3V3": (0x3C, 2), "RAIL_VIO": (0x3E, 2),
    "UPTIME_S": (0x40, 4), "PPS_COUNT": (0x44, 4), "LOCK_LOSSES": (0x48, 2),
    "BAND": (0x5A, 2),         # INTERFACES.md 3.6: [1:0] channel A's band code, [3:2] channel B's
    "BAND_DRIVEN": (0x5C, 2),  # read-only, BAND's layout: the codes the switches' V1/V2 lines now select
    "HEATER_MA0": (0x4A, 2), "HEATER_MA1": (0x4C, 2), "HEATER_MA2": (0x4E, 2),
    "HEATER_MA3": (0x5E, 2),   # group 4's measured current (0x50 is FAULTS)
    "FAULTS": (0x50, 2), "BAD_WRITES": (0x52, 2), "PLL_STATE": (0x54, 2), "REF_FILT": (0x56, 2),
    "TMP117_EEPROM": (0x58, 2),
    # telemetry (INTERFACES.md 3.6): signed; 0x8000 while the chip is missing or failed
    "RAIL_MA0": (0x60, 2), "RAIL_MA1": (0x62, 2), "RAIL_MA2": (0x64, 2), "RAIL_MA3": (0x66, 2), "RAIL_MA4": (0x68, 2),
    "GNSS_MV": (0x6A, 2), "POWER_IN_MW": (0x6C, 2),         # rev B: 0x6A is +2V8_GNSS (rev A's NEG3V3_MV)
    "TEMP_X0": (0x6E, 2), "TEMP_X1": (0x70, 2), "TEMP_X2": (0x72, 2), "TEMP_X3": (0x74, 2),
    "GNSS_MA": (0x76, 2),                                     # rev B: the GNSS LNAs' current (U411 channel 3)
    "HEAT_STATE": (0x7A, 2),   # the heaters' state beyond STATUS (HS_BITS; firmware/src/regs.h HS_*)
    # the CAL block's power-up settings (CAL + 0x22..0x27; firmware/src/regs.h): store with CONTROL[15]
    "CAL_HEAT_AUTO": (0xA2, 2), "CAL_SETPOINT": (0xA4, 2), "CAL_AT_SETPOINT": (0xA6, 2),
    "CAL_REF_MHZ": (0xAA, 2),  # the reference tried first at power-up (125 MHz, the drone's GPSDO, if unset)
}
# the sensors' block at sub-address 0x4200 (INTERFACES.md 3.6, "the round-seven sensors"; firmware/src/sensors.h), read-only
SENS_BASE, SENS_SIZE = 0x4200, 0x60
SENS = {
    "SENS_ALARM": (0x00, 2), "SENS_FAULTS": (0x02, 2), "SENS_INFO": (0x04, 2), "SENS_CYCLES": (0x08, 2),
    "VTUNE_MV": (0x20, 2), "DET_REF_CDBM": (0x22, 2), "DET_CLK_CDBM": (0x24, 2),
    "TEMPX2_0": (0x28, 2), "TEMPX2_1": (0x2A, 2),             # U514, U515
    "ENV_T_C100": (0x38, 2), "ENV_RH_C100": (0x3A, 2), "IMU_T_C100": (0x4C, 2), "VIB_RMS_MG": (0x4E, 2),
}
SENS_ALARM_BITS = ["Vtune outside 0.4-2.8 V", "DET_REF outside its window", "DET_CLK outside its window", "a 16-bit ADC reading"]
SENS_FAULT_BITS = ["U412 (slow ADC)", "U413 (BME688)", "U414 (LSM6DSO)", "bit 3", "U416 (16-bit ADC)", "U417 (16-bit ADC)", "bit 6", "bit 7",
                   "U514", "U515"]
EE_NAMES = ("NOT YET CHECKED", "already right", "programmed and verified", "PROGRAMMING FAILED", "NO ANSWER")   # tmp117.h
NA = 0x8000                    # a telemetry reading whose chip is missing or failed
RAIL_NAMES = ("+5V", "+3V3_PLL", "+3V3_RF", "+2V5_CML", "+3V3", "VIO")     # RAIL[0..5]; RAIL_MA[0..4]
TEMP_NAMES = ("loop 1", "loop 2", "loop 3", "loop 4")                     # TEMP[0..3]: U505-U508
TEMP_X_NAMES = ("cold end (U510)", "bank A (U511)", "bank B (U512)", "far end (U513)")   # TEMP_X[0..3]
MON_CHIPS = ("U410 INA3221 (+3V3_PLL, +3V3_RF, +2V5_CML)", "U411 INA3221 (5 V, 3.3 V inputs, +2V8_GNSS)",
             "U510 TMP1075", "U511 TMP1075", "U512 TMP1075", "U513 TMP1075")
FAULT_BITS = ["TMP117 loop 1", "TMP117 loop 2", "TMP117 loop 3", "TMP117 loop 4",
              "heater 1", "heater 2", "heater 3", "heater 4", "no valid R_GA", "CAL invalid at boot"] + \
             [c.split(" (")[0] + " missing or failed" for c in MON_CHIPS]
PLL_STATES = ("off", "CE wait", "locking", "SYSREF wait", "running", "unlocked", "retry wait", "?")   # lmx2572.h
SYSREF_DELAY_MAX = 200

STATUS_BITS = ["PLL locked", "reference present", "VIO good", "REFCLK enabled",
               "outputs enabled", "zone at set point", "rail out of range", "over-temperature",
               "TX_EN from the FPGA", "warm-up in progress",
               "sensor fault", "heater fault", "THERM_N low",            # [10]-[12]: INTERFACES.md 3.6
               "reserved (rev A: -3V3)", "a telemetry chip missing or failed",   # [13], [14]
               "+2V8_GNSS out of range while drawing current"]                  # [15], rev B
CONTROL_OUTPUT_EN = 1 << 0
CONTROL_HEATERS_ON = 1 << 1
CONTROL_ARM_FORCE = 1 << 12    # RC3: arm the heaters although a TMP117's limits could not be verified
CONTROL_CAL_SAVE = 1 << 15     # self-clearing: write the CAL block to flash (about 22 ms, SCL stretched)
CAL_HEAT_AUTO_ON = 0x0001
KEY_BOOTLOADER, KEY_WDT_TEST, KEY_IDENTIFY = 0xB007, 0x0D06, 0x1DE7
SETPOINT_MIN_C, SETPOINT_MAX_C = 25.0, 70.0
ATTEN_MAX = 127                # 31.75 dB
# HEAT_STATE (INTERFACES.md 3.6; the same bits on DroneChirp-ECP5): [9:8] the ready grade, [15:12] the stuck-loop trip
HS_BITS = ["armed", "autostart stored", "a loop at its floor or limit", "ready to map",
           "set point off the calibration's", "no calibration set point", "NOT ARMED (a TMP117's limits unverified)",
           "parked"]
READY_GRADES = ("not ready", "1e-3", "3e-4", "1e-4")

# The band select (INTERFACES.md 3.1 and 3.6): a 2-bit code a channel in BAND, A in [1:0], B in [3:2]. Rev B: rows A-D
# between two PE42540s; the pMCU mutes the channel, sets its switches' V1/V2 (each channel's own codes: gen/bank.py
# BAND_CODE), waits 100 us and unmutes it; the host only writes the register.
CHANNELS = ("A", "B")
BANDS = ("A", "B", "C", "D")                   # codes 0-3, the same on both channels (rows A-D; the pMCU maps each
                                               # channel's own switch levels: gen/bank.py, INTERFACES.md 3.6)
BAND_RANGE = {"A": "10-350 MHz", "B": "200-1100 MHz",
              "C": "900-1875 MHz, GNSS L1 stopped (1559-1610 MHz)",
              "D": "200-1875 MHz, GNSS L1 stopped (1559-1610 MHz)"}
BAND_DEFAULT = 0x000E                          # the pulls' state: channel A on row C, channel B on row D (rev B)
BAND_MASK = 0x000F


def band_name(name):
    """A band's canonical name from what a user typed: A, B, C or D (or "row a" ... "row d")."""
    key = str(name).strip().lower().replace("-", "").replace(" ", "").replace("row", "")
    for b in BANDS:
        if key == b.lower():
            return b
    raise ValueError("band must be one of %s, not %r" % (", ".join(BANDS), name))


def band_names(value):
    """BAND (or BAND_DRIVEN) value -> {"A": "A"|"B"|"C"|"D", "B": ...} (each channel's row)."""
    return dict((ch, BANDS[(value >> (2 * i)) & 3]) for i, ch in enumerate(CHANNELS))


def band_value(current, channels, band):
    """The BAND value with `channels` (an iterable of "A"/"B") set to `band` (a name), the others kept."""
    code = BANDS.index(band_name(band))
    v = current & BAND_MASK
    for ch in channels:
        shift = 2 * CHANNELS.index(ch.upper())
        v = (v & ~(3 << shift)) | (code << shift)
    return v


def sub_address(offset):
    """Two-byte sub-address of a pod register, high byte first."""
    a = POD_BASE + offset
    return bytes([(a >> 8) & 0xFF, a & 0xFF])


def le_bytes(value, n):
    return bytes([(value >> (8 * i)) & 0xFF for i in range(n)])


def le_value(data):
    return sum(b << (8 * i) for i, b in enumerate(bytearray(data)))


def s16(v):
    """A 16-bit register as signed."""
    return v - 0x10000 if v & 0x8000 else v


def na(v, scale=1.0):
    """A signed telemetry register: None for 0x8000 (no reading), else the value times scale."""
    return None if v == NA else s16(v) * scale


def bits_text(value, names):
    return ", ".join(n for i, n in enumerate(names) if (value >> i) & 1) or "none"


def ee_text(value):
    """TMP117_EEPROM, four bits a sensor: (text, True if the 85 C cut-off is in all four)."""
    codes = [(value >> (4 * k)) & 15 for k in range(4)]
    names = [EE_NAMES[c] if c < len(EE_NAMES) else "?" for c in codes]
    ok = all(c in (1, 2) for c in codes)
    return "0x%04x: %s -> %s" % (value, ", ".join("U%d %s" % (505 + k, n) for k, n in enumerate(names)),
                                 "the 85 C cut-off is in every sensor" if ok else "TREAT THE CUT-OFF AS NOT ARMED"), ok


def decode_sens(snap):
    """The sensors' block (sub-address 0x4200 + 0x00..0x5F, as Pod.snapshot_sens() reads it) as a dict."""
    def u16(off):
        return snap[off] | (snap[off + 1] << 8)

    def one(name, scale=1.0):
        return na(u16(SENS[name][0]), scale)
    return {"alarm": u16(SENS["SENS_ALARM"][0]), "faults": u16(SENS["SENS_FAULTS"][0]), "info": u16(SENS["SENS_INFO"][0]),
            "cycles": u16(SENS["SENS_CYCLES"][0]), "vtune_mv": one("VTUNE_MV"), "det_ref_dbm": one("DET_REF_CDBM", 0.01),
            "det_clk_dbm": one("DET_CLK_CDBM", 0.01), "tempx2_c": [one("TEMPX2_0", 0.01), one("TEMPX2_1", 0.01)],
            "env_t_c": one("ENV_T_C100", 0.01), "env_rh": one("ENV_RH_C100", 0.01), "imu_t_c": one("IMU_T_C100", 0.01),
            "vib_mg": one("VIB_RMS_MG")}


def format_sens(d):
    """Lines for a person: the sensors' block (bring-up steps 3.2, 4.1, 4.3, 4.4 and 8.6)."""
    def f(v, fmt):
        return "no reading" if v is None else fmt % v
    return ["SENS_FAULTS   : 0x%04x: %s" % (d["faults"], bits_text(d["faults"], SENS_FAULT_BITS)),
            "SENS_ALARM    : 0x%04x: %s" % (d["alarm"], bits_text(d["alarm"], SENS_ALARM_BITS)),
            "SENS_INFO     : 0x%04x: ADC %s, BME688 %s, %d slow cycles" % (
                d["info"], ("none", "TLA2528", "ADS7128", "?")[d["info"] & 3], "found" if d["info"] & 4 else "not found", d["cycles"]),
            "Vtune         : %s" % f(d["vtune_mv"], "%d mV (0.4-2.8 V)"),
            "DET_REF, CLK  : %s, %s" % (f(d["det_ref_dbm"], "%.2f dBm"), f(d["det_clk_dbm"], "%.2f dBm")),
            "more sensors  : U514 %s, U515 %s, U413 %s, U414 %s, vibration %s" % (
                f(d["tempx2_c"][0], "%.2f C"), f(d["tempx2_c"][1], "%.2f C"), f(d["env_t_c"], "%.2f C"),
                f(d["imu_t_c"], "%.2f C"), f(d["vib_mg"], "%d mg"))]


def decode(snap):
    """The pod's register block (sub-address 0x4000 + 0x00..0x7F, as Pod.snapshot() reads it) as a dict."""
    def u16(off):
        return snap[off] | (snap[off + 1] << 8)

    def u32(off):
        return u16(off) | (u16(off + 2) << 16)
    d = {"id": u32(0x00), "version": "%d.%d" % (snap[0x05], snap[0x04]), "status": u16(0x06),
         "control": u16(0x08), "ref_hz": u32(0x0A), "sysref_delay": u16(0x0E),
         "atten_db": [u16(0x10) * 0.25, u16(0x12) * 0.25], "setpoint_c": s16(u16(0x14)) / 100.0,
         "heater_max_mw": u16(0x16), "alert_latch": u16(0x1A), "reset_cause": u16(0x1C),
         "temps_c": [s16(u16(0x20 + 2 * k)) / 100.0 for k in range(4)],
         "heater_mw": [u16(0x28 + 2 * k) for k in range(4)],
         "heater_ma": [u16(0x4A + 2 * k) for k in range(3)] + [u16(0x5E)],
         "det_dbm": [s16(u16(0x30)) / 100.0, s16(u16(0x32)) / 100.0],
         "rail_mv": [u16(0x34 + 2 * k) for k in range(6)],
         "rail_ma": [na(u16(0x60 + 2 * k)) for k in range(5)],
         "gnss_mv": na(u16(0x6A)), "gnss_ma": na(u16(0x76)), "power_in_mw": None if u16(0x6C) == NA else u16(0x6C),
         "temps_x_c": [na(u16(0x6E + 2 * k), 0.01) for k in range(4)],
         "uptime_s": u32(0x40), "pps_count": u32(0x44), "lock_losses": u16(0x48),
         "faults": u16(0x50), "bad_writes": u16(0x52), "pll_state": u16(0x54), "band_driven": u16(0x5C),
         "heat_state": u16(0x7A), "tmp117_ee": u16(0x58)}
    d["bands"] = band_names(d["band_driven"])
    return d


def format_telemetry(d):
    """Lines for a person: every rail, current, temperature and status the pod reports."""
    st = d["status"]
    out = ["pod           : ID 0x%08x, firmware %s, up %d s, reset cause %d, %d bad writes"
           % (d["id"], d["version"], d["uptime_s"], d["reset_cause"], d["bad_writes"]),
           "pod STATUS    : 0x%04x: %s" % (st, bits_text(st, STATUS_BITS)),
           "pod FAULTS    : 0x%04x: %s" % (d["faults"], bits_text(d["faults"], FAULT_BITS)),
           "ALERT_LATCH   : 0x%04x: %s" % (d["alert_latch"], bits_text(d["alert_latch"], STATUS_BITS))]
    for k, name in enumerate(RAIL_NAMES):
        ma = d["rail_ma"][k] if k < 5 else None
        cur = "" if k >= 5 else ("   %5d mA" % ma if ma is not None else "   (no current reading)")
        out.append("rail %-9s: %5d mV%s" % (name, d["rail_mv"][k], cur))
    out.append("+2V8_GNSS     : %s" % ("%d mV, %d mA" % (d["gnss_mv"], d["gnss_ma"] if d["gnss_ma"] is not None else -1)
                                       if d["gnss_mv"] is not None else "no reading"))
    out.append("input power   : %s" % ("%d mW (5 V and 3.3 V inputs)" % d["power_in_mw"]
                                       if d["power_in_mw"] is not None else "no reading"))
    out.append("loop sensors  : %s  (set point %.2f C)" % (
        ", ".join("%s %.2f C" % (n, t) for n, t in zip(TEMP_NAMES, d["temps_c"])), d["setpoint_c"]))
    out.append("TMP1075s      : %s" % ", ".join("%s %s" % (n, "%.2f C" % t if t is not None else "no reading")
                                                for n, t in zip(TEMP_X_NAMES, d["temps_x_c"])))
    hs = d["heat_state"]
    stuck = [str(k + 1) for k in range(4) if hs >> (12 + k) & 1]
    out.append("heat state    : 0x%04x: %s; ready grade %s%s" % (
        hs, bits_text(hs & 0xFF, HS_BITS), READY_GRADES[hs >> 8 & 3],
        ("; STUCK-LOOP TRIP, group " + " ".join(stuck) + " (heaters off until a reset)") if stuck else ""))
    out.append("cut-off       : TMP117_EEPROM %s" % ee_text(d["tmp117_ee"])[0])
    out.append("heaters       : %s  (limit %d mW)" % (", ".join(
        "%d: %d mW %d mA" % (k + 1, d["heater_mw"][k], d["heater_ma"][k]) for k in range(4)), d["heater_max_mw"]))
    out.append("detectors     : A %.2f dBm, B %.2f dBm;  attenuators A %.2f dB, B %.2f dB" % (
        d["det_dbm"][0], d["det_dbm"][1], d["atten_db"][0], d["atten_db"][1]))
    out.append("PLL           : %s, plan %d, REF_HZ %d, %d lock losses, SYSREF_DELAY %d" % (
        PLL_STATES[d["pll_state"] & 7], d["pll_state"] >> 8, d["ref_hz"], d["lock_losses"], d["sysref_delay"]))
    out.append("bands         : A %s, B %s;  PPS edges %d" % (d["bands"]["A"], d["bands"]["B"], d["pps_count"]))
    return out


if ctypes is not None:
    class _Msg(ctypes.Structure):
        _fields_ = [("addr", ctypes.c_uint16), ("flags", ctypes.c_uint16),
                    ("len", ctypes.c_uint16), ("buf", ctypes.POINTER(ctypes.c_uint8))]

    class _RdWr(ctypes.Structure):
        _fields_ = [("msgs", ctypes.POINTER(_Msg)), ("nmsgs", ctypes.c_uint32)]


class Pod(object):
    def __init__(self, bus=1, addr=POD_ADDR, dev=None):
        self.path = dev or "/dev/i2c-%d" % bus
        self.addr = addr
        self.fd = os.open(self.path, os.O_RDWR)
        try:
            fcntl.ioctl(self.fd, I2C_SLAVE, addr)
        except IOError:
            # a kernel driver has claimed the address (SmartVIO's own does not stay bound)
            fcntl.ioctl(self.fd, I2C_SLAVE_FORCE, addr)
        self.repeated_start = ctypes is not None

    def close(self):
        os.close(self.fd)

    # ---- raw transfers
    def read_sub(self, sub, n):
        if n < 1 or n > MAX_XFER:
            raise ValueError("1 to %d bytes per transaction" % MAX_XFER)
        if self.repeated_start:
            wbuf = (ctypes.c_uint8 * 2)(*bytearray(sub))
            rbuf = (ctypes.c_uint8 * n)()
            msgs = (_Msg * 2)(_Msg(self.addr, 0, 2, wbuf), _Msg(self.addr, I2C_M_RD, n, rbuf))
            data = _RdWr(msgs, 2)
            fcntl.ioctl(self.fd, I2C_RDWR, data)
            return bytes(bytearray(rbuf))
        os.write(self.fd, sub)
        return os.read(self.fd, n)

    def write_sub(self, sub, payload):
        if len(payload) < 1 or len(payload) > MAX_XFER:
            raise ValueError("1 to %d bytes per transaction" % MAX_XFER)
        os.write(self.fd, bytes(sub) + bytes(payload))

    # ---- pod registers
    def read(self, name):
        off, n = REGS[name]
        return le_value(self.read_sub(sub_address(off), n))

    def write(self, name, value):
        off, n = REGS[name]
        self.write_sub(sub_address(off), le_bytes(value, n))

    def dna_firmware(self):
        """The DNA spec's firmware registers 0x0000-0x0005."""
        return bytearray(self.read_sub(bytes([0, 0]), 6))

    def check_id(self):
        got = self.read("ID")
        if got != POD_ID:
            raise IOError("pod at 0x%02x on %s: ID 0x%08x, expected 0x%08x (DCHR)"
                          % (self.addr, self.path, got, POD_ID))
        return got

    def status_text(self, st=None):
        if st is None:
            st = self.read("STATUS")
        return ", ".join(n for i, n in enumerate(STATUS_BITS) if (st >> i) & 1) or "none"

    def set_output_enable(self, on):
        c = self.read("CONTROL")
        c = (c | CONTROL_OUTPUT_EN) if on else (c & ~CONTROL_OUTPUT_EN)
        self.write("CONTROL", c)

    # ---- the parked state, the heaters, the set point (docs/BRINGUP.md; firmware/README.md)
    def park(self):
        """Transmit off (CONTROL[0]), heaters off (CONTROL[1]), both attenuators at 31.75 dB.  The FPGA's TX_EN (and
        S_RX_SEL, S_GNSS_EN) are the gateware's: dctx.py drives those.  Returns HEAT_STATE's parked bit (set only once
        TX_EN is low as well)."""
        c = self.read("CONTROL")
        self.write("CONTROL", c & ~(CONTROL_OUTPUT_EN | CONTROL_HEATERS_ON | CONTROL_CAL_SAVE))
        self.write("ATTEN_A", ATTEN_MAX)
        self.write("ATTEN_B", ATTEN_MAX)
        return bool(self.read("HEAT_STATE") & (1 << 7))

    def set_heaters(self, on):
        c = self.read("CONTROL") & ~CONTROL_CAL_SAVE
        self.write("CONTROL", (c | CONTROL_HEATERS_ON) if on else (c & ~CONTROL_HEATERS_ON))

    def set_setpoint(self, celsius):
        """The zone's set point: 25.00-70.00 C, taken by the pMCU only with the outputs off (CONTROL[0]); it restarts
        the warm-up.  The campaign's rule (docs/CAMPAIGN.md) picks the number, not this."""
        if not SETPOINT_MIN_C <= celsius <= SETPOINT_MAX_C:
            raise ValueError("the set point must be %.2f-%.2f C" % (SETPOINT_MIN_C, SETPOINT_MAX_C))
        if self.read("CONTROL") & CONTROL_OUTPUT_EN:
            raise IOError("the pod takes a new set point only with its outputs off (CONTROL[0]): park it first")
        want = int(round(celsius * 100))
        bad = self.read("BAD_WRITES")
        self.write("SETPOINT", want)
        got = self.read("SETPOINT")
        if got != want or self.read("BAD_WRITES") != bad:
            raise IOError("SETPOINT reads %d after writing %d" % (got, want))
        return got / 100.0

    def save_cal(self, settle=0.05):
        """CONTROL[15]: the CAL block to flash; then FAULTS[9] (CAL invalid at boot) must be clear."""
        c = self.read("CONTROL")
        self.write("CONTROL", c | CONTROL_CAL_SAVE)
        time.sleep(settle)
        if self.read("CONTROL") & CONTROL_CAL_SAVE:
            raise IOError("the CAL save did not complete")
        if self.read("FAULTS") & (1 << 9):
            raise IOError("FAULTS[9] still set after the CAL save")

    def set_autostart(self, on, setpoint_c=None):
        """The stored flag: the heaters start by themselves at every power-up (bring-up sets it once the board is
        proven), optionally with the set point stored for power-up (CAL_SETPOINT)."""
        self.write("CAL_HEAT_AUTO", CAL_HEAT_AUTO_ON if on else 0)
        if setpoint_c is not None:
            if not SETPOINT_MIN_C <= setpoint_c <= SETPOINT_MAX_C:
                raise ValueError("the set point must be %.2f-%.2f C" % (SETPOINT_MIN_C, SETPOINT_MAX_C))
            self.write("CAL_SETPOINT", int(round(setpoint_c * 100)))
        self.save_cal()
        return bool(self.read("HEAT_STATE") & (1 << 1)) == bool(on)

    def identify(self):
        """The pod's LEDs flash at 4 Hz for 10 s (which board is which)."""
        self.write("BOOT_KEY", KEY_IDENTIFY)

    def fire_watchdog(self):
        """Bring-up 3.9: the pMCU makes everything safe and stops kicking its watchdog; it resets 500 ms later and
        comes back with RESET_CAUSE 4."""
        self.write("BOOT_KEY", KEY_WDT_TEST)

    def snapshot(self):
        """Sub-address 0x4000 + 0x00..0x7F in four 32-byte reads: each starts at a multiple of 32, so no register
        is split, and the pMCU copies a read's first 32 bytes at its start, so none is torn."""
        data = bytearray()
        for off in range(0, 0x80, MAX_XFER):
            data += bytearray(self.read_sub(sub_address(off), MAX_XFER))
        return data

    def snapshot_sens(self):
        """The sensors' block, 0x4200 + 0x00..0x5F, in three aligned 32-byte reads."""
        data = bytearray()
        for off in range(0, SENS_SIZE, MAX_XFER):
            a = SENS_BASE + off
            data += bytearray(self.read_sub(bytes(bytearray([a >> 8, a & 0xFF])), MAX_XFER))
        return data

    def telemetry(self):
        return decode(self.snapshot())

    def sensors(self):
        return decode_sens(self.snapshot_sens())

    def set_atten(self, channels, db):
        """Channel "A", "B" or both ("AB") at `db` (0-31.75 dB in 0.25 dB steps); returns what the registers then read, in dB."""
        code = int(round(db * 4))
        if not 0 <= code <= ATTEN_MAX or abs(code / 4.0 - db) > 1e-9:
            raise ValueError("the attenuators take 0 to 31.75 dB in steps of 0.25 dB, not %r" % db)
        for ch in channels:
            self.write("ATTEN_" + ch, code)
        got = [self.read("ATTEN_" + ch) for ch in channels]
        if any(g != code for g in got):
            raise IOError("ATTEN reads %s after writing %d" % (got, code))
        return code / 4.0

    def band(self):
        """{"A": name, "B": name} as the BAND register asks for."""
        return band_names(self.read("BAND"))

    def band_driven(self):
        """The bands the switches' control lines now select (BAND_DRIVEN)."""
        return band_names(self.read("BAND_DRIVEN"))

    def set_band(self, channels, band, timeout=0.1):
        """Put `channels` ("A", "B" or both) on `band` (row A, B, C or D), leaving the other channel as it
        is. Waits until BAND_DRIVEN shows the lines moved (the main loop applies it, normally within 1 ms); returns
        the bands as driven. Raises IOError if the register or the lines do not follow."""
        want = band_value(self.read("BAND"), channels, band)
        self.write("BAND", want)
        got = self.read("BAND") & BAND_MASK
        if got != want:
            raise IOError("BAND reads 0x%04x after writing 0x%04x" % (got, want))
        t0 = time.time()
        while True:
            driven = self.read("BAND_DRIVEN") & BAND_MASK
            if driven == want:
                return band_names(driven)
            if time.time() - t0 > timeout:
                raise IOError("the pod took BAND = 0x%04x but BAND_DRIVEN still reads 0x%04x" % (want, driven))
            time.sleep(0.001)
