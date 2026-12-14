\ =============================================================================
\ Forth74: programming tools, locals, structures, strings, and the other
\ smaller word sets (Forth-2012 Tools, Locals, Facility, String, Double,
\ File extensions).
\ =============================================================================

\ ---------------------------------------------------- conditional compiling --
: [DEFINED] ( "name" -- flag )  PARSE-NAME SFIND IF DROP TRUE ELSE 2DROP FALSE THEN ; IMMEDIATE
: [UNDEFINED] ( "name" -- flag )  POSTPONE [DEFINED] 0= ; IMMEDIATE
: [ELSE] ( -- )
   1 BEGIN
      BEGIN PARSE-NAME DUP WHILE
         2DUP S" [IF]" (CI=) IF 2DROP 1+ ELSE
         2DUP S" [ELSE]" (CI=) IF 2DROP 1- DUP IF 1+ THEN ELSE
         S" [THEN]" (CI=) IF 1- THEN THEN THEN
         ?DUP 0= IF EXIT THEN
      REPEAT 2DROP
   REFILL 0= UNTIL DROP ; IMMEDIATE
: [IF] ( flag -- )  0= IF POSTPONE [ELSE] THEN ; IMMEDIATE
: [THEN] ; IMMEDIATE

\ ------------------------------------------------------------------ locals --
\ The names of the locals of the definition being compiled are kept in
\ IMGBUF as [cell number][length][name] each, LOCE the end, LOCT the count.
H: (LRESET) ( -- )  IMGBUF LOCE ! 0 LOCT ! ;
H: (LADD) ( c-addr u n -- )
   OVER 3 + LOCE @ + IMGBUF 72 + U> IF -21 THROW THEN
   LOCE @ TUCK C! 1+ 2DUP C! 1+ SWAP 2DUP + >R CMOVE R> LOCE ! ;
\ ( c-addr u -- c-addr u 0 | offset -1 )  a local of the definition?
H: (LFIND)
   STATE @ 0= IF 0 EXIT THEN
   IMGBUF BEGIN DUP LOCE @ U< WHILE
      >R 2DUP R@ 1+ COUNT (CI=) IF 2DROP R> C@ 2* TRUE EXIT THEN
      R> 1+ COUNT +
   REPEAT DROP 0 ;
H: (LDROP,) ( -- )  LOCT @ ?DUP IF ['] (LDROP) COMPILE, 2* C, THEN ;
H: (COMPILE,) ( xt -- )  DUP ['] EXIT = IF (LDROP,) THEN COMPILE, ;
H: (LCOMP) ( n-init n-total -- )  DUP IF ['] (LOCALS) COMPILE, SWAP C, C, ELSE 2DROP THEN ;
\ (LOCAL): the first local named takes the top of the stack
: (LOCAL) ( c-addr u -- )
   ?COMP DUP IF LOCT @ (LADD) 1 LOCT +! ELSE 2DROP LOCT @ DUP (LCOMP) THEN ;
H: (LNAME) ( -- c-addr u )
   BEGIN PARSE-NAME DUP 0= WHILE 2DROP REFILL 0= IF -16 THROW THEN REPEAT ;
H: (LEND?) ( c-addr u -- c-addr u flag )
   2DUP S" |" (CI=) >R 2DUP S" --" (CI=) R> OR >R 2DUP S" :}" (CI=) R> OR ;
H: (LADDS) ( -- c-addr u )  \ names up to | -- or :}
   BEGIN (LNAME) (LEND?) 0= WHILE LOCT @ (LADD) 1 LOCT +! REPEAT ;
\ {: a b | c -- d :}  a and b from the stack (b the top), c uninitialized
: {: ( -- )
   ?COMP LOCE @ (LADDS) ROT
   LOCT @ SWAP BEGIN DUP LOCE @ U< WHILE      \ arguments: first named deepest
      2DUP C@ - 1- OVER C! 1+ COUNT +
   REPEAT DROP >R
   2DUP S" |" (CI=) IF 2DROP (LADDS) THEN
   S" --" (CI=) IF BEGIN (LNAME) S" :}" (CI=) UNTIL THEN
   R> LOCT @ (LCOMP) ; IMMEDIATE

\ ------------------------------------------------------------------- tools --
H: (SEE.) ( c-addr u -- )  DUP 1+ ?FIT TYPE SPACE ;
\ two pieces kept together on one line: ['] name, BRANCH $hhhh
H: (2SEE.) ( c-addr1 u1 c-addr2 u2 -- )  2OVER NIP OVER + 2 + ?FIT 2SWAP TYPE SPACE TYPE SPACE ;
H: (HEX4) ( u -- c-addr u )  BASE @ >R HEX 0 <# # # # # [CHAR] $ HOLD #> R> BASE ! ;
H: (.CELL) ( n -- )  S>D (D.) (SEE.) ;
H: (NM) ( nt -- c-addr u )  2 + COUNT $1F AND ;
H: (.NAME) ( xt -- )  DUP >LINK ?DUP IF NIP (NM) ELSE (HEX4) THEN (SEE.) ;
\ Handlers of the internal words a definition can hold (seetab), each
\ ( max ip c-addr u -- max ip' ): max is the furthest branch target yet,
\ ip the address after the word, c-addr u the name it shows.
\ LITERAL: the number, or ['] name if it is the xt of a word
H: (SLIT)  2DROP DUP @ DUP >LINK ?DUP
   IF NIP S" [']" ROT (NM) (2SEE.) ELSE (.CELL) THEN 2 + ;
H: (SFLIT)  2DROP DUP F@ PRECISION 16 SET-PRECISION FS. SET-PRECISION 10 + ;
H: (SBR)  ROT DUP @ >R 2 + -ROT R@ (HEX4) (2SEE.) SWAP R> MAX SWAP ;
H: (SLOOP)  (SEE.) SWAP OVER @ MAX SWAP 2 + ;
\ a string, S" ." C" or ABORT": on a line with its name if they fit,
\ else from the start of a line
H: (SSTR)  ROT COUNT 2DUP + >R  2OVER NIP OVER + 3 + 31 MIN ?FIT
   2SWAP TYPE SPACE TYPE [CHAR] " EMIT SPACE R> ;
H: (SLB)  (SEE.) COUNT 2/ (.CELL) ;       \ a local: its cell in the frame
H: (SLOC)  (SEE.) COUNT (.CELL) COUNT (.CELL) ;
H: (SDOES)  (SEE.) 3 + ;
\ ( ip -- )  threaded code from ip to the EXIT that ends it, shown as ;
\ (that is, the first EXIT past every forward branch)
H: (LIST)
   DUP BEGIN                                ( max ip )
      DUP @ SWAP 2 + SWAP                   ( max ip' xt )
      DUP ['] EXIT = IF >R 2DUP U< R> SWAP IF DROP 2DROP S" ;" (SEE.) EXIT THEN THEN
      &seetab BEGIN DUP @ WHILE             \ an internal word, with a handler?
         2DUP @ = IF NIP 2 + DUP @ >R 2 + COUNT R> EXECUTE 0 THEN
         ?DUP WHILE 4 + COUNT +
      REPEAT ELSE DROP (.NAME) THEN
   AGAIN ;
\ SEE decompiles a colon definition; other words show as code.  Branches
\ show their target address, locals their cell number in the frame,
\ floats all their digits.
: SEE ( "name" -- )
   ' DUP 1+ @ &docol <> IF S" code" (SEE.) (.NAME) EXIT THEN
   S" :" (SEE.) DUP (.NAME) 3 + (LIST) ;
: SYNONYM ( "newname" "oldname" -- )
   PARSE-NAME PARSE-NAME (ERRW!) SFIND ?DUP 0= IF -13 THROW THEN
   >R >R (HEADER) $88 C, R@ , 7 C, $8C C, R> , R> 0> IF IMMEDIATE THEN ;
: NAME>STRING ( nt -- c-addr u )  2 + COUNT $1F AND ;
: NAME>INTERPRET ( nt -- xt )  L>XT ;
: NAME>COMPILE ( nt -- x xt )
   DUP L>XT SWAP 2 + C@ $80 AND IF ['] EXECUTE ELSE ['] COMPILE, THEN ;
: FORTH-WORDLIST ( -- wid )  LATEST ;
: TRAVERSE-WORDLIST ( i*x xt wid -- j*x )
   @ BEGIN DUP WHILE
      DUP 2 + C@ $60 AND 0= IF
         2DUP 2>R SWAP EXECUTE 0= IF 2R> 2DROP EXIT THEN 2R>
      THEN @
   REPEAT 2DROP ;
: N>R ( i*x n -- ) ( R: -- i*x n )
   DUP BEGIN ?DUP WHILE ROT R> SWAP >R >R 1- REPEAT R> SWAP >R >R ;
: NR> ( -- i*x n ) ( R: i*x n -- )
   R> R> SWAP >R DUP BEGIN ?DUP WHILE R> R> SWAP >R -ROT 1- REPEAT ;
: CS-PICK ( i*x u -- i*x x )  PICK ;
: CS-ROLL ( i*x u -- j*x )  ROLL ;
: [COMPILE] ( "name" -- )  ?COMP ' COMPILE, ; IMMEDIATE
\ CODE name ... END-CODE: machine code laid down with C, and , ; end it
\ with NEXT, (or a jump of your own)
: CODE ( "name" -- )  PARSE-NAME (HEADER) ;
: END-CODE ( -- ) ;
: NEXT, ( -- )  $8C C, &dnext , ;

\ -------------------------------------------------------------- structures --
: BEGIN-STRUCTURE ( "name" -- addr 0 )  CREATE HERE 0 0 , DOES> @ ;
: END-STRUCTURE ( addr n -- )  SWAP ! ;
: +FIELD ( n1 n2 "name" -- n3 )  CREATE OVER , + DOES> @ + ;
: FIELD: ( n1 "name" -- n2 )  2 +FIELD ;
: CFIELD: ( n1 "name" -- n2 )  1 +FIELD ;
: FFIELD: ( n1 "name" -- n2 )  10 +FIELD ;

\ ----------------------------------------------------------- keyboard ext --
: EKEY ( -- x )  KEY ;
: EKEY? ( -- flag )  KEY? ;
: EKEY>CHAR ( x -- char true | x false )  DUP 128 < ;
: EKEY>FKEY ( x -- x flag )  DUP 127 > ;
: EMIT? ( -- flag )  TRUE ;

\ ------------------------------------------------------------- S\" strings --
H: (GETC) ( -- c )  SOURCE >IN @ /STRING IF C@ 1 >IN +! ELSE DROP 0 THEN ;
H: (SADD) ( a n c -- a n' )  OVER 80 < IF >R 2DUP + R> SWAP C! 1+ ELSE DROP THEN ;
H: (HEXD) ( c -- n )  [CHAR] 0 - DUP 9 > IF 7 - THEN DUP 15 > IF 32 - THEN ;
H: (ESC) ( c -- c' )  \ \a \b \e \f \l \n \q \r \t \v \z; others stand for themselves
   S" abeflnqrtvz" 0 DO 2DUP I + C@ = IF 2DROP S" '(;,**B-)+ " DROP I + C@ 32 - UNLOOP EXIT THEN
   LOOP DROP ;
: S\" ( "ccc<quote>" -- c-addr u )
   (SBUF) 0
   BEGIN (GETC) DUP [CHAR] " <> OVER AND WHILE
      DUP [CHAR] \ = IF DROP (GETC)
         DUP [CHAR] m = IF DROP 13 (SADD) 10 ELSE
         DUP [CHAR] x = IF DROP (GETC) (HEXD) 16 * (GETC) (HEXD) + ELSE
         (ESC) THEN THEN
      THEN (SADD)
   REPEAT DROP
   STATE @ IF POSTPONE SLITERAL THEN ; IMMEDIATE

\ ------------------------------------------------------------ input source --
: SAVE-INPUT ( -- x1 x2 x3 x4 4 )  SOURCE-ID LINENO @ SOURCE DROP >IN @ 4 ;
: RESTORE-INPUT ( x1 x2 x3 x4 4 -- flag )
   4 <> IF TRUE EXIT THEN
   >R SOURCE DROP = SWAP LINENO @ = AND SWAP SOURCE-ID = AND
   IF R> >IN ! FALSE ELSE R> DROP TRUE THEN ;

\ ------------------------------------------------------------------ double --
: 2ROT ( d1 d2 d3 -- d2 d3 d1 )  5 ROLL 5 ROLL ;
H: (UT*) ( ud u -- ut )  DUP ROT UM* 2>R UM* 0 2R> D+ ;
H: (UT/) ( ut u -- ud )  DUP >R UM/MOD -ROT R> UM/MOD NIP SWAP ;
: M*/ ( d1 n1 +n2 -- d2 )
   >R OVER OVER XOR >R ABS >R DABS R> (UT*) R> R> SWAP >R (UT/) R> 0< IF DNEGATE THEN ;

\ ------------------------------------------------------------------- files --
: BIN ( fam -- fam ) ;
: FLUSH-FILE ( fileid -- ior )  DROP 0 ;
: FILE-STATUS ( c-addr u -- x ior )  R/O OPEN-FILE ?DUP IF EXIT THEN CLOSE-FILE 0 SWAP ;
\ INCLUDED leaves a hidden marker header (flag 20h) with the file's name;
\ FORGET and MARKER take it away with the rest.
H: (FMARK) ( c-addr u -- )  (HEADER) LATEST @ 2 + DUP C@ $20 OR SWAP C! ;
\ After a failed INCLUDE its marker gets the hidden flag too ($60), if it is
\ still in the dictionary, so REQUIRE no longer counts the file as included.
H: (UNMARK) ( nt -- )
   LATEST @ BEGIN DUP WHILE
      2DUP = IF DROP 2 + DUP C@ $40 OR SWAP C! EXIT THEN @
   REPEAT 2DROP ;
H: (INCLUDED?) ( c-addr u -- flag )
   LATEST @ BEGIN DUP WHILE
      DUP 2 + C@ $60 AND $20 = IF >R 2DUP R@ NAME>STRING (CI=) IF R> DROP 2DROP TRUE EXIT THEN R> THEN @
   REPEAT NIP NIP ;
: REQUIRED ( i*x c-addr u -- j*x )  2DUP (INCLUDED?) IF 2DROP ELSE INCLUDED THEN ;
: REQUIRE ( i*x "name" -- j*x )  PARSE-NAME REQUIRED ;
