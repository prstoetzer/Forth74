# Assembling on the TI-74 {#assembling-on-the-ti-74}

## Writing the source

The source is a text file on the drive. On the TI-74 it is written with
`EDITOR`, the source editor that the libraries guide describes:

```forth
COLD
INCLUDE 100.EDITOR
EDIT 100.MUL8
```

`EDIT` with a file name reads the file first, if it is there. In the
editor, each line is typed and edited with the TI-74's own line editor
and ENTER goes on to the next; the up and down arrows go to the line
above and below, FN I opens a new line, FN D takes one out, and FN S
saves the source to the file, ENTER on the line it shows. BREAK leaves.
The editor's RUN compiles Forth, so it is not the key for assembly
language. Any text file will do as well: one written on a computer and
copied to the drive, or one from the repository's `asm` folder.

The editor and the assembler do not fit in the dictionary together, so
`COLD` empties it again before the assembler is loaded; the source is
safe on the drive.

## Loading the assembler

`ASM` needs `OPCODES`, its tables of mnemonics:

```session fresh
INCLUDE 100.OPCODES
INCLUDE 100.ASM          → ASM loaded
UNUSED .                 → 545
```

Loading the two takes about half a minute, because `ASM` is some 200
lines of Forth to compile. `SAVE` keeps the dictionary with the
assembler in it, and `OLD` brings it back in about three seconds:

```forth
SAVE 100.ASMWORK         \ once, after loading OPCODES and ASM
COLD
OLD 100.ASMWORK          \ any time after: the assembler is back
```

## Assembling

`ASSEMBLE ( addr "file" -- u )` assembles the file into memory from
addr and leaves the number of bytes it made. The place for the code is
made first, in the dictionary, large enough for it:

```session
CREATE M8 4 ALLOT
M8 ASSEMBLE 100.MUL8 .   → 2
HEX M8 C@ . M8 1+ C@ . DECIMAL   → 6C A
```

The first pass reads the file to find where every label is; the second
reads it again and writes the bytes. `MUL8`, seven lines, takes about a
second and `SATPASS`, 55 lines, about ten, as the emulator times the
processor, with the drive's own time for reading the file twice on top.

If the code turns out longer than the room in the dictionary after
`HERE`, `ASM` stops before it writes anything (`no room`); a buffer
that is too small for the code is not checked, since `ASM` cannot know
it, so make one generously, or assemble once into a large one to learn
the size. Code can also be assembled where `HERE` is, with nothing made
for it first, by `CODE-FILE` (chapter
\ref{running-machine-code-from-forth}).

## Names after assembling

`SYMBOL name` gives the value of a label or constant of the last file
assembled, so that Forth can find a routine's entry point or a table:

```session
SYMBOL mul8 M8 - .       → 0
```

`RUN name` calls the code at a label with `MCALL`, and `ROUTINE` makes
a Forth word that does (chapter \ref{running-machine-code-from-forth}).

## Mistakes

A mistake stops the assembly with the line it is on:

```session
CREATE BAD 10 ALLOT
BAD ASSEMBLE 100.BADASM  → Line 2: unknown name
```

| Message | Means |
|-------------------|---------------------------------------------------------|
| `unknown mnemonic` | the instruction or directive is not one `ASM` knows |
| `bad operands` | the instruction has no form for operands of these kinds |
| `operands?` | too few or too many operands |
| `unknown name` | a name not defined anywhere in the source |
| `defined twice` | a label or constant given two values |
| `too many names` | more than 24, `NEXT` included |
| `too many operands` | more than 12 on a line (a `DB` line) |
| `bad number` | a number with a character that is not a digit of its base |
| `no value` | an operand or a term left empty, as in `1+` |
| `too big` | a byte outside -128 to 255 |
| `too far` | a jump more than 128 bytes back or 127 on |
| `no room` | the code would not fit in the dictionary |
| `too long` | a line of more than 80 characters |

The file is closed after a mistake and nothing more is written; the
bytes already made by the second pass stay where they were written.
