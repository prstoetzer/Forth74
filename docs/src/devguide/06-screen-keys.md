# Display and keyboard {#display-and-keyboard}

The TI-74's display holds one line of 31 characters, and nothing
scrolls. A program that shows more than a line has to decide what
happens to each line when the next comes: BASIC holds each line of
`PRINT` output for a moment, or until a key is pressed, and then clears
the display for the next. Forth74 does the same, and so can any
cartridge. This chapter puts the routines of chapter
\ref{operating-system-services} together into the pieces most cartridges
need.

## Showing text

Routine 17h clears the display and puts the cursor column, r83, at 0;
routine 12h shows the character in r92 at column r83 and moves r83 on.
Showing a line is a loop of 12h calls:

```asm
        trap    20              ; clear, column 0
        db      17h
next:   mov     r83,b           ; the column is also the index
        lda     @message(b)
        jz      done            ; a 0 byte ends the text
        mov     a,r92
        trap    20              ; show it, r83 + 1
        db      12h
        jmp     next
```

The sample cartridge's `HELLO` is exactly this. It uses r83 as its index
because the operating system keeps r83 up to date and nothing else
survives the call for certain. Columns run from 0 to 30; writing at 31
or beyond is a mistake, which the emulator reports. To start at another
column, put it in r83 and call 1Ah, which moves the cursor there.

A program that writes a stream of text, such as Forth's `EMIT`, keeps
its own column count and, when the line is full or a carriage return
comes, holds the line and clears the display:

```asm
emit:   ...                     ; A = the character
        cmp     %0Dh,a          ; a carriage return ends the line
        jz      newline
        (column < 31?)          ; no room: hold, then clear
        mov     a,r92
        trap    20
        db      12h
        (column + 1)
newline:
        (hold the line: count keyboard polls, or wait for a key)
        trap    20
        db      17h
        (column := 0)
```

Forth74's `hal_emit` in `src/hal.asm` is this routine in full. Its "hold"
polls the keyboard with routine 13h a set number of times (`DWELL`, 400
polls, taken to be about a second), stops early if a key is pressed, and
remembers a BREAK for the program to act on; `DWELL` -1 waits for a key
with routine 04h instead.

## Reading keys

**Waiting for a key.** Routine 04h waits for a key and returns its code in
r92. The display stays as it is meanwhile. The codes are in chapter
\ref{operating-system-services}.

**Looking for a key without waiting.** Routine 13h returns at once. After
it, B = 0 means a key has just been pressed, and its code is in r92; any
other value means no new key (as asmtrm has it; see chapter
\ref{operating-system-services} for the other reading). A key is
reported once, when it goes down. A program that looks only now and then
can therefore miss a key pressed and released in between; one that must
not miss keys has to look often, or wait with 04h.

**Watching for BREAK.** A long computation should call 13h now and then
and stop when the key is BREAK (E6h or E7h). Forth74 does it once in
every 256 of the program's branches (the jumps of its loops and
conditionals), often enough to answer at once and seldom enough to cost
nothing noticeable; a key other than BREAK seen at that moment is kept
for the program's next `KEY`, so that typing ahead is not lost.

**Reading a line.** Routine 02h is BASIC's line editor, called once per
key until ENTER or BREAK (chapter \ref{operating-system-services}). The
sample cartridge's `ECHO` shows the whole of it: blank the buffer, clear
the display, set up r82, r83 and r76, and loop. When the editor
returns ENTER, the line is in the 80 bytes at 203Eh, padded with spaces.

A program that has just shown something, and now wants a line typed,
can leave its output up until the first key and then start the editor
with that key in place, as the TI-74's own prompt does. Forth74 waits
with 04h; if the key is a printable character, it blanks the buffer,
clears the display, puts the character at 203Eh, shows it at column 0,
sets r83 to 1, and only then enters the editor loop. Without this, the
first key would be lost or would only clear the display.

## The indicators

The indicators are the 16th character of the display's second line (MAME),
drawn by the operating system from the byte at 201Fh and others it keeps.
A cartridge can turn the four indicators DEG, RAD, GRAD and STAT on and
off by changing bits 0 to 3 of 201Fh and calling routine 00h, as asmtrm does to
signal an error. Saving the byte first and restoring it before leaving
keeps BASIC's own indicators right. The other indicators, and the bits
that drive them, have not been worked out.

## The cursor

Routines 18h and 19h show and hide the cursor, and 1Ah moves it to
column r83 (asmtrm, TI). The line editor manages the cursor itself while
it runs.
