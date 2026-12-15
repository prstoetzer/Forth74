# About this reference {#ref-about}

This is a reference to the TI-74 BASICALC as a machine: its hardware, the
operating system in its two ROMs, and the peripherals that plug into its
DockBus, from TI's own of 1985 to the drives, serial adapters and clocks
made for it since. It is meant to be looked things up in: most of it is
tables, each fact said once, in the chapter where it belongs. The
*Cartridge Developer's Guide* in this repository covers the same ground
from the side of writing a cartridge, with worked examples; this book
gives the whole picture and the details a guide leaves out.

| Part | Chapters |
|-------------------|--------------------------------------------------|
| The machine | the hardware; the instruction set |
| The operating system | the ROMs and starting up; the routines and traps; the RAM and the registers; the display and the keyboard; files and devices; BASIC; cartridges |
| The peripherals | device numbers; TI's peripherals; the HEXTIr; the Soigeneris HEXBUS adapter and its BackPack drive; other devices |

## How the facts are known {#ref-sources-kinds}

Little of the TI-74's inside was ever published, and much of what follows
was found by reading TI's code. Each fact therefore carries its source,
in a column of its own or in brackets after it:

| Source | What it is |
|-----------|--------------------------------------------------------------|
| ROM | TI's two ROMs, the TMS70C46's internal 4 KB (C70009) and the 32 KB system ROM (1060281-101, HN61256PD12), read with `tools/ti74rom.py` and run on `tools/ti74sys.py`, the repository's emulation of the whole TI-74. A fact marked ROM was read in TI's code and, where it could be, watched as the code ran. The images are TI's and are not in the repository. |
| MAME | the TI-74 and TMS7000 drivers of the MAME emulator (`ti74.cpp`, `tms7000.cpp`, `hd44780.cpp`, `hexbus.cpp`): the board, the memory map, the ports and the keyboard as MAME models them |
| TDM | TI's *TI-74 BASICALC Technical Data Manual*, written for designers of peripherals: 27 pages on the hardware, the memory and the DockBus with its protocol and timing, and schematics of the two boards and of the display's glass |
| TI | TI's other documents: the *Intelligent Peripheral Bus* specification (revision 3.2), the *TMS7000 Family Data Manual*, and TI's own names for routines and devices |
| HEXTIr | the HEXTIr's firmware, `github.com/go4retro/HEXTIr` (Jim Brain, version 0.9.3.4), read for every command and answer it gives, with its BASIC examples |
| Soigeneris | the *HEXBUS Adapter User Manual*, version 1.2 (Soigeneris, February 2025), for the adapter and its BackPack drive; the *Backpack+ TPDD Drive Manual*, version 1.7 (January 2025), for the BackPack Drive+ and the Universal BackPack Drive; the UBPD's firmware *Universal Backpack V1.20 RC*, read, and a drive running V1.37, tried |
| asmtrm | Cameron Kaiser's terminal program for the CC-40 and the TI-74 (2025), which has run on real machines |
| Forth74 | what Forth74 does, tested under the repository's model of the operating system and under TI's ROMs, and since 2026 on a TI-74 with a Universal BackPack Drive |

Where sources disagree, the ROM wins, and the disagreement is noted where
it has misled anyone. The Technical Data Manual gave this edition the
connectors' pin-outs, the bus's timing, the power supply and TI's own
layout of the RAM; its schematics are scans of drawings too wide for the
page, legible in most places, and only what could be read is used. Some
things are still not known; chapter \ref{ref-unknown} lists them and how
each could be settled.

## Conventions {#ref-conventions}

Numbers ending in `h` are hexadecimal, as `4000h`; others are decimal.
r0 to r127 are the processor's registers, A and B the first two; a pair
r10:r11 holds a 16-bit value with its high byte in r10. Pn is a
peripheral register. *Bank 2, D00Eh* is an address in one 8 KB bank of
the system ROM. Addresses in the system ROM are those of the PD12
revision; the other revision, PC93, has not been compared. A *nibble* is
four bits, the unit the DockBus carries.

The operating system keeps text *back to front*: a string's first
character at the highest address, the rest below it. TI's messages, the
line editor's line, file names and the keyword table are all stored that
way, and the display routines read them downward.
