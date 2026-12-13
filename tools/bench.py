#!/usr/bin/env python3
"""bench - time the BASIC/Forth74 benchmarks on an emulated TI-74.

Each benchmark is a TI-74 BASIC program in bench/basic and a Forth74 word
of the same name in bench/FORTHBM, running the same algorithm.  This tool
boots a TI-74 with TI's own ROMs (which you supply: --roms or TI74_ROMS)
and the Forth74 cartridge, types each BASIC program and RUNs it, then
starts Forth74, loads FORTHBM and runs each word, counting the
processor's cycles from the ENTER that starts each one to the moment it
waits for a key again.  Seconds are cycles at 2 MHz.

  bench.py                       the table, at full speed
  bench.py --slow 4              as if slow memory ran four times slower
  bench.py --only SIEVE,QUEENS   some of them
  bench.py --markdown out.md     also write the table to a file

The emulator counts every cycle of the processor, but how much the
TI-74's clock divider slows code running from the system ROM and the
cartridge has not been measured (the developer's guide explains).
At --slow 4 BASIC's arithmetic hardly slows down (it runs largely from
the processor's own ROM, which the divider does not touch), while
Forth74, which runs from the cartridge, takes four times as long, so not
only the seconds but the ratios between the two depend on it: compare a
run at full speed with one at --slow 4.  Run the same programs on a
real TI-74 with a stopwatch to fill in the hardware columns.
"""
import argparse
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from ti74sys import CartRun, find_roms  # noqa: E402

# name, BASIC check (immediate PRINT), Forth word's result printer, what it does
BENCHES = [
    ('BM1', 'K', '.', 'empty FOR loop, 1000 times'),
    ('BM2', 'K', '.', 'counting loop with IF ... THEN'),
    ('BM3', 'K;A', '. A F@ F.', 'BM2 with A=K/K*K+K-K'),
    ('BM4', 'K;A', '. A F@ F.', 'BM2 with A=K/2*3+4-5'),
    ('BM5', 'K;A', '. A F@ F.', 'BM4 with a subroutine call'),
    ('BM6', 'K;A', '. A F@ F.', 'BM5 with an inner loop of 5'),
    ('BM7', 'K;M(5)', '. M 5 FLOATS + F@ F.', 'BM6 storing into an array'),
    ('BM8', 'K;C', '. C F@ F.', 'powers, logarithms and sines, 100 times'),
    ('SIEVE', 'N', '.', 'sieve of Eratosthenes to 500'),
    ('SAVAGE', 'A', 'F.', 'Savage: TAN(ATN(EXP(LN(SQR(A*A)))))+1, 250 times'),
    ('BUBBLE', 'A(1);A(100)', 'SWAP . .', 'bubble sort of 100 numbers'),
    ('QUEENS', 'S', '.', 'all solutions to six queens, by backtracking'),
    ('PRIMES', 'C', '.', 'primes to 1000 by trial division'),
    ('STRS', 'C$', 'TYPE', 'build 50 letters, then reverse them'),
]


class Bench:
    def __init__(self, roms, slow, files):
        cpu, sysr, self.desc = find_roms(roms)
        cart = open(os.path.join(ROOT, 'build', 'forth74.bin'), 'rb').read()
        self.r = CartRun(cpu, sysr, cart, files_dir=files)
        self.m = self.r.m
        self.m.slow_memory = slow
        self.r.run_until_basic_prompt()

    def keys(self, k, limit=4_000_000_000):
        """Type k and run until the TI-74 waits for a key that is not there.
        Returns the cycles taken and the display frames seen."""
        r, m = self.r, self.m
        r.f.q = []
        r.transcript = []
        r.type(k)
        c0 = m.cpu.icount
        frames = []
        while True:
            res = m.run(250_000)
            t = m.lcd.text().rstrip()
            if t and (not frames or frames[-1] != t):
                frames.append(t)
            if res != 'cycles' or m.cpu.icount - c0 > limit:
                break
        r.flush()
        return m.cpu.icount - c0, frames + [l for l in r.transcript if not l.startswith('> ')]

    def basic(self, name, check):
        lines = open(os.path.join(ROOT, 'bench', 'basic', name + '.txt')).read()
        self.keys('NEW\n10 REM\n')
        base, _ = self.keys('RUN\n')
        self.keys('NEW\n' + lines.strip() + '\n')
        cyc, _ = self.keys('RUN\n')
        _, frames = self.keys('PRINT ' + check + '\n')
        self.keys('\n')
        return cyc - base, frames[-1].strip() if frames else ''

    def forth_setup(self):
        r = self.r
        r.enter('0 DWELL !\nINCLUDE 100.STRINGS\nINCLUDE 100.FORTHBM\n',
                max_cycles=6_000_000_000)
        self.r.at_basic = False

    def forth(self, name, show):
        self.keys('\n')
        base, _ = self.keys('\n')
        cyc, _ = self.keys(name + '\n')
        _, frames = self.keys(show + '\n')
        return cyc - base, frames[-1].replace('[key]', '').strip() if frames else ''


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--roms', help="TI's ROMs: a folder, or CPU,SYSTEM files (default $TI74_ROMS)")
    ap.add_argument('--slow', type=float, default=1.0,
                    help='how many times slower code runs from slow memory (default 1)')
    ap.add_argument('--only', help='comma-separated benchmark names')
    ap.add_argument('--markdown', help='also write the table to this file')
    a = ap.parse_args(argv)
    only = set(a.only.upper().split(',')) if a.only else None
    files = tempfile.mkdtemp(prefix='bench')
    for src in (os.path.join(ROOT, 'bench', 'FORTHBM'), os.path.join(ROOT, 'lib', 'STRINGS')):
        shutil.copy(src, os.path.join(files, '100.' + os.path.basename(src)))
    b = Bench(a.roms, a.slow, files)
    rows = []
    todo = [x for x in BENCHES if not only or x[0] in only]
    for name, check, show, what in todo:
        cyc, res = b.basic(name, check)
        rows.append([name, what, cyc / 2e6, res])
        print('BASIC  %-7s %8.2f s  %s' % (name, cyc / 2e6, res), flush=True)
    b.forth_setup()
    for row, (name, check, show, what) in zip(rows, todo):
        cyc, res = b.forth(name, show)
        row += [cyc / 2e6, res]
        print('Forth  %-7s %8.2f s  %s' % (name, cyc / 2e6, res), flush=True)
    out = ['| Benchmark | What it does | BASIC (s) | Forth74 (s) | Forth74 faster | '
           'BASIC on hardware | Forth74 on hardware |',
           '|---|---|---:|---:|---:|---:|---:|']
    for name, what, tb, rb, tf, rf in rows:
        out.append('| %s | %s | %.2f | %.2f | %.1f times | | |' % (name, what, tb, tf, tb / tf if tf else 0))
    out.append('')
    out.append('Emulated with TI\'s ROMs (%s); slow memory factor %g.' % (b.desc, a.slow))
    print('\n'.join(out))
    print('\nResults: ' + '; '.join('%s BASIC %s, Forth %s' % (r[0], r[3], r[5]) for r in rows))
    if a.markdown:
        open(a.markdown, 'w').write('\n'.join(out) + '\n')
    shutil.rmtree(files, ignore_errors=True)


if __name__ == '__main__':
    main()
