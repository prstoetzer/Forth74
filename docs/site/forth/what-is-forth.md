# What Forth is

Most programming languages are a notation: you write a program, and
another program, a compiler or an interpreter, turns it into something
the computer runs. Forth is a notation and the program that runs it,
together and small enough to understand whole. You type to it, and it
answers at once; you teach it new words, and they become part of it,
used in exactly the same way as the words it came with. A Forth program
is not so much written as grown, a word at a time, each one tried as
soon as it is made.

## You talk to it

Forth is *interactive*. It reads a line, does what the line says, and
waits for the next. There is no separate step of compiling, linking and
loading: a calculation is typed and answered, a definition is typed and
compiled, the new word is typed and run.

```session fresh
6 7 * .                  → 42
: DOUBLE ( n -- 2n ) 2 * ;
21 DOUBLE .              → 42
: QUAD ( n -- 4n ) DOUBLE DOUBLE ;
5 QUAD .                 → 20
```

That makes Forth a fine tool for finding things out. A programmer
bringing up a new piece of hardware can poke at it from the keyboard,
read back what it does, and build the driver from words already tested
one by one; it is the reason Forth was put into the start-up firmware of
computers, and into instruments on spacecraft, where the engineers
wanted to talk to the hardware directly.

## Everything is a word

Forth's vocabulary is a *dictionary* of named *words*. `+` is a word,
and so are `.`, `DUP`, `IF`, `:` and even the comment word `(`. The
interpreter does very little: it takes the next word from the line, looks
it up in the dictionary and runs it, or, if it is not there, tries to
read it as a number and puts the number on the stack. Anything else is
an error:

```session
2 3 + .                  → 5
HELLO                    → HELLO ?
```

Words are separated by spaces, and almost any characters can make one:
`2*`, `?DUP`, `>R`, `S"` and `C@` are all words of the standard, and a
program can define `KM>MILES` or `.TIME` just as well. A new word is
made with `:`, which takes a name and compiles the words after it until
`;`. The new word goes into the dictionary beside the old ones, and from
then on the language has it.

## The stack

Words pass numbers to one another on a *stack*, a pile where the last
number put on is the first taken off. A number typed goes on top; `+`
takes the top two and puts their sum in their place; `.` takes the top
number and shows it. So `2 3 +` is written with the operator after its
operands, *postfix*, as on Hewlett-Packard's calculators:

```session
2 3 4 .S                 → <3> 2 3 4
* .S                     → <2> 2 12
+ .                      → 14
```

Postfix needs no brackets and no rules of precedence, since the order of
the words is the order of the work: `(2 + 3) × 4` is `2 3 + 4 *`, and
`2 + 3 × 4` is `2 3 4 * +`. It also means that a word needs no
declared parameters. It takes what it needs from the stack and leaves
its results there, so words join up like pipes, and a definition is
little more than the list of words it is made of. A *stack comment*
records what a word takes and leaves, before and after the `--`:

```session
: SQUARE ( n -- n*n ) DUP * ;
: HYPOT2 ( a b -- a*a+b*b ) SQUARE SWAP SQUARE + ;
3 4 HYPOT2 .             → 25
```

A second stack, the *return stack*, holds the places to go back to when
each word finishes, and lends itself to programs as a place to set a
number aside for a moment. Floating-point numbers usually have a stack
of their own as well.

## It compiles as you type

A colon definition is not kept as text to be interpreted each time it
runs. `:` *compiles* it: each word after the name is looked up once, and
what is stored is a list of the words to run, so running it means only
going down the list. This *threaded code* is compact, often more compact
than machine code, and fast, several times faster than an interpreted
BASIC. Words that need the speed can be written in the machine's own
code, and look to the rest of the program like any other word.

The compiler is not a separate program but a state of the interpreter.
While it compiles, most words are compiled rather than run; a few, the
*immediate* words, run even then, and they are the compiler. `IF`,
`THEN`, `DO` and `LOOP` are immediate words that lay down the branches
and loops of the definition they appear in:

```session
: .SIGN ( n -- ) DUP 0< IF DROP ." negative" EXIT THEN
   0> IF ." positive" ELSE ." zero" THEN ;
-5 .SIGN                 → negative
0 .SIGN                  → zero
7 .SIGN                  → positive
```

## A language you can extend

Since the compiler is made of words, a program can add to it. A new
control structure is a new immediate word; a new kind of data is a new
*defining word*, made with `CREATE` and `DOES>`, which makes words of its
own kind:

```session
: COUNTER ( "name" -- ) CREATE 0 , DOES> 1 OVER +! @ ;
COUNTER CLICKS
CLICKS . CLICKS . CLICKS . → 1 2 3
```

`COUNTER` is a word that makes counters: each one made with it keeps a
number of its own and counts up each time it runs. Arrays with bounds
checks, structures, state machines, assemblers and whole languages for a
particular job are built this way. Moore's own name for the idea, in his
book of about 1970, was a *problem-oriented language*: rather than write
a program in a general language, extend the language until the program
is one word in it.

## Small, and close to the machine

A whole Forth, interpreter, compiler, and the words to edit and load
programs, fits in a few kilobytes; Forth74 fits in 32 KB with sixteen-
digit floating point, files and an assembler among its 372 words. A Forth
is usually written mostly in Forth, on a small core of machine-code
words, so it can be moved to a new processor quickly. Forth gives the
program the machine's memory as a range of addresses to read and write,
with no protection and no types: a number on the stack is whatever the
next word takes it to be.

```session
HEX 41 EMIT 42 EMIT DECIMAL → AB
```

## What it is good at, and what it is not

Forth's strengths come from its size and its directness. It runs where
nothing else fits, on small processors and old computers; it lets a
programmer talk to hardware interactively; it compiles in an instant;
and a Forth programmer can understand, and change, the whole system
beneath the program. It has run telescopes, factory machines, an
airport, couriers' hand-held computers, the firmware of Sun workstations
and of Macintoshes, and instruments on dozens of spacecraft.

Its weaknesses come from the same places. Keeping track of the stack is
the programmer's job, and a word that leaves one number too many or too
few breaks everything after it; nothing checks types, so a mistake can
crash the machine; code full of `SWAP ROT OVER` is hard to read; and
since every programmer extends the language, every program speaks a
dialect of its own. There are fewer libraries, fewer books and fewer
Forth programmers than for the languages most people use. Forth repays
the discipline of short, well-named words with a clear stack, and
punishes the lack of it: [writing good Forth](/forth/style.html) is
about that discipline.

## The idea behind it

Moore's book on the subject, *Programming a Problem-Oriented Language*,
written about 1970, states one Basic Principle: keep it simple. Every
feature added to a program multiplies its complexity, so add nothing
until it is needed, which his corollary puts as *do not speculate*; and
write your own words for your own problem rather than adopt a general
solution to a larger one, *do it yourself*. Forth is that principle
applied to a language: a small kernel, a dictionary you extend, and no
more machinery than the job needs. [Thinking
Forth](https://thinking-forth.sourceforge.net), Leo Brodie's book of
1984, is the classic account of programming in that spirit, and much of
it applies in any language.
