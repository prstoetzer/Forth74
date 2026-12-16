# Data and memory

The second part of the tour: where Forth keeps numbers that outlive the
stack, how it lays out memory, and how it handles characters, text,
large numbers and floating point. Every example was typed at Forth74.

## Variables, constants and values

`VARIABLE` makes a word that puts the address of a cell on the stack.
`@` ("fetch") reads the cell at an address and `!` ("store") writes it;
`+!` adds to it, and `?` shows it. A `CONSTANT` puts its number on the
stack. A `VALUE` is a variable that reads like a constant: its name gives
its number, and `TO` changes it.

```session fresh
VARIABLE SCORE
10 SCORE !  SCORE @ .    → 10
5 SCORE +!  SCORE ?      → 15
1609 CONSTANT M/MILE
M/MILE .                 → 1609
0 VALUE LIMIT
LIMIT .  50 TO LIMIT  LIMIT . → 0 50
```

A variable is the right choice for something many words change and
others read; a value reads more cleanly where a number is set now and
then and read often; a constant never changes. All three are cells, one
number each. `2VARIABLE`, `2CONSTANT` and `2VALUE` hold double numbers,
and `FVARIABLE`, `FCONSTANT` and `FVALUE` floating-point ones.

## Memory

Forth sees memory as a range of addresses, and the *dictionary* grows
upward through it. `HERE` is the address of the next free byte; `ALLOT`
moves it on by a number of bytes, setting them aside; `,` ("comma")
stores a cell at `HERE` and moves on past it, and `C,` does the same with
one byte. `CREATE` makes a word that puts the address of the space after
it on the stack, which together give arrays and tables of any shape:

```session
CREATE PRIMES 2 , 3 , 5 , 7 , 11 ,
PRIMES 3 CELLS + @ .     → 7
CREATE BUF 20 ALLOT
BUF 20 CHAR * FILL  BUF 5 TYPE → *****
```

`CELLS` turns a number of cells into bytes and `CHARS` a number of
characters, so a program written with them works whatever the cell size
(two bytes on the TI-74, four or eight on a desktop Forth). `C@` and
`C!` read and write single bytes; `FILL` sets a range of bytes, `ERASE`
clears one, and `MOVE` copies one. `DUMP` shows memory as bytes:

```session
: TABLE ( n -- addr ) CELLS PRIMES + ;
4 TABLE @ .  0 TABLE @ . → 11 2
UNUSED .                 → 6000
```

Nothing checks the address a word is given. That is Forth's power, since
every byte of the machine is in reach (Forth74 reaches the TI-74's
registers, its display controller and its ROMs this way), and its danger,
since a wrong address writes over something else. `UNUSED` gives the
bytes still free in the dictionary.

## Characters and strings

A character is a byte holding its code. `CHAR` takes the next word and
gives the code of its first character; inside a definition, `[CHAR]`
does it at compile time. `EMIT` shows a character, `TYPE` a string, `CR`
starts a new line and `SPACE` and `SPACES` show blanks.

Standard Forth passes a string as two numbers on the stack: the address
of its first character and its length, written `c-addr u`. `S"` makes
one from the text up to the next `"`, and words take strings apart by
changing the two numbers:

```session
CHAR A .  CHAR a .       → 65 97
S" Hello, TI-74" TYPE    → Hello, TI-74
S" Hello, TI-74" 7 /STRING TYPE → TI-74
S" Forth" NIP .          → 5
S" abc" S" abd" COMPARE . → -1
S" BASICALC" S" CALC" SEARCH . TYPE → -1 CALC
```

`/STRING` takes characters off the front; `-TRAILING` takes blanks off
the end; `COMPARE` gives -1, 0 or 1 as the first string sorts before,
with, or after the second; `SEARCH` finds one string in another and
leaves the rest from there. Older programs, and the dictionary itself,
keep a *counted string*: a byte of length followed by the characters,
whose address `COUNT` turns into `c-addr u`. `ACCEPT` reads a line typed
at the keyboard into a buffer, and leaves how many characters came.

## Number bases and formats

`BASE` is a variable holding the base numbers are read and shown in;
`HEX` and `DECIMAL` set it to 16 and 10, and any base from 2 to 36 works.
A number can also say its own base, whatever `BASE` is: `$` for hex, `#`
for decimal, `%` for binary, and a character in single quotes gives its
code.

```session
HEX FF . DECIMAL         → FF
255 HEX . DECIMAL        → FF
$FF . %1010 . 'A' .      → 255 10 65
13 2 BASE ! . DECIMAL    → 1101
```

`.R` shows a number right-aligned in a field of a given width, and `U.R`
does the same unsigned. For anything else there is *pictured numeric
output*: `<#` begins a picture, built from the right; `#` adds one digit,
`#S` the rest, `HOLD` any character and `SIGN` a minus sign if a number
says so; `#>` ends it and leaves the string. The number is a double, so
a single number is made double first, with `0` for an unsigned one or
`S>D` for a signed one:

```session
42 5 .R  7 5 .R          →    42    7
: .TIME ( seconds -- ) 0 <# # 6 BASE ! # DECIMAL [CHAR] : HOLD # 6 BASE ! #
   DECIMAL [CHAR] : HOLD #S #> TYPE ;
3725 .TIME               → 1:02:05
: .MONEY ( cents -- ) DUP ABS 0 <# # # [CHAR] . HOLD #S ROT SIGN #> TYPE ;
-12345 .MONEY            → -123.45
```

`.TIME` switches the base to 6 for the tens of minutes and of seconds,
the old trick of mixed-radix output: the digits of seconds are base 10
and base 6 by turns.

## Double numbers

Two cells together make a *double number*, 32 bits on the TI-74, from
-2147483648 to 2147483647. A number typed with a `.` at its end is read
as a double (the point marks no fraction: that is a floating-point
number's job), and the double words start with `D` or `2`:

```session
100000. D.               → 100000
1000000. 3 2 M*/ D.      → 1500000
30000 30000 M* D.        → 900000000
```

`M*` multiplies two single numbers to a double product, `M*/` scales a
double by a ratio as `*/` scales a single, and `UM/MOD` and `FM/MOD`
divide a double by a single; they are how Forth does exact arithmetic
beyond sixteen bits without floating point.

## Floating point

Floating-point numbers live on a stack of their own, the *float stack*,
so they never mix with cells. A number with an `E` in it is a float, the
part after `E` its power of ten, and the float words begin with `F`:
`F+`, `F-`, `F*`, `F/`, `F.` to show, `FDUP` and `FSWAP` to move them,
`F@` and `F!` to fetch and store. Forth74's floats are decimal, sixteen
digits, and `F.` shows ten of them unless `SET-PRECISION` asks for more.

```session
1.5E0 2E0 F* F.          → 3.
1E0 3E0 F/ F.            → 0.3333333333
2E0 FSQRT F.             → 1.414213562
PI F.                    → 3.141592654
1E0 FEXP F.  100E0 FLOG F. → 2.718281828 2.
0.1E0 0.2E0 F+ 0.3E0 0E0 F~ . → -1
```

The last line is true because the numbers are decimal: in the binary
floating point of most computers, 0.1 + 0.2 is not quite 0.3. (`F~` with
0 tests two floats for being exactly equal; with a positive third number
it tests whether they are that close.) `S>F` and
`F>S` move a number between the two stacks; `FROUND`, `FLOOR` and
`FTRUNC` round; `FSIN`, `FCOS`, `FTAN` and their inverses work in
radians; `FLN`, `FEXP`, `F**` and the hyperbolic functions complete the
set.

```session
FVARIABLE RADIUS  2.5E0 RADIUS F!
: AREA ( F: -- area ) RADIUS F@ FDUP F* PI F* ;
AREA F.                  → 19.63495408
10 S>F 3 S>F F/ F>S .    → 3
```

## Structures

A *structure* names the offsets of the fields of a record. Each field
word adds its offset to an address, so `PERSON AGE` is the address of a
person's age; the structure's name is its size.

```session
BEGIN-STRUCTURE POINT
   FIELD: P.X  FIELD: P.Y
END-STRUCTURE
CREATE HERE-PT POINT ALLOT
3 HERE-PT P.X !  4 HERE-PT P.Y !
HERE-PT P.X @ HERE-PT P.Y @ + . → 7
POINT .                  → 4
```

`FIELD:` makes a cell field, `CFIELD:` a byte and `FFIELD:` a float;
`+FIELD` a field of any size. The next page, [extending the
language](/forth/extending.html), shows how words like these are made.
