/* test_dna.c - the SYZYGY DNA protocol through the real I2C interrupt handler and the STM32 slave model, read the
 * way smartvio-brain.cpp reads (write() of the sub-address, STOP, read() of up to 32 bytes, STOP). */
#include <string.h>
#include "t.h"
#include "sim.h"
#include "app.h"
#include "dna.h"
#include "rga.h"
#include "szg_slave.h"
#include "gen/dna_image.h"

static const char *SERIAL = "4C4F543189ABCDEF00123456";  /* sim UID words 2, 1, 0 in hex */

static void expected_dna(uint8_t *out)
{
    memcpy(out, dna_image, DNA_IMAGE_LEN);
    memcpy(out + DNA_SERIAL_OFFSET, SERIAL, DNA_SERIAL_LEN);
}

/* smartvio-brain.cpp readMCU(): 32-byte chunks, each a sub-address write then a read */
static int read_mcu(uint8_t addr, uint16_t sub, uint8_t *data, int len)
{
    int cur = sub;
    while (len > 0) {
        int n = len > 32 ? 32 : len;
        uint8_t a[2] = { (uint8_t)(cur >> 8), (uint8_t)cur };
        if (bus_write(addr, a, 2) != 2 || bus_read(addr, data + (cur - sub), n) != n)
            return -1;
        cur += n;
        len -= n;
    }
    return 0;
}

static void t_address_and_detect(void)
{
    sim_boot();
    uint8_t z[2] = { 0, 0 };
    CHECK_EQ(bus_write(0x31, z, 2), -1);            /* nothing answers before R_GA has been read */
    sim_run_ms(30);
    CHECK_EQ(app_view()->i2c_addr, 0x31);
    CHECK_EQ(bus_write(0x31, z, 2), 2);             /* i2cDetect(): a two-byte write of 0x0000 is ACKed */
    CHECK_EQ(bus_write(0x30, z, 2), -1);
    CHECK_EQ(bus_write(0x32, z, 2), -1);
    CHECK_EQ(i2cs_model_errors(), 0);
}

static void t_fw_registers(void)
{
    uint8_t b[8];
    sim_boot();
    sim_run_ms(30);
    CHECK_EQ(pod_read(0x0000, b, 8), 8);
    CHECK_EQ(b[0], FW_VERSION_MAJOR);  CHECK_EQ(b[1], FW_VERSION_MINOR);   /* firmware 0.2 (rev B) */
    CHECK_EQ(FW_VERSION_MAJOR, 0);  CHECK_EQ(FW_VERSION_MINOR, 2);
    CHECK_EQ(b[2], 1);  CHECK_EQ(b[3], 1);          /* DNA spec 1.1 */
    CHECK_EQ((b[4] << 8) | b[5], 1024);
    CHECK_EQ(b[6], 0xFF);  CHECK_EQ(b[7], 0xFF);     /* reserved */
}

static void t_header_and_crc(void)
{
    uint8_t h[40];
    sim_boot();
    sim_run_ms(30);
    CHECK_EQ(read_mcu(0x31, 0x8000, h, 40), 0);
    CHECK_EQ(crc16_ccitt(h, 40), 0);                /* szgParsePortDNA()'s check */
    CHECK_EQ(h[0] | (h[1] << 8), DNA_IMAGE_LEN);
    CHECK_EQ(h[2] | (h[3] << 8), 40);
    /* the loads: each board's own image (tools/make_dna.py), covering sim/budget.py's draw for that board (the header's
     * DNA_BUDGET_*, from build/budget.json; the consistency audit, 2026-12-09) */
    CHECK_EQ(h[8] | (h[9] << 8), DNA_MAX_5V_MA);
    CHECK_EQ(h[10] | (h[11] << 8), DNA_MAX_3V3_MA);
    CHECK(DNA_MAX_5V_MA >= DNA_BUDGET_5V_MA);
    CHECK(DNA_MAX_3V3_MA >= DNA_BUDGET_3V3_MA);
#if POD_RC3
    CHECK_EQ(h[8] | (h[9] << 8), 1850);              /* 5 V: RC3 draws 1.81 A with groups 2-4 at 7.5 W */
    CHECK_EQ(h[10] | (h[11] << 8), 1600);            /* 3.3 V: RC3 draws 1.45 A with group 1 at 2.48 W; 1.6 A the bound */
#else
    CHECK_EQ(h[8] | (h[9] << 8), 1850);              /* 5 V: RC2.1 draws 1.84 A with the heaters at 7.5 W (sim/budget.py) */
    CHECK_EQ(h[10] | (h[11] << 8), 750);             /* 3.3 V: RC2.1, about 0.72 A */
#endif
    CHECK_EQ(h[12] | (h[13] << 8), 25);              /* VIO: round seven's SN65LVDS2, two TCA4307s and pull-ups, 24 mA worst case */
    CHECK_EQ(h[14] | (h[15] << 8), 0);               /* not LVDS, not double-wide, not TXR4 */
    CHECK_EQ(h[16] | (h[17] << 8), 330);            /* 3.30 V only */
    CHECK_EQ(h[18] | (h[19] << 8), 330);
    for (int i = 20; i < 32; i++)
        CHECK_EQ(h[i], 0);
    CHECK_EQ(h[32], 14); CHECK_EQ(h[33], 14); CHECK_EQ(h[34], 14); CHECK_EQ(h[35], 1); CHECK_EQ(h[36], 24);
}

static void t_full_image(void)
{
    uint8_t got[DNA_IMAGE_LEN], want[DNA_IMAGE_LEN];
    sim_boot();
    sim_run_ms(30);
    expected_dna(want);
    CHECK_EQ(read_mcu(0x31, 0x8000, got, DNA_IMAGE_LEN), 0);
    CHECK(memcmp(got, want, DNA_IMAGE_LEN) == 0);
    CHECK(memcmp(got + 40, "Gallicchio Lab", 14) == 0);
    CHECK(memcmp(got + 54, "DroneChirp-TXR", 14) == 0);
    CHECK(memcmp(got + DNA_SERIAL_OFFSET, SERIAL, 24) == 0);
    /* every read length 1..32 from many starting points matches the address space */
    for (int len = 1; len <= 32; len++) {
        for (int start = 0; start < DNA_IMAGE_LEN + 8; start += 7) {
            uint8_t b[32];
            CHECK_EQ(pod_read((uint16_t)(0x8000 + start), b, len), len);
            for (int i = 0; i < len; i++) {
                int o = start + i;
                CHECK_EQ(b[i], o < DNA_IMAGE_LEN ? want[o] : 0xFF);
            }
        }
    }
    CHECK_EQ(i2cs_model_errors(), 0);
}

static void t_pointer_rules(void)
{
    uint8_t want[DNA_IMAGE_LEN], b[16], c[16];
    sim_boot();
    sim_run_ms(30);
    expected_dna(want);
    /* consecutive reads continue from where the last one stopped: the byte the STM32 fetched ahead is not lost */
    CHECK_EQ(pod_read(0x8000, b, 5), 5);
    CHECK_EQ(bus_read(0x31, c, 5), 5);
    CHECK(memcmp(b, want, 5) == 0);
    CHECK(memcmp(c, want + 5, 5) == 0);
    /* a repeated-START read (write, Sr, read) */
    uint8_t a[2] = { 0x80, 0x28 };
    CHECK_EQ(bus_write_read(0x31, a, 2, b, 14), 14);
    CHECK(memcmp(b, "Gallicchio Lab", 14) == 0);
    CHECK_EQ(bus_read(0x31, c, 3), 3);               /* and the pointer carries on */
    CHECK(memcmp(c, "Dro", 3) == 0);
    /* a one-byte write is not a sub-address: ignored, the pointer stays */
    uint8_t one = 0x40;
    CHECK_EQ(bus_write(0x31, &one, 1), 1);
    CHECK_EQ(bus_read(0x31, c, 3), 3);
    CHECK(memcmp(c, "neC", 3) == 0);
    /* a long read (more than the spec's 32) keeps going */
    uint8_t big[DNA_IMAGE_LEN];
    CHECK_EQ(pod_read(0x8000, big, DNA_IMAGE_LEN), DNA_IMAGE_LEN);
    CHECK(memcmp(big, want, DNA_IMAGE_LEN) == 0);
    /* reserved space */
    CHECK_EQ(pod_read(0x9000, b, 4), 4);
    CHECK_EQ(b[0] & b[1] & b[2] & b[3], 0xFF);
    CHECK_EQ(pod_read(0x0300, b, 2), 2);
    CHECK_EQ(b[0] & b[1], 0xFF);
    CHECK_EQ(i2cs_model_errors(), 0);
}

static void t_dna_read_only(void)
{
    uint8_t junk[8] = { 1, 2, 3, 4, 5, 6, 7, 8 }, got[8];
    sim_boot();
    sim_run_ms(30);
    uint32_t ign = szg_slave_stats()->ignored_writes;
    CHECK_EQ(pod_write(0x8000, junk, 8), 8);           /* acknowledged ... */
    CHECK_EQ(szg_slave_stats()->ignored_writes, ign + 8);
    CHECK_EQ(pod_read(0x8000, got, 8), 8);              /* ... and dropped */
    CHECK(memcmp(got, dna_image, 8) == 0);
}

static void t_rga_table(void)
{
    static const int mv[16] = { 3147, 2944, 2740, 2548, 2341, 2135, 1926, 1734, 1535, 1341, 1137, 933, 738, 541,
                                342, 153 };
    for (int i = 0; i < 16; i++) {
        CHECK_EQ(rga_address((uint32_t)mv[i]), 0x30 + i);
        CHECK_EQ(rga_address((uint32_t)(mv[i] + 75)), 0x30 + i);
        CHECK_EQ(rga_address((uint32_t)(mv[i] - 75)), 0x30 + i);
        CHECK_EQ(rga_address((uint32_t)(mv[i] + 76)), 0);
        CHECK_EQ(rga_address((uint32_t)(mv[i] - 76)), 0);
    }
    CHECK_EQ(rga_address(3300), 0);                     /* no carrier pull-down */
    CHECK_EQ(rga_address(0), 0);
    /* a full boot at another address, and the ratiometric reading with +3V3 at its -5 % limit */
    sim_reset();
    env.rga_mv = 1137;
    env.vdda_mv = 3135;
    app_init();
    sim_run_ms(30);
    CHECK_EQ(app_view()->i2c_addr, 0x3A);
    /* no valid address: the slave never starts, and the fault is reported */
    sim_reset();
    env.rga_mv = 3300;
    app_init();
    sim_run_ms(100);
    CHECK_EQ(app_view()->i2c_addr, 0);
    CHECK(app_view()->faults & (1u << 8));
}

static void t_isr_is_short(void)
{
    /* each I2C event costs one pass of the handler: no waiting anywhere in the slave path */
    uint8_t b[32];
    sim_boot();
    sim_run_ms(30);
    uint32_t c0 = i2cs_isr_calls();
    CHECK_EQ(pod_read(0x8000, b, 32), 32);
    uint32_t calls = i2cs_isr_calls() - c0;
    /* write: ADDR + 2 RXNE + STOPF = 4; read: ADDR + 33 TXIS + NACKF + STOPF = 36 */
    CHECK(calls <= 40);
    /* and the main loop never holds the CPU long (the PLL's SPI burst is the longest) */
    sim_run_ms(500);
    CHECK(sim_max_poll_us < 2000);
}

TESTS(dna_tests) = {
    T(t_address_and_detect), T(t_fw_registers), T(t_header_and_crc), T(t_full_image), T(t_pointer_rules),
    T(t_dna_read_only), T(t_rga_table), T(t_isr_is_short), { 0, 0 },
};
