#!/usr/bin/env python3
"""What a release is made of, for .github/workflows/release.yml, which
publishes one when the tests pass on main with a version that has none
yet.

    python3 tools/release.py version   the version (docs/build_docs.py's VERSION)
    python3 tools/release.py notes     its release notes, in Markdown
    python3 tools/release.py files     the files it carries, one to a line
    python3 tools/release.py check     whether it may be published

The notes are the README's "New in" section for the version, its
Upgrading and a word on the files, each paragraph and list item on one
line, as GitHub keeps the line breaks of a release's notes.

A version may be published when everything is committed, every file is
there, the cartridge image and the files that load it into RAM in the slot
are the ones tools/build.py makes from the sources, every PDF was made
again after the version was set, and
tests/ti-roms-passed.txt records a run under TI's ROMs of this version,
with the cartridge and the programs as they are now.  TI's ROMs cannot be
published, so that run is made by hand: tests/run_all.py writes the
record (record() below) when every test passes with FORTH74_REAL=1."""
import datetime
import hashlib
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://prstoetzer.github.io/Forth74/'
PDFS = ('Forth74-Manual', 'Forth74-Tutorial', 'Forth74-Reference-Card', 'Forth74-Program-Cards',
        'Forth74-Examples', 'Forth74-Libraries', 'Forth74-Assembly-Guide',
        'Forth74-Developers-Guide', 'Forth74-Cartridge-Programming', 'TI-74-Technical-Reference')
BUILT = ['build/forth74.bin', 'build/RAMLOAD', 'build/FORTH74',      # by tools/build.py
         'build/FORTH74R.bin']
FILES = BUILT + ['docs/%s.pdf' % p for p in PDFS]
ABOUT_FILES = ("`forth74.bin`, the cartridge image; `RAMLOAD` and `FORTH74`, which load it "
               "into RAM in the cartridge slot from a drive (copy both to the drive's card and "
               "type `RUN \"100.RAMLOAD\"`); `FORTH74R.bin`, the same for TI's RWRAM; and "
               "the guides as PDFs: the manual, the "
               "tutorial, the reference card, the program cards, the examples, the libraries "
               "and applications guide, the assembly language guide, the developer's guide, "
               "the guide to programming a cartridge, and the TI-74 technical reference. "
               "The libraries, applications, examples and tools are in the repository.")
# what a run under TI's ROMs vouches for: the cartridge, the files that load
# it into RAM, and every program for the TI-74
PROGRAMS = ('build/forth74.bin', 'build/RAMLOAD', 'build/FORTH74', 'build/FORTH74R.bin', 'lib',
            'apps', 'examples', 'asm', 'devkit')
RECORD = 'tests/ti-roms-passed.txt'


def read(path):
    with open(os.path.join(ROOT, path), encoding='utf-8') as f:
        return f.read()


def version():
    return re.search(r"^VERSION = '([^']+)'", read('docs/build_docs.py'), re.M).group(1)


def section(text, heading):
    """The body of the README's '## heading' section, or None."""
    m = re.search(r'^## %s\n(.*?)(?=^## |\Z)' % re.escape(heading), text, re.M | re.S)
    return m.group(1).strip() if m else None


ITEM = re.compile(r'\s*([-*+]|\d{1,2}[.)]) ')


def unwrap(md):
    """Each paragraph and list item of hard-wrapped Markdown on one line;
    code, tables, headings and quotations as they are."""
    out, code = [], False
    for line in md.split('\n'):
        fence = line.lstrip().startswith('```')
        if (code or fence or not line.strip() or ITEM.match(line)
                or line.lstrip().startswith(('|', '#', '>')) or not out or not out[-1].strip()
                or out[-1].lstrip().startswith(('```', '|', '#'))):
            out.append(line)
        else:
            out[-1] += ' ' + line.strip()
        if fence:
            code = not code
    return '\n'.join(out)


def notes():
    v, readme = version(), read('README.md')
    new, up = section(readme, 'New in ' + v), section(readme, 'Upgrading')
    if new is None or up is None:
        sys.exit('README.md lacks "## New in %s" or "## Upgrading"' % v)
    return '\n\n'.join([unwrap(new), '### Upgrading', unwrap(up), '### Files', ABOUT_FILES,
                        'The website: ' + SITE]) + '\n'


def programs():
    """A SHA-256 of the cartridge image and every program for the TI-74,
    the same with either kind of line ending."""
    h = hashlib.sha256()
    for p in PROGRAMS:
        full = os.path.join(ROOT, p)
        files = [full] if os.path.isfile(full) else sorted(
            os.path.join(d, f) for d, _, fs in os.walk(full) for f in fs
            if '__pycache__' not in d and not f.endswith('.pyc'))
        for f in files:
            with open(f, 'rb') as fh:
                data = fh.read().replace(b'\r\n', b'\n')
            h.update(os.path.relpath(f, ROOT).replace(os.sep, '/').encode() + b'\0')
            h.update(hashlib.sha256(data).digest())
    return h.hexdigest()


def record():
    """Write tests/ti-roms-passed.txt: tests/run_all.py calls this when every
    test has passed under TI's ROMs."""
    text = ("# tests/run_all.py writes this when every test has passed under TI's\n"
            "# own ROMs (FORTH74_REAL=1). .github/workflows/release.yml publishes a\n"
            "# version only when it is named here and the cartridge and programs\n"
            "# (%s) are as they were.\n"
            "version %s\nprograms %s\npassed %s\n"
            % (', '.join(PROGRAMS), version(), programs(), datetime.date.today().isoformat()))
    with open(os.path.join(ROOT, RECORD), 'w', encoding='utf-8') as f:
        f.write(text)
    return RECORD


def git(*args):
    r = subprocess.run(('git',) + args, cwd=ROOT, capture_output=True, text=True)
    return r.stdout.rstrip() if r.returncode == 0 else None


def check():
    v, problems = version(), []
    readme = read('README.md')
    for heading in ('New in ' + v, 'Upgrading'):
        if section(readme, heading) is None:
            problems.append('README.md has no "## %s"' % heading)
    problems += ['%s is missing' % f for f in FILES if not os.path.isfile(os.path.join(ROOT, f))]
    pdfs = set('docs/' + f for f in os.listdir(os.path.join(ROOT, 'docs')) if f.endswith('.pdf'))
    problems += ['%s is not among the files a release carries' % f for f in sorted(pdfs - set(FILES))]

    # what is checked is what is committed
    status = git('status', '--porcelain', '--untracked-files=no')
    if status is None:
        sys.exit('tools/release.py check needs a git checkout')
    if status:
        problems.append('not committed: ' + ', '.join(l[3:] for l in status.split('\n')))

    # the cartridge image and the drive's files are the ones the sources make
    r = subprocess.run([sys.executable, os.path.join('tools', 'build.py')], cwd=ROOT,
                       capture_output=True, text=True)
    if r.returncode:
        problems.append('tools/build.py failed: ' + (r.stdout + r.stderr)[-300:])
    else:
        problems += ['%s is not what its sources make' % f for f in BUILT
                     if git('status', '--porcelain', '--', f)]

    # every PDF made again since the version was set (its title page has it)
    set_in = git('log', '-1', '--format=%H', '-G', "^VERSION = '", '--', 'docs/build_docs.py')
    for f in FILES[len(BUILT):]:
        made = git('log', '-1', '--format=%H', '--', f)
        if not (set_in and made and git('merge-base', '--is-ancestor', set_in, made) is not None):
            problems.append('%s was not made again for %s' % (f, v))

    # the run under TI's ROMs, of this version and these programs
    rec = {}
    if os.path.isfile(os.path.join(ROOT, RECORD)):
        for line in read(RECORD).split('\n'):
            if line.strip() and not line.startswith('#'):
                key, _, value = line.partition(' ')
                rec[key] = value.strip()
    if rec.get('version') != v:
        problems.append("no run under TI's ROMs is recorded for %s (%s has %s): run "
                        "TI74_ROMS=<their folder> FORTH74_REAL=1 python3 tests/run_all.py"
                        % (v, RECORD, rec.get('version', 'none')))
    elif rec.get('programs') != programs():
        problems.append("the cartridge or the programs have changed since the run under TI's "
                        "ROMs on %s: run it again" % rec.get('passed', '?'))

    for p in problems:
        print(p)
    print('Forth74 %s %s' % (v, 'may be published' if not problems else 'may not be published'))
    return not problems


if __name__ == '__main__':
    what = sys.argv[1] if len(sys.argv) == 2 else None
    if what == 'version':
        print(version())
    elif what == 'notes':
        sys.stdout.write(notes())
    elif what == 'files':
        print('\n'.join(FILES))
    elif what == 'check':
        sys.exit(0 if check() else 1)
    else:
        sys.exit(__doc__)
