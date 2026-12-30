/* SPDX-License-Identifier: GPL-2.0-or-later */
/*
 * dot_text (CDJ-350 MAIN 1.14): the list of cues and the mods' short messages.
 *
 * As text they would lose their first characters to stock's icons (the note, the
 * arrow of a list), and the title comes back over them. So they are drawn into
 * the cells of the text rows (13 cells of 5 x 7 dots, 6 bytes each) just before
 * stock packs those for the panel (0x0C069058), and stock gets its dots back
 * afterwards. This is what is left of wave_view 0.32, without its waveform and
 * phrase counter.
 *
 * A message covers row 2, or the title while row 2 shows the waveform.
 */
#include "c350.h"
#include "c350_ui.h"

#define DT_PACK             C350_FN(0x0C069058, void, (void))
#define DT_ROW(r)           ((volatile u16 *)(0x0C9B89F4u + (r) * 0x54u))
#define DT_FONT             ((const volatile u16 *)0x0C13EB3Au)
#define DT_CELLS            13u
#define DT_HALVES           (DT_CELLS * 3u)     /* a cell is 3 halfwords */

/* waveform.c: 1 = this display pass drew the waveform in row 2 */
int c350_waveform_shown(void) __attribute__((weak, noinline));
int c350_waveform_shown(void) { return 0; }

/* Up to 13 characters, the rest of the row dark; keeps what was there. */
static void dt_text(u32 row, const char *t, u16 *keep)
{
    volatile u16 *to = DT_ROW(row);
    u32 cell, k;

    for (cell = 0; cell < DT_CELLS; cell++) {
        u32 ch = *t ? (u8)*t++ : (u32)' ';

        for (k = 0; k < 3u; k++) {
            *keep++ = *to;
            *to++ = DT_FONT[ch * 3u + k];
        }
    }
}

static void dt_back(u32 row, const u16 *keep)
{
    volatile u16 *to = DT_ROW(row);
    u32 k;

    for (k = 0; k < DT_HALVES; k++)
        *to++ = *keep++;
}

/* Pool 0x0C0654F4, the last step of every display pass. */
void dot_text_pack(void)
{
    u16 keep[2][DT_HALVES];
    int wave = c350_waveform_shown();
    const char *flash;

    if (c350_cue_points_open()) {
        dt_text(0, c350_cue_points_row(0), keep[0]);
        dt_text(1, c350_cue_points_row(1), keep[1]);
        DT_PACK();
        dt_back(0, keep[0]);
        dt_back(1, keep[1]);
        return;
    }
    flash = c350_ui_flash_text();
    if (flash) {
        dt_text(wave ? 0 : 1u, flash, keep[0]);
        DT_PACK();
        dt_back(wave ? 0 : 1u, keep[0]);
        return;
    }
    DT_PACK();
}
