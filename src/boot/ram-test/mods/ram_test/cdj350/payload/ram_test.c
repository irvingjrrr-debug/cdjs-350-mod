/* UTILITY > RAM TEST. A push reads RAMTEST.BIN from the USB stick into the idle
 * audio buffer, checks it and restarts the processor with its watchdog timer.
 * start.c then starts it. Nothing here writes the flash chip. Runs in the key
 * task. See ../../../../README.md. */
#include "c350.h"
#include "c350_ui.h"
#include "ram_test.h"

#define FILE_OPEN       C350_FN(0x0C0F8990, u32, (const u16 *path, u32 mode))
#define FILE_READ       C350_FN(0x0C0F8A98, s32, (void *buf, u32 size, u32 n, u32 file))
#define FILE_CLOSE      C350_FN(0x0C0F8A1C, int, (u32 file))
#define MODE_RB         0x0C139810u             /* "rb" */
#define REDRAW          C350_FN(0x0C06777A, u32, (int))
#define CHUNK           0x8000u

#define WTCSR           C350_U16(0xFFFE0000)    /* watchdog, SH7263 manual section 13 */
#define WTCNT           C350_U16(0xFFFE0002)
#define WRCSR           C350_U16(0xFFFE0004)
#define WRCSR_R         C350_U8(0xFFFE0004)

static const u16 path[] = {'C', ':', '/', 'R', 'A', 'M', 'T', 'E', 'S', 'T', '.', 'B', 'I', 'N', 0};
static const char *volatile state;
static u32 table[256];
static u8 chunk[CHUNK] __attribute__((aligned(32)));

static const char *value(void)
{
    if (state == 0)
        state = RT_RESULT == RT_LOST && RT_RESULT2 == ~RT_LOST ? "LOST" : "TEST";
    return state;
}

static void show(const char *s)
{
    state = s;
    REDRAW(1);
}

/* No track in the audio buffer: nothing loaded, loading, playing or paused. */
static int idle(void)
{
    u32 k;

    for (k = 0; k < 3; k++) {
        u8 s = C350_U8(C350_PLAYER_STATE_BASE + k);
        if (s != 0 && s != 1 && s != 0x0A)
            return 0;
    }
    return 1;
}

/* n bytes to the uncached address `to`. */
static int take(u32 file, u32 to, u32 n)
{
    u32 k, part;

    for (; n; n -= part, to += part) {
        part = n < CHUNK ? n : CHUNK;
        if (!idle() || FILE_READ(chunk, 1, part, file) != (s32)part)
            return 0;
        for (k = 0; k < part; k += 4)
            C350_U32(to + k) = *(u32 *)(chunk + k);
    }
    return 1;
}

static const char *load(void)
{
    const volatile rt_header *h = (const volatile rt_header *)(RT_NOTE + RT_UNCACHED);
    const char *r = "BAD FILE";
    u32 file, n;

    RT_ARMED = 0;
    file = FILE_OPEN(path, MODE_RB);
    if (file == 0)
        return "NO FILE";
    if (take(file, RT_NOTE + RT_UNCACHED, sizeof(rt_header))) {
        n = h->length;
        if (h->magic == RT_MAGIC && n <= RT_IMAGE_MAX && !(n & 3)
            && take(file, RT_STAGE + RT_UNCACHED, n) && FILE_READ(chunk, 1, 1, file) == 0)
            r = 0;
    }
    FILE_CLOSE(file);
    rt_table(table);
    if (r == 0 && !rt_whole(table, RT_NOTE + RT_UNCACHED, RT_STAGE + RT_UNCACHED))
        r = "BAD FILE";
    return r;
}

static void restart(void)
{
    u32 sr = c350_irq_save(), n;

    RT_RESULT = 0;
    RT_ARMED2 = ~RT_ORDER;
    RT_ARMED = RT_ORDER;
    (void)WRCSR_R;
    WRCSR = 0xA500;                 /* clear an old overflow */
    WRCSR = 0x5A5F;                 /* on overflow: power-on reset of the processor */
    WTCNT = 0x5A00;
    WTCSR = 0xA57B;                 /* watchdog on, about 2 ms */
    for (n = 40000000; n; n--)
        __asm__ volatile ("nop");
    /* Still here: this deck's processor did not restart. Take the order back. */
    WTCSR = 0xA518;
    WRCSR = 0x5A1F;
    RT_ARMED = 0;
    c350_irq_restore(sr);
}

static void select(void)
{
    const char *r;

    if (!idle()) {
        show("IN USE");
        return;
    }
    show("LOADING");
    r = load();
    if (r == 0 && !idle())
        r = "IN USE";
    if (r == 0) {
        restart();
        r = "NO RESET";
    }
    show(r);
}

static const c350_ui_utility_item ram_item = {90, "RAM", value, select};
C350_UI_UTILITY_ITEM(ram_item);
