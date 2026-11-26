/* memio.c - 32-bit register access for Python on images whose Python has
 * no mmap module (sw/dctx.py falls back to it; the Brain-1's stock image does
 * have mmap, so this is for other images). Copied from
 * Quantum-FPGA/ZCU102_Jason/sw/board/memio.c.
 *
 *   memio <base address> <span>
 *
 * Maps <span> bytes of /dev/mem at <base> and then serves requests, one per
 * line, on stdin:
 *   r <offset>            prints the 32-bit value, in hex
 *   w <offset> <value>    writes it, prints "ok"
 * Offsets and values are hex. Each access is a single 32-bit load or store.
 *
 * Build for the Brain-1's Cortex-A9 (static, so it does not depend on the
 * board's C library), then copy it next to dctx.py:
 *   arm-linux-gnueabihf-gcc -O2 -static -o memio memio.c
 */
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>

int main(int argc, char **argv)
{
    if (argc != 3) {
        fprintf(stderr, "usage: memio <base> <span>\n");
        return 2;
    }
    unsigned long base = strtoul(argv[1], NULL, 0);
    unsigned long span = strtoul(argv[2], NULL, 0);
    int fd = open("/dev/mem", O_RDWR | O_SYNC);
    if (fd < 0) { perror("/dev/mem"); return 1; }
    volatile uint32_t *p = mmap(NULL, span, PROT_READ | PROT_WRITE, MAP_SHARED, fd, base);
    if (p == MAP_FAILED) { perror("mmap"); return 1; }
    setvbuf(stdout, NULL, _IOLBF, 0);
    char line[128];
    while (fgets(line, sizeof line, stdin)) {
        unsigned long off, val;
        if (line[0] == 'r' && sscanf(line + 1, "%lx", &off) == 1 && off + 4 <= span) {
            printf("%08x\n", p[off >> 2]);
        } else if (line[0] == 'w' && sscanf(line + 1, "%lx %lx", &off, &val) == 2 && off + 4 <= span) {
            p[off >> 2] = (uint32_t)val;
            printf("ok\n");
        } else {
            printf("err\n");
        }
    }
    return 0;
}
