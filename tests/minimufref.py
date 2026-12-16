"""MINIMUF 3.5 in Python, the reference apps/MINIMUF is checked against:
a line-for-line translation of David L. Mills's C translation of the BASIC
that QST printed in December 1982 (NOSC TD 201, R B Rose and J N Martin,
1978).  Mills's notice, which his permission asks to be kept with it:

  Copyright (c) David L. Mills 1994-1998

  Permission to use, copy, modify, and distribute this software and its
  documentation for any purpose and without fee is hereby granted,
  provided that the above copyright notice appears in all copies and that
  both the copyright notice and this permission notice appear in
  supporting documentation, and that the name University of Delaware not
  be used in advertising or publicity pertaining to distribution of the
  software without specific, written prior permission.  The University of
  Delaware makes no representations about the suitability this software
  for any purpose.  It is provided "as is" without express or implied
  warranty.

Angles are radians, longitudes west; the sunspot number is given directly.
"""
from math import sin, cos, acos, atan, sqrt, exp, fabs, pi

PIH, PID = pi / 2, pi * 2


def sgn(x):
    return 0. if x == 0. else (1. if x > 0. else -1.)


def spots(flux):
    """Mills's fit of the sunspot number to the 10.7 cm flux."""
    if flux < 65.:
        return 0.
    if flux < 110.:
        f = flux - 200.6
        return 108.36 - .005896 * f * f
    if flux < 213.:
        return 60. + 1.0680 * (flux - 110.)
    f = flux - 652.9
    return 384.0 - .0011059 * f * f


def minimuf(ssn, month, day, hour, lat1, lon1, lat2, lon2):
    f = sin(lat1) * sin(lat2) + cos(lat1) * cos(lat2) * cos(lon2 - lon1)
    dist = acos(max(-1., min(1., f)))
    k6 = max(1., 1.59 * dist)
    p, q = sin(lat2), cos(lat2)
    a = (sin(lat1) - p * cos(dist)) / (q * sin(dist))
    y1 = .0172 * (10. + (month - 1.) * 30.4 + day)
    y2 = .409 * cos(y1)
    f = sin(min(2.5 * dist / k6, PIH))
    m9 = 1. + 2.5 * f * sqrt(f)
    muf = 100.
    k1 = 1. / (2. * k6)
    while k1 <= 1. - 1. / (2. * k6):
        g = dist * k1
        f = max(-1., min(1., p * cos(g) + q * sin(g) * a))
        y3 = PIH - acos(f)
        f = max(-1., min(1., (cos(g) - f * p) / (q * sqrt(1. - f * f))))
        f = lon2 + sgn(sin(lon1 - lon2)) * acos(f)
        if f < 0.:
            f += PID
        if f >= PID:
            f -= PID
        f = 3.82 * f + 12. + .13 * (sin(y1) + 1.2 * sin(2. * y1))
        k8 = f - 12. * (1. + sgn(f - 24.)) * sgn(fabs(f - 24.))
        if cos(y3 + y2) <= -.26:
            k9 = g0 = 0.
        else:
            f = (-.26 + sin(y2) * sin(y3)) / (cos(y2) * cos(y3) + .001)
            k9 = 12. - atan(f / sqrt(fabs(1. - f * f))) * 7.639437
            t = k8 - k9 / 2. + 12. * (1. - sgn(k8 - k9 / 2.)) * sgn(fabs(k8 - k9 / 2.))
            t4 = k8 + k9 / 2. - 12. * (1. + sgn(k8 + k9 / 2. - 24.)) * sgn(fabs(k8 + k9 / 2. - 24.))
            c0 = fabs(cos(y3 + y2))
            t9 = max(.1, 9.7 * c0 ** 9.6)
            g8 = pi * t9 / k9
            if (t4 < t and (hour - t4) * (t - hour) > 0.) or (t4 >= t and (hour - t) * (t4 - hour) <= 0.):
                f = hour + 12. * (1. + sgn(t4 - hour)) * sgn(fabs(t4 - hour))
                f = (t4 - f) / 2.
                g0 = c0 * (g8 * (exp(-k9 / t9) + 1.)) * exp(f) / (1. + g8 * g8)
            else:
                f = hour + 12. * (1. + sgn(t - hour)) * sgn(fabs(t - hour))
                gt = pi * (f - t) / k9
                f = (t - f) / t9
                g0 = c0 * (sin(gt) + g8 * (exp(f) - cos(gt))) / (1. + g8 * g8)
                f = c0 * (g8 * (exp(-k9 / t9) + 1.)) * exp((k9 - 24.) / 2.) / (1. + g8 * g8)
                g0 = max(g0, f)
        f = (1. + ssn / 250.) * m9 * sqrt(6. + 58. * sqrt(g0))
        f *= 1. - .1 * exp((k9 - 24.) / 3.)
        f *= 1. + .1 * (1. - sgn(lat1) * sgn(lat2))
        f *= 1. - .1 * (1. + sgn(fabs(sin(y3)) - cos(y3)))
        muf = min(muf, f)
        k1 += fabs(.9999 - 1. / k6)
    return muf
