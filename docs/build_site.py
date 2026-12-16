#!/usr/bin/env python3
"""
build_site.py - make the Forth74 website, which GitHub Pages serves from
the docs folder: the eight guides and the program cards as web pages, made
from the same Markdown as the PDFs, the release notes and the rest of
README.md, the emulator's guide, and the site's own pages, on getting
started and on Forth in general (docs/site).

    python3 docs/build_site.py           make the site in docs/
    python3 docs/build_site.py --check   check it: type the examples of the
                                         site's own pages at the emulated
                                         TI-74, follow every link inside the
                                         site, and see that the pages were
                                         made from the sources as they are

Needs pandoc.  The guides' examples are checked by build_docs.py, which
makes the PDFs from the same sources; the site's own pages hold ```session
blocks of the same kind, which --check types at the emulated TI-74.  The
pictures of the display (```screen blocks) are drawn from what the
emulated TI-74 shows, and kept in docs/build/site-cache between runs.

Pages link to one another by paths from the site's root, written /manual/
and so on in docs/site; they are made relative, so that the site works
from GitHub Pages and from a folder alike.
"""
import argparse
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import build_docs as B  # noqa: E402
from build_docs import glossary, lcd, font5x7  # noqa: E402

SITE = os.path.join(HERE, 'site')                 # the site's own pages
OUT = HERE                                        # GitHub Pages serves docs/
CACHE = os.path.join(HERE, 'build', 'site-cache')
BASE = 'https://prstoetzer.github.io/Forth74/'
REPO = 'https://github.com/prstoetzer/Forth74'
MANIFEST = os.path.join(OUT, 'assets', 'manifest.json')

# the guides, in the order the site shows them: source, folder, menu title
GUIDES = [
    ('manual', 'manual', 'Reference Manual'),
    ('tutorial', 'tutorial', 'Tutorial'),
    ('examples', 'examples', 'Example Programs'),
    ('libraries', 'libraries', 'Libraries and Applications'),
    ('asmguide', 'asm', 'Assembly Language Guide'),
    ('cartridge', 'cartridge', 'Cartridge Programming'),
    ('devguide', 'devguide', "Cartridge Developer's Guide"),
    ('ti74ref', 'ti74ref', 'TI-74 Technical Reference'),
]
# folders the site writes and may empty again; nothing else in docs/ is touched
FOLDERS = [g[1] for g in GUIDES] + ['cards', 'forth', 'project', 'emulator']
TOPNAV = [('Get started', '/getting-started.html'), ('Documentation', '/documentation.html'),
          ('Forth', '/forth/index.html'), ('Emulator', '/emulator/index.html'), ('Downloads', '/downloads.html')]
# the emulator in the browser: its source, and the files of it the site serves
EMU_SRC = os.path.join(ROOT, 'emulator', 'browser')
EMU_FILES = ('cpu.js', 'model.js', 'system.js', 'periph.js', 'vfs.js', 'dis.js', 'emu.js', 'app.js', 'emulator.css')

ARROW = B.ARROW
WARN = []


def warn(msg):
    WARN.append(msg)
    print('warning: ' + msg)


def esc(s):
    return html.escape(s, quote=False)


def slugify(s):
    """An id as pandoc makes one from a heading."""
    s = re.sub(r'[^\w\s.-]', '', s.lower(), flags=re.UNICODE)
    s = re.sub(r'\s+', '-', s.strip())
    s = re.sub(r'^[^a-z]+', '', s)
    return s or 'section'


# --------------------------------------------------------- code blocks --

def forth_html(line):
    """A line of Forth, escaped, its comments muted (as build_docs's
    forth_markup does for the PDFs)."""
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
            out.append('<span class="c">%s</span>' % esc(line[i:]))
            break
        if tok == '(':
            k = line.find(')', j)
            k = n - 1 if k < 0 else k
            out.append('<span class="c">%s</span>' % esc(line[i:k + 1]))
            i = k + 1
            continue
        if up in B.STRING_WORDS:
            close = ')' if up == '.(' else '"'
            k = line.find(close, j + 1)
            k = n - 1 if k < 0 else k
            out.append('<span class="s">%s</span>' % esc(line[i:k + 1]))
            i = k + 1
            continue
        out.append(esc(tok))
        i = j
    return ''.join(out)


def asm_html(line):
    q = False
    for i, c in enumerate(line):
        if c == '"':
            q = not q
        elif c == ';' and not q:
            return esc(line[:i]) + '<span class="c">%s</span>' % esc(line[i:])
    return esc(line)


def keys_html(keys):
    groups = []
    for g in keys.split('\x1f'):
        out = []
        for kind, t in B.key_tokens(g):
            if kind == 'key':
                out.append('<kbd>%s</kbd>' % esc(t))
            else:
                out.append('<span class="typed">%s</span>' % esc(t))
        groups.append(' '.join(out))
    return '  '.join(groups)


def session_html(sb):
    """A session block as the PDFs show it: what is typed, and what the
    display shows after it, in a column of its own."""
    widths = [len(i) + (B.keys_width(k) + 2 if k else 0) for i, k, o in sb.items if o]
    col = max(min(max(widths, default=0) + 3, 60), 12)
    rows = []
    for inp, keys, outs in sb.items:
        shown, w = forth_html(inp), len(inp)
        if keys:
            shown += '  ' + keys_html(keys)
            w += B.keys_width(keys) + 2
        if outs:
            o = ['<span class="o">%s</span>' % esc(x) for x in outs]
            if w <= col - 2:
                rows.append(shown + ' ' * (col - w) + o[0])
            else:
                rows += [shown, ' ' * col + o[0]]
            rows += [' ' * col + x for x in o[1:]]
        else:
            rows.append(shown)
    return '<pre class="session">%s</pre>' % '\n'.join(rows)


def raw(h):
    return ['', '```{=html}', h, '```', '']


STACKOP = re.compile(r'\\stackop\{([^}]*)\}\{([^}]*)\}\{([^}]*)\}')


def stack_cells(items):
    return ''.join('<span class="cell">%s</span>' % esc(x.strip()) for x in items.split(',') if x.strip())


def latex_block(lines, name):
    """A raw LaTeX block of the sources, as HTML: the boxes, the appendix,
    the pictures of the display and the stack pictures; what is only for
    the page layout is left out."""
    out = []
    for l in lines:
        s = l.strip()
        m = re.match(r'\\begin\{(tipbox|notebox)\}(?:\[(.*)\])?', s)
        if m:
            title = m.group(2) or ('Try it' if m.group(1) == 'tipbox' else 'Note')
            out.append('<div class="box %s"><p class="box-title">%s</p>'
                       % ('tip' if m.group(1) == 'tipbox' else 'note', esc(title)))
            continue
        if re.match(r'\\end\{(tipbox|notebox)\}', s):
            out.append('</div>')
            continue
        if s == '\\appendix':
            out.append('<!--APPENDIX-->')
            continue
        m = re.search(r'\\includegraphics(?:\[[^]]*\])?\{lcd-(\w+)-(\w+)\.pdf\}', s)
        if m:
            text = B.DOCS[m.group(1)]['lcds'][m.group(2)]
            out.append(lcd_figure(lcd_svg_text(text), 'The TI-74 display: ' + text))
            continue
        ops = STACKOP.findall(s)
        if ops:
            for before, op, after in ops:
                out.append('<div class="stackop"><span class="stack">%s</span>'
                           '<code class="op">%s</code><span class="stack">%s</span></div>'
                           % (stack_cells(before), esc(op), stack_cells(after)))
            continue
        if re.match(r'\\(markboth|needspace|vspace|hspace|begin\{center\}|end\{center\})', s) or not s:
            continue
        warn('%s: raw LaTeX left out: %s' % (name, s))
    if any(x.startswith('<div class="stackop"') for x in out):
        out = ['<div class="stackops">'] + out + ['</div>']
    return raw('\n'.join(out)) if out else []


class Screens:
    """The ```screen blocks: keys typed at a fresh emulated TI-74, shown as
    a picture of the display they leave."""

    def __init__(self):
        self.todo = []               # (key, keys, where)

    def add(self, keys, where):
        key = hashlib.sha1((source_hash(('lib', 'apps', 'asm', 'docs/src/files')) + keys)
                           .encode()).hexdigest()[:16]
        self.todo.append((key, keys, where))
        return key

    def run(self):
        os.makedirs(CACHE, exist_ok=True)
        need = [t for t in self.todo if not os.path.exists(os.path.join(CACHE, t[0] + '.json'))]
        if need:
            import session as S
            work = tempfile.mkdtemp(prefix='f74site-')
            for d in ('lib', 'apps', 'asm'):
                for f in os.listdir(os.path.join(ROOT, d)):
                    shutil.copy(os.path.join(ROOT, d, f), os.path.join(work, '100.' + f))
            for f in os.listdir(os.path.join(B.SRC, 'files')):
                shutil.copy(os.path.join(B.SRC, 'files', f), work)
            for key, keys, where in need:
                sess = S.Session(files_dir=work)
                sess.enter('0 DWELL !\n' + keys, max_cycles=8_000_000_000)
                shown = [l.replace(' [key]', '') for l in sess.t.transcript if not l.startswith('> ')]
                if any(re.match(r'^(L\d+: )?[!-~]+ \?$', l) or l.startswith('Error') for l in shown):
                    warn('%s: the screen block went wrong: %r' % (where, shown[-3:]))
                m = getattr(sess.t, 'm', None)
                codes, cgram = (m.lcd.codes(), m.lcd.cgram) if m else (sess.t.codes, sess.t.cgram)
                cells = [[format(v, '05b').replace('0', '.').replace('1', '#')
                          for v in font5x7.rows(code, cgram)] for code in codes]
                with open(os.path.join(CACHE, key + '.json'), 'w') as f:
                    json.dump(cells, f)
            shutil.rmtree(work, ignore_errors=True)
        made = {}
        for key, keys, where in self.todo:
            with open(os.path.join(CACHE, key + '.json')) as f:
                made[key] = lcd_svg(json.load(f))
        return made


SCREENS = Screens()


def convert_blocks(md, name):
    """Fenced code blocks to HTML, and raw LaTeX blocks as latex_block has
    them; returns the Markdown and the session blocks found (to check)."""
    out, sessions = [], []
    lines = md.split('\n')
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith('```{'):
            kind = line[4:].split('}')[0].lstrip('=')
            j = i + 1
            while j < len(lines) and not lines[j].startswith('```'):
                j += 1
            body = lines[i + 1:j]
            if kind == 'latex':
                out += latex_block(body, name)
            elif kind == 'html':
                out += lines[i:j + 1]
            i = j + 1
            continue
        m = B.FENCE.match(line)
        if not m:
            out.append(line)
            i += 1
            continue
        kind, opts = m.group(1), m.group(2).split()
        j = i + 1
        while j < len(lines) and not lines[j].startswith('```'):
            j += 1
        block = lines[i + 1:j]
        where = '%s.md:%d' % (name, i + 2)
        if kind == 'session':
            sb = B.SessionBlock(block, opts, where)
            sessions.append(sb)
            h = session_html(sb)
        elif kind == 'lcd':           # a line of the display, drawn from its text
            text = block[0] if block else ''
            h = lcd_figure(lcd_svg_text(text), 'The TI-74 display: ' + text)
            if len(block) > 1:
                h = h.replace('</figure>', '<figcaption>%s</figcaption></figure>' % esc(block[1]))
        elif kind == 'screen':
            key = SCREENS.add('\n'.join(block), where)
            h = '<figure class="lcd"><img src="/assets/lcd/%s.svg" alt="The TI-74 display" ' \
                'loading="lazy"></figure>' % key
        elif kind in ('text', 'hex', ''):
            h = '<pre class="text">%s</pre>' % esc('\n'.join(block))
        elif kind == 'asm':
            h = '<pre class="asm">%s</pre>' % '\n'.join(asm_html(l) for l in block)
        else:
            h = '<pre class="forth">%s</pre>' % '\n'.join(forth_html(l) for l in block)
        out += raw(h)
        i = j + 1
    return '\n'.join(out), sessions


def inline(md):
    """The few LaTeX commands the sources use in running text, outside code,
    as HTML; \\ref as a mark that resolve() turns into a link."""
    out, fence = [], False
    for line in md.split('\n'):
        if line.startswith('```'):
            fence = not fence
            out.append(line)
            continue
        if fence:
            out.append(line)
            continue
        parts = re.split(r'(`+[^`]*`+)', line)
        for k in range(0, len(parts), 2):
            p = parts[k]
            p = re.sub(r'\\ref\{([^}]*)\}', '\u27e6ref:\\1\u27e7', p)
            p = re.sub(r'\\key\{([^}]*)\}', r'<kbd>\1</kbd>', p)
            p = re.sub(r'\\glflag\{([^}]*)\}', r'<span class="gl-flag">\1</span>', p)
            p = p.replace('$\\geq$', '\u2265').replace('$\\neq$', '\u2260').replace('$\\leq$', '\u2264')
            parts[k] = p
        out.append(''.join(parts))
    return '\n'.join(out)


# ------------------------------------------------- the display as SVG --

class SvgCanvas:
    """The calls lcd.draw makes, as SVG (the origin at the foot, as in PDF)."""

    def __init__(self):
        self.rounds, self.dots, self.fill = [], {}, '#000000'

    def setFillColor(self, c):
        self.fill = c

    def rect(self, x, y, w, h, stroke=0, fill=1):
        self.dots.setdefault(self.fill, []).append((x, y, w, h))

    def roundRect(self, x, y, w, h, r, stroke=0, fill=1):
        self.rounds.append((self.fill, x, y, w, h, r))

    def svg(self, w, h, title):
        def n(v):
            return ('%.2f' % v).rstrip('0').rstrip('.')
        out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %s %s" role="img">'
               % (n(w), n(h)), '<title>%s</title>' % esc(title)]
        for fill, x, y, ww, hh, r in self.rounds:
            out.append('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"/>'
                       % (n(x), n(h - y - hh), n(ww), n(hh), n(r), fill))
        for fill, rects in self.dots.items():
            d = ''.join('M%s %sh%sv%sh-%sz' % (n(x), n(h - y - hh), n(ww), n(hh), n(ww))
                        for x, y, ww, hh in rects)
            out.append('<path fill="%s" d="%s"/>' % (fill, d))
        out.append('</svg>')
        return '\n'.join(out)


def lcd_svg(cells=None, text='', cursor=None, title='The TI-74 display'):
    width = lcd.COLS * 6 - 1 + 2 * 5 + 8         # one unit a dot
    c = SvgCanvas()
    h = lcd.draw(c, 0, 0, width, text, cursor, cells=cells)
    return c.svg(width, h, title)


LCD_TEXT = {}


def lcd_svg_text(text, cursor=None):
    key = 't-' + hashlib.sha1(('%s|%s' % (text, cursor)).encode()).hexdigest()[:12]
    LCD_TEXT[key] = lcd_svg(text=text, cursor=cursor, title='The TI-74 display: ' + text)
    return key


def lcd_figure(key, alt):
    return ('<figure class="lcd"><img src="/assets/lcd/%s.svg" alt="%s" loading="lazy"></figure>'
            % (key, html.escape(alt)))


# ----------------------------------------------------------- glossary --

def glossary_md(cats):
    out = []
    for c in cats:
        out += ['## %s {#gl-%s}' % (c.title, c.slug), '']
        if c.intro:
            out += [c.intro, '']
        for e in c.entries:
            stacks = ' '.join('<span class="gl-stack">( %s )</span>' % esc(s) for s in e.stacks)
            flags = ''.join(' <span class="gl-flag">%s</span>' % f for f in e.flags)
            out += raw('<div class="gl-entry" id="%s"><p class="gl-head"><code class="gl-name">%s'
                       '</code> %s <span class="gl-set">%s</span>%s</p>'
                       % (e.label, esc(e.name), stacks, glossary.SETS[e.wset], flags))
            out += [e.desc, '']
            out += raw('</div>')
    return '\n'.join(out)


def wordindex_md(cats):
    es = sorted(glossary.all_entries(cats), key=lambda e: e.name)
    groups = []
    for e in es:
        c = e.name[0]
        g = c.upper() if c.isalpha() else ('0\u20139' if c.isdigit() else 'Symbols')
        if not groups or groups[-1][0] != g:
            groups.append((g, []))
        groups[-1][1].append(e)
    order = {'Symbols': 0, '0\u20139': 1}
    groups.sort(key=lambda g: (order.get(g[0], 2), g[0]))
    h = ['<div class="wordindex">']
    for g, items in groups:
        h.append('<section class="wi-group"><h3 class="wi-head">%s</h3><p>' % esc(g))
        h.append(' '.join('<a href="#%s"><code>%s</code></a>' % (e.label, esc(e.name)) for e in items))
        h.append('</p></section>')
    h.append('</div>')
    return '\n'.join(raw('\n'.join(h)))


# ------------------------------------------------------------- pandoc --

def pandoc(md):
    p = subprocess.run(['pandoc', '-f', 'markdown+raw_tex-implicit_figures-citations',
                        '-t', 'html5', '--section-divs', '--wrap=preserve'],
                       input=md, capture_output=True, text=True)
    if p.returncode:
        raise SystemExit('pandoc failed:\n' + p.stderr)
    for l in p.stderr.strip().split('\n'):
        if l.strip():
            warn('pandoc: ' + l)
    return p.stdout


SECTION = re.compile(r'<section id="([^"]*)" class="level(\d)([^"]*)">')


def split_chapters(body):
    """The level-1 sections of pandoc's output, each a chapter: [(id, html)].
    Whatever comes before the first goes with it."""
    chapters, depth, start, lead = [], 0, None, ''
    pos = 0
    for m in re.finditer(r'<section id="([^"]*)" class="level(\d)[^"]*">|</section>', body):
        if m.group(0) == '</section>':
            depth -= 1
            if depth == 0:
                chapters.append([cid, body[start:m.end()]])
                pos = m.end()
            continue
        if depth == 0:
            if not chapters and start is None:
                lead = body[:m.start()]
            cid, start = m.group(1), m.start()
        depth += 1
    if chapters and lead.strip():
        chapters[0][1] = lead + chapters[0][1]
    tail = body[pos:]
    if chapters and tail.strip():
        chapters[-1][1] += tail
    return chapters


class Heading:
    def __init__(self, hid, level, title, number, page):
        self.id, self.level, self.title, self.number, self.page = hid, level, title, number, page


def number_headings(chapters):
    """Numbers as the PDFs have them (secnumdepth 1: chapters and sections;
    letters for chapters after \\appendix); returns the headings in order,
    and puts each number before its heading's text."""
    heads, ch, sec, appendix = [], 0, 0, False
    for c in chapters:
        cid, h = c
        parts = re.split(r'(<!--APPENDIX-->|<section id="[^"]*" class="level\d[^"]*">)', h)
        out = []
        pending = None
        for p in parts:
            if p == '<!--APPENDIX-->':
                appendix, ch = True, 0
                continue
            m = SECTION.match(p)
            if m:
                hid, level, cls = m.group(1), int(m.group(2)), m.group(3)
                number = None
                if 'unnumbered' not in cls:
                    if level == 1:
                        ch += 1
                        sec = 0
                        number = chr(64 + ch) if appendix else str(ch)
                    elif level == 2 and ch:
                        sec += 1
                        number = '%s.%d' % (chr(64 + ch) if appendix else ch, sec)
                pending = (hid, level, number)
                out.append(p)
                continue
            if pending:
                hid, level, number = pending
                m = re.match(r'(\s*<h%d[^>]*>)(.*?)(</h%d>)' % (level, level), p, re.S)
                if m:
                    title = re.sub(r'<[^>]+>', '', m.group(2))
                    heads.append(Heading(hid, level, html.unescape(title), number, cid))
                    if number:
                        p = (m.group(1) + '<span class="secno">%s</span> ' % number + m.group(2)
                             + m.group(3) + p[m.end():])
                pending = None
            out.append(p)
        c[1] = ''.join(out)
    return heads


def ids_in(h):
    return set(re.findall(r'\sid="([^"]*)"', h))


# ---------------------------------------------------------- the pages --

class Page:
    def __init__(self, path, title, body, section, guide=None, desc='', toc=None, pdf=None,
                 source=None):
        self.path, self.title, self.body, self.section = path, title, body, section
        self.guide, self.desc, self.toc, self.pdf, self.source = guide, desc, toc, pdf, source
        self.prev = self.next = None


PAGES = []
SEARCH = []


def rel(frm, to):
    """The link from the page at frm to the root path to (both from the
    site's root; to may end in #fragment)."""
    to, _, frag = to.partition('#')
    r = os.path.relpath(to.lstrip('/') or 'index.html', os.path.dirname(frm) or '.')
    return r + ('#' + frag if frag else '')


def text_of(h):
    t = re.sub(r'<(pre|script|style)[^>]*>.*?</\1>', ' ', h, flags=re.S)
    t = re.sub(r'<[^>]+>', ' ', t)
    return re.sub(r'\s+', ' ', html.unescape(t)).strip()


def build_guide(name, folder, menu):
    meta = B.DOCS[name]
    md = B.read_source(name)
    cats = glossary.load()
    md = md.replace('<!--GLOSSARY-->', glossary_md(cats)).replace('<!--WORDINDEX-->', wordindex_md(cats))
    md, sessions = convert_blocks(md, name)
    body = pandoc(inline(md))
    chapters = split_chapters(body)
    heads = number_headings(chapters)
    page_of = {}
    for cid, h in chapters:
        for i in ids_in(h):
            page_of.setdefault(i, cid)
    by_id = {hd.id: hd for hd in heads}

    def resolve(m):
        label = m.group(1)
        if label not in page_of:
            warn('%s: \\ref{%s} names no label' % (name, label))
            return '??'
        hd = by_id.get(label)
        num = hd.number if hd else None
        if not num:              # an unnumbered heading: its chapter's or section's number
            last = None
            for x in heads:
                if x.number and x.page == page_of[label] and (x.level == 1 or last is None
                                                               or x.level >= last.level):
                    last = x
                if x.id == label:
                    break
            num = last.number if last else '§'
        return '<a class="xref" href="/%s/%s.html#%s">%s</a>' % (folder, page_of[label], label, num)

    pages = []
    for cid, h in chapters:
        h = re.sub('\u27e6ref:([^\u27e7]*)\u27e7', resolve, h)

        def local(m, cid=cid):
            i = m.group(1)
            if i in page_of and page_of[i] != cid:
                return 'href="/%s/%s.html#%s"' % (folder, page_of[i], i)
            return m.group(0)
        h = re.sub(r'href="#([^"]*)"', local, h)
        top = next(x for x in heads if x.id == cid)
        toc = [(x.id, x.title, x.number, x.level) for x in heads if x.page == cid and x.level in (2, 3)]
        title = ('%s %s' % (top.number, top.title)) if top.number else top.title
        p = Page('%s/%s.html' % (folder, cid), top.title, h, 'docs', guide=folder,
                 desc='%s: %s' % (meta['doctitle'], top.title), toc=toc, pdf=meta['out'])
        p.heading = title
        pages.append(p)
    for a, b in zip(pages, pages[1:]):
        a.next, b.prev = b, a
    chapters_list = [(p, next(x for x in heads if x.id == p.path.split('/')[1][:-5])) for p in pages]
    rows = ''.join('<li><a href="/%s">%s%s</a></li>'
                   % (p.path, '<span class="secno">%s</span> ' % hd.number if hd.number else '',
                      esc(hd.title)) for p, hd in chapters_list)
    blurb = meta['blurb']
    index = Page('%s/index.html' % folder, meta['doctitle'],
                 '<h1>%s</h1>\n<p class="lede">%s</p>\n<p class="pdflink"><a href="/%s">The whole guide as a '
                 'PDF</a>, made from the same text.</p>\n<ol class="chapters">%s</ol>'
                 % (esc(meta['doctitle']), esc(blurb), meta['out'], rows),
                 'docs', guide=folder, desc=blurb, pdf=meta['out'])
    if pages:
        index.next, pages[0].prev = pages[0], index
    GUIDE_NAV[folder] = (meta['doctitle'], [index] + pages)
    PAGES.extend([index] + pages)
    for p in pages:
        for x in heads:
            if x.page == p.path.split('/')[1][:-5]:
                SEARCH.append({'t': x.title, 'u': '%s#%s' % (p.path, x.id), 's': meta['doctitle'],
                               'n': x.number or ''})
    return sessions


GUIDE_NAV = {}


# ------------------------------------------------ Markdown from the repo --

def fix_links(md, src_path, out_path):
    """Links and pictures in a Markdown file of the repository (src_path,
    from the root), for its page at out_path: to the page made of a file, to
    a file the site serves, or else to the file on GitHub."""
    pages_of = {'emulator/README.md': '/project/emulator.html',
                'docs/SATTRACK-line-by-line.md': '/libraries/sattrack-line-by-line.html'}

    def target(t):
        if re.match(r'^[a-z]+:', t) or t.startswith('#'):
            return t
        path, _, frag = t.partition('#')
        frag = '#' + frag if frag else ''
        full = os.path.normpath(os.path.join(os.path.dirname(src_path), path))
        if full in pages_of:
            return pages_of[full] + frag
        if full.startswith('docs/') and os.path.isfile(os.path.join(ROOT, full)) \
                and not full.endswith(('.md', '.py')):
            return '/' + full[5:] + frag
        kind = 'tree' if os.path.isdir(os.path.join(ROOT, full)) else 'blob'
        return '%s/%s/main/%s%s' % (REPO, kind, full, frag)
    return re.sub(r'(!?\[[^\]]*\])\(([^)\s]+)\)', lambda m: m.group(1) + '(' + target(m.group(2)) + ')',
                  md), md


def md_page(md, path, title, section, desc='', guide=None, source=None, lead=''):
    """A page from Markdown (code blocks as the guides have them)."""
    md, sessions = convert_blocks(md, path)
    h = pandoc(inline(md))
    heads = []
    for m in re.finditer(r'<section id="([^"]*)" class="level(\d)[^"]*">\s*<h\d[^>]*>(.*?)</h\d>', h, re.S):
        heads.append((m.group(1), html.unescape(re.sub(r'<[^>]+>', '', m.group(3))), None, int(m.group(2))))
    toc = [x for x in heads if x[3] in (2, 3)]
    p = Page(path, title, lead + h, section, guide=guide, desc=desc, toc=toc, source=source)
    PAGES.append(p)
    for hid, t, _, level in heads:
        SEARCH.append({'t': t, 'u': '%s#%s' % (path, hid), 's': title if level > 1 else section_name(section)})
    if not any(x[3] == 1 for x in heads):
        SEARCH.append({'t': title, 'u': path, 's': section_name(section)})
    return p, sessions


def section_name(s):
    return {'docs': 'Documentation', 'forth': 'Forth', 'project': 'Project', 'home': 'Forth74',
            'emulator': 'Emulator'}.get(s, s)


def readme_pages():
    """README.md as pages: the release notes together, and each other part
    on its own."""
    src = open(os.path.join(ROOT, 'README.md'), encoding='utf-8').read()
    parts = re.split(r'^## ', src, flags=re.M)
    intro, rest = parts[0], parts[1:]
    notes, others = [], []
    for p in rest:
        title = p.split('\n', 1)[0].strip()
        if re.match(r'(New in|Fixed in|What is new in) ', title):
            notes.append(p)
        else:
            others.append((title, p))
    md = '# Release notes\n\nWhat each release of Forth74 brought, newest first, as README.md ' \
         'gives it. The releases themselves, with the cartridge image and the PDFs, are on ' \
         '[GitHub](%s/releases).\n\n' % REPO
    md += '\n'.join('## ' + p for p in notes)
    md, _ = fix_links(md, 'README.md', 'project/releases.html')
    pages = [md_page(md, 'project/releases.html', 'Release notes', 'project',
                     desc='What each release of Forth74 brought.')[0]]
    skip = {'Documentation', 'A TI-74 emulator', 'Upgrading'}
    for title, p in others:
        if title in skip:
            continue
        slug = slugify(title)
        body = '# ' + p.replace('\n### ', '\n## ').replace('\n#### ', '\n### ')
        body, _ = fix_links(body, 'README.md', 'project/%s.html' % slug)
        pages.append(md_page(body, 'project/%s.html' % slug, title, 'project',
                             desc='Forth74: %s' % title)[0])
    up = next(p for t, p in others if t == 'Upgrading')
    upm, _ = fix_links('# ' + up, 'README.md', 'project/upgrading.html')
    pages.insert(1, md_page(upm, 'project/upgrading.html', 'Upgrading', 'project',
                            desc='Upgrading Forth74 from an earlier release.')[0])
    return pages, intro


def other_pages():
    em = open(os.path.join(ROOT, 'emulator', 'README.md'), encoding='utf-8').read()
    em, _ = fix_links(em, 'emulator/README.md', 'project/emulator.html')
    md_page(em, 'project/emulator.html', 'The desktop emulator', 'project',
            desc='A TI-74 on your computer, running TI\'s own ROMs, with folders as drives.')
    st = open(os.path.join(HERE, 'SATTRACK-line-by-line.md'), encoding='utf-8').read()
    st, _ = fix_links(st, 'docs/SATTRACK-line-by-line.md', 'libraries/sattrack-line-by-line.html')
    p, _ = md_page(st, 'libraries/sattrack-line-by-line.html', 'SATTRACK, line by line', 'docs',
                   guide='libraries', desc='A walk through the satellite tracker, line by line.')
    title, pages = GUIDE_NAV['libraries']
    pages[-1].next, p.prev = p, pages[-1]
    pages.append(p)
    cards = open(os.path.join(B.SRC, 'cards', 'apps.md'), encoding='utf-8').read()
    md_page(cards_md(cards), 'cards/index.html', 'Program cards', 'docs', guide=None,
            desc='Quick references for the 37 applications.')


def start_html(line):
    """A card's start line: what is typed, then any «keys» pressed at the
    prompt it brings, drawn as the sessions draw them."""
    groups = B.KEYS.findall(line)
    if not groups:
        return forth_html(line)
    return forth_html(line[:B.KEYS.search(line).start()].rstrip()) + '  ' + keys_html('\x1f'.join(groups))


def cards_md(src):
    """The program cards' source as a page: each card a section, its
    category and the lines that start it shown at its head."""
    out = ['# Program cards', '',
           'A card for each application: how to start it and what its keys and commands do. '
           'They are printed four to a page in [the program cards PDF](/Forth74-Program-Cards.pdf), '
           'to cut out and keep with the TI-74; the [libraries and applications '
           'guide](/libraries/index.html) has the whole story of each.', '']
    body = src.split('\n## ', 1)[1]
    for card in ('## ' + body).split('\n## '):
        lines = card.lstrip('#').strip().split('\n')
        head, rest = lines[0], lines[1:]
        cat = [l[9:].strip() for l in rest if l.startswith('category:')]
        start = [l[6:].strip() for l in rest if l.startswith('start:')]
        rest = [l for l in rest if not l.startswith(('category:', 'start:'))]
        rest = [re.sub(r'^### ', '#### ', l) for l in rest]
        out += ['## %s' % head, '']
        h = '<div class="card-meta">'
        if cat:
            h += '<span class="card-cat">%s</span>' % esc(cat[0])
        if start:
            h += '<pre class="forth start">%s</pre>' % '\n'.join(start_html(s) for s in start)
        out += raw(h + '</div>')
        out += rest + ['']
    return '\n'.join(out)


# ---------------------------------------------------------- the frame --

def nav_html(page):
    """The menu beside the page: its guide's chapters, or its section's pages."""
    items = []
    if page.guide and page.guide in GUIDE_NAV:
        title, pages = GUIDE_NAV[page.guide]
        items.append('<p class="nav-title"><a href="/%s/index.html">%s</a></p><ol>' % (page.guide, esc(title)))
        for p in pages[1:]:
            cur = ' class="current"' if p is page else ''
            num = getattr(p, 'heading', p.title)
            items.append('<li%s><a href="/%s">%s</a>' % (cur, p.path, esc(num)))
            if p is page and p.toc:
                items.append('<ul>%s</ul>' % ''.join('<li><a href="#%s">%s</a></li>' % (i, esc(t))
                                                     for i, t, n, lv in p.toc if lv == 2))
            items.append('</li>')
        items.append('</ol>')
        items.append('<p class="nav-other"><a href="/documentation.html">All the guides</a></p>')
    else:
        group = SECTION_NAV.get(page.section, [])
        if group:
            items.append('<p class="nav-title">%s</p><ol>' % esc(section_name(page.section)))
            for title, path in group:
                cur = ' class="current"' if path == '/' + page.path else ''
                items.append('<li%s><a href="%s">%s</a>' % (cur, path, esc(title)))
                if cur and page.toc:
                    items.append('<ul>%s</ul>' % ''.join('<li><a href="#%s">%s</a></li>' % (i, esc(t))
                                                         for i, t, n, lv in page.toc if lv == 2))
                items.append('</li>')
            items.append('</ol>')
    return '\n'.join(items)


SECTION_NAV = {}


def frame(page):
    top = ''.join('<a href="%s"%s>%s</a>' % (u, ' class="active"' if active(page, u) else '', t)
                  for t, u in TOPNAV)
    pager = ''
    if page.prev or page.next:
        pager = '<nav class="pager">%s%s</nav>' % (
            '<a class="prev" href="/%s"><span>Previous</span>%s</a>' % (page.prev.path, esc(
                getattr(page.prev, 'heading', page.prev.title))) if page.prev else '<span></span>',
            '<a class="next" href="/%s"><span>Next</span>%s</a>' % (page.next.path, esc(
                getattr(page.next, 'heading', page.next.title))) if page.next else '')
    onpage = ''
    if page.toc and len(page.toc) > 1:
        onpage = '<nav class="onpage" aria-label="On this page"><p>On this page</p><ul>%s</ul></nav>' % ''.join(
            '<li class="lv%d"><a href="#%s">%s</a></li>' % (lv, i, esc(t)) for i, t, n, lv in page.toc)
    crumbs = ''
    if page.guide and page.guide in GUIDE_NAV and not page.path.endswith('index.html'):
        crumbs = '<nav class="crumbs"><a href="/documentation.html">Documentation</a> \u203a ' \
                 '<a href="/%s/index.html">%s</a>%s</nav>' % (
                     page.guide, esc(GUIDE_NAV[page.guide][0]),
                     ' \u00b7 <a class="pdf" href="/%s">PDF</a>' % page.pdf if page.pdf else '')
    nav = nav_html(page)
    drawer = '<nav class="drawer-top">%s<a href="%s">GitHub</a></nav>' % (
        ''.join('<a href="%s">%s</a>' % (u, t) for t, u in TOPNAV), REPO)
    side = '<aside class="sidebar" id="sidebar">%s%s</aside>' % (drawer, nav)
    title = 'Forth74' if page.path == 'index.html' else '%s \u00b7 Forth74' % page.title
    h = TEMPLATE % dict(title=esc(title), desc=html.escape(page.desc or SITE_DESC), top=top, side=side,
                        body=page.body, pager=pager, onpage=onpage, crumbs=crumbs,
                        cls=('home' if page.path == 'index.html' else 'page') + (' nonav' if not nav else '')
                        + (' app' if getattr(page, 'kind', '') == 'app' else ''),
                        canon=BASE + page.path, base=BASE, version=B.VERSION, date=B.DATE, repo=REPO,
                        year=B.DATE.split()[-1])
    return relink(h, page.path)


def active(page, u):
    if u == '/documentation.html':
        return page.section == 'docs'
    if u == '/forth/index.html':
        return page.section == 'forth'
    return '/' + page.path == u


def relink(h, path):
    """Root paths (/manual/...) made relative to the page at path."""
    def fix(m):
        return '%s="%s"' % (m.group(1), rel(path, m.group(2)))
    return re.sub(r'\b(href|src)="(/[^"/][^"]*|/)"', fix, h)


SITE_DESC = ('Forth74: a Forth-2012 system on a cartridge for the TI-74 BASICALC, with floating point, '
             'files, an assembler, libraries and applications, and its documentation.')

TEMPLATE = """<!DOCTYPE html>
<html lang="en-GB">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%(title)s</title>
<meta name="description" content="%(desc)s">
<link rel="canonical" href="%(canon)s">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Forth74">
<meta property="og:title" content="%(title)s">
<meta property="og:description" content="%(desc)s">
<meta property="og:url" content="%(canon)s">
<meta property="og:image" content="%(base)sassets/og.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/assets/site.css">
<script src="/assets/site.js" defer></script>
</head>
<body class="%(cls)s">
<a class="skip" href="#main">Skip to the text</a>
<header class="top">
<button class="menu" aria-label="Menu" aria-controls="sidebar" aria-expanded="false"><span></span></button>
<a class="brand" href="/index.html"><img src="/assets/favicon.svg" alt="" width="28" height="28">Forth74</a>
<nav class="topnav">%(top)s<a href="%(repo)s">GitHub</a></nav>
<div class="search"><input type="search" id="q" placeholder="Search" aria-label="Search the site" autocomplete="off"><div id="results" role="listbox"></div></div>
</header>
<div class="layout">
%(side)s
<main id="main">
%(crumbs)s
<article class="text">
%(body)s
</article>
%(pager)s
</main>
%(onpage)s
</div>
<footer class="foot">
<p class="foot-links"><a href="/project/releases.html">Release notes</a> &middot; <a href="/faq.html">Questions</a> &middot; <a href="/emulator/index.html">The emulator</a> &middot; <a href="/project/credits.html">Credits</a> &middot; <a href="/project/license.html">License</a> &middot; <a href="%(repo)s/issues">Report a problem</a></p>
<p>Forth74 %(version)s, %(date)s. Free software under the MIT License, on <a href="%(repo)s">GitHub</a>.
TI-74 and BASICALC are trademarks of Texas Instruments, which neither made nor endorses Forth74.</p>
</footer>
</body>
</html>
"""


# ------------------------------------------------------ the whole site --

def source_hash(paths):
    """A fingerprint of files and folders, from the repository's root."""
    h = hashlib.sha1()
    for p in paths:
        full = os.path.join(ROOT, p)
        files = [full] if os.path.isfile(full) else sorted(
            os.path.join(d, f) for d, _, fs in os.walk(full) for f in fs
            if '__pycache__' not in d and not f.endswith('.pyc'))
        for f in files:
            h.update(os.path.relpath(f, ROOT).encode())
            h.update(open(f, 'rb').read())
    return h.hexdigest()


INPUTS = ('docs/src', 'docs/site', 'docs/build_site.py', 'docs/build_docs.py', 'docs/tools',
          'build/forth74.bin',
          'docs/assets/site.css', 'docs/assets/site.js', 'docs/assets/favicon.svg', 'docs/assets/og.png',
          'docs/SATTRACK-line-by-line.md', 'README.md', 'emulator/README.md',
          'emulator/browser', 'emulator/font5x7.py', 'tests/files/100.TESTER', 'tests/files/100.CORE',
          'lib', 'apps', 'asm', 'examples')


def site_pages():
    """The site's own pages, from docs/site: their order in the menus is
    their order in site.json."""
    spec = json.load(open(os.path.join(SITE, 'site.json'), encoding='utf-8'))
    sessions = []
    for sect in spec['sections']:
        SECTION_NAV.setdefault(sect['name'], [])
        pages = []
        for item in sect['pages']:
            src = os.path.join(SITE, item['src'])
            md = fill(open(src, encoding='utf-8').read())
            m = re.match(r'# (.*)', md)
            title = item.get('title') or (m.group(1).split('{')[0].strip() if m else item['path'])
            p, ss = md_page(md, item['path'], title, sect['name'], desc=item.get('desc', ''),
                            source=item['src'])
            for sb in ss:
                sb.where = '%s: %s' % (item['src'], sb.where)
            sessions += ss
            if item.get('menu', True):
                SECTION_NAV[sect['name']].append((item.get('menu_title', title), '/' + item['path']))
            pages.append(p)
        if sect.get('pager'):
            for a, b in zip(pages, pages[1:]):
                a.next, b.prev = b, a
        for extra in sect.get('links', []):
            SECTION_NAV[sect['name']].append((extra['title'], extra['path']))
    return sessions


def fill(md):
    """The figures a page of the site takes from the build: {{VERSION}}, the
    release; {{CART}}, the cartridge's version, as its banner shows it;
    {{DATE}}; and {{CRC}}, the checksum in the image's last two bytes."""
    image = open(os.path.join(ROOT, 'build', 'forth74.bin'), 'rb').read()
    for k, v in (('VERSION', B.VERSION), ('CART', B.CART), ('DATE', B.DATE),
                 ('CRC', '%02X%02X' % (image[-2], image[-1]))):
        md = md.replace('{{%s}}' % k, v)
    return md


def documentation_page():
    """The guides, side by side."""
    cards = []
    for name, folder, menu in GUIDES:
        meta = B.DOCS[name]
        n = len(GUIDE_NAV[folder][1]) - 1
        cards.append('<div class="guide"><h2><a href="/%s/index.html">%s</a></h2><p>%s</p>'
                     '<p class="guide-links"><a href="/%s/index.html">Read it here</a> \u00b7 '
                     '<a href="/%s">PDF</a> \u00b7 %d chapters</p></div>'
                     % (folder, esc(meta['doctitle']), esc(meta['blurb']), folder, meta['out'], n))
    more = [('Program cards', '/cards/index.html', 'A card for each application: how to start it and its keys.',
             '/Forth74-Program-Cards.pdf'),
            ('Reference card', '/manual/glossary.html', 'All 372 words on six panels that fit in the '
             'TI-74\'s case; here, the glossary has them all.', '/Forth74-Reference-Card.pdf'),
            ('SATTRACK, line by line', '/libraries/sattrack-line-by-line.html',
             'The satellite tracker explained a line at a time.', None),
            ('The emulator', '/emulator/index.html', 'A TI-74 with Forth74 in your browser, on an emulated OS or on '
             'TI\'s own ROMs, with every library and application on its drive.', None),
            ('The desktop emulator', '/project/emulator.html', 'The same TI-74 in Python on your computer, with folders '
             'as drives and serial ports to other programs.', None),
            ('Release notes', '/project/releases.html', 'What each release brought.', None),
            ('How it was made', '/project/how-it-was-made.html', 'How Forth74 was written and tested: '
             'with Claude, two emulators, tests against independent references, and a TI-74.', None)]
    for t, u, d, pdf in more:
        cards.append('<div class="guide"><h2><a href="%s">%s</a></h2><p>%s</p><p class="guide-links">'
                     '<a href="%s">Read it here</a>%s</p></div>'
                     % (u, esc(t), esc(d), u, ' \u00b7 <a href="%s">PDF</a>' % pdf if pdf else ''))
    project = ''.join('<li><a href="%s">%s</a></li>' % (u, esc(t)) for t, u in SECTION_NAV.get('project', []))
    body = ('<h1>Documentation</h1>\n<p class="lede">Forth74 comes with ten guides, written for it and '
            'checked against it: every example in them was typed at an emulated TI-74 running the '
            'cartridge, and what the display showed is what they show. Each guide is here as web pages '
            'and as a PDF to print or keep, both made from the same text.</p>\n'
            '<div class="guides">%s</div>\n<h2>The project</h2>\n<p>The rest of the repository\'s '
            'README: how Forth74 is used, built, tested and verified, and where it came from.</p>\n'
            '<ul class="chapters">%s</ul>' % ('\n'.join(cards), project))
    p = Page('documentation.html', 'Documentation', body, 'docs', desc='The Forth74 guides, as web pages and PDFs.')
    PAGES.append(p)
    SEARCH.append({'t': 'Documentation', 'u': 'documentation.html', 's': 'Forth74'})


def emulator_page():
    """The emulator, in the site's frame: emulator/browser/page.html."""
    body = fill(open(os.path.join(EMU_SRC, 'page.html'), encoding='utf-8').read())
    p = Page('emulator/index.html', 'Emulator', '<link rel="stylesheet" href="emulator.css">\n' + body,
             'emulator', desc='A TI-74 with Forth74, in your browser: type Forth on it, load the libraries '
             'and applications from its drive, and keep your words between visits.')
    p.kind = 'app'
    PAGES.append(p)
    SEARCH.append({'t': 'Emulator', 'u': 'emulator/index.html', 's': 'Forth74',
                   'x': 'A TI-74 with Forth74 in your browser.'})


def emulator_bundle():
    """What drive 100 holds at the start: the libraries, applications,
    examples and assembly sources, the guides' own files, and the test
    tester and core tests."""
    files = {}
    for d in ('lib', 'apps', 'examples', 'asm'):
        for f in sorted(os.listdir(os.path.join(ROOT, d))):
            if os.path.isfile(os.path.join(ROOT, d, f)):
                files[f] = open(os.path.join(ROOT, d, f), encoding='latin1').read()
    for d, names in ((os.path.join(B.SRC, 'files'), None), (os.path.join(ROOT, 'tests', 'files'), ('100.TESTER', '100.CORE'))):
        for f in sorted(os.listdir(d)):
            if f.startswith('100.') and (names is None or f in names):
                files[f[4:]] = open(os.path.join(d, f), encoding='latin1').read()
    return {'/100': files}


def emulator_assets():
    """docs/emulator: the scripts, the character set, the cartridge and the files."""
    d = os.path.join(OUT, 'emulator')
    os.makedirs(d, exist_ok=True)
    for f in EMU_FILES:
        shutil.copy(os.path.join(EMU_SRC, f), os.path.join(d, f))
    glyphs = ',\n'.join('  %d: [%s]' % (c, ', '.join(str(r) for r in rows)) for c, rows in sorted(font5x7.GLYPHS.items()))
    with open(os.path.join(d, 'font.js'), 'w', encoding='utf-8') as f:
        f.write('// font.js - made by docs/build_site.py from emulator/font5x7.py: the 5 by 7\n'
                '// characters, laid out as the HD44780A00\'s, each seven rows of five dots.\n'
                'const GLYPHS = {\n%s,\n};\n\n'
                'export function rows(code, cgram) {\n'
                '  // seven 5-bit rows (bit 4 the leftmost dot); codes below 10h from the CGRAM given\n'
                '  if (code < 0x10) {\n'
                '    if (!cgram) return [0, 0, 0, 0, 0, 0, 0];\n'
                '    const b = (code & 7) * 8;\n'
                '    return [0, 1, 2, 3, 4, 5, 6].map((i) => cgram[b + i] & 0x1F);\n'
                '  }\n'
                '  return GLYPHS[code] || [0x15, 0x0A, 0x15, 0x0A, 0x15, 0x0A, 0x15];\n'
                '}\n' % glyphs)
    shutil.copy(os.path.join(ROOT, 'build', 'forth74.bin'), os.path.join(d, 'forth74.bin'))
    with open(os.path.join(d, 'files.json'), 'w', encoding='utf-8') as f:
        json.dump(emulator_bundle(), f, ensure_ascii=True, separators=(',', ':'), sort_keys=True)


def lcd_assets(screens):
    d = os.path.join(OUT, 'assets', 'lcd')
    if os.path.isdir(d):
        shutil.rmtree(d)
    os.makedirs(d)
    for key, svg in list(screens.items()) + list(LCD_TEXT.items()):
        with open(os.path.join(d, key + '.svg'), 'w', encoding='utf-8') as f:
            f.write(svg + '\n')


def build():
    del PAGES[:], SEARCH[:], WARN[:]
    GUIDE_NAV.clear()
    SECTION_NAV.clear()
    for name, folder, menu in GUIDES:
        print('guide', name)
        build_guide(name, folder, menu)
    other_pages()
    readme, intro = readme_pages()
    SECTION_NAV['project'] = [(p.title, '/' + p.path) for p in readme] + [
        ('The desktop emulator', '/project/emulator.html')]
    site_pages()
    emulator_page()
    documentation_page()
    for g in GUIDE_NAV.values():
        for p in g[1]:
            p.guide = p.guide or None
    screens = SCREENS.run()
    for f in FOLDERS:
        d = os.path.join(OUT, f)
        if os.path.isdir(d):
            shutil.rmtree(d)
    lcd_assets(screens)
    for p in PAGES:
        path = os.path.join(OUT, p.path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(frame(p))
    emulator_assets()
    with open(os.path.join(OUT, 'assets', 'search.json'), 'w', encoding='utf-8') as f:
        json.dump(search_index(), f, ensure_ascii=False, separators=(',', ':'))
    with open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n'
                % ''.join('<url><loc>%s%s</loc></url>\n' % (BASE, '' if p.path == 'index.html' else p.path)
                          for p in PAGES))
    open(os.path.join(OUT, '.nojekyll'), 'w').close()
    with open(os.path.join(OUT, '404.html'), 'w', encoding='utf-8') as f:
        f.write(not_found())
    with open(MANIFEST, 'w') as f:
        json.dump({'inputs': source_hash(INPUTS), 'pages': len(PAGES), 'version': B.VERSION}, f, indent=1)
        f.write('\n')
    print('site: %d pages, %d warnings' % (len(PAGES), len(WARN)))
    return 1 if WARN else 0


def not_found():
    """The page GitHub Pages shows for an address it does not have: served
    at that address, so its links are absolute, from the site's base."""
    p = Page('404.html', 'Not found', '<h1>Not found</h1>\n<p class="lede">There is no page at this '
             'address. It may have moved when the site was rebuilt.</p>\n<p>Try <a href="/index.html">the '
             'home page</a>, <a href="/documentation.html">the guides</a>, or the search box above.</p>',
             'home', desc='Not found')
    h = frame(p)
    base = BASE.split('github.io', 1)[1]
    def fix(m):
        u = m.group(2)
        if re.match(r'^[a-z]+:|^#|^/', u):
            return m.group(0)
        return '%s="%s%s"' % (m.group(1), base, os.path.normpath(u))
    return re.sub(r'\b(href|src)="([^"]*)"', fix, h)


def search_index():
    """What the search box looks through: every heading, and every word of
    the glossary with its first sentence."""
    out = list(SEARCH)
    for e in glossary.all_entries():
        first = re.split(r'(?<=[.;:])\s', re.sub(r'[`*]', '', e.desc), maxsplit=1)[0]
        out.append({'t': e.name, 'u': 'manual/glossary.html#' + e.label,
                    's': 'Glossary: ' + glossary.SETS[e.wset], 'x': first[:140], 'w': 1})
    return out


# ------------------------------------------------------------ checking --

def check_links():
    """Every link and picture inside the site goes to a page, file or
    heading that is there."""
    bad = 0
    files = []
    for d, _, fs in os.walk(OUT):
        rel_d = os.path.relpath(d, OUT)
        if rel_d.split(os.sep)[0] in ('src', 'build', 'tools', '__pycache__'):
            continue
        files += [os.path.join(d, f) for f in fs if f.endswith('.html')]
    ids = {}
    for f in files:
        ids[os.path.normpath(f)] = ids_in(open(f, encoding='utf-8').read())
    for f in files:
        h = open(f, encoding='utf-8').read()
        for m in re.finditer(r'\b(?:href|src)="([^"]*)"', h):
            u = m.group(1)
            if re.match(r'^[a-z]+:', u) or u.startswith('//'):
                continue
            path, _, frag = u.partition('#')
            base = BASE.split('github.io', 1)[1]
            if path.startswith(base):        # the 404 page's links, from the site's base
                path = os.path.relpath(os.path.join(OUT, path[len(base):]), os.path.dirname(f))
            target = os.path.normpath(os.path.join(os.path.dirname(f), path)) if path else os.path.normpath(f)
            if not os.path.exists(target):
                bad += 1
                print('%s: no such file: %s' % (os.path.relpath(f, OUT), u))
            elif frag and target.endswith('.html') and frag not in ids.get(target, set()):
                bad += 1
                print('%s: no such heading: %s' % (os.path.relpath(f, OUT), u))
    print('links: %d pages, %d broken' % (len(files), bad))
    return bad


def check_sessions():
    """The site's own examples, typed at the emulated TI-74 (without pandoc:
    only the code blocks are read)."""
    spec = json.load(open(os.path.join(SITE, 'site.json'), encoding='utf-8'))
    sessions = []
    for sect in spec['sections']:
        for item in sect['pages']:
            md = fill(open(os.path.join(SITE, item['src']), encoding='utf-8').read())
            sessions += convert_blocks(md, item['src'][:-3])[1]
    return B.verify(sessions, 'site') if sessions else 0


def check_fresh():
    try:
        m = json.load(open(MANIFEST))
    except (OSError, ValueError):
        print('site: no manifest; run docs/build_site.py')
        return 1
    if m.get('inputs') != source_hash(INPUTS):
        print('site: the pages are older than their sources; run docs/build_site.py')
        return 1
    print('site: up to date')
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--check', action='store_true', help='check the site; make nothing')
    ap.add_argument('--no-sessions', action='store_true', help='with --check: leave out the examples')
    a = ap.parse_args()
    if a.check:
        bad = check_fresh() + check_links()
        if not a.no_sessions:
            bad += check_sessions()
        print('website: %d problems' % bad)
        raise SystemExit(1 if bad else 0)
    raise SystemExit(build())


if __name__ == '__main__':
    main()
