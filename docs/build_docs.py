#!/usr/bin/env python3
"""
build_docs.py - make the Forth74 manual, tutorial, reference card,
example programs book, libraries and applications guide, assembly
language guide, program cards, cartridge programming guide, cartridge
developer's guide and TI-74 technical reference.

    python3 docs/build_docs.py                 all ten PDFs, checked
    python3 docs/build_docs.py manual          one of manual, tutorial, card,
                                               examples, libraries, asmguide,
                                               progcards, cartridge, devguide,
                                               ti74ref
    python3 docs/build_docs.py --no-verify     skip running the examples
    python3 docs/build_docs.py --check         only run the examples (no PDFs)

Needs pandoc, xelatex (TeX Live with fvextra, tcolorbox, titlesec...),
the TeX Gyre, DejaVu and Liberation fonts.  The results go to docs/:
Forth74-Manual.pdf, Forth74-Tutorial.pdf, Forth74-Reference-Card.pdf,
Forth74-Examples.pdf, Forth74-Libraries.pdf, Forth74-Assembly-Guide.pdf,
Forth74-Program-Cards.pdf, Forth74-Cartridge-Programming.pdf,
Forth74-Developers-Guide.pdf, TI-74-Technical-Reference.pdf.

<!--EXAMPLE:NAME--> in a source puts examples/NAME there as a listing, and
<!--ASMFILE:path--> an assembly source from the repository.

Every ```session block in the Markdown sources is typed at the emulated
TI-74 (tests/session.py) and what the display shows is compared with what
the block says it shows, so the examples in the documents are the
cartridge's own output.
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SRC = os.path.join(HERE, 'src')
BUILD = os.path.join(HERE, 'build')
sys.path.insert(0, os.path.join(HERE, 'tools'))
sys.path.insert(0, os.path.join(ROOT, 'tests'))
sys.path.insert(0, os.path.join(ROOT, 'emulator'))
import glossary  # noqa: E402
import lcd       # noqa: E402
import font5x7   # noqa: E402

VERSION = '2.3.4h'
# the cartridge's own version, which its banner shows: a release with a letter
# (2.3.4a) has new programs and documents on the same cartridge
CART = re.match(r'\d+\.\d+\.\d+', VERSION).group(0)
DATE = 'December 2026'
REPO = 'github.com/prstoetzer/Forth74'

ARROW = '\u2192'          # input -> output in a session block
KEYS = re.compile('\u00ab(.*?)\u00bb')   # <<keys>> typed after ENTER

# ------------------------------------------------------------- escaping --


def tex(s):
    """Escape text for LaTeX (outside verbatim)."""
    out = []
    for ch in s:
        out.append({
            '\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '$': r'\$',
            '&': r'\&', '#': r'\#', '%': r'\%', '_': r'\_',
            '^': r'\^{}', '~': r'\textasciitilde{}',
        }.get(ch, ch))
    return ''.join(out).replace('--', '-{}-')


def vtex(s):
    """Escape text for a Verbatim environment with commandchars \\{}."""
    return (s.replace('\\', '\x00').replace('{', r'\{').replace('}', r'\}')
             .replace('\x00', r'\textbackslash{}'))


# ------------------------------------------------------ session blocks --

def after_arrow(t):
    """The output after an arrow: one space is the separator, any more
    are leading spaces of the display line."""
    t = t.rstrip()
    return t[1:] if t.startswith(' ') else t


class SessionBlock:
    def __init__(self, lines, opts, where):
        self.opts = opts
        self.where = where
        self.items = []          # (input, keys, [outputs])
        for l in lines:
            if not l.strip():
                self.items.append(('', '', []))
                continue
            if l.lstrip().startswith(ARROW) and self.items:
                self.items[-1][2].append(after_arrow(l.lstrip()[1:]))
                continue
            if ARROW in l:
                inp, outp = l.split(ARROW, 1)
                outs = [after_arrow(outp)]
            else:
                inp, outs = l, []
            groups = KEYS.findall(inp)       # keys typed after ENTER
            if groups:
                inp = inp[:KEYS.search(inp).start()]
            self.items.append((inp.rstrip(), '\x1f'.join(groups), outs))

    def typed(self):
        text = ''
        for inp, keys, _ in self.items:
            if not inp and not keys:
                continue
            text += inp + '\n' + keys.replace('\x1f', '').replace('\u21b5', '\n')
        return text

    def latex(self):
        widths = [len(i) + (keys_width(k) + 2 if k else 0)
                  for i, k, o in self.items if o]
        col = min(max(widths, default=0) + 3, 60)
        col = max(col, 12)
        rows = []
        for inp, keys, outs in self.items:
            shown = forth_markup(inp)
            w = len(inp)
            if keys:
                shown += '  ' + keys_latex(keys)
                w += keys_width(keys) + 2
            if outs:
                if w <= col - 2:
                    rows.append(shown + ' ' * (col - w) + r'\out{%s}' % vtex(outs[0]))
                else:
                    rows.append(shown)
                    rows.append(' ' * col + r'\out{%s}' % vtex(outs[0]))
                for o in outs[1:]:
                    rows.append(' ' * col + r'\out{%s}' % vtex(o))
            else:
                rows.append(shown)
        return (keep_together(len(rows))
                + '\\begin{sessionbox}\n\\begin{Verbatim}[commandchars=\\\\\\{\\}]\n'
                + '\n'.join(rows) + '\n\\end{Verbatim}\n\\end{sessionbox}')


KEYTOK = re.compile('(\\{BREAK\\}|\\{ENTER\\}|\u21b5)')


def key_tokens(keys):
    """Split the keys typed after a line into named keys and text."""
    out = []
    for p in KEYTOK.split(keys):
        if not p:
            continue
        if p in ('{ENTER}', '\u21b5'):
            out.append(('key', 'ENTER'))
        elif p == '{BREAK}':
            out.append(('key', 'BREAK'))
        elif len(p) == 1:
            out.append(('key', p))
        else:
            out.append(('text', p))
    return out


def keys_width(keys):
    w = 0
    for g in keys.split('\x1f'):
        for kind, t in key_tokens(g):
            w += (len(t) + 2 if len(t) > 1 else 2) if kind == 'key' else len(t) + 1
        w += 1
    return w


def keys_latex(keys):
    groups = []
    for g in keys.split('\x1f'):
        out = []
        for kind, t in key_tokens(g):
            if kind == 'key':
                out.append(r'\key{%s}' % tex(t))
            else:
                out.append(r'\typed{%s}' % vtex(t))
        groups.append(' '.join(out))
    return '  '.join(groups)


STRING_WORDS = ('S"', '."', 'C"', 'S\\"', 'ABORT"', '.(')


def forth_markup(line):
    """Escape a line of Forth for Verbatim, muting comments."""
    out = []
    i, n = 0, len(line)
    while i < n:
        if line[i] == ' ':
            out.append(' ')
            i += 1
            continue
        j = line.find(' ', i)
        j = n if j < 0 else j
        tok = line[i:j]
        up = tok.upper()
        if tok == '\\':
            out.append(r'\cmt{%s}' % vtex(line[i:]))
            break
        if tok == '(':
            k = line.find(')', j)
            k = n - 1 if k < 0 else k
            out.append(r'\cmt{%s}' % vtex(line[i:k + 1]))
            i = k + 1
            continue
        if up in STRING_WORDS:
            close = ')' if up == '.(' else '"'
            k = line.find(close, j + 1)
            k = n - 1 if k < 0 else k
            out.append(vtex(line[i:k + 1]))
            i = k + 1
            continue
        out.append(vtex(tok))
        i = j
    return ''.join(out)


def keep_together(n):
    """Ask for room on the page for a box of n lines (up to 16), so that
    short boxes are not split."""
    return '\\needspace{%d\\baselineskip}\n' % (min(n, 16) + 2)


def listing_latex(lines):
    body = '\n'.join(forth_markup(l) for l in lines)
    return (keep_together(len(lines)) + '\\begin{listingbox}\n\\begin{Verbatim}[commandchars=\\\\\\{\\}]\n'
            + body + '\n\\end{Verbatim}\n\\end{listingbox}')


def asm_markup(line):
    """Escape a line of TMS7000 assembly for Verbatim, muting comments."""
    q = False
    for i, c in enumerate(line):
        if c == '"':
            q = not q
        elif c == ';' and not q:
            return vtex(line[:i]) + r'\cmt{%s}' % vtex(line[i:])
    return vtex(line)


def asm_latex(lines):
    body = '\n'.join(asm_markup(l) for l in lines)
    return (keep_together(len(lines)) + '\\begin{listingbox}\n\\begin{Verbatim}[commandchars=\\\\\\{\\}]\n'
            + body + '\n\\end{Verbatim}\n\\end{listingbox}')


def text_latex(lines):
    body = '\n'.join(vtex(l) for l in lines)
    return (keep_together(len(lines)) + '\\begin{listingbox}\n\\begin{Verbatim}[commandchars=\\\\\\{\\}]\n'
            + body + '\n\\end{Verbatim}\n\\end{listingbox}')


FENCE = re.compile(r'^```\s*([\w-]*)\s*(.*)$')


SCREENS = []     # the screen blocks convert_blocks found last: (picture, keys, where)


def convert_blocks(md, name):
    """Turn fenced code blocks into raw LaTeX; return text and sessions.
    A screen block is keys typed at a fresh TI-74 with the libraries on the
    drive, and shows as a picture of the display they leave."""
    out, sessions = [], []
    del SCREENS[:]
    lines = md.split('\n')
    i = 0
    while i < len(lines):
        if lines[i].startswith('```{'):           # a raw block: copy it
            out.append(lines[i])
            i += 1
            while i < len(lines) and not lines[i].startswith('```'):
                out.append(lines[i])
                i += 1
            if i < len(lines):
                out.append(lines[i])
                i += 1
            continue
        if (lines[i].startswith('|') and (i == 0 or not lines[i - 1].strip())
                and i + 1 < len(lines) and re.match(r'^\|[-:| ]+\|$', lines[i + 1])):
            n = 0
            while i + n < len(lines) and lines[i + n].startswith('|'):
                n += 1
            if n <= 18:
                out += ['```{=latex}', '\\needspace{%d\\baselineskip}' % (n + 2), '```', '']
            out.append(lines[i])
            i += 1
            continue
        m = FENCE.match(lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        kind, opts = m.group(1), m.group(2).split()
        start = i + 1
        j = start
        while j < len(lines) and not lines[j].startswith('```'):
            j += 1
        block = lines[start:j]
        where = '%s.md:%d' % (name, start)
        if kind not in ('text', 'asm'):
            for n, l in enumerate(block):
                code = l.split(ARROW)[0].rstrip() if kind == 'session' else l
                code = KEYS.sub('', code).rstrip()
                if len(code) > 80:
                    print('%s.md:%d: line longer than the 80 the keyboard takes'
                          % (name, start + n + 1))
        if kind == 'session':
            sb = SessionBlock(block, opts, where)
            sessions.append(sb)
            latex = sb.latex()
        elif kind == 'screen':
            pic = 'lcd-%s-screen%d.pdf' % (name, len(SCREENS) + 1)
            SCREENS.append((pic, '\n'.join(block), where))
            latex = ('\\begin{center}\\includegraphics[width=4.6in]{%s}\\end{center}' % pic)
        elif kind in ('text', 'hex'):
            latex = text_latex(block)
        elif kind == 'asm':
            latex = asm_latex(block)
        else:
            latex = listing_latex(block)
        out += ['', '```{=latex}', latex, '```', '']
        i = j + 1
    return '\n'.join(out), sessions


# ---------------------------------------------------- checking sessions --

def checkout_files():
    """The files of tests/files as a fresh checkout has them: those the
    repository holds and new ones not yet added, but none that git ignores,
    such as 100.LOGDEMO, which the example LOG writes when it runs; a file
    another run left there must not hide what a session needs."""
    d = os.path.join(ROOT, 'tests', 'files')
    try:
        out = subprocess.run(['git', 'ls-files', '-z', '--cached', '--others',
                              '--exclude-standard', '--', 'tests/files'],
                             cwd=ROOT, capture_output=True, check=True).stdout.decode()
        names = sorted({os.path.basename(n) for n in out.split('\0') if n})
    except (OSError, subprocess.CalledProcessError):
        names = sorted(os.listdir(d))
    return [os.path.join(d, n) for n in names if os.path.isfile(os.path.join(d, n))]


def verify(sessions, name):
    """Type every checked block at the emulated TI-74, all in one sitting
    (a block marked 'fresh' starts a new TI-74), and compare."""
    import session as S
    work = tempfile.mkdtemp(prefix='f74docs-')
    files = os.path.join(work, 'files')
    os.makedirs(files)
    for f in checkout_files():
        shutil.copy(f, files)
    extra = os.path.join(SRC, 'files')
    if os.path.isdir(extra):
        for f in os.listdir(extra):
            shutil.copy(os.path.join(extra, f), files)
    if DOCS.get(name, {}).get('libfiles'):     # lib/, apps/ and asm/ on the drive
        for d in ('lib', 'apps', 'bench', 'asm'):
            for f in os.listdir(os.path.join(ROOT, d)):
                if os.path.isfile(os.path.join(ROOT, d, f)):
                    shutil.copy(os.path.join(ROOT, d, f), os.path.join(files, '100.' + f))
    groups = []
    for sb in sessions:
        if 'nv' in sb.opts:
            continue
        if not groups or 'fresh' in sb.opts:
            groups.append([])
        groups[-1].append(sb)
    bad = ran = 0
    for group in groups:
        sess = S.Session(files_dir=files)
        sess.enter(''.join(sb.typed() for sb in group), max_cycles=8_000_000_000)
        frames = sess.output()
        k = 0
        while k < len(frames) and not frames[k].startswith('> '):
            k += 1
        frames = frames[k:]
        expected = [(sb, i, o) for sb in group for i, kk, o in sb.items if i or kk]
        got = []
        p = 0
        cur = None
        for f in frames:
            if f.startswith('> '):
                typed = f[2:].replace(' {BREAK}', '')
                if p < len(expected) and typed.rstrip() == expected[p][1].rstrip()[:80].rstrip():
                    cur = []
                    got.append(cur)
                    p += 1
                continue          # otherwise a line typed for ACCEPT
            if cur is not None:
                cur.append(f)
        # a frame left up while a program waited for a key, and then
        # carried on in the same line, is one display line
        for c in got:
            k = 0
            while k + 1 < len(c):
                if c[k].endswith(' [key]') and c[k + 1].startswith(c[k][:-6].rstrip()):
                    del c[k]
                else:
                    k += 1
            c[:] = [f.replace(' [key]', '').rstrip() for f in c]
        ran += len(group)
        for n, (sb, inp, outs) in enumerate(expected):
            g = got[n] if n < len(got) else ['<nothing: line not reached>']
            if not match(outs, g):
                bad += 1
                print('%s: %s\n    expected %r\n    shown    %r'
                      % (sb.where, inp, outs, g))
    shutil.rmtree(work, ignore_errors=True)
    print('%s: %d session blocks run, %d differences' % (name, ran, bad))
    return bad


def screens(name, render):
    """Type each screen block at a fresh emulated TI-74 and, with render,
    draw the display it leaves, its own characters as they were drawn.
    Returns how many went wrong: an unknown word or an error shown."""
    import session as S
    work = tempfile.mkdtemp(prefix='f74screens-')
    for d in ('lib', 'apps', 'asm'):
        for f in os.listdir(os.path.join(ROOT, d)):
            shutil.copy(os.path.join(ROOT, d, f), os.path.join(work, '100.' + f))
    for f in os.listdir(os.path.join(SRC, 'files')):
        shutil.copy(os.path.join(SRC, 'files', f), work)
    bad = 0
    for pic, keys, where in SCREENS:
        sess = S.Session(files_dir=work)
        sess.enter('0 DWELL !\n' + keys, max_cycles=8_000_000_000)
        shown = [l.replace(' [key]', '') for l in sess.t.transcript if not l.startswith('> ')]
        if any(re.match(r'^(L\d+: )?[!-~]+ \?$', l) or l.startswith('Error') for l in shown):
            bad += 1
            print('%s: the screen block went wrong: %r' % (where, shown[-3:]))
        if render:      # the model, or TI's ROMs (FORTH74_REAL=1)
            m = getattr(sess.t, 'm', None)
            codes, cgram = ((m.lcd.codes(), m.lcd.cgram) if m else (sess.t.codes, sess.t.cgram))
            cells = [[format(v, '05b').replace('0', '.').replace('1', '#')
                      for v in font5x7.rows(code, cgram)] for code in codes]
            lcd.lcd_pdf(os.path.join(BUILD, pic), '', 4.6, cells=cells)
    shutil.rmtree(work, ignore_errors=True)
    if SCREENS:
        print('%s: %d screen blocks run, %d went wrong' % (name, len(SCREENS), bad))
    return bad


def match(expected, got):
    if expected == ['*']:
        return True
    if len(expected) != len(got):
        if expected and expected[-1] == '...' and len(got) >= len(expected) - 1:
            return all(m1(e, g) for e, g in zip(expected[:-1], got))
        return False
    return all(m1(e, g) for e, g in zip(expected, got))


def m1(e, g):
    if e.endswith('...') and len(e) > 3:
        return g.startswith(e[:-3].rstrip())
    return e.rstrip() == g.rstrip()


# ------------------------------------------------------------- glossary --

def glossary_md(cats):
    out = []
    for c in cats:
        out.append('## %s {#gl-%s}' % (c.title, c.slug))
        out.append('')
        if c.intro:
            out.append(c.intro)
            out.append('')
        for e in c.entries:
            stacks = r'\ '.join(r'\glstack{%s}' % tex(s) for s in e.stacks)
            flags = ''.join(r'\,\glflag{%s}' % f for f in e.flags)
            out += ['```{=latex}',
                    r'\begin{glentry}{%s}' % e.label,
                    r'\glhead{%s}{%s}{%s}{%s}' % (tex(e.name), stacks,
                                                  glossary.SETS[e.wset], flags),
                    '```', '', e.desc, '',
                    '```{=latex}', r'\end{glentry}', '```', '']
    return '\n'.join(out)


def index_key(name):
    return name.upper()


def wordindex_latex(cats):
    es = sorted(glossary.all_entries(cats), key=lambda e: e.name)
    groups = []
    for e in es:
        c = e.name[0]
        g = c.upper() if c.isalpha() else ('0\u20139' if c.isdigit() else 'Symbols')
        if not groups or groups[-1][0] != g:
            groups.append((g, []))
        groups[-1][1].append(e)
    # symbols first, then digits, then letters
    order = {'Symbols': 0, '0\u20139': 1}
    groups.sort(key=lambda g: (order.get(g[0], 2), g[0]))
    lines = [r'\begin{multicols}{3}\small\raggedcolumns']
    for g, items in groups:
        lines.append(r'\wixgroup{%s}' % tex(g))
        for e in items:
            lines.append(r'\wix{%s}{%s}' % (tex(e.name), e.label))
    lines.append(r'\end{multicols}')
    return '\n'.join(lines)


# -------------------------------------------------------- LaTeX wrapper --

def run_pandoc(md):
    p = subprocess.run(
        ['pandoc', '-f', 'markdown+raw_tex-implicit_figures-citations',
         '-t', 'latex', '--top-level-division=chapter', '--wrap=preserve'],
        input=md, capture_output=True, text=True)
    if p.returncode:
        raise SystemExit('pandoc failed:\n' + p.stderr)
    if p.stderr.strip():
        print(p.stderr.strip())
    return p.stdout


def bold_table_heads(body):
    def fix(m):
        head = m.group(2)
        if r'\begin{minipage}' in head:
            head = head.replace(r'\raggedright', r'\raggedright\sffamily\bfseries')
            head = re.sub(r'(\\begin\{minipage\}\[b\]\{\\linewidth\})(?!\\raggedright)',
                          r'\1\\sffamily\\bfseries ', head)
        else:
            cells = head.rstrip()
            if cells.endswith(r'\\'):
                cells = cells[:-2]
            parts = [r'\tabhead{%s}' % c.strip() if c.strip() else ''
                     for c in cells.split(' & ')]
            head = ' & '.join(parts) + r' \\' + '\n'
        return m.group(1) + head + m.group(3)
    # (a table without a header has no \midrule: never look past its end)
    return re.sub(r'(\\toprule\\noalign\{\}\n)'
                  r'((?:(?!\\end\{longtable\}|\\endhead|\\endfirsthead).)*?)'
                  r'(\\midrule\\noalign\{\}\n)', fix, body, flags=re.S)


def postprocess(body):
    # pandoc wraps headings in \hypertarget, which leaves a stray anchor
    # (and a blank page) before a chapter; \label is enough
    body = re.sub(r'\\hypertarget\{([^{}]*)\}\{%\n(\\(?:chapter|section|subsection|'
                  r'subsubsection|paragraph)\*?\{.*?\\label\{\1\})\}',
                  r'\2', body, flags=re.S)
    body = body.replace(r'\texttt{', r'\code{')
    body = bold_table_heads(body)
    # a heading straight before a box: ask for the box's room before the
    # heading, so that the heading is not left alone at the foot of a page
    body = re.sub(r'(\\(?:sub)*section\{[^{}\n]*\}\\label\{[^{}]*\}\n\n)'
                  r'(\\needspace\{(\d+)\\baselineskip\}\n)',
                  lambda m: '\\needspace{%d\\baselineskip}\n' % (int(m.group(3)) + 3)
                  + m.group(1), body)
    # the same for a short paragraph that introduces the box (it ends
    # with a colon), with or without a heading before it
    body = re.sub(r'(\n\n)((?:\\(?:sub)*section\{[^{}\n]*\}\\label\{[^{}]*\}\n\n)?)'
                  r'((?:[^\\\n][^\n]*\n){0,3}?[^\\\n][^\n]*:\n\n)'
                  r'\\needspace\{(\d+)\\baselineskip\}\n',
                  lambda m: m.group(1) + '\\needspace{%d\\baselineskip}\n' % (
                      int(m.group(4)) + m.group(3).count('\n') + (3 if m.group(2) else 0))
                  + m.group(2) + m.group(3), body)
    body = body.replace(r'\begin{verbatim}', '\\begin{listingbox}\n\\begin{Verbatim}')
    body = body.replace(r'\end{verbatim}', '\\end{Verbatim}\n\\end{listingbox}')
    return body


TITLEPAGE = r"""
\begin{titlepage}
\thispagestyle{empty}
\begin{tikzpicture}[remember picture, overlay]
  \fill[navy] (current page.north west) rectangle ([yshift=-4.1in]current page.north east);
  \fill[accent] ([yshift=-4.1in]current page.north west) rectangle ([yshift=-4.16in]current page.north east);
  \node[anchor=north west, inner sep=0pt, text=white,
        font=\sffamily\bfseries\fontsize{60}{64}\selectfont]
    at ([xshift=1.2in, yshift=-1.25in]current page.north west) {Forth74};
  \node[anchor=north west, inner sep=0pt, text=white!78!navy,
        font=\sffamily\fontsize{17}{21}\selectfont]
    at ([xshift=1.22in, yshift=-2.35in]current page.north west)
    {A Forth system for the TI-74 BASICALC};
  \node[anchor=north west, inner sep=0pt, text=white!60!navy,
        font=\sffamily\fontsize{11}{14}\selectfont]
    at ([xshift=1.22in, yshift=-2.85in]current page.north west)
    {Version %(version)s \enspace\textbullet\enspace %(date)s};
  \node[anchor=north, inner sep=0pt]
    at ([yshift=-4.9in]current page.north)
    {\includegraphics[width=6.1in]{%(lcd)s}};
  \node[anchor=north west, inner sep=0pt, text=navy,
        font=\sffamily\bfseries\fontsize{34}{40}\selectfont]
    at ([xshift=1.2in, yshift=-6.55in]current page.north west) {%(doc)s};
  \node[anchor=north west, inner sep=0pt, text=muted, text width=6.1in,
        align=left, font={\sffamily\fontsize{13}{17}\selectfont
        \hyphenpenalty=10000\relax\exhyphenpenalty=10000\relax}]
    at ([xshift=1.22in, yshift=-7.35in]current page.north west) {%(blurb)s};
  \node[anchor=south west, inner sep=0pt, text=muted,
        font=\sffamily\fontsize{9}{11}\selectfont]
    at ([xshift=1.22in, yshift=0.85in]current page.south west)
    {%(repo)s \enspace\textbullet\enspace MIT License};
\end{tikzpicture}
\end{titlepage}
"""

COLOPHON = r"""
\thispagestyle{empty}
\vspace*{\fill}
{\small\color{muted}
\textbf{%(doctitle)s}\\
Forth74 version %(version)s, %(date)s.

Forth74 is free software, released under the MIT License. The cartridge
image, its sources, the tools and these documents are at
\url{https://%(repo)s}.

Forth74 has been tested in an emulator of the TI-74 and its devices,
and since December 2026 on a TI-74, with a Soigeneris cartridge and the
Universal BackPack Drive. %(statusref)s

TI-74 and BASICALC are trademarks of Texas Instruments Incorporated.
Forth74 is not a product of Texas Instruments and is not endorsed by it.

Typeset with \XeLaTeX{} in TeX Gyre Pagella, TeX Gyre Heros and DejaVu
Sans Mono. %(colophon_note)s\par}
\clearpage
"""

EXAMPLES_NOTE = ('The examples were typed at the emulated TI-74, and what they\n'
                 'show is what its display showed.')


def wrap(body, meta):
    pre = open(os.path.join(SRC, 'style.tex')).read()
    return (r'\documentclass[11pt,letterpaper,twoside,openany]{book}' + '\n'
            + pre + '\n'
            + r'\newcommand{\doctitle}{%s}' % meta['doctitle'] + '\n'
            + r'\usepackage{metalogo}' + '\n'
            + r'\hypersetup{pdftitle={%s}, pdfauthor={Forth74}, pdfsubject={%s}}'
              % (meta['doctitle'], meta['blurb']) + '\n'
            + r'\begin{document}' + '\n' + r'\frontmatter' + '\n'
            + TITLEPAGE % meta + COLOPHON % meta
            + r'\setcounter{tocdepth}{%d}' % meta.get('tocdepth', 1) + '\n'
            + r'\tableofcontents' + '\n' + r'\mainmatter' + '\n'
            + body + '\n' + r'\end{document}' + '\n')


def xelatex(texfile, runs=3):
    for n in range(runs):
        p = subprocess.run(['xelatex', '-interaction=nonstopmode', '-halt-on-error',
                            os.path.basename(texfile)], cwd=os.path.dirname(texfile),
                           capture_output=True, text=True)
        if p.returncode:
            log = p.stdout[-4000:]
            raise SystemExit('xelatex failed on %s:\n%s' % (texfile, log))
    log = open(texfile[:-4] + '.log', encoding='latin1').read()
    warn = [l for l in log.split('\n') if 'Overfull' in l or 'undefined' in l.lower()
            or 'Missing character' in l]
    return warn


# ---------------------------------------------------------------- books --

DOCS = {
    'manual': dict(doc='Reference Manual', doctitle='Forth74 Reference Manual',
                   lcdtext='Forth74 %s cold 6110 free' % CART, cursor=None,
                   blurb='The complete guide to the language, the files and '
                         'devices, machine code and every one of the 372 words.',
                   out='Forth74-Manual.pdf',
                   statusref=r'Appendix \ref{hardware-bring-up} lists what is '
                             r'known and what is still to be checked.'),
    'tutorial': dict(doc='Tutorial', doctitle='Forth74 Tutorial',
                     lcdtext=': HI ." Hello, TI-74!" ; HI', cursor=None,
                     blurb='Learning Forth on the TI-74, one short lesson at '
                           'a time, from the stack to files, devices and '
                           'machine code.',
                     out='Forth74-Tutorial.pdf',
                     statusref='The reference manual lists what is known and '
                               'what is still to be checked.',
                     tocdepth=0),
    'examples': dict(doc='Example Programs', doctitle='Forth74 Example Programs',
                     lcdtext='41 43 -72 -44 GRID FN31pr', cursor=None,
                     blurb='The 42 programs and word libraries of the examples '
                           'folder, one by one: what each is for, every word, '
                           'a session at the TI-74, how it works, and the '
                           'whole listing.',
                     out='Forth74-Examples.pdf',
                     statusref='The reference manual lists what is known and '
                               'what is still to be checked.',
                     tocdepth=1),
    'libraries': dict(doc='Libraries and Applications',
                      doctitle='Forth74 Libraries and Applications',
                      lcdtext='+0 16:39:02 299 28 153 10:24 S', cursor=None,
                      blurb='The 35 libraries of the lib folder, from strings '
                            'and arrays to finance; the thirty-eight applications of '
                            'the apps folder, among them a satellite tracker, an '
                            'orbit analyser and viewer, calculators, health and '
                            'fitness logs, a password vault, disk commands, five '
                            'games, an assembler, a monitor and tools for the '
                            'TI-99/4A; and the BASIC against Forth74 benchmarks.',
                      out='Forth74-Libraries.pdf',
                      statusref='The reference manual lists what is known and '
                                'what is still to be checked.',
                      libfiles=True,
                      tocdepth=1),
    'asmguide': dict(doc='Assembly Language Guide',
                     doctitle='Forth74 Assembly Language Guide',
                     lcdtext='2F00 MPY B,A', cursor=None,
                     blurb='TMS7000 assembly language on the TI-74 itself: '
                           'writing it with the editor, assembling it with ASM, '
                           'running it from Forth as routines and as words, and '
                           'debugging it with the monitor; whole programs; and '
                           'the same on a computer.',
                     out='Forth74-Assembly-Guide.pdf',
                     statusref='The reference manual lists what is known and '
                               'what is still to be checked.',
                     libfiles=True,
                     tocdepth=1),
    'cartridge': dict(doc='Cartridge Programming',
                      doctitle='Forth74 Cartridge Programming Guide',
                      lcdtext='RUN "FORTH"', cursor=11,
                      blurb='Putting Forth74 on a Soigeneris FLASH or COMBO '
                            'cartridge with an XGecu T48 or TL866II Plus '
                            'programmer, from a Mac, a Linux machine or a '
                            'Windows PC; or into RAM in the slot from a drive, '
                            'on the TI-74 itself.',
                      out='Forth74-Cartridge-Programming.pdf',
                      statusref='The steps in this guide have been carried out '
                                'on a Soigeneris COMBO cartridge with a T48 and '
                                'minipro on a Mac; the commands for Xgpro, Windows '
                                'and Linux were checked against the documentation '
                                'and sources of minipro 0.7.4 and against '
                                'XGecu\'s manual for Xgpro. RAMLOAD, and RWRAM\'s '
                                'transfers of FORTH74R.bin, have run under TI\'s ROMs '
                                'in the emulator, not yet on a TI-74.',
                      colophon_note='Cartridge, switch and adapter details follow '
                                    'version 1.7 of the Soigeneris cartridge manual.',
                      lcds={'banner': 'Forth74 %s cold 6110 free' % CART},
                      tocdepth=1),
    'ti74ref': dict(doc='TI-74 Technical Reference',
                    doctitle='TI-74 Technical Reference',
                    lcdtext='I/O error 255', cursor=None,
                    blurb='The TI-74 BASICALC from the inside: the processor, '
                          'the memory map, the display, keyboard, power and '
                          "DockBus; the operating system's ROMs, routines, "
                          'RAM and input and output; and the peripherals, from '
                          "TI's own to the HEXTIr and the Soigeneris HEXBUS "
                          'adapter with its BackPack drive.',
                    out='TI-74-Technical-Reference.pdf',
                    statusref=r'Chapter \ref{ref-unknown} lists what is not yet '
                              'known, and how each point could be settled.',
                    colophon_note='Every fact is given with its source; the ROM '
                                  'addresses are those of the PD12 system ROM.',
                    tocdepth=1),
    'devguide': dict(doc="Cartridge Developer's Guide",
                     doctitle="TI-74 Cartridge Developer's Guide",
                     lcdtext='RUN "HELLO"', cursor=11,
                     blurb='The TI-74 BASICALC as a cartridge sees it: the '
                           'hardware, the header and keyword table, the '
                           "operating system's services, the DockBus, and "
                           'the tools to build, test and burn a cartridge of '
                           'your own.',
                     out='Forth74-Developers-Guide.pdf',
                     statusref=r'Chapter \ref{what-is-not-known-yet} lists what rests '
                               'only on the system ROMs and other programs, and '
                               'how to settle each point on a TI-74.',
                     colophon_note='The sample cartridge was built with the '
                                   "repository's tools and run in its emulator "
                                   'when this guide was made.',
                     lcds={'hello': 'HELLO FROM A CARTRIDGE'},
                     tocdepth=1),
}


def make_lcd(name, text, cursor=None, width=6.1):
    path = os.path.join(BUILD, 'lcd-%s.pdf' % name)
    lcd.lcd_pdf(path, text, width, cursor)
    return os.path.basename(path)


def build_doc(name, do_verify):
    meta = dict(DOCS[name])
    meta.update(version=VERSION, date=DATE, repo=REPO)
    meta.setdefault('colophon_note', EXAMPLES_NOTE)
    meta['lcd'] = make_lcd(name, meta['lcdtext'], meta['cursor'])
    for key, text in meta.get('lcds', {}).items():     # pictures in the text
        make_lcd('%s-%s' % (name, key), text)
    md = read_source(name)
    cats = glossary.load()
    if '<!--GLOSSARY-->' in md:
        md = md.replace('<!--GLOSSARY-->', glossary_md(cats))
    if '<!--WORDINDEX-->' in md:
        md = md.replace('<!--WORDINDEX-->',
                        '```{=latex}\n' + wordindex_latex(cats) + '\n```')
    md, sessions = convert_blocks(md, name)
    bad = verify(sessions, name) if do_verify else 0
    bad += screens(name, True)
    body = postprocess(run_pandoc(md))
    texfile = os.path.join(BUILD, name + '.tex')
    open(texfile, 'w', encoding='utf-8').write(wrap(body, meta))
    warn = xelatex(texfile)
    for w in warn:
        print('  ' + w)
    shutil.copy(texfile[:-4] + '.pdf', os.path.join(HERE, meta['out']))
    print('wrote', os.path.join('docs', meta['out']))
    return bad


def build_card():
    import card
    return card.build(BUILD, HERE, VERSION, DATE, REPO)


def build_progcards():
    import progcards
    return progcards.build(BUILD, HERE, SRC, VERSION, DATE, REPO)


def read_source(name):
    d = os.path.join(SRC, name)
    if os.path.isdir(d):
        parts = sorted(f for f in os.listdir(d) if f.endswith('.md'))
        md = '\n\n'.join(open(os.path.join(d, f), encoding='utf-8').read()
                         for f in parts)
    else:
        md = open(os.path.join(SRC, name + '.md'), encoding='utf-8').read()
    for m in re.finditer(r'<!--FILE:([\w.]+)-->', md):
        body = open(os.path.join(SRC, 'files', m.group(1)), encoding='latin1').read()
        md = md.replace(m.group(0), '```forth\n' + body.rstrip('\n') + '\n```')
    for m in re.finditer(r'<!--EXAMPLE:([\w.]+)-->', md):
        body = open(os.path.join(ROOT, 'examples', m.group(1)), encoding='latin1').read()
        md = md.replace(m.group(0), '```forth\n' + body.rstrip('\n') + '\n```')
    for m in re.finditer(r'<!--ASMFILE:([\w./-]+)-->', md):
        body = open(os.path.join(ROOT, m.group(1)), encoding='latin1').read()
        md = md.replace(m.group(0), '```asm\n' + body.rstrip('\n') + '\n```')
    return md


def check_only():
    """Type the examples of the manual, the tutorial and the examples book
    at the emulated TI-74, without making the PDFs (no pandoc or TeX
    needed)."""
    bad = 0
    for name in ('manual', 'tutorial', 'examples', 'libraries', 'asmguide'):
        md, sessions = convert_blocks(read_source(name), name)
        bad += verify(sessions, name) + screens(name, False)
    print('documentation examples: %d differences' % bad)
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('what', nargs='*',
                    default=['manual', 'tutorial', 'card', 'examples', 'libraries',
                             'asmguide', 'progcards', 'cartridge', 'devguide', 'ti74ref'])
    ap.add_argument('--no-verify', action='store_true')
    ap.add_argument('--check', action='store_true',
                    help='only check the examples against the emulator; no PDFs')
    a = ap.parse_args()
    if a.check:
        raise SystemExit(1 if check_only() else 0)
    os.makedirs(BUILD, exist_ok=True)
    bad = 0
    for w in a.what:
        if w == 'card':
            build_card()
        elif w == 'progcards':
            build_progcards()
        else:
            bad += build_doc(w, not a.no_verify)
    if bad:
        raise SystemExit('%d examples differ from what the cartridge shows' % bad)


if __name__ == '__main__':
    main()
