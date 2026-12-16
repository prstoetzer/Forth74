#!/usr/bin/env python3
"""
t_webemu.py - the website's emulator (emulator/browser/, JavaScript)
against the Python models it is a port of, run under Node.js.

    python3 tests/t_webemu.py            everything
    python3 tests/t_webemu.py --quick    the CPU, the site's examples, the rest

  CPU            the same random programs on tools/tms7emu.py's TMS7000 and
                 on cpu.js: every register, flag, cycle and byte of memory
  disassembler   every opcode, against tools/tms7dis.py
  OS model       every example of the guides and the site, typed at the
                 Python model of the operating system and at model.js, each
                 with emulator/ti74periph.py's devices or periph.js's: the
                 display frame by frame, the cycles, the DockBus requests,
                 the files left on the drive and what was printed
  peripherals    records in files, and lines from a serial port
  emulator       emu.js, the page's controller, on the emulated OS
  TI's ROMs      when TI74_ROMS finds them: tools/ti74sys.py's CartRun and
                 its port, cycle for cycle, and emu.js on the ROMs
Without Node.js the checks are skipped.
"""
import base64
import datetime
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for d in ('tools', 'emulator', 'docs', 'tests'):
    sys.path.insert(0, os.path.join(ROOT, d))
import tms7emu                       # noqa: E402
import tms7dis                       # noqa: E402
import ti74periph as P               # noqa: E402

RUN = os.path.join(HERE, 'webemu_run.mjs')
CART = open(os.path.join(ROOT, 'build', 'forth74.bin'), 'rb').read()
ENTRY = json.load(open(os.path.join(ROOT, 'build', 'forth74.json')))['symbols']['cart_entry']
CLOCK = [2026, 12, 14, 12, 0, 0]
results = []


def check(name, ok, extra=''):
    results.append(ok)
    print('%-40s %s %s' % (name, 'ok' if ok else 'FAIL', '' if ok else extra))


def b64(b):
    return base64.b64encode(bytes(b)).decode()


def node(job):
    r = subprocess.run(['node', RUN], input=json.dumps(job).encode(), capture_output=True)
    if r.returncode:
        raise RuntimeError(r.stderr.decode()[-2000:])
    return json.loads(r.stdout)


def crc(b):
    return zlib.crc32(b) & 0xFFFFFFFF


# --------------------------------------------------------------- the CPU --
def xs(s):
    s ^= (s << 13) & 0xFFFFFFFF
    s ^= s >> 17
    s ^= (s << 5) & 0xFFFFFFFF
    return s & 0xFFFFFFFF


def cpu_cases(n):
    """Random programs: each opcode in turn, then random operands, registers,
    flags and stack, one to four instructions (webemu_run.mjs makes the same)."""
    base = bytes(((a * 73) ^ (a >> 8) * 151 ^ (a >> 3)) & 0xFF for a in range(65536))
    out = []
    for k in range(n):
        st = [(k * 2654435761 + 12345) & 0xFFFFFFFF or 1]

        def rnd():
            st[0] = xs(st[0])
            return st[0]
        mem = bytearray(base)
        for a in range(0x200):
            mem[a] = rnd() & 0xFF
        pc = 0x2200 + (rnd() % 0x1D00)
        for i in range(16):
            mem[pc + i] = rnd() & 0xFF
        mem[pc] = k & 0xFF
        cpu = tms7emu.TMS7000(mem)
        cpu.wr_guard = mem.__setitem__
        cpu.push_guard = lambda sp: None
        cpu.pc, cpu.sp, cpu.st = pc, rnd() & 0xFF, rnd() & 0xF0
        steps = 1 + (rnd() & 3)
        ill = False
        try:
            for _ in range(steps):
                cpu.step()
        except tms7emu.Violation:
            ill = True
        out.append([cpu.pc, cpu.sp, cpu.st, cpu.icount, crc(mem), ill])
    return out


def t_cpu(n):
    py = cpu_cases(n)
    js = node({'op': 'cpu', 'n': n})
    bad = [k for k in range(n) if py[k] != js[k]]
    check('CPU: %d random programs' % n, not bad,
          bad and 'first at opcode %02X: %r / %r' % (bad[0] & 0xFF, py[bad[0]], js[bad[0]]))


def t_dis():
    rng = random.Random(5)
    cases = []
    for op in range(256):
        for _ in range(4):
            b = [op] + [rng.randrange(256) for _ in range(4)]
            pc = 0x4000 + rng.randrange(0x3000)
            t, n = tms7dis.dis1(lambda a: b[a - pc] if 0 <= a - pc < 5 else 0, pc)
            cases.append([pc, b, t, n])
    got = node({'op': 'dis', 'cases': cases})
    bad = [c for c, g in zip(cases, got) if [c[2], c[3]] != g]
    check('disassembler: every opcode', not bad, bad[:1])


# ------------------------------------------------------------- OS model --
def groups_of(name):
    import build_docs as B
    if name == 'site':
        import build_site as S
        spec = json.load(open(os.path.join(ROOT, 'docs', 'site', 'site.json'), encoding='utf-8'))
        sessions = []
        for sect in spec['sections']:
            for item in sect['pages']:
                md = S.fill(open(os.path.join(ROOT, 'docs', 'site', item['src']), encoding='utf-8').read())
                sessions += S.convert_blocks(md, item['src'][:-3])[1]
    else:
        sessions = B.convert_blocks(B.read_source(name), name)[1]
    groups = []
    for sb in sessions:
        if 'nv' in sb.opts:
            continue
        if not groups or 'fresh' in sb.opts:
            groups.append([])
        groups[-1].append(sb)
    return [''.join(sb.typed() for sb in g) for g in groups]


def files_of(name):
    """The drive the documentation's check gives a guide, as folders:
    a file N.NAME is NAME in folder /N."""
    import build_docs as B
    flat = {}
    for f in B.checkout_files():
        flat[os.path.basename(f)] = open(f, 'rb').read()
    extra = os.path.join(B.SRC, 'files')
    for f in os.listdir(extra):
        flat[f] = open(os.path.join(extra, f), 'rb').read()
    if name == 'site' or B.DOCS.get(name, {}).get('libfiles'):
        for d in ('lib', 'apps', 'bench', 'asm'):
            for f in os.listdir(os.path.join(ROOT, d)):
                if os.path.isfile(os.path.join(ROOT, d, f)):
                    flat['100.' + f] = open(os.path.join(ROOT, d, f), 'rb').read()
    out = {}
    for n, data in flat.items():
        dev, _, rest = n.partition('.')
        if dev.isdigit() and rest and 100 <= int(dev) <= 117:
            out.setdefault('/' + dev, {})[rest] = data
    return out


DEVICES = {'10': {'type': 'printer'}, '12': {'type': 'printer'}, '20': {'type': 'serial'},
           '22': {'type': 'serial'}, '230': {'type': 'clock'}}


class JsRng:
    """model.js's generator, so that both models scramble the registers alike"""
    def __init__(self, seed):
        self.s = seed & 0xFFFFFFFF or 1

    def next(self):
        m = 0xFFFFFFFF
        self.s = (self.s + 0x6D2B79F5) & m
        t = self.s
        t = ((t ^ (t >> 15)) * (t | 1)) & m
        t ^= (t + (((t ^ (t >> 7)) * (t | 61)) & m)) & m
        return (t ^ (t >> 14)) & m

    def randrange(self, n):
        return self.next() % n

    def choice(self, seq):
        return seq[self.next() % len(seq)]


def make_bus(work, devices, printed):
    clock = P.Clock(0, None, host=lambda: datetime.datetime(*CLOCK))
    bus = P.Bus()
    for num, d in devices.items():
        n = int(num)
        if d['type'] in ('storage', 'backpack', 'plain'):
            bus.attach(n, P.Storage(work + d['folder'], {'storage': 'hextir'}.get(d['type'], d['type']), clock))
        elif d['type'] == 'clock':
            bus.attach(n, clock)
        elif d['type'] == 'printer':
            bus.attach(n, P.Printer(None, lambda t, n=n: printed.append([n, t])))
        elif d['type'] == 'serial':
            bus.attach(n, P.Serial(d.get('mode', 'loopback')))
    return bus


def lay_out(files):
    work = tempfile.mkdtemp(prefix='webemu-')
    for folder, ents in files.items():
        os.makedirs(work + folder, exist_ok=True)
        for n, d in ents.items():
            with open(os.path.join(work + folder, n), 'wb') as f:
                f.write(d)
    return work


def files_crcs(work, skip=()):
    out = {}
    for d, _, fs in os.walk(work):
        if any(s in d for s in skip):
            continue
        for f in fs:
            p = os.path.join(d, f)
            out['/' + os.path.relpath(p, work)] = crc(open(p, 'rb').read())
    return out


def py_model(groups, files, devices, max_cycles):
    res = []
    for keys in groups:
        work = lay_out(files)
        printed = []
        bus = make_bus(work, devices, printed)

        class Ref(tms7emu.TI74):
            def bus(self, dev, cmd, lun, buflen, data, flags=None):
                r = bus.answer(dev, cmd, lun, 0, buflen, data)
                return r if r is not None else (0xFF, b'')
        t = Ref(CART, files_dir=os.path.join(work, '_dd'), seed=1)
        t.rng = JsRng(1)
        t.type(keys)
        t.enter(ENTRY)
        stopped = t.run(max_cycles=max_cycles)
        bus.close_all()
        res.append({'stopped': stopped, 'transcript': t.transcript, 'files': files_crcs(work, ('_dd',)),
                    'printed': printed, 'pab': [list(x) for x in t.pab_log], 'cycles': t.cpu.icount})
        shutil.rmtree(work, ignore_errors=True)
    return res


def t_model(name):
    groups = groups_of(name)
    files = files_of(name)
    devices = dict(DEVICES)
    for folder in files:
        devices[folder[1:]] = {'type': 'storage', 'folder': folder}
    work = tempfile.mkdtemp(prefix='webemu-')
    ram = bytes(tms7emu.TI74(CART, files_dir=work, seed=1).mem[0x2000:0x4000])
    shutil.rmtree(work, ignore_errors=True)
    mc = 8_000_000_000
    js = node({'op': 'model', 'cart': b64(CART), 'ram': b64(ram), 'entry': ENTRY, 'groups': groups,
               'devices': devices, 'clock': CLOCK, 'max_cycles': mc,
               'files': {f: {n: b64(d) for n, d in e.items()} for f, e in files.items()}})
    py = py_model(groups, files, devices, mc)
    bad = []
    for i, (a, b) in enumerate(zip(py, js)):
        for k in ('stopped', 'transcript', 'files', 'printed', 'pab', 'cycles'):
            if a[k] != b[k]:
                bad.append('group %d: %s' % (i, k))
    check('OS model: %s, %d sittings' % (name, len(groups)), not bad and len(py) == len(js), bad[:3])


# ---------------------------------------------------------- peripherals --
RECORDS = [
    [b'first line', b'second'],
    [b'TI74FILE format notes', b'line two'],
    [b'\x00\x01binary\xff', b'', b'text'],
    [b'tab\there', b'x' * 200],
    [],
]
SERIAL = [
    ([b'hello\r\nworld\r'], [80, 80, 80]),
    ([b'abc', b'def\r', b'\nghi\n'], [80, 80, 80, 80]),
    ([b'a long line that will not fit\r'], [10, 10, 10, 10]),
    ([b'one\rtwo\nthree\r\n'], [80, 80, 80, 80]),
]


def t_periph():
    work = tempfile.mkdtemp(prefix='webemu-')
    py_rec = []
    for i, recs in enumerate(RECORDS):
        path = os.path.join(work, 'F%d' % i)
        P.write_records(path, 128, recs)
        raw = open(path, 'rb').read()
        py_rec.append([b64(raw), P.read_records(path)[0], [b64(r) for r in P.read_records(path)[1]]])
    py_ser = []
    for feeds, reads in SERIAL:
        s = P.Serial('tcp:none:0')
        s._connect = lambda: False
        got = []
        for k, n in enumerate(reads):
            if k < len(feeds):
                s.inbuf += feeds[k]
            got.append(b64(s.receive(n)))
        py_ser.append(got)
    shutil.rmtree(work, ignore_errors=True)
    js = node({'op': 'periph', 'records': [[b64(r) for r in recs] for recs in RECORDS],
               'serial': [[[b64(f) for f in feeds], reads] for feeds, reads in SERIAL]})
    check('peripherals: records in files', js['records'] == py_rec,
          [(a, b) for a, b in zip(py_rec, js['records']) if a != b][:1])
    check('peripherals: lines from a serial port', js['serial'] == py_ser,
          [(a, b) for a, b in zip(py_ser, js['serial']) if a != b][:1])


# ------------------------------------------------------- the controller --
def t_emulator(roms=None):
    job = {'op': 'emulator', 'cart': b64(CART), 'mode': 'rom' if roms else 'model'}
    if roms:
        job['cpu_rom'], job['sys_rom'] = b64(roms[0]), b64(roms[1])
    r = node(job)
    want = r['want']
    bad = [(k, want[k], r['got'].get(k)) for k in want if want[k] != r['got'].get(k)]
    check('emulator: %s' % ('on TI\'s ROMs' if roms else 'on the emulated OS'), not bad, bad[:3])


# ------------------------------------------------------------ TI's ROMs --
SYSTEM_SESSIONS = [
    ['enter', '1 2 + .\n: SQ DUP * ;\n7 SQ .\nINCLUDE 100.HELLO\n'],
    ['enter', 'PI 4E0 F/ FSIN F.\n2E0 FSQRT F.\n5 SPACES .( done)\n'],
    ['enter', 'INCLUDE 100.PRIMES\nWORDS\n{BREAK}'],
    ['power_on', ''],
    ['enter', 'S" 12" W/O OPEN-FILE . VALUE P  S" printed" P WRITE-LINE .  P CLOSE-FILE .\nBYE\n'],
    ['enter', 'SAVE 100.DICT\nCOLD\nOLD 100.DICT\n7 SQ .\n'],
]


class Adapter:
    """CartRun's devices: ti74periph's bus"""
    def __init__(self, bus):
        self.b = bus
        self.units = {}

    def bus(self, dev, cmd, lun, buflen, data, flags):
        r = self.b.answer(dev, cmd, lun, 0, buflen, data)
        return r if r is not None else (0xFF, b'')


def t_system(roms):
    import ti74sys
    files = {'/100': {f: open(os.path.join(ROOT, 'examples', f), 'rb').read() for f in ('HELLO', 'PRIMES')}}
    devices = {'100': {'type': 'storage', 'folder': '/100'}, '12': {'type': 'printer'}, '230': {'type': 'clock'}}
    work = lay_out(files)
    printed = []
    bus = make_bus(work, devices, printed)
    r = ti74sys.CartRun(roms[0], roms[1], CART, devices=Adapter(bus))
    py = []
    for op, keys in SYSTEM_SESSIONS:
        st = r.power_on(keys) if op == 'power_on' else r.enter(keys)
        py.append({'stopped': st, 'transcript': list(r.transcript), 'cycles': r.cpu.icount,
                   'pab': [list(x) for x in r.pab_log]})
    bus.close_all()
    py_files = files_crcs(work)
    shutil.rmtree(work, ignore_errors=True)
    js = node({'op': 'system', 'cpu_rom': b64(roms[0]), 'sys_rom': b64(roms[1]), 'cart': b64(CART),
               'devices': devices, 'clock': CLOCK, 'sessions': SYSTEM_SESSIONS, 'max_cycles': 400_000_000,
               'files': {f: {n: b64(d) for n, d in e.items()} for f, e in files.items()}})
    bad = ['session %d: %s' % (i, k) for i, (a, b) in enumerate(zip(py, js['sessions'])) for k in a if a[k] != b[k]]
    if py_files != js['files']:
        bad.append('files')
    if printed != js['printed']:
        bad.append('printed')
    check('TI\'s ROMs: %d sessions, cycle for cycle' % len(SYSTEM_SESSIONS), not bad, bad[:3])


def main():
    quick = '--quick' in sys.argv
    if not shutil.which('node'):
        print('webemu: 0 failed (skipped: Node.js is not installed)')
        return 0
    t_cpu(4000 if quick else 20000)
    t_dis()
    for name in (('site',) if quick else ('site', 'tutorial', 'manual', 'examples', 'asmguide', 'libraries')):
        t_model(name)
    t_periph()
    t_emulator()
    try:
        import ti74sys
        cpu, sysr, _ = ti74sys.find_roms()
    except (ImportError, FileNotFoundError):
        print('%-40s skipped (no TI74_ROMS)' % "TI's ROMs")
    else:
        t_system((cpu, sysr))
        t_emulator((cpu, sysr))
    failed = results.count(False)
    print('webemu: %d failed' % failed)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
