# The display

## One line at a time

The TI-74 shows one line of 31 characters. Whatever a program shows builds
up along that line. When the line is full, or the program ends it with
`CR`, Forth holds it for about a second and then clears it for the next
line. Pressing any key cuts the hold short.

```session fresh
: COUNTDOWN  5 0 DO 5 I - . CR LOOP ." Lift-off!" ;
COUNTDOWN                → 5
                         → 4
                         → 3
                         → 2
                         → 1
                         → Lift-off!
```

When a command finishes, what it showed stays on the display until you
press the next key, which starts the next line.

The variable `DWELL` sets the hold: 400, the usual value, is about a
second. `-1 DWELL !` makes every line wait for a key, which is handy for
reading long output, and `0 DWELL !` does not wait at all. `400 DWELL !`
puts it back.

## Text

`."` shows text from inside a definition. To show text from the command
line, use `.(`, which ends at a `)`:

```session
.( Hello, TI-74)         → Hello, TI-74
```

`EMIT` shows one character, given its code, and `SPACE` and `SPACES` show
spaces. `[CHAR]` gives the code of a character inside a definition:

```session
65 EMIT 66 EMIT          → AB
: STARS ( n -- )  0 ?DO [CHAR] * EMIT LOOP ;
5 STARS                  → *****
```

`?DO` is a `DO` that does nothing when the limit equals the start, so
`0 STARS` shows no stars rather than thousands.

## Columns

`.R` shows a number right-aligned in a field of the width given, so that
numbers line up:

```session
: BAR ( n -- )  DUP 2 .R SPACE STARS CR ;
: CHART  3 BAR 7 BAR 5 BAR ;
CHART                    →  3 ***
                         →  7 *******
                         →  5 *****
```

## Where on the line

`PAGE` clears the display, and `AT-XY` moves to a column from 0 to 30 (it
takes a row too, which is always 0 on the TI-74):

```session
PAGE 12 0 AT-XY .( TI-74)   →             TI-74
```

## Numbers your way

`.` shows a number as it is. To show it some other way, such as with a
colon in a time, Forth builds the text a digit at a time with *pictured
number output*: `<#` begins, `#` adds one digit, `#S` adds all the rest,
`HOLD` adds a character, and `#>` finishes, leaving the text for `TYPE` to
show. The text is built from the right, and the number has to be a double
number (lesson \ref{bigger-numbers}), which is what the `0` before `<#` is
for.

```session
: .MMSS ( seconds -- )  60 /MOD SWAP 0 <# # # 2DROP [CHAR] : HOLD 0 #S #> TYPE ;
125 .MMSS                → 2:05
3599 .MMSS               → 59:59
```

`60 /MOD` splits the seconds into minutes and seconds; `SWAP 0 <# # #`
turns the seconds into two digits; `2DROP` throws away what is left of
them; `[CHAR] : HOLD` puts in the colon; and `0 #S` adds the minutes.

```{=latex}
\begin{tipbox}
```
1. Define `BOX ( n -- )` to show n `#` characters inside square brackets:
   `4 BOX` shows `[####]`.
2. Define `.HMS ( seconds -- )` to show hours, minutes and seconds, as in
   `1:02:05` for 3725 seconds.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `CR DWELL PAGE AT-XY` | the display line |
| `." .( EMIT SPACE SPACES` | show text and characters |
| `[CHAR] ?DO` | a character's code; a `DO` that may run no times |
| `.R TYPE` | a number in a field; show text |
| `<# # #S HOLD #>` | pictured number output |
