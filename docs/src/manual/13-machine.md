# Machine code

Forth74 lets a program go below Forth to the TI-74's processor, the
TMS70C46, a member of TI's TMS7000 family: `C@` and `C!` reach every
address, `MCALL` calls a machine-code subroutine, and `CODE` builds words in
machine code. Machine code can do anything, including crash the TI-74 or
switch it off, so check a routine with care before running it. A crash
needs the TI-74's reset; a dictionary sealed before the crash usually
survives it.

## The TI-74's memory

| Address | Contents |
|--------------|------------------------------------------|
| 0000h--007Fh | the processor's registers r0 to r127 (A is r0, B is r1; r75 and up belong to the operating system) |
| 0100h--01FFh | the peripheral file, registers P0 to P255 |
| 1000h--1001h | the display controller |
| 2000h--21FFh | the operating system's RAM |
| 2200h--3FFFh | Forth74's RAM: the dictionary, buffers and stacks (appendix \ref{memory-map-and-limits}) |
| 4000h--BFFFh | the cartridge port: Forth74's ROM |
| C000h--DFFFh | one 8 KB bank of the 32 KB system ROM |
| F000h--FFFFh | the processor's internal 4 KB ROM |

## Reading and writing memory

`C@ C! @ !` work at any address. Cells are stored high byte first, the
processor's own order. The registers are memory too, at the bottom of the
address space, so `0 C@` reads register A. Writing to ROM does nothing;
Forth74 loaded into RAM in the slot, though, changes if written to (the
*Cartridge Programming Guide*). `P@` and `P!` read and write the
peripheral file. `DUMP` shows memory in
hexadecimal.

```session
HEX 4000 @ U. DECIMAL    → A55A
HEX BFFE @ U. DECIMAL    → 91E9
```

The first line reads the signature at the start of the cartridge, and the
second the checksum in its last two bytes.

The system ROM's four banks are switched by bits 0 and 1 of the
processor's port B (P6), and bit 2 of the same port is the power latch:
clearing it switches the TI-74 off. Reading another bank therefore needs a
short routine that changes those two bits with interrupts off and puts them
back; this has not been tried on a TI-74.

## Calling machine code: MCALL

`MCALL ( addr -- )` calls a subroutine at addr, which must end with the
`RETS` instruction. Before the call, `MCALL` loads the registers r0 to r15
(A, B, r2 ... r15) from the 16 bytes at `MREGS`, and afterwards it stores
them back there, so the registers carry arguments in and results out.
`MREGS @` is A and B as one cell, A the high byte.

The routine may use r0 to r31 freely: Forth puts its own registers back
after the call. It must leave the stack pointer as it found it, must not
push past r74, and must not rely on r2 and r3, which the operating system's
interrupt routine may change at any time. Interrupts stay on, and BREAK is
not checked while the routine runs.

The TMS7000's `MPY` instruction multiplies A by B and leaves the 16-bit
product in A:B. This two-byte routine, `MPY B,A` (6Ch) and `RETS` (0Ah),
built in the dictionary with `C,`, multiplies two bytes:

```session
HEX CREATE MUL8 6C C, 0A C, DECIMAL
200 MREGS C!  150 MREGS 1+ C!
MUL8 MCALL  MREGS @ .    → 30000
```

`examples/CRC16` is a longer example: a 40-byte routine that works out the
CRC-16 of a block of memory, with the address, the length and the CRC
passed in `MREGS`. It runs about 25 times faster than the same in Forth.

## Code words

`CODE name` starts a word written in machine code. Its bytes are laid down
with `C,` and `,`, and it ends with `NEXT,`, which compiles a jump back to
Forth's inner interpreter, and `END-CODE`. A code word is used like any
other word, and runs without the cost of `MCALL`.

Inside a code word, the top of the data stack is in r10:r11 (high byte in
r10) and r8:r9 points to the second item; r4 to r9 and r12 to r13 must be
kept as they are, and r14 to r27 are free. This code word adds 1 to the top
of the stack with `INC R11` (D3h 0Bh) and `ADC %0,R10` (79h 00h 0Ah), and
ends with `NEXT,`.

```session
HEX CODE INC1 D3 C, 0B C, 79 C, 00 C, 0A C, NEXT, END-CODE DECIMAL
41 INC1 .                → 42
```

`examples/MCODE` has three more: a bit counter, a string upper-caser and a
byte checksum, each with a Forth twin so their speeds can be compared. The
machine code runs 9 to 40 times faster.

## Loading code from files

Longer routines are assembled on a computer and loaded with `BLOAD`.
`BLOAD ( addr "spec" -- u )` reads a file of hexadecimal text, an even
number of digits a line and at most 64, into memory from addr on, and
leaves the number of bytes read. A line with an odd number of digits, more
than 64, or a character that is not a hex digit stops it with `Bad image`
(-300), with the lines before it already in memory. Make room for
the code in the dictionary first, and assemble it for that address, or
write it with relative jumps only so that it runs anywhere:

```forth
CREATE ML 256 ALLOT
ML BLOAD 100.ML .        \ the number of bytes loaded
ML MCALL
```

Code kept in the dictionary is saved by `SAVE` and survives `BYE`.

`BSAVE ( addr u "spec" -- )` goes the other way and writes any memory, RAM
or ROM, to a file in the same format, 32 bytes a line. It saves a routine
built on the TI-74, or keeps a copy of a ROM:

```forth
HEX C000 2000 BSAVE 100.BANK DECIMAL    \ the system ROM bank in view
```

The Forth74 repository's cross-assembler, `tools/tms7asm.py`, assembles
TMS7000 source on a computer: `python3 tools/tms7asm.py ml.asm --start 0
--bload ML -l ml.lst` writes the bytes as the hex text that `BLOAD`
reads, and a listing.

## Assembly language on the TI-74

The `ASM` application assembles the same notation on the TI-74 itself,
from a source file on the drive, and `MONITOR` shows memory, changes it,
disassembles code and calls routines, all in hexadecimal:

```forth
INCLUDE 100.OPCODES  INCLUDE 100.ASM
CREATE ML 4 ALLOT  ML ASSEMBLE 100.MUL8 .     \ 2 bytes, from asm/MUL8
CODE-FILE BITS 100.BITS                       \ a code word from a source
```

The *Forth74 Assembly Language Guide* describes them, the processor and
every instruction, with worked examples of routines, code words and
whole programs; the repository's `asm` folder holds the sources.

## Registers and memory used by Forth74

Forth74 uses r4 to r31 for itself and its floating-point arithmetic, and
the processor's stack from r32 up. The operating system owns r75 and up,
and RAM below 2200h. `MCALL` and the rules above keep a routine clear of
all of these; a routine that needs RAM of its own should take it from the
dictionary with `CREATE` and `ALLOT`.
