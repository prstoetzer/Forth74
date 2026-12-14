# Inside the ROMs {#inside-the-roms}

The TI-74's software is two ROMs: 4 KB inside the TMS70C46, at
F000h--FFFFh, and the 32 KB system ROM, seen 8 KB at a time at
C000h--DFFFh. This chapter maps both. It was written from the images
themselves: `tools/ti74rom.py` followed the code from every entry point
(10 400 instructions), and `tools/ti74sys.py` ran it, so that each
routine described here was watched as well as read. The images are
Texas Instruments' and are not part of this repository; both tools take
your own copies (chapter \ref{the-toolchain}).

## The images

| Image | Size | CRC-32 | Where |
|-------|-----:|--------|-------|
| C70009, the TMS70C46's internal ROM | 4 096 | 55A2F7C0 | F000h--FFFFh |
| system ROM 1060281-101 (HN61256PD12) | 32 768 | 019AAA2F | C000h--DFFFh, four banks |
| system ROM 001060281-1 (HN61256PC93) | 32 768 | 499B69D1 | another revision |

MAME knows both system ROMs, as the sets `ti74` and `ti74a`. The one
examined for this guide is the first, PD12 (it came from a file named
after the PC93 chip, but its contents are MAME's PD12); addresses in this
guide are for it. The other has not been compared. `ti74rom.py info`
says which one you have.

TI's own text in the ROMs is stored back to front, as the operating
system keeps all text: the messages read `ezilaitinI` in memory, and the
display routines read them downward.

## The internal ROM

| Address | Contents |
|---------------|------------------------------------------------------------|
| F006h--F089h | the jump table: 44 `BR` instructions (chapter \ref{operating-system-services}) |
| F08Ah | sleep: IOCNT0 := B, timer 1 := A, `EINT`, `IDLE`, `DINT` |
| F092h | TRAP 8: BASIC's error routine, with the error byte after the trap |
| F0A6h | reset: the start of the power-on sequence (below) |
| F105h, F116h | keyboard: test keys, read a column (P24 bit 5 cleared around port E) |
| F125h, F161h | TRAP 20 and TRAP 21, CALPAG and BRPAG |
| F181h--F1A0h | block moves, down and up |
| F1DDh | TRAP 18: the next byte of BASIC's text |
| F1E4h--F573h | BASIC: names, and the radix-100 arithmetic (add F250h, and the rest) |
| F574h | compare two strings stored back to front |
| F5AEh--F6F2h | the input/output routine and the DockBus nibble routines |
| F6F3h, F6F6h | the interrupt handlers: F6F3h (INT3, and the timer while KEYIN sleeps) stops timer 1; both write AAh to IOCNT0 |
| F6FAh--FDADh | the CI-7 cassette: bit timing with timer 1 and `IDLE`, blocks, prompts |
| FDAEh--FE0Eh | the cassette's messages |
| FE0Fh--FFCFh | floating-point stack helpers (traps 15, 22, 23), the battery check (FEC3h) |
| FFD0h--FFFFh | the trap vectors, TRAP 23 down to TRAP 0 |

The internal ROM is fast memory: code there runs at full speed whatever
P24 says, which is why the RAM checksum and the bus routines live there.

## The system ROM

Each bank begins with a table of routine addresses at C000h, high byte
first, which the CALPAG table at DEE2h (bank 0) indexes, and ends with the
trap trampolines at DFE3h--DFFDh (chapter
\ref{operating-system-services}). Of the 256 routine numbers, 158 are
routines; the other 98 (1Eh, 28h--3Fh, 47h, 5Bh, 69h, 7Dh--7Fh, A6h--BFh,
CBh, CFh and D9h--FFh) all point at routine 00h. The appendix lists the
table.

| Bank | Routines | What is there |
|------:|----------|------------------------------------------------------|
| 0 | 00h--27h | the line editor (C04Eh), the display (C38Eh--C4E1h), the keyboard (C4E2h--C832h, with the key-code tables at C759h and C7E7h), power-on (C833h) and power-off (C97Ah), BASIC's memory (C9BCh--CB68h), the command loop (CBA0h), the FN keyword table (D5DBh), CHKBRK (DEB9h), the CALPAG table (DEE2h) |
| 1 | 40h--7Ch | BASIC's interpreter and mathematics; the keyword search (D1FCh); saving and restoring BASIC's pointers |
| 2 | 80h--A5h | `RUN` and the cartridge jump (CFF4h--D00Eh), BASIC's `OPEN` (8Fh), `FRE` (8Dh), statements |
| 3 | C0h--D8h | the error routine (C4h) and the message table (CDA8h--CF36h), `RND` (C8h), the calculator |

## Power-on

Reset, the ON key and the RESET button all start at F0A6h (ROM, and
watched): the power latch is set (P6 bit 2), IOCNT0 := AAh, P24 := 3Ch,
SP := 03h, bank 0. A key at column 7, row 4, a position with no key on
the keyboard, held at that moment starts TI's factory test, an endless
loop over the DockBus lines, the RAM and the ROMs. Otherwise the battery
is checked (FEC3h, which sets LOW from INT1's flag) and routine 01h runs
(C833h):

1. P24 := 38h, IOCNT0 := AAh, the DockBus released, the display set up
   (routine 20h).
2. The RAM is trusted if 2002h--2003h hold A5h and 5Ah (or 5Ah and A5h);
   they are swapped, so that a second power-on tells. A RAM cartridge is
   looked for if 2014h says one was there.
3. If the RAM is trusted, its XOR checksum over 2000h--3FFFh is worked
   out by code copied to r58--r70 (CB43h). The checksum includes the byte
   at 2004h that power-off stored, so a whole RAM gives 0; anything else
   gives `W27 contents may be lost`.
4. If it is not trusted, BASIC's memory is set up empty (routine 0Fh) and
   the TI-74 shows `W30 Initialized`.
5. The cartridge is checked (chapter \ref{the-cartridge-image}), and
   started if its flags say so.
6. The calculator's mode is restored if it was on (2029h, routine CDh),
   or BASIC's command loop starts (CBA6h).

## Power-off

Routine 1Dh (C97Ah) is the OFF key at the BASIC prompt, and what KEYIN's
nine-minute time-out leads to: it closes BASIC's files with a bus reset,
clears 2004h and 2013h, keeps 201Dh at 2038h (so UCL survives), stores
the RAM's checksum at 2004h, turns the display off (trap 19 with 08h),
writes AAh to IOCNT0 and disables interrupts, then copies
`MOVP %FBh,P6` and `IDLE` to r92--r95 and jumps there. Clearing port B's
bit 2 cuts the power; the code runs from the registers because the
system ROM loses its power at that moment.

## BASIC's memory

Routine 0Fh, which `NEW ALL` and the power-on routine use, sets BASIC's
memory up empty:

| Address | Set to | Meaning |
|---------------|-----------|------------------------------------------|
| 2000h--2001h | 3FFFh | the top of memory (routine 27h) |
| 2002h--2003h | A5h, 5Ah | RAM marks |
| 21E0h--21E1h | 21E1h | the bottom of BASIC's memory |
| 20E8h--20E9h | 21EBh | the user-defined keys, ten empty ones at 21E2h--21EBh |
| 20EAh--20EBh | 21EDh | the top of the variable names, none yet: the floating-point stack's floor |
| 20ECh--20EDh | 3FF6h | the bottom of the program, empty |
| 2005h--2028h | from CB73h | the RAM vectors and other system bytes |

and then routine 10h copies nine bytes to 3FF6h--3FFFh, the empty
program. As TI's *Technical Data Manual* draws it, BASIC's program sits
at the top of memory and grows down, its variable names and the
floating-point stack grow up from 21EDh, and the free memory between
them holds the variables' values; typing a line and running it under
TI's ROMs shows exactly that (the *TI-74 Technical Reference* gives the
whole layout). Apart from zeros at 21E2h--21EDh, setting memory up
touches nothing in 21E2h--3FF5h, which is what lets a cartridge's own
data above that, such as Forth74's dictionary at 2200h, survive a
`NEW ALL`.

## The RAM vectors

INT2 (the timer) and TRAP 11 lead into RAM, at 2005h and 2008h, where
the operating system writes a `BR` before it needs one: KEYIN writes
`BR F6F3h` (stop the timer and wake), the input/output routine
`BR F68Eh` (its time-out). Routine 0Fh puts the defaults back.

## Errors

`TRAP 8`, followed by an error byte, calls routine C4h through F0A3h:
it shows the message and returns to BASIC's command loop. The byte's
bit 7 makes it a warning, shown with W, rather than an error, shown with
E, and its other seven bits are the number: 1Eh is `E30`, 9Eh
`W30 Initialized`. The numbers 1 to 32, 126 and 127 have messages (the
appendix lists them); the others show only the number. BASIC's
input/output errors show `I/O error` and the device's status.

## The cassette

Device 1 never reaches the bus: the input/output routine hands it to the
CI-7 code in the internal ROM (FA62h). That code drives the cassette
interface as a dumb device through HD0--HD3, timing each bit with timer
1 and `IDLE`, and prompts on the display with messages of its own
(`Position tape; then press ENTER`, `Press PLAY`, `Press RECORD`,
`Press STOP`, `Reading..`, `Writing..`). The tape format has not been
worked out; the emulators do not model the cassette.
