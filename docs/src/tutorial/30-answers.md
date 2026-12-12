```{=latex}
\appendix
```

# Answers to the exercises {#answers}

There is usually more than one good answer; these are some.

## Lesson 1

```session fresh
12 7 3 - * .             → 48
1 2 3 4 + * - .          → -13
10 20 + 4 1 - / .        → 10
```

In the second, `4 +` makes 7, `*` makes 2 × 7 = 14, and `-` makes 1 − 14.

## Lesson 2

```session
1 2 OVER OVER .S         → <4> 1 2 1 2
2DROP 2DROP
1 2 3 SWAP ROT .S        → <3> 3 2 1
2DROP DROP
3 4 DUP * SWAP DUP * + . → 25
```

## Lesson 3

```session
: TRIPLE ( n -- 3n )  3 * ;
5 TRIPLE .               → 15
: AVERAGE ( a b -- avg )  + 2 / ;
10 20 AVERAGE .          → 15
: C>F ( celsius -- fahrenheit )  9 * 5 / 32 + ;
100 C>F .  -40 C>F .     → 212 -40
```

## Lesson 4

```session
: MAX3 ( a b c -- largest )  MAX MAX ;
3 9 5 MAX3 .             → 9
: .SIGN ( n -- )  DUP 0< IF DROP ." -" ELSE 0= IF ." 0" ELSE ." +" THEN THEN ;
-3 .SIGN  0 .SIGN  7 .SIGN   → -0+
: LEAP? ( year -- flag )
  DUP 4 MOD 0=  OVER 100 MOD 0<> AND  SWAP 400 MOD 0= OR ;
2024 LEAP? . 1900 LEAP? . 2000 LEAP? .   → -1 0 -1
```

## Lesson 5

```session
: ODDS ( -- sum )  0 100 1 DO I + 2 +LOOP ;
ODDS .                   → 2500
: POWERS  15 0 DO 1 I LSHIFT . LOOP ;
POWERS                   → 1 2 4 8 16 32 64 128 256 512
                         → 1024 2048 4096 8192 16384
: FACTORIAL ( n -- n! )  1 SWAP 1+ 1 ?DO I * LOOP ;
7 FACTORIAL .            → 5040
```

`1 I LSHIFT` shifts a 1 left by `I` bits. A `BEGIN ... UNTIL` loop that
doubles a number until it passes 16384 never ends: doubling 16384 gives
32768, which wraps round to -32768, and that is not more than 16384.

## Lesson 6

```session
VARIABLE TOTAL
: ADD ( n -- )  TOTAL +! ;
5 ADD 7 ADD TOTAL ?      → 12
0 VALUE BIGGEST
: NOTE ( n -- )  DUP BIGGEST > IF TO BIGGEST ELSE DROP THEN ;
5 NOTE 9 NOTE 3 NOTE BIGGEST .   → 9
```

## Lesson 7

```session
: BOX ( n -- )  [CHAR] [ EMIT 0 ?DO [CHAR] # EMIT LOOP [CHAR] ] EMIT ;
4 BOX                    → [####]
: :## ( ud -- ud' )  # 6 BASE ! # DECIMAL [CHAR] : HOLD ;
: .HMS ( seconds -- )  0 <# :## :## #S #> TYPE ;
3725 .HMS                → 1:02:05
```

`:##` adds two digits and a colon, taking the first digit in base 10 and
the second in base 6, so that it counts sixty to the minute.

## Lesson 8

```session
: MI>KM ( miles -- km )  3218 1000 */ 1+ 2/ ;
26 MI>KM .  1 MI>KM .    → 42 2
986 320 - 5 9 */ .       → 370
```

`MI>KM` works out twice the answer, adds 1 and halves it, which rounds to
the nearest kilometre. The second line gives 37.0 °C, in tenths.

## Lesson 9

```session
3E0 FDUP FDUP F* F* PI F* 4E0 F* 3E0 F/ F.   → 113.0973355
1.05E0 10E0 F** 1000E0 F* F.                → 1628.894627
: HYPOT ( F: a b -- c )  FDUP F* FSWAP FDUP F* F+ FSQRT ;
3E0 4E0 HYPOT F.         → 5.
```

## Lesson 10

```session
CREATE DATA 5 CELLS ALLOT
: DATA[] ( i -- addr )  CELLS DATA + ;
: FILL-DATA  5 0 DO I I * I DATA[] ! LOOP ;
: DATA-SUM ( -- n )  0 5 0 DO I DATA[] @ + LOOP ;
FILL-DATA DATA-SUM .     → 30
CREATE SQUARES  0 , 1 , 4 , 9 , 16 , 25 , 36 , 49 , 64 , 81 ,
: SQ ( n -- n*n )  CELLS SQUARES + @ ;
7 SQ .                   → 49
```

## Lesson 11

```session
: REVERSE ( c-addr u -- )  BEGIN DUP WHILE 1- 2DUP + C@ EMIT REPEAT 2DROP ;
S" Forth" REVERSE        → htroF
: COUNT-CHAR ( c-addr u char -- n )  0 2SWAP OVER + SWAP
  ?DO OVER I C@ = IF 1+ THEN LOOP NIP ;
S" Mississippi" CHAR s COUNT-CHAR .   → 4
```

## Lesson 12

```session
VARIABLE SEED  1234 SEED !
: RANDOM ( n -- 0..n-1 )  SEED @ 31421 * 6927 + DUP SEED !  UM* NIP ;
: DICE ( -- n )  6 RANDOM 1+ ;
: ROLL2  DICE DUP . DICE DUP . + ." = " . ;
ROLL2                    → 5 3 = 8
```

For the second, `GUESS` needs one more test before it says higher or
lower:

```forth
: GUESS ( n -- )  1 TRIES +!  TARGET @
   2DUP = IF 2DROP ." Right, in " TRIES ? ." tries" EXIT THEN
   TRIES @ 7 = IF ." You lose: it was " . DROP EXIT THEN
   < IF ." Higher" ELSE ." Lower" THEN ;
```

## Lesson 13

```session
: VOLUME {: l w h -- v :}  l w * h * ;
2 3 4 VOLUME .           → 24
: CLAMP {: n lo hi -- n' :}  n lo MAX hi MIN ;
15 0 10 CLAMP .  -5 0 10 CLAMP .  5 0 10 CLAMP .   → 10 0 5
```

## Lesson 14

1. It shows its result with `.` instead of leaving it on the stack, so a
   word that uses `DOUBLE` finds nothing there. Leave out the `.`.
2. `CATCH` leaves 0 or the error number, and `?DUP IF` acts only on an
   error:

```session
: TRY ( xt -- )  CATCH ?DUP IF ." Error " . ELSE ." OK" THEN ;
: OOPS  1 0 / ;
' NOOP TRY               → OK
' OOPS TRY               → Error -10
```

-10 is the number of `Divide by zero` (the reference manual lists them
all).

## Lesson 15

1. Add this line to the file, before the `.(` line:

```forth
: IN>CM ( inches -- cm )  508 100 */ 1+ 2/ ;
```

2. Nothing goes wrong: the lines at the top remove the first copy before
   the second is loaded. Without them, the dictionary would hold two copies
   of every word, and each loading would use up more of it.

## Lesson 16

Appending to a file needs the file to exist, so make it first with `W/O`:

```forth
: READINGS ( fam -- fileid )  S" 100.READINGS" ROT OPEN-FILE THROW ;
: NEW-LOG  W/O READINGS CLOSE-FILE THROW ;
: LOG ( n -- )  N>S  3 READINGS >R  R@ WRITE-LINE THROW  R> CLOSE-FILE THROW ;
: .LOG  R/O READINGS >R
   BEGIN LINE 80 R@ READ-LINE THROW WHILE LINE SWAP TYPE SPACE REPEAT
   DROP R> CLOSE-FILE THROW ;
```

For the average, count the records as they are read, in a variable or on
the stack, and divide the total by the count at the end.

## Lesson 17

```forth
: PRINT-SQUARES  S" 12" W/O OPEN-FILE THROW >R  11 1 DO
   I I * 0 <# #S BL HOLD BL HOLD 2DROP I 0 #S #> R@ WRITE-LINE THROW
   LOOP  R> CLOSE-FILE THROW ;
: SEND ( c-addr u -- )  S" 20.B=9600,D=8,P=N,S=1" R/W OPEN-FILE THROW >R
   R@ WRITE-LINE THROW  R> CLOSE-FILE THROW ;
```

## Lesson 18

1. Add a word, a line in the `CASE` of `MENU`, and `lOop` to the prompt:

```forth
: LOOP-ANT ( F: mhz -- )  WAVE 1.02E0 F* .M ;
   [CHAR] o OF ASK LOOP-ANT ENDOF
```

2. Keep the last frequency in an `FVALUE`, and when `ACCEPT` gives a
   length of 0, push it instead of calling `>FLOAT`.
