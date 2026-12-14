# The ROMs and starting up {#ref-rom}

## The images {#ref-images}

| Image | Size | CRC-32 | Where |
|----------------------------------------|------:|----------|----------------|
| C70009, the TMS70C46's internal ROM | 4 096 | 55A2F7C0 | F000h--FFFFh |
| system ROM 1060281-101 (HN61256PD12) | 32 768 | 019AAA2F | C000h--DFFFh, four banks |
| system ROM 001060281-1 (HN61256PC93) | 32 768 | 499B69D1 | another revision |

MAME knows both system ROMs, as `ti74` and `ti74a`; this book's
addresses are the first's. `python3 tools/ti74rom.py info` says which
one a copy is. The images are Texas Instruments' and are not in the
repository: the tools take your own copies.

## The internal ROM {#ref-irom}

| Address | Contents | Source |
|---------------|------------------------------------------------------------|---------|
| F006h--F089h | the jump table: 44 `BR` instructions (chapter \ref{ref-services}) | ROM |
| F08Ah | sleep: IOCNT0 := B, timer 1 control := A, `EINT`, `IDLE`, `DINT` | ROM |
| F092h | `TRAP 8`, BASIC's error routine, with the error number in the byte after the trap | ROM |
| F0A3h | shows an error message (routine C4h) | ROM |
| F0A6h | reset: the power-on routine | ROM |
| F105h, F116h | the keyboard: test keys, read a column | ROM |
| F125h, F161h | `TRAP 20` and `TRAP 21`, CALPAG and BRPAG | ROM |
| F181h--F1A0h | block moves, down and up | ROM |
| F1DDh | `TRAP 18`: the next byte of BASIC's text | ROM |
| F1E4h--F573h | BASIC's names, and the radix-100 arithmetic | ROM |
| F574h | compares two strings stored back to front | ROM |
| F5AEh--F6F2h | the input/output routine; the DockBus nibbles (send F6E4h, receive F6C7h) | ROM |
| F6F3h, F6F6h | the interrupt handlers | ROM |
| F6FAh--FDADh | the CI-7 cassette: timing with timer 1 and `IDLE`, blocks, prompts; entered at FA62h | ROM |
| FDAEh--FE0Eh | the cassette's messages | ROM |
| FE0Fh--FFCFh | the floating-point stack helpers (traps 15, 22, 23), the battery check (FEC3h) | ROM |
| FFD0h--FFFFh | the vectors of `TRAP 23` down to `TRAP 0` | ROM |

## The system ROM {#ref-srom}

Each bank begins with a table of routine addresses at C000h, high byte
first, which the CALPAG table indexes, and ends with the trap trampolines
at DFE3h--DFFDh. Of the 256 routine numbers, 158 are routines; the other
98 lead to routine 00h (ROM).

| Bank | Routines | What is there |
|------:|----------|------------------------------------------------------|
| 0 | 00h--27h | the line editor (C04Eh); the display (C38Eh--C4E1h); the keyboard (C4E2h--C832h, its code tables at C759h and C7E7h); power-on (C833h) and power-off (C97Ah); BASIC's memory (C9BCh--CB68h); the command loop (CBA0h); the FN keyword table (D5DBh); CHKBRK (DEB9h); the CALPAG table (DEE2h) |
| 1 | 40h--7Ch | BASIC's interpreter and mathematics; the keyword search (D1FCh); saving and restoring BASIC's pointers |
| 2 | 80h--A5h | `RUN` and the jump into a cartridge (CFF4h--D00Eh); `OPEN` (8Fh); `FRE` (8Dh); statements |
| 3 | C0h--D8h | the error routine (C4h) and its message table (CDA8h--CF36h); `RND` (C8h); the calculator |

TI's text in the ROMs is stored back to front: the messages read
`ezilaitinI` in memory.

## Power-on {#ref-poweron}

Reset, ON and the RESET button all start at F0A6h, which does the
following (ROM, watched under `tools/ti74sys.py`):

1. The power latch is set (P6 bit 2), IOCNT0 := AAh, P24 := 3Ch,
   SP := 03h, bank 0.
2. With the matrix position column 7, row 4 closed, TI's factory test
   runs instead: an endless loop over the DockBus lines, the RAM and the
   ROMs.
3. The battery is checked (FEC3h), which lights LOW from INT1's flag.
4. Routine 01h (C833h): P24 := 38h, IOCNT0 := AAh, the DockBus released,
   the display set up (routine 20h).
5. The RAM is trusted if 2002h--2003h hold A5h, 5Ah (or 5Ah, A5h); they
   are swapped, so that the next power-on can tell. If 2014h says a RAM
   cartridge was there, it is looked for again.
6. A trusted RAM's XOR checksum over 2000h--3FFFh is worked out by code
   copied to r58--r70 (CB43h). The byte power-off stored at 2004h makes a
   whole RAM come to 0; anything else gives `W27 contents may be lost`.
7. An untrusted RAM gets BASIC's memory set up empty (routine 0Fh) and
   `W30 Initialized`.
8. The cartridge is checked (chapter \ref{ref-carts}) and started if its
   flags ask for it.
9. The calculator comes back if it was in use (2029h, routine CDh), or
   BASIC's command loop starts (CBA6h).

## Power-off {#ref-poweroff}

Routine 1Dh (C97Ah) is the OFF key at the BASIC prompt, and what KEYIN's
time-out leads to (ROM):

1. BASIC's files are closed with a bus reset.
2. 2004h and 2013h are cleared, and 201Dh is kept at 2038h, so that the
   upper-case lock survives.
3. The RAM's checksum is stored at 2004h.
4. The display is turned off (`TRAP 19` with 08h, in bank 0).
5. IOCNT0 := AAh, interrupts off.
6. `MOVP %FBh,P6` and `IDLE` are copied to r92--r95 and run there:
   clearing port B's bit 2 cuts the power, and the system ROM with it.

## The RAM vectors {#ref-ramvectors}

INT2 (the timer) and `TRAP 11` lead into RAM, at 2005h and 2008h, where
the operating system writes a `BR` before it needs one: KEYIN writes
`BR F6F3h` (stop the timer and wake), the input/output routine
`BR F68Eh`, its time-out. Routine 0Fh puts back the defaults, copied
from CB73h (ROM).

## Errors {#ref-errors}

`TRAP 8`, followed by an error byte, calls routine C4h through F0A3h,
which shows the message and goes back to BASIC's command loop. Bit 7 of
the byte makes it a warning, shown `W`, rather than an error, shown `E`;
the other seven bits are the number (ROM).

| No. | Message | No. | Message |
|----:|------------------------|----:|------------------------|
| 1 | Syntax | 18 | IMAGE error |
| 2 | Complex | 19 | File error |
| 3 | Mismatch | 20 | Name table full |
| 4 | Bad value | 21 | Parenthesis |
| 5 | Stack underflow | 22 | Too long |
| 6 | FOR/NEXT error | 23 | Bad argument |
| 7 | Bad data | 24 | Extension |
| 8 | Bad dimension | 25 | Overflow |
| 9 | Previously defined | 26 | Division by zero |
| 10 | Can't do that | 27 | contents may be lost |
| 11 | Line number error | 28 | Truncation |
| 12 | Missing statement | 29 | Break |
| 13 | Not found | 30 | Initialized |
| 14 | Bad program type | 31 | No RAM |
| 15 | Protection error | 32 | DATA error |
| 16 | In use | 126 | System error |
| 17 | Not defined | 127 | Memory full |

The other numbers show only the number. A device's status after a failed
transfer shows as `I/O error` with the status (chapter \ref{ref-io}).
