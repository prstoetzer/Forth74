# Writing good Forth

Forth gives a programmer few rules and a great deal of rope. Code that
is easy to read, to test and to change in Forth comes from habits rather
than from anything the language enforces, and the habits are well known:
Leo Brodie's *Thinking Forth* (1984) set most of them down, and they are
much the same in every Forth community since. This page gathers them,
with the mistakes that the habits guard against.

## Short words, well factored

*Factoring* is splitting a job into words, each doing one thing, each
short enough to understand at a glance and test on its own. In Forth it
costs almost nothing, a call through the inner interpreter, and it pays
for itself many times over: short words are reused, their names explain
the code that calls them, and a bug is found by testing words one at a
time. A definition of more than two or three lines is usually a sign
that a word inside it is waiting to be named.

```session fresh
: C>F ( celsius -- fahrenheit ) 9 5 */ 32 + ;
: F>C ( fahrenheit -- celsius ) 32 - 5 9 */ ;
: .TEMP ( celsius -- ) DUP . ." C is " C>F . ." F" ;
100 .TEMP                → 100 C is 212 F
98 F>C .                 → 36
```

Factor out repetition, but also factor out *ideas*: a word named for
what a calculation means makes the code that calls it read like a
description of the problem. That is Moore's problem-oriented language
in practice, and the best Forth programs read that way at the top: a
few words of the application's own, each defined a level below in words
of its own, down to the words of Forth.

## Names

A word's name is its documentation, and Forth's names can use almost
any character, which the community uses to say what a word does:

| Pattern | Meaning | Examples |
|---------|---------|----------|
| `name@` `name!` | fetch, store | `C@`, `F!`, `DEFER@`, `TEMP@` |
| `.name` | show | `.S`, `.TEMP`, `.TIME` |
| `name?` | a flag | `EVEN?`, `KEY?` |
| `a>b` | turn an a into a b | `KM>MI`, `S>D`, `>BODY` |
| `#name` | a count, a number of | `#ROWS`, `#LINES` |
| `+name` | add to | `+!`, `+LOOP`, `+FIELD` |
| `(name)` | the inner part of name, a factor | `(ROTATE)` |
| `[name]` | done at compile time | `[CHAR]`, `[']`, `[IF]` |
| `name,` | compile into the dictionary | `,`, `C,`, `COMPILE,` |
| `-name` | without; a marker to forget with | `-TRAILING`, `-WORK` |
| `2name` `Dname` | for doubles | `2DUP`, `D+` |
| `Fname` | for floats | `F+`, `FDUP`, `FVALUE` |
| `Cname` | for characters, bytes | `C@`, `CHAR`, `CFIELD:` |
| `Uname` | unsigned | `U.`, `U<`, `UM*` |

Choose names for what a word means, not how it works: `CALIBRATE`, not
`SCALE-AND-ADD`. Keep the words of the application in the language of
the application, so that a person who knows the subject, but not Forth,
can follow the top level.

## Stack comments

Every word gets a stack comment, in the notation of the standard: what
it takes, `--`, what it leaves, with the top of the stack on the right.
Other stacks are marked: `( F: r1 r2 -- r3 )` for the float stack,
`( R: x -- )` for the return stack, and `"name"` for a name the word reads
from the input after it. A comment saying what a word is for goes with
it, before or after; a comment saying what each line does is usually a
sign that the line wants to be a word of its own.

```forth
: LOOKUP ( c-addr u -- n true | false )  \ the number a name stands for
```

## Keep the stack shallow

A word should have few items in play: three is comfortable, four is the
most most people can follow, and code full of `ROT`, `PICK` and `ROLL` is
a word asking to be split. When numbers must be kept across a
calculation, put them where they have names: a `VALUE` for a setting the
program changes now and then, a variable, a structure, or locals, which
the standard has had since 1994.

```session
: MIX ( a b c -- a*b+c ) ROT ROT * + ;
2 3 4 MIX .              → 10
: MIX2 {: a b c -- n :} a b * c + ;
2 3 4 MIX2 .             → 10
```

The two words do the same; the second says what it does. Locals cost a
little speed and memory, so the inner loops of a time-critical word on
a small machine may still be better without them.

## Test as you go

Forth's interactivity is the best tool for finding bugs: define a word,
try it with a few values, including the awkward ones, zero, negative
numbers, the largest and smallest, and only then build on it. Tests can
be kept in a file and run again after every change, in the style of John
Hayes's `tester.fr`, which the Forth-2012 test suite uses: `T{` the
words to try `->` the results expected `}T`. Forth74's own tests have a
small tester of that kind:

```session
INCLUDE 100.TESTER
T{ 100 C>F -> 212 }T
T{ -40 C>F -> -40 }T
T{ 0 C>F -> 0 }T         → BAD:T{ 0 C>F -> 0 }T
```

A test that passes shows nothing; one that fails shows its line. (0 °C
is 32 °F, of course: that test is wrong on purpose.)

## Handle errors at the edges

Check what comes in from outside, a number typed, a record read from a
file, a reply from a device, where it comes in, and let the words inside
assume it is right. `THROW` and `CATCH` carry an error back to the place
that can do something about it, cleanly: the stack depth is put back,
and files can be closed on the way. `ABORT"` suits errors that are the
programmer's, not the user's.

## Lay a file out to be reloaded

A source file that starts with a `MARKER`, and removes an older copy of
itself first, can be loaded again and again while it is being worked on,
without filling the dictionary with old versions:

```forth
[DEFINED] -TEMPS [IF] -TEMPS [THEN]  MARKER -TEMPS
\ TEMPS - temperatures in Celsius and Fahrenheit
: C>F ( celsius -- fahrenheit ) 9 5 */ 32 + ;
```

Forth74's libraries and applications all begin this way. Keep each
definition on a line or a few, put related words together, and leave a
blank line between groups.

## The mistakes everybody makes

- **A word that leaves the stack wrong.** One number too many or too few
  breaks every word after it. Test each word with `.S` after it, and
  check that `DEPTH` is what it should be.
- **Arguments in the wrong order.** `10 3 -` is 7, not -7; write the
  stack comment first, and the order follows.
- **Overflow.** A cell on a 16-bit machine stops at 32767: `300 300 *`
  is not 90000. `*/` keeps the product double-length; `M*` and the double
  words go further.
- **Signed against unsigned.** `<` compares signed numbers and `U<`
  unsigned ones; addresses above 32767 are negative as signed numbers.
- **`DO` with no turns to do.** `DO` always goes round once, and with
  the limit equal to the start it goes round 65536 times; `?DO` goes round
  none.
- **Leaving a loop with `EXIT`** without `UNLOOP` first, or leaving
  something on the return stack: the word returns to the wrong place.
- **`'` inside a definition.** `'` reads the next word when the
  definition *runs*; to compile the execution token of a word, use `[']`.
- **Compile-only words at the prompt.** `IF`, `DO` and `BEGIN` make
  sense only inside a definition:

```session
5 IF                     → Compile only
```

- **`BASE` left in `HEX`.** Every number after it is read as hexadecimal,
  and `10` means sixteen. A word that changes `BASE` should put it back,
  even when it fails, as Forth74's applications do with `CATCH`.
- **Float and data stacks crossed.** `3E0 2 +` adds 2 to whatever was on
  the data stack: floats need `F+`, and `S>F` and `F>S` move numbers
  across.

## On a small machine

The TI-74 has 8 KB of memory and a processor of 1985. Keep numbers whole
where you can: Forth74's integers are several times faster than its
floats, and `*/` does most of what fractions are wanted for. Keep the
dictionary lean, since free memory is room for data too, and load only
what a session needs. Where a word must be fast, write it in machine
code: Forth74 has an assembler that runs on the TI-74, and `CODE`
words look to the rest of the program like any other word. [The
assembly language guide](/asm/index.html) shows how.
