# Data

## Variables

`VARIABLE name` reserves a cell, set to 0, and makes `name` a word that
gives its address. `@` fetches the cell at an address and `!` stores into
it; `+!` adds to it and `?` displays it.

```session
VARIABLE TALLY
5 TALLY !
TALLY @ .                → 5
3 TALLY +!  TALLY ?      → 8
```

`2VARIABLE` reserves two cells, for a double, used with `2@` and `2!`.
`FVARIABLE` (chapter \ref{floating-point}) reserves room for a float.

## Constants and values

`CONSTANT` gives a name to a number that does not change. `VALUE` is the
same, except that `TO` can give it a new value; a value is used without `@`,
which makes programs easier to read than with variables. `2CONSTANT`,
`2VALUE`, `FCONSTANT` and `FVALUE` are the double and float forms.

```session
1760 CONSTANT YARDS/MILE
3 YARDS/MILE * .         → 5280
10 VALUE SPEED
SPEED .                  → 10
25 TO SPEED  SPEED .     → 25
```

## Arrays and tables

`CREATE name` makes a word that gives the address of the dictionary space
that follows it. `ALLOT` reserves bytes there, `,` stores a cell and `C,` a
byte. An array of cells is a `CREATE` followed by an `ALLOT` of the right
size, and element n of it is at the array's address plus n `CELLS`.

```session
CREATE SCORES 10 CELLS ALLOT
SCORES 10 CELLS ERASE
42 SCORES 3 CELLS + !
SCORES 3 CELLS + ?       → 42
```

A table of constants is a `CREATE` followed by the values:

```session
CREATE DAYS 31 C, 28 C, 31 C, 30 C, 31 C, 30 C,
  31 C, 31 C, 30 C, 31 C, 30 C, 31 C,
: DAYS-IN ( month -- n ) 1- DAYS + C@ ;
2 DAYS-IN .  12 DAYS-IN .   → 28 31
```

`BUFFER: name` reserves a given number of bytes and names them, the same
as `CREATE name n ALLOT`, except that it looks for room first: a buffer
that does not fit defines nothing, where `CREATE` would leave the name
behind with no buffer.

## Defining words: CREATE and DOES>

`CREATE` can be used inside a definition to make a *defining word*, a word
that makes other words. `DOES>` gives the new words their behaviour: the
part after it runs whenever one of them is used, with the address of its
data on the stack.

```session
: ARRAY ( n "name" -- )  CREATE CELLS ALLOT
  DOES> ( i -- addr )  SWAP CELLS + ;
5 ARRAY TEMPS
21 0 TEMPS !  23 1 TEMPS !
0 TEMPS ?  1 TEMPS ?     → 21 23
```

Here `ARRAY` makes `TEMPS`, and `TEMPS` turns an index into an address.
Defining words are Forth's way of making new kinds of data: counters,
lookup tables, state machines, units of measure.

```session
: UNIT ( n "name" -- )  CREATE ,  DOES> ( x -- x' ) @ * ;
12 UNIT FEET  36 UNIT YARDS
3 FEET 2 YARDS + .       → 108
```

## Structures

`BEGIN-STRUCTURE` and the field words describe a record. Each field word
becomes a word that adds the field's offset to the address of a record;
the structure's name gives its size.

```session
BEGIN-STRUCTURE STATION
  FIELD: ST.POWER   CFIELD: ST.BAND   8 +FIELD ST.CALL
END-STRUCTURE
STATION .                → 11
CREATE HOME STATION ALLOT
100 HOME ST.POWER !  20 HOME ST.BAND C!
HOME ST.POWER ?  HOME ST.BAND C@ .   → 100 20
```

`FIELD:` is a cell, `CFIELD:` a character, `FFIELD:` a float and `+FIELD` a
field of any number of bytes.

## Execution tokens

`'` (tick) gives a word's *execution token*, a number that stands for the
word, and `EXECUTE` runs the word an execution token stands for. Inside a
definition, `[']` compiles a token. Tokens let a program choose at run time
which word to run, keep words in tables and pass them to other words.

```session
3 ' DUP EXECUTE .S       → <2> 3 3
2DROP
: APPLY ( n xt -- )  EXECUTE . ;
4 ' NEGATE APPLY         → -4
4 ' 1+ APPLY             → 5
```

`:NONAME` defines a word without a name and leaves its token, which suits
tables of actions.

```session
:NONAME ." red" ;  :NONAME ." green" ;  :NONAME ." blue" ;
CREATE COLOURS , , ,
: COLOUR ( n -- ) CELLS COLOURS + @ EXECUTE ;
0 COLOUR SPACE 2 COLOUR  → blue red
```

The tokens were stored in reverse order, so element 0 is the last one
defined.

## Deferred words

`DEFER name` makes a word whose action can be changed later with `IS`. It
lets a word be used before it is written, and lets a program swap one
action for another.

```session
DEFER SHOW
: REPORT ( n -- )  ." Value: " SHOW ;
' . IS SHOW   42 REPORT  → Value: 42
:NONAME ( n -- ) ." $" 0 .R ;  IS SHOW
42 REPORT                → Value: $42
```
