# Assembling on a computer {#assembling-on-a-computer}

The same sources assemble on a computer with `tools/tms7asm.py`, the
assembler that builds Forth74 itself. It needs only Python, makes a
listing with the address and bytes of every line, and has room for
more than `ASM` (chapter \ref{writing-assembly-language}). Its `--bload`
option writes the code as the hexadecimal text that `BLOAD` reads, 32
bytes a line.

## Two addresses from the TI-74

A source that uses its own addresses must be assembled for the address
it will be loaded at, and a code word needs the address of `NEXT`. Both
come from the TI-74. The first word defined after `COLD` always lands
at the same place, and `NEXT,` lays down a branch to `NEXT` whose
address can be read back:

```session fresh
CREATE SP 104 ALLOT  HEX SP U. DECIMAL   → 221A
HEX HERE NEXT, 1+ @ U. -3 ALLOT DECIMAL  → 6A91
```

`NEXT`'s address belongs to this build of Forth74 and changes with a
new one; the buffer's changes only with the words defined before it.

## Assembling

A routine that runs anywhere, or a code word, needs nothing more than
its source; the `--start` option gives the address the image starts
at, and `-D` defines a name:

```text
python3 tools/tms7asm.py asm/SUM  --start 0 --bload SUMHEX
python3 tools/tms7asm.py asm/BITS --start 0 --bload BITSHEX -D next=6A91h
```

A routine that uses its own addresses is assembled for its buffer. A
two-line file sets the address and takes the source in:

```text
        org  221Ah          ; SP, made first after COLD
        include "SATPASS"
```

```text
python3 tools/tms7asm.py SATAT --start 221A --bload SATHEX -l SATAT.LST
```

`-l` writes the listing. The files written by `--bload` go to the drive
under their own names, and `BLOAD` reads them into a buffer or into a
code word:

```forth
COLD
CREATE SP 104 ALLOT  SP BLOAD 100.SATHEX .
SP MCALL
CODE BITS HERE BLOAD 100.BITSHEX ALLOT END-CODE
```

## Trying it in the emulator

The emulator in `emulator/` runs TI's own ROMs with Forth74 in the
cartridge port (`python3 emulator/ti74emu.py --roms ROMS --cart
build/forth74.bin`). Its drives are folders on the computer, set up on
its Peripherals page, so the files that `--bload` writes, and the
sources for `ASM`, go straight into the folder of drive 100. Its
debugger pauses the processor, steps it an instruction at a time, stops
it at a breakpoint, and shows the registers, memory and disassembly:
the place to watch a routine that misbehaves, where a crash costs
nothing and the reset is a click.

The tests of the repository go further and run every example on the
emulated TI-74: `python3 tests/t_apps.py ASM-EXAMPLES` assembles each
with `ASM`, compares the bytes with those of `tools/tms7asm.py`, and
runs them.
