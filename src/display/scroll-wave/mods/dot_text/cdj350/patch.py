"""dot_text on the CDJ-350 MAIN 1.14: the cue list and short messages as dots.

* dot_text: pool 0x0C0654F4 (0x0C069058, packs the dots of the text rows for the
  panel; read at 0x0C0653C0). Runs in DisplayTask, so it is boot-critical: the
  service-mode gate must reach the stock routine (GATED_BOOT_POOLS).

Needs ../../../shared.patch: what is on the display, in c350_ui and cue_points.
"""
from sigpatch import Anchor, PoolRedirect

PAYLOAD_COMMON = ('c350_ui',)
GATED_BOOT_POOLS = (0x0C0654F4,)

MODS = {
    # 0x0C0653BC: bsr; nop; mov.l @(0x0C0654F4),r3; jsr/n @r3; mov #0,r2; mov #20,r4; jsr @r14; mov.b r2,@r12
    'dot_text': PoolRedirect(what='cue list and short messages as dots', target='main', fw_versions=('1.14',),
        anchor=Anchor(sig=[0xBFA2, 0x0009, 0xD34C, 0x434B, 0xE200, 0xE414, 0x4E0B, 0x2C20], index=2, literal=True), old=0x0C069058, routine='payload:dot_text_pack'),
}
