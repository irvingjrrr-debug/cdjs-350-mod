/* MASTER TEMPO by the main processor: glue between stretch.c and the player.
 *
 * Three parts share the state below:
 *  - bass_apart_message(), in the audio task, tells the DSP to play at normal speed;
 *  - run(), a task of its own, stretches the audio ahead of the read pointer;
 *  - bass_apart_block(), in the feeder interrupt, plays the stretched blocks and
 *    moves the read pointer through the original audio at the wanted tempo.
 * After a jump (cue, search, track change) the original audio plays on at normal
 * speed until the stretcher has caught up, about 50 ms. At -16% that is 8 ms too
 * far. So the stretched audio does not begin where the original one stops, but
 * where the music must be by then: stretch_start() is told how far off the
 * original will be, and joins the two there as it joins any two pieces. What is
 * left (debt) is made good by stretching up to 1% more or less, 3% if it is much.
 * In a loop the task reads on from the loop's start when it reaches the end, just
 * as the player will. It notes each of these wraps; the interrupt checks that the
 * player makes the same one, and starts afresh if not (loop left, or changed).
 */
#include "c350.h"
#include "stretch.h"

#define TARGET_SPEED    C350_U32(0x0CD48468)    /* 0x80000 = normal, bit 22 = MASTER TEMPO */
#define KEEP_PITCH      0x400000u
#define NORMAL          0x480000u           /* with MASTER TEMPO still on: switching that off clicks */
#define SPEED_MESSAGE   ((volatile u8 *)0x0C7E4FD3)     /* bytes 3 to 5: the speed */
#define SPEED_PENDING   C350_U8(0x0C7E4F1D)
#define set_flag        C350_FN(0x0C0BE2D2, int, (int id, u32 bits))
#define create_task     C350_FN(0x0C0BB96E, int, (int id, const void *task))
#define start_task      C350_FN(0x0C0BBDCA, int, (int id, int code))
#define sleep_ms        C350_FN(0x0C0C2AF0, int, (int ms))
/* The firmware has a "DB_Test_TASK" that nothing creates; its number is free. */
#define TASK_ID         17
#define TASK_PRIORITY   2       /* above the decoder, which works without a pause after a load */

enum {
    BLOCK = 84,                         /* frames */
    HOP_BLOCKS = HOP / BLOCK,
    SLOTS = 32,                         /* 61 ms */
    FILL = 24,                          /* blocks to keep ready */
    LEAD = 28,                          /* blocks from a jump to the first stretched one */
    RING_BLOCKS = C350_PCM_RING_SLOTS * C350_BLOCKS_PER_FRAME,
    RING_FRAMES = RING_BLOCKS * BLOCK,
    SETTLED = 10,                       /* checks, 4 ms apart, before it takes over */
    WRAPS = 32,                         /* loop wraps read ahead of the player */
    NO_WRAP = 0x7FFFFFFF,
    MOST_OFF = 1088                     /* frames that stretch_start() can make good; -40% needs 941 */
};
#define LIMIT (4410 << 16)              /* 0.1 s */
enum { IDLE, READY, RUNNING, LOST, STOPPING };

typedef struct { u32 frames[BLOCK]; } Block;

static Stretch stretch;
static Block queue[SLOTS];
static s32 played_to[SLOTS];            /* source blocks from the start to the end of this one */
static s32 rest[SLOTS];                 /* and the part of a block after that, frames x65536 */
static volatile u32 made, played;       /* blocks, ever growing */
static volatile u8 phase, active, created;
static volatile u32 start_at, clock, expected, jumps;    /* clock counts blocks while active */
static volatile s32 advanced;           /* source blocks that the read pointer went since the start */
static volatile s32 settled;            /* debt that the start makes good, frames x65536 */
static struct { u16 out, in; } wraps[WRAPS];                       /* ring blocks */
static volatile u32 wraps_read, wraps_played;
static volatile u8 follow, repeating;
static volatile s32 debt;               /* frames x65536, only the interrupt writes it */
static s32 paid;                        /* the same, only the task writes it */
static u32 feed_at;                     /* ring frame to read next */
static u32 loop[5], loop_id;            /* the loop being read, see quant_loops_now() */
static s32 to_wrap;                     /* frames to read until its end */
static s32 used;                        /* source used since the start, frames x65536, less whole blocks */
static s32 blocks;                      /* the whole blocks */
static u32 stack[2048];
volatile u32 bass_apart_counts[8];      /* for tests: starts, underruns, jumps, late, hops, plain, stops, no data */

#define copy_block      C350_FN(0x0C06DF68, void, (const u32 *frames))  /* 84 frames to the DSP's buffer */
#define build_message   C350_FN(0x0C006D6E, void, (void))
#define exchange        C350_FN(0x0C06F000, void, (volatile u8 *send, volatile u8 *receive, int count, int slot))

/* mods/quant_loops, with quant_loops.patch */
extern void quant_loops_jumped(u32 from, u32 to);
extern void quant_loops_moved(int blocks);
extern u32 quant_loops_now(u32 now[5]);
extern int quant_loops_find(u32 pos);

static u32 ring_block(void) { return (C350_PCM_READ_PTR - C350_PCM_RING_BASE) / C350_PCM_BLOCK_BYTES; }
static u32 speed16(void) { return (TARGET_SPEED & 0x3FFFFF) >> 3; }

static int can_run(void)
{
    u32 speed = speed16();
    return C350_IS_USB_MODE == 1 && C350_AUDIO_CD_MODE == 0 && C350_AUDIO_ALT_FILL == 0
        && (C350_PLAYER_STATE == C350_STATE_PLAYING || C350_PLAYER_STATE == C350_STATE_LOOPING) && !repeating
        && C350_MASTER_TEMPO == 1 && (TARGET_SPEED & KEEP_PITCH)
        && speed >= 39322 && speed <= 76022;            /* -40% to +16% */
}

/* Loops that the quantize mod doesn't run (no beat grid, QUANTIZE off) are left to the DSP. */
static int loop_known(void)
{
    u32 now[5];
    return (!C350_LOOP_ACTIVE && !C350_AUDIO_LOOP_PLAYING) || quant_loops_now(now);
}


/* ---- the feeder interrupt ---- */

static void mix(u32 *to, const u32 *from, const u32 *into)
{
    const s16 *a = (const s16 *)from, *b = (const s16 *)into; s16 *out = (s16 *)to;
    for (int i = 0; i < BLOCK; i++)
        for (int c = 0; c < 2; c++, a++, b++) *out++ = *a + (((*b - *a) * (i + 1) * 780) >> 16);
}

static void play_block(const u32 *frames)
{
    static u32 mixed[BLOCK];
    static s32 gap;                     /* how far the music is ahead of the read pointer, frames x65536 */
    u32 at = C350_PCM_READ_PTR, step = 1;
    const u32 *play = frames;

    if (!active && phase == IDLE) { copy_block(frames); return; }
    if (C350_AUDIO_CD_MODE || C350_AUDIO_ALT_FILL || (u32)frames != at) {
        if (phase != IDLE) phase = LOST;
        copy_block(frames);
        return;
    }
    if (follow && wraps_read != wraps_played) {         /* at the end of the loop? */
        u32 k = wraps_played % WRAPS, here = (at - C350_PCM_RING_BASE) / C350_PCM_BLOCK_BYTES;
        u32 past = ((expected - C350_PCM_RING_BASE) / C350_PCM_BLOCK_BYTES + RING_BLOCKS - wraps[k].out) % RING_BLOCKS;
        if (past < 3) {
            wraps_played++;
            expected = (here + RING_BLOCKS - wraps[k].in) % RING_BLOCKS == past ? at : 0;
        }
    }
    if (at != expected) {
        jumps++; bass_apart_counts[2]++;
        if (phase != IDLE) phase = LOST;
    }
    if (phase == READY && clock == start_at) { phase = RUNNING; advanced = 0; debt -= settled; bass_apart_counts[0]++; }
    clock++;
    if (phase == RUNNING || (phase == STOPPING && made != played)) {
        if (made == played) { phase = LOST; bass_apart_counts[1]++; }
        else {
            u32 k = played % SLOTS;
            play = queue[k].frames;
            if (phase == STOPPING) { mix(mixed, play, frames); play = mixed; phase = IDLE; gap = 0; bass_apart_counts[6]++; }
            else {
                /* The read pointer waits, or goes two blocks at a time, until it is where the music is. */
                s32 behind = played_to[k] - advanced;
                step = behind < 0 ? 0 : behind > 2 ? 2 : behind;
                advanced += step; played++;
                gap = (played_to[k] - advanced) * (BLOCK << 16) + rest[k];
            }
        }
    } else if (phase == STOPPING) phase = IDLE;
    if (play == frames && active) {
        debt += gap; gap = 0;                           /* it goes on from the pointer */
        debt += (s32)(speed16() - 65536) * BLOCK;
        if (debt - paid > LIMIT) debt = paid + LIMIT;
        if (debt - paid < -LIMIT) debt = paid - LIMIT;
        bass_apart_counts[5]++;
    }
    copy_block(play);
    if (step != 1) quant_loops_moved((int)step - 1);
    /* The feeder adds one block after this call and wraps at the end of the ring. */
    at += (step - 1) * C350_PCM_BLOCK_BYTES;
    if ((s32)(at - (C350_PCM_RING_BASE + RING_BLOCKS * C350_PCM_BLOCK_BYTES)) >= 0) at = C350_PCM_RING_BASE;
    C350_PCM_READ_PTR = at;
    at += C350_PCM_BLOCK_BYTES;
    expected = at >= C350_PCM_RING_BASE + RING_BLOCKS * C350_PCM_BLOCK_BYTES ? C350_PCM_RING_BASE : at;
}

/* The read pointer as a place in the track: 1/75 s frame * 7 + block. */
static u32 position(void)
{
    u32 block = ring_block();
    return c350_ring_sector_to_frame((int)(block / C350_BLOCKS_PER_FRAME)) * C350_BLOCKS_PER_FRAME + block % C350_BLOCKS_PER_FRAME;
}

/* Replaces 0x0C06E85A to 0x0C06E8F3 of the feeder ISR, which picks a block of
 * the ring and copies it: the next one, or the one LOOP DIVIDE repeats. */
void bass_apart_block(void)
{
    static u32 away, held;
    static u32 next_at, next_position;      /* where the play goes on if nothing jumps */
    volatile u8 *command = (volatile u8 *)0x0C7E4ED0;
    volatile u32 *repeat = (volatile u32 *)0x0C7E5034;
    if (C350_PCM_READ_PTR != next_at && C350_IS_USB_MODE == 1 && C350_AUDIO_CD_MODE == 0)
        quant_loops_jumped(next_position, position());
    u32 at = C350_PCM_READ_PTR;
    int next = (command[7] == 4 && C350_U8(0x0CD48BC2) == 0)
        || (command[7] == 20 && !(command[6] == 1 && command[5] == 16))
        || C350_U32(0x0C1AB7D0) == 0xFFFFFFFF || !C350_AUDIO_LOOP_PLAYING;
    /* In a loop the player takes its blocks from *repeat, which is the read pointer
     * as long as LOOP DIVIDE repeats nothing. One block apart now and then is only
     * the wrap; more is a repeat, and then the DSP does the stretching. */
    if (next) away = held = 0;
    else {
        if (*repeat == 0xFFFFFFFF) *repeat = at;
        if (*repeat == at) { away = 0; if (held) held--; }
        else if (++away >= 3) { away = 3; held = 1000; }
        if (!active || held) at = *repeat;
    }
    repeating = held != 0;
    play_block((const u32 *)at);
    next_position = position() + 1;
    next_at = C350_PCM_READ_PTR + C350_PCM_BLOCK_BYTES;
    if (next_at >= C350_PCM_RING_BASE + RING_BLOCKS * C350_PCM_BLOCK_BYTES) next_at = C350_PCM_RING_BASE;
}

/* ---- the task ---- */

/* Take up a loop that was set, changed or left. 0: read past its end already. */
static int check_loop(void)
{
    u32 now[5], id = quant_loops_now(now);
    if (id == loop_id) return 1;
    loop_id = id;
    to_wrap = NO_WRAP;
    if (!id) return 1;
    for (int i = 0; i < 5; i++) loop[i] = now[i];
    u32 block = feed_at / BLOCK;
    u32 at = c350_ring_sector_to_frame((int)(block / C350_BLOCKS_PER_FRAME)) * C350_BLOCKS_PER_FRAME + block % C350_BLOCKS_PER_FRAME;
    to_wrap = (s32)(loop[0] - at) * BLOCK - (s32)(feed_at % BLOCK);
    return to_wrap > 0;
}

/* Move the reading place on, back to the loop's start at its end. */
static void read_on(u32 frames)
{
    feed_at = (feed_at + frames) % RING_FRAMES;
    if (to_wrap == NO_WRAP) return;
    to_wrap -= (s32)frames;
    if (to_wrap > 0) return;
    int in = quant_loops_find(loop[2]);
    if (in < 0) { to_wrap = NO_WRAP; return; }          /* no longer in memory: the player will jump */
    wraps[wraps_read % WRAPS].out = feed_at / BLOCK;
    wraps[wraps_read % WRAPS].in = in;
    wraps_read++;
    feed_at = (u32)in * BLOCK;
    u32 n = loop[3] + loop[1], d = 40 * loop[4];        /* the next pass, as in quant_loops.c */
    loop[1] = n % d;
    to_wrap = (s32)(n / d) * BLOCK;
}

static u32 at_most(u32 n) { return to_wrap < (s32)n ? (u32)to_wrap : n; }

/* Make 8 blocks. 0: not now, the player has not decoded that far yet. */
static int make_hop(void)
{
    u32 speed = speed16();
    s32 owed = phase == RUNNING ? debt - paid : 0, most = 6 << 16;             /* 6 frames in 672: 0.9% */
    if (owed > 441 << 16 || owed < -(441 << 16)) most = 20 << 16;       /* 10 ms off or more: 3% */
    if (owed > most) owed = most;
    if (owed < -most) owed = -most;
    speed += owed / HOP;
    if (!check_loop()) { phase = LOST; return 0; }
    int n = stretch_wants(&stretch, speed);
    u32 from_here = feed_at, end = C350_RING_WRITE_INDEX * 588u;
    if (!loop_id) {                                     /* count from the player: feed_at may be past the end */
        from_here = ring_block() * BLOCK;
        u32 further = (feed_at + RING_FRAMES - from_here) % RING_FRAMES;
        if (further < RING_FRAMES / 2) n += further;
    }
    if ((end + RING_FRAMES - from_here) % RING_FRAMES < (u32)n + 1176) { bass_apart_counts[7]++; return 0; }
    n = stretch_wants(&stretch, speed);
    const u32 *ring = (const u32 *)C350_PCM_RING_BASE;
    while (n > 0) {                                     /* straight from the ring, in whole chunks */
        u32 now = at_most(n);
        if (now > RING_FRAMES - feed_at) now = RING_FRAMES - feed_at;
        now -= now % CHUNK;
        if (now) {
            stretch_feed(&stretch, (const s16 *)(ring + feed_at), (int)now);
            read_on(now);
        } else {                                        /* a chunk across the loop's or the ring's end */
            u32 piece[CHUNK], *to = piece;
            for (u32 left = now = CHUNK; left; ) {
                u32 count = at_most(left);
                if (count > RING_FRAMES - feed_at) count = RING_FRAMES - feed_at;
                for (u32 i = 0; i < count; i++) *to++ = ring[feed_at + i];
                left -= count;
                read_on(count);
            }
            stretch_feed(&stretch, (const s16 *)piece, CHUNK);
        }
        n -= (int)now;
    }
    /* made is a multiple of 8 and SLOTS too, so the 8 blocks lie in a row; none of them is played before made says so. */
    stretch_hop(&stretch, speed, (s16 *)queue[made % SLOTS].frames);
    paid += owed;
    for (int b = 0; b < HOP_BLOCKS; b++) {
        u32 k = made % SLOTS;
        used += speed * BLOCK;
        while (used >= BLOCK << 16) { used -= BLOCK << 16; blocks++; }
        played_to[k] = blocks;
        rest[k] = used;
        made++;
    }
    bass_apart_counts[4]++;
    return 1;
}

/* Start 28 blocks after the block that is played now. */
static int begin(void)
{
    u32 before, now;
    s32 off;
    phase = IDLE;
    follow = 0;
    wraps_read = wraps_played = 0;
    made = played = 0;
    do {
        now = clock; before = jumps;
        off = debt - paid;
        feed_at = ring_block() * BLOCK;
        loop_id = 0; to_wrap = NO_WRAP;
        if (!check_loop()) return 0;
    } while (now != clock);
    follow = 1;
    for (u32 left = LEAD * BLOCK - HISTORY; left; ) { u32 count = at_most(left); left -= count; read_on(count); }
    start_at = now + LEAD;
    off += (s32)(speed16() - 65536) * (LEAD * BLOCK);
    if (off > MOST_OFF << 16) off = MOST_OFF << 16;
    if (off < -(MOST_OFF << 16)) off = -(MOST_OFF << 16);
    settled = off;
    stretch_start(&stretch, off);
    used = off; blocks = 0;
    while (used < 0) { used += BLOCK << 16; blocks--; }
    while (made < 16) if (!make_hop()) return 0;
    if (jumps != before) return 0;
    if ((s32)(start_at - clock) <= 0) { bass_apart_counts[3]++; return 0; }
    phase = READY;
    return 1;
}

static void tell_dsp(int on)
{
    active = on;
    SPEED_PENDING = 1;
    set_flag(2, 4);                                     /* as the player does when the speed changes */
}

static void run(void)
{
    int settled = 0, unknown = 0;
    for (;;) {
        unknown = loop_known() ? 0 : unknown + 1;       /* for a moment when a loop is set or left */
        if (!can_run() || unknown > 5) {
            settled = 0;
            if (active) tell_dsp(0);
            if (phase == RUNNING) phase = STOPPING;
            else if (phase != STOPPING) phase = IDLE;
            sleep_ms(4);
        } else if (!active) {
            if (speed16() == 65536 || ++settled < SETTLED) { sleep_ms(4); continue; }
            paid = debt;                                /* a fresh start: nothing to make good */
            tell_dsp(1);
            sleep_ms(4);
        } else if (phase == READY || phase == RUNNING) {
            if (phase == READY && (s32)(start_at - clock) < 0) { phase = LOST; continue; }      /* missed it */
            if (made - played > FILL - HOP_BLOCKS || !make_hop()) sleep_ms(2);
        } else if (!begin()) sleep_ms(8);
    }
}

/* ---- the audio task ---- */

/* The 6-byte message that tells the DSP the speed (stock: 0x0C006D6E). */
void bass_apart_message(void)
{
    static const struct { u32 attribute, extra; void (*entry)(void); s32 priority, size; void *stack; }
        task = { 0, 0, run, TASK_PRIORITY, sizeof stack, stack };
    if (!created && C350_IS_USB_MODE == 1) {
        created = 1;
        if (create_task(TASK_ID, &task) == 0) start_task(TASK_ID, 0);
    }
    build_message();
    if (active && can_run()) {
        SPEED_MESSAGE[3] = NORMAL >> 16;
        SPEED_MESSAGE[4] = 0;
        SPEED_MESSAGE[5] = 0;
    }
}

/* Builds and sends it (stock: 0x0C006EB2). */
void bass_apart_send(int slot)
{
    bass_apart_message();
    exchange(SPEED_MESSAGE, (volatile u8 *)0x0C7E4FD9, 6, (s16)slot);
}
