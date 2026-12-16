// emu.js - the emulator without its page: one TI-74, either on the
// emulated OS (model.js, which needs nothing of TI's) or on TI's own ROMs
// (system.js), with its DockBus devices (periph.js), run in real time.
// app.js draws it and sends it keys; tests/t_webemu.py drives it too.

import { Stop, Violation } from './cpu.js';
import { Model, cartKeywords, KEY_ENTER, KEY_BREAK, KEY_OFF, DISP } from './model.js';
import { TI74System, Feeder, KEYPOS, identifyRom, PD12, keysForChar, crc32 } from './system.js';
import { Bus, Storage, Clock, Printer, Serial } from './periph.js';
import { dis1, ROUTINES } from './dis.js';

export const CLOCK = 2000000;           // CPU cycles a second (4 MHz crystal / 2)
const MIN_HOLD = 120000;                // an on-screen key stays down at least 60 ms
const AUTO_OFF = 9 * 60 * CLOCK;        // KEYIN gives up after about nine minutes
const hex = (v, n) => v.toString(16).toUpperCase().padStart(n, '0');

// What each key gives on the emulated OS: the codes TI's OS gives, measured
// on the real ROMs (letters as without UCL; UCL makes them capitals).
export const KEYCODES = {
  "*": 42, "+": 43, "+/-": 198, ",": 44, "-": 45, ".": 46, "/": 47, "0": 48, "1": 49, "2": 50, "3": 51, "4": 52,
  "5": 53, "6": 54, "7": 55, "8": 56, "9": 57, ";": 59, "A": 97, "B": 98, "C": 99, "CLR": 250, "D": 100, "DOWN":
  233, "E": 101, "ENTER": 13, "F": 102, "G": 103, "H": 104, "I": 105, "J": 106, "K": 107, "L": 108, "LEFT": 252,
  "M": 109, "MODE": 240, "N": 110, "O": 111, "P": 112, "Q": 113, "R": 114, "RIGHT": 254, "RUN": 191, "S": 115,
  "SPACE": 32, "T": 116, "U": 117, "UP": 232, "V": 118, "W": 119, "X": 120, "Y": 121, "Z": 122, "CTL+*": 145,
  "CTL++": 147, "CTL++/-": 28, "CTL+,": 31, "CTL+-": 146, "CTL+.": 30, "CTL+/": 92, "CTL+0": 0, "CTL+1": 124,
  "CTL+2": 64, "CTL+3": 96, "CTL+4": 126, "CTL+5": 95, "CTL+6": 123, "CTL+7": 125, "CTL+8": 91, "CTL+9": 93,
  "CTL+;": 29, "CTL+A": 1, "CTL+B": 2, "CTL+C": 3, "CTL+CLR": 27, "CTL+D": 4, "CTL+DOWN": 249, "CTL+E": 5,
  "CTL+ENTER": 13, "CTL+F": 6, "CTL+G": 7, "CTL+H": 8, "CTL+I": 9, "CTL+J": 10, "CTL+K": 11, "CTL+L": 12,
  "CTL+LEFT": 251, "CTL+M": 13, "CTL+MODE": 240, "CTL+N": 14, "CTL+O": 15, "CTL+P": 16, "CTL+Q": 17, "CTL+R":
  18, "CTL+RIGHT": 253, "CTL+RUN": 245, "CTL+S": 19, "CTL+SPACE": 255, "CTL+T": 20, "CTL+U": 21, "CTL+UP": 248,
  "CTL+V": 22, "CTL+W": 23, "CTL+X": 24, "CTL+Y": 25, "CTL+Z": 26, "FN+*": 153, "FN++": 155, "FN++/-": 159,
  "FN+,": 157, "FN+-": 154, "FN+.": 156, "FN+/": 152, "FN+0": 128, "FN+1": 129, "FN+2": 130, "FN+3": 131,
  "FN+4": 132, "FN+5": 133, "FN+6": 134, "FN+7": 135, "FN+8": 136, "FN+9": 137, "FN+;": 158, "FN+A": 161,
  "FN+B": 162, "FN+C": 163, "FN+CLR": 160, "FN+D": 164, "FN+DOWN": 151, "FN+E": 165, "FN+ENTER": 13, "FN+F":
  166, "FN+G": 167, "FN+H": 168, "FN+I": 169, "FN+J": 170, "FN+K": 171, "FN+L": 172, "FN+LEFT": 148, "FN+M":
  173, "FN+MODE": 240, "FN+N": 174, "FN+O": 175, "FN+P": 176, "FN+Q": 177, "FN+R": 178, "FN+RIGHT": 149,
  "FN+RUN": 190, "FN+S": 179, "FN+SPACE": 27, "FN+T": 180, "FN+U": 181, "FN+UP": 150, "FN+V": 182, "FN+W": 183,
  "FN+X": 184, "FN+Y": 185, "FN+Z": 186, "SHIFT+*": 142, "SHIFT++": 144, "SHIFT++/-": 63, "SHIFT+,": 37,
  "SHIFT+-": 143, "SHIFT+.": 62, "SHIFT+/": 141, "SHIFT+0": 60, "SHIFT+1": 33, "SHIFT+2": 34, "SHIFT+3": 35,
  "SHIFT+4": 36, "SHIFT+5": 38, "SHIFT+6": 94, "SHIFT+7": 246, "SHIFT+8": 247, "SHIFT+9": 229, "SHIFT+;": 58,
  "SHIFT+A": 65, "SHIFT+B": 66, "SHIFT+C": 67, "SHIFT+D": 68, "SHIFT+DOWN": 41, "SHIFT+E": 69, "SHIFT+ENTER":
  61, "SHIFT+F": 70, "SHIFT+G": 71, "SHIFT+H": 72, "SHIFT+I": 73, "SHIFT+J": 74, "SHIFT+K": 75, "SHIFT+L": 76,
  "SHIFT+LEFT": 225, "SHIFT+M": 77, "SHIFT+MODE": 240, "SHIFT+N": 78, "SHIFT+O": 79, "SHIFT+P": 80, "SHIFT+Q":
  81, "SHIFT+R": 82, "SHIFT+RIGHT": 127, "SHIFT+RUN": 188, "SHIFT+S": 83, "SHIFT+SPACE": 39, "SHIFT+T": 84,
  "SHIFT+U": 85, "SHIFT+UP": 40, "SHIFT+V": 86, "SHIFT+W": 87, "SHIFT+X": 88, "SHIFT+Y": 89, "SHIFT+Z": 90,
  "BREAK": 231, "OFF": 230,
};
const MODS = ['SHIFT', 'CTL', 'FN'];

export function comboName(keys) {
  // ['7', 'SHIFT'] -> 'SHIFT+7': modifiers first, as KEYCODES has them
  const mods = MODS.filter((k) => keys.includes(k));
  const rest = keys.filter((k) => !MODS.includes(k));
  return mods.concat(rest).join('+');
}

export const DEFAULT_DEVICES = {
  100: { type: 'storage', folder: '/100' },
  12: { type: 'printer' },
  20: { type: 'serial', mode: 'terminal' },
  22: { type: 'serial', mode: 'loopback' },
  230: { type: 'clock' },
};

export class Emulator {
  // fs: a VFS for the drives; forth74: the cartridge image the site ships;
  // settings: kept by the page between visits ({mode, speed, slow, cart,
  // devices, clockOffset}); on: callbacks {print(dev, text), serial(dev,
  // text), clock(offset), change()}
  constructor({ fs, forth74, settings = {}, on = {} }) {
    this.fs = fs;
    this.forth74 = forth74;
    this.settings = Object.assign({ mode: 'model', speed: 1, slow: 1, cart: { kind: 'forth74' },
      devices: DEFAULT_DEVICES, clockOffset: 0 }, settings);
    this.on = on;
    this.roms = null;                   // [cpu, sys] when given
    this.m = null;
    this.paused = false;
    this.stopReason = '';
    this.breakpoints = new Set();
    this.debt = 0;
    this.held = new Map();              // key -> cycle count when it may go up
    this.releaseWanted = new Set();
    this.ucl = false;                   // the emulated OS's upper-case lock
    this.basic = false;                 // the emulated OS left the cartridge for BASIC
    this.waitStart = null;
    this.lastTake = -1;                 // the editor's keys so far, and when it last took one
    this.lastTakeWall = 0;
    this.printer = [];
    this.serial = new Map();
    this.bus = new Bus();
  }

  // ------------------------------------------------------------ set-up --
  get mode() { return this.settings.mode; }

  setRoms(cpu, sys) {
    // TI's two ROM images; returns their names
    const a = identifyRom(cpu), b = identifyRom(sys);
    if (!a || !b || a[0] !== 'cpu' || b[0] !== 'sys') throw new Error('those are not the two TI-74 ROMs');
    this.roms = [cpu, sys];
    this.romNames = a[1] + '; ' + b[1];
    this.romCrcs = [a[2], b[2]];
    return this.romNames;
  }

  cartImage() {
    const c = this.settings.cart || { kind: 'forth74' };
    if (c.kind === 'image' && c.data) return c.data;
    if (c.kind === 'forth74') return this.forth74;
    return new Uint8Array(0);
  }

  cartLabel() {
    const c = this.settings.cart || {};
    if (c.kind === 'forth74') return 'Forth74';
    if (c.kind === 'image') return c.name || 'a ROM image';
    if (c.kind === 'ram') return 'RAM ' + c.kb + ' KB';
    return '';
  }

  setupDevices() {
    this.bus.closeAll();
    this.bus = new Bus();
    const clock = new Clock(+this.settings.clockOffset || 0, (off) => {
      this.settings.clockOffset = off;
      if (this.on.clock) this.on.clock(off);
    });
    this.clock = clock;
    for (const [num, d] of Object.entries(this.settings.devices || {})) {
      const n = +num;
      try {
        if (d.type === 'storage' || d.type === 'backpack' || d.type === 'plain') {
          this.bus.attach(n, new Storage(this.fs, d.folder || '/' + n, d.type === 'storage' ? 'hextir' : d.type, clock));
        } else if (d.type === 'clock') this.bus.attach(n, clock);
        else if (d.type === 'printer') this.bus.attach(n, new Printer((t) => this.printed(n, t)));
        else if (d.type === 'serial') this.bus.attach(n, new Serial(d.mode || 'loopback', (t, nl) => this.serialOut(n, t, nl)));
      } catch (e) {
        // a device that cannot be set up stays away, as an unplugged one
      }
    }
  }

  printed(dev, text) {
    this.printer.push(text);
    if (this.printer.length > 2000) this.printer.splice(0, this.printer.length - 2000);
    if (this.on.print) this.on.print(dev, text);
  }

  serialOut(dev, text, newline = true) {
    if (this.on.serial) this.on.serial(dev, text, newline);
  }

  feedSerial(dev, text) {
    const d = this.bus.devices.get(+dev);
    if (d && d.kind === 'serial') d.feed(text);
  }

  start(saved = null) {
    // a TI-74 in the mode the settings give, carrying on from saved if it
    // fits, otherwise as if new
    this.setupDevices();
    this.paused = false;
    this.stopReason = '';
    this.basic = false;
    this.waitStart = null;
    this.held.clear();
    this.releaseWanted.clear();
    if (this.mode === 'rom') {
      if (!this.roms) throw new Error('TI\'s ROMs are needed');
      const c = this.settings.cart || {};
      const cartRam = c.kind === 'ram' ? (c.data && c.data.length === c.kb * 1024 ? c.data : new Uint8Array(c.kb * 1024)) : null;
      if (cartRam) c.data = cartRam;
      const m = this.m = new TI74System(this.roms[0], this.roms[1],
        { cart: this.cartImage(), cartRam, slowMemory: +this.settings.slow || 1 });
      m.bus.answer = (...a) => this.bus.answer(...a);
      this.feeder = new Feeder(m);
      this.feeder.stopWhenEmpty = false;
      this.timed = this.romCrcs[1] !== PD12;   // the feeder knows PD12's addresses only
      this.timedQ = [];
      this.installBreakpoints();
      if (saved && saved.mode === 'rom' && saved.roms && saved.roms.join() === this.romCrcs.join()
          && saved.cart === this.cartLabel()) {
        try {
          m.setState(saved.machine);
          this.feeder.inKeyin = !!saved.inKeyin;
          if (saved.cartCrc !== this.cartCrc()) {
            m.cpu.pc = 0;                   // a new build of the cartridge: memory stays,
            m.reset();                      // and the TI-74 starts again, as with the reset button
            m.power = true;
            this.feeder.inKeyin = false;
          }
        } catch (e) {
          this.m = null;
          return this.start(null);
        }
      }
    } else {
      const cart = this.cartImage();
      const kws = cartKeywords(cart);
      if (!kws.length) throw new Error('the emulated OS can only run a cartridge with a keyword, such as Forth74');
      this.entry = kws[0].addr;
      const auto = kws.find((k) => k.name.startsWith('@'));
      this.autoEntry = auto ? auto.addr : this.entry;
      const devices = { answer: (...a) => this.bus.answer(...a) };    // whichever bus is plugged in
      const m = this.m = new Model(cart, devices, { seed: 1 + (Date.now() % 65521), strict: false, interactive: true });
      if (saved && saved.mode === 'model' && saved.cart === this.cartLabel() && saved.cartCrc === this.cartCrc()) {
        try {
          m.setState(saved.machine);
          this.ucl = !!saved.ucl;
          this.basic = !!saved.basic;
        } catch (e) {
          m.enter(this.entry);
        }
      } else if (saved && saved.mode === 'model' && saved.machine) {
        m.mem.set(saved.machine.low.subarray(0x2000, 0x4000), 0x2000);   // another cartridge: RAM stays
        m.enter(this.entry);
      } else m.enter(this.entry);
    }
    this.changed();
  }

  cartCrc() {
    const c = this.settings.cart || {};
    return c.kind === 'ram' ? 0 : crc32(this.cartImage());
  }

  getState() {
    if (!this.m) return null;
    const st = { mode: this.mode, cart: this.cartLabel(), cartCrc: this.cartCrc(), machine: this.m.getState() };
    if (this.mode === 'rom') {
      st.roms = this.romCrcs;
      st.inKeyin = this.feeder.inKeyin;
    } else {
      st.ucl = this.ucl;
      st.basic = this.basic;
    }
    return st;
  }

  changed() { if (this.on.change) this.on.change(); }

  // -------------------------------------------------------------- keys --
  // Which keys a running program's poll (KEY?) may take.  On a TI-74 a key
  // pressed while Forth74 works on a line is seen by its BREAK check and
  // kept for KEY, not for the editor: typing ahead loses it.  Here a key
  // pressed within 0.4 s of the editor taking one, or behind such a key,
  // waits for the editor, as does all pasted text; a key pressed later is
  // one a program waits for, and its poll sees it.  BREAK and OFF always.
  noteTakes() {
    const m = this.m;
    const n = !m ? 0 : this.mode === 'rom' ? this.feeder.keyinExits : m.taken;
    if (n !== this.lastTake) {
      this.lastTake = n;
      this.lastTakeWall = performance.now();
    }
  }

  pollableNow() {
    this.noteTakes();
    const q = this.mode === 'rom' ? (this.timed ? [] : this.feeder.q) : this.m.keys;
    return performance.now() - this.lastTakeWall > 400 && !q.some((k) => !k[1]);
  }

  typeText(text, typed = false) {
    // characters: typed is one key of a computer's keyboard; otherwise
    // pasted text or a line from the box under the TI-74, kept for the editor
    if (!this.m) return;
    const pollable = typed && this.pollableNow();
    if (this.mode === 'rom') {
      for (const ch of text.replace(/\r\n?/g, '\n')) this.queue(ch, ch, pollable);
      return;
    }
    for (const ch of text.replace(/\r\n?/g, '\n')) {
      const c = ch === '\n' ? KEY_ENTER : ch.charCodeAt(0);
      if (c < 256) this.modelKey(c, pollable);
    }
  }

  pressCombo(keys) {
    // one TI-74 key, with any of SHIFT, CTL and FN: ['SHIFT', '7']
    if (!this.m) return;
    keys = keys.filter((k) => k in KEYPOS || k === 'ON');
    if (keys.includes('ON')) return this.powerOn();
    if (!keys.length || keys.every((k) => MODS.includes(k))) return;
    const urgent = keys.includes('BREAK') || keys.includes('OFF');
    const pollable = urgent || this.pollableNow();
    if (this.mode === 'rom') return this.queue(keys, comboName(keys), pollable, urgent);
    const name = comboName(keys);
    if (name === 'SHIFT+CLR') {
      this.ucl = !this.ucl;
      this.changed();
      return;
    }
    let code = KEYCODES[name.replace(/^(SHIFT|CTL|FN)\+(BREAK|OFF)$/, '$2')];
    if (code === undefined) return;
    if (this.ucl && code >= 97 && code <= 122) code -= 32;
    this.modelKey(code, pollable, urgent);
  }

  modelKey(code, pollable = true, first = false) {
    const m = this.m;
    if (!m.power) {
      if (code === KEY_OFF) return;
      return;                               // off: only ON does anything
    }
    if (this.basic) {                       // no BASIC here: any key runs the cartridge again
      this.basic = false;
      m.keys = [];
      m.enter(this.entry);
      this.changed();
      return;
    }
    m.press(code, pollable, first);
  }

  queue(keys, label, pollable = true, first = false) {
    // a key or a character for the TI-74's keyboard (TI's ROMs)
    if (this.timed) {
      if (first) this.timedQ.unshift([keys, label]);
      else this.timedQ.push([keys, label]);
    } else this.feeder.push(keys, pollable, label, first);
  }

  keyDown(name) {
    // an on-screen key goes down (TI's ROMs), and stays down at least 60 ms
    const m = this.m;
    if (!m || this.mode !== 'rom' || !(name in KEYPOS)) return;
    m.kbd.press([name]);
    m.keyChanged();
    this.held.set(name, m.cpu.icount + MIN_HOLD);
    this.releaseWanted.delete(name);
  }

  keyUp(name) {
    if (this.held.has(name)) this.releaseWanted.add(name);
  }

  releaseDue() {
    const m = this.m;
    for (const name of [...this.releaseWanted]) {
      if (m.cpu.icount >= (this.held.get(name) || 0)) {
        const [c, r] = KEYPOS[name];
        m.kbd.down[c] &= ~(1 << r);
        m.keyChanged();
        this.held.delete(name);
        this.releaseWanted.delete(name);
      }
    }
  }

  serviceTimed() {
    // TI's other system ROM: no scan addresses known, so each key is held
    // for 50 ms of the TI-74's time and the next waits 50 ms more
    const m = this.m, now = m.cpu.icount;
    if (this.timedKey) {
      if (now >= this.timedKey.up && !this.timedKey.released) {
        m.kbd.releaseAll();
        m.keyChanged();
        this.timedKey.released = true;
        this.timedKey.next = now + 100000;
      } else if (this.timedKey.released && now >= this.timedKey.next) this.timedKey = null;
      return;
    }
    if (!this.timedQ.length) return;
    let [keys, label] = this.timedQ.shift();
    if (typeof keys === 'string') {
      const seq = keysForChar(keys, !!(m.mem[0x201D] & 4));
      if (!seq) return;
      if (seq.length > 1) this.timedQ.unshift([keys, label]);
      keys = seq[0];
    }
    m.kbd.press(keys);
    m.keyChanged();
    this.timedKey = { up: now + 100000, released: false };
  }

  powerOn() {
    const m = this.m;
    if (!m) return;
    if (this.mode === 'rom') {
      if (!m.power) {
        this.feeder.q = [];
        this.timedQ = [];
        m.on();
      }
    } else if (!m.power) {
      m.keys = [];
      this.basic = false;
      m.enter(this.autoEntry);
    }
    this.paused = false;
    this.stopReason = '';
    this.changed();
  }

  reset() {
    // the reset button on the back: memory is kept
    const m = this.m;
    if (!m) return;
    if (this.mode === 'rom') {
      m.cpu.pc = 0;
      m.reset();
      m.power = true;
    } else {
      m.keys = [];
      this.basic = false;
      m.enter(this.entry);
    }
    this.paused = false;
    this.stopReason = '';
    this.changed();
  }

  clearMemory() {
    // as with new batteries: RAM starts empty
    if (!this.m) return;
    if (this.mode === 'rom') {
      this.m.mem.fill(0, 0x2000, 0x4000);
      this.m.cpu.pc = 0;
      this.m.reset();
      this.m.power = true;
      this.paused = false;
      this.stopReason = '';
      this.changed();
    } else this.start(null);
  }

  switchOffForChange() {
    // TI's ROMs: switch off the proper way before the cartridge changes -
    // OFF, as a person would, so that the OS keeps its RAM checksum; if
    // that is not taken, the OS's own switch-off, routine 1Dh
    const m = this.m;
    if (!m || this.mode !== 'rom' || !m.power) return;
    this.feeder.q = [];
    this.feeder.push(['OFF'], true, 'OFF');
    m.run(4000000, () => !m.power);
    if (m.power) {
      m.mem.set([0xEA, 0x1D], 0x70);
      m.cpu.sp = 0x1F;
      m.cpu.pc = 0x0070;
      m.cpu.st = 0;
      m.kbd.releaseAll();
      m.keyChanged();
      m.run(4000000, () => !m.power);
    }
    m.syncCartRam();
  }

  insertCartridge(spec) {
    // {kind: 'forth74' | 'image' (name, data) | 'ram' (kb) | 'none'}.  With
    // TI's ROMs the TI-74 is switched off first, as you would, and stays
    // off; on the emulated OS RAM stays and the new cartridge starts.
    const old = this.getState();
    if (this.mode === 'rom' && this.m) {
      this.switchOffForChange();
      const m = this.m;
      const prev = this.settings.cart || {};
      if (prev.kind === 'ram' && m.cartRam) prev.data = m.cartRam.slice();
      if (spec.kind === 'ram' && (!spec.data || spec.data.length !== spec.kb * 1024)) {
        const keep = this.ramCarts && this.ramCarts[spec.kb];
        spec.data = keep || new Uint8Array(spec.kb * 1024);
      }
      if (prev.kind === 'ram') (this.ramCarts = this.ramCarts || {})[prev.kb] = prev.data;
      this.settings.cart = spec;
      m.insert(spec.kind === 'ram' ? new Uint8Array(0) : this.cartImage(), spec.kind === 'ram' ? spec.data : null);
      m.power = false;
      m.lcd.displayOn = false;
      this.changed();
      return;
    }
    if (spec.kind === 'ram' || spec.kind === 'none') throw new Error('the emulated OS needs a cartridge with a program');
    const before = this.settings.cart;
    this.settings.cart = spec;
    try {
      this.start(old ? { mode: 'model', cart: '(another)', machine: old.machine } : null);
    } catch (e) {
      this.settings.cart = before;
      this.start(old);
      throw e;
    }
  }

  // --------------------------------------------------------------- run --
  advance(ms, wallBudget = 12) {
    // let ms of the computer's time pass at the chosen speed; speed 0 runs
    // flat out for wallBudget ms of the computer's time
    const m = this.m;
    if (!m || this.paused) {
      this.debt = 0;
      return;
    }
    // waiting for a key with nothing to type: real time, whatever the speed,
    // so that the OS's switch-off after nine minutes takes nine minutes
    const speed = this.isIdle() ? 1 : +this.settings.speed;
    const t0 = performance.now();
    let budget;
    if (!speed) budget = Infinity;
    else {
      this.debt = Math.min(this.debt + ms * CLOCK / 1000 * speed, CLOCK * 0.25 * speed);
      budget = this.debt;
    }
    let used = 0;
    while (budget - used >= 2000 || !speed) {
      if (!speed && performance.now() - t0 > wallBudget) break;
      const chunk = Math.min(budget - used, 40000 * Math.max(1, speed || 10));
      const c0 = m.cpu.icount;
      const r = this.mode === 'rom' ? this.stepRom(chunk) : this.stepModel(chunk);
      used += m.cpu.icount - c0;
      if (r === 'idle') {
        used = budget;
        break;
      }
      if (r !== 'ok') break;
    }
    if (speed) this.debt = Math.max(0, this.debt - used);
    this.noteTakes();
    this.changed();
  }

  isIdle() {
    const m = this.m;
    if (!m || !m.power) return true;
    if (this.mode === 'model') return this.basic || (m.waiting && !m.keys.length);
    const f = this.feeder;
    return f.inKeyin && !f.q.length && f.state === 'idle' && !this.held.size
      && !(this.timed && (this.timedQ.length || this.timedKey));
  }

  stepRom(chunk) {
    const m = this.m;
    if (!m.power) return 'idle';
    if (this.timed) this.serviceTimed();
    const r = m.run(Math.max(1, Math.floor(chunk)));
    this.releaseDue();
    if (r === 'cycles' || r === 'until') return 'ok';
    if (r === 'power off') {
      this.feeder.q = [];                   // keys typed at a TI-74 that is off are lost
      this.timedQ = [];
      if (this.on.save) this.on.save();
      return 'off';
    }
    if (r !== 'breakpoint') this.stopReason = r;
    this.paused = true;
    return 'stop';
  }

  stepModel(chunk) {
    const m = this.m;
    if (!m.power || this.basic) return 'idle';
    if (m.waiting && !m.keys.length) {
      // the cartridge waits for a key: time passes, as in the OS's sleep
      m.cpu.icount += chunk;
      if (this.waitStart === null) this.waitStart = m.cpu.icount;
      if (m.cpu.icount - this.waitStart > AUTO_OFF) m.press(KEY_OFF);
      return 'idle';
    }
    this.waitStart = null;
    let r;
    const limit = m.cpu.icount + chunk;
    if (this.breakpoints.size) {
      r = null;
      try {
        while (m.cpu.icount < limit) {
          m.cpu.step();
          if (this.breakpoints.has(m.cpu.pc)) {
            this.paused = true;
            this.stopReason = 'breakpoint ' + hex(m.cpu.pc, 4);
            return 'stop';
          }
        }
        r = 'cycle limit';
      } catch (e) {
        if (e instanceof Stop) r = e.message;
        else if (e instanceof Violation) r = 'VIOLATION: ' + e.message;
        else throw e;
      }
      if (r === 'OFF') m.power = false;
    } else r = m.run(limit);
    if (r === 'cycle limit') return 'ok';
    if (r === 'wait') return 'idle';
    if (r === 'OFF') {
      if (this.on.save) this.on.save();
      return 'off';
    }
    if (r === 'BYE') {
      this.basic = true;
      return 'off';
    }
    this.stopReason = r;
    this.paused = true;
    return 'stop';
  }

  installBreakpoints() {
    const m = this.m;
    if (!m || this.mode !== 'rom') return;
    for (const [a, fs] of [...m.bp]) {
      const keep = fs.filter((g) => !g.user);
      if (keep.length) m.bp.set(a, keep);
      else m.bp.delete(a);
    }
    for (const a of this.breakpoints) {
      const hit = () => {
        if (this.skipBp === a) {
          this.skipBp = null;
          return;
        }
        this.paused = true;
        this.stopReason = 'breakpoint ' + hex(a, 4);
        this.skipBp = a;
        throw new Stop('breakpoint');
      };
      hit.user = true;
      m.addBp(a, hit);
    }
  }

  toggleBreakpoint(a) {
    if (this.breakpoints.has(a)) this.breakpoints.delete(a);
    else this.breakpoints.add(a);
    this.installBreakpoints();
    this.changed();
  }

  pause() { this.paused = true; this.changed(); }

  resume() {
    this.paused = false;
    this.stopReason = '';
    this.changed();
  }

  step(n = 1) {
    const m = this.m;
    if (!m) return;
    this.paused = true;
    for (let i = 0; i < n; i++) {
      if (this.mode === 'rom') {
        if (!m.power) break;
        this.skipBp = m.cpu.pc;
        m.run(1);
      } else {
        try {
          m.cpu.step();
        } catch (e) {
          this.stopReason = e.message;
          break;
        }
      }
    }
    this.changed();
  }

  // ------------------------------------------------------------- views --
  screen() {
    // {power, codes, cgram, cursor, blink, indicators} for the page
    const m = this.m;
    if (!m) return { power: false, codes: new Array(DISP).fill(32), cgram: new Uint8Array(64), cursor: null, indicators: [] };
    if (this.mode === 'rom') {
      const lcd = m.lcd, on = m.power && lcd.displayOn;
      return { power: m.power, codes: on ? lcd.codes() : new Array(DISP).fill(32), cgram: lcd.cgram,
        cursor: on ? lcd.cursor() : null, blink: lcd.blinkOn, indicators: on ? lcd.indicators() : [] };
    }
    if (this.basic) {
      const msg = 'No BASIC here. ENTER: Forth74'.padEnd(DISP);
      return { power: true, codes: [...msg].map((c) => c.charCodeAt(0)), cgram: m.cgram, cursor: null,
        indicators: ['BASIC'] };
    }
    const s = m.screen();
    s.indicators = s.power ? ['BASIC', 'RAD'].concat(this.ucl ? ['UCL'] : [],
      m.cpu.icount < m.ioUntil ? ['I/O'] : []) : [];
    return s;
  }

  status() {
    const m = this.m;
    if (!m) return { power: false };
    return {
      power: m.power, paused: this.paused, stop: this.stopReason, basic: this.basic,
      waiting: this.mode === 'model' ? m.waiting && !m.keys.length : !!(this.feeder && this.feeder.inKeyin),
      queue: this.mode === 'rom' ? (this.timed ? this.timedQ.length : this.feeder.q.length) : m.keys.length,
      seconds: m.cpu.icount / CLOCK,
      notes: this.mode === 'model' ? m.violations.length : 0,
    };
  }

  debugView(memAt = 0x2000) {
    const m = this.m;
    if (!m) return null;
    const cpu = m.cpu, rd = (a) => m.mem[a & 0xFFFF];
    const lines = [];
    let pc = cpu.pc;
    for (let i = 0; i < 14; i++) {
      let [text, n] = dis1(rd, pc);
      const op = rd(pc);
      if (op === 0xEA || op === 0xEB || op === 0xF7) {     // TRAP 21, 20, 8: a byte follows
        const fn = rd(pc + 1);
        text += '  ; ' + hex(fn, 2) + (op !== 0xF7 && ROUTINES[fn] ? ' ' + ROUTINES[fn] : '');
        n += 1;
      }
      const bytes = [];
      for (let k = 0; k < n; k++) bytes.push(hex(rd(pc + k), 2));
      lines.push(hex(pc, 4) + '  ' + bytes.join(' ').padEnd(12) + ' ' + text);
      pc = (pc + n) & 0xFFFF;
    }
    const a0 = memAt & 0xFFF0, dump = [];
    for (let row = 0; row < 8; row++) {
      const a = (a0 + row * 16) & 0xFFFF, bs = [];
      let txt = '';
      for (let i = 0; i < 16; i++) {
        const b = rd(a + i);
        bs.push(hex(b, 2));
        txt += b >= 32 && b < 127 ? String.fromCharCode(b) : '.';
      }
      dump.push(hex(a, 4) + '  ' + bs.join(' ') + '  ' + txt);
    }
    const st = cpu.st;
    const regs = [];
    for (let i = 0; i < 128; i++) regs.push(hex(m.mem[i], 2));
    return {
      pc: hex(cpu.pc, 4), sp: hex(cpu.sp, 2), a: hex(m.mem[0], 2), b: hex(m.mem[1], 2),
      st: [['C', 0x80], ['N', 0x40], ['Z', 0x20], ['I', 0x10]].map(([f, bit]) => (st & bit ? f : '-')).join(''),
      extra: this.mode === 'rom' ? 'bank ' + m.bank + '  P24 ' + hex(m.control, 2) + '  IOCNT0 ' + hex(m.io0, 2)
        : 'emulated OS: ' + m.osCalls + ' OS calls',
      cycles: cpu.icount, seconds: (cpu.icount / CLOCK).toFixed(3), regs, dis: lines, mem: dump,
      breakpoints: [...this.breakpoints].sort((x, y) => x - y).map((x) => hex(x, 4)),
      stop: this.stopReason, paused: this.paused,
      violations: this.mode === 'model' ? m.violations.slice(-20) : [],
    };
  }
}

