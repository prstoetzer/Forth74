#!/usr/bin/env python3
"""Sanity tests of the emulator core against hand-computed TMS7000 results."""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import tms7asm
import tms7emu

SRC = r"""
        org 4000h
start:  mov %1Fh,b
        ldsp
        ; 16-bit add 1234h + 0F0F0h -> 0324h carry 1
        movd %1234h,r21
        movd %0F0F0h,r23
        mov %0,r40
        add r23,r21
        adc r22,r20
        jnc t1
        mov %1,r40
t1:     ; multiply 0C8h * 0FAh = 0C350h
        mov %0C8h,a
        mpy %0FAh,a          ; A:B = result
        mov a,r41
        mov b,r42
        ; cmp: 5 vs 7 -> C clear (5<7), Z clear
        mov %5,a
        cmp %7,a
        clr r43
        jc t2
        inc r43              ; r43 = 1 if 5 < 7 seen as no-carry
t2:     cmp %5,a
        jnz t3
        inc r43              ; r43 = 2 if equal sets Z
t3:     ; djnz loop sums 1..10
        mov %10,r44
        clr r45
t4:     add r44,r45
        djnz r44,t4          ; r45 = 55
        ; rotate through carry
        mov %81h,a
        clrc
        rlc a                ; a = 02, C = 1
        push st
        mov a,r46            ; (mov clears C)
        pop st
        rlc a                ; a = 05, C = 0
        mov a,r47
        ; sub with borrow chain: 0100h - 0001h = 00FFh
        movd %0100h,r49
        sub %1,r49
        sbb %0,r48
        ; decd: 0001 -> 0000, carry set (no borrow)
        movd %0001h,r51
        mov %0,r52
        decd r51
        jnc t5
        mov %1,r52
t5:     ; indirect store/load through a pair
        movd %2300h,r55
        mov %0A5h,a
        sta *r55
        clr a
        lda *r55
        mov a,r56
        ; call/rets and push/pop
        call @sub1
        mov a,r57
        ; incd pseudo across a page
        movd %23FFh,r59
        incd r59
        ; btjz: jump when any mask bit is clear
        mov %0F0h,a
        clr r60
        btjz %0Fh,a,t6
        inc r60
t6:     btjo %80h,a,t7
        inc r60
t7:     ; decimal add and subtract (BCD), the float engine's mainstay;
        ; r62 counts carries out (C set): 0 + 1 + 1 + 0 + 1 + 1 + 0 = 4
        clr r62
        mov %45h,a           ; 45 + 38 = 83, no carry
        dac %38h,a
        jnc d1
        inc r62
d1:     mov a,r61
        mov %58h,a           ; 58 + 47 + carry in = 06, carry
        setc
        dac %47h,a
        jnc d2
        inc r62
d2:     mov a,r63
        mov %99h,a           ; 99 + 01 = 00, carry
        dac %1,a
        jnc d3
        inc r62
d3:     mov a,r64
        mov %10h,a           ; 10 - 20 = 90, borrow (C clear)
        setc
        dsb %20h,a
        jnc d4
        inc r62
d4:     mov a,r65
        mov %83h,a           ; 83 - 38 = 45, no borrow (C set)
        setc
        dsb %38h,a
        jnc d5
        inc r62
d5:     mov a,r66
        mov %50h,a           ; 50 - 20 - borrow in = 29, no borrow
        dsb %20h,a
        jnc d6
        inc r62
d6:     mov a,r67
        movd %1999h,r69      ; 1999 + 0001 = 2000 across two bytes
        movd %0001h,r71
        clrc
        dac r71,r69
        dac r70,r68
        jnc d7
        inc r62
d7:     trap 21
        db 16h
sub1:   push r56
        pop a
        inc a
        rets
"""

fd, path = tempfile.mkstemp(suffix='.asm')
with os.fdopen(fd, 'w') as f:
    f.write(SRC)
asm = tms7asm.Assembler()
asm.read(path)
asm.assemble()
os.unlink(path)
img = asm.image(0x4000, 0x4200)
t = tms7emu.TI74(bytes(img), seed=0)
t.cpu.pc = 0x4000
t.cpu.st = 0
t.snap = t.snapshot()
r = t.run(max_cycles=100000)
m = t.mem
checks = [
    ('16-bit add', m[20] << 8 | m[21], 0x0324), ('add carry', m[40], 1),
    ('mpy', m[41] << 8 | m[42], 0xC8 * 0xFA),
    ('cmp flags', m[43], 2), ('djnz sum', m[45], 55),
    ('rlc 1', m[46], 0x02), ('rlc 2', m[47], 0x05),
    ('sub/sbb', m[48] << 8 | m[49], 0x00FF), ('decd', m[50] << 8 | m[51], 0), ('decd carry', m[52], 1),
    ('indirect', m[56], 0xA5), ('call/push/pop', m[57], 0xA6), ('incd', m[58] << 8 | m[59], 0x2400),
    ('btjz/btjo', m[60], 0),
    ('dac', m[61], 0x83), ('dac carry in', m[63], 0x06), ('dac 99+1', m[64], 0x00),
    ('dsb borrow', m[65], 0x90), ('dsb', m[66], 0x45), ('dsb borrow in', m[67], 0x29),
    ('dac 16-bit', m[68] << 8 | m[69], 0x2000), ('decimal carries', m[62], 4),
]
bad = 0
for name, got, exp in checks:
    if got != exp:
        bad += 1
        print('FAIL %-14s got %04X expected %04X' % (name, got, exp))
print('stopped: %s; %d checks, %d failures' % (r, len(checks), bad))
sys.exit(1 if bad or r != 'BYE' else 0)
