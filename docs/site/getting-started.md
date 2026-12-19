# Getting started

Forth74 is a cartridge image: a file of 32 768 bytes that goes onto a
memory cartridge and plugs into the TI-74, where BASIC starts it with
`RUN "FORTH"`. This page goes through what you need, the two ways to
run it, and a first session. [The reference manual's own chapter on
getting started](/manual/getting-started.html) and [the cartridge
programming guide](/cartridge/index.html) have every detail.

## What you need

- **A TI-74 BASICALC.** Forth74 runs on the TI-74 only: its cousin the
  TI-95 PROCALC takes the same cartridges, but its images are not
  interchangeable with the TI-74's.
- **A cartridge to put Forth74 on.** A Soigeneris FLASH or COMBO
  cartridge keeps up to sixteen cartridge images in banks of one flash
  chip, chosen with DIP switches, and leaves TI's own cartridges in the
  other banks. A cartridge board of your own with a 32 KB EPROM or flash
  chip works too.
- **A programmer for the chip.** An XGecu T48 or TL866II Plus, with the
  adapter the cartridge's manual describes. [The cartridge programming
  guide](/cartridge/index.html) takes you through it from a Mac, a Linux
  machine or a Windows PC. Or, with no programmer, 32 KB of RAM in the
  slot, such as the COMBO cartridge's, and a drive: BASIC loads Forth74
  into it ([RAM in the slot](/cartridge/ram-in-the-slot.html)).
- **A drive, to keep your work.** Not needed to start, but Forth74's
  libraries and applications, and your own programs, live in files on a
  DockBus drive: the SD card of a [HEXTIr](/ti74ref/index.html), or the
  BackPack drive of a Soigeneris HEXBUS adapter. Both answer as device
  100, so a file is named `100.NAME`.

No TI-74 to hand? [The emulator](/emulator/index.html) runs one in
this browser, with Forth74 plugged in and every library, application and
example on its drive 100: everything below works there as on a TI-74,
from `RUN "FORTH"` on. It starts on an emulated operating system, enough
for Forth74; with images of TI's own ROMs, which it keeps in your
browser, it is the whole TI-74, BASIC and all.

## Put Forth74 on a cartridge

1. **Download** `forth74.bin` from [the latest
   release](https://github.com/prstoetzer/Forth74/releases/latest), or
   build it from the repository with `python3 tools/build.py`. Its
   checksum, in its last two bytes, is `{{CRC}}`.
2. **Back up the cartridge.** Read the whole flash chip and keep the
   file: it holds every bank.
3. **Make the new chip image** with `tools/flashcart.py`, which checks
   the backup, puts Forth74 into a blank bank (bank 10 on a V3 or COMBO
   cartridge), and tells you how to set the switches:

```text
python3 tools/flashcart.py chip-backup.bin --bank 10 -o chip-new.bin
```

4. **Program and verify** `chip-new.bin`, set the cartridge's switches
   for the bank and for running, and plug it into the TI-74 with the
   power off.

The guide has a chapter for each kind of computer, and one for when
something goes wrong: [Cartridge Programming](/cartridge/index.html).

## Your first session

Switch the TI-74 on and type `RUN "FORTH"` at the BASIC prompt. The
display shows the banner:

```lcd
Forth74 {{CART}} cold 6110 free
```

`cold` says that Forth has made a fresh dictionary for your words, with
6110 bytes free; next time it will usually say `warm`, with your words
still there. There is no prompt: start typing. A line is a series of
words and numbers separated by spaces, taken from the left. A number
goes onto the *stack*; a word runs, and takes what it needs from the
stack. `.` takes the top number and shows it:

```session fresh
2 3 + .                  → 5
10 3 - 4 * .             → 28
1 2 3 .S                 → <3> 1 2 3
+ * .                    → 5
```

New words are defined with `:` and `;`. The definition is compiled at
once, and the word can be used straight away, by itself or in the next
definition:

```session
: SQUARE ( n -- n*n ) DUP * ;
9 SQUARE .               → 81
: CUBE ( n -- n^3 ) DUP SQUARE * ;
4 CUBE .                 → 64
```

The text in brackets is a comment, by custom the word's *stack effect*:
what it takes and what it leaves. Names can be typed in small letters
or capitals alike; the TI-74 types small letters unless SHIFT is held
or UCL is on. ENTER hands the line to Forth, the arrow keys, INS, DEL
and CLR edit it as in BASIC, and **BREAK** stops a program that is
running. A mistake shows a message and empties the stacks, and Forth
waits for the next line:

```session
FROB                     → FROB ?
DROP                     → Stack empty
```

Decimal floating point has a stack of its own. A number with an `E` in
it is a float, and the words that work on floats start with `F`:

```session
1E0 3E0 F/ F.            → 0.3333333333
2E0 FSQRT FDUP F* F.     → 2.
PI 180E0 F/ 30E0 F* FSIN F. → 0.5
```

## Files, and keeping your work

Copy the files of `lib/` and `apps/` from the repository to the drive's
card, as they are; on the TI-74 each one is then `100.` and its name.
`INCLUDE` loads one, and `SAVE` keeps the whole dictionary in a file, to
bring back with `OLD`:

```forth
INCLUDE 100.SATTRACK          \ the satellite tracker
SITE 38.88 -77.10 60          \ where you are: latitude, longitude, metres
UTC 2026-12-13 15:30          \ the time
LOAD AO-7  PASSES             \ a satellite, and its coming passes
SAVE 100.MYWORDS              \ the dictionary, kept in a file
OLD 100.MYWORDS               \ and back again, another day
```

The satellites' orbital elements are in a file on the drive, `100.SATS`:
`tools/omm2sat.py` makes it on a computer from CelesTrak's GP data or
AMSAT's daily bulletin, which `omm2sat.py --amsat` fetches from
[orbdata.amsat.org](https://orbdata.amsat.org), and `SATKEY` keeps
elements typed in on the TI-74 itself from a printout or a screen.

Source files are plain text: write them with any editor on a computer,
or on the TI-74 with the `EDITOR` library, and load them with `INCLUDE`.
`BYE` goes back to BASIC. Your words stay in the TI-74's memory, through
`BYE` and switching off, until BASIC is used: Forth's dictionary and
BASIC's program share the same 8 KB, so save a BASIC program before
entering Forth, which writes over it, and `SAVE` your words before
leaving for long.

## Where to go next

- **[The tutorial](/tutorial/index.html)** teaches Forth on the TI-74 from
  the beginning, twenty short lessons with exercises and answers.
- **[The pages on Forth](/forth/index.html)** say what Forth is and how it
  works, with a tour of the language.
- **[The reference manual](/manual/index.html)** covers everything the
  cartridge does, with [a glossary](/manual/glossary.html) of all 372
  words.
- **[The libraries and applications guide](/libraries/index.html)** has
  the programs that come with Forth74, from the satellite tracker to the
  games.
