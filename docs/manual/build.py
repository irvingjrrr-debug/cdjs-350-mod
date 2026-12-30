#!/usr/bin/env python3
"""Makes index.html (the CDJ-350 modding manual). The PDF is printed from it with Chrome:
  chrome --headless --no-pdf-header-footer --print-to-pdf="CDJ-350 modding manual.pdf" index.html
Needs: pip install luma.core (for the 5x7 letters of the display drawings)."""
import base64, html, os
from luma.core.legacy.font import LCD_FONT

HERE = os.path.dirname(os.path.abspath(__file__))
DOTS = os.path.join(HERE, '..', '..', 'research', 'display-dots')
SPECIAL = {'→': '..... ..#.. ...#. ##### ...#. ..#.. .....', '♪': '..##. ..#.# ..#.. ..#.. .##.. ###.. .#...'}


def glyph_of(ch):
    """Five columns, lowest bit on top."""
    if ch in SPECIAL:
        rows = SPECIAL[ch].split()
        return [sum((rows[y][x] == '#') << y for y in range(7)) for x in range(5)]
    return LCD_FONT[ord(ch)]


def lcd(*rows, note='', cells=13):
    """The deck's two text rows, 13 cells of 5x7 dots each."""
    on, off = [], []
    for r, text in enumerate(rows):
        assert len(text) <= cells, text
        for c, ch in enumerate(text.ljust(cells)):
            glyph = glyph_of(ch)
            for x in range(5):
                for y in range(7):
                    (on if glyph[x] >> y & 1 else off).append('M%d %dh3v3h-3z' % (12 + c * 24 + x * 4, 12 + r * 38 + y * 4))
    h = 20 + 38 * len(rows)
    return ('<figure class="lcd"><svg viewBox="0 0 %d %d" role="img" aria-label="Display: %s"><rect width="100%%" height="100%%" rx="5" fill="#0c0c0e"/>'
            '<path d="%s" fill="#232327"/><path d="%s" fill="#f7f6ee"/></svg>%s</figure>') % (
        20 + cells * 24, h, html.escape(' / '.join(r.strip() for r in rows), True), ''.join(off), ''.join(on),
        '<figcaption>%s</figcaption>' % note if note else '')


def deck(hot=(), numbers=None, crop=None, label='', text=('CDJ-350', '')):
    """The face of the deck, after the drawing in Pioneer's update guide. hot: controls in red."""
    numbers = numbers or {}
    C = {  # name: kind, x, y, label lines
        'usbstop': ('sq', 81, 181, ['USB', 'STOP']), 'pc': ('sq', 85, 278, ['PC']), 'usb': ('sq', 333, 278, ['USB']),
        'cd': ('sq', 435, 278, ['CD']), 'playlist': ('sq', 577, 278, ['PLAY', 'LIST']), 'lock': ('sq', 686, 278, ['BPM', 'LOCK']),
        'power': ('sq', 686, 84, ['POWER']), 'eject': ('sq', 686, 181, ['DISC']),
        'time': ('rd', 176, 96, 15), 'display': ('rd', 176, 178, 15), 'back': ('rd', 590, 90, 15), 'select': ('rd', 590, 178, 27),
        'tprev': ('rd', 52, 392, 21), 'tnext': ('rd', 112, 392, 21), 'sprev': ('rd', 52, 474, 21), 'snext': ('rd', 112, 474, 21),
        'in': ('rd', 215, 392, 21), 'out': ('rd', 293, 392, 21), 'reloop': ('rd', 383, 392, 16), 'div1': ('rd', 471, 392, 21),
        'div2': ('rd', 551, 392, 21), 'vinyl': ('rd', 701, 366, 12), 'range': ('rd', 701, 420, 12), 'mt': ('rd', 701, 474, 12),
        'cue': ('big', 74, 756, ['CUE']), 'play': ('big', 74, 899, ['PLAY'])}
    s = []
    s.append('<rect x="3" y="3" width="754" height="1014" rx="26" fill="#29292d" stroke="#55555c" stroke-width="3"/>')
    s.append('<rect x="22" y="48" width="96" height="66" rx="8" fill="#3d3d43"/><rect x="42" y="66" width="56" height="26" rx="3" fill="#08080a"/><text x="70" y="38">USB stick</text>')
    s.append('<rect x="135" y="46" width="503" height="176" rx="12" fill="#101012" stroke="#6b6b73" stroke-width="2"/>')
    s.append('<path d="M117 278H300M366 278H402M236 392H272M314 392H367M399 392H450M492 392H530" stroke="#77777f" stroke-width="2"/>')
    # the display
    s.append('<rect x="228" y="66" width="312" height="136" rx="4" fill="#000"/>')
    s.append('<g transform="translate(236 128) scale(.86)">')
    for r, t in enumerate(text):
        for c, ch in enumerate(t.ljust(13)):
            g = glyph_of(ch)
            d = ''.join('M%d %dh3v3h-3z' % (12 + c * 24 + x * 4, 2 + r * 36 + y * 4) for x in range(5) for y in range(7) if g[x] >> y & 1)
            if d: s.append('<path d="%s" fill="#f7f6ee"/>' % d)
    s.append('</g><path d="M246 96H522" stroke="#f0372b" stroke-width="12" stroke-dasharray="7 2.6"/>')
    # jog and tempo slider
    s.append('<circle cx="376" cy="752" r="238" fill="#1c1c1f" stroke="#6b6b73" stroke-width="3"/><circle cx="376" cy="752" r="216" fill="none" stroke="#47474e" stroke-width="26" stroke-dasharray="58 9.8"/>'
             '<circle cx="376" cy="752" r="186" fill="url(#jog)" stroke="#77777f" stroke-width="2"/>')
    s.append('<path d="M701 552V930" stroke="#08080a" stroke-width="10" stroke-linecap="round"/><path d="M676 552v378" stroke="#8d8d95" stroke-width="16" stroke-dasharray="2 16.8"/>'
             '<rect x="672" y="718" width="58" height="46" rx="5" fill="%s" stroke="#e4e4e8" stroke-width="2"/><path d="M676 741h50" stroke="#fff" stroke-width="3"/>' % ('#e0281d' if 'tempo' in hot else '#4b4b52'))
    for n, c in C.items():
        red = n in hot
        if c[0] == 'sq':
            s.append('<rect x="%d" y="%d" width="66" height="66" rx="9" fill="%s" stroke="%s" stroke-width="3"/>' % (c[1] - 33, c[2] - 33, '#e0281d' if red else '#131315', '#fff' if red else '#8d8d95'))
            for i, t in enumerate(c[3]):
                s.append('<text x="%d" y="%d" class="b">%s</text>' % (c[1], c[2] + 6 - 9 * (len(c[3]) - 1) + 18 * i, t))
        elif c[0] == 'big':
            s.append('<circle cx="%d" cy="%d" r="50" fill="#131315" stroke="#a9a9b1" stroke-width="7"/><text x="%d" y="%d" class="b">%s</text>' % (c[1], c[2], c[1], c[2] + 6, c[3][0]))
        else:
            s.append('<circle cx="%d" cy="%d" r="%d" fill="%s" stroke="%s" stroke-width="3"/>' % (c[1], c[2], c[3], '#e0281d' if red else 'url(#knob)', '#fff' if red else '#d5d5da'))
    for x, y, t, a in [(176, 70, 'TIME MODE', ''), (176, 130, 'AUTO CUE', ''), (176, 154, 'DISPLAY', ''), (176, 212, 'UTILITY', ''), (590, 66, 'BACK', ''), (590, 142, 'SELECT', ''), (208, 268, 'SOURCE SELECT', ''),
                       (82, 358, 'TRACK SEARCH', ''), (82, 442, 'SEARCH', ''), (215, 358, 'IN/CUE', ''), (293, 358, 'OUT', ''), (383, 358, 'RELOOP/EXIT', ''), (511, 358, 'BEAT LOOP', ''), (511, 438, '−  LOOP DIVIDE  +', ''),
                       (680, 372, 'VINYL MODE', 'end'), (680, 426, 'TEMPO RANGE', 'end'), (680, 480, 'MASTER TEMPO', 'end'), (701, 526, 'TEMPO', ''), (376, 758, 'JOG', '')]:
        s.append('<text x="%d" y="%d"%s>%s</text>' % (x, y, ' style="text-anchor:end"' if a else '', t))
    for n, (num, dx, dy) in numbers.items():
        x, y = {'tempo': (701, 741), 'jog': (376, 660), 'slot': (70, 80)}.get(n) or C[n][1:3]
        s.append('<circle cx="%d" cy="%d" r="17" fill="#fff" stroke="#e0281d" stroke-width="3"/><text x="%d" y="%d" class="n">%d</text>' % (x + dx, y + dy, x + dx, y + dy + 7, num))
    return ('<svg class="deck" viewBox="%s" role="img" aria-label="%s"><defs><radialGradient id="knob"><stop offset="0" stop-color="#606067"/><stop offset="1" stop-color="#a5a5ad"/></radialGradient>'
            '<linearGradient id="jog" x2="1" y2="1"><stop offset="0" stop-color="#4a4a50"/><stop offset="1" stop-color="#242428"/></linearGradient></defs>%s</svg>') % (crop or '0 0 760 1020', html.escape(label, True), ''.join(s))


def picture(name, alt, note):
    data = base64.b64encode(open(os.path.join(DOTS, name), 'rb').read()).decode()
    return '<figure class="shot"><img alt="%s" src="data:image/png;base64,%s"><figcaption>%s</figcaption></figure>' % (html.escape(alt, True), data, note)


def table(head, rows, cls='', stack=True):
    t = '<table class="%s"><thead><tr>%s</tr></thead><tbody>' % ((('stack ' if stack else '') + cls).strip(), ''.join('<th>%s</th>' % h for h in head))
    for r in rows:
        t += '<tr>%s</tr>' % ''.join('<td data-l="%s">%s</td>' % (html.escape(head[i], True), c) for i, c in enumerate(r))
    return t + '</tbody></table>'


def steps(*items):
    return '<ol class="n">%s</ol>' % ''.join('<li><span>%s</span></li>' % i for i in items)


def feature(title, text, how, art=''):
    return '<article class="feat"><div><h3>%s</h3>%s%s</div>%s</article>' % (title, text, steps(*how) if how else '', '<div class="art">%s</div>' % art if art else '')


Y, N = '<b class="y">yes</b>', '<span class="no">no</span>'
body = open(os.path.join(HERE, 'manual.tpl.html'), encoding='utf-8').read()
out = []
rest = body
while '{{' in rest:                       # {{python expression}}
    a, rest = rest.split('{{', 1)
    code, rest = rest.split('}}', 1)
    out.append(a + str(eval(code.strip(), globals())))
page = ''.join(out) + rest
open(os.path.join(HERE, 'index.html'), 'w', encoding='utf-8').write(page)
print('index.html', len(page) // 1024, 'KB')
