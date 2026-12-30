/* The music plays on untouched until it has drifted from the wanted tempo. Then
 * the output jumps to a place that matches, at the best moment before the limit.
 * Same method as wsola_patient() in ../../listening-test/stretch_tracks.py. */
#include "stretch.h"
#include "fade.h"      /* fade_in[HOP]: sine-squared ramp, 32768 = 1 */

/* Sum of a[i] * b[i]; n is a multiple of 8. */
#ifdef __sh__
static inline int64_t dot(const int16_t *a, const int16_t *b, int n)
{
    int32_t high; uint32_t low;
    n >>= 3;
    __asm__ volatile(
        "clrmac\n"
        "1:\tmac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n"
        "\tmac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n"
        "\tdt %2\n\tbf 1b\n\tsts mach,%3\n\tsts macl,%4\n"
        : "+r"(a), "+r"(b), "+r"(n), "=r"(high), "=r"(low) : : "mach", "macl", "t", "memory");
    return ((int64_t)high << 32) | low;
}
#else
static inline int64_t dot(const int16_t *a, const int16_t *b, int n)
{
    int64_t sum = 0;
    for (int i = 0; i < n; i++) sum += (int32_t)a[i] * b[i];
    return sum;
}
#endif

static int top_bit(uint64_t v)
{
    int n = 0;
    while (v >> 16) { v >>= 16; n += 16; }
    while (v) { v >>= 1; n++; }
    return n;
}
/* Scale so that the largest energy of a search fills 30 bits. */
static inline int32_t scaled(int64_t v, int shift) { return (int32_t)(shift >= 0 ? v >> shift : v * (1 << -shift)); }

typedef struct { int index; int32_t match, energy; } Best;

/* The best match for ref (n samples) among count places from area on. match and
 * energy come back scaled by *shift, with quiet already added. */
static Best search(const int16_t *area, const int16_t *ref, int n, int count, uint64_t quiet, int *shift)
{
    int64_t energy = dot(area, area, n);
    int64_t ceiling = energy;                   /* no window holds more than the whole area */
    for (int i = n; i < n + count - 1; i++) ceiling += (int32_t)area[i] * area[i];
    int64_t own = dot(ref, ref, n);
    if (own > ceiling) ceiling = own;
    *shift = top_bit(ceiling + quiet) - 30;
    Best best = { 0, 0, 1 };
    uint32_t best_square = 0;
    int best_sign = -2;
    for (int i = 0; i < count; i++) {
        int32_t match = scaled(dot(area + i, ref, n) + (int64_t)quiet, *shift);
        int32_t e = scaled(energy + (int64_t)quiet, *shift) + 1;
        int sign = match > 0 ? 1 : -1;
        uint32_t square = (uint64_t)((int64_t)match * match) >> 30;
        /* square/e against best_square/best.energy, without a division */
        uint64_t left = (uint64_t)square * (uint32_t)best.energy, right = (uint64_t)best_square * (uint32_t)e;
        if (sign > best_sign || (sign == best_sign && (sign > 0 ? left > right : left < right))) {
            best.index = i; best.match = match; best.energy = e; best_square = square; best_sign = sign;
        }
        energy += (int32_t)area[i + n] * area[i + n] - (int32_t)area[i] * area[i];
    }
    return best;
}

/* Is there a hit between two places that a join would skip or play twice? */
static int has_hit(const int16_t *span, int n, uint64_t limit)
{
    enum { W = 32 };
    uint32_t sum = 0;
    for (int i = 0; i < W; i++) sum += ((int32_t)span[i] * span[i]) >> 4;
    for (int i = W; ; i++) {
        if (sum > limit) return 1;
        if (i >= n) return 0;
        sum += ((int32_t)span[i] * span[i]) >> 4;
        sum -= ((int32_t)span[i - W] * span[i - W]) >> 4;
    }
}

static void mono(const int16_t *stereo, int16_t *out, int n)
{
    do { int32_t l = *stereo++; *out++ = (l + *stereo++) >> 2; } while (--n);
}

/* The exact place, to one sample, around a place found at quarter rate. */
static int refine(const Stretch *s, int natural, int near)
{
    int16_t ref[HOP], area[HOP + 16];
    int first = near - (2 * COARSE - 1), shift;
    if (first < 0) first = 0;
    mono(s->in + natural * 2, ref, HOP);
    mono(s->in + first * 2, area, HOP + 16);
    return first + search(area, ref, HOP, 4 * COARSE - 1, 0, &shift).index;
}

static int find_join(Stretch *s, int natural, int drift, uint32_t speed)
{
    int away = drift < 0 ? -drift : drift;
    int begin = natural / COARSE, shift;
    int first = (drift > 0 ? s->position - REACH : s->position) / COARSE;
    if (first < 0) first = 0;
    uint64_t quiet = ((uint64_t)s->loudness * QHOP) >> 12;      /* a thousandth of the average */
    const int16_t *tail = s->low + begin;
    Best b = search(s->low + first, tail, QHOP, REACH / COARSE, quiet, &shift);
    s->searches++;
    int near = first + b.index;

    int change = speed > 65536 ? speed - 65536 : 65536 - speed;
    int room = REACH * 3 / 4 - ((HOP * change) >> 16);
    int late = away - REACH / 4;                                /* 0 .. room */
    if (late < room) {
        int64_t own = dot(tail, tail, QHOP) + (int64_t)quiet;
        int from = begin < near ? begin : near, to = begin < near ? near : begin;
        if (b.match <= 0 || has_hit(s->low + from, to - from + QHOP, (uint64_t)own * 4 / 3 >> 4)) return natural;
        uint32_t need = 31785 - 16384 * late / room;            /* 0.97 down to 0.47, x32768 */
        need = need * need >> 15;
        uint64_t have = (uint64_t)((int64_t)b.match * b.match) >> 15;
        if (have < ((uint64_t)(uint32_t)b.energy * (uint32_t)scaled(own, shift) >> 30) * need) return natural;
    }
    s->joins++;
    return refine(s, natural, near * COARSE);
}

void stretch_init(Stretch *s)
{
    s->filled = s->low_filled = 0;
    s->previous = REACH + COARSE - HOP;
    s->position = REACH + COARSE;
    s->fraction = s->loudness = s->joins = s->searches = 0;
}

/* Last frame that a hop can touch. */
static int reach_end(const Stretch *s)
{
    int natural = s->previous + HOP;
    int far = s->position + REACH;
    return (far > natural ? far : natural) + HOP + 8 * COARSE + FIR;
}

int stretch_wants(const Stretch *s, uint32_t speed)
{
    (void)speed;
    int n = reach_end(s) - s->filled;
    return n > 0 ? (n + 3) & ~3 : 0;
}

static void shift_down(int16_t *p, int drop, int keep)
{
    int32_t *to = (int32_t *)p; const int32_t *from = (const int32_t *)(p + drop);
    for (keep = (keep + 1) >> 1; keep; keep--) *to++ = *from++;
}

void stretch_feed(Stretch *s, const int16_t *frames, int count)
{
    static const int16_t taps[FIR] = { -78, -224, -248, 203, 1419, 3320, 5340, 6652, 6652, 5340, 3320, 1419, 203, -248, -224, -78 };
    if (s->filled + count > FRAMES) {           /* make room: drop what no join can reach any more */
        int natural = s->previous + HOP;
        int drop = (s->position < natural ? s->position : natural) - REACH - 2 * FIR;
        drop &= ~7;
        shift_down(s->in, drop * 2, (s->filled - drop) * 2);
        shift_down(s->low, drop / COARSE, s->low_filled - drop / COARSE);
        s->filled -= drop; s->low_filled -= drop / COARSE;
        s->previous -= drop; s->position -= drop;
    }
    int32_t *to = (int32_t *)(s->in + s->filled * 2); const int32_t *from = (const int32_t *)frames;
    for (int i = count; i; i--) *to++ = *from++;
    s->filled += count;

    /* low[k] is centred on frame 4k + 1.5; it needs frames 4k - 6 to 4k + 9 */
    int16_t block[256 + FIR];
    while (s->low_filled * COARSE + FIR - 6 <= s->filled) {
        int k = s->low_filled, n = (s->filled - (FIR - 6)) / COARSE + 1 - k;
        if (k < 2) { s->low[s->low_filled++] = 0; continue; }
        if (n > 64) n = 64;
        mono(s->in + (k * COARSE - 6) * 2, block, n * COARSE + FIR - COARSE);
        uint32_t energy = 0;
        for (int i = 0; i < n; i++) {
            int32_t v = (int32_t)(dot(block + i * COARSE, taps, FIR) >> 15);
            s->low[k + i] = v;
            energy += (uint32_t)(v * v) >> 6;
        }
        /* average over about a second */
        s->loudness += ((int32_t)((energy / n) << 8) - (int32_t)s->loudness) >> 8;
        s->low_filled = k + n;
    }
}

void stretch_hop(Stretch *s, uint32_t speed, int16_t *out)
{
    int natural = s->previous + HOP, start = natural;
    int drift = natural - s->position;
    if (speed > 65536 ? drift < -REACH / 4 : drift > REACH / 4) start = find_join(s, natural, drift, speed);
    const int16_t *old = s->in + natural * 2, *new = s->in + start * 2;
    if (start == natural) {
        const int32_t *from = (const int32_t *)old; int32_t *to = (int32_t *)out;
        for (int i = HOP; i; i--) *to++ = *from++;
    } else {
        const int16_t *fade = fade_in;
        for (int i = HOP; i; i--) {
            int32_t w = *fade++;
            int32_t a = *old++, b = *old++, c = *new++, d = *new++;
            *out++ = a + (((c - a) * w + 16384) >> 15);
            *out++ = b + (((d - b) * w + 16384) >> 15);
        }
    }
    s->previous = start;
    uint32_t step = s->fraction + (speed & 0xffff) * HOP;
    s->position += (speed >> 16) * HOP + (step >> 16);
    s->fraction = step & 0xffff;
}
