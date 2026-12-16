# TI-74 emulator

A TI-74 BASICALC in your browser (or in a window of its own), running
Texas Instruments' own ROMs on the same machine model the Forth74 tests
use. You supply the ROMs; none of TI's code is in this repository.

There is also [an emulator on the website](https://prstoetzer.github.io/Forth74/emulator/index.html),
which needs nothing installed and no ROMs: a JavaScript port of the same
models (in `browser/`), checked against them instruction for instruction
by `tests/t_webemu.py`, running Forth74 on the emulated operating system
the tests use, or on TI's ROMs if you give it them. Its drives are
folders kept in the browser. This one, in Python, is the one for folders
on your computer and serial ports to other programs.

```
python3 emulator/ti74emu.py --roms /path/to/roms [--cart build/forth74.bin]
```

Python 3.8 or later is all it needs. It starts a small web server on
your computer (127.0.0.1 only) and opens the page in your browser; with
[pywebview](https://pywebview.flowrl.com/) installed (`pip install
pywebview`) it opens a window of its own instead.

## ROMs

The directory given with `--roms` (or `TI74_ROMS`) must hold the CPU's
internal ROM, `c70009.ic2` (4 KB), and the system ROM (32 KB, a file
whose name ends in `.ic1`). MAME knows two revisions of the system ROM,
HN61256PD12 and HN61256PC93; the emulator has been tried with PD12, and
it tells which one it was given. Without `--roms`, the page asks for the
two files and copies them to the settings folder.

## What it emulates

- The TMS70C46: the TMS7000 instruction set, IOCNT0 and its three
  interrupts, timer 1 (prescaler, decrementer, capture), IDLE, the
  ports, the control register P24 and the DockBus port P14/P15.
- The HD44780 display controller, its 31 visible characters and the 14
  indicators, drawn from the controller's own memory.
- The 8x8 keyboard matrix. Type on your keyboard (characters go in with
  the right SHIFT, CTL or UCL), or click the keys. Paste types text in:
  a whole program at once.
- The banked system ROM, the power latch (OFF, and the switch-off after
  some minutes without a key), ON and the reset button.
- Cartridges: ROM images up to 32 KB at 4000h, and RAM cartridges of 8,
  16 or 32 KB that keep their contents (an 8 KB one appears four times
  over the window, as simple address decoding would give).
- DockBus peripherals at the wire level: the TI-74's own PAB executor
  talks to them through HSK, BAV and the four data lines. Set them up on
  the Peripherals page: storage folders (each TI-74 file a file of the
  same name, subfolders as directories, answering as a HEXTIr drive with
  its command channel and `$` catalogue, as the BackPack drive of the
  Soigeneris adapter, which reads a text file as the real one does, in
  raw blocks of the record length asked for (128 if none) with no regard
  for the ends of lines, and takes commands as the Universal BackPack
  Drive's firmware does (`tmset` with the time on the same line, its
  statuses), or as a drive with neither; a name in capitals or
  not finds the same file, as on the HEXTIr's FAT card, while a `$`
  catalogue pattern matches letter for letter, as the HEXTIr's does;
  text stays plain text, so Forth source and BASIC listings
  can be edited on the computer, and a file whose records are not all
  printable text, or whose first line begins `TI74FILE`, goes into a
  small container of its own so that it reads back exactly), a printer
  (output on the page and in a file) and serial ports (a loopback plug,
  `tcp:host:port` to another program, or `listen:port`; a read takes
  what arrived up to the first CR or LF, CR LF counting once even when it
  comes in two parts, and a line longer than the read takes comes in
  parts), and the HEXTIr's clock, device 230: the computer's time with
  the offset its last setting left, kept to the fraction of a second and
  saved with the preferences, taking a time as the HEXTIr does, six
  numbers with any day from 1 to 31 carried on into the next month (29
  February 2025 becomes 1 March). Device 1, the CI-7 cassette, which the
  TI-74 drives bit by bit itself, is not emulated.
- Memory survives: closing the emulator (or Ctrl+C) saves the whole
  machine, and next time it carries on where it was. `--fresh` starts
  with blank memory.
- A debugger: pause, step, breakpoints, registers, memory, disassembly.

## Keys

| Your keyboard | TI-74 |
|---|---|
| characters | the keys that type them |
| Enter | ENTER |
| Esc, F8 | BREAK |
| arrows | arrows |
| Backspace | ← then DEL |
| Delete, Insert | DEL, INS (SHIFT 7, SHIFT 8) |
| Home, F4 | CLR |
| F1, F2 | FN, CTL for the next key |
| F3 | MODE |
| F5 | RUN |
| F6 | +/- |
| F7 | UCL (SHIFT CLR) |
| F9 | OFF |
| F10 | ON |
| Ctrl+letter | CTL+letter |
| Alt+letter | FN+letter |

## Timing

Every instruction is given its full-speed time at 2 MHz (the 4 MHz
crystal divided by two). The TI-74 also slows its reads of the system
ROM and of cartridges, by an amount set in P24 that MAME's author put at
about four times for the TI-74's usual setting. The Timing menu can
apply that estimate to code running from those areas.

## Settings

Settings, the saved machine, RAM cartridges and the default storage
folder are kept in `~/.config/ti74emu` (Linux),
`~/Library/Application Support/TI74Emu` (macOS) or `%APPDATA%\TI74Emu`
(Windows); `--settings` chooses another folder.

## Credits

The CPU core, the timer and interrupt behaviour, the display controller
and the DockBus signalling follow MAME's `tms7000.cpp`, `ti74.cpp`,
`hd44780.cpp` and Hexbus notes (BSD 3-Clause; see
`THIRD_PARTY_NOTICES.md` at the top of the repository). The 5 by 7
character shapes in `font5x7.py` were drawn for this program after the
HD44780's A00 character set. TI's ROMs are not included and are not
needed to build or test Forth74 itself.
