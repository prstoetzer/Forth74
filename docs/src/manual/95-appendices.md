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
cartridge, by an amount its control register sets that has not been
measured (MAME's author put it at about four times), so real timings may
be longer:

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

Forth74 has not yet run on a TI-74 for this manual's author. Since
version 2.1.2 it is tested under TI's own ROMs as well as under the
model: every test and every example in this manual runs on an emulated
TI-74 executing the real operating system (`FORTH74_REAL=1`, appendix
\ref{building-and-testing}), which settled the keyboard, the display, the line
editor, the keyword table and switching off. These parts still rest on
emulation:

1. Timing. The emulator gives every instruction its full-speed time at
   2 MHz, but the TI-74 slows its reads of cartridge and system ROM (its
   control register P24 is 38h); MAME's author put that at about four
   times. `DWELL`, `MS` and every timing in this manual may therefore be
   up to four times longer on a TI-74.
2. DockBus devices. The file words go through the operating system's own
   PAB executor, which the tests run against device models at the level
   of the bus wires; no Forth74 file word has yet reached a real drive,
   printer or serial port.
3. The hardware the emulator infers: the key interrupt, and how the
   DockBus data lines are released for a device's answer.

## Checklist

1. Optionally, try the cartridge in MAME first: with your own TI-74 ROM
   dumps installed, `mame ti74 -cart build/forth74.bin`. MAME has no DockBus,
   so the file words cannot be tried there.
2. Burn `build/forth74.bin` (32 KB at 4000h--BFFFh), or put it in a bank
   of a Soigeneris cart (section \ref{putting-it-on-a-soigeneris-cartridge}),
   and check the programmer's read-back of the chip against the file
   before relying on it.
3. At the BASIC prompt type `RUN "FORTH"`. Expect
   `Forth74 2.3.1 cold 6110 free`.
4. Press 2. The banner should clear and the editor show `2` with the cursor
   after it. Finish `2 3 + .` and press ENTER: expect `5`.
5. `: T 10 0 DO I . CR LOOP ; T`: each line should hold about a second
   (longer if the TI-74 reads its ROMs slowly). Run `T` again and press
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
    with a watch and report it: it tells how much P24 slows the
    cartridge, and so how to scale every timing in this manual.

The assembler listing, `build/forth74.lst`, maps every address in the ROM
to its source line.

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
