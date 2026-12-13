"""Plan13 in Python: the reference that apps/SATTRACK is checked against.

The method is James Miller G3RUH's PLAN13 (1990): a Keplerian orbit with
the Earth's J2 precession of the node and perigee, a linear decay term
from the first derivative of the mean motion, the Sun from a mean orbit
with the equation of centre, and the observer on the WGS-84 ellipsoid.
Every formula and constant here is the one SATTRACK uses, in the same
order, so the two should agree to the last few digits.

Times are Plan13 day numbers: fnday(y, m, d) + the fraction of the day,
in UTC.
"""
import math

RE = 6378.137                  # WGS-84 equatorial radius, km
FL = 1 / 298.257223563         # flattening
GM = 398600.4418               # km^3/s^2
J2 = 1.08263e-3
WE = 2 * math.pi * 1.00273790935   # Earth's rotation, rad/day
W0 = WE / 86400                # rad/s
C_KMS = 299792.458
# Sidereal time and the Sun at 2000 Jan 0.0 UT (day number DG)
G0 = 98.9821                   # Greenwich hour angle of Aries, deg
MAS0 = 356.0507                # Sun's mean anomaly, deg
MASD = 0.98560028              # its rate, deg/day
INS = math.radians(23.4393)    # obliquity
EQC1, EQC2 = 0.03342, 0.00035  # Sun's equation of centre, rad
WW = 2 * math.pi / 365.2421874 # Sun's mean motion in RA, rad/day


def fnday(y, m, d):
    """Plan13's day number (valid March 1900 to February 2100)."""
    if m <= 2:
        y -= 1
        m += 12
    return int(y * 365.25) + int((m + 1) * 30.6) + d - 428


DG = fnday(2000, 1, 0)


def fndate(dn):
    """Day number -> (year, month, day)."""
    d = int(dn) + 428
    y = int((d - 122.1) / 365.25)
    d -= int(y * 365.25)
    m = int(d / 30.61)
    d -= int(m * 30.6)
    m -= 1
    if m > 12:
        m -= 12
        y += 1
    return y, m, d


def iso_day(s):
    """'2025-12-01T12:34:56.789' -> day number."""
    date, _, time = s.partition('T')
    y, m, d = (int(x) for x in date.split('-'))
    hh, mm, ss = time.split(':') if time else ('0', '0', '0')
    return fnday(y, m, d) + (int(hh) + (int(mm) + float(ss) / 60) / 60) / 24


class Observer:
    def __init__(self, lat, lon, ht_m):
        la, lo = math.radians(lat), math.radians(lon)
        cl, sl, co, so = math.cos(la), math.sin(la), math.cos(lo), math.sin(lo)
        rp = RE * (1 - FL)
        d = math.sqrt(RE * RE * cl * cl + rp * rp * sl * sl)
        rx = RE * RE / d + ht_m / 1000
        rz = rp * rp / d + ht_m / 1000
        self.u = (cl * co, cl * so, sl)
        self.e = (-so, co, 0.0)
        self.n = (-sl * co, -sl * so, cl)
        self.o = (rx * cl * co, rx * cl * so, rz * sl)
        self.vo = (-self.o[1] * W0, self.o[0] * W0, 0.0)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


class Sat:
    """name, epoch (day number), mean motion rev/day, eccentricity,
    inclination, RAAN, argument of perigee, mean anomaly (deg),
    revolution number at epoch, MEAN_MOTION_DOT (rev/day^2, ndot/2)."""

    def __init__(self, name, epoch, mm, ec, inc, ra, wp, ma, rv, m2):
        self.name = name
        self.de = epoch
        self.ec = ec
        self.inc = math.radians(inc)
        self.ra = math.radians(ra)
        self.wp = math.radians(wp)
        self.ma = math.radians(ma)
        self.rv = rv
        self.mm = mm * 2 * math.pi                     # rad/day
        m2 = m2 * 2 * math.pi
        self.n0 = self.mm / 86400                      # rad/s
        self.a0 = (GM / self.n0 / self.n0) ** (1 / 3)
        self.b0 = self.a0 * math.sqrt(1 - ec * ec)
        self.si, self.ci = math.sin(self.inc), math.cos(self.inc)
        pc = RE * self.a0 / (self.b0 * self.b0)
        pc = 1.5 * J2 * pc * pc * self.mm
        self.qd = -pc * self.ci
        self.wd = pc * (5 * self.ci * self.ci - 1) / 2
        self.dc = -2 * m2 / self.mm / 3
        teg = epoch - DG
        self.ghae = math.radians(G0) + teg * WE
        self.mrse = math.radians(G0) + teg * WW + math.pi
        self.mase = math.radians(MAS0 + MASD * teg)

    def at(self, t, obs):
        """Everything SATTRACK shows for day number t."""
        T = t - self.de
        dt = self.dc * T / 2
        kd = 1 + 4 * dt
        kdp = 1 - 7 * dt
        m = self.ma + self.mm * T * (1 - 3 * dt)
        ap = self.wp + self.wd * T * kdp
        raan = self.ra + self.qd * T * kdp
        # orbit number: ascending node passages since the epoch
        rn = self.rv + math.floor((m + ap) / (2 * math.pi)) \
            - math.floor((self.ma + self.wp) / (2 * math.pi))
        m = m - 2 * math.pi * math.floor(m / (2 * math.pi))
        ea = m
        while True:
            c, s = math.cos(ea), math.sin(ea)
            dnom = 1 - self.ec * c
            d = (ea - self.ec * s - m) / dnom
            ea -= d
            if abs(d) < 1e-5:
                break
        a = self.a0 * kd
        b = self.b0 * kd
        rs = a * dnom
        sx, sy = a * (c - self.ec), b * s
        vx, vy = -a * s / dnom * self.n0, b * c / dnom * self.n0
        cw, sw = math.cos(ap), math.sin(ap)
        cq, sq = math.cos(raan), math.sin(raan)
        ci, si = self.ci, self.si
        p = (cw * cq - sw * ci * sq, cw * sq + sw * ci * cq, sw * si)
        q = (-sw * cq - cw * ci * sq, -sw * sq + cw * ci * cq, cw * si)
        sat = [sx * p[i] + sy * q[i] for i in range(3)]
        vel = [vx * p[i] + vy * q[i] for i in range(3)]
        # the Sun
        mas = self.mase + math.radians(MASD) * T
        tas = self.mrse + WW * T + EQC1 * math.sin(mas) + EQC2 * math.sin(2 * mas)
        sun = [math.cos(tas), math.sin(tas) * math.cos(INS), math.sin(tas) * math.sin(INS)]
        # to the rotating Earth
        g = self.ghae + WE * T
        cg, sg = math.cos(g), math.sin(g)

        def rot(v):
            return (v[0] * cg + v[1] * sg, -v[0] * sg + v[1] * cg, v[2])
        S, V, H = rot(sat), rot(vel), rot(sun)
        cua = -dot(S, H) / rs
        umd = rs * math.sqrt(max(0.0, 1 - cua * cua)) / RE
        eclipsed = cua >= 0 and umd <= 1
        r = [S[i] - obs.o[i] for i in range(3)]
        rng = math.sqrt(dot(r, r))
        r = [x / rng for x in r]
        el = math.degrees(math.asin(dot(r, obs.u)))
        az = math.degrees(math.atan2(dot(r, obs.e), dot(r, obs.n))) % 360
        rr = sum((V[i] - obs.vo[i]) * r[i] for i in range(3))
        slat = math.asin(S[2] / rs)
        slon = math.degrees(math.atan2(S[1], S[0]))
        alt = rs - RE * (1 - FL * math.sin(slat) ** 2)
        sunel = math.degrees(math.asin(dot(H, obs.u)))
        return dict(az=az, el=el, range=rng, rr=rr, lat=math.degrees(slat),
                    lon=slon, alt=alt, orbit=rn, eclipsed=eclipsed,
                    sunel=sunel, S=S)


def next_pass(sat, obs, t0, limit=2.0, minel=0.0):
    """The search SATTRACK makes: coarse steps while the satellite is
    below the horizon, regula falsi for AOS and LOS, bigger steps
    through the pass, and the pass's midpoint, for the highest point
    and the sunlight flags.  Returns a dict, or None if there is no
    pass reaching minel before t0 + limit days."""
    tend = t0 + limit
    t = t0
    while True:
        p = _pass(sat, obs, t, tend)
        if p is None or p['maxel'] >= minel:
            return p
        t = p['los'] + 7e-4


def _pass(sat, obs, t, tend):
    def calc(t):
        return sat.at(t, obs)
    x = calc(t)
    flg = 18
    if x['el'] < 0:
        flg = 2
        while x['el'] < 0:
            t1, e1 = t, x['el']
            t += -x['el'] * ((x['range'] * 0 + x['alt']) * 4.1666667e-8 + 1.61e-4) + 7e-4
            if t > tend:
                return None
            x = calc(t)
        t, x = refine(calc, t1, e1, t, x)
    aos, aaz, emax = t, x['az'], x['el']

    def note(x, flg, emax):
        lit = not x['eclipsed']
        flg = flg | 1 if lit else flg & ~2
        if lit and x['sunel'] < -6:
            flg |= 4
        return flg, max(emax, x['el'])
    while True:
        flg, emax = note(x, flg, emax)
        t1, e1 = t, x['el']
        t += math.cos(math.radians(x['el'] - 1)) * math.sqrt(x['alt']) * 1e-4
        if t >= tend:
            flg |= 8
            los = t
            break
        x = calc(t)
        if x['el'] < 0:
            los, x = refine(calc, t1, e1, t, x)
            break
    laz = x['az']
    flg, emax = note(x, flg, emax)
    xm = calc((aos + los) / 2)
    flg, emax = note(xm, flg, emax)
    flag = 'EPPSVVVV'[flg & 7] + ('*' if flg & 16 else '')
    return dict(aos=aos, aaz=aaz, maxel=emax, los=los, laz=laz, flag=flag)


def refine(calc, t1, e1, t, x):
    """Regula falsi on elevation, keeping the crossing between t1 and t,
    as SATTRACK's ZERO does."""
    for _ in range(6):
        e = x['el']
        if e == e1:
            break
        tn = t - (t - t1) * e / (e - e1)
        xn = calc(tn)
        if (xn['el'] < 0) != (e < 0):
            t1, e1 = t, e
        t, x = tn, xn
        if abs(x['el']) < 0.03:
            break
    return t, x


def fmt_time(t):
    y, m, d = fndate(t)
    s = round((t - math.floor(t)) * 86400)
    return '%04d-%02d-%02d %02d:%02d:%02d' % (y, m, d, s // 3600, s // 60 % 60, s % 60)
