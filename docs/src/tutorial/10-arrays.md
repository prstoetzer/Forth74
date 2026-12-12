# Arrays and tables

## Reserving memory

`CREATE name` makes a word that leaves the address of the memory just
after it in the dictionary, and `ALLOT` reserves bytes there. A cell, the
size of one number, is 2 bytes, and `CELLS` works out the size of a number
of cells. So an array of five numbers is:

```session fresh
CREATE DATA 5 CELLS ALLOT
```

`DATA` is the address of the first number, `DATA 1 CELLS +` the second,
and so on. A word that does the arithmetic makes it easier:

```session
: DATA[] ( i -- addr )  CELLS DATA + ;
42 3 DATA[] !
3 DATA[] ?               → 42
: FILL-DATA  5 0 DO I I * I DATA[] ! LOOP ;
: SHOW-DATA  5 0 DO I DATA[] ? LOOP ;
FILL-DATA SHOW-DATA      → 0 1 4 9 16
```

## Tables of numbers

`,` (comma) puts a number into the dictionary, so a `CREATE` followed by
commas makes a table of fixed values. `C,` does the same with a byte, for
small numbers.

```session
CREATE PRIMES  2 , 3 , 5 , 7 , 11 , 13 ,
: PRIME ( i -- p )  CELLS PRIMES + @ ;
0 PRIME .  4 PRIME .     → 2 11
CREATE DAYS  31 C, 28 C, 31 C, 30 C, 31 C, 30 C,
  31 C, 31 C, 30 C, 31 C, 30 C, 31 C,
: DAYS-IN ( month -- n )  1- DAYS + C@ ;
2 DAYS-IN .  9 DAYS-IN . → 28 30
```

`C@` and `C!` fetch and store single bytes, as `@` and `!` do cells.

## Making new kinds of words

The array above needed two words, `DATA` and `DATA[]`. Forth can do better:
a *defining word* makes new words that each know what to do. `CREATE`
inside a definition makes the new word, and `DOES>` says what the new word
does when it is used, starting with its own address on the stack.

```session
: ARRAY ( n "name" -- )  CREATE CELLS ALLOT
  DOES> ( i -- addr )  SWAP CELLS + ;
10 ARRAY TEMPS
21 0 TEMPS !  23 1 TEMPS !
0 TEMPS ?  1 TEMPS ?     → 21 23
```

`10 ARRAY TEMPS` runs `ARRAY`, which reads the name `TEMPS` and reserves
ten cells for it. Later, `1 TEMPS` runs the part after `DOES>`, which turns
the index 1 into the address of the second cell. Defining words are one of
Forth's most powerful ideas: here is one that makes units of measure.

```session
: UNIT ( n "name" -- )  CREATE ,  DOES> ( x -- x*n )  @ * ;
12 UNIT FEET  36 UNIT YARDS
2 YARDS 3 FEET + .       → 108
```

```{=latex}
\begin{tipbox}
```
1. Define `DATA-SUM ( -- n )` to add up the five numbers in `DATA`.
2. Make a table `SQUARES` of the squares of 0 to 9 with `,`, and a word
   `SQ ( n -- n*n )` that looks them up.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `CREATE ALLOT CELLS` | reserve memory |
| `, C,` | put numbers into the dictionary |
| `C@ C!` | fetch and store bytes |
| `DOES>` | make defining words |
