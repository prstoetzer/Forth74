;=============================================================================
; HAL - everything that talks to the TI-74 operating system
;=============================================================================
; OS calls are TRAP 20 followed by a function byte; TRAP 21 jumps instead
; of calling.  What each one does was read from TI's ROMs (system ROM
; 1060281-101 and CPU ROM C70009) and checked by running them in
; tools/ti74sys.py; the cartridge developer's guide (docs/) has the detail.
;   02h LINEIN: the line editor.  Edits the 80-character line kept back
;       to front at 203Eh-208Dh (position 0 at 208Dh) until a key it does
;       not handle; returns that key in r92 (ENTER 0Dh, BREAK E7h, OFF
;       E6h, and others).  r82 = first position shown, r83 = cursor
;       column on the display.
;   04h KEYIN: wait for a key -> r92.  After about nine minutes with no
;       key it returns E6h, the OFF key, so that the caller switches off.
;   0Bh blank the line          12h DSPCHR: r92 at column r83 (0-30),
;                                   then r83+1 (it stops at 30)
;   13h KSTAT: B = 00h and r92 = key for a key just pressed, B = 01h for
;       a key still held, B = FFh for none
;   17h clear the display: leaves the cursor at column 0 but r83 = 30
;   1Ah move the cursor to column r83
;   16h (TRAP 21) the BASIC command loop     1Dh (TRAP 21) switch off
;   0Fh set up BASIC's memory as after NEW ALL
; DockBus files go through the PAB executor at F045h (CPU ROM F5AEh), the
; routine BASIC's OPEN / INPUT# / PRINT# / CLOSE use.
;
; Before 2.1.2 this layer assumed, from an earlier reading of the ROMs,
; that 17h left r83 at 0 and that the line ran forwards from 203Eh; on a
; real TI-74 all output then landed in the last column and typed lines
; came back scrambled.  It now sets r83 before every 12h and reads the
; line from 208Dh down.
;
; The OS uses r2, r3 and r75 upward.  Every public routine here saves r4-r19
; in RAM (os_save / os_rest), and anything that must survive an OS call is
; kept in RAM, so the cartridge does not depend on exactly which registers
; the OS touches.  The machine stack stays far below r75 (see STACK_INIT).
;=============================================================================
oscall  macro   fn
        trap    20
        db      fn
        endm
osjump  macro   fn
        trap    21
        db      fn
        endm

OS_LINE     equ 208Dh           ; position 0 of the editor's line, which
OS_INLEN    equ 80              ;   runs down to 203Eh
OS_FFLAGS   equ 2024h           ; flags of the open file, 0 = none
OS_EXEC     equ 0F045h          ; PAB executor vector
KEY_ENTER   equ 0Dh
KEY_BREAK   equ 0E7h
KEY_OFF     equ 0E6h           ; a running program takes it as BREAK
DISP_COLS   equ 31
DWELL_DEF   equ 250             ; about 1 s: a poll took 4 ms on a TI-74
CMD_OPEN    equ 0
CMD_CLOSE   equ 1
CMD_READ    equ 3
CMD_WRITE   equ 4

;---------------------------------------------------- register save area ---
os_save:
        mov     %15,b
oss1:   lda     @4(b)
        sta     @OSSAVE(b)
        dec     b
        jpz     oss1
        rets

os_rest:
        mov     %15,b
osr1:   lda     @OSSAVE(b)
        sta     @4(b)
        dec     b
        jpz     osr1
        rets

;--------------------------------------------------------------- display ---
hal_init:
        call    @os_save
        oscall  17h
        clr     a
        sta     @V_COL
        call    @os_rest
        rets

; A = character.  The display is one line of 31 characters.  CR ends the
; line: it stays up for DWELL (or until a key), then the display clears.
; A full line does the same before the next character.  CR on an empty
; line does nothing.
hal_emit:
        sta     @V_TMP
        call    @os_save
        lda     @V_TMP
        cmp     %KEY_ENTER,a
        jz      he_cr
        lda     @V_COL
        cmp     %DISP_COLS,a
        jnc     he_put
        call    @flush_line
he_put: lda     @V_COL          ; 17h leaves r83 at 30, and the OS may
        mov     a,r83           ;   change it: say where, every time
        lda     @V_TMP
        mov     a,r92
        oscall  12h
        lda     @V_COL
        inc     a
        sta     @V_COL
        jmp     he_x
he_cr:  lda     @V_COL
        jz      he_x
        call    @flush_line
he_x:   call    @os_rest
        rets

flush_line:
        call    @pause
        oscall  17h
        clr     a
        sta     @V_COL
        rets

; Hold the display for DWELL keyboard polls.  Any key ends the pause;
; BREAK is remembered in V_BRK.  DWELL = 0: no pause.  DWELL = -1: wait
; for a key.
pause:  lda     @V_DWELL
        mov     a,YH
        lda     @V_DWELL+1
        mov     a,Y
        and     YH,a
        cmp     %0FFh,a
        jnz     pa_cnt
        oscall  04h
        mov     r92,a
        cmp     %KEY_OFF,a
        jz      hal_off
        call    @is_brk
        jz      pa_brk
        rets
pa_cnt: mov     Y,a
        or      YH,a
        jz      pa_x
        mov     YH,a
        sta     @V_PCNT
        mov     Y,a
        sta     @V_PCNT+1
pa_l:   oscall  13h
        cmp     %0,b            ; B = 0: a key, in r92
        jnz     pa_n
        mov     r92,a
        call    @is_brk
        jnz     pa_x
pa_brk: mov     %1,a
        sta     @V_BRK
pa_x:   rets
pa_n:   lda     @V_PCNT+1
        mov     a,Y
        lda     @V_PCNT
        mov     a,YH
        sub     %1,Y
        sbb     %0,YH
        mov     YH,a
        sta     @V_PCNT
        mov     Y,a
        sta     @V_PCNT+1
        or      YH,a
        jnz     pa_l
        rets

hal_page:
        call    @os_save
        oscall  17h
        clr     a
        sta     @V_COL
        call    @os_rest
        rets

; A = column (0-30)
hal_col:
        sta     @V_TMP
        call    @os_save
        lda     @V_TMP
        mov     a,r83
        oscall  1Ah
        lda     @V_TMP
        sta     @V_COL
        call    @os_rest
        rets

;-------------------------------------------------------------- keyboard ---
; Read a line into TIB with the OS line editor.  Returns A = length.
; If the display still shows output, it stays until a key is pressed; a
; printable key then starts the new line, as at the BASIC prompt.
hal_getline:
        call    @os_save
        clr     a
        sta     @V_SEED
        lda     @V_COL
        jz      hg_ed
        oscall  04h
        mov     r92,a
        cmp     %KEY_OFF,a
        jz      hal_off
        cmp     %20h,a
        jnc     hg_ed
        cmp     %7Fh,a
        jc      hg_ed
        sta     @V_SEED
hg_ed:  oscall  0Bh             ; blank the input buffer
        oscall  17h             ; clear the display
        clr     a
        sta     @V_COL
        clr     r82
        clr     r83
        lda     @V_SEED
        jz      hg_fl
        mov     a,r92
        oscall  12h             ; first key at column 0, cursor -> 1
        lda     @V_SEED
        sta     @OS_LINE        ; position 0 of the line
        mov     %1,r83
hg_fl:  and     %7Fh,r76        ; editor flags as Learn PASCAL sets them
        or      %08h,r76
hg_l:   oscall  02h
        mov     r92,a
        cmp     %KEY_ENTER,a
        jz      hg_ok
        cmp     %KEY_OFF,a
        jz      hal_off
        cmp     %KEY_BREAK,a
        jnz     hg_l            ; other keys the editor leaves: carry on
        oscall  0Bh             ; BREAK: an empty line
hg_ok:  movd    %OS_LINE,X      ; copy to TIB without trailing spaces
        movd    %TIB,Y
        mov     %OS_INLEN,T1
        clr     T2              ; length up to the last non-space
        clr     T3
hg_cp:  lda     *X
        sta     *Y
        inc     T3
        cmp     %20h,a
        jz      hg_sp
        mov     T3,T2
hg_sp:  decd    X               ; the line runs downward
        incd    Y
        djnz    T1,hg_cp
        mov     T2,a
        sta     @V_RES
        oscall  17h             ; output starts on a clear display
        clr     a
        sta     @V_COL
        call    @os_rest
        lda     @V_RES
        rets

; Wait for a key.  A = key code.
hal_key:
        lda     @V_KEYF
        jz      hk_w
        clr     a
        sta     @V_KEYF
        lda     @V_KEYB
        rets
hk_w:   call    @os_save
        oscall  04h
        mov     r92,a
        cmp     %KEY_OFF,a
        jz      hal_off
        sta     @V_RES
        call    @os_rest
        lda     @V_RES
        rets

; Is a key waiting?  A = 1 (key buffered for hal_key) or 0.  BREAK is not
; returned as a key: it sets V_BRK.
hal_keyq:
        lda     @V_KEYF
        jnz     hq_y
        call    @os_save
        clr     a
        sta     @V_RES
        oscall  13h
        cmp     %0,b
        jnz     hq_x
        mov     r92,a
        call    @is_brk
        jnz     hq_k
        mov     %1,a
        sta     @V_BRK
        jmp     hq_x
hq_k:   sta     @V_KEYB
        mov     %1,a
        sta     @V_KEYF
        sta     @V_RES
hq_x:   call    @os_rest
        lda     @V_RES
        rets
hq_y:   mov     %1,a
        rets

; BREAK check, made every 256 branches.  A = 1 if BREAK was pressed (now or
; during a pause).  Another key typed meanwhile is kept for KEY.
hal_break:
        lda     @V_BRK
        jnz     hb_y
        call    @os_save
        clr     a
        sta     @V_RES
        oscall  13h
        cmp     %0,b
        jnz     hb_x
        mov     r92,a
        call    @is_brk
        jz      hb_b
        mov     a,b
        lda     @V_KEYF
        jnz     hb_x
        mov     b,a
        sta     @V_KEYB
        mov     %1,a
        sta     @V_KEYF
        jmp     hb_x
hb_b:   mov     %1,a
        sta     @V_RES
hb_x:   call    @os_rest
        lda     @V_RES
        rets
hb_y:   clr     a
        sta     @V_BRK
        mov     %1,a
        rets

; Back to BASIC.  The dictionary and stacks have overwritten what BASIC
; keeps of its programs, so first routine 0Fh sets up BASIC's memory
; empty (it writes only 2000h-21FFh and the top ten bytes of RAM, which
; are stack here): otherwise LIST or RUN would say "Bad program type".
; The dictionary at 2200h-39EFh is untouched, and RUN "FORTH" finds it
; again, unless a BASIC program has been typed over it meanwhile.
hal_bye:
        mov     %1Fh,b          ; the stack low down: the OS copies code
        ldsp                    ;   to r58-r70 and runs it there
        oscall  0Fh
        osjump  16h

; The OFF key at the editor or in a key wait, or KEYIN giving up after
; about nine minutes without a key (it then reports OFF): close our
; file, seal the dictionary again (a program waiting for a key may have
; changed it since the prompt sealed it), leave "ON" in V_ON and switch
; off as BASIC does (routine 1Dh keeps a checksum of RAM and drops the
; power latch).  At the next ON the OS starts @F, which sees V_ON and
; starts Forth74 again: warm, with the dictionary as it was.
hal_off:
        call    @hal_fclose
        call    @seal
        mov     %'O',a
        sta     @V_ON
        mov     %'N',a
        sta     @V_ON+1
        mov     %1Fh,b          ; as in hal_bye
        ldsp
        oscall  0Fh
        osjump  1Dh

; Z set if A is BREAK, or OFF pressed while a program runs.
is_brk: cmp     %KEY_BREAK,a
        jz      ib_x
        cmp     %KEY_OFF,a
ib_x:   rets

;----------------------------------------------------------- DockBus files ---
; The PAB is TI's (Intelligent Peripheral Bus specification, section 5),
; read downward from PAB_TOP (PT), multi-byte fields low byte first:
;   PT-0  device code         PT-5,6   buffer length: the most the device
;   PT-1  command                      may send back
;   PT-2  logical unit (1)    PT-7,8   data length, both ways
;   PT-3,4 record number      PT-9     status from the device
;                             PT-10,11 buffer address (FB_TOP)
;   PT-12 open mode, for the OS (it is not sent)
; The buffer is read downward too: byte i of the data is at FB_TOP-i.
; OPEN sends the record length wanted (2 bytes), the attribute byte and
; the options, which are the spec's text after "dev."; the device answers
; with the record length it accepts and the record position.  Attribute
; bits 7-6 are the access mode: 01 input, 10 output, 11 update, 00
; append; the rest stay 0 for DISPLAY, VARIABLE, SEQUENTIAL.  Nothing
; here knows what kind of device it is talking to.
; The OS keeps one file's flags at 2024h; they must be 0 before an OPEN.

; V_FNAME/V_FNLEN = spec ("100.NAME", "20.B=9600", "12"), A = fam: 0 R/O,
; 1 W/O, 2 R/W, 3 append.  Returns A = 0, or the status (1: no device).
hal_fopen:
        inc     a               ; 1 2 3 4 -> 40h 80h C0h 01h
        rr      a
        rr      a
        sta     @V_DOS
        call    @os_save
        movd    %PABBUF,X       ; a clean PAB: command 0 OPEN, record 0
        mov     %16,T1
        clr     a
fo_z:   sta     *X
        incd    X
        djnz    T1,fo_z
        lda     @V_FNAME
        mov     a,YH
        lda     @V_FNAME+1
        mov     a,Y
        lda     @V_FNLEN
        jnz     fo_long
        lda     @V_FNLEN+1
        cmp     %126,a
        jnc     fo_n
fo_long:
        mov     %125,a          ; options + 3 must fit the 128-byte request
fo_n:   mov     a,T2            ; T2 = characters left
        clr     T1              ; T1 = device number
fo_dig: mov     T2,a
        jz      fo_dev          ; "12": a device and no options
        lda     *Y
        incd    Y
        dec     T2
        cmp     %'.',a
        jz      fo_dev
        sub     %'0',a
        cmp     %10,a
        jc      fo_bad
        mov     a,T3
        mpy     %10,T1
        jnz     fo_bad
        add     T3,b
        jc      fo_bad
        mov     b,T1
        jmp     fo_dig
fo_dev: mov     T1,a            ; device 1-255
        jz      fo_bad
        sta     @PAB_TOP
        mov     %1,a
        sta     @PAB_TOP-2      ; unit 1, as BASIC's #1 (some drives take
                                ; unit 0 for program LOAD/SAVE)
        movd    %FB_TOP,X
        mov     %FLINEMAX,a
        sta     @PAB_TOP-5      ; room for the answer
        sta     *X              ; record length wanted, low byte first
        decd    X
        decd    X
        lda     @V_DOS
        sta     @PAB_TOP-12
        and     %0FCh,a
        sta     *X              ; attributes
        decd    X
        mov     T2,a
        add     %3,a
        sta     @PAB_TOP-7      ; data length
        clr     a               ; V_FRAW 4: a file by name (no = in it, as
        sta     @V_FRAW         ;   serial options have), which READ-LINE
        mov     T2,a            ;   may find comes as a stream
        jz      fo_go
        mov     %4,a
        sta     @V_FRAW
fo_cp:  lda     *Y
        sta     *X
        cmp     %'=',a
        jnz     fo_c1
        clr     a
        sta     @V_FRAW
fo_c1:  incd    Y
        decd    X
        djnz    T2,fo_cp
fo_go:  mov     %lo(FB_TOP),a
        sta     @PAB_TOP-10
        mov     %hi(FB_TOP),a
        sta     @PAB_TOP-11
        clr     a
        sta     @FB_TOP-1
        sta     @OS_FFLAGS
        call    @pab_exec
        sta     @V_RES
        jnz     fo_x
        lda     @FB_TOP-1       ; the device's record length, but no more
        jnz     fo_cl           ;   than the buffer holds
        lda     @FB_TOP
        jz      fo_cl
        cmp     %FLINEMAX+1,a
        jnc     fo_rl
fo_cl:  mov     %FLINEMAX,a
fo_rl:  sta     @PAB_TOP-5
        lda     @FB_TOP-2       ; record position, for the next call
        sta     @PAB_TOP-3
        lda     @FB_TOP-3
        sta     @PAB_TOP-4
        lda     @V_DOS
        sta     @V_FOPEN
        clr     a
        sta     @V_FEOF
        sta     @V_FPEND
fo_x:   call    @os_rest
        lda     @V_RES
        rets
fo_bad: mov     %1,a            ; no device number: options error
        sta     @V_RES
        jmp     fo_x

; Read one record into the buffer.  A = status; V_FCOUNT = bytes read.
hal_fread:
        clr     a
        sta     @V_FCOUNT
        sta     @V_FCOUNT+1
        mov     %CMD_READ,a
        jmp     hal_fcmd

; Any command A on the open file, sending V_FCOUNT bytes from the buffer.
; A = status (also in V_RES); V_FCOUNT = the length of the answer.
hal_fcmd:
        sta     @PAB_TOP-1
        call    @os_save
        lda     @V_FCOUNT+1
        sta     @PAB_TOP-7
        lda     @V_FCOUNT
        sta     @PAB_TOP-8
        call    @pab_exec
        sta     @V_RES
        lda     @PAB_TOP-7
        sta     @V_FCOUNT+1
        lda     @PAB_TOP-8
        sta     @V_FCOUNT
        call    @os_rest
        lda     @V_RES
        rets

; Close our file, if one is open.  A = status.
hal_fclose:
        lda     @V_FOPEN
        jz      fc_n
        clr     a
        sta     @V_FCOUNT
        sta     @V_FCOUNT+1
        mov     %CMD_CLOSE,a
        call    @hal_fcmd
        clr     a
        sta     @OS_FFLAGS
        sta     @V_FOPEN
        sta     @V_FPEND
        lda     @V_RES
        rets
fc_n:   clr     a
        rets

pab_exec:
        clr     a
        sta     @PAB_TOP-9
        movd    %PAB_TOP,r118   ; r117:r118 -> top of the PAB
        call    @OS_EXEC
        lda     @PAB_TOP-9
        rets
