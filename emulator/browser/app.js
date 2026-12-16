// app.js - the emulator's page: draws the TI-74 that emu.js runs, gives
// it your keys, and keeps its memory, files and settings in the browser
// (IndexedDB), so that they are there on the next visit.  Nothing leaves
// the browser: there is no server behind this page.

import { Emulator, DEFAULT_DEVICES, CLOCK } from './emu.js';
import { VFS, unb64, latin1, bytesOf } from './vfs.js';
import { identifyRom, KEYPOS } from './system.js';
import { rows as glyphRows } from './font.js';

const $ = (id) => document.getElementById(id);
const VERSION = ($('emu') && $('emu').dataset.version) || '';

// ------------------------------------------------------------ storage --
const store = {
  db: null,
  mem: new Map(),
  async open() {
    try {
      this.db = await new Promise((ok, no) => {
        const r = indexedDB.open('forth74-emulator', 1);
        r.onupgradeneeded = () => r.result.createObjectStore('kv');
        r.onsuccess = () => ok(r.result);
        r.onerror = () => no(r.error);
      });
    } catch (e) {
      this.db = null;                    // private browsing and the like: this visit only
    }
  },
  async get(k) {
    if (!this.db) return this.mem.get(k);
    try {
      return await new Promise((ok, no) => {
        const r = this.db.transaction('kv').objectStore('kv').get(k);
        r.onsuccess = () => ok(r.result);
        r.onerror = () => no(r.error);
      });
    } catch (e) {
      return this.mem.get(k);
    }
  },
  async set(k, v) {
    this.mem.set(k, v);
    if (!this.db) return;
    try {
      await new Promise((ok, no) => {
        const t = this.db.transaction('kv', 'readwrite');
        t.objectStore('kv').put(v, k);
        t.oncomplete = ok;
        t.onerror = () => no(t.error);
      });
    } catch (e) {
      // full or refused: kept for this visit
    }
  },
  async del(k) {
    this.mem.delete(k);
    if (!this.db) return;
    try {
      await new Promise((ok) => {
        const t = this.db.transaction('kv', 'readwrite');
        t.objectStore('kv').delete(k);
        t.oncomplete = ok;
        t.onerror = ok;
      });
    } catch (e) { /* nothing to do */ }
  },
};

let emu = null;
let bundle = null;            // Forth74's files: {folder: {name: text}}
const dirty = { settings: false, fs: false, state: false };
let saveTimer = null;

function markDirty(what) {
  dirty[what] = true;
  if (!saveTimer) saveTimer = setTimeout(saveNow, what === 'settings' ? 200 : 1500);
}

async function saveNow() {
  saveTimer = null;
  if (dirty.settings) {
    dirty.settings = false;
    await store.set('settings', emu.settings);
  }
  if (dirty.fs) {
    dirty.fs = false;
    await store.set('fs', emu.fs.toJSON());
  }
  if (dirty.state || emu.m) {
    dirty.state = false;
    const st = emu.getState();
    if (st) await store.set('state-' + emu.mode, st);
  }
}

async function loadBundle() {
  if (!bundle) bundle = await (await fetch('files.json')).json();
  return bundle;
}

async function putBackFiles(fs) {
  const b = await loadBundle();
  fs.quiet++;
  for (const [folder, files] of Object.entries(b)) {
    fs.makedirs(folder);
    for (const [name, text] of Object.entries(files)) fs.write(folder + '/' + name, bytesOf(text));
  }
  fs.quiet--;
  markDirty('fs');
}

// ------------------------------------------------------------- display --
const lcd = $('lcd');
const g = lcd.getContext('2d');
const DOT = 6, PITCH = 6 * DOT, MX = 8, MY = 11;
const GLASS = '#b3bba9', UNLIT = '#a9b19e', LIT = '#262a2f';
let blinkOn = false, lastKey = '';

let lastText = '';

function drawLcd(s) {
  const key = s.codes.join(',') + '|' + s.cursor + '|' + (s.blink && blinkOn) + '|' + s.power + '|' +
    (s.codes.some((c) => c < 16) ? Array.from(s.cgram).join(',') : '');
  if (key === lastKey) return;
  lastKey = key;
  const text = s.codes.map((c) => (c >= 32 && c < 127 ? String.fromCharCode(c) : ' ')).join('').trimEnd();
  if (text !== lastText) {
    lastText = text;
    lcd.setAttribute('aria-label', 'The display: ' + (text || 'blank'));
  }
  g.fillStyle = GLASS;
  g.fillRect(0, 0, lcd.width, lcd.height);
  for (let p = 0; p < 31; p++) {
    const rows = glyphRows(s.codes[p], s.cgram);
    const x0 = MX + p * PITCH;
    for (let y = 0; y < 8; y++) {
      let bits = y < 7 ? rows[y] : 0;
      if (s.cursor === p) {
        if (y === 7) bits = 0x1F;
        if (s.blink && blinkOn) bits = 0x1F;
      }
      const yy = MY + y * DOT + (y === 7 ? DOT : 0);
      for (let x = 0; x < 5; x++) {
        g.fillStyle = (bits >> (4 - x)) & 1 ? LIT : UNLIT;
        g.fillRect(x0 + x * DOT, yy, DOT - 1, DOT - 1);
      }
    }
  }
}
setInterval(() => { blinkOn = !blinkOn; }, 380);

const indicators = [...document.querySelectorAll('.ind span')];
let lastStatus = '';

function draw() {
  const s = emu.screen();
  drawLcd(s);
  const lit = new Set(s.indicators || []);
  if (emu.mode === 'model') for (const k of latched) lit.add(k);
  for (const el of indicators) el.classList.toggle('lit', lit.has(el.dataset.i));
  const st = emu.status();
  const parts = [];
  if (!st.power) parts.push('off: press ON');
  else if (st.basic) parts.push('back in BASIC, which the emulated OS does not have');
  if (st.paused) parts.push('paused' + (st.stop ? ': ' + st.stop : ''));
  if (st.queue > 1) parts.push(st.queue + ' keys to type');
  if (st.notes) parts.push('the emulated OS noticed something: see the Debugger');
  const text = parts.join(' · ');
  if (text !== lastStatus) {
    $('status').textContent = text;
    lastStatus = text;
    $('b-pause').textContent = st.paused ? 'Run' : 'Pause';
    $('b-pause').classList.toggle('on', !!st.paused);
  }
}

function osLabel() {
  const cart = emu.cartLabel();
  $('os-label').textContent = (emu.mode === 'rom' ? 'TI\'s ROMs' : 'Emulated OS') +
    (cart ? ' · ' + (cart === 'Forth74' ? 'Forth74 ' + VERSION : cart) : ' · no cartridge');
  $('emu').classList.toggle('model', emu.mode === 'model');
  $('cartname').textContent = cart || 'none';
  for (const r of document.querySelectorAll('input[name=os]')) r.checked = r.value === emu.mode;
}

// ------------------------------------------------------------ keyboard --
// [key, label, SHIFT legend, FN legend, class, row, column, width, phone row, phone column]
const KEYS = [
  ['OFF', 'OFF', '', '', 'red small', 1, 1], ['ON', 'ON', '', '', 'red small', 1, 2],
  ['MODE', 'MODE', '', '', 'fn small', 1, 3], ['BREAK', 'BREAK', '', '', 'fn small', 1, 4],
  ['RUN', 'RUN', '', 'x↔y', 'fn small', 1, 5], ['CLR', 'CLR', 'UCL', 'CE/C', 'fn small', 1, 6],
  ['LEFT', '←', '', '', 'fn', 1, 7], ['RIGHT', '→', '', 'EE', 'fn', 1, 8],
  ['UP', '↑', '(', '', 'fn', 1, 9], ['DOWN', '↓', ')', '', 'fn', 1, 10],
  ['Q', 'Q', '', 'sin', '', 2, 1], ['W', 'W', '', 'cos', '', 2, 2], ['E', 'E', '', 'tan', '', 2, 3],
  ['R', 'R', '', 'π', '', 2, 4], ['T', 'T', '', 'ln x', '', 2, 5], ['Y', 'Y', '', 'log', '', 2, 6],
  ['U', 'U', '', 'x²', '', 2, 7], ['I', 'I', '', '√x', '', 2, 8], ['O', 'O', '', '1/x', '', 2, 9],
  ['P', 'P', '', 'yˣ', '', 2, 10],
  ['A', 'A', '', 'DMS', '', 3, 1], ['S', 'S', '', 'DRG', '', 3, 2], ['D', 'D', '', 'DRG>', '', 3, 3],
  ['F', 'F', '', 'P>R', '', 3, 4], ['G', 'G', '', 'n!', '', 3, 5], ['H', 'H', '', 'nPr', '', 3, 6],
  ['J', 'J', '', 'nCr', '', 3, 7], ['K', 'K', '', 'Frq', '', 3, 8], ['L', 'L', '', '(x,y)', '', 3, 9],
  [';', ';', ':', 'Σ+', '', 3, 10],
  ['Z', 'Z', '', 'PRINT', '', 4, 1], ['X', 'X', '', 'STO', '', 4, 2], ['C', 'C', '', 'RCL', '', 4, 3],
  ['V', 'V', '', 'SUM', '', 4, 4], ['B', 'B', '', 'EXC', '', 4, 5], ['N', 'N', '', 'Intg', '', 4, 6],
  ['M', 'M', '', 'Frac', '', 4, 7], [',', ',', '%', '', '', 4, 8], ['.', '.', '>', '', '', 4, 9],
  ['ENTER', 'ENTER', '=', '', 'small', 4, 10],
  ['SHIFT', 'SHIFT', '', '', 'small', 5, 1, 2], ['CTL', 'CTL', '', '', 'small', 5, 3, 2],
  ['FN', 'FN', '', '', 'small', 5, 5, 2], ['SPACE', 'SPACE', "'", '', 'small', 5, 7, 4],
  ['7', '7', 'DEL', '', 'num', 2, 12, 1, 6, 2], ['8', '8', 'INS', '', 'num', 2, 13, 1, 6, 4],
  ['9', '9', 'PB', '', 'num', 2, 14, 1, 6, 6], ['/', '÷', '', '', 'num', 2, 15, 1, 6, 8],
  ['4', '4', '$', '', 'num', 3, 12, 1, 7, 2], ['5', '5', '&', '', 'num', 3, 13, 1, 7, 4],
  ['6', '6', '^', '', 'num', 3, 14, 1, 7, 6], ['*', '×', '', '', 'num', 3, 15, 1, 7, 8],
  ['1', '1', '!', '', 'num', 4, 12, 1, 8, 2], ['2', '2', '"', '', 'num', 4, 13, 1, 8, 4],
  ['3', '3', '#', '', 'num', 4, 14, 1, 8, 6], ['-', '−', '', '', 'num', 4, 15, 1, 8, 8],
  ['0', '0', '<', '', 'num', 5, 12, 1, 9, 2], ['.', '.', '>', '', 'num', 5, 13, 1, 9, 4],
  ['+/-', '+/−', '?', '', 'num', 5, 14, 1, 9, 6], ['+', '+', '', '', 'num', 5, 15, 1, 9, 8],
];
const MODKEYS = new Set(['SHIFT', 'CTL', 'FN']);
const latched = new Set();
const pressed = new Map();     // pointer id -> key name (TI's ROMs)

function buildKeyboard() {
  const kb = $('keyboard');
  for (const [name, label, s, f, cls, r, c, w, nr, nc] of KEYS) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'key' + (cls ? ' ' + cls : '') + (nr ? ' np' : '');
    b.dataset.k = name;
    b.style.setProperty('--r', r);
    b.style.setProperty('--c', c);
    if (w) b.style.setProperty('--w', w);
    if (nr) {
      b.style.setProperty('--nr', nr);
      b.style.setProperty('--nc', nc);
    }
    b.setAttribute('aria-label', name === '+/-' ? 'plus minus' : name);
    b.innerHTML = (s ? '<span class="s">' + s + '</span>' : '') + (f ? '<span class="f">' + f + '</span>' : '') + label;
    b.addEventListener('pointerdown', (e) => {
      e.preventDefault();
      $('ti74').focus({ preventScroll: true });
      keyPress(name, b, e.pointerId);
    });
    b.addEventListener('pointerup', (e) => keyRelease(name, b, e.pointerId));
    b.addEventListener('pointercancel', (e) => keyRelease(name, b, e.pointerId));
    b.addEventListener('pointerleave', (e) => { if (b.classList.contains('down')) keyRelease(name, b, e.pointerId); });
    b.addEventListener('contextmenu', (e) => e.preventDefault());
    kb.appendChild(b);
  }
}

function showLatched() {
  for (const el of document.querySelectorAll('.key')) el.classList.toggle('latched', latched.has(el.dataset.k));
}

function keyPress(name, b, id) {
  if (name === 'ON') {
    emu.powerOn();
    return;
  }
  if (MODKEYS.has(name)) {
    if (latched.has(name)) {
      latched.delete(name);
      if (emu.mode === 'rom') emu.keyUp(name);
    } else {
      latched.add(name);
      if (emu.mode === 'rom') emu.keyDown(name);
    }
    showLatched();
    return;
  }
  b.classList.add('down');
  if (emu.mode === 'rom') {
    emu.keyDown(name);
    pressed.set(id, name);
  } else {
    emu.pressCombo([...latched, name]);
    latched.clear();
    showLatched();
  }
}

function keyRelease(name, b, id) {
  if (name === 'ON' || MODKEYS.has(name)) return;
  b.classList.remove('down');
  if (emu.mode !== 'rom') return;
  if (pressed.get(id) === name) pressed.delete(id);
  emu.keyUp(name);
  for (const m of latched) emu.keyUp(m);
  latched.clear();
  showLatched();
}

// your keyboard: characters are typed, the rest are TI-74 keys
const SPECIAL = {
  Enter: [['ENTER']], Escape: [['BREAK']], ArrowLeft: [['LEFT']], ArrowRight: [['RIGHT']],
  ArrowUp: [['UP']], ArrowDown: [['DOWN']], Delete: [['SHIFT', '7']], Insert: [['SHIFT', '8']],
  Backspace: [['LEFT'], ['SHIFT', '7']], Home: [['CLR']], F3: [['MODE']], F4: [['CLR']], F5: [['RUN']],
  F6: [['+/-']], F7: [['SHIFT', 'CLR']], F8: [['BREAK']], F9: [['OFF']],
};
let pendingMod = null;

function bindKeys() {
  const ti = $('ti74');
  ti.addEventListener('focus', () => ti.classList.add('focused'));
  ti.addEventListener('blur', () => ti.classList.remove('focused'));
  ti.addEventListener('mousedown', () => ti.focus({ preventScroll: true }));
  ti.addEventListener('keydown', (e) => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'v') return;   // a paste follows
    if (e.key === 'F10') {
      emu.powerOn();
      e.preventDefault();
      return;
    }
    if (e.key === 'F1' || e.key === 'F2') {
      pendingMod = e.key === 'F1' ? 'FN' : 'CTL';
      e.preventDefault();
      return;
    }
    let combo = null;
    const letter = /^Key([A-Z])$/.exec(e.code), digit = /^Digit([0-9])$/.exec(e.code);
    if ((e.ctrlKey || e.altKey || pendingMod) && (letter || digit)) {
      combo = [[pendingMod || (e.ctrlKey ? 'CTL' : 'FN'), letter ? letter[1] : digit[1]]];
    } else if (SPECIAL[e.key]) {
      combo = SPECIAL[e.key];
      if (pendingMod && combo.length === 1) combo = [[pendingMod].concat(combo[0])];
    }
    if (combo) {
      for (const c of combo) emu.pressCombo(c);
      pendingMod = null;
      e.preventDefault();
      return;
    }
    if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {
      emu.typeText(e.key, true);
      pendingMod = null;
      e.preventDefault();
    }
  });
  document.addEventListener('paste', (e) => {
    if (document.activeElement !== ti) return;
    const t = (e.clipboardData || window.clipboardData).getData('text');
    if (t) emu.typeText(t.replace(/\r\n?/g, '\n'));
    e.preventDefault();
  });
  $('typeform').addEventListener('submit', (e) => {
    e.preventDefault();
    const inp = $('typeline');
    emu.typeText(inp.value + '\n');
    inp.value = '';
  });
}

// -------------------------------------------------------------- panels --
function bindPanels() {
  for (const b of document.querySelectorAll('.emu-tabs button')) {
    b.addEventListener('click', () => {
      const p = $(b.dataset.panel);
      const show = !p.classList.contains('show');
      for (const x of document.querySelectorAll('.emu .panel')) x.classList.remove('show');
      for (const x of document.querySelectorAll('.emu-tabs button')) x.classList.remove('on');
      p.classList.toggle('show', show);
      b.classList.toggle('on', show);
      if (show && p.id === 'p-files') listFiles();
      if (show && p.id === 'p-dev') loadDevices();
      if (show && p.id === 'p-dbg') debugLoop();
    });
  }
  $('b-on').onclick = () => emu.powerOn();
  $('b-reset').onclick = () => { emu.reset(); markDirty('state'); };
  $('b-pause').onclick = () => (emu.paused ? emu.resume() : emu.pause());
  $('speed').value = String(emu.settings.speed);
  $('speed').onchange = (e) => {
    emu.settings.speed = +e.target.value;
    markDirty('settings');
  };
  $('slow').value = String(emu.settings.slow || 1);
  $('slow').onchange = (e) => {
    emu.settings.slow = +e.target.value;
    if (emu.mode === 'rom' && emu.m) emu.m.slowMemory = emu.settings.slow;
    markDirty('settings');
  };
  // give the focus back to the TI-74 after a click on a button of its own
  for (const id of ['b-on', 'b-reset', 'b-pause']) $(id).addEventListener('click', () => $('ti74').focus({ preventScroll: true }));
  bindFiles();
  bindPrinter();
  bindDevices();
  bindCartridge();
  bindRoms();
  bindDebugger();
}

// files
let drive = '/100', cwd = '';
let editing = null;
const confirmTimers = new WeakMap();

function twoStep(button, label, action) {
  // a button that asks once more before it acts
  if (button.dataset.sure) {
    delete button.dataset.sure;
    button.textContent = label;
    clearTimeout(confirmTimers.get(button));
    action();
    return;
  }
  button.dataset.sure = '1';
  button.textContent = 'Sure?';
  confirmTimers.set(button, setTimeout(() => { delete button.dataset.sure; button.textContent = label; }, 3000));
}

function drives() {
  return Object.entries(emu.settings.devices).filter(([, d]) => ['storage', 'backpack', 'plain'].includes(d.type))
    .map(([n, d]) => [n, d.folder || '/' + n]);
}

function here() { return cwd ? drive + '/' + cwd : drive; }

function fileMsg(t) { $('f-msg').textContent = t; }

function isText(data) {
  for (let i = 0; i < Math.min(data.length, 65536); i++) {
    const c = data[i];
    if (c < 9 || (c > 13 && c < 32) || c === 127) return false;
  }
  return true;
}

function download(name, data, type = 'application/octet-stream') {
  const url = URL.createObjectURL(new Blob([data], { type }));
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

function listFiles() {
  const fs = emu.fs;
  const sel = $('f-drive');
  const ds = drives();
  sel.innerHTML = ds.map(([n, f]) => '<option value="' + f + '">' + n + '</option>').join('');
  if (!ds.some(([, f]) => f === drive)) {
    drive = ds.length ? ds[0][1] : '/100';
    cwd = '';
  }
  sel.value = drive;
  try { fs.makedirs(drive); } catch (e) { /* a file in the way */ }
  if (cwd && !fs.isdir(here())) cwd = '';
  $('f-path').textContent = '/' + cwd;
  $('f-up').disabled = !cwd;
  const tb = document.querySelector('#f-list tbody');
  tb.innerHTML = '';
  let names = [];
  try { names = fs.listdir(here()); } catch (e) { names = []; }
  const dirs = names.filter((n) => fs.isdir(here() + '/' + n)), files = names.filter((n) => !dirs.includes(n));
  for (const n of dirs.concat(files)) {
    const p = here() + '/' + n, isdir = fs.isdir(p);
    const tr = document.createElement('tr');
    const a = document.createElement('a');
    a.textContent = isdir ? n + '/' : n;
    a.onclick = () => {
      if (isdir) {
        cwd = cwd ? cwd + '/' + n : n;
        listFiles();
      } else openFile(p, n);
    };
    const td1 = document.createElement('td');
    td1.appendChild(a);
    const td2 = document.createElement('td');
    td2.className = 'num';
    td2.textContent = isdir ? '' : String(fs.getsize(p));
    const td3 = document.createElement('td');
    if (!isdir) {
      const dl = document.createElement('button');
      dl.type = 'button';
      dl.textContent = 'Download';
      dl.onclick = () => download(n, fs.read(p));
      td3.appendChild(dl);
      td3.appendChild(document.createTextNode(' '));
    }
    const del = document.createElement('button');
    del.type = 'button';
    del.textContent = 'Delete';
    del.onclick = () => twoStep(del, 'Delete', () => {
      try {
        if (isdir) fs.removeTree(p);
        else fs.remove(p);
      } catch (e) {
        fileMsg(String(e.message || e));
      }
      if (editing === p) closeEditor();
      listFiles();
    });
    td3.appendChild(del);
    tr.append(td1, td2, td3);
    tb.appendChild(tr);
  }
  if (!names.length) tb.innerHTML = '<tr><td colspan="3" class="muted">Nothing here yet.</td></tr>';
}

function openFile(p, n) {
  const data = emu.fs.read(p);
  if (!isText(data)) {
    fileMsg(n + ' is not text (a saved dictionary or program image, say): Download keeps a copy.');
    return;
  }
  editing = p;
  $('f-edname').textContent = n;
  $('f-text').value = latin1(data);
  $('f-editor').hidden = false;
  fileMsg('');
}

function closeEditor() {
  editing = null;
  $('f-editor').hidden = true;
}

function askName(what, then) {
  // a name typed in the bar, instead of a dialog box
  const bar = document.querySelector('.files-bar');
  let f = $('f-nameform');
  if (f) f.remove();
  f = document.createElement('form');
  f.id = 'f-nameform';
  f.className = 'emu-type';
  f.innerHTML = '<input id="f-newname" type="text" spellcheck="false" placeholder="' + what + '" aria-label="' + what +
    '"><button type="submit">OK</button><button type="button" id="f-cancel">Cancel</button>';
  bar.after(f);
  $('f-newname').focus();
  $('f-cancel').onclick = () => f.remove();
  f.onsubmit = (e) => {
    e.preventDefault();
    const name = $('f-newname').value.trim();
    if (!name || /[/\\]/.test(name)) {
      fileMsg('A name, without / or \\.');
      return;
    }
    f.remove();
    then(name);
  };
}

function bindFiles() {
  const fs = emu.fs;
  $('f-drive').onchange = (e) => { drive = e.target.value; cwd = ''; closeEditor(); listFiles(); };
  $('f-up').onclick = () => { cwd = cwd.split('/').slice(0, -1).join('/'); listFiles(); };
  $('f-upload').onchange = async (e) => {
    let n = 0;
    for (const f of e.target.files) {
      fs.write(here() + '/' + f.name, new Uint8Array(await f.arrayBuffer()));
      n++;
    }
    e.target.value = '';
    fileMsg(n + (n === 1 ? ' file' : ' files') + ' added.');
    listFiles();
  };
  $('f-new').onclick = () => askName('The new file\'s name', (name) => {
    const p = here() + '/' + name;
    if (fs.exists(p)) {
      fileMsg(name + ' is there already.');
      return;
    }
    fs.write(p, new Uint8Array(0));
    listFiles();
    openFile(p, name);
  });
  $('f-mkdir').onclick = () => askName('The new folder\'s name', (name) => {
    try {
      fs.mkdir(here() + '/' + name);
    } catch (e) {
      fileMsg(String(e.message || e));
    }
    listFiles();
  });
  $('f-restore').onclick = () => twoStep($('f-restore'), 'Put back Forth74\'s files', async () => {
    await putBackFiles(fs);
    fileMsg('Forth74\'s libraries, applications and examples are back on drive 100.');
    listFiles();
  });
  $('f-save').onclick = () => {
    if (!editing) return;
    const text = $('f-text').value.replace(/\r\n?/g, '\n');
    if (/[^\x00-\xff]/.test(text)) {
      fileMsg('The TI-74 has no characters beyond Latin-1: change those first.');
      return;
    }
    fs.write(editing, bytesOf(text));
    fileMsg('Saved.');
    listFiles();
  };
  $('f-close').onclick = closeEditor;
}

// printer and terminal
function bindPrinter() {
  $('pr-clear').onclick = () => { emu.printer = []; $('printer').textContent = ''; };
  $('pr-save').onclick = () => download('printer.txt', emu.printer.join('\n') + '\n', 'text/plain');
  $('termform').addEventListener('submit', (e) => {
    e.preventDefault();
    const dev = terminalDevice();
    if (dev === null) {
      termOut('(no serial port is set to terminal: see Devices)');
      return;
    }
    emu.feedSerial(dev, $('term-in').value + '\r');
    termOut('> ' + $('term-in').value);
    $('term-in').value = '';
  });
}

function terminalDevice() {
  const e = Object.entries(emu.settings.devices).find(([, d]) => d.type === 'serial' && d.mode === 'terminal');
  return e ? +e[0] : null;
}

function termOut(text, newline = true) {
  const t = $('term');
  t.textContent += text.replace(/\r\n?/g, '\n') + (newline ? '\n' : '');
  if (t.textContent.length > 60000) t.textContent = t.textContent.slice(-50000);
  t.scrollTop = t.scrollHeight;
}

// devices
const KINDS = ['storage', 'backpack', 'plain', 'printer', 'serial', 'clock'];

function devRow(num, d) {
  const tr = document.createElement('tr');
  tr.innerHTML = '<td><input class="dn" inputmode="numeric" aria-label="Device number"></td><td><select class="dt" aria-label="Kind">' +
    KINDS.map((k) => '<option>' + k + '</option>').join('') + '</select></td><td class="dvc"></td>' +
    '<td><button type="button" class="dx">Remove</button></td>';
  tr.querySelector('.dn').value = num;
  const kind = tr.querySelector('.dt');
  kind.value = d.type;
  const option = () => {
    // the third column: a folder for a drive, the mode of a serial port
    const t = kind.value, cell = tr.querySelector('.dvc');
    if (['storage', 'backpack', 'plain'].includes(t)) {
      cell.innerHTML = '<input class="dv" aria-label="Folder">';
      cell.firstChild.value = d.folder || '/' + (tr.querySelector('.dn').value || num);
    } else if (t === 'serial') {
      cell.innerHTML = '<select class="dv" aria-label="Mode"><option>terminal</option><option>loopback</option></select>';
      cell.firstChild.value = d.mode === 'terminal' ? 'terminal' : 'loopback';
    } else cell.innerHTML = '<span class="muted">\u2014</span>';
  };
  option();
  kind.onchange = option;
  tr.querySelector('.dx').onclick = () => tr.remove();
  return tr;
}

function loadDevices() {
  const tb = document.querySelector('#devtable tbody');
  tb.innerHTML = '';
  for (const [n, d] of Object.entries(emu.settings.devices)) tb.appendChild(devRow(n, d));
  $('dev-msg').textContent = '';
}

function bindDevices() {
  $('dev-add').onclick = () => document.querySelector('#devtable tbody').appendChild(devRow('', { type: 'storage', folder: '' }));
  $('dev-default').onclick = () => {
    emu.settings.devices = JSON.parse(JSON.stringify(DEFAULT_DEVICES));
    loadDevices();
    $('dev-save').click();
  };
  $('dev-save').onclick = () => {
    const devs = {};
    let bad = '';
    for (const tr of document.querySelectorAll('#devtable tbody tr')) {
      const n = tr.querySelector('.dn').value.trim(), t = tr.querySelector('.dt').value;
      const dv = tr.querySelector('.dv');
      let v = dv ? dv.value.trim() : '';
      if (!/^\d+$/.test(n) || +n < 1 || +n > 255) { bad = 'a device number is 1 to 255'; continue; }
      if (['storage', 'backpack', 'plain'].includes(t)) {
        v = '/' + (v || n).replace(/^\/+|\/+$/g, '');
        devs[n] = { type: t, folder: v };
      } else if (t === 'serial') devs[n] = { type: t, mode: v === 'terminal' ? 'terminal' : 'loopback' };
      else devs[n] = { type: t };
    }
    emu.settings.devices = devs;
    emu.setupDevices();
    markDirty('settings');
    loadDevices();
    $('dev-msg').textContent = bad ? 'Saved, but ' + bad + '.' : 'Saved: ' + emu.bus.describe().map(([n, d]) => n + ' ' + d).join('; ');
  };
}

// cartridge
function bindCartridge() {
  const swap = (spec) => {
    try {
      emu.insertCartridge(spec);
      alertLine('cart', '');
    } catch (e) {
      alertLine('cart', String(e.message || e));
    }
    markDirty('settings');
    markDirty('state');
    osLabel();
  };
  $('c-forth').onclick = () => swap({ kind: 'forth74' });
  $('c-file').onchange = async (e) => {
    const f = e.target.files[0];
    e.target.value = '';
    if (!f) return;
    const data = new Uint8Array(await f.arrayBuffer());
    if (data.length > 0x8000) {
      alertLine('cart', 'A cartridge ROM image is at most 32 KB.');
      return;
    }
    swap({ kind: 'image', name: f.name, data });
  };
  for (const b of document.querySelectorAll('button[data-ram]')) b.onclick = () => swap({ kind: 'ram', kb: +b.dataset.ram });
  $('c-none').onclick = () => swap({ kind: 'none' });
  $('c-clear').onclick = () => twoStep($('c-clear'), 'Clear the memory', () => {
    emu.clearMemory();
    markDirty('state');
  });
}

function alertLine(where, text) {
  const id = where + '-line';
  let p = $(id);
  if (!p) {
    p = document.createElement('p');
    p.id = id;
    p.className = 'err';
    $(where === 'cart' ? 'p-cart' : 'p-roms').appendChild(p);
  }
  p.textContent = text;
}

// TI's ROMs
function bindRoms() {
  const showRoms = () => {
    const have = !!emu.roms;
    $('r-names').textContent = have ? 'Loaded: ' + emu.romNames + '.' : '';
    document.querySelector('input[name=os][value=rom]').disabled = !have;
    $('r-forget').hidden = !have;
  };
  showRoms();
  $('r-files').onchange = async (e) => {
    $('r-err').textContent = '';
    let cpu = null, sys = null;
    for (const f of e.target.files) {
      const d = new Uint8Array(await f.arrayBuffer());
      const id = identifyRom(d);
      if (id && id[0] === 'cpu') cpu = d;
      else if (id && id[0] === 'sys') sys = d;
    }
    e.target.value = '';
    if (!cpu || !sys) {
      $('r-err').textContent = 'Those are not the two ROMs: the CPU\'s is 4 KB (4096 bytes), the system ROM 32 KB (32768 bytes).';
      return;
    }
    try {
      emu.setRoms(cpu, sys);
    } catch (err) {
      $('r-err').textContent = String(err.message || err);
      return;
    }
    await store.set('roms', { cpu, sys });
    showRoms();
    await switchMode('rom');
  };
  for (const r of document.querySelectorAll('input[name=os]')) r.onchange = () => switchMode(r.value);
  $('r-forget').onclick = () => twoStep($('r-forget'), 'Forget the ROMs', async () => {
    if (emu.mode === 'rom') await switchMode('model');
    emu.roms = null;
    await store.del('roms');
    await store.del('state-rom');
    showRoms();
  });
}

async function switchMode(mode) {
  if (mode === emu.mode) return;
  const st = emu.getState();
  if (st) await store.set('state-' + emu.mode, st);
  emu.settings.mode = mode;
  if (mode === 'model' && !['forth74', 'image'].includes((emu.settings.cart || {}).kind)) emu.settings.cart = { kind: 'forth74' };
  latched.clear();
  showLatched();
  try {
    emu.start(await store.get('state-' + mode));
  } catch (e) {
    $('r-err').textContent = String(e.message || e);
    emu.settings.mode = 'model';
    emu.start(await store.get('state-model'));
  }
  markDirty('settings');
  osLabel();
  $('ti74').focus({ preventScroll: true });
}

// debugger
let dbgTimer = null;
function debugLoop() {
  clearTimeout(dbgTimer);
  if (!$('p-dbg').classList.contains('show')) return;
  const d = emu.debugView(parseInt($('d-mem').value || '2000', 16) || 0);
  if (d) {
    const regs = [];
    for (let i = 0; i < 128; i += 16) regs.push('r' + String(i).padStart(3, '0') + ' ' + d.regs.slice(i, i + 16).join(' '));
    $('d-regs').textContent = 'PC ' + d.pc + '  SP ' + d.sp + '  A ' + d.a + '  B ' + d.b + '  ST ' + d.st + '\n' + d.extra +
      '\n' + d.seconds + ' s (' + d.cycles + ' cycles)\n\n' + regs.join('\n') + '\n\nbreakpoints: ' + (d.breakpoints.join(' ') || 'none') +
      (d.violations.length ? '\n\nthe emulated OS noticed:\n' + d.violations.join('\n') : '');
    $('d-dis').textContent = d.dis.join('\n');
    $('d-memdump').textContent = d.mem.join('\n');
    $('d-stop').textContent = d.stop || '';
  }
  dbgTimer = setTimeout(debugLoop, emu.paused ? 600 : 250);
}

function bindDebugger() {
  $('d-pause').onclick = () => { emu.pause(); debugLoop(); };
  $('d-run').onclick = () => { emu.resume(); debugLoop(); };
  $('d-step').onclick = () => { emu.step(1); debugLoop(); };
  $('d-step10').onclick = () => { emu.step(10); debugLoop(); };
  $('d-bpset').onclick = () => {
    const a = parseInt($('d-bp').value, 16);
    if (a >= 0 && a <= 0xFFFF) emu.toggleBreakpoint(a);
    debugLoop();
  };
}

// ---------------------------------------------------------------- run --
let lastT = 0, lastSave = 0;

function frame(t) {
  const dt = lastT ? Math.min(t - lastT, 100) : 16;
  lastT = t;
  try {
    emu.advance(dt, 12);
  } catch (e) {
    emu.paused = true;
    emu.stopReason = 'the emulator stopped: ' + (e.message || e);
  }
  draw();
  if (t - lastSave > 5000) {
    lastSave = t;
    markDirty('state');
  }
  requestAnimationFrame(frame);
}

async function main() {
  await store.open();
  const forth74 = new Uint8Array(await (await fetch('forth74.bin')).arrayBuffer());
  const settings = (await store.get('settings')) || {};
  const fsj = await store.get('fs');
  const fs = fsj ? VFS.fromJSON(fsj) : new VFS();
  if (!fsj) await putBackFiles(fs);
  let relist = null;
  fs.onchange = () => {
    markDirty('fs');
    // the TI-74 wrote a file: show it in the Files panel, if that is open
    if ($('p-files').classList.contains('show') && !relist) relist = setTimeout(() => { relist = null; listFiles(); }, 300);
  };
  emu = new Emulator({
    fs, forth74, settings,
    on: {
      print: (dev, text) => {
        const p = $('printer');
        p.textContent += text + '\n';
        if (p.textContent.length > 60000) p.textContent = p.textContent.slice(-50000);
        p.scrollTop = p.scrollHeight;
      },
      serial: (dev, text, newline) => termOut(text, newline),
      clock: () => markDirty('settings'),
      save: () => markDirty('state'),
    },
  });
  const roms = await store.get('roms');
  if (roms) {
    try { emu.setRoms(roms.cpu, roms.sys); } catch (e) { /* not the ROMs after all */ }
  }
  if (emu.mode === 'rom' && !emu.roms) emu.settings.mode = 'model';
  try {
    emu.start(await store.get('state-' + emu.mode));
  } catch (e) {
    emu.settings.mode = 'model';
    emu.settings.cart = { kind: 'forth74' };
    emu.start(null);
  }
  buildKeyboard();
  bindKeys();
  bindPanels();
  osLabel();
  window.ti74 = emu;              // for the curious, in the browser's console
  document.addEventListener('visibilitychange', () => { if (document.hidden) saveNow(); });
  window.addEventListener('pagehide', () => saveNow());
  $('ti74').focus({ preventScroll: true });
  requestAnimationFrame(frame);
}

main().catch((e) => {
  $('os-label').textContent = 'The emulator could not start: ' + (e.message || e);
});
