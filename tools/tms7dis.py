#!/usr/bin/env python3
"""
tms7dis.py - TMS7000 disassembler, a direct transcription of MAME's
7000dasm.cpp operand/opcode tables.  Used to cross-check tms7asm.py and for
trace output in tms7emu.py.

Derived from MAME: license BSD-3-Clause, copyright-holder Tim Lindner.
See THIRD_PARTY_NOTICES.md.

    python3 tms7dis.py image.bin BASE START [COUNT]     (hex numbers)
"""
import sys

# operand formats: (strings, decoders) as in MAME's of[] table
NONE, UI8, UI16, PCREL, PCABS, TRAP, DONE = range(7)
OF = {
    0: ([" B,A"], [NONE]),
    1: ([" R%u", ",A"], [UI8, NONE]),
    2: ([" R%u", ",B"], [UI8, NONE]),
    3: ([" R%u", ",R%u"], [UI8, UI8]),
    4: ([" %%>%X", ",A"], [UI8, NONE]),
    5: ([" %%>%X", ",B"], [UI8, NONE]),
    6: ([" %%>%X", ",R%u"], [UI8, UI8]),
    7: ([" A", ",P%u"], [NONE, UI8]),
    8: ([" B", ",P%u"], [NONE, UI8]),
    9: ([" %%>%02X", ",P%u"], [UI8, UI8]),
    10: ([" @>%04X"], [UI16]),
    11: ([" R%u"], [UI8]),
    12: ([" @>%04X(B)"], [UI16]),
    13: ([" B,A,%s"], [PCREL]),
    14: ([" R%u,A", ",%s"], [UI8, PCREL]),
    15: ([" R%u,B", ",%s"], [UI8, PCREL]),
    16: ([" R%u", ",R%u", ",%s"], [UI8, UI8, PCREL]),
    17: ([" %%>%X", ",A,%s"], [UI8, PCREL]),
    18: ([" %%>%X", ",B,%s"], [UI8, PCREL]),
    19: ([" %%>%X", ",R%u", ",%s"], [UI8, UI8, PCREL]),
    20: ([" A,P%u", ",%s"], [UI8, PCREL]),
    21: ([" B,P%u", ",%s"], [UI8, PCREL]),
    22: ([" %%>%02X", ",P%u", ",%s"], [UI8, UI8, PCREL]),
    23: ([], []),
    24: ([" R%u"], [UI8]),
    25: ([" A,%s"], [PCREL]),
    26: ([" B,%s"], [PCREL]),
    27: ([" R%u", ",%s"], [UI8, PCREL]),
    28: ([" %s"], [PCREL]),
    29: ([" A,B"], [NONE]),
    30: ([" B,A"], [NONE]),
    31: ([" A,R%u"], [UI8]),
    32: ([" B,R%u"], [UI8]),
    33: ([" R%u,A"], [UI8]),
    34: ([" R%u,B"], [UI8]),
    35: ([" R%u", ",R%u"], [UI8, UI8]),
    36: ([" %%>%X,A"], [UI8]),
    37: ([" %%>%X,B"], [UI8]),
    38: ([" %%>%X", ",R%u"], [UI8, UI8]),
    39: ([" %%>%04X", ",R%u"], [UI16, UI8]),
    40: ([" %%>%04X(B)", ",R%u"], [UI16, UI8]),
    41: ([" P%u,A"], [UI8]),
    42: ([" P%u,B"], [UI8]),
    43: ([" %s"], [PCABS]),
    44: ([], [TRAP]),
    45: ([" *R%u"], [UI8]),
}

OPCS = [
    (0x69, "ADC", 0), (0x19, "ADC", 1), (0x39, "ADC", 2), (0x49, "ADC", 3), (0x29, "ADC", 4), (0x59, "ADC", 5), (0x79, "ADC", 6),
    (0x68, "ADD", 0), (0x18, "ADD", 1), (0x38, "ADD", 2), (0x48, "ADD", 3), (0x28, "ADD", 4), (0x58, "ADD", 5), (0x78, "ADD", 6),
    (0x63, "AND", 0), (0x13, "AND", 1), (0x33, "AND", 2), (0x43, "AND", 3), (0x23, "AND", 4), (0x53, "AND", 5), (0x73, "AND", 6),
    (0x83, "ANDP", 7), (0x93, "ANDP", 8), (0xA3, "ANDP", 9),
    (0x8C, "BR", 43), (0x9C, "BR", 45), (0xAC, "BR", 12),
    (0x66, "BTJO", 13), (0x16, "BTJO", 14), (0x36, "BTJO", 15), (0x46, "BTJO", 16), (0x26, "BTJO", 17), (0x56, "BTJO", 18), (0x76, "BTJO", 19),
    (0x86, "BTJOP", 20), (0x96, "BTJOP", 21), (0xA6, "BTJOP", 22),
    (0x67, "BTJZ", 13), (0x17, "BTJZ", 14), (0x37, "BTJZ", 15), (0x47, "BTJZ", 16), (0x27, "BTJZ", 17), (0x57, "BTJZ", 18), (0x77, "BTJZ", 19),
    (0x87, "BTJZP", 20), (0x97, "BTJZP", 21), (0xA7, "BTJZP", 22),
    (0x8E, "CALL", 43), (0x9E, "CALL", 45), (0xAE, "CALL", 12),
    (0xB5, "CLR A", 23), (0xC5, "CLR B", 23), (0xD5, "CLR", 24),
    (0xB0, "CLRC", 23),
    (0x6D, "CMP", 0), (0x1D, "CMP", 1), (0x3D, "CMP", 2), (0x4D, "CMP", 3), (0x2D, "CMP", 4), (0x5D, "CMP", 5), (0x7D, "CMP", 6),
    (0x8D, "CMPA", 10), (0x9D, "CMPA", 45), (0xAD, "CMPA", 12),
    (0x6E, "DAC", 0), (0x1E, "DAC", 1), (0x3E, "DAC", 2), (0x4E, "DAC", 3), (0x2E, "DAC", 4), (0x5E, "DAC", 5), (0x7E, "DAC", 6),
    (0xB2, "DEC A", 23), (0xC2, "DEC B", 23), (0xD2, "DEC", 24),
    (0xBB, "DECD A", 23), (0xCB, "DECD B", 23), (0xDB, "DECD", 24),
    (0x06, "DINT", 23),
    (0xBA, "DJNZ", 25), (0xCA, "DJNZ", 26), (0xDA, "DJNZ", 27),
    (0x6F, "DSB", 0), (0x1F, "DSB", 1), (0x3F, "DSB", 2), (0x4F, "DSB", 3), (0x2F, "DSB", 4), (0x5F, "DSB", 5), (0x7F, "DSB", 6),
    (0x05, "EINT", 23), (0x01, "IDLE", 23),
    (0xB3, "INC A", 23), (0xC3, "INC B", 23), (0xD3, "INC", 24),
    (0xB4, "INV A", 23), (0xC4, "INV B", 23), (0xD4, "INV", 24),
    (0xE2, "JEQ", 28), (0xE3, "JHS", 28), (0xE7, "JL", 28), (0xE0, "JMP", 28), (0xE1, "JN", 28), (0xE6, "JNZ", 28), (0xE4, "JP", 28), (0xE5, "JPZ", 28),
    (0x8A, "LDA", 10), (0x9A, "LDA", 45), (0xAA, "LDA", 12),
    (0x0D, "LDSP", 23),
    (0xC0, "MOV", 29), (0x62, "MOV", 30), (0xD0, "MOV", 31), (0xD1, "MOV", 32), (0x12, "MOV", 33), (0x32, "MOV", 34), (0x42, "MOV", 35), (0x22, "MOV", 36), (0x52, "MOV", 37), (0x72, "MOV", 38),
    (0x88, "MOVD", 39), (0x98, "MOVD", 35), (0xA8, "MOVD", 40),
    (0x82, "MOVP", 7), (0x92, "MOVP", 8), (0xA2, "MOVP", 9), (0x80, "MOVP", 41), (0x91, "MOVP", 42),
    (0x6C, "MPY", 0), (0x1C, "MPY", 1), (0x3C, "MPY", 2), (0x4C, "MPY", 3), (0x2C, "MPY", 4), (0x5C, "MPY", 5), (0x7C, "MPY", 6),
    (0x00, "NOP", 23),
    (0x64, "OR", 0), (0x14, "OR", 1), (0x34, "OR", 2), (0x44, "OR", 3), (0x24, "OR", 4), (0x54, "OR", 5), (0x74, "OR", 6),
    (0x84, "ORP", 7), (0x94, "ORP", 8), (0xA4, "ORP", 9),
    (0xB9, "POP A", 23), (0xC9, "POP B", 23), (0xD9, "POP", 24), (0x08, "POP ST", 23),
    (0xB8, "PUSH A", 23), (0xC8, "PUSH B", 23), (0xD8, "PUSH", 24), (0x0E, "PUSH ST", 23),
    (0x0B, "RETI", 23), (0x0A, "RETS", 23),
    (0xBE, "RL A", 23), (0xCE, "RL B", 23), (0xDE, "RL", 11),
    (0xBF, "RLC A", 23), (0xCF, "RLC B", 23), (0xDF, "RLC", 11),
    (0xBC, "RR A", 23), (0xCC, "RR B", 23), (0xDC, "RR", 11),
    (0xBD, "RRC A", 23), (0xCD, "RRC B", 23), (0xDD, "RRC", 11),
    (0x6B, "SBB", 0), (0x1B, "SBB", 1), (0x3B, "SBB", 2), (0x4B, "SBB", 3), (0x2B, "SBB", 4), (0x5B, "SBB", 5), (0x7B, "SBB", 6),
    (0x07, "SETC", 23),
    (0x8B, "STA", 10), (0x9B, "STA", 45), (0xAB, "STA", 12),
    (0x09, "STSP", 23),
    (0x6A, "SUB", 0), (0x1A, "SUB", 1), (0x3A, "SUB", 2), (0x4A, "SUB", 3), (0x2A, "SUB", 4), (0x5A, "SUB", 5), (0x7A, "SUB", 6),
] + [(0xFF - n, "TRAP %d" % n, 44) for n in range(24)] + [
    (0xB7, "SWAP A", 23), (0xC7, "SWAP B", 23), (0xD7, "SWAP", 11),
    (0xB0, "TSTA", 23), (0xC1, "TSTB", 23),
    (0xB6, "XCHB A", 23), (0xC6, "XCHB B", 23), (0xD6, "XCHB", 11),
    (0x65, "XOR", 0), (0x15, "XOR", 1), (0x35, "XOR", 2), (0x45, "XOR", 3), (0x25, "XOR", 4), (0x55, "XOR", 5), (0x75, "XOR", 6),
    (0x85, "XORP", 7), (0x95, "XORP", 8), (0xA5, "XORP", 9),
]
TABLE = {}
for code, name, fmt in OPCS:
    TABLE.setdefault(code, (name, fmt))     # first match wins, as in MAME


def dis1(read, pc):
    """Disassemble one instruction. read(addr) -> byte. Returns (text, length)."""
    op = read(pc)
    if op not in TABLE:
        return 'Illegal Opcode', 1
    name, fmt = TABLE[op]
    strs, decs = OF[fmt]
    pos = pc + 1
    out = name
    for k, dec in enumerate(decs):
        s = strs[k] if k < len(strs) else ''
        if dec == NONE:
            out += s
        elif dec == UI8:
            out += s % read(pos); pos += 1
        elif dec == UI16:
            out += s % (read(pos) << 8 | read(pos + 1)); pos += 2
        elif dec == PCREL:
            b = read(pos); pos += 1
            b = b - 256 if b & 0x80 else b
            out += s % ('>%04X' % ((pc + 2 + k + b) & 0xFFFF))
        elif dec == PCABS:
            out += s % ('>%04X' % (read(pos) << 8 | read(pos + 1))); pos += 2
        elif dec == TRAP:
            pass
    return out, pos - pc


def disasm(mem, base, start, count):
    lines = []
    pc = start
    while pc < start + count:
        text, n = dis1(lambda a: mem[a - base] if 0 <= a - base < len(mem) else 0, pc)
        lines.append('%04X  %-12s %s' % (pc, ' '.join('%02X' % mem[pc - base + i] for i in range(n) if pc - base + i < len(mem)), text))
        pc += n
    return '\n'.join(lines)


if __name__ == '__main__':
    data = open(sys.argv[1], 'rb').read()
    base = int(sys.argv[2], 16)
    start = int(sys.argv[3], 16)
    count = int(sys.argv[4], 16) if len(sys.argv) > 4 else 0x40
    print(disasm(data, base, start, count))
