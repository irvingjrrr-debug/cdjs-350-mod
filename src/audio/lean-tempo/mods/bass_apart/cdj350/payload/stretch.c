/* Bass and treble are stretched separately. Each plays on untouched until it has
 * drifted from the wanted tempo, then jumps to a place that matches. The treble
 * takes shorter jumps and does not repeat or skip a hit.
 * Same method as two() in ../../../listening-test/round-2/stretch_round2.py. */
#include "stretch.h"
#include "tables.h"

#ifndef CENTRE_HIGH      /* average drift without it, measured at -6 and +6% */
#define CENTRE_HIGH 180
#define CENTRE_LOW 19
#endif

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

/* The same where the sum fits in 32 bits, as with all the filters here. n is 16, 48 or 64. */
#ifdef __sh__
#define MAC8 "\tmac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n" \
             "\tmac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n\tmac.w @%0+,@%1+\n"
#define DOT(name, repeat) \
static inline int32_t name(const int16_t *a, const int16_t *b) \
{ \
    int32_t sum; \
    __asm__ volatile("clrmac\n" repeat "\tsts macl,%2\n" : "+r"(a), "+r"(b), "=r"(sum) : : "mach", "macl", "memory"); \
    return sum; \
}
#define MAC16 MAC8 MAC8
DOT(dot16, MAC16)
DOT(dot48, MAC16 MAC16 MAC16)
DOT(dot64, MAC16 MAC16 MAC16 MAC16)

/* The filter that brings the bass back to the full rate makes 8 frames of each of its samples.
 * take_bass: h = (h - bass + 1) >> 1, limited. add_bass: to = 2 h + bass, limited, every other sample. */
#define TAPS8 "\tlds %5,macl\n" MAC8
#define TAKE TAPS8 "\tmov.w @%2,r0\n\tsts macl,%3\n\tadd #-16,%0\n\tshad %4,%3\n\tsub %3,r0\n\tadd #1,r0\n" \
             "\tshar r0\n\tclips.w r0\n\tmov.w r0,@%2+\n"
static inline void take_bass(const int16_t *low, int16_t *h)
{
    const int16_t *taps = up_taps; int32_t sum;
    __asm__ volatile(TAKE TAKE TAKE TAKE TAKE TAKE TAKE TAKE
        : "+r"(low), "+r"(taps), "+r"(h), "=&r"(sum) : "r"(-15), "r"(16384) : "r0", "mach", "macl", "t", "memory");
}
#define GIVE "\tlds %6,macl\n" MAC8 "\tmov.w @%2+,r0\n\tsts macl,%4\n\tadd #-16,%0\n\tshad %5,%4\n\tadd r0,%4\n\tadd r0,%4\n" \
             "\tclips.w %4\n\tmov.w %4,@%3\n\tadd #4,%3\n"
static inline void add_bass(const int16_t *low, const int16_t *h, int16_t *to)
{
    const int16_t *taps = up_taps; int32_t sum;
    __asm__ volatile(GIVE GIVE GIVE GIVE GIVE GIVE GIVE GIVE
        : "+r"(low), "+r"(taps), "+r"(h), "+r"(to), "=&r"(sum) : "r"(-15), "r"(16384) : "r0", "mach", "macl", "memory");
}
#else
static inline int32_t dot16(const int16_t *a, const int16_t *b) { return (int32_t)dot(a, b, 16); }
static inline int32_t dot48(const int16_t *a, const int16_t *b) { return (int32_t)dot(a, b, 48); }
static inline int32_t dot64(const int16_t *a, const int16_t *b) { return (int32_t)dot(a, b, 64); }
static inline int16_t clip(int32_t v);
static inline void take_bass(const int16_t *low, int16_t *h)
{
    for (int p = 0; p < 8; p++, h++) *h = clip((*h - (int32_t)((dot(low, up_taps + 8 * p, 8) + 16384) >> 15) + 1) >> 1);
}
static inline void add_bass(const int16_t *low, const int16_t *h, int16_t *to)
{
    for (int p = 0; p < 8; p++, to += 2) *to = clip((int32_t)((dot(low, up_taps + 8 * p, 8) + 16384) >> 15) + 2 * *h++);
}
#endif

/* v >> shift, or << -shift; the result fits in 32 bits. shift is below 32. */
static inline int32_t scaled(int64_t v, int shift)
{
    if (shift <= 0) return (int32_t)((uint32_t)v << -shift);
    return (int32_t)((uint32_t)v >> shift | (uint32_t)(v >> 32) << (32 - shift));
}
#ifdef __sh__
static inline int16_t clip(int32_t v) { __asm__("clips.w %0" : "+r"(v)); return v; }
#else
static inline int16_t clip(int32_t v) { return v > 32767 ? 32767 : v < -32768 ? -32768 : v; }
#endif

/* The settings of a band. Lengths are in its own samples. */
typedef struct {
    int rate, shortest, longest, fade, window, step;    /* rate: frames per sample */
    int every;                                          /* search grid, in samples */
    int centre;                                         /* keeps the average drift at zero */
    const uint16_t *weights;
} Band;
static const Band HIGH = { 1, 220, 560, 320, 512, 256, QUARTER, CENTRE_HIGH, fade_high };
static const Band BASS = { LOW, 28, 125, 96, 128, 32, 2, CENTRE_LOW, fade_low };

typedef struct { int length, fit, cost, hit; } Join;    /* fit and cost: 32768 = 1; hit: 1/16 dB */

/* Square root of v, both x32768. */
static int32_t root_of(uint32_t v)
{
    if (v > 32767) v = 32767;
    int32_t a = root[v >> 7], b = root[(v >> 7) + 1];
    return a + ((b - a) * (int32_t)(v & 127) >> 7);
}

/* match / sqrt(energy * own), x32768. All three share one scale and stay below 2^30. */
static int32_t fit_of(int32_t match, int32_t energy, int32_t own)
{
    uint64_t top = (int64_t)match * match, under = (int64_t)energy * own;
    int k = under >> 52 ? 30 : under >> 44 ? 22 : under >> 36 ? 14 : 6;     /* quiet places: keep the precision */
    int32_t fit = root_of((uint32_t)(top >> k) / (((uint32_t)(under >> k) >> 15) + 1));
    return match < 0 ? -fit : fit;
}

/* The best join for the samples at m[at], among jumps of band->shortest to longest samples,
 * that costs less than limit; length 0: none.
 * back: jump back (slower than the original) or ahead. grid: m has one sample for so many.
 * The cost is 1 - fit + a penalty for hits + a little for the length, and the last two only grow.
 * So most places can be ruled out without the exact fit, and the search ends where even a
 * perfect fit would cost too much. */
static Join search(const Band *band, const int16_t *m, int at, int longest, int back, uint64_t quiet, const int16_t *rise, int from, int grid, int limit)
{
    int n = band->window / grid, every = grid > 1 ? 1 : band->every;
    int first = band->shortest / grid, count = longest / grid - first + 1;
    const int16_t *ref = m + at, *area = back ? ref - first : ref + first;
    int64_t own = dot(ref, ref, n) + (int64_t)quiet, energy = dot(area, area, n) + (int64_t)quiet;
    int64_t ceiling = energy > own ? energy : own;
    for (int i = 1; i < count; i++) { int32_t v = back ? area[-i] : area[n + i - 1]; ceiling += v * v; }
    int shift = 0;
    while (ceiling >> shift >= 1 << 30) shift++;
    while (shift > -12 && ceiling * 2 < (int64_t)1 << (30 + shift)) shift--;
    int32_t mine = scaled(own, shift);
    Join best = { 0, 0, limit, 0 };
    int hit = 0, block = from >> 6;                     /* rises inside what is heard twice or skipped */
    if (rise) {
        if (back) { int b = (from + band->fade) >> 6; for (; b > block; b--) if (rise[b] > hit) hit = rise[b]; block++; }
        else block--;
    }
    int slope = 1311 * grid / band->longest + (grid > 1);       /* 0.04 for the longest jump */
    int extra = first * slope, seen = -1, penalty = 0;
    uint32_t least = 0;                                 /* square of a fit that is not enough, x2^30 */
    for (int i = 0; i < count; i += every, extra += every * slope) {
        const int16_t *there = back ? area - i : area + i;
        int length = (first + i) * grid;
        if (rise) {
            if (back) while (block > (from - length) >> 6) { block--; if (rise[block] > hit) hit = rise[block]; }
            else while (block < (from + length + band->fade) >> 6) { block++; if (rise[block] > hit) hit = rise[block]; }
        }
        if (hit != seen) {
            seen = hit;
            penalty = (hit - 48) * 228;                 /* 3 dB: none, 12 dB: 1 */
            penalty = penalty < 0 ? 0 : penalty > 32768 ? 32768 : penalty;
            least = 0;
        }
        int enough = 32768 + penalty + extra - best.cost;       /* the fit has to be above this */
        if (enough >= 32768) break;
        if (!least && enough > 1) least = (uint32_t)((enough - 1) * (enough - 1));
        int32_t match = scaled(dot(there, ref, n) + (int64_t)quiet, shift), there_energy = scaled(energy, shift);
        if (enough < 0 || (match > 0 && (uint32_t)((int64_t)match * match >> 32) + 1
                > (uint32_t)((uint64_t)least * (uint32_t)((int64_t)there_energy * mine >> 32) >> 30))) {
            int32_t fit = fit_of(match, there_energy, mine);
            int cost = 32768 - fit + penalty + extra;
            if (cost < best.cost) { best.length = length; best.fit = fit; best.cost = cost; best.hit = hit; least = 0; }
        }
        for (int k = 0; k < every; k++) {               /* energy of the next place */
            int32_t in = back ? there[-1 - k] : there[n + k], gone = back ? there[n - 1 - k] : there[k];
            energy += in * in - gone * gone;
        }
    }
    return best;
}

/* The exact jump, to one sample, around one found on a coarser grid. */
static int refine(const int16_t *ref, const int16_t *area, int n, int count)
{
    int64_t energy = dot(area, area, n), all = energy, own = dot(ref, ref, n);
    for (int i = 0; i < count - 1; i++) all += (int32_t)area[n + i] * area[n + i];
    if (own > all) all = own;
    int shift = 0, best = 0; int32_t top = -40000;
    while (all >> shift >= 1 << 30) shift++;
    int32_t mine = scaled(own, shift);
    for (int i = 0; i < count; i++) {
        int32_t fit = fit_of(scaled(dot(area + i, ref, n), shift), scaled(energy, shift), mine);
        if (fit > top) { top = fit; best = i; }
        energy += (int32_t)area[i + n] * area[i + n] - (int32_t)area[i] * area[i];
    }
    return best;
}

/* n is a multiple of 4. */
static void mono(const Stretch *s, int from, int16_t *out, int n)
{
    const int16_t *l = s->high[0] + from, *r = s->high[1] + from;
#define ONE(k) { int32_t a = l[k], b = r[k]; out[k] = (a + b) >> 1; }
    for (n >>= 2; n; n--, l += 4, r += 4, out += 4) { ONE(0) ONE(1) ONE(2) ONE(3) }
#undef ONE
}

/* Join two pieces. Where they do not match, a plain crossfade would dip in level: make up for it. */
static void crossfade(const int16_t *old, const int16_t *new, int16_t *out, const Band *band, int fit)
{
    if (fit < -9830) fit = -9830;
    int32_t gain = 16384;                               /* 16384 = 1 */
    for (int i = 0; i < band->fade; i += 8) {
        int32_t w = band->weights[i + 7], both = w * (32768 - w) >> 14;         /* 2 w (1 - w) x32768 */
        int32_t power = 32768 - (both * (32768 - fit) >> 15);                   /* 0.35 to 1 */
        int32_t next = 16384 * 32768 / root_of(power), slope = (next - gain) >> 3;
        for (int k = 0; k < 8; k++) {
            int32_t a = *old++, b = *new++;
            gain += slope;
            a += (b - a) * (int32_t)band->weights[i + k] >> 15;
            *out++ = clip(a * gain >> 14);
        }
        gain = next;
    }
}

/* n is a multiple of 8. */
static void copy(const int16_t *from, int16_t *to, int n)
{
    if ((((uintptr_t)from ^ (uintptr_t)to) & 2) == 0) {
        int odd = (uintptr_t)from & 2;
        if (odd) *to++ = *from++;
        const int32_t *a = (const int32_t *)from; int32_t *b = (int32_t *)to;
        for (int i = (n >> 3) - (odd != 0); i; i--, a += 4, b += 4) {
            int32_t p = a[0], q = a[1], r = a[2], s = a[3];
            b[0] = p; b[1] = q; b[2] = r; b[3] = s;
        }
        if (odd) { from = (const int16_t *)a; to = (int16_t *)b; for (int i = 7; i; i--) *to++ = *from++; }
        return;
    }
    for (n >>= 2; n; n--, from += 4, to += 4) {
        int16_t p = from[0], q = from[1], r = from[2], s = from[3];
        to[0] = p; to[1] = q; to[2] = r; to[3] = s;
    }
}

/* Make one piece of a band's output: a crossfade to another place, or simply what comes next. */
static int piece(Stretch *s, const Band *band, int treble, int from, int made, uint32_t speed, int16_t *left, int16_t *right, int32_t *next)
{
    const int16_t *l = treble ? s->high[0] : s->low[0], *r = treble ? s->high[1] : s->low[1];
    int back = speed < 65536, half = band->longest / 2, lead = band->shortest / 2;
    int place = s->position + (int)(((uint32_t)(made * band->rate) * speed) >> 16);
    int drift = (from * band->rate - place) / band->rate;
    if (!back) drift = -drift;
    drift += band->centre;
    if (speed != 65536 && drift > lead + (treble ? half * 3 / 8 : 0)) {     /* the treble hardly ever fits well enough before that */
        int longest = drift + half, limit = band->longest * 5 / 4;
        if (longest > limit) longest = limit;
        if (longest >= band->shortest) {
            Join j;
            int urgency = (drift - lead) * 4096 / half;                         /* 4096 = 1 */
            if (urgency > 8192) urgency = 8192;
            int32_t cube = (urgency * urgency >> 12) * urgency >> 12, limit = 1638 + (cube * 13107 >> 12);
            int must = drift >= half + lead, any = must ? 0x7fffffff : limit;
            s->searches++;
            if (treble) j = search(band, s->high_quarter, from >> 2, longest, back, ((uint64_t)s->loud_high * (band->window / QUARTER)) >> 10, s->rise, from, QUARTER, any);
            else j = search(band, s->low_mono, from, longest, back, ((uint64_t)s->loud_low * band->window) >> 10, 0, from, 1, any);
            if (j.cost < limit || (must && (j.hit < 80 || drift >= half + lead + half))) {
                int to = back ? from - j.length : from + j.length;
                if (treble) {
                    int16_t ref[512], area[512 + 8];
                    mono(s, from, ref, 512); mono(s, to - 3, area, 512 + 8);
                    to += refine(ref, area, 512, 7) - 3;
                } else to += refine(s->low_mono + from, s->low_mono + to - 1, band->window, 3) - 1;
                crossfade(l + from, l + to, left, band, j.fit);
                crossfade(r + from, r + to, right, band, j.fit);
                s->joins++;
                *next = to + band->fade;
                return band->fade;
            }
        }
    }
    l += from; r += from;
    copy(l, left, band->step); copy(r, right, band->step);
    *next = from + band->step;
    return band->step;
}

void stretch_init(Stretch *s)
{
    int32_t *p = (int32_t *)s;
    for (unsigned i = sizeof *s / 4; i; i--) *p++ = 0;
    s->position = s->from_high = HISTORY;
    s->from_low = HISTORY / LOW;
}

void stretch_start(Stretch *s, int32_t off)
{
    stretch_init(s);
    s->position += off >> 16;
    s->fraction = off & 0xffff;
}

int stretch_wants(const Stretch *s, uint32_t speed)
{
    int n = s->position + (int)((HOP + 768) * speed >> 16) + 2600 + 384 - s->filled;
    return n > 0 ? (n + CHUNK - 1) & -CHUNK : 0;
}

static void shift_down(int16_t *p, int drop, int keep)
{
    int32_t *to = (int32_t *)p; const int32_t *from = (const int32_t *)(p + drop);
    for (keep = (keep + 7) >> 3; keep > 0; keep--, from += 4, to += 4) {       /* up to 7 more than needed */
        int32_t a = from[0], b = from[1], c = from[2], d = from[3];
        to[0] = a; to[1] = b; to[2] = c; to[3] = d;
    }
}

/* Drop the input that no join can reach any more. */
static void compact(Stretch *s)
{
    int drop = (s->position - HISTORY) & -(CHUNK * 2);
    for (int c = 0; c < 2; c++) {
        shift_down(s->high[c], drop, s->filled - drop);
        shift_down(s->down[c], drop / LOW, s->downs - drop / LOW);
        shift_down(s->low[c], drop / LOW, s->lows - drop / LOW);
    }
    shift_down(s->low_mono, drop / LOW, s->lows - drop / LOW);
    shift_down(s->high_quarter, drop / QUARTER, s->quarters - drop / QUARTER);
    shift_down(s->level, drop / CHUNK, (s->split - drop) / CHUNK);
    shift_down(s->rise, drop / CHUNK, (s->split - drop) / CHUNK);
    s->filled -= drop; s->split -= drop; s->position -= drop; s->from_high -= drop;
    s->downs -= drop / LOW; s->lows -= drop / LOW; s->from_low -= drop / LOW;
    s->quarters -= drop / QUARTER;
}

/* 16 * 10 log10(v), good to 0.3 dB */
static int decibels(uint32_t v)
{
    int n = 0;
    while (v >= 1 << 16) { v >>= 8; n += 8; }
    while (v >= 512) { v >>= 1; n++; }
    while (v < 256) { v <<= 1; n--; }
    return ((n + 7) * 256 + (int)v) * 771 >> 12;        /* 48.16 / 256 */
}

#define KEEP(v) __asm__("" : "+r"(v))
/* Level of 64 frames above 2 kHz, and how much louder that is than 4 to 6 ms before. */
static void watch_hits(Stretch *s, const int16_t *m)
{
    int32_t x1 = s->x1, x2 = s->x2, y1 = s->y1, y2 = s->y2;
    uint32_t energy = 0;
    int32_t gain = HP_B, back1 = HP_A1, back2 = HP_A2;
    KEEP(gain); KEEP(back1); KEEP(back2);               /* in registers */
#define ONE(x1, x2, y1, y2)     /* leaves the new x and y in x2 and y2 */ \
        { int32_t x = *m++; y2 = (gain * (x - 2 * x1 + x2) - back1 * y1 - back2 * y2 + 8192) >> 14; x2 = x; energy += (uint32_t)(y2 * y2) >> 6; }
    for (int i = CHUNK / 2; i; i--) { ONE(x1, x2, y1, y2) ONE(x2, x1, y2, y1) }
#undef ONE
    s->x1 = x1; s->x2 = x2; s->y1 = y1; s->y2 = y2;
    int b = s->split / CHUNK, before;
    s->level[b] = decibels(energy + 27);
    if (b < 4) { s->rise[b] = 0; return; }
    before = s->level[b - 4] > s->level[b - 3] ? s->level[b - 4] : s->level[b - 3];
    s->rise[b] = s->level[b] > before ? s->level[b] - before : 0;
}

/* Take the bass out of the next 64 frames of input and note what the searches need. */
static void split_chunk(Stretch *s)
{
    int at = s->split;
    for (int c = 0; c < 2; c++) {
        int16_t *h = s->high[c] + at; const int16_t *low = s->low[c] + at / LOW - 4;
        for (int i = 0; i < CHUNK / LOW; i++, low++, h += LOW) take_bass(low, h);
    }
    int16_t *m = s->mono + CHUNK;                       /* behind the chunk before */
    copy(m, s->mono, CHUNK);
    mono(s, at, m, CHUNK);
    watch_hits(s, m);
    s->split = at + CHUNK;
    int n = (s->split - 9 + 3) / QUARTER - s->quarters;         /* sample k needs frames 4k - 6 to 4k + 9 */
    if (s->quarters < 2) { s->quarters = 2; n -= 2; }
    if (n > CHUNK / QUARTER) n = CHUNK / QUARTER;
    if (n > 0) {
        int16_t *to = s->high_quarter + s->quarters;
        uint32_t energy = 0;
        m += s->quarters * QUARTER - 6 - at;            /* 62 frames back */
        for (int i = 0; i < n; i++) {
            int32_t v = dot16(m + i * QUARTER, quarter_taps) >> 15;
            *to++ = v; energy += (uint32_t)(v * v) >> 4;
        }
        s->quarters += n;
        s->loud_high += ((int32_t)(energy / n << 4) - (int32_t)s->loud_high) >> 9;
    }
}

void stretch_feed(Stretch *s, const int16_t *frames, int count)
{
    if (s->filled + count > FRAMES) compact(s);
    for (; count > 0; count -= CHUNK) {
        int16_t *l = s->high[0] + s->filled, *r = s->high[1] + s->filled;
        for (int i = CHUNK; i; i--) { *l++ = *frames++; *r++ = *frames++; }
        s->filled += CHUNK;
        for (; s->downs * LOW + 28 <= s->filled; s->downs++) {          /* centred on frame 8k + 3.5 */
            if (s->downs < 3) continue;
            for (int c = 0; c < 2; c++) s->down[c][s->downs] = clip((dot48(s->high[c] + s->downs * LOW - 20, down_taps) + 16384) >> 15);
        }
        for (; s->lows + 33 <= s->downs; s->lows++) {                   /* centred on frame 8k + 7.5 */
            int k = s->lows;
            if (k < 31) continue;
            for (int c = 0; c < 2; c++) s->low[c][k] = clip((dot64(s->down[c] + k - 31, cross_taps) + 16384) >> 15);
            int32_t v = s->low_mono[k] = (s->low[0][k] + s->low[1][k]) >> 1;
            s->loud_low += (v * v - (int32_t)s->loud_low) >> 10;
        }
        while (s->split / LOW + CHUNK / LOW + 3 <= s->lows) {
            if (s->split < CHUNK) { mono(s, 0, s->mono + CHUNK, CHUNK); s->split += CHUNK; } else split_chunk(s);
        }
    }
}

void stretch_hop(Stretch *s, uint32_t speed, int16_t *out)
{
    if (!s->begun) {                                    /* the filter for the bass starts with what came before */
        s->begun = 1;
        for (int c = 0; c < 2; c++)
            for (int i = 0; i < 4; i++) s->out_low[c][i] = s->low[c][s->from_low - 4 + i];
    }
    while (s->made_high < HOP)
        s->made_high += piece(s, &HIGH, 1, s->from_high, s->made_high, speed, s->out_high[0] + s->made_high, s->out_high[1] + s->made_high, &s->from_high);
    while (s->made_low < HOP / LOW + 4)
        s->made_low += piece(s, &BASS, 0, s->from_low, s->made_low, speed, s->out_low[0] + 4 + s->made_low, s->out_low[1] + 4 + s->made_low, &s->from_low);
    for (int c = 0; c < 2; c++) {
        const int16_t *low = s->out_low[c], *high = s->out_high[c]; int16_t *to = out + c;
        for (int i = HOP / LOW; i; i--, low++, high += LOW, to += 2 * LOW) add_bass(low, high, to);
        for (int i = 0; i < s->made_high - HOP; i++) s->out_high[c][i] = s->out_high[c][HOP + i];
        for (int i = 0; i < 4 + s->made_low - HOP / LOW; i++) s->out_low[c][i] = s->out_low[c][HOP / LOW + i];
    }
    s->made_high -= HOP; s->made_low -= HOP / LOW;
    uint32_t step = s->fraction + speed * HOP;
    s->position += step >> 16;
    s->fraction = step & 0xffff;
}
