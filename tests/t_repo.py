#!/usr/bin/env python3
"""Checks across the repository that no single test makes: no library,
application or example redefines a word of the kernel; every source line
fits INCLUDE; every example and application has a program card; the
copies of a file kept for the tests match the original;
the root solver shared by three libraries is the same in all of them; the
ROM id is the hash of the image; and the ROM figures the documents give
are the build's.  Run after tools/build.py."""
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
results = []


def check(name, problems):
    results.append((name, not problems))
    print('%-40s %s' % (name, 'ok' if not problems else 'FAIL'))
    for p in problems[:12]:
        print('    ' + p)


def read(*path):
    with open(os.path.join(ROOT, *path), encoding='utf-8') as f:
        return f.read()


SOURCES = [(d, f) for d in ('lib', 'apps', 'examples')
           for f in sorted(os.listdir(os.path.join(ROOT, d)))]
sym = json.loads(read('build', 'forth74.json'))['symbols']
image = open(os.path.join(ROOT, 'build', 'forth74.bin'), 'rb').read()
BASE = sym['CART_BASE']


# --- the kernel's words, from the dictionary in the image
def kernel_words():
    words, a = set(), sym['__last_header']
    while a:
        n = image[a + 2 - BASE] & 0x1F
        words.add(image[a + 3 - BASE:a + 3 + n - BASE].decode('latin1').upper())
        a = image[a - BASE] << 8 | image[a + 1 - BASE]
    return words


def tokens(text):
    """Forth words in order, without comments and the text of strings."""
    out, i, n = [], 0, len(text)
    while i < n:
        if text[i].isspace():
            i += 1
            continue
        j = i
        while j < n and not text[j].isspace():
            j += 1
        t = text[i:j].upper()
        if t == '\\':
            k = text.find('\n', j)
            i = n if k < 0 else k
        elif t in ('(', '.('):
            k = text.find(')', j)
            i = n if k < 0 else k + 1
        elif t in ('S"', '."', 'C"', 'ABORT"', 'S\\"', ',"'):
            k = j + 1
            while k < n and text[k] != '"':
                k += 2 if t == 'S\\"' and text[k] == '\\' else 1
            i = k + 1
        else:
            out.append(t)
            if t in ('CHAR', '[CHAR]', "[']", "'", 'POSTPONE'):
                out.append('')              # the next word is taken, not defined
            i = j
    return out


DEFINERS = {':', 'CREATE', 'VARIABLE', '2VARIABLE', 'FVARIABLE', 'CONSTANT', '2CONSTANT',
            'FCONSTANT', 'VALUE', '2VALUE', 'FVALUE', 'DEFER', 'BUFFER:', 'MARKER', 'CODE',
            '+FIELD', 'FIELD:', 'CFIELD:', 'FFIELD:', 'SYNONYM'}
kernel = kernel_words()
problems = []
for d, f in SOURCES:
    toks = tokens(read(d, f))
    guarded, compiling = set(), False
    for k, t in enumerate(toks):
        if t == '[UNDEFINED]' and k + 1 < len(toks):
            guarded.add(toks[k + 1])        # defined only when the kernel lacks it
        if compiling:
            compiling = t not in (';', '[')
        elif t in (':NONAME', ']'):
            compiling = True
        elif t in DEFINERS and k + 1 < len(toks):
            compiling = t == ':'
            name = toks[k + 1]
            if name in kernel and name not in guarded:
                problems.append('%s/%s: %s %s redefines the kernel word' % (d, f, t, name))
check('no kernel word redefined (%d words)' % len(kernel), problems)

# --- INCLUDE reads lines of up to 128 characters
problems = ['%s/%s line %d: %d characters' % (d, f, i + 1, len(l))
            for d, f in SOURCES for i, l in enumerate(read(d, f).split('\n')) if len(l) > 128]
check('every source line fits INCLUDE', problems)

# --- the examples are meant to be read and changed on the TI-74 itself, so
# their lines fit the editor and the line editor: 80 characters
problems = ['examples/%s line %d: %d characters' % (f, i + 1, len(l))
            for d, f in SOURCES if d == 'examples'
            for i, l in enumerate(read(d, f).split('\n')) if len(l) > 80]
check('every example line fits the editor', problems)

# --- ASM reads lines of up to 80 characters, as the editor writes them;
# and no file of asm/ may take the name of one in lib/, apps/ or examples/,
# since all of them go on the drive as 100.NAME
problems = ['asm/%s line %d: %d characters' % (f, i + 1, len(l))
            for f in sorted(os.listdir(os.path.join(ROOT, 'asm')))
            for i, l in enumerate(read('asm', f).split('\n')) if len(l) > 80]
problems += ['asm/%s: also in %s' % (f, d) for f in sorted(os.listdir(os.path.join(ROOT, 'asm')))
             for d, g in SOURCES if g == f]
check('every asm/ line fits ASM; no name taken twice', problems)

# --- the program cards (docs/tools/progcards.py) have a card for every
# example, from the examples book, and every application, from
# docs/src/cards/apps.md, and the cards name nothing else
book = ''.join(read('docs', 'src', 'examples', f)
               for f in sorted(os.listdir(os.path.join(ROOT, 'docs', 'src', 'examples'))))
carded = set(re.findall(r'(?m)^## (\S+): .* \{#ex-', book))
carded_apps = set(re.findall(r'(?m)^## (\S+): ', read('docs', 'src', 'cards', 'apps.md')))
problems = ['examples/%s has no card' % f for f in sorted(os.listdir(os.path.join(ROOT, 'examples')))
            if f not in carded]
problems += ['apps/%s has no card' % f for f in sorted(os.listdir(os.path.join(ROOT, 'apps')))
             if f not in carded_apps]
problems += ['a card for %s, which is not a program' % n for n in sorted(carded | carded_apps)
             if not os.path.exists(os.path.join(ROOT, 'examples', n))
             and not os.path.exists(os.path.join(ROOT, 'apps', n))]
check('every example and application has a card', problems)

# --- tests/files keeps copies of examples for the session tests
problems = []
for name in sorted(os.listdir(os.path.join(ROOT, 'tests', 'files'))):
    if not name.startswith('100.'):
        continue
    for d in ('examples', 'lib', 'apps'):
        if os.path.exists(os.path.join(ROOT, d, name[4:])):
            if read('tests', 'files', name) != read(d, name[4:]):
                problems.append('tests/files/%s differs from %s/%s' % (name, d, name[4:]))
problems += ['examples/%s has no copy in tests/files, which the books\' sessions load' % f
             for d, f in SOURCES if d == 'examples'
             and not os.path.exists(os.path.join(ROOT, 'tests', 'files', '100.' + f))]
check('test copies match the examples', problems)

# --- CASHFLOW, FINANCE and BONDS each carry the root solver, for use alone
blocks = {}
for f in ('CASHFLOW', 'FINANCE', 'BONDS'):
    m = re.search(r'\[UNDEFINED\] FSOLVE \[IF\]\n(.*?)\[THEN\]', read('lib', f), re.S)
    blocks[f] = m.group(1) if m else None
problems = ['%s has no [UNDEFINED] FSOLVE block' % f for f, b in blocks.items() if b is None]
if not problems and len(set(blocks.values())) != 1:
    problems.append('the FSOLVE blocks differ: %s' % ', '.join(
        '%s %s' % (f, hashlib.sha1(b.encode()).hexdigest()[:8]) for f, b in blocks.items()))
check('the three solver copies are the same', problems)

# --- docs/SATTRACK-line-by-line.md quotes SATTRACK by line number
src = read('apps', 'SATTRACK').split('\n')
problems, blocks = [], 0
for m in re.finditer(r'### Lines? (\d+)(?:\u2013(\d+))?:[^\n]*\n+```forth\n(.*?)```',
                     read('docs', 'SATTRACK-line-by-line.md'), re.S):
    a, b = int(m.group(1)), int(m.group(2) or m.group(1))
    blocks += 1
    if m.group(3).rstrip('\n').split('\n') != src[a - 1:b]:
        problems.append('lines %d-%d are not as SATTRACK has them' % (a, b))
if blocks < 40:
    problems.append('only %d quoted blocks found' % blocks)
check('the SATTRACK notes quote it exactly', problems)

# --- the ROM id is the hash of the image made with the id as 0, so that an
# image keeps its id when it is rebuilt and any change to it gives a new one
with tempfile.TemporaryDirectory() as tmp:
    raw0 = os.path.join(tmp, 'id0.raw')
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'tms7asm.py'),
                        os.path.join(ROOT, 'src', 'forth74.asm'), '-o', raw0, '-D', 'ROMID=0'],
                       capture_output=True, text=True, cwd=ROOT)
    want = int.from_bytes(hashlib.sha1(open(raw0, 'rb').read()).digest()[:2], 'big') or 1 \
        if r.returncode == 0 else None
problems = [] if want == sym['ROMID'] else \
    ['the image has ROM id %04X, its hash gives %r' % (sym['ROMID'], want)]
check('ROM id is the hash of the image', problems)

# --- the ROM figures in the documents are the build's: the raw image, the
# bytes after it, and those that can hold code (the last 16 stay FFh and the
# CRC, as on TI's own cartridges)
used = os.path.getsize(os.path.join(ROOT, 'build', 'forth74.raw'))
free, room = 32768 - used, 32768 - 16 - used


def spaced(n):
    return '{:,}'.format(n).replace(',', ' ')


problems = []
want = '| ROM | %s of the 32 768 bytes used (%d more can hold code) |' % (spaced(used), room)
if want not in read('README.md'):
    problems.append('README lacks %r' % want)
newest = read('README.md').split('\n## New in ')[1].split('\n## ')[0]
if 'The ROM has %d bytes free, %d of them for code.' % (free, room) not in newest:
    problems.append('the newest release notes do not say %d bytes free, %d for code' % (free, room))
want = '%d of its 32 768 bytes are left for code' % room
if want not in read('docs', 'src', 'libraries', '01-using.md'):
    problems.append('the libraries guide lacks %r' % want)
check('ROM figures match the build (%d free)' % free, problems)

# --- one version everywhere: the banner the cartridge shows, the version
# the books are made for, and the newest release notes (2.3.2 shipped with
# 2.3.1's banner); and every banner quoted in the README and the books is
# the cartridge's own
problems = []
m = re.search(r'\." Forth74 (\d+\.\d+\.\d+) cold "', read('src', 'kernel.fth'))
banner = m.group(1) if m else None
warm = re.search(r'\." Forth74 (\d+\.\d+\.\d+) warm "', read('src', 'kernel.fth'))
if banner is None or warm is None or warm.group(1) != banner:
    problems.append('the kernel\'s cold and warm banners differ or are missing')
docs_version = re.search(r"^VERSION = '([\d.]+[a-z]?)'", read('docs', 'build_docs.py'), re.M).group(1)
newest = re.search(r'\n## New in (\S+)', read('README.md')).group(1)
for what, v in (('docs/build_docs.py VERSION', docs_version), ('the newest README notes', newest)):
    # 2.3.4a: new programs and documents on 2.3.4's cartridge
    if v != banner and not (v[:-1] == banner and v[-1:].isalpha()):
        problems.append('%s is %s, the cartridge %s' % (what, v, banner))
quoted = [('README.md', read('README.md'))]
for d, _, fs in os.walk(os.path.join(ROOT, 'docs', 'src')):
    quoted += [(os.path.relpath(os.path.join(d, f), ROOT), open(os.path.join(d, f), encoding='utf-8').read())
               for f in fs if f.endswith('.md')]
for name, text in quoted:
    for v in re.findall(r'Forth74 (\d+\.\d+\.\d+) (?:cold|warm) \d+ free', text):
        if v != banner:
            problems.append('%s quotes the banner of %s' % (name, v))
check('one version: cartridge %s, books and notes' % banner, problems)

# --- the website, which GitHub Pages serves from docs/: made from the
# sources as they are now (docs/build_site.py keeps their fingerprint), and
# every link and picture inside it goes to a page, file or heading there
problems = []
r = subprocess.run([sys.executable, os.path.join(ROOT, 'docs', 'build_site.py'), '--check',
                    '--no-sessions'], capture_output=True, text=True)
if r.returncode:
    problems += [l for l in r.stdout.split('\n') if l.strip()][-6:] or [r.stderr[-400:]]
check('the website is up to date and its links whole', problems)

bad = [n for n, ok in results if not ok]
print('%d repository checks, %d failed' % (len(results), len(bad)))
sys.exit(1 if bad else 0)
