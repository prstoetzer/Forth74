#!/usr/bin/env python3
"""
t_float.py - check the floating-point engine digit for digit against
Python's decimal module (16 digits, round half even).

    python3 tests/t_float.py [count] [seed]

Each operation is run on its own in the emulator: operands are written to
the FP stack, the code word runs from a two-cell thread, and a hook stops
the CPU after it (or at asm_throw, recording the THROW code).
"""
import os
import random
import shutil
import sys
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)
import bcdfloat
import session
import tms7emu
from bcdfloat import CTX, pack, unpack, FloatRange

STOP_ADDR = 0xF200
THREAD = 0x3000


class Thrown(Exception):
    pass


class Engine:
    def __init__(self):
        d = os.path.join(HERE, 'files_float')
        shutil.rmtree(d, ignore_errors=True)
        self.s = session.Session(files_dir=d)
        self.s.enter('')
        self.t = self.s.t
        self.cpu = self.t.cpu
        self.mem = self.t.mem
        self.sy = self.s.syms
        self.mem[STOP_ADDR] = tms7emu.HOOK_OP
        self.cpu.hooks[STOP_ADDR] = self._stop
        at = self.sy['asm_throw']
        self.mem[at] = tms7emu.HOOK_OP
        self.cpu.hooks[at] = self._throw
        # stop word: code field "br @STOP_ADDR"
        self.stopxt = THREAD + 16
        self.mem[self.stopxt:self.stopxt + 3] = bytes([0x8C, STOP_ADDR >> 8, STOP_ADDR & 255])
        self.top = self.sy['FSTK_TOP']
        self.cycles = []

    def _stop(self, cpu):
        raise tms7emu.Stop('done')

    def _throw(self, cpu):
        code = cpu.mem[0]
        raise Thrown(code - 256 if code > 127 else code)

    def run(self, word, floats=(), cells=()):
        """Run code word `word` (symbol) with floats (bytes, deepest first)
        on the FP stack and cells on the data stack.  Returns (floats,
        cells) after, or raises Thrown."""
        m = self.mem
        sp = self.top
        for f in floats:
            sp -= 10
            m[sp:sp + 10] = f
        m[self.sy['V_FSP']] = sp >> 8
        m[self.sy['V_FSP'] + 1] = sp & 255
        xt = self.sy[word]
        m[THREAD] = xt >> 8
        m[THREAD + 1] = xt & 255
        m[THREAD + 2] = self.stopxt >> 8
        m[THREAD + 3] = self.stopxt & 255
        cpu = self.cpu
        # data stack: TOS in r10:r11, the rest below S0-2 (S0-2 holds the
        # dummy cell under the first item), PS -> second item
        s0 = 0x3F00
        cells = [c & 0xFFFF for c in cells]
        d = len(cells)
        ps = s0 - 2 * d
        tos = cells[-1] if cells else 0
        for k in range(1, d):
            a = s0 - 2 - 2 * k
            m[a], m[a + 1] = cells[k - 1] >> 8, cells[k - 1] & 255
        m[4], m[5] = THREAD >> 8, (THREAD + 2) & 255
        m[6], m[7] = xt >> 8, xt & 255
        m[8], m[9] = ps >> 8, ps & 255
        m[10], m[11] = tos >> 8, tos & 255
        m[12], m[13] = 0x3F, 0xF0
        cpu.sp = 0x1F
        cpu.pc = xt
        cpu.st = tms7emu.I
        c0 = cpu.icount
        try:
            while True:
                cpu.step()
        except tms7emu.Stop:
            pass
        self.cycles.append(cpu.icount - c0)
        fsp = m[self.sy['V_FSP']] << 8 | m[self.sy['V_FSP'] + 1]
        out = []
        a = self.top
        while a > fsp:
            a -= 10
            out.append(bytes(m[a:a + 10]))
        ps = m[8] << 8 | m[9]
        tos = m[10] << 8 | m[11]
        d = (s0 - ps) // 2
        dcells = [m[s0 - 2 - 2 * k] << 8 | m[s0 - 1 - 2 * k] for k in range(1, d)]
        if d > 0:
            dcells.append(tos)
        return out, dcells


def rnd_float(rng, emin=-127, emax=127, digits=None):
    n = digits or rng.choice([1, 2, 3, 5, 8, 12, 15, 16, 16, 16])
    mant = rng.randrange(10 ** (n - 1), 10 ** n)
    lo, hi = max(emin, -127), min(emax, 127)
    e = rng.randint(min(lo, hi), max(lo, hi))
    sign = rng.choice([1, -1])
    d = Decimal(sign * mant).scaleb(e - n)        # 0.mant * 10^e
    return d


def expect(f):
    """pack(f()) or the THROW code the cartridge should give"""
    try:
        return pack(f())
    except FloatRange:
        return -43


def main(argv):
    n = int(argv[0]) if argv else 300
    seed = int(argv[1]) if len(argv) > 1 else 1
    rng = random.Random(seed)
    e = Engine()
    bad = 0
    total = 0

    def check(name, got, want, info):
        nonlocal bad, total
        total += 1
        if got != want:
            bad += 1
            if bad <= 25:
                print('FAIL %s %s\n   got  %s\n   want %s' % (name, info, got, want))

    def fres(word, floats, cells=()):
        try:
            fo, co = e.run(word, floats, cells)
            return fo[0] if len(fo) == 1 else (fo, co)
        except Thrown as t:
            return t.args[0]

    ops = [('x_fplus', CTX.add), ('x_fminus', CTX.subtract),
           ('x_fstar', CTX.multiply), ('x_fslash', CTX.divide)]
    for i in range(n):
        for word, f in ops:
            # mix of: random exponents, close exponents (alignment), equal
            mode = rng.randrange(4)
            a = rnd_float(rng)
            if mode == 0:
                b = rnd_float(rng)
            elif mode == 1:
                b = rnd_float(rng, int(a.adjusted()) - 20, int(a.adjusted()) + 20)
            elif mode == 2:
                # near cancellation
                b = -a + rnd_float(rng, int(a.adjusted()) - 18, int(a.adjusted()) - 1)
                b = bcdfloat.norm(b) if abs(b.adjusted()) < 120 else a
            else:
                b = rnd_float(rng, -60, 60)
                a = rnd_float(rng, -60, 60)
            a, b = bcdfloat.norm(a), bcdfloat.norm(b)
            if word == 'x_fslash' and b == 0:
                b = Decimal(1)
            want = expect(lambda: f(a, b))
            got = fres(word, [pack(a), pack(b)])
            check(word, got, want, '%s %s' % (a, b))
    # sqrt
    for i in range(n):
        a = abs(bcdfloat.norm(rnd_float(rng)))
        want = expect(lambda: CTX.sqrt(a))
        got = fres('x_fsqrt', [pack(a)])
        check('FSQRT', got, want, str(a))
    for a in ['4', '2', '0', '1E-128', '9.999999999999999E126', '0.01', '100']:
        a = Decimal(a)
        check('FSQRT', fres('x_fsqrt', [pack(a)]), expect(lambda: CTX.sqrt(a)), str(a))
    check('FSQRT neg', fres('x_fsqrt', [pack(Decimal(-2))]), -46, '-2')
    check('F/ zero', fres('x_fslash', [pack(Decimal(1)), pack(Decimal(0))]), -42, '1/0')
    # D>F, F>D
    for i in range(n):
        d = rng.choice([rng.randrange(-2 ** 31, 2 ** 31), rng.randrange(-100000, 100000),
                        -2 ** 31, 2 ** 31 - 1, 0, rng.randrange(-10, 10)])
        u = d & 0xFFFFFFFF
        got = fres('x_dtof', [], [u & 0xFFFF, u >> 16])
        check('D>F', got, pack(Decimal(d)), str(d))
        x = bcdfloat.norm(rnd_float(rng, -3, 12))
        t = int(x)        # toward zero
        if -2 ** 31 <= t < 2 ** 31:
            want = ([], [t & 0xFFFF, (t >> 16) & 0xFFFF])
        else:
            want = -11
        got = fres('x_ftod', [pack(x)])
        check('F>D', got, want, str(x))
    # FLOOR FROUND FTRUNC
    import decimal as dm
    for i in range(n):
        x = bcdfloat.norm(rnd_float(rng, -3, 18))
        for word, rmode in (('x_floor', dm.ROUND_FLOOR), ('x_fround', dm.ROUND_HALF_EVEN),
                            ('x_ftrunc', dm.ROUND_DOWN)):
            want = pack(x.quantize(Decimal(1), rounding=rmode) if x.adjusted() < 17 else x)
            check(word, fres(word, [pack(x)]), want, str(x))
    # comparisons
    for i in range(n):
        a = bcdfloat.norm(rnd_float(rng, -5, 5, rng.choice([1, 2, 16])))
        b = a if rng.random() < 0.2 else bcdfloat.norm(rnd_float(rng, -5, 5, rng.choice([1, 2, 16])))
        if rng.random() < 0.1:
            a = Decimal(0)
        for word, f in (('x_flt', lambda: a < b), ('x_fgt', lambda: a > b), ('x_feq', lambda: a == b)):
            got = fres(word, [pack(a), pack(b)])
            check(word, got, ([], [0xFFFF if f() else 0]), '%s %s' % (a, b))
        for word, f in (('x_fzeq', lambda: a == 0), ('x_fzlt', lambda: a < 0), ('x_fzgt', lambda: a > 0)):
            check(word, fres(word, [pack(a)]), ([], [0xFFFF if f() else 0]), str(a))
    # >FLOAT (mode 0) and the interpreter's float syntax (mode 1)
    import re
    R0 = re.compile(r'([+-]?)(?:([0-9]+)(?:\.([0-9]*))?|\.([0-9]+))(?:(?:[EeDd]([+-]?)|([+-]))([0-9]*))?')
    R1 = re.compile(r'([+-]?)([0-9]+)(?:\.([0-9]*))?[Ee]([+-]?)([0-9]*)')

    def ref_float(st, mode):
        if mode == 0 and st.strip(' ') == '':
            return pack(Decimal(0))
        if mode == 0:
            m = R0.fullmatch(st)
            if not m:
                return None
            sg, ip, fp, fp2, es1, es2, ed = m.groups()
            if fp2 is not None:
                ip, fp = '0', fp2
            es = es1 or es2 or ''
        else:
            m = R1.fullmatch(st)
            if not m:
                return None
            sg, ip, fp, es, ed = m.groups()
        mant = Decimal((ip or '0') + '.' + (fp or '0'))
        ex = int(ed) if ed else 0
        if es == '-':
            ex = -ex
        if ex > 2000:
            return None if mant != 0 else pack(Decimal(0))
        if ex < -2000:
            return pack(Decimal(0))
        v = dm.Context(prec=2000).scaleb(mant, ex)     # exact
        if sg == '-':
            v = v.copy_negate()
        try:
            return pack(v)
        except FloatRange:
            return None

    STR = 0x3100

    def tofloat(st, mode):
        b = st.encode('latin-1')
        e.mem[STR:STR + len(b)] = b
        try:
            fo, co = e.run('x_ptofloat', [], [STR, len(b), mode])
        except Thrown as t:
            return ('throw', t.args[0])
        if co != [0xFFFF] and co != [0]:
            return ('stack', co)
        return fo[0] if co == [0xFFFF] and len(fo) == 1 else (None if co == [0] and not fo else ('bad', fo, co))

    pieces = ['', '+', '-', '0', '00', '1', '9', '12', '0.5', '.', '.5', '5.', '1234567890123456789',
              '0.000000000000000000001', '99999999999999995', '99999999999999985', 'E', 'e', 'D', 'd',
              'E+', 'E-', 'E5', 'e-3', 'D2', '+3', '-2', 'E127', 'E-128', 'E126', 'E-129', 'E999',
              ' ', 'x', 'E1E', '..', '1.2.3']
    fixed = ['', '   ', ' 9', '9 ', '.', 'E', '.E', '.E-', '+', '-', '1+1', '1-1', '9', '9.', '.9',
             '9E', '9e+', '9d-', '-35E2', '-35.+2', '+.35+4', '-350000-2', '1F', '1D', '1EE',
             '1E1E', '1E 1E', '+.E+0', '1.E', '0E', '1.2E+1', '120E-1', '9.999999999999999E126',
             '9.9999999999999995E126', '1E-128', '0.99999999999999995E-128', '0.5E-128',
             '0.49999999999999999E-128', '1E127', '123456789012345678901234567890']
    tests = [(f, mode) for f in fixed for mode in (0, 1)]
    for i in range(n * 3):
        k = rng.randint(1, 4)
        tests.append((''.join(rng.choice(pieces) for _ in range(k)), rng.randint(0, 1)))
        # well-formed numbers with random digits
        dg = ''.join(rng.choice('0123456789') for _ in range(rng.randint(1, 22)))
        pt = rng.randint(0, len(dg))
        num = dg[:pt] + ('.' if rng.random() < 0.7 else '') + dg[pt:]
        tests.append((rng.choice(['', '-', '+']) + num + rng.choice(['E', 'e', 'E-', 'E+', 'D']) +
                      str(rng.randint(0, 140)), rng.randint(0, 1)))
    for st, mode in tests:
        if len(st) > 60:
            continue
        check('(>FLOAT) %d' % mode, tofloat(st, mode), ref_float(st, mode), repr(st))
    # REPRESENT
    BUF = 0x3200
    for i in range(n * 2):
        x = bcdfloat.norm(rnd_float(rng)) if rng.random() < 0.95 else Decimal(0)
        u = rng.choice([1, 2, 3, 5, 10, 12, 15, 16, 17, 20])
        e.mem[BUF:BUF + 32] = b'#' * 32
        try:
            fo, co = e.run('x_represent', [pack(x)], [BUF, u])
            got = (bytes(e.mem[BUF:BUF + u + 1]).decode(), co)
        except Thrown as t:
            got = ('throw', t.args[0])
        if x == 0:
            want = ('0' * u + '#', [1, 0, 0xFFFF])
        else:
            r = dm.Context(prec=u, rounding=dm.ROUND_HALF_EVEN).plus(abs(x))
            digs = ''.join(str(d) for d in r.as_tuple().digits)
            nexp = r.adjusted() + 1
            want = ((digs + '0' * u)[:u] + '#', [nexp & 0xFFFF, 0xFFFF if x < 0 else 0, 0xFFFF])
        check('REPRESENT', got, want, '%s %d' % (x, u))
    cyc = e.cycles
    print('%d checks, %d failures' % (total, bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
