# Using the examples {#using-the-examples}

The `examples` folder of the Forth74 repository holds 43 programs and word
libraries: small tools for electronics, mathematics and amateur radio,
six games, programs that drive printers, serial ports, drives and clocks
on the DockBus, and two that go down to machine code. This book takes
them one at a time. For each it says what the program is for, lists every
word it defines with its stack effect, shows a session typed at the
TI-74, explains how it works, and prints the whole program.

The examples are also meant to be read. Between them they use most of
Forth74: the float stack and the functions, double numbers, locals,
pictured numeric output, `CREATE` and `DOES>`, execution tokens, files,
devices and `CODE` words. Chapter \ref{techniques-the-examples-share} at the end
collects the techniques that turn up again and again, so that they can be
taken into programs of your own.

## Putting an example on the TI-74

The examples are plain text files. Copy one onto the drive, a HEXTIr's SD
card for example, under its own name with no extension: the file `GRID`
becomes `100.GRID` to the TI-74, device 100 being the drive. Then load it:

```session fresh
INCLUDE 100.GRID  → FN31pr
```

`INCLUDE` reads the file a line at a time and does what each line says,
just as if it had been typed. Most examples only define words, so nothing
shows until they are used; a few (`HELLO`, `SIEVE`, `LOG`, `GRID` and
`DOPPLER`) also run something at the end, to show that they work. If a
line goes wrong, Forth74 says which: `L7: FOO ?` means that line 7 used a
word it does not know.

An example can also be typed in at the keyboard, a line at a time. Lines
may be up to 80 characters long, the most the TI-74's line editor holds,
and the comments, which start with `\` or `(`, can be left out.

## Room in the dictionary

A cold Forth74 has 6110 bytes free for new words. This table shows how
many each example takes, and what else it needs: *floats* means the
floating-point words, which every TI-74 has; the rest are DockBus devices.

| Example | Bytes | Needs | Example | Bytes | Needs |
|----------|------:|---------------|----------|------:|---------------|
| `ANTENNA` | 481 | floats | `MATRIX` | 1217 | floats |
| `AUTOMATA` | 457 |  | `MCODE` | 351 |  |
| `CALENDAR` | 1039 | floats | `MORSE` | 959 |  |
| `CLOCK` | 409 | HEXTIr clock | `NIM` | 625 |  |
| `COAX` | 602 | floats | `NUMERIC` | 643 | floats |
| `COMPLEX` | 678 | floats | `ORBIT` | 589 | floats |
| `COPY` | 404 | a drive | `PRIMES` | 577 |  |
| `CRC16` | 602 | a drive | `PRINTER` | 795 | a printer |
| `DEVICES` | 312 | DockBus | `QSOLOG` | 808 | a drive |
| `DOPPLER` | 120 |  | `RELAY` | 461 |  |
| `ELEC` | 885 | floats | `REVERSE` | 629 |  |
| `FILTER` | 553 | floats | `RFCALC` | 173 | floats |
| `FRACTION` | 500 | floats | `SATLINK` | 702 | floats |
| `GCDIST` | 724 | floats | `SIEVE` | 4235 |  |
| `GRID` | 218 |  | `SPIGOT` | 1291 |  |
| `GUESS` | 256 |  | `STATS` | 714 | floats |
| `HANGMAN` | 894 |  | `SUNPOS` | 920 | floats |
| `HELLO` | 152 |  | `SWR` | 398 | floats |
| `LNET` | 598 | floats | `TERM` | 343 | a serial port |
| `LOG` | 245 | a drive | `TOROID` | 807 | floats |
| `LUNAR` | 814 | floats | `UNITS` | 748 | floats |
| `MASTER` | 743 |  |  |  |  |

Several examples fit at once. A marker set before loading one makes it
easy to take away again: `MARKER -EX INCLUDE 100.SWR` loads `SWR`, and
`-EX` later removes it and everything defined after it. Words loaded stay
in the TI-74's memory when Forth is left with `BYE` and when the TI-74 is
switched off, and `SAVE 100.WORK` keeps a copy on the drive.

Some examples define words with the same names, such as `FIX.`, `.SI`,
`RANDOM` and `UD/MOD`. Loaded together, the newer definition is the one
found from then on, while words already compiled keep using the one they
were compiled with. That is harmless here, since each pair does the same
job.

## How the chapters are laid out

Each example starts with what it is for and how big it is. Then come:

**Words.** Every word the example defines, with its stack effect: what it
takes from the stack, a double dash, and what it leaves. `n` is a number,
`u` an unsigned one, `d` and `ud` double numbers (typed with a period, as
in `999983.`), `c-addr u` a string's address and length, `addr` an
address, `xt` an execution token and `flag` a true or false flag. A
second group after `F:` is the float stack, and `"name"` is a word
following in the input, as in `DATE 2026-12-12`.

**Try it.** Lines typed at the TI-74, with what the display shows to the
right of the arrow. Keys typed while a program runs are shown as
\key{Y}, and ENTER as \key{ENTER}; each line of output is one display
line, held until the next. These sessions were typed at the emulated TI-74
when this book was made, and what they show is what its display showed.

**How it works.** The method first, then how the Forth carries it out.

**Listing.** The file exactly as it is in the repository.

## How the examples were checked

Every example is run with scripted keys by the repository's tests
(`tests/t_examples.py` and `tests/run_all.py`), and what it shows is
compared with results worked out independently in Python when the example
was written: the CRCs, the locators, the Julian day numbers, the filter
parts and all the rest. The files the examples write are checked too. The
times quoted in this book are those of the emulator, which runs at the
2 MHz the TI-74's processor is taken to run at; on a real TI-74 the
cartridge may run somewhat slower (chapter 2 of the cartridge developer's
guide explains why), so take them as a guide.
