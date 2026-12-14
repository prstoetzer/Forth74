# Writing assembly language {#writing-assembly-language}

`ASM` reads source in TI's notation, line by line, as
`tools/tms7asm.py` does; a source written for one assembles with the
other to the same bytes, as long as it keeps to what both take. A line
is:

```text
label:  mnemonic  operand,operand   ; comment
```

and each part may be left out: a line can hold just a label, just a
comment, or nothing. Upper and lower case are the same, except inside
quotes. Tabs count as blanks, and a line holds at most 80 characters,
as the editor writes them; a longer line is a mistake.

## Labels and names

A **label** ends with a colon and takes the address of the line it is
on, whether or not an instruction follows. A **constant** is defined
with `EQU`, or `=`:

```text
lcd     equ  1000h          ; the display controller
cols    =    31
```

A name may be as long as wanted, but only its first six characters tell
it from another. `ASM` keeps 24 names for a source, labels and
constants together, and one of them is always there: `NEXT`, the address
of Forth74's inner interpreter, which a code word jumps to when it ends.

Names may be used before the line that defines them, as jumps forward
to a label do, except in `ORG` and `DS`, whose values decide where the
code goes. A constant takes its value from numbers and from names
defined above it.

The names `A`, `B` and `ST`, and `R` or `P` followed by a number, are
taken as registers wherever an operand could be one, so they make poor
labels.

## Numbers and expressions

| Written | Is |
|------------|------------------------------------------------|
| `123` | decimal |
| `0FFh` `7Fh` | hexadecimal, ending in H (starting with a digit) |
| `>7F` | hexadecimal, as TI writes it (`ASM` only) |
| `'c'` | a character's code |
| `$` | the address of the line |
| a name | a label's address or a constant's value |

Numbers, names and `$` can be added and taken away: `cols-1`,
`table+2`, `'z'+1`, `$+5`, `-1`. There are no blanks inside an operand,
except in quotes. A byte may be from -128 to 255, which covers both
signed and unsigned bytes.

## Operands

| Operand | Is |
|------------|-----------------------------------------|
| `A` `B` | the registers r0 and r1 |
| `R0`--`R127` | a register (`R0` is A and `R1` B) |
| `P0`--`P255` | a peripheral register |
| `%n` | the byte n, or for `MOVD` the word |
| `%n(B)` | for `MOVD`: the word n plus B |
| `@n` | the address n |
| `@n(B)` | the address n plus B |
| `*Rn` | the address in the pair Rn-1:Rn |
| `ST` | the status register, for `PUSH` and `POP` |
| `n` | where a jump goes |

## Directives

| Directive | Does |
|---------------------|------------------------------------------------------------|
| `ORG n` | the code that follows goes at address n |
| `DB n,'c',"text",...` | bytes: numbers, characters and quoted text, up to 12 items a line |
| `DW n,...` | words of 16 bits, high byte first |
| `DS n` | leaves n bytes as they are; `DS n,b` fills them with b |
| `name EQU n` | a constant; also `name = n` |
| `END` | the end: anything after it is not read |

The assembly starts at the address `ASSEMBLE` is given, unless an `ORG`
says otherwise; most sources never need one.

## What only the computer's assembler has

`tools/tms7asm.py` takes more than `ASM` has room for: `*`, `/`, `&`,
`|`, `<<`, `>>` and brackets in expressions; numbers written `0x1F` and
`0b101`; `hi()` and `lo()`; macros, `include`, `regdef` and `assert`;
an `INCD` made of two instructions; and jumps that it turns into
branches when their label is too far away. `ASM` has `>7F`, which the
computer's assembler does not. A source that keeps to numbers, names,
`+` and `-`, keeps its labels within reach of its jumps, and gives its
names different first six characters assembles with both to the same
bytes. The examples of chapter \ref{examples} do, and the tests check
that the two make the same bytes from them.

One number is a trap for the computer's assembler: it reads `0B0h`, or
any hexadecimal number that starts `0B`, as the binary number 0 followed
by a name. Written in decimal, as `176`, it suits both.
