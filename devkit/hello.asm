;=============================================================================
; HELLO and ECHO - a small TI-74 cartridge to start from.
;
;   RUN "HELLO"   shows a line, waits for a key and goes back to BASIC
;   RUN "ECHO"    reads a line with the BASIC line editor and shows it
;                 back to front, then waits for a key and goes back
;
; It shows the parts every cartridge needs and nothing more: the header
; and keyword table the operating system looks for, entry points, OS calls
; through TRAP 20 and TRAP 21, and the way home.  It uses no RAM of its own
; and keeps nothing in registers across an OS call (what must survive one
; goes on the machine stack), so it leaves BASIC's programs alone.  The
; cartridge developer's guide (docs/Forth74-Developers-Guide.pdf) explains
; every line.
;
; Build and try it, from the repository's top folder:
;   python3 tools/tms7asm.py devkit/hello.asm -o build/hello.raw \
;           -s build/hello.json -l build/hello.lst
;   python3 tools/mkcart.py build build/hello.raw build/hello.bin
;   python3 tools/mkcart.py info build/hello.bin
;   python3 tools/tms7emu.py build/hello.bin build/hello.json --entry hello
;=============================================================================

LINE    equ     203Eh           ; the OS line editor's 80 characters, kept
INLEN   equ     80              ;   back to front: position 0 at 208Dh,
                                ;   position 79 here at 203Eh
COLS    equ     31              ; characters on the display

;------------------------------------------------- the cartridge header ---
; The OS checks 4000h-4007h at power-on and walks the keyword table
; backward from the address at 04h when RUN "name" is typed.  The layout is
; that of TI's own cartridges; the guide's chapter 3 says what is known of
; each byte.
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
        db      0C3h,"RC@"      ; 1A: terminator entry (bit 7 of its count
table_pre equ   $-1             ;     byte stops the backward walk)
; Each keyword: its name back to front, the length, the address RUN jumps
; to, a link to the previous keyword, a link to the length byte (always
; FFFCh) and 00C4h (a machine-code keyword).  The search starts at the
; last byte of the last entry and follows the links: an entry's link to
; the previous one counts from the byte before it, and 0000h ends the
; search.  Without the link, keywords before the last one are never found.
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

;----------------------------------------------------------------- start ---
; RUN "name" arrives with BR *addr (bank 2, D00Eh in the ROM): a jump,
; with SP = 03h, interrupts disabled and system ROM bank 2 selected.
; There is nothing to return to: TRAP 21 function 16h goes back to
; BASIC's command loop, as TI's Learn PASCAL does.  First the machine
; stack moves to r32 and up, well below r75, where the operating system
; keeps its own registers.
start   macro
        dint
        mov     %1Fh,b          ; the first push lands in r32
        ldsp
        eint
        endm

;----------------------------------------------------------------- HELLO ---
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

message:
        db      "HELLO FROM A CARTRIDGE",0

;------------------------------------------------------------------ ECHO ---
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

; The line is kept back to front, so going up from 203Eh meets the end
; of the line first: the first non-space there is the last character
; typed, and reading on upward to 208Dh gives the line back to front.
e_len:  clr     b
e_ls:   inc     b               ; B = 1..80 -> LINE-1+B = 203Eh..208Dh
        cmp     %INLEN+1,b
        jz      e_quit          ; all spaces: nothing typed
        lda     @LINE-1(b)
        cmp     %' ',a
        jz      e_ls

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
e_wait: trap    20              ; OS 04h: wait for a key
        db      04h
        mov     r92,a
        cmp     %0E6h,a         ; OFF (or nine minutes without a key)
        jz      e_off
        trap    21              ; back to BASIC
        db      16h

rom_end:
        end
