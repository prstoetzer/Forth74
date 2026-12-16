// webemu_system.mjs - CartRun from tools/ti74sys.py, over system.js: a
// TI-74 with TI's ROMs and a cartridge, typing RUN "FORTH" at the BASIC
// prompt and then keys, with a transcript of the display made as the
// tests make it.  tests/t_webemu.py runs the same sessions through the
// Python CartRun and compares, cycle for cycle.
import { TI74System, Feeder, TRAP20, TRAP21, IOS } from '../emulator/browser/system.js';
import { Stop } from '../emulator/browser/cpu.js';
import { KEY_TOKENS, keyMark, keyToken } from '../emulator/browser/model.js';
import { unb64 } from '../emulator/browser/vfs.js';

const OS_INBUF = 0x203E, OS_INLEN = 80;
const EMPTY = new Uint8Array(0);

export class CartRun {
  constructor(cpuRom, sysRom, cart, bus, keyword = 'FORTH') {
    const m = this.m = new TI74System(cpuRom, sysRom, { cart });
    this.cpu = m.cpu;
    this.mem = m.mem;
    this.pbus = bus;
    m.bus.answer = (...a) => this.busAnswer(...a);
    this.f = new Feeder(m);
    this.keyword = keyword;
    this.transcript = [];
    this.pabLog = [];
    this.maxSpOs = 0;
    this.osCalls = 0;
    this.stopped = null;
    this.dirty = false;
    this.editing = false;
    this.pending02 = null;
    this.atBasic = false;
    this.booted = false;
    this.leaving = false;
    this.cartIo = false;
    m.addBp(TRAP20, () => this.onCalpag());
    m.addBp(IOS, () => this.onIos());
    m.addBp(TRAP21, () => this.onBrpag());
  }

  onIos() { const ra = this.retAddr(); this.cartIo = ra >= 0x4000 && ra < 0xC000; }

  busAnswer(dev, cmd, lun, rec, buflen, data) {
    const r = this.pbus.answer(dev, cmd, lun, 0, buflen, data);
    const [st, ans] = r || [0xFF, EMPTY];
    if (this.cartIo) this.pabLog.push([dev, cmd, lun, buflen, data.length, cmd === 0 && data.length > 2 ? data[2] : null]);
    if (st === 0xFF && !ans.length) return null;
    return [st, ans.subarray(0, buflen)];
  }

  retAddr() {
    const sp = this.cpu.sp;
    return this.mem[(sp - 1) & 0xFF] << 8 | this.mem[sp];
  }

  onCalpag() {
    const ra = this.retAddr();
    if (!(ra >= 0x2000 && ra < 0xC000)) return;
    const fn = this.mem[ra];
    this.osCalls++;
    const sp = this.cpu.sp - 2;
    if (sp > this.maxSpOs) this.maxSpOs = sp;
    if (fn === 0x17) this.flush();
    else if (fn === 0x04) this.flush(' [key]');
    else if (fn === 0x12) { if (!this.editing) this.dirty = true; }
    else if (fn === 0x0B) this.editing = true;
    else if (fn === 0x02) {
      const back = (ra + 1) & 0xFFFF;
      this.pending02 = [back, this.cpu.sp - 2];
      if (!this.m.bp.has(back)) this.m.addBp(back, () => this.after02());
    }
  }

  after02() {
    const p = this.pending02;
    if (p === null || this.cpu.pc !== p[0] || this.cpu.sp !== p[1]) return;
    this.pending02 = null;
    const k = this.mem[92];
    const top = OS_INBUF + OS_INLEN - 1;
    let line = '';
    for (let i = 0; i < OS_INLEN; i++) line += String.fromCharCode(this.mem[top - i]);
    this.transcript.push('> ' + line.trimEnd() + keyMark(k));
    this.editing = false;
  }

  onBrpag() {
    if (this.leaving) {
      this.leaving = false;
      return;
    }
    const ra = this.retAddr();
    if (ra >= 0x4000 && ra < 0xC000 && this.mem[ra] === 0x16) {
      this.flush();
      this.leaving = true;
      throw new Stop('BYE');
    }
  }

  flush(mark = '') {
    if (this.dirty) {
      this.transcript.push(this.m.lcd.text().trimEnd() + mark);
      this.dirty = false;
    }
  }

  type(text) {
    let i = 0;
    const f = this.f;
    while (i < text.length) {
      if (text.startsWith('{BREAK}', i)) { f.push(['BREAK'], true, '{BREAK}'); i += 7; continue; }
      if (text.startsWith('{OFF}', i)) { f.push(['OFF'], true, '{OFF}'); i += 5; continue; }
      if (text.startsWith('{KEY:', i)) { f.push(text[i + 5], true, text[i + 5]); i += 7; continue; }
      if (text.startsWith('{ENTER}', i)) { f.push(['ENTER'], false, '\n'); i += 7; continue; }
      const tok = keyToken(text, i);
      if (tok) { f.push(KEY_TOKENS[tok[0]][1], false, '{' + tok[0] + '}'); i += tok[1]; continue; }
      f.push(text[i], false, text[i]);
      i++;
    }
  }

  run(cycles) { return this.m.run(cycles); }

  runUntilBasicPrompt(cycles = 40000000) {
    this.f.q = [];
    this.f.stopWhenEmpty = true;
    let r = this.run(cycles);
    if (!this.booted) {
      this.booted = true;
      if (this.m.lcd.text().includes('Initialized')) {
        this.f.push(['ENTER'], false, 'ENTER');
        r = this.run(cycles);
      }
    }
    this.atBasic = true;
    return r;
  }

  toBasic() {
    const m = this.m, cpu = this.cpu;
    m.kbd.releaseAll();
    m.keyChanged();
    this.f.state = 'idle';
    this.f.inKeyin = false;
    this.mem.set([0xEB, 0x0F, 0xEA, 0x16], 0x70);    // TRAP 20 0Fh, TRAP 21 16h
    cpu.sp = 0x1F;
    cpu.pc = 0x0070;
    cpu.st = 0;
    m.idle = false;
    m.setBank(m.portb & 3);
    this.pending02 = null;
    return this.runUntilBasicPrompt();
  }

  finish(r) {
    if (r === 'cycles') r = 'cycle limit';
    else if (r === 'power off') r = 'OFF';
    if (r === 'BYE') {
      this.atBasic = true;
      this.f.q = [];
      this.run(20000000);
    }
    this.stopped = r;
    this.flush();
    return r;
  }

  enter(keys, maxCycles = 400000000) {
    let started = false;
    if (!this.booted) this.runUntilBasicPrompt();
    else if (!this.m.power) {
      this.transcript = [];
      this.dirty = false;
      this.editing = false;
      this.m.on();
      this.runUntilBasicPrompt();
      started = this.pending02 !== null;
    } else if (!this.atBasic) this.toBasic();
    if (!started) {
      this.transcript = [];
      this.dirty = false;
      this.editing = false;
    }
    this.f.q = [];
    if (!started) this.type('RUN "' + this.keyword + '"\n');
    this.type(keys);
    this.atBasic = false;
    return this.finish(this.run(maxCycles));
  }

  powerOn(keys = '', maxCycles = 400000000) {
    if (!this.booted) this.runUntilBasicPrompt();
    const m = this.m;
    if (m.power) {
      this.f.q = [];
      this.type('{OFF}');
      this.run(maxCycles);
    }
    this.transcript = [];
    this.dirty = false;
    this.editing = false;
    this.pending02 = null;
    this.f.q = [];
    m.on();
    this.type(keys);
    this.atBasic = false;
    return this.finish(this.run(maxCycles));
  }
}

export function runSystem(job, { loadFiles, makeBus, dumpFiles }) {
  const fs = loadFiles(job.files);
  const { bus, printed } = makeBus(fs, job.devices, job.clock);
  const r = new CartRun(unb64(job.cpu_rom), unb64(job.sys_rom), unb64(job.cart), bus);
  const out = [];
  for (const [op, keys] of job.sessions) {
    const stopped = op === 'power_on' ? r.powerOn(keys, job.max_cycles) : r.enter(keys, job.max_cycles);
    out.push({ stopped, transcript: r.transcript.slice(), cycles: r.cpu.icount, pab: r.pabLog.slice() });
  }
  bus.closeAll();
  return { sessions: out, files: dumpFiles(fs), printed };
}
