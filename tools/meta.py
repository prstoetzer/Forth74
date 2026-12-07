#!/usr/bin/env python3
"""
meta.py - metacompiler for Forth74.  Turns the high-level part of the
kernel (kernel.fth) into TMS7000 assembly: dictionary headers, "br @docol"
code fields and threads of cell addresses.

    python3 meta.py kernel.fth --asm forth74.asm hal.asm prims.asm -o kernel_hl.asm

Names of code words come from the assembly sources:
    header "NAME",label[,flags]      words with dictionary headers
    CONST  "NAME",label,value        constants
    ;@word NAME label [imm]          words without headers (internal)

kernel.fth syntax (a subset of Forth, compiled on the host):
    : NAME ... ; [IMMEDIATE]     definition with a header
    H: NAME ... ;                definition without a header (internal)
    FCONST NAME value            float constant (header, br @dofcon, 10 bytes)
    FTABLE label v1 v2 ... ;     floats at an assembly label (for &label)
    HFCONST NAME value           float constant without a header
    \\ comment, ( comment )
Inside a definition:
    numbers (123 -1 $1F #10 %101 'c'), floats (1E0 -2.5E-3), [CHAR] c, ['] name,
    &label (the address of an assembly label, as a literal),
    IF ELSE THEN AHEAD BEGIN WHILE REPEAT UNTIL AGAIN DO ?DO LOOP +LOOP,
    ." text"  S" text"  C" text"  ABORT" text",
    POSTPONE name, RECURSE, DOES>, EXIT, and any known word.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bcdfloat


class MetaError(Exception):
    pass


def mangle(name):
    return 'h_' + ''.join(c if (c.isalnum() and c.isascii()) else '_%02X' % ord(c) for c in name.upper())


def asm_words(paths):
    words = {}     # NAME -> (label, immediate)
    for p in paths:
        for line in open(p):
            m = re.match(r'\s*header\s+"((?:[^"]|"")*)"\s*,\s*([A-Za-z_][\w.]*)\s*(?:,\s*(\S+))?', line)
            if m:
                name = m.group(1).replace('""', '"')
                flags = m.group(3)
                imm = False
                if flags:
                    v = int(flags[:-1], 16) if flags.lower().endswith('h') else int(flags, 0)
                    imm = bool(v & 0x80)
                words[name.upper()] = (m.group(2), imm)
                continue
            m = re.match(r'\s*CONST\s+"((?:[^"]|"")*)"\s*,\s*([A-Za-z_][\w.]*)\s*,', line)
            if m:
                words[m.group(1).replace('""', '"').upper()] = (m.group(2), False)
                continue
            m = re.match(r'\s*;@word\s+(\S+)\s+([A-Za-z_][\w.]*)(\s+imm)?', line)
            if m:
                words[m.group(1).upper()] = (m.group(2), bool(m.group(3)))
    return words


class Source:
    def __init__(self, text, fname):
        self.text = text
        self.pos = 0
        self.fname = fname

    def line(self):
        return self.text.count('\n', 0, self.pos) + 1

    def skip_ws(self):
        while self.pos < len(self.text) and self.text[self.pos].isspace():
            self.pos += 1

    def word(self):
        self.skip_ws()
        if self.pos >= len(self.text):
            return None
        start = self.pos
        while self.pos < len(self.text) and not self.text[self.pos].isspace():
            self.pos += 1
        return self.text[start:self.pos]

    def until(self, ch):
        """Text up to (not including) ch; the single space after the
        current word is skipped, as Forth's PARSE does."""
        if self.pos < len(self.text) and self.text[self.pos] in ' \t':
            self.pos += 1
        end = self.text.find(ch, self.pos)
        if end < 0:
            raise MetaError('%s:%d: missing %r' % (self.fname, self.line(), ch))
        s = self.text[self.pos:end]
        self.pos = end + 1
        return s

    def rest_of_line(self):
        end = self.text.find('\n', self.pos)
        self.pos = len(self.text) if end < 0 else end


def parse_number(tok):
    t = tok
    if len(t) == 3 and t[0] == "'" and t[2] == "'":
        return ord(t[1])
    neg = False
    base = 10
    if t[:1] in '$#%':
        base = {'$': 16, '#': 10, '%': 2}[t[0]]
        t = t[1:]
    if t.startswith('-'):
        neg = True
        t = t[1:]
    if not t:
        return None
    try:
        v = int(t, base)
    except ValueError:
        return None
    return -v if neg else v


class Meta:
    def __init__(self, words):
        self.words = dict(words)        # NAME -> (label, immediate)
        self.out = []
        self.nlab = 0

    def label(self):
        self.nlab += 1
        return 'm_%d' % self.nlab

    def ref(self, name, src):
        u = name.upper()
        if u not in self.words:
            raise MetaError('%s:%d: unknown word %s' % (src.fname, src.line(), name))
        return self.words[u]

    # ---- pass 1: names and IMMEDIATE flags of the high-level words ----
    def prescan(self, src):
        while True:
            w = src.word()
            if w is None:
                break
            u = w.upper()
            if u == '\\':
                src.rest_of_line()
            elif u == '(':
                src.until(')')
            elif u in ('FCONST', 'HFCONST'):
                name = src.word()
                src.word()
                self.words[name.upper()] = (mangle(name), False)
            elif u == 'FTABLE':
                while src.word() not in (';', None):
                    pass
            elif u in (':', 'H:'):
                name = src.word()
                self.words[name.upper()] = (mangle(name), False)
                last = name.upper()
                # skip to ;
                while True:
                    t = src.word()
                    if t is None:
                        raise MetaError('unterminated definition %s' % name)
                    tu = t.upper()
                    if tu == '\\':
                        src.rest_of_line()
                    elif tu == '(':
                        src.until(')')
                    elif tu in ('."', 'S"', 'C"', 'ABORT"'):
                        src.until('"')
                    elif tu in ('[CHAR]', "[']", 'POSTPONE'):
                        src.word()
                    elif tu == ';':
                        break
                nxt = src.pos
                t = src.word()
                if t and t.upper() == 'IMMEDIATE':
                    self.words[last] = (mangle(name), True)
                else:
                    src.pos = nxt

    # ---- pass 2: code ----
    def compile_file(self, src):
        while True:
            w = src.word()
            if w is None:
                break
            u = w.upper()
            if u == '\\':
                src.rest_of_line()
            elif u == '(':
                src.until(')')
            elif u in (':', 'H:'):
                self.definition(src, headerless=(u == 'H:'))
            elif u == 'FTABLE':
                lab = src.word()
                self.out.append('')
                self.out.append('%s:' % lab)
                while True:
                    v = src.word()
                    if v is None:
                        raise MetaError('%s: unterminated FTABLE %s' % (src.fname, lab))
                    if v == ';':
                        break
                    self.out.append('        db      ' + ','.join('%d' % x for x in bcdfloat.pack(bcdfloat.literal_value(v))) + '  ; ' + v)
            elif u in ('FCONST', 'HFCONST'):
                name = src.word()
                val = src.word()
                lab = self.words[name.upper()][0]
                self.out.append('')
                self.out.append('; %s %s %s' % (u, name, val))
                if u == 'FCONST':
                    self.out.append('        header  "%s",%s' % (name.upper().replace('"', '""'), lab))
                else:
                    self.out.append('%s:' % lab)
                self.out.append('        br      @dofcon')
                self.out.append('        db      ' + ','.join('%d' % x for x in bcdfloat.pack(bcdfloat.literal_value(val))))
            else:
                raise MetaError('%s:%d: unexpected %s outside a definition' % (src.fname, src.line(), w))

    def definition(self, src, headerless):
        name = src.word()
        line = src.line()
        lab, imm = self.words[name.upper()]
        items = []                     # ('dw', expr) | ('lab', name) | ('asm', text)
        cs = []                        # control-flow stack
        dw = lambda e: items.append(('dw', e))
        while True:
            t = src.word()
            if t is None:
                raise MetaError('%s:%d: unterminated definition %s' % (src.fname, line, name))
            u = t.upper()
            if u == ';':
                dw(self.ref('EXIT', src)[0])
                break
            if u == '\\':
                src.rest_of_line()
            elif u == '(':
                src.until(')')
            elif u == '[CHAR]':
                c = src.word()
                dw('x_lit'); dw(str(ord(c[0])))
            elif u == "[']":
                n = src.word()
                dw('x_lit'); dw(self.ref(n, src)[0])
            elif t.startswith('&') and len(t) > 1:
                dw('x_lit'); dw(t[1:])
            elif u in ('."', 'S"', 'C"', 'ABORT"'):
                text = src.until('"')
                dw({'."': 'x_pdotq', 'S"': 'x_psquote', 'C"': 'x_pcquote', 'ABORT"': 'x_pabortq'}[u])
                if len(text) > 255:
                    raise MetaError('string too long')
                if all(32 <= ord(c) < 127 for c in text):
                    items.append(('asm', '        db      %d,"%s"' % (len(text), text.replace('"', '""')) if text else '        db      0'))
                else:
                    items.append(('asm', '        db      ' + ','.join(str(x) for x in [len(text)] + [ord(c) for c in text])))
            elif u == 'POSTPONE':
                n = src.word()
                nl, nimm = self.ref(n, src)
                if nimm:
                    dw(nl)
                else:
                    dw('x_lit'); dw(nl); dw(self.ref('COMPILE,', src)[0])
            elif u == 'RECURSE':
                dw(lab)
            elif u == 'DOES>':
                dw(self.ref('(DOES>)', src)[0])
                items.append(('asm', '        call    @dodoes'))
            elif u == 'IF':
                l = self.label(); dw('x_qbranch'); dw(l); cs.append(('orig', l))
            elif u == 'AHEAD':
                l = self.label(); dw('x_branch'); dw(l); cs.append(('orig', l))
            elif u == 'THEN':
                k, l = self.pop(cs, 'orig', src)
                items.append(('lab', l))
            elif u == 'ELSE':
                l2 = self.label(); dw('x_branch'); dw(l2)
                k, l = self.pop(cs, 'orig', src)
                items.append(('lab', l))
                cs.append(('orig', l2))
            elif u == 'BEGIN':
                l = self.label(); items.append(('lab', l)); cs.append(('dest', l))
            elif u == 'UNTIL':
                k, l = self.pop(cs, 'dest', src); dw('x_qbranch'); dw(l)
            elif u == 'AGAIN':
                k, l = self.pop(cs, 'dest', src); dw('x_branch'); dw(l)
            elif u == 'WHILE':
                l = self.label(); dw('x_qbranch'); dw(l)
                if not cs or cs[-1][0] != 'dest':
                    raise MetaError('%s:%d: WHILE without BEGIN' % (src.fname, src.line()))
                d = cs.pop(); cs.append(('orig', l)); cs.append(d)
            elif u == 'REPEAT':
                k, l = self.pop(cs, 'dest', src); dw('x_branch'); dw(l)
                k, l = self.pop(cs, 'orig', src); items.append(('lab', l))
            elif u in ('DO', '?DO'):
                lv, lb = self.label(), self.label()
                dw('x_pdo' if u == 'DO' else 'x_pqdo'); dw(lv)
                items.append(('lab', lb)); cs.append(('do', (lb, lv)))
            elif u in ('LOOP', '+LOOP'):
                k, (lb, lv) = self.pop(cs, 'do', src)
                dw('x_ploop' if u == 'LOOP' else 'x_pploop'); dw(lb)
                items.append(('lab', lv))
            elif u not in self.words and bcdfloat.is_float_literal(t):
                dw('x_flit')
                items.append(('asm', '        db      ' + ','.join('%d' % x for x in bcdfloat.pack(bcdfloat.literal_value(t)))))
            else:
                v = parse_number(t)
                if v is not None and u not in self.words:
                    if not -32768 <= v <= 65535:
                        raise MetaError('%s:%d: number out of range %s' % (src.fname, src.line(), t))
                    dw('x_lit'); dw(str(v))
                else:
                    dw(self.ref(t, src)[0])
        if cs:
            raise MetaError('%s:%d: unresolved control structure in %s' % (src.fname, line, name))
        nxt = src.pos
        t = src.word()
        if not (t and t.upper() == 'IMMEDIATE'):
            src.pos = nxt
        # emit
        out = self.out
        out.append('')
        out.append('; %s  (%s:%d)' % (name, src.fname, line))
        if headerless:
            out.append('%s:' % lab)
        else:
            q = name.upper().replace('"', '""')
            out.append('        header  "%s",%s%s' % (q, lab, ',80h' if imm else ''))
        out.append('        br      @docol')
        row = []
        def flush():
            if row:
                out.append('        dw      ' + ','.join(row))
                row.clear()
        for k, v in items:
            if k == 'dw':
                row.append(v)
                if len(row) == 6:
                    flush()
            elif k == 'lab':
                flush()
                out.append('%s:' % v)
            else:
                flush()
                out.append(v)
        flush()

    def pop(self, cs, kind, src):
        if not cs or cs[-1][0] != kind:
            raise MetaError('%s:%d: control structure mismatch (%s expected)' % (src.fname, src.line(), kind))
        return cs.pop()


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('source', nargs='+')
    ap.add_argument('--asm', nargs='+', required=True)
    ap.add_argument('-o', '--output', required=True)
    a = ap.parse_args(argv)
    texts = [(open(f).read(), f) for f in a.source]
    m = Meta(asm_words(a.asm))
    try:
        for text, f in texts:
            m.prescan(Source(text, f))
        for text, f in texts:
            m.compile_file(Source(text, f))
    except MetaError as e:
        print('meta: error:', e, file=sys.stderr)
        return 1
    with open(a.output, 'w') as f:
        f.write(';=============================================================================\n')
        f.write('; GENERATED by tools/meta.py from %s - do not edit\n' % ' '.join(a.source))
        f.write(';=============================================================================\n')
        f.write('\n'.join(m.out) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
