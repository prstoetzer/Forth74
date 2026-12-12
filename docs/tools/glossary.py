#!/usr/bin/env python3
"""
glossary.py - read the word descriptions in docs/src/glossary/*.txt.

Each file is one category:

    # Category title
    % An introduction, in Markdown (lines starting with %)

    NAME ( stack ) ( more stack ) Set I C
    Description in Markdown, up to a blank line.
    = short text for the reference card

Set is the Forth-2012 word set (Core, Core-ext, ... Forth74 for words of
Forth74's own); I marks an immediate word, C one that can only be used in
a definition.
"""
import glob
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), 'src', 'glossary')

SETS = {
    'Core': 'Core', 'Core-ext': 'Core ext', 'Double': 'Double',
    'Double-ext': 'Double ext', 'Exception': 'Exception',
    'Exception-ext': 'Exception ext', 'Facility': 'Facility',
    'Facility-ext': 'Facility ext', 'File': 'File', 'File-ext': 'File ext',
    'Float': 'Floating', 'Float-ext': 'Floating ext', 'Locals': 'Locals',
    'Locals-ext': 'Locals ext', 'String': 'String', 'Tools': 'Tools',
    'Tools-ext': 'Tools ext', 'Search': 'Search-Order', 'Forth74': 'Forth74',
    'Forth-94': 'Forth-94',
}


class Entry:
    def __init__(self, name, stacks, wset, flags, desc, short, category):
        self.name, self.stacks, self.wset = name, stacks, wset
        self.flags, self.desc, self.short = flags, desc, short
        self.category = category

    @property
    def label(self):
        return 'w:' + self.name.encode('latin1').hex()

    def __repr__(self):
        return 'Entry(%r)' % self.name


class Category:
    def __init__(self, title, intro, entries, slug):
        self.title, self.intro, self.entries, self.slug = title, intro, entries, slug


def parse_head(line, where):
    name, rest = line.split(' ', 1) if ' ' in line else (line, '')
    stacks = []
    rest = rest.strip()
    while rest.startswith('( '):
        end = rest.find(' )')
        if end < 0:
            raise ValueError('%s: unclosed stack effect: %r' % (where, line))
        stacks.append(rest[2:end].strip())
        rest = rest[end + 2:].strip()
    tags = rest.split()
    if not tags or tags[0] not in SETS:
        raise ValueError('%s: no word set: %r' % (where, line))
    flags = ''.join(t for t in tags[1:])
    if any(f not in 'IC' for f in flags):
        raise ValueError('%s: bad flags: %r' % (where, line))
    return name, stacks, tags[0], flags


def load():
    cats = []
    for path in sorted(glob.glob(os.path.join(SRC, '*.txt'))):
        lines = open(path, encoding='utf-8').read().split('\n')
        title, intro, entries = None, [], []
        block = []

        def flush():
            if not block:
                return
            where = '%s:%s' % (os.path.basename(path), block[0][0])
            name, stacks, wset, flags = parse_head(block[0][1], where)
            desc, short = [], ''
            for _, l in block[1:]:
                if l.startswith('= '):
                    short = l[2:].strip()
                else:
                    desc.append(l.strip())
            entries.append(Entry(name, stacks, wset, flags, ' '.join(desc),
                                 short, title))
            block.clear()

        for n, l in enumerate(lines, 1):
            if l.startswith('# ') and title is None:
                title = l[2:].strip()
            elif l.startswith('%'):
                intro.append(l[1:].strip())
            elif not l.strip():
                flush()
            else:
                block.append((n, l.rstrip()))
        flush()
        slug = re.sub(r'^\d+-', '', os.path.splitext(os.path.basename(path))[0])
        cats.append(Category(title, ' '.join(intro), entries, slug))
    return cats


def all_entries(cats=None):
    cats = cats or load()
    return [e for c in cats for e in c.entries]


if __name__ == '__main__':
    import sys
    cats = load()
    es = all_entries(cats)
    names = [e.name for e in es]
    print(len(es), 'entries in', len(cats), 'categories')
    dup = sorted(set(n for n in names if names.count(n) > 1))
    if dup:
        print('duplicates:', dup)
    if len(sys.argv) > 1:
        rom = [w.strip() for w in open(sys.argv[1]) if w.strip()]
        print('in ROM, not described:', sorted(set(rom) - set(names)))
        print('described, not in ROM:', sorted(set(names) - set(rom)))
