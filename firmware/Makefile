# DroneChirp-TXR pMCU firmware (STM32G071CBU6).
#
#   make            RC3's firmware.elf / .bin / .hex in build/, and the size (RC3, the board to order, is the default
#                   since 2026-12-09: config.h POD_RC3)
#   make test       the host tests (gcc on this PC), for RC3 and then RC2.1's unit tests
#   make emu        RC3's compiled program on an emulated STM32G071 (part of make test; emu/README.md)
#   make POD_RC=2   the firmware for RC2.1 (POD_RC3 0), in build_rc21/; unset or 3: RC3, in build/
#   make gen        regenerate src/gen/ and test/gen/ from the data-sheet transcriptions, the thermal model and
#                   the filter bank's table (gen/bank.py)
#   make check-gen  fail if the committed generated files are stale
#   make flash      program over SWD (ST-LINK + Tag-Connect TC2030) with openocd
#   make clean
#
# The ARM toolchain is named explicitly: the PATH may hold an older one (Xilinx's) first.

CROSS    ?= /usr/bin/arm-none-eabi-
CC        = $(CROSS)gcc
OBJCOPY   = $(CROSS)objcopy
SIZE      = $(CROSS)size
PYTHON   ?= python3
HOSTCC   ?= gcc
HOSTCXX  ?= g++

ifeq ($(POD_RC),2)
EXTRA_CFLAGS += -DPOD_RC3=0
BUILD    := build_rc21
else ifneq ($(filter-out 3,$(POD_RC)),)
$(error POD_RC=$(POD_RC): expected 2 or 3)
else
EXTRA_CFLAGS += -DPOD_RC3=1
BUILD    := build
endif
TARGET   := $(BUILD)/firmware

PORTABLE := src/app.c src/dna.c src/heater.c src/lmx2572.c src/pe43711.c src/regs.c src/rga.c src/szg_i2c_isr.c \
            src/szg_slave.c src/telemetry.c src/tmp117.c src/sensbus.c src/monitor.c src/sensors.c src/adc16.c
TGTSRC   := src/target/startup_stm32g071.c src/target/hw_stm32.c src/target/main.c
GEN      := src/gen/lmx2572_regs.h src/gen/dna_image.h src/gen/heater_params.h src/gen/heater_params_rc3.h

CFLAGS   := -mcpu=cortex-m0plus -mthumb -mfloat-abi=soft -Os -g3 -std=c11 -Wall -Wextra -Wshadow -Werror \
            -ffunction-sections -fdata-sections -fno-common \
            -DTARGET_STM32 -DSTM32G071xx $(EXTRA_CFLAGS) \
            -Isrc -Ivendor/cmsis-device-g0/Include -Ivendor/cmsis-core/Include
LDFLAGS  := -mcpu=cortex-m0plus -mthumb -T src/target/stm32g071cb.ld -nostartfiles -Wl,--gc-sections \
            -Wl,-Map=$(TARGET).map -Wl,--print-memory-usage --specs=nano.specs --specs=nosys.specs

OBJS     := $(patsubst src/%.c,$(BUILD)/obj/%.o,$(PORTABLE) $(TGTSRC))

.PHONY: all test emu gen check-gen flash clean
all: $(TARGET).elf $(TARGET).bin $(TARGET).hex
	@$(SIZE) $(TARGET).elf

$(BUILD)/obj/%.o: src/%.c $(GEN) $(wildcard src/*.h src/target/*.h) Makefile
	@mkdir -p $(dir $@)
	$(CC) $(CFLAGS) -c $< -o $@

$(TARGET).elf: $(OBJS) src/target/stm32g071cb.ld
	$(CC) $(LDFLAGS) $(OBJS) -o $@ -lgcc

$(TARGET).bin: $(TARGET).elf
	$(OBJCOPY) -O binary $< $@

$(TARGET).hex: $(TARGET).elf
	$(OBJCOPY) -O ihex $< $@

gen:
	$(PYTHON) tools/lmx2572_regs.py
	$(PYTHON) tools/make_dna.py
	DRONECHIRP_REV=rc21 $(PYTHON) tools/heater_design.py
	DRONECHIRP_REV=rc3 $(PYTHON) tools/heater_design.py
	$(PYTHON) tools/band_table.py

check-gen:
	$(PYTHON) tools/lmx2572_regs.py --check
	$(PYTHON) tools/make_dna.py --check
	DRONECHIRP_REV=rc21 $(PYTHON) tools/heater_design.py --check
	DRONECHIRP_REV=rc3 $(PYTHON) tools/heater_design.py --check
	$(PYTHON) tools/band_table.py --check

test:
	$(MAKE) -C test HOSTCC=$(HOSTCC) HOSTCXX=$(HOSTCXX) PYTHON=$(PYTHON)
	$(MAKE) -C test HOSTCC=$(HOSTCC) HOSTCXX=$(HOSTCXX) PYTHON=$(PYTHON) POD_RC=2 unit smartvio
	$(PYTHON) test/test_swd_regs.py
	$(PYTHON) test/test_pin_modes.py
	$(PYTHON) test/test_netlist.py
	$(MAKE) emu

# the compiled program on an emulated STM32G071, on the nets of KiCad's netlist (emu/README.md)
emu: all
	$(MAKE) -C emu PYTHON=$(PYTHON) HOSTCC=$(HOSTCC)

flash: $(TARGET).elf
	openocd -f interface/stlink.cfg -f target/stm32g0x.cfg -c "program $(TARGET).elf verify reset exit"

clean:
	rm -rf build build_rc21 build_rc3
	$(MAKE) -C test clean
