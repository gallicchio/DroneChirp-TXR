/* cpu.h - a Cortex-M0+ (ARMv6-M) interpreter: Thumb code, exceptions, NVIC, SysTick.  The memory map and the
 * peripherals are chip.c's.  Cycle counts are the M0+'s (ARM DDI 0484, table 3-1), zero wait states. */
#ifndef EMU_CPU_H
#define EMU_CPU_H
#include <stdint.h>

typedef struct {
    uint32_t r[16];
    uint32_t n, z, c, v;
    uint32_t primask, ipsr;
    uint32_t cur;                       /* the address of the instruction being executed */
} cpu_t;
extern cpu_t cpu;
extern uint64_t cyc;                    /* processor cycles since the emulator started (16 MHz) */
extern uint32_t cpu_sp_min;
extern uint32_t cpu_watch, cpu_watch_n;  /* an address (app_poll's), how often it was reached, and the longest time between */
extern uint64_t cpu_watch_at, cpu_watch_max;
extern uint8_t cpu_seen[0x20000 / 2];   /* which halfwords of the flash were executed */

void cpu_reset(uint32_t vtor);
void cpu_step(void);
void cpu_pend(int exc, int level);      /* exception number (15 SysTick, 16 + IRQ): pending or not */
uint32_t cpu_ppb_read(uint32_t a);
void cpu_ppb_write(uint32_t a, uint32_t v);
uint64_t cpu_systick_next(void);        /* the cycle of SysTick's next wrap, or UINT64_MAX */
void cpu_systick_tick(void);
int cpu_irq_enabled(int irq);
int cpu_irq_prio(int irq);
int cpu_systick_on(void);

/* chip.c */
uint32_t mem_read(uint32_t a, int size);
void mem_write(uint32_t a, uint32_t v, int size);
void cpu_fault(const char *what, uint32_t a);
void cpu_sysreset(void);
extern uint8_t flash[0x20000], ram[0x9000];
#endif
