# Downloads

Everything is free, under the MIT License, and comes from [the
repository on GitHub](https://github.com/prstoetzer/Forth74). Each
release there carries the cartridge image, the files that load it
into RAM in the slot, and the guides as PDFs; the libraries,
applications and tools are in the repository itself.

## The cartridge

- **[forth74.bin](https://github.com/prstoetzer/Forth74/releases/latest/download/forth74.bin)**,
  from the latest release: the image to put on a cartridge, 32 768 bytes
  for addresses 4000h to BFFFh, checksum `{{CRC}}` in its last two bytes.
  Its banner says `Forth74 {{CART}}`. [The cartridge programming
  guide](/cartridge/index.html) shows how to put it on a Soigeneris
  cartridge.
- **[RAMLOAD](https://github.com/prstoetzer/Forth74/releases/latest/download/RAMLOAD)**
  and **[FORTH74](https://github.com/prstoetzer/Forth74/releases/latest/download/FORTH74)**,
  to load the image into 32 KB of RAM in the cartridge slot, such as a
  COMBO cartridge's, from a drive, with no programmer: copy both to the
  drive's card and type `RUN "100.RAMLOAD"` at BASIC's prompt. [The
  guide's chapter *RAM in the slot*](/cartridge/ram-in-the-slot.html)
  has the steps.
- **[FORTH74R.bin](https://github.com/prstoetzer/Forth74/releases/latest/download/FORTH74R.bin)**,
  the image for TI's own RAM cartridge program, RWRAM, upside down as
  RWRAM keeps an image: load it with `L`, `3` and `FORTH74R`, then verify
  with `V`. [The same chapter](/cartridge/ram-in-the-slot.html#with-tis-rwram)
  says what RWRAM needs.
- **[Every release](https://github.com/prstoetzer/Forth74/releases)**, and
  [what each one brought](/project/releases.html). A release with a
  letter after its number, as {{VERSION}}, has new programs and documents
  on the same cartridge as the release before it, so there is nothing to
  flash: copy the files that changed to the drive.

## Programs for the drive

Copy these to the drive's card as they are; on the TI-74 each is then
`100.` and its name, to load with `INCLUDE`:

- **[lib/](https://github.com/prstoetzer/Forth74/tree/main/lib)**, the 35
  libraries: strings, arrays, formulas, an editor, mathematics, pictures
  on the display, dates and clocks, finance, checked backups and more.
- **[apps/](https://github.com/prstoetzer/Forth74/tree/main/apps)**, the 38
  applications, from `SATTRACK` to the games.
- **[examples/](https://github.com/prstoetzer/Forth74/tree/main/examples)**,
  the example programs the examples book explains, and
  **[asm/](https://github.com/prstoetzer/Forth74/tree/main/asm)**, the
  assembly language examples.
- **[The whole repository as a ZIP file](https://github.com/prstoetzer/Forth74/archive/refs/heads/main.zip)**,
  with all of these, the sources, the tools and the tests.

## The guides as PDFs

The same text as the web pages, laid out to print or keep:

| Guide | What it covers |
|-------|----------------|
| [Reference Manual](/Forth74-Manual.pdf) | the system, the language, floating point, files and devices, machine code, every word |
| [Tutorial](/Forth74-Tutorial.pdf) | twenty short lessons, from the stack to files, devices and machine code |
| [Reference Card](/Forth74-Reference-Card.pdf) | all 372 words on six panels that fit in the TI-74's case |
| [Example Programs](/Forth74-Examples.pdf) | each example, its words, a session and its listing |
| [Libraries and Applications](/Forth74-Libraries.pdf) | every library and application, with pictures of the display |
| [Program Cards](/Forth74-Program-Cards.pdf) | a card for each application, four to a page |
| [Assembly Language Guide](/Forth74-Assembly-Guide.pdf) | TMS7000 code written, assembled and debugged on the TI-74 |
| [Cartridge Programming](/Forth74-Cartridge-Programming.pdf) | putting Forth74 on a Soigeneris cartridge |
| [Cartridge Developer's Guide](/Forth74-Developers-Guide.pdf) | making a TI-74 cartridge of your own |
| [TI-74 Technical Reference](/TI-74-Technical-Reference.pdf) | the TI-74 from the inside: hardware, ROMs, DockBus, peripherals |

## Tools for the computer

In [tools/](https://github.com/prstoetzer/Forth74/tree/main/tools), for
Python 3:

- `flashcart.py` puts the image into a bank of a Soigeneris cartridge's
  flash chip, checking the backup first.
- `ramcart.py` makes `RAMLOAD`, `FORTH74` and `FORTH74R.bin`, and makes
  any other 32 KB cartridge image into text for `RAMLOAD` to load, or
  into a file for RWRAM.
- `omm2sat.py` makes `SATTRACK`'s file of orbital elements from GP data,
  and with `--amsat` fetches AMSAT's daily bulletin from
  [orbdata.amsat.org](https://orbdata.amsat.org); `SATKEY`, among the
  applications, adds to it on the TI-74.
- `bpfile.py` turns a text file into the BackPack drive's records, and
  back.
- `build.py` builds the cartridge from its sources, and the tests in
  [tests/](https://github.com/prstoetzer/Forth74/tree/main/tests) check it.

[The emulator](/emulator/index.html) runs a TI-74 with Forth74 on this
site, in your browser: nothing to download. [The desktop
emulator](/project/emulator.html), in
[emulator/](https://github.com/prstoetzer/Forth74/tree/main/emulator),
runs one on your computer with TI's own ROMs, which you supply.
