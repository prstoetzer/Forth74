#!/usr/bin/env python3
"""
t_fmath.py - accuracy and speed of the Forth74 elementary functions,
against mpmath at 50 digits.  Errors are in units of the 16th digit (ulp)
of the exact result.

    python3 tests/t_fmath.py [count] [seed] [max-ulp]
"""
import os
import random
import sys
from decimal import Decimal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)
import mpmath as mp
import tms7emu
import t_float
from bcdfloat import pack, unpack, norm

mp.mp.dps = 50


class Eng(t_float.Engine):
    def __init__(self):
        super().__init__()
        th = self.sy['h_THROW']
        self.mem[th] = tms7emu.HOOK_OP
        self.cpu.hooks[th] = self._fthrow

    def _fthrow(self, cpu):
        m = cpu.mem
        v = m[10] << 8 | m[11]
        if v == 0:              # THROW 0 does nothing: carry on as DROP does
            cpu.pc = self.sy['x_drop']
            return
        raise t_float.Thrown(v - 65536 if v > 32767 else v)


def ulps(got, exact):
    if exact == 0:
        return 0 if got == 0 else float('inf')
    e = mp.floor(mp.log10(abs(exact)))
    ulp = mp.mpf(10) ** (e - 15)
    return float(abs(mp.mpf(str(got)) - exact) / ulp)


def rnd(rng, lo, hi, logscale=False):
    if logscale:
        v = mp.mpf(10) ** (rng.uniform(lo, hi))
        if rng.random() < 0.5:
            v = -v
    else:
        v = mp.mpf(rng.uniform(lo, hi))
    return norm(Decimal(mp.nstr(v, 16)))


def near_k_pi2(rng):
    """16 digits nearest a big multiple of pi/2: tests the reduction"""
    with mp.workdps(400):
        k = mp.floor(mp.mpf(10) ** rng.uniform(6, 126) * 2 / mp.pi)
        return norm(Decimal(mp.nstr(k * mp.pi / 2, 16)))


FUNCS = [
    # name, word, mp function, input generator, arity
    ('FSIN', 'h_FSIN', mp.sin, lambda r: rnd(r, -10, 10)),
    ('FSIN big', 'h_FSIN', mp.sin, lambda r: rnd(r, -1e5, 1e5)),
    ('FSIN tiny', 'h_FSIN', mp.sin, lambda r: rnd(r, -12, -1, True)),
    ('FSIN huge', 'h_FSIN', mp.sin, lambda r: rnd(r, 6, 126.99, True)),
    ('FCOS huge', 'h_FCOS', mp.cos, lambda r: rnd(r, 6, 126.99, True)),
    ('FSIN k pi/2', 'h_FSIN', mp.sin, lambda r: near_k_pi2(r)),
    ('FCOS', 'h_FCOS', mp.cos, lambda r: rnd(r, -10, 10)),
    ('FTAN', 'h_FTAN', mp.tan, lambda r: rnd(r, -1.5, 1.5)),
    ('FATAN', 'h_FATAN', mp.atan, lambda r: rnd(r, -3, 3)),
    ('FATAN wide', 'h_FATAN', mp.atan, lambda r: rnd(r, -20, 20, True)),
    ('FASIN', 'h_FASIN', mp.asin, lambda r: rnd(r, -1, 1)),
    ('FACOS', 'h_FACOS', mp.acos, lambda r: rnd(r, -1, 1)),
    ('FEXP', 'h_FEXP', mp.exp, lambda r: rnd(r, -20, 20)),
    ('FEXP wide', 'h_FEXP', mp.exp, lambda r: rnd(r, -290, 290)),
    ('FEXPM1', 'h_FEXPM1', mp.expm1, lambda r: rnd(r, -3, 3)),
    ('FEXPM1 tiny', 'h_FEXPM1', mp.expm1, lambda r: rnd(r, -15, -1, True)),
    ('FALOG', 'h_FALOG', lambda x: mp.mpf(10) ** x, lambda r: rnd(r, -20, 20)),
    ('FLN', 'h_FLN', mp.log, lambda r: abs(rnd(r, -30, 30, True))),
    ('FLN near 1', 'h_FLN', mp.log, lambda r: norm(1 + rnd(r, -0.3, 0.3))),
    ('FLOG', 'h_FLOG', mp.log10, lambda r: abs(rnd(r, -30, 30, True))),
    ('FLNP1', 'h_FLNP1', mp.log1p, lambda r: rnd(r, -0.9, 3)),
    ('FLNP1 tiny', 'h_FLNP1', mp.log1p, lambda r: rnd(r, -15, -1, True)),
    ('FSQRT', 'x_fsqrt', mp.sqrt, lambda r: abs(rnd(r, -50, 50, True))),
    ('FSINH', 'h_FSINH', mp.sinh, lambda r: rnd(r, -10, 10)),
    ('FCOSH', 'h_FCOSH', mp.cosh, lambda r: rnd(r, -10, 10)),
    ('FSINH big', 'h_FSINH', mp.sinh, lambda r: rnd(r, 10, 293.1) * (1 if r.random() < 0.5 else -1)),
    ('FCOSH big', 'h_FCOSH', mp.cosh, lambda r: rnd(r, 10, 293.1) * (1 if r.random() < 0.5 else -1)),
    ('FTANH', 'h_FTANH', mp.tanh, lambda r: rnd(r, -5, 5)),
    ('FASINH', 'h_FASINH', mp.asinh, lambda r: rnd(r, -100, 100)),
    ('FACOSH', 'h_FACOSH', mp.acosh, lambda r: abs(rnd(r, 1, 100)) + 1),
    ('FATANH', 'h_FATANH', mp.atanh, lambda r: rnd(r, -0.99, 0.99)),
]


# F** has limits of its own.  A whole power up to 1024 is made by
# multiplying, and anything else goes through FLN and FEXP, so its error
# grows with the power: the worst seen over 11 seeds of 60 arguments was
# 50 ulp, and 469 for whole negative powers with results near 1E-128
# (the manual's accuracy table).
POW_LIMIT = 60
POW_NEG_LIMIT = 600


def main(argv):
    n = int(argv[0]) if argv else 40
    seed = int(argv[1]) if len(argv) > 1 else 1
    limit = float(argv[2]) if len(argv) > 2 else 4.0
    rng = random.Random(seed)
    e = Eng()
    bad = 0
    print('%-12s %8s %8s %10s' % ('function', 'max ulp', 'mean', 'ms (2MHz)'))
    for name, word, f, gen in FUNCS:
        worst, tot, cyc, cnt = 0, 0, 0, 0
        wx = None
        for i in range(n):
            x = gen(rng)
            try:
                fo, co = e.run(word, [pack(x)])
            except t_float.Thrown as t:
                print('  %s(%s) threw %d' % (name, x, t.args[0]))
                bad += 1
                continue
            got = unpack(fo[0])
            with mp.workdps(450):       # huge trig arguments need it
                exact = f(mp.mpf(str(x)))
            u = ulps(got, exact)
            tot += u
            cnt += 1
            cyc += e.cycles[-1]
            if u > worst:
                worst, wx = u, x
        flag = '' if worst <= limit else '   <-- worst at %s' % wx
        if worst > limit:
            bad += 1
        print('%-12s %8.2f %8.2f %10.1f%s' % (name, worst, tot / max(cnt, 1), cyc / max(cnt, 1) / 2000, flag))
    # F** on a few kinds of arguments
    worst = 0
    for i in range(n):
        x = abs(rnd(rng, -3, 3, True))
        y = rnd(rng, -5, 5) if i % 2 else Decimal(rng.randint(-12, 12))
        exact = mp.mpf(str(x)) ** mp.mpf(str(y))
        if not (mp.mpf('1e-120') < abs(exact) < mp.mpf('1e120')):
            continue
        fo, co = e.run('h_F_2A_2A', [pack(x), pack(y)])
        worst = max(worst, ulps(unpack(fo[0]), exact))
    flag = '' if worst <= POW_LIMIT else '   <-- over %g' % POW_LIMIT
    if worst > POW_LIMIT:
        bad += 1
    print('%-12s %8.2f%s' % ('F**', worst, flag))
    # F** with negative whole exponents whose results are near the bottom
    # of the range: x^|n| itself would overflow
    worst = 0
    for i in range(n):
        x = abs(rnd(rng, 0.2, 3, True))
        k = -int(rng.uniform(100, 128) / float(mp.log10(mp.mpf(str(x)))))
        exact = mp.mpf(str(x)) ** k
        if not (mp.mpf('1e-128') < exact < mp.mpf('1e-60')):
            continue
        fo, co = e.run('h_F_2A_2A', [pack(x), pack(Decimal(k))])
        worst = max(worst, ulps(unpack(fo[0]), exact))
    flag = '' if worst <= POW_NEG_LIMIT else '   <-- over %g' % POW_NEG_LIMIT
    if worst > POW_NEG_LIMIT:
        bad += 1
    print('%-12s %8.2f%s' % ('F** x^-n', worst, flag))
    print('%d functions over the limit' % bad)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
