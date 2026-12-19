#!/usr/bin/env python3
"""
mkcart.py - TI-74 cartridge image tool.

    python3 mkcart.py build image.bin out.bin   pad to 32 KB, write the CRC
    python3 mkcart.py info image.bin [...]      dump the header, check the CRC

Recovered during the Snek74 work from the five TI cartridge images (Learn
PASCAL, Mathematics, Statistics, Chemical Engineering, Finance):
  * the image maps at 4000h-BFFFh;
  * the last two bytes (BFFEh-BFFFh) hold a 16-bit CRC over 4000h-BFFDh;
  * BFF0h-BFFDh are FFh in all five, but for what looks like a date at
    BFFBh-BFFDh in four.  Some 256 KB flash cartridges hold nothing but FFh
    at BFF0h-BFF7h, so build keeps the last 16 bytes free and an image may
    use 4000h-BFEFh, 32 752 bytes;
    crc_ti74() is a literal transcription of the self-check loop at
    4044h-40A3h of the Learn PASCAL cartridge and reproduced the stored
    value of every image.  The OS power-on check does not test it; it is
    written so that the image looks like TI's own;
  * the keyword table is walked backward from the word at offset 04h,
    following the links in each entry, as the OS's keyword search
    (routine 5Ah, bank 1 of the system ROM) does.  Reading the system
    ROM showed the layout, from an entry's last byte p downward:
        p        kind (C4h: machine code, entered with BR)
        p-1      00h
        p-3,p-2  FFFCh: link to the name's length byte, from p-4
        p-5,p-4  link to the previous entry's last byte, from p-6;
                 0000h ends the walk
        p-7,p-6  address RUN jumps to
        p-8      length of the name; the name is below it, back to front
"""
import sys

BASE = 0x4000
SIZE = 0x8000


def crc_ti74(data):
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


def keywords(d, with_kind=False):
    """The keywords RUN can find: the OS's walk, link by link."""
    rd = lambda a: d[a - BASE] if BASE <= a < BASE + len(d) else None
    w = lambda a: (rd(a) << 8 | rd(a + 1)) if rd(a) is not None and rd(a + 1) is not None else None
    p = w(BASE + 4)
    names = []
    seen = set()
    while p and p not in seen and rd(p) is not None:
        seen.add(p)
        link1, link2, addr = w(p - 3), w(p - 5), w(p - 7)
        if None in (link1, link2, addr):
            break
        ln = (p - 4 + link1) & 0xFFFF
        n = rd(ln)
        if n is None or n == 0 or n & 0x80:
            break
        name = bytes(rd(ln - 1 - i) or 0 for i in range(n)).decode('latin1')
        names.append((name, addr, rd(p)) if with_kind else (name, addr))
        if link2 == 0:
            break
        p = (p - 6 + link2) & 0xFFFF
    return names


def info(path):
    d = open(path, 'rb').read()
    print('%s: %d bytes' % (path, len(d)))
    if d[:2] != b'\xa5\x5a':
        print('  no A5 5A signature')
        return False
    w = lambda o: d[o] << 8 | d[o + 1]
    print('  type %02X  flags %02X  keyword table end %04X  used-ROM end %04X'
          % (d[2], d[3], w(4), w(8)))
    if d[0x14] == 0x8C:
        print('  entry BR @%04X' % w(0x15))
    for name, addr in keywords(d):
        print('  keyword %-8s -> %04X' % (name, addr))
    ok = True
    if len(d) == SIZE and d[SIZE - 16:SIZE - 8] != b'\xff' * 8:
        print('  BFF0h-BFF7h are not all FFh: some flash cartridges cannot hold it')
    if len(d) == SIZE:
        stored, calc = w(SIZE - 2), crc_ti74(d[:SIZE - 2])
        ok = stored == calc
        print('  CRC stored %04X computed %04X %s' % (stored, calc, 'OK' if ok else 'MISMATCH'))
    return ok


def build(src, dst):
    raw = open(src, 'rb').read()
    if len(raw) > SIZE - 16:
        sys.exit('image too large: %d bytes, %d at most (BFF0h-BFFDh stay FFh)'
                 % (len(raw), SIZE - 16))
    d = bytearray(raw) + b'\xff' * (SIZE - len(raw))
    end = d[8] << 8 | d[9]
    if end != BASE + len(raw):
        print('note: header 08h says %04X, image ends at %04X' % (end, BASE + len(raw)))
    c = crc_ti74(d[:SIZE - 2])
    d[SIZE - 2] = c >> 8
    d[SIZE - 1] = c & 0xFF
    open(dst, 'wb').write(d)
    print('wrote %s: %d bytes used of %d, CRC %04X' % (dst, len(raw), SIZE, c))


if __name__ == '__main__':
    if len(sys.argv) >= 4 and sys.argv[1] == 'build':
        build(sys.argv[2], sys.argv[3])
    elif len(sys.argv) >= 3 and sys.argv[1] == 'info':
        ok = all([info(p) for p in sys.argv[2:]])
        sys.exit(0 if ok else 1)
    else:
        print(__doc__)
