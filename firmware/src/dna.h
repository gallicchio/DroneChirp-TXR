/* dna.h - the DNA image (sub-addresses 0x8000-0x8FFF) and the DNA firmware registers (0x0000-0x0005). */
#ifndef DNA_H
#define DNA_H
#include <stdint.h>

void dna_init(const uint32_t uid[3]);   /* the serial: the 96-bit UID as 24 hex digits, most significant word first */
uint8_t dna_read(uint16_t offset);      /* offset from 0x8000; past the image reads 0xFF, like erased EEPROM */
uint8_t fwreg_read(uint16_t sub);       /* 0x0000-0x0005 per DNA spec Table 3; other sub-addresses below 0x4000 read 0xFF */
uint16_t crc16_ccitt(const uint8_t *p, unsigned n);   /* DNA spec Figure 4 */
uint32_t dna_vio_min_mv(void);          /* the DNA's VIO range 1, in mV */
uint32_t dna_vio_max_mv(void);

#endif
