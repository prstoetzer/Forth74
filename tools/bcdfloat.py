#!/usr/bin/env python3
"""
bcdfloat.py - the Forth74 float format on the host side.

A float is 10 bytes: sign (00h/80h), exponent excess 128 (00h = zero),
16 packed BCD digits; value = 0.d1..d16 * 10^(exponent-128).
CTX is the reference arithmetic the cartridge must match exactly:
16 digits, round half even, results below 1E-128 flushed to 0.
"""
from decimal import Decimal, Context, ROUND_HALF_EVEN, Inexact, Rounded

CTX = Context(prec=16, rounding=ROUND_HALF_EVEN, Emin=-999999, Emax=999999,
              traps=[])
EXP_MIN = -127          # value = 0.d * 10^E with E in EXP_MIN..EXP_MAX
EXP_MAX = 127


class FloatRange(Exception):
    pass


def norm(x):
    """Round to the cartridge's precision and range: Decimal, or 0 on
    underflow; raises FloatRange on overflow."""
    d = CTX.plus(Decimal(x))
    if d == 0:
        return Decimal(0)
    sign, digits, exp = d.as_tuple()
    E = exp + len(digits)
    if E < EXP_MIN:
        return Decimal(0)
    if E > EXP_MAX:
        raise FloatRange(str(x))
    return d


def pack(x):
    d = norm(x)
    if d == 0:
        return bytes(10)
    sign, digits, exp = d.as_tuple()
    E = exp + len(digits)
    digs = list(digits) + [0] * (16 - len(digits))
    out = [0x80 if sign else 0, E + 128]
    for i in range(0, 16, 2):
        out.append(digs[i] * 16 + digs[i + 1])
    return bytes(out)


def unpack(b):
    b = bytes(b)
    if b[1] == 0:
        return Decimal(0)
    digits = []
    for x in b[2:10]:
        digits += [x >> 4, x & 15]
    return Decimal((1 if b[0] & 0x80 else 0, tuple(digits), b[1] - 128 - 16))


def valid(b):
    """Is b a canonical float (what the cartridge always produces)?"""
    b = bytes(b)
    if b[1] == 0:
        return b == bytes(10)
    if b[0] not in (0, 0x80):
        return False
    for x in b[2:10]:
        if (x >> 4) > 9 or (x & 15) > 9:
            return False
    return (b[2] >> 4) != 0


def is_float_literal(tok):
    """The text interpreter's float syntax: [+-]digits[.digits0]E[+-]digits0"""
    import re
    return re.fullmatch(r'[+-]?[0-9]+(\.[0-9]*)?[Ee][+-]?[0-9]*', tok) is not None


def literal_value(tok):
    t = tok.upper()
    if 'E' not in t:
        return Decimal(t)
    m, e = t.split('E')
    if e in ('', '+', '-'):
        e = '0'
    return Decimal(m) * (Decimal(10) ** int(e))


if __name__ == '__main__':
    import sys
    for a in sys.argv[1:]:
        print(a, pack(a).hex(' '))
