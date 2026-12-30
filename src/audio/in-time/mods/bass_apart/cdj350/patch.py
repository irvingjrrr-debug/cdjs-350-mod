"""bass_apart on the CDJ-350 MAIN 1.14: MASTER TEMPO made by the main processor.

While it can run (see eligible() in payload/bass_apart.c) the audio DSP is told
to play at normal speed, and the feeder interrupt hands it blocks that a task of
this mod has already stretched. The feeder's read pointer still walks through the
original audio at the wanted tempo, so time display, cues and loops read true.

* bass_apart: 0x0C06E85A in the feeder ISR 0x0C06E118, where the forward path
  picks and copies the next block of 84 stereo samples (up to 0x0C06E8F3).
* bass_apart_send, _send2: pools 0x0C015378 and 0x0C015D50 (0x0C006EB2, build
  and send the DSP's speed message).
* bass_apart_message, _message2: pools 0x0C015808 and 0x0C016294 (0x0C006D6E,
  build it). All four are read in DjControlTask, so they are boot-critical: the
  service-mode gate must reach the stock function (GATED_BOOT_POOLS).
"""
from sigpatch import Anchor, Mod, PoolRedirect

PAYLOAD_STACK_LIMITS = {'stretch.c': 4608}
GATED_BOOT_POOLS = (0x0C015378, 0x0C015D50, 0x0C015808, 0x0C016294)
SEND, BUILD = 0x0C006EB2, 0x0C006D6E


def _redirect(what, sig, old, routine):
    return PoolRedirect(what='Bass apart: ' + what, target='main', fw_versions=('1.14',),
                        anchor=Anchor(sig=sig, index=3, literal=True), old=old, routine='payload:' + routine)


MODS = {
    # 0x0C06E85A: mov.l r12; movu.b @(7,r12),r6; mov r6,r0; cmp/eq #4,r0; bf; mov.l r4; ...
    'bass_apart': Mod(
        what='Bass apart: the feeder plays stretched blocks', target='main', fw_versions=('1.14',),
        sig=[0xDC21, 0x36C1, 0x8007, 0x6063, 0x8804, 0x8B03, 0xD4BF, 0x6240, 0x2228, 0x893E, 0x6063, 0x8814, 0x8B05, 0x84C6], start=0, end=7, args=[], literal=None, routine='payload:bass_apart_feed'),
    'bass_apart_send': _redirect('normal speed for the DSP (speed change)',
        [0x8455, 0x2008, 0x8902, 0xD36E, 0x430B, 0x64D3, 0xE200], SEND, 'bass_apart_send'),
    'bass_apart_send2': _redirect('normal speed for the DSP (event)',
        [0x2668, 0x8F17, 0x2750, 0xD388, 0x430B, 0x64E3, 0xA012], SEND, 'bass_apart_send'),
    'bass_apart_message': _redirect('normal speed for the DSP (first message)',
        [0x6260, 0x2228, 0x8B07, 0xD331, 0x434B, 0xE606, 0xD531], BUILD, 'bass_apart_message'),
    'bass_apart_message2': _redirect('normal speed for the DSP (second message)',
        [0x2C50, 0xE210, 0x2C20, 0xD341, 0x434B, 0xE606, 0xD540], BUILD, 'bass_apart_message'),
}
