# Display and keyboard {#display-and-keyboard}

The TI-74 shows one line of 31 characters, with 14 indicators above and
below it, and reads a 60-key keyboard through an 8 × 8 matrix. Both can
be left entirely to the operating system's routines (chapter
\ref{operating-system-services}); this chapter says how those routines
use the hardware, so that a cartridge can use either.

## Showing text

The display controller is an HD44780A00 at 1000h (instructions and
status) and 1001h (data), set up for two lines of 16 characters. The
glass shows its first line, DDRAM 00h--0Fh, as columns 0--15 and its
second, 40h--4Eh, as columns 16--30; the last character of the second
line, 4Fh, is not shown as a character but drives the indicators. The
operating system's routines take a column, 0--30, and turn it into an
address themselves (columns 16 and up add 30h; C3C3h).

Routine 12h shows the character in r92 at column r83 and moves r83 on by
one, but never past 30: a 32nd character overwrites column 30. Routine
17h clears the display by writing 31 spaces with 12h, so r83 ends at 30
while the cursor is put back at column 0. A cartridge that prints after
17h must therefore set r83 itself, and the safe habit is to set it
before every 12h, as Forth74 does from version 2.1.2:

```asm
        lda     @column         ; our own record of where we are
        mov     a,r83
        mov     char,r92
        trap    20              ; 12h: show it
        db      12h
```

Routine 0Ah shows 31 characters from a buffer laid out back to front
(chapter \ref{operating-system-services}); 1Ah moves the cursor to column
r83; 0Eh, 18h and 19h show the cursor steady, blinking, or not at all;
20h sets the controller up from scratch.

**The character set** is the HD44780A00's: ASCII from 20h to 7Dh, except
that 5Ch is a yen sign, 7Eh a right arrow and 7Fh a left arrow;
katakana and symbols from A0h to FFh; and at 00h--07h (and again at
08h--0Fh) eight characters defined in the controller's CGRAM. The
operating system uses character 7 for the indicators (below) and leaves
0--6 blank. A program that prints `\` shows ¥ on a TI-74.

**Writing the controller directly** is possible, as the operating system
does it: wait until bit 7 of the status at 1000h is clear, then store an
instruction at 1000h or a character at 1001h.

```asm
wait:   lda     @1000h          ; busy flag in bit 7
        jn      wait
        mov     %80h+5,a        ; set the address: column 5
        sta     @1000h
wait2:  lda     @1000h
        jn      wait2
        mov     %'A',a
        sta     @1001h          ; the character
```

This is faster than routine 12h and is the way to define characters 0--6
in CGRAM (instruction 40h + 8n, then eight rows of five dots). The
routines do not know about such writes: r83 and the cursor stay where
they were, and 17h, 20h and the line editor will overwrite them.

## The indicators

The indicators are the dots of character 7, the CGRAM glyph that
operating system keeps at DDRAM 4Fh. Routine 00h builds its rows from
four bytes in RAM (C45Fh):

| Byte | Bit 4 | Bit 3 | Bit 2 | Bit 1 | Bit 0 |
|--------|-------|-------|-------|-------|-------|
| 201Dh | | | UCL | LOW | `>` |
| 201Eh | `<` | SHIFT | CTL | FN | I/O |
| 201Fh | | DEG | RAD | GRAD | STAT |
| 2020h | | | | BASIC | CALC |

These bytes are also state, not just lights: bit 2 of 201Dh is the
upper-case lock the keyboard routines obey, `<` and `>` are the line
editor's marks for text beyond the window, I/O is toggled by the
input/output routine at its start and end, and LOW is set at power-on
when the battery is low (INT1's line, chapter \ref{the-machine}). A
cartridge may light what it likes, as asmtrm does when it writes 0Fh to
201Fh to light DEG, RAD, GRAD and STAT together as an error signal, but
it should put the bytes back before it leaves and call 00h.

## Reading keys

Three routines read the keyboard: KEYIN (04h) waits for a key, KSTAT
(13h) looks once, and CHKBRK (1Fh) looks only at BREAK. Their codes are
in the appendix, with the matrix. The line editor (02h) reads keys
through KEYIN.

**How a scan works** (C56Bh). The scan first reads column 7's rows 5--7,
FN, CTL and SHIFT, which are only modifiers. If the key it reported last
is still down, that is a repeat (KSTAT's B = 01h). Otherwise it selects
each column in turn through port E, from column 7 to column 0, and reads
the rows from port A. A key is found when one column shows one row; two
rows at once in a column are ignored, which protects against the
phantom keys a matrix gives when several keys are held. A key found is
checked again after about 9 ms, translated through a table indexed by
8 × column + row + 1 (C759h; C7E7h in CALC mode), and then adjusted for
the modifiers and the upper-case lock.

**What comes out.** In BASIC mode, without the upper-case lock, which
is how the TI-74 starts, a letter key gives a small letter, and SHIFT
gives the capital; SHIFT CLR toggles the lock (and the UCL indicator),
and with it on, both give capitals. SHIFT gives the punctuation on the
number keys (`!` `"` `#` `$` `&` `^`, and DEL and INS on 7 and 8),
`'` on SPACE, `=` on ENTER, `(` and `)` on the up and down arrows. CTL
with a letter gives a control code (CTL A is 01h); CTL with 1 to 9 gives
`|`, `@`, `` ` ``, `~`, `_`, `{`, `}`, `[` and `]`, and CTL / gives `\`. FN with a letter gives A1h
to BAh, which the line editor turns into BASIC keywords. The MODE key
switches to the calculator, whose keys give quite different codes.

**Sleep and the key interrupt.** While KEYIN waits it sleeps in `IDLE`
with INT2 (the timer) and INT3 enabled. INT3 is the TMS70C46's key
interrupt: a key going down wakes the processor at once instead of at
the next tick (MAME does not model it; `tools/ti74sys.py` does, on the
key's edge).

**Reading the matrix directly.** Port E selects the columns only while
P24's bit 5 is clear (it doubles as the external data bus), so the
operating system's two helpers do it with interrupts in mind: F054h
(A = row bits, B = column bits; Z set if none of those keys is down) and
F057h (B = column bits; the rows in A). Each clears P24 bit 5, writes FFh
to P13, selects the columns, reads port A and sets bit 5 again. A game
that wants several keys at once, which the scan will not report, can use
F057h:

```asm
        mov     %80h,b          ; column 7: + - × ÷ . FN CTL SHIFT
        call    @0F057h         ; A = its rows, bit 0 = +, bit 7 = SHIFT
```

## Polling for BREAK

A program that runs for a while should look for BREAK now and then.
CHKBRK costs 0.2 ms and changes nothing, but sees only BREAK; KSTAT
costs 1 ms when no key is down and also returns any other key pressed,
which a program may want to keep for later, as Forth74's `KEY?` does.
Forth74 polls with KSTAT every 256 branches, and takes OFF as BREAK in
a running program.

## The cursor

The cursor is the display controller's own: steady (0Eh) or blinking
(18h) at the address last set, which routine 1Ah sets from r83. The line
editor turns it on while it edits and off when it returns (19h). The
routines that write characters leave it at the column after the last
character written.
