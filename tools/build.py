#!/usr/bin/env python3
"""
build.py - build the Forth74 cartridge.

    python3 tools/build.py

  1. metacompile src/kernel.fth src/float.fth ... -> src/kernel_hl.asm
  2. assemble src/forth74.asm   -> build/forth74.raw, .lst, .json
  3. pad to 32 KB and write the CRC -> build/forth74.bin
  4. the files that load it into RAM in the slot from a drive (tools/ramcart.py)
                                -> build/RAMLOAD, build/FORTH74, and for TI's
                                   RWRAM build/FORTH74R.bin

The ROM id written into RAM with the dictionary is a hash of the image,
so a dictionary made by a different build is never taken for a valid one,
and the same image always has the same id.
"""
import hashlib
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'src')
OUT = os.path.join(ROOT, 'build')
TOOLS = os.path.join(ROOT, 'tools')
FTH = ('kernel.fth', 'ftables.fth', 'float.fth', 'tools.fth')      # high-level sources, in this order


def run(args):
    r = subprocess.run([sys.executable] + args, capture_output=True, text=True)
    if r.stdout.strip():
        print(r.stdout.strip())
    if r.returncode:
        print(r.stderr.strip(), file=sys.stderr)
        sys.exit(r.returncode)


def main():
    os.makedirs(OUT, exist_ok=True)
    asm = [os.path.join(SRC, f) for f in ('forth74.asm', 'hal.asm', 'prims.asm', 'float.asm')]
    fth = [os.path.join(SRC, f) for f in FTH]
    run([os.path.join(TOOLS, 'meta.py')] + fth +
        ['--asm'] + asm + ['-o', os.path.join(SRC, 'kernel_hl.asm')])
    def assemble(romid):
        run([os.path.join(TOOLS, 'tms7asm.py'), os.path.join(SRC, 'forth74.asm'),
             '-o', os.path.join(OUT, 'forth74.raw'), '-l', os.path.join(OUT, 'forth74.lst'),
             '-s', os.path.join(OUT, 'forth74.json'), '-D', 'ROMID=%d' % romid])
    # The ROM id is a hash of the image itself, built once with the id as 0:
    # any change to the code made, from the sources or from the tools that
    # turn them into code, gives a new id, and an unchanged image keeps its id.
    assemble(0)
    h = hashlib.sha1(open(os.path.join(OUT, 'forth74.raw'), 'rb').read())
    romid = int.from_bytes(h.digest()[:2], 'big') or 1
    assemble(romid)
    run([os.path.join(TOOLS, 'mkcart.py'), 'build', os.path.join(OUT, 'forth74.raw'),
         os.path.join(OUT, 'forth74.bin')])
    print('ROM id %04X' % romid)
    run([os.path.join(TOOLS, 'ramcart.py'), 'prog', os.path.join(OUT, 'RAMLOAD')])
    run([os.path.join(TOOLS, 'ramcart.py'), 'hex', os.path.join(OUT, 'forth74.bin'),
         os.path.join(OUT, 'FORTH74')])
    run([os.path.join(TOOLS, 'ramcart.py'), 'rwram', os.path.join(OUT, 'forth74.bin'),
         os.path.join(OUT, 'FORTH74R.bin')])


if __name__ == '__main__':
    main()
