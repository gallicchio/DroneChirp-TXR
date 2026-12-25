/* chip.c - the STM32G071's peripherals as far as the pod's firmware uses them, on the board's nets.
 *
 * Each register behaves as RM0444 describes it, in time; whatever the firmware may not do is a "fault" (chip_faults):
 * a register of a peripheral whose clock is off, a pin with the wrong alternate function, a clock faster than its pin's
 * edges, an ADC started before its regulator is up, a flash write without an erase, a register the model does not have.
 * Every pin leads to its net in KiCad's netlist (nets.h), and the net to the chip models of ../test/sim.c, which see the
 * levels, the bytes and the voltages that the pins really carry.  Nothing here is taken from src/target/hw_stm32.c.
 *
 * Not modelled: the analog side of the pins, the oscillators' tolerance, I2C2 as a slave, arbitration.  2026-12-24. */
#include <math.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "chip.h"
#include "config.h"
#include "i2c_slave_hw.h"
#include "sim.h"

uint8_t flash[0x20000], ram[0x9000];
unsigned chip_faults;
int chip_rom, chip_sysreset, chip_wdreset, chip_verbose = 1;
uint32_t chip_stretch_max, chip_scans, chip_spi_bytes, chip_i2c2_done, chip_i2c1_irqs;
int chip_sda_stuck;                     /* the sensor bus: a part holds SDA until it has seen this many clocks */
int chip_scl_pulses;
int chip_i2c2_nack;                     /* the next write of two bytes or more is refused at its first data byte */
double chip_lsi_hz = 32000.0;

static char seen_fault[64][120];
void chip_fault(const char *fmt, ...)
{
    char b[120];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(b, sizeof b, fmt, ap);
    va_end(ap);
    chip_faults++;
    for (int i = 0; i < 64; i++) {
        if (!strcmp(seen_fault[i], b))
            return;
        if (!seen_fault[i][0]) {
            strcpy(seen_fault[i], b);
            if (chip_verbose)
                fprintf(stderr, "    emu: %s (pc %08X, %.3f ms)\n", b, cpu.cur, cyc / 16000.0);
            return;
        }
    }
}
void chip_faults_clear(void) { chip_faults = 0; memset(seen_fault, 0, sizeof seen_fault); }
void cpu_fault(const char *what, uint32_t a) { chip_fault("%s: %08X", what, a); }

#define NEVER UINT64_MAX
static int resched;                     /* a register was written: something may be due sooner */
static uint64_t us_cyc(double us) { return (uint64_t)(us * 16.0); }

/* ---- the pins and their nets ---------------------------------------------------------------------------------- */
typedef struct { int port, pin; const char *net; int rest; } net_t;
static const net_t nets[] = {
#include "emu_nets.h"
};
#define NNETS ((int)(sizeof nets / sizeof nets[0]))
static const net_t *at[6][16];
static struct { uint32_t moder, otyper, ospeedr, pupdr, odr, afr[2]; } gp[6];
static const char *const fn_net[PIN_COUNT] = {
    [PIN_FF_EN_A] = "FF_EN_A", [PIN_FF_EN_B] = "FF_EN_B", [PIN_PLL_CE] = "PLL_CE", [PIN_PLL_SYNC] = "PLL_SYNC",
    [PIN_PLL_SYSREFREQ] = "PLL_SYSREFREQ", [PIN_PLL_CSB] = "PLL_CSB", [PIN_ATTA_LE] = "ATTA_LE",
    [PIN_ATTB_LE] = "ATTB_LE", [PIN_LED_LOCK] = "LED_LOCK", [PIN_ALERT_N] = "S_ALERT_N", [PIN_REF_FILTA] = "REF_FILTA",
    [PIN_BAND_A_V1] = "BAND_A_V1", [PIN_BAND_A_V2] = "BAND_A_V2", [PIN_BAND_B_V1] = "BAND_B_V1",
    [PIN_BAND_B_V2] = "BAND_B_V2", [PIN_HEAT_ARM] = "HEAT_ARM",
};
static int driven[PIN_COUNT];           /* the level last handed to the board's models */
static int refbuf_was;

static int fn_of(const char *net)
{
    for (int i = 0; i < PIN_COUNT; i++)
        if (fn_net[i] && !strcmp(fn_net[i], net))
            return i;
    return -1;
}
static int find(const char *net, int *port, int *pin)
{
    for (int i = 0; i < NNETS; i++)
        if (!strcmp(nets[i].net, net)) { *port = nets[i].port; *pin = nets[i].pin; return 1; }
    return 0;
}
static int mode(int p, int n) { return (gp[p].moder >> (2 * n)) & 3; }
static int af(int p, int n) { return mode(p, n) == 2 ? (int)(gp[p].afr[n >> 3] >> (4 * (n & 7))) & 15 : -1; }
static int speed(int p, int n) { return (gp[p].ospeedr >> (2 * n)) & 3; }
static int od(int p, int n) { return (gp[p].otyper >> n) & 1; }
static int pull(int p, int n) { return (gp[p].pupdr >> (2 * n)) & 3; }

/* what the pin itself does: 0, 1 or -1 (released) */
static int drive(int p, int n)
{
    if (mode(p, n) != 1)
        return -1;
    int v = (gp[p].odr >> n) & 1;
    return v && od(p, n) ? -1 : v;
}

static int sda_low(void) { return chip_sda_stuck > 0; }

static int net_level(int p, int n)
{
    int d = drive(p, n);
    const char *net = at[p][n] ? at[p][n]->net : "";
    if (!strcmp(net, "PLL_MUXOUT")) return hw_pll_muxout();
    if (!strcmp(net, "TX_EN_3V3")) return hw_tx_en();
    if (!strcmp(net, "THERM_N")) return hw_therm_n();
    if (!strcmp(net, "SNS_SDA") && sda_low()) return 0;
    if (d >= 0)
        return d;
    if (at[p][n] && at[p][n]->rest >= 0)
        return at[p][n]->rest;
    return pull(p, n) == 1;
}

static struct { uint32_t cr1, cr2; int tx_n, rx_n; uint8_t tx[4], shifting; uint64_t done; int busy, ovr; } spi;

static int spi_pins(void)
{
    int p, n, q, m;
    return find("SPI_SCK", &p, &n) && find("SPI_MOSI", &q, &m) && p == 3 && n == 1 && q == 1 && m == 15 &&
           af(p, n) == 1 && af(q, m) == 0;           /* DS12232 table 13-16: PD1 AF1 SPI2_SCK, PB15 AF0 SPI2_MOSI */
}

static void timers_out(void);
static int spi_on_was;
static int scl_was = 1;

static void pins_changed(void)
{
    static int inside;
    if (inside)
        return;
    inside = 1;
    /* the SPI counts as driven when the chip select and both lines are */
    int p, n, on = 0;
    if (find("PLL_CSB", &p, &n))
        on = mode(p, n) == 1 && spi_pins() && (spi.cr1 & 0x40);
    if (on != spi_on_was && !on) { hw_spi_enable(0); spi_on_was = on; }
    for (int i = 0; i < NNETS; i++) {
        int f = fn_of(nets[i].net);
        if (f < 0)
            continue;
        int d = drive(nets[i].port, nets[i].pin);
        int lv = d >= 0 ? d : f == PIN_LED_LOCK || nets[i].rest < 0 ? (f == PIN_LED_LOCK ? LED_LEVEL(0) : 0) : nets[i].rest;
        if (f == PIN_PLL_CSB && !(on || spi_on_was) && d < 0)
            continue;                           /* released: on its pull-up to the PLL's own rail; the model leaves it */
        if (lv != driven[f]) {
            driven[f] = lv;
            hw_pin_write((out_pin_t)f, lv);
        }
    }
    if (on != spi_on_was) { hw_spi_enable(1); spi_on_was = on; }
    if (find("REFBUF_SEL", &p, &n)) {
        int d = drive(p, n), rb = d < 0 ? REFBUF_HIZ : d;
        if (d < 0 && (pull(p, n) || mode(p, n) != 3))
            chip_fault("REFBUF_SEL is released with a pull or an input buffer on it");
        if (rb != refbuf_was) { refbuf_was = rb; hw_refbuf_sel(rb); }
    }
    if (find("SNS_SCL", &p, &n)) {
        int s = net_level(p, n);
        if (s && !scl_was) {
            chip_scl_pulses++;
            if (chip_sda_stuck > 0) chip_sda_stuck--;
        }
        scl_was = s;
        if (mode(p, n) == 1 && !od(p, n)) chip_fault("SNS_SCL driven push-pull");
    }
    if (find("SNS_SDA", &p, &n) && mode(p, n) == 1 && !od(p, n)) chip_fault("SNS_SDA driven push-pull");
    if (find("S_ALERT_N", &p, &n) && mode(p, n) == 1 && !od(p, n)) chip_fault("S_ALERT_N driven push-pull");
    timers_out();
    inside = 0;
}

/* ---- RCC -------------------------------------------------------------------------------------------------------- */
static struct { uint32_t iopen, ahben, apb1, apb2, csr, other[32]; } rcc;

/* ---- SPI2 ------------------------------------------------------------------------------------------------------- */
static uint64_t spi_byte_cyc(void) { return 8u * (2u << ((spi.cr1 >> 3) & 7)); }
static void spi_start(void)
{
    if (spi.busy || !spi.tx_n || !(spi.cr1 & 0x40))
        return;
    spi.shifting = spi.tx[0];
    memmove(spi.tx, spi.tx + 1, 3);
    spi.tx_n--;
    spi.busy = 1;
    spi.done = cyc + spi_byte_cyc();
    int p, n;
    static const double edge_ns[4] = { 100.0, 30.0, 12.0, 6.0 };     /* DS12232 table 53, 50 pF, 1.6-2.7 V..3.6 V: the slow end */
    double half = spi_byte_cyc() / 16.0 / 16.0 * 1000.0;
    if (!spi_pins())
        chip_fault("SPI2 sends while SCK or MOSI is not on it");
    if (!(spi.cr1 & 4) || (spi.cr1 & 3) != 0 || (spi.cr1 & 0x80))
        chip_fault("SPI2 is not a master in mode 0, MSB first: CR1 %04X", spi.cr1);
    if (find("SPI_SCK", &p, &n) && edge_ns[speed(p, n)] > half / 2)
        chip_fault("SPI_SCK: edges of %.0f ns in a half period of %.1f ns", edge_ns[speed(p, n)], half);
    if (find("SPI_MOSI", &p, &n) && edge_ns[speed(p, n)] > half / 2)
        chip_fault("SPI_MOSI: edges of %.0f ns in a half period of %.1f ns", edge_ns[speed(p, n)], half);
}
static void spi_done(void)
{
    uint8_t b = spi.shifting;
    uint64_t t = sim_us;
    spi.busy = 0;
    chip_spi_bytes++;
    hw_spi_write(&b, 1);                        /* the chips on the lines shift it in */
    sim_us = t;                                 /* time is the processor's here */
    if (spi.rx_n < 4) spi.rx_n++; else spi.ovr = 1;
    spi_start();
}
static uint32_t spi_sr(void)
{
    uint32_t fr = spi.rx_n == 0 ? 0 : spi.rx_n == 1 ? 1 : spi.rx_n < 4 ? 2 : 3;
    uint32_t ft = spi.tx_n == 0 ? 0 : spi.tx_n == 1 ? 1 : spi.tx_n < 4 ? 2 : 3;
    uint32_t rxne = (spi.cr2 >> 12) & 1 ? spi.rx_n >= 1 : spi.rx_n >= 2;
    return rxne | (spi.tx_n <= 2 ? 2u : 0) | (spi.ovr ? 0x40u : 0) | (spi.busy || spi.tx_n ? 0x80u : 0) | fr << 9 | ft << 11;
}

/* ---- I2C2: master ----------------------------------------------------------------------------------------------- */
enum { M_IDLE, M_START, M_ADDR, M_TXWAIT, M_TX, M_RX, M_RXHOLD, M_TC, M_STOP };
static struct {
    uint32_t cr1, cr2, timingr, isr;
    int st, wn, rn, ri, pos, rd, addr, hold;
    uint8_t w[260], r[260], txdr, shift, rxdr;
    int tx_full;
    uint64_t next;
} m2;
#define F_TXE 1u
#define F_TXIS 2u
#define F_RXNE 4u
#define F_NACK 0x10u
#define F_STOP 0x20u
#define F_TC 0x40u
#define F_BUSY 0x8000u

static double i2c_khz(uint32_t t, double *low_us)
{
    double presc = ((t >> 28) & 15) + 1, l = (t & 255) + 1, h = ((t >> 8) & 255) + 1;
    *low_us = presc * l / 16.0;
    return 16000.0 / (presc * (l + h) + 4.0);           /* RM0444: tSYNC1 + tSYNC2 at least 4 clocks, no rise time */
}
static uint64_t m2_bit(void) { double l; return (uint64_t)(16000.0 / i2c_khz(m2.timingr, &l)); }

static int m2_pins(void)
{
    int p, n, q, m;
    return find("SNS_SCL", &p, &n) && find("SNS_SDA", &q, &m) && p == 1 && n == 13 && q == 1 && m == 14 &&
           af(p, n) == 6 && af(q, m) == 6 && od(p, n) && od(q, m);
}

static int board_i2c2(const uint8_t *w, int wn, uint8_t *r, int rn)
{
    int s;
    hw_i2c2_start((uint8_t)m2.addr, w, (uint8_t)wn, r, (uint8_t)rn);
    for (int i = 0; i < 100 && (s = hw_i2c2_poll()) == I2CM_BUSY; i++) { }
    return s;
}
static int board_i2c2_present(void)
{
    uint32_t a = sim_i2c2_overlaps, b = sim_i2c2_transactions;
    uint8_t cmd = 0x06, d[2];
    (void)cmd;
    int s = board_i2c2(d, 0, d, 0);
    sim_i2c2_overlaps = a; sim_i2c2_transactions = b;
    return m2.addr == 0 ? 1 : s == I2CM_DONE;
}

static void m2_nack(void)
{
    m2.isr |= F_NACK;
    m2.st = M_STOP;
    m2.next = cyc + m2_bit();
}

static void m2_begin(uint32_t cr2)
{
    double low, khz = i2c_khz(m2.timingr, &low);
    if (khz > 110.0 || low < 4.7)                       /* ST's own standard-mode setting comes to 108 before the rise time */
        chip_fault("I2C2 at %.0f kHz, SCL low %.1f us: not the standard mode", khz, low);
    if (!m2_pins())
        chip_fault("I2C2 starts while SNS_SCL or SNS_SDA is not on it as an open drain");
    if (sda_low()) {                                    /* no START on a held bus */
        m2.isr |= F_BUSY;
        m2.st = M_IDLE; m2.next = NEVER;
        return;
    }
    uint64_t slow = 0;                                  /* sim.h's slow transactions: a part that holds SCL, once */
    if (m2.st != M_TC) {
        slow = env.i2c2_busy_polls > 1 ? (uint64_t)(env.i2c2_busy_polls - 1) * 16000u : 0;
        if (m2.st != M_IDLE)
            chip_fault("I2C2: START while a transfer is under way");
        m2.wn = 0;
        if (m2.tx_full) chip_fault("I2C2: a START while TXDR still holds a byte of the transfer before");
        m2.hold = env.i2c2_busy_polls > 50;             /* sim.h's way to say: this one never ends */
    }
    m2.isr &= ~F_TC;
    m2.isr |= F_BUSY;
    m2.addr = (cr2 >> 1) & 0x7F;
    m2.rd = (cr2 >> 10) & 1;
    m2.pos = 0;
    m2.st = M_ADDR;
    m2.next = m2.hold ? NEVER : cyc + 11 * m2_bit() + slow;
}

static void m2_load(void)                               /* TXDR into the shift register, or ask for a byte */
{
    if (m2.tx_full) {
        m2.shift = m2.txdr;
        m2.tx_full = 0;
        m2.st = M_TX;
        m2.next = cyc + 9 * m2_bit();
        if (m2.pos + 1 < (int)((m2.cr2 >> 16) & 255))
            m2.isr |= F_TXIS;
    } else {
        m2.st = M_TXWAIT;
        m2.isr |= F_TXIS;
        m2.next = NEVER;
    }
}

static void m2_end(int data_nack)
{
    if (data_nack) { m2_nack(); return; }
    if ((m2.cr2 >> 25) & 1) { m2.st = M_STOP; m2.next = cyc + m2_bit(); }
    else { m2.st = M_TC; m2.isr |= F_TC; m2.next = NEVER; }
}

static void m2_event(void)
{
    int nbytes = (m2.cr2 >> 16) & 255;
    m2.next = NEVER;
    switch (m2.st) {
    case M_ADDR:
        if (!board_i2c2_present()) { m2_nack(); return; }
        if (!m2.rd) {
            if (nbytes) m2_load(); else m2_end(0);
            return;
        }
        if (board_i2c2(m2.w, m2.wn, m2.r, nbytes) != I2CM_DONE) { m2_nack(); return; }
        m2.st = M_RX;
        m2.next = cyc + 9 * m2_bit();
        return;
    case M_TX:
        if (chip_i2c2_nack && nbytes > 1 && m2.pos == 0) {
            chip_i2c2_nack = 0;
            m2.isr &= ~F_TXIS;
            m2_nack();                                  /* what is in TXDR stays there (RM0444: flushed by software) */
            return;
        }
        if (m2.wn < 256) m2.w[m2.wn++] = m2.shift;
        if (++m2.pos >= nbytes) {
            m2.isr &= ~F_TXIS;
            int bad = 0;
            if ((m2.cr2 >> 25) & 1)                     /* a write by itself: the part has all of it now */
                bad = board_i2c2(m2.w, m2.wn, NULL, 0) != I2CM_DONE;
            m2_end(bad);
        } else {
            m2_load();
        }
        return;
    case M_RX:
        if (m2.isr & F_RXNE) { m2.st = M_RXHOLD; return; }      /* SCL held until RXDR is read */
        m2.rxdr = m2.r[m2.pos];
        m2.isr |= F_RXNE;
        if (++m2.pos >= nbytes) m2_end(0);
        else m2.next = cyc + 9 * m2_bit();
        return;
    case M_STOP:
        m2.isr |= F_STOP;
        m2.isr &= ~(F_BUSY | F_TXIS);
        m2.st = M_IDLE;
        chip_i2c2_done++;
        return;
    default:
        return;
    }
}

static uint32_t m2_read(uint32_t o)
{
    switch (o) {
    case 0x00: return m2.cr1;
    case 0x04: return m2.cr2;
    case 0x10: return m2.timingr;
    case 0x18: return m2.isr | (m2.tx_full ? 0 : F_TXE);
    case 0x24:
        m2.isr &= ~F_RXNE;
        { uint32_t v = m2.rxdr; if (m2.st == M_RXHOLD) { m2.st = M_RX; m2.next = cyc + 1; resched = 1; } return v; }
    case 0x28: return m2.txdr;
    }
    chip_fault("I2C2 register %02X read", o);
    return 0;
}
static void m2_write(uint32_t o, uint32_t v)
{
    switch (o) {
    case 0x00:
        if ((m2.cr1 & 1) && !(v & 1)) {                 /* PE = 0: a software reset */
            m2.st = M_IDLE; m2.next = NEVER; m2.isr = 0; m2.tx_full = 0; m2.cr2 &= ~0x2000u;
        }
        m2.cr1 = v;
        return;
    case 0x04:
        m2.cr2 = v & ~0x2000u;
        if (v & 0x2000u) {
            if (!(m2.cr1 & 1)) chip_fault("I2C2: START with PE = 0");
            else m2_begin(v);
        }
        return;
    case 0x10:
        if (m2.cr1 & 1) chip_fault("I2C2: TIMINGR written with PE = 1");
        m2.timingr = v;
        return;
    case 0x18: if (v & 1) m2.tx_full = 0; return;
    case 0x1C: m2.isr &= ~(v & 0x3F38u); return;
    case 0x28:
        if (m2.tx_full) chip_fault("I2C2: TXDR written while full");
        m2.txdr = (uint8_t)v; m2.tx_full = 1; m2.isr &= ~F_TXIS;
        if (m2.st == M_TXWAIT) m2_load();
        return;
    }
    chip_fault("I2C2 register %02X written", o);
}

/* ---- I2C1: slave ------------------------------------------------------------------------------------------------ */
static struct { uint32_t cr1, oar1, timingr, isr; uint8_t txdr, rxdr; int tx_full, active; uint32_t errors; } s1;

static uint32_t s1_irq(void)
{
    uint32_t e = 0;
    if (!(s1.cr1 & 1)) return 0;
    if (s1.cr1 & 2) e |= I2CS_ISR_TXIS;
    if (s1.cr1 & 4) e |= I2CS_ISR_RXNE;
    if (s1.cr1 & 8) e |= I2CS_ISR_ADDR;
    if (s1.cr1 & 0x10) e |= I2CS_ISR_NACKF;
    if (s1.cr1 & 0x20) e |= I2CS_ISR_STOPF;
    if (s1.cr1 & 0x80) e |= I2CS_ISR_BERR | I2CS_ISR_ARLO | I2CS_ISR_OVR;
    return s1.isr & e;
}
static void s1_update(void)
{
    if ((s1.isr & I2CS_ISR_DIR) && !(s1.isr & (I2CS_ISR_ADDR | I2CS_ISR_NACKF | I2CS_ISR_STOPF)) && !s1.tx_full && s1.active)
        s1.isr |= I2CS_ISR_TXIS;
    cpu_pend(16 + 23, s1_irq() != 0);
}
static uint32_t s1_read(uint32_t o)
{
    switch (o) {
    case 0x00: return s1.cr1;
    case 0x08: return s1.oar1;
    case 0x10: return s1.timingr;
    case 0x18: return s1.isr | (s1.tx_full ? 0 : I2CS_ISR_TXE);
    case 0x24: s1.isr &= ~I2CS_ISR_RXNE; s1_update(); return s1.rxdr;
    }
    chip_fault("I2C1 register %02X read", o);
    return 0;
}
static void s1_write(uint32_t o, uint32_t v)
{
    switch (o) {
    case 0x00: s1.cr1 = v; if (!(v & 1)) { s1.isr = 0; s1.tx_full = 0; s1.active = 0; } break;
    case 0x08: s1.oar1 = v; break;
    case 0x10: if (s1.cr1 & 1) chip_fault("I2C1: TIMINGR written with PE = 1"); s1.timingr = v; break;
    case 0x18: if (v & 1) s1.tx_full = 0; break;
    case 0x1C: s1.isr &= ~(v & 0x3F38u); break;
    case 0x28:
        if (s1.tx_full) { s1.errors++; chip_fault("I2C1: TXDR written while full"); }
        s1.txdr = (uint8_t)v; s1.tx_full = 1; s1.isr &= ~I2CS_ISR_TXIS;
        break;
    default: chip_fault("I2C1 register %02X written", o);
    }
    s1_update();
}

/* the bus side, called by sim.c's bus_write() and bus_read() in place of i2c_slave_model.c */
static int s1_addr(void)
{
    int p, n, q, m;
    if (!(s1.cr1 & 1) || !(s1.oar1 & 0x8000u)) return 0;
    if (!(find("SZG_SCL", &p, &n) && find("SZG_SDA", &q, &m) && p == 1 && n == 6 && q == 1 && m == 7 &&
          af(p, n) == 6 && af(q, m) == 6 && od(p, n) && od(q, m))) {
        chip_fault("I2C1 is on while SZG_SCL or SZG_SDA is not on it as an open drain");
        return 0;
    }
    return (s1.oar1 >> 1) & 0x7F;
}
void i2cs_model_reset(void) { s1.active = 0; }
void i2cs_model_enable(uint8_t a) { (void)a; }
int i2cs_model_addr(void) { return s1_addr(); }
uint32_t i2cs_model_errors(void) { return s1.errors; }
uint32_t i2cs_isr_calls(void) { return chip_i2c1_irqs; }

static void s1_service(void)                            /* SCL is held until the handler has done its part */
{
    uint64_t t0 = cyc;
    s1_update();
    if (s1_irq()) chip_i2c1_irqs++;
    while (s1_irq() && cyc - t0 < 16000u * 30u && !chip_wdreset && !chip_sysreset)
        chip_run_cycles(1);
    uint32_t us = (uint32_t)((cyc - t0) / 16);
    if (us > chip_stretch_max) chip_stretch_max = us;
    if (s1_irq()) {
        s1.errors++;
        chip_fault("I2C1: the handler left ISR = %05X for 30 ms", s1.isr);
        s1.isr = 0;
        s1_update();
    }
}
int i2cs_start(uint8_t a, int read)
{
    if (!s1_addr() || a != s1_addr()) return 0;
    double low;
    i2c_khz(s1.timingr, &low);
    s1.isr |= I2CS_ISR_ADDR | (read ? I2CS_ISR_DIR : 0);
    if (!read) s1.isr &= ~I2CS_ISR_DIR;
    s1.active = 1;
    s1_service();
    s1_service();
    return 1;
}
int i2cs_write_byte(uint8_t b)
{
    s1_service();
    s1.rxdr = b;
    s1.isr |= I2CS_ISR_RXNE;
    s1_service();
    return 1;
}
uint8_t i2cs_read_byte(int ack)
{
    s1_service();
    if (!s1.tx_full) { s1.errors++; chip_fault("I2C1: no byte to send"); return 0xFF; }
    uint8_t v = s1.txdr;
    s1.tx_full = 0;
    s1_service();
    if (!ack) { s1.isr |= I2CS_ISR_NACKF; s1_service(); }
    return v;
}
void i2cs_stop(void)
{
    if (!s1.active) return;
    chip_run_cycles(160);                               /* the STOP comes a bit's time after the last acknowledge */
    s1.isr &= ~I2CS_ISR_TXIS;
    s1.isr |= I2CS_ISR_STOPF;
    s1.active = 0;
    s1_service();
    s1.isr &= ~I2CS_ISR_DIR;
}

/* ---- ADC1 and DMA1 channel 1 ------------------------------------------------------------------------------------ */
static struct {
    uint32_t cr, isr, cfgr1, cfgr2, smpr, chselr, ccr, dr;
    uint64_t next, vreg_on;
    int what, ch, dma_stopped;                          /* what: 1 calibration, 2 ready, 3 conversion, 4 CCRDY */
    uint16_t codes[ADC_NCH];
} adc;
static struct { uint32_t ccr, cndtr, cpar, cmar, isr, mux, left, ptr; } dma;

/* the function behind an analog pin, by its net */
static const struct { const char *net; int fn; } adc_nets[] = {
    { "R_GA", ADC_RGA }, { "VIO_MON", ADC_VIO }, { "DET_A_ADC", ADC_DET_A }, { "DET_B_ADC", ADC_DET_B },
    { "MON_5V", ADC_MON_5V }, { "HEAT4_I", ADC_HEAT4_I }, { "MON_2V5_CML", ADC_MON_2V5_CML }, { "HEAT1_I", ADC_HEAT1_I },
    { "HEAT2_I", ADC_HEAT2_I }, { "HEAT3_I", ADC_HEAT3_I },
};
static double adc_volt(int ch)                          /* as sim.c's 16-bit code */
{
    static const signed char port[12] = { 0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1 }, pin[12] = { 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 10 };
    if (ch == 13) return (adc.ccr >> 22) & 1 ? adc.codes[ADC_VREFINT] : 0;
    if (ch > 11) { chip_fault("ADC channel %d is not modelled", ch); return 0; }
    const net_t *n = at[(int)port[ch]][(int)pin[ch]];
    if (mode(port[ch], pin[ch]) != 3) chip_fault("ADC IN%d: %s is not in analog mode", ch, n->net);
    for (unsigned i = 0; i < sizeof adc_nets / sizeof adc_nets[0]; i++)
        if (!strcmp(adc_nets[i].net, n->net)) return adc.codes[adc_nets[i].fn];
    chip_fault("ADC IN%d converts %s", ch, n->net);
    return 0;
}
static double adc_clk_us(void)
{
    static const double div[4] = { 1, 2, 4, 1 };
    return div[adc.cfgr2 >> 30] / 16.0;
}
static uint64_t adc_conv_cyc(void)
{
    static const double smp[8] = { 1.5, 3.5, 7.5, 12.5, 19.5, 39.5, 79.5, 160.5 };
    int ratio = (adc.cfgr2 & 1) ? 2 << ((adc.cfgr2 >> 2) & 7) : 1;
    return us_cyc((smp[adc.smpr & 7] + 12.5) * ratio * adc_clk_us());
}
static int next_ch(int from) { for (int c = from; c < 19; c++) if ((adc.chselr >> c) & 1) return c; return -1; }

static void adc_event(void)
{
    adc.next = NEVER;
    if (adc.what == 1) { adc.cr &= ~0x80000000u; adc.isr |= 0x800u; return; }
    if (adc.what == 2) { adc.isr |= 1u; return; }
    if (adc.what == 4) { adc.isr |= 0x2000u; return; }
    uint16_t c[ADC_NCH];
    if (hw_adc_poll(c)) memcpy(adc.codes, c, sizeof c); /* the board's voltages now */
    double v = adc_volt(adc.ch);
    int ratio = (adc.cfgr2 & 1) ? 2 << ((adc.cfgr2 >> 2) & 7) : 1, sh = (adc.cfgr2 & 1) ? (adc.cfgr2 >> 5) & 15 : 0;
    if (adc.isr & 4) adc.isr |= 0x10;
    adc.dr = ((uint32_t)lround(v * ratio / 16.0) >> sh) & 0xFFFF;
    adc.isr |= 4;
    if ((adc.cfgr1 & 1) && !adc.dma_stopped && (dma.ccr & 1) && dma.mux == 5 && dma.left) {
        if (dma.cpar != 0x40012440u) chip_fault("DMA reads %08X, not the ADC's data register", dma.cpar);
        if (((dma.ccr >> 10) & 3) != 1 || ((dma.ccr >> 8) & 3) != 1 || !(dma.ccr & 0x80) || (dma.ccr & 0x10))
            chip_fault("DMA channel 1 is not 16 bits from the peripheral to rising memory: CCR %04X", dma.ccr);
        mem_write(dma.ptr, adc.dr, 2);
        dma.ptr += 2;
        adc.isr &= ~4u;
        if (!--dma.left) {
            dma.isr |= 3;
            chip_scans++;
            if (!(adc.cfgr1 & 2)) adc.dma_stopped = 1;  /* one-shot: no more requests, a new ADSTART or not (RM0444) */
        }
    }
    int n = next_ch(adc.ch + 1);
    if (n >= 0) { adc.ch = n; adc.next = cyc + adc_conv_cyc(); }
    else { adc.isr |= 8; adc.cr &= ~4u; }
}

static uint32_t adc_read(uint32_t o)
{
    switch (o) {
    case 0x00: return adc.isr;
    case 0x04: return 0;
    case 0x08: return adc.cr;
    case 0x0C: return adc.cfgr1;
    case 0x10: return adc.cfgr2;
    case 0x14: return adc.smpr;
    case 0x28: return adc.chselr;
    case 0x40: adc.isr &= ~4u; return adc.dr;
    case 0x308: return adc.ccr;
    }
    chip_fault("ADC register %03X read", o);
    return 0;
}
static void adc_write(uint32_t o, uint32_t v)
{
    int run = (adc.cr >> 2) & 1;
    switch (o) {
    case 0x00: adc.isr &= ~v; return;
    case 0x08:
        if ((v & 0x10000000u) && !(adc.cr & 0x10000000u)) adc.vreg_on = cyc;
        if ((v & 0x80000000u) && !(adc.cr & 0x80000000u)) {
            if (!(adc.cr & 0x10000000u) || cyc - adc.vreg_on < us_cyc(20)) chip_fault("ADC calibrated before its regulator is up");
            if ((adc.cr & 1) || (adc.cfgr1 & 1)) chip_fault("ADC calibrated while enabled or with DMAEN");
            adc.what = 1; adc.next = cyc + us_cyc(82 * adc_clk_us());
        }
        if ((v & 1) && !(adc.cr & 1)) {
            if (adc.cr & 0x80000000u) chip_fault("ADC enabled during its calibration");
            adc.what = 2; adc.next = cyc + us_cyc(1);
        }
        if ((v & 4) && !run) {
            if (!(adc.isr & 1) && !(adc.cr & 1)) chip_fault("ADC started before it is enabled");
            adc.ch = next_ch(0);
            if (adc.ch < 0) chip_fault("ADC started with no channel");
            else { adc.what = 3; adc.next = cyc + adc_conv_cyc(); }
        }
        adc.cr = (v & 0x10000000u) | ((adc.cr | v) & 0x80000005u);
        return;
    case 0x0C:
        if (run) chip_fault("ADC CFGR1 written while converting");
        if (!(v & 1)) adc.dma_stopped = 0;
        adc.cfgr1 = v;
        return;
    case 0x10: if (adc.cr & 1) chip_fault("ADC CFGR2 written while enabled"); adc.cfgr2 = v; return;
    case 0x14: if (run) chip_fault("ADC SMPR written while converting"); adc.smpr = v; return;
    case 0x28:
        if (run) chip_fault("ADC CHSELR written while converting");
        adc.chselr = v; adc.what = 4; adc.next = cyc + us_cyc(0.5);
        return;
    case 0x308: adc.ccr = v; return;
    }
    chip_fault("ADC register %03X written", o);
}

/* ---- TIM1 (the heaters' PWM), TIM2 (the PPS) -------------------------------------------------------------------- */
static struct { uint32_t r[0x70 / 4]; } t1, t2;
static uint64_t t2_t0;
static uint32_t pps_seen;
static uint64_t pps_next;
static int pwm_was[4];
#define R1(o) t1.r[(o) / 4]
#define R2(o) t2.r[(o) / 4]

static void timers_out(void)
{
    static const char *const hn[4] = { "HEAT1_SET", "HEAT2_SET", "HEAT3_SET", "HEAT4_SET" };
    for (int k = 0; k < 4; k++) {
        int p, n, ch = -1;
        if (!find(hn[k], &p, &n)) continue;
        if (p == 0 && n >= 8 && n <= 11 && af(p, n) == 2) ch = n - 8;      /* DS12232: PA8-PA11 AF2 = TIM1_CH1-CH4 */
        double duty = 0;
        if (mode(p, n) == 1 && drive(p, n) == 1) duty = 1;
        if (ch >= 0) {
            uint32_t m = (ch < 2 ? R1(0x18) >> (8 * ch) : R1(0x1C) >> (8 * (ch - 2))) & 0xFF;
            int on = (R1(0) & 1) && (R1(0x44) >> 15 & 1) && (R1(0x20) >> (4 * ch) & 1) && (m & 3) == 0 && (m & 0x70) == 0x60;
            if (on) duty = R1(0x2C) ? (double)R1(0x34 + 4 * (uint32_t)ch) / (R1(0x2C) + 1.0) : 0;
            if (duty > 1) duty = 1;
            if (speed(p, n) == 0) chip_fault("%s: edges of 100 ns into a gate that wants 10 ns/V", hn[k]);
        }
        int c = (int)lround(duty * (HEATER_PWM_TOP + 1.0));
        if (c > (int)HEATER_PWM_TOP) c = (int)HEATER_PWM_TOP;
        if (c != pwm_was[k]) { pwm_was[k] = c; hw_heater_pwm(k, (uint16_t)c); }
    }
}
static uint32_t t2_cnt(void) { return (R2(0) & 1) ? (uint32_t)((cyc - t2_t0) / (R2(0x28) + 1)) : R2(0x24); }
static void t2_irq(void) { cpu_pend(16 + 15, (R2(0x10) & R2(0x0C) & 0x5F) != 0); }
static void pps_edge(void)
{
    int p, n;
    if (!find("PPS_3V3", &p, &n)) return;
    if (!(p == 0 && n == 15 && af(p, n) == 2) || !(R2(0) & 1) || !(R2(0x20) & 1) || (R2(0x18) & 3) != 1 || (R2(0x20) & 2))
        return;                                         /* nobody listens: the test sees that the count stands still */
    R2(0x34) = t2_cnt();
    R2(0x10) |= (R2(0x10) & 2) ? 0x202 : 2;
    t2_irq();
}

/* ---- the watchdog, the flash ------------------------------------------------------------------------------------ */
static struct { int on, open; uint32_t pr, rlr; uint64_t t0; } wd;
static uint64_t wd_next(void)
{
    return wd.on ? wd.t0 + (uint64_t)((wd.rlr + 1.0) * (4 << (wd.pr & 7)) / chip_lsi_hz * 16e6) : NEVER;
}
double chip_watchdog_ms(void) { return wd.on ? (double)(wd_next() - wd.t0) / 16000.0 : 0; }

static struct { uint32_t acr, sr, cr; int key, wrote; uint64_t busy; uint32_t lo, lo_at; } fl;
static void fl_stall(double us) { cyc += us_cyc(us); }          /* the code runs from the same bank: it waits */
static void fl_write(uint32_t a, uint32_t v, int size)
{
    uint32_t o = a - 0x08000000u;
    if (!(fl.cr & 1) || (fl.cr >> 31)) { chip_fault("flash written without PG or while locked: %08X", a); fl.sr |= 0x80; return; }
    if (size != 4) { chip_fault("flash written in %d bytes", size); fl.sr |= 0x40; return; }
    if (!(o & 4)) { fl.lo = v; fl.lo_at = o; return; }
    if (fl.lo_at != o - 4) { chip_fault("flash: the second word does not follow the first"); fl.sr |= 0x80; return; }
    for (uint32_t i = 0; i < 8; i++)
        if (flash[o - 4 + i] != 0xFF) { chip_fault("flash programmed where it is not erased: %08X", a); fl.sr |= 8; return; }
    memcpy(flash + o - 4, &fl.lo, 4);
    memcpy(flash + o, &v, 4);
    fl.wrote = 1;
    fl_stall(85);
}
static void fl_reg(uint32_t o, uint32_t v)
{
    switch (o) {
    case 0x00: fl.acr = v; return;
    case 0x08:
        if (v == 0x45670123u && fl.key == 0) fl.key = 1;
        else if (v == 0xCDEF89ABu && fl.key == 1) { fl.key = 0; fl.cr &= ~0x80000000u; }
        else chip_fault("flash key %08X out of order", v);
        return;
    case 0x10: fl.sr &= ~v; return;
    case 0x14:
        if (fl.cr >> 31) { chip_fault("flash CR written while locked"); return; }
        fl.cr = v & ~0x10000u;
        if ((v & 0x10000u) && (v & 2)) {
            uint32_t page = (v >> 3) & 0x7F;
            if (page != 63) chip_fault("flash page %u erased: the program's", page);
            else memset(flash + page * 2048, 0xFF, 2048);
            fl.wrote = 1;
            fl_stall(22000);
        }
        if ((v >> 31) && fl.wrote) { fl.wrote = 0; hw_cal_save(flash + 63 * 2048, 128); }
        return;
    }
    chip_fault("flash register %02X written", o);
}

/* ---- the address map -------------------------------------------------------------------------------------------- */
static int clock_on(uint32_t base)
{
    switch (base) {
    case 0x50000000u: return rcc.iopen & 1;
    case 0x50000400u: return (rcc.iopen >> 1) & 1;
    case 0x50000800u: return (rcc.iopen >> 2) & 1;
    case 0x50000C00u: return (rcc.iopen >> 3) & 1;
    case 0x50001400u: return (rcc.iopen >> 5) & 1;
    case 0x40000000u: return rcc.apb1 & 1;
    case 0x40003800u: return (rcc.apb1 >> 14) & 1;
    case 0x40005400u: return (rcc.apb1 >> 21) & 1;
    case 0x40005800u: return (rcc.apb1 >> 22) & 1;
    case 0x40015800u: return (rcc.apb1 >> 27) & 1;
    case 0x40010000u: return rcc.apb2 & 1;
    case 0x40012C00u: return (rcc.apb2 >> 11) & 1;
    case 0x40012400u: return (rcc.apb2 >> 20) & 1;
    case 0x40020000u: case 0x40020800u: return rcc.ahben & 1;
    case 0x40021000u: case 0x40022000u: case 0x40003000u: return 1;
    }
    return -1;
}
static uint32_t syscfg[4], dbg[8];

static uint32_t per_read(uint32_t a)
{
    uint32_t base = a & ~0x3FFu, o = a & 0x3FF;
    int c = clock_on(base);
    if (c < 0) { chip_fault("read of a peripheral that the model does not have: %08X", a); return 0; }
    if (!c) { chip_fault("read of %08X with its clock off", a); return 0; }
    chip_sync();
    if (base >= 0x50000000u) {
        int p = (int)((base - 0x50000000u) >> 10);
        switch (o) {
        case 0x00: return gp[p].moder;
        case 0x04: return gp[p].otyper;
        case 0x08: return gp[p].ospeedr;
        case 0x0C: return gp[p].pupdr;
        case 0x10: { uint32_t v = 0; for (int n = 0; n < 16; n++) if (at[p][n] && mode(p, n) != 3 && net_level(p, n)) v |= 1u << n; return v; }
        case 0x14: return gp[p].odr;
        case 0x20: case 0x24: return gp[p].afr[(o - 0x20) / 4];
        }
    }
    switch (base) {
    case 0x40000000u: if (o == 0x24) return t2_cnt(); if (o == 0x34) { R2(0x10) &= ~2u; t2_irq(); } if (o < 0x70) return R2(o); break;
    case 0x40012C00u: if (o < 0x70) return R1(o); break;
    case 0x40003000u: if (o == 0xC) return 0; if (o == 4) return wd.pr; if (o == 8) return wd.rlr; break;
    case 0x40003800u:
        if (o == 0) return spi.cr1;
        if (o == 4) return spi.cr2;
        if (o == 8) return spi_sr();
        if (o == 12) { if (spi.rx_n) spi.rx_n--; return 0xFF; }
        break;
    case 0x40005400u: return s1_read(o);
    case 0x40005800u: return m2_read(o);
    case 0x40015800u: if (o < 32) return dbg[o / 4]; break;
    case 0x40010000u: if (o == 0) return syscfg[0]; break;
    case 0x40012400u: return adc_read(o);
    case 0x40020000u:
        if (o == 0) return dma.isr;
        if (o == 8) return dma.ccr;
        if (o == 0xC) return dma.left;
        break;
    case 0x40021000u:
        if (o == 0x34) return rcc.iopen;
        if (o == 0x38) return rcc.ahben;
        if (o == 0x3C) return rcc.apb1;
        if (o == 0x40) return rcc.apb2;
        if (o == 0x60) return rcc.csr;
        break;
    case 0x40022000u:
        if (o == 0) return fl.acr;
        if (o == 0x10) return fl.sr;
        if (o == 0x14) return fl.cr;
        break;
    }
    chip_fault("read of a register that the model does not have: %08X", a);
    return 0;
}

static void per_write(uint32_t a, uint32_t v, int size)
{
    uint32_t base = a & ~0x3FFu, o = a & 0x3FF;
    int c = clock_on(base);
    if (c < 0) { chip_fault("write to a peripheral that the model does not have: %08X", a); return; }
    if (!c) { chip_fault("write to %08X with its clock off", a); return; }
    if (size != 4 && !(base == 0x40003800u && o == 12)) chip_fault("%d-byte write to %08X", size, a);
    chip_sync();
    resched = 1;
    if (base >= 0x50000000u) {
        int p = (int)((base - 0x50000000u) >> 10);
        switch (o) {
        case 0x00: gp[p].moder = v; break;
        case 0x04: gp[p].otyper = v; break;
        case 0x08: gp[p].ospeedr = v; break;
        case 0x0C: gp[p].pupdr = v; break;
        case 0x14: gp[p].odr = v & 0xFFFF; break;
        case 0x18: gp[p].odr = (gp[p].odr & ~(v >> 16)) | (v & 0xFFFF); break;
        case 0x20: case 0x24: gp[p].afr[(o - 0x20) / 4] = v; break;
        default: chip_fault("GPIO register %02X written", o);
        }
        if (p == 0 && ((gp[0].moder >> 26) & 15) != 10) chip_fault("SWDIO or SWCLK taken from the debugger");
        pins_changed();
        return;
    }
    switch (base) {
    case 0x40000000u:
        if (o == 0x10) { R2(0x10) &= v; t2_irq(); return; }
        if (o == 0 && (v & 1) && !(R2(0) & 1)) t2_t0 = cyc;
        if (o < 0x70) { R2(o) = v; t2_irq(); return; }
        break;
    case 0x40012C00u: if (o < 0x70) { R1(o) = v; timers_out(); return; } break;
    case 0x40003000u:
        if (o == 0) {
            wd.open = v == 0x5555u;
            if (v == 0xCCCCu) { wd.on = 1; wd.t0 = cyc; hw_watchdog_kick(); }
            else if (v == 0xAAAAu) { wd.t0 = cyc; hw_watchdog_kick(); }
            return;
        }
        if (!wd.open) chip_fault("the watchdog's PR or RLR written while locked");
        if (o == 4) { wd.pr = v; return; }
        if (o == 8) { wd.rlr = v & 0xFFF; if (v > 0xFFF) chip_fault("watchdog reload %u: 12 bits", v); return; }
        break;
    case 0x40003800u:
        if (o == 0) { spi.cr1 = v; if (!(v & 0x40) && spi.busy) chip_fault("SPI2 switched off while it sends"); spi_start(); pins_changed(); return; }
        if (o == 4) { spi.cr2 = v; return; }
        if (o == 12) {
            if (size != 1 || ((spi.cr2 >> 8) & 15) != 7) chip_fault("SPI2: %d-byte write, CR2 %04X", size, spi.cr2);
            if (!(spi.cr1 & 0x40)) chip_fault("SPI2 written while it is off");
            if (spi.tx_n > 3) chip_fault("SPI2: transmit FIFO overrun"); else spi.tx[spi.tx_n++] = (uint8_t)v;
            spi_start();
            return;
        }
        break;
    case 0x40005400u: s1_write(o, v); return;
    case 0x40005800u: m2_write(o, v); return;
    case 0x40015800u: if (o < 32) { dbg[o / 4] = v; return; } break;
    case 0x40010000u: if (o == 0) { syscfg[0] = v; return; } break;
    case 0x40012400u: adc_write(o, v); return;
    case 0x40020000u:
        if (o == 4) { if (v & 1) dma.isr &= ~0xFu; dma.isr &= ~(v & 0xFu); return; }
        if (o == 8) { if ((v & 1) && !(dma.ccr & 1)) { dma.left = dma.cndtr; dma.ptr = dma.cmar; } dma.ccr = v; return; }
        if (o >= 0xC && o <= 0x14 && (dma.ccr & 1)) chip_fault("DMA channel 1 written while enabled");
        if (o == 0xC) { dma.cndtr = v; return; }
        if (o == 0x10) { dma.cpar = v; return; }
        if (o == 0x14) { dma.cmar = v; return; }
        break;
    case 0x40020800u: if (o == 0) { dma.mux = v & 0x3F; return; } break;
    case 0x40021000u:
        if (o == 0x34) { rcc.iopen = v; return; }
        if (o == 0x38) { rcc.ahben = v; return; }
        if (o == 0x3C) { rcc.apb1 = v; return; }
        if (o == 0x40) { rcc.apb2 = v; return; }
        if (o == 0x60) { if (v & (1u << 23)) rcc.csr &= 0x00FFFFFFu; return; }
        break;
    case 0x40022000u: fl_reg(o, v); return;
    }
    chip_fault("write to a register that the model does not have: %08X", a);
}

uint32_t mem_read(uint32_t a, int size)
{
    const uint8_t *m = NULL;
    uint32_t v = 0;
    if (a - 0x20000000u < sizeof ram) m = ram + (a - 0x20000000u);
    else if (a - 0x08000000u < sizeof flash) m = flash + (a - 0x08000000u);
    else if (a < sizeof flash) m = flash + a;
    if (m) { memcpy(&v, m, (size_t)size); return v; }
    if (a >= 0xE0000000u) return cpu_ppb_read(a);
    if (a >= 0x40000000u && a < 0x60000000u) return per_read(a & ~3u) >> (8 * (a & 3));
    if (a >= 0x1FFF7590u && a < 0x1FFF759Cu) { uint32_t u[3]; hw_uid(u); return u[(a - 0x1FFF7590u) / 4]; }
    if (a == 0x1FFF75AAu) return hw_vrefint_cal();
    if (a == 0x1FFF0000u) return 0x20002000u;           /* the ROM: its stack, its start */
    if (a == 0x1FFF0004u) return 0x1FFF0101u;
    if (a == 0x1FFF0100u) { chip_rom = 1; return 0xE7FEu; }     /* b . */
    chip_fault("read of nothing: %08X", a);
    return 0;
}
void mem_write(uint32_t a, uint32_t v, int size)
{
    if (a - 0x20000000u < sizeof ram) { memcpy(ram + (a - 0x20000000u), &v, (size_t)size); return; }
    if (a >= 0xE0000000u) { cpu_ppb_write(a, v); return; }
    if (a >= 0x40000000u && a < 0x60000000u) { per_write(a, v, size); return; }
    if (a - 0x08000000u < sizeof flash) { fl_write(a, v, size); return; }
    chip_fault("write to nothing: %08X", a);
}
void cpu_sysreset(void) { chip_sysreset = 1; }

/* ---- time ------------------------------------------------------------------------------------------------------- */
static uint64_t us0_cyc, us0;                           /* sim_us = us0 + (cyc - us0_cyc) / 16 */
void chip_time_base(void) { us0 = sim_us; us0_cyc = cyc; }
void chip_sync(void)
{
    uint64_t t = us0 + (cyc - us0_cyc) / 16;
    if (t > sim_us) sim_models_advance_us((uint32_t)(t - sim_us));
}

void chip_run_cycles(uint64_t n)
{
    uint64_t end = cyc + n;
    while (cyc < end && !chip_sysreset && !chip_wdreset) {
        chip_sync();
        chip_sample();
        if (env.pps_edges < pps_seen) pps_seen = env.pps_edges;
        if (env.pps_edges > pps_seen && cyc >= pps_next) { pps_seen++; pps_next = cyc + 1600; pps_edge(); }
        uint64_t e = cyc + 160;                         /* the board's models at least every 10 us */
        if (end < e) e = end;
        uint64_t t = cpu_systick_next(); if (t < e) e = t;
        if (spi.busy && spi.done < e) e = spi.done;
        if (m2.next < e) e = m2.next;
        if (adc.next < e) e = adc.next;
        t = wd_next(); if (t < e) e = t;
        resched = 0;
        do cpu_step(); while (cyc < e && !resched && !chip_sysreset);
        if (cyc >= cpu_systick_next()) cpu_systick_tick();
        while (spi.busy && cyc >= spi.done) spi_done();
        if (cyc >= m2.next) { chip_sync(); m2_event(); }
        if (cyc >= adc.next) { chip_sync(); adc_event(); }
        if (cyc >= wd_next()) chip_wdreset = 1;
    }
}

/* every register to its reset value; the RAM stays (a caller fills it for a power-on) */
void chip_reset(uint32_t csr_flags)
{
    memset(at, 0, sizeof at);
    for (int i = 0; i < NNETS; i++) at[nets[i].port][nets[i].pin] = &nets[i];
    memset(gp, 0, sizeof gp);
    gp[0].moder = 0xEBFFFFFFu; gp[0].ospeedr = 0x0C000000u; gp[0].pupdr = 0x24000000u;
    gp[1].moder = gp[2].moder = gp[3].moder = gp[4].moder = gp[5].moder = 0xFFFFFFFFu;
    memset(&spi, 0, sizeof spi); spi.cr2 = 0x700;
    memset(&m2, 0, sizeof m2); m2.next = NEVER;
    memset(&s1, 0, sizeof s1);
    memset(&adc, 0, sizeof adc); adc.next = NEVER;
    memset(&dma, 0, sizeof dma);
    memset(&t1, 0, sizeof t1); R1(0x2C) = 0xFFFF;
    memset(&t2, 0, sizeof t2); R2(0x2C) = 0xFFFFFFFFu;
    memset(&wd, 0, sizeof wd); wd.rlr = 0xFFF;
    uint32_t acr = fl.acr;
    memset(&fl, 0, sizeof fl); fl.cr = 0xC0000000u; fl.acr = 0x40600u | (acr & 0x10000u);
    uint32_t csr = (csr_flags & (1u << 27)) ? 0 : rcc.csr & 0xFE000000u;        /* the flags stay until RMVF or a power-on */
    memset(&rcc, 0, sizeof rcc); rcc.ahben = 0x100; rcc.csr = csr | csr_flags;
    memset(syscfg, 0, sizeof syscfg);
    memset(dbg, 0, sizeof dbg);
    memset(pwm_was, 0, sizeof pwm_was);
    for (int i = 0; i < PIN_COUNT; i++) driven[i] = sim_pin((out_pin_t)i);
    refbuf_was = sim_refbuf();
    spi_on_was = sim_spi_enabled();
    scl_was = 1;
    pps_seen = env.pps_edges;
    chip_rom = chip_sysreset = chip_wdreset = 0;
    cpu_reset(0x08000000u);
    pins_changed();
}
void chip_empty_flag(int on) { fl.acr = on ? 0x10000u : 0; }
int chip_empty(void) { return (fl.acr >> 16) & 1; }
int chip_quiet(void)                                    /* every pin and clock as after a reset: the ROM wants it so */
{
    int q = (rcc.iopen | rcc.apb1 | (rcc.apb2 & ~1u)) == 0 && !cpu_systick_on() && !cpu_irq_enabled(23) && !cpu_irq_enabled(15);
    for (int p = 1; p < 6; p++) q &= gp[p].moder == 0xFFFFFFFFu;
    return q;
}
