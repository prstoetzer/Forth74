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

INBUF   equ     203Eh           ; the OS line editor's buffer, 80 characters
INLEN   equ     80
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
; Each keyword: its name reversed, the length, the address to call, then
; 0000h, FFFCh (the walk's link back to the length byte) and 00C4h (a
; machine-code keyword).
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

;----------------------------------------------------------------- start ---
; The keyword dispatcher arrives with CALL *addr.  We never return that
; way: TRAP 21 function 16h goes back to BASIC's command loop, as TI's
; Learn PASCAL does.  First the machine stack moves to r32 and up, well
; below r75, where the operating system keeps its own registers.
start   macro
        dint
        mov     %1Fh,b          ; the first push lands in r32
        ldsp
        eint
        endm

;----------------------------------------------------------------- HELLO ---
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

message:
        db      "HELLO FROM A CARTRIDGE",0

;------------------------------------------------------------------ ECHO ---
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
e_wait: trap    20              ; OS 04h: wait for a key
        db      04h
        trap    21              ; back to BASIC
        db      16h

rom_end:
        end
