# Firmware changes for the telemetry additions (rev B round seven; docs/TELEMETRY.md items 2-7)

Made on 2026-11-25 by DroneChirp-ECP5's firmware agent, with the coordinator's leave to edit this tree. The
drivers are DroneChirp-ECP5's (`~/pcbs/DroneChirp-ECP5/firmware/CHANGES-ecp5.md` section 8): the same `src/sensors.c`
and `src/sensors.h`, with this board's map in its own `src/sensors_config.h`. The map is the pod agent's, from
docs/INTERFACES.md 3.6 (round seven).

## The parts

| Part | Address | Use |
|---|---|---|
| TI ADS7128 U412 (the TLA2528 until 2026-11-27; the driver takes either) | 0x10 | AIN0 VTUNE_MON, AIN1 DET_REF, AIN2 DET_CLK, AIN3/AIN4 spares on pads; AIN5-7 open, not read |
| TMP1075 U514, U515 | 0x50, 0x51 | the clock section, the 5 V entry |
| Bosch BME688 U413 | 0x76 | pressure, humidity, temperature; its gas heater off |
| ST LSM6DSO U414 | 0x6A | acceleration, rotation rate, the vibration RMS |

## What the firmware does with them

- **The schedule:**
  - every second, the slow cycle: the BME688 triggered (forced mode: T x2, P x4, H x1), the ADC's five channels, the
    two TMP1075s, then the BME688 read once its measurement is done;
  - every 20 ms, the IMU's acceleration for the vibration RMS;
  - once a second, its whole output block, and its configuration checked.
  - It all shares the sensors' bus through `sensbus.c` (owner `SB_SENSORS`), one operation at a time, with the
    TMP117s and `monitor.c`.
- **The slow ADC (ADS7128, or the TLA2528 it replaced):**
  - manual mode is its reset state, so nothing is configured and a reset changes nothing;
  - SYSTEM_STATUS bit 7 is the presence check, and its BOR is cleared;
  - register 20h tells the two apart (F0h on the ADS7128, 0 on the TLA2528);
  - a conversion is a CHANNEL_SEL write and a repeated-START read of 12 bits of +3V3 (the pMCU's measured VDDA).
- **The BME688:**
  - heat_off = 1 and run_gas = 0, written once; nothing else of the gas side is touched;
  - the calibration is read at identification;
  - the compensation is the data sheet's integer one, checked in the model against its floating-point one.
- **The LSM6DSO:**
  - 416 Hz, ±8 g, ±1000 dps, BDU;
  - its configuration is checked every second and rewritten after a reset.
  - **The vibration RMS** is the acceleration's RMS about its mean over the last second, per axis and together, from
    50 unsynchronised samples.

## The registers

A read-only block at **sub-addresses 0x4200-0x425F**, the same layout as DroneChirp-ECP5's (`src/sensors.h` has every
field). `szg_slave.c` serves it beside the pod's registers. 16 bits little-endian, 8000h (8000 0000h for the 32-bit
pressure) while a chip is missing or failed.

| Offset | Name | Meaning |
|---|---|---|
| 0x00 | SENS_ALARM | [0] Vtune outside 0.4-2.8 V, [1] DET_REF, [2] DET_CLK outside -30..+15 dBm (the ADL5904's specified range, until the levels are measured); held two readings either way |
| 0x02 | SENS_FAULTS | missing or failed: [0] the slow ADC, [1] the BME688, [2] the LSM6DSO, [8] U514, [9] U515 |
| 0x04 | SENS_INFO | [1:0] the ADC found (1 TLA2528, 2 ADS7128), [2] a BME688, [11:8] 2 (the extra TMP1075s) |
| 0x06 | IMU_SAMPLES | acceleration samples in the last vibration window (about 50) |
| 0x08 | SENS_CYCLES | slow cycles (1 s), wrapping |
| 0x10-0x1F | ADC_MV[0..7] | signed mV, AIN0-AIN7 (AIN5-7: 8000h) |
| 0x20 | VTUNE_MV | signed mV |
| 0x22, 0x24 | DET_REF_CDBM, DET_CLK_CDBM | signed 0.01 dBm at each detector: VRMS / slope + intercept |
| 0x28-0x37 | TEMPX2[0..7] | signed 0.01 C: [0] U514, [1] U515, [2-7] 8000h |
| 0x38, 0x3A | ENV_T_C100, ENV_RH_C100 | signed 0.01 C; 0.01 %RH |
| 0x3C | ENV_P_PA | 32 bits, Pa |
| 0x40-0x4B | ACC_MG[0..2], GYRO_DDPS[0..2] | signed mg; signed 0.1 dps |
| 0x4C | IMU_T_C100 | signed 0.01 C |
| 0x4E, 0x50-0x55 | VIB_RMS_MG, VIB_AXIS_MG[0..2] | mg |

Changes to the pod's own registers:

- **STATUS[13]** (`ST_SENS_ALARM`, reserved since rev A's -3V3 went) is set while SENS_ALARM is not 0, and the alert
  latch takes it (ALERT_LATCH[13]). DroneChirp-ECP5 has it at STATUS[2]: its [13] was taken by the USB heater limit.
- **ALERT_N** follows it unless **CONTROL[11]** (`CTL_ALERT_SENS`, new, default 1) is cleared. **CONTROL's default
  is now 0x0B06.**
- **STATUS[14]** and its latch bit also cover SENS_FAULTS.
- **CAL + 0x1A-0x21:** the two detectors' intercepts (int16, 0.01 dBm) and slopes (uV/dB), DET_REF's then DET_CLK's.
  They default to the ADL5904's 36.5 mV/dB and -35.2 dBm. An erased word (FFFFh) means the default, so a CAL block
  saved by older firmware still works.

docs/INTERFACES.md belongs to the pod's agent and is not edited here. Its 3.6 should take the table above, and the
STATUS[13] and CONTROL[11] lines.

## Tests

`test/sim_sensors.c` (the models), `test/test_sensors.c` (the tests) and `src/sensors.c` are the same files as
DroneChirp-ECP5's.

- `test/sim.h` adds `SIM_BOARD_UP()`, which raises the pod's VIO so that ALERT_N works in the shared tests.
- The `pod_reg16()` family now takes 16-bit offsets, to reach 0x4200.
- `test/sim.c` routes the new addresses and the general call to the models.

`make test` and `make check-gen` pass; the counts are in the firmware agent's report and in DroneChirp-ECP5's
CLAUDE_CODE_CHAT.md.

## The heater gains

- `make check-gen` failed before this change: `src/gen/heater_params.h` and `test/gen/thermal_model.h` were stale.
  `build/placement.json` had moved at 13:43 (round seven's placement), which shifts the model's gains in the fourth
  digit (Kp 578.6 to 578.5).
- `tools/heater_design.py` has been rerun. Its layout check, against `build/thermal_layout_revb.json`, still passes
  within 0.02 W.
- **Any later placement change will make them stale again, by design: rerun `make gen`.**

## Size

29.2 KB of flash, 1.6 KB of RAM.
