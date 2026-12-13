# A first cartridge {#a-first-cartridge}

`devkit/hello.asm` is a complete cartridge in about 200 bytes, with two
keywords. `RUN "HELLO"` shows a line, waits for a key and goes back to
BASIC:

```{=latex}
\begin{center}
\includegraphics[width=4.8in]{lcd-devguide-hello.pdf}
\end{center}
```

`RUN "ECHO"` reads a line with BASIC's line editor and shows it back to
front. Between them they use everything a cartridge needs: the header,
a keyword table with two linked entries, entry, the display, the
keyboard, the line editor, the way home and the OFF key. They use no RAM,
so BASIC's programs are untouched, and they keep nothing in registers
across an operating system call, so they do not depend on which
registers the operating system uses. This chapter builds the cartridge,
runs it, and goes through it. The whole source is at the end.

## Building it

From the repository's top folder:

```text
$ python3 tools/tms7asm.py devkit/hello.asm -o build/hello.raw \
          -s build/hello.json -l build/hello.lst
build/hello.raw: 204 bytes (4000-40CB)
$ python3 tools/mkcart.py build build/hello.raw build/hello.bin
wrote build/hello.bin: 204 bytes used of 32768, CRC A201
$ python3 tools/mkcart.py info build/hello.bin
build/hello.bin: 32768 bytes
  type 00  flags 1E  keyword table end 4038  used-ROM end 40CC
  entry BR @4039
  keyword HELLO    -> 4039
  keyword ECHO     -> 4070
  CRC stored A201 computed A201 OK
```

`build/hello.bin` is the 32 KB image to burn. `build/hello.lst` shows the
bytes of every line, and `build/hello.json` holds the symbols, which the
model emulator uses to find the entry points. `mkcart.py info` follows
the keyword table link by link, as `RUN` does, so a keyword it does not
list cannot be run.

## Running it

Under TI's own ROMs, if you have copies of them, `tools/ti74sys.py`
boots an emulated TI-74, types `RUN "HELLO"` at the BASIC prompt and
then the keys given:

```text
$ export TI74_ROMS=/path/to/your/roms
$ python3 tools/ti74sys.py --cart build/hello.bin --run HELLO --keys x
HELLO FROM A CARTRIDGE [key]
-- stopped: BYE; 0.53 s of TI-74 time; ROMs: ...
$ python3 tools/ti74sys.py --cart build/hello.bin --run ECHO \
          --keys 'Hello, TI-74!\nx'
> Hello, TI-74!
!47-IT ,olleH [key]
-- stopped: BYE; 0.87 s of TI-74 time; ROMs: ...
```

`[key]` marks a line left up while the program waited for a key, and
`>` a line typed into the editor. `BYE` means the program left through
routine 16h. Without the ROMs, the model emulator enters the cartridge
directly and stands in for the operating system:

```text
$ printf 'x' > keys.txt
$ python3 tools/tms7emu.py build/hello.bin build/hello.json \
          --entry hello --input keys.txt --files work
HELLO FROM A CARTRIDGE [key]
-- stopped: BYE; 1979 cycles; max SP at OS calls r31; max SP r31
```

On a TI-74, burn the image and type `RUN "HELLO"` or `RUN "ECHO"` at the
BASIC prompt; `emulator/ti74emu.py --cart build/hello.bin` does the same
in a window.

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
        db      0C3h,"RC@"      ; 1A: as on TI's cartridges
table_pre equ   $-1
```

This is the header of chapter \ref{the-cartridge-image}, with three
addresses filled in by the assembler: `table_end`, the last byte of the
keyword table, where `RUN`'s search starts; `table_pre`, the byte before
the first keyword; and `rom_end`, the end of the code. The flags are
1Eh: nothing starts at power-on, and the cartridge is read at TI's own
speed.

The two keywords follow, each with its name back to front, its length,
its address, a link back to the keyword before it, the link FFFCh to its
own length byte, and the kind C4h:

```asm
        db      "OHCE",4        ; ECHO
        dw      echo
        dw      0000h           ; the first keyword: the search ends here
        dw      0FFFCh
        db      00h,0C4h
echo_end equ    $-1
        db      "OLLEH",5       ; HELLO
        dw      hello
        dw      echo_end-$+1    ; back to ECHO's last byte
        dw      0FFFCh
        db      00h,0C4h
table_end equ   $-1
```

The search starts at `table_end`, in HELLO's entry, and follows HELLO's
link to `echo_end`; ECHO's link is 0, which ends it. Another keyword is
another six lines after HELLO's, with a link back to `table_end`'s old
place, and `table_end` moved to its end.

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

`RUN` jumps to the keyword's address with SP at 03h and interrupts off,
and there is nothing to return to. The macro moves the stack to r32, out
of the way of the operating system's registers and of the code it copies
to r58--r70 (chapter \ref{entry-running-and-exit}).

## HELLO

```asm
hello:  start
        trap    20              ; OS 17h: clear the display.  It does this
        db      17h             ;   by writing 31 spaces, so r83 ends at
        clr     r83             ;   30: put it back to column 0
h_next: mov     r83,b           ; the cursor column is also how far we are
        lda     @message(b)
        jz      h_wait          ; a zero byte ends the message
        mov     a,r92           ; OS 12h: show the character in r92 at
        trap    20              ;   the cursor, and move the cursor on
        db      12h
        jmp     h_next
h_wait: trap    20              ; OS 04h: wait for a key (its code comes
        db      04h             ;   back in r92)
        mov     r92,a
        cmp     %0E6h,a         ; OFF, or no key for nine minutes: KEYIN
        jz      e_off           ;   then reports OFF, and we switch off
        trap    21              ; OS 16h, as a jump: back to BASIC
        db      16h
```

Routine 17h clears the display with 31 calls of routine 12h, so it
leaves r83 at 30; the program puts it back to 0. After that, routine 12h
keeps the column in r83 and adds one each time, so r83 is also the index
into the message: `LDA @message(B)` reads the byte at `message` plus B.
The message ends with a 0, which `JZ` catches, since `LDA` sets the Z
flag.

The key that ends the wait is looked at once: E6h is the OFF key, or
KEYIN giving up after about nine minutes without one, and the TI-74 must
then switch off (routine 1Dh, at `e_off`) or it would stay on until its
batteries ran down.

## ECHO

ECHO first sets up the line editor and lets it run:

```asm
echo:   start
        trap    20              ; OS 0Bh: fill the line with spaces
        db      0Bh
        trap    20              ; OS 17h: clear the display
        db      17h
        clr     r82             ; the editor's state: line shown from its
        clr     r83             ;   start, cursor at column 0, and its
        and     %7Fh,r76        ;   flags as Learn PASCAL sets them
        or      %08h,r76
e_key:  trap    20              ; OS 02h: the editor takes keys until one
        db      02h             ;   it does not handle, which comes back
        mov     r92,a           ;   in r92
        cmp     %0Dh,a          ; ENTER ends the line
        jz      e_len
        cmp     %0E7h,a         ; BREAK gives up (the editor leaves the
        jz      e_quit          ;   line as it was)
        cmp     %0E6h,a         ; OFF: switch off, as BASIC does
        jz      e_off
        jmp     e_key           ; any other key: on with the editing
e_off:  trap    21              ; OS 1Dh, as a jump: switch off
        db      1Dh
e_quit: trap    21
        db      16h
```

Routine 02h handles the typing, the arrows, DEL and INS itself, and
returns only for a key it leaves to its caller: ENTER, BREAK, OFF, the
up and down arrows and a few others. Calling it again carries on with the
same line.

The editor keeps the line back to front: position 0 at 208Dh, position 79
at 203Eh. Going up from 203Eh therefore meets the end of the line first:

```asm
e_len:  clr     b
e_ls:   inc     b               ; B = 1..80 -> LINE-1+B = 203Eh..208Dh
        cmp     %INLEN+1,b
        jz      e_quit          ; all spaces: nothing typed
        lda     @LINE-1(b)
        cmp     %' ',a
        jz      e_ls
```

The first character that is not a space is the last one typed, and the
bytes from there up to 208Dh are the line back to front, which is what
ECHO shows:

```asm
e_show: push    b               ; keep B on the stack: the OS may change
        trap    20              ;   A, B, r2, r3 and its own registers
        db      17h             ;   (17h: clear the display)
        clr     r83             ; column 0 (17h leaves r83 at 30)
        pop     b
e_put:  mov     r83,a           ; remember the column: 30 is the last one
        push    a
        lda     @LINE-1(b)
        mov     a,r92
        push    b
        trap    20              ; OS 12h: show r92 at column r83 and move
        db      12h             ;   r83 on (it stops at 30)
        pop     b
        pop     a
        cmp     %COLS-1,a       ; the display is full
        jz      e_wait
        inc     b
        cmp     %INLEN+1,b      ; position 0 shown: done
        jnz     e_put
```

The index must survive routine 12h, so it goes on the stack around each
call; the operating system's pushes all land above it and are gone when
the call returns. Routine 12h never moves r83 past 30, so the program
remembers the column it wrote at and stops after column 30.

## Making it your own

A larger cartridge grows from here in a few directions:

- **More keywords:** add entries to the table, each linked to the one
  before, each with its own entry point.
- **RAM:** to keep data, take it from 2200h up, and set BASIC's memory up
  empty with routine 0Fh before leaving; check it on each entry if it is
  to last from one run to the next, as Forth74 does (chapter
  \ref{entry-running-and-exit}).
- **Files and devices:** build a PAB and call F045h (chapter
  \ref{files-and-devices}).
- **Longer computations:** look for BREAK with routine 1Fh or 13h now and
  then (chapter \ref{display-and-keyboard}).
- **Tests:** `tests/t_devkit.py` builds this cartridge and runs both
  keywords under the model and, when the ROMs are at hand, under TI's own
  operating system, checking what the display shows. A copy of it is a
  good start for testing a cartridge of your own.

## The whole source

<!--ASMFILE:devkit/hello.asm-->
