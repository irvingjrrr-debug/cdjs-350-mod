/* SPDX-License-Identifier: GPL-2.0-or-later */
/*
 * wave_view (CDJ-350 MAIN 1.14): a moving waveform and a phrase counter in the
 * two text rows, and the beat of the bar in the position bar.
 *
 *   hold BPM LOCK + tap TIME MODE   WAVE, WAVE+PHRASE, WAVE OFF
 *
 * The display is not limited to letters. MAIN draws every character itself with
 * the font at 0x0C13EB3A and sends the panel the dots: 13 cells of 5 x 7 in each
 * row (0x0C9B89F4 and 0x0C9B8A48, 6 bytes per cell). wave_view_pack stands in
 * front of the routine that packs them for the panel (0x0C069058), puts its own
 * dots there and gives stock its dots back afterwards. Stock's text, scrolling
 * and messages go on underneath and are never touched.
 *
 * The waveform comes from the audio ring, which holds what was played and what
 * was read ahead, so it needs no file and works for any track.
 *
 * Phrases are rekordbox's phrase analysis (tag PSSI in ANLZ0000.EXT). The
 * cue_points mod reads that file anyway and hands the tag over (c350_wave_tag).
 *
 * Contexts: wave_view_pack runs in DisplayTask, c350_wave_next_view in the key
 * task, c350_wave_tag and c350_wave_track in DjControlTask.
 */
#include "c350.h"
#include "c350_ui.h"

#define WV_PACK             C350_FN(0x0C069058, void, (void))
#define WV_DOTS             0x0C9B89F4u         /* row 1; row 2 is 0x54 further */
#define WV_ROW_STEP         0x54u
#define WV_CELL             6u
#define WV_CELLS            13u
#define WV_ROW_BYTES        (WV_CELLS * WV_CELL)
#define WV_FONT             0x0C13EB3Au         /* 6 bytes per character, 35 dots from bit 0:
                                                 * row by row from the bottom, right to left */
#define WV_STAGE            0x0C9B8170u         /* the indicators before packing */
#define WV_BAR(i)           C350_U8(WV_STAGE + 0x18u + (i))  /* [3] = first segments, 2 frame bits */
#define WV_IND_INFO         C350_U8(0x0C9B818C) /* bit 7 */
#define WV_IND_BROWSE       C350_U8(0x0C9B818F) /* bit 2 */
#define WV_UTILITY_LEVEL    C350_U8(0x0C1CAF1A)

#define WV_COLS             (WV_CELLS * 5u)     /* 65 */
#define WV_HEAD             20u                 /* the column that is heard now */
#define WV_FRAMES           3u                  /* 1/75 s per column: 40 ms, 2.6 s in view */
#define WV_TOP              5u                  /* the tallest wave; the beats are above it */
#define WV_NEW_SECTORS      24u                 /* new sectors measured in one pass */
#define WV_STEP             8u                  /* every 8th sample is enough */
#define WV_QUIET            40u
#define WV_FADE             10u                 /* per column */
#define WV_END_FRAMES       (30u * 75u)         /* the last 30 s: stock's bar warns */

volatile u32 wave_view_mode;                    /* 0 off, 1 wave under the title, 2 wave over phrase */
volatile u32 wave_view_drawn;                   /* evidence for tests */
volatile u32 wave_view_ms;                      /* time spent on them, a tick too many or too few each */
volatile u32 wave_view_beat;                    /* beat of the track, from 1; 0 = none */
volatile u32 wave_view_phrases;

/* ---- Phrases ---- */
#define WV_PHRASES          84u

static u16 wv_ph_beat[WV_PHRASES];
static u8 wv_ph_kind[WV_PHRASES];
static u32 wv_ph_mood, wv_ph_end;
/* The compiler may not move the phrases past the number that publishes them. */
#define WV_PUBLISH(n)       do { __asm__ volatile ("" : : : "memory"); wave_view_phrases = (n); } while (0)

/* +1 whenever the ring may hold another track: nothing measured before counts.
 * (Two tracks can have the same number, and their audio lies in the same places.) */
static volatile u32 wv_epoch;

/* Another track. */
void c350_wave_track(void)
{
    wave_view_phrases = 0;
    wv_epoch++;
}

/* The PSSI tag behind its first 12 bytes; rekordbox 6 and later scramble it
 * from the 7th byte on. */
void c350_wave_tag(u8 *p, u32 len)
{
    static const u8 mask[19] = {
        0xCB, 0xE1, 0xEE, 0xFA, 0xE5, 0xEE, 0xAD, 0xEE, 0xE9, 0xD2,
        0xE9, 0xEB, 0xE1, 0xE9, 0xF3, 0xE8, 0xE9, 0xF4, 0xE1
    };
    u32 n, k, mood, last = 0;

    wave_view_phrases = 0;
    __asm__ volatile ("" : : : "memory");
    if (len < 20u || p[0] || p[1] || p[2] || p[3] != 24u)
        return;
    n = ((u32)p[4] << 8) | p[5];
    if (n == 0 || n > WV_PHRASES || 20u + n * 24u > len)
        return;
    mood = ((u32)p[6] << 8) | p[7];
    if (mood == 0 || mood > 3u) {
        for (k = 6u; k < 20u + n * 24u; k++)
            p[k] ^= (u8)(mask[(k - 6u) % 19u] + n);
        mood = ((u32)p[6] << 8) | p[7];
        if (mood == 0 || mood > 3u)
            return;
    }
    wv_ph_mood = mood;
    wv_ph_end = ((u32)p[14] << 8) | p[15];
    for (k = 0; k < n; k++) {
        const u8 *e = p + 20u + k * 24u;
        u32 beat = ((u32)e[2] << 8) | e[3];

        if (beat < last)
            return;                             /* not what we think it is */
        last = beat;
        wv_ph_beat[k] = (u16)beat;
        wv_ph_kind[k] = e[5];
    }
    WV_PUBLISH(n);
}

static const char *wv_ph_name(u32 mood, u32 kind)
{
    static const char *const high[] = {"INTRO", "UP", "DOWN", "", "CHORUS", "OUTRO"};
    static const char *const other[] = {"INTRO", "VERSE 1", "VERSE 2", "VERSE 3", "VERSE 4",
                                        "VERSE 5", "VERSE 6", "BRIDGE", "CHORUS", "OUTRO"};

    if (kind == 0 || kind > (mood == 1u ? 6u : 10u))
        return "PHRASE";
    if (mood == 1u)
        return high[kind - 1u];
    if (mood == 3u && kind >= 2u && kind <= 7u)
        return kind <= 4u ? "VERSE 1" : "VERSE 2";
    return other[kind - 1u];
}

/* ---- The grid ---- */
#define WV_FRAME_OF(ms)     (((ms) * 3u + 20u) / 40u)       /* ms -> 1/75 s */

static u32 wv_grid_n(void)
{
    u32 total = C350_GRID_BEAT_COUNT, first = (u32)C350_GRID_WINDOW_INDEX * 500u;

    if (C350_GRID_WINDOW_OK == 0 || total <= first)
        return 0;
    total -= first;
    return total > 1000u ? 1000u : total;
}

/* How many beats of the window begin at or before `frame`. */
static u32 wv_beats_until(u32 frame, u32 n)
{
    u32 lo = 0, hi = n;

    while (lo < hi) {
        u32 mid = (lo + hi) >> 1;

        if (WV_FRAME_OF(C350_GRID_TIME_MS((int)mid)) > frame)
            hi = mid;
        else
            lo = mid + 1u;
    }
    return lo;
}

/* ---- Loudness ---- */
static u16 wv_level[C350_PCM_RING_SLOTS];
static u32 wv_tag[C350_PCM_RING_SLOTS];         /* frame and epoch it was measured for, 0 = never */
static u32 wv_loud, wv_budget;
static u32 wv_now_epoch;                        /* 1..0xFFF */
static u8 wv_missing;                           /* a sector in view could not be measured in this pass */

static u32 wv_wrap(s32 v)
{
    if (v < 0)
        v += (s32)C350_PCM_RING_SLOTS;
    if (v >= (s32)C350_PCM_RING_SLOTS)
        v -= (s32)C350_PCM_RING_SLOTS;
    return (u32)v;
}

/* Mean loudness of one sector of the ring, or -1 when this pass has done enough. */
static s32 wv_sector(u32 s, u32 frame)
{
    u32 tag = frame | wv_now_epoch << 20, sum = 0, k;
    const volatile s16 *p;

    if (wv_tag[s] == tag)
        return wv_level[s];
    if (wv_budget == 0) {
        wv_missing = 1;
        return -1;
    }
    wv_budget--;
    if (c350_ring_sector_to_frame((int)s) != frame) {
        wv_missing = 1;
        return -1;                              /* being replaced */
    }
    p = (const volatile s16 *)(C350_PCM_RING_BASE + s * C350_PCM_SECTOR_BYTES);
    for (k = 0; k < C350_PCM_SECTOR_BYTES / 4u; k += WV_STEP) {
        s32 v = p[k * 2u] + p[k * 2u + 1u];

        sum += (u32)(v < 0 ? -v : v);
    }
    sum /= 2u * (C350_PCM_SECTOR_BYTES / 4u / WV_STEP + 1u);
    wv_level[s] = (u16)sum;
    wv_tag[s] = tag;
    return (s32)sum;
}

static u32 wv_in_bar;                           /* 1..4 when wave_view_beat is set */
static u8 wv_high[WV_COLS];                     /* 0..WV_TOP */
static u8 wv_tick[WV_COLS];                     /* 1 = a beat, 2 = the first of a bar */

/* The columns only change when the music moves on by one, when more of it has
 * been read, or with the track or its grid. 1 = they were measured anew. */
static int wv_measure(u32 cur, u32 now)
{
    static u32 seen[7];
    s32 ahead = (s32)wv_wrap((s32)C350_RING_WRITE_INDEX - (s32)cur);
    s32 behind = (s32)wv_wrap((s32)cur - (s32)C350_RING_OLDEST);
    u32 order, n = wv_grid_n(), i, k, key[7];
    s32 left = (s32)(now / WV_FRAMES) - (s32)WV_HEAD;

    if (ahead > (s32)((WV_COLS - WV_HEAD) * WV_FRAMES))
        ahead = (WV_COLS - WV_HEAD) * WV_FRAMES;            /* more is out of view */
    if (behind > (s32)((WV_HEAD + 1u) * WV_FRAMES))
        behind = (WV_HEAD + 1u) * WV_FRAMES;
    key[0] = (u32)left;
    key[1] = wv_epoch;
    key[2] = c350_sector_track((int)cur);
    key[3] = (u32)ahead << 16 | (u32)behind;
    key[4] = n << 16 | C350_GRID_WINDOW_INDEX;
    key[5] = n ? C350_GRID_TIME_MS(0) : 0;
    key[6] = n ? C350_GRID_TIME_MS((int)n - 1) : 0;
    if (key[1] != seen[1] || key[2] != seen[2] || wv_now_epoch == 0) {
        wv_now_epoch = wv_now_epoch % 0xFFFu + 1u;
        wv_loud = 0;
        wv_missing = 1;
    }
    for (k = i = 0; k < 7u; k++) {
        i |= key[k] ^ seen[k];
        seen[k] = key[k];
    }
    if (i == 0 && !wv_missing)
        return 0;
    wv_missing = 0;
    wv_budget = WV_NEW_SECTORS;
    /* From the playhead on first, then what was played. */
    for (order = 0; order < WV_COLS; order++) {
        u32 c = order < WV_COLS - WV_HEAD ? WV_HEAD + order : WV_COLS - 1u - order, v = 0;
        s32 f = (left + (s32)c) * (s32)WV_FRAMES;

        wv_tick[c] = 0;
        for (k = 0; k < WV_FRAMES; k++, f++) {
            s32 d = f - (s32)now, l;

            if (f < 0 || d < -behind || d >= ahead)
                continue;
            l = wv_sector(wv_wrap((s32)cur + d), (u32)f);
            if (l > (s32)v)
                v = (u32)l;
        }
        if (v > wv_loud)
            wv_loud = v;
        /* Squared, so that a kick stands out of a dense mix. */
        if (v < WV_QUIET || wv_loud == 0) {
            wv_high[c] = 0;
        } else {
            k = (v * v / wv_loud * WV_TOP + wv_loud / 2u) / wv_loud;
            wv_high[c] = (u8)(k == 0 ? 1u : k > WV_TOP ? WV_TOP : k);
        }
    }
    wv_loud -= wv_loud >> WV_FADE;              /* follow a quieter track slowly */

    i = left > 0 ? wv_beats_until((u32)left * WV_FRAMES - 1u, n) : 0;
    for (; i < n; i++) {
        s32 c = (s32)(WV_FRAME_OF(C350_GRID_TIME_MS((int)i)) / WV_FRAMES) - left;

        if (c >= (s32)WV_COLS)
            break;
        if (c >= 0)
            wv_tick[c] = C350_GRID_BEAT_IN_BAR((int)i) == 1u ? 2u : 1u;
    }
    return 1;
}

/* ---- Drawing ---- */
typedef union { u8 b[WV_ROW_BYTES]; u32 w[(WV_ROW_BYTES + 3u) / 4u]; } wv_row_t;
static wv_row_t wv_dots, wv_letters;            /* the wave and the phrase as they were drawn last */

/* A row's 78 bytes, both sides on a word. */
static void wv_copy(volatile u32 *to, const volatile u32 *from)
{
    u32 k;

    for (k = WV_ROW_BYTES / 4u; k; k--)
        *to++ = *from++;
    *(volatile u16 *)to = *(const volatile u16 *)from;
}
#define WV_ROW(r)           ((volatile u32 *)(WV_DOTS + (r) * WV_ROW_STEP))

static void wv_wave(void)
{
    u32 cell, x, r;

    for (cell = 0; cell < WV_CELLS; cell++) {
        u8 dots[WV_CELL] = {0, 0, 0, 0, 0, 0};

        for (x = 0; x < 5u; x++) {
            u32 c = cell * 5u + x, up = (1u << wv_high[c]) - 1u;

            if (wv_tick[c])
                up |= 1u << 6;
            if (wv_tick[c] == 2u)
                up |= 1u << 5;
            if (c == WV_HEAD)
                up = 0x7Fu;
            else if (c + 1u == WV_HEAD || c == WV_HEAD + 1u)
                up = 0;                         /* a gap makes the line readable */
            for (r = 0; r < 7u; r++)
                if (up >> r & 1u) {
                    u32 bit = r * 5u + 4u - x;

                    dots[bit >> 3] |= (u8)(1u << (bit & 7u));
                }
        }
        for (x = 0; x < WV_CELL; x++)
            wv_dots.b[cell * WV_CELL + x] = dots[x];
    }
}

/* Up to 13 characters, the rest of the row dark. */
static void wv_text(volatile u8 *to, const char *t)
{
    u32 cell, k, ch;

    for (cell = 0; cell < WV_CELLS; cell++) {
        ch = *t ? (u8)*t++ : (u32)' ';
        for (k = 0; k < WV_CELL; k++)
            *to++ = C350_U8(WV_FONT + ch * WV_CELL + k);
    }
}

static u32 wv_put(char *out, u32 at, const char *t)
{
    while (*t && at < WV_CELLS)
        out[at++] = *t++;
    return at;
}

/* `beats` as bars and beats, right-aligned, so that it ends before `end`. */
static void wv_put_beats(char *out, u32 end, u32 bars, u32 beats)
{
    out[--end] = (char)('0' + beats);
    out[--end] = '.';
    do {
        out[--end] = (char)('0' + bars % 10u);
        bars /= 10u;
    } while (bars && end > 9u);
}

/* The phrase and how long it lasts, "CHORUS   12.3": 12 bars and 3 beats to go.
 * Without phrase analysis groups of 8 bars from the first bar on, "BAR 5.3 OF 8". */
static void wv_phrase(char *out)
{
    u32 k, beat = wave_view_beat, n = wave_view_phrases;

    out[WV_CELLS] = 0;
    for (k = 0; k < WV_CELLS; k++)
        out[k] = ' ';
    if (wv_grid_n() == 0) {
        wv_put(out, 0, "NO BEAT GRID");
        return;
    }
    if (n) {
        u32 i = 0, to;

        while (i < n && wv_ph_beat[i] <= beat)
            i++;                                /* i phrases have begun */
        to = i < n ? wv_ph_beat[i] : wv_ph_end;
        wv_put(out, 0, i ? wv_ph_name(wv_ph_mood, wv_ph_kind[i - 1u]) : "START");
        if (to > beat)
            wv_put_beats(out, WV_CELLS, (to - beat) / 4u, (to - beat) % 4u);
        return;
    }
    wv_put(out, 0, "BAR");
    if (beat) {
        k = beat >= wv_in_bar ? (beat - wv_in_bar) / 4u : 7u;   /* 7: an upbeat before the first bar */
        out[4] = (char)('1' + (k & 7u));
        out[5] = '.';
        out[6] = (char)('0' + wv_in_bar);
        wv_put(out, 8, "OF 8");
    }
}

static int wv_visible(void)
{
    u32 st = C350_PLAYER_STATE;

    if (st < C350_STATE_PLAYING || st > C350_STATE_CUED)
        wv_epoch++;                             /* a load or a search: the ring is filled anew */
    return wave_view_mode != 0 && st >= C350_STATE_PLAYING && st <= C350_STATE_CUED &&
        (WV_IND_INFO & 0x80u) && !(WV_IND_BROWSE & 4u) && WV_UTILITY_LEVEL <= 1u &&
        C350_RING_READ_INDEX < C350_PCM_RING_SLOTS;
}

/* Four blocks of six segments, the one of the current beat lit. Stock's position
 * bar comes back without a grid and for the last 30 seconds, where it warns. */
static void wv_beat_bar(u32 now)
{
    u32 bar, end = C350_TRACK_LENGTH;

    if (wave_view_beat == 0 || end < now + WV_END_FRAMES)
        return;
    bar = 0x3F000000u >> ((wv_in_bar - 1u) * 8u);
    WV_BAR(0) = (u8)bar;
    WV_BAR(1) = (u8)(bar >> 8);
    WV_BAR(2) = (u8)(bar >> 16);
    WV_BAR(3) = (u8)((WV_BAR(3) & 0xC0u) | bar >> 24);
}

static void wv_draw(void)
{
    u32 cur = C350_RING_READ_INDEX, now = c350_ring_sector_to_frame((int)cur), n, at = C350_TICK_MS;
    static u32 seen[3];
    static u8 drawn;
    char text[WV_CELLS + 1u];

    n = wv_beats_until(now, wv_grid_n());
    wv_in_bar = n ? C350_GRID_BEAT_IN_BAR((int)n - 1) : 0;
    if (wv_in_bar >= 1u && wv_in_bar <= 4u)
        wave_view_beat = (u32)C350_GRID_WINDOW_INDEX * 500u + n;
    else
        wave_view_beat = 0;
    if (wv_measure(cur, now))
        wv_wave();
    wv_copy(WV_ROW(wave_view_mode == 1u ? 1u : 0u), wv_dots.w);
    if (wave_view_mode == 2u) {
        u32 key[3] = {wave_view_beat, wave_view_phrases << 16 | wv_grid_n(), wv_epoch};

        if (!drawn || key[0] != seen[0] || key[1] != seen[1] || key[2] != seen[2]) {
            for (n = 0; n < 3u; n++)
                seen[n] = key[n];
            wv_phrase(text);
            wv_text(wv_letters.b, text);
            drawn = 1;
        }
        wv_copy(WV_ROW(1), wv_letters.w);
    }
    wv_beat_bar(now);
    wave_view_drawn++;
    wave_view_ms += C350_TICK_MS - at;
}

/* Pool 0x0C0654F4: stock is about to pack the display for the panel.
 * The list of cues and the mods' short messages are drawn here too. As text they
 * lose their first characters to stock's icons (the note, the arrow of a list),
 * and the title comes back over them. */
void wave_view_pack(void)
{
    wv_row_t keep[2];
    u32 bar[4], k;
    const char *flash = c350_ui_flash_text();
    int cues = c350_cue_points_open(), wave = !cues && wv_visible();

    if (!cues && !wave && !flash) {
        WV_PACK();
        return;
    }
    wv_copy(keep[0].w, WV_ROW(0));
    wv_copy(keep[1].w, WV_ROW(1));
    for (k = 0; k < 4u; k++)
        bar[k] = WV_BAR(k);

    if (cues) {
        wv_text((volatile u8 *)WV_ROW(0), c350_cue_points_row(0));
        wv_text((volatile u8 *)WV_ROW(1), c350_cue_points_row(1));
    } else {
        if (wave)
            wv_draw();
        if (flash)
            wv_text((volatile u8 *)WV_ROW(1), flash);
    }
    WV_PACK();

    wv_copy(WV_ROW(0), keep[0].w);
    wv_copy(WV_ROW(1), keep[1].w);
    for (k = 0; k < 4u; k++)
        WV_BAR(k) = (u8)bar[k];
}

/* From beat_jump's keys: the next view; returns the message to show. */
const char *c350_wave_next_view(void)
{
    static const char *const names[] = {"WAVE OFF", "WAVE", "WAVE + PHRASE"};

    wave_view_mode = wave_view_mode >= 2u ? 0 : wave_view_mode + 1u;
    return names[wave_view_mode];
}
