# Techniques the examples share {#techniques-the-examples-share}

The same few problems come up again and again in the examples, and are
solved the same way each time. Here they are gathered in one place, as
patterns to take into programs of your own.

## Showing numbers

**A few significant digits.** `F.` shows as many digits as `PRECISION`
says, ten at first. A word that wants fewer saves the setting, changes
it, and puts it back, so that nothing else is disturbed:

```forth
: .4 ( F: r -- )  PRECISION >R 4 SET-PRECISION F. R> SET-PRECISION ;
```

**A fixed number of decimals.** `FIX.` (in `ANTENNA`, `COAX`, `SATLINK`,
`SUNPOS`, `LUNAR` and others, and as `PF` in `PRINTER`) scales by 10^n^,
rounds to a double, and lets pictured numeric output put the point in:

```forth
: FIX. ( n -- ) ( F: r -- )
   >R 10E R@ S>F F** F* FROUND F>D TUCK DABS
   <# R> 0 ?DO # LOOP [CHAR] . HOLD #S ROT SIGN #> TYPE SPACE ;
```

`TUCK DABS` keeps the high cell, which holds the sign, under the
magnitude, and `ROT SIGN` puts a minus in front at the end if it was
negative.

**Metric prefixes.** `.SI` (in `ELEC`, `LNET`, `TOROID` and `FILTER`)
divides by the power of a thousand nearest below the number and adds its
letter from a table: `5.033 M`, `194.1 p`.

**Fixed-width names.** A list of names of equal width in one string makes
a cheap table: `.DAY` in `CALENDAR` and `.COLOR` in `ELEC` index into it
with `n w *`, and `-TRAILING` drops the padding:

```forth
: .DAY ( n -- )
   9 * S" Sunday   Monday   Tuesday  WednesdayThursday Friday   Saturday "
   DROP + 9 -TRAILING TYPE SPACE ;
```

## Random numbers

Every game uses the same generator, a linear congruential one that
multiplies the seed by 31421 and adds 6927, letting 16-bit arithmetic
drop the overflow:

```forth
VARIABLE SEED  1 SEED !
: RANDOM ( n -- 0..n-1 )  SEED @ 31421 * 6927 + DUP SEED ! UM* NIP ;
: RANDOMIZE ( -- )  0 BEGIN 1+ KEY? UNTIL SEED ! KEY DROP ;
```

`UM* NIP` scales the 16-bit value into the range 0 to n-1 by keeping the
high cell of the product, so it uses the generator's best bits, the high
ones. (`GUESS` uses `MOD`, which takes the low bits; they repeat sooner.)
`RANDOMIZE` counts as fast as it can until a key is pressed and keeps the
count as the seed: no two key presses come at the same count.

## Reading from the keyboard

**A number.** `ASK` in `GUESS`, `NIM`, `LUNAR` and `REVERSE` reads a line
with `ACCEPT` and converts it with `>NUMBER`, which works on doubles and
stops at the first character that is not a digit:

```forth
CREATE INBUF 8 ALLOT
: ASK ( -- n )  INBUF 8 ACCEPT >R 0 0 INBUF R> >NUMBER 2DROP D>S ;
```

**A single key.** `KEY` waits for a key and gives its code without
showing it (`HANGMAN`, the Morse quiz); `UPC` makes small letters
capitals, so both cases are taken. `KEY?` tests for a key without
waiting (`TERM`, `RANDOMIZE`).

**Words after a word.** A word that takes its argument from the line, as
`DATE 2026-12-12` or `COPY 100.A 100.B` do, gets it with `PARSE-NAME`.
`QSO` in `QSOLOG` wants the whole rest of the line instead: `SOURCE >IN @
/STRING` is that text, and `SOURCE NIP >IN !` then tells Forth the line
is used up.

## Tables and lists

**Bytes.** `C,` lays down a table of small numbers: the resistor series
in `ELEC`, the Morse codes in `MORSE`, the prefix letters `PFX`.

**Strings.** A list of counted strings, each a length byte and its
characters, is laid down with `,S` and walked with `NTH`, where `COUNT +`
steps from one string to the next (`MORSE`, `HANGMAN`):

```forth
: ,S ( c-addr u -- )  DUP C, HERE OVER ALLOT SWAP MOVE ;
: NTH ( addr n -- c-addr u )  0 ?DO COUNT + LOOP COUNT ;
```

**Named data.** A defining word gives each item of data a name that
chooses it. `CABLE` in `COAX` and `CORE` in `TOROID` store floats with
`CREATE`, and their `DOES>` part makes the item the one in use:

```forth
FVARIABLE AL
: CORE ( F: al -- ) ( "name" -- )
   CREATE HERE 1 FLOATS ALLOT F!  DOES> F@ AL F! ;
4.9E CORE T-50-2
```

## Keeping track of values

**Values** hold settings that are read often and changed seldom:
`PRN#`, `PORT`, `ROUTINE`, `'F`, the matrix size `N`. `TO` changes them.

**Locals** name a word's arguments and steps when the stack would be
hard to follow: `{: y m d | a yy mm :}` in `JDN` takes three arguments
and has three locals with no initial value after the bar. `EASTER`,
`PIVOT`, `ELIM`, `>Q`, `Q+` and `PROBE` use them too.

**Float variables** do the same for floats. Juggling four or five
floats on the stack is error-prone, so `COMPLEX`, `GCDIST`, `SUNPOS`,
`NUMERIC` and `LNET` store intermediate results in `FVARIABLE`s and
fetch them where each formula needs them.

**Double numbers** carry results past 32 767: `JDN` builds a Julian day
number with `UM*` and `M+`, `SECS` counts seconds since midnight,
`PRIMES` factors numbers up to 4 294 967 295, dividing with the two-step
`UD/MOD`, and `DOPPLER` scales with `M*/`, whose intermediate product is
three cells long.

## Files and devices

**Check every result.** Each file word leaves an error code, and `THROW`
turns a non-zero one into an error that stops the program with a
message: `S" 100.LOG" R/O OPEN-FILE THROW`.

**One file at a time.** Forth74 keeps one file open. `COPY` reads all of
its source into memory before opening the destination; `LOG` relies on
`INCLUDE` stepping aside while it has a file open; `WORKED` in `QSOLOG`
closes the log on every way out.

**A buffer one longer than a record.** A record can be 128 characters
long. `READ-LINE` into a buffer of 129 reads such a record whole, where a
buffer of exactly 128 would leave its end for the next call to find as an
empty line (`COPY`, `QSOLOG`, `TERM`, `CRC16`).

**Access methods.** `R/O`, `W/O` and `R/W` open for reading, writing and
both; access method 3 opens a file for appending (`QSOLOG`).

**Devices are files.** A printer is opened as `12`, the clock as `230`
and a serial port as `20.B=9600`: the device number, then the device's
own options after the period. A serial port with nothing waiting answers a read
with no bytes (`TERM`), and a port or the clock never comes to an end.

## The display

The display holds one line. `CR` ends it, and the line stays for
`DWELL` (about a second) or until a key; `0 DWELL !` stops the pauses,
which suits a terminal, and `-1 DWELL !` waits for a key each time.
Text longer than 31 characters goes on in the next display line, as the
log lines of `QSOLOG` do.

## Machine code

**Code words** are built with `CODE`, a byte at a time with `C,`, and
end with `NEXT, END-CODE`; the top of the stack is in r10:r11 and the
memory stack is reached through r8:r9 (`MCODE`). **Subroutines** called
with `MCALL` take their arguments in registers r0 to r15, which `MCALL`
loads from `MREGS` and stores back after (`CRC16`). A routine that uses
only relative jumps runs at any address, so it can be saved with
`BSAVE` and loaded anywhere with `BLOAD`.
