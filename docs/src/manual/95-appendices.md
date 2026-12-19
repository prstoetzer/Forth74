```{=latex}
\appendix
```

# Error messages {#error-messages}

Every error is a `THROW` code. The codes from -1 to -255 are the
standard's; Forth74 shows these as text:

| Code | Shown as | Usual cause |
|-----:|----------------------|----------------------------------------|
| -1 | *(nothing)* | `ABORT` |
| -2 | *the text* | `ABORT"` with a true flag |
| -3 | `Stack full` | more than 64 items on the data stack |
| -4 | `Stack empty` | a word took an item that was not there |
| -5 | `Return stack full` | recursion too deep, or `>R` without `R>` in a loop |
| -6 | `Return stack empty` | `R>` without `>R` |
| -8 | `Dictionary full` | no room for a definition or an `ALLOT` |
| -10 | `Divide by zero` | `/`, `MOD`, `*/` and the other divisions by 0 |
| -11 | `Out of range` | a quotient or a conversion that does not fit |
| -13 | `name ?` | a word that is neither in the dictionary nor a number |
| -14 | `Compile only` | a word such as `IF` or `."` used outside a definition |
| -15 | `Can't FORGET that` | `FORGET` of a word in the ROM |
| -16 | `Name expected` | a defining word with no name after it |
| -19 | `Name too long` | a name of more than 31 characters |
| -21 | `Unsupported` | a nested `INCLUDE`, too many locals |
| -22 | `Control mismatch` | `IF` without `THEN`, `DO` without `LOOP`, and the like |
| -24 | `Bad number` | a number that cannot be converted |
| -28 | `BREAK` | the BREAK key |
| -37 | `I/O error` | a general input or output error, and `WRITE-LINE` while part of a record waits for `READ-LINE` |
| -38 | `File not found` | `INCLUDE` of a file that cannot be opened |
| -39 | `End of file` | a file ended before it should have |
| -42 | `Float divide by 0` | `F/` by zero |
| -43 | `Float out of range` | a float result beyond 9.999999999999999E126 |
| -44 | `Float stack full` | more than 16 floats |
| -45 | `Float stack empty` | a float word took a float that was not there |
| -46 | `Bad float argument` | a function outside its domain, such as `FSQRT` of a negative number |
| -258 | `File already open` | opening a second file while one is open |
| -300 | `Bad image` | `OLD` or `BLOAD` of a damaged file, or one from another ROM |
| -512-s | `I/O error s` | DockBus device status s (appendix \ref{dockbus-reference}) |

Any other code shows as `Error n`. In a file being included, the message
starts with the line number: `L12: FROB ?`.

# Key codes {#key-codes}

`KEY` gives these codes (from the TI-74's ROM; letters are small unless
SHIFT is held or UCL is on, and UCL is off when the TI-74 starts):

| Key | Code |
|------------------------------------|----------------------------------|
| letters, digits, punctuation, space | their ASCII codes, 32 to 126 |
| CTL with a letter | 1 to 26 |
| ENTER | 13 (0Dh) |
| RUN | 191 (BFh) |
| OFF, BREAK | 230, 231 (E6h, E7h) |
| up, down | 232, 233 (E8h, E9h) |
| SHIFT 9 | 229 (E5h) |
| DEL (SHIFT 7), INS (SHIFT 8) | 246, 247 (F6h, F7h) |
| MODE | 240 (F0h) |
| CLR | 250 (FAh) |
| left, right | 252, 254 (FCh, FEh) |
| +/- | 198 (C6h) |
| FN with a key | 128 to 191 |

SHIFT gives `!` `"` `#` `$` `&` `^` on 1 to 6, `<` on 0, `>` on the period,
`%` on the comma, `:` on the semicolon, `?` on +/-, `'` on SPACE, `=` on
ENTER, and `(` and `)` on the up and down arrows; CTL gives `|` `@` `` ` ``
`~` `_` `{` `}` `[` `]` on 1 to 9 and `\` on /. The codes above 127 count
as special keys for `EKEY>FKEY`. The display shows `\` as a yen sign,
and `~` (126) as a right arrow: that is the TI-74's character set.

BREAK stops a running program with code -28. So does OFF while a
program runs; at the Forth prompt, and while `KEY` or a full display
waits, OFF switches the TI-74 off, as at the BASIC prompt, and so does
the TI-74 by itself after about nine minutes without a key. Memory
survives, and ON brings Forth back with the dictionary as it was
(section \ref{leaving-forth-and-sharing-memory-with-basic}). This word
shows the code of each key pressed, until ENTER:

```forth
: KEYCODES ( -- )  BEGIN KEY DUP . 13 = UNTIL ;
```

# Capitals and small letters {#letter-case}

The TI-74 types small letters unless SHIFT is held or UCL is on (SHIFT
CLR), and UCL is off when it starts. This is where a letter's case
counts, and where it does not:

| What | Capitals or small letters |
|------------------------|----------------------------------------------|
| A word's name | the same: `dup`, `Dup` and `DUP` are one word, and a word defined as `square` is found as `SQUARE`. `FIND`, `'`, `[DEFINED]`, the words `MARKER` makes and the files `REQUIRE` remembers are looked up alike. `SEE` and `WORDS` show names in capitals, as the dictionary keeps them, and an unknown name is shown as it was typed (`frob ?`) |
| A number | the same: `HEX ff`, `$ff` and `$FF` are all 255, and `1e3` is `1E3` |
| `RUN "forth"` at BASIC's prompt | the same |
| A character | different: `CHAR a` and `'a'` are 97, `CHAR A` 65, and `KEY` gives the code of the key as typed |
| Text | kept as typed: `S"`, `C"`, `."` and `.(` keep the case of their text, and `COMPARE` and `SEARCH` compare letter for letter, as Forth-2012 has them: `S" abc" S" ABC" COMPARE` gives 1 |
| `ENVIRONMENT?` | different: it knows its queries in capitals, as Forth-2012 writes them, and `S" /pad"` is not one |
| A file's name on a HEXTIr or a BackPack | the same: both look names up as FAT does, whatever their case, so `INCLUDE 100.hello` loads `HELLO` |
| A command to a HEXTIr or a BackPack | the same: the HEXTIr reads its commands in either case, and the BackPack puts each command line, and each name it opens, into small letters before its card sees it, so a computer may show the files it makes in small letters |
| A pattern for a HEXTIr's catalogue | different: the HEXTIr compares it letter for letter with the names as the card keeps them, so the catalogue `100.$*.TXT`, and `DOS`'s `DIR *.TXT`, may miss a file that a computer named `notes.txt` |
| The libraries and applications | the same wherever a person types to them: menus, Y/N questions and games, text to search for, locators, ADIF tags and calls, assembler source outside quotes. The libraries guide lists them, and the places where text keeps its case |

To compare text whatever its case, put both into capitals first, as
`UPPER` does in section \ref{working-with-strings}; or, for one letter,
`32 OR` makes it small, as in `YES?` in section \ref{the-keyboard}.

# DockBus reference {#dockbus-reference}

## Commands

| Command | Meaning |
|---------:|------------------------------------------------|
| 0 | open (sent by `OPEN-FILE`) |
| 1 | close (sent by `CLOSE-FILE`) |
| 2 | delete the open file |
| 3 | read a record (sent by `READ-LINE`) |
| 4 | write a record (sent by `WRITE-LINE`) |
| 5 | restore: go back to the first record |
| 6 | delete the file named in the data |
| 7 | return status |
| 8, 9, 10 | service request enable, disable, poll |
| 11 | master |
| 12 | verify |
| 13 | format the medium |
| 14 | read the catalog |
| 15 | set options |
| 16 | transmit a break |
| 80--239 | the device's own commands |

## Status codes

| Status | Meaning |
|---------:|------------------------------------------------|
| 0 | success |
| 1 | bad option, or a spec that names no device |
| 2 | bad attribute: the device cannot open in that mode |
| 3 | file not found |
| 4 | file not open |
| 5 | file already open |
| 7 | end of file |
| 8 | record too long |
| 13 | command not supported |
| 255 | no answer: the device is not there |

A file word's ior is -(512 + status).

## The return status byte

| Bits | Meaning |
|---------:|------------------------------------------------|
| 7 | end of file |
| 4 | a file is open |
| 3--2 | device type: 0 display (a printer), 1 storage (a drive), 2 data communications (a port) |
| 1--0 | the mode the file is open in |

## Open modes

The access method chooses the attribute byte sent with the open command:

| Access method | Attribute | Mode |
|---------------|----------:|------|
| `R/O` (0) | 40h | input |
| `W/O` (1) | 80h | output |
| `R/W` (2) | C0h | update |
| 3 | 00h | append |

The open command's data is the record length wanted (128), the attribute
byte, and the text of the spec after the period. The device answers with
the record length it will use, which Forth74 keeps (up to the 128 bytes of
its buffer), and the record position.

## The peripheral access block

Forth74 builds each request in a peripheral access block (PAB) laid out as
TI's *Intelligent Peripheral Bus* specification (revision 3.2, section 5)
describes, and hands it to the operating system's input/output routine at
F045h, the routine BASIC's `OPEN`, `INPUT #`, `PRINT #` and `CLOSE` use.
Its fields, low byte first where they are two bytes long:

| Field | Holds |
|----------|----------------------------------------------|
| PT-0 | the device number |
| PT-1 | the command |
| PT-2 | the logical unit (1) |
| PT-3, 4 | the record number |
| PT-5, 6 | the buffer length |
| PT-7, 8 | the data length |
| PT-9 | the status the device returns |
| PT-10, 11 | the buffer address |

# Memory map and limits {#memory-map-and-limits}

## Forth74's RAM

| Address | Holds |
|--------------|------------------------------------------|
| 2200h--2211h | the system block: the "F74" mark, the checksum, the ROM's id, `HERE`, `LATEST`, `BASE`, `DWELL`, `PRECISION` |
| 2212h--39EFh | your dictionary (6110 bytes) |
| 39F0h--3A1Fh | the floating-point work area |
| 3A20h--3ABFh | the float stack, 16 floats of 10 bytes |
| 3AC0h--3E7Fh | variables, the operating system's register save area, the keyboard buffer, the `WORD` buffer, the `SAVE` and `OLD` buffer, the number picture, `PAD`, two `S"` buffers, the file line buffer, the PAB and the record buffer |
| 3E80h--3EFFh | the data stack |
| 3F00h--3FFFh | the return stack, and the locals |

Everything from 3AC0h up is set up again each time Forth is entered; the
dictionary and the system block are kept, and checked with the checksum.

## Limits

| | |
|------------------------|----------------------------------------|
| Data stack | 64 cells |
| Return stack | 128 cells |
| Float stack | 16 floats |
| Dictionary | 6110 bytes after a cold start |
| Name of a word | 31 characters |
| Keyboard line | 80 characters |
| Line of a source file | 128 characters |
| Record | 128 characters, or the device's own record length if shorter |
| Spec | 125 characters (19 for a file that `INCLUDE` has to reopen) |
| `S"` string, `WORD` string | 80 characters |
| `PAD` | 84 bytes |
| Number picture | 70 characters |
| Locals | 16 in a definition, with names of 72 bytes in all |
| `BASE` | 2 to 36 |
| `PRECISION` | 1 to 16 digits |
| Floats | 16 digits, 1E-128 to 9.999999999999999E126 |
| Open files | one |

# Forth-2012 {#forth-2012}

## Word sets

| Word set | In Forth74 |
|------------------------------|------------------------------------------|
| Core, Core extensions | all |
| Double, Double extensions | all |
| Exception, Exception extensions | all |
| Floating-Point, extensions | all but the IEEE binary words (`SF@` `DF@` `SFLOATS` and their kind) |
| Locals | `{:` and `(LOCAL)`; not the obsolescent `LOCALS|` |
| Facility, extensions | all but `TIME&DATE` and the `K-` key constants |
| File, extensions | the line-oriented words, with `R/W`; `INCLUDE INCLUDED REQUIRE REQUIRED FILE-STATUS FLUSH-FILE BIN S\"` |
| String | all but `REPLACES SUBSTITUTE UNESCAPE` |
| Programming-Tools, extensions | all but `;CODE ASSEMBLER EDITOR` (`CODE` takes bytes) |
| Block, Memory-Allocation, Search-Order, Extended-Character | not included (only `FORTH-WORDLIST`) |

Left out, and why: blocks, since the drive holds files and `INCLUDE` does
their job; `ALLOCATE` and the search order, since 8 KB of RAM is well
served by `ALLOT` and one word list; the IEEE binary float formats, since
the floats are decimal; the byte-stream and positioning file words such as
`READ-FILE` and `FILE-POSITION`, since the operating system's files are
records read in order; `DELETE-FILE` and `RENAME-FILE`, since `DOCKBUS` can
send a drive its delete command; `TIME&DATE`, since the TI-74 has no clock
(`examples/CLOCK` defines it for the HEXTIr's clock); and multitasking.

Beyond the standard, Forth74 has `DWELL`, `MCALL`, `MREGS`, `BSAVE`,
`BLOAD`, `DOCKBUS`, `P@`, `P!`, `SAVE`, `OLD`, `COLD`, `NUMBER?`,
`LATEST`, `DP`, `DP0`, `S0`, `R0`, `SP@`, `SP!`, `RP@`, `RP!`, `-ROT`,
`2+`, `2-`, `U2/`, `UD.`, `NOOP`, `PI`, `FPICK`, `F0>`, `F=`, `F>`, `F.S`,
`INTERPRET`, `TIB`, `END-CODE` and `NEXT,`.

## Environmental queries

`ENVIRONMENT?` answers `/COUNTED-STRING` 255, `/HOLD` 70, `/PAD` 84,
`ADDRESS-UNIT-BITS` 8, `FLOORED` false, `MAX-CHAR` 255, `MAX-N` 32767,
`MAX-U` 65535, `MAX-D`, `MAX-UD`, `RETURN-STACK-CELLS` 128, `STACK-CELLS`
64, `#LOCALS` 16, `FLOATING-STACK` 16, `MAX-FLOAT` (on the float stack),
and `FLOATING` (true). `FLOATING-EXT` gives false, since the IEEE binary
words of that word set are missing. Any other query gives false too.

## Implementation-defined options

| Option | In Forth74 |
|------------------------------|------------------------------------------|
| Cell, character, address unit | 16 bits, 8 bits, 8 bits |
| Alignment | none needed; `ALIGN` and `ALIGNED` do nothing |
| Byte order of a cell | high byte first |
| Division | symmetric (`/`, `MOD`, `*/`); floored with `FM/MOD` |
| Character set | ASCII; other codes show whatever shape the display has for them |
| Case of names | not significant |
| Number prefixes | `$` `#` `%`, and `'c'` |
| Double numbers | a point at the end only |
| Float literals | need an `E`, and `BASE` decimal |
| Float format | decimal, 16 digits, exponent -128 to +126; rounding to nearest, ties to even |
| `PAD`, picture, `WORD` buffer | 84, 70 and 80 bytes; no system word uses `PAD` |
| Input line | 80 characters from the keyboard, 128 from a file |
| `S"` when interpreting | two buffers used in turn |
| Longest name | 31 characters |
| Exception codes shown as text | listed in appendix \ref{error-messages} |
| Stack overflow and underflow | checked, and reported as errors |
| Files | one open at a time; fileid 1; records of up to 128 characters |

# Performance and accuracy {#performance-and-accuracy}

## Speed

Timings in emulated processor cycles, converted at 2 MHz, the TI-74's
4 MHz crystal divided by two. The TI-74 also slows its reads of the
cartridge, by an amount its control register sets: a timing loop took
5.3 times as long on a TI-74 as these figures give (appendix
\ref{hardware-bring-up}), so expect about that on yours:

| Benchmark | Cycles | At 2 MHz |
|-----------|-------:|---------:|
| `10000 0 DO LOOP` | 2.11 M | 1.1 s |
| `10000 0 DO I DROP LOOP` | 6.37 M | 3.2 s |
| Sieve, 4096 flags | 25.0 M | 12.5 s |
| Recursive `20 FIB` | 35.9 M | 18 s |
| `INCLUDE` the 174-test core suite | 33.6 M | 17 s |

That is roughly ten times faster than TI-74 BASIC for integer loops, if
the cartridge is read at full speed; *Forth74 Libraries and
Applications* compares the two on fourteen benchmarks, and shows how
slow reads of the cartridge would narrow the gap.

## Floating point

Each word with 16-digit operands:

| Word | ms | Word | ms |
|------|---:|------|---:|
| `F+` | 1.3 | `D>F` `F>D` | 3.1 |
| `F-` | 1.6 | `>FLOAT` (15 digits) | 4.7 |
| `F*` | 8.0 | `FSQRT` | 19 |
| `F/` | 13.5 | `F**` (2.5^0.7^) | 213 |

`F*` is quicker when an operand has fewer digits.

The functions were checked against the mpmath library over 60 random
arguments for each line. Errors are in units of the 16th significant digit
of the exact result, where 0.5 is the best possible:

| Function | Arguments | Worst | Mean | ms |
|----------|-----------|------:|-----:|---:|
| `FSIN` | -10 to 10 | 0.94 | 0.33 | 112 |
| `FSIN` | -10^5^ to 10^5^ | 1.21 | 0.37 | 114 |
| `FSIN` | 10^6^ to 10^127^ | 1.30 | 0.47 | 167 |
| `FSIN` | nearest a multiple of pi/2, to 10^126^ | 1.27 | 0.43 | 170 |
| `FCOS` | -10 to 10 | 1.25 | 0.31 | 117 |
| `FTAN` | -1.5 to 1.5 | 2.58 | 0.45 | 140 |
| `FATAN` | -3 to 3 | 1.30 | 0.43 | 99 |
| `FASIN` `FACOS` | -1 to 1 | 1.86 | 0.49 | 143 |
| `FEXP` | -290 to 290 | 2.50 | 0.40 | 124 |
| `FEXPM1` | -3 to 3 | 3.24 | 0.45 | 105 |
| `FALOG` | -20 to 20 | 3.87 | 0.90 | 129 |
| `FLN` | 10^-30^ to 10^30^ | 0.49 | 0.25 | 134 |
| `FLN` | 0.7 to 1.3 | 1.63 | 0.42 | 127 |
| `FLOG` | 10^-30^ to 10^30^ | 1.82 | 0.31 | 130 |
| `FLNP1` | -0.9 to 3 | 5.45 | 1.27 | 123 |
| `FSQRT` | 10^-50^ to 10^50^ | 0.50 | 0.24 | 19 |
| `FSINH` `FCOSH` `FTANH` | -10 to 10 | 3.98 | 0.75 | 141 |
| `FSINH` `FCOSH` | ±(10 to 293) | 2.87 | 0.75 | 129 |
| `FASINH` `FACOSH` | to 100 | 0.81 | 0.28 | 188 |
| `FATANH` | -0.99 to 0.99 | 4.73 | 1.21 | 154 |
| `F**` | x 10^-3^ to 10^3^, y -5 to 5 | 50 | | |
| `F**` | whole y below 0, results 10^-128^ to 10^-60^ | 469 | | |

`F**` with a whole exponent up to 1024 multiplies, and its error grows
with the exponent: about 13 good digits for exponents in the hundreds.
Otherwise it works out e^y\ ln\ x^, whose error grows with y ln x, so it is
good to about 14 digits. Its two lines are the worst of 660 arguments
each. At the default `PRECISION` of 10, none of this shows.

# How Forth74 works {#how-forth74-works}

## Threading

The code is direct-threaded. A colon definition's code field is a branch
to the colon interpreter, followed by a list of 16-bit code field
addresses; code words are plain machine code. NEXT, the inner interpreter,
is 9 instructions, 77 cycles.

## Registers

The instruction pointer is r4:r5, the current word r6:r7, the data stack
pointer r8:r9, the top of the data stack r10:r11 and the return stack
pointer r12:r13; r14 to r31 are scratch, and the processor's stack starts at
r32. Around every operating system call, Forth copies r4 to r19 to RAM and
keeps anything else it needs in RAM, so nothing depends on exactly which
registers the operating system uses.

## The dictionary

Each header is a link (2 bytes), a count byte (bit 7 immediate, bit 6
hidden, bit 5 file marker, bits 0 to 4 the length) and the name, followed
by the code field. Your words are found by following the links. The ROM's
words are found through a 64-bucket hash table that the assembler builds
(bucket = (2 × first character + last character + length) AND 63), so a
lookup checks a handful of names instead of 372.

## Floating point

A float is 10 bytes: a sign byte, an exponent byte (excess 128, with 0
meaning the number is 0) and 16 packed BCD digits. The engine unpacks its
operands into two 18-digit accumulators, with two guard digits and a sticky
byte that remembers anything lost further down, works with the processor's
decimal add and subtract, and rounds once at the end. Multiplication takes
the multiplier two digits at a time; division and square root find one
digit at a time. The engine never calls the operating system.

The functions reduce the argument to a small interval and evaluate a short
polynomial there, with Horner's rule in machine code. The coefficients are
Chebyshev fits made with mpmath; small tables hold atan(k/10), e^k/10^,
10^k/10^ and logarithms in steps of 1/16. Constants that do not fit in 16
digits come in two parts, so the reductions lose nothing (the method of
Cody and Waite). Trigonometric arguments of 10^6^ and more are reduced the
Payne--Hanek way: the argument's 16 digits are multiplied by 161 stored
digits of 2/pi, keeping just the two integer digits that matter and 34
fraction digits.

## Locals

While a definition with `{:` is compiled, the names wait in the `SAVE`/`OLD`
buffer and the interpreter looks there first. At run time `LOCALS` builds a
frame on the return stack and the locals are reached through a frame
pointer, so they work inside `DO` loops. `;`, `EXIT` and `DOES>` take the
frame away, and `CATCH` restores the frame pointer.

## The cartridge

The cartridge header follows the layout of TI's own cartridges: signature
bytes A5h 5Ah, a keyword table that the operating system walks, and a
single machine-code keyword, `FORTH`. The operating system enters it from
its keyword dispatcher when `RUN "FORTH"` is typed, and Forth leaves
through operating system function 16h, as Learn PASCAL does. The ROM's id,
kept in the system block, is a hash of the ROM image itself, so a dictionary
made by a different build is never trusted.

# Building and testing {#building-and-testing}

Everything needed to build the cartridge is in the repository's `tools`
folder, and only Python 3 is required; the floating-point tests also need
mpmath.

```text
python3 tools/build.py      # metacompile, assemble, pad, CRC -> build/forth74.bin
python3 tests/run_all.py    # build and run every test (a few minutes)
python3 tests/session.py '2 3 + .' 'WORDS'    # type lines at the emulated TI-74
python3 docs/build_docs.py  # this manual, the tutorial and the card
python3 docs/build_site.py  # the website, from the same sources
```

The tests include a cross-check of the assembler against MAME's opcode
tables, the processor core against hand-computed results, 174 core word
tests, 54 system scenarios (start-up, errors, the keyboard, files,
DockBus devices, machine code, switching off), several hundred random
arithmetic checks per run, about
7 300 random floating-point checks per run against Python's `decimal`
module, every function against mpmath, every example program with scripted
keys, and Gerry Jackson's Forth-2012 test suite when it is given.

The emulator, `tools/tms7emu.py`, is a full TMS70C46 core transcribed from
MAME, with the TI-74's operating system modelled at the level the cartridge
uses. It is deliberately hostile: every operating system call scrambles the
registers the cartridge must not rely on, and any write the cartridge makes
outside its own RAM is reported.

With copies of TI's two ROMs, the same tests run under the real
operating system: `tools/ti74sys.py` models the whole TI-74 (the
TMS70C46's timer, interrupts and ports, the display controller, the
keyboard matrix, the banked ROM, the power latch and the DockBus wires)
and runs TI's code on it. Set `TI74_ROMS` to the folder that holds the
images and `FORTH74_REAL=1`; `RUN "FORTH"` is then typed at the BASIC
prompt and every key goes in through the keyboard matrix. The images
are TI's and are not in the repository. `emulator/ti74emu.py` is the
same machine as a program to use, in a browser window.

# Hardware bring-up {#hardware-bring-up}

Since version 2.1.2 Forth74 is tested under TI's own ROMs as well as
under the model: every test and every example in this manual runs on an
emulated TI-74 executing the real operating system (`FORTH74_REAL=1`,
appendix \ref{building-and-testing}), which settled the keyboard, the
display, the line editor, the keyword table and switching off.

Since December 2026 it has run on a TI-74, with a Soigeneris COMBO
cartridge and the Universal BackPack Drive. There it starts and runs, its speed
has been measured, and the file words work with the BackPack: `INCLUDE`,
`SAVE` and `OLD`, and `WRITE-LINE` and `READ-LINE` with records of 0,
127 and 128 characters. `RTC` reads the drive's clock and sets it,
though that drive's clock does not run, whether the TI-74 or the
drive's own console sets it. `DOS` met the drive's rule that a file is
opened only by its bare 8.3 name; the `DOS` of 2.3.4a follows it, and
has yet to be tried on the TI-74. These parts still rest on emulation:

1. Timing, beyond one measurement. `100 TICKS` (item 14 below) took 55
   seconds on the TI-74 against 10.5 under the emulator: code in the
   cartridge runs about 5.3 times slower than the emulator counts, as
   the TI-74 slows its reads of the cartridge and system ROM (its control
   register P24 is 38h). `MS` and `DWELL` are set for that; the other
   timings in this manual are the emulator's.
2. DockBus devices other than the BackPack: the HEXTIr, printers and
   serial ports. The file words go through the operating system's own
   PAB executor, which the tests run against device models at the level
   of the bus wires.
3. The libraries, applications and examples, few of which have yet run
   on a TI-74.

## Checklist

1. Optionally, try the cartridge in MAME first: with your own TI-74 ROM
   dumps installed, `mame ti74 -cart build/forth74.bin`. MAME has no DockBus,
   so the file words cannot be tried there.
2. Burn `build/forth74.bin` (32 KB at 4000h--BFFFh), or put it in a bank
   of a Soigeneris cart (section \ref{putting-it-on-a-soigeneris-cartridge}),
   and check the programmer's read-back of the chip against the file
   before relying on it.
3. At the BASIC prompt type `RUN "FORTH"`. Expect
   `Forth74 2.3.5 cold 6110 free`.
4. Press 2. The banner should clear and the editor show `2` with the cursor
   after it. Finish `2 3 + .` and press ENTER: expect `5`.
5. `: T 10 0 DO I . CR LOOP ; T`: each line should hold about a second
   (`DWELL` is set for the TI-74's speed). Run `T` again and press
   BREAK part-way: expect `BREAK`.
6. `WORDS` lists the dictionary (BREAK stops it).
7. `2E0 FSQRT F.` should show `1.414213562`. Then
   `HEX CREATE MUL8 6C C, 0A C, DECIMAL` and
   `200 MREGS C! 150 MREGS 1+ C! MUL8 MCALL MREGS @ .` should show `30000`.
8. `BYE` should return to BASIC, where `LIST` lists nothing (no `E14`).
   Define a word, `BYE`, and `RUN "FORTH"` again: expect `warm` and the
   word still there.
9. Press OFF at the Forth prompt: the TI-74 switches off. Switch it on:
   Forth should come back by itself, with `warm` and the dictionary as
   it was. Then `BYE`, OFF at the BASIC prompt and ON: the TI-74 should
   come back in BASIC.
10. With a drive: copy `examples/HELLO` to the SD card as `HELLO` and
    `INCLUDE 100.HELLO`. Then `SAVE 100.WORK`, `COLD`, `OLD 100.WORK`, and
    check that your words are back. `INCLUDE 100.LOG` tries the
    close-and-reopen.
11. On a file you can lose: `INCLUDE 100.QSOLOG`, log two contacts with
    `QSO`, leave with `BYE`, come back and `LIST`: both should be there.
    Then write records of 0, 127 and 128 characters with `WRITE-LINE`
    and read them back into a buffer of 129: expect those three lengths,
    and no empty line after the 128.
12. With a serial port and a terminal on a computer at 9600 8N1, type the
    lines below. The first two should show 0, and `Hello` should appear on
    the terminal. Type a line on the terminal before the third, which should
    show it; the last closes the port.

```text
S" 20.B=9600,D=8,P=N,S=1,T=C" R/W OPEN-FILE . DROP
S" Hello" 1 WRITE-LINE .
PAD 80 1 READ-LINE . . PAD SWAP TYPE
1 CLOSE-FILE .
```

13. With a loopback plug on the port instead (its send and receive pins
    joined), what `WRITE-LINE` sends should come back through
    `READ-LINE`, turn and turn about. After reading only part of a line
    (`PAD 2 1 READ-LINE`), `WRITE-LINE` should give -37 until the rest
    has been read.
14. Time `100 TICKS` from chapter 11 of the cartridge developer's guide
    with a watch and report it (10.5 s under the emulator, 55 s on the
    first TI-74 timed): it tells how much P24 slows the cartridge, and so
    how to scale every timing in this manual.

The assembler listing, `build/forth74.lst`, maps every address in the ROM
to its source line.

# A history of Forth {#a-history-of-forth}

Forth is one of the oldest programming languages still in daily use, and
one of the few that began as one programmer's working tools rather than
as a committee's design or a research project. Much of what Forth74 is on
the TI-74 (the stack, the dictionary, words compiled as they are typed, a
whole system in 32 KB) comes straight from that history. This appendix
tells it, with examples of the work Forth has done, then and now. Dates
and figures come from the sources listed at the end, chiefly the accounts
written by Forth's inventor and by the company he co-founded.

## A toolkit for one programmer, 1958 to 1970

Charles H. Moore, known as Chuck, wrote the first piece of what became
Forth in 1958, as an MIT student working part-time at the Smithsonian
Astrophysical Observatory at Harvard. His job was to predict the orbits
of satellites on an IBM 704, the job `SATTRACK` does on the TI-74.
Instead of compiling his program again for every change, he wrote a
small interpreter that read its orders from punched cards. Its first
words were `WORD`, `NUMBER`, `INTERPRET` and `ABORT`, and `WORD`, which
takes the next word from the input, is in every standard Forth since,
Forth74 included:

```session fresh
BL WORD FORTH COUNT TYPE  → FORTH
```

In 1961 Moore went to Stanford, working part-time at the Stanford Linear
Accelerator Center, and there wrote CURVE (1964), a data-fitting program
in Algol driven by a larger version of his interpreter. It kept its
numbers on a push-down stack and brought in `IF`, `ELSE`, `THEN` and the
colon definition. As a freelance programmer around New York from 1965 he
met minicomputers and teletypes, and with them `KEY`, `EMIT` and `TYPE`;
a time-sharing version written for Realtime Systems gave the system its
`ok` prompt.

At Mohasco Industries in Amsterdam, New York, from 1968, Moore moved the
interpreter to a 16-bit minicomputer and used an IBM 1130 for graphics.
On the 1130 it gained a dictionary of compiled words, a return stack and
disk blocks of 1024 bytes: the parts of a Forth system as it has been
known since. Moore meant it as software for the fourth generation of
computers and called it FOURTH, but the 1130 allowed names of only five
characters, and so it became FORTH, written in capitals until the late
1970s. When a Univac 1108 project of Mohasco's was cancelled in 1970,
Moore wrote the first paper on Forth.

## A radio telescope, 1971 to 1973

In 1971 Moore joined the National Radio Astronomy Observatory (NRAO),
and programmed a Honeywell 316 minicomputer for its 36-foot (11 m) radio
telescope on Kitt Peak in Arizona: the first complete Forth that stood
on its own, with no operating system beneath it. Threaded code took
shape there, a compiled word being a list of the addresses of other
words, run by a tiny inner interpreter; Forth74 works the same way
(appendix \ref{how-forth74-works}). So did the fixed-point arithmetic
words, and `DOES>`, which lets a word make words of its own kind:

```session
: COUNTER ( "name" -- )  CREATE 0 , DOES> DUP 1 SWAP +! @ ;
COUNTER HITS
HITS . HITS . HITS .     → 1 2 3
```

Edward K. Conklin, who led NRAO's Tucson division, brought in Elizabeth
Rather to look after the system. She became the second Forth programmer,
and in 1972 wrote its first manual. In 1973 Moore and Rather moved the
telescope's system to a single PDP-11, with a Forth for several users
at once. Observatories took Forth up widely, among them Steward
Observatory, Cerro Tololo, the Royal Greenwich Observatory and Utrecht;
at Jodrell Bank a Ferranti computer was redesigned to suit it. In 1976
the International Astronomical Union adopted Forth as a standard
language.

## FORTH, Inc. and the minicomputers, 1973 to 1982

When NRAO would not take Forth on as its own, Moore, Rather and Conklin
founded FORTH, Inc. in 1973 to sell it. Through the 1970s the company
wrote Forths for most of the minicomputers of the day, for several users
at a time; Moore alone brought Forth up on eighteen processors, in about
two weeks each. In 1976 RCA asked for a Forth for its CDP1802
microprocessor, and microFORTH, designed chiefly by Dean Sanderson,
went on to the 8080, the 6800 and the Z80. polyFORTH, the company's
system for several users, served up to sixteen of them on a single PC
by 1984.

Forth's users were mostly people with machinery to control and data to
gather, on computers too small for anything heavier:

- In 1974 a transaction system for Vernon Graphics served 32 terminals
  and a 300 MB database.
- In the early 1980s Forth ran Lockheed's 750-ton stretch press, which
  formed wing panels for the C-5B transport.
- King Khaled International Airport at Riyadh was run by about 500
  networked processors programmed in Forth.
- FedEx's couriers and agents, some 50 000 of them, carried hand-held
  package trackers programmed in Forth.

Moore left FORTH, Inc. in 1982 to design processors.

## Everybody's Forth, 1978 to 1990

In 1978 Bill Ragsdale asked FORTH, Inc. for a Forth for the 6502 and was
turned down. With Kim Harris, John James, David Boulton, Dave Bengel,
Tom Olsen and Dave Wyland he founded the Forth Interest Group (FIG)
instead, and FIG published a model Forth, fig-Forth, as listings that
anyone could type in and adapt. Within a few years it had been carried
to nearly every microprocessor. FIG's journal, *Forth Dimensions*, and
its annual FORML conference, from 1980, kept the community talking.
BYTE magazine gave its August 1980 issue to Forth and made many converts;
by then Atari was using it, among other places in its division for
coin-operated games. Leo Brodie, a technical writer at FORTH, Inc.,
wrote *Starting Forth* (1981), the book a generation learned the
language from, and *Thinking Forth* (1984), on designing programs in it;
both can be read free today.

Forth suited the small, slow home computers of the 1980s:

- The Jupiter Ace, a British home computer that went on sale on 22
  September 1982 at £89.95, had Forth in its ROM where its rivals had
  BASIC. Its designers, Richard Altwasser and Steven Vickers, came from
  the team behind the ZX Spectrum; both had discovered Forth, they said,
  in the same issue of BYTE. About 5000 were sold.
- In 1983 Texas Instruments gave its user groups TI Forth, a fig-Forth
  for the TI-99/4A: unfinished, but the starting point of the 99/4A's
  Forths for decades after.
- Forth was the first resident software on Intel's new 8086 in 1978,
  and MacForth, from Don Colburn's Creative Solutions, was the first
  system for developing programs on the Macintosh itself, in 1984.
- Electronic Arts published several games written in Forth: *Adventure
  Construction Set* (1984), and *Amnesia*, *Lords of Conquest* and the
  space exploration game *Starflight* (all 1986).
- Rockwell made single-chip microcomputers, the R65F11 and R65F12, with
  a Forth kernel in their ROM.
- The Canon Cat (1987), Jef Raskin's computer for working with text,
  ran a system written in Forth, and a user who unlocked it could
  program the Cat in Forth or in 68000 machine code.

Pocket computers had Forth too. In 1984 Hewlett-Packard sold a
FORTH/Assembler ROM for its HP-71B: 48 KB in a plug-in module, a Forth
with an assembler for the machine's own processor, much as Forth74 is
for the TI-74, and HP's HP-41 Translator Pac for the same machine
carried a similar Forth. HP's later calculators went further. RPL, the
language of the HP-28C and of the HP-48 and its successors, joins
Forth's threaded interpretation to ideas from Lisp, and its name stands
for Reverse Polish Lisp; it appeared in 1986, and lasted until the last
calculator to use it, the HP 50g, was discontinued in 2015.

## Standards

As Forth spread, its dialects drifted apart, and its users set out to
agree on one. A meeting at Utrecht in 1977 produced a preliminary
standard, meetings on Catalina Island in 1978 and 1979 produced
Forth-79, and revisions in 1982 led to Forth-83. Forth-83 changed a true
flag from 1 to -1, all bits set, so that `AND`, `OR` and `XOR` combine
flags as they combine bit masks, and a flag can pick a value out:

```session fresh
2 2 = .                  → -1
2 2 = 7 AND .            → 7
```

The change left many programs to be revised, and showed how much a
common standard mattered. Committee X3J14 began an American national
standard in 1987, with Elizabeth Rather in the chair, and ANS Forth
appeared in 1994 as ANSI X3.215-1994. It left the size of a cell, and
whether division rounds down or towards zero, to each system, so that
the same standard served 16-bit and 32-bit machines alike, and it became
the international standard ISO/IEC 15145:1997. The Forth 200x committee,
which meets each year at the EuroForth conference, carried it forward
into Forth-2012, published on 10 November 2014, and goes on working on
its successor, openly, at forth-standard.org. Forth74 follows
Forth-2012, as appendix \ref{forth-2012} describes.

## Forth in silicon

Forth's machine, two stacks and a few dozen primitive words, is simple
enough to build in hardware, and from the 1980s Moore did just that. He
formed Novix in 1983, and its NC4000 (soon renamed the NC4016), released
in June 1985, carried out Forth's primitives directly, up to ten million
instructions a second at 7.5 MHz. Harris Semiconductor took the design
on in 1988 and sold it, improved, as the RTX2000; the radiation-hardened
RTX2010, made later by Intersil, became a favourite processor for
instruments in space. The Applied Physics Laboratory of Johns Hopkins
University made a Forth processor of its own, the SC-32, which flew on
the Hopkins Ultraviolet Telescope in 1990.

Moore went on to design ever smaller and thriftier chips with a CAD
system of his own, OKAD, and in 1998 devised colorForth, a Forth in
which the colour of a word on the screen says what is to be done with
it. In 2009 he co-founded GreenArrays, whose GA144 puts 144 small Forth
computers on one chip. It has no clock: each computer runs only when it
has work, and costs almost no power while it waits.

## Forth in space

Forth went to space early and often: it fitted small, slow,
radiation-hardened computers, and let engineers test their hardware
interactively. A flight of the Space Shuttle Columbia in 1990 carried
three astronomy payloads programmed in Forth; McDonnell Douglas used
polyFORTH for its electrophoresis experiments in space, and a Spacelab
experiment flew with it in 1992. The RTX2010 ran instruments and
controllers on many missions, among them the Advanced Composition
Explorer, NEAR Shoemaker, TIMED, the Deep Impact comet probe and ESA's
Rosetta. Its best-known flight ended on 12 November 2014, when Rosetta's
lander, Philae, came down on comet 67P/Churyumov–Gerasimenko, ten years
and eight months after leaving Earth: two 8 MHz RTX2010 processors in
its command and data management system, running Forth, controlled the
landing.

## Forth in firmware

At Sun Microsystems in the late 1980s Mitch Bradley built OpenBoot, the
firmware that starts Sun's SPARC workstations, out of his own Forth,
Forthmacs. It became a standard, IEEE 1275-1994, as Open Firmware: a
Forth in the boot ROM, to which each plug-in card brings its own driver,
written in a portable Forth byte code called FCode, so that one card
works in machines with different processors. Apple's PowerPC Macintoshes
started with Open Firmware until Apple moved to Intel processors, and
IBM's POWER servers and the One Laptop per Child project's XO-1 used it
too; in 2006 Bradley's company, FirmWorks, released its Open Firmware as
open source. FreeBSD's boot loader was scripted in Forth, with John
Sadler's Ficl interpreter, for nearly twenty years, until Lua became the
default in FreeBSD 12.0 in 2018; the Forth version is still offered.

## Forth today

Forth is a niche language now, but a lively one.

- **Systems.** Commercial Forths such as FORTH, Inc.'s SwiftForth and
  VFX Forth compile to machine code, and are sold and supported. GNU's
  Gforth, begun by Bernd Paysan and Anton Ertl in 1992, reached version
  1.0 in the autumn of 2026.
- **Microcontrollers**, the busiest corner of the Forth world.
  Mecrisp-Stellaris, by Matthias Koch (2013), runs on ARM Cortex-M chips;
  zeptoforth, by Travis Bemann, runs on Cortex-M chips including the
  Raspberry Pi Pico's RP2040 and RP2350, with a multitasking real-time
  kernel; FlashForth runs on PIC and AVR chips, AmForth on AVR, and Brad
  Nelson's ESP32forth on the ESP32. They work as Moore's systems did: the
  whole Forth is on the chip, and is programmed interactively from a
  terminal, with no compiler on another computer.
- **Old machines.** TurboForth, by Mark Wills, and fbForth, by Lee
  Stewart, put Forth on cartridges for the TI-99/4A; Forth74 does the
  same for the TI-74. The source of Moore's original Forth for the IBM
  1130 has been recovered, and work began in 2018 to run it again on a
  restored or emulated 1130.
- **Survival.** Collapse OS, by Virgil Dupras (2019), is a Forth meant to
  keep microcontrollers programmable on scavenged 8-bit hardware should
  the supply of new computers fail; Dusk OS (2022) is its 32-bit
  sibling.
- **Descendants.** Forth's ideas live on in other stack languages:
  Factor and Joy, HP's RPL, and the Script of Bitcoin's transactions, a
  Forth-like language left deliberately without loops.
- **Community.** EuroForth has met every year since 1985, for the 42nd
  time in 2026, and the Forth 200x committee meets with it.

## Forth at work: a timeline

| Year | Where | Forth's work |
|------|------------------------------|-------------------------------------------|
| 1958 | Smithsonian Astrophysical Observatory | Moore's card interpreter, for satellite orbits |
| 1971 | NRAO, Kitt Peak | a radio telescope's control and data |
| 1974 | Vernon Graphics | 32 terminals and a 300 MB database |
| 1976 | International Astronomical Union | adopted as a standard language |
| 1976 | RCA CDP1802 | microFORTH, Forth on a microprocessor |
| 1978 | Forth Interest Group | fig-Forth, a model for every micro |
| 1980 | BYTE, August | the Forth issue |
| 1982 | Jupiter Ace | Forth in ROM instead of BASIC |
| 1983 | TI-99/4A | TI Forth |
| 1984 | HP-71B | the FORTH/Assembler ROM |
| 1984 | Macintosh | MacForth |
| 1980s | Riyadh | an airport's 500 processors |
| 1980s | FedEx | hand-held package trackers |
| 1985 | Novix NC4000 | a processor that runs Forth |
| 1986 | Electronic Arts | *Starflight* |
| 1987 | Canon Cat | its whole system |
| 1988 | Harris RTX2000 | a Forth processor for real-time control |
| 1989 | Sun SPARCstations | OpenBoot, later Open Firmware |
| 1990 | Space Shuttle Columbia | three astronomy payloads |
| 1994 | ANSI | ANS Forth, X3.215-1994 |
| 1999 | FreeBSD 3.1 | the boot loader's scripts |
| 2007 | OLPC XO-1 | Open Firmware |
| 2011 | GreenArrays GA144 | 144 Forth computers on one chip |
| 2013 | ARM Cortex-M | Mecrisp-Stellaris |
| 2014 | Comet 67P | Philae's landing |
| 2014 | Forth 200x | the Forth-2012 standard |
| 2019 | Collapse OS | Forth for a world without new computers |
| 2026 | GNU | Gforth 1.0 |

## Where Forth74 fits

The TI-74 came out in 1985, when fig-Forth ran on nearly everything and
the HP-71B already had its Forth ROM. Forth74 gives the TI-74, forty
years on, the kind of Forth cartridge those machines had, built to the
standard of today, Forth-2012, with floating point and files in 32 KB:
about the room Moore had on the minicomputers of the 1970s. And Forth's
first job, in 1958, was predicting the orbits of satellites; on the
TI-74, with `SATTRACK`, it does that again.

## Further reading

- Elizabeth D. Rather, Donald R. Colburn and Charles H. Moore, *The
  Evolution of Forth*, written for the second History of Programming
  Languages conference (1993):
  <https://www.forth.com/resources/forth-programming-language/>
- Charles H. Moore, *Forth: The Early Years*:
  <https://colorforth.github.io/HOPL.html>
- Leo Brodie, *Starting Forth* (1981):
  <https://www.forth.com/starting-forth/>
- Leo Brodie, *Thinking Forth* (1984):
  <https://thinking-forth.sourceforge.net>
- *BYTE*, volume 5, number 8 (August 1980), the issue given over to
  Forth, at the Internet Archive:
  <https://archive.org/details/byte-magazine-1980-08>
- FORTH, Inc.'s list of the spacecraft, instruments and ground systems
  that have used Forth:
  <https://www.forth.com/resources/space-applications/>
- The Forth-2012 standard and the work on its successor:
  <https://forth-standard.org>

# How Forth74 was made {#how-forth74-was-made}

Forth74 is the work of Paul Stoetzer, N8HM, written with Claude,
Anthropic's AI model: he chose what it should be and do, tried it on a
TI-74 and decided each release, and Claude wrote the code, the tests and
the documents in working sessions under his direction; each commit to
the repository names Claude as a co-author. It grew from Snek74, an
earlier cartridge for the TI-74, for which the operating system's
interface, the cartridge header and the checksum had been worked out
from TI's ROMs and cartridges. Version 2.0 was released on 7 December
2026, and the releases since have followed in days: a letter after the
number when the cartridge stays the same and only programs and documents
change.

Almost nothing could be tried on a TI-74 while it was written, so each
piece was built with a way of checking it. The tools came first: an
assembler cross-checked against MAME's opcode tables, an emulator of the
TMS70C46 transcribed from MAME's core, running a model of the operating
system that scrambles every register a cartridge must not rely on, and a
model of the whole TI-74 that runs TI's own ROMs (appendix
\ref{building-and-testing}). Every change then came with a test against
something worked out independently: Python's `decimal` and mpmath for
the floating point, the satellite programs' method written again in
Python, published test vectors and formulas for the applications, and
Gerry Jackson's Forth-2012 suite. The documents are checked in the same
way: every session in this manual was typed at the emulated TI-74 when
it was made, and the display had to show what the page says. Astra's
reviews of releases 2.3.4b and 2.3.4c were each answered, with new
tests, in the release after.

The TI-74 itself, with a Soigeneris COMBO cartridge and the Universal
BackPack Drive, taught what no emulator could: code in the cartridge
runs about 5.3 times slower than the emulators count, so `MS` and
`DWELL` were set from a measurement on it, and the BackPack opens a file
only by its bare name. Appendix \ref{hardware-bring-up} lists what
still rests on emulation.

# Credits and license {#credits-and-license}

- Processor behaviour, cycle counts and opcode tables: MAME's TMS7000 core
  (BSD 3-clause licence). TI-74 hardware notes: MAME's ti74 driver.
- The operating system interface, the cartridge header and keyword table,
  the input/output routine's entry and the cartridge checksum were worked
  out from the TI-74's system ROMs and TI's cartridges.
- The PAB, the open command's data, the attribute bits, the commands and
  the status codes: TI's *Intelligent Peripheral Bus: Structure, Timing,
  and Protocol Specification* (revision 3.2, 1983). Cameron Kaiser's
  `asmtrm` confirmed the layout on hardware, and Jim Brain's HEXTIr
  firmware showed how a modern drive and serial port answer. No code was
  taken from either.
- The test harness follows the style of John Hayes' tester. Gerry
  Jackson's Forth-2012 test suite was used for testing.
- Function coefficients and test references: mpmath. Range reduction after
  W. J. Cody and W. Waite, and M. Payne and R. Hanek.

Forth74 is released under the MIT License. The TMS7000 emulator and
disassembler in the repository's `tools` folder are derived from MAME and
keep its BSD 3-clause licence.
