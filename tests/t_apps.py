#!/usr/bin/env python3
"""Run the applications in apps/ under emulation with keys a user would
press, and check what they show and the files they write.  SATTRACK is
checked against tests/plan13.py, the same Plan13 method in Python: the
positions, the Doppler shifts and every pass it predicts.  The other
applications are checked against results worked out independently when
they were written (Python, and the published examples their methods
come from).

    python3 tests/t_apps.py [NAME ...]      only some of them
    python3 tests/t_apps.py --show NAME     print what a test shows
"""
import datetime
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import session
import plan13

FILES = os.path.join(HERE, 'files_apps')
UNKNOWN = re.compile(r'^(L\d+: )?\S+ \?$', re.M)
BANNER = re.compile(r'^Forth74 \S+ (cold|warm) ')

SATS = '''ISS,2026-12-10T12:00:00.000,15.50000000,.0005000,51.6400,120.0000,80.0000,200.0000,50000,.00010000,145.8,145.99
AO-7,2026-12-11T06:30:15.500,12.53630000,.0012000,101.9800,200.1234,210.5678,150.4321,30000,-.00000030,145.95,432.15
MOLNIYA 1-99,2026-12-12T00:00:00.000,2.00600000,.7200000,63.4000,80.0000,270.0000,10.0000,1000,.00000000
QO-100,2026-12-12T00:00:00.000,1.00271000,.0002000,0.0500,90.0000,180.0000,0.0000,3000,.00000000,10489.55,2400.05
'''


def sat(name):
    for line in SATS.splitlines():
        f = line.split(',')
        if f[0].startswith(name):
            return plan13.Sat(f[0], plan13.iso_day(f[1]), *(float(x) for x in f[2:10]))
    raise KeyError(name)


def freqs(name):
    for line in SATS.splitlines():
        f = line.split(',')
        if f[0].startswith(name):
            return float(f[10]), float(f[11])


def run(keys, files=None, cycles=8_000_000_000, fail=None, setup=None, tap=None):
    """Keys into a fresh Forth74 with lib/ and apps/ on the drive.  With
    fail, fail(mode, name) sees every OPEN first, and a status it gives
    goes back in place of the drive's answer."""
    if os.path.isdir(FILES):
        shutil.rmtree(FILES)
    os.makedirs(FILES)
    for d in ('lib', 'apps'):
        for name in os.listdir(os.path.join(ROOT, d)):
            shutil.copy(os.path.join(ROOT, d, name), os.path.join(FILES, '100.' + name))
    for k, v in (files or {}).items():
        with open(os.path.join(FILES, k), 'w') as f:
            f.write(v)
    s = session.Session(files_dir=FILES)
    if fail:
        drive = s.t.devices.bus

        def bus(dev, cmd, lun, buflen, data, flags=None):
            if cmd == 0 and len(data) > 3:
                st = fail(data[2] & 0xC0, bytes(data[3:]).decode('latin1').strip())
                if st:
                    return st, b''
            return drive(dev, cmd, lun, buflen, data, flags)
        s.t.devices.bus = bus
    if setup:
        setup(s.t.devices)
    if tap:
        tap(s.t)
    s.stop = s.enter('0 DWELL !\n' + keys, max_cycles=cycles)
    return s


def drive(name):
    """What a file on the drive holds, or None."""
    path = os.path.join(FILES, name)
    return open(path, 'rb').read().decode('latin1') if os.path.exists(path) else None


def lines(s):
    return [l.replace(' [key]', '') for l in s.t.transcript]


def after(s, cmd):
    """The lines shown after the command line typed as cmd."""
    out, take = [], False
    for l in lines(s):
        if l.startswith('> '):
            if take:
                break
            take = l[2:] == cmd
        elif take:
            out.append(l)
    return out


def nums(text):
    return [float(x) for x in re.findall(r'-?\d+\.?\d*(?:E-?\d+)?', text)]


def close(a, b, tol):
    return abs(a - b) <= tol


def hms(text):
    h, m, s = (int(x) for x in text.split(':'))
    return h * 3600 + m * 60 + s


def ref_passes(name, obs, t0, n, minel=0.0):
    sv, out, t = sat(name), [], t0
    for _ in range(n):
        p = plan13.next_pass(sv, obs, t, minel=minel)
        if p is None:
            break
        out.append(p)
        t = p['los'] + 7e-4
    return out


PASS = re.compile(r'^\+(\d+) (\d\d:\d\d:\d\d) +(\d+) +(-?\d+) +(\d+) (\d+):(\d\d) ([EPSV]\*?)$')


def check_passes(s, refs, t0, problems, label):
    """Every pass line SATTRACK showed, against the reference."""
    shown = [PASS.match(l) for l in lines(s)]
    shown = [m for m in shown if m]
    if len(shown) < len(refs):
        problems.append('%s: %d passes shown, %d wanted' % (label, len(shown), len(refs)))
    import math
    for m, p in zip(shown, refs):
        day = int(math.floor(p['aos']) - math.floor(t0))
        sec = (p['aos'] - math.floor(p['aos'])) * 86400
        dur = (p['los'] - p['aos']) * 86400
        got = (int(m.group(1)), hms(m.group(2)), int(m.group(3)), int(m.group(4)),
               int(m.group(5)), int(m.group(6)) * 60 + int(m.group(7)), m.group(8))
        ok = (got[0] == day and close(got[1], sec, 2) and close(got[2], p['aaz'] % 360, 1.01)
              and close(got[3], p['maxel'], 1.01) and close(got[4], p['laz'] % 360, 1.01)
              and close(got[5], dur, 2) and got[6] == p['flag'])
        if not ok:
            problems.append('%s: %s, wanted day %d %s az %.1f max %.1f los az %.1f %.0f s %s'
                            % (label, m.group(0), day, plan13.fmt_time(p['aos']), p['aaz'],
                               p['maxel'], p['laz'], dur, p['flag']))


# ---------------------------------------------------------------- SATTRACK
# SATTRACK must leave at least this much of a cold dictionary free (the
# libraries guide gives the figure as it is now)
SATTRACK_FREE = 32


def t_sattrack_position(show):
    keys = '''INCLUDE 100.SATTRACK
UNUSED .
SITE 38.88 -77.10 60
LOAD ISS


UTC 2026-12-13 16:45:00
NOW AT LOOK AZ F. EL F.
RNG F.
NOW RATE RR F.
.P1
.P2
.P3
GRID FM18lv LAT F. LON F.
LOAD XYZ
'''
    s = run(keys, {'100.SATS': SATS})
    problems = []
    free = nums(' '.join(after(s, 'UNUSED .')))[0]
    if free < SATTRACK_FREE:
        problems.append('%d bytes free after SATTRACK, under the budget of %d' % (free, SATTRACK_FREE))
    obs = plan13.Observer(38.88, -77.10, 60)
    t = plan13.iso_day('2026-12-13T16:45:00')
    sv = sat('ISS')
    x = sv.at(t, obs)
    rr = sv.at(t + 1 / 86400, obs)['range'] - x['range']
    az, el = nums(' '.join(after(s, 'NOW AT LOOK AZ F. EL F.')))
    rng, = nums(' '.join(after(s, 'RNG F.')))
    got_rr, = nums(' '.join(after(s, 'NOW RATE RR F.')))
    if not (close(az, x['az'], 1e-4) and close(el, x['el'], 1e-4) and close(rng, x['range'], 1e-3)):
        problems.append('az %r el %r range %r, wanted %r %r %r' % (az, el, rng, x['az'], x['el'], x['range']))
    if not close(got_rr, rr, 1e-5):
        problems.append('range rate %r, wanted %r' % (got_rr, rr))
    down, up = freqs('ISS')
    rx, tx = nums(' '.join(after(s, '.P1')).replace('RX', ' ').replace('TX', ' '))
    if not (close(rx, down * (1 - rr / plan13.C_KMS), 2e-6) and close(tx, up * (1 + rr / plan13.C_KMS), 2e-6)):
        problems.append('RX %r TX %r' % (rx, tx))
    p2 = ' '.join(after(s, '.P2'))
    want2 = '%.3g %s %.3g %s %dkm' % (abs(x['lat']), 'NS'[x['lat'] < 0], abs(x['lon']), 'EW'[x['lon'] < 0], int(x['alt']))
    if p2 != want2:
        problems.append('.P2 shows %r, wanted %r' % (p2, want2))
    p3 = ' '.join(after(s, '.P3'))
    if p3 != '16:45:00 ' + ('Eclipse' if x['eclipsed'] else 'Sunlit') + (' Visible' if not x['eclipsed'] and x['sunel'] < -6 and x['el'] > 0 else ''):
        problems.append('.P3 shows %r' % p3)
    if after(s, 'GRID FM18lv LAT F. LON F.') != ['38.89583333 -77.04166667']:
        problems.append('GRID: %r' % after(s, 'GRID FM18lv LAT F. LON F.'))
    if after(s, 'LOAD XYZ') != ['Not found']:
        problems.append('LOAD XYZ: %r' % after(s, 'LOAD XYZ'))
    return s, problems


def t_sattrack_passes(show):
    keys = '''INCLUDE 100.SATTRACK
SITE 38.88 -77.10 60
LOAD AO-7


UTC 2026-12-13 15:30
PASSES
  t  {BREAK}
LOAD ISS


PASSES
   {BREAK}
'''
    s = run(keys, {'100.SATS': SATS}, cycles=30_000_000_000)
    problems = []
    obs = plan13.Observer(38.88, -77.10, 60)
    t0 = plan13.iso_day('2026-12-13T15:30:00')
    ao7 = ref_passes('AO-7', obs, t0, 3)
    iss = ref_passes('ISS', obs, t0, 3)
    split = [i for i, l in enumerate(lines(s)) if l == '> LOAD ISS'][0]

    class Part:
        pass
    a, b = Part(), Part()
    a.t, b.t = Part(), Part()
    a.t.transcript = s.t.transcript[:split]
    b.t.transcript = s.t.transcript[split:]
    check_passes(a, ao7, t0, problems, 'AO-7')
    check_passes(b, iss, t0, problems, 'ISS')
    # the table of AO-7's third pass: its first two lines
    p = ao7[2]
    sv = sat('AO-7')
    down, _ = freqs('AO-7')
    rows = [l for l in lines(s) if re.match(r'^\d\d:\d\d:\d\d +\d+ +-?\d+ \d', l)]
    if len(rows) < 2:
        problems.append('table: %r' % rows)
    else:
        for k, row in enumerate(rows[:2]):
            tt = p['aos'] + k * 60 / 86400
            x = sv.at(tt, obs)
            rr = sv.at(tt + 1 / 86400, obs)['range'] - x['range']
            f = row.split()
            if not (close(hms(f[0]), (tt % 1) * 86400, 1) and abs(int(f[1]) - x['az']) <= 1
                    and abs(int(f[2]) - x['el']) <= 1
                    and close(float(f[3]), down * (1 - rr / plan13.C_KMS), 2e-6)):
                problems.append('table line %r, wanted az %.2f el %.2f rx %.6f'
                                % (row, x['az'], x['el'], down * (1 - rr / plan13.C_KMS)))
    return s, problems


def t_sattrack_geo(show):
    keys = '''INCLUDE 100.SATTRACK
SITE 20.0 -140.0 50
LOAD QO


UTC 2026-12-13 15:30
PASSES
 {BREAK}
50 TO MINEL PASSES
 0 TO MINEL
10 TO MINEL SITE 38.88 -77.10 60
NEXT
xxxx'''
    s = run(keys, {'100.SATS': SATS}, cycles=30_000_000_000)
    problems = []
    flat = ''.join(lines(s))
    # the line is 33 characters, so S* goes on to the next line
    if '+0 15:30:00 240 48 240 2880:00S*' not in flat:
        problems.append('geostationary pass line missing')
    if 'No pass in 2 days' not in lines(s):
        problems.append('no "No pass in 2 days" for MINEL 50')
    obs = plan13.Observer(38.88, -77.10, 60)
    t0 = plan13.iso_day('2026-12-13T15:30:00')
    nxt = re.compile(r'^(.{1,8}) \+(\d) (\d\d:\d\d:\d\d) +(\d+) ([EPSV]\*?)$')
    shown = [m for m in (nxt.match(l) for l in lines(s)) if m]
    for name, m in zip(('ISS', 'AO-7'), shown):
        p = ref_passes(name, obs, t0, 1, minel=10)[0]
        if not (m.group(1).strip() == name and int(m.group(2)) == int(p['aos'] // 1 - t0 // 1)
                and close(hms(m.group(3)), (p['aos'] % 1) * 86400, 2)
                and abs(int(m.group(4)) - p['maxel']) <= 1.01 and m.group(5) == p['flag']):
            problems.append('NEXT %r, wanted %s max %.1f %s'
                            % (m.group(0), plan13.fmt_time(p['aos']), p['maxel'], p['flag']))
    if len(shown) < 3 or not shown[2].group(1).startswith('MOLNIYA'):
        problems.append('NEXT lines: %r' % [m.group(0) for m in shown])
    if 'QO-100 none' not in lines(s):
        problems.append('no "QO-100 none" from NEXT at 10 degrees')
    return s, problems


def t_omm2sat(show):
    """The converter, from TLEs and from AMSAT-style OMM JSON."""
    d = tempfile.mkdtemp()
    tle = os.path.join(d, 'in.tle')
    with open(tle, 'w') as f:
        f.write('OSCAR 7 (AO-7)\n'
                '1 07530U 74089B   26347.27767588 -.00000050  00000-0 -21015-4 0  9993\n'
                '2 07530 101.9850   2.3536 0012375 148.8481 222.6392 12.53701004382966\n'
                'ISS (ZARYA)\n'
                '1 25544U 98067A   08264.51782528 -.00002182  00000-0 -11606-4 0  2927\n'
                '2 25544  51.6416 247.4627 0006703 130.5360 325.0288 15.72125391563537\n')
    js = os.path.join(d, 'in.json')
    with open(js, 'w') as f:
        f.write('[{"AMSAT_NAME": "AO-07", "OBJECT_NAME": "OSCAR 7", "NORAD_CAT_ID": 7530,'
                ' "INCLINATION": 101.985, "ECCENTRICITY": 0.00123747, "RA_OF_ASC_NODE": 2.3536,'
                ' "ARG_OF_PERICENTER": 148.8481, "MEAN_ANOMALY": 222.6392,'
                ' "MEAN_MOTION": 12.53701004, "EPOCH": "2026-12-13T06:39:51.196032",'
                ' "REV_AT_EPOCH": 38296, "MEAN_MOTION_DOT": -5e-07},'
                # a placeholder, as AMSAT's bulletin carries for a satellite
                # without elements yet: skipped, not a crash
                ' {"AMSAT_NAME": "LILIUM-4", "NORAD_CAT_ID": null, "EPOCH": null,'
                ' "MEAN_MOTION": null, "ECCENTRICITY": null, "INCLINATION": null,'
                ' "RA_OF_ASC_NODE": null, "ARG_OF_PERICENTER": null, "MEAN_ANOMALY": null,'
                ' "REV_AT_EPOCH": null, "MEAN_MOTION_DOT": null}]')
    fq = os.path.join(d, 'f.csv')
    with open(fq, 'w') as f:
        f.write('# name or number, down, up\nAO-07,145.95,432.15\n25544,145.8,145.99\n')
    tool = os.path.join(ROOT, 'tools', 'omm2sat.py')
    a = subprocess.run([sys.executable, tool, tle, '--short', '--freq', fq],
                       capture_output=True, text=True).stdout
    rb = subprocess.run([sys.executable, tool, js, '--freq', fq],
                        capture_output=True, text=True)
    b = rb.stdout
    shutil.rmtree(d)
    want_a = ('AO-7,2026-12-13T06:39:51.196,12.53701004,.0012375,101.985,2.3536,148.8481,'
              '222.6392,38296,-5E-7,145.95,432.15\n'   # AO-07's, in the frequency file
              'ISS (ZARYA),2008-09-20T12:25:40.104,15.72125391,.0006703,51.6416,247.4627,'
              '130.536,325.0288,56353,-2.182E-5,145.8,145.99\n')
    want_b = ('AO-07,2026-12-13T06:39:51.196,12.53701004,.00123747,101.985,2.3536,148.8481,'
              '222.6392,38296,-5E-7,145.95,432.15\n')
    problems = []
    if a != want_a:
        problems.append('from TLEs:\n%s' % a)
    if b != want_b:
        problems.append('from JSON:\n%s' % b)
    if rb.returncode or 'skipped LILIUM-4: no elements' not in rb.stderr:
        problems.append('the placeholder: %r' % rb.stderr[-200:])
    if any(len(l) > 128 for l in (a + b).splitlines()):
        problems.append('a record is over 128 characters')
    # SATTRACK reads what the converter wrote: AO-7 from the TLE, where
    # the Python reference puts it from the same numbers
    s = run('INCLUDE 100.SATTRACK\nSITE 38.88 -77.10 60\nLOAD AO-7\n\n\n'
            'UTC 2026-12-14 00:20:00\nNOW AT LOOK AZ F. EL F. RNG F.\n', {'100.SATS': a})
    f = a.splitlines()[0].split(',')
    sv = plan13.Sat(f[0], plan13.iso_day(f[1]), *(float(x) for x in f[2:10]))
    x = sv.at(plan13.iso_day('2026-12-14T00:20:00'), plan13.Observer(38.88, -77.10, 60))
    got = nums(' '.join(after(s, 'NOW AT LOOK AZ F. EL F. RNG F.')))
    if len(got) != 3 or not (close(got[0], x['az'], 1e-4) and close(got[1], x['el'], 1e-4)
                             and close(got[2], x['range'], 1e-3)):
        problems.append('AO-7 from the converted TLE: %r, wanted %.7f %.7f %.7f'
                        % (got, x['az'], x['el'], x['range']))
    return s, problems


# ------------------------------------------------------------- the others
SIMPLE = [
    ('TVMCALC', '''INCLUDE 100.FINANCE
INCLUDE 100.BUSINESS
INCLUDE 100.TVMCALC
TVM
360N6.5I250000V0FM12A   R S  {BREAK}-1500MNIBQ''', None,
     ['PMT  -1,580.17 END 12/yr', 'Bal 247,205.69 after 12', 'Principal -2,794.31',
      'Interest -16,167.73', 'Effective 6.6971852 %', 'Yr 1 Int -16,167.73',
      'P -2,794.31 B 247,205.69', 'N    431.4577386 END 12/yr', 'I%YR 6.5 END 12/yr',
      'I%YR 6.5 BEG 12/yr'], None),
    ('CASHCALC', '''INCLUDE 100.CASHFLOW
INCLUDE 100.BUSINESS
INCLUDE 100.CASHCALC
CASH
E-1000
300.5
1
400
3

N10
    I M10
12
 P L   S
 O
 L   Q''', None,
     ['NPV 177.49', 'NFV 259.87', 'Index 1.177491633', 'Discounted payback 3.35033625',
      'IRR 17.59221189 %', 'MIRR 15.37515725 %', 'Payback 2.74875 periods',
      'CF0 -1,000.00 x1', 'CF1 300.50 x1', 'CF2 400.00 x3', 'Saved', '3 flows'],
     {'100.FLOWS': '-1000.00,1\n300.50,1\n400.00,3\n'}),
    ('BIZCALC', '''INCLUDE 100.BUSINESS
INCLUDE 100.DATES
INCLUDE 100.BIZCALC
BIZ
M80
100
  M80

25
  %50
65
 T200
10
 8.25
 B50000
10
4
  G100
200
5
 D10000
1000
5
d
     A2026-01-01
2026-12-31
 2026-12-13
90
 Q''', None,
     ['Price 100.00 Profit 20.00', 'Markup 25.00 % Margin 20.00 %', 'Price 100.00 Profit 20.00',
      'Change 30.00 %', 'Net 180.00 Off 20.00', 'Total 194.85 Tax 14.85', 'Units 8333.333333',
      'Sales 83,333.33', 'Growth 14.87 % a year', 'Y1 4,000.00 B 6,000.00',
      'Y2 2,400.00 B 3,600.00', 'Y5 296.00 B 1,000.00', 'Days 364 30/360 360',
      '2027-03-13 Sat'], None),
    ('LEDGER', '''INCLUDE 100.BUSINESS
INCLUDE 100.LEDGER
BOOK
A2026-12-01
2500
PAY
December pay
A
-1200
RENT
Flat
A2026-12-05
-45.50
FOOD
Market
A2026-11-28
-30.20
FOOD
Shop
B C   M2026-12
   FFlat
 L     Q''', None,
     ['Balance 1,224.30 4 entries', 'PAY 2,500.00', 'RENT -1,200.00', 'FOOD -75.70',
      'In 2,500.00', 'Out -1,245.50', 'Net 1,254.50', '12-01 -1200.00 RENT Flat',
      '11-28 -30.20 FOOD Shop'],
     {'100.BOOKS': '2026-12-01,2500.00,PAY,December pay\n2026-12-01,-1200.00,RENT,Flat\n'
                   '2026-12-05,-45.50,FOOD,Market\n2026-11-28,-30.20,FOOD,Shop\n'}),
    ('SKY', '''INCLUDE 100.SKY
SITE 38.88 -77.10
ZONE -5
DATE 2026-12-13
SUN
     MOON
     AT 21:30
  EME 144.1
   ''', None,
     ['Sun 07:18 16:47', 'Noon 12:03 el 27.9', 'Civil 06:48 17:17', 'Nautical 06:15 17:50',
      'Astro 05:43 18:23', 'Moon 10:38 21:00', '18% waxing age 4.15',
      'New moon 01-07 15:25', 'Full moon 12-23 20:38', 'Sun az 284.5 el -54.',
      'Moon az 253.4 el -6.12', 'Distance 403154 km', 'Path loss 252.9 dB'], None),
    ('SOLVER', 'INCLUDE 100.FORMULA\nINCLUDE 100.SOLVER\nSOLVE\n'
               'R1\n3\n I0\n2\n D2\n M-1\n1\n    F SIN(X)/X\nI1\nPI\n =A=9.81\n'
               'F A*X^2/2\nV3\n T0\n1\n0.5\n   Q', None,
     ['x=2.094551482 f=', 'Integral -10.', "x=2. f'=10.", 'Min at 0.8164965',
      'f=-6.088662108', 'Max at -0.8164965', 'f=-3.911337892', 'Integral 0.9058539816',
      'x=3. f=44.145', 'x=0. f=0.', 'x=0.5 f=1.22625', 'x=1. f=4.905'], None),
    ('LOGBOOK', 'INCLUDE 100.LOGBOOK\nLOG\nS20261213\n2M\nFM\nAO-91\nN8HM\nFM18\n'
                'QW1AW\n1830\nFN31\n\n\nFirst pass\nQK1ABC\n1834\nFN42\n\n\n\n'
                'QW1AW\n 1842\n\n\n\n\nN DW1AW\n   L   X', None,
     ['3 contacts 2 grids', 'Done', 'Log: Q D S N L F X  W1AW', '20261213 1830 W1AW 2M FM',
      '20261213 1842 W1AW 2M FM', '20261213 1834 K1ABC 2M FM'],
     None),
    # a four-character grid means its centre, as in SATTRACK
    ('SKY-GRID', 'INCLUDE 100.SKY\nGRID FM18 LAT F. LON F.\n', None, ['38.5 -77.'], None),
    # a root at an end of the range is found, not refused for want of a
    # change of sign
    ('SOLVER-ENDS', 'INCLUDE 100.FORMULA\nINCLUDE 100.SOLVER\nSOLVE\nF X*(X-1)\nR0\n1\n Q', None,
     ['x=0. f=0.'], None),
]


def t_simple(name, keys, files, wants, want_files, show):
    # each ends at the prompt with both stacks empty, for want of keys
    s = run(keys.rstrip('\n') + '\nDEPTH . FDEPTH .\n', files, cycles=20_000_000_000)
    # what the display showed: not the commands typed, nor the banner with its
    # version number, where a wanted text could otherwise be found
    shown = [l for l in lines(s) if not l.startswith('> ') and not BANNER.match(l)]
    out = '\n'.join(shown)
    flat = ''.join(shown)
    problems = ['missing %r' % w for w in wants if w not in out and w not in flat]
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks at the end: %r' % after(s, 'DEPTH . FDEPTH .'))
    if s.stop != 'input exhausted':
        problems.append('stopped: %r' % s.stop)
    if UNKNOWN.search(out) or 'Error ' in out:
        problems.append('an error was shown')
    for fname, want in (want_files or {}).items():
        path = os.path.join(FILES, fname)
        got = open(path).read() if os.path.exists(path) else None
        if got != want:
            problems.append('%s holds %r' % (fname, got))
    if name == 'LOGBOOK':
        problems += logbook_file()
    return s, problems


def logbook_file():
    path = os.path.join(FILES, '100.LOGADI')
    if not os.path.exists(path):
        return ['no 100.LOGADI']
    text = open(path).read()
    problems = []
    if not text.startswith('Forth74 LOGBOOK <ADIF_VER:5>3.1.4 <PROGRAMID:7>FORTH74 <EOH>\n'):
        problems.append('ADIF header: %r' % text[:80])
    recs = text.split('<EOR>')[:-1]
    if len(recs) != 3:
        problems.append('%d ADIF records' % len(recs))
    for want in ('<CALL:4>W1AW', '<QSO_DATE:8>20261213', '<TIME_ON:4>1830', '<BAND:2>2M',
                 '<MODE:2>FM', '<GRIDSQUARE:4>FN31', '<SAT_NAME:5>AO-91', '<PROP_MODE:3>SAT',
                 '<STATION_CALLSIGN:4>N8HM', '<MY_GRIDSQUARE:4>FM18', '<COMMENT:10>First pass',
                 '<CALL:5>K1ABC', '<TIME_ON:4>1842', '<RST_SENT:2>59', '<RST_RCVD:2>59'):
        if want not in text:
            problems.append('ADIF lacks %s' % want)
    if any(len(l) > 128 for l in text.splitlines()):
        problems.append('an ADIF line is over 128 characters')
    return problems


def track_clock(key):
    """The clock, in seconds of the day, after TRACK has taken one key and
    been left with ENTER.  STEP and CALC are 0, so that only the key
    moves the clock.  A key reaches TRACK through Forth74's one-key
    buffer, so ENTER can only follow once TRACK has taken the first key:
    the run stops part way through TRACK and goes on with ENTER."""
    setup = ('INCLUDE 100.SATTRACK\nSITE 38.88 -77.10 60\nLOAD ISS\n\n\n'
             '0 TO STEP 0 TO CALC\nUTC 2026-12-13 16:45:00\n')
    go = 'TRACK\n{KEY:%s}' % key
    show = 'NOW 739978E F- 86400E F* F.'
    if session.real_os():
        s = run(setup, {'100.SATS': SATS})        # stops at the prompt
        s.t.type(go)
        s.t.m.run(60_000_000)                      # TRACK takes the key
        s.t.type('{KEY:\r}' + show + '\n')
        s.t.m.run(400_000_000)
        s.t.flush()
    else:
        # the model cannot go on from a prompt it stopped at, so this run
        # goes on into TRACK, 60M cycles beyond where the prompt was
        p = run(setup, {'100.SATS': SATS}).t.cpu.icount
        s = run(setup + go, {'100.SATS': SATS}, cycles=p + 60_000_000)
        s.t.type('{KEY:\r}' + show + '\n')
        s.t.run(max_cycles=s.t.cpu.icount + 400_000_000)
    return s, nums(' '.join(after(s, show)))


def t_sattrack_track(show):
    """TRACK's + and - keys put the clock a second forward and back."""
    problems = []
    for key, want in (('+', 60301), ('-', 60299)):     # from 16:45:00
        s, got = track_clock(key)
        if not (got and close(got[0], want, 0.01)):
            problems.append('TRACK with %s left the clock at %r s, wanted %d' % (key, got, want))
    return s, problems


def t_sattrack_limits(show):
    """What once went wrong at the edges: a geostationary range and height
    shown in full (and in the table when there is no downlink), no
    Visible below the horizon, the centre of a four-character grid, and
    a time that rounds to midnight shown on the next day."""
    keys = """INCLUDE 100.SATTRACK
SITE 20 -140 50
UTC 2026-12-13 12:00:00
LOAD QO

NOW AT LOOK RNG F. RS RE F- F.
.P0
.P2
0E TO FDN NOW TO AOS NOW 0.0001E F+ TO LOS TABLE

SITE 38.88 -77.10 60
UTC 2026-12-13 00:00:00
LOAD ISS

NOW AT LOOK EL F.
.P3
GRID FM18 LAT F. LON F.
UTC 2026-12-13 23:59:59.8
UTC 2026-12-13 12:00:00
NOW 43199.8E 86400E F/ F+ FDUP .DAY SPACE .TM
DEPTH . FDEPTH .
"""
    s = run(keys, {'100.SATS': SATS})
    problems = []
    x = sat('QO-100').at(plan13.iso_day('2026-12-13T12:00:00'), plan13.Observer(20, -140, 50))
    got = nums(' '.join(after(s, 'NOW AT LOOK RNG F. RS RE F- F.')))
    if len(got) != 2 or not (close(got[0], x['range'], 1e-3) and close(got[1], x['alt'], 1e-3)):
        problems.append('QO-100 range and height %r, wanted %.5f %.5f' % (got, x['range'], x['alt']))
    km, h = int(x['range']), int(x['alt'])
    p0 = ' '.join(after(s, '.P0'))
    if not p0.startswith('QO-100 ') or not p0.endswith(' R%d' % km):
        problems.append('.P0 shows %r, wanted R%d at the end' % (p0, km))
    if not ' '.join(after(s, '.P2')).endswith(' %dkm' % h):
        problems.append('.P2 shows %r, wanted %dkm' % (after(s, '.P2'), h))
    row = after(s, '0E TO FDN NOW TO AOS NOW 0.0001E F+ TO LOS TABLE')
    m = re.match(r'^12:00:00 +(\d+) +(\d+) +(\d+)km$', row[0] if row else '')
    if not (m and abs(int(m.group(1)) - x['az']) <= 1 and abs(int(m.group(2)) - x['el']) <= 1
            and int(m.group(3)) == km):
        problems.append('TABLE without a downlink shows %r' % row)
    if after(s, '.P3') != ['00:00:00 Sunlit']:
        problems.append('ISS 38 degrees below the horizon: .P3 shows %r' % after(s, '.P3'))
    if after(s, 'GRID FM18 LAT F. LON F.') != ['38.5 -77.']:
        problems.append('GRID FM18: %r, wanted the centre 38.5 -77.' % after(s, 'GRID FM18 LAT F. LON F.'))
    if after(s, 'UTC 2026-12-13 23:59:59.8') != ['00:00:00']:
        problems.append('UTC 23:59:59.8 shows %r' % after(s, 'UTC 2026-12-13 23:59:59.8'))
    if after(s, 'NOW 43199.8E 86400E F/ F+ FDUP .DAY SPACE .TM') != ['+1 00:00:00']:
        problems.append('23:59:59.8 as a pass time: %r'
                        % after(s, 'NOW 43199.8E 86400E F/ F+ FDUP .DAY SPACE .TM'))
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks at the end: %r' % after(s, 'DEPTH . FDEPTH .'))
    return s, problems


def t_sattrack_step(show):
    """TRACK with a long STEP and the default CALC (24200 ms, timed on a
    TI-74): the clock goes forward by STEP and CALC each time (the sum
    once passed 32767 ms in a cell and the clock went back)."""
    setup = ('INCLUDE 100.SATTRACK\nSITE 38.88 -77.10 60\nLOAD ISS\n\n\n'
             '30 TO STEP\nUTC 2026-12-13 16:45:00\n')
    show_ = 'NOW 739978E F- 86400E F* F.'
    # a page, one wait of 30 s (300 waits of 100 MS, about 45 000 cycles
    # each now that MS is timed for the TI-74), the next page and a part
    # of the next wait
    wait = 28_000_000
    if session.real_os():
        s = run(setup, {'100.SATS': SATS})
        s.t.type('TRACK\n')
        s.t.m.run(wait)
        s.t.type('{KEY:\r}' + show_ + '\n')
        s.t.m.run(400_000_000)
        s.t.flush()
    else:
        p = run(setup, {'100.SATS': SATS}).t.cpu.icount
        s = run(setup + 'TRACK\n', {'100.SATS': SATS}, cycles=p + wait)
        s.t.type('{KEY:\r}' + show_ + '\n')
        s.t.run(max_cycles=s.t.cpu.icount + 400_000_000)
    got = nums(' '.join(after(s, show_)))
    # one whole step (30 s and 24.2 s), then a part of the next one that
    # ENTER cuts short (and its 24.2 s)
    if not (got and 78.4 - 0.01 <= got[0] - 60300 <= 78.4 + 12):
        return s, ['STEP 30: the clock moved %r s, wanted 78.4 to 90.4 s'
                   % ([round(g - 60300, 3) for g in got],)]
    return s, []


def t_logbook_drive(show):
    """A drive error while LOGBOOK looks for the log, to add to it or start
    it, is shown, and the log on the drive is left as it was."""
    old = '<CALL:4>W1AW <EOR>\n'
    opens = []

    def fail(mode, name):
        if name == 'LOGADI':
            opens.append(mode)
            if opens == [0x40, 0x40]:   # WORKED has read the log; the second look fails
                return 5
        return 0
    s = run('INCLUDE 100.LOGBOOK\nQSO\nK1ABC\n1830\nFN42\n\n\n\n', {'100.LOGADI': old}, fail=fail)
    problems = []
    if drive('100.LOGADI') != old:
        problems.append('100.LOGADI now holds %r' % drive('100.LOGADI'))
    if not any('I/O error 5' in l for l in lines(s)):
        problems.append('no "I/O error 5" shown')
    if opens[:2] != [0x40, 0x40]:
        problems.append('the log was opened as %r' % opens)
    return s, problems


def t_logbook_more(show):
    """SAVE after LOGBOOK is still Forth74's own; a Note cancelled with
    BREAK leaves capitals on for the next contact; the grid count holds
    as many grids as the free memory does, and shows + when it is full."""
    problems = []
    s = run('INCLUDE 100.LOGBOOK\nSAVE 100.WORK\nDEPTH . FDEPTH .\n')
    if not (drive('100.WORK') or '').startswith('F74') or drive('100.LOGADI') is not None:
        problems.append('SAVE 100.WORK after LOGBOOK: %r, 100.LOGADI %r'
                        % ((drive('100.WORK') or '')[:8], drive('100.LOGADI')))
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks after SAVE: %r' % after(s, 'DEPTH . FDEPTH .'))
    s = run('INCLUDE 100.LOGBOOK\nLOG\nQW1AW\n0001\nFN31\n\n\n{BREAK}Qk1abc\n0002\nfn42\n\n\nTest\nX')
    a = drive('100.LOGADI') or ''
    for want in ('<CALL:5>K1ABC', '<GRIDSQUARE:4>FN42', '<COMMENT:4>Test'):
        if want not in a:
            problems.append('after a cancelled Note the log lacks %s' % want)
    grids = ['%s%s%02d' % (f, g, n) for f in 'AB' for g in 'ABCDEFGHIJ' for n in range(100)][:301]
    log = ''.join('<CALL:4>W1AW <GRIDSQUARE:4>%s <EOR>\n' % g for g in grids)
    s2 = run('INCLUDE 100.LOGBOOK\nLOG\nN XUNUSED 1264 - ALLOT\nLOG\nN X',
             {'100.LOGADI': log}, cycles=30_000_000_000)
    got = [l for l in lines(s2) if 'contacts' in l]
    if got != ['301 contacts 301 grids', '301 contacts 300+ grids']:
        problems.append('301 grids counted as %r' % got)
    return s2, problems


def t_logbook_utc(show):
    """With RTC, LOGBOOK takes each contact's date and time from the clock in
    UTC (here across a year's end, from a clock on Eastern time); a typed time
    brings the date's question; S asks no date while the clock answers; BASE
    is left as it was.  With VERIFY, B backs the log up and reads it back."""
    keys = ('INCLUDE 100.RTC\nINCLUDE 100.VERIFY\nINCLUDE 100.LOGBOOK\n'
            '0 0 22 31 12 2026 SET-TIME  -300 TO ZONE  HEX\n'
            'LOG\nS2M\nFM\nAO-91\nN8HM\nFM18\n'
            'QW1AW\n\nFN31\n\n\n\n'
            'QK1ABC\n2359\n20261231\nFN42\n\n\n\n'
            'B\n N X'
            'BASE @ DECIMAL . 0 TO ZONE\n')
    s = run(keys, cycles=30_000_000_000)
    problems = []
    a = drive('100.LOGADI') or ''
    recs = a.split('<EOR>')
    want = [('<QSO_DATE:8>20270101', '<TIME_ON:4>0300', '<CALL:4>W1AW'),
            ('<QSO_DATE:8>20261231', '<TIME_ON:4>2359', '<CALL:5>K1ABC')]
    for i, fields in enumerate(want):
        for f in fields:
            if len(recs) <= i or f not in recs[i]:
                problems.append('contact %d lacks %s' % (i + 1, f))
    flat = lines(s)
    if any(l.startswith('Date') for l in flat[:flat.index('Time0300? _') if 'Time0300? _' in flat else 0]):
        problems.append('S asked the date while the clock answered')
    if 'Date20270101? _' not in flat:
        problems.append('no Date question after a typed time: %r' % [l for l in flat if 'Date' in l])
    if drive('100.LOGBAK') != a:
        problems.append('100.LOGBAK holds %r' % (drive('100.LOGBAK') or '')[:60])
    if not any(l.startswith('Copied and checked: ') for l in flat):
        problems.append('B showed %r' % [l for l in flat if 'opied' in l or 'Error' in l])
    if '2 contacts 2 grids' not in flat:
        problems.append('N counted %r' % [l for l in flat if 'contacts' in l])
    if after(s, 'BASE @ DECIMAL . 0 TO ZONE') != ['16']:
        problems.append('BASE after LOG: %r' % after(s, 'BASE @ DECIMAL . 0 TO ZONE'))
    # with ROTATE as well (and no RTC), B keeps three generations
    s2 = run('INCLUDE 100.VERIFY\nINCLUDE 100.ROTATE\nINCLUDE 100.LOGBOOK\nLOG\n'
             'QW1AW\n1830\nFN31\n\n\n\nB\n B\n QK1ABC\n1834\nFN42\n\n\n\nB\n X',
             cycles=8_000_000_000)
    got = [l for l in lines(s2) if l.startswith(('Copied', 'Up to'))]
    log = drive('100.LOGADI') or ''
    if got != ['Copied and checked: 3 records', 'Up to date: 3 records',
               'Copied and checked: 5 records'] or drive('100.LOGBAK1') != log \
            or not (drive('100.LOGBAK2') or '').endswith('<EOR>\n') or drive('100.LOGBAK3') is not None:
        problems.append('B with ROTATE: %r, generations %r' % (got, [
            (drive('100.LOGBAK%d' % i) or '')[:30] for i in (1, 2, 3)]))
    return s, problems


def t_sattime(show):
    """SATTIME sets SATTRACK's clock from the HEXTIr's clock or the
    BackPack's, takes a zone from the stack, keeps BASE, and uses no memory,
    however often it is included, even when no clock answers."""
    keys = """INCLUDE 100.SATTRACK
UNUSED . HEX INCLUDE 100.SATTIME
BASE @ DECIMAL . UNUSED .
NOW UTC 2026-12-14 12:00:00
NOW F- DAY F* FROUND F>S .
-300 INCLUDE 100.SATTIME
NOW UTC 2026-12-14 17:00:00
NOW F- DAY F* FROUND F>S .
INCLUDE 100.SATTIME
INCLUDE 100.SATTIME
UNUSED .
"""
    s = run(keys + 'DEPTH . FDEPTH .\n', {'100.SATS': SATS})
    problems = []
    free = nums(' '.join(after(s, 'UNUSED . HEX INCLUDE 100.SATTIME')))
    if after(s, 'UNUSED . HEX INCLUDE 100.SATTIME')[-1:] != ['%d 12:00:00' % free[0]]:
        problems.append('SATTIME showed %r' % after(s, 'UNUSED . HEX INCLUDE 100.SATTIME'))
    if after(s, 'BASE @ DECIMAL . UNUSED .') != ['16 %d' % free[0]]:
        problems.append('BASE and memory after SATTIME: %r' % after(s, 'BASE @ DECIMAL . UNUSED .'))
    if after(s, '-300 INCLUDE 100.SATTIME') != ['17:00:00']:
        problems.append('with a zone: %r' % after(s, '-300 INCLUDE 100.SATTIME'))
    if after(s, 'NOW F- DAY F* FROUND F>S .') != ['0']:
        problems.append('NOW differs from UTC by %r s' % after(s, 'NOW F- DAY F* FROUND F>S .'))
    if after(s, 'UNUSED .') != ['%d' % free[0]]:
        problems.append('free after including SATTIME 4 times: %r' % after(s, 'UNUSED .'))
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks: %r' % after(s, 'DEPTH . FDEPTH .'))
    bp = run('INCLUDE 100.SATTRACK\nINCLUDE 100.SATTIME\nDEPTH . FDEPTH .\n', {'100.SATS': SATS},
             setup=lambda d: (d.dialect.update({100: 'backpack'}), d.absent.add(230)))
    if after(bp, 'INCLUDE 100.SATTIME') != ['12:00:00'] or after(bp, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('from the BackPack: %r %r' % (after(bp, 'INCLUDE 100.SATTIME'),
                                                      after(bp, 'DEPTH . FDEPTH .')))
    none = run('INCLUDE 100.SATTRACK\nUNUSED . HEX INCLUDE 100.SATTIME\nBASE @ DECIMAL . UNUSED .\n',
               {'100.SATS': SATS}, setup=lambda d: d.absent.add(230))
    got = after(none, 'UNUSED . HEX INCLUDE 100.SATTIME')
    # BASE stays HEX when no clock answers (the review of 2.3.2 found it 10)
    if len(got) != 1 or 'error' not in got[0] or \
            after(none, 'BASE @ DECIMAL . UNUSED .') != ['16 ' + got[0].split()[0]]:
        problems.append('with no clock: %r, then BASE and free %r'
                        % (got, after(none, 'BASE @ DECIMAL . UNUSED .')))
    return s, problems


def t_agenda(show):
    """AGENDA: dates and times checked (29 Feb 2025 and 24:60 refused); the
    agenda shown in order, a day's appointments with no time first, a new
    year by itself; D deletes, and the file is written again in order and
    read back; with RTC, N starts from the clock's time; P deletes all before
    a date; BASE is left as it was."""
    old = '20270105 0900 Gym\n'
    keys = ('INCLUDE 100.AGENDA\nHEX AGENDA\n'
            'A20261214\n1530\nDentist\n '
            'A\n-\nHoliday\n '
            'A20250229\n '
            'A20261215\n2460\n '
            'L20261214\n d   X'
            'BASE @ DECIMAL .\n')
    s = run(keys, {'100.APPTS': old})
    problems = []
    a = drive('100.APPTS')
    if a != '20261214      Holiday\n20270105 0900 Gym\n':
        problems.append('after the deletion the agenda holds %r' % a)
    flat = lines(s)
    for want in ('Mo 14 Dec 15:30 Dentist', 'Bad date', 'Bad time', 'Mo 14 Dec       Holiday',
                 '2027:', 'Tu  5 Jan 09:00 Gym', '1 deleted'):
        if want not in flat:
            problems.append('never shown: %r' % want)
    shown = [l for l in flat if l[:3] in ('Mo ', 'Tu ') or l == '2027:']
    if shown[-4:] != ['Mo 14 Dec       Holiday', 'Mo 14 Dec 15:30 Dentist', '2027:', 'Tu  5 Jan 09:00 Gym']:
        problems.append('L showed %r' % shown[-4:])
    if after(s, 'BASE @ DECIMAL .') != ['16']:
        problems.append('BASE after AGENDA: %r' % after(s, 'BASE @ DECIMAL .'))
    # with the clock (the model's stands at 2026-12-14 12:00:00)
    recs = ('20270105 0900 Gym\n20261214 0900 Early\n20261214      Holiday\n'
            '20261214 1530 Dentist\n20261130 1000 Past\n')
    keys = ('INCLUDE 100.RTC\nINCLUDE 100.AGENDA\nAGENDA\n'
            'N   x'
            'P20261215\nY X')
    s2 = run(keys, {'100.APPTS': recs})
    flat2 = lines(s2)
    got = [l for l in flat2 if l[:3] in ('Mo ', 'Tu ', 'Mo1') or l == '2027:']
    if got[:4] != ['Mo 14 Dec       Holiday', 'Mo 14 Dec 15:30 Dentist', '2027:', 'Tu  5 Jan 09:00 Gym']:
        problems.append('N showed %r' % got[:4])
    if '4 to delete; Y?' not in flat2 or 'Done' not in flat2:
        problems.append('P asked %r' % [l for l in flat2 if 'delete' in l])
    a = drive('100.APPTS')
    if a != '20270105 0900 Gym\n':
        problems.append('after P the agenda holds %r' % a)
    # with no file, and after the last appointment is purged, N shows
    # Nothing (the review of 2.3.2: neither came back, sorting no entries)
    s3 = run('INCLUDE 100.AGENDA\nAGENDA\nN A20261214\n1530\nDentist\n P20270101\nY N X'
             '.( back)\n', cycles=1_000_000_000)
    flat3 = lines(s3)
    if flat3.count('Nothing') != 2 or '1 to delete; Y?' not in flat3 or 'back' not in flat3 \
            or drive('100.APPTS') != '':
        problems.append('an empty agenda: %r, file %r' % ([l for l in flat3 if 'Nothing' in l
                                                            or 'delete' in l][:4], drive('100.APPTS')))
    # with VERIFY and ROTATE, B keeps generations of backups
    s4 = run('INCLUDE 100.VERIFY\nINCLUDE 100.ROTATE\nINCLUDE 100.AGENDA\nAGENDA\n'
             'A20261214\n1530\nDentist\n B\n B\n A\n\nGym\n B\n X', cycles=4_000_000_000)
    flat4 = lines(s4)
    got = [l for l in flat4 if l.startswith(('Copied', 'Up to'))]
    if got != ['Copied and checked: 1 records', 'Up to date: 1 records', 'Copied and checked: 2 records'] \
            or drive('100.APPTBK1') != drive('100.APPTS') \
            or drive('100.APPTBK2') != '20261214 1530 Dentist\n':
        problems.append('B: %r, generations %r %r' % (got, drive('100.APPTBK1'), drive('100.APPTBK2')))
    return s, problems


def satqso_model(seed, choose, best=0):
    """SATQSO's game in Python: the screens it shows and the keys that
    answer them, choose(pass, new?, time left, length shown) saying whether
    to work a station: what a player sees, the length to 10 seconds."""
    state = [seed & 0xFFFF]

    def rand(n):
        state[0] = (state[0] * 31421 + 6927) & 0xFFFF
        return (state[0] * n) >> 16

    sats = ['AO-7', 'AO-27', 'AO-91', 'IO-117', 'RS-44', 'SO-50']
    pres = ['W', 'K', 'N', 'AA', 'KB', 'KD', 'KE', 'VE']
    hot = 'FN31FN42FN20FM18EM12EM73EN52DM79CM87CN87EL96FM29'
    ms = lambda x: '%d:%02d' % (x // 60, x % 60)
    screens, keys, worked, nq = [], '', set(), 0
    for p in range(6):
        sat = sats[rand(6)]
        los = rand(480) + 360
        screens.append('Pass %d: %s for %s' % (p + 1, sat, ms(los)))
        keys += ' '
        t = busy = pq = pg = 0
        while True:
            t += rand(20) + 5
            call = pres[rand(8)] + chr(48 + rand(10))
            call += ''.join(chr(65 + rand(26)) for _ in range(rand(2) + 2))
            if rand(2):
                grid = hot[rand(12) * 4:][:4]
            else:
                grid = chr(67 + rand(4)) + chr(76 + rand(3)) + chr(48 + rand(10)) + chr(48 + rand(10))
            m = rand(3)
            dur = rand(21) + m * 20 + 40
            if t >= los:
                break
            if t < busy:
                continue
            new = grid not in worked
            est = (dur + 5) // 10 * 10
            screens.append(('%s %-7s%s %s %ds%s' % (ms(los - t), call, grid, ['FM ', 'SSB', 'CW '][m],
                                                     est, ' new' if new else '')).rstrip())
            if choose(p, new, los - t, est):
                keys += 'W'
                busy = t + dur
                if busy > los:
                    busy = los
                    screens.append('LOS - %s lost' % call)
                else:
                    nq += 1
                    pq += 1
                    if new:
                        worked.add(grid)
                        pg += 1
                    screens.append('Logged %s %s%s' % (call, grid, ' new grid' if new else ''))
                keys += ' '
            else:
                keys += ' '
        screens.append('LOS: %d QSOs, %d new grids' % (pq, pg))
        keys += ' '
    screens.append('Score %d grids %d QSOs best %d' % (len(worked), nq, max(best, len(worked))))
    keys += ' '
    return screens, keys, len(worked), nq


def t_satqso(show):
    """SATQSO against a model of it in Python, two games of the same seed:
    working every station (29 grids, contacts lost at LOS), then only the
    new grids whose length, as shown, fits the time left (37), as the
    libraries guide says; the best score kept; BASE kept; BREAK leaves.
    The strategies use only what the display shows (the review of 2.3.2
    noted that the second had used the exact length of each contact)."""
    s1, k1, ng1, nq1 = satqso_model(1234, lambda p, new, left, est: True)
    s2, k2, ng2, nq2 = satqso_model(1234, lambda p, new, left, est: new and est <= left, ng1)
    screens = s1 + s2
    s = run('INCLUDE 100.SATQSO\nHEX 4D2 PLAY\n' + k1 + '4D2 PLAY\n' + k2 + 'BASE @ DECIMAL .\n'
            '7 PLAY\n {BREAK}DEPTH .\n', cycles=60_000_000_000)
    problems = []
    got = [l.rstrip() for l in lines(s) if not l.startswith('> ') and 'loaded' not in l
           and not l.startswith('Forth74')]
    if (ng1, ng2) != (29, 37):
        problems.append('the model scores %d and %d grids, not 29 and 37' % (ng1, ng2))
    i = got.index(screens[0]) if screens[0] in got else 0
    if got[i:i + len(screens)] != screens:
        for k, (a, b) in enumerate(zip(got[i:], screens)):
            if a != b:
                problems.append('screen %d: %r, wanted %r' % (k, a, b))
                break
        else:
            problems.append('%d screens, wanted %d' % (len(got) - i, len(screens)))
    if not any('LOS - ' in x for x in s1) or not any(' new grid' in x for x in s2):
        problems.append('the game played lost no contact or found no new grid')
    if after(s, 'BASE @ DECIMAL .') != ['16']:
        problems.append('BASE after PLAY: %r' % after(s, 'BASE @ DECIMAL .'))
    if after(s, ' {BREAK}DEPTH .')[-1:] != ['0'] and not lines(s)[-1].endswith('0'):
        problems.append('after BREAK: %r' % lines(s)[-3:])
    return s, problems


ADIF_TEST = ('Made by hand <ADIF_VER:5>3.1.4 <EOH>\n'
             '<CALL:4>W1AW <QSO_DATE:8>20261213 <TIME_ON:4>1830 <BAND:2>2M <MODE:2>FM <EOR>\n'
             '<CALL:5>K1ABC <QSO_DATE:8>20261213 <TIME_ON:4>1834 <BAND:2>2M <EOR>\n'
             '<mode:2>fm <band:2>2m <time_on:6>183059 <qso_date:8>20261213\n'
             '<call:4>w1aw <COMMENT:5>again <EOR>\n'
             '<CALL:4>N8HM <QSO_DATE:8:D>20261214 <TIME_ON:4>0100 <BAND:4>70CM <MODE:3>SSB\n'
             '<PROP_MODE:3>sat <EOR>\n'
             '<CALL:5>VE3XX <QSO_DATE:8>20261214 <TIME_ON:4>0200 <FREQ:7>145.950 <MODE:2>FM <EOR>\n'
             '<QSO_DATE:8>20261214 <TIME_ON:4>0300 <BAND:2>2M <MODE:2>FM <EOR>\n')


def t_adifchk(show):
    """ADIFCHK: a contact without a mode, a repeat (in other case, its fields
    in another order, the time with seconds), one through a satellite with
    no satellite's name, one with a frequency for a band, one with no call;
    a log LOGBOOK wrote passes; with room for few sums, a + after the count;
    BASE is kept."""
    keys = ('INCLUDE 100.ADIFCHK\nHEX CHECK 100.LOGADI\n     BASE @ DECIMAL .\n'
            'CHECK 100.GOOD\n UNUSED 84 - ALLOT CHECK 100.LOGADI\n      DEPTH . FDEPTH .\n')
    good = ('Forth74 LOGBOOK <ADIF_VER:5>3.1.4 <PROGRAMID:7>FORTH74 <EOH>\n'
            '<QSO_DATE:8>20261213 <TIME_ON:4>1830 <CALL:4>W1AW <BAND:2>2M <MODE:2>FM <RST_SENT:2>59\n'
            '<GRIDSQUARE:4>FN31 <SAT_NAME:5>AO-91 <PROP_MODE:3>SAT <EOR>\n')
    s = run(keys, {'100.LOGADI': ADIF_TEST, '100.GOOD': good})
    shown = [l for l in lines(s) if not l.startswith('> ') and 'loaded' not in l
             and (': ' in l or 'contacts' in l)]
    want = ['2 K1ABC: no MODE', '3 W1AW: as 1', '4 N8HM: no SAT_NAME', '6 ?: no CALL',
            '6 contacts, 3 short, 1 twice', '1 contacts, 0 short, 0 twice',
            '2 K1ABC: no MODE', '3 W1AW: as 1', '4 N8HM: no SAT_NAME', '6 ?: no CALL',
            '6 contacts, 3 short, 1 twice+']
    problems = []
    if shown != want:
        problems.append('shown %r' % shown)
    if after(s, 'BASE @ DECIMAL .') != ['16']:
        problems.append('BASE after CHECK: %r' % after(s, 'BASE @ DECIMAL .'))
    if lines(s)[-1] != '0 0':
        problems.append('stacks: %r' % lines(s)[-1])
    return s, problems


def t_logbook_gridset(show):
    """LOGBOOK and GRIDSET share a drive: what LOGBOOK logs, GRIDSET
    tallies after COLD, and the two agree."""
    keys = ('INCLUDE 100.LOGBOOK\nLOG\nS20261213\n2M\nFM\nAO-91\nN8HM\nFM18\n'
            'QW1AW\n1830\nFN31\n\n\nFirst pass\nQK1ABC\n1834\nFN42\n\n\n\n'
            'QW1AW\n 1842\n\n\n\n\nN X'
            'COLD\n0 DWELL !\nINCLUDE 100.BITSET\nINCLUDE 100.GRIDSET\nTALLY 100.LOGADI\n'
            'S" FN42" WORKED? . S" FN31" WORKED? . S" FM18" WORKED? . DEPTH .\n')
    s = run(keys, cycles=30_000_000_000)
    problems = []
    if '3 contacts 2 grids' not in lines(s):
        problems.append('LOGBOOK counted %r' % [l for l in lines(s) if 'contacts' in l])
    if after(s, 'TALLY 100.LOGADI') != ['2 grids']:
        problems.append('GRIDSET counted %r' % after(s, 'TALLY 100.LOGADI'))
    if after(s, 'S" FN42" WORKED? . S" FN31" WORKED? . S" FM18" WORKED? . DEPTH .') != ['-1 -1 0 0']:
        problems.append('WORKED? %r' % after(s, 'S" FN42" WORKED? . S" FN31" WORKED? . '
                                               'S" FM18" WORKED? . DEPTH .'))
    return s, problems


def t_cashcalc_save(show):
    """SAVE after CASHCALC is still Forth74's own (CASHCALC's is SAVE-FLOWS)."""
    s = run('INCLUDE 100.CASHFLOW\nINCLUDE 100.BUSINESS\nINCLUDE 100.CASHCALC\nSAVE 100.WORK\n')
    if not (drive('100.WORK') or '').startswith('F74') or drive('100.FLOWS') is not None:
        return s, ['SAVE 100.WORK after CASHCALC: %r, 100.FLOWS %r'
                   % ((drive('100.WORK') or '')[:8], drive('100.FLOWS'))]
    return s, []


def t_ledger_cats(show):
    """A thirteenth category is refused, not added into the twelfth."""
    recs = ''.join('2026-12-13,%d.00,ITEM%02d,ok\n' % (i, i) for i in range(1, 14))
    s = run('INCLUDE 100.BUSINESS\nINCLUDE 100.LEDGER\nBOOK\nC' + ' ' * 13 + 'Q',
            {'100.BOOKS': recs})
    flat = ''.join(lines(s))
    problems = []
    if 'More than 12 categories' not in flat:
        problems.append('no "More than 12 categories"')
    if 'ITEM12 25.00' in flat or 'ITEM13' in flat:
        problems.append('the thirteenth category was counted')
    if drive('100.BOOKS') != recs:
        problems.append('100.BOOKS changed')
    return s, problems


def t_tvm_input(show):
    """A number TVM cannot read is refused and solves nothing."""
    s = run('INCLUDE 100.FINANCE\nINCLUDE 100.BUSINESS\nINCLUDE 100.TVMCALC\n'
            'TVM\n12N0I1200V0F-50M-.M QPMT F.\n')
    problems = []
    if not any('Bad number' in l for l in lines(s)):
        problems.append('no "Bad number" for -.')
    if after(s, 'PMT F.') != ['-50.']:
        problems.append('PMT after the bad entry: %r, wanted -50.' % after(s, 'PMT F.'))
    return s, problems


def t_omm2sat_ids(show):
    """A TLE's catalogue number 07530 is the satellite 7530 to --select and
    in the frequency file; an empty downlink before an uplink stays 0."""
    d = tempfile.mkdtemp()
    tle = os.path.join(d, 'a.tle')
    with open(tle, 'w') as f:
        f.write('OSCAR 7 (AO-7)\n'
                '1 07530U 74089B   26347.27767588 -.00000050  00000-0 -21015-4 0  9993\n'
                '2 07530 101.9850   2.3536 0012375 148.8481 222.6392 12.53701004382966\n')
    fq = os.path.join(d, 'f.csv')
    tool = os.path.join(ROOT, 'tools', 'omm2sat.py')

    def convert(freqs, *more):
        with open(fq, 'w') as f:
            f.write(freqs)
        r = subprocess.run([sys.executable, tool, tle, '--short', '--freq', fq] + list(more),
                           capture_output=True, text=True)
        return r.stdout.strip().split(',')
    a = convert('7530,145.95,432.15\n', '--select', '7530')
    b = convert('7530,145.95,432.15\n')
    c = convert('AO-7,,432.15\n')
    shutil.rmtree(d)
    problems = []
    if a[0] != 'AO-7':
        problems.append('--select 7530: %r' % a)
    if b[-2:] != ['145.95', '432.15']:
        problems.append('frequencies for 7530: %r' % b[-2:])
    if c[-2:] != ['0', '432.15']:
        problems.append('an empty downlink: %r' % c[-2:])

    class Quiet:
        pass
    q = Quiet()
    q.t = Quiet()
    q.t.transcript = []
    return q, problems


def t_omm2sat_amsat(show):
    """The forms of AMSAT's bulletin at orbdata.amsat.org: XML with every
    satellite a segment of one OMM, the same with an OMM for each (as for
    SatPC32), KVN with comments and units, and --amsat fetching the JSON
    (here from a stand-in for the site); AMSAT's AO-07 is AO-7 to --select
    and to the frequency file."""
    import contextlib
    import io
    sats = [('AO-07', 'OSCAR 7', '7530', '2026-12-13T06:39:51.196032', '12.53701004',
             '0.00123747', '101.985', '2.3536', '148.8481', '222.6392', '38296', '-5e-07'),
            ('ISS', 'ISS (ZARYA)', '25544', '2008-09-20T12:25:40.104192', '15.72125391',
             '0.0006703', '51.6416', '247.4627', '130.5360', '325.0288', '56353', '-0.00002182')]
    keys = ['AMSAT_NAME', 'OBJECT_NAME', 'NORAD_CAT_ID', 'EPOCH', 'MEAN_MOTION', 'ECCENTRICITY',
            'INCLINATION', 'RA_OF_ASC_NODE', 'ARG_OF_PERICENTER', 'MEAN_ANOMALY',
            'REV_AT_EPOCH', 'MEAN_MOTION_DOT']

    def segment(s):
        return ('<segment><metadata>%s</metadata><data><meanElements>%s</meanElements>'
                '<tleParameters>%s</tleParameters></data></segment>'
                % (''.join('<%s>%s</%s>' % (k, v, k) for k, v in zip(keys[:2], s[:2])),
                   ''.join('<%s>%s</%s>' % (k, v, k) for k, v in zip(keys[3:10], s[3:10])),
                   ''.join('<%s>%s</%s>' % (k, v, k) for k, v in zip(keys[2:3] + keys[10:],
                                                                     s[2:3] + s[10:]))))
    one = ('<omm id = "CCSDS_OMM_VERS" version="2.0"><body><header>'
           '<ORIGINATOR>AMSAT</ORIGINATOR></header>%s</body></omm>'
           % ''.join(segment(s) for s in sats))
    each = ('<?xml version="1.0" encoding="UTF-8"?>\n<ndm>%s</ndm>'
            % ''.join('<omm id="CCSDS_OMM_VERS" version="2.0"><header><ORIGINATOR>AMSAT'
                      '</ORIGINATOR></header><body>%s</body></omm>' % segment(s) for s in sats))
    kvn = ''.join('CCSDS_OMM_VERS = 2.0\nCOMMENT GENERATED BY A TEST\nCREATION_DATE = \n\n'
                  + ''.join('%-20s = %s%s\n' % (k, v, ' [rev/day]' if k == 'MEAN_MOTION' else '')
                            for k, v in zip(keys, s)) + '\n' for s in sats)
    js = json.dumps([dict(zip(keys, s)) for s in sats])
    d = tempfile.mkdtemp()
    fq = os.path.join(d, 'f.csv')
    with open(fq, 'w') as f:
        f.write('AO-7,145.95,432.15\n25544,145.8,145.99\n')
    tool = os.path.join(ROOT, 'tools', 'omm2sat.py')
    want = ('AO-07,2026-12-13T06:39:51.196,12.53701004,.00123747,101.985,2.3536,148.8481,'
            '222.6392,38296,-5E-7,145.95,432.15\n'
            'ISS,2008-09-20T12:25:40.104,15.72125391,.0006703,51.6416,247.4627,130.536,'
            '325.0288,56353,-2.182E-5,145.8,145.99\n')
    problems = []
    for name, text in [('XML, one OMM', one), ('XML, an OMM each', each), ('KVN', kvn)]:
        path = os.path.join(d, 'in')
        with open(path, 'w') as f:
            f.write(text)
        got = subprocess.run([sys.executable, tool, path, '--freq', fq],
                             capture_output=True, text=True).stdout
        if got != want:
            problems.append('from %s:\n%s' % (name, got))
        if name == 'XML, one OMM':
            got = subprocess.run([sys.executable, tool, path, '--select', 'AO-7'],
                                 capture_output=True, text=True).stdout
            if got.split(',')[0] != 'AO-07' or got.count('\n') != 1:
                problems.append('--select AO-7: %r' % got)
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import omm2sat
    asked = []

    def urlopen(req, timeout=None):
        asked.append(req.full_url)
        return io.BytesIO(js.encode())
    real, omm2sat.urllib.request.urlopen = omm2sat.urllib.request.urlopen, urlopen
    out = os.path.join(d, 'SATS')
    try:
        with contextlib.redirect_stderr(io.StringIO()):
            omm2sat.main(['--amsat', '--freq', fq, '-o', out])
            omm2sat.main(['https://example.org/gp.json', '--select', '25544', '-o', out + '2'])
    finally:
        omm2sat.urllib.request.urlopen = real
    got, got2 = open(out).read(), open(out + '2').read()
    shutil.rmtree(d)
    if asked != ['https://orbdata.amsat.org/gpdata/current/daily-bulletin.json',
                 'https://example.org/gp.json']:
        problems.append('fetched %r' % asked)
    if got != want:
        problems.append('with --amsat:\n%s' % got)
    if got2 != want.splitlines(True)[1].replace(',145.8,145.99', ''):
        problems.append('from an address:\n%s' % got2)

    class Quiet:
        pass
    q = Quiet()
    q.t = Quiet()
    q.t.transcript = []
    return q, problems


# ------------------------------------------------------- the LCD programs
def cgram(s):
    """The display's character memory: eight bytes for each of 0 to 7."""
    return bytes(s.t.m.lcd.cgram) if hasattr(s.t, 'm') else bytes(s.t.cgram)


def picture(cols):
    """Characters 0 to 6 as CANVAS makes them, from the rows lit in each of
    the 35 columns: bit 4 the left of a character, row 7 left clear."""
    out = bytearray(56)
    for c, rows in enumerate(cols):
        for r in rows:
            out[c // 5 * 8 + r] |= 16 >> c % 5
    return bytes(out)


def t_graph(show):
    """GRAPH draws y = x over 0 to 34 as CANVAS joins it, steps along it,
    draws a field of a file with a value missing, and gives a formula it
    cannot read back as an error with the dictionary and STATE as before."""
    keys = ('INCLUDE 100.FORMULA\nINCLUDE 100.LCD\nINCLUDE 100.CANVAS\nINCLUDE 100.GRAPH\n'
            'HERE GRAPH\nF\nX\nR0\n34\nG{RIGHT}{RIGHT}xD\n\n2\n{RIGHT}{RIGHT}{RIGHT}x'
            'F\nSIN(X\nGxF\nX\nGxQ\nHERE - . STATE ? DEPTH . FDEPTH .\n')
    s = run(keys, {'100.DATA': 'a,3\nb,x\nc,9\n'}, cycles=20_000_000_000)
    shown = lines(s)
    problems = ['missing %r' % w for w in
                ['??????? y 0. to 34.', '??????? x=0. y=0.', '??????? x=1. y=1.',
                 'File 100.DATA field 1', '??????? y 3. to 9.', '??????? #1 y=3.',
                 '??????? #2 none', '??????? #3 y=9.', 'Error -2'] if w not in shown]
    if after(s, 'HERE - . STATE ? DEPTH . FDEPTH .') != ['0 0 0 0']:
        problems.append('after GRAPH: %r' % after(s, 'HERE - . STATE ? DEPTH . FDEPTH .'))
    rows = [6 - round(3 * i / 17) for i in range(35)]
    cols = [{rows[0]}] + [set(range(min(rows[i - 1], rows[i]), max(rows[i - 1], rows[i]) + 1))
                          for i in range(1, 35)]
    if cgram(s)[:56] != picture(cols):
        problems.append('the picture of y = x: %s' % cgram(s)[:56].hex())
    return s, problems


def t_glyph(show):
    """GLYPH edits a character, saves it twice (the second appended), puts
    it into character 3 and pages through the TI-74's characters."""
    keys = ('INCLUDE 100.LCD\nINCLUDE 100.GLYPH\nGLYPH\nE {RIGHT}{RIGHT} {DOWN} I\n'
            'Sx\nARROW\nxSx\nTWO\nxU3\nxT{RIGHT}{LEFT}{RIGHT}\nQ\n')
    s = run(keys)
    rows = [11, 27, 31, 31, 31, 31, 31, 0]
    line = 'CREATE %%s %s' % ' '.join('%d C,' % r for r in rows)
    problems = []
    if drive('100.GLYPHS') != (line % 'ARROW') + '\n' + (line % 'TWO') + '\n':
        problems.append('100.GLYPHS holds %r' % drive('100.GLYPHS'))
    if cgram(s)[24:32] != bytes(rows):
        problems.append('character 3 is %s' % cgram(s)[24:32].hex())
    table = ''.join('%3d%s ' % (c, chr(c)) for c in range(38, 44))
    for w in ['? r1 ?.?.. 20 0 0 0 0 0 0', 'Character 3: ?', table.rstrip()]:
        if w not in lines(s) and w not in ''.join(lines(s)):
            problems.append('missing %r' % w)
    return s, problems


METEOR_AUTO = (': AHEAD ( -- key )  SKY SAT + 1+ C@ ?DUP\n'
               '  IF 1 = IF 233 ELSE 232 THEN ELSE 0 THEN ;\n'
               ': AUTO ( n -- crashes )  0 SWAP 0 DO AHEAD TICK - LOOP ;\n')


def t_meteor(show):
    """Steering away from each meteor as it comes never crashes, so every
    shower can be got through; not steering at all soon does; the picture
    characters are the seven METEOR draws."""
    keys = ('INCLUDE 100.LCD\nINCLUDE 100.RANDOM\nINCLUDE 100.METEOR\n' + METEOR_AUTO +
            '1234 SEED ! SHOWN NEW 400 AUTO . SCORE .\n99 SEED ! NEW 400 AUTO . SCORE .\n'
            '1234 SEED ! PLAY KEY DROP PAGE SCORE . BEST ? DEPTH .\nN')
    s = run(keys, cycles=12_000_000_000)
    problems = []
    for cmd, want in (('1234 SEED ! SHOWN NEW 400 AUTO . SCORE .', ['0 130']),
                      ('99 SEED ! NEW 400 AUTO . SCORE .', ['0 136'])):
        if after(s, cmd) != want:
            problems.append('%s: %r' % (cmd, after(s, cmd)))
    if 'Score 1 best 1 again? Y/N' not in lines(s):
        problems.append('no "Score 1 best 1 again? Y/N"')
    if after(s, '1234 SEED ! PLAY KEY DROP PAGE SCORE . BEST ? DEPTH .')[-1:] != ['1 1 0']:
        problems.append('after PLAY: %r' % after(s, '1234 SEED ! PLAY KEY DROP PAGE SCORE . BEST ? DEPTH .'))
    high, low = [14, 31, 14, 0], [0, 0, 0, 0]
    sat = [21, 31, 21, 0]
    shapes = bytes(high + low + low + high + sat + low + low + sat + sat + high + high + sat
                   + [21, 10, 21, 10, 21, 10, 21, 0])
    if cgram(s)[:56] != shapes:
        problems.append('characters 0-6: %s' % cgram(s)[:56].hex())
    return s, problems



POKER_HANDS = [('0 9 10 11 12', 9), ('4 5 6 7 8', 8), ('0 1 2 3 4', 8), ('0 13 26 39 5', 7),
               ('0 13 5 18 31', 6), ('0 2 4 6 8', 5), ('0 14 28 3 43', 4), ('9 10 11 12 13', 4),
               ('12 0 1 2 3', 5), ('2 15 28 5 7', 3), ('2 15 5 18 7', 2), ('10 23 4 6 8', 1),
               ('13 0 4 6 8', 1), ('9 22 4 6 8', 0), ('1 15 30 44 7', 0)]


def t_poker(show):
    """POKER names every kind of hand (an ace high or low in a straight, a
    pair of tens too low to pay), pays by the bet (800 a coin for a royal
    flush with five), and plays: hold, draw, change the bet."""
    hands = ''.join('%s K.\n' % h for h, _ in POKER_HANDS)
    keys = ('INCLUDE 100.LCD\nINCLUDE 100.RANDOM\nINCLUDE 100.GAMES\nINCLUDE 100.POKER\n'
            ': K. ( c1..c5 -- )  HAND! KIND . ;\n' + hands +
            '5 TO BET 9 PAYOUT . 6 PAYOUT . 1 TO BET 6 PAYOUT . 9 PAYOUT .\n'
            '1234 SEED ! (POKER)\n\n13\n\nB\n\n\nQPAGE CREDITS . BET . DEPTH .\n')
    s = run(keys)
    problems = []
    for h, want in POKER_HANDS:
        if after(s, '%s K.' % h) != [str(want)]:
            problems.append('%s is %r, wanted %d' % (h, after(s, '%s K.' % h), want))
    pays = '5 TO BET 9 PAYOUT . 6 PAYOUT . 1 TO BET 6 PAYOUT . 9 PAYOUT .'
    if after(s, pays) != ['4000 45 9 250']:
        problems.append('payouts %r' % after(s, pays))
    shown = [l.replace('\u2192', '~') for l in lines(s)]    # 126, an arrow under TI's ROMs
    for w in ['Credits 100 bet 1', ' K? 7? A? J? 3? Hold 1-5, ENTER',
              '~K? 7?~A? J? 3? Hold 1-5, ENTER', '~K? 8?~A? 9? 8? Nothing', 'Credits 99 bet 1',
              'Credits 99 bet 2', ' ?? 7? 9? K? 2? Hold 1-5, ENTER', 'Credits 97 bet 2']:
        if w not in shown:
            problems.append('missing %r' % w)
    if after(s, 'PAGE CREDITS . BET . DEPTH .') != ['97 2 0']:
        problems.append('at the end: %r' % after(s, 'PAGE CREDITS . BET . DEPTH .'))
    if cgram(s)[:8] != bytes([23, 21, 21, 21, 21, 21, 23, 0]):
        problems.append('character 0 is %s, not 10' % cgram(s)[:8].hex())
    return s, problems


YACHT_CASES = [('5 5 5 5 5', 11, 50), ('1 3 3 2 5', 11, 0), ('3 1 1 5 1', 0, 3), ('4 3 6 5 5', 0, 0),
               ('2 3 4 5 6', 1, 2), ('1 4 1 4 1', 3, 8), ('3 3 3 3 3', 2, 15), ('3 3 3 3 3', 4, 0),
               ('1 5 3 5 3', 4, 10), ('2 3 4 5 6', 5, 6), ('2 2 4 4 4', 6, 16), ('5 3 3 5 3', 6, 19),
               ('2 2 4 4 5', 6, 0), ('1 4 4 4 4', 6, 0), ('2 2 2 2 2', 6, 0), ('6 6 4 6 6', 7, 24),
               ('3 3 3 3 3', 7, 12), ('3 3 3 5 5', 7, 0), ('3 5 4 1 2', 8, 30), ('1 2 3 4 5', 9, 0),
               ('1 1 2 3 4', 8, 0), ('1 2 3 4 6', 8, 0), ('1 1 3 4 5', 8, 0), ('4 6 2 5 3', 9, 30),
               ('6 5 4 3 2', 8, 0), ('6 5 4 3 1', 9, 0), ('3 3 5 6 6', 10, 23), ('2 2 2 2 2', 10, 10)]
YACHT_NAMES = ('Ones', 'Twos', 'Threes', 'Fours', 'Fives', 'Sixes', 'Full house', 'Four of kind',
               'Straight 1-5', 'Straight 2-6', 'Choice', 'Yacht')


def t_yacht(show):
    """YACHT scores the 28 cases of the usual rules, and a whole game -
    scoring after the first roll, Choice first by going back from Ones -
    uses each category once and totals what it showed."""
    cases = '\n'.join(' '.join('%s %d P' % (d, c) for d, c, _ in YACHT_CASES[i:i + 4])
                      for i in range(0, len(YACHT_CASES), 4))
    keys = ('INCLUDE 100.LCD\nINCLUDE 100.RANDOM\nINCLUDE 100.YACHT\n'
            ': P ( d1..d5 category -- )  >R DICE! R> POINTS . ;\n'
            ': ALL ( -- n )  0 12 0 DO USED I + C@ 255 = - LOOP ;\n' + cases + '\n'
            '1234 SEED ! (YACHT)\n\nS{UP}{UP}\n' + '\nS\n' * 11 + 'N'
            'PAGE TOTAL . ALL . DEPTH .\n')
    s = run(keys)
    problems = []
    got = []
    for i in range(0, len(YACHT_CASES), 4):
        cmd = ' '.join('%s %d P' % (d, c) for d, c, _ in YACHT_CASES[i:i + 4])
        got += after(s, cmd)[0].split() if after(s, cmd) else ['?'] * 4
    want = [str(w) for _, _, w in YACHT_CASES]
    if got != want:
        problems.append('scores %r, wanted %r' % (got, want))
    # the points each round took: the last scoring line before the next round
    names = '|'.join(re.escape(n) for n in YACHT_NAMES)
    taken, last = [], None
    for l in lines(s):
        m = re.search(r'(%s) (\d+)$' % names, l)
        if m:
            last = (m.group(1), int(m.group(2)))
        elif (l.startswith('Round ') or l.startswith('Total ')) and last:
            taken.append(last)
            last = None
    if [n for n, _ in taken] != ['Choice'] + list(YACHT_NAMES[:10]) + ['Yacht']:
        problems.append('categories taken: %r' % [n for n, _ in taken])
    total = sum(p for _, p in taken)
    if 'Total %d best %d again? Y/N' % (total, total) not in lines(s):
        problems.append('no "Total %d best %d again? Y/N"' % (total, total))
    if after(s, 'PAGE TOTAL . ALL . DEPTH .') != ['%d 12 0' % total]:
        problems.append('at the end: %r' % after(s, 'PAGE TOTAL . ALL . DEPTH .'))
    faces = bytes([0, 0, 0, 4, 0, 0, 0, 0, 0, 1, 0, 0, 0, 16, 0, 0, 0, 1, 0, 4, 0, 16, 0, 0,
                   0, 17, 0, 0, 0, 17, 0, 0, 0, 17, 0, 4, 0, 17, 0, 0, 0, 17, 0, 17, 0, 17, 0, 0])
    if cgram(s)[:48] != faces:
        problems.append('characters 0-5: %s' % cgram(s)[:48].hex())
    return s, problems



BLACKJACK_COUNTS = [('0 12 2', 21), ('0 13 2', 12), ('0 13 8 3', 21), ('0 4 5 3', 12),
                    ('9 5 4 3', 21), ('12 11 2', 20), ('0 4 2', 16),
                    ('0 13 26 39 1 14 27 40 2 15 28 11', 21)]
BLACKJACK_RESULTS = [('12 8 2', '12 6 2', 3), ('12 6 2', '12 8 2', 1), ('12 7 2', '11 7 2', 2),
                     ('12 11 4 3', '12 6 2', 0), ('0 12 2', '12 8 2', 4), ('0 12 2', '0 11 2', 2),
                     ('12 8 2', '0 12 2', 1), ('12 8 2', '12 5 8 3', 3), ('0 4 4 3', '12 8 2', 4 - 1)]


def t_blackjack(show):
    """BLACKJACK counts an ace as 11 only when that fits, knows a dealt
    blackjack from three cards making 21, settles every outcome (3 to 2
    for a blackjack, the stake back for a tie), and plays: a blackjack
    dealt, a stand, and a double that loses."""
    counts = ''.join('%s P.\n' % c for c, _ in BLACKJACK_COUNTS)
    results = ''.join('%s ME CARDS! %s HOUSE CARDS! R.\n' % (m, h) for m, h, _ in BLACKJACK_RESULTS)
    keys = ('INCLUDE 100.LCD\nINCLUDE 100.RANDOM\nINCLUDE 100.GAMES\nINCLUDE 100.BLACKJACK\n'
            ': P. ( c1..cn n -- )  ME CARDS! ME POINTS . ;\n: R. ( -- )  RESULT . ;\n'
            + counts + results +
            '0 12 2 ME CARDS! ME BJ? . 0 4 4 3 ME CARDS! ME BJ? .\n'
            '10 TO STAKE 0 PAID . 1 PAID . 2 PAID . 3 PAID . 4 PAID .\n'
            '1234 SEED ! (BLACKJACK)\n\nh\ns\n\nBB\n\nd\nQPAGE CREDITS . BET . STAKE . DEPTH .\n')
    s = run(keys)
    problems = []
    for c, want in BLACKJACK_COUNTS:
        if after(s, '%s P.' % c) != [str(want)]:
            problems.append('%s counts %r, not %d' % (c, after(s, '%s P.' % c), want))
    for m, h, want in BLACKJACK_RESULTS:
        cmd = '%s ME CARDS! %s HOUSE CARDS! R.' % (m, h)
        if after(s, cmd) != [str(want)]:
            problems.append('%s against %s is %r, not %d' % (m, h, after(s, cmd), want))
    for cmd, want in (('0 12 2 ME CARDS! ME BJ? . 0 4 4 3 ME CARDS! ME BJ? .', '-1 0'),
                      ('10 TO STAKE 0 PAID . 1 PAID . 2 PAID . 3 PAID . 4 PAID .', '0 0 10 20 25'),
                      ('PAGE CREDITS . BET . STAKE . DEPTH .', '105 10 20 0')):
        if after(s, cmd) != [want]:
            problems.append('%s: %r' % (cmd, after(s, cmd)))
    for w in ['Credits 100 bet 10', '7?J? 17 you 21 Blackjack 15', 'Credits 115 bet 10',
              '7?? ??9? 19 H S D', '7?K? 17 you 19 win 10', 'Credits 125 bet 10',
              '5?? A?3? 14 H S D', '5?6? 11 you 17', '5?6??? 21 you 17 lose 20',
              'Credits 105 bet 10']:
        if w not in lines(s):
            problems.append('missing %r' % w)
    if cgram(s)[:16] != bytes([23, 21, 21, 21, 21, 21, 23, 0, 31, 21, 27, 21, 27, 21, 31, 0]):
        problems.append('characters 0 and 1: %s' % cgram(s)[:16].hex())
    return s, problems


SLOTS_PAYS = [('6 6 6', 100), ('5 5 5', 50), ('4 4 4', 30), ('0 0 0', 20), ('2 2 2', 15),
              ('3 3 3', 15), ('1 1 1', 10), ('0 0 3', 5), ('0 3 0', 2), ('3 0 0', 0), ('1 1 2', 0),
              ('6 6 5', 0), ('0 0 6', 5)]


def t_slots(show):
    """SLOTS pays each combination by its table, and over all 4096 ways
    its reels can stop pays back 3843, 859 of them winning (worked out
    the same way in Python); a spin with a jackpot pays it."""
    from itertools import product
    strip = [6, 0, 1, 2, 3, 4, 0, 1, 2, 3, 5, 0, 1, 2, 3, 4]
    pays = [20, 10, 15, 15, 30, 50, 100]

    def pay(a, b, c):
        if a == b == c:
            return pays[a]
        return (5 if b == 0 else 2) if a == 0 else 0
    rtp = sum(pay(strip[i], strip[j], strip[k]) for i, j, k in product(range(16), repeat=3))
    hits = sum(1 for i, j, k in product(range(16), repeat=3) if pay(strip[i], strip[j], strip[k]))
    keys = ('INCLUDE 100.LCD\nINCLUDE 100.RANDOM\nINCLUDE 100.SLOTS\n'
            + ''.join('%s PAY .\n' % c for c, _ in SLOTS_PAYS) +
            ': S@ ( i -- fruit )  STRIP + C@ ;\n'
            ': ROW ( f1 f2 -- n )  0 16 0 DO 2 PICK 2 PICK I S@ PAY + LOOP NIP NIP ;\n'
            ': RTP ( -- n )  0 16 0 DO 16 0 DO J S@ I S@ ROW + LOOP LOOP ;\nRTP .\n'
            ': HROW ( f1 f2 -- n )  0 16 0 DO 2 PICK 2 PICK I S@ PAY 0<> - LOOP NIP NIP ;\n'
            ': HITS ( -- n )  0 16 0 DO 16 0 DO J S@ I S@ HROW + LOOP LOOP ;\nHITS .\n'
            '209 SEED ! (SLOTS)\n\nB\n\nQPAGE CREDITS . BET . DEPTH .\n')
    s = run(keys)
    problems = []
    for c, want in SLOTS_PAYS:
        if after(s, '%s PAY .' % c) != [str(want)]:
            problems.append('%s pays %r, not %d' % (c, after(s, '%s PAY .' % c), want))
    if after(s, 'RTP .') != [str(rtp)]:
        problems.append('the 4096 stops pay %r, not %d' % (after(s, 'RTP .'), rtp))
    if after(s, 'HITS .') != [str(hits)]:
        problems.append('%r of the 4096 stops win, not %d' % (after(s, 'HITS .'), hits))
    for w in [' ? ? ? Credits 100 bet 1', ' ? ? ? +100 Credits 199 bet 1', ' ? ? ? Credits 199 bet 2']:
        if w not in lines(s):
            problems.append('missing %r' % w)
    fruit = bytes([2, 5, 9, 17, 27, 27, 0, 0, 0, 0, 14, 31, 31, 14, 0, 0, 6, 14, 31, 31, 31, 14, 0, 0,
                   4, 21, 10, 21, 10, 4, 0, 0, 4, 14, 14, 14, 31, 0, 4, 0, 0, 0, 31, 31, 31, 0, 0, 0,
                   31, 31, 3, 6, 12, 12, 12, 0])
    if cgram(s)[:56] != fruit:
        problems.append('characters 0-6: %s' % cgram(s)[:56].hex())
    end = after(s, 'PAGE CREDITS . BET . DEPTH .')
    if len(end) != 1 or end[0].split()[1:] != ['2', '0']:
        problems.append('at the end: %r' % end)
    return s, problems



def f_dot(x, sig=10):
    """x as F. shows it with sig significant digits."""
    t = '%.*g' % (sig, x)
    return t if '.' in t or 'e' in t else t + '.'


def orbital_screens(line):
    """What ORBITAL shows for a record of the element file, worked out
    here from the same elements by the same formulas."""
    f = line.split(',')
    name, ep, rev = f[0], f[1], f[8]
    n, e, i, raan, w, m, ndot = (float(f[k]) for k in (2, 3, 4, 5, 6, 7, 9))
    gm, re_, j2 = 398600.4418 * 86400 ** 2, 6378.137, 1.08263e-3
    a = (gm / (n * 2 * math.pi) ** 2) ** (1 / 3)
    rp, ra = a * (1 - e), a * (1 + e)

    def v(r):
        return math.sqrt(gm * (2 / r - 1 / a)) / 86400

    def foot(r):
        return 2 * re_ * math.acos(re_ / r)
    k = 1.5 * j2 * (re_ / (a * (1 - e * e))) ** 2 * n * 360
    c = math.cos(math.radians(i))
    node, peri = -k * c, k / 2 * (5 * c * c - 1)
    crit = lambda tol: abs(i - 63.43) < tol or abs(i - 116.57) < tol
    geo = abs(n - 1.0027) < 0.01
    if geo:
        kind = ('GEO' if i < 1 else 'GSO') if e < 0.01 else ('Tundra' if crit(2) else 'GSO')
    elif abs(n - 2.0055) < 0.05 and e > 0.5 and crit(2):
        kind = 'Molniya'
    elif e > 0.25:
        kind = 'HEO'
    else:
        kind = 'LEO' if ra - re_ < 2000 else 'MEO' if ra - re_ < 35000 else 'above GEO'
    shape = ('circular' if e < 0.001 else 'near-circular' if e < 0.01 else 'elliptical'
             if e < 0.25 else 'highly elliptical')
    tilt = ('critical' if crit(0.5) else 'equatorial' if i < 1 or i > 179 else 'polar'
            if abs(i - 90) < 2 else 'retrograde' if i > 90 else 'prograde')
    shift = ((360.98564736629 - node) / n) % 360
    fall = 4000 / 3 * a * ndot / n
    out = ['%s rev %s' % (name, rev), 'Epoch %s %s' % (ep[:10], ep[11:19]),
           'Type %s, %s' % (kind, shape), 'Inclination %s %s' % (f_dot(i), tilt),
           'Period %s min' % f_dot(1440 / n, 5), 'Mean motion %s rev/day' % f_dot(n),
           'Semi-major axis %d km' % round(a), 'Eccentricity %s' % f_dot(e),
           'Apogee %d km, %s km/s' % (round(ra - re_), f_dot(v(ra), 3)),
           'Perigee %d km, %s km/s' % (round(rp - re_), f_dot(v(rp), 3)),
           'Footprint %d to %d km' % (round(foot(rp)), round(foot(ra))),
           'Node moves %s deg/day' % f_dot(node, 4),
           'Sun-synchronous' if abs(node - 0.98564736) < 0.05 else 'Not sun-synchronous',
           'Perigee moves %s deg/day' % f_dot(peri, 4),
           'Next track %s deg %s' % ((f_dot(360 - shift, 3), 'east') if shift > 180
                                     else (f_dot(shift, 3), 'west')),
           'Sinks %d m a day' % round(fall) if fall >= 0.5 else 'No decay shown']
    if geo and e < 0.05:
        t = datetime.datetime.fromisoformat(ep[:19])
        d = (t - datetime.datetime(2000, 1, 1, 12)).total_seconds() / 86400
        lon = (raan + w + m - (280.46061837 + 360.98564736629 * d)) % 360
        lon = lon - 360 if lon > 180 else lon
        out.append('Over %s %s at epoch' % (f_dot(abs(lon), 4), 'W' if lon < 0 else 'E'))
    return out


def t_orbital(show):
    """ORBITAL shows for each satellite of the file what Python works out
    from the same elements: AO-7 is sun-synchronous, MOLNIYA at the
    critical inclination, QO-100 over its longitude; ORBITS lists them."""
    recs = SATS.strip().split('\n')
    keys = 'INCLUDE 100.ORBITAL\n'
    for r in recs:
        keys += 'ORBITAL %s\n\n' % r.split(',')[0][:4].lower() + '\n' * len(orbital_screens(r))
    s = run(keys + 'ORBITS\nxxxx\nDEPTH . FDEPTH .\n', {'100.SATS': SATS})
    problems = []
    for r in recs:
        want = orbital_screens(r)
        name = r.split(',')[0]
        shown = lines(s)
        got = []
        if 'Show %s?' % name in shown:
            k = shown.index('Show %s?' % name) + 1
            got = shown[k:k + len(want)]
        if got != want:
            problems.append('%s: shown %r\n    wanted %r' % (name, got, want))
    for r in recs:
        name = r.split(',')[0]
        w = orbital_screens(r)
        want = '%s %s %s' % (name[:9], w[2][5:].split(',')[0],
                             re.search(r'Perigee (\d+)', w[9]).group(1) + 'x'
                             + re.search(r'Apogee (\d+)', w[8]).group(1))
        if want not in lines(s):
            problems.append('ORBITS lacks %r' % want)
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks at the end: %r' % after(s, 'DEPTH . FDEPTH .'))
    return s, problems



def t_logbook_room(show):
    """LOGBOOK with RTC and VERIFY, and with VERIFY and ROTATE, the two
    pairings the libraries guide gives, leaves the 270 bytes B needs, and
    B with ROTATE makes the first generation.  (All three leave too little
    room for LOGBOOK since ROTATE checks names, in 2.3.4c.)"""
    problems = []
    for libs in (('RTC', 'VERIFY'), ('VERIFY', 'ROTATE')):
        keys = ''.join('INCLUDE 100.%s\n' % l for l in libs) + 'INCLUDE 100.LOGBOOK\nUNUSED .\n'
        if 'ROTATE' in libs:
            keys += 'LOG\nB\n  X'
        s = run(keys + '\nDEPTH . FDEPTH .\n', {'100.LOGADI': '<CALL:4>W1AW <EOR>\n'})
        shown = lines(s)
        if 'LOGBOOK loaded: type LOG' not in shown or any('Dictionary full' in l for l in shown):
            problems.append('%s: LOGBOOK did not load: %r' % (libs, shown[-4:]))
        free = after(s, 'UNUSED .')
        if not free or int(free[0]) < 270:
            problems.append('%s: free %r, under 270' % (libs, free))
        if 'ROTATE' in libs and (drive('100.LOGBAK1') != '<CALL:4>W1AW <EOR>\n'
                                 or 'Copied and checked: 1 records' not in shown):
            problems.append('B with ROTATE: %r, 100.LOGBAK1 %r' % (shown[-6:], drive('100.LOGBAK1')))
        if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
            problems.append('%s: stacks %r' % (libs, after(s, 'DEPTH . FDEPTH .')))
    return s, problems


def t_case(show):
    """Text typed to find something matches in capitals or small letters:
    SATTRACK's LOAD and ORBITAL find a satellite, its name shown in
    capitals; LEDGER finds entries and adds up categories; LOGBOOK reads a
    log whose tags and calls another program wrote in small letters."""
    problems = []
    iss = SATS.splitlines()[0].split(',', 1)[1]
    sats = SATS + 'Taurus 1,' + iss + '\n'
    s = run('INCLUDE 100.SATTRACK\nLOAD iss\n\n\nNM COUNT TYPE\nLOAD taurus\n\n\n'
            'NM COUNT TYPE\nLOAD Ao-7\n \n', {'100.SATS': sats})
    for cmd, want in (('LOAD iss', 'ISS ?'), ('NM COUNT TYPE', 'ISS'),
                      ('LOAD taurus', 'TAURUS 1 ?'), ('LOAD Ao-7', 'AO-7 ?')):
        got = after(s, cmd)
        if not got or got[0] != want:
            problems.append('SATTRACK %s shows %r' % (cmd, got))
    if 'TAURUS 1' not in lines(s)[lines(s).index('> LOAD taurus'):]:
        problems.append('SATTRACK: TAURUS 1 not taken')
    if after(s, 'LOAD Ao-7')[-1:] != ['Not found']:
        problems.append('SATTRACK LOAD Ao-7 ends %r' % after(s, 'LOAD Ao-7')[-1:])
    s2 = run('INCLUDE 100.ORBITAL\nORBITAL taur\n\n', {'100.SATS': sats})
    if 'Show TAURUS 1?' not in lines(s2):
        problems.append('ORBITAL taur: %r' % after(s2, 'ORBITAL taur')[:2])
    books = ('2026-12-01,-45.50,Food,Market\n2026-12-02,-30.20,FOOD,shop\n'
             '2026-12-03,-4.30,food,Corner Shop\n2026-12-04,100.00,Pay,Bonus\n')
    s3 = run('INCLUDE 100.BUSINESS\nINCLUDE 100.LEDGER\nBOOK\nFSHOP\n' + ' ' * 4 +
             'Fbonus\n' + ' ' * 3 + 'C' + ' ' * 4 + 'Q', {'100.BOOKS': books})
    flat = '\n'.join(lines(s3))
    for want in ('12-02 -30.20 FOOD shop', '12-03 -4.30 food Corner Shop',
                 '12-04 100.00 Pay Bonus', 'Food -80.00', 'Pay 100.00'):
        if want not in flat:
            problems.append('LEDGER lacks %r' % want)
    if 'Market' in flat.split('Find? SHOP')[-1].split('Find?')[0]:
        problems.append('LEDGER found Market for SHOP')
    if 'FOOD -' in flat or 'food -' in flat:
        problems.append('LEDGER counted a category twice')
    log = ('<call:4>w1aw <qso_date:8>20261201 <time_on:4>1200 <band:3>20m <mode:3>ssb '
           '<gridsquare:4>fn31 <eor>\n<CALL:4>W1AW <QSO_DATE:8>20261202 <TIME_ON:4>1300 '
           '<BAND:2>2M <MODE:2>FM <GRIDSQUARE:4>FN31 <EOR>\n')
    s4 = run('INCLUDE 100.LOGBOOK\nLOG\nDw1aw\n' + ' ' * 4 + 'N L' + ' ' * 4 + 'X',
             {'100.LOGADI': log})
    shown = lines(s4)
    for want in ('20261201 1200 W1AW 20M SSB', '20261202 1300 W1AW 2M FM',
                 '2 contacts 1 grids'):
        if want not in shown:
            problems.append('LOGBOOK lacks %r' % want)
    if drive('100.LOGADI') != log:
        problems.append('LOGBOOK changed the log')
    return s4, problems


def t_review234b(show):
    """Astra's review of 2.3.4b: LOGBOOK reads an ADIF value after a type
    (<call:4:s>) and no further than its line, and shows 0+ grids when it
    has no room to count them; ADIFCHK takes an empty field for a missing
    one, and with no band compares frequencies as written; DOS copies a
    file with an empty line on a HEXTIr."""
    problems = []
    log = ('<call:4:s>w1aw <qso_date:8:d>20261201 <time_on:4>1200 <band:3>20m <mode:3>ssb '
           '<gridsquare:4>fn31 <eor>\n<CALL:20>W1AW\n<EOR>\n')
    s = run('INCLUDE 100.LOGBOOK\nLOG\nDw1aw\n' + ' ' * 4 + 'N L' + ' ' * 4 + 'X'
            'UNUSED 40 - ALLOT\nLOG\nN X\nDEPTH . FDEPTH .\n', {'100.LOGADI': log})
    shown = lines(s)
    for want in ('20261201 1200 W1AW 20M SSB', 'W1AW', '2 contacts 1 grids', '2 contacts 0+ grids'):
        if want not in shown:
            problems.append('LOGBOOK lacks %r' % want)
    if any('S>' in l for l in shown):
        problems.append('LOGBOOK showed a type marker')
    adif = ('<EOH>\n'
            '<CALL:4>W1AW <QSO_DATE:8>20261213 <TIME_ON:4>1200 <FREQ:6>14.050 <MODE:2>CW <EOR>\n'
            '<CALL:4>W1AW <QSO_DATE:8>20261213 <TIME_ON:4>1200 <FREQ:6>28.050 <MODE:2>CW <EOR>\n'
            '<CALL:4>W1AW <QSO_DATE:8>20261213 <TIME_ON:4>1200 <FREQ:6>14.050 <MODE:2>CW <EOR>\n'
            '<CALL:4>W1AW <QSO_DATE:8>20261213 <TIME_ON:4>1201 <FREQ:6>14.050 <MODE:2>CW <EOR>\n'
            '<CALL:4>W1AW <QSO_DATE:8>20261213 <TIME_ON:4>1201 <BAND:3>20M <FREQ:6>14.050 '
            '<MODE:2>CW <EOR>\n'
            '<CALL:0> <QSO_DATE:8>20261213 <TIME_ON:4>1300 <BAND:3>20M <MODE:2>CW <EOR>\n'
            '<CALL:5>K1ABC <QSO_DATE:8>20261213 <TIME_ON:4>1300 <BAND:3>20M <MODE:0> <EOR>\n')
    s2 = run('INCLUDE 100.ADIFCHK\nCHECK 100.F\n' + ' ' * 6 + '\nDEPTH . FDEPTH .\n', {'100.F': adif})
    got = [l for l in lines(s2) if (': ' in l or 'contacts' in l) and 'loaded' not in l]
    want = ['3 W1AW: as 1', '6 ?: no CALL', '7 K1ABC: no MODE', '7 contacts, 2 short, 1 twice']
    if got != want:
        problems.append('ADIFCHK shown %r' % got)
    s3 = run('INCLUDE 100.DOS\nCOPY B B2\nDEPTH . FDEPTH .\n', {'100.B': 'first\n\nthird\n'})
    if after(s3, 'COPY B B2') != ['3 copied'] or drive('100.B2') != 'first\n \nthird\n':
        problems.append('DOS COPY with an empty line: %r %r' % (after(s3, 'COPY B B2'), drive('100.B2')))
    for x in (s, s2, s3):
        if lines(x)[-1] != '0 0':
            problems.append('stacks: %r' % lines(x)[-1])
    return s2, problems


def t_review234c(show):
    """Astra's review of 2.3.4c: LOGBOOK's B refuses a log whose name has a
    blank after it ("100.LB2 ") when the backups are LB1 to LB3 (the copies
    left LB2 stale); ADIFCHK compares every digit of a frequency (10489.55001
    and 10489.55002 were one contact), takes a blank field for a missing one
    and shows fields left at the end with no <EOR> (none were counted).
    CASHCALC's blank amounts are in CASHCALC-OPEN, ROTATE's names in the
    libraries' ROTATE tests."""
    problems = []
    s = run('INCLUDE 100.VERIFY\nINCLUDE 100.ROTATE\nINCLUDE 100.LOGBOOK\nLOG\nF100.LB2 \n'
            'B100.LB\n X\nDEPTH . FDEPTH .\n', {'100.LB1': 'stale\n', '100.LB2': '<CALL:4>W1AW <EOR>\n'})
    if 'Source is a backup' not in lines(s) or drive('100.LB1') != 'stale\n' \
            or drive('100.LB2') != '<CALL:4>W1AW <EOR>\n' or drive('100.LB3') is not None:
        problems.append('LOGBOOK B: %r, LB1 %r LB2 %r LB3 %r' % (lines(s)[-5:], drive('100.LB1'),
                                                               drive('100.LB2'), drive('100.LB3')))
    adif = ('<EOH>\n'
            '<CALL:4>W1AW <QSO_DATE:8>20261213 <TIME_ON:4>1200 <FREQ:11>10489.55001 <MODE:2>CW <EOR>\n'
            '<CALL:4>W1AW <QSO_DATE:8>20261213 <TIME_ON:4>1200 <FREQ:11>10489.55002 <MODE:2>CW <EOR>\n'
            '<call:4>w1aw <qso_date:8>20261213 <time_on:4>1200 <freq:11>10489.55002 <mode:2>cw <eor>\n'
            '<CALL:4>     <QSO_DATE:8>20261213 <TIME_ON:4>1300 <BAND:3>20M <MODE:2>CW <EOR>\n'
            '<CALL:5>K1ABC <QSO_DATE:8>20261213 <TIME_ON:4>1300 <BAND:3>20M <MODE:2>   <EOR>\n'
            '<CALL:5>K2ABC <QSO_DATE:8>20261213 <TIME_ON:4>1400 <BAND:3>20M <MODE:2>CW\n')
    s2 = run('INCLUDE 100.ADIFCHK\nCHECK 100.F\n' + ' ' * 6 + '\nDEPTH . FDEPTH .\n', {'100.F': adif})
    got = [l for l in lines(s2) if (': ' in l or 'contacts' in l) and 'loaded' not in l]
    want = ['3 W1AW: as 2', '4 ?: no CALL', '5 K1ABC: no MODE', '6 K2ABC: no EOR',
            '6 contacts, 3 short, 1 twice']
    if got != want:
        problems.append('ADIFCHK shown %r' % got)
    for x in (s, s2):
        if lines(x)[-1] != '0 0':
            problems.append('stacks: %r' % lines(x)[-1])
    return s2, problems


def t_logbook_marker(show):
    """The way the applications guide gives to keep RTC's clock and its
    ZONE and still make generations (from Astra's review of 2.3.4c): RTC
    and VERIFY below a marker, LOGBOOK and ROTATE loaded in turn after it;
    each turn leaves the same memory, the marks INCLUDE leaves taken away
    too, and a single BACKUP fits between them as well."""
    log = '<CALL:4>W1AW <QSO_DATE:8>20261213 <TIME_ON:4>1830 <EOR>\n'
    keys = ('INCLUDE 100.RTC\nINCLUDE 100.VERIFY\n-300 TO ZONE\nMARKER -A\n'
            'INCLUDE 100.LOGBOOK\nUNUSED .\n'
            '-A  MARKER -A  INCLUDE 100.ROTATE  3 ROTATE 100.LOGADI 100.LB\n'
            '-A  MARKER -A  INCLUDE 100.LOGBOOK\nUNUSED . ZONE .\n'
            '-A  BACKUP 100.LOGADI 100.LOGBAK\nMARKER -A  INCLUDE 100.LOGBOOK\nUNUSED .\n'
            'DEPTH . FDEPTH .\n')
    s = run(keys, {'100.LOGADI': log})
    problems = []
    shown = lines(s)
    free = [shown[i + 1] for i, l in enumerate(shown[:-1]) if l.startswith('> UNUSED .')]
    if len(free) != 3 or free[1] != free[0] + ' -300' or free[2] != free[0]:
        problems.append('free after each turn, and ZONE: %r' % free)
    if [l for l in lines(s) if l.startswith('Copied')] != ['Copied and checked: 1 records'] * 2 \
            or drive('100.LB1') != log or drive('100.LOGBAK') != log:
        problems.append('copies: %r, LB1 %r, LOGBAK %r' % (
            [l for l in lines(s) if 'opied' in l or 'Error' in l or 'full' in l], drive('100.LB1'),
            drive('100.LOGBAK')))
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks %r' % after(s, 'DEPTH . FDEPTH .'))
    if show:
        print('    free with LOGBOOK: %r' % free)
    return s, problems


def t_bpfile(show):
    """tools/bpfile.py: a log made on a computer, packed into the BackPack's
    records, takes contacts that LOGBOOK adds there and reads back whole
    (unpacked straight to lines, it read three contacts and one grid, the
    review of 2.3.4b found); unpack gives the lines back; pack refuses a
    line too long, one ending in a space and one with a tab."""
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import bpfile
    problems = []
    log = '<call:4>w1aw <qso_date:8>20261201 <time_on:4>1200 <band:2>2m <mode:2>fm <gridsquare:4>fn31 <eor>\r\n'
    packed, bad = bpfile.pack(log.encode())
    if bad or len(packed) != 128:
        problems.append('pack: %r %r' % (bad, packed))
    keys = ('INCLUDE 100.LOGBOOK\nLOG\nQK1ABC\n1830\nFN30\n\n\n\nQK2ABC\n1831\nFN32\n\n\n\n'
            'N L' + ' ' * 6 + 'X\nDEPTH . FDEPTH .\n')
    s = run(keys, {'100.LOGADI': packed.decode('latin-1')},
            setup=lambda d: d.dialect.update({100: 'backpack'}))
    shown = lines(s)
    for want in ('3 contacts 3 grids', '20261201 1200 W1AW 2M FM', '20260101 1830 K1ABC 2M FM',
                 '20260101 1831 K2ABC 2M FM'):
        if want not in shown:
            problems.append('LOGBOOK on the packed log lacks %r' % want)
    text, bad = bpfile.unpack((drive('100.LOGADI') or '').encode('latin-1'))
    got = (text or b'').decode().upper()
    if bad or got.count('<EOR>') != 3 or not got.startswith(log.upper().rstrip()) \
            or any(l != l.rstrip(' ') for l in got.split('\n')):
        problems.append('unpack: %r %r' % (bad, got[:200]))
    for line in ('x' * 129, 'ends in a space ', 'a\ttab'):
        if bpfile.pack((line + '\n').encode())[0] is not None:
            problems.append('pack took %r' % line)
    if bpfile.unpack(log.encode())[0] is not None:
        problems.append('unpack took text')
    # the review of 2.3.4c: only LF, CR LF and CR end a line (splitlines took
    # VT, FF, 1C-1E and 85 as well); a last part short of a record is
    # refused, unless --partial keeps it; the file read is never the file
    # written, by any name or link (./LOGADI and a hard link replaced it)
    for sep in (b'\x0b', b'\x0c', b'\x1c', b'\x1d', b'\x1e', b'\x85'):
        if bpfile.pack(b'A' + sep + b'B\n')[0] is not None:
            problems.append('pack took %r as the end of a line' % sep)
    for text, recs in ((b'', []), (b'\n', ['']), (b'A\rB\r\n\r\nD', ['A', 'B', '', 'D'])):
        out, bad = bpfile.pack(text)
        if bad or out != ''.join(r.ljust(128) for r in recs).encode():
            problems.append('pack %r gave %r %r' % (text, out, bad))
    if bpfile.unpack(b'X' * 129)[0] is not None:
        problems.append('unpack took a part of a record')
    if bpfile.unpack(b'X' * 129, partial=True)[0] != b'X' * 128 + b'\nX\n':
        problems.append('unpack --partial: %r' % (bpfile.unpack(b'X' * 129, partial=True),))
    tool = os.path.join(ROOT, 'tools', 'bpfile.py')
    d = tempfile.mkdtemp()
    for what, data in (('pack', b'W1AW\n'), ('unpack', b'W1AW'.ljust(128))):
        with open(os.path.join(d, 'LOGADI'), 'wb') as f:
            f.write(data)
        for name in ('HARD', 'SOFT'):
            if os.path.lexists(os.path.join(d, name)):
                os.remove(os.path.join(d, name))
        os.link(os.path.join(d, 'LOGADI'), os.path.join(d, 'HARD'))
        os.symlink('LOGADI', os.path.join(d, 'SOFT'))
        for dst in ('LOGADI', './LOGADI', 'HARD', 'SOFT', os.path.join(d, 'LOGADI')):
            r = subprocess.run([sys.executable, tool, what, 'LOGADI', dst], cwd=d,
                               capture_output=True)
            if r.returncode != 2 or open(os.path.join(d, 'LOGADI'), 'rb').read() != data:
                problems.append('%s LOGADI %s: exit %d' % (what, dst, r.returncode))
        r = subprocess.run([sys.executable, tool, what, 'LOGADI', 'OUT'], cwd=d, capture_output=True)
        if r.returncode != 0:
            problems.append('%s to a new file: exit %d %r' % (what, r.returncode, r.stderr))
    shutil.rmtree(d)
    if lines(s)[-1] != '0 0':
        problems.append('stacks: %r' % lines(s)[-1])
    return s, problems


# ------------------------------------------------- machine code on the TI-74
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import tms7asm  # noqa: E402
import tms7dis  # noqa: E402
ASM_SRC = os.path.join(ROOT, 'asm')


def dumped(s, cmd):
    """The bytes DUMP showed after the command line typed as cmd."""
    out = []
    for l in after(s, cmd):
        if re.match(r'^[0-9A-F]{4} ', l):
            out += [int(x, 16) for x in l.split()[1:]]
    return out


def cross(src, org, defs=None):
    """src assembled by tools/tms7asm.py at org: the bytes."""
    d = tempfile.mkdtemp()
    path = os.path.join(d, 'src.asm')
    with open(path, 'w') as f:
        f.write('  org %d\n' % org + src)
    a = tms7asm.Assembler(defs or {})
    a.read(path)
    a.assemble()
    shutil.rmtree(d)
    used = max(st.addr + len(st.bytes) for st in a.stmts if st.bytes)
    return list(a.image(org, used))


def t_disasm(show):
    """DISASM shows every one of the 256 opcodes, with the bytes after
    it, as MAME's disassembler does (tools/tms7dis.py), with its length."""
    keys = ('INCLUDE 100.OPCODES\nINCLUDE 100.DISASM\n'
            'CREATE T 4 ALLOT  18 T 1+ C! 52 T 2 + C! 86 T 3 + C!  T U.\n'
            ': ALL ( -- )  256 0 DO I T C! CR I . T INSTR T - . OUT$ #OUT TYPE LOOP ;\nALL\n'
            'HEX 4000 DIS DROP DECIMAL\n')
    s = run(keys, cycles=12_000_000_000)
    t = int(after(s, 'CREATE T 4 ALLOT  18 T 1+ C! 52 T 2 + C! 86 T 3 + C!  T U.')[0])
    got = {}
    for l in after(s, 'ALL'):
        p = l.split(' ', 2)
        if len(p) == 3 and p[0].isdigit() and p[1].isdigit():
            got[int(p[0])] = (int(p[1]), p[2])
    problems = []
    for op in range(256):
        mem = {t: op, t + 1: 0x12, t + 2: 0x34, t + 3: 0x56}
        text, n = tms7dis.dis1(lambda a: mem.get(a, 0), t)
        if got.get(op) != (n, text):
            problems.append('%02X: %r, MAME %r' % (op, got.get(op), (n, text)))
    rom = open(os.path.join(ROOT, 'build', 'forth74.bin'), 'rb').read()
    want = '4000 ' + tms7dis.dis1(lambda a: rom[a - 0x4000], 0x4000)[0]
    if after(s, 'HEX 4000 DIS DROP DECIMAL') != [want]:
        problems.append('4000 DIS shows %r, not %r' % (after(s, 'HEX 4000 DIS DROP DECIMAL'), want))
    return s, problems[:12]


def asm_forms():
    """Two sources with every form of every instruction, and the
    directives, in the notation both assemblers take."""
    alu = 'and or xor add adc sub sbb mpy cmp dac dsb'.split()
    one = 'dec inc inv clr xchb swap push pop decd rr rrc rl rlc'.split()
    a = ['; every form of the two-operand instructions', 'top:',
         '  mov a,b', '  mov b,a', '  mov a,r5', '  mov b,r6', '  mov r7,a', '  mov r8,b',
         '  mov r9,r10', '  mov %12,a', '  mov %0FFh,b', '  mov %200,r11', '  mov a,a', '  mov b,b',
         '  mov r0,r1', '  mov %-1,r3']
    for op in alu:
        a += ['  %s b,a' % op, '  %s r5,a' % op, '  %s %%12,a' % op, '  %s r5,b' % op,
              '  %s %%34,b' % op, '  %s r5,r6' % op, '  %s %%56,r7' % op]
    for op in ('btjo', 'btjz'):
        a += ['  %s b,a,$' % op, '  %s r5,a,$+3' % op, '  %s %%1,a,$+5' % op, '  %s r5,b,$' % op,
              '  %s %%2,b,$-1' % op, '  %s r5,r6,$' % op, '  %s %%3,r7,$' % op]
    b = ['; every form of the others', 'n  equ  5', 'top:',
         '  movp a,p5', '  movp b,p6', '  movp %7,p8', '  movp p9,a', '  movp p10,b']
    for op in ('andp', 'orp', 'xorp'):
        b += ['  %s a,p1' % op, '  %s b,p2' % op, '  %s %%3,p4' % op]
    for op in ('btjop', 'btjzp'):
        b += ['  %s a,p1,$' % op, '  %s b,p2,top' % op, '  %s %%3,p4,$' % op]
    for op in ('lda', 'sta', 'br', 'cmpa', 'call'):
        b += ['  %s @1234h' % op, '  %s *r5' % op, '  %s @1234h(b)' % op]
    b += ['  movd %1234h,r5', '  movd r6,r7', '  movd %1234h(b),r8', '  movd %top,r9']
    for op in one:
        b += ['  %s a' % op, '  %s b' % op, '  %s r9' % op]
    b += ['p2:', '  push st', '  pop st', '  djnz a,$', '  djnz b,p2', '  djnz r5,$+n']
    b += ['  %s $' % op for op in 'jmp jn jeq jhs jp jpz jnz jl jlt jz jc jgt jge jne jnc'.split()]
    b += ['  ' + op for op in 'nop idle eint dint setc stsp rets reti ldsp clrc tsta tstb'.split()]
    b += ['  trap %d' % k for k in (0, 1, 7, 15, 16, 23)]
    b += ['  db 1,2,"Ab",\'c\',n+1,\';\'  ; a comment', '\tdb\t"x;y,Z", 1\t; tabs',
          '  dw 1234h,top,$', 'last:  ds 2,0']
    return '\n'.join(a) + '\n', '\n'.join(b) + '\n'


def t_asm(show):
    """ASM makes the same bytes as tools/tms7asm.py from two sources that
    hold every form of every instruction, and stops at a mistake with the
    line and what is wrong."""
    f1, f2 = asm_forms()
    bad = {'100.BAD1': 'ok: nop\n  movx a,b\n', '100.BAD2': 'x: nop\n  ds 200\n  jmp x\n',
           '100.BAD3': '  mov a,b\n  br @nowhere\n', '100.BAD4': '  mov %1,p5\n',
           '100.BAD5': 'a1: nop\na1: nop\n', '100.BAD6': '  mov %300,a\n',
           '100.BAD7': '  mov a\n', '100.BAD8': '  mov %12z,a\n',
           '100.BAD9': ';' + 'x' * 79 + '\n  movx a,b\n',      # a line of exactly 80
           '100.BADA': '  nop\n;' + 'y' * 80 + '\n'}               # and one of 81
    keys = ('INCLUDE 100.OPCODES\nINCLUDE 100.ASM\nCREATE CODE 250 ALLOT  CODE U.\n'
            'CODE ASSEMBLE 100.F1 .\nCODE 250 DUMP\nCODE ASSEMBLE 100.F2 .\nCODE 250 DUMP\n'
            'SYMBOL top U. SYMBOL n . SYMBOL p2 CODE - . SYMBOL last CODE - .\n'
            + ''.join('HERE CODE ASSEMBLE %s HERE - . DEPTH .\n' % k for k in sorted(bad)) +
            'SYMBOL nothing\n')
    files = dict(bad)
    files.update({'100.F1': f1, '100.F2': f2})
    s = run(keys, files, cycles=12_000_000_000)
    problems = []
    code = int(after(s, 'CREATE CODE 250 ALLOT  CODE U.')[0])
    for name, src, cmd in (('F1', f1, 'CODE 250 DUMP'), ('F2', f2, None)):
        want = cross(src, code)
        made = after(s, 'CODE ASSEMBLE 100.%s .' % name)
        got = dumped(s, 'CODE 250 DUMP') if name == 'F1' else []
        if name == 'F2':
            k = [i for i, l in enumerate(lines(s)) if l == '> CODE 250 DUMP'][1]
            for l in lines(s)[k + 1:]:
                if not re.match(r'^[0-9A-F]{4} ', l):
                    break
                got += [int(x, 16) for x in l.split()[1:]]
        if made[:1] != [str(len(want))] or got[:len(want)] != want:
            diff = next((i for i in range(len(want)) if i >= len(got) or got[i] != want[i]), None)
            problems.append('%s: %r bytes, %d by tms7asm, first difference at %r'
                            % (name, made, len(want), diff))
    want = '%d 5 %d %d' % (code, len(cross(f2.split('p2:')[0], code)),
                          len(cross(f2.split('last:')[0], code)))
    if after(s, 'SYMBOL top U. SYMBOL n . SYMBOL p2 CODE - . SYMBOL last CODE - .') != [want]:
        problems.append('symbols: %r, wanted %r' % (
            after(s, 'SYMBOL top U. SYMBOL n . SYMBOL p2 CODE - . SYMBOL last CODE - .'), want))
    for name, msg in (('100.BAD1', 'Line 2: unknown mnemonic'), ('100.BAD2', 'Line 3: too far'),
                      ('100.BAD3', 'Line 2: unknown name'), ('100.BAD4', 'Line 1: bad operands'),
                      ('100.BAD5', 'Line 2: defined twice'), ('100.BAD6', 'Line 1: too big'),
                      ('100.BAD7', 'Line 1: operands?'), ('100.BAD8', 'Line 1: bad number'),
                      ('100.BAD9', 'Line 2: unknown mnemonic'), ('100.BADA', 'Line 2: too long')):
        got = after(s, 'HERE CODE ASSEMBLE %s HERE - . DEPTH .' % name)
        if got != [msg]:
            problems.append('%s: %r, wanted %r' % (name, got, msg))
    if after(s, 'SYMBOL nothing') != ['NOTHIN ?']:
        problems.append('SYMBOL of an unknown name: %r' % after(s, 'SYMBOL nothing'))
    return s, problems


DOS_NOTES = 'first line\nsecond line, which is longer than the display holds\n'


def tree(top):
    """The files and folders under a host folder, as paths: contents."""
    out = {}
    for dp, dirs, fs in os.walk(top):
        for n in dirs:
            out[os.path.relpath(os.path.join(dp, n), FILES) + '/'] = None
        for n in fs:
            out[os.path.relpath(os.path.join(dp, n), FILES)] = open(os.path.join(dp, n)).read()
    return out


def t_dos(show):
    """DOS on a HEXTIr drive: directories, the catalogue, copying to a file,
    a directory and the printer, moving, renaming, deleting, showing a
    file, the version and raw commands; a file bigger than free memory."""
    big = ''.join('record %03d %s\n' % (i, 'x' * (i % 60)) for i in range(150))
    keys = ('INCLUDE 100.DOS\nMD WORK\nCD WORK\nCD\nCOPY ../NOTES N2\nDIR\nMV N2 N3\n'
            'COPY N3 /\nCD ..\nDIR N*\nMV N3 WORK/\nDEL WORK/N3\nMV N3 WORK/\nDIR WORK/\n'
            'MORE WORK/N3\nCOPY NOTES 12\nCOPY NOTES NOTES\nREN NOTES MEMO\nVER\n'
            'SEND dev=101,st\nADAPTER drv 101\nCD WORK\nMD SUB\nCD SUB\nCD ../..\nCD\n'
            'RD WORK/SUB\nCOPY BIG BIG2\nDEL BIG\nCD /NOWHERE\nMD\nCD ..\n')
    s = run(keys, {'100.NOTES': DOS_NOTES, '100.BIG': big})
    problems = []
    wants = {'CD': ['100:/WORK'], 'COPY ../NOTES N2': ['2 copied'],
             'DIR': ['N2                   63', '1 found'],
             'DIR N*': ['N3                   63', 'NOTES                63', '2 found'],
             'MV N3 WORK/': ['Exists'], 'DIR WORK/': ['N3                   63', '1 found'],
             'MORE WORK/N3': ['first line', 'second line, which is longer th',
                              'an the display holds'],
             'COPY NOTES 12': ['2 copied'], 'COPY NOTES NOTES': ['Same file'],
             'VER': ['0.9.4.0 [HEXTIr model]'], 'COPY BIG BIG2': ['150 copied'],
             'CD /NOWHERE': ['I/O error 6'], 'MD': ['Name?']}
    for cmd, want in wants.items():
        got = after(s, cmd)
        if got != want:
            problems.append('%s: %r, wanted %r' % (cmd, got, want))
    shown = lines(s)
    k = [i for i, l in enumerate(shown) if l == '> CD'][1]
    if shown[k + 1] != '100:/':
        problems.append('CD after CD ../..: %r' % shown[k + 1])
    if shown[-2:] != ['> CD ..', 'I/O error 6']:
        problems.append('CD .. at the root: %r' % shown[-2:])
    files = tree(FILES)
    if ('100.WORK/' not in files or files.get('100.WORK/N3') != DOS_NOTES
            or '100.WORK/SUB/' in files or files.get('100.MEMO') != DOS_NOTES
            or '100.NOTES' in files or '100.N3' in files
            or files.get('100.BIG2') != big or '100.BIG' in files
            or drive('12.OUT') != DOS_NOTES or drive('200.OUT') != 'drv 101\n'):
        problems.append('files: %r' % sorted(k for k in files if not k[4:] in os.listdir(
            os.path.join(ROOT, 'lib')) + os.listdir(os.path.join(ROOT, 'apps'))))
    want_log = ['md WORK', 'cd WORK', 'rn N2=N3', 'cd ..', 'rn N3=WORK/N3',
                'rn NOTES=MEMO', 'dev=101', 'st', 'cd WORK', 'md SUB', 'cd SUB', 'cd ../..',
                'rmdir WORK/SUB', 'cd /NOWHERE', 'cd ..']
    if [c for d, c in s.t.devices.cmd_log] != want_log:
        problems.append('commands: %r' % s.t.devices.cmd_log)
    return s, problems


def t_dos_backpack(show):
    """DOS on the BackPack drive of the Soigeneris adapter: ls, cd, md,
    rd, rn with a space; and on a drive with neither, which copies,
    renames (a copy and a delete) and deletes."""
    keys = ('INCLUDE 100.DOS\nMD WORK\nCD WORK\nCOPY ../NOTES N2\nDIR\nMV N2 N3\nCD ..\n'
            'DIR WORK\nMV WORK/N3 N3\nRD WORK\nREN N3 MEMO\nDEL MEMO\nMD LONGNAME9\n')
    s = run(keys, {'100.NOTES': DOS_NOTES}, setup=lambda d: d.dialect.update({100: 'backpack'}))
    problems = []
    # the BackPack keeps each record padded with spaces to 128 characters,
    # and puts a command in lower case, so that rn N2 N3 makes n3
    for cmd, want in {'DIR': ['N2                  256', '1 found'],
                      'DIR WORK': ['n3                  256', '1 found'],
                      'MD LONGNAME9': ['I/O error 23']}.items():
        if after(s, cmd) != want:
            problems.append('%s: %r, wanted %r' % (cmd, after(s, cmd), want))
    # the BackPack opens only a bare 8.3 name, in its own directory, so DOS
    # takes it to a file's directory first (cd /WORK), and to DOS's own
    # before each command (cd /), as the drive may be elsewhere
    want_log = ['ls', 'cd /', 'md WORK', 'cd /', 'cd WORK',
                'cd /WORK', 'cd /', 'cd /WORK', 'cd /WORK',          # COPY ../NOTES N2
                'cd /WORK', 'ls', 'cd /WORK', 'cd /WORK', 'rn N2 N3', 'cd /WORK', 'cd ..',
                'cd /', 'ls WORK', 'cd /', 'cd /', 'rn WORK/N3 N3', 'cd /', 'rd WORK',
                'cd /', 'cd /', 'rn N3 MEMO', 'cd /', 'cd /', 'md LONGNAME9']
    if [c for d, c in s.t.devices.cmd_log] != want_log:
        problems.append('commands: %r' % s.t.devices.cmd_log)
    if '100.WORK' in os.listdir(FILES) or drive('100.MEMO') is not None or drive('100.N3'):
        problems.append('backpack files left over')
    keys = 'INCLUDE 100.DOS\nDIR\nCD WORK\nCOPY NOTES N2\nREN N2 N3\nMORE N3\nDEL N3\nDEL N3\n'
    p = run(keys, {'100.NOTES': DOS_NOTES}, setup=lambda d: d.dialect.update({100: 'plain'}))
    for cmd, want in {'DIR': ['Not on this drive'], 'CD WORK': ['Not on this drive'],
                      'COPY NOTES N2': ['2 copied'], 'DEL N3': []}.items():
        if after(p, cmd) != want:
            problems.append('plain %s: %r, wanted %r' % (cmd, after(p, cmd), want))
    if lines(p)[-2:] != ['> DEL N3', 'I/O error 3']:
        problems.append('plain: DEL again %r' % lines(p)[-2:])
    if after(p, 'MORE N3')[:1] != ['first line'] or p.t.devices.cmd_log:
        problems.append('plain: %r %r' % (after(p, 'MORE N3'), p.t.devices.cmd_log))
    return s, problems


def t_filer(show):
    """FILER: the arrows, ENTER into a directory and onto a file, LEFT back
    up, P the path, D with Y, R, C into a directory, N, M, and Q."""
    keys = ('INCLUDE 100.DOS\nMD WORK\nCD WORK\nCOPY ../NOTES A1\nCOPY ../NOTES B2\nMD SUB\n'
            'FILER\n{DOWN}{DOWN}{DOWN}{UP}{RIGHT}{DOWN}{DOWN}cSUB/\n {RIGHT}{LEFT}p dyrZ9\n'
            'nNEWD\nmSUB/\n{DOWN}{UP}{ENTER}{RIGHT}cq.( done)\n')
    s = run(keys, {'100.NOTES': DOS_NOTES})
    problems = []
    shown = lines(s)[lines(s).index('> FILER') + 1:]
    a1, b2, sub = 'A1                   63', 'B2                   63', 'SUB               <DIR>'
    want = [a1 + '     1/3', b2 + '     2/3', sub + '     3/3', sub + '     3/3',
            b2 + '     2/3', 'first line', 'second line, which is longer th',
            'an the display holds', b2 + '     2/3', sub + '     3/3', sub + '     3/3',
            'Copy to?', '> SUB/', 'I/O error 3', sub + '     3/3', '100:/WORK/SUB empty',
            a1 + '     1/3', '100:/WORK', a1 + '     1/3', 'Delete A1 Y/N', b2 + '     1/2',
            'New name?', '> Z9', sub + '     1/2', 'New directory?', '> NEWD',
            'NEWD              <DIR>     1/3', 'Move to?', '> SUB/', sub + '     1/2',
            'Z9                   63     2/2', sub + '     1/2', 'NEWD              <DIR>     1/1',
            '100:/WORK/SUB/NEWD empty', '100:/WORK/SUB/NEWD empty', '> .( done)', 'done']
    if shown[:len(want)] != want:
        diff = next((i for i in range(len(want)) if i >= len(shown) or shown[i] != want[i]), None)
        problems.append('shown from %r: %r' % (diff, shown[diff:diff + 4] if diff is not None else ''))
    files = tree(os.path.join(FILES, '100.WORK'))
    if files != {'100.WORK/SUB/': None, '100.WORK/SUB/NEWD/': None, '100.WORK/Z9': DOS_NOTES}:
        problems.append('tree: %r' % files)
    return s, problems



def log45(tag):
    """Forty-five distinct records of 99 characters: 4 500 bytes."""
    return ''.join(('%s %02d ' % (tag, i)).ljust(99, chr(65 + i % 26)) + '\n' for i in range(45))


def t_dos_checks(show):
    """From the review of 2.3.2: a drive error while COPY or MV looks for the
    destination stops them (it was taken for "no such file", and B was written
    over); AP and B1, whose old path checksums were equal, are two files; and a
    copy that a drive changes is caught on reading back, record by record, even
    where the old checksum agreed ("Item AP" read back as "Item B1")."""
    tries = []

    def fail(mode, name):              # the first look at B: status 5
        if name == 'B' and mode == 0x40 and not tries:
            tries.append(1)
            return 5
        return 0
    s = run('INCLUDE 100.DOS\nCOPY A B\nMV A B\nCOPY AP B1\n',
            {'100.A': 'New file\n', '100.B': 'Keep me\n', '100.AP': 'Item AP\n'}, fail=fail)
    problems = []
    for cmd, want in (('COPY A B', ['I/O error 5']), ('MV A B', ['Exists']),
                      ('COPY AP B1', ['1 copied'])):
        if after(s, cmd) != want:
            problems.append('%s: %r, wanted %r' % (cmd, after(s, cmd), want))
    if drive('100.B') != 'Keep me\n' or drive('100.A') != 'New file\n':
        problems.append('B holds %r, A %r' % (drive('100.B'), drive('100.A')))
    if drive('100.B1') != 'Item AP\n':
        problems.append('B1 holds %r' % drive('100.B1'))
    # a drive that writes "Item B1" for "Item AP" to C, and a move with the same
    luns = set()

    def setup(d):
        bus = d.bus

        def bad(dev, cmd, lun, buflen, data, flags=None):
            if cmd == 0 and len(data) > 3:
                name = bytes(data[3:]).decode('latin1').strip()
                (luns.add if name in ('C', 'D') else luns.discard)(lun)
            if cmd == 4 and lun in luns:
                data = bytes(data).replace(b'AP', b'B1')
            return bus(dev, cmd, lun, buflen, data, flags)
        d.bus = bad
    s2 = run('INCLUDE 100.DOS\nCOPY AP C\n0 TO KIND MV AP D\n', {'100.AP': 'Item AP\nlast\n'},
             setup=setup)
    for cmd in ('COPY AP C', '0 TO KIND MV AP D'):
        if after(s2, cmd) != ['Copy differs']:
            problems.append('%s on a drive that changes it: %r' % (cmd, after(s2, cmd)))
    if drive('100.AP') != 'Item AP\nlast\n':
        problems.append('AP holds %r after the failed move' % drive('100.AP'))
    return s, problems


def t_dos_safety(show):
    """The ways 2.3.1's DOS lost data (Astra's review of 2.3.1): two
    names for one file (COPY A /, COPY A ./A, MV B 100./B), a copy onto
    a file that exists, HEX (the drive number read as 256, and every
    batch written over the last), a move to the printer, and a CD too
    deep for DOS that the drive had already taken."""
    a, b, f, h, g = log45('A'), log45('B'), log45('F'), log45('H'), log45('G')
    d9 = 'D23456789'
    keys = ('INCLUDE 100.DOS\nCOPY A /\nCOPY A ./A\nMV B 100./B\nCOPY A C\nCOPY A C\n'
            'COPY B c\nHEX COPY 100.F 100.FF DECIMAL\nHEX MV 100.H 100.HH DECIMAL\n'
            'HEX\nCD\nDECIMAL\nMV G 12\nMV G 20\nCOPY G 12\n'
            'MD %s\nCD %s\nMD %s\nCD %s\nMD %s\nCD %s\nMD %s\nCD %s\nMD %s\nCD %s\nCD\n'
            'COPY /C HERE\nCD /\n' % ((d9,) * 10))
    s = run(keys, {'100.A': a, '100.B': b, '100.F': f, '100.H': h, '100.G': g})
    problems = []
    wants = {'COPY A /': ['Same file'], 'COPY A ./A': ['Same file'],
             'MV B 100./B': ['Same file'], 'COPY A C': ['45 copied'],
             'COPY B c': ['Exists'], 'HEX COPY 100.F 100.FF DECIMAL': ['45 copied'],
             'HEX MV 100.H 100.HH DECIMAL': [], 'CD': ['100:/'],
             'MV G 12': ['Disks only'], 'MV G 20': ['Disks only'],
             'COPY G 12': ['45 copied'], 'CD %s' % d9: [],
             'COPY /C HERE': ['45 copied']}
    for cmd, want in wants.items():
        got = after(s, cmd)
        if got != want:
            problems.append('%s: %r, wanted %r' % (cmd, got, want))
    shown = lines(s)
    if shown[shown.index('> COPY A C') + 2:shown.index('> COPY A C') + 4] != ['> COPY A C', 'Exists']:
        problems.append('COPY A C again: %r' % shown[shown.index('> COPY A C') + 2:][:2])
    k = len(shown) - 1 - shown[::-1].index('> CD %s' % d9)
    if shown[k + 1:k + 2] != ['Too deep']:
        problems.append('the fifth CD: %r' % shown[k + 1:k + 3])
    deep = '/' + '/'.join([d9] * 4)
    k = len(shown) - 1 - shown[::-1].index('> CD')
    if ''.join(shown[k + 1:k + 3]) != '100:' + deep:
        problems.append('CD after Too deep: %r' % shown[k + 1:k + 3])
    for name, want in (('100.A', a), ('100.B', b), ('100.C', a), ('100.F', f),
                       ('100.FF', f), ('100.HH', h), ('100.G', g),
                       ('100.' + deep[1:] + '/HERE', a)):
        if drive(name) != want:
            problems.append('%s: %r' % (name, (drive(name) or '')[:30]))
    if drive('100.H') is not None:
        problems.append('100.H is still there after MV')
    if drive('12.OUT') != g or drive('20.OUT'):
        problems.append('printer or serial port: %r %r' % (len(drive('12.OUT') or ''),
                                                          drive('20.OUT')))
    return s, problems


def t_filer_pages(show):
    """FILER in a directory of 181 entries, more than memory holds at
    once: it shows where it is, n/181, and reads the next part of the
    catalogue when the arrows go past what it holds, both ways."""
    def setup(devices):
        os.makedirs(os.path.join(FILES, '100.MANY'))
        for i in range(181):
            with open(os.path.join(FILES, '100.MANY', 'F%03d' % i), 'w') as f:
                f.write('x' * (i % 7) + '\n')
    keys = ('INCLUDE 100.DOS\nCD MANY\nFILER\n' + '{DOWN}' * 130 + 'p{ENTER}'
            + '{DOWN}' * 50 + 'p{ENTER}{DOWN}' + '{UP}' * 180 + 'q.( done)\n')
    s = run(keys, setup=setup)
    problems = []
    shown = lines(s)[lines(s).index('> FILER') + 1:]
    want = {0: 'F000                  1   1/181', 130: 'F130                  5 131/181',
            131: '100:/MANY', 132: 'F130                  5 131/181',
            182: 'F180                  6 181/181'}
    for i, w in want.items():
        if i >= len(shown) or shown[i] != w:
            problems.append('entry %d: %r, wanted %r' % (i, shown[i:i + 1], w))
    k = shown.index('F180                  6 181/181')
    if shown[k + 1:k + 3] != ['100:/MANY', 'F180                  6 181/181']:
        problems.append('after the last: %r' % shown[k + 1:k + 4])
    tail = [l for l in shown if l.endswith('/181')]
    if tail[-1] != 'F000                  1   1/181' or len(tail) != 1 + 130 + 1 + 50 + 2 + 180:
        problems.append('back up to the first: %r, %d shown' % (tail[-1:], len(tail)))
    return s, problems

def t_cashcalc_open(show):
    """A file with a bad record leaves the flows held as they were (Astra's
    review of 2.3.1: -900 was kept from a file whose next record was too
    long, the earlier flows lost; and of 2.3.2: counts of 1x and 65537 were
    taken as 1); a good file replaces them; in HEX a saved file is still
    decimal, and BASE is HEX again after."""
    keys = ('INCLUDE 100.CASHFLOW\nINCLUDE 100.BUSINESS\nINCLUDE 100.CASHCALC\nCASH\n'
            'E-100\n110\n1\n\nN0\n    O100.BAD1\n N0\n    O100.BAD2\n N0\n    O100.BAD3\n'
            ' N0\n    O100.BAD4\n N0\n    O100.BAD5\n N0\n    O100.BAD6\n N0\n'
            '    O100.BAD7\n N0\n    O100.BAD8\n N0\n    O100.BAD9\n N0\n    O100.ZERO\n N0\n'
            '    O100.GOOD\n N0\n    Q\nHEX\nCASH\nS100.HEXOUT\n Q\nBASE @ DECIMAL .\n'
            'DEPTH . FDEPTH .\n')
    # BAD4 to BAD6, from the review of 2.3.2: 1x and 65537 were read as 1
    s = run(keys, {'100.BAD1': '-900.00,1\n' + '1' * 32 + '\n', '100.BAD2': '-900.00,1\nabc,1\n',
                   '100.BAD3': '-900.00,1\n100.00,0\n', '100.BAD4': '-100.00,1\n10.00,1x\n',
                   '100.BAD5': '-100.00,1\n10.00,65537\n', '100.BAD6': '-100.00,1\n10.00,40000\n',
                   # BAD7, from the review of 2.3.4b: 4294967297 wrapped to 1
                   '100.BAD7': '-100.00,1\n10.00,4294967297\n',
                   # BAD8 and BAD9, from the review of 2.3.4c: an empty or
                   # blank amount was taken as 0; an amount of 0 is one
                   '100.BAD8': '-100.00,1\n,1\n', '100.BAD9': '-100.00,1\n   ,1\n',
                   '100.ZERO': '-100.00,1\n0,1\n110.00,1\n',
                   '100.GOOD': '-200.00,1\n150.00,2\n'})
    seen = [l for l in lines(s) if l.startswith(('NPV', 'Bad record', '2 flows', '3 flows', 'Saved'))]
    want = ['NPV 10.00'] + ['Bad record 2; kept the flows', 'NPV 10.00'] * 9 + [
        '3 flows', 'NPV 10.00', '2 flows', 'NPV 100.00', 'Saved']
    problems = []
    if seen != want:
        problems.append('shown %r' % seen)
    if drive('100.HEXOUT') != '-200.00,1\n150.00,2\n':
        problems.append('100.HEXOUT holds %r' % drive('100.HEXOUT'))
    if after(s, 'BASE @ DECIMAL .') != ['16'] or after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('BASE, stacks: %r %r' % (after(s, 'BASE @ DECIMAL .'),
                                                  after(s, 'DEPTH . FDEPTH .')))
    return s, problems

ASM_EXAMPLES = ['MUL8', 'SUM', 'BITS', 'UPPER', 'SATPASS', 'KEYCODE']


def t_asm_examples(show):
    """Each example in asm/ assembles on the TI-74 to the bytes
    tools/tms7asm.py makes, and does what it says: MUL8 and SUM through
    MCALL, BITS and UPPER as Forth words made by CODE-FILE, SATPASS on
    the display, KEYCODE through the operating system's routines; RUN and
    ROUTINE call code by a name."""
    files = {'100.' + n: open(os.path.join(ASM_SRC, n)).read() for n in ASM_EXAMPLES}
    files['100.BROKEN'] = '  rr r11\n  jmp nowhere\n'
    keys = ('INCLUDE 100.OPCODES\nINCLUDE 100.ASM\nHERE NEXT, 1+ @ U. -3 ALLOT\n'
            'CREATE M8 4 ALLOT  M8 U.\nM8 ASSEMBLE 100.MUL8 .\nM8 4 DUMP\n'
            '200 MREGS C!  150 MREGS 1+ C!  M8 MCALL  MREGS @ .\n'
            '7 MREGS C! 9 MREGS 1+ C!  RUN mul8  MREGS @ .\n'
            'M8 ROUTINE TIMES  12 MREGS C! 12 MREGS 1+ C!  TIMES MREGS @ .\n'
            'CREATE SM 32 ALLOT  SM U.\nSM ASSEMBLE 100.SUM .\nSM 32 DUMP\n'
            ': CSUM-F ( addr u -- sum )  0 -ROT OVER + SWAP ?DO I C@ + LOOP ;\n'
            '16384 MREGS 4 + !  300 MREGS 6 + !  SM MCALL  MREGS @ U. 16384 300 CSUM-F U.\n'
            'HERE 4 + U.\nCODE-FILE BITS 100.BITS\n\' BITS 28 DUMP\n'
            '33825 BITS . -1 BITS . 0 BITS . 1 BITS . 1 2 3 BITS . . .\n'
            'HERE 5 + U.\nCODE-FILE UPPER 100.UPPER\n\' UPPER 74 DUMP\n'
            'S" Hello, TI-74 {z}" PAD SWAP MOVE  7 PAD 16 2DUP UPPER TYPE .\n'
            'HERE MREGS !  LATEST @ MREGS 2 + !  CODE-FILE OOPS 100.BROKEN\n'
            'HERE MREGS @ - . LATEST @ MREGS 2 + @ - . DEPTH .\n'
            'CREATE SP 104 ALLOT  SP U.\nSP ASSEMBLE 100.SATPASS .\nSP 104 DUMP\nSP MCALL DEPTH .\n'
            'CREATE KC 80 ALLOT  KC U.\nKC ASSEMBLE 100.KEYCODE .\nKC 80 DUMP\nKC MCALL\nAz\n'
            'MREGS C@ . DEPTH .\n')
    s = run(keys, files, cycles=12_000_000_000)
    problems = []
    nxt = int(after(s, 'HERE NEXT, 1+ @ U. -3 ALLOT')[0])
    for name, at_cmd, made_cmd, dump_cmd in (
            ('MUL8', 'CREATE M8 4 ALLOT  M8 U.', 'M8 ASSEMBLE 100.MUL8 .', 'M8 4 DUMP'),
            ('SUM', 'CREATE SM 32 ALLOT  SM U.', 'SM ASSEMBLE 100.SUM .', 'SM 32 DUMP'),
            ('BITS', 'HERE 4 + U.', None, "' BITS 28 DUMP"),
            ('UPPER', 'HERE 5 + U.', None, "' UPPER 74 DUMP"),
            ('SATPASS', 'CREATE SP 104 ALLOT  SP U.', 'SP ASSEMBLE 100.SATPASS .', 'SP 104 DUMP'),
            ('KEYCODE', 'CREATE KC 80 ALLOT  KC U.', 'KC ASSEMBLE 100.KEYCODE .', 'KC 80 DUMP')):
        org = int(after(s, at_cmd)[0])
        want = cross(files['100.' + name], org, {'next': str(nxt)})
        got = dumped(s, dump_cmd)[:len(want)]
        if got != want or (made_cmd and after(s, made_cmd) != [str(len(want))]):
            problems.append('%s: %r, tms7asm %r' % (name, got[:12], want[:12]))
    for cmd, want in (('200 MREGS C!  150 MREGS 1+ C!  M8 MCALL  MREGS @ .', '30000'),
                      ('7 MREGS C! 9 MREGS 1+ C!  RUN mul8  MREGS @ .', '63'),
                      ('M8 ROUTINE TIMES  12 MREGS C! 12 MREGS 1+ C!  TIMES MREGS @ .', '144'),
                      ('33825 BITS . -1 BITS . 0 BITS . 1 BITS . 1 2 3 BITS . . .', '4 16 0 1 2 2 1'),
                      ('S" Hello, TI-74 {z}" PAD SWAP MOVE  7 PAD 16 2DUP UPPER TYPE .',
                       'HELLO, TI-74 {Z}7'),
                      ('HERE MREGS @ - . LATEST @ MREGS 2 + @ - . DEPTH .', '0 0 0'),
                      ('SP MCALL DEPTH .', '0'), ('KC MCALL', '7A z'),
                      ('MREGS C@ . DEPTH .', '13 0')):
        if after(s, cmd)[-1:] != [want]:
            problems.append('%s: %r, wanted %r' % (cmd, after(s, cmd), want))
    sums = after(s, '16384 MREGS 4 + !  300 MREGS 6 + !  SM MCALL  MREGS @ U. 16384 300 CSUM-F U.')
    if len(sums) != 1 or len(set(sums[0].split())) != 1:
        problems.append('SUM against CSUM-F: %r' % sums)
    if cgram(s)[:8] != bytes([0, 4, 21, 31, 21, 4, 0, 0]):
        problems.append('SATPASS drew %s' % cgram(s)[:8].hex())
    return s, problems


def asmcode_parts():
    """asm/ASMCODE assembled by tools/tms7asm.py: each routine's bytes up to
    its last instruction, BR @NEXT, which ASM writes as NEXT, instead."""
    a = tms7asm.Assembler({'next': '0'})
    a.read(os.path.join(ASM_SRC, 'ASMCODE'))
    a.assemble()
    used = max(st.addr + len(st.bytes) for st in a.stmts if st.bytes)
    img = bytes(a.image(0, used))
    starts = sorted((a.labels[n], n.upper()) for n in ('prep', 'lookup', 'token'))
    ends = [x for x, _ in starts[1:]] + [len(img)]
    return {n: img[x:e] for (x, n), e in zip(starts, ends)}, img


def t_asmcode(show):
    """The three loops ASM has in machine code are the bytes asm/ASMCODE
    makes, and ASM itself assembles asm/ASMCODE to the same bytes."""
    problems = []
    parts, img = asmcode_parts()
    src = open(os.path.join(ROOT, 'apps', 'ASM')).read()
    for name, code in parts.items():
        m = re.search(r'CODE %s ((?:\s*S" [0-9A-F]+" HEX,)+)\s+NEXT, END-CODE' % name, src)
        carried = bytes.fromhex(''.join(re.findall(r'S" ([0-9A-F]+)"', m.group(1)))) if m else b''
        if code[-3:-2] != b'\x8c' or carried != code[:-3]:
            problems.append('%s: ASM carries %s, asm/ASMCODE makes %s'
                            % (name, carried[:8].hex(), code[:8].hex()))
    files = {'100.ASMCODE': open(os.path.join(ASM_SRC, 'ASMCODE')).read()}
    keys = ('INCLUDE 100.OPCODES\nINCLUDE 100.ASM\nHERE NEXT, 1+ @ U. -3 ALLOT\n'
            'CREATE AC 320 ALLOT  AC U.\nAC ASSEMBLE 100.ASMCODE .\nAC %d DUMP\n' % len(img))
    s = run(keys, files, cycles=12_000_000_000)
    nxt = int(after(s, 'HERE NEXT, 1+ @ U. -3 ALLOT')[0])
    org = int(after(s, 'CREATE AC 320 ALLOT  AC U.')[0])
    want = cross(files['100.ASMCODE'], org, {'next': str(nxt)})
    got = dumped(s, 'AC %d DUMP' % len(img))[:len(want)]
    if got != want or after(s, 'AC ASSEMBLE 100.ASMCODE .') != [str(len(want))]:
        problems.append('ASM made %r, tms7asm %r' % (bytes(got[:8]).hex(), bytes(want[:8]).hex()))
    return s, problems


def t_monitor(show):
    """MONITOR changes, shows, disassembles, calls, fills, copies, finds,
    saves and loads memory, all in hex."""
    keys = ('INCLUDE 100.OPCODES\nINCLUDE 100.DISASM\nINCLUDE 100.MONITOR\n'
            'CREATE BUF 16 ALLOT  BUF 16 0 FILL  HEX BUF U. DECIMAL\nMON\n')
    s = run(keys)
    b = int(after(s, 'CREATE BUF 16 ALLOT  BUF 16 0 FILL  HEX BUF U. DECIMAL')[0], 16)
    B, B7, B15 = '%04X' % b, '%04X' % (b + 7), '%04X' % (b + 15)
    keys += ('M %s\n6C0A{UP}{UP}{DOWN}x' % B + 'D %s\n{DOWN}{UP}x' % B + 'U %s\n\nx' % B +
             'R 0 C8\nR 1 96\nR 10 7F\nR\n\n\n\nG %s\n' % B +
             'F %s %s 55\nD %s\nx' % (B, B7, B) + 'S %s %s 55\n\nx' % (B, B15) +
             'S %s %s 77\n' % (B, B15) +
             'C 4000 %s 8\nD\nx' % B + 'W %s 8 100.SAVED\nF %s %s 0\nL %s 100.SAVED\nD %s\nx' % (B, B, B7, B, B) +
             'DEPTH .\n')
    s = run(keys)
    shown = lines(s)
    rom = open(os.path.join(ROOT, 'build', 'forth74.bin'), 'rb').read()[:8]
    problems = ['missing %r' % w for w in [
        'D U M G R F C S L W: hex', '%s=00 6' % B, '%04X=0A' % (b + 1), '%s=6C' % B,
        '%s 6C 0A 00 00 00 00 00 00' % B, '%04X 00 00 00 00 00 00 00 00' % (b + 8),
        '%s MPY B,A' % B, '%04X RETS' % (b + 1), 'A=C8 B=96 R2=00 R3=00', 'R8=00 R9=00 R10=7F R11=00',
        'A=75 B=30', '%s 55 55 55 55 55 55 55 55' % B, B, '%04X' % (b + 1), 'No more',
        '%s %s' % (B, ' '.join('%02X' % x for x in rom)), '0008 bytes'] if w not in shown]
    if drive('100.SAVED') != rom.hex().upper() + '\n':
        problems.append('100.SAVED holds %r' % drive('100.SAVED'))
    if after(s, 'DEPTH .') != ['0']:
        problems.append('DEPTH %r' % after(s, 'DEPTH .'))
    return s, problems


def eqx_cross(name, t0, n, desc=False):
    """The first n crossings of the equator after t0, going north (or
    south), found from plan13.py's position by halving the time until
    the height above the equator's plane changes sign: [(t, degrees west)]."""
    sat_ = sat(name)
    obs = plan13.Observer(0, 0, 0)
    step = 2 * math.pi / sat_.mm / 48
    z = lambda t: sat_.at(t, obs)['S'][2]
    found = (lambda za, zb: za > 0 >= zb) if desc else (lambda za, zb: za < 0 <= zb)
    out, t, zt = [], t0, z(t0)
    while len(out) < n:
        t2 = t + step
        z2 = z(t2)
        if found(zt, z2):
            a, b, za = t, t2, zt
            for _ in range(50):
                m = (a + b) / 2
                zm = z(m)
                if found(za, zm):
                    b = m
                else:
                    a, za = m, zm
            tc = (a + b) / 2
            s = sat_.at(tc, obs)['S']
            out.append((tc, -math.degrees(math.atan2(s[1], s[0])) % 360))
        t, zt = t2, z2
    return out


def eqx_orbit(name, tc, desc=False):
    """REV_AT_EPOCH and the crossings going north from the epoch to tc,
    counted one by one: a crossing going north starts its orbit."""
    sat_ = sat(name)
    obs = plan13.Observer(0, 0, 0)
    t1 = tc if desc else tc + 1e-6
    a, b = sorted((sat_.de, t1))
    step = 2 * math.pi / sat_.mm / 48
    z = lambda t: sat_.at(t, obs)['S'][2]
    k, t, zt = 0, a, z(a)
    while t < b:
        t2 = min(t + step, b)
        z2 = z(t2)
        k += zt < 0 <= z2
        t, zt = t2, z2
    return int(sat_.rv + (k if t1 >= sat_.de else -k))


EQX_LINE = re.compile(r'^(\d+) (\d\d-\d\d) (\d\d:\d\d:\d\d) (\d+\.\d)W$')
EQX_TRACK = re.compile(r'^\+(\d+) (\d+\.\d)([NS]) (\d+\.\d)W (\d+)km$')


def t_eqx(show):
    """EQX against plan13.py: every crossing's orbit, date, time and
    longitude, the next track and the period from the first two, and the
    track from a crossing, for AO-7 going north for a day and going south,
    the ISS before its epoch and after, a Molniya orbit both ways, and
    QO-100, which has none; then the stacks, after BREAK."""
    cases = [('AO-7', '2026-12-13 00:00', False, 13, 2, 5),
             ('AO-7', '2026-12-13 00:00', True, 3, None, 5),
             ('ISS', '2026-12-09 12:00', False, 3, 1, 2),
             ('ISS', '2026-12-13 06:00', True, 3, 0, 2),
             ('MOLNIYA', '2026-12-13 00:00', False, 3, 0, 30),
             ('MOLNIYA', '2026-12-13 00:00', True, 3, 1, 30)]
    keys, plans = 'INCLUDE 100.EQX\n', []
    for name, utc, desc, n, at, step in cases:
        t0 = plan13.iso_day(utc.replace(' ', 'T') + ':00')
        refs = eqx_cross(name, t0, n + 1, desc)
        per = (refs[1][0] - refs[0][0]) * 1440
        nlines = len(range(0, int(math.ceil(per)), step)) if at is not None else 0
        if at is not None and nlines * step < per - 1e-6:
            nlines += 1
        keys += 'UTC %s\nLOAD %s\n\n%s\n%d TO STEP\nEQX\nxx' % (
            utc, name.lower(), 'DESCENDING' if desc else 'ASCENDING', step)
        for k in range(n):
            keys += 't' + 'x' * nlines if k == at else 'x'
        keys += '{BREAK}'                              # at the crossing after them
        plans.append((name, desc, n, at, step, refs, per, nlines))
    keys += 'LOAD qo\n\nEQX\nx\nDEPTH . FDEPTH .\n'
    s = run(keys, {'100.SATS': SATS})
    problems, shown = [], lines(s)
    starts = [k for k, l in enumerate(shown) if l == '> EQX']
    for (name, desc, n, at, step, refs, per, nlines), k0 in zip(plans, starts):
        label = '%s %s' % (name, 'south' if desc else 'north')
        k1 = next((k for k in range(k0 + 1, len(shown)) if shown[k].startswith('> ')), len(shown))
        got = shown[k0 + 1:k1]
        dl = (refs[1][1] - refs[0][1]) % 360
        want = 'Next track %s deg %s' % ((f_dot(360 - dl, 5), 'east') if dl > 180
                                         else (f_dot(dl, 5), 'west'))
        heads = [l for l in got if l.startswith('Next track') or l.startswith('Period')]
        if len(heads) != 2:
            problems.append('%s: %r' % (label, got[:4]))
            continue
        if not close(float(heads[0].split()[2]), float(want.split()[2]), 0.0015) or \
                heads[0].split()[4] != want.split()[4]:
            problems.append('%s: %r, wanted %r' % (label, heads[0], want))
        pw = 'Period %s min, %s' % (f_dot(per, 6), 'descending' if desc else 'ascending')
        if not close(float(heads[1].split()[1]), per, 0.0015) or heads[1].split()[3] != pw.split()[3]:
            problems.append('%s: %r, wanted %r' % (label, heads[1], pw))
        xs = [l for l in got if EQX_LINE.match(l)]
        if len(xs) != n:
            problems.append('%s: %d crossings shown, wanted %d: %r' % (label, len(xs), n, got))
        for line, (tc, west) in zip(xs, refs):
            orb, md, hms_, w = EQX_LINE.match(line).groups()
            near = [plan13.fmt_time(tc + d / 86400) for d in (0, -1, 1)]
            if int(orb) != eqx_orbit(name, tc, desc) or \
                    not any(x[5:10] == md and x[11:] == hms_ for x in near) or \
                    abs((float(w) - west + 180) % 360 - 180) > 0.11:
                problems.append('%s: %r, wanted %d %s %.2fW' % (label, line, eqx_orbit(name, tc, desc),
                                                                 near[0], west))
        tr = [l for l in got if EQX_TRACK.match(l)]
        if at is not None:
            if len(tr) != nlines:
                problems.append('%s: %d track lines, wanted %d' % (label, len(tr), nlines))
            sat_, obs = sat(name), plan13.Observer(0, 0, 0)
            for line in tr:
                m, lat, ns, w, h = EQX_TRACK.match(line).groups()
                r = sat_.at(refs[at][0] + int(m) / 1440, obs)
                lat = float(lat) * (1 if ns == 'N' else -1)
                if not (close(lat, r['lat'], 0.11) and abs((float(w) + r['lon'] + 180) % 360 - 180) <= 0.11
                        and close(int(h), r['alt'], 1.01)):
                    problems.append('%s track: %r, wanted %.2f %.2fW %.1fkm'
                                    % (label, line, r['lat'], -r['lon'] % 360, r['alt']))
            if [int(EQX_TRACK.match(l).group(1)) for l in tr] != [step * k for k in range(len(tr))]:
                problems.append('%s track minutes: %r' % (label, tr))
    if 'Equatorial: no crossings' not in shown:
        problems.append('QO-100 shows %r' % after(s, 'EQX')[-3:])
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks at the end: %r' % after(s, 'DEPTH . FDEPTH .'))
    clock = run('INCLUDE 100.EQX\nUNUSED .\nINCLUDE 100.SATTIME\nNOW UTC 2026-12-14 12:00:00\n'
                'NOW F- DAY F* FROUND F>S .\nUNUSED .\nDEPTH . FDEPTH .\n', {'100.SATS': SATS})
    cl = lines(clock)
    free = [cl[k + 1] for k, l in enumerate(cl) if l == '> UNUSED .']
    if after(clock, 'INCLUDE 100.SATTIME') != ['12:00:00'] or \
            after(clock, 'NOW F- DAY F* FROUND F>S .') != ['0'] or \
            len(free) != 2 or free[0] != free[1] or \
            after(clock, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('SATTIME with EQX: %r' % lines(clock)[-8:])
    return s, problems


MEALS = '''20261209,TOAST,1,200
20261210,EGGS,2,180
20261215,OATMEAL,1,150
20261215,QUICK,1,600
20261216,BANANA,1,105
20251216,CAKE,1,400
'''
FOODS = 'OATMEAL,150\nBANANA,105\nOAT MILK,120\n'
WORKOUTS = '20261216,RUN,30,5,350\n20261215,WALK,20,0,100\n'


def in_order(shown, want):
    """The first of want not shown after the ones before it, or None."""
    k = 0
    for w in want:
        k = next((i for i in range(k, len(shown)) if shown[i] == w), None)
        if k is None:
            return w
    return None


def t_foodlog(show):
    """FOODLOG: the date and goal set, a usual food passed over and the next
    taken, a new food asked its calories and kept, an entry taken back; today
    with EXLOG's exercise added back, the week's days and average, today's
    entries; the files as written; and with RTC, the clock's date."""
    keys = ('INCLUDE 100.FOODLOG\nFOOD\nS20261216\n1800\naoat\nx\n2\napizza\n285\n\na-40\n'
            'txxwxxxxxxxxlxxxxx')
    s = run(keys + '\nDEPTH . FDEPTH .\n', {'100.MEALS': MEALS, '100.FOODS': FOODS,
                                            '100.EXERCISE': WORKOUTS})
    problems = []
    miss = in_order(lines(s), [
        'OATMEAL 150 ?', 'OAT MILK 120 ?', 'Food: A T W L S F X 345/1800',
        'Food: A T W L S F X 630/1800', 'Food: A T W L S F X 590/1800',
        'Eaten 590 kcal, exercise 350', '1560 left of 1800',
        'Wed 590 kcal', 'Tue 750 kcal', 'Mon 0 kcal', 'Sun 0 kcal', 'Sat 0 kcal', 'Fri 0 kcal',
        'Thu 180 kcal', 'Average 506 kcal, 3 days',
        'BANANA 1 105', 'OAT MILK 2 240', 'PIZZA 1 285', 'QUICK 1 -40'])
    if miss:
        problems.append('never showed %r (in order)' % miss)
    if drive('100.MEALS') != MEALS + '20261216,OAT MILK,2,240\n20261216,PIZZA,1,285\n20261216,QUICK,1,-40\n':
        problems.append('100.MEALS: %r' % drive('100.MEALS'))
    if drive('100.FOODS') != FOODS + 'PIZZA,285\n':
        problems.append('100.FOODS: %r' % drive('100.FOODS'))
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks: %r' % after(s, 'DEPTH . FDEPTH .'))
    run('INCLUDE 100.RTC\nINCLUDE 100.FOODLOG\nFOOD\na300\nx\n')
    if drive('100.MEALS') != '20261214,QUICK,1,300\n':
        problems.append('with RTC, 100.MEALS: %r' % drive('100.MEALS'))
    return s, problems


EXERCISE = '''20261209,RUN,30,5,400
20261211,SWIM,40,1.5,370
20261214,WALK,60,5,280
20261216,WALK,20,1.5,93
'''


def t_exlog(show):
    """EXLOG: the date, weight and goal set; the first list of activities
    made, one taken from it, a new one asked its MET and kept; the calories
    from MET x 3.5 x kg / 200 a minute; today, the week's days and minutes
    against the goal, today's entries; the files as written; in pounds."""
    keys = ('INCLUDE 100.EXLOG\nEXERCISE\nS20261216\n80\n150\naru\n\n30\n5.2\nabike\n7\n45\n\n'
            'atenn\n\n60\n\ntxwxxxxxxxxlxxxxx')
    s = run(keys + '\nDEPTH . FDEPTH .\n', {'100.EXERCISE': EXERCISE})
    problems = []
    miss = in_order(lines(s), [
        'Weight (kg) 70? _', "Week's goal (min) 150? _", 'RUN 9.8 ?', 'MET? _', 'TENNIS 7.3 ?',
        'Today 155 min 6.7 km 1559 kcal', 'Wed 155 min 1559 kcal', 'Tue 0 min 0 kcal',
        'Mon 60 min 280 kcal', 'Sun 0 min 0 kcal', 'Sat 0 min 0 kcal', 'Fri 40 min 370 kcal',
        'Thu 0 min 0 kcal', 'Week 255 min, goal 150',
        'WALK 20 1.5 93', 'RUN 30 5.2 412', 'BIKE 45 0 441', 'TENNIS 60 0 613'])
    if miss:
        problems.append('never showed %r (in order)' % miss)
    if drive('100.EXERCISE') != EXERCISE + ('20261216,RUN,30,5.2,412\n20261216,BIKE,45,0,441\n'
                                           '20261216,TENNIS,60,0,613\n'):
        problems.append('100.EXERCISE: %r' % drive('100.EXERCISE'))
    if drive('100.ACTS') != ('WALK,3.5\nBRISK WALK,4.3\nRUN,9.8\nCYCLE,7.5\nSWIM,5.8\nROWING,7\n'
                             'ELLIPTICAL,5\nWEIGHTS,3.5\nYOGA,2.5\nHIKE,6\nTENNIS,7.3\nGOLF,4.3\nBIKE,7\n'):
        problems.append('100.ACTS: %r' % drive('100.ACTS'))
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks: %r' % after(s, 'DEPTH . FDEPTH .'))
    lb = run('INCLUDE 100.EXLOG\nLB EXERCISE\nS20261216\n176\n\naru\n\n30\n\nx\n')
    if 'Weight (lb) 70? _' not in lines(lb) or drive('100.EXERCISE') != '20261216,RUN,30,0,411\n':
        problems.append('in pounds: %r' % drive('100.EXERCISE'))
    return s, problems


BODY = '''20261201,W,85.0
20261203,W,84.0
20261205,W,83.6
20261205,R,60
20261206,Z,7.0
20261206,B,128/84
20261210,W,83.0
20261210,R,58
20261212,Z,6.5
20261212,B,124/80
20261214,W,82.6
'''


def t_bodylog(show):
    """BODYLOG: the date and height set; a weight, a pulse, hours of sleep
    and a pressure logged, a bad weight and a pressure without / asked
    again; the averages of the last seven days beside the seven before,
    and the BMI; the weights listed; the file as written; in pounds."""
    keys = ('INCLUDE 100.BODYLOG\nUNUSED .\nBODY\ns20261216\n180\nwabc\n82.2\nr56\nz7.5\nb120\n120/78\n'
            'axxxxxlwxxxxxxx')
    s = run(keys + '\nDEPTH . FDEPTH .\n', {'100.BODY': BODY})
    problems = []
    miss = in_order(lines(s), [
        'Height (cm) 0? _', 'Weight (kg)? abc_', 'Weight (kg)? _', 'Pressure (120/80)? 120_',
        'Pressure (120/80)? _', 'Weight 82.6 kg, was 83.8', 'BMI 25.5', 'Pulse 57, was 60',
        'Sleep 7.0 h, was 7.0', 'Pressure 122/79, was 128/84', 'List: W R Z B?',
        '12-01 85.0', '12-03 84.0', '12-05 83.6', '12-10 83.0', '12-14 82.6', '12-16 82.2'])
    if miss:
        problems.append('never showed %r (in order)' % miss)
    if drive('100.BODY') != BODY + '20261216,W,82.2\n20261216,R,56\n20261216,Z,7.5\n20261216,B,120/78\n':
        problems.append('100.BODY: %r' % drive('100.BODY'))
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks: %r' % after(s, 'DEPTH . FDEPTH .'))
    lb = run('INCLUDE 100.BODYLOG\nLB BODY\ns20261216\n70\nw180\naxxx\n')
    if 'Weight 180.0 lb' not in lines(lb) or 'BMI 25.8' not in lines(lb):
        problems.append('in pounds: %r' % lines(lb)[-6:])
    return s, problems


def hms_text(s):
    """Seconds as FITCALC shows them: h:mm:ss, or m:ss under an hour."""
    s = int(round(s))
    h, m, sec = s // 3600, s // 60 % 60, s % 60
    return '%d:%02d:%02d' % (h, m, sec) if h else '%d:%02d' % (m, sec)


def t_fitcalc(show):
    """FITCALC: each calculator against the published formulas worked out
    here: BMI and its class, Mifflin-St Jeor and an activity factor, the
    Karvonen zones from 208 - 0.7 x age, pace and speed, Riegel's race time,
    Epley's and Brzycki's one-rep maxes, Cooper's VO2max and the US Navy's
    body fat; then BMI and pace in pounds, inches and miles."""
    keys = ('INCLUDE 100.FITCALC\nFIT\nb80\n180\nxem\n35\n\n\n3\nxh\n60\nxxxxxxp10\n50:00\nxr\n\n\n'
            '21.0975\nxm100\n5\nxv2800\nxff\n\n40\n90\n100\nxX\nDEPTH . FDEPTH .\n')
    s = run(keys)
    mx, rest = 208 - 0.7 * 35, 60
    zones = ['Zone %d %d-%d%% %d-%d' % (k, 40 + 10 * k, 50 + 10 * k,
                                       round(rest + (0.4 + 0.1 * k) * (mx - rest)),
                                       round(rest + (0.5 + 0.1 * k) * (mx - rest))) for k in range(1, 6)]
    t2 = 3000 * (21.0975 / 10) ** 1.06
    i = lambda cm: cm / 2.54
    fat = 163.205 * math.log10(i(90 + 100 - 40)) - 97.684 * math.log10(i(180)) - 78.387
    want = ['BMI %.1f, normal' % (80 / 1.8 ** 2),
            'BMR 1755, day %d kcal' % round(1755 * 1.55), 'Max 184, rest 60 (Karvonen)'] + zones + [
            '5:00 /km, 12.0 km/h', 'Time %s, %s /km' % (hms_text(t2), hms_text(t2 / 21.0975)),
            '1RM %.1f Epley, %.1f Brzycki' % (100 * (1 + 5 / 30), 100 * 36 / 32),
            'VO2max %.1f ml/kg/min' % ((2800 - 504.9) / 44.73), 'Body fat %.1f%%' % fat]
    problems = []
    miss = in_order(lines(s), want)
    if miss:
        problems.append('never showed %r (in order)' % miss)
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks: %r' % after(s, 'DEPTH . FDEPTH .'))
    lb = run('INCLUDE 100.FITCALC\nLB FIT\nb176\n70\nxp6.2\n50:00\nxX\n')
    kg, m = 176 * 0.45359237, 70 * 2.54 / 100
    miss = in_order(lines(lb), ['Weight (lb) 70? _', 'BMI %.1f, overweight' % (kg / m / m),
                                '%s /mi, %.1f mi/h' % (hms_text(3000 / 6.2), 6.2 / 3000 * 3600)])
    if miss:
        problems.append('in pounds, never showed %r' % miss)
    return s, problems


def t_interval(show):
    """INTERVAL: rounds of work and rest counted down second by second; a
    key pausing the count; the pulse from 15 seconds; box breathing until a
    key; the stopwatch's laps and its end; the values kept for next time."""
    pk = lambda c: '{KEY:%s}' % c                       # a key a poll sees
    s = run('INCLUDE 100.INTERVAL\nTIMER\ni5\n3\n2\nx' + 'p18\nx' + 'b' + pk('x') + 's' + pk('a') + pk('b')
            + pk('\r') + 'x' + 'i\n\n1\n' + pk('q') + 'x' + 'xX' + 'DEPTH . FDEPTH .\n', cycles=30_000_000_000)
    problems = []
    # the stopwatch times the keys, which come later through TI's keyboard
    # scan than through the model's
    stopped = 'Stopped 0:00.%d, 2 laps' % (6 if session.real_os() else 3)
    want = ['Ready 3', 'Ready 2', 'Ready 1'] + ['WORK 1/2   0:0%d' % k for k in range(5, 0, -1)] + \
           ['REST 1/2   0:0%d' % k for k in range(3, 0, -1)] + ['WORK 2/2   0:0%d' % k for k in range(5, 0, -1)] + \
           ['Done: 2 rounds, 0:13', 'Find your pulse 3', 'Count the beats 15', 'Count the beats 1',
            'Stop! Beats? 18_', 'Pulse 72 a minute', 'Breathe in 4', 'Time 0:00', stopped,
            'Work (s) 5? _', 'Rest (s) 3? _', 'Rounds 2? _', 'Ready 3', 'Paused: a key goes on', 'Ready 2',
            'WORK 1/1   0:05', 'WORK 1/1   0:01', 'Done: 1 round, 0:05']
    miss = in_order(lines(s), want)
    if miss:
        problems.append('never showed %r (in order)' % miss)
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks: %r' % after(s, 'DEPTH . FDEPTH .'))
    return s, problems


import vaultref

PASS1, PASS2 = 'correct horse battery staple', 'tr0mbone ivy glacier lamp'


def vault_code():
    """asm/SPECK assembled: CIPHER and EXPAND, each without its BR @NEXT."""
    a = tms7asm.Assembler({'next': '0'})
    a.read(os.path.join(ASM_SRC, 'SPECK'))
    a.assemble()
    used = max(st.addr + len(st.bytes) for st in a.stmts if st.bytes)
    img = bytes(a.image(0, used))
    c, e = a.labels['cipher'], a.labels['expand']
    return {'CIPHER': img[c:e][:-3], 'EXPAND': img[e:][:-3]}, img[c:e][-3:] + img[e:][-3:]


def t_vault(show):
    """VAULT: CIPHER and EXPAND give the Speck paper's vector and are the bytes
    of asm/SPECK; a vault made (a passphrase typed differently first), sites
    added, one with a password made up, one changed, one deleted, found and
    shown; its files read by tests/vaultref.py; a wrong passphrase refused;
    the passphrase changed; a vault made in Python opened; memory wiped."""
    problems = []
    code, ends = vault_code()
    src = open(os.path.join(ROOT, 'apps', 'VAULT')).read()
    for name, want in code.items():
        m = re.search(r'CODE %s ((?:\s*S" [0-9A-F]+" HEX,)+)\s+NEXT, END-CODE' % name, src)
        got = bytes.fromhex(''.join(re.findall(r'S" ([0-9A-F]+)"', m.group(1)))) if m else b''
        if got != want:
            problems.append('%s: VAULT carries %s, asm/SPECK makes %s' % (name, got[:8].hex(), want[:8].hex()))
    if ends != b'\x8c\x00\x00' * 2:
        problems.append('asm/SPECK words do not end with BR @NEXT')
    keys = ('INCLUDE 100.VAULT\nHEX 1B1A1918. K16 2! 13121110. K16 4 + 2!\n'
            '0B0A0908. K16 8 + 2! 03020100. K16 0C + 2!\nK16 KEY! 3B726574. BLK 2! 7475432D. BLK 4 + 2!\n'
            'E BLK 2@ U. U. BLK 4 + 2@ U. U. DECIMAL\n'
            'VAULT\n%s\ncorrect horse\nx%s\n%s\n' % (PASS1, PASS1, PASS1) +
            'aamazon\npaul@example.com\nhunter2\nabank\npstoetzer\n\n20\nqwertyuiop\nx'
            'aebay\nn8hm\nebaypass\naamazon\npaul\nhunter3\ndebay\ny'
            'fa\n\nxxx' 'x\n: Z? 0 208 0 DO KS I + C@ OR LOOP PASS$ 1+ C@ OR . ; Z?\nVAULT\nwrong\nx'
            'VAULT\n%s\np%s\n%s\nxx\nDEPTH . FDEPTH .\n' % (PASS1, PASS2, PASS2))
    s = run(keys, cycles=40_000_000_000)
    shown = lines(s)
    if 'E BLK 2@ U. U. BLK 4 + 2@ U. U. DECIMAL' in [l[2:] for l in shown] and \
            after(s, 'E BLK 2@ U. U. BLK 4 + 2@ U. U. DECIMAL') != ['8C6F A548 454E 28B']:
        problems.append('the vector: %r' % after(s, 'E BLK 2@ U. U. BLK 4 + 2@ U. U. DECIMAL'))
    made = [m.group(1) for m in (re.match(r'^Pass ([a-zA-Z0-9!#$%&*+\-=?@^_]{20})$', l) for l in shown) if m]
    if any('horse' in l or 'ivy' in l for l in shown if not l.startswith('> ')):
        problems.append('a passphrase was shown')
    miss = in_order(shown, ['New passphrase? *************_', 'Not the same', 'Working...',
                            'Type at random, then ENTER', 'Delete EBAY: Y?', 'AMAZON ?', 'User paul',
                            'Pass hunter3', 'BANK ?', 'Wrong passphrase', 'Changed'])
    if miss:
        problems.append('never showed %r (in order)' % miss)
    if after(s, ': Z? 0 208 0 DO KS I + C@ OR LOOP PASS$ 1+ C@ OR . ; Z?') != ['0']:
        problems.append('not wiped: %r' % after(s, ': Z? 0 208 0 DO KS I + C@ OR LOOP PASS$ 1+ C@ OR . ; Z?'))
    key, recs = drive('100.PASSKEY') or '', drive('100.PASSWORD') or ''
    if vaultref.read(key, recs, PASS1.encode()) is not None:
        problems.append('the old passphrase still opens the vault')
    got = vaultref.read(key, recs, PASS2.encode()) if key else None
    if not got or set(got) != {'AMAZON', 'BANK'} or got['AMAZON'] != ('paul', 'hunter3') or \
            got['BANK'][0] != 'pstoetzer' or [got['BANK'][1]] != made or \
            not re.fullmatch(r'[a-zA-Z0-9!#$%&*+\-=?@^_]{20}', got['BANK'][1]):
        problems.append('the files hold %r (made %r)' % (got, made))
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks: %r' % after(s, 'DEPTH . FDEPTH .'))
    dk = bytes(range(100, 116))
    files = {'100.PASSKEY': vaultref.keyfile(b'open sesame', bytes(range(8)), dk) + '\n',
             '100.PASSWORD': vaultref.record(dk, 'GITHUB', 'prstoetzer', 'x9$Lq!w2', b'\xde\xad\xbe\xef') + '\n'}
    py = run('INCLUDE 100.VAULT\nVAULT\nopen sesame\nfgit\n\nxxx', files, cycles=20_000_000_000)
    if in_order(lines(py), ['GITHUB ?', 'User prstoetzer', 'Pass x9$Lq!w2']):
        problems.append('a vault made in Python: %r' % lines(py)[-6:])
    return s, problems


import minimufref


def grid_ll(g):
    """A grid square's middle: (latitude, longitude east), as SATTRACK takes it."""
    g = g.upper()
    sub, off = (g[4:6], 0.5) if len(g) >= 6 else ('LL', 1.0)
    lon = (ord(g[0]) - 65) * 20 + int(g[2]) * 2 - 180 + (ord(sub[0]) - 65 + off) / 12
    lat = (ord(g[1]) - 65) * 10 + int(g[3]) - 90 + (ord(sub[1]) - 65 + off) / 24
    return lat, lon


def t_minimuf(show):
    """MINIMUF against tests/minimufref.py (Mills's C of MINIMUF 3.5): the
    path's length and bearing, and the MUF of every hour, for a short path
    between grid squares, a long one from latitudes and longitudes in the
    other hemisphere with the flux given, and one across the poles' night."""
    cases = [('FM18LV', 'IO91WM', 12, 16, '120', None),
             ('38.9 -77.0', '-33.9 151.2', 6, 21, 'F150', None),
             ('KP20', 'FN31', 1, 5, '40', None)]
    keys = 'INCLUDE 100.MINIMUF\n'
    for a, b, m, d, sun, _ in cases:
        keys += 'MUF\n%s\n%s\n%d %d\n%s\n' % (a, b, m, d, sun) + 'x' * 6
    s = run(keys + 'DEPTH . FDEPTH .\n', cycles=60_000_000_000)
    problems, shown = [], lines(s)
    paths = [k for k, l in enumerate(shown) if l.startswith('Path ')]
    if len(paths) != len(cases):
        return s, ['%d paths shown: %r' % (len(paths), shown[-12:])]
    for (a, b, m, d, sun, _), k in zip(cases, paths):
        la = [float(x) for x in a.split()] if ' ' in a else list(grid_ll(a))
        lb = [float(x) for x in b.split()] if ' ' in b else list(grid_ll(b))
        r = math.radians
        l1, w1, l2, w2 = r(la[0]), -r(la[1]), r(lb[0]), -r(lb[1])
        ssn = minimufref.spots(float(sun[1:])) if sun[0] == 'F' else float(sun)
        dist = math.acos(math.sin(l1) * math.sin(l2) + math.cos(l1) * math.cos(l2) * math.cos(w2 - w1))
        dl = w1 - w2
        brg = math.degrees(math.atan2(math.sin(dl) * math.cos(l2), math.cos(l1) * math.sin(l2) -
                                      math.sin(l1) * math.cos(l2) * math.cos(dl))) % 360
        got = re.match(r'Path (\d+) km, bearing (\d+)$', shown[k])
        if not got or abs(int(got.group(1)) - dist * 6371) > 1.01 or abs((int(got.group(2)) - brg + 180) % 360 - 180) > 1.01:
            problems.append('%s to %s: %r, wanted %d km, %d' % (a, b, shown[k], dist * 6371, brg))
        table = ' '.join(shown[k + 1:k + 7])
        vals = re.findall(r'(\d\d) +(\d+\.\d)', table)
        if [int(h) for h, _ in vals] != list(range(24)):
            problems.append('%s to %s: hours %r' % (a, b, table))
            continue
        for h, v in vals:
            want = minimufref.minimuf(ssn, m, d, int(h), l1, w1, l2, w2)
            if abs(float(v) - want) > 0.051:
                problems.append('%s to %s at %s: %s MHz, wanted %.2f' % (a, b, h, v, want))
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks: %r' % after(s, 'DEPTH . FDEPTH .'))
    return s, problems


def mem(s):
    return s.t.m.mem if hasattr(s.t, 'm') else s.t.mem


def orb_points(name, t0):
    """ORBVIEW's 35 points for an orbit from t0, from plan13.py: latitude and
    longitude east in tenths of a degree, at even steps of the nodal period."""
    sat_ = sat(name)
    obs = plan13.Observer(0, 0, 0)
    per = 2 * math.pi / (sat_.mm + sat_.wd)
    out = []
    for k in range(35):
        r = sat_.at(t0 + k * per / 35, obs)
        out.append((r['lat'] * 10, (r['lon'] + 180) % 360 * 10 - 1800))
    return out


def orb_shape(name, t0):
    """SHAPE's first height (km) and speed (km/s), and the dots it draws:
    for each the dots it may round to, and the Earth's disc."""
    sat_ = sat(name)
    T = t0 - sat_.de
    dt = sat_.dc * T / 2
    m = (sat_.ma + sat_.mm * T * (1 - 3 * dt)) % (2 * math.pi)
    e, a = sat_.ec, (2.975536354E15 / sat_.mm ** 2) ** (1 / 3)
    E = m
    for _ in range(50):
        E -= (E - e * math.sin(E) - m) / (1 - e * math.cos(E))
    r = a * (1 - e * math.cos(E))
    v = math.sqrt(398600.4418 * (2 / r - 1 / a))
    b = a * math.sqrt(1 - e * e)
    S = min(33 / (2 * a), 6 / (2 * b))
    rnd = lambda x: {round(x - 1e-9), round(x + 1e-9)}
    dots = []
    for i in range(48):
        c, s_ = math.cos(2 * math.pi * i / 48), math.sin(2 * math.pi * i / 48)
        dots.append({(x, y) for x in rnd(17 + a * c * S) for y in rnd(3 - b * s_ * S)})
    fx = round(17 + a * e * S)
    rr = (6378.137 * S) ** 2
    disc = {(fx + i, 3 + j) for i in range(-4, 5) for j in range(-4, 5) if i * i + j * j <= rr}
    return r - 6378.137, v, dots, disc


def lit(s):
    """The dots of characters 0 to 6 of the display, as (x, y)."""
    cg = cgram(s)
    return {(c, r) for c in range(35) for r in range(7) if cg[c // 5 * 8 + r] & (16 >> c % 5)}


ORB_LOAD = 'INCLUDE 100.LCD\nINCLUDE 100.CANVAS\nINCLUDE 100.ORBVIEW\nUNUSED .\nPTS .\nUTC 2026-12-13 15:30\n'


def t_orbview(show):
    """ORBVIEW against plan13.py: MAP's 35 points of an orbit of the ISS
    (worked out the quick way, for a nearly round orbit) and of a Molniya
    orbit (point by point), each to 0.2 degrees, the map they draw and
    the satellite's first time and place; SHAPE's height and speed, and
    the ellipse and the Earth it draws, for both; then the stacks."""
    t0 = plan13.iso_day('2026-12-13T15:30:00')
    problems = []
    fmt = lambda v, p, m: '%d.%d%s' % (abs(v) // 10, abs(v) % 10, p if v >= 0 else m)
    for name in ('ISS', 'MOLNIYA'):
        s = run(ORB_LOAD + 'LOAD %s\n\nMAP\n{KEY:\r}DEPTH . FDEPTH .\n' % name.lower(),
                {'100.SATS': SATS}, cycles=1_500_000_000)
        shown = lines(s)
        free, pts = after(s, 'UNUSED .'), after(s, 'PTS .')
        if not pts or after(s, 'DEPTH . FDEPTH .') != ['0 0']:
            problems.append('%s MAP: %r' % (name, shown[-6:]))
            continue
        if int(free[0]) < 150:
            problems.append('only %s bytes free after loading' % free[0])
        raw = bytes(mem(s)[int(pts[0]):int(pts[0]) + 140])
        got = [(int.from_bytes(raw[4 * i + 2:4 * i + 4], 'big', signed=True),
                int.from_bytes(raw[4 * i:4 * i + 2], 'big', signed=True)) for i in range(35)]
        ref = orb_points(name, t0)
        bad = [(i, g, (round(r[0]), round(r[1]))) for i, (g, r) in enumerate(zip(got, ref))
               if abs(g[0] - r[0]) > 2.01 or abs((g[1] - r[1] + 1800) % 3600 - 1800) > 2.01]
        if bad:
            problems.append('%s: points %r' % (name, bad[:3]))
        want = {(min((lon + 1800) * 35 // 3600, 34),
                 next((y for y, lim in enumerate((750, 450, 150, -150, -450, -750)) if lat > lim), 6))
                for lat, lon in got}
        if lit(s) != want:
            problems.append('%s: the map has %r more, %r fewer' % (name, sorted(lit(s) - want), sorted(want - lit(s))))
        text = '15:30:00 %s %s' % (fmt(got[0][0], 'N', 'S'), fmt(got[0][1], 'E', 'W'))
        if not any(text in l for l in shown):
            problems.append('%s: MAP never showed %r' % (name, text))
        s = run(ORB_LOAD + 'LOAD %s\n\nSHAPE\n{KEY:\r}DEPTH . FDEPTH .\n' % name.lower(),
                {'100.SATS': SATS}, cycles=1_500_000_000)
        shown = lines(s)
        h, v, ell, disc = orb_shape(name, t0)
        said = [l for l in shown if ' km/s' in l]
        m = re.search(r'(\d+) km (\d+\.\d\d) km/s', said[-1]) if said else None
        if not m or abs(int(m.group(1)) - h) > 1.01 or abs(float(m.group(2)) - v) > 0.0101:
            problems.append('%s: SHAPE showed %r, not %d km %.2f km/s' % (name, said[-1:], h, v))
        dots = lit(s)
        lack = [i for i, cand in enumerate(ell) if not cand & dots]
        extra = dots - set().union(*ell) - disc
        if lack or extra or disc - dots:
            problems.append('%s: SHAPE lacks points %r, drew %r more, %r fewer of the Earth'
                            % (name, lack[:4], sorted(extra), sorted(disc - dots)))
        if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
            problems.append('%s SHAPE: stacks %r' % (name, after(s, 'DEPTH . FDEPTH .')))
    return s, problems


def yx(y, x, tag=''):
    """A calculator's line: Y at the left and X at the right, in 30 columns."""
    tail = 'X=' + x + (' ' + tag if tag else '')
    return 'Y=' + y + ' ' * (28 - len(y) - len(tail)) + tail


def t_scicalc(show):
    """SCICALC: + at once on what is typed, a line of commands, ENTER alone
    copying X, the four ways of showing numbers, exact sines at quarter
    turns in degrees and grads, +/- in a number and its exponent, the
    arrows and CLR, the memories, LASTX, % and %CH, R>P and >HMS, the
    whole-number functions, three errors that leave the stack as it was,
    and HELP; then the stacks, after BREAK."""
    keys = ('INCLUDE 100.SCICALC\nCALC\nclear\n2\n3+30 sin\n\nfix 4\n12346\nsci 3\neng 2\nstd\n'
            '180 sin\n90 cos\ngrad 100 sin\nrad pi 2 / sin\ndeg\n1e5{+/-}\n\n5{+/-}\n'
            'clear\n1\n2\n3\n{UP}{DOWN}{LEFT}{CLR}{DOWN}clear\n7 sto 3 clear rcl 3\n2 sq lastx\n'
            '200 15 %\n50 75 %ch\n4 3 r>p\n1.5 >hms\n1.3 hms>\n5 !\n10 3 ncr\n10 3 npr\n'
            '-17 5 mod\n1 3 /foo\nx-1 sqrt\nx1 0 /x2 sto x\nxhelp\nxxxxxxxxxx{BREAK}DEPTH . FDEPTH .\n')
    s = run(keys, cycles=20_000_000_000)
    want = [yx('0', '0'), yx('0', '2'), yx('0', '5'), yx('5', '0.5'), yx('0.5', '0.5'),
            yx('0.5000', '0.5000'), yx('0.5000', '12346.0000'), yx('5.000E-1', '1.235E4'),
            yx('500E-3', '12.3E3'), yx('0.5', '12346'), yx('12346', '0'), yx('0', '0'), yx('0', '1'),
            yx('1', '1.57079632679'), yx('1', '1'), yx('1', '1E-5'), yx('1E-5', '1E-5'), yx('1E-5', '-5'),
            yx('2', '3'), yx('3', '2'), yx('1', '3'), yx('0', '1'), yx('0', '0'), yx('2', '0'),
            yx('0', '7'), yx('4', '2'), yx('200', '30'), yx('50', '50'), yx('53.1301023542', '5'),
            yx('5', '1.3'), yx('1.3', '1.5'), yx('1.5', '120'), yx('120', '120'), yx('120', '720'),
            yx('720', '3'), yx('3', '0.333333333333'), 'What is foo?', yx('3', '0.333333333333'),
            'Bad argument', yx('3', '0.333333333333'), 'Divide by 0', 'Give 0 to 9 after it',
            yx('3', '0.333333333333'), '+ - * / ^ SQ SQRT INV NEG ABS', 'STD HELP']
    problems = []
    shown = [l for l in lines(s) if not l.endswith('_')]
    miss = in_order(shown, want)
    if miss:
        problems.append('never showed %r (in order)' % miss)
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks: %r' % after(s, 'DEPTH . FDEPTH .'))
    return s, problems


def t_progcalc(show):
    """PROGCALC: hex digits and AND, decimal signed and not, the word size
    masking the stack, a number with $ before it, bytes reversed, binary
    with leading zeros, a shift by X places, a division and a division by
    0, an unknown word, % and 'A, rotates through the top bit, ASR in both
    modes (the top bit copied in each), bits set and cleared and counted,
    and BITS; then the stacks."""
    keys = ('INCLUDE 100.PROGCALC\nPROG\nclear hex 16bit unsigned\n1a2f\nff and\ndec\n-1\nsigned\n'
            'unsigned\nhex 8bit\n$1234\n32bit\n$12345678 swab\nbin 16bit\n%1010 1 shl\n'
            'hex 100 7 /\n3 0 /xfoo\nx%11 dec \'A\nhex 8000 rl\n1 rr\n8000 asr\nsigned 8000 asr\n'
            'unsigned 0 7 setb 3 setb\n7 clrb #b\n1234 bits\nxxxx{BREAK}DEPTH . FDEPTH .\n')
    s = run(keys, cycles=20_000_000_000)
    want = [yx('0000', '1A2F', 'h'), yx('0000', '002F', 'h'), yx('0', '47', 'd'), yx('47', '65535', 'd'),
            yx('47', '-1', 'd'), yx('47', '65535', 'd'), yx('2F', 'FF', 'h'), yx('FF', '34', 'h'),
            yx('000000FF', '00000034', 'h'), yx('00000034', '78563412', 'h'), 'X=0011010000010010 b',
            'X=0000000000010100 b', yx('0014', '0024', 'h'), 'Divide by 0', 'What is foo?',
            yx('3', '65', 'd'), yx('0041', '0001', 'h'), yx('0001', '8000', 'h'),
            yx('8000', 'C000', 'h'), yx('C000', 'C000', 'h'), yx('C000', '0088', 'h'),
            yx('C000', '0001', 'h'), 'd=4660  h=1234', "o=011064", 'b15-0 0001 0010 0011 0100']
    problems = []
    shown = [l for l in lines(s) if not l.endswith('_')]
    miss = in_order(shown, want)
    if miss:
        problems.append('never showed %r (in order)' % miss)
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks: %r' % after(s, 'DEPTH . FDEPTH .'))
    return s, problems


def t_ascii(show):
    """ASCII: a key's character, the arrows, the table of sixteen and back,
    codes asked for in hex, binary and octal, the control codes' names and
    CTL keys, SP and DEL; then the stacks."""
    keys = 'INCLUDE 100.ASCII\nASCII\nA{RIGHT}{UP}{CLR}{DOWN}{CLR}\n$7f\n\n%1\n\n&40\n~{LEFT}{LEFT}\n27\n{BREAK}DEPTH . FDEPTH .\n'
    s = run(keys)
    # at 126 the TI-74 shows its own arrow, as the libraries guide says, and
    # the model's display the character itself
    tilde = '\u2192' if session.real_os() else '~'
    want = ["065 41h 101o 01000001 'A'", "066 42h 102o 01000010 'B'", "050 32h 062o 00110010 '2'",
            '30h 0123456789:;<=>?', '40h @ABCDEFGHIJKLMNO', "066 42h 102o 01000010 'B'",
            '127 7Fh 177o 01111111 DEL', '001 01h 001o 00000001 SOH ^A', '032 20h 040o 00100000 SP',
            "126 7Eh 176o 01111110 '%s'" % tilde, "124 7Ch 174o 01111100 '|'", '027 1Bh 033o 00011011 ESC']
    problems = []
    miss = in_order(lines(s), want)
    if miss:
        problems.append('never showed %r (in order)' % miss)
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks: %r' % after(s, 'DEPTH . FDEPTH .'))
    return s, problems


def t_tichar(show):
    """TICHAR: dots drawn and shown with the cursor, the character's hex and
    DATA line, a pattern taken from its hex, mirrored, flipped, turned and
    inverted, the code changed, a 16 by 16 sprite from 64 digits in the
    VDP's order, the TI-74's own characters showing it, and the lines added
    to the file; then the stacks."""
    smiley = '3C4281A5A599423C'
    keys = ('INCLUDE 100.TICHAR\nDESIGN\nc {RIGHT} {DOWN}{RIGHT} \nxxh%s\n\nxxf\nxxr\nxxm\nxxi\nxx'
            'n65\n\nxxs{UP}{UP}h0102040810204080FF000000000000000000000000000000000000000000000F\n\nxxxxxxxxwx'
            '{BREAK}DEPTH . FDEPTH .\n' % smiley)
    s = run(keys)
    rows = [int(smiley[i:i + 2], 16) for i in range(0, 16, 2)]
    grid = [[(r >> (7 - c)) & 1 for c in range(8)] for r in rows]
    hx = lambda g: ''.join('%02X' % int(''.join(map(str, row)), 2) for row in g)
    flip = grid[::-1]
    turn = [[flip[7 - c][r] for c in range(8)] for r in range(8)]          # flip, then a quarter clockwise
    mirror = [row[::-1] for row in turn]
    inv = [[1 - v for v in row] for row in mirror]
    data = lambda h: 'DATA ' + ','.join('>' + h[i:i + 4] for i in range(0, 16, 4))
    want = ['R 1 +....... 00', 'R 1 *....... 80', 'R 1 #+...... 80', 'R 2 ..*..... 20',
            '128 C020000000000000', data('C020000000000000'), '128 ' + smiley, data(smiley),
            '128 ' + hx(flip), '128 ' + hx(turn), '128 ' + hx(mirror), '128 ' + hx(inv),
            '65 ' + hx(inv), 'R16 ..+............. 0000',
            '65 0102040810204080', '66 FF00000000000000', '67 0000000000000000',
            '68 000000000000000F', data('000000000000000F'), 'Added to 100.CHARS']
    problems = []
    shown = [l.replace('?', '').rstrip() for l in lines(s)]
    miss = in_order(shown, want)
    if miss:
        problems.append('never showed %r (in order)' % miss)
    # the TI-74's characters 0-3: rows 9 to 15 of the sprite (the cursor on row 16)
    look = bytearray(32)
    pat = [[0] * 16 for _ in range(16)]
    sprite = '0102040810204080FF000000000000000000000000000000000000000000000F'
    for k in range(4):
        for j in range(8):
            b = int(sprite[k * 16 + j * 2:k * 16 + j * 2 + 2], 16)
            r, c0 = (k & 1) * 8 + j, (k >> 1) * 8
            for c in range(8):
                pat[r][c0 + c] = (b >> (7 - c)) & 1
    for k in range(4):
        for i in range(7):
            for c in range(5):
                if k * 5 + c < 16 and pat[9 + i][k * 5 + c]:
                    look[k * 8 + i] |= 16 >> c
    if cgram(s)[:32] != bytes(look):
        problems.append('the TI-74 showed %s, not %s' % (cgram(s)[:32].hex(), bytes(look).hex()))
    filed = (drive('100.CHARS') or '').splitlines()
    wantf = []
    for k in range(4):
        h = sprite[k * 16:k * 16 + 16]
        wantf += ['CALL CHAR(%d,"%s")' % (65 + k, h), data(h)]
    if filed != wantf:
        problems.append('100.CHARS holds %r' % filed)
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks: %r' % after(s, 'DEPTH . FDEPTH .'))
    return s, problems


def t_ti99ref(show):
    """TI99REF: the colours with the VDP's numbers, a code's set in TI BASIC
    and Extended BASIC, a note and a frequency as the sound chip's divider
    and bytes (and one too low for it), a speech address as Load-Address
    and Speak bytes and Extended BASIC's CALL LOAD, the memory map and the
    VDP, BREAK going back to the menu; then the stacks."""
    keys = ('INCLUDE 100.TI99REF\nTIREF\nc' + 'x' * 16 + 's65\nxs152\nxs30\nxs200\nxna4\nxxxn1000\nxxx'
            'nc#5\nxxxnbb3\nxxxn50\nxa1d82\nxxxxxm{BREAK}v' + 'x' * 10 + '{BREAK}DEPTH . FDEPTH .\n')
    s = run(keys)
    names = ['Transparent', 'Black', 'Medium green', 'Light green', 'Dark blue', 'Light blue', 'Dark red',
             'Cyan', 'Medium red', 'Light red', 'Dark yellow', 'Light yellow', 'Dark green', 'Magenta', 'Gray',
             'White']
    note = lambda n: ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'][n % 12] + str(n // 12 - 1)

    def sound(label, hz):
        n = round(111860.8 / hz)
        return ['%s %.2f Hz, divider %d' % (label, hz, n),
                'Bytes >%02X,>%02X: %.1f Hz' % (0x80 | n & 15, n >> 4, 111860.8 / n),
                'Tone 2 >%02X  tone 3 >%02X' % (0xA0 | n & 15, 0xC0 | n & 15)]
    want = ['Colour Set Note Addr Map VDP'] + ['%d %s, VDP >%X' % (k + 1, c, k) for k, c in enumerate(names)]
    want += ['65: set 5 (64-71)', '152: set 16 (152-159) not XB', '30: XB set 0 (30-31)', '200: no set']
    want += sound('A4', 440.0) + sound('B5+21', 1000.0) + sound('C#5', 440 * 2 ** (4 / 12))
    want += sound('A#3', 440 * 2 ** (-11 / 12)) + ['G1+35 50.00 Hz, out of range']
    want += ['>42 >48 >4D >41 >40 then >50', 'CALL LOAD(-27648,', '66,72,77,65,64,80)',
             'Speak >50, external >60', 'Reset >70, read byte >10', '>0000-1FFF console ROM',
             'Colour Set Note Addr Map VDP', 'Screen table >0000 (R2 >00)', '16x16 order: TL BL TR BR']
    problems = []
    miss = in_order(lines(s), want)
    if miss:
        problems.append('never showed %r (in order)' % miss)
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks: %r' % after(s, 'DEPTH . FDEPTH .'))
    return s, problems


KEYS = re.compile('\u00ab(.*?)\u00bb')      # \u00abkeys\u00bb pressed at a prompt


def card_keys(start):
    """A card's start lines as they are typed: each line and ENTER, then
    the \u00abkeys\u00bb after it, pressed at the prompt it brings (\u21b5 is ENTER)."""
    keys = ''
    for l in start:
        groups = KEYS.findall(l)
        if groups:
            l = l[:KEYS.search(l).start()]
        keys += l.rstrip() + '\n' + ''.join(g.replace('\u21b5', '\n') for g in groups)
    return keys


def t_cards(show):
    """Every application's program card: its start lines, typed as the card
    shows them, with no unknown word, no Not found and no error.  The drive
    has what the cards take for granted: elements, a log, a source."""
    src = open(os.path.join(ROOT, 'docs', 'src', 'cards', 'apps.md'), encoding='utf-8').read()
    files = {'100.SATS': SATS,
             '100.LOGADI': 'Forth74 LOGBOOK <ADIF_VER:5>3.1.4 <PROGRAMID:7>FORTH74 <EOH>\n'
                           '<CALL:4>W1AW <QSO_DATE:8>20261213 <TIME_ON:4>1830 <BAND:2>2M <MODE:2>FM <EOR>\n',
             '100.SRC': '  mov %5,a\n  rets\n'}
    problems, s, n = [], None, 0
    for sec in src.split('\n## ')[1:]:
        name = sec.split('\n')[0].split(':')[0]
        start = [l[6:].strip() for l in sec.split('\n') if l.startswith('start:')]
        if not start:
            continue
        n += 1
        asked = {KEYS.sub('', l).split(None, 1)[1].strip().upper() + ' ?' for l in start
                 if l.startswith('LOAD ')}                      # LOAD's own question
        s = run(card_keys(start), files)
        shown = [l for l in lines(s) if not l.startswith('> ') and l not in asked]
        bad = [l for l in shown if UNKNOWN.match(l) or l.startswith('Not found') or 'rror' in l]
        if bad:
            problems.append('%s: %s' % (name, ' / '.join(bad)))
    if n < 20:
        problems.append('only %d cards with start lines' % n)
    return s, problems


def t_satkey(show):
    """SATKEY: AO-7 keyed in field by field as CelesTrak's OMM JSON shows it,
    the record the one tools/omm2sat.py makes of the same JSON, the heights
    of perigee and apogee as Python works them out, and SATTRACK loading it;
    wrong fields asked again, the up arrow, a field kept, typed over or
    edited, CLR; a satellite of the same name replaced in its place, its
    frequencies kept, in a file of 60 that memory takes in several parts, and
    in another file named by FILE, the copy deleted after; another added at
    the end; nothing saved when asked not to or after BREAK; and a record over
    128 characters sent back to the name."""
    problems = []
    omm = {'OBJECT_NAME': 'AO-7', 'OBJECT_ID': '1974-089B', 'EPOCH': '2026-12-13T06:39:51.196416',
           'MEAN_MOTION': 12.53701004, 'ECCENTRICITY': 0.0012374, 'INCLINATION': 101.985,
           'RA_OF_ASC_NODE': 2.3536, 'ARG_OF_PERICENTER': 148.8481, 'MEAN_ANOMALY': 222.6392,
           'EPHEMERIS_TYPE': 0, 'CLASSIFICATION_TYPE': 'U', 'NORAD_CAT_ID': 7530,
           'ELEMENT_SET_NO': 999, 'REV_AT_EPOCH': 38296, 'BSTAR': -2.1015e-05,
           'MEAN_MOTION_DOT': -5e-07, 'MEAN_MOTION_DDOT': 0}
    asked = ['EPOCH', 'MEAN_MOTION', 'ECCENTRICITY', 'INCLINATION', 'RA_OF_ASC_NODE',
             'ARG_OF_PERICENTER', 'MEAN_ANOMALY', 'REV_AT_EPOCH', 'MEAN_MOTION_DOT']
    typed = [omm[k] if isinstance(omm[k], str) else json.dumps(omm[k]) for k in asked]
    d = tempfile.mkdtemp()
    with open(os.path.join(d, 'ao7.json'), 'w') as f:
        json.dump([omm], f)
    with open(os.path.join(d, 'f.csv'), 'w') as f:
        f.write('AO-7,145.95,432.15\n')
    want = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'omm2sat.py'),
                           os.path.join(d, 'ao7.json'), '--freq', os.path.join(d, 'f.csv')],
                          capture_output=True, text=True).stdout
    shutil.rmtree(d, ignore_errors=True)
    n, e = omm['MEAN_MOTION'], omm['ECCENTRICITY']
    a = (2.975536354e15 / (n * 2 * math.pi) ** 2) ** (1 / 3)
    check = '%d x %d km: add?' % (round(a * (1 - e) - 6378.137), round(a * (1 + e) - 6378.137))
    keys = ('INCLUDE 100.SATKEY\nUNUSED .\nSATKEY\nAO-7\n' + '\n'.join(typed) +
            '\n145.95\n432.15\n\nDEPTH . FDEPTH .\n')
    s = run(keys)
    shown = lines(s)
    miss = in_order(shown, ['Name AO-7_', 'Looking in 100.SATS', 'EPOCH _'] +
                    ['%s %s_' % (k, t) for k, t in zip(asked, typed) if len(k) + len(t) < 29] +
                    ['Downlink MHz 145.95_', 'Uplink MHz 432.15_', check, 'Saving AO-7', 'AO-7 added'])
    if miss:
        problems.append('never showed %r (in order)' % miss)
    if drive('100.SATS') != want:
        problems.append('AO-7: %r, not %r' % (drive('100.SATS'), want))
    if after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('stacks: %r' % after(s, 'DEPTH . FDEPTH .'))
    free = after(s, 'UNUSED .')
    if not free or int(free[0]) < 1000:
        problems.append('free after loading: %r' % free)
    trk = run('INCLUDE 100.SATTRACK\nUTC 2026-12-14 06:39:51\nLOAD AO-7\n\n', {'100.SATS': want})
    age = [l for l in lines(trk) if l.startswith('Age ')]
    if 'AO-7 ?' not in lines(trk) or not age or not close(nums(age[0])[0], 1.0, 0.01):
        problems.append('SATTRACK: %r' % lines(trk)[-3:])
    # wrong fields, the arrows and CLR: a field kept by ENTER, typed over, edited after the left arrow
    keys = ('INCLUDE 100.SATKEY\nSATKEY\n\n{KEY:x}SO-50\n2026-02-30T25:00:00\n{KEY:x}{CLR}2026-12-14T10:20:30\n'
            'abc\n{KEY:x}{CLR}14.75\n1.5\n{KEY:x}{LEFT}{LEFT}{LEFT}.0081\n64.56\n{UP}{UP}.0082\n{LEFT}7\n'
            '300\n200.5\n100.25\n12345.5\n{KEY:x}{LEFT}{LEFT}\n.00001234\n436.795\n\n\n')
    s = run(keys)
    miss = in_order(lines(s), ['Type a name', 'Like 2026-12-13T06:39:51.196', 'Not a number', 'From 0 to 1',
                               'INCLINATION 64.56_', 'ECCENTRICITY .0081_', 'ECCENTRICITY .0082_',
                               'INCLINATION 64.5_', 'INCLINATION 64.57_', 'A whole number', 'SO-50 added'])
    if miss:
        problems.append('mistakes: never showed %r (in order)' % miss)
    so50 = 'SO-50,2026-12-14T10:20:30,14.75,.0082,64.57,300,200.5,100.25,12345,.00001234,436.795\n'
    if drive('100.SATS') != so50:
        problems.append('SO-50: %r' % drive('100.SATS'))
    # replaced in a file of 60, in its place, the frequencies kept; the copy deleted
    big = ''.join('SAT-%02d,2026-12-%02dT%02d:00:00.5,15.%08d,.00%05d,%d.1234,%d.5678,%d.4321,%d.8765,%d,'
                  '.0001%d,145.%d,435.%d\n' % (i, 1 + i % 28, i % 24, 50000000 + i, 1000 + i, 40 + i,
                                               100 + i, 200 + i, 300 + i, 10000 + i, i, i, i)
                  for i in range(60))
    s = run('INCLUDE 100.SATKEY\nSATKEY\nsat-37\n2026-12-16\n15.5\n.001\n51.6\n10\n20\n30\n123\n0\n\n\n\n',
            {'100.SATS': big})
    old, new = big.split('\n'), (drive('100.SATS') or '').split('\n')
    if (len(new) != len(old) or [i for i in range(len(old)) if old[i] != new[i]] != [37]
            or new[37] != 'sat-37,2026-12-16T00:00:00,15.5,.001,51.6,10,20,30,123,0,145.37,435.37'):
        problems.append('replaced in 60: %r' % new[35:39])
    if 'sat-37 replaced' not in lines(s) or drive('100.SAT$') is not None:
        problems.append('replaced in 60: %r, copy %r' % (lines(s)[-2:], drive('100.SAT$') is not None))
    # FILE: another file, with a point in its name; AO-7 replaced there, SO-50 added at the end
    s = run('INCLUDE 100.SATKEY\nFILE 100.KEPS.TXT\nSATKEY\nAO-7\n' + '\n'.join(typed) + '\n\n\n\n'
            'SATKEY\nSO-50\n' + '\n'.join(so50.split(',')[1:10]) + '\n\n\n\n', {'100.KEPS.TXT': SATS})
    keps = SATS.split('\n')
    keps[1] = want.strip()
    if drive('100.KEPS.TXT') != '\n'.join(keps[:4]) + '\n' + so50.replace('436.795', '').rstrip(',\n') + '\n':
        problems.append('100.KEPS.TXT: %r' % drive('100.KEPS.TXT'))
    if drive('100.KEPS.TX$') is not None or 'Looking in 100.KEPS.TXT' not in lines(s):
        problems.append('FILE: %r' % lines(s)[-3:])
    # nothing saved: another key at the last look; BREAK while typing
    s = run('INCLUDE 100.SATKEY\nSATKEY\nX\n2026-12-14\n1\n0\n0\n0\n0\n0\n0\n0\n\n\n{KEY:z}'
            'SATKEY\nAO-7\n2026{BREAK}DEPTH . FDEPTH .\n')
    if 'Not saved' not in lines(s) or drive('100.SATS') is not None or after(s, 'DEPTH . FDEPTH .') != ['0 0']:
        problems.append('not saved: %r %r' % (lines(s)[-4:], drive('100.SATS')))
    # over 128 characters: back to the name, which is made shorter
    s = run('INCLUDE 100.SATKEY\nSATKEY\nSAUDISAT-1C (SO-50) LONG\n2026-12-14T10:20:30.123\n14.75123456\n'
            '.0099999\n97.5123\n359.1234\n200.5123\n100.2512\n12345678\n-1.2345E-4\n10489.5505\n2400.0505\n'
            '{KEY:x}SO-50\n' + '\n' * 12)
    rec = 'SO-50,2026-12-14T10:20:30.123,14.75123456,.0099999,97.5123,359.1234,200.5123,100.2512,' \
          '12345678,-1.2345E-4,10489.5505,2400.0505\n'
    if 'Over 128 by 17' not in lines(s) or drive('100.SATS') != rec:
        problems.append('over 128: %r %r' % (lines(s)[-4:], drive('100.SATS')))
    return s, problems


TESTS = [('SATTRACK', t_sattrack_position), ('PASSES', t_sattrack_passes),
         ('GEO', t_sattrack_geo), ('TRACK', t_sattrack_track), ('OMM2SAT', t_omm2sat),
         ('LIMITS', t_sattrack_limits), ('STEP', t_sattrack_step),
         ('OMM2SAT-IDS', t_omm2sat_ids), ('OMM2SAT-AMSAT', t_omm2sat_amsat),
         ('LOGDRIVE', t_logbook_drive),
         ('LOGBOOK-MORE', t_logbook_more), ('CASHSAVE', t_cashcalc_save),
         ('LEDGER-CATS', t_ledger_cats), ('TVM-INPUT', t_tvm_input),
         ('LOGBOOK+GRIDSET', t_logbook_gridset),
         ('LOGBOOK-UTC', t_logbook_utc), ('SATTIME', t_sattime),
         ('AGENDA', t_agenda), ('SATQSO', t_satqso), ('ADIFCHK', t_adifchk), ('GRAPH', t_graph), ('GLYPH', t_glyph),
         ('METEOR', t_meteor), ('POKER', t_poker), ('YACHT', t_yacht),
         ('BLACKJACK', t_blackjack), ('SLOTS', t_slots), ('ORBITAL', t_orbital),
         ('DISASM', t_disasm), ('ASM', t_asm), ('ASM-EXAMPLES', t_asm_examples),
         ('ASMCODE', t_asmcode), ('MONITOR', t_monitor), ('DOS', t_dos),
         ('DOS-BACKPACK', t_dos_backpack), ('FILER', t_filer),
         ('DOS-SAFETY', t_dos_safety), ('DOS-CHECKS', t_dos_checks), ('FILER-PAGES', t_filer_pages),
         ('CASHCALC-OPEN', t_cashcalc_open), ('CASE', t_case),
         ('LOGBOOK-ROOM', t_logbook_room),
         ('REVIEW-2.3.4B', t_review234b), ('REVIEW-2.3.4C', t_review234c), ('LOGBOOK-MARKER', t_logbook_marker),
         ('BPFILE', t_bpfile), ('EQX', t_eqx), ('FOODLOG', t_foodlog), ('EXLOG', t_exlog), ('BODYLOG', t_bodylog), ('FITCALC', t_fitcalc), ('INTERVAL', t_interval), ('VAULT', t_vault), ('MINIMUF', t_minimuf), ('ORBVIEW', t_orbview), ('SCICALC', t_scicalc), ('PROGCALC', t_progcalc), ('ASCII', t_ascii), ('TICHAR', t_tichar), ('TI99REF', t_ti99ref), ('SATKEY', t_satkey), ('CARDS', t_cards)]


def main(argv):
    show = '--show' in argv
    names = [a.upper() for a in argv if not a.startswith('--')]
    fails = 0
    todo = [(n, f) for n, f in TESTS] + [(x[0], x) for x in SIMPLE]
    for name, what in todo:
        if names and name not in names:
            continue
        if callable(what):
            s, problems = what(show)
        else:
            s, problems = t_simple(*what, show)
        if getattr(s.t, 'violations', None):
            problems.append('violations: %r' % s.t.violations)
        ok = not problems
        fails += not ok
        print('%-16s %s' % (name, 'ok' if ok else 'FAIL'))
        for p in problems:
            print('    ' + p)
        if show or not ok:
            print('    ' + '\n    '.join(lines(s)[-40:]))
    print('applications: %d failed' % fails)
    return fails


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv[1:]) else 0)
