/* Runs SH-2A code (integer only) and estimates its time on the CDJ-350's SH7263.
 * usage: sh2a_time <code.bin> <base> <init> <wants> <feed> <hop> <speed> <in.s16> <out.s16> [line-fill cycles]
 * Addresses in hex, as nm prints them. in.s16 and out.s16 are little-endian stereo.
 *
 * What it charges, on purpose rather too much than too little:
 *  - one instruction per cycle; the chip can often start two
 *  - mac.w 3 cycles, other multiplies 2, a result used straight after its load +1
 *  - taken branches 3 cycles, 2 with a delay slot
 *  - 8 KB code and 8 KB data cache (4 ways, 16-byte lines, write-back), emptied
 *    before every call, as if other work had thrown everything out
 *  - each line fill: 48 cycles unless given, each write-back three quarters of that.
 *    16 bytes from the 16-bit, 66 MHz SDRAM take about 14 bus cycles = 42.
 * An instruction it does not know stops the run. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint8_t mem[1 << 20];
static uint32_t base, r[16], pc, pr, mach, macl, t, q_, m_;
static uint64_t cycles, count, code_miss, data_miss, write_back, macs;
static int fill = 48, loaded = -1;

typedef struct { uint32_t tag[128][4]; uint8_t valid[128][4], dirty[128][4]; uint64_t used[128][4]; } Cache;
static Cache ic, dc; static uint64_t tick;
static int look(Cache *c, uint32_t a, int write)
{
    int s = a >> 4 & 127, v = 0; uint32_t tag = a >> 11;
    for (int w = 0; w < 4; w++) if (c->valid[s][w] && c->tag[s][w] == tag) { c->used[s][w] = ++tick; c->dirty[s][w] |= write; return 1; }
    for (int w = 0; w < 4; w++) { if (!c->valid[s][w]) { v = w; break; } if (c->used[s][w] < c->used[s][v]) v = w; }
    if (c->valid[s][v] && c->dirty[s][v]) { write_back++; cycles += fill * 3 / 4; }
    c->valid[s][v] = 1; c->tag[s][v] = tag; c->dirty[s][v] = write; c->used[s][v] = ++tick; cycles += fill;
    return 0;
}
static uint8_t *at(uint32_t a, int n)
{
    if (a - base > sizeof mem - 4 || a % n) { fprintf(stderr, "bad address %08x at pc %08x\n", a, pc); exit(2); }
    return mem + (a - base);
}
static uint32_t rd(uint32_t a, int n)
{
    uint8_t *p = at(a, n);
    if (!look(&dc, a, 0)) data_miss++;
    return n == 1 ? (uint32_t)(int8_t)*p : n == 2 ? (uint32_t)(int16_t)(p[0] << 8 | p[1]) : (uint32_t)p[0] << 24 | p[1] << 16 | p[2] << 8 | p[3];
}
static void wr(uint32_t a, int n, uint32_t v)
{
    uint8_t *p = at(a, n);
    if (!look(&dc, a, 1)) data_miss++;
    for (int i = n - 1; i >= 0; i--) { p[i] = v; v >>= 8; }
}
static uint16_t fetch(uint32_t a) { uint8_t *p = at(a, 2); if (!look(&ic, a, 0)) code_miss++; return p[0] << 8 | p[1]; }

static void step(void);
static void jump(uint32_t to, int slot) { if (slot) { step(); cycles += 1; } else cycles += 2; pc = to; }
#define UNKNOWN do { fprintf(stderr, "unknown instruction %04x at %08x\n", op, pc - 2); exit(2); } while (0)

static void step(void)
{
    uint16_t op = fetch(pc); uint32_t here = pc; pc += 2; cycles++; count++;
    int n = op >> 8 & 15, m = op >> 4 & 15, d = op & 15; int32_t i8 = (int8_t)op; uint32_t u8 = op & 255;
    if (loaded >= 0) {      /* any mention of the register counts as a use */
        if (n == loaded || m == loaded || ((op >> 12 == 8 || op >> 12 == 12) && loaded == 0)) cycles++;
        loaded = -1;
    }
    uint64_t x; uint32_t v;
    switch (op >> 12) {
    case 0:
        switch (d) {
        case 0: case 1: {   /* movi20, movi20s */
            uint32_t low = fetch(pc); pc += 2; v = (uint32_t)((int32_t)((uint32_t)(m << 16 | low) << 12) >> 12);
            r[n] = d ? v << 8 : v; return; }
        case 2: if (m == 0) { r[n] = t; return; } UNKNOWN;
        case 3: if (m == 0) { v = r[n] + here + 4; pr = here + 4; jump(v, 1); return; } if (m == 2) { v = r[n] + here + 4; jump(v, 1); return; } if (m == 8) return; UNKNOWN;
        case 4: wr(r[n] + r[0], 1, r[m]); return;
        case 5: wr(r[n] + r[0], 2, r[m]); return;
        case 6: wr(r[n] + r[0], 4, r[m]); return;
        case 7: macl = r[n] * r[m]; cycles++; return;
        case 8: if (op == 0x0008) { t = 0; return; } if (op == 0x0018) { t = 1; return; } if (op == 0x0028) { mach = macl = 0; return; } if (op == 0x0068) { t = !t; return; } UNKNOWN;
        case 9: if (op == 0x0009) return; if (op == 0x0019) { q_ = m_ = t = 0; return; } if (m == 2) { r[n] = t; return; } if (m == 3) { r[n] = !t; return; } UNKNOWN;
        case 10: r[n] = m == 0 ? mach : m == 1 ? macl : pr; if (m > 2) UNKNOWN; loaded = n; return;
        case 11: if (op == 0x000b) { jump(pr, 1); return; } if (op == 0x006b) { jump(pr, 0); return; } if (m == 7) { r[0] = r[n]; jump(pr, 0); return; } UNKNOWN;
        case 12: r[n] = rd(r[m] + r[0], 1); loaded = n; return;
        case 13: r[n] = rd(r[m] + r[0], 2); loaded = n; return;
        case 14: r[n] = rd(r[m] + r[0], 4); loaded = n; return;
        default: UNKNOWN;
        }
    case 1: wr(r[n] + d * 4, 4, r[m]); return;
    case 2:
        switch (d) {
        case 0: wr(r[n], 1, r[m]); return;
        case 1: wr(r[n], 2, r[m]); return;
        case 2: wr(r[n], 4, r[m]); return;
        case 4: v = r[m]; r[n] -= 1; wr(r[n], 1, v); return;
        case 5: v = r[m]; r[n] -= 2; wr(r[n], 2, v); return;
        case 6: v = r[m]; r[n] -= 4; wr(r[n], 4, v); return;
        case 7: q_ = r[n] >> 31; m_ = r[m] >> 31; t = q_ != m_; return;
        case 8: t = !(r[n] & r[m]); return;
        case 9: r[n] &= r[m]; return;
        case 10: r[n] ^= r[m]; return;
        case 11: r[n] |= r[m]; return;
        case 13: r[n] = r[m] << 16 | r[n] >> 16; return;
        case 14: macl = (r[n] & 0xffff) * (r[m] & 0xffff); cycles++; return;
        case 15: macl = (int32_t)(int16_t)r[n] * (int16_t)r[m]; cycles++; return;
        default: UNKNOWN;
        }
    case 3:
        switch (d) {
        case 0: t = r[n] == r[m]; return;
        case 1: {   /* 32-bit load and store with a 12-bit displacement */
            uint32_t w = fetch(pc), k = w & 0xfff; pc += 2;
            switch (w >> 12) {
            case 0: wr(r[n] + k, 1, r[m]); return;
            case 1: wr(r[n] + k * 2, 2, r[m]); return;
            case 2: wr(r[n] + k * 4, 4, r[m]); return;
            case 4: r[n] = rd(r[m] + k, 1); break;
            case 5: r[n] = rd(r[m] + k * 2, 2); break;
            case 6: r[n] = rd(r[m] + k * 4, 4); break;
            case 8: r[n] = rd(r[m] + k, 1) & 255; break;
            case 9: r[n] = rd(r[m] + k * 2, 2) & 0xffff; break;
            default: UNKNOWN;
            }
            loaded = n; return; }
        case 2: t = r[n] >= r[m]; return;
        case 3: t = (int32_t)r[n] >= (int32_t)r[m]; return;
        case 4: {
            uint32_t old = q_, b = r[m], a; q_ = r[n] >> 31; a = r[n] << 1 | t;
            uint32_t res = old == m_ ? a - b : a + b, carry = old == m_ ? res > a : res < a;
            q_ = q_ ^ m_ ^ carry; r[n] = res; t = q_ == m_; return; }
        case 5: x = (uint64_t)r[n] * r[m]; mach = x >> 32; macl = x; cycles++; return;
        case 6: t = r[n] > r[m]; return;
        case 7: t = (int32_t)r[n] > (int32_t)r[m]; return;
        case 8: r[n] -= r[m]; return;
        case 10: x = (uint64_t)r[n] - r[m] - t; r[n] = x; t = x >> 32 & 1; return;
        case 12: r[n] += r[m]; return;
        case 13: x = (uint64_t)((int64_t)(int32_t)r[n] * (int32_t)r[m]); mach = x >> 32; macl = x; cycles++; return;
        case 14: x = (uint64_t)r[n] + r[m] + t; r[n] = x; t = x >> 32; return;
        case 15: v = r[n] + r[m]; t = (~(r[n] ^ r[m]) & (r[n] ^ v)) >> 31; r[n] = v; return;
        default: UNKNOWN;
        }
    case 4:
        if (d == 12) { int s = r[m]; r[n] = s >= 0 ? r[n] << (s & 31) : (s & 31) ? (uint32_t)((int32_t)r[n] >> (32 - (s & 31))) : (uint32_t)((int32_t)r[n] >> 31); return; }
        if (d == 13) { int s = r[m]; r[n] = s >= 0 ? r[n] << (s & 31) : (s & 31) ? r[n] >> (32 - (s & 31)) : 0; return; }
        if (d == 15) {
            int32_t a, b; a = rd(r[n], 2); r[n] += 2; b = rd(r[m], 2); r[m] += 2;
            x = ((uint64_t)mach << 32 | macl) + (uint64_t)((int64_t)a * b); mach = x >> 32; macl = x; cycles += 2; macs++; return; }
        switch (u8) {
        case 0x00: case 0x20: t = r[n] >> 31; r[n] <<= 1; return;
        case 0x01: t = r[n] & 1; r[n] >>= 1; return;
        case 0x21: t = r[n] & 1; r[n] = (int32_t)r[n] >> 1; return;
        case 0x04: t = r[n] >> 31; r[n] = r[n] << 1 | t; return;
        case 0x05: t = r[n] & 1; r[n] = r[n] >> 1 | t << 31; return;
        case 0x24: v = r[n] >> 31; r[n] = r[n] << 1 | t; t = v; return;
        case 0x25: v = r[n] & 1; r[n] = r[n] >> 1 | t << 31; t = v; return;
        case 0x08: r[n] <<= 2; return; case 0x18: r[n] <<= 8; return; case 0x28: r[n] <<= 16; return;
        case 0x09: r[n] >>= 2; return; case 0x19: r[n] >>= 8; return; case 0x29: r[n] >>= 16; return;
        case 0x10: t = !--r[n]; return;
        case 0x11: t = (int32_t)r[n] >= 0; return;
        case 0x15: t = (int32_t)r[n] > 0; return;
        case 0x0b: v = r[n]; pr = here + 4; jump(v, 1); return;
        case 0x2b: v = r[n]; jump(v, 1); return;
        case 0x4b: v = r[n]; pr = here + 2; jump(v, 0); return;
        case 0x0a: mach = r[n]; return; case 0x1a: macl = r[n]; return; case 0x2a: pr = r[n]; return;
        case 0x22: r[n] -= 4; wr(r[n], 4, pr); return;
        case 0x26: pr = rd(r[n], 4); r[n] += 4; return;
        case 0x02: r[n] -= 4; wr(r[n], 4, mach); return; case 0x12: r[n] -= 4; wr(r[n], 4, macl); return;
        case 0x06: mach = rd(r[n], 4); r[n] += 4; return; case 0x16: macl = rd(r[n], 4); r[n] += 4; return;
        case 0x80: r[n] *= r[0]; cycles++; return;                                           /* mulr */
        case 0x8b: wr(r[n], 1, r[0]); r[n] += 1; return; case 0x9b: wr(r[n], 2, r[0]); r[n] += 2; return; case 0xab: wr(r[n], 4, r[0]); r[n] += 4; return;
        case 0xcb: r[n] -= 1; r[0] = rd(r[n], 1); loaded = 0; return; case 0xdb: r[n] -= 2; r[0] = rd(r[n], 2); loaded = 0; return; case 0xeb: r[n] -= 4; r[0] = rd(r[n], 4); loaded = 0; return;
        case 0x84: r[n] = r[0] ? r[n] / r[0] : 0; cycles += 33; return;                       /* divu */
        case 0x94: r[n] = r[0] ? (uint32_t)((int32_t)r[n] / (int32_t)r[0]) : 0; cycles += 35; return;
        default: break;
        }
        if (u8 == 0xf1) { if (n == 15) { r[15] -= 4; wr(r[15], 4, pr); n = 14; } for (int k = n; k >= 0; k--) { r[15] -= 4; wr(r[15], 4, r[k]); cycles++; } return; }
        if (u8 == 0xf5) { for (int k = 0; k <= (n == 15 ? 14 : n); k++) { r[k] = rd(r[15], 4); r[15] += 4; cycles++; } if (n == 15) { pr = rd(r[15], 4); r[15] += 4; } return; }
        if (u8 == 0xf0) { r[15] -= 4; wr(r[15], 4, pr); for (int k = 14; k >= n; k--) { r[15] -= 4; wr(r[15], 4, r[k]); cycles++; } return; }
        if (u8 == 0xf4) { for (int k = n; k <= 14; k++) { r[k] = rd(r[15], 4); r[15] += 4; cycles++; } pr = rd(r[15], 4); r[15] += 4; return; }
        UNKNOWN;
    case 5: r[n] = rd(r[m] + d * 4, 4); loaded = n; return;
    case 6:
        switch (d) {
        case 0: r[n] = rd(r[m], 1); loaded = n; return;
        case 1: r[n] = rd(r[m], 2); loaded = n; return;
        case 2: r[n] = rd(r[m], 4); loaded = n; return;
        case 3: r[n] = r[m]; return;
        case 4: v = rd(r[m], 1); r[m] += 1; r[n] = v; loaded = n; return;
        case 5: v = rd(r[m], 2); r[m] += 2; r[n] = v; loaded = n; return;
        case 6: v = rd(r[m], 4); r[m] += 4; r[n] = v; loaded = n; return;
        case 7: r[n] = ~r[m]; return;
        case 8: v = r[m]; r[n] = (v & 0xffff0000) | (v >> 8 & 255) | (v & 255) << 8; return;
        case 9: r[n] = r[m] << 16 | r[m] >> 16; return;
        case 10: x = (uint64_t)0 - r[m] - t; r[n] = x; t = x >> 32 & 1; return;
        case 11: r[n] = -r[m]; return;
        case 12: r[n] = r[m] & 255; return; case 13: r[n] = r[m] & 0xffff; return;
        case 14: r[n] = (int8_t)r[m]; return; default: r[n] = (int16_t)r[m]; return;
        }
    case 7: r[n] += i8; return;
    case 8:
        switch (n) {
        case 0: wr(r[m] + d, 1, r[0]); return; case 1: wr(r[m] + d * 2, 2, r[0]); return;
        case 4: r[0] = rd(r[m] + d, 1); loaded = 0; return; case 5: r[0] = rd(r[m] + d * 2, 2); loaded = 0; return;
        case 8: t = r[0] == (uint32_t)i8; return;
        case 9: if (t) jump(here + 4 + i8 * 2, 0); return;
        case 11: if (!t) jump(here + 4 + i8 * 2, 0); return;
        case 13: if (t) jump(here + 4 + i8 * 2, 1); return;
        case 15: if (!t) jump(here + 4 + i8 * 2, 1); return;
        default: UNKNOWN;
        }
    case 9: r[n] = rd(here + 4 + u8 * 2, 2); loaded = n; return;
    case 10: case 11: { int32_t k = (int32_t)((uint32_t)op << 20) >> 20; if (op >> 12 == 11) pr = here + 4; jump(here + 4 + k * 2, 1); return; }
    case 12:
        switch (n) {
        case 7: r[0] = (here & ~3u) + 4 + u8 * 4; return;
        case 8: t = !(r[0] & u8); return; case 9: r[0] &= u8; return; case 10: r[0] ^= u8; return; case 11: r[0] |= u8; return;
        default: UNKNOWN;
        }
    case 13: r[n] = rd((here & ~3u) + 4 + u8 * 4, 4); loaded = n; return;
    case 14: r[n] = i8; return;
    default: UNKNOWN;
    }
}

static uint32_t call(uint32_t f, uint32_t a, uint32_t b, uint32_t c)
{
    r[4] = a; r[5] = b; r[6] = c; r[15] = base + sizeof mem - 64; pr = 0xfffffff0; pc = f; loaded = -1;
    while (pc != 0xfffffff0) step();
    return r[0];
}
static void cold(void) { memset(&ic, 0, sizeof ic); memset(&dc, 0, sizeof dc); }

int main(int argc, char **argv)
{
    if (argc < 10) return 1;
    uint32_t f[4]; base = strtoul(argv[2], 0, 16);
    for (int i = 0; i < 4; i++) f[i] = strtoul(argv[3 + i], 0, 16);
    uint32_t speed = (uint32_t)(atof(argv[7]) * 65536 + .5);
    FILE *code = fopen(argv[1], "rb"), *in = fopen(argv[8], "rb"), *out = fopen(argv[9], "wb");
    if (!code || !in || !out) return 1;
    if (argc > 10) fill = atoi(argv[10]);
    if (!fread(mem, 1, 0x40000, code)) return 1;
    const uint32_t S = base + 0x40000, FEED = base + 0x60000, OUT = base + 0x80000;
    uint64_t sum = 0, worst = 0, hops = 0, misses = 0; static uint8_t b[65536]; static uint64_t each[200000];
    cold(); call(f[0], S, 0, 0); count = macs = 0;
    for (;;) {
        cold(); cycles = 0; code_miss = data_miss = 0;
        uint32_t n = call(f[1], S, speed, 0);
        if (n) {
            if (n * 4 > sizeof b || fread(b, 4, n, in) != n) break;
            for (uint32_t i = 0; i < n * 2; i++) { mem[0x60000 + 2 * i] = b[2 * i + 1]; mem[0x60001 + 2 * i] = b[2 * i]; }
            call(f[2], S, FEED, n);
        }
        call(f[3], S, speed, OUT);
        for (int i = 0; i < 1536; i++) { b[2 * i] = mem[0x80001 + 2 * i]; b[2 * i + 1] = mem[0x80000 + 2 * i]; }
        fwrite(b, 4, 768, out);
        if (hops) { sum += cycles; misses += code_miss + data_miss; if (cycles > worst) worst = cycles; if (hops < 200000) each[hops] = cycles; }   /* the first call also fills the input */
        hops++;
    }
    if (hops < 2) return 1;
    double calls = hops - 1, per = 768 / 44100. * 200e6; int over = 0;
    for (uint64_t i = 1; i < hops && i < 200000; i++) over += each[i] > per * .15;
    printf("speed %s, line fill %d: average %.1f%% of the processor (%.1f million cycles a second), slowest call %.1f%% (%.2f ms of 17.4), %.1f%% of calls above 15%%; %.0f instructions, %.0f mac.w, %.0f line fills a call\n",
           argv[7], fill, 100 * sum / calls / per, sum / calls * 44100 / 768 / 1e6, 100 * worst / per, worst / 200e3, 100 * over / calls, count / (double)hops, macs / (double)hops, misses / calls);
    return 0;
}
