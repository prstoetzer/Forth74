#!/usr/bin/env python3
"""
ti74emu.py - a TI-74 BASICALC emulator.  You supply TI's ROMs.

    python3 emulator/ti74emu.py [--roms DIR] [--cart FILE] [--ram-cart KB]
                                [--port N] [--no-browser] [--fresh]

It runs TI's own ROMs on the same machine model the Forth74 tests use
(tools/ti74sys.py: TMS70C46, HD44780 display, keyboard matrix, banked
system ROM, DockBus), in real time, and shows the TI-74 in your web
browser - or in a window of its own if pywebview is installed
(pip install pywebview).  Nothing else is needed but Python 3.8 or
later.

The ROM images are Texas Instruments' and are not included.  Give the
directory that holds c70009.ic2 (the 4 KB CPU ROM) and the 32 KB system
ROM with --roms or TI74_ROMS, or load them from the emulator's page; they
are then copied to the emulator's settings folder.

Memory is kept between sessions, as the TI-74's batteries keep it: on
the way out the emulator saves the whole machine and carries on from
there next time (--fresh starts with blank memory).  DockBus devices
are set up on the Peripherals page: folders as mass storage, a printer,
serial ports (a loopback plug, or TCP to another program).
"""
import argparse
import base64
import json
import os
import queue
import secrets
import shutil
import sys
import threading
import time
import webbrowser
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)
import ti74sys                      # noqa: E402
import ti74periph as periph         # noqa: E402
import font5x7                      # noqa: E402

CLOCK = 2_000_000                   # CPU cycles a second (4 MHz crystal / 2)
VERSION = '1.0'


def settings_dir():
    if sys.platform == 'win32':
        base = os.environ.get('APPDATA', os.path.expanduser('~'))
        return os.path.join(base, 'TI74Emu')
    if sys.platform == 'darwin':
        return os.path.expanduser('~/Library/Application Support/TI74Emu')
    base = os.environ.get('XDG_CONFIG_HOME', os.path.expanduser('~/.config'))
    return os.path.join(base, 'ti74emu')


# ---------------------------------------------------------------------------
# The machine, run in real time on its own thread
# ---------------------------------------------------------------------------
class Emulator:
    MIN_HOLD = 120_000              # an on-screen key stays down at least 60 ms

    def __init__(self, cfg_dir, roms_spec=None, cart_path=None, ram_cart_kb=None,
                 fresh=False):
        self.cfg_dir = cfg_dir
        os.makedirs(cfg_dir, exist_ok=True)
        self.cfg_path = os.path.join(cfg_dir, 'settings.json')
        self.cfg = {}
        if os.path.exists(self.cfg_path):
            try:
                self.cfg = json.load(open(self.cfg_path))
            except (OSError, ValueError):
                self.cfg = {}
        if cart_path:
            self.cfg['cart'] = os.path.abspath(cart_path)
            self.cfg.pop('ram_cart', None)
        if ram_cart_kb:
            self.cfg['ram_cart'] = int(ram_cart_kb)
            self.cfg.pop('cart', None)
        self.lock = threading.RLock()
        self.events = queue.Queue()
        self.m = None
        self.roms_desc = None
        self.error = None
        self.speed = float(self.cfg.get('speed', 1.0))
        self.paused = False
        self.quit = False
        self.held = {}              # key name -> cycle count when it may go up
        self.release_wanted = set()
        self.version = 0
        self.printer_lines = []
        self.bus = periph.Bus()
        self.trace = []
        self.breakpoints = set()
        self.stop_reason = ''
        self.find_and_load(roms_spec, fresh)

    # ----------------------------------------------------------- set-up --
    def save_cfg(self):
        try:
            with open(self.cfg_path, 'w') as f:
                json.dump(self.cfg, f, indent=1)
        except OSError:
            pass

    def rom_dir(self):
        return os.path.join(self.cfg_dir, 'roms')

    def find_and_load(self, roms_spec, fresh):
        for spec in (roms_spec, os.environ.get('TI74_ROMS'), self.cfg.get('roms'), self.rom_dir()):
            if not spec:
                continue
            try:
                cpu, sysr, desc = ti74sys.find_roms(spec)
            except FileNotFoundError:
                continue
            self.roms = (cpu, sysr)
            self.roms_desc = desc
            if spec != self.rom_dir():
                self.cfg['roms'] = spec
            self.build(fresh)
            return
        self.error = 'TI\'s ROMs are needed: load them below.'

    def add_roms(self, files):
        """files: {name: bytes} uploaded from the page."""
        os.makedirs(self.rom_dir(), exist_ok=True)
        for name, data in files.items():
            if len(data) in (0x1000, 0x8000):
                safe = os.path.basename(name) or ('cpu.ic2' if len(data) == 0x1000 else 'system.ic1')
                if len(data) == 0x8000 and not safe.endswith('.ic1'):
                    safe += '.ic1'
                with open(os.path.join(self.rom_dir(), safe), 'wb') as f:
                    f.write(data)
        self.cfg.pop('roms', None)
        self.error = None
        self.find_and_load(None, False)
        self.save_cfg()
        return self.m is not None

    def state_path(self):
        return os.path.join(self.cfg_dir, 'machine-state.json')

    def ram_cart_path(self):
        return os.path.join(self.cfg_dir, 'ram-cartridge-%dk.bin' % self.cfg.get('ram_cart', 8))

    def cart_image(self):
        p = self.cfg.get('cart')
        if p and os.path.exists(p):
            with open(p, 'rb') as f:
                return f.read()[:0x8000]
        return b''

    def cart_ram(self):
        kb = self.cfg.get('ram_cart')
        if not kb:
            return None
        n = int(kb) * 1024
        p = self.ram_cart_path()
        data = bytearray(n)
        if os.path.exists(p):
            d = open(p, 'rb').read()
            data[:min(n, len(d))] = d[:n]
        return data

    def build(self, fresh=False):
        cpu, sysr = self.roms
        slow = float(self.cfg.get('slow_memory', 1.0))
        self.m = m = ti74sys.TI74System(cpu, sysr, self.cart_image(), cart_ram=self.cart_ram(),
                                        slow_memory=slow)
        self.feeder = ti74sys.Feeder(m)
        self.feeder.stop_when_empty = False
        m.bus.answer = self.bus.answer
        self.setup_devices()
        m.add_bp(ti74sys.TRAP20, self.on_calpag)
        m.add_bp(ti74sys.TRAP21, self.on_brpag)
        if not fresh and os.path.exists(self.state_path()):
            try:
                with open(self.state_path()) as f:
                    st = json.load(f)
                if st.get('roms') == self.rom_crcs():
                    m.set_state(decode_state(st['machine']))
                    self.feeder.in_keyin = st.get('in_keyin', False)
            except (OSError, ValueError, KeyError, TypeError):
                pass
        self.version += 1

    def rom_crcs(self):
        return ['%08X' % (zlib.crc32(r) & 0xFFFFFFFF) for r in self.roms]

    def setup_devices(self):
        self.bus.devices = {}
        devs = self.cfg.get('devices')
        if devs is None:
            devs = {'100': {'type': 'storage', 'folder': os.path.join(self.cfg_dir, 'disk100')},
                    '12': {'type': 'printer', 'file': os.path.join(self.cfg_dir, 'printer.txt')},
                    '20': {'type': 'serial', 'mode': 'loopback'},
                    '230': {'type': 'clock', 'offset': 0}}
            self.cfg['devices'] = devs
        clocks = [d for d in devs.values() if d.get('type') == 'clock']

        def keep(offset):                    # a clock set by the TI-74 stays set
            for d in clocks:
                d['offset'] = offset
        clock = periph.Clock(float(clocks[0].get('offset', 0)) if clocks else 0, keep)
        for num, d in devs.items():
            try:
                n = int(num)
                if d['type'] in ('storage', 'backpack', 'plain'):
                    dialect = {'storage': 'hextir'}.get(d['type'], d['type'])
                    self.bus.attach(n, periph.Storage(d['folder'], dialect, clock))
                elif d['type'] == 'clock':
                    self.bus.attach(n, clock)
                elif d['type'] == 'printer':
                    self.bus.attach(n, periph.Printer(d.get('file'), self.on_print))
                elif d['type'] == 'serial':
                    self.bus.attach(n, periph.Serial(d.get('mode', 'loopback')))
            except (OSError, ValueError, KeyError):
                pass

    def on_print(self, text):
        self.printer_lines.append(text)
        del self.printer_lines[:-500]
        self.version += 1

    def save_state(self):
        if self.m is None:
            return
        with self.lock:
            self.bus.close_all()
            st = {'roms': self.rom_crcs(), 'machine': encode_state(self.m.get_state()),
                  'in_keyin': self.feeder.in_keyin}
            try:
                tmp = self.state_path() + '.tmp'
                with open(tmp, 'w') as f:
                    json.dump(st, f)
                os.replace(tmp, self.state_path())
                if self.m.cart_ram is not None:
                    with open(self.ram_cart_path(), 'wb') as f:
                        f.write(self.m.cart_ram)
            except OSError:
                pass
        self.save_cfg()

    # --------------------------------------------------------- OS trace --
    def on_calpag(self):
        if len(self.trace) < 2000 and self.cfg.get('trace'):
            m = self.m
            ra = m.mem[(m.cpu.sp - 1) & 0xFF] << 8 | m.mem[m.cpu.sp]
            self.trace.append('CALPAG %02X from %04X' % (m.mem[ra] if 0x4000 <= ra < 0xC000 or ra < 0x100
                                                          else 0, ra))

    def on_brpag(self):
        pass

    # ------------------------------------------------------------ input --
    def type_text(self, text):
        with self.lock:
            for ch in text:
                self.feeder.push(ch, True, ch)

    def type_keys(self, combos):
        with self.lock:
            for keys in combos:
                keys = tuple(k for k in keys if k in ti74sys.KEYPOS)
                if keys:
                    self.feeder.push(keys, True, '+'.join(keys))

    def key_down(self, name):
        with self.lock:
            if self.m is None or name not in ti74sys.KEYPOS:
                return
            self.m.kbd.press([name])
            self.m.key_changed()
            self.held[name] = self.m.cpu.icount + self.MIN_HOLD
            self.release_wanted.discard(name)

    def key_up(self, name):
        with self.lock:
            if name in self.held:
                self.release_wanted.add(name)

    def _release_due(self):
        m = self.m
        for name in list(self.release_wanted):
            if m.cpu.icount >= self.held.get(name, 0):
                c, r = ti74sys.KEYPOS[name]
                m.kbd.down[c] &= ~(1 << r)
                m.key_changed()
                self.held.pop(name, None)
                self.release_wanted.discard(name)

    # ----------------------------------------------------------- control --
    def command(self, cmd, arg=None):
        with self.lock:
            m = self.m
            if m is None:
                return
            if cmd == 'on':
                if not m.power:
                    m.on()
            elif cmd == 'reset':
                m.cpu.pc = 0
                m.reset()
                m.power = True
            elif cmd == 'clear':
                m.mem[0x2000:0x4000] = bytes(0x2000)
                m.cpu.pc = 0
                m.reset()
                m.power = True
            elif cmd == 'pause':
                self.paused = True
            elif cmd == 'resume':
                self.paused = False
                self.stop_reason = ''
            elif cmd == 'step':
                self.paused = True
                for _ in range(int(arg or 1)):
                    m.run(1)
            elif cmd == 'speed':
                self.speed = max(0.1, min(100.0, float(arg)))
                self.cfg['speed'] = self.speed
            elif cmd == 'slow':
                self.cfg['slow_memory'] = float(arg)
                m.slow_memory = float(arg)
            elif cmd == 'break':
                a = int(arg, 16)
                self.breakpoints ^= {a}
                self.install_breakpoints()
            elif cmd == 'trace':
                self.cfg['trace'] = bool(arg)
                self.trace = []
            self.version += 1

    def install_breakpoints(self):
        m = self.m
        for a in list(m.bp):
            m.bp[a] = [g for g in m.bp[a] if getattr(g, '_user', False) is False]
            if not m.bp[a]:
                del m.bp[a]
        for a in self.breakpoints:
            def hit(a=a):
                self.paused = True
                self.stop_reason = 'breakpoint %04X' % a
                raise ti74sys.Stop('breakpoint')
            hit._user = True
            m.add_bp(a, hit)

    def insert_cartridge(self, kind, data=None, name=None, kb=None):
        """kind: 'rom' (data, name), 'ram' (kb), 'none'.  The TI-74 must be
        off; it is switched off here as if the user had done it."""
        with self.lock:
            m = self.m
            if m.power:
                # switch off the proper way first: OFF, as a person would,
                # so that the OS keeps its RAM checksum; a program that
                # does not take OFF gets the power cut instead
                self.feeder.q = []
                self.feeder.push(('OFF',), True, 'OFF')
                m.run(4_000_000, until=lambda: not m.power)
                if m.power:
                    # not taken (a message showing, a program running): the
                    # OS's own switch-off, routine 1Dh, run from registers
                    m.mem[0x70:0x72] = b'\xEA\x1D'
                    m.cpu.sp, m.cpu.pc, m.cpu.st = 0x1F, 0x0070, 0
                    m.kbd.release_all()
                    m.key_changed()
                    m.run(4_000_000, until=lambda: not m.power)
            m.sync_cart_ram()
            if m.cart_ram is not None:
                with open(self.ram_cart_path(), 'wb') as f:
                    f.write(m.cart_ram)
            if kind == 'rom':
                os.makedirs(os.path.join(self.cfg_dir, 'cartridges'), exist_ok=True)
                path = os.path.join(self.cfg_dir, 'cartridges', os.path.basename(name or 'cart.bin'))
                with open(path, 'wb') as f:
                    f.write(data[:0x8000])
                self.cfg['cart'] = path
                self.cfg.pop('ram_cart', None)
            elif kind == 'path':
                self.cfg['cart'] = name
                self.cfg.pop('ram_cart', None)
            elif kind == 'ram':
                self.cfg['ram_cart'] = int(kb)
                self.cfg.pop('cart', None)
            else:
                self.cfg.pop('cart', None)
                self.cfg.pop('ram_cart', None)
            m.power = False
            m.lcd.display_on = False
            m.insert(self.cart_image(), self.cart_ram())
            self.save_cfg()
            self.version += 1

    def set_devices(self, devs):
        with self.lock:
            self.bus.close_all()
            self.cfg['devices'] = devs
            self.setup_devices()
            self.save_cfg()
            self.version += 1

    # --------------------------------------------------------------- run --
    def run_forever(self):
        last = time.perf_counter()
        debt = 0.0
        while not self.quit:
            m = self.m
            if m is None or self.paused or not m.power:
                time.sleep(0.02)
                last = time.perf_counter()
                debt = 0
                continue
            now = time.perf_counter()
            debt += (now - last) * CLOCK * self.speed
            last = now
            debt = min(debt, CLOCK * 0.25 * self.speed)
            if debt < 2000:
                time.sleep(0.005)
                continue
            with self.lock:
                c0 = m.cpu.icount
                r = m.run(int(min(debt, 40_000 * max(1.0, self.speed))))
                self._release_due()
                debt -= m.cpu.icount - c0
                if r == 'power off':
                    self.save_state()
                elif r not in ('cycles', 'until'):
                    if r != 'breakpoint':
                        self.stop_reason = r
                    self.paused = True
            self.version += 1

    # ------------------------------------------------------------ views --
    def screen(self):
        with self.lock:
            m = self.m
            if m is None:
                return {'error': self.error, 'roms': None}
            lcd = m.lcd
            on = m.power and lcd.display_on
            return {
                'power': m.power,
                'codes': lcd.codes() if on else [32] * 31,
                'glyphs': [font5x7.rows(c, lcd.cgram) for c in (lcd.codes() if on else [32] * 31)],
                'text': ''.join(font5x7.text(c) for c in lcd.codes()) if on else '',
                'cursor': lcd.cursor() if on else None,
                'blink': lcd.blink_on,
                'indicators': lcd.indicators() if on else [],
                'paused': self.paused,
                'stop': self.stop_reason,
                'speed': self.speed,
                'slow': m.slow_memory,
                'cart': os.path.basename(self.cfg.get('cart', '')) if self.cfg.get('cart') else
                        ('RAM %d KB' % self.cfg['ram_cart'] if self.cfg.get('ram_cart') else ''),
                'printer': self.printer_lines[-60:],
                'roms': self.roms_desc,
                'error': self.error,
                'queue': len(self.feeder.q),
            }

    def debug_view(self, mem_at=None):
        import tms7dis
        with self.lock:
            m = self.m
            cpu = m.cpu

            def rd(a):
                return m.mem[a & 0xFFFF]
            lines = []
            pc = cpu.pc
            for _ in range(14):
                text, n = tms7dis.dis1(rd, pc)
                if rd(pc) in (0xEA, 0xEB, 0xF7):          # TRAP 21, 20, 8: a data byte follows
                    fn = rd(pc + 1)
                    name = ''
                    if rd(pc) != 0xF7:
                        import ti74rom
                        name = ' ' + ti74rom.ROUTINES.get(fn, '')
                    text += '  ; %02X%s' % (fn, name.rstrip())
                    n += 1
                lines.append('%04X  %-12s %s' % (pc, ' '.join('%02X' % rd(pc + i) for i in range(n)), text))
                pc = (pc + n) & 0xFFFF
            a0 = (mem_at if mem_at is not None else 0x2000) & 0xFFF0
            dump = []
            for row in range(8):
                a = a0 + row * 16
                bs = [rd(a + i) for i in range(16)]
                dump.append('%04X  %s  %s' % (a, ' '.join('%02X' % b for b in bs),
                                              ''.join(chr(b) if 32 <= b < 127 else '.' for b in bs)))
            st = cpu.st
            return {
                'pc': '%04X' % cpu.pc, 'sp': '%02X' % cpu.sp, 'a': '%02X' % m.mem[0],
                'b': '%02X' % m.mem[1],
                'st': ''.join(f if st & bit else '-' for f, bit in (('C', 0x80), ('N', 0x40), ('Z', 0x20), ('I', 0x10))),
                'bank': m.bank, 'p24': '%02X' % m.control, 'iocnt0': '%02X' % m.io0,
                'cycles': cpu.icount, 'seconds': round(cpu.icount / CLOCK, 3),
                'regs': ' '.join('%02X' % m.mem[i] for i in range(128)),
                'dis': lines, 'mem': dump, 'breakpoints': ['%04X' % a for a in sorted(self.breakpoints)],
                'trace': self.trace[-40:], 'stop': self.stop_reason, 'paused': self.paused,
            }


def encode_state(st):
    out = {}
    for k, v in st.items():
        if isinstance(v, (bytes, bytearray)):
            out[k] = {'b64': base64.b64encode(bytes(v)).decode()}
        elif isinstance(v, float) and v == float('inf'):
            out[k] = {'inf': 1}
        elif isinstance(v, dict):
            out[k] = encode_state(v)
        elif isinstance(v, tuple):
            out[k] = {'tuple': list(v)}
        else:
            out[k] = v
    return out


def decode_state(st):
    out = {}
    for k, v in st.items():
        if isinstance(v, dict) and 'b64' in v:
            out[k] = base64.b64decode(v['b64'])
        elif isinstance(v, dict) and 'inf' in v:
            out[k] = float('inf')
        elif isinstance(v, dict) and 'tuple' in v:
            out[k] = tuple(v['tuple'])
        elif isinstance(v, dict):
            d = decode_state(v)
            out[k] = {int(kk) if kk.isdigit() else kk: vv for kk, vv in d.items()}
        else:
            out[k] = v
    return out


# ---------------------------------------------------------------------------
# The web side
# ---------------------------------------------------------------------------
STATIC = os.path.join(HERE, 'web')
TYPES = {'.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
         '.css': 'text/css; charset=utf-8', '.svg': 'image/svg+xml', '.json': 'application/json'}


def make_handler(emu, token):
    class Handler(BaseHTTPRequestHandler):
        server_version = 'TI74Emu/' + VERSION

        def log_message(self, *a):
            pass

        def send(self, code, body, ctype='application/json'):
            if isinstance(body, (dict, list)):
                body = json.dumps(body).encode()
            elif isinstance(body, str):
                body = body.encode()
            self.send_response(code)
            self.send_header('Content-Type', ctype)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(body)

        def authorised(self):
            if self.headers.get('X-Token') == token:
                return True
            q = self.path.split('?', 1)[1] if '?' in self.path else ''
            return ('t=' + token) in q.split('&')

        def do_GET(self):
            path = self.path.split('?')[0]
            if path in ('/', '/index.html'):
                with open(os.path.join(STATIC, 'index.html'), encoding='utf-8') as f:
                    page = f.read().replace('__TOKEN__', token).replace('__VERSION__', VERSION)
                return self.send(200, page, TYPES['.html'])
            if path == '/favicon.ico':
                return self.send(404, b'', 'text/plain')
            if path.startswith('/static/'):
                name = os.path.basename(path)
                p = os.path.join(STATIC, name)
                if os.path.isfile(p):
                    with open(p, 'rb') as f:
                        return self.send(200, f.read(), TYPES.get(os.path.splitext(name)[1],
                                                                   'application/octet-stream'))
                return self.send(404, {'error': 'not found'})
            if not self.authorised():
                return self.send(403, {'error': 'token'})
            if path == '/api/screen':
                return self.send(200, emu.screen())
            if path == '/api/events':
                return self.stream()
            if path == '/api/debug':
                q = self.path.split('?', 1)[1] if '?' in self.path else ''
                at = None
                for part in q.split('&'):
                    if part.startswith('mem='):
                        try:
                            at = int(part[4:], 16)
                        except ValueError:
                            pass
                return self.send(200, emu.debug_view(at))
            if path == '/api/settings':
                return self.send(200, {'devices': emu.cfg.get('devices', {}),
                                       'cart': emu.cfg.get('cart'), 'ram_cart': emu.cfg.get('ram_cart'),
                                       'roms': emu.roms_desc, 'folder': emu.cfg_dir,
                                       'forth74': forth74_path()})
            return self.send(404, {'error': 'not found'})

        def stream(self):
            self.send_response(200)
            self.send_header('Content-Type', 'text/event-stream')
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            seen = None
            last_sent = 0
            try:
                while not emu.quit:
                    v = emu.version
                    if v != seen or time.time() - last_sent > 1.0:
                        s = emu.screen()
                        data = json.dumps(s)
                        if data != seen:
                            self.wfile.write(b'data: ' + data.encode() + b'\n\n')
                            self.wfile.flush()
                            seen = data
                        last_sent = time.time()
                    time.sleep(0.03)
            except (BrokenPipeError, ConnectionResetError, OSError):
                pass

        def body(self):
            n = int(self.headers.get('Content-Length', 0))
            return self.rfile.read(n) if n else b''

        def do_POST(self):
            if not self.authorised():
                return self.send(403, {'error': 'token'})
            path = self.path.split('?')[0]
            raw = self.body()
            try:
                req = json.loads(raw or b'{}')
            except ValueError:
                return self.send(400, {'error': 'bad json'})
            if path == '/api/type':
                if 'text' in req:
                    emu.type_text(req['text'])
                if 'keys' in req:
                    emu.type_keys(req['keys'])
                return self.send(200, {'ok': True})
            if path == '/api/key':
                if req.get('down'):
                    emu.key_down(req['down'])
                if req.get('up'):
                    emu.key_up(req['up'])
                return self.send(200, {'ok': True})
            if path == '/api/command':
                emu.command(req.get('cmd'), req.get('arg'))
                return self.send(200, {'ok': True})
            if path == '/api/roms':
                files = {f['name']: base64.b64decode(f['data']) for f in req.get('files', [])}
                ok = emu.add_roms(files)
                return self.send(200, {'ok': ok, 'roms': emu.roms_desc, 'error': emu.error})
            if path == '/api/cartridge':
                kind = req.get('kind')
                if kind == 'rom':
                    emu.insert_cartridge('rom', base64.b64decode(req['data']), req.get('name'))
                elif kind == 'forth74' and forth74_path():
                    emu.insert_cartridge('path', name=forth74_path())
                elif kind == 'ram':
                    emu.insert_cartridge('ram', kb=req.get('kb', 8))
                else:
                    emu.insert_cartridge('none')
                return self.send(200, {'ok': True})
            if path == '/api/devices':
                emu.set_devices(req.get('devices', {}))
                return self.send(200, {'ok': True, 'devices': emu.bus.describe()})
            if path == '/api/save':
                emu.save_state()
                return self.send(200, {'ok': True})
            if path == '/api/quit':
                emu.save_state()
                emu.quit = True
                threading.Thread(target=self.server.shutdown, daemon=True).start()
                return self.send(200, {'ok': True})
            return self.send(404, {'error': 'not found'})
    return Handler


def forth74_path():
    p = os.path.join(ROOT, 'build', 'forth74.bin')
    return p if os.path.exists(p) else None


def main(argv=None):
    ap = argparse.ArgumentParser(description='TI-74 BASICALC emulator (you supply the ROMs)')
    ap.add_argument('--roms', help='directory with c70009.ic2 and the system ROM, or CPU,SYSTEM paths')
    ap.add_argument('--cart', help='cartridge ROM image to plug in')
    ap.add_argument('--ram-cart', type=int, choices=(8, 16, 32), help='plug in a RAM cartridge of this size (KB)')
    ap.add_argument('--port', type=int, default=0, help='port for the page (default: any free one)')
    ap.add_argument('--no-browser', action='store_true', help='do not open a browser or window')
    ap.add_argument('--fresh', action='store_true', help='start with blank memory')
    ap.add_argument('--settings', help='settings folder (default: %s)' % settings_dir())
    a = ap.parse_args(argv)
    emu = Emulator(a.settings or settings_dir(), a.roms, a.cart, a.ram_cart, a.fresh)
    token = secrets.token_hex(12)
    srv = ThreadingHTTPServer(('127.0.0.1', a.port), make_handler(emu, token))
    srv.daemon_threads = True
    url = 'http://127.0.0.1:%d/' % srv.server_address[1]
    threading.Thread(target=emu.run_forever, daemon=True).start()
    print('TI-74 emulator %s at %s' % (VERSION, url))
    print('ROMs:', emu.roms_desc or 'not loaded yet - load them on the page')
    print('Settings and saved memory:', emu.cfg_dir)
    if not a.no_browser:
        try:
            import webview                         # optional: pip install pywebview
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            webview.create_window('TI-74', url, width=980, height=760)
            webview.start()
            emu.save_state()
            emu.quit = True
            return
        except ImportError:
            webbrowser.open(url)
    import signal

    def stop(*_):
        raise KeyboardInterrupt
    try:
        signal.signal(signal.SIGTERM, stop)
    except (ValueError, AttributeError):
        pass
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        emu.save_state()
        emu.quit = True
        print('memory saved')


if __name__ == '__main__':
    main()
