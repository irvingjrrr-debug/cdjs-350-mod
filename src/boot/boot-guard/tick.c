/* Every millisecond, in the system tick (in front of 0x0C0C6EBC).
 * Ten seconds after a start in which the deck has read its power-on keys, this
 * start is noted as one that ended well. In update mode it writes nothing. */
#include "guard.h"

#define UPDATE_MODE     (*(volatile u8 *)0x0C1CAF3D)
#define KEYS_PENDING    (*(volatile u8 *)0x0C1CAF4A)
#define FLASH_BUSY      (*(volatile u8 *)0x0C9BDDD1)    /* the firmware's own flash task */
#define FLASH_QUEUED    (*(volatile u8 *)0x0C9BDDD3)
#define FLASH_READY     (*(volatile u16 *)0xFFFE391E & 4)
#define MILLISECONDS    (*(volatile u32 *)0x0CD2DCC0)
#define next            ((void (*)(void))NEXT)          /* what the tick called here before */

void tick(void)
{
    u32 now = MILLISECONDS;
    /* A few tries a second apart, should the flash be busy. Then never again. */
    if (now >= 10000 && now < 20000 && now % 1000 == 0
        && !UPDATE_MODE && !KEYS_PENDING && !FLASH_BUSY && !FLASH_QUEUED && FLASH_READY) {
        u32 at = *(volatile u32 *)MY_ENTRY, sr, off;
        if (at >= LOG && at < LOG_END) {
            __asm__ volatile ("stc sr,%0" : "=r"(sr));
            off = sr | 0xF0;
            __asm__ volatile ("ldc %0,sr" : : "r"(off));
            if (F16(at) == STARTED) program(at + 2, WELL);
            __asm__ volatile ("ldc %0,sr" : : "r"(sr));
        }
    }
    next();
}
