;=============================================================================
; Floating point: 16-digit decimal (BCD) arithmetic, correctly rounded
;=============================================================================
; A float, in memory and on the floating-point stack, is 10 bytes:
;   +0      sign: 00h positive, 80h negative
;   +1      exponent, excess 128; 00h means the number is zero (all bytes 0)
;   +2..+9  16 packed BCD digits d1..d16, d1 <> 0
;   value = 0.d1 d2 ... d16 * 10^(exponent - 128)
; so |r| ranges over 1E-128 .. 9.999999999999999E126.  Decimal like the
; TI-74's own BASIC: 0.1 is exact and numbers print as they were typed.
;
; F+ F- F* F/ FSQRT and the conversions round to nearest, ties to even,
; so results agree digit for digit with a 16-digit decimal reference
; (Python's decimal module).  A result below 1E-128 becomes 0; one that
; is too large THROWs -43.
;
; The engine keeps two unpacked accumulators in r4-r31.  Those registers
; hold the Forth VM (IP, W, PS, TOS, RS) and the scratch pairs, so engine
; code words call fp_enter (saves r4-r13 in FSAVE) and leave through
; fp_next (restores them).  The engine never calls the OS.
;=============================================================================

FAS     regdef  4               ; A: sign, 00h or 80h
FAXH    regdef  5               ; A: exponent, excess 128, 16 bits
FAX     regdef  6
FA0     regdef  7               ; A: 18 BCD digits, FA0 most significant;
FA1     regdef  8               ;    digits 17 and 18 (FA8) are guard digits
FA2     regdef  9
FA3     regdef  10
FA4     regdef  11
FA5     regdef  12
FA6     regdef  13
FA7     regdef  14
FA8     regdef  15
FBS     regdef  16              ; B: the same layout
FBXH    regdef  17
FBX     regdef  18
FB0     regdef  19
FB1     regdef  20
FB2     regdef  21
FB3     regdef  22
FB4     regdef  23
FB5     regdef  24
FB6     regdef  25
FB7     regdef  26
FB8     regdef  27
FSTY    regdef  28              ; sticky: nonzero if digits after FA8 were lost
FC1     regdef  29              ; counter / scratch
FPTH    regdef  30              ; pointer pair
FPT     regdef  31
FA0ADR  equ     7               ; register file addresses, for @n(b) access
FB0ADR  equ     19
MA0ADR  equ     6

; FARG layout
FA_D    equ     FARG            ; double: high cell, low cell (4 bytes)
FA_MODE equ     FARG+4          ; mode byte
FA_U    equ     FARG+5          ; count (cell)
FA_ADDR equ     FARG+7          ; address (cell)

;------------------------------------------------------- engine entry/exit --
fp_enter:
        mov     %10,b
fen_l:  lda     @3(b)           ; r4..r13
        sta     @FSAVE-1(b)
        djnz    b,fen_l
        mov     %1,a
        sta     @V_FENG
        rets

fp_leave:
        mov     %10,b
flv_l:  lda     @FSAVE-1(b)
        sta     @3(b)
        djnz    b,flv_l
        clr     a
        sta     @V_FENG
        rets

fp_next:
        call    @fp_leave
        NEXT

; THROW the code in A, restoring the VM registers if the engine has them.
fp_err: mov     a,FC1
        lda     @V_FENG
        jz      fer1
        call    @fp_leave
fer1:   mov     FC1,a
        br      @asm_throw

;------------------------------------------ FP stack, engine side (FPT) ----
fsp_get:
        lda     @V_FSP
        mov     a,FPTH
        lda     @V_FSP+1
        mov     a,FPT
        rets

fsp_put:
        mov     FPTH,a
        sta     @V_FSP
        mov     FPT,a
        sta     @V_FSP+1
        rets

; THROW -45 unless A bytes are on the stack at FPT.  The stack is shorter
; than 256 bytes, so the low bytes give its depth.
fs_need:
        mov     a,b
        mov     %lo(FSTK_TOP),a
        sub     FPT,a
        cmp     b,a
        jnc     fsn_e
        rets
fsn_e:  mov     %-45,a
        br      @fp_err

; THROW -44 unless one more item fits below FPT.
fs_room:
        mov     %lo(FSTK_TOP),a
        sub     FPT,a
        cmp     %FSTK_N*10-9,a
        jc      fsr_e
        rets
fsr_e:  mov     %-44,a
        br      @fp_err

UNPK    macro   reg
        lda     *FPT
        mov     a,reg
        incd    FPT
        endm

; FA / FB = the float at FPT; FPT advances past it.
unpack_a:
        UNPK    FAS
        UNPK    FAX
        UNPK    FA0
        UNPK    FA1
        UNPK    FA2
        UNPK    FA3
        UNPK    FA4
        UNPK    FA5
        UNPK    FA6
        UNPK    FA7
        clr     FAXH
        clr     FA8
        rets

unpack_b:
        UNPK    FBS
        UNPK    FBX
        UNPK    FB0
        UNPK    FB1
        UNPK    FB2
        UNPK    FB3
        UNPK    FB4
        UNPK    FB5
        UNPK    FB6
        UNPK    FB7
        clr     FBXH
        clr     FB8
        rets

; Pop the top float into FA / FB.
fpa_pop:
        call    @fsp_get
        mov     %10,a
        call    @fs_need
        call    @unpack_a
        br      @fsp_put

fpb_pop:
        call    @fsp_get
        mov     %10,a
        call    @fs_need
        call    @unpack_b
        br      @fsp_put

; Round FA and push it.  THROW -43 if it is too large.
fpa_push:
        call    @fsp_get
        call    @fs_room
        sub     %10,FPT
        sbb     %0,FPTH
        call    @fsp_put
        call    @pack_a
        jc      fpa_ovf
        rets
fpa_ovf:
        mov     %-43,a
        br      @fp_err

;------------------------------------------------------ rounding, packing --
; Round FA at digit 16, half to even, from digits 17-18 (FA8) and the
; sticky.  Clears FA8.  A carry out of digit 1 gives 1000.. and X+1.
fa_round:
        mov     FA8,a
        and     %0F0h,a
        cmp     %50h,a
        jnc     frd_x           ; guard < 5: down
        jnz     frd_up          ; guard > 5: up
        mov     FA8,a
        and     %0Fh,a
        or      FSTY,a
        jnz     frd_up          ; more than half
        btjz    %1,FA7,frd_x    ; exactly half: up only if digit 16 is odd
frd_up: clrc
        dac     %1,FA7
        dac     %0,FA6
        dac     %0,FA5
        dac     %0,FA4
        dac     %0,FA3
        dac     %0,FA2
        dac     %0,FA1
        dac     %0,FA0
        jnc     frd_x
        mov     %10h,FA0        ; 99..9 + 1 = 100..0: one more digit
        inc     FAX
        adc     %0,FAXH
frd_x:  clr     FA8
        rets

; Round FA (normalized, or zero) and store it at FPT (FPT advances).
; C = 1, nothing stored, if the exponent is too large; a result below
; the range is stored as 0.
pack_a:
        mov     FA0,a
        jz      pk_zero
        call    @fa_round
        mov     FAXH,a
        jnz     pk_big
        mov     FAX,a
        jz      pk_zero
pk_st:  mov     FAS,a
        sta     *FPT
        incd    FPT
        mov     FAX,a
        sta     *FPT
        incd    FPT
        mov     FA0,a
        sta     *FPT
        incd    FPT
        mov     FA1,a
        sta     *FPT
        incd    FPT
        mov     FA2,a
        sta     *FPT
        incd    FPT
        mov     FA3,a
        sta     *FPT
        incd    FPT
        mov     FA4,a
        sta     *FPT
        incd    FPT
        mov     FA5,a
        sta     *FPT
        incd    FPT
        mov     FA6,a
        sta     *FPT
        incd    FPT
        mov     FA7,a
        sta     *FPT
        incd    FPT
        clrc
        rets
pk_big: btjo    %80h,FAXH,pk_zero ; exponent below 0: underflow, 0
        setc
        rets
pk_zero:
        call    @fa_zero
        jmp     pk_st

fa_zero:
        clr     FAS
        clr     FAXH
        clr     FAX
        clr     FA0
        clr     FA1
        clr     FA2
        clr     FA3
        clr     FA4
        clr     FA5
        clr     FA6
        clr     FA7
        clr     FA8
        rets

;------------------------------------------------------------- shifting ---
; FA one digit left (x10); a zero digit comes in at the bottom.
fa_shl1:
        mov     %4,b
fsl_l:  clrc
        rlc     FA8
        rlc     FA7
        rlc     FA6
        rlc     FA5
        rlc     FA4
        rlc     FA3
        rlc     FA2
        rlc     FA1
        rlc     FA0
        djnz    b,fsl_l
        rets

; FA one digit right; the digit that falls out goes into the sticky.
fa_shr1:
        mov     FA8,a
        and     %0Fh,a
        or      a,FSTY
        mov     %4,b
fsr_l:  clrc
        rrc     FA0
        rrc     FA1
        rrc     FA2
        rrc     FA3
        rrc     FA4
        rrc     FA5
        rrc     FA6
        rrc     FA7
        rrc     FA8
        djnz    b,fsr_l
        rets

; FB right by A digits (A >= 1); lost digits go into the sticky.
fb_shr: cmp     %19,a
        jnc     fbr1
        mov     %1,FSTY         ; all of B falls below digit 18
        clr     FB0
        clr     FB1
        clr     FB2
        clr     FB3
        clr     FB4
        clr     FB5
        clr     FB6
        clr     FB7
        clr     FB8
        rets
fbr1:   mov     a,FC1
fbr_b:  cmp     %2,FC1
        jnc     fbr_n
        or      FB8,FSTY        ; a whole byte
        mov     FB7,FB8
        mov     FB6,FB7
        mov     FB5,FB6
        mov     FB4,FB5
        mov     FB3,FB4
        mov     FB2,FB3
        mov     FB1,FB2
        mov     FB0,FB1
        clr     FB0
        sub     %2,FC1
        jmp     fbr_b
fbr_n:  mov     FC1,a
        jz      fbr_x
        mov     FB8,a           ; one digit
        and     %0Fh,a
        or      a,FSTY
        mov     %4,b
fbr_l:  clrc
        rrc     FB0
        rrc     FB1
        rrc     FB2
        rrc     FB3
        rrc     FB4
        rrc     FB5
        rrc     FB6
        rrc     FB7
        rrc     FB8
        djnz    b,fbr_l
fbr_x:  rets

; FA right by A digits (A >= 1); lost digits go into the sticky.
fa_shr: cmp     %19,a
        jnc     far1
        mov     %1,FSTY
        clr     FA0
        clr     FA1
        clr     FA2
        clr     FA3
        clr     FA4
        clr     FA5
        clr     FA6
        clr     FA7
        clr     FA8
        rets
far1:   mov     a,FC1
far_b:  cmp     %2,FC1
        jnc     far_n
        or      FA8,FSTY
        mov     FA7,FA8
        mov     FA6,FA7
        mov     FA5,FA6
        mov     FA4,FA5
        mov     FA3,FA4
        mov     FA2,FA3
        mov     FA1,FA2
        mov     FA0,FA1
        clr     FA0
        sub     %2,FC1
        jmp     far_b
far_n:  mov     FC1,a
        jz      far_x
        call    @fa_shr1
far_x:  rets

; Shift leading zero digits out of FA, lowering the exponent; all zero
; gives the number 0.
fa_norm:
        mov     %9,FC1
fan_b:  mov     FA0,a
        jnz     fan_n
        mov     FA1,FA0
        mov     FA2,FA1
        mov     FA3,FA2
        mov     FA4,FA3
        mov     FA5,FA4
        mov     FA6,FA5
        mov     FA7,FA6
        mov     FA8,FA7
        clr     FA8
        sub     %2,FAX
        sbb     %0,FAXH
        djnz    FC1,fan_b
        br      @fa_zero
fan_n:  and     %0F0h,a
        jnz     fan_x
        call    @fa_shl1
        sub     %1,FAX
        sbb     %0,FAXH
fan_x:  rets

; FA = 0 - FA (ten's complement of the 18 digits)
fa_neg: mov     %99h,a
        sub     FA8,a
        mov     a,FA8
        mov     %99h,a
        sub     FA7,a
        mov     a,FA7
        mov     %99h,a
        sub     FA6,a
        mov     a,FA6
        mov     %99h,a
        sub     FA5,a
        mov     a,FA5
        mov     %99h,a
        sub     FA4,a
        mov     a,FA4
        mov     %99h,a
        sub     FA3,a
        mov     a,FA3
        mov     %99h,a
        sub     FA2,a
        mov     a,FA2
        mov     %99h,a
        sub     FA1,a
        mov     a,FA1
        mov     %99h,a
        sub     FA0,a
        mov     a,FA0
        clrc
        dac     %1,FA8
        dac     %0,FA7
        dac     %0,FA6
        dac     %0,FA5
        dac     %0,FA4
        dac     %0,FA3
        dac     %0,FA2
        dac     %0,FA1
        dac     %0,FA0
        rets

; exchange FA and FB (sign, exponent, digits)
f_swap: mov     %12,b
fsw_l:  lda     @3(b)
        mov     a,FC1
        lda     @15(b)
        sta     @3(b)
        mov     FC1,a
        sta     @15(b)
        djnz    b,fsw_l
        rets

; FA = FB
fb_to_fa:
        mov     %12,b
fbt_l:  lda     @15(b)
        sta     @3(b)
        djnz    b,fbt_l
        rets

;------------------------------------------------------------- add, sub ---
; FA = FA - FB / FA + FB.  Operands as unpacked (FA8 = FB8 = 0); the
; result is normalized with guard digits and sticky, ready for rounding.
fsub:   mov     FBX,a
        jz      fadd
        xor     %80h,FBS
fadd:   clr     FSTY
        mov     FBX,a
        jz      fad_x           ; A + 0
        mov     FAX,a
        jnz     fad1
        br      @fb_to_fa       ; 0 + B
fad1:   cmp     FBX,a
        jc      fad2
        call    @f_swap         ; A gets the larger exponent
fad2:   mov     FAX,a
        sub     FBX,a
        jz      fad3
        call    @fb_shr         ; line B up with A
fad3:   mov     FAS,a
        xor     FBS,a
        jn      fad_s
        clrc                    ; same signs: add the digits
        dac     FB8,FA8
        dac     FB7,FA7
        dac     FB6,FA6
        dac     FB5,FA5
        dac     FB4,FA4
        dac     FB3,FA3
        dac     FB2,FA2
        dac     FB1,FA1
        dac     FB0,FA0
        jnc     fad_x
        call    @fa_shr1        ; carry: one digit more
        or      %10h,FA0
        inc     FAX
        adc     %0,FAXH
fad_x:  rets
fad_s:  mov     FSTY,a          ; signs differ: A - B, borrowing one unit
        jnz     fads1           ;   if B lost digits (MOV cleared C)
        setc
fads1:  dsb     FB8,FA8
        dsb     FB7,FA7
        dsb     FB6,FA6
        dsb     FB5,FA5
        dsb     FB4,FA4
        dsb     FB3,FA3
        dsb     FB2,FA2
        dsb     FB1,FA1
        dsb     FB0,FA0
        jc      fads2
        call    @fa_neg         ; |B| > |A| (equal exponents): B's sign
        mov     FBS,FAS
fads2:  br      @fa_norm

;------------------------------------------------------------- multiply ---
; FA = FA * FB.  The digits of A (the multiplier) go to FMB and are taken a
; byte at a time from the last: the accumulator gets B added (low digit)
; times and 10B added (high digit) times, then drops its last byte into
; the guard digits and the sticky.
MCNT    regdef  4               ; registers during the loop:
MG      regdef  5               ;   the byte dropped last (guard digits)
MA0     regdef  6               ;   accumulator, 9 bytes, r6-r14
MA1     regdef  7
MA2     regdef  8
MA3     regdef  9
MA4     regdef  10
MA5     regdef  11
MA6     regdef  12
MA7     regdef  13
MA8     regdef  14
MM0     regdef  15              ;   B, 8 bytes, r15-r22
MM1     regdef  16
MM2     regdef  17
MM3     regdef  18
MM4     regdef  19
MM5     regdef  20
MM6     regdef  21
MM7     regdef  22
MX0     regdef  23              ;   10 B, 9 bytes, r23-r31
MX1     regdef  24
MX2     regdef  25
MX3     regdef  26
MX4     regdef  27
MX5     regdef  28
MX6     regdef  29
MX7     regdef  30
MX8     regdef  31
FMSAVE  equ     FA_D            ; sign and exponent while the loop runs
FMSTY   equ     FMB+8           ; sticky while the loop runs
FMBYTE  equ     FMB+9           ; the multiplier byte

fmul:   mov     FAX,a
        jz      fmu_z
        mov     FBX,a
        jnz     fmu1
fmu_z:  br      @fa_zero
fmu1:   mov     FAS,a
        xor     FBS,a
        sta     @FMSAVE
        add     FBX,FAX         ; exponent: A + B - 128
        adc     %0,FAXH
        sub     %128,FAX
        sbb     %0,FAXH
        mov     FAXH,a
        sta     @FMSAVE+1
        mov     FAX,a
        sta     @FMSAVE+2
        mov     %8,b            ; the factor with more trailing zero bytes
fmz_l:  lda     @FA0ADR-1(b)    ;   becomes the multiplier: 10, 0.5 and
        mov     a,FC1           ;   small integers multiply fast
        lda     @FB0ADR-1(b)
        or      FC1,a
        jnz     fmz_d
        djnz    b,fmz_l
fmz_d:  lda     @FB0ADR-1(b)
        jnz     fmz_x
        mov     %8,b
fmz_s:  lda     @FA0ADR-1(b)
        mov     a,FC1
        lda     @FB0ADR-1(b)
        sta     @FA0ADR-1(b)
        mov     FC1,a
        sta     @FB0ADR-1(b)
        djnz    b,fmz_s
fmz_x:  mov     %8,b            ; the multiplier's digits to FMB
fmu_c:  lda     @FA0ADR-1(b)
        sta     @FMB-1(b)
        djnz    b,fmu_c
        mov     FB0,MM0         ; B to r15-r22 (r19-r26 ascending)
        mov     FB1,MM1
        mov     FB2,MM2
        mov     FB3,MM3
        mov     FB4,MM4
        mov     FB5,MM5
        mov     FB6,MM6
        mov     FB7,MM7
        clr     MX0             ; 10 B
        mov     MM0,MX1
        mov     MM1,MX2
        mov     MM2,MX3
        mov     MM3,MX4
        mov     MM4,MX5
        mov     MM5,MX6
        mov     MM6,MX7
        mov     MM7,MX8
        mov     %4,b
fmx_l:  clrc
        rlc     MX8
        rlc     MX7
        rlc     MX6
        rlc     MX5
        rlc     MX4
        rlc     MX3
        rlc     MX2
        rlc     MX1
        rlc     MX0
        djnz    b,fmx_l
        mov     %9,b            ; accumulator 0
fmu_0:  clr     a
        sta     @MA0ADR-1(b)
        djnz    b,fmu_0
        clr     MG
        sta     @FMSTY
        mov     %8,b            ; zero bytes at the end are skipped (the
fmu_k:  lda     @FMB-1(b)       ;   accumulator is still 0 there)
        jnz     fmu_l
        djnz    b,fmu_k
fmu_l:  lda     @FMB-1(b)
        sta     @FMBYTE
        and     %0Fh,a
        jz      fmu_h
        mov     a,MCNT
fmu_a:  clrc                    ; + B, low digit times
        dac     MM7,MA8
        dac     MM6,MA7
        dac     MM5,MA6
        dac     MM4,MA5
        dac     MM3,MA4
        dac     MM2,MA3
        dac     MM1,MA2
        dac     MM0,MA1
        dac     %0,MA0
        djnz    MCNT,fmu_a
fmu_h:  lda     @FMBYTE
        swap    a
        and     %0Fh,a
        jz      fmu_s
        mov     a,MCNT
fmu_b:  clrc                    ; + 10 B, high digit times
        dac     MX8,MA8
        dac     MX7,MA7
        dac     MX6,MA6
        dac     MX5,MA5
        dac     MX4,MA4
        dac     MX3,MA3
        dac     MX2,MA2
        dac     MX1,MA1
        dac     MX0,MA0
        djnz    MCNT,fmu_b
fmu_s:  mov     MG,a            ; drop the last byte: the old guard byte
        jz      fmu_t           ;   to the sticky
        sta     @FMSTY
fmu_t:  mov     MA8,MG
        mov     MA7,MA8
        mov     MA6,MA7
        mov     MA5,MA6
        mov     MA4,MA5
        mov     MA3,MA4
        mov     MA2,MA3
        mov     MA1,MA2
        mov     MA0,MA1
        clr     MA0
        djnz    b,fmu_l
        mov     MG,FA8          ; the top 16 digits are already in FA0-FA7
        lda     @FMSTY
        mov     a,FSTY
        lda     @FMSAVE
        mov     a,FAS
        lda     @FMSAVE+1
        mov     a,FAXH
        lda     @FMSAVE+2
        mov     a,FAX
        mov     FA0,a
        and     %0F0h,a
        jnz     fmu_x
        call    @fa_shl1        ; 0.1 <= product < 1: one digit up
        sub     %1,FAX
        sbb     %0,FAXH
fmu_x:  rets

;--------------------------------------------------------------- divide ---
; FA = FA / FB, by long division: 18 quotient digits into FMB, the
; remainder decides the sticky.
fdiv:   mov     FBX,a
        jnz     fdv1
        mov     %-42,a
        br      @fp_err
fdv1:   mov     FAX,a
        jnz     fdv2
        rets                    ; 0 / B = 0
fdv2:   mov     FAS,a
        xor     FBS,a
        mov     a,FAS
        sub     FBX,FAX         ; exponent: A - B + 128
        sbb     %0,FAXH
        add     %128,FAX
        adc     %0,FAXH
        mov     FA7,FA8         ; R = A's digits as an integer in FA1-FA8,
        mov     FA6,FA7         ; D = B's in FB1-FB8
        mov     FA5,FA6
        mov     FA4,FA5
        mov     FA3,FA4
        mov     FA2,FA3
        mov     FA1,FA2
        mov     FA0,FA1
        clr     FA0
        mov     FB7,FB8
        mov     FB6,FB7
        mov     FB5,FB6
        mov     FB4,FB5
        mov     FB3,FB4
        mov     FB2,FB3
        mov     FB1,FB2
        mov     FB0,FB1
        clr     FB0
        call    @r_ge_d
        jnc     fdv3
        inc     FAX             ; R >= D: the quotient is 1 .. 9.99
        adc     %0,FAXH
        jmp     fdv4
fdv3:   call    @fa_shl1        ; R < D: divide 10R instead
fdv4:   clr     FBXH            ; FMB index
fdv_l:  call    @fdv_dig
        swap    a
        mov     a,FBX
        call    @fdv_dig
        or      FBX,a
        mov     FBXH,b
        sta     @FMB(b)
        inc     FBXH
        cmp     %9,FBXH
        jnz     fdv_l
        mov     FA0,a           ; sticky: the remainder is not 0
        or      FA1,a
        or      FA2,a
        or      FA3,a
        or      FA4,a
        or      FA5,a
        or      FA6,a
        or      FA7,a
        or      FA8,a
        mov     a,FSTY
        mov     %9,b
fdv_c:  lda     @FMB-1(b)
        sta     @FA0ADR-1(b)
        djnz    b,fdv_c
        rets

; A = how many times D fits into R (R < 10D); R = (R - A*D) * 10
fdv_dig:
        clr     FBS
fdd_l:  setc
        dsb     FB8,FA8
        dsb     FB7,FA7
        dsb     FB6,FA6
        dsb     FB5,FA5
        dsb     FB4,FA4
        dsb     FB3,FA3
        dsb     FB2,FA2
        dsb     FB1,FA1
        dsb     FB0,FA0
        jnc     fdd_r
        inc     FBS
        jmp     fdd_l
fdd_r:  clrc                    ; one too many: add D back
        dac     FB8,FA8
        dac     FB7,FA7
        dac     FB6,FA6
        dac     FB5,FA5
        dac     FB4,FA4
        dac     FB3,FA3
        dac     FB2,FA2
        dac     FB1,FA1
        dac     FB0,FA0
        call    @fa_shl1
        mov     FBS,a
        rets

; C = 1 if FA0-FA8 >= FB0-FB8
r_ge_d: mov     FA0,a
        cmp     FB0,a
        jnz     rgd_x
        mov     FA1,a
        cmp     FB1,a
        jnz     rgd_x
        mov     FA2,a
        cmp     FB2,a
        jnz     rgd_x
        mov     FA3,a
        cmp     FB3,a
        jnz     rgd_x
        mov     FA4,a
        cmp     FB4,a
        jnz     rgd_x
        mov     FA5,a
        cmp     FB5,a
        jnz     rgd_x
        mov     FA6,a
        cmp     FB6,a
        jnz     rgd_x
        mov     FA7,a
        cmp     FB7,a
        jnz     rgd_x
        mov     FA8,a
        cmp     FB8,a
rgd_x:  rets

;---------------------------------------------------------- square root ---
; Digit by digit: R = R*100 + next pair of digits; then T = 20Y+1, 20Y+3,
; ... is taken from R while it fits, the count being the next digit of the
; root Y.  17 digits are found; the remainder gives the sticky.
SQR0    regdef  5               ; R: 10 bytes, r5-r14
SQR1    regdef  6
SQR2    regdef  7
SQR3    regdef  8
SQR4    regdef  9
SQR5    regdef  10
SQR6    regdef  11
SQR7    regdef  12
SQR8    regdef  13
SQR9    regdef  14
SQT0    regdef  15              ; T: 10 bytes, r15-r24
SQT1    regdef  16
SQT2    regdef  17
SQT3    regdef  18
SQT4    regdef  19
SQT5    regdef  20
SQT6    regdef  21
SQT7    regdef  22
SQT8    regdef  23
SQT9    regdef  24
SQK     regdef  25              ; digit number 0..16
SQD     regdef  26              ; the digit
SQX     regdef  27              ; exponent of the result

fsqrt:  mov     FAX,a
        jnz     fsq1
        rets                    ; sqrt 0 = 0
fsq1:   mov     FAS,a
        jz      fsq2
        mov     %-46,a
        br      @fp_err
fsq2:   btjz    %1,FAX,fsq3     ; odd exponent: digits right one place
        inc     FAX
        adc     %0,FAXH
        call    @fa_shr1
fsq3:   clrc                    ; exponent X/2 + 64
        rrc     FAXH
        rrc     FAX
        add     %64,FAX
        mov     FAX,SQX
        mov     %9,b            ; the digit pairs to FMB
fsq_c:  lda     @FA0ADR-1(b)
        sta     @FMB-1(b)
        djnz    b,fsq_c
        mov     %20,b           ; R = 0, T = 1 (r5-r24)
fsq_z:  clr     a
        sta     @4(b)
        djnz    b,fsq_z
        mov     %1,SQT9
        clr     SQK
fsq_l:  mov     SQR1,SQR0       ; R = R * 100 + pair
        mov     SQR2,SQR1
        mov     SQR3,SQR2
        mov     SQR4,SQR3
        mov     SQR5,SQR4
        mov     SQR6,SQR5
        mov     SQR7,SQR6
        mov     SQR8,SQR7
        mov     SQR9,SQR8
        clr     SQR9
        mov     SQK,b
        cmp     %9,b
        jc      fsq_p
        lda     @FMB(b)
        mov     a,SQR9
fsq_p:  clr     SQD
fsq_t:  setc                    ; R - T
        dsb     SQT9,SQR9
        dsb     SQT8,SQR8
        dsb     SQT7,SQR7
        dsb     SQT6,SQR6
        dsb     SQT5,SQR5
        dsb     SQT4,SQR4
        dsb     SQT3,SQR3
        dsb     SQT2,SQR2
        dsb     SQT1,SQR1
        dsb     SQT0,SQR0
        jnc     fsq_r
        inc     SQD
        clrc                    ; T += 2
        dac     %2,SQT9
        dac     %0,SQT8
        dac     %0,SQT7
        dac     %0,SQT6
        dac     %0,SQT5
        dac     %0,SQT4
        dac     %0,SQT3
        dac     %0,SQT2
        dac     %0,SQT1
        dac     %0,SQT0
        jmp     fsq_t
fsq_r:  clrc                    ; one too many: add T back
        dac     SQT9,SQR9
        dac     SQT8,SQR8
        dac     SQT7,SQR7
        dac     SQT6,SQR6
        dac     SQT5,SQR5
        dac     SQT4,SQR4
        dac     SQT3,SQR3
        dac     SQT2,SQR2
        dac     SQT1,SQR1
        dac     SQT0,SQR0
        mov     SQK,a           ; digit K of the root into FMB (2 a byte;
        clrc                    ;   pair K/2 has been used already)
        rrc     a
        mov     a,b
        btjo    %1,SQK,fsq_lo
        mov     SQD,a
        swap    a
        sta     @FMB(b)
        jmp     fsq_n
fsq_lo: lda     @FMB(b)
        or      SQD,a
        sta     @FMB(b)
fsq_n:  and     %0FEh,SQT9      ; T = (T - 1) * 10 + 1  (T is odd)
        mov     %4,b
fsq_s:  clrc
        rlc     SQT9
        rlc     SQT8
        rlc     SQT7
        rlc     SQT6
        rlc     SQT5
        rlc     SQT4
        rlc     SQT3
        rlc     SQT2
        rlc     SQT1
        rlc     SQT0
        djnz    b,fsq_s
        or      %1,SQT9
        inc     SQK
        cmp     %17,SQK
        jz      fsq_e
        br      @fsq_l
fsq_e:  mov     SQR0,a          ; sticky: the remainder is not 0
        or      SQR1,a
        or      SQR2,a
        or      SQR3,a
        or      SQR4,a
        or      SQR5,a
        or      SQR6,a
        or      SQR7,a
        or      SQR8,a
        or      SQR9,a
        mov     a,FSTY
        mov     %9,b            ; 17 digits (and a 0) to FA
fsq_m:  lda     @FMB-1(b)
        sta     @FA0ADR-1(b)
        djnz    b,fsq_m
        clr     FAS
        clr     FAXH
        mov     SQX,FAX
        rets

;---------------------------------------------------------- conversions ---
; FA = the signed 32-bit integer at FA_D (high cell first)
fa_from_d:
        lda     @FA_D
        mov     a,FB0
        lda     @FA_D+1
        mov     a,FB1
        lda     @FA_D+2
        mov     a,FB2
        lda     @FA_D+3
        mov     a,FB3
        call    @fa_zero
        btjz    %80h,FB0,ffd1
        mov     %80h,FAS
        inv     FB0
        inv     FB1
        inv     FB2
        inv     FB3
        add     %1,FB3
        adc     %0,FB2
        adc     %0,FB1
        adc     %0,FB0
ffd1:   mov     %32,FC1         ; FA = FA * 2 + next bit, in BCD
ffd_l:  clrc
        rlc     FB3
        rlc     FB2
        rlc     FB1
        rlc     FB0
        dac     FA7,FA7
        dac     FA6,FA6
        dac     FA5,FA5
        dac     FA4,FA4
        dac     FA3,FA3
        djnz    FC1,ffd_l
        mov     %144,FAX        ; an integer in the last 10 of 16 digits
        br      @fa_norm

; FA_D = FA truncated to a signed 32-bit integer.  C = 1 if it does not fit.
fa_to_d:
        clr     FB0
        clr     FB1
        clr     FB2
        clr     FB3
        clr     FB4
        mov     FAX,a
        jz      ftd_st
        sub     %128,a          ; integer digits
        jn      ftd_st
        jz      ftd_st
        cmp     %11,a
        jc      ftd_ov
        mov     a,FC1
        clr     FBS             ; digit index
ftd_l:  mov     FBS,a
        clrc
        rrc     a
        mov     a,b
        lda     @FA0ADR(b)
        btjo    %1,FBS,ftd_d
        swap    a
ftd_d:  and     %0Fh,a
        mov     a,FBXH          ; acc = acc * 10 + digit (40 bits)
        mov     FB4,a
        mpy     %10,a
        mov     b,FB4
        mov     a,FBX
        mov     FB3,a
        mpy     %10,a
        add     FBX,b
        adc     %0,a
        mov     b,FB3
        mov     a,FBX
        mov     FB2,a
        mpy     %10,a
        add     FBX,b
        adc     %0,a
        mov     b,FB2
        mov     a,FBX
        mov     FB1,a
        mpy     %10,a
        add     FBX,b
        adc     %0,a
        mov     b,FB1
        mov     a,FBX
        mov     FB0,a
        mpy     %10,a
        add     FBX,b
        mov     b,FB0
        add     FBXH,FB4
        adc     %0,FB3
        adc     %0,FB2
        adc     %0,FB1
        adc     %0,FB0
        inc     FBS
        djnz    FC1,ftd_l
        mov     FB0,a
        jnz     ftd_ov
        btjz    %80h,FB1,ftd_ok
        mov     FAS,a           ; 2^31 and more: only -2^31 fits
        jz      ftd_ov
        mov     FB1,a
        cmp     %80h,a
        jnz     ftd_ov
        mov     FB2,a
        or      FB3,a
        or      FB4,a
        jnz     ftd_ov
ftd_ok: mov     FAS,a
        jz      ftd_st
        inv     FB1
        inv     FB2
        inv     FB3
        inv     FB4
        add     %1,FB4
        adc     %0,FB3
        adc     %0,FB2
        adc     %0,FB1
ftd_st: mov     FB1,a
        sta     @FA_D
        mov     FB2,a
        sta     @FA_D+1
        mov     FB3,a
        sta     @FA_D+2
        mov     FB4,a
        sta     @FA_D+3
        clrc
        rets
ftd_ov: setc
        rets

; FA to an integer: FA_MODE 0 toward zero, 1 down (FLOOR), 2 nearest even.
; The digits are moved so that the integer ends at digit 16; the
; fraction becomes the guard digits and sticky, and fa_round does the rest.
fa_int: mov     FAX,a
        jz      fai_x
        sub     %128,a
        jn      fai1            ; |x| < 0.1
        cmp     %16,a
        jnc     fai1
fai_x:  rets                    ; 16 or more integer digits: nothing to do
fai1:   mov     a,b
        mov     %16,a
        sub     b,a             ; shift 16 - E places (1..143)
        mov     %144,FAX
        clr     FSTY
        call    @fa_shr
        lda     @FA_MODE
        jz      fai_t
        dec     a
        jnz     fai_r
        mov     FAS,a           ; floor: away from zero if negative and inexact
        jz      fai_t
        mov     FA8,a
        or      FSTY,a
        jz      fai_r
        mov     %99h,FA8
        jmp     fai_r
fai_t:  clr     FA8
        clr     FSTY
fai_r:  call    @fa_round
        clr     FSTY
        br      @fa_norm

;------------------------------------------------- FP stack, VM side (X) --
; Words that only move floats use X, Y and T1-T4 and leave the VM alone.
; X = FP stack pointer; THROW -45 unless A bytes are on the stack.
fsp_need:
        mov     a,b
        lda     @V_FSP
        mov     a,XH
        lda     @V_FSP+1
        mov     a,X
        mov     %lo(FSTK_TOP),a
        sub     X,a
        cmp     b,a
        jnc     fsn_e2
        rets
fsn_e2: mov     %-45,a
        br      @fp_err

; X = FP stack pointer - 10 (a new top); THROW -44 if the stack is full.
fsp_room:
        lda     @V_FSP
        mov     a,XH
        lda     @V_FSP+1
        mov     a,X
        mov     %lo(FSTK_TOP),a
        sub     X,a
        cmp     %FSTK_N*10-9,a
        jc      fsr_e2
        sub     %10,X
        sbb     %0,XH
        rets
fsr_e2: mov     %-44,a
        br      @fp_err

; FP stack pointer = X
fsp_setx:
        mov     XH,a
        sta     @V_FSP
        mov     X,a
        sta     @V_FSP+1
        rets

; 10 bytes from X to Y; both advance
fmov10: mov     %10,b
fm10_l: lda     *X
        sta     *Y
        incd    X
        incd    Y
        djnz    b,fm10_l
        rets

; push the float at Y
fpush_y:
        call    @fsp_room
        call    @fsp_setx
        movd    Y,T1
        movd    X,Y
        movd    T1,X
        br      @fmov10

; Compare the floats at X (r1) and Y (r2): A = FFh if r1 < r2, 0 if equal,
; 1 if r1 > r2.
fcmp:   lda     *X
        mov     a,T1            ; sign of r1
        lda     *Y
        cmp     T1,a
        jz      fcm_s
        mov     T1,a            ; signs differ
        jz      fcm_gt
        jmp     fcm_lt
fcm_s:  mov     %9,T3
fcm_l:  incd    X
        incd    Y
        lda     *X
        mov     a,T4
        lda     *Y
        cmp     T4,a
        jnz     fcm_d
        djnz    T3,fcm_l
        clr     a
        rets
fcm_d:  jc      fcm_m           ; |r1| < |r2|
        mov     T1,a
        jz      fcm_gt
        jmp     fcm_lt
fcm_m:  mov     T1,a
        jz      fcm_lt
fcm_gt: mov     %1,a
        rets
fcm_lt: mov     %0FFh,a
        rets

;------------------------------------------------- helpers for the words --
; Round FA after an operation inside a longer computation: 16 digits,
; below the range 0, above it THROW -43.
fa_fix: mov     FA0,a
        jz      ffx_z
        call    @fa_round
        mov     FAXH,a
        jnz     ffx_r
        mov     FAX,a
        jz      ffx_z
        rets
ffx_r:  btjo    %80h,FAXH,ffx_z
        br      @fpa_ovf
ffx_z:  br      @fa_zero

; FA / FB = the float at FA_ADDR, which advances
pl_ca:  call    @pl_ptr
        call    @unpack_a
        jmp     pl_put
pl_cb:  call    @pl_ptr
        call    @unpack_b
pl_put: mov     FPTH,a
        sta     @FA_ADDR
        mov     FPT,a
        sta     @FA_ADDR+1
        rets
pl_ptr: lda     @FA_ADDR
        mov     a,FPTH
        lda     @FA_ADDR+1
        mov     a,FPT
        rets

; (POLY) ( addr n -- ) ( F: x -- p )  Horner's rule over n+1 coefficients
; at addr, highest power first: p = (..(c_n x + c_n-1) x + ..) x + c_0
;@word (POLY) x_poly
x_poly: mov     TOS,a
        sta     @FA_MODE
        DPOP
        mov     TOSH,a
        sta     @FA_ADDR
        mov     TOS,a
        sta     @FA_ADDR+1
        DPOP
        call    @fp_enter
        call    @fsp_get
        mov     %10,a
        call    @fs_need
        call    @pl_ca          ; FA = c_n
pl_l:   lda     @FA_MODE
        jz      pl_x
        dec     a
        sta     @FA_MODE
        call    @fsp_get        ; FA = FA * x
        call    @unpack_b
        call    @fmul
        call    @fa_fix
        call    @pl_cb          ; FA = FA + c_i
        call    @fadd
        call    @fa_fix
        jmp     pl_l
pl_x:   call    @fsp_get        ; the result replaces x
        call    @pack_a
        jnc     pl_ok
        br      @fpa_ovf
pl_ok:  br      @fp_next

; (F10*) ( n -- ) ( F: r -- r*10^n )
;@word (F10*) x_f10star
x_f10star:
        mov     TOSH,a
        sta     @FA_U
        mov     TOS,a
        sta     @FA_U+1
        DPOP
        call    @fp_enter
        call    @fpa_pop
        mov     FAX,a
        jz      f10_p
        lda     @FA_U           ; |n| beyond 999 counts as 999
        jn      f10_m
        cmp     %3,a
        jnc     f10_a
        mov     %3,a
        sta     @FA_U
        mov     %0E7h,a
        sta     @FA_U+1
        jmp     f10_a
f10_m:  cmp     %0FCh,a
        jc      f10_a
        mov     %0FCh,a
        sta     @FA_U
        mov     %19h,a
        sta     @FA_U+1
f10_a:  lda     @FA_U+1
        mov     a,FC1
        lda     @FA_U
        mov     a,FBS
        add     FC1,FAX
        adc     FBS,FAXH
f10_p:  br      @fw_push

; (FSPLIT) ( -- n ) ( F: r -- m )  r = m * 10^n with 0.1 <= |m| < 1 (0: 0 0)
;@word (FSPLIT) x_fsplit
x_fsplit:
        mov     %10,a
        call    @fsp_need
        movd    X,Y
        incd    Y
        lda     *Y
        mov     a,T1            ; T1 = exponent byte
        jz      fspl1
        mov     %128,a
        sta     *Y
fspl1:  DPUSH
        clr     TOSH
        mov     T1,TOS
        jz      fspl2
        sub     %128,TOS
        sbb     %0,TOSH
fspl2:  NEXT

;================================================================ words ===
        header  "F+",x_fplus
        call    @fp_enter
        call    @fpb_pop
        call    @fpa_pop
        call    @fadd
fw_push:
        call    @fpa_push
        br      @fp_next

        header  "F-",x_fminus
        call    @fp_enter
        call    @fpb_pop
        call    @fpa_pop
        call    @fsub
        jmp     fw_push

        header  "F*",x_fstar
        call    @fp_enter
        call    @fpb_pop
        call    @fpa_pop
        call    @fmul
        jmp     fw_push

        header  "F/",x_fslash
        call    @fp_enter
        call    @fpb_pop
        call    @fpa_pop
        call    @fdiv
        jmp     fw_push

        header  "FSQRT",x_fsqrt
        call    @fp_enter
        call    @fpa_pop
        call    @fsqrt
        jmp     fw_push

; D>F ( d -- ) ( F: -- r )
        header  "D>F",x_dtof
        mov     TOSH,a
        sta     @FA_D
        mov     TOS,a
        sta     @FA_D+1
        DPOP
        mov     TOSH,a
        sta     @FA_D+2
        mov     TOS,a
        sta     @FA_D+3
        DPOP
        call    @fp_enter
        call    @fa_from_d
        jmp     fw_push

; F>D ( -- d ) ( F: r -- )  truncates toward zero; -11 if it does not fit
        header  "F>D",x_ftod
        call    @fp_enter
        call    @fpa_pop
        call    @fa_to_d
        jnc     ftd1
        mov     %-11,a
        br      @fp_err
ftd1:   call    @fp_leave
        DPUSH
        lda     @FA_D+2
        mov     a,TOSH
        lda     @FA_D+3
        mov     a,TOS
        DPUSH
        lda     @FA_D
        mov     a,TOSH
        lda     @FA_D+1
        mov     a,TOS
        NEXT

        header  "FTRUNC",x_ftrunc
        clr     a
fint_w: sta     @FA_MODE
        call    @fp_enter
        call    @fpa_pop
        call    @fa_int
        jmp     fw_push

        header  "FLOOR",x_floor
        mov     %1,a
        jmp     fint_w

        header  "FROUND",x_fround
        mov     %2,a
        jmp     fint_w

; REPRESENT ( c-addr u -- n flag1 flag2 ) ( F: r -- )
; The u most significant digits of r, rounded (half even), as characters
; at c-addr; n is the decimal exponent with the point before the first
; digit, flag1 true if r < 0.  Zero gives u zeros and n = 1.
        header  "REPRESENT",x_represent
        mov     TOSH,a
        sta     @FA_U
        mov     TOS,a
        sta     @FA_U+1
        DPOP
        mov     TOSH,a
        sta     @FA_ADDR
        mov     TOS,a
        sta     @FA_ADDR+1
        call    @fp_enter
        call    @fpa_pop
        lda     @FA_U           ; more than 255 digits: 255
        jz      rep1
        mov     %255,a
        sta     @FA_U+1
rep1:   mov     FAX,a
        jnz     rep2
        mov     %129,FAX        ; zero: "000..." and n = 1
        jmp     rep4
rep2:   lda     @FA_U+1         ; fewer than 16 digits: round at digit u
        cmp     %16,a
        jc      rep4
        mov     a,b
        mov     %16,a
        sub     b,a
        add     a,FAX           ; (16 - u) places right, then round
        adc     %0,FAXH
        clr     FSTY
        call    @fa_shr
        call    @fa_round
        call    @fa_norm        ; back up: a carry shows in the exponent
rep4:   lda     @FA_ADDR
        mov     a,FPTH
        lda     @FA_ADDR+1
        mov     a,FPT
        clr     FC1             ; digit index
rep_l:  lda     @FA_U+1
        cmp     FC1,a
        jz      rep_e
        mov     FC1,a
        mov     %'0',FBS        ; digits beyond 16 are 0
        cmp     %16,a
        jc      rep_s
        clrc
        rrc     a
        mov     a,b
        lda     @FA0ADR(b)
        btjo    %1,FC1,rep_d
        swap    a
rep_d:  and     %0Fh,a
        add     a,FBS
rep_s:  mov     FBS,a
        sta     *FPT
        incd    FPT
        inc     FC1
        jmp     rep_l
rep_e:  sub     %128,FAX        ; n = X - 128
        sbb     %0,FAXH
        mov     FAXH,a          ; results to FARG before the VM comes back
        sta     @FA_D
        mov     FAX,a
        sta     @FA_D+1
        mov     FAS,a
        sta     @FA_D+2
        call    @fp_leave
        lda     @FA_D           ; TOS (c-addr) becomes n
        mov     a,TOSH
        lda     @FA_D+1
        mov     a,TOS
        DPUSH
        lda     @FA_D+2         ; flag1
        mov     a,TOS
        jz      rep_f
        mov     %0FFh,TOS
rep_f:  mov     TOS,TOSH
        DPUSH
        mov     %0FFh,TOS       ; flag2: always valid
        mov     %0FFh,TOSH
        NEXT

;------------------------------------------------------- text to number ---
; (>FLOAT) ( c-addr u mode -- flag ) ( F: -- r | )
; mode 0: >FLOAT's syntax: [+-] digits [. digits] [exponent], or .digits,
;         the exponent E/e/D/d with an optional sign, or just a sign;
;         an empty or all-blank string is 0.
; mode 1: the text interpreter's: [+-] digits [. digits] E [+-] digits.
; Up to 18 significant digits are kept, the rest go to the sticky, and
; the result is rounded like any other.  Out of range: false.
FP_DEXPH regdef 19              ; parser registers (the FB area)
FP_DEXP regdef  20              ;   decimal exponent from the digits
FP_EXPH regdef  21
FP_EXP  regdef  22              ;   exponent part
FP_NDIG regdef  23              ;   digits kept
FP_FLG  regdef  24              ;   1 digit seen, 2 minus, 4 minus exponent,
FP_MODE regdef  25              ;   8 a nonzero digit seen
FP_LENH regdef  17              ; characters left
FP_LEN  regdef  18

;@word (>FLOAT) x_ptofloat
x_ptofloat:
        mov     TOS,a
        sta     @FA_MODE
        DPOP
        mov     TOSH,a
        sta     @FA_U
        mov     TOS,a
        sta     @FA_U+1
        DPOP
        mov     TOSH,a
        sta     @FA_ADDR
        mov     TOS,a
        sta     @FA_ADDR+1
        call    @fp_enter
        call    @f_parse
        call    @fp_leave
        mov     FC1,TOS
        mov     FC1,TOSH
        NEXT

f_parse:
        clr     FC1
        lda     @FA_ADDR
        mov     a,FPTH
        lda     @FA_ADDR+1
        mov     a,FPT
        lda     @FA_U
        mov     a,FP_LENH
        lda     @FA_U+1
        mov     a,FP_LEN
        lda     @FA_MODE
        mov     a,FP_MODE
        call    @fa_zero
        clr     FSTY
        mov     FP_MODE,a       ; mode 1: no blank rule
        jnz     fps0
        call    @fpr_blank
        jnz     fps0
        br      @fpr_ok         ; empty or blanks: 0
fps0:   clr     FP_DEXPH
        clr     FP_DEXP
        clr     FP_EXPH
        clr     FP_EXP
        clr     FP_NDIG
        clr     FP_FLG
        call    @fpr_peek
        cmp     %'-',a
        jnz     fps1
        or      %2,FP_FLG
        jmp     fps2
fps1:   cmp     %'+',a
        jnz     fp_int
fps2:   call    @fpr_adv
fp_int: call    @fpr_peek       ; digits before the point
        call    @fpr_digit
        jnc     fp_dot
        or      %1,FP_FLG
        call    @fpr_store
        btjz    %8,FP_FLG,fpi1
        inc     FP_DEXP         ; significant: one more before the point
        adc     %0,FP_DEXPH
fpi1:   call    @fpr_adv
        jmp     fp_int
fpf_x:  br      @fpr_fail
fp_dot: mov     FP_MODE,a
        jz      fpd1
        btjz    %1,FP_FLG,fpf_x
fpd1:   call    @fpr_peek
        cmp     %'.',a
        jnz     fp_exp
        call    @fpr_adv
fp_frc: call    @fpr_peek       ; digits after the point
        call    @fpr_digit
        jnc     fp_exp
        or      %1,FP_FLG
        btjo    %8,FP_FLG,fpf1
        mov     a,FBS
        jnz     fpf1
        sub     %1,FP_DEXP      ; a leading zero after the point
        sbb     %0,FP_DEXPH
        jmp     fpf2
fpf1:   call    @fpr_store
fpf2:   call    @fpr_adv
        jmp     fp_frc
fp_exp: btjz    %1,FP_FLG,fpf_x
        mov     FP_LEN,a
        or      FP_LENH,a
        jnz     fpe1
        mov     FP_MODE,a       ; no exponent: fine for >FLOAT only
        jnz     fpr_fail
        jmp     fp_done
fpe1:   lda     *FPT
        mov     a,FBS
        and     %0DFh,a
        cmp     %'E',a
        jz      fpe2
        mov     FP_MODE,a
        jnz     fpr_fail
        mov     FBS,a
        and     %0DFh,a
        cmp     %'D',a
        jz      fpe2
        mov     FBS,a
        cmp     %'+',a
        jz      fpe_s
        cmp     %'-',a
        jz      fpe_s
        jmp     fpr_fail
fpe2:   call    @fpr_adv
        call    @fpr_peek
        cmp     %'+',a
        jz      fpe_s
        cmp     %'-',a
        jnz     fpe_d
fpe_s:  cmp     %'-',a
        jnz     fpe_s2
        or      %4,FP_FLG
fpe_s2: call    @fpr_adv
fpe_d:  call    @fpr_peek
        call    @fpr_digit
        jnc     fpe_e
        mov     a,FBS
        cmp     %3,FP_EXPH      ; beyond 767: stop growing (out of range)
        jc      fpe_n
        mov     FP_EXP,a        ; exp = exp * 10 + digit
        mpy     %10,a
        mov     b,FP_EXP
        mov     a,FC1
        mov     FP_EXPH,a
        mpy     %10,a
        mov     b,FP_EXPH
        add     FC1,FP_EXPH
        add     FBS,FP_EXP
        adc     %0,FP_EXPH
        clr     FC1
fpe_n:  call    @fpr_adv
        jmp     fpe_d
fpe_e:  mov     FP_LEN,a        ; nothing may follow
        or      FP_LENH,a
        jnz     fpr_fail
fp_done:
        btjz    %8,FP_FLG,fpr_ok ; no nonzero digit: 0
        btjz    %4,FP_FLG,fpx1
        inv     FP_EXPH
        inv     FP_EXP
        add     %1,FP_EXP
        adc     %0,FP_EXPH
fpx1:   mov     FP_DEXP,FAX     ; X = 128 + point position + exponent
        mov     FP_DEXPH,FAXH
        add     FP_EXP,FAX
        adc     FP_EXPH,FAXH
        add     %128,FAX
        adc     %0,FAXH
        btjz    %2,FP_FLG,fpr_ok
        mov     %80h,FAS
fpr_ok: call    @fsp_get        ; push it, unless it is too large
        call    @fs_room
        sub     %10,FPT
        sbb     %0,FPTH
        call    @pack_a
        jc      fpr_fail
        sub     %10,FPT
        sbb     %0,FPTH
        call    @fsp_put
        mov     %0FFh,FC1
        rets
fpr_fail:
        clr     FC1
        rets

; Z = 1 if the string is empty or all blanks
fpr_blank:
        movd    FPT,FB1
        movd    FP_LEN,FB3
fbl_l:  mov     FB3,a
        or      FB2,a
        jz      fbl_x
        lda     *FB1
        cmp     %' ',a
        jnz     fbl_x
        incd    FB1
        decd    FB3
        jmp     fbl_l
fbl_x:  rets

; A = next character, 0 at the end
fpr_peek:
        mov     FP_LEN,a
        or      FP_LENH,a
        jz      fpk_x
        lda     *FPT
fpk_x:  rets

fpr_adv:
        incd    FPT
        decd    FP_LEN
        rets

; C = 1 and A = its value if A is a decimal digit
fpr_digit:
        sub     %'0',a
        jnc     fdg_x
        cmp     %10,a
        jnc     fdg_y
        clrc
fdg_x:  rets
fdg_y:  setc
        rets

; Keep digit A: leading zeros are dropped, 18 digits stored in FA, any
; later nonzero digit only sets the sticky.
fpr_store:
        btjo    %8,FP_FLG,fst1
        mov     a,FBS
        jz      fst_x
        or      %8,FP_FLG
fst1:   mov     a,FBS
        mov     FP_NDIG,a
        cmp     %18,a
        jnc     fst2
        mov     FBS,a
        or      a,FSTY
        rets
fst2:   clrc
        rrc     a
        mov     a,b
        mov     FBS,a
        btjo    %1,FP_NDIG,fst3
        swap    a
fst3:   mov     a,FC1
        lda     @FA0ADR(b)
        or      FC1,a
        sta     @FA0ADR(b)
        clr     FC1
        inc     FP_NDIG
fst_x:  rets

;------------------------------------------------------ moving floats ------
        header  "FDROP",x_fdrop
        mov     %10,a
        call    @fsp_need
fdr1:   add     %10,X
        adc     %0,XH
        call    @fsp_setx
        NEXT

        header  "FDUP",x_fdup
        mov     %10,a
        call    @fsp_need
        movd    X,Y
        call    @fpush_y
        NEXT

        header  "FOVER",x_fover
        mov     %20,a
        call    @fsp_need
        movd    X,Y
        add     %10,Y
        adc     %0,YH
        call    @fpush_y
        NEXT

; FPICK ( u -- ) ( F: r_u .. r_0 -- r_u .. r_0 r_u )
        header  "FPICK",x_fpick
        mov     TOSH,a
        jnz     fpk_e
        mov     TOS,a
        cmp     %FSTK_N,a
        jc      fpk_e
        inc     a
        mpy     %10,a
        mov     b,a
        call    @fsp_need
        mov     TOS,a
        mpy     %10,a
        movd    X,Y
        add     b,Y
        adc     %0,YH
        call    @fpush_y
        DPOP
        NEXT
fpk_e:  mov     %-45,a
        br      @fp_err

        header  "FSWAP",x_fswap
        mov     %20,a
        call    @fsp_need
        movd    X,Y
        add     %10,Y
        adc     %0,YH
        mov     %10,b
fsx_l:  lda     *X
        mov     a,T1
        lda     *Y
        sta     *X
        mov     T1,a
        sta     *Y
        incd    X
        incd    Y
        djnz    b,fsx_l
        NEXT

; FROT ( F: r1 r2 r3 -- r2 r3 r1 )
        header  "FROT",x_frot
        mov     %30,a
        call    @fsp_need       ; X -> r3, r2 at +10, r1 at +20
        mov     %10,T2
frt_l:  movd    X,Y
        lda     *Y
        mov     a,T1            ; r3 byte
        add     %10,Y
        adc     %0,YH
        lda     *Y
        mov     a,T3            ; r2 byte
        mov     T1,a
        sta     *Y              ; middle slot <- r3
        add     %10,Y
        adc     %0,YH
        lda     *Y
        mov     a,T1            ; r1 byte
        mov     T3,a
        sta     *Y              ; bottom slot <- r2
        mov     T1,a
        sta     *X              ; top slot <- r1
        incd    X
        djnz    T2,frt_l
        NEXT

        header  "FDEPTH",x_fdepth
        DPUSH
        lda     @V_FSP+1
        mov     a,b
        mov     %lo(FSTK_TOP),a
        sub     b,a
        clr     b
fdp_l:  sub     %10,a
        jnc     fdp_x
        inc     b
        jmp     fdp_l
fdp_x:  mov     b,TOS
        clr     TOSH
        NEXT

        header  "F@",x_ffetch
        movd    TOS,Y
        call    @fpush_y
        DPOP
        NEXT

        header  "F!",x_fstore
        mov     %10,a
        call    @fsp_need
        movd    TOS,Y
        call    @fmov10
        call    @fsp_setx
        DPOP
        NEXT

        header  "FNEGATE",x_fnegate
        mov     %10,a
        call    @fsp_need
        movd    X,Y
        incd    Y
        lda     *Y              ; 0 stays 0
        jz      fng_x
        lda     *X
        xor     %80h,a
        sta     *X
fng_x:  NEXT

        header  "FABS",x_fabs
        mov     %10,a
        call    @fsp_need
        clr     a
        sta     *X
        NEXT

        header  "F0=",x_fzeq
        mov     %10,a
        call    @fsp_need
        movd    X,Y
        incd    Y
        lda     *Y
fz_r:   mov     a,T1            ; T1 = 0 for true
        add     %10,X
        adc     %0,XH
        call    @fsp_setx
        DPUSH
        mov     T1,a
        jz      fz_t
        br      @p_false
fz_t:   br      @p_true

        header  "F0<",x_fzlt
        mov     %10,a
        call    @fsp_need
        lda     *X
        xor     %80h,a          ; 0 if negative
        jmp     fz_r

        header  "F0>",x_fzgt
        mov     %10,a
        call    @fsp_need
        lda     *X              ; positive and not zero
        jnz     fzg_f
        movd    X,Y
        incd    Y
        lda     *Y
        jz      fzg_f
        clr     a
        jmp     fz_r
fzg_f:  mov     %1,a
        jmp     fz_r

; F< ( -- flag ) ( F: r1 r2 -- )  and friends
        header  "F<",x_flt
        mov     %0FFh,T3H       ; true when the comparison gives FFh
fc_w:   mov     %20,a
        call    @fsp_need
        movd    X,Y             ; Y -> r2
        add     %10,X           ; X -> r1
        adc     %0,XH
        movd    X,Z
        add     %10,Z           ; the new stack pointer
        adc     %0,ZH
        call    @fcmp
        mov     a,T2
        movd    Z,X
        call    @fsp_setx
        DPUSH
        mov     T2,a
        cmp     T3H,a
        jz      fcw_t
        br      @p_false
fcw_t:  br      @p_true

        header  "F>",x_fgt
        mov     %1,T3H
        jmp     fc_w

        header  "F=",x_feq
        clr     T3H
        jmp     fc_w

;--------------------------------------------- literals, constants, values --
;@word (FLIT) x_flit
x_flit: movd    IP,Y
        call    @fpush_y
        movd    X,IP            ; X has passed the 10 bytes
        NEXT

; FCONSTANT and FVALUE children: push the float in the body
dofcon: movd    W,Y
        add     %3,Y
        adc     %0,YH
        call    @fpush_y
        NEXT
dofval: jmp     dofcon

;@word FSP c_fsp
c_fsp:  br      @docon
        dw      V_FSP
;@word FSTK-TOP c_fstktop
c_fstktop:
        br      @docon
        dw      FSTK_TOP
;@word FDIG c_fdig
c_fdig: br      @docon
        dw      FDIG
;@word (PREC) c_prec
c_prec: br      @docon
        dw      V_PREC

;---------------------------------------------- big trig arguments -------
; (TDIGS) ( E fb -- up )  For (TRIGBIG) in float.fth.  FDIG holds the 16
; digits of x (characters), x = 0.d(1)..d(16) 10^E.  Works out t = x 2/pi
; column by column, p = -34..1: column p is the sum of d(a) g(E-p-a) over
; a = 1..16 (terms with E-p-a < 1 left out; g(j) is digit j of 2/pi) plus
; the carry from the column below.  The digits go as characters to fb+1-p,
; fb+35 down to fb.  If the fraction, digits fb+2.., is 1/2 or more it is
; replaced by 1 - fraction (each digit d by 9-d) and up is true.
FDIG1   equ     FDIG-1
;@word (TDIGS) x_tdigs
x_tdigs:
        mov     %16,b           ; FDIG: characters to values
td0:    lda     @FDIG1(b)
        sub     %'0',a
        sta     @FDIG1(b)
        djnz    b,td0
        movd    TOS,X
        add     %35,X
        adc     %0,XH           ; X = fb+35, the place of column -34
        DPOP                    ; TOS = E
        mov     TOS,a
        add     %34,a
        mov     a,T1            ; T1 = E - p
        clr     T2H             ; c = 0
        clr     T2
        mov     %36,U1          ; columns
td1:    mov     %1,T3           ; a = 1..16
td2:    mov     T1,a
        sub     T3,a            ; j = E - p - a
        jz      td3             ;   0: left out
        jnc     td3             ;   negative: left out
        mov     a,b
        lda     @g2pi(b)
        mov     a,T4            ; g(j)
        mov     T3,b
        lda     @FDIG1(b)       ; d(a)
        mpy     T4,a
        add     b,T2
        adc     %0,T2H
td3:    inc     T3
        cmp     %17,T3
        jnz     td2
        clr     T4              ; T4 = c / 10, T2 = c mod 10 (c <= 1425)
td4:    sub     %100,T2
        sbb     %0,T2H
        jnc     td5
        add     %10,T4
        jmp     td4
td5:    add     %100,T2         ; c mod 100 (T2H no longer matters)
td6:    sub     %10,T2
        jnc     td7
        inc     T4
        jmp     td6
td7:    mov     T2,a
        add     %58,a           ; + 10 + '0': the digit as a character
        sta     *X
        decd    X
        mov     T4,T2           ; the carry
        clr     T2H
        dec     T1
        djnz    U1,td1
        add     %3,X            ; X = fb+2, the first fraction digit
        adc     %0,XH
        lda     *X
        cmp     %'5',a
        jnc     td9             ; below 1/2
        mov     %34,U1
td8:    lda     *X              ; 1 - fraction
        mov     a,b
        mov     %105,a          ; '9' - d
        sub     b,a
        sta     *X
        incd    X
        djnz    U1,td8
        br      @p_true
td9:    br      @p_false

; Digits of 2/pi, one a byte: digit j (j >= 1) is at g2pi+j.  161 digits
; cover every exponent up to 127.
g2pi:   db      0
        db      6,3,6,6,1,9,7,7,2,3,6,7,5,8,1,3,4,3,0,7,5,5,3
        db      5,0,5,3,4,9,0,0,5,7,4,4,8,1,3,7,8,3,8,5,8,2,9
        db      6,1,8,2,5,7,9,4,9,9,0,6,6,9,3,7,6,2,3,5,5,8,7
        db      1,9,0,5,3,6,9,0,6,1,4,0,3,6,0,4,5,5,2,1,1,0,6
        db      5,0,1,2,3,4,3,8,2,4,2,9,1,3,7,0,9,0,7,0,3,1,8
        db      3,2,1,4,7,5,7,1,6,4,7,3,8,4,4,5,8,3,1,4,6,1,1
        db      5,1,1,8,6,9,6,4,2,9,2,6,7,9,9,3,5,6,9,1,6,9,5
