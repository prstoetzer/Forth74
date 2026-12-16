# The HEXTIr {#ref-hextir}

The HEXTIr, by Jim Brain of RETRO Innovations, is an ATmega328
microcontroller on the Hexbus or DockBus, on a board of its own or an
Arduino Uno or Nano, whose firmware plays four of TI's peripherals at
once: a drive on an SD card, an RS-232 port, a printer port and a
real-time clock. Its firmware is GPL 2 and its boards CC BY-SA 4.0. This
chapter describes version 0.9.3.4 from its source (HEXTIr).

| Device | Default | Range | What it is |
|-----------|--------:|----------|------------------------------------------------------|
| drive | 100 | 100--117 | files on a FAT SD card |
| serial port | 20 | 20--23 | RS-232 on the microcontroller's serial port |
| printer | 12 | 10--19 | the PC-324's number; output on a software serial port at 115 200 baud, 8N1 |
| clock | 230 | 230--239 | a DS1307 or DS3231 real-time clock on I²C (as built), a PCF8583, or a clock kept in software |

An Arduino build has room for the drive only, unless the others are
turned on in `config.h`; the native build has all four. The README's
"printer at device 10" predates the source, whose default is 12.

## The command channel {#ref-hx-cmd}

Each device has a command channel on logical unit 255, and the drive one
more way in: an open with no name, on any unit, as BASIC's
`OPEN #1,"100"`. A record written to the channel is one or more commands,
separated by commas, carried out in order until one fails; an open on
unit 255 with a name carries out the name as commands. A read from the
channel answers with the version text, `0.9.3.4PR [HEXTIr]` for this
firmware, whatever was written (HEXTIr).

Every device takes these:

| Command | Does | Fails with |
|------------------|----------------------------------------------|--------------|
| `dev=n` or `de=n` | answers as device n from now on, within its range | 34 |
| `st` or `store` | keeps the device numbers and settings in the EEPROM, for the next power-on | |

An unknown command answers status 1. Commands are read in capitals or
small letters alike: the firmware puts each letter of a command word
into small letters before it looks the word up (HEXTIr).

## The drive {#ref-hx-drive}

| Item | Detail |
|---------------|------------------------------------------------------------|
| Files | FAT on the SD card, with long names of up to 16 characters; directories as the card has them. A name is looked up whatever its case, a short name in capitals and a long one letter by letter in capitals too, as FAT does (HEXTIr) |
| Open files | 8 at once, told apart by the logical unit; a 9th gives status 33 |
| Unit 0 | BASIC's `SAVE` and `OLD`: the program image as one binary record |
| Unit 254 | raw: the file's bytes, whatever they are |
| Unit 255 | the command channel |
| Text files | a record is a line; written with CR LF, read up to CR, LF or CR LF; an empty line reads as an empty record (the firmware sets the end-of-file status for it, then sends status 0 in its place) |
| Modes | input; output (made, or emptied); update (made if missing); append (made if missing, then the end) |
| Relative files | fixed records of the open's record length, reached by the record number in each read and write |
| Delete | command 6 with a name (a file, or an empty directory), or command 2 on an open file |
| Restore | back to the start of the file |

A record longer than the read's buffer comes in two parts, and the
character after the first part is lost, since the drive takes it for the
end of the line (HEXTIr): read text files with a buffer longer than their
longest line, as BASIC does with `LINPUT`.

### Directories

| Command | Does | Fails with |
|------------------|----------------------------------------------|--------------|
| `cd path`, `chdir path` | changes the current directory: a name, a path (`a/b`), `..`, or one from the root (`/a`) | 6 |
| `md path`, `mkdir path` | makes a directory | 6 |
| `del path`, `delete path`, `rmdir path` | deletes a file or an empty directory | 6 |
| `rn old=new`, `rename`, `mv`, `move` | renames a file or directory, which may move it to another directory | 6; 1 with no `=` |
| `cp`, `copy`, `pwd` | not carried out | 1 |

File names in a spec may hold a path too: `100.GAMES/LUNAR`. A command
that names a file is relative to the current directory unless it starts
with `/`. The current directory lasts until the HEXTIr loses its power.

```text
OPEN #1,"100"
PRINT #1,"md /test,cd /test,md a,rn a=b"
CLOSE #1
```

### The catalogue

A file named `$` opens the catalogue. `100.$` lists the current
directory, `100.$GAMES/` another, `100.$*.TXT` the names that fit a
pattern with `*` and `?`, and `100.$GAMES/L*` both. Opened for input
(any other mode answers status 20), it reads as one record for each
entry, `.` and `..` left out:

```text
"  123",NOTES,F
"    0",GAMES,D
" 10.2",BIG.DAT,F
```

The size is five characters: the bytes, or kilobytes and a tenth when
they do not fit, or `?????`. A pattern is compared letter for letter,
capitals and all, with each entry's long name, or its short name, in
capitals, when it has no long one: so `100.$*.TXT` lists `NOTES.TXT` but
may miss a file that a computer named `notes.txt`, whose long name is in
small letters (HEXTIr). The last field is F for a file, D for a
directory and V for the volume's label. Opened by BASIC's `OLD "100.$"`,
on unit 0, the catalogue comes as a BASIC program instead, a comment line
for each entry, which `LIST` shows (HEXTIr).

### File system errors

The drive answers a failed file operation with: 3, not found (also a
missing path, a name that exists already, a directory where a file was
wanted); 14, the card is read-only; 31, a bad name; 6, anything else. A
failed command on the command channel answers 6 whatever the reason
(HEXTIr).

## The serial port {#ref-hx-serial}

The port at 20 takes TI's options in the spec and in command 15 (chapter
\ref{ref-tiperiph}): it starts at 300 baud, 7 data bits, odd parity, 1
stop bit, echo on, CR LF line ends and record transfer. It also takes
command 16, transmit a break. Settings changed with `store` on its
command channel last over power-off (HEXTIr).

## The printer port {#ref-hx-printer}

The printer port at 12 sends each record written to it out of a software
serial port at 115 200 baud, 8 bits, no parity, with the options of TI's
printers (chapter \ref{ref-tiperiph}): C or R for the line ends, S, L
(HEXTIr).

## The clock {#ref-hx-clock}

The clock is opened as a file named by its number alone, and answers so:

| Operation | Does | Fails with |
|------------|----------------------------------------------|--------------------------|
| open | for input, output or update | 2 for append; 5 if already open |
| read | `YYYY,MM,DD,HH,MM,SS`, 19 characters, 24-hour time | 2 if open for output only |
| write | sets the clock from `YY,MM,DD,HH,MM,SS`, or with a four-digit year from 2000; each field is checked | 34 for a bad field; 20 if open for input only |
| close | | 4 if not open |

The check of each field is a range: the year 0 to 99 (for 2000 to 2099)
or from 2000, the month 1 to 12, the day 1 to 31 whatever the month, the
hour to 23 and the minutes and seconds to 59; a write of fewer than six
fields fails with 34. So 29 February 2025 passes. The software clock,
which the HEXTIr falls back on when it finds no clock chip, keeps the
time as seconds worked out from the fields, with a `mktime` taken from
Linux, and so reads such a day back as 1 March; a DS1307 keeps the date
as it was written. Forth74's `RTC` therefore checks a date against the
calendar before it sets the clock (HEXTIr source, `clock.cpp`,
`rtc.cpp`, `softrtc.cpp`).

Only one open at a time; the clock never reports the end of a file. Its
command channel, on unit 255 only, takes `dev=n` and `store`. In BASIC:

```text
OPEN #1,"230",INPUT
LINPUT #1,T$
CLOSE #1
```

The HEXTIr's own examples, `CLOCK.PGM` and `SETCLOCK.PGM`, read and set
it, and `DIR.PGM` lists a directory (HEXTIr). Forth74's `RTC` library
and `examples/CLOCK` do the same in Forth, and its `DOS` application uses
the drive's commands and catalogue.
