/* rga.c - DNA spec Table 1: nominal R_GA voltage (with a 10 k pull-up to 3.3 V) for addresses 0x30-0x3F, and the
 * spec's advice to "accept any reading within 75 mV". */
#include "rga.h"
#include "config.h"

static const uint16_t rga_mv[16] = { 3147, 2944, 2740, 2548, 2341, 2135, 1926, 1734,
                                     1535, 1341, 1137, 933, 738, 541, 342, 153 };

uint8_t rga_address(uint32_t mv)
{
    for (int i = 0; i < 16; i++) {
        int32_t d = (int32_t)mv - rga_mv[i];
        if (d <= RGA_WINDOW_MV && d >= -RGA_WINDOW_MV)
            return (uint8_t)(0x30 + i);
    }
    return 0;
}
