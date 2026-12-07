#!/usr/bin/env python3
"""fitpoly.py - find short polynomial approximations for the Forth74
transcendental functions (Chebyshev fits with mpmath), round the
coefficients to 16 digits and report the worst relative error."""
import mpmath as mp
from decimal import Decimal
mp.mp.dps = 60

def fit(name, f, a, b, deg, rel=True, w=None):
    poly, err = mp.chebyfit(f, [a, b], deg + 1, error=True)
    # round coefficients to 16 significant digits
    cs = [mp.mpf(mp.nstr(c, 16, min_fixed=-mp.inf, max_fixed=mp.inf)) if c != 0 else mp.mpf(0) for c in poly]
    worst = 0
    for i in range(2001):
        x = a + (b - a) * i / 2000
        y = f(x)
        p = mp.polyval(cs, x)
        e = abs(p - y) / (abs(y) if rel and y != 0 else 1)
        worst = max(worst, e)
    return cs, worst

if __name__ == '__main__':
    pi4sq = (mp.pi / 4) ** 2
    print('sin: (sin sqrt z)/sqrt z on [0,(pi/4)^2]')
    for d in range(5, 10):
        cs, w = fit('sin', lambda z: mp.sin(mp.sqrt(z)) / mp.sqrt(z) if z else mp.mpf(1), 0, pi4sq, d)
        print('  deg', d, mp.nstr(w, 3))
    print('cos: cos sqrt z on [0,(pi/4)^2]')
    for d in range(5, 10):
        cs, w = fit('cos', lambda z: mp.cos(mp.sqrt(z)), 0, pi4sq, d)
        print('  deg', d, mp.nstr(w, 3))
    print('atan: atan(sqrt z)/sqrt z on [0,0.05^2]')
    for d in range(3, 8):
        cs, w = fit('atan', lambda z: mp.atan(mp.sqrt(z)) / mp.sqrt(z) if z else mp.mpf(1), 0, mp.mpf('0.0025'), d)
        print('  deg', d, mp.nstr(w, 3))
    print('exp on [-0.05,0.05]')
    for d in range(5, 11):
        cs, w = fit('exp', mp.exp, -0.05, 0.05, d)
        print('  deg', d, mp.nstr(w, 3))
    print('atanh(sqrt z)/sqrt z on [0, 0.031^2]')
    for d in range(2, 7):
        cs, w = fit('atanh', lambda z: mp.atanh(mp.sqrt(z)) / mp.sqrt(z) if z else mp.mpf(1), 0, mp.mpf('0.031')**2, d)
        print('  deg', d, mp.nstr(w, 3))
