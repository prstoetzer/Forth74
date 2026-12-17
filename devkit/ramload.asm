; RAMLOAD - a cartridge image from a drive into RAM in the cartridge slot:
; 32 KB of RAM at 4000h-BFFFh, such as a Soigeneris COMBO's.  It needs no
; cartridge: it is a program in machine code that BASIC loads and starts,
;   RUN "100.RAMLOAD"
; made on a computer by tools/ramcart.py prog, which adds the table of the
; addresses that BASIC's OLD adjusts for where the program lands, at the
; top of RAM.  So everything here is assembled from 0, and no instruction
; may take hi() or lo() of an address in the program.
; The line editor holds "Load 100.FORTH74": the last word is the file,
; which ENTER loads and BREAK leaves alone.  RAMLOAD checks that the slot
; holds 32 KB of RAM that takes writes, reads the file into 4000h-BFFFh,
; reading back each byte, and checks the CRC in the image's last two bytes
; against what the slot holds.  The file is hexadecimal text as Forth74's
; BSAVE writes it: two digits a byte, blanks and ends of lines anywhere.
; Only then does it write the signature, A5h 5Ah at 4000h: until then the
; TI-74 finds no cartridge.  Once the slot has changed, RAMLOAD ends by
; switching the TI-74 off, since the TI-74 looks at its cartridge only when
; it is switched on; before that, an error or BREAK leaves for BASIC's
; prompt with the slot as it was.
SPECMAX equ     40              ; the file spec's characters, at most
BUFLEN  equ     128             ; a record, as Forth74 asks for
BUFTOP  equ     code-1          ; the record buffer, byte i at BUFTOP-i,
PABTOP  equ     BUFTOP-132      ;   the PAB and room for r4-r25 meanwhile:
SAVE    equ     PABTOP-13-22    ;   free RAM below the program
LINE    equ     208Dh           ; the line editor's first position, 208Dh
TOPMEM  equ     2000h           ;   down to 203Eh; the top of BASIC's memory
FFLAGS  equ     2024h           ; the operating system's open-file flags
EXEC    equ     0F045h          ; the input/output routine (the PAB)
ADH     regdef  4               ; the slot address of the next byte
AD      regdef  5
CH      regdef  6               ; the CRC being worked out
CL      regdef  7
S0      regdef  8               ; the image's first two bytes, kept back
S1      regdef  9
PH      regdef  10              ; the next character in the buffer
P       regdef  11
CNT     regdef  12              ; characters left in the buffer
PHASE   regdef  13              ; 0 until the slot has changed, then 1
DEV     regdef  14              ; the device number
NLEN    regdef  15              ; the name's length
NPH     regdef  16              ; its first character
NP      regdef  17
XH      regdef  18              ; pointers for the display and copying
X       regdef  19
YH      regdef  20
Y       regdef  21
T1      regdef  22
T2      regdef  23
FOPEN   regdef  24              ; 1 while the file is open
NUM     regdef  25              ; a status to show after a message

        org     0
code:
start:  dint                    ; RUN comes with SP = 03h and interrupts
        mov     %1Fh,b          ;   off: the machine stack goes to r32 up,
        ldsp                    ;   below the operating system's r75
        eint
        clr     PHASE
        clr     FOPEN
        lda     @TOPMEM         ; BASIC's memory must end at 3FFFh: CALL
        cmp     %3Fh,a          ;   ADDMEM puts its top, and this program,
        jnz     e_added         ;   in the slot
        lda     @TOPMEM+1
        cmp     %0FFh,a
        jnz     e_added
; The line editor's line: "Load " and the spec last loaded.
        call    @ossave
        trap    20              ; CLRINP: the line all spaces
        db      0Bh
        call    @osrest
        movd    %LINE,Y
        movd    %t_load,X
ed1:    lda     *X
        jz      ed2
        sta     *Y
        incd    X
        decd    Y
        jmp     ed1
ed2:    movd    %spec+1,X
        lda     @spec
        mov     a,T1
        jz      ed4
ed3:    lda     *X
        sta     *Y
        incd    X
        decd    Y
        djnz    T1,ed3
ed4:    mov     %8Dh,a          ; the characters on the line: the cursor
        sub     Y,a             ;   goes after them, the line shown from
        clr     r82             ;   its start, or as far as fits
        cmp     %31,a
        jl      ed5
        sub     %30,a
        mov     a,r82
        mov     %30,a
ed5:    mov     a,r83
        and     %7Fh,r76        ; the editor's flags as Learn PASCAL has
        or      %08h,r76        ;   them
        call    @ossave
        trap    20              ; the display cleared
        db      17h
        call    @osrest
        movd    %LINE,r89       ; the line, from position r82 on
        sub     r82,r89
        sbb     %0,r88
        call    @ossave
        trap    20              ; DSPBUF: 31 characters from r88:r89 down
        db      0Ah
        trap    20              ; SETCRS: the cursor to column r83
        db      1Ah
        call    @osrest
ed6:    call    @ossave
        trap    20              ; LINEIN: keys until one it does not take
        db      02h
        call    @osrest
        mov     r92,a
        cmp     %0Dh,a          ; ENTER
        jz      ed7
        cmp     %0E7h,a         ; BREAK
        jz      basic
        cmp     %0E6h,a         ; OFF
        jz      off
        jmp     ed6
; The last word on the line is the spec: up from position 79 to the last
; character typed, then on to the space before it, or position 0.
ed7:    movd    %LINE-79,X
        mov     %79,T1          ; the position X is at
ed8:    lda     *X
        cmp     %' ',a
        jnz     ed9
        mov     T1,a
        jz      e_name          ; nothing on the line
        dec     T1
        incd    X
        jmp     ed8
ed9:    mov     %1,T2           ; the spec's length
ed10:   mov     T1,a
        jz      ed12            ; position 0: X is on the first character
        incd    X
        lda     *X
        cmp     %' ',a
        jz      ed11
        dec     T1
        inc     T2
        jmp     ed10
ed11:   decd    X               ; back from the space to the first character
ed12:   cmp     %SPECMAX+1,T2
        jhs     e_name
        mov     T2,a
        sta     @spec
        movd    %spec+1,Y
ed13:   lda     *X
        sta     *Y
        decd    X
        incd    Y
        djnz    T2,ed13
; The spec: the device number, a point and the name.
        movd    %spec+1,X
        lda     @spec
        mov     a,T1            ; characters left
        clr     DEV
sp1:    mov     T1,a
        jz      e_name          ; no point
        dec     T1
        lda     *X
        incd    X
        cmp     %'.',a
        jz      sp2
        sub     %'0',a
        cmp     %10,a
        jhs     e_name
        mov     a,T2
        mpy     %10,DEV
        jnz     e_name          ; more than 255
        add     T2,b
        jc      e_name
        mov     b,DEV
        jmp     sp1
sp2:    mov     DEV,a
        jz      e_name
        mov     T1,a
        jz      e_name          ; no name
        mov     a,NLEN
        movd    X,NP
; Each 8 KB of the slot takes a mark at its first byte that none of the
; others overwrites (TI's 8 KB RAM cartridge is seen four times over, and
; a ROM or a flash chip takes none); then the four bytes are put back.
        lda     @4000h
        push    a
        lda     @6000h
        push    a
        lda     @8000h
        push    a
        lda     @0A000h
        push    a
        mov     %40h,a
        sta     @4000h
        mov     %60h,a
        sta     @6000h
        mov     %80h,a
        sta     @8000h
        mov     %0A0h,a
        sta     @0A000h
        clr     T1
        cmpa    @0A000h
        jz      g1
        inc     T1
g1:     mov     %80h,a
        cmpa    @8000h
        jz      g2
        inc     T1
g2:     mov     %60h,a
        cmpa    @6000h
        jz      g3
        inc     T1
g3:     mov     %40h,a
        cmpa    @4000h
        jz      g4
        inc     T1
g4:     pop     a
        sta     @0A000h
        pop     a
        sta     @8000h
        pop     a
        sta     @6000h
        pop     a
        sta     @4000h
        mov     T1,a
        jnz     e_noslot
; The file, and its first two bytes, which must be the signature.
        call    @fopen
        jnz     e_io
        call    @getbyte
        mov     a,S0
        call    @getbyte
        mov     a,S1
        cmp     %5Ah,a
        jnz     e_notcart
        mov     S0,a
        cmp     %0A5h,a
        jnz     e_notcart
; From here on the slot changes, and the end is OFF.
        inc     PHASE
        clr     a
        sta     @4000h          ; no signature until the end
        call    @cls
        movd    %t_loading,X    ; Loading:  0K of 32K
        call    @puts
        movd    %4002h,AD
ld1:    call    @getbyte
        sta     *AD
        cmpa    *AD             ; read back
        jnz     e_slot
        incd    AD
        mov     AD,a            ; every 1 KB, the count goes up
        jnz     ld2
        btjo    %3,ADH,ld2
        call    @kbytes
ld2:    cmp     %0C0h,ADH
        jnz     ld1
        call    @fclose
; The CRC of what the slot holds, with the signature still to come.
        call    @cls
        movd    %t_check,X
        call    @puts
        clr     CH
        clr     CL
        mov     S0,a
        call    @crc
        mov     S1,a
        call    @crc
        movd    %4002h,AD
ck1:    lda     *AD
        call    @crc
        incd    AD
        cmp     %0FEh,AD
        jnz     ck1
        cmp     %0BFh,ADH
        jnz     ck1
        lda     @0BFFEh
        cmp     CH,a
        jnz     e_crc
        lda     @0BFFFh
        cmp     CL,a
        jnz     e_crc
; The signature, last.
        movd    %4001h,AD
        mov     S1,a
        sta     *AD
        cmpa    *AD
        jnz     e_slot
        movd    %4000h,AD
        mov     S0,a
        sta     *AD
        cmpa    *AD
        jnz     e_slot
        movd    %t_done,X       ; Loaded: a key switches off
        call    @cls
        call    @puts
        call    @getkey
off:    trap    21              ; switch off, as the OFF key does
        db      1Dh

; ------------------------------------------------------------ errors
e_added: movd   %t_added,X
        jmp     fail
e_name: movd    %t_name,X
        jmp     fail
e_noslot: movd  %t_noslot,X
        jmp     fail
e_notcart: movd %t_notcart,X
        jmp     fail
e_char: movd    %t_char,X
        jmp     fail
e_short: movd   %t_short,X
        jmp     fail
e_crc:  movd    %t_crc,X
        jmp     fail
e_break: movd   %t_break,X
fail:   clr     NUM
        jmp     f1
e_io:   mov     a,NUM           ; I/O error n
        movd    %t_io,X
f1:     mov     %1Fh,b          ; the stack as at the start, wherever the
        ldsp                    ;   error came from
        call    @fclose
        call    @cls
        call    @puts
        mov     NUM,a
        jz      f2
        call    @putdec
f2:     call    @getkey
        mov     PHASE,a
        jnz     off
basic:  trap    21              ; BASIC's command loop
        db      16h
e_slot: mov     %1Fh,b          ; Slot error at 5A3C
        ldsp
        call    @fclose
        call    @cls
        movd    %t_slot,X
        call    @puts
        mov     ADH,a
        call    @puthex
        mov     AD,a
        call    @puthex
        jmp     f2

; ------------------------------------------------------- the display
; Each call of the operating system keeps r4-r25 in RAM meanwhile, as
; Forth74 does: what the routines change is measured, not promised.
cls:    call    @ossave         ; clear the display; it leaves r83 at 30
        trap    20
        db      17h
        call    @osrest
        clr     r83
        rets
puts:   lda     *X              ; the text at X, up to a zero byte
        jz      ps1
        call    @putc
        incd    X
        jmp     puts
ps1:    rets
putc:   mov     a,r92           ; A at column r83, then r83 + 1
        call    @ossave
        trap    20
        db      12h
        jmp     osrest
putdec: clr     T2              ; A in decimal
pd1:    cmp     %10,a
        jl      pd2
        sub     %10,a
        inc     T2
        jmp     pd1
pd2:    push    a
        mov     T2,a
        jz      pd3
        call    @putdec
pd3:    pop     a
        add     %'0',a
        jmp     putc
puthex: push    a               ; A as two hexadecimal digits
        swap    a
        call    @hexdig
        pop     a
hexdig: and     %15,a
        cmp     %10,a
        jl      hd1
        add     %7,a
hd1:    add     %'0',a
        jmp     putc
kbytes: mov     %9,r83          ; the kilobytes loaded, at column 9
        mov     ADH,a
        sub     %40h,a
        rr      a
        rr      a
        and     %3Fh,a
        cmp     %10,a
        jhs     kb1
        push    a
        mov     %' ',a
        call    @putc
        pop     a
kb1:    jmp     putdec
getkey: call    @ossave         ; KEYIN: the key's code in r92
        trap    20
        db      04h
        call    @osrest
        mov     r92,a
        cmp     %0E6h,a         ; OFF, or nine minutes without a key
        jz      off
        rets

; -------------------------------------------------------- the file
; The PAB is TI's, read downward from PABTOP: the device, the command,
; the logical unit (1), the record number, the buffer's length, the data's
; length, the status and the buffer's address, low bytes first.
fopen:  mov     %13,b           ; a clean PAB
        clr     a
fo1:    sta     @PABTOP-13(b)
        djnz    b,fo1
        mov     DEV,a
        sta     @PABTOP
        mov     %1,a
        sta     @PABTOP-2
        mov     %BUFLEN,a
        sta     @PABTOP-5       ; the most a device may send
        sta     @BUFTOP         ; the record length wanted, low byte first
        clr     a
        sta     @BUFTOP-1
        mov     %40h,a          ; input, DISPLAY VARIABLE SEQUENTIAL
        sta     @BUFTOP-2
        movd    NP,X            ; the name
        movd    %BUFTOP-3,Y
        mov     NLEN,b
fo2:    lda     *X
        sta     *Y
        incd    X
        decd    Y
        djnz    b,fo2
        mov     NLEN,a
        add     %3,a
        sta     @PABTOP-7
        movd    %BUFTOP,Y       ; the buffer's address
        mov     Y,a
        sta     @PABTOP-10
        mov     YH,a
        sta     @PABTOP-11
        clr     a
        sta     @FFLAGS
        call    @exec
        jnz     fo5
        inc     FOPEN
        lda     @BUFTOP-1       ; the device's record length, if it is
        jnz     fo3             ;   1-128, else 128
        lda     @BUFTOP
        jz      fo3
        cmp     %BUFLEN+1,a
        jl      fo4
fo3:    mov     %BUFLEN,a
fo4:    sta     @PABTOP-5
        lda     @BUFTOP-2       ; the record position, for the reads
        sta     @PABTOP-3
        lda     @BUFTOP-3
        sta     @PABTOP-4
        clr     CNT
        clr     a
fo5:    rets
fclose: mov     FOPEN,a
        jz      fc1
        clr     FOPEN
        mov     %1,a            ; CLOSE
        call    @fcmd
        clr     a
        sta     @FFLAGS
fc1:    rets
fcmd:   sta     @PABTOP-1       ; command A, no data: A = the status
        clr     a
        sta     @PABTOP-7
        sta     @PABTOP-8
exec:   clr     a
        sta     @PABTOP-9
        call    @ossave
        movd    %PABTOP,r118
        call    @EXEC
        call    @osrest
        lda     @PABTOP-9
        rets
ossave: mov     %22,b
os1:    lda     @3(b)
        sta     @SAVE-1(b)
        djnz    b,os1
        rets
osrest: mov     %22,b
or1:    lda     @SAVE-1(b)
        sta     @3(b)
        djnz    b,or1
        rets
; The next character of the file, reading records as they are needed.
nextch: mov     CNT,a
        jnz     nc2
        call    @ossave         ; BREAK stops it, once a record
        trap    20
        db      1Fh
        push    b
        call    @osrest
        pop     b
        inc     b
        jz      e_break
        mov     %3,a            ; READ
        call    @fcmd
        jnz     nc3
        lda     @PABTOP-7       ; the record's length
        mov     a,CNT
        movd    %BUFTOP,P
        jmp     nextch
nc2:    dec     CNT
        lda     *P
        decd    P
        rets
nc3:    cmp     %7,a            ; the end of the file
        jz      e_short
        jmp     e_io
; The next byte: two hexadecimal digits, past blanks and ends of lines.
getbyte: call   @getdig
        swap    a
        push    a
        call    @getdig
        pop     b
        or      b,a
        rets
getdig: call    @nextch
        cmp     %' ',a
        jz      getdig
        cmp     %0Dh,a
        jz      getdig
        cmp     %0Ah,a
        jz      getdig
        cmp     %0FFh,a         ; the BackPack's filling after the end
        jz      e_short
        cmp     %'a',a          ; small letters as capitals
        jl      gd1
        sub     %20h,a
gd1:    sub     %'0',a
        cmp     %10,a
        jl      gd2
        sub     %7,a
        cmp     %10,a
        jl      e_char
        cmp     %16,a
        jhs     e_char
gd2:    rets
; TI's CRC, one byte (A) at a time, as Learn PASCAL checks itself: the
; Cartridge Developer's Guide gives it in Python.
crc:    xor     CH,a            ; a = byte xor hi; hi = lo
        mov     CL,CH
        mov     a,b             ; t = a xor a<<1 xor ... xor a<<7, as
        add     r1,b            ;   a xor= a<<1, a xor= a<<2,
        xor     b,a             ;   a xor= a<<4
        mov     a,b
        add     r1,b
        add     r1,b
        xor     b,a
        mov     a,b
        swap    b
        and     %0F0h,b
        xor     b,a
        mov     a,CL            ; lo = t
        btjz    %80h,a,cr1
        xor     %1,CH           ; hi xor= t>>7
cr1:    rr      a
        rr      a
        mov     a,b
        and     %3Fh,b
        xor     r1,CL           ; lo xor= t>>2
        and     %0C0h,a
        xor     r0,CH           ; hi xor= (t and 3)<<6
        rets

t_load:   db    "Load ",0
t_loading: db   "Loading:  0K of 32K",0
t_check:  db    "Checking the CRC",0
t_done:   db    "Loaded: a key switches off",0
t_added:  db    "CALL ADDMEM is on: NEW ALL",0
t_name:   db    "Bad file name",0
t_noslot: db    "No 32K RAM to write in slot",0
t_notcart: db   "Not a cartridge image",0
t_char:   db    "Bad character in file",0
t_short:  db    "The file ends too soon",0
t_crc:    db    "CRC wrong: not loaded",0
t_break:  db    "Stopped: not loaded",0
t_io:     db    "I/O error ",0
t_slot:   db    "Slot error at ",0
; The spec last loaded, counted: tools/ramcart.py puts 100.FORTH74 here.
spec:   db      0
        ds      SPECMAX,0

; The program's header, read downward from its last byte as RUN reads it.
        dw      start           ; where RUN jumps (OLD adds the base)
        dw      0
        dw      img_end-code-4  ; from here down to the byte below code
        db      0Bh,0C4h        ; a program in machine code, as TI's own
img_end:                        ;   LOAD.PGM marks one
        end
