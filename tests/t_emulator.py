#!/usr/bin/env python3
"""The emulator's peripherals on their own, without a CPU: how records
are kept in host files, and how the serial port divides what arrives
into lines."""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'emulator'))
import ti74periph as periph

results = []


def check(name, ok, extra=''):
    results.append((name, ok))
    print('%-38s %s %s' % (name, 'ok' if ok else 'FAIL', extra if not ok else ''))


# --- records in host files: text when every record is printable text,
# the binary container otherwise, and back again unchanged
d = tempfile.mkdtemp()
path = os.path.join(d, 'F')


def keep(recs, reclen=128):
    periph.write_records(path, reclen, recs)
    raw = open(path, 'rb').read()
    return raw, periph.read_records(path)


raw, (n, got) = keep([b'first line', b'second'])
check('text records stay a text file', raw == b'first line\nsecond\n'
      and got == [b'first line', b'second'], repr(raw))
# a text first line that starts as the container does goes in the container
recs = [b'TI74FILE format notes', b'line two']
raw, (n, got) = keep(recs)
check('a first line like the container', raw.startswith(periph.MAGIC + bytes([128, 0]))
      and got == recs and n == 128, repr(got))
recs = [b'\x00\x01\xff', b'', b'a\rb', b'tab\there']
raw, (n, got) = keep(recs, reclen=40)
check('binary records, length kept', raw.startswith(periph.MAGIC) and got == recs and n == 40,
      repr(got))
raw, (n, got) = keep([])
check('no records', raw == b'' and got == [], repr(raw))
open(path, 'wb').write(b'one\r\ntwo\rthree\n')
check('CR LF, CR and LF all end lines', periph.read_records(path)[1] == [b'one', b'two', b'three'])
shutil.rmtree(d)

# --- the serial port: the first line end wins, a line longer than the
# buffer comes in parts, and CR LF split between two reads is one end
s = periph.Serial('offline')
s.inbuf = b'first\nsecond\r\n'
got = [s.receive(128), s.receive(128), s.receive(128)]
check('serial: the first line end wins', got == [b'first', b'second', b''], repr(got))
s.inbuf = b'ABCDEFGH\r\n'
got = [s.receive(4), s.receive(4), s.receive(4)]
check('serial: a long line comes in parts', got == [b'ABCD', b'EFGH', b''], repr(got))
s.inbuf = b'ABCD\nEF'
got = [s.receive(4), s.receive(4)]
check('serial: a line as long as the buffer', got == [b'ABCD', b''] and s.inbuf == b'EF', repr(got))
s = periph.Serial('offline')
s.inbuf = b'one\r'
first = s.receive(128)
s.inbuf += b'\ntwo\n'
got = [first, s.receive(128)]
check('serial: CR, then LF in the next read', got == [b'one', b'two'], repr(got))
s = periph.Serial('loopback')
s.send(b'hello there')
got = [s.receive(5), s.receive(5)]
check('serial loopback', got == [b'hello', b''], repr(got))

# --- a drive as the HEXTIr: directories, the command channel, the catalogue
d = tempfile.mkdtemp()
st = periph.Storage(d)


def op(dev, name, mode=0x40):
    return dev.command(0, 1, 0, 128, bytes([0, 0, mode]) + name.encode())


def cmd(dev, c, data=b'', buflen=128):
    return dev.command(c, 1, 0, buflen, data)


op(st, 'NOTES', 0x80), cmd(st, 4, b'one'), cmd(st, 1)
r = [op(st, '', 0xC0)[0], cmd(st, 4, b'md GAMES, cd GAMES')[0], cmd(st, 3), cmd(st, 1)[0]]
check('drive: command channel', r == [0, 0, (0, st.VERSION), 0] and st.cwd == ['GAMES'], repr(r))
op(st, 'LUNAR', 0x80), cmd(st, 4, b'10 PRINT'), cmd(st, 1)
check('drive: a file in the directory', os.path.exists(os.path.join(d, 'GAMES', 'LUNAR')))
cat = [op(st, '$/')[0]] + [cmd(st, 3, buflen=30) for _ in range(3)] + [cmd(st, 1)[0]]
check('drive: catalogue of the root', cat == [0, (0, b'"    0",GAMES,D'), (0, b'"    4",NOTES,F'),
                                              (7, b''), 0], repr(cat))
cat = [op(st, '$L*')[0], cmd(st, 3, buflen=30), cmd(st, 3, buflen=30)[0], cmd(st, 1)[0]]
check('drive: catalogue with a pattern', cat == [0, (0, b'"    9",LUNAR,F'), 7, 0], repr(cat))
check('drive: catalogue for input only', op(st, '$', 0x80)[0] == 20)
r = [op(st, '', 0xC0)[0], cmd(st, 4, b'rn LUNAR=../LUNAR2')[0], cmd(st, 4, b'cd ..')[0],
     cmd(st, 4, b'cd ..')[0], cmd(st, 4, b'rn A B')[0], cmd(st, 4, b'rmdir GAMES')[0], cmd(st, 1)[0]]
check('drive: rename, cd .., rmdir', r == [0, 0, 0, 6, 1, 0, 0] and sorted(os.listdir(d))
      == ['LUNAR2', 'NOTES'], repr(r) + repr(os.listdir(d)))
check('drive: a directory will not open', (op(st, '', 0xC0), cmd(st, 4, b'md D'), cmd(st, 1),
                                           op(st, 'D'))[-1][0] == 3)
r = [op(st, 'LUNAR2')[0], cmd(st, 2)[0], cmd(st, 6, b'NOTES')[0], cmd(st, 6, b'NOTES')[0]]
check('drive: delete open and by name', r == [0, 0, 0, 3] and os.listdir(d) == ['D'], repr(r))
shutil.rmtree(d)

# --- as the BackPack drive, and as a drive with neither
d = tempfile.mkdtemp()
clock = periph.Clock()
bp = periph.Storage(d, 'backpack', clock)
op(bp, 'NOTES', 0x80), cmd(bp, 4, b'one'), cmd(bp, 1)
r = [op(bp, '', 0xC0)[0], cmd(bp, 4, b'md DOCS,ls')[0]] + [cmd(bp, 3) for _ in range(3)]
# (a record written is kept padded with spaces to the record length,
# 128 when the OPEN gives none, as on a real BackPack; the Universal
# BackPack Drive puts a command line in lower case before it acts on it)
check('backpack: ls', r[:2] == [0, 0] and sorted(r[2:4]) == [(0, b'NOTES,128,F'), (0, b'docs,0,D')]
      and r[4] == (7, b''), repr(r))
r = [cmd(bp, 4, b'rn NOTES DOCS/N')[0], cmd(bp, 4, b'rd DOCS')[0], cmd(bp, 4, b'md TOOLONGNM')[0],
     cmd(bp, 4, b'cd NOWHERE')[0], cmd(bp, 4, b'cd')[0], cmd(bp, 4, b'format')[0]]
check('backpack: rn, rd of a full directory', r == [0, 11, 23, 23, 23, 13], repr(r))
r = [cmd(bp, 4, b'tmset')[0], cmd(bp, 4, b'02,01,2027,03,04,05')[0],
     cmd(bp, 4, b'tmset 02,01,2027,03,04,05')[0], cmd(bp, 4, b'tm')[0], cmd(bp, 3)]
check('backpack: the clock', r[:4] == [16, 13, 0, 0] and r[4][1].startswith(b'2,1,2027,3,4,'),
      repr(r))
cmd(bp, 1)
check('backpack: no catalogue', op(bp, '$')[0] == 3)
# the UBPD's firmware opens only an 8.3 name, from its own directory
r = [op(bp, '../NOTES')[0], op(bp, 'MUCHTOOLONGNM')[0], op(bp, 'A.LONG')[0], op(bp, 'docs/n')[0]]
check('backpack: names it opens', r == [1, 1, 1, 0], repr(r))
pl = periph.Storage(d, 'plain')
check('plain: no command channel', op(pl, '', 0xC0)[0] == 1)
shutil.rmtree(d)

# --- the HEXTIr's clock
r = [op(clock, '', 0x80)[0], cmd(clock, 4, b'2030,6,7,8,9,10')[0], cmd(clock, 3)[0], cmd(clock, 1)[0],
     op(clock, '')[0], cmd(clock, 3), cmd(clock, 4, b'x')[0], cmd(clock, 1)[0], op(clock, '', 0)[0]]
check('clock: set, read, modes', r[:4] == [0, 0, 2, 0] and r[4] == 0
      and r[5][1].startswith(b'2030,06,07,08,09,1') and r[6:] == [20, 0, 2], repr(r))
check('clock: a bad time', (op(clock, '', 0x80), cmd(clock, 4, b'2030,13,1,0,0,0'), cmd(clock, 1))[1][0]
      == 34 and (op(clock, '', 0x80), cmd(clock, 4, b'1999,1,1,0,0,0'), cmd(clock, 1))[1][0] == 34)

# at a host time with a fraction of a second, the time set is the time
# read, and again after the offset is saved and the clock made afresh
# (Astra's review of 2.3.1: midnight became 23:59:59 the day before)
import datetime
fixed = lambda: datetime.datetime(2026, 12, 14, 17, 1, 2, 750000)
kept = []
c = periph.Clock(0, kept.append, fixed)
r = [op(c, '', 0xC0)[0], cmd(c, 4, b'2030,01,01,00,00,00')[0], cmd(c, 3)[1], cmd(c, 1)[0]]
again = periph.Clock(float(json.loads(json.dumps(kept[-1]))), None, fixed)
check('clock: midnight at a host time of .750 s', r == [0, 0, b'2030,01,01,00,00,00', 0]
      and again.text() == b'2030,01,01,00,00,00', repr(r) + repr(again.text()))
# as the HEXTIr: six numbers, any day 1-31 (29 February 2025 is 1 March,
# as the HEXTIr's own clock has it), no date without a time
r = []
for t in (b'2025,02,29,12,00,00', b'2025,02,31,00,00,00', b'2026,12,14', b'26,12,14,1,2,3',
          b'2026,12,14,-1,0,0', b'2026,12,32,0,0,0', b'2026,12,14,24,0,0'):
    op(c, '', 0xC0)
    r.append((cmd(c, 4, t)[0], cmd(c, 3)[1]))
    cmd(c, 1)
check('clock: the calendar as the HEXTIr has it',
      [x[0] for x in r] == [0, 0, 34, 0, 34, 34, 34]
      and r[0][1] == b'2025,03,01,12,00,00' and r[1][1] == b'2025,03,03,00,00,00'
      and r[3][1] == b'2026,12,14,01,02,03', repr(r))

bad = [n for n, ok in results if not ok]
print('%d emulator tests, %d failed' % (len(results), len(bad)))
sys.exit(1 if bad else 0)
