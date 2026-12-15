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

# --- BREAK shows alone, not after the output it cut short: thrown,
# and pressed while a loop has part of a line on the display
s = fresh()
s.enter(': T 65 EMIT 66 EMIT -28 THROW ; T\n: T2 0 BEGIN DUP . 1+ 1000 MS AGAIN ;\nT2\n{BREAK}')
f = [l.replace(' [key]', '') for l in frames(s)]
check('BREAK on a line of its own', f.count('BREAK') == 2 and f[-1] == 'BREAK'
      and not any(l.endswith('BREAK') and l != 'BREAK' for l in f), s)

# --- BREAK stops a runaway loop; the system carries on
s = fresh()
s.t.type('')
s.enter(': SPIN BEGIN AGAIN ; SPIN\n{BREAK}7 .\n')
check('BREAK in BEGIN AGAIN', has(s, 'BREAK') and has(s, '7 '), s)

s = fresh()
s.enter(': SPIN2 30000 0 DO I DROP LOOP ; SPIN2\n{BREAK}8 .\n')
check('BREAK in DO LOOP', has(s, 'BREAK') and has(s, '8 '), s)

# the OFF key, which the TI-74 reports as a key code (E6h; BREAK is E7h),
# stops a running program as BREAK does ...
s = fresh()
s.enter(': SPIN3 BEGIN AGAIN ; SPIN3\n{OFF}9 .\n')
check('OFF stops a program', has(s, 'BREAK') and has(s, '9 '), s)
# ... and at the editor it switches the TI-74 off, the way BASIC does
# (the OS's routine 1Dh).  RAM survives: after ON, RUN "FORTH" finds the
# dictionary.
r = s.enter(': KEEPME 42 ;\n12345{OFF}10 .\n')
check('OFF at the editor switches off', r == 'OFF' and not has(s, '10 '), s, r)
s.enter('KEEPME .\n')
check('the dictionary survives OFF', has(s, '42 ') and not has(s, 'cold'), s)

# OFF in a key wait after the program changed a variable: the prompt's
# seal is stale by then, so switching off must seal again (2.1.2 did not)
s = fresh()
r = s.enter('VARIABLE V  : T 7 V ! KEY DROP ;\nT\n{OFF}')
s.enter('V ?\n')
check('OFF in a key wait keeps changed data', r == 'OFF' and has(s, '7 ')
      and not has(s, 'cold'), s, r)

# --- power-on.  The header's flags have bit 7 set, as on Learn PASCAL, so
# the OS starts the last keyword, @F, whenever the TI-74 is switched on.
# @F starts Forth74 again only if Forth74 switched the TI-74 off (OFF, or
# the nine-minute time-out): it left "ON" in V_ON.  After BYE, or RESET
# in the middle of Forth, @F sends the TI-74 to BASIC's command loop with
# BASIC's memory untouched.  With TI's ROMs this runs TI's power-on code.
s = fresh()
img = open(session.BIN, 'rb').read()
syms = s.syms
p = syms['cmdtab_end'] - 0x4000                  # the last keyword's kind byte
check('flags ask for a start at power-on', img[3] == 0x9E and img[p] == 0xC4
      and img[p - 8] == 2 and img[p - 10:p - 8] == b'F@', s)
r = s.enter(': KEEP2 7 ;\n{OFF}')
check('OFF leaves the mark for power-on', r == 'OFF'
      and bytes(s.t.mem[syms['V_ON']:syms['V_ON'] + 2]) == b'ON', s, r)
r = s.power_on('KEEP2 .\n')
check('ON after OFF in Forth: Forth, warm', r != 'BYE' and has(s, 'warm')
      and has(s, '7 '), s, r)
r = s.enter('BYE\n')
r2 = s.power_on('KEEP2 .\n')
check('ON after BYE: BASIC', r == 'BYE' and r2 == 'BYE' and not has(s, '7 '), s, r2)
s.enter('KEEP2 .\n')
check('RUN "FORTH" after that: warm', has(s, 'warm') and has(s, '7 '), s)
if s.real:
    # a BASIC program typed after BYE survives OFF and ON in BASIC
    s.enter('BYE\n')
    t, m = s.t, s.t.m
    t.f.q = []
    t.type('10 A=6*7\n')
    m.run(60_000_000)
    r = s.power_on('')
    t.f.q = []
    t.type('LIST\n')
    m.run(60_000_000)
    check('a BASIC program survives', r == 'BYE' and '10 A=6*7' in m.lcd.text(), s, r)

# a poll with no key leaves rubbish in r92 (the emulator puts BREAK codes
# there at random), so a program that runs for a while must not stop on
# its own, and KEY? must stay false
s = fresh()
s.enter('0 DWELL !\n: SLOW 0 20000 0 DO KEY? - LOOP . ; SLOW\n')
check('no phantom keys or BREAKs', has(s, '0 ') and not has(s, 'BREAK'), s)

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
      and rom == 'A55A009E\n' and has(s, 'Bad image') and has(s, '5 '), s)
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
        ': T {: a b | c :} a b + TO c c ;\nSEE T\n: K CREATE , DOES> @ ;\nSEE K\nSEE DUP\n'
        ": X ['] DUP EXECUTE IF EXIT THEN S\" A string too long for one line\" ;\nSEE X\n")
fr = [l.replace(' [key]', '') for l in frames(s)]
see = ' '.join(fr)
check('SEE', ': Y 5 . ." hi" 0 ?BRANCH $' in see and ' 1 BRANCH $' in see
      and ' 3 0 DO I . LOOP 1.5E0 F. PI FDROP S" x" TYPE ;' in see
      and ': T LOCALS 2 3 L@ 1 L@ 0 + L! 2 L@ 2 LDROP 3 ;' in see
      and ': K CREATE , DOES> @ ;' in see and 'code DUP' in see, s)
# a branch stays on one line with its target, an xt shows as ['] name,
# an EXIT inside goes on to the ;, and a string too long for the line
# that its name is on starts a line of its own
check('SEE keeps pieces together', not any(l.endswith('BRANCH') for l in fr)
      and ": X ['] DUP EXECUTE ?BRANCH $" in see
      and ' EXIT S" A string too long for one li ne" ;' in see
      and any(l.startswith('S" A string') for l in fr), s)

# --- BYE closes an open file
s = fresh()
s.enter('S" 100.OPEN" W/O CREATE-FILE . DROP\nBYE\n')
check('BYE closes files', s.t.stopped == 'BYE' and s.t.mem[0x2024] == 0, s)

# --- DockBus: TI's PAB, any device ------------------------------------------
def rd(name):
    p = os.path.join(FILES, name)
    return open(p).read() if os.path.exists(p) else None


# The PAB: the device from the spec, unit 1, OPEN's data = 2 + 1 + options
s = fresh()
s.enter('0 DWELL !\nS" 100.DATA" W/O CREATE-FILE . DROP S" abc" 1 WRITE-LINE . 1 CLOSE-FILE .\n')
log = s.t.pab_log
check('PAB: device, unit, data length', has(s, '0 0 0')
      and log[0] == (100, 0, 1, 128, 3 + 4, 0x80) and log[1][:5] == (100, 4, 1, 128, 3)
      and log[2][:5] == (100, 1, 1, 128, 0) and all(e[2] == 1 for e in log), s, str(log))

# A serial port with a loopback plug: R/W, a 37-character spec, polling
s = fresh()
spec = '22.BA=9600,DA=8,PA=N,S=1,E=N,T=C,R=C'
s.enter('0 DWELL !\nS" %s" R/W OPEN-FILE . DROP\n'
        'S" HELLO" 1 WRITE-LINE .\nPAD 80 1 READ-LINE . . PAD SWAP TYPE\n'
        'PAD 80 1 READ-LINE . . .\n1 CLOSE-FILE .\n' % spec)
check('serial port, R/W, long options', has(s, '0 -1 HELLO') and has(s, '0 -1 0')
      and rd('22.OPT') == 'C0 %s\n' % spec[3:] and rd('22.OUT') == 'HELLO\n'
      and s.t.pab_log[0][4] == 3 + len(spec) - 3, s)

# A printer: a spec with no options
s = fresh()
s.enter('0 DWELL !\nS" 12" W/O OPEN-FILE . DROP S" PRINTED" 1 WRITE-LINE . 1 CLOSE-FILE .\n')
check('printer, spec without options', has(s, '0 0 0') and rd('12.OUT') == 'PRINTED\n'
      and rd('12.OPT') == '80 \n' and s.t.pab_log[0][:5] == (12, 0, 1, 128, 3), s)

# A device that offers 255-byte records gets at most the 128 the buffer holds
s = fresh()
open(os.path.join(FILES, '23.IN'), 'w').write('X' * 200 + '\n')
s.enter('0 DWELL !\nCREATE B 150 ALLOT\nS" 23" R/O OPEN-FILE . DROP\n'
        'B 150 1 READ-LINE . . .\nB 150 1 READ-LINE . . .\n1 CLOSE-FILE .\n')
reads = [e for e in s.t.pab_log if e[1] == 3]
check('record length capped at 128', has(s, '0 -1 128') and has(s, '0 -1 72')
      and reads and all(e[3] == 128 for e in reads), s, str(reads))

# No such device, and specs that name no device
s = fresh()
s.enter('0 DWELL !\nS" 99.X" R/O OPEN-FILE . DROP\nS" HELLO" R/O OPEN-FILE . DROP\n'
        'S" 0.X" W/O OPEN-FILE . DROP\nS" 256.X" W/O OPEN-FILE . DROP\nINCLUDE 99.X\n5 .\n')
check('absent device, bad specs', has(s, '-767') and sum('-513' in l for l in frames(s)) >= 1
      and ' '.join(frames(s)).count('-513') == 3 and has(s, 'File not found') and has(s, '5 ')
      and all(e[0] == 99 for e in s.t.pab_log), s)

# DOCKBUS: RETURN STATUS (its answer through READ-LINE), SET OPTIONS, BREAK
s = fresh()
s.enter('0 DWELL !\nS" 21.BA=300" R/W OPEN-FILE . DROP\n'
        'PAD 0 7 1 DOCKBUS . PAD 80 1 READ-LINE . . . PAD C@ .\n'
        'S" BA=19200" 15 1 DOCKBUS .\nPAD 0 16 1 DOCKBUS .\nPAD 0 99 1 DOCKBUS .\n'
        '1 CLOSE-FILE .\nPAD 0 7 1 DOCKBUS .\nPAD 80 1 READ-LINE . . .\n')
check('DOCKBUS status, options, break', has(s, '0 0 -1 3 27 ') and has(s, '-525')
      and has(s, '-516') and has(s, '-516 0 0')
      and rd('21.OPT') == 'C0 BA=300\nSET BA=19200\nBREAK\n', s)

# DOCKBUS on a drive: RESTORE starts the file again; delete the open file
s = fresh()
open(os.path.join(FILES, '100.TWO'), 'w').write('one\ntwo\n')
s.enter('0 DWELL !\n: L PAD 80 1 READ-LINE 2DROP PAD SWAP TYPE ."  " ;\n'
        'S" 100.TWO" R/O OPEN-FILE . DROP L L PAD 80 1 READ-LINE . . .\n'
        'PAD 0 5 1 DOCKBUS . L\nPAD 0 2 1 DOCKBUS . 1 CLOSE-FILE DROP\n')
check('DOCKBUS restore, delete', has(s, 'one two 0 0 0') and has(s, '0 one') and has(s, '0 ')
      and rd('100.TWO') is None, s)

# fam 3 appends
s = fresh()
s.enter('0 DWELL !\nS" 100.LOG" 3 OPEN-FILE . DROP S" one" 1 WRITE-LINE . 1 CLOSE-FILE .\n'
        'S" 100.LOG" 3 OPEN-FILE . DROP S" two" 1 WRITE-LINE . 1 CLOSE-FILE .\n')
opens = [e for e in s.t.pab_log if e[1] == 0]
check('fam 3 appends', rd('100.LOG') == 'one\ntwo\n' and all(e[5] == 0 for e in opens), s)

# INCLUDE of a 19-character spec, closed and reopened around the program's file
s = fresh()
open(os.path.join(FILES, '100.ABCDEFGHIJKLMNO'), 'w').write(
    'S" 100.SIDE" W/O CREATE-FILE THROW DROP S" x" 1 WRITE-LINE THROW 1 CLOSE-FILE THROW\n'
    '.( after)\n')
s.enter('0 DWELL !\nINCLUDE 100.ABCDEFGHIJKLMNO\n')
check('INCLUDE reopens a 19-char spec', has(s, 'after') and rd('100.SIDE') == 'x\n', s)

# examples/TERM: a terminal on a serial port, ended with BREAK
s = fresh()
shutil.copy(os.path.join(HERE, '..', 'examples', 'TERM'), os.path.join(FILES, '100.TERM'))
open(os.path.join(FILES, '20.IN'), 'w').write('Hello from the PC\n')
s.enter('INCLUDE 100.TERM\nS" 20.B=9600,D=8,P=N,S=1,R=N,T=C" TERM\n{KEY:h}{KEY:i}{BREAK}')
check('examples/TERM on a serial port', has(s, 'Hello from the PC') and has(s, 'BREAK')
      and rd('20.OUT') == 'h\ni\n' and rd('20.OPT') == 'C0 B=9600,D=8,P=N,S=1,R=N,T=C\n'
      and not s.t.units and s.t.mem[0x2024] == 0, s)

# 2.1.1: WRITE-LINE refuses (-37) while part of a record is still to be read,
# since the two share the buffer; once READ-LINE has taken it all, writing
# is fine again, even before the empty end of a line that filled the buffer
s = fresh()
open(os.path.join(FILES, '100.T'), 'w').write('ABCDEFGH\n')
s.enter('0 DWELL !\nS" 100.T" R/W OPEN-FILE . DROP\n'
        'PAD 4 1 READ-LINE . . PAD 4 TYPE\nS" 1234" 1 WRITE-LINE .\n'
        'PAD 4 1 READ-LINE . . PAD 4 TYPE\nS" 5678" 1 WRITE-LINE .\n'
        'PAD 4 1 READ-LINE . . .\n1 CLOSE-FILE .\n')
f = frames(s)
check('no WRITE-LINE over an unread record', '0 -1 ABCD' in ' '.join(f) and has(s, '-37')
      and has(s, '0 -1 EFGH') and has(s, '0 -1 0') and rd('100.T') == 'ABCDEFGH\n5678\n', s)

# the same on a serial port with a loopback plug, reads and writes taking turns
s = fresh()
s.enter('0 DWELL !\nS" 22" R/W OPEN-FILE . DROP\n'
        'S" PING" 1 WRITE-LINE . PAD 129 1 READ-LINE . . PAD 4 TYPE\n'
        'S" PONG" 1 WRITE-LINE . PAD 2 1 READ-LINE . . PAD 2 TYPE\n'
        'S" X" 1 WRITE-LINE . PAD 129 1 READ-LINE . . PAD 2 TYPE\n'
        'S" Y" 1 WRITE-LINE . PAD 129 1 READ-LINE . . PAD 1 TYPE\n1 CLOSE-FILE .\n')
check('serial loopback, turn about', has(s, '0 0 -1 PING') and has(s, '0 0 -1 PO')
      and has(s, '-37 0 -1 NG') and has(s, '0 0 -1 Y') and rd('22.OUT') == 'PING\nPONG\nY\n', s)

# more than 128 bytes: -520 (status 8, record too long), and nothing is sent
s = fresh()
s.enter('0 DWELL !\nS" 100.W" W/O OPEN-FILE . DROP\n'
        'PAD 129 CHAR X FILL PAD 129 1 WRITE-LINE . PAD 128 1 WRITE-LINE .\n'
        'PAD 129 15 1 DOCKBUS .\n1 CLOSE-FILE .\n')
check('records over 128 refused', has(s, '-520 0') and sum('-520' in l for l in frames(s)) == 2
      and rd('100.W') == 'X' * 128 + '\n' and all(e[4] <= 128 for e in s.t.pab_log), s)

# DOCKBUS drops the unread rest of a record: RESTORE after a part read
s = fresh()
open(os.path.join(FILES, '100.T'), 'w').write('ABCDEFGH\n')
s.enter('0 DWELL !\nS" 100.T" R/O OPEN-FILE . DROP\nPAD 4 1 READ-LINE . . PAD 4 TYPE\n'
        'PAD 0 5 1 DOCKBUS . PAD 129 1 READ-LINE . . PAD 8 TYPE\n1 CLOSE-FILE .\n')
check('DOCKBUS drops a part-read record', has(s, '0 -1 ABCD') and has(s, '0 0 -1 ABCDEFGH'), s)

# BLOAD takes an even number of digits, at most 64 a record, all of them hex
s = fresh()
for name, text in (('ODD', '123'), ('BAD', '12G'), ('LONG', '12' * 33), ('OK', '1234')):
    open(os.path.join(FILES, '100.' + name), 'w').write(text + '\n')
s.enter('CREATE B 80 ALLOT B 80 0 FILL\nB BLOAD 100.ODD .\nB BLOAD 100.BAD .\n'
        'B BLOAD 100.LONG .\nB C@ .\nB BLOAD 100.OK . B C@ HEX . DECIMAL\n')
check('BLOAD checks its records', sum('Bad image' in l for l in frames(s)) == 3
      and has(s, '0 ') and has(s, '2 12 '), s)

# a failed :NONAME gives its space back; after ; nothing is taken back
s = fresh()
s.enter('UNUSED .\n:NONAME 3 4 NOPE ;\nUNUSED .\n:NONAME 3 4 NOPE ;\nUNUSED .\n'
        ': Q 7 ;\n] NOPE\nQ .\n')
nums = [l.split()[0] for l in frames(s) if l.split() and l.split()[0].isdigit()]
check('failed :NONAME reclaimed', len(nums) >= 4 and nums[0] == nums[1] == nums[2]
      and has(s, '7 '), s, str(nums))

# FLOATING-EXT is not claimed: SF@ and DF@ (IEEE formats) are not there
s = fresh()
s.enter('S" FLOATING-EXT" ENVIRONMENT? .\nS" FLOATING" ENVIRONMENT? . .\n')
check('ENVIRONMENT? FLOATING-EXT', has(s, '0 ') and has(s, '-1 -1'), s)

# A definition that does not fit fails before it takes anything: HERE,
# LATEST and lookups are as they were.  Every defining word, at every free size near
# its boundary (a definition needs its header, a code field and 10 bytes;
# BUFFER: its buffer and 40 more), in one session: a marker gives the space
# back after each case.
CASES = [('VARIABLE X', 'X'), ('2VARIABLE X', 'X'), ('FVARIABLE X', 'X'),
         ('42 CONSTANT X', 'X'), ('0 VALUE X', 'X'), ('1 2 2CONSTANT X', 'X'),
         ('1E0 FVALUE X', 'X'), ('8 BUFFER: X', 'X'), ('CREATE X', 'X'), ('DEFER X', 'X'),
         (': X 1 ;', 'X'), (': LONGER 1 ;', 'LONGER'), ('MARKER X', 'X')]
problems, firsts = [], {}
for cmd, name in CASES:          # a session each, so that none runs out of cycles
    s = fresh()
    keys = ['0 DWELL !']
    for n in range(50):
        keys += ['MARKER M', 'UNUSED %d - ALLOT LATEST @ U.' % n, cmd,
                 'UNUSED . [DEFINED] %s . LATEST @ U.' % name, 'M']
    stop = s.enter('\n'.join(keys) + '\n', max_cycles=3_000_000_000)
    if stop != 'input exhausted':
        problems.append('%s: stopped (%s)' % (cmd, stop))
    outcomes, full, it, latest = [], False, iter(s.t.transcript), None
    for l in it:
        if l.startswith('> MARKER M'):
            full = False
        elif l.startswith('> UNUSED ') and l.endswith(' - ALLOT LATEST @ U.'):
            latest = next(it, '').replace(' [key]', '').strip()
        elif 'Dictionary full' in l:
            full = True
        elif l.startswith('> UNUSED . [DEFINED]'):
            got = next(it, '').replace(' [key]', '').split()
            outcomes.append((full, int(got[0]), int(got[1]), got[2] == latest)
                            if len(got) == 3 else None)
    for n in range(50):
        o = outcomes[n] if n < len(outcomes) else None
        if o is None:
            problems.append('%s at %d: no answer' % (cmd, n))
        elif o[0] and (o[1], o[2], o[3]) != (n, 0, True):
            problems.append('%s at %d: %d left, defined %d, LATEST %s after the error'
                            % (cmd, n, o[1], o[2], 'kept' if o[3] else 'changed'))
        elif not o[0] and (o[2] != -1 or o[1] >= n or o[3]):
            problems.append('%s at %d: no error, but %d left, defined %d' % (cmd, n, o[1], o[2]))
        elif not o[0]:
            firsts.setdefault(cmd, n)
    if cmd not in firsts:
        problems.append('%s never fitted' % cmd)
check('failed definitions take nothing', not problems, s,
      '; '.join(problems[:4]) or ' '.join('%s:%d' % (c.split()[1] if c[0] == ':' else c.split()[-2], n)
                                       for c, n in firsts.items()))

# ... and the name can be defined and used once there is room
s = fresh()
s.enter('UNUSED 12 - ALLOT\n: TWICE 2* ;\n[DEFINED] TWICE .\n-200 ALLOT\n'
        ': TWICE 2* ;\n21 TWICE .\nVARIABLE V 5 V ! V @ .\n')
check('a name defined after a failure', has(s, 'Dictionary full') and has(s, '0 ')
      and has(s, '42 ') and has(s, '5 '), s)

# --- the BackPack drive (a UBPD) sends a file in raw blocks of 128 characters, the
# ends of lines wherever they fall (measured with BASIC on a real one), and
# READ-LINE puts the lines together again, whatever the line endings
SRC = (b'\\ a comment line long enough to share a block with the next ones ...\n'
       b': SQ ( n -- n*n )   \\ a definition over three lines\n'
       b'   DUP\n'
       b'   * ;\n'
       b'( a comment that runs to the end of its line )  7 SQ .\n'
       + b'\\ ' + b'x' * 120 + b'\n'
       b': CUBE DUP SQ * ;  3 CUBE .  .( loaded)\n')
STYLES = {'LF': SRC, 'CR LF': SRC.replace(b'\n', b'\r\n'), 'CR': SRC.replace(b'\n', b'\r'),
          'padded': b''.join(l.ljust(127) + b'\n' for l in SRC.split(b'\n')[:-1])}
for style, data in STYLES.items():
    s = fresh()
    s.t.devices.dialect[100] = 'backpack'
    with open(os.path.join(FILES, '100.SRC'), 'wb') as h:
        h.write(data)
    s.enter('INCLUDE 100.SRC\n4 SQ .\n')
    out = ' '.join(frames(s))
    check('BackPack blocks, %s source' % style, '49 27 loaded' in out and '16 ' in out
          and '?' not in out and ': ' not in out, s)

# a line longer than the buffer comes in pieces across blocks; a CR LF split
# by the end of a block gives no empty line; the end of the file ends the last
s = fresh()
s.t.devices.dialect[100] = 'backpack'
with open(os.path.join(FILES, '100.LINES'), 'wb') as h:
    h.write(b'A' * 126 + b'\r\n' + b'B' * 200 + b'\n\nC')
s.enter('CREATE B 140 ALLOT\n: R B 129 1 READ-LINE THROW . . ;\n'
        'S" 100.LINES" R/O OPEN-FILE THROW DROP R R R\nR R R 1 CLOSE-FILE .\n')
check('BackPack: long lines, CR LF, end', has(s, '-1 126 -1 129 -1 71 ')
      and has(s, '-1 0 -1 1 0 0 0 '), s)

# the BackPack sends a file's last block whole, FFh after the data (a line
# of full blocks on the TI-74 after each file 2.3.4's first test build
# read): FFh ends the file, as do blocks of FFh past its end, and a file
# that fills its last block exactly ends there too
for past, data in ((0, SRC), (2, SRC), (2, SRC[:-1].ljust(383, b' ') + b'\n')):
    s = fresh()
    s.t.devices.dialect[100] = 'backpack'
    s.t.devices.bp_past = past
    with open(os.path.join(FILES, '100.SRC'), 'wb') as h:
        h.write(data)
    s.enter('INCLUDE 100.SRC\n4 SQ .\n')
    out = ' '.join(frames(s))
    check('BackPack: FFh after the end, %d blocks past, %d bytes' % (past, len(data)),
          '49 27 loaded' in out and '16 ' in out and '?' not in out and ': ' not in out, s)

# the BackPack keeps a record padded with spaces to 128, with no end of
# line, and an empty one not at all (records of 0, 127 and 128 characters
# made 256 bytes on a real one): an empty line goes as a space, which comes
# back as a blank record, and READ-LINE leaves out the spaces at the end of
# a line, so the three come back as they were
s = fresh()
s.t.devices.dialect[100] = 'backpack'
s.enter('CREATE B 130 ALLOT : W B SWAP 1 WRITE-LINE THROW ;\n'
        ': R B 129 1 READ-LINE . . . ;  B 127 CHAR x FILL\n'
        ': WS S" 100.RECS" W/O CREATE-FILE THROW DROP 0 W 127 W\n'
        '   B 128 [CHAR] y FILL 128 W 1 CLOSE-FILE THROW ;  WS\n'
        ': RS S" 100.RECS" R/O OPEN-FILE THROW DROP R R CR R R CR\n'
        '   1 CLOSE-FILE THROW ;  RS\n')
recs = open(os.path.join(FILES, '100.RECS'), 'rb').read()
check('BackPack records of 0, 127, 128', recs == b' ' * 128 + b'x' * 127 + b' ' + b'y' * 128
      and has(s, '0 -1 0 0 -1 127') and has(s, '0 -1 128 0 0 0'), s, '%d bytes' % len(recs))
# and on a drive that keeps a record as a line, a line keeps the spaces at
# its end, and an empty line comes back as the space it was written as
s = fresh()
s.enter(': WS S" 100.SP" W/O CREATE-FILE THROW DROP S" ab  " 1 WRITE-LINE THROW\n'
        '   S" " 1 WRITE-LINE THROW 1 CLOSE-FILE THROW ;  WS\n'
        'CREATE B 130 ALLOT : R B 129 1 READ-LINE . . . ;\n'
        ': RS S" 100.SP" R/O OPEN-FILE THROW DROP R R R 1 CLOSE-FILE THROW ;  RS\n')
check('trailing spaces, an empty line', has(s, '0 -1 4 0 -1 1 0 0 0'), s)

# a dictionary saved on the BackPack loads again, whatever the drive puts
# after a record (CR LF as the HEXTIr writes, LF, CR, or padding)
for eol, pad in ((b'\r\n', None), (b'\n', None), (b'\r', None), (b'', b' ')):
    s = fresh()
    s.t.devices.dialect[100] = 'backpack'
    s.t.devices.bp_eol, s.t.devices.bp_pad = eol, pad
    s.enter(': SQ DUP * ; CREATE T 100 ALLOT T 100 CHAR Q FILL\nSAVE 100.WORK\nCOLD\n')
    s.enter('OLD 100.WORK\n9 SQ . T 99 + C@ EMIT\n')
    check('BackPack SAVE/OLD, %r%s' % (eol, ' padded' if pad else ''),
          has(s, '81 Q') and not has(s, 'Bad image'), s)

bad = [n for n, ok in results if not ok]
print('%d system tests, %d failed' % (len(results), len(bad)))
sys.exit(1 if bad else 0)
