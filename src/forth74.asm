;=============================================================================
; FORTH74 - a Forth system for the TI-74 BASICALC, as a cartridge ROM
;=============================================================================
; Build:   python3 tools/build.py
;          (metacompiles src/kernel.fth, assembles with tools/tms7asm.py,
;          pads the image to 32 KB and writes the cartridge CRC)
; Enter:   RUN "FORTH" at the BASIC prompt (as Learn PASCAL is entered with
;          RUN "PASCAL").   Leave:  BYE, then NEW ALL before using BASIC.
;
; Model:   direct-threaded code; 16-bit cells stored high byte first (the
;          TMS7000's own order); data and return stacks in external RAM;
;          top of the data stack cached in r10:r11.
;
; Files:   forth74.asm  memory map, registers, macros, cartridge header, entry
;          hal.asm      everything that talks to the TI-74 operating system
;          prims.asm    the code words (primitives)
;          kernel.fth   the high-level words, metacompiled to kernel_hl.asm
;=============================================================================

;------------------------------------------------------------- registers ---
; Register pairs are named by their LOW register, TMS7000 style: IP is
; r4:r5, and "lda *IP" reads the byte r4:r5 points at.
IPH     regdef  4
IP      regdef  5               ; instruction pointer
WH      regdef  6
W       regdef  7               ; code field address of the current word
PSH     regdef  8
PS      regdef  9               ; data stack pointer -> second item
TOSH    regdef  10
TOS     regdef  11              ; top of data stack
RSH     regdef  12
RS      regdef  13              ; return stack pointer -> top item
XH      regdef  14
X       regdef  15              ; X Y Z: scratch pairs, preserved across
YH      regdef  16              ;   OS calls by the HAL along with r4-r13
Y       regdef  17
ZH      regdef  18
Z       regdef  19
T1H     regdef  20              ; r20-r31: scratch, never live across an
T1      regdef  21              ;   OS call
T2H     regdef  22
T2      regdef  23
T3H     regdef  24
T3      regdef  25
T4H     regdef  26
T4      regdef  27
TICK    regdef  28              ; counts branches between BREAK polls
U1      regdef  29
U2      regdef  30
U3      regdef  31
STACK_INIT  equ 1Fh             ; machine stack: first push lands in r32.
                                ; The OS owns r75 upward.

;------------------------------------------------------------ memory map ---
CART_BASE   equ 4000h           ; cartridge ROM 4000h-BFFFh
RAM_BASE    equ 2200h           ; the OS keeps its variables in 2000h-21FFh

; Persistent system block.  Survives power-off (the TI-74 keeps RAM alive)
; and is validated by magic, ROM id and checksum on every entry.
SYS         equ RAM_BASE
SYS_MAGIC   equ SYS+0           ; "F74" and a format version
SYS_SUM     equ SYS+4           ; checksum over SYS_ROMID .. HERE-1
SYS_ROMID   equ SYS+6           ; build id of the ROM that made it
V_DP        equ SYS+8           ; HERE
V_LATEST    equ SYS+10          ; link field of the newest definition
V_BASE      equ SYS+12          ; BASE
V_DWELL     equ SYS+14          ; end-of-line pause (keyboard polls)
V_PREC      equ SYS+16          ; PRECISION: significant digits F. FE. FS. show
DP0         equ SYS+18          ; the user dictionary starts here
MAGIC_VER   equ 2
PREC_DEF    equ 10

; Volatile area at the top of RAM, set up again on every entry.
R0          equ 4000h           ; return stack 3F00h-3FFFh (128 cells)
RSBOT       equ 3F00h           ;   (page aligned: overflow = high byte 3Eh)
S0          equ RSBOT           ; data stack 3E80h-3EFFh (64 cells)
DSBOT       equ S0-80h
FBSIZE      equ 84h
FBUF        equ DSBOT-FBSIZE    ; DockBus record buffer, used downward
FB_TOP      equ FBUF+FBSIZE-1   ;   from FB_TOP (byte i at FB_TOP-i)
PABBUF      equ FBUF-10h        ; PAB, used downward from PAB_TOP
PAB_TOP     equ PABBUF+12
FLINE       equ PABBUF-82h      ; line buffer for READ-LINE and INCLUDE
FLINEMAX    equ 128
SBUF        equ FLINE-0A4h      ; two S" buffers (82 bytes each) when interpreting
PAD         equ SBUF-54h        ; PAD; pictured numeric output grows down
HOLDBUF     equ PAD-46h         ;   from PAD into HOLDBUF
IMGBUF      equ HOLDBUF-48h     ; SAVE / OLD line buffer
WBUF        equ IMGBUF-52h      ; WORD's counted-string buffer
TIB         equ WBUF-52h        ; terminal input buffer
TIBSIZE     equ 80
OSSAVE      equ TIB-10h         ; r4-r19 while the OS runs
VARS        equ OSSAVE-70h      ; volatile variables (below)
FSTK_N      equ 16              ; floating-point stack: 16 items of 10 bytes
FSTK_TOP    equ VARS            ;   growing down from VARS
FSTK_BOT    equ FSTK_TOP-FSTK_N*10
FWORK       equ FSTK_BOT-48     ; floating-point engine work area
FSAVE       equ FWORK           ;   r4-r13 while the engine runs (10 bytes)
FMB         equ FWORK+10        ;   multiplier / quotient / root digits (10)
FARG        equ FWORK+20        ;   arguments and results (10)
FDIG        equ FWORK+30        ;   digits for F. FE. FS. (18)
DICT_TOP    equ FWORK           ; the dictionary must stay below here

V_STATE     equ VARS+0          ; STATE
V_IN        equ VARS+2          ; >IN
V_SRC       equ VARS+4          ; input source address
V_SRCLEN    equ VARS+6          ;   and length
V_SRCID     equ VARS+8          ; SOURCE-ID: 0 keyboard, -1 string, 1 file
V_HANDLER   equ VARS+10         ; CATCH frame (return stack pointer)
V_HLD       equ VARS+12         ; HOLD pointer
V_CSP       equ VARS+14         ; stack depth check for : and ;
V_ERRW      equ VARS+16         ; the word an error refers to (addr, len)
V_ERRWL     equ VARS+18
V_ABORTQ    equ VARS+20         ; ABORT" message (counted string)
V_LINENO    equ VARS+22         ; line number in the file being INCLUDEd
V_ERRLINE   equ VARS+24         ; line of the last error in an INCLUDE
V_CURXT     equ VARS+26         ; xt of the definition being compiled
V_ILEN      equ VARS+28         ; SAVE/OLD line length
V_PCNT      equ VARS+30         ; pause counter
V_RES       equ VARS+32         ; HAL result
V_TMP       equ VARS+34         ; HAL argument
V_FNAME     equ VARS+36         ; file spec address
V_FNLEN     equ VARS+38         ;   and length
V_FCOUNT    equ VARS+40         ; record byte count
V_OLDING    equ VARS+42         ; OLD is overwriting the dictionary
V_COL       equ VARS+44         ; display column (byte)
V_BRK       equ VARS+45         ; BREAK seen (byte)
V_KEYB      equ VARS+46         ; key read ahead by a poll (byte)
V_KEYF      equ VARS+47         ;   and its flag (byte)
V_SEED      equ VARS+48         ; first key of the next input line (byte)
V_FOPEN     equ VARS+49         ; open flags of our file, 0 = none (byte)
V_FEOF      equ VARS+50         ; end of file seen (byte)
V_DOS       equ VARS+51         ; scratch (byte)
V_SBSEL     equ VARS+52         ; which S" buffer is next (cell)
V_INCOPEN   equ VARS+54         ; the INCLUDE file is the open file (cell)
V_INCSUSP   equ VARS+56         ; the INCLUDE file was closed for the program (cell)
V_INCNAME   equ VARS+58         ; its name, counted (20 bytes)
V_FSP       equ VARS+78         ; floating-point stack pointer (cell)
V_FENG      equ VARS+80         ; the FP engine has saved r4-r13 (byte)
V_LP        equ VARS+81         ; locals frame pointer (cell)
V_LOCE      equ VARS+83         ; end of the locals' names in IMGBUF (cell)
V_LOCT      equ VARS+85         ; locals in the definition being compiled
V_FREM      equ VARS+87         ; READ-LINE: characters left in the record (cell)
V_FPTR      equ VARS+89         ;   where they are in the buffer (cell)
V_FPEND     equ VARS+91         ;   a line is part read, its end still to come (byte)
V_MREGS     equ VARS+92         ; MREGS: r0-r15 to and from MCALL (16 bytes)
V_ON        equ VARS+108        ; "ON" when Forth74 switched the TI-74 off (cell)
V_FRAW      equ VARS+110        ; READ-LINE: 4 a file by name, 1 read as a stream,
                                ;   2 an LF after a CR to pass over (byte)
VARS_END    equ VARS+111

        assert  VARS_END <= OSSAVE
        assert  R0 == 4000h

;---------------------------------------------------------------- macros ---
; NEXT: fetch the code field address at IP into W, advance IP, jump to it.
NEXT    macro
        lda     *IP
        mov     a,WH
        inc     IP
        adc     %0,IPH
        lda     *IP
        mov     a,W
        inc     IP
        adc     %0,IPH
        br      *W
        endm

; Push TOS onto the memory part of the data stack (TOS keeps its value).
DPUSH   macro
        decd    PS
        mov     TOS,a
        sta     *PS
        decd    PS
        mov     TOSH,a
        sta     *PS
        endm

; Pop the memory stack into TOS.
DPOP    macro
        lda     *PS
        mov     a,TOSH
        incd    PS
        lda     *PS
        mov     a,TOS
        incd    PS
        endm

; Pop the memory stack (the second item) into a register pair.
POPR    macro   hreg,lreg
        lda     *PS
        mov     a,hreg
        incd    PS
        lda     *PS
        mov     a,lreg
        incd    PS
        endm

; Push a register pair onto the memory stack, below TOS.
PUSHR   macro   hreg,lreg
        decd    PS
        mov     lreg,a
        sta     *PS
        decd    PS
        mov     hreg,a
        sta     *PS
        endm

; Push / pop a register pair on the return stack.
RPUSHR  macro   hreg,lreg
        decd    RS
        mov     lreg,a
        sta     *RS
        decd    RS
        mov     hreg,a
        sta     *RS
        endm

RPOPR   macro   hreg,lreg
        lda     *RS
        mov     a,hreg
        incd    RS
        lda     *RS
        mov     a,lreg
        incd    RS
        endm

; Constant / variable words: header + code field + value.
CONST   macro   cname,clabel,cvalue
        header  cname,clabel
        br      @docon
        dw      cvalue
        endm

;======================================================= cartridge header ===
; Layout copied from the Learn PASCAL image; meanings from the TI-74 OS
; code (Snek74 work): bank 0 C8F7h-C94Eh checks 4000h-4007h at power-on,
; bank 1 D1FCh-D23Fh searches the keyword table, D258h-D266h dispatches a
; found keyword with CALL *addr.
        org     CART_BASE
carthdr:
        db      0A5h,5Ah        ; 00: signature
        db      00h             ; 02: cartridge type (00 = Learn PASCAL, Chem Eng)
        db      9Eh             ; 03: flags.  Bit 7, as on Learn PASCAL: the OS
                                ;     starts the last keyword (@F) at power-on;
                                ;     bits 0-6 below 23h: the normal memory timing
        dw      cmdtab_end      ; 04: last byte of the keyword table
        dw      CART_BASE+0Fh   ; 06: end of the three-word vector block
        dw      cart_end        ; 08: first unused ROM byte
        dw      CART_BASE+10h   ; 0A: vector 3
        dw      CART_BASE+13h   ; 0C: vector 2
        dw      cmdtab_pre      ; 0E: vector 1: byte before the first keyword
        db      00h,0F7h,18h,00h ; 10: as on PASCAL/Math/Stat
        br      @cart_entry     ; 14: entry vector
        db      00h,00h,01h     ; 17: table preamble
        db      0C3h,"RC@"      ; 1A: terminator entry (bit 7 stops the walk)
cmdtab_pre  equ $-1
; Keyword entry, walked backward by the OS: name reversed, length,
; address, 0000h, FFFCh (link back to the length byte), 00C4h (machine code).
        db      "HTROF",5       ; FORTH
        dw      cart_entry
        db      00h,00h         ; the first keyword: the search ends here
        db      0FFh,0FCh
        db      00h,0C4h
forth_end   equ $-1
        db      "F@",2          ; @F: what the OS starts at power-on
        dw      auto_entry
        dw      forth_end-$+1   ; back to FORTH's last byte
        db      0FFh,0FCh
        db      00h,0C4h
cmdtab_end  equ $-1

;================================================================= entry ===
; At power-on the OS starts @F, the last keyword, because the flags have
; bit 7 set.  Forth74 comes back only if it was Forth74 that switched the
; TI-74 off: hal_off leaves "ON" in V_ON, which every entry clears (BYE
; and RESET leave it clear).  Otherwise BASIC's command loop starts, as
; at any power-on, with BASIC's memory untouched.
auto_entry:
        lda     @V_ON
        cmp     %'O',a
        jnz     ae_basic
        lda     @V_ON+1
        cmp     %'N',a
        jz      cart_entry
ae_basic:
        trap    21              ; BRPAG 16h: BASIC's command loop
        db      16h
; RUN "FORTH" jumps here from the OS's keyword dispatcher, and so does
; @F.  We never return that way: BYE leaves through OS function 16h, as
; Learn PASCAL does.
cart_entry:
        dint
        mov     %STACK_INIT,b
        ldsp
        eint
        movd    %R0,RS
        movd    %S0,PS
        clr     TOSH
        clr     TOS
        call    @vol_init
        mov     %hi(FSTK_TOP),a ; empty floating-point stack
        sta     @V_FSP
        mov     %lo(FSTK_TOP),a
        sta     @V_FSP+1
        call    @hal_init
        movd    %boot_thread,IP
        NEXT
boot_thread:
        dw      h_BOOT

; Clear the volatile variables.
vol_init:
        mov     %VARS_END-VARS,b
vi1:    clr     a
        sta     @VARS-1(b)
        djnz    b,vi1
        rets

        include "hal.asm"
        include "prims.asm"
        include "float.asm"
        include "kernel_hl.asm"

; Hash table of the ROM dictionary, filled in by the assembler.
romhash:
        romhash

; The last 16 bytes stay as TI's own cartridges leave them: FFh from BFF0h
; to BFFDh (where four of TI's keep a date at BFFBh), then the CRC.  Some
; 256 KB flash cartridges hold nothing but FFh at BFF0h-BFF7h, so an image
; that used them could not go on one.
cart_end:
        assert  cart_end <= 0BFF0h, "ROM full"
        end
