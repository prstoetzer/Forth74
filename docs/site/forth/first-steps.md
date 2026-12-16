# First steps

This page and the two after it are a tour of standard Forth, the language
as Forth-2012 defines it, with every example typed at Forth74. This one
covers the core: the stack, arithmetic, defining words, decisions and
loops. [The tutorial](/tutorial/index.html) teaches the same ground more
slowly, with exercises; [the reference manual](/manual/index.html) has
every word.

## Numbers and the stack

A number typed is put on the data stack. `.` takes the top number off and
shows it, followed by a space; `.S` shows the whole stack without
changing it, bottom first, after the number of items in angle brackets;
`DEPTH` puts the number of items on the stack.

```session fresh
1 2 3                    
.S                       → <3> 1 2 3
. . .                    → 3 2 1
DEPTH .                  → 0
```

Taking more than is there is an error, *stack underflow*, which Forth74
reports as `Stack empty`; after any error the stacks are emptied, ready
for a fresh start. A *cell*, the size of a number on the stack, is 16
bits on the TI-74, so a signed number runs from -32768 to 32767, and an
unsigned one, shown with `U.`, from 0 to 65535. The same sixteen bits are
either:

```session
-1 .                     → -1
-1 U.                    → 65535
32767 1 + .              → -32768
```

## Arithmetic

The arithmetic words take their operands from the stack and leave the
result. The order is the order you would write the expression in with
the operator moved to the end: `10 3 -` is 10 − 3.

| Word | Stack | Does |
|------|-------|------|
| `+` `-` `*` | n1 n2 -- n3 | add, subtract, multiply |
| `/` `MOD` | n1 n2 -- n3 | divide; the remainder |
| `/MOD` | n1 n2 -- rem quot | both at once |
| `*/` | n1 n2 n3 -- n4 | n1 × n2 ÷ n3, with a double-length product |
| `NEGATE` `ABS` | n -- n' | change the sign; the absolute value |
| `MIN` `MAX` | n1 n2 -- n3 | the smaller; the larger |
| `1+` `1-` `2*` `2/` | n -- n' | add or take away 1; double; halve |

```session
10 3 - .                 → 7
17 5 / .  17 5 MOD .     → 3 2
17 5 /MOD . .            → 3 2
-5 ABS .  3 9 MAX .      → 5 9
```

`*/` is Forth's answer to fractions without floating point. It keeps the
product of the first two numbers as a 32-bit number before dividing, so
nothing overflows on the way. Scaling by a ratio is then one word: 355/113
is a famously close fraction for π, and miles to kilometres is 1609/1000.

```session
1000 355 113 */ .        → 3141
26 1609 1000 */ .        → 41
```

Division of a negative number can round in either of two ways: towards
zero, *symmetric* division, or down, *floored*. The standard leaves `/`
to the system and supplies both explicitly as `SM/REM` and `FM/MOD`;
Forth74's `/` is symmetric, as the TI-74's processor divides.

```session
-7 2 / .                 → -3
-7 S>D 2 FM/MOD . .      → -4 1
-7 S>D 2 SM/REM . .      → -3 -1
```

## Moving things on the stack

The stack words rearrange the top few items. Their stack comments say
exactly what they do, and are worth learning by heart:

| Word | Stack | Does |
|------|-------|------|
| `DUP` | x -- x x | copy the top |
| `DROP` | x -- | throw the top away |
| `SWAP` | x1 x2 -- x2 x1 | exchange the top two |
| `OVER` | x1 x2 -- x1 x2 x1 | copy the second to the top |
| `ROT` | x1 x2 x3 -- x2 x3 x1 | bring the third to the top |
| `-ROT` | x1 x2 x3 -- x3 x1 x2 | put the top under the next two (common, not standard) |
| `NIP` | x1 x2 -- x2 | drop the second |
| `TUCK` | x1 x2 -- x2 x1 x2 | copy the top below the second |
| `?DUP` | x -- x x \| 0 | copy the top unless it is zero |
| `PICK` | xu ... x0 u -- xu ... x0 xu | copy the uth item |
| `2DUP` `2DROP` `2SWAP` `2OVER` | | the same for pairs |

```session
1 2 SWAP .S              → <2> 2 1
OVER .S                  → <3> 2 1 2
ROT .S                   → <3> 1 2 2
2DROP DROP DEPTH .       → 0
```

`>R` moves the top of the data stack to the return stack, `R>` moves it
back and `R@` copies it. Inside a definition that is a handy place to
keep a number out of the way, as long as every `>R` is matched by an
`R>` before the word ends: the return stack also holds the way back from
each word.

## Defining words

`:` begins a definition: it takes the next word as the new word's name
and compiles the rest of the line, and following lines if need be, until
`;`. `(` starts a comment that runs to `)`, and `\` one that runs to the
end of the line. The new word is used as soon as `;` is reached:

```session
: KM>MI ( km -- miles ) 1000 1609 */ ;
100 KM>MI .              → 62
: .KM ( km -- ) DUP . ." km is " KM>MI . ." miles" ;
42 .KM                   → 42 km is 26 miles
```

`."` shows the text up to the next `"`; the space after `."` separates
the word from its text and is not shown. A *stack comment* in brackets
after the name is the custom for every word: what it expects on the
stack, `--`, and what it leaves. The letters say what each item is:

| Letter | What it is |
|--------|------------|
| `n` | a signed number, one cell |
| `u` | an unsigned number |
| `x` | any cell, its meaning not mattering |
| `d` `ud` | a double number, two cells |
| `c` `char` | a character |
| `addr` `a-addr` `c-addr` | an address; aligned; of characters |
| `c-addr u` | a string: its address and its length |
| `flag` | a flag: 0 false, any other value true |
| `xt` | an execution token, a word to execute |
| `r` | a floating-point number, on the float stack |
| `"name"` | a name taken from the input, after the word |

`SEE` shows how a word was defined, and `WORDS` lists the dictionary,
newest first. A definition can be replaced by defining the name again:
the new definition is found from then on, and words compiled earlier keep
using the old one.

```session
SEE KM>MI                → : KM>MI 1000 1609 */ ;
```

## Flags and decisions

A comparison leaves a *flag*: 0 for false, and -1, every bit set, for
true. Any non-zero value counts as true when tested, but the
comparisons always give -1, so that `AND`, `OR` and `XOR` combine flags
as they combine bit patterns:

```session
3 5 < .  3 5 > .  3 3 = . → -1 0 -1
0 0= .  7 0= .  -2 0< .  → -1 0 -1
5 1 10 WITHIN .          → -1
6 3 > 6 9 < AND .        → -1
```

`IF` takes a flag and runs what follows it if the flag is true, up to
`ELSE` or `THEN`; `ELSE` gives what to run when it is false. `THEN` ends
the choice (some think of it as *endif*). Decisions can only be made
inside a definition:

```session
: EVEN? ( n -- flag ) 1 AND 0= ;
: .PARITY ( n -- ) EVEN? IF ." even" ELSE ." odd" THEN ;
4 .PARITY                → even
7 .PARITY                → odd
```

`CASE` chooses among several values; each `OF` compares the value with
the number before it, and runs what follows up to `ENDOF` if they match.
What comes before `ENDCASE` runs when nothing matched, with the value
still on the stack, and `ENDCASE` drops it:

```session
: .DAY ( n -- )
   CASE 0 OF ." Sunday" ENDOF  6 OF ." Saturday" ENDOF
        ." a weekday" ENDCASE ;
6 .DAY                   → Saturday
3 .DAY                   → a weekday
```

## Counted loops

`DO` takes a limit and a starting index, and runs what follows up to
`LOOP` with the index going up by one until it reaches the limit, so
`10 0 DO` runs ten times, with the index from 0 to 9. `I` puts the index
on the stack. `+LOOP` adds the number on the stack to the index instead
of one, and can count down:

```session
: SQUARES ( n -- ) 1+ 1 DO I DUP * . LOOP ;
5 SQUARES                → 1 4 9 16 25
: EVENS 10 0 DO I . 2 +LOOP ;
EVENS                    → 0 2 4 6 8
: DOWN 0 5 DO I . -1 +LOOP ;
DOWN                     → 5 4 3 2 1 0
```

`DO` always runs its loop at least once; `?DO` runs it no times when the
limit and the start are equal. `LEAVE` ends the loop at once, and `J` is
the index of the loop outside the current one. A word that leaves a loop
with `EXIT` must first take the loop's parameters off the return stack
with `UNLOOP`.

```session
: FIRST-OVER ( n -- ) 100 0 DO I DUP * OVER > IF I . LEAVE THEN LOOP DROP ;
50 FIRST-OVER            → 8
```

## Indefinite loops

`BEGIN` marks the start of a loop that runs until something says stop.
`UNTIL` takes a flag and goes back to `BEGIN` while it is false;
`WHILE` takes a flag in the middle of the loop, and leaves it when the
flag is false, past `REPEAT`, which goes back to `BEGIN`; `AGAIN` goes
back for ever, leaving only with `EXIT`, an error, or BREAK.

```session
: DIGITS ( u -- n ) 0 SWAP BEGIN SWAP 1+ SWAP 10 / ?DUP 0= UNTIL ;
12345 DIGITS .           → 5
: COLLATZ ( n -- steps ) 0 SWAP BEGIN DUP 1 > WHILE
   DUP 1 AND IF 3 * 1+ ELSE 2/ THEN SWAP 1+ SWAP REPEAT DROP ;
27 COLLATZ .             → 111
```

## Words that call themselves

Inside a definition, the word being defined cannot yet be found by its
name: a word of the same name, if there is one, would be found instead.
`RECURSE` calls the word being defined:

```session
: FACTORIAL ( n -- n! ) DUP 2 < IF DROP 1 ELSE DUP 1- RECURSE * THEN ;
7 FACTORIAL .            → 5040
: GCD ( a b -- gcd ) ?DUP IF TUCK MOD RECURSE THEN ;
1071 462 GCD .           → 21
```

The return stack is not deep on a small computer, and each call uses a
cell of it, so a loop is the safer choice where the depth could be large.
The next page, [data and memory](/forth/data.html), goes on to variables,
memory, strings and floating point.
