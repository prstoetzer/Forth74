;=============================================================================
; Code words (primitives) and the inner interpreter
;=============================================================================
; Conventions: TOS is cached in r10:r11, PS points at the second item.
; Every word ends with NEXT.  Remember the TMS7000 carry rules: MOV, LDA,
; STA, PUSH, POP, CLR, INV, AND, OR, XOR and MOVD all clear C; DECD sets Z
; from the high byte only.
;
; Lines of the form ";@word NAME label" give the metacompiler a name for a
; word that has no dictionary header (internal words).
;=============================================================================

;------------------------------------------------------ code field targets --
; Colon definition: code field is "br @docol" (3 bytes), body follows.
docol:  cmp     %3Fh,RSH        ; return stack bottom is 3F00h
        jnc     rs_full
        cmp     %hi(DSBOT),PSH  ; data stack overflow (checked to the page)
        jnc     ds_full
        RPUSHR  IPH,IP
        movd    W,IP
        add     %3,IP
        adc     %0,IPH
        NEXT

; Return stack overflow: unwind to the CATCH frame and THROW -5.
rs_full:
        lda     @V_HANDLER
        mov     a,RSH
        lda     @V_HANDLER+1
        mov     a,RS
        or      RSH,a
        jnz     rsf1
        movd    %R0,RS
rsf1:   mov     %-5,a
        jmp     asm_throw

; Data stack overflow seen by a loop or a call: THROW -3.  The buffers
; below the data stack absorb the overshoot (at most a page).
ds_full:
        movd    %S0,PS
        mov     %-3,a           ; and on into asm_throw

; THROW the (negative, 8-bit) code in A from code.  Code words keep
; nothing on the machine stack between words, so it is reset here: an
; error raised inside a subroutine must not leave its return address.
asm_throw:
        mov     a,T1
        mov     %STACK_INIT,b
        ldsp
        mov     %0FFh,T1H
        DPUSH
        movd    T1,TOS
        movd    %h_THROW,W
        br      @h_THROW

brk_throw:
        clr     a
        sta     @V_BRK
        mov     %-28,a
        jmp     asm_throw

dovar:  DPUSH                   ; CREATE / VARIABLE: push the body address
        movd    W,TOS
        add     %3,TOS
        adc     %0,TOSH
        NEXT

docon:  DPUSH                   ; CONSTANT: push the cell in the body
        movd    W,X
        add     %3,X
        adc     %0,XH
        lda     *X
        mov     a,TOSH
        incd    X
        lda     *X
        mov     a,TOS
        NEXT

doval:  DPUSH                   ; VALUE (same as a constant; TO stores into it)
        movd    W,X
        add     %3,X
        adc     %0,XH
        lda     *X
        mov     a,TOSH
        incd    X
        lda     *X
        mov     a,TOS
        NEXT

do2con: DPUSH                   ; 2CONSTANT: x2 at body, x1 at body+2
        movd    W,Y
        add     %3,Y
        adc     %0,YH
        call    @ldcell         ; X = x2
        movd    X,T1
        call    @ldcell         ; X = x1
        movd    X,TOS
        DPUSH
        movd    T1,TOS
        NEXT

do2val: jmp     do2con          ; 2VALUE (TO knows it by this address)

dodefer:                        ; DEFER: execute the xt in the body
        movd    W,X
        add     %3,X
        adc     %0,XH
        lda     *X
        mov     a,WH
        incd    X
        lda     *X
        mov     a,W
        br      *W

; DOES> child: its code field is "br @stub", the stub is "call @dodoes"
; followed by the high-level DOES> code.  The CALL leaves the address of
; that code on the machine stack; W still holds the child's xt.
dodoes: RPUSHR  IPH,IP
        pop     IP
        pop     IPH
        DPUSH
        movd    W,TOS
        add     %3,TOS
        adc     %0,TOSH
        NEXT

; X <- cell at Y, Y += 2
ldcell: lda     *Y
        mov     a,XH
        incd    Y
        lda     *Y
        mov     a,X
        incd    Y
        rets

; cell at Y <- X, Y += 2
stcell: mov     XH,a
        sta     *Y
        incd    Y
        mov     X,a
        sta     *Y
        incd    Y
        rets

p_true: mov     %0FFh,TOS
        mov     %0FFh,TOSH
        NEXT
p_false:
        clr     TOS
        clr     TOSH
; Words that wait for the OS or a device end with br @p_next (3 bytes)
; rather than their own NEXT (20 bytes): the extra branch costs them
; nothing that shows, and the ROM has room for the I/O checks.
p_next: NEXT

;------------------------------------------------------- control flow -----
;@word EXIT x_exit
        header  "EXIT",x_exit
        RPOPR   IPH,IP
        NEXT

;@word LIT x_lit
x_lit:  DPUSH
        lda     *IP
        mov     a,TOSH
        incd    IP
        lda     *IP
        mov     a,TOS
        incd    IP
        NEXT

;@word BRANCH x_branch
x_branch:
        inc     TICK
        jz      br_poll
br_go:  cmp     %hi(DSBOT),PSH  ; data stack far past its bottom?
        jnc     ds_full
        lda     *IP
        mov     a,XH
        incd    IP
        lda     *IP
        mov     a,IP
        mov     XH,IPH
        NEXT
br_poll:
        call    @hal_break
        jz      br_go
        mov     %-28,a
        br      @asm_throw

;@word ?BRANCH x_qbranch
x_qbranch:
        mov     TOS,a
        or      TOSH,a
        mov     a,T1
        DPOP
        mov     T1,a
        jz      x_branch
        add     %2,IP
        adc     %0,IPH
        NEXT

;@word (DOES>) x_pdoes
x_pdoes:                        ; patch the newest word: code field = br @IP,
        lda     @V_LATEST       ; then leave the defining word
        mov     a,XH
        lda     @V_LATEST+1
        mov     a,X
        add     %2,X
        adc     %0,XH
        lda     *X
        and     %1Fh,a
        inc     a
        add     a,X
        adc     %0,XH
        mov     %8Ch,a
        sta     *X
        incd    X
        mov     IPH,a
        sta     *X
        incd    X
        mov     IP,a
        sta     *X
        RPOPR   IPH,IP
        NEXT

        header  "EXECUTE",x_execute
        movd    TOS,W
        DPOP
        br      *W

; Loop frame on the return stack (top first): x = index - limit', limit' =
; limit XOR 8000h, leave address.  I = x + limit'.  The loop ends when x
; overflows from 7FFFh to 8000h, which is exactly when the index crosses
; the boundary between limit-1 and limit.  x is stored LOW byte first so
; that (LOOP) can step it in place.
;@word (DO) x_pdo
x_pdo:  lda     *IP
        mov     a,YH
        incd    IP
        lda     *IP
        mov     a,Y
        incd    IP
pdo1:   RPUSHR  YH,Y            ; leave address
        POPR    XH,X            ; X = limit, TOS = index
        xor     %80h,XH
        RPUSHR  XH,X            ; limit'
        sub     X,TOS
        sbb     XH,TOSH
        RPUSHR  TOS,TOSH        ; x, low byte first
        DPOP
        NEXT

;@word (?DO) x_pqdo
x_pqdo: lda     *IP
        mov     a,YH
        incd    IP
        lda     *IP
        mov     a,Y
        incd    IP
        lda     *PS
        cmp     TOSH,a
        jnz     pdo1
        movd    PS,X
        inc     X
        adc     %0,XH
        lda     *X
        cmp     TOS,a
        jnz     pdo1
        add     %2,PS           ; equal: skip the loop
        adc     %0,PSH
        DPOP
        movd    Y,IP
        NEXT

;@word (LOOP) x_ploop
x_ploop:
        inc     TICK
        jz      lp_poll
lp1:    lda     *RS             ; x low byte
        inc     a
        sta     *RS
        jnz     lp_back         ; no carry: still looping
        movd    RS,Y
        inc     Y
        adc     %0,YH
        lda     *Y              ; carry into the high byte
        inc     a
        sta     *Y
        cmp     %80h,a
        jz      lp_end          ; x reached 8000h
lp_back:
        cmp     %hi(DSBOT),PSH
        jnc     lp_dsf
        lda     *IP
        mov     a,XH
        inc     IP
        adc     %0,IPH
        lda     *IP
        mov     a,IP
        mov     XH,IPH
        NEXT
lp_dsf: br      @ds_full
lp_end: add     %6,RS
        adc     %0,RSH
        add     %2,IP
        adc     %0,IPH
        NEXT
lp_poll:
        call    @hal_break
        jz      lp1
        mov     %-28,a
        br      @asm_throw

;@word (+LOOP) x_pploop
x_pploop:
        inc     TICK
        jz      plp_poll
plp1:   lda     *RS
        mov     a,Z             ; x low
        movd    RS,Y
        inc     Y
        adc     %0,YH
        lda     *Y
        mov     a,ZH            ; x high
        mov     a,T1
        add     TOS,Z           ; x' = x + n
        adc     TOSH,ZH
        mov     T1,a            ; overflow: (x ^ x') & (n ^ x') negative
        xor     ZH,a
        mov     TOSH,b
        xor     ZH,b
        and     b,a
        mov     a,T2
        DPOP
        mov     T2,a
        btjo    %80h,a,lp_end
        mov     Z,a
        sta     *RS
        mov     ZH,a
        sta     *Y
        jmp     lp_back
plp_poll:
        call    @hal_break
        jz      plp1
        mov     %-28,a
        br      @asm_throw

        header  "I",x_i
        DPUSH
        movd    RS,Y
ij1:    lda     *Y              ; x, low byte first
        mov     a,TOS
        incd    Y
        lda     *Y
        mov     a,TOSH
        incd    Y
        lda     *Y
        mov     a,XH
        incd    Y
        lda     *Y
        add     a,TOS
        adc     XH,TOSH
        NEXT

        header  "J",x_j
        DPUSH
        movd    RS,Y
        add     %6,Y
        adc     %0,YH
        jmp     ij1

        header  "LEAVE",x_leave
        movd    RS,Y
        add     %4,Y
        adc     %0,YH
        lda     *Y
        mov     a,IPH
        incd    Y
        lda     *Y
        mov     a,IP
        add     %6,RS
        adc     %0,RSH
        NEXT

        header  "UNLOOP",x_unloop
        add     %6,RS
        adc     %0,RSH
        NEXT

;------------------------------------------------------------- stack -------
        header  "DUP",x_dup
        DPUSH
        NEXT

        header  "DROP",x_drop
        DPOP
        NEXT

        header  "SWAP",x_swap
        lda     *PS
        mov     a,XH
        mov     TOSH,a
        sta     *PS
        movd    PS,Y
        inc     Y
        adc     %0,YH
        lda     *Y
        mov     a,X
        mov     TOS,a
        sta     *Y
        movd    X,TOS
        NEXT

        header  "OVER",x_over
        movd    PS,Y
        call    @ldcell
        DPUSH
        movd    X,TOS
        NEXT

        header  "ROT",x_rot          ; ( a b c -- b c a )
        movd    PS,Y
        call    @ldcell         ; X = b, Y -> a
        movd    X,T1
        call    @ldcell         ; X = a
        movd    X,T3
        movd    PS,Y
        movd    TOS,X
        call    @stcell         ; b slot <- c
        movd    T1,X
        call    @stcell         ; a slot <- b
        movd    T3,TOS          ; TOS = a
        NEXT

        header  "-ROT",x_mrot        ; ( a b c -- c a b )
        movd    PS,Y
        call    @ldcell         ; X = b
        movd    X,T1
        call    @ldcell         ; X = a
        movd    X,T2
        movd    PS,Y
        call    @stcell         ; b slot <- a
        movd    TOS,X
        call    @stcell         ; a slot <- c
        movd    T1,TOS          ; TOS = b
        NEXT

        header  "NIP",x_nip
        add     %2,PS
        adc     %0,PSH
        NEXT

        header  "TUCK",x_tuck        ; ( a b -- b a b )
        movd    PS,Y
        call    @ldcell         ; X = a
        movd    PS,Y
        movd    X,T1
        movd    TOS,X
        call    @stcell         ; a slot <- b
        PUSHR   T1H,T1
        NEXT

        header  "?DUP",x_qdup
        mov     TOS,a
        or      TOSH,a
        jz      qd1
        DPUSH
qd1:    NEXT

        header  "PICK",x_pick
        movd    TOS,X
        add     X,X
        adc     XH,XH
        add     PS,X
        adc     PSH,XH
        lda     *X
        mov     a,TOSH
        incd    X
        lda     *X
        mov     a,TOS
        NEXT

        header  "DEPTH",x_depth
        movd    %S0,X
        sub     PS,X
        sbb     PSH,XH
        clrc
        rrc     XH
        rrc     X
        DPUSH
        movd    X,TOS
        NEXT

        header  "2DUP",x_2dup
        movd    PS,Y
        call    @ldcell
        DPUSH
        PUSHR   XH,X
        NEXT

        header  "2DROP",x_2drop
        add     %2,PS
        adc     %0,PSH
        DPOP
        NEXT

        header  "2SWAP",x_2swap      ; ( a b c d -- c d a b )
        movd    PS,Y
        call    @ldcell         ; c
        movd    X,T1
        call    @ldcell         ; b
        movd    X,T2
        call    @ldcell         ; a
        movd    PS,Y
        call    @stcell         ; c slot <- a
        movd    TOS,X
        call    @stcell         ; b slot <- d
        movd    T1,X
        call    @stcell         ; a slot <- c
        movd    T2,TOS          ; TOS = b
        NEXT

        header  ">R",x_tor
        RPUSHR  TOSH,TOS
        DPOP
        NEXT

        header  "R>",x_rfrom
        DPUSH
        RPOPR   TOSH,TOS
        NEXT

        header  "R@",x_rfetch
        DPUSH
        lda     *RS
        mov     a,TOSH
        movd    RS,Y
        inc     Y
        adc     %0,YH
        lda     *Y
        mov     a,TOS
        NEXT

        header  "2>R",x_2tor
        POPR    XH,X
        RPUSHR  XH,X
        RPUSHR  TOSH,TOS
        DPOP
        NEXT

        header  "2R>",x_2rfrom
        DPUSH
        RPOPR   T1H,T1          ; second
        RPOPR   XH,X            ; first
        PUSHR   XH,X
        movd    T1,TOS
        NEXT

        header  "2R@",x_2rfetch
        DPUSH
        movd    RS,Y
        call    @ldcell
        movd    X,T1
        call    @ldcell
        PUSHR   XH,X
        movd    T1,TOS
        NEXT

        header  "SP@",x_spfetch
        DPUSH
        movd    PS,TOS
        NEXT

        header  "SP!",x_spstore
        movd    TOS,Y
        call    @ldcell
        movd    X,TOS
        movd    Y,PS
        NEXT

        header  "RP@",x_rpfetch
        DPUSH
        movd    RS,TOS
        NEXT

        header  "RP!",x_rpstore
        movd    TOS,RS
        DPOP
        NEXT

;@word (SPRESET) x_spreset
x_spreset:
        movd    %S0,PS
        NEXT

;@word ?STACK x_qstack
x_qstack:
        movd    %S0,T1
        sub     PS,T1
        sbb     PSH,T1H
        jnc     qs_under
        movd    PS,T1
        sub     %lo(DSBOT+6),T1
        sbb     %hi(DSBOT+6),T1H
        jnc     qs_over
        NEXT
qs_under:
        movd    %S0,PS
        mov     %-4,a
        br      @asm_throw
qs_over:
        movd    %S0,PS
        mov     %-3,a
        br      @asm_throw

;-------------------------------------------------------- arithmetic ------
        header  "+",x_plus
        lda     *PS
        mov     a,XH
        incd    PS
        lda     *PS
        incd    PS
        add     a,TOS
        adc     XH,TOSH
        NEXT

        header  "-",x_minus
        POPR    XH,X
        sub     TOS,X
        sbb     TOSH,XH
        movd    X,TOS
        NEXT

        header  "AND",x_and
        POPR    XH,X
        and     X,TOS
        and     XH,TOSH
        NEXT

        header  "OR",x_or
        POPR    XH,X
        or      X,TOS
        or      XH,TOSH
        NEXT

        header  "XOR",x_xor
        POPR    XH,X
        xor     X,TOS
        xor     XH,TOSH
        NEXT

        header  "INVERT",x_invert
        inv     TOS
        inv     TOSH
        NEXT

        header  "NEGATE",x_negate
negate1:
        inv     TOS
        inv     TOSH
        inc     TOS
        adc     %0,TOSH
        NEXT

        header  "ABS",x_abs
        btjo    %80h,TOSH,negate1
        NEXT

        header  "1+",x_oneplus
        inc     TOS
        adc     %0,TOSH
        NEXT

        header  "1-",x_oneminus
        sub     %1,TOS
        sbb     %0,TOSH
        NEXT

        header  "2+",x_twoplus
        add     %2,TOS
        adc     %0,TOSH
        NEXT

        header  "2-",x_twominus
        sub     %2,TOS
        sbb     %0,TOSH
        NEXT

        header  "CELL+",x_cellplus
        add     %2,TOS
        adc     %0,TOSH
        NEXT

        header  "CHAR+",x_charplus
        inc     TOS
        adc     %0,TOSH
        NEXT

        header  "2*",x_twostar
        add     TOS,TOS
        adc     TOSH,TOSH
        NEXT

        header  "CELLS",x_cells
        add     TOS,TOS
        adc     TOSH,TOSH
        NEXT

        header  "CHARS",x_chars
        NEXT

        header  "ALIGNED",x_aligned
        NEXT

        header  "2/",x_twoslash
        mov     TOSH,a
        rlc     a               ; C = sign
        rrc     TOSH
        rrc     TOS
        NEXT

        header  "U2/",x_utwoslash
        clrc
        rrc     TOSH
        rrc     TOS
        NEXT

        header  "LSHIFT",x_lshift
        movd    TOS,T1
        DPOP
        mov     T1H,a
        jnz     ls_zero
        mov     T1,a
        jz      ls_x
        cmp     %16,a
        jc      ls_zero
ls_l:   add     TOS,TOS
        adc     TOSH,TOSH
        djnz    T1,ls_l
ls_x:   NEXT
ls_zero:
        br      @p_false

        header  "RSHIFT",x_rshift
        movd    TOS,T1
        DPOP
        mov     T1H,a
        jnz     ls_zero
        mov     T1,a
        jz      rs_x
        cmp     %16,a
        jc      ls_zero
rs_l:   clrc
        rrc     TOSH
        rrc     TOS
        djnz    T1,rs_l
rs_x:   NEXT

; T1:T2 (r20..r23, high to low) = X * TOS, unsigned 16 x 16
mul16:  mov     X,a
        mpy     TOS,a
        mov     a,T2H
        mov     b,T2
        mov     XH,a
        mpy     TOSH,a
        mov     a,T1H
        mov     b,T1
        mov     X,a
        mpy     TOSH,a
        add     b,T2H
        adc     a,T1
        adc     %0,T1H
        mov     XH,a
        mpy     TOS,a
        add     b,T2H
        adc     a,T1
        adc     %0,T1H
        rets

        header  "UM*",x_umstar
        POPR    XH,X
        call    @mul16
        PUSHR   T2H,T2          ; low cell
        movd    T1,TOS          ; high cell
        NEXT

        header  "*",x_star
        POPR    XH,X
        mov     X,a
        mpy     TOS,a
        mov     a,T1H
        mov     b,T1
        mov     X,a
        mpy     TOSH,a
        add     b,T1H
        mov     XH,a
        mpy     TOS,a
        add     b,T1H
        movd    T1,TOS
        NEXT

; UM/MOD ( ud u -- urem uquot )   restoring division, 32 / 16 bits
        header  "UM/MOD",x_ummod
        mov     TOS,a
        or      TOSH,a
        jnz     umm1
        mov     %-10,a
        br      @asm_throw
umm1:   POPR    T1H,T1          ; R = high cell
        POPR    T2H,T2          ; Q = low cell
        movd    T1,X            ; quotient must fit: R < divisor
        sub     TOS,X
        sbb     TOSH,XH
        jnc     umm_ok
        mov     %-11,a
        br      @asm_throw
umm_ok: mov     %16,T3
umm_l:  clrc
        rlc     T2
        rlc     T2H
        rlc     T1
        rlc     T1H
        jc      umm_s           ; 17-bit remainder: certainly >= divisor
        mov     T1H,b
        mov     T1,a
        sub     TOS,a
        sbb     TOSH,b
        jnc     umm_n           ; remainder < divisor
        mov     a,T1
        mov     b,T1H
        or      %1,T2
        jmp     umm_n
umm_s:  sub     TOS,T1
        sbb     TOSH,T1H
        or      %1,T2
umm_n:  djnz    T3,umm_l
        PUSHR   T1H,T1          ; remainder
        movd    T2,TOS          ; quotient
        NEXT

; Double cells: ( lo hi ), high cell on top.
        header  "D+",x_dplus
        movd    PS,Y
        call    @ldcell         ; d2 lo
        movd    X,T1
        call    @ldcell         ; d1 hi
        movd    X,T2
        call    @ldcell         ; d1 lo
        add     T1,X
        adc     T1H,XH
        adc     T2,TOS
        adc     T2H,TOSH
        add     %4,PS
        adc     %0,PSH
        movd    PS,Y
        call    @stcell
        NEXT

        header  "DNEGATE",x_dnegate
dneg1:  movd    PS,Y
        call    @ldcell
        inv     X
        inv     XH
        inv     TOS
        inv     TOSH
        inc     X
        adc     %0,XH
        adc     %0,TOS
        adc     %0,TOSH
        movd    PS,Y
        call    @stcell
        NEXT

        header  "DABS",x_dabs
        btjo    %80h,TOSH,dneg1
        NEXT

        header  "S>D",x_stod
        DPUSH
        btjo    %80h,TOSH,s2d_m
        br      @p_false
s2d_m:  br      @p_true

        header  "D>S",x_dtos
        DPOP
        NEXT

        header  "D2*",x_d2star
        movd    PS,Y
        call    @ldcell
        add     X,X
        adc     XH,XH
        adc     TOS,TOS
        adc     TOSH,TOSH
        movd    PS,Y
        call    @stcell
        NEXT

        header  "D2/",x_d2slash
        movd    PS,Y
        call    @ldcell
        mov     TOSH,a
        rlc     a
        rrc     TOSH
        rrc     TOS
        rrc     XH
        rrc     X
        movd    PS,Y
        call    @stcell
        NEXT

;-------------------------------------------------------- comparisons ------
        header  "0=",x_zeq
        mov     TOS,a
        or      TOSH,a
        jz      c_t
c_f:    br      @p_false
c_t:    br      @p_true

        header  "0<>",x_zne
        mov     TOS,a
        or      TOSH,a
        jnz     c_t
        jmp     c_f

        header  "0<",x_zlt
        btjo    %80h,TOSH,c_t
        jmp     c_f

        header  "0>",x_zgt
        btjo    %80h,TOSH,c_f
        mov     TOS,a
        or      TOSH,a
        jnz     c_t
        jmp     c_f

        header  "=",x_eq
        POPR    XH,X
        mov     X,a
        cmp     TOS,a
        jnz     c_f
        mov     XH,a
        cmp     TOSH,a
        jnz     c_f
        jmp     c_t

        header  "<>",x_ne
        POPR    XH,X
        mov     X,a
        cmp     TOS,a
        jnz     c_t
        mov     XH,a
        cmp     TOSH,a
        jnz     c_t
        jmp     c_f

        header  "<",x_lt             ; n1 < n2
        POPR    XH,X
        xor     %80h,XH
        xor     %80h,TOSH
lt1:    sub     TOS,X
        sbb     TOSH,XH
        jnc     c_t
        jmp     c_f

        header  ">",x_gt             ; n1 > n2
        POPR    XH,X
        xor     %80h,XH
        xor     %80h,TOSH
gt1:    sub     X,TOS
        sbb     XH,TOSH
        jnc     c_t
        jmp     c_f

        header  "U<",x_ult
        POPR    XH,X
        jmp     lt1

        header  "U>",x_ugt
        POPR    XH,X
        jmp     gt1

        header  "MAX",x_max
        POPR    XH,X
        movd    X,T1
        movd    TOS,T2
        xor     %80h,T1H
        xor     %80h,T2H
        sub     T1,T2           ; borrow: TOS < X
        sbb     T1H,T2H
        jc      mx1
        movd    X,TOS
mx1:    NEXT

        header  "MIN",x_min
        POPR    XH,X
        movd    X,T1
        movd    TOS,T2
        xor     %80h,T1H
        xor     %80h,T2H
        sub     T2,T1           ; borrow: X < TOS
        sbb     T2H,T1H
        jc      mn1
        movd    X,TOS
mn1:    NEXT

;------------------------------------------------------------- memory -------
        header  "@",x_fetch
        lda     *TOS
        mov     a,XH
        incd    TOS
        lda     *TOS
        mov     a,TOS
        mov     XH,TOSH
        NEXT

        header  "!",x_store
        POPR    XH,X
        movd    TOS,Y
        call    @stcell
        DPOP
        NEXT

        header  "C@",x_cfetch
        lda     *TOS
        mov     a,TOS
        clr     TOSH
        NEXT

        header  "C!",x_cstore
        POPR    XH,X
        mov     X,a
        sta     *TOS
        DPOP
        NEXT

        header  "+!",x_plusstore
        POPR    XH,X
        movd    TOS,Y
        lda     *Y
        mov     a,ZH
        incd    Y
        lda     *Y
        mov     a,Z
        add     X,Z
        adc     XH,ZH
        mov     Z,a
        sta     *Y
        mov     ZH,a
        sta     *TOS
        DPOP
        NEXT

        header  "2@",x_2fetch        ; ( a -- x1 x2 ) x2 at a, x1 at a+2
        movd    TOS,Y
        call    @ldcell
        movd    X,T1
        call    @ldcell
        movd    X,TOS
        DPUSH
        movd    T1,TOS
        NEXT

        header  "2!",x_2store        ; ( x1 x2 a -- )
        movd    TOS,Y
        POPR    XH,X
        call    @stcell
        POPR    XH,X
        call    @stcell
        DPOP
        NEXT

        header  "COUNT",x_count
        lda     *TOS
        mov     a,T1
        inc     TOS
        adc     %0,TOSH
        DPUSH
        mov     T1,TOS
        clr     TOSH
        NEXT

        header  "FILL",x_fill        ; ( c-addr u char -- )
        mov     TOS,T3
        POPR    XH,X            ; count
        POPR    YH,Y            ; address
        DPOP
fl_l:   mov     X,a
        or      XH,a
        jz      fl_x
        mov     T3,a
        sta     *Y
        incd    Y
        decd    X
        jmp     fl_l
fl_x:   NEXT

        header  "CMOVE",x_cmove      ; ( src dst u -- )
        movd    TOS,X
        POPR    ZH,Z            ; dst
        POPR    YH,Y            ; src
        DPOP
cm_l:   mov     X,a
        or      XH,a
        jz      cm_x
        lda     *Y
        sta     *Z
        incd    Y
        incd    Z
        decd    X
        jmp     cm_l
cm_x:   NEXT

        header  "CMOVE>",x_cmoveup   ; ( src dst u -- ) from the top down
        movd    TOS,X
        POPR    ZH,Z
        POPR    YH,Y
        DPOP
        add     X,Y
        adc     XH,YH
        add     X,Z
        adc     XH,ZH
cu_l:   mov     X,a
        or      XH,a
        jz      cu_x
        decd    Y
        decd    Z
        lda     *Y
        sta     *Z
        decd    X
        jmp     cu_l
cu_x:   NEXT

; COMPARE ( c-addr1 u1 c-addr2 u2 -- n )
        header  "COMPARE",x_compare
        movd    TOS,T2          ; u2
        POPR    ZH,Z            ; c-addr2
        POPR    T1H,T1          ; u1
        POPR    YH,Y            ; c-addr1
co_l:   mov     T1,a
        or      T1H,a
        jz      co_e1
        mov     T2,a
        or      T2H,a
        jz      co_gt
        lda     *Z
        mov     a,T3
        lda     *Y
        cmp     T3,a
        jnz     co_ne
        incd    Y
        incd    Z
        decd    T1
        decd    T2
        jmp     co_l
co_ne:  jnc     co_lt
co_gt:  mov     %1,TOS
        clr     TOSH
        NEXT
co_e1:  mov     T2,a
        or      T2H,a
        jz      co_eq
co_lt:  br      @p_true
co_eq:  br      @p_false

; UPPER ( c-addr u -- ) upper-case in place
;@word UPPER x_upper
x_upper:
        movd    TOS,X
        POPR    YH,Y
        DPOP
up_l:   mov     X,a
        or      XH,a
        jz      up_x
        lda     *Y
        cmp     %'a',a
        jnc     up_n
        cmp     %7Bh,a
        jc      up_n
        sub     %20h,a
        sta     *Y
up_n:   incd    Y
        decd    X
        jmp     up_l
up_x:   NEXT

;--------------------------------------------------------- dictionary -----
        header  "HERE",x_here
        DPUSH
        lda     @V_DP
        mov     a,TOSH
        lda     @V_DP+1
        mov     a,TOS
        NEXT

; Check that X (the new HERE) is within DP0 .. DICT_TOP, else THROW -8.
dp_check:
        movd    X,T1
        sub     %lo(DICT_TOP+1),T1
        sbb     %hi(DICT_TOP+1),T1H
        jc      dp_full
        movd    X,T1
        sub     %lo(DP0),T1
        sbb     %hi(DP0),T1H
        jnc     dp_full
        rets
dp_full:
        mov     %-8,a
        br      @asm_throw

; Y = HERE
here_y: lda     @V_DP
        mov     a,YH
        lda     @V_DP+1
        mov     a,Y
        rets

; HERE = Y
y_here: mov     YH,a
        sta     @V_DP
        mov     Y,a
        sta     @V_DP+1
        rets

        header  "ALLOT",x_allot
        call    @here_y
        movd    Y,X
        add     TOS,X
        adc     TOSH,XH
        call    @dp_check
        movd    X,Y
        call    @y_here
        DPOP
        NEXT

        header  ",",x_comma
comma1: call    @here_y
        movd    Y,X
        add     %2,X
        adc     %0,XH
        call    @dp_check
        movd    TOS,X
        call    @stcell
        call    @y_here
        DPOP
        NEXT

        header  "COMPILE,",x_compilecomma
        jmp     comma1

        header  "C,",x_ccomma
        call    @here_y
        movd    Y,X
        inc     X
        adc     %0,XH
        call    @dp_check
        mov     TOS,a
        sta     *Y
        incd    Y
        call    @y_here
        DPOP
        NEXT

; (CF,) ( addr -- ) compile "br @addr";  (CALL,) ( addr -- ) "call @addr"
;@word (CF,) x_cfcomma
x_cfcomma:
        mov     %8Ch,T3
        jmp     cf1
;@word (CALL,) x_callcomma
x_callcomma:
        mov     %8Eh,T3
cf1:    call    @here_y
        movd    Y,X
        add     %3,X
        adc     %0,XH
        call    @dp_check
        mov     T3,a
        sta     *Y
        incd    Y
        movd    TOS,X
        call    @stcell
        call    @y_here
        DPOP
        NEXT

; SFIND ( c-addr u -- c-addr u 0 | xt 1 | xt -1 )  case-insensitive
; User words (RAM) are searched newest first along the link chain; when the
; chain reaches the ROM, the ROM words are looked up in the hash table that
; the assembler builds at romhash (bucket = (2*first + last + len) AND 63).
;@word SFIND x_sfind
x_sfind:
        mov     TOSH,a
        jnz     sf_no
        mov     TOS,a
        jz      sf_no
        cmp     %32,a
        jc      sf_no
        movd    PS,Y
        call    @ldcell
        movd    X,Y             ; Y = c-addr
        lda     @V_LATEST
        mov     a,ZH
        lda     @V_LATEST+1
        mov     a,Z
sf_l:   mov     ZH,a
        jz      sf_no           ; end of the chain
        cmp     %40h,a
        jc      sf_rom
        call    @sf_try
        jnz     sf_found
        movd    Z,X
        lda     *X
        mov     a,ZH
        incd    X
        lda     *X
        mov     a,Z
        jmp     sf_l
sf_rom: lda     *Y              ; bucket number
        call    @sf_upc
        add     a,a
        mov     a,U1
        movd    Y,X
        mov     TOS,a
        dec     a
        add     a,X
        adc     %0,XH
        lda     *X
        call    @sf_upc
        add     U1,a
        add     TOS,a
        and     %3Fh,a
        add     a,a
        mov     a,b
        lda     @romhash(b)     ; T1 = start of the bucket, T2 = end
        mov     a,T1H
        lda     @romhash+1(b)
        mov     a,T1
        lda     @romhash+2(b)
        mov     a,T2H
        lda     @romhash+3(b)
        mov     a,T2
sf_rl:  mov     T1,a
        cmp     T2,a
        jnz     sf_r1
        mov     T1H,a
        cmp     T2H,a
        jz      sf_no
sf_r1:  lda     *T1
        mov     a,ZH
        incd    T1
        lda     *T1
        mov     a,Z
        incd    T1
        call    @sf_try
        jnz     sf_found
        jmp     sf_rl
sf_found:
        add     %2,PS           ; replace c-addr by xt
        adc     %0,PSH
        PUSHR   XH,X
        mov     U3,a
        btjo    %80h,a,sf_imm
        br      @p_true
sf_imm: mov     %1,TOS
        clr     TOSH
        NEXT
sf_no:  DPUSH
        br      @p_false

; Does the header with link field Z match the string Y, length TOS?
; A = 1 and X = xt, U3 = flags if so; A = 0 if not.  Keeps T1, T2, Y, Z.
sf_try: movd    Z,X
        add     %2,X
        adc     %0,XH
        lda     *X
        and     %5Fh,a          ; a hidden word's bit 6 never matches
        cmp     TOS,a
        jnz     st_no
        movd    X,T3
        movd    Y,T4
        mov     TOS,U1
st_c:   incd    T3
        lda     *T4
        call    @sf_upc
        mov     a,U2
        lda     *T3
        cmp     U2,a
        jnz     st_no
        incd    T4
        djnz    U1,st_c
        incd    T3
        lda     *X
        mov     a,U3
        movd    T3,X
        mov     %1,a
        rets
st_no:  clr     a
        rets

; upper-case A
sf_upc: cmp     %'a',a
        jnc     su1
        cmp     %7Bh,a
        jc      su1
        sub     %20h,a
su1:    rets

;------------------------------------------------------------ parsing -------
; X = SRC + >IN, Z = bytes left (0 if >IN is past the end)
src_setup:
        lda     @V_SRC
        mov     a,XH
        lda     @V_SRC+1
        mov     a,X
        lda     @V_IN
        mov     a,T2H
        lda     @V_IN+1
        mov     a,T2
        add     T2,X
        adc     T2H,XH
        lda     @V_SRCLEN
        mov     a,ZH
        lda     @V_SRCLEN+1
        mov     a,Z
        sub     T2,Z
        sbb     T2H,ZH
        jc      ss1
        clr     Z
        clr     ZH
ss1:    rets

; >IN = X - SRC
src_update:
        movd    X,T2
        lda     @V_SRC
        mov     a,T3H
        lda     @V_SRC+1
        mov     a,T3
        sub     T3,T2
        sbb     T3H,T2H
        mov     T2H,a
        sta     @V_IN
        mov     T2,a
        sta     @V_IN+1
        rets

; PARSE-NAME ( "<spaces>name<space>" -- c-addr u )
        header  "PARSE-NAME",x_parsename
        call    @src_setup
pn_sk:  mov     Z,a
        or      ZH,a
        jz      pn_e
        lda     *X
        cmp     %21h,a
        jc      pn_w
        incd    X
        decd    Z
        jmp     pn_sk
pn_w:   movd    X,Y
        clr     T1H
        clr     T1
pn_l:   mov     Z,a
        or      ZH,a
        jz      pn_d
        lda     *X
        cmp     %21h,a
        jnc     pn_dl
        incd    X
        decd    Z
        incd    T1
        jmp     pn_l
pn_dl:  incd    X               ; step over the delimiter
pn_d:   call    @src_update
        DPUSH
        movd    Y,TOS
        DPUSH
        movd    T1,TOS
        NEXT
pn_e:   movd    X,Y
        clr     T1H
        clr     T1
        jmp     pn_d

; PARSE ( char "ccc<char>" -- c-addr u )  BL also stops at control chars
        header  "PARSE",x_parse
        mov     TOS,U1
        call    @src_setup
        movd    X,Y
        clr     T1H
        clr     T1
pr_l:   mov     Z,a
        or      ZH,a
        jz      pr_d
        lda     *X
        cmp     U1,a
        jz      pr_dl
        mov     U1,b
        cmp     %20h,b
        jnz     pr_n
        cmp     %21h,a
        jnc     pr_dl
pr_n:   incd    X
        decd    Z
        incd    T1
        jmp     pr_l
pr_dl:  incd    X
pr_d:   call    @src_update
        movd    Y,TOS
        DPUSH
        movd    T1,TOS
        NEXT

; (SKIP) ( char -- ) step over leading delimiters
;@word (SKIP) x_pskip
x_pskip:
        mov     TOS,U1
        DPOP
        call    @src_setup
sk_l:   mov     Z,a
        or      ZH,a
        jz      sk_d
        lda     *X
        cmp     U1,a
        jz      sk_n
        mov     U1,b
        cmp     %20h,b
        jnz     sk_d
        cmp     %21h,a
        jc      sk_d
sk_n:   incd    X
        decd    Z
        jmp     sk_l
sk_d:   call    @src_update
        NEXT

        header  "SOURCE",x_source
        DPUSH
        lda     @V_SRC
        mov     a,TOSH
        lda     @V_SRC+1
        mov     a,TOS
        DPUSH
        lda     @V_SRCLEN
        mov     a,TOSH
        lda     @V_SRCLEN+1
        mov     a,TOS
        NEXT

;@word SRC! x_srcstore
x_srcstore:                     ; ( c-addr u -- ) set the input source
        mov     TOSH,a
        sta     @V_SRCLEN
        mov     TOS,a
        sta     @V_SRCLEN+1
        DPOP
        mov     TOSH,a
        sta     @V_SRC
        mov     TOS,a
        sta     @V_SRC+1
        DPOP
        NEXT

; >NUMBER ( ud1 c-addr1 u1 -- ud2 c-addr2 u2 )
        header  ">NUMBER",x_tonumber
        movd    TOS,Z           ; count
        POPR    YH,Y            ; c-addr
        movd    PS,X
        lda     *X
        mov     a,T1H
        incd    X
        lda     *X
        mov     a,T1
        incd    X
        lda     *X
        mov     a,T2H
        incd    X
        lda     *X
        mov     a,T2
        lda     @V_BASE+1
        mov     a,T3            ; base
tn_l:   mov     Z,a
        or      ZH,a
        jz      tn_x
        lda     *Y
        sub     %'0',a
        jnc     tn_x
        cmp     %10,a
        jnc     tn_d
        cmp     %49,a
        jnc     tn_up
        sub     %32,a
tn_up:  sub     %7,a
        cmp     %10,a
        jnc     tn_x
tn_d:   cmp     T3,a
        jc      tn_x
        mov     a,T3H           ; digit
        mov     T2,a            ; ud = ud * base + digit
        mpy     T3,a
        mov     b,T2
        mov     a,T4
        mov     T2H,a
        mpy     T3,a
        add     T4,b
        adc     %0,a
        mov     b,T2H
        mov     a,T4
        mov     T1,a
        mpy     T3,a
        add     T4,b
        adc     %0,a
        mov     b,T1
        mov     a,T4
        mov     T1H,a
        mpy     T3,a
        add     T4,b
        mov     b,T1H
        add     T3H,T2
        adc     %0,T2H
        adc     %0,T1
        adc     %0,T1H
        incd    Y
        decd    Z
        jmp     tn_l
tn_x:   movd    PS,X
        mov     T1H,a
        sta     *X
        incd    X
        mov     T1,a
        sta     *X
        incd    X
        mov     T2H,a
        sta     *X
        incd    X
        mov     T2,a
        sta     *X
        PUSHR   YH,Y
        movd    Z,TOS
        NEXT

;------------------------------------------------------------ strings -------
;@word (S") x_psquote
x_psquote:
        DPUSH
        lda     *IP
        mov     a,T1
        incd    IP
        movd    IP,TOS
        DPUSH
        mov     T1,TOS
        clr     TOSH
        add     T1,IP
        adc     %0,IPH
        NEXT

;@word (C") x_pcquote
x_pcquote:
        DPUSH
        movd    IP,TOS
        lda     *IP
        inc     a
        add     a,IP
        adc     %0,IPH
        NEXT

;@word (.") x_pdotq
x_pdotq:
        lda     *IP
        mov     a,Y
        clr     YH
        incd    IP
        movd    IP,X
        add     Y,IP
        adc     %0,IPH
        jmp     ty_l

;@word (ABORT") x_pabortq
x_pabortq:
        mov     TOS,a
        or      TOSH,a
        mov     a,T1
        DPOP
        mov     T1,a
        jnz     abq1
        lda     *IP             ; false: skip the message
        inc     a
        add     a,IP
        adc     %0,IPH
        NEXT
abq1:   mov     IPH,a
        sta     @V_ABORTQ
        mov     IP,a
        sta     @V_ABORTQ+1
        mov     %-2,a
        br      @asm_throw

;----------------------------------------------------------- terminal -------
        header  "TYPE",x_type        ; ( c-addr u -- )
        movd    TOS,Y
        POPR    XH,X
        DPOP
ty_l:   mov     Y,a
        or      YH,a
        jz      ty_x
        lda     *X
        call    @hal_emit
        lda     @V_BRK
        jz      ty_n
        br      @brk_throw
ty_n:   incd    X
        decd    Y
        jmp     ty_l
ty_x:   NEXT

        header  "EMIT",x_emit
        mov     TOS,a
        call    @hal_emit
        DPOP
em_brk: lda     @V_BRK
        jz      em_x
        br      @brk_throw
em_x:   NEXT

        header  "CR",x_cr
        mov     %0Dh,a
        call    @hal_emit
        jmp     em_brk

; ?FIT ( n -- ) start a new display line unless n more characters fit
;@word ?FIT x_qfit
x_qfit: mov     TOSH,a
        jnz     qf_cr
        lda     @V_COL
        jz      qf_x
        add     TOS,a
        jc      qf_cr
        cmp     %DISP_COLS+1,a
        jnc     qf_x
qf_cr:  lda     @V_COL
        jz      qf_x
        mov     %0Dh,a
        call    @hal_emit
qf_x:   DPOP
        jmp     em_brk

        header  "PAGE",x_page
        call    @hal_page
        br      @p_next

        header  "AT-XY",x_atxy       ; ( x y -- ) the display has one row
        DPOP
        mov     TOSH,a
        jnz     ax_max
        mov     TOS,a
        cmp     %DISP_COLS,a
        jnc     ax_ok
ax_max: mov     %DISP_COLS-1,a
ax_ok:  call    @hal_col
        DPOP
        br      @p_next

        header  "KEY",x_key
        call    @hal_key
        mov     a,T1
        DPUSH
        mov     T1,TOS
        clr     TOSH
        br      @p_next

        header  "KEY?",x_keyq
        call    @hal_keyq
        mov     a,T1
        DPUSH
        lda     @V_BRK
        jz      kq1
        br      @brk_throw
kq1:    mov     T1,a
        jz      kq_f
        br      @p_true
kq_f:   br      @p_false

; ACCEPT ( c-addr +n -- +n2 )
        header  "ACCEPT",x_accept
        call    @hal_getline
        mov     a,T1
        clr     T1H
        mov     TOSH,a          ; n2 = min(length, n)
        jnz     ac1
        mov     TOS,a
        cmp     T1,a
        jc      ac1
        mov     a,T1
ac1:    POPR    XH,X            ; destination
        movd    %TIB,Y
        mov     T1,a
        jz      ac_x
        mov     a,U1
ac_l:   lda     *Y
        sta     *X
        incd    Y
        incd    X
        djnz    U1,ac_l
ac_x:   movd    T1,TOS
        br      @p_next

; MS ( n -- ) wait about n milliseconds.  Timed on a TI-74: 10000 MS took
; 54 s with 177 here, so a pass of the inner loop is about 11 states at
; 0.373 states a microsecond (the emulator counts 2 a microsecond, so MS
; runs about 5.4 times fast under emulation).
MS_INNER    equ 28
        header  "MS",x_ms
        movd    TOS,Z
        DPOP
ms_l:   mov     Z,a
        or      ZH,a
        jz      ms_x
        mov     %MS_INNER,T1
ms_i:   djnz    T1,ms_i
        decd    Z
        inc     TICK
        jnz     ms_l
        call    @hal_break
        jz      ms_l
        mov     %-28,a
        br      @asm_throw
ms_x:   NEXT

;--------------------------------------------------------- ENVIRONMENT? ---
; The queries ENVIRONMENT? answers (kernel.fth): the length of the name
; (+ 20h: a pair of cells, as 2@ takes them; + 40h: a float), the name,
; the answer.  A 0 ends the table.
envtab: db      8,"FLOATING"
        dw      -1
        db      14,"FLOATING-STACK"
        dw      16
        db      7,"#LOCALS"
        dw      16
        db      40h+9,"MAX-FLOAT"
        db      0,255,153,153,153,153,153,153,153,153
        db      5,"MAX-N"
        dw      32767
        db      5,"MAX-U"
        dw      -1
        db      20h+5,"MAX-D"
        dw      32767,-1
        db      20h+6,"MAX-UD"
        dw      -1,-1
        db      8,"MAX-CHAR"
        dw      255
        db      17,"ADDRESS-UNIT-BITS"
        dw      8
        db      7,"FLOORED"
        dw      0
        db      15,"/COUNTED-STRING"
        dw      255
        db      5,"/HOLD"
        dw      70
        db      4,"/PAD"
        dw      84
        db      11,"STACK-CELLS"
        dw      64
        db      18,"RETURN-STACK-CELLS"
        dw      128
        db      0

;---------------------------------------------------------------- files ---
; (OPEN) ( c-addr u mode -- ior )  mode 0 read, 1 write
;@word (OPEN) x_popen
x_popen:
        lda     @V_FOPEN
        jz      op1
        DPOP                    ; a file is already open: ior -258
        DPOP
        movd    %-258,TOS
        br      @p_next
op1:    mov     TOS,U1
        DPOP
        mov     TOSH,a
        sta     @V_FNLEN
        mov     TOS,a
        sta     @V_FNLEN+1
        DPOP
        mov     TOSH,a
        sta     @V_FNAME
        mov     TOS,a
        sta     @V_FNAME+1
        mov     U1,a
        call    @hal_fopen
        call    @ior_a
        br      @p_next

; TOS = ior for the OS status in A: 0, or -(512 + status)
ior_a:  clr     TOSH
        mov     a,TOS
        jz      ior1
        inv     TOS
        inc     TOS
        mov     %0FDh,TOSH
ior1:   rets

;@word (CLOSE) x_pclose
x_pclose:
        call    @hal_fclose
        mov     a,T1
        DPUSH
        mov     T1,a
        call    @ior_a
        br      @p_next

; READ-LINE ( c-addr u1 fileid -- u2 flag ior )  A drive that sends a line
; at a time gives a line a record.  The BackPack drive (a UBPD) sends the raw file
; instead, in blocks of the record length the OPEN asked for (128), with
; its CR and LF where they fall, and the last block whole, FFh after the
; data; and it keeps a record written as a block of 128, padded with
; spaces.  So in a file opened by name (no = in it, as serial options
; have) a line ends at CR, LF or CR LF, FFh ends the file, and a record of
; 128 that is a line loses the spaces at its end; once a CR or LF has been
; seen the file is a stream, where a block's end does not end a line and
; an empty block is the end of the file.  A line longer than u1 is not cut
; short: the rest comes with the next READ-LINE.  As Forth-2012 has it,
; u2 = u1 means the end of the line has not been reached yet, so a line of
; exactly u1 characters is followed by an empty one.
        header  "READ-LINE",x_readline
        DPOP
        movd    TOS,Z           ; Z = room left (u1)
        DPOP
        movd    TOS,Y           ; Y = the next character's place; TOS keeps
        lda     @V_FOPEN        ;   c-addr, so u2 = Y - c-addr
        jnz     rl1
        mov     %4,a            ; not open
        jmp     rl_err
rl1:    lda     @V_FPEND
        jnz     rl_take         ; more of the last record
rl_rd:  lda     @V_FEOF
        jnz     rl_eof
        call    @hal_fread
        jz      rl_ok
        cmp     %7,a
        jz      rl_eof1
rl_err: mov     a,T3            ; error: 0 false ior
        clr     TOS
        clr     TOSH
        DPUSH
        DPUSH
        mov     T3,a
        call    @ior_a
        br      @p_next
rl_eof1:
        mov     %1,a
        sta     @V_FEOF
rl_eof: call    @rl_u2          ; a line begun before the end of the file
        jnz     rl_e2           ;   ends there
        clr     TOS             ; end of file: 0 false 0
        clr     TOSH
        DPUSH
        DPUSH
        br      @p_next
rl_ok:  call    @rl_new
rl_take:
        lda     @V_FPTR         ; X -> the next character of the record
        mov     a,XH
        lda     @V_FPTR+1
        mov     a,X
        lda     @V_FREM         ; T3 = how many are left in it
        mov     a,T3H
        lda     @V_FREM+1
        mov     a,T3
        lda     @V_FRAW         ; U1 = the stream flags while we take
        mov     a,U1
rl_lp:  mov     Z,a             ; no room left: the line goes on
        or      ZH,a
        jz      rl_keep
        mov     T3,a            ; the record used up
        or      T3H,a
        jz      rl_out
        lda     *X
        decd    X
        decd    T3
        btjz    %4,U1,rl_put    ; not a file by name: the record is the line
        btjz    %2,U1,rl_t      ; an LF straight after a CR is passed over
        and     %0FDh,U1
        cmp     %10,a
        jz      rl_lp
rl_t:   cmp     %0FFh,a         ; FFh: the end of the file's data
        jz      rl_ff
        cmp     %10,a           ; LF, CR: the end of the line, and a stream
        jz      rl_lf
        cmp     %13,a
        jnz     rl_put
        or      %2,U1           ;   (CR: an LF may follow)
rl_lf:  or      %1,U1
        jmp     rl_keep
rl_ff:  clr     a               ; the BackPack sends a whole block at the end
        sta     @V_FPEND        ;   of a file, FFh after the data: the rest of
        br      @rl_eof1        ;   the block goes, and the file ends there
rl_put: sta     *Y
        incd    Y
        decd    Z
        jmp     rl_lp
rl_out: clr     a
        sta     @V_FPEND
        btjo    %1,U1,rl_st     ; a stream: the line goes on in the next block
        call    @rl_kp          ; a record is a line; one of 128 characters
        btjz    %4,U1,rl_e2     ;   in a file by name is one the BackPack
        lda     @V_FCOUNT+1     ;   padded with spaces, which are left out
        cmp     %FLINEMAX,a
        jnz     rl_e2
rl_sp:  call    @rl_u2
        jz      rl_e2
        decd    Y
        lda     *Y
        cmp     %' ',a
        jz      rl_sp
        incd    Y
        jmp     rl_e2
rl_st:  call    @rl_kp          ; but an empty block is the end of the file
        lda     @V_FCOUNT
        mov     a,T1
        lda     @V_FCOUNT+1
        or      T1,a
        jz      rl_eof1
        br      @rl_rd
rl_keep:
        call    @rl_kp          ; the place in the record, for next time
rl_e2:  call    @rl_u2          ; u2 true 0
        movd    T1,TOS
        DPUSH
        mov     %0FFh,TOS
        mov     %0FFh,TOSH
        DPUSH
        br      @p_false

; T1 = u2 = Y - c-addr (TOS); Z is clear when it is 0.
rl_u2:  movd    Y,T1
        sub     TOS,T1
        sbb     TOSH,T1H
        mov     T1,a
        or      T1H,a
        rets

; READ-LINE's place in the record, and the stream flags.
rl_kp:  mov     XH,a
        sta     @V_FPTR
        mov     X,a
        sta     @V_FPTR+1
        mov     T3H,a
        sta     @V_FREM
        mov     T3,a
        sta     @V_FREM+1
        mov     U1,a
        sta     @V_FRAW
        rets

; A record (or a command's answer) of V_FCOUNT bytes is in the buffer:
; READ-LINE takes it from the start.
rl_new: lda     @V_FCOUNT
        sta     @V_FREM
        lda     @V_FCOUNT+1
        sta     @V_FREM+1
        mov     %hi(FB_TOP),a
        sta     @V_FPTR
        mov     %lo(FB_TOP),a
        sta     @V_FPTR+1
        mov     %1,a
        sta     @V_FPEND
        rets

; ( c-addr u ) -> the buffer, V_FCOUNT = u.  The stack is left one item
; shorter, with c-addr in TOS.  A = 0 (Z set) when the bytes are copied.
; Nothing is copied, and Z is clear, when there are more than 128 (A = 8,
; the record too long status) or while READ-LINE has not yet taken all of
; the last record, which is still in the buffer (A = 0FEh).
fb_put: movd    TOS,T1
        DPOP
        lda     @V_FPEND
        jz      fp_len
        lda     @V_FREM+1       ; (a count never reaches 256)
        jz      fp_len
        mov     %0FEh,a
        rets
fp_len: mov     T1H,a
        jnz     fp_long
        mov     T1,a
        cmp     %FLINEMAX+1,a
        jnc     fp_ok
fp_long:
        mov     %8,a
        rets
fp_ok:  movd    TOS,Y           ; source
        movd    %FB_TOP,X
        clr     a
        sta     @V_FCOUNT
        mov     T1,a
        sta     @V_FCOUNT+1
        jz      fp_x
fp_c:   lda     *Y
        sta     *X
        incd    Y
        decd    X
        djnz    T1,fp_c
fp_x:   clr     a
        rets

; Command A on the open file: A = status, 4 (not open) when there is none.
fcmd:   mov     a,T3
        lda     @V_FOPEN
        jz      fcm_n
        mov     T3,a
        br      @hal_fcmd
fcm_n:  mov     %4,a
        rets

; WRITE-LINE ( c-addr u fileid -- ior )  One record, at most 128
; characters: more give -520 (status 8, record too long) and nothing is
; written.  A record and the line READ-LINE is taking from the last one
; share the buffer, so while part of that record is still to be read
; WRITE-LINE gives -37 and writes nothing.  An empty line to a file by
; name goes as one space: the BackPack keeps no empty record, and pads
; the space to a blank one, which READ-LINE reads back empty.
        header  "WRITE-LINE",x_writeline
        DPOP
        call    @fb_put
        jnz     wl_e
        lda     @V_FCOUNT+1
        jnz     wl_w
        lda     @V_FRAW
        btjz    %4,a,wl_w
        mov     %' ',a
        sta     @FB_TOP
        mov     %1,a
        sta     @V_FCOUNT+1
wl_w:   mov     %CMD_WRITE,a
        call    @fcmd
wl_x:   call    @ior_a
        br      @p_next
wl_e:   cmp     %0FEh,a
        jnz     wl_x            ; too long: -520
        movd    %-37,TOS
        br      @p_next

; DOCKBUS ( c-addr u cmd fileid -- ior )  Any DockBus command on the open
; file, with the u bytes at c-addr (at most 128, or -520) as its data.  An
; answer that carries data is read with READ-LINE.  The unread rest of a
; record is dropped.
        header  "DOCKBUS",x_dockbus
        DPOP
        mov     TOS,U2          ; command
        clr     a
        sta     @V_FEOF         ; RESTORE and the like start the file again
        sta     @V_FPEND
        lda     @V_FRAW
        and     %0FDh,a
        sta     @V_FRAW
        DPOP
        call    @fb_put
        jnz     db_x            ; too long: A = 8
        mov     U2,a
        call    @fcmd
        tsta
        jnz     db_x
        lda     @V_FCOUNT+1
        jz      db_x
        call    @rl_new
        clr     a
db_x:   call    @ior_a
        br      @p_next

; >HEX ( src n dst -- ) n bytes -> 2n hex digits
;@word >HEX x_tohex
x_tohex:
        movd    TOS,Z           ; dst
        POPR    XH,X            ; n
        POPR    YH,Y            ; src
        DPOP
th_l:   mov     X,a
        or      XH,a
        jz      th_x
        lda     *Y
        swap    a
        call    @th_dig
        lda     *Y
        call    @th_dig
        incd    Y
        decd    X
        jmp     th_l
th_x:   NEXT
th_dig: and     %0Fh,a
        cmp     %10,a
        jnc     thd1
        add     %7,a
thd1:   add     %'0',a
        sta     *Z
        incd    Z
        rets

; HEX> ( src n dst -- flag ) 2n hex digits -> n bytes; false if a bad digit
;@word HEX> x_fromhex
x_fromhex:
        movd    TOS,Z
        POPR    XH,X
        POPR    YH,Y
fh_l:   mov     X,a
        or      XH,a
        jz      fh_ok
        call    @fh_dig
        jnc     fh_bad
        swap    a
        mov     a,T1
        call    @fh_dig
        jnc     fh_bad
        or      T1,a
        sta     *Z
        incd    Z
        decd    X
        jmp     fh_l
fh_ok:  br      @p_true
fh_bad: br      @p_false
; A = value of the hex digit at Y, Y += 1; C set if it was valid
fh_dig: lda     *Y
        incd    Y
        sub     %'0',a
        jnc     fhd_b
        cmp     %10,a
        jnc     fhd_ok
        cmp     %49,a
        jnc     fhd_up
        sub     %32,a
fhd_up: sub     %7,a
        cmp     %10,a
        jnc     fhd_b
        cmp     %16,a
        jc      fhd_b
fhd_ok: setc
        rets
fhd_b:  clrc
        rets

;------------------------------------------------------------- system -------
; Fletcher-style checksum of SYS_ROMID .. HERE-1 -> T1 (r20:r21)
checksum:
        movd    %SYS_ROMID,X
        lda     @V_DP
        mov     a,ZH
        lda     @V_DP+1
        mov     a,Z
        sub     %lo(SYS_ROMID),Z
        sbb     %hi(SYS_ROMID),ZH
        clr     T1
        clr     T1H
        mov     Z,a
        jz      ck_pg
        mov     a,T2
        call    @ck_run
ck_pg:  mov     ZH,a
        jz      ck_x
        mov     a,T2H
ck_pl:  clr     T2
        call    @ck_run
        djnz    T2H,ck_pl
ck_x:   rets
ck_run: lda     *X
        add     a,T1
        add     T1,T1H
        inc     X
        jnc     ckr1
        inc     XH
ckr1:   djnz    T2,ck_run
        rets

seal:   call    @checksum
        mov     T1H,a
        sta     @SYS_SUM
        mov     T1,a
        sta     @SYS_SUM+1
        rets

;@word SEAL x_seal
x_seal: call    @seal
        br      @p_next

; VALID? ( -- flag ) is the dictionary in RAM ours and intact?
;@word VALID? x_validq
x_validq:
        DPUSH
        lda     @SYS_MAGIC
        cmp     %'F',a
        jnz     vq_f
        lda     @SYS_MAGIC+1
        cmp     %'7',a
        jnz     vq_f
        lda     @SYS_MAGIC+2
        cmp     %'4',a
        jnz     vq_f
        lda     @SYS_MAGIC+3
        cmp     %MAGIC_VER,a
        jnz     vq_f
        lda     @SYS_ROMID
        cmp     %hi(ROMID),a
        jnz     vq_f
        lda     @SYS_ROMID+1
        cmp     %lo(ROMID),a
        jnz     vq_f
        lda     @V_DP           ; DP0 <= HERE <= DICT_TOP
        mov     a,XH
        lda     @V_DP+1
        mov     a,X
        movd    X,T1
        sub     %lo(DICT_TOP+1),T1
        sbb     %hi(DICT_TOP+1),T1H
        jc      vq_f
        movd    X,T1
        sub     %lo(DP0),T1
        sbb     %hi(DP0),T1H
        jnc     vq_f
        lda     @V_LATEST       ; LATEST is the ROM's or below HERE
        mov     a,YH
        lda     @V_LATEST+1
        mov     a,Y
        cmp     %lo(__last_header),Y
        jnz     vq_l
        cmp     %hi(__last_header),YH
        jz      vq_s
vq_l:   movd    Y,T1
        sub     X,T1
        sbb     XH,T1H
        jc      vq_f
        movd    Y,T1
        sub     %lo(DP0),T1
        sbb     %hi(DP0),T1H
        jnc     vq_f
vq_s:   call    @checksum
        lda     @SYS_SUM
        cmp     T1H,a
        jnz     vq_f
        lda     @SYS_SUM+1
        cmp     T1,a
        jnz     vq_f
        br      @p_true
vq_f:   br      @p_false

; A fresh, empty dictionary.
init_sys:
        mov     %'F',a
        sta     @SYS_MAGIC
        mov     %'7',a
        sta     @SYS_MAGIC+1
        mov     %'4',a
        sta     @SYS_MAGIC+2
        mov     %MAGIC_VER,a
        sta     @SYS_MAGIC+3
        mov     %hi(ROMID),a
        sta     @SYS_ROMID
        mov     %lo(ROMID),a
        sta     @SYS_ROMID+1
        mov     %hi(DP0),a
        sta     @V_DP
        mov     %lo(DP0),a
        sta     @V_DP+1
        mov     %hi(__last_header),a
        sta     @V_LATEST
        mov     %lo(__last_header),a
        sta     @V_LATEST+1
        clr     a
        sta     @V_BASE
        mov     %10,a
        sta     @V_BASE+1
        mov     %hi(DWELL_DEF),a
        sta     @V_DWELL
        mov     %lo(DWELL_DEF),a
        sta     @V_DWELL+1
        clr     a
        sta     @V_PREC
        mov     %PREC_DEF,a
        sta     @V_PREC+1
        call    @seal
        rets

;@word INIT-SYS x_initsys
x_initsys:
        call    @init_sys
        br      @p_next

        header  "COLD",x_cold
        clr     a
        sta     @SYS_MAGIC
        br      @cart_entry

;@word (RESTART) x_restart
x_restart:
        br      @cart_entry

        header  "BYE",x_bye
        call    @hal_fclose
        call    @seal
        call    @hal_page
        call    @hal_bye

; MCALL ( addr -- )  Call machine code at addr; it must end with RETS.
; r0-r15 (A, B, r2-r15) are loaded from MREGS first and stored back into
; it afterwards, so MREGS carries arguments in and results out.  Forth's
; own r4-r19 are put back after the call; r16-r31 are free to use.
        header  "MCALL",x_mcall
        movd    TOS,T1
        DPOP
        call    @os_save
        mov     %15,b           ; r15-r2 from MREGS
mc1:    lda     @V_MREGS(b)
        sta     @0(b)
        dec     b
        cmp     %1,b
        jnz     mc1
        lda     @V_MREGS+1      ; then B and A
        mov     a,b
        lda     @V_MREGS
        call    *T1
        sta     @V_MREGS        ; A and B back
        mov     b,a
        sta     @V_MREGS+1
        mov     %15,b           ; r15-r2 back
mc2:    lda     @0(b)
        sta     @V_MREGS(b)
        dec     b
        cmp     %1,b
        jnz     mc2
        call    @os_rest
        NEXT
        CONST   "MREGS",c_mregs,V_MREGS

; (CI=) ( c-addr1 u1 c-addr2 u2 -- flag )  equal, ignoring case
;@word (CI=) x_cieq
x_cieq: movd    TOS,Z
        POPR    YH,Y
        POPR    XH,X
        DPOP
        mov     X,a
        cmp     Z,a
        jnz     ci_n
        mov     XH,a
        cmp     ZH,a
        jnz     ci_n
        movd    TOS,X
ci_l:   mov     Z,a
        or      ZH,a
        jz      ci_y
        lda     *X
        call    @sf_upc
        mov     a,T1
        lda     *Y
        call    @sf_upc
        cmp     T1,a
        jnz     ci_n
        incd    X
        incd    Y
        decd    Z
        jmp     ci_l
ci_y:   br      @p_true
ci_n:   br      @p_false

; Locals: a frame on the return stack, cells at LP+0, +2, ..., the old LP
; above them.  (LOCALS) n_init n_total (inline bytes) builds it, taking
; n_init cells off the data stack (top of stack first); (L@) / (L!) off
; (inline byte) read and write a local; (LDROP) 2n removes the frame.
;@word (LOCALS) x_plocals
x_plocals:
        lda     *IP
        mov     a,T1            ; n_init
        incd    IP
        lda     *IP
        mov     a,T2            ; n_total
        incd    IP
        lda     @V_LP
        mov     a,XH
        lda     @V_LP+1
        mov     a,X
        RPUSHR  XH,X
        mov     T2,a
        add     a,a
        sub     a,RS
        sbb     %0,RSH
        cmp     %3Fh,RSH
        jc      plc1
        br      @rs_full
plc1:   mov     RSH,a
        sta     @V_LP
        mov     RS,a
        sta     @V_LP+1
        movd    RS,Y
        mov     T1,a
        jz      plc_x
plc_l:  mov     TOSH,a
        sta     *Y
        incd    Y
        mov     TOS,a
        sta     *Y
        incd    Y
        DPOP
        djnz    T1,plc_l
plc_x:  NEXT

; X = LP + inline offset
lp_off: lda     *IP
        mov     a,b
        incd    IP
        lda     @V_LP
        mov     a,XH
        lda     @V_LP+1
        mov     a,X
        add     b,X
        adc     %0,XH
        rets

;@word (L@) x_lfetch
x_lfetch:
        DPUSH
        call    @lp_off
        lda     *X
        mov     a,TOSH
        incd    X
        lda     *X
        mov     a,TOS
        NEXT

;@word (L!) x_lstore
x_lstore:
        call    @lp_off
        mov     TOSH,a
        sta     *X
        incd    X
        mov     TOS,a
        sta     *X
        DPOP
        NEXT

;@word (LDROP) x_ldrop
x_ldrop:
        call    @lp_off
        movd    X,RS
        RPOPR   XH,X
        mov     XH,a
        sta     @V_LP
        mov     X,a
        sta     @V_LP+1
        NEXT

; NEXT, compiles a jump here, for machine code made with CODE
dnext:  NEXT

; (ERRMSG) ( n -- c-addr u true | n false )
;@word (ERRMSG) x_errmsg
x_errmsg:
        movd    %errtab,Y
em_l:   call    @ldcell         ; X = code, Y -> counted string
        mov     X,a
        or      XH,a
        jz      em_no
        mov     X,a
        cmp     TOS,a
        jnz     em_n
        mov     XH,a
        cmp     TOSH,a
        jz      em_yes
em_n:   lda     *Y
        inc     a
        add     a,Y
        adc     %0,YH
        jmp     em_l
em_no:  DPUSH
        br      @p_false
em_yes: lda     *Y
        mov     a,T1
        incd    Y
        movd    Y,TOS
        DPUSH
        mov     T1,TOS
        clr     TOSH
        DPUSH
        br      @p_true

errtab: dw      -3
        cstr    "Stack full"
        dw      -4
        cstr    "Stack empty"
        dw      -5
        cstr    "Return stack full"
        dw      -6
        cstr    "Return stack empty"
        dw      -8
        cstr    "Dictionary full"
        dw      -10
        cstr    "Divide by zero"
        dw      -11
        cstr    "Out of range"
        dw      -14
        cstr    "Compile only"
        dw      -15
        cstr    "Can't FORGET that"
        dw      -16
        cstr    "Name expected"
        dw      -19
        cstr    "Name too long"
        dw      -21
        cstr    "Unsupported"
        dw      -22
        cstr    "Control mismatch"
        dw      -24
        cstr    "Bad number"
        dw      -28
        cstr    "BREAK"
        dw      -37
        cstr    "I/O error"
        dw      -38
        cstr    "File not found"
        dw      -39
        cstr    "End of file"
        dw      -258
        cstr    "File already open"
        dw      -42
        cstr    "Float divide by 0"
        dw      -43
        cstr    "Float out of range"
        dw      -44
        cstr    "Float stack full"
        dw      -45
        cstr    "Float stack empty"
        dw      -46
        cstr    "Bad float argument"
        dw      -300
        cstr    "Bad image"
        dw      0

; SEE's table: an address, the headerless word that shows it, and the
; name shown.  First the internal words a definition can hold (their
; handlers show what follows them in the definition), then the code
; fields of defining words (their handlers show the body).  LIT and
; (FLIT) show no name, just their value.
seetab: dw      x_lit,h__28SLIT_29
        cstr    ""
        dw      x_flit,h__28SFLIT_29
        cstr    ""
        dw      x_branch,h__28SBR_29
        cstr    "BRANCH"
        dw      x_qbranch,h__28SBR_29
        cstr    "?BRANCH"
        dw      x_pdo,h__28SLOOP_29
        cstr    "DO"
        dw      x_pqdo,h__28SLOOP_29
        cstr    "?DO"
        dw      x_ploop,h__28SLOOP_29
        cstr    "LOOP"
        dw      x_pploop,h__28SLOOP_29
        cstr    "+LOOP"
        dw      x_psquote,h__28SSTR_29
        cstr    "S"""
        dw      x_pcquote,h__28SSTR_29
        cstr    "C"""
        dw      x_pdotq,h__28SSTR_29
        cstr    "."""
        dw      x_pabortq,h__28SSTR_29
        cstr    "ABORT"""
        dw      x_pdoes,h__28SDOES_29
        cstr    "DOES>"
        dw      x_plocals,h__28SLOC_29
        cstr    "LOCALS"
        dw      x_lfetch,h__28SLB_29
        cstr    "L@"
        dw      x_lstore,h__28SLB_29
        cstr    "L!"
        dw      x_ldrop,h__28SLB_29
        cstr    "LDROP"
        dw      0

;---------------------------------------------------------- constants -------
        CONST   "BL",c_bl,32
        CONST   "TRUE",c_true,-1
        CONST   "FALSE",c_false,0
        CONST   "STATE",c_state,V_STATE
        CONST   ">IN",c_in,V_IN
        CONST   "BASE",c_base,V_BASE
        CONST   "DWELL",c_dwell,V_DWELL
        CONST   "LATEST",c_latest,V_LATEST
        CONST   "DP",c_dp,V_DP
        CONST   "PAD",c_pad,PAD
        CONST   "TIB",c_tib,TIB
        CONST   "S0",c_s0,S0
        CONST   "R0",c_r0,R0
        CONST   "DP0",c_dp0,DP0
        CONST   "R/O",c_ro,0
        CONST   "W/O",c_wo,1
        CONST   "R/W",c_rw,2

;@word HANDLER c_handler
c_handler:
        br      @docon
        dw      V_HANDLER
;@word HLD c_hld
c_hld:  br      @docon
        dw      V_HLD
;@word CSP c_csp
c_csp:  br      @docon
        dw      V_CSP
;@word ERRW c_errw
c_errw: br      @docon
        dw      V_ERRW
;@word ABORTQ c_abortq
c_abortq:
        br      @docon
        dw      V_ABORTQ
;@word LINENO c_lineno
c_lineno:
        br      @docon
        dw      V_LINENO
;@word ERRLINE c_errline
c_errline:
        br      @docon
        dw      V_ERRLINE
;@word CURXT c_curxt
c_curxt:
        br      @docon
        dw      V_CURXT
;@word ILEN c_ilen
c_ilen: br      @docon
        dw      V_ILEN
;@word OLDING c_olding
c_olding:
        br      @docon
        dw      V_OLDING
;@word SRCID c_srcid
c_srcid:
        br      @docon
        dw      V_SRCID
;@word INCOPEN c_incopen
c_incopen:
        br      @docon
        dw      V_INCOPEN
;@word INCSUSP c_incsusp
c_incsusp:
        br      @docon
        dw      V_INCSUSP
;@word INCNAME c_incname
c_incname:
        br      @docon
        dw      V_INCNAME
;@word SBSEL c_sbsel
c_sbsel:
        br      @docon
        dw      V_SBSEL
;@word SBUF c_sbuf
c_sbuf: br      @docon
        dw      SBUF
;@word WBUF c_wbuf
c_wbuf: br      @docon
        dw      WBUF
;@word FLINE c_fline
c_fline:
        br      @docon
        dw      FLINE
;@word IMGBUF c_imgbuf
c_imgbuf:
        br      @docon
        dw      IMGBUF
;@word DICT-TOP c_dicttop
c_dicttop:
        br      @docon
        dw      DICT_TOP
;@word ROMID c_romid
c_romid:
        br      @docon
        dw      ROMID
;@word LP c_lp
c_lp:   br      @docon
        dw      V_LP
;@word LOCE c_loce
c_loce: br      @docon
        dw      V_LOCE
;@word LOCT c_loct
c_loct: br      @docon
        dw      V_LOCT
;@word SYS-SUM c_syssum
c_syssum:
        br      @docon
        dw      SYS_SUM
