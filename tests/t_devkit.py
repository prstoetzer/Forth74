#!/usr/bin/env python3
"""Build devkit/hello.asm, the sample cartridge of the developer's guide,
and run its two keywords under emulation: the header and keyword table
must decode, the CRC must check, and HELLO and ECHO must show what the
guide says they show, without breaking any of the emulator's rules."""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import tms7emu  # noqa: E402

work = tempfile.mkdtemp(prefix='devkit-')
raw, img, sym = (os.path.join(work, n) for n in ('hello.raw', 'hello.bin', 'hello.json'))
py = sys.executable
subprocess.run([py, os.path.join(ROOT, 'tools', 'tms7asm.py'), os.path.join(ROOT, 'devkit', 'hello.asm'),
                '-o', raw, '-s', sym], check=True, capture_output=True)
subprocess.run([py, os.path.join(ROOT, 'tools', 'mkcart.py'), 'build', raw, img],
               check=True, capture_output=True)
info = subprocess.run([py, os.path.join(ROOT, 'tools', 'mkcart.py'), 'info', img],
                      check=True, capture_output=True, text=True).stdout
results = []


def check(name, ok, extra=''):
    results.append(ok)
    print('%-34s %s' % (name, 'ok' if ok else 'FAIL\n    ' + extra))


check('header and keywords decode', 'keyword HELLO' in info and 'keyword ECHO' in info
      and 'flags 1E' in info, info)
check('CRC', ' OK' in info, info)

syms, _ = tms7emu.load_symbols(sym)


def run(entry, keys):
    t = tms7emu.TI74(open(img, 'rb').read(), files_dir=os.path.join(work, 'files'), strict=False)
    t.type(keys)
    t.enter(syms[entry])
    t.run(max_cycles=5_000_000)
    return t


t = run('hello', 'x')
check('HELLO', t.transcript == ['HELLO FROM A CARTRIDGE [key]'] and t.stopped == 'BYE'
      and not t.violations, str(t.transcript + t.violations))

t = run('echo', 'Hello, TI-74!\nx')
check('ECHO', t.transcript == ['> Hello, TI-74!', '!47-IT ,olleH [key]'] and t.stopped == 'BYE'
      and t.editor_flag_ok and not t.violations, str(t.transcript + t.violations))

t = run('echo', 'A' * 40 + '\nx')         # longer than the display: 31 shown
check('ECHO, a long line', t.transcript[-1] == 'A' * 31 + ' [key]' and not t.violations,
      str(t.transcript + t.violations))

t = run('echo', 'abc{BREAK}')
check('ECHO, BREAK', t.stopped == 'BYE' and t.transcript == ['> abc {BREAK}']
      and not t.violations, str(t.transcript + t.violations))

t = run('echo', '\n')
check('ECHO, an empty line', t.stopped == 'BYE' and not t.violations, str(t.transcript))

t = run('echo', 'ab{OFF}')
check('ECHO, OFF switches off', t.stopped == 'OFF' and not t.violations, str(t.transcript))

# The same under TI's own ROMs, when they are at hand (TI74_ROMS)
import ti74sys  # noqa: E402
try:
    roms = ti74sys.find_roms()
except FileNotFoundError:
    roms = None
    print('(TI\'s ROMs not found: real-OS checks skipped)')
if roms:
    r = ti74sys.CartRun(roms[0], roms[1], open(img, 'rb').read(),
                        files_dir=os.path.join(work, 'files'))
    st = r.enter('x', keyword='HELLO', max_cycles=20_000_000)
    check('real OS: HELLO', r.transcript == ['HELLO FROM A CARTRIDGE [key]'] and st == 'BYE',
          '%s %s' % (st, r.transcript))
    st = r.enter('Hello, TI-74!\nx', keyword='ECHO', max_cycles=40_000_000)
    check('real OS: ECHO', r.transcript == ['> Hello, TI-74!', '!47-IT ,olleH [key]'] and st == 'BYE',
          '%s %s' % (st, r.transcript))
    st = r.enter('A' * 40 + '\nx', keyword='ECHO', max_cycles=40_000_000)
    check('real OS: ECHO, a long line', r.transcript[-1:] == ['A' * 31 + ' [key]'],
          '%s %s' % (st, r.transcript))
    st = r.enter('abc{BREAK}', keyword='ECHO', max_cycles=20_000_000)
    check('real OS: ECHO, BREAK', st == 'BYE' and r.transcript == ['> abc {BREAK}'],
          '%s %s' % (st, r.transcript))
    st = r.enter('ab{OFF}', keyword='ECHO', max_cycles=20_000_000)
    check('real OS: ECHO, OFF switches off', st == 'OFF' and not r.m.power,
          '%s %s' % (st, r.transcript))
    st = r.enter('x', keyword='HELLO', max_cycles=40_000_000)
    check('real OS: HELLO after ON', st == 'BYE' and r.transcript == ['HELLO FROM A CARTRIDGE [key]'],
          '%s %s' % (st, r.transcript))

bad = results.count(False)
print('%d devkit checks, %d failed' % (len(results), bad))
sys.exit(1 if bad else 0)
