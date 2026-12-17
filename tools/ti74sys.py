#!/usr/bin/env python3
"""
ti74sys.py - the whole TI-74 BASICALC, running TI's own ROMs.

tms7emu.py models the operating system from the outside, as a cartridge
sees it.  This module runs the real thing instead: the CPU core from
tms7emu.py with TI's 4 KB CPU ROM and 32 KB system ROM, and models of the
hardware around them -

    TMS70C46   IOCNT0 and the three interrupts, timer 1 with its
               prescaler and capture latch, IDLE, port A (keyboard rows),
               port B (system ROM bank, power latch), port E behind P12
               (keyboard columns), P13, the control register P24 and the
               DockBus port P14/P15
    HD44780    the display controller at 1000h/1001h: DDRAM, CGRAM,
               address counter, entry mode, display shift, busy flag;
               the 31 visible characters and the 14 indicators
    keyboard   the 8x8 matrix, with a key feeder that holds each key down
               until the operating system has taken it
    DockBus    a Hexbus-style peripheral bus at the wire level, with a
               device that answers through the same device models as
               tms7emu.py

The hardware facts come from MAME (ti74.cpp, tms7000.cpp, hd44780.cpp,
BSD-3-Clause; see THIRD_PARTY_NOTICES.md) and from reading the ROMs.

The ROM images are Texas Instruments' and are NOT part of this
repository.  Point --roms (or the TI74_ROMS environment variable) at a
directory holding c70009.ic2 (4096 bytes) and the system ROM (32768
bytes, any file name ending in .ic1), or give both paths separated by a
comma.

    python3 tools/ti74sys.py [--roms DIR] [--cart forth74.bin]
                             [--keys 'RUN "FORTH"\\n...'] [--trace]
"""
import os
import sys
import zlib

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from tms7emu import TMS7000, Stop, I as ST_I, KEY_TOKENS, key_mark, key_token   # noqa: E402

INF = float('inf')

# ---------------------------------------------------------------------------
# ROM images
# ---------------------------------------------------------------------------
KNOWN_ROMS = {
    0x55A2F7C0: ('cpu', 'C70009 (TMS70C46 internal ROM)'),
    0x019AAA2F: ('sys', 'system ROM 1060281-101, HN61256PD12 (MAME set ti74)'),
    0x499B69D1: ('sys', 'system ROM 001060281-1, HN61256PC93 (MAME set ti74a)'),
}


def find_roms(spec=None):
    """Return (cpu_rom, sys_rom, description) or raise FileNotFoundError."""
    spec = spec or os.environ.get('TI74_ROMS') or ''
    paths = []
    if ',' in spec:
        paths = [p.strip() for p in spec.split(',')]
    elif spec and os.path.isdir(spec):
        paths = [os.path.join(spec, f) for f in sorted(os.listdir(spec))]
    cpu = sysr = None
    desc = []
    for p in paths:
        try:
            if not os.path.isfile(p) or os.path.getsize(p) not in (0x1000, 0x8000):
                continue
        except OSError:
            continue
        d = open(p, 'rb').read()
        crc = zlib.crc32(d) & 0xFFFFFFFF
        kind = KNOWN_ROMS.get(crc, (None, None))[0]
        if kind is None:
            kind = 'cpu' if len(d) == 0x1000 else 'sys'
            name = 'unknown %s ROM, CRC %08X' % (kind, crc)
        else:
            name = KNOWN_ROMS[crc][1]
        if kind == 'cpu' and cpu is None:
            cpu = d
            desc.append(name)
        elif kind == 'sys' and sysr is None:
            sysr = d
            desc.append(name)
    if cpu is None or sysr is None:
        raise FileNotFoundError('TI-74 ROM images not found (set TI74_ROMS or use --roms)')
    return cpu, sysr, '; '.join(desc)


# ---------------------------------------------------------------------------
# Keyboard: MAME's matrix.  Port E bit c selects column c; port A bit r is
# row r; a pressed key reads as 1.
# ---------------------------------------------------------------------------
MATRIX = [
    ['M', 'K', 'I', 'LEFT', None, 'U', 'J', 'N'],
    [',', 'L', 'O', 'RIGHT', None, 'Y', 'H', 'B'],
    ['SPACE', ';', 'P', 'UP', None, 'T', 'G', 'V'],
    ['ENTER', None, 'CLR', 'DOWN', 'RUN', 'R', 'F', 'C'],
    ['+/-', '1', '4', '7', 'BREAK', 'E', 'D', 'X'],
    ['0', '2', '5', '8', 'MODE', 'W', 'S', 'Z'],
    ['.', '3', '6', '9', 'OFF', 'Q', 'A', None],
    ['+', '-', '*', '/', None, 'FN', 'CTL', 'SHIFT'],
]
KEYPOS = {}
for _c, _col in enumerate(MATRIX):
    for _r, _k in enumerate(_col):
        if _k:
            KEYPOS[_k] = (_c, _r)
MODS = ('SHIFT', 'CTL', 'FN')


class Keyboard:
    def __init__(self):
        self.down = [0] * 8          # per column, bit per row
        self.select = 0xFF

    def press(self, names):
        for n in names:
            c, r = KEYPOS[n]
            self.down[c] |= 1 << r

    def release_all(self):
        self.down = [0] * 8

    def read(self):
        s = self.select
        v = 0
        for c in range(8):
            if s >> c & 1:
                v |= self.down[c]
        return v

    def any_down(self):
        return any(self.down)


# ---------------------------------------------------------------------------
# HD44780 display controller (after MAME's hd44780.cpp)
# ---------------------------------------------------------------------------
class LCD:
    BUSY_SHORT = 74          # 37 us at the TI-74's 270 kHz LCD clock, in 2 MHz CPU cycles
    BUSY_LONG = 3040         # 1.52 ms (clear, home)

    def __init__(self):
        self.reset()

    def reset(self):
        self.ddram = bytearray(b' ' * 0x80)
        self.cgram = bytearray(0x40)
        self.ac = 0
        self.cg = False
        self.direction = 1
        self.shift_on = False
        self.disp_shift = 0
        self.display_on = False
        self.cursor_on = False
        self.blink_on = False
        self.num_line = 1
        self.busy_until = 0
        self.writes = 0

    def correct_ac(self):
        if not self.cg:
            mx = 0x4F if self.num_line == 1 else 0x67
            if self.ac > mx:
                self.ac -= mx + 1
            elif self.ac < 0:
                self.ac = mx
            elif self.num_line == 2 and 0x27 < self.ac < 0x40:
                self.ac = 0x40 + (self.ac - 0x28)
        else:
            self.ac &= 0x3F

    def update_ac(self, d):
        if not self.cg and self.num_line == 2 and d == -1 and self.ac == 0x40:
            self.ac = 0x27
        else:
            self.ac += d
        self.correct_ac()

    def shift_display(self, d):
        self.disp_shift = (self.disp_shift + d) % 0x50

    def control_write(self, v, now):
        self.writes += 1
        busy = self.BUSY_SHORT
        if v & 0x80:
            self.cg = False
            self.ac = v & 0x7F
            self.correct_ac()
        elif v & 0x40:
            self.cg = True
            self.ac = v & 0x3F
        elif v & 0x20:
            self.num_line = 2 if v & 0x08 else 1
            self.correct_ac()
        elif v & 0x10:
            d = 1 if v & 0x04 else -1
            if v & 0x08:
                self.shift_display(d)
            else:
                self.update_ac(d)
        elif v & 0x08:
            self.display_on = bool(v & 4)
            self.cursor_on = bool(v & 2)
            self.blink_on = bool(v & 1)
        elif v & 0x04:
            self.direction = 1 if v & 2 else -1
            self.shift_on = bool(v & 1)
        elif v & 0x02:
            self.ac = 0
            self.cg = False
            self.direction = 1
            self.disp_shift = 0
            busy = self.BUSY_LONG
        elif v & 0x01:
            self.ac = 0
            self.cg = False
            self.direction = 1
            self.disp_shift = 0
            self.ddram[:] = b' ' * 0x80
            busy = self.BUSY_LONG
        self.busy_until = now + busy

    def control_read(self, now):
        return (0x80 if now < self.busy_until else 0) | (self.ac & 0x7F)

    def data_write(self, v, now):
        self.writes += 1
        if self.cg:
            self.cgram[self.ac] = v
        else:
            self.ddram[self.ac] = v
        self.busy_until = now + self.BUSY_SHORT
        self.update_ac(self.direction)
        if self.shift_on:
            self.shift_display(self.direction)

    def data_read(self, now):
        v = self.cgram[self.ac] if self.cg else self.ddram[self.ac]
        self.busy_until = now + self.BUSY_SHORT
        self.update_ac(self.direction)
        return v

    # ------------------------------------------------------------ view --
    def cell(self, line, pos):
        size = 80 // self.num_line
        return line * 0x40 + (pos + self.disp_shift) % size

    def codes(self):
        """The 31 character codes on the glass, left to right."""
        if self.num_line == 1:
            return [self.ddram[self.cell(0, p)] for p in range(31)]
        return ([self.ddram[self.cell(0, p)] for p in range(16)] +
                [self.ddram[self.cell(1, p)] for p in range(15)])

    @staticmethod
    def glyph(c):
        if 0x20 <= c < 0x7E:
            return chr(c)
        return {0x7E: '→', 0x7F: '←'}.get(c, '?')

    def text(self):
        if not self.display_on:
            return ''
        return ''.join(self.glyph(c) for c in self.codes())

    def cursor(self):
        """Glass position of the cursor, or None."""
        if not (self.display_on and (self.cursor_on or self.blink_on)) or self.cg:
            return None
        for p in range(31):
            line, pos = (0, p) if p < 16 else (1, p - 16)
            if self.num_line == 2 and self.cell(line, pos) == self.ac:
                return p
        return None

    # MAME's output numbers: y*10 + x of the pixel in the last character
    INDICATORS = [(10, '<'), (11, 'SHIFT'), (12, 'CTL'), (13, 'FN'), (14, 'I/O'),
                  (2, 'UCL'), (3, 'LOW'), (4, '>'), (63, 'BASIC'), (64, 'CALC'),
                  (1, 'DEG'), (62, 'RAD'), (53, 'GRAD'), (54, 'STAT')]

    def indicator_bits(self):
        c = self.ddram[0x4F] if self.num_line == 2 else 0x20
        on = set()
        if self.display_on and c < 0x10:
            rows = self.cgram[(c & 7) * 8:(c & 7) * 8 + 8]
            for y in range(8):
                for x in range(5):
                    if rows[y] >> (4 - x) & 1:
                        on.add(y * 10 + x)
        return on

    def indicators(self):
        on = self.indicator_bits()
        return [name for n, name in self.INDICATORS if n in on]


# ---------------------------------------------------------------------------
# DockBus (Hexbus) at the wire level
# ---------------------------------------------------------------------------
class DockBus:
    """The TMS70C46 DockBus port as the ROM drives it.

    P14 (010Eh): write drives HD0-HD3; read returns the lines.
    P15 (010Fh): write d0 = drive HSK, d1 = drive BAV (1 = pull the line
                 low); driving HSK also clears the IRQ latch.  Read d0 =
                 HSK low (by anyone, the TI-74 included), d1 = BAV low,
                 d3 = IRQ latch: a device pulled HSK low.  The ROM uses
                 ORP and ANDP on P15, so the bits it reads go back out.
    A transfer, as CPU ROM F5AEh makes it: BAV low, then the PAB's nine
    header bytes (device, command, logical unit, record number, buffer
    length, data length; two-byte fields low byte first) and the data,
    each byte low nibble first, one HSK pulse per nibble, waiting for HSK
    to go high before each; then the device's answer - data length (2),
    data, status - one nibble per IRQ; then BAV high.  A device that does
    not answer leaves the TI-74 waiting for an IRQ until timer 1 (32.8 ms
    per nibble) gives up with status FFh.
    The device side here is a model: `answer(dev, cmd, lun, rec, buflen,
    data)` returns (status, answer bytes), or None for no device."""

    def __init__(self, answer=None):
        self.answer = answer
        self.log = []
        self.reset()

    def reset(self):
        self.m_hsk = False
        self.m_bav = False
        self.lines_out = 0x0F
        self.dev_lines = 0x0F
        self.irq = False
        self.rx = []            # nibbles from the TI-74
        self.tx = []            # nibbles for the TI-74
        self.state = 'idle'

    def status_read(self):
        return (1 if self.m_hsk else 0) | (2 if self.m_bav else 0) | (8 if self.irq else 0)

    def data_read(self):
        # While a device answers, the TI-74 reads the nibble the device
        # put on HD0-HD3 when it pulled HSK low (the IRQ).  The ROM does
        # not release the lines itself after its last nibble, so the
        # TMS70C46 must drive them only during its own HSK pulses; how it
        # does so is not visible from the ROM.
        if self.state == 'answer':
            return self.dev_lines | 0xF0
        return (self.lines_out & self.dev_lines) | 0xF0

    def data_write(self, v):
        self.lines_out = v & 0x0F

    def status_write(self, v):
        hsk = bool(v & 1)
        bav = bool(v & 2)
        if hsk:
            self.irq = False
        if bav and not self.m_bav:
            self.state = 'message'
            self.rx = []
            self.tx = []
            self.dev_lines = 0x0F
        if not bav and self.m_bav:
            self.state = 'idle'
            self.irq = False
            self.dev_lines = 0x0F
        if self.state == 'message' and hsk and not self.m_hsk:
            self.rx.append(self.lines_out)
            self.check_message()
        elif self.state in ('answer', 'ready') and self.m_hsk and not hsk:
            self.state = 'answer'
            self.next_nibble()
        self.m_hsk, self.m_bav = hsk, bav

    def bytes_in(self):
        r = self.rx
        return bytes(r[i] | r[i + 1] << 4 for i in range(0, len(r) - 1, 2))

    def check_message(self):
        if len(self.rx) & 1:
            return
        b = self.bytes_in()
        if len(b) < 9:
            return
        dlen = b[7] | b[8] << 8
        if len(b) < 9 + dlen:
            return
        dev, cmd, lun = b[0], b[1], b[2]
        rec = b[3] | b[4] << 8
        buflen = b[5] | b[6] << 8
        data = b[9:9 + dlen]
        res = self.answer(dev, cmd, lun, rec, buflen, data) if self.answer else None
        self.log.append((dev, cmd, lun, rec, buflen, bytes(data), res))
        if res is None:
            self.state = 'absent'
            return
        status, ans = res
        out = bytes([len(ans) & 0xFF, len(ans) >> 8]) + bytes(ans) + bytes([status])
        self.tx = []
        for ch in out:
            self.tx += [ch & 15, ch >> 4]
        self.state = 'ready'         # the first nibble goes out when HSK is released

    def next_nibble(self):
        if self.tx:
            self.dev_lines = self.tx.pop(0)
            self.irq = True
        else:
            self.dev_lines = 0x0F


# ---------------------------------------------------------------------------
# The machine
# ---------------------------------------------------------------------------
class PowerOff(Exception):
    pass


class TI74System:
    """A TI-74 with TI's ROMs.  `cart` is a cartridge ROM image (up to
    32 KB at 4000h); `ram` an initial 8 KB RAM image (default zeros, as
    MAME starts it)."""

    def __init__(self, cpu_rom, sys_rom, cart=b'', ram=None, battery_ok=True,
                 cart_ram=None, slow_memory=1.0):
        """cart_ram: a bytearray for a RAM cartridge at 4000h (8, 16 or
        32 KB; it is kept up to date in place).  slow_memory: how many
        times longer an instruction takes when it runs from the system ROM
        or the cartridge while P24 selects the slow-memory divider (MAME
        does not model this; its author put the TI-74's normal setting at
        about four times slower)."""
        assert len(cpu_rom) == 0x1000 and len(sys_rom) == 0x8000
        self.sys_rom = sys_rom
        self.cpu_rom = cpu_rom
        m = self.mem = bytearray(b'\xff' * 0x10000)
        m[0:0x80] = bytes(0x80)
        m[0x2000:0x4000] = ram if ram is not None else bytes(0x2000)
        self.cart = cart
        self.cart_ram = cart_ram
        self.cart_wp = False            # a RAM cartridge's write-protect switch
        self.load_cart()
        m[0xF000:0x10000] = cpu_rom
        self.slow_memory = slow_memory
        self.kbd = Keyboard()
        self.lcd = LCD()
        self.bus = DockBus(self.bus_answer)
        self.battery_ok = battery_ok
        self.bp = {}                # PC -> list of callbacks
        self.cpu = cpu = TMS7000(m)
        cpu.wr_guard = self.write_io
        cpu.wr_guard_read = self.read_pf
        cpu.push_guard = self.push_watch
        cpu.trap_handler = None
        self.patch_cpu()
        self.power = True
        self.halted = False
        self.max_sp = 0
        self.power_offs = 0
        self.reset()

    def load_cart(self):
        m = self.mem
        m[0x4000:0xC000] = b'\xff' * 0x8000
        if self.cart_ram is not None:
            m[0x4000:0x4000 + len(self.cart_ram)] = self.cart_ram
        else:
            m[0x4000:0x4000 + len(self.cart)] = self.cart

    def insert(self, cart=b'', cart_ram=None):
        """Change the cartridge (do it with the power off)."""
        self.sync_cart_ram()
        self.cart, self.cart_ram = cart, cart_ram
        self.load_cart()

    def sync_cart_ram(self):
        if self.cart_ram is not None:
            n = len(self.cart_ram)
            self.cart_ram[:] = self.mem[0x4000:0x4000 + n]

    # ------------------------------------------------------- save state --
    STATE_KEYS = ('io0', 'int1_level', 'int3_level', 't1data', 't1ctl', 't1_running',
                  't1_start', 't1_tick', 't1_dec', 'capture', 'next_event', 'portb',
                  'control', 'power', 'idle', 'bank')
    LCD_KEYS = ('ac', 'cg', 'direction', 'shift_on', 'disp_shift', 'display_on',
                'cursor_on', 'blink_on', 'num_line', 'busy_until')

    def get_state(self):
        """Everything needed to carry on later, as plain Python values."""
        self.sync_cart_ram()
        st = {k: getattr(self, k) for k in self.STATE_KEYS}
        st['ports'] = dict(self.ports)
        st['cpu'] = (self.cpu.pc, self.cpu.sp, self.cpu.st, self.cpu.icount)
        st['regs'] = bytes(self.mem[0:0x200])
        st['ram'] = bytes(self.mem[0x2000:0x4000])
        st['lcd'] = {k: getattr(self.lcd, k) for k in self.LCD_KEYS}
        st['ddram'] = bytes(self.lcd.ddram)
        st['cgram'] = bytes(self.lcd.cgram)
        st['kbd_select'] = self.kbd.select
        st['cart_ram'] = bytes(self.cart_ram) if self.cart_ram is not None else None
        return st

    def set_state(self, st):
        for k in self.STATE_KEYS:
            if k != 'bank':
                setattr(self, k, st[k])
        self.ports = dict(st['ports'])
        self.cpu.pc, self.cpu.sp, self.cpu.st, self.cpu.icount = st['cpu']
        self.mem[0:0x200] = st['regs']
        self.mem[0x2000:0x4000] = st['ram']
        for k in self.LCD_KEYS:
            setattr(self.lcd, k, st['lcd'][k])
        self.lcd.ddram[:] = st['ddram']
        self.lcd.cgram[:] = st['cgram']
        self.kbd.select = st['kbd_select']
        self.kbd.release_all()
        if st.get('cart_ram') is not None and self.cart_ram is not None \
                and len(st['cart_ram']) == len(self.cart_ram):
            self.cart_ram[:] = st['cart_ram']
            self.load_cart()
        self.bank = None
        self.set_bank(st['bank'])
        self.bus.reset()
        self.update_pend()

    # ------------------------------------------------------------ reset --
    def reset(self):
        cpu = self.cpu
        self.io0 = 0x00
        self.int1_level = self.battery_ok
        self.int3_level = False
        if self.int1_level:
            self.io0 |= 0x02
        self.t1data = 0
        self.t1ctl = 0
        self.t1_running = False
        self.t1_start = 0
        self.t1_tick = 8
        self.t1_dec = 0
        self.capture = 0
        self.next_event = INF
        self.portb = 0xFF
        self.ports = {8: 0xFF, 9: 0, 10: 0xFF, 11: 0}
        self.control = 0
        self.kbd.select = 0xFF
        self.set_bank(3)
        self.set_bank(0)
        self.bus.reset()
        self.lcd_reset_pending = False
        self.update_pend()
        # MAME: SP=FF, then the TRAP 0 opcode runs
        cpu.st = 0
        cpu.sp = 0xFF
        cpu.push16(cpu.pc)
        cpu.pc = self.mem[0xFFFE] << 8 | self.mem[0xFFFF]
        cpu.icount += 17
        self.idle = False

    def set_bank(self, b):
        b &= 3
        if getattr(self, 'bank', None) != b:
            self.bank = b
            self.mem[0xC000:0xE000] = self.sys_rom[b * 0x2000:(b + 1) * 0x2000]

    # -------------------------------------------------------- interrupts --
    def update_pend(self):
        io = self.io0
        self.pend = bool((io >> 1) & io & 0x15)

    def irq(self):
        cpu = self.cpu
        io = self.io0
        for line, shift in ((0, 0), (1, 2), (2, 4)):
            if (io >> shift & 3) == 3:
                io &= ~(2 << shift) & 0xFF
                if line == 0 and self.int1_level:
                    io |= 0x02
                self.io0 = io
                self.update_pend()
                cpu.icount += 19
                cpu.push8(cpu.st)
                cpu.push16(cpu.pc)
                cpu.st = 0
                v = 0xFFFC - 2 * line
                cpu.pc = self.mem[v] << 8 | self.mem[v + 1]
                return True
        return False

    def set_int3(self, level):
        # INT3 is the TMS70C46's key interrupt.  Taken here as edge-
        # triggered: a level-triggered INT3 would hang the KEYIN sleep
        # while a modifier key is held (the handler stops the timer).
        if level and not self.int3_level:
            self.capture = self.timer_value()
            self.io0 |= 0x20
            self.update_pend()
        self.int3_level = level

    def key_changed(self):
        self.set_int3(self.kbd.read() != 0)

    # ------------------------------------------------------------ timer --
    def timer_value(self):
        if not self.t1_running:
            return self.t1_dec
        k = (self.cpu.icount - self.t1_start) // self.t1_tick
        return self.t1data - k % (self.t1data + 1) if self.t1data >= 0 else 0

    def timer_reload(self):
        if self.t1ctl & 0x80:
            self.t1_running = True
            self.t1_start = self.cpu.icount
            self.t1_tick = 8 * ((self.t1ctl & 0x1F) + 1)
            self.next_event = self.t1_start + (self.t1data + 1) * self.t1_tick
        else:
            if self.t1_running:
                self.t1_dec = self.timer_value()
            self.t1_running = False
            self.next_event = INF

    def events(self):
        while self.cpu.icount >= self.next_event:
            self.io0 |= 0x08
            self.t1_start = self.next_event
            self.next_event = self.t1_start + (self.t1data + 1) * self.t1_tick
        self.update_pend()

    # ---------------------------------------------------- memory and I/O --
    def push_watch(self, sp):
        if sp > self.max_sp:
            self.max_sp = sp

    def read_pf(self, a):
        """Called before an instruction reads 0100h-01FFh."""
        p = a - 0x100
        m = self.mem
        if p == 0:
            m[a] = self.io0
        elif p == 2:
            m[a] = self.timer_value() & 0xFF
        elif p == 3:
            m[a] = self.capture
        elif p == 4:
            m[a] = self.kbd.read()
        elif p == 6:
            m[a] = self.portb
        elif p in self.ports:
            m[a] = self.ports[p]
        elif p == 12:
            m[a] = 0xFF
        elif p == 14:
            m[a] = self.bus.data_read()
        elif p == 15:
            m[a] = self.bus.status_read()
        elif p == 24:
            m[a] = self.control
        else:
            m[a] = 0x00

    def read_io(self, a):
        """Called before an instruction reads memory at address a."""
        if 0x100 <= a < 0x200:
            self.read_pf(a)
        elif a == 0x1000:
            self.mem[a] = self.lcd.control_read(self.cpu.icount)
        elif a == 0x1001:
            self.mem[a] = self.lcd.data_read(self.cpu.icount)

    def write_io(self, a, v):
        m = self.mem
        if 0x2000 <= a < 0x4000:
            m[a] = v
        elif self.cart_ram is not None and 0x4000 <= a < 0x4000 + len(self.cart_ram):
            if not self.cart_wp:
                m[a] = v
        elif 0x100 <= a < 0x200:
            self.write_pf(a - 0x100, v)
        elif a == 0x1000:
            self.lcd.control_write(v, self.cpu.icount)
        elif a == 0x1001:
            self.lcd.data_write(v, self.cpu.icount)
        # registers 80h-FFh, ROM and unmapped space ignore writes

    def write_pf(self, p, v):
        if p == 0:
            io = self.io0
            io = (io & (~v & 0x2A)) | (v & 0xD5)
            if v & 0x02:
                io = (io & ~0x02) | (0x02 if self.int1_level else 0)
            self.io0 = io & 0xFF
            self.update_pend()
        elif p == 2:
            self.t1data = v
        elif p == 3:
            self.t1ctl = v & ~0x20
            self.timer_reload()
            if not v & 0x80:
                self.io0 &= ~0x08
                self.update_pend()
        elif p == 6:
            self.portb = v
            self.set_bank(v & 3)
            if not v & 4 and self.power:
                self.power = False
                self.power_offs += 1
                raise PowerOff()
        elif p in self.ports:
            self.ports[p] = v
        elif p == 12:
            if not self.control & 0x20:
                self.kbd.select = v
                self.key_changed()
        elif p == 14:
            self.bus.data_write(v)
        elif p == 15:
            self.bus.status_write(v)
        elif p == 24:
            if ~self.control & v & 0x20:
                self.kbd.select = 0xFF
                self.key_changed()
            self.control = v
        # P13 and others: no effect modelled

    # --------------------------------------------------------- CPU hooks --
    def patch_cpu(self):
        cpu = self.cpu
        t = cpu.t
        mem = self.mem
        read_io = self.read_io
        read_pf = self.read_pf

        def io_addr(a):
            return 0x100 <= a < 0x200 or 0x1000 <= a < 0x1002

        def lda_dir(op):
            cpu.icount += 11
            a = cpu.imm16()
            if io_addr(a):
                read_io(a)
            v = mem[a]
            mem[0] = v
            cpu.set_cnz(v)

        def lda_inx(op):
            cpu.icount += 13
            a = (cpu.imm16() + mem[1]) & 0xFFFF
            if io_addr(a):
                read_io(a)
            v = mem[a]
            mem[0] = v
            cpu.set_cnz(v)

        def lda_ind(op):
            cpu.icount += 10
            a = cpu.r16(cpu.imm8())
            if io_addr(a):
                read_io(a)
            v = mem[a]
            mem[0] = v
            cpu.set_cnz(v)

        def cmpa(v):
            tt = (mem[0] - v) & 0xFFFF
            cpu.set_nz(tt)
            cpu.set_c(~tt)

        def cmpa_dir(op):
            cpu.icount += 12
            a = cpu.imm16()
            if io_addr(a):
                read_io(a)
            cmpa(mem[a])

        def cmpa_inx(op):
            cpu.icount += 14
            a = (cpu.imm16() + mem[1]) & 0xFFFF
            if io_addr(a):
                read_io(a)
            cmpa(mem[a])

        def cmpa_ind(op):
            cpu.icount += 11
            a = cpu.r16(cpu.imm8())
            if io_addr(a):
                read_io(a)
            cmpa(mem[a])

        t[0x8A], t[0xAA], t[0x9A] = lda_dir, lda_inx, lda_ind
        t[0x8D], t[0xAD], t[0x9D] = cmpa_dir, cmpa_inx, cmpa_ind

        # peripheral read-modify-write and test ops: refresh the port first
        for base, off in ((0x80, 0), (0x90, 0), (0xA0, 1)):
            for x in (3, 4, 5, 6, 7):
                orig = t[base | x]

                def wrapped(op, orig=orig, off=off):
                    read_pf(0x100 + mem[(cpu.pc + off) & 0xFFFF])
                    orig(op)
                t[base | x] = wrapped

        def idle(op):
            cpu.icount += 6
            self.idle = True
            self.wait_irq()
            self.idle = False

        t[0x01] = idle

    def wait_irq(self):
        """IDLE: let time pass until an enabled interrupt is pending."""
        cpu = self.cpu
        while not (self.pend and cpu.st & ST_I):
            if self.on_idle():
                continue
            if self.next_event == INF:
                raise Stop('IDLE with nothing to wake it')
            if cpu.icount < self.next_event:
                cpu.icount = self.next_event
            self.events()

    def on_idle(self):
        """Hook for the key feeder: return True if it changed something."""
        return False

    # ------------------------------------------------------------- bus ---
    def bus_answer(self, dev, cmd, lun, rec, buflen, data):
        return None

    # ------------------------------------------------------------- run ---
    def run(self, cycles=None, until=None):
        """Run for `cycles` CPU cycles, or until `until()` is true (checked
        at breakpoints and after each instruction when given)."""
        cpu = self.cpu
        step = cpu.step
        bp = self.bp
        limit = cpu.icount + cycles if cycles else INF
        slow = self.slow_memory - 1.0
        try:
            while cpu.icount < limit:
                if self.pend and cpu.st & ST_I:
                    self.irq()
                pc = cpu.pc
                f = bp.get(pc)
                if f:
                    for g in f:
                        g()
                if slow and 0x4000 <= pc < 0xE000 and self.control & 0x1F > 0x10:
                    c0 = cpu.icount
                    step()
                    cpu.icount += int((cpu.icount - c0) * slow)
                else:
                    step()
                if cpu.icount >= self.next_event:
                    self.events()
                if until is not None and until():
                    return 'until'
        except PowerOff:
            return 'power off'
        except Stop as e:
            return str(e)
        return 'cycles'

    def on(self):
        """Press ON: power the machine back up (RAM is kept)."""
        self.power = True
        self.cpu.pc = 0
        self.reset()

    def add_bp(self, addr, fn):
        self.bp.setdefault(addr, []).append(fn)

    # ------------------------------------------------------------ view ---
    def screen(self):
        return self.lcd.text().rstrip()


# ---------------------------------------------------------------------------
# Key feeder: types into the machine the way fingers do
# ---------------------------------------------------------------------------
# Addresses in the PD12 system ROM (bank 0) that the feeder watches.
A_SCAN = 0xC56B           # keyboard scan, called by KSTAT and KEYIN
A_SCAN_RET = (0xC531, 0xC4E5)   # where the scan returns in KEYIN and KSTAT
A_KEYIN = 0xC4F9          # KEYIN entry
A_KEYIN_RET = 0xC554      # KEYIN's only RETS
A_KEYIN_SLEEP = 0xC522    # return address of KEYIN's CALL to the sleep routine
A_CHKBRK = 0xDEB9
A_CHKBRK_RET = 0xDEC8


class Feeder:
    """Holds each key (with its modifiers) down until a keyboard scan that
    saw it has finished, then lets go and waits for a scan to see the
    keyboard empty before the next key.  Keys marked pollable may go
    down at any time; others only while KEYIN is waiting, so that a
    program's KEY? polls do not take them (as with tms7emu.py's model).
    When KEYIN goes to sleep with nothing left to type, the run stops
    with 'input exhausted'."""

    def __init__(self, m):
        self.m = m
        self.q = []              # (keys tuple, pollable, label)
        self.state = 'idle'
        self.cur = None
        self.in_keyin = False
        self.log = []            # (label, code the OS put in r92 when taken)
        self.stop_when_empty = True
        b0 = self.bank0
        m.add_bp(A_SCAN, b0(self.scan_entry))
        for a in A_SCAN_RET:
            m.add_bp(a, b0(self.scan_done))
        m.add_bp(A_KEYIN, b0(self.keyin_entry))
        m.add_bp(A_KEYIN_RET, b0(self.keyin_exit))
        m.add_bp(A_CHKBRK, b0(self.scan_entry))
        m.add_bp(A_CHKBRK_RET, b0(self.scan_done))
        m.on_idle = self.on_idle

    def bank0(self, f):
        m = self.m

        def g():
            if m.bank == 0:
                f()
        return g

    def push(self, keys, pollable=False, label=None):
        """keys: a tuple of key names, or one character to type."""
        self.q.append((keys if isinstance(keys, str) else tuple(keys), pollable, label))

    def allowed(self):
        return self.q and (self.q[0][1] or self.in_keyin)

    def press_next(self):
        keys, pollable, label = self.q[0]
        if isinstance(keys, str):
            ucl = bool(self.m.mem[0x201D] & 4)
            seq = keys_for_char(keys, ucl)
            if seq is None:
                self.q.pop(0)
                self.log.append((label, None, None))
                return
            if len(seq) > 1:
                self.q.insert(0, (seq[0], pollable, 'UCL'))
                keys = seq[0]
            else:
                keys = seq[0]
                self.q[0] = (keys, pollable, label)
        self.q.pop(0)
        self.cur = (keys, label)
        self.m.kbd.press(keys)
        self.m.key_changed()
        self.state = 'down'

    def scan_entry(self):
        if self.state == 'idle' and self.allowed():
            self.press_next()

    def scan_done(self):
        if self.state == 'down':
            self.log.append((self.cur[1], self.m.mem[92], self.m.mem[1]))
            self.m.kbd.release_all()
            self.m.key_changed()
            self.state = 'up'
        elif self.state == 'up':
            self.state = 'idle'

    def keyin_entry(self):
        self.in_keyin = True

    def keyin_exit(self):
        self.in_keyin = False

    def on_idle(self):
        m = self.m
        if self.state == 'idle' and self.allowed():
            self.press_next()
            return True
        if self.state == 'idle' and not self.q and self.in_keyin and self.stop_when_empty:
            raise Stop('input exhausted')
        return False


# ---------------------------------------------------------------------------
# Typing text: which keys make which character (from the ROM's tables;
# BASIC mode).  Letters follow UCL: without it a letter key gives lower
# case and SHIFT upper case; with it both give upper case.
# ---------------------------------------------------------------------------
SHIFTED = {'!': '1', '"': '2', '#': '3', '$': '4', '%': ',', '&': '5', "'": 'SPACE',
           '(': 'UP', ')': 'DOWN', ':': ';', '<': '0', '=': 'ENTER', '>': '.',
           '?': '+/-', '^': '6'}
CONTROL = {'@': '2', '[': '8', '\\': '/', ']': '9', '_': '5', '`': '3', '{': '6',
           '|': '1', '}': '7', '~': '4'}
PLAIN = {' ': 'SPACE', ',': ',', '.': '.', ';': ';', '+': '+', '-': '-', '*': '*',
         '/': '/', '\n': 'ENTER', '\r': 'ENTER'}
UCL_TOGGLE = ('SHIFT', 'CLR')


def keys_for_char(ch, ucl):
    """Key combinations that type `ch`: a list (a UCL toggle may come
    first), or None if the keyboard cannot type it."""
    if 'a' <= ch <= 'z':
        return ([UCL_TOGGLE] if ucl else []) + [(ch.upper(),)]
    if 'A' <= ch <= 'Z':
        return [(ch,)] if ucl else [('SHIFT', ch)]
    if '0' <= ch <= '9':
        return [(ch,)]
    if ch in PLAIN:
        return [(PLAIN[ch],)]
    if ch in SHIFTED:
        return [('SHIFT', SHIFTED[ch])]
    if ch in CONTROL:
        return [('CTL', CONTROL[ch])]
    return None


# ---------------------------------------------------------------------------
# Running a cartridge program from BASIC, with a transcript of the display
# made the same way as tms7emu.py's model makes it
# ---------------------------------------------------------------------------
TRAP20, TRAP21 = 0xF125, 0xF161      # CALPAG and BRPAG in the CPU ROM
OS_INBUF, OS_INLEN = 0x203E, 80
K_ENTER, K_BREAK, K_OFF = 0x0D, 0xE7, 0xE6


class CartRun:
    """A TI-74 with TI's ROMs and a cartridge.  enter(keys) types
    RUN "<keyword>" at the BASIC prompt and then `keys`, and records the
    display: a frame each time the cartridge clears the display (17h) or
    waits for a key (04h, marked " [key]"), and "> line" for each line the
    editor (02h) returns."""

    def __init__(self, cpu_rom, sys_rom, cart, files_dir='files', keyword='FORTH',
                 devices=None):
        self.m = m = TI74System(cpu_rom, sys_rom, cart)
        self.cpu = m.cpu
        self.mem = m.mem
        if devices is None:
            from tms7emu import DockDevices
            devices = DockDevices(files_dir)
        self.devices = devices
        self.units = devices.units
        m.bus.answer = self.bus_answer
        self.f = Feeder(m)
        self.keyword = keyword
        self.transcript = []
        self.pab_log = []
        self.violations = []
        self.editor_flag_ok = True
        self.max_sp_os = 0
        self.max_sp = 0
        self.os_calls = 0
        self.stopped = None
        self.dirty = False
        self.editing = False
        self.pending_02 = None
        self.at_basic = False
        self.booted = False
        self.leaving = False
        self.cart_io = False
        m.add_bp(TRAP20, self.on_calpag)
        m.add_bp(0xF5AE, self.on_ios)
        m.add_bp(TRAP21, self.on_brpag)

    # ------------------------------------------------------------ DockBus --
    def on_ios(self):
        # who called the PAB executor: the cartridge, or BASIC itself (RUN
        # sends device 0 command FFh, a reset no device answers)
        self.cart_io = 0x4000 <= self.ret_addr() < 0xC000

    def bus_answer(self, dev, cmd, lun, rec, buflen, data):
        st, ans = self.devices.bus(dev, cmd, lun, buflen, bytes(data), None)
        if self.cart_io:
            self.pab_log.append((dev, cmd, lun, buflen, len(data),
                                 data[2] if cmd == 0 and len(data) > 2 else None))
        if st == 0xFF and not ans:
            return None                       # nobody answers: the TI-74 times out
        return st, ans[:buflen]

    # --------------------------------------------------------- OS watch --
    def ret_addr(self):
        sp = self.cpu.sp
        return self.mem[(sp - 1) & 0xFF] << 8 | self.mem[sp]

    def on_calpag(self):
        ra = self.ret_addr()
        if not 0x2000 <= ra < 0xC000:          # the cartridge, or code it
            return                             # runs in RAM (MCALL)
        fn = self.mem[ra]
        self.os_calls += 1
        sp = self.cpu.sp - 2
        if sp > self.max_sp_os:
            self.max_sp_os = sp
        if fn == 0x17:
            self.flush()
        elif fn == 0x04:
            self.flush(' [key]')
        elif fn == 0x12:
            if not self.editing:
                self.dirty = True
        elif fn == 0x0B:
            self.editing = True
        elif fn == 0x02:
            if (self.mem[76] & 0x88) != 0x08:
                self.editor_flag_ok = False
            back = (ra + 1) & 0xFFFF
            self.pending_02 = (back, self.cpu.sp - 2)
            if back not in self.m.bp:
                self.m.add_bp(back, self.after_02)

    def after_02(self):
        p = self.pending_02
        if p is None or self.cpu.pc != p[0] or self.cpu.sp != p[1]:
            return
        self.pending_02 = None
        k = self.mem[92]
        # the editor keeps the line back to front: position 0 at 208Dh; it
        # returns only for a key it does not handle (ENTER, BREAK, OFF, the
        # up and down arrows, RUN, FN and CTL keys)
        top = OS_INBUF + OS_INLEN - 1
        line = bytes(self.mem[top - i] for i in range(OS_INLEN)).decode('latin1').rstrip()
        self.transcript.append('> ' + line + key_mark(k))
        self.editing = False

    def on_brpag(self):
        if self.leaving:
            self.leaving = False            # the BRPAG that stopped the run
            return
        ra = self.ret_addr()
        if 0x4000 <= ra < 0xC000 and self.mem[ra] == 0x16:
            self.flush()
            self.leaving = True
            raise Stop('BYE')

    def flush(self, mark=''):
        if self.dirty:
            self.transcript.append(self.m.lcd.text().rstrip() + mark)
            self.dirty = False

    def output(self):
        return [l for l in self.transcript if not l.startswith('> ')]

    # ------------------------------------------------------------ typing --
    def type(self, text, hidden=False):
        """Queue keystrokes as tms7emu.TI74.type does: lines end with
        ENTER; {BREAK}, {OFF} and {KEY:c} are keys a poll can see."""
        i = 0
        f = self.f
        while i < len(text):
            if text.startswith('{BREAK}', i):
                f.push(('BREAK',), True, '{BREAK}'); i += 7; continue
            if text.startswith('{OFF}', i):
                f.push(('OFF',), True, '{OFF}'); i += 5; continue
            if text.startswith('{KEY:', i):
                f.push(text[i + 5], True, text[i + 5]); i += 7; continue
            if text.startswith('{ENTER}', i):
                f.push(('ENTER',), False, '\n'); i += 7; continue
            tok = key_token(text, i)
            if tok:
                f.push(KEY_TOKENS[tok[0]][1], False, '{%s}' % tok[0]); i += tok[1]; continue
            f.push(text[i], False, text[i])
            i += 1

    # --------------------------------------------------------------- run --
    def run_until_basic_prompt(self, cycles=40_000_000):
        """Boot, or come back, to the BASIC prompt."""
        m = self.m
        self.f.q = []
        self.f.stop_when_empty = True
        r = m.run(cycles)
        if not self.booted:
            # the first power-up of blank RAM shows "W30 Initialized": a key clears it
            self.booted = True
            if 'Initialized' in m.lcd.text():
                self.f.push(('ENTER',), False, 'ENTER')
                r = m.run(cycles)
        self.at_basic = True
        return r

    def to_basic(self):
        """Leave the cartridge the way Forth74's BYE does: OS routine 0Fh
        (BASIC's memory set up empty), then BRPAG 16h (the BASIC command
        loop, which resets the stack).  The two calls run from the
        register file, as the OS runs its own power-off code."""
        m = self.m
        cpu = self.cpu
        m.kbd.release_all()
        m.key_changed()
        self.f.state = 'idle'
        self.f.in_keyin = False
        self.mem[0x70:0x74] = b'\xEB\x0F\xEA\x16'    # TRAP 20 0Fh, TRAP 21 16h
        cpu.sp = 0x1F
        cpu.pc = 0x0070
        cpu.st = 0
        m.idle = False
        m.set_bank(m.portb & 3)
        self.pending_02 = None
        return self.run_until_basic_prompt()

    def enter(self, keys, max_cycles=400_000_000, keyword=None):
        """Type RUN "<keyword>" at the BASIC prompt, then the keys.  If the
        TI-74 was switched off, press ON first: a cartridge that starts at
        power-on (Forth74 does, when it was what switched the TI-74 off)
        is then waiting in its editor already, and gets the keys alone."""
        started = False
        if not self.booted:
            self.run_until_basic_prompt()
        elif not self.m.power:
            self.transcript = []
            self.dirty = False
            self.editing = False
            self.m.on()                       # switched off: press ON
            self.run_until_basic_prompt()
            started = self.pending_02 is not None
        elif not self.at_basic:
            self.to_basic()
        if not started:
            self.transcript = []
            self.dirty = False
            self.editing = False
        self.f.q = []
        if not started:
            self.type('RUN "%s"\n' % (keyword or self.keyword))
        self.type(keys)
        self.at_basic = False
        r = self.m.run(max_cycles)
        if r == 'cycles':
            r = 'cycle limit'
        elif r == 'power off':
            r = 'OFF'
        if r == 'BYE':
            self.at_basic = True
            # let BASIC reach its prompt
            self.f.q = []
            self.m.run(20_000_000)
        self.stopped = r
        self.flush()
        if self.m.max_sp > self.max_sp:
            self.max_sp = self.m.max_sp
        return r


    def power_on(self, keys='', max_cycles=400_000_000):
        """Switch the TI-74 off if it is on (the OFF key at the BASIC
        prompt, or wherever the cartridge left it), press ON and type the
        keys, whatever comes up.  Returns what stopped the run: 'BYE' when
        the cartridge went to BASIC's command loop."""
        if not self.booted:
            self.run_until_basic_prompt()
        m = self.m
        if m.power:
            self.f.q = []
            self.type('{OFF}')
            m.run(max_cycles)
        self.transcript = []
        self.dirty = False
        self.editing = False
        self.pending_02 = None
        self.f.q = []
        m.on()
        self.type(keys)
        self.at_basic = False
        r = m.run(max_cycles)
        if r == 'cycles':
            r = 'cycle limit'
        elif r == 'power off':
            r = 'OFF'
        if r == 'BYE':
            self.at_basic = True
            self.f.q = []
            m.run(20_000_000)
        self.stopped = r
        self.flush()
        return r

# ---------------------------------------------------------------------------
# Command line
# ---------------------------------------------------------------------------
if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(
        description='Run a cartridge under TI\'s own ROMs: boot the TI-74, type '
                    'RUN "KEYWORD" at the BASIC prompt, then the keys, and show '
                    'the display as the tests record it.')
    ap.add_argument('--roms', help='ROM directory, or CPU,SYSTEM paths (default: $TI74_ROMS)')
    ap.add_argument('--cart', help='cartridge image')
    ap.add_argument('--run', metavar='KEYWORD', help='the keyword to RUN')
    ap.add_argument('--keys', default='', help='keys to type after RUN; \\n is ENTER')
    ap.add_argument('--input', help='a file of keys to type instead')
    ap.add_argument('--files', default='files', help='folder for DockBus files')
    a = ap.parse_args()
    cpu_rom, sys_rom, desc = find_roms(a.roms)
    cart = open(a.cart, 'rb').read() if a.cart else b''
    if a.run:
        keys = open(a.input).read() if a.input else a.keys.replace('\\n', '\n')
        r = CartRun(cpu_rom, sys_rom, cart, files_dir=a.files, keyword=a.run)
        stop = r.enter(keys)
        print('\n'.join(r.transcript))
        print('-- stopped: %s; %.2f s of TI-74 time; ROMs: %s' % (stop, r.cpu.icount / 2e6, desc))
    else:
        t = TI74System(cpu_rom, sys_rom, cart)
        print('ROMs:', desc)
        r = t.run(4_000_000)
        print('[%s]' % t.screen(), ' '.join(t.lcd.indicators()))
