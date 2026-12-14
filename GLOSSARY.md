# Forth74 glossary (372 words)

Stack effects use the usual notation: `n` signed cell, `u` unsigned cell,
`d`/`ud` double cell (two cells, high cell on top), `c` character, `addr`
address, `c-addr u` string, `xt` execution token, `nt` name token, `flag`
(0 false, -1 true), `ior` I/O result (0 = ok), `r` floating-point number.
Effects on the floating-point stack are written `F: before -- after`.
**I** marks immediate words; **C** marks words that may only be used
inside a definition.

## Stack

| Word | Stack | |
|------|-------|---|
| `DUP` | x -- x x | |
| `DROP` | x -- | |
| `SWAP` | a b -- b a | |
| `OVER` | a b -- a b a | |
| `ROT` | a b c -- b c a | |
| `-ROT` | a b c -- c a b | |
| `NIP` | a b -- b | |
| `TUCK` | a b -- b a b | |
| `?DUP` | x -- x x \| 0 | duplicate if non-zero |
| `PICK` | xu..x0 u -- xu..x0 xu | |
| `ROLL` | xu..x0 u -- xu-1..x0 xu | |
| `DEPTH` | -- n | items on the data stack |
| `2DUP` `2DROP` `2SWAP` `2OVER` | | cell-pair versions |
| `2ROT` | x1 x2 x3 x4 x5 x6 -- x3 x4 x5 x6 x1 x2 | |
| `>R` `R>` `R@` | | to, from, copy from the return stack |
| `2>R` `2R>` `2R@` | | cell-pair versions |
| `N>R` `NR>` | i*x n -- , -- i*x n | n cells (and n) to and from the return stack |
| `SP@` `SP!` `RP@` `RP!` | | stack pointers (`SP!` makes the cell at addr the top) |
| `S0` `R0` | -- addr | stack bases |

## Arithmetic and logic

| Word | Stack | |
|------|-------|---|
| `+` `-` `*` | n1 n2 -- n3 | |
| `/` `MOD` `/MOD` | n1 n2 -- quot \| rem \| rem quot | symmetric (toward zero) |
| `*/` `*/MOD` | n1 n2 n3 -- quot \| rem quot | 32-bit intermediate n1*n2 |
| `UM*` | u1 u2 -- ud | |
| `M*` | n1 n2 -- d | |
| `M*/` | d1 n1 +n2 -- d2 | 48-bit intermediate d1*n1; toward zero |
| `UM/MOD` | ud u -- urem uquot | `Out of range` if the quotient overflows |
| `SM/REM` `FM/MOD` | d n -- rem quot | symmetric / floored |
| `NEGATE` `ABS` | n -- n' | |
| `MIN` `MAX` | n1 n2 -- n3 | |
| `1+` `1-` `2+` `2-` `2*` | n -- n' | |
| `2/` | n -- n' | arithmetic shift |
| `U2/` | u -- u' | logical shift |
| `LSHIFT` `RSHIFT` | x u -- x' | 0 for u >= 16 |
| `AND` `OR` `XOR` `INVERT` | | bitwise |
| `WITHIN` | n lo hi -- flag | lo <= n < hi |
| `S>D` `D>S` | n -- d, d -- n | |
| `D+` `D-` `DNEGATE` `DABS` `D2*` `D2/` `M+` | | doubles |
| `D0=` `D0<` `D=` `D<` `DU<` `DMAX` `DMIN` | | doubles |

## Comparison

`=` `<>` `<` `>` `U<` `U>` ( n1 n2 -- flag ),  `0=` `0<>` `0<` `0>`
( n -- flag ),  `TRUE` `FALSE` ( -- flag ).

## Memory

| Word | Stack | |
|------|-------|---|
| `@` `!` | addr -- x, x addr -- | |
| `C@` `C!` | | bytes |
| `+!` | n addr -- | |
| `2@` `2!` | | x2 at addr, x1 at addr+2 |
| `FILL` | addr u c -- | |
| `ERASE` `BLANK` | addr u -- | fill with 0 / space |
| `CMOVE` `CMOVE>` `MOVE` | src dst u -- | forward, backward, overlap-safe |
| `HERE` | -- addr | next free dictionary byte |
| `ALLOT` | n -- | reserve n bytes (`Dictionary full` past the top) |
| `,` `C,` `COMPILE,` | x -- | append to the dictionary |
| `UNUSED` | -- u | free dictionary bytes |
| `CELLS` `CELL+` `CHARS` `CHAR+` `ALIGN` `ALIGNED` | | cells are 2 bytes; no alignment needed |
| `PAD` | -- addr | 84-byte scratch area |
| `P@` | port -- byte | read peripheral file register Pn (0100h+n) |
| `P!` | byte port -- | write Pn |

## Strings and text

| Word | Stack | |
|------|-------|---|
| `COUNT` | c-addr -- addr u | |
| `TYPE` | c-addr u -- | |
| `COMPARE` | c-addr1 u1 c-addr2 u2 -- n | -1, 0, 1 |
| `SEARCH` | c-addr1 u1 c-addr2 u2 -- c-addr3 u3 flag | |
| `/STRING` | c-addr u n -- c-addr' u' | |
| `-TRAILING` | c-addr u -- c-addr u' | |
| `S" text"` | -- c-addr u | **I**; two buffers in turn when interpreting |
| `S\" text"` | -- c-addr u | **I**; with escapes `\a \b \e \f \l \m \n \q \r \t \v \z \" \\ \xhh` (`\n` is LF, `\m` CR LF) |
| `C" text"` | -- c-addr | **I C** |
| `SLITERAL` | c-addr u -- | **I C** |
| `." text"` | -- | **I C** |
| `.( text)` | -- | **I** |
| `CHAR` `[CHAR]` | -- c | **[CHAR] is I C** |
| `BL` | -- 32 | |
| `PARSE` | c -- c-addr u | |
| `PARSE-NAME` | -- c-addr u | |
| `WORD` | c -- c-addr | counted string |
| `>NUMBER` | ud c-addr u -- ud' c-addr' u' | |
| `NUMBER?` | c-addr u -- n 1 \| d 2 \| 0 | prefixes `$ # %`, sign, `'c'`, trailing `.` |

## Display and keyboard

| Word | Stack | |
|------|-------|---|
| `EMIT` | c -- | |
| `CR` | -- | end the display line (holds it for DWELL); no effect on an empty line |
| `SPACE` `SPACES` | -- , n -- | |
| `PAGE` | -- | clear the display |
| `AT-XY` | col row -- | the TI-74 has one row; col 0-30 |
| `KEY` | -- c | wait for a key; TI-74 key codes |
| `KEY?` | -- flag | a key is waiting |
| `EKEY` `EKEY?` | -- x, -- flag | the same as `KEY` and `KEY?` |
| `EKEY>CHAR` | x -- c true \| x false | codes below 128 are characters |
| `EKEY>FKEY` | x -- x flag | codes 128 and up are the special keys (OFF E6h, BREAK E7h, arrows and editing keys) |
| `EMIT?` | -- flag | always true |
| `ACCEPT` | c-addr +n -- +n2 | read a line with the OS line editor |
| `DWELL` | -- addr | end-of-line hold in key polls: 400 ≈ 1 s, 0 none, -1 wait for a key |
| `MS` | u -- | wait about u milliseconds |

## Number output

`.` ( n -- ),  `U.` ( u -- ),  `.R` ( n w -- ),  `U.R` ( u w -- ),
`D.` ( d -- ),  `D.R` ( d w -- ),  `UD.` ( ud -- ),  `?` ( addr -- ),
`<#` `#` `#S` `HOLD` `HOLDS` `SIGN` `#>` (pictured output), `BASE`,
`DECIMAL`, `HEX`.  Numbers are kept whole on the 31-column display.
Floating-point output is under *Floating point*.

## Defining words

| Word | Stack | |
|------|-------|---|
| `: name` ... `;` | | `;` is **I C** |
| `:NONAME` ... `;` | -- xt | |
| `CREATE name` | -- | name pushes its body address |
| `DOES>` | | **I C** |
| `VARIABLE name` `2VARIABLE name` | | |
| `CONSTANT name` `2CONSTANT name` | x -- , x1 x2 -- | |
| `VALUE name` `2VALUE name` | x -- , x1 x2 -- | change with `TO name` (**I**), which also sets `FVALUE`s and locals |
| `BUFFER: name` | u -- | |
| `DEFER name` | | set with `IS name` (**I**); `DEFER!` `DEFER@` `ACTION-OF` |
| `SYNONYM new old` | | new is another name for old (immediate if old is) |
| `MARKER name` | | running name forgets everything from name on |
| `FORGET name` | | forget name and every later word (RAM words only) |
| `IMMEDIATE` | | make the newest word immediate |
| `>BODY` | xt -- addr | |
| `LATEST` | -- addr | link field of the newest word |
| `DP` `DP0` | -- addr | HERE's variable; start of the user dictionary |
| `CODE name` ... `END-CODE` | | a machine-code word: lay the bytes down with `C,` and `,` and end with `NEXT,` (or a jump of your own) |
| `NEXT,` | -- | compile `BR` to the inner interpreter |

In a `CODE` word the top of the data stack is in r10:r11 (high byte
first) and r8:r9 points to the second item; keep r4–r9 and r12–r13 as they
are, and use r14–r27 freely. `MCALL` (under *System*) is the other way to
run machine code.

## Structures

| Word | Stack | |
|------|-------|---|
| `BEGIN-STRUCTURE name` | -- addr 0 | name later pushes the structure's size |
| `END-STRUCTURE` | addr n -- | |
| `+FIELD name` | n1 n2 -- n3 | a field of n2 bytes at offset n1; name is ( addr -- addr+n1 ) |
| `FIELD:` `CFIELD:` `FFIELD:` | n1 -- n2 | a cell (2 bytes), a character, a float (10 bytes) |

```
BEGIN-STRUCTURE SAT  FIELD: SAT.ID  FFIELD: SAT.FREQ  END-STRUCTURE
CREATE AO7 SAT ALLOT   7 AO7 SAT.ID !   145.9775E6 AO7 SAT.FREQ F!
```

## Compiler

`[` (**I**), `]`, `STATE`, `LITERAL` `2LITERAL` (**I C**), `'` ( -- xt ),
`[']` (**I C**), `POSTPONE name` (**I C**), `[COMPILE] name` (**I C**),
`RECURSE` (**I C**), `COMPILE,`, `EXECUTE` ( xt -- ),
`FIND` ( c-addr -- c-addr 0 | xt ±1 ). The control-flow stack is the data
stack, one cell an entry: `CS-PICK` ( u -- ), `CS-ROLL` ( u -- ).

Conditional compiling (all **I**; `[IF]` skipping may run over several
lines of a file): `[IF]` ( flag -- ), `[ELSE]`, `[THEN]`,
`[DEFINED] name` ( -- flag ), `[UNDEFINED] name` ( -- flag ).

## Control flow (all **I C**)

`IF` `ELSE` `THEN` `AHEAD`, `BEGIN` `UNTIL` `AGAIN` `WHILE` `REPEAT`,
`DO` `?DO` `LOOP` `+LOOP` with `I` `J` `LEAVE` `UNLOOP` (these four are
ordinary words), `CASE` `OF` `ENDOF` `ENDCASE`, `EXIT`.

## Locals

```
: HYPOT {: a b | s -- c :}  a a *  b b *  + TO s  ... ;
```

`{:` (**I C**) declares the locals of the definition being compiled. The
names before `|` take their values from the data stack (the last name from
the top), the names after it start undefined, and anything from `--` to
`:}` is a comment. Inside the definition a local's name pushes its value
and `TO name` stores into it. The locals live in a frame on the return
stack that `;`, `EXIT` and `DOES>` take away again, and they can be used
inside `DO` loops. A definition can have 16 locals; their names share 72
bytes (each takes its length + 2), and running out gives
`Unsupported`. `(LOCAL)` ( c-addr u -- ) is the standard building block
underneath.

## Floating point

Floats are decimal, like the TI-74's own BASIC: 16 significant digits and
exponents from −128 to +126 (1E-128 to 9.999999999999999E126), 10 bytes in
memory, on a separate floating-point stack of 16 entries. `F+` `F-` `F*`
`F/` `FSQRT` and the conversions round correctly (to nearest, ties to
even). A result smaller than 1E-128 becomes 0, a larger one than the range
gives `Float out of range`. There is no −0, infinity or NaN.

A number with an `E` is a float when `BASE` is decimal: `1E0`, `1.5E3`,
`-2.5e-3`, `6E` (the exponent's digits may be left out). Without an `E`,
`100000.` (a point at the end) is a double-cell integer, as in standard
Forth, and `1.5` is not a number.

| Word | Stack | |
|------|-------|---|
| `FDROP` `FDUP` `FSWAP` `FOVER` `FROT` | F: | |
| `FPICK` | u -- ; F: ru..r0 -- ru..r0 ru | |
| `FDEPTH` | -- +n | floats on the float stack |
| `F@` `F!` | f-addr -- ; F: -- r, f-addr -- ; F: r -- | |
| `FLOATS` `FLOAT+` | n -- 10n, f-addr -- f-addr+10 | |
| `FALIGN` `FALIGNED` | | no alignment needed |
| `FVARIABLE name` | -- | |
| `FCONSTANT name` | F: r -- | |
| `FVALUE name` | F: r -- | change with `TO name` |
| `FLITERAL` | F: r -- | **I C** |
| `F+` `F-` `F*` `F/` | F: r1 r2 -- r3 | `F/` by 0 gives `Float divide by 0` |
| `FNEGATE` `FABS` | F: r -- r' | |
| `FMAX` `FMIN` | F: r1 r2 -- r3 | |
| `FSQRT` | F: r -- r' | |
| `FLOOR` `FROUND` `FTRUNC` | F: r -- r' | down; to nearest, ties to even; toward zero |
| `F0=` `F0<` `F0>` | -- flag ; F: r -- | |
| `F=` `F<` `F>` | -- flag ; F: r1 r2 -- | |
| `F~` | -- flag ; F: r1 r2 r3 -- | r3 > 0: \|r1−r2\| < r3; r3 = 0: equal; r3 < 0: \|r1−r2\| < \|r3\|(\|r1\|+\|r2\|) |
| `D>F` `S>F` | d -- , n -- ; F: -- r | |
| `F>D` `F>S` | -- d, -- n ; F: r -- | toward zero; `Out of range` if it does not fit |
| `>FLOAT` | c-addr u -- flag ; F: -- r \| | standard syntax: `1.5`, `-.5e-2`, `1E3`, `2D`, blanks for 0 |
| `REPRESENT` | c-addr u -- n flag1 flag2 ; F: r -- | u digits, rounded; exponent; negative; valid |
| `F.` | F: r -- | `123.45`; plain from 0.0001 up to `PRECISION` integer digits, otherwise like `FS.` |
| `FS.` | F: r -- | scientific: `1.2345E2` |
| `FE.` | F: r -- | engineering, the exponent a multiple of 3: `123.45E0` |
| `F.S` | -- | show the float stack |
| `PRECISION` `SET-PRECISION` | -- u, u -- | digits shown by `F.` `FS.` `FE.`: 1-16, default 10; kept with the dictionary |
| `PI` | F: -- r | 3.141592653589793 |

Output drops trailing zeros (`1E0 F.` shows `1.`) and keeps numbers whole
on the display.

Elementary functions, all ( F: r1 -- r2 ) unless shown. They are good to a
few units in the 16th digit (the README has the figures). An argument
outside a function's domain gives `Bad float argument`, a result beyond
the range `Float out of range`.

| Word | Stack | |
|------|-------|---|
| `FSIN` `FCOS` `FTAN` | | radians, any size (big arguments are reduced exactly) |
| `FSINCOS` | F: r1 -- r2 r3 | sine and cosine |
| `FASIN` `FACOS` | | \|r1\| <= 1 |
| `FATAN` | | |
| `FATAN2` | F: y x -- r | the angle of (x, y), −π to π; 0 for (0, 0) |
| `FSINH` `FCOSH` `FTANH` | | |
| `FASINH` `FACOSH` `FATANH` | | `FACOSH` r1 >= 1, `FATANH` \|r1\| < 1 |
| `FEXP` `FEXPM1` | | e^r1, e^r1 − 1 (accurate for small r1) |
| `FALOG` | | 10^r1 |
| `FLN` `FLOG` | | natural and common logarithms, r1 > 0 |
| `FLNP1` | | ln(1 + r1), accurate for small r1; r1 > −1 |
| `F**` | F: r1 r2 -- r3 | r1^r2; whole powers up to 1024 by multiplying; r1 < 0 only with a whole r2 |

## Exceptions

`CATCH` ( xt -- n ), `THROW` ( n -- ), `ABORT`, `ABORT" text"` (**I C**).
`CATCH` keeps the data, return, float and locals stacks in step.

Codes shown as text (any other shows as `Error n`):

| Code | Meaning |
|------|---------|
| -1 | ABORT (silent) |
| -2 | ABORT" |
| -3 | Stack full |
| -4 | Stack empty |
| -5 | Return stack full |
| -6 | Return stack empty |
| -8 | Dictionary full |
| -10 | Divide by zero |
| -11 | Out of range |
| -13 | name ? (unknown word) |
| -14 | Compile only |
| -15 | Can't FORGET that |
| -16 | Name expected |
| -19 | Name too long |
| -21 | Unsupported (nested INCLUDE, too many locals) |
| -22 | Control mismatch |
| -24 | Bad number |
| -28 | BREAK |
| -37 | I/O error |
| -38 | File not found |
| -39 | End of file |
| -42 | Float divide by 0 |
| -43 | Float out of range |
| -44 | Float stack full |
| -45 | Float stack empty |
| -46 | Bad float argument |
| -258 | File already open |
| -300 | Bad image (OLD) |
| -512 - s | I/O error s (device status s) |

## Input and the interpreter

`SOURCE` ( -- c-addr u ), `>IN`, `SOURCE-ID`, `REFILL` ( -- flag ),
`EVALUATE` ( c-addr u -- ), `INTERPRET`, `QUIT`, `TIB`,
`\` (comment to the end of the line), `(` (comment to `)`; in a file it
may run over several lines). `SAVE-INPUT` ( -- x1 x2 x3 x4 4 ) and
`RESTORE-INPUT` ( x1 x2 x3 x4 4 -- flag ) go back to a position on the
same input line; for another line `RESTORE-INPUT` returns true (failed).

## Files and DockBus devices (one open at a time)

| Word | Stack | |
|------|-------|---|
| `INCLUDE name` | -- | interpret a source file |
| `INCLUDED` | c-addr u -- | |
| `REQUIRE name` | -- | `INCLUDE` the file unless it has been included already (an `INCLUDE` that stopped with an error does not count) |
| `REQUIRED` | c-addr u -- | |
| `OPEN-FILE` | c-addr u fam -- fileid ior | open the spec `dev.options` (or just `dev`) |
| `CREATE-FILE` | c-addr u fam -- fileid ior | `OPEN-FILE` for output |
| `R/O` `W/O` `R/W` | -- fam | input, output, update (read and write); a fam of 3 appends |
| `BIN` | fam -- fam | accepted; files are always records of text |
| `CLOSE-FILE` | fileid -- ior | |
| `READ-LINE` | c-addr u1 fileid -- u2 flag ior | one record; flag false at end of file; a record longer than u1 comes in pieces, and u2 = u1 means the line goes on, so a buffer of 129 takes every record whole; a port with nothing to send gives an empty line |
| `WRITE-LINE` | c-addr u fileid -- ior | one record, at most 128 characters (more: -520, nothing written); -37 and nothing written while part of a record waits for `READ-LINE` |
| `DOCKBUS` | c-addr u cmd fileid -- ior | send DockBus command cmd to the open device, with the u bytes at c-addr (at most 128, or -520) as data; drops the unread rest of a record; an answer with data is read with `READ-LINE` |
| `FLUSH-FILE` | fileid -- ior | does nothing: each record goes out as it is written |
| `FILE-STATUS` | c-addr u -- x ior | ior 0 if the file can be opened (no other file may be open) |
| `SAVE name` | -- | save the dictionary image, with `BASE`, `DWELL` and `PRECISION` |
| `OLD name` | -- | load a dictionary image |
| `BSAVE name` | addr u -- | write u bytes from addr, RAM or ROM, as hex text, 32 bytes a record |
| `BLOAD name` | addr -- u | read such a file into memory from addr on; u bytes read; a line with an odd number of digits, more than 64, or a bad digit gives `Bad image` |

A spec is a device number, a period and the options the device takes:
`100.HELLO` (a file on drive 100), `20.B=9600,D=8,P=N` (an RS-232 port),
`12` (a printer, no options). The options go to the device as they are;
a spec can be up to 125 characters. Device status n comes back as ior
-(512+n) and shows as `I/O error n`: 1 the spec names no device, 4 no
file is open, 7 end of file, 8 record too long, 13 command not supported,
255 no answer.
`DOCKBUS` commands: 2 delete the open file, 5 restore, 6 delete a file, 7
return status, 8–10 service requests, 12 verify, 13 format, 14 catalog,
15 set options, 16 transmit break, 80–239 the device's own.

`INCLUDED` leaves a hidden marker with the file's name for `REQUIRE`;
`MARKER` and `FORGET` take it away with the words after it. If the file
stops with an error, the marker stops counting, so a corrected file can
be required again.

## Programming tools

| Word | Stack | |
|------|-------|---|
| `SEE name` | -- | decompile a colon definition, ending with `;`: literals as numbers or `['] name`, `DO` and `LOOP` as written, other branches with their target address, locals with their cell in the frame; other words show as `code name` |
| `WORDS` | -- | list the dictionary, newest first |
| `.S` | -- | show the stack |
| `DUMP` | addr u -- | hex dump, 8 bytes a line |
| `NAME>STRING` | nt -- c-addr u | an nt is the address of a word's header |
| `NAME>INTERPRET` | nt -- xt | |
| `NAME>COMPILE` | nt -- x xt | |
| `FORTH-WORDLIST` | -- wid | the one word list |
| `TRAVERSE-WORDLIST` | i*x xt wid -- j*x | xt is ( i*x nt -- j*x flag ), run for each word, newest first, until it returns false |

## Machine code

`C@` `C!` `@` `!` reach every address: the registers r0–r127 at 0000h–007Fh
(A is r0, B is r1), RAM, the cartridge ROM and the system ROM bank in view;
`P@` `P!` reach the peripheral file. Writing to ROM does nothing. Machine
code runs with `MCALL` (a subroutine, given registers through `MREGS`) or
as a `CODE` word, and moves to and from files with `BLOAD` and `BSAVE`.
The README's *Machine code* section has the memory map and the rules.

```
HEX CREATE MUL8 6C C, 0A C, DECIMAL       \ MPY B,A  RETS
200 MREGS C!  150 MREGS 1+ C!  MUL8 MCALL  MREGS @ .     \ 30000
```

## System

| Word | Stack | |
|------|-------|---|
| `BYE` | -- | close any file, seal the dictionary, back to BASIC |
| `COLD` | -- | start again with an empty dictionary; the rest of the line is not done |
| `MCALL` | addr -- | call machine code that ends with RETS: r0–r15 are loaded from `MREGS` before and stored back after; Forth's r4–r19 are put back |
| `MREGS` | -- addr | 16 bytes for r0 (A), r1 (B), r2 … r15: arguments to and results from `MCALL` |
| `ENVIRONMENT?` | c-addr u -- false \| i*x true | see below |
| `NOOP` | -- | |

`ENVIRONMENT?` answers `/COUNTED-STRING` 255, `/HOLD` 70, `/PAD` 84,
`ADDRESS-UNIT-BITS` 8, `FLOORED` false, `MAX-CHAR` 255, `MAX-N`, `MAX-U`,
`MAX-D`, `MAX-UD`, `RETURN-STACK-CELLS` 128, `STACK-CELLS` 64, `#LOCALS` 16,
`FLOATING-STACK` 16, `MAX-FLOAT` (on the float stack), and `FLOATING`
(true). `FLOATING-EXT` gives false: the IEEE binary words are missing.
