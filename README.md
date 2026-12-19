# Forth74 — a Forth cartridge for the TI-74 BASICALC

Forth74 is a complete interactive Forth system in a 32 KB TI-74 cartridge
ROM. Plug the cartridge in, type `RUN "FORTH"` at the BASIC prompt and you
get an interpreter/compiler with 372 words, including decimal floating
point with 16 significant digits and the elementary functions. It covers
the Forth-2012 Core, Core Extensions, Double, Exception and Locals word sets,
the Floating-Point set and its extensions apart from the IEEE binary
formats, and the parts of Facility, File, String and Programming-Tools that
make sense on the machine. Source files and dictionary images load from and
save to a DockBus drive (device 100: the BackPack or HEXTIr SD drive), and
the same file words drive printers, serial interfaces, modems and any other
DockBus or Hexbus device.

```
Forth74 2.3.5 cold 6110 free
: SQ DUP * ;
7 SQ .                              49
2E0 FSQRT F.                        1.414213562
PI 4E0 F/ FSIN F.                   0.7071067812
INCLUDE 100.GCDIST
S" FM18LV" S" JO01" PATH            5973 km 49 deg
BYE                                 back to BASIC
```

**Website: [prstoetzer.github.io/Forth74](https://prstoetzer.github.io/Forth74/)**,
with every guide as web pages, a glossary to search, pages on Forth in
general, and [an emulator](https://prstoetzer.github.io/Forth74/emulator/index.html):
a TI-74 with Forth74 to try in your browser.

**Status: fully tested under emulation, both under a model of the TI-74's
operating system and under TI's own ROMs, and running on a TI-74 (with a
Soigeneris cartridge and the Universal BackPack Drive) since December 2026, where
the testing goes on.** See *What is verified* and the bring-up checklist
at the end.

| File | What it is |
|------|------------|
| `build/forth74.bin` | The cartridge image: 32 768 bytes for 4000h–BFFFh, CRC in BFFEh–BFFFh. **This is the file to burn.** |
| `build/forth74.lst` | Full assembler listing with every symbol. |
| `src/` | Sources: `forth74.asm` (memory map, header, entry), `hal.asm` (OS interface), `prims.asm` (code words), `float.asm` (the floating-point engine), `kernel.fth`, `float.fth`, `tools.fth` (high-level words, metacompiled), `ftables.fth` (generated coefficient tables). |
| `tools/` | Cross-assembler, MAME-derived disassembler, metacompiler, cartridge tool, the model emulator (TMS70C46 with a model of the TI-74's OS), `ti74sys.py` (the whole TI-74, running TI's ROMs), `ti74rom.py` (looks inside the ROMs), build script, decimal float model, polynomial fitter and table generator, `flashcart.py`, which puts the image into a bank of a Soigeneris flash cart, `omm2sat.py`, which makes `SATTRACK`'s element file from GP data, `bpfile.py`, which turns a text file into the BackPack drive's records and back, `ramcart.py`, which makes the files that load an image into RAM in the slot, and `bench.py`, which times the benchmarks. |
| `emulator/` | A TI-74 emulator to use: TI's ROMs (yours) running in a browser window or a window of its own, with ROM and RAM cartridges, DockBus storage, printer and serial ports, memory kept between sessions and a debugger. See `emulator/README.md`. |
| `tests/` | Test runner, core-word tests, system tests, random arithmetic checks, float engine and function checks, the libraries' and applications' tests (with `plan13.py`, Plan13 in Python, for `SATTRACK`), the Forth-2012 suite driver, session driver. |
| `examples/` | Programs to copy to the drive and `INCLUDE`. |
| `lib/` | 35 loadable libraries: strings, formatted numbers and input as BASIC has them, arrays, an algebraic formula evaluator, a source editor, mathematics, pictures on the display, games, dates and a real-time clock, finance and business, files checked and backed up (in generations if wanted), and the TMS7000's mnemonics and a disassembler. |
| `apps/` | Thirty-eight applications: `SATTRACK` (satellite tracking and pass prediction), `SATTIME` (its clock from a real-time clock) and `SATKEY` (elements keyed in from GP data), `ORBITAL` (what a satellite's elements say about its orbit), `EQX` (equator crossings for an OSCARLOCATOR), `SKY`, `SOLVER`, `SCICALC` and `PROGCALC` (a scientific and a programmer's calculator), `LOGBOOK`, `ADIFCHK` (an ADIF log checked), `MINIMUF` (the MUF of an HF path), `AGENDA` (appointments), `TVMCALC`, `CASHCALC`, `BIZCALC`, `LEDGER`, five for health and fitness: `FOODLOG`, `EXLOG`, `BODYLOG`, `FITCALC` and `INTERVAL`, `VAULT` (passwords kept enciphered), `DOS` (disk commands and a file browser), `SATQSO` (a game of satellite passes), eight that draw on the display: `GRAPH`, `GLYPH`, `ORBVIEW` (an orbit drawn), `METEOR`, `POKER`, `BLACKJACK`, `SLOTS` and `YACHT`, `ASM` and `MONITOR`, an assembler and a machine-language monitor that run on the TI-74, `ASCII` (the character table), and two for the TI-99/4A: `TICHAR` (characters and sprites) and `TI99REF` (a reference). |
| `asm/` | Assembly language examples for `ASM` and `tools/tms7asm.py`: routines (`MUL8`, `SUM`), code words (`BITS`, `UPPER`), whole programs (`SATPASS`, `KEYCODE`), and `ASMCODE`, the source of the assembler's own machine code. |
| `bench/` | The BASIC against Forth74 benchmarks: fourteen algorithms in TI-74 BASIC (`bench/basic`) and in Forth74 (`bench/FORTHBM`). |
| `devkit/` | `hello.asm`, a small cartridge with two keywords to start a cartridge of your own from; the developer's guide goes through it line by line. And `ramload.asm`, RAMLOAD, a program in machine code that BASIC runs from a drive to load a cartridge image into RAM in the slot. |
| `docs/` | The reference manual, the tutorial, the quick reference card, the example programs book, the libraries and applications guide, the assembly language guide, the program cards, the cartridge programming guide, the cartridge developer's guide and the TI-74 technical reference as PDFs, with their sources. |
| `GLOSSARY.md` | Every word with its stack effect. |

## Upgrading

- **From 2.3.4 or a release with a letter after it (2.3.4a to 2.3.4h)**:
  flash the new cartridge, or load it into RAM again from the new
  `FORTH74` or `FORTH74R.bin`. The libraries and applications are as in
  2.3.4h, so if you have 2.3.4h's on the drive there is nothing to copy;
  from an older one, copy all of `lib/` and `apps/`. `OLD` refuses a
  dictionary saved under 2.3.4, with `Bad image`: keep your own sources,
  start from `COLD`, `INCLUDE` what you use, and `SAVE` again.
- **From 2.3.3 or earlier**: flash the new cartridge and copy all of
  `lib/` and `apps/`. `OLD` refuses a dictionary saved under another
  cartridge, with `Bad image`, so load your sources again and `SAVE` a
  new one.

## Documentation

- [`docs/Forth74-Manual.pdf`](docs/Forth74-Manual.pdf), the reference
  manual (108 pages): the system, the language, floating point, files and
  DockBus devices, machine code, every one of the 372 words with an index,
  and appendices on errors, devices, memory, Forth-2012, accuracy, the
  inside of Forth74 and the history of Forth.
- [`docs/Forth74-Tutorial.pdf`](docs/Forth74-Tutorial.pdf), twenty short
  lessons from the stack to files, devices, a small project and machine
  code, with exercises and answers.
- [`docs/Forth74-Reference-Card.pdf`](docs/Forth74-Reference-Card.pdf), a
  quick reference card: all 372 words on six panels of 7.5 by 3.5 inches,
  smaller than the TI-74 itself, so it fits in the case. Print the two
  pages on both sides of a letter sheet and cut out three cards.
- [`docs/Forth74-Examples.pdf`](docs/Forth74-Examples.pdf), the example
  programs book (95 pages): each of the 43 examples with what it is for,
  every word and its stack effect, a session at the TI-74, how it works
  and its listing, and a chapter on the techniques they share.
- [`docs/Forth74-Libraries.pdf`](docs/Forth74-Libraries.pdf), the
  libraries and applications guide (95 pages): each of the 35
  libraries with every word and sessions at the TI-74; the thirty-eight
  applications, with full chapters on `SATTRACK` and on `DOS`, one on
  health and fitness, one, with pictures of the display, on the eight
  that draw on it, one on the assembler and the monitor, and one for the
  TI-99/4A; and the BASIC against Forth74 benchmarks.
- [`docs/Forth74-Assembly-Guide.pdf`](docs/Forth74-Assembly-Guide.pdf),
  the assembly language guide (35 pages): machine code written and run on
  the TI-74 itself with `ASM` and `MONITOR`, or on a computer with
  `tools/tms7asm.py`. The processor, every instruction with its flags
  and cycles, the source notation, assembling, routines called with
  `MCALL`, code words, keeping code, the monitor, worked examples, whole
  programs that drive the display and call the operating system, and a
  reference.
- [`docs/Forth74-Program-Cards.pdf`](docs/Forth74-Program-Cards.pdf),
  each of the 43 examples and 38 applications on one side of a card the
  size of the reference card, to keep in the TI-74's case: how to load
  and start it, its words or keys, and a session. An index card and 41
  more, three to a letter sheet; print on both sides and cut.
- [`docs/SATTRACK-line-by-line.md`](docs/SATTRACK-line-by-line.md),
  `SATTRACK`'s code explained line by line: the Plan13 orbit, the view
  from the site, the pass search and every command, with the maths
  written out.
- [`docs/Forth74-Developers-Guide.pdf`](docs/Forth74-Developers-Guide.pdf),
  the TI-74 cartridge developer's guide (74 pages): the hardware, the
  cartridge header and keyword table, entry and exit, the operating
  system's routines (what each changes, measured under TI's ROMs), the
  display and keyboard, the DockBus down to the wires, a map of TI's ROMs
  (power-on, power-off, BASIC's memory, errors, the cassette), the
  repository's assembler, image tool and emulators, a sample cartridge
  line by line, how Forth74 is built, and what is still unknown; with
  appendices of key codes, error numbers, the operating system's RAM and
  the whole CALPAG table. Every fact is given with its source.
- [`docs/TI-74-Technical-Reference.pdf`](docs/TI-74-Technical-Reference.pdf),
  the TI-74 technical reference (65 pages): the machine to look
  things up in. The processor and its pins, the boards, the memory map,
  the peripheral file, the display, the keyboard matrix, the power supply,
  and the DockBus's pin-out and timing; the instruction
  set with an opcode map; the ROMs, power-on and power-off; every
  routine of `TRAP 20`, the traps and the jump table; the registers and
  the operating system's RAM; the display and keyboard routines with
  every key's code; input and output from the PAB to the wires, with all
  of TI's commands and status codes; cartridges and the slot's pin-out;
  and the peripherals: device numbers, TI's own, the HEXTIr's four
  devices, the Soigeneris HEXBUS adapter and its BackPack drive, the
  TIIF2 and others. It draws on TI's ROMs and on TI's *TI-74 BASICALC
  Technical Data Manual* among others; every fact is given with its
  source, and what is still unknown is listed.
- [`docs/Forth74-Cartridge-Programming.pdf`](docs/Forth74-Cartridge-Programming.pdf),
  the cartridge programming guide (20 pages): putting Forth74 on a
  Soigeneris FLASH or COMBO cartridge with an XGecu T48 or TL866II Plus.
  It covers the cart's banks, switches and programming adapter, then goes
  step by step on a Mac or Linux with minipro and on Windows with Xgpro,
  with what to do when something goes wrong and a one-page summary.

`python3 docs/build_docs.py` rebuilds them (pandoc and XeLaTeX). Every
example in the manual, the tutorial, the examples book, the libraries
guide and the assembly language guide is typed at the emulated TI-74 as
part of the build, and the build stops if what the display shows differs
from what the document says. The program cards are made from the
examples book and `docs/src/cards/apps.md`.

The same sources make [the website](https://prstoetzer.github.io/Forth74/),
which GitHub Pages serves from `docs/`: the guides as web pages, with a
search over every heading and word, the release notes and the rest of
this file, and pages of its own (in `docs/site`) on getting started and on
Forth in general, whose examples are checked at the emulated TI-74 in the
same way. `python3 docs/build_site.py` makes it (pandoc), and
`--check` follows every link and runs the examples.

## A TI-74 emulator

[The website's emulator](https://prstoetzer.github.io/Forth74/emulator/index.html)
is a TI-74 with Forth74 in your browser, with nothing to install: every
library, application and example on its drive 100, a printer, a terminal
on a serial port, the HEXTIr's clock, and its memory and files kept in the
browser between visits. It starts on the emulated operating system the
tests use, which needs nothing of TI's; given images of TI's ROMs, which
it keeps in the browser and sends nowhere, it is the whole TI-74, BASIC
and all. It is a JavaScript port (`emulator/browser/`) of the models in
`tools/`, and `tests/t_webemu.py` checks it against them: random programs
on both CPUs, every example of the guides on both operating-system
models, and, with the ROMs, sessions on both TI-74s, cycle for cycle.

`emulator/ti74emu.py` is a TI-74 to use on a Mac, Windows or Linux
computer, with Python 3.8 or later and nothing else:

```
python3 emulator/ti74emu.py --roms ~/ti74roms --cart build/forth74.bin
```

It runs TI's own ROMs, which you supply (they are TI's and are not in
this repository), on the same machine model the tests use, and shows the
TI-74 in your browser, or in a window of its own with
[pywebview](https://pywebview.flowrl.com/) installed. It has ROM and RAM
cartridges, DockBus storage folders, a printer and serial ports (a
loopback plug, or a TCP connection to another program), memory that
survives between sessions, and a debugger with breakpoints. See
`emulator/README.md`.

## New in 2.3.5

A new cartridge (`forth74.bin`, CRC 8B37, whose banner says 2.3.5), the
same as 2.3.4 but for its last sixteen bytes: BFF0h to BFFDh are now
FFh, as on TI's own cartridges, so it can go on the 256 KB flash
cartridges that hold nothing but FFh at BFF0h--BFF7h, which are bytes 8
to 15 of `FORTH74R.bin`, RWRAM's form of the image. Flash it, or load it
into RAM again; a dictionary saved with `SAVE` must be made again (see
*Upgrading*).
The ROM has 22 bytes free, 6 of them for code.

- **Changed: the last sixteen bytes of the image are FFh:** 2.3.4 had
  the last four bytes of its table for finding words at BFF0h--BFF3h. On
  such a cartridge they would read as FFh, and some words would not be
  found. Five branches in the kernel are a byte shorter and one, which
  only led to the next instruction, is gone, which frees ten bytes; the
  build now ends the code by BFEFh, `tools/mkcart.py` refuses an image
  longer than 32 752 bytes, and `mkcart.py info` says when BFF0h--BFF7h
  are not FFh. TI's own five cartridges all have FFh from BFF0h to BFFAh,
  and four a date at BFFBh--BFFDh. Nothing else in the cartridge changes,
  but its ROM id is new, since every image has its own.
- **Kept: RAMLOAD,** beside TI's RWRAM: it needs neither `IOX.SUB` nor
  `LOAD.PGM`, checks the slot, reads back each byte, checks the CRC and
  writes the signature last, and it reads text, which drives that cannot
  give RWRAM its raw transfer can give.
- **Documented:** in the developer's guide, the end of the image and
  `mkcart.py`'s limit; the manuals quote the new banner and CRC.
- Tests: the RAM cartridge tests take the banner from the kernel's
  source; the repository check counts the last sixteen bytes as kept.

## New in 2.3.4h

The same cartridge as 2.3.4 (`forth74.bin`, CRC 91E9, whose banner says
2.3.4), which TI's own program for RAM cartridges, RWRAM, can now load
into RAM in the slot, from `FORTH74R.bin`, a new file of the release.
The programs for the TI-74 are unchanged: copy that file to the drive's
card if you use RWRAM (see *Upgrading*).
The ROM has 12 bytes free, 7 of them for code.

- **New: Forth74 for TI's RWRAM:** RWRAM, written at TI in 1988 and
  changed in 2020 for TIIF and the HEXTIr (whose repository has it, as
  `BASIC/TI74/RWRAM.B74`), saves a RAM cartridge to a drive, loads it
  back and compares the two, with TI's subprogram `IOX.SUB` loaded first
  by `LOAD.PGM`. It moves all 32 KB in one transfer on unit 254, which
  the HEXTIr keeps for raw data, with the buffer at BFFFh, which the
  TI-74 fills and empties from the top down; so its files hold an image
  upside down, and `FORTH74R.bin` is Forth74's turned that way. In
  RWRAM, `L`, `3` and `FORTH74R` load it, and `V`, `3` and `FORTH74R`
  verify it, worth doing since RWRAM checks neither the slot nor the
  CRC. `tools/ramcart.py rwram` makes such a file of any image, and
  `tools/build.py` makes `build/FORTH74R.bin` with the cartridge.
- **Changed: `tools/omm2sat.py` takes AMSAT's bulletin from
  orbdata.amsat.org:** `--amsat` fetches it (OMM JSON), and an input may
  be any http or https address as well as a file. It now reads OMM KVN,
  and XML that puts every satellite in a segment of one OMM, as AMSAT's
  does, where it took only the last; the JSON, XML, KVN and SatPC32 XML of
  the same bulletin give the same records. To `--select` and in the
  `--freq` file, an OSCAR number is the same with AMSAT's leading zero or
  without it: `AO-7` finds `AO-07`.
- **Documented:** in the RAM chapter of the Cartridge Programming Guide,
  *With TI's RWRAM*; in the TI-74 Technical Reference, RWRAM's PAB and
  the HEXTIr's unit 254; in the SATTRACK chapter of the libraries guide,
  the addresses of AMSAT's bulletin, when it is made, and `LOAD AO-07`
  with AMSAT's names.
- **Emulator:** the model's HEXTIr keeps unit 254 for raw data, as its
  firmware does: a read of as much as the buffer holds, a write kept as
  it comes, and VERIFY; and the model's input/output routine no longer
  writes into the slot's ROM or protected RAM.
- Tests: `tests/t_ramcart.py` makes RWRAM's transfers as RWRAM has IOX
  make them: its load of `FORTH74R.bin`, which under TI's ROMs, from
  blank RAM in an empty slot, gives Forth74 running from the RAM; its
  save of that RAM, which gives `FORTH74R.bin` again; and its verify,
  the same or status 24. RWRAM itself, with `IOX.SUB`, has not been run
  with the file, nor has a TI-74. `tests/t_apps.py` converts AMSAT's XML
  in both layouts and its KVN, and runs `--amsat` against a stand-in for
  the site.

## New in 2.3.4g

The same cartridge as 2.3.4 (`forth74.bin`, CRC 91E9, whose banner says
2.3.4), which can now be loaded into RAM in the cartridge slot from a
drive, on the TI-74 itself, with no programmer and nothing else in the
slot. `RAMLOAD` and `FORTH74`, two new files of the release, go on the
drive's card; nothing else changes (see *Upgrading*).
The ROM has 12 bytes free, 7 of them for code.

- **New: RAMLOAD, Forth74 into RAM in the slot:** a program in machine
  code that BASIC loads and starts, `RUN "100.RAMLOAD"`, which loads a
  32 KB cartridge image from a drive into battery-backed RAM in the slot,
  such as a Soigeneris COMBO's. The line editor offers
  `Load 100.FORTH74`. RAMLOAD checks that the slot holds 32 KB of RAM
  that takes writes and that the file is a cartridge image, reads back
  each byte as it loads, compares the image's own CRC with what the slot
  holds, and writes the signature last; then it switches the TI-74 off,
  and after the next ON `RUN "FORTH"` runs Forth74 from the RAM. A new
  version goes in the same way after `BYE`, and the same version again
  keeps its dictionary. It works because BASIC's `OLD` loads a program
  in machine code, moving its addresses to where it lands, and `RUN`
  jumps into it, as read in the ROM; `SAVE` will not save one. Its source
  is `devkit/ramload.asm`; `tools/ramcart.py` makes the two files, and
  `tools/build.py` makes them with the cartridge. It has run under TI's
  ROMs in the emulator, from an empty slot to Forth74 running from the
  RAM; not yet on a TI-74.
- **Documented:** the Cartridge Programming Guide's new chapter *RAM in
  the slot*, with every message; in the TI-74 Technical Reference,
  BASIC's program files as `SAVE` writes them and as `OLD` moves machine
  code, and what the power-on routine does with RAM in the slot; the
  developer's guide and the manual point to them.
- **Emulators:** the slot can hold RAM with a write-protect switch in
  both; the model of the operating system has `CHKBRK` (1Fh), and its
  HEXTIr takes BASIC's `SAVE` and `OLD` on unit 0 as the HEXTIr's
  firmware does.
- New test: `tests/t_ramcart.py`: the program file as `OLD` moves it;
  loading from the HEXTIr's lines and from the BackPack drive's blocks;
  every refusal, with the slot as it was before loading began and
  without a signature once it had; and under TI's ROMs, from blank RAM
  in an empty slot: `RUN "100.RAMLOAD"`, a missing file, Forth74 from the
  RAM, loaded again with its words kept, refused while protected, and the
  developer's guide's sample cartridge loaded over it and run.

## New in 2.3.4f

The same cartridge as 2.3.4 (`forth74.bin`, CRC 91E9, whose banner says
2.3.4), with an application for keying in orbital elements on the TI-74
itself. Copy `apps/SATKEY` to the card; nothing else changes (see
*Upgrading*). The ROM has 12 bytes free, 7 of them for code.

- **New: `SATKEY`, orbital elements keyed in from GP data:** a
  satellite's elements typed in from a printout or a screen of CelesTrak's
  or AMSAT's OMM (JSON, KVN, CSV or XML) and kept in the file that
  `SATTRACK`, `EQX`, `ORBITAL` and `ORBVIEW` read. It asks for each field
  by its OMM keyword, in the order the GP data gives them, from `EPOCH` to
  `MEAN_MOTION_DOT`, then the downlink and the uplink; checks each one and
  asks again if it is wrong; goes back a field with the up arrow; and
  shows the heights of perigee and apogee for a last look before saving.
  The record is written in the short form `tools/omm2sat.py` writes, in
  place of the satellite's record if the file has one of that name, its
  frequencies kept, and otherwise at the end. Since the TI-74 keeps one
  file open at a time, a record is replaced through a copy of the file,
  as much at a time as memory holds (see *Keying elements in: SATKEY* in
  the libraries guide).
- **Documented:** `SATKEY` in the `SATTRACK` chapter and on a program card;
  the website's getting-started and downloads pages say where the
  elements come from.
- New test: `SATKEY`, under the model and under TI's ROMs: AO-7 keyed in
  as CelesTrak's JSON shows it, the record compared with what
  `tools/omm2sat.py` makes of the same JSON, the heights against Python's,
  and `SATTRACK` loading it; mistakes, the arrows and CLR; a record
  replaced in a file of 60 and in another file named by `FILE`; one added
  at the end; nothing saved when asked not to or after BREAK; and a
  record over 128 characters sent back to the name.

## New in 2.3.4e

The same cartridge as 2.3.4 (`forth74.bin`, CRC 91E9, whose banner says
2.3.4), with fourteen new applications, an emulator on the website, and
notes on where to buy a cartridge and on how Forth74 was made. Copy the
new files of `apps/` to the card; nothing else changes (see
*Upgrading*). The ROM has 12 bytes free, 7 of them for code.

- **New: `EQX`, equator crossings for an OSCARLOCATOR:** when a satellite
  crosses the equator going north (or south), the orbit's number and the
  longitude, a crossing to a screen, the next track's distance west and
  the period, and the track from any crossing, a line every few minutes.
  It reads `SATTRACK`'s elements and works by its Plan13 method, and
  `SATTIME` sets its clock too.
- **New: `ORBVIEW`, an orbit drawn** with `CANVAS`: the ground track of
  an orbit on a map of the world with the satellite moving along it, its
  time and place beside, or the orbit seen from above, the Earth at a
  focus, the satellite going round at its own pace with its height and
  speed. A nearly round orbit is worked out in about 80 seconds.
- **New: `MINIMUF`,** the US Navy's MINIMUF 3.5: the highest frequency an
  HF path should carry, for each hour UTC, between grid squares or
  coordinates, from the sunspot number or the solar flux, checked
  against David L. Mills's C of it.
- **New: two calculators in RPN.** `SCICALC` works as an HP-48: a line of
  numbers and commands, a four-level stack shown as Y and X, the
  functions, degrees, radians or grads (sines exact at quarter turns),
  FIX, SCI and ENG, ten memories, polar and H.MMSS conversions, and an
  error leaving the stack as it was. `PROGCALC` is for programmers: 8, 16
  or 32 bits in hex, decimal, octal or binary, signed or not, with the
  bitwise operations, shifts, rotates, bits set, cleared and counted,
  bytes reversed, and every base at once.
- **New: five for health and fitness.** `FOODLOG`, food and calories
  against a goal, with your usual foods; `EXLOG`, exercise and the
  calories from METs, the week against a goal; `BODYLOG`, weight,
  resting pulse, sleep and blood pressure, each week's averages beside
  the week before's, and BMI; `FITCALC`, BMI, daily energy, heart-rate
  zones, pace, race times, a one-rep maximum, VO2max and body fat; and
  `INTERVAL`, a workout timer with rounds, a stopwatch, the pulse from 15
  seconds and paced breathing. The logs are plain text on the drive, and
  take the date from `RTC` when it is loaded.
- **New: `VAULT`, passwords kept enciphered** under a passphrase:
  Speck64/128 in counter mode, in machine code (`asm/SPECK`, its
  source), a key made from the passphrase by a Speck-based hash, and
  passwords made up from the timing of keys typed at random. The secrets
  are wiped from memory on leaving.
- **New: `ASCII`,** the character table: a code in four bases, the
  control codes' names and their CTL keys on the TI-74, and the table
  sixteen to a line.
- **New: two for the TI-99/4A.** `TICHAR` designs characters and 16 by 16
  sprites a row at a time, shows them as they will look in the TI-74's
  own characters, and gives the hex of `CALL CHAR` and the
  Editor/Assembler's `DATA` lines, in the VDP's order of a sprite's
  quarters, adding them to a file if asked. `TI99REF` is a reference:
  the colours, a code's character set in TI BASIC and Extended BASIC, a
  note or frequency as the sound chip's divider and bytes, a speech
  address as the synthesizer's commands and the `CALL LOAD` that sends
  them, the memory map and the VDP's tables, all checked against
  Thierry Nouspikel's *TI-99/4A Tech Pages*, Ninerpedia and *COMPUTE!*.
- **New: the emulator on the website,**
  [prstoetzer.github.io/Forth74/emulator](https://prstoetzer.github.io/Forth74/emulator/index.html):
  a TI-74 with Forth74 in the browser, nothing installed, on the
  emulated operating system or, given images of TI's two ROMs, which stay
  in the browser, on TI's own; every library, application and example
  on its drive, a keyboard, a printer, a serial terminal and a debugger.
  `tests/t_webemu.py` runs it against the Python models.
- **Documented:** where to buy a cartridge and a drive (the manual's
  *Getting started*): Soigeneris makes the FLASH and COMBO cartridges;
  Arcade Shopper sells no TI-74 cartridge (its CC-40 cartridges do not
  fit the TI-74's port) but sells the HEX-TI-r drive, with a real-time
  clock, and the adapter it needs. *How it was made*, here and in the
  manual, tells how Forth74 was developed and tested. The libraries
  guide has a chapter on health and fitness and one for the TI-99/4A,
  and the assembly language guide describes `asm/SPECK`.
- **Fixed: two program cards.** `SATTRACK`'s start line put `LOAD AO-7`
  and its answer on the line with `PASSES`, and `SATTIME`'s second line
  lost its comment; the keys pressed at a prompt now show boxed, apart
  from the line typed.
- **New: releases made by GitHub.** When the tests pass on `main` with a
  version that has no release yet, `.github/workflows/release.yml`
  publishes it, with these notes, the cartridge image and the PDFs, once
  `tools/release.py` has checked that the image is what the sources make,
  that every PDF was made for the version, and that `tests/run_all.py` has
  recorded a run under TI's ROMs of the same cartridge and programs (see
  *Building and testing*).
- New tests: `EQX`, `ORBVIEW`, `MINIMUF`, `SCICALC`, `PROGCALC`, `FOODLOG`,
  `EXLOG`, `BODYLOG`, `FITCALC`, `INTERVAL`, `VAULT`, `ASCII`, `TICHAR` and
  `TI99REF` for the applications, each against an independent
  reference: Plan13 in Python, Mills's MINIMUF in Python
  (`tests/minimufref.py`), `VAULT`'s arrangement in Python
  (`tests/vaultref.py`) with the Speck paper's test vector, and the
  published formulas. The typed keys of the tests may now hold `{+/-}`.

## New in 2.3.4d

The same cartridge as 2.3.4 (`forth74.bin`, CRC 91E9, whose banner says
2.3.4), with the fixes Astra's review of 2.3.4c called for. Copy the new
`lib/ROTATE`, and `ADIFCHK` and `CASHCALC` from `apps/`, to the card,
and `tools/bpfile.py` to the computer; load them again rather than `OLD`
a dictionary saved before (see *Upgrading*).
The ROM has 12 bytes free, 7 of them for code.

- **Fixed: `ROTATE` could still write over the file it was backing up,**
  when its name was written another way that a drive reads as the same
  file. `2 ROTATE 100.LB2/ 100.LB` left both copies stale, as did
  `LOGBOOK`'s F given `100.LB2` with a blank after it and B with backups
  named `100.LB`. `ROTATE` now compares names as a drive reads them: the
  part after the device and any directories, with no blanks at either
  end and no dots at the end, in capitals or not. A name with nothing
  left that way, as `100.LB2/`, is refused with `Bad file name`, and so
  is a backup name over 18 characters, which was cut to 18. The whole
  last part counts, extension and all, so `100.FIELD.A1` with backups
  named `100.BACK.A` is no longer refused for ending in `A1`. `ROTATE`
  takes 139 bytes more, and `VERIFY`, `ROTATE` and `LOGBOOK` together
  leave 1108 bytes.
- **Fixed: `tools/bpfile.py` could write over the file it read,** when the
  two names were one file (`LOGADI` and `./LOGADI`, or a link): it now
  compares the files themselves. `pack` takes only LF, CR LF and CR for
  the end of a line (Python's `splitlines` also took six other
  characters), and `unpack` refuses a file that is not a whole number of
  records, a copy cut short, unless `--partial` asks for the last part.
- **Fixed: `ADIFCHK`** compared at most ten characters of a frequency, so
  that 10489.55001 and 10489.55002 were one contact; every character now
  counts, kept as two sums of its own. A field of blanks counts as
  missing, as an empty one does, and fields left at the end of the file
  with no `<EOR>` after them are shown as a contact with `no EOR`, and
  counted as short; they were not counted at all. With `ADIFCHK` alone
  there is room for 964 contacts' sums, from 994.
- **Fixed: `CASHCALC`** took an empty or blank amount (`,1`) in a file as
  0, and the file in place of the flows; it is now a bad record, and the
  flows stay. `0,1` is still a flow of nothing.
- **Documented:** keeping `RTC`'s clock and `ZONE` and still making
  generations, by loading `LOGBOOK` and `ROTATE` in turn after a marker
  (from Astra's review, and checked by a new test), and backing a long
  log up with `LOGBOOK` taken away, which in Astra's measurements read
  the drive about a fourteenth as often. The libraries guide's figures
  for `VERIFY` alone (5021 bytes, not 5038), for the grids `N` counts,
  for `AGENDA` with `ROTATE` and for the backup times are measured again.
- **New: the website,** at
  [prstoetzer.github.io/Forth74](https://prstoetzer.github.io/Forth74/):
  the guides as web pages, made from the same sources as the PDFs, with a
  search over every heading and every word of the glossary; the release
  notes; getting started, downloads and questions; and pages on Forth in
  general, from what it is and a tour of the language to how a Forth
  works inside, writing it well, its standards, other languages, its
  terms and where to learn more, every example in them typed at the
  emulated TI-74. `docs/build_site.py` makes it; the repository checks
  that it is up to date and its links whole, and `tests/run_all.py` runs
  its examples.
- New tests: `ROTATE-NAMES` for the libraries, with `ROTATE-BP` checking
  a `/` after the name; `REVIEW-2.3.4C` and `LOGBOOK-MARKER` for the
  applications; `BPFILE` and `CASHCALC-OPEN` take the review's cases.
  Those for the fixes fail on 2.3.4c.

## New in 2.3.4c

The same cartridge as 2.3.4 (`forth74.bin`, CRC 91E9, whose banner says
2.3.4), with the fixes Astra's review of 2.3.4b called for. Copy the new
`lib/ROTATE` and `lib/VERIFY`, and `DOS`, `LOGBOOK`, `ADIFCHK` and
`CASHCALC` from `apps/`, to the card, and load them again rather than
`OLD` a dictionary saved before (see *Upgrading*).

- **Fixed: `ROTATE` could write over the file it was backing up.** With
  the file named as one of the generations, `2 ROTATE 100.LB2 100.LB`,
  moving the copies along wrote over it first, and the copy was then
  compared with what had been written over it, and passed. `ROTATE` now
  refuses a file whose name, without device or directory, is a
  generation's, capitals or not (`Source is a backup`), before anything
  moves. A file that was not there moved the older copies before its
  error; now it moves nothing, and when there is no first generation the
  older ones are left alone. `ROTATE` takes 196 bytes more.
- **Fixed: copies of a file with an empty line failed on a HEXTIr.**
  `WRITE-LINE` writes an empty line as one space, which a HEXTIr keeps,
  so `COPY`, `MV`, `BACKUP` and `ROTATE` stopped with `Copy differs` or
  `Backup differs`. `DOS` and `VERIFY` now compare a line of one space
  as an empty one.
- **Fixed: `LOGBOOK` misread an ADIF value with a type.** `<call:4:s>w1aw`
  was read as `S>W1`, and a value could run past the end of its line; a
  value is now taken from after the `>`, past a type, and no further
  than its line. N shows `0+` grids when there is no room to count any.
- **Fixed: `ADIFCHK`** took an empty field (`<MODE:0>`) for one that was
  there, and, with no band, two contacts in the same minute on 14.050
  and 28.050 MHz for one. An empty field now counts as missing, and with
  no band the frequency as written is compared.
- **Fixed: `CASHCALC`** read a count of 4294967297 periods in a file as 1,
  and took the file in place of the flows; a count of more than five
  digits is now a bad record, and the flows stay.
- **Where text and the BackPack's records meet.** On a BackPack, records
  the TI-74 adds to a file made on a computer run on from its lines:
  `LOGBOOK` adding to a computer's log missed grids and dates. Copy such
  a file with `DOS` first, which writes it as the drive's records, or
  use the new `tools/bpfile.py pack` on the computer (`unpack` turns
  records back into lines); the manual, the `DOS` chapter and `LOGBOOK`'s
  section say so. A computer's file whose first line has exactly 128
  characters reads on a BackPack as that line and an empty one, and on
  any drive a line of exactly 128 characters loses the spaces at its end:
  both come from telling lines and padded records apart, and are
  documented. Mending the first needs the cartridge, and waits for a
  release that changes it.
- `LOGBOOK` no longer fits with `RTC`, `VERIFY` and `ROTATE` all loaded:
  it fitted with no bytes to spare, where B could not run and N counted
  no grids. The libraries guide gives the two pairings to use, and a test
  checks that both leave room for B; its figures for `LOGBOOK`, `AGENDA`
  and the backups are measured again.
- The manual said that a HEXTIr takes an empty line for the end of a
  file; the HEXTIr's firmware sends it as an empty record, and the
  manual and the TI-74 reference now say so.
- New tests: `ROTATE-SAFE`, `ROTATE-BP` and `VERIFY-BLANK` for the
  libraries, `REVIEW-2.3.4B`, `BPFILE` and `LOGBOOK-ROOM` (in place of
  `LOGBOOK-ALL`) for the applications, and a seventh bad file for
  `CASHCALC`.
- The ROM has 12 bytes free, 7 of them for code.

## New in 2.3.4b

The same cartridge as 2.3.4 and 2.3.4a (`forth74.bin`, CRC 91E9, whose
banner says 2.3.4): the applications that look for typed text take it
in capitals or small letters, and the books say where case counts. Copy
the new `SATTRACK`, `ORBITAL`, `LEDGER` and `LOGBOOK` to the card.

- **Fixed: text typed to find something had to match the capitals.** The
  TI-74 types small letters unless SHIFT is held or UCL is on, so
  `LOAD iss` found nothing, and `PASSES` showed a table only for a
  capital T. Now `SATTRACK`'s `LOAD` and `ORBITAL` find a satellite
  whatever the case of the text or of the name in the file, and show
  names in capitals, and T or t shows a pass table. `SATTRACK` still
  takes 6070 bytes, the room coming from small savings elsewhere in it
  (`docs/SATTRACK-line-by-line.md` has them). `LEDGER`'s F finds entries
  whatever the case, and its C counts `Food`, `FOOD` and `food` as one
  category. `LOGBOOK` reads a log's tags and calls in either case, so a
  log from a program that writes them in small letters is listed, looked
  up and counted.
- **Documented: capitals and small letters.** A new appendix of the
  manual says where case counts, and the libraries guide has a section
  on the libraries and applications. Names and numbers never mind case;
  text keeps it (`COMPARE`, `SEARCH`, `ENVIRONMENT?`'s queries); both
  drives find a file whatever the case of its name, and the BackPack puts
  commands and names into small letters; the HEXTIr compares catalogue
  patterns letter for letter.
- A new test runs the four applications with small letters, and the
  test of `PASSES` presses t.
- `LOGBOOK`'s room with `RTC` loaded is given as it is: 2.3.4a's `RTC`
  takes 40 bytes more, so with `RTC`, `VERIFY` and `ROTATE` all loaded,
  `LOGBOOK` fits with none to spare, and a new test checks that it still
  loads; with `RTC` and `VERIFY`, a backup of a long log takes about
  twice as long as the books said. Reading logs in capitals costs
  `LOGBOOK` nothing: its `UPPER` is shorter by as much.
- The ROM has 12 bytes free, 7 of them for code.

## New in 2.3.4a

The same cartridge as 2.3.4 (`forth74.bin`, CRC 91E9, whose banner says
2.3.4), with `RTC` and `DOS` mended for the drive tested, and documents
corrected after that drive was looked at closely.

- **Fixed: setting the clock of a BackPack drive.** The Universal
  BackPack Drive's firmware takes `tmset` with the time on the same
  line, `tmset 15,12,2026,16,45,0`, and answers `tmset` alone with
  status 16, the I/O error 16 that 2.3.4's `SET-TIME` got: the HEXBUS
  adapter's manual has the time on a second line. `SET-TIME` sends it on
  the same line, which was tried on a TI-74. The drive's clock then held
  the time it was given and did not move on, and did the same when set
  from the drive's own console, so the fault is the drive's: the
  firmware read here (V1.20 RC; the drive tested runs V1.37) writes a
  stray byte into the clock chip's control register when it sets the
  clock, which can take the chip off its crystal.
- **Fixed: `DOS`'s copies on a BackPack.** The drive opens only a plain
  8.3 name, in the directory it is in: its firmware refuses
  `../LOGDEMO` with status 1, the I/O error 1 the copies met. `DOS` now
  takes the drive to a file's own directory and opens the bare name, and
  takes it back to `DOS`'s directory before every other command, since
  listing a directory leaves the drive there; it takes 247 bytes more.
  It passes under emulation, with a drive that refuses names as the real
  one does, and has yet to be tried on a TI-74.
  The first try had also met a directory named like a file: the
  walkthrough made a directory `WORK` on a card that held the dictionary
  `SAVE 100.WORK` had written, so `MD WORK` and `CD WORK` failed (I/O
  error 23). The walkthrough's directory is `DEMO` now, and the libraries
  guide warns of the clash.
- **The drive tested is the Universal BackPack Drive** (UBPD), not the
  BackPack Drive+ the documents named: the UBPD has the BPD+'s hardware
  and firmware for many machines, the Hexbus among them (the drive
  tested runs *Universal Backpack V1.37*; Soigeneris's files hold V1.20
  RC, which was read). What the documents give as measured on a BackPack
  was measured on a UBPD; the TI-74 reference has a section on it, from
  its manual (the *Backpack+ TPDD Drive Manual*, version 1.7) and its
  firmware, read for how it takes each command: the line put in lower
  case and cut into words at spaces and commas, its statuses (23 for a
  command that fails), `ls` with a directory, the clock, which keeps
  only the year's last two digits, the console's date order, and
  updating the firmware. Whether the BPD+ does the same is not known.
- The emulators' BackPack (`tools/tms7emu.py` and `emulator/`) takes
  commands and names as the UBPD's firmware does, with its statuses and
  its answers (`15,12,2026,16,45,0` for the time, `NAME,640,F` for an
  entry).
- The TI-74 reference follows version 1.2 of the HEXBUS adapter's
  manual: the adapter's console and its `patch`, which reaches the
  drive's own console through the USB port; loading and saving
  programs over USB (`OLD "26.n"`, `SAVE "26.name"`); and the drive's AA
  cell, without which no file operation works.
- Every book's colophon said that Forth74 had not yet run on a TI-74; it
  says now that it has, and the cartridge programming guide that its
  steps were carried out with a T48 and minipro on a Mac.
- The ROM has 12 bytes free, 7 of them for code.

## New in 2.3.4

The first runs on a TI-74, with a Soigeneris cartridge and the Universal
BackPack Drive, and what they found.

- **Fixed: files on the BackPack drive.** The BackPack does not send a
  file a line at a time, as the HEXTIr and the emulators' drives do: it
  sends the file as it lies on the card, in blocks of the record length
  the `OPEN` asks for (128), with the ends of the lines wherever they
  fall. BASIC meets the same blocks: in a test of 2026, `LINPUT #` gave
  96, 128 and 32 characters for record lengths of 96, none and 32. So
  `INCLUDE` ran lines together (`HELLO` stopped in its second block with
  `Stack empty`), and `OLD` refused every dictionary `SAVE` had written
  (`Bad image`). It sends the last block whole, too, with FFh after the
  end of the file, which the TI-74 shows as a line of full blocks.
  It keeps what is written as fixed records, too: each padded with
  spaces to 128 characters, with no end of line, and an empty one not at
  all (records of 0, 127 and 128 characters made a file of 256 bytes).
  `READ-LINE` now puts the lines back together: in a file opened by
  name, a line ends at CR, LF or CR LF, and runs on from one block into
  the next; FFh, or an empty block, ends the file; and a record of 128
  characters that is a line loses the spaces at its end. `WRITE-LINE`
  writes an empty line to a file as one space, which the BackPack pads
  to a blank record that comes back empty (a HEXTIr, whose firmware takes
  an empty line for the end of the file, reads past it). So files made
  on a computer
  go onto the card as they are, whatever their line endings, and files
  Forth74 writes there read back as written. `OLD` and `BLOAD` pass over
  blanks at the end of a record and over empty records. The emulators'
  BackPack (`tools/tms7emu.py` and `emulator/`) reads and writes in the
  same way, and the tests go through it.
- **Timing measured on a TI-74.** Code in the cartridge runs about 5.3
  times slower on the TI-74 than the emulators count (`100 TICKS` took
  55 seconds, not 10.5), so `10000 MS` took 54 seconds. `MS`'s inner
  loop makes 28 passes, where it made 177, and `10000 MS` takes 10
  seconds on the TI-74 (about 1.9 under emulation). `DWELL` starts at
  250 polls, not 400: a poll of the keyboard takes about 4 ms, so the
  pause after a line is about a second, as meant.
- `ENVIRONMENT?` takes its answers from a table: the same answers in
  178 fewer bytes, which made room for the new `READ-LINE`.
- The cartridge's CRC and ROM id are new, so `OLD` refuses dictionaries
  saved under 2.3.3: load the sources again and `SAVE` anew.
- The ROM has 12 bytes free, 7 of them for code.
- **Not yet working with the BackPack:** copying with `DOS` gives file
  errors, and setting the drive's clock with `RTC` gives I/O error 16.
  The file words themselves pass on the TI-74, so the fault is likely
  in the programs; it is being looked into.

## New in 2.3.3

Fixes from a review of 2.3.2, and the three additions it suggested;
each fix has a test that reproduces what the review found. The
cartridge is built again so that its banner says 2.3.3. Its code is the
same as before, but the new banner gives the image a new CRC (29FE) and
ROM id (3A4C), so `OLD` refuses dictionaries saved under earlier
versions, as after every new build: load the source files again and
`SAVE` a new dictionary.

- **Fixed: a drive error could let `COPY`, `MV` and `BACKUP` write over
  a file.** When the first look at the destination failed with status 5,
  "already open", `DOS` and `VERIFY` took the failure for "no such
  file", and wrote over it. Now only status 3, no such file, lets them
  make one; any other answer stops them with its error, and the file
  there is left as it was.
- **Fixed: different records could pass for the same.** `VERIFY`
  compared a 16-bit checksum of each record, which `Item AP` and `Item
  B1` share, so it called the two files the same, and `BACKUP` left the
  older copy in place as up to date. Both compare the records
  themselves now, character by character, and so does `DOS` when it
  reads a copy back, part by part. `DOS` likewise took the names `AP`
  and `B1` for one file, from a checksum of their paths; it compares the
  whole paths. `VERIFY` is 92 bytes smaller for it, and `DOS` 31 larger.
  Exact comparison has a cost when memory is short: a part of one file
  held in memory may be a record or two, and each part means reading a
  file again from its start. So the two files now take turns, the one
  just compared reading on into memory, and only one is read again
  each time, which halves the time; the libraries guide gives the times
  for a 300-contact log, from 40 seconds with `VERIFY` alone to 26
  minutes for a backup with `RTC`, `VERIFY` and `LOGBOOK` loaded.
- **Fixed: `AGENDA` never came back from N with no appointments**, with
  no file or after the last was purged: sorting none ran a loop 65 535
  times. It shows `Nothing`. `TABLE`'s `LOOKUP` and `INVERSE` had the
  same loop, over memory past a table of fewer than two points; they
  stop with `Two points needed`.
- **Fixed: `CASHCALC` read the counts `1x` and `65537` as one period**,
  and replaced the flows with the file's: a character left over was
  masked away, and the count's high cell dropped. Both are refused now,
  and the flows kept: `Bad record n; kept the flows`.
- **Fixed: `SATTIME` left `BASE` decimal when no clock answered.** It
  turns decimal only once a clock has been read.
- **New in `SATQSO`**: each caller shows how long the contact would take,
  to the nearest 10 seconds, so that the choice before LOS rests on what
  the player sees. The scores the guide gives for the game numbered
  1234, 29 grids for working every caller and 37 for working the new
  grids whose length fits, come from a model that sees only that.
- **New: `ROTATE`**, a library: generations of backups, `name1` the
  newest, each copy compared, the oldest written over only when the
  file has changed. `LOGBOOK` and `AGENDA` keep three with B when it is
  loaded after `VERIFY`; `AGENDA` has B for a backup now as well.
- **New: `ADIFCHK`**, which checks an ADIF log, `LOGBOOK`'s or another
  program's: contacts lacking a call, date, time, band or frequency,
  mode, or a satellite's name, and contacts logged twice.
- **One version everywhere**: a repository check makes the cartridge's
  banner, the books' version and the newest release notes agree, and
  every banner the books quote the cartridge's own (2.3.2 had shipped
  with 2.3.1's banner).
- **Documents**: all ten PDFs are made again for 2.3.3. The manual has
  a new appendix, a history of Forth: Chuck Moore's interpreter for
  satellite orbits in 1958, the radio telescope at Kitt Peak, FORTH,
  Inc., the Forth Interest Group, the standards, Forth processors, Forth
  in space and in firmware, and where Forth works today, with a
  timeline of its uses. The libraries guide has sections on `ROTATE` and
  `ADIFCHK`, and new text on `DOS`, `VERIFY`, `LOGBOOK`, `AGENDA`,
  `CASHCALC`, `SATQSO`, `SATTIME` and `TABLE`; the cards have `ADIFCHK`.
  The manual's introduction and the tutorial's last chapter count the
  libraries, applications and examples as they now are.
- The ROM has 56 bytes free, 51 of them for code.

## New in 2.3.2

Fixes from a review of 2.3.1, and the additions it recommended; each fix
now has a test. The ROM is unchanged: `build/forth74.bin` is 2.3.1's
(CRC 5DC0), its banner still says 2.3.1, and dictionaries saved under
2.3.1 still load. Everything new is in the files loaded from a drive,
the emulators and the documents.

- **Fixed: `DOS` lost a file copied or moved onto itself.** `COPY A /`
  and `COPY A ./A` cut a file of 4500 bytes to 2000, and `MV B 100./B`
  deleted it. `COPY` and `MV` now work out where a destination really
  is, directories, `.`, `..` and capitals included, and stop with `Same
  file` for the source under another name and with `Exists` for any file
  already there (`DEL` it first). A copy on a drive is read back, its
  records counted and summed, before it is reported (`Copy differs`);
  `MV` deletes the old file only after that, and moves files only
  between drives (`Disks only`), never to a printer or a port.
- **Fixed: `DOS` in `HEX`.** `HEX COPY 100.F 100.FF` kept only the last 5
  of 45 records and `HEX MV` deleted the source, since 100 was read as a
  hexadecimal number and so was no drive. Device numbers and counts are
  decimal now, whatever `BASE` is, and each part of a long copy is added
  to the end of the copy.
- **Fixed: a deep `CD` changed directory before it said `Too deep`.** The
  whole path is checked first.
- **Fixed: `FILER` listed 131 of 181 entries and said nothing.** It reads
  a long directory a page at a time, the arrows going on past either
  end, and shows each entry's place of the whole, as `12/181`.
- **Fixed: `CASHCALC` kept part of a file that failed to open**, after
  clearing the flows it had. It checks every record first, and keeps the
  flows if one is bad: `Bad record n; kept the flows`.
- **Fixed: `RTC` in `HEX`.** The year 2026 was read as 8230, `NOW` showed
  nothing and a BackPack gave 255: the clocks' numbers were read in the
  current base. Every word works in decimal and leaves `BASE` as it was,
  after an error too. `SET-TIME` refuses a time that cannot be, such as
  29 February 2025, with `Bad date`, since a DS1307 clock would keep it.
  The example `CLOCK` had the same fault in `HEX`, and reads and shows
  the clock in decimal now too.
- **New in `RTC`: `UTC&DATE` and `ZONE`**, the time in UTC from a clock
  on local time, the date moving with it across midnight, a month's end
  and a year's end; and `LEAP?` and `MDAYS`, as `DATES` has them.
- **New: `VERIFY`**, a library: `FILE-SUM`, a file's records and
  checksum; `VERIFY a b`, whether two files are the same, or the first
  record where they differ; `BACKUP a b`, a copy read back before it is
  reported.
- **New in `LOGBOOK`**: with `RTC` loaded first, each contact's date and
  time from the clock, in UTC, to keep or change (a changed time asks
  the date too); with `VERIFY`, B backs the log up and checks the copy.
  `N` counts as many grids as memory holds, about 740 rather than 300,
  since it keeps the list only while it counts: `LOGBOOK` takes 1100
  bytes less, and `RTC` and `LOGBOOK` together leave 1587. `LOGBOOK`
  works in decimal, whatever `BASE` is.
- **New: `SATTIME`**, which sets `SATTRACK`'s clock from the HEXTIr's or
  the BackPack's clock. It defines nothing, and takes away even the mark
  `INCLUDE` leaves, so it fits in the 40 bytes `SATTRACK` leaves, however
  often it is included.
- **New: `AGENDA`**, appointments by date and time in a file, shown in
  order with the day of the week; and **`SATQSO`**, a game for the
  one-line display: stations worked through six satellite passes before
  each sets, the grids worked scored. Its clock is simulated, so it needs
  no clock, and the same number always brings the same game.
- **Emulators**: the clock lost the fraction of a second it was set at,
  so midnight on 1 January 2030, set at .750 s, read 23:59:59 on 31
  December 2029 (most likely also why a run of the emulator's own clock
  test had failed); both emulators now keep the whole offset, when set
  and when their preferences are read again. Both take a date as the
  HEXTIr does: six fields, any day from 1 to 31 (29 February 2025 is 1
  March), and names in capitals or not, as FAT has them.
- **Documents**: the `DOS` chapter's first session wrote the file it
  copies, which it had found left by another example (8 differences from
  a fresh checkout), and the books' sessions now run with only the files
  a fresh checkout has. The libraries guide has sections on `VERIFY`,
  `SATTIME`, `AGENDA` and `SATQSO`, and new text on `DOS`, `RTC`,
  `LOGBOOK` and `CASHCALC`; the program cards have the three new
  applications.
- The ROM has 56 bytes free, 51 of them for code.

## New in 2.3.1

Disk commands and a file browser for the drives, the date and time from
their clocks, a technical reference to the TI-74 itself, and a fix to
the assembler's line numbers.

- **New: `DOS`**, disk commands at the Forth prompt: `DIR` (with a path,
  or a pattern on a HEXTIr), `CD` (which also shows where it is), `MD`,
  `RD`, `COPY`, `MV` and `REN`, `DEL`, `MORE` to show a file, `DRIVE` to
  choose one, `VER`, and `SEND` and `ADAPTER` for the commands it has no
  word for (renumbering a HEXTIr, the Soigeneris adapter's ports).
  `FILER` goes through a drive with the arrow keys: ENTER opens a
  directory or shows a file, LEFT goes back up, and D, R, C, M and N
  delete, rename, copy, move and make a directory. It knows the HEXTIr,
  with its `$` catalogue and command channel (whose commands the TIIF2
  also takes); the
  BackPack drive of the Soigeneris adapter, with its `ls`, `cd`, `md`,
  `rd` and `rn`; and drives with neither, which can still copy, rename
  and delete. One file can be open at a time, so `COPY` reads as much as
  memory holds, writes it, and comes back for the rest: files of any
  length, to another file, directory, drive, printer or serial port.
- **New: `RTC`**, a library: `TIME&DATE`, `SET-TIME` and `NOW` from the
  HEXTIr's clock (device 230) or the BackPack's (`tm` and `tmset` on its
  command channel), found by itself.
- **New: the TI-74 technical reference**,
  `docs/TI-74-Technical-Reference.pdf`: the hardware, with the pin-outs
  of the cartridge slot and the DockBus and the bus's timing from TI's
  *Technical Data Manual*, the instruction set with an opcode map, the
  ROMs, every routine of `TRAP 20`, the traps and the jump table, the RAM
  and the registers, the display and the keyboard with every key's code,
  input and output down to the wires with all of TI's commands and
  status codes, cartridges, the device numbers, TI's peripherals, the
  HEXTIr, the Soigeneris HEXBUS adapter and its BackPack drive, and the
  TIIF2; every fact with its source.
- **Fixed: `ASM` reported mistakes on the wrong line after a line of
  exactly 80 characters**, which `READ-LINE` with an 80-byte buffer
  follows with an empty line; a longer line came in pieces, each
  assembled as a line. It now reads 81 bytes and stops with
  `Line n: too long` for a line over 80 (reported in review). `CASHCALC`
  likewise refuses a record too long for its buffer rather than reading
  it in pieces.
- **Emulators**: the drives of both have directories, the `$` catalogue
  and the command channel of a HEXTIr, or answer as a BackPack drive or a
  drive with neither, and device 230 is the HEXTIr's clock: the
  computer's time in the emulator (the Peripherals page offers
  `backpack`, `plain` and `clock`), a time of the test's choosing in the
  model. `examples/DEVICES` therefore finds drive 100 as storage.
- **Documents**: a chapter on `DOS` and a section on `RTC` in the
  libraries guide; directories, the catalogue and the clock in the
  manual's files chapter; a card for `DOS`; the new `too long` in the
  assembly guide. The developer's guide had BASIC's program at the
  bottom of its memory: it sits at the top and grows down, as TI's
  *Technical Data Manual* draws it and the emulator shows.
- The ROM has 56 bytes free, 51 of them for code.

Dictionaries saved with `SAVE` by 2.3.0 or earlier are refused by `OLD`,
as after every new build: load the source files again.

## New in 2.3.0

Fixes from an engineering review of 2.2.1, which ran the code against 35
checks; each of them is now a test. Also an assembler and a monitor that
run on the TI-74, with a guide to assembly language; seven programs that
draw on the display; an orbit analyser; five libraries; a game; a card
for every program; and tests that are harder to fool.

- **New: assembly language on the TI-74.** `ASM` assembles a TMS7000
  source, in the notation `tools/tms7asm.py` takes, from a file on the
  drive into memory in two passes: labels, constants, expressions, every
  instruction and form, `ORG DB DW DS END`, and a message with the line
  number for each mistake. `CODE-FILE` makes a Forth word from a source,
  and `RUN` and `ROUTINE` call a routine by name. Three of its loops run
  in machine code of its own, which makes it four times faster: a
  55-line program assembles in about ten seconds. `MONITOR` shows,
  changes, fills, copies and searches memory in hex, disassembles code,
  sets registers and calls routines. They are built on two new
  libraries, `OPCODES`, the mnemonics, and `DISASM`, a disassembler that
  matches MAME's for all 256 opcodes. The tests assemble every form of
  every instruction with both assemblers and compare the bytes.
- **New: `asm/`**, examples in assembly language: two routines for
  `MCALL`, two code words, and two whole programs, one driving the
  display controller and one calling the operating system for the
  keyboard and display; and `ASMCODE`, the source of the assembler's own
  machine code, which the tests check it carries.
- **New: the assembly language guide**, `docs/Forth74-Assembly-Guide.pdf`:
  the TMS70C46, every instruction with its flags and cycles, writing,
  assembling and running machine code from Forth, the monitor, the
  examples, whole programs, and assembling on a computer. Its sessions
  are checked against the emulated TI-74 like the other books'.
- **New: program cards**, `docs/Forth74-Program-Cards.pdf`: a card the
  size of the reference card for each of the 43 examples and the 18
  applications, with how to load and start it, its words or keys, and a
  session, and an index card.
- **New: `tools/tms7asm.py --bload`** writes the bytes as the hex text
  `BLOAD` reads.
- **Fixed: a documented line that lost its loads.** `COLD` starts
  Forth74 again, so nothing after it on the line is done; the libraries
  guide's `GRIDSET` example put its loads there. The glossary now says
  so.

- **Fixed: a definition that ran out of room could leave its name.**
  `VARIABLE`, `CREATE`, `:` and the other defining words look for room
  before they take any: a header needs its name's length and 16 bytes,
  `BUFFER:` its buffer and 40. A definition that does not fit takes
  nothing, and `HERE`, the newest word and every lookup are as they were.
  The ROM space for the check came from writing the kernel's error
  checks more compactly.
- **Fixed: `LOGBOOK` could start the log afresh after a drive error.**
  Only a log that is not there at all is started again; any other error
  is shown, and nothing is written. BREAK in a note no longer leaves
  capitals off for the next contact, and `N` shows `300+` when there are
  more grids than it keeps.
- **Fixed: two applications hid Forth74's `SAVE`.** `LOGBOOK`'s and
  `CASHCALC`'s are now `SAVE-QSO` and `SAVE-FLOWS`. A new test checks
  that no library, application or example redefines a ROM word; it also
  found `INPUT`'s `FMAX`, which hid the float `FMAX` from everything
  loaded after it (now `FLIM`), `LEDGER`'s `FIND` (now `FIND-TEXT`),
  `FILTER`'s `R0` (now `Z0`) and `MASTER`'s `CODE` (now `HIDDEN`).
- **Fixed: `QSOLOG` wrote into `LOGBOOK`'s source file.** Its own file is
  now `100.QSODATA`.
- **Fixed: `SATTRACK`.** A geostationary satellite's range and height
  show in full (they passed the largest cell); `Visible` needs the
  satellite above the horizon; `GRID` takes the centre of a
  4-character square, as the guide said; a time that rounds to midnight
  shows as 00:00:00 the next day, not 24:00:00; and `STEP` can be any
  length (above 28 seconds the clock could jump back). `SKY`'s `GRID`
  takes the centre too.
- **Fixed: `tools/omm2sat.py`.** `--select 7530` finds a TLE numbered
  07530, the frequency file matches it too, and an empty downlink stays
  empty instead of taking the uplink's place.
- **Fixed: the editor.** An 80-character line no longer comes back as
  two; a file with a longer line is refused (`Line over 80`); a file that
  will not do leaves the source and the name it is saved under as they
  were; and the file is closed after any error.
- **Fixed: `CSV`** dropped the end of a record over 128 characters and
  reported success. It now throws -18 and starts the record again, and
  refuses a text field with a quote in it; `,#` leaves `BASE` alone.
- **Fixed: money.** `IRR`, `SOLVE-I` and `YIELD` find an answer that is
  exact at an end of the range; a failed `MIRR` no longer changes the
  next results; `SOLVE-I` and `YIELD` leave `I%YR` and `YLD%` as they
  were when there is no answer; an empty set of flows is refused (-24); a
  bond at a yield of 0 has a price; `LEDGER` refuses a thirteenth
  category instead of adding it to the twelfth; `TVMCALC` works nothing
  out after `Bad number`; and `SOLVER` finds a root at an end of its
  range.
- **Fixed: maths.** `FIT` keeps the small differences of points far from
  zero; `TIME` goes to 32 767 hours; `BIGINT` shows a zero product as
  `0`; `CUBIC` gives a repeated root as often as it occurs, so
  (x - 1)²(x - 2) gives 1 1 2, not a complex pair.
- **Fixed: games.** `LUNAR` lands a lander that meets the ground part way
  through a turn, instead of letting it climb back out; `HANGMAN` plays
  a word given in lower case.
- **Fixed: the emulator** reads a serial line up to its first line end
  and keeps the rest of a long one, and keeps a text file whose first
  line begins `TI74FILE` so that it reads back as written.
- **Changed: the ROM id is a hash of the image**, not of the sources: the
  same image always has the same id, and any change to the code gives a
  new one.
- **New: seven programs for the display** in `apps/`, built on the seven
  characters a program can draw. `GRAPH` draws a formula in X, or a
  field of a file, as a graph 35 dots wide, and steps along it showing
  each point's value; it compiles the formula once for the drawing, so
  that `SIN(X)` takes 6 seconds instead of 13. `GLYPH` designs
  characters dot by dot, tries them, keeps them in a file as source for
  `DEFCHAR`, and shows the TI-74's own characters with their codes.
  And five games: `METEOR`, a satellite steered through a meteor
  shower; `POKER`, video poker (jacks or better) with the suits drawn;
  `BLACKJACK`, twenty-one against the dealer, its hidden card face
  down; `SLOTS`, a fruit machine of three reels that pays back 94% of
  what is bet; and `YACHT`, the dice game, with the dice drawn.
- **New: `ORBITAL`**, what a satellite's elements say about its orbit,
  from `SATTRACK`'s element file: its type (LEO, MEO, GEO, Molniya and
  the rest), size and shape, apogee and perigee heights and speeds, the
  diameter of its footprint, how fast its node and perigee turn, whether
  it is sun-synchronous, how fast it sinks, how far west the next track
  falls, and the longitude a geostationary satellite stands over.
- **New: `CANVAS`**, a picture 35 dots by 7 drawn dot by dot, shown with
  characters 0 to 6, and changed a character at a time.
- **New: `OPCODES` and `DISASM`**, the TMS7000's mnemonics in tables, and
  machine code shown as instructions, for `ASM` and `MONITOR`.
- **New: pictures of the display** in the libraries guide, of the
  screens the new programs leave as the emulated TI-74 showed them when
  the book was made: a `screen` block in a chapter's source is typed at
  the emulator, and its display drawn with the characters the program
  made.

- **New: `BITSET`**, sets of numbers a bit each, and **`GRIDSET`**, which
  counts every grid square in `LOGBOOK`'s log, however many.
- **New: `RELAY`**, a game: a ring of seven stations to bring back on
  the air.
- **New tests:** checks across the repository (`tests/t_repo.py`); the
  emulator's peripherals (`tests/t_emulator.py`); every defining word at
  every free size near its limit; lines and records at their limits,
  once a release; expected results where there were none; both stacks
  empty at the end of every library and application test; programs that
  share a drive; and the sizes in the documents, measured by
  `tools/sizes.py`. The suite runs on GitHub on every push.
- The ROM has 56 bytes free, 51 of them for code.

Dictionaries saved with `SAVE` by 2.2.1 or earlier are refused by `OLD`,
as after every new build: load the source files again.

## New in 2.2.1

`SEE` and BREAK, from a review of how their output looks on the display.

- **Fixed: `SEE` listings read oddly.** A branch could end one display
  line and its address start the next; an execution token compiled by
  `[']` or `POSTPONE` showed as a number, negative for a word in the
  cartridge; a long string could leave its `S"` alone at the end of a
  line; loops showed as `(DO) $hhhh` and `(LOOP) $hhhh`; and every
  listing ended in `EXIT`. Now a branch and its address stay together, a
  token shows as `['] name`, a string that does not fit after what is on
  the line starts the next one with its `S"`, `DO`, `?DO`, `LOOP` and
  `+LOOP` show as written, and the listing ends with `;`.
- **Fixed: BREAK appeared after whatever it cut short.** The message went
  on the end of the display line, so that `: T 1 2 3 BREAK` looked like
  part of a listing, and `ABBREAK` like one word. The display is now
  cleared first, and `BREAK` shows alone.
- The ROM has 14 bytes free.

Dictionaries saved with `SAVE` by 2.2.0 or earlier are refused by `OLD`,
as after every new build: load the source files again.

## New in 2.2.0

Libraries, applications and benchmarks, all loaded from a drive, so that
the cartridge's ROM, which has 21 bytes left, pays nothing for them; and
the TI-74 comes back on in Forth.

- **New: the TI-74 comes back on in Forth.** Switched off in Forth74,
  with OFF or by the TI-74's own switch-off after about nine minutes, it
  now comes back on in Forth74, warm, with the dictionary as it was. The
  cartridge header asks the TI-74 to start the cartridge at power-on, as
  Learn PASCAL's does, through a hook keyword, `@F`, which starts Forth
  only when Forth74 was what switched the TI-74 off. After `BYE`, or the
  RESET button, the TI-74 comes back on in BASIC as before, so a BASIC
  program in memory is never written over by switching on. Checked under
  TI's own power-on code in the emulator.
- **Fixed: switching off in a key wait could lose changes.** OFF while
  `KEY` waited switched off without sealing the dictionary again, so a
  variable a program had changed since the prompt made the next entry
  cold. OFF now seals first.
- **New: 27 libraries** in `lib/`: `STRINGS` (string variables, `&`,
  `LEFT$`, `SEG$`, `POS` and the rest of BASIC's string functions),
  `FORMAT` (`STR$` and `PRINT USING`), `INPUT` (prompts and fields with
  validation and defaults), `ARRAYS` (up to eight dimensions, with bounds
  checking), `FORMULA` (algebraic notation: `F( 3*X^2 - 2*X + 1 )`, at the
  keyboard or compiled), `EDITOR` (a source editor for writing programs on
  the TI-74 itself), `TEXT`, `CSV`, `SORT`, `TABLE`, `BASES`, `BIGINT`,
  `POLY`, `VECTOR`, `ODE`, `FIT`, `PROB`, `CONST`, `RANDOM`, `LCD`,
  `GAMES`, `TIME`, `DATES`, and for money `FINANCE` (the time value of
  money), `CASHFLOW` (NPV, IRR, MIRR, payback), `BUSINESS` and `BONDS`.
- **New: eight applications** in `apps/`: `SATTRACK`, a satellite tracker
  and pass predictor by G3RUH's Plan13 method, reading OMM (GP) elements,
  with live azimuth, elevation and Doppler-corrected frequencies, pass
  predictions with sunlight and a table for pointing an antenna, and every
  satellite's next pass; `SKY` (the Sun and the Moon, twilight, phases,
  EME path loss); `SOLVER` (roots, integrals, derivatives and extremes of
  a typed formula); `LOGBOOK` (a station log in ADIF); and `TVMCALC`,
  `CASHCALC`, `BIZCALC` and `LEDGER`, financial and business calculators.
- **New: `tools/omm2sat.py`**, which turns GP data from CelesTrak,
  Space-Track or AMSAT's daily bulletin (OMM JSON, CSV or XML, or TLEs)
  into `SATTRACK`'s element file, with frequencies.
- **New: benchmarks**, `bench/`: fourteen algorithms in TI-74 BASIC and in
  Forth74, and `tools/bench.py`, which times both on the emulated TI-74.
  Forth74 is several times faster on whole numbers; on floating point the
  answer depends on the TI-74's slow-memory speed, still to be measured,
  and the guide has columns for times on a real TI-74.
- **New: the libraries and applications guide**,
  `docs/Forth74-Libraries.pdf`, and tests of every library and
  application (`tests/t_libs.py`, `tests/t_apps.py`), `SATTRACK`'s against
  a Python transcription of Plan13 and against SGP4.

Dictionaries saved with `SAVE` by 2.1.2 or earlier are refused by `OLD`,
as after every new build: load the source files again.

## New in 2.1.2

TI's own ROMs, read and run. A model of the whole TI-74 now runs TI's
operating system (`tools/ti74sys.py`), and every test and every example
in the documents passes under it as well as under the model. Running the
real thing found four mistakes that had been invisible to the model:

- **Fixed: on a TI-74, 2.1.1 would have shown all its output in the last
  column.** The OS's clear-display routine (17h) writes 31 spaces with the
  put-character routine, so it leaves the column register r83 at 30, not
  0; Forth74 relied on 0. It now sets r83 before every character.
- **Fixed: typed lines would have come back scrambled.** The OS's line
  editor keeps its line back to front, position 0 at 208Dh, as it keeps
  all text; Forth74 read it forward from 203Eh, and put the first key of a
  line in the wrong place. Both now follow the ROM.
- **Fixed: the OFF key, and the automatic switch-off, did nothing in
  Forth.** OFF at the Forth prompt, or while `KEY` or a full display
  waits, now switches the TI-74 off as BASIC does (the OS's routine 1Dh,
  after closing any open file), and so does the OS's own time-out after
  about nine minutes without a key, which before left the TI-74 on until
  its batteries ran down. OFF still stops a running program as BREAK does.
  Memory survives: after ON, `RUN "FORTH"` finds the dictionary.
- **Fixed: BASIC said `E14 Bad program type` after Forth.** `BYE` (and
  switching off) now has the OS set BASIC's memory up empty, as `NEW ALL`
  does, which leaves the dictionary where it is: `NEW ALL` is no longer
  needed before using BASIC, and `RUN "FORTH"` afterwards still says
  `warm` unless a BASIC program has been typed over the dictionary.
- **Settled: the keyboard poll.** Routine 13h returns B = 00h for a new
  key, 01h for a key still held, FFh for none; 2.1.1's reading stands.
  BREAK is E7h and OFF E6h.
- The sample cartridge (`devkit/hello.asm`) had the same column and line
  mistakes, and its second keyword could not be found by `RUN`: each entry
  of the keyword table links to the one before, which TI's one-keyword
  cartridges never showed. All fixed, and `mkcart.py info` now follows
  the links as `RUN` does.
- **New: a TI-74 emulator** (`emulator/`), built on the same machine:
  your ROMs, in a browser window, with cartridges, DockBus devices and
  memory that survives.
- **New: `tools/ti74rom.py`**, which identifies your ROM images, lists the
  OS's routine table, traps, key tables and messages, and disassembles
  them, following the code.
- The developer's guide has a new chapter on the ROMs and new appendices,
  and its chapters on the operating system, the display and keyboard, the
  DockBus and the image were revised from the ROM: what every routine
  changes, measured; the line editor; the indicators bit by bit; the
  DockBus at the level of the wires; power-on and power-off; the keyword
  table's links; the error numbers.
- The ROM has 61 bytes free.

Dictionaries saved with `SAVE` by 2.1.1 or earlier are refused by `OLD`
(`Bad image`): keep the source of your programs and load it again.

## New in 2.1.1

Fixes from a review of 2.1.0; each was reproduced first, and each now has
a test. Then a change to the keyboard found while documenting the
cartridge architecture, and two new books.

- **Changed: the keyboard poll now reads the operating system's answer as
  a program proven on real TI-74s does.** After routine 13h, Forth74 2.0
  to 2.1.0 took B = FFh to mean a key, from the ROM reading made for
  Snek74. Cameron Kaiser's asmtrm, which has run on TI-74s, takes B = 0
  to mean a key just pressed, and could not work the other way round, so
  Forth74 now does too. Read the old way, `DWELL` pauses would end at once
  and `KEY?` would see keys that were never pressed. The emulator now
  models the poll as asmtrm uses it, and leaves rubbish in r92 when there
  is no key, as a test that nothing reads it then. The developer's guide
  gives a short program to confirm the point on a TI-74.
- **Changed: both E6h and E7h stop a program as BREAK.** The ROM reading
  had E6h as BREAK; asmtrm calls E6h the OFF key (which the TI-74 reports
  as a key) and E7h BREAK. So OFF now stops a program as BREAK does, as it
  does in asmtrm.
- **New: the example programs book** (`docs/Forth74-Examples.pdf`) and the
  **TI-74 cartridge developer's guide** (`docs/Forth74-Developers-Guide.pdf`),
  with `devkit/hello.asm`, a sample cartridge that the tests build and run.

- **Fixed: `WRITE-LINE` could change data still to be read.** The record
  `READ-LINE` is taking apart and the record being written share one
  buffer, so a write after part of a record had been read replaced the
  unread rest, and the next `READ-LINE` returned the written bytes, with
  every word reporting success. `WRITE-LINE` now gives -37 and writes
  nothing while part of a record is still waiting; read the rest first.
  `DOCKBUS` drops the unread rest, as its commands start afresh.
- **Fixed: records over 128 characters were cut short with no error.**
  `WRITE-LINE` and `DOCKBUS` now give -520 (`I/O error 8`, record too long)
  and send nothing.
- **Fixed: `BLOAD` took a line with an odd number of digits** (`123` and
  `12G` both loaded one byte, 12h). It now stops with `Bad image` on an odd
  count, on more than 64 digits a line, or on any character that is not a
  hex digit.
- **Fixed: a failed `:NONAME` kept its space.** Each `:NONAME 3 4 NOPE ;`
  cost 11 bytes. Its space now goes back, as a failed named definition's
  always did.
- `S" FLOATING-EXT" ENVIRONMENT?` now gives false: the IEEE binary words of
  that word set (`SF@`, `DF@` and their kind) are not there.
- `tools/flashcart.py` refuses an output file that is the backup or
  `build/forth74.bin`, which it used to overwrite. It is in the source
  archive of this release; it came just after 2.1.0's.
- Examples: `COPY` and `CRC16`'s `FILE-CRC` read with a 129-character
  buffer, so a 128-character record no longer brings an extra empty line
  (an extra record in the copy, a wrong CRC); `QSOLOG` and `TERM` do the
  same. `SATLINK`'s `DOPPLER` and `PASS` are now `MAXDOPPLER` and
  `SATPASS`, so it loads alongside `DOPPLER`, whose integer words have the
  same names.
- The math test checks `F**` against limits of its own. Over 660 arguments
  its worst errors were 50 and 469 units in the 16th digit, not the 23 and
  138 that 60 had shown, and the accuracy tables now say so.
- The manual's hardware checklist has more to try: records of 0, 127 and
  128 characters, a logbook kept across `BYE`, reads and writes in turn
  through a loopback plug, and the chip read back after programming.
- The room for all this came from eleven words that wait for the operating
  system or a device: they now share the inner interpreter's NEXT instead
  of each having a copy. The ROM has 100 bytes free (12 in 2.1.0).
- Examples: no line is longer than the 80 characters the keyboard takes,
  so every example can be typed in; `CRC16`'s note on XMODEM is put
  right (XMODEM's CRC starts at 0, this one at FFFFh).

Dictionaries saved with `SAVE` by 2.1.0 or earlier are refused by `OLD`
(`Bad image`), since they belong to a different ROM: keep the source of
your programs and load it again.

## New in 2.1.0

DockBus access that works with any device (see *Files and other DockBus
devices* below):

- **Fixed: the file words now address the device the spec names.** The PAB
  is built as TI's *Intelligent Peripheral Bus* specification describes
  it: the device number is taken from the spec (`100.NAME`, `20.B=9600`,
  `12`) and only the text after the period goes to the device. 2.0 and
  2.0.1 put device 1 into every PAB, sent the whole spec as the name with
  the wrong length, and used logical unit 0, which drives such as the
  HEXTIr take for a program LOAD or SAVE. By the specification, their file
  words would have reached device 1 (the cassette interface) on a real
  TI-74 rather than the drive. They were only ever tested against a model
  of the OS that shared the same mistake.
- `R/W` opens a file for update, so one open file can be both read and
  written, which is what a serial port needs. A fam of 3 opens for append.
- Specs can be up to 125 characters long (2.0 cut them at 18), enough for
  any serial setting.
- The record length a device offers is used, up to the 128 bytes the buffer
  holds.
- `DOCKBUS` ( c-addr u cmd fileid -- ior ) sends any command to the open
  device, with data: return status, restore, delete the open file, set
  options, transmit break, or a command of the device's own. An answer that
  carries data is read with `READ-LINE`.
- A serial port with nothing to send answers an empty record, which
  `READ-LINE` returns as an empty line, so a program can poll it.
  `examples/TERM` is a small terminal built that way.
- Device status codes follow TI's table: with no file open, `READ-LINE`,
  `WRITE-LINE` and `DOCKBUS` give `I/O error 4` (it was 13).

Machine code support (see *Machine code* below):

- `MCALL` now passes registers: it loads A, B and r2–r15 from the 16 bytes
  at `MREGS` before calling a routine and stores them back afterwards, so
  arguments go in and results come out.
- `BSAVE` writes any memory, RAM or ROM, to a file as hex text, and `BLOAD`
  reads such a file back to any address: machine code assembled on a
  computer can be loaded, and memory or ROM kept in a file.
- `C@` `C!` `@` `!` already reach every address; the README now gives the
  TI-74 memory map and the rules for machine-code routines.

Documentation and examples (see *Documentation* above and *Examples*
below):

- A reference manual, a tutorial and a quick reference card that fits in
  the TI-74's case, as PDFs in `docs/`. Their examples are checked against
  the emulated TI-74 every time they are built, and by the test suite.
- 33 new example programs, 42 in all: engineering, mathematics, amateur
  radio, games, input and output (printers, serial ports, the HEXTIr's
  clock, a device scan) and machine code (`CODE` words, and an `MCALL`
  routine loaded with `BLOAD`). Each is run with scripted keys by
  `tests/t_examples.py`.
- The README and glossary said that `1.5` is read as a double number. It is
  not a number at all: only a point at the end (`100000.`) makes a double,
  as the standard has it. The text is corrected; the ROM was right.

As with every new ROM, dictionaries saved with `SAVE` by an earlier version
have to be loaded from source again.

## Fixed in 2.0.1

- `OLD` refused an image when `PRECISION` had changed since the `SAVE`.
  The image now carries `PRECISION` along with `BASE` and `DWELL`.
- `:NONAME` as the first definition after a cold start, and `IMMEDIATE`
  with no words of your own, tried to write to a header in the ROM.
- `REQUIRE` skipped a file whose first `INCLUDE` had stopped with an error,
  even after the file was corrected.
- `READ-LINE` with a buffer shorter than the record threw the rest of the
  record away. The rest now comes with the next `READ-LINE`, as Forth-2012
  has it.
- `examples/DOPPLER` went wrong above 327.67 MHz. It now keeps the
  frequency as a double and scales with `M*/`, and shows the uplink too.
- `F**` with a negative whole exponent gave `Float out of range` when x^n
  overflowed though x^-n was in range (`10E0 -128E0 F**`), and `FSINH` and
  `FCOSH` did the same within 1 of the top of the range (`293E0 FCOSH`).
  `FLNP1` and `FASINH` also returned 0 for arguments near 1E-128.

The fixes change the ROM, so a dictionary saved by 2.0 has to be loaded
from source again.

## What is new in 2.0

- **Floating point**: 16-digit decimal numbers on their own stack, with
  correctly rounded arithmetic and square root, `F.` `FS.` `FE.`
  `REPRESENT` `>FLOAT`, float variables, constants and values, and all the
  Forth-2012 functions: `FSIN` to `FATANH`, `FEXP` `FLN` `FLOG` `FALOG`
  `FEXPM1` `FLNP1` `F**`.
- **Locals** (`{: a b | c -- d :}`), **structures** (`BEGIN-STRUCTURE`
  `FIELD:` ...), **`SEE`**, conditional compiling (`[IF]` `[DEFINED]` ...),
  `SYNONYM`, `CODE`, `TRAVERSE-WORDLIST` and the other name-token words.
- `S\"`, `SAVE-INPUT` `RESTORE-INPUT`, `2VALUE`, `2ROT`, `M*/`, `EKEY` and
  friends, `REQUIRE`, `FILE-STATUS`, `BIN`, `FLUSH-FILE`, `N>R` `NR>`,
  `CS-PICK` `CS-ROLL`, `[COMPILE]`. `ENVIRONMENT?` now answers the standard
  queries, and a `(` comment in a file may run over several lines.
- Three new examples that use floating point.

A dictionary made by 1.0, in memory or saved with `SAVE`, belongs to a
different ROM, so 2.0 starts cold and `OLD` refuses the image. Load the
source again.

## Using it

### Entering and leaving

Type `RUN "FORTH"` at the BASIC prompt, the same way Learn PASCAL is
started with `RUN "PASCAL"`. The banner shows whether the dictionary from
last time was found intact (`warm`) or a fresh one was made (`cold`), and how
many bytes are free. `BYE` returns to BASIC. `COLD` empties the dictionary.
OFF at the Forth prompt, or the TI-74's own switch-off after about nine
minutes without a key, switches the TI-74 off; switched on again, it
comes back in Forth, warm. After `BYE` (or the RESET button) it comes
back on in BASIC.

Forth and BASIC share the TI-74's 8 KB of RAM. Forth takes the area where
BASIC keeps its program (2200h upward), so **save any BASIC program before
entering Forth**. Leaving Forth (BYE, OFF, or the automatic switch-off)
sets BASIC's memory up empty, as `NEW ALL` does, without touching the
dictionary. Forth seals its dictionary with a checksum each time it waits
for a line, so if you later `RUN "FORTH"` again your words are still
there, unless BASIC has written over them in between; then Forth notices
and starts cold rather than crashing. Use `SAVE` (below) to keep work
safe across BASIC sessions.

### The display and keyboard

The TI-74 shows one 31-character line, so output works the way BASIC's
`PRINT` does:

- Output builds up on the line. `CR`, or a full line, holds the line for a
  moment and then clears it. The hold is `DWELL` keyboard polls (default
  400, about a second; any key cuts it short). `-1 DWELL !` waits for a key
  at every line end and `0 DWELL !` never waits. `DWELL` is remembered.
- When a command line finishes, its output stays on the display. The next
  key you press starts the next command line, so you can simply keep
  typing. Lines that produce no output (most definitions) give you an empty
  line straight away; there is no `ok` prompt.
- Commands are typed with the TI-74's own line editor (80 characters, with
  its usual editing keys).
- Names and numbers are not case-sensitive (`dup` finds `DUP`, `$ff` is
  `$FF`); text is, and the manual's appendix lists where case counts.
- **BREAK** stops a running program (loops are checked every 256 branches,
  output at every character) and returns to the command line with `BREAK`.
- `KEY` returns the TI-74 key code (ASCII for printable keys, ENTER 0Dh,
  OFF E6h, BREAK E7h, up and down E8h and E9h, DEL F6h, INS F7h, CLR
  FAh, left and right FCh and FEh). OFF stops a running program as BREAK
  does; at the prompt or in a key wait it switches the TI-74 off. Letters
  are small unless SHIFT is held or UCL is on (SHIFT CLR). `KEY?` tests
  for a key without waiting. `PAGE` clears the display; `col 0 AT-XY`
  moves the cursor along the line. The TI-74's character set shows `\`
  as a yen sign and `~` as a right arrow.

### Errors

Errors are shown in words: `FOO ?` for an unknown word, `Stack empty`,
`Stack full`, `Return stack full`, `Divide by zero`, `Compile only`,
`Control mismatch`, `Dictionary full`, `BREAK`, `File not found`,
`I/O error n` (device status n), `Float divide by 0`, `Float out of range`,
`Bad float argument`, and others. An error inside an `INCLUDE`d file is
prefixed with its line number, for example `L12: FOO ?`. After any error
the data and float stacks are emptied. A definition that was being compiled
is removed and its space reclaimed. Stack underflow is reported one word
late (`1 + .` prints a number and then `Stack empty`), a side effect of
keeping the top of the stack in registers.

### Numbers

16-bit cells, 32-bit doubles (a number with a trailing `.` is a double:
`100000.`). `BASE` can be anything from 2 to 36. Prefixes work in any base:
`$1F` (hex), `#99` (decimal), `%1010` (binary), with the sign after the prefix
(`$-1F`); `'A'` is a character literal. `/`, `MOD`, `/MOD`, `*/` and
`*/MOD` divide **symmetrically**, rounding toward zero like BASIC and C. Use
`FM/MOD` for floored division. `*/` keeps a 32-bit intermediate product, the
usual Forth way to do fixed-point maths, and `M*/` does the same for doubles
(see `examples/DOPPLER`).

### Floating point

Floats are decimal, like the TI-74's BASIC, so `0.1E0` is exact and numbers
print as they were typed. They have 16 significant digits and run from
1E-128 to 9.999999999999999E126; anything smaller becomes 0, anything
larger gives `Float out of range`. There is no −0, infinity or NaN. Floats
live on their own stack of 16 entries and take 10 bytes in memory
(`FLOATS`, `FVARIABLE`, `F@`, `F!`).

A number with an `E` is a float when `BASE` is decimal: `1E0`, `1.5E3`,
`-2.5e-3`, `6E`. A number with a point but no `E` is not a float: with the
point at the end (`100000.`) it is a double-cell integer, as in standard
Forth, and with the point anywhere else (`1.5`) it is not a number.

```
1.5E3 F.                  1500.
1E0 3E0 F/ F.             0.3333333333
PI FS.                    3.141592654E0
6.6743E-11 FE.            66.743E-12
16 SET-PRECISION
1E0 3E0 F/ F.             0.3333333333333333
2E0 0.5E0 F** F.          1.414213562373095
-1E0 FSQRT                Bad float argument
```

`PRECISION` is how many significant digits `F.`, `FS.` and `FE.` show:
10 by default, 16 at most; it is kept with the dictionary. `F.` writes plain numbers from 0.0001 up to
`PRECISION` digits before the point and switches to `FS.`'s scientific
form outside that range. Trailing zeros are left off. `F.S` shows the float
stack.

`F+ F- F* F/ FSQRT`, `D>F F>D S>F F>S`, `FLOOR FROUND FTRUNC`, `>FLOAT` and
the interpreter's literals all round correctly (to nearest, ties to even):
the result is the 16-digit number nearest the exact answer. They were
checked digit for digit against Python's `decimal` module. The functions
are within a few units of the 16th digit (*Accuracy and speed* below).
Angles are in radians; `PI 180E0 F/ F*` turns degrees into radians. Big
trigonometric arguments are reduced exactly, so `1E100 FSIN` is as good as
`1E0 FSIN`.

### Locals, structures and other tools

```
: DIST2 {: x1 y1 x2 y2 | dx dy -- d :}
   x2 x1 - TO dx  y2 y1 - TO dy  dx dx *  dy dy * + ;
1 2 4 6 DIST2 .           25
SEE DIST2                 : DIST2 LOCALS 4 6 L@ 1 L@ 3 -
                          L! 4 L@ 0 L@ 2 - L! 5 L@ 4 L@
                          4 * L@ 5 L@ 5 * + LDROP 6 EXIT
```

Locals (`{:` ... `:}`) hold cells and can be used anywhere in the
definition, `DO` loops included; a definition can have 16.
`BEGIN-STRUCTURE` builds records (`FIELD:` `CFIELD:` `FFIELD:` `+FIELD`).
`SEE` decompiles a colon definition onto the display. `[IF] [ELSE] [THEN]`
with `[DEFINED]` and `[UNDEFINED]` compile parts of a file selectively,
`SYNONYM` gives a word a second name, and `CODE` ... `NEXT,` `END-CODE`
builds a machine-code word from bytes laid down with `C,` (see the
glossary for the registers).

### Machine code

`C@` `C!` `@` `!` work on any address, so they read and write RAM, read
ROM, and reach the CPU's registers, which sit at the bottom of memory. Cells
are high byte first, the CPU's own order. `P@` `P!` reach the peripheral
file. Writing to ROM does nothing. The TI-74's memory, from MAME's driver:

| Address | Contents |
|---------|----------|
| 0000h–007Fh | CPU registers r0–r127 (A is r0, B is r1; r75 up belong to the OS) |
| 0100h–01FFh | Peripheral file P0–P255 (`P@` `P!`) |
| 1000h–1001h | The display controller |
| 2000h–21FFh | The OS's own RAM |
| 2200h–3FFFh | Forth74's RAM (map under *How it works*) |
| 4000h–BFFFh | The cartridge port: Forth74's ROM |
| C000h–DFFFh | One 8 KB bank of the 32 KB system ROM |
| F000h–FFFFh | The CPU's internal 4 KB ROM |

The system ROM bank is chosen by bits 0–1 of the CPU's port B (P6), whose
bit 2 is the power latch: clearing it switches the TI-74 off. Reading
another bank therefore takes a short routine that changes those two bits
with interrupts off and puts them back; this has not been tried on a TI-74.

`MCALL` ( addr -- ) calls a machine-code subroutine, which ends with RETS.
Before the call it loads r0–r15 (A, B, r2 … r15) from the 16 bytes at
`MREGS`, and afterwards it stores them back there, so they carry the
arguments in and the results out. `MREGS @` is A:B as one cell. Forth's
own registers are put back after the call, so the routine may also use
r16–r31 freely. It must leave the stack pointer as it found it, not push
past r74, and not count on r2 and r3, which the OS may change at any time.
Interrupts stay on, and BREAK is not checked during the routine.

```
HEX CREATE MUL8 6C C, 0A C, DECIMAL    \ MPY B,A  RETS: A:B = A * B
200 MREGS C!  150 MREGS 1+ C!          \ A = 200, B = 150
MUL8 MCALL  MREGS @ .                  \ 30000
```

For longer routines, assemble them on a computer and write the bytes as
hex text, an even number of digits a line and at most 64 (anything else
gives `Bad image`). Make room in the dictionary
(`CREATE ML 256 ALLOT`), assemble the code for that address or keep it
position-independent, and load it with `ML BLOAD 100.ML`, which leaves the
number of bytes read. Code kept in the dictionary is saved by `SAVE` and
survives `BYE`. `BSAVE` ( addr u "name" -- ) goes the other way: `HEX C000
2000 BSAVE 100.BANK DECIMAL` writes the system ROM bank in view to a file.
`DUMP` shows memory on the display. `tools/tms7asm.py --bload` writes a
routine's bytes in the form `BLOAD` reads.

The TI-74 can also assemble for itself. `ASM` assembles a source in TI's
notation from a file on the drive into memory; `CODE-FILE` makes a Forth
word of it, and `RUN` and `ROUTINE` call a routine by name. `MONITOR`
shows and changes memory in hex, disassembles code and calls routines,
at the Forth prompt:

```
INCLUDE 100.OPCODES  INCLUDE 100.ASM
CREATE M8 4 ALLOT  M8 ASSEMBLE 100.MUL8 .    \ 2 bytes, from asm/MUL8
CODE-FILE BITS 100.BITS  HEX 8421 BITS .     \ 4: a code word from asm/BITS
```

`docs/Forth74-Assembly-Guide.pdf` describes them, with the processor,
every instruction and the examples in `asm/`.

### Files and other DockBus devices

A file spec names a device and what that device should open: `100.HELLO`
is the file HELLO on device 100, `12` is the PC-324 printer, and
`20.B=9600,D=8,P=N` is an RS-232 port with its settings. The digits before
the period are the device number; the text after it goes to the device as
it is, so whatever names or options a device accepts can be given. A spec
can be up to 125 characters long. Nothing in Forth74 knows what kind of
device is on the other end.

| Word | Effect |
|------|--------|
| `INCLUDE 100.NAME` | Interpret a text file line by line (source code, up to 128 characters a line). |
| `REQUIRE 100.NAME` | The same, unless that file has been included already. |
| `SAVE 100.NAME` | Save the whole dictionary to a file (hex text records, so any device can hold it). |
| `OLD 100.NAME` | Load a saved dictionary. It must have been saved by the same ROM build. A damaged file is refused; if the damage is found part-way through, the dictionary is reset. |
| `BSAVE 100.NAME` `BLOAD 100.NAME` | Write any memory to a file as hex text, and read it back to any address (*Machine code*). |
| `OPEN-FILE CREATE-FILE CLOSE-FILE READ-LINE WRITE-LINE FILE-STATUS R/O W/O R/W BIN` | Forth-2012 file words, one record per line. A record longer than `READ-LINE`'s buffer comes in pieces. |
| `DOCKBUS` | Any other command to the open device (below). |

**Open modes.** `R/O` opens for input, `W/O` for output (a file is
replaced), `R/W` for update (the same open file is read and written), and
a fam of 3 for append, which Forth-2012 has no name for. A device refuses
a mode it cannot do, as a port refuses append.

**Records.** Each `WRITE-LINE` sends one record, up to 128 characters (or
the device's own record length, if that is shorter; a longer record gives
`I/O error 8`, ior -520, and nothing is sent). Each `READ-LINE` asks for
one; give it a buffer of 129 to take every record whole, since a record
exactly as long as the buffer is followed by an empty line. The two share
one buffer, so while part of a record is still to be read `WRITE-LINE`
gives -37 and writes nothing. Files are DISPLAY, VARIABLE, SEQUENTIAL
record files, so BASIC programs can read what Forth writes and the other
way round.

**Devices.** TI gave each kind of device its numbers, and newer devices
mostly keep to them: 1–8 tape (1 is the CI-7 cassette interface), 10–19
printers (12 the PC-324), 20–27 RS-232 ports (20 on the HEXTIr, 26 USB and
27 DB-25 on the StarDust adapter), 50–53 parallel ports, 70–73 modems (70
the HX-3100), 100–117 drives (100 the BackPack and the HEXTIr's SD card),
230 the HEXTIr's clock.

**Serial ports.** Open the port `R/W` with its settings and write with
`WRITE-LINE`; the port adds the line ending its options ask for. A port in
character mode (`T=C`) that has nothing to send answers with an empty
record, so `READ-LINE` returns an empty line (u2 = 0, flag true) rather
than end of file: poll it.

```
S" 20.B=9600,D=8,P=N,S=1,T=C" R/W OPEN-FILE THROW VALUE PORT
S" Hello" PORT WRITE-LINE THROW
CREATE LBUF 129 ALLOT
: RX ( -- ) BEGIN LBUF 129 PORT READ-LINE THROW DROP ?DUP
     IF LBUF SWAP TYPE THEN KEY? UNTIL ;
```

**Other commands.** `DOCKBUS` ( c-addr u cmd fileid -- ior ) sends command
cmd to the open file's device, with the u bytes at c-addr (at most 128;
more give -520) as its data, and returns the device's status as an ior. It
drops the unread rest of a record, and an answer that carries data waits
in the buffer for the next `READ-LINE`. The commands of TI's
specification:

| cmd | | cmd | |
|----:|---|----:|---|
| 2 | delete the open file | 12 | verify |
| 5 | restore (back to the first record) | 13 | format the medium |
| 6 | delete the file named in the data | 14 | read the catalog |
| 7 | return status (an answer of 1 byte, 3 for a port) | 15 | set options (data like OPEN's options) |
| 8, 9, 10 | service request enable, disable, poll | 16 | transmit break |

Commands 80–239 are each device's own. A device answers a command it does
not have with `I/O error 13`. For example `PAD 0 7 PORT DOCKBUS THROW
PAD 80 PORT READ-LINE THROW 2DROP PAD C@ .` shows a port's status byte,
and `S" B=19200" 15 PORT DOCKBUS THROW` changes its speed.

**One file at a time.** Forth74 keeps a single open file (the TI-74 OS
keeps one set of open-file flags at 2024h). `INCLUDE` works around this:
if a program being loaded opens a file, the source file is closed and later
reopened at the right line (`examples/LOG` does exactly this). That only
suits files on a drive, with specs of up to 19 characters. Nested `INCLUDE`
is not supported. File errors come back as `ior` values (`-524` means
device status 12) and display as `I/O error n`; a spec that names no device
gives status 1, and a device that does not answer, 255.

The easiest way to write Forth for the TI-74 is on a computer: put the files
on the drive's SD card and `INCLUDE` them. One thing to know about the
HEXTIr: in a text file it treats a line break inside double quotes as part
of the record, so keep the `"` characters on each line paired.

### Examples (`examples/`)

Forty-two programs and word libraries. Copy one to the drive as
`100.NAME`, `INCLUDE 100.NAME`, and try the lines in the comments at its
top; each shows what to type and what you should see. Every example is run
with scripted input by `tests/t_examples.py`. The example programs book,
`docs/Forth74-Examples.pdf`, takes them one at a time: every word, a
session, how it works, and the listing.

**Getting started**

| File | Shows |
|------|-------|
| `HELLO` | Definitions, loops, output pacing |
| `SIEVE` | The BYTE prime sieve, 4096 flags (1027 primes) |
| `GUESS` | A guessing game: `ACCEPT`, `>NUMBER`, a random number generator |
| `LOG` | Writing and reading a file while being `INCLUDE`d |

**Engineering**

| File | Shows |
|------|-------|
| `ELEC` | Parallel resistors, dividers, reactance, resonance, LED resistors, nearest E12/E24 value, colour code, values shown with metric prefixes (`10E-6 100E-12 FRES .SI` → `5.033 M`) |
| `COMPLEX` | Complex numbers on the float stack and AC impedances (`Z.POLAR` → `54.98 /-24.57 deg` for a series RLC) |
| `MATRIX` | Up to six linear equations by Gaussian elimination with pivoting, and the determinant |
| `STATS` | Mean, standard deviation, least-squares line and correlation, entered as on a calculator |
| `UNITS` | Temperature, length, mass, pressure and power conversions; wire gauge diameter and resistance |

**Mathematics**

| File | Shows |
|------|-------|
| `PRIMES` | Primality, factoring, GCD and LCM on 32-bit numbers (`2147483646. FACTOR`) |
| `NUMERIC` | Newton's method, bisection, Simpson's rule and derivatives of any function passed by execution token |
| `CALENDAR` | Day of the week, Julian day numbers, days between dates, adding days, Easter |
| `SPIGOT` | The digits of pi and e by the spigot algorithm, in small whole numbers |
| `FRACTION` | Exact fractions, and the best fraction for a float (`PI 1000 >Q Q.` → `355/113`) |
| `AUTOMATA` | One-dimensional cellular automata, one generation per display line |

**Amateur radio**

| File | Shows |
|------|-------|
| `GRID` | Maidenhead locator from degrees and minutes (`41 43 -72 -44 GRID` → `FN31pr`) |
| `GCDIST` | Great-circle distance and bearing between two locators (`S" FM18LV" S" JO01" PATH` → `5973 km 49 deg`) |
| `RFCALC` | dBm and watts, free-space path loss (`2000E 145.9E FSPL .F` → `141.752`) |
| `ANTENNA` | Dipole, vertical, radial, quad loop and three-element Yagi lengths |
| `SWR` | SWR, return loss, mismatch loss, reflection coefficient, complex loads |
| `COAX` | Cable loss for named cables, power at the far end, quarter-wave stubs |
| `LNET` | L-network matching in low-pass and high-pass forms |
| `TOROID` | Turns on iron-powder and ferrite toroids for an inductance |
| `FILTER` | Butterworth LC low-pass and high-pass filters |
| `MORSE` | Morse code and the phonetic alphabet, and a Morse quiz |
| `QSOLOG` | A logbook on the drive, appended to (fam 3), with a worked-before check |
| `DOPPLER` | Satellite Doppler shift across a LEO pass with `M*/` scaling |
| `ORBIT` | Period, height and speed from the mean motion, and Kepler's equation |
| `SATLINK` | Slant range, footprint, coverage, pass length, Doppler and path loss for a satellite |
| `SUNPOS` | The Sun's elevation and azimuth for a place and time |

**Games**

| File | Shows |
|------|-------|
| `NIM` | Three heaps against a machine that plays the nim-sum |
| `MASTER` | Mastermind with a random code, or one set by another player |
| `LUNAR` | Land on the Moon with a limited fuel load |
| `HANGMAN` | Guess radio and space words a letter at a time |
| `REVERSE` | Sort the digits 1 to 9 by reversing the first n |
| `RELAY` | Bring a ring of seven stations back on the air, each key switching one and its neighbours |

**Input and output**

| File | Shows |
|------|-------|
| `TERM` | A terminal on a serial port: each key goes out, what comes in is shown |
| `PRINTER` | Reports on a DockBus printer, built a line at a time |
| `COPY` | Copy a file to any device (another file, a printer, a serial port) through RAM |
| `CLOCK` | The HEXTIr's real-time clock: `NOW`, the standard `TIME&DATE`, setting it, timing words |
| `DEVICES` | Which DockBus devices answer, and what kind they are |

**Machine code**

| File | Shows |
|------|-------|
| `MCODE` | `CODE` words in machine code (bit count, upper case, byte sum), each with a Forth twin to compare speed |
| `CRC16` | A CRC-16 routine called with `MCALL` through `MREGS`, saved to a file with `BSAVE` and loaded back with `BLOAD`, and the CRC of a file |

### Libraries and applications (`lib/`, `apps/`)

The libraries are words to build on, the applications programs to use;
both load from the drive with `INCLUDE`, and `docs/Forth74-Libraries.pdf`
describes every one. Sizes are bytes of dictionary; a cold Forth74 has
6110.

| Library | Bytes | What it gives |
|---------|------:|---------------|
| `STRINGS` | 1148 | string variables and BASIC's string functions: `&`, `LEFT$`, `RIGHT$`, `SEG$`, `POS`, `VAL`, `STR$`, `CHR$`, `TRIM$`, `SPLIT` ... |
| `FORMAT` | 627 | `FSTR$`, `FIX$`, and `USING` with a picture, as `PRINT USING` (needs `STRINGS`) |
| `INPUT` | 1825 | prompts and input fields: a column, a size, the characters taken, a default; `INPUT$`, `INPUT#`, `FINPUT`, `MENU`, `YES?` |
| `TEXT` | 429 | long text on the display, wrapped between words; a file shown a line at a time |
| `CSV` | 931 | records of comma-separated fields in files, as `PRINT #` and `INPUT #` write them |
| `VERIFY` | 1089 | two files compared record by record, the first record where they differ, backups read back and compared, and a file's checksum |
| `ROTATE` | 699 | generations of backups, the newest as name1, each one compared (needs `VERIFY`) |
| `ARRAYS` | 914 | arrays of up to eight dimensions of cells, characters, floats, strings or records, with bounds checking and `OPTION-BASE` |
| `SORT` | 537 | Shell sort of cells, floats or anything; binary search |
| `TABLE` | 561 | curves given as points, looked up both ways |
| `BASES` | 590 | numbers in other bases, bits, BCD and Gray code |
| `BIGINT` | 1230 | whole numbers of 200 digits |
| `FORMULA` | 1699 | formulas in algebraic notation: `F( SQR(X^2+1) )` at the keyboard or compiled, `CALC`, `EVAL` |
| `POLY` | 1244 | polynomials, and the roots of quadratics and cubics |
| `VECTOR` | 721 | vectors in three dimensions |
| `ODE` | 724 | differential equations by Runge-Kutta, up to four at once |
| `FIT` | 1210 | least-squares fits: linear, exponential, power, logarithmic |
| `PROB` | 1196 | factorials, combinations, gamma, erf, the normal, binomial and Poisson distributions |
| `CONST` | 441 | physical constants (CODATA 2018) |
| `EDITOR` | 3688 | a source editor: write, compile and save programs on the TI-74 itself |
| `LCD` | 670 | the display's own signs, characters of your own, bar graphs, scrolling |
| `CANVAS` | 705 | a picture 35 dots by 7 on the display, drawn dot by dot (needs `LCD`) |
| `RANDOM` | 383 | `RND`, `RANDOMIZE`, dice, shuffling |
| `GAMES` | 533 | a deck of cards, a timed key, a high score (needs `RANDOM`) |
| `TIME` | 421 | H.MMSS, seconds, a countdown |
| `DATES` | 1010 | day numbers, days between dates (actual and 30/360), weekdays, Easter |
| `RTC` | 1344 | the date and time from the HEXTIr's or the BackPack's real-time clock: `TIME&DATE`, `SET-TIME` (dates checked), `NOW`, and `UTC&DATE` from a clock on local time |
| `FINANCE` | 1535 | the time value of money: N, I%YR, PV, PMT, FV, amortization, rates |
| `CASHFLOW` | 1859 | NPV, IRR, NFV, MIRR, profitability index, payback |
| `BUSINESS` | 1001 | percentages, markup and margin, break-even, growth, depreciation, `MONEY.` |
| `BONDS` | 1740 | a bond's price, yield, accrued interest and duration (needs `DATES`) |
| `BITSET` | 263 | sets of numbers, a bit each, up to 32 767 of them |
| `GRIDSET` | 5021 | every grid square in `LOGBOOK`'s log, all 32 400 of them (needs `BITSET`) |
| `OPCODES` | 393 | the TMS7000's mnemonics, in tables, for `ASM` and `DISASM` |
| `DISASM` | 1964 | machine code shown as instructions, as MAME's disassembler writes them (needs `OPCODES`) |

| Application | Bytes | What it is |
|-------------|------:|------------|
| `SATTRACK` | 6070 | satellite tracking and pass prediction (Plan13, OMM elements; `tools/omm2sat.py` makes the file) |
| `SATTIME` | 0 | `SATTRACK`'s clock from the HEXTIr's or the BackPack's clock; it defines nothing (needs `SATTRACK`) |
| `SATKEY` | 4932 | a satellite's elements keyed in from GP data in OMM form, on paper or a screen, and kept in `SATTRACK`'s file |
| `ORBITAL` | 3633 | what the elements say about an orbit: type, heights, speeds, footprint, drift, sun-synchronous or not, decay |
| `EQX` | 3524 | equator crossings for an OSCARLOCATOR: each crossing's orbit, time and longitude, the next track, and the track from a crossing |
| `SKY` | 3995 | the Sun and the Moon: rising, setting, twilight, phases, positions, EME path loss |
| `SOLVER` | 2649 | roots, integrals, derivatives, extremes and tables of a typed formula (needs `FORMULA`) |
| `SCICALC` | 5906 | a scientific calculator in RPN, as an HP-48: functions, angles, display formats, memories |
| `PROGCALC` | 5446 | a programmer's calculator: 8, 16 or 32 bits in hex, decimal, octal or binary, bitwise operations, shifts and rotates |
| `LOGBOOK` | 3103 | a station log in ADIF, for portable and satellite work; UTC from `RTC`'s clock, backups with `VERIFY` |
| `ADIFCHK` | 2187 | an ADIF log checked: contacts lacking the fields LoTW needs, and contacts logged twice |
| `MINIMUF` | 4409 | MINIMUF 3.5: the maximum usable frequency of an HF path for each hour UTC, from grid squares or coordinates |
| `AGENDA` | 3184 | appointments by date and time in a file, shown in order with the day of the week |
| `TVMCALC` | 1393 | a financial calculator (needs `FINANCE`, `BUSINESS`) |
| `CASHCALC` | 2139 | investment analysis from cash flows (needs `CASHFLOW`, `BUSINESS`) |
| `BIZCALC` | 1688 | a business calculator (needs `BUSINESS`, `DATES`) |
| `LEDGER` | 2579 | a checkbook and expense register in a file (needs `BUSINESS`) |
| `FOODLOG` | 3149 | food and calories against a goal, with your usual foods and the week at a glance |
| `EXLOG` | 3609 | exercise: minutes, distance and calories from METs, the week against a goal |
| `BODYLOG` | 3436 | weight, resting pulse, sleep and blood pressure, a week's averages beside the week before, BMI |
| `FITCALC` | 3643 | BMI, daily energy, heart-rate zones, pace, race times, one-rep maximum, VO2max, body fat |
| `INTERVAL` | 2011 | a workout timer: work and rest rounds, a stopwatch with laps, pulse, paced breathing |
| `VAULT` | 5520 | passwords enciphered with Speck64/128 under a passphrase; passwords made up from the keys' timing |
| `DOS` | 5489 | disk commands for the HEXTIr, the BackPack and other drives: `DIR`, `CD`, `MD`, `RD`, `COPY`, `MV`, `REN`, `DEL`, `MORE`, copies read back and never over a file; `FILER`, a browser on the arrows |
| `GRAPH` | 2947 | graphs of a formula in X or a field of a file, read back point by point (needs `FORMULA`, `LCD`, `CANVAS`) |
| `GLYPH` | 1894 | characters of your own, drawn dot by dot and kept as source; the TI-74's characters and their codes (needs `LCD`) |
| `ORBVIEW` | 4518 | a satellite's ground track on a map of the world, or its orbit seen from above, with the satellite moving along it (needs `LCD`, `CANVAS`) |
| `METEOR` | 1036 | a game: a satellite steered through a meteor shower (needs `LCD`, `RANDOM`) |
| `POKER` | 1872 | video poker, jacks or better, with the suits drawn (needs `LCD`, `RANDOM`, `GAMES`) |
| `YACHT` | 1704 | the dice game of twelve rounds, with the dice drawn (needs `LCD`, `RANDOM`) |
| `BLACKJACK` | 1590 | twenty-one against the dealer, with the suits drawn (needs `LCD`, `RANDOM`, `GAMES`) |
| `SLOTS` | 920 | a fruit machine of three reels, with the fruit drawn (needs `LCD`, `RANDOM`) |
| `SATQSO` | 1531 | a game: stations worked through satellite passes before LOS, the grids scored; the same number, the same game |
| `ASM` | 5172 | an assembler on the TI-74: a source file on the drive into memory, routines and code words (needs `OPCODES`) |
| `MONITOR` | 1107 | a machine-language monitor: memory shown, changed and searched in hex, code disassembled, routines called (needs `OPCODES`, `DISASM`) |
| `ASCII` | 1217 | the character table: codes in four bases, control codes' names and CTL keys |
| `TICHAR` | 3035 | characters and sprites for the TI-99/4A, drawn and shown, given as `CALL CHAR` hex and `DATA` lines |
| `TI99REF` | 3017 | a TI-99/4A reference: colours, character sets, notes as sound-chip bytes, speech commands, the memory map, the VDP |

## Words

See `GLOSSARY.md` for all 372 words. Coverage of the Forth-2012 word sets:

| Word set | In Forth74 |
|----------|------------|
| Core, Core extensions | All |
| Double, Double extensions | All |
| Exception, Exception extensions | All |
| Floating-Point, extensions | All but the IEEE binary words (`SF@` `DF@` `SFLOATS` ...) |
| Locals | `{:` and `(LOCAL)` (not the obsolescent `LOCALS|`) |
| Facility, extensions | All but `TIME&DATE` and the `K-` key constants |
| File, extensions | Line-oriented words (above, with `R/W`), `INCLUDE` `INCLUDED` `REQUIRE` `REQUIRED` `FILE-STATUS` `FLUSH-FILE` `BIN`, `S\"` |
| String | All but `REPLACES` `SUBSTITUTE` `UNESCAPE` |
| Programming-Tools, extensions | All but `;CODE` `ASSEMBLER` `EDITOR` (`CODE` takes bytes) |
| Block, Memory-Allocation, Search-Order, Extended-Character | Not included (`FORTH-WORDLIST` only) |

Beyond the standard: `DWELL` (end-of-line hold), `MCALL` `MREGS` (call
machine code that ends in RETS, with registers in and out), `BSAVE` `BLOAD`
(memory to and from files), `DOCKBUS` (any command to a DockBus device),
`P@` `P!` (peripheral file registers), `SAVE` `OLD`,
`COLD`, `NUMBER?`, `LATEST` `DP` `DP0` `S0` `R0`, `U2/`, `D2*`, `UD.`,
`NOOP`, `PI`, `F.S`, `NEXT,`.

Left out, and why: blocks (the drive holds files, and `INCLUDE` does the
job), `ALLOCATE` and the search order (8 KB of RAM; `ALLOT` and one word
list are enough), the IEEE binary float formats (floats are decimal), the
byte-stream and positioning file words such as `READ-FILE` and
`FILE-POSITION` (the OS's files are records, read in order), `DELETE-FILE`
and `RENAME-FILE` (`DOCKBUS` can send a drive its delete command),
`TIME&DATE` (the TI-74 has no clock), and multitasking.

## Memory and performance

| | |
|---|---|
| ROM | 32 746 of the 32 768 bytes used (6 more can hold code) |
| Dictionary | 6 110 bytes free after a cold start (2212h–39EFh) |
| Data stack | 64 cells; return stack 128 cells; float stack 16 floats; all checked |
| Machine stack | r32 upward; the deepest point during any OS call is r39 (the OS owns r75 upward) |

Timings in emulated machine states, converted at 2 MHz (the TI-74's 4 MHz
crystal divided by two; MAME notes the real TMS70C46 may run slower):

| Benchmark | States | ≈ at 2 MHz |
|-----------|-------:|-------:|
| `10000 0 DO LOOP` | 2.11 M | 1.1 s |
| `10000 0 DO I DROP LOOP` | 6.37 M | 3.2 s |
| Sieve, 4096 flags | 25.0 M | 12.5 s |
| Recursive `20 FIB` | 35.9 M | 18 s |
| `INCLUDE` the 174-test core suite | 33.6 M | 17 s |

That is roughly ten times faster than TI-74 BASIC for integer loops, if
the cartridge is read at full speed; the benchmarks in `bench/` and the
libraries guide compare the two on fourteen programs, and show how slow
reads of the cartridge would narrow the gap.

### Accuracy and speed of floating point

Each word with 16-digit operands:

| Word | ms | Word | ms |
|------|---:|------|---:|
| `F+` | 1.3 | `D>F` `F>D` | 3.1 |
| `F-` | 1.6 | `>FLOAT` (15 digits) | 4.7 |
| `F*` | 8.0 | `FSQRT` | 19 |
| `F/` | 13.5 | `F**` (2.5^0.7) | 213 |

`F*` is quicker when an operand has fewer digits. The functions, against
mpmath, over 60 random arguments for each line. Errors are in units of the
16th significant digit of the exact result; 0.5 is the best possible.

| Function | Arguments | Worst | Mean | ms |
|----------|-----------|------:|-----:|---:|
| `FSIN` | −10 to 10 | 0.94 | 0.33 | 112 |
| `FSIN` | −10⁵ to 10⁵ | 1.21 | 0.37 | 114 |
| `FSIN` | 10⁶ to 10¹²⁷ | 1.30 | 0.47 | 167 |
| `FSIN` | nearest a multiple of π/2, to 10¹²⁶ | 1.27 | 0.43 | 170 |
| `FCOS` | −10 to 10 | 1.25 | 0.31 | 117 |
| `FTAN` | −1.5 to 1.5 | 2.58 | 0.45 | 140 |
| `FATAN` | −3 to 3 | 1.30 | 0.43 | 99 |
| `FASIN` `FACOS` | −1 to 1 | 1.86 | 0.49 | 143 |
| `FEXP` | −290 to 290 | 2.50 | 0.40 | 124 |
| `FEXPM1` | −3 to 3 | 3.24 | 0.45 | 105 |
| `FALOG` | −20 to 20 | 3.87 | 0.90 | 129 |
| `FLN` | 10⁻³⁰ to 10³⁰ | 0.49 | 0.25 | 134 |
| `FLN` | 0.7 to 1.3 | 1.63 | 0.42 | 127 |
| `FLOG` | 10⁻³⁰ to 10³⁰ | 1.82 | 0.31 | 130 |
| `FLNP1` | −0.9 to 3 | 5.45 | 1.27 | 123 |
| `FSQRT` | 10⁻⁵⁰ to 10⁵⁰ | 0.50 | 0.24 | 19 |
| `FSINH` `FCOSH` `FTANH` | −10 to 10 | 3.98 | 0.75 | 141 |
| `FSINH` `FCOSH` | ±(10 to 293) | 2.87 | 0.75 | 129 |
| `FASINH` `FACOSH` | to 100 | 0.81 | 0.28 | 188 |
| `FATANH` | −0.99 to 0.99 | 4.73 | 1.21 | 154 |
| `F**` | x 10⁻³ to 10³, y −5 to 5 | 50 | | |
| `F**` | whole y < 0, results 10⁻¹²⁸ to 10⁻⁶⁰ | 469 | | |

`F**` with a whole exponent up to 1024 multiplies, and its error grows
with the exponent: about 13 good digits for exponents in the hundreds.
Otherwise it works out e^(y ln x), whose error grows with y ln x, so it is
good to about 14 digits. Its two lines are the worst of 660 arguments
each. At the default `PRECISION` of 10 none of this shows.

## Building and testing

Everything needed is in `tools/`; only Python 3 is required to build. The
float tests also need `mpmath` (`pip install mpmath`).

```
python3 tools/build.py        # metacompile, assemble, pad, CRC -> build/forth74.bin,
                              # and build/RAMLOAD, FORTH74 and FORTH74R.bin for RAM in the slot
python3 tests/run_all.py      # build and run every test (a few minutes)
python3 tests/run_all.py ~/forth2012-test-suite/src     # and the Forth-2012 suite
python3 tests/session.py '2 3 + .' 'WORDS'    # type lines at the emulated TI-74
python3 docs/build_docs.py    # all nine documents, every example in them checked
python3 docs/build_site.py    # the website in docs/, from the same sources, emulator included
python3 tests/t_webemu.py     # the website's emulator against the Python models (Node.js)
TI74_ROMS=~/ti74roms FORTH74_REAL=1 python3 tests/run_all.py   # all of it under TI's ROMs
python3 tools/sizes.py        # measure every library, application and example; write the sizes in
python3 tools/release.py notes   # the release notes, as the release workflow publishes them
python3 tools/release.py check   # whether this version may be published (see below)
```

On GitHub, `.github/workflows/tests.yml` runs `tests/run_all.py` under
the model on every push and pull request. TI's ROMs cannot be published,
so the run under them is made by hand before each release. When every
test passes under them, `tests/run_all.py` records the run in
`tests/ti-roms-passed.txt`, with the version and a hash of the cartridge
image, `RAMLOAD`, `FORTH74` and `FORTH74R.bin`, and the programs for the
TI-74 (`lib/`, `apps/`, `examples/`, `asm/` and `devkit/`); commit it
with the release.

When the tests pass on `main` with a version that has no release yet,
`.github/workflows/release.yml` publishes it: the tag `v` and the version
on the commit tested, the notes `tools/release.py notes` makes from the
version's *New in* section, *Upgrading* and a word on the files, and the
cartridge image, `RAMLOAD`, `FORTH74`, `FORTH74R.bin` and the ten PDFs as
they are in the repository. First `tools/release.py check` makes sure that
the image and the three files are the ones the sources make, that every
PDF was made again after the version was set (each has the version on
its title page), and that the run recorded
under TI's ROMs was of this version and of the cartridge and programs as
they are. If not, the workflow fails and publishes nothing; running it
again from the repository's Actions tab tries again. A version with a
release is left alone, so nothing more is published until the version
changes.

`tests/run_all.py` runs:

- **Repository checks** (`tests/t_repo.py`). No library, application or
  example redefines a ROM word; every source line fits `INCLUDE` (128
  characters) and every example line the editor (80); the copies of the
  examples in `tests/files` match them; the three copies of the root
  solver in `CASHFLOW`, `FINANCE` and `BONDS` are the same; every line in
  `asm/` fits `ASM` (80 characters); every example and application has a
  program card; the ROM id is the hash of the image; and the ROM figures
  in this README and the libraries guide are the build's.
- **Assembler cross-check.** All 231 TMS7000 instruction forms are assembled
  and disassembled with a transcription of MAME's opcode tables.
- **CPU core.** Hand-computed results for flags, carries, MPY, DECD, the
  decimal add and subtract (DAC, DSB) and the rest.
- **Core words.** 174 `T{ ... -> ... }T` tests, loaded with `INCLUDE`
  through the emulated drive (`tests/files/100.CORE`).
- **System behaviour.** 64 scenarios: warm and cold start, BYE, a corrupted
  dictionary, error recovery, INCLUDE line numbers, BREAK, the OFF key
  stopping a program and switching off with the dictionary kept,
  polls that find no key, KEY/KEY?/ACCEPT,
  READ-LINE/WRITE-LINE (with a short buffer too), SAVE/OLD with a changed
  PRECISION and a damaged image, MARKER/FORGET, `:NONAME` first, `REQUIRE`
  after a failed include, machine code through `MCALL` and `MREGS`,
  `BSAVE`/`BLOAD` of RAM and ROM, display wrapping, number formats,
  dictionary-full, SEE. DockBus: the PAB's fields, a serial port with a
  loopback plug opened `R/W` with a 37-character spec, a printer, a device
  that offers 255-byte records, an absent device and specs with no device,
  `DOCKBUS` status, options, break, restore and delete, append, `INCLUDE`
  reopening a 19-character spec, `examples/TERM` on a serial port, a write
  refused while a record is part read (on a drive, and turn about through a
  loopback plug), records over 128 refused, `BLOAD`'s checks, a failed
  `:NONAME` giving its space back, `FLOATING-EXT`, and every defining
  word at every free size near its limit (650 cases: one that does not
  fit takes nothing, and leaves `HERE`, `LATEST` and lookups as they
  were). The
  emulator's devices follow TI's specification and the HEXTIr's firmware.
- **Random arithmetic.** About 500 random checks per run of `+ - * / MOD`,
  `UM* M* UM/MOD FM/MOD */`, shifts, comparisons, doubles and number
  conversion against Python. Several thousand have passed across seeds.
- **Float engine.** About 7 300 random checks per run of `F+ F- F* F/
  FSQRT`, the conversions, rounding, comparisons, `>FLOAT`, the interpreter's
  literals and `REPRESENT`, each compared digit for digit with Python's
  `decimal` module (16 digits, ties to even), with operands of every
  length, close and distant exponents, near cancellation and the ends of
  the range. Several hundred thousand have passed across seeds.
- **Float functions.** Every function against mpmath (`tests/t_fmath.py`;
  `python3 tests/t_fmath.py 60` gives the table above), with `F**` held to
  limits of its own.
- **Extras.** 74 `T{ }T` tests of floats (results at the edges of the
  range among them), locals, structures, `S\"`, `SYNONYM`, `[IF]`,
  `REQUIRE` and the rest (`tests/files/100.EXTRA`).
- **Examples.** The first nine run together with the expected output;
  then `tests/t_examples.py` runs every one of the 43 on its own with
  scripted keys (games played to a win and a loss, files written and read
  back, the printer's and serial port's output, the clock), comparing what
  each shows with results computed independently in Python.
- **Libraries and applications.** `tests/t_libs.py` loads each of the 35
  libraries and runs its examples and more against results worked out in
  Python (and, for `BONDS`, Excel's published examples), with the edge
  cases each was once wrong at, and lines and records at their limits
  (79, 80 and 81 characters for the editor, 127, 128 and 129 for the
  drive), checking the bytes on the drive, the base and both stacks;
  `tests/t_apps.py` drives each application with the keys a user would
  press, checks what it shows and the files it writes, and checks
  `SATTRACK`'s positions, Doppler shifts and every pass it predicts
  against `tests/plan13.py`, the same method in Python. Programs that
  share a drive are run together (`LOGBOOK` and `GRIDSET`, `LOGBOOK`'s
  source beside `QSOLOG`), and a drive error is made to happen while
  `LOGBOOK` reads its log. The programs that draw on the display are
  checked by the characters they make, dot by dot: `GRAPH`'s graph of
  y = x against the same picture worked out in Python, `METEOR`
  steered through 400 steps without a hit, `POKER`'s and `YACHT`'s
  scoring of every kind of hand and the 28 cases of the usual rules,
  `BLACKJACK`'s counts and settlements, and `SLOTS`' return over all
  4096 ways its reels can stop. Every screen `ORBITAL` shows is worked
  out again in Python from the same elements, and so are `EQX`'s
  crossings and `ORBVIEW`'s tracks; `MINIMUF`'s hours are Mills's
  program's, `VAULT`'s files are read in Python and a vault made in
  Python opened on the TI-74, and the calculators and the health and
  fitness programs are checked line by line against the formulas. `DISASM` shows each of the
  256 opcodes as MAME's disassembler does; `ASM` assembles every form of
  every instruction, each example in `asm/` and `ASMCODE` to the bytes
  `tools/tms7asm.py` makes, and stops at each kind of mistake with its
  line; the examples run, `KEYCODE` through the operating system's
  routines; and `MONITOR` is driven through all its commands.
  Every test ends at the prompt with both stacks empty.
- **Power-on.** Under TI's ROMs the system tests switch the TI-74 off in
  Forth and on again (Forth comes back, warm), and off in BASIC after
  `BYE` and on again (BASIC comes back, its program kept).
- **Documentation.** Every example in the manual, the tutorial, the
  example programs book, the libraries guide and the assembly language
  guide is typed at the emulated
  TI-74 and what the display shows is compared with what the documents
  say it shows (`python3 docs/build_docs.py --check`), and the keys
  behind each picture of the display are typed too; and the bytes each
  library, application and example takes, given in the guides and here,
  are measured again (`python3 tools/sizes.py --check`; without
  `--check` it writes them in).
- **Flash cart tool** (`tests/t_flashcart.py`), the **emulator's
  peripherals** (`tests/t_emulator.py`: records in host files, serial
  lines), and the **sample cartridge** of the developer's guide
  (`tests/t_devkit.py`: built, decoded and both keywords run, under the
  model and under TI's ROMs), and **RAMLOAD** (`tests/t_ramcart.py`:
  the program file as BASIC's `OLD` relocates it, every message, the
  HEXTIr's lines and the BackPack drive's blocks, and under TI's ROMs the
  whole way from an empty slot to Forth74 running from the RAM; and TI's
  RWRAM's load, save and verify of `FORTH74R.bin`, made as RWRAM makes
  them, under the model and under TI's ROMs).
- **Forth-2012 suite**, when given the path of Gerry Jackson's
  [forth2012-test-suite](https://github.com/gerryjackson/forth2012-test-suite)
  (not included here). The prelim, core, coreplus, coreext, double,
  exception, facility, locals and tools tests and the floating-point
  to-float, ak-fp and fatan2 tests all finish with 0 errors. Lines that
  need the IEEE `SF@`/`DF@` words, NaN, infinity or −0 are left out, and
  fatan2 is run with a 1E-12 tolerance because its expected values are
  written as expressions such as `pi 4e f/`, which round differently in
  decimal. The string tests pass up to `UNESCAPE`, which Forth74 does not
  have; the paranoia test does not fit in the dictionary.

The emulator (`tools/tms7emu.py`) is a full TMS70C46 core transcribed from
MAME (flags, operand order and cycle counts). It models the TI-74 OS at the
level the cartridge uses it, and it is deliberately hostile: every OS call
scrambles r2–r31 and r93–r127. It also flags any write the cartridge makes
outside its own RAM, to OS variables, to ROM, or past the machine stack's
limit. No test run raises a violation.

**Under TI's ROMs.** With copies of the TI-74's two ROMs (not included:
they are TI's), set `TI74_ROMS` to their folder and `FORTH74_REAL=1`, and
every test above, the Forth-2012 suite and every example in the documents
run on `tools/ti74sys.py` instead: the same CPU core with the TMS70C46's
timer, interrupts and ports, the HD44780 display controller, the keyboard
matrix, the banked system ROM, the power latch and the DockBus at the
level of its wires, executing TI's own operating system. `RUN "FORTH"` is
typed at the BASIC prompt and every key goes in through the keyboard
matrix. All of it passes.

## How it works

**Threading.** The code is direct-threaded. A colon definition's code field
is `BR @docol`, followed by a list of 16-bit code field addresses; code words
are plain machine code. Cells are stored high byte first, the TMS7000's own
order. NEXT is 9 instructions (77 states).

**Registers.** IP r4:r5, W r6:r7, data stack pointer r8:r9, top of stack
r10:r11, return stack pointer r12:r13, scratch pairs r14–r31, machine stack
from r32. The HAL copies r4–r19 to RAM around every OS call, and keeps
anything else it needs across a call in RAM. Nothing depends on exactly
which registers the OS uses.

**Dictionary.** Each header is a link (2 bytes), a count byte (bit 7
immediate, bit 6 hidden, bit 5 file marker, bits 0–4 length) and the name,
followed by the code field. User words are searched along the link chain.
ROM words are found through a 64-bucket hash table that the assembler builds
(bucket = (2·first char + last char + length) AND 63), so a lookup checks a
handful of names instead of 360.

**Floating point.** A float is 10 bytes: a sign byte, an exponent byte
(excess 128; 0 means the number is 0) and 16 packed BCD digits. The engine
(`float.asm`) unpacks its operands into two 18-digit accumulators (two
guard digits and a sticky byte that remembers anything lost further down)
in registers r4–r31, works with the TMS7000's decimal add and subtract,
and rounds once at the end. Multiplication takes the multiplier two digits
at a time; division and square root find one digit at a time. Because the
accumulators share registers with Forth's own, every float word saves
r4–r13 on entry and puts them back on exit. The engine never calls the OS.

The functions (`float.fth`) reduce the argument to a small interval and
evaluate a short polynomial there, with `(POLY)` doing Horner's rule in
machine code. The coefficients are Chebyshev fits made with mpmath by
`tools/gentables.py`, which writes `src/ftables.fth`; small tables hold
atan(k/10), e^(k/10), 10^(k/10) and logarithms in steps of 1/16. Constants
that do not fit in 16 digits come in two parts, so the reductions lose
nothing (Cody and Waite). Trigonometric arguments of 10⁶ and more are
reduced the Payne–Hanek way: the argument's 16 digits are multiplied by 161
stored digits of 2/π in machine code, keeping just the two integer digits
that matter and 34 fraction digits.

**Locals.** While a definition with `{:` is compiled, the names wait in the
SAVE/OLD buffer and the interpreter looks there first. At run time
`(LOCALS)` builds a frame on the return stack and the locals are reached
through a frame pointer, so they work inside `DO` loops. `;`, `EXIT` and
`DOES>` take the frame away, and `CATCH` restores the frame pointer.

**RAM map.**

| Address | Contents |
|---------|----------|
| 2200h–2211h | System block: "F74" magic, checksum, ROM id, HERE, LATEST, BASE, DWELL, PRECISION |
| 2212h–39EFh | User dictionary |
| 39F0h–3A1Fh | Floating-point work area: saved registers, multiplier, `>FLOAT` and output digits |
| 3A20h–3ABFh | Float stack, 16 × 10 bytes |
| 3AC0h–3E7Fh | Volatile: variables, OS register save area, TIB, WORD buffer, SAVE/OLD buffer (local names while compiling), HOLD, PAD, two S" buffers, file line buffer, PAB, record buffer |
| 3E80h–3EFFh | Data stack |
| 3F00h–3FFFh | Return stack (and locals) |

The ROM id is a hash of the ROM image itself, built once with the id as 0, so a
dictionary made by a different build is never trusted, and an unchanged image
keeps its id.

**Cartridge header.** This is copied field for field from the layout recovered
for Snek74 (signature A5 5A, flags 1Eh, keyword table walked backward by the
OS, `BR @entry` at 4014h). There is a single machine-code keyword, `FORTH`.
The OS enters it with `CALL *addr` from its keyword dispatcher, and Forth
leaves through OS function 16h, as Learn PASCAL does.

**OS calls.** `TRAP 20` plus a function byte:

| Function | Use |
|----------|-----|
| 02h | Line editor, one key per call, on the 80-character buffer at 203Eh |
| 04h | Wait for a key |
| 13h | Poll the keyboard |
| 0Bh | Blank the input buffer |
| 12h | Put a character at the cursor |
| 17h | Clear the display |
| 1Ah | Set the cursor |
| 16h | Back to BASIC (through `TRAP 21`) |

Files go through the OS's I/O routine at F045h (CPU ROM F5AEh), the one
BASIC's `OPEN`, `INPUT #`, `PRINT #` and `CLOSE` use. The PAB handed to it
follows TI's *Intelligent Peripheral Bus* specification (rev. 3.2, 1983,
section 5): device code, command, logical unit, record number, buffer
length, data length, status and buffer address, read downward from its top
byte, with the buffer stored downward too. `asmtrm`, a terminal program
that runs on real TI-74s, builds its PAB the same way. The layout is
written out in `hal.asm`.

## What is verified, and what is not

Verified under emulation, under TI's own operating system as well as
under the model: everything listed under testing above. The ROMs settled
the keyboard poll and its codes, the display routines, the line editor,
the keyword table, the entry, switching off and BASIC's memory (the
developer's guide gives the detail).

**On a TI-74**, since December 2026, with a Soigeneris COMBO cartridge
and the Universal BackPack Drive: Forth74 starts and runs, its speed has been
measured, and the file words work with the BackPack: `INCLUDE`, `SAVE`
and `OLD`, and `WRITE-LINE` and `READ-LINE` with records of 0, 127 and
128 characters. `RTC` reads the drive's clock and sets it, though that
drive's clock does not run, set from the TI-74 or from its own console
(*New in 2.3.4a*). `DOS` met the drive's rule that a file is opened only
by its bare 8.3 name; 2.3.4a's `DOS` follows it, and has yet to be tried
on the TI-74. These parts still rest on emulation:

1. Timing, beyond one measurement. Code in the cartridge ran about 5.3
   times slower on the TI-74 than the emulators count (`100 TICKS` took
   55 seconds, not 10.5). `MS` and `DWELL` are set for that; the other
   timings in this file are the emulator's.
2. DockBus devices other than the BackPack: the HEXTIr, printers and
   serial ports. The file words go through the OS's own PAB executor,
   which the tests run against device models at the level of the bus
   wires (HSK, BAV and four data lines, after TI's specification and
   MAME's Hexbus notes).
3. The libraries, applications and examples, few of which have yet run
   on a TI-74.

The floating point is plain computation on the CPU, so its tests carry
over to hardware as far as the emulated CPU is right. It leans on `DAC`,
`DSB` and `MPY`, which the CPU tests check against hand-computed results.

The CRC at BFFEh is computed the way Learn PASCAL's self-check does, so the
image looks like TI's own; the OS does not check it.

## On a Soigeneris FLASH or COMBO cartridge

Soigeneris's [TI-74/TI-95 memory
cartridges](https://www.soigeneris.com/ti-74-ti-95-mem-cart) keep
cartridge images in 32 KB banks of one flash chip, chosen with DIP
switches: 16 banks (512 KB) on the V3 FLASH cart and the COMBO cart (flash
and RAM), 8 banks (256 KB) on V1/V2 FLASH carts. A V3 or COMBO cart comes
with TI's cartridges in banks 0 to 9 and banks 10 to 15 blank, so Forth74
can go into bank 10 without losing anything. The cart's [user's
manual](https://www.soigeneris.com/Document/VintCom/TI%20Flash_and_RAM_Cart_Manual_V1.7.pdf)
(V1.7) is the authority on the switches and the programming adapter; these
steps follow it. The [cartridge programming
guide](docs/Forth74-Cartridge-Programming.pdf) goes through them in detail
for an XGecu T48 or TL866II Plus, with the commands for a Mac or Linux
(minipro) and the steps for Windows (Xgpro).

1. Turn the TI-74 off and take the cart out. The cart is sensitive to
   static: hold it by its edges.
2. Set every DIP switch OFF (up). That is the programming position: the P
   and W switches disconnect pins of the flash chip so that a programmer can
   reach it. On the COMBO, the slide switch under the battery board chooses
   between the flash and the RAM; set it to the flash.
3. Connect the cart to your flash programmer with the programming adapter
   the manual describes, and select the chip that is fitted. The manual
   names the SST39SF020A, the 256 KB chip of V1/V2 carts; V3 and COMBO
   carts hold 512 KB, so read the marking on the chip.
4. Read the whole chip and keep the file. It is the backup of every bank.
5. Make the new chip image:

   ```
   python3 tools/flashcart.py chip-backup.bin --bank 10 -o chip-new.bin
   ```

   `flashcart.py` checks the backup before it changes anything: each TI-74
   image should start with the bytes A5 5A at a multiple of 32 KB, and the
   bank chosen must be blank (all FFh). It copies `build/forth74.bin` into
   bank 10 (offset 50000h), leaves every other bank as it was, and prints
   the switch settings for the bank. Without `--bank` it only lists what
   each bank holds. A V1/V2 cart has no blank bank: pick one you can do
   without and add `--force`.
6. Program `chip-new.bin` into the chip, and verify it.
7. Select bank 10 with switches 4, 3, 2, 1 set to OFF, ON, OFF, ON (up,
   down, up, down): the binary digits of 10, with 1 = OFF. Then set the P
   switches ON (down), the position for running. On V1/V2 carts the bank
   switches are 1, 2 and 4, and a bank is the sum of those that are OFF.
8. With the TI-74 off, plug the cart in, switch on and type
   `RUN "FORTH"`.

Forth74 runs on the TI-74 only: TI-74 and TI-95 images are not
interchangeable. The other programs on the cart, such as Learn PASCAL, use
the TI-74's program memory, where Forth74 keeps its dictionary, so `SAVE`
your words before you run another bank's program.

## In RAM in the slot

Forth74 also runs from 32 KB of battery-backed RAM in the cartridge slot,
such as the COMBO's RAM, loaded from a drive on the TI-74 itself, with no
programmer and nothing else in the slot. `RAMLOAD`, a program in machine
code, does the loading; BASIC runs it.

1. On a computer, make the two files and copy them to the drive's card:

   ```
   python3 tools/ramcart.py prog       RAMLOAD, the program
   python3 tools/ramcart.py hex        FORTH74, the image as text
   ```

2. With the TI-74 off, put the RAM in the slot, open to writes (on the
   COMBO: the slide switch on the RAM, W ON, down).
3. Switch on and type `RUN "100.RAMLOAD"`. The line editor shows
   `Load 100.FORTH74`: ENTER loads it. RAMLOAD checks the slot and the
   file, loads 32 KB, checks the image's CRC, writes the signature last
   and switches the TI-74 off.
4. Protect the RAM (W OFF, up), switch on and type `RUN "FORTH"`.

TI's own program for RAM cartridges, RWRAM (in the HEXTIr's repository,
`BASIC/TI74/RWRAM.B74`, run with TI's `IOX.SUB` loaded by `LOAD.PGM`),
loads Forth74 too, from `FORTH74R.bin`: the image upside down, as RWRAM
keeps one (`python3 tools/ramcart.py rwram` makes it). Answer `L`, `3`
and `FORTH74R`; then `V`, `3` and `FORTH74R` to verify, since RWRAM
checks nothing else.

The Cartridge Programming Guide's chapter *RAM in the slot* has the
details and every message. This has run under TI's ROMs in the emulator,
from an empty slot to Forth74 running from the RAM, and so have RWRAM's
transfers, made as RWRAM has its subprogram make them; none of it has
yet run on a TI-74.

## Hardware bring-up checklist

1. **Optional, an emulator first.** With your own dumps of the TI-74's ROMs,
   `python3 emulator/ti74emu.py --roms DIR --cart build/forth74.bin` runs
   it with DockBus devices; MAME's `ti74` driver
   (`mame ti74 -cart build/forth74.bin`) runs it without.
2. Burn `build/forth74.bin` (32 KB, mapped at 4000h–BFFFh, the same layout as
   TI's cartridges), or put it in a bank of a Soigeneris cart (above). Check
   the programmer's read-back of the chip against the file before relying
   on it.
3. At the BASIC prompt type `RUN "FORTH"`. Expected:
   `Forth74 2.3.5 cold 6110 free`.
4. Press `2`. The banner should clear and the editor should show `2` with the
   cursor after it. Finish `2 3 + .` and press ENTER: expect `5`.
5. `: T 10 0 DO I . CR LOOP ; T`: each line should hold about a second
   (`DWELL` is set for the TI-74's speed). Run `T` again and press
   BREAK part-way: expect `BREAK`.
6. `WORDS` lists the dictionary (BREAK stops it).
7. `2E0 FSQRT F.` should show `1.414213562`, and `PI 4E0 F/ FSIN F.`
   `0.7071067812`. Then machine code: `HEX CREATE MUL8 6C C, 0A C, DECIMAL`
   and `200 MREGS C! 150 MREGS 1+ C! MUL8 MCALL MREGS @ .` should show
   `30000`.
8. `BYE` should return to the BASIC prompt, and `LIST` there should list
   nothing (no `E14`). Define a word in Forth, `BYE`, and without touching
   BASIC `RUN "FORTH"` again: expect `warm` and the word still defined.
9. Press OFF at the Forth prompt: the TI-74 switches off. Switch it on:
   Forth should come back by itself, with `warm` and the dictionary as it
   was. Then `BYE`, OFF at the BASIC prompt and ON: the TI-74 should come
   back in BASIC.
10. With a drive (the BackPack, or the HEXTIr's SD card): copy
    `examples/HELLO` to the SD card as `HELLO`, then `INCLUDE 100.HELLO`.
    Then `SAVE 100.WORK`, `COLD`, `OLD 100.WORK`, and check your words are
    back. `INCLUDE 100.LOG` exercises the close-and-reopen.
11. On a file you can lose: `INCLUDE 100.QSOLOG`, log two contacts with
    `QSO`, `BYE`, `RUN "FORTH"` and `LIST`: both should be there. Then
    write records of 0, 127 and 128 characters and read them back into a
    129-character buffer: those three lengths, and no empty line after the
    128.
12. With a serial port (HEXTIr device 20, StarDust 26 or 27, HX-3000 20) and
    a terminal on the computer at 9600 8N1: `S" 20.B=9600,D=8,P=N,S=1,T=C"
    R/W OPEN-FILE . DROP` should show `0`; `S" Hello" 1 WRITE-LINE .` should
    show `0` and `Hello` on the terminal; type a line on the terminal, then
    `PAD 80 1 READ-LINE . . PAD SWAP TYPE` should show it (repeat if it
    comes in pieces); `1 CLOSE-FILE .`. Change 20 for your port's number.
13. With a loopback plug on the port (send and receive joined), what
    `WRITE-LINE` sends should come back through `READ-LINE`, turn and turn
    about; after reading part of a line (`PAD 2 1 READ-LINE`),
    `WRITE-LINE` should give -37 until the rest has been read.
14. Time `100 TICKS` from chapter 11 of the developer's guide with a
    watch (10.5 s under the emulator, 55 s on the first TI-74 timed): it
    tells how much P24 slows the cartridge, and so how to scale every
    timing in this file.

If something fails, the listing (`build/forth74.lst`) maps every address to
its source line. The machine-readable symbols are in `build/forth74.json`.

## How it was made

Forth74 is the work of Paul Stoetzer, N8HM, written with Claude,
Anthropic's AI model: he chose what it should be and do, tried it on a
TI-74 and decided each release, and Claude wrote the code, the tests and
the documents in working sessions under his direction. Each commit
names Claude as a co-author. It grew from Snek74, an earlier cartridge
for the TI-74, for which the operating system's interface, the cartridge
header and the cartridge checksum had been worked out from TI's ROMs and
cartridges. The first release, 2.0, came on 7 December 2026, and the
releases since have followed in days, a letter after the number when the
cartridge stays the same and only programs and documents change.

Nothing in it is taken on trust from a description, and almost nothing
could be tried on a TI-74 while it was written, so each piece was built
with a way of checking it:

- **The tools came first.** `tools/tms7asm.py` assembles the TMS7000's
  code, cross-checked against MAME's opcode tables; `tools/tms7emu.py`
  runs it on a TMS70C46 transcribed from MAME's core, cycle for cycle,
  under a model of the TI-74's operating system that scrambles every
  register a cartridge must not rely on; and `tools/ti74sys.py` runs
  TI's own ROMs on a model of the whole machine, the display controller,
  the keyboard matrix and the DockBus's wires included. The ROMs are TI's
  and are not in the repository, so the run under them is made by hand
  before each release.
- **Every change comes with a test** against something worked out
  independently: Python's `decimal` and mpmath for the floating point;
  Plan13 written again in Python for `SATTRACK`, `ORBITAL`, `EQX` and
  `ORBVIEW`; David L. Mills's MINIMUF in Python; the published test
  vector for `VAULT`'s cipher; Excel's examples for `BONDS`; the
  published formulas for the calculators and the fitness programs; and
  Gerry Jackson's Forth-2012 suite. A test that once found a mistake
  stays, and the release notes name the tests each release added.
- **The documents are checked like the code.** Every session in the
  manual, the tutorial and the guides is typed at the emulated TI-74 when
  they are made, and what the display shows must be what the page says;
  every picture of the display is the display the keys left; the sizes
  are measured, not estimated; and the repository's own checks find a
  library that redefines a ROM word, a line too long for `INCLUDE`, a
  program without a card, or a page of this website older than its
  source. GitHub runs the tests on every push.
- **Reviews.** Astra reviewed releases 2.3.4b and 2.3.4c in detail; each
  review's findings were fixed, with new tests, before the next release
  (*New in 2.3.4c* and *New in 2.3.4d*).
- **The TI-74 itself.** On a TI-74, with a Soigeneris COMBO
  cartridge and the Universal BackPack Drive, Forth74 starts, runs, and
  reads and writes files. The TI-74 taught what no emulator could: code
  in the cartridge runs about 5.3 times slower than the emulators count,
  so `MS`, `DWELL` and the timings that matter were set from a
  measurement on it, and the BackPack opens a file only by its bare 8.3
  name, which `DOS` now follows. *What is verified, and what is not*
  lists what still rests on emulation: most of the libraries and
  applications have yet to run on a TI-74.

The same tools that test it make it: `tools/build.py` builds the
cartridge from its sources, `docs/build_docs.py` the PDFs and
`docs/build_site.py` this website, so that a release is the repository
at one commit, built and checked by one command each, and GitHub
publishes it (`.github/workflows/release.yml`) once the tests pass and
the run under TI's ROMs is recorded.

## Credits

- CPU semantics, cycle counts and opcode tables: MAME's TMS7000 core (BSD-3).
- TI-74 hardware notes: MAME's ti74 driver.
- OS interface, cartridge header, keyword table, the I/O routine's entry
  and cartridge CRC: reverse-engineered from the TI-74 system ROMs and TI's
  cartridges during the Snek74 project.
- The PAB, OPEN's data, the attribute bits, the commands and the status
  codes: TI's *Intelligent Peripheral Bus: Structure, Timing, and Protocol
  Specification* (rev. 3.2, 1983). Cameron Kaiser's `asmtrm` confirmed the
  layout on hardware, and Jim Brain's HEXTIr firmware showed how a modern
  drive and serial port answer; the emulator's device model follows both.
  No code was taken from either.
- The tester in `tests/files/100.TESTER` follows the style of John Hayes'
  tester.fr.
- Function coefficients and test references: mpmath. Range reduction after
  W. J. Cody and W. Waite, and M. Payne and R. Hanek.
- Gerry Jackson's Forth-2012 test suite, used for testing (not included).

## License

Forth74 is released under the MIT License (`LICENSE`). The TMS7000
emulator and disassembler in `tools/` are derived from MAME and stay under
its BSD 3-Clause license (`THIRD_PARTY_NOTICES.md`).
