#!/usr/bin/env python3
"""RAMLOAD (devkit/ramload.asm), the program in machine code that loads Forth74,
or another cartridge image, from a drive into RAM in the cartridge slot,
and tools/ramcart.py, which makes it into a program file for BASIC and
writes an image as the text RAMLOAD reads, or as TI's RWRAM keeps one.

The program file must hold the program as OLD expects it, with a table
of every address in it that moves with it.  Under the model of the
operating system RAMLOAD is entered at its start, with the slot as RAM.
It must load an image whole, from the HEXTIr's lines and from the
BackPack drive's blocks, and refuse or stop as it says on every fault:
with the slot as it was when it has not begun on it, and without a
signature when it has.  Under TI's own ROMs, when they are at hand
(TI74_ROMS), it goes the whole way with no cartridge in the slot, only
blank RAM: RUN "100.RAMLOAD" loads Forth74, and Forth74 starts from the
RAM; loaded again, it keeps the words defined.  Then Forth74 leaves for
BASIC, and RAMLOAD loads the sample
cartridge of the developer's guide over it, which it refuses while the
RAM is protected.

TI's RWRAM, in BASIC with its subprogram IOX, is not here, but its
transfer is: the OPEN on unit 254 and the one PAB that RWRAM has IOX
run.  Its load of FORTH74R.bin, the image upside down, must give Forth74
in the slot, and under TI's ROMs Forth74 must start from it; its save of
that RAM must give FORTH74R.bin again, and its verify must find the two
the same, or not (status 24) when a byte differs."""
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
sys.path.insert(0, HERE)
import ramcart  # noqa: E402
import session  # noqa: E402
import tms7emu  # noqa: E402

PY = sys.executable
work = tempfile.mkdtemp(prefix='ramcart-')
results = []


def check(name, ok, extra=''):
    results.append(bool(ok))
    print('%-36s %s' % (name, 'ok' if ok else 'FAIL\n    ' + str(extra)))


def tool(*args):
    return subprocess.run([PY, os.path.join(ROOT, 'tools', 'ramcart.py')] + list(args),
                          capture_output=True, text=True, cwd=work)


with open(session.BIN, 'rb') as f:
    IMAGE = f.read()
with open(os.path.join(ROOT, 'src', 'kernel.fth')) as f:      # Forth74 2.3.5
    BANNER = re.search(r'\." (Forth74 \d+\.\d+\.\d+) cold "', f.read()).group(1)
SYMS = session.symbols()
HEXT = ramcart.hex_text(IMAGE).encode()

# ----------------------------------------------------- the program file
V, PROG, RELOCS = ramcart.program()
N = len(PROG)
r = tool('prog')
with open(os.path.join(work, 'RAMLOAD'), 'rb') as f:
    FILE = f.read()
table = FILE[::-1][:len(FILE) - N]
check('prog writes the program file', r.returncode == 0 and FILE[::-1][len(table):] == PROG
      and table[:2] == len(table).to_bytes(2, 'big')
      and [int.from_bytes(table[i:i + 2], 'big') for i in range(2, len(table), 2)] == RELOCS,
      r.stdout + r.stderr)
check('its header: machine code, RUN at its start', PROG[-8:] == bytes(
    [V['start'] >> 8, V['start'] & 255, 0, 0, (N - 4) >> 8, (N - 4) & 255, 0x0B, 0xC4]),
    PROG[-8:].hex())
k = V['spec'] - V['code']
check('it offers 100.FORTH74', PROG[k:k + 12] == b'\x0b100.FORTH74')
# every address in the program moves with it, and nothing else does
v2, moved = ramcart.assemble(open(ramcart.SOURCE).read(), 0x3A07)
check('the table moves it whole', ramcart.relocate(PROG, RELOCS, 0x3A07)[:k] == moved[:k]
      and ramcart.relocate(PROG, RELOCS, 0x3A07)[k + 41:] == moved[k + 41:])
# what OLD and RAMLOAD use below it stays clear of the line BASIC types in
check('clear of BASIC\'s line and variables', 0x4000 - N + V['SAVE'] > 0x2200, V['SAVE'])
r = tool('prog', 'X', '--image', 'FORTH74')
check('prog refuses a spec with no device', r.returncode and 'device number' in r.stderr)
r = tool('prog', 'X', '--image', '100.' + 'A' * 40)
check('and one that is too long', r.returncode and 'at most' in r.stderr, r.stderr)

# ------------------------------------------------------- tools/ramcart.py hex
out = os.path.join(work, 'FORTH74')
r = tool('hex', session.BIN, out)
with open(out) as f:
    lines = f.read().split('\n')
check('hex: 1024 lines of 64 digits', r.returncode == 0 and lines[-1] == '' and len(lines) == 1025
      and all(re.fullmatch('[0-9A-F]{64}', l) for l in lines[:-1])
      and bytes.fromhex(''.join(lines)) == IMAGE, r.stdout + r.stderr)
r = tool('hex', session.BIN, out, '--crlf')
with open(out, 'rb') as f:
    check('hex --crlf', f.read() == HEXT.replace(b'\n', b'\r\n'))
for name, data, says in (('short', IMAGE[:-1], 'not 32768'),
                         ('unsigned', b'\0\0' + IMAGE[2:], 'signature'),
                         ('a wrong CRC', IMAGE[:-1] + bytes([IMAGE[-1] ^ 1]), 'CRC')):
    bad = os.path.join(work, 'bad.bin')
    with open(bad, 'wb') as f:
        f.write(data)
    r = tool('hex', bad, os.path.join(work, 'BAD'))
    check('hex refuses an image ' + name, r.returncode and says in r.stderr
          and not os.path.exists(os.path.join(work, 'BAD')), r.stderr)
    r = tool('rwram', bad, os.path.join(work, 'BAD.bin'))
    check('and so does rwram', r.returncode and says in r.stderr
          and not os.path.exists(os.path.join(work, 'BAD.bin')), r.stderr)

# ----------------------------------------------------- tools/ramcart.py rwram
RW = IMAGE[::-1]                        # the byte for BFFFh first
r = tool('rwram', session.BIN)
with open(os.path.join(work, 'FORTH74R.bin'), 'rb') as f:
    check('rwram: the image upside down', r.returncode == 0 and f.read() == RW
          and 'as FORTH74R' in r.stdout, r.stdout + r.stderr)
r = tool('rwram', session.BIN, 'NOPOINT')
check('rwram wants a name RWRAM can find', r.returncode and 'NOPOINT.bin' in r.stderr
      and not os.path.exists(os.path.join(work, 'NOPOINT')), r.stderr)

# ------------------------------------------------- RAMLOAD under the model
def other_image():
    """Forth74 with two bytes changed and its CRC made right again."""
    img = bytearray(IMAGE)
    img[0x7FF0] ^= 0x55
    img[0x7FF1] ^= 0xAA
    c = ramcart.crc_ti74(img[:-2])
    img[-2:] = bytes([c >> 8, c & 255])
    return bytes(img)


OTHER = other_image()
B0 = 0x4000 - N                         # where OLD puts it, with 3FFFh the top


def model(keys='\nx', files=None, dialect=None, wp=False, top=0x3FFF, prog=None):
    d = os.path.join(work, 'files')
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for n, data in (files if files is not None else {'100.FORTH74': HEXT}).items():
        with open(os.path.join(d, n), 'wb') as f:
            f.write(data)
    slot = bytes(random.Random(5).randrange(256) for _ in range(0x8000))
    t = tms7emu.TI74(slot, files_dir=d, cart_ram=True)
    t.cart_wp = wp
    if dialect:
        t.devices.dialect[100] = dialect
    t.mem[B0:0x4000] = prog or ramcart.relocate(PROG, RELOCS, B0)
    t.mem[0x2000], t.mem[0x2001] = top >> 8, top & 255
    t.type(keys)
    t.enter(B0 + V['start'])
    t.run(max_cycles=400_000_000)
    return t, slot


def slot_of(t):
    return bytes(t.mem[0x4000:0xC000])


def spec_of(t):
    a = B0 + k
    return bytes(t.mem[a + 1:a + 1 + t.mem[a]]).decode('latin-1')


t, _ = model()
check('loads Forth74 (HEXTIr)', t.stopped == 'OFF' and slot_of(t) == IMAGE and not t.violations
      and t.transcript == ['> Load 100.FORTH74', 'Loading: 32K of 32K', 'Checking the CRC',
                           'Loaded: a key switches off [key]'], t.transcript + t.violations)
t, _ = model(keys='{CLR}100.F\nx', files={'100.F': ramcart.hex_text(OTHER, '\r\n').encode()})
check('another file, CR LF; kept for next time', t.stopped == 'OFF' and slot_of(t) == OTHER
      and spec_of(t) == '100.F', t.output())
t, _ = model(dialect='backpack')
check('loads from the BackPack\'s blocks', t.stopped == 'OFF' and slot_of(t) == IMAGE, t.output())
recs = b''.join(IMAGE[i:i + 32].hex().upper().encode().ljust(128) for i in range(0, 0x8000, 32))
t, _ = model(files={'100.FORTH74': recs}, dialect='backpack')
check('and from records BSAVE wrote there', t.stopped == 'OFF' and slot_of(t) == IMAGE, t.output())


def refused(name, want, stop='BYE', changed=False, **kw):
    """A run that ends with the message want: BYE with the slot as it was,
    or OFF with the slot changed and no signature in it."""
    t, slot = model(**kw)
    s = slot_of(t)
    ok = t.stopped == stop and t.transcript[-1:] == [want] and not t.violations
    ok = ok and (s[:2] != b'\xA5\x5A' and s != slot if changed else s == slot)
    check(name, ok, '%s %s %s' % (t.stopped, t.transcript[-2:], t.violations))


refused('BREAK leaves the slot alone', '> Load 100.FORTH74' + tms7emu.key_mark(tms7emu.KEY_BREAK),
        keys='{BREAK}')
refused('no file', 'I/O error 3 [key]', files={})
refused('not a cartridge image', 'Not a cartridge image [key]',
        files={'100.FORTH74': ramcart.hex_text(bytes(0x8000)).encode()})
refused('a protected slot', 'No 32K RAM to write in slot [key]', wp=True)
refused('BREAK before it starts', 'Stopped: not loaded [key]', keys='\n{BREAK}x')
refused('nothing on the line', 'Bad file name [key]', keys='{CLR}\nx')
refused('a spec with no device', 'Bad file name [key]', keys='{CLR}FORTH74\nx')
refused('device 256', 'Bad file name [key]', keys='{CLR}256.FORTH74\nx')
refused('a spec of 41 characters', 'Bad file name [key]', keys='{CLR}100.' + 'A' * 37 + '\nx')
refused('CALL ADDMEM', 'CALL ADDMEM is on: NEW ALL [key]', top=0x5FFF)
bad = bytearray(HEXT)
bad[5000] = ord('G')
refused('a bad character', 'Bad character in file [key]', stop='OFF', changed=True,
        files={'100.FORTH74': bytes(bad)})
refused('a file cut short', 'The file ends too soon [key]', stop='OFF', changed=True,
        files={'100.FORTH74': HEXT[:30000]})
refused('cut short on the BackPack', 'The file ends too soon [key]', stop='OFF', changed=True,
        files={'100.FORTH74': HEXT[:30000]}, dialect='backpack')
wrong = bytearray(IMAGE)
wrong[1000] ^= 1
refused('a wrong CRC', 'CRC wrong: not loaded [key]', stop='OFF', changed=True,
        files={'100.FORTH74': ramcart.hex_text(bytes(wrong)).encode()})

# ------------------------------------------- TI's RWRAM: its transfer itself
# RWRAM (the HEXTIr's BASIC/TI74/RWRAM.B74, TI 1988) opens the file as
# OPEN #254,"100.name",INPUT (or OUTPUT),INTERNAL and has its subprogram IOX
# run one PAB of its own: device 100, command 3 (load), 4 (save) or 12
# (verify), unit 254, buffer length 8000h, data length 0 for a load and
# 8000h otherwise, the buffer at BFFFh.  This program makes the same two
# requests of the operating system and leaves the status for the checks.
RWIO = '''
BUFTOP  equ     code-1
PABTOP  equ     BUFTOP-40
FFLAGS  equ     2024h
EXEC    equ     0F045h
XH      regdef  18
X       regdef  19
YH      regdef  20
Y       regdef  21

        org     0
code:
start:  dint
        mov     %1Fh,b
        ldsp
        eint
        mov     %13,b
        clr     a
s1:     sta     @PABTOP-13(b)
        djnz    b,s1
        mov     %100,a
        sta     @PABTOP
        mov     %254,a
        sta     @PABTOP-2
        mov     %8,a
        sta     @PABTOP-5
        clr     a
        sta     @BUFTOP
        sta     @BUFTOP-1
        mov     %{attr},a
        sta     @BUFTOP-2
        movd    %name+1,X
        movd    %BUFTOP-3,Y
        lda     @name
        mov     a,b
s2:     lda     *X
        sta     *Y
        incd    X
        decd    Y
        djnz    b,s2
        lda     @name
        add     %3,a
        sta     @PABTOP-7
        movd    %BUFTOP,Y
        mov     Y,a
        sta     @PABTOP-10
        mov     YH,a
        sta     @PABTOP-11
        clr     a
        sta     @FFLAGS
        call    @exec
        jnz     done
        mov     %{cmd},a
        sta     @PABTOP-1
        clr     a
        sta     @PABTOP-5
        sta     @PABTOP-7
        mov     %80h,a
        sta     @PABTOP-6
        mov     %{dhi},a
        sta     @PABTOP-8
        mov     %0FFh,a
        sta     @PABTOP-10
        mov     %0BFh,a
        sta     @PABTOP-11
        call    @exec
done:   sta     @status
        mov     %1,a
        sta     @PABTOP-1
        clr     a
        sta     @PABTOP-7
        sta     @PABTOP-8
        call    @exec
        clr     a
        sta     @FFLAGS
        trap    21
        db      16h
exec:   clr     a
        sta     @PABTOP-9
        movd    %PABTOP,r118
        call    @EXEC
        lda     @PABTOP-9
        rets
status: db      0FFh
name:   db      {n},"{fname}"
        dw      start
        dw      0
        dw      img_end-code-4
        db      0Bh,0C4h
img_end:
        end
'''


def rwio(cmd, name='FORTH74R.bin'):
    """(symbols, program, table) of the transfer: 3 load, 4 save, 12 verify."""
    attr, dhi = {3: (0x48, 0), 4: (0x88, 0x80), 12: (0x48, 0x80)}[cmd]
    text = RWIO.format(attr=attr, cmd=cmd, dhi=dhi, n=len(name), fname=name)
    v, img = ramcart.assemble(text)
    relocs, odd = ramcart.relocations(img, ramcart.assemble(text, 0x1000)[1], 0x1000)
    assert not odd, odd
    return v, img, relocs


def rw_model(cmd, files, slot, wp=False, name='FORTH74R.bin'):
    """The transfer under the model: (the TI74, the status, its files)."""
    d = os.path.join(work, 'files')
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    for n, data in files.items():
        with open(os.path.join(d, n), 'wb') as f:
            f.write(data)
    v, img, relocs = rwio(cmd, name)
    t = tms7emu.TI74(slot, files_dir=d, cart_ram=True)
    t.cart_wp = wp
    b0 = 0x4000 - len(img)
    t.mem[b0:0x4000] = ramcart.relocate(img, relocs, b0)
    t.mem[0x2000], t.mem[0x2001] = 0x3F, 0xFF
    t.enter(b0 + v['start'])
    t.run(max_cycles=20_000_000)
    return t, t.mem[b0 + v['status'] - v['code']], d


NOISE = bytes(random.Random(7).randrange(256) for _ in range(0x8000))
t, st, _ = rw_model(3, {'100.FORTH74R.bin': RW}, NOISE)
check("RWRAM's load gives Forth74", t.stopped == 'BYE' and st == 0 and slot_of(t) == IMAGE
      and not t.violations, '%s %s %s' % (t.stopped, st, t.violations))
t, st, _ = rw_model(3, {'100.FORTH74R.bin': RW}, NOISE, wp=True)
check('not into protected RAM', st == 0 and slot_of(t) == NOISE, st)
t, st, d = rw_model(4, {}, IMAGE, name='SAVED.bin')
with open(os.path.join(d, '100.SAVED.bin'), 'rb') as f:
    check("its save of Forth74 is FORTH74R.bin", t.stopped == 'BYE' and st == 0 and f.read() == RW,
          st)
t, st, _ = rw_model(12, {'100.FORTH74R.bin': RW}, IMAGE)
check('its verify: the same', t.stopped == 'BYE' and st == 0, st)
t, st, _ = rw_model(12, {'100.FORTH74R.bin': RW[:-1] + b'\x00'}, IMAGE)
check('a byte apart: status 24', st == 24, st)
t, st, _ = rw_model(12, {'100.FORTH74R.bin': RW[:-1]}, IMAGE)
check('a file too short: status 12', st == 12, st)
t, st, _ = rw_model(3, {}, NOISE)
check('no file: status 3, the slot alone', st == 3 and slot_of(t) == NOISE, st)

# ------------------------------------------------ the whole way, TI's ROMs
import ti74sys  # noqa: E402
try:
    roms = ti74sys.find_roms()
except FileNotFoundError:
    roms = None
    print("(TI's ROMs not found: the checks under them are skipped)")
if roms:
    hello_raw, hello = os.path.join(work, 'hello.raw'), os.path.join(work, 'hello.bin')
    subprocess.run([PY, os.path.join(ROOT, 'tools', 'tms7asm.py'),
                    os.path.join(ROOT, 'devkit', 'hello.asm'), '-o', hello_raw],
                   check=True, capture_output=True)
    subprocess.run([PY, os.path.join(ROOT, 'tools', 'mkcart.py'), 'build', hello_raw, hello],
                   check=True, capture_output=True)
    with open(hello, 'rb') as f:
        HELLO = f.read()
    d = os.path.join(work, 'drive')
    os.makedirs(d)
    for n, data in (('100.RAMLOAD', FILE), ('101.FORTH74', recs),
                    ('100.HELLO', ramcart.hex_text(HELLO).encode())):
        with open(os.path.join(d, n), 'wb') as f:
            f.write(data)
    r = ti74sys.CartRun(roms[0], roms[1], b'', files_dir=d)
    r.devices.dialect[101] = 'backpack'         # the image on a BackPack drive
    blank = bytearray(random.Random(9).randrange(256) for _ in range(0x8000))
    r.m.insert(cart=b'', cart_ram=blank)
    r.run_until_basic_prompt()
    r.f.q = []
    r.type('RUN "100.RAMLOAD"\n')
    r.m.run(400_000_000)
    check('real OS: RUN "100.RAMLOAD"', r.m.lcd.text().rstrip() == 'Load 100.FORTH74'
          and bytes(r.mem[B0:0x4000]) == ramcart.relocate(PROG, RELOCS, B0)
          and r.mem[0x20EC:0x20EE] == bytes([(B0 - 1) >> 8, (B0 - 1) & 255]), repr(r.m.lcd.text()))
    r.type('{CLR}101.NOPE\nx')                    # a file that is not there
    r.m.run(400_000_000)
    check('real OS: I/O error 3', r.transcript[-1:] == ['I/O error 3 [key]'] and r.m.power,
          r.transcript)
    r.f.q = []
    r.type('RUN\n')                             # RAMLOAD is still BASIC's program,
    r.m.run(400_000_000)                        # and offers the file typed last
    check('real OS: RUN again, that file offered', r.m.lcd.text().rstrip() == 'Load 101.NOPE',
          repr(r.m.lcd.text()))
    r.type('{CLR}101.FORTH74\nx')
    st = r.m.run(8_000_000_000)
    r.m.sync_cart_ram()
    check('real OS: loads it with no cartridge', st == 'power off' and bytes(r.m.cart_ram) == IMAGE
          and r.transcript[-3:] == ['Loading: 32K of 32K', 'Checking the CRC',
                                    'Loaded: a key switches off [key]'], '%s %s' % (st, r.transcript))
    st = r.power_on('', max_cycles=2_000_000_000)
    st = r.enter(': SQ DUP * ;\n5 SQ .\nBYE\n', max_cycles=2_000_000_000)
    check('real OS: Forth74 from the RAM', r.transcript[:1] and BANNER in r.transcript[0]
          and '25 [key]' in r.transcript, r.transcript)
    r.f.q = []                                  # the same image again: Forth74
    r.type('RUN "100.RAMLOAD"\n{CLR}101.FORTH74\nx')     # keeps its words
    st = r.m.run(8_000_000_000)
    st = r.power_on('', max_cycles=2_000_000_000)
    st = r.enter('7 SQ .\nBYE\n', max_cycles=2_000_000_000)
    check('real OS: the same again, warm', r.transcript[:1] and 'warm' in r.transcript[0]
          and '49 [key]' in r.transcript, r.transcript)
    r.m.cart_wp = True                          # BYE empties BASIC's memory: from
    r.f.q = []                                  # the drive again
    r.type('RUN "100.RAMLOAD"\n{CLR}100.HELLO\nx')
    r.m.run(2_000_000_000)
    check('real OS: refused while protected', r.transcript[-1:] == ['No 32K RAM to write in slot [key]']
          and r.m.power and bytes(r.mem[0x4000:0xC000]) == IMAGE, r.transcript)
    r.m.cart_wp = False
    r.f.q = []
    r.type('RUN\n\nx')
    st = r.m.run(8_000_000_000)
    r.m.sync_cart_ram()
    check('real OS: loads over Forth74', st == 'power off' and bytes(r.m.cart_ram) == HELLO,
          '%s %s' % (st, r.transcript[-3:]))
    st = r.power_on('', max_cycles=400_000_000)
    st = r.enter('x', keyword='HELLO', max_cycles=40_000_000)
    check('real OS: RUN "HELLO" from the RAM', r.transcript == ['HELLO FROM A CARTRIDGE [key]'],
          '%s %s' % (st, r.transcript))

    # RWRAM's transfer, under TI's ROMs, from blank RAM in an empty slot
    d = os.path.join(work, 'drive-rwram')
    os.makedirs(d)
    progs = {}
    for n, cmd, name in (('RWLOAD', 3, 'FORTH74R.bin'), ('RWSAVE', 4, 'SAVED.bin'),
                         ('RWCHECK', 12, 'FORTH74R.bin')):
        v, img, relocs = rwio(cmd, name)
        progs[n] = (0x4000 - len(img) + v['status'] - v['code'])
        with open(os.path.join(d, '100.' + n), 'wb') as f:
            f.write(ramcart.program_file(img, relocs))
    with open(os.path.join(d, '100.FORTH74R.bin'), 'wb') as f:
        f.write(RW)
    r = ti74sys.CartRun(roms[0], roms[1], b'', files_dir=d)
    r.m.insert(cart=b'', cart_ram=bytearray(random.Random(11).randrange(256)
                                            for _ in range(0x8000)))
    r.run_until_basic_prompt()

    def rw_run(n):
        r.f.q = []
        r.type('RUN "100.%s"\n' % n)
        r.m.run(4_000_000_000)
        r.m.sync_cart_ram()
        return r.mem[progs[n]]

    st = rw_run('RWLOAD')
    check("real OS: RWRAM's load", st == 0 and bytes(r.m.cart_ram) == IMAGE and r.m.power, st)
    r.power_on('', max_cycles=2_000_000_000)
    r.enter(': SQ DUP * ;\n5 SQ .\nBYE\n', max_cycles=2_000_000_000)
    check('real OS: Forth74 from it', r.transcript[:1] and BANNER in r.transcript[0]
          and '25 [key]' in r.transcript, r.transcript)
    st = rw_run('RWSAVE')
    with open(os.path.join(d, '100.SAVED.bin'), 'rb') as f:
        check("real OS: its save is FORTH74R.bin", st == 0 and f.read() == RW, st)
    st = rw_run('RWCHECK')
    check('real OS: its verify', st == 0, st)
    with open(os.path.join(d, '100.FORTH74R.bin'), 'wb') as f:
        f.write(RW[:-1] + b'\x00')
    st = rw_run('RWCHECK')
    check('real OS: a byte apart, status 24', st == 24, st)

shutil.rmtree(work, ignore_errors=True)
bad = results.count(False)
print('%d RAM cartridge checks, %d failed' % (len(results), bad))
sys.exit(1 if bad else 0)
