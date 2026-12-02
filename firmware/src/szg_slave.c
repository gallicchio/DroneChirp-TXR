/* szg_slave.c - the SYZYGY DNA protocol, independent of the I2C hardware.
 *
 * Pointer rules follow Opal Kelly's reference firmware (avr-dna-fw, syzygy_dna_fw.c): the first two bytes of a
 * write set the sub-address (high byte first) for both reading and writing; further bytes of that write go to
 * consecutive sub-addresses; a read returns consecutive bytes from the sub-address last set, advancing as it goes.
 * The pointer survives the STOP between a write and a read, which is how smartvio-brain.cpp reads (write() of the
 * sub-address, then read()).  Reads of any length work; the DNA spec asks for 1-32.
 *
 * Every written byte is acknowledged.  Bytes written outside the pod's registers, or rejected by them, are counted
 * and dropped (the DNA spec, 2.3, lets a pMCU NAK them; acknowledging keeps the STM32 out of its byte-control mode
 * and keeps smartvio-brain's write retries, 2000 of them on a NAK, from hammering the bus). */
#include "szg_slave.h"
#include "dna.h"
#include "regs.h"
#include "sensors.h"
#include "adc16.h"

enum { PH_IDLE, PH_SUB_HI, PH_SUB_LO, PH_DATA, PH_READ };

static volatile uint8_t phase;
static uint16_t rd_ptr, wr_ptr;
static uint8_t sub_hi;
static uint8_t staged;              /* this write touched the pod's registers */
static uint8_t snap[SZG_SNAPSHOT];
static uint8_t snap_n;              /* bytes of the current read served so far */
static uint16_t snap_base;
static szg_stats_t stats;

void szg_slave_init(void)
{
    phase = PH_IDLE;
    rd_ptr = wr_ptr = 0;
    staged = 0;
}

uint8_t szg_read_byte(uint16_t sub)
{
    if (sub < SZG_SUB_POD)
        return fwreg_read(sub);
    if (sub < SZG_SUB_POD + 0x100u)
        return regs_read_live((uint8_t)(sub - SZG_SUB_POD));
    if (sub >= SENS_SUB_BASE && sub < SENS_SUB_BASE + SENS_SIZE)
        return sensors_read_byte((uint16_t)(sub - SENS_SUB_BASE));     /* the sensors' block, read-only */
#ifdef SENS_ADC16
    if (sub >= ADC16_SUB_BASE && sub < ADC16_SUB_BASE + ADC16_SIZE)
        return adc16_read_byte((uint16_t)(sub - ADC16_SUB_BASE));      /* RC3's 16-bit converters, read-only */
#endif
    if (sub >= SZG_SUB_DNA && sub < SZG_SUB_DNA + 0x1000u)
        return dna_read((uint16_t)(sub - SZG_SUB_DNA));
    return 0xFF;
}

void szg_slave_begin(int read)
{
    stats.transactions++;
    if (read) {
        phase = PH_READ;
        snap_n = 0;
        snap_base = rd_ptr;
        /* one consistent copy of the next 32 bytes: a multi-byte register is never torn between its bytes */
        uint32_t s = regs_lock();
        for (unsigned i = 0; i < SZG_SNAPSHOT; i++)
            snap[i] = szg_read_byte((uint16_t)(snap_base + i));
        regs_unlock(s);
    } else {
        phase = PH_SUB_HI;
        staged = 0;
    }
}

void szg_slave_rx(uint8_t b)
{
    stats.bytes_rx++;
    switch (phase) {
    case PH_SUB_HI:
        sub_hi = b;
        phase = PH_SUB_LO;
        break;
    case PH_SUB_LO:
        wr_ptr = rd_ptr = (uint16_t)((sub_hi << 8) | b);
        phase = PH_DATA;
        break;
    case PH_DATA:
        if (wr_ptr >= SZG_SUB_POD && wr_ptr < SZG_SUB_POD + 0x100u) {
            regs_stage((uint8_t)(wr_ptr - SZG_SUB_POD), b);
            staged = 1;
        } else {
            stats.ignored_writes++;
        }
        wr_ptr++;
        break;
    default:
        break;
    }
}

uint8_t szg_slave_tx(void)
{
    uint8_t v;
    if (phase != PH_READ)
        return 0xFF;
    v = (snap_n < SZG_SNAPSHOT) ? snap[snap_n] : szg_read_byte(rd_ptr);
    if (snap_n < 0xFF)
        snap_n++;
    rd_ptr++;
    stats.bytes_tx++;
    return v;
}

void szg_slave_unsent(void)
{
    /* the byte the hardware fetched ahead never went out: the next read starts with it */
    if (phase == PH_READ && rd_ptr != snap_base) {
        rd_ptr--;
        stats.bytes_tx--;
    }
}

void szg_slave_stop(void)
{
    if (phase == PH_SUB_LO)
        stats.short_writes++;           /* one byte: not a sub-address; ignored, as the AVR firmware does */
    if (staged) {
        regs_commit();
        staged = 0;
    }
    phase = PH_IDLE;
}

void szg_slave_bus_error(void)
{
    stats.bus_errors++;
    regs_discard();
    staged = 0;
    phase = PH_IDLE;
}

const szg_stats_t *szg_slave_stats(void) { return &stats; }
