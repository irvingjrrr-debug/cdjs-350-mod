/* Time-stretch prototype for the CDJ-350's main processor (SH-2A, integer only).
 * Standalone: nothing here is part of a firmware or a mod. */
#ifndef STRETCH_H
#define STRETCH_H
#include <stdint.h>

enum {
    HOP = 768,            /* frames made per call, 17.4 ms */
    REACH = 640,          /* how far the music may drift, 14.5 ms */
    COARSE = 4,           /* the first search runs at a quarter of the rate */
    QHOP = HOP / COARSE,
    FRAMES = 6144,        /* input kept in memory */
    FIR = 16              /* taps of the filter in front of the quarter rate */
};

typedef struct {
    int16_t in[FRAMES * 2];                 /* left, right, ... */
    int16_t low[FRAMES / COARSE];           /* both channels added, quarter rate */
    int32_t filled;                         /* frames in in[] */
    int32_t low_filled;                     /* samples in low[] */
    int32_t previous;                       /* frame that the last output started from */
    int32_t position;                       /* where the output should be, frames */
    uint32_t fraction;                      /* and its fraction, 1/65536 frame */
    uint32_t loudness;                      /* slow average of low[] energy per sample, x4 */
    uint32_t joins, searches;               /* counters for the tests */
} Stretch;

void stretch_init(Stretch *s);
/* Frames that stretch_hop still needs before it can run at this speed. */
int stretch_wants(const Stretch *s, uint32_t speed);
/* Add input; at most stretch_wants() rounded up to 4 frames, always a multiple of 4. */
void stretch_feed(Stretch *s, const int16_t *frames, int count);
/* Make HOP frames. speed is in 1/65536: 69468 is +6%. Good for -50% to +50%. */
void stretch_hop(Stretch *s, uint32_t speed, int16_t *out);
#endif
