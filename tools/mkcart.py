#!/usr/bin/env python3
"""
mkcart.py - TI-74 cartridge image tool.

    python3 mkcart.py build image.bin out.bin   pad to 32 KB, write the CRC
    python3 mkcart.py info image.bin [...]      dump the header, check the CRC

Recovered during the Snek74 work from the five TI cartridge images (Learn
PASCAL, Mathematics, Statistics, Chemical Engineering, Finance):
  * the image maps at 4000h-BFFFh;
  * the last two bytes (BFFEh-BFFFh) hold a 16-bit CRC over 4000h-BFFDh.
    crc_ti74() is a literal transcription of the self-check loop at
    4044h-40A3h of the Learn PASCAL cartridge and reproduced the stored
    value of every image.  The OS power-on check does not test it; it is
    written so that the image looks like TI's own;
  * the keyword table is walked backward from the word at offset 04h.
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


def keywords(d):
    w = lambda o: d[o] << 8 | d[o + 1]
    p = w(4) - BASE
    stop = w(0xE) - BASE
    names = []
    while p > stop:
        p -= 6                      # 00C4h kind, FFFCh link, 0000h
        addr = d[p - 1] << 8 | d[p]
        p -= 2
        n = d[p]
        p -= 1
        if n & 0x80 or n == 0:
            break
        names.append((bytes(d[p - n + 1:p + 1])[::-1].decode('latin1'), addr))
        p -= n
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
    if len(d) == SIZE:
        stored, calc = w(SIZE - 2), crc_ti74(d[:SIZE - 2])
        ok = stored == calc
        print('  CRC stored %04X computed %04X %s' % (stored, calc, 'OK' if ok else 'MISMATCH'))
    return ok


def build(src, dst):
    raw = open(src, 'rb').read()
    if len(raw) > SIZE - 5:
        sys.exit('image too large: %d bytes' % len(raw))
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
