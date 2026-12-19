# Getting started

## Making the cartridge

The file to put in a ROM is `build/forth74.bin` in the Forth74 repository.
It is exactly 32 768 bytes and fills the TI-74's cartridge space from 4000h
to BFFFh, the same layout as TI's own 32 KB cartridges such as Learn
PASCAL. Burn it into a 32 KB EPROM or flash chip on a cartridge board made
for the TI-74, with the first byte of the file at 4000h. The last two bytes hold a checksum
computed the way TI's cartridges compute theirs; the TI-74 does not check
it, but a programmer can.

Turn the TI-74 off before plugging the cartridge in or taking it out.

## Putting it on a Soigeneris cartridge

Soigeneris makes memory cartridges for the TI-74 and TI-95 that keep
cartridge images in 32 KB banks of one flash chip, chosen with DIP
switches: 16 banks (512 KB) on the V3 FLASH cart and on the COMBO cart,
which has RAM as well, and 8 banks (256 KB) on the older V1/V2 FLASH carts.
A V3 or COMBO cart comes with TI's cartridges in banks 0 to 9 and banks 10
to 15 blank, so Forth74 can go into bank 10 without losing anything. The
cart's user's manual (version 1.7, on the Soigeneris web site) is the
authority on its switches and its programming adapter, and these steps
follow it.

1. Turn the TI-74 off and take the cart out. The cart is sensitive to
   static, so hold it by its edges.
2. Set every DIP switch OFF (up). That is the programming position: the P
   and W switches disconnect pins of the flash chip so that a programmer can
   reach it. On the COMBO, the slide switch under the battery board chooses
   between the flash and the RAM; set it to the flash.
3. Connect the cart to a flash programmer with the programming adapter the
   cart's manual describes, and select the chip that is fitted. The manual
   names the SST39SF020A, the 256 KB chip of V1/V2 carts; V3 and COMBO carts
   hold 512 KB, so read the marking on the chip.
4. Read the whole chip and keep the file: it is the backup of every bank.
5. Make the new chip image with `tools/flashcart.py` from the Forth74
   repository:

```text
python3 tools/flashcart.py chip-backup.bin --bank 10 -o chip-new.bin
```

6. Program `chip-new.bin` into the chip, and verify it.
7. Select bank 10 and running mode: set the bank switches 4, 3, 2 and 1 to
   OFF, ON, OFF, ON (up, down, up, down), the binary digits of 10 with 1 for
   OFF, and set the P switches ON (down).
8. With the TI-74 off, plug the cart in, switch on, and type `RUN "FORTH"`.

`flashcart.py` checks the backup before it changes anything. Every TI-74
cartridge image starts with the bytes A5h 5Ah, so each bank holding one
should start with them, 32 KB apart, and the bank chosen must be blank (all
FFh). It copies `build/forth74.bin` into the bank (bank 10 is at 50000h in
the chip), leaves every other bank as it was, and shows the switch settings
for the bank. Without `--bank` it lists what each bank holds and goes no
further. If the signatures sit 16 KB into each bank instead, the cart has
the halves of each bank the other way round, and `flashcart.py` swaps
Forth74's halves to match.

On a V1/V2 cart all eight banks hold TI's cartridges, so choose one you can
do without and add `--force`. Its bank switches are labelled 1, 2 and 4,
and the bank selected is the sum of those set OFF.

Forth74 runs on the TI-74 only: images for the TI-74 and the TI-95 are not
interchangeable. The other programs on the cart, such as Learn PASCAL, use
the TI-74's program memory, where Forth74 keeps its dictionary, so `SAVE`
your words before running another bank's program.

## Loading it into RAM

Without a programmer, Forth74 can go into 32 KB of battery-backed RAM in
the cartridge slot, such as the COMBO cart's, from a drive. BASIC runs a
small program, RAMLOAD, from the drive (`RUN "100.RAMLOAD"`), and it
loads the image from a second file, `100.FORTH74`; a release has both.
TI's own program for RAM cartridges, RWRAM, loads it too, from a third
file, `FORTH74R.bin`. With the RAM then protected from writing, the TI-74
takes it for a cartridge when switched on. The *Cartridge Programming
Guide*'s chapter "RAM in the slot" gives the steps. RAMLOAD, and RWRAM's
transfers, have run under TI's ROMs in the emulator, but not yet on a
TI-74.

## Where to buy a cartridge and a drive

Forth74 needs a cartridge for the TI-74's own port. These were the places
to buy one, and a drive, on 16 December 2026:

- **Soigeneris** (soigeneris.com, under "TI-74 TI-95 RAM/FLASH Cart")
  makes the FLASH and COMBO cartridges of section
  \ref{putting-it-on-a-soigeneris-cartridge} for the TI-74 and the TI-95,
  and a RAM cartridge, which can take Forth74 from a drive (section
  \ref{loading-it-into-ram}). Forth74 has run on a COMBO cartridge in a
  TI-74.
- **Arcade Shopper** (arcadeshopper.com) sells no cartridge for the TI-74.
  Its CC-40 multicart and CC-40 512K RAM cartridge are made for the
  Compact Computer 40's cartridge port, which is not the TI-74's, so
  neither can hold Forth74. It does sell a drive for the TI-74: the
  HEX-TI-r, a HEXTIr built and tested, with an SD card and a real-time
  clock (device 100, and the clock that `RTC` reads as device 230). The
  TI-74 needs one of the store's passive adapters to plug it in, the
  "dockbus to hexbus adapter" or DOC2HEX, as the HEX-TI-r has a HexBus
  connector and the TI-74 a DockBus.

Prices and stock change; the stores' own pages are the authority.

## Entering Forth

Turn the TI-74 on and, at the BASIC prompt, type

```text
RUN "FORTH"
```

and press ENTER, the same way Learn PASCAL is started with `RUN "PASCAL"`.
The display shows the banner:

```text
Forth74 2.3.5 cold 6110 free
```

`cold` means Forth has just made a new, empty dictionary for your words,
and 6110 is the number of bytes free for them. The next time you enter
Forth the banner normally says `warm`: the words you defined last time are
still there (section \ref{leaving-forth-and-sharing-memory-with-basic}).

There is no prompt. Forth waits for a line; start typing and the banner is
replaced by what you type.

## Typing commands

Commands are typed with the TI-74's own line editor, so the usual editing
keys work: the arrows move along the line, and INS, DEL and CLR do what
they do in BASIC. A line can be 80 characters long; the display scrolls
sideways as you type. ENTER hands the line to Forth.

A line is a sequence of words and numbers separated by spaces. Forth takes
them one at a time from the left: a word in the dictionary is run, a number
is put on the stack, and anything else is an error. Names are not
case-sensitive, so `dup`, `Dup` and `DUP` are the same word. The TI-74
types small letters unless SHIFT is held or UCL is on, so that is
convenient; numbers do not mind case either, but text keeps it, and
appendix \ref{letter-case} lists where capitals count.

```session
2 3 + .                  → 5
drop                     → Stack empty
FROB                     → FROB ?
```

The second line fails because `DROP` has nothing to drop; the third because
there is no word `FROB`. After an error Forth empties its stacks and waits
for the next line. Chapter \ref{the-interpreter-and-the-stacks} explains
the interpreter, and appendix \ref{error-messages} lists the messages.

**BREAK** stops a running program. Forth checks for it at every character
it displays and every 256 times round a loop, clears the display, and goes
back to the command line showing `BREAK`.

## The display

The TI-74 shows one line of 31 characters, and Forth uses it the way
BASIC's `PRINT` does:

- Output builds up along the line. When the line is full, or a program
  ends it with `CR`, it is held for a moment and then cleared, and the next
  output starts on a fresh line. The hold lasts about a second and any key
  cuts it short.
- When a command line finishes, its output stays on the display. The next
  key you press clears it and starts the next command line, so you simply
  keep typing.
- A line that shows nothing, such as most definitions, leaves the display
  empty at once.

The variable `DWELL` sets the hold, counted in keyboard polls: 400, the
default, is about a second; `0 DWELL !` does not wait at all, and
`-1 DWELL !` waits for a key at the end of every line, which is handy for
reading long output such as `WORDS`. `DWELL` is kept with the dictionary.

```session
: COUNTDOWN  5 0 DO 5 I - . CR LOOP ." Lift-off!" ;
COUNTDOWN                → 5
                         → 4
                         → 3
                         → 2
                         → 1
                         → Lift-off!
```

Each number is held for a second before the next appears. Numbers are never
split between two display lines: if one does not fit on the rest of the
line, it starts a new line.

## A first session

Forth arithmetic is written with the numbers first and the operation after
them. Each word takes its numbers from the stack and leaves its result
there, and `.` takes the top number and displays it.

```session
10 3 - .                 → 7
6 7 * .                  → 42
100 7 / .                → 14
100 7 MOD .              → 2
2 3 4 * + .              → 14
```

The last line works out 2 + 3 × 4: `3 4 *` leaves 12 above the 2, and `+`
adds them. There are no brackets and no precedence rules; the order of the
words is the order of the work.

New words are defined with `:` and `;`. The text in parentheses is a
comment saying what the word does to the stack.

```session
: SQUARE ( n -- n*n ) DUP * ;
12 SQUARE .              → 144
: CUBE ( n -- n^3 ) DUP SQUARE * ;
5 CUBE .                 → 125
: GREET ." Hello from Forth74" ;
GREET                    → Hello from Forth74
```

Numbers with an `E` are floating-point numbers. They have their own stack,
their own arithmetic words, which start with `F`, and `F.` to display them.

```session
2E0 FSQRT F.             → 1.414213562
PI 4E0 F/ FSIN F.        → 0.7071067812
1E0 3E0 F/ F.            → 0.3333333333
```

`WORDS` lists every word in the dictionary, your own first, and `.S` shows
what is on the stack without changing it.

```session
1 2 3 .S                 → <3> 1 2 3
+ .S                     → <2> 1 5
```

## Leaving Forth and sharing memory with BASIC

`BYE` closes any open file and goes back to the BASIC prompt. OFF at the
Forth prompt, or while a program waits for a key, switches the TI-74
off, and the TI-74 also switches itself off after about nine minutes
without a key. Switched on again, it comes back in Forth: the banner
says `warm` and your words are where you left them. (The TI-74 starts a
cartridge by itself at power-on when the cartridge asks it to, as Learn
PASCAL does, and Forth74 asks whenever it was Forth74 that switched the
TI-74 off.) After `BYE` the TI-74 comes back on in BASIC, as it does
after the RESET button, so switching on never disturbs a BASIC program.

Forth and BASIC share the TI-74's 8 KB of RAM. Forth keeps its dictionary
where BASIC keeps its program, from 2200h up, so:

- **Save any BASIC program before entering Forth.** Forth will write over
  it.
- Leaving Forth sets BASIC's memory up empty, as `NEW ALL` does, so BASIC
  starts again with no program. The dictionary itself stays where it is.

Each time Forth waits for a line, it seals the dictionary with a checksum.
When you enter Forth again, the banner says `warm` if the dictionary is
intact and your words are still there, and `cold` if anything has written
over it in the meantime, in which case Forth starts afresh rather than
crash. `COLD` empties the dictionary on purpose.

## Keeping your work

A dictionary in the TI-74's memory survives `BYE` and switching off, but
not BASIC. With a drive, there are two ways to keep work safe:

- **Source files.** Write the program on a computer, copy it to the drive's
  SD card, and load it with `INCLUDE 100.NAME`. This is the easiest way to
  write anything long (chapter \ref{files-and-dockbus-devices}).
- **Saved dictionaries.** `SAVE 100.WORK` writes the whole dictionary to a
  file, and `OLD 100.WORK` brings it back, even after a `COLD` or a session
  in BASIC.

```session
SAVE 100.WORK
COLD                     → Forth74 2.3.5 cold 6110 free
OLD 100.WORK
12 SQUARE .              → 144
```
