/* emu_t.h - ../test/t.h for the emulator (forced in before it): the same checks, and a list of those that ask for
 * something that only the PC's clock gives, each with its reason (emu.c excuses[]).  An excuse that nothing uses is a
 * failure too. */
#ifndef T_H
#define T_H
#include <stdio.h>
extern int t_failures, t_checks;
extern const char *t_current;
int emu_excused(const char *what);
#define CHECK(cond) do { t_checks++; if (!(cond) && !emu_excused(#cond)) { t_failures++; \
    fprintf(stderr, "  FAIL %s:%d [%s] %s\n", __FILE__, __LINE__, t_current, #cond); } } while (0)
#define CHECK_EQ(a, b) do { long long _a = (long long)(a), _b = (long long)(b); t_checks++; \
    if (_a != _b && !emu_excused(#a)) { t_failures++; fprintf(stderr, "  FAIL %s:%d [%s] %s == %s (%lld != %lld)\n", \
    __FILE__, __LINE__, t_current, #a, #b, _a, _b); } } while (0)
#define CHECK_NEAR(a, b, tol) do { double _a = (double)(a), _b = (double)(b); t_checks++; \
    if (!(_a - _b <= (tol) && _b - _a <= (tol)) && !emu_excused(#a)) { t_failures++; fprintf(stderr, \
    "  FAIL %s:%d [%s] %s ~ %s (%g vs %g, tol %g)\n", __FILE__, __LINE__, t_current, #a, #b, _a, _b, (double)(tol)); } } while (0)
typedef void (*t_fn)(void);
typedef struct { const char *name; t_fn fn; } t_case;
int emu_part(void);                 /* is the next part of this test wanted? */
#define PART() emu_part()
#define TESTS(group) const t_case group[]
#define T(fn) { #fn, fn }
#endif
