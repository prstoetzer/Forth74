```{=latex}
\appendix
```

# The TMS7000 instruction set {#the-tms7000-instruction-set}

The TMS70C46 runs the instruction set of the TMS7000 family. Most opcodes
are built from two halves: the low four bits choose the operation, the
high four bits the form of the operands. The tables below follow MAME's
TMS7000 core, which the repository's assembler and disassembler are
checked against. Cycle counts are in TI's *TMS7000 Family Data Manual*
and in MAME's `tms7000op.cpp`.

In the forms, `Rs` is a source register, `Rd` a destination register,
`%n` an 8-bit value, `%nn` a 16-bit value, `Pn` a peripheral register,
`@a` a 16-bit address and `*Rn` the byte that the register pair ending
in Rn points to. The destination comes last: `ADD R5,R6` adds r5 to r6.

## Two operands

| Low | Instruction | Does |
|:--:|------|------------------------------------------------------|
| 2 | MOV | d := s |
| 3 | AND | d := d and s |
| 4 | OR | d := d or s |
| 5 | XOR | d := d xor s |
| 6 | BTJO | jump if (d and s) is not 0: some bit of s is 1 in d |
| 7 | BTJZ | jump if (s and not d) is not 0: some bit of s is 0 in d |
| 8 | ADD | d := d + s |
| 9 | ADC | d := d + s + C |
| A | SUB | d := d - s |
| B | SBB | d := d - s - 1 + C |
| C | MPY | A:B := d × s, the 16-bit product, high byte in A |
| D | CMP | sets the flags as for d - s |
| E | DAC | d := d + s + C, in packed decimal |
| F | DSB | d := d - s - 1 + C, in packed decimal |

| High | Form | Bytes |
|:--:|------|:--:|
| 6 | B,A | 1 |
| 1 | Rs,A | 2 |
| 3 | Rs,B | 2 |
| 4 | Rs,Rd | 3 |
| 2 | %n,A | 2 |
| 5 | %n,B | 2 |
| 7 | %n,Rd | 3 |

So `ADD R5,R6` is 48h 05h 06h, and `MOV %1Fh,B` is 52h 1Fh. `BTJO` and
`BTJZ` take one more byte, the jump's offset. Three more forms of `MOV`
have opcodes of their own: `MOV A,B` C0h, `MOV A,Rd` D0h and
`MOV B,Rd` D1h.

## Peripheral registers

| Low | Instruction | Does |
|:--:|------|------------------------------------------------------|
| 2 | MOVP | Pn := s |
| 3 | ANDP | Pn := Pn and s |
| 4 | ORP | Pn := Pn or s |
| 5 | XORP | Pn := Pn xor s |
| 6 | BTJOP | jump if some bit of s is 1 in Pn |
| 7 | BTJZP | jump if some bit of s is 0 in Pn |

| High | Form | Bytes |
|:--:|------|:--:|
| 8 | A,Pn | 2 |
| 9 | B,Pn | 2 |
| A | %n,Pn | 3 |

`BTJOP` and `BTJZP` take an offset byte more. Reading a peripheral
register is `MOVP Pn,A` (80h) or `MOVP Pn,B` (91h).

## Memory, branches and calls

| Low | Instruction | Does |
|:--:|------|------------------------------------------------------|
| A | LDA | A := the byte at the address |
| B | STA | the byte at the address := A |
| C | BR | jump to the address |
| D | CMPA | sets the flags as for A - the byte |
| E | CALL | push the return address, jump to the address |

| High | Form | Bytes |
|:--:|------|:--:|
| 8 | @a | 3 |
| 9 | *Rn | 2 |
| A | @a(B) | 3 |

`LDA @2024h` is 8Ah 20h 24h; `LDA *R11` is 9Ah 0Bh, the byte at the
address in r10:r11; `BR @4039h` is 8Ch 40h 39h.

## One operand

| Low | Instruction | Does |
|:--:|------|------------------------------------------------------|
| 2 | DEC | d := d - 1 |
| 3 | INC | d := d + 1 |
| 4 | INV | d := not d (one's complement) |
| 5 | CLR | d := 0 |
| 6 | XCHB | exchanges d and B |
| 7 | SWAP | exchanges the two halves of d |
| 8 | PUSH | SP := SP + 1, then the byte at SP := d |
| 9 | POP | d := the byte at SP, then SP := SP - 1 |
| A | DJNZ | d := d - 1, and jump unless it is 0 |
| B | DECD | the pair ending in d := the pair - 1 |
| C | RR | rotate right; bit 0 goes to bit 7 and to C |
| D | RRC | rotate right through C |
| E | RL | rotate left; bit 7 goes to bit 0 and to C |
| F | RLC | rotate left through C |

| High | Form | Bytes |
|:--:|------|:--:|
| B | A | 1 |
| C | B | 1 |
| D | Rn | 2 |

`DJNZ` takes an offset byte more. There is no `INCD`: the assembler's
`incd rN` is `INC rN` followed by `ADC %0,r(N-1)`.

## The rest

| Opcode | Instruction | Does |
|:------:|----------------|----------------------------------------------|
| 00 | NOP | nothing |
| 01 | IDLE | waits for an interrupt, in low power |
| 05 | EINT | interrupts on |
| 06 | DINT | interrupts off |
| 07 | SETC | C := 1 |
| 08 | POP ST | ST := the byte at SP, SP := SP - 1 |
| 09 | STSP | B := SP |
| 0A | RETS | return from a subroutine |
| 0B | RETI | return from an interrupt: pops the address, then ST |
| 0D | LDSP | SP := B |
| 0E | PUSH ST | pushes ST |
| 88 | MOVD %nn,Rd | the pair ending in Rd := nn (4 bytes) |
| 98 | MOVD Rs,Rd | pair := pair (3 bytes) |
| A8 | MOVD %nn(B),Rd | pair := nn + B (4 bytes) |
| B0 | CLRC, TSTA | C := 0; N and Z from A |
| C1 | TSTB | C := 0; N and Z from B |
| E0 | JMP | jump (offset) |
| E1 | JN, JLT | jump if N |
| E2 | JZ, JEQ | jump if Z |
| E3 | JC, JHS | jump if C |
| E4 | JP, JGT | jump if neither N nor Z |
| E5 | JPZ, JGE | jump if not N |
| E6 | JNZ, JNE | jump if not Z |
| E7 | JNC, JL | jump if not C |
| E8--FF | TRAP 23--TRAP 0 | call through the vector at FFFEh - 2n; opcode FFh - n |

Every jump's offset is one signed byte, counted from the address after
the instruction. The opcodes 02, 03, 04, 0C, 0F, 10, 11, 20, 21, 30, 31,
40, 41, 50, 51, 60, 61, 70, 71, 81, 89, 8F, 90, 99, 9F, A0, A1, A9, AF
and B1 are not instructions.

## The flags

Most instructions set N and Z from their result. C follows these rules:

- `ADD`, `ADC`, `INC` and `DAC` set C to the carry out of bit 7.
- `SUB`, `SBB`, `CMP`, `CMPA`, `DEC` and `DSB` set C when there was no
  borrow, that is when the destination was at least the source,
  unsigned; so after `CMP %31,R83`, `JHS` jumps when r83 is 31 or more.
- `MOV`, `AND`, `OR`, `XOR`, `INV`, `CLR`, `BTJO` and `BTJZ` clear C.
- The rotates put the bit shifted out into C.
- `MPY` sets N and Z from A, the high byte of the product, and clears C.
- `DJNZ` and the branches, calls and returns leave the flags alone
  (`RETI` restores them).

# The keyboard matrix {#the-keyboard-matrix}

The keyboard as MAME's TI-74 driver wires it: a bit of port E (written
through P12) selects a column, and a pressed key in that column sets a
bit of port A (P4). Keys are shown by their main legend; a dash is a
place with no key. RESET and ON are not on the matrix.

| Port A | E0 | E1 | E2 | E3 | E4 | E5 | E6 | E7 |
|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| A0 | M | , | SPACE | ENTER | +/- | 0 | . | + |
| A1 | K | L | ; | -- | 1 | 2 | 3 | - |
| A2 | I | O | P | CLR | 4 | 5 | 6 | × |
| A3 | left | right | up | down | 7 | 8 | 9 | ÷ |
| A4 | -- | -- | -- | RUN | BREAK | MODE | OFF | -- |
| A5 | U | Y | T | R | E | W | Q | FN |
| A6 | J | H | G | F | D | S | A | CTL |
| A7 | N | B | V | C | X | Z | -- | SHIFT |

# Quick reference {#quick-reference}

**Memory.** 0000h registers r0--r127 and the stack; 0100h peripheral file;
1000h--1001h LCD controller; 2000h--21FFh operating system RAM; 2200h--3FFFh
BASIC's RAM; 4000h--BFFFh cartridge; C000h--DFFFh system ROM bank;
F000h--FFFFh internal ROM.

**Header.**

```asm
        org     4000h
        db      0A5h,5Ah        ; signature
        db      00h,1Eh         ; type; flags (9Eh: start the last keyword)
        dw      table_end, 4000h+0Fh, rom_end
        dw      4000h+10h, 4000h+13h, table_pre
        db      00h,0F7h,18h,00h
        br      @entry
        db      00h,00h,01h
        db      0C3h,"RC@"
table_pre equ   $-1
        db      "EMAN",4        ; NAME, reversed, and its length
        dw      entry
        db      00h,00h,0FFh,0FCh,00h,0C4h
table_end equ   $-1
```

**Entry and exit.** `dint`, `mov %1Fh,b`, `ldsp`, `eint` to start;
`trap 21` / `db 16h` to go back to BASIC.

**Registers.** A, B: scratch, changed by calls. r2, r3: never. r4--r74:
yours, below the stack's reach. r75--r127: the operating system's; set
only r76, r82, r83, r88, r89, r92, r117 and r118, as arguments.

**Routines** (`trap 20` / `db n`). 02h line editor, one key, key in r92;
04h wait for a key into r92; 0Ah show 31 characters ending at r88:r89;
0Bh blank the line buffer; 12h show r92 at column r83, r83 + 1; 13h poll
the keyboard, B = 0 and the key in r92 if one was pressed (asmtrm);
17h clear the display, r83 := 0; 18h, 19h cursor on, off; 1Ah cursor to
r83; 00h show the indicators from 201Fh; 16h (with `trap 21`) back to
BASIC.

**Keys.** ENTER 0Dh, RUN BFh, BREAK and OFF E6h and E7h, up E8h, down
E9h, DEL F6h, CLR FAh, left FCh, right FEh.

**Input and output.** r117:r118 := the PAB's first byte, A := 0,
`call @0F045h`; the status is in PT-9. PAB, read downward: PT-0 device,
PT-1 command, PT-2 unit, PT-3,4 record, PT-5,6 buffer length, PT-7,8
data length, PT-9 status, PT-10,11 buffer address (buffer read
downward), PT-12 open mode. Commands: 0 open, 1 close, 3 read, 4 write,
5 restore, 7 status. Clear 2024h before an open.

# Sources {#sources}

- MAME, the TI-74 driver and the TMS7000 core:
  `src/mame/ti/ti74.cpp` and `src/devices/cpu/tms7000/` at
  github.com/mamedev/mame (BSD licence; the repository's emulator and
  disassembler are derived from them).
- Cameron Kaiser, *asmtrm*, github.com/classilla/asmtrm (BSD licence),
  and his article "The Texas Instruments CC-40 invades Gopherspace (plus
  TI-74 BASICALC)", oldvcr.blogspot.com, December 2025.
- Texas Instruments, *Intelligent Peripheral Bus* specification,
  revision 3.2, section 5 (the PAB and the commands).
- Texas Instruments, *TMS7000 Family Data Manual* (the instruction set and
  the peripheral file).
- TI's utilities for the TI-74, among them `LOAD.PGM`, `GETMEM`, `POKE`,
  `EXEC` and `RELMEM`, in the Hexbus, CC-40 and TI-74 collection at
  ftp.whtech.com.
- The Forth74 repository: `src/forth74.asm` and `src/hal.asm` for a
  complete cartridge, `devkit/hello.asm` for a small one, and `tools/`
  for the assembler, the image tool and the emulator.
