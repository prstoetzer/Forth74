# Sources {#ref-sources}

- Texas Instruments, the TI-74's internal ROM (C70009) and system ROM
  (1060281-101), read and run with `tools/ti74rom.py` and
  `tools/ti74sys.py` from your own copies; they are not in the
  repository.
- Texas Instruments, *TI-74 BASICALC Technical Data Manual*: 27 pages
  on the software system, the hardware, the input and output expansion
  and the bus protocol, with schematics of the processor board, the
  keyboard and display board and the display's glass. Scanned at
  dunfield.classiccmp.org/ti/ti74tdm.pdf, read here through the Internet
  Archive's copy of that page.
- Texas Instruments, *Intelligent Peripheral Bus* specification,
  revision 3.2, section 5 (the PAB and the commands); *TMS7000 Family
  Data Manual* (the instruction set and the peripheral file).
- MAME, at github.com/mamedev/mame (BSD licence): the TI-74 driver
  `ti74.cpp`, the TMS7000 core in `cpu/tms7000`, the display controller
  `hd44780.cpp` and the Hexbus `hexbus.cpp`.
- Jim Brain, RETRO Innovations, the HEXTIr's firmware and BASIC
  examples, github.com/go4retro/HEXTIr (GPL 2; version 0.9.3.4).
- Soigeneris, *HEXBUS Adapter User Manual*, version 1.2 (February 2025),
  soigeneris.com; the *Backpack+ TPDD Drive Manual*, version 1.7
  (January 2025), which covers the Universal BackPack Drive, and that
  drive's firmware, *Universal Backpack V1.20 RC* (the drive tested runs
  V1.37); and the FLASH and
  COMBO cartridges' manual, version 1.7.
- Cameron Kaiser, *asmtrm*, github.com/classilla/asmtrm (BSD licence),
  and "The Texas Instruments CC-40 invades Gopherspace (plus TI-74
  BASICALC)", oldvcr.blogspot.com, December 2025.
- Collectors' notes: Thimet's calculator collection (thimet.de) on the
  PC-324; the Datamath Calculator Museum (datamath.org); the AtariAge
  forum's CC-40 threads on the CI-7 and the cartridges; Wikipedia's
  articles on the TI-74, the CC-40 and the Hexbus.
- The CIduino7 project, github.com/molleraj/ti95interface.
- The Forth74 repository: its *Cartridge Developer's Guide*, from whose
  research much of this book comes, `src/hal.asm` for a complete
  cartridge's use of the operating system, `tools/` and `emulator/`.
