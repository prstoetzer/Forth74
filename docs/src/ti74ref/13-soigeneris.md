# The Soigeneris HEXBUS adapter {#ref-soigeneris}

Soigeneris's HEXBUS adapter (2024), also called the StarDust adapter,
joins the DockBus or Hexbus to a USB port, an RS-232 port and the
BackPack Drive+ (BPD+), an SD card drive on a board of its own. It plugs
straight into the TI-74's DockBus, and into a CC-40 through an 8-pin
ribbon cable; it was not tested with the TI-99/4A or the TI-95. This
chapter follows its *User Manual*, version 1.1 (Soigeneris).

| Device | Default | What it is |
|-----------|--------:|------------------------------------------------------|
| 26 | USB | a serial port over USB |
| 27 | DB-25 | an RS-232 port |
| 100 | drive | the BackPack Drive+; set to 1, it imitates a Wafertape drive, keeping the record length with each file |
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
has a console on its USB port, which goes back to the bus after ten
seconds without input, and whose commands include `set usb`, `set serial` and
`set drive` (1--199 and 201--255), `serial` and `usb` with the port
settings, `info` (firmware, hardware, the board's voltage and the device
numbers), `factory`, `reboot`, the sleep time (2 minutes as shipped, 0
to 60, 0 for never), and `set mode hex`, which the BackPack must be set
to before its first use.

## The serial ports {#ref-sg-serial}

Both ports take TI's options (chapter \ref{ref-tiperiph}): B= from 50 to
38 400 baud; D= 5 to 8; P= O, E, S, M or N; S= 1 or 2; C=, E=, N=, O=,
R= and T= as TI defined them, C= and O= accepted but not acted on. RTS,
CTS, DTR and DSR are wired to the DB-25 (pins 4, 5, 20 and 6; transmit
on 2, receive on 3, ground on 7) but give no flow control except with
the BackPack. The manual gives no defaults for the settings.

## The BackPack Drive+ {#ref-sg-drive}

| Item | Detail |
|---------------|------------------------------------------------------------|
| BASIC | `OPEN`, `CLOSE` (with `DELETE`), `DELETE`, `INPUT`, `LINPUT`, `PRINT`, `EOF`, `RESTORE`, `SAVE`, `OLD`, `LOAD`, `RUN`, `LIST`, `VERIFY`, `CALL IO`, and the bus reset at power on and off |
| Not taken | `FORMAT`, and the catalogue as a BASIC operation |
| Open files | one at a time; file numbers 1--255 |
| Names | 8.3, as `rn` requires; directories of up to 8 characters |
| Records | the drive trusts the record length a program asks for and does not check it |
| Reads | the raw file, in blocks of that record length (128 when the `OPEN` gives none), the ends of lines wherever they fall: measured in 2026, `LINPUT #` gave 96, 128 and 32 characters for `VARIABLE 96`, none and `VARIABLE 32`; the last block comes whole, with FFh after the end of the file (seen as a line of full blocks after a file Forth74 read) |
| Text from a computer | goes onto the card as it is; a program finds the lines in the blocks itself (Forth74's `READ-LINE` does), or each line is padded with spaces to the record length |
| Writes | each record padded with spaces to the record length, with no end of line, and an empty record not at all: measured in 2026, records of 0, 127 and 128 characters with a record length of 128 made a file of 256 bytes, the 127 characters, one space and the 128 |

### The command channel

The drive's command channel is the drive opened with no name,
`OPEN #1,"100"`: commands are written with `PRINT #`, and answers read
with `INPUT #` or `LINPUT #`. Commands other than `tm` and `tmset` may be
joined with commas; one that fails stops the rest, and no error means
success.

| Command | Does |
|--------------|------------------------------------------------------|
| `cd dir` | changes to the directory, if it exists |
| `ls dir` | lists the directory: each `LINPUT` then gives one entry, `name, size, type`, F for a file and D for a directory, until the end of file |
| `md dir` | makes a directory; the name of up to 8 characters, not already there |
| `rd dir` | removes an empty directory; a directory with files gives an error |
| `rn old new` | renames a file, both names 8.3, the new one not already there |
| `tm` | the clock: each `LINPUT` until `CLOSE` gives `day, month, year, hours, mins, secs` |
| `tmset` | sets the clock: the next `PRINT #` gives day, month, four-digit year, hours, minutes and seconds, then `CLOSE` |

```text
OPEN #1,"100"
PRINT #1,"cd ti74,md cc40,cd cc40"
CLOSE #1
```

## Power and lights {#ref-sg-power}

| Item | Detail |
|--------------|------------------------------------------------------|
| Power | from USB, or from the DockBus (TI-74 only), by a slide switch; the CC-40 gives none, so it needs USB |
| Current | about 30 mA working, under 1 mA asleep; powered from the DockBus it drains the TI-74's batteries even with the TI-74 off |
| Voltage | 4.5--5.1 V on the board |
| Connectors | a 10-pin DockBus header, two 8-pin Hexbus connectors, the DB-25, a USB micro-B |
| Lights | green blinking, serial activity; red blinking, Hexbus activity; red steady, a Hexbus fault; yellow blinking, USB activity; green and red alternating, going to sleep and power-on |
| Firmware | `HEXBUSFW.BIN` in the BackPack's root, then `set update on` and `reboot` |

The BackPack may need waking from its sleep, and with a low battery it
cannot reach its card. Only one Hexbus master is supported, and the
pause key of its console (Ctrl-Q) must be ended or the adapter will not
go back to the bus.
