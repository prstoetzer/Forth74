# Files and devices {#files-and-devices}

Everything on the DockBus, from a drive to a printer, a serial port or a
clock, is reached the same way: the program builds a *peripheral access
block* (PAB) describing one request, and calls the operating system's
input/output routine, which sends the request down the bus, collects the
answer and returns. This is the routine BASIC's `OPEN`, `INPUT #`,
`PRINT #` and `CLOSE` use. The PAB's layout and the commands are TI's,
from the *Intelligent Peripheral Bus* specification (revision 3.2,
section 5), the protocol of the Hexbus and the DockBus alike.

## The input/output routine

```asm
        movd    %pab_top,r118   ; r117:r118 -> the PAB's first byte
        call    @0F045h         ; the input/output routine
        lda     @pab_top-9      ; the status: 0 for success
```

F045h is an entry of the internal ROM's jump table, leading to F5AEh.
asmtrm's author notes that TI's *TI-74 System Documentation* gives this
address wrongly, and thanks "JGardiner" for the right one. The routine
takes the PAB's address in r117:r118 and nothing else (A is not read).
It returns with r117:r118 pointing at the status byte, PT-9, and with A
holding whatever the indicator routine left there, not the status: read
the status from the PAB. It changes r102, r103, r106, r107 and r111--r118
besides A, B, r2 and r3, uses 13 bytes of stack, and takes about 3 ms
for a short exchange (ROM, measured).

What it does, in order (F5AEh--F6F2h):

1. Disables interrupts and toggles the I/O indicator on (bit 0 of
   201Eh, then routine 00h).
2. Releases HSK and BAV and looks at the bus: if another device holds
   either line, it gives up with status 27h.
3. Device 1, and device 0 with command FFh while bit 7 of 2024h is set,
   go to the cassette code in the internal ROM (FA62h) instead of the bus.
   Device 0 with command FFh otherwise clears 2024h: BASIC sends it at
   `RUN` and at switch-off, as a reset that no device answers.
4. Takes BAV, sets timer 1 up for 32.8 ms (prescaler 32, reload 255),
   points the INT2 vector at 2005h to its time-out handler (F68Eh),
   enables INT2 and interrupts.
5. Sends the nine header bytes PT-0 to PT-8, then the data: PT-7,8 bytes
   from the buffer downward.
6. Receives two bytes into PT-7,8: the length of the answer. If that is
   more than the buffer length PT-5,6, it stops with status 0Ch.
7. Receives the answer into the buffer, downward, and then the status
   into PT-9.
8. Disables interrupts, releases BAV, toggles the I/O indicator off and
   returns.

If any nibble of the answer does not come within 32.8 ms, timer 1's
interrupt unwinds the stack and the status is FFh: that is what an
absent device gives, after 35 ms. The routine leaves INT2 enabled in
IOCNT0 and its time-out handler in 2005h, with the timer stopped; a
cartridge that starts timer 1 itself must set both first.

## On the wires

The DockBus is TI's Hexbus under another name: four data lines HD0--HD3,
a handshake line HSK and a bus-available line BAV, all pulled low to be
active, shared by every device. The TMS70C46 drives them through two
peripheral registers (ROM, F6C7h--F6F2h):

| Register | Write | Read |
|-----------|-------------------------------------------|------------------------------------------|
| P14 (010Eh) | the nibble to put on HD0--HD3 | the nibble on HD0--HD3 |
| P15 (010Fh) | bit 0: pull HSK low; bit 1: pull BAV low (writing bit 0 also clears the IRQ latch) | bit 0: HSK is low; bit 1: BAV is low; bit 3: the IRQ latch, set when a device pulls HSK low |

The routine changes P15 with `ORP` and `ANDP`, so what it reads goes back
out: bit 1 reads as set while it holds BAV, and stays set. Every byte
goes low nibble first. To send a nibble (F6E4h) it waits until HSK is
high, writes the nibble to P14, pulls HSK low for two instructions and
lets go; the devices latch the nibble on the falling edge and hold HSK
low until they are ready for the next. To receive one (F6C7h) it waits
for the IRQ latch, which a device sets by pulling HSK low with its
nibble on the lines, then pulls HSK low itself (clearing the latch),
reads P14 and lets go. A message from the TI-74 is the nine header bytes
and the data; the answer is the length, the data and the status. How the
TMS70C46 lets go of HD0--HD3 after its own last nibble, so that a device
can drive them, is not visible from the ROM; the emulator lets the
device's nibble through.

## The peripheral access block

The PAB is read downward from its first byte, PT-0, and its two-byte
fields are low byte first. It can be anywhere in memory: Forth74 keeps
it in RAM, and asmtrm keeps its own in the registers, from r70 down to
r59.

| Byte | Contents |
|----------|------------------------------------------------------|
| PT-0 | the device number, 1 to 255 |
| PT-1 | the command (below) |
| PT-2 | the logical unit: which open file on the device this is |
| PT-3, 4 | the record number, for devices that have one |
| PT-5, 6 | the buffer length: the most the device may send back |
| PT-7, 8 | the data length: bytes to send, and, after the call, bytes received |
| PT-9 | the status |
| PT-10, 11 | the address of the buffer's first byte, low byte first; the buffer too is read downward, byte i of the data at that address - i |

The nine bytes PT-0 to PT-8 are sent as they are; PT-9 to PT-11 stay in
the TI-74. Forth74 also keeps the access mode at PT-12 for itself.

**The logical unit.** BASIC's `SAVE` and `OLD` use unit 0, and its `#1`
unit 1; Forth74 uses 1. A drive with several files open tells them apart
by it; asmtrm reads a serial port with unit 0 that its BASIC part
opened as `#1`, so serial devices do not check it.

**BASIC's own files.** `SAVE "100.PROG"` is an open for output with the
program's length as the record length (the attribute byte 80h), one
write of the program image in binary, and a close. `OLD "100.PROG"` is
an open for input with record length 0, so that the drive answers with
the program's length, then one read. A drive must therefore keep binary
records intact; the emulator's storage keeps such files in a small
container and text files as plain text.

**2024h.** The routine reads bit 7 of 2024h for the cassette, and clears
the byte on a bus reset; BASIC keeps flags of its open files there.
Forth74 clears it before each open and after each close.

## Commands

| Command | Meaning |
|---------:|------------------------------------------------|
| 0 | open: the data are the record length wanted (two bytes), the attribute byte and the options; the answer is the record length the device will use and the record position (two bytes each) |
| 1 | close |
| 2 | delete the open file |
| 3 | read a record: the answer is the record |
| 4 | write a record: the data are the record |
| 5 | restore: back to the first record |
| 6 | delete the file named in the data |
| 7 | return status: the answer is the status byte (below) |
| 8, 9, 10 | service request enable, disable and poll |
| 11 | master |
| 12 | verify |
| 13 | format the medium |
| 14 | read the catalogue |
| 15 | set options: the data are new options for an open port |
| 16 | transmit a break, on a serial port |
| 80--239 | the device's own commands |

**The attribute byte** of an open chooses the access mode in bits 7 and
6: 01 input, 10 output, 11 update (both), 00 append. The other bits are 0
for the usual DISPLAY, VARIABLE, SEQUENTIAL file, the kind BASIC's
`INPUT #` and `PRINT #` use.

**The options** are the text of the file spec after the device number and
its period: a file's name on a drive (`HELLO`), or a port's settings
(`B=9600,D=8,P=N,S=1`), sent as they are. A printer needs none.

**The return status byte** has the end of file in bit 7, 1 in bit 4 if a
file is open, the kind of device in bits 3 and 2 (0 a display, which is
what printers count as, 1 storage, 2 data communications), and the open
mode in bits 1 and 0.

## Status codes

| Status | Meaning |
|---------:|------------------------------------------------|
| 0 | success |
| 1 | bad option, or a spec with no device number |
| 2 | bad attribute: the device cannot open in that mode |
| 3 | file not found |
| 4 | file not open |
| 5 | file already open |
| 7 | end of file |
| 8 | record too long |
| 12 | the answer is longer than the buffer (the routine's own check) |
| 13 | command not supported |
| 39 (27h) | a bus error, which TI calls a timing error: the bus was busy when the routine started (the routine's own) |
| 255 | no answer within 32.8 ms: no device with that number (the routine's own) |

## Devices

TI gave each kind of device a range of numbers, and newer devices keep
to them:

| Numbers | Devices |
|----------|----------------------------------------------------|
| 1--8 | tape (1 is the CI-7 cassette interface, which waits for its tape when spoken to) |
| 10--19 | printers (12 is the PC-324, 10 the HX-1000) |
| 20--27 | serial ports (20 on the HEXTIr and the HX-3000; 26, USB, and 27, DB-25, on the StarDust adapter) |
| 50--53 | parallel ports |
| 70--73 | modems |
| 100--117 | drives (100 is the BackPack and the HEXTIr's SD card) |
| 200 | the StarDust adapter's configuration |
| 230 | the HEXTIr's real-time clock |

## A request in assembly

Forth74's `hal_fopen` and `hal_fcmd` in `src/hal.asm` are a complete,
device-neutral implementation: they build the PAB, open a spec such as
`100.HELLO`, `12` or `20.B=9600`, and send any command on the open file.
In outline, opening `100.HELLO` for input goes:

```asm
; PAB at PT = pab_top, buffer at FT = buf_top, both read downward
        (zero the PAB's 13 bytes)
        mov     %100,a
        sta     @pab_top        ; PT-0: device 100
        mov     %1,a
        sta     @pab_top-2      ; PT-2: logical unit 1
        mov     %128,a
        sta     @pab_top-5      ; PT-5: room for 128 bytes of answer
        sta     @buf_top        ; data byte 0: record length 128 (low)
        clr     a               ; data byte 1: (high) 0
        sta     @buf_top-1
        mov     %40h,a          ; data byte 2: attribute, input
        sta     @buf_top-2
        sta     @pab_top-12     ; PT-12: the access mode
        (data bytes 3 on: "HELLO", one byte at buf_top-3-i)
        mov     %3+5,a
        sta     @pab_top-7      ; PT-7: data length
        mov     %lo(buf_top),a
        sta     @pab_top-10     ; PT-10, 11: the buffer
        mov     %hi(buf_top),a
        sta     @pab_top-11
        clr     a
        sta     @2024h          ; no file open, as far as BASIC knows
        movd    %pab_top,r118
        call    @0F045h
        lda     @pab_top-9      ; 0, or the device's status
```

After a successful open the answer is in the buffer: the record length
the device accepts and the record position. Forth74 keeps the record
length, no more than its 128-byte buffer, in PT-5 for the reads that
follow, and copies the record position into PT-3,4. A read is then
command 3 with PT-7 set to 0; on return PT-7,8 holds the length of the
record, which is in the buffer from `buf_top` downward. A write is
command 4 with the record in the buffer and its length in PT-7,8.
Command 1 closes, after which 2024h is cleared again.

## Things to know

**A port with nothing to say.** A read from a serial port with nothing
waiting answers at once with no bytes (asmtrm relies on this, and
Forth74's emulator models it), so a terminal can poll the port and the
keyboard in turn. A port, or the clock, never reports the end of a file.

**Spurious errors.** asmtrm's author found that writes to a serial port
sometimes report errors that are not real, and stopped treating them as
fatal; asmtrm lights an odd combination of indicators instead.

**Speed.** asmtrm's author found that the TI-74 cannot keep up with a
serial port at 19 200 baud, and uses 4800.

**The cassette.** Device 1 is not on the bus at all: the input/output
routine sends it to the CI-7 code in the internal ROM, which prompts
(`Position tape; then press ENTER`, `Press PLAY`, `Press RECORD`) and
records and reads the tape itself, bit by bit, through HD0 and the
timer. A program that tries device numbers in turn should leave it out.

**Absent devices.** A missing device costs 35 ms, the time-out on the
first nibble of the answer, before status 255 comes back.

**Busy bus.** Status 27h, TI's peripheral bus error, means that HSK or
BAV was already held low when the routine started: another master, a
device still busy, or a device asking for service by pulling BAV low.
