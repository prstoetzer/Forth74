# Running machine code from Forth {#running-machine-code-from-forth}

Machine code runs from Forth in two ways. A **routine** is called with
`MCALL`, and takes and gives values in the processor's registers; it
suits code that does a job and comes back. A **code word** is a Forth
word whose body is machine code, and takes and gives values on the data
stack like any other word; it suits small, fast pieces of a Forth
program. Either is written in the same assembly language.

## Routines: MCALL and MREGS

`MCALL ( addr -- )` calls the routine at addr, which ends with `RETS`.
Before the call it loads the registers r0 to r15 from the 16 bytes at
`MREGS`; afterwards it stores them back there, so the bytes of `MREGS`
are the routine's arguments going in and its results coming out:

| Bytes | Registers | In Forth |
|----------------------------|----------|-------------------------------------------------------|
| `MREGS` | A, r0 | `MREGS C@`; `MREGS @` is A:B as a cell, A the high byte |
| `MREGS 1+` | B, r1 | `MREGS 1+ C@` |
| `MREGS 2 +` ... `MREGS 15 +` | r2 ... r15 | `MREGS 4 + @` is the pair r4:r5 |

A pair of registers holds a cell the way memory does, high byte first,
so `MREGS 4 + !` puts an address in r4:r5 ready for `*R5`. `MUL8`
multiplies A by B:

```session
M8 ASSEMBLE 100.MUL8 .   → 2
200 MREGS C!  150 MREGS 1+ C!
M8 MCALL  MREGS @ .      → 30000
```

The routine may use r0 to r31: `MCALL` puts Forth's own registers back
after it. It starts with the stack pointer at r33, must leave it as it
found it, and must not push past r74. It must not trust r2 and r3,
which the interrupt routine changes, and BREAK does nothing while it
runs, so a loop must come to an end by itself.

`RUN name` calls the code at a label of the source assembled last, and
`ROUTINE ( addr "name" -- )` makes a word that calls the code at addr,
so that a Forth program need not keep the address:

```session
12 MREGS C!  12 MREGS 1+ C!
RUN mul8  MREGS @ .      → 144
M8 ROUTINE TIMES
7 MREGS C!  9 MREGS 1+ C!  TIMES  MREGS @ .   → 63
```

A routine takes more than one value through the registers, here an
address in r4:r5 and a count in r6:r7 for `SUM`, which adds up a block
of bytes:

```session
CREATE SM 32 ALLOT
SM ASSEMBLE 100.SUM .    → 32
CREATE DATA 100 ALLOT  DATA 100 200 FILL
DATA MREGS 4 + !  100 MREGS 6 + !
SM MCALL  MREGS @ .      → 20000
```

## Code words

`CODE-FILE ( "name" "file" -- )` makes a Forth word from a source file:
it starts a code word with `CODE`, assembles the file where its body
goes, and ends it. If the source has a mistake, the word is not made and
the dictionary is as it was. In a code word:

- the top of the data stack is in r10:r11, r10 the high byte;
- r8:r9 points to the second item, which is in memory, high byte first;
  the items below it follow at higher addresses;
- A, B and r14 to r27 are free to use; r4 to r7 and r12 to r13 must be
  kept, and r8:r9 only moved as items are taken or added;
- the word ends with `BR @NEXT`, back to Forth's inner interpreter.

`BITS` counts the bits of a number that are 1, all in the registers:

```session
CODE-FILE BITS 100.BITS
HEX 8421 BITS . DECIMAL  → 4
```

A word that takes more than the top item reads the second with `LDA
*R9`, its high byte, then moves r8:r9 on (`INC R9` `ADC %0,R8`) and
reads the low byte, and moves r8:r9 on again; what is then at r8:r9 is
the third item. To end with one item fewer, the new top is read from
there into r10:r11 in the same way. To leave one more, the old top is
pushed first: `DECD R9`, its low byte stored with `STA *R9`, `DECD R9`
again and its high byte stored, and r10:r11 takes the new top. `UPPER (
c-addr u -- )` takes two items and leaves none:

```session
CODE-FILE UPPER 100.UPPER
S" Hello, TI-74" PAD SWAP MOVE
PAD 12 2DUP UPPER TYPE   → HELLO, TI-74
```

`ASM` itself has three code words of this kind, its inner loops, which
it carries as bytes in hexadecimal; `asm/ASMCODE` is their source.

## Keeping the code

Code made by `ASM` is in the dictionary, and goes with it. There are
three ways to keep it.

**`BSAVE` and `BLOAD`** keep just the code, as hexadecimal text:

```session
M8 2 BSAVE 100.MULCODE
CREATE M9 2 ALLOT  M9 BLOAD 100.MULCODE .   → 2
```

**`BLOAD` into a code word** makes the word again from the bytes:

```session
' BITS 28 BSAVE 100.BITSHEX
CODE BITS2 HERE BLOAD 100.BITSHEX ALLOT END-CODE
HEX 8421 BITS2 . DECIMAL → 4
```

**`SAVE`** writes the whole dictionary, code and all, and `OLD` brings
it back as it was. To keep the code without the assembler, make the
code's place *before* loading the assembler, so that the assembler can
be forgotten without it:

```forth
COLD
CREATE M8 4 ALLOT                \ the code's place first
INCLUDE 100.OPCODES  INCLUDE 100.ASM
M8 ASSEMBLE 100.MUL8 .
-OPCODES                         \ OPCODES and ASM go, M8 stays
: TIMES ( -- )  M8 MCALL ;
SAVE 100.MULWORK                 \ OLD 100.MULWORK brings it back
```

Code loaded at an address other than the one it was assembled for runs
only if it does not depend on where it is. Relative jumps (`JMP`, the
conditional jumps, `DJNZ`, `BTJO` and the rest) do not, and neither do
jumps to fixed addresses such as `BR @NEXT`; but `CALL @label`, `BR
@label`, `LDA @table` and `MOVD %table,Rn` within the code do. `MUL8`,
`SUM`, `BITS` and `UPPER` run anywhere; `SATPASS` calls its own
subroutines, and must be loaded where it was assembled. The first word
defined after `COLD` always lands at the same address, so a routine
assembled into a buffer made first after `COLD` can be loaded into the
same buffer made first after another `COLD`:

```forth
COLD
CREATE SP 104 ALLOT
INCLUDE 100.OPCODES  INCLUDE 100.ASM
SP ASSEMBLE 100.SATPASS .  SP 104 BSAVE 100.SATCODE
COLD
CREATE SP 104 ALLOT  SP BLOAD 100.SATCODE DROP
SP MCALL
```
