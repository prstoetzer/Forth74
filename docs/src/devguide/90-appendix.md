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

# Key codes {#key-codes}

The codes KEYIN, KSTAT and the line editor return in BASIC mode, in hex,
measured by pressing each key under TI's ROMs, with the upper-case lock
off as the TI-74 starts (with it on, a letter alone gives the capital).
A blank is a combination that gives no code: SHIFT CLR toggles the lock,
and MODE (F0h) and OFF (E6h) are the same with any modifier.

| Key | alone | SHIFT | CTL | FN | Key | alone | SHIFT | CTL | FN |
|-----|----:|----:|----:|----:|-----|----:|----:|----:|----:|
| A | 61 | 41 | 01 | A1 | 1 | 31 | 21 | 7C | 81 |
| B | 62 | 42 | 02 | A2 | 2 | 32 | 22 | 40 | 82 |
| C | 63 | 43 | 03 | A3 | 3 | 33 | 23 | 60 | 83 |
| D | 64 | 44 | 04 | A4 | 4 | 34 | 24 | 7E | 84 |
| E | 65 | 45 | 05 | A5 | 5 | 35 | 26 | 5F | 85 |
| F | 66 | 46 | 06 | A6 | 6 | 36 | 5E | 7B | 86 |
| G | 67 | 47 | 07 | A7 | 7 | 37 | F6 | 7D | 87 |
| H | 68 | 48 | 08 | A8 | 8 | 38 | F7 | 5B | 88 |
| I | 69 | 49 | 09 | A9 | 9 | 39 | E5 | 5D | 89 |
| J | 6A | 4A | 0A | AA | SPACE | 20 | 27 | FF | 1B |
| K | 6B | 4B | 0B | AB | , | 2C | 25 | 1F | 9D |
| L | 6C | 4C | 0C | AC | . | 2E | 3E | 1E | 9C |
| M | 6D | 4D | 0D | AD | ; | 3B | 3A | 1D | 9E |
| N | 6E | 4E | 0E | AE | + | 2B | 90 | 93 | 9B |
| O | 6F | 4F | 0F | AF | - | 2D | 8F | 92 | 9A |
| P | 70 | 50 | 10 | B0 | × | 2A | 8E | 91 | 99 |
| Q | 71 | 51 | 11 | B1 | ÷ | 2F | 8D | 5C | 98 |
| R | 72 | 52 | 12 | B2 | +/- | C6 | 3F | 1C | 9F |
| S | 73 | 53 | 13 | B3 | ENTER | 0D | 3D | 0D | 0D |
| T | 74 | 54 | 14 | B4 | CLR | FA | FF | 1B | A0 |
| U | 75 | 55 | 15 | B5 | RUN | BF | BC | F5 | BE |
| V | 76 | 56 | 16 | B6 | BREAK | E7 | E7 | E7 | BB |
| W | 77 | 57 | 17 | B7 | up | E8 | 28 | F8 | 96 |
| X | 78 | 58 | 18 | B8 | down | E9 | 29 | F9 | 97 |
| Y | 79 | 59 | 19 | B9 | left | FC | E1 | FB | 94 |
| Z | 7A | 5A | 1A | BA | right | FE | 7F | FD | 95 |
| 0 | 30 | 3C | 00 | 80 |  |  |  |  |  |

In the line editor with bit 3 of r76 set, the FN keys type BASIC
keywords instead of returning their codes: FN M: `RESTORE`, FN K: `GOSUB`, FN I: `SQR(`, FN U: `EXP(`, FN J: `GOTO`, FN N: `DATA`, FN ,: `OPEN`, FN L: `RETURN`, FN O: `CHR$(`, FN Y: `LOG(`, FN H: `ELSE`, FN B: `READ`, FN ;: `ERROR`, FN P: `CALL`, FN T: `LN(`, FN G: `THEN`, FN V: `INPUT`, FN R: `PI`, FN F: `IF`, FN C: `PAUSE`, FN +/-: `SGN(`, FN E: `TAN(`, FN D: `NEXT`, FN X: `USING`, FN W: `COS(`, FN S: `TO`, FN Z: `PRINT`, FN .: `FORMAT`, FN Q: `SIN(`, FN A: `FOR`, FN +: `LIST`, FN -: `OLD`, FN ×: `SAVE`, FN ÷: `VERIFY`; FN with a digit types the string the user has defined
for it, if any.

# Error numbers {#error-numbers}

`TRAP 8` with byte n shows `En` and the message; with n + 80h, `Wn`, a
warning. The numbers without a message here show only the number. Device
statuses appear as `I/O error` and the number.

| No. | Message | No. | Message |
|----:|------------------------|----:|------------------------|
| 1 | Syntax | 18 | IMAGE error |
| 2 | Complex | 19 | File error |
| 3 | Mismatch | 20 | Name table full |
| 4 | Bad value | 21 | Parenthesis |
| 5 | Stack underflow | 22 | Too long |
| 6 | FOR/NEXT error | 23 | Bad argument |
| 7 | Bad data | 24 | Extension |
| 8 | Bad dimension | 25 | Overflow |
| 9 | Previously defined | 26 | Division by zero |
| 10 | Can't do that | 27 | contents may be lost |
| 11 | Line number error | 28 | Truncation |
| 12 | Missing statement | 29 | Break |
| 13 | Not found | 30 | Initialized |
| 14 | Bad program type | 31 | No RAM |
| 15 | Protection error | 32 | DATA error |
| 16 | In use | 126 | System error |
| 17 | Not defined | 127 | Memory full |

# The operating system's RAM {#the-operating-systems-ram}

What is known of 2000h--21FFh, from the ROM's code (the routines that
write each address are in chapter \ref{inside-the-roms}):

| Address | Use |
|---------------|------------------------------------------------------|
| 2000h--2001h | the top of BASIC's memory (3FFFh) |
| 2002h--2003h | the marks A5h and 5Ah that tell the power-on routine the RAM was set up; swapped at each power-on |
| 2004h | the RAM checksum stored at power-off |
| 2005h--2007h | the INT2 vector's target: a `BR` |
| 2008h--200Ah | the `TRAP 11` vector's target: a `BR` |
| 2013h | the keyboard test flag (÷ FN CTL SHIFT held together) |
| 2014h | a RAM cartridge was found |
| 2017h | P24, kept by KEYIN while it waits |
| 2018h | the auto-repeat count |
| 2019h | the code of the last key, FFh when none is down |
| 201Ah, 201Bh | the column and row bits of the last key |
| 201Ch | the modifiers as last seen |
| 201Dh--2020h | the indicator bytes (chapter \ref{display-and-keyboard}); 201Dh bit 2 is the upper-case lock |
| 2023h | memory flags |
| 2024h | flags of the file BASIC has open; bit 7 is the cassette |
| 2029h | the calculator mode, when not 0 |
| 2038h | 201Dh kept over power-off |
| 203Eh--208Dh | the line editor's 80 characters, position 0 at 208Dh |
| 2044h | a number formatting buffer, inside the line (`TRAP 17`) |
| 2090h--20A5h | the cassette code's save area |
| 20A8h--20A9h | the head of the chain of BASIC subprograms in RAM |
| 20DBh--20DCh | the end of the cartridge's keyword table |
| 20DFh--20E0h | the FN keyword table's address (D5DBh) |
| 20E8h--20E9h | the user-defined keys: where their table starts |
| 20EAh--20EBh | the top of BASIC's variable names: the floating-point stack's floor |
| 20ECh--20EDh | the bottom of BASIC's program |
| 20F0h--20F1h | the cartridge's vector block |
| 2190h--21DFh | the calculator's ten registers, eight bytes each; cleared when the RAM is set up |
| 21E0h--21E1h | the bottom of BASIC's memory (21E1h) |

# The CALPAG table {#the-calpag-table}

The 158 routines of `TRAP 20` and `TRAP 21`, with the bank and address
each runs at, in the PD12 system ROM. The other 98 numbers lead to
routine 00h. Names are TI's where TI gave one; the others describe what
the routine was seen to do.

| No. | Bank | Address | Name | No. | Bank | Address | Name |
|----:|----:|--------|------------|----:|----:|--------|------------|
| 00h | 0 | C45Fh | WRTIND | 6Bh | 1 | C14Eh |  |
| 01h | 0 | C833h | POWERUP | 6Ch | 1 | C3B1h |  |
| 02h | 0 | C04Eh | LINEIN | 6Dh | 1 | C3A2h |  |
| 03h | 0 | C828h |  | 6Eh | 1 | C3EEh |  |
| 04h | 0 | C4F9h | KEYIN | 6Fh | 1 | C2FFh |  |
| 05h | 0 | D2DCh |  | 70h | 1 | C2E5h |  |
| 06h | 0 | CBA6h | command loop | 71h | 1 | C35Ch |  |
| 07h | 0 | CE86h |  | 72h | 1 | DDDFh |  |
| 08h | 0 | D633h |  | 73h | 1 | DDC4h |  |
| 09h | 0 | D7BBh |  | 74h | 1 | DDE9h |  |
| 0Ah | 0 | C39Dh | DSPBUF | 75h | 1 | DDFBh |  |
| 0Bh | 0 | CE0Bh | CLRINP | 76h | 1 | C147h |  |
| 0Ch | 0 | CDF5h |  | 77h | 1 | DE1Eh |  |
| 0Dh | 0 | CBB3h |  | 78h | 1 | DEC2h |  |
| 0Eh | 0 | C496h | cursor on | 79h | 1 | DED5h |  |
| 0Fh | 0 | CA1Ah | NEW ALL | 7Ah | 1 | DEF5h |  |
| 10h | 0 | CA76h | top of memory | 7Bh | 1 | DEFCh |  |
| 11h | 0 | CB1Eh | close files | 7Ch | 1 | DDB5h |  |
| 12h | 0 | C3CDh | DSPCHR | 80h | 2 | C350h |  |
| 13h | 0 | C4E2h | KSTAT | 81h | 2 | C6D2h |  |
| 14h | 0 | D0CFh |  | 82h | 2 | D3C8h |  |
| 15h | 0 | D8CFh |  | 83h | 2 | C0D1h |  |
| 16h | 0 | CBA0h | BASIC | 84h | 2 | C28Ah |  |
| 17h | 0 | C38Eh | CLRDSP | 85h | 2 | C71Bh |  |
| 18h | 0 | C49Ah | ONCRS | 86h | 2 | D690h |  |
| 19h | 0 | C49Eh | OFFCRS | 87h | 2 | D3C3h |  |
| 1Ah | 0 | C3BBh | SETCRS | 88h | 2 | D962h |  |
| 1Bh | 0 | DAEAh | TYPE | 89h | 2 | C635h |  |
| 1Ch | 0 | DCE7h | BUFIN | 8Ah | 2 | C2F5h |  |
| 1Dh | 0 | C97Ah | POWER OFF | 8Bh | 2 | CB94h |  |
| 1Fh | 0 | DEB9h | CHKBRK | 8Ch | 2 | CFE8h | RUN keyword |
| 20h | 0 | C4BAh | DSPINT | 8Dh | 2 | D080h | FRE |
| 21h | 0 | DC45h |  | 8Eh | 2 | D943h |  |
| 22h | 0 | CAB7h | BASIC init | 8Fh | 2 | C1C9h | OPEN |
| 23h | 0 | DAF1h |  | 90h | 2 | D9E8h |  |
| 24h | 0 | D7C5h |  | 91h | 2 | DB3Dh |  |
| 25h | 0 | C9BCh | RAM test | 92h | 2 | D6CBh |  |
| 26h | 0 | CA01h | RAM mirror | 93h | 2 | C319h | CLSTMP |
| 27h | 0 | C9E2h | memory top | 94h | 2 | CE14h |  |
| 40h | 1 | DA82h |  | 95h | 2 | CDE8h |  |
| 41h | 1 | D937h |  | 96h | 2 | C354h |  |
| 42h | 1 | C8E8h |  | 97h | 2 | C2EBh |  |
| 43h | 1 | C844h |  | 98h | 2 | CBD1h |  |
| 44h | 1 | C839h |  | 99h | 2 | DAEFh |  |
| 45h | 1 | CCCBh |  | 9Ah | 2 | DAA9h |  |
| 46h | 1 | D1B7h |  | 9Bh | 2 | DA48h |  |
| 48h | 1 | C8E5h |  | 9Ch | 2 | C04Ch |  |
| 49h | 1 | D61Dh |  | 9Dh | 2 | DDFFh |  |
| 4Ah | 1 | D930h |  | 9Eh | 2 | DC47h |  |
| 4Bh | 1 | DAAFh |  | 9Fh | 2 | DCCAh |  |
| 4Ch | 1 | DA9Eh |  | A0h | 2 | DD4Fh |  |
| 4Dh | 1 | D825h | CIF | A1h | 2 | DCB4h |  |
| 4Eh | 1 | D87Ah |  | A2h | 2 | DCBFh |  |
| 4Fh | 1 | DA9Fh |  | A3h | 2 | DDEBh |  |
| 50h | 1 | C7D4h |  | A4h | 2 | DDF2h |  |
| 51h | 1 | C8E1h |  | A5h | 2 | DDF7h |  |
| 52h | 1 | DC17h | GETNMBR | C0h | 3 | C1CEh |  |
| 53h | 1 | C864h |  | C1h | 3 | C1ADh |  |
| 54h | 1 | D641h |  | C2h | 3 | C917h |  |
| 55h | 1 | DC24h |  | C3h | 3 | C853h |  |
| 56h | 1 | D6A7h |  | C4h | 3 | CA66h | ERRMSG |
| 57h | 1 | D789h | ASSIGN | C5h | 3 | CD77h |  |
| 58h | 1 | DC36h | GETADR | C6h | 3 | C086h |  |
| 59h | 1 | D7E5h |  | C7h | 3 | C02Eh |  |
| 5Ah | 1 | D1FCh | keyword search | C8h | 3 | C0ABh | RND |
| 5Ch | 1 | D667h | save pointers | C9h | 3 | C132h |  |
| 5Dh | 1 | D688h | restore pointers | CAh | 3 | CF36h |  |
| 5Eh | 1 | C7FEh |  | CCh | 3 | CF50h |  |
| 5Fh | 1 | C1F2h |  | CDh | 3 | D341h | calculator |
| 60h | 1 | C1EBh |  | CEh | 3 | D91Bh |  |
| 61h | 1 | C213h |  | D0h | 3 | D397h |  |
| 62h | 1 | C262h |  | D1h | 3 | D3AFh |  |
| 63h | 1 | C24Ah |  | D2h | 3 | DAB9h |  |
| 64h | 1 | C230h |  | D3h | 3 | D955h |  |
| 65h | 1 | C074h |  | D4h | 3 | DF2Ch |  |
| 66h | 1 | C0F9h |  | D5h | 3 | DEF6h |  |
| 67h | 1 | C0EFh |  | D6h | 3 | DEFCh |  |
| 68h | 1 | C0BEh |  | D7h | 3 | DA72h |  |
| 6Ah | 1 | DCE2h | CFILNG | D8h | 3 | D9C8h |  |

# Quick reference {#quick-reference}

**Memory.** 0000h registers r0--r127 and the stack; 0100h peripheral
file; 1000h--1001h display controller; 2000h--21FFh operating system
RAM; 21E1h--3FFFh BASIC's memory; 4000h--BFFFh cartridge; C000h--DFFFh
system ROM bank; F000h--FFFFh internal ROM.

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
        db      "EMAN",4        ; NAME, back to front, and its length
        dw      entry
        dw      0000h           ; link to the previous keyword (0: none)
        dw      0FFFCh          ; link to the length byte
        db      00h,0C4h
table_end equ   $-1
```

**Entry and exit.** Entered by `BR` with SP = 03h, interrupts off, bank
2. Start with `dint`, `mov %1Fh,b`, `ldsp`, `eint`; leave with `trap 21`
/ `db 16h` (BASIC) or `db 1Dh` (switch off), after `trap 20` / `db 0Fh`
if BASIC's memory was used.

**Registers.** A, B, r2, r3: changed by every call. r4--r57: yours.
r58--r74: yours, but overwritten at switch-off. r75--r127: the operating
system's; set only r76, r82, r83, r88, r89, r92, r117 and r118, as
arguments.

**Routines** (`trap 20` / `db n`). 00h show the indicators from
201Dh--2020h; 02h line editor until a key it does not handle, key in
r92, line at 208Dh downward; 04h wait for a key into r92 (E6h after nine
minutes); 0Ah show 31 characters from r88:r89 downward; 0Bh blank the
line; 0Fh BASIC's memory empty; 12h show r92 at column r83, r83 + 1 up to
30; 13h poll: B = 00h new key in r92, 01h held, FFh none; 17h clear the
display, leaves r83 = 30; 18h, 19h cursor blinking, off; 1Ah cursor to
r83; 1Fh B = FFh if BREAK is down.

**Keys.** ENTER 0Dh, RUN BFh, OFF E6h, BREAK E7h, up E8h, down E9h, DEL
F6h, INS F7h, MODE F0h, CLR FAh, left FCh, right FEh.

**Input and output.** r117:r118 := the PAB's first byte, `call
@0F045h`; the status is in PT-9 (not A). PAB, read downward: PT-0
device, PT-1 command, PT-2 unit, PT-3,4 record, PT-5,6 buffer length,
PT-7,8 data length, PT-9 status, PT-10,11 buffer address (buffer read
downward). Commands: 0 open, 1 close, 3 read, 4 write, 5 restore, 7
status. Status FFh: no device (after 35 ms).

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
- Texas Instruments, the TI-74's internal ROM (C70009) and system ROM
  (1060281-101), read and run with `tools/ti74rom.py` and
  `tools/ti74sys.py` from your own copies; they are not in the
  repository.
- MAME, `hd44780.cpp` in `src/devices/video` (the display controller)
  and `hexbus.cpp` in `src/devices/bus/hexbus` (the Hexbus protocol).
- The Forth74 repository: `src/forth74.asm` and `src/hal.asm` for a
  complete cartridge, `devkit/hello.asm` for a small one, `tools/` for
  the assembler, the image tool and the emulators, and `emulator/` for
  the TI-74 emulator.
