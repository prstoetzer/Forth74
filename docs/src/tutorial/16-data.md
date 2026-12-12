# Data files

Programs can keep their own data in files: a log, a list of settings, a
table of results. Files on the drive are made of *records*, lines of text
of up to 128 characters, written and read one at a time.

## Writing a file

`OPEN-FILE` opens a file. It takes the spec as a string and an *access
method*: `W/O` (write only) makes a new file, replacing any of the same
name. It leaves a file id, which the other file words need, and a result
code that is 0 if all is well; `THROW` turns any other code into an error.
`WRITE-LINE` writes a string as one record, and `CLOSE-FILE` closes the
file.

```session fresh
VARIABLE FID
: OPEN-NOTES ( fam -- )  S" 100.NOTES" ROT OPEN-FILE THROW FID ! ;
: NOTE ( c-addr u -- )  FID @ WRITE-LINE THROW ;
: CLOSE-NOTES  FID @ CLOSE-FILE THROW ;
W/O OPEN-NOTES
S" Bought coax" NOTE  S" Antenna up" NOTE
CLOSE-NOTES
```

Only one file can be open at a time, so always close a file when you have
finished with it.

## Reading a file

`R/O` (read only) opens a file to read from its beginning. `READ-LINE`
reads one record into a buffer, and leaves its length, a flag that is
false at the end of the file, and a result code:

```session
CREATE LINE 80 ALLOT
: SHOW-NOTES  R/O OPEN-NOTES
  BEGIN LINE 80 FID @ READ-LINE THROW WHILE LINE SWAP TYPE CR REPEAT
  DROP CLOSE-NOTES ;
SHOW-NOTES               → Bought coax
                         → Antenna up
```

## Adding to a file

An access method of 3 opens a file to *append*: what is written goes after
the records already there.

```session
3 OPEN-NOTES  S" First contact" NOTE  CLOSE-NOTES
SHOW-NOTES               → Bought coax
                         → Antenna up
                         → First contact
```

## Numbers in files

Files hold text, so numbers are turned into text to be written, with
pictured number output, and back into numbers when read, with `NUMBER?`:

```session
: N>S ( n -- c-addr u )  0 <# #S #> ;
: SAVE-SQUARES  W/O OPEN-NOTES  11 1 DO I DUP * N>S NOTE LOOP  CLOSE-NOTES ;
: SUM-FILE ( -- n )  0  R/O OPEN-NOTES
  BEGIN LINE 80 FID @ READ-LINE THROW WHILE
    LINE SWAP NUMBER? DROP + REPEAT  DROP CLOSE-NOTES ;
SAVE-SQUARES SUM-FILE .  → 385
```

That is the sum of the squares from 1 to 100, written to the file and read
back. The files are ordinary TI-74 text files, so a BASIC program can read
them too.

```{=latex}
\begin{tipbox}
```
1. Write a word `LOG ( n -- )` that appends a number to a file
   `100.READINGS`, and a word `.LOG` that shows them all.
2. Change `SUM-FILE` to give the average of the numbers instead.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `OPEN-FILE CLOSE-FILE` | open and close a file |
| `R/O W/O 3` | read, write, append |
| `READ-LINE WRITE-LINE` | read and write a record |
| `THROW` | turn a result code into an error |
