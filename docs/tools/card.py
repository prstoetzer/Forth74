#!/usr/bin/env python3
"""
card.py - the Forth74 quick reference card.

Six panels of 7.5 x 3.5 inches (190.5 x 88.9 mm), a little smaller than
the TI-74 itself (203 x 94 mm), so that the card goes into the case with
the calculator.  build() makes

    build/card-panels.pdf        the six panels at their real size
    docs/Forth74-Reference-Card.pdf
                                 the same on two US letter pages, to print
                                 on both sides and cut into three cards
                                 (front of card k = panel 2k-1, back = 2k)

Every word comes from docs/src/glossary, so the card lists all 372.
"""
import os
import re
import shutil
import subprocess

import glossary
import lcd

PW, PH = 7.5, 3.5          # panel size, inches


def tex(s):
    out = []
    for ch in s:
        out.append({
            '\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '$': r'\$',
            '&': r'\&', '#': r'\#', '%': r'\%', '_': r'\_',
            '^': r'\^{}', '~': r'\textasciitilde{}',
        }.get(ch, ch))
    return ''.join(out).replace('--', '-{}-')


def md(s):
    """The little Markdown the card text uses: `code`."""
    parts = re.split(r'(`[^`]*`)', s)
    return ''.join(r'\cd{%s}' % tex(p[1:-1]) if p.startswith('`') else tex(p)
                   for p in parts)


def stack(e):
    if len(e.stacks) == 1:
        return tex(e.stacks[0])
    return r'\enspace'.join('(%s)' % tex(s) for s in e.stacks)


def entries(cat):
    """Lines for a category: consecutive words with the same stack effect
    and no note share a line."""
    lines = []
    group = []

    def flush():
        if not group:
            return
        names = r'\ '.join(r'\nm{%s}' % tex(e.name) for e in group)
        e = group[0]
        fs = ''.join(g.flags for g in group)
        flags = ''.join(r'\fl{%s}' % f for f in 'IC' if f in fs)
        lines.append(r'\cw{%s%s}{%s}{%s}' % (names, flags, stack(e), md(e.short)))
        group.clear()

    for e in cat.entries:
        if group and (e.short or group[-1].short or e.stacks != group[-1].stacks
                      or len(group) >= 4):
            flush()
        group.append(e)
    flush()
    return lines


EXTRA = {
    'start': r"""
\cat{Getting started}
\kv{RUN "FORTH"}{at the BASIC prompt: enter Forth}
\kv{BYE}{back to BASIC, which finds an empty program}
\kv{OFF}{switch off; ON comes back to Forth}
\kv{COLD}{empty the dictionary (\cd{warm} keeps your words)}
\kv{BREAK}{stop a program}
\kv{\cd{-1 DWELL !}}{wait for a key at each line; \cd{0} none; \cd{400} 1 s}
\kv{\cd{INCLUDE 100.NAME}}{load a source file from the drive}
\kv{\cd{SAVE 100.NAME}}{save the dictionary; \cd{OLD} loads it}
\kv{\cd{.S  F.S}}{show the stacks}
\kv{\cd{WORDS  SEE x}}{list words; decompile x}
\cat{Numbers}
\kv{\cd{123 -45}}{single: -32768..32767 or 0..65535}
\kv{\cd{100000.}}{double (point at the end)}
\kv{\cd{\$1F \#99 \%101}}{hex, decimal, binary; \cd{\$-1F}}
\kv{\cd{'A'}}{character code (65)}
\kv{\cd{1E0 2.5E-3 6E}}{float: 16 digits, needs \cd{E}, \cd{BASE} 10}
\kv{\cd{HEX DECIMAL}}{\cd{BASE} 2 to 36; kept with the dictionary}
\cat{Notation}
\kv{n u x}{signed, unsigned, any cell (16 bits)}
\kv{d ud}{double (high cell on top)}
\kv{flag}{0 false, -1 true}
\kv{c-addr u}{a string; \cd{c-addr} alone: counted}
\kv{xt nt}{execution token, name token}
\kv{r \ F:}{float; effect on the float stack}
\kv{R:}{effect on the return stack}
\kv{fid fam ior}{file id (1), access method, I/O result}
\kv{\fl{I} \fl{C}}{immediate; only in a definition}
""",
    'exceptions': r"""
\sub{Error codes}
\begingroup\raggedright
-1 \cd{ABORT} \textbullet\ -2 \cd{ABORT"} \textbullet\ -3 stack full
\textbullet\ -4 stack empty \textbullet\ -5 return stack full
\textbullet\ -8 dictionary full \textbullet\ -10 divide by 0
\textbullet\ -11 out of range \textbullet\ -13 \cd{name ?}
\textbullet\ -14 compile only \textbullet\ -21 unsupported
\textbullet\ -22 control mismatch \textbullet\ -28 BREAK
\textbullet\ -38 file not found \textbullet\ -39 end of file
\textbullet\ -42 float divide by 0 \textbullet\ -43 float out of range
\textbullet\ -44/-45 float stack full/empty \textbullet\ -46 bad float
argument \textbullet\ -258 file already open \textbullet\ -300 bad image
\textbullet\ -512-s I/O error s\par\endgroup
""",
    'files': r"""
\sub{Specs and devices}
\begingroup\raggedright
\cd{dev.options}, up to 125 characters: \cd{100.HELLO} file on drive
100, \cd{12} printer, \cd{20.B=9600,D=8,P=N,S=1,T=C} serial port.
Devices: 1--8 tape \textbullet\ 10--19 printers (12 PC-324)
\textbullet\ 20--27 RS-232 (20 HEXTIr, HX-3000; 26/27 StarDust)
\textbullet\ 50--53 parallel \textbullet\ 70--73 modems
\textbullet\ 100--117 drives (100 BackPack, HEXTIr)
\textbullet\ 230 HEXTIr clock. One file open at a time.\par
\sub{DOCKBUS commands}
2 delete open file \textbullet\ 5 restore \textbullet\ 6 delete named
\textbullet\ 7 status \textbullet\ 8--10 service requests
\textbullet\ 12 verify \textbullet\ 13 format \textbullet\ 14 catalog
\textbullet\ 15 set options \textbullet\ 16 break \textbullet\ 80--239
the device's own.\par
\sub{Device status (ior = -512 - s)}
1 bad option/spec \textbullet\ 2 bad mode \textbullet\ 3 not found
\textbullet\ 4 not open \textbullet\ 5 already open \textbullet\ 7 end of
file \textbullet\ 8 record too long \textbullet\ 13 unsupported
\textbullet\ 255 no answer.\par\endgroup
""",
    'system': r"""
\sub{Memory map}
\kv{0000--007F}{registers r0--r127 (A, B; r75+ OS)}
\kv{0100--01FF}{peripheral file P0--P255}
\kv{2200--3FFF}{Forth74 RAM; dictionary 2212--39EF}
\kv{4000--BFFF}{the cartridge}
\kv{C000--DFFF}{system ROM bank (P6 bits 0--1)}
\kv{F000--FFFF}{CPU ROM}
\sub{MCALL}
\begingroup\raggedright
Loads r0--r15 from \cd{MREGS}, calls, stores them back. The routine ends
with RETS, may use r0--r31, keeps SP, stays below r75, and must not rely
on r2, r3.\par
\sub{CODE words}
Top of stack r10:r11 (high first), r8:r9 points to the second item; keep
r4--r9, r12--r13; r14--r27 free; end with \cd{NEXT, END-CODE}.\par
\sub{Keys and limits}
ENTER 13, OFF 230, BREAK 231, special keys 128 and up. Stacks: data 64, return
128, float 16. Dictionary 6110 bytes. Lines: 80 typed, 128 in a file.
Records 128. Names 31. Locals 16.\par\endgroup
""",
}

PREAMBLE = r"""
\documentclass{article}
\usepackage[paperwidth=%(pw)sin,paperheight=%(ph)sin,left=0.15in,right=0.15in,
  top=0.13in,bottom=0.25in,footskip=0.13in]{geometry}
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
\usepackage{tikz}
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
\fancyfoot[L]{\fontsize{5}{6}\selectfont\color{muted}Forth74 %(version)s Quick Reference
  \enspace\textbullet\enspace %(repo)s}
\fancyfoot[R]{\fontsize{5}{6}\selectfont\color{muted}\thepage\,/\,6}
\newcommand{\cd}[1]{{\monofont #1}}
\newcommand{\nm}[1]{{\bfseries\color{navy}#1}}
\newcommand{\fl}[1]{\,{\setlength{\fboxsep}{0.7pt}\colorbox{navy}{\color{white}\bfseries\fontsize{5.2}{5.5}\selectfont\,#1\,}}}
\newcommand{\cw}[3]{\par\hangindent=0.9em\hangafter=1 #1\enspace{\color{ink}#2}%%
  \ifx\relax#3\relax\else\enspace{\color{muted}\itshape #3}\fi\par}
\newcommand{\kv}[2]{\par\hangindent=0.9em\hangafter=1{\bfseries\color{navy}#1}\enspace{\color{muted}#2}\par}
\newcommand{\cat}[1]{\par\needspace{3\baselineskip}\vspace{2pt}\nointerlineskip
  \noindent{\setlength{\fboxsep}{1.1pt}\colorbox{navy}{\parbox{\dimexpr\linewidth-2\fboxsep\relax}{\color{white}\bfseries\fontsize{7.2}{8}\selectfont\hspace{1.5pt}#1\vphantom{Ag}}}}\par\nopagebreak[4]\vspace{1pt}\nopagebreak[4]}
\newcommand{\sub}[1]{\par\needspace{3\baselineskip}\vspace{1.4pt}{\bfseries\color{accent}#1}\par\nopagebreak[4]}
\begin{document}
\fontsize{%(size)s}{%(lead)s}\selectfont
\raggedright
"""

COVER = r"""
\noindent\begin{minipage}[t][0.66in][t]{2.55in}
{\fontsize{26}{28}\selectfont\bfseries\color{navy}Forth74}\par\vspace{1pt}
{\fontsize{9.5}{11}\selectfont\color{accent}\bfseries Quick Reference}\par\vspace{1.5pt}
{\fontsize{6.5}{8}\selectfont\color{muted}Version %(version)s \textbullet\ all 372 words \textbullet\ %(date)s}
\end{minipage}\hfill
\begin{minipage}[t][0.66in][t]{4.5in}\vspace{3pt}\hfill
\includegraphics[width=4.4in]{%(lcd)s}
\end{minipage}
\par\vspace{2pt}
"""


def card_tex(version, date, repo, lcdfile, size, lead):
    cats = {c.slug: c for c in glossary.load()}
    order = ['stack', 'arithmetic', 'comparison', 'memory', 'strings',
             'display', 'numout', 'defining', 'structures', 'compiler',
             'control', 'locals', 'exceptions', 'interpreter', 'float',
             'functions', 'files', 'tools', 'system']
    assert set(order) == set(cats), set(cats) ^ set(order)
    body = [EXTRA['start']]
    for slug in order:
        c = cats[slug]
        body.append(r'\cat{%s}' % tex(c.title))
        body += entries(c)
        if slug in EXTRA:
            body.append(EXTRA[slug])
    meta = dict(pw=PW, ph=PH, version=version, date=date, repo=repo,
                lcd=lcdfile, size=size, lead=lead)
    return (PREAMBLE % meta + COVER % meta
            + r'\begin{multicols*}{3}' + '\n' + '\n'.join(body) + '\n'
            + r'\end{multicols*}' + '\n' + r'\end{document}' + '\n')


SHEET = r"""
\documentclass{article}
\usepackage[letterpaper,margin=0pt]{geometry}
\usepackage{graphicx}
\usepackage{tikz}
\usepackage{fontspec}
\setmainfont{TeX Gyre Heros}
\pagestyle{empty}
\begin{document}
%(pages)s
\end{document}
"""

# one side of the sheet: three panels, centred, with cut and fold marks
SIDE = r"""
\begin{tikzpicture}[remember picture, overlay]
  \coordinate (o) at ([xshift=-%(hw)sin, yshift=%(hh)sin]current page.center);
  \node[anchor=north west, inner sep=0pt] at (o)
    {\includegraphics[page=%(a)d]{card-panels.pdf}};
  \node[anchor=north west, inner sep=0pt] at ([yshift=-%(ph)sin]o)
    {\includegraphics[page=%(b)d]{card-panels.pdf}};
  \node[anchor=north west, inner sep=0pt] at ([yshift=-%(ph2)sin]o)
    {\includegraphics[page=%(c)d]{card-panels.pdf}};
  \draw[black!35, line width=0.3pt] (o) rectangle ++(%(pw)sin,-%(th)sin);
  \draw[black!35, line width=0.3pt, dash pattern=on 3pt off 2pt]
    ([yshift=-%(ph)sin]o) -- ++(%(pw)sin,0)
    ([yshift=-%(ph2)sin]o) -- ++(%(pw)sin,0);
  %(note)s
\end{tikzpicture}
\newpage
"""

NOTE = (r"\node[rotate=90, font=\fontsize{6.5}{8}\selectfont, text=black!55,"
        r" align=center] at ([xshift=0.25in]current page.west) "
        r"{Print at actual size (100\%%), on both sides, flipping on the long "
        r"edge. Cut on the solid line; cut or fold on the dashed lines.\\"
        r"Each card is 7.5 by 3.5 inches, to keep in the TI-74's case. "
        r"Forth74 %s \textbullet\ %s};")


def run(texfile, runs=2):
    d = os.path.dirname(texfile)
    for _ in range(runs):
        p = subprocess.run(['xelatex', '-interaction=nonstopmode', '-halt-on-error',
                            os.path.basename(texfile)], cwd=d, capture_output=True,
                           text=True)
        if p.returncode:
            raise SystemExit('xelatex failed on %s:\n%s' % (texfile, p.stdout[-3000:]))
    return open(texfile[:-4] + '.log', encoding='latin1').read()


def pages(pdf):
    out = subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout
    return int(re.search(r'Pages:\s+(\d+)', out).group(1))


def build(build_dir, out_dir, version, date, repo):
    lcdfile = 'lcd-card.pdf'
    cart = re.match(r'\d+\.\d+\.\d+', version).group(0)   # 2.3.4a shows 2.3.4's banner
    lcd.lcd_pdf(os.path.join(build_dir, lcdfile), 'Forth74 %s cold 6110 free' % cart, 4.4)
    texfile = os.path.join(build_dir, 'card-panels.tex')
    # the largest type that fits the six panels
    for size in (7.4, 7.2, 7.0, 6.9, 6.8, 6.7, 6.6, 6.5, 6.4, 6.3, 6.2, 6.1, 6.0):
        lead = round(size * 1.12, 2)
        open(texfile, 'w', encoding='utf-8').write(
            card_tex(version, date, repo, lcdfile, size, lead))
        log = run(texfile, 1)
        n = pages(texfile[:-4] + '.pdf')
        if n <= 6:
            break
    if n > 6:
        raise SystemExit('the card needs %d panels' % n)
    for l in log.split('\n'):
        if 'Overfull' in l or 'Missing character' in l:
            print('  card:', l)
    print('card: %d panels at %spt' % (n, size))
    # the print sheet: fronts 1 3 5, backs 2 4 6 in the same rows
    hw, hh = PW / 2, PH * 3 / 2
    common = dict(hw=hw, hh=hh, pw=PW, ph=PH, ph2=2 * PH, th=3 * PH)
    note = NOTE % (version, repo)
    side1 = SIDE % dict(common, a=1, b=3, c=5, note=note)
    side2 = SIDE % dict(common, a=2, b=4, c=6, note='')
    sheet = os.path.join(build_dir, 'card-sheet.tex')
    open(sheet, 'w').write(SHEET % dict(pages=side1 + side2))
    run(sheet, 2)
    dst = os.path.join(out_dir, 'Forth74-Reference-Card.pdf')
    shutil.copy(sheet[:-4] + '.pdf', dst)
    print('wrote', os.path.relpath(dst, os.path.dirname(out_dir)))
    return n
