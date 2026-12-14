# Introduction {#introduction}

Forth74 can take a program below Forth, to the TI-74's own processor,
the TMS70C46. Machine code runs ten to forty times faster than the same
work in Forth, reaches every register and every address, and can do what
Forth cannot, such as drive the display controller dot by dot or run a
tight timing loop. This guide shows how to write it in assembly language
and run it, with nothing but the TI-74, Forth74 and a drive:

- **Routines for Forth programs**: a piece of machine code that a Forth
  word calls with `MCALL`, passing values in and out through the
  processor's registers.
- **Words in machine code**: Forth words whose whole body is machine
  code, working on the data stack like any other word.
- **Whole programs**: machine code that does a complete job on its own,
  loaded and started from Forth.

## The tools

| Tool | Where | What it does |
|------------------|----------|------------------------------------------------------------|
| `EDITOR` | `lib/` | a source editor on the TI-74: writes the assembly source to a file on the drive |
| `OPCODES` | `lib/` | the TMS7000's mnemonics, which `ASM` and `DISASM` share |
| `ASM` | `apps/` | the assembler: a source file on the drive into machine code in memory, in two passes |
| `DISASM` | `lib/` | machine code shown as the instructions it holds |
| `MONITOR` | `apps/` | memory shown, changed and searched in hex, code disassembled, routines called |
| `MCALL`, `MREGS` | the ROM | call machine code, with the registers it is given and gives back |
| `CODE`, `NEXT,` | the ROM | make a Forth word whose body is machine code |
| `BSAVE`, `BLOAD` | the ROM | write memory to a file as hex text, and read it back |
| `tools/tms7asm.py` | a computer | the same assembly language, assembled on a computer, with listings |
| `tools/tms7dis.py` | a computer | a disassembler, MAME's, which `DISASM` matches |
| `emulator/` | a computer | a TI-74 to try machine code on before a real one |

The examples are in the repository's `asm` folder: `MUL8`, `SUM`, `BITS`,
`UPPER`, `SATPASS` and `KEYCODE`, described in chapters \ref{examples}
and \ref{whole-programs}, and `ASMCODE`, the source of the assembler's
own machine code. Copy them to the drive under their own names
(`asm/BITS` becomes `100.BITS`).

## Room

The TI-74 gives Forth74 6110 bytes for the dictionary, and the tools
take a good part of it, so they are loaded for the work in hand and
forgotten afterwards:

| Loaded | Bytes | Left for code and words |
|------------------------------|----:|-------------------------------------:|
| `OPCODES`, `ASM` | 5540 | 570 |
| `OPCODES`, `DISASM`, `MONITOR` | 3464 | 2646 |
| `EDITOR` | 3688 | 2422 (with the editor's 1500 for text) |

The assembler and the monitor do not fit together. A program is
written with the editor, assembled, tried and saved; then the monitor
looks at it if something is wrong. `COLD` empties the dictionary between
the steps, and the markers `-OPCODES`, `-DISASM`, `-ASM` and `-MONITOR`
each forget one tool and what came after it. `SAVE` and `OLD` bring a
set of tools back in seconds rather than loading them again, and chapter
\ref{running-machine-code-from-forth} shows how the code itself is kept
through all this.

## Three ways of working

**On the TI-74 alone.** Write the source with `EDITOR` and save it; load
`OPCODES` and `ASM` and assemble it into memory; try it with `MCALL`,
`RUN` or as a word made by `CODE-FILE`; keep it with `BSAVE` or `SAVE`.
Chapters \ref{writing-assembly-language} to \ref{whole-programs}.

**On a computer, run on the TI-74.** Write the same source on a
computer and assemble it there with `tools/tms7asm.py`, which writes the
code as the hex text that `BLOAD` reads; copy that to the drive and load
it into a buffer or a word.
Chapter \ref{assembling-on-a-computer}.

**On a computer with the emulator.** The emulator in `emulator/` runs
TI's own ROMs with Forth74 in its cartridge port, and its drive is a
folder on the computer: everything in this guide can be tried there
first, where a crash costs nothing.

Machine code can do anything, including crash the TI-74. A crash needs
the reset; a dictionary saved before it with `SAVE` comes back with
`OLD`. Save the source before trying new code.
