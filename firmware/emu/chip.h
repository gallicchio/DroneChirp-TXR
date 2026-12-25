/* chip.h - the STM32G071 around cpu.c: chip.c. */
#ifndef EMU_CHIP_H
#define EMU_CHIP_H
#include <stdint.h>
#include "cpu.h"

extern unsigned chip_faults;            /* things the firmware may not do, each printed once */
extern int chip_rom;                    /* the processor has reached the ROM bootloader */
extern int chip_sysreset, chip_wdreset, chip_verbose;
extern uint32_t chip_stretch_max;       /* the longest the SYZYGY bus was held, us */
extern uint32_t chip_scans, chip_spi_bytes, chip_i2c2_done, chip_i2c1_irqs;
extern int chip_sda_stuck, chip_scl_pulses, chip_i2c2_nack;
extern double chip_lsi_hz;
void chip_fault(const char *fmt, ...);
void chip_faults_clear(void);
void chip_reset(uint32_t csr_flags);
void chip_run_cycles(uint64_t n);
void chip_sync(void);
void chip_sample(void);                 /* emu.c: called about every 10 us */
void chip_time_base(void);
double chip_watchdog_ms(void);
void chip_empty_flag(int on);
int chip_empty(void);
int chip_quiet(void);
void sim_models_advance_us(uint32_t us);        /* sim.c's sim_advance_us(): the models only */
#endif
