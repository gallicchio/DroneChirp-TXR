/* smartvio_shim.c - runs Opal Kelly's smartvio-brain.cpp (unmodified) against the simulated pod.
 *
 * The link wraps open/ioctl/read/write/close (ld --wrap).  Opening "/dev/i2c-sim" boots the pod's firmware on the
 * simulated hardware; ioctl(I2C_SLAVE) picks the address; write() and read() on that descriptor become I2C
 * transactions on the simulated SYZYGY bus exactly as Linux's i2c-dev makes them (START, address, bytes, STOP;
 * a NAK fails the call with EREMOTEIO / ENXIO).  The bus also holds the Brain-1's TPS65400 at 0x6A, whose VIO2
 * output feeds back into the pod's VIO_MON, so the pod sees the VIO that SmartVIO chose.  Every other descriptor
 * passes straight through.  At exit the pod runs on for 500 ms and a summary line goes to stderr for
 * run_smartvio.py to check.
 *
 * Environment: SIM_RGA_MV (the R_GA voltage, default 2944 mV: Brain-1 Port B, address 0x31). */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include "sim.h"
#include "app.h"
#include "regs.h"
#include "lmx2572.h"
#include "szg_slave.h"

#define I2C_SLAVE_IOCTL 0x0703
#define SIM_FD 4242

int __real_open(const char *path, int flags, ...);
int __real_ioctl(int fd, unsigned long req, ...);
ssize_t __real_read(int fd, void *buf, size_t n);
ssize_t __real_write(int fd, const void *buf, size_t n);
int __real_close(int fd);

static int booted;
static uint8_t cur_addr;
static unsigned transactions;

static void summary(void)
{
    if (!booted)
        return;
    sim_run_ms(500);
    const app_view_t *v = app_view();
    fprintf(stderr, "SIMPOD addr=0x%02X vio1_mv=%.0f vio2_mv=%.0f vio_good=%d refclk=%d locked=%d status=0x%04X "
            "transactions=%u model_errors=%u ignored_writes=%u\n",
            v->i2c_addr, tps_vio_mv(0), tps_vio_mv(1), v->vio_good, v->refclk_on, pll_locked(), v->status,
            transactions, i2cs_model_errors(), szg_slave_stats()->ignored_writes);
}

static void boot(void)
{
    const char *rga = getenv("SIM_RGA_MV");
    sim_reset();
    env.rga_mv = rga ? atof(rga) : 2944.0;
    env.vio_from_tps = 1;
    app_init();
    sim_run_ms(300);                                /* R_GA read, address taken, PLL locked */
    booted = 1;
    atexit(summary);
}

int __wrap_open(const char *path, int flags, ...)
{
    mode_t mode = 0;
    if (flags & O_CREAT) {
        va_list ap;
        va_start(ap, flags);
        mode = (mode_t)va_arg(ap, int);
        va_end(ap);
    }
    if (strcmp(path, "/dev/i2c-sim") == 0) {
        if (!booted)
            boot();
        return SIM_FD;
    }
    return __real_open(path, flags, mode);
}

int __wrap_ioctl(int fd, unsigned long req, ...)
{
    va_list ap;
    va_start(ap, req);
    void *arg = va_arg(ap, void *);
    va_end(ap);
    if (fd == SIM_FD) {
        if (req == I2C_SLAVE_IOCTL) {
            cur_addr = (uint8_t)(uintptr_t)arg;
            return 0;
        }
        errno = EINVAL;
        return -1;
    }
    return __real_ioctl(fd, req, arg);
}

ssize_t __wrap_write(int fd, const void *buf, size_t n)
{
    if (fd != SIM_FD)
        return __real_write(fd, buf, n);
    sim_run_ms(1);                                  /* the pod's main loop runs between transactions */
    transactions++;
    int r = bus_write(cur_addr, (const uint8_t *)buf, (int)n);
    if (r < 0) {
        errno = ENXIO;
        return -1;
    }
    return r;
}

ssize_t __wrap_read(int fd, void *buf, size_t n)
{
    if (fd != SIM_FD)
        return __real_read(fd, buf, n);
    sim_run_ms(1);
    transactions++;
    int r = bus_read(cur_addr, (uint8_t *)buf, (int)n);
    if (r < 0) {
        errno = EREMOTEIO;
        return -1;
    }
    return r;
}

int __wrap_close(int fd)
{
    if (fd == SIM_FD)
        return 0;
    return __real_close(fd);
}
