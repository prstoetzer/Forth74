#!/usr/bin/env python3
"""System-level tests of the Forth74 cartridge under emulation."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import session

FILES = os.path.join(HERE, 'files_sys')
results = []


def fresh():
    if os.path.isdir(FILES):
        shutil.rmtree(FILES)
    os.makedirs(FILES)
    return session.Session(files_dir=FILES)


def check(name, cond, s, extra=''):
    t = s.t
    ok = cond and not t.violations and t.editor_flag_ok
    results.append((name, ok))
    print('%-34s %s %s' % (name, 'ok' if ok else 'FAIL', extra))
    if not ok:
        print('    ' + '\n    '.join(t.transcript[-12:]))
        for v in t.violations:
            print('    VIOLATION', v)


def frames(s):
    return [l for l in s.t.transcript if not l.startswith('> ')]


def has(s, text):
    return any(text in l for l in s.t.transcript)


# --- warm start: the dictionary survives leaving and re-entering
s = fresh()
s.enter(': GREET ." Hi there" ;\n42 CONSTANT ANSWER\nBYE\n')
r1 = s.t.stopped
s.enter('GREET ANSWER .\n')
check('BYE, then warm re-entry', r1 == 'BYE' and has(s, 'warm') and has(s, 'Hi there42 '), s)

# --- power-off at the prompt (no BYE) keeps the dictionary too
s = fresh()
s.enter(': SQ DUP * ;\n')
s.enter('9 SQ .\n')
check('re-entry after power-off', has(s, 'warm') and has(s, '81 '), s)

# --- RAM disturbed (as BASIC would) -> cold start, nothing crashes
s = fresh()
s.enter(': SQ DUP * ;\n')
syms = s.syms
s.t.mem[syms['DP0'] + 3] ^= 0x55
s.enter('9 SQ .\n')
check('corrupted dictionary -> cold', has(s, 'cold') and has(s, 'SQ ?'), s)

# --- COLD forgets user words
s = fresh()
s.enter(': SQ DUP * ;\nCOLD\n9 SQ .\n')
check('COLD', has(s, 'cold') and has(s, 'SQ ?'), s)

# --- error inside a definition reclaims the half-built word
s = fresh()
s.enter('HERE . : X 1 2 NOSUCH ;\nHERE .\nX\n')
f = frames(s)
nums = [l.split()[0] for l in f if l and l.split()[0].isdigit()]
check('failed definition reclaimed', len(nums) >= 2 and nums[0] == nums[1] and has(s, 'X ?'), s,
      'HERE %s' % nums[:2])

# --- INCLUDE reports the file line of an error
open(os.path.join(FILES, '100.BAD'), 'w').write(': A 1 ;\n: B 2 ;\n: C A B OOPS ;\n: D 4 ;\n')
s = fresh()
open(os.path.join(FILES, '100.BAD'), 'w').write(': A 1 ;\n: B 2 ;\n: C A B OOPS ;\n: D 4 ;\n')
s.enter('INCLUDE 100.BAD\nA B + .\n')
check('INCLUDE error line number', has(s, 'L3: OOPS ?') and has(s, '3 '), s)

# --- missing file
s = fresh()
s.enter('INCLUDE 100.NONE\n1 .\n')
check('INCLUDE missing file', has(s, 'File not found') and has(s, '1 '), s)

# --- BREAK stops a runaway loop; the system carries on
s = fresh()
s.t.type('')
s.enter(': SPIN BEGIN AGAIN ; SPIN\n{BREAK}7 .\n')
check('BREAK in BEGIN AGAIN', has(s, 'BREAK') and has(s, '7 '), s)

s = fresh()
s.enter(': SPIN2 30000 0 DO I DROP LOOP ; SPIN2\n{BREAK}8 .\n')
check('BREAK in DO LOOP', has(s, 'BREAK') and has(s, '8 '), s)

# --- keyboard words
s = fresh()
s.enter('KEY .\nA')
check('KEY', has(s, '65 '), s)

s = fresh()
s.enter('PAD 20 ACCEPT PAD SWAP TYPE\nhello there\n')
check('ACCEPT', has(s, 'hello there'), s)

s = fresh()
s.enter('KEY? .\n')
check('KEY? with no key', has(s, '0 '), s)

s = fresh()
s.enter(': W BEGIN KEY? UNTIL KEY ; W .\n{KEY:Q}')
check('KEY? then KEY', has(s, '81 '), s)

# --- seeding: the key that clears a result starts the next line
s = fresh()
s.enter('2 3 + .\n4 5 + .\n')
check('first key starts the next line', has(s, '> 4 5 + .') and has(s, '9 '), s)

# --- files: WRITE-LINE then READ-LINE
s = fresh()
s.enter('S" 100.DATA" W/O CREATE-FILE . DROP\n'
        'S" first line" 1 WRITE-LINE .\nS" second" 1 WRITE-LINE .\n1 CLOSE-FILE .\n'
        'S" 100.DATA" R/O OPEN-FILE . DROP\n'
        'PAD 80 1 READ-LINE . . PAD SWAP TYPE\n'
        'PAD 80 1 READ-LINE . . PAD SWAP TYPE\n'
        'PAD 80 1 READ-LINE . . .\n1 CLOSE-FILE .\n')
data = open(os.path.join(FILES, '100.DATA')).read() if os.path.exists(os.path.join(FILES, '100.DATA')) else ''
check('WRITE-LINE / READ-LINE', data == 'first line\nsecond\n' and has(s, '0 -1 first line')
      and has(s, '0 -1 second') and has(s, '0 0 0'), s)

# --- SAVE / OLD round trip
s = fresh()
s.enter(': CUBE DUP DUP * * ;\nVARIABLE V 1234 V !\n3 CUBE .\nSAVE 100.IMG\nCOLD\n3 CUBE .\nOLD 100.IMG\n3 CUBE . V ?\n')
check('SAVE / OLD', has(s, 'CUBE ?') and sum('27 ' in l for l in s.t.transcript) >= 2 and has(s, '27 1234'), s)
s2 = s.t.transcript[:]

# --- OLD rejects a damaged image and keeps the system usable
img = os.path.join(FILES, '100.IMG')
lines = open(img).read().split('\n')
lines[1] = lines[1][:10] + ('0' if lines[1][10] != '0' else '1') + lines[1][11:]
open(img, 'w').write('\n'.join(lines))
s.enter('OLD 100.IMG\n5 .\n')
check('OLD rejects a bad image', has(s, 'Bad image') and has(s, '5 '), s)

# --- SAVE / OLD when PRECISION has changed in between (it is in the image)
s = fresh()
s.enter('0 DWELL !\n7 SET-PRECISION\n: CUBE DUP DUP * * ;\nSAVE 100.IMG\n12 SET-PRECISION\n'
        'OLD 100.IMG\n3 CUBE . PRECISION .\n')
check('SAVE / OLD keep PRECISION', has(s, '27 7 ') and not has(s, 'Bad image'), s)

# --- :NONAME as the very first definition, IMMEDIATE with no user words
s = fresh()
s.enter('0 DWELL !\n:NONAME 1 2 + ; EXECUTE .\nCOLD\n0 DWELL !\nIMMEDIATE 4 .\n')
check(':NONAME first, IMMEDIATE', has(s, '3 ') and has(s, '4 '), s)

# --- REQUIRE loads a file again after its first INCLUDE failed
s = fresh()
lib = os.path.join(FILES, '100.LIB')
open(lib, 'w').write(': HELLO ." old" ;\nOOPS\n')
s.enter('0 DWELL !\nREQUIRE 100.LIB\n')
failed = has(s, 'L2: OOPS ?')
open(lib, 'w').write('.( again ) : HELLO ." fixed" ;\n')
s.enter('0 DWELL !\nREQUIRE 100.LIB\nHELLO\nREQUIRE 100.LIB\n')
check('REQUIRE after a failed INCLUDE', failed and has(s, 'fixed')
      and sum('again' in l for l in s.t.transcript) == 1, s)

# --- MCALL passes A, B and r2-r15 through MREGS and keeps the stacks
s = fresh()
s.enter('0 DWELL !\nHEX CREATE MUL8 6C C, 0A C, DECIMAL\n'
        '200 MREGS C!  150 MREGS 1+ C!  MUL8 MCALL  MREGS @ .\n'
        'HEX CREATE INC15 12 C, 0F C, B3 C, D0 C, 0E C, 0A C, DECIMAL\n'
        '1 2 41 MREGS 15 + C! INC15 MCALL MREGS C@ . MREGS 14 + C@ . + . 2E0 F.\n')
check('MCALL with MREGS', has(s, '30000 ') and has(s, '42 42 3 2.'), s)

# --- BSAVE / BLOAD: RAM round trip, ROM to a file, a bad digit
s = fresh()
s.enter('0 DWELL !\nCREATE BUF 40 ALLOT  : FILL7 40 0 DO I 7 * BUF I + C! LOOP ;  FILL7\n'
        'BUF 40 BSAVE 100.MEM  BUF 40 ERASE  BUF BLOAD 100.MEM .  BUF 39 + C@ .\n'
        'HEX 4000 4 BSAVE 100.ROM DECIMAL\n')
mem = open(os.path.join(FILES, '100.MEM')).read()
rom = open(os.path.join(FILES, '100.ROM')).read()
open(os.path.join(FILES, '100.BAD'), 'w').write('12G4\n')
s.enter('0 DWELL !\nPAD BLOAD 100.BAD .\n5 .\n')
check('BSAVE / BLOAD', mem.startswith('00070E151C') and len(mem.split('\n')[0]) == 64
      and rom == 'A55A001E\n' and has(s, 'Bad image') and has(s, '5 '), s)
s = fresh()
s.enter('0 DWELL !\nCREATE BUF 40 ALLOT  : FILL7 40 0 DO I 7 * BUF I + C! LOOP ;  FILL7\n'
        'BUF 40 BSAVE 100.MEM  BUF 40 ERASE  BUF BLOAD 100.MEM .  BUF 39 + C@ .\n')
check('BLOAD returns the byte count', has(s, '40 17 '), s)

# --- READ-LINE with a buffer shorter than the record keeps the rest
s = fresh()
open(os.path.join(FILES, '100.LONG'), 'w').write('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123\nshort\n')
s.enter('0 DWELL !\nCREATE B 10 ALLOT\n: RL B 10 1 READ-LINE DROP . B SWAP TYPE ." |" ;\n'
        'S" 100.LONG" R/O OPEN-FILE 2DROP RL RL RL RL RL RL 1 CLOSE-FILE .\n')
out = ''.join(frames(s)).replace(' [key]', '').replace(' ', '')
check('READ-LINE with a short buffer', '-1ABCDEFGHIJ|-1KLMNOPQRST|-1UVWXYZ0123|-1|-1short|0|0' in out, s)

# --- MARKER and FORGET
s = fresh()
s.enter('MARKER M1 : AA 1 ; : BB 2 ;\nAA BB + .\nM1\nAA\n: CC 3 ; : DD 4 ; FORGET CC\nDD\nFORGET DUP\n')
check('MARKER / FORGET', has(s, '3 ') and has(s, 'AA ?') and has(s, 'DD ?') and has(s, "Can't FORGET that"), s)

# --- display: long output pauses per line, BREAK during a pause stops it
s = fresh()
s.enter(': STARS 0 DO [CHAR] * EMIT LOOP ; 70 STARS\n')
f = frames(s)
check('line wrap at 31 columns', '*' * 31 in f and any(l.startswith('*' * 8) and len(l.split()[0]) == 8 for l in f), s)

# --- number formats
s = fresh()
s.enter('HEX 1F . DECIMAL\n-5 U.\n123456. D.\n10 4 .R 77 5 U.R\n$-1F %1010 #99 . . .\n')
check('number formats', has(s, '1F ') and has(s, '65531 ') and has(s, '123456 ')
      and has(s, '  10   77') and has(s, '99 10 -31 '), s)

# --- .S, DUMP, WORDS, ?
s = fresh()
s.enter('1 2 3 .S\nCREATE BUF 65 C, 66 C, 67 C,\nBUF 3 DUMP\nVARIABLE Q 5 Q ! Q ?\n')
check('.S DUMP ?', has(s, '<3> 1 2 3') and any(' 41 42 43' in l for l in s.t.transcript) and has(s, '5 '), s)

# --- deep nesting and recursion are fine within the return stack
s = fresh()
s.enter(': FIB DUP 2 < IF EXIT THEN DUP 1- RECURSE SWAP 2 - RECURSE + ; 15 FIB .\n')
check('recursive FIB', has(s, '610 '), s)

# --- dictionary full is caught
s = fresh()
s.enter('HERE UNUSED 10 - ALLOT 100 ALLOT\nHERE - .\n')
check('dictionary full', has(s, 'Dictionary full'), s)

# --- EVALUATE inside a definition, and string words
s = fresh()
s.enter(': E S" 6 7 *" EVALUATE ; E .\n')
check('EVALUATE in a definition', has(s, '42 '), s)

# --- SEE: literals, strings, branches, floats, locals, DOES>
s = fresh()
s.enter('0 DWELL !\n: Y 5 . ." hi" 0 IF 1 ELSE 2 THEN 3 0 DO I . LOOP\n'
        '1.5E0 F. PI FDROP S" x" TYPE ;\nSEE Y\n'
        ': T {: a b | c :} a b + TO c c ;\nSEE T\n: K CREATE , DOES> @ ;\nSEE K\nSEE DUP\n')
see = ' '.join(l.replace(' [key]', '') for l in frames(s))
check('SEE', ': Y 5 . ." hi" 0 ?BRANCH $' in see and ' 1 BRANCH $' in see
      and '(DO) $' in see and '(LOOP) $' in see and '1.5E0 F. PI FDROP S" x" TYPE EXIT' in see
      and ': T LOCALS 2 3 L@ 1 L@ 0 + L! 2 L@ 2 LDROP 3 EXIT' in see
      and ': K CREATE , DOES> @ EXIT' in see and 'code DUP' in see, s)

# --- BYE closes an open file
s = fresh()
s.enter('S" 100.OPEN" W/O CREATE-FILE . DROP\nBYE\n')
check('BYE closes files', s.t.stopped == 'BYE' and s.t.mem[0x2024] == 0, s)

bad = [n for n, ok in results if not ok]
print('%d system tests, %d failed' % (len(results), len(bad)))
sys.exit(1 if bad else 0)
