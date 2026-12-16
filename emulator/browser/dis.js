// dis.js - the TMS7000 disassembler of tools/tms7dis.py (a transcription
// of MAME's 7000dasm.cpp tables; BSD-3-Clause, copyright-holder Tim
// Lindner: see THIRD_PARTY_NOTICES.md), for the emulator's debugger.

const NONE = 0, UI8 = 1, UI16 = 2, PCREL = 3, PCABS = 4, TRAP = 5;
const OF = {
  0: [[' B,A'], [NONE]], 1: [[' R%u', ',A'], [UI8, NONE]], 2: [[' R%u', ',B'], [UI8, NONE]],
  3: [[' R%u', ',R%u'], [UI8, UI8]], 4: [[' %%>%X', ',A'], [UI8, NONE]], 5: [[' %%>%X', ',B'], [UI8, NONE]],
  6: [[' %%>%X', ',R%u'], [UI8, UI8]], 7: [[' A', ',P%u'], [NONE, UI8]], 8: [[' B', ',P%u'], [NONE, UI8]],
  9: [[' %%>%02X', ',P%u'], [UI8, UI8]], 10: [[' @>%04X'], [UI16]], 11: [[' R%u'], [UI8]],
  12: [[' @>%04X(B)'], [UI16]], 13: [[' B,A,%s'], [PCREL]], 14: [[' R%u,A', ',%s'], [UI8, PCREL]],
  15: [[' R%u,B', ',%s'], [UI8, PCREL]], 16: [[' R%u', ',R%u', ',%s'], [UI8, UI8, PCREL]],
  17: [[' %%>%X', ',A,%s'], [UI8, PCREL]], 18: [[' %%>%X', ',B,%s'], [UI8, PCREL]],
  19: [[' %%>%X', ',R%u', ',%s'], [UI8, UI8, PCREL]], 20: [[' A,P%u', ',%s'], [UI8, PCREL]],
  21: [[' B,P%u', ',%s'], [UI8, PCREL]], 22: [[' %%>%02X', ',P%u', ',%s'], [UI8, UI8, PCREL]],
  23: [[], []], 24: [[' R%u'], [UI8]], 25: [[' A,%s'], [PCREL]], 26: [[' B,%s'], [PCREL]],
  27: [[' R%u', ',%s'], [UI8, PCREL]], 28: [[' %s'], [PCREL]], 29: [[' A,B'], [NONE]],
  30: [[' B,A'], [NONE]], 31: [[' A,R%u'], [UI8]], 32: [[' B,R%u'], [UI8]], 33: [[' R%u,A'], [UI8]],
  34: [[' R%u,B'], [UI8]], 35: [[' R%u', ',R%u'], [UI8, UI8]], 36: [[' %%>%X,A'], [UI8]],
  37: [[' %%>%X,B'], [UI8]], 38: [[' %%>%X', ',R%u'], [UI8, UI8]], 39: [[' %%>%04X', ',R%u'], [UI16, UI8]],
  40: [[' %%>%04X(B)', ',R%u'], [UI16, UI8]], 41: [[' P%u,A'], [UI8]], 42: [[' P%u,B'], [UI8]],
  43: [[' %s'], [PCABS]], 44: [[], [TRAP]], 45: [[' *R%u'], [UI8]],
};

const ALU = { ADC: 9, ADD: 8, AND: 3, CMP: 0xD, DAC: 0xE, DSB: 0xF, MPY: 0xC, OR: 4, SBB: 0xB, SUB: 0xA, XOR: 5 };
const OPCS = [];
for (const [name, x] of Object.entries(ALU)) {
  OPCS.push([0x60 | x, name, 0], [0x10 | x, name, 1], [0x30 | x, name, 2], [0x40 | x, name, 3],
    [0x20 | x, name, 4], [0x50 | x, name, 5], [0x70 | x, name, 6]);
}
for (const [name, x] of [['BTJO', 6], ['BTJZ', 7]]) {
  OPCS.push([0x60 | x, name, 13], [0x10 | x, name, 14], [0x30 | x, name, 15], [0x40 | x, name, 16],
    [0x20 | x, name, 17], [0x50 | x, name, 18], [0x70 | x, name, 19]);
  OPCS.push([0x80 | x, name + 'P', 20], [0x90 | x, name + 'P', 21], [0xA0 | x, name + 'P', 22]);
}
for (const [name, x] of [['ANDP', 3], ['ORP', 4], ['XORP', 5], ['MOVP', 2]]) {
  OPCS.push([0x80 | x, name, 7], [0x90 | x, name, 8], [0xA0 | x, name, 9]);
}
OPCS.push(
  [0x8C, 'BR', 43], [0x9C, 'BR', 45], [0xAC, 'BR', 12],
  [0x8E, 'CALL', 43], [0x9E, 'CALL', 45], [0xAE, 'CALL', 12],
  [0xB5, 'CLR A', 23], [0xC5, 'CLR B', 23], [0xD5, 'CLR', 24], [0xB0, 'CLRC', 23],
  [0x8D, 'CMPA', 10], [0x9D, 'CMPA', 45], [0xAD, 'CMPA', 12],
  [0xB2, 'DEC A', 23], [0xC2, 'DEC B', 23], [0xD2, 'DEC', 24],
  [0xBB, 'DECD A', 23], [0xCB, 'DECD B', 23], [0xDB, 'DECD', 24], [0x06, 'DINT', 23],
  [0xBA, 'DJNZ', 25], [0xCA, 'DJNZ', 26], [0xDA, 'DJNZ', 27],
  [0x05, 'EINT', 23], [0x01, 'IDLE', 23],
  [0xB3, 'INC A', 23], [0xC3, 'INC B', 23], [0xD3, 'INC', 24],
  [0xB4, 'INV A', 23], [0xC4, 'INV B', 23], [0xD4, 'INV', 24],
  [0xE2, 'JEQ', 28], [0xE3, 'JHS', 28], [0xE7, 'JL', 28], [0xE0, 'JMP', 28], [0xE1, 'JN', 28],
  [0xE6, 'JNZ', 28], [0xE4, 'JP', 28], [0xE5, 'JPZ', 28],
  [0x8A, 'LDA', 10], [0x9A, 'LDA', 45], [0xAA, 'LDA', 12], [0x0D, 'LDSP', 23],
  [0xC0, 'MOV', 29], [0x62, 'MOV', 30], [0xD0, 'MOV', 31], [0xD1, 'MOV', 32], [0x12, 'MOV', 33],
  [0x32, 'MOV', 34], [0x42, 'MOV', 35], [0x22, 'MOV', 36], [0x52, 'MOV', 37], [0x72, 'MOV', 38],
  [0x88, 'MOVD', 39], [0x98, 'MOVD', 35], [0xA8, 'MOVD', 40], [0x80, 'MOVP', 41], [0x91, 'MOVP', 42],
  [0x00, 'NOP', 23],
  [0xB9, 'POP A', 23], [0xC9, 'POP B', 23], [0xD9, 'POP', 24], [0x08, 'POP ST', 23],
  [0xB8, 'PUSH A', 23], [0xC8, 'PUSH B', 23], [0xD8, 'PUSH', 24], [0x0E, 'PUSH ST', 23],
  [0x0B, 'RETI', 23], [0x0A, 'RETS', 23],
  [0xBE, 'RL A', 23], [0xCE, 'RL B', 23], [0xDE, 'RL', 11],
  [0xBF, 'RLC A', 23], [0xCF, 'RLC B', 23], [0xDF, 'RLC', 11],
  [0xBC, 'RR A', 23], [0xCC, 'RR B', 23], [0xDC, 'RR', 11],
  [0xBD, 'RRC A', 23], [0xCD, 'RRC B', 23], [0xDD, 'RRC', 11],
  [0x07, 'SETC', 23], [0x8B, 'STA', 10], [0x9B, 'STA', 45], [0xAB, 'STA', 12], [0x09, 'STSP', 23],
);
for (let n = 0; n < 24; n++) OPCS.push([0xFF - n, 'TRAP ' + n, 44]);
OPCS.push(
  [0xB7, 'SWAP A', 23], [0xC7, 'SWAP B', 23], [0xD7, 'SWAP', 11], [0xB0, 'TSTA', 23], [0xC1, 'TSTB', 23],
  [0xB6, 'XCHB A', 23], [0xC6, 'XCHB B', 23], [0xD6, 'XCHB', 11],
);
const TABLE = new Map();
for (const [code, name, fmt] of OPCS) if (!TABLE.has(code)) TABLE.set(code, [name, fmt]);   // first match wins

function fmt(s, v) {
  // Python's % formatting, for the forms the table uses: %% %X %02X %04X %u %s
  return s.replace(/%(%|0?(\d?)X|u|s)/g, (m, f, w) => {
    if (f === '%') return '%';
    if (f === 'u' || f === 's') return String(v);
    return v.toString(16).toUpperCase().padStart(w ? +w : 0, '0');
  });
}

export function dis1(read, pc) {
  // one instruction: [text, length]
  const op = read(pc);
  if (!TABLE.has(op)) return ['Illegal Opcode', 1];
  const [name, f] = TABLE.get(op);
  const [strs, decs] = OF[f];
  let pos = pc + 1, out = name;
  decs.forEach((dec, k) => {
    const s = k < strs.length ? strs[k] : '';
    if (dec === NONE) out += s;
    else if (dec === UI8) out += fmt(s, read(pos++));
    else if (dec === UI16) { out += fmt(s, read(pos) << 8 | read(pos + 1)); pos += 2; }
    else if (dec === PCREL) {
      let b = read(pos++);
      if (b & 0x80) b -= 256;
      out += fmt(s, '>' + ((pc + 2 + k + b) & 0xFFFF).toString(16).toUpperCase().padStart(4, '0'));
    } else if (dec === PCABS) {
      out += fmt(s, '>' + (read(pos) << 8 | read(pos + 1)).toString(16).toUpperCase().padStart(4, '0'));
      pos += 2;
    }
  });
  return [out, pos - pc];
}

// the OS routines that TRAP 20 / TRAP 21 take a byte for (tools/ti74rom.py)
export const ROUTINES = {
  0x00: 'WRTIND', 0x01: 'POWERUP', 0x02: 'LINEIN', 0x04: 'KEYIN', 0x0A: 'DSPBUF', 0x0B: 'CLRINP',
  0x0F: 'NEWALL', 0x12: 'DSPCHR', 0x13: 'KSTAT', 0x16: 'BASIC', 0x17: 'CLRDSP', 0x18: 'ONCRS',
  0x19: 'OFFCRS', 0x1A: 'SETCRS', 0x1B: 'TYPE', 0x1C: 'BUFIN', 0x1D: 'POWEROFF', 0x1F: 'CHKBRK',
  0x20: 'DSPINT', 0x8D: 'FRE', 0x8F: 'OPEN', 0xC4: 'ERRMSG', 0xC8: 'RND',
};
