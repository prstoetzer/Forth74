# Routines and traps {#ref-services}

## CALPAG and BRPAG {#ref-calpag}

The operating system offers its routines through two traps. `TRAP 20`
followed by a byte n calls routine n and returns to the instruction
after the byte; `TRAP 21` followed by a byte jumps to routine n for good.
TI called them `CALPAG` and `BRPAG` (ROM, TI):

```asm
        trap    20              ; call routine 17h: clear the display
        db      17h
        trap    21              ; jump to routine 16h: BASIC's prompt
        db      16h
```

The handler of `TRAP 20` (F125h) pops the return address into r2:r3,
reads the byte and pushes the address past it; it saves the bank in view
on the stack, switches to bank 0 and looks the byte up in the 256-byte
table at DEE2h. An entry is a bank (its top two bits) and a slot (the
other six); the slot indexes the addresses at C000h in that bank. The
handler switches to the bank, calls the routine, puts the bank back and
returns with A as the routine left it, the flags set from A. `TRAP 21`
(F161h) looks up the same way and jumps. A call costs seven bytes of
stack beyond the routine's own and changes A, B, r2 and r3 (ROM).

## The routines with known arguments {#ref-routines}

Each was run under TI's ROMs from the BASIC prompt's state, with the
caller's registers filled with a pattern: *Changes* lists what changed
besides A, B, r2 and r3 (none touched r4--r74), *Stack* how deep the
stack went above the caller's SP, and *Time* the time at 2 MHz (ROM).
*Name* is TI's name, where TI gave one.

| No. | Name | Does | Changes | Stack | Time |
|-----:|----------|-------------------------------------|---------------|-----:|-------:|
| 00h | WRTIND | shows the indicators from 201Dh--2020h | | 9 | 0.5 ms |
| 02h | LINEIN | the line editor: edits the line at 203Eh--208Dh until a key it does not handle, returned in r92 | r76 r83 r89 r91--r93 r97 r103 r104 r106; 2019h--201Bh | 14 | per key |
| 04h | KEYIN | waits for a key, returns its code in r92; E6h (OFF) after about nine minutes without one | r92 r97 r98 r103; 2019h--201Ch | 12 | per key |
| 0Ah | DSPBUF | shows 31 characters from r88:r89 downward | r88:r89 − 31 | 7 | 2 ms |
| 0Bh | CLRINP | fills the line buffer with spaces | | 5 | 1 ms |
| 0Eh | | display on, cursor steady | | 5 | 0.2 ms |
| 0Fh | | sets BASIC's memory up empty, as `NEW ALL` does | r76 r88 r89 r101--r103 r106 r125 r126; 2000h--21FFh, 3FF6h--3FFFh | 12 | 3 ms |
| 12h | DSPCHR | shows r92 at column r83, then r83 + 1 unless it is 30 | r83 | 9 | 0.3 ms |
| 13h | KSTAT | looks at the keyboard once: B = 00h a new key (in r92), 01h still held, FFh none | r92 r97 r98; 2019h--201Bh | 12 | 1--10 ms |
| 16h | | resets SP to 03h and enters BASIC's command loop; used with `TRAP 21` | | | |
| 17h | CLRDSP | clears the display (31 calls of 12h), cursor to column 0; leaves r83 = 30 | r83 r92 | 11 | 6 ms |
| 18h | ONCRS | display on, cursor blinking | | 5 | 0.2 ms |
| 19h | OFFCRS | display on, cursor hidden | | 5 | 0.2 ms |
| 1Ah | SETCRS | the cursor to column r83 (30 at most) | | 7 | 0.2 ms |
| 1Dh | | switches the TI-74 off, keeping the RAM; used with `TRAP 21` | | | |
| 1Fh | CHKBRK | B = FFh if BREAK is down at this moment, else 0, from the matrix directly | | 8 | 0.2 ms |
| 20h | DSPINT | sets the display controller up and clears the display | | 7 | 2.6 ms |

TI also named 1Bh TYPE, 1Ch BUFIN, 4Dh CIF, 52h GETNMBR, 57h ASSIGN,
58h GETADR, 6Ah CFILNG, 8Dh FRE, 8Fh OPEN, 93h CLSTMP and C8h RND. These
are BASIC's own and expect its state (its text pointer r79, its
floating-point stack). Learn PASCAL's `SAVE` and `LOAD` use 40h, 41h,
4Ah, 4Bh, 4Dh and 4Eh.

## The CALPAG table {#ref-calpag-table}

The 158 routines, with the bank and address each runs at (ROM). The 98
other numbers, 1Eh, 28h--3Fh, 47h, 5Bh, 69h, 7Dh--7Fh, A6h--BFh, CBh,
CFh and D9h--FFh, lead to routine 00h. Names are TI's where TI gave one,
and otherwise say what the routine was seen to do.

| No. | Bank | Address | Name | No. | Bank | Address | Name |
|----:|----:|--------|------------|----:|----:|--------|------------|
| 00h | 0 | C45Fh | WRTIND | 6Bh | 1 | C14Eh |  |
| 01h | 0 | C833h | POWERUP | 6Ch | 1 | C3B1h |  |
| 02h | 0 | C04Eh | LINEIN | 6Dh | 1 | C3A2h |  |
| 03h | 0 | C828h |  | 6Eh | 1 | C3EEh |  |
| 04h | 0 | C4F9h | KEYIN | 6Fh | 1 | C2FFh |  |
| 05h | 0 | D2DCh |  | 70h | 1 | C2E5h |  |
| 06h | 0 | CBA6h | command loop | 71h | 1 | C35Ch |  |
| 07h | 0 | CE86h |  | 72h | 1 | DDDFh |  |
| 08h | 0 | D633h |  | 73h | 1 | DDC4h |  |
| 09h | 0 | D7BBh |  | 74h | 1 | DDE9h |  |
| 0Ah | 0 | C39Dh | DSPBUF | 75h | 1 | DDFBh |  |
| 0Bh | 0 | CE0Bh | CLRINP | 76h | 1 | C147h |  |
| 0Ch | 0 | CDF5h |  | 77h | 1 | DE1Eh |  |
| 0Dh | 0 | CBB3h |  | 78h | 1 | DEC2h |  |
| 0Eh | 0 | C496h | cursor on | 79h | 1 | DED5h |  |
| 0Fh | 0 | CA1Ah | NEW ALL | 7Ah | 1 | DEF5h |  |
| 10h | 0 | CA76h | top of memory | 7Bh | 1 | DEFCh |  |
| 11h | 0 | CB1Eh | close files | 7Ch | 1 | DDB5h |  |
| 12h | 0 | C3CDh | DSPCHR | 80h | 2 | C350h |  |
| 13h | 0 | C4E2h | KSTAT | 81h | 2 | C6D2h |  |
| 14h | 0 | D0CFh |  | 82h | 2 | D3C8h |  |
| 15h | 0 | D8CFh |  | 83h | 2 | C0D1h |  |
| 16h | 0 | CBA0h | BASIC | 84h | 2 | C28Ah |  |
| 17h | 0 | C38Eh | CLRDSP | 85h | 2 | C71Bh |  |
| 18h | 0 | C49Ah | ONCRS | 86h | 2 | D690h |  |
| 19h | 0 | C49Eh | OFFCRS | 87h | 2 | D3C3h |  |
| 1Ah | 0 | C3BBh | SETCRS | 88h | 2 | D962h |  |
| 1Bh | 0 | DAEAh | TYPE | 89h | 2 | C635h |  |
| 1Ch | 0 | DCE7h | BUFIN | 8Ah | 2 | C2F5h |  |
| 1Dh | 0 | C97Ah | POWER OFF | 8Bh | 2 | CB94h |  |
| 1Fh | 0 | DEB9h | CHKBRK | 8Ch | 2 | CFE8h | RUN keyword |
| 20h | 0 | C4BAh | DSPINT | 8Dh | 2 | D080h | FRE |
| 21h | 0 | DC45h |  | 8Eh | 2 | D943h |  |
| 22h | 0 | CAB7h | BASIC init | 8Fh | 2 | C1C9h | OPEN |
| 23h | 0 | DAF1h |  | 90h | 2 | D9E8h |  |
| 24h | 0 | D7C5h |  | 91h | 2 | DB3Dh |  |
| 25h | 0 | C9BCh | RAM test | 92h | 2 | D6CBh |  |
| 26h | 0 | CA01h | RAM mirror | 93h | 2 | C319h | CLSTMP |
| 27h | 0 | C9E2h | memory top | 94h | 2 | CE14h |  |
| 40h | 1 | DA82h |  | 95h | 2 | CDE8h |  |
| 41h | 1 | D937h |  | 96h | 2 | C354h |  |
| 42h | 1 | C8E8h |  | 97h | 2 | C2EBh |  |
| 43h | 1 | C844h |  | 98h | 2 | CBD1h |  |
| 44h | 1 | C839h |  | 99h | 2 | DAEFh |  |
| 45h | 1 | CCCBh |  | 9Ah | 2 | DAA9h |  |
| 46h | 1 | D1B7h |  | 9Bh | 2 | DA48h |  |
| 48h | 1 | C8E5h |  | 9Ch | 2 | C04Ch |  |
| 49h | 1 | D61Dh |  | 9Dh | 2 | DDFFh |  |
| 4Ah | 1 | D930h |  | 9Eh | 2 | DC47h |  |
| 4Bh | 1 | DAAFh |  | 9Fh | 2 | DCCAh |  |
| 4Ch | 1 | DA9Eh |  | A0h | 2 | DD4Fh |  |
| 4Dh | 1 | D825h | CIF | A1h | 2 | DCB4h |  |
| 4Eh | 1 | D87Ah |  | A2h | 2 | DCBFh |  |
| 4Fh | 1 | DA9Fh |  | A3h | 2 | DDEBh |  |
| 50h | 1 | C7D4h |  | A4h | 2 | DDF2h |  |
| 51h | 1 | C8E1h |  | A5h | 2 | DDF7h |  |
| 52h | 1 | DC17h | GETNMBR | C0h | 3 | C1CEh |  |
| 53h | 1 | C864h |  | C1h | 3 | C1ADh |  |
| 54h | 1 | D641h |  | C2h | 3 | C917h |  |
| 55h | 1 | DC24h |  | C3h | 3 | C853h |  |
| 56h | 1 | D6A7h |  | C4h | 3 | CA66h | ERRMSG |
| 57h | 1 | D789h | ASSIGN | C5h | 3 | CD77h |  |
| 58h | 1 | DC36h | GETADR | C6h | 3 | C086h |  |
| 59h | 1 | D7E5h |  | C7h | 3 | C02Eh |  |
| 5Ah | 1 | D1FCh | keyword search | C8h | 3 | C0ABh | RND |
| 5Ch | 1 | D667h | save pointers | C9h | 3 | C132h |  |
| 5Dh | 1 | D688h | restore pointers | CAh | 3 | CF36h |  |
| 5Eh | 1 | C7FEh |  | CCh | 3 | CF50h |  |
| 5Fh | 1 | C1F2h |  | CDh | 3 | D341h | calculator |
| 60h | 1 | C1EBh |  | CEh | 3 | D91Bh |  |
| 61h | 1 | C213h |  | D0h | 3 | D397h |  |
| 62h | 1 | C262h |  | D1h | 3 | D3AFh |  |
| 63h | 1 | C24Ah |  | D2h | 3 | DAB9h |  |
| 64h | 1 | C230h |  | D3h | 3 | D955h |  |
| 65h | 1 | C074h |  | D4h | 3 | DF2Ch |  |
| 66h | 1 | C0F9h |  | D5h | 3 | DEF6h |  |
| 67h | 1 | C0EFh |  | D6h | 3 | DEFCh |  |
| 68h | 1 | C0BEh |  | D7h | 3 | DA72h |  |
| 6Ah | 1 | DCE2h | CFILNG | D8h | 3 | D9C8h |  |

## The traps {#ref-traps}

Traps 4--7, 9, 10, 14, 17 and 19 go through trampolines at DFE3h--DFFDh
in whichever bank is in view, so each does something different in each
bank (ROM):

| Trap | Bank 0 | Bank 1 | Bank 2 | Bank 3 |
|------:|---------|---------|---------|---------|
| 4 | D085h | F069h | CF1Fh | F02Dh |
| 5 | D08Ah | F01Bh | CF19h | F078h |
| 6 | D072h | F01Eh | F048h | F036h |
| 7 | D080h | F021h | F045h | F009h |
| 9 | F00Fh | F036h | F036h | F021h |
| 10 | F00Ch | F02Dh | F02Dh | F01Eh |
| 14 | `RETS` | F078h | C5E4h | F01Bh |
| 17 | D15Ah | F07Bh | F084h | F06Fh |
| 19 | C4A0h | C8E8h | F07Bh | F07Bh |

In bank 1, where the mathematics is, they are: 4, FPAC := the 8 bytes at
r2:r3; 5, 6, 7, FPAC := ARG − FPAC, × FPAC, / FPAC; 9, pop into ARG; 10,
exchange FPAC and ARG; 14, push ARG; 17, format a number into 2044h; 19,
the routine at C8E8h. In bank 0, trap 19 writes A to the display
controller's instruction register and trap 10 is the block move. A
cartridge is entered with bank 2 in view, where trap 7 is the
input/output routine; these traps are for the operating system's own
code. The others go to the same place in every bank:

| Trap | Address | Does |
|--------|---------|------------------------------------------------------|
| 0 | F0A6h | reset: the power-on routine |
| 1 | F6F6h | INT1: clears and disables the interrupts |
| 2 | 2005h | INT2, the timer: a `BR` the operating system writes in RAM |
| 3 | F6F3h | INT3, a key: stops timer 1, clears and disables the interrupts |
| 8 | F092h | BASIC's error routine; the error number follows; does not return |
| 11 | 2008h | a `BR` in RAM |
| 12 | F250h | FPAC := ARG + FPAC |
| 13 | F160h | `RETS`: nothing |
| 15 | FE7Ch | ARG := the 8 bytes at r88:r89 |
| 16 | F503h | FPAC := 0 |
| 18 | F1DDh | the next byte of BASIC's text (r79, walked downward) into A and r77 |
| 20 | F125h | CALPAG |
| 21 | F161h | BRPAG |
| 22 | FE15h | pushes FPAC onto the floating-point stack |
| 23 | FE4Eh | pops the floating-point stack into FPAC |

## Numbers {#ref-numbers}

The operating system's numbers are eight bytes of radix-100 floating
point, kept on a stack of their own (r86:r87, limit r84:r85, floor at
20EAh) and worked on in FPAC (r117--r124) and ARG (r107--r114). The
first byte, the lowest addressed, is the exponent, a power of 100 biased
by 40h; the other seven are seven digits in base 100, each a pair of
decimal digits in BCD, with the point after the first: 3.14159265358979
is 40 03 14 15 92 65 35 90. A negative number has its exponent byte
complemented (BFh for −π) (ROM, TDM).

| Number | Bytes |
|------------------|------------------------------------------|
| 1 | 40 01 00 00 00 00 00 00 |
| 10 | 40 10 00 00 00 00 00 00 |
| 100 | 41 01 00 00 00 00 00 00 |
| 0.1 | 3F 10 00 00 00 00 00 00 |
| −1 | BF 01 00 00 00 00 00 00 |
| 1E−128, the smallest | 00 01 00 00 00 00 00 00 |
| 9.9999999999999E+127, the largest | 7F 99 99 99 99 99 99 99 |

The exponent runs from 00h to 7Fh, powers of 100 from −64 to +63
(TI's manual prints the top as 7Bh, but its own range needs 7Fh). Since
the first digit may be 1 to 99, a number holds 13 or 14 significant
decimal digits, and its decimal exponent runs from −128 to +127: the
TI-74's numbers go from ±1E−128 to ±9.9999999999999E+127, with 0 besides
(TDM).

## The jump table {#ref-jumptable}

The internal ROM begins with 44 entries of three bytes, each a
`BR @addr`, which the system ROM and programs call directly (ROM):

| Entry | Goes to | Does |
|--------|---------|------------------------------------------------------|
| F006h | F592h | not identified |
| F009h | FEB6h | not identified (among the floating-point stack helpers) |
| F00Ch | F189h | block move: r105:r106 bytes from r101:r102 to r103:r104, both going down |
| F00Fh | F19Ch | the same, both going up |
| F012h | F1E4h | BASIC: looks up a name |
| F015h | F527h | not identified (BASIC's names and arithmetic) |
| F018h | F250h | FPAC := ARG + FPAC |
| F01Bh | F24Eh | FPAC := ARG − FPAC |
| F01Eh | F323h | FPAC := ARG × FPAC |
| F021h | F3FCh | FPAC := ARG / FPAC |
| F024h, F027h, F02Ah | F2CBh, F2F1h, F4B4h | not identified (the arithmetic) |
| F02Dh | F4BDh | moves numbers between the floating-point stack and the registers from r108 up |
| F030h, F033h | F50Ch, F511h | not identified (the arithmetic) |
| F036h | FE48h | moves numbers between the floating-point stack and the registers |
| F039h | F1A1h | not identified (next to the block moves) |
| F03Ch | F574h | compares two strings stored back to front, with their lengths (the keyword search uses it) |
| F03Fh | F6E4h | DockBus: sends the nibble in A |
| F042h | F6C7h | DockBus: receives a nibble into B, with a time-out |
| F045h | F5AEh | the input/output routine (chapter \ref{ref-io}) |
| F048h, F04Bh | F1AAh, F2C4h | not identified |
| F04Eh | F092h | BASIC's error routine, as `TRAP 8` |
| F051h | F0A3h | shows an error message (routine C4h) |
| F054h | F105h | is a key down? A = row bits, B = column bits; Z set if not |
| F057h | F116h | reads keyboard column B into A |
| F05Ah | F08Ah | sleep: IOCNT0 := B, timer 1 control := A, `EINT`, `IDLE`, `DINT` |
| F05Dh, F060h, F063h | F7FEh, F72Ch, F803h | in the cassette code |
| F066h--F07Bh | FE88h, FE76h, FE85h, FE9Ch, FEA3h, FE9Fh, FE0Fh, FEDFh | among the floating-point stack helpers |
| F07Eh | FEC3h | the battery check |
| F081h | F5A6h | not identified (just before the input/output routine) |
| F084h, F087h | FF1Ah, FF1Ch | not identified |

Of these a program needs F045h, and perhaps F054h and F057h to read the
keyboard matrix itself. asmtrm's author notes that TI's *TI-74 System
Documentation* gives the input/output routine's address wrongly; F045h
is right.
