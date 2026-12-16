#!/usr/bin/env python3
"""
progcards.py - the Forth74 program cards: a card for every example and
every application, the size of the reference card (7.5 x 3.5 inches),
to keep in the TI-74's case.  build() makes

    build/progcards-panels.pdf     the panels at their real size
    docs/Forth74-Program-Cards.pdf the same on US letter sheets, three
                                   cards a side, printed on both sides

A card has a program on each side.  The first card is the index.  The
examples' cards are made from the examples book (docs/src/examples):
each program's first paragraph, its words, and its "Try it" session,
which the book's check runs on the emulated TI-74.  The applications'
cards come from docs/src/cards/apps.md.  The sizes come from the tables
that tools/sizes.py keeps in the two books.

Each program gets the largest type, from 7.4 points down to 6, that
fits one side; a program that does not fit at 6 points takes both
sides of a card.
"""
import os
import re
import shutil
import subprocess

import card
import lcd

PW, PH = card.PW, card.PH
SIZES = [8.2, 7.8, 7.4, 7.1, 6.8, 6.5, 6.2, 6.0]
ARROW = '\u2192'


# ------------------------------------------------------------ the text --

def inline(s):
    """Markdown and the books' LaTeX within a line, for the cards."""
    s = re.sub(r'\s*\((?:see )?(?:chapter|section)s? \\ref\{[^}]*\}[^)]*\)', '', s)
    s = re.sub(r'(?:chapter|section) \\ref\{[^}]*\}', 'the book', s)
    s = s.replace(r'$\geq$', '\u2265').replace(r'$\leq$', '\u2264').replace(r'$\neq$', '\u2260')
    out = []
    for part in re.split(r'(`[^`]*`)', s):
        if part.startswith('`') and part.endswith('`') and len(part) > 1:
            out.append(r'\cd{%s}' % card.tex(part[1:-1]))
            continue
        t = card.tex(part)
        t = re.sub(r'\*([^*]+)\*', r'\\emph{\1}', t)
        t = re.sub(r'~([^~ ]+)~', r'\\textsubscript{\1}', t)
        t = re.sub(r'\\\^\{\}([^ ]+?)\\\^\{\}', r'\\textsuperscript{\1}', t)
        out.append(arrows(t))
    return ''.join(out)


def arrows(t):
    """Arrows and the like, which the narrow face lacks, from the mono."""
    return re.sub('([\u2190-\u21ff\u2264\u2265\u2260\u221a\u03c0])', r'{\\monofont \1}', t)


def keys_tex(s):
    """«x» keys in a session line, as boxed keys."""
    out = []
    for part in re.split('(\u00ab[^\u00bb]*\u00bb)', s):
        if part.startswith('\u00ab'):
            k = part[1:-1].strip()
            out.append(r'\kb{%s}' % card.tex(k or ' '))
        else:
            out.append(card.tex(part))
    return arrows(''.join(out))


class Card:
    def __init__(self, name, subtitle, category):
        self.name, self.subtitle, self.category = name, subtitle, category
        self.start = []          # lines to load and start it
        self.info = ''           # bytes, needs
        self.blocks = []         # ('p', text) ('sub', t) ('kv', rows) ('cw', rows)
        self.pages = 1           # ('code', lines) ('session', [(in, [out])])
        self.size = SIZES[0]


def cells(line):
    """A table row's cells, a | within `code` being part of a cell."""
    out, cur, code = [], '', False
    t = line.strip()
    t = t[1:] if t.startswith('|') else t
    t = t[:-1] if t.endswith('|') else t
    for ch in t:
        if ch == '`':
            code = not code
        if ch == '|' and not code:
            out.append(cur.strip())
            cur = ''
        else:
            cur += ch
    out.append(cur.strip())
    return out


def tables_and_text(lines):
    """Blocks from markdown lines: paragraphs, ### headings, tables, code."""
    blocks, para = [], []

    def flush():
        if para:
            blocks.append(('p', ' '.join(para)))
            para.clear()
    i = 0
    while i < len(lines):
        l = lines[i]
        if not l.strip():
            flush()
            i += 1
        elif l.startswith('### '):
            flush()
            blocks.append(('sub', l[4:].strip()))
            i += 1
        elif l.startswith('|'):
            flush()
            rows = []
            while i < len(lines) and lines[i].startswith('|'):
                row = cells(lines[i])
                if not re.match(r'^[-: ]+$', ''.join(row)):
                    rows.append(row)
                i += 1
            rows = rows[1:]                     # the heading row
            if rows and len(rows[0]) == 3:
                blocks.append(('cw', rows))
            elif rows:
                blocks.append(('kv', [(r[0], r[1]) for r in rows]))
        elif l.startswith('```'):
            flush()
            kind = l[3:].split()[0] if l[3:].strip() else ''
            j = i + 1
            while j < len(lines) and not lines[j].startswith('```'):
                j += 1
            body = lines[i + 1:j]
            if kind == 'session':
                blocks.append(('session', session(body)))
            elif kind in ('text', 'forth', 'asm', ''):
                blocks.append(('code', body))
            i = j + 1
        else:
            para.append(l.strip())
            i += 1
    flush()
    return blocks


def session(body, most=14):
    """A session block's lines: (input, [outputs]), at most `most` lines."""
    items = []
    for l in body:
        if not l.strip():
            continue
        if l.lstrip().startswith(ARROW) and items:
            items[-1][1].append(l.lstrip()[1:].strip())
            continue
        if ARROW in l:
            a, b = l.split(ARROW, 1)
            items.append((a.rstrip(), [b.strip()]))
        else:
            items.append((l.rstrip(), []))
    out, n = [], 0
    for inp, outs in items:
        n += 1 + max(0, len(outs) - 1)
        if n > most:
            out.append(('...', []))
            break
        out.append((inp, outs))
    return out


# ------------------------------------------------------------- sources --

def sizes(src):
    """{name: (bytes, needs)} from the books' tables."""
    out = {}
    t = open(os.path.join(src, 'examples', '01-using.md'), encoding='utf-8').read()
    for l in t.split('\n'):
        if l.startswith('| `'):
            cells = [c.strip() for c in l.strip().strip('|').split('|')]
            for k in range(0, len(cells) - 2, 3):
                if cells[k].startswith('`'):
                    out[cells[k].strip('`')] = (cells[k + 1], cells[k + 2])
    t = open(os.path.join(src, 'libraries', '01-using.md'), encoding='utf-8').read()
    head = '| Application | Bytes | With | Free after |'
    lines = t.split('\n')
    i = lines.index(head) + 2
    while i < len(lines) and lines[i].startswith('|'):
        c = [x.strip() for x in lines[i].strip().strip('|').split('|')]
        out[c[0].strip('`')] = (c[1], c[2].replace('`', ''), c[3])
        i += 1
    return out


def example_cards(src, size_of):
    cards = []
    folder = os.path.join(src, 'examples')
    for f in sorted(os.listdir(folder)):
        if not re.match(r'0[2-9]-', f):
            continue
        text = open(os.path.join(folder, f), encoding='utf-8').read()
        chapter = re.match(r'# (.*?)(?: \{#.*\})?\n', text).group(1)
        for m in re.finditer(r'(?ms)^## (\S+): (.*?) \{#ex-[\w-]+\}\n(.*?)(?=^## |\Z)', text):
            name, sub, body = m.groups()
            c = Card(name, sub, 'Example \u00b7 ' + chapter)
            parts = re.split(r'(?m)^### (.*)$', body)
            intro = parts[0]
            sect = dict(zip(parts[1::2], parts[2::2]))
            paras = [p.strip() for p in re.split(r'\n\s*\n', intro) if p.strip()
                     and not p.strip().startswith('```')]
            first = ' '.join(paras[0].split()) if paras else ''
            first = re.sub(r'\s*It takes \d+ bytes(, and[^.]*)?\.', lambda x: (
                ' It' + x.group(1)[5:] + '.') if x.group(1) else '', first).strip()
            c.blocks.append(('p', first))
            words = tables_and_text(sect.get('Words', '').split('\n'))
            c.blocks += [b for b in words if b[0] in ('cw', 'kv')]
            tried = re.search(r'```session[^\n]*\n(.*?)```', sect.get('Try it', ''), re.S)
            if tried:
                c.blocks.append(('sub', 'Try it'))
                c.blocks.append(('session', session(tried.group(1).split('\n'))))
            b, needs = size_of.get(name, ('', ''))[:2]
            c.info = '%s bytes' % b + (' \u00b7 %s' % needs if needs else '')
            c.start = ['INCLUDE 100.%s' % name]
            cards.append(c)
    return cards


def app_cards(src, size_of):
    text = open(os.path.join(src, 'cards', 'apps.md'), encoding='utf-8').read()
    cards = []
    for m in re.finditer(r'(?ms)^## (\S+): (.*?)\n(.*?)(?=^## |\Z)', text):
        name, sub, body = m.groups()
        lines = body.split('\n')
        cat = next(l[9:].strip() for l in lines if l.startswith('category:'))
        c = Card(name, sub, 'Application \u00b7 ' + cat)
        c.start = [l[6:].strip() for l in lines if l.startswith('start:')]
        rest = [l for l in lines if not l.startswith(('category:', 'start:'))]
        c.blocks = tables_and_text(rest)
        s = size_of.get(name)
        if s:
            b, needs, free = s
            c.info = '%s bytes' % b + (' \u00b7 needs %s' % needs if needs else '') + \
                     ' \u00b7 %s left' % free
        cards.append(c)
    return cards


# --------------------------------------------------------------- LaTeX --

PREAMBLE = r"""
\documentclass{article}
\usepackage[paperwidth=%(pw)sin,paperheight=%(ph)sin,left=0.15in,right=0.15in,
  top=0.12in,bottom=0.25in,footskip=0.13in]{geometry}
\usepackage{fontspec}
\setmainfont{Liberation Sans Narrow}[Ligatures=TeXOff]
\newfontfamily\monofont{DejaVu Sans Mono}[Scale=0.82]
\usepackage{xcolor}
\definecolor{navy}{HTML}{1F3A5F}
\definecolor{accent}{HTML}{B5482A}
\definecolor{ink}{HTML}{1E1E1E}
\definecolor{muted}{HTML}{5E6570}
\definecolor{rulecol}{HTML}{C5CBD3}
\definecolor{band}{HTML}{E8EDF3}
\usepackage{multicol}
\usepackage{graphicx}
\usepackage{fancyhdr}
\usepackage{needspace}
\setlength{\columnsep}{0.13in}
\setlength{\columnseprule}{0.3pt}
\renewcommand{\columnseprulecolor}{\color{rulecol}}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0pt}
\pagestyle{fancy}
\fancyhf{}
\renewcommand{\headrulewidth}{0pt}
\newcommand{\progname}{}
\fancyfoot[L]{\fontsize{5}{6}\selectfont\color{muted}Forth74 %(version)s Program Cards
  \enspace\textbullet\enspace\progname}
\fancyfoot[R]{\fontsize{5}{6}\selectfont\color{muted}Card \cardno\
  \ifodd\value{page}front\else back\fi}
\newcommand{\cardno}{\ifodd\value{page}\the\numexpr(\value{page}+1)/2\relax
  \else\the\numexpr\value{page}/2\relax\fi}
\newcommand{\cd}[1]{{\monofont #1}}
\newcommand{\kb}[1]{{\setlength{\fboxsep}{0.5pt}\setlength{\fboxrule}{0.3pt}\fbox{\monofont #1}}}
\newcommand{\nm}[1]{{\bfseries\color{navy}#1}}
\newcommand{\cw}[3]{\par\hangindent=0.9em\hangafter=1{\monofont\bfseries\color{navy}#1}\enspace{\color{ink}#2}%%
  \ifx\relax#3\relax\else\enspace{\color{muted}\itshape #3}\fi\par}
\newcommand{\kv}[2]{\par\hangindent=0.9em\hangafter=1{\bfseries\color{navy}#1}\enspace{\color{muted}#2}\par}
\newcommand{\sub}[1]{\par\needspace{3\baselineskip}\vspace{1.4pt}{\bfseries\color{accent}#1}\par\nopagebreak[4]}
\newcommand{\ses}[2]{\par\hangindent=1.2em\hangafter=1{\monofont\color{navy}#1}%%
  \ifx\relax#2\relax\else\hspace{0.6em plus 1fill}\penalty50\hspace{0pt plus -1fill}%%
  \hspace{0.6em}{\monofont\color{muted}→\,#2}\fi\par}
\newcommand{\code}[1]{\par{\monofont\color{ink}#1}\par}
\newcommand{\cardhead}[5]{%%
  \noindent{\fontsize{18}{19}\selectfont\bfseries\color{navy}#1}\hspace{0.6em}%%
  {\fontsize{9}{10}\selectfont\color{accent}\bfseries #2}\hfill
  {\fontsize{6}{7}\selectfont\color{muted}#3}\par\vspace{1pt}
  \noindent{\color{rulecol}\rule{\linewidth}{0.4pt}}\par\vspace{1pt}
  \noindent\begin{minipage}[t]{0.72\linewidth}\raggedright #4\end{minipage}\hfill
  \begin{minipage}[t]{0.26\linewidth}\raggedleft{\fontsize{6}{7}\selectfont\color{muted}#5}\end{minipage}\par
  \vspace{2.5pt}}
\begin{document}
\raggedright
"""


def body_tex(c):
    out = []
    for kind, v in c.blocks:
        if kind == 'p':
            out.append(r'\par %s\par\vspace{1.2pt}' % inline(v))
        elif kind == 'sub':
            out.append(r'\sub{%s}' % inline(v))
        elif kind == 'kv':
            for k, d in v:
                out.append(r'\kv{%s}{%s}' % (inline(k), inline(d)))
        elif kind == 'cw':
            for w, st, d in v:
                names = r'\ '.join(card.tex(x) for x in re.findall(r'`([^`]*)`', w)) or card.tex(w)
                out.append(r'\cw{%s}{%s}{%s}' % (names, card.tex(st), inline(d)))
        elif kind == 'code':
            for l in v:
                out.append(r'\code{%s}' % (card.tex(l).replace(' ', r'\ ') or r'\ '))
        elif kind == 'session':
            for inp, outs in v:
                shown = keys_tex(inp).replace(' ', r'\ ') if inp != '...' else r'\dots'
                out.append(r'\ses{%s}{%s}' % (shown, card.tex(outs[0]) if outs else ''))
                for o in outs[1:]:
                    out.append(r'\ses{}{%s}' % card.tex(o))
    return '\n'.join(out)


def card_tex(c):
    start = r'\\'.join(r'\cd{%s}' % keys_tex(s).replace(' ', r'\ ') for s in c.start)   # «keys» boxed
    size, lead = c.size, round(c.size * 1.13, 2)
    return '\n'.join([
        r'\clearpage\renewcommand{\progname}{%s}' % card.tex(c.name),
        r'\label{c-%s-a}' % c.name,
        r'\fontsize{%s}{%s}\selectfont' % (size, lead),
        r'\cardhead{%s}{%s}{%s}{%s}{%s}' % (card.tex(c.name), inline(c.subtitle),
                                           card.tex(c.category), start, card.tex(c.info)),
        r'\begin{multicols*}{3}',
        body_tex(c),
        r'\par\label{c-%s-b}' % c.name,
        r'\end{multicols*}'])


def notes_tex():
    return '\n'.join([r'\clearpage\renewcommand{\progname}{Notes}',
                      r'{\fontsize{12}{14}\selectfont\bfseries\color{navy}Notes}\par',
                      r'\vspace{2pt}{\color{rulecol}\rule{\linewidth}{0.4pt}}\par',
                      r'\vspace*{\fill}'])


def index_tex(cards, where, version, date, lcdfile, repo):
    """The first card: the cover and index in front, the use behind."""
    cats = []
    for c in cards:
        cat = c.category
        if not cats or cats[-1][0] != cat:
            cats.append((cat, []))
        p = where[c.name]
        cats[-1][1].append((c.name, '%d%s' % ((p + 1) // 2, '' if p % 2 else 'b')))
    lines, kind = [], None
    for cat, items in cats:
        k, _, sub = cat.partition(' \u00b7 ')
        if k != kind:
            kind = k
            lines.append(r'\par\needspace{3\baselineskip}\vspace{2pt}{\bfseries\color{navy}'
                         r'\MakeUppercase{%ss}}\par' % card.tex(k))
        lines.append(r'\par\needspace{2\baselineskip}\vspace{1pt}{\bfseries\color{accent}%s}\par'
                     % card.tex(sub))
        for n, k in items:
            lines.append(r'\par{\monofont\color{navy}%s}\dotfill %s\par' % (card.tex(n), k))
    front = '\n'.join([
        r'\clearpage\renewcommand{\progname}{Index}\fontsize{6.3}{7.1}\selectfont',
        r'\noindent\begin{minipage}[t]{2.3in}{\fontsize{22}{24}\selectfont\bfseries\color{navy}Forth74}\par',
        r'{\fontsize{9.5}{11}\selectfont\color{accent}\bfseries Program Cards}\par\vspace{1pt}',
        r'{\fontsize{6.3}{7.5}\selectfont\color{muted}Version %s \textbullet\ %d programs \textbullet\ %s}'
        % (version, len(cards), date),
        r'\end{minipage}\hfill\begin{minipage}[t]{4.6in}\vspace{2pt}\hfill'
        r'\includegraphics[width=4.5in]{%s}\end{minipage}\par\vspace{3pt}' % lcdfile,
        r'{\color{muted}The number is the card, and b its back. The applications first, then',
        r'the examples, as the books have them.}\par\vspace{2pt}',
        r'\begin{multicols*}{6}', '\n'.join(lines), r'\end{multicols*}'])
    back = r"""
\clearpage\renewcommand{\progname}{Using the cards}\fontsize{7.3}{8.3}\selectfont
{\fontsize{12}{14}\selectfont\bfseries\color{navy}Using the cards}\par\vspace{3pt}
\begin{multicols*}{3}
\sub{Loading a program}
Copy the file from the repository's \cd{apps} or \cd{examples} folder
onto the drive under its own name: \cd{examples/GRID} becomes
\cd{100.GRID}. Then \cd{INCLUDE 100.GRID} loads it, and each card's
first lines say how to start it.
\sub{What it needs}
Applications name the libraries to load first, from the \cd{lib}
folder, in the order given. A library that is missing stops the loading
with \cd{Load X first}. The card gives the bytes a program takes, of
the 6110 a cold Forth74 has; \cd{UNUSED .} shows what is left.
\sub{Room}
\cd{COLD} empties the dictionary, and goes last on a line. Each
application sets a marker of its own, so loading it again replaces it;
\cd{MARKER -X} before loading examples, and \cd{-X} afterwards, takes
them away. \cd{SAVE 100.WORK} keeps the dictionary on the drive and
\cd{OLD 100.WORK} brings it back in seconds.
\sub{Keys}
BREAK stops a program, and Q or BREAK leaves a menu. A number asked for
is typed and ended with ENTER; the left arrow takes a character back.
\sub{The rest}
The \emph{Forth74 Example Programs} book explains every example and
prints it whole; \emph{Forth74 Libraries and Applications} the
libraries and the applications; the \emph{Forth74 Assembly Language
Guide} the assembler and the monitor; and the reference card every word
of Forth74.
\sub{Printing}
Print at actual size on both sides of US letter paper, flipping on the
long edge, and cut on the solid lines; each card is 7.5 by 3.5 inches,
to go in the TI-74's case. %s
\end{multicols*}
""" % card.tex(repo)
    return front, back


def document(cards, order, where, version, date, lcdfile, repo, with_index=True):
    parts = [PREAMBLE % dict(pw=PW, ph=PH, version=version)]
    if with_index:
        front, back = index_tex(cards, where, version, date, lcdfile, repo)
        parts += [front, back]
    for item in order:
        parts.append(notes_tex() if item is None else card_tex(item))
    parts.append(r'\end{document}')
    return '\n'.join(parts) + '\n'


def label_pages(aux):
    pages = {}
    for m in re.finditer(r'\\newlabel\{c-(.+?)-(a|b)\}\{\{[^}]*\}\{(\d+)\}', open(aux).read()):
        pages.setdefault(m.group(1), {})[m.group(2)] = int(m.group(3))
    return {n: p['b'] - p['a'] + 1 for n, p in pages.items() if 'a' in p and 'b' in p}


def arrange(cards):
    """The order of the sides after the index card (sides 1 and 2): each
    program on one side, a program of two sides on the front and back of
    one card, with a notes side where nothing else fits."""
    order, pending, side = [], list(cards), 3
    while pending:
        c = pending.pop(0)
        if c.pages == 2 and side % 2 == 0:
            single = next((d for d in pending if d.pages == 1
                           and d.category == c.category), None)
            if single:
                pending.remove(single)
                order.append(single)
            else:
                order.append(None)
            side += 1
        order.append(c)
        side += c.pages
    if side % 2 == 0:
        order.append(None)
    where, s = {}, 3
    for item in order:
        if item is not None:
            where[item.name] = s
            s += item.pages
        else:
            s += 1
    return order, where


def compile_tex(build_dir, name, text, runs=1):
    path = os.path.join(build_dir, name + '.tex')
    open(path, 'w', encoding='utf-8').write(text)
    return card.run(path, runs), path[:-4] + '.pdf'


def fit(cards, build_dir, version, date, lcdfile, repo):
    """Each card's type size and sides: the largest size that fits one
    side, or else two."""
    for c in cards:
        c.size, c.pages = SIZES[0], 1
    for _ in range(len(SIZES) * 2 + 2):
        text = document(cards, cards, {}, version, date, lcdfile, repo, with_index=False)
        compile_tex(build_dir, 'progcards-fit', text)
        got = label_pages(os.path.join(build_dir, 'progcards-fit.aux'))
        changed = False
        for c in cards:
            if got.get(c.name, 1) > c.pages:
                k = SIZES.index(c.size)
                if k + 1 < len(SIZES):
                    c.size = SIZES[k + 1]
                elif c.pages == 1:
                    c.pages, c.size = 2, SIZES[0]
                else:
                    raise SystemExit('%s does not fit two sides' % c.name)
                changed = True
        if not changed:
            return
    raise SystemExit('the cards did not settle')


SIDE = r"""
\begin{tikzpicture}[remember picture, overlay]
  \coordinate (o) at ([xshift=-%(hw)sin, yshift=%(hh)sin]current page.center);
%(panels)s
  \draw[black!35, line width=0.3pt] (o) rectangle ++(%(pw)sin,-%(th)sin);
  \draw[black!35, line width=0.3pt]
    ([yshift=-%(ph)sin]o) -- ++(%(pw)sin,0)
    ([yshift=-%(ph2)sin]o) -- ++(%(pw)sin,0);
  %(note)s
\end{tikzpicture}
\newpage
"""

PANEL = (r"  \node[anchor=north west, inner sep=0pt] at ([yshift=-%sin]o)"
         r" {\includegraphics[page=%d]{progcards-panels.pdf}};")

NOTE = (r"\node[rotate=90, font=\fontsize{6.5}{8}\selectfont, text=black!55,"
        r" align=center] at ([xshift=0.25in]current page.west) "
        r"{Print at actual size (100\%%), on both sides, flipping on the long "
        r"edge, and cut on the lines: each card is 7.5 by 3.5 inches, to keep in "
        r"the TI-74's case.\\Forth74 %s Program Cards \textbullet\ sheet %d of %d "
        r"\textbullet\ %s};")


def build(build_dir, out_dir, src, version, date, repo):
    size_of = sizes(src)
    cards = app_cards(src, size_of) + example_cards(src, size_of)
    lcdfile = 'lcd-progcards.pdf'
    lcd.lcd_pdf(os.path.join(build_dir, lcdfile), 'INCLUDE 100.HELLO', 4.5)
    fit(cards, build_dir, version, date, lcdfile, repo)
    order, where = arrange(cards)
    log, pdf = compile_tex(build_dir, 'progcards-panels',
                           document(cards, order, where, version, date, lcdfile, repo), runs=2)
    for l in log.split('\n'):
        if 'Overfull' in l or 'Missing character' in l:
            print('  cards:', l)
    n = card.pages(pdf)
    got = label_pages(os.path.join(build_dir, 'progcards-panels.aux'))
    for c in cards:
        if got.get(c.name) != c.pages:
            raise SystemExit('%s takes %s sides, not %d' % (c.name, got.get(c.name), c.pages))
    if n % 2:
        raise SystemExit('the cards have an odd number of sides')
    sheets = -(-n // 6)
    hw, hh = PW / 2, PH * 3 / 2
    sides = []
    for s in range(sheets):
        for back in (0, 1):
            panels = '\n'.join(PANEL % (r * PH, 6 * s + 2 * r + 1 + back)
                               for r in range(3) if 6 * s + 2 * r + 1 + back <= n)
            note = NOTE % (version, s + 1, sheets, card.tex(repo)) if not back else ''
            sides.append(SIDE % dict(hw=hw, hh=hh, pw=PW, ph=PH, ph2=2 * PH, th=3 * PH,
                                     panels=panels, note=note))
    sheet = os.path.join(build_dir, 'progcards-sheet.tex')
    open(sheet, 'w').write(card.SHEET % dict(pages=''.join(sides)))
    card.run(sheet, 2)
    dst = os.path.join(out_dir, 'Forth74-Program-Cards.pdf')
    shutil.copy(sheet[:-4] + '.pdf', dst)
    sizes_used = sorted({c.size for c in cards})
    print('program cards: %d programs on %d cards (%d sheets), type %s to %s pt'
          % (len(cards), n // 2, sheets, sizes_used[0], sizes_used[-1]))
    print('wrote', os.path.relpath(dst, os.path.dirname(out_dir)))
    return n
