#!/usr/bin/env python3
"""Build the cartridge and run every test: consistency across the
repository (no kernel word redefined, test copies, ROM id and figures),
assembler cross-check, CPU core,
core word set, system behaviour, random arithmetic, the float engine
against Python's decimal module, the elementary functions against mpmath,
the extra word sets, the examples (the first ten together, then every
example on its own with scripted input), the libraries and the
applications, every example in the manual, the tutorial, the examples
book and the libraries guide, the flash cartridge tool, the emulator's
peripherals, the sample cartridge of the developer's guide, and RAMLOAD,
which loads a cartridge image into RAM in the slot.

    python3 tests/run_all.py [FORTH2012-SUITE-DIR]

With the path of a forth2012-test-suite checkout (its src directory) the
official test programs run too.

With FORTH74_REAL=1 in the environment, everything that runs Forth74 runs
under TI's own ROMs (tools/ti74sys.py) instead of the model of the
operating system; TI74_ROMS names the folder that holds them.  When every
test passes under them, the run is recorded in tests/ti-roms-passed.txt,
which the release workflow asks for (tools/release.py)."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable


def step(name, args, expect=None):
    r = subprocess.run([PY] + args, capture_output=True, text=True, cwd=ROOT)
    out = r.stdout + r.stderr
    ok = r.returncode == 0 and (expect is None or expect in out)
    print('%-28s %s' % (name, 'ok' if ok else 'FAIL'))
    if not ok:
        print(out[-3000:])
    return ok


def examples():
    sys.path.insert(0, HERE)
    import session
    s = session.Session()
    s.enter('INCLUDE 100.HELLO\nINCLUDE 100.GRID\nINCLUDE 100.DOPPLER\nINCLUDE 100.SIEVE\n'
            'INCLUDE 100.LOG\nINCLUDE 100.GUESS\nGAME\n50\n25\n33\n'
            'COLD\n0 DWELL !\nINCLUDE 100.GCDIST\nS" FM18LV" S" JO01" PATH\n'
            'INCLUDE 100.ORBIT\n15.5E ORBIT\n60E 0.7E KEPLER\n'
            'INCLUDE 100.RFCALC\n25E W>DBM .F 2000E 145.9E FSPL .F\n')
    tr = s.t.transcript
    want = ['Hello from Forth74!', 'FN31pr', ' -7000 m/s  10090 Hz', ' -7000 m/s   3407 Hz',
            '  7000 m/s -10090 Hz', '1027 primes', 'reading 25',
            'log done', 'Got it in', '5973 km 49 deg', 'height 416.726 km', 'E 99.5511',
            '43.9794 141.752']
    missing = [w for w in want if not any(w in l for l in tr)]
    ok = not missing and not s.t.violations
    print('%-28s %s' % ('examples', 'ok' if ok else 'FAIL %s' % missing))
    if not ok:
        print('\n'.join(tr[-20:]))
    return ok


def f2012(suite):
    r = subprocess.run([PY, 'tests/t_f2012.py', suite, 'prelim', 'core', 'coreplus', 'coreext',
                        'double', 'exception', 'facility', 'locals', 'tools', 'fp-tofloat',
                        'fp-ak', 'fp-atan2-near'], capture_output=True, text=True, cwd=ROOT)
    out = r.stdout
    fails = sum(int(n) for n in __import__('re').findall(r'(\d+) failure messages', out))
    # every report must end with zero errors
    zero = out.count('Total                   0') + out.count('errors: 0') + out.count('#ERRORS: 0') \
        + out.count('0 tests failed')
    ok = r.returncode == 0 and fails == 0 and zero >= 11   # ak-fp-test prints no count
    print('%-28s %s' % ('Forth-2012 test suite', 'ok' if ok else 'FAIL'))
    if not ok:
        print(out[-3000:])
    return ok


if os.environ.get('FORTH74_REAL') == '1':
    sys.path.insert(0, HERE)
    import session
    if not session.roms_available():
        print("FORTH74_REAL=1, but TI's ROMs were not found: set TI74_ROMS to their folder")
        sys.exit(2)
    print("Under TI's own ROMs (FORTH74_REAL=1)")

results = [
    step('build', ['tools/build.py'], 'ROM id'),
    step('repository consistency', ['tests/t_repo.py'], ' 0 failed'),
    step('assembler vs MAME tables', ['tests/t_asm.py'], '0 problems'),
    step('CPU core', ['tests/t_cpu.py'], '0 failures'),
    step('core words (T{ }T)', ['tests/session.py', 'INCLUDE 100.TESTER', 'INCLUDE 100.CORE'], '0 errors in 174 tests'),
    step('system behaviour', ['tests/t_system.py'], '0 failed'),
    step('random arithmetic', ['tests/t_fuzz.py', '500', '9'], 'ok'),
    step('float engine vs decimal', ['tests/t_float.py', '300', '1'], ' 0 failures'),
    step('float functions vs mpmath', ['tests/t_fmath.py', '12', '1', '10'], '0 functions over'),
    step('floats, locals, tools...', ['tests/session.py', '0 DWELL !', 'INCLUDE 100.TESTER',
                                      'INCLUDE 100.EXTRA'], '0 errors in 74 tests'),
    examples(),
    step('every example, scripted', ['tests/t_examples.py'], ' 0 failed'),
    step('libraries (lib/)', ['tests/t_libs.py'], 'libraries: 0 failed'),
    step('applications (apps/)', ['tests/t_apps.py'], 'applications: 0 failed'),
    step('examples in the manuals', ['docs/build_docs.py', '--check'],
         'documentation examples: 0 differences'),
    step('sizes in the documents', ['tools/sizes.py', '--check'], 'sizes: 0 documents differ'),
    step('the website', ['docs/build_site.py', '--check'], 'website: 0 problems'),
    step('flash cart tool', ['tests/t_flashcart.py'], '0 failed'),
    step('emulator peripherals', ['tests/t_emulator.py'], ' 0 failed'),
    step('website emulator vs models', ['tests/t_webemu.py'], 'webemu: 0 failed'),
    step('sample cartridge (devkit)', ['tests/t_devkit.py'], '0 failed'),
    step('RAM cartridge loader', ['tests/t_ramcart.py'], ' 0 failed'),
]
if len(sys.argv) > 1:
    results.append(f2012(sys.argv[1]))
if all(results) and os.environ.get('FORTH74_REAL') == '1':
    # GitHub cannot make this run: the release workflow publishes a version
    # only once it is recorded, for the cartridge and programs as they are
    sys.path.insert(0, os.path.join(ROOT, 'tools'))
    import release
    print('recorded in %s' % release.record())
print('ALL PASSED' if all(results) else 'SOME FAILED')
sys.exit(0 if all(results) else 1)
