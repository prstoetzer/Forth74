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

## Entering Forth

Turn the TI-74 on and, at the BASIC prompt, type

```text
RUN "FORTH"
```

and press ENTER, the same way Learn PASCAL is started with `RUN "PASCAL"`.
The display shows the banner:

```text
Forth74 2.1.0 cold 6110 free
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
case-sensitive, so `dup`, `Dup` and `DUP` are the same word.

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
it displays and every 256 times round a loop, and goes back to the command
line showing `BREAK`.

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

`BYE` closes any open file and goes back to the BASIC prompt. Turning the
TI-74 off with OFF, or letting it switch itself off, also leaves Forth.

Forth and BASIC share the TI-74's 8 KB of RAM. Forth keeps its dictionary
where BASIC keeps its program, from 2200h up, so:

- **Save any BASIC program before entering Forth.** Forth will write over
  it.
- **After leaving Forth, type `NEW ALL` before entering BASIC lines**, as
  TI's manual says to after Learn PASCAL.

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
COLD                     → Forth74 2.1.0 cold 6110 free
OLD 100.WORK
12 SQUARE .              → 144
```
