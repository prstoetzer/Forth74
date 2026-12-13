# A first cartridge {#a-first-cartridge}

`devkit/hello.asm` is a complete cartridge in about 180 bytes, with two
keywords. `RUN "HELLO"` shows a line, waits for a key and goes back to
BASIC:

```{=latex}
\begin{center}
\includegraphics[width=4.8in]{lcd-devguide-hello.pdf}
\end{center}
```

`RUN "ECHO"` reads a line with BASIC's line editor and shows it back to
front. Between them they use everything a cartridge needs: the header,
a keyword table with two entries, entry, the display, the keyboard, the
line editor and the way home. They use no RAM, so BASIC's programs are
untouched, and they keep nothing in registers across an operating system
call, so they do not depend on which registers the operating system
uses. This chapter builds the cartridge, runs it, and goes through it.
The whole source is at the end.

## Building it

From the repository's top folder:

```text
$ python3 tools/tms7asm.py devkit/hello.asm -o build/hello.raw \
          -s build/hello.json -l build/hello.lst
build/hello.raw: 178 bytes (4000-40B1)
$ python3 tools/mkcart.py build build/hello.raw build/hello.bin
wrote build/hello.bin: 178 bytes used of 32768, CRC ED80
$ python3 tools/mkcart.py info build/hello.bin
build/hello.bin: 32768 bytes
  type 00  flags 1E  keyword table end 4038  used-ROM end 40B2
  entry BR @4039
  keyword HELLO    -> 4039
  keyword ECHO     -> 4068
  CRC stored ED80 computed ED80 OK
```

`build/hello.bin` is the 32 KB image to burn. `build/hello.lst` shows the
bytes of every line, and `build/hello.json` holds the symbols, which the
emulator uses to find the entry points.

## Running it

In the emulator, with a file of keys to type:

```text
$ printf 'x' > keys.txt
$ python3 tools/tms7emu.py build/hello.bin build/hello.json \
          --entry hello --input keys.txt --files work
HELLO FROM A CARTRIDGE [key]
-- stopped: BYE; 1952 cycles; max SP at OS calls r31; max SP r98
$ printf 'Hello, TI-74!\nx' > keys.txt
$ python3 tools/tms7emu.py build/hello.bin build/hello.json \
          --entry echo --input keys.txt --files work
> Hello, TI-74!
!47-IT ,olleH [key]
-- stopped: BYE; 5004 cycles; max SP at OS calls r32; max SP r98
```

`[key]` marks a line left up while the program waited for a key, and
`>` a line typed into the editor. `BYE` means the program left through
routine 16h. "max SP r98" is the stack the operating system had when it
called the cartridge; the cartridge's own stack never went above r32 at
an operating system call. On a TI-74, burn the image and type
`RUN "HELLO"` or `RUN "ECHO"` at the BASIC prompt.

## The header and the table

```asm
        org     4000h
        db      0A5h,5Ah        ; 00: signature
        db      00h             ; 02: cartridge type (not read at power-on)
        db      1Eh             ; 03: flags: bit 7 clear, no auto-start
        dw      table_end       ; 04: last byte of the keyword table
        dw      4000h+0Fh       ; 06: end of the three-word vector block
        dw      rom_end         ; 08: first unused ROM byte
        dw      4000h+10h       ; 0A: vector 3
        dw      4000h+13h       ; 0C: vector 2
        dw      table_pre       ; 0E: vector 1: byte before the first keyword
        db      00h,0F7h,18h,00h ; 10: as on TI's cartridges
        br      @hello          ; 14: entry vector
        db      00h,00h,01h     ; 17: table preamble
        db      0C3h,"RC@"      ; 1A: terminator entry
table_pre equ   $-1
```

This is the header of chapter \ref{the-cartridge-image}, with three
addresses filled in by the assembler: `table_end`, the last byte of the
keyword table, which the search starts from; `table_pre`, the byte before
the first keyword, which is the last byte of the terminator; and
`rom_end`, the end of the code. The flags are 1Eh, so nothing starts at
power-on. The branch at 14h goes to `hello`, as on TI's cartridges it
goes to their main entry.

The two keywords follow, each with its name reversed, its length, its
address, and the three words that end every machine-code keyword:

```asm
        db      "OHCE",4        ; ECHO
        dw      echo
        db      00h,00h
        db      0FFh,0FCh
        db      00h,0C4h
        db      "OLLEH",5       ; HELLO
        dw      hello
        db      00h,00h
        db      0FFh,0FCh
        db      00h,0C4h
table_end equ   $-1
```

Another keyword is another six lines in the same pattern, anywhere
between `table_pre` and `table_end`.

## Entry

Both keywords start the same way, written as a macro:

```asm
start   macro
        dint
        mov     %1Fh,b          ; the first push lands in r32
        ldsp
        eint
        endm
```

The dispatcher arrives with its return address on its own stack, high in
the operating system's registers. The cartridge never returns there, so
it simply moves the stack down to r32, out of the operating system's way
(chapter \ref{entry-running-and-exit}).

## HELLO

```asm
hello:  start
        trap    20              ; OS 17h: clear the display, cursor (r83)
        db      17h             ;   to column 0
h_next: mov     r83,b           ; the cursor column is also how far we are
        lda     @message(b)
        jz      h_wait          ; a zero byte ends the message
        mov     a,r92           ; OS 12h: show the character in r92 at
        trap    20              ;   the cursor, and move the cursor on
        db      12h
        jmp     h_next
h_wait: trap    20              ; OS 04h: wait for a key (its code comes
        db      04h             ;   back in r92)
        trap    21              ; OS 16h, as a jump: back to BASIC
        db      16h
```

The loop needs an index into the message, and an index kept in a
register might not survive routine 12h. But 12h itself keeps the cursor
column in r83 and adds one to it each time, so r83 is the index: the
character for column 0 is `message+0`, for column 1 `message+1`, and so
on. `LDA @message(B)` reads the byte at `message` plus B. The message
ends with a 0, which `JZ` catches, since `LDA` sets the Z flag.

## ECHO

ECHO first sets up the line editor and lets it handle keys until ENTER
or BREAK:

```asm
echo:   start
        trap    20              ; OS 0Bh: fill the input buffer with spaces
        db      0Bh
        trap    20              ; OS 17h: clear the display
        db      17h
        clr     r82             ; the editor's state: cursor at the start,
        clr     r83             ;   and its flags as Learn PASCAL sets them
        and     %7Fh,r76
        or      %08h,r76
e_key:  trap    20              ; OS 02h: let the editor handle one key;
        db      02h             ;   the key comes back in r92
        mov     r92,a
        cmp     %0Dh,a          ; ENTER ends the line
        jz      e_len
        cmp     %0E6h,a         ; BREAK gives up (E6h or E7h: the sources
        jz      e_quit          ;   disagree, so take both)
        cmp     %0E7h,a
        jnz     e_key           ; any other key: on with the editing
e_quit: trap    21
        db      16h
```

Each call of routine 02h reads one key and does what the editor does
with it: a character goes into the buffer at 203Eh and onto the display,
an arrow moves the cursor, and so on. The program only looks at the key
that came back, to see whether the line is finished.

Then it finds the length of the line, the last character that is not a
space in the 80-byte buffer, and shows the characters from there back to
the first:

```asm
e_len:  mov     %INLEN,b        ; the length: up to the last non-space
e_ls:   lda     @INBUF-1(b)
        cmp     %' ',a
        jnz     e_show
        djnz    b,e_ls
        jmp     e_quit          ; nothing typed

e_show: push    b               ; keep the length on the stack: the OS may
        trap    20              ;   change A, B and r2-r31 (17h: clear the
        db      17h             ;   display, cursor to column 0)
        pop     b
e_put:  lda     @INBUF-1(b)     ; the characters from the last one back
        mov     a,r92
        push    b
        trap    20              ; OS 12h: show it, cursor + 1
        db      12h
        pop     b
        cmp     %COLS,r83       ; stop when the display is full
        jhs     e_wait
        djnz    b,e_put
```

Here the program needs a count that survives routine 12h, and r83 will
not do, since it counts up while the index counts down. So the count goes
on the stack around each call: `PUSH B` before, `POP B` after. The
operating system's pushes all land above it and are gone again when the
call returns. `DJNZ B` counts down to the first character, and the
comparison with 31 stops at the edge of the display: after
`CMP %COLS,R83`, the carry is set when r83 is 31 or more, and `JHS` (jump
if higher or same) is the jump on carry.

## Making it your own

A larger cartridge grows from here in a few directions:

- **More keywords:** add entries to the table, each with its own entry
  point.
- **RAM:** to keep data, take it from 2200h up, and say that BASIC needs
  `NEW ALL` afterwards; or check it on each entry, as Forth74 does, if it
  is to last from one run to the next (chapter
  \ref{entry-running-and-exit}).
- **Files and devices:** build a PAB and call F045h (chapter
  \ref{files-and-devices}).
- **Longer computations:** look at the keyboard with routine 13h now and
  then, and stop on BREAK (chapter \ref{display-and-keyboard}).
- **Tests:** `tests/t_devkit.py` builds this cartridge and runs both
  keywords in the emulator, checking what the display shows and that no
  rule was broken. A copy of it is a good start for testing a cartridge
  of your own.

## The whole source

<!--ASMFILE:devkit/hello.asm-->
