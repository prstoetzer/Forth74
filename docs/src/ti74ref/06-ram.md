# The RAM and the registers {#ref-ram}

## The registers {#ref-regs}

The 128 registers are the processor's RAM and its stack at once. The
operating system's code shows who uses which (ROM):

| Registers | Belong to | Notes |
|-----------|----------------|------------------------------------------------------|
| r0, r1 (A, B) | everyone | changed by every routine and trap |
| r2, r3 | everyone | `TRAP 20` uses them for the return address |
| r4--r57 | a program | no routine changes them |
| r58--r74 | a program, with care | the power-on and power-off checksums copy their loop to r58--r70 and run it there |
| r75--r127 | the operating system | its variables and scratch; a program writes only those it passes to a routine |
| the stack | everyone | starts at r3 (SP = 03h) when BASIC or a cartridge is entered, and grows upward |

The registers a program passes are r76 (the line editor's flags), r82
and r83 (the editor's window and the cursor's column), r88:r89 (a
pointer), r92 (a character or key) and r117:r118 (the PAB). The stack
must stay below r58 when the operating system is called, and below r75
always; a call needs at most 14 bytes above the caller's SP (ROM).

| Register | Use | Source |
|-----------|------------------------------------------------------|---------|
| r75 | BASIC's state; bit 2 makes the line editor take only a few keys | ROM |
| r76 | the line editor's flags: bit 3 turns on BASIC's FN keywords | ROM |
| r77 | the byte last read from BASIC's text (`TRAP 18`) | ROM |
| r79 | BASIC's text pointer, walked downward | ROM |
| r82, r83 | the first position of the line shown, and the cursor's column (0--30) | ROM |
| r84:r85, r86:r87 | the floating-point stack's limit and pointer | ROM |
| r88:r89 | a pointer: the text DSPBUF shows; the line's first character after the line editor | ROM |
| r92 | the character to show, or the key read | ROM |
| r101--r106 | the block move's addresses and count | ROM |
| r107--r114 | ARG, the second floating-point register | ROM |
| r117--r124 | FPAC, the floating-point accumulator; r117:r118 also the PAB's address | ROM |

## The operating system's RAM {#ref-osram}

What is known of 2000h--21FFh, from the code that reads and writes each
address (ROM):

| Address | Use |
|---------------|------------------------------------------------------|
| 2000h--2001h | the top of BASIC's memory (3FFFh) |
| 2002h--2003h | the marks A5h and 5Ah that say the RAM was set up; swapped at each power-on |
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
| 201Dh--2020h | the indicator bytes (chapter \ref{ref-display}); 201Dh bit 2 is the upper-case lock |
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
| 20EAh--20EBh | the top of the variable names, which is the floating-point stack's floor |
| 20ECh--20EDh | the bottom of BASIC's program |
| 20F0h--20F1h | the cartridge's vector block |
| 2190h--21DFh | the calculator's ten registers, eight bytes each; cleared when the RAM is set up |
| 21E0h--21E1h | the bottom of BASIC's memory (21E1h) |

## BASIC's memory {#ref-basicmem}

TI's manual draws the RAM as a stack of blocks, from the operating
system's area at 2000h to BASIC's program at the top, and says that
about 7.5 KB of the 8 KB are left for programs and data. Reading the ROM,
and watching BASIC store a program under TI's ROMs, puts addresses to
the blocks (TDM, ROM):

| From | Block | What it holds |
|-----------------|---------------------|------------------------------------------------------|
| 2000h | the system area | the operating system's pointers, the keyboard and display buffers, the buffer in which a typed line is compressed, and the marks and checksum that vouch for the RAM |
| 2190h | the calculator's memories | ten numbers of eight bytes, to 21DFh: the calculator's registers, which STAT mode uses too; the ROM reads them eight bytes apart, at 2197h, 219Fh and up |
| 21E2h | the user-defined keys | the strings that FN with a digit types: ten entries, each a length byte and the text, read downward from the address in 20E8h--20E9h; up to 255 characters each, 80 from the keyboard |
| 21EDh | the variable names | the names of the program's variables, kept so that it can be listed, and used when it is checked before a run to tell string variables from numeric ones; their top is in 20EAh--20EBh |
| above the names | the floating-point stack | numbers being worked on, and what a run must remember: the return addresses of `GOSUB` and of subprograms, and error handling |
| below the program | the free memory | the run's tables, the variables' values, input and output buffers and their control blocks, and temporary strings |
| 3FFFh, down | the BASIC program | a header at the top, then the program's lines, tokenized, growing down; its bottom is in 20ECh--20EDh |

Routine 0Fh, which `NEW ALL` and the power-on routine use, sets BASIC's
memory up empty (ROM):

| Address | Set to | Meaning |
|---------------|-----------|------------------------------------------|
| 2000h--2001h | 3FFFh | the top of memory (routine 27h) |
| 2002h--2003h | A5h, 5Ah | the RAM marks |
| 21E0h--21E1h | 21E1h | the bottom of BASIC's memory |
| 20E8h--20E9h | 21EBh | the user-defined keys: ten empty ones, at 21E2h--21EBh |
| 20EAh--20EBh | 21EDh | the top of the variable names, none yet: the floating-point stack's floor |
| 20ECh--20EDh | 3FF6h | the bottom of the program, empty |
| 2005h--2028h | from CB73h | the RAM vectors and other system bytes |

Routine 10h then copies nine bytes to 3FF6h--3FFFh, the empty program.
Typing `10 PRINT "HELLO"` puts the line at the top of memory, back to
front like all text, and moves 20ECh down to 3FEAh; `20 A=5:B$="XY"`
puts the names A and B$ at 21EDh--21F2h and moves 20EAh to 21F2h; and
`RUN` keeps the value of A just below the program, at 3FC8h (ROM,
watched). Apart from zeros at 21E2h--21EDh, setting memory up touches
nothing in 21E2h--3FF5h, which is what lets a cartridge keep its own
data there across a `NEW ALL`, as Forth74 keeps its dictionary from
2200h (with its own mark and checksum).

## Keeping the RAM {#ref-keepram}

The RAM survives a switch-off by routine 1Dh, which stores an XOR
checksum of 2000h--3FFFh at 2004h; the power-on routine checks it and the
marks at 2002h--2003h (chapter \ref{ref-rom}). Neither clears 2200h and
up. Taking the batteries out, or a reset while running, loses the
checksum; the TI-74 then says `W27 contents may be lost` but keeps
BASIC's memory, while lost marks set it up afresh with
`W30 Initialized`.
