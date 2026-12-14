# The dictionary and programming tools

## How the dictionary is kept

The 372 words of the ROM stay in the cartridge. Your own words go into the
user dictionary in RAM, from 2212h up, where each one has a header (a link
to the previous word, a count byte and the name) followed by its code.
`HERE` is the address of the next free byte and `UNUSED` the number of
bytes left; a cold start leaves 6110. When the dictionary is full,
`Dictionary full` stops the definition or `ALLOT` that ran out of room.

A definition fails before it takes anything. A word's header needs its
name's length and 16 more bytes free (the header, a code field and room
for a variable, a constant or a float), and `BUFFER:` its buffer and 40
more; if they are not there, `Dictionary full` comes first, and `HERE`,
the newest word and the names found are just as they were. A colon
definition that runs out of room part way through is taken away again
whole. So the name can be defined again as soon as there is room:

```session
UNUSED 12 - ALLOT  : SQUARES DUP * ;     → Dictionary full
UNUSED .  -100 ALLOT  : SQUARES DUP * ;  → 12
5 SQUARES .                               → 25
```

```session fresh
UNUSED .                 → 6110
: SQUARE ( n -- n*n ) DUP * ;
UNUSED .                 → 6092
```

Words are found newest first, so a word of your own with the name of a ROM
word hides the ROM word from then on, without changing the ROM words that
use it. Your own words are searched one by one, newest first; the ROM's
words are found through a hash table, so a lookup there checks only a
handful of the 372 names.

## Removing words

`FORGET name` removes the word `name` and every word defined after it, and
gives their space back. Only words in RAM can be forgotten.

`MARKER name` makes a word that, when it is run, removes itself and every
word defined after it. Putting a marker at the top of a source file makes
the file easy to load again after changing it: the first line forgets the
old version.

```forth
\ at the top of a source file
[DEFINED] -SATPASS [IF] -SATPASS [THEN]
MARKER -SATPASS
```

`COLD` empties the dictionary altogether.

## Immediate and compiling words

A word marked with `IMMEDIATE` runs while a definition is being compiled,
instead of being compiled into it. Immediate words extend the compiler:
`IF`, `DO` and `."` are immediate words written in Forth.

`[` stops compiling in the middle of a definition and `]` starts again;
`LITERAL` compiles a number from the stack. Together they work a value out
once, while compiling, rather than every time the word runs.

```session
: SECS/HOUR  [ 60 60 * ] LITERAL ;
SECS/HOUR .              → 3600
```

`POSTPONE name` compiles the compiling action of a word into the
definition of a new immediate word. This defines `UNLESS`, which works like
`IF` but runs its part when the flag is false:

```session
: UNLESS  POSTPONE 0= POSTPONE IF ; IMMEDIATE
: CHECK ( n -- ) 0> UNLESS ." not positive" THEN ;
-3 CHECK                 → not positive
3 CHECK
```

`COMPILE,` compiles a call to an execution token, and `[COMPILE]`, kept for
old programs, compiles an immediate word as an ordinary call.

## Compiling parts of a file

`[IF]`, `[ELSE]` and `[THEN]` choose which lines of a file are compiled,
and `[DEFINED] name` and `[UNDEFINED] name` test whether a word exists. The
parts skipped may run over many lines.

```forth
[UNDEFINED] CUBE [IF]
: CUBE ( n -- n^3 ) DUP DUP * * ;
[THEN]
1 [IF] .( compiled with the debugging words) [THEN]
```

`SYNONYM new old` gives a word a second name: `SYNONYM SQ SQUARE`.

## Looking at the system

`.S` shows the data stack and `F.S` the float stack, both without changing
them. `?` shows the cell at an address.

`WORDS` lists the dictionary, newest word first. The list is long; `-1
DWELL !` before it makes each display line wait for a key, and BREAK stops
it.

`SEE name` decompiles a colon definition. Literals are shown as numbers,
or as `['] name` when they are the execution token of a word (a number
that happens to equal one shows that way too); strings
with their quotes; `DO ... LOOP` as it was written; other branches as
`BRANCH` or `?BRANCH` with the address they go to; and the end of the
definition as `;`. Words that are not colon definitions, machine code,
`CONSTANT`s, `VARIABLE`s and the like, show as `code name`.

```session
: KM>MI ( km -- mi ) 1000 1609 */ ;
SEE KM>MI                → : KM>MI 1000 1609 */ ;
SEE DUP                  → code DUP
: ODDS 10 0 DO I 1 AND IF I . THEN LOOP ;
SEE ODDS                 → : ODDS 10 0 DO I 1 AND
                         → ?BRANCH $22B0 I . LOOP ;
```

The listing is held a line at a time, as other output is, and BREAK
stops it.

`DUMP ( addr u -- )` shows memory in hexadecimal, eight bytes to a line.
Here is the start of the cartridge, with TI's signature bytes A5h and 5Ah:

```session
HEX 4000 8 DUMP DECIMAL  → 4000 A5 5A 00 9E 40 36 40 0F
```

`ENVIRONMENT?` answers questions about the system, such as the size of the
stacks; appendix \ref{forth-2012} lists the questions it knows.

```session
S" STACK-CELLS" ENVIRONMENT? . .     → -1 64
S" FLOORED" ENVIRONMENT? . .         → -1 0
```

## Name tokens

A word's *name token* is the address of its header. `LATEST @` is the name
token of the newest word, `NAME>STRING` gives a word's name, and
`TRAVERSE-WORDLIST` runs a word of your own for every word in the
dictionary, newest first, until it returns false.

```session
LATEST @ NAME>STRING TYPE              → ODDS
: .2WORD ( nt -- flag )  DUP NAME>STRING DROP C@ [CHAR] 2 = IF
  NAME>STRING TYPE SPACE ELSE DROP THEN TRUE ;
' .2WORD FORTH-WORDLIST TRAVERSE-WORDLIST
                         → 2ROT 2LITERAL 2VALUE 2CONSTANT
                         → 2VARIABLE 2OVER 2! 2@ 2/ 2* 2-
                         → 2+ 2R@ 2R> 2>R 2SWAP 2DROP 2DUP
                         →
```

The second example lists every word whose name begins with 2.
