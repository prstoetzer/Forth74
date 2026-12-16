# Machine code {#machine-code}

Four files take Forth74 down to the processor: an assembler and a
monitor, and the two libraries they are built on. The *Forth74 Assembly
Language Guide* is their full description, with the processor, every
instruction, and worked examples; this chapter is their reference, and
ends with `ASCII`, the character table.

| File | Is | Load first |
|---------|----------------------------------------------------|-------------------|
| `OPCODES` | the TMS7000's mnemonics, in tables | nothing |
| `DISASM` | machine code shown as instructions | `OPCODES` |
| `ASM` | an assembler: a source file on the drive into memory | `OPCODES` |
| `MONITOR` | memory shown and changed in hex, code called | `OPCODES`, `DISASM` |

`ASM` and `MONITOR` do not fit in the dictionary together.

## OPCODES: the mnemonics {#lib-opcodes}

The mnemonics of the TMS7000 in six tables, arranged by the low four
bits of their opcodes, which `ASM` and `DISASM` share.

| Word | Stack | Does |
|------------------------------------------|-------------------------|------------------------------------------------------------|
| `ALU$` `ONE$` `PER$` `EXT$` `JMP$` `ZERO$` | -- addr | the tables: rows 1--7, B--D, 8--A (x2h--x7h), 8--A (xAh--xEh), E0h--E7h and 00h--0Fh |
| `NAME@` | table width i -- c-addr u | the i-th mnemonic of a table: width 4, but 5 for `PER$` and 3 for `JMP$` |
| `STRING,` | c-addr u -- | lays the text down in the dictionary |

```session fresh
INCLUDE 100.OPCODES
ALU$ 4 2 NAME@ TYPE      → OR
```

## DISASM: the disassembler {#lib-disasm}

Machine code shown as the instructions it holds, as MAME's disassembler
writes them; the tests check it against `tools/tms7dis.py` for all 256
opcodes.

| Word | Stack | Does |
|-------|-------------|------------------------------------------------------------|
| `DIS` | addr -- addr' | shows the instruction at addr after its address in hex; addr' is the next |
| `INSTR` | addr -- addr' | the instruction's text in `OUT$ #OUT`, without the address |

```session
INCLUDE 100.DISASM
HEX CREATE T 6C C, 0A C,  T DIS DIS DROP DECIMAL  → 2B4E MPY B,A
                                                  → 2B4F RETS
```

## ASM: the assembler {#app-asm}

Assembles a source in TI's notation, a file on the drive, into memory,
in two passes. A source line is `label: mnemonic operands ; comment` or
`name EQU n`; the guide describes it all.

```forth
INCLUDE 100.OPCODES  INCLUDE 100.ASM
CREATE M8 4 ALLOT  M8 ASSEMBLE 100.MUL8 .
```

| Word | Stack | Does |
|-----------|----------------|------------------------------------------------------|
| `ASSEMBLE` | addr "file" -- u | assembles the file into memory from addr; u bytes made |
| `SYMBOL` | "name" -- n | a label's or constant's value, after `ASSEMBLE` |
| `RUN` | "name" -- | calls the code at a label with `MCALL` |
| `ROUTINE` | addr "name" -- | makes a word that calls the code at addr with `MCALL` |
| `CODE-FILE` | "name" "file" -- | makes a code word from the file |

A mistake stops it with the line and what is wrong, as `Line 2: unknown
name`. The `asm` folder holds the examples: `MUL8`, `SUM`, `BITS`,
`UPPER`, `SATPASS` and `KEYCODE`.

## MONITOR: the monitor {#app-monitor}

Memory shown, changed and searched in hexadecimal, code disassembled,
and routines called, all at the Forth prompt; every number is hex.

```forth
INCLUDE 100.OPCODES  INCLUDE 100.DISASM  INCLUDE 100.MONITOR
MON
```

| Command | Does |
|------------------------------|------------------------------------------------------------|
| `D addr` | memory, 8 bytes a line: ENTER or down on, up back |
| `U addr` | the instructions, one at a time: ENTER or down on |
| `M addr` | changes memory: two hex digits replace a byte, ENTER or down keeps it, up goes back |
| `G addr` | calls the code at addr with `MCALL`, then shows A and B |
| `R`, `R n hh` | shows r0 to r15 in `MREGS`, four a screen; sets register n (decimal) to hh |
| `F from to hh` | fills memory |
| `C from to n` | copies n bytes |
| `S from to hh` | finds a byte: ENTER for the next |
| `L addr file`, `W addr n file` | `BLOAD` and `BSAVE` |

## ASCII: the character table {#app-ascii}

`ASCII` is the code table that every programmer keeps nearby: a
character's code in decimal, hex, octal and binary, the name of a
control code and the CTL key that types it on the TI-74, or the table
sixteen characters to a line.

```forth
INCLUDE 100.ASCII
ASCII
```

| Key | Does |
|-----|------|
| a character | shows its codes |
| ←, → | the code before and after |
| ↑, ↓ | sixteen codes back and on |
| ENTER | asks for a code: decimal, or with `$`, `%` or `&` before it for hex, binary or octal |
| CLR | shows the table sixteen to a line, and one character again |
| BREAK | leaves |

```text
065 41h 101o 01000001 'A'
001 01h 001o 00000001 SOH ^A
127 7Fh 177o 01111111 DEL
40h @ABCDEFGHIJKLMNO
```

The control codes 1 to 26 are CTL with a letter on the TI-74, as the
manual's table of key codes has them. The TI-74 shows `\` as a yen sign
and `~` as an arrow, which are its own characters at those codes, and
the table shows a dot for each control code. `ASCII` needs no library
and leaves most of the dictionary free.
