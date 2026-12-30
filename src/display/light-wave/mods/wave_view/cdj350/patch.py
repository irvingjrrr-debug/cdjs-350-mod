"""wave_view on the CDJ-350 MAIN 1.14: a moving waveform and a phrase counter.

Hold BPM LOCK and tap TIME MODE: WAVE, WAVE + PHRASE, WAVE OFF. See
payload/wave_view.c for how the display's dots are reached.

* wave_view: pool 0x0C0654F4 (0x0C069058, packs the dots of the text rows and
  the indicators for the panel; read at 0x0C0653C0). Runs in DisplayTask, so it
  is boot-critical: the service-mode gate must reach the stock routine
  (GATED_BOOT_POOLS).

Needs wave-view.patch: the key in beat_jump, the PSSI tag in cue_points, and
what is on the display in c350_ui.
"""
from sigpatch import Anchor, PoolRedirect

PAYLOAD_COMMON = ('c350_ui',)
GATED_BOOT_POOLS = (0x0C0654F4,)

MODS = {
    # 0x0C0653BC: bsr; nop; mov.l @(0x0C0654F4),r3; jsr/n @r3; mov #0,r2; mov #20,r4; jsr @r14; mov.b r2,@r12
    'wave_view': PoolRedirect(what='waveform and phrase counter in the text rows', target='main', fw_versions=('1.14',),
        anchor=Anchor(sig=[0xBFA2, 0x0009, 0xD34C, 0x434B, 0xE200, 0xE414, 0x4E0B, 0x2C20], index=2, literal=True), old=0x0C069058, routine='payload:wave_view_pack'),
}
