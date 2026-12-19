#!/usr/bin/env python3
"""
ramcart.py - Forth74, or another cartridge image, into RAM in the slot.

RAMLOAD (devkit/ramload.asm) loads a cartridge image from a drive into 32 KB of
RAM in the TI-74's cartridge slot, such as a Soigeneris COMBO's.  It is a
program in machine code that BASIC loads and starts, RUN "100.RAMLOAD",
so that the TI-74 needs no cartridge for it.  TI's own RWRAM, in BASIC
with its subprogram IOX, loads an image too, from a file of its own form.
This tool makes the files for the drive:

    python3 tools/ramcart.py prog [FILE]         RAMLOAD as a program file
                                                 (RAMLOAD), offering to load
                                                 100.FORTH74 (--image SPEC)
    python3 tools/ramcart.py hex [IMAGE] [FILE]  the image (build/forth74.bin)
                                                 as hexadecimal text, 32 bytes
                                                 a line as BSAVE writes it, in
                                                 FILE (FORTH74)
    python3 tools/ramcart.py rwram [IMAGE] [FILE]
                                                 the image as RWRAM keeps one:
                                                 upside down, the byte for
                                                 BFFFh first, in FILE
                                                 (FORTH74R.bin)

Copy RAMLOAD and FORTH74 to the drive's card for RAMLOAD, or FORTH74R.bin
for RWRAM.  RWRAM opens the file on unit 254, which the HEXTIr keeps for
raw data, and moves all 32 KB at once with the buffer at BFFFh, which the
TI-74 fills and empties from the top down: so its files are upside down,
and its S (save) of a RAM cartridge holding Forth74 gives FORTH74R.bin
again.  A program file is what BASIC's SAVE sends
a drive and OLD gets back from it: the program read downward from the top
of RAM, here with the table of the addresses that OLD adds the program's
base to, wherever it puts the program (the ROM's routine 9Bh).  hex refuses
a file that is not a 32 KB cartridge image with the signature A5 5A and
the CRC in its last two bytes, since RAMLOAD would load it and then refuse
it, and so does rwram, since RWRAM would load it without a check.  On the
TI-74, Forth74's BSAVE writes the same text as hex from the cartridge it
runs from: HEX 4000 8000 BSAVE 100.FORTH74 DECIMAL.
"""
import argparse
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import tms7asm                                  # noqa: E402

SOURCE = os.path.join(ROOT, 'devkit', 'ramload.asm')
IMAGE = os.path.join(ROOT, 'build', 'forth74.bin')
SPEC = '100.FORTH74'
RWRAM = 'FORTH74R.bin'          # RWRAM adds .bin to the name typed, FORTH74R
PER_LINE = 32                   # bytes to a line, as BSAVE writes them


def crc_ti74(data):
    """TI's cartridge CRC, as Learn PASCAL checks itself (the Cartridge
    Developer's Guide): of the 32766 bytes from 4000h."""
    hi = lo = 0
    for byte in data:
        a = byte ^ hi
        hi = lo
        b = a
        a = 0
        for _ in range(8):
            a ^= b
            b = (b << 1) & 0xFF
        lo = a
        hi ^= lo >> 7
        t = lo
        lo ^= t >> 2
        hi ^= ((t & 3) << 6) & 0xFF
    return hi << 8 | lo


def assemble(text, org=0):
    """(symbols, bytes) of RAMLOAD's text, assembled from org."""
    if org:
        text, n = re.subn(r'(?m)^        org     0$', '        org     %d' % org, text)
        assert n == 1, 'ramload.asm: one "org 0" line'
    d = tempfile.mkdtemp(prefix='ramload-')
    path = os.path.join(d, 'RAMLOAD')
    try:
        with open(path, 'w') as f:
            f.write(text)
        a = tms7asm.Assembler({})
        a.read(path)
        a.assemble()
    finally:
        shutil.rmtree(d)
    v = a.values                                # labels and equates
    return v, bytes(a.image(v['code'], v['img_end']))


def relocations(img0, img1, delta):
    """The offsets of the low bytes of the words that differ by delta
    between the program assembled from 0 and from delta, which OLD's table
    lists; and the offsets of bytes that differ in some other way."""
    out, bad = [], []
    i = 0
    while i < len(img0):
        if img0[i] == img1[i]:
            i += 1
            continue
        if i + 1 < len(img0) and ((img1[i] << 8 | img1[i + 1])
                                  - (img0[i] << 8 | img0[i + 1])) & 0xFFFF == delta:
            out.append(i + 1)
            i += 2
        else:
            bad.append(i)
            i += 1
    return out, bad


def relocate(img, relocs, base):
    """The program as OLD leaves it from base: each listed word plus base."""
    m = bytearray(img)
    for k in relocs:
        w = (m[k - 1] << 8 | m[k]) + base
        m[k - 1], m[k] = w >> 8 & 0xFF, w & 0xFF
    return bytes(m)


def program(text=None, spec=SPEC):
    """(symbols, the program from 0 with spec in it, its relocations)."""
    if text is None:
        with open(SOURCE) as f:
            text = f.read()
    v, img = assemble(text)
    relocs, bad = relocations(img, assemble(text, 0x1000)[1], 0x1000)
    if bad:
        sys.exit('ramload.asm: bytes at %s move with the program but are not '
                 'whole addresses (hi() or lo() of a label?)' % ', '.join('%04X' % b for b in bad))
    # the table must also give the program assembled anywhere else
    if relocate(img, relocs, 0x2345) != assemble(text, 0x2345)[1]:
        sys.exit('ramload.asm: the table does not give the program at 2345h')
    s = spec.encode('latin-1')
    if len(s) > v['SPECMAX']:
        sys.exit('the spec has %d characters: %d at most' % (len(s), v['SPECMAX']))
    m = bytearray(img)
    k = v['spec'] - v['code']
    m[k] = len(s)
    m[k + 1:k + 1 + len(s)] = s
    return v, bytes(m), relocs


def program_file(img, relocs):
    """What SAVE would send a drive for the program, and OLD reads: from
    the top down, with the table below the program, which is a word of its
    length in bytes (itself counted) and a word for each address, high byte
    first, read from its top down (the ROM's routine 9Bh)."""
    table = bytearray((2 + 2 * len(relocs)).to_bytes(2, 'big'))
    for k in relocs:
        table += k.to_bytes(2, 'big')
    return bytes(reversed(table + img))


def check_spec(spec):
    m = re.fullmatch(r'(\d{1,3})\.(\S+)', spec)
    if not m or not 1 <= int(m.group(1)) <= 255:
        return 'the spec is a device number, a point and a name: 100.FORTH74'
    return None


def check_image(data, name):
    """Problems that would make RAMLOAD refuse the image."""
    if len(data) != 0x8000:
        return ['%s is %d bytes, not 32768' % (name, len(data))]
    problems = []
    if data[:2] != b'\xA5\x5A':
        problems.append('%s does not start with the signature A5 5A' % name)
    want, got = data[-2] << 8 | data[-1], crc_ti74(data[:-2])
    if want != got:
        problems.append('%s ends with CRC %04X, but its CRC is %04X' % (name, want, got))
    return problems


def hex_text(data, eol='\n'):
    return ''.join(data[i:i + PER_LINE].hex().upper() + eol
                   for i in range(0, len(data), PER_LINE))


def rwram_image(data):
    """An image as TI's RWRAM keeps one, the byte for BFFFh first: RWRAM
    reads and writes the 32 KB in one transfer with the buffer at BFFFh,
    which the TI-74 fills and empties from the top down."""
    return bytes(reversed(data))


def rwram_name(path):
    """What to type for the file at RWRAM's prompt, which adds .bin to a
    name with no point in it."""
    name = os.path.basename(path)
    if name.lower().endswith('.bin') and '.' not in name[:-4]:
        return name[:-4]
    return name if '.' in name else None


def not_the_same(out, other):
    if os.path.exists(out) and os.path.exists(other) and os.path.samefile(out, other):
        sys.exit('%s is the %s itself' % (out, other))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0].strip())
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('prog', help='RAMLOAD as a program file for the drive')
    p.add_argument('file', nargs='?', default='RAMLOAD')
    p.add_argument('--image', default=SPEC, help='the file it offers to load (%s)' % SPEC)
    h = sub.add_parser('hex', help='an image as the text RAMLOAD reads')
    h.add_argument('image', nargs='?', default=IMAGE)
    h.add_argument('file', nargs='?', default='FORTH74')
    h.add_argument('--crlf', action='store_true', help='end lines with CR LF')
    w = sub.add_parser('rwram', help="an image as TI's RWRAM loads it, upside down")
    w.add_argument('image', nargs='?', default=IMAGE)
    w.add_argument('file', nargs='?', default=RWRAM)
    a = ap.parse_args(argv)

    if a.cmd == 'prog':
        problem = check_spec(a.image)
        if problem:
            sys.exit(problem)
        not_the_same(a.file, SOURCE)
        v, img, relocs = program(spec=a.image)
        data = program_file(img, relocs)
        with open(a.file, 'wb') as f:
            f.write(data)
        print('%s: %d bytes, %d of them the program and %d its table of %d addresses; '
              'RUN "100.%s" loads %s' % (a.file, len(data), len(img), len(data) - len(img),
                                         len(relocs), os.path.basename(a.file).upper(), a.image))
        return 0

    with open(a.image, 'rb') as f:
        data = f.read()
    problems = check_image(data, a.image)
    if problems:
        sys.exit('\n'.join(problems))
    not_the_same(a.file, a.image)
    if a.cmd == 'rwram':
        typed = rwram_name(a.file)
        if typed is None:
            sys.exit('%s: RWRAM would look for %s.bin; give the name a point, as %s.bin'
                     % (a.file, os.path.basename(a.file), a.file))
        with open(a.file, 'wb') as f:
            f.write(rwram_image(data))
        print('%s: the image upside down, which RWRAM loads (L, 3) as %s' % (a.file, typed))
        return 0
    with open(a.file, 'w', newline='') as f:
        f.write(hex_text(data, '\r\n' if a.crlf else '\n'))
    print('%s: %d lines, which RAMLOAD loads as 100.%s'
          % (a.file, len(data) // PER_LINE, os.path.basename(a.file).upper()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
