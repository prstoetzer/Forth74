# TI's peripherals {#ref-tiperiph}

TI sold few peripherals for the TI-74 itself, and more for the Hexbus of
the CC-40, which a passive adapter joins to the DockBus. What is known of
each, mostly from the programs that talk to them:

| Device | Number | What it is | Source |
|----------------|-------:|---------------------------------------------------|------------|
| CI-7 | 1 | the cassette interface: a cable with a little electronics between the DockBus and a cassette recorder, powered from the DockBus's pin 1 | ROM, TI, TDM |
| PC-324 | 12 | a 24-column thermal printer the TI-74 docks onto; with its mains adapter it powers the TI-74 too | TDM, collectors, HEXTIr |
| HX-1000 | 10 | the Hexbus printer/plotter | TI |
| HX-3000 | 20 | the Hexbus RS-232 interface | TI, asmtrm |
| HX-3100 | 70 | the Hexbus modem | TI, asmtrm |
| Wafertape | 1--8 | TI's Hexbus tape drives, which keep a file's record length with the file | Soigeneris |
| Quick Disk | | a 2.8-inch disk drive for the Hexbus, one of the few Hexbus peripherals made in quantity | Wikipedia |
| 5.25-inch disk | 100--109 | TI's block of numbers for Hexbus disk drives | HEXTIr |

## The CI-7 cassette {#ref-ci7}

Device 1 never reaches the bus: the input/output routine hands it to the
CI-7 code in the internal ROM (FA62h--FDADh), which drives the interface
bit by bit through the data lines, timing each bit with timer 1 and
`IDLE`. It prompts on the display with its own messages:
`Position tape; then press ENTER`, `Press PLAY`, `Press RECORD`,
`Press STOP`, `Reading..`, `Writing..` (ROM). The tape format has not
been worked out, and the repository's emulators do not model the
cassette. The code came from the CC-40 Plus, which was to have a
cassette port; the CC-40 itself does not know device 1 (Wikipedia, and
users' reports).

## The PC-324 printer {#ref-pc324}

The PC-324 is a thermal printer that the TI-74 sits on, through the
DockBus, at device 12. It runs from its own batteries or a mains
adapter, which also feeds the TI-74 (collectors). A printer is opened for
output with its number alone, as `OPEN #1,"12",OUTPUT`, and each record
written is a printed line; it answers return status as a display device.
The HEXTIr's printer port takes device 12 by default for this reason,
"the default PC-324 printer" in its source (HEXTIr).

## The RS-232 interface's options {#ref-hx3000}

TI's serial interfaces take their settings in the spec, after the
device number, and in a set-options command on an open port: the spec
`20.B=9600,D=8,P=N` opens port 20 at 9600 baud with eight data bits and
no parity. The HEXTIr and the Soigeneris adapter both take the same
letters, TI's, which is the best record of what the HX-3000 took
(HEXTIr, Soigeneris):

| Option | Means | Values |
|------|------------------|------------------------------------------------------|
| B= | baud rate | 50 to 38 400 on the Soigeneris adapter; the rate given, up to six digits, on the HEXTIr, which starts at 300 |
| D= | data bits | 5, 6, 7, 8 (7 on the HEXTIr as it starts) |
| P= | parity | O odd, E even, N none; S space and M mark on the Soigeneris adapter only (odd on the HEXTIr as it starts) |
| S= | stop bits | 1, 2 |
| C= | check parity | Y, N (accepted but not done by the Soigeneris adapter) |
| E= | echo | Y, N |
| N= | nulls after each line | 0--99 |
| R= | line ends | N none, C CR, L CR LF |
| T= | transfer | R a record at a time, C a character at a time, W characters with waiting |
| O= | report data overrun | Y, N (accepted but not done by the Soigeneris adapter) |

The HEXTIr also takes the TI-99/4A's forms, `.BA=`, `.DA=` and `.PA=`,
and `.TW`, `.NU`, `.CH`, `.EC`, `.CR` and `.LF` (HEXTIr). A port in
character mode with nothing to send answers a read at once with no
bytes, so that a program can poll the port and the keyboard in turn;
asmtrm relies on this, and found that writes sometimes report errors
that are not real, and that the TI-74 cannot keep up with 19 200 baud
(asmtrm).

## Printer options {#ref-prnopts}

The HEXTIr's printer port takes the options of two of TI's printers,
which tells what those took: C (line ends) and S (compressed print) for
the printer/plotter, and R (line ends) and L (line spacing) for the
80-column printer (HEXTIr).
