# The Soigeneris HEXBUS adapter {#ref-soigeneris}

Soigeneris's HEXBUS adapter (2024), also called the StarDust adapter,
joins the DockBus or Hexbus to a USB port, an RS-232 port and a BackPack
drive, an SD card drive on a board of its own: the BackPack Drive+
(BPD+), or the Universal BackPack Drive (UBPD), which has the same
hardware and firmware for many machines, the Hexbus among them. It plugs
straight into the TI-74's DockBus, and into a CC-40 through an 8-pin
ribbon cable; it was not tested with the TI-99/4A or the TI-95. This
chapter follows the adapter's *User Manual*, version 1.2 (Soigeneris,
February 2025), and for the drive the *Backpack+ TPDD Drive Manual*,
version 1.7 (January 2025), which covers the UBPD as well. What it gives
as measured was measured on a UBPD. The adapter passes the drive's
Hexbus traffic to it over the DB-25's serial line, each command led by
two capital X's, and the drive itself answers the TI-74's file
operations; with the drive plugged in, the DB-25 is taken.

| Device | Default | What it is |
|-----------|--------:|------------------------------------------------------|
| 26 | USB | a serial port over USB; `OLD "26.n"` loads a program of n bytes that a terminal program sends (38 400 baud, 8N1), and `SAVE "26.name"` sends one to be captured |
| 27 | DB-25 | an RS-232 port |
| 100 | drive | the BackPack drive; set to 1, it imitates a Wafertape drive, keeping the record length with each file |
| 200 | command | the adapter's own command port |

The numbers can be moved, but may not overlap or be 200; up to eleven
devices can share a Hexbus.

## The command port {#ref-sg-cmd}

From BASIC, the command port takes a line at a time:

```text
OPEN #1,"200"
PRINT #1,"usb 30"
CLOSE #1
```

| Command | Does |
|-----------|------------------------------------------------------|
| `usb n` | moves the USB port to device n |
| `ser n` | moves the DB-25 port to device n |
| `drv n` | moves the drive to device n (the console spells it `drive`) |

`CALL IO(200,5)` resets everything to the factory settings. The command
port cannot be used while the adapter is daisy-chained. The adapter also
has a console on its USB port (38 400 baud, 8N1, ENTER sending CR only),
reached by pressing ENTER four times and left after ten seconds without
input or with `bye`. Its commands are `set usb`, `set serial` and `set
drive` (1--199 and 201--255), `set console` (USB or the DB-25), `set
sleep` (2 minutes as shipped, 0 to 60, 0 for never), `set update`,
`serial` and `usb` with the ports' settings, `info` (firmware, hardware,
the board's voltage and the device numbers), `factory`, `reboot` and
`patch`, which joins the USB port to the DB-25 until `***` is typed: with
the drive plugged in, that reaches the drive's own console, whose `set
mode hex` the drive must be given before its first use, and whose
`info`, `date`, `time` and `set date` serve as well.

## The serial ports {#ref-sg-serial}

Both ports take TI's options (chapter \ref{ref-tiperiph}): B= from 50 to
38 400 baud; D= 5 to 8; P= O, E, S, M or N; S= 1 or 2; C=, E=, N=, O=,
R= and T= as TI defined them, C= and O= accepted but not acted on. RTS,
CTS, DTR and DSR are wired to the DB-25 (pins 4, 5, 20 and 6; transmit
on 2, receive on 3, ground on 7) but give no flow control except with
the BackPack. The manual gives no defaults for the settings.

## The BackPack drive {#ref-sg-drive}

The Universal BackPack Drive is the drive Forth74 was tested with on a
TI-74, running the firmware *Universal Backpack V1.37* (built in June
2026, hardware version 2). Soigeneris's files for the drive hold an
earlier firmware, V1.20 RC (July 2024, the file `UBPD4000.BIN`), which
is the one read for this chapter. The firmware serves the Tandy and NEC
laptops as a TPDD2 drive, the Epson, Sharp and Cambridge Z88 machines,
and the Hexbus, which its console's `set mode hex` chooses. The BPD+ was
not tried: whether its Hexbus firmware reads and writes as the UBPD's
does is not known (chapter \ref{ref-unknown}).

| Item | Detail |
|---------------|------------------------------------------------------------|
| BASIC | `OPEN`, `CLOSE` (with `DELETE`), `DELETE`, `INPUT`, `LINPUT`, `PRINT`, `EOF`, `RESTORE`, `SAVE`, `OLD`, `LOAD`, `RUN`, `LIST`, `VERIFY`, `CALL IO`, and the bus reset at power on and off |
| Not taken | `FORMAT`, and the catalogue as a BASIC operation |
| Open files | one at a time; file numbers 1--255 |
| Names | the UBPD's firmware takes for `OPEN` only a name it finds 8.3-shaped (at most twelve characters; after the last dot at most three, before it at most eight), else status 1, and opens it in the drive's current directory, so that `../LOGDEMO` is refused (read in V1.20 RC, met on a TI-74 with V1.37); directories of up to 8 characters. The firmware puts the name into lower case before its file system sees it, and the file system finds a name whatever its case, so `100.NOTES` and `100.notes` are one file |
| Records | the drive trusts the record length a program asks for and does not check it |
| Reads | the raw file, in blocks of that record length (128 when the `OPEN` gives none), the ends of lines wherever they fall: measured on a UBPD in 2026, `LINPUT #` gave 96, 128 and 32 characters for `VARIABLE 96`, none and `VARIABLE 32`; the last block comes whole, with FFh after the end of the file (seen as a line of full blocks after a file Forth74 read) |
| Text from a computer | goes onto the card as it is; a program finds the lines in the blocks itself (Forth74's `READ-LINE` does), or each line is padded with spaces to the record length. Records written after a computer's lines have no ends of lines, so they run on from those lines when read; a file that is to take records is best made of records from the start (`tools/bpfile.py pack`, or a copy written by the TI-74) |
| Writes | each record padded with spaces to the record length, with no end of line, and an empty record not at all: measured on a UBPD in 2026, records of 0, 127 and 128 characters with a record length of 128 made a file of 256 bytes, the 127 characters, one space and the 128 |

### The command channel

The drive's command channel is the drive opened with no name,
`OPEN #1,"100"`: commands are written with `PRINT #`, and answers read
with `INPUT #` or `LINPUT #`. The adapter's manual gives the commands
below. How the UBPD takes them was read in V1.20 RC and tried on a
TI-74 with V1.37: it puts the whole line in lower case, cuts it into
words at spaces and commas, and takes each command with the words that
follow it, so that commands can be joined with commas or spaces; the
first that fails stops the rest, and no error means success.

| Command | Does |
|--------------|------------------------------------------------------|
| `cd dir` | changes to the directory; the UBPD hands the word to its file system, which takes paths (`/`, `..`, `/ti74/cc40`) |
| `ls [dir]` | lists the current directory: each `LINPUT` then gives one entry, `name,size,type`, F for a file and D for a directory, until the end of file; with a directory, the UBPD changes to it first, and stays there |
| `md dir` | makes a directory; the name of up to 8 characters, not already there |
| `rd dir` | removes an empty directory |
| `rn old new` | renames or moves a file; the manual asks for 8.3 names in the current directory, and the UBPD's firmware hands both names to its file system, which takes paths |
| `tm` | the clock: each `LINPUT` until `CLOSE` gives `day,month,year,hours,mins,secs`, without spaces or leading zeros on a UBPD |
| `tmset d,m,yyyy,h,m,s` | sets the clock; the manual sends the numbers in a second `PRINT #`, but the UBPD takes them only on the same line as the command, and answers `tmset` alone with status 16 |

The UBPD's statuses: 23 for a command that fails or lacks its operand
(a directory that is not there, a name in use), 11 for `rd` of a
directory with files in it, 1 for `ls` of what will not open as a
directory, 16 for `tmset` without its six numbers, and 13 for a word
that is no command. Because the line is put in lower case, the names
given to `md` and `rn` reach the card in lower case.

```text
OPEN #1,"100"
PRINT #1,"cd ti74,md cc40,cd cc40"
CLOSE #1
```

## Power and lights {#ref-sg-power}

| Item | Detail |
|--------------|------------------------------------------------------|
| Power | from USB, or from the DockBus (TI-74 only), by a slide switch; the CC-40 gives none, so it needs USB; the adapter must always be powered, USB is advised, and powered from the TI-74 it is best taken off while the TI-74 is off; the drive has an AA cell of its own |
| Current | about 30 mA working, under 1 mA asleep; powered from the DockBus it drains the TI-74's batteries even with the TI-74 off |
| Voltage | 4.5--5.1 V on the board |
| Connectors | a 10-pin DockBus header, two 8-pin Hexbus connectors, the DB-25, a USB micro-B |
| Lights | green blinking, serial activity; red blinking, Hexbus activity; red steady, a Hexbus fault; yellow blinking, USB activity; green and red alternating, going to sleep and power-on |
| Firmware | the adapter's: `HEXBUSFW.BIN` in the root of the drive's card, then the adapter's `set update on` and `reboot`; the drive's: the file in the root, then the drive's `boot U` with its name, `Y`, and `reboot` (the UBPD's file is `UBPD4000.BIN`) |
| Clock | kept by a CR1025 cell: a DS1338 in the Backpack+ manual, and in the UBPD's firmware a chip at I2C address 6Fh, which it sets as an MCP7940N is set; the year's last two digits only (the firmware puts it in 2000--2099); the console sets it with `date` (in the order its `set date` chooses: `dmy`, the factory's, `mdy` or `ymd`), `time` and `day`; a new cell means setting it again. On the drive tested (V1.37) the clock held the time it was set to and did not move on, set by `tmset` or from the console alike; V1.20 RC writes eight of the chip's registers when it sets the clock but fills only seven, so that the control register gets a stray byte, one bit of which takes the chip off its crystal, a likely cause that V1.37's code was not read for |

The BackPack may need waking from its sleep (the adapter tries, and the
operation can be tried again), and with a low AA cell it cannot reach
its card, so that every file operation fails; the drive's `info` shows
the cell's voltage, `LOW` below 1.4 V. Only one Hexbus master is supported, and the
pause key of its console (Ctrl-Q) must be ended or the adapter will not
go back to the bus.
