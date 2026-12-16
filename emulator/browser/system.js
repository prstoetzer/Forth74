// system.js - the whole TI-74 BASICALC, running TI's own ROMs: a port of
// tools/ti74sys.py, the machine model the Forth74 tests run under when
// they run under the real ROMs.  The CPU core is cpu.js, with TI's 4 KB
// CPU ROM and 32 KB system ROM, and around them:
//   TMS70C46  IOCNT0 and its three interrupts, timer 1 with its prescaler
//             and capture latch, IDLE, port A (keyboard rows), port B
//             (system ROM bank, power latch), port E behind P12 (keyboard
//             columns), the control register P24, the DockBus port P14/P15
//   HD44780   the display controller at 1000h/1001h
//   keyboard  the 8x8 matrix, and a feeder that types text into it
//   DockBus   Hexbus at the wire level; the devices are periph.js's
// The hardware facts come from MAME (ti74.cpp, tms7000.cpp, hd44780.cpp,
// BSD-3-Clause; see THIRD_PARTY_NOTICES.md) and from reading the ROMs.
// The ROM images are Texas Instruments'; the page asks for them and keeps
// them in the browser, and they go nowhere else.

import { TMS7000, Stop, I as ST_I } from './cpu.js';

export const KNOWN_ROMS = {
  0x55A2F7C0: ['cpu', 'C70009 (TMS70C46 internal ROM)'],
  0x019AAA2F: ['sys', 'system ROM 1060281-101, HN61256PD12'],
  0x499B69D1: ['sys', 'system ROM 001060281-1, HN61256PC93'],
};
export const PD12 = 0x019AAA2F;

const CRC = new Uint32Array(256);
for (let n = 0; n < 256; n++) {
  let c = n;
  for (let k = 0; k < 8; k++) c = (c & 1) ? 0xEDB88320 ^ (c >>> 1) : c >>> 1;
  CRC[n] = c >>> 0;
}
export function crc32(b) {
  let c = 0xFFFFFFFF;
  for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 0xFF] ^ (c >>> 8);
  return (c ^ 0xFFFFFFFF) >>> 0;
}

export function identifyRom(data) {
  // [kind, name, crc]: kind 'cpu' (4 KB) or 'sys' (32 KB), or null
  if (data.length !== 0x1000 && data.length !== 0x8000) return null;
  const crc = crc32(data);
  const known = KNOWN_ROMS[crc];
  if (known) return [known[0], known[1], crc];
  const kind = data.length === 0x1000 ? 'cpu' : 'sys';
  return [kind, 'unknown ' + kind + ' ROM, CRC ' + crc.toString(16).toUpperCase().padStart(8, '0'), crc];
}

// ---------------------------------------------------------------------------
// Keyboard: MAME's matrix.  Port E bit c selects column c; port A bit r is
// row r; a pressed key reads as 1.
// ---------------------------------------------------------------------------
export const MATRIX = [
  ['M', 'K', 'I', 'LEFT', null, 'U', 'J', 'N'],
  [',', 'L', 'O', 'RIGHT', null, 'Y', 'H', 'B'],
  ['SPACE', ';', 'P', 'UP', null, 'T', 'G', 'V'],
  ['ENTER', null, 'CLR', 'DOWN', 'RUN', 'R', 'F', 'C'],
  ['+/-', '1', '4', '7', 'BREAK', 'E', 'D', 'X'],
  ['0', '2', '5', '8', 'MODE', 'W', 'S', 'Z'],
  ['.', '3', '6', '9', 'OFF', 'Q', 'A', null],
  ['+', '-', '*', '/', null, 'FN', 'CTL', 'SHIFT'],
];
export const KEYPOS = {};
MATRIX.forEach((col, c) => col.forEach((k, r) => { if (k) KEYPOS[k] = [c, r]; }));

export class Keyboard {
  constructor() {
    this.down = new Array(8).fill(0);     // per column, a bit per row
    this.select = 0xFF;
  }

  press(names) {
    for (const n of names) {
      const [c, r] = KEYPOS[n];
      this.down[c] |= 1 << r;
    }
  }

  releaseAll() { this.down.fill(0); }

  read() {
    const s = this.select;
    let v = 0;
    for (let c = 0; c < 8; c++) if ((s >> c) & 1) v |= this.down[c];
    return v;
  }
}

// ---------------------------------------------------------------------------
// HD44780 display controller (after MAME's hd44780.cpp)
// ---------------------------------------------------------------------------
export class LCD {
  constructor() { this.reset(); }

  reset() {
    this.ddram = new Uint8Array(0x80).fill(0x20);
    this.cgram = new Uint8Array(0x40);
    this.ac = 0;
    this.cg = false;
    this.direction = 1;
    this.shiftOn = false;
    this.dispShift = 0;
    this.displayOn = false;
    this.cursorOn = false;
    this.blinkOn = false;
    this.numLine = 1;
    this.busyUntil = 0;
    this.writes = 0;
  }

  correctAc() {
    if (!this.cg) {
      const mx = this.numLine === 1 ? 0x4F : 0x67;
      if (this.ac > mx) this.ac -= mx + 1;
      else if (this.ac < 0) this.ac = mx;
      else if (this.numLine === 2 && this.ac > 0x27 && this.ac < 0x40) this.ac = 0x40 + (this.ac - 0x28);
    } else this.ac &= 0x3F;
  }

  updateAc(d) {
    if (!this.cg && this.numLine === 2 && d === -1 && this.ac === 0x40) this.ac = 0x27;
    else this.ac += d;
    this.correctAc();
  }

  shiftDisplay(d) { this.dispShift = (((this.dispShift + d) % 0x50) + 0x50) % 0x50; }

  controlWrite(v, now) {
    this.writes++;
    let busy = LCD.BUSY_SHORT;
    if (v & 0x80) {
      this.cg = false;
      this.ac = v & 0x7F;
      this.correctAc();
    } else if (v & 0x40) {
      this.cg = true;
      this.ac = v & 0x3F;
    } else if (v & 0x20) {
      this.numLine = (v & 0x08) ? 2 : 1;
      this.correctAc();
    } else if (v & 0x10) {
      const d = (v & 0x04) ? 1 : -1;
      if (v & 0x08) this.shiftDisplay(d);
      else this.updateAc(d);
    } else if (v & 0x08) {
      this.displayOn = !!(v & 4);
      this.cursorOn = !!(v & 2);
      this.blinkOn = !!(v & 1);
    } else if (v & 0x04) {
      this.direction = (v & 2) ? 1 : -1;
      this.shiftOn = !!(v & 1);
    } else if (v & 0x02) {
      this.ac = 0;
      this.cg = false;
      this.direction = 1;
      this.dispShift = 0;
      busy = LCD.BUSY_LONG;
    } else if (v & 0x01) {
      this.ac = 0;
      this.cg = false;
      this.direction = 1;
      this.dispShift = 0;
      this.ddram.fill(0x20);
      busy = LCD.BUSY_LONG;
    }
    this.busyUntil = now + busy;
  }

  controlRead(now) { return (now < this.busyUntil ? 0x80 : 0) | (this.ac & 0x7F); }

  dataWrite(v, now) {
    this.writes++;
    if (this.cg) this.cgram[this.ac] = v;
    else this.ddram[this.ac] = v;
    this.busyUntil = now + LCD.BUSY_SHORT;
    this.updateAc(this.direction);
    if (this.shiftOn) this.shiftDisplay(this.direction);
  }

  dataRead(now) {
    const v = this.cg ? this.cgram[this.ac] : this.ddram[this.ac];
    this.busyUntil = now + LCD.BUSY_SHORT;
    this.updateAc(this.direction);
    return v;
  }

  // --------------------------------------------------------------- view --
  cell(line, pos) {
    const size = Math.floor(80 / this.numLine);
    return line * 0x40 + (pos + this.dispShift) % size;
  }

  codes() {
    // the 31 character codes on the glass, left to right
    const out = [];
    if (this.numLine === 1) {
      for (let p = 0; p < 31; p++) out.push(this.ddram[this.cell(0, p)]);
    } else {
      for (let p = 0; p < 16; p++) out.push(this.ddram[this.cell(0, p)]);
      for (let p = 0; p < 15; p++) out.push(this.ddram[this.cell(1, p)]);
    }
    return out;
  }

  text() {
    if (!this.displayOn) return '';
    return this.codes().map((c) => (c >= 0x20 && c < 0x7E ? String.fromCharCode(c)
      : c === 0x7E ? '→' : c === 0x7F ? '←' : '?')).join('');
  }

  cursor() {
    // the cursor's position on the glass, or null
    if (!(this.displayOn && (this.cursorOn || this.blinkOn)) || this.cg) return null;
    for (let p = 0; p < 31; p++) {
      const [line, pos] = p < 16 ? [0, p] : [1, p - 16];
      if (this.numLine === 2 && this.cell(line, pos) === this.ac) return p;
    }
    return null;
  }

  indicatorBits() {
    const c = this.numLine === 2 ? this.ddram[0x4F] : 0x20;
    const on = new Set();
    if (this.displayOn && c < 0x10) {
      const b = (c & 7) * 8;
      for (let y = 0; y < 8; y++) {
        for (let x = 0; x < 5; x++) if ((this.cgram[b + y] >> (4 - x)) & 1) on.add(y * 10 + x);
      }
    }
    return on;
  }

  indicators() {
    const on = this.indicatorBits();
    return LCD.INDICATORS.filter(([n]) => on.has(n)).map(([, name]) => name);
  }
}
LCD.BUSY_SHORT = 74;          // 37 us at the TI-74's 270 kHz LCD clock, in 2 MHz CPU cycles
LCD.BUSY_LONG = 3040;         // 1.52 ms (clear, home)
// MAME's output numbers: y*10 + x of the pixel in the last character
LCD.INDICATORS = [[10, '<'], [11, 'SHIFT'], [12, 'CTL'], [13, 'FN'], [14, 'I/O'],
  [2, 'UCL'], [3, 'LOW'], [4, '>'], [63, 'BASIC'], [64, 'CALC'],
  [1, 'DEG'], [62, 'RAD'], [53, 'GRAD'], [54, 'STAT']];

// ---------------------------------------------------------------------------
// DockBus (Hexbus) at the wire level
// ---------------------------------------------------------------------------
// P14 (010Eh): write drives HD0-HD3; read returns the lines.  P15 (010Fh):
// write d0 = drive HSK, d1 = drive BAV (1 = pull the line low); driving HSK
// also clears the IRQ latch.  Read d0 = HSK low, d1 = BAV low, d3 = IRQ
// latch: a device pulled HSK low.  A transfer, as CPU ROM F5AEh makes it:
// BAV low, the nine header bytes and the data, each byte low nibble first,
// one HSK pulse per nibble; then the device's answer - data length (2),
// data, status - one nibble per IRQ; then BAV high.  A device that does
// not answer leaves the TI-74 waiting until timer 1 gives up (status FFh).
export class DockBus {
  constructor(answer = null) {
    this.answer = answer;     // fn(dev, cmd, lun, rec, buflen, data) -> [status, bytes] or null
    this.log = [];
    this.keepLog = false;
    this.reset();
  }

  reset() {
    this.mHsk = false;
    this.mBav = false;
    this.linesOut = 0x0F;
    this.devLines = 0x0F;
    this.irq = false;
    this.rx = [];             // nibbles from the TI-74
    this.tx = [];             // nibbles for the TI-74
    this.state = 'idle';
  }

  statusRead() { return (this.mHsk ? 1 : 0) | (this.mBav ? 2 : 0) | (this.irq ? 8 : 0); }

  dataRead() {
    if (this.state === 'answer') return this.devLines | 0xF0;
    return (this.linesOut & this.devLines) | 0xF0;
  }

  dataWrite(v) { this.linesOut = v & 0x0F; }

  statusWrite(v) {
    const hsk = !!(v & 1), bav = !!(v & 2);
    if (hsk) this.irq = false;
    if (bav && !this.mBav) {
      this.state = 'message';
      this.rx = [];
      this.tx = [];
      this.devLines = 0x0F;
    }
    if (!bav && this.mBav) {
      this.state = 'idle';
      this.irq = false;
      this.devLines = 0x0F;
    }
    if (this.state === 'message' && hsk && !this.mHsk) {
      this.rx.push(this.linesOut);
      this.checkMessage();
    } else if ((this.state === 'answer' || this.state === 'ready') && this.mHsk && !hsk) {
      this.state = 'answer';
      this.nextNibble();
    }
    this.mHsk = hsk;
    this.mBav = bav;
  }

  bytesIn() {
    const r = this.rx, out = [];
    for (let i = 0; i < r.length - 1; i += 2) out.push(r[i] | r[i + 1] << 4);
    return out;
  }

  checkMessage() {
    if (this.rx.length & 1) return;
    const b = this.bytesIn();
    if (b.length < 9) return;
    const dlen = b[7] | b[8] << 8;
    if (b.length < 9 + dlen) return;
    const dev = b[0], cmd = b[1], lun = b[2];
    const rec = b[3] | b[4] << 8;
    const buflen = b[5] | b[6] << 8;
    const data = new Uint8Array(b.slice(9, 9 + dlen));
    const res = this.answer ? this.answer(dev, cmd, lun, rec, buflen, data) : null;
    if (this.keepLog) this.log.push([dev, cmd, lun, rec, buflen, data, res]);
    this.active = true;
    if (res === null) {
      this.state = 'absent';
      return;
    }
    const [status, ans] = res;
    const out = [ans.length & 0xFF, ans.length >> 8, ...ans, status];
    this.tx = [];
    for (const ch of out) this.tx.push(ch & 15, ch >> 4);
    this.state = 'ready';     // the first nibble goes out when HSK is released
  }

  nextNibble() {
    if (this.tx.length) {
      this.devLines = this.tx.shift();
      this.irq = true;
    } else this.devLines = 0x0F;
  }
}

// ---------------------------------------------------------------------------
// The machine
// ---------------------------------------------------------------------------
export class PowerOff extends Error {}

export class TI74System {
  // cart: a cartridge ROM image (up to 32 KB at 4000h); cartRam: a
  // Uint8Array for a RAM cartridge at 4000h (8, 16 or 32 KB, kept up to
  // date by syncCartRam); slowMemory: how many times longer an instruction
  // takes from the system ROM or the cartridge while P24 asks for slow
  // memory (MAME does not model it; its author put the TI-74's usual
  // setting at about four times slower)
  constructor(cpuRom, sysRom, { cart = new Uint8Array(0), ram = null, batteryOk = true,
    cartRam = null, slowMemory = 1.0 } = {}) {
    this.sysRom = sysRom;
    this.cpuRom = cpuRom;
    const m = this.mem = new Uint8Array(0x10000).fill(0xFF);
    m.fill(0, 0, 0x80);
    if (ram) m.set(ram, 0x2000);
    else m.fill(0, 0x2000, 0x4000);
    this.cart = cart;
    this.cartRam = cartRam;
    this.loadCart();
    m.set(cpuRom, 0xF000);
    this.slowMemory = slowMemory;
    this.kbd = new Keyboard();
    this.lcd = new LCD();
    this.bus = new DockBus((...a) => this.busAnswer(...a));
    this.batteryOk = batteryOk;
    this.bp = new Map();           // PC -> [callbacks]
    this.cpu = new TMS7000(m);
    this.cpu.wrGuard = (a, v) => this.writeIo(a, v);
    this.cpu.wrGuardRead = (a) => this.readPf(a);
    this.cpu.pushGuard = (sp) => { if (sp > this.maxSp) this.maxSp = sp; };
    this.cpu.trapHandler = null;
    this.patchCpu();
    this.power = true;
    this.halted = false;
    this.maxSp = 0;
    this.powerOffs = 0;
    this.bank = -1;
    this.onIdle = () => false;     // the key feeder's hook: true if it changed something
    this.reset();
  }

  loadCart() {
    const m = this.mem;
    m.fill(0xFF, 0x4000, 0xC000);
    if (this.cartRam) m.set(this.cartRam, 0x4000);
    else m.set(this.cart.subarray(0, 0x8000), 0x4000);
  }

  insert(cart = new Uint8Array(0), cartRam = null) {
    // change the cartridge (do it with the power off)
    this.syncCartRam();
    this.cart = cart;
    this.cartRam = cartRam;
    this.loadCart();
  }

  syncCartRam() {
    if (this.cartRam) this.cartRam.set(this.mem.subarray(0x4000, 0x4000 + this.cartRam.length));
  }

  // --------------------------------------------------------- save state --
  getState() {
    this.syncCartRam();
    const st = {};
    for (const k of TI74System.STATE_KEYS) st[k] = this[k];
    st.ports = Object.assign({}, this.ports);
    st.cpu = [this.cpu.pc, this.cpu.sp, this.cpu.st, this.cpu.icount];
    st.regs = this.mem.slice(0, 0x200);
    st.ram = this.mem.slice(0x2000, 0x4000);
    st.lcd = {};
    for (const k of TI74System.LCD_KEYS) st.lcd[k] = this.lcd[k];
    st.ddram = this.lcd.ddram.slice();
    st.cgram = this.lcd.cgram.slice();
    st.kbdSelect = this.kbd.select;
    st.cartRam = this.cartRam ? this.cartRam.slice() : null;
    return st;
  }

  setState(st) {
    for (const k of TI74System.STATE_KEYS) if (k !== 'bank') this[k] = st[k];
    this.ports = Object.assign({}, st.ports);
    [this.cpu.pc, this.cpu.sp, this.cpu.st, this.cpu.icount] = st.cpu;
    this.mem.set(st.regs, 0);
    this.mem.set(st.ram, 0x2000);
    for (const k of TI74System.LCD_KEYS) this.lcd[k] = st.lcd[k];
    this.lcd.ddram.set(st.ddram);
    this.lcd.cgram.set(st.cgram);
    this.kbd.select = st.kbdSelect;
    this.kbd.releaseAll();
    if (st.cartRam && this.cartRam && st.cartRam.length === this.cartRam.length) {
      this.cartRam.set(st.cartRam);
      this.loadCart();
    }
    this.bank = -1;
    this.setBank(st.bank);
    this.bus.reset();
    this.updatePend();
  }

  // -------------------------------------------------------------- reset --
  reset() {
    const cpu = this.cpu;
    this.io0 = 0x00;
    this.int1Level = this.batteryOk;
    this.int3Level = false;
    if (this.int1Level) this.io0 |= 0x02;
    this.t1data = 0;
    this.t1ctl = 0;
    this.t1Running = false;
    this.t1Start = 0;
    this.t1Tick = 8;
    this.t1Dec = 0;
    this.capture = 0;
    this.nextEvent = Infinity;
    this.portb = 0xFF;
    this.ports = { 8: 0xFF, 9: 0, 10: 0xFF, 11: 0 };
    this.control = 0;
    this.kbd.select = 0xFF;
    this.setBank(3);
    this.setBank(0);
    this.bus.reset();
    this.lcdResetPending = false;
    this.updatePend();
    // MAME: SP = FF, then the TRAP 0 opcode runs
    cpu.st = 0;
    cpu.sp = 0xFF;
    cpu.push16(cpu.pc);
    cpu.pc = this.mem[0xFFFE] << 8 | this.mem[0xFFFF];
    cpu.icount += 17;
    this.idle = false;
  }

  setBank(b) {
    b &= 3;
    if (this.bank !== b) {
      this.bank = b;
      this.mem.set(this.sysRom.subarray(b * 0x2000, (b + 1) * 0x2000), 0xC000);
    }
  }

  // --------------------------------------------------------- interrupts --
  updatePend() {
    const io = this.io0;
    this.pend = ((io >> 1) & io & 0x15) !== 0;
  }

  irq() {
    const cpu = this.cpu;
    let io = this.io0;
    for (let line = 0; line < 3; line++) {
      const shift = line * 2;
      if (((io >> shift) & 3) === 3) {
        io &= ~(2 << shift) & 0xFF;
        if (line === 0 && this.int1Level) io |= 0x02;
        this.io0 = io;
        this.updatePend();
        cpu.icount += 19;
        cpu.push8(cpu.st);
        cpu.push16(cpu.pc);
        cpu.st = 0;
        const v = 0xFFFC - 2 * line;
        cpu.pc = this.mem[v] << 8 | this.mem[v + 1];
        return true;
      }
    }
    return false;
  }

  setInt3(level) {
    // INT3 is the TMS70C46's key interrupt.  Taken here as edge-triggered:
    // a level-triggered INT3 would hang the KEYIN sleep while a modifier
    // key is held (the handler stops the timer).
    if (level && !this.int3Level) {
      this.capture = this.timerValue();
      this.io0 |= 0x20;
      this.updatePend();
    }
    this.int3Level = level;
  }

  keyChanged() { this.setInt3(this.kbd.read() !== 0); }

  // -------------------------------------------------------------- timer --
  timerValue() {
    if (!this.t1Running) return this.t1Dec;
    const k = Math.floor((this.cpu.icount - this.t1Start) / this.t1Tick);
    return this.t1data >= 0 ? this.t1data - k % (this.t1data + 1) : 0;
  }

  timerReload() {
    if (this.t1ctl & 0x80) {
      this.t1Running = true;
      this.t1Start = this.cpu.icount;
      this.t1Tick = 8 * ((this.t1ctl & 0x1F) + 1);
      this.nextEvent = this.t1Start + (this.t1data + 1) * this.t1Tick;
    } else {
      if (this.t1Running) this.t1Dec = this.timerValue();
      this.t1Running = false;
      this.nextEvent = Infinity;
    }
  }

  events() {
    while (this.cpu.icount >= this.nextEvent) {
      this.io0 |= 0x08;
      this.t1Start = this.nextEvent;
      this.nextEvent = this.t1Start + (this.t1data + 1) * this.t1Tick;
    }
    this.updatePend();
  }

  // ----------------------------------------------------- memory and I/O --
  readPf(a) {
    // called before an instruction reads 0100h-01FFh
    const p = a - 0x100, m = this.mem;
    if (p === 0) m[a] = this.io0;
    else if (p === 2) m[a] = this.timerValue() & 0xFF;
    else if (p === 3) m[a] = this.capture;
    else if (p === 4) m[a] = this.kbd.read();
    else if (p === 6) m[a] = this.portb;
    else if (p in this.ports) m[a] = this.ports[p];
    else if (p === 12) m[a] = 0xFF;
    else if (p === 14) m[a] = this.bus.dataRead();
    else if (p === 15) m[a] = this.bus.statusRead();
    else if (p === 24) m[a] = this.control;
    else m[a] = 0x00;
  }

  readIo(a) {
    // called before an instruction reads memory at address a
    if (a >= 0x100 && a < 0x200) this.readPf(a);
    else if (a === 0x1000) this.mem[a] = this.lcd.controlRead(this.cpu.icount);
    else if (a === 0x1001) this.mem[a] = this.lcd.dataRead(this.cpu.icount);
  }

  writeIo(a, v) {
    const m = this.mem;
    if (a >= 0x2000 && a < 0x4000) m[a] = v;
    else if (this.cartRam && a >= 0x4000 && a < 0x4000 + this.cartRam.length) m[a] = v;
    else if (a >= 0x100 && a < 0x200) this.writePf(a - 0x100, v);
    else if (a === 0x1000) this.lcd.controlWrite(v, this.cpu.icount);
    else if (a === 0x1001) this.lcd.dataWrite(v, this.cpu.icount);
    // registers 80h-FFh, ROM and unmapped space ignore writes
  }

  writePf(p, v) {
    if (p === 0) {
      let io = this.io0;
      io = (io & (~v & 0x2A)) | (v & 0xD5);
      if (v & 0x02) io = (io & ~0x02) | (this.int1Level ? 0x02 : 0);
      this.io0 = io & 0xFF;
      this.updatePend();
    } else if (p === 2) this.t1data = v;
    else if (p === 3) {
      this.t1ctl = v & ~0x20;
      this.timerReload();
      if (!(v & 0x80)) {
        this.io0 &= ~0x08;
        this.updatePend();
      }
    } else if (p === 6) {
      this.portb = v;
      this.setBank(v & 3);
      if (!(v & 4) && this.power) {
        this.power = false;
        this.powerOffs++;
        throw new PowerOff();
      }
    } else if (p in this.ports) this.ports[p] = v;
    else if (p === 12) {
      if (!(this.control & 0x20)) {
        this.kbd.select = v;
        this.keyChanged();
      }
    } else if (p === 14) this.bus.dataWrite(v);
    else if (p === 15) this.bus.statusWrite(v);
    else if (p === 24) {
      if (~this.control & v & 0x20) {
        this.kbd.select = 0xFF;
        this.keyChanged();
      }
      this.control = v;
    }
    // P13 and others: no effect modelled
  }

  // ---------------------------------------------------------- CPU hooks --
  patchCpu() {
    const cpu = this.cpu, t = cpu.t, mem = this.mem;
    const ioAddr = (a) => (a >= 0x100 && a < 0x200) || a === 0x1000 || a === 0x1001;
    const rd = (a) => { if (ioAddr(a)) this.readIo(a); return mem[a]; };
    t[0x8A] = () => { cpu.icount += 11; const v = rd(cpu.imm16()); mem[0] = v; cpu.setCnz(v); };
    t[0xAA] = () => { cpu.icount += 13; const v = rd((cpu.imm16() + mem[1]) & 0xFFFF); mem[0] = v; cpu.setCnz(v); };
    t[0x9A] = () => { cpu.icount += 10; const v = rd(cpu.r16(cpu.imm8())); mem[0] = v; cpu.setCnz(v); };
    const cmpa = (v) => {
      const tt = (mem[0] - v) & 0xFFFF;
      cpu.setNz(tt);
      cpu.setC(~tt);
    };
    t[0x8D] = () => { cpu.icount += 12; cmpa(rd(cpu.imm16())); };
    t[0xAD] = () => { cpu.icount += 14; cmpa(rd((cpu.imm16() + mem[1]) & 0xFFFF)); };
    t[0x9D] = () => { cpu.icount += 11; cmpa(rd(cpu.r16(cpu.imm8()))); };
    // peripheral read-modify-write and test ops: refresh the port first
    for (const [base, off] of [[0x80, 0], [0x90, 0], [0xA0, 1]]) {
      for (const x of [3, 4, 5, 6, 7]) {
        const orig = t[base | x];
        t[base | x] = (op) => {
          this.readPf(0x100 + mem[(cpu.pc + off) & 0xFFFF]);
          orig(op);
        };
      }
    }
    t[0x01] = () => {                                 // IDLE
      cpu.icount += 6;
      this.idle = true;
      this.waitIrq();
      this.idle = false;
    };
  }

  waitIrq() {
    // IDLE: let time pass until an enabled interrupt is pending
    const cpu = this.cpu;
    while (!(this.pend && (cpu.st & ST_I))) {
      if (this.onIdle()) continue;
      if (this.nextEvent === Infinity) throw new Stop('IDLE with nothing to wake it');
      if (cpu.icount < this.nextEvent) cpu.icount = this.nextEvent;
      this.events();
    }
  }

  // ---------------------------------------------------------------- bus --
  busAnswer() { return null; }

  // ---------------------------------------------------------------- run --
  run(cycles = 0, until = null) {
    // run for cycles CPU cycles (0: no limit), or until until() is true
    const cpu = this.cpu, bp = this.bp;
    const limit = cycles ? cpu.icount + cycles : Infinity;
    const slow = this.slowMemory - 1.0;
    try {
      while (cpu.icount < limit) {
        if (this.pend && (cpu.st & ST_I)) this.irq();
        const pc = cpu.pc;
        const f = bp.get(pc);
        if (f) for (const g of f) g();
        if (slow && pc >= 0x4000 && pc < 0xE000 && (this.control & 0x1F) > 0x10) {
          const c0 = cpu.icount;
          cpu.step();
          cpu.icount += Math.trunc((cpu.icount - c0) * slow);
        } else cpu.step();
        if (cpu.icount >= this.nextEvent) this.events();
        if (until !== null && until()) return 'until';
      }
    } catch (e) {
      if (e instanceof PowerOff) return 'power off';
      if (e instanceof Stop) return e.message;
      throw e;
    }
    return 'cycles';
  }

  on() {
    // ON: power the machine back up (RAM is kept)
    this.power = true;
    this.cpu.pc = 0;
    this.reset();
  }

  addBp(addr, fn) {
    if (!this.bp.has(addr)) this.bp.set(addr, []);
    this.bp.get(addr).push(fn);
  }

  screen() { return this.lcd.text().trimEnd(); }
}
TI74System.STATE_KEYS = ['io0', 'int1Level', 'int3Level', 't1data', 't1ctl', 't1Running',
  't1Start', 't1Tick', 't1Dec', 'capture', 'nextEvent', 'portb', 'control', 'power', 'idle', 'bank'];
TI74System.LCD_KEYS = ['ac', 'cg', 'direction', 'shiftOn', 'dispShift', 'displayOn',
  'cursorOn', 'blinkOn', 'numLine', 'busyUntil'];

// ---------------------------------------------------------------------------
// Key feeder: types into the machine the way fingers do
// ---------------------------------------------------------------------------
// Addresses in the PD12 system ROM (bank 0) that the feeder watches.
const A_SCAN = 0xC56B;                    // keyboard scan, called by KSTAT and KEYIN
const A_SCAN_RET = [0xC531, 0xC4E5];      // where the scan returns in KEYIN and KSTAT
const A_KEYIN = 0xC4F9;                   // KEYIN entry
const A_KEYIN_RET = 0xC554;               // KEYIN's only RETS
const A_CHKBRK = 0xDEB9;
const A_CHKBRK_RET = 0xDEC8;

export class Feeder {
  // Holds each key (with its modifiers) down until a keyboard scan that
  // saw it has finished, then lets go and waits for a scan to see the
  // keyboard empty before the next key.  Keys marked pollable may go down
  // at any time; others only while KEYIN is waiting.  When KEYIN goes to
  // sleep with nothing left to type, the run stops with 'input exhausted'
  // (unless stopWhenEmpty is false, as in the emulator).
  constructor(m) {
    this.m = m;
    this.q = [];                // [keys (array) or one character, pollable, label]
    this.state = 'idle';
    this.cur = null;
    this.inKeyin = false;
    this.log = [];
    this.keepLog = false;
    this.stopWhenEmpty = true;
    this.keyinExits = 0;        // times KEYIN has returned a key
    const b0 = (f) => () => { if (m.bank === 0) f(); };
    m.addBp(A_SCAN, b0(() => this.scanEntry()));
    for (const a of A_SCAN_RET) m.addBp(a, b0(() => this.scanDone()));
    m.addBp(A_KEYIN, b0(() => { this.inKeyin = true; }));
    m.addBp(A_KEYIN_RET, b0(() => { this.inKeyin = false; this.keyinExits++; }));
    m.addBp(A_CHKBRK, b0(() => this.scanEntry()));
    m.addBp(A_CHKBRK_RET, b0(() => this.scanDone()));
    m.onIdle = () => this.idleHook();
  }

  push(keys, pollable = false, label = null, first = false) {
    const k = [typeof keys === 'string' ? keys : keys.slice(), pollable, label];
    if (first) this.q.unshift(k);
    else this.q.push(k);
  }

  allowed() { return this.q.length && (this.q[0][1] || this.inKeyin); }

  pressNext() {
    let [keys, pollable, label] = this.q[0];
    if (typeof keys === 'string') {
      const ucl = !!(this.m.mem[0x201D] & 4);
      const seq = keysForChar(keys, ucl);
      if (seq === null) {
        this.q.shift();
        if (this.keepLog) this.log.push([label, null, null]);
        return;
      }
      if (seq.length > 1) {
        this.q.unshift([seq[0], pollable, 'UCL']);
        keys = seq[0];
      } else {
        keys = seq[0];
        this.q[0] = [keys, pollable, label];
      }
    }
    this.q.shift();
    this.cur = [keys, label];
    this.m.kbd.press(keys);
    this.m.keyChanged();
    this.state = 'down';
  }

  scanEntry() {
    if (this.state === 'idle' && this.allowed()) this.pressNext();
  }

  scanDone() {
    if (this.state === 'down') {
      if (this.keepLog) this.log.push([this.cur[1], this.m.mem[92], this.m.mem[1]]);
      this.m.kbd.releaseAll();
      this.m.keyChanged();
      this.state = 'up';
    } else if (this.state === 'up') this.state = 'idle';
  }

  idleHook() {
    if (this.state === 'idle' && this.allowed()) {
      this.pressNext();
      return true;
    }
    if (this.state === 'idle' && !this.q.length && this.inKeyin && this.stopWhenEmpty) {
      throw new Stop('input exhausted');
    }
    return false;
  }
}

// ---------------------------------------------------------------------------
// Typing text: which keys make which character (from the ROM's tables;
// BASIC mode).  Letters follow UCL: without it a letter key gives lower
// case and SHIFT upper case; with it both give upper case.
// ---------------------------------------------------------------------------
export const SHIFTED = { '!': '1', '"': '2', '#': '3', '$': '4', '%': ',', '&': '5', "'": 'SPACE',
  '(': 'UP', ')': 'DOWN', ':': ';', '<': '0', '=': 'ENTER', '>': '.', '?': '+/-', '^': '6' };
export const CONTROL = { '@': '2', '[': '8', '\\': '/', ']': '9', '_': '5', '`': '3', '{': '6',
  '|': '1', '}': '7', '~': '4' };
export const PLAIN = { ' ': 'SPACE', ',': ',', '.': '.', ';': ';', '+': '+', '-': '-', '*': '*',
  '/': '/', '\n': 'ENTER', '\r': 'ENTER' };
const UCL_TOGGLE = ['SHIFT', 'CLR'];

export function keysForChar(ch, ucl) {
  // the key combinations that type ch (a UCL toggle may come first), or null
  if (ch >= 'a' && ch <= 'z') return (ucl ? [UCL_TOGGLE] : []).concat([[ch.toUpperCase()]]);
  if (ch >= 'A' && ch <= 'Z') return ucl ? [[ch]] : [['SHIFT', ch]];
  if (ch >= '0' && ch <= '9') return [[ch]];
  if (ch in PLAIN) return [[PLAIN[ch]]];
  if (ch in SHIFTED) return [['SHIFT', SHIFTED[ch]]];
  if (ch in CONTROL) return [['CTL', CONTROL[ch]]];
  return null;
}

// The OS entry points a debugger and a transcript watch
export const TRAP20 = 0xF125, TRAP21 = 0xF161, IOS = 0xF5AE;
