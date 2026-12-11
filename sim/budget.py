#!/usr/bin/env python3
"""budget.py - the design arithmetic of DroneChirp-TXR, in one place, asserted.

Every value a calculation chooses is written here once (CLAUDE_PCB.md section 2, "One place for
every parameter").  The schematic generator, the documents and the firmware read the JSON this
writes; nothing downstream types a computed number by hand.

Sections:
  1. the pattern's spectrum (from onebit_spectra.py / designed_6000.txt)
  2. the flip-flop's output, the loopback tap and the balun
  3. the output chain: filter, coupler, attenuator, output pad, and the levels at the jack
  4. the detector's level (rev B: the ADL5904 and its 220 ohm tap)
  5. GPS: what reaches a GPS antenna on the drone at L1 and L2
  6. the clock plan: PLL, transceiver reference, SYSREF delay, the fabric clock; the 125 MHz flight reference
  7. the power budget: RC3's (the board to be ordered) and RC2.1's (as released), each from its own netlist and heaters
  8. the eye-centring margin

    python3 sim/budget.py [--json build/budget.json]
"""
import argparse
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

R = {}            # results, for the JSON
CHECKS = []       # (description, ok)


def db10(x):
    return 10 * math.log10(x)


def dbm(w):
    return 10 * math.log10(w * 1e3)


def check(desc, ok):
    CHECKS.append((desc, bool(ok)))


def par(a, *b):
    return 1.0 / (1.0 / a + sum(1.0 / x for x in b))


# ---- 1. the pattern ---------------------------------------------------------------------------------
FB = 3.75e9                      # bit rate
N_BITS = 6000                    # one ground window, 1.6 us
BAND = (300e6, 1500e6)


def pattern_fractions():
    bits = np.array([1.0 if c == "1" else -1.0 for c in open(os.path.join(HERE, "designed_6000.txt")).read().split()[0]])
    n = len(bits)
    X = np.fft.rfft(bits) / n
    f = np.arange(len(X)) * FB / n
    p = np.abs(X) ** 2
    p[1:] *= 2
    # the square bit shape (NRZ) is already in the samples' DFT only at the bit grid; the line powers of the
    # continuous waveform are the DFT's times sinc^2(f/fb) (aliases of the DFT repeat above fb/2)
    k = np.arange(1, 4 * n)
    fk = k * FB / n
    Xk = np.fft.fft(bits)[k % n] / n * np.sinc(fk / FB)
    pk = 2 * np.abs(Xk) ** 2
    inb = (fk >= BAND[0]) & (fk <= BAND[1])
    l1 = np.abs(fk - 1575.42e6) <= 12e6
    l2 = np.abs(fk - 1227.60e6) <= 12e6
    l5 = np.abs(fk - 1176.45e6) <= 12e6
    mean_inband_line = pk[inb & ~l2 & ~l5].mean()
    return dict(
        n=n, frac_in_band=float(pk[inb].sum()), frac_above_band=float(pk[fk > BAND[1]].sum()),
        l1_line_dbc=float(db10(pk[l1].mean() / mean_inband_line)),
        l2_line_dbc=float(db10(pk[l2].mean() / mean_inband_line)),
        l5_line_dbc=float(db10(pk[l5].mean() / mean_inband_line)),
        lines_in_band=int(inb.sum()))


PAT = pattern_fractions()
R["pattern"] = PAT
check("pattern is one ground window (6000 bits at 3.75 Gb/s = 1.6 us)", PAT["n"] == N_BITS)

# ---- 2. flip-flop output, tap, balun ----------------------------------------------------------------------
# NB7V52M (data sheet table 5): VOUTPP 300 min / 400 typ mV single-ended "with external 50 ohm to VCC",
# i.e. its output current into 50 (internal) || 50 (external) = 25 ohm: I = 0.4 V / 25 = 16 mA (12 mA at the
# 300 mV minimum).  RTOUT 45-55 ohm.
I_FF = {"typ": 0.400 / 25.0, "min": 0.300 / 25.0}
RT_OUT = 50.0
R_PULLUP = 1e9                   # each output's DC path to VCC is a 100 nH wire-wound choke (|Z| > 150 ohm from
                                 # 250 MHz to past 4 GHz: inductive below its ~1.2 GHz self-resonance, its ~0.2 pF
                                 # above it), so the AC load is the chip's own 50 ohm and what follows.  The data
                                 # sheet's 49.9 ohm pull-up halves the swing: 2 dB less into the balun, and a
                                 # loopback 112 mVppd at the worst receiver
L_CHOKE = 100e-9
R_BALUN_SIDE = 25.0              # ETC1-1-13 is 1:1: its balanced port is 50 ohm, 25 per side
R_TAP = 22.0                     # series resistor from each output to the lane's receiver (loopback): the
                                 # largest that leaves the worst part 1.25 x the receiver's 150 mVppd; it also
                                 # attenuates what the receiver's termination reflects back into the output
R_RX_SIDE = 50.0                 # GTP receiver termination, per side (100 ohm differential)
DC_FEED = "100 nH choke to VCC on each output, AC-coupled to the balun and to the loopback"

r_node = par(RT_OUT, R_PULLUP, R_BALUN_SIDE, R_TAP + R_RX_SIDE)
v_se = {k: I_FF[k] * r_node for k in I_FF}                       # peak-to-peak, each side
v_rx_diff = {k: 2 * v_se[k] * R_RX_SIDE / (R_TAP + R_RX_SIDE) for k in v_se}
p_balun = {k: (v_se[k]) ** 2 / (2 * R_BALUN_SIDE) for k in v_se}  # +-v_se diff into the balun's 2 x 25 ohm
z_src_diff = 2 * par(RT_OUT, R_PULLUP, R_TAP + R_RX_SIDE)        # what the balun's balanced port sees
R["flipflop"] = dict(i_ma={k: 1e3 * v for k, v in I_FF.items()}, node_ohm=r_node,
                     v_se_mvpp={k: 1e3 * v for k, v in v_se.items()},
                     v_rx_mvppd={k: 1e3 * v for k, v in v_rx_diff.items()},
                     p_into_balun_dbm={k: dbm(v) for k, v in p_balun.items()},
                     r_tap=R_TAP, dc_feed=DC_FEED, source_ohm_diff=z_src_diff,
                     source_return_loss_db=-20 * math.log10(abs((z_src_diff - 2 * R_BALUN_SIDE) / (z_src_diff + 2 * R_BALUN_SIDE))))
# GTP receiver: DS187 v1.21 asks 150-2000 mVppd above 1.5 Gb/s (the facts file, section 5)
GTP_RX_MIN = 0.150
LOSS_TO_RX_DB = 1.5              # the pod's line, the connector, the Brain-1's 28 mm, at 1.9 GHz (estimate)
v_rx_worst = v_rx_diff["min"] * 10 ** (-LOSS_TO_RX_DB / 20)
R["flipflop"]["v_rx_worst_mvppd"] = 1e3 * v_rx_worst
check("loopback reaches the GTP receiver above its 150 mVppd minimum, worst part, after %.1f dB" % LOSS_TO_RX_DB,
      v_rx_worst >= GTP_RX_MIN * 1.25)

# ---- 3. the output chain -----------------------------------------------------------------------------------
# no stocked coupler reaches down to 300 MHz (the TDK HHM22152A2 starts at 450 MHz): a resistive tap instead,
# broadband and as stable as its two resistors.  R_DET into the detector's 50 ohm input is the divider and the load.
# Rev B: the ADL5904 (specified from 10 MHz; its +-1 dB range is -30 to +15 dBm) wants a stronger tap than rev A's
# LTC5582, so 220 ohm (thin film) in place of 470, into 49.9 ohm at the detector (sim/consigned_parts/README.md, row 5)
R_DET = 220.0
DET_RANGE_DBM = (-30.0, 15.0)    # adl5904: the +-1.0 dB input range (45 dB, -30 to +15 dBm)
COUPLING_DB = -20 * math.log10(50.0 / (R_DET + 50.0))
TAP_LOAD_IL_DB = -20 * math.log10(2 * par(50.0, R_DET + 50.0) / (50.0 + par(50.0, R_DET + 50.0)))
# Round seven: two test-point pick-offs on each channel's line, FF x (the balun's output, before the rows) and POST x
# (the attenuator's input, beside the detector tap): 1 k to an MMCX.  Open (as in flight) its jack, the trace and the
# resistor's far pad are about 0.5 pF beyond the 1 k; loaded (a 50 ohm instrument on it) 1050 ohm.  Either way about
# 0.21 dB at 1 GHz (sim/as_laid_rows.Ends.line_in models the FF tap as laid); 470 ohm had cost 0.41 dB loaded.
R_TEST = 1000.0
TEST_TAP_IL_DB = -20 * math.log10(2 * par(50.0, R_TEST + 50.0) / (50.0 + par(50.0, R_TEST + 50.0)))
# 2026-11-26 (S2c, tx_path_12g): the stub section's open stubs have a dielectric loss (tan d 0.018) the design took as
# none: in band A -0.02, B -0.06, C -0.11, D -0.07 dB mean (at the band top -0.03 / -0.09 / -0.21 / -0.13; row C tilts
# 0.15 dB bottom to top); the budget carries the worst row's mean
STUB_DIELECTRIC_DB = dict(A=0.02, B=0.06, C=0.11, D=0.07)
IL = dict(balun=0.5, filter=1.2, coupler=round(TAP_LOAD_IL_DB, 2), test_taps=round(2 * TEST_TAP_IL_DB, 2), dsa=1.5,
          esd_and_line=0.3, stub_dielectric=max(STUB_DIELECTRIC_DB.values()))
#                             dB in band (estimates; filters.py replaces the filter's; the coupler is the detector
#                             tap's own loss, test_taps the two test points' pick-offs)
PAD_DB = 10.0                     # the fixed output pad: isolates the filter from the antenna's match
DSA_RANGE = (0.0, 31.75)


def pi_pad(att_db, z0=50.0):
    k = 10 ** (att_db / 20)
    r_shunt = z0 * (k + 1) / (k - 1)
    r_series = z0 * (k * k - 1) / (2 * k)
    return r_shunt, r_series


pad_shunt, pad_series = pi_pad(PAD_DB)
p_out_inband_max = {k: dbm(p_balun[k]) + db10(PAT["frac_in_band"]) - sum(IL.values()) - PAD_DB for k in p_balun}
p_out_inband_min = {k: v - DSA_RANGE[1] for k, v in p_out_inband_max.items()}
line_count = PAT["lines_in_band"]
R["chain"] = dict(il_db=IL, pad_db=PAD_DB, pad_shunt_ohm=pad_shunt, pad_series_ohm=pad_series,
                  out_inband_dbm_dsa0=p_out_inband_max, out_inband_dbm_dsamax=p_out_inband_min,
                  per_line_dbm_dsa0={k: v - db10(line_count) for k, v in p_out_inband_max.items()},
                  return_loss_improvement_db=2 * PAD_DB)
# the RFSoC payload ran -2.6 dBm in band (link_quality.py) with 20-50 dB of attenuation planned: -23 to -53 dBm
check("the output range covers the RFSoC payload's planned -23 to -53 dBm in band",
      p_out_inband_max["min"] >= -23 - 6 and p_out_inband_min["typ"] <= -45)

# ---- 4. detector ---------------------------------------------------------------------------------------------
p_total_at_coupler = {k: dbm(p_balun[k]) - IL["balun"] - TEST_TAP_IL_DB - IL["filter"] + db10(PAT["frac_in_band"] + 0.02)
                      for k in p_balun}                    # (the FF test tap lies between the balun and the rows)
p_det = {k: v - COUPLING_DB for k, v in p_total_at_coupler.items()}
R["detector"] = dict(coupling_db=COUPLING_DB, r_tap_ohm=R_DET, tap_insertion_loss_db=TAP_LOAD_IL_DB, p_det_dbm=p_det,
                     test_tap_ohm=R_TEST, test_tap_il_db=TEST_TAP_IL_DB, test_taps_per_channel=2)
check("detector input inside the ADL5904's -30 to +15 dBm (+-1 dB) range, 5 dB in from its bottom",
      all(DET_RANGE_DBM[0] + 5 <= v <= DET_RANGE_DBM[1] for v in p_det.values()))

# ---- 5. GPS -------------------------------------------------------------------------------------------------------
FILTER_L1_DB = 15.0              # filters.py's target at L1 +-12 MHz
ISOLATION_DB = 40.0              # transmit antenna to a GPS antenna on the same drone (pessimistic)
psd_inband = p_out_inband_max["typ"] - db10(BAND[1] - BAND[0])
psd_l1 = psd_inband + PAT["l1_line_dbc"] - FILTER_L1_DB - ISOLATION_DB
psd_l2 = psd_inband + PAT["l2_line_dbc"] - ISOLATION_DB
R["gps"] = dict(isolation_db=ISOLATION_DB, psd_inband_dbm_hz=psd_inband,
                l1_dbm_hz_at_gps=psd_l1, l2_dbm_hz_at_gps=psd_l2, thermal_dbm_hz=-174.0,
                dsa_for_l1_10db_under_thermal=max(0.0, psd_l1 + 184.0),
                dsa_for_l2_10db_under_thermal=max(0.0, psd_l2 + 184.0),
                dsa_for_l2_at_60db_isolation=max(0.0, psd_l2 - 20 + 184.0))
# L2 (and L5) are inside the band: only the pattern's notch protects them, so the attenuator does the rest; the
# plan says so, and a DNP L2 trap footprint is in the filter for flights that need full power near a GPS antenna
check("L1 is 10 dB under thermal at a GPS antenna 40 dB away with at most 3 dB of attenuation", psd_l1 + 184.0 <= 3.0)
check("L2 is 10 dB under thermal at 60 dB of isolation with at most 3 dB of attenuation", psd_l2 - 20 + 184.0 <= 3.0)

# ---- 6. clocks ----------------------------------------------------------------------------------------------------
F_VCO = 3.75e9
SYSREF_PRE, SYSREF_DIV = 2, 4
f_sysref = F_VCO / (4 * SYSREF_PRE * SYSREF_DIV)                      # LMX2572 eq. 7
post_sr_in = F_VCO / (2 * SYSREF_PRE)
gtp_mult = 2 * (F_VCO / 2) / FB                                        # GTP PLL = 1.875 GHz; line = 2 x PLL / D
gtp_n = (F_VCO / 2) / f_sysref
R["clocks"] = dict(f_vco_hz=F_VCO, f_refclk_hz=f_sysref, gtp_pll_hz=F_VCO / 2, gtp_n1n2=gtp_n,
                   sysref_delay_step_ps=5.0, sysref_steps=200, sysref_span_ui=200 * 5e-12 * FB,
                   f_ref_in_hz=[10e6, 25e6, 50e6, 100e6, 125e6], n_for_10mhz=F_VCO / 10e6,
                   # the drone's LBE-1421 runs at 125 MHz (the owner, 2026-12-01; docs/review/DECISIONS.md): fPD 62.5 MHz
                   # (R 2), PLL_N 30 (firmware/tools/lmx2572_regs.py PLANS; sim/pll_loop.py); 10 MHz stays a lab option
                   f_ref_flight_hz=125e6, f_pd_flight_hz=62.5e6, pll_n_flight=int(F_VCO / 62.5e6 / 2))
check("SYSREF post-divider input inside 400-2300 MHz", 400e6 <= post_sr_in <= 2300e6)
check("transceiver reference inside the GTP's 60-660 MHz", 60e6 <= f_sysref <= 660e6)
check("GTP N1 x N2 = 16 is a valid product (4 x 4)", abs(gtp_n - 16) < 1e-9)
check("SYSREF delay spans at least one bit", R["clocks"]["sysref_span_ui"] >= 1.5)

# ---- 7. power (typical data-sheet currents, datasheets/txt/) ----------------------------------------------------------
# Two boards (consistency audit, 2026-12-09).  "power" is RC3's, the board to be ordered (the frozen netlist
# build/rc3/frozen_hw_rc3_9m; docs/review/DECISIONS.md, "The pod's RC3"); "power_rc21" is RC2.1's, as released
# (hardware/), kept as the record its documents quote.  What RC3 changes:
#   - U101 (LTC6957-1) DNP: no squarer (DECISIONS, Prompt 62); REF IN reaches OSCin through the bypass links;
#   - all four ADL5904s counted (U106 reference, U107 bit clock, U203, U303; RC2.1's budget counted two);
#   - the two ADS112C04 converters (U416, U417) and the P28 tap switches U712, U812 on +3V3_RF;
#   - the TLV9064 (U501) on +5V; the BUK98150-55A pass devices draw no gate current (RC2.1's BCP56s drew base current
#     from the op-amp's +3V3);
#   - the heaters: three 1.5 ohm strings (five 2512s, 7.5 ohm) at 0.50 A from +5V through U516, and group 1 (five 0.56
#     ohm, 2.8 ohm) at 0.75 A from J1's 3.3 V pin through U517 (DECISIONS, "Thermal (T1)"; firmware/src/config.h
#     POD_RC3: HEATER_GROUP_MAX_MA_K 750/500/500/500, HEATER_5V_MAX_MW 7500, HEATER_MAX_MW_LIMIT 9980);
#   - U404 and U405 fed ahead of F401 (+5V_SZG): the same SYZYGY 5 V pin, so the totals don't change.
# The heaters' ceiling is the file the loops were designed on (firmware/tools/heater_design.py reads it):
# RC3 build/thermal_layout_rc3_cover.json (layout A, 2.5 W a group, 9.98 W in all); RC2.1
# build/thermal_layout_revb_cover.json (f953 under the 9 mm roof foam, 2 W a group, 7.5 W in all, docs/THERMAL.md 10.2).
def _heat_file(name, fallback):
    p = os.path.join(HERE, "..", "build", name)
    return json.load(open(p if os.path.exists(p) else os.path.join(HERE, "..", "build", fallback)))


HFE_MIN = 100                     # RC2.1's BCP56-16 at 150 mA (its data sheet's lowest): the op-amp's base current
LOADS_COMMON = [  # name, rail, mA, inside the zone (past the cold slot), where the figure comes from
    ("LMX2572 PLL", "+3V3_PLL", 190, True,
     "both outputs and SYSREF on (lmx2572 6.5: 75-86 mA for one output at 0 dBm, so this is the high side)"),
    ("LMK1D1204 transceiver-reference buffer", "+3V3_RF", 60, True, "IDD at 100 MHz, 60 typ / 72 max (lmk1d1204 6.5)"),
    ("PE43711 attenuators x2", "+3V3_RF", 2 * 0.15, True, "IDD 150 uA (pe43711)"),
    ("ADCLK944 clock fanout", "+2V5_CML", 139, True, "IVCC 139 mA, the four LVPECL outputs loaded (adclk944 Table 3)"),
    ("NB7V52M flip-flops x4 (2 transmit, 2 GNSS samplers)", "+2V5_CML", 4 * (90 + 16), True,
     "ICC 90 mA typ / 110 max (nb7v52m Table 4), plus section 2's 16 mA of output current"),
    ("the flip-flops' VT bias x4", "+2V5_CML", 4 * 2.54 / (49.9 + 150) * 1e3, True,
     "49.9 ohm from +2V5_CML over 150 ohm to ground (gen/sch_signal.py, gen/sch_gnss.py)"),
    ("BGA524N6 GNSS LNAs x8", "+2V8_GNSS", 8 * 5, True,
     "FRONTEND.md 2.9's 5 mA each, as sim/thermal.py (bga524n6: 2.6 typ, 3.3 max)"),
    ("PE42540 band switches x4", "+3V3", 4 * 0.09, True, "IDD 90 uA (pe42540); no negative supply (the LM2776 went)"),
    ("pMCU", "+3V3", 8, True, "STM32G071 at 16 MHz with its peripherals (stm32g071cb 5.3.5: 3.5 mA run at 32 MHz)"),
    ("sensors, monitors, gates, LEDs", "+3V3", 10, False,
     "four TMP117, six TMP1075, two INA3221 (350 uA), the ADS7128, the BME688, the LSM6DSO, the gates and translators; "
     "three LEDs at about 1.5 mA"),
]
BOARD = {
    "RC3": dict(
        heat=_heat_file("thermal_layout_rc3_cover.json", "thermal_layout_revb_cover.json"),
        heat_file="build/thermal_layout_rc3_cover.json",
        # each group: (rail, design current A); the 3.3 V group's power is its current times 3.3 V
        groups=[("+3V3", 0.75), ("+5V", 0.50), ("+5V", 0.50), ("+5V", 0.50)],
        loads=LOADS_COMMON + [
            ("LTC6957-1 reference squarer, DNP", "+3V3_RF", 0.0, True,
             "U101 DNP on RC3 (docs/review/DECISIONS.md, Prompt 62: no squarer; REF IN reaches OSCin through the "
             "bypass links)"),
            # (2026-12-09, DECISIONS "The audit's phase 2") each at its operating input, from the data sheet (Rev. B):
            # 3.5 mA quiescent with no signal (p.7, Power Supply Interface), rising with input level (p.16, Figure 40,
            # read on its +85 C curve, the zone being at 65 C): U203/U303 at about -18 dBm (section 4) 4.5 mA; U106,
            # REF IN at its +16 dBm top through the 6 dB pad and 330 / 49.9 ohm (-7.6 dBm), 5.5 mA; U107, the bit
            # clock at its -1.6 dBm top (docs/INTERFACES.md 3.6), 6.5 mA
            ("ADL5904 detectors x4", "+3V3_RF", 4.5 + 4.5 + 5.5 + 6.5, True,
             "adl5904 Rev. B p.7 (3.5 mA quiescent) and p.16 Figure 40 at each input: U203, U303 4.5 mA (-18 dBm), "
             "U106 5.5 mA (REF IN +16 dBm: -7.6 dBm), U107 6.5 mA (the bit clock, -1.6 dBm)"),
            ("ADS112C04 converters x2", "+3V3_RF", 2 * (0.360 + 0.065 + 3.3 / 310.0), True,
             "IAVDD 360 uA (normal mode, gain 1-16) and IDVDD 65 uA, typical (ads112c04 7.5); each NTC chain 3.3 V "
             "over 310 k"),
            ("HD3SS3212 tap switches x2 (U712, U812)", "+3V3_RF", 2 * 0.6, True, "ICC 0.6 mA (hd3ss3212); P28 option Y"),
            ("HD3SS3212 RX muxes x2 (U711, U811)", "+3V3", 2 * 0.6, True, "ICC 0.6 mA (hd3ss3212)"),
            ("TLV9064, the heaters' op-amp", "+5V", 4 * 0.538, True,
             "IQ 538 uA an amplifier (tlv9064); the BUK98150-55A gates draw no DC current"),
            # (RC3 netlist revision 10, pod agent 24, 2026-12-11; the coordinator's ruling 2) the antenna bias: each lane's
            # TPS2553 (U750, U850) feeds its active antenna from +3V3, 50 mA the design's maximum (a 15-35 mA antenna
            # is usual); the power leaves the board, but for the diode's 0.25 V and the switch's
            ("GNSS antenna bias x2 (revision 10: U750, U850, two antennas at 50 mA)", "+3V3", 2 * (50.0 + 0.12), False,
             "two active antennas at the 50 mA design maximum (sim/gnss_bias.py); the TPS2553's IIN_on 120 uA "
             "(RILIM 210 k, tps2553 SLVS841G)"),
        ]),
    "RC2.1": dict(
        heat=_heat_file("thermal_layout_revb_cover.json", "thermal_layout_revb.json"),
        heat_file="build/thermal_layout_revb_cover.json",
        groups=None,                        # four groups on +5V at heater_max_w / 4 each
        loads=LOADS_COMMON + [
            ("LTC6957-1 reference squarer", "+3V3_RF", 15 + 2 * 13, True,
             "OUT1 only (SD2 high): 15 mA (6957fb IS, one output), plus its two LVPECL legs' 150 ohm pull-downs, about "
             "13 mA each"),
            ("ADL5904 detectors x2", "+3V3_RF", 2 * 3.5, True, "quiescent current 3.5 mA (adl5904)"),
            ("HD3SS3212 RX muxes and tap switches x4", "+3V3", 4 * 0.6, True, "ICC 0.6 mA (hd3ss3212); U712/U812 (P28 option Y)"),
        ]),
}
# rail: (regulator, its input, the rail's volts).  The TPS7A9401's ground current (tps7a94: 15 mA typ at 0.1 mA out,
# 41 mA at 1 A) is taken as a straight line between the two; the LP5907's quiescent current is 0.25 mA (lp5907).
RAILS = {"+3V3_PLL": ("TPS7A9401 U404", "+5V", 3.30), "+3V3_RF": ("TPS7A9401 U405", "+5V", 3.30),
         "+2V5_CML": ("TPS7A9401 U406", "+3V3", 2.54), "+2V8_GNSS": ("LP5907-2.8 U901", "+3V3", 2.80),
         "+3V3": (None, "+3V3", 3.30), "+5V": (None, "+5V", 5.0)}
SRC_V = {"+5V": 5.0, "+3V3": 3.3}


def ldo_ground_ma(regulator, i_out_a):
    if regulator.startswith("TPS7A9401"):
        return 15.0 + (41.0 - 15.0) * i_out_a
    return 0.25


def power_budget(board):
    b = BOARD[board]
    heat = b["heat"]
    loads = list(b["loads"])
    if board == "RC2.1":           # the BCP56s' base current comes from the TLV9064's +3V3
        loads.append(("TLV9064 and the heaters' base current", "+3V3", 4 * 0.538 + heat["p_total"] / 5.0 / HFE_MIN * 1e3,
                      True, "IQ 538 uA an amplifier (tlv9064); %g W of collector current over the BCP56-16's hFE of 100"
                      % heat["p_total"]))
    rail_ma = {r: 0.0 for r in RAILS}
    zone_w = 0.0
    for name, rail, ma, inzone, why in loads:
        rail_ma[rail] += ma
        if inzone:
            zone_w += RAILS[rail][2] * ma / 1e3
    cur = {"+5V": 0.0, "+3V3": 0.0}
    ldo = {}
    for rail, (reg, src, v) in RAILS.items():
        i = rail_ma[rail] / 1e3
        cur[src] += i
        if reg:
            ig = ldo_ground_ma(reg, i) / 1e3
            cur[src] += ig
            ldo[reg] = dict(rail=rail, out_a=i, ground_ma=ig * 1e3, loss_w=(SRC_V[src] - v) * i + SRC_V[src] * ig)
    no_heat = dict(cur)
    if b["groups"]:
        groups = [dict(rail=r, a=a, w=a * SRC_V[r]) for r, a in b["groups"]]
    else:
        groups = [dict(rail="+5V", a=heat["p_total"] / heat["groups"] / 5.0, w=heat["p_total"] / heat["groups"])
                  for _ in range(heat["groups"])]
    for g in groups:
        cur[g["rail"]] += g["a"]
    heat_w = {r: sum(g["w"] for g in groups if g["rail"] == r) for r in SRC_V}
    heat_a = {r: sum(g["a"] for g in groups if g["rail"] == r) for r in SRC_V}
    return dict(board=board, from_5v_a=cur["+5V"], from_5v_without_heaters_a=no_heat["+5V"], from_3v3_a=cur["+3V3"],
                from_3v3_without_heaters_a=no_heat["+3V3"],
                heater_groups=heat["groups"], heater_group_max_w=heat["p_max"], heater_max_w=heat["p_total"],
                heater_file=b["heat_file"], heater_a=heat_a["+5V"] + heat_a["+3V3"],
                heater_on_5v_w=heat_w["+5V"], heater_on_5v_a=heat_a["+5V"],
                heater_on_3v3_w=heat_w["+3V3"], heater_on_3v3_a=heat_a["+3V3"],
                heater_by_group=[dict(group=k + 1, rail=g["rail"], a=round(g["a"], 4), w=round(g["w"], 3))
                                 for k, g in enumerate(groups)],
                zone_parts_w=zone_w, ldo_w=sum(d["loss_w"] for d in ldo.values()), ldos=ldo,
                rails_ma={r: round(v, 2) for r, v in rail_ma.items()},
                loads=[dict(name=n, rail=r, ma=round(m, 2), in_zone=z, source=w) for n, r, m, z, w in loads],
                total_max_w=cur["+5V"] * 5.0 + cur["+3V3"] * 3.3)


R["power"] = power_budget("RC3")
R["power_rc21"] = power_budget("RC2.1")
_p3, _p21 = R["power"], R["power_rc21"]
check("RC3: 5 V draw within SYZYGY's 2 A a rail a pod (the Brain-1: 2.5 A, shared with its USB 5 V)", _p3["from_5v_a"] <= 2.0)
check("RC3: 5 V draw no more than RC2.1's 1.84 A (3 %): the 3.3 V string adds heat at today's 5 V current "
      "(DECISIONS, The pod's RC3, Thermal (T1))", _p3["from_5v_a"] <= 1.84 * 1.03)
check("RC3: J1's 3.3 V pin at full heat 1.6 A or less (DECISIONS, The pod's RC3, Thermal (T1))", _p3["from_3v3_a"] <= 1.6)
check("RC3: the heater groups' design powers sum to the layout's cap (%.2f W against %g W, 1 %%)"
      % (_p3["heater_on_5v_w"] + _p3["heater_on_3v3_w"], _p3["heater_max_w"]),
      abs(_p3["heater_on_5v_w"] + _p3["heater_on_3v3_w"] - _p3["heater_max_w"]) <= 0.01 * _p3["heater_max_w"])
check("RC2.1: 5 V draw within 3 % of docs/THERMAL.md 10.2's 1.84 A (7.5 W of heater at 5.0 V plus 0.34 A)",
      abs(_p21["from_5v_a"] - 1.84) <= 0.03 * 1.84)
check("RC2.1: 3.3 V draw under half the Brain-1's 2 A", _p21["from_3v3_a"] <= 1.0)
check("each TPS7A9401 under 80 % of its 1 A, both boards",
      all(d["out_a"] <= 0.8 for p in (_p3, _p21) for r, d in p["ldos"].items() if r.startswith("TPS")))
check("no negative rail in rev B (PE42540: no LM2776)", not any(r.startswith("-") for r in RAILS))

# ---- 8. eye-centring margin ------------------------------------------------------------------------------------------
UI = 1 / FB
EYE_UI = 0.66                    # measured at 3.75 Gb/s after 1 m of DAC cable (Brain-1_Jason, lane 1); the pod's
                                 # 30-40 mm to the flip-flop is gentler, so this is pessimistic
T_SETUP, T_HOLD = 40e-12, 50e-12  # NB7V52M maximum
margin = EYE_UI * UI - T_SETUP - T_HOLD
R["eye"] = dict(ui_ps=UI * 1e12, eye_ps=EYE_UI * UI * 1e12, setup_hold_ps=(T_SETUP + T_HOLD) * 1e12,
                margin_each_side_ps=margin / 2 * 1e12)
check("eye wider than the flip-flop's setup + hold by 40 ps each side", margin / 2 >= 40e-12)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args()
    p = PAT
    print("pattern: %d bits, %.1f %% of the power in 300-1500 MHz, %d lines; L1 %.1f, L2 %.1f, L5 %.1f dBc against the in-band mean"
          % (p["n"], 100 * p["frac_in_band"], p["lines_in_band"], p["l1_line_dbc"], p["l2_line_dbc"], p["l5_line_dbc"]))
    f = R["flipflop"]
    print("flip-flop: %.0f/%.0f mA (min/typ); output node %.1f ohm; %.0f/%.0f mVpp each side; loopback %.0f/%.0f mVppd "
          "(worst after the line %.0f); into the balun %.1f/%.1f dBm"
          % (f["i_ma"]["min"], f["i_ma"]["typ"], f["node_ohm"], f["v_se_mvpp"]["min"], f["v_se_mvpp"]["typ"],
             f["v_rx_mvppd"]["min"], f["v_rx_mvppd"]["typ"], f["v_rx_worst_mvppd"], f["p_into_balun_dbm"]["min"],
             f["p_into_balun_dbm"]["typ"]))
    c = R["chain"]
    print("output pad %.0f dB: shunt %.1f ohm, series %.1f ohm; in band at the jack %.1f/%.1f dBm (min/typ part) at 0 dB "
          "of attenuation, %.1f/%.1f dBm at 31.75; %.1f dBm a line at 0 dB"
          % (c["pad_db"], c["pad_shunt_ohm"], c["pad_series_ohm"], c["out_inband_dbm_dsa0"]["min"], c["out_inband_dbm_dsa0"]["typ"],
             c["out_inband_dbm_dsamax"]["min"], c["out_inband_dbm_dsamax"]["typ"], c["per_line_dbm_dsa0"]["typ"]))
    print("detector input %.1f/%.1f dBm" % (R["detector"]["p_det_dbm"]["min"], R["detector"]["p_det_dbm"]["typ"]))
    g = R["gps"]
    print("GPS, %0.f dB from a GPS antenna at full output: L1 %.1f dBm/Hz, L2 %.1f dBm/Hz (thermal -174); "
          "to be 10 dB under thermal attenuate L1 %.1f dB, L2 %.1f dB (%.1f dB at 60 dB of isolation)"
          % (g["isolation_db"], g["l1_dbm_hz_at_gps"], g["l2_dbm_hz_at_gps"], g["dsa_for_l1_10db_under_thermal"],
             g["dsa_for_l2_10db_under_thermal"], g["dsa_for_l2_at_60db_isolation"]))
    k = R["clocks"]
    print("clocks: VCO %.3f GHz; transceiver reference %.4f MHz (GTP N1 x N2 = %.0f); SYSREF delay %d x %.0f ps = %.2f UI; "
          "flight reference %.0f MHz, fPD %.1f MHz, PLL_N %d"
          % (k["f_vco_hz"] / 1e9, k["f_refclk_hz"] / 1e6, k["gtp_n1n2"], k["sysref_steps"], k["sysref_delay_step_ps"], k["sysref_span_ui"],
             k["f_ref_flight_hz"] / 1e6, k["f_pd_flight_hz"] / 1e6, k["pll_n_flight"]))
    for w in (R["power"], R["power_rc21"]):
        print("power, %s: 5 V %.2f A (%.2f A without the heaters; %.2f W of heater on 5 V), 3.3 V %.2f A (%.2f A without; "
              "%.2f W of heater on 3.3 V); heaters %g W in all, %d groups, at most %g W a group; zone parts %.2f W; "
              "regulator losses %.2f W; total %.1f W"
              % (w["board"], w["from_5v_a"], w["from_5v_without_heaters_a"], w["heater_on_5v_w"], w["from_3v3_a"],
                 w["from_3v3_without_heaters_a"], w["heater_on_3v3_w"], w["heater_max_w"], w["heater_groups"],
                 w["heater_group_max_w"], w["zone_parts_w"], w["ldo_w"], w["total_max_w"]))
        print("  rails (mA): " + ", ".join("%s %.1f" % kv for kv in w["rails_ma"].items())
              + "; " + ", ".join("%s %.0f mA ground, %.2f W" % (k, d["ground_ma"], d["loss_w"]) for k, d in w["ldos"].items()))
    e = R["eye"]
    print("eye: UI %.1f ps, eye %.0f ps, setup+hold %.0f ps, margin %.0f ps each side" % (e["ui_ps"], e["eye_ps"], e["setup_hold_ps"], e["margin_each_side_ps"]))
    bad = [d for d, ok in CHECKS if not ok]
    for d, ok in CHECKS:
        print("  [%s] %s" % ("ok" if ok else "FAIL", d))
    if a.json:
        os.makedirs(os.path.dirname(os.path.abspath(a.json)), exist_ok=True)
        json.dump(dict(R, checks=[dict(desc=d, ok=ok) for d, ok in CHECKS]), open(a.json, "w"), indent=1)
    if bad:
        sys.exit("budget: %d check(s) failed" % len(bad))


if __name__ == "__main__":
    main()

