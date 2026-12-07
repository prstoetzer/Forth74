#!/usr/bin/env python3
"""Random arithmetic, comparison and number-formatting checks: Forth74 under
emulation against Python, through the T{ }T tester."""
import os
import random
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import session

N = int(sys.argv[1]) if len(sys.argv) > 1 else 400
rnd = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 74)
M = 0xFFFF


def s16(v):
    v &= M
    return v - 0x10000 if v & 0x8000 else v


def cell():
    r = rnd.random()
    if r < 0.15:
        return rnd.choice([0, 1, -1, 2, -2, 32767, -32768, 255, 256, -256, 127, -128])
    if r < 0.5:
        return rnd.randint(-300, 300)
    return rnd.randint(-32768, 32767)


def nz():
    v = 0
    while v == 0:
        v = cell()
    return v


def tq(a, b):                    # symmetric (truncating) division
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


lines = []


def t(inp, out):
    lines.append('T{ %s -> %s }T' % (inp, ' '.join(str(x) for x in out)))


def flag(c):
    return -1 if c else 0


for _ in range(N):
    a, b = cell(), cell()
    op = rnd.choice(['+', '-', '*', '/', 'MOD', '/MOD', 'AND', 'OR', 'XOR', '<', '>', '=', 'U<', 'U>',
                     'MIN', 'MAX', 'UM*', 'M*', 'UM/MOD', 'FM/MOD', '*/', 'LSHIFT', 'RSHIFT', '2/', 'ABS',
                     'NEGATE', 'D+', 'DNEGATE', 'D<', '.', 'U.', 'HEX.', '>NUMBER'])
    if op == '+':
        t('%d %d +' % (a, b), [s16(a + b)])
    elif op == '-':
        t('%d %d -' % (a, b), [s16(a - b)])
    elif op == '*':
        t('%d %d *' % (a, b), [s16(a * b)])
    elif op in ('/', 'MOD', '/MOD'):
        b = nz()
        if a == -32768 and b == -1:
            continue
        q = tq(a, b); r = a - q * b
        t('%d %d %s' % (a, b, op), {'/': [q], 'MOD': [r], '/MOD': [r, q]}[op])
    elif op in ('AND', 'OR', 'XOR'):
        f = {'AND': lambda x, y: x & y, 'OR': lambda x, y: x | y, 'XOR': lambda x, y: x ^ y}[op]
        t('%d %d %s' % (a, b, op), [s16(f(a & M, b & M))])
    elif op in ('<', '>', '='):
        f = {'<': a < b, '>': a > b, '=': a == b}[op]
        t('%d %d %s' % (a, b, op), [flag(f)])
    elif op in ('U<', 'U>'):
        f = (a & M) < (b & M) if op == 'U<' else (a & M) > (b & M)
        t('%d %d %s' % (a, b, op), [flag(f)])
    elif op in ('MIN', 'MAX'):
        t('%d %d %s' % (a, b, op), [min(a, b) if op == 'MIN' else max(a, b)])
    elif op == 'UM*':
        p = (a & M) * (b & M)
        t('%d %d UM*' % (a, b), [s16(p), s16(p >> 16)])
    elif op == 'M*':
        p = (a * b) & 0xFFFFFFFF
        t('%d %d M*' % (a, b), [s16(p), s16(p >> 16)])
    elif op == 'UM/MOD':
        u = nz() & M
        q = rnd.randint(0, M)
        r = rnd.randint(0, u - 1)
        d = q * u + r
        t('%d %d %d UM/MOD' % (s16(d), s16(d >> 16), s16(u)), [s16(r), s16(q)])
    elif op == 'FM/MOD':
        n = nz()
        q = rnd.randint(-20000, 20000)
        d = q * n + rnd.randint(0, abs(n) - 1) * (1 if n > 0 else -1)
        qq = d // n; rr = d - qq * n
        if not -32768 <= qq <= 32767:
            continue
        dd = d & 0xFFFFFFFF
        t('%d %d %d FM/MOD' % (s16(dd), s16(dd >> 16), n), [rr, qq])
    elif op == '*/':
        c = nz()
        q = tq(a * b, c)
        if not -32768 <= q <= 32767:
            continue
        t('%d %d %d */' % (a, b, c), [q])
    elif op in ('LSHIFT', 'RSHIFT'):
        n = rnd.randint(0, 16)
        v = ((a & M) << n) & M if op == 'LSHIFT' else (a & M) >> n
        t('%d %d %s' % (a, n, op), [s16(v)])
    elif op == '2/':
        t('%d 2/' % a, [a >> 1])
    elif op == 'ABS':
        t('%d ABS' % a, [s16(abs(a))])
    elif op == 'NEGATE':
        t('%d NEGATE' % a, [s16(-a)])
    elif op == 'D+':
        x, y = rnd.randint(-2**31, 2**31 - 1), rnd.randint(-2**31, 2**31 - 1)
        z = (x + y) & 0xFFFFFFFF
        t('%d. %d. D+' % (x, y), [s16(z), s16(z >> 16)])
    elif op == 'DNEGATE':
        x = rnd.randint(-2**31 + 1, 2**31 - 1)
        z = (-x) & 0xFFFFFFFF
        t('%d. DNEGATE' % x, [s16(z), s16(z >> 16)])
    elif op == 'D<':
        x, y = rnd.randint(-2**31, 2**31 - 1), rnd.randint(-2**31, 2**31 - 1)
        t('%d. %d. D<' % (x, y), [flag(x < y)])
    elif op == '.':
        t('%d 0 <# #S #> S" %d" COMPARE' % (a & M if a >= 0 else a & M, a & M), [0])
    elif op == 'U.':
        x = rnd.randint(0, 2**32 - 1)
        t('%d. <# #S #> S" %d" COMPARE' % (s16(x) if False else x, x), [0])
    elif op == 'HEX.':
        x = a & M
        t('HEX %X 0 <# #S #> DECIMAL S" %X" COMPARE' % (x, x), [0])
    elif op == '>NUMBER':
        x = rnd.randint(0, 2**32 - 1)
        t('0 0 S" %d" >NUMBER NIP' % x, [s16(x), s16(x >> 16), 0])

open(os.path.join(HERE, 'files', '100.FUZZ'), 'w').write('\n'.join(lines) + '\n#ERRS @ . .( errors in ) #TESTS @ . .( tests)\n')
s = session.Session()
s.enter('INCLUDE 100.TESTER\nINCLUDE 100.FUZZ\n', max_cycles=2_000_000_000)
out = s.t.transcript
print('\n'.join(out[-8:]))
ok = any(l.startswith('0 errors in %d tests' % len(lines)) for l in out) and not s.t.violations
print('%d random checks: %s' % (len(lines), 'ok' if ok else 'FAIL'))
sys.exit(0 if ok else 1)
