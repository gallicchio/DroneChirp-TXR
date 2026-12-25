/* cpu.c - see cpu.h.  2026-12-24. */
#include <string.h>
#include "cpu.h"

cpu_t cpu;
uint64_t cyc;
uint32_t cpu_sp_min;
uint8_t cpu_seen[0x20000 / 2];
uint32_t cpu_watch, cpu_watch_n;
uint64_t cpu_watch_at, cpu_watch_max;

/* ---- exceptions ---------------------------------------------------------------------------------------------- */
#define NEXC 48
static uint8_t pend[NEXC], active[NEXC], prio_irq[32], prio_systick, prio_svc, prio_pendsv;
static uint32_t enabled, vtor;
static int look;                        /* something about pending exceptions has changed */
static struct { uint32_t ctrl, load; uint64_t t0; int flag; } st;

static int prio(int e)
{
    return e == 3 ? -1 : e == 2 ? -2 : e == 15 ? prio_systick >> 6 : e == 14 ? prio_pendsv >> 6 : e == 11 ? prio_svc >> 6
         : e >= 16 ? prio_irq[e - 16] >> 6 : 4;
}
int cpu_irq_enabled(int irq) { return (enabled >> irq) & 1; }
int cpu_irq_prio(int irq) { return prio_irq[irq] >> 6; }
int cpu_systick_on(void) { return st.ctrl & 1; }

static int running_prio(void)
{
    int p = 4;
    for (int e = 2; e < NEXC; e++)
        if (active[e] && prio(e) < p)
            p = prio(e);
    if (cpu.primask && p > 0)
        p = 0;
    return p;
}

void cpu_pend(int exc, int level) { if (pend[exc] != level) { pend[exc] = (uint8_t)level; look = 1; } }

static void push(uint32_t v) { cpu.r[13] -= 4; mem_write(cpu.r[13], v, 4); }
static uint32_t pop(void) { uint32_t v = mem_read(cpu.r[13], 4); cpu.r[13] += 4; return v; }
static uint32_t xpsr(void) { return cpu.n << 31 | cpu.z << 30 | cpu.c << 29 | cpu.v << 28 | 1u << 24 | cpu.ipsr; }

static void enter(int e, uint32_t ret)
{
    uint32_t align = (cpu.r[13] >> 2) & 1, x = xpsr() | align << 9;
    cpu.r[13] -= 4 * align;
    push(x); push(ret); push(cpu.r[14]); push(cpu.r[12]);
    push(cpu.r[3]); push(cpu.r[2]); push(cpu.r[1]); push(cpu.r[0]);
    cpu.r[14] = cpu.ipsr ? 0xFFFFFFF1u : 0xFFFFFFF9u;
    cpu.ipsr = (uint32_t)e;
    active[e] = 1;
    pend[e] = 0;
    uint32_t h = mem_read(vtor + 4u * (uint32_t)e, 4);
    if (!(h & 1))
        cpu_fault("exception vector without the Thumb bit", h);
    cpu.r[15] = h & ~1u;
    cyc += 15;
}

static void leave(uint32_t code)
{
    if (!cpu.ipsr || (code != 0xFFFFFFF1u && code != 0xFFFFFFF9u)) { cpu_fault("bad exception return", code); return; }
    active[cpu.ipsr] = 0;
    cpu.r[0] = pop(); cpu.r[1] = pop(); cpu.r[2] = pop(); cpu.r[3] = pop();
    cpu.r[12] = pop(); cpu.r[14] = pop();
    uint32_t pc = pop(), x = pop();
    cpu.r[13] += 4 * ((x >> 9) & 1);
    cpu.n = x >> 31; cpu.z = (x >> 30) & 1; cpu.c = (x >> 29) & 1; cpu.v = (x >> 28) & 1;
    cpu.ipsr = x & 0x3F;
    cpu.r[15] = pc & ~1u;
    cyc += 13;
    look = 1;
}

static void hardfault(const char *what, uint32_t a)
{
    cpu_fault(what, a);
    if (!active[3])
        enter(3, cpu.cur);
}

static void take(void)
{
    look = 0;
    int best = -1, bp = running_prio();
    for (int e = 2; e < NEXC; e++)
        if (pend[e] && (e < 16 || (enabled >> (e - 16)) & 1) && prio(e) < bp) {
            best = e;
            bp = prio(e);
        }
    if (best >= 0) {
        enter(best, cpu.r[15]);
        look = 1;
    }
}

/* ---- SysTick, NVIC, SCB -------------------------------------------------------------------------------------- */
uint64_t cpu_systick_next(void)
{
    if (!(st.ctrl & 1) || !st.load)
        return UINT64_MAX;
    return st.t0 + st.load + 1u;
}
void cpu_systick_tick(void)
{
    while (cyc >= cpu_systick_next()) {
        st.t0 += st.load + 1u;
        st.flag = 1;
        if (st.ctrl & 2)
            cpu_pend(15, 1);
    }
}
static uint32_t systick_val(void)
{
    if (!(st.ctrl & 1) || !st.load)
        return 0;
    uint64_t d = (cyc - st.t0) % (st.load + 1u);
    return d ? st.load + 1u - (uint32_t)d : 0;
}

uint32_t cpu_ppb_read(uint32_t a)
{
    switch (a) {
    case 0xE000E010u: { uint32_t v = st.ctrl | (uint32_t)st.flag << 16; st.flag = 0; return v; }
    case 0xE000E014u: return st.load;
    case 0xE000E018u: return systick_val();
    case 0xE000E100u: case 0xE000E180u: return enabled;
    case 0xE000ED08u: return vtor;
    case 0xE000ED0Cu: return 0xFA050000u;
    case 0xE000ED1Cu: return (uint32_t)prio_svc << 24;
    case 0xE000ED20u: return (uint32_t)prio_systick << 24 | (uint32_t)prio_pendsv << 16;
    }
    if (a >= 0xE000E400u && a < 0xE000E420u) {
        const uint8_t *p = &prio_irq[a - 0xE000E400u];
        return p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24;
    }
    cpu_fault("read of a system register that the model does not have", a);
    return 0;
}

void cpu_ppb_write(uint32_t a, uint32_t v)
{
    look = 1;
    switch (a) {
    case 0xE000E010u:
        if ((v & 1) && !(st.ctrl & 1))
            st.t0 = cyc;
        if ((v & 1) && !(v & 4))
            cpu_fault("SysTick on the external clock (HCLK / 8)", v);
        st.ctrl = v & 7;
        return;
    case 0xE000E014u: st.load = v & 0xFFFFFFu; return;
    case 0xE000E018u: st.t0 = cyc; st.flag = 0; return;
    case 0xE000E100u: enabled |= v; return;
    case 0xE000E180u: enabled &= ~v; return;
    case 0xE000ED08u: vtor = v & ~0xFFu; return;
    case 0xE000ED0Cu:
        if ((v >> 16) == 0x5FAu && (v & 4))
            cpu_sysreset();
        return;
    case 0xE000ED1Cu: prio_svc = (uint8_t)(v >> 24); return;
    case 0xE000ED20u: prio_systick = (uint8_t)(v >> 24); prio_pendsv = (uint8_t)(v >> 16); return;
    }
    if (a >= 0xE000E400u && a < 0xE000E420u) {
        for (int i = 0; i < 4; i++)
            prio_irq[(a - 0xE000E400u) + (uint32_t)i] = (uint8_t)(v >> (8 * i));
        return;
    }
    cpu_fault("write to a system register that the model does not have", a);
}

void cpu_reset(uint32_t table)
{
    memset(&cpu, 0, sizeof cpu);
    memset(pend, 0, sizeof pend);
    memset(active, 0, sizeof active);
    memset(prio_irq, 0, sizeof prio_irq);
    memset(&st, 0, sizeof st);
    prio_systick = prio_svc = prio_pendsv = 0;
    enabled = 0;
    vtor = table;
    cpu.r[13] = mem_read(table, 4) & ~3u;
    cpu.r[15] = mem_read(table + 4, 4) & ~1u;
    cpu.r[14] = 0xFFFFFFFFu;
    cpu_sp_min = cpu.r[13];
}

/* ---- instructions -------------------------------------------------------------------------------------------- */
static void nz(uint32_t v) { cpu.n = v >> 31; cpu.z = v == 0; }
static uint32_t adc_(uint32_t a, uint32_t b, uint32_t c)
{
    uint64_t u = (uint64_t)a + b + c;
    uint32_t r = (uint32_t)u;
    cpu.c = (uint32_t)(u >> 32);
    cpu.v = (~(a ^ b) & (a ^ r)) >> 31;
    nz(r);
    return r;
}
static uint32_t ld(uint32_t a, int size)
{
    cyc++;
    if (a & (uint32_t)(size - 1)) { hardfault("unaligned read", a); return 0; }
    return mem_read(a, size);
}
static void sto(uint32_t a, uint32_t v, int size)
{
    cyc++;
    if (a & (uint32_t)(size - 1)) { hardfault("unaligned write", a); return; }
    mem_write(a, v, size);
}
static void branch_x(uint32_t t)
{
    if (t >= 0xF0000000u && cpu.ipsr) { leave(t); return; }
    if (!(t & 1)) { hardfault("branch to ARM state", t); return; }
    cpu.r[15] = t & ~1u;
    cyc++;
}
static int cond(unsigned c)
{
    int r;
    switch (c >> 1) {
    case 0: r = (int)cpu.z; break;
    case 1: r = (int)cpu.c; break;
    case 2: r = (int)cpu.n; break;
    case 3: r = (int)cpu.v; break;
    case 4: r = cpu.c && !cpu.z; break;
    case 5: r = cpu.n == cpu.v; break;
    default: r = !cpu.z && cpu.n == cpu.v; break;
    }
    return (c & 1) ? !r : r;
}

void cpu_step(void)
{
    if (look)
        take();
    uint32_t pc = cpu.r[15], *r = cpu.r;
    cpu.cur = pc;
    if (pc == cpu_watch) {
        if (cpu_watch_n++ && cyc - cpu_watch_at > cpu_watch_max)
            cpu_watch_max = cyc - cpu_watch_at;
        cpu_watch_at = cyc;
    }
    uint32_t off = pc - 0x08000000u;
    uint32_t op;
    if (off < sizeof flash) {
        op = flash[off] | (uint32_t)flash[off + 1] << 8;
        cpu_seen[off >> 1] = 1;
    } else {
        op = mem_read(pc, 2);
    }
    r[15] = pc + 2;
    cyc++;
    uint32_t PC = pc + 4;
#define LO(x) r[(x) & 7]
    switch (op >> 11) {
    case 0x00: case 0x01: case 0x02: {                                      /* LSL LSR ASR #imm */
        uint32_t s = (op >> 6) & 31, m = LO(op >> 3), v;
        if ((op >> 11) == 0) {
            v = m << s;
            if (s) cpu.c = (m >> (32 - s)) & 1;
        } else if ((op >> 11) == 1) {
            v = s ? m >> s : 0;
            cpu.c = s ? (m >> (s - 1)) & 1 : m >> 31;
        } else {
            v = s ? (uint32_t)((int32_t)m >> s) : (uint32_t)((int32_t)m >> 31);
            cpu.c = s ? (m >> (s - 1)) & 1 : m >> 31;
        }
        LO(op) = v; nz(v); return;
    }
    case 0x03: {                                                            /* ADD SUB, register or #imm3 */
        uint32_t a = LO(op >> 3), b = (op & 0x400) ? (op >> 6) & 7 : LO(op >> 6);
        LO(op) = (op & 0x200) ? adc_(a, ~b, 1) : adc_(a, b, 0);
        return;
    }
    case 0x04: LO(op >> 8) = op & 0xFF; nz(op & 0xFF); return;              /* MOVS */
    case 0x05: adc_(LO(op >> 8), ~(op & 0xFF), 1); return;                  /* CMP */
    case 0x06: LO(op >> 8) = adc_(LO(op >> 8), op & 0xFF, 0); return;
    case 0x07: LO(op >> 8) = adc_(LO(op >> 8), ~(op & 0xFF), 1); return;
    case 0x08:
        if (!(op & 0x400)) {                                                /* data processing */
            uint32_t *d = &LO(op), m = LO(op >> 3), v, s;
            switch ((op >> 6) & 15) {
            case 0: *d &= m; nz(*d); return;
            case 1: *d ^= m; nz(*d); return;
            case 2: s = m & 0xFF; v = *d;
                if (s) { cpu.c = s <= 32 ? (v >> (32 - s)) & 1 : 0; v = s < 32 ? v << s : 0; }
                *d = v; nz(v); return;
            case 3: s = m & 0xFF; v = *d;
                if (s) { cpu.c = s <= 32 ? (v >> (s - 1)) & 1 : 0; v = s < 32 ? v >> s : 0; }
                *d = v; nz(v); return;
            case 4: s = m & 0xFF; v = *d;
                if (s) { if (s > 31) { cpu.c = v >> 31; v = (uint32_t)((int32_t)v >> 31); }
                         else { cpu.c = (v >> (s - 1)) & 1; v = (uint32_t)((int32_t)v >> s); } }
                *d = v; nz(v); return;
            case 5: *d = adc_(*d, m, cpu.c); return;
            case 6: *d = adc_(*d, ~m, cpu.c); return;
            case 7: s = m & 0xFF; v = *d;
                if (s) { s &= 31; if (s) v = v >> s | v << (32 - s); cpu.c = v >> 31; }
                *d = v; nz(v); return;
            case 8: nz(*d & m); return;
            case 9: *d = adc_(0, ~m, 1); return;                            /* RSBS #0 */
            case 10: adc_(*d, ~m, 1); return;
            case 11: adc_(*d, m, 0); return;
            case 12: *d |= m; nz(*d); return;
            case 13: *d *= m; nz(*d); return;                               /* single-cycle multiplier (STM32G0) */
            case 14: *d &= ~m; nz(*d); return;
            default: *d = ~m; nz(*d); return;
            }
        } else {                                                            /* high registers, BX, BLX */
            unsigned d = (op & 7) | ((op >> 4) & 8), m = (op >> 3) & 15;
            uint32_t mv = m == 15 ? PC : r[m], dv = d == 15 ? PC : r[d];
            switch ((op >> 8) & 3) {
            case 0: if (d == 15) { r[15] = (dv + mv) & ~1u; cyc++; } else r[d] = d == 13 ? (dv + mv) & ~3u : dv + mv; return;
            case 1: adc_(dv, ~mv, 1); return;
            case 2: if (d == 15) { r[15] = mv & ~1u; cyc++; } else r[d] = d == 13 ? mv & ~3u : mv; return;
            default:
                if (op & 0x80) r[14] = (pc + 2) | 1;
                branch_x(mv);
                return;
            }
        }
    case 0x09: LO(op >> 8) = ld((PC & ~3u) + ((op & 0xFF) << 2), 4); return;
    case 0x0A: case 0x0B: {                                                 /* load and store, register offset */
        uint32_t a = LO(op >> 3) + LO(op >> 6);
        switch ((op >> 9) & 7) {
        case 0: sto(a, LO(op), 4); return;
        case 1: sto(a, LO(op) & 0xFFFF, 2); return;
        case 2: sto(a, LO(op) & 0xFF, 1); return;
        case 3: LO(op) = (uint32_t)(int32_t)(int8_t)ld(a, 1); return;
        case 4: LO(op) = ld(a, 4); return;
        case 5: LO(op) = ld(a, 2); return;
        case 6: LO(op) = ld(a, 1); return;
        default: LO(op) = (uint32_t)(int32_t)(int16_t)ld(a, 2); return;
        }
    }
    case 0x0C: sto(LO(op >> 3) + ((op >> 4) & 0x7C), LO(op), 4); return;
    case 0x0D: LO(op) = ld(LO(op >> 3) + ((op >> 4) & 0x7C), 4); return;
    case 0x0E: sto(LO(op >> 3) + ((op >> 6) & 31), LO(op) & 0xFF, 1); return;
    case 0x0F: LO(op) = ld(LO(op >> 3) + ((op >> 6) & 31), 1); return;
    case 0x10: sto(LO(op >> 3) + ((op >> 5) & 62), LO(op) & 0xFFFF, 2); return;
    case 0x11: LO(op) = ld(LO(op >> 3) + ((op >> 5) & 62), 2); return;
    case 0x12: sto(r[13] + ((op & 0xFF) << 2), LO(op >> 8), 4); return;
    case 0x13: LO(op >> 8) = ld(r[13] + ((op & 0xFF) << 2), 4); return;
    case 0x14: LO(op >> 8) = (PC & ~3u) + ((op & 0xFF) << 2); return;
    case 0x15: LO(op >> 8) = r[13] + ((op & 0xFF) << 2); return;
    case 0x16: case 0x17:
        switch ((op >> 8) & 15) {
        case 0:
            r[13] += (op & 0x80) ? 0u - ((op & 0x7F) << 2) : (op & 0x7F) << 2;
            if (r[13] < cpu_sp_min) cpu_sp_min = r[13];
            return;
        case 2: {
            uint32_t m = LO(op >> 3);
            switch ((op >> 6) & 3) {
            case 0: LO(op) = (uint32_t)(int32_t)(int16_t)m; return;
            case 1: LO(op) = (uint32_t)(int32_t)(int8_t)m; return;
            case 2: LO(op) = m & 0xFFFF; return;
            default: LO(op) = m & 0xFF; return;
            }
        }
        case 4: case 5:                                                     /* PUSH */
            if (op & 0x100) { push(r[14]); cyc++; }
            for (int i = 7; i >= 0; i--)
                if (op & (1u << i)) { push(r[i]); cyc++; }
            if (r[13] < cpu_sp_min) cpu_sp_min = r[13];
            return;
        case 6:
            if ((op & 0xFFEF) == 0xB662) { cpu.primask = (op >> 4) & 1; look = 1; return; }    /* CPSIE i, CPSID i */
            break;
        case 10: {
            uint32_t m = LO(op >> 3);
            switch ((op >> 6) & 3) {
            case 0: LO(op) = __builtin_bswap32(m); return;
            case 1: LO(op) = (m >> 8 & 0x00FF00FFu) | (m << 8 & 0xFF00FF00u); return;
            case 3: LO(op) = (uint32_t)(int32_t)(int16_t)(uint16_t)(m >> 8 | m << 8); return;
            }
            break;
        }
        case 12: case 13:                                                   /* POP */
            for (int i = 0; i < 8; i++)
                if (op & (1u << i)) { r[i] = pop(); cyc++; }
            if (op & 0x100) { uint32_t t = pop(); cyc += 2; branch_x(t); }
            return;
        case 14: hardfault("BKPT", op & 0xFF); return;
        case 15: return;                                                    /* NOP, WFI, WFE, SEV, YIELD */
        }
        break;
    case 0x18: {                                                            /* STM */
        uint32_t *b = &LO(op >> 8), a = *b;
        for (int i = 0; i < 8; i++)
            if (op & (1u << i)) { sto(a, r[i], 4); a += 4; }
        *b = a;
        return;
    }
    case 0x19: {                                                            /* LDM */
        unsigned n = (op >> 8) & 7;
        uint32_t a = r[n];
        for (int i = 0; i < 8; i++)
            if (op & (1u << i)) { r[i] = ld(a, 4); a += 4; }
        if (!(op & (1u << n))) r[n] = a;
        return;
    }
    case 0x1A: case 0x1B:
        if (((op >> 8) & 15) < 14) {
            if (cond((op >> 8) & 15)) { r[15] = PC + ((uint32_t)(int32_t)(int8_t)op << 1); cyc++; }
            return;
        }
        break;
    case 0x1C: r[15] = PC + (uint32_t)((int32_t)(op << 21) >> 20); cyc++; return;
    case 0x1E: case 0x1F: {                                                 /* 32-bit: BL, MSR, MRS, the barriers */
        uint32_t lo = mem_read(pc + 2, 2);
        r[15] = pc + 4;
        if (off < sizeof flash) cpu_seen[(off >> 1) + 1] = 1;
        if ((op & 0xF800) == 0xF000 && (lo & 0xD000) == 0xD000) {
            uint32_t s = (op >> 10) & 1, i1 = !(((lo >> 13) & 1) ^ s), i2 = !(((lo >> 11) & 1) ^ s);
            uint32_t d = (op & 0x3FF) << 12 | (lo & 0x7FF) << 1 | i2 << 22 | i1 << 23 | (s ? 0xFF000000u : 0);
            r[14] = (pc + 4) | 1;
            r[15] = pc + 4 + d;
            cyc += 2;
            return;
        }
        cyc += 2;
        if (op == 0xF3BF && (lo & 0xFF00) == 0x8F00) return;                /* DSB DMB ISB */
        if ((op & 0xFFF0) == 0xF380) {
            uint32_t v = r[op & 15];
            switch (lo & 0xFF) {
            case 0: cpu.n = v >> 31; cpu.z = (v >> 30) & 1; cpu.c = (v >> 29) & 1; cpu.v = (v >> 28) & 1; return;
            case 8: r[13] = v & ~3u; return;
            case 16: cpu.primask = v & 1; look = 1; return;
            }
        }
        if (op == 0xF3EF) {
            unsigned d = (lo >> 8) & 15;
            switch (lo & 0xFF) {
            case 0: r[d] = xpsr() & 0xF0000000u; return;
            case 3: r[d] = xpsr() & 0xF000003Fu; return;
            case 5: r[d] = cpu.ipsr; return;
            case 8: r[d] = r[13]; return;
            case 16: r[d] = cpu.primask; return;
            }
        }
        break;
    }
    }
    hardfault("undefined instruction", op);
}
