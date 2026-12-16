# Questions and answers

## What is Forth74?

A Forth system in a 32 KB cartridge for the Texas Instruments TI-74
BASICALC, a pocket computer of 1985. It turns the TI-74 into an
interactive Forth machine: an interpreter and compiler with 372 words,
sixteen-digit decimal floating point, files on a drive, printers and
serial ports, and the machine's own code. It is free software, under the
MIT License.

## What do I need to run it?

A TI-74, a memory cartridge to put the image on (a Soigeneris FLASH or
COMBO cartridge, or a board of your own with a 32 KB EPROM or flash
chip), and a programmer for the chip. A drive is not needed to start,
but it is where your programs, Forth74's libraries and its applications
are kept. [Getting started](/getting-started.html) goes through it all.

## Will it run on a TI-95, or a TI-74S?

Not on the TI-95: its cartridge slot and DockBus are the TI-74's, but
its processor, system ROM and display are its own, so a TI-74 image means
nothing to it. The TI-74S, with a blank faceplate in place of the legends
for the second functions, is otherwise a TI-74 ([the technical
reference](/ti74ref/index.html) has the details), though Forth74 has only
been tried on the TI-74 itself.

## Can I try it without a TI-74?

Yes. [The emulator](/emulator/index.html) runs a TI-74 on this site, in
your browser, with Forth74 plugged in, every library, application and
example on its drive, a printer, a terminal on a serial port and a
clock. It keeps your words and files between visits. It starts on an
emulated operating system, the model of the TI-74's OS that the tests
run under, which needs nothing of TI's; with images of TI's own ROMs it
runs those instead, and they stay in your browser.
[The desktop emulator](/project/emulator.html) is the same TI-74 in
Python, with drives as folders on your computer and serial ports to
other programs; it runs TI's ROMs, which you supply yourself.

## What happens to my BASIC programs?

Forth and BASIC share the TI-74's 8 KB of memory, and Forth keeps its
dictionary where BASIC keeps its program, so **save a BASIC program
before entering Forth**, which writes over it. Leaving Forth with `BYE`
gives BASIC an empty memory; your Forth words stay where they are, and
next time Forth starts `warm`, with them still there, unless BASIC has
used the memory in between. `SAVE 100.NAME` keeps the dictionary in a
file, whatever happens.

## Which drives and devices work?

Any DockBus or Hexbus device, through the same file words. Drives answer
as device 100: the SD card of a HEXTIr, and the BackPack drive of a
Soigeneris HEXBUS adapter (including the Universal BackPack Drive, which
takes names of eight letters and three). Printers, serial ports, modems
and the clocks of the HEXTIr and the BackPack drive work too: [the
manual's chapter on files and devices](/manual/files-and-dockbus-devices.html)
says how, and [the technical reference](/ti74ref/index.html) describes
the devices themselves.

## How fast is it?

On whole numbers, loops, tests, arrays and sorting, Forth74 is five to
ten times faster than TI-74 BASIC on the same machine. On floating point
the two are close, since BASIC's arithmetic runs from the processor's own
fast ROM; Forth74 carries more digits. [The benchmarks](/libraries/benchmarks.html)
compare fourteen programs written in both, and words written in machine
code run faster still.

## How exact is the floating point?

Sixteen significant digits, decimal, correctly rounded, with every
function of the Forth-2012 Floating-Point word set; BASIC's numbers have
13 to 14. Being decimal, 0.1 is exact, as it is in BASIC. `F.` shows ten
digits until `SET-PRECISION` asks for up to sixteen. [The manual's appendix on
performance and accuracy](/manual/performance-and-accuracy.html) gives
the figures.

## Do I have to type in capitals?

No. Names of words are the same in small letters or capitals, so `dup`
is `DUP`; the TI-74 types small letters unless SHIFT is held or UCL is
on. Text keeps its letters as typed, and [an appendix of the
manual](/manual/letter-case.html) lists the few places where capitals
count.

## How do I stop a program, or leave Forth?

**BREAK** stops a running program and goes back to waiting for a line.
`BYE` goes back to BASIC. OFF switches the TI-74 off, and it comes back
in Forth, with your words.

## Is it the standard language?

Forth74 follows Forth-2012, the current standard: all of the Core, Core
Extension, Double, Exception and Locals word sets, the Floating-Point set
and its extensions apart from the IEEE binary formats, and the parts of
Facility, File, String and Programming-Tools that make sense on the
TI-74, and it has been tested with Gerry Jackson's Forth-2012 test
suite. [The
manual's appendix](/manual/forth-2012.html) gives the details, and [the
page on standards](/forth/standards.html) the history.

## Why does the banner say {{CART}} when the release is {{VERSION}}?

The banner is the cartridge's version. A release with a letter after its
number brings new programs and documents for the same cartridge, so the
image, and its banner, stay as they were and there is nothing to flash.

## How was it tested?

By its tests, run every release: the cartridge in an emulator of the
TI-74's processor, both with a model of the TI-74's operating system and
with TI's own ROMs; the core words, the floating point against Python's
decimal arithmetic and mpmath, every library and application, the
assembler against a cross-assembler, and every example in the guides,
typed at the emulated TI-74 and compared with what the guide shows. Since
December 2026 it has run on a TI-74, with a Soigeneris cartridge and the
Universal BackPack Drive, where the testing goes on. [What is verified, and
what is not](/project/what-is-verified-and-what-is-not.html) keeps the
account.

## Can I make a cartridge of my own?

Yes. [The cartridge developer's guide](/devguide/index.html) describes
the TI-74 as a cartridge sees it, and goes line by line through a small
sample cartridge, in the repository's `devkit` folder, built with the
same tools as Forth74.

## Where do I report a problem, or ask a question?

On [GitHub](https://github.com/prstoetzer/Forth74/issues), with what you
typed, what the display showed, and the release you were using.
