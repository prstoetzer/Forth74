\ =============================================================================
\ Forth74 floating point, high-level part (the arithmetic is in float.asm).
\ Floats are 16-digit decimal numbers, 10 bytes each, on their own stack.
\ =============================================================================

: FLOATS ( n1 -- n2 )  10 * ;
: FLOAT+ ( f-addr1 -- f-addr2 )  10 + ;
: FALIGN ;
: FALIGNED ( addr -- f-addr ) ;
: S>F ( n -- ) ( F: -- r )  S>D D>F ;
: F>S ( -- n ) ( F: r -- )  F>D OVER S>D NIP <> IF -11 THROW THEN ;
: >FLOAT ( c-addr u -- true | false ) ( F: -- r | )  0 (>FLOAT) ;
: FMAX ( F: r1 r2 -- r3 )  FOVER FOVER F< IF FSWAP THEN FDROP ;
: FMIN ( F: r1 r2 -- r3 )  FOVER FOVER F< 0= IF FSWAP THEN FDROP ;
: F~ ( -- flag ) ( F: r1 r2 r3 -- )
   FDUP F0= IF FDROP F= EXIT THEN
   FDUP F0> IF FROT FROT F- FABS FSWAP F< EXIT THEN
   FROT FROT FOVER FOVER F- FABS FROT FROT FABS FSWAP FABS F+
   FROT FABS F* F< ;
: FVARIABLE ( "name" -- )  CREATE HERE 10 DUP ALLOT ERASE ;
: FCONSTANT ( "name" -- ) ( F: r -- )
   PARSE-NAME (HEADER) &dofcon (CF,) HERE 10 ALLOT F! ;
: FVALUE ( "name" -- ) ( F: r -- )
   PARSE-NAME (HEADER) &dofval (CF,) HERE 10 ALLOT F! ;
: FLITERAL ( F: r -- )  ?COMP ['] (FLIT) COMPILE, HERE 10 ALLOT F! ; IMMEDIATE
: PRECISION ( -- u )  (PREC) @ ;
: SET-PRECISION ( u -- )  1 MAX 16 MIN (PREC) ! ;
FCONST PI 3.141592653589793

\ ------------------------------------------------------------------- output --
\ REPRESENT puts PRECISION digits in FDIG; the words below lay them out.
H: (FDIGITS) ( -- n neg ) ( F: r -- )
   FDIG 18 [CHAR] 0 FILL  FDIG PRECISION REPRESENT DROP ;
H: (FTRIM) ( -- k )  \ digits up to the last nonzero one, at least 1
   PRECISION BEGIN DUP 1 > WHILE DUP 1- FDIG + C@ [CHAR] 0 = WHILE 1- REPEAT THEN ;
H: (FTYPE) ( c-addr u -- )  DUP 1+ ?FIT TYPE SPACE ;
H: (FEXP) ( n -- )  DUP ABS 0 #S 2DROP 0< IF [CHAR] - HOLD THEN [CHAR] E HOLD ;
H: (FSIGN) ( flag -- )  IF [CHAR] - HOLD THEN ;
H: (FS.) ( n neg -- )
   SWAP <# 1- (FEXP)  FDIG 1+ (FTRIM) 1- HOLDS  [CHAR] . HOLD  FDIG C@ HOLD
   (FSIGN) 0 0 #> (FTYPE) ;
H: (F.) ( n neg -- )
   >R (FTRIM) <#
   OVER 0> 0= IF
      FDIG SWAP HOLDS  NEGATE 0 ?DO [CHAR] 0 HOLD LOOP  [CHAR] . HOLD [CHAR] 0 HOLD
   ELSE 2DUP < IF
      OVER - OVER FDIG + SWAP HOLDS  [CHAR] . HOLD  FDIG SWAP HOLDS
   ELSE
      [CHAR] . HOLD  SWAP OVER - 0 ?DO [CHAR] 0 HOLD LOOP  FDIG SWAP HOLDS
   THEN THEN
   R> (FSIGN) 0 0 #> (FTYPE) ;
H: (FE.) ( n neg -- )
   >R 1- DUP 300 + 3 MOD TUCK - SWAP 1+ (FTRIM) OVER MAX
   <# ROT (FEXP)
   2DUP < IF OVER FDIG + OVER 3 PICK - HOLDS THEN
   DROP [CHAR] . HOLD FDIG SWAP HOLDS
   R> (FSIGN) 0 0 #> (FTYPE) ;
\ F. uses fixed notation from 0.0001 up to PRECISION integer digits,
\ scientific notation beyond.
: F. ( F: r -- )
   (FDIGITS) BASE @ >R DECIMAL
   OVER DUP PRECISION > SWAP -3 < OR IF (FS.) ELSE (F.) THEN
   R> BASE ! ;
: FS. ( F: r -- )  (FDIGITS) BASE @ >R DECIMAL (FS.) R> BASE ! ;
: FE. ( F: r -- )  (FDIGITS) BASE @ >R DECIMAL (FE.) R> BASE ! ;
: F.S ( -- )
   [CHAR] < EMIT FDEPTH (.DEC) [CHAR] > EMIT SPACE
   FDEPTH 0 ?DO FDEPTH I - 1- FPICK F. LOOP ;

\ ----------------------------------------------------- elementary functions --
\ Range reduction to a small interval, then a short polynomial (Chebyshev
\ fits, coefficient tables in ftables.fth, made by tools/gentables.py).
\ Results are good to a few units in the 16th digit.  Constants that do
\ not fit 16 digits exactly come in two parts (hi + lo).
HFCONST F0 0E0
HFCONST F1 1E0
HFCONST F2 2E0
HFCONST FHALF 0.5E0
HFCONST PI2HI 1.570796326794896E0
HFCONST PI2LO 6.192313216916398E-16
HFCONST PIHI 3.141592653589793E0
HFCONST PILO 2.384626433832795E-16
HFCONST LN2 0.6931471805599453E0
HFCONST LOG10E 0.4342944819032518E0
H: (FTAB) ( addr k -- ) ( F: -- r )  10 * + F@ ;
\ r + pi/2 or r - pi/2 (flag true), r + pi or r - pi
H: (+PI/2) ( flag -- ) ( F: r -- r' )
   IF PI2HI F- PI2LO F- ELSE PI2HI F+ PI2LO F+ THEN ;
H: (+PI) ( flag -- ) ( F: r -- r' )
   IF PIHI F- PILO F- ELSE PIHI F+ PILO F+ THEN ;

\ sin r = r S(r^2) for |r| <= pi/4;  cos r = sqrt(1 - sin^2 r) there
H: (SINR) ( F: r -- sin r )  FDUP FDUP F* &SINP 6 (POLY) F* ;
H: (COSS) ( F: s -- c )  FDUP F* F1 FSWAP F- FSQRT ;
\ Big arguments, |x| >= 1E6 (Payne and Hanek): (TDIGS) works out
\ t = |x| 2/pi digit by digit from x's 16 digits and the 2/pi table.  Only
\ t's last two integer digits matter (for k mod 4), and 34 fraction digits;
\ they go in a 36-byte frame on the return stack.  r = (t - k) pi/2.
H: (TRIGBIG) ( F: x -- r ) ( -- q )
   FDUP F0< FABS FDIG 16 REPRESENT 2DROP
   RP@ 36 - DUP RP! TUCK (TDIGS)              ( neg fb up )
   >R DUP C@ 2* OVER 1+ C@ + R@ - 3 AND SWAP  \ k mod 4 = 2 t1 + t0 (+1)
   [CHAR] . OVER 1+ C! 1+ 35 >FLOAT DROP R> IF FNEGATE THEN
   RP@ 36 + RP!
   FDUP PI2LO F* FSWAP PI2HI F* F+
   SWAP IF NEGATE 3 AND FNEGATE THEN ;
\ x = k pi/2 + r, |r| <= pi/4; pi/2 in three parts (Cody and Waite),
\ exact for k up to 6 digits
H: (TRIG) ( F: x -- r ) ( -- q )
   FDUP FABS 1E6 F< 0= IF (TRIGBIG) EXIT THEN
   FDUP 0.6366197723675813E0 F* FROUND
   FDUP 1.570796326E0 F* FROT FSWAP F-
   FOVER 7.948966192E-10 F* F-
   FOVER 3.132169163975144E-20 F* F-
   FSWAP F>D DROP 3 AND ;
: FSIN ( F: x -- r )  (TRIG) (SINR)  DUP 1 AND IF (COSS) THEN  2 AND IF FNEGATE THEN ;
: FCOS ( F: x -- r )
   (TRIG) (SINR)  DUP 1 AND 0= IF (COSS) THEN  1+ 2 AND IF FNEGATE THEN ;
: FSINCOS ( F: x -- r1 r2 )
   (TRIG) (SINR) FDUP (COSS)
   DUP 1 AND IF FSWAP FNEGATE THEN
   2 AND IF FNEGATE FSWAP FNEGATE FSWAP THEN ;
: FTAN ( F: x -- r )  FSINCOS F/ ;

\ atan x = atan c + atan t, c = k/10 nearest x, t = (x - c)/(1 + x c)
: FATAN ( F: x -- r )
   FDUP F0< >R FABS
   FDUP F1 F> DUP >R IF F1 FSWAP F/ THEN
   FDUP 1 (F10*) FROUND FDUP F>S -1 (F10*)
   FOVER FOVER F- FROT FROT F* F1 F+ F/
   FDUP FDUP F* &ATANP 4 (POLY) F*
   &ATANT SWAP (FTAB) F+
   R> IF FNEGATE FALSE (+PI/2) THEN
   R> IF FNEGATE THEN ;
: FATAN2 ( F: y x -- r )
   FOVER F0= FDUP F0= AND IF FDROP EXIT THEN
   FOVER FABS FOVER FABS F> IF
      FOVER F0< >R FSWAP F/ FATAN FNEGATE R> (+PI/2) EXIT
   THEN
   FOVER F0< >R FDUP F0< >R F/ FATAN
   R> IF R> (+PI) ELSE R> DROP THEN ;
H: (SQ1-) ( F: x -- r )  \ sqrt((1-x)(1+x)), |x| <= 1
   FDUP FABS F1 F> IF -46 THROW THEN  FDUP F1 F- FNEGATE FSWAP F1 F+ F* FSQRT ;
: FASIN ( F: x -- r )  FDUP (SQ1-) FATAN2 ;
: FACOS ( F: x -- r )  FDUP (SQ1-) FSWAP FATAN2 ;

\ e^(r+rlo) - 1 for 0 <= r < 2.4, rlo tiny: r = k/10 + r', 0 <= r' < 0.1,
\ e^r - 1 = t + q + tq, t = e^(k/10) - 1 from the table, q = r' + r'^2 P(r')
H: (EXPM1R) ( F: r rlo -- r2 )
   FOVER 1 (F10*) FLOOR F>S 0 MAX DUP S>F -1 (F10*) FROT FSWAP F- F+
   FDUP FDUP F* FOVER &EXPP 6 (POLY) F* F+
   &EXPT SWAP (FTAB) FOVER FOVER F* F+ F+ ;
\ e^x = m 10^n, 1 <= m < 10: n = floor(x / ln 10), m = e^r,
\ r = x - n ln10 (ln10 in two parts)
H: (FEXPN) ( F: x -- m ) ( -- n )
   FDUP LOG10E F* FLOOR FDUP F>S
   FDUP 2.302585092994E0 F* FROT FSWAP F-
   FSWAP -4.568401799145468E-14 F*
   (EXPM1R) F1 F+ ;
: FEXP ( F: x -- r )
   FDUP 293E0 F> IF -43 THROW THEN
   FDUP -296E0 F< IF FDROP F0 EXIT THEN
   (FEXPN) (F10*) ;
\ e^x - 1 = -E/(1+E) for x < 0, E = e^-x - 1;  -E + E^2/(1+E) near 0
: FEXPM1 ( F: x -- r )
   FDUP FABS 2.4E0 F< 0= IF FEXP F1 F- EXIT THEN
   FDUP F0< 0= IF F0 (EXPM1R) EXIT THEN
   FDUP -0.1E0 F< FNEGATE F0 (EXPM1R)
   IF FDUP F1 F+ F/ FNEGATE ELSE FDUP FDUP F* FOVER F1 F+ F/ FSWAP F- THEN ;
\ 10^x = 10^n 10^(k/10) e^(g ln10), n = floor(x), x - n = k/10 + g
: FALOG ( F: x -- r )
   FDUP 127E0 F> IF -43 THROW THEN
   FDUP -129E0 F< IF FDROP F0 EXIT THEN
   FDUP FLOOR FDUP F>S F-  FDUP 1 (F10*) FLOOR FDUP F>S -1 (F10*) F-
   2.302585092994046E0 F* F0 (EXPM1R) F1 F+ &T10 SWAP (FTAB) F* (F10*) ;

\ ln(1+d), 1/2 <= 1+d <= 2, d exact: c = 1+d cut to 1/16 (1/32 below 1),
\ toward 1 so |ln c| <= |ln(1+d)|; ln(1+d) = ln c + 2 atanh t,
\ t = (1+d-c)/(1+d+c), |t| < 1/32
H: (LN1P) ( F: d -- r )
   FDUP F0< DUP >R IF FDUP FHALF F+ 32E0 F* FNEGATE FLOOR FNEGATE
   ELSE FDUP 16E0 F* FLOOR THEN
   FDUP F>S
   R@ IF 0.03125E0 F* FHALF F- ELSE 0.0625E0 F* THEN
   FOVER FOVER F- FROT FROT F+ F2 F+ F/
   FDUP FDUP F* FDUP &ATHP 3 (POLY) F* FOVER F* F+ FDUP F+
   R> IF &LNL ELSE &LNT THEN SWAP (FTAB) F+ ;
\ x = 10^E 2^j m, 1/2 <= m < 2: ln m, j and E.  ln x = E ln10 + j ln2 + ln m,
\ the constants in two parts; the exact hi parts are added last.
H: (LNRED) ( F: x -- r ) ( -- E j )
   FDUP F0> 0= IF -46 THROW THEN
   (FSPLIT) FDUP FHALF F< IF 1 (F10*) 1- THEN
   0 BEGIN FDUP F2 F< 0= WHILE FHALF F* 1+ REPEAT
   F1 F- (LN1P) ;
: FLN ( F: x -- r )
   (LNRED) OVER S>F 4.568401799145468E-14 F* DUP S>F 4.530941723212146E-14 F* F+ F+
   S>F 0.6931471805599E0 F* S>F 2.302585092994E0 F* F+ F+ ;
: FLOG ( F: x -- r )
   (LNRED) DUP S>F 4.530941723212146E-14 F* F+ S>F 0.6931471805599E0 F* F+
   LOG10E F* S>F F+ ;
: FLNP1 ( F: x -- r )
   FDUP FABS 1E-17 F< IF EXIT THEN          \ ln(1+x) rounds to x
   FDUP -0.5E0 F< 0= FDUP F1 F< AND IF (LN1P) EXIT THEN  F1 F+ FLN ;

\ x^n for 0 < n <= 1024 by squaring, as r 10^e: the product r and the
\ square s are kept between 0.1 and 1 and their exponents counted apart
\ (stopping at 2000, far out of range), so no step overflows or
\ underflows and the caller sees only the final result's range.
H: (SAT) ( n -- n' )  -2000 MAX 2000 MIN ;
H: (FPOWN) ( n -- e ) ( F: x -- r )
   (FSPLIT) 0 SWAP F1 FSWAP                          ( n e f ) ( F: r s )
   BEGIN 2 PICK WHILE
      2 PICK 1 AND IF FSWAP FOVER F* (FSPLIT) OVER + ROT + (SAT) SWAP FSWAP THEN
      ROT 2/ -ROT
      2 PICK IF FDUP F* (FSPLIT) SWAP 2* + (SAT) THEN
   REPEAT DROP NIP FDROP ;
: F** ( F: x y -- r )
   FDUP F0= IF FDROP FDROP F1 EXIT THEN
   FOVER F0= IF FDUP F0< FDROP FDROP IF -42 THROW THEN F0 EXIT THEN
   FDUP FDUP FROUND F= IF
      FDUP FABS 1024E0 F> 0= IF
         F>S DUP 0< SWAP ABS (FPOWN) SWAP IF NEGATE F1 FSWAP F/ THEN (F10*) EXIT
      THEN
      FOVER F0< IF   \ x < 0, large integer y: the sign from y's parity
         FDUP FHALF F* FDUP FROUND F= 0= >R FSWAP FABS FSWAP
         FSWAP FLN F* FEXP R> IF FNEGATE THEN EXIT
      THEN
   THEN
   FOVER F0< IF -46 THROW THEN
   FSWAP FLN F* FEXP ;

\ e^x / 2 for x > 20, where e^-x no longer counts: halved before scaling,
\ so sinh and cosh reach the top of the range though e^x is beyond it
H: (EXPH) ( F: x -- r )  FDUP 294E0 F> IF -43 THROW THEN (FEXPN) FHALF F* (F10*) ;
: FSINH ( F: x -- r )
   FDUP F0< >R FABS
   FDUP 20E0 F> IF (EXPH) ELSE FEXPM1 FDUP FDUP F1 F+ F/ F+ FHALF F* THEN
   R> IF FNEGATE THEN ;
: FCOSH ( F: x -- r )
   FABS FDUP 20E0 F> IF (EXPH) EXIT THEN FEXP FDUP F1 FSWAP F/ F+ FHALF F* ;
: FTANH ( F: x -- r )
   FDUP F0< >R FABS FDUP 23E0 F> IF FDROP F1 ELSE
   FDUP F+ FEXPM1 FDUP F2 F+ F/ THEN R> IF FNEGATE THEN ;
: FASINH ( F: x -- r )
   FDUP F0< >R FABS
   FDUP 1E20 F> IF FLN LN2 F+ ELSE
      FDUP FDUP F* FDUP F1 F+ FSQRT F1 F+ F/ F+ FLNP1 THEN
   R> IF FNEGATE THEN ;
: FACOSH ( F: x -- r )
   FDUP F1 F< IF -46 THROW THEN
   FDUP 1E20 F> IF FLN LN2 F+ EXIT THEN
   F1 F- FDUP FDUP F2 F+ F* FSQRT F+ FLNP1 ;
: FATANH ( F: x -- r )
   FDUP FABS F1 F< 0= IF -46 THROW THEN
   FDUP F0< >R FABS FDUP FDUP F+ FSWAP F1 FSWAP F- F/ FLNP1 FHALF F*
   R> IF FNEGATE THEN ;
