"""
ti74periph.py - DockBus peripherals for the TI-74 emulator, on the host.

The TI-74's PAB executor (CPU ROM F5AEh) sends each command as a message
- device, command, logical unit, record number, buffer length, data - and
waits for the device's answer: data and a status byte.  ti74sys.DockBus
carries that over the wire model; this module is the far end.  Each
device class takes (command, unit, record, buffer length, data) and
returns (status, answer bytes).

Commands, as BASIC and the IPB specification use them:
    00h OPEN     data: record length wanted (2 bytes, low first), the
                 attribute byte (bits 7-6: 01 input, 10 output, 11
                 update, 00 append), then the file name or options;
                 answer: record length (2), record number (2)
    01h CLOSE    02h DELETE the open file    03h READ a record
    04h WRITE a record    05h RESTORE (rewind)    06h DELETE by name
    07h RETURN STATUS    0Fh SET OPTIONS    10h TRANSMIT BREAK
BASIC's SAVE is OPEN for output with the program's length as the record
length, one WRITE of the program image and CLOSE; OLD is OPEN for input
with record length 0, so the device says how long the program is, then
one READ.  Device 0 command FFh (sent at RUN) is a reset nobody answers.

Storage keeps each TI-74 file as one host file of the same name: plain
text, one record per line, when every record is printable text; other-
wise a small binary container ("TI74FILE", the record length, then each
record with a two-byte length) so that program images survive.  A drive
answers as the HEXTIr does (its firmware's drive.cpp and catalog.cpp):
host folders are its directories, a path such as GAMES/LUNAR reaches
into them, OPEN with no name opens its command channel (cd, md, del or
rmdir, rn old=new, separated by commas; a read gives the version), and
"$" with a path or pattern opens the catalogue, a record '"  size",NAME,F'
(or D) for each entry.  Storage(folder, 'backpack') answers as the
BackPack drive of the Soigeneris HEXBUS adapter instead, as the
Universal BackPack Drive's firmware has it (cd, md, rd, rn old new, ls,
tm, and tmset with the time on its line; no catalogue), and keeps files as the real
one does: it reads a text file in raw blocks of the record length (128
if none asked for), with no regard for the ends of lines and FFh after
the end, and keeps a record written padded with spaces to the record
length, with no end of line, and an empty one not at all; 'plain'
answers as a drive with neither.  Clock is the HEXTIr's real-time clock (device 230): the host's
time, which a write of YYYY,MM,DD,HH,MM,SS moves by an offset.
"""
import datetime
import fnmatch
import os
import re
import socket

STATUS_OK = 0
E_OPTIONS, E_ATTR, E_NOTFOUND, E_NOTOPEN, E_OPEN = 1, 2, 3, 4, 5
E_EOF, E_LONG, E_BUFFER, E_CMD = 7, 8, 0x0C, 0x0D
E_WRITE_INPUT, E_READ_OUTPUT = 14, 15
MAGIC = b'TI74FILE'


def _printable(rec):
    return all(32 <= c < 127 or c == 9 for c in rec)


def read_records(path):
    """(record length, [records]) of a host file."""
    with open(path, 'rb') as f:
        d = f.read()
    if d.startswith(MAGIC):
        reclen = d[8] | d[9] << 8
        recs, i = [], 10
        while i + 2 <= len(d):
            n = d[i] | d[i + 1] << 8
            recs.append(d[i + 2:i + 2 + n])
            i += 2 + n
        return reclen, recs
    lines = d.replace(b'\r\n', b'\n').replace(b'\r', b'\n').split(b'\n')
    if lines and lines[-1] == b'':
        lines.pop()
    return max([len(l) for l in lines] + [80]), lines


def write_records(path, reclen, recs):
    # Escape a printable first record that would look like our binary format.
    if all(_printable(r) for r in recs) and not (recs and recs[0].startswith(MAGIC)):
        with open(path, 'wb') as f:
            f.write(b''.join(r + b'\n' for r in recs))
    else:
        with open(path, 'wb') as f:
            f.write(MAGIC + bytes([reclen & 0xFF, reclen >> 8 & 0xFF]))
            for r in recs:
                f.write(bytes([len(r) & 0xFF, len(r) >> 8]) + r)


def fat_name(folder, name):
    """The name of the entry in folder that is name whatever its case, as
    on the FAT of a HEXTIr or a BackPack; name itself when there is none."""
    try:
        for n in os.listdir(folder):
            if n.upper() == name.upper():
                return n
    except OSError:
        pass
    return name


def bp_name_ok(name, limit=8):
    """Whether the Universal BackPack Drive's firmware takes a name to
    OPEN: at most limit + 4 characters; after the last dot, if any, at
    most three; before it, at most limit (so ../LOGDEMO is refused)."""
    if len(name) > limit + 4:
        return False
    p = name.rfind('.')
    if p < 0:
        return True
    ext = len(name) - p
    return ext < 5 and len(name) - ext <= limit


def clock_fields(text, day_first=False):
    """The six numbers of a time written to a clock, YYYY,MM,DD,HH,MM,SS
    (day first on the BackPack), as a datetime, or None.  As the HEXTIr's
    clk_write takes them: six fields of digits; the year YY or from 2000;
    month 1 to 12; day 1 to 31 in any month, one past the month's end
    running into the next, as the HEXTIr's own clock (mktime) has it."""
    parts = text.decode('latin1').split(',')
    if len(parts) != 6 or not all(p.strip().isdigit() for p in parts):
        return None
    v = [int(p) for p in parts]
    if day_first:
        v[0], v[2] = v[2], v[0]
    y, mo, d, h, mi, sec = v
    if y < 100:
        y += 2000
    elif y < 2000:
        return None
    if not (1 <= mo <= 12 and 1 <= d <= 31 and h < 24 and mi < 60 and sec < 60):
        return None
    try:
        return datetime.datetime(y, mo, 1, h, mi, sec) + datetime.timedelta(days=d - 1)
    except (ValueError, OverflowError):
        return None


class Clock:
    """A real-time clock: the host's time plus an offset (seconds, with
    their fraction, so that a time set is the time read)."""
    kind = 'clock'

    def __init__(self, offset=0, on_set=None, host=datetime.datetime.now):
        self.offset = offset
        self.on_set = on_set
        self.host = host
        self.units = {}

    def describe(self):
        return 'clock (host time %+d s)' % round(self.offset)

    def now(self):
        return self.host() + datetime.timedelta(seconds=self.offset)

    def text(self, day_first=False):
        t = self.now()
        if day_first:                      # the UBPD's: no spaces, no leading zeros
            return ('%d,%d,%d,%d,%d,%d' % (t.day, t.month, t.year, t.hour, t.minute,
                                           t.second)).encode()
        return t.strftime('%Y,%m,%d,%H,%M,%S').encode()

    def set(self, text, day_first=False):
        """Sets the clock from YYYY,MM,DD,HH,MM,SS: a status (34 for a
        time the HEXTIr would refuse)."""
        t = clock_fields(text, day_first)
        if t is None:
            return 34
        self.offset = (t - self.host()).total_seconds()
        if self.on_set:
            self.on_set(self.offset)
        return STATUS_OK

    def command(self, cmd, lun, rec, buflen, data):
        f = self.units.get(lun)
        if cmd == 0:
            if len(data) < 3:
                return E_OPTIONS, b''
            if f is not None:
                return E_OPEN, b''
            mode = data[2] & 0xC0
            if not mode:
                return E_ATTR, b''                 # no appending to a clock
            self.units[lun] = mode
            return STATUS_OK, bytes([128, 0, 0, 0])[:max(buflen, 0)]
        if cmd == 0xFF:
            self.units = {}
            return None
        if f is None:
            return E_NOTOPEN, b''
        if cmd == 1:
            del self.units[lun]
            return STATUS_OK, b''
        if cmd == 3:
            return (STATUS_OK, self.text()[:buflen]) if f & 0x40 else (E_ATTR, b'')
        if cmd == 4:
            return self.set(bytes(data)) if f & 0x80 else 20, b''   # 20: not for output
        if cmd == 7:
            return STATUS_OK, bytes([0x10 | 2 << 2 | {0x40: 1, 0x80: 2, 0xC0: 3}[f]])
        return E_CMD, b''


class Storage:
    """Mass storage in a host folder (see the top of this file)."""
    kind = 'storage'
    VERSION = b'TI-74 emulator drive'

    def __init__(self, folder, dialect='hextir', clock=None):
        self.folder = folder
        self.dialect = dialect
        self.clock = clock or Clock()
        self.cwd = []
        os.makedirs(folder, exist_ok=True)
        self.units = {}

    def describe(self):
        return 'files in %s%s' % (self.folder, '' if self.dialect == 'hextir'
                                  else ' (%s)' % self.dialect)

    def _comps(self, name):
        """A path as directory names from the root, or None."""
        name = name.strip()
        if not name or '\\' in name:
            return None
        comps = [] if name.startswith('/') else list(self.cwd)
        for part in name.split('/'):
            if part in ('', '.'):
                continue
            if part == '..':
                if not comps:
                    return None                # the root has no parent
                comps.pop()
                continue
            if part.startswith('.'):
                return None
            comps.append(part)
        return comps

    def _host(self, comps):
        """The host path: names match whatever their case, as on FAT, and a
        new name keeps the case it is given."""
        if not comps:
            return None
        path = self.folder
        for c in comps:
            path = os.path.join(path, fat_name(path, c))
        return path

    def _path(self, name):
        return self._host(self._comps(name) or [])

    def _listing(self, comps):
        d = self._host(comps) if comps else self.folder
        if not os.path.isdir(d):
            return None
        out = []
        for n in sorted(os.listdir(d)):
            p = os.path.join(d, n)
            if not n.startswith('.'):
                isdir = os.path.isdir(p)
                out.append((n, 0 if isdir else os.path.getsize(p), isdir))
        return out

    @staticmethod
    def _size5(n):
        if n <= 99999:
            return '%5d' % n
        if len(str(n // 1024)) + 2 <= 5:
            return ('%d.%d' % (n // 1024, (n % 1024) * 10 // 1024)).rjust(5)
        return '?????'

    def _catalog(self, spec):
        spec = spec.strip() or '*'
        d, pat = spec.rsplit('/', 1) if '/' in spec else ('', spec)
        comps = self._comps(d or '/') if (d or '/' in spec) else list(self.cwd)
        listing = None if comps is None else self._listing(comps)
        if listing is None:
            return E_NOTFOUND
        return [('"%s",%s,%s' % (self._size5(sz), n, 'D' if isdir else 'F')).encode('latin1')
                for n, sz, isdir in listing if fnmatch.fnmatchcase(n, pat or '*')]

    def _run(self, f, text):
        """Commands written to the command channel: a status."""
        if self.dialect == 'backpack':
            return self._bp_line(f, text)
        for c in text.split(','):
            c = c.strip()
            if not c:
                continue
            word, _, arg = c.partition(' ')
            word, arg = word.lower(), arg.strip()
            st = self._hx(word, arg, c)
            if st:
                return st
        return STATUS_OK

    def _hx(self, word, arg, c):
        fail = 6                                    # HEXTIr: a file system error
        if word in ('cd', 'chdir'):
            comps = self._comps(arg) if arg else list(self.cwd)
            if comps is None or (comps and not os.path.isdir(self._host(comps))):
                return fail
            self.cwd = comps
            return STATUS_OK
        if word in ('md', 'mkdir', 'del', 'delete', 'rmdir'):
            h = self._path(arg)
            try:
                if word in ('md', 'mkdir'):
                    os.mkdir(h)
                elif os.path.isdir(h):
                    os.rmdir(h)
                else:
                    os.remove(h)
            except (OSError, TypeError):
                return fail
            return STATUS_OK
        if word in ('rn', 'rename', 'mv', 'move'):
            if '=' not in arg:
                return E_OPTIONS
            a, b = (self._path(x) for x in arg.split('=', 1))
            if not a or not b or not os.path.exists(a) or os.path.exists(b) \
                    or not os.path.isdir(os.path.dirname(b)):
                return fail
            os.rename(a, b)
            return STATUS_OK
        low = c.lower().replace(' ', '')
        if low in ('st', 'store') or low.startswith(('de=', 'dev=')):
            return STATUS_OK                        # the emulator keeps no settings
        return E_OPTIONS

    def _bp_line(self, f, text):
        """A line to the BackPack's command channel, as the Universal
        BackPack Drive's firmware (V1.20 RC) takes it: in lower case, cut
        into words at spaces and commas, each command taking the words
        after it.  23 for a command that fails or lacks its word, 16 for
        tmset without its six numbers on the same line, 11 for rd of a
        directory with files, 1 for ls of what is not a directory, 13 for
        a word that is no command; ls with a directory changes to it."""
        words = [w for w in re.split(r'[ ,]+', text.lower()) if w]
        if not words:
            return 23
        it = iter(words)
        for w in it:
            if w == 'cd':
                comps = self._comps(next(it, ''))
                if comps is None or (comps and not os.path.isdir(self._host(comps))):
                    return 23
                self.cwd = comps
            elif w == 'rn':
                a, b = self._path(next(it, '')), self._path(next(it, ''))
                if not a or not b or not os.path.exists(a) or os.path.exists(b) \
                        or not os.path.isdir(os.path.dirname(b)):
                    return 23
                os.rename(a, b)
            elif w == 'ls':
                a = next(it, None)
                if a is not None:
                    comps = self._comps(a)
                    if comps is None or (comps and not os.path.isdir(self._host(comps))):
                        return 23
                    self.cwd = comps
                listing = self._listing(list(self.cwd))
                if listing is None:
                    return 1
                f['answer'] = [('%s,%d,%s' % (n, sz, 'D' if isdir else 'F')).encode('latin1')
                               for n, sz, isdir in listing]
            elif w == 'md':
                h = self._path(next(it, ''))
                if not h or len(os.path.basename(h)) > 8 or os.path.exists(h) \
                        or not os.path.isdir(os.path.dirname(h)):
                    return 23
                os.mkdir(h)
            elif w == 'tm':
                f['time'] = True
            elif w == 'tmset':
                v = [next(it, None) for _ in range(6)]
                if None in v:
                    return 16
                self.clock.set(','.join(v).encode('latin1'), True)
            elif w == 'rd':
                h = self._path(next(it, ''))
                if not h or not os.path.isdir(h):
                    return 23
                if os.listdir(h):
                    return 11
                os.rmdir(h)
            else:
                return 13
        return STATUS_OK

    def command(self, cmd, lun, rec, buflen, data):
        f = self.units.get(lun)
        if cmd == 0:
            if len(data) < 3:
                return E_OPTIONS, b''
            if f is not None:
                return E_OPEN, b''
            want = data[0] | data[1] << 8
            attr = data[2]
            mode = attr & 0xC0
            name = data[3:].decode('latin1').strip()
            if not name:                                 # the command channel
                if self.dialect == 'plain':
                    return E_OPTIONS, b''
                self.units[lun] = {'cmd': True, 'answer': []}
                return STATUS_OK, bytes([255, 0, 0, 0])[:max(buflen, 0)]
            if name.startswith('$') and self.dialect == 'hextir':
                if mode != 0x40:
                    return 20, b''
                recs = self._catalog(name[1:])
                if isinstance(recs, int):
                    return recs, b''
                self.units[lun] = {'path': None, 'mode': mode, 'recs': recs, 'pos': 0,
                                   'reclen': 30, 'dirty': False}
                return STATUS_OK, bytes([30, 0, 0, 0])[:max(buflen, 0)]
            if self.dialect == 'backpack':      # the UBPD's firmware: an 8.3 name,
                if not bp_name_ok(name):        # or status 1, in its own directory
                    return E_OPTIONS, b''
                name = name.lstrip('/')
            path = self._path(name)
            if path is None:
                return E_OPTIONS, b''
            if os.path.isdir(path) or not os.path.isdir(os.path.dirname(path)):
                return E_NOTFOUND, b''
            recs, reclen = [], want or 0
            if mode in (0x40, 0xC0, 0x00):
                if os.path.exists(path):
                    stored, recs = read_records(path)
                    reclen = want or stored
                    if self.dialect == 'backpack' and lun and mode == 0x40:
                        # The BackPack reads a text file as it lies on the
                        # card, in blocks of the record length asked for
                        # (128 if none), CR and LF where they fall, the last
                        # block whole with FFh after the data: LINPUT gave
                        # 96, 128 and 32 characters on a real one.
                        with open(path, 'rb') as h:
                            raw = h.read()
                        if not raw.startswith(MAGIC):
                            reclen = want or 128
                            recs = [raw[i:i + reclen].ljust(reclen, b'\xff')
                                    for i in range(0, len(raw), reclen)]
                elif mode == 0x40:
                    return E_NOTFOUND, b''
            bp = self.dialect == 'backpack' and lun and mode in (0x80, 0x00)
            if bp:
                # The BackPack keeps a record written as it comes, padded
                # with spaces to the record length (128 if none was asked
                # for), with nothing after it, and an empty one not at all:
                # records of 0, 127 and 128 characters made 256 bytes.
                reclen = want or 128
                if mode == 0x80:
                    open(path, 'wb').close()
            if not reclen:
                reclen = 80
            self.units[lun] = {'path': path, 'mode': mode, 'recs': recs, 'pos': 0,
                               'reclen': reclen, 'dirty': mode == 0x80 and not bp,
                               'bp': bp}
            if mode == 0x00:
                self.units[lun]['pos'] = len(recs)
            return STATUS_OK, bytes([reclen & 0xFF, reclen >> 8 & 0xFF, 0, 0])[:max(buflen, 0)]
        if cmd == 6:
            path = self._path(data.decode('latin1'))
            if path is None or not os.path.isfile(path):
                return E_NOTFOUND, b''
            os.remove(path)
            return STATUS_OK, b''
        if cmd == 0xFF:
            self.units = {}
            return None
        if f is None:
            return E_NOTOPEN, b''
        if cmd == 1:
            if not f.get('cmd'):
                self._flush(f)
            del self.units[lun]
            return STATUS_OK, b''
        if f.get('cmd'):                                 # the command channel
            if cmd == 4:
                return self._run(f, bytes(data).decode('latin1')), b''
            if cmd == 3:
                if f.get('time'):
                    return STATUS_OK, self.clock.text(True)[:buflen]
                if self.dialect != 'backpack':
                    return STATUS_OK, self.VERSION[:buflen]
                if not f['answer']:
                    return E_EOF, b''
                return STATUS_OK, f['answer'].pop(0)[:buflen]
            if cmd == 7:
                return STATUS_OK, bytes([0x10 | 1 << 2 | 3])[:max(buflen, 1)]
            return E_CMD, b''
        if cmd == 2:
            if f['path'] is None:
                return E_CMD, b''
            del self.units[lun]
            if os.path.exists(f['path']):
                os.remove(f['path'])
            return STATUS_OK, b''
        if cmd == 3:
            if f['mode'] == 0x80:
                return E_READ_OUTPUT, b''
            if f['pos'] >= len(f['recs']):
                return E_EOF, b''
            r = f['recs'][f['pos']]
            f['pos'] += 1
            return STATUS_OK, r[:buflen]
        if cmd == 4:
            if f['mode'] == 0x40:
                return E_WRITE_INPUT, b''
            if len(data) > f['reclen']:
                return E_LONG, b''
            if f.get('bp'):
                if data:
                    with open(f['path'], 'ab') as h:
                        h.write(bytes(data).ljust(f['reclen'], b' '))
                return STATUS_OK, b''
            if f['pos'] < len(f['recs']):
                f['recs'][f['pos']] = bytes(data)
            else:
                f['recs'].append(bytes(data))
            f['pos'] += 1
            f['dirty'] = True
            return STATUS_OK, b''
        if cmd == 5:
            f['pos'] = 0
            return STATUS_OK, b''
        if cmd == 7:
            eof = 0x80 if f['pos'] >= len(f['recs']) else 0
            io = {0x40: 1, 0x80: 2, 0xC0: 3, 0x00: 2}[f['mode']]
            return STATUS_OK, bytes([eof | 0x10 | 1 << 2 | io])[:max(buflen, 1)]
        return E_CMD, b''

    def _flush(self, f):
        if f['dirty'] and f['path']:
            write_records(f['path'], f['reclen'], f['recs'])
            f['dirty'] = False

    def close_all(self):
        for f in self.units.values():
            if not f.get('cmd'):
                self._flush(f)
        self.units = {}


class Stream:
    """Base for printers and serial ports: OPEN with options, WRITE
    records out, READ records in."""
    kind = 'stream'
    newline = b'\r\n'

    def __init__(self):
        self.units = {}
        self.options = ''

    def send(self, rec):
        pass

    def receive(self, buflen):
        return b''

    def command(self, cmd, lun, rec, buflen, data):
        f = self.units.get(lun)
        if cmd == 0:
            if len(data) < 3:
                return E_OPTIONS, b''
            if f is not None:
                return E_OPEN, b''
            want = data[0] | data[1] << 8
            self.options = data[3:].decode('latin1')
            reclen = want or 128
            self.units[lun] = {'mode': data[2] & 0xC0, 'reclen': reclen}
            return STATUS_OK, bytes([reclen & 0xFF, reclen >> 8, 0, 0])[:max(buflen, 0)]
        if cmd == 0xFF:
            self.units = {}
            return None
        if f is None:
            return E_NOTOPEN, b''
        if cmd == 1:
            del self.units[lun]
            return STATUS_OK, b''
        if cmd == 3:
            if f['mode'] == 0x80:
                return E_READ_OUTPUT, b''
            return STATUS_OK, self.receive(buflen)
        if cmd == 4:
            if f['mode'] == 0x40:
                return E_WRITE_INPUT, b''
            self.send(bytes(data))
            return STATUS_OK, b''
        if cmd == 7:
            return STATUS_OK, bytes([0x10 | 2 << 2 | 3])[:max(buflen, 1)]
        if cmd in (0x0F, 0x10):
            if cmd == 0x0F:
                self.options = data.decode('latin1')
            return STATUS_OK, b''
        return E_CMD, b''


class Printer(Stream):
    """A printer: each record is a line of output, kept in memory for the
    user interface and appended to a host file."""
    kind = 'printer'

    def __init__(self, path=None, on_line=None):
        Stream.__init__(self)
        self.path = path
        self.on_line = on_line
        self.lines = []

    def describe(self):
        return 'printer' + (' -> %s' % self.path if self.path else '')

    def send(self, rec):
        text = rec.decode('latin1')
        self.lines.append(text)
        if self.path:
            with open(self.path, 'a', encoding='latin1', newline='\n') as f:
                f.write(text + '\n')
        if self.on_line:
            self.on_line(text)


class Serial(Stream):
    """A serial port.  mode 'loopback': what is written comes back;
    'tcp:HOST:PORT': a TCP connection to another program; 'listen:PORT':
    wait for one on that port.  A READ with nothing waiting answers no
    bytes, as an RS-232 interface does."""
    kind = 'serial'

    def __init__(self, mode='loopback'):
        Stream.__init__(self)
        self.mode = mode
        self.sock = None
        self.server = None
        self.inbuf = b''
        self.loop = []
        self.pending_lf = False

    def describe(self):
        return 'serial port: %s' % self.mode

    def _connect(self):
        if self.sock is not None:
            return True
        try:
            if self.mode.startswith('tcp:'):
                _, host, port = self.mode.split(':')
                self.sock = socket.create_connection((host, int(port)), timeout=2)
                self.sock.setblocking(False)
            elif self.mode.startswith('listen:'):
                if self.server is None:
                    self.server = socket.socket()
                    self.server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    self.server.bind(('127.0.0.1', int(self.mode.split(':')[1])))
                    self.server.listen(1)
                    self.server.setblocking(False)
                try:
                    self.sock, _ = self.server.accept()
                    self.sock.setblocking(False)
                except BlockingIOError:
                    return False
        except OSError:
            self.sock = None
            return False
        return self.sock is not None

    def send(self, rec):
        if self.mode == 'loopback':
            self.loop.append(rec)
            return
        if self._connect():
            try:
                self.sock.sendall(rec + self.newline)
            except OSError:
                self.sock = None

    def receive(self, buflen):
        if self.mode == 'loopback':
            return self.loop.pop(0)[:buflen] if self.loop else b''
        if self._connect():
            try:
                while True:
                    chunk = self.sock.recv(4096)
                    if not chunk:
                        self.sock = None
                        break
                    self.inbuf += chunk
            except BlockingIOError:
                pass
            except OSError:
                self.sock = None
        if self.pending_lf and self.inbuf:
            self.inbuf = self.inbuf.removeprefix(b'\n')
            self.pending_lf = False
        # First delimiter wins. Keep a long line's tail for the next read.
        i = min((j for j in (self.inbuf.find(b'\r'), self.inbuf.find(b'\n'))
                 if j >= 0), default=-1)
        if 0 <= i <= buflen:
            line, end = self.inbuf[:i], self.inbuf[i:]
            self.pending_lf = end == b'\r'
            self.inbuf = end[2:] if end.startswith(b'\r\n') else end[1:]
            return line
        if len(self.inbuf) >= buflen:
            line, self.inbuf = self.inbuf[:buflen], self.inbuf[buflen:]
            return line
        return b''


class Bus:
    """The devices plugged into the DockBus, by device number."""

    def __init__(self):
        self.devices = {}
        self.log = []

    def attach(self, number, device):
        self.devices[number] = device

    def detach(self, number):
        self.devices.pop(number, None)

    def answer(self, dev, cmd, lun, rec, buflen, data):
        self.log.append((dev, cmd, lun, len(data)))
        del self.log[:-200]
        if dev == 0 and cmd == 0xFF:
            for d in self.devices.values():
                d.command(0xFF, 0, 0, 0, b'')
            return None
        d = self.devices.get(dev)
        if d is None:
            return None                       # nobody answers: the TI-74 times out
        r = d.command(cmd, lun, rec, buflen, bytes(data))
        if r is None:
            return None
        st, ans = r
        return st, bytes(ans)[:buflen]

    def close_all(self):
        for d in self.devices.values():
            if hasattr(d, 'close_all'):
                d.close_all()

    def describe(self):
        return {n: d.describe() for n, d in sorted(self.devices.items())}
