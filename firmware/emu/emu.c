/* emu.c - the compiled firmware (build/firmware.elf) on the emulated STM32G071, in place of the portable sources that
 * ../test/ compiles for the PC.
 *
 *     emu firmware.elf [group ...]        the groups of ../test/ (their unchanged test files) and this directory's "hw"
 *     emu firmware.elf group:test[:part]  one test, or one part of a long one (PART() in its source), to run several at once
 *
 * The tests ask for time (sim_run_ms) and look at the board's models and at the SYZYGY bus; the processor runs through
 * the time they ask for, instruction by instruction.  Where a test calls a function of the firmware, that function is
 * called in the emulated processor, between two rounds of the main loop.  2026-12-24. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "app.h"
#include "chip.h"
#include "config.h"
#include "sim.h"
#include "szg_slave.h"
#include "t.h"

/* ---- the program and its symbols -------------------------------------------------------------------------------- */
static struct { char name[48]; uint32_t addr, size; int func; } sym[4096];
static int nsym;
static uint8_t image[0x20000];
static uint32_t rd32(const uint8_t *p) { return p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24; }
static uint32_t rd16(const uint8_t *p) { return p[0] | (uint32_t)p[1] << 8; }

static void load_elf(const char *path)
{
    static uint8_t e[8 << 20];
    FILE *f = fopen(path, "rb");
    if (!f) { perror(path); exit(2); }
    size_t n = fread(e, 1, sizeof e, f);
    fclose(f);
    if (n < 52 || memcmp(e, "\177ELF\1\1", 6) || rd16(e + 18) != 40) { fprintf(stderr, "%s: not a 32-bit ARM ELF\n", path); exit(2); }
    memset(image, 0xFF, sizeof image);
    uint32_t loaded = 0;
    for (uint32_t i = 0; i < rd16(e + 44); i++) {
        const uint8_t *p = e + rd32(e + 28) + i * rd16(e + 42);
        uint32_t o = rd32(p + 4), pa = rd32(p + 12), sz = rd32(p + 16);
        if (rd32(p) != 1 || !sz) continue;
        if (pa - 0x08000000u + sz > sizeof image) { fprintf(stderr, "segment at %08X\n", pa); exit(2); }
        memcpy(image + (pa - 0x08000000u), e + o, sz);
        loaded += sz;
    }
    for (uint32_t i = 0; i < rd16(e + 48); i++) {
        const uint8_t *s = e + rd32(e + 32) + i * rd16(e + 46);
        if (rd32(s + 4) != 2) continue;
        const uint8_t *str = e + rd32(e + 32) + rd32(s + 24) * rd16(e + 46);
        for (uint32_t k = 0; k < rd32(s + 20) / 16 && nsym < 4096; k++) {
            const uint8_t *y = e + rd32(s + 16) + 16 * k;
            int ty = y[12] & 15;
            if (ty != 1 && ty != 2 && ty != 0) continue;
            const char *nm = (const char *)e + rd32(str + 16) + rd32(y);
            if (!nm[0] || nm[0] == '$') continue;
            snprintf(sym[nsym].name, sizeof sym[0].name, "%s", nm);
            sym[nsym].addr = rd32(y + 4); sym[nsym].size = rd32(y + 8); sym[nsym].func = ty == 2;
            nsym++;
        }
    }
    printf("%s: %u bytes, %d symbols\n", path, loaded, nsym);
}
static uint32_t addr_of(const char *name)
{
    for (int i = 0; i < nsym; i++)
        if (!strcmp(sym[i].name, name)) return sym[i].addr & ~1u;
    return 0;
}

/* ---- the processor's life --------------------------------------------------------------------------------------- */
int emu_up;                             /* the main loop is running */
double emu_boot_ms;
uint32_t emu_stack_max;
int emu_resets[3];                      /* watchdog, software, those that ended in the ROM */
int emu_keep_reset;                     /* a test wants to see the reset itself */
static uint32_t poll_at;

static uint32_t flags_of(int cause)
{
    return cause == RESET_CAUSE_POWER ? 3u << 26 : cause == RESET_CAUSE_WATCHDOG ? 1u << 29 | 1u << 26
         : cause == RESET_CAUSE_SOFTWARE ? 1u << 28 | 1u << 26 : cause == RESET_CAUSE_PIN ? 1u << 26 : 1u << 31;
}

static void stack_look(void)
{
    uint32_t used = 0x20009000u - cpu_sp_min;
    if (used > emu_stack_max) emu_stack_max = used;
}

/* the chip starts: from power-on (its RAM is noise) or from another reset (its RAM stays), and runs to its main loop */
void app_init(void)
{
    static uint32_t rng = 0x1234567u;
    memcpy(flash, image, sizeof flash);
    memset(flash + 63 * 2048, 0xFF, 2048);
    memcpy(flash + 63 * 2048, sim_cal_flash, 128);
    if (env.reset_cause == RESET_CAUSE_POWER)
        for (unsigned i = 0; i < sizeof ram; i++) {
            rng ^= rng << 13; rng ^= rng >> 17; rng ^= rng << 5;
            ram[i] = (uint8_t)rng;
        }
    cpu_watch = 0;
    uint32_t fe = sim_band_fast_edges;
    chip_reset(flags_of(env.reset_cause));
    sim_band_fast_edges = fe;                   /* a reset lets go of every line at once: not the firmware's doing */
    chip_time_base();
    uint64_t t0 = cyc;
    emu_up = 0;
    while (cyc - t0 < 16000u * 3000u && !chip_rom && !chip_wdreset && !chip_sysreset) {
        chip_run_cycles(1);
        if (cpu.r[15] == poll_at) { emu_up = 1; break; }
    }
    emu_boot_ms = (cyc - t0) / 16000.0;
    cpu_watch = poll_at;
    cpu_watch_n = 0;
    chip_sync();
    stack_look();
    if (!emu_up && !chip_rom)
        chip_fault("the main loop is not reached (%.0f ms after the reset)", emu_boot_ms);
}

static void after_reset(void)
{
    int wd = chip_wdreset;
    emu_resets[wd ? 0 : 1]++;
    if (emu_keep_reset) return;
    if (!wd) {
        uint32_t b = addr_of("boot_request");
        if (b && mem_read(b, 4) == 0xB0071D7Au)
            hw_enter_bootloader();              /* sim.c notes how the pins stood when it was asked for */
    }
    chip_wdreset = chip_sysreset = 0;
    sim_mcu_reset(wd ? RESET_CAUSE_WATCHDOG : RESET_CAUSE_SOFTWARE);
    if (chip_rom) {
        emu_resets[2]++;
        if (!chip_quiet()) chip_fault("the ROM is started with a peripheral or a pin still set up");
    }
}

/* where the longest round of the main loop goes: samples every 10 us, by function */
static uint32_t prof_now[2048], prof_max[2048];
static unsigned prof_n, prof_max_n;
static uint32_t prof_round;
static uint64_t prof_len;
void chip_sample(void)
{
    if (!cpu_watch) { prof_n = 0; return; }
    if (cpu_watch_n != prof_round) {
        if (cpu_watch_max > prof_len) { prof_len = cpu_watch_max; memcpy(prof_max, prof_now, sizeof prof_max); prof_max_n = prof_n; }
        prof_n = 0;
        prof_round = cpu_watch_n;
    }
    if (prof_n < 2048) prof_now[prof_n++] = cpu.r[15];
}
static void profile(void)
{
    unsigned n[4096] = { 0 };
    for (unsigned i = 0; i < prof_max_n; i++)
        for (int k = 0; k < nsym; k++)
            if (sym[k].func && prof_max[i] - (sym[k].addr & ~1u) < sym[k].size) { n[k]++; break; }
    printf("the longest round:");
    for (int t = 0; t < 8; t++) {
        int b = 0;
        for (int k = 1; k < nsym; k++) if (n[k] > n[b]) b = k;
        if (n[b]) printf(" %s %.0f%%", sym[b].name, 100.0 * n[b] / prof_max_n);
        n[b] = 0;
    }
    printf("\n");
}

void sim_advance_us(uint32_t us)
{
    uint64_t end = cyc + 16ull * us;
    while (cyc < end) {
        chip_run_cycles(end - cyc);
        if (chip_wdreset || chip_sysreset) {
            after_reset();
            if (emu_keep_reset) break;
        }
    }
    chip_sync();
    stack_look();
    if (cpu_watch_max / 16 > sim_max_poll_us) sim_max_poll_us = cpu_watch_max / 16;
}

void sim_run_ms(uint32_t ms)
{
    for (uint32_t i = 0; i < ms; i++) {
        sim_advance_us(1000);
        if (sim_tick_hook) sim_tick_hook();
    }
}

static void to_poll(void)                       /* to the main loop's next call of app_poll() */
{
    for (uint64_t t0 = cyc; cyc - t0 < 16000u * 200u; ) {
        if (cpu.r[15] == poll_at && !cpu.ipsr && !chip_wdreset && !chip_sysreset) return;
        chip_run_cycles(1);
        if (chip_wdreset || chip_sysreset) after_reset();
    }
    chip_fault("no round of the main loop in 200 ms");
}
void app_poll(void) { to_poll(); chip_run_cycles(1); to_poll(); chip_sync(); }

/* ---- the firmware's functions, called in the emulated processor -------------------------------------------------- */
static int missing;
uint32_t emu_call(const char *name, uint32_t a, uint32_t b, uint32_t c, uint32_t d)
{
    uint32_t at = addr_of(name), stop = 0x0801F7F0u;
    if (!at) {
        if (!missing++) fprintf(stderr, "    emu: %s() is not in the program\n", name);
        return 0;
    }
    to_poll();
    cpu_t was = cpu;
    uint32_t w = cpu_watch;
    cpu_watch = 0;
    cpu.r[0] = a; cpu.r[1] = b; cpu.r[2] = c; cpu.r[3] = d;
    cpu.r[13] -= 256;                           /* room for a test's buffers just under the stack */
    cpu.r[14] = stop | 1;
    cpu.r[15] = at;
    for (uint64_t t0 = cyc; cpu.r[15] != stop && cyc - t0 < 16000u * 300u; ) chip_run_cycles(1);
    uint32_t v = cpu.r[0];
    if (cpu.r[15] != stop) chip_fault("%s() does not come back", name);
    cpu = was;
    cpu_watch = w;
    cpu_watch_n = 0;
    return v;
}
#define BUF (cpu.r[13] - 128)
static void copy_out(void *to, uint32_t from, unsigned n) { for (unsigned i = 0; i < n; i++) ((uint8_t *)to)[i] = (uint8_t)mem_read(from + i, 1); }

const app_view_t *app_view(void)
{
    static app_view_t v;
    uint32_t p = emu_call("app_view", 0, 0, 0, 0);
    if (p) copy_out(&v, p, sizeof v);
    return &v;
}
const szg_stats_t *szg_slave_stats(void)
{
    static szg_stats_t s;
    uint32_t p = emu_call("szg_slave_stats", 0, 0, 0, 0);
    if (p) copy_out(&s, p, sizeof s);
    return &s;
}
#define F0(t, n) t n(void); t n(void) { return (t)emu_call(#n, 0, 0, 0, 0); }
#define F1(t, n, A) t n(A); t n(A a) { return (t)emu_call(#n, (uint32_t)a, 0, 0, 0); }
#define F2(t, n, A, B) t n(A, B); t n(A a, B b) { return (t)emu_call(#n, (uint32_t)a, (uint32_t)b, 0, 0); }
F1(uint8_t, rga_address, uint32_t)
F0(int, pll_locked)
F0(uint16_t, pll_lock_losses)
F0(int, pll_ready)
F0(int, pll_state)
F0(int, pll_plan_index)
F0(uint32_t, pll_program_count)
F0(uint32_t, pll_ref_hz)
F0(uint32_t, adc16_scans)
F0(uint32_t, sb_taken_count)
F0(uint32_t, sensors_cycles)
F1(int, monitor_ok, int)
F1(int, monitor_fault, int)
F0(uint32_t, monitor_cycles)
F1(uint16_t, monitor_ina_config_seen, int)
F0(uint32_t, tmp117_cycles)
F1(int, tmp117_valid, int)
F1(int, tmp117_failed, int)
F1(int, tmp117_ee_result, int)
F0(int, tmp117_ee_done)
F1(uint16_t, tmp117_ee_want, int)
F2(uint16_t, tmp117_ee_found, int, int)
F1(int16_t, tmp117_raw_to_c100, int16_t)
F1(uint8_t, pe43711_word, uint8_t)
F1(uint8_t, pe43711_spi_byte, uint8_t)
void regs_set32(uint8_t, uint32_t);
void regs_set32(uint8_t o, uint32_t v) { emu_call("regs_set32", o, v, 0, 0); }
void regs_stage(uint8_t, uint8_t);
void regs_stage(uint8_t o, uint8_t b) { emu_call("regs_stage", o, b, 0, 0); }
void regs_commit(void);
void regs_commit(void) { emu_call("regs_commit", 0, 0, 0, 0); }
uint16_t heater_fuse_cap_mw(int16_t, int, int32_t, uint32_t);
uint16_t heater_fuse_cap_mw(int16_t t, int ok, int32_t i, uint32_t v)
{ return (uint16_t)emu_call("heater_fuse_cap_mw", (uint32_t)(int32_t)t, (uint32_t)ok, (uint32_t)i, v); }
void lmx2572_delay_dacs(uint16_t, uint8_t *);
void lmx2572_delay_dacs(uint16_t s, uint8_t *d)
{ to_poll(); uint32_t b = BUF; emu_call("lmx2572_delay_dacs", s, b, 0, 0); copy_out(d, b, 4); }
void lmx2572_delay_regs(uint16_t, uint16_t *, uint16_t *);
void lmx2572_delay_regs(uint16_t s, uint16_t *p, uint16_t *q)
{ to_poll(); uint32_t b = BUF; emu_call("lmx2572_delay_regs", s, b, b + 4, 0); copy_out(p, b, 2); copy_out(q, b + 4, 2); }

/* the PC's own: the CAL block's checksum as the tests make it (CRC-16, 1021h, FFFFh, bit by bit) */
uint16_t crc16_ccitt(const uint8_t *p, unsigned n);
uint16_t crc16_ccitt(const uint8_t *p, unsigned n)
{
    uint16_t c = 0xFFFF;
    while (n--) {
        c ^= (uint16_t)(*p++ << 8);
        for (int i = 0; i < 8; i++) c = (uint16_t)(c & 0x8000 ? c << 1 ^ 0x1021 : c << 1);
    }
    return c;
}

/* ---- the runner -------------------------------------------------------------------------------------------------- */
int t_failures, t_checks;
const char *t_current;
extern const t_case dna_tests[], regs_tests[], lmx_tests[], tmp117_tests[], app_tests[], heater_tests[],
    band_tests[], monitor_tests[], sensors_tests[], boot_tests[], adc16_tests[], hw_tests[];
static const struct { const char *name; const t_case *cases; } groups[] = {
    { "hw", hw_tests }, { "dna", dna_tests }, { "regs", regs_tests }, { "lmx2572", lmx_tests }, { "tmp117", tmp117_tests },
    { "app", app_tests }, { "band", band_tests }, { "monitor", monitor_tests }, { "sensors", sensors_tests },
    { "adc16", adc16_tests }, { "boot", boot_tests }, { "heater", heater_tests },
};

/* checks of ../test that only the PC's clock can meet: there a round of the main loop takes no time but its waits, and
 * nothing runs between two lines of a test */
static struct { const char *test, *what, *why; int used; } excuses[] = {
    { NULL, "sim_max_poll_us < 2000", "a round takes its real time here; test_hw.c holds it against the ADC's scan", 0 },
    { "t_cal", "sim_cal_saves", "2 ms after the command: the flash's erase alone takes 22 ms", 0 },
    { "t_cal", "pod_reg16(REG_CONTROL)", "the same", 0 },
    { "t_no_torn_reads", NULL, "sets the uptime behind the main loop's back, which writes it again", 0 },
    { "t_read_only_and_control", "sim_pin(PIN_PLL_SYNC)", "looks 1 ms later: the pulse is one round long", 0 },
    { "t_keys", "sim_watchdog_idle_ms() >= 500", "the watchdog has reset the chip by then", 0 },
};
int emu_excused(const char *what)
{
    for (unsigned i = 0; i < sizeof excuses / sizeof excuses[0]; i++)
        if ((!excuses[i].test || !strcmp(excuses[i].test, t_current)) && (!excuses[i].what || !strcmp(excuses[i].what, what))) {
            if (!excuses[i].used++) printf("    not asked here: %s (%s)\n", what, excuses[i].why);
            return 1;
        }
    return 0;
}

static void coverage(void)
{
    /* the hardware layer's functions and what of them ran (literal pools are counted: no function reads 100 %) */
    static const char *const hw[] = { "pin_mode", "pin_af", "hw_pin_write", "hw_refbuf_sel", "hw_pll_muxout", "hw_tx_en",
        "hw_therm_n", "SysTick_Handler", "hw_millis", "hw_delay_us", "hw_irq_save", "hw_irq_restore", "hw_watchdog_kick",
        "hw_spi_enable", "hw_spi_write", "adc_start_scan", "hw_adc_poll", "hw_vrefint_cal", "hw_heater_pwm",
        "TIM2_IRQHandler", "hw_pps_count", "i2c2_reset", "i2c_clear", "hw_i2c2_start", "hw_i2c2_poll", "I2C1_IRQHandler",
        "hw_szg_slave_enable", "hw_uid", "hw_reset_cause", "hw_cal_load", "hw_cal_save", "flash_wait",
        "hw_enter_bootloader", "hw_init", "Reset_Handler", "main", "szg_i2c_isr" };
    unsigned total = 0, ran = 0;
    printf("instructions run, of the hardware layer:");
    for (unsigned h = 0; h < sizeof hw / sizeof hw[0]; h++)
        for (int i = 0; i < nsym; i++)
            if (sym[i].func && !strcmp(sym[i].name, hw[h])) {
                unsigned n = sym[i].size / 2, k = 0;
                for (unsigned j = 0; j < n; j++) k += cpu_seen[((sym[i].addr & ~1u) - 0x08000000u) / 2 + j];
                if (n * 6 > k * 10 || !k) printf(" %s %u/%u", hw[h], k, n);
                total += n; ran += k;
                break;
            }
    printf("\n  (listed: under 60 %%)  all: %u of %u half words\n", ran, total);
}

static int part_want, part_next;            /* 0: every part */
int emu_part(void) { part_next++; return !part_want || part_want == part_next; }

/* is this test asked for by "group", "group:test" or "group:test:part"? */
static int wanted(const char *arg, const char *group, const char *test)
{
    size_t n = strlen(group), m = strlen(test);
    part_want = 0;
    if (strncmp(arg, group, n)) return 0;
    if (!arg[n]) return 1;
    if (arg[n] != ':' || strncmp(arg + n + 1, test, m)) return 0;
    arg += n + 1 + m;
    if (!*arg) return 1;
    return *arg == ':' && (part_want = atoi(arg + 1)) > 0;
}

int main(int argc, char **argv)
{
    if (argc < 2) { fprintf(stderr, "usage: emu firmware.elf [group | group:test | group:test:part ...]\n"); return 2; }
    setvbuf(stdout, NULL, _IOLBF, 0);
    load_elf(argv[1]);
    poll_at = addr_of("app_poll");
    if (!poll_at) { fprintf(stderr, "no app_poll in the program\n"); return 2; }
    unsigned bad = 0, ran = 0, named = 0;
    for (unsigned g = 0; g < sizeof groups / sizeof groups[0]; g++) {
        for (const t_case *c = groups[g].cases; c->name; c++) {
            int want = argc == 2;
            for (int i = 2; i < argc && !want; i++) want = wanted(argv[i], groups[g].name, c->name);
            if (!want) continue;
            if (named != g + 1) printf("%s\n", groups[g].name);
            named = g + 1;
            part_next = 0;
            if (!ran && c != groups[g].cases && strcmp(groups[g].name, "hw")) sim_boot();   /* as after the test before it: a chip that runs */
            int f0 = t_failures, c0 = t_checks;
            uint64_t t0 = cyc;
            t_current = c->name;
            chip_faults_clear();
            c->fn();
            if (chip_faults) bad++;
            if (part_next) printf("  part %d of %d\n", part_want, part_next);      /* (0: all; long.py counts them) */
            if (t_checks == c0) { printf("  %s measured nothing\n", c->name); bad++; }
            ran++;
            printf("  %-28s %s (%d checks, %.1f s of the chip's time)%s\n", c->name, t_failures == f0 ? "ok" : "FAILED",
                   t_checks - c0, (cyc - t0) / 16e6, chip_faults ? " with faults of the hardware layer" : "");
        }
    }
    if (!ran) { fprintf(stderr, "no such group, test or part\n"); return 2; }
    coverage();
    profile();
    printf("stack: %u bytes used at most, %u free above the variables; SYZYGY bus held for %u us at most; round of the main "
           "loop %.2f ms at most\n", emu_stack_max, cpu_sp_min - addr_of("_ebss"), chip_stretch_max, cpu_watch_max / 16000.0);
    printf("%d checks, %d failures; %u tests with faults of the hardware layer\n", t_checks, t_failures, bad);
    return t_failures || bad || missing ? 1 : 0;
}
