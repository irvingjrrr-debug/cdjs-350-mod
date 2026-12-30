/* Counts the starts that never ended well. After three in a row it opens the
 * recovery program that Pioneer keeps in the boot area (it shows E-7024, and
 * installs C350MAIN.UPD from USB when USB + RELOOP are held at power-on). It
 * does what the boot program does when MAIN's checksum is wrong. */
#include "guard.h"

#define STAGE2_FLASH    0x20010000u     /* the boot program's second stage... */
#define STAGE2_RAM      0x2DCC2D34u     /* ...and where it still is, uncached */
#define STAGE2_WORDS    0x7F
#define RECOVERY        0x0DCC2EB6u     /* its branch for a wrong checksum */
#define FLUSH_FLASH     0x20000544u     /* "empty both caches", and its copy in on-chip RAM */
#define FLUSH           0xFFF80400u
#define FLUSH_WORDS     0x26

static int same(u32 a, u32 b, u32 words)
{
    const volatile u32 *p = (const volatile u32 *)a, *q = (const volatile u32 *)b;
    while (words--) if (*p++ != *q++) return 0;
    return 1;
}

void early(void)
{
    u32 at = log_free();
    int failed = 0;
    if (at == LOG_END) return;                          /* full: the guard retires */
    for (u32 e = at; e > LOG && F16(e - ENTRY + 2) == BLANK; e -= ENTRY) failed++;
    program(at, STARTED);
    if (failed < 3) {
        *(volatile u32 *)(0x20000000u + MY_ENTRY) = at;     /* past the cache */
        return;
    }
    if (!same(STAGE2_RAM, STAGE2_FLASH, STAGE2_WORDS) || !same(FLUSH, FLUSH_FLASH, FLUSH_WORDS)) return;
    program(at + 2, RECOVERED);                         /* the next start is a normal one */
    if (F16(at + 2) != RECOVERED) return;               /* never get stuck in recovery */
    ((void (*)(void))FLUSH)();
    ((void (*)(void))RECOVERY)();
}
