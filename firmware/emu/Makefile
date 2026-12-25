# The compiled firmware on an emulated STM32G071, against the board models of ../test and the nets of KiCad's netlist.
#   make -C emu         build and run the groups below (from firmware/: make emu)
#   make -C emu faults  plant faults in src/target/hw_stm32.c (on a copy) and see each one caught
HOSTCC  ?= gcc
PYTHON  ?= python3
, := ,
B       := ../build/emu
ELF     ?= ../build/firmware.elf
# the groups of ../test that ask only for what the bus and the pins show, or call functions that the program has
# (all but heater, sensors and adc16, which take minutes to hours: make -C emu long)
# how many of the long jobs run at once
JOBS    ?= 4
GROUPS  ?= dna regs lmx2572 tmp117 app band monitor boot
T       := ../test
TESTS   := $(addprefix $(T)/test_,dna.c regs.c lmx2572.c tmp117.c app.c band.c monitor.c sensors.c adc16.c boot.c heater.c)
# one test of monitor drives the shared bus's owner by itself, on the PC as in ../test
TESTS   += $(B)/sensbus_pc.c
CFLAGS  := -std=c11 -O2 -g -Wall -Wextra -Wno-unused-function -include emu_t.h -I. -I../src -I$(T) -I$(B) -DHOST_TEST -DPOD_RC3=1
HDRS    := $(wildcard *.h ../src/*.h ../src/gen/*.h $(T)/*.h $(T)/gen/*.h)

# The program as it is flashed has none of the functions that only the tests call (--gc-sections).  FULL is the same
# objects linked with those kept; "hw" runs on the program itself, the groups of ../test on FULL.
FULL    := $(B)/firmware_tests.elf
KEEP    := app_view adc16_scans monitor_cycles monitor_ina_config_seen pll_program_count sensors_cycles sb_taken_count szg_slave_stats \
           tmp117_cycles tmp117_ee_found
OBJS     = $(wildcard ../build/obj/*.o ../build/obj/target/*.o)
CROSS   ?= /usr/bin/arm-none-eabi-

.PHONY: run long faults
run: $(B)/emu $(ELF) $(FULL)
	./$(B)/emu $(ELF) hw
	./$(B)/emu $(FULL) $(GROUPS)

long: $(B)/emu $(FULL)
	$(PYTHON) long.py $(B)/emu $(FULL) $(B)/long -j $(JOBS)

$(FULL): $(ELF) Makefile
	$(CROSS)gcc -mcpu=cortex-m0plus -mthumb -T ../src/target/stm32g071cb.ld -nostartfiles -Wl,--gc-sections \
	    $(addprefix -Wl$(,)-u$(,),$(KEEP)) --specs=nano.specs --specs=nosys.specs $(OBJS) -o $@ -lgcc

faults: $(B)/emu
	$(PYTHON) faults.py $(B)/emu

$(B)/emu_nets.h: nets.py $(T)/test_netlist.py ../../hardware/checks/netlist.net
	@mkdir -p $(B)
	$(PYTHON) nets.py $@
# sim.c with its clock handed over: the processor's cycles make the time, sim.c only follows
$(B)/sim_models.c: $(T)/sim.c Makefile
	@mkdir -p $(B)
	sed -e 's/^void sim_advance_us(uint32_t us)/void sim_models_advance_us(uint32_t us)/' \
	    -e 's/^void sim_run_ms(uint32_t ms)/void sim_host_run_ms(uint32_t ms)/' \
	    -e 's/next_scan_us = sim_us + 5000;/next_scan_us = 0;/' $(T)/sim.c > $@
	@grep -q 'next_scan_us = 0;' $@
	@grep -q '^void sim_models_advance_us' $@ && grep -q '^void sim_host_run_ms' $@
$(B)/sensbus_pc.c: ../src/sensbus.c Makefile
	@mkdir -p $(B)
	sed -e 's/\bsb_taken_count\b/pc_sb_taken_count/' $< > $@
$(B)/emu: cpu.c chip.c emu.c test_hw.c $(B)/sim_models.c $(B)/emu_nets.h $(T)/sim_sensors.c $(T)/sim_adc16.c $(TESTS) $(HDRS) Makefile
	$(HOSTCC) $(CFLAGS) cpu.c chip.c emu.c test_hw.c $(B)/sim_models.c $(T)/sim_sensors.c $(T)/sim_adc16.c $(TESTS) -o $@ -lm
