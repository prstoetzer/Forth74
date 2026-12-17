#!/usr/bin/env python3
"""
sizes.py - the bytes of dictionary each library, application and example
takes, measured on the emulated cartridge, written into the documents.

    python3 tools/sizes.py           measure and rewrite the figures
    python3 tools/sizes.py --check   measure and show what differs

Each one is loaded into a cold Forth74 after what it needs (the files a
source names in its own "Load X first" line), and its size is what
UNUSED goes down by.  The figures go into the tables of the libraries
guide, the examples guide, the assembly language guide and README.md,
the sentences of the examples guide that say what an example takes, and
the chapters on the editor and on DOS.
Run tools/build.py first.
"""
import os
import re
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
import session                                       # noqa: E402

FOLDERS = ('lib', 'apps', 'examples')
NEEDS = re.compile(r'Load (\S+)(?: or \S+)? first\)')


def names(folder):
    return sorted(os.listdir(os.path.join(ROOT, folder)))


def where(name):
    return next(f for f in FOLDERS if os.path.exists(os.path.join(ROOT, f, name)))


def needs(name):
    """What a source must have loaded before it, in order."""
    out = []
    for n in NEEDS.findall(open(os.path.join(ROOT, where(name), name)).read()):
        for m in needs(n) + [n]:
            if m not in out:
                out.append(m)
    return out


def measure(items):
    """{name: (own bytes, free after, cold free)} for each name."""
    out = {}
    with tempfile.TemporaryDirectory() as tmp:
        for folder in FOLDERS:
            for n in names(folder):
                shutil.copy(os.path.join(ROOT, folder, n), os.path.join(tmp, '100.' + n))
        for name in items:
            load = needs(name) + [name]
            s = session.Session(files_dir=tmp)
            s.enter('0 DWELL !\nUNUSED .\n' + ''.join('INCLUDE 100.%s\nUNUSED .\n' % n for n in load),
                    max_cycles=3_000_000_000)
            got, it = [], iter(l.replace(' [key]', '') for l in s.t.transcript)
            for l in it:
                if l == '> UNUSED .':
                    got.append(int(next(it).split()[0]))
            if len(got) != len(load) + 1 or s.t.violations:
                sys.exit('%s did not load: %r' % (name, s.t.transcript[-6:]))
            out[name] = (got[-2] - got[-1], got[-1], got[0])
    return out


def grid(rows, cols):
    """rows of cells, laid out down the columns first."""
    per = -(-len(rows) // cols)
    lines = []
    for r in range(per):
        line = []
        for c in range(cols):
            k = c * per + r
            line += rows[k] if k < len(rows) else [''] * len(rows[0])
        lines.append('| ' + ' | '.join(line) + ' |')
    return lines


def table(text, head, new_rows):
    """text with the table that starts at the line head given new rows."""
    lines = text.split('\n')
    i = lines.index(head)
    j = i + 2
    while j < len(lines) and lines[j].startswith('|'):
        j += 1
    return '\n'.join(lines[:i + 2] + new_rows + lines[j:])


def rewrite(m):
    """{path: new text} for every document the figures go into."""
    out = {}
    libs, apps, exs = names('lib'), names('apps'), names('examples')

    p = os.path.join(ROOT, 'docs', 'src', 'libraries', '01-using.md')
    t = open(p).read()
    t = re.sub(r'- `lib` holds \d+ libraries', '- `lib` holds %d libraries' % len(libs), t)
    t = table(t, '| Library | Bytes | Library | Bytes | Library | Bytes |',
              grid([['`%s`' % n, str(m[n][0])] for n in libs], 3))
    order = ['SATTRACK', 'SATTIME', 'SATKEY', 'ORBITAL', 'EQX', 'SKY', 'LOGBOOK', 'ADIFCHK', 'MINIMUF', 'AGENDA',
             'SOLVER', 'SCICALC', 'PROGCALC', 'TVMCALC', 'CASHCALC', 'BIZCALC', 'LEDGER', 'FOODLOG',
             'EXLOG', 'BODYLOG', 'FITCALC', 'INTERVAL', 'VAULT', 'DOS']
    last = ['ORBVIEW', 'ASM', 'MONITOR', 'ASCII', 'TICHAR', 'TI99REF']
    order += [a for a in apps if a not in order + last] + last
    t = table(t, '| Application | Bytes | With | Free after |',
              ['| `%s` | %d | %s | %d |' % (a, m[a][0], ', '.join('`%s`' % n for n in needs(a)),
                                          m[a][1]) for a in order])
    out[p] = t

    p = os.path.join(ROOT, 'docs', 'src', 'examples', '01-using.md')
    t = open(p).read()
    head = '| Example | Bytes | Needs | Example | Bytes | Needs |'
    known = {}
    for l in t.split('\n')[t.split('\n').index(head) + 2:]:
        if not l.startswith('|'):
            break
        cells = [c.strip() for c in l.strip('|').split('|')]
        for k in range(0, len(cells) - 2, 3):
            if cells[k]:
                known[cells[k].strip('`')] = cells[k + 2]
    out[p] = table(t, head, grid([['`%s`' % n, str(m[n][0]), known.get(n, '')] for n in exs], 2))

    folder = os.path.join(ROOT, 'docs', 'src', 'examples')
    for f in sorted(os.listdir(folder)):
        p = os.path.join(folder, f)
        parts = re.split(r'(?m)^(## \S+:.*)$', out.get(p, open(p).read()))
        for k in range(1, len(parts), 2):
            name = parts[k][3:].split(':')[0]
            if name in m:
                parts[k + 1] = re.sub(r'takes(\s+)\d+(\s+)bytes',
                                      lambda x: 'takes%s%d%sbytes' % (x.group(1), m[name][0], x.group(2)),
                                      parts[k + 1], count=1)
        out[p] = ''.join(parts)

    p = os.path.join(ROOT, 'docs', 'src', 'libraries', '05-editor.md')
    out[p] = re.sub(r'The editor itself takes \d+ bytes with its 1500, which leaves(\s+)\d+',
                    lambda x: 'The editor itself takes %d bytes with its 1500, which leaves%s%d'
                    % (m['EDITOR'][0], x.group(1), m['EDITOR'][2] - m['EDITOR'][0]), open(p).read())

    p = os.path.join(ROOT, 'docs', 'src', 'libraries', '095-dos.md')
    out[p] = re.sub(r'it takes \d+ bytes, which leaves(\s+)\d+',
                    lambda x: 'it takes %d bytes, which leaves%s%d' % (m['DOS'][0], x.group(1),
                                                                     m['DOS'][1]), open(p).read())

    p = os.path.join(ROOT, 'docs', 'src', 'asmguide', '01-intro.md')
    cold = m['ASM'][2]
    out[p] = table(open(p).read(), '| Loaded | Bytes | Left for code and words |', [
        '| `OPCODES`, `ASM` | %d | %d |' % (cold - m['ASM'][1], m['ASM'][1]),
        '| `OPCODES`, `DISASM`, `MONITOR` | %d | %d |' % (cold - m['MONITOR'][1], m['MONITOR'][1]),
        '| `EDITOR` | %d | %d (with the editor\'s 1500 for text) |' % (m['EDITOR'][0], m['EDITOR'][1])])

    p = os.path.join(ROOT, 'README.md')
    out[p] = re.sub(r'(?m)^\| `(\w+)` \| \d+ \|',
                    lambda x: '| `%s` | %d |' % (x.group(1), m[x.group(1)][0])
                    if x.group(1) in m and x.group(1) in libs + apps else x.group(0), open(p).read())
    return out


def main(argv):
    m = measure(names('lib') + names('apps') + names('examples'))
    changed = {p: t for p, t in rewrite(m).items() if t != open(p).read()}
    for p in changed:
        print('%s %s' % ('differs:' if '--check' in argv else 'rewrote', os.path.relpath(p, ROOT)))
        if '--check' not in argv:
            open(p, 'w').write(changed[p])
    print('sizes: %d documents %s' % (len(changed), 'differ' if '--check' in argv else 'rewritten'))
    return 1 if changed and '--check' in argv else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
