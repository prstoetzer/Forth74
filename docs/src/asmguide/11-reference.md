# Reference {#reference}

## ASM: the assembler

`INCLUDE 100.OPCODES  INCLUDE 100.ASM`; `-ASM` forgets it, `-OPCODES`
both.

| Word | Stack | Does |
|-----------|----------------|------------------------------------------------------------|
| `ASSEMBLE` | addr "file" -- u | assembles the file into memory from addr; u bytes made |
| `SYMBOL` | "name" -- n | a label's or constant's value, from the last file assembled |
| `RUN` | "name" -- | calls the code at a label with `MCALL` |
| `ROUTINE` | addr "name" -- | makes a word that calls the code at addr with `MCALL` |
| `CODE-FILE` | "name" "file" -- | makes a code word from the file; nothing if it has a mistake |

**Source.** `label: mnemonic operands ; comment` and `name EQU n` (or
`=`), 80 characters a line; 24 names, `NEXT` among them, told apart by
their first six characters. Operands `A B ST Rn Pn *Rn %n %n(B) @n @n(B)`
and a plain n for where a jump goes. Numbers `123 0FFh >FF 'c'` and
names, joined with `+` and `-`; `$` is the line's address. Directives
`ORG DB DW DS EQU END`. Jumps reach 128 bytes back and 127 on.

**Mistakes** show `Line n:` and one of: unknown mnemonic, bad operands,
operands?, unknown name, defined twice, too many names, too many
operands, bad number, no value, too big, too far, no room, too long.

## MONITOR: the monitor

`INCLUDE 100.OPCODES  INCLUDE 100.DISASM  INCLUDE 100.MONITOR`;
`-MONITOR` forgets it. Every number is hexadecimal; the register numbers
of `R` are decimal.

| Command | Does |
|---------------|------------------------------------------------------------|
| `MON` | shows the commands |
| `D addr` | memory, 8 bytes a line: ENTER or down on, up back |
| `U addr` | the instructions there, one at a time: ENTER or down on |
| `M addr` | changes memory: two hex digits replace a byte, ENTER or down keeps it, up goes back |
| `G addr` | calls the code at addr with `MCALL`, then shows A and B |
| `R`, `R n hh` | shows r0 to r15 in `MREGS`, four a screen; sets register n to hh |
| `F from to hh` | fills memory |
| `C from to n` | copies n bytes |
| `S from to hh` | finds a byte: ENTER for the next, `No more` at the end |
| `L addr file` | `BLOAD` |
| `W addr n file` | `BSAVE` |

`D` and `U` go on where they were left when no address is given; any
other key leaves a display, and BREAK stops any command.

## DISASM: the disassembler

`INCLUDE 100.OPCODES  INCLUDE 100.DISASM`; `-DISASM` forgets it.

| Word | Stack | Does |
|-------------|---------------|------------------------------------------------------------|
| `DIS` | addr -- addr' | shows the instruction at addr, after the address in hex; addr' is the next |
| `INSTR` | addr -- addr' | the instruction at addr as text in `OUT$ #OUT`, without the address |
| `OUT$` `#OUT` | -- c-addr; -- u | the text `INSTR` made |

`HEX 4000 DIS DIS DIS DROP DECIMAL` shows three instructions from
4000h. The text is MAME's disassembler's, which `tools/tms7dis.py` also
writes; an opcode that is not an instruction shows `Illegal Opcode`.

## OPCODES: the mnemonics

`INCLUDE 100.OPCODES`; `-OPCODES` forgets it and anything loaded after
it.

| Word | Stack | Does |
|---------|-------------------------|------------------------------------------------------------|
| `ALU$` | -- addr | the 14 mnemonics of rows 1--7, by the low four bits of the opcode, from x2h: `MOV AND OR XOR BTJO BTJZ ADD ADC SUB SBB MPY CMP DAC DSB`, 4 characters each |
| `ONE$` | -- addr | rows B--D, from x2h: `DEC INC INV CLR XCHB SWAP PUSH POP DJNZ DECD RR RRC RL RLC`, 4 each |
| `PER$` | -- addr | rows 8--A, x2h--x7h: `MOVP ANDP ORP XORP BTJOP BTJZP`, 5 each |
| `EXT$` | -- addr | rows 8--A, xAh--xEh: `LDA STA BR CMPA CALL`, 4 each |
| `JMP$` | -- addr | E0h--E7h: `JMP JN JEQ JHS JP JPZ JNZ JL`, 3 each |
| `ZERO$` | -- addr | 00h--0Fh, blank where there is none, 4 each |
| `NAME@` | table width i -- c-addr u | the i-th mnemonic of a table, without its blanks |
| `STRING,` | c-addr u -- | lays the text down in the dictionary |

`ALU$ 4 2 NAME@ TYPE` shows `OR`.

## The rules for machine code

**A routine called by `MCALL`.** r0 to r15 come from `MREGS` and go
back there. It may use r0 to r31, starts with SP at r33, keeps SP as it
found it and below r75, does not trust r2 and r3, and ends with `RETS`.
BREAK is not looked at while it runs.

**A code word.** The top of the data stack is in r10:r11, high byte in
r10; r8:r9 points to the second item, high byte first, and the items
below follow it. A, B and r14 to r27 are free; r4 to r7 and r12 to r13
are kept; r8:r9 moves only as items are taken or added. It ends with
`BR @NEXT`, or `NEXT,` when it is laid down with `C,`.

**The operating system.** `TRAP 20` and a byte call its routine; each
call changes A, B, r2 and r3, and takes seven bytes of stack on top of
the routine's own. A program may set r83 and r92 for the display and
keyboard routines, and leaves the other registers from r75 up alone.
