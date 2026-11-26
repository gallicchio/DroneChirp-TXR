/* szg_slave.h - the SYZYGY DNA I2C protocol (DNA spec 2.2-2.3, 3.1): two-byte sub-address, high byte first, then
 * data; the sub-address space dispatched to the firmware registers, the pod's registers and the DNA image. */
#ifndef SZG_SLAVE_H
#define SZG_SLAVE_H
#include <stdint.h>

#define SZG_SUB_FWREGS   0x0000u   /* 0x0000-0x0005: FW major/minor, DNA major/minor, EEPROM size high/low */
#define SZG_SUB_POD      0x4000u   /* 0x4000-0x40FF: the pod's registers (INTERFACES 3.2); 0x4200-0x425F the sensors'
                                    * block (sensors.h) */
#define SZG_SUB_DNA      0x8000u   /* 0x8000-0x8FFF: the DNA image */
#define SZG_SNAPSHOT     32        /* a read's first 32 bytes come from a copy taken when it starts */

typedef struct {
    uint32_t transactions, bytes_rx, bytes_tx, ignored_writes, short_writes, bus_errors;
} szg_stats_t;

void szg_slave_init(void);
/* called from szg_i2c_isr() */
void szg_slave_begin(int read);
void szg_slave_rx(uint8_t b);
uint8_t szg_slave_tx(void);
void szg_slave_unsent(void);
void szg_slave_stop(void);
void szg_slave_bus_error(void);

uint8_t szg_read_byte(uint16_t sub);        /* one byte of the sub-address space, as a read would see it */
const szg_stats_t *szg_slave_stats(void);

#endif
