/* RAM test for CDJ-350 MAIN 1.14: what the running loader (mods/ram_test) leaves
 * in memory for the first code after the restart (start.c).
 *
 * The boot program unpacks MAIN to 0x0C000000..0x0C38FFE0 and uses
 * 0x0DCC2D34..0x0DCC3F30; the test firmware waits in between, inside the audio
 * buffer (0x0C1D7710..0x0C739F10), which is idle while no track is loaded.
 * Everything here goes through the uncached mirror, so that it is in the
 * memory chips, not in the cache, when the processor restarts. */
#ifndef RAM_TEST_H
#define RAM_TEST_H

#define RT_UNCACHED     0x20000000u
#define RT_IMAGE_MAX    0x0038FFE0u         /* the size of MAIN's unpacked image */
#define RT_STAGE        0x0C3A0000u         /* the test firmware, unpacked */
#define RT_NOTE         0x0C39FF00u         /* the file's header, then the order */
#define RT_ARMED        (*(volatile unsigned *)(RT_NOTE + RT_UNCACHED + 0x40))
#define RT_ARMED2       (*(volatile unsigned *)(RT_NOTE + RT_UNCACHED + 0x44))
#define RT_ORDER        0x52554E31u         /* "RUN1": start it, once */

/* What became of the last order, for the display. Above the mods' code. */
#define RT_RESULT       (*(volatile unsigned *)(0x0DF6FFE0u + RT_UNCACHED))
#define RT_RESULT2      (*(volatile unsigned *)(0x0DF6FFE4u + RT_UNCACHED))
#define RT_LOST         0x4C4F5354u         /* "LOST": memory did not survive the restart */

/* RAMTEST.BIN: this header, then the image from 0x0C000000 on. */
typedef struct {
    unsigned magic, format;                 /* "C35R", "AMT1" */
    unsigned length, crc;                   /* of the image; a multiple of 4 */
    char name[16];
    unsigned zero[7];
    unsigned head_crc;                      /* of the 60 bytes before it */
} rt_header;
#define RT_MAGIC        0x43333552u
#define RT_FORMAT       0x414D5431u

/* The two routines that write the flash chip, "rts; mov #0,r0" in every test
 * firmware. Neither the tool nor the deck accepts one that still has them. */
#define RT_ERASE        0x00084C76u
#define RT_PROGRAM      0x00084CE2u
#define RT_NOTHING      0x000BE000u

static inline void rt_table(unsigned *t)
{
    unsigned i, k, c;
    for (i = 0; i < 256; i++) {
        for (c = i, k = 0; k < 8; k++) c = c & 1 ? c >> 1 ^ 0xEDB88320u : c >> 1;
        t[i] = c;
    }
}

/* CRC-32 as in zip files, over whole words. */
static inline unsigned rt_crc(const unsigned *t, unsigned crc, unsigned at, unsigned bytes)
{
    const volatile unsigned *p = (const volatile unsigned *)at;
    for (; bytes; bytes -= 4) {
        unsigned w = *p++;
        crc = crc >> 8 ^ t[(crc ^ w >> 24) & 255];
        crc = crc >> 8 ^ t[(crc ^ w >> 16) & 255];
        crc = crc >> 8 ^ t[(crc ^ w >> 8) & 255];
        crc = crc >> 8 ^ t[(crc ^ w) & 255];
    }
    return crc;
}

/* 1 when the header and image at these addresses are whole. */
static inline int rt_whole(const unsigned *t, unsigned head, unsigned image)
{
    const volatile rt_header *h = (const volatile rt_header *)head;
    return h->magic == RT_MAGIC && h->format == RT_FORMAT
        && ~rt_crc(t, ~0u, head, 60) == h->head_crc
        && h->length > RT_PROGRAM + 4 && h->length <= RT_IMAGE_MAX && !(h->length & 3)
        && ~rt_crc(t, ~0u, image, h->length) == h->crc
        && *(volatile unsigned short *)(image + RT_ERASE) == RT_NOTHING >> 16
        && *(volatile unsigned short *)(image + RT_ERASE + 2) == (RT_NOTHING & 0xFFFF)
        && *(volatile unsigned short *)(image + RT_PROGRAM) == RT_NOTHING >> 16
        && *(volatile unsigned short *)(image + RT_PROGRAM + 2) == (RT_NOTHING & 0xFFFF);
}
#endif
