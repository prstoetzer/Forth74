#!/usr/bin/env python3
"""Load every library in lib/ under emulation, run the examples its own
header shows and more, and check what they show (and the files they
write).  The numbers were checked against Python (math, mpmath where it
mattered, numpy for the fits) and against published examples (Excel's
PRICE and YIELD for BONDS) when the libraries were written; here they
guard against regressions.

    python3 tests/t_libs.py [NAME ...]     only some of them
    python3 tests/t_libs.py --show NAME    print what a test shows
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import session

FILES = os.path.join(HERE, 'files_libs')
UNKNOWN = re.compile(r'^(L\d+: )?\S+ \?$', re.M)

def vrecs(tag, n, change=None):
    """n records of 60 characters; record change+1 altered."""
    out = []
    for i in range(n):
        r = ('%s %03d ' % (tag, i)).ljust(60, chr(65 + i % 26))
        out.append(r[:-1] + '!' if change == i else r)
    return ''.join(r + '\n' for r in out)


def fail_first(devices, name, status):
    """The drive answers status for the first opening of name for input."""
    bus, done = devices.bus, []

    def failing(dev, cmd, lun, buflen, data, flags=None):
        if cmd == 0 and len(data) > 3 and not done and data[2] & 0xC0 == 0x40 \
                and bytes(data[3:]).decode('latin1').strip() == name:
            done.append(1)
            return status, b''
        return bus(dev, cmd, lun, buflen, data, flags)
    devices.bus = failing


VA, VC, VD = vrecs('R', 45), vrecs('R', 45, 16), vrecs('R', 30)
VL, VM = vrecs('L', 400), vrecs('L', 400, 349)
VS, VT = vrecs('S', 80), vrecs('S', 80, 59)


# name, libraries to load first (in order), keys, extra files, wanted texts
TESTS = [
    ('STRINGS', ['STRINGS'], '''40 STRING N$  S" Ada" N$ $!
S" Hello, " N$ $@ & S" !" & TYPE
S" ABCDEFG" 2 LEFT$ TYPE SPACE S" ABCDEFG" 3 RIGHT$ TYPE SPACE
S" ABCDEFG" 3 2 SEG$ TYPE
S" HELLO WORLD" S" O" 1 POS . S" HELLO WORLD" S" O" 6 POS .
S" ABC" S" Z" 1 POS .
S" xy" 3 RPT$ TYPE S"   hi  " TRIM$ TYPE S" abc" UCASE$ TYPE
S" 12.5" VAL F. 42 STR$ TYPE 65 CHR$ TYPE S" A" ASC .
S" a,b,c" CHAR , SPLIT TYPE SPACE TYPE
''', None, ['Hello, Ada!', 'AB EFG', 'CD', '5 8', '0 ', 'xyxyxyhiABC', '12.5 42A65', 'a b,c']),
    ('FORMAT', ['STRINGS', 'FORMAT'], '''3.14159E0 FSTR$ TYPE SPACE 2.5E0 2 FIX$ TYPE
-3.14159E0 S" ###.##" USING TYPE
12345E0 S" ##.#" USING TYPE SPACE 1E0 FSTR$ TYPE SPACE 1.23E15 FSTR$ TYPE
0.125E0 S" #.##" USING TYPE
''', None, ['3.14159 2.50', ' -3.14', '**** 1 1.23E15', '0.13']),
    ('ARRAYS', ['ARRAYS'], '''3 4 2 FARRAY M  2.5E0 1 2 M F!  1 2 M F@ F.
1 OPTION-BASE  5 1 ARRAY V  7 5 V !  5 V @ .
2 3 4 3 ARRAY C3  9 2 3 4 C3 !  2 3 4 C3 @ .
6 V
''', None, ['2.5', '=7', '=9', 'Bad subscript']),
    ('INPUT', ['INPUT'], '''S" Freq MHz? " FINPUT F.
145.8
S" Name? " INPUT$ TYPE
Ada
12 6 FIELD  DIGIT VALIDATE  S" 100" DEFAULT  S" Watts:" INPUT# .
5
S" Sure? Y/N" YES? .
Y''', None, ['145.8', 'Ada', 'Watts:      5', '-1']),
    ('FORMULA', ['FORMULA'], '''0E FVALUE X  0E FVALUE Y  2E TO X
F( 3*X^2 - 2*X + 1 ) F.
F( Y = SQR(X^2+1) ) Y F.
: HYP ( F: a b -- c )  TO Y TO X  F( SQR(X*X+Y*Y) ) ;
3E 4E HYP F.
CALC 1/(2*PI*SQR(10E-6*100E-12))
S" X^2-1" EVAL F.
CALC ATAN2(1,1)*4
''', None, ['9.', '2.236067977', '5.', '5032921.21', '8.', '3.141592654']),
    ('EDITOR', ['EDITOR'], '''EDIT
: CUBE DUP DUP * * ;
3 CUBE .
{RUN}''', None, ['27']),
    ('RANDOM', ['RANDOM'], '''1234 SEED !  6 RND . 6 RND . 6 RND .
1 10 BETWEEN . 3 6 DICE .
1234 SEED !  6 RND .
''', None, ['=3 3 5', '=7 8', '=3']),
    ('LCD', ['LCD'], '''BAR-CHARS PAGE 18 30 20 METER
PAGE .( 4.7k) OHM EMIT
S" Hi" CENTER
''', None, ['4.7k']),
    # dots outside the 35 by 7 are left out; a bar is from the bottom
    ('CANVAS', ['LCD', 'CANVAS'], '''DOTS0 0 0 DOT 34 6 DOT 5 1 5 VLINE 10 7 VBAR 11 3 VBAR
12 0 VBAR -1 0 DOT 35 0 DOT 0 7 DOT 9 6 2 VLINE
0 COL@ . 34 COL@ . 5 COL@ . 10 COL@ . 11 COL@ . 12 COL@ . 9 COL@ .
0 0 DOT? . 1 0 DOT? . 35 0 DOT? . 99 COL@ .
5 3 DOT- 5 COL@ . 10 INVCOL 10 COL@ . 3 99 COL!
0 DRAW
''', None, ['=1 64 62 127 112 0 124', '=-1 0 0 0', '=54 0']),
    ('GAMES', ['RANDOM', 'GAMES'], '''1234 SEED ! SHUFFLED DEAL .CARD DEAL .CARD CARDS-LEFT .
0 HIGH-SCORE !  42 HIGH? . 41 HIGH? .
''', None, ['KH 7H 50', '-1 0']),
    ('PROB', ['PROB'], '''10 FACT F.   52 5 NCR F.   0.5E0 GAMMA F.
1E0 ERF F.   1.96E0 NORMAL F.
10 3 0.5E0 BINOMIAL F.    2 3E0 POISSON F.
5E0 GAMMA F.  0 FACT F.
''', None, ['3628800. 2598960. 1.772453851', '0.8427007929 0.9750021049',
            '0.1171875 0.2240418077', '24. 1.']),
    ('POLY', ['POLY'], '''CREATE P 1E0 F, -6E0 F, 11E0 F, -6E0 F,
2.5E0 P 3 POLY F.    2.5E0 P 3 SLOPE F.
1E0 -3E0 2E0 QUADRATIC . F. F.
1E0 2E0 5E0 QUADRATIC . F. F.
1E0 -6E0 11E0 -6E0 CUBIC . F. F. F.
''', None, ['=-0.375 -0.25', '=-1 1. 2.', '=0 2. -1.', '=3 1. 2. 3.']),
    # repeated roots come as often as they occur; near ones stay apart,
    # and a complex pair near the real axis is still a pair
    ('POLY-ROOTS', ['POLY'], '''1E -3E 3E -1E CUBIC . F. F. F.
2E -12E 24E -16E CUBIC . F. F. F.
1E -4E 5E -2E CUBIC . F. F. F.
1E -4.001E 5.003E -2.002E CUBIC . F. F. F.
1E -4.000001E 5.000003E -2.000002E CUBIC . F. F. F.
1E -4E 5.000001E -2.000002E CUBIC . F. F. F.
1E 0E 0E -8E CUBIC . F. F. F.
1E 0E 1E 0E CUBIC . F. F. F.
''', None, ['=3 1. 1. 1.', '=3 2. 2. 2.', '=3 1. 1. 2.', '=3 1. 1.001 2.', '=3 1. 1.000001 2.',
            '=1 0.001 1. 2.', '=1 1.732050808 -1. 2.', '=1 1. 0. 0.']),
    ('BIGINT', ['BIGINT'], '''BIG A  BIG B   30 A BFACT  A B.
100 A BFACT A BDIGITS .
2 64 A BPOW  A B.
A B BCOPY  7 B B*S  A B B+  B B.  7 A B/S .
''', None, ['265252859812191058636308480000000', '=158',
            '18446744073709551616', '147573952589676412928']),
    ('BASES', ['BASES'], '''255 .BASES
%1010 1 BIT? .   4660 SWAB .HEX   99 >BCD .HEX
5 >GRAY . 7 GRAY> .
''', None, ['FF', '11111111', '-1 ', '3412', '99', '7 5']),
    ('VECTOR', ['VECTOR'], '''1E 0E 0E  0E 1E 0E  CROSS V.
3E 4E 0E VLEN F.
1E 2E 3E  4E 5E 6E  DOT F.
1E 0E 0E 1E 1E 0E VANGLE F.
''', None, ['0. 0. 1.', '5.', '32.', '0.7853981634']),
    ('ODE', ['ODE'], ''': DECAY ( F: x -- ) FDROP 0 Y F@ -0.5E0 F* 0 Y' F! ;
' DECAY 1 EQUATIONS  1E0 0 Y F!  0E0 0.1E0 10 STEPS F.  0 Y F@ F.
''', None, ['1. 0.6065306', ]),
    # a table of fewer than two points is refused: one ran a loop over
    # 65 535 points past its end
    ('TABLE', ['TABLE'], '''TABLE NTC  -40E 336E3 POINT  0E 32.6E3 POINT  25E 10E3 POINT  85E 1.2E3 POINT
20E0 NTC LOOKUP F.     5E3 NTC INVERSE F.
-40E NTC LOOKUP F. 85E NTC LOOKUP F. 0E NTC LOOKUP F.
TABLE T1  1E 2E POINT  1.5E T1 LOOKUP F.
1.5E T1 INVERSE F.
TABLE T0  1E T0 LOOKUP F.
''', None, ['=14520. 59.09090909', '=336000. 1200. 32600.', '=Two points needed']),
    ('CONST', ['CONST'], '''C-LIGHT F.   K-B 300E0 F* F.
H-PLANCK C-LIGHT F* Q-E F/ F.
''', None, ['299792458.', '4.141947E-21', '1.239841984E-6']),
    ('FIT', ['FIT'], '''FIT0  1E 3E FIT+  2E 5E FIT+  3E 7.1E FIT+  LINEAR F. F. F.
FIT0  1E 3E FIT+  2E 12E FIT+  3E 27E FIT+  POWER F. F. F.
''', None, ['0.9999008674 2.05 0.9333333333', '1. 2. 3.']),
    ('FIT-OFFSET', ['FIT'], '''FIT0 100000000E 1E FIT+ 100000001E 3E FIT+ 100000002E 5E FIT+ LINEAR F. F. F.
''', None, ['=1. 2. -199999999.']),
    ('SORT', ['SORT'], '''CREATE A 5 , 3 , 9 , 1 ,   A 4 CSORT
A @ . A CELL+ @ . A 2 CELLS + @ . A 3 CELLS + @ .
A 4 9 BSEARCH .  A 4 4 BSEARCH .
''', None, ['1 3 5 9', '3 -1']),
    ('CSV', ['CSV'], '''S" 100.DATA" W/O OPEN-FILE THROW VALUE OUT
S" W1AW" ,$ 599 ,# 14.205E0 ,F  OUT WRITE-RECORD THROW
S" Ada, L" ,$ -7 ,# -1.5E-3 ,F  OUT WRITE-RECORD THROW
OUT CLOSE-FILE THROW
S" 100.DATA" R/O OPEN-FILE THROW VALUE IN
IN READ-RECORD THROW DROP  FIELD$ TYPE FIELD# . FFIELD F.
IN READ-RECORD THROW DROP  FIELD$ TYPE FIELD# . FFIELD F.
IN CLOSE-FILE THROW
''', None, ['W1AW599 14.205', 'Ada, L-7 -0.0015']),
    # a record that would pass 128 characters, or a field with a quote in
    # it, is refused and the record started again; BASE is left as it was
    ('CSV-LIMITS', ['CSV'], '''CREATE BUF 127 ALLOT  BUF 127 65 FILL
S" 100.DATA" W/O OPEN-FILE THROW VALUE OUT
BUF 127 ' ,$ CATCH . 2DROP #REC @ .
BUF 125 ,$ 99 ' ,# CATCH . DROP #REC @ .
S\\" A\\qB" ' ,$ CATCH . 2DROP #REC @ .
BUF 125 ,$ HEX 3039 ' ,# CATCH BASE @ DECIMAL . . DROP #REC @ .
S" OK" ,$ 42 ,# OUT WRITE-RECORD . OUT CLOSE-FILE .
''', None, ['=-18 0', '=-18 0', '=-2 0', '=16 -18 0', '=0 0'], {'100.DATA': '"OK",42\n'}),
    ('TEXT', ['TEXT'], '''0 DWELL !
S" Text too long for one line is broken between words, not inside them." WRAP
VIEW 100.NOTES
   ''', {'100.NOTES': 'first line\nsecond line\n'},
     ['Text too long for one line is', 'broken between words, not', 'first line', 'second line']),
    ('RTC', ['RTC'], '''TIME&DATE . . . . . .
NOW
0 45 9 1 7 2027 SET-TIME  NOW  RTC .
''', {'230.TIME': '2026,12,14,15,30,00\n'},
     ['2026 12 14 15 30 0', '2026-12-14 15:30:00', '2027-07-01 09:45:00', '230'],
     {'230.TIME': '2027,07,01,09,45,00\n'}),
    ('RTC-BACKPACK', ['RTC'], '''NOW
5 4 3 2 1 2027 SET-TIME  NOW  RTC .
''', None, ['2026-12-14 12:00:00', '2027-01-02 03:04:05', '100'], {},
     lambda d: (d.dialect.update({100: 'backpack'}), d.absent.add(230))),
    ('RTC-NONE', ['RTC'], '''NOW
0 0 0 1 1 2027 SET-TIME
''', None, ['No clock'], {}, lambda d: d.absent.add(230)),
    # in HEX the clock's numbers are still decimal, and BASE is HEX again
    # after, after an error too (Astra's review of 2.3.1: 2026 read as 8230)
    ('RTC-HEX', ['RTC'], '''HEX TIME&DATE . . . . . .  BASE @ DECIMAL .
HEX NOW BASE @ DECIMAL .
HEX 0 2D 9 1 7 7EB SET-TIME DECIMAL NOW
HEX 0 0 0 1D 2 7E9 ' SET-TIME CATCH BASE @ DECIMAL . .
HEX 0 0 0 1D 2 7E9 SET-TIME
BASE @ DECIMAL .
''', {'230.TIME': '2026,12,14,15,30,00\n'},
     ['7EA C E F 1E 0 16', '2026-12-14 15:30:00', '16', '2027-07-01 09:45:00', '16 -2',
      'Bad date', '16'],
     {'230.TIME': '2027,07,01,09,45,00\n'}),
    ('RTC-HEX-BACKPACK', ['RTC'], '''HEX NOW BASE @ DECIMAL .
''', None, ['2026-12-14 12:00:00', '16'], {},
     lambda d: (d.dialect.update({100: 'backpack'}), d.absent.add(230))),
    # SET-TIME takes only a date and time that can be: 29 February in a
    # leap year, not in 2025; no 31 April, no minute 60, no hour 24
    ('RTC-CALENDAR', ['RTC'], '''0 0 0 29 2 2028 SET-TIME NOW
0 0 0 29 2 2025 SET-TIME
0 0 0 31 4 2027 SET-TIME
0 0 0 30 4 2027 SET-TIME NOW
0 60 0 1 1 2027 SET-TIME
0 0 24 1 1 2027 SET-TIME
59 59 23 31 12 2099 SET-TIME NOW
0 0 0 1 1 1999 SET-TIME
''', None, ['2028-02-29 00:00:00', 'Bad date', 'Bad date', '2027-04-30 00:00:00',
            'Bad date', 'Bad date', '2099-12-31 23:59:59', 'Bad date'], {}),
    # the model's clock takes what the HEXTIr takes: any day 1-31, one past
    # the month's end running into the next; not a date without a time
    ('RTC-RAW', ['RTC'], '''S" 230" W/O OPEN-FILE THROW DROP
S" 2025,02,29,12,00,00" 1 WRITE-LINE THROW 1 CLOSE-FILE THROW NOW
S" 230" W/O OPEN-FILE THROW DROP
S" 2026,12,14" 1 WRITE-LINE 1 CLOSE-FILE THROW .
NOW
''', None, ['2025-03-01 12:00:00', '-546', '2025-03-01 12:00:00'], {}),
    # UTC from a clock on another zone's time, across midnight, a month's
    # end, a leap day and a year's end
    ('RTC-UTC', ['RTC'], '''0 30 22 31 12 2026 SET-TIME  -300 TO ZONE  UTC&DATE . . . . . .
60 TO ZONE  UTC&DATE . . . . . .
0 10 0 1 3 2028 SET-TIME  UTC&DATE . . . . . .
0 10 0 1 3 2027 SET-TIME  UTC&DATE . . . . . .
0 10 0 1 1 2027 SET-TIME  UTC&DATE . . . . . .
-330 TO ZONE  0 45 18 28 2 2027 SET-TIME  UTC&DATE . . . . . .
0 TO ZONE  UTC&DATE . . . . . .
''', None, ['2027 1 1 3 30 0', '2026 12 31 21 30 0', '2028 2 29 23 10 0',
            '2027 2 28 23 10 0', '2026 12 31 23 10 0', '2027 3 1 0 15 0',
            '2027 2 28 18 45 0'], {}),
    # VERIFY: record counts and checksums, the first record that differs
    # (in parts, when memory is short, down to 271 bytes free, where a part
    # is a record or two; the file just compared goes on to give the next
    # part, so only the other is read again from its start), and BACKUP,
    # which writes over an older copy but not over the original under
    # another name; with 260 bytes free, Dictionary full.  From the review
    # of 2.3.2: records compared as they are, not by a checksum ("Item AP"
    # and "Item B1" had the same one), and a backup whose copy cannot be
    # looked at (status 5, the first time) is not written over
    ('VERIFY', ['VERIFY'], """S" 100.A" FILE-SUM . .
VERIFY 100.A 100.B
VERIFY 100.A 100.C
VERIFY 100.A 100.D
VERIFY 100.D 100.A
HERE 4500 ALLOT  VERIFY 100.L 100.M  HERE SWAP - NEGATE ALLOT
BACKUP 100.A 100.Z
BACKUP 100.A 100.Z
BACKUP 100.A 100./A
BACKUP 100.C 100.Z
VERIFY 100.C 100.Z
VERIFY 100.AP 100.B1
BACKUP 100.AP 100.B1
VERIFY 100.AP 100.B1
BACKUP 100.NEW 100.KEEP
UNUSED 271 - ALLOT  VERIFY 100.S 100.T  BACKUP 100.A 100.N
UNUSED 260 - ALLOT  BACKUP 100.L 100.P
""", {'100.A': VA, '100.B': VA, '100.C': VC, '100.D': VD, '100.L': VL, '100.M': VM, '100.S': VS, '100.T': VT,
      '100.AP': 'Item AP\n', '100.B1': 'Item B1\n', '100.NEW': 'New file\n', '100.KEEP': 'Keep me\n'},
     ['=45 19145', '=Same: 45 records', '=Differ at record 17', '=Differ at record 31',
      '=Differ at record 31', '=Differ at record 350', '=Copied and checked: 45 records',
      '=Up to date: 45 records', '=Up to date: 45 records',
      '=Copied and checked: 45 records', '=Same: 45 records', '=Differ at record 1',
      '=Copied and checked: 1 records', '=Same: 1 records', 'I/O error 5',
      '=Differ at record 60', 'Dictionary full'],
     {'100.A': VA, '100.Z': VC, '100.N': VA, '100.B1': 'Item AP\n', '100.KEEP': 'Keep me\n'},
     lambda d: fail_first(d, 'KEEP', 5)),
    # ROTATE: three generations; a file unchanged since its newest copy
    # makes none; each change moves the copies along, the oldest written over
    ('ROTATE', ['VERIFY', 'ROTATE'], '''3 ROTATE 100.A 100.G
3 ROTATE 100.A 100.G
3 ROTATE 100.C 100.G
3 ROTATE 100.D 100.G
3 ROTATE 100.A 100.G
1 ROTATE 100.C 100.ONE
''', {'100.A': VA, '100.C': VC, '100.D': VD},
     ['=Copied and checked: 45 records', '=Up to date: 45 records',
      '=Copied and checked: 30 records'],
     {'100.G1': VA, '100.G2': VD, '100.G3': VC, '100.ONE1': VC, '100.ONE2': None}),
    # ROTATE refuses a file named as one of its generations, however the name
    # is written, before anything moves (Astra's review of 2.3.4b: the copies
    # wrote over it, then compared it with itself); a file that is not there
    # moves nothing; with no first generation the older ones stay as they
    # are; a file whose name ends in 2 but is no backup is copied as usual
    ('ROTATE-SAFE', ['VERIFY', 'ROTATE'], '''2 ROTATE 100.LB2 100.LB
2 ROTATE 100../lb2 100.LB
3 ROTATE 100.NONE 100.OLD
3 ROTATE 100.A 100.OLD
2 ROTATE 100.LOG2 100.LG
''', {'100.LB1': 'stale\n', '100.LB2': 'current\n', '100.OLD2': 'two\n', '100.OLD3': 'three\n',
      '100.A': 'new\n', '100.LOG2': 'log two\n', '100.LG1': 'first\n'},
     ['=Source is a backup', 'I/O error 3', '=Copied and checked: 1 records'],
     {'100.LB1': 'stale\n', '100.LB2': 'current\n', '100.OLD1': 'new\n', '100.OLD2': 'two\n',
      '100.OLD3': 'three\n', '100.LG1': 'log two\n', '100.LG2': 'first\n'}),
    # the same on a BackPack, the name in small letters, and with a / after
    # it (the review of 2.3.4c: both files went stale on either drive)
    ('ROTATE-BP', ['VERIFY', 'ROTATE'], '2 ROTATE 100.lb2 100.LB\n2 ROTATE 100.LB2/ 100.LB\n',
     {'100.LB1': 'stale\n', '100.LB2': 'current\n'}, ['=Source is a backup', '=Bad file name'],
     {'100.LB1': 'stale\n', '100.LB2': 'current\n', '100.LB3': None},
     lambda d: d.dialect.update({100: 'backpack'})),
    # names a drive reads as one of the generations (the review of 2.3.4c:
    # the copies wrote over the file, or left it stale): a / at the end, so
    # that nothing is left of the name, blanks around it, dots after it;
    # FIELD.A1 is not BACK.A1, though both end in A1; a backup name of 18
    # characters is used as it is, one of 19 refused (it was cut to 18)
    ('ROTATE-NAMES', ['VERIFY', 'ROTATE'], '''2 ROTATE 100.LB2/ 100.LB
S" 100.LB2 " S" 100.LB" 2 (ROTATE)
S" 100. lb2.." S" 100.LB" 2 (ROTATE)
S" 100.LB2/." S" 100.LB" 2 (ROTATE)
3 ROTATE 100.FIELD.A1 100.BACK.A
1 ROTATE 100.A 100.ABCDEFGHIJKLMN
1 ROTATE 100.LB1 100.ABCDEFGHIJKLMNO
''', {'100.LB1': 'stale\n', '100.LB2': 'current\n', '100.FIELD.A1': 'field\n', '100.A': 'new\n'},
     ['=Bad file name', '=Source is a backup', '=Copied and checked: 1 records'],
     {'100.LB1': 'stale\n', '100.LB2': 'current\n', '100.LB3': None, '100.BACK.A1': 'field\n',
      '100.ABCDEFGHIJKLMN1': 'new\n', '100.ABCDEFGHIJKLMNO1': None}),
    # an empty line is written as one space, which a HEXTIr keeps: the copy
    # is read back with a line of one space as an empty one (the review of
    # 2.3.4b found BACKUP reporting a difference for a blank line)
    ('VERIFY-BLANK', ['VERIFY'], '''BACKUP 100.B 100.B2
VERIFY 100.B 100.B2
''', {'100.B': 'first\n\nthird\n'},
     ['=Copied and checked: 3 records', '=Same: 3 records'], {'100.B2': 'first\n \nthird\n'}),
    ('TIME', ['TIME'], '''12.3045E0 HMS> F.      12.5125E0 >HMS F.     1 2 3 HMS>S D.
3723. S>HMS .HMS
''', None, ['12.5125 12.3045 3723', '1:02:03']),
    ('TIME-RANGE', ['TIME'], '''600 0 0 HMS>S D.
2160000. S>HMS .HMS
32767 59 59 HMS>S 2DUP D. S>HMS .HMS
117964800. ' S>HMS CATCH . 2DROP
''', None, ['=2160000', '=600:00:00', '=117964799 32767:59:59', '=-11']),
    ('DATES', ['DATES'], '''13 12 2026 DOW .   1 1 2026 31 12 2026 DAYS .
13 12 2026 90 +DAYS .DATE SPACE  S" 2024-02-28" >DATE 1 +DAYS .DATE
31 1 2026 28 2 2026 D360 .  2027 EASTER . .  2 2024 MDAYS .  2100 LEAP? .
''', None, ['0 364', '2027-03-13 2024-02-29', '28 3 28 29 0']),
    ('FINANCE', ['FINANCE'], '''360E0 TO N 6.5E0 TO I%YR 250000E0 TO PV 0E0 TO FV
SOLVE-PMT PMT F.  SOLVE-I I%YR F.  SOLVE-N N F.
1 12 AMORT F. F. F.
6E0 12 EFF% F.  6.1677811864E0 12 NOM% F.  6E0 CONT% F.
CLEAR-TVM 10E0 TO N 5E0 TO I%YR 1 TO P/YR -100E0 TO PMT
SOLVE-FV FV F. BEG SOLVE-FV FV F. END
431.4577386E0 TO N 12 TO P/YR 250000E0 TO PV -1500E0 TO PMT 0E0 TO FV
SOLVE-I I%YR F.
''', None, ['-1580.170059 6.5 360.', '247205.6863 -2794.313672', '-16167.72703',
            '6.167781186 6. 6.183654655', '1257.789254 1320.678716', '6.5']),
    # an exact answer at a bracket's end is found; a failed solve leaves
    # I%YR as it was
    ('FINANCE-SOLVE', ['FINANCE'], '''1 TO P/YR 1E TO N 100E TO PV -110E TO FV 0E TO PMT
10E (RES) F. SOLVE-I I%YR F.
7.5E TO I%YR 100E TO FV ' SOLVE-I CATCH . I%YR F.
''', None, ['=0. 10.', '=-46 7.5']),
    ('CASHFLOW', ['CASHFLOW'], '''CF-CLEAR  -1000E0 CF0  300E0 1 CF  400E0 3 CF  10E0 NPV F.  IRR F.
10E0 12E0 MIRR F.   PAYBACK F.   10E0 DPAYBACK F.   10E0 PINDEX F.
10E0 NFV F.
CF-CLEAR -1000E0 CF0 100E0 2 CF 200E0 1 CF IRR F.
''', None, ['177.0370876 17.57145844', '15.36372079 2.75 3.352', '1.177037088', '259.2',
            '-32.01668294']),
    # an exact IRR; a failed MIRR leaves the flows as they were; an empty
    # set of flows is refused
    ('CASHFLOW-EDGE', ['CASHFLOW'], '''-100E CF0 110E 1 CF 10E NPV F. IRR F.
-100E 5E ' MIRR CATCH . FDROP FDROP (SIGN) . 0E NPV F.
CF-CLEAR 10E ' NPV CATCH . FDROP ' IRR CATCH . ' PAYBACK CATCH .
10E ' DPAYBACK CATCH . FDROP
''', None, ['=0. 10.', '=-46 0 10.', '=-24 -24 -24', '=-24']),
    ('BUSINESS', ['BUSINESS'], '''80E0 100E0 MARKUP F. 80E0 100E0 MARGIN F. 80E0 25E0 MARGIN>PRICE F.
1234567.891E0 MONEY. -0.5E0 MONEY. 999E0 MONEY. 1000E0 MONEY.
10000E0 1000E0 5E0 2 SOYD F. F. 10000E0 1000E0 5E0 2 SL F. F.
10000E0 1000E0 5E0 200E0 5 DB F. F.
50000E0 10E0 4E0 BREAKEVEN F. 100E0 200E0 5E0 CAGR F. 25E0 MARKUP>MARGIN F.
''', None, ['25. 20. 106.6666667', '1,234,567.89 -0.50 999.00 1,000.00',
            '4600. 2400. 6400. 1800.', '1000. 296.', '8333.333333 14.8698355 20.']),
    ('BONDS', ['DATES', 'BONDS'], '''2 TO FREQ  0 TO BASIS  5.75E0 TO CPN%  6.5E0 TO YLD%
15 2 2008 15 11 2017 BOND  PRICE F.  ACCRUED F.  #CPN .
DURATION F. MDURATION F.
1 TO BASIS 15 2 2008 15 11 2017 BOND PRICE F.
0 TO BASIS 15 2 2008 15 11 2016 BOND  95.04287E0 YIELD F.
''', None, ['94.63436162 1.4375 20', '7.416484696 7.183036026', '94.63544921',
            '6.500000688']),
    ('BONDS-EDGE', ['DATES', 'BONDS'], '''2 TO FREQ 0 TO BASIS 5E TO CPN% 0E TO YLD%
15 2 2026 15 2 2028 BOND #CPN . ACCRUED F. PRICE F.
: TEN 10E F- ;  ' TEN DUP BRACKET FSOLVE F.
6.5E TO YLD% -5E ' YIELD CATCH . FDROP YLD% F.
''', None, ['=4 0. 110.', '=10.', '=-46 6.5']),
    ('BIGINT-ZERO', ['BIGINT'], '''BIG A 12345 A B! 0 A B*S A B. A BDIGITS .
''', None, ['=0 1']),
    # the boundaries, once a release: lines of 79, 80 and 81 characters for
    # the editor and records of 127, 128 and 129 for the drive, a blank line,
    # a last line without a newline, failed opens; the bytes on the drive,
    # the editor's file name, BASE and both stacks after them all
    ('BOUNDARIES', ['EDITOR', 'CSV'], '''CREATE BUF 130 ALLOT  BUF 130 CHAR A FILL
S" 100.E79" (LOAD) LINES . 0 LINE C@ . 1 LINE C@ . 2 LINE C@ . 3 LINE COUNT TYPE
S" 100.W" (WRITE)
S" 100.E81" ' (LOAD) CATCH . 2DROP LINES . (FILE) COUNT TYPE
S" 100.NONE" ' (LOAD) CATCH . 2DROP LINES . (FILE) COUNT TYPE
S" 100.R" W/O OPEN-FILE THROW VALUE F
BUF 127 F WRITE-LINE . BUF 128 F WRITE-LINE . BUF 129 F WRITE-LINE .
BUF 126 ,$ F WRITE-RECORD .  F CLOSE-FILE .
S" 100.R" R/O OPEN-FILE THROW TO F
BUF 129 F READ-LINE . . .
S" 100.E79" R/O OPEN-FILE . DROP
BUF 129 F READ-LINE . . .
F READ-RECORD . . #REC @ .
BUF 129 F READ-LINE . . .
F CLOSE-FILE .  S" 100.NONE" R/O OPEN-FILE . DROP  BASE @ .
''', {'100.E79': 'a' * 79 + '\n\n' + 'b' * 80 + '\nend', '100.E81': 'x' * 81 + '\n'},
     ['=4 79 0 80 end', 'Saved', '=-2 4 100.W', '=-515 4 100.W', '=0 0 -520', '=0 0',
      '=0 -1 127', '=-258', '=0 -1 128', '=0 -1 128', '=0 0 0', '=0 -515 10'],
     # an empty line is written to a file as one space (WRITE-LINE)
     {'100.W': 'a' * 79 + '\n \n' + 'b' * 80 + '\nend\n', '100.E81': 'x' * 81 + '\n',
      '100.R': 'A' * 127 + '\n' + 'A' * 128 + '\n"' + 'A' * 126 + '"\n'}),
    ('BITSET', ['BITSET'], '''17 BITSET B
0 B BS+ . 7 B BS+ . 8 B BS+ . 16 B BS+ .
0 B BS+ . 7 B BS- 7 B BS? . 8 B BS? . 16 B BS? .
B BS0 0 B BS? . 16 B BS? .
17 B ' BS+ CATCH . 2DROP  -1 B ' BS? CATCH . 2DROP
0 ' BITSET CATCH . DROP
''', None, ['=-1 -1 -1 -1', '=0 0 -1 -1', '=0 0', '=-24 -24', '=-24']),
    # a square counts when its record ends; case does not matter; a square
    # that is not one, MY_GRIDSQUARE and text in a comment are left out
    ('GRIDSET', ['BITSET', 'GRIDSET'], '''TALLY 100.LOGADI
S" AA00" WORKED? . S" RR99" WORKED? . S" fm18" WORKED? .
S" EM42" WORKED? . S" EN82" WORKED? . S" AB00" WORKED? .
S" RR99" GINDEX . S" AA00" GINDEX .  S" ZZ00" ' GINDEX CATCH . 2DROP
TALLY 100.BIG
UNUSED .
''', {'100.LOGADI': 'Forth74 LOGBOOK <ADIF_VER:5>3.1.4 <PROGRAMID:7>FORTH74 <EOH>\n'
                    '<QSO_DATE:8>20260101 <CALL:4>W1AW \n<GRIDSQUARE:6>fm18lv <EOR>\n'
                    '<GRIDSQUARE:4>FM18 <COMMENT:16><GRIDSQUARE:4>AB <EOR>\n'
                    '<GRIDSQUARE:4>ZZ00 <EOR>\n<GRIDSQUARE:4>AA00 <EOR>\n'
                    '<MY_GRIDSQUARE:4>EN82 <GRIDSQUARE:4>RR99 <EOR>\n'
                    '<CALL:4>W1AW <EOR>\n<GRIDSQUARE:4>EM42 \n',
          '100.BIG': ''.join('<GRIDSQUARE:4>A%s%02d <EOR>\n' % (chr(65 + i // 100), i % 100)
                             for i in range(301))},
     ['=3 grids', '=-1 -1 -1', '=0 0 0', '=32399 0 -24', '=301 grids']),
    # an 80-character line goes in and out unchanged; a file that will not
    # do (missing, a line over 80) leaves the source and its name alone and
    # the file closed
    ('EDITOR-FILES', ['EDITOR'], '''S" 100.EDIT" (LOAD) LINES . 0 LINE C@ .
S" 100.OUT" (WRITE)
S" 100.MISSING" ' (LOAD) CATCH . 2DROP (FILE) COUNT TYPE SPACE LINES .
S" 100.LONG" ' (LOAD) CATCH . 2DROP (FILE) COUNT TYPE SPACE LINES .
S" 100.OUT" (LOAD) LINES . (FILE) COUNT TYPE
S" 100.LONG" (LOAD)
''', {'100.EDIT': 'A' * 80 + '\nZ\n', '100.LONG': 'short\n' + 'B' * 81 + '\n'},
     ['=2 80', 'Saved', '=-515 100.OUT 2', '=-2 100.OUT 2', '=2 100.OUT', 'Line over 80'],
     {'100.OUT': 'A' * 80 + '\nZ\n', '100.LONG': 'short\n' + 'B' * 81 + '\n'}),
]


def run(libs, keys, files=None, setup=None):
    if os.path.isdir(FILES):
        shutil.rmtree(FILES)
    os.makedirs(FILES)
    for name in os.listdir(os.path.join(ROOT, 'lib')):
        shutil.copy(os.path.join(ROOT, 'lib', name), os.path.join(FILES, '100.' + name))
    for k, v in (files or {}).items():
        with open(os.path.join(FILES, k), 'w') as f:
            f.write(v)
    s = session.Session(files_dir=FILES)
    if setup:
        setup(s.t.devices)
    s.stop = s.enter('0 DWELL !\n' + ''.join('INCLUDE 100.%s\n' % l for l in libs) + keys,
                     max_cycles=3_000_000_000)
    return s


BANNER = re.compile(r'^Forth74 \S+ (cold|warm) ')


def text(s):
    """What the display showed, without the commands and the banner (so that
    a wanted text cannot be found in the version number)."""
    return '\n'.join(l.replace(' [key]', '') for l in s.t.transcript
                     if not l.startswith('> ') and not BANNER.match(l))


def flat(s):
    return text(s).replace('\n', '')


def main(argv):
    show = '--show' in argv
    names = [a.upper() for a in argv if not a.startswith('--')]
    fails = 0
    for test in TESTS:
        name, libs, keys, files, wants = test[:5]
        want_files = test[5] if len(test) > 5 else {}
        setup = test[6] if len(test) > 6 else None
        if names and name not in names and name.split('-')[0] not in names:
            continue
        # every test ends with both stacks empty and stops for want of keys
        s = run(libs, keys.rstrip('\n') + '\nDEPTH . FDEPTH .\n', files, setup)
        out = text(s)
        lines = out.split('\n')
        missing = [w for w in wants if ((w[1:] not in lines) if w.startswith('=')
                                        else (w not in out and w not in flat(s)))]
        if lines[-1].strip() != '0 0':
            missing.append('stacks not empty at the end: %r' % lines[-1])
        if s.stop != 'input exhausted':
            missing.append('stopped: %r' % s.stop)
        for fname, want in want_files.items():
            path = os.path.join(FILES, fname)
            got = open(path, 'rb').read().decode('latin-1') if os.path.exists(path) else None
            if got != want:
                missing.append('%s holds %r' % (fname, got if got is None else got[:120]))
        bad = UNKNOWN.search(out) or 'Bad formula' in out or 'Error' in out
        if name == 'ARRAYS':           # this one means to stop with Bad subscript
            bad = UNKNOWN.search(out)
        ok = not missing and not s.t.violations and not bad
        fails += not ok
        print('%-14s %s' % (name, 'ok' if ok else 'FAIL'))
        if show or not ok:
            if missing:
                print('    missing: %r' % missing)
            if s.t.violations:
                print('    violations: %r' % s.t.violations)
            print('    ' + '\n    '.join(out.split('\n')[-14:]))
    print('libraries: %d failed' % fails)
    return fails


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv[1:]) else 0)
