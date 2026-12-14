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
record with a two-byte length) so that program images survive.
"""
import os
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


class Storage:
    """Mass storage in a host folder."""
    kind = 'storage'

    def __init__(self, folder):
        self.folder = folder
        os.makedirs(folder, exist_ok=True)
        self.units = {}

    def describe(self):
        return 'files in %s' % self.folder

    def _path(self, name):
        name = name.strip()
        if not name or '/' in name or '\\' in name or name.startswith('.'):
            return None
        return os.path.join(self.folder, name)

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
            path = self._path(data[3:].decode('latin1'))
            if path is None:
                return E_OPTIONS, b''
            recs, reclen = [], want or 0
            if mode in (0x40, 0xC0, 0x00):
                if os.path.exists(path):
                    stored, recs = read_records(path)
                    reclen = want or stored
                elif mode == 0x40:
                    return E_NOTFOUND, b''
            if not reclen:
                reclen = 80
            self.units[lun] = {'path': path, 'mode': mode, 'recs': recs, 'pos': 0,
                               'reclen': reclen, 'dirty': mode == 0x80}
            if mode == 0x00:
                self.units[lun]['pos'] = len(recs)
            return STATUS_OK, bytes([reclen & 0xFF, reclen >> 8 & 0xFF, 0, 0])[:max(buflen, 0)]
        if cmd == 6:
            path = self._path(data.decode('latin1'))
            if path is None or not os.path.exists(path):
                return E_NOTFOUND, b''
            os.remove(path)
            return STATUS_OK, b''
        if cmd == 0xFF:
            self.units = {}
            return None
        if f is None:
            return E_NOTOPEN, b''
        if cmd == 1:
            self._flush(f)
            del self.units[lun]
            return STATUS_OK, b''
        if cmd == 2:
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
        if f['dirty']:
            write_records(f['path'], f['reclen'], f['recs'])
            f['dirty'] = False

    def close_all(self):
        for f in self.units.values():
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
