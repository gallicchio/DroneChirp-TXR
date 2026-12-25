#!/usr/bin/env python3
"""faults.py EMU - faults planted in the hardware layer, one at a time, each to be caught by the emulated chip.

    make -C emu faults            (about two seconds each)

Every fault is one edit of a copy of src/ in build/emu/faults/, compiled with the program's own Makefile and run through
the group "hw".  The host tests of ../test cannot see any of them: they do not compile src/target/.  Caught: the emulator
fails, or reports a fault of the hardware layer.  2026-12-24."""
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FW = os.path.dirname(HERE)
D = os.path.join(FW, "build", "emu", "faults")
EMU = os.path.abspath(sys.argv[1])
HW = "src/target/hw_stm32.c"
FAULTS = [
    # (name, file, old, new)
    ("SPI SCK's pin at its reset speed", HW, "pin_speed(GPIOD, 1, 1);", ""),
    ("SPI MOSI's pin at its reset speed", HW, "pin_speed(GPIOB, 15, 1);", ""),
    ("the SPI in mode 1", HW, "SPI_CR1_MSTR | SPI_CR1_SSM", "SPI_CR1_MSTR | SPI_CR1_CPHA | SPI_CR1_SSM"),
    ("SCK on another alternate function", HW, "pin_af(GPIOD, 1, 1);", "pin_af(GPIOD, 1, 2);"),
    ("the end of the last byte is not awaited", HW, "(SPI_SR_FTLVL | SPI_SR_BSY)", "0u"),
    ("SPI2's clock is off", HW, "RCC->APBENR1 |= RCC_APBENR1_SPI2EN;", ""),
    ("the sensor bus set up before SysTick", HW, "    SysTick_Config(16000u);  ", "    i2c2_init(); SysTick_Config(16000u);  "),
    ("a held sensor bus is not freed", HW, "    i2c_clear(&bus_lines);", "    (void)&bus_lines;"),
    ("I2C2 on AF 4", HW, "pin_af(GPIOB, 13, 6);", "pin_af(GPIOB, 13, 4);"),
    ("the sensor bus's pins push-pull", HW, "pin_od(GPIOB, 13); pin_od(GPIOB, 14);", ""),
    ("the read phase without its repeated START", HW, "I2C_CR2_AUTOEND | I2C_CR2_START;\n        } else if", "I2C_CR2_AUTOEND;\n        } else if"),
    ("the ADC scans IN6 instead of IN5", HW, "CHSELR = 0x27BFu", "CHSELR = 0x27DFu"),
    ("the ADC scans IN12 instead of the reference", HW, "CHSELR = 0x27BFu", "CHSELR = 0x17BFu"),
    ("VREFINT is not switched on", HW, "ADC1_COMMON->CCR |= ADC_CCR_VREFEN;", ""),
    ("no wait for the ADC's regulator", HW, "for (volatile int i = 0; i < 400; i++) { }", ""),
    ("the ADC's DMA request is not renewed", HW, "ADC1->CFGR1 &= ~ADC_CFGR1_DMAEN;", ""),
    ("the DMA multiplexer on another request", HW, "#define DMAMUX_REQ_ADC 5u", "#define DMAMUX_REQ_ADC 6u"),
    ("the oversampler's ratio is 8", HW, "(3u << ADC_CFGR2_OVSR_Pos)", "(2u << ADC_CFGR2_OVSR_Pos)"),
    ("the PPS capture on the falling edge", HW, "TIM2->CCER = TIM_CCER_CC1E;", "TIM2->CCER = TIM_CCER_CC1E | TIM_CCER_CC1P;"),
    ("the PPS interrupt is not enabled", HW, "NVIC_EnableIRQ(TIM2_IRQn);", ""),
    ("TIM1's main output is off", HW, "TIM1->BDTR = TIM_BDTR_MOE;", ""),
    ("the heaters' third PWM on another function", HW, "pin_af(GPIOA, 10, 2);", "pin_af(GPIOA, 10, 1);"),
    ("the watchdog at a quarter of its time", HW, "IWDG->PR = 3;", "IWDG->PR = 1;"),
    ("the watchdog is not started", HW, "    watchdog_start();\n}", "    (void)watchdog_start;\n}"),
    ("I2C1's own address one bit off", HW, "I2C_OAR1_OA1EN | ((uint32_t)addr7 << 1)", "I2C_OAR1_OA1EN | (uint32_t)addr7"),
    ("I2C1's STOP interrupt is off", HW, "I2C_CR1_STOPIE | I2C_CR1_NACKIE", "I2C_CR1_NACKIE"),
    ("I2C1's interrupt is not enabled", HW, "NVIC_EnableIRQ(I2C1_IRQn);", ""),
    ("REFBUF_SEL released with its input buffer on", HW, "pin_mode(pin_refbuf.port, pin_refbuf.pin, MODE_AN);", "pin_mode(pin_refbuf.port, pin_refbuf.pin, MODE_IN);"),
    ("ALERT_N push-pull", HW, "        if (i == PIN_ALERT_N)\n            pin_od(p->port, p->pin);\n", ""),
    ("the two channels' FF_EN exchanged with PLL_CE", HW, "[PIN_FF_EN_A] = { GPIOF, 0 },  [PIN_FF_EN_B] = { GPIOF, 1 },  [PIN_PLL_CE] = { GPIOB, 4 }", "[PIN_FF_EN_A] = { GPIOB, 4 },  [PIN_FF_EN_B] = { GPIOF, 1 },  [PIN_PLL_CE] = { GPIOF, 0 }"),
    ("port F's clock is off", HW, "                   RCC_IOPENR_GPIOFEN;", "                   0u;"),
    ("the flash's keys in the wrong order", HW, "FLASH->KEYR = 0x45670123u;\n    FLASH->KEYR = 0xCDEF89ABu;", "FLASH->KEYR = 0xCDEF89ABu;\n    FLASH->KEYR = 0x45670123u;"),
    ("the calibration written without an erase", HW, "FLASH->CR |= FLASH_CR_STRT;", ""),
    ("the calibration's page is 62", HW, "#define CAL_PAGE 63u", "#define CAL_PAGE 62u"),
    ("PROGEMPTY is left as the ROM left it", HW, "        FLASH->ACR &= ~FLASH_ACR_PROGEMPTY;", "        (void)FLASH->ACR;"),
    ("the reset cause is not cleared", HW, "RCC->CSR |= RCC_CSR_RMVF;", ""),
    ("the bootloader's key is wrong", "src/target/startup_stm32g071.c", "#define BOOT_REQUEST_MAGIC 0xB0071D7Au", "#define BOOT_REQUEST_MAGIC 0xB0071D7Bu"),
    ("the variables are not cleared", "src/target/startup_stm32g071.c", "for (dst = &_sbss; dst < &_ebss; )", "for (dst = &_ebss; dst < &_ebss; )"),
    ("TIM2's vector is one off", "src/target/startup_stm32g071.c", "Default_Handler, Default_Handler, Default_Handler, TIM2_IRQHandler,", "Default_Handler, Default_Handler, TIM2_IRQHandler, Default_Handler,"),
    ("the stack above the RAM", "src/target/stm32g071cb.ld", "_estack = ORIGIN(RAM) + LENGTH(RAM);", "_estack = ORIGIN(RAM) + LENGTH(RAM) + 1K;"),
    ("TXDR is not flushed before a transfer", HW, "I2C2->ISR = I2C_ISR_TXE; ", ""),
]


def run(name, path=None, old=None, new=None):
    shutil.rmtree(D, ignore_errors=True)
    os.makedirs(D)
    for x in ("src", "vendor"):
        shutil.copytree(os.path.join(FW, x), os.path.join(D, x))
    shutil.copy(os.path.join(FW, "Makefile"), D)
    if path:
        p = os.path.join(D, path)
        s = open(p, encoding="utf-8").read()
        if s.count(old) != 1:
            return "NOT PLANTED (%d places)" % s.count(old), ""
        open(p, "w", encoding="utf-8").write(s.replace(old, new))
    env = dict(os.environ, EXTRA_CFLAGS="-Wno-error")
    b = subprocess.run(["make", "-j4", "build/firmware.elf"], cwd=D, env=env, capture_output=True, text=True)
    if b.returncode:
        return "DOES NOT BUILD: " + b.stderr[-200:], ""
    try:
        r = subprocess.run([EMU, "build/firmware.elf", "hw"], cwd=D, capture_output=True, text=True, timeout=240)
    except subprocess.TimeoutExpired:
        return "caught", "never ends"
    said = [x.strip() for x in (r.stderr + r.stdout).splitlines() if "FAIL " in x or "emu:" in x]
    return ("caught" if r.returncode else "MISSED"), (said[0][:110] if said else "")


only = sys.argv[2:]
v, w = run("control")
print("control: %s" % ("clean" if v == "MISSED" else "NOT CLEAN: " + w), flush=True)
bad = v != "MISSED"
n = 0
for f in FAULTS:
    if only and not any(o in f[0] for o in only):
        continue
    n += 1
    v, w = run(*f)
    bad |= v != "caught"
    print("  %-52s %s  %s" % (f[0], v, re.sub(r"\(pc.*", "", w)), flush=True)
shutil.rmtree(D, ignore_errors=True)
print("%d faults planted; %s" % (n, "NOT all caught" if bad else "every one caught"))
sys.exit(bad)
