// cpu.js - the TMS7000 (TMS70C46) processor, a line-for-line port of the
// TMS7000 class in tools/tms7emu.py, which the Forth74 tests use.  Flags,
// operand order and cycle counts are MAME's (tms7000op.cpp, tms7000.cpp;
// BSD-3-Clause, copyright-holders hap, Tim Lindner: see
// THIRD_PARTY_NOTICES.md).  tests/t_webemu.py runs both cores on the same
// random programs and compares every register, flag, cycle and byte.

export const C = 0x80, N = 0x40, Z = 0x20, I = 0x10;

export class Stop extends Error {}          // the run ends: input exhausted, BYE, OFF ...
export class Violation extends Error {}     // the emulated OS's guards

export class TMS7000 {
  constructor(mem) {
    this.mem = mem;                 // a Uint8Array of 65536 bytes
    this.pc = 0;
    this.sp = 0;
    this.st = 0;
    this.icount = 0;                // cycles so far
    this.hooks = new Map();         // address -> fn(cpu), for illegal-opcode traps
    this.trapHandler = null;        // fn(cpu, n) -> true if handled
    this.wrGuard = null;            // fn(addr, value), for writes off the fast path
    this.pushGuard = null;          // fn(sp), for a stack at r75 or above
    this.wrGuardRead = () => {};    // fn(addr), before MOVP reads a port
    this.t = new Array(256);
    for (let i = 0; i < 256; i++) this.t[i] = (op) => this.opIllegal(op);
    this.build();
  }

  // ------------------------------------------------------------ helpers --
  imm8() {
    const v = this.mem[this.pc];
    this.pc = (this.pc + 1) & 0xFFFF;
    return v;
  }

  imm16() {
    const m = this.mem, p = this.pc;
    const v = m[p] << 8 | m[(p + 1) & 0xFFFF];
    this.pc = (p + 2) & 0xFFFF;
    return v;
  }

  wmem(a, v) {
    if (a >= 0x2200 && a < 0x4000) this.mem[a] = v;
    else if (a < 0x80) this.mem[a] = v;
    else this.wrGuard(a, v);
  }

  wreg(r, v) {
    if (r & 0x80) this.wrGuard(r, v);
    else this.mem[r] = v;
  }

  r16(r) {
    const m = this.mem;
    return m[(r - 1) & 0xFF] << 8 | m[r];
  }

  w16(r, v) {
    this.wreg((r - 1) & 0xFF, (v >> 8) & 0xFF);
    this.wreg(r, v & 0xFF);
  }

  push8(v) {
    this.sp = (this.sp + 1) & 0xFF;
    if (this.sp >= 0x4B) this.pushGuard(this.sp);
    this.mem[this.sp] = v;
  }

  pull8() {
    const v = this.mem[this.sp];
    this.sp = (this.sp - 1) & 0xFF;
    return v;
  }

  push16(v) {
    this.push8((v >> 8) & 0xFF);
    this.push8(v & 0xFF);
  }

  pull16() {
    const lo = this.pull8();
    return lo | this.pull8() << 8;
  }

  setCnz(t) {
    this.st = (this.st & 0x1F) | ((t >> 1) & 0xC0) | ((t & 0xFF) ? 0 : Z);
  }

  setNz(t) {
    this.st = (this.st & 0x9F) | ((t >> 1) & 0x40) | ((t & 0xFF) ? 0 : Z);
  }

  setC(x) {
    this.st = (this.st & 0x7F) | ((x >> 1) & 0x80);
  }

  // ---------------------------------------------------------------- ops --
  // each returns the value to write, or -1 for no write
  opMov(p1, p2) { this.setCnz(p2); return p2; }
  opAnd(p1, p2) { const t = p1 & p2; this.setCnz(t); return t; }
  opOr(p1, p2) { const t = p1 | p2; this.setCnz(t); return t; }
  opXor(p1, p2) { const t = p1 ^ p2; this.setCnz(t); return t; }
  opAdd(p1, p2) { const t = p1 + p2; this.setCnz(t); return t & 0xFF; }
  opAdc(p1, p2) { const t = p1 + p2 + (this.st >> 7 & 1); this.setCnz(t); return t & 0xFF; }

  opSub(p1, p2) {
    const t = (p1 - p2) & 0xFFFF;
    this.setNz(t);
    this.setC(~t);
    return t & 0xFF;
  }

  opSbb(p1, p2) {
    const t = (p1 - p2 - ((this.st & C) ? 0 : 1)) & 0xFFFF;
    this.setNz(t);
    this.setC(~t);
    return t & 0xFF;
  }

  opCmp(p1, p2) {
    const t = (p1 - p2) & 0xFFFF;
    this.setNz(t);
    this.setC(~t);
    return -1;
  }

  opMpy(p1, p2) {
    this.icount += 39;
    const t = p1 * p2;
    this.setCnz(t >> 8);
    this.mem[0] = t >> 8;
    this.mem[1] = t & 0xFF;
    return -1;
  }

  opDac(p1, p2) {
    this.icount += 2;
    const c = this.st >> 7 & 1;
    const h1 = p1 >> 4, l1 = p1 & 15, h2 = p2 >> 4, l2 = p2 & 15;
    let d = (l1 + l2 + c) < 10 ? 0 : 1;
    if (h1 + h2 === 9) d |= 2;
    else if (h1 + h2 > 9) d |= 4;
    const t = (p1 + p2 + c + ADJ[d]) & 0xFF;
    this.setCnz(t);
    if (d > 2) this.st |= C;
    return t;
  }

  opDsb(p1, p2) {
    this.icount += 2;
    const c = (this.st & C) ? 0 : 1;
    const h1 = p1 >> 4, l1 = p1 & 15, h2 = p2 >> 4, l2 = p2 & 15;
    let d = (l1 - c) >= l2 ? 0 : 1;
    if (h1 === h2) d |= 2;
    else if (h1 < h2) d |= 4;
    const t = (p1 - p2 - c - ADJ[d]) & 0xFF;
    this.setCnz(t);
    if (d <= 2) this.st |= C;
    return t;
  }

  shortbranch(cond) {
    this.icount += 2;
    const d = this.imm8();
    if (cond) {
      this.pc = (this.pc + ((d & 0x80) ? d - 256 : d)) & 0xFFFF;
      this.icount += 2;
    }
  }

  opBtjo(p1, p2) {
    const t = p1 & p2;
    this.setCnz(t);
    this.shortbranch(t !== 0);
    return -1;
  }

  opBtjz(p1, p2) {
    const t = ~p1 & p2 & 0xFF;
    this.setCnz(t);
    this.shortbranch(t !== 0);
    return -1;
  }

  // single operand
  opDec(p) { const t = (p - 1) & 0xFFFF; this.setNz(t); this.setC(~t); return t & 0xFF; }
  opInc(p) { const t = p + 1; this.setCnz(t); return t & 0xFF; }
  opInv(p) { const t = ~p & 0xFF; this.setCnz(t); return t; }
  opClr(p) { this.setCnz(0); return 0; }

  opXchb(p) {
    this.icount += 1;
    const t = this.mem[1];
    this.setCnz(t);
    this.mem[1] = p;
    return t;
  }

  opSwap(p) {
    this.icount += 3;
    const t = (p >> 4) | (p << 4);
    this.setCnz(t);
    return t & 0xFF;
  }

  opDjnz(p) {
    const t = (p - 1) & 0xFFFF;
    this.shortbranch(t !== 0);
    return t & 0xFF;
  }

  opRr(p) { const t = p >> 1 | p << 8 | (p << 7 & 0x80); this.setCnz(t); return t & 0xFF; }
  opRrc(p) { const t = p >> 1 | p << 8 | (this.st >> 7 & 1) << 7; this.setCnz(t); return t & 0xFF; }
  opRl(p) { const t = p << 1 | p >> 7; this.setCnz(t); return t & 0xFF; }
  opRlc(p) { const t = p << 1 | (this.st >> 7 & 1); this.setCnz(t); return t & 0xFF; }

  // -------------------------------------------------------------- build --
  build() {
    const t = this.t, mem = this.mem, cpu = this;
    const alu = {
      2: this.opMov, 3: this.opAnd, 4: this.opOr, 5: this.opXor, 6: this.opBtjo, 7: this.opBtjz,
      8: this.opAdd, 9: this.opAdc, 0xA: this.opSub, 0xB: this.opSbb, 0xC: this.opMpy,
      0xD: this.opCmp, 0xE: this.opDac, 0xF: this.opDsb,
    };
    for (const [xs, fn] of Object.entries(alu)) {
      const x = +xs, f = fn.bind(this);
      t[0x10 | x] = () => {                         // Rn,A
        cpu.icount += 8;
        const v = f(mem[0], mem[cpu.imm8()]);
        if (v >= 0) mem[0] = v;
      };
      t[0x20 | x] = () => {                         // %n,A
        cpu.icount += 7;
        const v = f(mem[0], cpu.imm8());
        if (v >= 0) mem[0] = v;
      };
      t[0x30 | x] = () => {                         // Rn,B
        cpu.icount += 8;
        const v = f(mem[1], mem[cpu.imm8()]);
        if (v >= 0) mem[1] = v;
      };
      t[0x40 | x] = () => {                         // Rn,Rn
        cpu.icount += 10;
        const p2 = mem[cpu.imm8()];
        const r = cpu.imm8();
        const v = f(mem[r], p2);
        if (v >= 0) cpu.wreg(r, v);
      };
      t[0x50 | x] = () => {                         // %n,B
        cpu.icount += 7;
        const v = f(mem[1], cpu.imm8());
        if (v >= 0) mem[1] = v;
      };
      t[0x60 | x] = () => {                         // B,A
        cpu.icount += 5;
        const v = f(mem[0], mem[1]);
        if (v >= 0) mem[0] = v;
      };
      t[0x70 | x] = () => {                         // %n,Rn
        cpu.icount += 9;
        const p2 = cpu.imm8();
        const r = cpu.imm8();
        const v = f(mem[r], p2);
        if (v >= 0) cpu.wreg(r, v);
      };
    }
    // peripheral ops
    const per = { 2: this.opMov, 3: this.opAnd, 4: this.opOr, 5: this.opXor, 6: this.opBtjo, 7: this.opBtjz };
    for (const [xs, fn] of Object.entries(per)) {
      const x = +xs, f = fn.bind(this);
      t[0x80 | x] = () => {                         // A,Pn
        cpu.icount += 10;
        const r = cpu.imm8();
        const v = f(mem[0x100 + r], mem[0]);
        if (v >= 0) cpu.wrGuard(0x100 + r, v);
      };
      t[0x90 | x] = () => {                         // B,Pn
        cpu.icount += 9;
        const r = cpu.imm8();
        const v = f(mem[0x100 + r], mem[1]);
        if (v >= 0) cpu.wrGuard(0x100 + r, v);
      };
      t[0xA0 | x] = () => {                         // %n,Pn
        cpu.icount += 11;
        const p2 = cpu.imm8();
        const r = cpu.imm8();
        const v = f(mem[0x100 + r], p2);
        if (v >= 0) cpu.wrGuard(0x100 + r, v);
      };
    }
    t[0x80] = () => {                               // MOVP Pn,A
      cpu.icount += 9;
      cpu.wrGuardRead(0x100 + mem[cpu.pc]);
      mem[0] = cpu.opMov(0, mem[0x100 + cpu.imm8()]);
    };
    t[0x91] = () => {                               // MOVP Pn,B
      cpu.icount += 8;
      cpu.wrGuardRead(0x100 + mem[cpu.pc]);
      mem[1] = cpu.opMov(0, mem[0x100 + cpu.imm8()]);
    };

    // extended addressing
    t[0x88] = () => {                               // MOVD %n,Rn
      cpu.icount += 15;
      const v = cpu.imm16();
      cpu.w16(cpu.imm8(), v);
      cpu.setCnz(v >> 8);
    };
    t[0x98] = () => {                               // MOVD Rn,Rn
      cpu.icount += 14;
      const v = cpu.r16(cpu.imm8());
      cpu.w16(cpu.imm8(), v);
      cpu.setCnz(v >> 8);
    };
    t[0xA8] = () => {                               // MOVD %n(B),Rn
      cpu.icount += 17;
      const v = (cpu.imm16() + mem[1]) & 0xFFFF;
      cpu.w16(cpu.imm8(), v);
      cpu.setCnz(v >> 8);
    };

    t[0x8A] = () => { cpu.icount += 11; const v = mem[cpu.imm16()]; mem[0] = v; cpu.setCnz(v); };
    t[0xAA] = () => { cpu.icount += 13; const v = mem[(cpu.imm16() + mem[1]) & 0xFFFF]; mem[0] = v; cpu.setCnz(v); };
    t[0x9A] = () => { cpu.icount += 10; const v = mem[cpu.r16(cpu.imm8())]; mem[0] = v; cpu.setCnz(v); };

    t[0x8B] = () => { cpu.icount += 11; const v = mem[0]; cpu.wmem(cpu.imm16(), v); cpu.setCnz(v); };
    t[0xAB] = () => { cpu.icount += 13; const v = mem[0]; cpu.wmem((cpu.imm16() + mem[1]) & 0xFFFF, v); cpu.setCnz(v); };
    t[0x9B] = () => { cpu.icount += 10; const v = mem[0]; cpu.wmem(cpu.r16(cpu.imm8()), v); cpu.setCnz(v); };

    const cmpa = (v) => {
      const tt = (mem[0] - v) & 0xFFFF;
      cpu.setNz(tt);
      cpu.setC(~tt);
    };
    t[0x8D] = () => { cpu.icount += 12; cmpa(mem[cpu.imm16()]); };
    t[0xAD] = () => { cpu.icount += 14; cmpa(mem[(cpu.imm16() + mem[1]) & 0xFFFF]); };
    t[0x9D] = () => { cpu.icount += 11; cmpa(mem[cpu.r16(cpu.imm8())]); };

    t[0x8C] = () => { cpu.icount += 10; cpu.pc = cpu.imm16(); };
    t[0xAC] = () => { cpu.icount += 12; cpu.pc = (cpu.imm16() + mem[1]) & 0xFFFF; };
    t[0x9C] = () => { cpu.icount += 9; cpu.pc = cpu.r16(cpu.imm8()); };

    t[0x8E] = () => { cpu.icount += 14; const v = cpu.imm16(); cpu.push16(cpu.pc); cpu.pc = v; };
    t[0xAE] = () => { cpu.icount += 16; const v = (cpu.imm16() + mem[1]) & 0xFFFF; cpu.push16(cpu.pc); cpu.pc = v; };
    t[0x9E] = () => { cpu.icount += 13; const v = cpu.r16(cpu.imm8()); cpu.push16(cpu.pc); cpu.pc = v; };

    // single-operand families
    const single = {
      2: this.opDec, 3: this.opInc, 4: this.opInv, 5: this.opClr, 6: this.opXchb, 7: this.opSwap,
      0xA: this.opDjnz, 0xC: this.opRr, 0xD: this.opRrc, 0xE: this.opRl, 0xF: this.opRlc,
    };
    for (const [ys, fn] of Object.entries(single)) {
      const y = +ys, f = fn.bind(this);
      t[0xB0 | y] = () => { cpu.icount += 5; mem[0] = f(mem[0]); };
      t[0xC0 | y] = () => { cpu.icount += 5; mem[1] = f(mem[1]); };
      t[0xD0 | y] = () => { cpu.icount += 7; const r = cpu.imm8(); cpu.wreg(r, f(mem[r])); };
    }

    t[0xB0] = () => { cpu.icount += 6; cpu.setCnz(mem[0]); };                  // TSTA
    t[0xB1] = () => { cpu.icount += 5; mem[0] = cpu.opMov(0, mem[1]); };       // undocumented MOV B,A
    t[0xC0] = () => { cpu.icount += 6; mem[1] = cpu.opMov(0, mem[0]); };       // MOV A,B
    t[0xC1] = () => { cpu.icount += 6; cpu.setCnz(mem[1]); };                  // TSTB
    t[0xD0] = () => { cpu.icount += 8; cpu.wreg(cpu.imm8(), cpu.opMov(0, mem[0])); };
    t[0xD1] = () => { cpu.icount += 7; cpu.wreg(cpu.imm8(), cpu.opMov(0, mem[1])); };

    t[0xB8] = () => { cpu.icount += 6; cpu.push8(mem[0]); cpu.setCnz(mem[0]); };
    t[0xC8] = () => { cpu.icount += 6; cpu.push8(mem[1]); cpu.setCnz(mem[1]); };
    t[0xD8] = () => { cpu.icount += 8; const v = mem[cpu.imm8()]; cpu.push8(v); cpu.setCnz(v); };
    t[0xB9] = () => { cpu.icount += 6; const v = cpu.pull8(); mem[0] = v; cpu.setCnz(v); };
    t[0xC9] = () => { cpu.icount += 6; const v = cpu.pull8(); mem[1] = v; cpu.setCnz(v); };
    t[0xD9] = () => { cpu.icount += 8; const v = cpu.pull8(); cpu.wreg(cpu.imm8(), v); cpu.setCnz(v); };

    const decdAB = () => {
      cpu.icount += 9;
      const v = (mem[0] << 8 | mem[1]) - 1;         // the pair is A:B (r0:r1)
      mem[0] = (v >> 8) & 0xFF;
      mem[1] = v & 0xFF;
      cpu.setNz((v >> 8) & 0xFFFF);
      cpu.setC(~(v >> 8));
    };
    t[0xBB] = decdAB;
    t[0xCB] = decdAB;
    t[0xDB] = () => {
      cpu.icount += 11;
      const r = cpu.imm8();
      const v = cpu.r16(r) - 1;
      cpu.w16(r, v & 0xFFFF);
      cpu.setNz((v >> 8) & 0xFFFF);
      cpu.setC(~(v >> 8));
    };

    // jumps
    t[0xE0] = () => { cpu.icount += 3; cpu.shortbranch(true); };
    t[0xE1] = () => { cpu.icount += 3; cpu.shortbranch(cpu.st & N); };
    t[0xE2] = () => { cpu.icount += 3; cpu.shortbranch(cpu.st & Z); };
    t[0xE3] = () => { cpu.icount += 3; cpu.shortbranch(cpu.st & C); };
    t[0xE4] = () => { cpu.icount += 3; cpu.shortbranch(!(cpu.st & (Z | N))); };
    t[0xE5] = () => { cpu.icount += 3; cpu.shortbranch(!(cpu.st & N)); };
    t[0xE6] = () => { cpu.icount += 3; cpu.shortbranch(!(cpu.st & Z)); };
    t[0xE7] = () => { cpu.icount += 3; cpu.shortbranch(!(cpu.st & C)); };

    const trap = (op) => {
      const n = 0xFF - op;
      if (cpu.trapHandler && cpu.trapHandler(cpu, n)) return;
      cpu.icount += 14;
      cpu.push16(cpu.pc);
      const v = ((op << 1) & 0xFF) | 0xFF00;
      cpu.pc = mem[v] << 8 | mem[(v + 1) & 0xFFFF];
    };
    for (let op = 0xE8; op < 0x100; op++) t[op] = trap;

    // misc
    t[0x00] = () => { cpu.icount += 5; };                                      // NOP
    t[0x01] = () => { cpu.icount += 6; };                                      // IDLE
    t[0x05] = () => { cpu.icount += 5; cpu.st |= (N | Z | C | I); };           // EINT
    t[0x06] = () => { cpu.icount += 5; cpu.st &= ~(N | Z | C | I) & 0xFF; };   // DINT
    t[0x07] = () => { cpu.icount += 5; cpu.st = (cpu.st & ~N & 0xFF) | C | Z; };   // SETC
    t[0x08] = () => { cpu.icount += 6; cpu.st = cpu.pull8() & 0xF0; };         // POP ST
    t[0x09] = () => { cpu.icount += 6; mem[1] = cpu.sp; };                     // STSP
    t[0x0A] = () => { cpu.icount += 7; cpu.pc = cpu.pull16(); };               // RETS
    t[0x0B] = () => {                                                          // RETI
      cpu.icount += 9;
      cpu.pc = cpu.pull16();
      cpu.st = cpu.pull8() & 0xF0;
    };
    t[0x0D] = () => { cpu.icount += 5; cpu.sp = mem[1]; };                     // LDSP
    t[0x0E] = () => { cpu.icount += 6; cpu.push8(cpu.st); };                   // PUSH ST
  }

  opIllegal(op) {
    const a = (this.pc - 1) & 0xFFFF;
    const h = this.hooks.get(a);
    if (h) {
      h(this);
      return;
    }
    throw new Violation('illegal opcode ' + hex2(op) + ' at ' + hex4(a));
  }

  step() {
    const op = this.mem[this.pc];
    this.pc = (this.pc + 1) & 0xFFFF;
    this.t[op](op);
  }
}

const ADJ = [0x00, 0x06, 0x00, 0x66, 0x60, 0x66];

export function hex2(v) { return (v & 0xFF).toString(16).toUpperCase().padStart(2, '0'); }
export function hex4(v) { return (v & 0xFFFF).toString(16).toUpperCase().padStart(4, '0'); }
