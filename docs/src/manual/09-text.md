# Text, the display and the keyboard

## Characters and strings

A character is a byte, and its code is its ASCII value: `CHAR A` gives 65
and `BL` gives 32, a space. `EMIT` displays a character.

A string is given by two numbers on the stack, the address of its first
character and its length (`c-addr u`), and `TYPE` displays it. A *counted*
string keeps its length in the byte before the text and is given by one
address; `COUNT` turns it into an address and length.

```session
CHAR A .  BL .           → 65 32
65 EMIT 66 EMIT          → AB
S" Hello" TYPE           → Hello
S" Hello" NIP .          → 5
```

## String literals

| Word | Does |
|------|------|
| `S" text"` | gives the address and length of the text |
| `S\" text"` | the same, with escapes such as `\n` and `\"` |
| `C" text"` | compiles a counted string (in a definition) |
| `." text"` | displays the text when the definition runs |
| `.( text)` | displays the text at once |

`."` and `C"` can only be used in a definition; to show text from the
command line or while a file loads, use `.(`. `S"` works anywhere. Typed at
the keyboard, its string goes into one of two buffers used in turn, so the
two most recent strings stay valid together, which is what
`S" a" S" b" COMPARE` needs. In a definition the text is compiled into the
definition.

```session
.( Loading... )          → Loading...
: GREET  ." Hello, " C" world" COUNT TYPE ;
GREET                    → Hello, world
S\" say \"hi\"" TYPE     → say "hi"
```

## Working with strings

`COMPARE` compares two strings and gives 0 if they are equal, -1 if the
first comes first and 1 if it comes later. `SEARCH` looks for one string in
another. `/STRING` steps into a string and `-TRAILING` drops spaces from
its end. `MOVE` copies bytes, `FILL`, `ERASE` and `BLANK` fill them.

```session
S" ABC" S" ABD" COMPARE .                → -1
S" Forth74 rules" S" 74" SEARCH . TYPE   → -1 74 rules
S" Forth74" 5 /STRING TYPE               → 74
S" Hi   " -TRAILING TYPE CHAR | EMIT     → Hi|
```

`COMPARE` and `SEARCH` go letter for letter, so `ABC` and `abc` differ
(appendix \ref{letter-case}). To compare text whatever its case, put copies of
both into capitals first. Strings are changed in place in memory of your
own:

```session
: UPPER ( c-addr u -- )  OVER + SWAP ?DO
  I C@ DUP [CHAR] a [CHAR] z 1+ WITHIN IF 32 - I C! ELSE DROP THEN LOOP ;
CREATE BUF 20 ALLOT
S" hello, ti-74" BUF SWAP MOVE
BUF 12 2DUP UPPER TYPE   → HELLO, TI-74
```

## Pictured number output

Numbers are turned into text by *pictured number output*. `<#` starts the
picture; `#` adds one digit, taken from the right of a double number, and
`#S` adds all that are left; `HOLD` adds a character and `HOLDS` a string,
`SIGN` a minus sign; `#>` ends the picture and gives its text. The picture
is built from right to left.

```session
: .$ ( cents -- )  DUP >R ABS 0 <# # # [CHAR] . HOLD #S
  [CHAR] $ HOLD R> SIGN #> TYPE ;
1234 .$  SPACE  -5 .$    → $12.34 -$0.05
: .HM ( minutes -- )  60 /MOD SWAP 0 <# # # 2DROP
  [CHAR] : HOLD 0 #S #> TYPE ;
135 .HM                  → 2:15
: .HEX4 ( u -- )  BASE @ >R HEX 0 <# # # # # #> TYPE R> BASE ! ;
255 .HEX4                → 00FF
```

`.R` and `U.R` show a number right-aligned in a field, which lines up
columns; `D.R` does the same for doubles.

```session
: ROW  5 1 DO I DUP * 4 .R LOOP ;
ROW                      →    1   4   9  16
```

## The display

The display is one line of 31 characters. Output builds up from the left;
`CR`, or a full line, holds the line for `DWELL` and clears it. Numbers
shown with `.`, `U.`, `D.` and the other number words are kept whole: one
that does not fit on the rest of the line starts a new one. `TYPE` and
`EMIT` simply go on at the start of the next line.

`PAGE` clears the display, and `AT-XY ( col row -- )` moves the cursor to a
column from 0 to 30; the row is ignored, since there is only one.

```session
PAGE 10 0 AT-XY .( Centre)   →           Centre
```

`DWELL` holds the length of the hold at the end of a line, counted in
keyboard polls: 400 is about a second, 0 means no hold and -1 means wait for
a key. A key pressed during a hold ends it at once. `MS` waits for a number
of milliseconds.

## The keyboard

`KEY` waits for a key and gives its code without showing it. The character
keys give their ASCII codes, ENTER gives 13, OFF 230 and BREAK 231;
appendix \ref{key-codes} has the rest. `KEY?` tells whether a key is waiting,
without waiting itself, so a program can do something else until a key is
pressed.

```session
KEY .  «A»               → 65
: YES? ( -- flag )  ." Sure (Y/N)? " KEY DUP EMIT SPACE 32 OR [CHAR] y = ;
YES? .  «Y»              → Sure (Y/N)? Y -1
```

`32 OR` makes a letter lower case, so `YES?` accepts Y and y alike.

`ACCEPT ( c-addr +n -- +n2 )` reads a line with the TI-74's line editor,
with all its editing keys, and gives the number of characters typed.

```session
CREATE NAME 20 ALLOT
: ASK  NAME 20 ACCEPT ." Hello, " NAME SWAP TYPE ;
ASK  «Paul↵»             → Hello, Paul
```

`EKEY`, `EKEY?`, `EKEY>CHAR` and `EKEY>FKEY` are the standard's names for
the same keyboard: `EKEY>FKEY` is true for the special keys, whose codes are
128 and up.

## Reading the input line

A word can take text from the input line after it, as `CREATE` and `'` do.
`PARSE-NAME` takes the next word, `PARSE` takes text up to a character of
your choice, and `WORD` does the same as a counted string. `SOURCE` gives
the whole line and `>IN` the place reached in it.

```session
: HELLO ( "name" -- )  PARSE-NAME ." Hello, " TYPE ;
HELLO Paul               → Hello, Paul
```

`EVALUATE` interprets a string as if it had been typed, and `NUMBER?`
converts a string to a number the way the interpreter does, giving the
number and 1, a double and 2, or just 0 if the string is not a number.
`>NUMBER` is the standard's lower-level conversion.

```session
S" 6 7 * ." EVALUATE     → 42
S" $FF" NUMBER? . .      → 1 255
S" ten" NUMBER? .        → 0
```
