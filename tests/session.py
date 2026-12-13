#!/usr/bin/env python3
"""
session.py - drive the Forth74 cartridge in the emulator.

    python3 tests/session.py 'line 1' 'line 2' ...      type lines, show the display
    python3 tests/session.py -f keys.txt                 keystrokes from a file
    python3 tests/session.py --real ...                  run under TI's own ROMs

The transcript shows each display frame; "> text" lines are what was typed,
"[key]" marks a frame left up until a key was pressed.

By default the operating system is tms7emu.py's model of it.  With
FORTH74_REAL=1 in the environment (or --real), every Session runs the
cartridge under TI's own ROMs instead (tools/ti74sys.py): RUN "FORTH" is
typed at the BASIC prompt and the keys go in through the keyboard matrix.
The ROM images are not part of the repository; TI74_ROMS names the
directory that holds them.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import tms7emu

BIN = os.path.join(ROOT, 'build', 'forth74.bin')
SYM = os.path.join(ROOT, 'build', 'forth74.json')


def symbols():
    with open(SYM) as f:
        return json.load(f)['symbols']


def real_os():
    return os.environ.get('FORTH74_REAL') == '1'


def roms_available():
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import ti74sys
    try:
        ti74sys.find_roms()
        return True
    except FileNotFoundError:
        return False


class Session:
    """One TI-74 with the cartridge.  RAM persists across enter() calls,
    like the real machine's constant memory."""

    def __init__(self, files_dir=None, seed=1, dwell=None, real=None):
        self.syms = symbols()
        self.files_dir = files_dir or os.path.join(HERE, 'files')
        self.real = real_os() if real is None else real
        if self.real:
            import ti74sys
            cpu, sysr, _ = ti74sys.find_roms()
            self.t = ti74sys.CartRun(cpu, sysr, open(BIN, 'rb').read(), files_dir=self.files_dir)
        else:
            self.t = tms7emu.TI74(open(BIN, 'rb').read(), files_dir=self.files_dir, seed=seed)
        self.dwell = dwell

    def enter(self, keys, max_cycles=400_000_000):
        """RUN "FORTH" at the BASIC prompt (enter the cartridge) and feed keys."""
        t = self.t
        if self.real:
            return t.enter(keys, max_cycles=max_cycles)
        t.transcript = []
        t.keys = []
        t.type(keys)
        t.enter(self.syms['cart_entry'])
        if self.dwell is not None:
            # set DWELL once the system block is valid (after boot)
            pass
        r = t.run(max_cycles=max_cycles)
        return r

    def power_on(self, keys='', max_cycles=400_000_000):
        """Switch off and on, then feed keys.  With TI's ROMs this is the
        real thing; the model starts at @F, the keyword the OS starts at
        power-on, as the power-on routine would."""
        t = self.t
        if self.real:
            return t.power_on(keys, max_cycles=max_cycles)
        t.transcript = []
        t.keys = []
        t.type(keys)
        t.enter(self.syms['auto_entry'])
        return t.run(max_cycles=max_cycles)

    def output(self):
        return self.t.transcript


def main(argv):
    if argv and argv[0] == '--real':
        os.environ['FORTH74_REAL'] = '1'
        argv = argv[1:]
    if argv and argv[0] == '-f':
        keys = open(argv[1]).read()
    else:
        keys = ''.join(l + '\n' for l in argv)
    if real_os() and not roms_available():
        sys.exit("FORTH74_REAL=1, but TI's ROMs were not found: set TI74_ROMS to their folder")
    s = Session()
    r = s.enter(keys)
    print('\n'.join(s.output()))
    t = s.t
    deepest = ', max SP r%d' % t.max_sp if not s.real else ''
    print('-- %s | %d cycles (~%.2f s at 2 MHz) | max SP at OS calls r%d%s | %d OS calls%s'
          % (r, t.cpu.icount, t.cpu.icount / 2e6, t.max_sp_os, deepest, t.os_calls,
             " | under TI's ROMs" if s.real else ''))
    for v in t.violations:
        print('VIOLATION', v)
    if not t.editor_flag_ok:
        print('WARNING: editor flags not set as Learn PASCAL sets them')


if __name__ == '__main__':
    main(sys.argv[1:])
