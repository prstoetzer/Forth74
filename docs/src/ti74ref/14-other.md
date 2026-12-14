# Other devices {#ref-other}

## TIIF2 and the PC-IF {#ref-tiif}

TIIF2, by Peter Engels, lets a PC answer a TI-74 or CC-40 as a drive.
The HEXTIr's examples, which he updated to run on both, show that TIIF2
takes the
HEXTIr's drive commands (`mkdir`, `cd`, `md`, `rn a=b`, `chdir`, `del`)
and relative files, that its paths name a volume (`j:/` in place of
`/`), and that it redirects files to folders by their extension, so that
a name needs an extension the redirection does not claim. They tell the
two apart with `CALL IO(45,1,S)`, taking a status of 4 for TIIF2, whose
drive they then call 101 (HEXTIr). TI's own PC interface, the PC-IF,
did the same job in its day: asmtrm's programs load "through a HEXTIr,
BackPack or PC-IF" (asmtrm).

## The Hexbus to DockBus converter {#ref-converter}

The DockBus and the Hexbus are electrically compatible but have
different connectors: the TI-74's is a single row of ten, the CC-40's
two rows of four. A passive board joins them, in either direction, so
that CC-40 peripherals work with a TI-74 and the other way round
(RETRO Innovations' converter, and others home-made). The Soigeneris
adapter carries both connectors.

## Cassette interfaces of today {#ref-ciduino}

The CIduino7 project emulates the CI-7, to send programs between a TI-74
or TI-95 and a Linux computer through the cassette's protocol
(`github.com/molleraj/ti95interface`). A teardown of the CI-7 found
little inside it: a 74HC367 line buffer, an op amp and passive parts
(AtariAge forum).

## Emulators {#ref-emulators}

| Emulator | What it covers |
|------------------------|--------------------------------------------------|
| MAME (`ti74`, `ti74a`) | the TI-74 with its ROMs and cartridges |
| PockEmul | the TI-74 and TI-95, among other pocket computers |
| `emulator/ti74emu.py` | this repository's: TI's ROMs (yours), cartridges, drives in a folder that answer as a HEXTIr, a BackPack or a plain drive, a printer, serial ports, the HEXTIr's clock, and a debugger |
| `tools/tms7emu.py` | this repository's model of the operating system, which the tests use, with the same drives and clock |
