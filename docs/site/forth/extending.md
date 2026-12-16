# Extending the language

The last part of the tour is the part that makes Forth Forth: words that
make words, words handled as data, words that run while others are being
compiled, and the means to recover from errors, keep files, and manage
the dictionary itself. Every example was typed at Forth74.

## Words that make words

`CREATE` makes a word that puts the address of its data space on the
stack. `DOES>` gives the words a defining word makes an action of their
own: when one of them runs, the address of its data goes on the stack
and the code after `DOES>` runs. A defining word is written in two
parts, what happens when it makes a word, and what that word does when
it runs:

```session fresh
: MY-CONSTANT ( n "name" -- ) CREATE , DOES> ( -- n ) @ ;
2026 MY-CONSTANT YEAR
YEAR .                   → 2026
: ARRAY ( n "name" -- ) CREATE CELLS ALLOT DOES> ( i -- addr ) SWAP CELLS + ;
10 ARRAY DATA
42 3 DATA !  3 DATA @ .  → 42
```

`MY-CONSTANT` does what `CONSTANT` does, and in many Forths that is how
`CONSTANT` is defined. `ARRAY` makes arrays that index themselves. The
same pattern gives arrays with bounds checks, records, tables of
messages, state machines and units of measure: each a new kind of word,
defined in a line or two and then used like any other.

```session
: UNIT ( n "name" -- ) CREATE , DOES> ( x -- x' ) @ * ;
1000 UNIT KILO  60 UNIT MINUTES
3 KILO .  2 MINUTES .    → 3000 120
```

## Words as data

`'` ("tick") takes the next word's name and leaves its *execution
token*, `xt` for short, a number that stands for the word; `EXECUTE`
runs the word an execution token stands for. Inside a definition,
`[']` does what `'` does, at compile time. Execution tokens let a program
choose a word at run time, keep words in tables, and pass a word to
another word:

```session
: SQUARE ( n -- n*n ) DUP * ;
5 ' SQUARE EXECUTE .     → 25
CREATE OPS ' + , ' - , ' * ,
: OP ( a b i -- n ) CELLS OPS + @ EXECUTE ;
6 3 0 OP .  6 3 2 OP .   → 9 18
: MAP ( addr u xt -- ) -ROT CELLS OVER + SWAP
   DO I @ OVER EXECUTE 1 CELLS +LOOP DROP ;
CREATE NUMS 1 , 2 , 3 ,
NUMS 3 ' . MAP           → 1 2 3
```

A *deferred word* is a word whose action is set later: `DEFER` makes
one, `IS` sets what it does, and `ACTION-OF` reads it back. Programs use
them for hooks, for words a library leaves to its user, and for
definitions that need to call each other:

```session
DEFER GREETING
: HI ." Hi" ;  : HELLO ." Hello" ;
' HI IS GREETING  GREETING     → Hi
' HELLO IS GREETING  GREETING  → Hello
```

## Compiling and interpreting

The text interpreter has two states. Interpreting, it runs each word as
it comes; compiling, between `:` and `;`, it compiles each word instead,
apart from the *immediate* words, which run even while compiling. `[`
switches to interpreting in the middle of a definition and `]` back to
compiling; `LITERAL` compiles the number on the stack, so a calculation
can be done once, while compiling, rather than every time the word runs:

```session
: TEN-THOUSAND [ 100 100 * ] LITERAL ;
TEN-THOUSAND .           → 10000
SEE TEN-THOUSAND         → : TEN-THOUSAND 10000 ;
```

`IMMEDIATE`, after a definition, makes the word immediate; `POSTPONE`
compiles a word into the definition being made even if it is immediate,
so that it runs when *that* word runs. Together they make new control
structures out of old ones:

```session
: UNLESS ( flag -- ) POSTPONE 0= POSTPONE IF ; IMMEDIATE
: .ZERO? ( n -- ) 0= UNLESS ." not " THEN ." zero" ;
0 .ZERO?                 → zero
5 .ZERO?                 → not zero
```

`UNLESS` is compiled as `0= IF`, and closes with `THEN` like `IF`. `IF`,
`ELSE`, `THEN`, `DO`, `LOOP`, `BEGIN` and the rest are immediate words of
just this kind, which compile branches and patch their addresses; so is
`(`, which skips a comment while compiling. A program can add a control
structure the language lacks, a loop over a list or a state machine's
states, and it becomes part of the language.

`[DEFINED]` and `[UNDEFINED]` say whether a word exists, and `[IF]`,
`[ELSE]` and `[THEN]` choose what to load, so one file can suit several
systems; `.(` shows its text at once, even while compiling. `EVALUATE`
interprets a string as if it had been typed:

```session
[DEFINED] FSQRT [IF] .( floating point here) [THEN] → floating point here
S" 2 3 + ." EVALUATE     → 5
```

## When things go wrong

`THROW` takes a number: if it is not zero, the program stops where it is
and goes back to the last `CATCH`, which ran the word given to it and
leaves zero if it finished, or the thrown number if it did not, with the
data stack as deep as it was. With no `CATCH`, the text interpreter
catches it, shows a message and empties the stacks. The standard gives
negative numbers to its own errors (-10 is division by zero, -13 a word
not found) and leaves the positive ones to programs:

```session
: SAFE/ ( a b -- q ) DUP 0= IF -10 THROW THEN / ;
: TRY ( a b -- ) ['] SAFE/ CATCH IF 2DROP ." can't" ELSE . THEN ;
10 2 TRY                 → 5
10 0 TRY                 → can't
S" FROB" ' EVALUATE CATCH . 2DROP → -13
```

`ABORT"` throws when the flag before it is true, with its text as the
message, and `ABORT` throws without one:

```session
: CHECK ( n -- n ) DUP 100 > ABORT" too big" ;
50 CHECK .               → 50
500 CHECK .              → too big
```

## Locals

Forth-2012 gives a definition named *locals*: `{:` takes values off the
stack into names, the last named taking the top, and each name then
gives its value. Names after a `|` start uninitialized, and the text
after `--` is a comment, the stack effect. Locals spare a definition
that juggles many numbers its `ROT`s and `PICK`s, at a small cost in
speed and memory:

```session
: VOLUME {: l w h -- v :} l w * h * ;
2 3 4 VOLUME .           → 24
: QUADRATIC {: a b c x -- y :} a x * b + x * c + ;
1 2 3 4 QUADRATIC .      → 27
```

## Files

`INCLUDE` loads a source file, interpreting it line by line as if it had
been typed, so a program is written in a text file and loaded with one
word; `REQUIRE` loads a file only if it has not been loaded already. The
file words are the same for any file: `OPEN-FILE` and `CREATE-FILE` give
a *file id*, `READ-LINE` and `WRITE-LINE` read and write a line, and
`CLOSE-FILE` ends it. Each returns an *ior*, an I/O result, which is 0 or
an error code to `THROW`. On the TI-74 a file is named by its device and
its name, as `100.NOTES`:

```session
S" 100.NOTES" W/O CREATE-FILE THROW VALUE FID
S" First line" FID WRITE-LINE THROW
S" Second line" FID WRITE-LINE THROW
FID CLOSE-FILE THROW
CREATE LINE 80 ALLOT
S" 100.NOTES" R/O OPEN-FILE THROW TO FID
LINE 80 FID READ-LINE THROW . . → -1 10
LINE 10 TYPE             → First line
FID CLOSE-FILE THROW
```

`READ-LINE` leaves the length of the line it read and a flag that is
false at the end of the file. The same words reach a printer or a serial
port on the TI-74, named by device number: [the manual's chapter on
files](/manual/files-and-dockbus-devices.html) has the details.

## The dictionary

The dictionary is a stack of definitions, the newest on top, searched
from the top down. Defining a name again puts the new definition on top:
it is found from then on, while words compiled earlier keep the
definition they were compiled with. `MARKER` makes a word that, when it
runs, takes away itself and everything defined after it, a clean way to
reload a program while working on it:

```session
MARKER -WORK
: TEMP ( -- ) ." temporary" ;
TEMP                     → temporary
-WORK
TEMP                     → TEMP ?
```

Forth-2012 adds *word lists*, separate dictionaries that can be searched
in a chosen order, so that a program's private words stay out of the
way of others; Forth74 has a single word list, which `WORDS`,
`TRAVERSE-WORDLIST` and `SEE` look through. The page on [the inside of a
Forth system](/forth/inside.html) shows how the dictionary is built.
