\ =============================================================================
\ Forth74 high-level kernel.  Metacompiled on the host by tools/meta.py into
\ kernel_hl.asm.   "H:" defines a word without a dictionary header.
\ The code words it uses are in prims.asm; the OS interface is in hal.asm.
\ =============================================================================

\ ------------------------------------------------------------------ stack --
: 2OVER ( a b c d -- a b c d a b )  3 PICK 3 PICK ;
: ROLL ( xu .. x0 u -- xu-1 .. x0 xu )  ?DUP IF SWAP >R 1- RECURSE R> SWAP THEN ;
: NOOP ;
: ALIGN ;

\ ------------------------------------------------------------- arithmetic --
: WITHIN ( n lo hi -- flag )  OVER - >R - R> U< ;
: M+ ( d n -- d )  S>D D+ ;
: D- ( d1 d2 -- d3 )  DNEGATE D+ ;
: D0= ( d -- flag )  OR 0= ;
: D0< ( d -- flag )  NIP 0< ;
: D= ( d1 d2 -- flag )  ROT = >R = R> AND ;
: D< ( d1 d2 -- flag )  ROT 2DUP = IF 2DROP U< ELSE > NIP NIP THEN ;
: DU< ( ud1 ud2 -- flag )  ROT 2DUP = IF 2DROP U< ELSE U> NIP NIP THEN ;
: DMAX ( d1 d2 -- d3 )  2OVER 2OVER D< IF 2SWAP THEN 2DROP ;
: DMIN ( d1 d2 -- d3 )  2OVER 2OVER D< 0= IF 2SWAP THEN 2DROP ;
: M* ( n1 n2 -- d )  2DUP XOR >R ABS SWAP ABS UM* R> 0< IF DNEGATE THEN ;
: SM/REM ( d n -- rem quot )
   2DUP XOR >R  OVER >R  ABS >R DABS R> UM/MOD
   SWAP R> 0< IF NEGATE THEN  SWAP R> 0< IF NEGATE THEN ;
: FM/MOD ( d n -- rem quot )
   DUP >R SM/REM
   OVER 0<> IF OVER R@ XOR 0< IF 1- SWAP R@ + SWAP THEN THEN
   R> DROP ;
: /MOD ( n1 n2 -- rem quot )  >R S>D R> SM/REM ;
: / ( n1 n2 -- quot )  /MOD NIP ;
: MOD ( n1 n2 -- rem )  /MOD DROP ;
: */MOD ( n1 n2 n3 -- rem quot )  >R M* R> SM/REM ;
: */ ( n1 n2 n3 -- quot )  */MOD NIP ;

\ ------------------------------------------------------------ memory, text --
: MOVE ( src dst u -- )  >R 2DUP U< IF R> CMOVE> ELSE R> CMOVE THEN ;
: ERASE ( addr u -- )  0 FILL ;
: BLANK ( addr u -- )  BL FILL ;
: /STRING ( c-addr u n -- c-addr' u' )  ROT OVER + -ROT - ;
: -TRAILING ( c-addr u -- c-addr u' )
   BEGIN DUP WHILE 2DUP + 1- C@ BL = WHILE 1- REPEAT THEN ;
: SEARCH ( c-addr1 u1 c-addr2 u2 -- c-addr3 u3 flag )
   2>R 2DUP BEGIN
      DUP R@ < IF 2DROP 2R> 2DROP FALSE EXIT THEN
      OVER R@ 2R@ DROP R@ COMPARE 0= IF 2SWAP 2DROP 2R> 2DROP TRUE EXIT THEN
      1 /STRING
   AGAIN ;
: SPACE  BL EMIT ;
: SPACES ( n -- )  BEGIN DUP 0> WHILE SPACE 1- REPEAT DROP ;
: DECIMAL  10 BASE ! ;
: HEX  16 BASE ! ;

\ --------------------------------------------------------- number output --
: <#  PAD HLD ! ;
: HOLD ( c -- )  HLD @ 1- DUP HLD ! C! ;
: HOLDS ( c-addr u -- )  BEGIN DUP WHILE 1- 2DUP + C@ HOLD REPEAT 2DROP ;
H: >DIGIT ( u -- c )  DUP 9 > IF 7 + THEN [CHAR] 0 + ;
: # ( ud -- ud' )  0 BASE @ UM/MOD >R BASE @ UM/MOD R> ROT >DIGIT HOLD ;
: #S ( ud -- 0 0 )  BEGIN # 2DUP OR 0= UNTIL ;
: #> ( ud -- c-addr u )  2DROP HLD @ PAD OVER - ;
: SIGN ( n -- )  0< IF [CHAR] - HOLD THEN ;
H: (D.) ( d -- c-addr u )  TUCK DABS <# #S ROT SIGN #> ;
: D.R ( d w -- )  >R (D.) R> OVER - SPACES TYPE ;
: D. ( d -- )  (D.) DUP 1+ ?FIT TYPE SPACE ;
: .R ( n w -- )  >R S>D R> D.R ;
: . ( n -- )  S>D D. ;
: U.R ( u w -- )  0 SWAP D.R ;
: U. ( u -- )  0 D. ;
: UD. ( ud -- )  <# #S #> DUP 1+ ?FIT TYPE SPACE ;
: ? ( addr -- )  @ . ;
H: (.DEC) ( u -- )  BASE @ SWAP DECIMAL 0 <# #S #> TYPE BASE ! ;
: .S ( -- )
   [CHAR] < EMIT DEPTH (.DEC) [CHAR] > EMIT SPACE
   DEPTH 0 ?DO DEPTH I - 1- PICK S>D (D.) DUP 1+ ?FIT TYPE SPACE LOOP ;
: DUMP ( addr u -- )
   BASE @ >R HEX  OVER + SWAP
   BEGIN 2DUP U> WHILE
      CR DUP 0 <# # # # # #> TYPE
      8 0 DO DUP I + C@ 0 <# # # #> SPACE TYPE LOOP
      8 +
   REPEAT 2DROP R> BASE ! ;

\ ------------------------------------------------------------- exceptions --
\ The CATCH frame on the return stack: data stack pointer, FP stack
\ pointer, locals frame, previous frame.  THROW restores all three.
: CATCH ( i*x xt -- j*x 0 | i*x n )
   SP@ >R FSP @ >R LP @ >R HANDLER @ >R RP@ HANDLER !
   EXECUTE R> HANDLER ! R> DROP R> DROP R> DROP 0 ;
: THROW ( k*x n -- k*x | i*x n )
   ?DUP IF
      HANDLER @ ?DUP 0= IF (RESTART) THEN RP!
      R> HANDLER ! R> LP ! R> FSP ! R> SWAP >R SP! DROP R>
   THEN ;
: ABORT  -1 THROW ;
H: ?COMP  STATE @ 0= -14 AND THROW ;
H: (ERRW!) ( c-addr u -- c-addr u )  OVER ERRW ! DUP ERRW 2 + ! ;
H: (CSP!)  SP@ CSP ! ;
H: (?CSP)  SP@ CSP @ <> -22 AND THROW ;
H: ?ORIG ( addr -- addr )  DUP DP0 HERE WITHIN 0= -22 AND THROW ;
H: (?IO) ( ior -- )  IF -37 THROW THEN ;

\ ---------------------------------------------------------------- numbers --
H: (BASECHAR) ( c -- base | 0 )
   DUP [CHAR] $ = IF DROP 16 EXIT THEN
   DUP [CHAR] # = IF DROP 10 EXIT THEN
   [CHAR] % = IF 2 EXIT THEN 0 ;
H: (BASE?) ( c-addr u -- c-addr' u' )
   DUP IF OVER C@ (BASECHAR) ?DUP IF BASE ! 1 /STRING THEN THEN ;
H: (SIGN?) ( c-addr u -- c-addr' u' flag )
   DUP IF OVER C@ [CHAR] - = IF 1 /STRING TRUE EXIT THEN THEN FALSE ;
: NUMBER? ( c-addr u -- n 1 | d 2 | 0 )
   DUP 0= IF 2DROP 0 EXIT THEN
   DUP 3 = IF OVER C@ [CHAR] ' = IF OVER 2 + C@ [CHAR] ' = IF
      DROP 1+ C@ 1 EXIT THEN THEN THEN
   BASE @ >R  (BASE?) (SIGN?) >R
   DUP 0= IF 2DROP R> DROP R> BASE ! 0 EXIT THEN
   0 0 2SWAP >NUMBER
   DUP 0= IF
      2DROP D>S R> IF NEGATE THEN 1
   ELSE
      1 = SWAP C@ [CHAR] . = AND IF R> IF DNEGATE THEN 2 ELSE 2DROP R> DROP 0 THEN
   THEN
   R> BASE ! ;

\ ------------------------------------------------------------- dictionary --
H: L>XT ( lfa -- xt )  2 + DUP C@ $1F AND + 1+ ;
H: (HEADER) ( c-addr u -- )
   DUP 0= -16 AND THROW  DUP 31 > -19 AND THROW
   DUP 16 + DUP ALLOT NEGATE ALLOT     \ room for this header, a code field and 10 bytes
   HERE >R  LATEST @ ,  DUP C,
   HERE SWAP DUP ALLOT >R SWAP OVER R@ CMOVE R> UPPER
   R> LATEST ! ;
H: (HIDE)  LATEST @ 2 + DUP C@ $40 OR SWAP C! ;
\ ; shows the word that : hid, and only that one: after :NONAME, LATEST is
\ some older word, perhaps one in ROM, and must be left alone.
H: (REVEAL)
   LATEST @ DUP L>XT CURXT @ <> IF DROP EXIT THEN
   2 + DUP C@ DUP $60 AND $40 <> IF 2DROP EXIT THEN
   $BF AND SWAP C! ;
: '  ( "name" -- xt )  PARSE-NAME (ERRW!) SFIND 0= -13 AND THROW ;
: FIND ( c-addr -- c-addr 0 | xt 1 | xt -1 )
   DUP COUNT SFIND ?DUP IF ROT DROP ELSE 2DROP 0 THEN ;
: CREATE ( "name" -- )  PARSE-NAME (HEADER) &dovar (CF,) ;
: VARIABLE ( "name" -- )  CREATE 0 , ;
: 2VARIABLE ( "name" -- )  CREATE 0 , 0 , ;
: CONSTANT ( x "name" -- )  PARSE-NAME (HEADER) &docon (CF,) , ;
: VALUE ( x "name" -- )  PARSE-NAME (HEADER) &doval (CF,) , ;
: 2CONSTANT ( x1 x2 "name" -- )  PARSE-NAME (HEADER) &do2con (CF,) , , ;
: 2VALUE ( x1 x2 "name" -- )  PARSE-NAME (HEADER) &do2val (CF,) , , ;
: BUFFER: ( u "name" -- )  DUP 40 + DUP ALLOT NEGATE ALLOT  CREATE ALLOT ;
: DEFER ( "name" -- )  PARSE-NAME (HEADER) &dodefer (CF,) ['] ABORT , ;
: >BODY ( xt -- addr )  3 + ;
: DEFER! ( xt2 xt1 -- )  3 + ! ;
: DEFER@ ( xt1 -- xt2 )  3 + @ ;
: IMMEDIATE  LATEST @ DUP $4000 U< IF 2 + DUP C@ $80 OR SWAP C! ELSE DROP THEN ;
: [  0 STATE ! ; IMMEDIATE
: ]  -1 STATE ! ;
: :  ( "name" -- )
   PARSE-NAME (HEADER) (HIDE) &docol (CF,) LATEST @ L>XT CURXT ! (CSP!) (LRESET) ] ;
: :NONAME ( -- xt )  HERE DUP CURXT ! &docol (CF,) (CSP!) (LRESET) ] ;
\ ; clears CURXT, so that (ERROR) knows no definition is being compiled.
: ;  ?COMP (?CSP) (LDROP,) ['] EXIT COMPILE, (LRESET) (REVEAL) FALSE CURXT !
   POSTPONE [ ; IMMEDIATE
: RECURSE  ?COMP CURXT @ COMPILE, ; IMMEDIATE
: LITERAL ( x -- )  ?COMP ['] LIT COMPILE, , ; IMMEDIATE
: 2LITERAL ( x1 x2 -- )  ?COMP SWAP POSTPONE LITERAL POSTPONE LITERAL ; IMMEDIATE
: [']  ?COMP ' POSTPONE LITERAL ; IMMEDIATE
: CHAR ( "c" -- c )  PARSE-NAME 0= -16 AND THROW C@ ;
: [CHAR]  ?COMP CHAR POSTPONE LITERAL ; IMMEDIATE
: POSTPONE  ?COMP PARSE-NAME (ERRW!) SFIND ?DUP 0= -13 AND THROW
   0< IF POSTPONE LITERAL ['] COMPILE, COMPILE, ELSE COMPILE, THEN ; IMMEDIATE
: DOES>  ?COMP (LDROP,) (LRESET) ['] (DOES>) COMPILE, &dodoes (CALL,) ; IMMEDIATE
H: (TO,) ( addr xt -- )  STATE @ IF SWAP POSTPONE LITERAL COMPILE, ELSE EXECUTE THEN ;
: TO ( x "name" -- )
   PARSE-NAME (LFIND) IF ['] (L!) COMPILE, C, EXIT THEN
   (ERRW!) SFIND 0= -13 AND THROW DUP >BODY SWAP 1+ @
   DUP &dofval = IF DROP ['] F! (TO,) EXIT THEN
   &do2val = IF ['] 2! (TO,) EXIT THEN
   ['] ! (TO,) ; IMMEDIATE
: IS ( xt "name" -- )
   STATE @ IF POSTPONE ['] POSTPONE DEFER! ELSE ' DEFER! THEN ; IMMEDIATE
: ACTION-OF ( "name" -- xt )
   STATE @ IF POSTPONE ['] POSTPONE DEFER@ ELSE ' DEFER@ THEN ; IMMEDIATE
: MARKER ( "name" -- )  HERE LATEST @ CREATE , , DOES> DUP @ LATEST ! 2 + @ DP ! ;
H: >LINK ( xt -- lfa | 0 )
   LATEST @ BEGIN DUP WHILE 2DUP L>XT = IF NIP EXIT THEN @ REPEAT NIP ;
: FORGET ( "name" -- )
   ' DUP DP0 HERE WITHIN 0= -15 AND THROW
   >LINK ?DUP 0= -15 AND THROW DUP @ LATEST ! DP ! ;
: UNUSED ( -- u )  DICT-TOP HERE - ;
: ENVIRONMENT? ( c-addr u -- false | i*x true )
   2DUP S" FLOATING" COMPARE 0= IF 2DROP TRUE TRUE EXIT THEN
   2DUP S" FLOATING-STACK" COMPARE 0= IF 2DROP 16 TRUE EXIT THEN
   2DUP S" #LOCALS" COMPARE 0= IF 2DROP 16 TRUE EXIT THEN
   2DUP S" MAX-FLOAT" COMPARE 0= IF 2DROP 9.999999999999999E126 TRUE EXIT THEN
   2DUP S" MAX-N" COMPARE 0= IF 2DROP 32767 TRUE EXIT THEN
   2DUP S" MAX-U" COMPARE 0= IF 2DROP -1 TRUE EXIT THEN
   2DUP S" MAX-D" COMPARE 0= IF 2DROP -1 32767 TRUE EXIT THEN
   2DUP S" MAX-UD" COMPARE 0= IF 2DROP -1 -1 TRUE EXIT THEN
   2DUP S" MAX-CHAR" COMPARE 0= IF 2DROP 255 TRUE EXIT THEN
   2DUP S" ADDRESS-UNIT-BITS" COMPARE 0= IF 2DROP 8 TRUE EXIT THEN
   2DUP S" FLOORED" COMPARE 0= IF 2DROP FALSE TRUE EXIT THEN
   2DUP S" /COUNTED-STRING" COMPARE 0= IF 2DROP 255 TRUE EXIT THEN
   2DUP S" /HOLD" COMPARE 0= IF 2DROP 70 TRUE EXIT THEN
   2DUP S" /PAD" COMPARE 0= IF 2DROP 84 TRUE EXIT THEN
   2DUP S" STACK-CELLS" COMPARE 0= IF 2DROP 64 TRUE EXIT THEN
   2DUP S" RETURN-STACK-CELLS" COMPARE 0= IF 2DROP 128 TRUE EXIT THEN
   2DROP FALSE ;

\ -------------------------------------------------------- control flow --
: IF  ?COMP ['] ?BRANCH COMPILE, HERE 0 , ; IMMEDIATE
: AHEAD  ?COMP ['] BRANCH COMPILE, HERE 0 , ; IMMEDIATE
: THEN  ?COMP ?ORIG HERE SWAP ! ; IMMEDIATE
: ELSE  ?COMP POSTPONE AHEAD SWAP POSTPONE THEN ; IMMEDIATE
: BEGIN  ?COMP HERE ; IMMEDIATE
: AGAIN  ?COMP ['] BRANCH COMPILE, , ; IMMEDIATE
: UNTIL  ?COMP ['] ?BRANCH COMPILE, , ; IMMEDIATE
: WHILE  ?COMP POSTPONE IF SWAP ; IMMEDIATE
: REPEAT  ?COMP POSTPONE AGAIN POSTPONE THEN ; IMMEDIATE
: DO  ?COMP ['] (DO) COMPILE, HERE 0 , HERE ; IMMEDIATE
: ?DO  ?COMP ['] (?DO) COMPILE, HERE 0 , HERE ; IMMEDIATE
: LOOP  ?COMP ['] (LOOP) COMPILE, , ?ORIG HERE SWAP ! ; IMMEDIATE
: +LOOP  ?COMP ['] (+LOOP) COMPILE, , ?ORIG HERE SWAP ! ; IMMEDIATE
: CASE  ?COMP 0 ; IMMEDIATE
: OF  ?COMP 1+ >R POSTPONE OVER POSTPONE = POSTPONE IF POSTPONE DROP R> ; IMMEDIATE
: ENDOF  ?COMP >R POSTPONE ELSE R> ; IMMEDIATE
: ENDCASE  ?COMP POSTPONE DROP 0 ?DO POSTPONE THEN LOOP ; IMMEDIATE

\ ---------------------------------------------------------------- strings --
H: ,STRING ( c-addr u -- )  DUP C, HERE OVER ALLOT SWAP CMOVE ;
: SLITERAL ( c-addr u -- )  ?COMP ['] (S") COMPILE, ,STRING ; IMMEDIATE
H: (SBUF) ( -- addr )  SBSEL @ 0= DUP SBSEL ! IF SBUF ELSE SBUF 82 + THEN ;
H: (>SBUF) ( c-addr u -- c-addr' u )  80 MIN (SBUF) SWAP 2DUP 2>R CMOVE 2R> ;
: S"  [CHAR] " PARSE STATE @ IF POSTPONE SLITERAL ELSE (>SBUF) THEN ; IMMEDIATE
: C"  ?COMP [CHAR] " PARSE ['] (C") COMPILE, ,STRING ; IMMEDIATE
: ."  ?COMP [CHAR] " PARSE ['] (.") COMPILE, ,STRING ; IMMEDIATE
: ABORT"  ?COMP [CHAR] " PARSE ['] (ABORT") COMPILE, ,STRING ; IMMEDIATE
: .(  [CHAR] ) PARSE TYPE ; IMMEDIATE
\ ( continues on the next lines of a file until the closing parenthesis
: (  BEGIN [CHAR] ) PARSE + SOURCE + < IF EXIT THEN
        SOURCE-ID 1 = 0= IF EXIT THEN  REFILL 0= UNTIL ; IMMEDIATE
: \  SOURCE NIP >IN ! ; IMMEDIATE
: WORD ( char "<chars>ccc<char>" -- c-addr )
   DUP (SKIP) PARSE 80 MIN DUP WBUF C! WBUF 1+ SWAP CMOVE WBUF ;

\ ------------------------------------------------------------ interpreter --
: SOURCE-ID ( -- n )  SRCID @ ;
\ A float literal (1E0 1.5E3 -2E-5) needs the E and a decimal BASE.
H: (FLOAT?) ( c-addr u -- flag ) ( F: -- r | )
   BASE @ 10 = IF 1 (>FLOAT) ELSE 2DROP FALSE THEN ;
: INTERPRET ( -- )
   BEGIN PARSE-NAME DUP WHILE
      (ERRW!) (LFIND) IF ['] (L@) COMPILE, C, ELSE
      SFIND ?DUP IF
         STATE @ IF 0< IF (COMPILE,) ELSE EXECUTE THEN ELSE DROP EXECUTE THEN
      ELSE
         2DUP (FLOAT?) IF
            2DROP STATE @ IF POSTPONE FLITERAL THEN
         ELSE
            NUMBER? ?DUP 0= -13 AND THROW
            STATE @ IF 1 = IF POSTPONE LITERAL ELSE POSTPONE 2LITERAL THEN ELSE DROP THEN
         THEN
      THEN THEN
      ?STACK
   REPEAT 2DROP ;
\ The OS lets one file be open at a time.  When a program being INCLUDEd
\ opens a file, the INCLUDE file is closed; the next REFILL opens it again
\ and skips the lines already read.
H: (INCSUSPEND) ( -- )
   INCOPEN @ IF (CLOSE) DROP 0 INCOPEN ! -1 INCSUSP ! THEN ;
H: (INCRESUME) ( -- )
   INCSUSP @ IF
      INCNAME COUNT 0 (OPEN) THROW
      0 INCSUSP ! -1 INCOPEN !
      LINENO @ 0 ?DO FLINE 130 1 READ-LINE (?IO) 0= -39 AND THROW DROP LOOP
   THEN ;
H: (FREFILL) ( -- flag )
   (INCRESUME) FLINE 130 1 READ-LINE (?IO)
   IF FLINE SWAP SRC! 0 >IN ! 1 LINENO +! TRUE ELSE DROP FALSE THEN ;
: REFILL ( -- flag )
   SOURCE-ID ?DUP IF 1 = IF (FREFILL) EXIT THEN FALSE EXIT THEN
   TIB 80 ACCEPT TIB SWAP SRC! 0 >IN ! TRUE ;
: EVALUATE ( i*x c-addr u -- j*x )
   SOURCE >R >R >IN @ >R SOURCE-ID >R
   -1 SRCID ! SRC! 0 >IN !
   ['] INTERPRET CATCH
   R> SRCID ! R> >IN ! R> R> SRC!
   THROW ;
\ A definition that failed gives its space back: a word : made is still
\ hidden, so it goes with its header; for :NONAME, compiling was still on
\ and CURXT is where its code starts, with no header made since.
H: (ERROR) ( n -- )
   >R (SPRESET) R>  FSTK-TOP FSP !  (LRESET)
   (CLOSE) DROP  0 SRCID !  0 INCOPEN !  0 INCSUSP !
   LATEST @ 2 + C@ $40 AND IF LATEST @ DUP @ LATEST ! DP ! THEN
   STATE @ IF
      CURXT @ DUP DP0 HERE WITHIN  LATEST @ 2 PICK HERE WITHIN 0= AND
      IF DP ! ELSE DROP THEN
   THEN  FALSE CURXT !  0 STATE !
   DUP -28 = IF PAGE THEN              \ BREAK: alone, not after what it cut short
   OLDING @ IF 0 OLDING ! INIT-SYS ." Dictionary reset " THEN
   ERRLINE @ ?DUP IF ." L" (.DEC) ." : " 0 ERRLINE ! THEN
   DUP -1 = IF DROP EXIT THEN
   DUP -2 = IF DROP ABORTQ @ COUNT TYPE EXIT THEN
   DUP -13 = IF DROP ERRW @ ERRW 2 + @ TYPE ."  ?" EXIT THEN
   (ERRMSG) IF TYPE EXIT THEN
   DUP -767 -511 WITHIN IF ." I/O error " -512 SWAP - (.DEC) EXIT THEN
   ." Error " DUP 0< IF [CHAR] - EMIT NEGATE THEN (.DEC) ;
: QUIT ( -- )
   R0 RP!  0 STATE !
   BEGIN
      0 SRCID !  SEAL
      REFILL DROP
      ['] INTERPRET CATCH ?DUP IF (ERROR) THEN
   AGAIN ;

\ ------------------------------------------------------------------ files --
: OPEN-FILE ( c-addr u fam -- fileid ior )  (INCSUSPEND) (OPEN) 1 SWAP ;
: CREATE-FILE ( c-addr u fam -- fileid ior )  DROP 1 OPEN-FILE ;
: CLOSE-FILE ( fileid -- ior )  DROP (CLOSE) ;
H: (INCLUDING) ( -- )  BEGIN REFILL WHILE INTERPRET REPEAT ;
: INCLUDED ( i*x c-addr u -- j*x )
   SOURCE-ID 1 = -21 AND THROW
   2DUP R/O OPEN-FILE IF -38 THROW THEN DROP
   2DUP (FMARK) LATEST @ >R 19 MIN DUP INCNAME C! INCNAME 1+ SWAP CMOVE
   SOURCE >R >R >IN @ >R SOURCE-ID >R LINENO @ >R
   1 SRCID ! 0 LINENO !  -1 INCOPEN !  0 INCSUSP !
   ['] (INCLUDING) CATCH
   DUP IF LINENO @ ERRLINE ! THEN
   INCOPEN @ IF (CLOSE) DROP THEN  0 INCOPEN !  0 INCSUSP !
   R> LINENO ! R> SRCID ! R> >IN ! R> R> SRC!
   R> OVER IF (UNMARK) ELSE DROP THEN   \ failed: REQUIRE may try it again
   THROW ;
: INCLUDE ( "name" -- )  PARSE-NAME INCLUDED ;

\ Dictionary images on a DockBus device: SAVE 100.NAME / OLD 100.NAME
\ Record 1: "F74" and seven 4-digit hex fields: ROM id, HERE, LATEST, BASE,
\ DWELL, PRECISION, checksum.  Then the dictionary from DP0 as 64 hex digits
\ a record.  The checksum covers the system block, so OLD must put back
\ every field of it before checking.
H: (+IMG) ( c-addr u -- )  >R IMGBUF ILEN @ + R@ CMOVE R> ILEN +! ;
H: (HEX,) ( u -- )  PAD ! PAD 2 IMGBUF ILEN @ + >HEX 4 ILEN +! ;
H: (WIMG) ( -- )  IMGBUF ILEN @ 1 WRITE-LINE (?IO) 0 ILEN ! ;
: SAVE ( "name" -- )
   PARSE-NAME W/O OPEN-FILE THROW DROP
   SEAL
   0 ILEN !  S" F74" (+IMG)
   ROMID (HEX,) HERE (HEX,) LATEST @ (HEX,) BASE @ (HEX,) DWELL @ (HEX,)
   (PREC) @ (HEX,) SYS-SUM @ (HEX,) (WIMG)
   HERE DP0 ?DO I HERE I - 32 MIN DUP 2* ILEN ! IMGBUF >HEX (WIMG) 32 +LOOP
   (CLOSE) (?IO) ;
H: (?IMG) ( flag -- )  IF -300 THROW THEN ;
H: (RIMG) ( -- u )  IMGBUF 70 1 READ-LINE (?IO) 0= -39 AND THROW ;
H: (HEX@) ( c-addr -- u )  2 PAD HEX> 0= (?IMG) PAD @ ;
\ A record of hex digits: an even number of them, at most 64.
H: (HEXLEN) ( u -- u/2 )  DUP 1 AND OVER 64 > OR (?IMG) 2/ ;
H: (OLDDATA) ( end -- )
   DP0 BEGIN 2DUP U> WHILE
      (RIMG) (HEXLEN) >R IMGBUF R@ 2 PICK HEX> 0= (?IMG) R> +
   REPEAT = 0= (?IMG) ;
: OLD ( "name" -- )
   PARSE-NAME R/O OPEN-FILE IF -38 THROW THEN DROP
   (RIMG) 31 <> (?IMG)
   IMGBUF 3 S" F74" COMPARE (?IMG)
   IMGBUF 3 + (HEX@) ROMID <> (?IMG)
   IMGBUF 27 + (HEX@) IMGBUF 23 + (HEX@) IMGBUF 19 + (HEX@) IMGBUF 15 + (HEX@)
   IMGBUF 11 + (HEX@) IMGBUF 7 + (HEX@)
   DUP DP0 DICT-TOP 1+ WITHIN 0= (?IMG)
   TRUE OLDING !
   DUP (OLDDATA)
   DP ! LATEST ! BASE ! DWELL ! (PREC) !
   SEAL SYS-SUM @ <> (?IMG)
   FALSE OLDING !  (CLOSE) (?IO) ;

\ BSAVE / BLOAD: any memory as hex text, 32 bytes (64 digits) a record, the
\ way SAVE writes the dictionary.  For machine code made on a computer, and
\ for keeping RAM or ROM in a file.
H: (32MIN) ( u -- u' )  DUP 32 U< IF EXIT THEN DROP 32 ;
: BSAVE ( addr u "name" -- )
   PARSE-NAME W/O OPEN-FILE THROW DROP
   BEGIN DUP WHILE
      2DUP (32MIN) DUP 2* ILEN ! IMGBUF >HEX (WIMG) DUP (32MIN) /STRING
   REPEAT 2DROP (CLOSE) (?IO) ;
: BLOAD ( addr "name" -- u )
   PARSE-NAME R/O OPEN-FILE IF -38 THROW THEN DROP
   0 BEGIN IMGBUF 70 1 READ-LINE (?IO) WHILE
      (HEXLEN) >R IMGBUF R@ 3 PICK 3 PICK + HEX> 0= (?IMG) R> +
   REPEAT DROP NIP (CLOSE) (?IO) ;

\ ----------------------------------------------------------------- system --
: P@ ( port -- byte )  256 + C@ ;
: P! ( byte port -- )  256 + C! ;
: WORDS ( -- )
   LATEST @ BEGIN ?DUP WHILE
      DUP 2 + C@ $60 AND 0= IF
         DUP 2 + COUNT $1F AND DUP 1+ ?FIT TYPE SPACE
      THEN @
   REPEAT ;
H: BOOT ( -- )
   VALID? IF ." Forth74 2.3.0 warm " ELSE INIT-SYS ." Forth74 2.3.0 cold " THEN
   UNUSED U. ." free" QUIT ;
