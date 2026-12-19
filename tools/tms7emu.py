#!/usr/bin/env python3
"""
tms7emu.py - TMS7000 (TMS70C46) emulator plus a TI-74 BASICALC model for
testing cartridge images without the system ROMs.

CPU semantics (flags, operand order, cycle counts) are transcribed from
MAME's src/devices/cpu/tms7000/tms7000op.cpp and tms7000.cpp.
Derived from MAME: license BSD-3-Clause, copyright-holders hap, Tim
Lindner.  See THIRD_PARTY_NOTICES.md.

The TI-74 operating system is modelled at the level the cartridge uses it:
  TRAP 20 + function byte (OS call), TRAP 21 + function byte (OS jump) and
  CALL @0F045h (the I/O routine, which takes a PAB laid out as TI's
  Intelligent Peripheral Bus specification has it, and a set of DockBus
  devices behind it: drives, printers, serial ports; see pab_exec).  The
  functions are the ones recovered from the system ROMs during the Snek74
  work:
    02h line editor, one key per call, on the 80-char buffer at 203Eh
    04h wait for key -> r92          13h poll key -> B = 00h and r92 = key,
                                         or B = FFh (r92 then meaningless)
    0Bh blank the input buffer       12h put char r92 at cursor r83, r83++
    17h clear display, r83 = 0       1Ah set cursor from r83
    16h (TRAP 21) back to BASIC
Guards (the point of the model):
  * every OS call clobbers r2-r31 and r93-r127 (except r117:r118), the
    registers the real OS may use, so code that relies on them breaks here;
  * writes outside cartridge-owned RAM, to the OS register area (r75-r127),
    to ROM, to unmapped space, or a stack that reaches r75, are violations;
  * the machine stack pointer at each OS call is recorded.
"""
import os
import re
import random
import sys

C, N, Z, I = 0x80, 0x40, 0x20, 0x10


class Stop(Exception):
    pass


class Violation(Exception):
    pass


class TMS7000:
    def __init__(self, mem):
        self.mem = mem
        self.pc = 0
        self.sp = 0
        self.st = 0
        self.cycles = 0
        self.icount = 0
        self.hooks = {}            # address -> fn(cpu) for illegal-op traps
        self.trap_handler = None   # fn(cpu, n) -> True if handled
        self.wr_guard = None       # fn(addr, val) for non-fast-path writes
        self.push_guard = None
        self.t = [self.op_illegal] * 256
        self.build()

    # ---------------------------------------------------------- helpers --
    def imm8(self):
        v = self.mem[self.pc]
        self.pc = (self.pc + 1) & 0xFFFF
        return v

    def imm16(self):
        m = self.mem
        p = self.pc
        v = m[p] << 8 | m[(p + 1) & 0xFFFF]
        self.pc = (p + 2) & 0xFFFF
        return v

    def wmem(self, a, v):
        if 0x2200 <= a < 0x4000:
            self.mem[a] = v
        elif a < 0x80:
            self.mem[a] = v
        else:
            self.wr_guard(a, v)

    def wreg(self, r, v):
        if r & 0x80:
            self.wr_guard(r, v)
        else:
            self.mem[r] = v

    def r16(self, r):
        m = self.mem
        return m[(r - 1) & 0xFF] << 8 | m[r]

    def w16(self, r, v):
        self.wreg((r - 1) & 0xFF, (v >> 8) & 0xFF)
        self.wreg(r, v & 0xFF)

    def push8(self, v):
        self.sp = (self.sp + 1) & 0xFF
        if self.sp >= 0x4B:
            self.push_guard(self.sp)
        self.mem[self.sp] = v

    def pull8(self):
        v = self.mem[self.sp]
        self.sp = (self.sp - 1) & 0xFF
        return v

    def push16(self, v):
        self.push8((v >> 8) & 0xFF)
        self.push8(v & 0xFF)

    def pull16(self):
        lo = self.pull8()
        return lo | self.pull8() << 8

    def set_cnz(self, t):
        self.st = (self.st & 0x1F) | ((t >> 1) & 0xC0) | (0 if t & 0xFF else Z)

    def set_nz(self, t):
        self.st = (self.st & 0x9F) | ((t >> 1) & 0x40) | (0 if t & 0xFF else Z)

    def set_c(self, x):
        self.st = (self.st & 0x7F) | ((x >> 1) & 0x80)

    # ------------------------------------------------------------- ops ---
    # each returns the value to write, or None for no write
    def op_mov(self, p1, p2):
        self.set_cnz(p2)
        return p2

    def op_and(self, p1, p2):
        t = p1 & p2
        self.set_cnz(t)
        return t

    def op_or(self, p1, p2):
        t = p1 | p2
        self.set_cnz(t)
        return t

    def op_xor(self, p1, p2):
        t = p1 ^ p2
        self.set_cnz(t)
        return t

    def op_add(self, p1, p2):
        t = p1 + p2
        self.set_cnz(t)
        return t & 0xFF

    def op_adc(self, p1, p2):
        t = p1 + p2 + (self.st >> 7 & 1)
        self.set_cnz(t)
        return t & 0xFF

    def op_sub(self, p1, p2):
        t = (p1 - p2) & 0xFFFF
        self.set_nz(t)
        self.set_c(~t)
        return t & 0xFF

    def op_sbb(self, p1, p2):
        t = (p1 - p2 - (0 if self.st & C else 1)) & 0xFFFF
        self.set_nz(t)
        self.set_c(~t)
        return t & 0xFF

    def op_cmp(self, p1, p2):
        t = (p1 - p2) & 0xFFFF
        self.set_nz(t)
        self.set_c(~t)
        return None

    def op_mpy(self, p1, p2):
        self.icount += 39
        t = p1 * p2
        self.set_cnz(t >> 8)
        self.mem[0] = t >> 8
        self.mem[1] = t & 0xFF
        return None

    def op_dac(self, p1, p2):
        self.icount += 2
        c = self.st >> 7 & 1
        h1, l1, h2, l2 = p1 >> 4, p1 & 15, p2 >> 4, p2 & 15
        d = 0 if (l1 + l2 + c) < 10 else 1
        if h1 + h2 == 9:
            d |= 2
        elif h1 + h2 > 9:
            d |= 4
        t = (p1 + p2 + c + (0x00, 0x06, 0x00, 0x66, 0x60, 0x66)[d]) & 0xFF
        self.set_cnz(t)
        if d > 2:
            self.st |= C
        return t

    def op_dsb(self, p1, p2):
        self.icount += 2
        c = 0 if self.st & C else 1
        h1, l1, h2, l2 = p1 >> 4, p1 & 15, p2 >> 4, p2 & 15
        d = 0 if (l1 - c) >= l2 else 1
        if h1 == h2:
            d |= 2
        elif h1 < h2:
            d |= 4
        t = (p1 - p2 - c - (0x00, 0x06, 0x00, 0x66, 0x60, 0x66)[d]) & 0xFF
        self.set_cnz(t)
        if d <= 2:
            self.st |= C
        return t

    def shortbranch(self, cond):
        self.icount += 2
        d = self.imm8()
        if cond:
            self.pc = (self.pc + (d - 256 if d & 0x80 else d)) & 0xFFFF
            self.icount += 2

    def op_btjo(self, p1, p2):
        t = p1 & p2
        self.set_cnz(t)
        self.shortbranch(t != 0)
        return None

    def op_btjz(self, p1, p2):
        t = ~p1 & p2 & 0xFF
        self.set_cnz(t)
        self.shortbranch(t != 0)
        return None

    # single operand
    def op_dec(self, p):
        t = (p - 1) & 0xFFFF
        self.set_nz(t)
        self.set_c(~t)
        return t & 0xFF

    def op_inc(self, p):
        t = p + 1
        self.set_cnz(t)
        return t & 0xFF

    def op_inv(self, p):
        t = ~p & 0xFF
        self.set_cnz(t)
        return t

    def op_clr(self, p):
        self.set_cnz(0)
        return 0

    def op_xchb(self, p):
        self.icount += 1
        t = self.mem[1]
        self.set_cnz(t)
        self.mem[1] = p
        return t

    def op_swap(self, p):
        self.icount += 3
        t = (p >> 4) | (p << 4)
        self.set_cnz(t)
        return t & 0xFF

    def op_djnz(self, p):
        t = (p - 1) & 0xFFFF
        self.shortbranch(t != 0)
        return t & 0xFF

    def op_rr(self, p):
        t = p >> 1 | p << 8 | (p << 7 & 0x80)
        self.set_cnz(t)
        return t & 0xFF

    def op_rrc(self, p):
        t = p >> 1 | p << 8 | (self.st >> 7 & 1) << 7
        self.set_cnz(t)
        return t & 0xFF

    def op_rl(self, p):
        t = p << 1 | p >> 7
        self.set_cnz(t)
        return t & 0xFF

    def op_rlc(self, p):
        t = p << 1 | (self.st >> 7 & 1)
        self.set_cnz(t)
        return t & 0xFF

    # ---------------------------------------------------------- build ----
    def build(self):
        t = self.t
        mem = self.mem
        alu = {2: self.op_mov, 3: self.op_and, 4: self.op_or, 5: self.op_xor,
               6: self.op_btjo, 7: self.op_btjz, 8: self.op_add, 9: self.op_adc,
               0xA: self.op_sub, 0xB: self.op_sbb, 0xC: self.op_mpy,
               0xD: self.op_cmp, 0xE: self.op_dac, 0xF: self.op_dsb}
        for x, f in alu.items():
            def r2a(op, f=f):
                self.icount += 8
                v = f(mem[0], mem[self.imm8()])
                if v is not None:
                    mem[0] = v
            def i2a(op, f=f):
                self.icount += 7
                v = f(mem[0], self.imm8())
                if v is not None:
                    mem[0] = v
            def r2b(op, f=f):
                self.icount += 8
                v = f(mem[1], mem[self.imm8()])
                if v is not None:
                    mem[1] = v
            def r2r(op, f=f):
                self.icount += 10
                p2 = mem[self.imm8()]
                r = self.imm8()
                v = f(mem[r], p2)
                if v is not None:
                    self.wreg(r, v)
            def i2b(op, f=f):
                self.icount += 7
                v = f(mem[1], self.imm8())
                if v is not None:
                    mem[1] = v
            def b2a(op, f=f):
                self.icount += 5
                v = f(mem[0], mem[1])
                if v is not None:
                    mem[0] = v
            def i2r(op, f=f):
                self.icount += 9
                p2 = self.imm8()
                r = self.imm8()
                v = f(mem[r], p2)
                if v is not None:
                    self.wreg(r, v)
            t[0x10 | x] = r2a
            t[0x20 | x] = i2a
            t[0x30 | x] = r2b
            t[0x40 | x] = r2r
            t[0x50 | x] = i2b
            t[0x60 | x] = b2a
            t[0x70 | x] = i2r
        # peripheral ops
        per = {2: self.op_mov, 3: self.op_and, 4: self.op_or, 5: self.op_xor,
               6: self.op_btjo, 7: self.op_btjz}
        for x, f in per.items():
            def a2p(op, f=f):
                self.icount += 10
                r = self.imm8()
                v = f(mem[0x100 + r], mem[0])
                if v is not None:
                    self.wr_guard(0x100 + r, v)
            def b2p(op, f=f):
                self.icount += 9
                r = self.imm8()
                v = f(mem[0x100 + r], mem[1])
                if v is not None:
                    self.wr_guard(0x100 + r, v)
            def i2p(op, f=f):
                self.icount += 11
                p2 = self.imm8()
                r = self.imm8()
                v = f(mem[0x100 + r], p2)
                if v is not None:
                    self.wr_guard(0x100 + r, v)
            t[0x80 | x] = a2p
            t[0x90 | x] = b2p
            t[0xA0 | x] = i2p

        def p2a(op):
            self.icount += 9
            self.wr_guard_read(0x100 + mem[self.pc])
            mem[0] = self.op_mov(0, mem[0x100 + self.imm8()])
        def p2b(op):
            self.icount += 8
            self.wr_guard_read(0x100 + mem[self.pc])
            mem[1] = self.op_mov(0, mem[0x100 + self.imm8()])
        t[0x80] = p2a
        t[0x91] = p2b

        # extended addressing
        def movd_dir(op):
            self.icount += 15
            v = self.imm16()
            self.w16(self.imm8(), v)
            self.set_cnz(v >> 8)
        def movd_ind(op):
            self.icount += 14
            v = self.r16(self.imm8())
            self.w16(self.imm8(), v)
            self.set_cnz(v >> 8)
        def movd_inx(op):
            self.icount += 17
            v = (self.imm16() + mem[1]) & 0xFFFF
            self.w16(self.imm8(), v)
            self.set_cnz(v >> 8)
        t[0x88], t[0x98], t[0xA8] = movd_dir, movd_ind, movd_inx

        def lda_dir(op):
            self.icount += 11
            v = mem[self.imm16()]
            mem[0] = v
            self.set_cnz(v)
        def lda_inx(op):
            self.icount += 13
            v = mem[(self.imm16() + mem[1]) & 0xFFFF]
            mem[0] = v
            self.set_cnz(v)
        def lda_ind(op):
            self.icount += 10
            v = mem[self.r16(self.imm8())]
            mem[0] = v
            self.set_cnz(v)
        t[0x8A], t[0xAA], t[0x9A] = lda_dir, lda_inx, lda_ind

        def sta_dir(op):
            self.icount += 11
            v = mem[0]
            self.wmem(self.imm16(), v)
            self.set_cnz(v)
        def sta_inx(op):
            self.icount += 13
            v = mem[0]
            self.wmem((self.imm16() + mem[1]) & 0xFFFF, v)
            self.set_cnz(v)
        def sta_ind(op):
            self.icount += 10
            v = mem[0]
            self.wmem(self.r16(self.imm8()), v)
            self.set_cnz(v)
        t[0x8B], t[0xAB], t[0x9B] = sta_dir, sta_inx, sta_ind

        def cmpa(v):
            tt = (mem[0] - v) & 0xFFFF
            self.set_nz(tt)
            self.set_c(~tt)
        def cmpa_dir(op):
            self.icount += 12
            cmpa(mem[self.imm16()])
        def cmpa_inx(op):
            self.icount += 14
            cmpa(mem[(self.imm16() + mem[1]) & 0xFFFF])
        def cmpa_ind(op):
            self.icount += 11
            cmpa(mem[self.r16(self.imm8())])
        t[0x8D], t[0xAD], t[0x9D] = cmpa_dir, cmpa_inx, cmpa_ind

        def br_dir(op):
            self.icount += 10
            self.pc = self.imm16()
        def br_inx(op):
            self.icount += 12
            self.pc = (self.imm16() + mem[1]) & 0xFFFF
        def br_ind(op):
            self.icount += 9
            self.pc = self.r16(self.imm8())
        t[0x8C], t[0xAC], t[0x9C] = br_dir, br_inx, br_ind

        def call_dir(op):
            self.icount += 14
            v = self.imm16()
            self.push16(self.pc)
            self.pc = v
        def call_inx(op):
            self.icount += 16
            v = (self.imm16() + mem[1]) & 0xFFFF
            self.push16(self.pc)
            self.pc = v
        def call_ind(op):
            self.icount += 13
            v = self.r16(self.imm8())
            self.push16(self.pc)
            self.pc = v
        t[0x8E], t[0xAE], t[0x9E] = call_dir, call_inx, call_ind

        # single-operand families
        single = {2: self.op_dec, 3: self.op_inc, 4: self.op_inv, 5: self.op_clr,
                  6: self.op_xchb, 7: self.op_swap, 0xA: self.op_djnz,
                  0xC: self.op_rr, 0xD: self.op_rrc, 0xE: self.op_rl, 0xF: self.op_rlc}
        for y, f in single.items():
            def am_a(op, f=f):
                self.icount += 5
                mem[0] = f(mem[0])
            def am_b(op, f=f):
                self.icount += 5
                mem[1] = f(mem[1])
            def am_r(op, f=f):
                self.icount += 7
                r = self.imm8()
                self.wreg(r, f(mem[r]))
            t[0xB0 | y] = am_a
            t[0xC0 | y] = am_b
            t[0xD0 | y] = am_r

        def tsta(op):            # B0: mov a,a
            self.icount += 6
            self.set_cnz(mem[0])
        def b1(op):              # undocumented mov b,a
            self.icount += 5
            mem[0] = self.op_mov(0, mem[1])
        def mov_a_b(op):         # C0
            self.icount += 6
            mem[1] = self.op_mov(0, mem[0])
        def tstb(op):            # C1
            self.icount += 6
            self.set_cnz(mem[1])
        def mov_a_r(op):         # D0
            self.icount += 8
            self.wreg(self.imm8(), self.op_mov(0, mem[0]))
        def mov_b_r(op):         # D1
            self.icount += 7
            self.wreg(self.imm8(), self.op_mov(0, mem[1]))
        t[0xB0], t[0xB1], t[0xC0], t[0xC1], t[0xD0], t[0xD1] = tsta, b1, mov_a_b, tstb, mov_a_r, mov_b_r

        def push_a(op):
            self.icount += 6
            self.push8(mem[0]); self.set_cnz(mem[0])
        def push_b(op):
            self.icount += 6
            self.push8(mem[1]); self.set_cnz(mem[1])
        def push_r(op):
            self.icount += 8
            v = mem[self.imm8()]
            self.push8(v); self.set_cnz(v)
        def pop_a(op):
            self.icount += 6
            v = self.pull8(); mem[0] = v; self.set_cnz(v)
        def pop_b(op):
            self.icount += 6
            v = self.pull8(); mem[1] = v; self.set_cnz(v)
        def pop_r(op):
            self.icount += 8
            v = self.pull8(); self.wreg(self.imm8(), v); self.set_cnz(v)
        t[0xB8], t[0xC8], t[0xD8], t[0xB9], t[0xC9], t[0xD9] = push_a, push_b, push_r, pop_a, pop_b, pop_r

        def decd_a(op):
            self.icount += 9
            v = (mem[0] << 8 | mem[1]) - 1
            mem[0] = (v >> 8) & 0xFF; mem[1] = v & 0xFF
            self.set_nz((v >> 8) & 0xFFFF)
            self.set_c(~(v >> 8))
        def decd_b(op):
            self.icount += 9
            v = (mem[0] << 8 | mem[1]) - 1       # B pair is A:B (r0:r1)
            mem[0] = (v >> 8) & 0xFF; mem[1] = v & 0xFF
            self.set_nz((v >> 8) & 0xFFFF)
            self.set_c(~(v >> 8))
        def decd_r(op):
            self.icount += 11
            r = self.imm8()
            v = self.r16(r) - 1
            self.w16(r, v & 0xFFFF)
            self.set_nz((v >> 8) & 0xFFFF)
            self.set_c(~(v >> 8))
        t[0xBB], t[0xCB], t[0xDB] = decd_a, decd_b, decd_r

        # jumps
        def jmp(op):
            self.icount += 3
            self.shortbranch(True)
        def jn(op):
            self.icount += 3
            self.shortbranch(self.st & N)
        def jz(op):
            self.icount += 3
            self.shortbranch(self.st & Z)
        def jc(op):
            self.icount += 3
            self.shortbranch(self.st & C)
        def jp(op):
            self.icount += 3
            self.shortbranch(not (self.st & (Z | N)))
        def jpz(op):
            self.icount += 3
            self.shortbranch(not (self.st & N))
        def jnz(op):
            self.icount += 3
            self.shortbranch(not (self.st & Z))
        def jnc(op):
            self.icount += 3
            self.shortbranch(not (self.st & C))
        t[0xE0:0xE8] = [jmp, jn, jz, jc, jp, jpz, jnz, jnc]

        def trap(op):
            n = 0xFF - op
            if self.trap_handler and self.trap_handler(self, n):
                return
            self.icount += 14
            self.push16(self.pc)
            v = ((op << 1) & 0xFF) | 0xFF00
            self.pc = mem[v] << 8 | mem[(v + 1) & 0xFFFF]
        for op in range(0xE8, 0x100):
            t[op] = trap

        # misc
        def nop(op): self.icount += 5
        def idle(op): self.icount += 6
        def eint(op):
            self.icount += 5
            self.st |= (N | Z | C | I)
        def dint(op):
            self.icount += 5
            self.st &= ~(N | Z | C | I) & 0xFF
        def setc(op):
            self.icount += 5
            self.st = (self.st & ~N & 0xFF) | C | Z
        def pop_st(op):
            self.icount += 6
            self.st = self.pull8() & 0xF0
        def stsp(op):
            self.icount += 6
            mem[1] = self.sp
        def rets(op):
            self.icount += 7
            self.pc = self.pull16()
        def reti(op):
            self.icount += 9
            self.pc = self.pull16()
            self.st = self.pull8() & 0xF0
        def ldsp(op):
            self.icount += 5
            self.sp = mem[1]
        def push_st(op):
            self.icount += 6
            self.push8(self.st)
        t[0x00], t[0x01], t[0x05], t[0x06], t[0x07] = nop, idle, eint, dint, setc
        t[0x08], t[0x09], t[0x0A], t[0x0B], t[0x0D], t[0x0E] = pop_st, stsp, rets, reti, ldsp, push_st

    def wr_guard_read(self, a):
        pass

    def op_illegal(self, op):
        a = (self.pc - 1) & 0xFFFF
        h = self.hooks.get(a)
        if h:
            h(self)
            return
        raise Violation('illegal opcode %02X at %04X' % (op, a))

    def step(self):
        op = self.mem[self.pc]
        self.pc = (self.pc + 1) & 0xFFFF
        self.t[op](op)


# --------------------------------------------------------------------------
# TI-74 model
# --------------------------------------------------------------------------
OS_INBUF = 0x203E              # the editor's line: 203Eh-208Dh, kept back to
OS_INLEN = 80                  # front (position 0 at 208Dh), as TI's ROM does
OS_LINE = OS_INBUF + OS_INLEN - 1
OS_FFLAGS = 0x2024
DISP = 31
HOOK_OP = 0x02                 # undefined opcode planted at modelled entries
KEY_ENTER = 0x0D
KEY_BREAK, KEY_OFF = 0xE7, 0xE6   # as asmtrm names them; the Snek74 ROM reading
                                  # had E6h as BREAK, so a cartridge takes both
OS_REG_OK = {76, 82, 83, 88, 89, 92, 117, 118}     # registers we may set for OS calls
CLOBBER = list(range(2, 32)) + [r for r in range(93, 128) if r not in (117, 118)]

# Keys a test can type by name, {UP} and the like, with the code KEYIN gives
# for each (measured from the ROM's tables) and the keys that make it.
KEY_TOKENS = {
    'UP': (0xE8, ('UP',)), 'DOWN': (0xE9, ('DOWN',)), 'LEFT': (0xFC, ('LEFT',)),
    'RIGHT': (0xFE, ('RIGHT',)), 'CLR': (0xFA, ('CLR',)), 'RUN': (0xBF, ('RUN',)),
    'DEL': (0xF6, ('SHIFT', '7')), 'INS': (0xF7, ('SHIFT', '8')),
    'HOME': (0xF8, ('CTL', 'UP')), 'ERASE': (0xF9, ('CTL', 'DOWN')),
    'FN UP': (0x96, ('FN', 'UP')), 'FN DOWN': (0x97, ('FN', 'DOWN')),
    'FN LEFT': (0x94, ('FN', 'LEFT')), 'FN RIGHT': (0x95, ('FN', 'RIGHT')),
    'FN CLR': (0xA0, ('FN', 'CLR')), '+/-': (0xC6, ('+/-',)),
}
for _c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
    KEY_TOKENS['FN ' + _c] = (0xA1 + ord(_c) - 65, ('FN', _c))
    KEY_TOKENS['CTL ' + _c] = (1 + ord(_c) - 65, ('CTL', _c))
for _c in '0123456789':
    KEY_TOKENS['FN ' + _c] = (0x80 + int(_c), ('FN', _c))
KEY_NAMES = {code: name for name, (code, _) in KEY_TOKENS.items()}
KEY_NAMES.update({0xE7: 'BREAK', 0xE6: 'OFF'})


def key_mark(k):
    """How a transcript shows the key that ended a line ('' for ENTER)."""
    if k == KEY_ENTER:
        return ''
    return ' {%s}' % KEY_NAMES.get(k, '%02Xh' % k)


def key_token(text, i):
    """A {NAME} key at text[i], as (name, length), or None."""
    if text[i] != '{':
        return None
    j = text.find('}', i)
    if j < 0 or text[i + 1:j] not in KEY_TOKENS:
        return None
    return text[i + 1:j], j + 1 - i


def fat_name(folder, name):
    """The name of the entry in folder that is name whatever its case, as
    on the FAT of a HEXTIr or a BackPack; name itself when there is none."""
    try:
        for n in os.listdir(folder):
            if n.upper() == name.upper():
                return n
    except OSError:
        pass
    return name


def bp_name_ok(name, limit=8):
    """Whether the Universal BackPack Drive's firmware takes a name to
    OPEN (V1.20 RC's check): at most limit + 4 characters; after the last
    dot, if there is one, at most three; before it, at most limit.  So
    ../LOGDEMO is refused (its "extension" is ./LOGDEMO) and DEMO/LOG is
    taken, from the drive's own directory."""
    if len(name) > limit + 4:
        return False
    p = name.rfind('.')
    if p < 0:
        return True
    ext = len(name) - p
    return ext < 5 and len(name) - ext <= limit


class DockDevices:
    """The devices on the DockBus, as seen from the bus: each command
    arrives as (device, command, unit, buffer length, data) and gets back
    (status, answer bytes), or (0xFF, b'') when no device answers.  Used
    by the TI74 model below (through its F045h model) and by ti74sys.py
    (through the wire-level DockBus)."""

    def __init__(self, files_dir):
        self.files_dir = files_dir
        self.units = {}                  # (device, unit) -> open file
        self.cwd = {}                    # drive -> its current directory, a list
        self.dialect = {}                # drive -> 'hextir' (the default) or 'backpack'
        self.absent = set()              # devices made to stay silent
        self.clock = [2026, 12, 14, 12, 0, 0]    # the clocks, which stand still
        self.cmd_log = []                # (drive, command) for each command taken
        self.bp_eol = b''                # what the BackPack puts after a record written
        self.bp_pad = b' '               # and pads each to the record length with
        self.bp_empty = False            # whether it keeps an empty record at all
        self.bp_past = 0                 # blocks of FFh it sends past the end of a file
        os.makedirs(files_dir, exist_ok=True)
        try:                             # 230.TIME sets the clock: YYYY,MM,DD,HH,MM,SS
            with open(os.path.join(files_dir, '230.TIME')) as h:
                self.clock = [int(x) for x in h.read().strip().split(',')]
        except (OSError, ValueError):
            pass

    # Modelled after TI's Intelligent Peripheral Bus specification (rev
    # 3.2, section 5).  The TI74 model's executor at F045h reads the PAB at
    # r117:r118 downward; PT-0 device, PT-1 command, PT-2 logical unit, PT-3/4 record
    # number, PT-5/6 buffer length (the most a device may send back), PT-7/8
    # data length, PT-9 status, PT-10/11 the buffer, also read downward.
    # OPEN's data is the record length wanted (2 bytes, low first), the
    # attribute byte and the options; the answer is the record length
    # accepted and the record position (2 bytes each).  Devices:
    #   1-8, 100-117   storage: host files "<dev>.<name>" in files_dir; a
    #                  directory is a host directory "<dev>.<name>", and a
    #                  path such as GAMES/LUNAR reaches into it.  A drive
    #                  behaves as the HEXTIr does (its firmware's drive.cpp
    #                  and catalog.cpp): OPEN with no name opens the command
    #                  channel, which takes cd, md, del (rmdir), rn old=new
    #                  and dev=n, store, separated by commas, and answers a
    #                  read with its version; "$" and a path or pattern opens
    #                  the catalogue, a record "  size",NAME,F (or D) a file.
    #                  dialect[dev] = 'backpack' makes it the BackPack drive
    #                  of the Soigeneris HEXBUS adapter instead, as the
    #                  Universal BackPack Drive's firmware has it (read in
    #                  V1.20 RC, tried with V1.37): no "$"; cd, md, rd,
    #                  rn old new, ls [dir] (which changes to dir; the
    #                  reads then give its entries, NAME,size,F), tm (the
    #                  reads give D,M,YYYY,H,M,S) and tmset D,M,YYYY,H,M,S
    #                  on the same line (_bp_line has the statuses).  A
    #                  file read from it comes
    #                  as the real drive sends it: the raw file in blocks of
    #                  the record length the OPEN asked for (128 if none),
    #                  CR and LF where they fall (measured on a BackPack in
    #                  2026: LINPUT gave 96, 128 and 32 characters for record
    #                  lengths 96, none and 32), the last block whole, FFh
    #                  after the end of the file (seen on a BackPack: a line
    #                  of full blocks after the file).  A record written is kept
    #                  as the real one keeps it: padded with spaces (bp_pad)
    #                  to the record length, nothing after it (bp_eol), and
    #                  an empty one not at all (bp_empty): records of 0, 127
    #                  and 128 characters made a file of 256 bytes, the 127
    #                  x's, a space and the 128 y's.  dialect[dev] = 'plain'
    #                  makes a drive with neither: no name is option error 1.
    #                  On the HEXTIr, unit 254 is for raw data, as TI's RWRAM
    #                  moves a RAM cartridge: a read sends the file's bytes as
    #                  they are, as many as the buffer holds, a write keeps
    #                  them, and VERIFY (12) compares them with the file.
    #   230            the HEXTIr's clock: a read gives YYYY,MM,DD,HH,MM,SS,
    #                  a write of the same (or YY) sets it.  The clock stands
    #                  still, so that what it shows can be checked.
    #   10-19 50-53    printers / parallel: output to "<dev>.OUT"
    #   20-27 70-73    serial / modem: lines of "<dev>.IN" in, "<dev>.OUT" out;
    #   200            a READ with nothing waiting answers 0 bytes
    #   22             a serial port with a loopback plug: what is written
    #                  comes back to be read
    #   23             a serial port that answers OPEN with record length 255
    #   anything else  absent: bus time-out (FFh)
    # Each OPEN (attribute byte and options), SET OPTIONS and BREAK of a
    # stream device is logged to "<dev>.OPT", and each command a drive's
    # command channel takes is kept in self.cmd_log; every PAB run is kept in
    # self.pab_log as (device, command, unit, buffer length, data length,
    # OPEN's attribute byte).
    STORAGE = set(range(1, 9)) | set(range(100, 118))
    STREAM = set(range(10, 28)) | set(range(50, 54)) | set(range(70, 74)) | {200}
    VERSION = b'0.9.4.0 [HEXTIr model]'

    def _path(self, dev, name):
        return os.path.join(self.files_dir, '%d.%s' % (dev, name))

    def _log(self, dev, ext, text):
        with open(self._path(dev, ext), 'a', newline='\n') as f:
            f.write(text + '\n')

    # ---------------------------------------------------------- drives --
    def _comps(self, dev, name):
        """A drive path as directory names from the root, or None."""
        name = name.strip()
        if not name or '\\' in name:
            return None
        comps = [] if name.startswith('/') else list(self.cwd.get(dev, []))
        for part in name.split('/'):
            if part in ('', '.'):
                continue
            if part == '..':
                if not comps:
                    return None              # a FAT root has no .. entry
                comps.pop()
                continue
            if part.startswith('.'):
                return None
            comps.append(part)
        return comps

    def _host(self, dev, comps):
        """The host path of a drive path.  A FAT drive matches names
        whatever their case, and a new name keeps the case it is given."""
        if not comps:
            return None
        path = os.path.join(self.files_dir, fat_name(self.files_dir, '%d.%s' % (dev, comps[0])))
        for c in comps[1:]:
            path = os.path.join(path, fat_name(path, c))
        return path

    def _listing(self, dev, comps):
        """[(name, size, is a directory)] of a directory, or None."""
        if comps:
            d = self._host(dev, comps)
            if not os.path.isdir(d):
                return None
            names = sorted(os.listdir(d))
            paths = [(n, os.path.join(d, n)) for n in names]
        else:
            pre = '%d.' % dev
            paths = [(n[len(pre):], os.path.join(self.files_dir, n))
                     for n in sorted(os.listdir(self.files_dir)) if n.startswith(pre)]
        out = []
        for n, path in paths:
            if n.startswith('.'):
                continue
            isdir = os.path.isdir(path)
            out.append((n, 0 if isdir else os.path.getsize(path), isdir))
        return out

    @staticmethod
    def _size5(n):
        """A size as the HEXTIr's catalogue gives it: five characters."""
        if n <= 99999:
            return '%5d' % n
        kb = n // 1024
        if len(str(kb)) + 2 <= 5:
            return ('%d.%d' % (kb, (n % 1024) * 10 // 1024)).rjust(5)
        return '?????'

    @staticmethod
    def _match(pattern, name):
        import fnmatch
        return fnmatch.fnmatchcase(name, pattern)

    def _catalog(self, dev, spec):
        """The HEXTIr's catalogue of "$" + spec, as records, or a status."""
        spec = spec.strip() or '*'
        if '/' in spec:
            d, pat = spec.rsplit('/', 1)
            d = d or '/'
        else:
            d, pat = '', spec
        comps = self._comps(dev, d) if d else list(self.cwd.get(dev, []))
        listing = None if comps is None else self._listing(dev, comps)
        if listing is None:
            return 3
        pat = pat or '*'
        return [('"%s",%s,%s' % (self._size5(sz), n, 'D' if isdir else 'F')).encode('latin1')
                for n, sz, isdir in listing if self._match(pat, n)]

    def _clock_text(self, backpack=False):
        y, mo, d, h, mi, sec = self.clock
        if backpack:
            return ('%d,%d,%d,%d,%d,%d' % (d, mo, y, h, mi, sec)).encode()
        return ('%04d,%02d,%02d,%02d,%02d,%02d' % (y, mo, d, h, mi, sec)).encode()

    def _set_clock(self, text, backpack=False):
        """As the HEXTIr's clk_write: six fields of digits, the year YY or
        from 2000, month 1-12, day 1-31 in any month (one past the month's
        end running into the next, as the HEXTIr's own clock has it): a
        status, 34 for a time it refuses."""
        import datetime
        parts = text.decode('latin1').split(',')
        if len(parts) != 6 or not all(p.strip().isdigit() for p in parts):
            return 34
        v = [int(p) for p in parts]
        if backpack:
            v = [v[2], v[1], v[0], v[3], v[4], v[5]]
        if v[0] < 100:
            v[0] += 2000
        elif v[0] < 2000:
            return 34                                     # as clock.cpp: YY, or 2000 on
        y, mo, d, h, mi, sec = v
        if not (1 <= mo <= 12 and 1 <= d <= 31 and h < 24 and mi < 60 and sec < 60):
            return 34
        t = datetime.datetime(y, mo, 1, h, mi, sec) + datetime.timedelta(days=d - 1)
        self.clock = [t.year, t.month, t.day, t.hour, t.minute, t.second]
        return 0

    def _command(self, dev, f, text):
        """Commands written to a drive's command channel: a status."""
        if self.dialect.get(dev) == 'backpack':
            self.cmd_log.append((dev, text.strip()))
            return self._bp_line(dev, f, text)
        for cmd in text.split(','):
            cmd = cmd.strip()
            if not cmd:
                continue
            self.cmd_log.append((dev, cmd))
            word, _, arg = cmd.partition(' ')
            word, arg = word.lower(), arg.strip()
            st = self._hx_command(dev, word, arg, cmd)
            if st:
                return st
        return 0

    def _hx_command(self, dev, word, arg, cmd):
        if word in ('cd', 'chdir'):
            c = self._comps(dev, arg) if arg else list(self.cwd.get(dev, []))
            if c is None or (c and not os.path.isdir(self._host(dev, c))):
                return 6
            self.cwd[dev] = c
            return 0
        if word in ('md', 'mkdir'):
            c = self._comps(dev, arg)
            if not c or os.path.exists(self._host(dev, c)):
                return 6
            try:
                os.mkdir(self._host(dev, c))
            except OSError:
                return 6
            return 0
        if word in ('del', 'delete', 'rmdir'):
            c = self._comps(dev, arg)
            if not c:
                return 6
            h = self._host(dev, c)
            try:
                if os.path.isdir(h):
                    os.rmdir(h)
                else:
                    os.remove(h)
            except OSError:
                return 6
            return 0
        if word in ('rn', 'rename', 'mv', 'move'):
            if '=' not in arg:
                return 1
            a, b = (x.strip() for x in arg.split('=', 1))
            ca, cb = self._comps(dev, a), self._comps(dev, b)
            if not ca or not cb:
                return 6
            ha, hb = self._host(dev, ca), self._host(dev, cb)
            if not os.path.exists(ha) or os.path.exists(hb) or not os.path.isdir(os.path.dirname(hb)):
                return 6
            os.rename(ha, hb)
            return 0
        low = cmd.lower().replace(' ', '')
        if low in ('st', 'store'):
            return 0
        if low.startswith(('de=', 'dev=')):
            n = low.split('=', 1)[1]
            return 0 if n.isdigit() and 100 <= int(n) <= 117 else 34
        return 1

    def _bp_line(self, dev, f, text):
        """A line to the BackPack's command channel, as the Universal
        BackPack Drive's firmware (V1.20 RC) takes it: the line in lower
        case, cut into words at spaces and commas; each command takes the
        words after it, and the next word starts the next command.  23 for
        a command that fails or lacks its word, 16 for tmset with fewer
        than its six numbers (it takes them on its own line), 11 for rd of
        a directory with files in it, 1 for ls of what will not open as a
        directory, 13 for a word that is no command.  ls with a directory
        changes to it, as cd does."""
        words = [w for w in re.split(r'[ ,]+', text.lower()) if w]
        if not words:
            return 23
        i = 0
        def word():
            nonlocal i
            if i >= len(words):
                return None
            i += 1
            return words[i - 1]
        while i < len(words):
            w = word()
            if w == 'cd':
                c = self._comps(dev, word() or '')
                if not c and c != []:
                    return 23
                if c and not os.path.isdir(self._host(dev, c)):
                    return 23
                self.cwd[dev] = c
            elif w == 'rn':
                a, b = word(), word()
                ca, cb = self._comps(dev, a or ''), self._comps(dev, b or '')
                if not ca or not cb:
                    return 23
                ha, hb = self._host(dev, ca), self._host(dev, cb)
                if not os.path.exists(ha) or os.path.exists(hb) \
                        or not os.path.isdir(os.path.dirname(hb)):
                    return 23
                os.rename(ha, hb)
            elif w == 'ls':
                a = word()
                if a is not None:
                    c = self._comps(dev, a)
                    if c is None or (c and not os.path.isdir(self._host(dev, c))):
                        return 23
                    self.cwd[dev] = c
                listing = self._listing(dev, list(self.cwd.get(dev, [])))
                if listing is None:
                    return 1
                f['answer'] = [('%s,%d,%s' % (n, sz, 'D' if isdir else 'F')).encode('latin1')
                               for n, sz, isdir in listing]
            elif w == 'md':
                c = self._comps(dev, word() or '')
                if not c or len(c[-1]) > 8 or os.path.exists(self._host(dev, c)) \
                        or not os.path.isdir(os.path.dirname(self._host(dev, c))):
                    return 23
                os.mkdir(self._host(dev, c))
            elif w == 'tm':
                f['answer'] = None           # the time, at every read
                f['time'] = True
            elif w == 'tmset':
                v = [word() for _ in range(6)]
                if None in v:
                    return 16
                self._set_clock(','.join(v).encode('latin1'), True)
            elif w == 'rd':
                c = self._comps(dev, word() or '')
                h = c and self._host(dev, c)
                if not h or not os.path.isdir(h):
                    return 23
                if os.listdir(h):
                    return 11
                os.rmdir(h)
            else:
                return 13
        return 0

    def _blocks(self, path, n):
        """The BackPack's reads: the raw file in blocks of n bytes, the last
        one filled out with FFh (as a real one sent the end of a file), and
        then bp_past blocks of FFh before the end of the file, if it is set."""
        try:
            with open(path, 'rb') as h:
                raw = h.read()
        except OSError:
            return []
        return [raw[i:i + n].ljust(n, b'\xff') for i in range(0, len(raw), n)] + \
            [b'\xff' * n] * self.bp_past

    def _storage(self, dev, cmd, lun, buflen, data, key, f):
        if cmd == 0:                                      # OPEN
            want = data[0] | data[1] << 8
            attr = data[2]
            mode = attr & 0xC0
            name = data[3:].decode('latin1').strip()
            bp = self.dialect.get(dev) == 'backpack'
            plain = self.dialect.get(dev) == 'plain'      # a drive with neither
            if not name and plain:
                return 1, b''
            if not name:                                  # the command channel
                f = {'mode': mode, 'reclen': 128, 'cmd': True, 'answer': [], 'recs': []}
                self.units[key] = f
                return 0, bytes([128, 0, 0, 0])
            if name.startswith('$') and not bp and not plain:   # the catalogue
                if mode != 0x40:
                    return 20, b''
                recs = self._catalog(dev, name[1:])
                if isinstance(recs, int):
                    return recs, b''
                self.units[key] = {'mode': mode, 'reclen': 30, 'recs': recs, 'catalog': True}
                return 0, bytes([30, 0, 0, 0])            # 1+5+1+1+16+4+1+1, as catalog.cpp
            if bp:                                        # the UBPD's firmware: an 8.3
                if not bp_name_ok(name):                  # name, or status 1, in its
                    return 1, b''                         # own directory (it puts the
                comps = self._comps(dev, name.lstrip('/'))  # directory before the name)
            else:
                comps = self._comps(dev, name)
            if not comps:
                return 1, b''
            path = self._host(dev, comps)
            if os.path.isdir(path) or not os.path.isdir(os.path.dirname(path)):
                return 3, b''
            recs = []
            if mode in (0x40, 0xC0):
                try:
                    with open(path, 'rb') as h:
                        recs = h.read().replace(b'\r\n', b'\n').replace(b'\r', b'\n').split(b'\n')
                    if recs and recs[-1] == b'':
                        recs.pop()
                except OSError:
                    if mode == 0x40:
                        return 3, b''
            if mode == 0x80:
                open(path, 'wb').close()
            f = {'mode': mode, 'reclen': want or 255, 'path': path, 'recs': recs, 'name': name}
            if lun == 254 and not bp and not plain:
                # unit 254, the HEXTIr's for raw data such as a cartridge's
                # RAM moved by TI's RWRAM: a read sends the file's next bytes,
                # as many as the buffer holds, a write keeps the bytes as they
                # come (CR LF after them in a DISPLAY file), and VERIFY
                # compares them with the file (drive.cpp: drv_read, drv_write
                # and drv_verify, LUN_RAW)
                f['raw254'] = True
                f['display'] = not attr & 0x08
                f['pos'] = 0
                f['data'] = b''
                if mode & 0x40 and os.path.isfile(path):
                    with open(path, 'rb') as h:
                        f['data'] = h.read()
            if lun == 0 and not bp and not plain:
                # BASIC's SAVE and OLD (unit 0): the program image as one
                # binary record, kept raw.  OLD's open asks for record length
                # 0 and is told the file's length; the read sends the file
                # whole (the HEXTIr's drive.cpp, drv_open and drv_read)
                f['program'] = True
                if mode == 0x40:
                    with open(path, 'rb') as h:
                        whole = h.read()
                    f['recs'] = [whole]
                    if not want:
                        f['reclen'] = len(whole)
            if bp:
                f['reclen'] = want or 128
                f['raw'] = self._blocks(path, f['reclen']) if mode in (0x40, 0xC0) else []
                f['recs'] = f['raw']
            self.units[key] = f
            n = f['reclen']
            return 0, bytes([n & 0xFF, n >> 8, 0, 0])
        if cmd == 6:                                      # DELETE by name
            comps = self._comps(dev, data.decode('latin1'))
            path = comps and self._host(dev, comps)
            if not path or not os.path.isfile(path):
                return 3, b''
            os.remove(path)
            return 0, b''
        if f is None:
            return (4, b'') if cmd in (1, 2, 3, 4, 5, 7) else (0x0D, b'')
        mode = f['mode']
        if cmd == 1:                                      # CLOSE
            del self.units[key]
            return 0, b''
        if f.get('cmd'):                                  # the command channel
            if cmd == 4:
                return self._command(dev, f, data.decode('latin1')), b''
            if cmd == 3:
                if f.get('time'):
                    return 0, self._clock_text(True)[:buflen]
                if self.dialect.get(dev) != 'backpack':
                    return 0, self.VERSION[:buflen]
                if not f['answer']:
                    return 7, b''
                return 0, f['answer'].pop(0)[:buflen]
            if cmd == 7:
                return 0, bytes([0x10 | 1 << 2 | 3])
            return 0x0D, b''
        if f.get('raw254') and cmd in (3, 4, 7, 12):
            return self._raw254(f, cmd, buflen, data)
        if cmd == 3:                                      # READ
            if not mode & 0x40:
                return 15, b''
            if not f['recs']:
                return 7, b''
            return 0, f['recs'].pop(0)[:buflen]
        if cmd == 4:                                      # WRITE
            if mode == 0x40:
                return 14, b''
            if len(data) > f['reclen']:
                return 8, b''
            with open(f['path'], 'ab') as h:
                if f.get('program'):
                    # the HEXTIr ends a DISPLAY record with CR LF unless it
                    # starts as a BASIC program does (drv_write): a SAVE of
                    # any other kind of program gets CR LF after it
                    head = (data[0] | data[1] << 8) & 0xFFDF if len(data) > 1 else 0
                    h.write(data if head in (0x380, 0x10F) else data + b'\r\n')
                elif 'raw' not in f:
                    h.write(data + b'\n')
                elif not data and not self.bp_empty:
                    pass
                elif self.bp_pad is not None:
                    h.write(data.ljust(f['reclen'] - len(self.bp_eol), self.bp_pad) + self.bp_eol)
                else:
                    h.write(data + self.bp_eol)
            return 0, b''
        if cmd == 7:                                      # RETURN STATUS
            io = {0x40: 1, 0x80: 2, 0xC0: 3, 0x00: 2}[mode]
            eof = 0x80 if (mode & 0x40 and not f['recs']) else 0
            return 0, bytes([eof | 0x10 | 1 << 2 | io])
        if cmd == 2 and not f.get('catalog'):             # DELETE the open file
            del self.units[key]
            os.remove(f['path'])
            return 0, b''
        if cmd == 5 and not f.get('catalog'):             # RESTORE
            if mode & 0x40 and 'raw' in f:
                f['recs'] = self._blocks(f['path'], f['reclen'])
            elif mode & 0x40:
                with open(f['path'], 'rb') as h:
                    recs = h.read().replace(b'\r\n', b'\n').split(b'\n')
                if recs and recs[-1] == b'':
                    recs.pop()
                f['recs'] = recs
            return 0, b''
        return 0x0D, b''

    @staticmethod
    def _raw254(f, cmd, buflen, data):
        """READ, WRITE, RETURN STATUS and VERIFY on the HEXTIr's unit 254."""
        mode = f['mode']
        if cmd == 3:                                      # READ: up to buflen bytes
            if not mode & 0x40:
                return 15, b''
            out = f['data'][f['pos']:f['pos'] + buflen]
            if not out:
                return 7, b''
            f['pos'] += len(out)
            return 0, out
        if cmd == 4:                                      # WRITE: the bytes as they come
            if mode == 0x40:
                return 14, b''
            with open(f['path'], 'ab') as h:
                h.write(data + (b'\r\n' if f['display'] else b''))
            return 0, b''
        if cmd == 12:                                     # VERIFY: the whole file, or
            if not mode & 0x40:                           #   status 12; a byte that
                return 15, b''                            #   differs is status 24
            if len(data) != len(f['data']):
                return 12, b''
            same = f['data'][f['pos']:f['pos'] + len(data)] == data
            f['pos'] += len(data)
            return (0 if same else 24), b''
        io = {0x40: 1, 0x80: 2, 0xC0: 3, 0x00: 2}[mode]   # RETURN STATUS
        eof = 0x80 if (mode & 0x40 and f['pos'] >= len(f['data'])) else 0
        return 0, bytes([eof | 0x10 | 1 << 2 | io])

    def _clock(self, cmd, buflen, data, key, f):
        if cmd == 0:
            mode = data[2] & 0xC0
            if f is not None:
                return 5, b''
            if not mode:
                return 2, b''                             # no appending to a clock
            self.units[key] = {'mode': mode}
            return 0, bytes([128, 0, 0, 0])
        if f is None:
            return (4, b'') if cmd in (1, 3, 4, 7) else (0x0D, b'')
        if cmd == 1:
            del self.units[key]
            return 0, b''
        if cmd == 3:
            if not f['mode'] & 0x40:
                return 2, b''
            return 0, self._clock_text()[:buflen]
        if cmd == 4:
            if not f['mode'] & 0x80:
                return 20, b''                            # not open for output
            st = self._set_clock(data)
            if not st:
                with open(self._path(230, 'TIME'), 'w') as h:
                    h.write('%04d,%02d,%02d,%02d,%02d,%02d\n' % tuple(self.clock))
            return st, b''
        if cmd == 7:
            return 0, bytes([0x10 | 2 << 2 | {0x40: 1, 0x80: 2, 0xC0: 3}[f['mode']]])
        return 0x0D, b''

    def bus(self, dev, cmd, lun, buflen, data, flags):
        """One command to one device: returns (status, answer bytes)."""
        if dev in self.absent or (dev not in self.STORAGE and dev not in self.STREAM
                                  and dev != 230):
            return 0xFF, b''
        key = (dev, lun)
        f = self.units.get(key)
        if cmd == 0 and len(data) < 3:
            return 1, b''
        if cmd == 0 and buflen < 4:
            return 0x0C, b''
        if cmd == 0 and data[2] & 0x10:
            return 2, b''
        if cmd == 0 and f is not None:
            return 5, b''
        if dev == 230:
            return self._clock(cmd, buflen, data, key, f)
        if dev in self.STORAGE:
            return self._storage(dev, cmd, lun, buflen, data, key, f)
        if cmd == 0:                                      # OPEN a port or a printer
            want = data[0] | data[1] << 8
            attr = data[2]
            opts = data[3:].decode('latin1')
            mode = attr & 0xC0
            f = {'mode': mode, 'reclen': want or 255, 'opts': opts}
            if mode == 0:
                return 19, b''                            # no append on a port
            self._log(dev, 'OPT', '%02X %s' % (attr, opts))
            inp = []
            try:
                with open(self._path(dev, 'IN'), 'rb') as h:
                    inp = h.read().replace(b'\r\n', b'\n').split(b'\n')
                if inp and inp[-1] == b'':
                    inp.pop()
            except OSError:
                pass
            f['in'] = inp
            if dev == 23:
                f['reclen'] = 255
            self.units[key] = f
            n = f['reclen']
            return 0, bytes([n & 0xFF, n >> 8, 0, 0])
        if f is None:
            return (4, b'') if cmd in (1, 2, 3, 4, 5, 7, 15, 16) else (0x0D, b'')
        mode = f['mode']
        if cmd == 1:                                      # CLOSE
            del self.units[key]
            return 0, b''
        if cmd == 3:                                      # READ
            if not mode & 0x40:
                return 21, b''
            if not f['in']:
                return 0, b''                             # nothing waiting
            rec = f['in'].pop(0)
            if len(rec) > buflen:
                f['in'].insert(0, rec[buflen:])
                rec = rec[:buflen]
            return 0, rec
        if cmd == 4:                                      # WRITE
            if mode == 0x40:
                return 20, b''
            if len(data) > f['reclen']:
                return 8, b''
            with open(self._path(dev, 'OUT'), 'ab') as h:
                h.write(data + b'\n')
            if dev == 22:
                f['in'].append(data)
            return 0, b''
        if cmd == 7:                                      # RETURN STATUS
            io = {0x40: 1, 0x80: 2, 0xC0: 3, 0x00: 2}[mode]
            kind = 0 if (10 <= dev <= 19 or 50 <= dev <= 53) else 2   # printers: display
            return 0, bytes([0x10 | kind << 2 | io, 0, 0])[:buflen]
        if cmd == 15:                                     # SET OPTIONS
            self._log(dev, 'OPT', 'SET %s' % data.decode('latin1'))
            return 0, b''
        if cmd == 16 and 20 <= dev <= 27:                 # TRANSMIT BREAK
            self._log(dev, 'OPT', 'BREAK')
            return 0, b''
        return 0x0D, b''


class TI74:
    def __init__(self, cart, files_dir='files', seed=1, strict=True, dwell=None,
                 cart_ram=False):
        """cart_ram: the slot holds RAM, which takes writes unless cart_wp
        is set (a RAM cartridge's write-protect switch)."""
        self.cart_ram = cart_ram
        self.cart_wp = False
        self.mem = bytearray(0x10000)
        self.mem[0x4000:0xC000] = b'\xff' * 0x8000
        self.mem[0x4000:0x4000 + len(cart)] = cart
        self.mem[0xC000:0x10000] = b'\xff' * 0x4000
        for r in range(0x2000, 0x4000):
            self.mem[r] = random.Random(seed + r).randrange(256) if seed else 0
        self.cpu = TMS7000(self.mem)
        self.cpu.wr_guard = self.wr_slow
        self.cpu.push_guard = self.push_violation
        self.cpu.trap_handler = self.trap
        self.mem[0xF045] = HOOK_OP
        self.cpu.hooks[0xF045] = self.pab_exec
        self.rng = random.Random(seed)
        self.strict = strict
        self.violations = []
        self.keys = []                   # list of (code, pollable)
        self.transcript = []
        self.disp = [' '] * DISP
        self.codes = [32] * DISP               # the same, as the codes written
        self.dirty = False
        self.cgram = bytearray(64)             # the display's own characters
        self.lcd_cg, self.lcd_ac = False, 0
        self.editing = False                   # the OS editor owns the display
        self.blanked = False                   # its line was blanked (0Bh) since the last ENTER
        self.max_sp_os = 0
        self.max_sp = 0
        self.os_calls = 0
        self.stopped = None
        self.files_dir = files_dir
        self.devices = DockDevices(files_dir)
        self.units = self.devices.units  # (device, unit) -> open file
        self.pab_log = []
        self.snap = None
        self.editor_flag_ok = True
        os.makedirs(files_dir, exist_ok=True)

    # ------------------------------------------------------------ guards --
    def violation(self, msg):
        msg = '%s (PC=%04X SP=%02X)' % (msg, self.cpu.pc, self.cpu.sp)
        self.violations.append(msg)
        if self.strict:
            raise Violation(msg)

    def push_violation(self, sp):
        self.violation('machine stack reached r%d' % sp)

    def lcd_write(self, a, v):
        """The HD44780 at 1000h (commands) and 1001h (data), as far as a
        program that defines characters or writes the display needs."""
        if a == 0x1000:
            if v & 0x80:
                self.lcd_cg, self.lcd_ac = False, v & 0x7F
            elif v & 0x40:
                self.lcd_cg, self.lcd_ac = True, v & 0x3F
            return
        if self.lcd_cg:
            self.cgram[self.lcd_ac] = v
            self.lcd_ac = (self.lcd_ac + 1) & 0x3F
            return
        col = self.lcd_ac if self.lcd_ac < 0x10 else self.lcd_ac - 0x40 + 16
        if 0 <= col < DISP:
            self.disp[col] = chr(v) if 32 <= v < 127 else '?'
            self.codes[col] = v
            self.dirty = True
        self.lcd_ac = (self.lcd_ac + 1) & 0x7F

    def wr_slow(self, a, v):
        if a in (0x1000, 0x1001):
            self.lcd_write(a, v)
            return
        if a < 0x100:
            self.violation('write to unmapped register %02X' % a)
        elif a < 0x200:
            self.violation('write to peripheral P%d' % (a - 0x100))
        elif 0x2000 <= a < 0x2200:
            if OS_INBUF <= a < OS_INBUF + OS_INLEN or a == OS_FFLAGS:
                self.mem[a] = v
            else:
                self.violation('write to OS RAM %04X' % a)
        elif self.cart_ram and 0x4000 <= a < 0xC000:
            if not self.cart_wp:
                self.mem[a] = v
        else:
            self.violation('write to %04X' % a)

    def snapshot(self):
        m = self.mem
        return (bytes(m[75:128]), bytes(m[0x2000:0x2200]))

    def check_snapshot(self):
        if self.snap is None:
            return
        regs, ram = self.snapshot()
        r0, ram0 = self.snap
        for i in range(53):
            r = 75 + i
            if regs[i] != r0[i] and r not in OS_REG_OK:
                self.violation('cartridge changed OS register r%d' % r)
        for i in range(0x200):
            a = 0x2000 + i
            if ram[i] != ram0[i] and not (OS_INBUF <= a < OS_INBUF + OS_INLEN or a == OS_FFLAGS):
                self.violation('cartridge changed OS RAM %04X' % a)

    def os_enter(self):
        self.os_calls += 1
        sp = self.cpu.sp
        if sp > self.max_sp_os:
            self.max_sp_os = sp
        self.check_snapshot()

    def os_leave(self):
        for r in CLOBBER:
            self.mem[r] = self.rng.randrange(256)
        self.snap = self.snapshot()

    # ----------------------------------------------------------- display --
    def flush_frame(self, mark=''):
        if self.dirty:
            self.transcript.append(''.join(self.disp).rstrip() + mark)
            self.dirty = False

    def output(self):
        """Displayed text: one entry per display frame."""
        return [l for l in self.transcript if not l.startswith('> ')]

    # -------------------------------------------------------------- keys --
    def type(self, text):
        """Queue keystrokes.  Lines end with ENTER.  {BREAK} queues a
        BREAK that a poll can see, {OFF} the OFF key (which the TI-74
        reports as a key), {KEY:c} a pollable key."""
        i = 0
        while i < len(text):
            if text.startswith('{BREAK}', i):
                self.keys.append((KEY_BREAK, True)); i += 7; continue
            if text.startswith('{OFF}', i):
                self.keys.append((KEY_OFF, True)); i += 5; continue
            if text.startswith('{KEY:', i):
                self.keys.append((ord(text[i + 5]), True)); i += 7; continue
            if text.startswith('{ENTER}', i):
                self.keys.append((KEY_ENTER, False)); i += 7; continue
            tok = key_token(text, i)
            if tok:
                self.keys.append((KEY_TOKENS[tok[0]][0], False)); i += tok[1]; continue
            ch = text[i]
            self.keys.append((KEY_ENTER if ch == '\n' else ord(ch), False))
            i += 1

    def next_key(self):
        if not self.keys:
            raise Stop('input exhausted')
        return self.keys.pop(0)[0]

    # ---------------------------------------------------------- OS calls --
    def trap(self, cpu, n):
        if n not in (20, 21):
            self.violation('unexpected TRAP %d' % n)
            return True
        fn = self.mem[cpu.pc]
        cpu.pc = (cpu.pc + 1) & 0xFFFF
        cpu.icount += 40
        self.os_enter()
        m = self.mem
        if n == 21:
            if fn == 0x16:
                self.flush_frame()
                raise Stop('BYE')
            if fn == 0x1D:
                self.flush_frame()
                raise Stop('OFF')
            self.violation('unmodelled OS jump %02X' % fn)
            return True
        if fn == 0x02:                          # line editor, one key
            if not self.blanked:
                self.violation('editor called without blanking the buffer first')
            self.editing = True
            if (m[76] & 0x88) != 0x08:
                self.editor_flag_ok = False
            k = self.next_key()
            self.line_key(k)
            m[92] = k
        elif fn == 0x04:                        # wait for a key
            self.flush_frame(' [key]')
            m[92] = self.next_key()
        elif fn == 0x13:                        # poll, as asmtrm uses it on
            if self.keys and self.keys[0][1]:   # real TI-74s: B = 0 and the
                m[92] = self.keys.pop(0)[0]     # key in r92 for a key just
                m[1] = 0x00                     # pressed; otherwise B <> 0
            else:                               # and r92 means nothing (here
                m[1] = 0xFF                     # it gets a random value)
                m[92] = self.rng.choice((KEY_BREAK, KEY_OFF, KEY_ENTER, 0x41,
                                         self.rng.randrange(256)))
        elif fn == 0x0B:                        # blank the input buffer
            m[OS_INBUF:OS_INBUF + OS_INLEN] = b' ' * OS_INLEN
            self.editing = self.blanked = True
        elif fn == 0x12:                        # put char at cursor
            c = m[83]
            if not self.editing:
                if c < DISP:
                    self.disp[c] = chr(m[92]) if 32 <= m[92] < 127 else '?'
                    self.codes[c] = m[92]
                    self.dirty = True
                else:
                    self.violation('display write past column 31')
            if c < DISP - 1:                    # the ROM stops at column 30
                m[83] = c + 1
        elif fn == 0x17:                        # clear display: the ROM does it
            self.flush_frame()                  # with 31 calls of 12h, so r83
            self.disp = [' '] * DISP            # ends at 30 (cursor at 0)
            self.codes = [32] * DISP
            m[83] = DISP - 1
            m[92] = 0x20
        elif fn == 0x1A:
            pass
        elif fn in (0x18, 0x19):                # cursor on, off
            pass
        elif fn == 0x0A:                        # 31 characters of a back-to-
            a = m[88] << 8 | m[89]              # front buffer from r88:r89
            if not self.editing:                # (the editor's own line shows
                self.flush_frame()              # in the transcript as "> line")
                self.disp = [chr(m[a - i]) if 32 <= m[a - i] < 127 else '?' for i in range(DISP)]
                self.codes = [m[a - i] for i in range(DISP)]
                self.dirty = True
            a -= DISP
            m[88], m[89] = a >> 8 & 0xFF, a & 0xFF
        elif fn == 0x0F:                        # BASIC's memory as after NEW ALL:
            pass                                # 2000h-21FFh, top 10 bytes of RAM
        elif fn == 0x1F:                        # CHKBRK: B = FFh while BREAK is
            if self.keys and self.keys[0] == (KEY_BREAK, True):    # down: a
                self.keys.pop(0)                # {BREAK} waiting is taken as
                m[1] = 0xFF                     # one held at this moment
            else:
                m[1] = 0x00
        else:
            self.violation('unmodelled OS function %02X' % fn)
        self.os_leave()
        return True

    def line_key(self, k):
        """One key for the line editor (02h).  The ROM's editor keeps the
        line back to front, position r82 + r83 under the cursor, and returns
        only for a key it does not handle itself: ENTER, BREAK, OFF, the up
        and down arrows, RUN, control codes and the codes from 80h up apart
        from its editing keys (F6h-FEh).  Here it returns after every key, as
        the kernel and the libraries loop until one of those comes."""
        m = self.mem
        pos = lambda: min(m[82] + m[83], OS_INLEN - 1)
        if 0x20 <= k < 0x7F:
            p = pos()
            if m[76] & 1:                       # INS: open a gap first
                for q in range(OS_INLEN - 1, p, -1):
                    m[OS_LINE - q] = m[OS_LINE - q + 1]
            m[OS_LINE - p] = k
            if p < OS_INLEN - 1:
                m[83] += 1
                if m[83] > DISP - 1:
                    m[82] += m[83] - (DISP - 1)
                    m[83] = DISP - 1
            return
        m[76] &= 0xFE                           # other keys end insert mode
        if k == 0xF7:
            m[76] |= 1
        elif k == 0xF6:                         # DEL
            p = pos()
            for q in range(p, OS_INLEN - 1):
                m[OS_LINE - q] = m[OS_LINE - q - 1]
            m[OS_LINE - (OS_INLEN - 1)] = 0x20
        elif k == 0xFA:                         # CLR
            m[OS_INBUF:OS_INBUF + OS_INLEN] = b' ' * OS_INLEN
            m[82] = m[83] = 0
        elif k == 0xF8:                         # CTL UP: to the start
            m[82] = m[83] = 0
        elif k == 0xF9:                         # CTL DOWN: erase to the end
            for q in range(pos(), OS_INLEN):
                m[OS_LINE - q] = 0x20
        elif k == 0xFC:
            if m[83]:
                m[83] -= 1
            elif m[82]:
                m[82] -= 1
        elif k == 0xFE:
            if pos() < OS_INLEN - 1:
                m[83] += 1
                if m[83] > DISP - 1:
                    m[82] += 1
                    m[83] = DISP - 1
        elif k in (0xFB, 0xFD):
            pass
        else:                                   # a key the editor returns
            line = bytes(m[OS_LINE - i] for i in range(OS_INLEN)).decode('latin1').rstrip()
            self.transcript.append('> ' + line + key_mark(k))
            self.editing = False
            if k in (KEY_ENTER, KEY_BREAK, KEY_OFF):
                self.blanked = False
            m[88], m[89] = OS_LINE >> 8, OS_LINE & 0xFF

    def bus(self, dev, cmd, lun, buflen, data, flags=None):
        return self.devices.bus(dev, cmd, lun, buflen, data, flags)

    def pab_exec(self, cpu):
        self.os_enter()
        m = self.mem
        PT = m[117] << 8 | m[118]
        rd = lambda i: m[PT - i]
        dev, cmd, lun = rd(0), rd(1), rd(2)
        buflen = rd(6) << 8 | rd(5)
        dlen = rd(8) << 8 | rd(7)
        FT = rd(11) << 8 | rd(10)
        data = bytes(m[FT - i] for i in range(dlen))
        self.pab_log.append((dev, cmd, lun, buflen, dlen, data[2] if cmd == 0 and dlen > 2 else None))
        if cmd == 0 and m[OS_FFLAGS]:
            status, ans = 5, b''          # the OS keeps one file's flags
        else:
            status, ans = self.bus(dev, cmd, lun, buflen, data, rd(12))
        if len(ans) > buflen:
            status, ans = 0xFF, b''       # more than the buffer: the OS aborts
        for i, ch in enumerate(ans):
            if 0xC000 > FT - i >= 0x4000 and (not self.cart_ram or self.cart_wp):
                continue                  # the slot's ROM, or its RAM protected
            m[FT - i] = ch
        m[PT - 8] = len(ans) >> 8
        m[PT - 7] = len(ans) & 0xFF
        if cmd == 0 and status == 0:
            m[OS_FFLAGS] = rd(12) & 0xFC or 0x04
        elif cmd in (1, 2) and status == 0:
            m[OS_FFLAGS] = 0
        m[PT - 9] = status
        m[117] = (PT - 9) >> 8
        m[118] = (PT - 9) & 0xFF
        m[0] = status
        cpu.set_cnz(status)
        cpu.icount += 2000
        self.os_leave()
        cpu.pc = cpu.pull16()                             # RETS

    # -------------------------------------------------------------- run --
    def enter(self, addr, sp=0x03):
        """Enter the cartridge as RUN "keyword" does on the real TI-74
        (read from the ROM and checked in ti74sys.py): SP = 03h,
        interrupts disabled, system ROM bank 2 selected."""
        cpu = self.cpu
        cpu.sp = sp
        cpu.pc = addr
        cpu.st = 0
        self.editing = self.blanked = False
        self.dirty = False
        self.disp = [' '] * DISP
        self.codes = [32] * DISP
        self.snap = self.snapshot()

    def run(self, max_cycles=200_000_000, trace=None):
        cpu = self.cpu
        step = cpu.step
        try:
            while cpu.icount < max_cycles:
                if trace:
                    trace(cpu)
                step()
                if cpu.sp > self.max_sp:
                    self.max_sp = cpu.sp
            self.stopped = 'cycle limit'
        except Stop as s:
            self.stopped = str(s)
        except Violation as v:
            self.stopped = 'VIOLATION: %s' % v
        self.flush_frame()
        return self.stopped


def load_symbols(path):
    import json
    with open(path) as f:
        d = json.load(f)
    return d['symbols'], {int(k, 16): v for k, v in d.get('srcmap', {}).items()}


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description='Run a TI-74 cartridge image with keyboard input')
    ap.add_argument('cart')
    ap.add_argument('symbols')
    ap.add_argument('--entry', default='cart_entry')
    ap.add_argument('--input', help='file of keystrokes (lines)')
    ap.add_argument('--files', default='files')
    a = ap.parse_args()
    syms, _ = load_symbols(a.symbols)
    t = TI74(open(a.cart, 'rb').read(), files_dir=a.files)
    if a.input:
        t.type(open(a.input).read())
    t.enter(syms[a.entry])
    r = t.run()
    print('\n'.join(t.transcript))
    print('-- stopped: %s; %d cycles; max SP at OS calls r%d; max SP r%d' % (r, t.cpu.icount, t.max_sp_os, t.max_sp))
