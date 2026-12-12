\ NIM - three heaps of 3, 4 and 5 stones.  Take any number from one heap;
\ whoever takes the last stone wins.  The machine plays by the nim-sum
\ (the heaps XORed together), so you must not slip.
\   NIM
CREATE HEAPS 3 CELLS ALLOT
: H@ ( i -- n )  CELLS HEAPS + @ ;
: H! ( n i -- )  CELLS HEAPS + ! ;
: .HEAPS ( -- )  3 0 DO I H@ . LOOP ;
: TOTAL ( -- n )  0 3 0 DO I H@ + LOOP ;
: NIMSUM ( -- x )  0 3 0 DO I H@ XOR LOOP ;
: TAKE ( i n -- )  OVER H@ SWAP - SWAP H! ;
: BEST ( -- i n )   \ make the nim-sum 0 if possible, else take 1
   NIMSUM ?DUP IF
      3 0 DO DUP I H@ XOR I H@ < IF
         I H@ OVER I H@ XOR -  I SWAP ROT DROP UNLOOP EXIT THEN LOOP
      DROP THEN
   0 3 0 DO I H@ OVER H@ > IF DROP I THEN LOOP 1 ;
CREATE INBUF 8 ALLOT
: ASK ( -- n )  INBUF 8 ACCEPT >R 0 0 INBUF R> >NUMBER 2DROP D>S ;
: VALID? ( i n -- flag )
   OVER 0 3 WITHIN IF SWAP H@ 1+ 1 SWAP WITHIN ELSE 2DROP FALSE THEN ;
: YOURS ( -- )
   BEGIN .HEAPS ." Heap? " ASK 1-  .HEAPS ." Take? " ASK
      2DUP VALID? 0= WHILE 2DROP ." No" CR REPEAT  TAKE ;
: NIM ( -- )
   3 0 H!  4 1 H!  5 2 H!
   BEGIN
      YOURS  TOTAL 0= IF ." You win!" CR EXIT THEN
      BEST 2DUP ." I take " . ." from " 1+ . CR TAKE
      TOTAL 0= IF ." I win!" CR EXIT THEN
   AGAIN ;
