// vfs.js - folders and files kept in the browser, for the emulator's
// DockBus drives: the host file system that ti74periph.py uses, as far as
// it uses one.  Paths are absolute and '/'-separated; names keep their
// case.  An operation that cannot be done throws an FsError, as Python's
// os module raises OSError.

export class FsError extends Error {}

const now = () => Date.now();

export class VFS {
  constructor() {
    this.root = { dir: true, kids: new Map(), mtime: now() };
    this.onchange = null;            // fn(), after anything changes
    this.quiet = 0;
  }

  changed() {
    if (this.onchange && !this.quiet) this.onchange();
  }

  static comps(path) {
    return path.split('/').filter((c) => c !== '' && c !== '.');
  }

  static join(...parts) {
    let out = '';
    for (const p of parts) {
      if (p.startsWith('/')) out = p;
      else out = out.endsWith('/') ? out + p : out + '/' + p;
    }
    return out || '/';
  }

  static dirname(path) {
    const i = path.lastIndexOf('/');
    return i <= 0 ? '/' : path.slice(0, i);
  }

  static basename(path) {
    return path.slice(path.lastIndexOf('/') + 1);
  }

  node(path) {
    let n = this.root;
    for (const c of VFS.comps(path)) {
      if (c === '..') return null;
      if (!n.dir) return null;
      n = n.kids.get(c);
      if (!n) return null;
    }
    return n;
  }

  parentAndName(path) {
    const name = VFS.basename(path);
    const parent = this.node(VFS.dirname(path));
    if (!name || !parent || !parent.dir) throw new FsError('no such folder: ' + VFS.dirname(path));
    return [parent, name];
  }

  exists(path) { return this.node(path) !== null; }
  isdir(path) { const n = this.node(path); return !!(n && n.dir); }
  isfile(path) { const n = this.node(path); return !!(n && !n.dir); }

  listdir(path) {
    const n = this.node(path);
    if (!n || !n.dir) throw new FsError('not a folder: ' + path);
    return [...n.kids.keys()].sort();
  }

  getsize(path) {
    const n = this.node(path);
    if (!n) throw new FsError('no such file: ' + path);
    return n.dir ? 0 : n.data.length;
  }

  read(path) {
    const n = this.node(path);
    if (!n || n.dir) throw new FsError('no such file: ' + path);
    return n.data;
  }

  write(path, data) {
    const [parent, name] = this.parentAndName(path);
    const old = parent.kids.get(name);
    if (old && old.dir) throw new FsError('a folder: ' + path);
    parent.kids.set(name, { dir: false, data: new Uint8Array(data), mtime: now() });
    this.changed();
  }

  append(path, data) {
    const [parent, name] = this.parentAndName(path);
    const old = parent.kids.get(name);
    if (old && old.dir) throw new FsError('a folder: ' + path);
    const prev = old ? old.data : new Uint8Array(0);
    const d = new Uint8Array(prev.length + data.length);
    d.set(prev, 0);
    d.set(data, prev.length);
    parent.kids.set(name, { dir: false, data: d, mtime: now() });
    this.changed();
  }

  mkdir(path) {
    const [parent, name] = this.parentAndName(path);
    if (parent.kids.has(name)) throw new FsError('exists: ' + path);
    parent.kids.set(name, { dir: true, kids: new Map(), mtime: now() });
    this.changed();
  }

  makedirs(path) {
    let p = '';
    for (const c of VFS.comps(path)) {
      p += '/' + c;
      const n = this.node(p);
      if (!n) this.mkdir(p);
      else if (!n.dir) throw new FsError('a file: ' + p);
    }
  }

  rmdir(path) {
    const [parent, name] = this.parentAndName(path);
    const n = parent.kids.get(name);
    if (!n || !n.dir) throw new FsError('not a folder: ' + path);
    if (n.kids.size) throw new FsError('not empty: ' + path);
    parent.kids.delete(name);
    this.changed();
  }

  remove(path) {
    const [parent, name] = this.parentAndName(path);
    const n = parent.kids.get(name);
    if (!n || n.dir) throw new FsError('no such file: ' + path);
    parent.kids.delete(name);
    this.changed();
  }

  removeTree(path) {
    const [parent, name] = this.parentAndName(path);
    if (!parent.kids.delete(name)) throw new FsError('no such file: ' + path);
    this.changed();
  }

  rename(a, b) {
    const [pa, na] = this.parentAndName(a);
    const [pb, nb] = this.parentAndName(b);
    const n = pa.kids.get(na);
    if (!n) throw new FsError('no such file: ' + a);
    if (pb.kids.has(nb)) throw new FsError('exists: ' + b);
    pa.kids.delete(na);
    pb.kids.set(nb, n);
    this.changed();
  }

  // ------------------------------------------------------- keeping it --
  toJSON() {
    const enc = (n) => (n.dir
      ? { d: Object.fromEntries([...n.kids].map(([k, v]) => [k, enc(v)])), t: n.mtime }
      : { f: b64(n.data), t: n.mtime });
    return enc(this.root);
  }

  static fromJSON(j) {
    const v = new VFS();
    const dec = (o) => (o.d
      ? { dir: true, kids: new Map(Object.entries(o.d).map(([k, x]) => [k, dec(x)])), mtime: o.t || 0 }
      : { dir: false, data: unb64(o.f || ''), mtime: o.t || 0 });
    if (j && j.d) v.root = dec(j);
    return v;
  }
}

export function b64(bytes) {
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(s);
}

export function unb64(text) {
  const s = atob(text);
  const out = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i);
  return out;
}

// bytes <-> text, one character per byte (Python's latin1)
export function latin1(bytes) {
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return s;
}

export function bytesOf(text) {
  const out = new Uint8Array(text.length);
  for (let i = 0; i < text.length; i++) out[i] = text.charCodeAt(i) & 0xFF;
  return out;
}
