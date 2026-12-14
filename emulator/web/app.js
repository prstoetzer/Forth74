// app.js - the TI-74 emulator's page.  The machine runs in ti74emu.py;
// this draws its display and sends it keys.
'use strict';
const T = window.TOKEN;
const $ = (id) => document.getElementById(id);

function api(path, body) {
  const opt = { headers: { 'X-Token': T } };
  if (body !== undefined) {
    opt.method = 'POST';
    opt.headers['Content-Type'] = 'application/json';
    opt.body = JSON.stringify(body);
  }
  return fetch(path, opt).then((r) => r.json());
}

// ------------------------------------------------------------- display --
const lcd = $('lcd');
const g = lcd.getContext('2d');
const DOT = 4, GAP = 1, CH = 6 * DOT;          // 5 dots + 1 space per character
const ON = '#2e2a38', OFF = 'rgba(70,80,86,0.08)';
let blinkPhase = false;
let last = null;

function draw(s) {
  last = s;
  const W = 31 * CH + 12, H = 9 * DOT + 12;
  if (lcd.width !== W) { lcd.width = W; lcd.height = H; }
  g.fillStyle = '#8a9294';
  g.fillRect(0, 0, W, H);
  if (!s || !s.glyphs) return;
  for (let p = 0; p < 31; p++) {
    const x0 = 6 + p * CH + (p >= 16 ? 0 : 0);
    const rows = s.glyphs[p];
    for (let y = 0; y < 8; y++) {
      let bits = y < 7 ? rows[y] : 0;
      if (s.cursor === p) {
        if (y === 7) bits = 0x1f;
        if (s.blink && blinkPhase) bits = 0x1f;
      }
      for (let x = 0; x < 5; x++) {
        const on = (bits >> (4 - x)) & 1;
        g.fillStyle = on ? ON : OFF;
        g.fillRect(x0 + x * DOT, 6 + y * DOT + (y === 7 ? DOT : 0), DOT - GAP, DOT - GAP);
      }
    }
  }
  document.querySelectorAll('.ind span').forEach((el) => {
    el.classList.toggle('lit', (s.indicators || []).includes(el.dataset.i));
  });
  const parts = [];
  parts.push(s.power ? 'on' : 'off - press ON');
  if (s.cart) parts.push('cartridge: ' + s.cart);
  if (s.paused) parts.push('paused' + (s.stop ? ' (' + s.stop + ')' : ''));
  if (s.queue) parts.push(s.queue + ' keys to type');
  $('status').textContent = parts.join(' · ');
  $('b-pause').classList.toggle('on', !!s.paused);
  $('b-pause').textContent = s.paused ? 'Run' : 'Pause';
  if (s.speed && document.activeElement !== $('speed')) $('speed').value = String(s.speed);
  if (s.slow && document.activeElement !== $('slow')) $('slow').value = String(s.slow);
  if (s.printer) $('printer').textContent = s.printer.join('\n');
  if (s.cart !== undefined) $('cartname').textContent = s.cart || 'none';
  if (!s.roms) $('p-roms').classList.add('show');
  if (s.error) $('romerr').textContent = s.error;
}
setInterval(() => { blinkPhase = !blinkPhase; if (last && last.blink) draw(last); }, 380);

function connect() {
  const es = new EventSource('/api/events?t=' + T);
  es.onmessage = (e) => draw(JSON.parse(e.data));
  es.onerror = () => { es.close(); setTimeout(connect, 1000); };
}
connect();

// ------------------------------------------------------------ keyboard --
// [matrix key, label, SHIFT legend, FN legend, class]
const ROWS = [
  [['OFF', 'OFF', '', '', 'red'], ['ON', 'ON', '', '', 'red'], ['MODE', 'MODE', '', '', 'fn'],
   ['BREAK', 'BREAK', '', '', 'fn'], ['RUN', 'RUN', '', 'x↔y', 'fn'], ['CLR', 'CLR', 'UCL', 'CE/C', 'fn'],
   ['LEFT', '←', '', '', 'fn'], ['RIGHT', '→', '', 'EE', 'fn'], ['UP', '↑', '(', '', 'fn'], ['DOWN', '↓', ')', '', 'fn']],
  [['Q', 'Q', '', 'sin'], ['W', 'W', '', 'cos'], ['E', 'E', '', 'tan'], ['R', 'R', '', 'π'],
   ['T', 'T', '', 'ln x'], ['Y', 'Y', '', 'log'], ['U', 'U', '', 'x²'], ['I', 'I', '', '√x'],
   ['O', 'O', '', '1/x'], ['P', 'P', '', 'yˣ'], null, ['7', '7', 'DEL', '', 'num'], ['8', '8', 'INS', '', 'num'],
   ['9', '9', 'PB', '', 'num'], ['/', '÷', '', '', 'num']],
  [['A', 'A', '', 'DMS'], ['S', 'S', '', 'DRG'], ['D', 'D', '', 'DRG>'], ['F', 'F', '', 'P>R'],
   ['G', 'G', '', 'n!'], ['H', 'H', '', 'nPr'], ['J', 'J', '', 'nCr'], ['K', 'K', '', 'Frq'],
   ['L', 'L', '', '(x,y)'], [';', ';', ':', 'Σ+'], null, ['4', '4', '$', '', 'num'], ['5', '5', '&', '', 'num'],
   ['6', '6', '^', '', 'num'], ['*', '×', '', '', 'num']],
  [['Z', 'Z', '', 'PRINT'], ['X', 'X', '', 'STO'], ['C', 'C', '', 'RCL'], ['V', 'V', '', 'SUM'],
   ['B', 'B', '', 'EXC'], ['N', 'N', '', 'Intg'], ['M', 'M', '', 'Frac'], [',', ',', '%', ''],
   ['.', '.', '>', '', ''], ['ENTER', 'ENTER', '=', '', 'wide'], null, ['1', '1', '!', '', 'num'],
   ['2', '2', '"', '', 'num'], ['3', '3', '#', '', 'num'], ['-', '−', '', '', 'num']],
  [['SHIFT', 'SHIFT', '', '', 'wide'], ['CTL', 'CTL', '', '', 'wide'], ['FN', 'FN', '', '', 'wide'],
   ['SPACE', 'SPACE', "'", '', 'wide'], null, ['0', '0', '<', '', 'num'], ['.', '.', '>', '', 'num'],
   ['+/-', '+/−', '?', '', 'num'], ['+', '+', '', '', 'num']],
];
const COLS = ['repeat(10, 1fr)', 'repeat(10, 1fr) 14px repeat(4, 1fr)', 'repeat(10, 1fr) 14px repeat(4, 1fr)',
  'repeat(10, 1fr) 14px repeat(4, 1fr)', '1.5fr 1.5fr 1.5fr 5.5fr 14px repeat(4, 1fr)'];
const MODKEYS = new Set(['SHIFT', 'CTL', 'FN']);
const latched = new Set();
const kb = $('keyboard');
ROWS.forEach((row, i) => {
  const r = document.createElement('div');
  r.className = 'krow';
  r.style.gridTemplateColumns = COLS[i];
  row.forEach((k) => {
    if (k === null) { r.appendChild(document.createElement('span')); return; }
    const [name, label, s, f, cls] = k;
    const b = document.createElement('button');
    b.className = 'key' + (cls ? ' ' + cls : '');
    b.dataset.k = name;
    b.innerHTML = (s ? '<span class="s">' + s + '</span>' : '') + (f ? '<span class="f">' + f + '</span>' : '') + label;
    b.addEventListener('pointerdown', (e) => { e.preventDefault(); press(name, b); });
    b.addEventListener('pointerup', () => release(name, b));
    b.addEventListener('pointerleave', () => { if (b.classList.contains('down')) release(name, b); });
    r.appendChild(b);
  });
  kb.appendChild(r);
});

function press(name, b) {
  if (name === 'ON') { api('/api/command', { cmd: 'on' }); return; }
  if (MODKEYS.has(name)) {
    if (latched.has(name)) { latched.delete(name); api('/api/key', { up: name }); }
    else { latched.add(name); api('/api/key', { down: name }); }
    document.querySelectorAll('.key[data-k="' + name + '"]').forEach((el) => el.classList.toggle('latched', latched.has(name)));
    return;
  }
  b.classList.add('down');
  api('/api/key', { down: name });
}
function release(name, b) {
  if (name === 'ON' || MODKEYS.has(name)) return;
  b.classList.remove('down');
  api('/api/key', { up: name });
  latched.forEach((m) => api('/api/key', { up: m }));
  latched.clear();
  document.querySelectorAll('.key.latched').forEach((el) => el.classList.remove('latched'));
}

// your keyboard: characters are typed, the rest are TI-74 keys
const SPECIAL = {
  Enter: [['ENTER']], Escape: [['BREAK']], ArrowLeft: [['LEFT']], ArrowRight: [['RIGHT']],
  ArrowUp: [['UP']], ArrowDown: [['DOWN']], Delete: [['SHIFT', '7']], Insert: [['SHIFT', '8']],
  Backspace: [['LEFT'], ['SHIFT', '7']], Home: [['CLR']], F1: null, F2: null, F3: [['MODE']],
  F4: [['CLR']], F5: [['RUN']], F6: [['+/-']], F7: [['SHIFT', 'CLR']], F8: [['BREAK']], F9: [['OFF']],
};
let pendingMod = null;     // F1 (FN) or F2 (CTL): for the next key
let buf = '', timer = null;
function flush() { if (buf) { api('/api/type', { text: buf }); buf = ''; } timer = null; }
function typeText(t) { buf += t; if (!timer) timer = setTimeout(flush, 15); }

document.addEventListener('keydown', (e) => {
  if (e.target.tagName === 'INPUT' || e.target.tagName === 'SELECT' || e.target.tagName === 'TEXTAREA') return;
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'v') return;   // paste event follows
  if (e.key === 'F10') { api('/api/command', { cmd: 'on' }); e.preventDefault(); return; }
  if (e.key === 'F1' || e.key === 'F2') { pendingMod = e.key === 'F1' ? 'FN' : 'CTL'; e.preventDefault(); return; }
  let combo = null;
  const letter = /^Key([A-Z])$/.exec(e.code);
  const digit = /^Digit([0-9])$/.exec(e.code);
  if ((e.ctrlKey || e.altKey || pendingMod) && (letter || digit)) {
    const k = letter ? letter[1] : digit[1];
    combo = [[pendingMod || (e.ctrlKey ? 'CTL' : 'FN'), k]];
  } else if (e.key in SPECIAL && SPECIAL[e.key]) {
    combo = SPECIAL[e.key];
    if (pendingMod && combo.length === 1) combo = [[pendingMod].concat(combo[0])];
  }
  if (combo) { flush(); api('/api/type', { keys: combo }); pendingMod = null; e.preventDefault(); return; }
  if (e.key.length === 1 && !e.ctrlKey && !e.metaKey && !e.altKey) {
    typeText(e.key);
    pendingMod = null;
    e.preventDefault();
  }
});
document.addEventListener('paste', (e) => {
  const t = (e.clipboardData || window.clipboardData).getData('text');
  if (t) { flush(); api('/api/type', { text: t.replace(/\r\n?/g, '\n') }); }
  e.preventDefault();
});

// buttons give the focus back, so that ENTER goes to the TI-74
document.addEventListener('click', (e) => { if (e.target.tagName === 'BUTTON') e.target.blur(); });

// -------------------------------------------------------------- controls --
$('b-on').onclick = () => api('/api/command', { cmd: 'on' });
$('b-reset').onclick = () => api('/api/command', { cmd: 'reset' });
$('b-pause').onclick = () => api('/api/command', { cmd: last && last.paused ? 'resume' : 'pause' });
$('speed').onchange = (e) => api('/api/command', { cmd: 'speed', arg: e.target.value });
$('slow').onchange = (e) => api('/api/command', { cmd: 'slow', arg: e.target.value });
document.querySelectorAll('nav button[data-panel]').forEach((b) => {
  b.onclick = () => {
    const p = $(b.dataset.panel);
    const show = !p.classList.contains('show');
    document.querySelectorAll('.panel').forEach((x) => { if (x.id !== 'p-roms') x.classList.remove('show'); });
    p.classList.toggle('show', show);
    if (show && p.id === 'p-dev') loadDevices();
    if (show && p.id === 'p-dbg') debugLoop();
    if (show && p.id === 'p-help') api('/api/settings').then((s) => { $('cfgdir').textContent = s.folder; });
  };
});

function readFile(f) {
  return new Promise((ok) => {
    const r = new FileReader();
    r.onload = () => ok({ name: f.name, data: r.result.split(',')[1] });
    r.readAsDataURL(f);
  });
}
$('b-roms').onclick = async () => {
  const files = await Promise.all([...$('romfiles').files].map(readFile));
  const r = await api('/api/roms', { files });
  if (r.ok) { $('p-roms').classList.remove('show'); $('romerr').textContent = ''; }
  else $('romerr').textContent = r.error || 'Those files are not the two TI-74 ROMs.';
};
$('b-cart').onclick = async () => {
  const f = $('cartfile').files[0];
  if (!f) return;
  const d = await readFile(f);
  api('/api/cartridge', { kind: 'rom', name: d.name, data: d.data });
};
$('b-forth').onclick = () => api('/api/cartridge', { kind: 'forth74' });
$('b-nocart').onclick = () => api('/api/cartridge', { kind: 'none' });
document.querySelectorAll('button[data-ram]').forEach((b) => {
  b.onclick = () => api('/api/cartridge', { kind: 'ram', kb: +b.dataset.ram });
});
api('/api/settings').then((s) => { if (!s.forth74) $('b-forth').disabled = true; });

// ------------------------------------------------------------ peripherals --
function devRow(num, d) {
  const tr = document.createElement('tr');
  const disk = ['storage', 'backpack', 'plain'].includes(d.type);
  const v = disk ? d.folder : d.type === 'printer' ? (d.file || '') : d.type === 'clock' ? String(d.offset || 0) : (d.mode || 'loopback');
  tr.innerHTML = '<td><input class="dn" size="4" value="' + num + '"></td>' +
    '<td><select class="dt"><option>storage</option><option>backpack</option><option>plain</option>' +
    '<option>printer</option><option>serial</option><option>clock</option></select></td>' +
    '<td><input class="dv"></td><td><button class="dx">remove</button></td>';
  tr.querySelector('.dt').value = d.type;
  tr.querySelector('.dv').value = v;
  tr.querySelector('.dx').onclick = () => tr.remove();
  return tr;
}
function loadDevices() {
  api('/api/settings').then((s) => {
    const tb = document.querySelector('#devtable tbody');
    tb.innerHTML = '';
    Object.entries(s.devices).forEach(([n, d]) => tb.appendChild(devRow(n, d)));
  });
}
$('b-devadd').onclick = () => document.querySelector('#devtable tbody').appendChild(devRow('', { type: 'storage', folder: '' }));
$('b-devsave').onclick = () => {
  const devs = {};
  document.querySelectorAll('#devtable tbody tr').forEach((tr) => {
    const n = tr.querySelector('.dn').value.trim();
    const t = tr.querySelector('.dt').value;
    const v = tr.querySelector('.dv').value.trim();
    if (!/^\d+$/.test(n)) return;
    devs[n] = ['storage', 'backpack', 'plain'].includes(t) ? { type: t, folder: v } : t === 'printer' ? { type: t, file: v }
      : t === 'clock' ? { type: t, offset: parseInt(v, 10) || 0 } : { type: t, mode: v || 'loopback' };
  });
  api('/api/devices', { devices: devs }).then((r) => {
    $('devmsg').textContent = r.ok ? 'saved: ' + Object.entries(r.devices).map(([n, d]) => n + ' ' + d).join('; ') : 'not saved';
  });
};

// --------------------------------------------------------------- debugger --
let dbgTimer = null;
function debugLoop() {
  if (dbgTimer) clearTimeout(dbgTimer);
  if (!$('p-dbg').classList.contains('show')) return;
  api('/api/debug?mem=' + encodeURIComponent($('d-mem').value || '2000')).then((d) => {
    $('d-regs').textContent = 'PC ' + d.pc + '  SP ' + d.sp + '  A ' + d.a + '  B ' + d.b + '  ST ' + d.st +
      '\nbank ' + d.bank + '  P24 ' + d.p24 + '  IOCNT0 ' + d.iocnt0 + '\n' + d.seconds + ' s (' + d.cycles + ' cycles)\n\n' +
      d.regs.match(/.{1,48}/g).map((l, i) => 'r' + String(i * 16).padStart(3, '0') + ' ' + l).join('\n') +
      '\n\nbreakpoints: ' + (d.breakpoints.join(' ') || 'none');
    $('d-dis').textContent = d.dis.join('\n');
    $('d-memdump').textContent = d.mem.join('\n');
    $('d-stop').textContent = d.stop || '';
    dbgTimer = setTimeout(debugLoop, d.paused ? 600 : 250);
  });
}
$('d-pause').onclick = () => api('/api/command', { cmd: 'pause' }).then(debugLoop);
$('d-run').onclick = () => api('/api/command', { cmd: 'resume' }).then(debugLoop);
$('d-step').onclick = () => api('/api/command', { cmd: 'step', arg: 1 }).then(debugLoop);
$('d-step10').onclick = () => api('/api/command', { cmd: 'step', arg: 10 }).then(debugLoop);
$('d-bpset').onclick = () => api('/api/command', { cmd: 'break', arg: $('d-bp').value }).then(debugLoop);

window.addEventListener('beforeunload', () => {
  navigator.sendBeacon && fetch('/api/save', { method: 'POST', headers: { 'X-Token': T }, body: '{}', keepalive: true });
});
