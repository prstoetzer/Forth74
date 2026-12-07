#!/usr/bin/env python3
"""Cross-check tms7asm.py against the MAME-derived disassembler: every
instruction form is assembled and the disassembly compared with the text
MAME would print."""
import os
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
import tms7asm
import tms7dis

random.seed(7)
ALU = ['MOV', 'AND', 'OR', 'XOR', 'ADD', 'ADC', 'SUB', 'SBB', 'MPY', 'CMP', 'DAC', 'DSB']
cases = []          # (source line, expected disassembly or callable(addr))
for op in ALU:
    r1, r2, v = random.randint(2, 127), random.randint(2, 127), random.randint(0, 255)
    lo = op.lower()
    if op == 'MOV':
        cases += [('mov a,b', 'MOV A,B'), ('mov b,a', 'MOV B,A'),
                  ('mov a,r%d' % r1, 'MOV A,R%d' % r1), ('mov b,r%d' % r1, 'MOV B,R%d' % r1)]
    else:
        cases.append(('%s b,a' % lo, '%s B,A' % op))
    cases += [('%s r%d,a' % (lo, r1), '%s R%d,A' % (op, r1)),
              ('%s %%%d,a' % (lo, v), '%s %%>%X,A' % (op, v)),
              ('%s r%d,b' % (lo, r1), '%s R%d,B' % (op, r1)),
              ('%s %%%d,b' % (lo, v), '%s %%>%X,B' % (op, v)),
              ('%s r%d,r%d' % (lo, r1, r2), '%s R%d,R%d' % (op, r1, r2)),
              ('%s %%%d,r%d' % (lo, v, r2), '%s %%>%X,R%d' % (op, v, r2))]
for op in ('BTJO', 'BTJZ'):
    lo = op.lower()
    r1, r2, v = random.randint(2, 127), random.randint(2, 127), random.randint(0, 255)
    cases += [('%s b,a,tgt' % lo, '%s B,A,>TGT' % op),
              ('%s r%d,a,tgt' % (lo, r1), '%s R%d,A,>TGT' % (op, r1)),
              ('%s r%d,b,tgt' % (lo, r1), '%s R%d,B,>TGT' % (op, r1)),
              ('%s r%d,r%d,tgt' % (lo, r1, r2), '%s R%d,R%d,>TGT' % (op, r1, r2)),
              ('%s %%%d,a,tgt' % (lo, v), '%s %%>%X,A,>TGT' % (op, v)),
              ('%s %%%d,b,tgt' % (lo, v), '%s %%>%X,B,>TGT' % (op, v)),
              ('%s %%%d,r%d,tgt' % (lo, v, r2), '%s %%>%X,R%d,>TGT' % (op, v, r2))]
for op in ('MOVP', 'ANDP', 'ORP', 'XORP'):
    lo = op.lower()
    p, v = random.randint(0, 40), random.randint(0, 255)
    cases += [('%s a,p%d' % (lo, p), '%s A,P%d' % (op, p)),
              ('%s b,p%d' % (lo, p), '%s B,P%d' % (op, p)),
              ('%s %%%d,p%d' % (lo, v, p), '%s %%>%02X,P%d' % (op, v, p))]
cases += [('movp p4,a', 'MOVP P4,A'), ('movp p6,b', 'MOVP P6,B')]
for op in ('BTJOP', 'BTJZP'):
    lo = op.lower()
    cases += [('%s a,p5,tgt' % lo, '%s A,P5,>TGT' % op), ('%s b,p5,tgt' % lo, '%s B,P5,>TGT' % op),
              ('%s %%33,p5,tgt' % lo, '%s %%>21,P5,>TGT' % op)]
for op in ('LDA', 'STA', 'CMPA'):
    lo = op.lower()
    cases += [('%s @1234h' % lo, '%s @>1234' % op), ('%s *r9' % lo, '%s *R9' % op),
              ('%s @0ABCDh(b)' % lo, '%s @>ABCD(B)' % op)]
for op in ('BR', 'CALL'):
    lo = op.lower()
    cases += [('%s @1234h' % lo, '%s >1234' % op), ('%s *r9' % lo, '%s *R9' % op),
              ('%s @0ABCDh(b)' % lo, '%s @>ABCD(B)' % op)]
cases += [('movd %1234h,r5', 'MOVD %>1234,R5'), ('movd r5,r7', 'MOVD R5,R7'),
          ('movd %0BEEFh(b),r9', 'MOVD %>BEEF(B),R9')]
SINGLE = ['DEC', 'INC', 'INV', 'CLR', 'XCHB', 'SWAP', 'PUSH', 'POP', 'DECD', 'RR', 'RRC', 'RL', 'RLC']
for op in SINGLE:
    lo = op.lower()
    r = random.randint(2, 127)
    cases += [('%s a' % lo, '%s A' % op), ('%s b' % lo, '%s B' % op), ('%s r%d' % (lo, r), '%s R%d' % (op, r))]
cases += [('djnz a,tgt', 'DJNZ A,>TGT'), ('djnz b,tgt', 'DJNZ B,>TGT'), ('djnz r17,tgt', 'DJNZ R17,>TGT'),
          ('push st', 'PUSH ST'), ('pop st', 'POP ST')]
for m, e in [('jmp', 'JMP'), ('jn', 'JN'), ('jz', 'JEQ'), ('jc', 'JHS'), ('jp', 'JP'), ('jpz', 'JPZ'),
             ('jnz', 'JNZ'), ('jnc', 'JL'), ('jeq', 'JEQ'), ('jhs', 'JHS'), ('jl', 'JL')]:
    cases.append(('%s tgt' % m, '%s >TGT' % e))
for n in range(24):
    cases.append(('trap %d' % n, 'TRAP %d' % n))
for m, e in [('nop', 'NOP'), ('idle', 'IDLE'), ('eint', 'EINT'), ('dint', 'DINT'), ('setc', 'SETC'),
             ('stsp', 'STSP'), ('rets', 'RETS'), ('reti', 'RETI'), ('ldsp', 'LDSP'), ('clrc', 'CLRC'),
             ('tsta', 'CLRC'), ('tstb', 'TSTB')]:
    cases.append((m, e))
cases.append(('incd r9', ['INC R9', 'ADC %>0,R8']))

src = ['        org 4000h']
for i, (s, _) in enumerate(cases):
    if 'tgt' in s:
        src.append('l%d:     %s' % (i, s.replace('tgt', 't%d' % i)))
        src.append('t%d:     nop' % i)
    else:
        src.append('l%d:     %s' % (i, s))
src.append('tgt:    nop')
fd, path = tempfile.mkstemp(suffix='.asm')
with os.fdopen(fd, 'w') as f:
    f.write('\n'.join(src) + '\n')
asm = tms7asm.Assembler()
asm.read(path)
asm.assemble()
os.unlink(path)
img = asm.image(0x4000, 0x4000 + 4096)
tgt = asm.labels['tgt']
bad = 0
for i, (s, exp) in enumerate(cases):
    a = asm.labels['l%d' % i]
    exps = exp if isinstance(exp, list) else [exp]
    pc = a
    for e in exps:
        text, n = tms7dis.dis1(lambda x: img[x - 0x4000], pc)
        if 'tgt' in s:
            e = e.replace('>TGT', '>%04X' % asm.labels['t%d' % i])
        if text != e:
            bad += 1
            print('MISMATCH %-24s expected %-24s got %s' % (s, e, text))
        pc += n
    nxt = asm.labels['t%d' % i] if 'tgt' in s else (asm.labels['l%d' % (i + 1)] if i + 1 < len(cases) else tgt)
    if pc != nxt:
        bad += 1
        print('LENGTH %s: disassembled to %04X, next statement at %04X' % (s, pc, nxt))

# relaxation: far jumps become BR / inverted jump + BR and still reach the target
src = ['        org 4000h', 'start:  jz far', '        jp far', '        jmp far', '        jnc near',
       'near:   nop', '        ds 300', 'far:    jmp start']
fd, path = tempfile.mkstemp(suffix='.asm')
with os.fdopen(fd, 'w') as f:
    f.write('\n'.join(src) + '\n')
asm2 = tms7asm.Assembler()
asm2.read(path)
asm2.assemble()
os.unlink(path)
img2 = asm2.image(0x4000, 0x4400)
listing = tms7dis.disasm(img2, 0x4000, 0x4000, 18)
expect = ['JNZ', 'BR', 'JEQ', 'JN', 'BR', 'BR', 'JL', 'NOP']
got = [l.split(None, 1)[1].split('  ')[-1].split()[0] if True else '' for l in listing.split('\n')]
words = [l[18:].split()[0] for l in listing.split('\n')]
if words[:8] != expect:
    bad += 1
    print('relaxation mismatch:\n' + listing)
print('%d instruction forms checked, %d problems' % (len(cases), bad))
sys.exit(1 if bad else 0)
