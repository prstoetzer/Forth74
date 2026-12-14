#!/usr/bin/env python3
"""The emulator's peripherals on their own, without a CPU: how records
are kept in host files, and how the serial port divides what arrives
into lines."""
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

bad = [n for n, ok in results if not ok]
print('%d emulator tests, %d failed' % (len(results), len(bad)))
sys.exit(1 if bad else 0)
