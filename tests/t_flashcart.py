#!/usr/bin/env python3
"""Check tools/flashcart.py on made-up chip images: a V3 cart as shipped
(TI-74 images in banks 0-4 and 9, others in 5-8, 10-15 blank), the same
with every bank's halves swapped, and a full V1/V2 cart."""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TOOL = os.path.join(ROOT, 'tools', 'flashcart.py')
ROM = open(os.path.join(ROOT, 'build', 'forth74.bin'), 'rb').read()
B, H = 0x8000, 0x4000


def image(n, swap=False):
    b = bytearray(bytes((n * 37 + i) & 0xFF for i in range(B)))
    b[0:2] = b'\xA5\x5A'
    return bytes(b[H:] + b[:H]) if swap else bytes(b)


def other(n):
    return bytes((n * 11 + 3 * i + 1) & 0xFF for i in range(B))


def run(*args):
    p = subprocess.run([sys.executable, TOOL] + list(args), capture_output=True, text=True)
    return p.returncode, p.stdout + p.stderr


fails = 0


def check(name, ok, out=''):
    global fails
    print('%-40s %s' % (name, 'ok' if ok else 'FAIL'))
    if not ok:
        fails += 1
        print(out)


d = tempfile.mkdtemp()
for swap in (False, True):
    chip = b''.join([image(n, swap) for n in range(5)] + [other(n) for n in range(5, 9)]
                    + [image(9, swap)] + [b'\xFF' * B] * 6)
    src, dst = os.path.join(d, 'chip.bin'), os.path.join(d, 'new.bin')
    open(src, 'wb').write(chip)
    rc, out = run(src)
    check('V3 survey%s' % (' (swapped)' if swap else ''),
          rc == 0 and 'Blank banks: 10, 11, 12, 13, 14, 15' in out, out)
    rc, out = run(src, '--bank', '10', '-o', dst)
    new = open(dst, 'rb').read() if rc == 0 else b''
    want = ROM[H:] + ROM[:H] if swap else ROM
    check('V3 bank 10%s' % (' (swapped)' if swap else ''),
          rc == 0 and new[10 * B:11 * B] == want and new[:10 * B] == chip[:10 * B]
          and new[11 * B:] == chip[11 * B:]
          and '4 OFF (up), 3 ON (down), 2 OFF (up), 1 ON (down)' in out, out)
    rc, out = run(src, '--bank', '3', '-o', dst)
    check('V3 refuses a used bank', rc != 0 and 'Bank 3 holds' in out, out)

chip = b''.join(image(n) for n in range(8))
open(src, 'wb').write(chip)
rc, out = run(src, '--bank', '6', '-o', dst)
check('V1/V2 refuses without --force', rc != 0, out)
rc, out = run(src, '--bank', '6', '-o', dst, '--force')
new = open(dst, 'rb').read() if rc == 0 else b''
check('V1/V2 bank 6 with --force', rc == 0 and new[6 * B:7 * B] == ROM
      and '1 ON (down), 2 OFF (up), 4 OFF (up)' in out, out)
rc, out = run(src, '--bank', '6', '-o', src, '--force')
check('output over the backup refused', rc != 0 and open(src, 'rb').read() == chip
      and 'names the backup' in out, out)
img = os.path.join(d, 'forth74.bin')
open(img, 'wb').write(ROM)
rc, out = run(src, '--bank', '6', '--image', img, '-o', os.path.join(d, '.', 'forth74.bin'),
              '--force')
check('output over the image refused', rc != 0 and open(img, 'rb').read() == ROM
      and 'names the Forth74 image' in out, out)
open(src, 'wb').write(chip[:100000])
rc, out = run(src)
check('wrong size refused', rc != 0 and '262144' in out, out)
print('%d failed' % fails)
sys.exit(1 if fails else 0)
