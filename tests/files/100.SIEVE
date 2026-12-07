\ SIEVE - the BYTE magazine prime sieve (smaller array: 4096 flags).
4096 CONSTANT SIZE
CREATE FLAGS SIZE ALLOT
: PRIMES ( -- n )
   FLAGS SIZE 1 FILL  0
   SIZE 0 DO
      FLAGS I + C@ IF
         I 2* 3 +  DUP I +  BEGIN DUP SIZE < WHILE
            0 OVER FLAGS + C!  OVER +  REPEAT 2DROP  1+
      THEN
   LOOP ;
PRIMES . .( primes)
