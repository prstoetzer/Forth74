// webemu_run.mjs - runs the browser emulator's machine models under Node
// for tests/t_webemu.py, which gives the same jobs to the Python models
// and compares what comes back.  A job is JSON on stdin; the answer is
// JSON on stdout.
//   {op: 'cpu', n}                         random programs on the TMS7000
//   {op: 'model', cart, ram, files, devices, clock, groups, max_cycles}
//   {op: 'system', cpu_rom, sys_rom, cart, files, devices, clock, sessions}
import { readFileSync } from 'fs';
import { TMS7000, Violation } from '../emulator/browser/cpu.js';
import { Model } from '../emulator/browser/model.js';
import { VFS, b64, unb64 } from '../emulator/browser/vfs.js';
import { Bus, Storage, Clock, Printer, Serial, readRecords, writeRecords } from '../emulator/browser/periph.js';
import { dis1 } from '../emulator/browser/dis.js';
import { Emulator } from '../emulator/browser/emu.js';
import { latin1 } from '../emulator/browser/vfs.js';

const job = JSON.parse(readFileSync(0, 'utf8'));

const CRC = new Uint32Array(256);
for (let n = 0; n < 256; n++) {
  let c = n;
  for (let k = 0; k < 8; k++) c = c & 1 ? 0xEDB88320 ^ (c >>> 1) : c >>> 1;
  CRC[n] = c >>> 0;
}
const crc32 = (b) => {
  let c = 0xFFFFFFFF;
  for (let i = 0; i < b.length; i++) c = CRC[(c ^ b[i]) & 0xFF] ^ (c >>> 8);
  return (c ^ 0xFFFFFFFF) >>> 0;
};

function cpuFuzz(n) {
  // the same programs as cpu_cases() in t_webemu.py makes
  const xs = (s) => { s ^= s << 13; s >>>= 0; s ^= s >>> 17; s ^= s << 5; return s >>> 0; };
  const base = new Uint8Array(65536);
  for (let a = 0; a < 65536; a++) base[a] = ((a * 73) ^ (a >> 8) * 151 ^ (a >> 3)) & 0xFF;
  const out = [];
  for (let k = 0; k < n; k++) {
    let s = ((Math.imul(k, 2654435761) >>> 0) + 12345) >>> 0 || 1;
    const rnd = () => (s = xs(s));
    const mem = new Uint8Array(base);
    for (let a = 0; a < 0x200; a++) mem[a] = rnd() & 0xFF;
    const pc = 0x2200 + (rnd() % 0x1D00);
    for (let i = 0; i < 16; i++) mem[pc + i] = rnd() & 0xFF;
    mem[pc] = k & 0xFF;
    const cpu = new TMS7000(mem);
    cpu.wrGuard = (a, v) => { mem[a] = v; };
    cpu.pushGuard = () => {};
    cpu.pc = pc;
    cpu.sp = rnd() & 0xFF;
    cpu.st = rnd() & 0xF0;
    const steps = 1 + (rnd() & 3);
    let ill = false;
    try {
      for (let i = 0; i < steps; i++) cpu.step();
    } catch (e) {
      if (!(e instanceof Violation)) throw e;
      ill = true;
    }
    out.push([cpu.pc, cpu.sp, cpu.st, cpu.icount, crc32(mem), ill]);
  }
  return out;
}

function makeBus(fs, devices, clockAt) {
  // devices: {number: {type, folder?, mode?}}, as the emulator keeps them
  const fixed = clockAt ? () => new Date(clockAt[0], clockAt[1] - 1, clockAt[2], clockAt[3], clockAt[4], clockAt[5]) : undefined;
  const clock = new Clock(0, null, fixed);
  const bus = new Bus();
  const printed = [];
  for (const [num, d] of Object.entries(devices)) {
    const n = +num;
    if (['storage', 'backpack', 'plain'].includes(d.type)) {
      bus.attach(n, new Storage(fs, d.folder, d.type === 'storage' ? 'hextir' : d.type, clock));
    } else if (d.type === 'clock') bus.attach(n, clock);
    else if (d.type === 'printer') bus.attach(n, new Printer((t) => printed.push([n, t])));
    else if (d.type === 'serial') bus.attach(n, new Serial(d.mode || 'loopback', (t) => printed.push([n, t])));
  }
  return { bus, printed };
}

function loadFiles(files) {
  const fs = new VFS();
  for (const [folder, entries] of Object.entries(files)) {
    fs.makedirs(folder);
    for (const [name, data] of Object.entries(entries)) fs.write(folder + '/' + name, unb64(data));
  }
  return fs;
}

function dumpFiles(fs) {
  // every file under the root, path -> CRC
  const out = {};
  const walk = (path) => {
    for (const n of fs.listdir(path)) {
      const p = (path === '/' ? '' : path) + '/' + n;
      if (fs.isdir(p)) walk(p);
      else out[p] = crc32(fs.read(p));
    }
  };
  walk('/');
  return out;
}

function runModel(j) {
  const cart = unb64(j.cart);
  const ram = j.ram ? unb64(j.ram) : null;
  const results = [];
  for (const keys of j.groups) {
    const fs = loadFiles(j.files);
    const { bus, printed } = makeBus(fs, j.devices, j.clock);
    const m = new Model(cart, bus, { seed: 1, strict: true });
    if (ram) m.mem.set(ram, 0x2000);
    m.type(keys);
    m.enter(j.entry);
    const stopped = m.run(j.max_cycles);
    bus.closeAll();
    results.push({ stopped, transcript: m.transcript, files: dumpFiles(fs), printed, pab: m.pabLog,
      violations: m.violations, cycles: m.cpu.icount });
  }
  return results;
}

function periph(j) {
  // records written to a file and read back; lines from a serial port
  const fs = new VFS();
  const records = j.records.map((recs, i) => {
    const path = '/F' + i;
    writeRecords(fs, path, 128, recs.map(unb64));
    const [reclen, back] = readRecords(fs, path);
    return [b64(fs.read(path)), reclen, back.map(b64)];
  });
  const serial = j.serial.map(([feeds, reads]) => {
    const s = new Serial('terminal');
    return reads.map((n, k) => {
      if (k < feeds.length) s.feed(latin1(unb64(feeds[k])));
      return b64(s.receive(n));
    });
  });
  return { records, serial };
}

function emulator(j) {
  // emu.js as the page drives it, flat out: what the display shows after
  // each step, against what it should
  const fs = new VFS();
  fs.makedirs('/100');
  fs.write('/100/HELLO', new Uint8Array(readFileSync(new URL('../examples/HELLO', import.meta.url))));
  const printed = [];
  const settings = { mode: j.mode, speed: 0 };
  const e = new Emulator({ fs, forth74: unb64(j.cart), settings, on: { print: (d, t) => printed.push(t) } });
  if (j.mode === 'rom') e.setRoms(unb64(j.cpu_rom), unb64(j.sys_rom));
  e.start();
  const show = (x = e) => String.fromCharCode(...x.screen().codes).trimEnd();
  const run = (n, x = e) => { for (let i = 0; i < n; i++) x.advance(16, 40); };
  const got = {}, want = {};
  const see = (k, w, g) => { want[k] = w; got[k] = g; };
  run(60);
  if (j.mode === 'rom') {
    see('boot', true, show().includes('Initialized'));
    e.pressCombo(['ENTER']);
    run(40);
    e.typeText('RUN "FORTH"\n');
    run(150);
  }
  see('banner', true, /^Forth74 \S+ cold \d+ free$/.test(show()));
  e.typeText('1 2 + .\n'); run(60); see('1 2 + .', '3', show());
  e.typeText('X'); run(30); see('a key', ['X', 1], [show(), e.screen().cursor]);
  e.pressCombo(['CLR']); e.typeText('INCLUDE 100.HELLO\n'); run(200);
  see('INCLUDE 100.HELLO', true, show().includes('Liftoff!'));
  e.pressCombo(['ENTER']); run(30);
  e.typeText('S" 12" W/O OPEN-FILE DROP VALUE P\nS" hi there" P WRITE-LINE . P CLOSE-FILE .\n'); run(200);
  see('printer', ['0 0', ['hi there']], [show(), printed]);
  e.pressCombo(['SHIFT', '7']);   // DEL at the editor: nothing to delete
  e.pressCombo(['OFF']); run(60); see('OFF', false, e.m.power);
  e.powerOn(); run(150); see('ON', true, show().includes('warm'));
  const st = e.getState();
  const e2 = new Emulator({ fs, forth74: unb64(j.cart), settings: { mode: j.mode, speed: 0 } });
  if (j.mode === 'rom') e2.setRoms(e.roms[0], e.roms[1]);
  e2.start(st);
  run(30, e2);
  e2.pressCombo(['ENTER']); run(30, e2);
  e2.typeText('7 8 * .\n'); run(80, e2);
  see('state kept', '56', show(e2));
  e2.typeText('BYE\n'); run(120, e2);
  see('BYE', j.mode === 'rom' ? true : 'No BASIC here. ENTER: Forth74', j.mode === 'rom' ? !show(e2).includes('Forth74') : show(e2));
  return { want, got };
}

let out;
if (job.op === 'cpu') out = cpuFuzz(job.n);
else if (job.op === 'dis') out = job.cases.map(([pc, b]) => dis1((a) => (a - pc >= 0 && a - pc < 5 ? b[a - pc] : 0), pc));
else if (job.op === 'periph') out = periph(job);
else if (job.op === 'emulator') out = emulator(job);
else if (job.op === 'model') out = runModel(job);
else if (job.op === 'system') {
  const { runSystem } = await import('./webemu_system.mjs');
  out = runSystem(job, { loadFiles, makeBus, dumpFiles });
} else throw new Error('unknown op ' + job.op);
process.stdout.write(JSON.stringify(out));
