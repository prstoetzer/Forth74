# Files and DockBus devices

## The DockBus

The TI-74's peripheral port, the DockBus, carries TI's *Intelligent
Peripheral Bus*, the bus TI also used as the Hexbus. Each device on it has
a number, and a program reaches a device by naming its number. TI gave each
kind of device a range of numbers, and newer devices mostly keep to them:

| Numbers | Devices |
|----------|----------------------------------------------------|
| 1--8 | tape (1 is the CI-7 cassette interface) |
| 10--19 | printers (12 is the PC-324) |
| 20--27 | RS-232 serial ports (20 on the HEXTIr and the HX-3000, 26 USB and 27 DB-25 on the StarDust adapter) |
| 50--53 | parallel ports |
| 70--73 | modems (70 is the HX-3100) |
| 100--117 | drives (100 is the BackPack and the HEXTIr's SD card) |
| 230 | the HEXTIr's real-time clock |

Forth74 does not need to know what kind of device it is talking to: the
same words open, read, write and close a file on a drive, a printer or a
serial port, and `DOCKBUS` sends any other command a device understands.

## File specs

A *spec* names a device and what the device should open. The digits before
the period are the device number, and the text after it goes to the device
just as it is written, so whatever names and options the device accepts can
be given:

| Spec | Opens |
|------------------------|----------------------------------------|
| `100.HELLO` | the file HELLO on drive 100 |
| `12` | the printer, which needs no name |
| `20.B=9600,D=8,P=N,S=1` | serial port 20 at 9600 baud, 8 bits, no parity, 1 stop bit |

A spec can be up to 125 characters long. One that does not start with a
device number gives `I/O error 1`; a device that does not answer gives
`I/O error 255`.

## Loading source files

The easiest way to write a long program is on a computer: write it with
any text editor, copy the file to the drive's SD card, and load it with
`INCLUDE`. Each line of the file is interpreted as if it had been typed,
so definitions are compiled and other commands run.

```session
INCLUDE 100.HELLO        → Hello from Forth74!
                         → 1 1
                         → 2 4
                         → 3 9
                         → 4 16
                         → 5 25
                         → 10 9 8 7 6 5 4 3 2 1 Liftoff!
```

- Lines can be up to 128 characters long.
- A `(` comment may run over several lines of a file.
- An error stops the loading, and is shown with the line number in the
  file: `L12: FROB ?`.
- `REQUIRE 100.NAME` loads a file unless it has been loaded already, which
  lets several programs share a file of common words. A file whose
  `INCLUDE` stopped with an error does not count as loaded.
- One `INCLUDE`d file cannot `INCLUDE` another (that gives `Unsupported`),
  but a file being loaded can open other files (section
  \ref{one-file-at-a-time}).
- `INCLUDED` and `REQUIRED` take the spec as a string.

The HEXTIr has one quirk worth knowing: in a text file it treats a line
break inside double quotes as part of the record. Keep the `"` characters
on each line in pairs, and a string literal will never swallow the next
line.

## Saving the dictionary

`SAVE 100.NAME` writes the whole dictionary, with `BASE`, `DWELL` and
`PRECISION`, to a file, and `OLD 100.NAME` brings it back, replacing the
dictionary in memory. The image is written as lines of hexadecimal text,
so any device that stores text records can hold it. `OLD` checks the image
and refuses one that is damaged, or one saved by a different version of the
cartridge, which could not work with this ROM; load such programs from
their source files instead. If damage is found part-way through loading, the
dictionary is reset.

## Data files

A program opens a file with `OPEN-FILE`, reads and writes it one record at
a time, and closes it with `CLOSE-FILE`. Records are lines of text of up to
128 characters.

| Access method | Opens the file |
|---------------|----------------|
| `R/O` | for input: read from the start |
| `W/O` | for output: a new file replaces any of the same name |
| `R/W` | for update: the same open file is both read and written |
| `3` | for append: written after the records already there |

`OPEN-FILE ( c-addr u fam -- fileid ior )` leaves the file's id, which is
always 1, and an ior of 0 if the file opened. `CREATE-FILE` opens a file for
output. `WRITE-LINE ( c-addr u fileid -- ior )` writes a string as one
record, and `READ-LINE ( c-addr u1 fileid -- u2 flag ior )` reads one into
a buffer, giving its length and a flag that is false at the end of the
file. Every file word leaves an ior, and `THROW` turns a non-zero ior into
an error.

```session
: WRITE-NOTES ( -- )  S" 100.NOTES" W/O OPEN-FILE THROW >R
  S" first line" R@ WRITE-LINE THROW
  S" second line" R@ WRITE-LINE THROW  R> CLOSE-FILE THROW ;
CREATE LINE 80 ALLOT
: SHOW ( c-addr u -- )  R/O OPEN-FILE THROW >R
  BEGIN LINE 80 R@ READ-LINE THROW WHILE LINE SWAP TYPE CR REPEAT
  DROP R> CLOSE-FILE THROW ;
WRITE-NOTES
S" 100.NOTES" SHOW       → first line
                         → second line
: ADD-NOTE ( c-addr u -- )  S" 100.NOTES" 3 OPEN-FILE THROW >R
  R@ WRITE-LINE THROW  R> CLOSE-FILE THROW ;
S" third line" ADD-NOTE
S" 100.NOTES" SHOW       → first line
                         → second line
                         → third line
```

A record longer than the buffer given to `READ-LINE` comes in pieces: when
the length returned equals the buffer's size, the record goes on, and the
next `READ-LINE` gives the rest. So a record exactly as long as the buffer
is followed by an empty line, as Forth-2012 has it; to take records whole,
give `READ-LINE` a buffer of 129 characters, one more than the longest
record.

Most drives send a file a line at a time. The BackPack drive (measured on
the Universal BackPack Drive) sends it as
it lies on the card, in blocks of 128 characters with the ends of the
lines wherever they fall, and the last block whole, with the character
FFh after the end of the file. So `READ-LINE` puts the lines back
together: in a file opened by name, a line ends at CR, LF or CR LF,
whichever the file has, and runs on from one block into the next, and
FFh ends the file. Files made on a computer go onto the card as they
are.

The BackPack keeps a record that is written as a block of 128
characters, padded with spaces, with no end of line, and keeps no empty
record at all. So when a file opened by name gives a record of 128
characters as a line, `READ-LINE` leaves out the spaces at its end, and
`WRITE-LINE` writes an empty line to a file as a single space, which the
BackPack pads to a blank record that comes back empty; a HEXTIr keeps
the space, and gives it back. A file written on the BackPack reads back
as it was written, except for spaces at the ends of its lines. On a
computer such a file is one long line; `tools/bpfile.py unpack` splits
it into its lines again (or `fold -w 128 FILE | sed 's/ *$//'`), and
`tools/bpfile.py pack` makes such a file of a text file. `pack` takes LF,
CR LF or CR for the end of a line, and nothing else; `unpack` refuses a
file that is not a whole number of records, a copy cut short, unless
`--partial` asks for the last part as a line; and neither writes to the
file it reads, by its own name, another or a link. A device opened with
no name, or with options such as `20.B=9600`, gives a record at a time,
as before.

The two ways of keeping text meet in three places, where `READ-LINE`
cannot tell which a file is:

- On any drive, a line of exactly 128 characters loses the spaces at
  its end, as a padded record does.
- On a BackPack, a file from a computer whose first line has exactly 128
  characters reads as that line and then an empty one: the end of the
  line falls at the start of the second block, and until `READ-LINE` has
  met an end of line it takes a full block for a padded record. `DOS`'s
  `COPY` reads it the same way, so pack such a file on the computer.
- On a BackPack, records the TI-74 adds to a file from a computer, as
  `LOGBOOK` adds contacts to a log, have no ends of lines, and after the
  computer's lines they run together. Make the file the drive's own
  first: copy it on the TI-74 with `DOS`'s `COPY`, which writes it as
  records, or with `tools/bpfile.py pack` on the computer; or start it
  on the TI-74.

`WRITE-LINE` writes at most 128 characters. A longer string gives -520
(`I/O error 8`, record too long), and nothing is written. The record being
written and the record `READ-LINE` is taking apart share one buffer, so
while part of a record is still waiting to be read, `WRITE-LINE` gives -37
and writes nothing: read the rest first. Reading with a buffer of 129 takes
every record whole, so a program that reads and writes a file or a port in
turn that way never meets this.

`FILE-STATUS` tells whether a file can be opened, `BIN` is accepted and
ignored, and `FLUSH-FILE` does nothing, since every record goes to the
device as it is written.

```session
S" 100.NOTES" FILE-STATUS NIP .     → 0
S" 100.NOSUCH" FILE-STATUS NIP .    → -515
INCLUDE 100.NOSUCH                  → File not found
```

## Files and BASIC

Forth74's files are the TI-74's ordinary DISPLAY, VARIABLE, SEQUENTIAL
files, so BASIC can read what Forth writes and the other way round: a file
written with `WRITE-LINE` is read in BASIC with `INPUT #` or `LINPUT #`
after `OPEN #1,"100.NOTES",INPUT`, and lines a BASIC program writes with
`PRINT #` come back one at a time through `READ-LINE`.
On the BackPack, BASIC meets the same blocks of 128 characters: `LINPUT #`
takes a block, not a line, so a file that a BASIC program reads from the
card has each line padded with spaces to the record length its `OPEN`
gives, as the BackPack pads what `PRINT #` writes.

## Printers

A printer is opened for output with its number as the spec, and each
`WRITE-LINE` prints a line.

```session
S" 12" W/O OPEN-FILE THROW VALUE PRN
S" Forth74 report" PRN WRITE-LINE THROW
S" --------------" PRN WRITE-LINE THROW
PRN CLOSE-FILE THROW
```

`examples/PRINTER` builds reports a line at a time in a buffer and prints
them, and `examples/COPY` copies any file to a printer.

## Serial ports

A serial port is opened `R/W`, so that one open file can both send and
receive, with its settings after the period. On the HEXTIr and similar
ports the options are letters and values separated by commas: `B=9600` the
speed, `D=8` the data bits, `P=N` no parity, `S=1` one stop bit, `T=C` to
pass characters as they come rather than whole lines, and `R=N` to send no
line ending after each record. Check the device's manual for the options it
takes.

`WRITE-LINE` sends a string, and the port adds the line ending its options
ask for. `READ-LINE` gives what has arrived. A port in character mode that
has nothing to send answers with an empty record, so `READ-LINE` returns a
length of 0 with a true flag, rather than end of file: a program polls the
port by reading it again and again.

```session
S" 20.B=9600,D=8,P=N,S=1,T=C" R/W OPEN-FILE THROW VALUE PORT
S" Hello" PORT WRITE-LINE .        → 0
PAD 80 PORT READ-LINE . . .        → 0 -1 0
```

The last line found nothing waiting: ior 0, flag true, length 0. A loop
that shows whatever comes in until a key is pressed:

```forth
CREATE RXBUF 129 ALLOT
: RX ( -- )  BEGIN RXBUF 129 PORT READ-LINE THROW DROP ?DUP
   IF RXBUF SWAP TYPE THEN KEY? UNTIL ;
```

`examples/TERM` is a small terminal built this way: each key goes out as it
is pressed, and what the port receives is shown.

## Other commands: DOCKBUS

`DOCKBUS ( c-addr u cmd fileid -- ior )` sends command cmd to the device
of the open file, with the u bytes at c-addr as its data, and leaves the
device's status as an ior. The data can be up to 128 bytes; more give -520
and nothing is sent. Whatever was left of a record being read is dropped,
and if the device answers with data, the answer waits for the next
`READ-LINE`. The commands of TI's specification:

| Command | Does | Command | Does |
|--------:|-------------------------|--------:|-------------------------|
| 2 | delete the open file | 12 | verify |
| 5 | restore: back to the first record | 13 | format the medium |
| 6 | delete the file named in the data | 14 | read the catalog |
| 7 | return status | 15 | set options (data like the spec's options) |
| 8, 9, 10 | service request enable, disable, poll | 16 | transmit a break |

Commands 80 to 239 are each device's own. A device answers a command it
does not have with `I/O error 13`. Return status answers with a status
byte (three bytes from a port); its bits are listed in appendix
\ref{dockbus-reference}. Set options changes a port's settings while it is
open:

```session
PAD 0 7 PORT DOCKBUS .           → 0
PAD 80 PORT READ-LINE THROW DROP .   → 3
S" B=19200" 15 PORT DOCKBUS .    → 0
PORT CLOSE-FILE .                → 0
```

Forth74 has no `DELETE-FILE`, but a drive's own delete command does the
job: open the file and send command 2, which deletes the open file.

```session
: DELETE ( c-addr u -- )  R/O OPEN-FILE THROW >R
  PAD 0 2 R@ DOCKBUS  R> CLOSE-FILE DROP  THROW ;
S" 100.NOTES" DELETE
S" 100.NOTES" FILE-STATUS NIP .  → -515
```

## Directories, the catalogue and the clock

A HEXTIr's SD card, and the BackPack drive of the Soigeneris HEXBUS
adapter, have directories. A path in a spec reaches into one
(`100.GAMES/LUNAR`), and each drive takes commands, such as `cd GAMES`,
written to its *command channel*: the drive opened with no name, as the
spec `100`. A HEXTIr also gives its catalogue as a file, opened for
input as `100.$` (or `100.$GAMES/` for a directory, `100.$*.F` for the
names that fit a pattern), a record for each entry, and its clock is
device 230, which reads as `YYYY,MM,DD,HH,MM,SS` and is set by writing a
line in that form. The `DOS` application uses all of this: `DIR`, `CD`,
`COPY` and the rest at the prompt, and `FILER` to go through a drive with
the arrows; the `RTC` library reads and sets either clock. Both are
described in the libraries guide, and the devices in the TI-74
reference.

## One file at a time

The TI-74's operating system keeps one set of flags for an open file, so
Forth74 keeps one file open at a time. Opening a second file while one is
open gives `File already open`; close the first one before opening the
next.

`INCLUDE` works around this so that a program being loaded can use files
of its own: when it opens a file, the source file is closed, and when
loading goes on the source file is opened again and read forward to the
right line. `examples/LOG` does exactly this. Reopening only suits files on
a drive, with specs of up to 19 characters. A file opened while loading
must be closed again before the end of the line, since the next line
needs the source file open: a word that opens and closes a file does so,
and `apps/SATTIME`, which defines no words, opens, reads and closes each
clock on a single line.

## Status codes

Every file word leaves an ior. 0 means success; otherwise the ior is
-(512 + s), where s is the device's status, and `THROW` shows it as `I/O
error s`. The status codes of TI's specification:

| Status | Meaning | Status | Meaning |
|-------:|---------|-------:|---------|
| 1 | bad option or spec | 7 | end of file |
| 2 | bad attribute | 8 | record too long |
| 3 | file not found | 13 | command not supported |
| 4 | file not open | 255 | device does not answer |
| 5 | file already open | | |
