#!/usr/bin/env python3
"""
tms7asm.py - a two-pass (plus relaxation) cross assembler for the TI TMS7000
family, written for the Forth74 cartridge.  Opcode encodings follow MAME's
tms7000 core (src/devices/cpu/tms7000), cross-checked by tms7dis.py.

Syntax (TI / Macroassembler-AS flavoured):

    label:  mnemonic  operands      ; comment
    NAME    equ       expr          (also  NAME = expr)
    NAME    regdef    n             register alias: NAME -> rn in operands
    NAME    macro     p1,p2 ... endm    textual macro, \\? = unique counter
            org / db / dw / ds n[,fill] / include "file" / assert expr[,"msg"]
            header "NAME",label[,flags]   Forth dictionary header (see below)
            end

Operands:  a  b  rN  ALIAS  %expr (immediate)  @expr  @expr(b)  *rN
           pN (peripheral)  st  %expr(b) (movd indexed)  plain expr (jumps)
Numbers:   123  0FFh  0x1F  0b101  'c'   $ = current address
Functions: hi(x) lo(x)

Pseudo-instructions:
    incd rN      ->  inc rN ; adc %0,r(N-1)       (the TMS7000 has no INCD)
    jmp / jXX    automatically relaxed to BR / inverted-jump+BR when the
                 target is out of the +-128 byte range.

header "NAME",label[,flags] lays down a Forth74 dictionary header:
    dw  <address of the previous header's link field, 0 for the first>
    db  flags | len(NAME)
    db  "NAME"
label:                       (the code field address)
The symbol __last_header holds the address of the last header's link field.
"""
import json
import os
import re
import sys

ALU = {'mov': 2, 'and': 3, 'or': 4, 'xor': 5, 'btjo': 6, 'btjz': 7,
       'add': 8, 'adc': 9, 'sub': 0xA, 'sbb': 0xB, 'mpy': 0xC, 'cmp': 0xD,
       'dac': 0xE, 'dsb': 0xF}
PERI = {'movp': 2, 'andp': 3, 'orp': 4, 'xorp': 5, 'btjop': 6, 'btjzp': 7}
EXT = {'lda': 0xA, 'sta': 0xB, 'br': 0xC, 'cmpa': 0xD, 'call': 0xE}
SINGLE = {'dec': 2, 'inc': 3, 'inv': 4, 'clr': 5, 'xchb': 6, 'swap': 7,
          'push': 8, 'pop': 9, 'djnz': 0xA, 'decd': 0xB, 'rr': 0xC,
          'rrc': 0xD, 'rl': 0xE, 'rlc': 0xF}
JUMPS = {'jmp': 0xE0, 'jn': 0xE1, 'jlt': 0xE1, 'jz': 0xE2, 'jeq': 0xE2,
         'jc': 0xE3, 'jhs': 0xE3, 'jp': 0xE4, 'jgt': 0xE4, 'jpz': 0xE5,
         'jge': 0xE5, 'jnz': 0xE6, 'jne': 0xE6, 'jnc': 0xE7, 'jl': 0xE7}
INVERSE = {0xE1: 0xE5, 0xE5: 0xE1, 0xE2: 0xE6, 0xE6: 0xE2, 0xE3: 0xE7,
           0xE7: 0xE3}          # E4 (jp) has no single inverse
NOARG = {'nop': 0x00, 'idle': 0x01, 'eint': 0x05, 'dint': 0x06,
         'setc': 0x07, 'stsp': 0x09, 'rets': 0x0A, 'reti': 0x0B,
         'ldsp': 0x0D, 'clrc': 0xB0, 'tsta': 0xB0, 'tstb': 0xC1}
DIRECTIVES = {'org', 'db', 'dw', 'ds', 'equ', '=', 'regdef', 'macro',
              'endm', 'include', 'assert', 'header', 'end', 'byte', 'word',
              'romhash', 'cstr'}
HASH_BUCKETS = 64


def name_hash(name):
    """Bucket of a (upper-case) word name; the cartridge computes the same
    with 8-bit arithmetic: (2*first + last + length) AND 63."""
    n = name.upper()
    return (2 * ord(n[0]) + ord(n[-1]) + len(n)) & (HASH_BUCKETS - 1)


class AsmError(Exception):
    pass


def unquote(item):
    """ "text" with "" standing for one quote character """
    item = item.strip()
    if len(item) >= 2 and item[0] == '"' and item[-1] == '"':
        return item[1:-1].replace('""', '"')
    raise AsmError('expected a quoted string: %s' % item)


def split_operands(s):
    """Split on commas that are not inside quotes or parentheses."""
    out, cur, depth, q = [], '', 0, None
    for ch in s:
        if q:
            cur += ch
            if ch == q:
                q = None
            continue
        if ch in '"\'':
            # a quote starts a string/char only at the start of an item or
            # after an operator; 'c' char literals are short anyway
            q = ch
            cur += ch
        elif ch == '(':
            depth += 1
            cur += ch
        elif ch == ')':
            depth -= 1
            cur += ch
        elif ch == ',' and depth == 0:
            out.append(cur.strip())
            cur = ''
        else:
            cur += ch
    if cur.strip() or out:
        out.append(cur.strip())
    return out


def strip_comment(line):
    q = None
    for i, ch in enumerate(line):
        if q:
            if ch == q:
                q = None
        elif ch in '"\'':
            # treat 'x' as char literal only if it closes within 3 chars
            if ch == "'" and not (i + 2 < len(line) and line[i + 2] == "'"):
                continue
            q = ch
        elif ch == ';':
            return line[:i]
    return line


TOKEN = re.compile(r"""
    (?P<ws>\s+) |
    (?P<num>0[xX][0-9A-Fa-f]+ | 0[bB][01]+ | [0-9][0-9A-Fa-f]*[hH] | [0-9]+) |
    (?P<chr>'.') |
    (?P<id>[A-Za-z_.?][A-Za-z0-9_.?]*) |
    (?P<pc>\$) |
    (?P<op><<|>>|<=|>=|==|!=|[-+*/&|^~()<>]|%)
""", re.X)


class Statement:
    __slots__ = ('file', 'line', 'label', 'op', 'args', 'text', 'addr',
                 'size', 'long', 'bytes')

    def __init__(self, file, line, label, op, args, text):
        self.file, self.line, self.label, self.op = file, line, label, op
        self.args, self.text = args, text
        self.addr = 0
        self.size = 0
        self.long = 0
        self.bytes = b''


class Assembler:
    def __init__(self, defines=None):
        self.headers = []
        self.equ = {}            # name -> expression text (lazy)
        self.equ_loc = {}
        self.values = {}         # resolved symbol values (labels + equs)
        self.labels = {}
        self.regalias = {}
        self.macros = {}
        self.stmts = []
        self.uniq = 0
        self.errors = []
        for k, v in (defines or {}).items():
            self.equ[k] = str(v)

    # ------------------------------------------------------------ reading --
    def read(self, path, depth=0):
        if depth > 8:
            raise AsmError('include nesting too deep')
        base = os.path.dirname(path)
        with open(path) as f:
            lines = f.read().split('\n')
        i = 0
        while i < len(lines):
            raw = lines[i]
            lineno = i + 1
            i += 1
            text = strip_comment(raw).rstrip()
            if not text.strip():
                continue
            label, op, args = self.parse_line(text, path, lineno)
            if op == 'macro':
                params = [p.strip() for p in split_operands(args)] if args else []
                body = []
                while i < len(lines):
                    t = strip_comment(lines[i]).rstrip()
                    i += 1
                    if t.strip().lower() == 'endm':
                        break
                    body.append(t)
                else:
                    raise AsmError('%s:%d: macro without endm' % (path, lineno))
                self.macros[label.lower()] = (params, body)
                continue
            if op == 'include':
                fn = args.strip().strip('"')
                self.read(os.path.join(base, fn), depth + 1)
                continue
            if op and op in self.macros and op not in ALU:
                self.expand(op, args, label, path, lineno, depth)
                continue
            self.stmts.append(Statement(path, lineno, label, op, args, raw))

    def expand(self, name, args, label, path, lineno, depth):
        params, body = self.macros[name]
        vals = split_operands(args) if args else []
        if len(vals) > len(params):
            raise AsmError('%s:%d: too many macro arguments' % (path, lineno))
        vals += [''] * (len(params) - len(vals))
        self.uniq += 1
        if label:
            self.stmts.append(Statement(path, lineno, label, None, '', ''))
        for t in body:
            for p, v in zip(params, vals):
                t = re.sub(r'\b%s\b' % re.escape(p), v, t)
            t = t.replace('\\?', '_%d' % self.uniq)
            if not t.strip():
                continue
            lb, op, a = self.parse_line(t, path, lineno)
            if op and op in self.macros:
                if depth > 8:
                    raise AsmError('macro nesting too deep')
                self.expand(op, a, lb, path, lineno, depth + 1)
            else:
                self.stmts.append(Statement(path, lineno, lb, op, a, t))

    def parse_line(self, text, path, lineno):
        label = None
        m = re.match(r'^([A-Za-z_.?][A-Za-z0-9_.?]*):(.*)$', text)
        if m:
            label, text = m.group(1), m.group(2)
        else:
            # NAME equ / regdef / macro / =  in column 0 or indented
            m = re.match(r'^\s*([A-Za-z_.?][A-Za-z0-9_.?]*)\s+(equ|regdef|macro|=)\b(.*)$', text, re.I)
            if m:
                return m.group(1), m.group(2).lower(), m.group(3).strip()
            m = re.match(r'^([A-Za-z_.?][A-Za-z0-9_.?]*)\s*=(.*)$', text)
            if m:
                return m.group(1), '=', m.group(2).strip()
        text = text.strip()
        if not text:
            return label, None, ''
        parts = text.split(None, 1)
        op = parts[0].lower()
        args = parts[1].strip() if len(parts) > 1 else ''
        return label, op, args

    # -------------------------------------------------------- expressions --
    def value(self, name, stack=()):
        if name in self.values:
            return self.values[name]
        if name in self.equ:
            if name in stack:
                raise AsmError('circular equ %s' % name)
            v = self.eval(self.equ[name], stack + (name,))
            self.values[name] = v
            return v
        raise AsmError('undefined symbol %s' % name)

    def eval(self, expr, stack=(), pc=None, allow_undef=False):
        out = []
        pos = 0
        expr = expr.strip()
        while pos < len(expr):
            m = TOKEN.match(expr, pos)
            if not m:
                raise AsmError('bad expression: %r' % expr)
            pos = m.end()
            k = m.lastgroup
            t = m.group(k)
            if k == 'ws':
                continue
            if k == 'num':
                tl = t.lower()
                if tl.endswith('h'):
                    out.append(str(int(t[:-1], 16)))
                elif tl.startswith('0x'):
                    out.append(str(int(t[2:], 16)))
                elif tl.startswith('0b'):
                    out.append(str(int(t[2:], 2)))
                else:
                    out.append(str(int(t, 10)))
            elif k == 'chr':
                out.append(str(ord(t[1])))
            elif k == 'pc':
                if pc is None:
                    raise AsmError('$ not allowed here')
                out.append(str(pc))
            elif k == 'id':
                tl = t.lower()
                if tl in ('hi', 'lo') and expr[pos:].lstrip().startswith('('):
                    out.append(tl)
                else:
                    try:
                        out.append(str(self.value(t, stack)))
                    except AsmError:
                        if allow_undef:
                            out.append('0')
                        else:
                            raise
            elif k == 'op':
                out.append('//' if t == '/' else t)
        src = ' '.join(out)
        try:
            v = eval(src, {'__builtins__': {}},
                     {'hi': lambda x: (x >> 8) & 0xFF, 'lo': lambda x: x & 0xFF})
        except Exception as ex:
            raise AsmError('cannot evaluate %r (%s)' % (expr, ex))
        return int(v)

    # ----------------------------------------------------------- operands --
    def operand(self, s):
        s = s.strip()
        sl = s.lower()
        if sl == 'a':
            return ('reg', 0)
        if sl == 'b':
            return ('reg', 1)
        if sl == 'st':
            return ('st', None)
        m = re.match(r'^r(\d+)$', sl)
        if m:
            return ('reg', int(m.group(1)))
        if s in self.regalias:
            return ('reg', self.regalias[s])
        m = re.match(r'^p(\d+)$', sl)
        if m:
            return ('per', int(m.group(1)))
        if s.startswith('*'):
            r = self.operand(s[1:])
            if r[0] != 'reg':
                raise AsmError('bad indirect operand %s' % s)
            return ('ind', r[1])
        if s.startswith('%'):
            body = s[1:].strip()
            m = re.match(r'^(.*)\(\s*[bB]\s*\)$', body)
            if m:
                return ('immidx', m.group(1))
            return ('imm', body)
        if s.startswith('@'):
            body = s[1:].strip()
            m = re.match(r'^(.*)\(\s*[bB]\s*\)$', body)
            if m:
                return ('idx', m.group(1))
            return ('dir', body)
        return ('expr', s)

    # ------------------------------------------------------- size/encode --
    def stmt_size(self, st):
        """Size in bytes; may use st.long for relaxable jumps."""
        op = st.op
        if op is None or op in ('equ', '=', 'regdef', 'end', 'assert'):
            return 0
        if op == 'org':
            return 0
        if op in ('db', 'byte'):
            n = 0
            for item in split_operands(st.args):
                if item.startswith('"'):
                    n += len(unquote(item))
                else:
                    n += 1
            return n
        if op in ('dw', 'word'):
            return 2 * len(split_operands(st.args))
        if op == 'cstr':
            return 1 + len(unquote(st.args))
        if op == 'ds':
            a = split_operands(st.args)
            return self.eval(a[0], pc=st.addr)
        if op == 'header':
            a = split_operands(st.args)
            return 3 + len(unquote(a[0]))
        if op == 'romhash':
            return 2 * (HASH_BUCKETS + 1) + 2 * len(self.headers)
        return len(self.encode(st, sizing=True))

    def rel(self, st, target, pc_after, sizing):
        if sizing:
            return 0
        t = self.eval(target, pc=st.addr)
        d = t - pc_after
        if not -128 <= d <= 127:
            raise AsmError('jump out of range (%d) to %s' % (d, target))
        return d & 0xFF

    def b8(self, expr, st, sizing):
        if sizing:
            return 0
        v = self.eval(expr, pc=st.addr)
        if not -128 <= v <= 255:
            raise AsmError('8-bit value out of range: %s = %d' % (expr, v))
        return v & 0xFF

    def w16(self, expr, st, sizing):
        if sizing:
            return [0, 0]
        v = self.eval(expr, pc=st.addr)
        if not -32768 <= v <= 65535:
            raise AsmError('16-bit value out of range: %s = %d' % (expr, v))
        v &= 0xFFFF
        return [v >> 8, v & 0xFF]

    def encode(self, st, sizing=False):
        op, args = st.op, st.args
        ops = [self.operand(x) for x in split_operands(args)] if args else []
        kinds = tuple(o[0] for o in ops)
        A = ('reg', 0)
        B = ('reg', 1)

        def isA(o): return o == A
        def isB(o): return o == B

        if op in NOARG:
            if ops:
                raise AsmError('%s takes no operands' % op)
            return bytes([NOARG[op]])

        if op == 'trap':
            n = self.eval(args) if not sizing else 0
            if not 0 <= n <= 23:
                raise AsmError('trap number 0..23')
            return bytes([0xFF - n])

        if op == 'incd':
            if kinds != ('reg',) or ops[0][1] < 3:
                raise AsmError('incd needs a register pair rN (N>=3)')
            n = ops[0][1]
            return bytes([0xD3, n, 0x79, 0x00, n - 1])

        if op in JUMPS:
            code = JUMPS[op]
            if len(ops) != 1:
                raise AsmError('%s needs one target' % op)
            tgt = split_operands(args)[0]
            if not st.long:
                if sizing:
                    return bytes(2)
                return bytes([code, self.rel(st, tgt, st.addr + 2, sizing)])
            w = self.w16(tgt, st, sizing)
            if code == 0xE0:
                return bytes([0x8C] + w)
            if code == 0xE4:                  # jp: skip the BR on Z or N
                return bytes([0xE2, 0x05, 0xE1, 0x03, 0x8C] + w)
            return bytes([INVERSE[code], 0x03, 0x8C] + w)

        if op in ALU:
            x = ALU[op]
            btj = op in ('btjo', 'btjz')
            n_ops = 3 if btj else 2
            if len(ops) != n_ops:
                raise AsmError('%s needs %d operands' % (op, n_ops))
            s, d = ops[0], ops[1]
            tail = []
            if btj:
                tail_target = split_operands(args)[2]
            if op == 'mov':
                if isA(s) and isB(d):
                    return bytes([0xC0])
                if isB(s) and isA(d):
                    return bytes([0x62])
                if s[0] == 'reg' and d[0] == 'reg':
                    if isA(s):
                        return bytes([0xD0, d[1]])
                    if isB(s):
                        return bytes([0xD1, d[1]])
                    if isA(d):
                        return bytes([0x12, s[1]])
                    if isB(d):
                        return bytes([0x32, s[1]])
                    return bytes([0x42, s[1], d[1]])
                if s[0] == 'imm':
                    v = self.b8(s[1], st, sizing)
                    if isA(d):
                        return bytes([0x22, v])
                    if isB(d):
                        return bytes([0x52, v])
                    if d[0] == 'reg':
                        return bytes([0x72, v, d[1]])
                raise AsmError('bad mov operands')
            # generic ALU
            if isB(s) and isA(d):
                enc = [0x60 | x]
            elif s[0] == 'reg' and isA(d):
                enc = [0x10 | x, s[1]]
            elif s[0] == 'imm' and isA(d):
                enc = [0x20 | x, self.b8(s[1], st, sizing)]
            elif s[0] == 'reg' and isB(d):
                enc = [0x30 | x, s[1]]
            elif s[0] == 'imm' and isB(d):
                enc = [0x50 | x, self.b8(s[1], st, sizing)]
            elif s[0] == 'reg' and d[0] == 'reg':
                enc = [0x40 | x, s[1], d[1]]
            elif s[0] == 'imm' and d[0] == 'reg':
                enc = [0x70 | x, self.b8(s[1], st, sizing), d[1]]
            else:
                raise AsmError('bad %s operands' % op)
            if btj:
                enc.append(self.rel(st, tail_target, st.addr + len(enc) + 1, sizing))
            return bytes(enc)

        if op in PERI:
            x = PERI[op]
            btj = op in ('btjop', 'btjzp')
            n_ops = 3 if btj else 2
            if len(ops) != n_ops:
                raise AsmError('%s needs %d operands' % (op, n_ops))
            s, d = ops[0], ops[1]
            if op == 'movp' and s[0] == 'per':
                if isA(d):
                    return bytes([0x80, s[1]])
                if isB(d):
                    return bytes([0x91, s[1]])
                raise AsmError('movp Pn,A|B')
            if d[0] != 'per':
                raise AsmError('%s destination must be Pn' % op)
            if isA(s):
                enc = [0x80 | x, d[1]]
            elif isB(s):
                enc = [0x90 | x, d[1]]
            elif s[0] == 'imm':
                enc = [0xA0 | x, self.b8(s[1], st, sizing), d[1]]
            else:
                raise AsmError('bad %s operands' % op)
            if btj:
                enc.append(self.rel(st, split_operands(args)[2], st.addr + len(enc) + 1, sizing))
            return bytes(enc)

        if op in EXT:
            x = EXT[op]
            if len(ops) != 1:
                raise AsmError('%s needs one operand' % op)
            o = ops[0]
            if o[0] == 'dir':
                return bytes([0x80 | x] + self.w16(o[1], st, sizing))
            if o[0] == 'ind':
                return bytes([0x90 | x, o[1]])
            if o[0] == 'idx':
                return bytes([0xA0 | x] + self.w16(o[1], st, sizing))
            raise AsmError('%s needs @addr, @addr(b) or *rN' % op)

        if op == 'movd':
            if len(ops) != 2 or ops[1][0] != 'reg':
                raise AsmError('movd src,rN')
            s, d = ops
            if s[0] == 'imm':
                return bytes([0x88] + self.w16(s[1], st, sizing) + [d[1]])
            if s[0] == 'reg':
                return bytes([0x98, s[1], d[1]])
            if s[0] == 'immidx':
                return bytes([0xA8] + self.w16(s[1], st, sizing) + [d[1]])
            raise AsmError('bad movd operands')

        if op in SINGLE:
            y = SINGLE[op]
            if op in ('push', 'pop') and kinds == ('st',):
                return bytes([0x0E if op == 'push' else 0x08])
            if op == 'djnz':
                if len(ops) != 2:
                    raise AsmError('djnz reg,target')
                o = ops[0]
                tgt = split_operands(args)[1]
                if isA(o):
                    enc = [0xBA]
                elif isB(o):
                    enc = [0xCA]
                elif o[0] == 'reg':
                    enc = [0xDA, o[1]]
                else:
                    raise AsmError('bad djnz')
                enc.append(self.rel(st, tgt, st.addr + len(enc) + 1, sizing))
                return bytes(enc)
            if len(ops) != 1:
                raise AsmError('%s needs one operand' % op)
            o = ops[0]
            if isA(o):
                return bytes([0xB0 | y])
            if isB(o):
                return bytes([0xC0 | y])
            if o[0] == 'reg':
                return bytes([0xD0 | y, o[1]])
            raise AsmError('bad %s operand' % op)

        raise AsmError('unknown mnemonic %s' % op)

    # ------------------------------------------------------------- passes --
    def layout(self):
        """Assign addresses; returns list of (stmt) with addr/size set."""
        pc = 0
        self.values = {}
        self.labels = {}
        headers = self.headers = []
        # pre-pass to register regdefs (they are not addresses)
        for st in self.stmts:
            if st.op == 'regdef':
                self.regalias[st.label] = self.eval(st.args)
        for st in self.stmts:
            if st.op in ('equ', '='):
                self.equ[st.label] = st.args
        for st in self.stmts:
            st.addr = pc
            if st.op in ('equ', '=') and '$' in st.args:
                self.equ[st.label] = str(self.eval(st.args, pc=pc))
                self.values.pop(st.label, None)
                continue
            if st.op == 'org':
                pc = self.eval(st.args, pc=pc, allow_undef=False)
                st.addr = pc
                continue
            if st.label and st.op not in ('equ', '=', 'regdef', 'macro'):
                if st.label in self.labels and self.labels[st.label] != pc:
                    raise AsmError('%s:%d: label %s redefined' % (st.file, st.line, st.label))
                self.labels[st.label] = pc
                self.values[st.label] = pc
            if st.op == 'header':
                headers.append(st)
                a = split_operands(st.args)
                lbl = a[1].strip()
                name = unquote(a[0])
                self.labels[lbl] = pc + 3 + len(name)
                self.values[lbl] = pc + 3 + len(name)
            try:
                st.size = self.stmt_size(st)
            except AsmError as e:
                raise AsmError('%s:%d: %s\n    %s' % (st.file, st.line, e, st.text.strip()))
            pc += st.size
        self.headers = headers
        if headers:
            self.values['__last_header'] = headers[-1].addr
            self.labels['__last_header'] = headers[-1].addr

    def assemble(self):
        relax = [st for st in self.stmts if st.op in JUMPS]
        for _ in range(50):
            self.layout()
            changed = False
            for st in relax:
                if st.long:
                    continue
                try:
                    t = self.eval(split_operands(st.args)[0], pc=st.addr)
                except AsmError:
                    continue
                d = t - (st.addr + 2)
                if not -128 <= d <= 127:
                    st.long = 1
                    changed = True
            if not changed:
                break
        # emit
        self.layout()
        prev_link = 0
        hdr_addr = {}
        for st in self.headers:
            hdr_addr[id(st)] = prev_link
            prev_link = st.addr
        for st in self.stmts:
            try:
                st.bytes = self.emit(st, hdr_addr)
            except AsmError as e:
                self.errors.append('%s:%d: %s\n    %s' % (st.file, st.line, e, st.text.strip()))
                st.bytes = bytes(st.size)
            if len(st.bytes) != st.size:
                self.errors.append('%s:%d: size mismatch %d/%d' % (st.file, st.line, len(st.bytes), st.size))
        for st in self.stmts:
            if st.op == 'assert':
                a = split_operands(st.args)
                try:
                    ok = self.eval(a[0], pc=st.addr)
                except AsmError as e:
                    self.errors.append('%s:%d: %s' % (st.file, st.line, e))
                    continue
                if not ok:
                    msg = a[1].strip('"') if len(a) > 1 else a[0]
                    self.errors.append('%s:%d: assertion failed: %s' % (st.file, st.line, msg))
        if self.errors:
            raise AsmError('\n'.join(self.errors))

    def emit(self, st, hdr_addr):
        op = st.op
        if op is None or op in ('equ', '=', 'regdef', 'end', 'org', 'assert'):
            return b''
        if op in ('db', 'byte'):
            out = []
            for item in split_operands(st.args):
                if item.startswith('"'):
                    out += [ord(c) for c in unquote(item)]
                else:
                    out.append(self.b8(item, st, False))
            return bytes(out)
        if op in ('dw', 'word'):
            out = []
            for item in split_operands(st.args):
                out += self.w16(item, st, False)
            return bytes(out)
        if op == 'cstr':
            t = unquote(st.args)
            if len(t) > 255:
                raise AsmError('string too long')
            return bytes([len(t)]) + t.encode('latin1')
        if op == 'ds':
            a = split_operands(st.args)
            n = self.eval(a[0], pc=st.addr)
            fill = self.eval(a[1], pc=st.addr) & 0xFF if len(a) > 1 else 0xFF
            return bytes([fill]) * n
        if op == 'romhash':
            # dw start address of each bucket's list (65 entries: the last
            # is the end), then the link-field addresses, bucket by bucket
            hdrs = [h for h in self.headers if h.addr < st.addr]
            buckets = [[] for _ in range(HASH_BUCKETS)]
            for h in hdrs:
                buckets[name_hash(unquote(split_operands(h.args)[0]))].append(h.addr)
            base = st.addr + 2 * (HASH_BUCKETS + 1)
            starts, lst = [], []
            for b in buckets:
                starts.append(base + 2 * len(lst))
                lst += b
            starts.append(base + 2 * len(lst))
            out = []
            for v in starts + lst:
                out += [v >> 8, v & 0xFF]
            return bytes(out)
        if op == 'header':
            a = split_operands(st.args)
            name = unquote(a[0])
            flags = self.eval(a[2]) if len(a) > 2 else 0
            if not 1 <= len(name) <= 31:
                raise AsmError('bad name length')
            link = hdr_addr[id(st)]
            return bytes([link >> 8, link & 0xFF, flags | len(name)]) + name.encode('ascii')
        return self.encode(st, sizing=False)

    # ------------------------------------------------------------- output --
    def image(self, start, end, fill=0xFF):
        img = bytearray([fill]) * (end - start)
        for st in self.stmts:
            if st.bytes:
                for i, b in enumerate(st.bytes):
                    a = st.addr + i
                    if not start <= a < end:
                        raise AsmError('%s:%d: byte at %04X outside image' % (st.file, st.line, a))
                    img[a - start] = b
        return img

    def listing(self):
        out = []
        for st in self.stmts:
            hexb = st.bytes.hex(' ').upper()
            if st.op == 'header':
                hexb = st.bytes[:3].hex(' ').upper() + ' "' + st.bytes[3:].decode('latin1') + '"'
            first = hexb[:24]
            out.append('%04X  %-24s  %s' % (st.addr, first, st.text.rstrip()))
            rest = hexb[24:]
            while rest and st.op not in ('header',):
                out.append('      %-24s' % rest[:24].strip())
                rest = rest[24:]
        out.append('')
        out.append('Symbols:')
        for k in sorted(self.labels, key=lambda k: self.labels[k]):
            out.append('  %04X  %s' % (self.labels[k], k))
        return '\n'.join(out)

    def symbols(self):
        syms = dict(self.labels)
        for k in self.equ:
            try:
                syms.setdefault(k, self.value(k))
            except AsmError:
                pass
        return syms

    def srcmap(self):
        return {st.addr: '%s:%d' % (os.path.basename(st.file), st.line)
                for st in self.stmts if st.bytes}


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(description='TMS7000 assembler')
    ap.add_argument('source')
    ap.add_argument('-o', '--output', help='binary output')
    ap.add_argument('--bload', help='the bytes as hex text for BLOAD, 32 to a line')
    ap.add_argument('--start', default='4000', help='image start (hex)')
    ap.add_argument('--end', default='C000', help='image end, exclusive (hex)')
    ap.add_argument('-l', '--listing')
    ap.add_argument('-s', '--symbols', help='JSON symbol file')
    ap.add_argument('-D', action='append', default=[], help='NAME=value')
    a = ap.parse_args(argv)
    defs = dict(d.split('=', 1) for d in a.D)
    asm = Assembler(defs)
    try:
        asm.read(a.source)
        asm.assemble()
    except AsmError as e:
        print('error:', e, file=sys.stderr)
        return 1
    start, end = int(a.start, 16), int(a.end, 16)
    if a.output:
        img = asm.image(start, end)
        # trim trailing fill for a compact output; mkcart pads later
        used = max((st.addr + len(st.bytes) for st in asm.stmts if st.bytes), default=start)
        with open(a.output, 'wb') as f:
            f.write(img[:used - start])
        print('%s: %d bytes (%04X-%04X)' % (a.output, used - start, start, used - 1))
    if a.bload:
        img = asm.image(start, end)
        used = max((st.addr + len(st.bytes) for st in asm.stmts if st.bytes), default=start)
        data = img[:used - start]
        with open(a.bload, 'w') as f:
            for k in range(0, len(data), 32):
                f.write(data[k:k + 32].hex().upper() + '\n')
        print('%s: %d bytes for BLOAD (%04X-%04X)' % (a.bload, used - start, start, used - 1))
    if a.listing:
        with open(a.listing, 'w') as f:
            f.write(asm.listing())
    if a.symbols:
        with open(a.symbols, 'w') as f:
            json.dump({'symbols': asm.symbols(), 'srcmap': {('%04X' % k): v for k, v in asm.srcmap().items()}},
                      f, indent=0, sort_keys=True)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
