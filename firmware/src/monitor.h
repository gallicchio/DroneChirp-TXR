/* monitor.h - rail and temperature telemetry on the sensors' I2C bus (sensbus.h): two INA3221s and four TMP1075s
 * (gen/sch_control.py's telemetry(), gen/sch_heat.py).
 *
 *   U410 INA3221 at 0x40: ch1 +3V3_PLL (U404), ch2 +3V3_RF (U405), ch3 +2V5_CML (U406), each through 50 mohm
 *   U411 INA3221 at 0x41: ch1 the 5 V input (20 mohm, heaters included), ch2 the 3.3 V input (50 mohm),
 *                         ch3 +2V8_GNSS, the GNSS LNAs' LP5907 (50 mohm, on the GNSS sheet; rev A: VNEG_MON)
 *   U510-U513 TMP1075 at 0x4C-0x4F: the cold end, under bank A, under bank B, the far end (monitoring only)
 */
#ifndef MONITOR_H
#define MONITOR_H
#include <stdint.h>

enum { MON_U410, MON_U411, MON_U510, MON_U511, MON_U512, MON_U513, MON_NDEV };
/* the monitored rails, in the RAIL registers' slot order */
enum { MRAIL_5V, MRAIL_3V3_PLL, MRAIL_3V3_RF, MRAIL_2V5_CML, MRAIL_3V3, MRAIL_N };
#define MON_NTEMP 4

void monitor_init(void);
int monitor_poll(uint32_t now_ms);          /* non-blocking, one bus operation a call; 1 when a cycle has finished */
int monitor_ok(int dev);                    /* identified by its ID registers, answering, not failed */
int monitor_fault(int dev);                 /* not answering, a wrong ID, or failed (3 bad cycles; 8 good clear it) */
int monitor_rail_valid(int r);
int32_t monitor_rail_mv(int r);             /* bus voltage, read at IN-: the rail itself */
int32_t monitor_rail_ma(int r);             /* shunt voltage / shunt */
int monitor_gnss_valid(void);               /* U411 answers */
int32_t monitor_gnss_mv(void);              /* +2V8_GNSS, bus voltage at IN- (the rail itself) */
int32_t monitor_gnss_ma(void);              /* its current, signed */
int monitor_temp_valid(int k);
int16_t monitor_temp_c100(int k);           /* TMP1075 k (U510 + k), 0.01 C */
uint32_t monitor_cycles(void);
uint32_t monitor_read_ms(int dev);          /* when the device's readings were last renewed (hw_millis) */
uint16_t monitor_ina_config_seen(int ina);  /* the configuration register as last read (before any rewrite) */

#endif
