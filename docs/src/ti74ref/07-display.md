# The display and the keyboard {#ref-display}

## Showing text {#ref-show}

The operating system's routines take a column, 0--30, and work out the
display controller's address themselves: columns 16 and up add 30h, so
that column 16 is DDRAM 40h (C3C3h, ROM).

| Routine | Does |
|---------|------------------------------------------------------|
| 12h DSPCHR | shows r92 at column r83, and adds 1 to r83 unless it is 30, so a 32nd character overwrites column 30 |
| 17h CLRDSP | clears the display with 31 calls of 12h and puts the cursor at column 0, but leaves r83 at 30: set r83 before printing again |
| 0Ah DSPBUF | shows 31 characters from a buffer kept back to front, r88:r89 at the leftmost; leaves r88:r89 31 lower |
| 1Ah SETCRS | moves the cursor to column r83 |
| 0Eh, 18h, 19h | the cursor steady, blinking, hidden (the display on in each case) |
| 20h DSPINT | sets the controller up from scratch and clears the display |
| 00h WRTIND | shows the indicators from 201Dh--2020h |

The controller can also be written directly, as the routines do: wait
until bit 7 of the byte at 1000h is clear, then store an instruction at
1000h or a character at 1001h. The routines keep their own record of the
cursor and the indicators and know nothing of such writes; 17h, 20h and
the line editor overwrite them. Characters 0--6 of the CGRAM are free for
glyphs of a program's own (instruction 40h + 8n, then eight rows of five
dots); character 7 is the indicators'.

## The indicators {#ref-indicators}

The indicators are the dots of CGRAM character 7, which the operating
system keeps at DDRAM 4Fh. Routine 00h builds its rows from four bytes
(C45Fh, ROM):

| Byte | Bit 4 | Bit 3 | Bit 2 | Bit 1 | Bit 0 |
|--------|-------|-------|-------|-------|-------|
| 201Dh | | | UCL | LOW | `>` |
| 201Eh | `<` | SHIFT | CTL | FN | I/O |
| 201Fh | | DEG | RAD | GRAD | STAT |
| 2020h | | | | BASIC | CALC |

The bytes are state as well as lights: bit 2 of 201Dh is the upper-case
lock that the keyboard routines obey; `<` and `>` are the line editor's
marks for text beyond the window; I/O is toggled by the input/output
routine at its start and end; LOW is set at power-on when the batteries
are low. A program may light what it likes (asmtrm lights DEG, RAD, GRAD
and STAT together as an error sign) and should put the bytes back, and
call 00h, before it leaves.

## The line editor {#ref-linein}

Routine 02h, LINEIN, edits a line of 80 characters kept back to front at
203Eh--208Dh: position 0 at 208Dh, position p at 208Dh − p. r82 is the
first position shown and r83 the cursor's column, so the cursor is at
position r82 + r83. The editor inserts the printable keys (20h--7Eh) and
handles the arrows, DEL, INS and CLR itself; it returns with any other
key in r92: ENTER (0Dh), BREAK (E7h), OFF (E6h), up and down (E8h, E9h),
RUN (BFh) and the control codes. It does not clear the line for BREAK.
On return r88:r89 is 208Dh. Calling it again carries on with the same
line (ROM).

Before the first call, blank the line with 0Bh and clear r82 and r83.
Bit 3 of r76 turns on BASIC's FN keywords: with it set, FN with a key
types the keyword below; with it clear, FN keys end the edit like any
other key the editor leaves. Learn PASCAL sets it and clears bit 7. Bit
2 of r75, BASIC's own state, makes the editor take only a few keys.

## Reading keys {#ref-keys}

| Routine | Does | Source |
|---------|------------------------------------------------------|---------|
| 04h KEYIN | waits for a key and returns its code in r92. It sleeps meanwhile: timer 1 for 16.4 ms (prescaler 16, reload 255), INT2 and INT3 enabled, `IDLE`. After 29 552 sleeps without a key, about 8.6 minutes, it returns E6h, OFF. A held key repeats after about 765 scans, then every 45. P24 is 38h while it waits. | ROM |
| 13h KSTAT | looks once and returns at once: B = 00h a key has just gone down (its code in r92), 01h the key reported before is still down, FFh none. A new key is debounced, about 9 ms, before it is reported. | ROM |
| 1Fh CHKBRK | selects BREAK's column, reads its row, and returns B = FFh if it is down; no scan, no debounce, no change to the keyboard's state | ROM |
| F054h | is a key down? A = row bits, B = column bits; Z set if none of them | ROM |
| F057h | reads column B; the rows in A | ROM |

**A scan** (C56Bh) first reads column 7's rows 5--7, FN, CTL and SHIFT,
which are modifiers only. If the key reported last is still down, that is
a repeat. Otherwise it selects the columns from 7 down to 0 through port
E and reads the rows from port A. A key is found when one column shows
one row; two rows at once in a column are ignored, against the phantom
keys of a matrix. The key is checked again after about 9 ms, translated
through a table indexed by 8 × column + row + 1 (C759h; C7E7h in CALC
mode), and adjusted for the modifiers and the upper-case lock (ROM).

F054h and F057h clear P24 bit 5, write FFh to P13, select the columns,
read port A and set bit 5 again; they let a program see several keys at
once, which the scan will not report. A long computation can watch for
BREAK with 1Fh (0.2 ms) or 13h (1 ms with no key down), which also
returns any other key.

## Key codes {#ref-keycodes}

The codes in BASIC mode, in hexadecimal, measured by pressing each key
under TI's ROMs with the upper-case lock off, as the TI-74 starts; with
the lock on, a letter alone gives the capital. A blank is a combination
with no code: SHIFT CLR toggles the lock, and MODE (F0h) and OFF (E6h)
are the same with any modifier (ROM).

| Key | alone | SHIFT | CTL | FN | Key | alone | SHIFT | CTL | FN |
|-----|----:|----:|----:|----:|-----|----:|----:|----:|----:|
| A | 61 | 41 | 01 | A1 | 1 | 31 | 21 | 7C | 81 |
| B | 62 | 42 | 02 | A2 | 2 | 32 | 22 | 40 | 82 |
| C | 63 | 43 | 03 | A3 | 3 | 33 | 23 | 60 | 83 |
| D | 64 | 44 | 04 | A4 | 4 | 34 | 24 | 7E | 84 |
| E | 65 | 45 | 05 | A5 | 5 | 35 | 26 | 5F | 85 |
| F | 66 | 46 | 06 | A6 | 6 | 36 | 5E | 7B | 86 |
| G | 67 | 47 | 07 | A7 | 7 | 37 | F6 | 7D | 87 |
| H | 68 | 48 | 08 | A8 | 8 | 38 | F7 | 5B | 88 |
| I | 69 | 49 | 09 | A9 | 9 | 39 | E5 | 5D | 89 |
| J | 6A | 4A | 0A | AA | SPACE | 20 | 27 | FF | 1B |
| K | 6B | 4B | 0B | AB | , | 2C | 25 | 1F | 9D |
| L | 6C | 4C | 0C | AC | . | 2E | 3E | 1E | 9C |
| M | 6D | 4D | 0D | AD | ; | 3B | 3A | 1D | 9E |
| N | 6E | 4E | 0E | AE | + | 2B | 90 | 93 | 9B |
| O | 6F | 4F | 0F | AF | - | 2D | 8F | 92 | 9A |
| P | 70 | 50 | 10 | B0 | × | 2A | 8E | 91 | 99 |
| Q | 71 | 51 | 11 | B1 | ÷ | 2F | 8D | 5C | 98 |
| R | 72 | 52 | 12 | B2 | +/- | C6 | 3F | 1C | 9F |
| S | 73 | 53 | 13 | B3 | ENTER | 0D | 3D | 0D | 0D |
| T | 74 | 54 | 14 | B4 | CLR | FA | FF | 1B | A0 |
| U | 75 | 55 | 15 | B5 | RUN | BF | BC | F5 | BE |
| V | 76 | 56 | 16 | B6 | BREAK | E7 | E7 | E7 | BB |
| W | 77 | 57 | 17 | B7 | up | E8 | 28 | F8 | 96 |
| X | 78 | 58 | 18 | B8 | down | E9 | 29 | F9 | 97 |
| Y | 79 | 59 | 19 | B9 | left | FC | E1 | FB | 94 |
| Z | 7A | 5A | 1A | BA | right | FE | 7F | FD | 95 |
| 0 | 30 | 3C | 00 | 80 |  |  |  |  |  |

SHIFT gives `!` `"` `#` `$` `&` `^` on 1 to 6 and DEL and INS on 7 and 8;
CTL with 1 to 9 gives `|` `@` `` ` `` `~` `_` `{` `}` `[` `]`, and CTL ÷
gives `\`. The MODE key switches to the calculator, whose keys give
other codes.

## The FN keywords {#ref-fnkeys}

In the line editor with bit 3 of r76 set, FN with a key types a BASIC
keyword (the table at D5DBh, ROM): FN M: `RESTORE`, FN K: `GOSUB`, FN I: `SQR(`, FN U: `EXP(`, FN J: `GOTO`, FN N: `DATA`, FN ,: `OPEN`, FN L: `RETURN`, FN O: `CHR$(`, FN Y: `LOG(`, FN H: `ELSE`, FN B: `READ`, FN ;: `ERROR`, FN P: `CALL`, FN T: `LN(`, FN G: `THEN`, FN V: `INPUT`, FN R: `PI`, FN F: `IF`, FN C: `PAUSE`, FN +/-: `SGN(`, FN E: `TAN(`, FN D: `NEXT`, FN X: `USING`, FN W: `COS(`, FN S: `TO`, FN Z: `PRINT`, FN .: `FORMAT`, FN Q: `SIN(`, FN A: `FOR`, FN +: `LIST`, FN -: `OLD`, FN ×: `SAVE`, FN ÷: `VERIFY`; FN with a digit types the string the user has defined
for it, if any.
