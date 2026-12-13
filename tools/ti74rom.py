#!/usr/bin/env python3
"""
ti74rom.py - look inside your own copies of the TI-74 ROMs.

The ROM images are Texas Instruments' and are not part of this
repository; this tool only knows where things are.  Give it the 4 KB CPU
ROM (c70009.ic2) and the 32 KB system ROM, as two paths, a directory, or
$TI74_ROMS:

    python3 tools/ti74rom.py [--roms DIR] info         identify the images
    python3 tools/ti74rom.py calpag                    the CALPAG/BRPAG table
    python3 tools/ti74rom.py vectors                   traps, interrupts, jump table
    python3 tools/ti74rom.py keys                      key-code tables
    python3 tools/ti74rom.py messages                  the message table
    python3 tools/ti74rom.py dis BANK ADDR [COUNT]     disassemble (BANK 0-3, or - for
                                                       the CPU ROM)
    python3 tools/ti74rom.py listing [-o FILE]         follow the code from every known
                                                       entry point and list it all

The disassembler knows the TI-74's conventions: TRAP 20 (CALPAG), TRAP 21
(BRPAG) and TRAP 8 (ERROR) are followed by one data byte, BRPAG does not
return, the per-bank trap trampolines at DFE3h-DFFDh, and the CALPAG table
at DEE2h in bank 0.
"""
import os
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tms7dis                                  # noqa: E402
from ti74sys import find_roms, KNOWN_ROMS      # noqa: E402

CALPAG_TABLE = 0xDEE2          # in bank 0: 256 bytes, page<<6 | slot
SLOTS = 0xC000                 # in each bank: big-endian addresses, 2 bytes per slot
JUMP_TABLE = 0xF006

# Names: TI's (from its cartridge documentation), Forth74's and asmtrm's
# (marked *), and descriptive ones of our own for routines read from the
# ROM (marked +).
ROUTINES = {
    0x00: 'WRTIND*', 0x01: 'POWERUP+', 0x02: 'LINEIN', 0x04: 'KEYIN', 0x0A: 'DSPBUF',
    0x0B: 'CLRINP', 0x12: 'DSPCHR*', 0x13: 'KSTAT', 0x16: 'BASIC+', 0x17: 'CLRDSP',
    0x18: 'ONCRS', 0x19: 'OFFCRS*', 0x1A: 'SETCRS', 0x1B: 'TYPE', 0x1C: 'BUFIN',
    0x1F: 'CHKBRK', 0x20: 'DSPINT', 0x4D: 'CIF', 0x52: 'GETNMBR', 0x57: 'ASSIGN',
    0x58: 'GETADR', 0x6A: 'CFILNG*', 0x8D: 'FRE', 0x8F: 'OPEN', 0x93: 'CLSTMP',
    0xC4: 'ERRMSG+', 0xC8: 'RND',
}
CPU_NAMES = {
    0xF006: 'JT00', 0xF00C: 'MOVUP', 0xF045: 'IOS', 0xF04E: 'ERROR', 0xF054: 'KEYTST+',
    0xF057: 'KEYCOL+', 0xF05A: 'SLEEP+', 0xF08A: 'SLEEP_', 0xF092: 'ERROR_',
    0xF0A6: 'RESET', 0xF105: 'KEYTST_', 0xF116: 'KEYCOL_', 0xF125: 'CALPAG',
    0xF161: 'BRPAG', 0xF189: 'MOVUP_', 0xF1DD: 'GETCHR', 0xF1E4: 'SYM',
    0xF5AE: 'IOS_', 0xF6C7: 'BUSRD+', 0xF6E4: 'BUSWR+', 0xF6F3: 'INT2/3', 0xF6F6: 'INT1',
}
RAM_NAMES = {
    0x2005: 'VINT2', 0x2008: 'VTRAP11', 0x2013: 'KTEST', 0x2017: 'P24SAV',
    0x2018: 'KREPT', 0x2019: 'KLAST', 0x201A: 'KCOL', 0x201B: 'KROW',
    0x201C: 'KMODS', 0x201D: 'KFLAGS', 0x201E: 'DFLAGS', 0x203E: 'INBUF',
}

INLINE = {0xEB: 1, 0xEA: 1, 0xF7: 1}            # TRAP 20, TRAP 21, TRAP 8
NORETURN_TRAPS = {0xEA, 0xF7, 0xFF}            # BRPAG, ERROR, TRAP 0 (reset)


class ROMs:
    def __init__(self, cpu, sysr):
        self.cpu = cpu
        self.sys = sysr

    def rd(self, addr, bank=0):
        if addr >= 0xF000:
            return self.cpu[addr - 0xF000]
        if 0xC000 <= addr < 0xE000:
            return self.sys[bank * 0x2000 + addr - 0xC000]
        return None

    def rd16(self, addr, bank=0):
        return self.rd(addr, bank) << 8 | self.rd(addr + 1, bank)

    # ------------------------------------------------------------ tables --
    def calpag(self, n):
        b = self.rd(CALPAG_TABLE + n, 0)
        page, slot = b >> 6, b & 0x3F
        return page, slot, self.rd16(SLOTS + 2 * slot, page)

    def trap_vector(self, n):
        return self.rd16(0xFFFE - 2 * n)

    def trap_target(self, n, bank):
        """Where TRAP n goes when executed with `bank` selected."""
        v = self.trap_vector(n)
        if 0xC000 <= v < 0xE000:
            # a trampoline in the current bank: BR @target
            if self.rd(v, bank) == 0x8C:
                return bank, v, self.rd16(v + 1, bank)
            return bank, v, None
        return None, v, v

    def jump_table(self):
        out = []
        a = JUMP_TABLE
        while self.rd(a) == 0x8C:
            out.append((a, self.rd16(a + 1)))
            a += 3
        return out

    # ------------------------------------------------------- disassembly --
    def ins(self, pc, bank):
        """Decode one instruction: (text, length, flow, targets)."""
        rd = (lambda a: self.rd(a, bank) or 0)
        text, n = tms7dis.dis1(rd, pc)
        op = rd(pc)
        k = INLINE.get(op, 0)
        if op == 0x8E and (rd(pc + 1) << 8 | rd(pc + 2)) in (0xF04E, 0xF092):
            k = 1                              # CALL ERROR: error byte follows
        if k:
            text += '  ; %s' % ' '.join('%02X' % rd(pc + n + i) for i in range(k))
        flow, tg = 'next', []
        if op == 0x0A or op == 0x0B:
            flow = 'end'
        elif op == 0xE0:
            flow = 'jump'
        elif 0xE1 <= op <= 0xE7 or op in (0xBA, 0xCA, 0xDA) or \
                (op & 0x0F) in (6, 7) and (op >> 4) in (1, 2, 3, 4, 5, 6, 7, 8, 9, 0xA):
            flow = 'branch'
        if flow in ('jump', 'branch'):
            t = text.rsplit('>', 1)[-1].split()[0]
            try:
                tg.append(int(t[:4], 16))
            except ValueError:
                flow = 'next'
        if op == 0x8C:
            flow, tg = 'jump', [self.rd16(pc + 1, bank)]
        elif op in (0x9C, 0xAC):
            flow = 'end'
        elif op == 0x8E:
            flow, tg = 'call', [self.rd16(pc + 1, bank)]
        elif 0xE8 <= op <= 0xFF:
            if op in NORETURN_TRAPS:
                flow = 'end'
            else:
                flow = 'call'
        return text, n + k, flow, tg

    def listing(self, entries, names=None):
        """Follow code from entries [(bank, addr, label)].  Returns
        {(bank or None, addr): (text, length)} and labels."""
        names = dict(names or {})
        seen = {}
        work = list(entries)
        for b, a, lab in entries:
            names.setdefault((None if a >= 0xF000 else b, a), lab)
        while work:
            b, a, _ = work.pop()
            while True:
                key = (None if a >= 0xF000 else b, a)
                if key in seen or self.rd(a, b) is None:
                    break
                text, n, flow, tg = self.ins(a, b)
                seen[key] = (text, n)
                op = self.rd(a, b)
                for t in tg:
                    if self.rd(t, b) is not None:
                        work.append((b, t, None))
                        names.setdefault((None if t >= 0xF000 else b, t), 'L%04X' % t)
                if 0xE8 <= op <= 0xFF:
                    n_tr = 0xFF - op
                    bb, v, tgt = self.trap_target(n_tr, b)
                    if tgt is not None and self.rd(tgt, b) is not None:
                        work.append((b if tgt < 0xF000 else None, tgt, None))
                    if op in (0xEB, 0xEA):
                        fn = self.rd(a + 1, b)
                        page, slot, addr = self.calpag(fn)
                        work.append((page, addr, None))
                        names.setdefault((page, addr), ROUTINES.get(fn, 'R%02X' % fn))
                if flow in ('end', 'jump'):
                    break
                a += n
        return seen, names

    def all_entries(self):
        ent = []
        for n in range(256):
            page, slot, addr = self.calpag(n)
            if 0xC000 <= addr < 0xE000:
                ent.append((page, addr, ROUTINES.get(n, 'R%02X' % n)))
        for n in range(24):
            v = self.trap_vector(n)
            if v >= 0xF000:
                ent.append((None, v, 'TRAP%d' % n))
            elif 0xC000 <= v < 0xE000:
                for b in range(4):
                    bb, vv, tgt = self.trap_target(n, b)
                    if tgt is not None and self.rd(tgt, b) is not None:
                        ent.append((b, tgt, 'T%d_B%d' % (n, b)))
        for a, t in self.jump_table():
            ent.append((None, t, CPU_NAMES.get(a, 'J%04X' % a)))
        return ent


def fmt_listing(r, seen, names):
    out = []
    keys = sorted(seen, key=lambda k: (-1 if k[0] is None else k[0], k[1]))
    last = None
    for key in keys:
        b, a = key
        text, n = seen[key]
        if last is not None and (last[0] != b or last[1] != a):
            out.append('')
        lab = names.get(key)
        raw = ' '.join('%02X' % r.rd(a + i, b or 0) for i in range(n))
        out.append('%s %04X  %-14s %-10s %s' % ('-' if b is None else b, a, raw,
                                                (lab + ':') if lab else '', text))
        last = (b, a + n)
    return '\n'.join(out)


def keytables(r):
    """The scan routine's tables in bank 0 (found from KSTAT's code)."""
    rows = []
    MAT = __import__('ti74sys').MATRIX
    base = 0xC759
    for c in range(8):
        for rr in range(8):
            k = 8 * c + rr + 1
            name = MAT[c][rr]
            rows.append((k, name, r.rd(base + k, 0)))
    return rows


def messages(r, bank=3, start=0xCDA4, end=0xCF37):
    """Decode the message table: each message is stored back to front,
    its last character (the first byte) with bit 7 set."""
    out = []
    a = start
    cur = None
    while a < end:
        c = r.rd(a, bank)
        if c & 0x80:
            if cur is not None:
                out.append(cur)
            cur = [a, chr(c & 0x7F)]
        elif cur is not None:
            cur[1] = chr(c) + cur[1]
        a += 1
    if cur:
        out.append(cur)
    return [(a, s) for a, s in out]


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--roms')
    ap.add_argument('cmd')
    ap.add_argument('args', nargs='*')
    ap.add_argument('-o')
    a = ap.parse_args(argv)
    cpu, sysr, desc = find_roms(a.roms)
    r = ROMs(cpu, sysr)
    if a.cmd == 'info':
        for name, d in (('CPU ROM', cpu), ('system ROM', sysr)):
            crc = zlib.crc32(d) & 0xFFFFFFFF
            print('%-11s %5d bytes  CRC32 %08X  %s' % (name, len(d), crc,
                  KNOWN_ROMS.get(crc, ('', 'not a known image'))[1]))
    elif a.cmd == 'calpag':
        for n in range(256):
            page, slot, addr = r.calpag(n)
            print('%02X  bank %d slot %2d  %04X  %s' % (n, page, slot, addr, ROUTINES.get(n, '')))
    elif a.cmd == 'vectors':
        for n in range(24):
            v = r.trap_vector(n)
            what = {0: 'reset', 1: 'INT1', 2: 'INT2', 3: 'INT3'}.get(n, '')
            line = 'TRAP %2d  %04X  %s' % (n, v, what)
            if 0xC000 <= v < 0xE000:
                line += '  per bank: ' + ', '.join('%d:%s' % (b, '%04X' % t if t is not None else '?')
                                                  for b in range(4)
                                                  for _, _, t in [r.trap_target(n, b)])
            print(line)
        for adr, t in r.jump_table():
            print('%04X  BR %04X  %s' % (adr, t, CPU_NAMES.get(adr, '')))
    elif a.cmd == 'keys':
        for k, name, code in keytables(r):
            if name:
                print('%2d %-6s %02X' % (k, name, code))
    elif a.cmd == 'messages':
        for i, (adr, s) in enumerate(messages(r)):
            print('%2d %04X %s' % (i, adr, s))
    elif a.cmd == 'dis':
        bank = None if a.args[0] == '-' else int(a.args[0])
        addr = int(a.args[1], 16)
        count = int(a.args[2]) if len(a.args) > 2 else 30
        for _ in range(count):
            text, n, flow, tg = r.ins(addr, bank or 0)
            print('%04X  %-14s %s' % (addr, ' '.join('%02X' % r.rd(addr + i, bank or 0) for i in range(n)), text))
            addr += n
    elif a.cmd == 'listing':
        seen, names = r.listing(r.all_entries())
        text = fmt_listing(r, seen, names)
        if a.o:
            with open(a.o, 'w') as f:
                f.write(text + '\n')
            print('%d instructions' % len(seen))
        else:
            print(text)


if __name__ == '__main__':
    main(sys.argv[1:])
