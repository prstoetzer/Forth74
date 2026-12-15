# Arrays and data {#arrays-and-data}

## ARRAYS: BASIC's DIM, and more {#lib-arrays}

`ARRAYS` makes arrays of up to eight dimensions, as BASIC's `DIM` makes
them, of cells, characters, floats, string variables, or records of any
size. The sizes of the dimensions come first, then how many dimensions
there are, then the name. The name then takes one subscript for each
dimension and leaves the address of the element, for `@` and `!`, `F@`
and `F!`, or `$@` and `$!`.

Subscripts start at 0, or at 1 for arrays made after `1 OPTION-BASE`, as
BASIC's `OPTION BASE 1`. While `CHECKING` is true, which it is to begin
with, a subscript out of range stops the program with `Bad subscript`;
`FALSE TO CHECKING` makes arrays made from then on faster, with no
check. The elements start at zero.

```session fresh
INCLUDE 100.ARRAYS
3 4 2 FARRAY M  2.5E0 1 2 M F!  1 2 M F@ F. → 2.5
1 OPTION-BASE  5 1 ARRAY V  7 5 V !  5 V @ . → 7
2 3 4 3 ARRAY C3  9 2 3 4 C3 !  2 3 4 C3 @ . → 9
6 V                      → Bad subscript
```

`3 4 2 FARRAY M` makes a float array of 3 by 4 elements, subscripts 0--2
and 0--3; `5 1 ARRAY V`, made after `1 OPTION-BASE`, has the subscripts
1--5, and so 6 is refused.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `ARRAY` | d1 .. dn n "name" -- | an array of cells |
| `CARRAY` | d1 .. dn n "name" -- | an array of characters (bytes) |
| `FARRAY` | d1 .. dn n "name" -- | an array of floats |
| `$ARRAY` | d1 .. dn n len "name" -- | an array of string variables of len characters, for `STRINGS` |
| `ARRAY-OF` | d1 .. dn n size "name" -- | an array of elements of size bytes, for records |
| *name* | i1 .. in -- addr | the element's address |
| `OPTION-BASE` | 0\|1 -- | where the subscripts of arrays made from now on start |
| `CHECKING` | -- flag | a `VALUE`: true to check subscripts |

An array with a dimension below 1, or with more than eight dimensions,
gives `Bad dimension`; one too big for the dictionary gives error -8.
A string array works with `STRINGS`: `12 1 20 $ARRAY NAMES$` makes twelve
names of up to 20 characters, and `S" Ada" 3 NAMES$ $!` stores one.

## SORT: sorting and searching {#lib-sort}

`CSORT` and `FSORT` put an array of cells or of floats in rising order,
by Shell's method, which needs no extra memory. `SORT` sorts anything:
it is given the number of elements and two execution tokens, a word
that says whether element i should come before element j and a word that
swaps them, so the data can be in any form. `BSEARCH` finds a value in
a sorted array of cells by halving.

```session fresh
INCLUDE 100.SORT
CREATE A 5 , 3 , 9 , 1 ,   A 4 CSORT
A @ . A CELL+ @ . A 2 CELLS + @ . A 3 CELLS + @ . → 1 3 5 9
A 4 9 BSEARCH .  A 4 4 BSEARCH . → 3 -1
```

| Word | Stack | Does |
|----------|----------------|--------------------|
| `CSORT` | addr n -- | sorts n cells, smallest first (signed) |
| `FSORT` | f-addr n -- | sorts n floats, smallest first |
| `SORT` | n xt-before xt-exchange -- | sorts n elements of any kind: xt-before is ( i j -- flag ), xt-exchange ( i j -- ) |
| `BSEARCH` | addr n x -- index | where x is in a sorted array of n cells, from 0; -1 if it is not there |

## TABLE: curves from points {#lib-table}

A curve from a data sheet, a calibration or a thermistor is often known
only at some points. `TABLE` keeps such points and joins them with
straight lines: `LOOKUP` gives y for an x, and `INVERSE` gives x for a
y. Beyond the ends the end lines go on. The x values must rise; for
`INVERSE` the y values must rise or fall all the way. A table needs two
points at least: with fewer, `LOOKUP` and `INVERSE` stop with `Two
points needed`.

```session fresh
INCLUDE 100.TABLE
TABLE NTC  -40E 336E3 POINT  0E 32.6E3 POINT  25E 10E3 POINT  85E 1.2E3 POINT
20E0 NTC LOOKUP F.     5E3 NTC INVERSE F. → 14520. 59.09090909
```

The table is a 10 kΩ thermistor: about 14.5 kΩ at 20 °C, and 5 kΩ at
59 °C.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `TABLE` | "name" -- | starts a table |
| `POINT` | ( F: x y -- ) | adds a point to the table begun last |
| `LOOKUP` | table -- ( F: x -- y ) | y on the curve at x |
| `INVERSE` | table -- ( F: y -- x ) | x where the curve reaches y |

## BASES: bases and bits {#lib-bases}

`BASES` shows numbers in other bases without changing `BASE`, and works
on their bits: test, set, clear and flip one, count them, rotate, swap
the two bytes, and change to and from BCD and Gray code.

```session fresh
INCLUDE 100.BASES
255 .BASES               → 255 FF 377 11111111
%1010 1 BIT? .           → -1
4660 SWAB .HEX   99 >BCD .HEX → 3412 99
5 >GRAY . 7 GRAY> .      → 7 5
```

| Word | Stack | Does |
|----------|----------------|--------------------|
| `.HEX` `.OCT` `.BIN` | u -- | shows u in base 16, 8 or 2 |
| `.DEC` | n -- | shows n in base 10 |
| `.BASES` | n -- | shows n in all four |
| `BIT` | n -- mask | a cell with bit n set (0 is the lowest) |
| `BIT?` | x n -- flag | true if bit n of x is set |
| `SET-BIT` `CLEAR-BIT` `FLIP-BIT` | x n -- x' | x with bit n set, cleared or flipped |
| `BITS` | x -- n | how many bits of x are set |
| `ROL` `ROR` | x n -- x' | x rotated left or right by n bits, of 16 |
| `SWAB` | x -- x' | x with its two bytes swapped |
| `>BCD` | u -- bcd | 0--9999 as four BCD digits |
| `BCD>` | bcd -- u | four BCD digits as a number |
| `>GRAY` `GRAY>` | u -- g, g -- u | to and from Gray code |

## BIGINT: numbers of 200 digits {#lib-bigint}

`BIGINT` works with whole numbers of up to 200 digits: sums,
differences, products, powers, factorials, and division by a number
below 65 536. `BIG` makes a variable for one; the words take such
variables, and most put their result into the last one named.

```session fresh
INCLUDE 100.BIGINT
BIG A  BIG B   30 A BFACT  A B. → 2652528598121910586363084800000
                                → 00
100 A BFACT A BDIGITS .  → 158
2 64 A BPOW  A B.        → 18446744073709551616
A B BCOPY  7 B B*S  A B B+  B B. 7 A B/S . → 147573952589676412928 2
```

30! has 33 digits, which take two lines of the display; 100! has 158.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `BIG` | "name" -- | makes a variable for a big number, set to 0 |
| `B!` | u big -- | sets it to u |
| `BCOPY` | big1 big2 -- | copies big1 into big2 |
| `B+` | a b -- | b becomes a + b |
| `B-` | a b -- | b becomes b - a (`Negative` if a is the larger) |
| `B*` | a b r -- | r becomes a × b; r must be a third variable |
| `B*S` | u big -- | big becomes big × u |
| `B/S` | u big -- rem | big becomes big / u, and the remainder is left |
| `BFACT` | n big -- | big becomes n! |
| `BPOW` | base exp big -- | big becomes base to the power exp |
| `BDIGITS` | big -- n | how many digits it has |
| `B.` | big -- | shows it, with a space after |

A result of more than 200 digits stops the program with `Too big`. Zero
is one digit however it is reached: 12345 multiplied by 0 shows `0`.

## BITSET: sets of numbers {#lib-bitset}

A set of the numbers 0 to n - 1, a bit for each, so that a set of 32 767
of them takes 4 KB. `BITSET` makes one; `BS+` puts a number in and says
whether it was new, `BS?` asks whether a number is in, `BS-` takes one
out and `BS0` empties the set.

```session fresh
INCLUDE 100.BITSET
19 BITSET SEEN
8 SEEN BS+ . 8 SEEN BS+ . 8 SEEN BS? . 9 SEEN BS? . → -1 0 -1 0
8 SEEN BS-  8 SEEN BS? .                          → 0
```

| Word | Stack | Does |
|----------|----------------|--------------------|
| `BITSET` | n "name" -- | makes an empty set of the numbers 0 to n - 1, n up to 32767 |
| `BS+` | i set -- flag | puts i in; true if it was not there before |
| `BS?` | i set -- flag | true if i is in the set |
| `BS-` | i set -- | takes i out |
| `BS0` | set -- | empties the set |

A number outside the set throws -24. `GRIDSET` (chapter
\ref{more-applications}) counts grid squares with a set of 32 400.
