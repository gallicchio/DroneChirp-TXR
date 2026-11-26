/* dna.c - the DNA image made by Opal Kelly's syzygy-tools (src/gen/dna_image.h) with the serial filled in from the
 * STM32's unique ID.  The serial is outside the header's CRC (DNA spec 3.2.3), so the image stays valid. */
#include "dna.h"
#include "config.h"
#include "gen/dna_image.h"

static char serial[DNA_SERIAL_LEN];

void dna_init(const uint32_t uid[3])
{
    static const char hex[] = "0123456789ABCDEF";
    unsigned k = 0;
    for (int w = 2; w >= 0; w--)
        for (int nib = 7; nib >= 0; nib--)
            serial[k++] = hex[(uid[w] >> (4 * nib)) & 0xF];
}

uint8_t dna_read(uint16_t offset)
{
    if (offset >= DNA_IMAGE_LEN)
        return 0xFF;
    if (offset >= DNA_SERIAL_OFFSET && offset < DNA_SERIAL_OFFSET + DNA_SERIAL_LEN)
        return (uint8_t)serial[offset - DNA_SERIAL_OFFSET];
    return dna_image[offset];
}

uint8_t fwreg_read(uint16_t sub)
{
    switch (sub) {
    case 0x0000: return FW_VERSION_MAJOR;
    case 0x0001: return FW_VERSION_MINOR;
    case 0x0002: return DNA_SPEC_MAJOR;
    case 0x0003: return DNA_SPEC_MINOR;
    case 0x0004: return (uint8_t)(DNA_AREA_SIZE >> 8);
    case 0x0005: return (uint8_t)(DNA_AREA_SIZE & 0xFF);
    default: return 0xFF;
    }
}

uint32_t dna_vio_min_mv(void) { return DNA_VIO_MIN_10MV * 10u; }
uint32_t dna_vio_max_mv(void) { return DNA_VIO_MAX_10MV * 10u; }

uint16_t crc16_ccitt(const uint8_t *p, unsigned n)
{
    uint16_t crc = 0xFFFF;
    while (n--) {
        uint16_t x = (uint16_t)((crc >> 8) ^ *p++);
        x ^= x >> 4;
        crc = (uint16_t)((crc << 8) ^ (x << 12) ^ (x << 5) ^ x);
    }
    return crc;
}
