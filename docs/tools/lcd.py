#!/usr/bin/env python3
"""
lcd.py - draw a line of the TI-74's 31-character dot-matrix display as a
vector PDF, for the covers of the manual, the tutorial and the card.

The TI-74 drives its display with an HD44780A00 controller (MAME's ti74
driver): 5 x 7 dot characters on a 6-dot pitch.  The character shapes
below are drawn in the style of that controller's font.

    python3 lcd.py out.pdf "Forth74 2.3.1 cold 6110 free" [width_in]
"""
import sys

GLYPHS = r"""
0 .###. #...# #..## #.#.# ##..# #...# .###.
1 ..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.
2 .###. #...# ....# ...#. ..#.. .#... #####
3 ##### ...#. ..#.. ...#. ....# #...# .###.
4 ...#. ..##. .#.#. #..#. ##### ...#. ...#.
5 ##### #.... ####. ....# ....# #...# .###.
6 ..##. .#... #.... ####. #...# #...# .###.
7 ##### ....# ...#. ..#.. .#... .#... .#...
8 .###. #...# #...# .###. #...# #...# .###.
9 .###. #...# #...# .#### ....# ...#. .##..
A .###. #...# #...# #...# ##### #...# #...#
B ####. #...# #...# ####. #...# #...# ####.
C .###. #...# #.... #.... #.... #...# .###.
D ###.. #..#. #...# #...# #...# #..#. ###..
E ##### #.... #.... ####. #.... #.... #####
F ##### #.... #.... ####. #.... #.... #....
G .###. #...# #.... #.### #...# #...# .####
H #...# #...# #...# ##### #...# #...# #...#
I .###. ..#.. ..#.. ..#.. ..#.. ..#.. .###.
J ..### ...#. ...#. ...#. ...#. #..#. .##..
K #...# #..#. #.#.. ##... #.#.. #..#. #...#
L #.... #.... #.... #.... #.... #.... #####
M #...# ##.## #.#.# #.#.# #...# #...# #...#
N #...# #...# ##..# #.#.# #..## #...# #...#
O .###. #...# #...# #...# #...# #...# .###.
P ####. #...# #...# ####. #.... #.... #....
Q .###. #...# #...# #...# #.#.# #..#. .##.#
R ####. #...# #...# ####. #.#.. #..#. #...#
S .#### #.... #.... .###. ....# ....# ####.
T ##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..
U #...# #...# #...# #...# #...# #...# .###.
V #...# #...# #...# #...# #...# .#.#. ..#..
W #...# #...# #...# #.#.# #.#.# #.#.# .#.#.
X #...# #...# .#.#. ..#.. .#.#. #...# #...#
Y #...# #...# #...# .#.#. ..#.. ..#.. ..#..
Z ##### ....# ...#. ..#.. .#... #.... #####
a ..... ..... .###. ....# .#### #...# .####
b #.... #.... #.##. ##..# #...# #...# ####.
c ..... ..... .###. #.... #.... #...# .###.
d ....# ....# .##.# #..## #...# #...# .####
e ..... ..... .###. #...# ##### #.... .###.
f ..##. .#..# .#... ###.. .#... .#... .#...
g ..... .#### #...# #...# .#### ....# .###.
h #.... #.... #.##. ##..# #...# #...# #...#
i ..#.. ..... .##.. ..#.. ..#.. ..#.. .###.
j ...#. ..... ..##. ...#. ...#. #..#. .##..
k #.... #.... #..#. #.#.. ##... #.#.. #..#.
l .##.. ..#.. ..#.. ..#.. ..#.. ..#.. .###.
m ..... ..... ##.#. #.#.# #.#.# #...# #...#
n ..... ..... #.##. ##..# #...# #...# #...#
o ..... ..... .###. #...# #...# #...# .###.
p ..... ..... ####. #...# ####. #.... #....
q ..... ..... .##.# #..## .#### ....# ....#
r ..... ..... #.##. ##..# #.... #.... #....
s ..... ..... .###. #.... .###. ....# ####.
t .#... .#... ###.. .#... .#... .#..# ..##.
u ..... ..... #...# #...# #...# #..## .##.#
v ..... ..... #...# #...# #...# .#.#. ..#..
w ..... ..... #...# #...# #.#.# #.#.# .#.#.
x ..... ..... #...# .#.#. ..#.. .#.#. #...#
y ..... ..... #...# #...# .#### ....# .###.
z ..... ..... ##### ...#. ..#.. .#... #####
! ..#.. ..#.. ..#.. ..#.. ..... ..... ..#..
" .#.#. .#.#. .#.#. ..... ..... ..... .....
# .#.#. .#.#. ##### .#.#. ##### .#.#. .#.#.
$ ..#.. .#### #.#.. .###. ..#.# ####. ..#..
% ##... ##..# ...#. ..#.. .#... #..## ...##
& .##.. #..#. #.#.. .#... #.#.# #..#. .##.#
' .##.. ..#.. .#... ..... ..... ..... .....
( ...#. ..#.. .#... .#... .#... ..#.. ...#.
) .#... ..#.. ...#. ...#. ...#. ..#.. .#...
* ..... ..#.. #.#.# .###. #.#.# ..#.. .....
+ ..... ..#.. ..#.. ##### ..#.. ..#.. .....
, ..... ..... ..... ..... .##.. ..#.. .#...
- ..... ..... ..... ##### ..... ..... .....
. ..... ..... ..... ..... ..... .##.. .##..
/ ..... ....# ...#. ..#.. .#... #.... .....
: ..... .##.. .##.. ..... .##.. .##.. .....
; ..... .##.. .##.. ..... .##.. ..#.. .#...
< ...#. ..#.. .#... #.... .#... ..#.. ...#.
= ..... ..... ##### ..... ##### ..... .....
> .#... ..#.. ...#. ....# ...#. ..#.. .#...
? .###. #...# ....# ...#. ..#.. ..... ..#..
@ .###. #...# ....# .##.# #.#.# #.#.# .###.
[ .###. .#... .#... .#... .#... .#... .###.
\ ..... #.... .#... ..#.. ...#. ....# .....
] .###. ...#. ...#. ...#. ...#. ...#. .###.
^ ..#.. .#.#. #...# ..... ..... ..... .....
_ ..... ..... ..... ..... ..... ..... #####
{ ...#. ..#.. ..#.. .#... ..#.. ..#.. ...#.
| ..#.. ..#.. ..#.. ..#.. ..#.. ..#.. ..#..
} .#... ..#.. ..#.. ...#. ..#.. ..#.. .#...
~ ..... ..... .#... #.#.# ...#. ..... .....
"""

FONT = {' ': ['.....'] * 7}
for _line in GLYPHS.strip().splitlines():
    _ch, *_rows = _line.split()
    assert len(_rows) == 7 and all(len(r) == 5 for r in _rows), _line
    FONT[_ch] = _rows

COLS = 31


class Canvas:
    """Just enough of a PDF canvas for filled rectangles, written by hand
    so that the PDF has no fonts in it at all."""

    def __init__(self):
        self.ops = []

    def setFillColor(self, hexcol):
        r, g, b = (int(hexcol[i:i + 2], 16) / 255 for i in (1, 3, 5))
        self.ops.append('%.4f %.4f %.4f rg' % (r, g, b))

    def rect(self, x, y, w, h, stroke=0, fill=1):
        self.ops.append('%.3f %.3f %.3f %.3f re f' % (x, y, w, h))

    def roundRect(self, x, y, w, h, r, stroke=0, fill=1):
        k = 0.5523 * r
        o = self.ops
        o.append('%.3f %.3f m' % (x + r, y))
        o.append('%.3f %.3f l' % (x + w - r, y))
        o.append('%.3f %.3f %.3f %.3f %.3f %.3f c' % (x + w - r + k, y, x + w, y + r - k, x + w, y + r))
        o.append('%.3f %.3f l' % (x + w, y + h - r))
        o.append('%.3f %.3f %.3f %.3f %.3f %.3f c' % (x + w, y + h - r + k, x + w - r + k, y + h, x + w - r, y + h))
        o.append('%.3f %.3f l' % (x + r, y + h))
        o.append('%.3f %.3f %.3f %.3f %.3f %.3f c' % (x + r - k, y + h, x, y + h - r + k, x, y + h - r))
        o.append('%.3f %.3f l' % (x, y + r))
        o.append('%.3f %.3f %.3f %.3f %.3f %.3f c' % (x, y + r - k, x + r - k, y, x + r, y))
        o.append('f')

    def save(self, path, w, h, title):
        stream = '\n'.join(self.ops).encode('ascii')
        objs = [
            b'<< /Type /Catalog /Pages 2 0 R >>',
            b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
            ('<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.3f %.3f] '
             '/Contents 4 0 R /Resources << >> >>' % (w, h)).encode('ascii'),
            b'<< /Length %d >>\nstream\n' % len(stream) + stream + b'\nendstream',
            ('<< /Title (%s) /Producer (Forth74 lcd.py) >>'
             % title.replace('\\', '').replace('(', '[').replace(')', ']')).encode('latin1'),
        ]
        out = bytearray(b'%PDF-1.4\n')
        offsets = []
        for n, ob in enumerate(objs, 1):
            offsets.append(len(out))
            out += b'%d 0 obj\n' % n + ob + b'\nendobj\n'
        xref = len(out)
        out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1)
        for off in offsets:
            out += b'%010d 00000 n \n' % off
        out += (b'trailer\n<< /Size %d /Root 1 0 R /Info 5 0 R >>\nstartxref\n%d\n%%%%EOF\n'
                % (len(objs) + 1, xref))
        open(path, 'wb').write(out)


def draw(c, x0, y0, width, text, cursor=None, bezel=True, glass='#B3BBA9',
         off='#A9B19E', on='#262A2F', frame='#30343A', cells=None):
    """Draw the display with its lower-left corner at (x0, y0), width
    points wide.  Returns the height used.  cells, if given, are the 31
    characters' dots instead of text: seven rows of five, '#' or '.'."""
    pitch_x, pitch_y = 6, 9            # dots per character cell
    margin = 5 if bezel else 3          # glass margin, in dots
    dots_w = COLS * pitch_x - 1 + 2 * margin
    dots_h = 8 + 2 * margin
    d = width / (dots_w + (8 if bezel else 0))
    bz = 4 * d if bezel else 0
    height = dots_h * d + 2 * bz
    if bezel:
        c.setFillColor(frame)
        c.roundRect(x0, y0, width, height, 3.2 * d, stroke=0, fill=1)
    gx, gy = x0 + bz, y0 + bz
    c.setFillColor(glass)
    c.roundRect(gx, gy, dots_w * d, dots_h * d, 1.6 * d, stroke=0, fill=1)
    size = 0.84 * d
    text = text[:COLS].ljust(COLS)
    for i, ch in enumerate(text):
        rows = FONT.get(ch, FONT['?']) if cells is None else cells[i]
        for r in range(8):
            for col in range(5):
                lit = (r < 7 and rows[r][col] == '#') or (r == 7 and cursor == i)
                c.setFillColor(on if lit else off)
                x = gx + (margin + i * pitch_x + col) * d
                y = gy + (margin + (7 - r)) * d
                c.rect(x, y, size, size, stroke=0, fill=1)
    return height


def lcd_pdf(path, text, width_in=6.0, cursor=None, cells=None):
    w = width_in * 72
    c = Canvas()
    h = draw(c, 0, 0, w, text, cursor, cells=cells)
    c.save(path, w, h, 'TI-74 display: ' + text)


if __name__ == '__main__':
    out, text = sys.argv[1], sys.argv[2]
    width = float(sys.argv[3]) if len(sys.argv) > 3 else 6.0
    lcd_pdf(out, text, width)
