#!/usr/bin/env python3
"""Run every example in examples/ under emulation with scripted input and
check what it shows (and the files it writes).  The numeric results were
checked against independent Python computations when the examples were
written; here they guard against regressions."""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EX = os.path.join(ROOT, 'examples')
sys.path.insert(0, HERE)
import session

FILES = os.path.join(HERE, 'files_ex')
results = []


def run(name, keys, files=None):
    if os.path.isdir(FILES):
        shutil.rmtree(FILES)
    os.makedirs(FILES)
    shutil.copy(os.path.join(EX, name), os.path.join(FILES, '100.' + name))
    for k, v in (files or {}).items():
        with open(os.path.join(FILES, k), 'w') as f:
            f.write(v)
    s = session.Session(files_dir=FILES)
    s.enter('0 DWELL !\nINCLUDE 100.%s\n' % name + keys)
    return s


BANNER = re.compile(r'^Forth74 \S+ (cold|warm) ')


def shown(s):
    """What the display showed, without the commands typed and the banner,
    so that a wanted text cannot be found in the version number."""
    return [l.replace(' [key]', '') for l in s.t.transcript
            if not l.startswith('> ') and not BANNER.match(l)]


def text(s):
    return '\n'.join(shown(s))


def flat(s):
    """The display frames run together, so wrapped lines can be matched."""
    return ''.join(shown(s))


def after(s, cmd):
    """The lines shown after the command line typed as cmd."""
    out, take = [], False
    for l in s.t.transcript:
        if l.startswith('> '):
            if take:
                break
            take = l[2:] == cmd
        elif take:
            out.append(l.replace(' [key]', '').rstrip())
    return out


def file(name):
    p = os.path.join(FILES, name)
    return open(p).read() if os.path.exists(p) else None


UNKNOWN = re.compile(r'^(L\d+: )?\S+ \?$', re.M)     # Forth's "WORD ?"


def check(name, s, wants, extra=True):
    out = text(s)
    missing = [w for w in wants if w not in out and w not in flat(s)]
    ok = (not missing and extra and not s.t.violations and 'Error' not in out
          and 'I/O error' not in out.replace('I/O error 3', '') and not UNKNOWN.search(out))
    results.append((name, ok))
    print('%-10s %s' % (name, 'ok' if ok else 'FAIL'))
    if not ok:
        print('    missing: %r' % missing)
        print('    ' + '\n    '.join(out.split('\n')[-15:]))
        for v in s.t.violations:
            print('    VIOLATION', v)


# --- engineering ------------------------------------------------------------
s = run('ELEC', '10E3 4.7E3 R|| .SI\n12E 10E3 4.7E3 VDIV F.\n10E3 100E-9 F* .SI\n'
        '7.1E6 10E-6 XL .SI\n7.1E6 100E-12 XC .SI\n10E-6 100E-12 FRES .SI\n'
        '7.1E6 100E-12 >L .SI\n12E 2.1E 20E-3 LED E12 .SI\n4.7E3 COLORS\n'
        '5.1E3 E24 .SI\n1E COLORS\n')
check('ELEC', s, ['3.197 k', '3.836734694', '1. m', '446.1', '224.2', '5.033 M', '5.025 u',
                  '470.', 'yellow violet red', '5.1 k', 'brown black gold'])

s = run('COMPLEX', '3E 4E ZABS F.\n1E 1E 1E -1E Z* Z.\n50E 0E 25E 25E Z/ Z.\n'
        '14.2E6 HZ F!  50E ZR 1E-6 ZL Z+ 100E-12 ZC Z+  Z.POLAR\n'
        '7.1E6 HZ F!  1E-6 ZL 330E-12 ZC Z||  Z.\n')
check('COMPLEX', s, ['5.', '2. +j0.', '1. -j1.', '54.98 /-24.57 deg', '0. +j130.'])

s = run('MATRIX', '3 EQUATIONS\n2E 1E -1E 8E ROW  -3E -1E 2E -11E ROW  -2E 1E 2E -3E ROW\n'
        'SOLVE\n2 EQUATIONS 1E 2E 3E ROW 2E 4E 6E ROW SOLVE\n')
check('MATRIX', s, ['x1 = 2.', 'x2 = 3.', 'x3 = -1.', 'det = -1.', 'Singular'])

s = run('STATS', '1E 2.1E S+  2E 3.9E S+  3E 6.2E S+  4E 7.8E S+  5E 10.1E S+\n'
        'MEANS F. F.\nSDEV F. F.\nLINE F. F.\nCORR F.\n6E YEST F.\n11.99E XEST F.\n'
        '5E 10.1E S- 4E 7.8E S- 3E 6.2E S- MEANS F. F.\n')
check('STATS', s, ['6.02 3.', '3.150714205 1.58113883', '1.99 0.05', '0.9986517556', '11.99', '6.',
                   '3. 1.5'])

s = run('UNITS', '100E C>F F. -40E F>C F. 20E C>K F.\n1E MI>KM F. 10E FT>M F. 14.7E PSI>KPA F.\n'
        '12 AWG F. 12 AWG-OHM F.\n')
check('UNITS', s, ['212. -40. 293.15', '1.609344 3.048 101.3529322', '2.052525388 5.210693102'])

# --- mathematics ------------------------------------------------------------
s = run('PRIMES', '999983. PRIME? .\n2147483646. FACTOR\n1071 462 GCD .\n1071 462 LCM UD.\n'
        '50 PRIMES\n4294967295. FACTOR\n25. PRIME? . 2. PRIME? .\n')
check('PRIMES', s, ['-1', '2 3 3 7 11 31 151 331', '21', '23562', '2 3 5 7 11 13 17 19 23 29 31',
                    '37 41 43 47', '3 5 17 257 65537', '0 -1'])

s = run('NUMERIC', ': WALLIS ( F: x -- y )  FDUP FDUP FDUP F* F* FSWAP 2E F* F- 5E F- ;\n'
        "' WALLIS 2E NEWTON F.\n' WALLIS 2E 3E BISECT F.\n' FSIN 0E PI 20 SIMPSON F.\n"
        "' FEXP 1E D/DX F.\n")
check('NUMERIC', s, ['2.094551482\n2.094551482', '2.000006784', '2.718281828'])

s = run('CALENDAR', '2026 12 12 DOW .DAY\n2026 12 12 JDN D.\n2027 1 1 2026 12 12 DAYS .\n'
        '2026 12 12 DOY .\n2026 12 12 100 DATE+ .DATE\n2027 EASTER .DATE\n2028 LEAP? . 1900 LEAP? .\n'
        '2024 12 31 1 DATE+ .DATE\n')
check('CALENDAR', s, ['Saturday', '2461387', '20', '346', '2027-03-22', '2027-03-28', '-1 0',
                      '2025-01-01'])

s = run('SPIGOT', '20 PI-DIGITS\n20 E-DIGITS\n')
check('SPIGOT', s, ['31415926535897932384', '27182818284590452353'])

s = run('FRACTION', '1 3 1 6 Q+ Q.\n2 3 3 4 Q* Q.\n3 4 5 6 Q- Q.\nPI 1000 >Q Q.\n'
        '2E FSQRT 100 >Q Q.\n7 16 Q>F F.\n-0.75E 100 >Q Q. 6 3 Q.\n')
check('FRACTION', s, ['1/2\n1/2', '-1/12', '355/113', '99/70', '0.4375', '-3/4 2'])

s = run('AUTOMATA', '90 4 RUN\n')
check('AUTOMATA', s, [' ' * 15 + '*', ' ' * 14 + '* *', ' ' * 13 + '*   *', ' ' * 12 + '* * * *'])

# --- amateur radio ----------------------------------------------------------
s = run('ANTENNA', '14.2E DIPOLE\n14.2E LEG\n14.2E RADIAL\n14.2E QUAD\n14.2E YAGI\n145.9E LAMBDA\n')
check('ANTENNA', s, ['32.96 ft 10.046 m', '16.48 ft 5.023 m', '17.32 ft 5.280 m', '70.77 ft 21.572 m',
                     'Refl  34.65 ft', 'Space 13.87 ft', '2.055 m'])

s = run('SWR', '100E 4E PWR>SWR F.\n1.5E SWR>RL F.\n1.5E SWR>MML F.\n1.5E SWR>GAMMA F.\n'
        '20E RL>SWR F.\n25E 25E 50E RX>SWR F.\n100E 1.5E DELIVERED F.\n')
check('SWR', s, ['1.5', '13.97940009', '0.1772876696', '0.2', '1.222222222', '2.618033989', '96.'])

s = run('COAX', 'LMR400 146E 100E LOSS F.\nRG58 14.2E 50E LOSS F.\n100E 1.5E PEND F.\nRG213 7.1E STUB\n')
check('COAX', s, ['1.515595692', '0.8419799501', '70.79457844', '6.967 m 22.86 ft'])

s = run('LNET', '50E 200E 7.1E6 LNET\n')
check('LNET', s, ['Q 1.732', 'series L 1.941 uH', 'shunt C 194.1 pF', 'series C 258.8 pF',
                  'shunt L 2.588 uH', 'Shunt across 200. ohms'])

s = run('TOROID', 'T-50-2 1.941E TURNS\nT-68-2 20 IND\nFT-37-43 10 IND\n')
check('TOROID', s, ['62.9 turns: wind 63', '228. nH', '35. uH'])

s = run('FILTER', '5 50E 30E6 LOWPASS\n3 50E 1.8E6 HIGHPASS\n')
check('FILTER', s, ['C1 65.58 pF', 'L2 429.2 nH', 'C3 212.2 pF', 'L4 429.2 nH', 'C5 65.58 pF',
                    'L1 4.421 uH', 'C2 884.2 pF', 'L3 4.421 uH'])

s = run('MORSE', 'S" N8HM" >MORSE\nS" N8HM" SPELL\nCHAR Q .CODE\n3 QUIZ\n{KEY:x}VAB')
check('MORSE', s, ['-. ---.. .... --', 'November Eight Hotel Mike', '--.-', 'Score', 'of 3'])

s = run('QSOLOG', 'WORKED W1AW\nDATE 2026-12-12\nQSO 1845 W1AW 20M CW 599 579\n'
        'QSO 1850 k1abc 40m ssb 59 57\nWORKED W1AW\nWORKED N8HM\nCONTACTS .\nLIST\n')
check('QSOLOG', s, ['New', 'Worked: 2026-12-12 1845 W1AW 20M CW 599 579', '2'],
      file('100.QSODATA') == '2026-12-12 1845 W1AW 20M CW 599 579\n'
                             '2026-12-12 1850 K1ABC 40M SSB 59 57\n')
# QSOLOG and the LOGBOOK application share a drive: QSOLOG's data file is
# not LOGBOOK's source
logbook = open(os.path.join(ROOT, 'apps', 'LOGBOOK')).read()
s = run('QSOLOG', 'DATE 2026-12-13\nQSO 1845 W1AW 20M CW 599 579\nCONTACTS .\n',
        {'100.LOGBOOK': logbook})
check('QSOLOG 2', s, [], after(s, 'CONTACTS .') == ['1'] and file('100.LOGBOOK') == logbook
      and file('100.QSODATA') == '2026-12-13 1845 W1AW 20M CW 599 579\n')

s = run('SATLINK', '500E 10E SLANT 1 FIX.\n500E HORIZON 1 FIX.\n500E FOOTPRINT 1 FIX.\n'
        '500E 10E COVERAGE 1 FIX.\n500E PERIOD 2 FIX.\n500E VISIBLE 2 FIX.\n'
        '500E 435E MAXDOPPLER 0 FIX.\n500E 10E 145.9E PATHLOSS 2 FIX.\n420E SATPASS\n')
check('SATLINK', s, ['1695.1', '2574.5', '2447.0', '1563.6', '94.62', '11.55', '10243.', '140.31',
                     'Period 93.0 min', 'Doppler at 435 10424. Hz'])

s = run('SUNPOS', '2026 12 12 1700 38.88E -77.10E SUN\n2026 6 21 1600 38.88E -77.10E SUN\n')
check('SUNPOS', s, ['El 28.01 Az 179.43', 'El 68.53 Az 130.85'])

# --- games ------------------------------------------------------------------
s = run('NIM', 'NIM\n1\n2\n1\n1\n3\n1\n3\n1\n2\n9\n3\n1\n3\n1\n3\n1\n')
check('NIM', s, ['3 4 5 Heap?', 'I take 1 from 3', 'No', 'You win!'])

s = run('MASTER', 'S" 1123" SECRET GAME\n1213\n12\n1123\n')
check('MASTER', s, ['B2 W2', 'Four digits 1-6', 'Solved in 3'])

s = run('LUNAR', 'LUNAR\n0\n0\n0\n15\n18\n15\n12\n9\n8\n7\n6\n6\n5\n4\n5\n4\n4\n4\n')
check('LUNAR', s, ['H600 V-40.0 F150 Burn?', 'Down at 0.7 m/s', 'Perfect landing!'])
s = run('LUNAR', 'LUNAR\n0\n0\n0\n0\n20\n20\n20\n15\n8\n')
check('LUNAR 2', s, ['Down at 4.5 m/s', 'Hard landing'])
# a touchdown part way through a two-second step is a landing, at the
# speed it had then: the lander does not climb out of the ground
s = run('LUNAR', 'LUNAR\n0\n0\n0\n1\n20\n20\n19\n11\n20\n')
check('LUNAR 3', s, ['Down at 1.9 m/s', 'Good landing'], 'Burn?' not in text(s).split('Down at')[-1])

s = run('HANGMAN', 'S" DIPOLE" NEWGAME HANG\nEXIDPOL')
check('HANGMAN', s, ['______ miss 0', '_____E miss 1', 'Got it: DIPOLE'])
s = run('HANGMAN', 'HANGMAN\n{KEY:x}QZXJVWK')
check('HANGMAN 2', s, ['Hanged! It was'])
# RELAY: a key switches its station and both neighbours, so the seven keys
# reach all 128 states and every start can be solved
links = [67, 7, 14, 28, 56, 112, 97]
reach = {0}
for k in links:
    reach |= {x ^ k for x in reach}
s = run('RELAY', '60 RELAY\n1' + '0 RELAY\n1R1234567' + '10 RELAY\nq' + '5 RELAY\n{BREAK}'
        + '0 RELAY\n' + '1' * 99 + "127 ' RELAY CATCH . DROP DEPTH .\n")
check('RELAY', s, ['Linked in 1 move', 'Linked in 7 moves', 'Try a fresh start', '-24 0'],
      len(reach) == 128 and text(s).count('Linked in') == 2)
# a word given in lower case can be guessed; an empty one is refused
s = run('HANGMAN', 'S" " \' NEWGAME CATCH . 2DROP\nS" radio" NEWGAME HANG\nradio')
check('HANGMAN 3', s, ['-24', 'Got it: RADIO'])

s = run('REVERSE', 'S" 231456789" START 0 PLAY\n2\n3\n')
check('REVERSE', s, ['231456789 Reverse?', '321456789 Reverse?', '123456789 in 2 moves'])

# --- input and output -------------------------------------------------------
s = run('PRINTER', 'PRINTER S" Hello from Forth74" P$ PCR END-PRINT\nDIPOLES\n')
out = file('12.OUT') or ''
check('PRINTER', s, [], out.startswith('Hello from Forth74\nBand   MHz     Dipole\n160 m  1.900   246.32 ft\n')
      and '20 m   14.200  32.96 ft\n' in out and out.endswith('6 m    50.200  9.32 ft\n'))

# records of 127 and 128 characters (the longest a record can be) come
# through whole, with no empty record after the 128
src = ('line one\n\nline three, after an empty line\n' + ''.join('record %d\n' % i for i in range(40))
       + 'Y' * 127 + '\n' + 'X' * 128 + '\n' + 'after the long ones\n')
s = run('COPY', 'COPY 100.SRC 100.DST\nCOPY 100.SRC 12\nCOPY 100.NONE 100.X\n', {'100.SRC': src})
# (an empty line goes to a file as one space, which READ-LINE takes away
# again; to the printer, as it is)
check('COPY', s, ['Copied 46 records', 'I/O error 3'],
      file('100.DST') == src.replace('\n\n', '\n \n') and file('12.OUT') == src)

s = run('CLOCK', 'NOW\nTIME&DATE . . . . . .\nS" 2026,12,12,17,05,00" SET-CLOCK\nSECS D.\n'
        'HEX NOW BASE @ DECIMAL .\nHEX TIME&DATE DECIMAL . . . . . .\n',
        {'230.TIME': '2026,12,12,17,00,00\n'})
# in HEX too, the clock's numbers are decimal (as Astra found RTC's were not)
check('CLOCK', s, ['2026-12-12 17:00:00', '2026 12 12 17 0 0', '61500', '2026-12-12 17:05:00',
                   '16', '2026 12 12 17 5 0'],
      file('230.TIME') == '2026,12,12,17,05,00\n')

s = run('DEVICES', '20 PROBE 12 PROBE 100 PROBE 99 PROBE\n')
check('DEVICES', s, [' 20 datacom', ' 12 display', '100 storage'], ' 99' not in text(s))

# --- machine code -----------------------------------------------------------
s = run('MCODE', 'HEX 8421 BITS . FFFF BITS . 8421 BITS-F . DECIMAL\n'
        'S" Hello, World 42" PAD SWAP MOVE PAD 15 2DUP UPPER TYPE\n'
        'HEX 4000 10 CSUM U. 4000 10 CSUM-F U. DECIMAL\n1 2 3 HEX 4000 100 CSUM DROP DECIMAL . . .\n')
rom16 = '%X' % sum(open(os.path.join(ROOT, 'build', 'forth74.bin'), 'rb').read()[:16])
check('MCODE', s, ['4 10 4', 'HELLO, WORLD 42', '%s %s' % (rom16, rom16), '3 2 1'])

def crc16(data, crc=0xFFFF):          # CRC-16/CCITT, as the example computes it
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = (crc << 1 ^ 0x1021 if crc & 0x8000 else crc << 1) & 0xFFFF
    return crc


long_text = '\n' + 'Q' * 127 + '\n' + 'Z' * 128 + '\nend\n'   # empty, 127, 128
s = run('CRC16', 'S" 123456789" CRC16 HEX U. DECIMAL\nS" 123456789" CRC16-F HEX U. DECIMAL\n'
        'FILE-CRC 100.TEXT\nFILE-CRC 100.LONG\nSAVE-ML 100.CRCML\nLOAD-ML 100.CRCML\n'
        'S" 123456789" CRC16 HEX U. DECIMAL ROUTINE ML2 = .\n',
        {'100.TEXT': 'Hello\nworld\n', '100.LONG': long_text})
check('CRC16', s, ['29B1\n29B1', '%04X' % crc16(b'Hello\nworld\n'),
                   '%04X' % crc16(long_text.encode()), '29B1 -1'],
      (file('100.CRCML') or '').startswith('12061407E2219A05450008720810B0DF09DF08E7'))

bad = [n for n, ok in results if not ok]
print('%d examples checked, %d failed' % (len(results), len(bad)))
sys.exit(1 if bad else 0)
