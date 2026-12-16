// periph.js - DockBus peripherals for the emulator: a port of
// emulator/ti74periph.py, with the browser's folders (vfs.js) in place of
// the computer's.
//
// The TI-74 sends each command as a message - device, command, logical
// unit, record number, buffer length, data - and waits for the answer:
// data and a status byte.  Each device takes (command, unit, record,
// buffer length, data) and returns [status, answer bytes].
//   00h OPEN    data: record length wanted (2 bytes, low first), the
//               attribute byte (bits 7-6: 01 input, 10 output, 11 update,
//               00 append), then the file name or options; answer: record
//               length (2), record number (2)
//   01h CLOSE   02h DELETE the open file   03h READ a record
//   04h WRITE a record   05h RESTORE   06h DELETE by name
//   07h RETURN STATUS   0Fh SET OPTIONS   10h TRANSMIT BREAK
// Storage keeps each TI-74 file as one file of the same name: plain text,
// a record a line, when every record is printable text; otherwise a small
// container ("TI74FILE", the record length, each record with a two-byte
// length) so that program images survive.  A drive answers as the HEXTIr
// does (command channel, "$" catalogue), as the BackPack drive of the
// Soigeneris adapter ('backpack'), or with neither ('plain').  Clock is
// the HEXTIr's clock (device 230): the computer's time, which a write of
// YYYY,MM,DD,HH,MM,SS moves by an offset.

import { VFS, FsError, latin1, bytesOf } from './vfs.js';

export const STATUS_OK = 0;
const E_OPTIONS = 1, E_ATTR = 2, E_NOTFOUND = 3, E_NOTOPEN = 4, E_OPEN = 5;
const E_EOF = 7, E_LONG = 8, E_CMD = 0x0D;
const E_WRITE_INPUT = 14, E_READ_OUTPUT = 15;
const MAGIC = bytesOf('TI74FILE');
const EMPTY = new Uint8Array(0);

const startsWith = (b, p) => b.length >= p.length && p.every((c, i) => b[i] === c);
const printable = (rec) => rec.every((c) => (c >= 32 && c < 127) || c === 9);
const catAll = (parts) => {
  const n = parts.reduce((s, p) => s + p.length, 0);
  const out = new Uint8Array(n);
  let o = 0;
  for (const p of parts) { out.set(p, o); o += p.length; }
  return out;
};
const cat = (...parts) => catAll(parts);
const ljust = (b, n, fill) => {
  if (b.length >= n) return b;
  const out = new Uint8Array(n).fill(fill);
  out.set(b, 0);
  return out;
};
const cut = (b, n) => b.subarray(0, Math.max(n, 0));

function splitLines(d) {
  // Python's .replace(b'\r\n', b'\n').replace(b'\r', b'\n').split(b'\n')
  const out = [];
  let start = 0;
  for (let i = 0; i < d.length; i++) {
    if (d[i] === 10 || d[i] === 13) {
      out.push(d.slice(start, i));
      if (d[i] === 13 && d[i + 1] === 10) i++;
      start = i + 1;
    }
  }
  out.push(d.slice(start));
  return out;
}

export function readRecords(fs, path) {
  // [record length, records] of a file
  const d = fs.read(path);
  if (startsWith(d, MAGIC)) {
    const reclen = d[8] | d[9] << 8;
    const recs = [];
    let i = 10;
    while (i + 2 <= d.length) {
      const n = d[i] | d[i + 1] << 8;
      recs.push(d.slice(i + 2, i + 2 + n));
      i += 2 + n;
    }
    return [reclen, recs];
  }
  const lines = splitLines(d);
  if (lines.length && lines[lines.length - 1].length === 0) lines.pop();
  return [lines.reduce((m, l) => Math.max(m, l.length), 80), lines];
}

export function writeRecords(fs, path, reclen, recs) {
  // a printable first record that would look like the container goes in one
  if (recs.every(printable) && !(recs.length && startsWith(recs[0], MAGIC))) {
    const nl = new Uint8Array([10]);
    fs.write(path, catAll(recs.flatMap((r) => [r, nl])));
  } else {
    const parts = [MAGIC, new Uint8Array([reclen & 0xFF, (reclen >> 8) & 0xFF])];
    for (const r of recs) parts.push(new Uint8Array([r.length & 0xFF, r.length >> 8]), r);
    fs.write(path, catAll(parts));
  }
}

function fatName(fs, folder, name) {
  // the entry in folder that is name whatever its case, as on a FAT card
  try {
    for (const n of fs.listdir(folder)) if (n.toUpperCase() === name.toUpperCase()) return n;
  } catch (e) {
    if (!(e instanceof FsError)) throw e;
  }
  return name;
}

export function bpNameOk(name, limit = 8) {
  // whether the Universal BackPack Drive's firmware takes a name to OPEN
  if (name.length > limit + 4) return false;
  const p = name.lastIndexOf('.');
  if (p < 0) return true;
  const ext = name.length - p;
  return ext < 5 && name.length - ext <= limit;
}

function fnmatch(name, pat) {
  // fnmatch.fnmatchcase: * ? and [...]
  let re = '';
  for (let i = 0; i < pat.length; i++) {
    const c = pat[i];
    if (c === '*') re += '.*';
    else if (c === '?') re += '.';
    else if (c === '[') {
      const j = pat.indexOf(']', i + 2);
      if (j < 0) re += '\\[';
      else {
        let body = pat.slice(i + 1, j);
        if (body[0] === '!') body = '^' + body.slice(1);
        re += '[' + body.replace(/\\/g, '\\\\') + ']';
        i = j;
      }
    } else re += c.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&');
  }
  return new RegExp('^' + re + '$', 's').test(name);
}

export function clockFields(text, dayFirst = false) {
  // YYYY,MM,DD,HH,MM,SS (day first on the BackPack) as a Date, or null
  const parts = text.split(',');
  if (parts.length !== 6 || !parts.every((p) => /^\s*\d+\s*$/.test(p))) return null;
  const v = parts.map((p) => parseInt(p, 10));
  if (dayFirst) [v[0], v[2]] = [v[2], v[0]];
  let [y, mo, d, h, mi, sec] = v;
  if (y < 100) y += 2000;
  else if (y < 2000) return null;
  if (!(mo >= 1 && mo <= 12 && d >= 1 && d <= 31 && h < 24 && mi < 60 && sec < 60)) return null;
  const t = new Date(y, mo - 1, 1, h, mi, sec);
  t.setDate(d);                         // one past the month's end runs into the next
  return t;
}

const two = (n) => String(n).padStart(2, '0');

export class Clock {
  // a real-time clock: the computer's time plus an offset in seconds
  constructor(offset = 0, onSet = null, host = () => new Date()) {
    this.kind = 'clock';
    this.offset = offset;
    this.onSet = onSet;
    this.host = host;
    this.units = new Map();
  }

  describe() { return 'clock (your time ' + (this.offset >= 0 ? '+' : '') + Math.round(this.offset) + ' s)'; }

  now() { return new Date(this.host().getTime() + this.offset * 1000); }

  text(dayFirst = false) {
    const t = this.now();
    if (dayFirst) {
      return bytesOf([t.getDate(), t.getMonth() + 1, t.getFullYear(), t.getHours(), t.getMinutes(),
        t.getSeconds()].join(','));
    }
    return bytesOf(String(t.getFullYear()).padStart(4, '0') + ',' + two(t.getMonth() + 1) + ',' +
      two(t.getDate()) + ',' + two(t.getHours()) + ',' + two(t.getMinutes()) + ',' + two(t.getSeconds()));
  }

  set(text, dayFirst = false) {
    const t = clockFields(latin1(text), dayFirst);
    if (t === null) return 34;
    this.offset = (t.getTime() - this.host().getTime()) / 1000;
    if (this.onSet) this.onSet(this.offset);
    return STATUS_OK;
  }

  command(cmd, lun, rec, buflen, data) {
    const f = this.units.get(lun);
    if (cmd === 0) {
      if (data.length < 3) return [E_OPTIONS, EMPTY];
      if (f !== undefined) return [E_OPEN, EMPTY];
      const mode = data[2] & 0xC0;
      if (!mode) return [E_ATTR, EMPTY];             // no appending to a clock
      this.units.set(lun, mode);
      return [STATUS_OK, cut(new Uint8Array([128, 0, 0, 0]), buflen)];
    }
    if (cmd === 0xFF) {
      this.units = new Map();
      return null;
    }
    if (f === undefined) return [E_NOTOPEN, EMPTY];
    if (cmd === 1) { this.units.delete(lun); return [STATUS_OK, EMPTY]; }
    if (cmd === 3) return (f & 0x40) ? [STATUS_OK, cut(this.text(), buflen)] : [E_ATTR, EMPTY];
    if (cmd === 4) return [(f & 0x80) ? this.set(data) : 20, EMPTY];    // 20: not for output
    if (cmd === 7) return [STATUS_OK, new Uint8Array([0x10 | 2 << 2 | { 0x40: 1, 0x80: 2, 0xC0: 3 }[f]])];
    return [E_CMD, EMPTY];
  }
}

export class Storage {
  // mass storage in a folder of the browser's file store
  constructor(fs, folder, dialect = 'hextir', clock = null) {
    this.kind = 'storage';
    this.fs = fs;
    this.folder = folder;
    this.dialect = dialect;
    this.clock = clock || new Clock();
    this.cwd = [];
    fs.makedirs(folder);
    this.units = new Map();
  }

  describe() {
    return 'files in ' + this.folder + (this.dialect === 'hextir' ? '' : ' (' + this.dialect + ')');
  }

  comps(name) {
    // a path as directory names from the root, or null
    name = name.trim();
    if (!name || name.includes('\\')) return null;
    const comps = name.startsWith('/') ? [] : this.cwd.slice();
    for (const part of name.split('/')) {
      if (part === '' || part === '.') continue;
      if (part === '..') {
        if (!comps.length) return null;               // the root has no parent
        comps.pop();
        continue;
      }
      if (part.startsWith('.')) return null;
      comps.push(part);
    }
    return comps;
  }

  host(comps) {
    // names match whatever their case, as on FAT; a new name keeps its case
    if (!comps || !comps.length) return null;
    let path = this.folder;
    for (const c of comps) path = VFS.join(path, fatName(this.fs, path, c));
    return path;
  }

  path(name) { return this.host(this.comps(name) || []); }

  listing(comps) {
    const d = comps.length ? this.host(comps) : this.folder;
    if (!this.fs.isdir(d)) return null;
    const out = [];
    for (const n of this.fs.listdir(d)) {
      const p = VFS.join(d, n);
      if (!n.startsWith('.')) {
        const isdir = this.fs.isdir(p);
        out.push([n, isdir ? 0 : this.fs.getsize(p), isdir]);
      }
    }
    return out;
  }

  static size5(n) {
    if (n <= 99999) return String(n).padStart(5);
    if (String(Math.floor(n / 1024)).length + 2 <= 5)
      return (Math.floor(n / 1024) + '.' + Math.floor((n % 1024) * 10 / 1024)).padStart(5);
    return '?????';
  }

  catalog(spec) {
    spec = spec.trim() || '*';
    let d = '', pat = spec;
    if (spec.includes('/')) {
      const i = spec.lastIndexOf('/');
      d = spec.slice(0, i);
      pat = spec.slice(i + 1);
    }
    const comps = (d || spec.includes('/')) ? this.comps(d || '/') : this.cwd.slice();
    const listing = comps === null ? null : this.listing(comps);
    if (listing === null) return E_NOTFOUND;
    return listing.filter(([n]) => fnmatch(n, pat || '*'))
      .map(([n, sz, isdir]) => bytesOf('"' + Storage.size5(sz) + '",' + n + ',' + (isdir ? 'D' : 'F')));
  }

  run(f, text) {
    // commands written to the command channel: a status
    if (this.dialect === 'backpack') return this.bpLine(f, text);
    for (let c of text.split(',')) {
      c = c.trim();
      if (!c) continue;
      const sp = c.indexOf(' ');
      const word = (sp < 0 ? c : c.slice(0, sp)).toLowerCase();
      const arg = sp < 0 ? '' : c.slice(sp + 1).trim();
      const st = this.hx(word, arg, c);
      if (st) return st;
    }
    return STATUS_OK;
  }

  hx(word, arg, c) {
    const fail = 6;                                   // HEXTIr: a file system error
    const fs = this.fs;
    if (word === 'cd' || word === 'chdir') {
      const comps = arg ? this.comps(arg) : this.cwd.slice();
      if (comps === null || (comps.length && !fs.isdir(this.host(comps)))) return fail;
      this.cwd = comps;
      return STATUS_OK;
    }
    if (['md', 'mkdir', 'del', 'delete', 'rmdir'].includes(word)) {
      const h = this.path(arg);
      try {
        if (!h) throw new FsError('no name');
        if (word === 'md' || word === 'mkdir') fs.mkdir(h);
        else if (fs.isdir(h)) fs.rmdir(h);
        else fs.remove(h);
      } catch (e) {
        if (e instanceof FsError) return fail;
        throw e;
      }
      return STATUS_OK;
    }
    if (['rn', 'rename', 'mv', 'move'].includes(word)) {
      if (!arg.includes('=')) return E_OPTIONS;
      const i = arg.indexOf('=');
      const a = this.path(arg.slice(0, i)), b = this.path(arg.slice(i + 1));
      if (!a || !b || !fs.exists(a) || fs.exists(b) || !fs.isdir(VFS.dirname(b))) return fail;
      fs.rename(a, b);
      return STATUS_OK;
    }
    const low = c.toLowerCase().replace(/ /g, '');
    if (low === 'st' || low === 'store' || low.startsWith('de=') || low.startsWith('dev=')) return STATUS_OK;
    return E_OPTIONS;
  }

  bpLine(f, text) {
    // a line to the BackPack's command channel, as the Universal BackPack
    // Drive's firmware takes it (see ti74periph.py)
    const words = text.toLowerCase().split(/[ ,]+/).filter((w) => w);
    if (!words.length) return 23;
    const fs = this.fs;
    let i = 0;
    const next = (dflt) => (i < words.length ? words[i++] : dflt);
    while (i < words.length) {
      const w = words[i++];
      if (w === 'cd') {
        const comps = this.comps(next(''));
        if (comps === null || (comps.length && !fs.isdir(this.host(comps)))) return 23;
        this.cwd = comps;
      } else if (w === 'rn') {
        const a = this.path(next('')), b = this.path(next(''));
        if (!a || !b || !fs.exists(a) || fs.exists(b) || !fs.isdir(VFS.dirname(b))) return 23;
        fs.rename(a, b);
      } else if (w === 'ls') {
        const a = next(null);
        if (a !== null) {
          const comps = this.comps(a);
          if (comps === null || (comps.length && !fs.isdir(this.host(comps)))) return 23;
          this.cwd = comps;
        }
        const listing = this.listing(this.cwd.slice());
        if (listing === null) return 1;
        f.answer = listing.map(([n, sz, isdir]) => bytesOf(n + ',' + sz + ',' + (isdir ? 'D' : 'F')));
      } else if (w === 'md') {
        const h = this.path(next(''));
        if (!h || VFS.basename(h).length > 8 || fs.exists(h) || !fs.isdir(VFS.dirname(h))) return 23;
        fs.mkdir(h);
      } else if (w === 'tm') {
        f.time = true;
      } else if (w === 'tmset') {
        const v = [];
        for (let k = 0; k < 6; k++) v.push(next(null));
        if (v.includes(null)) return 16;
        this.clock.set(bytesOf(v.join(',')), true);
      } else if (w === 'rd') {
        const h = this.path(next(''));
        if (!h || !fs.isdir(h)) return 23;
        if (fs.listdir(h).length) return 11;
        fs.rmdir(h);
      } else return 13;
    }
    return STATUS_OK;
  }

  command(cmd, lun, rec, buflen, data) {
    const fs = this.fs;
    const f = this.units.get(lun);
    if (cmd === 0) {
      if (data.length < 3) return [E_OPTIONS, EMPTY];
      if (f !== undefined) return [E_OPEN, EMPTY];
      const want = data[0] | data[1] << 8;
      const attr = data[2];
      const mode = attr & 0xC0;
      let name = latin1(data.subarray(3)).trim();
      if (!name) {                                    // the command channel
        if (this.dialect === 'plain') return [E_OPTIONS, EMPTY];
        this.units.set(lun, { cmd: true, answer: [] });
        return [STATUS_OK, cut(new Uint8Array([255, 0, 0, 0]), buflen)];
      }
      if (name.startsWith('$') && this.dialect === 'hextir') {
        if (mode !== 0x40) return [20, EMPTY];
        const recs = this.catalog(name.slice(1));
        if (typeof recs === 'number') return [recs, EMPTY];
        this.units.set(lun, { path: null, mode, recs, pos: 0, reclen: 30, dirty: false });
        return [STATUS_OK, cut(new Uint8Array([30, 0, 0, 0]), buflen)];
      }
      if (this.dialect === 'backpack') {              // an 8.3 name, or status 1,
        if (!bpNameOk(name)) return [E_OPTIONS, EMPTY];   // in its own directory
        name = name.replace(/^\/+/, '');
      }
      const path = this.path(name);
      if (path === null) return [E_OPTIONS, EMPTY];
      if (fs.isdir(path) || !fs.isdir(VFS.dirname(path))) return [E_NOTFOUND, EMPTY];
      let recs = [], reclen = want || 0;
      if (mode === 0x40 || mode === 0xC0 || mode === 0x00) {
        if (fs.exists(path)) {
          let stored;
          [stored, recs] = readRecords(fs, path);
          reclen = want || stored;
          if (this.dialect === 'backpack' && lun && mode === 0x40) {
            // the BackPack reads a text file as it lies on the card, in
            // blocks of the record length asked for (128 if none), the
            // last block whole with FFh after the data
            const raw = fs.read(path);
            if (!startsWith(raw, MAGIC)) {
              reclen = want || 128;
              recs = [];
              for (let i = 0; i < raw.length; i += reclen) recs.push(ljust(raw.slice(i, i + reclen), reclen, 0xFF));
            }
          }
        } else if (mode === 0x40) return [E_NOTFOUND, EMPTY];
      }
      const bp = this.dialect === 'backpack' && lun && (mode === 0x80 || mode === 0x00);
      if (bp) {
        // the BackPack keeps a record written as it comes, padded with
        // spaces to the record length, nothing after it, an empty one not at all
        reclen = want || 128;
        if (mode === 0x80) fs.write(path, EMPTY);
      }
      if (!reclen) reclen = 80;
      this.units.set(lun, { path, mode, recs, pos: 0, reclen, dirty: mode === 0x80 && !bp, bp: !!bp });
      if (mode === 0x00) this.units.get(lun).pos = recs.length;
      return [STATUS_OK, cut(new Uint8Array([reclen & 0xFF, (reclen >> 8) & 0xFF, 0, 0]), buflen)];
    }
    if (cmd === 6) {
      const path = this.path(latin1(data));
      if (path === null || !fs.isfile(path)) return [E_NOTFOUND, EMPTY];
      fs.remove(path);
      return [STATUS_OK, EMPTY];
    }
    if (cmd === 0xFF) {
      this.units = new Map();
      return null;
    }
    if (f === undefined) return [E_NOTOPEN, EMPTY];
    if (cmd === 1) {
      if (!f.cmd) this.flush(f);
      this.units.delete(lun);
      return [STATUS_OK, EMPTY];
    }
    if (f.cmd) {                                      // the command channel
      if (cmd === 4) return [this.run(f, latin1(data)), EMPTY];
      if (cmd === 3) {
        if (f.time) return [STATUS_OK, cut(this.clock.text(true), buflen)];
        if (this.dialect !== 'backpack') return [STATUS_OK, cut(Storage.VERSION, buflen)];
        if (!f.answer.length) return [E_EOF, EMPTY];
        return [STATUS_OK, cut(f.answer.shift(), buflen)];
      }
      if (cmd === 7) return [STATUS_OK, cut(new Uint8Array([0x10 | 1 << 2 | 3]), Math.max(buflen, 1))];
      return [E_CMD, EMPTY];
    }
    if (cmd === 2) {
      if (f.path === null) return [E_CMD, EMPTY];
      this.units.delete(lun);
      if (fs.exists(f.path)) fs.remove(f.path);
      return [STATUS_OK, EMPTY];
    }
    if (cmd === 3) {
      if (f.mode === 0x80) return [E_READ_OUTPUT, EMPTY];
      if (f.pos >= f.recs.length) return [E_EOF, EMPTY];
      const r = f.recs[f.pos++];
      return [STATUS_OK, cut(r, buflen)];
    }
    if (cmd === 4) {
      if (f.mode === 0x40) return [E_WRITE_INPUT, EMPTY];
      if (data.length > f.reclen) return [E_LONG, EMPTY];
      if (f.bp) {
        if (data.length) fs.append(f.path, ljust(data, f.reclen, 0x20));
        return [STATUS_OK, EMPTY];
      }
      if (f.pos < f.recs.length) f.recs[f.pos] = data.slice();
      else f.recs.push(data.slice());
      f.pos++;
      f.dirty = true;
      return [STATUS_OK, EMPTY];
    }
    if (cmd === 5) {
      f.pos = 0;
      return [STATUS_OK, EMPTY];
    }
    if (cmd === 7) {
      const eof = f.pos >= f.recs.length ? 0x80 : 0;
      const io = { 0x40: 1, 0x80: 2, 0xC0: 3, 0x00: 2 }[f.mode];
      return [STATUS_OK, cut(new Uint8Array([eof | 0x10 | 1 << 2 | io]), Math.max(buflen, 1))];
    }
    return [E_CMD, EMPTY];
  }

  flush(f) {
    if (f.dirty && f.path) {
      writeRecords(this.fs, f.path, f.reclen, f.recs);
      f.dirty = false;
    }
  }

  closeAll() {
    for (const f of this.units.values()) if (!f.cmd) this.flush(f);
    this.units = new Map();
  }
}
Storage.VERSION = bytesOf('TI-74 emulator drive');

export class Stream {
  // printers and serial ports: OPEN with options, WRITE out, READ in
  constructor() {
    this.kind = 'stream';
    this.units = new Map();
    this.options = '';
  }

  send() {}
  receive() { return EMPTY; }

  command(cmd, lun, rec, buflen, data) {
    const f = this.units.get(lun);
    if (cmd === 0) {
      if (data.length < 3) return [E_OPTIONS, EMPTY];
      if (f !== undefined) return [E_OPEN, EMPTY];
      const want = data[0] | data[1] << 8;
      this.options = latin1(data.subarray(3));
      const reclen = want || 128;
      this.units.set(lun, { mode: data[2] & 0xC0, reclen });
      return [STATUS_OK, cut(new Uint8Array([reclen & 0xFF, reclen >> 8, 0, 0]), buflen)];
    }
    if (cmd === 0xFF) {
      this.units = new Map();
      return null;
    }
    if (f === undefined) return [E_NOTOPEN, EMPTY];
    if (cmd === 1) { this.units.delete(lun); return [STATUS_OK, EMPTY]; }
    if (cmd === 3) {
      if (f.mode === 0x80) return [E_READ_OUTPUT, EMPTY];
      return [STATUS_OK, this.receive(buflen)];
    }
    if (cmd === 4) {
      if (f.mode === 0x40) return [E_WRITE_INPUT, EMPTY];
      this.send(data.slice());
      return [STATUS_OK, EMPTY];
    }
    if (cmd === 7) return [STATUS_OK, cut(new Uint8Array([0x10 | 2 << 2 | 3]), Math.max(buflen, 1))];
    if (cmd === 0x0F || cmd === 0x10) {
      if (cmd === 0x0F) this.options = latin1(data);
      return [STATUS_OK, EMPTY];
    }
    return [E_CMD, EMPTY];
  }
}

export class Printer extends Stream {
  // each record a line of output, shown on the page
  constructor(onLine = null) {
    super();
    this.kind = 'printer';
    this.onLine = onLine;
    this.lines = [];
  }

  describe() { return 'printer'; }

  send(rec) {
    const text = latin1(rec);
    this.lines.push(text);
    if (this.lines.length > 2000) this.lines.splice(0, this.lines.length - 2000);
    if (this.onLine) this.onLine(text);
  }
}

export class Serial extends Stream {
  // A serial port.  'loopback': what is written comes back; 'terminal': a
  // terminal on the page, whose lines the TI-74 reads and to which it
  // writes.  A READ with nothing waiting answers no bytes, as an RS-232
  // interface does.  A read takes what arrived up to the first CR or LF,
  // CR LF counting once even in two parts; a longer line comes in parts.
  constructor(mode = 'loopback', onLine = null) {
    super();
    this.kind = 'serial';
    this.mode = mode;
    this.onLine = onLine;
    this.inbuf = new Uint8Array(0);
    this.loop = [];
    this.pendingLf = false;
  }

  describe() { return 'serial port: ' + this.mode; }

  feed(text) {
    // what the terminal sends: characters, with CR or LF ending lines
    this.inbuf = cat(this.inbuf, bytesOf(text));
  }

  send(rec) {
    if (this.mode === 'loopback') {
      this.loop.push(rec);
      return;
    }
    // a record goes out with CR LF after it, unless OPEN asked for none (R=N)
    if (this.onLine) this.onLine(latin1(rec), !/(^|[,.\s])R=N\b/i.test(this.options));
  }

  receive(buflen) {
    if (this.mode === 'loopback') return this.loop.length ? cut(this.loop.shift(), buflen) : EMPTY;
    if (this.pendingLf && this.inbuf.length) {
      if (this.inbuf[0] === 10) this.inbuf = this.inbuf.slice(1);
      this.pendingLf = false;
    }
    let i = -1;
    for (let j = 0; j < this.inbuf.length; j++) {
      if (this.inbuf[j] === 13 || this.inbuf[j] === 10) { i = j; break; }
    }
    if (i >= 0 && i <= buflen) {
      const line = this.inbuf.slice(0, i);
      const end = this.inbuf.slice(i);
      this.pendingLf = end.length === 1 && end[0] === 13;
      this.inbuf = (end[0] === 13 && end[1] === 10) ? end.slice(2) : end.slice(1);
      return line;
    }
    if (this.inbuf.length >= buflen) {
      const line = this.inbuf.slice(0, buflen);
      this.inbuf = this.inbuf.slice(buflen);
      return line;
    }
    return EMPTY;
  }
}

export class Bus {
  // the devices plugged into the DockBus, by device number
  constructor() {
    this.devices = new Map();
    this.log = [];
  }

  attach(number, device) { this.devices.set(number, device); }
  detach(number) { this.devices.delete(number); }

  answer(dev, cmd, lun, rec, buflen, data) {
    this.log.push([dev, cmd, lun, data.length]);
    if (this.log.length > 200) this.log.splice(0, this.log.length - 200);
    if (dev === 0 && cmd === 0xFF) {
      for (const d of this.devices.values()) d.command(0xFF, 0, 0, 0, EMPTY);
      return null;
    }
    const d = this.devices.get(dev);
    if (d === undefined) return null;                // nobody answers: the TI-74 times out
    let r;
    try {
      r = d.command(cmd, lun, rec, buflen, data);
    } catch (e) {
      if (!(e instanceof FsError)) throw e;
      r = [6, EMPTY];                               // a file system error
    }
    if (r === null) return null;
    return [r[0], cut(r[1], buflen)];
  }

  closeAll() {
    for (const d of this.devices.values()) if (d.closeAll) d.closeAll();
  }

  describe() {
    return [...this.devices].sort((a, b) => a[0] - b[0]).map(([n, d]) => [n, d.describe()]);
  }
}
