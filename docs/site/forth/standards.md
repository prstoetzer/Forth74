# The standards

Every Forth programmer extends the language, and in the 1970s every Forth
system did too, so that programs moved between systems with difficulty.
The standards are the community's answer: an agreed set of words, with
agreed meanings, that a program can rely on. Forth74 follows the current
one, Forth-2012. This page tells how the standards came about, what each
settled, and how the present one is organised.

## Before the standards

FORTH, Inc.'s systems, polyFORTH and microFORTH, were the first widely
used Forths, from 1973. In 1978 the Forth Interest Group published
fig-Forth, a model system as listings anyone could type in and adapt,
and within a few years it ran on nearly every microprocessor of the day.
fig-Forth became a standard in practice, and much of today's vocabulary,
`DUP`, `OVER`, `DO`, `LOOP`, `CREATE`, `DOES>`, was common to it and to
FORTH, Inc.'s systems before any document said so.

## Forth-77, Forth-79 and Forth-83

Users of Forth meeting at Utrecht in 1977 produced a first standard,
Forth-77, and an interim Forth-78 followed. The Forth Standards Team's
meetings of 1978 and 1979, on Catalina Island, produced Forth-79,
published in 1980, the first standard to be widely implemented.

Forth-83, published in 1983, made changes that broke many programs, for
reasons that have held up since:

- **True is -1.** A true flag became every bit set, -1 rather than 1,
  so that `AND`, `OR` and `XOR` combine flags as they combine bit
  patterns, and a flag can mask a value.
- **Division rounds down.** Forth-83 required *floored* division, the
  quotient rounded towards minus infinity, so that the remainder has the
  sign of the divisor.
- **`PICK` and `ROLL` count from 0**, and `NOT` changed its meaning;
  `'` and the vocabularies changed too.

```session fresh
2 2 = .   2 3 = .        → -1 0
5 2 = 7 AND .  5 5 = 7 AND . → 0 7
```

## ANS Forth, 1994

As 16-bit computers gave way to 32-bit ones, a standard that fixed the
size of a cell at 16 bits, as Forth-83 did, no longer fitted. Technical
Committee X3J14 began work on an American national standard in 1987,
with Elizabeth Rather in the chair, and ANS Forth was approved in 1994 as
ANSI X3.215-1994; ISO adopted it as ISO/IEC 15145:1997. It set the shape
every standard since has kept:

- **A small required core and optional word sets.** Every standard
  system has the Core word set; the others, such as floating point,
  files and locals, are optional, and a system says which it has.
- **Programs that do not depend on the machine.** The size of a cell,
  the byte order and the alignment are left to the system, and a standard
  program uses `CELLS`, `CHARS` and `ALIGNED` rather than assuming them.
- **Implementation-defined options.** Where systems legitimately
  differ, such as whether `/` rounds towards zero or down, the standard
  lets them choose and say so, and supplies words, `SM/REM` and
  `FM/MOD`, that behave the same everywhere.
- **Environmental queries.** `ENVIRONMENT?` lets a program ask what the
  system is like: the largest number, the depth of the stacks, whether
  division is floored.

```session
S" MAX-N" ENVIRONMENT? . . → -1 32767
S" FLOORED" ENVIRONMENT? . . → -1 0
S" RETURN-STACK-CELLS" ENVIRONMENT? . . → -1 128
```

On Forth74 a cell is 16 bits, division is symmetric (not floored), and
the return stack holds 128 cells.

## Forth-2012

The Forth 200x committee, formed after a workshop at the EuroForth
conference of 2004, brought the standard up to date openly: proposals
were posted for discussion, voted on at yearly meetings held with
EuroForth, and folded in. The result, Forth-2012, was published on
10 November 2014. It is compatible with ANS Forth for almost every
program, and it added what systems had come to share:

- **Deferred words**, `DEFER`, `IS`, `ACTION-OF`, `DEFER@` and `DEFER!`,
  and `BUFFER:`, `PARSE-NAME`, `HOLDS` and `S\"`, strings with escapes.
- **Structures**: `BEGIN-STRUCTURE`, `FIELD:`, `CFIELD:`, `+FIELD` and
  `END-STRUCTURE`, and float fields.
- **Locals** written `{: a b | c -- d :}`, with at least sixteen of them.
- **`INCLUDE`, `REQUIRE` and `REQUIRED`** to load files, and `[DEFINED]`
  and `[UNDEFINED]` to test for words, in place of the word-set queries.
- **Floating point** on a stack of its own, required, with `FVALUE`,
  `F>S`, `S>F` and `FTRUNC`.
- **Number prefixes**: `$` for hexadecimal, `#` for decimal and `%` for
  binary whatever `BASE` is, and `'c'` for a character's code.
- **Tools** for the dictionary and the stacks: `SYNONYM`,
  `TRAVERSE-WORDLIST`, `NAME>STRING`, `N>R` and `NR>`.
- **Extended characters**, a new word set for characters of more than
  one byte, as in UTF-8.

It took away the words Forth 94 had marked obsolescent (`#TIB`,
`CONVERT`, `EXPECT`, `QUERY`, `SPAN` and `TIB`), apart from `FORGET`, and
required I/O results to be codes that `THROW` understands.

```session
DEFER ACTION  :NONAME ." deferred" ; IS ACTION  ACTION → deferred
$10 . #10 . %10 . 'Z' .  → 16 10 2 90
S\" say \qhi\q" TYPE      → say "hi"
```

## The word sets

| Word set | What it holds | In Forth74 |
|----------|---------------|------------|
| Core | the stack, arithmetic, memory, definitions, control structures, the interpreter | all, with the extensions |
| Block | storage in blocks of 1024 bytes, from before files | not included |
| Double-Number | double-cell arithmetic and output | all |
| Exception | `CATCH` and `THROW` | all |
| Facility | the keyboard, the display, structures, time | all but `TIME&DATE` and the key constants |
| File-Access | files, by name, a line or a byte at a time | the line-oriented words, `INCLUDE` and `REQUIRE` |
| Floating-Point | floats, their stack and functions | all but the IEEE binary formats |
| Locals | named local values | `{:` and `(LOCAL)` |
| Memory-Allocation | `ALLOCATE`, `FREE`, `RESIZE` | not included |
| Programming-Tools | `.S`, `SEE`, `DUMP`, `WORDS`, conditional compilation | all but `;CODE` and the assembler and editor words |
| Search-Order | several word lists and their order | `FORTH-WORDLIST` only |
| String | `COMPARE`, `SEARCH`, `/STRING` and others | all but `REPLACES`, `SUBSTITUTE` and `UNESCAPE` |
| Extended-Character | characters wider than a byte | not included |

What Forth74 leaves out, it leaves out for the TI-74's sake: blocks,
since the drives hold files; memory allocation and word lists, since
8 KB is well served by the dictionary alone; the binary float formats,
since its floats are decimal; and `TIME&DATE`, since the TI-74 has no
clock of its own (`RTC` reads a drive's clock). [The manual's
appendix](/manual/forth-2012.html) gives every detail, with the
implementation-defined options.

## Writing portable Forth

A program that keeps to the standard runs on any system with the word
sets it uses: say which those are, at the top of the file. Use `CELLS`
and `CHARS` rather than numbers of bytes, `FM/MOD` or `SM/REM` where the
rounding of a division matters, and `[DEFINED]` to supply a word a
system lacks. Remember that a cell may be 16 bits, as on the TI-74, or
64, and test the edges. Gerry Jackson's test suite for Forth-2012 checks
a system against the standard word by word; Forth74 has been tested
with it.

## After 2012

The committee goes on meeting each year with EuroForth, and keeps the
standard and the proposals for its successor at
[forth-standard.org](https://forth-standard.org), where each word's
entry has its rationale, its tests and a reference implementation, and
anyone can comment. Proposals discussed since have included
*recognizers*, which let a program teach the text interpreter new kinds
of literal, and Gforth 1.0, released in October 2026, has them.
