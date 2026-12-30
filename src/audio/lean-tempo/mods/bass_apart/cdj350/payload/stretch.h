/* "Bass apart": time-stretch prototype for the CDJ-350's main processor (SH-2A,
 * integer only). */
#ifndef STRETCH_H
#define STRETCH_H
#include <stdint.h>

enum {
    HOP = 672,              /* frames made per call, 15.2 ms: 8 of the player's blocks */
    CHUNK = 64,             /* input is taken in multiples of this */
    FRAMES = 16384,         /* input kept in memory */
    HISTORY = 1536,         /* frames kept behind the current place */
    LOW = 8,                /* the bass band runs at an eighth of the rate */
    QUARTER = 4             /* the treble is searched at a quarter of the rate first */
};

typedef struct {
    int16_t high[2][FRAMES];            /* treble at half level; still the plain input from split on */
    int16_t down[2][FRAMES / LOW];      /* input at an eighth of the rate */
    int16_t low[2][FRAMES / LOW];       /* bass, below 600 Hz */
    int16_t low_mono[FRAMES / LOW];
    int16_t high_quarter[FRAMES / QUARTER];
    int16_t level[FRAMES / CHUNK];      /* treble level of each 64 frames, 1/16 dB */
    int16_t rise[FRAMES / CHUNK];       /* how much it rose: a hit is a large rise */
    int32_t filled, downs, lows, split, quarters;       /* how far each of them is made */
    int16_t mono[CHUNK * 2];            /* both channels of the treble, the last frames */
    int32_t x1, x2, y1, y2;             /* high-pass filter for level[] */
    int32_t position; uint32_t fraction;        /* where the next hop should be read */
    int32_t from_high, from_low;        /* where each band goes on reading */
    int32_t made_high, made_low;        /* output waiting in out_* */
    uint32_t loud_high, loud_low;       /* slow average energy per sample */
    int32_t begun;
    uint32_t joins, searches;           /* counters for the tests */
    int16_t out_high[2][HOP + 320];
    int16_t out_low[2][4 + HOP / LOW + 4 + 96];
} Stretch;

void stretch_init(Stretch *s);
/* The same, after the original has played on at normal speed and is off by so many frames
 * x65536: below 0 = it is too far. The output goes on from there, but joins the right place
 * as soon as it can. At most 1088 frames either way. */
void stretch_start(Stretch *s, int32_t off);
/* Frames that stretch_hop still needs before it can run at this speed. */
int stretch_wants(const Stretch *s, uint32_t speed);
/* Add input: exactly what stretch_wants() said. */
void stretch_feed(Stretch *s, const int16_t *frames, int count);
/* Make HOP frames. speed is in 1/65536: 69468 is +6%. Good for -16% to +16%. */
void stretch_hop(Stretch *s, uint32_t speed, int16_t *out);
#endif
