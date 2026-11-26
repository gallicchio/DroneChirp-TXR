/* rga.h - the SYZYGY geographical address from the R_GA divider (DNA spec Table 1). */
#ifndef RGA_H
#define RGA_H
#include <stdint.h>

/* mv: the R_GA voltage scaled to a 3.3 V supply (ratiometric: the 10 k pull-up and the ADC both run from +3V3).
 * Returns 0x30-0x3F, or 0 if the reading is not within RGA_WINDOW_MV of a table entry. */
uint8_t rga_address(uint32_t mv);

#endif
