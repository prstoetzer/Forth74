# Keys and a game

## Reading keys

`KEY` waits for a key to be pressed and gives its code, without showing
it. Letters and digits give their ASCII codes, and ENTER gives 13.

```session fresh
KEY .  «A»               → 65
: SURE? ( -- flag )  ." Sure (Y/N)? " KEY DUP EMIT SPACE 32 OR [CHAR] y = ;
SURE? .  «Y»             → Sure (Y/N)? Y -1
```

`KEY?` tells whether a key is waiting, without waiting itself, so a
program can keep busy until a key is pressed:

```forth
: WAIT-FOR-KEY  BEGIN KEY? UNTIL KEY DROP ;
```

## Random numbers

Games need random numbers. A common way to make them is to keep a *seed*
and change it with a little arithmetic each time a number is wanted. This
generator gives a number from 0 to n−1:

```session
VARIABLE SEED  1234 SEED !
: RANDOM ( n -- 0..n-1 )  SEED @ 31421 * 6927 + DUP SEED !  UM* NIP ;
: DICE ( -- n )  6 RANDOM 1+ ;
DICE . DICE . DICE .     → 5 3 1
```

`UM*` multiplies the seed by n as unsigned numbers, giving a double, and
`NIP` keeps its high cell, which is a number from 0 to n−1.

The same seed always gives the same numbers, which is handy while testing a
game. To make a game different each time, count while waiting for the
player to press a key:

```forth
: RANDOMIZE  ." Press a key" BEGIN 1 SEED +! KEY? UNTIL KEY DROP ;
```

## Higher or lower

Here is a whole game. The machine thinks of a number from 1 to 100; you
guess it with `GUESS`, and it says whether to go higher or lower.

```session
VARIABLE TARGET  VARIABLE TRIES
: NEW-GAME  100 RANDOM 1+ TARGET !  0 TRIES ! ;
: GUESS ( n -- )  1 TRIES +!  TARGET @
  2DUP = IF 2DROP ." Right, in " TRIES ? ." tries" EXIT THEN
  < IF ." Higher" ELSE ." Lower" THEN ;
NEW-GAME
50 GUESS                 → Higher
75 GUESS                 → Lower
62 GUESS                 → Lower
56 GUESS                 → Lower
53 GUESS                 → Lower
51 GUESS                 → Higher
52 GUESS                 → Right, in 7 tries
```

`EXIT` leaves the word at once, so the rest of `GUESS` does not run after
a correct guess.

```{=latex}
\begin{tipbox}
```
1. Define `ROLL2 ( -- )` to roll two dice and show both and their total.
2. Change `GUESS` so that after seven wrong guesses it says
   `You lose` and shows the number.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `KEY KEY?` | read the keyboard |
| `UM* NIP` | unsigned multiply; drop the second item |
| `EXIT` | leave a word at once |
