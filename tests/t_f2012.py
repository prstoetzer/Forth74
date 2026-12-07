#!/usr/bin/env python3
"""
t_f2012.py - run Gerry Jackson's Forth-2012 test suite on the cartridge.

    python3 tests/t_f2012.py SUITE-DIR [group ...]

SUITE-DIR is a checkout of https://github.com/gerryjackson/forth2012-test-suite
(its src directory).  Each group runs in a fresh session: the test files
are copied to the emulated DockBus device as 100.NAME and INCLUDEd.  The
dictionary has about 6 KB, so each word set runs on its own.  A few lines
that need words Forth74 does not have (IEEE SF!/DF!, NaN and infinity,
DELETE-FILE and friends) are left out; see SKIP.
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import session

FILES = os.path.join(HERE, 'files_f2012')

# group: (files to include in order, how errors are counted)
GROUPS = {
    'prelim':    ['prelimtest.fth'],
    'core':      ['tester.fr', 'core.fr'],
    'coreplus':  ['tester.fr', 'utilities.fth', 'coreplustest.fth'],
    'coreext':   ['tester.fr', 'utilities.fth', 'errorreport.fth', 'coreexttest.fth'],
    'double':    ['tester.fr', 'utilities.fth', 'errorreport.fth', 'doubletest.fth'],
    'exception': ['tester.fr', 'utilities.fth', 'errorreport.fth', 'exceptiontest.fth'],
    'facility':  ['tester.fr', 'utilities.fth', 'errorreport.fth', 'facilitytest.fth'],
    'locals':    ['tester.fr', 'utilities.fth', 'errorreport.fth', 'localstest.fth'],
    'tools':     ['tester.fr', 'utilities.fth', 'errorreport.fth', 'toolstest.fth'],
    'string':    ['tester.fr', 'utilities.fth', 'errorreport.fth', 'stringtest.fth'],
    'fp-tofloat': ['fp/ttester.fs', 'fp/to-float-test.4th'],
    'fp-zero':   ['fp/ttester.fs', 'fp/fpzero-test.4th'],
    'fp-ak':     ['fp/ttester.fs', 'fp/ak-fp-test.fth'],
    'fp-atan2':  ['fp/ttester.fs', 'fp/fatan2-test.fs'],
    'fp-atan2-near': ['fp/ttester.fs', 'fp/fatan2-test.fs'],   # tolerance 1E-12
    'fp-paranoia': ['fp/paranoia.4th'],
}

# lines dropped from a file: (file, regex)
SKIP = [
    ('fp/ak-fp-test.fth', r'(?i)(^|\s)(sf!|sf@|df!|df@|sfloats|dfloats)(\s|$)'),  # IEEE formats
    ('fp/ak-fp-test.fth', r'fmem cell\+ @'),                   # goes with them
    ('fp/fatan2-test.fs', r'NaN|Inf'),                         # no NaN / infinity
    ('fp/fatan2-test.fs', r'-0e'),                             # no signed zero
]

# the suite's REPORT-ERRORS lines come out as "Name  count"
MEM = {}


def stage(suite, name):
    """Copy a test file to the device as 100.<short name>, minus SKIP lines."""
    short = re.sub(r'[^A-Z0-9]', '', os.path.basename(name).split('.')[0].upper())[:12]
    if name.endswith('ttester.fs'):
        short = 'TTESTER'
    dst = '100.' + short
    lines = open(os.path.join(suite, name), encoding='latin-1').read().split('\n')
    pats = [re.compile(p) for f, p in SKIP if f == name]
    out = []
    for l in lines:
        if any(p.search(l) for p in pats):
            out.append('')
        else:
            out.append(l.rstrip('\r'))
    with open(os.path.join(FILES, dst), 'w', encoding='latin-1') as f:
        f.write('\n'.join(out) + '\n')
    return dst


PRELUDE = '''\\ the constants core.fr defines, which the later test files use
0 CONSTANT 0S  0 INVERT CONSTANT 1S  1S 1 RSHIFT INVERT CONSTANT MSB
0 INVERT CONSTANT MAX-UINT  0 INVERT 1 RSHIFT CONSTANT MAX-INT
0 INVERT 1 RSHIFT INVERT CONSTANT MIN-INT  0 INVERT 1 RSHIFT CONSTANT MID-UINT
0 INVERT 1 RSHIFT INVERT CONSTANT MID-UINT+1  0S CONSTANT <FALSE>  1S CONSTANT <TRUE>
'''


def run(suite, group):
    names = [stage(suite, f) for f in GROUPS[group]]
    if group not in ('prelim', 'core') and not group.startswith('fp'):
        with open(os.path.join(FILES, '100.CORECONST'), 'w') as f:
            f.write(PRELUDE)
        names.insert(1, '100.CORECONST')
    s = session.Session(files_dir=FILES)
    keys = '0 DWELL !\n' + ''.join('INCLUDE %s\n' % n for n in names)
    if group == 'core':
        keys += 'Hello from the ACCEPT test\n'
    if group == 'fp-atan2-near':
        keys = keys.replace('INCLUDE 100.FATAN2TEST', 'SET-NEAR INCLUDE 100.FATAN2TEST')
    if 'errorreport.fth' in GROUPS[group]:
        keys += 'REPORT-ERRORS\n'
    elif 'tester.fr' in GROUPS[group]:
        keys += '#ERRORS @ .( errors: ) .\n'
    keys += 'UNUSED . .( bytes free)\n'
    s.enter(keys, max_cycles=4_000_000_000)
    return s


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    suite = argv[0]
    groups = argv[1:] or list(GROUPS)
    if os.path.isdir(FILES):
        shutil.rmtree(FILES)
    os.makedirs(FILES)
    for g in groups:
        s = run(suite, g)
        tr = s.t.transcript
        text = '\n'.join(l for l in tr if not l.startswith('> '))
        print('=' * 20, g, '| %.1f s at 2 MHz' % (s.t.cpu.icount / 2e6))
        open(os.path.join(FILES, g + '.log'), 'w').write(text)
        flat = text.replace('\n', '')
        bad = re.findall(r'(INCORRECT RESULT|WRONG NUMBER OF RESULTS|INCORRECT FP RESULT|NUMBER OF[A-Z ]*RESULTS?[A-Z ]*:)', flat)
        print('   %d failure messages' % len(bad))
        print(text[-700:])
        for v in s.t.violations:
            print('VIOLATION', v)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
