# The examples {#examples}

The `asm` folder holds eight sources. Each says at its head what it is
for and how to use it, and each assembles with `tools/tms7asm.py`; all
but `SPECK`, which is larger than the room `ASM` leaves, assemble with
`ASM` too, to the same bytes, which the tests check.

| File | Bytes | Is | Runs as |
|---------|----:|--------------------------------------|--------------------------------|
| `MUL8` | 2 | two bytes multiplied | a routine, with `MCALL` |
| `SUM` | 32 | the sum of a block of bytes | a routine |
| `BITS` | 28 | how many bits of a number are 1 | a code word |
| `UPPER` | 74 | a string in capitals | a code word |
| `SATPASS` | 104 | a satellite drawn crossing the display | a whole program |
| `KEYCODE` | 74 | the code of each key pressed | a whole program |
| `ASMCODE` | 309 | `ASM`'s own three loops | the source of `ASM`'s code words |
| `SPECK` | 514 | the Speck64/128 cipher | the source of `VAULT`'s code words |

This chapter goes through the first four; chapter \ref{whole-programs}
has the two whole programs.

## MUL8: a routine in two bytes

<!--ASMFILE:asm/MUL8-->

`MPY B,A` multiplies A by B and leaves the 16-bit product in A:B, and
`RETS` returns to `MCALL`, which stores A and B back in `MREGS`, where
`MREGS @` reads them as one cell. Chapter
\ref{running-machine-code-from-forth} runs it.

## SUM: a loop over memory

<!--ASMFILE:asm/SUM-->

Three things in `SUM` come back in most routines:

- **A pointer in a register pair.** r4:r5 holds the address, `LDA *R5`
  reads the byte there, and `INC R5` with `ADC %0,R4` moves to the next
  one, the carry from the low byte going into the high one.
- **A 16-bit sum.** `ADD A,R11` adds the byte to the low half and `ADC
  %0,R10` the carry to the high half.
- **A 16-bit count.** The count is tested for 0 before each turn, with
  `MOV R6,A` and `OR R7,A`, because `DECD` sets Z from the high byte
  alone; testing first also does the right thing for a count of 0.

The sum goes back in A:B for `MREGS @`. The routine uses r4 to r11,
which `MCALL` loads from `MREGS` and Forth gets back afterwards.

## BITS: a code word

<!--ASMFILE:asm/BITS-->

The number is the top of the stack, in r10:r11, and the count replaces
it there. `RR` turns a register right, the bit that falls out going both
round to the top and into C, so eight turns leave the register as it
was and count its bits on the way; `DJNZ R15,LOOP` does that eight
times, for the two bytes at once. `BR @NEXT` returns to Forth.

## UPPER: items from the data stack

<!--ASMFILE:asm/UPPER-->

`UPPER` takes two items: u in r10:r11, and c-addr in memory, at r8:r9,
high byte first. Taking c-addr moves r8:r9 on by two, and at the end
the next item down is read into r10:r11 to be the new top, which takes
both away. `CMP %'a',A` and `JL` leave anything below a, and `CMP
%'z'+1,A` with `JHS` anything above z: after a compare, `JL` jumps when
A is less, unsigned, and `JHS` when it is the same or more.

## ASMCODE: the assembler's own loops

`ASM` is written in Forth, but three of its loops run in machine code:
making each line ready (capitals, tabs, the comment cut off), looking a
mnemonic up in a table, and finding the next word on the line. They made
the assembler four times faster. `ASM` carries their bytes in
hexadecimal as three code words, and `asm/ASMCODE` is their source,
which assembles to the same bytes; it shows three more ways of using
the data stack in a code word, and a table search in machine code.

## SPECK: a cipher in machine code

`VAULT` (in the libraries and applications guide) keeps passwords
enciphered with Speck64/128, the lightweight cipher the NSA published in
2013. Its 64-bit block is two 32-bit words, x and y, and each of its 27
rounds is

```text
x = (x ror 8 + y) xor k      y = (y rol 3) xor x
```

with k the round's key, made from the 128-bit key by the same rounds.
Addition, rotation and exclusive or are what an 8-bit processor does
well, but in Forth, on 32-bit numbers kept in bytes, a block took 1.4
seconds on a TI-74. `asm/SPECK` is the cipher as two code words,
`CIPHER ( a ks -- )`, which enciphers the 8 bytes at a in place with the
27 round keys at ks, and `EXPAND ( l ks -- )`, which makes those keys
from the key's 16 bytes; a block now takes about 40 milliseconds.
`VAULT` carries their bytes in hexadecimal, as `ASM` carries
`ASMCODE`'s, and the tests check that they are the bytes this source
makes, and that `CIPHER` gives the test vector of the cipher's paper.

The source shows how far a code word can go. A word of the cipher is
four registers, the highest byte first as the paper writes it: x is
r16 to r19 and y r20 to r23, loaded from the block by a pointer in
r14:r15, since `LDA *r15` and `STA *r15` reach the registers too, at
addresses 0000h to 007Fh. Rotating x right by 8 is moving its four
bytes one place; rotating y left by 3 is three turns of `RLC` through
the four bytes, the top bit going round through the carry. The 32-bit
addition is `ADD` and three `ADC`s. The round keys are read through
r10:r11, the top of the data stack, which `CIPHER` then pops. All the
jumps are relative, so the code runs wherever `VAULT` puts it; where
`EXPAND`'s loop is too long for a relative jump back, it jumps to a jump
that goes the rest of the way, as a relative jump reaches only 128
bytes either way. The whole source, 234 lines with its comments, is
`asm/SPECK` in the repository.
