/* Boot guard for CDJ-350 MAIN 1.14: shared by early.c and tick.c. */
typedef unsigned char u8; typedef unsigned short u16; typedef unsigned int u32;

#define FLASH       0x20000000u         /* the flash chip, uncached */
#define F16(a)      (*(volatile u16 *)(FLASH + (a)))
/* The start log: the last two 64 KB sectors that every update erases (and that
 * no image reaches), so each new firmware starts with an empty log.
 * Two halfwords per start: [started][ended well]. 0xFFFF = not written. */
#define LOG         0x3D0000u
#define LOG_END     0x3F0000u
#define ENTRY       4u
#define STARTED     0xB007
#define WELL        0x600D
#define RECOVERED   0x0EC0              /* this start opened the recovery program */
#define BLANK       0xFFFF

/* Program one halfword. The caller has interrupts off. Gives up by itself. */
static inline void program(u32 at, u16 value)
{
    if (F16(at) != BLANK) return;
    F16(0xAAA) = 0xAA;
    F16(0x554) = 0x55;
    F16(0xAAA) = 0xA0;
    F16(at) = value;
    for (u32 n = 20000; n && F16(at) != value; n--) ;   /* about 60 us; at most some ms */
    if (F16(at) != value) F16(0) = 0xF0;                /* back to reading */
}

/* The first free entry, or LOG_END. */
static inline u32 log_free(void)
{
    u32 at = LOG;
    while (at < LOG_END && (F16(at) & F16(at + 2)) != BLANK) at += ENTRY;
    return at;
}

/* early.c leaves the address of this start's entry here for tick.c (0: none).
 * It lies behind tick.c, in the debug shell code that nothing runs. */
#define MY_ENTRY    0x0C017B08u
