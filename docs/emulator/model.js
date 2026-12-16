// model.js - the TI-74 operating system modelled from the outside, as a
// cartridge sees it: a port of the TI74 class in tools/tms7emu.py, the
// model the Forth74 tests run under.  It needs none of TI's code.
//
// The OS is reached as the cartridge reaches it: TRAP 20 + function byte
// (an OS call), TRAP 21 + function byte (an OS jump) and CALL @0F045h (the
// PAB executor, which carries a request to a DockBus device):
//   02h line editor, one key per call, on the 80-character line at 203Eh
//   04h wait for a key -> r92         13h poll: B = 00h, r92 = key, or B = FFh
//   0Ah show 31 characters of a back-to-front buffer
//   0Bh blank the line                12h character r92 at column r83, r83+1
//   17h clear the display, r83 = 30   1Ah cursor to column r83
//   16h (TRAP 21) back to BASIC       1Dh (TRAP 21) switch off
// Guards, as in the tests: every OS call scrambles r2-r31 and r93-r127
// (except r117:r118), the registers the real OS may use; writes outside
// the cartridge's own RAM are violations.  Here they are noted and the
// program carries on, unless strict is set.
//
// Two ways to drive it.  The tests' way, kept for tests/t_webemu.py, which
// compares this model with the Python one: type() queues the keys, run()
// goes until they are used up, and transcript has a line per display
// frame.  The emulator's way: interactive = true, keys arrive as they are
// pressed, and run() comes back with 'wait' when the cartridge waits for
// one, which the page then sends with press().

import { TMS7000, Stop, Violation, hex2, hex4 } from './cpu.js';

export const OS_INBUF = 0x203E;     // the editor's line: 203Eh-208Dh, back to
export const OS_INLEN = 80;         // front (position 0 at 208Dh), as TI's ROM keeps it
export const OS_LINE = OS_INBUF + OS_INLEN - 1;
export const OS_FFLAGS = 0x2024;
export const DISP = 31;
const HOOK_OP = 0x02;               // an undefined opcode, planted at modelled entries
export const KEY_ENTER = 0x0D, KEY_BREAK = 0xE7, KEY_OFF = 0xE6;
const OS_REG_OK = new Set([76, 82, 83, 88, 89, 92, 117, 118]);
const CLOBBER = [];
for (let r = 2; r < 32; r++) CLOBBER.push(r);
for (let r = 93; r < 128; r++) if (r !== 117 && r !== 118) CLOBBER.push(r);

// Keys by name, {UP} and the like, with the code the OS gives for each
// and the keys that make it on the TI-74's keyboard.
export const KEY_TOKENS = {
  'UP': [0xE8, ['UP']], 'DOWN': [0xE9, ['DOWN']], 'LEFT': [0xFC, ['LEFT']],
  'RIGHT': [0xFE, ['RIGHT']], 'CLR': [0xFA, ['CLR']], 'RUN': [0xBF, ['RUN']],
  'DEL': [0xF6, ['SHIFT', '7']], 'INS': [0xF7, ['SHIFT', '8']],
  'HOME': [0xF8, ['CTL', 'UP']], 'ERASE': [0xF9, ['CTL', 'DOWN']],
  'FN UP': [0x96, ['FN', 'UP']], 'FN DOWN': [0x97, ['FN', 'DOWN']],
  'FN LEFT': [0x94, ['FN', 'LEFT']], 'FN RIGHT': [0x95, ['FN', 'RIGHT']],
  'FN CLR': [0xA0, ['FN', 'CLR']], '+/-': [0xC6, ['+/-']],
};
for (const c of 'ABCDEFGHIJKLMNOPQRSTUVWXYZ') {
  KEY_TOKENS['FN ' + c] = [0xA1 + c.charCodeAt(0) - 65, ['FN', c]];
  KEY_TOKENS['CTL ' + c] = [1 + c.charCodeAt(0) - 65, ['CTL', c]];
}
for (const c of '0123456789') KEY_TOKENS['FN ' + c] = [0x80 + +c, ['FN', c]];
export const KEY_NAMES = {};
for (const [name, [code]] of Object.entries(KEY_TOKENS)) KEY_NAMES[code] = name;
KEY_NAMES[0xE7] = 'BREAK';
KEY_NAMES[0xE6] = 'OFF';

export function keyMark(k) {
  // how a transcript shows the key that ended a line ('' for ENTER)
  if (k === KEY_ENTER) return '';
  return ' {' + (KEY_NAMES[k] || hex2(k) + 'h') + '}';
}

export function keyToken(text, i) {
  // a {NAME} key at text[i], as [name, length], or null
  if (text[i] !== '{') return null;
  const j = text.indexOf('}', i);
  if (j < 0 || !(text.slice(i + 1, j) in KEY_TOKENS)) return null;
  return [text.slice(i + 1, j), j + 1 - i];
}

// A small, fast generator for the scrambled registers and the RAM's first
// contents.  (The Python model uses Python's own; nothing that works may
// depend on these values, which is the point of them.)
export class Rng {
  constructor(seed) { this.s = (seed >>> 0) || 1; }
  next() {
    let t = (this.s = (this.s + 0x6D2B79F5) >>> 0);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0);
  }
  byte() { return this.next() & 0xFF; }
  choice(a) { return a[this.next() % a.length]; }
}

const asText = (c) => (c >= 32 && c < 127 ? String.fromCharCode(c) : '?');

export class Model {
  // cart: the cartridge image (up to 32 KB at 4000h); devices: an object
  // with answer(dev, cmd, lun, rec, buflen, data) -> [status, bytes] or
  // null for no device (periph.js's Bus).
  constructor(cart, devices, { seed = 1, strict = true, interactive = false } = {}) {
    this.cart = cart;
    this.mem = new Uint8Array(0x10000);
    this.mem.fill(0xFF, 0x4000, 0x10000);
    this.mem.set(cart.subarray(0, 0x8000), 0x4000);
    const rr = new Rng(seed * 7919 + 1);
    for (let r = 0x2000; r < 0x4000; r++) this.mem[r] = seed ? rr.byte() : 0;
    this.cpu = new TMS7000(this.mem);
    this.cpu.wrGuard = (a, v) => this.wrSlow(a, v);
    this.cpu.pushGuard = (sp) => this.violation('machine stack reached r' + sp);
    this.cpu.trapHandler = (cpu, n) => this.trap(cpu, n);
    this.mem[0xF045] = HOOK_OP;
    this.cpu.hooks.set(0xF045, (cpu) => this.pabExec(cpu));
    this.rng = new Rng(seed);
    this.strict = strict;
    this.interactive = interactive;
    this.record = !interactive;            // keep a transcript, as the tests do
    this.violations = [];
    this.keys = [];                        // [code, pollable]
    this.transcript = [];
    this.disp = new Array(DISP).fill(' ');
    this.codes = new Array(DISP).fill(32);  // the same, as the codes written
    this.dirty = false;
    this.cgram = new Uint8Array(64);       // the display's own characters
    this.lcdCg = false;
    this.lcdAc = 0;
    this.editing = false;                  // the OS editor owns the display
    this.blanked = false;                  // its line was blanked (0Bh) since the last ENTER
    this.maxSpOs = 0;
    this.maxSp = 0;
    this.osCalls = 0;
    this.stopped = null;
    this.devices = devices;
    this.pabLog = [];
    this.snap = null;
    this.editorFlagOk = true;
    this.power = true;
    this.waiting = false;                  // interactive: the cartridge waits for a key
    this.taken = 0;                        // keys the editor and KEYIN have taken
    this.ioUntil = 0;                      // cycle count until which I/O shows
  }

  // ------------------------------------------------------------- guards --
  violation(msg) {
    msg = msg + ' (PC=' + hex4(this.cpu.pc) + ' SP=' + hex2(this.cpu.sp) + ')';
    if (this.violations.length < 200) this.violations.push(msg);
    if (this.strict) throw new Violation(msg);
  }

  lcdWrite(a, v) {
    // the HD44780 at 1000h (commands) and 1001h (data), as far as a program
    // that defines characters or writes the display needs
    if (a === 0x1000) {
      if (v & 0x80) { this.lcdCg = false; this.lcdAc = v & 0x7F; }
      else if (v & 0x40) { this.lcdCg = true; this.lcdAc = v & 0x3F; }
      return;
    }
    if (this.lcdCg) {
      this.cgram[this.lcdAc] = v;
      this.lcdAc = (this.lcdAc + 1) & 0x3F;
      return;
    }
    const col = this.lcdAc < 0x10 ? this.lcdAc : this.lcdAc - 0x40 + 16;
    if (col >= 0 && col < DISP) {
      this.disp[col] = asText(v);
      this.codes[col] = v;
      this.dirty = true;
    }
    this.lcdAc = (this.lcdAc + 1) & 0x7F;
  }

  wrSlow(a, v) {
    if (a === 0x1000 || a === 0x1001) {
      this.lcdWrite(a, v);
      return;
    }
    if (a < 0x100) this.violation('write to unmapped register ' + hex2(a));
    else if (a < 0x200) this.violation('write to peripheral P' + (a - 0x100));
    else if (a >= 0x2000 && a < 0x2200) {
      if ((a >= OS_INBUF && a < OS_INBUF + OS_INLEN) || a === OS_FFLAGS) this.mem[a] = v;
      else {
        this.violation('write to OS RAM ' + hex4(a));
        if (this.interactive) this.mem[a] = v;     // it is RAM, after all
      }
    } else this.violation('write to ' + hex4(a));
  }

  snapshot() {
    return [this.mem.slice(75, 128), this.mem.slice(0x2000, 0x2200)];
  }

  checkSnapshot() {
    if (this.snap === null || (this.interactive && !this.strict)) return;
    const [regs, ram] = this.snapshot();
    const [r0, ram0] = this.snap;
    for (let i = 0; i < 53; i++) {
      const r = 75 + i;
      if (regs[i] !== r0[i] && !OS_REG_OK.has(r)) this.violation('cartridge changed OS register r' + r);
    }
    for (let i = 0; i < 0x200; i++) {
      const a = 0x2000 + i;
      if (ram[i] !== ram0[i] && !((a >= OS_INBUF && a < OS_INBUF + OS_INLEN) || a === OS_FFLAGS))
        this.violation('cartridge changed OS RAM ' + hex4(a));
    }
  }

  osEnter() {
    this.osCalls++;
    const sp = this.cpu.sp;
    if (sp > this.maxSpOs) this.maxSpOs = sp;
    this.checkSnapshot();
  }

  osLeave() {
    for (const r of CLOBBER) this.mem[r] = this.rng.byte();
    if (!(this.interactive && !this.strict)) this.snap = this.snapshot();
  }

  // ------------------------------------------------------------ display --
  flushFrame(mark = '') {
    if (this.dirty) {
      if (this.record) this.transcript.push(this.disp.join('').trimEnd() + mark);
      this.dirty = false;
    }
  }

  output() {
    // displayed text: one entry per display frame
    return this.transcript.filter((l) => !l.startsWith('> '));
  }

  // --------------------------------------------------------------- keys --
  type(text) {
    // Queue keystrokes.  Lines end with ENTER.  {BREAK} queues a BREAK that
    // a poll can see, {OFF} the OFF key, {KEY:c} a pollable key.
    let i = 0;
    while (i < text.length) {
      if (text.startsWith('{BREAK}', i)) { this.keys.push([KEY_BREAK, true]); i += 7; continue; }
      if (text.startsWith('{OFF}', i)) { this.keys.push([KEY_OFF, true]); i += 5; continue; }
      if (text.startsWith('{KEY:', i)) { this.keys.push([text.charCodeAt(i + 5), true]); i += 7; continue; }
      if (text.startsWith('{ENTER}', i)) { this.keys.push([KEY_ENTER, false]); i += 7; continue; }
      const tok = keyToken(text, i);
      if (tok) { this.keys.push([KEY_TOKENS[tok[0]][0], false]); i += tok[1]; continue; }
      const ch = text[i];
      this.keys.push([ch === '\n' ? KEY_ENTER : text.charCodeAt(i), false]);
      i++;
    }
  }

  press(code, pollable = true, first = false) {
    // a key pressed on the emulator; pollable: a poll (13h) may take it, as
    // on a TI-74, rather than only the editor and KEYIN; first: before the
    // keys already waiting (BREAK and OFF)
    if (first) this.keys.unshift([code, pollable]);
    else this.keys.push([code, pollable]);
  }

  nextKey() {
    if (!this.keys.length) throw new Stop('input exhausted');
    return this.keys.shift()[0];
  }

  // ----------------------------------------------------------- OS calls --
  trap(cpu, n) {
    if (n !== 20 && n !== 21) {
      this.violation('unexpected TRAP ' + n);
      return true;
    }
    const fn = this.mem[cpu.pc];
    if (this.interactive && n === 20 && (fn === 0x02 || fn === 0x04) && !this.keys.length) {
      cpu.pc = (cpu.pc - 1) & 0xFFFF;       // back to the TRAP, to take it again
      this.waiting = true;
      throw new Stop('wait');
    }
    this.waiting = false;
    cpu.pc = (cpu.pc + 1) & 0xFFFF;
    cpu.icount += 40;
    this.osEnter();
    const m = this.mem;
    if (n === 21) {
      if (fn === 0x16) { this.flushFrame(); throw new Stop('BYE'); }
      if (fn === 0x1D) { this.flushFrame(); throw new Stop('OFF'); }
      this.violation('unmodelled OS jump ' + hex2(fn));
      return true;
    }
    if (fn === 0x02) {                              // line editor, one key
      if (!this.blanked) this.violation('editor called without blanking the buffer first');
      this.editing = true;
      if ((m[76] & 0x88) !== 0x08) this.editorFlagOk = false;
      const k = this.nextKey();
      this.taken++;
      this.lineKey(k);
      m[92] = k;
    } else if (fn === 0x04) {                       // wait for a key
      this.flushFrame(' [key]');
      m[92] = this.nextKey();
      this.taken++;
    } else if (fn === 0x13) {                       // poll: B = 0 and the key in
      if (this.keys.length && this.keys[0][1]) {    // r92 for a key just pressed;
        m[92] = this.keys.shift()[0];               // otherwise B <> 0 and r92
        m[1] = 0x00;                                // means nothing
      } else {
        m[1] = 0xFF;
        m[92] = this.rng.choice([KEY_BREAK, KEY_OFF, KEY_ENTER, 0x41, this.rng.byte()]);
      }
    } else if (fn === 0x0B) {                       // blank the input buffer
      m.fill(0x20, OS_INBUF, OS_INBUF + OS_INLEN);
      this.editing = this.blanked = true;
    } else if (fn === 0x12) {                       // put a character at the cursor
      const c = m[83];
      if (!this.editing) {
        if (c < DISP) {
          this.disp[c] = asText(m[92]);
          this.codes[c] = m[92];
          this.dirty = true;
        } else this.violation('display write past column 31');
      }
      if (c < DISP - 1) m[83] = c + 1;              // the ROM stops at column 30
    } else if (fn === 0x17) {                       // clear the display: the ROM does
      this.flushFrame();                            // it with 31 calls of 12h, so r83
      this.disp.fill(' ');                          // ends at 30 (cursor at 0)
      this.codes.fill(32);
      m[83] = DISP - 1;
      m[92] = 0x20;
    } else if (fn === 0x1A || fn === 0x18 || fn === 0x19) {
      // the cursor: set, on, off
    } else if (fn === 0x0A) {                       // 31 characters of a back-to-front
      let a = m[88] << 8 | m[89];                   // buffer from r88:r89
      if (!this.editing) {
        this.flushFrame();
        for (let i = 0; i < DISP; i++) {
          const c = m[(a - i) & 0xFFFF];
          this.disp[i] = asText(c);
          this.codes[i] = c;
        }
        this.dirty = true;
      }
      a -= DISP;
      m[88] = (a >> 8) & 0xFF;
      m[89] = a & 0xFF;
    } else if (fn === 0x0F) {
      // BASIC's memory as after NEW ALL: 2000h-21FFh, the top 10 bytes of RAM
    } else {
      this.violation('unmodelled OS function ' + hex2(fn));
    }
    this.osLeave();
    return true;
  }

  lineKey(k) {
    // One key for the line editor (02h).  The ROM's editor keeps the line
    // back to front, position r82 + r83 under the cursor, and returns only
    // for a key it does not handle itself; here it returns after every key,
    // as the kernel and the libraries loop until one of those comes.
    const m = this.mem;
    const pos = () => Math.min(m[82] + m[83], OS_INLEN - 1);
    if (k >= 0x20 && k < 0x7F) {
      const p = pos();
      if (m[76] & 1) {                              // INS: open a gap first
        for (let q = OS_INLEN - 1; q > p; q--) m[OS_LINE - q] = m[OS_LINE - q + 1];
      }
      m[OS_LINE - p] = k;
      if (p < OS_INLEN - 1) {
        m[83] += 1;
        if (m[83] > DISP - 1) {
          m[82] += m[83] - (DISP - 1);
          m[83] = DISP - 1;
        }
      }
      return;
    }
    m[76] &= 0xFE;                                  // other keys end insert mode
    if (k === 0xF7) m[76] |= 1;
    else if (k === 0xF6) {                          // DEL
      const p = pos();
      for (let q = p; q < OS_INLEN - 1; q++) m[OS_LINE - q] = m[OS_LINE - q - 1];
      m[OS_LINE - (OS_INLEN - 1)] = 0x20;
    } else if (k === 0xFA) {                        // CLR
      m.fill(0x20, OS_INBUF, OS_INBUF + OS_INLEN);
      m[82] = m[83] = 0;
    } else if (k === 0xF8) {                        // CTL UP: to the start
      m[82] = m[83] = 0;
    } else if (k === 0xF9) {                        // CTL DOWN: erase to the end
      for (let q = pos(); q < OS_INLEN; q++) m[OS_LINE - q] = 0x20;
    } else if (k === 0xFC) {
      if (m[83]) m[83] -= 1;
      else if (m[82]) m[82] -= 1;
    } else if (k === 0xFE) {
      if (pos() < OS_INLEN - 1) {
        m[83] += 1;
        if (m[83] > DISP - 1) {
          m[82] += 1;
          m[83] = DISP - 1;
        }
      }
    } else if (k === 0xFB || k === 0xFD) {
      // nothing
    } else {                                        // a key the editor returns
      if (this.record) {
        let line = '';
        for (let i = 0; i < OS_INLEN; i++) line += String.fromCharCode(m[OS_LINE - i]);
        this.transcript.push('> ' + line.trimEnd() + keyMark(k));
      }
      this.editing = false;
      if (k === KEY_ENTER || k === KEY_BREAK || k === KEY_OFF) this.blanked = false;
      m[88] = OS_LINE >> 8;
      m[89] = OS_LINE & 0xFF;
    }
  }

  // ------------------------------------------------------------ DockBus --
  bus(dev, cmd, lun, rec, buflen, data) {
    const r = this.devices ? this.devices.answer(dev, cmd, lun, rec, buflen, data) : null;
    return r || [0xFF, new Uint8Array(0)];
  }

  pabExec(cpu) {
    this.osEnter();
    const m = this.mem;
    const PT = m[117] << 8 | m[118];
    const rd = (i) => m[(PT - i) & 0xFFFF];
    const dev = rd(0), cmd = rd(1), lun = rd(2);
    const rec = rd(4) << 8 | rd(3);
    const buflen = rd(6) << 8 | rd(5);
    const dlen = rd(8) << 8 | rd(7);
    const FT = rd(11) << 8 | rd(10);
    const data = new Uint8Array(dlen);
    for (let i = 0; i < dlen; i++) data[i] = m[(FT - i) & 0xFFFF];
    if (this.record) this.pabLog.push([dev, cmd, lun, buflen, dlen, cmd === 0 && dlen > 2 ? data[2] : null]);
    let status, ans;
    if (cmd === 0 && m[OS_FFLAGS]) {
      status = 5;                                   // the OS keeps one file's flags
      ans = new Uint8Array(0);
    } else {
      [status, ans] = this.bus(dev, cmd, lun, rec, buflen, data);
    }
    if (ans.length > buflen) {                      // more than the buffer: the OS aborts
      status = 0xFF;
      ans = new Uint8Array(0);
    }
    for (let i = 0; i < ans.length; i++) m[(FT - i) & 0xFFFF] = ans[i];
    m[(PT - 8) & 0xFFFF] = ans.length >> 8;
    m[(PT - 7) & 0xFFFF] = ans.length & 0xFF;
    if (cmd === 0 && status === 0) m[OS_FFLAGS] = (rd(12) & 0xFC) || 0x04;
    else if ((cmd === 1 || cmd === 2) && status === 0) m[OS_FFLAGS] = 0;
    m[(PT - 9) & 0xFFFF] = status;
    m[117] = ((PT - 9) >> 8) & 0xFF;
    m[118] = (PT - 9) & 0xFF;
    m[0] = status;
    cpu.setCnz(status);
    cpu.icount += 2000;
    this.ioUntil = cpu.icount + 200000;
    this.osLeave();
    cpu.pc = cpu.pull16();                          // RETS
  }

  // ---------------------------------------------------------------- run --
  enter(addr, sp = 0x03) {
    // Enter the cartridge as RUN "keyword" does on the real TI-74: SP = 03h,
    // interrupts disabled, system ROM bank 2 selected.
    const cpu = this.cpu;
    cpu.sp = sp;
    cpu.pc = addr;
    cpu.st = 0;
    this.editing = this.blanked = false;
    this.dirty = false;
    this.disp.fill(' ');
    this.codes.fill(32);
    this.snap = this.snapshot();
    this.power = true;
    this.waiting = false;
  }

  run(maxCycles = 200000000) {
    const cpu = this.cpu;
    try {
      while (cpu.icount < maxCycles) {
        cpu.step();
        if (cpu.sp > this.maxSp) this.maxSp = cpu.sp;
      }
      this.stopped = 'cycle limit';
    } catch (e) {
      if (e instanceof Stop) this.stopped = e.message;
      else if (e instanceof Violation) this.stopped = 'VIOLATION: ' + e.message;
      else throw e;
    }
    if (this.stopped !== 'wait') this.flushFrame();
    if (this.stopped === 'OFF') this.power = false;
    return this.stopped;
  }

  // --------------------------------------------------- what the page sees --
  screen() {
    // the 31 codes on the glass, the cursor and the indicators
    if (!this.power) return { power: false, codes: new Array(DISP).fill(32), cgram: this.cgram, cursor: null };
    if (this.editing) {
      const m = this.mem, codes = [];
      for (let i = 0; i < DISP; i++) {
        const p = m[82] + i;
        codes.push(p < OS_INLEN ? m[OS_LINE - p] : 0x20);
      }
      return { power: true, codes, cgram: this.cgram, cursor: Math.min(m[83], DISP - 1), blink: true };
    }
    return { power: true, codes: this.codes.slice(), cgram: this.cgram, cursor: null };
  }

  getState() {
    return {
      kind: 'model',
      cpu: [this.cpu.pc, this.cpu.sp, this.cpu.st, this.cpu.icount],
      low: this.mem.slice(0, 0x4000),
      codes: this.codes.slice(), cgram: this.cgram.slice(), lcd: [this.lcdCg, this.lcdAc],
      flags: [this.editing, this.blanked, this.power, this.waiting],
      rng: this.rng.s,
    };
  }

  setState(st) {
    [this.cpu.pc, this.cpu.sp, this.cpu.st, this.cpu.icount] = st.cpu;
    this.mem.set(st.low, 0);
    this.mem.fill(0xFF, 0xC000, 0x10000);
    this.mem[0xF045] = HOOK_OP;
    this.codes = st.codes.slice();
    this.disp = this.codes.map(asText);
    this.cgram.set(st.cgram);
    [this.lcdCg, this.lcdAc] = st.lcd;
    [this.editing, this.blanked, this.power, this.waiting] = st.flags;
    this.rng.s = st.rng >>> 0 || 1;
    this.keys = [];
    this.snap = this.snapshot();
  }
}

// The keywords of a cartridge, from its header: the OS walks the table
// backward from the address at 4004h.  Each entry, read backward from its
// last byte: 00C4h, FFFCh, a link back to the previous entry (0000h for
// the first), the address to start, the name's length, the name reversed.
export function cartKeywords(cart) {
  const at = (a) => (a >= 0x4000 && a - 0x4000 < cart.length ? cart[a - 0x4000] : 0xFF);
  const out = [];
  if (at(0x4000) !== 0xA5 || at(0x4001) !== 0x5A) return out;
  let e = at(0x4004) << 8 | at(0x4005);
  for (let guard = 0; guard < 64 && e >= 0x4008 && e < 0xC000; guard++) {
    if (at(e - 1) !== 0x00 || at(e) !== 0xC4) break;
    const link = at(e - 5) << 8 | at(e - 4);
    const addr = at(e - 7) << 8 | at(e - 6);
    const len = at(e - 8);
    if (len < 1 || len > 15) break;
    let name = '';
    for (let i = 0; i < len; i++) name += String.fromCharCode(at(e - 9 - i));
    out.unshift({ name, addr });
    if (!link) break;
    e = (e - 6 + link) & 0xFFFF;                    // dw prev-$+1, at e-5
  }
  return out;
}
