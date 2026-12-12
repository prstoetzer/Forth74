# Loops

## Counted loops

`DO ... LOOP` repeats the words between them. `DO` takes two numbers: the
*limit* and the *start*. Inside the loop, `I` gives the loop counter,
which runs from the start up to, but not including, the limit.

```session fresh
: COUNT10  10 0 DO I . LOOP ;
COUNT10                  → 0 1 2 3 4 5 6 7 8 9
: SQUARES  6 1 DO I DUP * . LOOP ;
SQUARES                  → 1 4 9 16 25
```

A loop that adds things up keeps its total on the stack:

```session
: SUM ( n -- 1+2+...+n )  0 SWAP 1+ 1 DO I + LOOP ;
100 SUM .                → 5050
```

`0 SWAP` puts a total of 0 under n; `1+ 1 DO` loops from 1 to n; and each
time round, `I +` adds the counter to the total.

## Other steps

`+LOOP` takes the step from the stack, so the counter can go up in fives,
or down:

```session
: BY5  50 0 DO I . 5 +LOOP ;
BY5                      → 0 5 10 15 20 25 30 35 40 45
: COUNTDOWN  0 10 DO I . -1 +LOOP ;
COUNTDOWN                → 10 9 8 7 6 5 4 3 2 1 0
```

## Loops inside loops

Loops can be nested. `I` is the counter of the inner loop, and `J` the
counter of the loop around it. `CR` ends the display line, holding it for
a moment before the next one starts. `.R` shows a number in a field of a
given width, which keeps columns straight.

```session
: TABLE  4 1 DO  4 1 DO I J * 3 .R LOOP CR  LOOP ;
TABLE                    →   1  2  3
                         →   2  4  6
                         →   3  6  9
```

## Loops that run until something happens

`BEGIN ... UNTIL` repeats until the flag before `UNTIL` is true:

```session
: DOUBLING  1 BEGIN DUP . 2* DUP 1000 > UNTIL DROP ;
DOUBLING                 → 1 2 4 8 16 32 64 128 256 512
```

`2*` doubles a number. `BEGIN ... WHILE ... REPEAT` tests in the middle,
and goes round while the flag before `WHILE` is true. This adds up the
digits of a number:

```session
: DIGITS ( n -- sum )  0 SWAP BEGIN DUP WHILE 10 /MOD -ROT + SWAP REPEAT DROP ;
1234 DIGITS .            → 10
```

`10 /MOD` divides by 10, leaving the remainder (the last digit) and the
quotient (the rest of the number).

## Stopping a loop

`LEAVE` ends a `DO` loop at once. Any loop, even one that never ends, can be
stopped with the BREAK key:

```session
: FOREVER  BEGIN AGAIN ;
FOREVER  «{BREAK}»       → BREAK
```

`BEGIN ... AGAIN` loops for ever. Forth checks for BREAK every 256 times a
loop goes round, and stops the program with the message `BREAK`.

```{=latex}
\begin{tipbox}
```
1. Add up the odd numbers from 1 to 99.
2. Show the powers of 2 from 1 to 16384.
3. Define `FACTORIAL ( n -- n! )` with a `DO` loop. Try 7.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `DO LOOP +LOOP I J LEAVE` | counted loops |
| `BEGIN UNTIL` | loop until a flag is true |
| `BEGIN WHILE REPEAT` | loop while a flag is true |
| `BEGIN AGAIN` | loop for ever |
| `CR .R` | end a display line, show a number in a field |
| `2* /MOD` | double, divide with remainder |
