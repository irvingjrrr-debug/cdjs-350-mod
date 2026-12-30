/* After a restart that the RAM test asked for: put the test firmware where MAIN
 * runs and start it. The order is torn up first, so that every later start, and
 * every start after a crash, is the firmware in the flash chip. */
#include "../boot-guard/guard.h"
#include "ram_test.h"

#define WRCSR           (*(volatile u16 *)0xFFFE0004u)
#define FLUSH_FLASH     0x20000544u     /* "empty both caches", and its copy in on-chip RAM */
#define FLUSH           0xFFF80400u
#define FLUSH_WORDS     0x26
#define SWAP            0xFFF80800u     /* on-chip RAM that the boot program leaves alone */
#define STACK           0xFFF90000u
#define MAIN            0x0C000000u

extern const u32 swap[], swap_end[];

void start_test(void)
{
    u32 table[256], i, n = swap_end - swap, words, at;
    const volatile rt_header *h = (const volatile rt_header *)(RT_NOTE + RT_UNCACHED);

    if (RT_ARMED != RT_ORDER || RT_ARMED2 != ~RT_ORDER) return;
    RT_ARMED = 0;
    RT_ARMED2 = 0;
    WRCSR = 0x5A1F;                                     /* the watchdog no longer restarts */
    rt_table(table);
    if (RT_ARMED == RT_ORDER || !rt_whole(table, RT_NOTE + RT_UNCACHED, RT_STAGE + RT_UNCACHED)) {
        RT_RESULT = RT_LOST;
        RT_RESULT2 = ~RT_LOST;
        return;
    }
    for (i = 0; i < FLUSH_WORDS; i++)
        if (((volatile u32 *)FLUSH)[i] != ((volatile u32 *)FLUSH_FLASH)[i]) return;
    /* The flash chip's own firmware came this far: not a failed start. */
    at = *(volatile u32 *)(RT_UNCACHED + MY_ENTRY);
    if (at >= LOG && at < LOG_END && F16(at) == STARTED) program(at + 2, WELL);
    for (i = 0; i < n; i++) ((volatile u32 *)SWAP)[i] = ((const volatile u32 *)((u32)swap + RT_UNCACHED))[i];
    words = h->length >> 2;
    ((void (*)(u32, u32, u32, u32, u32, u32, u32))SWAP)
        (RT_STAGE + RT_UNCACHED, MAIN + RT_UNCACHED, words, (RT_IMAGE_MAX >> 2) - words, FLUSH, STACK, MAIN);
}
