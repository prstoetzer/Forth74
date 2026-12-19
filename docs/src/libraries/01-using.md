# Using the libraries {#using-the-libraries}

Forth74's ROM is nearly full: 6 of its 32 768 bytes are left for code
(22 after the image, less the last 16, which stay as on TI's own
cartridges: FFh from BFF0h, room for a date, and the checksum), and
`tests/t_repo.py` checks these figures against the build. Everything this
book describes is therefore written in Forth and loaded from a drive when
it is wanted, so that it costs nothing until then. There are three
folders of it in the repository:

- `lib` holds 35 libraries: words that other programs build on. Strings,
  formatted numbers and input as BASIC has them; arrays of any number of
  dimensions; an algebraic formula evaluator; a source editor for writing
  programs on the TI-74 itself; mathematics, statistics and physical
  constants; sets of numbers, and every grid square in a log; games;
  dates and times, and a real-time clock's; finance and business; files
  checked and backed up, in generations if wanted; and the TMS7000's
  mnemonics and a disassembler, for machine code.
- `apps` holds thirty-eight applications, complete programs built on
  them: `SATTRACK`, a satellite tracker and pass predictor, `SATTIME`,
  which sets its clock from a real-time clock, and `SATKEY`, which keeps
  elements keyed in from GP data for it; `ORBITAL`, what
  a satellite's elements say about its orbit; `EQX`, the equator
  crossings an OSCARLOCATOR is set from; `SKY`, the Sun and the Moon;
  `SOLVER`, numerical mathematics on a typed formula; `SCICALC` and
  `PROGCALC`, a scientific calculator and a programmer's, both in RPN;
  `LOGBOOK`, a station log in ADIF, and `ADIFCHK`, which checks such a
  log; `MINIMUF`, the highest frequency an HF path carries, hour by hour;
  `AGENDA`, appointments by date and time; four for money: `TVMCALC`,
  `CASHCALC`, `BIZCALC` and `LEDGER`; five for health and fitness:
  `FOODLOG`, `EXLOG` and `BODYLOG`, logs of food, exercise and the body's
  measures, `FITCALC`, fitness calculators, and `INTERVAL`, a workout
  timer; `VAULT`, passwords kept enciphered; `DOS`, disk commands and a
  file browser for the drives; `SATQSO`, a game of satellite passes;
  eight that draw on the display: `GRAPH`, graphs of formulas and files,
  `GLYPH`, a character designer, `ORBVIEW`, an orbit drawn, and five
  games, `METEOR`, `POKER`, `BLACKJACK`, `SLOTS` and `YACHT`; `ASM` and
  `MONITOR`, an assembler and a monitor for machine code, and `ASCII`,
  the character table; and two for the TI-99/4A: `TICHAR`, characters
  and sprites, and `TI99REF`, a reference.
- `bench` holds a benchmark suite: the same algorithms in TI-74 BASIC
  and in Forth74, with a tool that times both, so that the two can be
  compared on any TI-74 (chapter \ref{benchmarks}).

Each library and application is described in this book with what it is
for, every word it offers with its stack effect, and sessions typed at
the TI-74. The sessions were run when the book was made, on the
emulated TI-74 the tests use, and what they show is what the cartridge
showed. The tests in `tests/t_libs.py` and `tests/t_apps.py` run every
library and application against results worked out independently, in
Python and from the published examples their methods come from.

## Loading a library

The libraries are plain text files. Copy one onto the drive, a HEXTIr's
SD card for example, under its own name: the file `lib/STRINGS` becomes
`100.STRINGS` to the TI-74. Then load it:

```session fresh
INCLUDE 100.STRINGS
S" HELLO" 2 LEFT$ TYPE   → HE
```

`INCLUDE` compiles the file a line at a time, which takes the TI-74 a
while. Under TI's ROMs in the emulator, `STRINGS` loads in 6 seconds,
`FINANCE` in 7, `EDITOR` in 11, `SKY` in 17 and `SATTRACK` in 37; a
TI-74 reads the cartridge's ROM more slowly, and code in the cartridge
took about 5.3 times as long on the first one timed (chapter
\ref{benchmarks}), so expect several times these figures, and the drive
adds its own time. Once the libraries a
program needs are loaded, `SAVE 100.WORK` writes the whole dictionary to
the drive, and `OLD 100.WORK` brings it back much faster the next time:
6 seconds for the dictionary that `SATTRACK` makes, against 37 to
compile it.
The words also stay in the TI-74's memory when it is switched off, and
when Forth is left with `BYE`, until BASIC is used.

Some libraries need another to be loaded first, and say so if it is
not: `FORMAT` needs `STRINGS`, `GAMES` needs `RANDOM`, `BONDS` needs
`DATES`, `GRIDSET` needs `BITSET`, `CANVAS` needs `LCD`, `ROTATE` needs
`VERIFY` and `DISASM` needs `OPCODES`. The
applications name the libraries they need at their start:

| Application | Load first |
|-------------|------------|
| `SATTRACK`, `SATKEY`, `ORBITAL`, `EQX`, `SKY`, `LOGBOOK`, `ADIFCHK`, `MINIMUF`, `AGENDA`, `DOS`, `SATQSO` | nothing |
| `SCICALC`, `PROGCALC`, `FOODLOG`, `EXLOG`, `BODYLOG`, `FITCALC`, `INTERVAL`, `VAULT`, `ASCII`, `TICHAR`, `TI99REF` | nothing |
| `SATTIME` | `SATTRACK` or `EQX` |
| `SOLVER` | `FORMULA` |
| `TVMCALC` | `FINANCE`, `BUSINESS` |
| `CASHCALC` | `CASHFLOW`, `BUSINESS` |
| `BIZCALC` | `BUSINESS`, `DATES` |
| `LEDGER` | `BUSINESS` |
| `GRAPH` | `FORMULA`, `LCD`, `CANVAS` |
| `ORBVIEW` | `LCD`, `CANVAS` |
| `GLYPH` | `LCD` |
| `METEOR`, `SLOTS`, `YACHT` | `LCD`, `RANDOM` |
| `POKER`, `BLACKJACK` | `LCD`, `RANDOM`, `GAMES` |
| `ASM` | `OPCODES` |
| `MONITOR` | `OPCODES`, `DISASM` |

`LOGBOOK` and `AGENDA` also take the date and time from `RTC`'s clock
when `RTC` is loaded before them, and back their files up when `VERIFY`
is, in generations when `ROTATE` is too; `FOODLOG`, `EXLOG` and
`BODYLOG` take the date from `RTC` in the same way.

## Room in the dictionary

A cold Forth74 has 6110 bytes free for new words. This table shows how
much each library takes, measured on the cartridge (`tools/sizes.py`
measures them all and writes the figures into this book, the examples
book and the README; the tests check that they still hold):

| Library | Bytes | Library | Bytes | Library | Bytes |
|----------|------:|----------|------:|----------|------:|
| `ARRAYS` | 914 | `EDITOR` | 3688 | `PROB` | 1196 |
| `BASES` | 590 | `FINANCE` | 1535 | `RANDOM` | 383 |
| `BIGINT` | 1230 | `FIT` | 1210 | `ROTATE` | 699 |
| `BITSET` | 263 | `FORMAT` | 627 | `RTC` | 1344 |
| `BONDS` | 1740 | `FORMULA` | 1699 | `SORT` | 537 |
| `BUSINESS` | 1001 | `GAMES` | 533 | `STRINGS` | 1148 |
| `CANVAS` | 705 | `GRIDSET` | 5021 | `TABLE` | 561 |
| `CASHFLOW` | 1859 | `INPUT` | 1825 | `TEXT` | 429 |
| `CONST` | 441 | `LCD` | 670 | `TIME` | 421 |
| `CSV` | 931 | `ODE` | 724 | `VECTOR` | 721 |
| `DATES` | 1010 | `OPCODES` | 393 | `VERIFY` | 1089 |
| `DISASM` | 1964 | `POLY` | 1244 |  |  |

and how much each application takes with the libraries it needs, and
what is left for the user's own words:

| Application | Bytes | With | Free after |
|-------------|------:|------|-----------:|
| `SATTRACK` | 6070 |  | 40 |
| `SATTIME` | 0 | `SATTRACK` | 40 |
| `SATKEY` | 4932 |  | 1178 |
| `ORBITAL` | 3633 |  | 2477 |
| `EQX` | 3524 |  | 2586 |
| `SKY` | 3995 |  | 2115 |
| `LOGBOOK` | 3103 |  | 3007 |
| `ADIFCHK` | 2187 |  | 3923 |
| `MINIMUF` | 4409 |  | 1701 |
| `AGENDA` | 3184 |  | 2926 |
| `SOLVER` | 2649 | `FORMULA` | 1762 |
| `SCICALC` | 5906 |  | 204 |
| `PROGCALC` | 5446 |  | 664 |
| `TVMCALC` | 1393 | `FINANCE`, `BUSINESS` | 2181 |
| `CASHCALC` | 2139 | `CASHFLOW`, `BUSINESS` | 1111 |
| `BIZCALC` | 1688 | `BUSINESS`, `DATES` | 2411 |
| `LEDGER` | 2579 | `BUSINESS` | 2530 |
| `FOODLOG` | 3149 |  | 2961 |
| `EXLOG` | 3609 |  | 2501 |
| `BODYLOG` | 3436 |  | 2674 |
| `FITCALC` | 3643 |  | 2467 |
| `INTERVAL` | 2011 |  | 4099 |
| `VAULT` | 5520 |  | 590 |
| `DOS` | 5489 |  | 621 |
| `BLACKJACK` | 1590 | `LCD`, `RANDOM`, `GAMES` | 2941 |
| `GLYPH` | 1894 | `LCD` | 3546 |
| `GRAPH` | 2947 | `FORMULA`, `LCD`, `CANVAS` | 89 |
| `METEOR` | 1036 | `LCD`, `RANDOM` | 4021 |
| `POKER` | 1872 | `LCD`, `RANDOM`, `GAMES` | 2659 |
| `SATQSO` | 1531 |  | 4579 |
| `SLOTS` | 920 | `LCD`, `RANDOM` | 4137 |
| `YACHT` | 1704 | `LCD`, `RANDOM` | 3353 |
| `ORBVIEW` | 4518 | `LCD`, `CANVAS` | 217 |
| `ASM` | 5172 | `OPCODES` | 545 |
| `MONITOR` | 1107 | `OPCODES`, `DISASM` | 2646 |
| `ASCII` | 1217 |  | 4893 |
| `TICHAR` | 3035 |  | 3075 |
| `TI99REF` | 3017 |  | 3093 |

Several libraries fit at once. A marker set first makes it easy to take
them away again: `MARKER -LIBS` before the `INCLUDE`s, and `-LIBS` later
forgets everything defined since. The applications set a marker of their
own (`-TVM`, `-SOLVER` and so on), so that loading one again replaces it
rather than adding a second copy. `COLD` empties the dictionary.

## Capitals and small letters {#lib-case}

The TI-74 types small letters unless SHIFT is held or UCL is on, so
wherever a person types to the libraries and applications, a letter
counts the same in either case:

- Every application's menu takes its letter as a capital or a small
  letter, and so does every Y/N question and every game: `Q` and `q`
  both leave.
- Text typed to find something matches whatever its case. `LOAD` in
  `SATTRACK`, and `ORBITAL`, find `ISS` from `iss` and `Taurus 1` from
  `TAURUS`, and show the names in capitals; in `SATTRACK`'s `PASSES`, T
  or t shows a table. `LEDGER`'s F finds `Flat` from `flat`, and
  `LOGBOOK`'s D finds a call however the log has it.
- `LEDGER` counts `Food`, `FOOD` and `food` as one category, shown as it
  was first written.
- `LOGBOOK` puts calls, grids, bands and modes into capitals as they are
  typed, and reads tags and calls in either case, as `ADIFCHK` does.
- `ASM` takes mnemonics, registers, labels and hexadecimal numbers in
  either case, and keeps the case of text in quotes; `MONITOR` takes
  hexadecimal digits either way.
- `FORMULA`, and so `SOLVER` and `GRAPH`, finds functions and values as
  Forth finds words, so `sin(x)` is `SIN(X)`; there and in `INPUT`, `e`
  or `E` starts an exponent.
- Locators can be typed `FM18lv` or `fm18LV`, in `GRID` (`SATTRACK` and
  `SKY`) and in `GRIDSET`.
- `DOS` takes names and paths in either case, as the drives do. Only a
  pattern for `DIR` on a HEXTIr must match the case of the names it is
  to find, as the HEXTIr compares patterns letter for letter.

What keeps its case is text, as in Forth itself: `STRINGS` compares
letter for letter (`UCASE$` puts a copy into capitals first), `CSV`
keeps its fields and `EDITOR` its lines as typed, the notes of `LOGBOOK`
and `LEDGER` keep theirs, and `AGENDA` keeps each appointment as typed,
sorting those at the same time capitals first. The reference manual's
appendix lists what counts for the system as a whole.

## How the words are described

Each library has a table of the words it offers. The stack effect comes
first, as in the reference manual: `( n -- )` for the data stack, `( F:
r -- )` for the float stack, and both when a word uses both. Strings are
c-addr u pairs, as everywhere in Forth74; floats are typed with an `E`,
as `2.5E0` or `1E`. A name in quotes, as `"name"`, is a word the word
takes from the input after it.

Words that a library uses only for itself are left out of the tables.
Their names are in parentheses, as `(K)`, or they are documented in the
source, at the start of each file, which also shows an example of use.

The libraries keep to the names BASIC uses where there is one: `LEFT$`,
`SEG$`, `POS`, `VAL`, `STR$`, `RND`, `RANDOMIZE`, `INPUT$` and `USING`
do what BASIC's statements and functions of those names do, in Forth's
way: their arguments on the stack before them.
