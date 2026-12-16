# Introduction

Forth74 is a complete Forth system in a cartridge for the Texas Instruments
TI-74 BASICALC. Plug the cartridge in, type `RUN "FORTH"` at the BASIC
prompt, and the TI-74 becomes an interactive Forth computer: an interpreter
and compiler with 372 words, decimal floating point with 16 significant
digits, files on a DockBus drive, printers and serial ports, and direct
access to the machine underneath.

Forth is a small language built from *words*. Every command is a word, and
a program is written by defining new words in terms of old ones until the
whole job is one word. Numbers pass between words on a *stack*, so `2 3 +`
puts 2 and 3 on the stack and `+` replaces them with 5. Forth compiles each
new word as you type it and runs it at once, which makes it quick to try
things out on the TI-74's own keyboard, and for integer work it runs
several times faster than TI-74 BASIC.

## What the cartridge holds

- **The language.** All of the Forth-2012 Core, Core Extension, Double,
  Exception and Locals word sets, and the parts of the Facility, File,
  String and Programming-Tools word sets that make sense on the machine.
  Appendix \ref{forth-2012} gives the details.
- **Floating point.** Sixteen-digit decimal numbers on their own stack,
  correctly rounded, with every function of the Forth-2012 Floating-Point
  word set: sines and cosines, logarithms, powers and the hyperbolic
  functions. Like the TI-74's own BASIC, the numbers are decimal, so 0.1 is
  exact.
- **Files and devices.** Source files load from a DockBus drive with
  `INCLUDE`, the whole dictionary saves to a file with `SAVE`, and the same
  file words drive printers, serial ports, modems and any other DockBus
  device.
- **Machine code.** `C@` and `C!` reach every address in the TI-74, `MCALL`
  calls a machine-code subroutine with its registers, `CODE` builds words
  in machine code, and `BLOAD` and `BSAVE` move code and data to and from
  files.
- **Tools.** `SEE` decompiles a word, `DUMP` shows memory, `WORDS` lists the
  dictionary, and errors are shown in words, with the line number when they
  happen in a file.

## What you need

- A TI-74 BASICALC.
- The cartridge. `forth74.bin` is a 32 KB image for the cartridge port,
  mapped at 4000h to BFFFh like TI's own cartridges. It has to be put into
  a ROM on a cartridge board (section \ref{making-the-cartridge}), or into
  a spare bank of a Soigeneris FLASH or COMBO cartridge (section
  \ref{putting-it-on-a-soigeneris-cartridge}).
- For files, a DockBus drive: the HEXTIr's SD card or the BackPack, both
  device 100. Without a drive everything else works, but a session's work
  can only be kept in the TI-74's memory.
- Optionally, a printer, a serial interface or another DockBus device.

## About this manual

Chapters \ref{getting-started} to \ref{text-the-display-and-the-keyboard}
describe the system and the language as Forth74 has it; they assume no
knowledge of Forth, though the companion *Forth74 Tutorial* is the gentler
introduction. Chapter \ref{floating-point} covers floating point, chapter
\ref{files-and-dockbus-devices} files and devices, and chapter
\ref{machine-code} machine code. Chapter \ref{glossary} describes all 372
words, and the index of words at the end of the manual finds any of them.
The *Forth74 Example Programs* book documents the 43 example programs
word by word; *Forth74 Libraries and Applications* documents the 35
libraries (strings, arrays, formulas, an editor, finance and more) and
the thirty-seven applications (a satellite tracker, a station log, disk
commands, calculators, health and fitness logs, a password vault, five
games, an assembler, a monitor and tools for the TI-99/4A among them) that load
from a drive, and the benchmarks against BASIC; the *Forth74 Assembly
Language Guide* shows how to write machine code on the TI-74 itself; the
*Forth74 Program Cards* give each example and application a card to keep
in the TI-74's case; and the *TI-74 Cartridge Developer's Guide*
describes the TI-74 as a cartridge sees it, for writing machine code and
cartridges of your own. Appendix \ref{a-history-of-forth} tells Forth's
story, from satellite orbits in 1958 to a comet lander in 2014, and
where Forth is at work today.

### Examples

Most examples show what to type at the TI-74 and what the display shows
afterwards, like this:

```session
2 3 + .                  → 5
: SQUARE ( n -- n*n ) DUP * ;
12 SQUARE .              → 144
```

Each line on the left is typed and ended with ENTER. The right-hand column,
in colour, is what the display shows when the line has finished. A line
with nothing on the right shows nothing (here, the definition of `SQUARE`).
Where a line shows more than one display line, as `WORDS` does, they appear
one under the other: the TI-74 shows one line at a time, holding each for
about a second. Text after `\` and inside `( )` is a comment, which Forth
ignores; it is shown in grey. Every example in this manual was typed at an
emulated TI-74 running the cartridge, and what it shows is what the
display showed.

Program text meant to be kept in a file and loaded with `INCLUDE` is shown
without the display column:

```forth
\ STARS - a row of n stars
: STARS ( n -- )  0 ?DO [CHAR] * EMIT LOOP ;
```

### Stack notation

A word's effect on the stack is written as a *stack comment*: the items it
takes, `--`, and the items it leaves, with the top of the stack on the
right. `+ ( n1 n2 -- n3 )` takes two numbers and leaves one. The names say
what kind of item is meant:

| Name | Kind of item |
|--------------------|------------------------------------------------|
| `n` `u` | a signed number (-32768 to 32767), an unsigned number (0 to 65535) |
| `x` | any cell, whatever it holds |
| `d` `ud` | a signed or unsigned double number (two cells, the high cell on top) |
| `flag` | a truth value: 0 is false, -1 is true |
| `char` | a character code |
| `addr` `a-addr` `c-addr` `f-addr` | an address (of a cell, a character, a float) |
| `c-addr u` | a string: its address and its length |
| `xt` `nt` | an execution token, a name token |
| `fileid` `fam` `ior` | an open file, a file access method, an I/O result (0 if all is well) |
| `r` | a floating-point number, on the float stack |
| `F: ... -- ...` | the effect on the float stack |
| `R: ... -- ...` | the effect on the return stack |
| `"name"` | text the word takes from the input line, after it |

### Numbers in the text

In the text, hexadecimal numbers have an `h` after them, as in 4000h. In
Forth, the same number is typed `$4000`, or `4000` after `HEX`.

## Status

Forth74 has been tested thoroughly in an emulator: a model of the TI-74's
TMS70C46 processor transcribed from MAME, with the parts of the TI-74's
operating system that the cartridge uses, and DockBus devices modelled on
TI's specification and on the HEXTIr's firmware. Since December 2026 it
has also run on a TI-74, with a Soigeneris cartridge and the Universal
BackPack Drive, where the testing goes on. The places where Forth74 meets the
hardware and the operating system, what has passed on the TI-74 so far,
and a checklist for trying it on your own, are in appendix
\ref{hardware-bring-up}.
