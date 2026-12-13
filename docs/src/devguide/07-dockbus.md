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
        clr     a
        call    @0F045h         ; the input/output routine
        (the status is now in the PAB's byte PT-9)
```

F045h is an entry of the internal ROM's jump table, leading to F5AEh.
asmtrm's author notes that TI's *TI-74 System Documentation* gives this
address wrongly, and thanks "JGardiner" for the right one; asmtrm
and Forth74 both call F045h, and asmtrm does so on real TI-74s. Both
clear A before the call; whether the routine reads A is not known.

The routine takes the PAB's address in r117:r118, and it may change A,
B, r2, r3 and the operating system's registers; under the emulator it
also changes r117:r118. The result is the status byte in the PAB, 0 for
success.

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
| PT-9 | the status the device returns |
| PT-10, 11 | the address of the buffer's first byte; the buffer too is read downward, byte i of the data at that address - i |
| PT-12 | for an open: the access mode, which the routine reads for itself and does not send |

A request sends the command, the device number, the logical unit, the
record number, the buffer length and the data length, then the data; the
device answers with its data, at most the buffer length, and a status.
An answer longer than the buffer is refused by the routine rather than
overrun it, in the emulator's model.

**The logical unit.** Forth74 uses 1, as BASIC's `#1` does. asmtrm reads
and writes with unit 0 on a serial port that its BASIC part opened as
`#1`, and that works, so at least serial devices do not check it. A
drive with several files open tells them apart by it.

**The open file at 2024h.** The routine keeps the flags of the file it
has open at 2024h, and refuses an open while they are not zero (ROM, as
Forth74 has it). Forth74 clears 2024h before each open and after each
close.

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
| 13 | command not supported |
| 255 | no answer: no device with that number |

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
        sta     @2024h          ; no file open, as far as the routine knows
        sta     @pab_top-9      ; status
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

**The cassette.** Device 1, the cassette interface, waits for its tape
when spoken to, so a program that tries device numbers in turn should
leave it out.

**Absent devices.** A missing device costs a time-out on the bus before
status 255 comes back.
