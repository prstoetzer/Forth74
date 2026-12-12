;=============================================================================
; HAL - everything that talks to the TI-74 operating system
;=============================================================================
; OS calls are TRAP 20 followed by a function byte; TRAP 21 jumps instead
; of calling.  The functions were identified in the system ROMs during the
; Snek74 work (Learn PASCAL used as the Rosetta stone):
;   02h line editor, one key per call, on the 80-char buffer at 203Eh;
;       returns the key in r92 (ENTER 0Dh, BREAK E6h)
;   04h wait for a key -> r92          13h poll: B = FFh and r92 = key, or 00h
;   0Bh blank the input buffer         12h put char r92 at cursor r83, r83+1
;   17h clear display, cursor home     1Ah set cursor from r83
;   16h (TRAP 21) back to the BASIC command loop
; DockBus files go through the PAB executor at F045h (CPU ROM F5AEh), the
; routine BASIC's OPEN / INPUT# / PRINT# / CLOSE use.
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

OS_INBUF    equ 203Eh           ; BASIC's input buffer, 80 characters
OS_INLEN    equ 80
OS_FFLAGS   equ 2024h           ; flags of the open file, 0 = none
OS_EXEC     equ 0F045h          ; PAB executor vector
KEY_ENTER   equ 0Dh
KEY_BREAK   equ 0E6h
DISP_COLS   equ 31
DWELL_DEF   equ 400             ; ~1 s (Snek74 calibration, unverified)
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
he_put: lda     @V_TMP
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
        cmp     %KEY_BREAK,a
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
        cmp     %0FFh,b
        jnz     pa_n
        mov     r92,a
        cmp     %KEY_BREAK,a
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
        sta     @OS_INBUF
        mov     %1,r83
hg_fl:  and     %7Fh,r76        ; editor flags as Learn PASCAL sets them
        or      %08h,r76
hg_l:   oscall  02h
        mov     r92,a
        cmp     %KEY_ENTER,a
        jz      hg_ok
        cmp     %KEY_BREAK,a
        jnz     hg_l
        oscall  0Bh             ; BREAK: an empty line
hg_ok:  movd    %OS_INBUF,X     ; copy to TIB without trailing spaces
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
hg_sp:  incd    X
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
        cmp     %0FFh,b
        jnz     hq_x
        mov     r92,a
        cmp     %KEY_BREAK,a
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
        cmp     %0FFh,b
        jnz     hb_x
        mov     r92,a
        cmp     %KEY_BREAK,a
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

hal_bye:
        osjump  16h

;----------------------------------------------------------- DockBus files ---
; One file can be open at a time (the OS keeps its flags at 2024h).  The
; PAB is built at OPEN and kept, as BASIC keeps its own; READ, WRITE and
; CLOSE change only the command, count and status.
;
; PAB, read downward from PAB_TOP (PT):
;   PT-0  01h           DockBus PAB       PT-7,8  count lo, hi
;   PT-1  command       0 OPEN 1 CLOSE    PT-9    status (0 ok, 07h EOF)
;                       3 READ 4 WRITE    PT-10,11 buffer top lo, hi
;   PT-2  00h                             PT-12   flags 80h out / 40h in
;   PT-3,4 word from the device           PT-5,6  record length lo, hi
; Buffer, read downward from FB_TOP (FT): OPEN: FT=80h, FT-1=0,
; FT-2=flags AND FCh, name from FT-3 down.  READ/WRITE: byte i at FT-i.

; V_FNAME/V_FNLEN = file spec ("100.NAME"), A = 0 read / 1 write.
; Returns A = 0, or an error status.
hal_fopen:
        sta     @V_TMP
        call    @os_save
        lda     @V_TMP
        jz      fo_in
        mov     %80h,a
        jmp     fo_f
fo_in:  mov     %40h,a
fo_f:   sta     @V_DOS
        movd    %FB_TOP,X
        mov     %80h,a
        sta     *X
        decd    X
        clr     a
        sta     *X
        decd    X
        lda     @V_DOS
        and     %0FCh,a
        sta     *X
        decd    X
        lda     @V_FNAME
        mov     a,YH
        lda     @V_FNAME+1
        mov     a,Y
        lda     @V_FNLEN
        jnz     fo_long
        lda     @V_FNLEN+1
        cmp     %19,a
        jnc     fo_n
fo_long:
        mov     %18,a           ; the OS takes 3 to 18 characters
fo_n:   mov     a,T1
        sta     @V_FCOUNT+1
        mov     T1,a
        jz      fo_pab
fo_cp:  lda     *Y
        sta     *X
        incd    Y
        decd    X
        djnz    T1,fo_cp
fo_pab: movd    %PABBUF,X
        mov     %16,T1
        clr     a
fo_z:   sta     *X
        incd    X
        djnz    T1,fo_z
        mov     %1,a
        sta     @PAB_TOP
        mov     %CMD_OPEN,a
        sta     @PAB_TOP-1
        mov     %80h,a
        sta     @PAB_TOP-5
        lda     @V_FCOUNT+1
        sta     @PAB_TOP-7
        mov     %lo(FB_TOP),a
        sta     @PAB_TOP-10
        mov     %hi(FB_TOP),a
        sta     @PAB_TOP-11
        lda     @V_DOS
        sta     @PAB_TOP-12
        clr     a
        sta     @OS_FFLAGS
        call    @pab_exec
        sta     @V_RES
        jnz     fo_x
        lda     @FB_TOP         ; as BASIC does: keep the device's answer
        sta     @PAB_TOP-5
        lda     @FB_TOP-1
        sta     @PAB_TOP-6
        lda     @FB_TOP-2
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

; Read one record into the buffer.  A = status; V_FCOUNT = bytes read.
hal_fread:
        call    @os_save
        mov     %CMD_READ,a
        sta     @PAB_TOP-1
        clr     a
        sta     @PAB_TOP-7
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

; Write one record of V_FCOUNT bytes from the buffer.  A = status.
hal_fwrite:
        call    @os_save
        mov     %CMD_WRITE,a
        sta     @PAB_TOP-1
        lda     @V_FCOUNT+1
        sta     @PAB_TOP-7
        lda     @V_FCOUNT
        sta     @PAB_TOP-8
        call    @pab_exec
        sta     @V_RES
        call    @os_rest
        lda     @V_RES
        rets

; Close our file, if one is open.  A = status.
hal_fclose:
        lda     @V_FOPEN
        jz      fc_n
        call    @os_save
        mov     %CMD_CLOSE,a
        sta     @PAB_TOP-1
        call    @pab_exec
        sta     @V_RES
        clr     a
        sta     @OS_FFLAGS
        sta     @V_FOPEN
        sta     @V_FPEND
        call    @os_rest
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
