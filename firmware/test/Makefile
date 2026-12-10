# Host tests for the pMCU firmware.  `make` (or `make -C test` from firmware/) builds and runs all of them:
#   unit_tests     the firmware's portable sources + sim.c / i2c_slave_model.c (fake hardware with chip models)
#   lmx2572 words  test_lmx2572_words.py decodes the generated register words back into fields
#   smartvio       Opal Kelly's smartvio-brain.cpp (unmodified) against the simulated pod on a simulated bus
#   bands          test/gen/band_table.h still matches gen/bank.py
HOSTCC   ?= gcc
HOSTCXX  ?= g++
PYTHON   ?= python3
# The board the tests are built for (../src/config.h POD_RC3): unset or 3, RC3 (the default since 2026-12-09), in
# build/; POD_RC=2, RC2.1, in build_rc21/
ifeq ($(POD_RC),2)
B        := build_rc21
RCDEF    := -DPOD_RC3=0
else ifneq ($(filter-out 3,$(POD_RC)),)
$(error POD_RC=$(POD_RC): expected 2 or 3)
else
B        := build
RCDEF    := -DPOD_RC3=1
endif
FWSRC    := ../src/app.c ../src/dna.c ../src/heater.c ../src/lmx2572.c ../src/pe43711.c ../src/regs.c ../src/rga.c \
            ../src/szg_i2c_isr.c ../src/szg_slave.c ../src/telemetry.c ../src/tmp117.c \
            ../src/sensbus.c ../src/monitor.c ../src/sensors.c ../src/adc16.c
SIMSRC   := sim.c sim_sensors.c sim_adc16.c i2c_slave_model.c
TESTSRC  := test_main.c test_dna.c test_regs.c test_lmx2572.c test_pe43711.c test_tmp117.c test_app.c test_band.c test_monitor.c \
            test_sensors.c test_heater.c test_boot.c test_adc16.c
CFLAGS   := -std=c11 -O2 -g -Wall -Wextra -Wshadow -Werror -Wno-unused-function -I. -I../src -DHOST_TEST \
            -fsanitize=address,undefined -fno-omit-frame-pointer $(RCDEF)
BT       := vendor/brain-tools
SVFLAGS  := -O0 -g -U_FORTIFY_SOURCE -D_FORTIFY_SOURCE=0 -I$(BT)/include -I. -I../src -DHOST_TEST $(RCDEF)
WRAP     := -Wl,--wrap=open,--wrap=ioctl,--wrap=read,--wrap=write,--wrap=close

.PHONY: all run bands unit words smartvio clean
all: run

run: bands unit words smartvio
	@echo "all host tests passed"

# gen/bank.py (the schematic's filter-bank table) against test/gen/band_table.h, which sim.c's switch model uses
bands:
	$(PYTHON) ../tools/band_table.py --check

unit: $(B)/unit_tests
	./$(B)/unit_tests

words:
	$(PYTHON) test_lmx2572_words.py

smartvio: $(B)/smartvio_sim
	$(PYTHON) run_smartvio.py $(B)/smartvio_sim $(if $(filter 2,$(POD_RC)),0,1)

$(B)/unit_tests: $(FWSRC) $(SIMSRC) $(TESTSRC) $(wildcard *.h ../src/*.h ../src/gen/*.h gen/*.h)
	@mkdir -p $(B)
	$(HOSTCC) $(CFLAGS) $(FWSRC) $(SIMSRC) $(TESTSRC) -o $@ -lm

# smartvio-brain.cpp and the szg library from brain-tools (MIT), compiled as Opal Kelly wrote them, linked with a
# shim that turns open/ioctl/read/write on "/dev/i2c-sim" into transactions on the simulated bus
SVOBJ    := $(patsubst %.c,$(B)/sv/%.o,$(notdir $(FWSRC) $(SIMSRC) smartvio_shim.c))
$(B)/sv/%.o: ../src/%.c $(wildcard ../src/*.h ../src/gen/*.h)
	@mkdir -p $(B)/sv
	$(HOSTCC) $(SVFLAGS) -std=c11 -Wall -Wextra -c $< -o $@
$(B)/sv/%.o: %.c $(wildcard *.h ../src/*.h gen/*.h)
	@mkdir -p $(B)/sv
	$(HOSTCC) $(SVFLAGS) -std=c11 -Wall -Wextra -c $< -o $@
$(B)/sv/syzygy.o: $(BT)/src/syzygy.c
	@mkdir -p $(B)/sv
	$(HOSTCC) $(SVFLAGS) -w -c $< -o $@
$(B)/sv/smartvio-brain.o: $(BT)/src/smartvio-brain.cpp
	@mkdir -p $(B)/sv
	$(HOSTCXX) $(SVFLAGS) -w -std=c++11 -c $< -o $@
$(B)/smartvio_sim: $(B)/sv/smartvio-brain.o $(B)/sv/syzygy.o $(SVOBJ)
	$(HOSTCXX) $^ $(WRAP) -o $@ -lm

clean:
	rm -rf build build_rc21 build_rc3 *.o
