# Text, numbers and input {#text-numbers-and-input}

Five libraries bring Forth74 closer to what BASIC offers for text:
string variables and functions (`STRINGS`), numbers laid out as `STR$`
and `PRINT USING` lay them out (`FORMAT`), prompts and input fields
(`INPUT`), long text on the one-line display (`TEXT`), and files of
comma-separated records (`CSV`).

## STRINGS: strings as BASIC has them {#lib-strings}

Forth handles a string as two numbers on the stack, its address and its
length. `STRINGS` adds what BASIC has on top: string variables, joining,
slicing, searching and converting. A string variable is made with a
size, the most it will hold, up to 255 characters, and `$!` and `$@`
store into it and fetch from it. Strings that words make, such as the
result of `&`, live in three temporary buffers of 80 characters used in
turn, so a result should be stored with `$!` before three more have been
made. (`80 CONSTANT /$` is the size; define `/$` before loading for
another.)

```session fresh
INCLUDE 100.STRINGS
40 STRING N$  S" Ada" N$ $!
S" Hello, " N$ $@ & S" !" & TYPE   → Hello, Ada!
S" ABCDEFG" 2 LEFT$ TYPE           → AB
S" ABCDEFG" 3 2 SEG$ TYPE          → CD
S" HELLO WORLD" S" O" 6 POS .      → 8
S" 12.5" VAL F.                    → 12.5
42 STR$ TYPE  65 CHR$ TYPE         → 42A
S" a,b,c" CHAR , SPLIT TYPE SPACE TYPE → a b,c
```

| Word | Stack | Does |
|----------|----------------|--------------------|
| `STRING` | u "name" -- | makes a string variable holding up to u characters |
| `$!` | c-addr u \$addr -- | stores a string, cut to the variable's size |
| `$@` | \$addr -- c-addr u | the string a variable holds |
| `$+!` | c-addr u \$addr -- | adds a string to the end of a variable's |
| `&` | c-addr1 u1 c-addr2 u2 -- c-addr3 u3 | the two joined (BASIC's `&`) |
| `LEFT$` | c-addr u n -- c-addr u' | the first n characters |
| `RIGHT$` | c-addr u n -- c-addr' u' | the last n characters |
| `SEG$` | c-addr u pos len -- c-addr' u' | len characters from position pos, counted from 1 |
| `MID$` | c-addr u pos len -- c-addr' u' | the same as `SEG$` |
| `LEN` | c-addr u -- u | the length |
| `POS` | c-addr1 u1 c-addr2 u2 start -- n | where the second string is in the first, searching from position start; 0 if it is not (capitals count) |
| `ASC` | c-addr u -- c | the first character's code, 0 for an empty string |
| `CHR$` | c -- c-addr 1 | a one-character string |
| `RPT$` | c-addr u n -- c-addr' u' | the string n times over |
| `$=` | c-addr1 u1 c-addr2 u2 -- flag | true if the two are the same, capitals and all |
| `TRIM$` | c-addr u -- c-addr' u' | without spaces at either end |
| `UCASE$` | c-addr u -- c-addr' u | a copy in capitals |
| `SPLIT` | c-addr u c -- c-addr2 u2 c-addr1 u1 | the part before the first c (on top) and the part after it |
| `STR$` | n -- c-addr u | an integer as text |
| `VAL` | c-addr u -- ( F: -- r ) | text as a float; error -24 if it is not a number |
| `NUMERIC` | c-addr u -- flag | true if `VAL` would take the text |
| `>$` | c-addr u -- c-addr' u | a copy in a temporary buffer |

The positions count from 1, as BASIC's do, and out-of-range positions
and lengths are cut to the string rather than refused. `POS` and `$=`
compare letter for letter, as BASIC does; to compare whatever the case,
put both strings into capitals with `UCASE$` first.

## FORMAT: numbers into strings {#lib-format}

`FORMAT` turns floats into strings, for `STRINGS` (load that first):
`FSTR$` as BASIC's `STR$` does, `FIX$` with a given number of decimals,
and `USING` with a picture of `#`s and a point, as `PRINT USING` does,
right-aligned, and all stars if the number does not fit.

```session fresh
INCLUDE 100.STRINGS
INCLUDE 100.FORMAT
3.14159E0 FSTR$ TYPE              → 3.14159
2.5E0 2 FIX$ TYPE                 → 2.50
-3.14159E0 S" ###.##" USING TYPE  →  -3.14
12345E0 S" ##.#" USING TYPE       → ****
1.23E15 FSTR$ TYPE                → 1.23E15
```

| Word | Stack | Does |
|----------|----------------|--------------------|
| `FSTR$` | ( F: r -- ) -- c-addr u | r as `F.` shows it, without the trailing space |
| `FIX$` | n -- c-addr u ( F: r -- ) | r with n decimals, rounded half up |
| `USING` | c-addr u -- c-addr' u' ( F: r -- ) | r laid out by the picture c-addr u |

## INPUT: prompts and fields {#lib-input}

`INPUT` asks for values as BASIC's `INPUT` and `ACCEPT` statements do:
a prompt, then a field the user types into with the TI-74's editing keys
(the arrows, DEL, INS and CLR), ended by ENTER. A field can be placed at
a column, limited in size, restricted to some kinds of characters, and
given a value to start from; those settings hold for the next input
only. BREAK stops the program, as it always does.

```forth
INCLUDE 100.INPUT
S" Freq MHz? " FINPUT F.
12 6 FIELD  DIGIT VALIDATE  S" 100" DEFAULT  S" Watts:" INPUT# .
S" Band 1-4?" S" 1234" MENU .
S" Sure? Y/N" YES? .
```

The second line shows the prompt with a field of six characters at
column 12, holding 100 to start with:

```text
Watts:      100
```

Typing replaces the default; an arrow or DEL first keeps it, to edit.
Only digits are taken, because of `DIGIT VALIDATE`. `INPUT#` and `FINPUT`
ask again, after `Bad number`, until they get one.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `INPUT$` | c-addr u -- c-addr' u' | shows the prompt c-addr u and gives back what was typed |
| `INPUT#` | c-addr u -- n | asks until an integer is typed |
| `FINPUT` | c-addr u -- ( F: -- r ) | asks until a number is typed |
| `MENU` | c-addr u keys-addr keys-u -- n | shows a prompt and waits for one of the keys: n is its position in the list, from 1 |
| `YES?` | c-addr u -- flag | a prompt answered by Y or N |
| `FIELD` | col size -- | the next field starts at column col (0--30) and holds up to size characters |
| `VALIDATE` | flags -- | the next field takes only these kinds of characters: `DIGIT`, `NUMERIC` (digits, `.`, `+`, `-` and `E`), `ALPHA` (letters and space), `UALPHA` (letters, put into capitals), added together |
| `ALLOW` | c-addr u -- | the next field takes these characters too |
| `DEFAULT` | c-addr u -- | the next field starts with this text |
| `LASTKEY` | -- c | the key that ended the last field (ENTER, or an arrow when `ARROWS` is true) |
| `ARROWS` | -- flag | a `VALUE`: `TRUE TO ARROWS` lets the up and down arrows end a field too, for forms of several fields |

## TEXT: long text on a short display {#lib-text}

The TI-74 shows 31 characters. `WRAP` shows a longer text a line at a
time, broken between words, each line held as `CR` holds it (for
`DWELL` polls, or until a key). `VIEW` shows a text file from the drive
that way, but waits for a key at every line, so that it can be read at
leisure; BREAK stops it.

```session fresh
INCLUDE 100.TEXT
0 DWELL !
S" Text too long for one line is broken between words." WRAP
                         → Text too long for one line is
                         → broken between words.
```

| Word | Stack | Does |
|----------|----------------|--------------------|
| `WRAP` | c-addr u -- | shows the text over as many lines as it takes |
| `VIEW` | "name" -- | shows a file, a key for each line |

## CSV: records of fields in files {#lib-csv}

BASIC's `PRINT #` and `INPUT #` write and read records of fields
separated by commas, with text in quotes, the form any spreadsheet reads
as CSV. `CSV` builds such a record field by field and writes it, and
reads one back and takes its fields in turn. A record holds up to 128
characters.

```session fresh
INCLUDE 100.CSV
S" 100.DATA" W/O OPEN-FILE THROW VALUE OUT
S" W1AW" ,$ 599 ,# 14.205E0 ,F  OUT WRITE-RECORD THROW
OUT CLOSE-FILE THROW
S" 100.DATA" R/O OPEN-FILE THROW VALUE IN
IN READ-RECORD THROW DROP  FIELD$ TYPE FIELD# . FFIELD F. → W1AW599 14.205
IN CLOSE-FILE THROW
```

The file holds the line `"W1AW",599,1.4205E1`. Floats are written with
every digit `PRECISION` gives, in E notation, so that they read back
exactly.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `,$` | c-addr u -- | adds a text field, in quotes |
| `,#` | n -- | adds an integer field, in decimal |
| `,F` | ( F: r -- ) | adds a float field |
| `WRITE-RECORD` | fileid -- ior | writes the record built and starts a new one |
| `READ-RECORD` | fileid -- flag ior | reads a record: flag is false at the end of the file |
| `FIELD$` | -- c-addr u | the next field, without its quotes |
| `FIELD#` | -- n | the next field as an integer |
| `FFIELD` | ( F: -- r ) | the next field as a float |
| `MORE?` | -- flag | true while fields are left in the record |

A quoted field may hold commas. `FIELD#` and `FFIELD` stop the program
with error -24 when the field is not a number.

A field that would take the record past 128 characters throws -18 and
starts the record again, so that no record is ever written with its end
cut off. A text field with a quote in it is refused with `Quote in
field`, since nothing would read it back as it was written. `,#` writes
in decimal whatever the base, and leaves `BASE` as it was.

```session
CREATE BUF 127 ALLOT  BUF 127 CHAR A FILL
BUF 127 ' ,$ CATCH . 2DROP  #REC @ .             → -18 0
S\" A\qB" ' ,$ CATCH . 2DROP  #REC @ .           → -2 0
```
