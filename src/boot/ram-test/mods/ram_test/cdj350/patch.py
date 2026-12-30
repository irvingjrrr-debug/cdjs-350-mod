"""ram_test on the CDJ-350 MAIN 1.14: UTILITY > RAM TEST loads RAMTEST.BIN from
the USB stick into memory and restarts the processor into it.

Only the three shared UTILITY words change (same as quant_loops and browse). The
other half, the code that runs after the restart, is added by add_start.py.
"""
from sigpatch import Anchor, PoolRedirect

PAYLOAD_COMMON = ('c350_ui',)


def _redirect(what, sig, index, old, routine):
    return PoolRedirect(what=what, target='main', fw_versions=('1.14',),
                        anchor=Anchor(sig=sig, index=index, literal=True),
                        old=old, routine='payload:' + routine)


MODS = {
    'ram_test_scroll': _redirect(
        'RAM test: UTILITY list continues after Ver (shared c350_ui items)',
        [0x8802, 0x8B07, 0x34F1, 0x4018, 0x35F1, 0x401C, 0xD34B, 0x434B], 6,
        0x0C0D641A, 'c350_ui_utility_scroll'),
    'ram_test_select': _redirect(
        'RAM test: push starts it (shared c350_ui items)',
        [0x8802, 0x8B07, 0xD645, 0x3561, 0x8000, 0xD345, 0x430B, 0xE403], 5,
        0x0C0D6374, 'c350_ui_utility_select'),
    'ram_test_draw': _redirect(
        'RAM test: UTILITY row (shared c350_ui items)',
        [0xD230, 0x3021, 0x8000, 0x8802, 0x8B02, 0xD32E, 0x432B, 0x4F26], 5,
        0x0C063C88, 'c350_ui_utility_draw'),
}
