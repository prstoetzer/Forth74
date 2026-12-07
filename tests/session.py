#!/usr/bin/env python3
"""
session.py - drive the Forth74 cartridge in the emulator.

    python3 tests/session.py 'line 1' 'line 2' ...      type lines, show the display
    python3 tests/session.py -f keys.txt                 keystrokes from a file

The transcript shows each display frame; "> text" lines are what was typed,
"[key]" marks a frame left up until a key was pressed.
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


class Session:
    """One TI-74 with the cartridge.  RAM persists across enter() calls,
    like the real machine's constant memory."""

    def __init__(self, files_dir=None, seed=1, dwell=None):
        self.syms = symbols()
        self.files_dir = files_dir or os.path.join(HERE, 'files')
        self.t = tms7emu.TI74(open(BIN, 'rb').read(), files_dir=self.files_dir, seed=seed)
        self.dwell = dwell

    def enter(self, keys, max_cycles=400_000_000):
        """RUN "FORTH" at the BASIC prompt (enter the cartridge) and feed keys."""
        t = self.t
        t.transcript = []
        t.keys = []
        t.type(keys)
        t.enter(self.syms['cart_entry'])
        if self.dwell is not None:
            # set DWELL once the system block is valid (after boot)
            pass
        r = t.run(max_cycles=max_cycles)
        return r

    def output(self):
        return self.t.transcript


def main(argv):
    if argv and argv[0] == '-f':
        keys = open(argv[1]).read()
    else:
        keys = ''.join(l + '\n' for l in argv)
    s = Session()
    r = s.enter(keys)
    print('\n'.join(s.output()))
    t = s.t
    print('-- %s | %d cycles (~%.2f s at 2 MHz) | max SP at OS calls r%d, max SP r%d | %d OS calls'
          % (r, t.cpu.icount, t.cpu.icount / 2e6, t.max_sp_os, t.max_sp, t.os_calls))
    for v in t.violations:
        print('VIOLATION', v)
    if not t.editor_flag_ok:
        print('WARNING: editor flags not set as Learn PASCAL sets them')


if __name__ == '__main__':
    main(sys.argv[1:])
