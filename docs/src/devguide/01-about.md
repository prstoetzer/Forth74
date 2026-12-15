# About this guide {#about-this-guide}

A TI-74 cartridge is a ROM of up to 32 KB that plugs into the slot on
the back of the calculator and appears in its memory at 4000h. The
operating system looks for it when the TI-74 is switched on, and runs a
program in it when its name is typed at the BASIC prompt, as
`RUN "PASCAL"` runs TI's Learn PASCAL. Once running, the cartridge has
the machine to itself: the processor, 8 KB of RAM, the display, the
keyboard and the DockBus port, with the operating system's routines on
hand to call.

This guide puts together what is known about making one: the hardware,
the format of a cartridge image, how the operating system finds a
cartridge and starts it, the services it offers, the DockBus, and a map
of TI's ROMs themselves. Most of it was worked out by reading TI's
system ROMs and running them on an emulated TI-74. It also describes the
tools in the Forth74 repository that build, check and test a cartridge,
including that emulator and a TI-74 emulator to use, walks through a
small sample cartridge line by line, and shows how Forth74, a large
cartridge, is put together.

It is written for programmers who know some assembly language. The
TI-74's processor is a TMS70C46, a member of TI's TMS7000 family;
appendix \ref{the-tms7000-instruction-set} summarises its instructions.

## How the facts are known

Much of this guide rests on reverse engineering, and some of it on a
single source, so each fact is given with where it comes from. These are
the sources:

| Source | What it is |
|-----------------|------------------------------------------------------|
| ROM | The TI-74's two ROMs, the TMS70C46's internal 4 KB (C70009) and the banked 32 KB system ROM (1060281-101, HN61256PD12), read with `tools/ti74rom.py` and run on the whole-machine emulator `tools/ti74sys.py`: a fact marked ROM was read in TI's code and, wherever a cartridge can see it, checked by running that code. TI's cartridges (Learn PASCAL, Mathematics, Statistics, Chemical Engineering, Finance) were read during earlier projects. The ROM images are not in the repository. |
| TI | TI's documents: the *Intelligent Peripheral Bus* specification (revision 3.2), on which the DockBus is built, and the names TI gave the operating system's routines. |
| MAME | The TI-74 and TMS7000 drivers of the MAME emulator, `ti74.cpp` and `tms7000.cpp`: the memory map, the ports, the display and the keyboard matrix as MAME models them. |
| asmtrm | Cameron Kaiser's *asmtrm*, a terminal program in TMS7000 assembly for the CC-40 and the TI-74 (2025, BSD licence), which has run on real TI-74s with a StarDust DockBus adapter. What it does is known to work on hardware. |
| Forth74 | What Forth74 does, tested both under the repository's model of the operating system and under TI's own ROMs, and since December 2026 on a TI-74 with a Soigeneris cartridge and the Universal BackPack Drive. |

Where a source disagreed with the ROM, the ROM's answer is given, and
the disagreement noted where it misled earlier work. Chapter
\ref{what-is-not-known-yet} lists what the ROMs settled and what is still
open, mostly about the hardware around the processor.

## Conventions

Numbers ending in h are hexadecimal: 4000h. Registers are written rN in
decimal, as the TMS7000's assembly language has them: r92 is the
register at address 5Ch. A pair of registers holding a 16-bit value is
named by its low register, and its high byte is the register below: the
pair r117:r118 has its high byte in r117, and an instruction such as
`MOVD %4000h,R118` loads it. Memory holds 16-bit values high byte first,
the processor's own order.

The assembly language in this guide is that of the repository's
assembler, `tools/tms7asm.py`, which follows TI's: `%` marks an
immediate value, `@` a memory address, `*` a register pair used as a
pointer, and `P` a peripheral register (chapter \ref{the-toolchain}).

The sample cartridge, `devkit/hello.asm`, is in the repository, with a
test that builds it and runs it in the emulator each time the tests run.
