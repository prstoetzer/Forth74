# Whole programs {#whole-programs}

A whole program in machine code is a routine like any other, started
with `MCALL` and ending with `RETS`, that does a complete job before it
returns: it takes over the display and the keyboard, and Forth carries
on afterwards as if nothing had happened. It reaches the display and the
keys in one of two ways: through the hardware itself, or through the
TI-74's operating system, whose routines are there in its ROM for any
program to call.

## The display controller: SATPASS

<!--ASMFILE:asm/SATPASS-->

The display is an HD44780 controller at two addresses: 1000h takes
commands and gives the status, 1001h takes characters. Before every
command or character the controller must have finished the one before,
which bit 7 of its status shows, so `cmd` and `data` wait while `LDA
@lcd` sets N. The commands used here:

| Command | Does |
|-----------------|------------------------------------------------------------|
| 80h + column | the next character goes to a column from 0 to 15 |
| C0h + column - 16 | the same for columns 16 to 30 |
| 40h + 8 × c | the next bytes are the eight rows of character c, 0 to 6, five dots wide |

`SATPASS` gives character 0 the shape of a satellite, then shows it in
each column in turn and blanks it again, with a pause between: 40 times
a loop of 256 turns of `DJNZ`, about 113,000 cycles, or 56 milliseconds.
The crossing takes about two seconds. It leaves the controller pointing
at column 0, where Forth expects it.

Characters 0 to 6 are free for a program; Forth74's `LCD` library
uses them the same way, so a program that changes them should not
expect `LCD`'s shapes to be there afterwards.

## The operating system: KEYCODE

<!--ASMFILE:asm/KEYCODE-->

`TRAP 20` followed by a byte calls the operating system's routine with
that number, and comes back to the instruction after the byte. These
routines are the useful ones for a program:

| No. | Name | Does | Registers it changes, besides A, B, r2, r3 |
|-------:|-------------|------------------------------------------------------------|------------------------------------------|
| 04h | KEYIN | waits for a key and leaves its code in r92: E6h for OFF (or after nine minutes without a key), E7h for BREAK | r92 r97 r98 r103 |
| 13h | KSTAT | looks at the keyboard once, without waiting | r92 r97 r98 |
| 1Fh | CHKBRK | B = FFh if BREAK is held down at this moment, else 0 | |
| 12h | DSPCHR | shows the character in r92 at the column in r83, then adds 1 to r83 unless it is 30 | r83 |
| 17h | CLRDSP | clears the display; r83 is left at 30 | r83 r92 |
| 1Ah | SETCRS | moves the cursor to the column in r83 | |
| 18h, 19h | ONCRS, OFFCRS | display on, cursor shown blinking, or hidden | |

A routine may set r83 and r92 for these, though they belong to the
operating system, and must leave the other registers from r75 up alone.
Each call takes seven bytes of the stack on top of the routine's own
(at most 12 for these), and a routine starts with SP at r33, so it may
push about 20 bytes of its own and still call the operating system
safely below r75. The *TI-74 Cartridge Developer's Guide* lists every
routine, with the registers each changes and the time it takes.

`KEYCODE` clears the display with CLRDSP, waits for a key with KEYIN,
and shows its code as two hexadecimal digits and the character itself
with DSPCHR. The digits come from a little subroutine: `AND %15,A` keeps
four bits, and adding 7 for 10 to 15 jumps over the seven characters
between `9` and `A`. ENTER, OFF or BREAK ends it, with the key in A for
`MREGS`:

```session fresh
INCLUDE 100.OPCODES  INCLUDE 100.ASM   → ASM loaded
CREATE KC 80 ALLOT
KC ASSEMBLE 100.KEYCODE . → 74
KC MCALL  «A» «z» «↵»    → ?
                         → 41 A
                         → 7A z
MREGS C@ .               → 13
```

## BREAK and time

Forth74 does not look for BREAK while machine code runs. A program that
waits for keys can watch for E7h, as `KEYCODE` does; one that runs for
long without reading keys should call CHKBRK (1Fh) now and then and
stop when B comes back as FFh. A program that never stops can only be
stopped with the reset.

Times in machine code are counted in cycles, from the tables of
chapter \ref{the-instructions}: at two million a second, a cycle is half
a microsecond. A pause is a loop that does nothing for long enough, as
in `SATPASS`, and its length is worked out from the cycles of its
instructions.

## Packaging a program

A whole program is usually started by a Forth word that the user types:

```forth
CREATE SP 104 ALLOT        \ first after COLD: always the same address
SP BLOAD 100.SATCODE DROP  \ the bytes BSAVE wrote after assembling
: SATPASS ( -- )  SP MCALL ;
```

`SAVE` then keeps the word with the code, so that `OLD` brings back
both. A program that uses its own addresses (`CALL @label`, a table read
with `LDA @table`) must be loaded at the address it was assembled for,
which a buffer made first after `COLD` gives; one that uses only
relative jumps runs anywhere. Chapter
\ref{running-machine-code-from-forth} shows both.

Beyond a program loaded into Forth74's dictionary lies a cartridge of
one's own: a whole ROM image in the cartridge port, assembled with
`tools/tms7asm.py`, which the *TI-74 Cartridge Developer's Guide*
describes from the header to the burning.
